"""
Django settings for dorm_system project.
宿舍电费管理系统
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
# 云端可将该目录挂载为持久化卷，数据库与上传图片统一放在这里
DATA_DIR = Path(os.environ.get('DJANGO_DATA_DIR', str(BASE_DIR)))

SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'dorm-electricity-system-course-design-secret-key-2026',
)
DEBUG = os.environ.get('DJANGO_DEBUG', '0') == '1'
# 允许通过本机、局域网 IP 或其他主机名访问，方便同学和老师直接打开系统
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('DJANGO_ALLOWED_HOSTS', '*').split(',')
    if host.strip()
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'xadmin',
    'crispy_forms',
    'reversion',
    'electric.apps.ElectricConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'dorm_system.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'electric.context_processors.brand',
            ],
        },
    },
]

WSGI_APPLICATION = 'dorm_system.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': DATA_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_L10N = True
USE_TZ = False

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# ===== 个性化品牌配置（改这里即可换学校名/站点名） =====
ELECTRIC_BRAND = {
    'name': '明理公寓电费管理系统',
    'short': '明理电务',
    'slogan': '每一度电，都算得明明白白',
    'school': '明理学院后勤保障处',
    'footer': '明理学院后勤保障处 · 宿舍电费管理系统',
    'primary': '#0f766e',
    'accent': '#f59e0b',
}

# 媒体文件（宿舍照片上传）
MEDIA_URL = '/media/'
MEDIA_ROOT = DATA_DIR / 'media'

# 云端反向代理通常以 HTTPS 对外提供服务
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Xadmin 主题模板包
CRISPY_TEMPLATE_PACK = 'bootstrap3'

LOGIN_REDIRECT_URL = '/xadmin/'
LOGOUT_REDIRECT_URL = '/xadmin/login/'
