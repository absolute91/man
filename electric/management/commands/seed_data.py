from datetime import date, datetime
from decimal import Decimal
import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from electric.models import (
    Building, Manager, DormRoom, Student, PriceRule,
    Bill, PaymentRecord, ServiceTask, Notice,
    RechargeRecord, RepairOrder,
)


class Command(BaseCommand):
    help = '初始化“明理学院”宿舍电费管理系统演示数据（可重复执行，建议配合新建数据库使用）'

    def handle(self, *args, **options):
        # 管理员账号
        User = get_user_model()
        if not User.objects.filter(username='admin').exists():
            admin_password = os.environ.get('DJANGO_ADMIN_PASSWORD', 'admin123456')
            User.objects.create_superuser('admin', 'admin@example.com', admin_password)
            self.stdout.write('创建超级管理员 admin（密码来自 DJANGO_ADMIN_PASSWORD 或默认演示密码）')

        # 1. 公寓楼（基础维度表）
        b1, _ = Building.objects.update_or_create(
            building_name='明志1号楼',
            defaults={'campus': '东校区', 'building_type': '男生公寓',
                      'address': '东校区明理大道1号', 'floors': 6,
                      'remark': '男生公寓 · 计算机与软件学院'},
        )
        b2, _ = Building.objects.update_or_create(
            building_name='明德2号楼',
            defaults={'campus': '东校区', 'building_type': '女生公寓',
                      'address': '东校区明理大道2号', 'floors': 6,
                      'remark': '女生公寓 · 商学院'},
        )
        b3, _ = Building.objects.update_or_create(
            building_name='明理3号楼',
            defaults={'campus': '西校区', 'building_type': '研究生公寓',
                      'address': '西校区博学路3号', 'floors': 5,
                      'remark': '研究生公寓'},
        )

        # 2. 宿管员（主体信息表）
        m1, _ = Manager.objects.update_or_create(
            staff_no='M001',
            defaults={'staff_name': '张伟', 'gender': '男', 'phone': '13800000001',
                      'building': b1, 'remark': '明志1号楼宿管员'},
        )
        m2, _ = Manager.objects.update_or_create(
            staff_no='M002',
            defaults={'staff_name': '李芳', 'gender': '女', 'phone': '13800000002',
                      'building': b2, 'remark': '明德2号楼宿管员'},
        )
        m3, _ = Manager.objects.update_or_create(
            staff_no='M003',
            defaults={'staff_name': '陈浩', 'gender': '男', 'phone': '13800000003',
                      'building': b3, 'remark': '明理3号楼宿管员'},
        )

        # 3. 宿舍（资源表，含图片、电费余额与预警值）
        rooms = {}
        room_specs = [
            ('101', b1, 1, 4, 'DB-1-0101', Decimal('86.50'), Decimal('120.00')),
            ('102', b1, 1, 4, 'DB-1-0102', Decimal('42.00'), Decimal('100.00')),
            ('201', b1, 2, 4, 'DB-1-0201', Decimal('18.50'), Decimal('100.00')),
            ('202', b1, 2, 4, 'DB-1-0202', Decimal('25.00'), Decimal('100.00')),
            ('301', b2, 3, 4, 'DB-2-0301', Decimal('120.00'), Decimal('100.00')),
            ('302', b2, 3, 4, 'DB-2-0302', Decimal('65.00'), Decimal('100.00')),
            ('501', b3, 5, 2, 'DB-3-0501', Decimal('210.00'), Decimal('150.00')),
            ('502', b3, 5, 2, 'DB-3-0502', Decimal('33.00'), Decimal('150.00')),
        ]
        for room_no, building, floor, capacity, meter_no, balance, threshold in room_specs:
            room, created = DormRoom.objects.update_or_create(
                room_no=room_no,
                defaults={
                    'building': building, 'floor': floor,
                    'capacity': capacity, 'meter_no': meter_no,
                    'warning_threshold': threshold,
                },
            )
            if created:
                room.balance = Decimal('0.00')
                room.save(update_fields=['balance'])
            rooms[room_no] = room
            if not room.photo:
                self._make_photo(room, building)

        # 4. 住宿学生
        student_specs = [
            ('20240101', '王小明', '男', '13811110001', '计算机2401', '101'),
            ('20240102', '刘洋', '男', '13811110002', '软件工程2401', '101'),
            ('20240103', '陈晨', '男', '13811110003', '网络工程2401', '102'),
            ('20240104', '赵磊', '男', '13811110004', '计算机2401', '102'),
            ('20250101', '孙浩', '男', '13811110005', '软件工程2501', '201'),
            ('20250102', '周杰', '男', '13811110006', '人工智能2501', '201'),
            ('20250103', '吴涛', '男', '13811110007', '网络工程2502', '202'),
            ('20240201', '周婷', '女', '13822220001', '电子商务2401', '301'),
            ('20240202', '林晓', '女', '13822220002', '会计学2402', '301'),
            ('20240203', '苏雅', '女', '13822220003', '市场营销2402', '302'),
            ('20250301', '李想', '男', '13833330001', '计算机技术25研', '501'),
            ('20250302', '王梓', '男', '13833330002', '软件工程25研', '501'),
            ('20250303', '张悦', '女', '13833330003', '电子信息25研', '502'),
        ]
        for no, name, gender, phone, major, room_no in student_specs:
            Student.objects.update_or_create(
                student_no=no,
                defaults={
                    'name': name, 'gender': gender, 'phone': phone,
                    'major': major, 'room': rooms[room_no], 'is_living': True,
                },
            )

        # 5. 电价方案（业务规则表：阶梯电价）
        rule1, _ = PriceRule.objects.update_or_create(
            rule_name='学生公寓阶梯电价（2026版）',
            defaults={
                'unit_price': Decimal('0.55'),
                'tier1_limit': Decimal('100.00'),
                'tier2_limit': Decimal('200.00'),
                'tier2_price': Decimal('0.60'),
                'tier3_price': Decimal('0.65'),
                'effective_date': date(2026, 1, 1),
                'manager': m1,
                'description': '第一档 100 度以内 0.55 元/度；100—200 度部分 0.60 元/度；超出 200 度部分 0.65 元/度。',
            },
        )
        rule2, _ = PriceRule.objects.update_or_create(
            rule_name='研究生公寓阶梯电价（2026版）',
            defaults={
                'unit_price': Decimal('0.50'),
                'tier1_limit': Decimal('120.00'),
                'tier2_limit': Decimal('240.00'),
                'tier2_price': Decimal('0.55'),
                'tier3_price': Decimal('0.60'),
                'effective_date': date(2026, 1, 1),
                'manager': m3,
                'description': '第一档 120 度以内 0.50 元/度；120—240 度部分 0.55 元/度；超出 240 度部分 0.60 元/度。',
            },
        )

        # 6. 电费账单（核心业务单据表，自动计算用电量与阶梯电费）
        bills = {}
        bill_specs = [
            # 11 月账单（均已缴费）
            ('B2026110101', '101', '2026-11', Decimal('0'), Decimal('110'), date(2026, 11, 30), '已缴费', rule1, m1),
            ('B2026110102', '102', '2026-11', Decimal('0'), Decimal('90'), date(2026, 11, 30), '已缴费', rule1, m1),
            ('B2026110103', '201', '2026-11', Decimal('0'), Decimal('120'), date(2026, 11, 30), '已缴费', rule1, m1),
            ('B2026110104', '202', '2026-11', Decimal('0'), Decimal('60'), date(2026, 11, 30), '已缴费', rule1, m1),
            ('B2026110105', '301', '2026-11', Decimal('0'), Decimal('130'), date(2026, 11, 30), '已缴费', rule1, m2),
            ('B2026110106', '302', '2026-11', Decimal('0'), Decimal('75'), date(2026, 11, 30), '已缴费', rule1, m2),
            ('B2026110107', '501', '2026-11', Decimal('0'), Decimal('140'), date(2026, 11, 30), '已缴费', rule2, m3),
            ('B2026110108', '502', '2026-11', Decimal('0'), Decimal('100'), date(2026, 11, 30), '已缴费', rule2, m3),
            # 12 月账单（统计周期）
            ('B2026120101', '101', '2026-12', Decimal('110'), Decimal('255'), date(2026, 12, 31), '未缴费', rule1, m1),
            ('B2026120102', '102', '2026-12', Decimal('90'), Decimal('175'), date(2026, 12, 31), '已缴费', rule1, m1),
            ('B2026120103', '201', '2026-12', Decimal('120'), Decimal('250'), date(2026, 12, 31), '未缴费', rule1, m1),
            ('B2026120104', '202', '2026-12', Decimal('60'), Decimal('155'), date(2026, 12, 31), '逾期', rule1, m1),
            ('B2026120105', '301', '2026-12', Decimal('130'), Decimal('295'), date(2026, 12, 31), '已缴费', rule1, m2),
            ('B2026120106', '302', '2026-12', Decimal('75'), Decimal('163'), date(2026, 12, 31), '已缴费', rule1, m2),
            ('B2026120107', '501', '2026-12', Decimal('140'), Decimal('315'), date(2026, 12, 31), '未缴费', rule2, m3),
            ('B2026120108', '502', '2026-12', Decimal('100'), Decimal('220'), date(2026, 12, 31), '已缴费', rule2, m3),
        ]
        for bill_no, room_no, cycle, last, current, due, status, rule, mgr in bill_specs:
            bill, _ = Bill.objects.update_or_create(
                bill_no=bill_no,
                defaults={
                    'room': rooms[room_no], 'cycle': cycle, 'price_rule': rule,
                    'last_reading': last, 'current_reading': current,
                    'due_date': due, 'status': status, 'issued_by': mgr,
                },
            )
            bills[bill_no] = bill

        # 7. 缴费记录（状态跟踪表）
        methods = ['微信', '支付宝', '银行卡', '现金']
        for idx, (bill_no, bill) in enumerate(sorted(bills.items())):
            if bill.status != '已缴费':
                continue
            pay_time = datetime(2026, 11, 16 + idx % 10, 10, 30) if bill.cycle == '2026-11' else datetime(2026, 12, 8 + idx % 8, 15, 20)
            PaymentRecord.objects.update_or_create(
                payment_no='P' + bill_no[1:],
                defaults={
                    'bill': bill, 'amount': bill.amount,
                    'method': methods[idx % len(methods)],
                    'operator': bill.issued_by,
                    'pay_time': pay_time,
                    'remark': '%s 电费（%s）' % (bill.cycle, bill.room.room_no),
                },
            )

        # 8. 充值记录：自动累加到宿舍余额
        recharge_specs = [
            ('R2026120001', '101', Decimal('86.50'), '微信', m1),
            ('R2026120002', '102', Decimal('42.00'), '支付宝', m1),
            ('R2026120003', '201', Decimal('18.50'), '微信', m1),
            ('R2026120004', '202', Decimal('25.00'), '银行卡', m1),
            ('R2026120005', '301', Decimal('120.00'), '支付宝', m2),
            ('R2026120006', '302', Decimal('65.00'), '微信', m2),
            ('R2026120007', '501', Decimal('210.00'), '银行卡', m3),
            ('R2026120008', '502', Decimal('33.00'), '微信', m3),
        ]
        for idx, (rno, room_no, amount, method, operator) in enumerate(recharge_specs):
            RechargeRecord.objects.update_or_create(
                recharge_no=rno,
                defaults={
                    'room': rooms[room_no], 'amount': amount,
                    'method': method, 'operator': operator,
                    'pay_time': datetime(2026, 12, 3 + idx % 10, 9 + idx % 8, 15),
                    'remark': '宿舍电费预充值',
                },
            )

        # 9. 抄表催缴任务（关联调度表）
        tasks = [
            ('T2026120101', 'B2026120101', '101', m1, '抄表', date(2026, 12, 5), '已完成', '本月读数 255 度'),
            ('T2026120102', 'B2026120103', '201', m1, '催缴', date(2026, 12, 20), '待处理', ''),
            ('T2026120103', 'B2026120104', '202', m1, '催缴', date(2026, 12, 20), '待处理', '已逾期，重点提醒'),
            ('T2026120104', 'B2026120107', '501', m3, '复核', date(2026, 12, 18), '处理中', '核对电表读数'),
        ]
        for task_no, bill_no, room_no, manager, ttype, plan, status, result in tasks:
            ServiceTask.objects.update_or_create(
                task_no=task_no,
                defaults={
                    'bill': bills[bill_no], 'room': rooms[room_no], 'manager': manager,
                    'task_type': ttype, 'plan_date': plan, 'status': status, 'result': result,
                },
            )

        # 10. 通知公告
        notices = [
            ('2026年12月宿舍电费缴费通知',
             '明理公寓各宿舍：请于 12 月 31 日前完成 2026 年 12 月电费缴纳，可在后台缴费登记或到宿管值班室办理。逾期未缴将影响正常用电，请及时关注。',
             m1, True),
            ('冬季安全用电温馨提示',
             '冬季气温下降，请勿在宿舍内使用热得快、电暖器等大功率违规电器；离开宿舍时请关闭电源，做到人走断电。',
             m2, False),
            ('明理公寓电费余额充值说明',
             '各宿舍可通过宿管员办理电费预充值，充值金额将自动累加到宿舍电费余额，可在“电费查询”页面查看余额与账单明细。',
             m3, False),
            ('本月用电预警宿舍请关注',
             '12 月部分宿舍用电量已超过预警值，请合理使用空调与照明设备，节约用电，共同创建绿色公寓。',
             m1, False),
        ]
        for title, contents, manager, is_top in notices:
            Notice.objects.update_or_create(
                title=title,
                defaults={'contents': contents, 'manager': manager, 'is_top': is_top,
                          'i_time': datetime(2026, 12, 10, 9, 0)},
            )

        # 11. 报修工单
        repair_specs = [
            ('WX2026120101', '301', '20240201', m2, '空调故障', '宿舍空调制热效果差，出风有异响，请安排维修。', datetime(2026, 12, 12, 14, 20), '待派单', None, None),
            ('WX2026120102', '201', '20250101', m1, '插座损坏', '书桌旁插座松动无法正常充电。', datetime(2026, 12, 13, 9, 10), '维修中', None, None),
            ('WX2026120103', '101', '20240101', m1, '灯具损坏', '阳台照明灯不亮。', datetime(2026, 12, 9, 18, 40), '已完成', datetime(2026, 12, 10, 11, 0), '已更换阳台灯管，恢复正常。'),
        ]
        for rno, room_no, student_no, manager, fault, desc, rpt, status, finish, result in repair_specs:
            reporter = Student.objects.get(student_no=student_no)
            RepairOrder.objects.update_or_create(
                repair_no=rno,
                defaults={
                    'room': rooms[room_no], 'reporter': reporter, 'manager': manager,
                    'fault_type': fault, 'description': desc, 'report_time': rpt,
                    'status': status, 'finish_time': finish, 'result': result,
                },
            )

        self.stdout.write(self.style.SUCCESS('“明理公寓”演示数据初始化完成'))

    def _make_photo(self, room, building):
        """生成一张宿舍示意图保存到 ImageField，便于演示图片上传与显示。"""
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            return
        theme = {
            '明志1号楼': ((232, 244, 255), (37, 99, 235), (147, 197, 253)),
            '明德2号楼': ((255, 236, 246), (219, 39, 119), (251, 182, 214)),
            '明理3号楼': ((240, 236, 255), (109, 40, 217), (196, 181, 253)),
        }.get(building.building_name, ((232, 244, 255), (15, 118, 110), (167, 243, 208)))
        bg, primary, accent = theme
        rel = 'room_photos/%s_%s.png' % (room.room_no, room.meter_no.replace('-', ''))
        abs_path = os.path.join(str(settings.MEDIA_ROOT), rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        img = Image.new('RGB', (480, 320), bg)
        d = ImageDraw.Draw(img)
        # 房间轮廓
        d.rectangle([16, 16, 464, 304], outline=primary, width=4)
        # 窗户
        d.rectangle([300, 44, 436, 160], fill=(255, 255, 255), outline=primary, width=3)
        d.line([368, 44, 368, 160], fill=primary, width=3)
        d.line([300, 102, 436, 102], fill=primary, width=3)
        # 床铺
        d.rectangle([40, 190, 250, 280], fill=accent, outline=primary, width=3)
        d.rectangle([40, 190, 90, 280], fill=(255, 255, 255), outline=primary, width=3)
        d.rectangle([96, 200, 240, 240], fill=(255, 255, 255), outline=primary, width=2)
        # 书桌
        d.rectangle([280, 190, 440, 280], fill=(255, 255, 255), outline=primary, width=3)
        d.rectangle([280, 190, 440, 210], fill=accent, outline=primary, width=3)
        # 标签文字
        font = None
        for f in ['C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/simhei.ttf']:
            if os.path.exists(f):
                try:
                    font = ImageFont.truetype(f, 22)
                    break
                except Exception:
                    font = None
        label = '明理公寓 · %s' % room.room_no
        if font:
            d.text((40, 54), label, fill=primary, font=font)
            d.text((40, 86), building.building_name, fill=primary, font=font)
        else:
            d.text((40, 60), 'MingLi Dorm %s' % room.room_no, fill=primary)
        img.save(abs_path)
        room.photo.name = rel
        room.save(update_fields=['photo'])
