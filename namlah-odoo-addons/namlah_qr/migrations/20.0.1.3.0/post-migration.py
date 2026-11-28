"""Backfill registry identitas QR Namlah (20.0.1.3.0).

QR lama tidak punya `x_identity_type` / `x_identity_key` / owner. Migration ini
mengisi dari field lama lewat `_sync_identity_ref()` dan melewati kunci yang
duplikat (constraint unik tetap berlaku, tidak ada auto-merge). Idempoten:
dijalankan lagi tidak mengubah kunci yang sudah terisi.
"""
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        # Instalasi baru: tidak ada data lama.
        return

    from odoo import SUPERUSER_ID, api

    env = api.Environment(cr, SUPERUSER_ID, {})
    Model = env['x_namlah.qr'].sudo()
    if 'x_identity_key' not in Model._fields:
        return

    filled_keys = 0
    filled_owners = 0
    skipped_duplicates = 0

    for rec in Model.search([]):
        try:
            vals = rec._sync_identity_ref() or {}
        except Exception:
            _logger.warning('QR %s: gagal menghitung backfill identitas', rec.id, exc_info=True)
            continue

        # Jangan menimpa kunci/jenis yang sudah diisi (idempoten).
        if rec.x_identity_type:
            vals.pop('x_identity_type', None)
        if rec.x_identity_key:
            vals.pop('x_identity_key', None)
        if rec.x_ref:
            vals.pop('x_ref', None)

        key = vals.get('x_identity_key')
        if key:
            identity_type = vals.get('x_identity_type') or rec.x_identity_type
            duplicate = Model.search([
                ('x_identity_type', '=', identity_type),
                ('x_identity_key', '=', key),
                ('id', '!=', rec.id),
            ], limit=1)
            if duplicate:
                _logger.warning(
                    'QR %s: kunci %s/%s sudah dipakai QR %s; kunci dibiarkan kosong',
                    rec.id, identity_type, key, duplicate.id)
                vals.pop('x_identity_key', None)
                skipped_duplicates += 1
            else:
                filled_keys += 1

        if 'x_identity_key' in vals:
            filled_owners += 1
        if not vals:
            continue
        try:
            rec.write(vals)
        except Exception:
            _logger.warning('QR %s: gagal menulis backfill %s', rec.id, vals, exc_info=True)

    _logger.info(
        'Backfill registry QR selesai: %s kunci, %s owner, %s duplikat dilewati',
        filled_keys, filled_owners, skipped_duplicates)
