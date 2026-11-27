"""Konstanta SOP/template Namlah — port dari projectControlTower.ts (trim untuk UI/KPI)."""

CONTROL_STAGES = [
    {'code': 'umkm_baru_daftar', 'label': 'Baru Daftar', 'flow': 'umkm_onboarding', 'sequence': 10, 'requiredProof': 'semut_id', 'mobileHint': 'Semut-ID dan role UMKM dibuat melalui Superapp.', 'allowedRoles': ['umkm', 'admin'], 'fold': False},
    {'code': 'umkm_lengkapi_profil', 'label': 'Lengkapi Profil', 'flow': 'umkm_onboarding', 'sequence': 20, 'requiredProof': 'lokasi + kontak', 'mobileHint': 'Lengkapi lokasi, kontak owner, dan kategori usaha.', 'allowedRoles': ['umkm', 'surveyor', 'admin'], 'fold': False},
    {'code': 'umkm_data_produk', 'label': 'Data Produk', 'flow': 'umkm_onboarding', 'sequence': 30, 'requiredProof': 'foto + harga', 'mobileHint': 'Produk, foto, harga, dan stok awal harus siap dicek.', 'allowedRoles': ['umkm', 'surveyor', 'admin'], 'fold': False},
    {'code': 'umkm_validasi_survey', 'label': 'Validasi Survey', 'flow': 'umkm_onboarding', 'sequence': 40, 'requiredProof': 'catatan admin', 'mobileHint': 'Surveyor dan admin memastikan data layak masuk katalog.', 'allowedRoles': ['surveyor', 'admin'], 'fold': False},
    {'code': 'umkm_siap_jual', 'label': 'Siap Jual', 'flow': 'umkm_onboarding', 'sequence': 50, 'requiredProof': 'approval katalog', 'mobileHint': 'UMKM siap menerima order pertama dari koloni.', 'allowedRoles': ['umkm', 'admin', 'member'], 'fold': False},
    {'code': 'umkm_aktif', 'label': 'Aktif', 'flow': 'umkm_onboarding', 'sequence': 60, 'requiredProof': 'aktivitas order', 'mobileHint': 'Aktivitas usaha dipantau melalui order, stok, dan bukti kerja.', 'allowedRoles': ['umkm', 'admin', 'koperasi'], 'fold': True},
    {'code': 'umkm_perlu_perbaikan', 'label': 'Perlu Perbaikan', 'flow': 'umkm_onboarding', 'sequence': 70, 'requiredProof': 'catatan revisi', 'mobileHint': 'Task kembali ke owner bila data atau bukti belum kuat.', 'allowedRoles': ['umkm', 'surveyor', 'admin'], 'fold': False},
    {'code': 'promo_rencana', 'label': 'Rencana', 'flow': 'umkm_promotion', 'sequence': 110, 'requiredProof': 'brief promo', 'mobileHint': 'Pilih produk, target, dan periode promosi.', 'allowedRoles': ['umkm', 'admin', 'koperasi'], 'fold': False},
    {'code': 'promo_konten_dibuat', 'label': 'Konten Dibuat', 'flow': 'umkm_promotion', 'sequence': 120, 'requiredProof': 'asset konten', 'mobileHint': 'Konten foto/video/copy promo sudah siap disebar.', 'allowedRoles': ['umkm', 'admin'], 'fold': False},
    {'code': 'promo_diskon_aktif', 'label': 'Diskon Aktif', 'flow': 'umkm_promotion', 'sequence': 130, 'requiredProof': 'harga promo', 'mobileHint': 'Harga promo tercatat dan bisa diaudit.', 'allowedRoles': ['umkm', 'kasir', 'admin'], 'fold': False},
    {'code': 'promo_disebar', 'label': 'Disebar', 'flow': 'umkm_promotion', 'sequence': 140, 'requiredProof': 'share proof', 'mobileHint': 'Konten dibagikan oleh role eksekutor.', 'allowedRoles': ['member', 'umkm', 'admin'], 'fold': False},
    {'code': 'promo_review_masuk', 'label': 'Review Masuk', 'flow': 'umkm_promotion', 'sequence': 150, 'requiredProof': 'review produk', 'mobileHint': 'Review member dikumpulkan untuk evaluasi kualitas.', 'allowedRoles': ['member', 'umkm', 'admin'], 'fold': False},
    {'code': 'promo_selesai', 'label': 'Selesai', 'flow': 'umkm_promotion', 'sequence': 160, 'requiredProof': 'rekap hasil', 'mobileHint': 'Hasil promosi masuk laporan koloni.', 'allowedRoles': ['umkm', 'admin', 'koperasi'], 'fold': True},
    {'code': 'donasi_template_tersedia', 'label': 'Template Tersedia', 'flow': 'donation_program', 'sequence': 210, 'requiredProof': 'template plan', 'mobileHint': 'Rencana siap dipilih pemberi donasi.', 'allowedRoles': ['admin', 'koperasi'], 'fold': False},
    {'code': 'donasi_dipilih_donatur', 'label': 'Dipilih Donatur', 'flow': 'donation_program', 'sequence': 220, 'requiredProof': 'intent donasi', 'mobileHint': 'Donatur memilih template dan target dampak.', 'allowedRoles': ['member', 'koperasi', 'admin'], 'fold': False},
    {'code': 'donasi_menunggu_dana', 'label': 'Menunggu Dana', 'flow': 'donation_program', 'sequence': 230, 'requiredProof': 'komitmen dana', 'mobileHint': 'Program menunggu dana atau approval bendahara.', 'allowedRoles': ['koperasi', 'admin'], 'fold': False},
    {'code': 'donasi_eksekusi', 'label': 'Eksekusi', 'flow': 'donation_program', 'sequence': 240, 'requiredProof': 'bukti kerja', 'mobileHint': 'Eksekutor menjalankan task lapangan.', 'allowedRoles': ['surveyor', 'kurir', 'umkm', 'admin'], 'fold': False},
    {'code': 'donasi_bukti_terkumpul', 'label': 'Bukti Terkumpul', 'flow': 'donation_program', 'sequence': 250, 'requiredProof': 'foto + catatan', 'mobileHint': 'Bukti dikumpulkan sebelum laporan final.', 'allowedRoles': ['surveyor', 'kurir', 'admin'], 'fold': False},
    {'code': 'donasi_laporan', 'label': 'Laporan', 'flow': 'donation_program', 'sequence': 260, 'requiredProof': 'laporan dampak', 'mobileHint': 'Ringkasan dampak siap dibaca donatur dan koloni.', 'allowedRoles': ['koperasi', 'admin'], 'fold': False},
    {'code': 'donasi_selesai', 'label': 'Selesai', 'flow': 'donation_program', 'sequence': 270, 'requiredProof': 'approval laporan', 'mobileHint': 'Program selesai dan bisa masuk arsip dampak.', 'allowedRoles': ['koperasi', 'admin', 'member'], 'fold': True},
]

PLAN_TEMPLATES = [
    {'code': 'cashier_transaction_flow', 'title': 'Kasir Transaksi Koloni', 'category': 'Cashier', 'sourceApp': 'namlah-kasir', 'roleScope': ['kasir', 'admin'], 'projectName': 'Kasir Koloni', 'description': 'Task kasir per Semut-ID, semua sale.order transaksi ditautkan ke task kasir itu.', 'defaultFlow': 'umkm_promotion', 'impactMetric': 'Transaksi kasir'},
    {'code': 'member_shopping_flow', 'title': 'Belanja Koloni', 'category': 'Commerce', 'sourceApp': 'namlah-member', 'roleScope': ['member', 'kasir', 'kurir', 'admin'], 'projectName': 'Belanja Koloni', 'description': 'Order member, proses kasir, pengiriman kurir dalam satu project koloni.', 'defaultFlow': 'donation_program', 'impactMetric': 'Order belanja selesai'},
    {'code': 'umkm_onboarding_basic', 'title': 'UMKM Onboarding Basic', 'category': 'Onboarding', 'sourceApp': 'namlah-umkm', 'roleScope': ['umkm', 'surveyor', 'admin'], 'projectName': 'Onboarding UMKM Koloni', 'description': 'Template wajib saat owner UMKM membuat Semut-ID dan mendaftar role UMKM.', 'defaultFlow': 'umkm_onboarding', 'impactMetric': 'UMKM siap jual'},
    {'code': 'umkm_promotion_sprint', 'title': 'UMKM Promotion Sprint', 'category': 'Promotion', 'sourceApp': 'namlah-umkm', 'roleScope': ['umkm', 'member', 'admin'], 'projectName': 'Promotion Sprint Koloni', 'description': 'Template promosi produk UMKM dari rencana, konten, diskon, sampai review.', 'defaultFlow': 'umkm_promotion', 'impactMetric': 'Konten dan review'},
    {'code': 'survey_lokasi', 'title': 'Survey Lokasi', 'category': 'Survey', 'sourceApp': 'namlah-surveyor', 'roleScope': ['surveyor', 'admin'], 'projectName': 'Survey Lokasi Koloni', 'description': 'Template kunjungan lapangan untuk UMKM, titik pickup, outlet, atau lokasi program.', 'defaultFlow': 'umkm_onboarding', 'impactMetric': 'Lokasi tervalidasi'},
    {'code': 'setup_kasir', 'title': 'Setup Kasir', 'category': 'Operations', 'sourceApp': 'namlah-kasir', 'roleScope': ['kasir', 'admin'], 'projectName': 'Setup Kasir Koloni', 'description': 'Template siapkan outlet kasir: POS, stok, staf, dan audit awal.', 'defaultFlow': 'umkm_promotion', 'impactMetric': 'Outlet kasir siap'},
    {'code': 'kurir_delivery', 'title': 'Kurir Delivery', 'category': 'Logistics', 'sourceApp': 'namlah-kurir', 'roleScope': ['kurir', 'admin'], 'projectName': 'Delivery Koloni', 'description': 'Template pickup, rute, bukti sampai, dan kendala pengiriman.', 'defaultFlow': 'donation_program', 'impactMetric': 'Paket selesai'},
    {'code': 'donation_execution_plan', 'title': 'Program Donasi / Eksekusi Rencana', 'category': 'Donation', 'sourceApp': 'namlah-koperasi', 'roleScope': ['member', 'koperasi', 'admin', 'surveyor', 'kurir', 'umkm'], 'projectName': 'Program Donasi Koloni', 'description': 'Template rencana yang dipilih pemberi donasi, dieksekusi role lapangan, lalu dilaporkan.', 'defaultFlow': 'donation_program', 'impactMetric': 'Program berdampak'},
]

ROLE_LABELS = {
    'member': 'Member',
    'surveyor': 'Surveyor',
    'kurir': 'Kurir',
    'kasir': 'Kasir',
    'umkm': 'UMKM',
    'admin': 'Ratu/Admin',
    'ratu': 'Ratu Semut',
    'koperasi': 'Koperasi',
    'angkutan': 'Angkutan',
    # --- Moda transportasi ---
    'ojek': 'Ojek',
    'becak': 'Becak',
    'taxi': 'Taxi',
    'angkot': 'Angkot',
    'buskota': 'Bus Kota',
    'kereta': 'Kereta',
    'shuttle': 'Shuttle',
    'antarkota': 'Bus Antar Kota',
}


def stage_by_code(code):
    for stage in CONTROL_STAGES:
        if stage['code'] == code:
            return stage
    return CONTROL_STAGES[0]


def normalize(value):
    import re
    out = re.sub(r'[^a-z0-9]+', '_', str(value or '').lower()).strip('_')
    return out or 'unknown'
