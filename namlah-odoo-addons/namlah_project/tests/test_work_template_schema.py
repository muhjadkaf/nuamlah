"""Static schema/validation tests for x_namlah.work.template platform foundation.

Run without Odoo:
    python -m unittest discover -s namlah-odoo-addons/namlah_project/tests -p 'test_*.py'
"""

import ast
import json
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
MODEL = PROJECT / 'models' / 'work_template.py'
MANIFEST = PROJECT / '__manifest__.py'
MIGRATION = PROJECT / 'migrations' / '20.0.5.1.0' / 'post-migration.py'


def field_map(path):
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    result = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Call):
            continue
        func = node.value.func
        if not (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
                and func.value.id == 'fields'):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name):
                result[target.id] = (func.attr, node.value)
    return result


def selection_values(call):
    for arg in call.args:
        if isinstance(arg, (ast.List, ast.Tuple)):
            values = [
                item.elts[0].value for item in arg.elts
                if isinstance(item, ast.Tuple) and item.elts
                and isinstance(item.elts[0], ast.Constant)
            ]
            if values:
                return tuple(values)
    return ()


def load_pure_functions():
    source = MODEL.read_text(encoding='utf-8')
    tree = ast.parse(source)
    wanted = {'validate_proof_schema', 'validate_template_config'}
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
    assigns = [n for n in tree.body if isinstance(n, ast.Assign)]
    mod = ast.Module(body=assigns + nodes, type_ignores=[])
    ns = {'json': json}
    exec(compile(mod, str(MODEL), 'exec'), ns)
    return ns


class WorkTemplateSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fields = field_map(MODEL)
        cls.ns = load_pure_functions()

    def test_platform_foundation_fields_exist(self):
        expected = {
            'x_domain': 'Selection',
            'x_creates_record': 'Selection',
            'x_target_model': 'Char',
            'x_proof_schema': 'Text',
            'x_version': 'Char',
            'x_valid_from': 'Date',
            'x_valid_until': 'Date',
            'x_deprecated': 'Boolean',
            'x_audit_required': 'Boolean',
        }
        for name, kind in expected.items():
            self.assertIn(name, self.fields, name)
            self.assertEqual(self.fields[name][0], kind, name)

    def test_selection_values(self):
        self.assertEqual(
            selection_values(self.fields['x_creates_record'][1]),
            ('task', 'record', 'both'),
        )
        self.assertIn('logistics', selection_values(self.fields['x_domain'][1]))
        self.assertIn('community', selection_values(self.fields['x_domain'][1]))

    def test_proof_schema_validation(self):
        validate = self.ns['validate_proof_schema']
        ok, errs = validate('')
        self.assertTrue(ok)
        self.assertEqual(errs, [])
        ok, errs = validate('[{"type":"qr_product"},{"type":"gps"}]')
        self.assertTrue(ok)
        ok, errs = validate('[{"type":"unknown_type"}]')
        self.assertFalse(ok)
        self.assertTrue(any('unknown_proof_type' in e for e in errs))
        ok, errs = validate('{bad json')
        self.assertFalse(ok)

    def test_template_config_validation(self):
        validate = self.ns['validate_template_config']
        ok, errs = validate('task', None, True)
        self.assertTrue(ok)
        ok, errs = validate('record', None, True)
        self.assertFalse(ok)
        self.assertIn('target_model_required', errs)
        ok, errs = validate('both', 'x_namlah.product.submission', True)
        self.assertTrue(ok)
        ok, errs = validate('task', None, False)
        self.assertFalse(ok)
        self.assertIn('audit_required_must_be_true', errs)

    def test_manifest_and_migration(self):
        manifest = ast.literal_eval(MANIFEST.read_text(encoding='utf-8'))
        self.assertEqual(manifest['version'], '20.0.5.1.0')
        self.assertTrue(MIGRATION.exists(), 'migration 20.0.5.1.0 harus ada')


if __name__ == '__main__':
    unittest.main()