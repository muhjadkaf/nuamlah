"""Static tests for LiveKit invite/audit scaffold in namlah_discuss."""

import ast
import unittest
from pathlib import Path

DISCUSS = Path(__file__).resolve().parents[1]
MODEL = DISCUSS / 'models' / 'livekit_invite.py'
MANIFEST = DISCUSS / '__manifest__.py'
ACCESS = DISCUSS / 'security' / 'ir.access.csv'
VIEW = DISCUSS / 'views' / 'livekit_invite_views.xml'


class LivekitInviteScaffoldTests(unittest.TestCase):
    def test_model_has_required_fields_and_actions(self):
        src = MODEL.read_text(encoding='utf-8')
        for token in [
            "_name = 'x_namlah.livekit.invite'",
            'x_channel_id',
            'x_external_contact',
            'x_scope',
            'x_state',
            'x_expires_at',
            'x_audit_note',
            'x_allow_recording',
            'def action_activate',
            'def action_revoke',
        ]:
            self.assertIn(token, src)

    def test_manifest_security_view_wiring(self):
        manifest = ast.literal_eval(MANIFEST.read_text(encoding='utf-8'))
        self.assertEqual(manifest['version'], '20.0.5.6.0')
        self.assertIn('views/livekit_invite_views.xml', manifest['data'])
        access = ACCESS.read_text(encoding='utf-8')
        self.assertIn('x_namlah.livekit.invite', access)
        view = VIEW.read_text(encoding='utf-8')
        self.assertIn('action_namlah_livekit_invites', view)
        self.assertIn('menu_namlah_livekit_invites', view)


if __name__ == '__main__':
    unittest.main()
