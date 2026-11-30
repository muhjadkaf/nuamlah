"""ADR-002 (20.0.5.0.0) — backfill konfigurasi membership `x_namlah.work.template`.

Template lama sudah memakai default (free/none/12 bulan/ratu), tetapi empat
kode alur keanggotaan perlu nilai eksplisit agar perilaku tidak bergantung pada
default ORM. Idempoten: nilai yang sama tidak ditulis ulang.
"""

import logging

_logger = logging.getLogger(__name__)

_REQUIRED_FIELDS = (
    'x_membership_required', 'x_membership_fee_mode', 'x_course_code',
    'x_approval_mode', 'x_membership_months', 'x_creates_department',
    'x_koloni_role_code',
)

# Sama dengan nilai di data/work_templates.xml (kode template tidak diubah).
_TEMPLATE_VALUES = {
    'AKT-SEMUT-BARU-01': {
        'x_membership_required': True,
        'x_membership_fee_mode': 'free',
        'x_course_code': False,
        'x_approval_mode': 'ratu_or_admin',
        'x_membership_months': 12,
        'x_creates_department': False,
        'x_koloni_role_code': 'ratu',
    },
    'MIS-SEMUT-BARU-01': {
        'x_membership_required': True,
        'x_membership_fee_mode': 'free',
        'x_course_code': False,
        'x_approval_mode': 'ratu_or_admin',
        'x_membership_months': 12,
        'x_creates_department': False,
        'x_koloni_role_code': 'ratu',
    },
    'MIS-KASIR-ID-01': {
        'x_membership_required': True,
        'x_membership_fee_mode': 'free',
        'x_course_code': 'Onboarding Wajib Kasir',
        'x_approval_mode': 'ratu_or_admin',
        'x_membership_months': 12,
        'x_creates_department': False,
        'x_koloni_role_code': 'ratu',
    },
    'MIS-AGEN-ID-01': {
        'x_membership_required': True,
        'x_membership_fee_mode': 'free',
        'x_course_code': False,
        'x_approval_mode': 'ratu_or_admin',
        'x_membership_months': 12,
        'x_creates_department': False,
        'x_koloni_role_code': 'ratu',
    },
}


def migrate(cr, version):
    if not version:
        # Instalasi baru: data XML sudah membawa nilai.
        return

    from odoo import SUPERUSER_ID, api

    env = api.Environment(cr, SUPERUSER_ID, {})
    Template = env['x_namlah.work.template'].sudo()
    if any(field not in Template._fields for field in _REQUIRED_FIELDS):
        _logger.warning('ADR-002: field template belum tersedia; backfill dilewati')
        return

    changed = 0
    for template in Template.search([]):
        vals = {}
        # Field umum: pastikan tidak ada yang kosong pada data lama.
        if not template.x_membership_fee_mode:
            vals['x_membership_fee_mode'] = 'free'
        if not template.x_approval_mode:
            vals['x_approval_mode'] = 'none'
        if not template.x_membership_months:
            vals['x_membership_months'] = 12
        if not template.x_koloni_role_code:
            vals['x_koloni_role_code'] = 'ratu'

        wanted = _TEMPLATE_VALUES.get(template.x_code)
        if wanted:
            for field, value in wanted.items():
                if template[field] != value:
                    vals[field] = value

        if not vals:
            continue
        template.write(vals)
        changed += 1

    _logger.info('ADR-002: backfill %s template membership diperbarui', changed)
