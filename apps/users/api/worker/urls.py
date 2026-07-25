from django.urls import path

from .views import WorkerProfileView

urlpatterns = [path("me/", WorkerProfileView.as_view(), name="worker-me")]
