"""Ujian statis skema HR ADR-002 — tanpa DB Odoo live.

Menjalankan::

    python -m unittest discover -s namlah-odoo-addons/namlah_hr/tests -p 'test_*.py'
"""

import ast
import importlib.util
import sys
import types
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


def _install_odoo_stub():
    """Stub Odoo minimal untuk memanggil helper/constraint tanpa DB."""
    keys = ('odoo', 'odoo.exceptions')
    saved = {key: sys.modules.get(key) for key in keys}

    class _Field:
        def __init__(self, *args, **kwargs):
            pass

    odoo = types.ModuleType('odoo')
    odoo.api = types.SimpleNamespace(
        model=lambda func: func,
        model_create_multi=lambda func: func,
        constrains=lambda *args: (lambda func: func),
        depends=lambda *args: (lambda func: func),
    )
    odoo.fields = types.SimpleNamespace(
        Char=_Field, Many2one=_Field, Date=_Field)
    odoo.models = types.SimpleNamespace(Model=type('Model', (), {}))
    odoo._ = lambda text: text
    exceptions = types.ModuleType('odoo.exceptions')
    exceptions.ValidationError = type('ValidationError', (Exception,), {})
    sys.modules['odoo'] = odoo
    sys.modules['odoo.exceptions'] = exceptions
    return saved


def _restore_odoo_stub(saved):
    for key, value in saved.items():
        if value is None:
            sys.modules.pop(key, None)
        else:
            sys.modules[key] = value


def _load_employee_module():
    spec = importlib.util.spec_from_file_location(
        '_namlah_hr_static_under_test', MODELS / 'hr_employee.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeMembershipRow:
    def __init__(self, status='pending', active=False, rid=7):
        self.id = rid
        self.x_status = status
        self.x_active = active

    def exists(self):
        return self


class _FakeMembershipModel:
    def __init__(self, row):
        self.row = row

    def sudo(self):
        return self

    def browse(self, membership_id):
        return self.row if membership_id == self.row.id else None


class HrSchemaTests(unittest.TestCase):
    def test_employee_field_dan_sync_dua_arah(self):
        fields = field_map(MODELS / 'hr_employee.py')
        self.assertEqual(fields['x_membership_id'][0], 'Many2one')
        domain_node = next(kw.value for kw in fields['x_membership_id'][1].keywords
                           if kw.arg == 'domain')
        self.assertIn("'x_status'", ast.dump(domain_node))
        self.assertIn("'active'", ast.dump(domain_node))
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

    def test_constraint_konsistensi_mirror_partner_employee(self):
        source = (MODELS / 'res_partner.py').read_text(encoding='utf-8')
        self.assertIn('ValidationError', source)
        self.assertIn('@api.constrains', source)
        self.assertIn('_MIRROR_FIELDS', source)
        self.assertIn('_SYNC_CONTEXT_KEY', source)
        # Mirror tidak diizinkan jadi sumber kebenaran saat create/write.
        self.assertIn('vals.pop(field, None)', source)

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


    def test_role_mirror_diturunkan_tanpa_membership_aktif(self):
        source = (MODELS / 'hr_employee.py').read_text(encoding='utf-8')
        self.assertIn('_namlah_membership_is_active', source)
        self.assertIn('_namlah_safe_role_vals', source)
        self.assertIn("safe['x_namlah_role_code'] = 'member'", source)
        self.assertIn("getattr(row, 'x_status', False)", source)
        self.assertIn("getattr(row, 'x_active', True) is not False", source)
        # create() ikut disanitasi; write() memeriksa tiap employee.
        self.assertIn(
            '[_namlah_safe_role_vals(self.env, vals) for vals in vals_list]',
            source)
        self.assertIn('role_requested', source)
        self.assertIn('for employee in self:', source)
        self.assertIn('super(HrEmployee, employee).write(safe_vals)', source)

    def test_constraint_employee_menolak_membership_non_aktif(self):
        """AST + pemanggilan stub: constraint benar-benar menolak pending."""
        path = MODELS / 'hr_employee.py'
        source = path.read_text(encoding='utf-8')
        tree = ast.parse(source)
        employee_cls = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == 'HrEmployee')
        constraint = next(
            node for node in employee_cls.body
            if isinstance(node, ast.FunctionDef)
            and node.name == '_check_namlah_membership_active')
        decorators = [ast.dump(node) for node in constraint.decorator_list]
        self.assertTrue(any('constrains' in item and 'x_membership_id' in item
                            for item in decorators), decorators)
        body = ast.dump(constraint)
        self.assertIn('_namlah_membership_is_active', body)
        self.assertIn('ValidationError', body)

        saved = _install_odoo_stub()
        try:
            module = _load_employee_module()
            check = module.HrEmployee._check_namlah_membership_active

            def employee_with(row):
                env = {'x_namlah.membership': _FakeMembershipModel(row)}
                return types.SimpleNamespace(env=env, x_membership_id=row)

            # Active → diperbolehkan.
            check([employee_with(_FakeMembershipRow('active', True))])
            # Tautan kosong → diperbolehkan (pencabutan akses).
            check([employee_with(None)])

            for row in (_FakeMembershipRow('pending', False),
                        _FakeMembershipRow('rejected', False),
                        _FakeMembershipRow('blocked', False),
                        _FakeMembershipRow('active', False)):
                with self.assertRaises(module.ValidationError):
                    check([employee_with(row)])

            # create()/write() tidak boleh mengangkat role istimewa dengan
            # membership pending; role aktif tetap dipertahankan.
            env = {'x_namlah.membership': _FakeMembershipModel(
                _FakeMembershipRow('pending', False))}
            safe = module._namlah_safe_role_vals(
                env, {'x_namlah_role_code': 'ratu', 'x_membership_id': 7})
            self.assertEqual(safe['x_namlah_role_code'], 'member')
            env = {'x_namlah.membership': _FakeMembershipModel(
                _FakeMembershipRow('active', True))}
            safe = module._namlah_safe_role_vals(
                env, {'x_namlah_role_code': 'ratu', 'x_membership_id': 7})
            self.assertEqual(safe['x_namlah_role_code'], 'ratu')
        finally:
            _restore_odoo_stub(saved)


if __name__ == '__main__':
    unittest.main()
