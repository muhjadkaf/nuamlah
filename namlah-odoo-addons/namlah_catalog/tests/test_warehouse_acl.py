"""Tes statis/unit ACL warehouse ADR-002 D6 — TANPA registry atau DB live.

Helper di ``models/namlah_acl.py`` sengaja murni Python. Tes ini mengekstrak
fungsi-fungsi tersebut lewat AST supaya bisa dijalankan dengan
``python -m unittest`` biasa, sekaligus mengecek determinisme domain restriction
di ``security/ir.access.csv``.
"""

import ast
import csv
import pathlib
import unittest

_MODULE_DIR = pathlib.Path(__file__).resolve().parents[1]
_ACL_SOURCE = _MODULE_DIR / 'models' / 'namlah_acl.py'
_CSV_SOURCE = _MODULE_DIR / 'security' / 'ir.access.csv'


def _assigned_name(node):
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        return node.targets[0].id
    return None


def _load_pure_helpers():
    """Ambil konstanta + fungsi murni dari namlah_acl.py tanpa import Odoo."""
    wanted_names = {'_clean_code', 'allowed_koloni_codes', 'koloni_acl_domain'}
    wanted_constants = {'ALL_KOLONI_CODES', '_CODE_FIELD', '_DEPARTMENT_FIELD'}
    tree = ast.parse(_ACL_SOURCE.read_text(encoding='utf-8'))
    nodes = [
        node for node in tree.body
        if (isinstance(node, ast.FunctionDef) and node.name in wanted_names)
        or _assigned_name(node) in wanted_constants
    ]
    module = ast.Module(body=nodes, type_ignores=[])
    ast.fix_missing_locations(module)
    namespace = {}
    exec(compile(module, str(_ACL_SOURCE), 'exec'), namespace)  # noqa: S102 - source internal modul
    return namespace, tree


class _FakeDepartment:
    def __init__(self, code):
        self.x_namlah_koloni_code = code


class _FakeEmployee:
    def __init__(self, code='', department_code=''):
        self.x_namlah_koloni_code = code
        self.department_id = _FakeDepartment(department_code) if department_code else None


class _FakePartner:
    def __init__(self, code):
        self.x_namlah_koloni_code = code


class _FakeUser:
    def __init__(self, *, system=False, employee=None, partner_code=''):
        self._system = system
        self.employee_id = employee
        self.partner_id = _FakePartner(partner_code) if partner_code else None

    def has_group(self, xmlid):
        return bool(self._system and xmlid == 'base.group_system')


class TestAllowedKoloniCodes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helpers, cls.tree = _load_pure_helpers()

    def test_admin_returns_all_sentinel(self):
        self.assertEqual(self.helpers['allowed_koloni_codes'](_FakeUser(system=True)), 'ALL')

    def test_kode_dari_tiga_sumber_didedup_dan_diurutkan(self):
        user = _FakeUser(
            employee=_FakeEmployee(code='KB', department_code='KA'),
            partner_code='KC',
        )
        self.assertEqual(self.helpers['allowed_koloni_codes'](user), ('KA', 'KB', 'KC'))

    def test_tanpa_sumber_kode_menghasilkan_tuple_kosong(self):
        user = _FakeUser(employee=_FakeEmployee(), partner_code='  ')
        self.assertEqual(self.helpers['allowed_koloni_codes'](user), ())

    def test_helper_tidak_memakai_company_ids(self):
        function = next(
            node for node in self.tree.body
            if isinstance(node, ast.FunctionDef) and node.name == 'allowed_koloni_codes'
        )
        body = function.body[1:] if ast.get_docstring(function) else function.body
        self.assertNotIn('company_ids', ast.dump(ast.Module(body=body, type_ignores=[])))

    def test_domain_deterministik_untuk_kumpulan_kode_sama(self):
        expected = [
            '|',
            ('x_namlah_koloni_code', 'in', ['KA', 'KB']),
            ('x_namlah_department_id.x_namlah_koloni_code', 'in', ['KA', 'KB']),
        ]
        self.assertEqual(self.helpers['koloni_acl_domain'](('KA', 'KB')), expected)
        self.assertEqual(self.helpers['koloni_acl_domain'](('KB', 'KA')), expected)
        self.assertEqual(self.helpers['koloni_acl_domain'](self.helpers['allowed_koloni_codes'](_FakeUser(
            employee=_FakeEmployee(code='KB', department_code='KA'),
        ))), expected)

    def test_domain_admin_true_dan_tanpa_kode_false(self):
        self.assertEqual(self.helpers['koloni_acl_domain']('ALL'), [])
        self.assertEqual(self.helpers['koloni_acl_domain'](()), [('id', '=', False)])


class TestAccessCsv(unittest.TestCase):
    def test_restriction_stock_memanggil_helper_dan_tanpa_company_ids(self):
        with _CSV_SOURCE.open(encoding='utf-8', newline='') as handle:
            rows = list(csv.DictReader(handle))
        restricted = {
            row['model_id']: row
            for row in rows
            if row['model_id'] in ('stock.location', 'stock.picking', 'stock.move')
            and not row['group_id/id']
        }
        self.assertEqual(set(restricted), {'stock.location', 'stock.picking', 'stock.move'})
        for model, row in restricted.items():
            self.assertEqual(row['domain'], 'user.x_namlah_stock_acl_domain()', model)
            self.assertEqual(row['operation'], 'crud', model)
        for row in rows:
            self.assertNotIn('company_ids', ''.join(row.values()))


if __name__ == '__main__':
    unittest.main()
