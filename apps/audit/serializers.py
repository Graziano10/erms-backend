from rest_framework import serializers

from .models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    actor = serializers.UUIDField(source="actor_id", read_only=True)

    class Meta:
        model = AuditEvent
        fields = "__all__"
        read_only_fields = fields
