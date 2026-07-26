from .base import *  # noqa: F403
from .base import env_bool  # noqa: E402

DEBUG = env_bool("DJANGO_DEBUG", True)
OPENAPI_DOCS_ENABLED = env_bool(
    "OPENAPI_DOCS_ENABLED",
    True,
) 