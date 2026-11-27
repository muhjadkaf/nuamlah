"""Ekstensi `loyalty.program` - helper kartu eWallet per partner."""
from odoo import api, models


class LoyaltyProgramWallet(models.Model):
    _inherit = 'loyalty.program'

    @api.model
    def _namlah_ensure_ewallet_card(self, partner):
        """Kembalikan kartu eWallet milik partner (buat bila belum ada).

        Idempotent: satu kartu per partner per program (dicek di kode, bukan
        constraint - constraint single-card hanya untuk program_type=loyalty).
        """
        program = self.env.ref('namlah_wallet.ewallet_program')
        partner = partner.sudo()
        card = self.env['loyalty.card'].sudo().search([
            ('program_id', '=', program.id),
            ('partner_id', '=', partner.id),
        ], limit=1)
        if not card:
            card = self.env['loyalty.card'].sudo().with_context(loyalty_no_mail=True).create({
                'program_id': program.id,
                'partner_id': partner.id,
            })
        return card
