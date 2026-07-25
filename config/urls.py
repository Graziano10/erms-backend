from django.urls import include, path

urlpatterns = [
    path("api/v1/auth/", include("apps.authentication.urls")),
    path("api/v1/worker/", include("apps.users.api.worker.urls")),
    path("api/v1/worker/", include("apps.requests_management.api.worker.urls")),
    path("api/v1/manager/", include("apps.users.api.manager.urls")),
    path("api/v1/manager/", include("apps.requests_management.api.manager.urls")),
    path("api/v1/admin/", include("apps.users.api.admin.urls")),
    path("api/v1/admin/", include("apps.requests_management.api.admin.urls")),
    path("health/", include("apps.health.urls")),
]
