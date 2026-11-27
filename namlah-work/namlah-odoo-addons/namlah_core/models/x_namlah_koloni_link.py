from odoo import fields, models


class XNamlahKoloniLink(models.Model):
    _name = 'x_namlah.koloni.link'
    _description = 'Namlah Koloni Link — keterkaitan/approval antar koloni'
    _order = 'id desc'
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Nama', default='Koloni Link')
    x_from_koloni_code = fields.Char(string='Dari Koloni Code', index=True)
    x_from_koloni_partner_id = fields.Many2one('res.partner', string='Dari Koloni (Partner)', ondelete='set null')
    x_from_partner_id = fields.Many2one('res.partner', string='Pengusul (Partner)', ondelete='set null')
    x_from_semut_id = fields.Char(string='Semut-ID Pengusul')
    x_to_koloni_code = fields.Char(string='Ke Koloni Code', index=True)
    x_to_koloni_partner_id = fields.Many2one('res.partner', string='Ke Koloni (Partner)', ondelete='set null')
    x_to_partner_id = fields.Many2one('res.partner', string='Lawan (Partner)', ondelete='set null')
    x_to_semut_id = fields.Char(string='Semut-ID Lawan')
    x_message = fields.Text(string='Pesan')
    x_status = fields.Selection(
        [('proposed', 'Proposed'), ('approved', 'Approved'), ('rejected', 'Rejected')],
        string='Status',
        default='proposed',
        required=True,
        index=True,
    )
    x_rejection_reason = fields.Char(string='Alasan Ditolak')
    x_reviewed_by_partner_id = fields.Many2one('res.partner', string='Ditinjau oleh (Ratu)', ondelete='set null')
