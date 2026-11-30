{
    'name': 'Namlah IoT — CCTV Kios',
    'version': '20.0.3.0.0',
    'category': 'Website/Website',
    'summary': 'Pantau kamera CCTV kios koloni — backend + website IoT (iot.lokal.or.id)',
    'description': """
Namlah IoT — CCTV Kios.

Modul untuk memantau kamera CCTV yang terpasang di kios/outlet koloni:

* Model `x_namlah.cctv.site` (lokasi/kios) dan `x_namlah.cctv.camera` (kamera).
* Backend: menu **Namlah Koloni → CCTV Kios** (hanya user internal).
* Website `Namlah IoT` (domain **iot.lokal.or.id**, di-serve dari Odoo yang sama,
  pola sama dengan mart.lokal.or.id / lokalmart_web):
  * `/iot` — daftar kios + ringkasan kamera (butuh login).
  * `/iot/site/<id>` — grid kamera kios beserta player (butuh login + koloni cocok).
  * `/iot/snapshot/<id>` — gambar still terakhir kamera (JPEG, butuh login + koloni cocok).
* Kontrol akses: user internal (group_user) melihat semua; portal Semut hanya
  melihat kamera di koloninya (`x_namlah_active_koloni_code`); user publik tidak
  melihat apa pun (diarahkan ke /namlah/pin).
* Stream kamera disajikan lewat gateway (go2rtc/mediamtx) yang di-proxy cloudflared
  di path `/cam/*` (lihat README.md modul ini dan Docs/DEPLOY-IOT-PUSTAKA.md).
  Modul ini TIDAK mengubah/menyentuh RTSP; ia hanya menyematkan player browser.
""",
    'author': 'Namlah',
    'website': 'https://iot.lokal.or.id',
    'license': 'LGPL-3',
    'depends': ['website', 'portal', 'namlah_core', 'namlah_security', 'namlah_portal', 'namlah_api'],
    'data': [
        'security/ir.access.csv',
        'views/assets.xml',
        'views/backend.xml',
        'views/iot_templates.xml',
        'views/website_data.xml',
    ],
    'installable': True,
    'application': False,
}
