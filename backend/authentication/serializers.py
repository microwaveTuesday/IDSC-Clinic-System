from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

User = get_user_model()

ROLE_OWNER = "OWNER"


# ---------------------------------------------------------------------------
# Authentication/session API schema serializers
# ---------------------------------------------------------------------------


class CsrfTokenResponseSerializer(serializers.Serializer):
    csrfToken = serializers.CharField(read_only=True)


class LoginRequestSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        max_length=1024,
    )


class PasswordChangeRequestSerializer(serializers.Serializer):
    current_password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=1024
    )
    new_password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=1024
    )
    confirm_password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=1024
    )

    def validate(self, attrs):
        user = self.context["user"]
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError(
                {"current_password": "Your current password is incorrect."}
            )
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "The new passwords do not match."}
            )
        if attrs["new_password"] == attrs["current_password"]:
            raise serializers.ValidationError(
                {
                    "new_password": "Choose a different password from your current password."
                }
            )
        try:
            validate_password(attrs["new_password"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": exc.messages}) from exc
        return attrs


class SessionUserSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(read_only=True)
    email = serializers.EmailField(
        read_only=True,
        allow_blank=True,
    )
    is_staff = serializers.BooleanField(read_only=True)
    role = serializers.SerializerMethodField()

    @extend_schema_field(
        serializers.ChoiceField(
            choices=[ROLE_OWNER], allow_null=True
        )
    )
    def get_role(self, obj) -> str | None:
        return get_user_role(obj)


def validate_available_username(value, exclude_id=None):
    value = User.normalize_username(value.strip())
    try:
        User._meta.get_field("username").clean(value, None)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(exc.messages) from exc
    if User.objects.filter(username__iexact=value).exclude(pk=exclude_id).exists():
        raise serializers.ValidationError("This username is already in use.")
    return value


class UsernameChangeRequestSerializer(serializers.Serializer):
    current_password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=1024
    )
    new_username = serializers.CharField(max_length=150)

    def validate_new_username(self, value):
        user = self.context["user"]
        value = validate_available_username(value, exclude_id=user.pk)
        if value == user.username:
            raise serializers.ValidationError("Choose a different username.")
        return value

    def validate(self, attrs):
        if not self.context["user"].check_password(attrs["current_password"]):
            raise serializers.ValidationError(
                {"current_password": "Your current password is incorrect."}
            )
        return attrs


class LoginResponseSerializer(serializers.Serializer):
    message = serializers.CharField(read_only=True)
    user = SessionUserSerializer(read_only=True)
    access_token = serializers.CharField(read_only=True)
    token_type = serializers.CharField(read_only=True)
    expires_in = serializers.IntegerField(read_only=True)


class AccessTokenSerializer(serializers.Serializer):
    access_token = serializers.CharField(read_only=True)
    token_type = serializers.CharField(read_only=True)
    expires_in = serializers.IntegerField(read_only=True)


class MessageResponseSerializer(serializers.Serializer):
    message = serializers.CharField(read_only=True)


def get_user_role(user):
    return ROLE_OWNER if user.is_active and user.is_superuser else None


class OwnerSetupStatusSerializer(serializers.Serializer):
    owner_registration_available = serializers.BooleanField(read_only=True)


class OwnerRegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=1024
    )
    confirm_password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=1024
    )

    def validate_username(self, value):
        return validate_available_username(value)

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "The passwords do not match."}
            )
        candidate = User(
            **{
                key: value
                for key, value in attrs.items()
                if key not in {"password", "confirm_password"}
            }
        )
        try:
            validate_password(attrs["password"], candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages}) from exc
        return attrs
