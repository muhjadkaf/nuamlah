"""Ujian statis skema HR ADR-002 — tanpa DB Odoo live.

Menjalankan::

    python -m unittest discover -s namlah-odoo-addons/namlah_hr/tests -p 'test_*.py'
"""

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADDONS = ROOT.parent
MODELS = ROOT / 'models'
VIEWS = ROOT / 'views'
MIGRATION = ROOT / 'migrations' / '20.0.2.0.0' / 'post-migration.py'


def field_map(path):
    """Petakan `x = fields.Tipe(...)` dari AST tanpa mengimpor Odoo."""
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


def method_names(path):
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    return {
        node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
    }


class HrSchemaTests(unittest.TestCase):
    def test_employee_field_dan_sync_dua_arah(self):
        fields = field_map(MODELS / 'hr_employee.py')
        self.assertEqual(fields['x_membership_id'][0], 'Many2one')
        self.assertEqual(fields['x_role_valid_until'][0], 'Date')
        # Field lama tetap ada.
        for name in ('x_namlah_semut_id', 'x_namlah_koloni_code', 'x_namlah_role_code'):
            self.assertIn(name, fields)

        methods = method_names(MODELS / 'hr_employee.py')
        self.assertTrue({'create', 'write'} <= methods)
        source = (MODELS / 'hr_employee.py').read_text(encoding='utf-8')
        self.assertIn('namlah_skip_employee_partner_sync', source)
        self.assertIn('x_namlah_employee_id', source)
        self.assertIn('sudo()', source)

    def test_department_status_analytic_dan_parent(self):
        fields = field_map(MODELS / 'hr_department.py')
        self.assertEqual(fields['x_namlah_koloni_code'][0], 'Char')
        kind, call = fields['x_namlah_status']
        self.assertEqual(kind, 'Selection')
        self.assertEqual(
            selection_values(call), ('draft', 'active', 'archived'))
        self.assertEqual(fields['x_namlah_analytic_account_id'][0], 'Many2one')
        self.assertEqual(fields['x_namlah_parent_department_id'][0], 'Many2one')

    def test_partner_mirror_dan_employee_linkage(self):
        fields = field_map(MODELS / 'res_partner.py')
        self.assertEqual(fields['x_namlah_employee_id'][0], 'Many2one')
        methods = method_names(MODELS / 'res_partner.py')
        self.assertTrue({'create', 'write', '_namlah_sync_from_employee'} <= methods)
        source = (MODELS / 'res_partner.py').read_text(encoding='utf-8')
        # Context yang sama dipakai kedua model -> tidak ada rekursi.
        self.assertIn('from .hr_employee import', source)
        self.assertIn('_SYNC_CONTEXT_KEY', source)
        employee_source = (MODELS / 'hr_employee.py').read_text(encoding='utf-8')
        self.assertIn("_SYNC_CONTEXT_KEY = 'namlah_skip_employee_partner_sync'",
                      employee_source)
        mirror_definition = next(
            line for line in employee_source.splitlines()
            if line.startswith('_MIRROR_FIELDS = '))
        for name in ('x_namlah_semut_id', 'x_namlah_role_code', 'x_namlah_koloni_code'):
            self.assertIn(name, mirror_definition)
            # Field mirror aslinya tetap didefinisikan di namlah_core.
            core_partner = (ADDONS / 'namlah_core' / 'models' / 'res_partner.py')
            self.assertIn(name, core_partner.read_text(encoding='utf-8'))

    def test_membership_relasi_hr_tidak_duplikat_di_core(self):
        fields = field_map(MODELS / 'x_namlah_membership.py')
        self.assertEqual(fields['x_employee_id'][1].args[0].value, 'hr.employee')
        self.assertEqual(fields['x_department_id'][1].args[0].value, 'hr.department')

    def test_view_menampilkan_field_baru(self):
        employee_view = (VIEWS / 'hr_employee_views.xml').read_text(encoding='utf-8')
        department_view = (VIEWS / 'hr_department_views.xml').read_text(encoding='utf-8')
        for name in ('x_membership_id', 'x_role_valid_until',
                     'x_employee_id', 'x_department_id'):
            self.assertIn('name="%s"' % name, employee_view)
        for name in ('x_namlah_status', 'x_namlah_analytic_account_id',
                     'x_namlah_parent_department_id'):
            self.assertIn('name="%s"' % name, department_view)

    def test_migrasi_idempoten_dan_backfill(self):
        source = MIGRATION.read_text(encoding='utf-8')
        self.assertIn('if not version:', source)
        self.assertIn("('x_namlah_is_koloni', '=', True)", source)
        self.assertIn("'x_namlah_status': 'active'", source)
        self.assertIn("'x_namlah_employee_id': matches.id", source)
        self.assertIn('len(matches) != 1', source)
        self.assertIn('sudo()', source)

    def test_manifest_versi(self):
        version = eval(compile(
            (ROOT / '__manifest__.py').read_text(encoding='utf-8'),
            '__manifest__.py', 'eval'))['version']
        self.assertEqual(version, '20.0.2.0.0')


if __name__ == '__main__':
    unittest.main()
