# Draft Seeds Sarang Semut

Berkas di folder ini adalah **draft seed** (belum dipasang ke manifest Odoo).
Tujuannya: menyiapkan data master platform sebelum diaktifkan ke modul.

- `work_templates_platform_draft.xml` — draft katalog template platform.
- `product_categories_platform_draft.xml` — draft taksonomi kategori produk/jasa/digital.

Sebelum install:
1. Review kode/naming dengan owner.
2. Pindahkan ke modul owner yang tepat (`namlah_project` / `namlah_catalog`).
3. Daftarkan di `__manifest__.py` data.
4. Uji upgrade modul di DB staging.