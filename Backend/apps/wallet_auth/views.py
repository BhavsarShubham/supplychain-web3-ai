import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from siwe import SiweMessage

from .models import Role, SiweNonce, User
from .permissions import IsAdminRole
from .serializers import NonceRequestSerializer, RoleUpdateSerializer, SiweVerifySerializer, UserSerializer

# Default Anvil account -> role mapping for seamless local development
ANVIL_DEFAULT_ROLES = {
    "0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266": Role.ADMIN,
    "0x70997970c51812dc3a010c7d01b50e0d17dc79c8": Role.MANUFACTURER,
    "0x3c44cdddb6a900fa2b585dd299e03d12fa4293bc": Role.DISTRIBUTOR,
    "0x90f79bf6eb2c4f870365e785982e1f101e93b906": Role.RETAILER,
    "0x15d34aaf54267db7d7c367839aaf71a00a2c6a65": Role.CUSTOMER,
}


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    """Attach refresh token in an httpOnly cookie so JS cannot read it."""
    response.set_cookie(
        key=settings.JWT_REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        httponly=True,
        secure=settings.JWT_COOKIE_SECURE,
        samesite=settings.JWT_COOKIE_SAMESITE,
        path="/api/auth/",
    )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfTokenView(APIView):
    """Issues a CSRF cookie for cookie-authenticated endpoints (refresh/logout)."""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"detail": "CSRF cookie set."})


class NonceView(APIView):
    """Issues a one-time EIP-4361 nonce bound to a wallet address with short TTL."""
    permission_classes = [AllowAny]
    throttle_scope = "auth_siwe"

    def post(self, request):
        serializer = NonceRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        wallet_address = serializer.validated_data["wallet_address"]

        # Invalidate prior unused nonces for this wallet to reduce stale state
        SiweNonce.objects.filter(wallet_address=wallet_address, used=False).update(used=True)

        nonce = secrets.token_hex(16)
        expires_at = timezone.now() + timedelta(seconds=settings.SIWE_NONCE_TTL_SECONDS)
        SiweNonce.objects.create(
            wallet_address=wallet_address,
            nonce=nonce,
            expires_at=expires_at,
        )

        return Response(
            {
                "nonce": nonce,
                "expires_at": expires_at.isoformat(),
                "domain": settings.SIWE_DOMAIN,
                "chain_id": settings.CHAIN_ID,
            },
            status=status.HTTP_200_OK,
        )


class SiweVerifyView(APIView):
    """Verifies EIP-4361 signature, consumes nonce atomically, and issues JWT."""
    permission_classes = [AllowAny]
    throttle_scope = "auth_siwe"

    def post(self, request):
        serializer = SiweVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        raw_message = serializer.validated_data["message"]
        signature = serializer.validated_data["signature"]

        try:
            siwe_msg = SiweMessage.from_message(message=raw_message)
        except Exception:
            return Response({"detail": "Malformed EIP-4361 message."}, status=status.HTTP_400_BAD_REQUEST)

        # Verify domain binding to prevent cross-site signature phishing
        if siwe_msg.domain != settings.SIWE_DOMAIN:
            return Response({"detail": "Invalid SIWE domain."}, status=status.HTTP_400_BAD_REQUEST)

        wallet_address = siwe_msg.address.lower()

        # Atomic nonce lookup + lock prevents concurrent replay of the same signature
        with transaction.atomic():
            nonce_obj = (
                SiweNonce.objects.select_for_update()
                .filter(nonce=siwe_msg.nonce, wallet_address=wallet_address, used=False)
                .first()
            )
            if nonce_obj is None:
                return Response({"detail": "Invalid or already used nonce."}, status=status.HTTP_401_UNAUTHORIZED)
            if nonce_obj.is_expired:
                nonce_obj.used = True
                nonce_obj.save(update_fields=["used"])
                return Response({"detail": "Nonce expired. Request a new nonce."}, status=status.HTTP_401_UNAUTHORIZED)

            try:
                siwe_msg.verify(signature=signature, nonce=siwe_msg.nonce, domain=settings.SIWE_DOMAIN)
            except Exception:
                return Response({"detail": "Signature verification failed."}, status=status.HTTP_401_UNAUTHORIZED)

            nonce_obj.used = True
            nonce_obj.used_at = timezone.now()
            nonce_obj.save(update_fields=["used", "used_at"])

        default_role = ANVIL_DEFAULT_ROLES.get(wallet_address, Role.CUSTOMER)
        user, created = User.objects.get_or_create(
            wallet_address=wallet_address,
            defaults={"role": default_role},
        )
        if not user.is_active:
            return Response({"detail": "User account is disabled."}, status=status.HTTP_403_FORBIDDEN)

        refresh = RefreshToken.for_user(user)
        response = Response(
            {
                "access": str(refresh.access_token),
                "user": UserSerializer(user).data,
                "is_new_user": created,
            },
            status=status.HTTP_200_OK,
        )
        _set_refresh_cookie(response, str(refresh))
        return response


class CookieTokenRefreshView(APIView):
    """Rotates JWT refresh token stored in httpOnly cookie and returns a new access token."""
    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.JWT_REFRESH_COOKIE_NAME)
        if not raw_refresh:
            return Response({"detail": "Refresh cookie missing."}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            old_refresh = RefreshToken(raw_refresh)
            user_id = old_refresh.payload.get("user_id")
            user = User.objects.filter(id=user_id, is_active=True).first()
            if not user:
                return Response({"detail": "User not found or inactive."}, status=status.HTTP_401_UNAUTHORIZED)

            # Blacklist old refresh token and issue rotated pair
            old_refresh.blacklist()
            new_refresh = RefreshToken.for_user(user)
        except TokenError:
            return Response({"detail": "Invalid or expired refresh token."}, status=status.HTTP_401_UNAUTHORIZED)

        response = Response({"access": str(new_refresh.access_token)}, status=status.HTTP_200_OK)
        _set_refresh_cookie(response, str(new_refresh))
        return response


class LogoutView(APIView):
    """Blacklists the httpOnly refresh token and clears the cookie."""
    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.JWT_REFRESH_COOKIE_NAME)
        if raw_refresh:
            try:
                RefreshToken(raw_refresh).blacklist()
            except TokenError:
                pass
        response = Response({"detail": "Logged out."}, status=status.HTTP_200_OK)
        response.delete_cookie(settings.JWT_REFRESH_COOKIE_NAME, path="/api/auth/")
        return response


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class UserListView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        users = User.objects.all().order_by("-created_at")
        return Response(UserSerializer(users, many=True).data)


class UserRoleUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    def patch(self, request, user_id: int):
        target = User.objects.filter(id=user_id).first()
        if not target:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = RoleUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target.role = serializer.validated_data["role"]
        if "display_name" in serializer.validated_data:
            target.display_name = serializer.validated_data["display_name"]
        if "organization" in serializer.validated_data:
            target.organization = serializer.validated_data["organization"]
        target.save()
        return Response(UserSerializer(target).data)
