"""Transaksi pinjam / barang gratis milik koloni.

Satu baris = satu transaksi. Setiap transaksi otomatis punya satu project.task
di project `Pinjam — <koloni>` (riwayat + activities wajib foto & follow-up).

ADR-002 §11.1: koloni = `hr.department` + `x_namlah_koloni_code`; company hanya
satu ledger. Pemakaian `company_id` di modul ini adalah mirror transisi
`ADR-002 §7.5 transitional (sunset: 2026-12-31)` dan bukan pembeda koloni.
"""
import base64
import logging
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.binary import BinaryBytes

from odoo.addons.namlah_whatsapp.services.whatsapp_sender import send_whatsapp

_logger = logging.getLogger(__name__)

AKTIVITI_AMBIL = 'Pinjam — Bukti Ambil (Foto)'
AKTIVITI_FOLLOWUP = 'Pinjam — Follow-up Kembali'
AKTIVITI_VERIFIKASI = 'Pinjam — Verifikasi Kembali (Foto)'
AKTIVITI_GRATIS = 'Pinjam — Bukti Penyerahan Gratis (Foto)'

ROLE_OPERATOR = ('kasir', 'agen', 'ratu', 'admin')
# ADR-002 §7.5 transitional — company mirror satu ledger, BUKAN koloni.
ADR002_TRANSITIONAL = 'ADR-002 §7.5 transitional (sunset: 2026-12-31)'


class XNamlahPinjam(models.Model):
    _name = 'x_namlah.pinjam'
    _description = 'Namlah Pinjam — Transaksi Pinjaman & Barang Gratis'
    _order = 'id desc'
    _rec_name = 'x_ref'

    x_ref = fields.Char(string='No. Transaksi', readonly=True, copy=False, index=True)
    x_mode = fields.Selection(
        [('pinjam', 'Dipinjam (kembali)'), ('gratis', 'Gratis (milik penerima)')],
        string='Jenis', default='pinjam', required=True,
    )
    x_state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('dipinjam', 'Dipinjam'),
            ('kembali', 'Sudah Kembali'),
            ('gratis', 'Gratis Terbit'),
            ('hilang', 'Hilang / Rusak'),
            ('batal', 'Dibatalkan'),
        ],
        string='Status', default='draft', required=True, index=True,
    )

    x_borrower_partner_id = fields.Many2one(
        'res.partner', string='Peminjam / Penerima', required=True, ondelete='restrict',
    )
    x_semut_id = fields.Char(string='Semut-ID Peminjam', index=True)
    x_owner_koloni_code = fields.Char(
        string='Koloni Pemilik Stok', required=True, index=True,
        help='Koloni yang menanggung stok dan jaminan barang.',
    )
    x_borrower_koloni_code = fields.Char(string='Koloni Peminjam', index=True)
    x_alias_link_id = fields.Many2one(
        'x_namlah.koloni.link', string='Aliansi Lintak Koloni', ondelete='set null',
    )

    x_submission_id = fields.Many2one(
        'x_namlah.product.submission', string='Submission Barang Bekas',
        ondelete='set null', index=True,
        help='Satu transaksi merujuk ke satu submission barang bekas (koin gratis/pinjam).',
    )
    x_product_id = fields.Many2one('product.product', string='Barang', required=True, ondelete='restrict')
    x_unit_id = fields.Many2one('x_namlah.qr.unit', string='Unit Serial QR', ondelete='set null')
    x_serial = fields.Char(string='Serial', index=True)

    x_location_src_id = fields.Many2one('stock.location', string='Lokasi Asal Koloni', ondelete='set null')
    x_location_loan_id = fields.Many2one('stock.location', string='Lokasi Dipinjam', ondelete='set null')
    x_location_free_id = fields.Many2one('stock.location', string='Lokasi Barang Gratis', ondelete='set null')

    x_date_pinjam = fields.Datetime(string='Waktu Ambil', default=fields.Datetime.now)
    x_due_date = fields.Date(string='Jatuh Tempo', index=True)
    x_date_kembali = fields.Datetime(string='Waktu Kembali')

    x_deposit = fields.Float(string='Jaminan / Deposit (Rp)', default=0.0)
    x_deposit_state = fields.Selection(
        [('none', 'Tanpa jaminan'), ('held', 'Ditahan'),
         ('refunded', 'Dikembalikan'), ('forfeited', 'Dilewatkan')],
        string='Status Jaminan', default='none',
    )
    x_condition_out = fields.Selection(
        [('baik', 'Baik'), ('rusak', 'Rusak')], string='Kondisi Saat Ambil', default='baik',
    )
    x_condition_in = fields.Selection(
        [('baik', 'Baik'), ('rusak', 'Rusak'), ('hilang', 'Hilang')],
        string='Kondisi Saat Kembali',
    )

    x_photo_out = fields.Binary(string='Bukti Foto Saat Ambil', attachment=True)
    x_photo_in = fields.Binary(string='Bukti Foto Saat Kembali', attachment=True)

    x_project_id = fields.Many2one('project.project', string='Project Pinjam', ondelete='set null')
    x_task_id = fields.Many2one('project.task', string='Task Riwayat Transaksi', ondelete='set null')
    x_ledger_out_id = fields.Many2one('x_namlah.qr.ledger', string='Ledger QR Keluar', ondelete='set null')
    x_ledger_in_id = fields.Many2one('x_namlah.qr.ledger', string='Ledger QR Masuk', ondelete='set null')
    x_stock_move_out_id = fields.Many2one('stock.move', string='Stok Keluar', ondelete='set null')
    x_stock_move_in_id = fields.Many2one('stock.move', string='Stok Masuk', ondelete='set null')
    x_stock_note = fields.Char(string='Catatan Stok', readonly=True)

    x_notes = fields.Text(string='Catatan')
    # ADR-002 §7.5 transitional (sunset: 2026-12-31): company = satu ledger,
    # bukan koloni. Pembeda koloni ada di x_owner_koloni_code / department.
    company_id = fields.Many2one(
        'res.company', string='Company (ledger)',
        default=lambda self: self.env.company,
        help=ADR002_TRANSITIONAL + ' — jangan dipakai sebagai scope/ACL koloni.',
    )

    # ------------------------------------------------------------------ helper
    @api.model
    def _namlah_param_int(self, key, default):
        try:
            ICP = self.env['ir.config_parameter'].sudo()
            return int(ICP.get_int(key, default))
        except (TypeError, ValueError):
            return default

    @api.model
    def _namlah_department(self, koloni_code):
        """ADR-002 §11.1: unit koloni dari `hr.department` (kanonik)."""
        code = (koloni_code or '').strip()
        if not code:
            return None
        try:
            Department = self.env['hr.department'].sudo()
        except Exception:
            return None
        if 'x_namlah_koloni_code' not in Department._fields:
            return None
        return Department.search([('x_namlah_koloni_code', '=', code)], limit=1)

    @api.model
    def _namlah_location_koloni_vals(self, code):
        """ADR-002 D6: lokasi virtual membawa kode koloni + department."""
        vals = {}
        try:
            Location = self.env['stock.location']
        except Exception:
            return vals
        if 'x_namlah_koloni_code' in Location._fields:
            vals['x_namlah_koloni_code'] = code
        department = self._namlah_department(code)
        if department and 'x_namlah_department_id' in Location._fields:
            vals['x_namlah_department_id'] = department.id
        return vals

    @api.model
    def _namlah_location(self, koloni_code, kind):
        """Lokasi virtual koloni: pinjam (asal) / dipinjam / gratis. Idempoten."""
        code = (koloni_code or '').strip() or 'Umum'
        names = {
            'pinjam': f'Pinjaman — {code}',
            'dipinjam': f'Dipinjam — {code}',
            'gratis': f'Mainan Gratis — {code}',
        }
        name = names[kind]
        Location = self.env['stock.location'].sudo()
        loc = Location.search([('name', '=', name), ('usage', '=', 'internal')], limit=1)
        if loc:
            return loc
        root = Location.search([('name', '=', 'Namlah Virtual'), ('usage', '=', 'view')], limit=1)
        if not root:
            root = Location.create({'name': 'Namlah Virtual', 'usage': 'view'})
        view_name = f'Virtual — {code}'
        view = Location.search([
            ('name', '=', view_name), ('usage', '=', 'view'), ('location_id', '=', root.id),
        ], limit=1)
        koloni_vals = self._namlah_location_koloni_vals(code)
        if not view:
            view = Location.create({
                'name': view_name, 'usage': 'view', 'location_id': root.id, **koloni_vals,
            })
        return Location.create({
            'name': name, 'usage': 'internal', 'location_id': view.id, **koloni_vals,
        })

    @api.model
    def _namlah_partner_koloni_code(self, partner):
        """Kode koloni dari membership aktif + employee/department.

        ADR-002 D2/D3/§11.1: `hr.employee`, `hr.department`, dan membership
        aktif adalah satu-satunya sumber kanonik. Mirror
        `res.partner.x_namlah_koloni_code` tidak pernah dipakai; tanpa kode
        kanonik kembalikan '' supaya eligibility menolak peminjam (fail closed).
        """
        if not partner:
            return ''
        codes = []
        try:
            Member = self.env['x_namlah.membership'].sudo()
            fields = getattr(Member, '_fields', {})
            domain = [('x_partner_id', '=', partner.id)] if 'x_partner_id' in fields else []
            if 'x_status' in fields:
                domain.append(('x_status', '=', 'active'))
            if 'x_active' in fields:
                domain.append(('x_active', '=', True))
            if 'x_renewal_state' in fields:
                domain.append(('x_renewal_state', '!=', 'expired'))
            rows = Member.search(domain, limit=10) if domain else Member
            for row in rows:
                if (getattr(row, 'x_status', None) or '') != 'active':
                    continue
                if getattr(row, 'x_active', True) is False:
                    continue
                if (getattr(row, 'x_renewal_state', None) or '') == 'expired':
                    continue
                for value in (
                    getattr(row, 'x_koloni_code', False),
                    getattr(getattr(row, 'x_koloni_partner_id', None),
                            'x_namlah_koloni_code', False),
                    getattr(getattr(row, 'x_department_id', None),
                            'x_namlah_koloni_code', False),
                ):
                    code = (value or '').strip()
                    if code:
                        codes.append(code)
        except Exception:
            pass
        try:
            Employee = self.env['hr.employee'].sudo()
            employee = Employee.search([('partner_id', '=', partner.id)], limit=1)
        except Exception:
            employee = None
        if employee:
            for value in (
                getattr(employee, 'x_namlah_koloni_code', False),
                getattr(getattr(employee, 'department_id', None),
                        'x_namlah_koloni_code', False),
            ):
                code = (value or '').strip()
                if code:
                    codes.append(code)
        # Tanpa membership/employee+department yang memvalidasi koloni, tolak.
        return sorted(set(codes))[0] if codes else ''

    def _namlah_eligibility_error(self, borrower, owner_code):
        """Peminjam wajib punya Semut-ID, terdaftar di koloni, dan/atau beraliansi."""
        self.ensure_one()
        if not (borrower.x_namlah_semut_id or '').strip():
            return _('Peminjam wajib memiliki Semut-ID.')
        borrower_code = self._namlah_partner_koloni_code(borrower)
        if not borrower_code:
            return _('Peminjam belum terdaftar di koloni mana pun (termasuk koloni LokalMart).')
        if borrower_code == owner_code:
            return None
        link = self.env['x_namlah.koloni.link'].sudo().search([
            '|',
            '&', ('x_from_koloni_code', '=', owner_code), ('x_to_koloni_code', '=', borrower_code),
            '&', ('x_from_koloni_code', '=', borrower_code), ('x_to_koloni_code', '=', owner_code),
            ('x_status', '=', 'approved'),
        ], limit=1)
        if link:
            self.x_alias_link_id = link.id
            return None
        return _('Peminjam bukan anggota koloni pemilik dan tidak ada aliansi aktif antar koloni.')

    def _namlah_activity_type(self, name):
        ActivityType = self.env['mail.activity.type'].sudo()
        activity_type = ActivityType.search([('name', '=', name)], limit=1)
        if activity_type:
            return activity_type
        try:
            return ActivityType.create({'name': name, 'category': 'default'})
        except Exception:
            return self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)

    @api.model
    def _namlah_active_role_domain(self, prefix, roles):
        """D3: role hanya diakui dari membership aktif (belum expired)."""
        domain = [(f'{prefix}.x_role_code', 'in', tuple(roles))]
        try:
            membership_fields = self.env['x_namlah.membership']._fields
        except Exception:
            membership_fields = {}
        if 'x_status' in membership_fields:
            domain.append((f'{prefix}.x_status', '=', 'active'))
        if 'x_active' in membership_fields:
            domain.append((f'{prefix}.x_active', '=', True))
        if 'x_renewal_state' in membership_fields:
            domain.append((f'{prefix}.x_renewal_state', '!=', 'expired'))
        return domain

    def _namlah_users(self, koloni_code, roles):
        """Operator koloni from hr.employee/department + membership aktif.

        ADR-002 §11.1: `company_ids` tidak dipakai. Mirror `res.partner` hanya
        dipakai sebagai diagnostik transisi (bukan discriminator aktif).
        """
        code = (koloni_code or '').strip()
        User = self.env['res.users'].sudo()
        fallback = User.browse(2).exists().filtered('active')
        if not code:
            return fallback
        try:
            Employee = self.env['hr.employee']
            employee_fields = Employee._fields
        except Exception:
            Employee = None
            employee_fields = {}
        users = User
        if Employee is not None and 'employee_id' in User._fields \
                and 'x_namlah_koloni_code' in employee_fields:
            try:
                membership_fields = self.env['x_namlah.membership']._fields
            except Exception:
                membership_fields = {}
            branches = [
                ('employee_id.x_namlah_koloni_code', '=', code),
                ('employee_id.department_id.x_namlah_koloni_code', '=', code),
            ]
            has_membership = ('x_membership_id' in employee_fields
                              and membership_fields)
            if has_membership and 'x_koloni_code' in membership_fields:
                branches.append(('employee_id.x_membership_id.x_koloni_code', '=', code))
            # Prefix OR: (employee OR department OR membership) AND role aktif.
            domain = [('active', '=', True)] + ['|'] * (len(branches) - 1) + branches
            if has_membership:
                domain += self._namlah_active_role_domain(
                    'employee_id.x_membership_id', roles)
            users = User.search(domain)
        if not users:
            # ADR-002 §7.5 transitional (sunset: 2026-12-31): mirror partner
            # hanya dilaporkan, tidak dipakai untuk memilih operator.
            mirror = User.search([
                ('active', '=', True),
                ('partner_id.x_namlah_koloni_code', '=', code),
                ('partner_id.x_namlah_role_code', 'in', tuple(roles)),
            ]) if 'partner_id' in User._fields else User
            if mirror:
                _logger.info(
                    'namlah_pinjam: %s operator hanya ada di mirror partner (%s); '
                    'backfill hr.employee/membership diperlukan.', ADR002_TRANSITIONAL, code)
            users = fallback
        return users

    def _namlah_ensure_activity(self, type_name, users, summary, note, deadline):
        if not self.x_task_id or not users:
            return 0
        model = self.env['ir.model'].sudo().search([('model', '=', 'project.task')], limit=1)
        activity_type = self._namlah_activity_type(type_name)
        if not model or not activity_type:
            return 0
        Activity = self.env['mail.activity'].sudo()
        made = 0
        for user in users:
            exists = Activity.search([
                ('res_model_id', '=', model.id), ('res_id', '=', self.x_task_id.id),
                ('activity_type_id', '=', activity_type.id), ('user_id', '=', user.id),
                ('summary', '=', summary),
            ], limit=1)
            if exists:
                continue
            try:
                Activity.create({
                    'res_model_id': model.id,
                    'res_id': self.x_task_id.id,
                    'activity_type_id': activity_type.id,
                    'user_id': user.id,
                    'summary': summary,
                    'note': note,
                    'date_deadline': deadline,
                    'automated': True,
                })
                made += 1
            except Exception:
                _logger.warning('namlah_pinjam: gagal buat activity %s', type_name, exc_info=True)
        return made

    def _namlah_borrower_user(self):
        return self.env['res.users'].sudo().search([
            ('partner_id', '=', self.x_borrower_partner_id.id), ('active', '=', True),
        ], limit=1)

    def _namlah_set_stage(self, stage_name, proof=None):
        task = self.x_task_id.sudo()
        if not task:
            return False
        step_map = {
            'Diajukan': 'pinjam_requested',
            'Siap Diambil': 'pinjam_ready',
            'Dipinjam': 'pinjam_active',
            'Menunggu Kembali': 'pinjam_returned',
            'Selesai': 'pinjam_done',
            'Dibatalkan': 'pinjam_cancelled',
        }
        proof_status = (proof or '').strip().lower() or None
        if proof_status == 'not_required':
            proof_status = 'none'
        step_code = step_map.get(stage_name, stage_name)
        stage = self.x_project_id._namlah_pinjam_stage(stage_name)
        try:
            task.namlah_set_stage(
                stage_code=step_code,
                stage=stage,
                proof_status=proof_status,
                force=True,
                reason=f'Transisi otomatis pinjam: {stage_name}',
            )
        except Exception as exc:
            # Fallback aman: jaga perilaku lama bila stage/step belum sinkron.
            if not stage:
                return False
            _logger.warning(
                'namlah_pinjam: namlah_set_stage gagal untuk %s (%s); '
                'mencoba ulang lewat Service API.', self.x_ref, exc, exc_info=True,
            )
            task.namlah_set_stage(
                stage_code=step_code,
                stage=stage,
                proof_status=proof_status,
                force=True,
                reason=(
                    f'Pinjam {self.x_ref}: transisi otomatis ke {stage_name} '
                    'dengan fallback sinkronisasi stage/step.'
                ),
            )
        return True

    def _namlah_append_ledger(self, direction, note=''):
        if not self.x_unit_id:
            return None
        out = direction == 'out'
        vals = {
            'unit_id': self.x_unit_id.id,
            'x_method': 'scan_unit',
            'x_from_kind': 'koloni' if out else 'peminjam',
            'x_from_name': self.x_owner_koloni_code if out else self.x_borrower_partner_id.name,
            'x_to_kind': 'peminjam' if out else 'koloni',
            'x_to_name': self.x_borrower_partner_id.name if out else self.x_owner_koloni_code,
            'x_actor_partner_id': self.x_borrower_partner_id.id,
            'x_location_name': (self.x_location_src_id.name if out else self.x_location_loan_id.name) or '',
            'x_note': note or (f'{self.x_ref} — ' + ('dipinjamkan' if out else 'dikembalikan')),
            'x_document_ref': self.x_ref,
        }
        return self.env['x_namlah.qr.ledger'].sudo().create(vals)

    def _namlah_stock_move(self, src, dest, note):
        """Perpindahan stok koloni (best-effort; kegagalan dicatat, tidak menggagalkan)."""
        product = self.x_product_id
        if not getattr(product, 'is_storable', False) or not src or not dest:
            return None
        try:
            Move = self.env['stock.move'].sudo()
            move_vals = {
                'name': note or self.x_ref,
                'product_id': product.id,
                'product_uom_qty': 1.0,
                'product_uom': product.uom_id.id,
                'location_id': src.id,
                'location_dest_id': dest.id,
            }
            # ADR-002 D6: setiap pergerakan stok ikut kode/department koloni.
            if 'x_namlah_koloni_code' in Move._fields:
                move_vals['x_namlah_koloni_code'] = self.x_owner_koloni_code
            department = self._namlah_department(self.x_owner_koloni_code)
            if department and 'x_namlah_department_id' in Move._fields:
                move_vals['x_namlah_department_id'] = department.id
            move = Move.create(move_vals)
            move._action_confirm()
            move._action_done()
            return move
        except Exception as exc:
            self.x_stock_note = f'Stok gagal dicatat: {exc}'[:200]
            _logger.warning('namlah_pinjam: stock.move gagal untuk %s: %s', self.x_ref, exc, exc_info=True)
            return None

    def _namlah_write_photo(self, kind, data_b64):
        """Simpan bukti foto di transaksi + lampiran project.task."""
        self.ensure_one()
        raw = (data_b64 or '').strip()
        if raw.startswith('data:'):
            raw = raw.split(',', 1)[-1] if ',' in raw else ''
        if not raw:
            raise UserError(_('Foto bukti wajib diisi.'))
        if len(raw) > 6_000_000:
            raise UserError(_('Foto terlalu besar (maks. ~4,5 MB).'))
        try:
            decoded = base64.b64decode(raw, validate=False)
        except Exception:
            raise UserError(_('Format foto tidak valid.'))

        field = 'x_photo_out' if kind == 'out' else 'x_photo_in'
        name = f'bukti_{kind}_{self.x_ref or self.id}.jpg'
        photo = BinaryBytes(decoded, filename=name)
        self.write({field: photo})
        if self.x_task_id:
            # Odoo 20: ir.attachment memakai field `raw` (bukan `datas` lagi).
            self.env['ir.attachment'].sudo().with_context(
                image_no_postprocess=True,
            ).create({
                'name': name,
                'raw': photo,
                'res_model': 'project.task',
                'res_id': self.x_task_id.id,
            })
            if kind == 'out':
                self.x_task_id.namlah_submit_proof(
                    'approved',
                    mobile_status='submitted',
                    note=_('Bukti foto saat ambil sudah diunggah.'),
                )
            else:
                self.x_task_id.message_post(body=_('Bukti foto saat kembali sudah diunggah.'))
        return True

    # ------------------------------------------------------------------ lifecycle
    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            borrower = rec.x_borrower_partner_id
            rec.write({
                'x_ref': f'PJ-{rec.id:05d}',
                'x_semut_id': (borrower.x_namlah_semut_id or '').strip(),
                'x_borrower_koloni_code': rec._namlah_partner_koloni_code(borrower),
            })
            err = rec._namlah_eligibility_error(borrower, rec.x_owner_koloni_code)
            if err:
                raise ValidationError(err)
            rec._namlah_check_quota()
            if rec.x_mode == 'pinjam' and not rec.x_due_date:
                # Batas waktu dari submission barang bekas dipakai lebih dulu;
                # bila kosong, jatuh tempo default koloni.
                rec.x_due_date = rec.x_submission_id.x_pinjam_due_date or (
                    fields.Date.today() + timedelta(
                        days=max(1, rec._namlah_param_int('namlah.pinjam.max_days', 7))))
            rec._namlah_prepare_locations_and_task()
        return records

    def _namlah_check_quota(self):
        self.ensure_one()
        key = 'namlah.pinjam.max_gratis' if self.x_mode == 'gratis' else 'namlah.pinjam.max_active'
        max_active = self._namlah_param_int(key, 1)
        if max_active <= 0:
            return
        # Draft ikut dihitung supaya antrean tidak bisa dibanjeri permintaan.
        states = ['draft', 'dipinjam'] if self.x_mode == 'pinjam' else ['draft', 'gratis']
        active = self.search_count([
            ('x_borrower_partner_id', '=', self.x_borrower_partner_id.id),
            ('x_mode', '=', self.x_mode),
            ('x_state', 'in', states),
            ('id', '!=', self.id),
        ])
        if active >= max_active:
            raise ValidationError(_(
                'Kuota pinjam terlampaui: maksimal %s transaksi aktif per ID pengguna.', max_active))

    def _namlah_prepare_locations_and_task(self):
        self.ensure_one()
        src = self._namlah_location(self.x_owner_koloni_code, 'pinjam')
        loan_loc = self._namlah_location(self.x_owner_koloni_code, 'dipinjam')
        free_loc = self._namlah_location(self.x_owner_koloni_code, 'gratis')
        self.write({
            'x_location_src_id': src.id,
            'x_location_loan_id': loan_loc.id,
            'x_location_free_id': free_loc.id,
        })
        # ADR-002 §7.5 transitional (sunset: 2026-12-31): company = satu ledger;
        # kunci project tetap x_namlah_koloni_code (bukan company).
        company_id = self.env.company.id or False
        project = self.env['project.project']._namlah_get_pinjam_project(
            self.x_owner_koloni_code,
            company_id=company_id,
            wilayah_code=self.x_borrower_koloni_code or self.x_owner_koloni_code,
        )
        stage = project._namlah_pinjam_stage('Diajukan')
        label = 'Mainan gratis' if self.x_mode == 'gratis' else 'Pinjam'
        users = self._namlah_users(self.x_owner_koloni_code, ROLE_OPERATOR)
        task_vals = {
            'name': f'{label}: {self.x_product_id.display_name} — '
                    f'{self.x_borrower_partner_id.name} ({self.x_ref})'[:200],
            'project_id': project.id,
            **({'stage_id': stage.id} if stage else {}),
            'company_id': project.company_id.id or company_id,
            'x_namlah_koloni_code': self.x_owner_koloni_code,
            'x_lokal_wilayah_code': project.x_lokal_wilayah_code or self.x_owner_koloni_code,
            'x_namlah_plan_code': f'pinjam_barang.{self.x_owner_koloni_code}.{self.x_ref}',
            'x_namlah_template_code': 'pinjam_barang',
            'x_namlah_source_app': 'namlah-pinjam',
            'x_namlah_semut_id': self.x_semut_id,
            'x_namlah_role_code': 'member',
            'x_namlah_actor_partner_id': self.x_borrower_partner_id.id,
            'x_namlah_mobile_status': 'draft',
            'x_namlah_proof_status': 'required',
            'x_namlah_product_id': self.x_product_id.id,
            'x_namlah_pinjam_id': self.id,
            'date_deadline': self.x_due_date,
            'user_ids': [(6, 0, users.ids)],
        }
        task = self.env['project.task'].sudo().namlah_create_mission(task_vals)
        self.write({'x_project_id': project.id, 'x_task_id': task.id})
        activity_name = AKTIVITI_GRATIS if self.x_mode == 'gratis' else AKTIVITI_AMBIL
        summary = f'[{self.x_ref}] Unggah bukti foto saat {"serah" if self.x_mode == "gratis" else "ambil"}'
        targets = self._namlah_borrower_user() | users
        self._namlah_ensure_activity(
            activity_name, targets, summary,
            f'Transaksi {self.x_ref}: {self.x_product_id.display_name}. '
            f'Serial: {self.x_serial or "-"}. Wilayah: {self.x_owner_koloni_code}.',
            fields.Date.today(),
        )

    def action_confirm(self):
        """Kasir/Ratu serahkan barang. Butuh bukti foto saat ambil."""
        for rec in self:
            if rec.x_state != 'draft':
                raise UserError(_('Transaksi %s sudah diproses.', rec.x_ref))
            if not rec.x_photo_out:
                raise UserError(_('Bukti foto saat ambil wajib diunggah sebelum menyerahkan barang.'))
            if rec.x_unit_id and rec.x_unit_id.x_status == 'dipinjam':
                raise UserError(_('Serial %s sedang dipinjam.', rec.x_serial))

            is_free = rec.x_mode == 'gratis'
            rec.x_ledger_out_id = rec._namlah_append_ledger('out')
            move = rec._namlah_stock_move(
                rec.x_location_src_id,
                rec.x_location_free_id if is_free else rec.x_location_loan_id,
                f'{rec.x_ref} — ' + ('gratis' if is_free else 'dipinjamkan'),
            )
            rec.x_stock_move_out_id = move.id if move else False
            if rec.x_unit_id:
                rec.x_unit_id.sudo().write({
                    'x_status': 'gratis' if is_free else 'dipinjam',
                    'x_last_pinjam_id': rec.id,
                    'x_location_name': (rec.x_location_free_id if is_free else rec.x_location_loan_id).name,
                })

            if is_free:
                rec.write({
                    'x_state': 'gratis',
                    'x_deposit_state': 'none' if not rec.x_deposit else 'held',
                    'x_condition_in': False,
                })
                rec._namlah_set_stage('Selesai', proof='approved')
            else:
                rec.write({
                    'x_state': 'dipinjam',
                    'x_deposit_state': 'held' if rec.x_deposit else 'none',
                })
                rec._namlah_set_stage('Dipinjam', proof='approved')
                targets = rec._namlah_borrower_user() | rec._namlah_users(rec.x_owner_koloni_code, ROLE_OPERATOR)
                rec._namlah_ensure_activity(
                    AKTIVITI_FOLLOWUP, targets,
                    f'[{rec.x_ref}] Kembalikan barang',
                    f'Jatuh tempo: {rec.x_due_date or "-"}. Serial: {rec.x_serial or "-"}.',
                    rec.x_due_date or fields.Date.today(),
                )
            kata = 'diserahkan gratis' if is_free else 'dipinjamkan'
            serial = rec.x_serial or 'tanpa serial'
            tempo = rec.x_due_date or '-'
            rec._namlah_send_wa(
                f'Halo {rec.x_borrower_partner_id.name}! Barang *{rec.x_product_id.display_name}* '
                f'({serial}) sudah {kata} kepada Anda. Jatuh tempo: {tempo}. '
                f'Bukti foto wajib diunggah di aplikasi Lokalmart.'
            )
        return True

    def action_return(self):
        """Terima kembali barang pinjaman; butuh bukti foto saat kembali."""
        for rec in self:
            if rec.x_mode != 'pinjam' or rec.x_state != 'dipinjam':
                raise UserError(_('Transaksi %s bukan pinjaman aktif.', rec.x_ref))
            if not rec.x_photo_in:
                raise UserError(_('Bukti foto saat kembali wajib diunggah.'))
            rec.x_ledger_in_id = rec._namlah_append_ledger('in')
            move = rec._namlah_stock_move(
                rec.x_location_loan_id, rec.x_location_src_id,
                f'{rec.x_ref} — dikembalikan',
            )
            rec.x_stock_move_in_id = move.id if move else False
            if rec.x_unit_id:
                rec.x_unit_id.sudo().write({
                    'x_status': 'in_stock' if (rec.x_condition_in or 'baik') == 'baik' else 'hilang',
                    'x_location_name': rec.x_location_src_id.name,
                })
            rec.write({
                'x_state': 'kembali',
                'x_date_kembali': fields.Datetime.now(),
                'x_deposit_state': 'refunded' if rec.x_deposit else 'none',
            })
            rec._namlah_set_stage('Menunggu Kembali', proof='approved')
            targets = rec._namlah_users(rec.x_owner_koloni_code, ROLE_OPERATOR)
            rec._namlah_ensure_activity(
                AKTIVITI_VERIFIKASI, targets,
                f'[{rec.x_ref}] Verifikasi barang kembali',
                f'Kondisi: {rec.x_condition_in or "-"}. Serial: {rec.x_serial or "-"}.',
                fields.Date.today(),
            )
        return True

    def action_verify_return(self):
        """Kasir/Ratu sahkan kondisi barang → task Selesai."""
        for rec in self:
            if rec.x_state != 'kembali':
                raise UserError(_('Barang belum dikembalikan.'))
            rec._namlah_set_stage('Selesai', proof='approved')
        return True

    def action_mark_lost(self):
        for rec in self:
            if rec.x_state not in ('dipinjam', 'kembali'):
                raise UserError(_('Hanya pinjaman aktif yang bisa ditandai hilang.'))
            rec._namlah_append_ledger('in', note=f'{rec.x_ref} — hilang/rusak')
            if rec.x_unit_id:
                rec.x_unit_id.sudo().write({'x_status': 'hilang'})
            rec.write({
                'x_state': 'hilang',
                'x_deposit_state': 'forfeited' if rec.x_deposit else 'none',
                'x_date_kembali': fields.Datetime.now(),
            })
            rec._namlah_set_stage('Selesai', proof='approved')
        return True

    def action_cancel(self):
        for rec in self:
            if rec.x_state not in ('draft',):
                raise UserError(_('Transaksi %s tidak bisa dibatalkan.', rec.x_ref))
            rec.write({'x_state': 'batal'})
            rec._namlah_set_stage('Dibatalkan', proof='not_required')
        return True

    def action_send_reminder(self):
        for rec in self:
            if rec.x_state != 'dipinjam':
                continue
            rec._namlah_send_wa(
                f'Pengingat Lokalmart: barang *{rec.x_product_id.display_name}* '
                f'({rec.x_serial or "-"}) jatuh tempo {rec.x_due_date or "-"}. '
                f'Kembalikan ke kasir wilayah {rec.x_owner_koloni_code} dengan bukti foto.'
            )
        return True

    def _namlah_send_wa(self, body):
        try:
            send_whatsapp(
                self.env, self.x_borrower_partner_id, body,
                res_model='x_namlah.pinjam', res_id=self.id,
                koloni_code=self.x_owner_koloni_code,
            )
        except Exception:
            _logger.warning('namlah_pinjam: WA gagal untuk %s', self.x_ref, exc_info=True)

    def action_open_task(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'project.task',
            'res_id': self.x_task_id.id if self.x_task_id else False,
            'view_mode': 'form',
            'target': 'current',
        }
