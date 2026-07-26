from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.requests_management.enums import (
    DeliveryMode,
    RequestStatus,
    RequestType,
)
from apps.requests_management.models import (
    CompanyVehicleRequestDetails,
    HourlyPermissionRequestDetails,
    LeaveRequestDetails,
    OfficeWorkRequestDetails,
    Request,
    TrainingRequestDetails,
)
from apps.users.models import User


DEMO_PASSWORD = "pwd_123"


class Command(BaseCommand):
    help = "Create development demo users, groups and requests."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            self.stdout.write(
                self.style.WARNING(
                    "Demo seed skipped because DEBUG is False."
                )
            )
            return

        groups = {
            role: Group.objects.get_or_create(name=role)[0]
            for role in (
                User.Role.WORKER,
                User.Role.MANAGER,
                User.Role.ADMIN,
            )
        }

        users = self._seed_users(groups)
        self._seed_requests(users)

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo seed completed. Default password: {DEMO_PASSWORD}"
            )
        )

    def _seed_users(self, groups):
        demo_users = [
            {
                "email": "admin@example.com",
                "first_name": "System",
                "last_name": "Administrator",
                "role": User.Role.ADMIN,
                "status": User.Status.ACTIVE,
                "is_active": True,
                "is_staff": True,
                "is_superuser": True,
            },
            {
                "email": "manager@example.com",
                "first_name": "Mario",
                "last_name": "Manager",
                "role": User.Role.MANAGER,
                "status": User.Status.ACTIVE,
                "is_active": True,
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "email": "worker1@example.com",
                "first_name": "Luca",
                "last_name": "Rossi",
                "role": User.Role.WORKER,
                "status": User.Status.ACTIVE,
                "is_active": True,
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "email": "worker2@example.com",
                "first_name": "Giulia",
                "last_name": "Bianchi",
                "role": User.Role.WORKER,
                "status": User.Status.ACTIVE,
                "is_active": True,
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "email": "pending@example.com",
                "first_name": "Paolo",
                "last_name": "Pending",
                "role": User.Role.WORKER,
                "status": User.Status.PENDING,
                "is_active": False,
                "is_staff": False,
                "is_superuser": False,
            },
        ]

        users = {}

        for user_data in demo_users:
            email = user_data["email"]
            role = user_data["role"]

            defaults = {
                key: value
                for key, value in user_data.items()
                if key != "email"
            }

            user, created = User.objects.update_or_create(
                email=email,
                defaults=defaults,
            )

            user.set_password(DEMO_PASSWORD)
            user.save(update_fields=["password"])

            user.groups.set([groups[role]])
            users[email] = user

            action = "Created" if created else "Updated"
            self.stdout.write(f"{action} user: {email}")

        return users

    def _seed_requests(self, users):
        worker1 = users["worker1@example.com"]
        worker2 = users["worker2@example.com"]
        manager = users["manager@example.com"]

        today = timezone.localdate()
        now = timezone.now()

        leave_request = self._upsert_request(
            requester=worker1,
            request_type=RequestType.LEAVE,
            title="Summer leave request",
            description="Annual leave for a family holiday.",
            status=RequestStatus.PENDING,
        )
        LeaveRequestDetails.objects.update_or_create(
            request=leave_request,
            defaults={
                "start_date": today + timedelta(days=20),
                "end_date": today + timedelta(days=25),
                "reason": "Family holiday.",
            },
        )

        office_request = self._upsert_request(
            requester=worker1,
            request_type=RequestType.OFFICE_WORK,
            title="Office work in Milan",
            description="On-site collaboration with the product team.",
            status=RequestStatus.APPROVED,
            reviewed_by=manager,
            reviewed_at=now - timedelta(days=1),
            manager_note="Approved for team workshop.",
        )
        OfficeWorkRequestDetails.objects.update_or_create(
            request=office_request,
            defaults={
                "work_date": today + timedelta(days=5),
                "office_location": "Milan Headquarters",
                "time_slot": "09:00-18:00",
                "reason": "Product planning workshop.",
                "workstation_required": True,
            },
        )

        hourly_request = self._upsert_request(
            requester=worker2,
            request_type=RequestType.HOURLY_PERMISSION,
            title="Medical appointment",
            description="Two-hour permission for a medical appointment.",
            status=RequestStatus.COMPLETED,
            reviewed_by=manager,
            reviewed_at=now - timedelta(days=4),
            manager_note="Approved and completed.",
        )
        HourlyPermissionRequestDetails.objects.update_or_create(
            request=hourly_request,
            defaults={
                "permission_date": today - timedelta(days=2),
                "start_time": time(10, 0),
                "end_time": time(12, 0),
                "reason": "Medical appointment.",
            },
        )

        vehicle_request = self._upsert_request(
            requester=worker2,
            request_type=RequestType.COMPANY_VEHICLE,
            title="Vehicle for client visit",
            description="Company vehicle required for an external meeting.",
            status=RequestStatus.REJECTED,
            reviewed_by=manager,
            reviewed_at=now - timedelta(days=2),
            manager_note="Vehicle unavailable on the requested date.",
        )
        CompanyVehicleRequestDetails.objects.update_or_create(
            request=vehicle_request,
            defaults={
                "pickup_at": now + timedelta(days=7),
                "return_at": now + timedelta(days=7, hours=8),
                "destination": "Bari",
                "reason": "Client meeting.",
                "passengers": 2,
                "vehicle_type": "Compact car",
            },
        )

        training_request = self._upsert_request(
            requester=worker1,
            request_type=RequestType.TRAINING,
            title="Advanced Django training",
            description="Professional development course.",
            status=RequestStatus.DRAFT,
        )
        TrainingRequestDetails.objects.update_or_create(
            request=training_request,
            defaults={
                "training_title": "Advanced Django and DRF",
                "provider": "Tech Academy",
                "start_date": today + timedelta(days=30),
                "end_date": today + timedelta(days=32),
                "delivery_mode": DeliveryMode.ONLINE,
                "cost": Decimal("490.00"),
                "external_url": "https://example.com/training/django",
                "reason": "Improve backend architecture and API design skills.",
            },
        )

        second_leave = self._upsert_request(
            requester=worker2,
            request_type=RequestType.LEAVE,
            title="Winter leave request",
            description="Planned annual leave.",
            status=RequestStatus.NEEDS_INFORMATION,
            reviewed_by=manager,
            reviewed_at=now - timedelta(hours=12),
            manager_note="Please provide the updated handover plan.",
        )
        LeaveRequestDetails.objects.update_or_create(
            request=second_leave,
            defaults={
                "start_date": today + timedelta(days=60),
                "end_date": today + timedelta(days=64),
                "reason": "Winter holiday.",
            },
        )

        self.stdout.write(
            self.style.SUCCESS("Demo requests created or updated.")
        )

    def _upsert_request(
        self,
        *,
        requester,
        request_type,
        title,
        description,
        status,
        reviewed_by=None,
        reviewed_at=None,
        manager_note="",
    ):
        request_obj, created = Request.objects.update_or_create(
            requester=requester,
            title=title,
            defaults={
                "request_type": request_type,
                "description": description,
                "status": status,
                "reviewed_by": reviewed_by,
                "reviewed_at": reviewed_at,
                "manager_note": manager_note,
            },
        )

        action = "Created" if created else "Updated"
        self.stdout.write(f"{action} request: {title}")

        return request_obj