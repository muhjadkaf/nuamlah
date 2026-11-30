"""Static tests for template proof enforcement on task stage transitions.

Run without Odoo:
    python -m unittest discover -s namlah-odoo-addons/namlah_project/tests -p 'test_*.py'
"""

import ast
import json
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
TASK = PROJECT / 'models' / 'project_task.py'
SERVICE = PROJECT / 'models' / 'mission_service.py'
APP = PROJECT / 'models' / 'template_application.py'


def load_helpers():
    ns = {'json': json, 'logging': __import__('logging'), '__name__': 'test_stage_proof_gate'}
    # load dependencies from work_template
    wt = PROJECT / 'models' / 'work_template.py'
    wt_tree = ast.parse(wt.read_text(encoding='utf-8'))
    wt_nodes = [
        n for n in wt_tree.body
        if isinstance(n, ast.Assign)
        or (isinstance(n, ast.FunctionDef) and n.name in {'validate_proof_schema', 'validate_template_config'})
    ]
    exec(compile(ast.Module(body=wt_nodes, type_ignores=[]), str(wt), 'exec'), ns)

    source = APP.read_text(encoding='utf-8')
    tree = ast.parse(source)
    wanted = {
        'normalize_proof_payload',
        'proof_types_satisfied',
        'evaluate_template_stage_transition',
    }
    nodes = []
    for n in tree.body:
        if isinstance(n, ast.Assign):
            nodes.append(n)
        if isinstance(n, ast.FunctionDef) and n.name in wanted:
            nodes.append(n)
    mod = ast.Module(body=nodes, type_ignores=[])
    exec(compile(mod, str(APP), 'exec'), ns)
    return ns


class StageProofGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = load_helpers()
        cls.task_src = TASK.read_text(encoding='utf-8')
        cls.service_src = SERVICE.read_text(encoding='utf-8')

    def test_task_has_proof_payload_and_guard_wiring(self):
        self.assertIn('x_namlah_proof_payload', self.task_src)
        self.assertIn('_namlah_check_template_proof_guard', self.task_src)
        self.assertIn('proof_types_satisfied', self.task_src)
        self.assertIn('template.proof_rejected', self.task_src)
        self.assertIn('template.stage_transition', self.task_src)
        self.assertIn('self._namlah_check_template_proof_guard(old_stages)', self.task_src)

    def test_service_has_submit_template_proof(self):
        self.assertIn('def namlah_submit_template_proof', self.service_src)
        self.assertIn('template.proof_submitted', self.service_src)
        self.assertIn('x_namlah_proof_payload', self.service_src)

    def test_submit_proof_accepts_payload(self):
        self.assertIn('proof_payload=None', self.service_src)
        self.assertIn('normalize_proof_payload', self.service_src)
        self.assertIn('proof_types_satisfied', self.service_src)
        self.assertIn('template.proof_submitted', self.service_src)

    def test_evaluate_blocks_fold_when_required_proof_missing(self):
        ev = self.ns['evaluate_template_stage_transition']
        schema = json.dumps({'stages': [{'proof': [{'type': 'qr_product', 'required': True}, {'type': 'gps', 'required': True}]}]})
        r = ev(stage_fold=True, schema_raw=schema, payload=[{'type': 'qr_product'}])
        self.assertTrue(r['blocked'])
        self.assertIn('gps', r['missing'])

    def test_evaluate_allows_fold_when_proof_complete(self):
        ev = self.ns['evaluate_template_stage_transition']
        schema = json.dumps([{'type': 'photo', 'required': True}])
        r = ev(stage_fold=True, schema_raw=schema, payload=[{'type': 'photo', 'url': 'x'}])
        self.assertFalse(r['blocked'])
        self.assertTrue(r['ok'])

    def test_evaluate_allows_when_no_schema_or_force(self):
        ev = self.ns['evaluate_template_stage_transition']
        self.assertFalse(ev(stage_fold=True, schema_raw='', payload=None)['blocked'])
        schema = json.dumps([{'type': 'gps', 'required': True}])
        r = ev(stage_fold=True, schema_raw=schema, payload=None, force=True)
        self.assertFalse(r['blocked'])
        self.assertTrue(r['ok'])

    def test_evaluate_non_fold_with_schema_audits(self):
        ev = self.ns['evaluate_template_stage_transition']
        schema = json.dumps([{'type': 'gps', 'required': True}])
        r = ev(stage_fold=False, schema_raw=schema, payload=[{'type': 'gps'}])
        self.assertFalse(r['blocked'])
        self.assertTrue(r['should_audit'])


if __name__ == '__main__':
    unittest.main()
