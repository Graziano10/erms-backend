from django.urls import path

from .views import (
    AdminDashboardView,
    AdminRequestDetailView,
    AdminRequestListView,
    AdminUserDashboardView,
    AuditListView,
)

urlpatterns = [
    path("dashboard/", AdminDashboardView.as_view()),
    path("requests/", AdminRequestListView.as_view()),
    path("requests/<uuid:pk>/", AdminRequestDetailView.as_view()),
    path("users/<uuid:pk>/dashboard/", AdminUserDashboardView.as_view()),
    path("audit-logs/", AuditListView.as_view()),
]
