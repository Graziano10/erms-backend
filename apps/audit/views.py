from rest_framework.generics import ListAPIView

from apps.common.permissions import IsAdmin, IsManager

from .models import AuditEvent
from .serializers import AuditEventSerializer


class AdminAuditListView(ListAPIView):
    permission_classes = (IsAdmin,)
    serializer_class = AuditEventSerializer
    queryset = AuditEvent.objects.select_related("actor").all()


class ManagerAuditListView(ListAPIView):
    permission_classes = (IsManager,)
    serializer_class = AuditEventSerializer

    def get_queryset(self):
        return AuditEvent.objects.filter(
            entity_type="request", actor=self.request.user
        ).select_related("actor")
