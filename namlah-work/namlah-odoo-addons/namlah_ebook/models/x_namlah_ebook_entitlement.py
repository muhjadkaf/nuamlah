from odoo import api, fields, models


class XNamlahEbookEntitlement(models.Model):
    _name = 'x_namlah.ebook.entitlement'
    _description = 'Namlah Pustaka — Entitlement/Struk'
    _order = 'x_granted_at desc, id desc'
    _rec_name = 'x_receipt_number'

    x_ebook_id = fields.Many2one(
        'x_namlah.ebook', string='Ebook', required=True, ondelete='cascade', index=True,
    )
    x_user_id = fields.Many2one(
        'res.users', string='User', required=True, ondelete='cascade', index=True,
    )
    x_partner_id = fields.Many2one(
        'res.partner', string='Partner', related='x_user_id.partner_id', store=True, readonly=True,
    )
    x_source = fields.Selection(
        [
            ('free_checkout', 'Checkout Gratis'),
            ('purchase', 'Pembelian'),
            ('manual', 'Manual'),
            ('admin', 'Admin'),
        ],
        string='Sumber', required=True, default='free_checkout', index=True,
    )
    x_state = fields.Selection(
        [('active', 'Aktif'), ('revoked', 'Dicabut')],
        string='Status', required=True, default='active', index=True,
    )
    x_granted_at = fields.Datetime(string='Diberikan Pada', default=fields.Datetime.now, required=True)
    x_amount = fields.Float(string='Nominal', digits='Product Price', default=0.0)
    x_currency_id = fields.Many2one(
        'res.currency', string='Mata Uang',
        default=lambda self: self.env.company.currency_id.id,
    )
    x_receipt_number = fields.Char(string='Nomor Struk', index=True, copy=False)
    x_invoice_name = fields.Char(string='Nomor Invoice/Struk Odoo', copy=False)
    x_invoice_id_int = fields.Integer(string='Invoice ID', copy=False)
    x_note = fields.Text(string='Catatan')
    active = fields.Boolean(string='Aktif (Arsip)', default=True)

    _sql_constraints = [
        (
            'ebook_user_unique',
            'unique(x_ebook_id, x_user_id)',
            'Entitlement ebook per user harus unik. Gunakan status Dicabut/Aktif.',
        ),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('x_receipt_number'):
                vals['x_receipt_number'] = self._generate_receipt_number()
            if not vals.get('x_granted_at'):
                vals['x_granted_at'] = fields.Datetime.now()
        return super().create(vals_list)

    @api.model
    def _generate_receipt_number(self):
        seq = self.env['ir.sequence'].sudo().next_by_code('x_namlah.ebook.entitlement')
        if seq:
            return seq
        # Fallback if sequence not installed/upgraded yet.
        now = fields.Datetime.now()
        stamp = now.strftime('%Y%m%d%H%M%S') if now else '00000000000000'
        return f'PUSTAKA/{stamp}/{self.env.uid}'
