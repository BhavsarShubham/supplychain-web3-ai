from datetime import timedelta
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from eth_account import Account
from eth_account.messages import encode_defunct
from rest_framework import status
from rest_framework.test import APIClient
from siwe import SiweMessage

from .models import SiweNonce


class SiweAuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.account = Account.create()
        self.address = self.account.address

    def test_nonce_and_siwe_verify_and_replay_blocked(self):
        # 1. Request nonce
        res = self.client.post(reverse("auth-nonce"), {"wallet_address": self.address}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        nonce = res.data["nonce"]

        # 2. Build & sign EIP-4361 message
        msg = SiweMessage(
            domain="localhost:5173",
            address=self.address,
            statement="Sign in to SupplyTrack",
            uri="http://localhost:5173",
            version="1",
            chain_id=31337,
            nonce=nonce,
            issued_at=timezone.now().isoformat().replace("+00:00", "Z"),
        )
        prepared = msg.prepare_message()
        signed = self.account.sign_message(encode_defunct(text=prepared))

        # 3. Verify signature -> issues access token + httpOnly refresh cookie
        verify_res = self.client.post(
            reverse("auth-verify"),
            {"message": prepared, "signature": signed.signature.hex()},
            format="json",
        )
        self.assertEqual(verify_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", verify_res.data)
        self.assertIn("sc_refresh_token", verify_res.cookies)

        # 4. Replay of same signature/nonce must fail
        replay_res = self.client.post(
            reverse("auth-verify"),
            {"message": prepared, "signature": signed.signature.hex()},
            format="json",
        )
        self.assertEqual(replay_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_expired_nonce_rejected(self):
        SiweNonce.objects.create(
            wallet_address=self.address.lower(),
            nonce="expirednonce1234567890abcdef1234",
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        msg = SiweMessage(
            domain="localhost:5173",
            address=self.address,
            statement="Sign in",
            uri="http://localhost:5173",
            version="1",
            chain_id=31337,
            nonce="expirednonce1234567890abcdef1234",
            issued_at=timezone.now().isoformat().replace("+00:00", "Z"),
        )
        prepared = msg.prepare_message()
        signed = self.account.sign_message(encode_defunct(text=prepared))
        res = self.client.post(
            reverse("auth-verify"),
            {"message": prepared, "signature": signed.signature.hex()},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
