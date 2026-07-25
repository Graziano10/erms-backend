from rest_framework import serializers

from apps.audit.models import AuditEvent
from apps.users.models import User

from ..models import Request


class DashboardRequestSerializer(serializers.ModelSerializer):
    """Deliberately excludes request descriptions, notes and detail records."""

    class Meta:
        model = Request
        fields = ("id", "request_type", "status", "title", "created_at", "updated_at")
        read_only_fields = fields


class PublicWorkerSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "first_name", "last_name")
        read_only_fields = fields


class DashboardAuditSerializer(serializers.ModelSerializer):
    actor_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = AuditEvent
        fields = ("id", "actor_id", "action", "created_at")
        read_only_fields = fields
