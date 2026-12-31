import importlib.util
import os
from datetime import timedelta

from celery.schedules import crontab
from django.utils.translation import gettext_lazy as _

DEBUG = True
HAS_CHANNELS = importlib.util.find_spec("channels") is not None
HAS_DAPHNE = importlib.util.find_spec("daphne") is not None

DATA_UPLOAD_MAX_MEMORY_SIZE = None
FILE_UPLOAD_MAX_MEMORY_SIZE = 0

# PORTAL NAME, this is the portal title and
# is also shown on several places as emails
PORTAL_NAME = "MediaVMS"
PORTAL_DESCRIPTION = ""
TIME_ZONE = "America/Santiago"

# who can add media
# valid options include 'all', 'email_verified', 'advancedUser'
CAN_ADD_MEDIA = "all"

# who can comment
# valid options include 'all', 'email_verified', 'advancedUser'
CAN_COMMENT = "advancedUser"

# valid choices here are 'public', 'private', 'unlisted
PORTAL_WORKFLOW = "private"

# valid values: 'light', 'dark'.
DEFAULT_THEME = "light"


# These are passed on every request
# if set to False will not fetch external content
# this is only for the static files, as fonts/css/js files loaded from CDNs
# not for user uploaded media!
LOAD_FROM_CDN = False
LOGIN_ALLOWED = True  # whether the login button appears
REGISTER_ALLOWED = os.getenv("USERS_CAN_SELF_REGISTER", "false").lower() in ("1", "true", "yes")  # whether the register button appears
UPLOAD_MEDIA_ALLOWED = True  # whether the upload media button appears
CAN_LIKE_MEDIA = True  # whether the like media appears
CAN_DISLIKE_MEDIA = True  # whether the dislike media appears
CAN_REPORT_MEDIA = False  # whether the report media appears
CAN_SHARE_MEDIA = True   # whether the share media appears
# how many times an item need be reported
# to get to private state automatically
REPORTED_TIMES_THRESHOLD = 10
ALLOW_ANONYMOUS_ACTIONS = ["watch"]  # need be a list

# experimental functionality for user ratings - does not work
ALLOW_RATINGS = False
ALLOW_RATINGS_CONFIRMED_EMAIL_ONLY = True

# ip of the server should be part of this
ALLOWED_HOSTS = ["*", "mediacms.io", "127.0.0.1", "localhost"]

FRONTEND_HOST = "https://rodevms.hnode.cl"
# this variable - along with SSL_FRONTEND_HOST is used on several places
# as email where a URL need appear etc

# FRONTEND_HOST needs an http prefix - at the end of the file
# there's a conversion to https with the SSL_FRONTEND_HOST env
INTERNAL_IPS = "127.0.0.1"

# settings that are related with UX/appearance
# whether a featured item appears enlarged with player on index page
VIDEO_PLAYER_FEATURED_VIDEO_ON_INDEX_PAGE = False

PRE_UPLOAD_MEDIA_MESSAGE = ""

# Optional CSS colors for the main navigation chrome. Leave empty to use theme defaults.
TOPBAR_BACKGROUND_COLOR = os.getenv("TOPBAR_BACKGROUND_COLOR", "")
SIDEBAR_BACKGROUND_COLOR = os.getenv("SIDEBAR_BACKGROUND_COLOR", "")
BODY_BACKGROUND_COLOR = os.getenv("BODY_BACKGROUND_COLOR", "")
BUTTON_BACKGROUND_COLOR = os.getenv("BUTTON_BACKGROUND_COLOR", "")
BUTTON_BACKGROUND_HOVER_COLOR = os.getenv("BUTTON_BACKGROUND_HOVER_COLOR", "")

# email settings
DEFAULT_FROM_EMAIL = "info@vms.grupoz.cl"
EMAIL_HOST_PASSWORD = "nZJ6HRbxcQNVDItp"
EMAIL_HOST_USER = "zaterio@gmail.com"
EMAIL_USE_TLS = True
SERVER_EMAIL = DEFAULT_FROM_EMAIL
EMAIL_HOST = "smtp-relay.brevo.com"
EMAIL_PORT = 587
ADMIN_EMAIL_LIST = ["admin@vms.grupoz.cl","luis.andrade@grupoz.cl"]


MEDIA_IS_REVIEWED = True  # whether an admin needs to review a media file.
# By default consider this is not needed.
# If set to False, then each new media need be reviewed otherwise
# it won't appear on public listings

# if set to True the url for original file is returned to the API.
SHOW_ORIGINAL_MEDIA = True
# Keep in mind that nginx will serve the file unless there's
# some authentication taking place. Check nginx file and setup a
# basic http auth user/password if you want to restrict access

MAX_MEDIA_PER_PLAYLIST = 70
# bytes, size of uploaded media
UPLOAD_MAX_SIZE = 1468 * 1024 * 1000 * 5

MAX_CHARS_FOR_COMMENT = 10000  # so that it doesn't end up huge
TIMESTAMP_IN_TIMEBAR = False  # shows timestamped comments in the timebar for videos
ALLOW_MENTION_IN_COMMENTS = False  # allowing to mention other users with @ in the comments

# valid options: content, author
RELATED_MEDIA_STRATEGY = "content"

# Whether or not to generate a sitemap.xml listing the pages on the site (default: False)
GENERATE_SITEMAP = False

USE_I18N = True
USE_L10N = True
USE_TZ = True
SITE_ID = 1

# protection agains anonymous users
# per ip address limit, for actions as like/dislike/report
TIME_TO_ACTION_ANONYMOUS = 10 * 60

# django-allauth settings
ACCOUNT_SESSION_REMEMBER = True
ACCOUNT_LOGIN_METHODS = {"username", "email"}
ACCOUNT_EMAIL_REQUIRED = True  # new users need to specify email
ACCOUNT_EMAIL_VERIFICATION = "optional"  # 'mandatory' 'none'
ACCOUNT_LOGIN_ON_EMAIL_CONFIRMATION = True
ACCOUNT_USERNAME_MIN_LENGTH = "4"
ACCOUNT_ADAPTER = "users.adapter.MyAccountAdapter"
ACCOUNT_SIGNUP_FORM_CLASS = "users.forms.SignupForm"
ACCOUNT_USERNAME_VALIDATORS = "users.validators.custom_username_validators"
ACCOUNT_SIGNUP_PASSWORD_ENTER_TWICE = False
ACCOUNT_USERNAME_REQUIRED = True
ACCOUNT_LOGIN_ON_PASSWORD_RESET = True
ACCOUNT_EMAIL_CONFIRMATION_EXPIRE_DAYS = 1
# registration won't be open, might also consider to remove links for register
USERS_CAN_SELF_REGISTER = REGISTER_ALLOWED

RESTRICTED_DOMAINS_FOR_USER_REGISTRATION = ["xxx.com", "emaildomainwhatever.com"]

# Comma separated list of domains:  ["organization.com", "private.organization.com", "org2.com"]
# Empty list disables.
ALLOWED_DOMAINS_FOR_USER_REGISTRATION = []

# django rest settings
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
        "rest_framework.authentication.TokenAuthentication",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
}


SECRET_KEY = "2dii4cog7k=5n37$fz)8dst)kg(s3&10)^qa*gv(kk+nv-z&cu"
# TODO: this needs to be changed!

TEMP_DIRECTORY = "/tmp"  # Don't use a temp directory inside BASE_DIR!!!
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_URL = "/static/"  # where js/css files are stored on the filesystem
MEDIA_URL = "/media/"  # URL where static files are served from the server
STATIC_ROOT = BASE_DIR + "/static/"
# where uploaded + encoded media are stored
MEDIA_ROOT = BASE_DIR + "/media_files/"

_test_mode_env = (os.getenv("TEST_MODE", "") or "").strip().lower()
TEST_MODE = _test_mode_env in {"1", "true", "yes", "y", "on"}

# En modo test mantenemos uploads de video en el filesystem local y evitamos
# entregar URLs VOD externas al frontend.
VIDEO_UPLOADS_USE_LOCAL_STORAGE = TEST_MODE
VIDEO_PLAYBACK_USE_LOCAL_URLS = TEST_MODE

# these used to be os.path.join(MEDIA_ROOT, "folder/") but update to
# Django 3.1.9 requires not absolute paths to be utilized...

MEDIA_UPLOAD_DIR = "original/"
MEDIA_ENCODING_DIR = "encoded/"
THUMBNAIL_UPLOAD_DIR = f"{MEDIA_UPLOAD_DIR}/thumbnails/"
SUBTITLES_UPLOAD_DIR = f"{MEDIA_UPLOAD_DIR}/subtitles/"
HLS_DIR = os.path.join(MEDIA_ROOT, "hls/")
MEDIA_STORAGE_LIMIT_GB = float(os.getenv("MEDIA_STORAGE_LIMIT_GB", "1000"))
LIVE_RECORD_SYNC_ENABLED = (os.getenv("LIVE_RECORD_SYNC_ENABLED", "true") or "").strip().lower() in {"1", "true", "yes", "y", "on"}
LIVE_RECORD_SYNC_USERNAME = os.getenv("LIVE_RECORD_SYNC_USERNAME", os.getenv("ADMIN_USER", "admin"))
LIVE_RECORD_SYNC_FOLDER = os.getenv("LIVE_RECORD_SYNC_FOLDER", os.path.join(MEDIA_ROOT, "live_record"))
LIVE_RECORD_SYNC_MIN_AGE_SECONDS = int((os.getenv("LIVE_RECORD_SYNC_MIN_AGE_SECONDS", "30") or "30").strip())
LIVE_RECORD_SYNC_SCHEDULE_SECONDS = int((os.getenv("LIVE_RECORD_SYNC_SCHEDULE_SECONDS", "60") or "60").strip())
LIVE_RECORD_SYNC_PUBLISH = (os.getenv("LIVE_RECORD_SYNC_PUBLISH", "false") or "").strip().lower() in {"1", "true", "yes", "y", "on"}
LIVE_RECORD_SYNC_REVIEWED = (os.getenv("LIVE_RECORD_SYNC_REVIEWED", "true") or "").strip().lower() in {"1", "true", "yes", "y", "on"}

FFMPEG_COMMAND = "ffmpeg"  # this is the path
FFPROBE_COMMAND = "ffprobe"  # this is the path
MP4HLS = "mp4hls"

MASK_IPS_FOR_ACTIONS = True

# --- CDN balancer (GeoLite2 ASN + City) ---
# Habilita balanceo por IP para hosts VOD/LIVE (ver files/cdn_balancer.py)
CDN_BALANCER_ENABLED = False
CDN_BALANCER_CACHE_TTL_SECONDS = 60 * 60  # 1 hora
CDN_BALANCER_FALLBACK_TO_CDN = os.getenv("CDN_BALANCER_FALLBACK_TO_CDN", "true").lower() in ("1", "true", "yes", "on")
CDN_BALANCER_FALLBACK_VOD_HOST = os.getenv("CDN_BALANCER_FALLBACK_VOD_HOST", "claro-vtrlolla-vod.cl.cdnz.cl")
CDN_BALANCER_FALLBACK_LIVE_HOST = os.getenv("CDN_BALANCER_FALLBACK_LIVE_HOST", "claro.02.cl.cdnz.cl")

# Rutas a bases MaxMind (mmdb).
# Por defecto, se buscan en "<BASE_DIR>/geoip/" (carpeta del proyecto).
# También puedes sobreescribirlas con env vars si lo necesitas.
_default_city_mmdb = os.path.join(BASE_DIR, "geoip", "GeoLite2-City.mmdb")
_default_asn_mmdb = os.path.join(BASE_DIR, "geoip", "GeoLite2-ASN.mmdb")

CDN_BALANCER_CITY_DB_PATH = os.getenv("CDN_BALANCER_CITY_DB_PATH", _default_city_mmdb)
CDN_BALANCER_ASN_DB_PATH = os.getenv("CDN_BALANCER_ASN_DB_PATH", _default_asn_mmdb)

# Debug del balancer (solo para pruebas):
# - `CDN_BALANCER_DEBUG=1` (env var) o `?balancer_debug=1` en la URL (ver files/views.py)
_cdn_balancer_debug_env = (os.getenv("CDN_BALANCER_DEBUG", "") or "").strip().lower()
CDN_BALANCER_DEBUG = _cdn_balancer_debug_env in {"1", "true", "yes", "y", "on"}

# Si el archivo no existe, desactivamos ese lookup para evitar reintentos.
if not os.path.exists(CDN_BALANCER_CITY_DB_PATH):
    CDN_BALANCER_CITY_DB_PATH = ""
if not os.path.exists(CDN_BALANCER_ASN_DB_PATH):
    CDN_BALANCER_ASN_DB_PATH = ""

# Defaults/fallbacks Wowza
WOWZA_HOST_DEFAULT = os.getenv("WOWZA_HOST_DEFAULT", "scl.edge.grupoz.cl")
# Host propio para VOD. Vacío = usa WOWZA_HOST_DEFAULT (no afecta al vivo).
WOWZA_VOD_HOST = os.getenv("WOWZA_VOD_HOST", "")
# Firma las URLs VOD con SecureToken v2 usando WOWZA_VOD_SECRET.
WOWZA_VOD_SECURE_TOKEN_ENABLED = os.getenv("WOWZA_VOD_SECURE_TOKEN_ENABLED", "false").lower() in ("1", "true", "yes", "on")
WOWZA_TOKEN_NAME = os.getenv("WOWZA_TOKEN_NAME", "wowzatoken")
WOWZA_SECURE_TOKEN_ENABLED = os.getenv("WOWZA_SECURE_TOKEN_ENABLED", "true").lower() in ("1", "true", "yes", "on")
WOWZA_SECURE_TOKEN_HASH_ALGORITHM = os.getenv("WOWZA_SECURE_TOKEN_HASH_ALGORITHM", "SHA-256")
WOWZA_SECURE_TOKEN_TTL_SECONDS = int(os.getenv("WOWZA_SECURE_TOKEN_TTL_SECONDS", "86400"))
WOWZA_LIVE_SECRET = os.getenv("WOWZA_LIVE_SECRET", "a3e69479cda106ac")
WOWZA_VOD_SECRET = os.getenv("WOWZA_VOD_SECRET", "45c2a1f252003a0a")
WOWZA_LIVE_CHAT_ENABLED = os.getenv("WOWZA_LIVE_CHAT_ENABLED", "true").lower() in ("1", "true", "yes", "on")
WOWZA_LIVE_CHAT_MAX_LENGTH = int(os.getenv("WOWZA_LIVE_CHAT_MAX_LENGTH", "500"))
WOWZA_LIVE_CHAT_HISTORY_LIMIT = int(os.getenv("WOWZA_LIVE_CHAT_HISTORY_LIMIT", "50"))
WOWZA_ADMIN_API_BASE = os.getenv(
    "WOWZA_ADMIN_API_BASE",
    f"http://{WOWZA_HOST_DEFAULT}:8087/v2/servers/_defaultServer_/vhosts/_defaultVHost_",
)
WOWZA_ADMIN_USERNAME = os.getenv("WOWZA_ADMIN_USERNAME", "wowadmingz")
WOWZA_ADMIN_PASSWORD = os.getenv("WOWZA_ADMIN_PASSWORD", "hgBHF8NqsT")
WOWZA_ADMIN_TIMEOUT_SECONDS = int(os.getenv("WOWZA_ADMIN_TIMEOUT_SECONDS", "5"))
WOWZA_APP_STORAGE_ROOT = os.getenv("WOWZA_APP_STORAGE_ROOT", "/nas")
WOWZA_STREAMING_FILE_DIRECTORY = os.getenv("WOWZA_STREAMING_FILE_DIRECTORY", "/mediavms/rodeovms/live_record")
WOWZA_MAX_APPLICATIONS = int(os.getenv("WOWZA_MAX_APPLICATIONS", "10"))
WOWZA_RECORD_ALL_INCOMING_STREAMS_ENABLED = os.getenv(
    "WOWZA_RECORD_ALL_INCOMING_STREAMS_ENABLED", "true"
).lower() in ("1", "true", "yes", "on")
WOWZA_RECORD_SEGMENT_BY_DURATION_ENABLED = os.getenv(
    "WOWZA_RECORD_SEGMENT_BY_DURATION_ENABLED", "true"
).lower() in ("1", "true", "yes", "on")
WOWZA_RECORD_SEGMENT_DURATION_SECONDS = int(os.getenv("WOWZA_RECORD_SEGMENT_DURATION_SECONDS", "900"))
WOWZA_PUBLISH_AUTH_METHOD = os.getenv("WOWZA_PUBLISH_AUTH_METHOD", "digest")
WOWZA_PUBLISH_PASSWORD_FILE = os.getenv("WOWZA_PUBLISH_PASSWORD_FILE", "")
WOWZA_PUSH_PUBLISH_ENTRY_NAME = os.getenv("WOWZA_PUSH_PUBLISH_ENTRY_NAME", "live")
WOWZA_PUSH_PUBLISH_PROFILE = os.getenv("WOWZA_PUSH_PUBLISH_PROFILE", "rtmp")
WOWZA_PUSH_PUBLISH_APPLICATION = os.getenv("WOWZA_PUSH_PUBLISH_APPLICATION", "miradio2restream")
WOWZA_PUSH_PUBLISH_DESTINATION_NAME = os.getenv("WOWZA_PUSH_PUBLISH_DESTINATION_NAME", "wowzastreamingengine")
WOWZA_PUSH_PUBLISH_HOST = os.getenv("WOWZA_PUSH_PUBLISH_HOST", WOWZA_HOST_DEFAULT)
WOWZA_PUSH_PUBLISH_STREAM_NAME = os.getenv("WOWZA_PUSH_PUBLISH_STREAM_NAME", "live")
WOWZA_RECORD_STREAM_NAME = os.getenv("WOWZA_RECORD_STREAM_NAME", WOWZA_PUSH_PUBLISH_STREAM_NAME)

# VOD por SMIL (si tu Wowza VOD expone playlists por SMIL)
WOWZA_VOD_SMIL_PATH_TEMPLATE = os.getenv(
    "WOWZA_VOD_SMIL_PATH_TEMPLATE",
    "mediavms-development/smil:{media_id}.smil/playlist.m3u8",
)
# how many seconds a process in running state without reporting progress is
# considered as stale...unfortunately v9 seems to not include time
# some times so raising this high
RUNNING_STATE_STALE = 60 * 60 * 2

FRIENDLY_TOKEN_LEN = 9

# for videos, after that duration get split into chunks
# and encoded independently
CHUNKIZE_VIDEO_DURATION = 60 * 5
# aparently this has to be smaller than VIDEO_CHUNKIZE_DURATION
VIDEO_CHUNKS_DURATION = 60 * 4

# always get these two, even if upscaling
MINIMUM_RESOLUTIONS_TO_ENCODE = [240, 360]

# default settings for notifications
# not all of them are implemented

USERS_NOTIFICATIONS = {
    "MEDIA_ADDED": True,  # in use
    "MEDIA_ENCODED": False,  # not implemented
    "MEDIA_REPORTED": True,  # in use
}

ADMINS_NOTIFICATIONS = {
    "NEW_USER": True,  # in use
    "MEDIA_ADDED": True,  # in use
    "MEDIA_ENCODED": False,  # not implemented
    "MEDIA_REPORTED": True,  # in use
}


# this is for fineuploader - media uploads
UPLOAD_DIR = "uploads/"
CHUNKS_DIR = "chunks/"

# number of files to upload using fineuploader at once
UPLOAD_MAX_FILES_NUMBER = 100
CONCURRENT_UPLOADS = True
CHUNKS_DONE_PARAM_NAME = "done"
FILE_STORAGE = (
    "django.core.files.storage.FileSystemStorage"
    if VIDEO_UPLOADS_USE_LOCAL_STORAGE
    else "django.core.files.storage.DefaultStorage"
)

X_FRAME_OPTIONS = "ALLOWALL"
EMAIL_BACKEND = "djcelery_email.backends.CeleryEmailBackend"
CELERY_EMAIL_TASK_CONFIG = {
    "queue": "short_tasks",
}

POST_UPLOAD_AUTHOR_MESSAGE_UNLISTED_NO_COMMENTARY = ""
# a message to be shown on the author of a media file and only
# only in case where unlisted workflow is used and no commentary
# exists

CANNOT_ADD_MEDIA_MESSAGE = "Tu cuenta no tiene permiso para subir contenido."

# mp4hls command, part of Bento4
MP4HLS_COMMAND = "/home/mediacms.io/mediacms/Bento4-SDK-1-6-0-641.x86_64-unknown-linux/bin/mp4hls"

# highly experimental, related with remote workers
ADMIN_TOKEN = ""
# this is used by remote workers to push
# encodings once they are done
# USE_BASIC_HTTP = True
# BASIC_HTTP_USER_PAIR = ('user', 'password')
# specify basic auth user/password pair for use with the
# remote workers, if nginx basic auth is setup
# apache2-utils need be installed
# then run
# htpasswd -c /home/mediacms.io/mediacms/deploy/.htpasswd user
# and set a password
# edit /etc/nginx/sites-enabled/mediacms.io and
# uncomment the two lines related to htpasswd


AUTH_USER_MODEL = "users.User"
LOGIN_REDIRECT_URL = "/"

AUTHENTICATION_BACKENDS = (
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    *(["daphne"] if HAS_DAPHNE else []),
    "django.contrib.staticfiles",
    "django.contrib.sites",
    *(["channels"] if HAS_CHANNELS else []),
    "rest_framework",
    "rest_framework.authtoken",
    "imagekit",
    "files.apps.FilesConfig",
    "users.apps.UsersConfig",
    "actions.apps.ActionsConfig",
    "debug_toolbar",
    "mptt",
    "crispy_forms",
    "crispy_bootstrap5",
    "uploader.apps.UploaderConfig",
    "djcelery_email",
    "drf_yasg",
    "payments.apps.PaymentsConfig",
]

# --- Pagos / Flow (descargas pagadas de videos) ---
VIDEO_DOWNLOAD_ENABLED = True
VIDEO_DOWNLOAD_REQUIRES_PAYMENT = True
VIDEO_DOWNLOAD_PRICE_CLP = "1200"
VIDEO_DOWNLOAD_CURRENCY = os.getenv("VIDEO_DOWNLOAD_CURRENCY", "CLP")

FLOW_API_KEY = os.getenv("FLOW_API_KEY", "6D8760F5-1AF4-41D5-957F-28LABF08FF87")
FLOW_SECRET_KEY = os.getenv("FLOW_SECRET_KEY", "f668e58e6ee5ee2a03c787d6264030d174835c29")
FLOW_API_BASE = os.getenv("FLOW_API_BASE", "https://sandbox.flow.cl/api")
FLOW_TIMEOUT_SECONDS = int(os.getenv("FLOW_TIMEOUT_SECONDS", "20"))

# Paths relativos al FLOW_API_BASE; ajusta si tu cuenta/entorno usa otros.
FLOW_CREATE_PATH = os.getenv("FLOW_CREATE_PATH", "/payment/create")
FLOW_STATUS_PATH = os.getenv("FLOW_STATUS_PATH", "/payment/getStatus")

# Si estás detrás de un proxy/SSL y `request.build_absolute_uri()` no genera la URL correcta,
# puedes fijar explícitamente estas URLs públicas.
FLOW_URL_RETURN = os.getenv("FLOW_URL_RETURN")
FLOW_URL_CONFIRMATION = os.getenv("FLOW_URL_CONFIRMATION")
FLOW_SUBSCRIPTION_ENABLED = os.getenv("FLOW_SUBSCRIPTION_ENABLED", "true").lower() in ("1", "true", "yes")
FLOW_SUBSCRIPTION_PLAN_ID = os.getenv("FLOW_SUBSCRIPTION_PLAN_ID", "pm")
FLOW_SUBSCRIPTION_PLAN_NAME = os.getenv("FLOW_SUBSCRIPTION_PLAN_NAME", "PlanMensual")
FLOW_SUBSCRIPTION_PRICE_CLP = int(os.getenv("FLOW_SUBSCRIPTION_PRICE_CLP", "5000"))
FLOW_SUBSCRIPTION_CURRENCY = os.getenv("FLOW_SUBSCRIPTION_CURRENCY", "CLP")
FLOW_SUBSCRIPTION_INTERVAL = int(os.getenv("FLOW_SUBSCRIPTION_INTERVAL", "3"))
FLOW_SUBSCRIPTION_INTERVAL_COUNT = int(os.getenv("FLOW_SUBSCRIPTION_INTERVAL_COUNT", "1"))
FLOW_SUBSCRIPTION_TRIAL_DAYS = int(os.getenv("FLOW_SUBSCRIPTION_TRIAL_DAYS", "0"))
FLOW_SUBSCRIPTION_DAYS_UNTIL_DUE = int(os.getenv("FLOW_SUBSCRIPTION_DAYS_UNTIL_DUE", "3"))
FLOW_SUBSCRIPTION_PERIODS_NUMBER = int(os.getenv("FLOW_SUBSCRIPTION_PERIODS_NUMBER", "0"))
FLOW_SUBSCRIPTION_CHARGES_RETRIES = int(os.getenv("FLOW_SUBSCRIPTION_CHARGES_RETRIES", "3"))
FLOW_SUBSCRIPTION_CURRENCY_CONVERT_OPTION = int(os.getenv("FLOW_SUBSCRIPTION_CURRENCY_CONVERT_OPTION", "1"))
FLOW_SUBSCRIPTION_PUBLIC = os.getenv("FLOW_SUBSCRIPTION_PUBLIC", "false").lower() in ("1", "true", "yes")
FLOW_SUBSCRIPTION_PLAN_CALLBACK_URL = os.getenv("FLOW_SUBSCRIPTION_PLAN_CALLBACK_URL")
FLOW_SUBSCRIPTION_REGISTER_RETURN_URL = os.getenv("FLOW_SUBSCRIPTION_REGISTER_RETURN_URL")
FLOW_SUBSCRIPTION_ACCESS_SYNC_SECONDS = int(os.getenv("FLOW_SUBSCRIPTION_ACCESS_SYNC_SECONDS", "3600"))

# Solo para desarrollo: si Flow no está configurado, auto-aprueba y concede entitlement.
FLOW_FAKE_SUCCESS = os.getenv("FLOW_FAKE_SUCCESS", "false").lower() in ("1", "true", "yes")

# Si usas Nginx X-Accel-Redirect para servir archivos protegidos.
PAYMENTS_X_ACCEL_REDIRECT_PREFIX = os.getenv("PAYMENTS_X_ACCEL_REDIRECT_PREFIX")

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "debug_toolbar.middleware.DebugToolbarMiddleware",
    "allauth.account.middleware.AccountMiddleware",
]

ROOT_URLCONF = "cms.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": ["templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.template.context_processors.media",
                "django.contrib.messages.context_processors.messages",
                "files.context_processors.stuff",
            ],
        },
    },
]

WSGI_APPLICATION = "cms.wsgi.application"
if HAS_CHANNELS:
    ASGI_APPLICATION = "cms.asgi.application"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {
            "user_attributes": ("username", "email", "first_name", "last_name"),
            "max_similarity": 0.7,
        },
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {
            "min_length": 7,
        },
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
]

FILE_UPLOAD_HANDLERS = [
    "django.core.files.uploadhandler.TemporaryFileUploadHandler",
]

LOGS_DIR = os.path.join(BASE_DIR, "logs")

error_filename = os.path.join(LOGS_DIR, "debug.log")
if not os.path.exists(LOGS_DIR):
    try:
        os.mkdir(LOGS_DIR)
    except PermissionError:
        pass

if not os.path.isfile(error_filename):
    open(error_filename, 'a').close()

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "file": {
            "level": "ERROR",
            "class": "logging.FileHandler",
            "filename": error_filename,
        },
    },
    "loggers": {
        "django": {
            "handlers": ["file"],
            "level": "ERROR",
            "propagate": True,
        },
    },
}

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "mediacms",
        "HOST": "127.0.0.1",
        "PORT": "5432",
        "USER": "mediacms",
        "PASSWORD": "mediacms",
    }
}


REDIS_LOCATION = os.getenv("REDIS_LOCATION", "redis://redis:6379/1")
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_LOCATION,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    }
}
if HAS_CHANNELS:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {
                "hosts": [REDIS_LOCATION],
            },
        },
    }

SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "default"

# CELERY STUFF
BROKER_URL = REDIS_LOCATION
CELERY_RESULT_BACKEND = BROKER_URL
CELERY_ACCEPT_CONTENT = ["application/json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_SOFT_TIME_LIMIT = 2 * 60 * 60
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERYD_PREFETCH_MULTIPLIER = 1

CELERY_BEAT_SCHEDULE = {
    # clear expired sessions, every sunday 1.01am. By default Django has 2week
    # expire date
    "clear_sessions": {
        "task": "clear_sessions",
        "schedule": crontab(hour=1, minute=1, day_of_week=6),
    },
    "get_list_of_popular_media": {
        "task": "get_list_of_popular_media",
        "schedule": crontab(minute=1, hour="*/10"),
    },
    "update_listings_thumbnails": {
        "task": "update_listings_thumbnails",
        "schedule": crontab(minute=2, hour="*/30"),
    },
}

if LIVE_RECORD_SYNC_ENABLED:
    CELERY_BEAT_SCHEDULE["sync_live_record_media_task"] = {
        "task": "sync_live_record_media_task",
        "schedule": timedelta(seconds=max(LIVE_RECORD_SYNC_SCHEDULE_SECONDS, 1)),
    }
if WOWZA_RECORD_SEGMENT_BY_DURATION_ENABLED:
    CELERY_BEAT_SCHEDULE["restore_wowza_recorders_task"] = {
        "task": "restore_wowza_recorders_task",
        "schedule": timedelta(seconds=60),
    }
# TODO: beat, delete chunks from media root
# chunks_dir after xx days...(also uploads_dir)


LOCAL_INSTALL = False

# this is an option to make the whole portal available to logged in users only
# it is placed here so it can be overrided on local_settings.py
GLOBAL_LOGIN_REQUIRED = True

# TODO: separate settings on production/development more properly, for now
# this should be ok
CELERY_TASK_ALWAYS_EAGER = False
if os.environ.get("TESTING"):
    CELERY_TASK_ALWAYS_EAGER = True


try:
    # keep a local_settings.py file for local overrides
    from .local_settings import *  # noqa

    # ALLOWED_HOSTS needs a url/ip
    ALLOWED_HOSTS.append(FRONTEND_HOST.replace("http://", "").replace("https://", ""))
except ImportError:
    # local_settings not in use
    pass


if "http" not in FRONTEND_HOST:
    # FRONTEND_HOST needs a http:// preffix
    FRONTEND_HOST = f"http://{FRONTEND_HOST}"  # noqa

if LOCAL_INSTALL:
    SSL_FRONTEND_HOST = FRONTEND_HOST.replace("http", "https")
else:
    SSL_FRONTEND_HOST = FRONTEND_HOST

if GLOBAL_LOGIN_REQUIRED:
    # this should go after the AuthenticationMiddleware middleware
    MIDDLEWARE.insert(6, "cms.login_required_middleware.LoginRequiredMiddleware")
    LOGIN_REQUIRED_IGNORE_PATHS = [
        # Solo responde si nginx informa el archivo; ver files/media_access.py
        r'/_media_auth$',
        r'/accounts/login/$',
        r'/accounts/logout/$',
        r'/accounts/signup/$',
        r'/accounts/password/.*/$',
        r'/accounts/confirm-email/.*/$',
        # Flow callbacks must be publicly reachable (server-to-server + browser return)
        r'/payments/flow/confirm/?$',
        r'/payments/flow/return/?$',
        r'/payments/flow/subscription/register-return/?$',
        #        r'/api/v[0-9]+/',
    ]

# if True, only show original, don't perform any action on videos
DO_NOT_TRANSCODE_VIDEO = False
ALLOW_VIDEO_TRIMMER = True

DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'

# the following is related to local development using docker
# and docker-compose-dev.yaml
try:
    DEVELOPMENT_MODE = os.environ.get("DEVELOPMENT_MODE")
    if DEVELOPMENT_MODE:
        # keep a dev_settings.py file for local overrides
        from .dev_settings import *  # noqa
except ImportError:
    pass

LANGUAGES = [
    ('ar', _('Arabic')),
    ('bn', _('Bengali')),
    ('nl', _('Dutch')),
    ('en', _('English')),
    ('fr', _('French')),
    ('de', _('German')),
    ('hi', _('Hindi')),
    ('id', _('Indonesian')),
    ('ja', _('Japanese')),
    ('ko', _('Korean')),
    ('pt', _('Portuguese')),
    ('ru', _('Russian')),
    ('zh-hans', _('Simplified Chinese')),
    ('es', _('Spanish')),
    ('tr', _('Turkish')),
    ('el', _('Greek')),
    ('ur', _('Urdu')),
]

LANGUAGE_CODE = 'es'  # default language

SPRITE_NUM_SECS = 10
# number of seconds for sprite image.
# If you plan to change this, you must also follow the instructions on admin_docs.md
# to change the equivalent value in ./frontend/src/static/js/components/media-viewer/VideoViewer/index.js and then re-build frontend

# how many images will be shown on the slideshow
SLIDESHOW_ITEMS = 30
# this calculation is redundant most probably, setting as an option
CALCULATE_MD5SUM = False

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# allow option to override the default admin url
# keep the trailing slash
DJANGO_ADMIN_URL = "admin/"

# Portal detrás del proxy HTTPS (servicio "https" de docker-compose). El proxy fija
# X-Forwarded-Proto; no activar si el contenedor web recibe visitas directas.
if os.getenv("PORTAL_HTTPS", "false").lower() in ("1", "true", "yes", "on"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True

PYSUBS_COMMAND = "pysubs2"

WOWZA_STREAM_NAMES = [
    "eventoz01Roly",
    "eventoz02",
    "eventoz03",
    "eventoz04",
    "eventoz05"
]
