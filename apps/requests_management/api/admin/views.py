from django.db.models import Count
from django.http import Http404
from rest_framework import serializers
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from apps.audit.models import AuditEvent
from apps.common.pagination import SafePageNumberPagination
from apps.common.permissions import IsAdmin
from apps.users.api.admin.serializers import AdminUserSerializer
from apps.users.models import User

from ...selectors import requests_for_admin
from ..common import RequestListMixin, optimized_requests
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
    def get(self, request):
        counts = dict(self.get_queryset().values_list("status").annotate(Count("id")))
        return Response(
            {
                "data": {
                    "requests": sum(counts.values()),
                    "users": User.objects.count(),
                    "by_status": counts,
                }
            }
        )


class AdminRequestListView(RequestListMixin, AdminRequestMixin, GenericAPIView):
    def get(self, request):
        return self.list_response(self.get_queryset())


class AdminRequestDetailView(AdminRequestMixin, GenericAPIView):
    def get(self, request, pk):
        try:
            obj = self.get_queryset().get(pk=pk)
        except self.get_queryset().model.DoesNotExist as exc:
            raise Http404 from exc
        return Response({"data": self.get_serializer(obj).data})


class AdminUserDashboardView(GenericAPIView):
    permission_classes = (IsAdmin,)

    def get(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist as exc:
            raise Http404 from exc
        counts = dict(user.requests.values_list("status").annotate(Count("id")))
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

    def get(self, request):
        allowed = {"page", "page_size"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise serializers.ValidationError(
                {key: "Unsupported parameter." for key in unknown}
            )
        page = self.paginate_queryset(AuditEvent.objects.select_related("actor").all())
        return self.get_paginated_response(self.get_serializer(page, many=True).data)
