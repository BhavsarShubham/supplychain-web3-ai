import re
from rest_framework import serializers
from .models import Role, User

ETH_ADDRESS_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")


def validate_eth_address(value: str) -> str:
    if not ETH_ADDRESS_RE.match(value):
        raise serializers.ValidationError("Invalid Ethereum wallet address format.")
    return value.lower()


class NonceRequestSerializer(serializers.Serializer):
    wallet_address = serializers.CharField(max_length=42)

    def validate_wallet_address(self, value: str) -> str:
        return validate_eth_address(value.strip())


class SiweVerifySerializer(serializers.Serializer):
    message = serializers.CharField(min_length=20, max_length=4096)
    signature = serializers.CharField(min_length=130, max_length=140)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "wallet_address",
            "role",
            "display_name",
            "organization",
            "last_login",
            "created_at",
        ]
        read_only_fields = ["id", "wallet_address", "role", "last_login", "created_at"]


class RoleUpdateSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=Role.choices)
    display_name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    organization = serializers.CharField(max_length=150, required=False, allow_blank=True)
