from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenRefreshSerializer

from apps.users.models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "role", "status")
        read_only_fields = fields


class LoginUserSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        fields = ("id", "email", "first_name", "last_name", "role")
        read_only_fields = fields


class RegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirmation = serializers.CharField(
        write_only=True, trim_whitespace=False
    )

    def to_internal_value(self, data):
        unknown = set(data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError(
                {field: ["This field is not allowed."] for field in sorted(unknown)}
            )
        return super().to_internal_value(data)

    def validate_email(self, value: str) -> str:
        email = User.objects.normalize_email(value).strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )
        return email

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirmation"]:
            raise serializers.ValidationError(
                {"password_confirmation": "The passwords do not match."}
            )
        candidate = User(
            email=attrs["email"],
            first_name=attrs["first_name"],
            last_name=attrs["last_name"],
        )
        validate_password(attrs["password"], user=candidate)
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class SecureTokenRefreshSerializer(TokenRefreshSerializer):
    default_error_messages = {"invalid": "Token non valido o non disponibile."}

    def validate(self, attrs):
        try:
            token = self.token_class(attrs["refresh"])
            user_id = token["user_id"]

            user = User.objects.filter(
                pk=user_id,
                is_active=True,
                status=User.Status.ACTIVE,
            ).first()

            if user is None:
                raise serializers.ValidationError(self.error_messages["invalid"])

            return super().validate(attrs)

        except serializers.ValidationError:
            raise
        except Exception as exc:
            raise serializers.ValidationError(self.error_messages["invalid"]) from exc


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(write_only=True, trim_whitespace=False)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_new_password(self, value):
        validate_password(value, user=self.context["request"].user)
        return value


class UserResponseSerializer(serializers.Serializer):
    data = UserSerializer(read_only=True)


class LoginDataSerializer(serializers.Serializer):
    access = serializers.CharField(read_only=True)
    refresh = serializers.CharField(read_only=True)
    user = LoginUserSerializer(read_only=True)


class LoginResponseSerializer(serializers.Serializer):
    data = LoginDataSerializer(read_only=True)


class RefreshDataSerializer(serializers.Serializer):
    access = serializers.CharField(read_only=True)
    refresh = serializers.CharField(read_only=True)


class RefreshResponseSerializer(serializers.Serializer):
    data = RefreshDataSerializer(read_only=True)


class ErrorDetailSerializer(serializers.Serializer):
    code = serializers.CharField(read_only=True)
    message = serializers.CharField(read_only=True)
    details = serializers.JSONField(read_only=True)
    request_id = serializers.CharField(read_only=True)


class ErrorResponseSerializer(serializers.Serializer):
    error = ErrorDetailSerializer(read_only=True)
