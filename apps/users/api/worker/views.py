from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.serializers import UserSerializer
from apps.common.permissions import IsSelf, IsWorker


class WorkerProfileView(APIView):
    permission_classes = (IsWorker, IsSelf)

    def get(self, request):
        self.check_object_permissions(request, request.user)
        return Response({"data": UserSerializer(request.user).data})
