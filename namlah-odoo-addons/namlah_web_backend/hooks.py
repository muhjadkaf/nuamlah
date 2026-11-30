"""post_init ADR-002 §11.1 — satu ledger, ACL berbasis department/kode koloni.

Sebelum ADR-002, hook ini memetakan kode koloni -> `res.company`, menulis
`company_id` per koloni, dan menambah/mencabut `company_ids` user. Itu sudah
tidak berlaku: `res.company` hanya satu (Yayasan) untuk pembukuan dan ACL umum.

`company_id` pada tabel di bawah kini HANYA mirror pembukuan tunggal:
ADR-002 §7.5 transitional — company dipakai untuk kompatibilitas skema lama,
BUKAN pembeda koloni dan BUKAN discriminator ACL. Sunset: setelah migrasi live
menghapus record rule company-based lama dan semua caller memakai
`allowed_koloni_codes()` / `x_namlah_koloni_code` / `hr.department`.

Hook ini idempoten dan additive: tidak menghapus data, tidak membuat company
baru, tidak menyentuh `company_ids` user.
"""
import logging

from .models.koloni_scope import institute_company_id

_logger = logging.getLogger(__name__)

# Tabel dengan `company_id` lama. Daftar ini dipakai HANYA untuk menormalkan
# mirror pembukuan ke satu company (ADR-002 §7.5 transitional), bukan mapping
# koloni -> company.
_TABLES_WITH_LEDGER_MIRROR = (
    'project_project',
    'project_task',
    'x_namlah_membership',
    'x_namlah_product_submission',
    'x_namlah_product_image',
    'x_namlah_product_review',
    'x_namlah_product_review_image',
    'x_namlah_chat_message',
    'x_namlah_article_comment',
    'x_namlah_koloni_link',
    'x_namlah_mega_catalog_pick',
    'x_namlah_event',
)


def _ledger_company_id(env):
    """Satu company pembukuan (Yayasan), bukan company per koloni."""
    company_id = institute_company_id(env)
    if company_id:
        return company_id
    main = env.ref('base.main_company', raise_if_not_found=False)
    return main.id if main else False


def _normalize_ledger_mirror(env, table, ledger_id):
    """Tulis company_id = company pembukuan tunggal (ADR-002 §7.5 transitional)."""
    if not ledger_id:
        return 0
    env.cr.execute(
        f'UPDATE "{table}" SET company_id = %s WHERE company_id IS DISTINCT FROM %s',
        (ledger_id, ledger_id),
    )
    return env.cr.rowcount


def post_init(env):
    ledger_id = _ledger_company_id(env)
    _logger.warning(
        'namlah_web_backend post_init (ADR-002 §11.1): ledger company=%s; '
        'company_ids user tidak diubah; company_id dinormalkan sebagai mirror §7.5',
        ledger_id,
    )
    for table in _TABLES_WITH_LEDGER_MIRROR:
        changed = _normalize_ledger_mirror(env, table, ledger_id)
        if changed:
            _logger.warning('namlah_web_backend: %s -> ledger company: %s baris', table, changed)

    # Anggota grup Namlah Role Ratu / Admin -> internal (hapus 'Role / Portal' yang disjoint).
    # Tidak ada lagi logika company_ids = koloni.
    ratu_group = env.ref('namlah_security.group_namlah_ratu', raise_if_not_found=False)
    admin_group = env.ref('namlah_security.group_namlah_admin', raise_if_not_found=False)
    group_user = env.ref('base.group_user', raise_if_not_found=False)
    group_portal = env.ref('base.group_portal', raise_if_not_found=False)
    promoted = 0
    if ratu_group and group_user and group_portal:
        for group in (g for g in (ratu_group, admin_group) if g):
            for user in group.user_ids:
                if not user.active:
                    continue
                cmd = []
                if group_portal in user.all_group_ids:
                    cmd.append((3, group_portal.id))
                if group_user not in user.all_group_ids:
                    cmd.append((4, group_user.id))
                if cmd:
                    user.write({'group_ids': cmd})
                    promoted += 1
                    _logger.warning(
                        'namlah_web_backend: anggota %s user id=%s login=%s -> internal',
                        group.name, user.id, user.login,
                    )
    _logger.warning('namlah_web_backend post_init: dipromosikan internal %s user.', promoted)

    try:
        env.invalidate_all()
    except Exception:  # noqa: BLE001 — API berbeda antar versi; SQL sudah langsung
        _logger.warning('namlah_web_backend: env.invalidate_all() tidak tersedia; restart instance dianjurkan')
