"""Hook instalasi: menambah dua origin ke dua allowlist tanpa menimpa nilai lama.

Odoo 20 memanggil ``post_init_hook`` dengan satu argumen ``env`` (bukan
``(cr, registry)`` seperti versi sebelumnya).
"""

DEFAULT_ORIGINS = (
    'https://belajar.lokal.or.id',
    'https://akademi.lokal.or.id',
)
ALLOWLIST_KEYS = (
    'namlah.security.allowed_origins',
    'namlah.semut_academy.allowed_origins',
)


def append_allowed_origins(env):
    param = env['ir.config_parameter'].sudo()
    for key in ALLOWLIST_KEYS:
        raw = param.get_str(key, '') or ''
        parts = [p.strip() for p in raw.replace('\n', ',').split(',') if p.strip()]
        for origin in DEFAULT_ORIGINS:
            if origin not in parts:
                parts.append(origin)
        if parts:
            param.set_str(key, ','.join(parts))
