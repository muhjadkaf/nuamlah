"""Resolver scan terpadu untuk semua peran login (termasuk surveyor).

Satu endpoint menerima hasil scan mentah — URL `/q/<code>`, URL `/trace/<serial>`,
kode `SMT-...`, barcode produk, atau kode opak — lalu mengembalikan satu QR
kanonik + entitas + daftar aksi yang sudah dipotong menurut peran pemindai.

Anonim ditolak 403. QR belum terdaftar / dicabut tetap mengembalikan HTTP 200
dengan `ok:false` supaya klien bisa menampilkan sheet yang konsisten.
"""
import logging
import re
from urllib.parse import unquote, urlsplit

from odoo import http
from .route_compat import namlah_route
from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    has_active_role,
    is_admin,
    json_error,
    json_ok,
    service_env,
)

from .identity_shared import (
    access_tier,
    field,
    is_role_qr,
    is_semut_identity_qr,
    log_scan,
    normalize_identity_key,
    qr_snapshot,
    semut_access,
)

from ..models.x_namlah_qr import role_payload

_logger = logging.getLogger(__name__)

_CODE_RE = re.compile(r'^[a-z0-9]{6,32}$')
_SERIAL_RE = re.compile(r'^NAM-[a-z0-9-]{4,40}$', re.IGNORECASE)
_TASK_RE = re.compile(r'^task:(\d+)$', re.IGNORECASE)
_SEMUT_RE = re.compile(r'^SMT-[a-z0-9-]{2,40}$', re.IGNORECASE)
_ROLE_RE = re.compile(r'^[A-Z0-9][A-Z0-9_-]*\s*@\s*[A-Z0-9][A-Z0-9_-]*$', re.IGNORECASE)
_TYPES = ('semut', 'product', 'serial', 'activity', 'custom', 'role')
_OPS_ROLES = ('ratu', 'agen', 'kasir')


def _parse_input(raw):
    """Return (code_candidate, identity_type, identity_key) dari hasil scan."""
    text = str(raw or '').strip()
    if not text:
        return '', '', ''

    is_url = ('://' in text or text.startswith('/q/') or text.startswith('/trace/'))
    if is_url:
        parsed = urlsplit(text if '://' in text else 'https://namlah.local' + text)
        path = unquote(parsed.path or '')
        q_match = re.search(r'/q/([^/?#]+)', path)
        if q_match:
            candidate = q_match.group(1).strip().lower()
            if _CODE_RE.match(candidate):
                return candidate, '', ''
        trace_match = re.search(r'/trace/([^/?#]+)', path)
        if trace_match:
            return '', 'serial', trace_match.group(1).strip()
        segment = path.rstrip('/').split('/')[-1].strip()
        if _CODE_RE.match(segment.lower()):
            return segment.lower(), '', ''
        return '', '', ''

    if _ROLE_RE.match(text):
        # Kunci role kanonik bukan URL: `<roleCode>@<koloniCode>`.
        return '', 'role', text
    if _SEMUT_RE.match(text):
        return '', 'semut', text
    if _SERIAL_RE.match(text):
        return '', 'serial', text
    if _TASK_RE.match(text):
        return '', 'activity', text
    lower = text.lower()
    if _CODE_RE.match(lower):
        # Barcode/EAN numerik tetap dicoba sebagai kunci produk bila bukan kode QR.
        if text.isdigit():
            return lower, 'product', text
        return lower, '', ''
    if text.isalnum():
        # Kunci produk/default_code atau kunci entitas lain.
        return '', 'product', text
    return '', '', text


def _key_pairs(env, identity_type, key):
    """Pasangan (type, key) yang dicoba, type hasil scan didahulukan."""
    pairs = []
    seen = set()

    def add(kind, value):
        normalized = normalize_identity_key(env, value, kind)
        token = (kind, normalized)
        if normalized and token not in seen:
            seen.add(token)
            pairs.append(token)

    if identity_type:
        add(identity_type, key)
    for kind in _TYPES:
        add(kind, key)
    return pairs


def _find_record(env, code_candidate, identity_type, key):
    """Cari QR via `resolve_identity`; fallback kode/identity untuk QR revoked."""
    model = env['x_namlah.qr'].sudo()
    empty = model.browse()
    pairs = _key_pairs(env, identity_type, key)
    if not pairs and code_candidate:
        # `/q/<kode>` yang ternyata juga dipakai sebagai kunci entitas.
        pairs = _key_pairs(env, None, code_candidate)

    # Method model mengabaikan record revoked — dipakai lebih dulu.
    resolver = getattr(model, 'resolve_identity', None)
    if callable(resolver):
        for kind, normalized in pairs:
            try:
                found = resolver(kind, normalized)
            except Exception:
                _logger.warning('resolve_identity gagal untuk %s/%s', kind, normalized, exc_info=True)
                continue
            if found:
                return found[:1]

    # Lookup langsung juga menemukan QR revoked (dibutuhkan untuk response 200 revoked).
    if code_candidate:
        found = model.search([('x_code', '=', code_candidate)], limit=1)
        if found:
            return found
    if 'x_identity_type' in model._fields and 'x_identity_key' in model._fields:
        for kind, normalized in pairs:
            found = model.search([
                ('x_identity_type', '=', kind),
                ('x_identity_key', '=', normalized),
            ], limit=1)
            if found:
                return found
    return empty


def _actions(actor, tier, role_inactive=False):
    """Aksi scan sesuai peran; backend yang memutuskan, bukan frontend."""
    if role_inactive:
        # Membership tidak aktif → jangan beri tier/aksi penuh.
        return ['open_landing']
    if is_admin(actor) or tier == 'admin':
        return ['edit', 'open_landing', 'transactions', 'revoke', 'export']
    if tier == 'ops' or has_active_role(actor, _OPS_ROLES):
        return ['open_landing', 'transactions', 'scan_identity']
    if (actor or {}).get('roleCode') == 'surveyor' or has_active_role(actor, ('surveyor',)):
        return ['open_landing', 'survey_prefill']
    return ['open_landing']


class NamlahQrResolve(http.Controller):

    @namlah_route('/api/qr/resolve', type='http', auth='none', methods=['GET'], csrf=False,
                  peran=['member'], scope=['koloni'])
    def resolve(self, code=None, **_):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Pindai QR memerlukan sesi Namlah.')
        raw = str(code or '').strip()
        if not raw:
            return json_error(400, 'Parameter code wajib diisi.')

        env = service_env()
        code_candidate, identity_type, key = _parse_input(raw)
        rec = _find_record(env, code_candidate, identity_type, key)
        shown_code = code_candidate or raw

        if not rec:
            return json_ok({
                'ok': False,
                'error': 'QR belum terdaftar',
                'code': shown_code,
                'status': 'not_found',
                'actions': [],
            })

        tier = access_tier(actor, rec)
        role_qr = is_role_qr(rec)
        role_info = role_payload(rec, field(rec, 'x_membership_id', False), tier=tier) if role_qr else {}
        # D3/D7: QR role ATAU Semut-ID dengan membership tidak aktif harus
        # menurunkan tier dan menyembunyikan aksi istimewa, walau actor admin.
        # access_tier() sudah menurunkan tier; di sini disinkronkan aksinya
        # supaya klien tidak menawarkan `transactions`/`edit` yang ditolak backend.
        role_inactive = (
            (role_qr and not role_info.get('accessActive'))
            or (is_semut_identity_qr(rec) and not semut_access(rec)[0])
        )
        if role_inactive:
            tier = 'public'
        # Audit scan: append-only, TIDAK menaikkan x_scan_count.
        log_scan(env, rec, actor, tier, 'app_scan')

        snap = qr_snapshot(rec)
        code_final = snap.get('code') or field(rec, 'x_code', '') or shown_code
        status = snap.get('status') or field(rec, 'x_status', '') or ''
        identity_key = snap.get('identityKey') or field(rec, 'x_identity_key', '') or ''
        identity_kind = snap.get('identityType') or field(rec, 'x_identity_type', '') or ''

        if status == 'revoked':
            return json_ok({
                'ok': False,
                'error': 'QR ini dicabut permanen',
                'code': code_final,
                'status': 'revoked',
                'actions': [],
            })

        partner = field(rec, 'x_owner_partner_id', False) or field(rec, 'x_partner_id', False)
        semut_id = '' if role_qr else (
            snap.get('ownerSemutId') or snap.get('semutId') or
            field(rec, 'x_owner_semut_id', '') or field(rec, 'x_semut_id', '') or '')
        if not role_qr and not semut_id and partner and field(partner, 'x_namlah_semut_id', ''):
            semut_id = field(partner, 'x_namlah_semut_id', '') or ''
        product_id = snap.get('productId') or 0
        if not product_id:
            product = field(rec, 'x_product_id', False)
            product_id = product.id if product else 0
        entity = {
            'semutId': semut_id,
            'productId': product_id,
            'serial': identity_key if identity_kind == 'serial' else '',
        }
        if role_qr:
            # Role: entity hanya berisi role + koloni (tanpa Semut-ID).
            entity.update({
                'roleCode': role_info.get('roleCode', ''),
                'koloniCode': role_info.get('koloniCode', ''),
            })

        payload = {
            'ok': True,
            'code': code_final,
            'identityType': identity_kind,
            'identityKey': identity_key,
            'url': snap.get('url') or f'/q/{code_final}',
            'status': status,
            'kind': snap.get('kind') or field(rec, 'x_kind', 'custom') or 'custom',
            'title': snap.get('title') or field(rec, 'x_title', '') or field(rec, 'x_name', '') or '',
            'tier': tier,
            'entity': entity,
            'actions': _actions(actor, tier, role_inactive=role_inactive),
        }
        if role_qr:
            payload.update({
                'accessActive': not role_inactive,
                'accessStatus': 'inactive' if role_inactive else 'active',
                'accessReason': role_info.get('accessReason', ''),
                'accessMessage': role_info.get('accessMessage', ''),
            })
            if role_inactive:
                payload['notice'] = role_info.get('accessMessage') or 'Akses role tidak aktif.'
        return json_ok(payload)
