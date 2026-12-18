from django.conf import settings
import xadmin
from xadmin.views import CommAdminView, LoginView

from .models import (
    Building, Manager, DormRoom, Student, PriceRule,
    Bill, PaymentRecord, ServiceTask, Notice,
    RechargeRecord, RepairOrder,
)

BRAND = settings.ELECTRIC_BRAND


class GlobalSetting(CommAdminView):
    site_title = BRAND['name']
    site_footer = BRAND['footer'] + ' · 课程设计作品'
    menu_style = 'accordion'


xadmin.site.register(CommAdminView, GlobalSetting)


class CustomLoginView(LoginView):
    title = BRAND['name'] + ' · 登录'


xadmin.site.register(LoginView, CustomLoginView)


class BuildingAdmin:
    list_display = ('building_name', 'campus', 'building_type', 'address', 'floors', 'remark')
    search_fields = ('building_name', 'campus', 'building_type', 'address')
    list_filter = ('campus', 'building_type', 'floors')
    ordering = ('campus', 'building_name')
    list_per_page = 15


class ManagerAdmin:
    list_display = ('staff_no', 'staff_name', 'gender', 'phone', 'building')
    search_fields = ('staff_no', 'staff_name', 'phone')
    list_filter = ('gender', 'building')
    ordering = ('staff_no',)
    list_per_page = 15


class DormRoomAdmin:
    list_display = ('room_no', 'building', 'floor', 'capacity', 'meter_no', 'balance', 'warning_threshold', 'photo')
    search_fields = ('room_no', 'meter_no', 'building__building_name')
    list_filter = ('building', 'floor')
    ordering = ('building', 'room_no')
    list_per_page = 15


class StudentAdmin:
    list_display = ('student_no', 'name', 'gender', 'major', 'room', 'is_living', 'phone')
    search_fields = ('student_no', 'name', 'phone', 'major')
    list_filter = ('gender', 'is_living', 'room__building')
    ordering = ('student_no',)
    list_per_page = 15


class PriceRuleAdmin:
    list_display = ('rule_name', 'unit_price', 'tier1_limit', 'tier2_limit', 'tier2_price', 'tier3_price', 'effective_date', 'manager')
    search_fields = ('rule_name',)
    list_filter = ('effective_date', 'manager')
    ordering = ('-effective_date',)
    list_per_page = 15


class BillAdmin:
    list_display = ('bill_no', 'room', 'cycle', 'usage', 'unit_price', 'amount', 'due_date', 'status', 'issued_by')
    search_fields = ('bill_no', 'room__room_no', 'cycle')
    list_filter = ('status', 'cycle', 'room__building')
    ordering = ('-created_at',)
    list_per_page = 15


class PaymentRecordAdmin:
    list_display = ('payment_no', 'bill', 'pay_time', 'amount', 'method', 'operator')
    search_fields = ('payment_no', 'bill__bill_no')
    list_filter = ('method', 'pay_time')
    ordering = ('-pay_time',)
    list_per_page = 15


class ServiceTaskAdmin:
    list_display = ('task_no', 'bill', 'room', 'manager', 'task_type', 'plan_date', 'status')
    search_fields = ('task_no', 'bill__bill_no', 'room__room_no')
    list_filter = ('task_type', 'status', 'plan_date')
    ordering = ('-plan_date',)
    list_per_page = 15


class NoticeAdmin:
    list_display = ('title', 'manager', 'i_time', 'is_top')
    search_fields = ('title', 'contents')
    list_filter = ('is_top', 'manager')
    ordering = ('-is_top', '-i_time')
    list_per_page = 15


class RechargeRecordAdmin:
    list_display = ('recharge_no', 'room', 'amount', 'pay_time', 'method', 'operator')
    search_fields = ('recharge_no', 'room__room_no')
    list_filter = ('method', 'pay_time', 'room__building')
    ordering = ('-pay_time',)
    list_per_page = 15


class RepairOrderAdmin:
    list_display = ('repair_no', 'room', 'reporter', 'fault_type', 'report_time', 'status', 'manager')
    search_fields = ('repair_no', 'room__room_no', 'reporter__name', 'fault_type')
    list_filter = ('fault_type', 'status', 'report_time')
    ordering = ('-report_time',)
    list_per_page = 15


xadmin.site.register(Building, BuildingAdmin)
xadmin.site.register(Manager, ManagerAdmin)
xadmin.site.register(DormRoom, DormRoomAdmin)
xadmin.site.register(Student, StudentAdmin)
xadmin.site.register(PriceRule, PriceRuleAdmin)
xadmin.site.register(Bill, BillAdmin)
xadmin.site.register(PaymentRecord, PaymentRecordAdmin)
xadmin.site.register(ServiceTask, ServiceTaskAdmin)
xadmin.site.register(Notice, NoticeAdmin)
xadmin.site.register(RechargeRecord, RechargeRecordAdmin)
xadmin.site.register(RepairOrder, RepairOrderAdmin)
