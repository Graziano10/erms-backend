from django.db import models


class RequestType(models.TextChoices):
    LEAVE = "LEAVE", "Leave"
    OFFICE_WORK = "OFFICE_WORK", "Office work"
    COMPANY_VEHICLE = "COMPANY_VEHICLE", "Company vehicle"
    HOURLY_PERMISSION = "HOURLY_PERMISSION", "Hourly permission"
    TRAINING = "TRAINING", "Training"


class RequestStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    PENDING = "PENDING", "Pending"
    NEEDS_INFORMATION = "NEEDS_INFORMATION", "Needs information"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"
    CANCELLED = "CANCELLED", "Cancelled"
    COMPLETED = "COMPLETED", "Completed"


class DeliveryMode(models.TextChoices):
    ONLINE = "ONLINE", "Online"
    IN_PERSON = "IN_PERSON", "In person"
    HYBRID = "HYBRID", "Hybrid"
