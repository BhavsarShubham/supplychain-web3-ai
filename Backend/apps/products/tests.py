from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.wallet_auth.models import Role, User
from .models import Product, ProductStatus


class ProductApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            wallet_address="0x70997970c51812dc3a010c7d01b50e0d17dc79c8",
            role=Role.MANUFACTURER,
        )
        self.client.force_authenticate(user=self.user)
        now = timezone.now()
        self.product = Product.objects.create(
            onchain_id=1,
            sku="SKU-TEST-1",
            name="Test Vaccine",
            batch_number="B-100",
            manufacturer_address=self.user.wallet_address,
            current_owner_address=self.user.wallet_address,
            status=ProductStatus.MANUFACTURED,
            origin_location="Boston",
            current_location="Boston",
            tx_hash="0x" + "a" * 64,
            block_number=1,
            onchain_created_at=now,
            onchain_updated_at=now,
        )

    def test_product_list_and_filter(self):
        res = self.client.get(reverse("product-list"), {"status": "MANUFACTURED"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)

    def test_product_detail(self):
        res = self.client.get(reverse("product-detail", kwargs={"onchain_id": 1}))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["sku"], "SKU-TEST-1")
