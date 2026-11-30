"""Post-migration 20.0.18.0.0 — backfill koloni sale.order lama.

Contoh kasus: S00011 dibuat kasir tanpa actor koloni sehingga
``x_namlah_koloni_code`` kosong dan tidak lolos filter Beranda. Backfill
memakai partner → project/task → membership → namespace user → parameter
``namlah.default_koloni`` (default ``koloni_localpilot``).
"""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['sale.order'].with_context(namlah_skip_activity=True)._namlah_backfill_koloni_code()
