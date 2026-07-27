from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.serializers import UserResponseSerializer, UserSerializer
from apps.common.permissions import IsManager, IsSelf


class ManagerProfileView(APIView):
    permission_classes = (IsManager, IsSelf)

    @extend_schema(responses={200: UserResponseSerializer}, tags=["manager"])
    def get(self, request):
        self.check_object_permissions(request, request.user)
        return Response({"data": UserSerializer(request.user).data})
