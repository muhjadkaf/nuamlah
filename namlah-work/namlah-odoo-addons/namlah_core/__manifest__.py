{
    'name': 'Namlah Core — Lokalmart',
    'version': '20.0.9.0.1',
    'category': 'Sales/CRM',
    'summary': 'Skema custom x_namlah_* + model custom Namlah untuk Superapp Lokalmart',
    'description': """
Namlah Core menyediakan seluruh field `x_namlah_*` dan model custom `x_namlah.*`
yang dipakai Namlah Superapp (Lokalmart) melalui XML-RPC:

* Field scope koloni: x_namlah_koloni_code, x_lokal_wilayah_code,
  x_namlah_source_app, x_namlah_template_code, x_namlah_plan_code
* Field actor Semut-ID: x_namlah_semut_id, x_namlah_role_code,
  x_namlah_actor_partner_id, x_namlah_actor_user_id, x_namlah_mobile_status,
  x_namlah_proof_status
* Model custom: x_namlah.membership, x_namlah.product.submission,
  x_namlah.product.image, x_namlah.product.review, x_namlah.product.review.image,
  x_namlah.chat.message, x_namlah.koloni.link, x_namlah.article.comment,
  x_namlah.mega.catalog.pick, x_namlah.event (append-only event log per misi)

Modul ini TIDAK membatasi akses via record rules; otorisasi bisnis ditegakkan
di layer Superapp (API bridge). Grup internal user mendapat akses penuh.
""",
    'depends': ['project', 'sale', 'account', 'website_blog', 'mail'],
    'data': [
        'security/ir.access.csv',
        'views/namlah_views.xml',

    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
}
