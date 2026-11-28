"""Tes kontrak resep Namlah pada server statis Alkaff (deploy/serve.py)."""

import importlib
import io
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

serve = importlib.import_module("deploy.serve")

ENV = {
    "NAMLAH_BASE_URL": "https://namlah.test",
    "NAMLAH_LOGIN": "admin",
    "NAMLAH_PASSWORD": "secret",
    "NAMLAH_STORE_PARTNER_ID": "42",
    "NAMLAH_ORDER_URL": "https://namlah.test/pesan",
    "NAMLAH_QR_CATEGORY_ID": "7",
}
PAYLOAD = {
    "userId": "viewer_demo",
    "theme": "Kopi Dingin",
    "notes": {"top": ["Kopi"], "heart": ["Vanilla"]},
    "variant": "edp",
    "productId": "ALK-1",
    "productName": "Kopi Dingin",
    "price": "129000",
    "quoteId": "ALK-ABC",
}


class FakeHeaders:
    def __init__(self, values=None):
        self.values = values or {}

    def get(self, name, default=None):
        for key, value in self.values.items():
            if key.lower() == name.lower():
                return value
        return default

    def get_all(self, name):
        value = self.get(name)
        return [value] if value else []


class FakeResponse:
    def __init__(self, status, payload, headers=None):
        self.status = status
        self.headers = FakeHeaders(headers)
        self._raw = io.BytesIO(json.dumps(payload).encode("utf-8"))

    def read(self):
        return self._raw.read()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class AlkaffRecipeTest(unittest.TestCase):
    def setUp(self):
        serve._NAMLAH_SESSION.clear()

    def test_recipe_create_calls_internal_api_and_returns_qr(self):
        responses = [
            FakeResponse(200, {"ok": True, "authenticated": True},
                         {"Set-Cookie": "session_id=abc; Path=/; HttpOnly"}),
            FakeResponse(201, {"ok": True, "id": 11}),
            FakeResponse(200, {"ok": True, "productId": 22}),
            FakeResponse(201, {"ok": True, "item": {
                "id": 33, "code": "QR9988", "url": "https://namlah.test/q/QR9988",
            }}),
        ]
        calls = []

        def fake_urlopen(req, timeout=None):
            calls.append(req)
            return responses.pop(0)

        with mock.patch.dict(os.environ, ENV, clear=True), \
                mock.patch.object(serve.urllib.request, "urlopen", side_effect=fake_urlopen):
            result = serve.recipe_create(PAYLOAD)

        self.assertEqual(len(calls), 4)
        self.assertEqual(calls[0].full_url, "https://namlah.test/api/auth/login")
        self.assertIsNone(calls[0].get_header("Origin"))
        self.assertIsNone(calls[0].get_header("Referer"))
        submission = json.loads(calls[1].data.decode())
        self.assertEqual(submission["storePartnerId"], 42)
        self.assertEqual(submission["category"], "Custom")
        self.assertIn("Username TikTok: @viewer_demo", submission["notes"])
        self.assertEqual(calls[2].get_method(), "PATCH")
        self.assertEqual(json.loads(calls[2].data.decode()), {"action": "publish"})
        qr_body = json.loads(calls[3].data.decode())
        self.assertEqual(qr_body["status"], "active")
        self.assertEqual(qr_body["kind"], "custom")
        self.assertEqual(qr_body["ctaUrl"], "https://namlah.test/pesan")
        self.assertNotIn("productId", qr_body)
        self.assertNotIn("viewer_demo", qr_body["body"])

        self.assertEqual(result["qrCode"], "QR9988")
        self.assertEqual(result["qrUrl"], "https://namlah.test/q/QR9988")
        self.assertEqual(result["productId"], 22)
        self.assertEqual(result["recipe"]["themeRef"], "Kopi Dingin")
        self.assertNotIn("alias", result["recipe"])

    def test_qr_uses_public_host_for_internal_odoo_url(self):
        responses = [
            FakeResponse(200, {"ok": True, "authenticated": True},
                         {"Set-Cookie": "session_id=abc; Path=/; HttpOnly"}),
            FakeResponse(201, {"ok": True, "id": 12}),
            FakeResponse(200, {"ok": True, "productId": 34}),
            FakeResponse(201, {"ok": True, "item": {
                "id": 56, "code": "QRPUB1", "url": "http://127.0.0.1:8071/q/QRPUB1",
            }}),
        ]
        env = {
            **ENV,
            "NAMLAH_BASE_URL": "http://127.0.0.1:8071",
            "NAMLAH_PUBLIC_BASE_URL": "https://app.lokal.or.id",
        }
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(serve.urllib.request, "urlopen",
                                  side_effect=lambda req, timeout=None: responses.pop(0)):
            result = serve.recipe_create(PAYLOAD)

        self.assertEqual(result["qrUrl"], "https://app.lokal.or.id/q/QRPUB1")

    def test_missing_config_fails_without_network(self):
        def forbidden(*args, **kwargs):
            self.fail("urlopen tidak boleh dipanggil")

        with mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch.object(serve.urllib.request, "urlopen", side_effect=forbidden):
            with self.assertRaises(serve.NamlahError) as caught:
                serve.recipe_create(PAYLOAD)

        self.assertEqual(caught.exception.code, "NOT_CONFIGURED")
        self.assertEqual(caught.exception.status, 503)

    def test_claim_and_optin_guard(self):
        with self.assertRaises(serve.RecipeError) as caught:
            serve.build_recipe({**PAYLOAD, "notes": "tahan 24 jam"})
        self.assertEqual(caught.exception.code, "CLAIM_NOT_ALLOWED")

        without = serve.build_recipe({**PAYLOAD, "labelName": "Nama Saya", "consentOptIn": False})
        with_optin = serve.build_recipe({**PAYLOAD, "labelName": "Nama Saya", "consentOptIn": True})
        self.assertEqual(without["labelName"], "")
        self.assertEqual(with_optin["labelName"], "Nama Saya")


if __name__ == "__main__":
    unittest.main()
