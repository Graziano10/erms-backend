from django.conf import settings
from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("", RedirectView.as_view(url="/api/v1/docs/", permanent=False)),

    path("health/", include("apps.health.urls")),
    path("api/v1/health/", include("apps.health.urls")),

    path("api/v1/auth/", include("apps.authentication.urls")),

    path("api/v1/worker/", include("apps.users.api.worker.urls")),
    path("api/v1/worker/", include("apps.requests_management.api.worker.urls")),

    path("api/v1/manager/", include("apps.users.api.manager.urls")),
    path("api/v1/manager/", include("apps.requests_management.api.manager.urls")),

    path("api/v1/admin/", include("apps.users.api.admin.urls")),
    path("api/v1/admin/", include("apps.requests_management.api.admin.urls")),

    path("api/v1/audit/", include("apps.audit.urls")),
]

if settings.OPENAPI_DOCS_ENABLED:
    urlpatterns += [
        path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
        path(
            "api/v1/docs/",
            SpectacularSwaggerView.as_view(url_name="schema"),
            name="swagger-ui",
        ),
        path(
            "api/v1/redoc/",
            SpectacularRedocView.as_view(url_name="schema"),
            name="redoc",
        ),
    ]