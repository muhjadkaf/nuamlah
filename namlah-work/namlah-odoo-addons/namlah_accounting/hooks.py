"""Post-init hook untuk mengisi analytic account koloni yang sudah ada.

Odoo 20 memanggil hook dengan signature ``hook(env)``.
"""


def post_init_hook(env):
    env['res.partner'].sudo()._namlah_backfill_analytic_accounts()
