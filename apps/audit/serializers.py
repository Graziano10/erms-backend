from rest_framework import serializers

from .models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = (
            "id",
            "actor",
            "action",
            "entity_type",
            "entity_id",
            "old_values",
            "new_values",
            "request_id",
            "ip_address",
            "user_agent",
            "created_at",
        )
        read_only_fields = fields