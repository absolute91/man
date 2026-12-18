import os
import uuid
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F
from django.utils import timezone


def get_photo(instance, filename):
    """宿舍照片保存路径与文件名规则：media/room_photos/<宿舍号>_<随机串>.<扩展名>"""
    ext = os.path.splitext(filename)[1].lower() or '.jpg'
    return 'room_photos/%s_%s%s' % (instance.room_no or 'room', uuid.uuid4().hex[:8], ext)


class Building(models.Model):
    """基础维度表：公寓楼"""
    CAMPUS_CHOICES = [('东校区', '东校区'), ('西校区', '西校区')]
    TYPE_CHOICES = [
        ('男生公寓', '男生公寓'), ('女生公寓', '女生公寓'),
        ('研究生公寓', '研究生公寓'), ('教职工公寓', '教职工公寓'),
    ]

    building_name = models.CharField('公寓楼名称', max_length=50, unique=True)
    campus = models.CharField('校区', max_length=10, choices=CAMPUS_CHOICES, default='东校区')
    building_type = models.CharField('楼栋类型', max_length=10, choices=TYPE_CHOICES, default='男生公寓')
    address = models.CharField('地址', max_length=100, blank=True)
    floors = models.IntegerField('楼层数', default=6)
    remark = models.TextField('备注', blank=True, null=True)

    class Meta:
        verbose_name = '公寓楼'
        verbose_name_plural = '公寓楼'
        ordering = ['campus', 'building_name']

    def __str__(self):
        return '%s（%s）' % (self.building_name, self.campus)


class Manager(models.Model):
    """主体信息表：宿管员（电费管理员）"""
    GENDER_CHOICES = [('男', '男'), ('女', '女')]

    staff_no = models.CharField('工号', max_length=20, unique=True)
    staff_name = models.CharField('姓名', max_length=30)
    gender = models.CharField('性别', max_length=2, choices=GENDER_CHOICES, default='男')
    phone = models.CharField('联系电话', max_length=20, blank=True)
    building = models.ForeignKey(Building, on_delete=models.PROTECT, verbose_name='负责公寓楼')
    remark = models.TextField('备注', blank=True, null=True)

    class Meta:
        verbose_name = '宿管员'
        verbose_name_plural = '宿管员'
        ordering = ['staff_no']

    def __str__(self):
        return '%s（%s）' % (self.staff_name, self.staff_no)


class DormRoom(models.Model):
    """资源/物料表：宿舍（含电表编号、宿舍照片、电费余额与预警值）"""
    room_no = models.CharField('宿舍号', max_length=20, unique=True)
    building = models.ForeignKey(Building, on_delete=models.PROTECT, verbose_name='所属公寓楼')
    floor = models.IntegerField('楼层', default=1)
    capacity = models.IntegerField('床位数', default=4)
    meter_no = models.CharField('电表编号', max_length=30, unique=True)
    balance = models.DecimalField('账户余额（元）', max_digits=10, decimal_places=2, default=Decimal('0.00'))
    warning_threshold = models.DecimalField('用电预警值（度）', max_digits=10, decimal_places=2, default=Decimal('100.00'))
    photo = models.ImageField('宿舍照片', upload_to=get_photo, blank=True, null=True)
    remark = models.TextField('备注', blank=True, null=True)

    class Meta:
        verbose_name = '宿舍'
        verbose_name_plural = '宿舍'
        ordering = ['building', 'room_no']

    def __str__(self):
        return '%s-%s' % (self.building.building_name, self.room_no)


class Student(models.Model):
    """主体信息表：住宿学生"""
    GENDER_CHOICES = [('男', '男'), ('女', '女')]

    student_no = models.CharField('学号', max_length=20, unique=True)
    name = models.CharField('姓名', max_length=30)
    gender = models.CharField('性别', max_length=2, choices=GENDER_CHOICES, default='男')
    phone = models.CharField('联系电话', max_length=20, blank=True)
    major = models.CharField('专业班级', max_length=60, blank=True)
    room = models.ForeignKey(DormRoom, on_delete=models.PROTECT, verbose_name='所在宿舍')
    is_living = models.BooleanField('是否在住', default=True)

    class Meta:
        verbose_name = '住宿学生'
        verbose_name_plural = '住宿学生'
        ordering = ['student_no']

    def __str__(self):
        return '%s（%s）' % (self.name, self.student_no)


class PriceRule(models.Model):
    """业务规则表：阶梯电价方案"""
    rule_name = models.CharField('方案名称', max_length=50, unique=True)
    unit_price = models.DecimalField('第一档电价（元/度）', max_digits=6, decimal_places=2, default=Decimal('0.55'))
    tier1_limit = models.DecimalField('第一档上限（度）', max_digits=10, decimal_places=2, default=Decimal('100.00'))
    tier2_limit = models.DecimalField('第二档上限（度）', max_digits=10, decimal_places=2, default=Decimal('200.00'))
    tier2_price = models.DecimalField('第二档电价（元/度）', max_digits=6, decimal_places=2, default=Decimal('0.60'))
    tier3_price = models.DecimalField('第三档电价（元/度）', max_digits=6, decimal_places=2, default=Decimal('0.65'))
    effective_date = models.DateField('生效日期', default=date.today)
    description = models.TextField('说明', blank=True, null=True)
    manager = models.ForeignKey(Manager, on_delete=models.PROTECT, verbose_name='制定人')

    class Meta:
        verbose_name = '电价方案'
        verbose_name_plural = '电价方案'
        ordering = ['-effective_date']

    def __str__(self):
        return self.rule_name

    def clean(self):
        if self.tier1_limit is not None and self.tier2_limit is not None:
            if self.tier2_limit <= self.tier1_limit:
                raise ValidationError({'tier2_limit': '第二档上限必须大于第一档上限'})

    def calculate_amount(self, usage):
        """按阶梯电价计算电费：第一档内按 unit_price，超出部分按第二档、第三档。"""
        usage = Decimal(usage)
        t1 = min(usage, self.tier1_limit)
        t2 = min(max(usage - self.tier1_limit, Decimal('0')), max(self.tier2_limit - self.tier1_limit, Decimal('0')))
        t3 = max(usage - self.tier2_limit, Decimal('0'))
        amount = t1 * self.unit_price + t2 * self.tier2_price + t3 * self.tier3_price
        return amount.quantize(Decimal('0.01'))


class Bill(models.Model):
    """核心业务单据表：电费账单"""
    STATUS_CHOICES = [('未缴费', '未缴费'), ('已缴费', '已缴费'), ('逾期', '逾期')]

    bill_no = models.CharField('账单编号', max_length=30, primary_key=True)
    room = models.ForeignKey(DormRoom, on_delete=models.PROTECT, verbose_name='宿舍')
    cycle = models.CharField('计费周期', max_length=20)
    price_rule = models.ForeignKey(PriceRule, on_delete=models.PROTECT, verbose_name='电价方案')
    last_reading = models.DecimalField('上月读数（度）', max_digits=10, decimal_places=2, default=Decimal('0'))
    current_reading = models.DecimalField('本月读数（度）', max_digits=10, decimal_places=2, default=Decimal('0'))
    usage = models.DecimalField('用电量（度）', max_digits=10, decimal_places=2, default=Decimal('0'), editable=False)
    unit_price = models.DecimalField('第一档电价（元/度）', max_digits=6, decimal_places=2, default=Decimal('0'), editable=False)
    amount = models.DecimalField('应缴金额（元）', max_digits=10, decimal_places=2, default=Decimal('0'), editable=False)
    due_date = models.DateField('缴费截止日期', default=date.today)
    status = models.CharField('缴费状态', max_length=10, choices=STATUS_CHOICES, default='未缴费')
    issued_by = models.ForeignKey(Manager, on_delete=models.PROTECT, verbose_name='开单宿管员')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '电费账单'
        verbose_name_plural = '电费账单'
        ordering = ['-created_at']
        unique_together = ('room', 'cycle')
        constraints = [
            models.CheckConstraint(check=models.Q(current_reading__gte=models.F('last_reading')),
                                   name='bill_current_gte_last'),
        ]

    def clean(self):
        if self.current_reading is not None and self.last_reading is not None:
            if self.current_reading < self.last_reading:
                raise ValidationError({'current_reading': '本月读数不能小于上月读数'})

    def save(self, *args, **kwargs):
        """自动计算：用电量 = 本月读数 - 上月读数；金额按阶梯电价方案计算。"""
        if self.price_rule_id:
            self.unit_price = self.price_rule.unit_price
        if self.current_reading is not None and self.last_reading is not None:
            self.usage = self.current_reading - self.last_reading
            if self.price_rule_id:
                self.amount = self.price_rule.calculate_amount(self.usage)
            else:
                self.amount = (self.usage * self.unit_price).quantize(Decimal('0.01'))
        super().save(*args, **kwargs)

    def __str__(self):
        return self.bill_no


class PaymentRecord(models.Model):
    """状态跟踪表：缴费记录（记录账单的缴费情况）"""
    METHOD_CHOICES = [
        ('微信', '微信'), ('支付宝', '支付宝'), ('银行卡', '银行卡'),
        ('现金', '现金'), ('其他', '其他'),
    ]

    payment_no = models.CharField('缴费单号', max_length=30, primary_key=True)
    bill = models.ForeignKey(Bill, on_delete=models.PROTECT, verbose_name='对应账单')
    pay_time = models.DateTimeField('缴费时间', default=timezone.now)
    amount = models.DecimalField('缴费金额（元）', max_digits=10, decimal_places=2)
    method = models.CharField('缴费方式', max_length=10, choices=METHOD_CHOICES, default='微信')
    operator = models.ForeignKey(Manager, on_delete=models.PROTECT, verbose_name='收费员')
    remark = models.TextField('备注', blank=True, null=True)

    class Meta:
        verbose_name = '缴费记录'
        verbose_name_plural = '缴费记录'
        ordering = ['-pay_time']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # 缴费金额达到应缴金额后，账单状态自动置为“已缴费”
        if self.bill_id and self.amount is not None and self.amount >= self.bill.amount:
            Bill.objects.filter(pk=self.bill_id).exclude(status='已缴费').update(status='已缴费')

    def __str__(self):
        return self.payment_no


class ServiceTask(models.Model):
    """关联调度表：抄表/催缴任务，同时关联账单、宿舍、宿管员"""
    TASK_TYPE_CHOICES = [
        ('抄表', '抄表'), ('催缴', '催缴'), ('复核', '复核'), ('维修', '维修'),
    ]
    STATUS_CHOICES = [('待处理', '待处理'), ('处理中', '处理中'), ('已完成', '已完成')]

    task_no = models.CharField('任务编号', max_length=30, primary_key=True)
    bill = models.ForeignKey(Bill, on_delete=models.PROTECT, verbose_name='关联账单')
    room = models.ForeignKey(DormRoom, on_delete=models.PROTECT, verbose_name='涉及宿舍')
    manager = models.ForeignKey(Manager, on_delete=models.PROTECT, verbose_name='执行人')
    task_type = models.CharField('任务类型', max_length=10, choices=TASK_TYPE_CHOICES, default='抄表')
    plan_date = models.DateField('计划日期', default=date.today)
    status = models.CharField('任务状态', max_length=10, choices=STATUS_CHOICES, default='待处理')
    result = models.TextField('处理结果', blank=True, null=True)

    class Meta:
        verbose_name = '抄表催缴任务'
        verbose_name_plural = '抄表催缴任务'
        ordering = ['-plan_date']

    def __str__(self):
        return self.task_no


class Notice(models.Model):
    """通知公告表：电费通知、缴费提醒等"""
    title = models.CharField('公告标题', max_length=100, unique=True)
    contents = models.TextField('公告内容')
    i_time = models.DateTimeField('发布时间', default=timezone.now)
    manager = models.ForeignKey(Manager, on_delete=models.PROTECT, verbose_name='发布人')
    is_top = models.BooleanField('是否置顶', default=False)

    class Meta:
        verbose_name = '通知公告'
        verbose_name_plural = '通知公告'
        ordering = ['-is_top', '-i_time']

    def __str__(self):
        return self.title


class RechargeRecord(models.Model):
    """电费充值记录：充值成功后自动累加到宿舍电费余额"""
    METHOD_CHOICES = PaymentRecord.METHOD_CHOICES

    recharge_no = models.CharField('充值单号', max_length=30, primary_key=True)
    room = models.ForeignKey(DormRoom, on_delete=models.PROTECT, verbose_name='充值宿舍')
    amount = models.DecimalField('充值金额（元）', max_digits=10, decimal_places=2)
    pay_time = models.DateTimeField('充值时间', default=timezone.now)
    method = models.CharField('支付方式', max_length=10, choices=METHOD_CHOICES, default='微信')
    operator = models.ForeignKey(Manager, on_delete=models.PROTECT, verbose_name='经办宿管员')
    remark = models.TextField('备注', blank=True, null=True)

    class Meta:
        verbose_name = '充值记录'
        verbose_name_plural = '充值记录'
        ordering = ['-pay_time']

    def save(self, *args, **kwargs):
        old = None
        if self.pk:
            old = RechargeRecord.objects.filter(pk=self.pk).values('room_id', 'amount').first()
        super().save(*args, **kwargs)
        if old is None:
            DormRoom.objects.filter(pk=self.room_id).update(balance=F('balance') + self.amount)
        else:
            if old['room_id'] == self.room_id:
                delta = self.amount - old['amount']
                if delta:
                    DormRoom.objects.filter(pk=self.room_id).update(balance=F('balance') + delta)
            else:
                DormRoom.objects.filter(pk=old['room_id']).update(balance=F('balance') - old['amount'])
                DormRoom.objects.filter(pk=self.room_id).update(balance=F('balance') + self.amount)

    def __str__(self):
        return self.recharge_no


class RepairOrder(models.Model):
    """报修工单：关联宿舍、报修学生和维修负责人"""
    FAULT_CHOICES = [
        ('电路故障', '电路故障'), ('灯具损坏', '灯具损坏'), ('插座损坏', '插座损坏'),
        ('空调故障', '空调故障'), ('电表故障', '电表故障'), ('其他', '其他'),
    ]
    STATUS_CHOICES = [('待派单', '待派单'), ('维修中', '维修中'), ('已完成', '已完成')]

    repair_no = models.CharField('报修单号', max_length=30, primary_key=True)
    room = models.ForeignKey(DormRoom, on_delete=models.PROTECT, verbose_name='报修宿舍')
    reporter = models.ForeignKey(Student, on_delete=models.PROTECT, verbose_name='报修学生')
    manager = models.ForeignKey(Manager, on_delete=models.PROTECT, verbose_name='维修负责人')
    fault_type = models.CharField('故障类型', max_length=20, choices=FAULT_CHOICES, default='其他')
    description = models.TextField('故障描述')
    report_time = models.DateTimeField('报修时间', default=timezone.now)
    status = models.CharField('处理状态', max_length=10, choices=STATUS_CHOICES, default='待派单')
    finish_time = models.DateTimeField('完成时间', blank=True, null=True)
    result = models.TextField('处理结果', blank=True, null=True)

    class Meta:
        verbose_name = '报修工单'
        verbose_name_plural = '报修工单'
        ordering = ['-report_time']

    def __str__(self):
        return self.repair_no
