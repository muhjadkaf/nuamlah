"""Test unit STATIS — tanpa Odoo live / DB.

`odoo` disubstitusi modul stub hanya saat test berjalan, lalu dipulihkan.
Method model dipanggil sebagai unbound method dengan objek/env palsu, jadi
`_gates_status`, approval koloni, dan cron reminder diuji tanpa install modul.
"""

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
                   'partner_id'}

GROUP_SYSTEM = 'base.group_system'
GROUP_ADMIN = 'namlah_security.group_namlah_admin'
GROUP_RATU = 'namlah_security.group_namlah_ratu'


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
            x_kind='semut', x_status='pending', x_active=True,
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
            x_user_id=user, x_department_id=department)

        self.assertTrue(self.Model.action_approve(rec, note='disetujui admin'))
        self.assertEqual(rec.x_decision_note, 'disetujui admin')
        self.assertEqual(rec.x_approved_by_id, user.id)
        self.assertIsNotNone(rec.x_approved_at)
        self.assertEqual(department.x_namlah_status, 'active')
        self.assertTrue(department.active)
        self.assertEqual(department.x_namlah_analytic_account_id, 99)
        self.assertEqual(partner.x_namlah_role_code, 'ratu')
        self.assertEqual(employee.x_namlah_role_code, 'ratu')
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


if __name__ == '__main__':
    unittest.main()
