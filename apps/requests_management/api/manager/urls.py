from django.urls import path

from .views import (
    ApproveView,
    CompleteView,
    ManagerDashboardView,
    ManagerRequestDetailView,
    ManagerRequestListView,
    RejectView,
    RequestInformationView,
    WorkerDashboardView,
    WorkerListView,
)

urlpatterns = [
    path("dashboard/", ManagerDashboardView.as_view()),
    path("requests/", ManagerRequestListView.as_view()),
    path("requests/<uuid:pk>/", ManagerRequestDetailView.as_view()),
    path("requests/<uuid:pk>/approve/", ApproveView.as_view()),
    path("requests/<uuid:pk>/reject/", RejectView.as_view()),
    path("requests/<uuid:pk>/request-information/", RequestInformationView.as_view()),
    path("requests/<uuid:pk>/complete/", CompleteView.as_view()),
    path("workers/", WorkerListView.as_view()),
    path("workers/<uuid:pk>/dashboard/", WorkerDashboardView.as_view()),
]
