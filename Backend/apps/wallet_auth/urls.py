from django.urls import path
from .views import (
    CookieTokenRefreshView,
    CsrfTokenView,
    LogoutView,
    MeView,
    NonceView,
    SiweVerifyView,
    UserListView,
    UserRoleUpdateView,
)

urlpatterns = [
    path("csrf/", CsrfTokenView.as_view(), name="auth-csrf"),
    path("nonce/", NonceView.as_view(), name="auth-nonce"),
    path("verify/", SiweVerifyView.as_view(), name="auth-verify"),
    path("refresh/", CookieTokenRefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("users/", UserListView.as_view(), name="auth-users"),
    path("users/<int:user_id>/role/", UserRoleUpdateView.as_view(), name="auth-user-role"),
]
