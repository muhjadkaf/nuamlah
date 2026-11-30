#!/usr/bin/env python3
"""Uji statis ADR-002 D2/D3 untuk role driver transport — tanpa Odoo/DB.

Mirror `res.partner.x_namlah_role_code` bukan sumber kebenaran. Role driver
hanya diakui bila `x_namlah.membership` aktif; bila tidak ada, fail closed.
"""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SOURCE = TESTS_DIR.parent / 'controllers' / 'transport_app.py'


def module_functions(tree):
    """Semua fungsi, termasuk method controller di dalam class."""
    return {
        node.name: node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


class TransportRoleGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text(encoding='utf-8')
        cls.tree = ast.parse(cls.source)
        cls.funcs = module_functions(cls.tree)

    def test_role_tampilan_dari_membership_aktif(self):
        self.assertIn('_effective_role', self.funcs)
        effective = self.funcs['_effective_role']
        body = ast.get_source_segment(self.source, effective) or ''
        self.assertIn("env['x_namlah.membership']", body)
        self.assertIn("('x_status', '=', 'active')", body)
        self.assertIn('x_active', body)
        self.assertIn("return 'pending'", body)

        serialize = self.funcs['_serialize_partner']
        serialize_source = ast.get_source_segment(self.source, serialize) or ''
        self.assertIn("'roleCode': _effective_role(env, partner)", serialize_source)
        self.assertNotIn("'roleCode': partner.x_namlah_role_code", serialize_source)

    def test_listing_driver_memakai_membership_aktif(self):
        online = self.funcs['transport_online']
        body = ast.get_source_segment(self.source, online) or ''
        self.assertIn("env['x_namlah.membership']", body)
        self.assertIn("('x_status', '=', 'active')", body)
        self.assertIn("('x_role_code', 'in', list(roles))", body)
        self.assertIn('partner_ids', body)
        self.assertIn("('id', 'in', partner_ids)", body)
        # Mirror role tidak boleh jadi domain penentu.
        self.assertNotIn("('x_namlah_role_code', 'in'", body)

    def test_fail_closed_tanpa_membership(self):
        body = ast.get_source_segment(self.source, self.funcs['transport_online']) or ''
        self.assertIn('if not partner_ids:', body)
        self.assertIn("'drivers': []", body)
        self.assertIn('menolak (fail closed)', body)

        # Tidak ada akses langsung ke mirror sebagai role actor di file ini.
        actor_role = self.funcs['_actor_role']
        actor_source = ast.get_source_segment(self.source, actor_role) or ''
        self.assertIn("actor.get('roleCode')", actor_source)
        self.assertNotIn('x_namlah_role_code', actor_source)


if __name__ == '__main__':
    unittest.main()
