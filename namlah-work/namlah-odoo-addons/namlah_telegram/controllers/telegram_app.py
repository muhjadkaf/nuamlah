"""Telegram Mini App Namlah — halaman web dibuka di dalam Telegram.

Auth mengandalkan initData dari Telegram (ditandatangani bot token),
bdisa membuat katalog, keranjang+checkout, pesanan saya, dan peta koloni
tanpa login ulang Odoo.
"""

import hashlib
import hmac
import json
import logging
import time
from urllib.parse import parse_qsl

from odoo import http
from odoo.http import request

from ..services.telegram_client import TelegramClient
from ..services.telegram_sender import send_telegram

_logger = logging.getLogger(__name__)
INIT_DATA_MAX_AGE = 24 * 3600


def _validate_init_data(init_data, bot_token):
    try:
        parsed = dict(parse_qsl(init_data))
    except Exception:
        return None
    hash_ = parsed.pop('hash', None)
    if not hash_ or not bot_token:
        return None
    data_check = '\n'.join(f'{k}={v}' for k, v in sorted(parsed.items()))
    secret = hmac.new(b'WebAppData', bot_token.encode(), hashlib.sha256).digest()
    calc = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, hash_):
        return None
    try:
        auth_date = int(parsed.get('auth_date') or 0)
    except (TypeError, ValueError):
        auth_date = 0
    if auth_date and time.time() - auth_date > INIT_DATA_MAX_AGE:
        return None
    try:
        user = json.loads(parsed.get('user') or '{}')
    except Exception:
        user = {}
    return {'user': user, 'auth_date': auth_date}


def _partner_from_request(env, init_data):
    client = TelegramClient(env)
    info = _validate_init_data(init_data, client.bot_token)
    if not info:
        return None
    tg_id = str((info['user'] or {}).get('id') or '').strip()
    if not tg_id:
        return None
    partner = env['res.partner'].sudo().search([('x_namlah_telegram_chat_id', '=', tg_id)], limit=1)
    return partner or None


def _json_response(payload, status=200):
    return request.make_json_response(payload, headers={'Cache-Control': 'no-store, max-age=0'}, status=status)


class NamlahTelegramApp(http.Controller):

    # ---------------------------------------------------------- shell HTML
    @http.route('/namlah/telegram/app', type='http', auth='public', website=True, sitemap=False, methods=['GET'], csrf=False)
    def mini_app(self, **kwargs):
        return request.render('namlah_telegram.mini_app', {})

    # ---------------------------------------------------------- API: status
    @http.route('/namlah/telegram/app/api/status', type='http', auth='public', methods=['POST'], csrf=False)
    def api_status(self):
        env = request.env(user=2, su=True)
        body = request.httprequest.get_json(force=True, silent=True) or {}
        partner = _partner_from_request(env, body.get('init_data', ''))
        client = TelegramClient(env)
        if not partner:
            return _json_response({'linked': False, 'bot_username': client.bot_username})
        return _json_response({
            'linked': True,
            'bot_username': client.bot_username,
            'partner': {
                'id': partner.id,
                'name': partner.name,
                'semut_id': partner.x_namlah_semut_id or '',
                'koloni_code': partner.x_namlah_koloni_code or '',
            },
        })

    # ---------------------------------------------------------- API: katalog
    @http.route('/namlah/telegram/app/api/catalog', type='http', auth='public', methods=['POST'], csrf=False)
    def api_catalog(self):
        env = request.env(user=2, su=True)
        products = env['product.product'].sudo().search([('sale_ok', '=', True), ('active', '=', True)], order='name asc')
        data = []
        for p in products:
            variant_qty = p.qty_available
            data.append({
                'id': p.id,
                'name': p.name,
                'code': p.default_code or '',
                'price': p.lst_price,
                'categ': (p.categ_id and p.categ_id.display_name) or '',
                'uom': p.uom_name or 'Unit',
                'qty': variant_qty,
            })
        return _json_response({'products': data})

    # ---------------------------------------------------------- API: pesanan saya
    @http.route('/namlah/telegram/app/api/orders', type='http', auth='public', methods=['POST'], csrf=False)
    def api_orders(self):
        env = request.env(user=2, su=True)
        body = request.httprequest.get_json(force=True, silent=True) or {}
        partner = _partner_from_request(env, body.get('init_data', ''))
        if not partner:
            return _json_response({'linked': False, 'orders': []})
        orders = env['sale.order'].sudo().search([('partner_id', '=', partner.id)], limit=10, order='date_order desc')
        labels = dict(env['sale.order'].fields_get(['state'])['state']['selection'])
        data = []
        for o in orders:
            data.append({
                'id': o.id,
                'name': o.name,
                'state': labels.get(o.state, o.state),
                'state_key': o.state,
                'total': o.amount_total,
                'date': o.date_order.strftime('%d %b %Y') if o.date_order else '',
                'lines': [{'name': l.product_id.name, 'qty': l.product_uom_qty} for l in o.order_line[:5]],
            })
        return _json_response({'linked': True, 'orders': data})

    # ---------------------------------------------------------- API: koloni (peta)
    @http.route('/namlah/telegram/app/api/koloni', type='http', auth='public', methods=['POST'], csrf=False)
    def api_koloni(self):
        env = request.env(user=2, su=True)
        kolonis = env['res.partner'].sudo().search([('x_namlah_is_koloni', '=', True)])
        data = []
        for k in kolonis:
            lat = getattr(k, 'x_namlah_latitude', False)
            lng = getattr(k, 'x_namlah_longitude', False)
            if not lat or not lng:
                continue
            data.append({
                'id': k.id,
                'name': k.name,
                'code': k.x_namlah_koloni_code or '',
                'lat': lat,
                'lng': lng,
                'street': k.street or '',
            })
        return _json_response({'koloni': data})

    # ---------------------------------------------------------- API: checkout
    @http.route('/namlah/telegram/app/api/checkout', type='http', auth='public', methods=['POST'], csrf=False)
    def api_checkout(self):
        env = request.env(user=2, su=True)
        body = request.httprequest.get_json(force=True, silent=True) or {}
        init_data = body.get('init_data', '')
        items = body.get('items') or []
        note = str(body.get('note') or '')[:500]
        partner = _partner_from_request(env, init_data)
        if not partner:
            return _json_response({'ok': False, 'error': 'Akun belum terhubung ke Telegram. Hubungkan dulu lewat /namlah/telegram/link.'}, 400)

        lines = []
        for item in items:
            try:
                product_id = int(item.get('product_id') or 0)
                qty = float(item.get('qty') or 0)
            except (TypeError, ValueError):
                continue
            if product_id <= 0 or qty <= 0:
                continue
            product = env['product.product'].sudo().browse(product_id).exists()
            if not product:
                continue
            lines.append((0, 0, {
                'product_id': product.id,
                'product_uom_qty': qty,
                'product_uom': product.uom_id.id,
                'name': product.name,
                'price_unit': product.lst_price,
                'tax_ids': [(6, 0, product.taxes_id.ids)],
            }))
        if not lines:
            return _json_response({'ok': False, 'error': 'Keranjang kosong atau tidak valid.'}, 400)

        order_vals = {
            'partner_id': partner.id,
            'order_line': lines,
            'origin': 'Telegram Mini App',
            'client_order_ref': f'TG-{int(time.time())}',
        }
        order = env['sale.order'].sudo().create(order_vals)
        order.message_post(body=f'Pesanan dibuat dari Telegram Mini App oleh {partner.name}.' + (f' Catatan: {note}' if note else ''))

        try:
            send_telegram(
                env, [partner],
                f'✅ Pesanan *{order.name}* tercatat!\n'
                f'{len(lines)} jenis item — total *Rp {order.amount_total:,.0f}*'.replace(',', '.') + '\n'
                'Kami proses segera. Terima kasih sudah berbelanja di Namlah!',
                purpose='notification', res_model='sale.order', res_id=order.id,
                koloni_code=partner.x_namlah_koloni_code or '',
            )
        except Exception:
            _logger.warning('namlah_telegram: gagal kirim konfirmasi telegram untuk order %s', order.name, exc_info=True)

        return _json_response({'ok': True, 'order_id': order.id, 'order_name': order.name, 'total': order.amount_total})
