"""Static tests for Gate Health / admin control scaffolding."""

import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
MANIFEST = PROJECT / '__manifest__.py'
VIEW = PROJECT / 'views' / 'gate_health_views.xml'


class GateHealthViewTests(unittest.TestCase):
    def test_manifest_registers_gate_health_view(self):
        text = MANIFEST.read_text(encoding='utf-8')
        self.assertIn('views/gate_health_views.xml', text)

    def test_gate_health_actions_and_menu(self):
        text = VIEW.read_text(encoding='utf-8')
        for token in [
            'action_gate_health_tasks_pending_proof',
            'action_gate_health_data_access_requested',
            'action_gate_health_template_applications',
            'action_gate_health_events',
            'menu_namlah_gate_health_root',
            'x_namlah.event',
            'x_namlah.data_access',
            'x_namlah.template.application',
            "x_namlah_proof_status','in',['required','pending','submitted']",
        ]:
            self.assertIn(token, text)


if __name__ == '__main__':
    unittest.main()
