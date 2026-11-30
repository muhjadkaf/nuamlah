from odoo import fields, models


class XNamlahArticleComment(models.Model):
    _name = 'x_namlah.article.comment'
    _description = 'Namlah Article Comment — komentar SOP/blog per koloni'
    _order = 'id asc'
    # ADR-002 §7.5 transitional: mirror satu company pembukuan, BUKAN pembeda
    # koloni (koloni = hr.department + x_namlah_koloni_code + membership aktif).
    # Sunset: 2026-12-31.
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Judul', default='Komentar')
    x_post_id = fields.Many2one('blog.post', string='Blog Post', index=True, ondelete='cascade')
    x_from_partner_id = fields.Many2one('res.partner', string='Penulis (Partner)', index=True, ondelete='set null')
    x_from_semut_id = fields.Char(string='Semut-ID Penulis', index=True)
    x_body = fields.Text(string='Isi Komentar')
    x_koloni_code = fields.Char(string='Koloni Code', index=True)
