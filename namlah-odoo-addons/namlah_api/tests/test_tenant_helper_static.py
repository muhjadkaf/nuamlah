#!/usr/bin/env python3
"""Ujian statis tenant helper ADR-002 §11.1 — TANPA Odoo runtime / DB.

Memastikan ``tenant_env()`` tidak menjadikan ``res.company`` sebagai koloni:
company pembukuan tunggal (D1) hanya context, scope data berasal dari
koloniCode actor, ``hr.department``, dan membership aktif (D3/D6).
"""
from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
HELPERS_PATH = TESTS_DIR.parent / 'controllers' / 'helpers.py'

ANNOTATION_RE = re.compile(r'ADR-002\s*(?:§\s*)?7\.5')
COMPANY_DOMAIN_RE = re.compile(
    r"""[('"]company_ids?['")]\s*,\s*['"](?:=|in|!=|not\s+in|>|<=)['"]""")
SU_RE = re.compile(r'\bsu\s*=\s*True\b')


def _non_docstring_constants(node):
    """String literals di kode, tanpa docstring module/fungsi/kelas."""
    for child in ast.iter_child_nodes(node):
        if (isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef,
                              ast.ClassDef))
                and isinstance(child, ast.Expr)
                and isinstance(child.value, ast.Constant)
                and isinstance(child.value.value, str)):
            continue
        if isinstance(child, ast.Constant) and isinstance(child.value, str):
            yield child.value
        yield from _non_docstring_constants(child)


def _function_node(source: str, name: str):
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError('fungsi %s tidak ditemukan di helpers.py' % name)


def _source_of(source: str, name: str) -> str:
    segment = ast.get_source_segment(source, _function_node(source, name))
    if segment is None:  # pragma: no cover - Python modern selalu mengembalikan
        raise AssertionError('tidak bisa membaca sumber %s' % name)
    return segment


def _arg_names(node) -> list[str]:
    args = node.args
    return [arg.arg for arg in (
        *args.posonlyargs, *args.args, *args.kwonlyargs,
    )]


class TestTenantHelperStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = HELPERS_PATH.read_text(encoding='utf-8')
        cls.tree = ast.parse(cls.source)
        cls.tenant = _source_of(cls.source, 'tenant_env')
        cls.company = _source_of(cls.source, '_tenant_company')
        cls.scope = _source_of(cls.source, '_tenant_koloni_scope')

    def test_ledger_company_is_single_and_ignores_koloni_code(self):
        self.assertNotIn('res.partner', self.company)
        self.assertNotIn("env['res.company']", self.company)
        self.assertNotIn('x_namlah_koloni_code', self.company)
        self.assertIn('_LEDGER_COMPANY_REF', self.company)
        self.assertIn('base.main_company', self.source)

    def test_scope_uses_actor_department_and_active_membership(self):
        self.assertIn('koloniCode', self.scope)
        self.assertIn("env['hr.department']", self.scope)
        self.assertIn("env['x_namlah.membership']", self.scope)
        self.assertIn("'x_status', '=', 'active'", self.scope)
        self.assertIn('x_namlah_koloni_code', self.scope)

    def test_scope_does_not_use_company(self):
        # Docstring menyebut res.company sebagai kontras; yang dilarang adalah
        # pemakaian company di kode (domain/filter), bukan penyebutan di teks.
        code_strings = list(
            _non_docstring_constants(_function_node(self.source, '_tenant_koloni_scope')))
        self.assertFalse(any('company' in value.lower() for value in code_strings),
                         'scope koloni tidak boleh memakai field company')

    def test_tenant_env_delegates_scope_and_sets_context(self):
        self.assertIn('_tenant_koloni_scope(', self.tenant)
        self.assertIn('with_context(', self.tenant)
        self.assertIn("'namlah_koloni_code': scope['koloni_code']", self.tenant)
        self.assertIn("'namlah_allowed_koloni_codes'", self.tenant)
        self.assertIn("'namlah_active_membership_ids'", self.tenant)
        self.assertIn("'namlah_koloni_department_ids'", self.tenant)

    def test_tenant_env_never_filters_koloni_by_company(self):
        self.assertNotIn("env['res.company']", self.tenant)
        self.assertNotIn('x_namlah_koloni_code', self.tenant)
        self.assertIsNone(COMPANY_DOMAIN_RE.search(self.tenant))
        self.assertIsNone(SU_RE.search(self.tenant))
        if 'company_ids' in self.tenant:
            self.assertTrue(ANNOTATION_RE.search(self.tenant),
                            'company_ids di tenant_env wajib beranotasi ADR-002 §7.5')

    def test_legacy_company_mirror_has_annotation_and_sunset(self):
        self.assertIsNotNone(ANNOTATION_RE.search(self.source))
        self.assertIn('sunset', self.source.lower())
        self.assertIn('LEDGER_COMPANY_SUNSET', self.source)

    def test_public_helper_signatures_stay_compatible(self):
        expected = {
            'tenant_env': ['actor'],
            'ensure_namlah_employee': [
                'env', 'partner', 'semut_id', 'koloni_code',
                'role_code', 'department_id', 'membership_id',
            ],
            'request_membership': ['env', 'vals'],
            'decide_membership': ['env', 'membership', 'approved', 'note'],
        }
        for name, args in expected.items():
            self.assertEqual(_arg_names(_function_node(self.source, name)), args,
                             'signature publik %s berubah' % name)
        self.assertEqual(_arg_names(_function_node(self.source, '_tenant_company'))[:2],
                         ['env', 'koloni_code'])

    def test_employee_link_hanya_untuk_membership_aktif(self):
        source = _source_of(self.source, 'ensure_namlah_employee')
        self.assertIn('_membership_is_active(row)', source)
        helper = _source_of(self.source, '_membership_is_active')
        self.assertIn("status != 'active'", helper)
        self.assertIn("getattr(row, 'x_active', True) is not False", helper)
        self.assertIn("vals['x_membership_id'] = active_membership.id or membership_id", source)
        self.assertNotIn("vals['x_membership_id'] = membership_id\n", source)

    def test_decision_gate_tanpa_bypass_status_langsung(self):
        source = _source_of(self.source, 'decide_membership')
        self.assertIn("action_name = 'action_approve' if approved else 'action_reject'",
                      source)
        self.assertIn("if not action:", source)
        self.assertNotIn("'x_status': 'active'", source)
        self.assertNotIn("'x_status': 'rejected'", source)

    def test_template_codes_remain_canonical(self):
        values = {}
        for node in self.tree.body:
            if not isinstance(node, ast.Assign):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in (
                        'TEMPLATE_SEMUT', 'TEMPLATE_KOLONI'):
                    values[target.id] = ast.literal_eval(node.value)
        self.assertEqual(values, {
            'TEMPLATE_SEMUT': 'AKT-SEMUT-BARU-01',
            'TEMPLATE_KOLONI': 'AKT-KOLONI-BARU-01',
        })


class TestActorRoleGateStatic(unittest.TestCase):
    """ADR-002 final: role actor tidak pernah dipercaya dari mirror/caller."""

    @classmethod
    def setUpClass(cls):
        cls.source = HELPERS_PATH.read_text(encoding='utf-8')
        cls.get_actor = _source_of(cls.source, 'get_actor')
        cls.verified = _source_of(cls.source, '_verified_active_roles')
        cls.is_admin = _source_of(cls.source, 'is_admin')
        cls.is_ratu = _source_of(cls.source, 'is_ratu_or_admin')
        cls.has_role = _source_of(cls.source, 'has_active_role')
        cls.list_roles = _source_of(cls.source, 'list_active_memberships')
        cls.system_admin = _source_of(cls.source, '_actor_is_system_admin')
        cls.ensure_employee = _source_of(cls.source, 'ensure_namlah_employee')

    def test_get_actor_role_hanya_dari_membership_aktif(self):
        self.assertIn(
            'rows = _active_memberships(env, partner_id=partner.id, user_id=uid)',
            self.get_actor)
        self.assertIn("'roleCode': PENDING_ROLE_CODE", self.get_actor)
        self.assertIn("'roleCode': 'admin'", self.get_actor)
        self.assertIn("'systemAdmin': True", self.get_actor)
        self.assertIn("'membershipId': chosen.id", self.get_actor)
        self.assertIn("'semutId': (getattr(chosen, 'x_semut_id', False) or '').strip(),",
                      self.get_actor)
        self.assertIn("'semutId': '',", self.get_actor)
        self.assertIn('== mirror_role', self.get_actor)
        self.assertNotIn("'roleCode': mirror_role", self.get_actor)
        self.assertNotIn('role = mirror_role', self.get_actor)
        self.assertNotIn("or semut_id", self.get_actor)

    def test_predikat_role_tidak_membaca_actor_role_code(self):
        for source in (self.is_admin, self.is_ratu, self.has_role):
            self.assertIn('_verified_active_roles(actor)', source)
            self.assertNotIn("actor.get('roleCode')", source)
            self.assertNotIn("actor['roleCode']", source)
        for source in (self.verified, self.get_actor):
            self.assertIn('_active_memberships(', source)
        self.assertNotIn('x_namlah_role_code', self.verified)

    def test_system_admin_adalah_pengecualian_eksplisit(self):
        self.assertIn("actor.get('systemAdmin') is True", self.system_admin)
        self.assertIn("has_group('base.group_system')", self.system_admin)
        self.assertIn('_actor_is_system_admin(actor)', self.list_roles)
        self.assertIn("'roleCode': 'admin'", self.list_roles)
        self.assertIn("'membershipId': 0", self.list_roles)
        self.assertNotIn("actor.get('roleCode')", self.list_roles)
        self.assertNotIn("actor['roleCode']", self.list_roles)

    def test_pending_role_code_kanonik(self):
        self.assertIn("PENDING_ROLE_CODE = 'pending'", self.source)

    def test_employee_mirror_role_tidak_diangkat_sebelum_aktif(self):
        self.assertIn('mirror_role = active_membership and (role_code',
                      self.ensure_employee)
        self.assertIn("or old_role or 'member'", self.ensure_employee)
        self.assertIn("_membership_is_active(row)", self.ensure_employee)
        self.assertNotIn("'x_namlah_role_code': role_code", self.ensure_employee)


if __name__ == '__main__':
    unittest.main()
