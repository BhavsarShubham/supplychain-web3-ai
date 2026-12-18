from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class Role(models.TextChoices):
    ADMIN = "ADMIN", "Admin"
    MANUFACTURER = "MANUFACTURER", "Manufacturer"
    DISTRIBUTOR = "DISTRIBUTOR", "Distributor"
    RETAILER = "RETAILER", "Retailer"
    CUSTOMER = "CUSTOMER", "Customer"


class UserManager(BaseUserManager):
    def create_user(self, wallet_address: str, role: str = Role.CUSTOMER, **extra_fields):
        if not wallet_address:
            raise ValueError("wallet_address is required")
        normalized = wallet_address.lower().strip()
        user = self.model(wallet_address=normalized, role=role, **extra_fields)
        user.set_unusable_password()  # Passwordless wallet-only auth
        user.save(using=self._db)
        return user

    def create_superuser(self, wallet_address: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", Role.ADMIN)
        user = self.create_user(wallet_address=wallet_address, **extra_fields)
        if password:
            user.set_password(password)
            user.save(using=self._db)
        return user


class User(AbstractBaseUser, PermissionsMixin):
    wallet_address = models.CharField(max_length=42, unique=True, db_index=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER, db_index=True)
    display_name = models.CharField(max_length=120, blank=True, default="")
    organization = models.CharField(max_length=150, blank=True, default="")
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "wallet_address"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "auth_users"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.wallet_address} ({self.role})"


class SiweNonce(models.Model):
    """One-time SIWE nonce with expiration to prevent signature replay attacks."""
    wallet_address = models.CharField(max_length=42, db_index=True)
    nonce = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "auth_siwe_nonces"
        indexes = [
            models.Index(fields=["wallet_address", "used"], name="idx_siwe_wallet_used"),
        ]

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at
