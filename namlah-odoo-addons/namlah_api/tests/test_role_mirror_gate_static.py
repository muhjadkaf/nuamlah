#!/usr/bin/env python3
"""Uji statis ADR-002 D2/D3/D5: gate mirror role/koloni & identitas buyer.

Berkas ini sengaja murni AST/source — tidak mengimpor Odoo, tidak menyentuh
DB/live, dan tidak bergantung pada helper milik agen lain. Jalankan::

    python3 -m unittest discover \\
        -s namlah-odoo-addons/namlah_api/tests \\
        -p test_role_mirror_gate_static.py
"""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
ADDONS = TESTS_DIR.parents[1]
CONTROLLERS = ADDONS / 'namlah_api' / 'controllers'
PARTNER_PATH = CONTROLLERS / 'partner.py'
MISC_PATH = CONTROLLERS / 'misc.py'
SEMUT_PATH = CONTROLLERS / 'semut.py'
CS_AI_PATH = ADDONS / 'namlah_telegram' / 'services' / 'cs_ai.py'

PRIVILEGED_ROLES = frozenset({
    'ratu', 'admin', 'umkm', 'angkutan', 'kasir', 'surveyor', 'kurir',
})
ROLE_FIELDS = frozenset({'x_namlah_role_code'})
MIRROR_FIELDS = frozenset({
    'x_namlah_role_code', 'x_namlah_koloni_code', 'x_namlah_partner_kind',
})
ENSURE_CALLS = frozenset({'ensure_namlah_employee', '_ensure_employee_local'})


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding='utf-8'))


def _method(path: Path, class_name: str, name: str):
    for node in _tree(path).body:
        if not isinstance(node, ast.ClassDef) or node.name != class_name:
            continue
        for child in node.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                    and child.name == name:
                return child
    raise AssertionError('method %s.%s tidak ditemukan di %s'
                         % (class_name, name, path.name))


def _function(path: Path, name: str):
    for node in _tree(path).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and node.name == name:
            return node
    raise AssertionError('fungsi %s tidak ditemukan di %s' % (name, path.name))


def _source(path: Path, node) -> str:
    segment = ast.get_source_segment(path.read_text(encoding='utf-8'), node)
    if segment is None:  # pragma: no cover - Python modern selalu mengembalikan
        raise AssertionError('tidak bisa membaca sumber %s' % getattr(node, 'name', node))
    return segment


def _assigned_dicts(node) -> dict[str, ast.Dict]:
    out: dict[str, ast.Dict] = {}
    for child in ast.walk(node):
        if not isinstance(child, ast.Assign) or not isinstance(child.value, ast.Dict):
            continue
        for target in child.targets:
            if isinstance(target, ast.Name):
                out[target.id] = child.value
    return out


def _dict_values(node, key: str) -> list[ast.expr]:
    """Nilai literal dict untuk `key` di seluruh subtree (termasuk dict lokal)."""
    found: list[ast.expr] = []
    for child in ast.walk(node):
        if not isinstance(child, ast.Dict):
            continue
        for dict_key, value in zip(child.keys, child.values):
            if isinstance(dict_key, ast.Constant) and dict_key.value == key:
                found.append(value)
    return found


def _dict_keys(dict_node: ast.Dict) -> set[str]:
    return {
        key.value for key in dict_node.keys
        if isinstance(key, ast.Constant) and isinstance(key.value, str)
    }


def _is_false(node) -> bool:
    return isinstance(node, ast.Constant) and node.value is False


def _is_literal_role(node, role: str) -> bool:
    return isinstance(node, ast.Constant) and node.value == role


def _uses_actor_semut_id(node) -> bool:
    """Benar bila subtree membaca actor['semutId'] (identitas aktor)."""
    for child in ast.walk(node):
        if not (isinstance(child, ast.Subscript)
                and isinstance(child.value, ast.Name)
                and child.value.id == 'actor'):
            continue
        index = child.slice
        if isinstance(index, ast.Constant) and index.value == 'semutId':
            return True
    return False


def _ensure_calls(node) -> list[ast.Call]:
    out: list[ast.Call] = []
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        name = child.func.id if isinstance(child.func, ast.Name) else \
            child.func.attr if isinstance(child.func, ast.Attribute) else None
        if name in ENSURE_CALLS:
            out.append(child)
    return out


def _keyword(call: ast.Call, name: str):
    for kw in call.keywords:
        if kw.arg == name:
            return kw.value
    return None


def _call_name(call: ast.Call) -> str:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return ''


class TestPartnerLocationMirrorStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = _method(PARTNER_PATH, 'NamlahPartners', 'locations_update')
        cls.source = _source(PARTNER_PATH, cls.node)

    def test_body_tidak_menulis_mirror_role_atau_koloni(self):
        for field in MIRROR_FIELDS:
            self.assertNotIn("'%s'" % field, self.source,
                             'locations_update menulis mirror %s' % field)
        self.assertNotIn("body.get('roleCode')", self.source)
        self.assertNotIn("body.get('koloniCode')", self.source)

    def test_vals_hanya_data_lokasi_non_role(self):
        vals = _assigned_dicts(self.node).get('vals')
        self.assertIsNotNone(vals, 'locations_update kehilangan vals dict')
        keys = _dict_keys(vals)
        for field in ('x_namlah_latitude', 'x_namlah_longitude',
                      'x_namlah_lokasi_gps', 'x_namlah_location_source',
                      'x_namlah_location_updated_at'):
            self.assertIn(field, keys)
        self.assertFalse(keys & MIRROR_FIELDS,
                         'vals memuat field mirror role/koloni: %s' % (keys & MIRROR_FIELDS))

    def test_respons_membaca_mirror_kanonik_bukan_body(self):
        self.assertIn('partner.x_namlah_role_code', self.source)
        self.assertIn('partner.x_namlah_koloni_code', self.source)


class TestTransportServiceStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = _method(MISC_PATH, 'NamlahMisc', 'transport_service')
        cls.source = _source(MISC_PATH, cls.node)

    def test_tidak_menulis_role_mirror_angkutan(self):
        for field in ROLE_FIELDS | {'x_namlah_koloni_code'}:
            self.assertNotIn("'%s'" % field, self.source,
                             'transport_service menulis %s' % field)
        role_values = _dict_values(self.node, 'x_namlah_role_code')
        self.assertEqual(role_values, [])

    def test_hanya_rute_dan_lokasi_yang_ditulis(self):
        vals = _assigned_dicts(self.node).get('vals')
        self.assertIsNotNone(vals, 'transport_service kehilangan vals dict')
        keys = _dict_keys(vals)
        for field in ('x_namlah_transport_route', 'x_namlah_transport_active',
                      'x_namlah_location_source'):
            self.assertIn(field, keys)
        self.assertFalse(keys & MIRROR_FIELDS)

    def test_pengajuan_role_diarahkan_ke_gate_membership(self):
        self.assertIn('request_semut', self.source)
        self.assertIn('membership aktif', self.source)


class TestBuyerIdentityStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.create = _method(MISC_PATH, 'NamlahMisc', 'buyers_create')
        cls.list_node = _method(MISC_PATH, 'NamlahMisc', 'buyers_list')
        cls.update = _method(MISC_PATH, 'NamlahMisc', 'buyers_update')
        cls.delete = _method(MISC_PATH, 'NamlahMisc', 'buyers_delete')
        cls.create_source = _source(MISC_PATH, cls.create)

    def test_create_tidak_memakai_semut_id_aktor_atau_role_kasir(self):
        self.assertFalse(_uses_actor_semut_id(self.create),
                         'buyers_create memakai Semut-ID aktor')
        self.assertFalse(any(
            isinstance(child, ast.Constant) and child.value == 'kasir'
            for child in ast.walk(self.create)),
            'buyers_create masih menyebut role kasir sebagai nilai')
        for value in _dict_values(self.create, 'x_namlah_semut_id'):
            self.assertTrue(_is_false(value),
                            'buyers_create menyalin identitas Semut ke buyer')
        for value in _dict_values(self.create, 'x_namlah_role_code'):
            self.assertTrue(_is_false(value) or _is_literal_role(value, 'buyer'),
                            'buyer tidak boleh membawa role istimewa')

    def test_create_memakai_partner_kind_buyer(self):
        values = _dict_values(self.create, 'x_namlah_partner_kind')
        self.assertTrue(values)
        self.assertTrue(any(_is_literal_role(value, 'buyer') for value in values))

    def test_query_buyer_tidak_menyaring_semut_id_aktor(self):
        for node in (self.list_node, self.update, self.delete):
            source = _source(MISC_PATH, node)
            self.assertFalse(_uses_actor_semut_id(node),
                             '%s memakai Semut-ID aktor' % node.name)
            self.assertNotIn("'x_namlah_semut_id'", source)
            self.assertIn("('x_namlah_koloni_code', '=', actor['koloniCode'])",
                          source,
                          '%s kehilangan scope koloni dari sesi' % node.name)


class TestPendingEmployeeRoleStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = _method(SEMUT_PATH, 'NamlahSemut', 'register')
        cls.koloni = _method(SEMUT_PATH, 'NamlahSemut', 'koloni_create')
        cls.umkm = _method(MISC_PATH, 'NamlahMisc', 'umkm_store_create')
        cls.cs_register = _function(CS_AI_PATH, '_tool_register_member')
        cls.cs_employee = _function(CS_AI_PATH, '_ensure_employee_local')

    def test_register_existing_partner_tidak_meneruskan_role_lama(self):
        for node in (self.register, self.cs_register):
            values = _dict_values(node, 'x_namlah_role_code')
            self.assertTrue(values, 'register kehilangan mirror role')
            for value in values:
                self.assertTrue(_is_literal_role(value, 'member'),
                                'role lama dipertahankan sebelum gate aktif')
        # Tidak ada ekspresi `partner.x_namlah_role_code or ...` sebagai nilai.
        for node in (self.register, self.koloni, self.cs_register):
            for value in _dict_values(node, 'x_namlah_role_code'):
                self.assertNotIsInstance(value, ast.Attribute,
                                         'mirror role diambil dari partner lama')

    def test_employee_pending_tanpa_role_aktif(self):
        expectations = {
            'register': (self.register, 1),
            'koloni_create': (self.koloni, 1),
            '_tool_register_member': (self.cs_register, 1),
        }
        for label, (node, count) in expectations.items():
            calls = _ensure_calls(node)
            self.assertEqual(len(calls), count,
                             '%s memiliki %d panggilan employee' % (label, len(calls)))
            for call in calls:
                role = _keyword(call, 'role_code')
                if role is not None:
                    self.assertTrue(_is_false(role) or isinstance(role, ast.Constant)
                                    and role.value in (None, ''),
                                    '%s mengirim role aktif ke employee pending'
                                    % _call_name(call))

    def test_tidak_ada_role_member_literal_pada_panggilan_pending(self):
        for label, node in (('register', self.register),
                            ('koloni_create', self.koloni),
                            ('umkm_store_create', self.umkm),
                            ('_tool_register_member', self.cs_register)):
            for call in _ensure_calls(node):
                role = _keyword(call, 'role_code')
                if role is None:
                    continue
                # Satu-satunya role literal yang sah adalah setelah keputusan
                # aktif: umkm_store_create memiliki membership_id + if active.
                if isinstance(role, ast.Constant) and isinstance(role.value, str) \
                        and role.value:
                    source = _source(MISC_PATH if node is self.umkm else
                                     SEMUT_PATH if node in (self.register, self.koloni)
                                     else CS_AI_PATH, node)
                    self.assertIn('if active:', source,
                                  '%s: role %r tanpa gate aktif'
                                  % (label, role.value))
                    self.assertIsNotNone(_keyword(call, 'membership_id'),
                                         '%s: role aktif tanpa membership_id'
                                         % label)
                else:
                    self.assertTrue(_is_false(role) or isinstance(role, ast.Constant)
                                    and role.value in (None, ''),
                                    '%s: role pending bukan netral' % label)

    def test_helper_cs_ai_tidak_mengarang_role_member(self):
        defaults = self.cs_employee.args.defaults
        positional = self.cs_employee.args.args
        role_index = next(i for i, arg in enumerate(positional)
                          if arg.arg == 'role_code')
        offset = len(positional) - len(defaults)
        self.assertTrue(_is_false(defaults[role_index - offset]),
                        'default role_code helper CS harus False, bukan member')
        for value in _dict_values(self.cs_employee, 'x_namlah_role_code'):
            self.assertFalse(_is_literal_role(value, 'member'),
                             'helper CS menulis role member sebelum gate')
        self.assertNotIn("'x_membership_id'", _source(CS_AI_PATH, self.cs_employee))


class TestLocationsGetRoleSourceStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = _method(PARTNER_PATH, 'NamlahPartners', 'locations')
        cls.source = _source(PARTNER_PATH, cls.node)
        cls.helper = _function(PARTNER_PATH, '_active_membership_roles')
        cls.helper_source = _source(PARTNER_PATH, cls.helper)

    def test_get_tidak_memantulkan_mirror_partner(self):
        self.assertNotIn('row.x_namlah_role_code', self.source,
                         'GET locations masih memakai mirror partner')
        self.assertIn('_active_membership_roles(', self.source)
        self.assertIn('active_roles.get(row.id)', self.source)
        self.assertIn("else 'pending'", self.source)
        self.assertNotIn('.write(', self.source)

    def test_helper_memilih_membership_aktif_belum_expired(self):
        self.assertIn("('x_status', '=', 'active')", self.helper_source)
        self.assertIn("('x_active', '=', True)", self.helper_source)
        self.assertIn('x_valid_until', self.helper_source)
        self.assertIn("'expired'", self.helper_source)
        self.assertIn('x_role_code', self.helper_source)
        self.assertNotIn('x_namlah_role_code', self.helper_source)


if __name__ == '__main__':
    unittest.main()
