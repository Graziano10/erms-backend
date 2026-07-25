from django.urls import path

from .views import AdminAuditListView, ManagerAuditListView

urlpatterns = [
    path("admin/", AdminAuditListView.as_view(), name="admin-audit"),
    path("manager/", ManagerAuditListView.as_view(), name="manager-audit"),
]
