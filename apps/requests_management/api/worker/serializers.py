from rest_framework import serializers

from ...enums import RequestStatus, RequestType
from ...models import Request
from ...services import create_request


class RequestReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Request
        fields = (
            "id",
            "requester",
            "request_type",
            "status",
            "title",
            "description",
            "manager_note",
            "reviewed_by",
            "reviewed_at",
            "created_at",
            "updated_at",
            "cancelled_at",
            "version",
        )
        read_only_fields = fields


class RequestCreateSerializer(serializers.Serializer):
    """Narrow create contract: ownership, workflow and audit fields are absent."""

    request_type = serializers.ChoiceField(choices=RequestType.choices)
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)
    details = serializers.DictField()

    def create(self, validated_data):
        return create_request(
            requester=self.context["request"].user,
            **validated_data,
        )


class RequestActionSerializer(serializers.Serializer):
    target_status = serializers.ChoiceField(
        choices=(RequestStatus.PENDING, RequestStatus.CANCELLED)
    )
    expected_version = serializers.IntegerField(min_value=1)
