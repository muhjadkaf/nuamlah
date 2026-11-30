from odoo import fields, models

PORTAL_SYNTHETIC_DOMAIN = '@portal.namlah.local'


class ResUsers(models.Model):
    _inherit = 'res.users'

    x_namlah_email_verified = fields.Boolean(
        string='Namlah Email Terverifikasi', default=False,
    )
    x_namlah_email_verified_at = fields.Datetime(
        string='Namlah Email Diverifikasi Pada',
    )

    def _namlah_email_address(self):
        """Email efektif untuk user (1 record). '' bila belum punya email."""
        self.ensure_one()
        partner_email = (self.partner_id.email or '').strip()
        if '@' in partner_email:
            return partner_email
        login = (self.login or '').strip()
        if '@' in login and not login.lower().endswith(PORTAL_SYNTHETIC_DOMAIN):
            return login
        return ''

    def _namlah_mark_email_verified(self):
        self.write({
            'x_namlah_email_verified': True,
            'x_namlah_email_verified_at': fields.Datetime.now(),
        })
