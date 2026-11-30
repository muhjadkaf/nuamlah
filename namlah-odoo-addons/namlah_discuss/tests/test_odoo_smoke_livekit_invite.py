"""Odoo-runnable smoke test for LiveKit invite scaffold.

Skipped when Odoo is not installed.
Run in Odoo:
  odoo -d <db> -u namlah_discuss --test-tags=namlah_discuss_smoke --stop-after-init
"""

import unittest

try:
    from odoo.tests import TransactionCase, tagged
    ODOO_AVAILABLE = True
except Exception:  # pragma: no cover
    TransactionCase = unittest.TestCase
    def tagged(*args, **kwargs):
        def deco(c):
            return c
        return deco
    ODOO_AVAILABLE = False


@tagged('post_install', '-at_install', 'namlah_discuss_smoke')
class TestLivekitInviteSmoke(TransactionCase):
    @classmethod
    def setUpClass(cls):
        if not ODOO_AVAILABLE:
            raise unittest.SkipTest('Odoo not installed')
        super().setUpClass()

    def test_invite_activate_revoke(self):
        if not ODOO_AVAILABLE:
            self.skipTest('Odoo not installed')
        Invite = self.env['x_namlah.livekit.invite'].sudo()
        inv = Invite.create({
            'x_name': 'room-smoke',
            'x_external_contact': 'guest@example.test',
            'x_scope': 'external',
            'x_koloni_code': 'SMK-KOL',
            'x_allow_recording': False,
        })
        self.assertEqual(inv.x_state, 'draft')
        inv.action_activate()
        self.assertEqual(inv.x_state, 'active')
        inv.action_revoke('smoke revoke')
        self.assertEqual(inv.x_state, 'revoked')
        self.assertEqual(inv.x_revoke_reason, 'smoke revoke')

    def test_token_generation_and_audit(self):
        if not ODOO_AVAILABLE:
            self.skipTest('Odoo not installed')
        ICP = self.env['ir.config_parameter'].sudo()
        ICP.set_str('namlah_discuss.livekit_url', 'wss://example.livekit.test')
        ICP.set_str('namlah_discuss.livekit_api_key', 'testkey123')
        ICP.set_str('namlah_discuss.livekit_api_secret', 'testsecret456')
        Invite = self.env['x_namlah.livekit.invite'].sudo()
        inv = Invite.create({
            'x_name': 'room-token-smoke',
            'x_scope': 'external',
            'x_koloni_code': 'SMK-KOL',
            'x_identity': 'guest-smoke',
        })
        inv.action_activate()
        result = inv.generate_join_token(ttl=300)
        self.assertEqual(result['room'], 'room-token-smoke')
        self.assertEqual(result['identity'], 'guest-smoke')
        self.assertIn('token', result)
        self.assertEqual(len(result['token'].split('.')), 3)
        self.assertTrue(inv.x_last_token_at)
        self.assertTrue(inv.x_token_hint)
        self.assertNotIn('testsecret456', inv.x_token_hint or '')
        self.assertNotIn('testsecret456', inv.x_audit_log or '')
        self.assertIn('livekit.token_issued', inv.x_audit_log or '')
