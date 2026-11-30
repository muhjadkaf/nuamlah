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
HOOKS = ADDONS / 'lokalmart_company' / 'hooks.py'
BYPASS_MARKER = 'ADR-002 D3 BYPASS'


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


def module_functions(tree):
    """Fungsi level modul dari AST, tanpa mengimpor Odoo."""
    return {
        node.name: node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def module_constant(tree, name):
    """Nilai literal konstan level modul (None bila tidak literal)."""
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == name
                for target in node.targets):
            try:
                return ast.literal_eval(node.value)
            except (ValueError, TypeError):
                return None
    return None


def literal_of(node, tree):
    """Literal atau konstantan modul yang dirujuk oleh AST."""
    if node is None:
        return None
    if isinstance(node, ast.Name):
        return module_constant(tree, node.id)
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError):
        return None


def dict_entries(node):
    """Pasangan kunci→nilai dari `{...}` atau `dict(...)`."""
    if isinstance(node, ast.Dict):
        return {
            key.value: value for key, value in zip(node.keys, node.values)
            if isinstance(key, ast.Constant)
        }
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == 'dict'):
        return {kw.arg: kw.value for kw in node.keywords if kw.arg}
    return {}


def variable_dict(func, name):
    """Gabungan literal dict yang ditulis ke variabel `name` di dalam fungsi."""
    result = {}
    for node in ast.walk(func):
        targets, value = [], None
        if isinstance(node, ast.Assign):
            targets = [t for t in node.targets if isinstance(t, ast.Name)]
            value = node.value
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
              and node.func.attr == 'update' and isinstance(node.func.value, ast.Name)
              and node.args):
            targets, value = [node.func.value], node.args[0]
        for target in targets:
            if target.id == name:
                result.update(dict_entries(value))
    return result


def all_calls(node):
    return [child for child in ast.walk(node) if isinstance(child, ast.Call)]


def call_name(call):
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None


def call_strings(node):
    return [
        child.value for child in ast.walk(node)
        if isinstance(child, ast.Constant) and isinstance(child.value, str)
    ]


def enclosing_function(tree, node):
    for func in ast.walk(tree):
        if (isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef))
                and func.lineno <= node.lineno <= (func.end_lineno or func.lineno)):
            return func.name
    return None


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


class BootstrapBypassTests(unittest.TestCase):
    """Audit ADR-002 D3: bypass bootstrap eksplisit, satu root admin, gate utuh."""

    @classmethod
    def setUpClass(cls):
        cls.source = HOOKS.read_text(encoding='utf-8')
        cls.tree = ast.parse(cls.source)
        cls.funcs = module_functions(cls.tree)

    def test_fallback_aktif_beranotasi_bypass(self):
        func = self.funcs['_bootstrap_membership']
        function_source = ast.get_source_segment(self.source, func)
        self.assertIn(BYPASS_MARKER, ast.get_docstring(func) or '')
        self.assertTrue(any(
            line.lstrip().startswith('#') and BYPASS_MARKER in line
            for line in function_source.splitlines()),
            'komentar fallback tidak berlabel ADR-002 D3 BYPASS')

        fallback = variable_dict(func, 'fallback')
        self.assertEqual(literal_of(fallback['x_status'], self.tree), 'active')
        self.assertIs(literal_of(fallback['x_active'], self.tree), True)
        self.assertIsInstance(fallback['x_decision_note'], ast.Name)
        self.assertEqual(fallback['x_decision_note'].id, '_BYPASS_NOTE')
        self.assertIn(BYPASS_MARKER, module_constant(self.tree, '_BYPASS_NOTE'))
        # Catatan jalur gate (modul terpasang) tidak memakai label bypass.
        self.assertNotIn(BYPASS_MARKER, module_constant(self.tree, '_BOOTSTRAP_NOTE'))

        # Satu-satunya tulisan x_status='active' langsung di hooks.py: fallback ini.
        actives = [
            node for node in ast.walk(self.tree)
            if literal_of(dict_entries(node).get('x_status'), self.tree) == 'active'
        ]
        self.assertEqual(len(actives), 1)
        self.assertEqual(enclosing_function(self.tree, actives[0]),
                         '_bootstrap_membership')

        create = next(
            call for call in all_calls(func)
            if call_name(call) == 'create'
            and isinstance(call.args[0], ast.Name) and call.args[0].id == 'fallback')
        warnings = [
            call for call in all_calls(func)
            if call_name(call) == 'warning' and call.lineno > create.lineno
        ]
        self.assertTrue(warnings, 'log warning fallback tidak ditemukan')
        self.assertTrue(any(
            BYPASS_MARKER in text for warning in warnings
            for text in call_strings(warning)),
            'log warning fallback tidak berlabel ADR-002 D3 BYPASS')

    def test_fallback_hanya_satu_root_admin(self):
        func = self.funcs['_bootstrap_membership']
        # Signature tidak berubah: pemanggilan post_init tetap valid.
        self.assertEqual([arg.arg for arg in func.args.args],
                         ['env', 'admin', 'root_partner'])
        function_source = ast.get_source_segment(self.source, func)
        self.assertIn("env.ref('base.user_admin')", function_source)
        self.assertIn('raise AccessError(', function_source)
        guard = [
            node for node in ast.walk(func)
            if isinstance(node, ast.If)
            and any(isinstance(child, ast.Raise) for child in ast.walk(node))
            and 'root_partner' in (ast.get_source_segment(self.source, node) or '')
        ]
        self.assertTrue(guard, 'guard penolak partner bukan root tidak ditemukan')

        # Idempoten: seed dilewati bila Semut-ID/root admin sudah ada.
        search = next(call for call in all_calls(func) if call_name(call) == 'search')
        domain_fields = {
            literal_of(item.elts[0], self.tree)
            for item in ast.walk(search)
            if isinstance(item, (ast.Tuple, ast.List)) and len(item.elts) == 3
        }
        self.assertTrue(
            {'x_semut_id', 'x_user_id', 'x_partner_id'} <= domain_fields,
            'domain search tidak terikat ke root admin')
        self.assertIn('limit=1', ast.get_source_segment(self.source, search))

        # Helper hanya dipanggil sekali, dari post_init, dengan base.user_admin.
        helper_calls = [
            call for call in all_calls(self.tree)
            if call_name(call) == '_bootstrap_membership'
        ]
        self.assertEqual(len(helper_calls), 1)
        self.assertEqual(enclosing_function(self.tree, helper_calls[0]), 'post_init')
        post_init = ast.get_source_segment(self.source, self.funcs['post_init'])
        self.assertIn("env.ref('base.user_admin')", post_init)

    def test_jalur_modul_ada_lewat_request_semut_dan_action_approve(self):
        func = self.funcs['_bootstrap_membership']
        function_source = ast.get_source_segment(self.source, func)
        # Bypass hanya boleh saat modul tidak terpasang — cek status modul,
        # bukan keberadaan method saja.
        self.assertIn("'namlah_membership'", function_source)
        self.assertIn("('state', '=', 'installed')", function_source)
        gate = next(
            node for node in ast.walk(func)
            if isinstance(node, ast.If)
            and 'module_installed' in (ast.get_source_segment(self.source, node.test) or '')
        )
        names = [call_name(call) for call in all_calls(gate)]
        self.assertIn('request_semut', names)
        self.assertIn('action_approve', names)
        self.assertLess(names.index('request_semut'), names.index('action_approve'))
        # Modul terpasang tanpa aksi model harus fail closed, bukan bypass.
        self.assertTrue(
            any(isinstance(child, ast.Raise) for child in ast.walk(gate)),
            'modul terpasang tanpa request_semut/action_approve harus menolak')
        # Cabang gate tidak menulis status langsung dan tidak memakai bypass.
        self.assertNotIn('create', names)
        self.assertNotIn('write', names)
        self.assertFalse(any(BYPASS_MARKER in text for text in call_strings(gate)))
        approve = next(call for call in all_calls(gate)
                       if call_name(call) == 'action_approve')
        note = [kw.value for kw in approve.keywords if kw.arg == 'note']
        self.assertEqual(len(note), 1)
        self.assertEqual(note[0].id, '_BOOTSTRAP_NOTE')
        # Fallback bypass hanya bisa tercapai bila gate modul tidak return.
        self.assertIn('return', ast.get_source_segment(self.source, gate.body[-1]) or '')
        fallback = variable_dict(func, 'fallback')
        self.assertGreater(fallback['x_status'].lineno, gate.end_lineno)
        self.assertEqual(fallback['x_decision_note'].id, '_BYPASS_NOTE')


if __name__ == '__main__':
    unittest.main()
