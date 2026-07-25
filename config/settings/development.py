from .base import *  # noqa: F403

DEBUG = env_bool("DJANGO_DEBUG", True)  # noqa: F405
OPENAPI_DOCS_ENABLED = env_bool("OPENAPI_DOCS_ENABLED", True)  # noqa: F405
