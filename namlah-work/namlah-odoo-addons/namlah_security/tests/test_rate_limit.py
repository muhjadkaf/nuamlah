"""Regresi model: catatan rate limit di DB, HMAC identifier, cleanup harian."""
from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged

IDENTIFIER = 'otp.user@example.test'
IP = '198.51.100.7'


@tagged('post_install', '-at_install')
class TestRateLimitModel(TransactionCase):

    def setUp(self):
        super().setUp()
        self.model = self.env['namlah.rate.limit'].sudo()
        self.since = fields.Datetime.to_string(fields.Datetime.now() - timedelta(minutes=5))

    def test_record_and_count_since(self):
        self.model.record('otp_request', IDENTIFIER, IP, metadata={'route': 'auth/forgot-pin'})
        self.model.record('otp_request', IDENTIFIER, IP)
        self.assertEqual(
            self.model.count_since('otp_request', IDENTIFIER, IP, self.since), 2,
        )
        self.assertEqual(
            self.model.count_since('otp_request', 'someone.else@example.test', IP, self.since), 0,
        )
        self.assertEqual(
            self.model.count_since('otp_verify', IDENTIFIER, IP, self.since), 0,
        )

    def test_identifier_and_ip_are_hashed(self):
        row = self.model.record('otp_request', IDENTIFIER, IP, metadata={'email': IDENTIFIER})
        self.assertNotIn(IDENTIFIER, row.identifier_hash)
        self.assertNotIn(IP, row.identifier_hash + row.ip_hash + str(row.metadata))
        self.assertEqual(len(row.identifier_hash), 64)

    def test_cleanup_old_deletes_only_stale_rows(self):
        old = self.model.record('otp_request', IDENTIFIER, IP)
        fresh = self.model.record('otp_request', IDENTIFIER, IP)
        stale_date = fields.Datetime.to_string(fields.Datetime.now() - timedelta(days=3))
        self.env.cr.execute(
            'UPDATE namlah_rate_limit SET create_date = %s WHERE id = %s',
            (stale_date, old.id),
        )
        self.assertGreaterEqual(self.model.cleanup_old(days=1), 1)
        self.assertFalse(old.exists())
        self.assertTrue(fresh.exists())
