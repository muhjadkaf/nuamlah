#!/usr/bin/env python3
"""Ujian statis ADR-002 D3 untuk gate membership di API koloni/UMKM.

Tidak memakai Odoo/DB live: controller dan katalog template dibaca dari disk,
lalu diperiksa dengan ``ast``/XML. Jalankan::

    python3 -m unittest discover \\
        -s namlah-odoo-addons/namlah_api/tests \\
        -p test_api_membership_gate_static.py
"""
from __future__ import annotations

import ast
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parents[2]
CONTROLLERS_DIR = TESTS_DIR.parent / 'controllers'
COLONIES_PATH = CONTROLLERS_DIR / 'colonies.py'
MISC_PATH = CONTROLLERS_DIR / 'misc.py'
HELPERS_PATH = CONTROLLERS_DIR / 'helpers.py'
TEMPLATE_PATH = (REPO_ROOT / 'namlah-odoo-addons' / 'namlah_project' / 'data'
                 / 'work_templates.xml')


def _tree(path: Path):
    return ast.parse(path.read_text(encoding='utf-8'))


def _module_function(tree, name: str):
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError('fungsi %s tidak ditemukan' % name)


def _controller_method(tree, class_name: str, method_name: str):
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != class_name:
            continue
        for child in node.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                    and child.name == method_name:
                return child
    raise AssertionError('method %s.%s tidak ditemukan' % (class_name, method_name))


def _source(path: Path, node) -> str:
    text = path.read_text(encoding='utf-8')
    segment = ast.get_source_segment(text, node)
    if segment is None:  # pragma: no cover - Python modern selalu mengembalikan
        raise AssertionError('tidak bisa membaca sumber %s' % node.name)
    return segment


def _direct_status_writes(node):
    """Dict literal dengan x_status aktif/rejected pada panggilan write/create."""
    found = []
    for call in ast.walk(node):
        if not isinstance(call, ast.Call):
            continue
        name = None
        if isinstance(call.func, ast.Attribute):
            name = call.func.attr
        elif isinstance(call.func, ast.Name):
            name = call.func.id
        if name not in ('write', 'create'):
            continue
        values = list(call.args) + [kw.value for kw in call.keywords]
        for value in values:
            for inner in ast.walk(value):
                if not isinstance(inner, ast.Dict):
                    continue
                for key, val in zip(inner.keys, inner.values):
                    if (isinstance(key, ast.Constant) and key.value == 'x_status'
                            and isinstance(val, ast.Constant)
                            and val.value in ('active', 'rejected')):
                        found.append((name, val.value))
    return found


def _called_names(node):
    return {
        call.func.id for call in ast.walk(node)
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    }


def _template_node(code: str):
    root = ET.parse(TEMPLATE_PATH).getroot()
    for record in root.iter('record'):
        field = record.find("field[@name='x_code']")
        if field is not None and (field.text or '').strip() == code:
            return record
    raise AssertionError('template %s tidak ditemukan' % code)


def _template_value(record, name: str) -> str:
    field = record.find("field[@name='%s']" % name)
    if field is None:
        raise AssertionError('template kehilangan field %s' % name)
    return (field.get('eval') or (field.text or '')).strip()


class TestApplyJoinGateStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = _module_function(_tree(COLONIES_PATH), '_apply_join')
        cls.source = _source(COLONIES_PATH, cls.node)

    def test_tidak_ada_direct_status_write(self):
        self.assertEqual(_direct_status_writes(self.node), [])
        self.assertNotIn("'x_status': 'active'", self.source)
        self.assertNotIn("'x_status': 'rejected'", self.source)
        self.assertNotIn("env['x_namlah.membership'].create(", self.source)

    def test_memakai_helper_dan_template_semut(self):
        names = _called_names(self.node)
        for helper in ('request_membership', 'decide_membership',
                       'ensure_namlah_employee'):
            self.assertIn(helper, names, '_apply_join kehilangan %s' % helper)
        self.assertIn('TEMPLATE_SEMUT', self.source)
        helpers_source = HELPERS_PATH.read_text(encoding='utf-8')
        self.assertIn("TEMPLATE_SEMUT = 'AKT-SEMUT-BARU-01'", helpers_source)
        template = _template_node('AKT-SEMUT-BARU-01')
        self.assertEqual(_template_value(template, 'x_membership_required'), 'True')
        self.assertEqual(_template_value(template, 'x_creates_department'), 'False')
        self.assertEqual(_template_value(template, 'x_approval_mode'), 'ratu_or_admin')

    def test_tidak_grant_group_sebelum_approval(self):
        self.assertNotIn('group_ids', self.source)
        self.assertNotIn('namlah_security.group_namlah_member', self.source)
        self.assertNotIn('action_activate', self.source)
        # Fallback DB lama tetap memakai aksi model, bukan write status.
        self.assertIn("'action_approve' if approved else 'action_reject'", self.source)
        # Mirror partner/user hanya setelah membership benar-benar aktif.
        self.assertIn('if approved and active:', self.source)


class TestUmkmStoreGateStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = _controller_method(
            _tree(MISC_PATH), 'NamlahMisc', 'umkm_store_create')
        cls.source = _source(MISC_PATH, cls.node)

    def test_tidak_auto_aktifkan_membership(self):
        self.assertEqual(_direct_status_writes(self.node), [])
        self.assertNotIn("'x_status': 'active'", self.source)
        self.assertNotIn("'x_status': 'rejected'", self.source)
        self.assertNotIn("env['x_namlah.membership'].create(", self.source)

    def test_memakai_helper_dan_template_semut(self):
        names = _called_names(self.node)
        for helper in ('request_membership', 'decide_membership',
                       'ensure_namlah_employee'):
            self.assertIn(helper, names, 'umkm_store_create kehilangan %s' % helper)
        self.assertIn('TEMPLATE_SEMUT', self.source)
        self.assertIn("'x_course_code': ROLE_COURSE_MAP.get('umkm')", self.source)

    def test_pending_sampai_gate_terpenuhi(self):
        self.assertIn('membership._gates_status()', self.source)
        self.assertIn("gates.get('ready')", self.source)
        self.assertIn("approval in ('none', 'free')", self.source)
        self.assertIn("'status': 'active' if active else 'pending'", self.source)
        self.assertIn("'membershipId':", self.source)
        # Role UMKM hanya ditulis setelah keputusan aktif.
        self.assertIn("if active:", self.source)


class TestColonyDecisionGateStatic(unittest.TestCase):
    """D3: block/cabut anggota koloni harus lewat aksi model membership."""

    @classmethod
    def setUpClass(cls):
        tree = _tree(COLONIES_PATH)
        cls.block_node = _module_function(tree, '_block_colony_role')
        cls.remove_node = _controller_method(
            tree, 'NamlahColonies', 'koloni_member_remove')
        cls.block_source = _source(COLONIES_PATH, cls.block_node)
        cls.remove_source = _source(COLONIES_PATH, cls.remove_node)

    def test_block_role_memakai_action_block(self):
        self.assertIn("block = getattr(membership, 'action_block', None)",
                      self.block_source)
        self.assertNotIn("'x_status': 'blocked'", self.block_source)
        self.assertNotIn("'x_status': 'inactive'", self.block_source)

    def test_remove_member_memakai_action_block_dan_fail_closed(self):
        self.assertIn("getattr(membership, 'action_block', None)", self.remove_source)
        self.assertIn('return json_error(\n                503,', self.remove_source)
        self.assertNotIn("x_status='inactive'", self.remove_source)
        self.assertNotIn("x_status='blocked'", self.remove_source)
        self.assertNotIn("'x_status':", self.remove_source)


class TestActiveMembershipRoleGateStatic(unittest.TestCase):
    """ADR-002 final: Semut-ID/role-ID hanya dari membership aktif."""

    @classmethod
    def setUpClass(cls):
        cls.colony_tree = _tree(COLONIES_PATH)
        cls.helper_tree = _tree(HELPERS_PATH)
        cls.make_user = _module_function(cls.colony_tree, '_make_internal_user')
        cls.promote = _module_function(cls.colony_tree, '_promote_user_to_internal')
        cls.apply_role = _module_function(cls.colony_tree, '_apply_colony_role')
        cls.invite = _controller_method(
            cls.colony_tree, 'NamlahColonies', 'koloni_invite_member')
        cls.invite_fn = _module_function(cls.colony_tree, 'invite_member')
        cls.members = _controller_method(
            cls.colony_tree, 'NamlahColonies', 'koloni_members')
        cls.helper_promote = _module_function(cls.helper_tree, 'promote_user_to_role')
        cls.make_user_source = _source(COLONIES_PATH, cls.make_user)
        cls.promote_source = _source(COLONIES_PATH, cls.promote)
        cls.apply_source = _source(COLONIES_PATH, cls.apply_role)
        cls.invite_source = _source(COLONIES_PATH, cls.invite)
        cls.invite_fn_source = _source(COLONIES_PATH, cls.invite_fn)
        cls.members_source = _source(COLONIES_PATH, cls.members)
        cls.helper_promote_source = _source(HELPERS_PATH, cls.helper_promote)

    def test_user_baru_hanya_group_user_bukan_role_namlah(self):
        self.assertIn("env.ref('base.group_user', raise_if_not_found=False)",
                      self.make_user_source)
        self.assertIn('groups.append(internal.id)', self.make_user_source)
        self.assertIn("'group_ids': [(6, 0, list(dict.fromkeys(groups)))]",
                      self.make_user_source)
        self.assertNotIn('group_namlah_', self.make_user_source)
        self.assertNotIn('_role_group(', self.make_user_source)
        self.assertNotIn('_promote_user_to_internal(', self.make_user_source)

    def test_promosi_user_delegasi_ke_gate_helpers(self):
        self.assertIn(
            'return promote_user_to_role(env, user, role_code, membership=membership)',
            self.promote_source)
        self.assertNotIn('group_ids', self.promote_source)

    def test_role_diberikan_hanya_setelah_membership_aktif(self):
        self.assertIn("role_code='member', membership_id=False", self.apply_source)
        self.assertIn('decide_membership(env, membership, True', self.apply_source)
        self.assertIn("getattr(membership, 'x_status', False) == 'active'",
                      self.apply_source)
        self.assertIn("getattr(membership, 'x_active', True) is not False",
                      self.apply_source)
        self.assertIn(
            '_promote_user_to_internal(env, user, role_code, membership=membership)',
            self.apply_source)
        self.assertNotIn("'group_ids'", self.apply_source)
        mirror_idx = self.apply_source.index("role_code='member'")
        decide_idx = self.apply_source.index('decide_membership(env, membership, True')
        write_idx = self.apply_source.index("'x_namlah_role_code': role_code")
        promote_idx = self.apply_source.index(
            '_promote_user_to_internal(env, user, role_code, membership=membership)')
        self.assertLess(mirror_idx, decide_idx)
        self.assertLess(decide_idx, write_idx)
        self.assertLess(write_idx, promote_idx)

    def test_undang_role_diminta_tetap_member_sebelum_keputusan(self):
        self.assertIn("'x_namlah_role_code': 'member'", self.invite_source)
        self.assertIn("_make_internal_user(env, name or partner.name, email, "
                      "partner.id, koloni_code, 'member')", self.invite_source)
        self.assertIn('_apply_colony_role(env, partner, koloni, koloni_code, role_code)',
                      self.invite_source)
        self.assertIn('_effective_role(membership, role_code)', self.invite_source)
        self.assertNotIn("'x_namlah_role_code': role_code", self.invite_source)

    def test_helper_invite_juga_memberkan_role_sebelum_keputusan(self):
        source = self.invite_fn_source
        self.assertIn("'x_namlah_role_code': 'member'", source)
        self.assertIn("env, name or partner.name, email, partner.id, koloni_code, 'member'",
                      source)
        self.assertIn('_apply_colony_role(env, partner, koloni, koloni_code, role_code)',
                      source)
        self.assertNotIn("'x_namlah_role_code': role_code", source)

    def test_daftar_anggota_tidak_memakai_mirror_sebagai_role(self):
        self.assertIn("('x_status', '=', 'active')", self.members_source)
        self.assertIn("('x_active', '=', True)", self.members_source)
        self.assertIn("role_by_partner.setdefault(pid, (m.x_role_code or '').strip().lower())",
                      self.members_source)
        self.assertIn('partners.filtered(lambda p: p.id in membership_by_partner)',
                      self.members_source)
        self.assertNotIn('x_namlah_role_code', self.members_source)
        self.assertNotIn('partner.x_namlah_role_code', self.members_source)

    def test_helper_grup_role_gate_aktif_fail_closed(self):
        self.assertIn('ROLE_GROUP_XML.get(role)', self.helper_promote_source)
        self.assertIn('if xml and not _membership_is_active(membership):',
                      self.helper_promote_source)
        self.assertIn('return False', self.helper_promote_source)
        self.assertIn("env.ref('base.group_user', raise_if_not_found=False)",
                      self.helper_promote_source)
        self.assertIn("user.sudo().write({'group_ids': cmds})",
                      self.helper_promote_source)
        self.assertNotIn('action_activate', self.helper_promote_source)


if __name__ == '__main__':
    unittest.main()
