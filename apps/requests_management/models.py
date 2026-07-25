import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

from .enums import DeliveryMode, RequestStatus, RequestType


class Request(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="requests"
    )
    request_type = models.CharField(max_length=24, choices=RequestType)
    status = models.CharField(
        max_length=24, choices=RequestStatus, default=RequestStatus.DRAFT
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    manager_note = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reviewed_requests",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    version = models.PositiveBigIntegerField(default=1)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=("requester", "status"), name="request_owner_status_idx"
            ),
            models.Index(
                fields=("request_type", "status"), name="request_type_status_idx"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.request_type}: {self.title}"


class LeaveRequestDetails(models.Model):
    request = models.OneToOneField(
        Request, on_delete=models.CASCADE, related_name="leave_details"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=F("start_date")), name="leave_dates_ordered"
            )
        ]


    def __str__(self) -> str:
        return f"leave details for {self.request_id}"


class OfficeWorkRequestDetails(models.Model):
    request = models.OneToOneField(
        Request, on_delete=models.CASCADE, related_name="office_work_details"
    )
    work_date = models.DateField()
    office_location = models.CharField(max_length=200)
    time_slot = models.CharField(max_length=100)
    reason = models.TextField()
    workstation_required = models.BooleanField(default=False)


    def __str__(self) -> str:
        return f"office work details for {self.request_id}"


class CompanyVehicleRequestDetails(models.Model):
    request = models.OneToOneField(
        Request, on_delete=models.CASCADE, related_name="company_vehicle_details"
    )
    pickup_at = models.DateTimeField()
    return_at = models.DateTimeField()
    destination = models.CharField(max_length=255)
    reason = models.TextField()
    passengers = models.PositiveIntegerField(default=0)
    vehicle_type = models.CharField(max_length=100)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(return_at__gt=F("pickup_at")), name="vehicle_times_ordered"
            )
        ]


    def __str__(self) -> str:
        return f"company vehicle details for {self.request_id}"


class HourlyPermissionRequestDetails(models.Model):
    request = models.OneToOneField(
        Request, on_delete=models.CASCADE, related_name="hourly_permission_details"
    )
    permission_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    reason = models.TextField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="permission_times_ordered"
            )
        ]


    def __str__(self) -> str:
        return f"hourly permission details for {self.request_id}"


class TrainingRequestDetails(models.Model):
    request = models.OneToOneField(
        Request, on_delete=models.CASCADE, related_name="training_details"
    )
    training_title = models.CharField(max_length=255)
    provider = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField()
    delivery_mode = models.CharField(max_length=16, choices=DeliveryMode)
    cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    external_url = models.URLField(blank=True)
    reason = models.TextField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=F("start_date")),
                name="training_dates_ordered"
            ),
            models.CheckConstraint(
                condition=Q(cost__isnull=True) | Q(cost__gte=0),
                name="training_cost_nonnegative",
            ),
        ]


    def __str__(self) -> str:
        return f"training details for {self.request_id}"
