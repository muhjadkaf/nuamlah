#!/usr/bin/env python3
"""Ujian statis ADR-002 D3 untuk pencabutan role via `/api/roles/*/revoke`.

Tidak memakai Odoo/DB: sumber controller dibaca dari disk lalu diperiksa
dengan ``ast``. Jalankan::

    python3 -m unittest \
        namlah-odoo-addons/namlah_api/tests/test_role_revoke_gate_static.py
"""
from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
CONTROLLER_PATH = TESTS_DIR.parent / 'controllers' / 'roles.py'

DIRECT_BLOCK_RE = re.compile(
    r"""x_status\s*:\s*['"]blocked['"]|['"]x_status['"]\s*,\s*['"]blocked['"]"""
)


def _method_source(name: str) -> str:
    source = CONTROLLER_PATH.read_text(encoding='utf-8')
    tree = ast.parse(source)
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != 'NamlahRoles':
            continue
        for child in node.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == name:
                segment = ast.get_source_segment(source, child)
                if segment is None:  # pragma: no cover
                    raise AssertionError('tidak bisa membaca sumber %s' % name)
                return segment
    raise AssertionError('method %s tidak ditemukan di roles.py' % name)


def _function_source(name: str) -> str:
    source = CONTROLLER_PATH.read_text(encoding='utf-8')
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            segment = ast.get_source_segment(source, node)
            if segment is None:  # pragma: no cover
                raise AssertionError('tidak bisa membaca sumber %s' % name)
            return segment
    raise AssertionError('fungsi %s tidak ditemukan di roles.py' % name)


class TestRoleRevokeGateStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = _method_source('roles_revoke')

    def test_revoke_memakai_decision_gate(self):
        self.assertIn('decide_membership(', self.source)
        self.assertIn("note=f'Role dicabut oleh", self.source)
        self.assertIsNone(
            DIRECT_BLOCK_RE.search(self.source),
            'roles_revoke tidak boleh menulis x_status=blocked langsung',
        )

    def test_revoke_tetap_memutar_role_mirror(self):
        self.assertIn("partner.sudo().write({'x_namlah_role_code': 'member'})", self.source)


class TestRoleApprovalGateStatic(unittest.TestCase):
    """Persetujuan role tidak boleh mengangkat mirror sebelum membership aktif."""

    @classmethod
    def setUpClass(cls):
        cls.apply_source = _function_source('_apply_membership')
        cls.approve_source = _method_source('roles_approve')

    def test_mirror_member_sebelum_decision_dan_role_setelah_aktif(self):
        source = self.apply_source
        self.assertIn("role_code='member',", source)
        self.assertIn('membership_id=False', source)
        self.assertIn('decide_membership(env, membership, True', source)
        self.assertIn("getattr(membership, 'x_status', False) == 'active'", source)
        self.assertIn("getattr(membership, 'x_active', True) is not False", source)
        self.assertIn("partner.sudo().write({'x_namlah_role_code': role_code})",
                      source)
        self.assertIn("employee.write({'x_namlah_role_code': role_code})", source)
        self.assertIn('promote_user_to_role(env, user, role_code, '
                      'membership=membership)', source)
        self.assertNotIn('group_ids', source)

        mirror_idx = source.index("role_code='member'")
        decide_idx = source.index('decide_membership(env, membership, True')
        active_idx = source.index(
            "getattr(membership, 'x_active', True) is not False")
        partner_write_idx = source.index(
            "partner.sudo().write({'x_namlah_role_code': role_code})")
        promote_idx = source.index('promote_user_to_role(env, user, role_code, '
                                   'membership=membership)')
        self.assertLess(mirror_idx, decide_idx)
        self.assertLess(decide_idx, active_idx)
        self.assertLess(active_idx, partner_write_idx)
        self.assertLess(partner_write_idx, promote_idx)

    def test_approve_delegasi_ke_gate_membership(self):
        self.assertIn('_apply_membership(', self.approve_source)
        self.assertNotIn("'x_namlah_role_code':", self.approve_source)
        self.assertNotIn('group_ids', self.approve_source)


if __name__ == '__main__':
    unittest.main()
