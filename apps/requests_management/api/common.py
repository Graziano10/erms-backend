from django.db.models import Q
from rest_framework import serializers

from apps.common.pagination import SafePageNumberPagination

from ..enums import RequestStatus, RequestType

DETAIL_RELATIONS = (
    "leave_details",
    "office_work_details",
    "company_vehicle_details",
    "hourly_permission_details",
    "training_details",
)
ORDERING_FIELDS = {
    "created_at",
    "updated_at",
    "status",
    "request_type",
    "title",
}


def optimized_requests(queryset):
    return queryset.select_related("requester", "reviewed_by").prefetch_related(
        *DETAIL_RELATIONS
    )


class RequestFilterSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=RequestStatus.choices, required=False)
    request_type = serializers.ChoiceField(choices=RequestType.choices, required=False)
    requester = serializers.UUIDField(required=False)
    created_from = serializers.DateField(required=False)
    created_to = serializers.DateField(required=False)
    requested_from = serializers.DateField(required=False)
    requested_to = serializers.DateField(required=False)
    search = serializers.CharField(required=False, max_length=200, trim_whitespace=True)
    ordering = serializers.CharField(required=False, max_length=64)
    page = serializers.IntegerField(required=False, min_value=1)
    page_size = serializers.IntegerField(required=False, min_value=1, max_value=100)

    def to_internal_value(self, data):
        unknown = set(data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError(
                {field: "Unsupported parameter." for field in sorted(unknown)}
            )
        return super().to_internal_value(data)

    def validate(self, attrs):
        for prefix in ("created", "requested"):
            start, end = attrs.get(f"{prefix}_from"), attrs.get(f"{prefix}_to")
            if start and end and start > end:
                raise serializers.ValidationError(
                    {f"{prefix}_to": "Must be on or after the from date."}
                )
        ordering = attrs.get("ordering")
        if ordering and ordering.lstrip("-") not in ORDERING_FIELDS:
            raise serializers.ValidationError(
                {"ordering": "Unsupported ordering field."}
            )
        return attrs


def filter_requests(queryset, params, *, allow_requester=True):
    filters = RequestFilterSerializer(data=params)
    filters.is_valid(raise_exception=True)
    values = filters.validated_data
    if "status" in values:
        queryset = queryset.filter(status=values["status"])
    if "request_type" in values:
        queryset = queryset.filter(request_type=values["request_type"])
    if allow_requester and "requester" in values:
        queryset = queryset.filter(requester_id=values["requester"])
    if "created_from" in values:
        queryset = queryset.filter(created_at__date__gte=values["created_from"])
    if "created_to" in values:
        queryset = queryset.filter(created_at__date__lte=values["created_to"])
    if search := values.get("search"):
        queryset = queryset.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
            | Q(requester__email__icontains=search)
        )
    date_fields = (
        "leave_details__start_date",
        "office_work_details__work_date",
        "company_vehicle_details__pickup_at__date",
        "hourly_permission_details__permission_date",
        "training_details__start_date",
    )
    if "requested_from" in values or "requested_to" in values:
        requested = Q()
        for field in date_fields:
            relation_range = Q()
            if value := values.get("requested_from"):
                relation_range &= Q(**{f"{field}__gte": value})
            if value := values.get("requested_to"):
                relation_range &= Q(**{f"{field}__lte": value})
            requested |= relation_range
        queryset = queryset.filter(requested)
    return queryset.order_by(values.get("ordering", "-created_at"))


class RequestListMixin:
    pagination_class = SafePageNumberPagination

    def list_response(self, queryset):
        queryset = filter_requests(queryset, self.request.query_params)
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)
