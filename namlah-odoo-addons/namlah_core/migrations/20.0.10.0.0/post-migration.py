"""ADR-002 (20.0.10.0.0) — backfill field activation gate x_namlah.membership.

Record lama dianggap pendaftaran `semut`, gratis, tanpa approval. Masa berlaku
diambil dari `x_joined_at + 12 bulan` (ADR-002 §7), lalu `x_renewal_state`
dihitung ulang dari tanggal tersebut. Idempoten: field yang sudah terisi tidak
ditimpa, state hanya ditulis bila berubah; dijalankan ulang hasilnya sama.
"""

import logging

from dateutil.relativedelta import relativedelta

_logger = logging.getLogger(__name__)

_REQUIRED_FIELDS = (
    'x_kind', 'x_fee_mode', 'x_approval_mode', 'x_valid_until',
    'x_renewal_state',
)


def migrate(cr, version):
    if not version:
        # Instalasi baru: tidak ada data lama yang perlu di-backfill.
        return

    from odoo import SUPERUSER_ID, api
    from odoo.addons.namlah_core.models.x_namlah_membership import renewal_state_for

    env = api.Environment(cr, SUPERUSER_ID, {})
    Model = env['x_namlah.membership'].sudo()
    if any(field not in Model._fields for field in _REQUIRED_FIELDS):
        _logger.warning('ADR-002: field membership belum tersedia; backfill dilewati')
        return

    changed = 0
    for rec in Model.search([]):
        vals = {}
        if not rec.x_kind:
            vals['x_kind'] = 'semut'
        if not rec.x_fee_mode:
            vals['x_fee_mode'] = 'free'
        if not rec.x_approval_mode:
            vals['x_approval_mode'] = 'none'
        # ADR-002 D3: flag aktif mengikuti status. Record lama sering punya
        # x_active=True bawaan walaupun statusnya pending/rejected/blocked;
        # ACL/QR memakai flag ini sebagai gate kedua, jadi normalisasi di sini.
        if rec.x_status in ('pending', 'rejected', 'blocked') and rec.x_active is not False:
            vals['x_active'] = False
        if not rec.x_valid_until and rec.x_joined_at:
            vals['x_valid_until'] = rec.x_joined_at + relativedelta(months=12)

        valid_until = vals.get('x_valid_until') or rec.x_valid_until
        state = renewal_state_for(valid_until)
        if state != rec.x_renewal_state:
            vals['x_renewal_state'] = state

        if not vals:
            continue
        rec.write(vals)
        changed += 1

    _logger.info('ADR-002: backfill %s membership diperbarui', changed)
