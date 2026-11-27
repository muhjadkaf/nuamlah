from odoo import fields, models


class XNamlahProductReviewImage(models.Model):
    _name = 'x_namlah.product.review.image'
    _description = 'Namlah Product Review Image — foto pembeli dalam ulasan'
    _order = 'id asc'
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Judul', default='Foto Ulasan')
    x_review_id = fields.Many2one('x_namlah.product.review', string='Review', required=True, index=True, ondelete='cascade')
    x_image_1920 = fields.Binary(string='Gambar', attachment=True)
    x_koloni_code = fields.Char(string='Koloni Code', index=True)
