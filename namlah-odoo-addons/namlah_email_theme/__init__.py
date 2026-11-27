def post_init_hook(env):
    """Warna tombol akses (header email notifikasi) = palet Namlah."""
    companies = env['res.company'].sudo().search([])
    companies.write({
        'email_primary_color': '#F4BD42',   # teks tombol: emas Namlah
        'email_secondary_color': '#102017',  # latar tombol: ink
    })
