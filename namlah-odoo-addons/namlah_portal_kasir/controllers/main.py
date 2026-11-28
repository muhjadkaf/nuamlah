import json
import logging
import re
import time
from urllib.parse import quote

from odoo import fields, http
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import KASIR_COURSE_NAME, course_completed

_logger = logging.getLogger(__name__)

MEGA_CODE = 'mega_lokalkaryabakti'
BASIS_KOLONI = [MEGA_CODE, 'koloni_mitramart']
KASIR_ROLES = ('kasir', 'admin', 'ratu')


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
    """Odoo menyimpan `note` sebagai HTML — setrip tag untuk tampilan struk."""
    return re.sub(r'<[^>]+>', '\n', str(html or ''))


class NamlahPortalKasir(http.Controller):

    # ------------------------------------------------------------------
    # Context helpers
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
        roles = []
        for row in memberships:
            if row.x_role_code and row.x_role_code not in roles:
                roles.append(row.x_role_code)
        if not roles and partner.x_namlah_role_code:
            roles = [partner.x_namlah_role_code]
        koloni_name = koloni_code
        if koloni_code:
            koloni = request.env['res.partner'].sudo().search(
                [('x_namlah_koloni_code', '=', koloni_code), ('x_namlah_is_koloni', '=', True)], limit=1,
            )
            if koloni:
                koloni_name = koloni.name
        return {
            'uid': user.id,
            'partner_id': partner.id,
            'name': partner.name or user.name or 'Kasir',
            'semut_id': partner.x_namlah_semut_id or partner.ref or '',
            'koloni_code': koloni_code,
            'koloni_name': koloni_name,
            'roles': [r.lower() for r in roles],
        }

    def _is_kasir(self, actor):
        return any(r in KASIR_ROLES for r in actor['roles'])

    def _guard_kasir(self, actor):
        """(allowed, reason) — kasir wajib onboarding; PIC/Admin bypass."""
        roles = actor.get('roles') or []
        if not any(r in KASIR_ROLES for r in roles):
            return False, None
        if any(r in ('ratu', 'admin') for r in roles):
            return True, None
        if not course_completed(actor.get('partner_id'), KASIR_COURSE_NAME):
            return False, (
                'Onboarding Wajib Kasir belum selesai. Buka /slides/5, '
                'selesaikan semua materi dan luluskan kuisnya — akses POS terbuka otomatis setelah lulus.'
            )
        return True, None

    def _koloni_partner(self, koloni_code):
        if not koloni_code:
            return request.env['res.partner'].sudo()
        return request.env['res.partner'].sudo().search(
            [('x_namlah_koloni_code', '=', koloni_code), ('x_namlah_is_koloni', '=', True)], limit=1,
        )

    def _published_lines(self, koloni_code):
        codes = list(dict.fromkeys(c for c in (koloni_code, *BASIS_KOLONI) if c))
        subs = request.env['x_namlah.product.submission'].sudo().search([
            ('x_status', '=', 'published'),
            ('x_sell_on_lokalmart', '=', True),
            ('x_koloni_code', 'in', codes),
            ('x_product_id', '!=', False),
        ], order='id desc', limit=200)
        lines = []
        for sub in subs:
            product = sub.x_product_id
            price = product.list_price if product.list_price else (sub.x_price or 0)
            lines.append({
                'product_id': product.id,
                'name': product.name or sub.x_name,
                'sku': sub.x_sku or product.default_code or '',
                'price': price,
                'price_int': int(round(float(price or 0))),
                'uom': 'Unit',
            })
        return lines

    def _recent_orders(self, koloni_code):
        rows = request.env['sale.order'].sudo().search([
            ('x_namlah_role_code', '=', 'kasir'),
            ('x_namlah_koloni_code', '=', koloni_code),
        ], limit=30, order='date_order desc')
        orders = []
        for row in rows:
            orders.append({
                'id': row.id,
                'name': row.name or f'SO-{row.id}',
                'date': row.date_order.strftime('%d %b %Y %H:%M') if row.date_order else '',
                'date_raw': str(row.date_order or ''),
                'amount': row.amount_total or 0.0,
                'amount_label': _format_rupiah(row.amount_total),
                'customer': row.partner_shipping_id.name if row.partner_shipping_id else 'Walk-in',
                'note': (row.note or '').strip(),
            })
        return orders

    def _summary(self, orders):
        today = fields.Date.today().strftime('%Y-%m-%d')
        today_orders = [o for o in orders if o['date_raw'].startswith(today)]
        return {
            'today_count': len(today_orders),
            'today_total': _format_rupiah(sum(o['amount'] for o in today_orders)),
            'listed_count': len(orders),
            'listed_total': _format_rupiah(sum(o['amount'] for o in orders)),
        }

    # ------------------------------------------------------------------
    # Transaction internals (mirror namlah_api cashier, colony-scoped)
    # ------------------------------------------------------------------
    def _get_or_create_delivery_partner(self, koloni_partner, name, phone, address):
        env = request.env['res.partner'].sudo()
        partner = env.search([('parent_id', '=', koloni_partner.id), ('name', '=', name)], limit=1)
        if partner:
            return partner
        return env.create({
            'name': name,
            'parent_id': koloni_partner.id,
            'type': 'delivery',
            'phone': phone or False,
            'street': address or False,
        })

    def _get_or_create_cashier_project_task(self, actor, wilayah=''):
        env = request.env
        koloni_code = actor['koloni_code']
        semut_id = actor['semut_id']
        company = env.company
        domain = [
            ('x_namlah_template_code', '=', 'cashier_transaction_flow'),
            ('x_namlah_koloni_code', '=', koloni_code),
        ]
        if company:
            domain.append(('company_id', '=', company.id))
        project = env['project.project'].sudo().search(domain, limit=1)
        wilayah_code = wilayah or koloni_code
        if not project:
            project = env['project.project'].namlah_ensure_project({
                'name': f'Kasir - Wilayah {koloni_code}',
                'company_id': company.id if company else False,
                'x_namlah_koloni_code': koloni_code,
                'x_lokal_wilayah_code': wilayah_code,
                'x_namlah_source_app': 'namlah-kasir',
                'x_namlah_template_code': 'cashier_transaction_flow',
                'x_namlah_plan_code': f'cashier_transaction_flow.{koloni_code}',
            })
        else:
            patch = {}
            if company and not project.company_id:
                patch['company_id'] = company.id
            if not project.x_lokal_wilayah_code:
                patch['x_lokal_wilayah_code'] = wilayah_code
            if patch:
                project.namlah_patch_project(patch)
        task = env['project.task'].sudo().search([
            ('x_namlah_template_code', '=', 'cashier_transaction_flow'),
            ('x_namlah_plan_code', '=', f'cashier_task.{koloni_code}.{semut_id}'),
        ], limit=1)
        if not task:
            task = env['project.task'].sudo().namlah_create_mission({
                'name': f'Kasir {semut_id}',
                'project_id': project.id,
                'company_id': project.company_id.id or (company.id if company else False),
                'x_namlah_semut_id': semut_id,
                'x_namlah_role_code': 'kasir',
                'x_namlah_koloni_code': koloni_code,
                'x_lokal_wilayah_code': wilayah_code,
                'x_namlah_source_app': 'namlah-kasir',
                'x_namlah_template_code': 'cashier_transaction_flow',
                'x_namlah_plan_code': f'cashier_task.{koloni_code}.{semut_id}',
                'x_namlah_mobile_status': 'synced',
                'x_namlah_proof_status': 'submitted',
            })
        return project, task

    def _order_lines_payload(self, lines):
        env = request.env['product.product'].sudo()
        product_ids = list({int(l['product_id']) for l in lines})
        products = env.search([('id', 'in', product_ids)])
        by_id = {p.id: p for p in products}
        missing = [str(i) for i in product_ids if i not in by_id]
        if missing:
            raise ValueError('Produk tidak ditemukan di Odoo: ID ' + ', '.join(missing))
        out = []
        for l in lines:
            product = by_id[int(l['product_id'])]
            out.append((0, 0, {
                'product_id': product.id,
                'name': product.name,
                'product_uom_qty': float(l['qty']),
                'price_unit': float(l['price']),
                'product_uom_id': product.uom_id.id if product.uom_id else False,
            }))
        return out

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------
    @http.route('/namlah/kasir', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def kasir_home(self, msg=None, style=None, **kwargs):
        actor = self._actor()
        allowed, reason = self._guard_kasir(actor)
        if not allowed:
            return request.render('namlah_portal_kasir.kasir_forbidden', {
                'page_name': 'namlah_kasir_forbidden',
                'message': reason,
            }, status=403)
        orders = self._recent_orders(actor['koloni_code'])
        summary = self._summary(orders)
        return request.render('namlah_portal_kasir.kasir_home', {
            'page_name': 'namlah_kasir',
            'actor': actor,
            'orders': orders[:10],
            'summary': summary,
            'message': (msg or '').strip()[:200],
            'message_style': 'ok' if (style or 'ok') == 'ok' else 'err',
        })

    @http.route('/namlah/kasir/transaksi', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def kasir_form(self, **kwargs):
        actor = self._actor()
        allowed, reason = self._guard_kasir(actor)
        if not allowed:
            return request.render('namlah_portal_kasir.kasir_forbidden', {
                'page_name': 'namlah_kasir_forbidden',
                'message': reason,
            }, status=403)
        transaction_code = f'cashier.{actor["koloni_code"]}.{actor["semut_id"]}.{int(time.time() * 1000)}'
        return request.render('namlah_portal_kasir.kasir_transaksi', {
            'page_name': 'namlah_kasir_transaksi',
            'actor': actor,
            'products': self._published_lines(actor['koloni_code']),
            'transaction_code': transaction_code,
            'payments': ['Tunai', 'QRIS', 'Transfer', 'Kartu'],
            'error': '',
            'form': {},
        })

    @http.route('/namlah/kasir/transaksi', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def kasir_submit(self, lines_json=None, deliveryCustomerName=None, deliveryPhone=None,
                     deliveryAddress=None, note=None, payment=None, transactionCode=None, **kwargs):
        actor = self._actor()
        allowed, reason = self._guard_kasir(actor)
        if not allowed:
            return request.redirect('/namlah/kasir')

        customer = (deliveryCustomerName or '').strip()
        phone = (deliveryPhone or '').strip()
        address = (deliveryAddress or '').strip()
        note = (note or '').strip()
        payment = (payment or 'Tunai').strip()
        transaction_code = (transactionCode or f'cashier.{actor["koloni_code"]}.x.{int(time.time() * 1000)}').strip()

        try:
            raw_lines = json.loads(lines_json or '[]')
        except (TypeError, ValueError):
            raw_lines = []
        lines = []
        for entry in raw_lines:
            try:
                pid = int(entry.get('product_id') or 0)
                qty = float(entry.get('qty') or 0)
                price = float(entry.get('price') or 0)
            except (TypeError, ValueError, AttributeError):
                continue
            if pid > 0 and qty > 0 and price >= 0:
                lines.append({'product_id': pid, 'qty': qty, 'price': price})

        amount = sum(l['qty'] * l['price'] for l in lines)

        def _error(msg):
            return request.render('namlah_portal_kasir.kasir_transaksi', {
                'page_name': 'namlah_kasir_transaksi',
                'actor': actor,
                'products': self._published_lines(actor['koloni_code']),
                'transaction_code': transaction_code,
                'payments': ['Tunai', 'QRIS', 'Transfer', 'Kartu'],
                'error': msg,
                'form': {
                    'customer': customer, 'phone': phone, 'address': address,
                    'note': note, 'payment': payment,
                },
            }, status=400)

        if not customer:
            return _error('Nama pembeli wajib diisi.')
        if not lines or amount <= 0:
            return _error('Minimal satu baris produk dengan qty > 0 dan total > 0.')

        koloni_partner = self._koloni_partner(actor['koloni_code'])
        if not koloni_partner:
            return _error('Partner koloni belum tersedia. Hubungi admin.')

        # Idempotensi: transaction_code (client_order_ref) yang sama -> balas struk yang sama
        existing = request.env['sale.order'].sudo().search([
            ('client_order_ref', '=', transaction_code),
            ('x_namlah_koloni_code', '=', actor['koloni_code']),
        ], limit=1)
        if existing:
            return request.redirect(f'/namlah/kasir/struk/{existing.id}?msg=Transaksi%20ini%20sudah%20tercatat')

        try:
            order_line = self._order_lines_payload(lines)
        except ValueError as exc:
            return _error(str(exc))

        delivery_partner = self._get_or_create_delivery_partner(koloni_partner, customer, phone, address)
        project, task = self._get_or_create_cashier_project_task(actor)
        external_suffix = _clean_suffix(transaction_code)
        full_note = f'Pembayaran: {payment}' + (f'\n{note}' if note else '')

        order = request.env['sale.order'].sudo().create({
            'partner_id': koloni_partner.id,
            'partner_shipping_id': delivery_partner.id,
            'partner_invoice_id': delivery_partner.id,
            'origin': task.name,
            'client_order_ref': transaction_code,
            'x_namlah_semut_id': actor['semut_id'],
            'x_namlah_role_code': 'kasir',
            'x_namlah_koloni_code': actor['koloni_code'],
            'x_namlah_source_app': 'namlah-kasir',
            'x_namlah_template_code': 'cashier_transaction_flow',
            'x_namlah_plan_code': transaction_code,
            'x_namlah_project_id': project.id,
            'x_namlah_task_id': task.id,
            'note': full_note,
            'order_line': order_line,
        })
        task.write({'x_namlah_sale_order_id': order.id})
        task.message_post(
            body=f'Transaksi kasir portal: sale.order {order.name} ({transaction_code}), nilai {amount:.0f}, kirim ke {customer}.',
            subtype_xmlid='mail.mt_note',
        )
        try:
            request.env['ir.model.data'].sudo().create({
                'module': 'namlah_sale_order',
                'name': external_suffix,
                'model': 'sale.order',
                'res_id': order.id,
                'noupdate': True,
            })
        except Exception as exc:  # noupdate / race: tidak menggagalkan transaksi
            _logger.warning('ir.model.data skip for %s: %s', external_suffix, exc)

        return request.redirect(f'/namlah/kasir/struk/{order.id}?msg=Transaksi%20tersimpan')

    @http.route('/namlah/kasir/struk/<int:order_id>', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def kasir_struk(self, order_id, msg=None, style=None, **kwargs):
        actor = self._actor()
        allowed, reason = self._guard_kasir(actor)
        if not allowed:
            return request.render('namlah_portal_kasir.kasir_forbidden', {
                'page_name': 'namlah_kasir_forbidden',
                'message': reason,
            }, status=403)
        order = request.env['sale.order'].sudo().search([
            ('id', '=', order_id),
            ('x_namlah_koloni_code', '=', actor['koloni_code']),
        ], limit=1)
        if not order:
            return request.render('namlah_portal_kasir.kasir_struk', {
                'page_name': 'namlah_kasir_struk',
                'actor': actor,
                'order': None,
                'error': 'Transaksi tidak ditemukan di wilayah Anda.',
                'message': '',
                'message_style': 'err',
            }, status=404)

        lines = []
        for line in order.order_line:
            lines.append({
                'name': line.name,
                'qty': line.product_uom_qty,
                'price': line.price_unit,
                'subtotal': line.price_subtotal,
                'price_label': _format_rupiah(line.price_unit),
                'subtotal_label': _format_rupiah(line.price_subtotal),
            })
        note = _plain(order.note).strip()
        payment = 'Tunai'
        note_lines = []
        for idx, chunk in enumerate(note.splitlines()):
            if chunk.lower().startswith('pembayaran:'):
                payment = chunk.split(':', 1)[1].strip()
            else:
                note_lines.append(chunk)
        wa_text = '\n'.join([
            '*STRUK KASIR - Namlah Lokalmart*',
            f'Agen: {actor["name"]} ({actor["semut_id"]})',
            f'No: {order.name}',
            f'Pembeli: {order.partner_shipping_id.name if order.partner_shipping_id else "Walk-in"}',
            '',
            *[f'{l["qty"]:g} x {l["name"]} = {_format_rupiah(l["subtotal"])}' for l in lines],
            '',
            f'*TOTAL: {_format_rupiah(order.amount_total)}*',
            f'Pembayaran: {payment}',
            *note_lines,
        ])
        wa_link = 'https://wa.me/' + _normalize_wa(order.partner_shipping_id.phone if order.partner_shipping_id else '') + '?text=' + quote(wa_text)
        return request.render('namlah_portal_kasir.kasir_struk', {
            'page_name': 'namlah_kasir_struk',
            'actor': actor,
            'order': {
                'id': order.id,
                'name': order.name,
                'date': order.date_order.strftime('%d %B %Y %H:%M') if order.date_order else '',
                'customer': order.partner_shipping_id.name if order.partner_shipping_id else 'Walk-in',
                'phone': order.partner_shipping_id.phone if order.partner_shipping_id else '',
                'address': order.partner_shipping_id.street if order.partner_shipping_id else '',
                'amount_label': _format_rupiah(order.amount_total),
                'lines': lines,
                'payment': payment,
                'note': '\n'.join(note_lines),
                'wa_link': wa_link,
            },
            'error': '',
            'message': (msg or '').strip()[:200],
            'message_style': 'ok' if (style or 'ok') == 'ok' else 'err',
        })
