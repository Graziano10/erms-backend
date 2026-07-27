from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from apps.authentication.serializers import ErrorResponseSerializer
from apps.common.permissions import IsAdmin
from apps.requests_management.api.schema import AdminUserResponseSerializer
from apps.users.models import User
from apps.users.selectors import users_visible_to_admin
from apps.users.services import change_account_status, change_user_role

from .serializers import (
    AdminUserSerializer,
    ChangeRoleSerializer,
    EmptyActionSerializer,
)


class AdminQuerysetMixin:
    permission_classes = (IsAdmin,)

    def get_queryset(self):
        return users_visible_to_admin(actor=self.request.user)

    def get_target(self):
        target = get_object_or_404(self.get_queryset(), pk=self.kwargs["pk"])
        self.check_object_permissions(self.request, target)
        return target


class AdminUserListView(AdminQuerysetMixin, GenericAPIView):
    serializer_class = AdminUserSerializer

    @extend_schema(responses={200: AdminUserSerializer(many=True)}, tags=["admin"])
    def get(self, request):
        page = self.paginate_queryset(self.get_queryset())
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)


class AdminUserDetailView(AdminQuerysetMixin, GenericAPIView):
    serializer_class = AdminUserSerializer

    @extend_schema(responses={200: AdminUserResponseSerializer}, tags=["admin"])
    def get(self, request, pk):
        return Response({"data": self.get_serializer(self.get_target()).data})


class AdminStatusActionView(AdminQuerysetMixin, GenericAPIView):
    serializer_class = EmptyActionSerializer
    target_status = ""
    required_status = ""

    @extend_schema(
        request=EmptyActionSerializer,
        responses={200: AdminUserResponseSerializer, 400: ErrorResponseSerializer},
        tags=["admin"],
    )
    def post(self, request, pk):
        target = self.get_target()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if target.status != self.required_status:
            raise serializers.ValidationError("Invalid account state for this action.")
        try:
            user = change_account_status(
                actor=request.user, user_id=target.pk, target_status=self.target_status
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return Response({"data": AdminUserSerializer(user).data})


class ApproveUserView(AdminStatusActionView):
    target_status = User.Status.ACTIVE
    required_status = User.Status.PENDING


class SuspendUserView(AdminStatusActionView):
    target_status = User.Status.SUSPENDED
    required_status = User.Status.ACTIVE


class ActivateUserView(AdminStatusActionView):
    target_status = User.Status.ACTIVE
    required_status = User.Status.SUSPENDED


class ChangeRoleView(AdminQuerysetMixin, GenericAPIView):
    serializer_class = ChangeRoleSerializer

    @extend_schema(
        request=ChangeRoleSerializer,
        responses={200: AdminUserResponseSerializer, 400: ErrorResponseSerializer},
        tags=["admin"],
    )
    def post(self, request, pk):
        target = self.get_target()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = change_user_role(
                actor=request.user,
                user_id=target.pk,
                role=serializer.validated_data["role"],
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return Response(
            {"data": AdminUserSerializer(user).data}, status=status.HTTP_200_OK
        )
