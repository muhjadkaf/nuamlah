"""Kardus QR Trace — ADR-002 §11.1.

Pemilik koloni kanonik = `hr.department` + `x_namlah_koloni_code`.
`x_owner_company_id` hanya ADR-002 §7.5 transitional mirror (satu ledger),
bukan discriminator koloni; sunset 2026-12-31.
"""
from odoo import api, fields, models

from .x_namlah_qr_batch import sanitize_factory_code


class XNamlahQrCarton(models.Model):
    _name = 'x_namlah.qr.carton'
    _description = 'Namlah QR Trace — Kardus/Koli (manifest unit serial)'
    _order = 'id desc'
    _rec_name = 'x_code'

    _code_unique = models.Constraint('unique(x_code)', 'Kode kardus harus unik.')

    x_code = fields.Char(string='Kode Kardus', required=True, index=True)
    x_factory_partner_id = fields.Many2one('res.partner', string='Pabrik/Manufaktur',
                                           ondelete='set null', index=True)
    x_product_id = fields.Many2one('product.template', string='Produk', ondelete='set null')
    x_status = fields.Selection(
        [('open', 'Terbuka'), ('sealed', 'Tersegel'), ('dispatched', 'Dikirim'),
         ('delivered', 'Diterima')],
        string='Status Kardus', default='sealed', required=True, index=True)
    x_owner_kind = fields.Selection(
        [('partner', 'Mitra/PT'), ('koloni', 'Koloni/Namlah'), ('konsumen', 'Konsumen')],
        string='Jenis Pemilik', default='partner', required=True)
    x_owner_partner_id = fields.Many2one('res.partner', string='Pemilik (Mitra/PT)',
                                         ondelete='set null')
    # ADR-002 §11.1: koloni = hr.department + kode, bukan res.company.
    x_owner_department_id = fields.Many2one(
        'hr.department', string='Pemilik (Koloni/Department)',
        ondelete='set null', index=True)
    x_owner_koloni_code = fields.Char(
        string='Kode Koloni Pemilik', index=True,
        help='Kode koloni kanonik dari hr.department.x_namlah_koloni_code.')
    # ADR-002 §7.5 transitional: mirror satu ledger, sumber backfill data lama.
    x_owner_company_id = fields.Many2one(
        'res.company', string='Pemilik (Company, legacy mirror)',
        ondelete='set null', index=True,
        help='ADR-002 §7.5 transitional: mirror pembukuan satu company; '
             'bukan scope koloni. Sunset 2026-12-31.')
    x_owner_name = fields.Char(string='Pemilik (ringkas)', compute='_compute_owner_name',
                               store=True)
    x_location_name = fields.Char(string='Lokasi Terakhir')
    x_unit_ids = fields.One2many('x_namlah.qr.unit', 'x_carton_id', string='Unit di Dalam')
    x_unit_count = fields.Integer(string='Jumlah Unit', compute='_compute_unit_count',
                                  store=True)

    @api.depends('x_unit_ids')
    def _compute_unit_count(self):
        for rec in self:
            rec.x_unit_count = len(rec.x_unit_ids)

    @api.depends('x_owner_kind', 'x_owner_partner_id',
                 'x_owner_department_id', 'x_owner_koloni_code',
                 'x_owner_company_id')
    def _compute_owner_name(self):
        for rec in self:
            if rec.x_owner_kind == 'partner':
                rec.x_owner_name = rec.x_owner_partner_id.name or 'Mitra ?'
            elif rec.x_owner_kind == 'koloni':
                # ADR-002 §11.1: department/kode koloni lebih dulu; company
                # hanya fallback legacy ADR-002 §7.5 transitional.
                rec.x_owner_name = (
                    rec.x_owner_department_id.name
                    or rec.x_owner_koloni_code
                    or rec.x_owner_company_id.name
                    or 'Koloni ?')
            else:
                rec.x_owner_name = 'Konsumen'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not (vals.get('x_code') or '').strip():
                vals['x_code'] = self._auto_code(vals)
            else:
                vals['x_code'] = vals['x_code'].strip().upper()
        return super().create(vals_list)

    def _auto_code(self, vals):
        month = fields.Date.today().strftime('%y%m')
        prefix = f'NAM-CTN-{month}'
        count = self.search_count([('x_code', '=like', f'{prefix}-%')]) + 1
        return f'{prefix}-{count:04d}'
