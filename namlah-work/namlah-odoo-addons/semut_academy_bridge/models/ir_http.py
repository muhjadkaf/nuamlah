"""CORS multi-origin untuk route jembatan Semut Academy.

Odoo 20 menerima satu string ``cors`` per route, dan dispatcher ``ir.http``
meng-abort 204 untuk preflight sebelum controller dipanggil. Karena itu route
jembatan sengaja tidak memakai argumen ``cors``; header diisi di sini memakai
``request.future_response`` yang tetap dipakai ulang oleh ``post_dispatch``
(termasuk saat preflight di-abort).
"""
import logging
from urllib.parse import urlsplit

from werkzeug.exceptions import abort

from odoo import models
from odoo.http import Response, request

_logger = logging.getLogger(__name__)

ACADEMY_PREFIX = '/api/semut/academy/'
ALLOWED_ORIGINS_KEY = 'namlah.semut_academy.allowed_origins'
DEFAULT_ALLOWED_ORIGINS = 'https://belajar.lokal.or.id,https://akademi.lokal.or.id'
CORS_MAX_AGE = 86400
ALLOW_HEADERS = (
    'Origin, X-Requested-With, Content-Type, Accept, Authorization, '
    'Range, Idempotency-Key'
)


def _origin_of(value):
    """Normalkan header menjadi ``scheme://host[:port]`` (tanpa path/userinfo)."""
    try:
        parts = urlsplit((value or '').strip())
        if parts.scheme and parts.netloc:
            return f'{parts.scheme.lower()}://{parts.netloc.lower()}'
    except (AttributeError, TypeError, ValueError):
        pass
    return ''


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    @classmethod
    def _semut_allowed_origins(cls):
        """Baca allowlist ICP; jangan pernah memakai '*' sebagai origin."""
        raw = DEFAULT_ALLOWED_ORIGINS
        try:
            env = getattr(request, 'env', None)
            if env is not None:
                raw = env['ir.config_parameter'].sudo().get_str(
                    ALLOWED_ORIGINS_KEY, DEFAULT_ALLOWED_ORIGINS,
                ) or DEFAULT_ALLOWED_ORIGINS
        except Exception:
            _logger.warning('Gagal membaca %s; memakai default.', ALLOWED_ORIGINS_KEY, exc_info=True)
        return {
            item for part in raw.replace('\n', ',').replace(' ', ',').split(',')
            if (item := _origin_of(part))
        }

    @classmethod
    def _pre_dispatch(cls, rule, args):
        path = getattr(request.httprequest, 'path', '') or ''
        if not path.startswith(ACADEMY_PREFIX):
            return super()._pre_dispatch(rule, args)

        routing = rule.endpoint.routing
        # Salin nilai; rule.endpoint.routing dipakai bersama lintas worker.
        methods = sorted({
            str(method).upper()
            for method in (routing.get('methods') or ('GET', 'POST'))
            if str(method).upper() != 'OPTIONS'
        }) or ['GET']
        headers = request.future_response.headers
        headers['Access-Control-Allow-Methods'] = ', '.join(methods)
        headers['Access-Control-Allow-Headers'] = ALLOW_HEADERS
        headers['Access-Control-Max-Age'] = str(CORS_MAX_AGE)

        origin = _origin_of(request.httprequest.headers.get('Origin'))
        allowed = cls._semut_allowed_origins() if origin else set()
        if origin:
            headers['Vary'] = 'Origin'
            # Hanya origin yang disetujui yang boleh dicerminkan.
            if origin in allowed:
                headers['Access-Control-Allow-Origin'] = origin

        if request.httprequest.method == 'OPTIONS':
            if origin and origin not in allowed:
                abort(403)
            # abort(Response(...)) : werkzeug menyimpan Response pada exception,
            # router menyalin future_response.headers sebelum mengembalikannya.
            abort(Response(status=204))

        return super()._pre_dispatch(rule, args)
