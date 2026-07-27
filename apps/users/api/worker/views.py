from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.serializers import UserResponseSerializer, UserSerializer
from apps.common.permissions import IsSelf, IsWorker


class WorkerProfileView(APIView):
    permission_classes = (IsWorker, IsSelf)

    @extend_schema(responses={200: UserResponseSerializer}, tags=["worker"])
    def get(self, request):
        self.check_object_permissions(request, request.user)
        return Response({"data": UserSerializer(request.user).data})
