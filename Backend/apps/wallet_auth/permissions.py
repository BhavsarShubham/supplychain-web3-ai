from rest_framework.permissions import BasePermission
from .models import Role


class HasRolePermission(BasePermission):
    """Base permission checking user.role against allowed_roles."""
    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in self.allowed_roles
        )


class IsAdminRole(HasRolePermission):
    allowed_roles = (Role.ADMIN,)


class IsManufacturerOrAdmin(HasRolePermission):
    allowed_roles = (Role.MANUFACTURER, Role.ADMIN)


class IsSupplyChainOperator(HasRolePermission):
    allowed_roles = (Role.ADMIN, Role.MANUFACTURER, Role.DISTRIBUTOR, Role.RETAILER)
