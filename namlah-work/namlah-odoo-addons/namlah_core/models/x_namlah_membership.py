from odoo import _, api, fields, models


class XNamlahMembership(models.Model):
    _name = 'x_namlah.membership'
    _description = 'Namlah Membership — keanggotaan Semut-ID per koloni'
    _order = 'id desc'
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Membership', compute='_compute_x_name', store=True)
    x_partner_id = fields.Many2one('res.partner', string='Semut Partner', index=True, ondelete='set null')
    x_user_id = fields.Many2one('res.users', string='Portal User', index=True, ondelete='set null')
    x_koloni_partner_id = fields.Many2one('res.partner', string='Koloni Partner', index=True, ondelete='set null')
    x_koloni_code = fields.Char(string='Koloni Code', index=True)
    x_semut_id = fields.Char(string='Semut-ID', index=True)
    x_role_code = fields.Selection(
        [
            ('member', 'Member'),
            ('surveyor', 'Surveyor'),
            ('driver', 'Driver/Ojek Lokal'),
            ('kurir', 'Kurir'),
            ('kasir', 'Kasir'),
            ('agen', 'Agen'),
            ('umkm', 'UMKM'),
            ('koperasi', 'Koperasi'),
            ('admin', 'Admin'),
            ('ratu', 'Ratu Semut'),
            # --- Moda transportasi ---
            ('ojek', 'Ojek'),
            ('becak', 'Becak'),
            ('taxi', 'Taxi'),
            ('angkot', 'Angkot'),
            ('buskota', 'Bus Kota'),
            ('kereta', 'Kereta'),
            ('shuttle', 'Shuttle'),
            ('antarkota', 'Bus Antar Kota'),
        ],
        string='Role',
        default='member',
        required=True,
    )
    x_status = fields.Selection(
        [
            ('pending', 'Pending'),
            ('active', 'Active'),
            ('inactive', 'Inactive'),
            ('rejected', 'Rejected'),
            ('blocked', 'Blocked'),
        ],
        string='Status',
        default='pending',
        required=True,
        index=True,
    )
    x_joined_at = fields.Date(string='Joined At', default=fields.Date.today)
    x_left_at = fields.Date(string='Left At')
    x_active = fields.Boolean(string='Active', default=True)

    @api.depends('x_role_code', 'x_semut_id', 'x_koloni_code')
    def _compute_x_name(self):
        for rec in self:
            parts = [p for p in [rec.x_semut_id, rec.x_koloni_code, rec.x_role_code] if p]
            rec.x_name = ' · '.join(parts) or _('Membership #%s') % rec.id
