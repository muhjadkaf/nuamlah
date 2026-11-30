"""Regresi: PIN legacy → scrypt (upgrade sekali), salt unik, tanpa plaintext."""
import json
import secrets
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged

from ..controllers import helpers
from ..controllers.helpers import clear_pin, hash_pin, set_pin, verify_pin

PIN = '135790'


@tagged('post_install', '-at_install')
class TestSecurityPinKdf(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        suffix = secrets.token_hex(4)
        users = cls.env['res.users'].with_context(no_reset_password=True)
        group = cls.env.ref('base.group_portal')
        cls.user_a = users.create({
            'name': 'PIN KDF A',
            'login': f'pin-kdf-a-{suffix}@test.namlah.local',
            'group_ids': [(6, 0, [group.id])],
        })
        cls.user_b = users.create({
            'name': 'PIN KDF B',
            'login': f'pin-kdf-b-{suffix}@test.namlah.local',
            'group_ids': [(6, 0, [group.id])],
        })
        cls.credentials = cls.env['namlah.pin.credential'].sudo()
        cls.icp = cls.env['ir.config_parameter'].sudo()

    def test_legacy_pin_upgraded_on_first_successful_verify(self):
        self.icp.set_str(f'namlah.pin.{self.user_a.id}', hash_pin(PIN, env=self.env))
        self.assertEqual(self.credentials.search_count([('user_id', '=', self.user_a.id)]), 0)

        # Satu verifikasi legacy berhasil, langsung ditulis ulang ke scrypt.
        self.assertTrue(verify_pin(self.env, self.user_a.id, PIN))
        row = self.credentials.search([('user_id', '=', self.user_a.id)], limit=1)
        self.assertTrue(row)
        self.assertEqual(row.kdf, 'scrypt')
        self.assertEqual(row.params['n'], 16384)
        self.assertEqual(len(row.salt), 32)  # 16 byte hex
        self.assertEqual(len(row.hash), 64)  # sha256 hex
        # Hash lama sengaja dipertahankan sampai cutoff/flag cleanup (rollback aman).
        self.assertTrue(self.icp.get_str(f'namlah.pin.{self.user_a.id}', ''))

        # Verifikasi berikutnya memakai KDF, bukan ICP legacy.
        self.assertTrue(verify_pin(self.env, self.user_a.id, PIN))
        self.assertFalse(verify_pin(self.env, self.user_a.id, '999999'))

    def test_legacy_mismatch_does_not_upgrade(self):
        self.icp.set_str(f'namlah.pin.{self.user_a.id}', hash_pin('999999', env=self.env))
        self.assertFalse(verify_pin(self.env, self.user_a.id, PIN))
        self.assertEqual(self.credentials.search_count([('user_id', '=', self.user_a.id)]), 0)
        self.assertTrue(self.icp.get_str(f'namlah.pin.{self.user_a.id}', ''))

    def test_legacy_cleanup_flag_removes_old_icp(self):
        self.icp.set_str(f'namlah.pin.{self.user_a.id}', hash_pin(PIN, env=self.env))
        self.assertTrue(verify_pin(self.env, self.user_a.id, PIN))
        self.assertTrue(self.icp.get_str(f'namlah.pin.{self.user_a.id}', ''))
        with patch.object(helpers, '_security_flag',
                          side_effect=lambda name, default=False: name.endswith('legacy_cleanup')):
            set_pin(self.env, self.user_a.id, PIN)
        self.assertFalse(self.icp.get_str(f'namlah.pin.{self.user_a.id}', ''))
        self.assertTrue(verify_pin(self.env, self.user_a.id, PIN))

    def test_same_pin_different_salt_and_hash(self):
        self.assertTrue(set_pin(self.env, self.user_a.id, PIN))
        self.assertTrue(set_pin(self.env, self.user_b.id, PIN))
        rows = self.credentials.search([('user_id', 'in', [self.user_a.id, self.user_b.id])])
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(rows[0].salt, rows[1].salt)
        self.assertNotEqual(rows[0].hash, rows[1].hash)
        for row in rows:
            stored = row.salt + row.hash + json.dumps(row.params)
            self.assertNotIn(PIN, stored)
            self.assertTrue(verify_pin(self.env, row.user_id.id, PIN))

    def test_clear_pin_removes_kdf_and_legacy(self):
        self.icp.set_str(f'namlah.pin.{self.user_a.id}', hash_pin(PIN, env=self.env))
        self.assertTrue(clear_pin(self.env, self.user_a.id))
        self.assertFalse(verify_pin(self.env, self.user_a.id, PIN))
        self.assertFalse(self.icp.get_str(f'namlah.pin.{self.user_a.id}', ''))
        self.assertEqual(self.credentials.search_count([('user_id', '=', self.user_a.id)]), 0)
