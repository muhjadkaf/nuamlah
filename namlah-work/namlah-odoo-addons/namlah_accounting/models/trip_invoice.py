"""Penagihan trip ojek/kurir: project.task -> sale.order -> invoice customer.

Invoice DIBUAT SATU KALI per trip saat driver menyelesaikan order. SO sudah
dibuat sejak booking supaya nomor transaksi bisa disebut di WA sejak awal.
Jurnal rekap internal (1140/4120/4130) dilewati untuk trip yang sudah
ber-invoice agar pendapatan tidak dobel — lihat `_namlah_rekap_driver`.
"""
import json
import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

SO_KINDS = ('ojek_lokal', 'kurir')
# Jastip sudah punya SO dari alur jastip; tinggal diinvoicekan saat selesai.
INVOICE_KINDS = SO_KINDS + ('jastip',)
INVOICE_JOURNAL_CODE = 'INVNM'
RECEIVABLE_CODE = '1120'
PAYMENT_LABEL = {'cod': 'COD / Tunai', 'ewallet': 'E-Wallet'}


class ProjectTaskTripInvoice(models.Model):
    _inherit = 'project.task'

    x_namlah_invoice_id = fields.Many2one(
        'account.move', string='Invoice Trip', readonly=True, copy=False,
        ondelete='set null', index=True)
    x_namlah_departed_at = fields.Datetime(string='Waktu Berangkat', copy=False)
    x_namlah_arrived_at = fields.Datetime(string='Waktu Tiba', copy=False)
    x_namlah_route_points = fields.Text(
        string='Titik Rute Perjalanan', copy=False,
        help='JSON [[lat, lng], ...] dari routing OSRM/Nominatim saat booking.')
    x_namlah_payment_status = fields.Selection([
        ('unpaid', 'Belum Bayar'),
        ('paid', 'Lunas'),
        ('void', 'Dibatalkan'),
    ], string='Status Bayar Trip', default='unpaid', copy=False, index=True)

    # --------------------------------------------------------------- helpers
    @api.model
    def _namlah_trip_product(self, kind):
        xmlid = ('namlah_accounting.product_jasa_kurir' if kind == 'kurir'
                 else 'namlah_accounting.product_jasa_ojek')
        product = self.env.ref(xmlid, raise_if_not_found=False)
        if product:
            return product
        code = 'NAMLAH-JASA-KURIR' if kind == 'kurir' else 'NAMLAH-JASA-OJEK'
        product = self.env['product.product'].sudo().search([('default_code', '=', code)], limit=1)
        if product:
            return product
        category = self.env.ref(
            'namlah_accounting.category_kurir' if kind == 'kurir'
            else 'namlah_accounting.category_ojek', raise_if_not_found=False)
        return self.env['product.product'].sudo().create({
            'name': 'Jasa Kurir Namlah' if kind == 'kurir' else 'Jasa Ojek / Angkutan Namlah',
            'default_code': code,
            'type': 'service',
            'sale_ok': True,
            'purchase_ok': False,
            'list_price': 0.0,
            'categ_id': category.id if category else False,
        })

    @api.model
    def _namlah_trip_receivable(self, partner):
        """Pastikan partner punya akun piutang supaya invoice bisa dipost."""
        if partner and not partner.sudo().property_account_receivable_id:
            # Odoo 20: akun memakai company_ids (bukan company_id).
            account = self.env['account.account'].sudo().search(
                [('code', '=', RECEIVABLE_CODE), ('company_ids', 'in', [self.env.company.id])], limit=1)
            if account:
                partner.sudo().write({'property_account_receivable_id': account.id})
        return partner

    def _namlah_trip_customer(self):
        self.ensure_one()
        if self.x_namlah_sale_order_id:
            return self.sudo().x_namlah_sale_order_id.partner_id
        partner = self.sudo().x_namlah_store_partner_id
        if not partner:
            semut = (self.x_namlah_passenger or '').strip()
            if semut:
                partner = self.env['res.partner'].sudo().search(
                    [('x_namlah_semut_id', '=', semut)], limit=1)
        if not partner:
            koloni = (self.x_namlah_koloni_code or '').strip()
            if koloni:
                partner = self.env['res.partner'].sudo().search([
                    ('x_namlah_is_koloni', '=', True),
                    ('x_namlah_koloni_code', '=', koloni),
                ], limit=1)
        return partner

    def _namlah_trip_driver(self):
        self.ensure_one()
        user = self.user_ids.sudo()[:1]
        return user.partner_id if user else self.env['res.partner'].sudo()

    # ------------------------------------------------------------ sale order
    def _namlah_ensure_trip_sale_order(self):
        self.ensure_one()
        if self.x_namlah_sale_order_id:
            return self.x_namlah_sale_order_id
        kind = (self.x_namlah_job_kind or '').strip().lower()
        if kind not in SO_KINDS or float(self.x_namlah_fare or 0.0) <= 0:
            return self.env['sale.order'].sudo()
        partner = self._namlah_trip_receivable(self._namlah_trip_customer())
        if not partner:
            _logger.warning('Trip %s belum punya partner customer; SO tidak dibuat', self.id)
            return self.env['sale.order'].sudo()
        product = self._namlah_trip_product(kind)
        template = (self.x_namlah_template_code or '').strip() or 'driver_jobs'
        order = self.env['sale.order'].sudo().create({
            'partner_id': partner.id,
            'x_namlah_task_id': self.id,
            'x_namlah_project_id': self.project_id.id or False,
            'x_namlah_koloni_code': self.x_namlah_koloni_code or '',
            'x_namlah_source_app': 'namlah-transport',
            'x_namlah_template_code': template,
            'x_namlah_plan_code': f'transport_trip.{self.x_namlah_koloni_code or "-"}.{self.id}',
            'x_namlah_semut_id': self.x_namlah_passenger or '',
            'x_namlah_role_code': kind,
            'x_namlah_actor_partner_id': partner.id,
            'note': f'{self.x_namlah_pickup or "-"} → {self.x_namlah_dropoff or "-"} · Trip #{self.id}',
            'order_line': [(0, 0, {
                'product_id': product.id,
                'name': f'Jasa {"kurir" if kind == "kurir" else "ojek"} — {self.x_namlah_pickup or "Jemput"} → {self.x_namlah_dropoff or "Tujuan"}',
                'product_uom_qty': 1,
                'price_unit': float(self.x_namlah_fare or 0.0),
            })],
        })
        try:
            order.sudo().action_confirm()
        except Exception:
            _logger.warning('Gagal konfirmasi SO trip %s; dibiarakan draft', order.id, exc_info=True)
        self.sudo().write({'x_namlah_sale_order_id': order.id})
        return order

    # --------------------------------------------------------------- invoice
    def _namlah_ensure_trip_invoice(self):
        self.ensure_one()
        if self.x_namlah_invoice_id:
            return self.x_namlah_invoice_id
        kind = (self.x_namlah_job_kind or '').strip().lower()
        if kind not in INVOICE_KINDS:
            return self.env['account.move'].sudo()
        order = self._namlah_ensure_trip_sale_order()
        if not order:
            return self.env['account.move'].sudo()

        fare = round(float(self.x_namlah_fare or 0.0), 2)
        # Jastip memakai SO existing: jangan pernah menimpa harga/pembayaran
        # yang sudah disepakati (bisa sudah dibayar QRIS/Xendit).
        if kind != 'jastip':
            line = order.order_line[:1]
            if line and abs(float(line.price_unit or 0.0) - fare) > 0.01:
                line.sudo().write({'price_unit': fare})

        invoices = order.sudo().invoice_ids.filtered(lambda m: m.move_type == 'out_invoice')
        if not invoices:
            try:
                invoices = order.sudo()._create_invoices(final=True)
            except TypeError:
                invoices = order.sudo()._create_invoices()
            except Exception:
                _logger.warning('Gagal buat invoice trip %s dari SO %s', self.id, order.id, exc_info=True)
                return self.env['account.move'].sudo()
        if not invoices:
            return self.env['account.move'].sudo()
        invoice = invoices[:1]

        koloni = (self.x_namlah_koloni_code or '').strip() or 'KOLONI_PUSAT'
        key = 'TRIP-INV|%s|%s' % (self.id, koloni)
        distribution = self.env['account.move'].sudo()._namlah_analytic_distribution(koloni)
        journal = self.env['account.journal'].sudo().search([
            ('code', '=', INVOICE_JOURNAL_CODE),
            ('type', '=', 'sale'),
            ('company_id', '=', self.env.company.id),
        ], limit=1)
        move_vals = {
            'x_namlah_koloni_code': koloni,
            'x_namlah_role_code': kind,
            'x_namlah_source_app': 'namlah-transport',
            'x_namlah_template_code': self.x_namlah_template_code or 'driver_jobs',
            'x_namlah_plan_code': f'transport_trip.{koloni}.{self.id}',
            'x_namlah_rekap_key': key,
            'ref': f'Trip #{self.id} · {order.name}',
        }
        # Baris invoice hanya punya field x_namlah_* versi baris; field move
        # (x_namlah_rekap_key/ref) tidak boleh ikut ditulis ke account.move.line.
        line_vals = {
            'x_namlah_koloni_code': koloni,
            'x_namlah_role_code': kind,
            'x_namlah_source_app': 'namlah-transport',
            'x_namlah_template_code': self.x_namlah_template_code or 'driver_jobs',
            'x_namlah_plan_code': f'transport_trip.{koloni}.{self.id}',
        }
        if distribution:
            line_vals['analytic_distribution'] = distribution
        for inv_line in invoice.invoice_line_ids:
            inv_line.sudo().write(line_vals)

        approval = invoice.sudo()._namlah_decide_approval(invoice.amount_total or fare)
        invoice_vals = dict(move_vals, x_namlah_approval=approval)
        if journal and invoice.journal_id.id != journal.id:
            invoice_vals['journal_id'] = journal.id
        invoice.sudo().write(invoice_vals)
        invoice.sudo()._namlah_post_or_request(invoice.amount_total or fare, koloni, 'Invoice trip ' + kind)
        self.sudo().write({
            'x_namlah_invoice_id': invoice.id,
            'x_namlah_payment_status': 'unpaid',
        })
        return invoice

    # ---------------------------------------------------------------- receipt
    @api.model
    def _namlah_route_points(self, raw):
        """Normalisasi rute ke list [[lat, lng], ...] — terima JSON/string/list."""
        try:
            if isinstance(raw, str):
                data = json.loads(raw or '[]')
            else:
                data = raw or []
            points = []
            for item in data:
                if isinstance(item, dict):
                    lat, lng = item.get('lat'), item.get('lng')
                elif isinstance(item, (list, tuple)) and len(item) >= 2:
                    lat, lng = item[0], item[1]
                else:
                    continue
                lat, lng = float(lat), float(lng)
                if -90 <= lat <= 90 and -180 <= lng <= 180:
                    points.append([lat, lng])
            return points
        except (TypeError, ValueError, json.JSONDecodeError):
            return []

    def _namlah_trip_receipt(self):
        self.ensure_one()
        order = self.x_namlah_sale_order_id or self._namlah_ensure_trip_sale_order()
        invoice = self.x_namlah_invoice_id
        driver = self._namlah_trip_driver()
        customer = self._namlah_trip_customer()
        route = self._namlah_route_points(self.x_namlah_route_points)
        fare = float(self.x_namlah_fare or 0.0)
        if not fare and order:
            fare = float(order.amount_total or 0.0)
        stamp = lambda value: value.strftime('%Y-%m-%d %H:%M:%S') if value else ''
        return {
            'taskId': self.id,
            'name': self.name or '',
            'jobKind': self.x_namlah_job_kind or '',
            'templateCode': self.x_namlah_template_code or '',
            'koloniCode': self.x_namlah_koloni_code or '',
            'saleOrderId': order.id if order else 0,
            'saleOrderName': order.name if order else '',
            'invoiceId': invoice.id if invoice else 0,
            'invoiceName': invoice.name if invoice else '',
            'invoiceState': invoice.state if invoice else '',
            'invoiceAmount': float(invoice.amount_total or 0.0) if invoice else 0.0,
            'fare': fare,
            'paymentMethod': self.x_namlah_payment_method or 'cod',
            'paymentLabel': PAYMENT_LABEL.get((self.x_namlah_payment_method or 'cod').strip().lower(), 'COD / Tunai'),
            'paymentStatus': self.x_namlah_payment_status or 'unpaid',
            'pickup': self.x_namlah_pickup or '',
            'dropoff': self.x_namlah_dropoff or '',
            'pickupLat': self.x_namlah_origin_lat or None,
            'pickupLng': self.x_namlah_origin_lng or None,
            'dropoffLat': self.x_namlah_dest_lat or None,
            'dropoffLng': self.x_namlah_dest_lng or None,
            'distanceMeters': int(self.x_namlah_distance_m or 0),
            'durationSeconds': int(self.x_namlah_duration_s or 0),
            'routePoints': route,
            'driver': {
                'partnerId': driver.id or 0,
                'name': driver.name or '',
                'semutId': driver.x_namlah_semut_id or '',
                'phone': driver.phone or '',
                'vehicleType': driver.x_namlah_vehicle_type or '',
                'vehiclePlate': driver.x_namlah_vehicle_plate or '',
            },
            'customer': {
                'partnerId': customer.id or 0,
                'name': customer.name or '',
                'semutId': self.x_namlah_passenger or (customer.x_namlah_semut_id or ''),
                'phone': self._namlah_wa_phone(customer),
            },
            'departedAt': stamp(self.x_namlah_departed_at),
            'arrivedAt': stamp(self.x_namlah_arrived_at),
            'createdAt': stamp(self.create_date),
        }

    @api.model
    def _namlah_wa_phone(self, partner):
        if not partner:
            return ''
        for attr in ('x_namlah_wa_phone', 'phone'):
            value = getattr(partner, attr, False)
            if value and ''.join(ch for ch in str(value) if ch.isdigit()):
                return str(value)
        return ''
