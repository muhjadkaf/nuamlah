from odoo import fields, models


class XNamlahChatMessage(models.Model):
    _name = 'x_namlah.chat.message'
    _description = 'Namlah Chat Message — DM antar anggota koloni'
    _order = 'id asc'
    # ADR-002 §7.5 transitional: mirror satu company pembukuan, BUKAN pembeda
    # koloni (koloni = hr.department + x_namlah_koloni_code + membership aktif).
    # Sunset: 2026-12-31.
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Judul', default='Pesan')
    x_from_partner_id = fields.Many2one('res.partner', string='Dari (Partner)', index=True, ondelete='set null')
    x_to_partner_id = fields.Many2one('res.partner', string='Kepada (Partner)', index=True, ondelete='set null')
    x_from_semut_id = fields.Char(string='Dari Semut-ID', index=True)
    x_to_semut_id = fields.Char(string='Kepada Semut-ID')
    x_body = fields.Text(string='Isi Pesan')
    x_koloni_code = fields.Char(string='Koloni Code', index=True)
