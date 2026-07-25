from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count
from django.http import Http404
from rest_framework import serializers
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from apps.authentication.serializers import UserSerializer
from apps.common.pagination import SafePageNumberPagination
from apps.common.permissions import IsManager
from apps.users.models import User

from ...enums import RequestStatus
from ...selectors import requests_for_manager
from ...services import transition_request
from ..common import RequestListMixin, optimized_requests
from ..worker.serializers import RequestReadSerializer
from .serializers import ReviewActionSerializer


class ManagerMixin:
    permission_classes = (IsManager,)
    serializer_class = RequestReadSerializer

    def get_queryset(self):
        return optimized_requests(requests_for_manager(self.request.user))

    def request_object(self):
        try:
            return self.get_queryset().get(pk=self.kwargs["pk"])
        except self.get_queryset().model.DoesNotExist as exc:
            raise Http404 from exc


class ManagerDashboardView(ManagerMixin, GenericAPIView):
    def get(self, request):
        counts = dict(self.get_queryset().values_list("status").annotate(Count("id")))
        return Response({"data": {"total": sum(counts.values()), "by_status": counts}})


class ManagerRequestListView(RequestListMixin, ManagerMixin, GenericAPIView):
    def get(self, request):
        return self.list_response(self.get_queryset())


class ManagerRequestDetailView(ManagerMixin, GenericAPIView):
    def get(self, request, pk):
        return Response({"data": self.get_serializer(self.request_object()).data})


class ManagerActionView(ManagerMixin, GenericAPIView):
    target_status = None

    def post(self, request, pk):
        self.request_object()
        serializer = ReviewActionSerializer(
            data=request.data, context={"target_status": self.target_status}
        )
        serializer.is_valid(raise_exception=True)
        try:
            obj = transition_request(
                request_id=pk,
                actor=request.user,
                target_status=self.target_status,
                expected_version=serializer.validated_data["expected_version"],
                manager_note=serializer.validated_data.get("manager_note"),
            )
        except DjangoValidationError as exc:
            error = serializers.ValidationError(
                getattr(exc, "message_dict", None) or exc.messages
            )
            if any(
                word in str(exc).lower()
                for word in ("illegal transition", "concurrently")
            ):
                error.status_code = 409
            raise error from exc
        return Response({"data": RequestReadSerializer(obj).data})


class ApproveView(ManagerActionView):
    target_status = RequestStatus.APPROVED


class RejectView(ManagerActionView):
    target_status = RequestStatus.REJECTED


class RequestInformationView(ManagerActionView):
    target_status = RequestStatus.NEEDS_INFORMATION


class CompleteView(ManagerActionView):
    target_status = RequestStatus.COMPLETED


class WorkerListView(GenericAPIView):
    permission_classes = (IsManager,)
    serializer_class = UserSerializer
    pagination_class = SafePageNumberPagination

    def get(self, request):
        queryset = User.objects.filter(role=User.Role.WORKER, is_active=True)
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


class WorkerDashboardView(GenericAPIView):
    permission_classes = (IsManager,)

    def get(self, request, pk):
        try:
            worker = User.objects.get(pk=pk, role=User.Role.WORKER, is_active=True)
        except User.DoesNotExist as exc:
            raise Http404 from exc
        counts = dict(worker.requests.values_list("status").annotate(Count("id")))
        return Response(
            {
                "data": {
                    "user": UserSerializer(worker).data,
                    "total": sum(counts.values()),
                    "by_status": counts,
                }
            }
        )
