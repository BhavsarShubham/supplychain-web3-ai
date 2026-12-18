from django.urls import path
from .views import DashboardStatsView, ProductDetailView, ProductListView, ProductVerifyView

urlpatterns = [
    path("", ProductListView.as_view(), name="product-list"),
    path("stats/", DashboardStatsView.as_view(), name="product-stats"),
    path("<int:onchain_id>/", ProductDetailView.as_view(), name="product-detail"),
    path("<int:onchain_id>/verify/", ProductVerifyView.as_view(), name="product-verify"),
]
