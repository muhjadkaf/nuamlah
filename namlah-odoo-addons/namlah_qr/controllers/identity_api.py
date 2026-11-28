"""API kartu identitas digital Semut.

- GET /api/identity/card           kartu milik sesi aktif (data penuh)
- GET /api/identity/scan/<kode>    verifikasi kartu orang lain (ter-scope tier)

Semua response memakai aturan `identity_shared.access_tier`, jadi data penuh
tidak pernah dikirim ke actor yang belum login / koloni lain / role biasa.
"""
import re

from odoo import http
from .route_compat import namlah_route

from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    json_ok,
    service_env,
)

from .identity_shared import (
    access_tier,
    can_view_transactions,
    ensure_identity,
    find_identity,
    identity_payload,
    log_scan,
)

_CODE_RE = re.compile(r'^[a-z0-9]{6,32}$')
_NOINDEX = {'X-Robots-Tag': 'noindex, nofollow, noarchive, nosnippet'}
_TRANSACTION_LIMIT = 5


class NamlahIdentityApi(http.Controller):

    @namlah_route('/api/identity/card', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def my_card(self, **_):
        actor = get_actor()
        if not actor:
            return _error_noindex(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        rec = ensure_identity(env, actor)
        if not rec:
            return _error_noindex(422, 'Partner belum memiliki Semut-ID.')
        payload = identity_payload(env, rec, 'owner')
        return json_ok({'card': payload}, headers=_NOINDEX)

    @namlah_route('/api/identity/scan/<string:code>', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def scan_card(self, code, **_):
        clean = (code or '').strip().lower()
        if not _CODE_RE.match(clean):
            return _error_noindex(404, 'Kode kartu tidak valid.')
        env = service_env()
        rec = find_identity(env, clean)
        if not rec:
            return _error_noindex(404, 'Kartu identitas tidak ditemukan.')
        if rec.x_status == 'revoked':
            return _error_noindex(410, 'Kartu identitas ini sudah dicabut.')
        actor = get_actor()
        tier = access_tier(actor, rec)
        # Audit append-only; x_scan_count tidak diubah.
        log_scan(env, rec, actor, tier, 'identity_api')
        # `include_transactions=True` tetap disaring identity_payload menurut tier.
        payload = identity_payload(
            env, rec, tier,
            include_transactions=can_view_transactions(tier),
            transaction_limit=_TRANSACTION_LIMIT,
        )
        return json_ok({'card': payload}, headers=_NOINDEX)


def _error_noindex(status, message):
    """json_error tidak menerima headers tambahan; bungkus manual."""
    from odoo.http import request
    return request.make_json_response(
        {'ok': False, 'error': message},
        headers={
            'Cache-Control': 'no-store, max-age=0',
            'X-Robots-Tag': 'noindex, nofollow, noarchive, nosnippet',
        },
        status=status,
    )
