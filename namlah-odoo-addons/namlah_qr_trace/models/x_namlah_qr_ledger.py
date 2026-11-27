from odoo import fields, models
from odoo.exceptions import ValidationError


class XNamlahQrLedger(models.Model):
    _name = 'x_namlah.qr.ledger'
    _description = 'Namlah QR Trace — Riwayat Perpindahan (append-only)'
    _order = 'id desc'
    _rec_name = 'id'

    unit_id = fields.Many2one('x_namlah.qr.unit', string='Unit Serial',
                              ondelete='cascade', required=True, index=True)
    x_at = fields.Datetime(string='Waktu', default=fields.Datetime.now, required=True, index=True)
    x_method = fields.Selection(
        [('print', 'Cetak serial'), ('manual', 'Input manual'),
         ('scan_unit', 'Scan unit'), ('scan_carton', 'Scan kardus'),
         ('document', 'Dari dokumen')],
        string='Metode', required=True, default='manual')
    x_from_kind = fields.Char(string='Dari (jenis)')
    x_from_name = fields.Char(string='Dari (nama)')
    x_to_kind = fields.Char(string='Ke (jenis)')
    x_to_name = fields.Char(string='Ke (nama)')
    x_actor_partner_id = fields.Many2one('res.partner', string='Aktor', ondelete='set null')
    x_location_name = fields.Char(string='Lokasi')
    x_note = fields.Text(string='Catatan')
    x_document_ref = fields.Char(string='Referensi Dokumen')

    def write(self, vals):
        raise ValidationError('Ledger bersifat append-only; tidak bisa diubah.')

    def unlink(self):
        raise ValidationError('Ledger bersifat append-only; tidak bisa dihapus.')
