"""Batch QR Trace — ADR-002 §11.1.

Koloni adalah `hr.department` + `x_namlah_koloni_code`. Field company pada
owner awal hanya ADR-002 §7.5 transitional mirror (satu ledger Yayasan),
bukan discriminator koloni. Sunset 2026-12-31 setelah migrasi live.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Berlaku untuk semua serial Namlah: NAM-<FACT>-<YYMM>-<seq05d>
_SERIAL_PREFIX = 'NAM-'


def sanitize_factory_code(value):
    raw = (value or '').strip().upper()
    alnum = ''.join(c for c in raw if c.isalnum())[:6]
    return alnum or 'NAM'


class XNamlahQrBatch(models.Model):
    _name = 'x_namlah.qr.batch'
    _description = 'Namlah QR Trace — Batch Produksi'
    _order = 'x_production_date desc, id desc'
    _rec_name = 'x_code'

    _code_unique = models.Constraint('unique(x_code)', 'Kode batch harus unik.')

    x_code = fields.Char(string='Kode Batch', required=True, index=True)
    x_factory_partner_id = fields.Many2one('res.partner', string='Pabrik/Manufaktur',
                                           ondelete='set null', index=True)
    x_factory_code = fields.Char(string='Kode Pabrik (utk serial)',
                                 help='Maks 6 karakter A-Z/0-9; dipakai di serial NAM-<KODE>-<YYMM>-<seq>.')
    x_product_id = fields.Many2one('product.template', string='Produk',
                                   ondelete='set null', index=True)
    x_production_date = fields.Date(string='Tanggal Produksi')
    x_expiry_date = fields.Date(string='Tanggal Kadaluarsa')
    x_qty_planned = fields.Integer(string='Qty Rencana', default=100)
    x_first_owner_kind = fields.Selection(
        [('factory', 'Pabrik (pembuat)'), ('buyer', 'Pembeli langsung')],
        string='Owner Awal', default='factory', required=True)
    x_first_owner_partner_id = fields.Many2one('res.partner', string='Owner Awal (Mitra/PT)',
                                               ondelete='set null')
    # ADR-002 §11.1: owner koloni kanonik = hr.department + kode koloni.
    x_first_owner_department_id = fields.Many2one(
        'hr.department', string='Owner Awal (Koloni/Department)',
        ondelete='set null', index=True)
    x_first_owner_koloni_code = fields.Char(
        string='Owner Awal — Kode Koloni', index=True,
        help='Kode koloni kanonik dari hr.department.x_namlah_koloni_code.')
    # ADR-002 §7.5 transitional: mirror satu ledger Yayasan, BUKAN koloni.
    # Dipakai hanya sebagai sumber backfill data lama; sunset 2026-12-31.
    x_first_owner_company_id = fields.Many2one(
        'res.company', string='Owner Awal (Company, legacy mirror)',
        ondelete='set null', index=True,
        help='ADR-002 §7.5 transitional: mirror pembukuan satu company. '
             'Scope koloni memakai department/kode koloni di atas.')
    x_status = fields.Selection(
        [('draft', 'Draft'), ('printing', 'Mencetak'), ('active', 'Aktif'), ('closed', 'Selesai')],
        string='Status Batch', default='draft', required=True, index=True)
    x_notes = fields.Text(string='Catatan')
    unit_ids = fields.One2many('x_namlah.qr.unit', 'batch_id', string='Unit Serial')

    @api.constrains('x_expiry_date', 'x_production_date')
    def _check_dates(self):
        for rec in self:
            if rec.x_expiry_date and rec.x_production_date and rec.x_expiry_date < rec.x_production_date:
                raise ValidationError(_('Tanggal kadaluarsa tidak boleh sebelum tanggal produksi.'))

    def factory_code(self):
        self.ensure_one()
        explicit = sanitize_factory_code(self.x_factory_code)
        if explicit != 'NAM':
            return explicit
        partner = self.x_factory_partner_id
        if partner:
            raw = (partner.ref or partner.x_namlah_koloni_code or partner.name or '').strip()
            alnum = ''.join(c for c in raw.upper() if c.isalnum())[:6]
            if alnum:
                return alnum
        return 'NAM'

    def serial_month(self):
        self.ensure_one()
        ref = self.x_production_date or fields.Date.today()
        return ref.strftime('%y%m')

    def next_serial_seq(self):
        """Nomor urut berikutnya untuk batch ini (abaikan yang sudah dipakai)."""
        self.ensure_one()
        last = self.env['x_namlah.qr.unit'].search(
            [('batch_id', '=', self.id)], order='x_seq desc', limit=1)
        return (last.x_seq or 0) + 1

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not (vals.get('x_code') or '').strip():
                vals['x_code'] = self._auto_code(vals)
            else:
                vals['x_code'] = vals['x_code'].strip().upper()
        return super().create(vals_list)

    def _auto_code(self, vals):
        explicit = (vals.get('x_factory_code') or '').strip()
        factory = sanitize_factory_code(explicit) if explicit else self._factory_code_from_partner(
            vals.get('x_factory_partner_id'))
        month = (fields.Date.today()).strftime('%y%m')
        prefix = f'{factory}-{month}'
        count = self.search_count([('x_code', '=like', f'{prefix}-%')]) + 1
        return f'{prefix}-{count:03d}'

    @api.model
    def _factory_code_from_partner(self, partner_id):
        if not partner_id:
            return 'NAM'
        partner = self.env['res.partner'].browse(partner_id).exists()
        if not partner:
            return 'NAM'
        raw = (partner.ref or partner.x_namlah_koloni_code or partner.name or '').strip()
        alnum = ''.join(c for c in raw.upper() if c.isalnum())[:6]
        return alnum or 'NAM'
