# -*- coding: utf-8 -*-

from odoo import api, fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    # Odoo 20 many2one divalidasi berdasarkan `_name` model. `action_namlah_dashboard`
    # adalah `ir.actions.client`, sedangkan field `res.users.action_id` bertipe
    # `ir.actions.actions` — jadi default berupa record memicu ValueError
    # "Wrong value for res.users.action_id" dan user baru tidak bisa dibuat sama sekali.
    # Kembalikan integer id (id tabel `ir_actions` sama untuk delegated actions).
    action_id = fields.Many2one(
        default=lambda self: self.env.ref(
            'namlah_theme.action_namlah_dashboard', raise_if_not_found=False,
        ).id or False,
    )

    @api.model
    def _namlah_set_default_home_action(self):
        """Jadikan Home View Namlah sebagai Home Action untuk user internal yang
        belum memilih home action atau yang memakai default (Apps)."""
        action = self.env.ref('namlah_theme.action_namlah_dashboard', raise_if_not_found=False)
        if not action:
            return
        default_apps = self.env.ref('base.open_module_tree', raise_if_not_found=False)
        users = self.sudo().search([('share', '=', False)])
        for user in users:
            is_default = (not user.action_id) or (default_apps and user.action_id.id == default_apps.id)
            if is_default:
                user.write({'action_id': action.id})
