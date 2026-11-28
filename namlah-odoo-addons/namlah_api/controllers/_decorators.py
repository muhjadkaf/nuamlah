"""Dekorator deny-by-default untuk endpoint Namlah (/api/... dan /v0/...).

Kontrak: setiap route yang memakai ``@namlah_route`` WAJIB menyebut daftar
``peran`` DAN ``scope`` yang tidak kosong. Bila tidak, exception di-raise saat
modul di-import sehingga endpoint tidak pernah tersedia (fail closed).

Semua route ``/api/...`` telah dimigrasikan memakai dekorator ini. Guard AST
``scripts/check_deny_by_default.py`` memastikan tidak ada yang kembali ke
``@http.route`` biasa. Dekorator juga menjalankan pemeriksaan Origin/Referer
untuk mutasi bila flag ``namlah.security.origin_check_enabled`` aktif (default
aktif). Flag ``namlah.security.require_client_header`` (default nonaktif)
menambah kewajiban header ``X-Namlah-Client`` untuk klien native.

Contoh:

    from odoo.addons.namlah_api.controllers._decorators import namlah_route

    @namlah_route('/v0/status', methods=['GET'], peran=['member'], scope=['koloni'])
    def status_handler(self):
        ...
"""
import functools
import logging

from odoo import http
from odoo.http import request

from .helpers import json_error, menu_template_guard, origin_allowed

_logger = logging.getLogger(__name__)

API_PREFIX = '/api/'
V0_PREFIX = '/v0/'
MUTATING_METHODS = frozenset({'POST', 'PUT', 'PATCH', 'DELETE'})

# Registry lama (/v0) dipertahankan untuk kompatibilitas pemanggil lama.
_REGISTERED_V0_ROUTES = set()
# Registry baru: semua route yang memakai decorator, termasuk /api/...
# Bentuk entri: (rule, tuple(methods), tuple(peran), tuple(scope)).
_REGISTERED_API_ROUTES = set()


def registered_api_routes():
    """Snapshot `(rule, methods, peran, scope)` yang terdaftar via namlah_route.

    Dipakai kontrak inventory saat runtime oleh ``controllers/__init__.py``.
    """
    return sorted(_REGISTERED_API_ROUTES)


def _values(value):
    """Tuple nilai dari argumen deklarasi (None -> tuple kosong)."""
    if value is None:
        return ()
    if isinstance(value, (list, tuple, set, frozenset)):
        return tuple(str(x).strip() for x in value if str(x).strip())
    text = str(value).strip()
    return (text,) if text else ()


def _flag(name, default):
    """Baca flag ICP; default dipakai bila tidak ada request/env."""
    try:
        env = getattr(request, 'env', None)
    except Exception:
        return default
    if env is None:
        return default
    try:
        return env['ir.config_parameter'].sudo().get_bool(name, default)
    except Exception:
        _logger.warning('Gagal membaca flag %s; memakai default %s', name, default)
        return default


def _header(name):
    http_request = getattr(request, 'httprequest', None)
    headers = getattr(http_request, 'headers', {}) or {}
    value = headers.get(name)
    if value is None:
        value = headers.get(name.lower())
    return value or ''


def _csrf_guard(http_methods):
    """Kembalikan respons 403 bila mutasi gagal pemeriksaan asal/header."""
    methods = {str(m).upper() for m in http_methods} or {'GET'}
    if not (methods & MUTATING_METHODS):
        return None
    try:
        if _flag('namlah.security.origin_check_enabled', True) and not origin_allowed(request):
            return json_error(403, 'Origin/Referer tidak diizinkan.')
        if (_flag('namlah.security.require_client_header', False)
                and not _header('X-Namlah-Client')):
            return json_error(403, 'Header X-Namlah-Client wajib untuk mutasi API.')
    except Exception:
        _logger.exception('Gagal memeriksa asal permintaan API; menolak (fail closed).')
        return json_error(503, 'Pemeriksaan keamanan API sedang tidak tersedia.')
    return None


def namlah_route(rule, methods=None, peran=None, scope=None, type='http',
                 auth='none', csrf=False, justification=None, **kwargs):
    """Wrapper ``http.route`` yang memaksa peran + scope (deny-by-default).

    Tidak ada bypass untuk ``/api/...`` lagi: semua rule yang dikenal
    (``/api/`` dan ``/v0/``) tunduk pada validasi yang sama. Wildcard CORS
    ditolak keras di sini, bukan sekadar dilaporkan oleh guard AST.
    """
    if not isinstance(rule, str) or not (rule.startswith(API_PREFIX) or rule.startswith(V0_PREFIX)):
        raise RuntimeError(
            f'Route "{rule}" tidak dikenal namlah_route; gunakan http.route biasa '
            'hanya untuk route non-API/non-v0.'
        )
    if kwargs.get('cors') == '*':
        raise RuntimeError(f'Route "{rule}" memakai cors="*" — wildcard origin dilarang.')

    roles = _values(peran)
    scopes = _values(scope)
    if not roles:
        raise RuntimeError(
            f'Route "{rule}" tidak mendeklarasikan peran. '
            'Semua route via namlah_route WAJIB punya peran=[...] (deny-by-default).'
        )
    if not scopes:
        raise RuntimeError(
            f'Route "{rule}" tidak mendeklarasikan scope. '
            'Semua route via namlah_route WAJIB punya scope=[...] (deny-by-default).'
        )
    if 'public' in scopes and not str(justification or '').strip():
        raise RuntimeError(
            f'Route "{rule}" memakai scope="public" tanpa justification (deny-by-default).'
        )

    http_methods = _values(methods)
    _REGISTERED_API_ROUTES.add((rule, http_methods, roles, scopes))
    if rule.startswith(V0_PREFIX):
        # Kompatibilitas dengan registry lama /v0.
        _REGISTERED_V0_ROUTES.add((rule, roles))

    def decorator(fn):
        @functools.wraps(fn)
        def wrapped(*args, **kw):
            rejected = _csrf_guard(http_methods)
            if rejected is not None:
                return rejected
            # Setiap mutasi wajib memiliki template/SOP aktif untuk menunya.
            rejected = menu_template_guard(rule, http_methods)
            if rejected is not None:
                return rejected
            return fn(*args, **kw)

        wrapped._namlah_authz = {
            'rule': rule,
            'methods': http_methods,
            'peran': roles,
            'scope': scopes,
            'justification': str(justification or '').strip() or None,
        }
        return http.route(rule, methods=methods, type=type, auth=auth, csrf=csrf, **kwargs)(wrapped)

    return decorator
