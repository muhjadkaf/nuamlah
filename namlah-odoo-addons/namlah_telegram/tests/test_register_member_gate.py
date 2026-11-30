#!/usr/bin/env python3
"""Uji statis ADR-002 D2/D3 untuk tool ``register_member`` di CS Telegram.

Tidak memakai Odoo runtime / DB live: sumber ``cs_ai.py`` dibaca dari disk lalu
diperiksa dengan ``ast``. Jalankan::

    python3 -m unittest discover \
        -s namlah-odoo-addons/namlah_telegram/tests \
        -p test_register_member_gate.py
"""
from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
CS_AI_PATH = TESTS_DIR.parent / 'services' / 'cs_ai.py'

ACTIVE_STATUS_RE = re.compile(r"""['"]x_status['"]\s*:\s*['"]active['"]""")
ACTIVE_FLAG_RE = re.compile(r"""['"]x_active['"]\s*:\s*True\b""")
MEMBERSHIP_LINK_RE = re.compile(r"""['"]x_membership_id['"]\s*:""")


def _function_source(name: str) -> str:
    source = CS_AI_PATH.read_text(encoding='utf-8')
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            segment = ast.get_source_segment(source, node)
            if segment is None:  # pragma: no cover - Python modern selalu mengembalikan
                raise AssertionError('tidak bisa membaca sumber %s' % name)
            return segment
    raise AssertionError('fungsi %s tidak ditemukan di cs_ai.py' % name)


class TestRegisterMemberGateStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = CS_AI_PATH.read_text(encoding='utf-8')
        cls.register = _function_source('_tool_register_member')
        cls.gate = _function_source('_membership_request_gate')
        cls.employee = _function_source('_ensure_employee_local')

    def test_no_direct_active_membership_in_register(self):
        for pattern in (ACTIVE_STATUS_RE, ACTIVE_FLAG_RE):
            self.assertIsNone(
                pattern.search(self.register),
                'register_member tidak boleh menulis membership active/langsung',
            )
        self.assertIn('_membership_request_gate(', self.register)

    def test_gate_helper_memakai_request_semut_dan_fallback_pending(self):
        self.assertIn("getattr(Membership, 'request_semut', None)", self.gate)
        self.assertIn("request_semut(dict(vals))", self.gate)
        # Penolakan gate tidak boleh ditelan lalu di-fallback (bypass template).
        self.assertNotIn('except Exception', self.gate)
        self.assertIn("'x_status': 'pending'", self.gate)
        self.assertIn("'x_active': False", self.gate)
        self.assertIn("Membership.sudo().create(fallback)", self.gate)
        # Keputusan ada di aksi resmi modul, bukan dipanggil bot.
        for action in ('action_approve', 'action_reject', 'action_block'):
            self.assertIn(action, self.gate)
            self.assertNotIn('%s(' % action, self.gate)
        self.assertNotIn('action_activate(', self.gate)

    def test_tidak_ada_group_member_sebelum_approval(self):
        self.assertNotIn('namlah_security.group_namlah_member', self.register)
        self.assertNotIn('member_group', self.register)
        self.assertIn("env.ref('base.group_portal', raise_if_not_found=False)", self.register)
        self.assertIn("'group_ids': [(6, 0, [portal_group.id])]", self.register)

    def test_employee_kanonik_dibuat_tanpa_menautkan_membership_pending(self):
        self.assertIn('_ensure_employee_local(', self.register)
        for field in ('x_namlah_semut_id', 'x_namlah_role_code',
                      'x_namlah_koloni_code', 'partner_id'):
            self.assertIn("'%s'" % field, self.employee,
                          'helper employee kehilangan %s' % field)
        self.assertIsNone(
            MEMBERSHIP_LINK_RE.search(self.employee),
            'employee.x_membership_id hanya boleh diisi setelah membership active',
        )
        self.assertIn("'x_employee_id' in getattr(membership, '_fields', {})", self.register)

    def test_tidak_ada_penerbitan_role_atau_qr_di_jalur_register(self):
        for snippet in ('_ensure_role_qr', '_ensure_identity_qr',
                        '_call_qr_hook', 'group_namlah_ratu'):
            self.assertNotIn(snippet, self.register,
                             '%s tidak boleh dipanggil sebelum aktif' % snippet)

    def test_respons_memberitahu_status_pending(self):
        for fragment in ("'status': 'pending'", "'approvalRequired': True",
                         'menunggu persetujuan Ratu/admin'):
            self.assertIn(fragment, self.register, 'respons kehilangan %s' % fragment)

    def test_prompt_tidak_menjanjikan_akun_langsung_aktif(self):
        self.assertIn('membership PENDING', self.source)
        self.assertIn('Role member aktif hanya setelah', self.source)
        self.assertIn('Pendaftaran diterima', self.source)
        self.assertNotIn('Akun sudah dibuat', self.source)


if __name__ == '__main__':
    unittest.main()
