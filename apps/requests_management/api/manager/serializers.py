from rest_framework import serializers

from ...enums import RequestStatus


class ReviewActionSerializer(serializers.Serializer):
    target_status = serializers.ChoiceField(
        choices=(
            RequestStatus.APPROVED,
            RequestStatus.REJECTED,
            RequestStatus.NEEDS_INFORMATION,
            RequestStatus.COMPLETED,
        )
    )
    expected_version = serializers.IntegerField(min_value=1)
    manager_note = serializers.CharField(required=False, allow_blank=True)
