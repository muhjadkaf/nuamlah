"""Portal kasir Namlah.

ADR-002 §7.5 transitional (sunset: 2026-12-31): `company_id` yang ditulis di
project/task hanyalah mirror satu ledger pembukuan, BUKAN pembeda koloni.
Koloni actor diambil dari `hr.employee`/`hr.department` dan membership aktif
(D2/D3/§11.1); mirror `res.partner` hanya fallback legacy untuk kode koloni.
Role akses TIDAK boleh diambil dari mirror `res.partner`: sumbernya wajib
membership aktif (D2/D3/D5), dengan `hr.employee` hanya setelah validasi itu.
"""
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

ADR002_TRANSITIONAL = 'ADR-002 §7.5 transitional (sunset: 2026-12-31)'


def _as_int(value, default=0):
    try:
        return int(value or default)
    except (TypeError, ValueError):
        return default


def _clean_koloni_code(value):
    return (value or '').strip() or ''


def _department_of(record):
    return (getattr(record, 'department_id', None)
            or getattr(record, 'x_department_id', None)) if record else None


def _add_koloni_code(codes, record):
    code = _clean_koloni_code(getattr(record, 'x_namlah_koloni_code', None)) if record else ''
    if code:
        codes.add(code)


def _active_memberships(env, actor):
    """Gate ADR-002 D3: status active + x_active + belum expired."""
    actor = actor or {}
    try:
        Member = env['x_namlah.membership'].sudo()
    except Exception:
        return []
    fields = getattr(Member, '_fields', {})
    base = []
    if 'x_status' in fields:
        base.append(('x_status', '=', 'active'))
    if 'x_active' in fields:
        base.append(('x_active', '=', True))
    ids = set()
    partner_id = _as_int(actor.get('partnerId'))
    uid = _as_int(actor.get('uid'))
    try:
        if partner_id and 'x_partner_id' in fields:
            ids.update(Member.search(base + [('x_partner_id', '=', partner_id)], limit=100).ids)
        if uid and 'x_user_id' in fields:
            ids.update(Member.search(base + [('x_user_id', '=', uid)], limit=100).ids)
    except Exception:
        _logger.debug('ADR-002: membership kasir tidak dapat dibaca', exc_info=True)
        return []
    rows = Member.browse(sorted(ids)).exists() if ids else Member
    active = []
    for row in rows:
        if (getattr(row, 'x_status', None) or '') != 'active':
            continue
        if getattr(row, 'x_active', True) is False:
            continue
        if (getattr(row, 'x_renewal_state', None) or '') == 'expired':
            continue
        active.append(row)
    return active


def _actor_employees(env, actor):
    actor = actor or {}
    try:
        Employee = env['hr.employee'].sudo()
    except Exception:
        return []
    ids = set()
    partner_id = _as_int(actor.get('partnerId'))
    uid = _as_int(actor.get('uid'))
    try:
        if partner_id:
            ids.update(Employee.search([('partner_id', '=', partner_id)], limit=10).ids)
        if uid:
            user = env['res.users'].sudo().browse(uid).exists()
            employee = getattr(user, 'employee_id', None)
            if employee:
                ids.add(employee.id)
    except Exception:
        _logger.debug('ADR-002: employee kasir tidak dapat dibaca', exc_info=True)
    return list(Employee.browse(sorted(ids)).exists())


def _actor_koloni_codes(env, actor):
    codes = set()
    memberships = _active_memberships(env, actor)
    for row in memberships:
        _add_koloni_code(codes, row)
        _add_koloni_code(codes, getattr(row, 'x_koloni_partner_id', None))
        department = getattr(row, 'x_department_id', None)
        _add_koloni_code(codes, department)
        employee = getattr(row, 'x_employee_id', None)
        _add_koloni_code(codes, employee)
        _add_koloni_code(codes, _department_of(employee))
    if memberships:
        for employee in _actor_employees(env, actor):
            _add_koloni_code(codes, employee)
            _add_koloni_code(codes, _department_of(employee))

    mirror = _clean_koloni_code((actor or {}).get('koloniCode'))
    if mirror and mirror not in codes:
        if not codes:
            # ADR-002 §7.5 transitional (sunset: 2026-12-31): fallback legacy.
            codes.add(mirror)
            _logger.info(
                '%s: sumber kanonik kosong; mirror koloni=%s dipakai sebagai fallback legacy',
                ADR002_TRANSITIONAL, mirror,
            )
        else:
            _logger.info(
                '%s: mirror partner koloni=%s diabaikan sebagai discriminator aktif',
                ADR002_TRANSITIONAL, mirror,
            )
    return codes


def _actor_roles(env, actor):
    """ADR-002 D2/D3/D5: role hanya dari membership aktif + employee tervalidasi.

    Mirror `res.partner` bukan sumber role akses. Tanpa membership aktif,
    kembalikan himpunan kosong agar gate kasir menolak (fail-closed).
    """
    roles = set()
    memberships = _active_memberships(env, actor)
    for row in memberships:
        role = _clean_koloni_code(getattr(row, 'x_role_code', None)).lower()
        if role:
            roles.add(role)
    if memberships:
        for employee in _actor_employees(env, actor):
            role = _clean_koloni_code(getattr(employee, 'x_namlah_role_code', None)).lower()
            if role:
                roles.add(role)
    return roles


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
        env = request.env
        user = env.user
        partner = user.partner_id
        # Mirror partner dipakai hanya untuk fallback kode koloni legacy;
        # role akses tidak dimasukkan ke seed (D2/D3/D5).
        seed = {
            'uid': user.id,
            'partnerId': partner.id,
            'koloniCode': _clean_koloni_code(getattr(partner, 'x_namlah_koloni_code', None)),
        }
        codes = _actor_koloni_codes(env, seed)
        roles = _actor_roles(env, seed)
        koloni_code = sorted(codes)[0] if codes else ''
        # Nama koloni hanya untuk tampilan; partner adalah entitas komersial,
        # bukan sumber status aktif (ADR-002 D2/D3).
        koloni_name = koloni_code
        if koloni_code:
            koloni = env['res.partner'].sudo().search(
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
            'roles': [r.lower() for r in sorted(roles)],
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
        # ADR-002 D2: partner koloni dipakai sebagai entitas komersial/kontak,
        # bukan penentu koloni aktif (sumbernya hr.department + membership).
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
        # ADR-002 §7.5 transitional (sunset: 2026-12-31): company sengaja
        # TIDAK dipakai sebagai discriminator koloni pada pencarian project.
        domain = [
            ('x_namlah_template_code', '=', 'cashier_transaction_flow'),
            ('x_namlah_koloni_code', '=', koloni_code),
        ]
        project = env['project.project'].sudo().search(domain, limit=1)
        wilayah_code = wilayah or koloni_code
        if not project:
            # ADR-002 §7.5 transitional (sunset: 2026-12-31): mirror ledger.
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
            # ADR-002 §7.5 transitional (sunset: 2026-12-31): mirror ledger.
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
            # ADR-002 §7.5 transitional (sunset: 2026-12-31): mirror ledger.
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
