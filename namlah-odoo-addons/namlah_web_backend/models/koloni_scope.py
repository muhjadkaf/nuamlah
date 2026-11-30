"""Scope koloni ADR-002 — `res.company` BUKAN pembeda koloni.

Koloni aktif = ``hr.department`` dengan ``x_namlah_koloni_code`` + anggota
dengan membership aktif (D2/D3/D6). D1/§11.1 mengunci **satu** company
pembukuan (Yayasan Namlah Institute), jadi tidak ada pemetaan kode koloni ke
company dan tidak ada pembuatan company per koloni.

ADR-002 §7.5 transitional: field ``company_id`` pada model ``x_namlah.*``
dipertahankan sebagai **mirror ledger** untuk kompatibilitas Odoo/record lama.
Mirror ini bukan discriminator utama; ACL kanonik memakai department + kode
koloni + membership aktif. **Sunset: 2026-12-31** (setelah record rule
berbasis department aktif dan backfill selesai).

``institute_company_id()`` / ``koloni_company_map()`` tetap diekspor karena
``namlah_web_backend/hooks.py`` lama mengimpornya; keduanya sudah netral dan
tidak dipakai di runtime.
"""

LEDGER_COMPANY_SUNSET = '2026-12-31'


def ledger_company(env):
    """Satu `res.company` pembukuan (mirror ledger, bukan pembeda koloni)."""
    company = env.ref('base.main_company', raise_if_not_found=False) or env.company
    return company or env['res.company'].sudo().search([], limit=1)


def ledger_company_id(env):
    company = ledger_company(env)
    return company.id if company else False


def institute_company_id(env):
    """ADR-002 §7.5 transitional — alias lama untuk company pembukuan tunggal.

    Tidak lagi mencari company ber-``x_lokalmart_kind='institute'`` apabila ada
    beberapa company warisan: satu-satunya ledger adalah ``base.main_company``.
    Sunset: 2026-12-31.
    """
    return ledger_company_id(env)


def koloni_company_map(env):
    """ADR-002 §7.5 transitional — pemetaan koloni -> company sudah dihapus.

    Dikembalikan kosong supaya pemanggil warisan (post_init lama) mengarahkan
    semua kode ke satu company pembukuan. Koloni kanonik tetap
    ``hr.department.x_namlah_koloni_code`` + membership aktif. Sunset:
    2026-12-31.
    """
    return {}


def active_koloni_codes(env):
    """Kode koloni aktif dari department + membership aktif (D2/D3/D6).

    Helper murni untuk audit/verifikasi; tidak memakai ``company_ids``. Admin
    sistem mendapat sentinel ``'ALL'``; selain itu sorted tuple. Bila modul HR
    belum terpasang, mengembalikan tuple kosong.
    """
    marker = 'ALL'
    if env.user.has_group('base.group_system'):
        return marker

    codes = set()
    Department = env.get('hr.department')
    if Department is not None and 'x_namlah_koloni_code' in Department._fields:
        domain = [('x_namlah_koloni_code', '!=', False)]
        if 'active' in Department._fields:
            domain.append(('active', '=', True))
        if 'x_namlah_status' in Department._fields:
            domain.append(('x_namlah_status', '=', 'active'))
        codes.update(
            (dept.x_namlah_koloni_code or '').strip()
            for dept in Department.sudo().search(domain)
        )
    codes.discard('')

    Membership = env.get('x_namlah.membership')
    if Membership is not None and codes and 'x_koloni_code' in Membership._fields:
        domain = [
            ('x_koloni_code', 'in', list(codes)),
            ('x_status', '=', 'active'),
        ]
        if 'x_active' in Membership._fields:
            domain.append(('x_active', '=', True))
        if 'x_renewal_state' in Membership._fields:
            domain.append(('x_renewal_state', '!=', 'expired'))
        active = {
            (code or '').strip()
            for code in Membership.sudo().search(domain).mapped('x_koloni_code')
        }
        codes &= active
    return tuple(sorted(codes))
