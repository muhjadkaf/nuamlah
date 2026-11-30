"""Bootstrap bersih — satu company pembukuan (ADR-002 §11.1).

Versi 20.0.1.1.0: tidak lagi membuat pilot/branch demo (Local Pilot, Kaliwates,
PIC demo users, pricelist). Koloni bukan `res.company`: struktur koloni ada di
`hr.department`, ACL memakai `x_namlah_koloni_code` + membership aktif.

`company_ids` / `company_id` di hook ini hanya mirror satu ledger Yayasan —
ADR-002 §7.5 transitional (bukan discriminator koloni). Sunset: setelah migrasi
live menghapus record rule company-based lama.
"""
import logging
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError

_logger = logging.getLogger(__name__)

_BOOTSTRAP_SEMUT_ID = 'SMT-NAMLAH-INSTITUTE'
_BOOTSTRAP_KOLONI_CODE = 'namlah_institute'
_BOOTSTRAP_NOTE = (
    'ADR-002 §7.5 transitional: bootstrap/admin seed satu kali saat install, '
    'BUKAN pendaftaran publik. Arah migrasi: bila namlah_membership terpasang, '
    'membership dibuat via request_semut + action_approve (D3).'
)
# Label eksplisit untuk bypass bootstrap; JANGAN dipakai jalur pendaftaran lain.
_BYPASS_NOTE = (
    'ADR-002 D3 BYPASS: seed bootstrap/root admin sekali saat install tanpa '
    'namlah_membership — BUKAN pendaftaran publik dan tidak dipakai jalur lain. '
    'Bila modul terpasang, membership wajib lewat request_semut + action_approve.'
)


def _bootstrap_membership(env, admin, root_partner):
    """Bootstrap/root admin SAHAJA — ADR-002 D3 BYPASS, sekali pakai.

    Bila `namlah_membership` terpasang, satu-satunya jalur aktif adalah
    `request_semut()` → `action_approve()`; bypass TIDAK dipakai. Gate D3
    selalu membuat membership `pending` lalu menyetujuinya lewat aksi model.

    ADR-002 D3 BYPASS (fallback install tanpa modul): seed `x_status='active'` /
    `x_active=True` HANYA untuk `base.user_admin` + partner root Institute,
    satu kali, dengan anotasi di `x_decision_note` dan log warning. Ini BUKAN
    pendaftaran publik dan helper ini tidak boleh dipanggil dari jalur lain.
    """
    # ADR-002 D3 BYPASS — guard: tolak partner/user selain root admin.
    root_admin = env.ref('base.user_admin')
    if (admin.id != root_admin.id
            or admin.partner_id.id != root_admin.partner_id.id
            or not root_partner.x_namlah_is_koloni
            or root_partner.x_namlah_koloni_code != _BOOTSTRAP_KOLONI_CODE):
        raise AccessError(
            'ADR-002 D3 BYPASS ditolak: _bootstrap_membership hanya untuk '
            'base.user_admin/root Institute, bukan aktivasi partner lain.')

    # ADR-002 D3: bypass HANYA bila modul namlah_membership benar-benar tidak
    # terpasang. Cek status modul, bukan sekadar keberadaan method.
    Module = env['ir.module.module'].sudo()
    module_installed = bool(Module.search_count([
        ('name', '=', 'namlah_membership'), ('state', '=', 'installed'),
    ]))
    Membership = env['x_namlah.membership'].sudo()
    vals = {
        'x_partner_id': admin.partner_id.id,
        'x_user_id': admin.id,
        'x_koloni_partner_id': root_partner.id,
        'x_semut_id': _BOOTSTRAP_SEMUT_ID,
        'x_koloni_code': _BOOTSTRAP_KOLONI_CODE,
        'x_role_code': 'admin',
    }
    if module_installed:
        if not (hasattr(Membership, 'request_semut')
                and hasattr(Membership, 'action_approve')):
            raise AccessError(
                'ADR-002 D3: namlah_membership terpasang tetapi aksi '
                'request_semut/action_approve tidak tersedia; menolak seed aktif.')
        request_vals = dict(vals)
        # Template default free/tanpa course/tanpa approval untuk bootstrap
        # Institute; gate tetap dijalankan, bukan write status aktif langsung.
        request_vals.update({
            'x_fee_mode': 'free',
            'x_course_required': False,
            'x_approval_mode': 'none',
        })
        membership = Membership.request_semut(request_vals)
        membership.action_approve(note=_BOOTSTRAP_NOTE)
        _logger.warning(
            'lokalmart_company: bootstrap admin membership id=%s via '
            'request_semut + action_approve (ADR-002 D3).', membership.id)
        return membership

    # ADR-002 D3 BYPASS: modul namlah_membership tidak terpasang. Seed ini satu
    # kali untuk root admin; BUKAN pendaftaran publik dan tidak dipakai jalur
    # lain. Jejak audit ditulis di x_decision_note dan log warning di bawah.
    # Domain terikat ke root admin + Semut-ID bootstrap agar tidak ada seed
    # kedua untuk partner/user lain.
    existing = Membership.search([
        ('x_semut_id', '=', _BOOTSTRAP_SEMUT_ID),
        ('x_user_id', '=', admin.id),
        ('x_partner_id', '=', admin.partner_id.id),
    ], limit=1)
    if existing:
        return existing
    fallback = dict(vals)
    fallback.update({
        'x_kind': 'semut',
        'x_status': 'active',
        'x_active': True,
        'x_fee_mode': 'free',
        'x_approval_mode': 'none',
        'x_joined_at': fields.Date.today(),
        'x_valid_until': fields.Date.today() + timedelta(days=365),
        'x_decision_note': _BYPASS_NOTE,
    })
    if 'x_renewal_state' in Membership._fields:
        fallback['x_renewal_state'] = 'valid'
    membership = Membership.create(fallback)
    _logger.warning(
        'lokalmart_company: ADR-002 D3 BYPASS — seed membership id=%s tanpa '
        'namlah_membership; satu kali untuk base.user_admin/root Institute, '
        'BUKAN pendaftaran publik dan tidak dipakai jalur lain.',
        membership.id)
    return membership


def _backfill_pricelist_koloni_from_legacy_company(env):
    """Backfill sekali: company lama -> kode koloni (ADR-002 §7.5 transitional).

    Ini MIGRASI data lama, bukan pemakaian company sebagai discriminator saat
    runtime. Sunset: setelah backfill live selesai, hapus fungsi ini dan field
    mirror `x_lokalmart_company_id` bila tidak ada konsumer lagi.
    """
    env.cr.execute("""
        UPDATE product_pricelist p
           SET x_lokalmart_koloni_code = partner.x_namlah_koloni_code
          FROM res_partner partner
         WHERE p.x_lokalmart_company_id IS NOT NULL
           AND (p.x_lokalmart_koloni_code IS NULL OR p.x_lokalmart_koloni_code = '')
           AND partner.id = (
               SELECT c.partner_id FROM res_company c WHERE c.id = p.x_lokalmart_company_id
           )
           AND partner.x_namlah_koloni_code IS NOT NULL
           AND partner.x_namlah_koloni_code != ''
    """)
    count = env.cr.rowcount
    if count:
        _logger.warning(
            'lokalmart_company: backfill %s pricelist koloni dari company mirror '
            '(ADR-002 §7.5 transitional).', count)
    return count


def post_init(env):
    _backfill_pricelist_koloni_from_legacy_company(env)

    # 1) Root: repurpose main company sebagai 'Namlah Institute' — satu ledger.
    #    Tidak ada company baru per koloni (ADR-002 D1/§11.1).
    main = env['res.company'].browse(1)
    root_partner = env['res.partner'].create({
        'name': 'Namlah Institute',
        'is_company': True,
        'x_namlah_is_koloni': True,
        'x_namlah_koloni_code': _BOOTSTRAP_KOLONI_CODE,
        'x_namlah_partner_kind': 'institute',
    })
    main.write({'name': 'Namlah Institute', 'partner_id': root_partner.id,
                'x_lokalmart_kind': 'institute', 'x_lokalmart_level': 0})

    # 2) Link admin ke koloni Institute — Semut-ID/role ditulis ke partner mirror.
    admin = env.ref('base.user_admin')
    admin.partner_id.write({
        'x_namlah_koloni_code': _BOOTSTRAP_KOLONI_CODE,
        'x_namlah_semut_id': _BOOTSTRAP_SEMUT_ID,
        'x_namlah_role_code': 'admin',
    })
    _bootstrap_membership(env, admin, root_partner)

    # 3) Mirror satu ledger (ADR-002 §7.5 transitional, bukan ACL koloni).
    admin.write({'company_ids': [(6, 0, [main.id])], 'company_id': main.id})
    _logger.warning(
        'lokalmart_company post_init selesai: ledger company=%s admin=%s '
        '(koloni = hr.department, bukan company).', main.id, admin.id)
