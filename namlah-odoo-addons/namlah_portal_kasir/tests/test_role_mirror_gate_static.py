#!/usr/bin/env python3
"""Uji statis ADR-002 D2/D3/D5 untuk gate role portal kasir.

Tidak memakai Odoo/DB: sumber controller dibaca dari disk lalu diperiksa
dengan ``ast``. Jalankan::

    python3 -m unittest discover \\
        -s namlah-odoo-addons/namlah_portal_kasir/tests \\
        -p test_role_mirror_gate_static.py
"""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
CONTROLLER_PATH = TESTS_DIR.parent / 'controllers' / 'main.py'

ROLE_FIELD = 'x_namlah_role_code'
PARTNER_NAMES = frozenset({'partner', 'koloni_partner', 'delivery_partner'})


def _load():
    source = CONTROLLER_PATH.read_text(encoding='utf-8')
    return source, ast.parse(source)


def _named_function(tree, name):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError('fungsi %s tidak ditemukan di %s' % (name, CONTROLLER_PATH))


def _source(source, node):
    segment = ast.get_source_segment(source, node)
    if segment is None:  # pragma: no cover - Python modern selalu mengembalikan
        raise AssertionError('tidak bisa membaca sumber %s' % node.name)
    return segment


def _string_values(node):
    return {
        child.value for child in ast.walk(node)
        if isinstance(child, ast.Constant) and isinstance(child.value, str)
    }


def _dict_keys(node):
    keys = set()
    for child in ast.walk(node):
        if not isinstance(child, ast.Dict):
            continue
        for key in child.keys:
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                keys.add(key.value)
    return keys


def _get_calls(node, key):
    """Panggilan ``something.get('key')`` — fallback actor yang dilarang."""
    return [
        child.lineno for child in ast.walk(node)
        if (isinstance(child, ast.Call)
            and isinstance(child.func, ast.Attribute)
            and child.func.attr == 'get'
            and child.args
            and isinstance(child.args[0], ast.Constant)
            and child.args[0].value == key)
    ]


def _is_partner_reference(node):
    """Apakah ekspresi mengarah ke record partner (bukan employee/membership)?"""
    while True:
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == 'getattr' and node.args):
            node = node.args[0]
            continue
        if isinstance(node, ast.Attribute):
            if node.attr == 'partner_id':
                return True
            node = node.value
            continue
        if isinstance(node, ast.Subscript):
            node = node.value
            continue
        break
    return isinstance(node, ast.Name) and node.id in PARTNER_NAMES


def _mirror_role_reads(node):
    """Baris yang MEMBACA role mirror partner (bukan menulis metadata)."""
    reads = []
    for child in ast.walk(node):
        if (isinstance(child, ast.Attribute) and child.attr == ROLE_FIELD
                and isinstance(child.ctx, ast.Load)
                and _is_partner_reference(child.value)):
            reads.append(child.lineno)
        if (isinstance(child, ast.Call) and isinstance(child.func, ast.Name)
                and child.func.id == 'getattr' and len(child.args) >= 2
                and isinstance(child.args[1], ast.Constant)
                and child.args[1].value == ROLE_FIELD
                and _is_partner_reference(child.args[0])):
            reads.append(child.lineno)
    return reads


def _domain_tuples(node):
    return {
        tuple(child.value for child in item.elts)
        for item in ast.walk(node)
        if (isinstance(item, ast.Tuple) and len(item.elts) == 3
            and all(isinstance(child, ast.Constant) for child in item.elts))
    }


def _parents(root):
    return {
        child: parent
        for parent in ast.walk(root)
        for child in ast.iter_child_nodes(parent)
    }


def _inside_membership_guard(node, parents):
    current = parents.get(node)
    while current is not None:
        if (isinstance(current, ast.If)
                and any(isinstance(child, ast.Name) and child.id == 'memberships'
                        for child in ast.walk(current.test))):
            return True
        current = parents.get(current)
    return False


class TestRoleMirrorGateStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.tree = _load()
        cls.actor = _named_function(cls.tree, '_actor')
        cls.roles = _named_function(cls.tree, '_actor_roles')
        cls.memberships = _named_function(cls.tree, '_active_memberships')
        cls.actor_source = _source(cls.source, cls.actor)
        cls.roles_source = _source(cls.source, cls.roles)

    def test_actor_tidak_menyusun_role_dari_mirror_partner(self):
        self.assertEqual(
            _mirror_role_reads(self.actor), [],
            '_actor tidak boleh membaca partner.x_namlah_role_code (ADR-002 D2/D5)',
        )
        self.assertNotIn('roleCode', _dict_keys(self.actor))
        self.assertEqual(_get_calls(self.actor, 'roleCode'), [])
        self.assertNotIn('roleCode', self.actor_source)

    def test_actor_roles_tanpa_fallback_mirror(self):
        self.assertEqual(
            _mirror_role_reads(self.roles), [],
            '_actor_roles tidak boleh jatuh kembali ke role mirror partner',
        )
        self.assertEqual(_get_calls(self.roles, 'roleCode'), [])
        self.assertNotIn('if not roles:', self.roles_source)

    def test_role_diambil_dari_membership_aktif(self):
        called = {
            child.func.id for child in ast.walk(self.roles)
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Name)
        }
        self.assertIn('_active_memberships', called)
        self.assertIn('x_role_code', _string_values(self.roles))
        domains = _domain_tuples(self.memberships)
        self.assertIn(('x_status', '=', 'active'), domains)
        self.assertIn(('x_active', '=', True), domains,
                      'membership harus berstatus aktif dan x_active tidak False')
        domain_source = _source(self.source, self.memberships)
        self.assertIn("getattr(row, 'x_active', True) is False", domain_source)

    def test_role_employee_hanya_setelah_membership_aktif(self):
        employee_reads = [
            child for child in ast.walk(self.roles)
            if (isinstance(child, ast.Call) and isinstance(child.func, ast.Name)
                and child.func.id == 'getattr' and len(child.args) >= 2
                and isinstance(child.args[1], ast.Constant)
                and child.args[1].value == ROLE_FIELD)
        ]
        self.assertTrue(employee_reads, 'role employee tidak ditemukan di _actor_roles')
        parents = _parents(self.roles)
        for node in employee_reads:
            self.assertTrue(
                _inside_membership_guard(node, parents),
                'role employee wajib berada di dalam cabang membership aktif',
            )

    def test_modul_tidak_membaca_role_mirror_partner(self):
        self.assertEqual(
            _mirror_role_reads(self.tree), [],
            'tidak ada jalur di controller yang memakai role mirror partner sebagai akses',
        )

    def test_metadata_role_kasir_tetap_ditulis(self):
        """`x_namlah_role_code: kasir` di task/SO adalah metadata, bukan actor role."""
        for name in ('_get_or_create_cashier_project_task', 'kasir_submit'):
            self.assertIn(
                "'x_namlah_role_code': 'kasir'",
                _source(self.source, _named_function(self.tree, name)),
            )


if __name__ == '__main__':
    unittest.main()
