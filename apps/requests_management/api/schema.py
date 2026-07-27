from rest_framework import serializers

from apps.users.api.admin.serializers import AdminUserSerializer

from .dashboard_serializers import (
    DashboardAuditSerializer,
    DashboardRequestSerializer,
    PublicWorkerSerializer,
)
from .worker.serializers import RequestReadSerializer


class RequestResponseSerializer(serializers.Serializer):
    data = RequestReadSerializer()


class AdminUserResponseSerializer(serializers.Serializer):
    data = AdminUserSerializer()


class CountsSerializer(serializers.Serializer):
    draft = serializers.IntegerField(required=False)
    pending = serializers.IntegerField(required=False)
    approved = serializers.IntegerField(required=False)
    rejected = serializers.IntegerField(required=False)
    needs_information = serializers.IntegerField(required=False)
    completed = serializers.IntegerField(required=False)
    cancelled = serializers.IntegerField(required=False)


class TypeCountsSerializer(serializers.Serializer):
    leave = serializers.IntegerField(required=False)
    office_work = serializers.IntegerField(required=False)
    company_vehicle = serializers.IntegerField(required=False)
    hourly_permission = serializers.IntegerField(required=False)
    training = serializers.IntegerField(required=False)


class WorkerDashboardDataSerializer(serializers.Serializer):
    summary = CountsSerializer()
    by_type = TypeCountsSerializer()
    recent_requests = DashboardRequestSerializer(many=True)


class WorkerDashboardResponseSerializer(serializers.Serializer):
    data = WorkerDashboardDataSerializer()


class WorkerRowSerializer(serializers.Serializer):
    requester_id = serializers.UUIDField()
    requester__first_name = serializers.CharField()
    requester__last_name = serializers.CharField()
    total = serializers.IntegerField()


class ManagerDashboardDataSerializer(WorkerDashboardDataSerializer):
    oldest_pending = DashboardRequestSerializer(many=True)
    by_worker = WorkerRowSerializer(many=True)
    decisions_count = serializers.IntegerField()


class ManagerDashboardResponseSerializer(serializers.Serializer):
    data = ManagerDashboardDataSerializer()


class WorkerDetailDashboardDataSerializer(WorkerDashboardDataSerializer):
    worker = PublicWorkerSerializer()
    by_type_and_status = serializers.DictField(
        child=serializers.DictField(child=serializers.IntegerField())
    )


class WorkerDetailDashboardResponseSerializer(serializers.Serializer):
    data = WorkerDetailDashboardDataSerializer()


class AdminUserCountsSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    by_role = serializers.DictField(child=serializers.IntegerField())
    by_status = serializers.DictField(child=serializers.IntegerField())
    pending_accounts = serializers.IntegerField()


class AdminRequestCountsSerializer(serializers.Serializer):
    summary = CountsSerializer()
    by_type = TypeCountsSerializer()


class ManagerSummarySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    decisions_count = serializers.IntegerField()


class GlobalStatisticsSerializer(serializers.Serializer):
    active_users = serializers.IntegerField()
    pending_requests = serializers.IntegerField()
    completed_requests = serializers.IntegerField()
    audit_events = serializers.IntegerField()


class AdminDashboardDataSerializer(serializers.Serializer):
    users = AdminUserCountsSerializer()
    requests = AdminRequestCountsSerializer()
    recent_activity = DashboardRequestSerializer(many=True)
    recent_audit_events = DashboardAuditSerializer(many=True)
    manager_summary = ManagerSummarySerializer(many=True)
    global_statistics = GlobalStatisticsSerializer()


class AdminDashboardResponseSerializer(serializers.Serializer):
    data = AdminDashboardDataSerializer()
