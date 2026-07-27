from django.db.models import Count
from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from apps.audit.models import AuditEvent
from apps.common.pagination import SafePageNumberPagination
from apps.common.permissions import IsAdmin
from apps.users.api.admin.serializers import AdminUserSerializer
from apps.users.models import User

from ...enums import RequestStatus
from ...selectors import (
    DASHBOARD_LIST_LIMIT,
    recent_requests,
    request_summary,
    request_type_counts,
    requests_for_admin,
)
from ..common import RequestFilterSerializer, RequestListMixin, optimized_requests
from ..dashboard_serializers import DashboardAuditSerializer, DashboardRequestSerializer
from ..schema import AdminDashboardResponseSerializer, RequestResponseSerializer
from ..worker.serializers import RequestReadSerializer


class AuditSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = ("id", "actor", "action", "created_at")
        read_only_fields = fields


class AdminRequestMixin:
    permission_classes = (IsAdmin,)
    serializer_class = RequestReadSerializer

    def get_queryset(self):
        return optimized_requests(requests_for_admin(self.request.user))


class AdminDashboardView(AdminRequestMixin, GenericAPIView):
    @extend_schema(responses={200: AdminDashboardResponseSerializer}, tags=["admin"])
    def get(self, request):
        requests = requests_for_admin(request.user)
        users_by_role = dict(
            User.objects.values_list("role").annotate(total=Count("id"))
        )
        users_by_status = dict(
            User.objects.values_list("status").annotate(total=Count("id"))
        )
        manager_summary = (
            User.objects.filter(role=User.Role.MANAGER)
            .annotate(decisions_count=Count("reviewed_requests"))
            .values("id", "first_name", "last_name", "decisions_count")
        )
        recent_audit = AuditEvent.objects.order_by("-created_at")[:DASHBOARD_LIST_LIMIT]
        summary = request_summary(requests)
        return Response(
            {
                "data": {
                    "users": {
                        "total": sum(users_by_role.values()),
                        "by_role": {
                            value.lower(): users_by_role.get(value, 0)
                            for value in User.Role.values
                        },
                        "by_status": {
                            value.lower(): users_by_status.get(value, 0)
                            for value in User.Status.values
                        },
                        "pending_accounts": users_by_status.get(User.Status.PENDING, 0),
                    },
                    "requests": {
                        "summary": summary,
                        "by_type": request_type_counts(requests),
                    },
                    "recent_activity": DashboardRequestSerializer(
                        recent_requests(requests), many=True
                    ).data,
                    "recent_audit_events": DashboardAuditSerializer(
                        recent_audit, many=True
                    ).data,
                    "manager_summary": list(manager_summary),
                    "global_statistics": {
                        "active_users": users_by_status.get(User.Status.ACTIVE, 0),
                        "pending_requests": summary[RequestStatus.PENDING.lower()],
                        "completed_requests": summary[RequestStatus.COMPLETED.lower()],
                        "audit_events": AuditEvent.objects.count(),
                    },
                }
            }
        )


class AdminRequestListView(RequestListMixin, AdminRequestMixin, GenericAPIView):
    @extend_schema(
        parameters=[RequestFilterSerializer],
        responses={200: RequestReadSerializer(many=True)},
        tags=["admin"],
    )
    def get(self, request):
        return self.list_response(self.get_queryset())


class AdminRequestDetailView(AdminRequestMixin, GenericAPIView):
    @extend_schema(responses={200: RequestResponseSerializer}, tags=["admin"])
    def get(self, request, pk):
        try:
            obj = self.get_queryset().get(pk=pk)
        except self.get_queryset().model.DoesNotExist as exc:
            raise Http404 from exc
        return Response({"data": self.get_serializer(obj).data})


class AdminUserDashboardDataSerializer(serializers.Serializer):
    user = AdminUserSerializer()
    total = serializers.IntegerField()
    by_status = serializers.DictField(child=serializers.IntegerField())


class AdminUserDashboardResponseSerializer(serializers.Serializer):
    data = AdminUserDashboardDataSerializer()


class AdminUserDashboardView(GenericAPIView):
    permission_classes = (IsAdmin,)
    serializer_class = AdminUserDashboardResponseSerializer

    @extend_schema(
        responses={200: AdminUserDashboardResponseSerializer}, tags=["admin"]
    )
    def get(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist as exc:
            raise Http404 from exc

        counts = dict(user.requests.values_list("status").annotate(total=Count("id")))

        return Response(
            {
                "data": {
                    "user": AdminUserSerializer(user).data,
                    "total": sum(counts.values()),
                    "by_status": counts,
                }
            }
        )


class AuditListView(GenericAPIView):
    permission_classes = (IsAdmin,)
    serializer_class = AuditSerializer
    pagination_class = SafePageNumberPagination

    @extend_schema(responses={200: AuditSerializer(many=True)}, tags=["admin"])
    def get(self, request):
        allowed = {"page", "page_size"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise serializers.ValidationError(
                {key: "Unsupported parameter." for key in unknown}
            )
        page = self.paginate_queryset(AuditEvent.objects.select_related("actor").all())
        return self.get_paginated_response(self.get_serializer(page, many=True).data)
