from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from ..models import ROLE_CHOICES, User

MAX_PASSWORD_LENGTH = 128


class PublicUserSerializer(serializers.ModelSerializer):
    """Minimal public profile (name only) for anonymous responses and token claims."""

    class Meta:
        model = User
        fields = ("id", "first_name", "last_name")


class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(read_only=True)

    def __init__(self, *args, **kwargs):
        kwargs["partial"] = True
        super(UserSerializer, self).__init__(*args, **kwargs)

    class Meta:
        model = User
        exclude = ("password", "user_permissions", "groups", "is_staff", "is_active", "is_superuser", "last_login")
        read_only_fields = ("role",)


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True, required=True, max_length=MAX_PASSWORD_LENGTH, style={"input_type": "password"}
    )
    password2 = serializers.CharField(
        style={"input_type": "password"}, write_only=True, label="Confirm password", max_length=MAX_PASSWORD_LENGTH
    )
    gender = serializers.ChoiceField(choices=User._meta.get_field("gender").choices, required=False, default="prefer_not_to_say")
    role = serializers.ChoiceField(choices=ROLE_CHOICES, required=True)

    class Meta:
        model = User
        fields = ["email", "password", "password2", "gender", "role"]
        extra_kwargs = {"password": {"write_only": True}}

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        if attrs.get("password") != attrs.get("password2"):
            raise serializers.ValidationError({"password2": "Password fields didn't match."})
        return attrs

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError({"email": "Email addresses must be unique."})
        return value

    def create(self, validated_data):
        email = validated_data["email"].strip().lower()
        password = validated_data["password"]
        gender = validated_data.get("gender") or "prefer_not_to_say"
        role = validated_data["role"]
        user = User(email=email, gender=gender, role=role)
        user.set_password(password)
        user.save()
        return user


class SocialSerializer(serializers.Serializer):
    """
    Serializer which accepts an OAuth2 access token and provider.
    """

    provider = serializers.CharField(max_length=255, required=True)
    access_token = serializers.CharField(max_length=4096, required=True, trim_whitespace=True)
