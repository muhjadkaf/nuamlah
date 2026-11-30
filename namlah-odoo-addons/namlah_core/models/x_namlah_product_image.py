from odoo import fields, models


class XNamlahProductImage(models.Model):
    _name = 'x_namlah.product.image'
    _description = 'Namlah Product Image — galeri foto produk per koloni'
    _order = 'x_sequence, id'
    # ADR-002 §7.5 transitional: mirror satu company pembukuan, BUKAN pembeda
    # koloni (koloni = hr.department + x_namlah_koloni_code + membership aktif).
    # Sunset: 2026-12-31.
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Judul', default='Foto Produk')
    x_product_id = fields.Many2one('product.product', string='Product', index=True, ondelete='cascade')
    x_submission_id = fields.Many2one('x_namlah.product.submission', string='Submission', index=True, ondelete='cascade')
    x_task_id = fields.Many2one('project.task', string='Task (Survey)', index=True, ondelete='set null')
    x_image_1920 = fields.Binary(string='Gambar', attachment=True)
    x_koloni_code = fields.Char(string='Koloni Code', index=True)
    x_source = fields.Selection(
        [
            ('survey_task', 'Survey Task'),
            ('submission', 'Submission'),
            ('manual', 'Manual'),
            ('review', 'Review'),
        ],
        string='Source',
        default='manual',
        required=True,
    )
    x_uploaded_by_partner_id = fields.Many2one('res.partner', string='Diunggah oleh', ondelete='set null')
    x_status = fields.Selection(
        [('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected')],
        string='Status',
        default='pending',
        required=True,
        index=True,
    )
    x_rejection_reason = fields.Char(string='Alasan Ditolak')
    x_approved_by_partner_id = fields.Many2one('res.partner', string='Disetujui oleh (Ratu)', ondelete='set null')
    x_sequence = fields.Integer(string='Sequence', default=10)
    x_is_main = fields.Boolean(string='Foto Utama', default=False)
