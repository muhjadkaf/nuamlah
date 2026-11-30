"""Ujian statis skema membership ADR-002 — tanpa DB Odoo live.

Menjalankan::

    python -m unittest discover -s namlah-odoo-addons/namlah_core/tests -p 'test_*.py'
"""

import ast
import unittest
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]
ADDONS = CORE.parent
MEMBERSHIP = CORE / 'models' / 'x_namlah_membership.py'
VIEW = CORE / 'views' / 'namlah_views.xml'
CORE_MIGRATION = CORE / 'migrations' / '20.0.10.0.0' / 'post-migration.py'
HR = ADDONS / 'namlah_hr'
PROJECT = ADDONS / 'namlah_project'


def field_map(path):
    """Petakan `x = fields.Tipe(...)` dari AST tanpa mengimpor Odoo."""
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    result = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Call):
            continue
        func = node.value.func
        if not (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
                and func.value.id == 'fields'):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name):
                result[target.id] = (func.attr, node.value)
    return result


def selection_values(call):
    for arg in call.args:
        if isinstance(arg, (ast.List, ast.Tuple)):
            values = [
                item.elts[0].value for item in arg.elts
                if isinstance(item, ast.Tuple) and item.elts
                and isinstance(item.elts[0], ast.Constant)
            ]
            if values:
                return tuple(values)
    return ()


def renewal_helper():
    """Ambil fungsi murni `_renewal_state` dari source, tanpa import Odoo."""
    source = MEMBERSHIP.read_text(encoding='utf-8')
    tree = ast.parse(source)
    due_days = 30
    function = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == '_RENEWAL_DUE_DAYS'
                for target in node.targets):
            due_days = node.value.value
        if isinstance(node, ast.FunctionDef) and node.name == 'renewal_state_for':
            function = node
    if function is None:
        raise AssertionError('renewal_state_for tidak ditemukan')
    namespace = {'_date': date, '_RENEWAL_DUE_DAYS': due_days}
    exec(compile(ast.Module(body=[function], type_ignores=[]),
                 str(MEMBERSHIP), 'exec'), namespace)
    return namespace['renewal_state_for']


def manifest_version(path):
    # Manifest hanya literal dict, cukup di-eval tanpa menjalankan modul.
    return eval(compile(
        Path(path).read_text(encoding='utf-8'), str(path), 'eval'))['version']


class MembershipSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fields = field_map(MEMBERSHIP)

    def test_field_baru_lenkap_dengan_tipe(self):
        expected = {
            'x_kind': 'Selection', 'x_fee_mode': 'Selection',
            'x_fee_product_id': 'Many2one', 'x_fee_amount': 'Monetary',
            'x_course_required': 'Boolean', 'x_course_code': 'Char',
            'x_course_completed': 'Boolean', 'x_approval_mode': 'Selection',
            'x_approved_by_id': 'Many2one', 'x_approved_at': 'Datetime',
            'x_decision_note': 'Text', 'x_valid_until': 'Date',
            'x_renewal_state': 'Selection', 'x_next_reminder_at': 'Datetime',
            'x_last_reminder_at': 'Datetime', 'x_reminder_count': 'Integer',
            'x_semut_id_confirmed_at': 'Datetime',
            'x_role_id_confirmed_at': 'Datetime',
        }
        for name, kind in expected.items():
            self.assertIn(name, self.fields, name)
            self.assertEqual(self.fields[name][0], kind, name)
        # Monetary wajib punya currency_field; mengikuti pola x_namlah.subscription.
        self.assertEqual(self.fields['x_currency_id'][0], 'Many2one')
        self.assertEqual(self.fields['x_fee_amount'][0], 'Monetary')

    def test_selection_sesuai_adr(self):
        expected = {
            'x_kind': ('semut', 'koloni'),
            'x_fee_mode': ('free', 'paid'),
            'x_approval_mode': ('none', 'ratu', 'admin', 'ratu_or_admin'),
            'x_renewal_state': ('valid', 'due', 'expired'),
        }
        for name, values in expected.items():
            self.assertEqual(selection_values(self.fields[name][1]), values, name)

    def test_field_lama_tetap_dipertahankan(self):
        for name in (
            'x_name', 'x_partner_id', 'x_user_id', 'x_koloni_partner_id',
            'x_koloni_code', 'x_semut_id', 'x_role_code', 'x_status',
            'x_joined_at', 'x_left_at', 'x_active',
        ):
            self.assertIn(name, self.fields, name)

    def test_state_berdasarkan_tanggal(self):
        state = renewal_helper()
        today = date(2026, 11, 30)
        self.assertEqual(state(None, today), 'valid')
        self.assertEqual(state('2026-12-20', today), 'due')
        self.assertEqual(state(date(2026, 11, 29), today), 'expired')
        self.assertEqual(state(date(2027, 1, 5), today), 'valid')
        self.assertEqual(state('2026-11-30', today), 'due')

    def test_view_membership_menampilkan_field_baru(self):
        source = VIEW.read_text(encoding='utf-8')
        for name in ('x_kind', 'x_fee_mode', 'x_fee_product_id', 'x_fee_amount',
                     'x_course_required', 'x_course_code', 'x_course_completed',
                     'x_approval_mode', 'x_approved_by_id', 'x_approved_at',
                     'x_decision_note', 'x_valid_until', 'x_renewal_state',
                     'x_next_reminder_at', 'x_last_reminder_at',
                     'x_reminder_count', 'x_semut_id_confirmed_at',
                     'x_role_id_confirmed_at'):
            self.assertIn('name="%s"' % name, source, name)

    def test_migrasi_core_backfill_dan_idempoten(self):
        source = CORE_MIGRATION.read_text(encoding='utf-8')
        self.assertIn('if not version:', source)
        for snippet in ("'x_kind'] = 'semut'", "'x_fee_mode'] = 'free'",
                        "'x_approval_mode'] = 'none'", 'relativedelta(months=12)',
                        'renewal_state_for(', '.sudo()'):
            self.assertIn(snippet, source, snippet)

    def test_relasi_hr_dan_template_tidak_di_core(self):
        for name in ('x_employee_id', 'x_department_id', 'x_template_id'):
            self.assertNotIn(name, self.fields)
        hr_fields = field_map(HR / 'models' / 'x_namlah_membership.py')
        self.assertEqual(hr_fields['x_employee_id'][1].args[0].value, 'hr.employee')
        self.assertEqual(hr_fields['x_department_id'][1].args[0].value, 'hr.department')
        project_fields = field_map(PROJECT / 'models' / 'x_namlah_membership.py')
        self.assertEqual(
            project_fields['x_template_id'][1].args[0].value,
            'x_namlah.work.template')

    def test_template_field_sesuai_adr(self):
        fields = field_map(PROJECT / 'models' / 'work_template.py')
        expected = {
            'x_membership_required': 'Boolean',
            'x_membership_fee_mode': 'Selection',
            'x_course_code': 'Char',
            'x_approval_mode': 'Selection',
            'x_membership_months': 'Integer',
            'x_creates_department': 'Boolean',
            'x_koloni_role_code': 'Char',
        }
        for name, kind in expected.items():
            self.assertEqual(fields[name][0], kind, name)
        self.assertEqual(
            selection_values(fields['x_membership_fee_mode'][1]), ('free', 'paid'))
        self.assertEqual(
            selection_values(fields['x_approval_mode'][1]),
            ('none', 'ratu', 'admin', 'ratu_or_admin'))

    def test_data_template_empat_kode_tidak_diubah(self):
        root = ET.parse(PROJECT / 'data' / 'work_templates.xml').getroot()
        records = {}
        for record in root.findall('record'):
            code = record.find("field[@name='x_code']")
            if code is not None and code.text:
                records[code.text] = record
        for code in ('AKT-SEMUT-BARU-01', 'MIS-SEMUT-BARU-01',
                     'MIS-KASIR-ID-01', 'MIS-AGEN-ID-01'):
            self.assertIn(code, records)
            for field in ('x_membership_required', 'x_membership_fee_mode',
                          'x_course_code', 'x_approval_mode',
                          'x_membership_months', 'x_creates_department',
                          'x_koloni_role_code'):
                self.assertIsNotNone(
                    records[code].find("field[@name='%s']" % field),
                    '%s missing %s' % (code, field))
        self.assertEqual(
            records['MIS-KASIR-ID-01'].find(
                "field[@name='x_course_code']").text, 'Onboarding Wajib Kasir')

    def test_versi_manifest(self):
        self.assertEqual(manifest_version(CORE / '__manifest__.py'), '20.0.10.0.0')
        self.assertEqual(manifest_version(HR / '__manifest__.py'), '20.0.2.0.0')
        self.assertEqual(manifest_version(PROJECT / '__manifest__.py'), '20.0.5.1.0')


if __name__ == '__main__':
    unittest.main()
