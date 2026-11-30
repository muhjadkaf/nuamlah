"""Fase 4 ADR-001: hapus record rule Project lama milik `namlah_web_backend`.

Rule multi-company `project.*` sudah dipindah ke
`namlah_project/security/project_rules.xml`. Odoo TIDAK menghapus record yang
dihilangkan dari manifest, jadi tanpa migrasi ini akan ada dua rule identik:
`namlah_web_backend.restrict_project_*` (lama) dan
`namlah_project.restrict_project_*` (baru).

Migrasi ini idempoten: `env.ref(..., raise_if_not_found=False)` mengembalikan
kosong bila record sudah tidak ada (mis. DB baru yang langsung memakai versi
20.0.4.0.0).
"""
import logging

_logger = logging.getLogger(__name__)

_OLD_XMLIDS = (
    'namlah_web_backend.restrict_project_project',
    'namlah_web_backend.restrict_project_task',
    'namlah_web_backend.restrict_project_milestone',
)


def migrate(cr, version):
    if not version:
        # Instalasi baru: tidak ada rule lama yang perlu dibersihkan.
        return

    from odoo import SUPERUSER_ID, api

    env = api.Environment(cr, SUPERUSER_ID, {})
    # Hapus record lewat ORM agar cache/registry tetap konsisten.
    for xmlid in _OLD_XMLIDS:
        record = env.ref(xmlid, raise_if_not_found=False)
        if not record:
            continue
        _logger.info('Fase 4: hapus rule lama %s (id=%s)', xmlid, record.id)
        record.unlink()

    # Bersihkan sisa ir.model.data bila unlink tidak menghapusnya.
    names = [xmlid.split('.', 1)[1] for xmlid in _OLD_XMLIDS]
    leftovers = env['ir.model.data'].sudo().search([
        ('module', '=', 'namlah_web_backend'),
        ('name', 'in', names),
    ])
    if leftovers:
        _logger.info('Fase 4: hapus %s ir.model.data yatim', len(leftovers))
        leftovers.unlink()
