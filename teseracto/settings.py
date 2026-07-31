from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-vjkk^)&yre^xo+9mz2ko%9^re7w4y9t57-)gut-j2njv&d#$i@'

DEBUG = True

ALLOWED_HOSTS = []

X_FRAME_OPTIONS = 'SAMEORIGIN'


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',    
    'empresa',    
    'auditoria',       
    'menu',  
    'usuario',
    'caja', 
    'inventario', 
    'ventas',
    'asistente',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'teseracto.middleware.PasswordChangeMiddleware',
    'teseracto.middleware.SecurityHeadersMiddleware',
    'teseracto.middleware.InputSanitizationMiddleware',
]

ROOT_URLCONF = 'teseracto.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / "plantilla"
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'menu.context_processors.menus_context',
                'empresa.context_processors.empresa_logo',
            ],
        },
    },
]

WSGI_APPLICATION = 'teseracto.wsgi.application'
AUTH_USER_MODEL = 'usuario.Persona'
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard_admin'
LOGOUT_REDIRECT_URL = 'login'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'teseracto',
        'USER': 'postgres',
        'PASSWORD': 'SebasM23',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'jhonnatanporras23@gmail.com'
EMAIL_HOST_PASSWORD = 'extx dkbk egpc qqgk'
DEFAULT_FROM_EMAIL = 'jhonnatanporras23@gmail.com'

SITE_NAME = 'Teseracto Engine'
SITE_URL = 'http://localhost:8000'

LANGUAGE_CODE = 'es'

TIME_ZONE = 'America/Guayaquil'

USE_I18N = True

USE_TZ = True

STATIC_URL = 'static/'

STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

STATICFILES_DIRS = [BASE_DIR / 'static/']

MEDIA_URL='/media/'
MEDIA_ROOT=(os.path.join(BASE_DIR,'media/'))
