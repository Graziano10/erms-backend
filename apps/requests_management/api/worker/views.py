from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from apps.common.permissions import IsWorker

from ...enums import RequestStatus
from ...selectors import (
    recent_requests,
    request_summary,
    request_type_counts,
    requests_for_worker,
)
from ...services import transition_request, update_worker_request
from ..common import RequestFilterSerializer, RequestListMixin, optimized_requests
from ..dashboard_serializers import DashboardRequestSerializer
from ..schema import RequestResponseSerializer, WorkerDashboardResponseSerializer
from .serializers import (
    ProvideInformationSerializer,
    RequestActionSerializer,
    RequestCreateSerializer,
    RequestReadSerializer,
    RequestUpdateSerializer,
)


def _translate_validation(callable_):
    try:
        return callable_()
    except DjangoValidationError as exc:
        message = getattr(exc, "message_dict", None) or exc.messages
        if any("concurrent" in str(item).lower() for item in exc.messages):
            error = serializers.ValidationError(message)
            error.status_code = status.HTTP_409_CONFLICT
            raise error from exc
        raise serializers.ValidationError(message) from exc


class WorkerRequestMixin:
    permission_classes = (IsWorker,)
    serializer_class = RequestReadSerializer

    def get_queryset(self):
        return optimized_requests(requests_for_worker(self.request.user))

    def get_object(self):
        try:
            return self.get_queryset().get(pk=self.kwargs["pk"])
        except (ValueError, self.get_queryset().model.DoesNotExist) as exc:
            raise Http404 from exc


class WorkerDashboardView(WorkerRequestMixin, GenericAPIView):
    @extend_schema(responses={200: WorkerDashboardResponseSerializer}, tags=["worker"])
    def get(self, request):
        queryset = requests_for_worker(request.user)
        return Response(
            {
                "data": {
                    "summary": request_summary(queryset),
                    "by_type": request_type_counts(queryset),
                    "recent_requests": DashboardRequestSerializer(
                        recent_requests(queryset), many=True
                    ).data,
                }
            }
        )


class WorkerRequestListCreateView(RequestListMixin, WorkerRequestMixin, GenericAPIView):
    def get_serializer_class(self):
        return (
            RequestCreateSerializer
            if self.request.method == "POST"
            else RequestReadSerializer
        )

    @extend_schema(
        parameters=[RequestFilterSerializer],
        responses={200: RequestReadSerializer(many=True)},
        tags=["worker"],
    )
    def get(self, request):
        return self.list_response(self.get_queryset())

    @extend_schema(
        request=RequestCreateSerializer,
        responses={201: RequestResponseSerializer},
        tags=["worker"],
    )
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = _translate_validation(serializer.save)
        return Response(
            {"data": RequestReadSerializer(obj).data}, status=status.HTTP_201_CREATED
        )


class WorkerRequestDetailView(WorkerRequestMixin, GenericAPIView):
    @extend_schema(responses={200: RequestResponseSerializer}, tags=["worker"])
    def get(self, request, pk):
        return Response({"data": self.get_serializer(self.get_object()).data})

    @extend_schema(
        request=RequestUpdateSerializer,
        responses={200: RequestResponseSerializer},
        tags=["worker"],
    )
    def patch(self, request, pk):
        serializer = RequestUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = _translate_validation(
            lambda: update_worker_request(
                request_id=pk,
                actor=request.user,
                changes=dict(serializer.validated_data),
            )
        )
        return Response({"data": self.get_serializer(obj).data})


class WorkerActionView(WorkerRequestMixin, GenericAPIView):
    target_status = None

    @extend_schema(
        request=RequestActionSerializer,
        responses={200: RequestResponseSerializer},
        tags=["worker"],
    )
    def post(self, request, pk):
        self.get_object()
        serializer = RequestActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = _translate_validation(
            lambda: transition_request(
                request_id=pk,
                actor=request.user,
                target_status=self.target_status,
                expected_version=serializer.validated_data["expected_version"],
            )
        )
        return Response({"data": RequestReadSerializer(obj).data})


class SubmitRequestView(WorkerActionView):
    target_status = RequestStatus.PENDING


class CancelRequestView(WorkerActionView):
    target_status = RequestStatus.CANCELLED


class ProvideInformationView(WorkerRequestMixin, GenericAPIView):
    @extend_schema(
        request=ProvideInformationSerializer,
        responses={200: RequestResponseSerializer},
        tags=["worker"],
    )
    def post(self, request, pk):
        self.get_object()
        serializer = ProvideInformationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = dict(serializer.validated_data)
        expected_version = values.pop("expected_version")
        with transaction.atomic():
            updated = _translate_validation(
                lambda: update_worker_request(
                    request_id=pk,
                    actor=request.user,
                    changes=values,
                    expected_version=expected_version,
                )
            )
            obj = _translate_validation(
                lambda: transition_request(
                    request_id=pk,
                    actor=request.user,
                    target_status=RequestStatus.PENDING,
                    expected_version=updated.version,
                )
            )
        return Response({"data": RequestReadSerializer(obj).data})
