import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parents[2]


def env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)

    if value is None or not value.strip():
        raise ImproperlyConfigured(
            f"The {name} environment variable is required."
        )

    return value


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)

    if value is None:
        return default

    normalized = value.strip().lower()

    if normalized not in {"true", "false", "1", "0", "yes", "no"}:
        raise ImproperlyConfigured(
            f"The {name} environment variable must be boolean."
        )

    return normalized in {"true", "1", "yes"}


def env_list(name: str, default: str = "") -> list[str]:
    return [
        item.strip()
        for item in os.getenv(name, default).split(",")
        if item.strip()
    ]


SECRET_KEY = env("DJANGO_SECRET_KEY")

DEBUG = False

ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    "localhost,127.0.0.1,backend",
)


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "apps.common",
    "apps.users",
    "apps.authentication",
    "apps.requests_management",
    "apps.audit",
    "apps.health",
]


AUTH_USER_MODEL = "users.User"

AUTHENTICATION_BACKENDS = [
    "apps.authentication.backends.ActiveAccountBackend",
]


PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]


MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "apps.common.middleware.CorrelationIdMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"


TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    }
]


DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB"),
        "USER": env("POSTGRES_USER"),
        "PASSWORD": env("POSTGRES_PASSWORD"),
        "HOST": env("POSTGRES_HOST"),
        "PORT": env("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": int(
            env("POSTGRES_CONN_MAX_AGE", "60")
        ),
        "CONN_HEALTH_CHECKS": True,
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        )
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
        "OPTIONS": {
            "min_length": 12,
        },
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        )
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        )
    },
]


LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


STATIC_URL = "static/"

STATIC_ROOT = BASE_DIR / "staticfiles"


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.authentication.backends.ActiveAccountJWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "apps.authentication.throttles.RoleRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "user": env(
            "DEFAULT_USER_RATE",
            "120/minute",
        ),
        "register": env(
            "AUTH_REGISTER_RATE",
            "3/hour",
        ),
        "login": env(
            "AUTH_LOGIN_RATE",
            "5/minute",
        ),
        "refresh": env(
            "AUTH_REFRESH_RATE",
            "10/minute",
        ),
        "change_password": env(
            "AUTH_CHANGE_PASSWORD_RATE",
            "3/hour",
        ),
        "worker_api": env(
            "WORKER_API_RATE",
            "120/minute",
        ),
        "manager_api": env(
            "MANAGER_API_RATE",
            "180/minute",
        ),
        "admin_api": env(
            "ADMIN_API_RATE",
            "120/minute",
        ),
    },
    "DEFAULT_PAGINATION_CLASS": (
        "rest_framework.pagination.PageNumberPagination"
    ),
    "PAGE_SIZE": 25,
    "EXCEPTION_HANDLER": (
        "apps.common.exceptions.api_exception_handler"
    ),
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    "DEFAULT_SCHEMA_CLASS": (
        "drf_spectacular.openapi.AutoSchema"
    ),
}


OPENAPI_DOCS_ENABLED = env_bool(
    "OPENAPI_DOCS_ENABLED",
    False,
)


SPECTACULAR_SETTINGS = {
    "TITLE": "Enterprise Request Management API",
    "DESCRIPTION": (
        "Secure request-management API. Bearer JWT authentication is required "
        "except for registration, login, token refresh, and health checks. "
        "Worker, Manager, and Admin routes enforce separate role permissions. "
        "Request workflows use optimistic versions: stale or illegal transitions "
        "return 409. Supported request types are leave, office work, company "
        "vehicle, hourly permission, and training. Standard errors use an error "
        "object and may return 400, 401, 403, 404, 409, or 429."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "AccountStatus": (
            ("PENDING", "Pending"),
            ("ACTIVE", "Active"),
            ("SUSPENDED", "Suspended"),
        ),
        "RequestStatus": (
            ("DRAFT", "Draft"),
            ("PENDING", "Pending"),
            ("NEEDS_INFORMATION", "Needs information"),
            ("APPROVED", "Approved"),
            ("REJECTED", "Rejected"),
            ("CANCELLED", "Cancelled"),
            ("COMPLETED", "Completed"),
        ),
    },
    "SCHEMA_PATH_PREFIX": r"/api/v1",
    "PREPROCESSING_HOOKS": ["apps.common.openapi.api_v1_endpoints_only"],
    "POSTPROCESSING_HOOKS": [
        "drf_spectacular.hooks.postprocess_schema_enums",
        "apps.common.openapi.add_standard_error_contracts",
    ],
    "TAGS": [
        {
            "name": "auth",
            "description": "Registration and JWT lifecycle.",
        },
        {
            "name": "worker",
            "description": "Worker-only requests and dashboard.",
        },
        {
            "name": "manager",
            "description": "Manager-only review and dashboards.",
        },
        {
            "name": "admin",
            "description": "Admin-only users, requests, and audit.",
        },
        {
            "name": "audit",
            "description": "Audit logs and audit-event history.",
        },
        {
            "name": "health",
            "description": "Public liveness and readiness probes.",
        },
    ],
}


SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=int(
            env(
                "JWT_ACCESS_TOKEN_LIFETIME_MINUTES",
                "5",
            )
        )
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=int(
            env(
                "JWT_REFRESH_TOKEN_LIFETIME_DAYS",
                "7",
            )
        )
    ),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
}


# DRF usa una cache locale al processo per il throttling se non viene
# configurato un backend condiviso. In produzione è consigliato Redis.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "erms-local-cache",
    }
}


CORS_ALLOW_ALL_ORIGINS = False

CORS_ALLOWED_ORIGINS = env_list(
    "DJANGO_CORS_ALLOWED_ORIGINS"
)

CORS_ALLOW_CREDENTIALS = False

CSRF_TRUSTED_ORIGINS = env_list(
    "DJANGO_CSRF_TRUSTED_ORIGINS"
)


SECURE_CONTENT_TYPE_NOSNIFF = True

X_FRAME_OPTIONS = "DENY"

SECURE_SSL_REDIRECT = env_bool(
    "DJANGO_SECURE_SSL_REDIRECT",
    False,
)

SECURE_HSTS_SECONDS = int(
    env(
        "DJANGO_HSTS_SECONDS",
        "0",
    )
)

SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool(
    "DJANGO_HSTS_INCLUDE_SUBDOMAINS",
    False,
)

SECURE_HSTS_PRELOAD = env_bool(
    "DJANGO_HSTS_PRELOAD",
    False,
)

SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)


LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "apps.common.logging.StructuredFormatter",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
        }
    },
    "root": {
        "handlers": ["console"],
        "level": os.getenv(
            "DJANGO_LOG_LEVEL",
            "INFO",
        ),
    },
}