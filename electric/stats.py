"""宿舍电费管理系统的统计汇总，供首页、大屏、后台仪表盘共用。"""
from decimal import Decimal

from .models import (
    Bill, Building, DormRoom, Manager, Notice, PaymentRecord,
    RechargeRecord, RepairOrder, Student,
)


def _d(value):
    return value if value is not None else Decimal('0')


def tier_breakdown(rule, usage):
    """根据阶梯电价方案拆解各档电量、单价与金额。"""
    usage = Decimal(usage)
    if usage < 0:
        usage = Decimal('0')
    t1 = min(usage, rule.tier1_limit)
    t2_cap = max(rule.tier2_limit - rule.tier1_limit, Decimal('0'))
    t2 = min(max(usage - rule.tier1_limit, Decimal('0')), t2_cap)
    t3 = max(usage - rule.tier2_limit, Decimal('0'))
    rows = [
        {
            'label': '第一档',
            'range': '0 - %s 度' % rule.tier1_limit,
            'usage': t1,
            'price': rule.unit_price,
            'amount': (t1 * rule.unit_price).quantize(Decimal('0.01')),
        },
        {
            'label': '第二档',
            'range': '%s - %s 度' % (rule.tier1_limit, rule.tier2_limit),
            'usage': t2,
            'price': rule.tier2_price,
            'amount': (t2 * rule.tier2_price).quantize(Decimal('0.01')),
        },
        {
            'label': '第三档',
            'range': '超过 %s 度' % rule.tier2_limit,
            'usage': t3,
            'price': rule.tier3_price,
            'amount': (t3 * rule.tier3_price).quantize(Decimal('0.01')),
        },
    ]
    total = rule.calculate_amount(usage)
    avg_price = (total / usage).quantize(Decimal('0.01')) if usage > 0 else Decimal('0.00')
    return {
        'rows': rows,
        'total': total,
        'avg_price': avg_price,
        'usage': usage,
    }


def build_stats():
    latest_cycle = (Bill.objects.exclude(cycle__isnull=True).order_by('-cycle')
                    .values_list('cycle', flat=True).first())
    bills = list(
        Bill.objects.filter(cycle=latest_cycle)
        .select_related('room', 'room__building', 'price_rule', 'issued_by')
    ) if latest_cycle else []

    total_rooms = DormRoom.objects.count()
    total_students = Student.objects.filter(is_living=True).count()
    total_balance = sum((_d(r.balance) for r in DormRoom.objects.all()), Decimal('0'))

    total_usage = sum((_d(b.usage) for b in bills), Decimal('0'))
    total_amount = sum((_d(b.amount) for b in bills), Decimal('0'))
    paid_count = sum(1 for b in bills if b.status == '已缴费')
    unpaid_bills = [b for b in bills if b.status != '已缴费']
    overdue_count = sum(1 for b in bills if b.status == '逾期')
    payment_rate = round(paid_count / len(bills) * 100, 1) if bills else 0.0

    # 用电预警：当月用电量超过宿舍预警值
    warning_bills = [b for b in bills if _d(b.usage) > _d(b.room.warning_threshold)]
    warning_bills.sort(key=lambda b: _d(b.usage), reverse=True)

    # 本月用电排行（前 6）
    ranked = sorted(bills, key=lambda b: _d(b.usage), reverse=True)[:6]
    max_usage = max([_d(b.usage) for b in ranked], default=Decimal('0')) or Decimal('1')
    top_usage = []
    for b in ranked:
        top_usage.append({
            'bill': b,
            'room': b.room,
            'usage': _d(b.usage),
            'amount': _d(b.amount),
            'status': b.status,
            'percent': float((_d(b.usage) / max_usage * 100)) if max_usage else 0,
        })

    # 按公寓楼汇总
    building_map = {}
    for b in bills:
        key = b.room.building.building_name
        item = building_map.setdefault(key, {
            'building': b.room.building, 'usage': Decimal('0'),
            'amount': Decimal('0'), 'bill_count': 0, 'paid_count': 0,
        })
        item['usage'] += _d(b.usage)
        item['amount'] += _d(b.amount)
        item['bill_count'] += 1
        if b.status == '已缴费':
            item['paid_count'] += 1
    building_stats = []
    max_b_usage = max([v['usage'] for v in building_map.values()], default=Decimal('1')) or Decimal('1')
    for v in sorted(building_map.values(), key=lambda x: x['usage'], reverse=True):
        v = dict(v)
        v['percent'] = float(v['usage'] / max_b_usage * 100)
        building_stats.append(v)

    # 缴费状态分布
    status_specs = [('已缴费', '#10b981'), ('未缴费', '#f59e0b'), ('逾期', '#ef4444')]
    total_for_pct = max(len(bills), 1)
    status_data = []
    for label, color in status_specs:
        count = sum(1 for b in bills if b.status == label)
        status_data.append({
            'label': label, 'count': count, 'color': color,
            'percent': round(count / total_for_pct * 100, 1),
        })

    # 供大屏使用的一行 conic-gradient 字符串（缴费状态环形图）
    parts = []
    acc = 0.0
    for s in status_data:
        start = acc
        acc += s['percent']
        parts.append('%s %s%% %s%%' % (s['color'], round(start, 1), round(acc, 1)))
    status_gradient = 'conic-gradient(%s)' % ', '.join(parts)

    notices = list(Notice.objects.select_related('manager').order_by('-is_top', '-i_time')[:6])
    payments = list(PaymentRecord.objects.select_related('bill', 'operator').order_by('-pay_time')[:5])
    recharges = list(RechargeRecord.objects.select_related('room', 'operator').order_by('-pay_time')[:5])
    repair_pending = RepairOrder.objects.exclude(status='已完成').count()

    return {
        'latest_cycle': latest_cycle,
        'bill_count': len(bills),
        'total_rooms': total_rooms,
        'total_students': total_students,
        'total_balance': total_balance,
        'total_usage': total_usage,
        'total_amount': total_amount,
        'paid_count': paid_count,
        'unpaid_count': len(unpaid_bills),
        'overdue_count': overdue_count,
        'payment_rate': payment_rate,
        'warning_bills': warning_bills,
        'top_usage': top_usage,
        'building_stats': building_stats,
        'status_data': status_data,
        'status_gradient': status_gradient,
        'notices': notices,
        'payments': payments,
        'recharges': recharges,
        'repair_pending': repair_pending,
        'unpaid_bills': unpaid_bills[:12],
        'manager_count': Manager.objects.count(),
        'building_count': Building.objects.count(),
    }
