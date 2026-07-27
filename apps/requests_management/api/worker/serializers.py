from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from ...enums import RequestType
from ...models import Request
from ...services import create_request


class RequestReadSerializer(serializers.ModelSerializer):
    details = serializers.SerializerMethodField()

    @extend_schema_field(serializers.DictField(allow_null=True))
    def get_details(self, obj):
        relation = {
            RequestType.LEAVE: "leave_details",
            RequestType.OFFICE_WORK: "office_work_details",
            RequestType.COMPANY_VEHICLE: "company_vehicle_details",
            RequestType.HOURLY_PERMISSION: "hourly_permission_details",
            RequestType.TRAINING: "training_details",
        }[obj.request_type]
        detail = getattr(obj, relation, None)
        if detail is None:
            return None
        fields = [
            field.name
            for field in detail._meta.fields
            if field.name not in {"id", "request"}
        ]
        return {field: getattr(detail, field) for field in fields}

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
            "details",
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
    expected_version = serializers.IntegerField(min_value=1)


class RequestUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    details = serializers.DictField(required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "At least one editable field is required."
            )
        return attrs


class ProvideInformationSerializer(RequestUpdateSerializer):
    expected_version = serializers.IntegerField(min_value=1)
