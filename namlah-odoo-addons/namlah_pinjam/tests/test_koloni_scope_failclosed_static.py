"""Uji statis ADR-002 D2/D3/§7.5 untuk scope koloni pinjam — tanpa Odoo/DB.

Mengekstrak helper dari controller API dan model lewat AST, lalu menjalankannya
dengan env/actor/peminjam palsu. Membuktikan mirror partner/actor tidak
menjadi scope maupun kelayakan peminjam saat tidak ada membership aktif.
"""

import ast
import logging
import pathlib
import types
import unittest

_CONTROLLER = (pathlib.Path(__file__).resolve().parents[1] / 'controllers'
               / 'api_pinjam.py')
_MODEL = (pathlib.Path(__file__).resolve().parents[1] / 'models' / 'pinjam.py')
_API_NAMES = {
    '_as_int', '_clean_koloni_code', '_department_of', '_add_koloni_code',
    '_active_memberships', '_actor_employees', '_actor_koloni_codes',
    '_allowed_koloni',
}


def _module_nodes(path):
    source = path.read_text(encoding='utf-8')
    return ast.parse(source), source


def _exec_nodes(path, nodes, extra=None):
    module = ast.Module(body=nodes, type_ignores=[])
    ast.fix_missing_locations(module)
    namespace = {
        '_logger': logging.getLogger('namlah.pinjam.static'),
        'api': _ApiStub(),
    }
    namespace.update(extra or {})
    exec(compile(module, str(path), 'exec'), namespace)  # noqa: S102 - source internal
    return namespace


class _ApiStub:
    """Decorator ``@api.model`` tanpa mengimpor Odoo."""

    def model(self, function):
        return function


class _Rows(list):
    @property
    def ids(self):
        return [row.id for row in self]

    def exists(self):
        return self


class _EmptyModel:
    _fields = {}

    def sudo(self):
        return self

    def search(self, domain=None, limit=None):
        return _Rows()

    def browse(self, ids):
        return _Rows()

    def __iter__(self):
        return iter(())


class _FakeMember:
    def __init__(self, code='KA', member_id=1):
        self.id = member_id
        self.x_status = 'active'
        self.x_active = True
        self.x_renewal_state = 'valid'
        self.x_role_code = 'member'
        self.x_namlah_koloni_code = code
        self.x_koloni_code = code
        self.x_koloni_partner_id = None
        self.x_department_id = None
        self.x_employee_id = None


class _MemberModel(_EmptyModel):
    _fields = {
        'x_status': None, 'x_active': None, 'x_partner_id': None,
        'x_user_id': None, 'x_renewal_state': None, 'x_koloni_code': None,
        'x_role_code': None,
    }

    def __init__(self, rows=()):
        self._rows = list(rows)

    def search(self, domain=None, limit=None):
        return _Rows(self._rows)

    def browse(self, ids):
        wanted = set(ids or ())
        return _Rows(row for row in self._rows if row.id in wanted)


class _FakeEmployee:
    def __init__(self, code='KA'):
        self.x_namlah_koloni_code = code
        self.x_namlah_role_code = 'member'
        self.department_id = None
        self.x_department_id = None


class _EmployeeModel(_EmptyModel):
    def __init__(self, rows=()):
        self._rows = list(rows)

    def search(self, domain=None, limit=None):
        return _Rows(self._rows)


class _FakeLink:
    def __init__(self, from_code, to_code):
        self.x_from_koloni_code = from_code
        self.x_to_koloni_code = to_code


class _Links(list):
    def filter(self, predicate):
        return _Links(link for link in self if predicate(link))


class _LinkModel(_EmptyModel):
    def __init__(self, rows=()):
        self._rows = list(rows)

    def search(self, domain=None, limit=None):
        return _Links(self._rows)


class _FakePartner:
    def __init__(self, partner_id=7, code='KC'):
        self.id = partner_id
        self.x_namlah_koloni_code = code
        self.x_namlah_semut_id = 'SMT-TEST'


class _PartnerModel(_EmptyModel):
    def browse(self, ids):
        return _Rows([_FakePartner()]) if ids else _Rows()


class _FakeEnv(dict):
    def __init__(self, members=(), employees=(), links=()):
        super().__init__()
        self.members = _MemberModel(members)
        self.employees = _EmployeeModel(employees)
        self.links = _LinkModel(links)

    def __getitem__(self, model):
        if model == 'x_namlah.membership':
            return self.members
        if model == 'hr.employee':
            return self.employees
        if model == 'x_namlah.koloni.link':
            return self.links
        if model == 'res.partner':
            return _PartnerModel()
        return _EmptyModel()


_ACTOR = {
    'uid': 9, 'partnerId': 7, 'koloniCode': 'KC', 'roleCode': 'admin',
}


class TestApiPinjamKoloniScopeFailClosed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api_tree, cls.api_source = _module_nodes(_CONTROLLER)
        nodes = [node for node in cls.api_tree.body
                 if isinstance(node, ast.FunctionDef) and node.name in _API_NAMES]
        cls.api = _exec_nodes(_CONTROLLER, nodes)
        # Privileged admin tanpa membership aktif juga wajib fail closed.
        cls.api['_privileged_actor'] = lambda env, actor: True

    def test_actor_koloni_codes_menolak_mirror_tanpa_membership(self):
        self.assertEqual(self.api['_actor_koloni_codes'](_FakeEnv(), _ACTOR), set())

    def test_allowed_koloni_kosong_walaupun_admin_dan_ada_alias(self):
        env = _FakeEnv(links=[_FakeLink('KA', 'KB')])
        self.assertEqual(self.api['_allowed_koloni'](env, _ACTOR), set())

    def test_allowed_koloni_masih_menyertakan_alias_dengan_scope_kanonik(self):
        env = _FakeEnv(members=[_FakeMember('KA')],
                       links=[_FakeLink('KA', 'KB')])
        self.assertEqual(
            self.api['_allowed_koloni'](env, _ACTOR), {'KA', 'KB'})

    def test_helper_controller_tidak_membaca_mirror(self):
        for name in ('_actor_koloni_codes', '_allowed_koloni'):
            function = next(node for node in self.api_tree.body
                            if isinstance(node, ast.FunctionDef) and node.name == name)
            body = function.body[1:] if ast.get_docstring(function) else function.body
            dumped = ast.dump(ast.Module(body=body, type_ignores=[]))
            self.assertNotIn('koloniCode', dumped, name)
            self.assertNotIn('res.partner', dumped, name)
        allowed = next(node for node in self.api_tree.body
                       if isinstance(node, ast.FunctionDef)
                       and node.name == '_allowed_koloni')
        self.assertIn('if not codes:', ast.get_source_segment(self.api_source, allowed))


class _FakeSelf:
    def __init__(self, env):
        self.env = env

    def ensure_one(self):
        return self


class TestModelPinjamEligibilityFailClosed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree, cls.source = _module_nodes(_MODEL)
        model = next(node for node in cls.tree.body
                     if isinstance(node, ast.ClassDef) and node.name == 'XNamlahPinjam')
        names = {'_namlah_partner_koloni_code', '_namlah_eligibility_error'}
        nodes = [node for node in model.body
                 if isinstance(node, ast.FunctionDef) and node.name in names]
        cls.helpers = _exec_nodes(_MODEL, nodes, extra={'_': lambda text: text})
        cls.method_node = next(node for node in nodes
                               if node.name == '_namlah_partner_koloni_code')

    @classmethod
    def _record(cls, env):
        record = _FakeSelf(env)
        for name in ('_namlah_partner_koloni_code', '_namlah_eligibility_error'):
            setattr(record, name, types.MethodType(cls.helpers[name], record))
        return record

    def test_peminjam_mirror_saja_ditolak(self):
        env = _FakeEnv()
        borrower = _FakePartner()
        record = self._record(env)
        self.assertEqual(record._namlah_partner_koloni_code(borrower), '')
        error = record._namlah_eligibility_error(borrower, 'KA')
        self.assertTrue(error)
        self.assertIn('koloni', error)

    def test_membership_aktif_masih_memvalidasi_peminjam(self):
        env = _FakeEnv(members=[_FakeMember('KA')])
        borrower = _FakePartner()
        record = self._record(env)
        self.assertEqual(record._namlah_partner_koloni_code(borrower), 'KA')
        self.assertIsNone(record._namlah_eligibility_error(borrower, 'KA'))

    def test_helper_tidak_mengembalikan_mirror_partner(self):
        source = ast.get_source_segment(self.source, self.method_node)
        self.assertNotIn('return (partner.x_namlah_koloni_code', source)
        self.assertNotIn('fallback legacy', source)


if __name__ == '__main__':
    unittest.main()
