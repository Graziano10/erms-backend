from django.urls import path

from .views import (
    CancelRequestView,
    ProvideInformationView,
    SubmitRequestView,
    WorkerDashboardView,
    WorkerRequestDetailView,
    WorkerRequestListCreateView,
)

urlpatterns = [
    path("dashboard/", WorkerDashboardView.as_view()),
    path("requests/", WorkerRequestListCreateView.as_view()),
    path("requests/<uuid:pk>/", WorkerRequestDetailView.as_view()),
    path("requests/<uuid:pk>/submit/", SubmitRequestView.as_view()),
    path("requests/<uuid:pk>/cancel/", CancelRequestView.as_view()),
    path("requests/<uuid:pk>/provide-information/", ProvideInformationView.as_view()),
]
