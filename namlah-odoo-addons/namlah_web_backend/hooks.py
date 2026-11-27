"""post_init: backfill company_id + perbaiki company_ids user internal.

Idempotent & additive: tidak menghapus nilai apa pun. Policy 14 Nov 2026:
tidak ada company_id NULL di scope ini — record tanpa kode koloni adalah milik
root Namlah Institute (hanya admin Institute yang melihatnya).

Urutan: project_project -> task ikut project -> task kode -> project uncoded ->
custom x_namlah.* -> users.
"""
import logging

from .models.koloni_scope import koloni_company_map, institute_company_id

_logger = logging.getLogger(__name__)

# custom x_namlah.* — sama seperti compute (tanpa kode -> root Institute)
_CUSTOM_TABLES = [
    ('x_namlah_membership', 'x_koloni_code'),
    ('x_namlah_product_submission', 'x_koloni_code'),
    ('x_namlah_product_image', 'x_koloni_code'),
    ('x_namlah_product_review', 'x_koloni_code'),
    ('x_namlah_product_review_image', 'x_koloni_code'),
    ('x_namlah_chat_message', 'x_koloni_code'),
    ('x_namlah_article_comment', 'x_koloni_code'),
    ('x_namlah_koloni_link', 'x_from_koloni_code'),
    ('x_namlah_mega_catalog_pick', 'x_source_koloni_code'),
]


def _apply_mapping(env, table, col, cmap, root_id):
    env.cr.execute(f'UPDATE "{table}" SET company_id = %s WHERE "{col}" IS NULL OR "{col}" = \'\'', (root_id,))
    rooted = env.cr.rowcount
    matched = 0
    for code, cid in cmap.items():
        env.cr.execute(
            f'UPDATE "{table}" SET company_id = %s WHERE "{col}" = %s AND company_id IS DISTINCT FROM %s',
            (cid, code, cid),
        )
        matched += env.cr.rowcount
    _logger.warning('namlah_web_backend: %s: %s baris tanpa kode -> root; %s baris dimapping', table, rooted, matched)


def post_init(env):
    cmap = koloni_company_map(env)
    root_id = institute_company_id(env)
    _logger.warning('namlah_web_backend post_init: mapping koloni-code -> company: %s; root=%s', cmap, root_id)

    # 1) project_project: mapping kode -> company; sisanya root Institute
    _apply_mapping(env, 'project_project', 'x_namlah_koloni_code', cmap, root_id)
    # project_project tanpa company (account/partner tidak mengisi): jadi milik root
    env.cr.execute('UPDATE project_project SET company_id = %s WHERE company_id IS NULL', (root_id,))
    _logger.warning('namlah_web_backend: project_project tanpa company -> root: %s baris', env.cr.rowcount)

    # 2) project_task: ikut company project-nya
    env.cr.execute("""
        UPDATE project_task t
           SET company_id = p.company_id
          FROM project_project p
         WHERE t.project_id = p.id
           AND p.company_id IS NOT NULL
           AND (t.company_id IS DISTINCT FROM p.company_id)
    """)
    _logger.warning('namlah_web_backend: project_task disinkronkan dari project: %s baris', env.cr.rowcount)

    # 3) project_task: kode task sendiri menang atas warisan project; sisanya root
    _apply_mapping(env, 'project_task', 'x_namlah_koloni_code', cmap, root_id)

    # 4) custom x_namlah.*: kode -> company; tanpa kode -> root Institute
    for table, col in _CUSTOM_TABLES:
        _apply_mapping(env, table, col, cmap, root_id)

    # 5) event: milik root Institute
    env.cr.execute('UPDATE x_namlah_event SET company_id = %s WHERE company_id IS DISTINCT FROM %s', (root_id, root_id))
    _logger.warning('namlah_web_backend: x_namlah_event -> root: %s baris', env.cr.rowcount)

    # 6) additive: semua user aktif yang partner-nya berkode koloni WAJIB punya company koloni di company_ids
    #    (cocokkan langsung kode partner user -> cmap; BUKAN company.partner_id.id,
    #     karena partner personal user ≠ partner company — bug v1)
    #    + cabut company root Institute dari user koloni non-admin (policy: Institute-owned
    #      records hanya admin Institute) + jadikan company koloni sebagai main company bila kosong.
    users = env['res.users'].sudo().search([('active', '=', True), ('partner_id.x_namlah_koloni_code', '!=', False)])
    group_system = env.ref('base.group_system', raise_if_not_found=False)
    added = 0
    for user in users:
        code = (user.partner_id.x_namlah_koloni_code or '').strip()
        cid = cmap.get(code) or institute_company_id(env)
        if not cid:
            continue
        if group_system and group_system in user.all_group_ids:
            continue  # admin Institute — biarkan semua company
        remove_root = bool(root_id and root_id != cid and root_id in user.company_ids.ids)
        final_ids = (set(user.company_ids.ids) | {cid}) - ({root_id} if remove_root else set())
        vals = {}
        cmd = []
        if cid not in user.company_ids.ids:
            cmd.append((4, cid))
            added += 1
            _logger.warning('namlah_web_backend: company %s ditambahkan ke user id=%s login=%s', cid, user.id, user.login)
        if remove_root:
            cmd.append((3, root_id))
            _logger.warning('namlah_web_backend: company root %s dicabut dari user id=%s login=%s (bukan admin Institute)', root_id, user.id, user.login)
        if cmd:
            vals['company_ids'] = cmd
        if user.company_id.id not in final_ids:
            vals['company_id'] = cid
        if vals:
            user.write(vals)

    # 7) anggota grup Namlah Role Ratu / Admin -> internal (hapus 'Role / Portal' yang disjoint)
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
                    _logger.warning('namlah_web_backend: anggota %s user id=%s login=%s -> internal', group.name, user.id, user.login)
    _logger.warning('namlah_web_backend post_init: company_ids ditambah %s user, dipromosikan internal %s user.', added, promoted)

    try:
        env.invalidate_all()
    except Exception:  # noqa: BLE001 — API berbeda antar versi; SQL sudah dilakukan langsung
        _logger.warning('namlah_web_backend: env.invalidate_all() tidak tersedia; restart instance dianjurkan')
