from .base import *  # noqa: F403

DEBUG = env_bool("DJANGO_DEBUG", True)
OPENAPI_DOCS_ENABLED = env_bool(
    "OPENAPI_DOCS_ENABLED",
    True,
)  