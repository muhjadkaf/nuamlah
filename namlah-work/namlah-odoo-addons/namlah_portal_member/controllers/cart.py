import json
import logging
import re
import time
from urllib.parse import quote

from odoo import fields, http
from odoo.http import request

_logger = logging.getLogger(__name__)

MAX_QTY = 99
CART_SESSION_KEY = 'namlah_cart'


def _format_rupiah(amount):
    try:
        value = int(round(float(amount or 0)))
    except (TypeError, ValueError):
        value = 0
    return 'Rp ' + format(value, ',').replace(',', '.')


def _normalize_wa(raw):
    digits = ''.join(ch for ch in str(raw or '') if ch.isdigit())
    if digits.startswith('0'):
        digits = '62' + digits[1:]
    elif digits.startswith('8'):
        digits = '62' + digits
    elif digits.startswith('0062'):
        digits = digits[2:]
    return digits


def _clean_suffix(value):
    out = ''.join(ch if ch.isalnum() or ch in '_.' else '_' for ch in str(value).lower())
    while '__' in out:
        out = out.replace('__', '_')
    return out.strip('_')


def _plain(html):
    """Odoo menyimpan field `note` sebagai HTML — setrip tag untuk tampilan struk."""
    return re.sub(r'<[^>]+>', '\n', str(html or ''))


class NamlahPortalMemberCart(http.Controller):

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _actor(self):
        user = request.env.user
        partner = user.partner_id
        memberships = request.env['x_namlah.membership'].sudo().search(
            [('x_user_id', '=', user.id), ('x_status', '=', 'active')], order='id desc',
        )
        membership = memberships[:1]
        koloni_code = (
            user.x_namlah_active_koloni_code
            or (membership.x_koloni_code if membership else '')
            or partner.x_namlah_koloni_code
            or ''
        ).strip()
        return {
            'uid': user.id,
            'name': partner.name or 'Semut',
            'semut_id': partner.x_namlah_semut_id or partner.ref or '',
            'koloni_code': koloni_code,
            'koloni_name': (
                request.env['res.partner'].sudo().search(
                    [('x_namlah_koloni_code', '=', koloni_code), ('x_namlah_is_koloni', '=', True)], limit=1,
                ).name if koloni_code else koloni_code
            ),
            'partner': partner,
        }

    def _cart(self):
        # Deep copy: mutasi item tidak boleh menyentuh struktur internal session
        # (kalau in-place, session tidak menandai dirty -> perubahan hilang).
        raw = request.session.get(CART_SESSION_KEY, []) or []
        try:
            return json.loads(json.dumps(raw))
        except (TypeError, ValueError):
            return []

    def _save_cart(self, items):
        request.session[CART_SESSION_KEY] = items

    def _cart_payload(self):
        items = self._cart()
        if not items:
            return [], 0.0
        product_ids = [int(i['product_id']) for i in items]
        products = {p.id: p for p in request.env['product.product'].sudo().search([('id', 'in', product_ids)])}
        out = []
        total = 0.0
        for item in items:
            product = products.get(int(item['product_id']))
            price = float(product.list_price or 0) if product else float(item.get('price') or 0)
            qty = float(item.get('qty') or 1)
            out.append({
                'product_id': int(item['product_id']),
                'name': (product.name if product else item.get('name')) or 'Produk',
                'qty': qty,
                'qty_int': int(qty),
                'price': price,
                'price_label': _format_rupiah(price),
                'subtotal': price * qty,
                'subtotal_label': _format_rupiah(price * qty),
            })
            total += price * qty
        return out, total

    def _cart_count(self):
        return int(sum(float(i.get('qty') or 0) for i in self._cart()))

    # ------------------------------------------------------------------
    # Keranjang — tambah / ubah / hapus
    # ------------------------------------------------------------------
    @http.route('/namlah/keranjang/add', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def cart_add(self, product_id=None, qty=None, **kwargs):
        try:
            pid = int(product_id or 0)
            amount = int(float(qty or 1))
        except (TypeError, ValueError):
            pid, amount = 0, 0
        amount = max(1, min(MAX_QTY, amount))
        if pid > 0:
            product = request.env['product.product'].sudo().search([('id', '=', pid)], limit=1)
            if product:
                items = self._cart()
                found = False
                for item in items:
                    if int(item.get('product_id') or 0) == pid:
                        item['qty'] = min(MAX_QTY, float(item.get('qty') or 0) + amount)
                        found = True
                        break
                if not found:
                    items.append({'product_id': pid, 'price': float(product.list_price or 0), 'qty': float(amount), 'name': product.name})
                self._save_cart(items)
        return request.redirect('/namlah/keranjang')

    @http.route('/namlah/keranjang/update', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def cart_update(self, index=None, qty=None, **kwargs):
        items = self._cart()
        try:
            idx = int(index or -1)
            new_qty = float(qty or 0)
        except (TypeError, ValueError):
            idx, new_qty = -1, 0
        if 0 <= idx < len(items):
            if new_qty <= 0:
                items.pop(idx)
            else:
                items[idx]['qty'] = max(1, min(MAX_QTY, new_qty))
            self._save_cart(items)
        return request.redirect('/namlah/keranjang')

    @http.route('/namlah/keranjang/remove', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def cart_remove(self, index=None, **kwargs):
        return self.cart_update(index=index, qty=0)

    @http.route('/namlah/keranjang', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def cart_page(self, msg=None, style=None, **kwargs):
        actor = self._actor()
        payload, total = self._cart_payload()
        return request.render('namlah_portal_member.keranjang_page', {
            'page_name': 'namlah_keranjang',
            'actor': actor,
            'items': payload,
            'total': total,
            'total_label': _format_rupiah(total),
            'cart_count': self._cart_count(),
            'message': (msg or '').strip()[:120],
            'message_style': 'ok' if (style or 'ok') == 'ok' else 'err',
        })

    # ------------------------------------------------------------------
    # Checkout
    # ------------------------------------------------------------------
    @http.route('/namlah/checkout', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def checkout_form(self, **kwargs):
        actor = self._actor()
        payload, total = self._cart_payload()
        if not payload:
            return request.redirect('/namlah/keranjang?style=err&msg=Keranjang%20kosong')
        partner = actor['partner']
        transaction_code = f'member.{actor["koloni_code"]}.{actor["semut_id"]}.{int(time.time() * 1000)}'
        return request.render('namlah_portal_member.checkout_page', {
            'page_name': 'namlah_checkout',
            'actor': actor,
            'items': payload,
            'total_label': _format_rupiah(total),
            'transaction_code': transaction_code,
            'payments': ['Tunai ke Kurir', 'Bayar di Kasir', 'QRIS', 'Transfer'],
            'defaults': {
                'name': partner.name or '',
                'phone': partner.phone or '',
                'address': partner.street or '',
            },
            'cart_count': self._cart_count(),
            'error': '',
        })

    @http.route('/namlah/checkout', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def checkout_submit(self, shipName=None, shipPhone=None, shipAddress=None, note=None, payment=None,
                        transactionCode=None, **kwargs):
        actor = self._actor()
        partner = actor['partner']
        items_payload, _ = self._cart_payload()

        def _render_error(msg):
            payload, total = self._cart_payload()
            transaction_code = (transactionCode or f'member.{actor["koloni_code"]}.x.{int(time.time() * 1000)}').strip()
            return request.render('namlah_portal_member.checkout_page', {
                'page_name': 'namlah_checkout',
                'actor': actor,
                'items': payload,
                'total_label': _format_rupiah(total),
                'transaction_code': transaction_code,
                'payments': ['Tunai ke Kurir', 'Bayar di Kasir', 'QRIS', 'Transfer'],
                'defaults': {
                    'name': (shipName or '').strip(),
                    'phone': (shipPhone or '').strip(),
                    'address': (shipAddress or '').strip(),
                },
                'cart_count': self._cart_count(),
                'error': msg,
            }, status=400)

        if not items_payload:
            return request.redirect('/namlah/keranjang?style=err&msg=Keranjang%20kosong')

        ship_phone = (shipPhone or '').strip()
        ship_address = (shipAddress or '').strip()
        if not ship_address:
            return _render_error('Alamat pengiriman wajib diisi.')
        note = (note or '').strip()
        payment = (payment or 'Tunai ke Kurir').strip()
        transaction_code = (transactionCode or f'member.{actor["koloni_code"]}.x.{int(time.time() * 1000)}').strip()

        # Harga dibaca ulang dari Odoo — bukan percaya cart client
        products = {p.id: p for p in request.env['product.product'].sudo().search(
            [('id', 'in', [int(i['product_id']) for i in items_payload])],
        )}
        lines = []
        missing = []
        for item in items_payload:
            product = products.get(int(item['product_id']))
            if not product:
                missing.append(str(item['product_id']))
                continue
            lines.append((0, 0, {
                'product_id': product.id,
                'name': product.name,
                'product_uom_qty': int(item['qty']),
                'price_unit': float(product.list_price or 0),
                'product_uom_id': product.uom_id.id if product.uom_id else False,
            }))
        if missing:
            return _render_error('Produk tidak tersedia: ID ' + ', '.join(missing))

        # Idempotensi: client_order_ref yang sama -> balas order yang sama
        existing = request.env['sale.order'].sudo().search([
            ('client_order_ref', '=', transaction_code),
            ('x_namlah_koloni_code', '=', actor['koloni_code']),
        ], limit=1)
        if existing:
            self._save_cart([])
            return request.redirect(f'/namlah/struk-member/{existing.id}?msg=Pesanan%20ini%20sudah%20tercatat')

        shipping_partner = request.env['res.partner'].sudo().create({
            'name': (shipName or partner.name or 'Penerima Koloni').strip()[:120],
            'parent_id': partner.id,
            'type': 'delivery',
            'phone': ship_phone or False,
            'street': ship_address or False,
        })
        full_note = f'Pembayaran: {payment}' + (f'\n{note}' if note else '')
        order = request.env['sale.order'].sudo().create({
            'partner_id': partner.id,
            'partner_shipping_id': shipping_partner.id,
            'partner_invoice_id': partner.id,
            'origin': 'NAMLAH',
            'client_order_ref': transaction_code,
            'x_namlah_semut_id': actor['semut_id'],
            'x_namlah_role_code': 'member',
            'x_namlah_koloni_code': actor['koloni_code'],
            'x_namlah_source_app': 'namlah-portal-member',
            'note': full_note,
            'order_line': lines,
        })
        try:
            order.action_confirm()
        except Exception as exc:
            _logger.warning('action_confirm on %s failed: %s', order.id, exc)
        try:
            suffix = _clean_suffix(transaction_code)
            request.env['ir.model.data'].sudo().create({
                'module': 'namlah_sale_order',
                'name': suffix,
                'model': 'sale.order',
                'res_id': order.id,
                'noupdate': True,
            })
        except Exception as exc:
            _logger.warning('ir.model.data skip for %s: %s', transaction_code, exc)

        self._save_cart([])
        return request.redirect(f'/namlah/struk-member/{order.id}?msg=Pesanan%20tersimpan')

    # ------------------------------------------------------------------
    # Struk & riwayat pesanan (milik sendiri)
    # ------------------------------------------------------------------
    @http.route('/namlah/struk-member/<int:order_id>', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def member_struk(self, order_id, msg=None, style=None, **kwargs):
        actor = self._actor()
        order = request.env['sale.order'].sudo().search([
            ('id', '=', order_id),
            ('x_namlah_koloni_code', '=', actor['koloni_code']),
            ('x_namlah_semut_id', '=', actor['semut_id']),
        ], limit=1)
        if not order:
            return request.render('namlah_portal_member.member_struk', {
                'page_name': 'namlah_pesanan',
                'actor': actor,
                'order': None,
                'error': 'Pesanan tidak ditemukan.',
                'message': '',
                'message_style': 'err',
            }, status=404)
        lines = [{
            'name': l.name,
            'qty': l.product_uom_qty,
            'price_label': _format_rupiah(l.price_unit),
            'subtotal_label': _format_rupiah(l.price_subtotal),
        } for l in order.order_line]
        note = _plain(order.note).strip()
        payment = '—'
        note_lines = []
        for chunk in note.splitlines():
            if chunk.lower().startswith('pembayaran:'):
                payment = chunk.split(':', 1)[1].strip()
            else:
                note_lines.append(chunk)
        wa_text = '\n'.join([
            '*STRUK - Namlah Lokalmart*',
            f'No: {order.name}',
            f'Pembeli: {order.partner_id.name}',
            '',
            *[f'{l["qty"]:g} x {l["name"]} = {_format_rupiah(l["subtotal_label"])}' for l in lines],
            '',
            f'*TOTAL: {_format_rupiah(order.amount_total)}*',
            f'Pembayaran: {payment}',
        ])
        wa_link = 'https://wa.me/' + _normalize_wa(order.partner_id.phone) + '?text=' + quote(wa_text)
        return request.render('namlah_portal_member.member_struk', {
            'page_name': 'namlah_pesanan',
            'actor': actor,
            'order': {
                'id': order.id,
                'name': order.name,
                'date': order.date_order.strftime('%d %B %Y %H:%M') if order.date_order else '',
                'customer': order.partner_shipping_id.name if order.partner_shipping_id else order.partner_id.name,
                'phone': order.partner_shipping_id.phone if order.partner_shipping_id else order.partner_id.phone,
                'address': order.partner_shipping_id.street if order.partner_shipping_id else order.partner_id.street,
                'amount_label': _format_rupiah(order.amount_total),
                'lines': lines,
                'payment': payment,
                'note': '\n'.join(note_lines),
                'wa_link': wa_link,
                'state': order.state,
            },
            'error': '',
            'message': (msg or '').strip()[:120],
            'message_style': 'ok' if (style or 'ok') == 'ok' else 'err',
        })

    @http.route('/namlah/pesanan', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def member_orders(self, **kwargs):
        actor = self._actor()
        rows = request.env['sale.order'].sudo().search([
            ('x_namlah_koloni_code', '=', actor['koloni_code']),
            ('x_namlah_semut_id', '=', actor['semut_id']),
        ], limit=30, order='date_order desc')
        orders = [{
            'id': r.id,
            'name': r.name,
            'date': r.date_order.strftime('%d %b %Y %H:%M') if r.date_order else '',
            'amount_label': _format_rupiah(r.amount_total),
            'state': r.state,
        } for r in rows]
        return request.render('namlah_portal_member.pesanan_page', {
            'page_name': 'namlah_pesanan',
            'actor': actor,
            'orders': orders,
        })
