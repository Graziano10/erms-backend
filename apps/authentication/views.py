import logging

from django.contrib.auth import authenticate
from django.db import IntegrityError
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit.services import record_audit

from .exceptions import InvalidCredentials
from .serializers import (
    ChangePasswordSerializer,
    ErrorResponseSerializer,
    LoginResponseSerializer,
    LoginSerializer,
    LoginUserSerializer,
    LogoutSerializer,
    RefreshResponseSerializer,
    RegistrationSerializer,
    SecureTokenRefreshSerializer,
    UserResponseSerializer,
    UserSerializer,
)
from .services import change_password, record_logout, register_user
from .throttles import SecurityScopedRateThrottle

logger = logging.getLogger("security.authentication")
GENERIC_LOGIN_ERROR = "Credenziali non valide o account non disponibile."


class RegisterView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (SecurityScopedRateThrottle,)
    throttle_scope = "register"

    @extend_schema(
        request=RegistrationSerializer,
        responses={
            201: UserResponseSerializer,
            400: ErrorResponseSerializer,
            429: ErrorResponseSerializer,
        },
        auth=[],
    )
    def post(self, request: Request) -> Response:
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            user = register_user(
                email=data["email"],
                first_name=data["first_name"],
                last_name=data["last_name"],
                password=data["password"],
            )
        except IntegrityError as exc:
            raise serializers.ValidationError(
                {"email": "An account with this email already exists."}
            ) from exc
        return Response(
            {"data": UserSerializer(user).data}, status=status.HTTP_201_CREATED
        )


class MeView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        responses={200: UserResponseSerializer, 401: ErrorResponseSerializer}
    )
    def get(self, request: Request) -> Response:
        return Response({"data": UserSerializer(request.user).data})


class LoginView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (SecurityScopedRateThrottle,)
    throttle_scope = "login"

    @extend_schema(
        request=LoginSerializer,
        responses={
            200: LoginResponseSerializer,
            400: ErrorResponseSerializer,
            401: ErrorResponseSerializer,
            429: ErrorResponseSerializer,
        },
        auth=[],
    )
    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(request=request, **serializer.validated_data)

        if user is None:
            logger.warning("login failed", extra={"event": "login_failed"})
            raise InvalidCredentials()

        refresh = RefreshToken.for_user(user)

        record_audit(
            actor=user,
            action="login.succeeded",
            entity_type="user",
            entity_id=user.pk,
        )

        logger.info("login succeeded", extra={"event": "login_succeeded"})

        return Response(
            {
                "data": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                    "user": LoginUserSerializer(user).data,
                }
            }
        )


class RefreshView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (SecurityScopedRateThrottle,)
    throttle_scope = "refresh"

    @extend_schema(
        request=SecureTokenRefreshSerializer,
        responses={
            200: RefreshResponseSerializer,
            400: ErrorResponseSerializer,
            429: ErrorResponseSerializer,
        },
        auth=[],
    )
    def post(self, request: Request) -> Response:
        serializer = SecureTokenRefreshSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("refresh failed", extra={"event": "refresh_failed"})
            raise serializers.ValidationError("Token non valido o non disponibile.")
        logger.info("refresh succeeded", extra={"event": "refresh_succeeded"})
        return Response({"data": serializer.validated_data})


class LogoutView(APIView):
    @extend_schema(
        request=LogoutSerializer,
        responses={
            204: OpenApiResponse(
                description="Refresh token blacklisted; no response body."
            ),
            400: ErrorResponseSerializer,
            401: ErrorResponseSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            if str(token["user_id"]) != str(request.user.pk):
                raise TokenError()
            token.blacklist()
        except TokenError as exc:
            raise serializers.ValidationError(
                "Token non valido o non disponibile."
            ) from exc
        record_logout(user=request.user)
        logger.info("logout succeeded", extra={"event": "logout"})
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangePasswordView(APIView):
    throttle_classes = (SecurityScopedRateThrottle,)
    throttle_scope = "change_password"

    @extend_schema(
        request=ChangePasswordSerializer,
        responses={
            204: OpenApiResponse(
                description=(
                    "Password changed and outstanding refresh tokens blacklisted; "
                    "no response body."
                )
            ),
            400: ErrorResponseSerializer,
            401: ErrorResponseSerializer,
            429: ErrorResponseSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(
            serializer.validated_data["current_password"]
        ):
            raise serializers.ValidationError(
                {"current_password": "Password corrente non valida."}
            )
        change_password(
            user=request.user, new_password=serializer.validated_data["new_password"]
        )
        logger.info("password changed", extra={"event": "password_changed"})
        return Response(status=status.HTTP_204_NO_CONTENT)
