from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.requests_management.enums import DeliveryMode, RequestStatus, RequestType
from apps.requests_management.models import Request, TrainingRequestDetails
from apps.requests_management.services import create_request, transition_request
from apps.users.models import User
from tests.factories import create_user

pytestmark = pytest.mark.django_db


def detail_payload(request_type):
    tomorrow = date.today() + timedelta(days=1)
    return {
        RequestType.LEAVE: {
            "start_date": tomorrow,
            "end_date": tomorrow + timedelta(days=1),
            "reason": "Rest",
        },
        RequestType.OFFICE_WORK: {
            "work_date": tomorrow,
            "office_location": "HQ",
            "time_slot": "AM",
            "reason": "Workshop",
            "workstation_required": True,
        },
        RequestType.COMPANY_VEHICLE: {
            "pickup_at": timezone.now() + timedelta(days=1),
            "return_at": timezone.now() + timedelta(days=1, hours=2),
            "destination": "Client",
            "reason": "Visit",
            "passengers": 2,
            "vehicle_type": "Car",
        },
        RequestType.HOURLY_PERMISSION: {
            "permission_date": tomorrow,
            "start_time": time(9),
            "end_time": time(10),
            "reason": "Appointment",
        },
        RequestType.TRAINING: {
            "training_title": "Security",
            "provider": "ACME",
            "start_date": tomorrow,
            "end_date": tomorrow,
            "delivery_mode": DeliveryMode.ONLINE,
            "cost": Decimal("10.00"),
            "external_url": "https://example.com/course",
            "reason": "Development",
        },
    }[request_type]


@pytest.mark.parametrize("request_type", list(RequestType.values))
def test_creates_each_request_type_with_its_details(request_type):
    user = create_user(email=f"{request_type.lower()}@example.com")
    request = create_request(
        requester=user,
        request_type=request_type,
        title="Request",
        details=detail_payload(request_type),
    )
    assert request.requester == user
    assert request.status == RequestStatus.DRAFT
    relation = {
        RequestType.LEAVE: "leave_details",
        RequestType.OFFICE_WORK: "office_work_details",
        RequestType.COMPANY_VEHICLE: "company_vehicle_details",
        RequestType.HOURLY_PERMISSION: "hourly_permission_details",
        RequestType.TRAINING: "training_details",
    }[request_type]
    assert getattr(request, relation).request_id == request.pk
    assert Request.objects.get(pk=request.pk).request_type == request_type


def test_invalid_detail_rolls_back_common_request():
    user = create_user()
    payload = detail_payload(RequestType.LEAVE)
    payload["end_date"] = payload["start_date"] - timedelta(days=1)
    with pytest.raises(ValidationError):
        create_request(
            requester=user,
            request_type=RequestType.LEAVE,
            title="Invalid",
            details=payload,
        )
    assert not Request.objects.exists()


def test_overlap_is_rejected_on_submission():
    user = create_user()
    first = create_request(
        requester=user,
        request_type=RequestType.LEAVE,
        title="First",
        details=detail_payload(RequestType.LEAVE),
    )
    transition_request(
        request_id=first.pk,
        actor=user,
        target_status=RequestStatus.PENDING,
        expected_version=1,
    )
    second = create_request(
        requester=user,
        request_type=RequestType.HOURLY_PERMISSION,
        title="Second",
        details=detail_payload(RequestType.HOURLY_PERMISSION),
    )
    with pytest.raises(ValidationError, match="overlaps"):
        transition_request(
            request_id=second.pk,
            actor=user,
            target_status=RequestStatus.PENDING,
            expected_version=1,
        )


def test_workflow_permissions_versioning_and_illegal_transition():
    worker = create_user()
    manager = create_user(
        email="manager@example.com", role=User.Role.MANAGER
    )
    request = create_request(
        requester=worker,
        request_type=RequestType.OFFICE_WORK,
        title="Office",
        details=detail_payload(RequestType.OFFICE_WORK),
    )
    request = transition_request(
        request_id=request.pk,
        actor=worker,
        target_status=RequestStatus.PENDING,
        expected_version=1,
    )
    with pytest.raises(PermissionDenied):
        transition_request(
            request_id=request.pk,
            actor=worker,
            target_status=RequestStatus.APPROVED,
            expected_version=2,
        )
    request = transition_request(
        request_id=request.pk,
        actor=manager,
        target_status=RequestStatus.APPROVED,
        expected_version=2,
        manager_note="Approved",
    )
    with pytest.raises(ValidationError, match="concurrently"):
        transition_request(
            request_id=request.pk,
            actor=manager,
            target_status=RequestStatus.COMPLETED,
            expected_version=2,
        )
    with pytest.raises(ValidationError, match="Illegal"):
        transition_request(
            request_id=request.pk,
            actor=manager,
            target_status=RequestStatus.REJECTED,
            expected_version=3,
        )


def test_approved_cancellation_requires_explicit_policy():
    worker = create_user()
    request = Request.objects.create(
        requester=worker,
        request_type=RequestType.OFFICE_WORK,
        status=RequestStatus.APPROVED,
        title="Approved",
    )
    with pytest.raises(ValidationError, match="not allowed"):
        transition_request(
            request_id=request.pk,
            actor=worker,
            target_status=RequestStatus.CANCELLED,
            expected_version=1,
        )


def test_database_training_constraints():
    worker = create_user()
    common = Request.objects.create(
        requester=worker, request_type=RequestType.TRAINING, title="Training"
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        TrainingRequestDetails.objects.create(
            request=common,
            training_title="Course",
            provider="Provider",
            start_date=date.today(),
            end_date=date.today(),
            delivery_mode=DeliveryMode.ONLINE,
            cost=Decimal("-1"),
            reason="Learn",
        )
