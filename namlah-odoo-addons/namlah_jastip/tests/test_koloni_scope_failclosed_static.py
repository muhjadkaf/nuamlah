"""Uji statis ADR-002 D2/D3/§7.5 untuk scope koloni jastip — tanpa Odoo/DB.

Fungsi helper di ``models/jastip_config.py`` diekstrak lewat AST lalu dijalankan
dengan env/actor palsu. Fokusnya: mirror ``actor.koloniCode`` dan
``res.partner.x_namlah_koloni_code`` tidak boleh menjadi scope saat tidak ada
membership aktif / employee+department kanonik.
"""

import ast
import logging
import pathlib
import unittest

_SOURCE = pathlib.Path(__file__).resolve().parents[1] / 'models' / 'jastip_config.py'
_NAMES = {
    '_as_int', '_clean_koloni_code', '_department_of', '_add_koloni_code',
    '_active_memberships', '_actor_employees', '_actor_koloni_codes',
}


def _load_helpers():
    source = _SOURCE.read_text(encoding='utf-8')
    tree = ast.parse(source)
    nodes = [node for node in tree.body
             if isinstance(node, ast.FunctionDef) and node.name in _NAMES]
    module = ast.Module(body=nodes, type_ignores=[])
    ast.fix_missing_locations(module)
    namespace = {'_logger': logging.getLogger('namlah.jastip.static')}
    exec(compile(module, str(_SOURCE), 'exec'), namespace)  # noqa: S102 - source internal
    return namespace, tree, source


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
        self.x_namlah_koloni_code = code
        self.x_koloni_partner_id = None
        self.x_department_id = None
        self.x_employee_id = None


class _MemberModel(_EmptyModel):
    _fields = {
        'x_status': None, 'x_active': None,
        'x_partner_id': None, 'x_user_id': None,
    }

    def __init__(self, rows=()):
        self._rows = list(rows)

    def search(self, domain=None, limit=None):
        return _Rows(self._rows)

    def browse(self, ids):
        wanted = set(ids or ())
        return _Rows(row for row in self._rows if row.id in wanted)


class _FakePartner:
    x_namlah_koloni_code = 'KC'


class _PartnerModel(_EmptyModel):
    def browse(self, ids):
        return _Rows([_FakePartner()]) if ids else _Rows()


class _FakeEnv(dict):
    def __init__(self, members=()):
        super().__init__()
        self.members = _MemberModel(members)

    def __getitem__(self, model):
        if model == 'x_namlah.membership':
            return self.members
        if model == 'res.partner':
            return _PartnerModel()
        return _EmptyModel()


_ACTOR = {'uid': 9, 'partnerId': 7, 'koloniCode': 'KC', 'roleCode': 'member'}


class TestJastipKoloniScopeFailClosed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helpers, cls.tree, cls.source = _load_helpers()

    def test_tanpa_membership_aktif_mirror_actor_dan_partner_diabaikan(self):
        codes = self.helpers['_actor_koloni_codes'](_FakeEnv(), _ACTOR)
        self.assertEqual(codes, set())

    def test_membership_aktif_memberi_kode_kanonik(self):
        codes = self.helpers['_actor_koloni_codes'](
            _FakeEnv([_FakeMember('KA')]), _ACTOR)
        self.assertEqual(codes, {'KA'})

    def test_helper_tidak_membaca_mirror_actor_atau_partner(self):
        function = next(node for node in self.tree.body
                        if isinstance(node, ast.FunctionDef)
                        and node.name == '_actor_koloni_codes')
        body = function.body[1:] if ast.get_docstring(function) else function.body
        dumped = ast.dump(ast.Module(body=body, type_ignores=[]))
        self.assertNotIn('koloniCode', dumped)
        self.assertNotIn('res.partner', dumped)
        self.assertNotIn('x_namlah_koloni_code', dumped)

    def test_create_order_fail_closed_tanpa_scope_kanonik(self):
        model = next(node for node in self.tree.body
                     if isinstance(node, ast.ClassDef)
                     and node.name == 'XNamlahJastipConfig')
        create_order = next(node for node in model.body
                            if isinstance(node, ast.FunctionDef)
                            and node.name == 'create_order')
        source = ast.get_source_segment(self.source, create_order)
        self.assertIn('if not actor_codes:', source)
        self.assertNotIn('elif store_code and privileged:', source)


if __name__ == '__main__':
    unittest.main()
