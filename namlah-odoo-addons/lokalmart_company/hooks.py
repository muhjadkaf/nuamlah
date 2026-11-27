import logging

import odoo

_logger = logging.getLogger(__name__)


def post_init(env):
    """Boostrap bersih — hanya Namlah Institute (admin) sebagai koloni akar.

    Versi 20.0.1.1.0: tidak lagi membuat pilot/branch demo (Local Pilot, Kaliwates,
    PIC demo users, pricelist). Koloni lain diinput nanti via app (alliance dll).
    """

    # 1) Root: repurpose main company as 'Namlah Institute'
    main = env['res.company'].browse(1)
    root_partner = env['res.partner'].create({
        'name': 'Namlah Institute',
        'is_company': True,
        'x_namlah_is_koloni': True,
        'x_namlah_koloni_code': 'namlah_institute',
        'x_namlah_partner_kind': 'institute',
    })
    main.write({'name': 'Namlah Institute', 'partner_id': root_partner.id,
                'x_lokalmart_kind': 'institute', 'x_lokalmart_level': 0})

    # Link admin ke namlah_institute sebagai admin
    admin = env.ref('base.user_admin')
    admin.partner_id.write({
        'x_namlah_koloni_code': 'namlah_institute',
        'x_namlah_semut_id': 'SMT-NAMLAH-INSTITUTE',
        'x_namlah_role_code': 'admin',
    })
    env['x_namlah.membership'].create({
        'x_partner_id': admin.partner_id.id,
        'x_user_id': admin.id,
        'x_koloni_partner_id': root_partner.id,
        'x_semut_id': 'SMT-NAMLAH-INSTITUTE',
        'x_koloni_code': 'namlah_institute',
        'x_role_code': 'admin',
        'x_status': 'active',
        'x_active': True,
    })
    admin.write({'company_ids': [(6, 0, [main.id])], 'company_id': main.id})
    _logger.warning('lokalmart_company post_init (kosong) selesai: root namlah_institute=%s admin=%s', main.id, admin.id)
