"""Checkout app (Namlah/LokalMart) — mesin native Odoo (sale + pricelist + payment).

Keputusan owner 2026-11-14 (adendum Perencanaan-Lokalmart §10 & Keputusan 22):

- Checkout tetap dari app (Flutter), tapi mesinnya alur eCommerce Odoo native:
  ``sale.order`` -> ``action_confirm`` -> (sale_stock: reservasi stok) -> invoice manual/otomatis.
- Harga siang/malam = pemilihan pricelist otomatis di AWAL order berdasarkan aturan
  jam buka (``/api/store/status`` semantics). Pricelist siang/malam di-seed oleh
  ``lokalmart_company`` (yang mengisi item/formula = admin via backend; formula final
  masih menunggu keputusan owner — §10).
- Pembayaran: COD/Tunai ke Kurir, Bayar di Kasir, Transfer (manual), atau Xendit
  (QRIS/e-wallet/VA — payment acquirer ``payment_xendit``, webhook resmi Odoo).

Kontrak request ``POST /api/checkout`` (body JSON)::

  items: [{productId, qty}]      — productId = id product.product (hasil Terbitkan Master)
  fulfillment: 'deliver' | 'pickup'
  shipName, shipPhone, shipAddress
  note?: string
  clientRef?: string             — idempotency key (disarankan `flutter.<epoch36>.<rand>`)
  newCustomerName/Phone/Address? — pesan atas nama pelanggan lain (Kasir/Ratu)
  paymentMethod?: 'cod' | 'cash' | 'transfer' | 'qris' | 'xendit' | 'ewallet'   (default 'cod')
                  'ewallet' = potong saldo E-Wallet Namlah (loyalty, 1 poin = 1 IDR);
                  saldo wajib >= total order, dipotong otomatis saat konfirmasi
  paymentChannel?: string        — channel Xendit, mis. 'qris' (default), 'ovo', 'dana', 'shopeepay', 'bank_bca'

Response sukses::

  {ok, saleOrderId, saleOrderName, clientRef, total, currency, priceKind, state,
   payment: {method, status, label, reference?, redirectUrl?}, invoices: [...]}

ADR-002 (D1/§11.1): pembukuan memakai SATU company (Yayasan). Pricelist
LokalMart dipilih dari kode koloni/department + membership aktif, bukan dari
company koloni. ``x_lokalmart_company_id`` hanya mirror transisi §7.5
(sunset 2026-12-31) dan bukan discriminator koloni.
"""
import logging
import re
import time
from collections import defaultdict
from datetime import datetime, timedelta

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    ensure_external_id,
    get_actor,
    json_error,
    json_ok,
    read_json_body,
    service_env,
)
from .store import GMT_JAKARTA_OFFSET_HOURS, _effective, _in_window, _schedule_open

_logger = logging.getLogger(__name__)

MEGA_CODE = 'mega_lokalkaryabakti'
MITRAMART_KOLONI = 'koloni_mitramart'

PAYMENT_LABELS = {
    'cod': 'COD / Tunai ke Kurir',
    'cash': 'Bayar di Kasir (Tunai)',
    'transfer': 'Transfer',
    'qris': 'QRIS (Xendit)',
    'xendit': 'Xendit (QRIS/e-wallet/VA)',
    'ewallet': 'E-Wallet Namlah (saldo)',
}
XENDIT_METHODS = ('qris', 'xendit')


def _sanitize_ref(value):
    return re.sub(r'[^a-z0-9_.-]', '_', (value or '').lower()).strip('._-')[:60]


def _sanitize_xmlid_name(value):
    return re.sub(r'[^a-z0-9_]', '_', (value or '').lower()).strip('_')[:60]


def _ledger_company(env):
    """Satu company pembukuan (Yayasan) — ADR-002 D1/§11.1.

    ADR-002 §7.5 transitional: dipakai sebagai mirror ledger, BUKAN pembeda
    koloni. Sunset: 2026-12-31.
    """
    return (env.ref('base.main_company', raise_if_not_found=False)
            or env.company
            or env['res.company'].sudo().search([], limit=1))


def _price_kind_now(env, koloni_partner, ledger=None):
    """Tentukan siang/malam server-side (klien tidak dipercaya)."""
    now_utc = datetime.utcnow()  # Datetime Odoo = UTC naive
    now = now_utc + timedelta(hours=GMT_JAKARTA_OFFSET_HOURS)
    company = ledger or _ledger_company(env)
    mode, open_hour, close_hour, maint_start, maint_end, _note = _effective(koloni_partner, company)
    if mode == 'always_open':
        return 'siang'
    if mode == 'always_closed':
        return 'malam'
    if mode == 'maintenance' and _in_window(now_utc, maint_start, maint_end):
        return 'malam'
    is_open = _schedule_open(now.hour + now.minute / 60.0, open_hour, close_hour)
    return 'siang' if is_open else 'malam'


def _koloni_context(env, koloni_code):
    """ADR-002 D2/D3/D6: kode koloni dari department + membership aktif.

    Return ``(code, department, active_membership)``. Tidak memakai
    ``company_id``/``company_ids`` sebagai pembeda koloni.
    """
    code = (koloni_code or '').strip()
    Department = env.get('hr.department')
    department = None
    if Department is not None:
        department = (Department.sudo().search(
            [('x_namlah_koloni_code', '=', code)], limit=1)[:1]
            if code else Department.browse())
    if department and 'x_namlah_status' in department._fields:
        if department.x_namlah_status not in (False, 'active'):
            department = department.browse()
    active_membership = False
    Membership = env.get('x_namlah.membership')
    if code and Membership is not None and 'x_koloni_code' in Membership._fields:
        domain = [('x_koloni_code', '=', code), ('x_status', '=', 'active')]
        if 'x_active' in Membership._fields:
            domain.append(('x_active', '=', True))
        if 'x_renewal_state' in Membership._fields:
            domain.append(('x_renewal_state', '!=', 'expired'))
        active_membership = bool(Membership.sudo().search_count(domain))
    return code, department, active_membership


def _resolve_pricelist(env, kind, koloni_code='', department=None,
                       active_membership=False):
    """Pilih pricelist siang/malam — BUKAN berdasarkan company koloni.

    Urutan: (1) kode koloni / department (bila field tersedia dan membership
    aktif), (2) mirror ledger ``x_lokalmart_company_id`` — ADR-002 §7.5
    transitional, sunset 2026-12-31 —, (3) pricelist global (mirror kosong),
    (4) apa pun yang tersedia. Mirror tidak pernah jadi discriminator utama.
    """
    domain = [('x_lokalmart_pricelist_kind', '=', kind), ('active', '=', True)]
    Pricelist = env['product.pricelist']
    fields_map = Pricelist._fields
    if active_membership and koloni_code:
        for code_field in ('x_namlah_koloni_code', 'x_koloni_code'):
            if code_field in fields_map:
                found = Pricelist.sudo().search(
                    domain + [(code_field, '=', koloni_code)], limit=1)
                if found:
                    return found
    if active_membership and department:
        for dept_field in ('x_namlah_department_id', 'x_department_id'):
            if dept_field in fields_map:
                found = Pricelist.sudo().search(
                    domain + [(dept_field, '=', department.id)], limit=1)
                if found:
                    return found
    ledger = _ledger_company(env)
    if ledger and 'x_lokalmart_company_id' in fields_map:
        found = Pricelist.sudo().search(
            domain + [('x_lokalmart_company_id', '=', ledger.id)], limit=1)
        if found:
            return found
        found = Pricelist.sudo().search(
            domain + [('x_lokalmart_company_id', '=', False)], limit=1)
        if found:
            return found
    return Pricelist.sudo().search(domain, limit=1)


def _koloni_scopes(koloni_code):
    scope = {MEGA_CODE, MITRAMART_KOLONI}
    if koloni_code:
        scope.add(koloni_code)
    return scope


def _invoice_payload(order):
    return [{
        'id': inv.id,
        'name': inv.name or '',
        'state': inv.state or '',
        'amountTotal': inv.amount_total,
    } for inv in order.invoice_ids]


def _apply_ewallet(env, order):
    """Terapkan reward E-Wallet ke order SEBELUM action_confirm.

    Aturan: saldo harus >= total order (tidak ada pembayaran parsial saldo + sisa
    gantung). Mengembalikan pesan error (str) atau None bila sukses. Sisa saldo yang
    terpakai = tepat sebesar total order (points_cost reward = discount terpakai).
    """
    program = env.ref('namlah_wallet.ewallet_program')
    card = env['loyalty.card'].sudo().search([
        ('program_id', '=', program.id),
        ('partner_id', '=', order.partner_id.id),
    ], limit=1)
    balance = card.points if card else 0.0
    if not card or balance <= 0:
        return 'Saldo E-Wallet Anda masih kosong. Top-up dulu lewat menu E-Wallet.'
    if balance < order.amount_total:
        return (f'Saldo E-Wallet tidak cukup: Rp {card.points:,.0f} tersedia, '
                f'butuh Rp {order.amount_total:,.0f}.').replace(',', '.')
    order._update_programs_and_rewards()
    claimable = order._get_claimable_rewards(forced_coupons=card)
    reward = (claimable.get(card) or env['loyalty.reward'])[:1]
    if not reward:
        return 'Reward E-Wallet tidak bisa diterapkan ke pesanan ini.'
    status = order._apply_program_reward(reward, card)
    if 'error' in status:
        return status['error']
    return None


def _payment_lookup(env, reference):
    if not reference:
        return None
    tx = env['payment.transaction'].sudo().search(
        [('reference', '=', reference)], order='id desc', limit=1)
    if not tx:
        tx = env['payment.transaction'].sudo().search(
            [('reference', '=like', reference + '%')], order='id desc', limit=1)
    if not tx:
        return None
    return {'method': tx.payment_method_code or tx.provider_code or 'xendit',
            'status': tx.state, 'reference': tx.reference, 'label': 'Xendit'}


def _order_payload(env, order, replayed=False, payment_method=None):
    price_kind = next((l.x_namlah_price_kind for l in order.order_line if l.x_namlah_price_kind), False)
    payment = _payment_lookup(env, _sanitize_ref(order.client_order_ref))
    if not payment and payment_method:
        payment = {'method': payment_method, 'status': 'on_order',
                   'label': PAYMENT_LABELS.get(payment_method, payment_method)}
    payload = {
        'saleOrderId': order.id,
        'saleOrderName': order.name,
        'clientRef': order.client_order_ref or '',
        'total': order.amount_total,
        'currency': (order.currency_id.name if order.currency_id else 'IDR'),
        'priceKind': price_kind or '',
        'state': order.state,
        'payment': payment,
        'invoices': _invoice_payload(order),
    }
    if replayed:
        payload['replayed'] = True
    return payload


def _maybe_create_xendit_tx(env, order, partner, client_ref, channel, order_company=None):
    """Buat transaksi Xendit (mode PAYMENT_LINK) dan kembalikan dict payment.

    Kegagalan Xendit TIDAK membatalkan order — order tetap terkonfirmasi;
    app menampilkan error pembayaran dan bisa mencoba lagi.
    """
    tx_env = env['payment.transaction'].sudo().with_company(order_company or order.company_id)
    provider = env['payment.provider'].sudo().search(
        [('code', '=', 'xendit'), ('active', '=', True)], limit=1)
    if not provider:
        return {
            'method': 'xendit', 'status': 'not_configured', 'label': 'Xendit',
            'error': 'Xendit belum dikonfigurasi. Install modul payment_xendit, isi API key '
                     '+ webhook token di Settings ▸ Payment Providers, lalu coba lagi.',
        }
    channel = (channel or 'qris').strip().lower()
    method = env['payment.method'].sudo().search(
        [('code', '=', channel), ('provider_id', '=', provider.id)], limit=1)
    if not method:
        method = env['payment.method'].sudo().search(
            [('code', '=', 'qris'), ('provider_id', '=', provider.id)], limit=1)
        channel = 'qris'
    if not method:
        return {'method': channel, 'status': 'not_configured', 'label': 'Xendit',
                'error': f'Method Xendit {channel!r} tidak tersedia di provider ini.'}

    prefix = _sanitize_ref(client_ref) or 'xendit'
    reference = tx_env._compute_reference(provider.code, prefix=prefix)
    tx = None
    try:
        tx = tx_env.create({
            'provider_id': provider.id,
            'payment_method_id': method.id,
            'reference': reference,
            'amount': order.amount_total,
            'currency_id': order.currency_id.id,
            'partner_id': partner.id,
            'operation': 'online_redirect',
            'tokenize': False,
            'landing_route': '/payment/confirmation',
        })
        values = tx._get_processing_values()
    except Exception as exc:  # noqa: BLE001 — order tetap terkonfirmasi; laporkan error bayar
        _logger.exception('Gagal membuat transaksi Xendit untuk order %s', order.id)
        return {'method': channel, 'status': 'error', 'label': f'Xendit ({channel})',
                'reference': tx.reference if tx else None,
                'error': f'Xendit gagal membuat sesi pembayaran: {exc}'}
    redirect_url = values.get('api_url')
    if redirect_url:
        return {
            'method': channel, 'status': 'pending', 'label': f'Xendit ({channel})',
            'reference': tx.reference, 'redirectUrl': redirect_url,
        }
    return {
        'method': channel, 'status': 'error', 'label': f'Xendit ({channel})',
        'reference': tx.reference,
        'error': values.get('error') or 'Xendit tidak mengembalikan URL pembayaran.',
    }


def _create_sale_order(env, vals, partner, ledger, shipping_partner):
    """Buat SO di satu ledger; fallback company lama hanya bila perlu.

    ADR-002 §7.5 transitional: ``partner.company_id`` yang masih menunjuk
    company warisan boleh dipakai sebagai fallback bila constraint company
    Odoo menolak ledger baru. Ini bukan pembeda koloni. Sunset: 2026-12-31.
    """
    try:
        return env['sale.order'].create(vals)
    except Exception as exc:  # noqa: BLE001 — fallback dicatat di log
        legacy = partner.company_id if partner else None
        message = str(exc).lower()
        company_error = any(k in message for k in ('company', 'perusahaan', 'cabang'))
        if not legacy or (ledger and legacy == ledger) or not company_error:
            raise
        _logger.warning(
            'ADR-002 §7.5 transitional: partner %s masih company lama %s; '
            'fallback SO ke company itu (sunset 2026-12-31). Error: %s',
            partner.id, legacy.id, exc)
        fallback = dict(vals)
        fallback['company_id'] = legacy.id
        warehouse = env['stock.warehouse'].sudo().search(
            [('company_id', '=', legacy.id)], limit=1)
        fallback['warehouse_id'] = warehouse.id if warehouse else False
        if (shipping_partner and shipping_partner != partner
                and 'company_id' in shipping_partner._fields
                and shipping_partner.company_id != legacy):
            shipping_partner.sudo().write({'company_id': legacy.id})
        return env['sale.order'].create(fallback)


class NamlahCheckout(http.Controller):

    @namlah_route('/api/checkout', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def checkout(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        env = service_env()

        # ---------------- validasi dasar
        items = body.get('items') or []
        if not isinstance(items, list) or not items:
            return json_error(400, 'items kosong. Kirim [{productId, qty}].')
        normalized = []
        for raw in items:
            try:
                product_id = int((raw or {}).get('productId'))
                qty = int((raw or {}).get('qty'))
            except (TypeError, ValueError, AttributeError):
                return json_error(400, 'productId/qty harus angka.')
            if product_id <= 0 or qty <= 0 or qty > 99:
                return json_error(400, f'qty harus 1–99 (productId {product_id}).')
            normalized.append((product_id, qty))

        fulfillment = (body.get('fulfillment') or 'deliver').strip().lower()
        if fulfillment not in ('deliver', 'pickup'):
            return json_error(400, "fulfillment harus 'deliver' atau 'pickup'.")
        ship_name = (body.get('shipName') or '').strip()
        ship_phone = (body.get('shipPhone') or '').strip()
        ship_address = (body.get('shipAddress') or '').strip()
        if fulfillment == 'deliver' and len(ship_address) < 6:
            return json_error(400, 'Alamat pengiriman wajib diisi untuk pengiriman kurir.')
        note = (body.get('note') or '').strip()
        client_ref = (body.get('clientRef') or '').strip()[:120]
        payment_method = (body.get('paymentMethod') or 'cod').strip().lower()
        if payment_method not in PAYMENT_LABELS:
            payment_method = 'cod'
        payment_channel = (body.get('paymentChannel') or '').strip().lower()

        koloni_code = actor.get('koloniCode') or ''
        semut_id = actor.get('semutId') or 'unknown'
        # ADR-002: koloni aktif dari department + membership, bukan company.
        ledger = _ledger_company(env)
        koloni_code, koloni_department, membership_active = _koloni_context(
            env, koloni_code)

        # ---------------- idempotensi: clientRef yang sama -> balas order yang sama
        if client_ref:
            existing = env['sale.order'].search([
                ('client_order_ref', '=', client_ref),
                ('x_namlah_koloni_code', '=', koloni_code),
            ], limit=1)
            if existing:
                return json_ok(_order_payload(env, existing, replayed=True,
                                              payment_method=payment_method))

        # ---------------- resolusi produk (harus published + dijual di LokalMart)
        product_ids = [pid for pid, _qty in normalized]
        scope = _koloni_scopes(koloni_code)
        subs = env['x_namlah.product.submission'].search([
            ('x_status', '=', 'published'),
            ('x_sell_on_lokalmart', '=', True),
            ('x_product_id', 'in', product_ids),
            ('x_koloni_code', 'in', list(scope)),
        ])
        product_by_sellable = {s.x_product_id.id: s.x_product_id for s in subs if s.x_product_id}
        missing = [pid for pid in product_ids if pid not in product_by_sellable]
        if missing:
            return json_error(400, 'Produk tidak tersedia/tidak terbit di LokalMart: '
                                   + ', '.join(str(m) for m in missing))
        products_set = env['product.product'].browse(list(product_by_sellable.keys()))
        if not products_set:
            return json_error(400, 'Produk tidak tersedia.')

        # ---------------- partner penagihan & pengiriman
        partner = env['res.partner'].browse(actor['partnerId'])
        # ADR-002 D1/§7.5: satu company pembukuan. `partner.company_id`
        # hanyalah mirror lama; bukan penentu koloni. Fallback bila constraint
        # company Odoo masih menolak ada di _create_sale_order().
        order_company = ledger or partner.company_id
        if partner.company_id and ledger and partner.company_id != ledger:
            _logger.warning(
                'ADR-002 §7.5 transitional: partner %s masih mirror company %s; '
                'SO memakai ledger %s (sunset 2026-12-31)',
                partner.id, partner.company_id.id, ledger.id)
        shipping_partner = partner
        guest_name = (body.get('newCustomerName') or '').strip()
        guest_phone = (body.get('newCustomerPhone') or '').strip()
        guest_address = (body.get('newCustomerAddress') or '').strip()
        if fulfillment == 'deliver' and (ship_address or guest_address):
            target_name = guest_name or ship_name or partner.name or 'Penerima Koloni'
            target_phone = guest_phone or ship_phone or False
            target_address = guest_address or ship_address
            shipping_partner = env['res.partner'].create({
                'name': target_name[:120],
                'parent_id': partner.id,
                'type': 'delivery',
                'company_id': order_company.id,
                'phone': target_phone,
                'street': target_address,
            })

        # ---------------- harga siang/malam: pilih pricelist di AWAL order (aturan server)
        Warehouse = env.get('stock.warehouse')
        order_warehouse = (Warehouse.search(
            [('company_id', '=', order_company.id)], limit=1)
            if Warehouse is not None and order_company else None)
        # Partner koloni tetap dipakai jam buka (mirror kode department D2).
        koloni_partner = env['res.partner'].search([
            ('x_namlah_koloni_code', '=', koloni_code),
            ('x_namlah_is_koloni', '=', True),
        ], limit=1) if koloni_code else env['res.partner']
        price_kind = _price_kind_now(env, koloni_partner, ledger=order_company)
        # Pricelist: kode/department koloni + membership aktif, BUKAN company.
        pricelist = _resolve_pricelist(
            env, price_kind, koloni_code=koloni_code,
            department=koloni_department, active_membership=membership_active)

        # ---------------- baris order + harga dari pricelist (per kelompok qty)
        price_map = {}
        qty_groups = defaultdict(list)
        for pid, qty in normalized:
            qty_groups[qty].append(pid)
        for qty, pids in qty_groups.items():
            group = products_set.filtered(lambda p: p.id in pids)
            if pricelist:
                computed = pricelist._compute_price_rule(group, qty)
                for pid, (price, _rule) in computed.items():
                    price_map[pid] = price
            else:  # fail-open: malam = list_price
                for p in group:
                    price_map[p.id] = p.lst_price

        lines = []
        for pid, qty in normalized:
            product = products_set.filtered(lambda p: p.id == pid)[:1]
            price = price_map.get(pid)
            if price is None:
                price = product.lst_price
            lines.append((0, 0, {
                'product_id': product.id,
                'name': product.name,
                'product_uom_qty': qty,
                'product_uom_id': product.uom_id.id if product.uom_id else False,
                'price_unit': price,
                'x_namlah_price_kind': price_kind,
            }))

        # ---------------- buat SO + konfirmasi (alur eCommerce native)
        timestamp_ms = int(time.time() * 1000)
        if not client_ref:
            client_ref = f'namlah.{semut_id}.{timestamp_ms}'
        payment_label = PAYMENT_LABELS[payment_method]
        full_note = f'Pembayaran: {payment_label}'
        if note:
            full_note += f'\n{note}'
        if guest_name or guest_phone or guest_address:
            full_note += (f'\nPesanan untuk: {guest_name or "-"} · {guest_phone or "-"} · '
                          f'{guest_address or "-"}')

        order_vals = {
            'company_id': order_company.id,
            'warehouse_id': order_warehouse.id if order_warehouse else False,
            'partner_id': partner.id,
            'partner_invoice_id': partner.id,
            'partner_shipping_id': shipping_partner.id,
            'pricelist_id': pricelist.id if pricelist else False,
            'origin': 'NAMLAH',
            'client_order_ref': client_ref,
            'x_namlah_semut_id': semut_id,
            'x_namlah_role_code': 'member',
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_source_app': 'namlah-superapp',
            'x_namlah_template_code': 'member_shopping_flow',
            'x_namlah_plan_code': f'checkout.{semut_id}.{timestamp_ms}',
            'x_namlah_mobile_status': 'synced',
            'note': full_note,
            'order_line': lines,
        }
        order = _create_sale_order(env, order_vals, partner, ledger, shipping_partner)
        if payment_method == 'ewallet':
            ewallet_error = _apply_ewallet(env, order)
            if ewallet_error:
                order.unlink()
                return json_error(400, ewallet_error)
        try:
            order.action_confirm()
        except Exception as exc:  # noqa: BLE001 — order tetap ada; WA/stok tidak boleh menggagalkan checkout
            _logger.warning('action_confirm gagal untuk order %s: %s', order.id, exc)
        try:
            ensure_external_id('namlah_sale_order', _sanitize_xmlid_name(client_ref), 'sale.order', order.id)
        except Exception as exc:  # noqa: BLE001
            _logger.warning('ir.model.data skip untuk %s: %s', client_ref, exc)

        # ---------------- pembayaran online (Xendit) atau manual (COD/Tunai/Transfer)
        if payment_method in XENDIT_METHODS:
            channel = payment_channel or 'qris'
            payment = _maybe_create_xendit_tx(env, order, partner, _sanitize_ref(client_ref),
                                              channel, order_company=order.company_id)
        elif payment_method == 'ewallet':
            # Saldo sudah dipotong saat action_confirm (_add_loyalty_history_lines).
            payment = {'method': 'ewallet', 'status': 'paid', 'label': payment_label}
        else:
            payment = {'method': payment_method, 'status': 'on_order', 'label': payment_label}

        return json_ok(_order_payload(env, order, payment_method=payment_method) | {'payment': payment})
