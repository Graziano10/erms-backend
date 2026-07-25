from django.urls import path

from .views import ManagerProfileView

urlpatterns = [path("me/", ManagerProfileView.as_view(), name="manager-me")]
