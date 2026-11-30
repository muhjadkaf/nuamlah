"""Endpoint customer LokalMart — promom model `lokalmart.promo` (beranda).

`GET /api/customer/promo` mengembalikan promo tipe `active=True`, dalam jendela tayang.
Auth optional: membaca via sudo (untuk beranda customer portal, login atau tidak).
Host-gating: same-origin dengan aplikasi (`LOKALMART_API_BASE`) — produksi di
https://mart.lokal.or.id.
"""
from datetime import datetime

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import json_ok, service_env
from .catalog import _to_base64

_logger = __import__('logging').getLogger(__name__)


def _promo_image(promo, env):
    img = _to_base64(promo.image)
    return f'data:image/jpeg;base64,{img}' if img else None


class LokalMartCustomerApi(http.Controller):
    @namlah_route('/api/customer/promo', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def customer_promo(self):
        env = service_env()
        try:
            limit = min(int(request.httprequest.args.get('limit') or 8), 12)
        except (TypeError, ValueError):
            limit = 8
        now = datetime.utcnow()
        domain = [
            ('active', '=', True),
            '|', ('date_from', '=', False), ('date_from', '<=', now),
            '|', ('date_to', '=', False), ('date_to', '>=', now),
        ]
        try:
            promos = env['lokalmart.promo'].sudo().search(domain, order='sequence asc, id desc', limit=limit)
            rows = []
            for promo in promos:
                rows.append({
                    'id': promo.id,
                    'title': promo.name or '',
                    'subtitle': promo.subtitle or '',
                    'image': _promo_image(promo, env),
                    'ctaLabel': promo.cta_label or '',
                    'ctaUrl': promo.cta_url or '',
                })
            return json_ok({'promos': rows})
        except Exception as exc:  # jangan gagal diam-diam — beranda menampilkan fallback
            _logger.warning('customer_promo error: %s', exc)
            return json_ok({'promos': [], 'error': 'Promo belum bisa dimuat — tampilkan fallback.'})
