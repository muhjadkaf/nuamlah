from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class XNamlahProductReview(models.Model):
    _name = 'x_namlah.product.review'
    _description = 'Namlah Product Review — ulasan produk (bintang + komentar, moderasi Ratu)'
    _order = 'id desc'
    # ADR-002 §7.5 transitional: mirror satu company pembukuan, BUKAN pembeda
    # koloni (koloni = hr.department + x_namlah_koloni_code + membership aktif).
    # Sunset: 2026-12-31.
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Judul', compute='_compute_x_name', store=True)
    x_product_id = fields.Many2one('product.product', string='Product', index=True, ondelete='cascade')
    x_submission_id = fields.Many2one('x_namlah.product.submission', string='Submission', index=True, ondelete='set null')
    x_order_id = fields.Many2one('sale.order', string='Order', ondelete='set null')
    x_partner_id = fields.Many2one('res.partner', string='Pembeli (Partner)', index=True, ondelete='set null')
    x_semut_id = fields.Char(string='Semut-ID Pembeli', index=True)
    x_koloni_code = fields.Char(string='Koloni Code', index=True)
    x_rating = fields.Integer(string='Rating (1–5)', default=5, required=True)
    x_comment = fields.Text(string='Komentar')
    x_status = fields.Selection(
        [('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected')],
        string='Status',
        default='pending',
        required=True,
        index=True,
    )
    x_rejection_reason = fields.Char(string='Alasan Ditolak')
    x_reviewed_by_partner_id = fields.Many2one('res.partner', string='Dimoderasi oleh (Ratu)', ondelete='set null')

    @api.constrains('x_rating')
    def _check_x_rating(self):
        for rec in self:
            if rec.x_rating < 1 or rec.x_rating > 5:
                raise ValidationError(_('Rating harus antara 1 sampai 5.'))

    @api.depends('x_rating', 'x_semut_id', 'x_koloni_code')
    def _compute_x_name(self):
        for rec in self:
            rec.x_name = _('Rating %(rating)s — %(by)s', rating=rec.x_rating, by=rec.x_semut_id or _('Anonim'))
