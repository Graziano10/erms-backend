from django.urls import path

from .views import (
    ActivateUserView,
    AdminUserDetailView,
    AdminUserListView,
    ApproveUserView,
    ChangeRoleView,
    SuspendUserView,
)

urlpatterns = [
    path("users/", AdminUserListView.as_view(), name="admin-user-list"),
    path("users/<uuid:pk>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("users/<uuid:pk>/approve/", ApproveUserView.as_view(), name="approve-user"),
    path("users/<uuid:pk>/suspend/", SuspendUserView.as_view(), name="suspend-user"),
    path("users/<uuid:pk>/activate/", ActivateUserView.as_view(), name="activate-user"),
    path("users/<uuid:pk>/change-role/", ChangeRoleView.as_view(), name="change-role"),
]
