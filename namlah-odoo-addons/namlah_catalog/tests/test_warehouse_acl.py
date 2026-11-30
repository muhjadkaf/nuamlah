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
    wanted_names = {
        '_clean_code', 'allowed_koloni_codes', '_membership_is_active',
        'allowed_roles', 'koloni_acl_domain',
    }
    wanted_constants = {
        'ALL_KOLONI_CODES', '_CODE_FIELD', '_DEPARTMENT_FIELD',
        '_ROLE_FIELD', '_ROLE_PATH',
    }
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


class _FakeMembership:
    def __init__(self, role='', status='active', active=True, renewal_state='valid'):
        self.x_namlah_role_code = role
        self.x_status = status
        self.x_active = active
        self.x_renewal_state = renewal_state


class _FakeEmployee:
    def __init__(self, code='', department_code='', membership=None):
        self.x_namlah_koloni_code = code
        self.department_id = _FakeDepartment(department_code) if department_code else None
        self.x_membership_id = membership


class _FakePartner:
    def __init__(self, code, membership=None):
        self.x_namlah_koloni_code = code
        self.x_membership_id = membership


class _FakeUser:
    def __init__(self, *, system=False, employee=None, partner_code='',
                 membership=None):
        self._system = system
        self.employee_id = employee
        self.partner_id = (
            _FakePartner(partner_code, membership) if partner_code else None)

    def sudo(self):
        return self

    def has_group(self, xmlid):
        return bool(self._system and xmlid == 'base.group_system')


class _FakeStockEmployee:
    def __init__(self, role=''):
        self.x_namlah_role_code = role


class _FakeStockDepartment:
    def __init__(self, code='', employees=()):
        self.x_namlah_koloni_code = code
        self.employee_ids = list(employees)


class _FakeStockRecord:
    """Record gudang: kode koloni langsung, department, dan role karyawannya."""

    def __init__(self, code='', department_code='', role_codes=()):
        self.x_namlah_koloni_code = code
        self.x_namlah_department_id = _FakeStockDepartment(
            department_code,
            [_FakeStockEmployee(role) for role in role_codes],
        )


def _field_value(record, path):
    value = record
    for part in path.split('.'):
        if value is None:
            return None
        value = getattr(value, part, None)
        if isinstance(value, (list, tuple)):
            return list(value)
    return value


def _match_term(record, term):
    field, operator, expected = term
    value = _field_value(record, field)
    if operator == 'in':
        if isinstance(value, (list, tuple)):
            return bool(set(value) & set(expected))
        return value in expected
    if operator == '=':
        return value == expected
    raise AssertionError(f'operator domain tak didukung: {operator!r}')


def _evaluate_domain(domain, record, pos=0):
    """Evaluasi domain prefix Odoo (``|``/``&``) tanpa registry/DB."""
    operator = domain[pos]
    pos += 1
    if operator in ('|', '&'):
        left, pos = _evaluate_domain(domain, record, pos)
        right, pos = _evaluate_domain(domain, record, pos)
        return ((left or right) if operator == '|' else (left and right)), pos
    return _match_term(record, operator), pos


def _domain_matches(domain, record):
    if not domain:
        return True  # domain kosong = TRUE (sentinel admin)
    matched, consumed = _evaluate_domain(domain, record)
    assert consumed == len(domain), f'domain tidak ter_evaluasi penuh: {domain!r}'
    return matched


class TestAllowedKoloniCodes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helpers, cls.tree = _load_pure_helpers()

    def test_admin_returns_all_sentinel(self):
        self.assertEqual(self.helpers['allowed_koloni_codes'](_FakeUser(system=True)), 'ALL')

    def test_kode_dari_tiga_sumber_didedup_dan_diurutkan(self):
        user = _FakeUser(
            employee=_FakeEmployee(
                code='KB', department_code='KA', membership=_FakeMembership()),
            partner_code='KC',
        )
        self.assertEqual(self.helpers['allowed_koloni_codes'](user), ('KA', 'KB', 'KC'))

    def test_tanpa_sumber_kode_menghasilkan_tuple_kosong(self):
        user = _FakeUser(
            employee=_FakeEmployee(membership=_FakeMembership()), partner_code='  ')
        self.assertEqual(self.helpers['allowed_koloni_codes'](user), ())

    def test_scope_ditolak_tanpa_membership_aktif(self):
        """ADR-002 D3/D6: mirror koloni lama tidak boleh membuka akses gudang."""
        allowed = self.helpers['allowed_koloni_codes']
        stale = _FakeUser(
            employee=_FakeEmployee(code='KB', department_code='KA'),
            partner_code='KC',
        )
        self.assertEqual(allowed(stale), ())
        for attrs in ({'status': 'pending'}, {'active': False},
                      {'renewal_state': 'expired'}):
            disabled = _FakeMembership(**attrs)
            user = _FakeUser(
                employee=_FakeEmployee(code='KB', membership=disabled),
                partner_code='KC', membership=disabled)
            self.assertEqual(allowed(user), (), attrs)
        # Fallback partner saja juga wajib tervalidasi.
        partner_only = _FakeUser(
            partner_code='KC', membership=_FakeMembership(status='pending'))
        self.assertEqual(allowed(partner_only), ())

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
            employee=_FakeEmployee(
                code='KB', department_code='KA', membership=_FakeMembership()),
        ))), expected)

    def test_domain_admin_true_dan_tanpa_kode_false(self):
        domain = self.helpers['koloni_acl_domain']
        self.assertEqual(domain('ALL'), [])
        self.assertEqual(domain('ALL', ('kurir',)), [])
        self.assertTrue(_domain_matches(domain('ALL'), _FakeStockRecord('KB')))
        self.assertEqual(domain(()), [('id', '=', False)])
        self.assertEqual(domain((), ('kurir',)), [('id', '=', False)])
        self.assertEqual(domain([], ('kurir',)), [('id', '=', False)])
        self.assertFalse(_domain_matches(
            domain((), ('kurir',)), _FakeStockRecord('KB', 'KB', ('kurir',))))

    def test_role_hanya_diakui_dari_membership_aktif(self):
        allowed_roles = self.helpers['allowed_roles']
        active = _FakeMembership(role='kurir')
        user = _FakeUser(employee=_FakeEmployee(membership=active))
        self.assertEqual(allowed_roles(user), ('kurir',))
        for attrs in ({'status': 'pending'}, {'active': False},
                      {'renewal_state': 'expired'}):
            disabled = _FakeMembership(role='kurir', **attrs)
            self.assertEqual(
                allowed_roles(_FakeUser(employee=_FakeEmployee(membership=disabled))),
                (), attrs)
        # Role dari field mirror tanpa membership tidak diterima (D3).
        self.assertEqual(allowed_roles(_FakeUser(employee=_FakeEmployee())), ())


class TestKoloniAclDomainScope(unittest.TestCase):
    """ADR-002 D6: role bukan scope; kode koloni tervalidasi yang memutuskan."""

    @classmethod
    def setUpClass(cls):
        cls.helpers, cls.tree = _load_pure_helpers()
        cls.domain = staticmethod(cls.helpers['koloni_acl_domain'])

    def test_role_tanpa_kode_menghasilkan_false(self):
        expected = [('id', '=', False)]
        self.assertEqual(self.domain((), ('kurir',)), expected)
        self.assertEqual(self.domain(None, ('kurir',)), expected)
        self.assertEqual(self.domain([], ('kurir', 'satpam')), expected)
        # Bahkan record dengan role sama persis tetap tidak lolos.
        record = _FakeStockRecord('KB', 'KB', ('kurir',))
        self.assertFalse(_domain_matches(self.domain((), ('kurir',)), record))

    def test_role_koloni_a_tidak_membuka_koloni_b(self):
        user = _FakeUser(employee=_FakeEmployee(
            code='KA', membership=_FakeMembership(role='kurir')))
        codes = self.helpers['allowed_koloni_codes'](user)
        roles = self.helpers['allowed_roles'](user)
        self.assertEqual((codes, roles), (('KA',), ('kurir',)))
        domain = self.domain(codes, roles)

        self.assertTrue(_domain_matches(domain, _FakeStockRecord('KA', 'KA', ('kurir',))))
        self.assertTrue(_domain_matches(domain, _FakeStockRecord('', 'KA', ('kurir',))))
        # Koloni B memakai role 'kurir' yang sama, tetapi di luar scope KA.
        self.assertFalse(_domain_matches(domain, _FakeStockRecord('KB', 'KB', ('kurir',))))
        self.assertFalse(_domain_matches(domain, _FakeStockRecord('', 'KB', ('kurir',))))
        self.assertNotIn('employee_ids', str(domain))

    def test_domain_deterministik_terlepas_dari_roles_dan_urutan_kode(self):
        expected = self.domain(('KA', 'KB'))
        self.assertEqual(expected, self.domain(('KB', 'KA')))
        self.assertEqual(expected, self.domain(('KA', 'KA', 'KB')))
        self.assertEqual(expected, self.domain(['KA', 'KB']))
        self.assertEqual(expected, self.domain(('KB', 'KA'), ('kurir',)))
        self.assertEqual(expected, self.domain(('KA', 'KB'), ('kurir', 'satpam')))
        self.assertEqual(expected, self.domain(('KA', 'KB'), ('satpam', 'kurir')))
        self.assertEqual(expected, self.domain(('KA', 'KB')))  # pemanggilan ulang
        self.assertEqual(expected, [
            '|',
            ('x_namlah_koloni_code', 'in', ['KA', 'KB']),
            ('x_namlah_department_id.x_namlah_koloni_code', 'in', ['KA', 'KB']),
        ])

    def test_fungsi_domain_tanpa_cabang_role_global_atau_company_ids(self):
        function = next(
            node for node in self.tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == 'koloni_acl_domain'
        )
        body = function.body[1:] if ast.get_docstring(function) else function.body
        dumped = ast.dump(ast.Module(body=body, type_ignores=[]))
        self.assertNotIn('_ROLE_PATH', dumped)
        self.assertNotIn('employee_ids', dumped)
        self.assertNotIn('company_ids', dumped)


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


class TestBackfillDanLedger(unittest.TestCase):
    def test_migrasi_backfill_stock_ada_dan_idempoten(self):
        path = (_MODULE_DIR / 'migrations' / '20.0.5.0.0' / 'post-migration.py')
        self.assertTrue(path.exists(), 'migrasi backfill stock wajib ada')
        source = path.read_text(encoding='utf-8')
        self.assertIn('if not version:', source)
        self.assertIn('_namlah_backfill_stock_koloni()', source)

    def test_provisioning_lokasi_menulis_company_id_satu_ledger(self):
        source = (_MODULE_DIR / 'models' / 'res_partner.py').read_text(encoding='utf-8')
        self.assertIn("'company_id': ledger.id", source)
        self.assertIn('self.env.company', source)
        self.assertIn('**ledger_vals', source)

    def test_dashboard_koloni_memakai_acl_bukan_company_ids(self):
        source = (_MODULE_DIR / 'models' / 'koloni_dashboard.py').read_text(
            encoding='utf-8')
        self.assertIn('allowed_koloni_codes(user)', source)
        self.assertNotIn('user.company_ids', source)


class _FakeDashboardEnv:
    def __init__(self, user):
        self.user = user


class _FakeDashboardModel:
    def __init__(self, user):
        self.env = _FakeDashboardEnv(user)


class _ApiStub:
    """Decorator ``@api.model`` tanpa mengimpor Odoo."""

    def model(self, function):
        return function


class TestDashboardScopeFailClosed(unittest.TestCase):
    """Eksekusi `_koloni_codes` murni lewat AST — tanpa Odoo/DB."""

    @classmethod
    def setUpClass(cls):
        cls.helpers, _ = _load_pure_helpers()
        source = (_MODULE_DIR / 'models' / 'koloni_dashboard.py').read_text(
            encoding='utf-8')
        tree = ast.parse(source)
        model = next(node for node in tree.body
                     if isinstance(node, ast.ClassDef)
                     and node.name == 'XNamlahKoloniDashboard')
        cls.method_node = next(node for node in model.body
                               if isinstance(node, ast.FunctionDef)
                               and node.name == '_koloni_codes')
        module = ast.Module(body=[cls.method_node], type_ignores=[])
        ast.fix_missing_locations(module)
        namespace = dict(cls.helpers)
        namespace.update({
            '_NONE_CODE': '__none__',
            '_KOLONI_PARTNER_DOMAIN': [],
            'api': _ApiStub(),
        })
        exec(compile(module, str(_MODULE_DIR / 'models' / 'koloni_dashboard.py'),
                     'exec'), namespace)  # noqa: S102 - source internal modul
        cls.koloni_codes = staticmethod(namespace['_koloni_codes'])

    def test_tanpa_membership_aktif_tidak_jatuh_ke_mirror_partner(self):
        user = _FakeUser(
            employee=_FakeEmployee(code='KB', department_code='KA'),
            partner_code='KC',
        )
        self.assertEqual(self.koloni_codes(_FakeDashboardModel(user)), ['__none__'])

    def test_membership_aktif_masih_memberi_scope_kanonik(self):
        user = _FakeUser(
            employee=_FakeEmployee(
                code='KA', membership=_FakeMembership()),
            partner_code='KB',
        )
        self.assertEqual(self.koloni_codes(_FakeDashboardModel(user)), ['KA', 'KB'])

    def test_metode_tidak_membaca_mirror_partner(self):
        dumped = ast.dump(self.method_node)
        self.assertNotIn('partner_id', dumped)


if __name__ == '__main__':
    unittest.main()
