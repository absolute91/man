from django.conf import settings
from django.contrib import admin
from django.urls import path, re_path
from django.views.static import serve as media_serve
import xadmin

from electric import views as public_views

xadmin.autodiscover()

urlpatterns = [
    path('', public_views.public_index, name='public_index'),
    path('query/', public_views.bill_query, name='public_query'),
    path('board/', public_views.dashboard_board, name='public_board'),
    path('room/<str:room_no>/', public_views.room_profile, name='room_profile'),
    path('calculator/', public_views.calculator, name='public_calculator'),
    path('repair/', public_views.repair_request, name='public_repair'),
    path('xadmin/', xadmin.site.urls),
    path('admin/', admin.site.urls),
] + [
    # DEBUG=False 时仍提供上传头像/宿舍照片等媒体文件访问（课程演示环境）
    re_path(r'^media/(?P<path>.*)$', media_serve, {'document_root': settings.MEDIA_ROOT}),
]
