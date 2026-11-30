"""Uji QR Role ID (ADR-002 D7 / §11.3) — tanpa DB Odoo live.

Dua lapis uji:
1. Unit murni untuk normalisasi kunci, gate membership, tabel idempotensi
   `_ensure_role_qr`, dan privacy payload. Model dimuat dari file dengan stub
   `odoo` bila Odoo tidak tersedia (mis. dijalankan dengan `python -m unittest`).
2. Pemeriksaan statis kabel controller/manifest supaya perubahan tidak hilang.
"""
import importlib.util
import inspect
import json
import sys
import types
import unittest
from datetime import date, timedelta
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_MODEL_PATH = _ROOT / 'models' / 'x_namlah_qr.py'


def _install_odoo_stubs():
    """Stub minimal hanya bila modul `odoo` tidak tersedia."""
    if 'odoo' in sys.modules:
        return

    odoo = types.ModuleType('odoo')
    odoo.__path__ = []
    odoo._ = lambda text, *args, **kwargs: text

    api = types.ModuleType('odoo.api')

    def _decorator(*args, **kwargs):
        # `@api.model` tanpa argumen: args[0] sudah berupa fungsi.
        if len(args) == 1 and callable(args[0]) and not kwargs:
            return args[0]

        def wrap(fn):
            return fn
        return wrap

    api.model = _decorator
    api.model_create_multi = _decorator
    api.constrains = _decorator

    fields_mod = types.ModuleType('odoo.fields')

    class _Field:
        def __init__(self, *args, **kwargs):
            pass

    for name in ('Char', 'Many2one', 'Reference', 'Selection', 'Text', 'Binary',
                 'Integer', 'Datetime', 'One2many', 'Boolean'):
        setattr(fields_mod, name, _Field)

    models_mod = types.ModuleType('odoo.models')

    class _Model:
        pass

    models_mod.Model = _Model
    models_mod.Constraint = _Field

    exceptions_mod = types.ModuleType('odoo.exceptions')

    class ValidationError(Exception):
        pass

    exceptions_mod.ValidationError = ValidationError

    odoo.api = api
    odoo.fields = fields_mod
    odoo.models = models_mod
    odoo.exceptions = exceptions_mod
    sys.modules.update({
        'odoo': odoo,
        'odoo.api': api,
        'odoo.fields': fields_mod,
        'odoo.models': models_mod,
        'odoo.exceptions': exceptions_mod,
    })


def _load_model():
    _install_odoo_stubs()
    real_odoo = 'odoo.models' in sys.modules and getattr(sys.modules['odoo.models'], 'Model', object) is not object
    if real_odoo:
        # Running under real Odoo: import through addon package to satisfy
        # Odoo 20's model module-name assertion.
        try:
            from odoo.addons.namlah_qr.models.x_namlah_qr import XNamlahQr  # type: ignore
            return types.SimpleNamespace(
                normalize_identity_key=XNamlahQr.normalize_identity_key,
                role_identity_key=XNamlahQr.role_identity_key,
                membership_role_access=XNamlahQr.membership_role_access,
                _ensure_role_qr=XNamlahQr._ensure_role_qr,
                role_qr_snapshot=XNamlahQr.role_qr_snapshot,
                _qr_role_snapshot=XNamlahQr._qr_role_snapshot,
                XNamlahQr=XNamlahQr,
            )
        except Exception:
            pass
    spec = importlib.util.spec_from_file_location('_namlah_qr_role_test', _MODEL_PATH)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except AssertionError:
        if real_odoo:
            # Fallback: load source and extract class without Odoo model metaclass registration.
            # Use the already-loaded model if available.
            try:
                from odoo.addons.namlah_qr.models import x_namlah_qr as _m  # type: ignore
                cls = _m.XNamlahQr
                return types.SimpleNamespace(
                    normalize_identity_key=cls.normalize_identity_key,
                    role_identity_key=cls.role_identity_key,
                    membership_role_access=cls.membership_role_access,
                    _ensure_role_qr=cls._ensure_role_qr,
                    role_qr_snapshot=cls.role_qr_snapshot,
                    _qr_role_snapshot=cls._qr_role_snapshot,
                    XNamlahQr=cls,
                )
            except Exception:
                raise unittest.SkipTest("namlah_qr role model unavailable under Odoo test loader")
        raise
    return module


MODEL = _load_model()
FORBIDDEN_ROLE_KEYS = (
    'semutId', 'ownerSemutId', 'partnerId', 'ownerPartnerId', 'nama',
    'namaSapaan', 'phone', 'email', 'address', 'avatar', 'subscription',
    'wallet', 'transactions',
)


class FakeRecord:
    """Recordset minimal: hanya field yang disebut yang dianggap ada."""

    def __init__(self, **values):
        self._fields = set(values)
        for key, value in values.items():
            setattr(self, key, value)
        self.id = values.get('id', 1)


def _active_membership(**overrides):
    values = {
        'id': 7,
        'x_status': 'active',
        'x_active': True,
        'x_renewal_state': 'valid',
        'x_valid_until': None,
        'x_role_code': 'ratu',
        'x_koloni_code': 'IDX-JKT',
        'x_partner_id': FakeRecord(id=42),
    }
    values.update(overrides)
    return FakeRecord(**values)


def _role_qr(membership, **overrides):
    values = {
        'id': 11,
        'x_code': 'abcd1234ef',
        'x_identity_type': 'role',
        'x_kind': 'identity_role',
        'x_identity_key': 'RATU@IDX-JKT',
        'x_role_code': 'RATU',
        'x_membership_id': membership,
        'x_status': 'active',
        # Data pribadi sengaja "dibiarkan" di record untuk menguji payload.
        'x_semut_id': 'SMT-BUDI-1234',
        'x_owner_semut_id': 'SMT-BUDI-1234',
    }
    values.update(overrides)
    return FakeRecord(**values)


def _source(relative_path):
    return (_ROOT / relative_path).read_text(encoding='utf-8')


class NormalizeRoleKeyTest(unittest.TestCase):

    def test_role_key_uppercase_and_spaces(self):
        normalize = MODEL.normalize_identity_key
        self.assertEqual(normalize('ratu@idx', 'role'), 'RATU@IDX')
        self.assertEqual(normalize('  ratu @ idx-jkt  ', 'role'), 'RATU@IDX-JKT')

    def test_role_key_malformed_rejected(self):
        normalize = MODEL.normalize_identity_key
        for value in ('', 'ratu', 'ratu@', '@idx', 'ratu@@idx', 'ratu@id x'):
            with self.subTest(value=value):
                self.assertEqual(normalize(value, 'role'), '')

    def test_role_identity_key_from_membership(self):
        self.assertEqual(MODEL.role_identity_key('ratu', 'idx-jkt'), 'RATU@IDX-JKT')
        self.assertEqual(MODEL.role_identity_key('', 'IDX'), '')
        self.assertEqual(MODEL.role_identity_key('ratu', ''), '')

    def test_existing_identity_types_unchanged(self):
        normalize = MODEL.normalize_identity_key
        self.assertEqual(normalize(' smt-budi-1234 ', 'semut'), 'SMT-BUDI-1234')
        self.assertEqual(normalize('abc', 'serial'), 'ABC')
        self.assertEqual(normalize('', 'product', fallback_id=9), 'product:9')


class MembershipRoleAccessTest(unittest.TestCase):

    def test_active_membership_allowed(self):
        allowed, reason = MODEL.membership_role_access(_active_membership())
        self.assertTrue(allowed)
        self.assertEqual(reason, 'active')

    def test_status_and_renewal_gate(self):
        cases = (
            ({'x_status': 'pending'}, 'membership_inactive'),
            ({'x_status': 'blocked'}, 'membership_inactive'),
            ({'x_active': False}, 'membership_inactive'),
            ({'x_renewal_state': 'expired'}, 'membership_expired'),
        )
        for overrides, expected in cases:
            with self.subTest(overrides=overrides):
                allowed, reason = MODEL.membership_role_access(_active_membership(**overrides))
                self.assertFalse(allowed)
                self.assertEqual(reason, expected)

    def test_valid_until_gate(self):
        past = (date.today() - timedelta(days=1)).isoformat()
        future = (date.today() + timedelta(days=1)).isoformat()
        self.assertEqual(
            MODEL.membership_role_access(_active_membership(x_valid_until=past))[1],
            'membership_validity_ended')
        self.assertTrue(MODEL.membership_role_access(
            _active_membership(x_valid_until=future))[0])
        self.assertTrue(MODEL.membership_role_access(
            _active_membership(x_valid_until=date.today()))[0])

    def test_missing_membership_denied(self):
        self.assertEqual(MODEL.membership_role_access(None)[1], 'membership_missing')


class EnsureRoleQrTest(unittest.TestCase):

    def test_decision_table_idempotent(self):
        existing = object()
        resolved = object()
        revoked = object()
        self.assertEqual(
            MODEL.role_qr_decision(existing, None, revoked, 'RATU@IDX'),
            ('existing', existing))
        self.assertEqual(
            MODEL.role_qr_decision(None, resolved, None, 'RATU@IDX'),
            ('existing', resolved))
        self.assertEqual(
            MODEL.role_qr_decision(None, None, revoked, 'RATU@IDX')[0], 'blocked')
        self.assertEqual(
            MODEL.role_qr_decision(None, None, None, 'RATU@IDX')[0], 'create')
        self.assertEqual(
            MODEL.role_qr_decision(None, None, None, '')[0], 'blocked')

    def test_ensure_role_qr_wiring(self):
        source = inspect.getsource(MODEL.XNamlahQr._ensure_role_qr)
        self.assertIn('membership_role_access', source)
        self.assertIn("resolve_identity('role', key)", source)
        self.assertIn('role_qr_decision', source)
        self.assertIn("'x_status': 'active'", source)
        self.assertIn("x_membership_id', '=', membership.id", source)
        # QR role tidak menyimpan data pribadi saat dibuat.
        self.assertNotIn('x_semut_id', source)
        self.assertNotIn('x_partner_id', source)

    def test_sync_keeps_explicit_key(self):
        source = inspect.getsource(MODEL.XNamlahQr._sync_identity_ref)
        self.assertIn("identity_type == 'role'", source)
        self.assertIn("'x_identity_key' not in source", source)
        self.assertIn("x_namlah.membership,{membership.id}", source)


class RolePayloadPrivacyTest(unittest.TestCase):

    def test_public_payload_is_minimal_and_private_free(self):
        membership = _active_membership()
        rec = _role_qr(membership)
        payload = MODEL.role_payload(rec, membership, tier='public')
        self.assertEqual(payload['roleCode'], 'RATU')
        self.assertEqual(payload['koloniCode'], 'IDX-JKT')
        self.assertEqual(payload['identityKey'], 'RATU@IDX-JKT')
        self.assertTrue(payload['accessActive'])
        self.assertFalse(payload['detailAccess'])
        self.assertNotIn('membershipId', payload)
        for key in FORBIDDEN_ROLE_KEYS:
            self.assertNotIn(key, payload)
        self.assertNotIn('SMT-BUDI-1234', json.dumps(payload, ensure_ascii=False))

    def test_no_personal_data_at_any_tier(self):
        membership = _active_membership()
        rec = _role_qr(membership)
        for tier in ('public', 'other_colony', 'same_colony', 'owner', 'ops', 'admin'):
            with self.subTest(tier=tier):
                payload = MODEL.role_payload(rec, membership, tier=tier)
                for key in FORBIDDEN_ROLE_KEYS:
                    self.assertNotIn(key, payload)
                self.assertNotIn('SMT-BUDI-1234', json.dumps(payload, ensure_ascii=False))

    def test_detail_only_for_privileged_tiers(self):
        membership = _active_membership()
        rec = _role_qr(membership)
        for tier in ('public', 'same_colony'):
            self.assertFalse(MODEL.role_payload(rec, membership, tier=tier)['detailAccess'])
        for tier in ('owner', 'ops', 'admin'):
            payload = MODEL.role_payload(rec, membership, tier=tier)
            self.assertTrue(payload['detailAccess'])
            self.assertEqual(payload['membershipId'], 7)

    def test_inactive_membership_never_gets_detail(self):
        membership = _active_membership(x_renewal_state='expired')
        rec = _role_qr(membership)
        for tier in ('public', 'owner', 'ops', 'admin'):
            with self.subTest(tier=tier):
                payload = MODEL.role_payload(rec, membership, tier=tier)
                self.assertFalse(payload['accessActive'])
                self.assertFalse(payload['detailAccess'])
                self.assertNotIn('membershipId', payload)
                self.assertTrue(payload['accessMessage'])


class ControllerWiringTest(unittest.TestCase):

    def test_manifest_version_and_role_description(self):
        manifest = _source('__manifest__.py')
        self.assertIn("'version': '20.0.1.4.0'", manifest)
        self.assertIn("identity_type='role'", manifest)

    def test_model_schema_role(self):
        model_src = _source('models/x_namlah_qr.py')
        self.assertIn("('role', 'Role ID')", model_src)
        self.assertIn("x_role_code = fields.Char", model_src)
        self.assertIn("x_membership_id = fields.Many2one('x_namlah.membership'", model_src)
        self.assertIn("('x_namlah.membership', 'Membership')", model_src)
        self.assertIn("('identity_role', 'Role ID (Akses)')", model_src)
        # Constraint unik Existing tetap satu, tidak diduplikasi.
        self.assertEqual(model_src.count("'unique(x_identity_type, x_identity_key)'"), 1)

    def test_admin_role_validation(self):
        admin = _source('controllers/qr_admin.py')
        self.assertIn("'semut', 'product', 'serial', 'activity', 'custom', 'role'", admin)
        self.assertIn("'membershipId'", admin)
        self.assertIn('role_identity_key(role_code, koloni_code)', admin)
        self.assertIn('if not actor or not is_admin(actor):', admin)
        self.assertIn('QR role tidak menyediakan transaksi pribadi', admin)

    def test_resolve_downgrades_inactive_role(self):
        resolve = _source('controllers/qr_resolve.py')
        self.assertIn('is_role_qr(rec)', resolve)
        self.assertIn('role_inactive', resolve)
        self.assertIn("tier = 'public'", resolve)
        self.assertIn("'accessActive': not role_inactive", resolve)
        self.assertIn("_actions(actor, tier, role_inactive=role_inactive)", resolve)

    def test_landing_role_and_no_transactions(self):
        landing = _source('controllers/q_landing.py')
        self.assertIn('def _render_role(self, rec):', landing)
        self.assertIn('AKSES TIDAK AKTIF', landing)
        self.assertIn('if is_role_qr(rec) or not can_view_transactions(tier):', landing)

    def test_identity_shared_privacy_gate(self):
        shared = _source('controllers/identity_shared.py')
        self.assertIn('if is_role_qr(rec):', shared)
        self.assertIn('role_payload(rec, field(rec, \'x_membership_id\', False)', shared)
        self.assertIn('for private_key in _ROLE_PRIVATE_KEYS:', shared)
        self.assertIn('membership_role_access', shared)
        self.assertIn("'ownerSemutId': ''", shared)


if __name__ == '__main__':
    unittest.main()
