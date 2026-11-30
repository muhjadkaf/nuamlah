"""Uji QR Role ID (ADR-002 D7 / §11.3) — tanpa DB Odoo live.

Dua lapis uji:
1. Unit murni untuk normalisasi kunci, gate membership, tabel idempotensi
   `_ensure_role_qr`, dan privacy payload. Model dimuat dari file dengan stub
   `odoo` bila Odoo tidak tersedia (mis. dijalankan dengan `python -m unittest`).
2. Pemeriksaan statis kabel controller/manifest supaya perubahan tidak hilang.
"""
import ast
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


class _EmptyRecordset:
    """Recordset kosong yang truthy=False (cocok untuk uji tanpa DB)."""

    def __bool__(self):
        return False

    def __getitem__(self, _key):
        return self


def _clause_matches(row, clause):
    name, _operator, expected = clause
    actual = getattr(row, name, None)
    if hasattr(actual, 'id'):
        actual = actual.id
    return actual == expected


def _domain_matches(row, domain):
    clauses = [part for part in domain
               if isinstance(part, tuple) and len(part) >= 3]
    if not clauses:
        return True
    if '|' in domain:
        return any(_clause_matches(row, clause) for clause in clauses)
    return all(_clause_matches(row, clause) for clause in clauses)


class _FakeMembershipModel:
    def __init__(self, rows):
        self._rows = list(rows)
        self._fields = {'x_partner_id', 'x_semut_id'}

    def sudo(self):
        return self

    def browse(self, *_args, **_kwargs):
        return _EmptyRecordset()

    def search(self, domain, order=None, limit=None):
        rows = [row for row in self._rows if _domain_matches(row, domain)]
        return rows[:limit] if limit else rows


class _FakeQrModel:
    """Stub minimal untuk menjalankan `_ensure_identity_qr` tanpa ORM/DB."""

    def __init__(self, memberships, existing=None, revoked=False):
        self.env = {'x_namlah.membership': _FakeMembershipModel(memberships)}
        self.created = []
        self._existing = existing or _EmptyRecordset()
        self._revoked = revoked

    def sudo(self):
        return self

    def browse(self, *_args, **_kwargs):
        return _EmptyRecordset()

    def resolve_identity(self, identity_type, key):
        return self._existing

    def search(self, domain, limit=1):
        revoked_domain = any(
            isinstance(part, tuple) and len(part) >= 3
            and part[0] == 'x_status' and part[1] == '=' and part[2] == 'revoked'
            for part in domain)
        revoked_key = any(
            isinstance(part, tuple) and len(part) >= 3
            and part[0] in ('x_identity_type', 'x_identity_key')
            for part in domain)
        if revoked_domain or revoked_key:
            return [object()] if self._revoked else _EmptyRecordset()
        return self._existing

    def _unique_code(self):
        return 'abcd1234ef'

    def create(self, vals):
        self.created.append(vals)
        return FakeRecord(**{
            key: value for key, value in vals.items()
            if isinstance(value, (str, int, bool))
        })


def _semut_partner():
    return FakeRecord(id=42, x_namlah_semut_id='SMT-BUDI-1234')


def _semut_active_writes(relative_path):
    """Dict literal yang menulis x_status='active' untuk QR Semut-ID.

    Return [(function, baris, gate_ada)] supaya tes bisa menolak jalur aktif
    yang tidak melewati `membership_role_access()`.
    """
    source = _source(relative_path)
    tree = ast.parse(source)
    found = []
    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        func_source = ast.get_source_segment(source, func) or ''
        for node in ast.walk(func):
            if not isinstance(node, ast.Dict):
                continue
            values = {
                key.value: value
                for key, value in zip(node.keys, node.values)
                if isinstance(key, ast.Constant) and isinstance(key.value, str)
            }
            status = values.get('x_status')
            if not (isinstance(status, ast.Constant) and status.value == 'active'):
                continue
            is_semut = any(
                isinstance(values.get(name), ast.Constant)
                and values[name].value == marker
                for name, marker in (('x_identity_type', 'semut'),
                                     ('x_kind', 'identity'))
            )
            if is_semut:
                found.append((func.name, node.lineno,
                              'membership_role_access' in func_source))
    return found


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


class EnsureIdentityQrGateTest(unittest.TestCase):
    """Regresi: Semut-ID aktif hanya terbit bila membership aktif."""

    def _ensure(self, fake_model):
        fn = MODEL.XNamlahQr._ensure_identity_qr
        return fn(fake_model, _semut_partner())

    def test_no_membership_returns_empty_without_create(self):
        fake = _FakeQrModel([])
        self.assertFalse(self._ensure(fake))
        self.assertEqual(fake.created, [])

    def test_inactive_membership_returns_empty_without_create(self):
        fake = _FakeQrModel([
            _active_membership(x_status='pending', x_active=False),
            _active_membership(x_renewal_state='expired'),
        ])
        self.assertFalse(self._ensure(fake))
        self.assertEqual(fake.created, [])

    def test_active_membership_creates_bound_qr(self):
        fake = _FakeQrModel([_active_membership()])
        result = self._ensure(fake)
        self.assertTrue(result)
        self.assertEqual(len(fake.created), 1)
        vals = fake.created[0]
        self.assertEqual(vals['x_status'], 'active')
        self.assertEqual(vals['x_identity_type'], 'semut')
        self.assertEqual(vals['x_membership_id'], 7)

    def test_existing_qr_reused_idempotently(self):
        existing = FakeRecord(id=99, x_status='active')
        fake = _FakeQrModel([_active_membership()], existing=existing)
        self.assertEqual(self._ensure(fake).id, 99)
        self.assertEqual(fake.created, [])

    def test_revoked_key_never_reused(self):
        fake = _FakeQrModel([_active_membership()], revoked=True)
        self.assertFalse(self._ensure(fake))
        self.assertEqual(fake.created, [])


class RolePayloadPrivacyTest(unittest.TestCase):

    def test_public_payload_is_minimal_and_private_free(self):
        membership = _active_membership()
        rec = _role_qr(membership)
        payload = MODEL.role_payload(rec, membership, tier='public')
        self.assertEqual(payload['roleCode'], 'RATU')
        self.assertEqual(payload['koloniCode'], 'IDX-JKT')
        self.assertEqual(payload['identityKey'], 'RATU@IDX-JKT')

    def test_role_dan_koloni_hanya_dari_membership(self):
        """Mirror QR lama / identityKey tidak boleh mengganti role aktif."""
        membership = _active_membership()
        stale = _role_qr(
            membership, x_role_code='ADMIN', x_identity_key='ADMIN@OTHER')
        payload = MODEL.role_payload(stale, membership, tier='public')
        self.assertEqual(payload['roleCode'], 'RATU')
        self.assertEqual(payload['koloniCode'], 'IDX-JKT')
        self.assertEqual(payload['identityKey'], 'ADMIN@OTHER')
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

    def test_admin_role_qr_menolak_membership_tidak_aktif(self):
        admin = _source('controllers/qr_admin.py')
        self.assertIn('membership_role_access, role_identity_key', admin)
        self.assertIn("status != 'active' or not allowed", admin)
        self.assertIn('QR role hanya untuk membership aktif', admin)

    def test_admin_role_qr_role_koloni_dari_membership(self):
        """Body klien tidak boleh mengganti role/koloni membership aktif."""
        admin = _source('controllers/qr_admin.py')
        self.assertNotIn("body.get('roleCode')", admin)
        self.assertNotIn("body.get('koloniCode')", admin)
        self.assertIn("field(membership, 'x_role_code', '')", admin)
        self.assertIn("field(membership, 'x_koloni_code', '')", admin)

    def test_snapshot_role_juga_memakai_membership(self):
        model_src = _source('models/x_namlah_qr.py')
        self.assertIn(
            "'roleCode': str(get_record_value(membership, 'x_role_code', '') or '').upper()",
            model_src)
        self.assertNotIn("(rec.x_role_code or '').upper()", model_src)

    def test_admin_semut_qr_menolak_membership_tidak_aktif(self):
        admin = _source('controllers/qr_admin.py')
        self.assertIn('def _active_semut_membership(', admin)
        self.assertIn("if identity_type == 'semut':", admin)
        self.assertIn('active_membership_for_partner(env, partner, semut_id)', admin)
        self.assertIn("status != 'active' or not allowed", admin)
        self.assertIn('Semut-ID hanya untuk membership aktif', admin)
        self.assertIn("vals['x_membership_id'] = membership.id", admin)
        # Gate dipanggil di `_identity_vals` sebelum create/write route.
        self.assertIn('membership, err = _active_semut_membership(', admin)
        self.assertIn('vals.update(identity_vals)', admin)

    def test_model_ensure_identity_qr_memiliki_gate(self):
        model_src = _source('models/x_namlah_qr.py')
        self.assertIn('def active_membership_for_partner(', model_src)
        fn = inspect.getsource(MODEL.XNamlahQr._ensure_identity_qr)
        self.assertIn('active_membership_for_partner(model.env, partner, semut_id)', fn)
        self.assertIn('membership_role_access(membership)', fn)
        self.assertIn('if not allowed:', fn)
        self.assertIn("'x_membership_id': membership.id", fn)
        self.assertIn("'x_status': 'active'", fn)
        # Konversi keluar dari role tidak boleh menghapus ikatan Semut-ID.
        sync = inspect.getsource(MODEL.XNamlahQr._sync_identity_ref)
        self.assertIn("if 'x_membership_id' not in source:", sync)

    def test_tidak_ada_semut_active_tanpa_gate(self):
        model_writes = _semut_active_writes('models/x_namlah_qr.py')
        admin_writes = _semut_active_writes('controllers/qr_admin.py')
        self.assertTrue(model_writes)
        self.assertTrue(all(guarded for _name, _line, guarded in model_writes))
        self.assertTrue(all(guarded for _name, _line, guarded in admin_writes))

    def test_identity_shared_menurunkan_tier_semut_tidak_aktif(self):
        shared = _source('controllers/identity_shared.py')
        self.assertIn('def is_semut_identity_qr(', shared)
        self.assertIn('def semut_access(', shared)
        self.assertIn('active_membership_for_partner', shared)
        self.assertIn('if is_semut_identity_qr(rec):', shared)
        self.assertIn("return 'public'", shared)
        self.assertIn('semut_access(rec)[0]', shared)

    def test_resolve_downgrades_inactive_role(self):
        resolve = _source('controllers/qr_resolve.py')
        self.assertIn('is_role_qr(rec)', resolve)
        self.assertIn('role_inactive', resolve)
        self.assertIn("tier = 'public'", resolve)
        self.assertIn("'accessActive': not role_inactive", resolve)
        self.assertIn("_actions(actor, tier, role_inactive=role_inactive)", resolve)

    def test_resolve_menyembunyikan_aksi_untuk_semut_tidak_aktif(self):
        """Admin yang scan Semut-ID mati tidak boleh melihat aksi istimewa."""
        resolve = _source('controllers/qr_resolve.py')
        self.assertIn('is_semut_identity_qr(rec)', resolve)
        self.assertIn('semut_access(rec)[0]', resolve)
        self.assertIn(
            "(is_semut_identity_qr(rec) and not semut_access(rec)[0])", resolve)
        actions = _source('controllers/qr_resolve.py')
        self.assertIn("if role_inactive:\n        # Membership tidak aktif", actions)
        self.assertIn("return ['open_landing']", actions)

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
