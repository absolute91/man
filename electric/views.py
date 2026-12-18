import uuid
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import RepairRequestForm
from .models import (
    Bill, DormRoom, Manager, PriceRule, RechargeRecord, RepairOrder,
)
from .stats import build_stats, tier_breakdown


def _quick_rooms():
    return (
        DormRoom.objects.select_related('building')
        .order_by('building__building_name', 'room_no')[:8]
    )


def public_index(request):
    """前台首页：品牌展示、通知公告、本月统计与账单速览。"""
    context = build_stats()
    context['quick_rooms'] = _quick_rooms()
    return render(request, 'electric/index.html', context)


def bill_query(request):
    """电费查询：可按宿舍号、学号、姓名、账单号、电表号查询。"""
    q = (request.GET.get('q') or '').strip()
    rooms = DormRoom.objects.none()
    bills = Bill.objects.none()
    if q:
        rooms = (
            DormRoom.objects.filter(
                Q(room_no__icontains=q)
                | Q(building__building_name__icontains=q)
                | Q(meter_no__icontains=q)
                | Q(student__student_no__icontains=q)
                | Q(student__name__icontains=q)
            )
            .distinct()
            .select_related('building')
        )
        bills = (
            Bill.objects.filter(
                Q(bill_no__icontains=q)
                | Q(cycle__icontains=q)
                | Q(room__in=rooms)
                | Q(room__building__building_name__icontains=q)
            )
            .distinct()
            .select_related('room', 'room__building', 'price_rule', 'issued_by')
            .prefetch_related('paymentrecord_set')
            .order_by('-cycle', 'bill_no')
        )
    context = {
        'q': q,
        'rooms': rooms,
        'bills': bills,
        'stats': build_stats(),
        'quick_rooms': _quick_rooms(),
    }
    return render(request, 'electric/query.html', context)


def dashboard_board(request):
    """数据大屏：本月用电、缴费率、预警宿舍、排行等。"""
    return render(request, 'electric/board.html', build_stats())


def room_profile(request, room_no):
    """宿舍用电画像：余额、成员、趋势、阶梯电价明细、充值报修记录与节能建议。"""
    room = get_object_or_404(
        DormRoom.objects.select_related('building'),
        room_no=room_no,
    )
    bills = list(
        Bill.objects.filter(room=room)
        .select_related('price_rule', 'issued_by')
        .order_by('cycle')
    )
    recent_bills = bills[-8:]
    max_usage = max(
        (b.usage for b in recent_bills),
        default=Decimal('0'),
    ) or Decimal('1')
    trend = []
    over_count = 0
    for bill in recent_bills:
        over = bill.usage > room.warning_threshold
        if over:
            over_count += 1
        trend.append({
            'bill': bill,
            'percent': float((bill.usage / max_usage * 100).quantize(Decimal('0.1'))),
            'over': over,
        })

    latest_bill = bills[-1] if bills else None
    tier = (
        tier_breakdown(latest_bill.price_rule, latest_bill.usage)
        if latest_bill else None
    )
    students = list(
        room.student_set.filter(is_living=True).order_by('student_no')
    )
    recharges = list(
        RechargeRecord.objects.filter(room=room)
        .select_related('operator')
        .order_by('-pay_time')[:5]
    )
    repairs = list(
        RepairOrder.objects.filter(room=room)
        .select_related('reporter', 'manager')
        .order_by('-report_time')[:5]
    )

    tips = []
    if latest_bill:
        if latest_bill.usage > room.warning_threshold:
            tips.append(
                '本月用电 %s 度，已超过预警值 %s 度，建议检查空调、热水器等大功率电器。'
                % (latest_bill.usage, room.warning_threshold)
            )
        if latest_bill.status != '已缴费':
            tips.append(
                '本期账单尚未缴清（状态：%s），请及时处理，避免影响正常用电。'
                % latest_bill.status
            )
        if latest_bill.price_rule_id and latest_bill.usage > latest_bill.price_rule.tier1_limit:
            tips.append(
                '本月用电已进入阶梯电价第二档及以上，节能用电可以直接降低电费支出。'
            )
    if room.balance < Decimal('50'):
        tips.append(
            '账户余额仅 ¥%s，建议及时充值，避免因余额不足停电。'
            % room.balance
        )
    if not tips:
        tips.append('本月用电和缴费状态都很健康，继续保持随手关灯、拔掉待机电源的好习惯。')
    tips.extend([
        '空调制冷建议设置在 26℃，每调高 1℃ 约可省电 7%～10%。',
        '离开宿舍前关闭插线板电源，减少待机能耗。',
        '优先使用节能灯和节能电器，养成错峰用电习惯。',
    ])

    context = {
        'room': room,
        'bills': bills,
        'latest_bill': latest_bill,
        'trend': trend,
        'over_count': over_count,
        'tier': tier,
        'students': students,
        'recharges': recharges,
        'repairs': repairs,
        'tips': tips,
        'balance_low': room.balance < Decimal('50'),
    }
    return render(request, 'electric/room_profile.html', context)


def calculator(request):
    """节能计算器：按阶梯电价方案测算不同用电量对应的电费。"""
    rules = list(PriceRule.objects.all())
    selected_rule = None
    rule_id = request.GET.get('rule')
    if rule_id:
        for rule in rules:
            if str(rule.pk) == str(rule_id):
                selected_rule = rule
                break
    if selected_rule is None and rules:
        selected_rule = rules[0]

    usage_raw = (request.GET.get('usage') or '').strip()
    usage = None
    error = ''
    breakdown = None
    if usage_raw:
        try:
            usage = Decimal(usage_raw)
            if usage < 0:
                raise InvalidOperation
            if selected_rule:
                breakdown = tier_breakdown(selected_rule, usage)
        except (InvalidOperation, ValueError):
            error = '请输入有效的非负数字用电量。'
            usage = None

    context = {
        'rules': rules,
        'selected_rule': selected_rule,
        'usage_raw': usage_raw,
        'usage': usage,
        'breakdown': breakdown,
        'error': error,
    }
    return render(request, 'electric/calculator.html', context)


def repair_request(request):
    """前台在线报修：提交后自动分配到对应楼栋的宿管员。"""
    if request.method == 'POST':
        form = RepairRequestForm(request.POST)
        if form.is_valid():
            repair = form.save(commit=False)
            room = repair.room
            manager = (
                room.building.manager_set.order_by('staff_no').first()
                or Manager.objects.order_by('staff_no').first()
            )
            if manager is None:
                form.add_error(None, '当前系统尚未配置宿管员，暂时无法提交报修。')
            else:
                repair.manager = manager
                repair.repair_no = 'R%s%s' % (
                    timezone.now().strftime('%Y%m%d%H%M%S'),
                    uuid.uuid4().hex[:4].upper(),
                )
                repair.save()
                messages.success(
                    request,
                    '报修工单 %s 已提交，负责宿管员：%s。' % (
                        repair.repair_no, manager.staff_name
                    ),
                )
                return redirect('room_profile', room_no=room.room_no)
    else:
        initial = {}
        room_id = request.GET.get('room')
        if room_id:
            room = (
                DormRoom.objects.filter(pk=room_id).first()
                or DormRoom.objects.filter(room_no=room_id).first()
            )
            if room:
                initial['room'] = room.pk
        form = RepairRequestForm(initial=initial)

    return render(request, 'electric/repair.html', {'form': form})
