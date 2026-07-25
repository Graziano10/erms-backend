import logging
from collections.abc import Callable

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit
from apps.users.models import User

from .enums import RequestStatus, RequestType
from .models import (
    CompanyVehicleRequestDetails,
    HourlyPermissionRequestDetails,
    LeaveRequestDetails,
    OfficeWorkRequestDetails,
    Request,
    TrainingRequestDetails,
)
from .validators import validate_details

DETAIL_MODELS = {
    RequestType.LEAVE: LeaveRequestDetails,
    RequestType.OFFICE_WORK: OfficeWorkRequestDetails,
    RequestType.COMPANY_VEHICLE: CompanyVehicleRequestDetails,
    RequestType.HOURLY_PERMISSION: HourlyPermissionRequestDetails,
    RequestType.TRAINING: TrainingRequestDetails,
}
logger = logging.getLogger(__name__)

TRANSITIONS = {
    RequestStatus.DRAFT: {RequestStatus.PENDING},
    RequestStatus.PENDING: {
        RequestStatus.APPROVED,
        RequestStatus.REJECTED,
        RequestStatus.NEEDS_INFORMATION,
        RequestStatus.CANCELLED,
    },
    RequestStatus.NEEDS_INFORMATION: {
        RequestStatus.PENDING,
        RequestStatus.CANCELLED,
    },
    RequestStatus.APPROVED: {RequestStatus.COMPLETED, RequestStatus.CANCELLED},
}
REVIEW_TRANSITIONS = {
    RequestStatus.APPROVED,
    RequestStatus.REJECTED,
    RequestStatus.NEEDS_INFORMATION,
    RequestStatus.COMPLETED,
}


@transaction.atomic
def create_request(
    *, requester, request_type, title: str, description: str = "", details: dict
) -> Request:
    """Create a draft, always binding ownership to the authenticated actor."""
    if not requester.is_authenticated or not requester.is_active:
        raise PermissionDenied("An active authenticated user is required.")
    try:
        detail_model = DETAIL_MODELS[request_type]
    except KeyError as exc:
        raise ValidationError("Unsupported request type.") from exc
    request = Request(
        requester=requester,
        request_type=request_type,
        title=title,
        description=description,
    )
    request.full_clean()
    request.save()
    detail = detail_model(request=request, **details)
    validate_details(request, detail)
    detail.save()
    record_audit(
        actor=requester,
        action="request.created",
        entity_type="request",
        entity_id=request.pk,
        new_values={"status": request.status, "request_type": request.request_type},
    )
    return request


def _details_for(request):
    relation = {
        RequestType.LEAVE: "leave_details",
        RequestType.OFFICE_WORK: "office_work_details",
        RequestType.COMPANY_VEHICLE: "company_vehicle_details",
        RequestType.HOURLY_PERMISSION: "hourly_permission_details",
        RequestType.TRAINING: "training_details",
    }[request.request_type]
    return getattr(request, relation)


@transaction.atomic
def transition_request(
    *,
    request_id,
    actor,
    target_status,
    expected_version: int,
    manager_note: str | None = None,
    approved_cancellation_policy: bool | Callable[[Request, object], bool] = False,
) -> Request:
    """Lock and transition one request using RBAC and optimistic version checking."""
    request = Request.objects.select_for_update().get(pk=request_id)
    if request.version != expected_version:
        raise ValidationError("The request was modified concurrently.")
    if target_status not in TRANSITIONS.get(request.status, set()):
        raise ValidationError(
            f"Illegal transition: {request.status} -> {target_status}."
        )

    is_owner_action = target_status in {
        RequestStatus.PENDING,
        RequestStatus.CANCELLED,
    }
    is_reviewer = actor.is_authenticated and actor.role in {
        actor.Role.MANAGER,
        actor.Role.ADMIN,
    }
    if is_owner_action:
        if actor.pk != request.requester_id and not is_reviewer:
            raise PermissionDenied("This request is not accessible.")
    elif target_status in REVIEW_TRANSITIONS and not is_reviewer:
        raise PermissionDenied("A manager or administrator is required.")

    if (
        request.status == RequestStatus.APPROVED
        and target_status == RequestStatus.CANCELLED
    ):
        allowed = (
            approved_cancellation_policy(request, actor)
            if callable(approved_cancellation_policy)
            else approved_cancellation_policy
        )
        if not allowed:
            raise ValidationError("Cancellation of an approved request is not allowed.")

    if target_status == RequestStatus.PENDING:
        # Serialize submissions per worker so two concurrent transactions cannot
        # both pass overlap checks before either one becomes visible.
        User.objects.select_for_update().get(pk=request.requester_id)
        validate_details(request, _details_for(request), submitting=True)

    now = timezone.now()
    old_status = request.status
    request.status = target_status
    request.version += 1
    if target_status in REVIEW_TRANSITIONS:
        request.reviewed_by = actor
        request.reviewed_at = now
        if manager_note is not None:
            request.manager_note = manager_note
    elif manager_note is not None:
        raise ValidationError("Only review actions may set a manager note.")
    if target_status == RequestStatus.CANCELLED:
        request.cancelled_at = now
    request.full_clean()
    request.save()
    action = {
        RequestStatus.PENDING: "request.submitted",
        RequestStatus.APPROVED: "request.approved",
        RequestStatus.REJECTED: "request.rejected",
        RequestStatus.NEEDS_INFORMATION: "request.information_requested",
        RequestStatus.CANCELLED: "request.cancelled",
        RequestStatus.COMPLETED: "request.completed",
    }[target_status]
    record_audit(
        actor=actor,
        action=action,
        entity_type="request",
        entity_id=request.pk,
        old_values={"status": old_status},
        new_values={"status": target_status},
    )
    if is_reviewer:
        logger.info(
            "request_transition",
            extra={"request_id": str(request.pk), "target_status": target_status},
        )
    return request


@transaction.atomic
def update_worker_request(*, request_id, actor, changes, expected_version=None):
    """Update only worker-editable fields on an owned, locked request."""
    request = (
        Request.objects.select_for_update().filter(requester=actor).get(pk=request_id)
    )
    if request.status not in {RequestStatus.DRAFT, RequestStatus.NEEDS_INFORMATION}:
        raise ValidationError("This request can no longer be edited.")
    if expected_version is not None and request.version != expected_version:
        raise ValidationError("The request was modified concurrently.")
    details = changes.pop("details", None)
    for field in ("title", "description"):
        if field in changes:
            setattr(request, field, changes[field])
    if details is not None:
        detail = _details_for(request)
        valid_fields = {
            field.name
            for field in detail._meta.fields
            if field.name not in {"id", "request"}
        }
        unknown = set(details) - valid_fields
        if unknown:
            raise ValidationError(
                {field: "This detail field is not allowed." for field in unknown}
            )
        for field, value in details.items():
            setattr(detail, field, value)
        validate_details(request, detail)
        detail.save()
    request.version += 1
    request.full_clean()
    request.save()
    return request
