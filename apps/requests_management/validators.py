from datetime import date

from django.core.exceptions import ValidationError
from django.db.models import Q

from .enums import RequestStatus, RequestType
from .models import (
    CompanyVehicleRequestDetails,
    HourlyPermissionRequestDetails,
    LeaveRequestDetails,
)

ACTIVE_STATUSES = (RequestStatus.PENDING, RequestStatus.APPROVED)


def validate_details(request, details, *, submitting: bool = False) -> None:
    """Validate detail integrity and conflicts at the trusted domain boundary."""
    details.full_clean()
    if submitting and request.request_type == RequestType.LEAVE:
        if details.start_date < date.today() or details.end_date < date.today():
            raise ValidationError("Leave dates cannot be in the past.")
        _validate_leave_conflicts(request, details)
    elif submitting and request.request_type == RequestType.HOURLY_PERMISSION:
        if details.permission_date < date.today():
            raise ValidationError("Permission date cannot be in the past.")
        _validate_permission_conflicts(request, details)
    elif submitting and request.request_type == RequestType.COMPANY_VEHICLE:
        _validate_vehicle_conflicts(request, details)


def _other_requests(queryset, request):
    queryset = queryset.filter(
        request__requester=request.requester,
        request__status__in=ACTIVE_STATUSES,
    )
    return queryset.exclude(request=request) if request.pk else queryset


def _validate_leave_conflicts(request, details) -> None:
    leave_overlap = _other_requests(LeaveRequestDetails.objects, request).filter(
        start_date__lte=details.end_date, end_date__gte=details.start_date
    )
    permission_overlap = _other_requests(
        HourlyPermissionRequestDetails.objects, request
    ).filter(permission_date__range=(details.start_date, details.end_date))
    if leave_overlap.exists() or permission_overlap.exists():
        raise ValidationError("The requested leave overlaps an active request.")


def _validate_permission_conflicts(request, details) -> None:
    permission_overlap = _other_requests(
        HourlyPermissionRequestDetails.objects, request
    ).filter(
        permission_date=details.permission_date,
        start_time__lt=details.end_time,
        end_time__gt=details.start_time,
    )
    leave_overlap = _other_requests(LeaveRequestDetails.objects, request).filter(
        start_date__lte=details.permission_date, end_date__gte=details.permission_date
    )
    if permission_overlap.exists() or leave_overlap.exists():
        raise ValidationError("The permission overlaps an active request.")


def _validate_vehicle_conflicts(request, details) -> None:
    overlap = _other_requests(CompanyVehicleRequestDetails.objects, request).filter(
        Q(pickup_at__lt=details.return_at) & Q(return_at__gt=details.pickup_at)
    )
    if overlap.exists():
        raise ValidationError("The vehicle request overlaps an active request.")
