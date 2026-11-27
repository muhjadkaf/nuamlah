"""Post-install hook: buat menu **Toko** di website Namlah + tautkan submission demo ke variant.

Berjalan sekali saat modul di-install (idempotent, aman di-reinstall / di-update).

Menu yang dituju = root menu website `base.default_website` (Namlah - Sarang Semut).
Menu dibuat via Python (bukan XML) karena root menu tersebut tidak punya XML-id
(dibuat saat website pertama kali dipakai).
"""
import logging

_logger = logging.getLogger(__name__)

MENU_ROOT = 'Toko'                 # label menu baru
MENU_CHILD_JASTIP = 'Jastip — Toko Eksternal'
MENU_CHILD_KATALOG = 'Katalog Koloni'


def _get_root_menu(env):
    website = env.ref('base.default_website', raise_if_not_found=False)
    Menu = env['website.menu'].sudo()
    domain = [('parent_id', '=', False)]
    if website:
        domain.append(('website_id', '=', website.id))
    root = Menu.search(domain, limit=1, order='id asc')
    return root


def _ensure_menu(env, root, name, url, sequence, parent):
    Menu = env['website.menu'].sudo()
    website_id = parent.website_id.id if parent else False
    found = Menu.search([('parent_id', '=', parent.id if parent else False),
                         ('name', '=', name)], limit=1)
    if found:
        found.write({'manual_url': url, 'sequence': sequence, 'website_id': website_id or False})
        return found
    return Menu.create({
        'name': name,
        'manual_url': url,
        'sequence': sequence,
        'parent_id': parent.id if parent else False,
        'website_id': website_id or False,
    })


def _namlah_jastip_post_install(env):
    # ---------- menu Toko
    try:
        root = _get_root_menu(env)
        children = env['website.menu'].sudo().search([('parent_id', '=', root.id)]) if root else env['website.menu']
        if root:
            toko = _ensure_menu(env, root, MENU_ROOT, '/jastip', 30, root)
            _ensure_menu(env, toko, MENU_CHILD_JASTIP, '/jastip', 1, toko)
            _ensure_menu(env, toko, MENU_CHILD_KATALOG, '/katalog', 2, toko)
            _logger.info('namlah_jastip: menu Toko dibuat/di-update di root website (id=%s)', root.id)
        else:
            _logger.warning('namlah_jastip: root menu website tidak ditemukan; menu Toko dilewati')
    except Exception:  # noqa: BLE001 — menu tidak boleh gagal menggagalkan install modul
        _logger.exception('namlah_jastip: gagal membuat menu Toko')

    # ---------- tautkan submission demo (SKU DEMO-*) ke product.product yang cocok
    try:
        subs = env['x_namlah.product.submission'].sudo().search([
            ('x_kind', '=', 'jastip'),
            ('x_sku', '=like', 'DEMO-%'), ('x_product_id', '=', False)])
        for sub in subs:
            product = env['product.product'].sudo().search(
                [('default_code', '=ilike', sub.x_sku)], limit=1)
            if product:
                sub.x_product_id = product.id
        if subs:
            _logger.info('namlah_jastip: %d submission demo ditautkan ke product', len(subs))
    except Exception:  # noqa: BLE001
        _logger.exception('namlah_jastip: gagal menautkan submission demo')

    # ---------- unique index driver_jobs per koloni (anti duplikat project saat race)
    try:
        env.cr.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS x_namlah_driver_jobs_koloni_uniq
            ON project_project (x_namlah_koloni_code)
            WHERE x_namlah_template_code = 'driver_jobs'
              AND x_namlah_koloni_code IS NOT NULL
              AND x_namlah_koloni_code <> ''
        """)
    except Exception:  # noqa: BLE001 — bila sudah ada duplikat data, jangan gagalkan install
        _logger.warning('namlah_jastip: unique index project driver_jobs tidak bisa dibuat '
                        '(mungkin ada project duplikat); lewati', exc_info=True)

    # ---------- unique index clientRef jastip (anti order duplikat saat race)
    try:
        env.cr.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS x_namlah_jastip_client_ref_uniq
            ON sale_order (client_order_ref)
            WHERE x_is_jastip AND client_order_ref IS NOT NULL AND client_order_ref <> ''
        """)
    except Exception:  # noqa: BLE001 — bila sudah ada duplikat data, jangan gagalkan install
        _logger.warning('namlah_jastip: unique index clientRef jastip tidak bisa dibuat '
                        '(mungkin ada order duplikat); lewati', exc_info=True)
