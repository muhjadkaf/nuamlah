from odoo import fields, models


class XNamlahKoloniLink(models.Model):
    _inherit = 'x_namlah.koloni.link'

    x_status = fields.Selection(
        selection_add=[('revoked', 'Revoked')],
        ondelete={'revoked': 'set default'},
    )

    def action_revoke_link(self):
        """Cabut aliansi kedua arah sekaligus (A→B dan B→A)."""
        for link in self:
            link.write({'x_status': 'revoked'})
            reverse = self.search([
                ('x_from_koloni_code', '=', link.x_to_koloni_code),
                ('x_to_koloni_code', '=', link.x_from_koloni_code),
                ('x_status', '!=', 'revoked'),
            ])
            for rev in reverse:
                rev.write({'x_status': 'revoked'})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Aliansi',
                'message': 'Aliansi (kedua arah) telah dicabut.',
                'type': 'warning',
                'sticky': False,
            },
        }
