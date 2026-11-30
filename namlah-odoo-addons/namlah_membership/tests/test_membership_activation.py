"""Test unit STATIS — tanpa Odoo live / DB.

`odoo` disubstitusi modul stub hanya saat test berjalan, lalu dipulihkan.
Method model dipanggil sebagai unbound method dengan objek/env palsu, jadi
`_gates_status`, approval koloni, dan cron reminder diuji tanpa install modul.
"""

import ast
import importlib.util
import sys
import types
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parents[1] / 'models' / 'x_namlah_membership.py'
ACL_PATH = Path(__file__).resolve().parents[1] / 'security' / 'ir.access.csv'

MEMBERSHIP_FIELDS = {
    name: None for name in (
        'x_kind', 'x_status', 'x_active', 'x_semut_id', 'x_partner_id', 'x_user_id',
        'x_koloni_partner_id', 'x_koloni_code', 'x_role_code', 'x_fee_mode',
        'x_fee_amount', 'x_fee_product_id', 'x_course_required', 'x_course_code',
        'x_course_completed', 'x_approval_mode', 'x_approved_by_id', 'x_approved_at',
        'x_decision_note', 'x_department_id', 'x_template_id', 'x_employee_id',
        'x_valid_until', 'x_renewal_state', 'x_last_reminder_at', 'x_reminder_count',
        'x_next_reminder_at', 'x_semut_id_confirmed_at', 'x_role_id_confirmed_at',
    )
}
DEPARTMENT_FIELDS = {'name', 'active', 'x_namlah_koloni_code', 'x_namlah_status',
                    'x_namlah_analytic_account_id'}
PARTNER_FIELDS = {'name', 'is_company', 'email', 'phone', 'x_namlah_is_koloni',
                  'x_namlah_koloni_code', 'x_namlah_partner_kind', 'x_namlah_semut_id',
                  'x_namlah_role_code'}
EMPLOYEE_FIELDS = {'x_namlah_semut_id', 'x_namlah_koloni_code', 'x_namlah_role_code',
                   'partner_id', 'x_membership_id', 'x_role_valid_until'}

GROUP_SYSTEM = 'base.group_system'
GROUP_ADMIN = 'namlah_security.group_namlah_admin'
GROUP_RATU = 'namlah_security.group_namlah_ratu'
GROUP_USER = 'base.group_user'


# --------------------------------------------------------------------- AST helper
def _method_node(tree, class_name, method_name):
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == method_name:
                    return item
    raise AssertionError('%s.%s tidak ditemukan' % (class_name, method_name))


def _call_names(func):
    names = []
    for node in ast.walk(func):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute):
            names.append(node.func.attr)
        elif isinstance(node.func, ast.Name):
            names.append(node.func.id)
    return names


def _source_of(source, node):
    return ast.get_source_segment(source, node) or ast.dump(node)


# ------------------------------------------------------------------ Odoo stub
def _install_odoo_stub():
    """Pasang stub minimal; kembalikan sys.modules lama untuk dipulihkan."""
    keys = (
        'odoo', 'odoo.exceptions', 'odoo.addons',
        'odoo.addons.namlah_whatsapp', 'odoo.addons.namlah_whatsapp.services',
        'odoo.addons.namlah_whatsapp.services.whatsapp_sender',
        'odoo.addons.namlah_telegram', 'odoo.addons.namlah_telegram.services',
        'odoo.addons.namlah_telegram.services.telegram_sender',
    )
    saved = {key: sys.modules.get(key) for key in keys}

    class _Field:
        def __init__(self, *args, **kwargs):
            pass

    fields = types.SimpleNamespace(
        Char=_Field, Boolean=_Field, Integer=_Field, Text=_Field,
        Many2one=_Field, Selection=_Field,
    )
    fields.Date = types.SimpleNamespace(today=lambda: date.today())
    fields.Datetime = types.SimpleNamespace(now=lambda: datetime.now())
    odoo = types.ModuleType('odoo')
    odoo.api = types.SimpleNamespace(
        model=lambda func: func,
        model_create_multi=lambda func: func,
        depends=lambda *args: (lambda func: func),
    )
    odoo.fields = fields
    odoo.models = types.SimpleNamespace(Model=type('Model', (), {'_fields': {}}))
    odoo._ = lambda text: text
    exceptions = types.ModuleType('odoo.exceptions')
    exceptions.AccessError = type('AccessError', (Exception,), {})
    sys.modules['odoo'] = odoo
    sys.modules['odoo.exceptions'] = exceptions
    sys.modules['odoo.addons'] = types.ModuleType('odoo.addons')
    return saved


def _restore_modules(saved):
    for key, value in saved.items():
        if value is None:
            sys.modules.pop(key, None)
        else:
            sys.modules[key] = value


def _install_senders(calls):
    """Pasang sender WA/Telegram palsu; kembalikan fungsi restore."""
    saved = {
        key: sys.modules.get(key) for key in (
            'odoo.addons.namlah_whatsapp', 'odoo.addons.namlah_whatsapp.services',
            'odoo.addons.namlah_whatsapp.services.whatsapp_sender',
            'odoo.addons.namlah_telegram', 'odoo.addons.namlah_telegram.services',
            'odoo.addons.namlah_telegram.services.telegram_sender',
        )
    }
    for name in ('odoo.addons.namlah_whatsapp', 'odoo.addons.namlah_telegram'):
        module = types.ModuleType(name)
        module.__path__ = []
        sys.modules[name] = module
    for name in ('odoo.addons.namlah_whatsapp.services',
                 'odoo.addons.namlah_telegram.services'):
        module = types.ModuleType(name)
        module.__path__ = []
        sys.modules[name] = module

    wa = types.ModuleType('odoo.addons.namlah_whatsapp.services.whatsapp_sender')
    wa.send_whatsapp = lambda env, partners, body, **kwargs: calls.append(
        ('wa', partners, kwargs))
    sys.modules[wa.__name__] = wa
    tg = types.ModuleType('odoo.addons.namlah_telegram.services.telegram_sender')
    tg.send_telegram = lambda env, partners, body, **kwargs: calls.append(
        ('tg', partners, kwargs))
    sys.modules[tg.__name__] = tg

    def restore():
        _restore_modules(saved)

    return restore


# ------------------------------------------------------------------- fakes
class FakeRecordSet(list):
    def sudo(self):
        return self

    def __getitem__(self, item):
        result = list.__getitem__(self, item)
        return FakeRecordSet(result) if isinstance(result, list) else result

    def write(self, vals):
        for item in self:
            item.write(vals)
        return True


class FakeParams:
    def __init__(self):
        self.values = {}

    def sudo(self):
        return self

    def get_param(self, key, default=''):
        return self.values.get(key, default)

    def get_str(self, key, default=''):
        return self.get_param(key, default)

    def get_int(self, key, default=0):
        try:
            return int(self.values.get(key, default))
        except (TypeError, ValueError):
            return default


class FakeUser:
    def __init__(self, groups=(), uid=2, partner=None):
        self.groups = set(groups)
        self.id = uid
        self.partner_id = partner
        self.writes = []

    def has_group(self, xmlid):
        return xmlid in self.groups

    def sudo(self):
        return self

    def write(self, vals):
        self.writes.append(dict(vals))
        return True


class FakeGroup:
    def __init__(self, gid=11):
        self.id = gid


class FakeModel:
    """Model env['...'] palsu; perilaku search diinject per test."""

    def __init__(self, env, name='', fields=None):
        self.env = env
        self.name = name
        self._fields = dict(fields or {})
        self.search = lambda domain=None, limit=None, **kw: []

    def sudo(self):
        return self

    def browse(self, ids):
        return []

    def search_count(self, domain=None):
        return len(self.search(domain or []))

    def create(self, vals):
        rec = FakeTarget(self.env, vals, self._fields)
        return rec


class FakeTarget:
    """Department / partner / employee / analytic dengan write()."""

    def __init__(self, env, vals=None, fields=None):
        self.env = env
        self._fields = {key: None for key in (fields or {})}
        self.writes = []
        for key, value in (vals or {}).items():
            setattr(self, key, value)

    def sudo(self):
        return self

    def write(self, vals):
        self.writes.append(dict(vals))
        for key, value in vals.items():
            setattr(self, key, value)
        return True


class FakeEnv:
    def __init__(self, user=None, company_id=1):
        self.user = user or FakeUser(groups=(GROUP_SYSTEM,), uid=2)
        self.company = FakeGroup(company_id)
        self.models = {}
        self.params = FakeParams()
        self.groups = {GROUP_RATU: FakeGroup(11)}
        self.qr = None

    def __getitem__(self, name):
        if name not in self.models:
            self.models[name] = FakeModel(self, name)
        return self.models[name]

    def get(self, name):
        return self.models.get(name)

    def ref(self, xmlid, raise_if_not_found=True):
        return self.groups.get(xmlid)


class FakeQR:
    def __init__(self):
        self.ensure_calls = []
        self.revoke_calls = []

    def sudo(self):
        return self

    def _ensure_role_qr(self, records):
        self.ensure_calls.append(records)

    def _revoke_role_qr(self, records):
        self.revoke_calls.append(records)


class FakeMembershipMixin:
    """Perilaku recordset Odoo yang dipakai method model (tanpa DB)."""

    def sudo(self):
        return self

    def ensure_one(self):
        return self

    def write(self, vals):
        self.writes.append(dict(vals))
        for key, value in vals.items():
            setattr(self, key, value)
        return True

    def search_count(self, domain=None):
        return 0

    def __iter__(self):
        return iter([self])

    def __bool__(self):
        return True


# -------------------------------------------------------------- test harness
class MembershipActivationStaticTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._saved = _install_odoo_stub()
        spec = importlib.util.spec_from_file_location(
            '_namlah_membership_static_under_test', MODEL_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.Model = module.XNamlahMembershipActivation
        cls.AccessError = module.AccessError

    @classmethod
    def tearDownClass(cls):
        _restore_modules(cls._saved)
        super().tearDownClass()

    def _membership(self, env, model_cls=None, **overrides):
        base = dict(
            id=1, env=env, _fields=dict(MEMBERSHIP_FIELDS),
            x_kind='semut', x_status='pending', x_active=False,
            x_semut_id='SMT-STATIC-01', x_partner_id=None, x_user_id=None,
            x_koloni_partner_id=None, x_koloni_code='koloni_static',
            x_role_code='member', x_fee_mode='free', x_fee_amount=0.0,
            x_fee_product_id=None, x_course_required=False, x_course_code='',
            x_course_completed=False, x_approval_mode='none',
            x_approved_by_id=None, x_approved_at=None, x_decision_note='',
            x_department_id=None, x_template_id=None, x_employee_id=None,
            x_valid_until=None, x_renewal_state='valid',
            x_last_reminder_at=None, x_reminder_count=0, x_next_reminder_at=None,
            x_semut_id_confirmed_at=None, x_role_id_confirmed_at=None,
        )
        base.update(overrides)
        cls = type('FakeMembershipRecord', (model_cls or self.Model, FakeMembershipMixin), {})
        rec = cls.__new__(cls)
        rec.__dict__.update(base)
        rec.writes = []
        return rec

    def _course_env(self, env, completed=False):
        channel = FakeTarget(env, {'id': 7}, {'id', 'name'})
        env['slide.channel'].search = lambda domain=None, limit=None, **kw: channel
        env['slide.channel.partner'].search = (
            lambda domain=None, limit=None, **kw: (
                [FakeTarget(env, {'id': 8}, {'id'})] if completed else []))

    def test_gates_status_fee_course_approval_and_activate(self):
        env = FakeEnv()
        partner = FakeTarget(env, {'id': 31}, PARTNER_FIELDS)
        env['account.move']._namlah_analytic_distribution = (
            lambda code: {'42': 100.0} if code == 'koloni_static' else {})
        self._course_env(env, completed=False)
        rec = self._membership(
            env, x_partner_id=partner, x_fee_mode='paid', x_fee_amount=100.0,
            x_course_required=True, x_course_code='Onboarding Wajib Semut Ratu',
            x_approval_mode='admin')

        gates = self.Model._gates_status(rec)
        self.assertEqual(set(gates), {'fee', 'course', 'approval', 'ready'})
        self.assertFalse(gates['fee'])       # belum ada invoice lunas
        self.assertFalse(gates['course'])    # member_status bukan completed
        self.assertFalse(gates['approval'])
        self.assertFalse(gates['ready'])
        self.assertFalse(self.Model.action_activate(rec))

        line = types.SimpleNamespace(analytic_distribution={'42': 100.0},
                                     price_subtotal=150.0)
        invoice = types.SimpleNamespace(
            id=5, company_id=FakeGroup(1), payment_state='paid', amount_residual=0.0,
            invoice_line_ids=[line])
        env['account.move'].search = lambda domain=None, limit=None, **kw: [invoice]
        self.assertTrue(self.Model._gates_status(rec)['fee'])

        # Satu ledger: invoice company lain TIDAK boleh melunasi gate.
        invoice.company_id = FakeGroup(2)
        self.assertFalse(self.Model._gates_status(rec)['fee'])
        invoice.company_id = FakeGroup(1)

        self._course_env(env, completed=True)
        rec.x_approved_by_id = 2
        rec.x_approved_at = datetime.now()
        gates = self.Model._gates_status(rec)
        self.assertTrue(gates['fee'] and gates['course'] and gates['approval'])
        self.assertTrue(gates['ready'])

        self.assertTrue(self.Model.action_activate(rec))
        self.assertEqual(rec.x_status, 'active')
        self.assertTrue(rec.x_course_completed)
        writes = len(rec.writes)
        self.assertTrue(self.Model.action_activate(rec))  # idempoten
        self.assertEqual(len(rec.writes), writes)

    def test_koloni_approval_effects_and_idempotence(self):
        env = FakeEnv()
        user = env.user
        partner = FakeTarget(env, {'id': 31, 'x_namlah_role_code': 'member',
                                   'x_namlah_koloni_code': False}, PARTNER_FIELDS)
        partner.user_ids = FakeRecordSet([user])
        department = FakeTarget(env, {
            'id': 9, 'x_namlah_koloni_code': 'koloni_baru',
            'x_namlah_status': 'draft', 'active': False,
        }, DEPARTMENT_FIELDS)
        employee = FakeTarget(env, {
            'id': 12, 'x_namlah_role_code': 'member',
            'x_namlah_semut_id': 'SMT-STATIC-01',
        }, EMPLOYEE_FIELDS)
        env['hr.employee'].search = lambda domain=None, limit=None, **kw: employee
        env['res.partner']._namlah_ensure_analytic_for_code = (
            lambda code, partner=None: FakeTarget(env, {'id': 99}, {'id'}))
        qr = FakeQR()
        env.qr = qr
        env.get = lambda name: qr if name == 'x_namlah.qr' else None

        rec = self._membership(
            env, x_kind='koloni', x_approval_mode='admin',
            x_koloni_code='koloni_baru', x_partner_id=partner,
            x_user_id=user, x_department_id=department,
            x_valid_until='2027-01-01')

        self.assertTrue(self.Model.action_approve(rec, note='disetujui admin'))
        self.assertEqual(rec.x_decision_note, 'disetujui admin')
        self.assertEqual(rec.x_approved_by_id, user.id)
        self.assertIsNotNone(rec.x_approved_at)
        self.assertEqual(department.x_namlah_status, 'active')
        self.assertTrue(department.active)
        self.assertEqual(department.x_namlah_analytic_account_id, 99)
        self.assertEqual(partner.x_namlah_role_code, 'ratu')
        self.assertEqual(employee.x_namlah_role_code, 'ratu')
        self.assertEqual(employee.x_membership_id, rec.id)
        self.assertEqual(employee.x_role_valid_until, '2027-01-01')
        self.assertEqual(rec.x_status, 'active')  # approval memenuhi gate → aktif
        self.assertEqual(len(qr.ensure_calls), 1)

        self.assertTrue(self.Model.action_approve(rec))
        self.assertEqual(len(qr.ensure_calls), 1)  # idempoten

        # Ratu tanpa grup admin TIDAK boleh menyetujui koloni (mode='admin').
        ratu = FakeUser(groups=(GROUP_RATU,), uid=3, partner=partner)
        other_env = FakeEnv(user=ratu)
        other_env.get = lambda name: None
        other_rec = self._membership(
            other_env, x_kind='koloni', x_approval_mode='admin',
            x_koloni_code='koloni_baru', x_partner_id=partner)
        with self.assertRaises(self.AccessError):
            self.Model.action_approve(other_rec)

    def test_cron_reminder_best_effort_and_idempotent(self):
        calls = []
        restore = _install_senders(calls)
        self.addCleanup(restore)
        env = FakeEnv()
        partner = FakeTarget(env, {'id': 31}, PARTNER_FIELDS)
        rec = self._membership(env, x_partner_id=partner, x_valid_until='2026-12-31')

        class FakeMembershipModel(self.Model):
            def __init__(self, env, records):
                self.env = env
                self._fields = dict(MEMBERSHIP_FIELDS)
                self.records = records

            def sudo(self):
                return self

            def search(self, domain=None, limit=None, **kw):
                now = datetime.now()
                return [item for item in self.records
                        if not item.x_next_reminder_at
                        or item.x_next_reminder_at <= now]

        model = FakeMembershipModel(env, [rec])
        self.assertEqual(self.Model.cron_membership_reminder(model), 2)
        self.assertEqual(len(calls), 2)
        self.assertEqual(rec.x_reminder_count, 1)
        self.assertIsNotNone(rec.x_last_reminder_at)
        self.assertGreater(rec.x_next_reminder_at, datetime.now())
        self.assertIn('wa', [call[0] for call in calls])
        self.assertIn('tg', [call[0] for call in calls])

        # Cron kedua: next_reminder_at sudah di masa depan → tidak mengirim ulang.
        self.assertEqual(self.Model.cron_membership_reminder(model), 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(rec.x_reminder_count, 1)

        # Sender tidak terpasang pun cron tetap sukses (try/except ImportError).
        restore()
        for key in ('odoo.addons.namlah_whatsapp.services.whatsapp_sender',
                    'odoo.addons.namlah_telegram.services.telegram_sender'):
            sys.modules.pop(key, None)
        rec.x_next_reminder_at = None
        self.assertEqual(self.Model.cron_membership_reminder(model), 0)
        self.assertEqual(rec.x_reminder_count, 2)

    def test_renewal_state_expiry_revokes_role(self):
        env = FakeEnv()
        partner = FakeTarget(env, {
            'id': 31, 'x_namlah_role_code': 'ratu',
            'x_namlah_partner_kind': 'ratu',
        }, PARTNER_FIELDS)
        partner.user_ids = FakeRecordSet([env.user])
        env['hr.employee'].search = lambda domain=None, limit=None, **kw: []
        qr = FakeQR()
        env.get = lambda name: qr if name == 'x_namlah.qr' else None
        rec = self._membership(
            env, x_kind='koloni', x_status='active', x_partner_id=partner,
            x_koloni_code='koloni_baru', x_valid_until='2026-01-01',
            x_renewal_state='valid')

        class Model(self.Model):
            def __init__(self, env, records):
                self.env = env
                self._fields = dict(MEMBERSHIP_FIELDS)
                self.records = records

            def sudo(self):
                return self

            def search(self, domain=None, limit=None, **kw):
                return self.records

        model = types.SimpleNamespace(env=env, _fields=dict(MEMBERSHIP_FIELDS))
        self.assertEqual(self.Model._renewal_state_of(model, rec, date(2026, 2, 1)), 'expired')
        self.assertEqual(self.Model._renewal_state_of(model, rec, date(2025, 12, 15)), 'due')
        changed = self.Model.cron_membership_renewal_state(Model(env, [rec]))
        self.assertGreaterEqual(changed, 1)
        self.assertEqual(rec.x_renewal_state, 'expired')
        self.assertFalse(rec.x_active)
        self.assertEqual(partner.x_namlah_role_code, 'member')
        self.assertEqual(len(qr.revoke_calls), 1)

    def test_acl_membership_scope_tanpa_company_ids(self):
        acl = ACL_PATH.read_text(encoding='utf-8')
        self.assertIn('namlah_membership_koloni_restriction', acl)
        self.assertIn('user.x_namlah_membership_acl_domain()', acl)
        self.assertNotIn('company_ids', acl)

    def test_model_punya_helper_scope_acl(self):
        source = MODEL_PATH.read_text(encoding='utf-8')
        self.assertIn('class ResUsersNamlahMembership(models.Model)', source)
        self.assertIn('def x_namlah_membership_acl_domain(self)', source)

    def test_template_flags_membership_dan_department_jadi_gate(self):
        class Template:
            _fields = {
                'x_membership_required': None,
                'x_creates_department': None,
            }
            x_membership_required = False
            x_creates_department = True

        cfg = self.Model._config_for(self.Model, template=Template())
        self.assertFalse(cfg['membership_required'])
        self.assertTrue(cfg['creates_department'])

        override = self.Model._config_for(
            self.Model, template=Template(),
            vals={'x_membership_required': True, 'x_creates_department': False})
        self.assertTrue(override['membership_required'])
        self.assertFalse(override['creates_department'])

        source = MODEL_PATH.read_text(encoding='utf-8')
        self.assertIn("if not config['membership_required']:", source)
        self.assertIn("config['creates_department']", source)

    def test_request_payload_pending_tidak_mengaktifkan_flag(self):
        """D3: status pending wajib x_active=False sampai gate terpenuhi."""
        env = FakeEnv()
        model = types.SimpleNamespace(env=env, _fields=dict(MEMBERSHIP_FIELDS))
        cfg = self.Model._config_for(model, vals={})
        payload = self.Model._request_payload(
            model, {'x_semut_id': 'SMT-STATIC-01'}, 'semut', cfg)
        self.assertEqual(payload['x_status'], 'pending')
        self.assertFalse(payload['x_active'])
        self.assertNotIn('group_namlah_member', payload)

        source = MODEL_PATH.read_text(encoding='utf-8')
        self.assertIn("'x_status': 'pending',", source)
        self.assertIn("'x_active': False,", source)

    def test_revoke_role_access_memutuskan_tautan_employee(self):
        env = FakeEnv()
        partner = FakeTarget(env, {'id': 31, 'x_namlah_role_code': 'ratu'}, PARTNER_FIELDS)
        partner.user_ids = FakeRecordSet([env.user])
        employee = FakeTarget(env, {
            'id': 12, 'x_namlah_semut_id': 'SMT-STATIC-01',
            'x_membership_id': 1, 'x_role_valid_until': '2027-01-01',
        }, EMPLOYEE_FIELDS)
        env['hr.employee'].search = lambda domain=None, limit=None, **kw: [employee]
        rec = self._membership(env, x_kind='semut', x_status='active',
                               x_semut_id='SMT-STATIC-01')
        self.assertTrue(self.Model._revoke_role_access(rec))
        self.assertFalse(employee.x_membership_id)
        self.assertFalse(employee.x_role_valid_until)

    # -------------------------------------------------- ADR-002 D2/D3/D5 guard
    def test_approve_urutan_activate_lalu_koloni_dan_guard_active(self):
        """AST: efek koloni hanya setelah action_activate & status active."""
        source = MODEL_PATH.read_text(encoding='utf-8')
        tree = ast.parse(source)
        approve = _method_node(tree, 'XNamlahMembershipActivation', 'action_approve')
        names = _call_names(approve)
        self.assertIn('action_activate', names)
        self.assertIn('_activate_koloni', names)
        self.assertLess(names.index('action_activate'), names.index('_activate_koloni'))

        calls = [
            node for node in ast.walk(approve)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == '_activate_koloni'
        ]
        self.assertEqual(len(calls), 1)
        guards = [
            _source_of(source, node.test)
            for node in ast.walk(approve) if isinstance(node, ast.If)
            and any(child is calls[0] for child in ast.walk(node))
        ]
        self.assertTrue(guards)
        self.assertTrue(any(
            "'active'" in guard and 'x_active' in guard for guard in guards), guards)

        # Pertahanan kedua: helper sendiri menolak status bukan active.
        helper = _method_node(tree, 'XNamlahMembershipActivation', '_activate_koloni')
        helper_guards = [
            _source_of(source, node.test) for node in ast.walk(helper)
            if isinstance(node, ast.If)]
        self.assertTrue(any(
            "'active'" in guard and 'x_active' in guard
            for guard in helper_guards), helper_guards)

    def test_koloni_approval_gate_gagal_tanpa_efek_istimewa(self):
        """D3/D5: fee belum lunas → department/grup/role tidak berubah."""
        env = FakeEnv()
        user = env.user
        partner = FakeTarget(env, {'id': 31, 'x_namlah_role_code': 'member',
                                   'x_namlah_koloni_code': False}, PARTNER_FIELDS)
        partner.user_ids = FakeRecordSet([user])
        department = FakeTarget(env, {
            'id': 9, 'x_namlah_koloni_code': 'koloni_gagal',
            'x_namlah_status': 'draft', 'active': False,
        }, DEPARTMENT_FIELDS)
        employee = FakeTarget(env, {
            'id': 12, 'x_namlah_role_code': 'member',
            'x_namlah_semut_id': 'SMT-STATIC-GAGAL', 'x_membership_id': False,
        }, EMPLOYEE_FIELDS)
        env['hr.employee'].search = lambda domain=None, limit=None, **kw: employee
        env['res.partner']._namlah_ensure_analytic_for_code = (
            lambda code, partner=None: FakeTarget(env, {'id': 99}, {'id'}))
        # Analytic ada, tetapi tidak ada invoice posted+paid → fee gate gagal.
        env['account.move']._namlah_analytic_distribution = (
            lambda code: {'42': 100.0})
        qr = FakeQR()
        env.qr = qr
        env.get = lambda name: qr if name == 'x_namlah.qr' else None

        rec = self._membership(
            env, x_kind='koloni', x_approval_mode='admin',
            x_fee_mode='paid', x_fee_amount=100.0,
            x_koloni_code='koloni_gagal', x_semut_id='SMT-STATIC-GAGAL',
            x_partner_id=partner, x_user_id=user, x_department_id=department,
            x_valid_until='2027-01-01')

        self.assertTrue(self.Model.action_approve(rec, note='disetujui belum lunas'))
        self.assertEqual(rec.x_approved_by_id, user.id)
        self.assertEqual(rec.x_status, 'pending')
        self.assertFalse(rec.x_active)
        self.assertEqual(department.x_namlah_status, 'draft')
        self.assertFalse(department.active)
        self.assertEqual(partner.x_namlah_role_code, 'member')
        self.assertEqual(employee.x_namlah_role_code, 'member')
        self.assertFalse(employee.x_membership_id)
        self.assertNotIn(GROUP_USER, user.groups)
        self.assertNotIn(GROUP_RATU, user.groups)
        self.assertEqual(len(qr.ensure_calls), 0)

        # Guard langsung helper juga menolak membership pending.
        self.assertFalse(self.Model._activate_koloni(rec))
        self.assertFalse(department.active)

        # Approval kedua (idempoten) juga tidak boleh menyisipkan efek koloni.
        self.assertTrue(self.Model.action_approve(rec))
        self.assertEqual(rec.x_status, 'pending')
        self.assertFalse(department.active)
        self.assertFalse(employee.x_membership_id)

    def test_renew_dan_cron_tidak_mengaktifkan_pending(self):
        """D3: renewal state / cron bukan jalur aktivasi membership."""
        source = MODEL_PATH.read_text(encoding='utf-8')
        tree = ast.parse(source)
        renew = _method_node(tree, 'XNamlahMembershipActivation', 'action_renew')
        cron = _method_node(
            tree, 'XNamlahMembershipActivation', 'cron_membership_renewal_state')
        renew_src = _source_of(source, renew)
        cron_src = _source_of(source, cron)
        self.assertIn('action_activate()', renew_src)
        self.assertNotIn("'x_status':", renew_src)
        self.assertNotIn("'x_active': True", renew_src)
        self.assertNotIn("'x_active': True", cron_src)

        env = FakeEnv()
        env['account.move']._namlah_analytic_distribution = (
            lambda code: {'42': 100.0})
        pending = self._membership(
            env, x_fee_mode='paid', x_fee_amount=100.0,
            x_status='pending', x_active=False, x_valid_until='2027-12-31')

        self.assertTrue(self.Model.action_renew(pending))
        self.assertEqual(pending.x_status, 'pending')
        self.assertFalse(pending.x_active)
        for write in pending.writes:
            self.assertNotIn('x_status', write)
            self.assertTrue(write.get('x_active') is not True)

        # Cron tidak boleh menyalakan x_active pada pending yang inkonsisten.
        pending.x_active = True
        pending.x_renewal_state = 'expired'
        expired = self._membership(
            env, id=2, x_status='active', x_active=False,
            x_renewal_state='expired', x_valid_until='2026-01-01')

        class Model(self.Model):
            def __init__(self, env, records):
                self.env = env
                self._fields = dict(MEMBERSHIP_FIELDS)
                self.records = records

            def sudo(self):
                return self

            def search(self, domain=None, limit=None, **kw):
                return self.records

        changed = self.Model.cron_membership_renewal_state(
            Model(env, [pending, expired]))
        self.assertGreaterEqual(changed, 1)
        self.assertFalse(pending.x_active)
        self.assertFalse(expired.x_active)
        for rec in (pending, expired):
            for write in rec.writes:
                self.assertNotIn('x_status', write)
                self.assertTrue(write.get('x_active') is not True)

    def test_renew_aktifkan_pending_hanya_lewat_gate(self):
        """Gate terpenuhi → action_activate yang mengaktifkan, bukan write lain."""
        env = FakeEnv()
        ready = self._membership(env)
        self.assertTrue(self.Model.action_renew(ready))
        self.assertEqual(ready.x_status, 'active')
        self.assertTrue(ready.x_active)
        for write in ready.writes:
            if write.get('x_status') == 'active':
                self.assertTrue(write.get('x_active'))

        # Setelah expired, perpanjangan mengaktifkan ulang lewat jalur yang sama.
        lapsed = self._membership(
            env, id=3, x_status='active', x_active=False,
            x_valid_until='2026-01-01', x_renewal_state='expired')
        self.assertTrue(self.Model.action_renew(lapsed))
        self.assertEqual(lapsed.x_status, 'active')
        self.assertTrue(lapsed.x_active)
        self.assertEqual(lapsed.x_renewal_state, 'valid')

    def test_helper_active_menolak_status_non_active_dan_expired(self):
        env = FakeEnv()
        rec = self._membership(env, x_status='active', x_active=True)
        self.assertTrue(self.Model._namlah_is_active(rec))
        self.assertFalse(self.Model._namlah_is_active(
            rec, self._membership(env, x_status='pending')))
        self.assertFalse(self.Model._namlah_is_active(
            rec, self._membership(env, x_status='blocked', x_active=True)))
        self.assertFalse(self.Model._namlah_is_active(
            rec, self._membership(env, x_valid_until='2026-01-01')))


if __name__ == '__main__':
    unittest.main()
