"""Kasir (Agen LokalMart) API — GET riwayat + POST transaksi.

Kontrak body sama dengan `namlah-superapp` (app/api/cashier/orders):
POST { deliveryCustomerName*, deliveryPhone, deliveryAddress, note?,
       transactionCode?, amount?, lines?: [{odooId, name?, qty, priceUnit}], buyerId? }
"""
import logging
from datetime import date, datetime, timezone

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    ensure_cashier_project_task, ensure_external_id, get_actor, is_ratu_or_admin,
    json_error, json_ok, read_json_body, resolve_external_id,
    service_env, upsert_koloni_partner,
    course_completed, KASIR_COURSE_NAME,
)

_logger = logging.getLogger(__name__)

KASIR_ROLES = ['kasir', 'admin', 'ratu']


def _amount(value):
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value or '').replace(',', '.')
    num = ''.join(ch for ch in text if (ch.isdigit() or ch in '.-'))
    try:
        return float(num) if num else 0.0
    except ValueError:
        return 0.0


def _clean_suffix(value):
    out = ''.join(ch if ch.isalnum() or ch in '_.' else '_' for ch in str(value).lower())
    while '__' in out:
        out = out.replace('__', '_')
    return out.strip('_')


def _parse_lines(raw):
    if not isinstance(raw, list):
        return []
    lines = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        try:
            odoo_id = int(entry.get('odooId') or 0)
            qty = float(entry.get('qty') or 0)
            price = float(entry.get('priceUnit') or 0)
        except (TypeError, ValueError):
            continue
        if odoo_id <= 0 or qty <= 0 or price < 0:
            continue
        lines.append({
            'odooId': odoo_id,
            'name': str(entry.get('name') or '').strip()[:200] or None,
            'qty': qty,
            'priceUnit': price,
        })
    return lines


def _get_or_create_delivery_partner(koloni_partner, name, phone, address):
    env = service_env()
    partner = env['res.partner'].search([
        ('parent_id', '=', koloni_partner.id),
        ('name', '=', name),
    ], limit=1)
    if partner:
        return partner
    return env['res.partner'].create({
        'name': name,
        'parent_id': koloni_partner.id,
        'type': 'delivery',
        'phone': phone or False,
        'street': address or False,
    })


def _get_or_create_cashier_project_and_task(actor, koloni_partner_wilayah):
    """Wrapper tipis — logikanya ada di helpers.ensure_cashier_project_task."""
    return ensure_cashier_project_task(
        service_env(),
        actor.get('koloniCode') or '',
        actor.get('semutId') or '',
        wilayah=koloni_partner_wilayah or '',
    )


def _get_or_create_kasir_product():
    env = service_env()
    product = env['product.product'].search([('default_code', '=', 'NAMLAH-KASIR-TRX')], limit=1)
    if product:
        return product
    return env['product.product'].create({
        'name': 'Namlah Transaksi Kasir',
        'default_code': 'NAMLAH-KASIR-TRX',
        'type': 'service',
        'sale_ok': True,
        'purchase_ok': False,
        'list_price': 0,
    })


class NamlahKasir(http.Controller):
    # ---------------------------------------------------------- GET list
    @namlah_route('/api/cashier/orders', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def orders(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        role = (actor.get('roleCode') or '').lower()
        if role in KASIR_ROLES and role not in ('ratu', 'admin') and not course_completed(actor.get('partnerId'), KASIR_COURSE_NAME):
            return json_error(403, 'Onboarding Wajib Kasir belum selesai — buka kursus /slides/5 dan lulus kuisnya.')

        rows = service_env()['sale.order'].search([
            ('x_namlah_role_code', '=', 'kasir'),
            ('x_namlah_koloni_code', '=', actor['koloniCode']),
        ], limit=30, order='date_order desc')

        orders = []
        for row in rows:
            customer = row.partner_shipping_id.name if row.partner_shipping_id else 'Walk-in'
            note_text = (row.note or '').strip()
            orders.append({
                'id': row.id,
                'name': row.name or f'SO-{row.id}',
                'dateOrder': row.date_order.strftime('%Y-%m-%d %H:%M:%S') if row.date_order else '',
                'amountTotal': row.amount_total or 0.0,
                'customerName': customer,
                'note': note_text,
                'planCode': row.x_namlah_plan_code or '',
            })

        today = date.today().isoformat()

        today_orders = [o for o in orders if str(o['dateOrder']).startswith(today)]
        return json_ok({
            'orders': orders,
            'summary': {
                'todayCount': len(today_orders),
                'todayTotal': sum(o['amountTotal'] for o in today_orders),
                'totalListed': sum(o['amountTotal'] for o in orders),
                'countListed': len(orders),
            },
        })

    # ---------------------------------------------------------- POST create
    @namlah_route('/api/cashier/orders', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def create_order(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni. Login ulang atau hubungi Ratu Koloni.')
        role = (actor.get('roleCode') or '').lower()
        if role not in KASIR_ROLES and not is_ratu_or_admin(actor):
            return json_error(403, 'Role akun Anda belum terdaftar sebagai Kasir.')
        if role in ('kasir',) and not course_completed(actor.get('partnerId'), KASIR_COURSE_NAME):
            return json_error(403, 'Onboarding Wajib Kasir belum selesai — buka kursus /slides/5 dan lulus kuisnya.')

        body = read_json_body()
        delivery_name = str(body.get('deliveryCustomerName') or '').strip()
        delivery_phone = str(body.get('deliveryPhone') or '').strip()
        delivery_address = str(body.get('deliveryAddress') or '').strip()
        note = str(body.get('note') or '').strip()
        transaction_code = str(body.get('transactionCode') or '').strip()

        lines = _parse_lines(body.get('lines'))
        amount = sum(l['qty'] * l['priceUnit'] for l in lines) if lines else _amount(body.get('amount'))

        if not delivery_name or amount <= 0:
            return json_error(400, 'Nama penerima dan amount > 0 wajib diisi untuk transaksi kasir real.')

        transaction_code = transaction_code or f'cashier.{actor["koloniCode"]}.{actor["semutId"]}.{int(datetime.now(timezone.utc).timestamp() * 1000)}'
        external_suffix = _clean_suffix(transaction_code)

        # Idempotensi: transaksi pernah dibuat? kembalikan yang sama.
        existing = resolve_external_id('namlah_sale_order', external_suffix, 'sale.order')
        if existing:
            return json_ok({'saleOrderId': existing, 'bridge': {'ok': True, 'mode': 'executed', 'message': 'idempotent', 'records': [{'model': 'sale.order', 'id': existing, 'externalId': f'namlah_sale_order.{external_suffix}'}]}})

        env = service_env()
        koloni_partner = upsert_koloni_partner(actor['koloniCode'], actor.get('wilayahCode') or '')
        if not koloni_partner:
            return json_error(500, 'Koloni partner belum tersedia.')

        # Partner pengiriman
        buyer_id_raw = body.get('buyerId')
        try:
            buyer_id = int(buyer_id_raw) if buyer_id_raw not in (None, '', False) else None
        except (TypeError, ValueError):
            buyer_id = None
        if buyer_id and buyer_id <= 0:
            buyer_id = None
        if buyer_id:
            owned = env['res.partner'].search([
                ('id', '=', buyer_id),
                ('x_namlah_semut_id', '=', actor['semutId']),
                ('x_namlah_partner_kind', '=', 'buyer'),
                ('active', '=', True),
            ], limit=1)
            if not owned:
                return json_error(403, 'Pembeli tidak ditemukan atau bukan milik akun agen ini.')
            delivery_partner = owned
        else:
            delivery_partner = _get_or_create_delivery_partner(koloni_partner, delivery_name, delivery_phone, delivery_address)

        project, task = _get_or_create_cashier_project_and_task(actor, actor.get('wilayahCode') or '')

        # Baris produk
        order_line = []
        if lines:
            product_ids = list({l['odooId'] for l in lines})
            products = env['product.product'].search([('id', 'in', product_ids)])
            if len(products) != len(product_ids):
                found = products.ids
                missing = [str(i) for i in product_ids if i not in found]
                return json_error(400, f'Produk tidak ditemukan di Odoo: ID {", ".join(missing)}. Muat ulang katalog lalu coba lagi.')
            for line in lines:
                product = products.filtered(lambda p: p.id == line['odooId'])
                order_line.append((0, 0, {
                    'product_id': product.id,
                    'name': line['name'] or product.name,
                    'product_uom_qty': line['qty'],
                    'price_unit': line['priceUnit'],
                    'product_uom_id': product.uom_id.id if product.uom_id else False,
                }))
        else:
            product = _get_or_create_kasir_product()
            order_line.append((0, 0, {
                'product_id': product.id,
                'name': note or f'Transaksi kasir {actor["semutId"]}',
                'product_uom_qty': 1,
                'price_unit': amount,
            }))

        order = env['sale.order'].create({
            'partner_id': koloni_partner.id,
            'partner_shipping_id': delivery_partner.id,
            'partner_invoice_id': delivery_partner.id,
            'origin': task.name,
            'client_order_ref': transaction_code,
            'x_namlah_semut_id': actor['semutId'],
            'x_namlah_role_code': 'kasir',
            'x_namlah_koloni_code': actor['koloniCode'],
            'x_namlah_source_app': 'namlah-kasir',
            'x_namlah_template_code': 'cashier_transaction_flow',
            'x_namlah_plan_code': transaction_code,
            'x_namlah_project_id': project.id,
            'x_namlah_task_id': task.id,
            'note': note or False,
            'order_line': order_line,
        })

        ensure_external_id('namlah_sale_order', external_suffix, 'sale.order', order.id)
        task.write({'x_namlah_sale_order_id': order.id})
        task.message_post(
            body=f'Transaksi kasir dibuat: sale.order {order.name} ({transaction_code}), nilai {amount:.0f}, kirim ke {delivery_name}.',
            subtype_xmlid='mail.mt_note',
        )

        return json_ok({
            'saleOrderId': order.id,
            'bridge': {
                'ok': True,
                'mode': 'executed',
                'message': 'Synced 1 record(s) to Odoo.',
                'records': [{'model': 'sale.order', 'id': order.id, 'externalId': f'namlah_sale_order.{external_suffix}'}],
            },
        })
