from rest_framework import serializers

from ...enums import RequestStatus


class ReviewActionSerializer(serializers.Serializer):
    expected_version = serializers.IntegerField(min_value=1)
    manager_note = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        target = self.context.get("target_status")
        if (
            target in {RequestStatus.REJECTED, RequestStatus.NEEDS_INFORMATION}
            and not attrs.get("manager_note", "").strip()
        ):
            raise serializers.ValidationError({"manager_note": "A reason is required."})
        return attrs
