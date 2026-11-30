"""Static tests for template application/proof helpers.

Run without Odoo:
    python -m unittest discover -s namlah-odoo-addons/namlah_project/tests -p 'test_*.py'
"""

import ast
import json
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
MODEL = PROJECT / 'models' / 'template_application.py'
ACCESS = PROJECT / 'security' / 'ir.access.csv'


def load_pure_functions():
    source = MODEL.read_text(encoding='utf-8')
    tree = ast.parse(source)
    wanted = {'normalize_proof_payload', 'proof_types_satisfied'}
    nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.Assign))]
    # keep only wanted functions and safe assigns (json/logging not needed; json used)
    selected = []
    for n in nodes:
        if isinstance(n, ast.FunctionDef) and n.name in wanted:
            selected.append(n)
    mod = ast.Module(body=selected, type_ignores=[])
    ns = {'json': json}
    # provide dependency validate_proof_schema by loading from work_template
    wt = PROJECT / 'models' / 'work_template.py'
    wt_tree = ast.parse(wt.read_text(encoding='utf-8'))
    wt_nodes = [n for n in wt_tree.body if isinstance(n, ast.Assign) or (isinstance(n, ast.FunctionDef) and n.name == 'validate_proof_schema')]
    exec(compile(ast.Module(body=wt_nodes, type_ignores=[]), str(wt), 'exec'), ns)
    exec(compile(mod, str(MODEL), 'exec'), ns)
    return ns


class TemplateApplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = load_pure_functions()
        cls.source = MODEL.read_text(encoding='utf-8')

    def test_model_declared(self):
        self.assertIn("_name = 'x_namlah.template.application'", self.source)
        self.assertIn('def action_apply', self.source)
        self.assertIn('def action_revoke', self.source)
        self.assertIn('_emit_event', self.source)

    def test_access_control_entries(self):
        text = ACCESS.read_text(encoding='utf-8')
        self.assertIn('namlah_template_application_ratu', text)
        self.assertIn('x_namlah.template.application', text)

    def test_ui_wiring(self):
        manifest = (PROJECT / '__manifest__.py').read_text(encoding='utf-8')
        self.assertIn('views/template_application_views.xml', manifest)
        view = (PROJECT / 'views' / 'template_application_views.xml').read_text(encoding='utf-8')
        self.assertIn('action_namlah_template_applications', view)
        self.assertIn('menu_namlah_template_applications', view)
        self.assertIn('x_namlah.template.application', view)

    def test_normalize_proof_payload(self):
        norm = self.ns['normalize_proof_payload']
        self.assertEqual(norm(None), {'items': []})
        self.assertEqual(norm([{'type': 'gps'}]), {'items': [{'type': 'gps'}]})
        self.assertEqual(norm({'type': 'gps'}), {'items': [{'type': 'gps'}]})

    def test_proof_types_satisfied(self):
        check = self.ns['proof_types_satisfied']
        schema = json.dumps({'stages': [{'proof': [{'type': 'qr_product', 'required': True}, {'type': 'gps', 'required': True}]}]})
        ok, missing, errs = check(schema, [{'type': 'qr_product'}, {'type': 'gps'}])
        self.assertTrue(ok)
        self.assertEqual(missing, [])
        ok, missing, errs = check(schema, [{'type': 'qr_product'}])
        self.assertFalse(ok)
        self.assertIn('gps', missing)
        ok, missing, errs = check(schema, '{bad')
        self.assertFalse(ok)


if __name__ == '__main__':
    unittest.main()