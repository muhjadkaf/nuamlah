"""Jastip Namlah — Konfigurasi Program Toko Eksternal (singleton) + mesin order.

Satu record (`x_namlah.jastip.config`) mengatur seluruh program jastip:
fee, batas order, model transaksi, gerbang izin toko, T&C.
Semua di-setting dari backend (menu *Namlah Koloni ▸ Jastip ▸ Pengaturan*) —
tidak perlu deploy untuk mengubah fee.

`create_order(actor, body)` adalah logika inti order jastip; dipakai oleh
controller `/api/jastip/order` dan oleh unit test (tanpa request/session).

Model transaksi (`transaction_model`):

* ``cod``     — pembeli bayar ke kurir: **struk toko + fee**. SO mencatat
  **estimasi** (harga snapshot); final ditagih sesuai struk.
* ``prepaid`` — pembeli bayar di muka (Xendit/QRIS) sebesar estimasi; bila
  struk lebih/kurang, SELISIH dikembalikan/ditagih manual (lihat catatan
  `terms_text`). Untuk sekarang prepaid hanya relevan bila Xendit aktif.

ADR-002 §7.5 transitional (sunset: 2026-12-31): `company_id` di modul ini
hanya mirror satu ledger pembukuan, BUKAN koloni. Koloni canonical berasal
dari `hr.employee`/`hr.department` dan membership aktif (D2/D3/§11.1).
"""
import logging
import re
import time
from markupsafe import Markup, escape

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


def _now_ts():
    return int(time.time() * 1000)


def _note_payment_issue(order, message):
    """Catat isu pembayaran ke chatter SO (staff/kurir perlu bisa lihat order prepaid macet)."""
    try:
        order.message_post(body=message, subtype_xmlid='mail.mt_note')
    except Exception:  # noqa: BLE001 — catatan tidak boleh menggagalkan alur order
        _logger.warning('gagal message_post isu pembayaran order %s: %s', order.id, message)


# ADR-002 §7.5 transitional (sunset: 2026-12-31): company/mirror hanya ledger
# pembukuan; tidak pernah dipakai sebagai scope koloni.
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
    """Gate ADR-002 D3: hanya membership aktif & belum expired."""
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
        _logger.debug('ADR-002: membership actor jastip tidak dapat dibaca', exc_info=True)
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
    """Employee kanonik actor (ADR-002 D2), bila modul HR terpasang."""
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
        _logger.debug('ADR-002: employee actor jastip tidak dapat dibaca', exc_info=True)
    return list(Employee.browse(sorted(ids)).exists())


def _actor_koloni_codes(env, actor):
    """Kode koloni kanonik dari membership aktif + employee/department.

    ADR-002 D2/D3: ``actor.koloniCode`` dan mirror
    ``res.partner.x_namlah_koloni_code`` BUKAN scope koloni. Bila tidak ada
    sumber kanonik, kembalikan himpunan kosong (fail closed).
    """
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
    return codes


def _actor_roles(env, actor):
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
    if not roles:
        # ADR-002 §7.5 transitional (sunset: 2026-12-31): fallback legacy.
        role = _clean_koloni_code((actor or {}).get('roleCode')).lower()
        if role:
            roles.add(role)
    return roles


def _privileged_actor(env, actor):
    actor = actor or {}
    if (actor.get('roleCode') or '').strip().lower() == 'admin':
        try:
            user = env['res.users'].sudo().browse(_as_int(actor.get('uid'))).exists()
            if user and user.has_group('base.group_system'):
                return True
        except Exception:
            pass
    return bool({'ratu', 'admin'} & _actor_roles(env, actor))


class XNamlahJastipConfig(models.Model):
    _name = 'x_namlah.jastip.config'
    _description = 'Namlah Jastip — Pengaturan Program Toko Eksternal'
    _order = 'id'

    name = fields.Char(required=True, default='Jastip Namlah')
    x_active = fields.Boolean(string='Program Jastip Aktif', default=True)

    # ---- chain yang diizinkan
    mr_diy_enabled = fields.Boolean(string='Chain Mr DIY aktif', default=True)
    indomaret_enabled = fields.Boolean(string='Chain Indomaret aktif', default=True)
    other_chain_enabled = fields.Boolean(string='Toko lainnya aktif', default=False)

    # ---- model transaksi & fee
    transaction_model = fields.Selection(
        [('cod', 'COD — bayar ke kurir (struk + fee)'),
         ('prepaid', 'Prepaid — QRIS/Xendit (harga estimasi)'),
         ('both', 'COD atau prepaid — dipilih pembeli saat order')],
        string='Model Transaksi', default='both', required=True,
    )
    fee_jastip = fields.Float(string='Fee Jasa Titip (Rp)', default=10000.0)
    fee_jastip_percent = fields.Float(
        string='Fee Jasa Titip (% dari barang)', default=0.0,
        help='Tambahan fee proporsional dari subtotal barang, mis. 2.5 = 2,5%.',
    )
    fee_antar = fields.Float(string='Fee Antar / fare kurir (Rp)', default=5000.0)
    max_order_total = fields.Float(
        string='Batas Nilai Order (Rp)', default=5000000.0,
        help='Subtotal BARANG maksimum per order jastip (diluar fee).',
    )

    # ---- gerbang izin
    require_store_permit = fields.Boolean(
        string='Gerbang izin toko aktif', default=True,
        help='Bila aktif, pesanan hanya dari toko dengan status izin lisan/tertulis/MOU.',
    )
    terms_text = fields.Text(
        string='Syarat & Ketentuan Jastip', default=(
            '1. Namlah bukan penjual barang; barang dibeli kurir dari toko atas nama Anda.\n'
            '2. Harga barang mengikuti struk toko (bukan harga estimasi di aplikasi).\n'
            '3. Selisih harga > 10% atau barang kosong: kurir konfirmasi ke Anda dulu via WA/Telegram.\n'
            '4. Fee Jasa Titip + Fee Antar dibayar bersama total struk saat barang tiba (COD).\n'
            '5. Bukti pembelian (foto struk) dilampirkan ke setiap pesanan jastip.\n'
            '6. Batas nilai barang per order: lihat batas maksimum di atas.\n'
            '7. Sengketa: hubungi CS Namlah dengan nomor order & foto struk.\n'
            '8. Mode Prepaid (QRIS): bayar di muka sebesar estimasi; selisih vs struk ditagih/dikembalikan manual; kurir tidak mengantar sebelum lunas.'
        ),
    )

    note = fields.Text(string='Catatan Internal')
    # ADR-002 §7.5 transitional (sunset: 2026-12-31): mirror satu ledger,
    # BUKAN koloni (koloni = hr.department + membership aktif).
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)

    # -------------------------------------------------- singleton
    @api.model
    def get_config(self):
        cfg = self.search([], limit=1, order='id asc')
        if cfg:
            return cfg
        return self.sudo().create({})

    @api.model
    def public_config(self):
        cfg = self.get_config()
        return {
            'active': cfg.x_active,
            'transactionModel': cfg.transaction_model,
            'feeJastip': cfg.fee_jastip,
            'feeJastipPercent': cfg.fee_jastip_percent,
            'feeAntar': cfg.fee_antar,
            'maxOrderTotal': cfg.max_order_total,
            'requireStorePermit': cfg.require_store_permit,
            'chains': {
                'mr_diy': cfg.mr_diy_enabled,
                'indomaret': cfg.indomaret_enabled,
                'other': cfg.other_chain_enabled,
            },
            'priceModel': 'struk',
            'termsText': cfg.terms_text or '',
        }

    # -------------------------------------------------- helpers
    @staticmethod
    def _clean_items(body):
        items = body.get('items') or []
        if not isinstance(items, list) or not items:
            raise ValidationError('items kosong. Kirim [{productId, qty}].')
        normalized = []
        for raw in items:
            try:
                product_id = int((raw or {}).get('productId'))
                qty = int((raw or {}).get('qty'))
            except (TypeError, ValueError, AttributeError):
                raise ValidationError('productId/qty harus angka.')
            if product_id <= 0 or qty <= 0 or qty > 99:
                raise ValidationError(f'qty harus 1–99 (productId {product_id}).')
            normalized.append((product_id, qty))
        return normalized

    @api.model
    def _resolve_store(self, cfg, body):
        try:
            store_id = int((body or {}).get('storeId'))
        except (TypeError, ValueError):
            raise ValidationError('storeId wajib angka.')
        store = self.env['res.partner'].browse(store_id).exists()
        if not store or (store.x_namlah_partner_kind or '') != 'toko_jastip':
            raise ValidationError('Toko tidak terdaftar sebagai toko jastip.')
        chain = store.x_jastip_chain or 'other'
        enabled = {'mr_diy': cfg.mr_diy_enabled,
                   'indomaret': cfg.indomaret_enabled,
                   'other': cfg.other_chain_enabled}.get(chain, False)
        if not enabled:
            raise ValidationError(f'Chain toko {chain!r} belum diaktifkan di konfigurasi Jastip.')
        if not store.x_jastip_active:
            raise ValidationError(
                f'Toko "{store.name}" belum diaktifkan. Aktifkan di backend setelah izin toko tercatat.')
        if cfg.require_store_permit and (store.x_jastip_permit_status or 'none') == 'none':
            raise UserError(
                f'Toko "{store.name}" belum mencatat izin/persetujuan dari toko. '
                'Gerbang izin aktif — hubungi Institute/Admin untuk mencatat izin toko.')
        return store

    @api.model
    def _driver_project_and_stages(self, koloni_code, company_id=None, wilayah_code=None):
        """Project driver_jobs wilayah (dibuat on-demand bila belum ada) + 3 stage.

        ADR-002 §7.5 transitional (sunset: 2026-12-31): ``company_id`` hanya
        filter/field mirror ledger. Kunci koloni tetap ``x_namlah_koloni_code``;
        company tidak pernah menjadi pembeda koloni aktif.
        """
        env = self.env
        Project = env['project.project'].sudo()
        code = (koloni_code or '').strip()
        domain = [
            ('x_namlah_template_code', '=', 'driver_jobs'),
            ('x_namlah_koloni_code', '=', code),
        ]
        if company_id:
            domain.append(('company_id', '=', company_id))
        project = Project.search(domain, limit=1)
        vals = {
            'name': f'Ojek & Kurir - Wilayah {code}',
            'x_namlah_koloni_code': code,
            'x_lokal_wilayah_code': (wilayah_code or code),
            'x_namlah_source_app': 'namlah-jastip',
            'x_namlah_template_code': 'driver_jobs',
            'x_namlah_plan_code': f'driver_jobs.{code}',
        }
        if company_id:
            vals['company_id'] = company_id
        if not project:
            try:
                project = env['project.project'].namlah_ensure_project(vals)
            except Exception:
                project = Project.search(domain, limit=1)
                if not project:
                    raise
        else:
            patch = {k: v for k, v in vals.items() if k != 'name' and not project[k]}
            if company_id and not project.company_id:
                patch['company_id'] = company_id
            if patch:
                project.namlah_patch_project(patch)
        stage_defs = [
            ('Menunggu', 10, 'driver_waiting', False),
            ('Diantar', 20, 'driver_enroute', False),
            ('Sampai', 30, 'driver_done', True),
        ]
        stages = env['project.task.type'].search([('project_ids', 'in', project.id)])
        by_step = {(s.x_namlah_sop_step_code or '').strip(): s for s in stages}
        for name, seq, step, fold in stage_defs:
            if step in by_step and by_step[step]:
                continue
            created = env['project.task.type'].namlah_ensure_stage(project, {
                'name': name, 'sequence': seq, 'fold': fold,
                'x_namlah_sop_step_code': step,
            })
            by_step[step] = created
        return project, by_step

    # -------------------------------------------------- order
    @api.model
    def create_order(self, actor, body):
        """Buat order jastip. `actor` = dict dari get_actor(); `body` = dict JSON.

        Raises UserError/ValidationError/ValueError dengan pesan manusiawi;
        controller memetakan ke JSON error.
        """
        env = self.env
        cfg = self.get_config()
        if not cfg.x_active:
            raise ValidationError('Program Jastip sedang nonaktif. Coba lagi nanti.')

        partner = env['res.partner'].browse(actor['partnerId']).exists()
        if not partner:
            raise ValidationError('Partner actor tidak ditemukan.')

        normalized = self._clean_items(body)
        store = self._resolve_store(cfg, body)

        ship_name = (body.get('shipName') or '').strip() or (partner.name or 'Penerima')
        mobile = partner.mobile if 'mobile' in partner._fields else ''  # Odoo 20 tidak punya field ini
        ship_phone = (body.get('shipPhone') or '').strip() or (mobile or partner.phone or '')
        ship_address = (body.get('shipAddress') or '').strip()
        if len(ship_address) < 6:
            raise ValidationError('Alamat pengantaran wajib diisi (min 6 karakter).')
        note = re.sub(r'<[^>]+>', '', (body.get('note') or '').strip())[:2000]
        client_ref = (body.get('clientRef') or '').strip()[:120]
        payment_method = (body.get('paymentMethod') or '').strip().lower()
        if not payment_method:
            payment_method = 'cod' if cfg.transaction_model != 'prepaid' else 'qris'
        allowed = {
            'cod': ('cod', 'transfer', 'cash'),
            'prepaid': ('qris', 'xendit'),
            'both': ('cod', 'transfer', 'cash', 'qris', 'xendit'),
        }[cfg.transaction_model]
        if payment_method not in allowed:
            raise ValidationError(
                f"Model transaksi {cfg.transaction_model!r} — paymentMethod harus salah satu dari {allowed}.")

        # ---------------- idempotensi (di-scope ke partner pembeli;
        # clientRef tidak boleh dipakai untuk mengintip order orang lain)
        if client_ref:
            existing = env['sale.order'].search([
                ('client_order_ref', '=', client_ref),
                ('x_is_jastip', '=', True),
                ('partner_id', '=', partner.id),
            ], limit=1)
            if existing:
                return self._order_payload(existing, cfg, replayed=True)

        # ---------------- resolusi produk jastip (harus published, kind jastip, aktif & dijual)
        product_ids = [pid for pid, _qty in normalized]
        subs = env['x_namlah.product.submission'].search([
            ('x_kind', '=', 'jastip'),
            ('x_status', '=', 'published'),
            ('x_product_id', 'in', product_ids),
            ('x_product_id.product_tmpl_id.active', '=', True),
            ('x_product_id.product_tmpl_id.sale_ok', '=', True),
        ])
        product_by_id = {s.x_product_id.id: s.x_product_id for s in subs if s.x_product_id}
        missing = [pid for pid in product_ids if pid not in product_by_id]
        if missing:
            raise ValidationError(
                'Produk tidak tersedia/belum terbit di katalog Jastip: ' + ', '.join(map(str, missing)))

        # ---------------- total estimasi (harga snapshot; final = struk)
        lines = []
        subtotal = 0.0
        for pid, qty in normalized:
            product = product_by_id[pid]
            price = product.list_price if product else 0.0
            subtotal += price * qty
            lines.append((0, 0, {
                'product_id': product.id,
                'name': product.name,
                'product_uom_qty': qty,
                'product_uom_id': product.uom_id.id if product.uom_id else False,
                'price_unit': price,
            }))
        if subtotal > cfg.max_order_total:
            raise ValidationError(
                f'Estimasi barang Rp {int(subtotal):,.0f} melebihi batas Rp {int(cfg.max_order_total):,.0f} '.replace(',', '.'))

        fee_j = cfg.fee_jastip + (cfg.fee_jastip_percent / 100.0) * subtotal
        fee_a = cfg.fee_antar
        jasa = env.ref('namlah_jastip.jasa_jastip_fee')
        antar = env.ref('namlah_jastip.jasa_jastip_antar')
        lines.append((0, 0, {
            'product_id': jasa.id, 'name': f'Jasa Titip ({store.name})',
            'product_uom_qty': 1, 'product_uom_id': jasa.uom_id.id, 'price_unit': fee_j,
        }))
        lines.append((0, 0, {
            'product_id': antar.id, 'name': 'Kurir Antar (toko -> pembeli)',
            'product_uom_qty': 1, 'product_uom_id': antar.uom_id.id, 'price_unit': fee_a,
        }))

        # ---------------- partner kirim (child dari partner actor)
        # ADR-002 §7.5 transitional (sunset: 2026-12-31): company untuk
        # pembukuan/warehouse saja, bukan penentu koloni.
        order_company = partner.company_id or env.company
        shipping_partner = env['res.partner'].create({
            'name': ship_name[:120], 'parent_id': partner.id, 'type': 'delivery',
            'company_id': order_company.id, 'phone': ship_phone or False, 'street': ship_address,
        })
        warehouse = env['stock.warehouse'].search([('company_id', '=', order_company.id)], limit=1)

        timestamp_ms = _now_ts()
        semut_id = actor.get('semutId') or 'unknown'
        if not client_ref:
            client_ref = f'jastip.{semut_id}.{timestamp_ms}'
        is_prepaid = payment_method in ('qris', 'xendit')
        full_note = (f'Pembayaran: {payment_method.upper()}' + ' — MODEL: struk (harga final dari struk toko)\n'
                     f'Toko: {store.name} ({store.x_jastip_chain or "-"}) · izin: {store.x_jastip_permit_status}\n'
                     f'Estimasi barang: Rp {int(subtotal):,.0f} · fee titip: Rp {int(fee_j):,.0f} · fee antar: Rp {int(fee_a):,.0f}'.replace(',', '.'))
        if is_prepaid:
            full_note = 'PREPAID — BELUM LUNAS (QRIS/Xendit)\n' + full_note
        if note:
            full_note += f'\n{note}'

        # ADR-002 §11.1: kode koloni actor berasal dari employee/department +
        # membership aktif. Kode pada partner toko adalah mirror komersial dan
        # hanya dipakai bila cocok dengan scope kanonik actor.
        actor_codes = _actor_koloni_codes(env, actor)
        privileged = _privileged_actor(env, actor)
        store_code = _clean_koloni_code(getattr(store, 'x_namlah_koloni_code', None))
        if not actor_codes:
            # Fail closed: tanpa membership/department aktif, mirror partner,
            # actor, maupun kode toko tidak boleh menentukan koloni order.
            raise ValidationError(
                'Koloni aktif actor tidak ditemukan. Perbarui membership sebelum order jastip.')
        if store_code and not privileged and store_code not in actor_codes:
            raise ValidationError('Toko ini berada di luar koloni aktif Anda.')
        koloni_code = store_code if store_code in actor_codes else sorted(actor_codes)[0]
        order = env['sale.order'].create({
            'company_id': order_company.id,
            'warehouse_id': warehouse.id if warehouse else False,
            'partner_id': partner.id,
            'partner_invoice_id': partner.id,
            'partner_shipping_id': shipping_partner.id,
            'origin': 'NAMLAH-JASTIP',
            'client_order_ref': client_ref,
            'x_is_jastip': True,
            'x_jastip_store_id': store.id,
            'x_jastip_fee_jastip': fee_j,
            'x_jastip_fee_antar': fee_a,
            'x_jastip_price_model': 'struk',
            'x_jastip_prepaid': is_prepaid,
            'x_namlah_semut_id': actor.get('semutId') or '',
            'x_namlah_role_code': 'member',
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_source_app': 'namlah-superapp',
            'x_namlah_template_code': 'jastip_flow',
            'x_namlah_plan_code': f'jastip.{semut_id}.{timestamp_ms}',
            'x_namlah_mobile_status': 'synced',
            'note': full_note,
            'order_line': lines,
        })
        try:
            order.action_confirm()
        except Exception as exc:  # noqa: BLE001 — controller melakukan env.cr.rollback() saat error
            _logger.exception('action_confirm gagal untuk order jastip (semut=%s)', actor.get('semutId'))
            raise ValidationError(
                f'Gagal konfirmasi order jastip: {exc}. Order tidak tersimpan; coba lagi.')

        # ---------------- tugas driver (job jastip)
        project, by_step = self._driver_project_and_stages(koloni_code or 'koloni_kaliwates')
        pickup_txt = f'{store.name} · {(store.street or "alamat tidak diisi")} · {(store.phone or "")}'.strip(' ·')
        item_lines = '\n'.join(
            f'- {qty}x {product_by_id[pid].name}' for pid, qty in normalized)
        task = env['project.task'].namlah_create_mission({
            'name': f'Jastip: {store.name} -> {ship_name}',
            'project_id': project.id,
            'stage_id': by_step['driver_waiting'].id if by_step.get('driver_waiting') else False,
            'x_namlah_koloni_code': koloni_code or '',
            'x_namlah_template_code': 'driver_jobs',
            'x_namlah_plan_code': project.x_namlah_plan_code or '',
            'x_namlah_source_app': 'namlah-superapp',
            'x_namlah_semut_id': actor.get('semutId') or '',
            'x_namlah_role_code': 'kurir',
            'x_namlah_job_kind': 'jastip',
            'x_namlah_fare': fee_a,
            'x_namlah_pickup': pickup_txt,
            'x_namlah_dropoff': ship_address,
            'x_namlah_passenger': ship_name,
            'x_namlah_sale_order_id': order.id,
            'x_namlah_store_partner_id': store.id,
            'x_namlah_mobile_status': 'submitted',
            'x_namlah_proof_status': 'required',
            'description': Markup(
                '<p><b>Tugas Jastip ({store})</b></p><p>Belanjakan:</p>'
                '<pre>{items}</pre>'
                '<p>Estimasi barang Rp {est:,.0f} · model harga <b>struk toko</b>. '
                'Selisih &gt;10% atau barang kosong -> konfirmasi pembeli dulu via WA/Telegram. '
                'Foto struk wajib diunggah ke tugas ini sebelum Selesai.</p>'
            ).format(store=escape(store.name or ''), items=escape(item_lines), est=subtotal),
        })
        task.message_post(body=Markup('Tugas jastip dibuat dari order <b>%s</b>.') % escape(order.name or ''))

        payment = self._jastip_payment_payload(env, order, payment_method, client_ref)

        return self._order_payload(order, cfg, task=task, subtotal=subtotal,
                                   fee_j=fee_j, fee_a=fee_a, payment_method=payment_method) | {'payment': payment}

    # -------------------------------------------------- Xendit (prepaid)
    @api.model
    def _jastip_payment_payload(self, env, order, payment_method, client_ref):
        if payment_method in ('cod', 'transfer', 'cash'):
            labels = {'cod': 'COD / Tunai ke Kurir', 'transfer': 'Transfer', 'cash': 'Bayar di Kasir'}
            return {'method': payment_method, 'status': 'on_order', 'label': labels.get(payment_method, payment_method)}
        return self._maybe_create_xendit_tx(env, order, client_ref, channel=(payment_method if payment_method in ('qris', 'xendit') else 'qris'))

    @api.model
    def _maybe_create_xendit_tx(self, env, order, client_ref, channel='qris', order_company=None):
        """Buat transaksi Xendit (pola sama dengan checkout) + return payload payment.

        Kegagalan Xendit tidak membatalkan order — order tetap terkonfirmasi;
        app menampilkan status error/not_configured dan bisa mencoba ulang.
        Transaksi dilink ke order lewat `sale_order_ids`.
        """
        tx_env = env['payment.transaction'].sudo().with_company(order_company or order.company_id)
        provider = env['payment.provider'].sudo().search(
            [('code', '=', 'xendit'), ('active', '=', True)], limit=1)
        if not provider:
            msg = ('Pembayaran prepaid jastip: Xendit BELUM dikonfigurasi — order tetap '
                   'terkonfirmasi tapi tidak ada sesi pembayaran; kurir tidak bisa Selesai '
                   'sebelum lunas. Konfigurasi payment_xendit dulu (Settings ▸ Payment Providers).')
            _note_payment_issue(order, msg)
            return {'method': channel, 'status': 'not_configured', 'label': 'Xendit',
                    'error': 'Xendit belum dikonfigurasi. Install modul payment_xendit, isi API key '
                             '+ webhook token di Settings ▸ Payment Providers, lalu coba lagi.'}
        channel = (channel or 'qris').strip().lower()
        method = env['payment.method'].sudo().search(
            [('code', '=', channel), ('provider_id', '=', provider.id)], limit=1)
        if not method:
            method = env['payment.method'].sudo().search(
                [('code', '=', 'qris'), ('provider_id', '=', provider.id)], limit=1)
            channel = 'qris'
        if not method:
            msg = f'Pembayaran prepaid jastip: method Xendit {channel!r} tidak tersedia di provider — order tidak punya sesi bayar; kurir tidak bisa Selesai sebelum lunas.'
            _note_payment_issue(order, msg)
            return {'method': channel, 'status': 'not_configured', 'label': f'Xendit ({channel})',
                    'error': f"Method Xendit {channel!r} tidak tersedia di provider ini."}

        partner = order.partner_id
        prefix = re.sub(r'[^a-z0-9_.-]', '_', (client_ref or '').lower()).strip('._-')[:60] or 'jastip'
        try:
            reference = tx_env._compute_reference(provider.code, prefix=prefix)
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
                'sale_order_ids': [(6, 0, [order.id])],
            })
            values = tx._get_processing_values()
        except Exception as exc:  # noqa: BLE001 — order tetap terkonfirmasi; laporkan error bayar
            _logger.exception('Gagal membuat transaksi Xendit untuk order jastip %s', order.id)
            tx = locals().get('tx')
            _note_payment_issue(order, f'Pembayaran prepaid jastip GAGAL dibuat (Xendit error: {exc}). '
                                       'Order tetap terkonfirmasi tapi kurir tidak bisa Selesai sebelum lunas. '
                                       'Selesaikan manual / buat ulang sesi bayar.')
            return {'method': channel, 'status': 'error', 'label': f'Xendit ({channel})',
                    'reference': tx.reference if tx else None,
                    'error': f'Xendit gagal membuat sesi pembayaran: {exc}'}
        redirect_url = values.get('api_url')
        if redirect_url:
            return {'method': channel, 'status': 'pending', 'label': f'Xendit ({channel})',
                    'reference': tx.reference, 'redirectUrl': redirect_url}
        _note_payment_issue(order, 'Pembayaran prepaid jastip: Xendit tidak mengembalikan URL pembayaran — sesi bayar tidak bisa dibuka; kurir tidak bisa Selesai sebelum lunas.')
        return {'method': channel, 'status': 'error', 'label': f'Xendit ({channel})',
                'reference': tx.reference,
                'error': values.get('error') or 'Xendit tidak mengembalikan URL pembayaran.'}


    # -------------------------------------------------- payload
    @api.model
    def _order_payload(self, order, cfg, replayed=False, task=None, subtotal=None,
                       fee_j=None, fee_a=None, payment_method=None):
        item_total = (order.amount_total or 0.0) - (order.x_jastip_fee_jastip or 0.0) - (order.x_jastip_fee_antar or 0.0)
        return {
            'saleOrderId': order.id,
            'saleOrderName': order.name,
            'clientRef': order.client_order_ref or '',
            'total': order.amount_total,
            'subtotalBarang': subtotal if subtotal is not None else item_total,
            'feeJastip': fee_j if fee_j is not None else order.x_jastip_fee_jastip,
            'feeAntar': fee_a if fee_a is not None else order.x_jastip_fee_antar,
            'maxOrderTotal': cfg.max_order_total,
            'transactionModel': cfg.transaction_model,
            'priceModel': 'struk',
            'priceKind': '',
            'state': order.state,
            'store': {
                'id': order.x_jastip_store_id.id if order.x_jastip_store_id else 0,
                'name': order.x_jastip_store_id.name if order.x_jastip_store_id else '',
                'chain': order.x_jastip_store_id.x_jastip_chain if order.x_jastip_store_id else '',
            },
            'taskId': task.id if task else False,
            'payment': {'method': payment_method or ('cod' if cfg.transaction_model == 'cod' else 'qris'),
                        'status': 'on_order',
                        'label': 'COD / Tunai ke Kurir' if cfg.transaction_model == 'cod' else 'QRIS (Xendit)'},
            'note': 'Harga barang mengikuti struk toko; estimasi bukan harga final.',
            'replayed': replayed,
        }

    # -------------------------------------------------- toko list (API/web)
    @api.model
    def list_stores(self, koloni='', chain='', q=''):
        env = self.env
        domain = [('x_namlah_partner_kind', '=', 'toko_jastip')]
        if koloni:
            domain.append(('x_namlah_koloni_code', '=', koloni))
        if chain:
            domain.append(('x_jastip_chain', '=', chain))
        require_permit = self.get_config().require_store_permit
        stores = env['res.partner'].search(domain, order='x_jastip_active desc, name asc', limit=200)
        out = []
        for s in stores:
            if q:
                ql = q.lower()
                if not any(ql in str(v or '').lower() for v in (s.name, s.street, s.city, s.x_jastip_store_code)):
                    continue
            permit = s.x_jastip_permit_status or 'none'
            out.append({
                'id': s.id,
                'name': s.name,
                'chain': s.x_jastip_chain or 'other',
                'storeCode': s.x_jastip_store_code or '',
                'active': s.x_jastip_active,
                'permitStatus': permit,
                'permitVerified': permit != 'none',
                'street': s.street or '',
                'city': s.city or '',
                'phone': s.phone or '',
                'latitude': getattr(s, 'x_namlah_latitude', False) or 0.0,
                'longitude': getattr(s, 'x_namlah_longitude', False) or 0.0,
                'koloni': s.x_namlah_koloni_code or '',
                'usable': s.x_jastip_active and (not require_permit or permit != 'none'),
            })
        return out
