"""Regresi: throttle berbasis DB (namlah.rate.limit), bukan dict in-memory."""
import importlib
from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged

from ..controllers.helpers import rate_check, rate_record

SCOPE = 'login_pin'
IDENTIFIER = 'rate.user@example.test'
IP = '203.0.113.10'


@tagged('post_install', '-at_install')
class TestSecurityRateLimit(TransactionCase):

    def setUp(self):
        super().setUp()
        self.model = self.env['namlah.rate.limit'].sudo()

    def _since(self):
        return fields.Datetime.to_string(fields.Datetime.now() - timedelta(minutes=5))

    def test_sixth_attempt_in_window_is_rejected(self):
        for attempt in range(5):
            self.assertTrue(
                rate_check(SCOPE, IDENTIFIER, IP, 5, 900, env=self.env),
                f'attempt {attempt + 1} should be allowed',
            )
            self.assertTrue(rate_record(SCOPE, IDENTIFIER, IP, env=self.env))
        self.assertFalse(rate_check(SCOPE, IDENTIFIER, IP, 5, 900, env=self.env))
        self.assertEqual(
            self.model.count_since(SCOPE, IDENTIFIER, IP, self._since()), 5,
        )

    def test_identifier_is_hmac_not_plaintext(self):
        row = rate_record(SCOPE, IDENTIFIER, IP, env=self.env)
        self.assertNotEqual(row.identifier_hash, IDENTIFIER)
        self.assertNotIn(IDENTIFIER, row.identifier_hash)
        self.assertNotIn(IP, row.identifier_hash + row.ip_hash + str(row.metadata))
        key = self.env['ir.config_parameter'].sudo().get_str(
            'namlah.security.rate_hmac_key', '',
        )
        self.assertEqual(len(key or ''), 64)

        other = rate_record(SCOPE, 'other.user@example.test', IP, env=self.env)
        same = rate_record(SCOPE, IDENTIFIER, IP, env=self.env)
        self.assertNotEqual(other.identifier_hash, row.identifier_hash)
        self.assertEqual(same.identifier_hash, row.identifier_hash)

    def test_throttle_state_is_not_in_memory(self):
        for module_name in ('auth', 'recovery', 'semut'):
            module = importlib.import_module(f'odoo.addons.namlah_api.controllers.{module_name}')
            self.assertFalse(hasattr(module, '_attempts'), module_name)
            self.assertFalse(hasattr(module, '_rate_buckets'), module_name)
            self.assertFalse(hasattr(module, '_lock'), module_name)
