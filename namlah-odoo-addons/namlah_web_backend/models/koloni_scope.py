"""Helper scope koloni untuk `namlah_web_backend`.

Satu sumber pemetaan koloni-code -> res.company, dipakai oleh computed
`company_id` dan oleh post_init backfill. Koloni code disimpan di partner koloni
(`res.partner.x_namlah_koloni_code`); company koloni merefer partner itu lewat
`res.company.partner_id` (dibuat oleh lokalmart_company post_init / seed).
"""


def koloni_company_map(env):
    """Return {koloni_code: res.company.id} untuk semua company yang partner-nya ber-kode."""
    Map = {}
    partners = env['res.partner'].sudo().search([('x_namlah_koloni_code', '!=', False)])
    if not partners:
        return Map
    companies = env['res.company'].sudo().search([('partner_id', 'in', partners.ids)])
    for company in companies:
        code = (company.partner_id.x_namlah_koloni_code or '').strip()
        if code and code not in Map:
            Map[code] = company.id
    # alias institusi: data institute diberi kode ini, padanan company-nya = root
    institute = institute_company_id(env)
    if institute:
        Map.setdefault('namlah_institute', institute)
    return Map


def institute_company_id(env):
    """Company root Namlah Institute — pemilik semua record 'global' (tanpa kode koloni).

    Policy 14 Nov 2026: record tanpa koloni bukan milik orang: menjadi properti Institute,
    hanya user yang company_ids-nya memuat root (admin Institute) yang melihatnya.
    """
    company = env['res.company'].sudo().search([('x_lokalmart_kind', '=', 'institute')], limit=1)
    if not company:
        company = env.ref('base.main_company', raise_if_not_found=False)
    return company.id if company else False
