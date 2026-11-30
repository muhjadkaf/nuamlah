#!/usr/bin/env python3
"""Ujian statis ADR-002 D5 untuk jalur ``POST /api/koloni/create``.

Tidak memakai DB live / Odoo runtime: sumber controller dan UI dibaca dari
disk lalu dianalisis dengan ``ast``. Jalankan::

    python -m unittest \
        namlah-odoo-addons/namlah_api/tests/test_koloni_create.py
"""
from __future__ import annotations

import ast
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
CONTROLLER_PATH = TESTS_DIR.parent / 'controllers' / 'semut.py'
REPO_ROOT = TESTS_DIR.parents[2]
SCREEN_PATH = REPO_ROOT / 'apps' / 'namlah_app' / 'lib' / 'screens' / 'create_koloni_screen.dart'
SHARED_DIR = REPO_ROOT / 'packages' / 'namlah_shared' / 'lib' / 'src' / 'namlah_api_parts'
CONTRACT_PATH = SHARED_DIR / 'api_contract.dart'
CLIENT_PATH = SHARED_DIR / 'fase2_validasi_kurasi.dart'
TEMPLATE_PATH = (REPO_ROOT / 'namlah-odoo-addons' / 'namlah_project' / 'data'
                 / 'work_templates.xml')
HELPERS_PATH = TESTS_DIR.parent / 'controllers' / 'helpers.py'

ACTIVE_STATUS_RE = re.compile(r"""['"]x_status['"]\s*:\s*['"]active['"]""")
RATU_ROLE_RE = re.compile(r"""['"]x_role_code['"]\s*:\s*['"]ratu['"]""")


def _template_node(code: str):
    """Record ``x_namlah.work.template`` dari XML kanonik (tanpa Odoo/DB)."""
    root = ET.parse(TEMPLATE_PATH).getroot()
    for record in root.iter('record'):
        field = record.find("field[@name='x_code']")
        if field is not None and (field.text or '').strip() == code:
            return record
    raise AssertionError('template %s tidak ditemukan di work_templates.xml' % code)


def _template_value(record, name: str) -> str:
    field = record.find("field[@name='%s']" % name)
    if field is None:
        raise AssertionError('template kehilangan field %s' % name)
    return (field.get('eval') or (field.text or '')).strip()


def _method_source(name: str) -> str:
    source = CONTROLLER_PATH.read_text(encoding='utf-8')
    tree = ast.parse(source)
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != 'NamlahSemut':
            continue
        for child in node.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == name:
                segment = ast.get_source_segment(source, child)
                if segment is None:  # pragma: no cover - Python modern selalu mengembalikan
                    raise AssertionError('tidak bisa membaca sumber %s' % name)
                return segment
    raise AssertionError('method %s tidak ditemukan di semut.py' % name)


def _koloni_create_source() -> str:
    """Potong sumber method ``koloni_create`` saja (bukan ``register``)."""
    return _method_source('koloni_create')


class TestKoloniCreateStatic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = _koloni_create_source()
        cls.screen = SCREEN_PATH.read_text(encoding='utf-8')

    def test_no_active_membership_in_create_path(self):
        self.assertIsNone(
            ACTIVE_STATUS_RE.search(self.source),
            'koloni_create tidak boleh membuat membership x_status=active',
        )
        self.assertIn("'x_status': 'pending'", self.source)

    def test_no_ratu_role_or_group_before_approval(self):
        self.assertNotIn('group_namlah_ratu', self.source)
        self.assertNotIn('namlah_security.group_namlah_member', self.source)
        self.assertIsNone(RATU_ROLE_RE.search(self.source))
        self.assertNotIn("'group_ids'", self.source)
        self.assertNotIn('action_approve', self.source)
        self.assertNotIn('action_activate', self.source)
        # Founder hanya mendapat portal group; member/Ratu menyusul setelah
        # admin menyetujui membership koloni.
        self.assertIn(
            "_create_portal_user(env, founder_name, identity['login'], "
            "founder_partner.id, password, ['base.group_portal'])",
            self.source,
        )

    def test_koloni_create_memakai_template_koloni_dan_gate_admin(self):
        """D4/D5: template koloni menunda aktivasi sampai validasi admin."""
        self.assertIn("'x_template_id': TEMPLATE_KOLONI", self.source)
        self.assertIn("'x_approval_mode': 'admin'", self.source)
        template = _template_node('AKT-KOLONI-BARU-01')
        self.assertEqual(_template_value(template, 'x_membership_required'), 'True')
        self.assertEqual(_template_value(template, 'x_creates_department'), 'True')
        self.assertEqual(_template_value(template, 'x_approval_mode'), 'admin')
        helpers_source = HELPERS_PATH.read_text(encoding='utf-8')
        self.assertIn("TEMPLATE_KOLONI = 'AKT-KOLONI-BARU-01'", helpers_source)

    def test_membership_request_is_dynamic_with_pending_fallback(self):
        self.assertIn("Membership = env['x_namlah.membership']", self.source)
        self.assertIn("getattr(Membership, 'request_koloni', None)", self.source)
        self.assertIn('membership = fn(request_vals) if fn else None', self.source)
        self.assertIn('Membership.create(pending_vals)', self.source)
        for field in (
            'founderName', 'founderPhone', 'founderEmail', 'koloniName',
            'kecamatan', 'latitude', 'longitude', 'password',
            'x_koloni_code', 'x_koloni_name', 'x_partner_id', 'x_user_id',
            'x_koloni_partner_id', 'x_semut_id', 'x_department_id',
        ):
            self.assertIn(f"'{field}':", self.source, f'request_koloni kehilangan {field}')

    def test_rate_limit_and_validation_are_preserved(self):
        self.assertIn("_registration_allowed('koloni_create', 2, 3600)", self.source)
        self.assertIn("_registration_record('koloni_create')", self.source)
        for fragment in (
            'ensure_external_id(',
            "json_error(400, 'Password minimal 8 karakter.')",
            "json_error(400, 'Nama founder wajib diisi (2–80 karakter).')",
        ):
            self.assertIn(fragment, self.source)

    def test_pending_response_contract(self):
        for fragment in (
            "'status': 'pending'",
            "'approvalRequired': True",
            "'membershipId':",
            "'departmentId':",
            "'koloniCode':",
            "'partnerId':",
            "'userId':",
            "'semutId':",
            "'emailSent':",
            'Admin Namlah akan memvalidasi',
        ):
            self.assertIn(fragment, self.source, f'response kehilangan {fragment}')

    def test_ui_copy_tidak_mengklaim_auto_approve(self):
        lowered = self.screen.lower()
        self.assertNotIn('disetujui otomatis', lowered)
        self.assertNotIn('anda adalah ratu semutnya', lowered)
        self.assertIn('validasi admin', lowered)
        self.assertIn('approvalrequired', lowered)
        self.assertIn('result.status', self.screen)

    def test_ui_memakai_client_bertipe_bukan_dio_langsung(self):
        self.assertIn('api.createKoloni(', self.screen)
        self.assertNotIn('api.dio', self.screen)
        self.assertNotIn('package:dio/dio.dart', self.screen)

    def test_kontrak_shared_create_koloni_lengthkap(self):
        for path in (CONTRACT_PATH, CLIENT_PATH):
            source = path.read_text(encoding='utf-8')
            for field in ('status', 'approvalRequired', 'membershipId',
                          'departmentId', 'message'):
                self.assertIn(field, source, f'{path.name} kehilangan {field}')

    def test_register_memakai_activation_gate_membership(self):
        """D3/D4: register meminta membership pending; aktif bukan oleh endpoint."""
        source = _method_source('register')
        self.assertIn("getattr(Membership, 'request_semut', None)", source)
        self.assertNotIn('action_activate', source)
        self.assertNotIn('action_approve', source)
        self.assertNotIn("'group_ids'", source)
        # Grup yang diberikan endpoint publik HANYA portal; member menyusul
        # setelah gate membership aktif (bukan diberikan di sini).
        portal_call = re.search(r"_create_portal_user\([^\n]*", source)
        self.assertIsNotNone(portal_call)
        self.assertIn("['base.group_portal']", portal_call.group(0))
        self.assertNotIn('group_namlah_member', portal_call.group(0))
        self.assertIn("'x_template_id': TEMPLATE_SEMUT", source)
        self.assertIn("'x_status': 'pending'", source)
        for field in ('x_partner_id', 'x_user_id', 'x_koloni_partner_id',
                      'x_semut_id', 'x_koloni_code', 'x_role_code'):
            self.assertIn(f"'{field}':", source, f'request_semut kehilangan {field}')
        # Fallback kompatibilitas tetap ada untuk DB sebelum modul terpasang.
        self.assertIn('Membership.create(fallback)', source)

    def test_register_memakai_template_semut_dan_flag_tundaan(self):
        """Template AKT-SEMUT-BARU-01 menunda aktivasi ke Ratu/admin."""
        helpers_source = HELPERS_PATH.read_text(encoding='utf-8')
        self.assertIn("TEMPLATE_SEMUT = 'AKT-SEMUT-BARU-01'", helpers_source)
        template = _template_node('AKT-SEMUT-BARU-01')
        self.assertEqual(_template_value(template, 'x_membership_required'), 'True')
        self.assertEqual(_template_value(template, 'x_creates_department'), 'False')
        self.assertEqual(_template_value(template, 'x_approval_mode'), 'ratu_or_admin')


if __name__ == '__main__':
    unittest.main()
