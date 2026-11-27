{
    'name': 'Namlah Email OTP',
    'version': '20.0.1.1.0',
    'category': 'Utilities',
    'summary': 'Fondasi OTP email (verifikasi / lupa PIN / lupa password) untuk semua aplikasi Namlah',
    'description': """
Namlah Email OTP menyediakan satu mesin pemulihan dan verifikasi berbasis
OTP 6 digit via email, dipakai bersama oleh seluruh aplikasi Namlah
(portal web, API REST, Superapp, dll).

Fitur:

* Model `namlah.email.otp` — kode 6 digit, berlaku 10 menit, maks 5 percobaan, disimpan di-hash
* Pengiriman email branded via `mail.mail` dari `no-reply@lokal.or.id`
* Field `res.users.x_namlah_email_verified` untuk status verifikasi email
* Helper `user._namlah_email_address()` — resolusi email efektif untuk user
* Template email dari nol, parameter `brand` (Namlah sekarang; Lokalmart nanti)
* Template memakai Bahasa Indonesia dan palet resmi Namlah (cream #FFF3C9,
  gold #F4BD42, gold-deep #C57A23, ink #102017, hijau #31A866 / #1F7A4D,
  paper #FFFDF4, surface #FFFEF0)
""",
    'depends': ['namlah_core', 'mail'],
    'data': [
        'security/ir.access.csv',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'application': False,
    'installable': True,
}
