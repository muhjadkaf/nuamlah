"""ADR-002 §7.4 — backfill otomatis kode koloni/department di stock.*.

Dijalankan saat modul di-upgrade ke 20.0.5.0.0. Helper pada model bersifat
idempoten: hanya field yang masih kosong yang diisi, sehingga aman diulang.
Jangan jalankan pada DB produksi tanpa backup (lihat DEPLOY-LINUX-SELFHOST.md).
"""

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        # Instalasi baru: create() sudah mengisi field dari lokasi induk.
        return

    from odoo import SUPERUSER_ID, api

    env = api.Environment(cr, SUPERUSER_ID, {})
    result = env['stock.location'].sudo()._namlah_backfill_stock_koloni()
    _logger.info('ADR-002 backfill stock koloni selesai: %s', result)
