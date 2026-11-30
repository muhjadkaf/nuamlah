"""Kasir (Agen LokalMart) API — GET riwayat + POST transaksi.

Kontrak body sama dengan `namlah-superapp` (app/api/cashier/orders):
POST { deliveryCustomerName*, deliveryPhone, deliveryAddress, note?,
       transactionCode?, amount?, lines?: [{odooId, name?, qty, priceUnit}], buyerId? }

Juga melayani kontak pembeli (GET/POST/PUT) dan detail transaksi (GET)
yang dipakai layar kontak dan struk Flutter.
"""
import logging
from datetime import date, datetime, timezone

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    ensure_cashier_project_task, ensure_external_id, get_actor, is_admin,
    is_ratu_or_admin, json_error, json_ok, read_json_body, resolve_external_id,
    service_env, upsert_koloni_partner,
    course_completed, KASIR_COURSE_NAME,
)

_logger = logging.getLogger(__name__)

KASIR_ROLES = ['kasir', 'agen', 'admin', 'ratu']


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


def _require_cashier_role(actor):
    """Gate kasir/agen (+ ratu/admin) untuk kontak & detail order.

    Mengembalikan respons error atau None bila actor diizinkan.
    """
    role = (actor.get('roleCode') or '').lower()
    if role not in KASIR_ROLES and not is_ratu_or_admin(actor):
        return json_error(403, 'Role akun Anda belum terdaftar sebagai Kasir.')
    if role in ('kasir', 'agen') and not course_completed(actor.get('partnerId'), KASIR_COURSE_NAME):
        return json_error(403, 'Onboarding Wajib Kasir belum selesai — buka kursus /slides/5 dan lulus kuisnya.')
    return None


def _contact_json(partner, source, can_edit):
    """Peta res.partner -> bentuk KasirContact yang dipakai klien Flutter."""
    lat = partner.x_namlah_latitude if isinstance(partner.x_namlah_latitude, (int, float)) else None
    lng = partner.x_namlah_longitude if isinstance(partner.x_namlah_longitude, (int, float)) else None
    return {
        'id': partner.id,
        'name': partner.name or '',
        'phone': partner.phone or '',
        'address': partner.street or '',
        'kind': partner.x_namlah_partner_kind or 'contact',
        'semutId': partner.x_namlah_semut_id or '',
        'source': source,
        'canEdit': bool(can_edit),
        'latitude': lat,
        'longitude': lng,
    }


def _contact_coordinates(body):
    """Koordinat hanya dipakai bila latitude DAN longitude keduanya ada."""
    try:
        lat = float(body['latitude']) if body.get('latitude') not in (None, '') else None
        lng = float(body['longitude']) if body.get('longitude') not in (None, '') else None
    except (TypeError, ValueError):
        return None, None
    return (lat, lng) if lat is not None and lng is not None else (None, None)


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
            ('x_namlah_role_code', 'in', ['kasir', 'agen']),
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
        if role in ('kasir', 'agen') and not course_completed(actor.get('partnerId'), KASIR_COURSE_NAME):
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

    # ---------------------------------------------------------- GET contacts
    @namlah_route('/api/cashier/contacts', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def contacts(self):
        """Kontak pembeli milik agen + kontak koloni (atau global untuk admin)."""
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        gate = _require_cashier_role(actor)
        if gate:
            return gate

        env = service_env()
        q = (request.httprequest.args.get('q') or '').strip()
        q_domain = []
        if q:
            q_domain = ['|', '|', ('name', 'ilike', q), ('phone', 'ilike', q), ('street', 'ilike', q)]

        if is_admin(actor):
            rows = env['res.partner'].search([
                ('x_namlah_partner_kind', '=', 'buyer'),
            ] + q_domain, limit=200)
            contacts = [_contact_json(p, 'own', True) for p in rows]
            contacts.sort(key=lambda c: (c['name'].lower(), c['id']))
            return json_ok({'contacts': contacts, 'total': len(contacts)})

        koloni_partner = upsert_koloni_partner(actor['koloniCode'], actor.get('wilayahCode') or '')
        if not koloni_partner:
            return json_error(500, 'Koloni partner belum tersedia.')
        own = env['res.partner'].search([
            ('parent_id', '=', koloni_partner.id),
            ('x_namlah_partner_kind', '=', 'buyer'),
            ('x_namlah_semut_id', '=', actor['semutId']),
        ] + q_domain, limit=200)
        koloni = env['res.partner'].search([
            ('parent_id', '=', koloni_partner.id),
            ('x_namlah_partner_kind', '!=', 'buyer'),
        ] + q_domain, limit=200)
        contacts = ([_contact_json(p, 'own', True) for p in own]
                    + [_contact_json(p, 'koloni', False) for p in koloni])
        contacts.sort(key=lambda c: (c['name'].lower(), c['id']))
        return json_ok({'contacts': contacts, 'total': len(contacts)})

    # ---------------------------------------------------------- POST contacts
    @namlah_route('/api/cashier/contacts', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def create_contact(self):
        """Buat pembeli baru di bawah koloni actor."""
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        gate = _require_cashier_role(actor)
        if gate:
            return gate

        body = read_json_body()
        name = str(body.get('name') or '').strip()
        if not name:
            return json_error(400, 'Nama kontak wajib diisi.')
        phone = str(body.get('phone') or '').strip()
        address = str(body.get('address') or '').strip()
        lat, lng = _contact_coordinates(body)

        env = service_env()
        koloni_partner = None
        if not is_admin(actor):
            koloni_partner = upsert_koloni_partner(actor['koloniCode'], actor.get('wilayahCode') or '')
            if not koloni_partner:
                return json_error(500, 'Koloni partner belum tersedia.')
        values = {
            'name': name,
            'parent_id': koloni_partner.id if koloni_partner else False,
            'type': 'delivery',
            'x_namlah_partner_kind': 'buyer',
            'x_namlah_semut_id': actor['semutId'],
            'x_namlah_koloni_code': actor['koloniCode'],
            'phone': phone or False,
            'street': address or False,
        }
        if lat is not None:
            values.update({
                'x_namlah_latitude': lat,
                'x_namlah_longitude': lng,
            })
        partner = env['res.partner'].create(values)
        return json_ok({'contact': _contact_json(partner, 'own', True)})

    # ---------------------------------------------------------- PUT contact
    @namlah_route('/api/cashier/contacts/<int:contact_id>', type='http', auth='none', methods=['PUT'], csrf=False, peran=['member'], scope=['koloni'])
    def update_contact(self, contact_id):
        """Ubah hanya field kontak yang dikirim, milik actor sendiri."""
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        gate = _require_cashier_role(actor)
        if gate:
            return gate

        env = service_env()
        domain = [('id', '=', contact_id), ('x_namlah_partner_kind', '=', 'buyer')]
        koloni_partner = None
        if not is_admin(actor):
            koloni_partner = upsert_koloni_partner(actor['koloniCode'], actor.get('wilayahCode') or '')
            if not koloni_partner:
                return json_error(500, 'Koloni partner belum tersedia.')
            domain += [
                ('x_namlah_semut_id', '=', actor['semutId']),
                ('parent_id', '=', koloni_partner.id),
            ]
        partner = env['res.partner'].search(domain, limit=1)
        if not partner:
            return json_error(404, 'Kontak tidak ditemukan atau bukan milik akun ini.')

        body = read_json_body()
        values = {}
        if 'name' in body:
            values['name'] = str(body.get('name') or '').strip() or partner.name
        if 'phone' in body:
            values['phone'] = str(body.get('phone') or '').strip() or False
        if 'address' in body:
            values['street'] = str(body.get('address') or '').strip() or False
        lat, lng = _contact_coordinates(body)
        if lat is not None:
            values.update({
                'x_namlah_latitude': lat,
                'x_namlah_longitude': lng,
            })
        if values:
            partner.write(values)
        return json_ok({'contact': _contact_json(partner, 'own', True)})

    # ---------------------------------------------------------- GET detail
    @namlah_route('/api/cashier/orders/<int:order_id>', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def order_detail(self, order_id):
        """Detail sale.order kasir/agen untuk struk dari tab riwayat."""
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        gate = _require_cashier_role(actor)
        if gate:
            return gate

        domain = [
            ('id', '=', order_id),
            ('x_namlah_koloni_code', '=', actor['koloniCode']),
            ('x_namlah_role_code', 'in', ['kasir', 'agen']),
        ]
        if not is_ratu_or_admin(actor):
            domain.append(('x_namlah_semut_id', '=', actor['semutId']))
        row = service_env()['sale.order'].search(domain, limit=1)
        if not row:
            return json_error(404, 'Transaksi tidak ditemukan.')

        buyer = row.partner_shipping_id
        lines = []
        for line in row.order_line:
            product = line.product_id
            base_price = product.list_price if product and product.list_price else line.price_unit
            lines.append({
                'name': line.name or (product.name if product else ''),
                'basePrice': float(base_price or 0.0),
                'sellPrice': float(line.price_unit or 0.0),
                'qty': int(line.product_uom_qty or 0),
            })

        return json_ok({'order': {
            'saleOrderId': row.id,
            'name': row.name or f'SO-{row.id}',
            'date': row.date_order.isoformat() if row.date_order else '',
            'agentName': actor['name'],
            'semutId': row.x_namlah_semut_id or actor['semutId'],
            'koloniCode': row.x_namlah_koloni_code or '',
            'buyerName': (buyer.name or 'Umum') if buyer else 'Umum',
            'buyerPhone': (buyer.phone or '') if buyer else '',
            'buyerAddress': (buyer.street or '') if buyer else '',
            'lines': lines,
            'paymentMethod': row.x_namlah_plan_code or 'Tunai',
            'note': row.note or '',
            'amountTotal': row.amount_total or 0.0,
        }})
