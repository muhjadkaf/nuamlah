# Rancangan Akuntansi Keuangan Namlah — CoA & Mapping Peran/Transaksi (Draf 20 Nov 2026)

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


Status: **F0 + F1 + F2 + F3 + F4 SELESAI & LIVE DI PRODUKSI (21 Nov 2026)**.
F1–F4 diimplementasikan sebagai modul `namlah_accounting` 20.0.4.0.0 (F3 juga
menyentuh `namlah_api/controllers/beranda_notifications.py`). Dokumen ini tetap
menjadi sumber kebenaran rancangan. Limit approval Y-7 sudah ditetapkan owner:
**Rp 1.000.000**. Ini adalah jawaban atas permintaan "mulai tawarkan rancangan
akuntansi keuangan Namlah" dan sekaligus penyelesaian temuan #9
(`Docs/BERANDA-KPI-NOTIFIKASI-2026-11-20.md`): aturan tagihan per role di
Beranda sekarang final — dibaca dari akun + analytic koloni, bukan lagi tebakan
`move_type`.

Keputusan owner: **Y-1 Hybrid bertahap**, **Y-2 Namlah Institute dulu sebagai
komunitas masyarakat**, **Y-3 Rekap harian saja**, **Y-4 Liabilitas 2140**,
**Y-5 PPN 1 Jan 2027**, **Y-6 Beban 5210 / pendapatan gross**, **Y-7 Ratu ≤ limit +
PIC > limit**. Rincian ada di §7.

---

## 1. Prinsip & batasan

1. **Satu buku besar per entitas legal Odoo (`res.company`).** Sesuai Y-1,
   pakai **hybrid bertahap**: semua koloni memakai `x_namlah_koloni_code` sebagai
   **analytic account / cost center** sekarang; koloni yang kelak layak dan
   memerlukan buku besar terpisah baru dinaikkan menjadi `res.company` sendiri.
2. Sesuai Y-2, induk buku besar sementara adalah **Namlah Institute sebagai
   komunitas masyarakat**, bukan PT/Koperasi. Selaras dengan
   `Spesifikasi-Namlah-Yayasan.md`, arah jangka panjang tetap **Yayasan +
   Koperasi**; jurnal penyesuaian migrasi disiapkan saat legal readiness, tanpa
   mengubah struktur sekarang.
3. **Jangan tulis jurnal manual dari controller.** Odoo sudah punya `sale`,
   `account`, `stock`, `payment`. Gunakan faktur otomatis/manual + `analytic
   account` + kategori produk, lalu Biaya/Produk dipetakan ke CoA. Controller
   Namlah hanya memastikan field dimensi terisi.
4. **Beranda adalah tampilan**, bukan sumber kebenaran. Aturan role-aware pada
   `/api/beranda/notifications` nanti tinggal mengambil saldo dari akun yang
   sama dengan laporan keuangan.
5. Semua transaksi harus punya jejak: `partner`, `koloni`, `sale.order` /
   `project.task`, dan `mail.message` (chatter).

Kondisi saat ini (production DB, 20 Nov 2026): `sale_order` = 1 (S00011, koloni
kosong sebelum backfill 20.0.18.0.0), `mail_activity` = 0, `account.move` posted
belum lunas = 0. Artinya CoA bisa dirancang ulang dengan biaya migrasi rendah.

---

## 2. Entitas & dimensi

| Entitas | Representasi Odoo | Peran akuntansi |
|---|---|---|
| Entitas legal | `res.company` = **Namlah Institute (komunitas masyarakat)**; ke depan Koperasi/Yayasan | Buku besar, mata uang, PPN |
| Koloni | `res.partner` `x_namlah_is_koloni=True` + `x_namlah_koloni_code` | **Analytic account / cost center** untuk semua koloni (Y-1 hybrid); naik jadi company hanya bila diperlukan |
| Semut / anggota | `res.partner` + `x_namlah_semut_id` + `x_namlah_role_code` | Debitur (piutang belanja) atau kreditur (insentif) |
| UMKM / pedagang | `res.partner` + role `umkm` | Supplier + pemasok persediaan |
| Kasir / agen | `res.partner` role `kasir`/`agen` | Penanggung kas & setoran |
| Kurir / ojek / angkutan | `res.partner` role transport | Penerima jasa / insentif |
| Pembeli | `res.partner` role `member` atau delivery child | Debitur penjualan |
| Sumber data | `sale.order`, `project.task`, `account.move` | Semua membawa `x_namlah_koloni_code` |

Field yang sudah ada: `x_namlah_koloni_code` di `sale.order`, `project.task`,
`account.move`, `res.partner`, `project.project`. Field yang **perlu ditambah**:
`x_namlah_koloni_code` di `account.move.line` (atau pakai `analytic_account_id`
saja), dan `x_namlah_role_code` di `account.move.line` untuk pelaporan per peran.

---

## 3. Chart of Accounts usulan (4 digit)

### 1xxx — Aset
| Kode | Nama | Catatan |
|---|---|---|
| 1100 | Kas Kecil Koloni | Kas fisik kasir/agen |
| 1110 | Bank | Rekening entitas |
| 1120 | Piutang Usaha — Pembeli | Tagihan belanja member (`out_invoice`) |
| 1130 | Piutang Kasir / Agen | Selisih setoran harian |
| 1140 | Piutang Jasa Driver/Kurir | Piutang ongkir penumpang |
| 1150 | Persediaan Barang Dagang | Stok katalog koloni |
| 1160 | Uang Muka Supplier | Prepaid supplier/UMKM |
| 1190 | Aset Lancar Lain | |
| 1500 | Aset Tetap | Peralatan kasir, dll. |

### 2xxx — Liabilitas
| Kode | Nama | Catatan |
|---|---|---|
| 2100 | Utang Usaha — Supplier/UMKM | `in_invoice` |
| 2110 | Utang Setoran Kasir | Kas ditahan kasir sebelum disetor |
| 2120 | Utang Insentif Driver/Kurir | Fee trip/job belum dibayar |
| 2130 | Uang Muka Pelanggan | Jastip prepaid, program donasi |
| 2140 | Liabilitas E-Wallet Namlah | Poin loyalty = IDR (1 poin = Rp 1) |
| 2190 | Utang Pajak | PPN/PPH bila sudah aktif |
| 2200 | Liabilitas Donasi Terikat | Dana program belum terealisasi |

### 3xxx — Ekuitas
| Kode | Nama |
|---|---|
| 3100 | Modal Namlah Institute / Koperasi-Yayasan |
| 3200 | Laba Ditahan |
| 3300 | Laba Berjalan |
| 3400 | Prive / Penarikan Ratu (bila diizinkan) |

### 4xxx — Pendapatan
| Kode | Nama | Sumber transaksi |
|---|---|---|
| 4100 | Penjualan Barang Koloni | `sale.order` member |
| 4110 | Penjualan Kasir / Agen | SO `x_namlah_role_code = kasir` |
| 4120 | Pendapatan Jasa Kurir | Ongkir job `jastip`/delivery |
| 4130 | Pendapatan Jasa Ojek/Angkutan | Trip `x_namlah_fare` |
| 4140 | Pendapatan Komisi Jastip | Fee toko eksternal |
| 4150 | Pendapatan Donasi | Program koperasi |
| 4190 | Pendapatan Lain | |

### 5xxx — HPP & Beban
| Kode | Nama |
|---|---|
| 5100 | HPP Barang Dagang |
| 5200 | Beban Ongkir / Jasa Kirim |
| 5210 | Beban BBM & Operasional Driver |
| 5300 | Beban Promosi Koloni |
| 5400 | Beban Insentif Kasir / Ratu |
| 5500 | Beban Operasional Koloni |
| 5600 | Beban Program Donasi |
| 5900 | Beban Lain |

> **Catatan PPN (Y-5):** PPN mulai aktif **1 Jan 2027**. Akun 2190 belum dipakai
> sekarang; saat aktif tambahkan 1145 PPN Masukan dan 2195 PPN Keluar, dan
> pastikan `sale.order`/`account.move` memakai pajak Odoo bawaan (bukan hitungan
> manual).

---

## 4. Jurnal per transaksi (ringkas)

| Transaksi | Debit | Kredit | Waktu |
|---|---|---|---|
| Checkout COD / tunai ke kurir | 1130 Piutang Kasir/Kurir | 4100 Penjualan Koloni | Rekap harian kasir (Y-3) |
| COD disetor kasir | 1100 Kas Kecil | 1130 Piutang Kasir/Kurir | Rekap harian kasir |
| Bayar di kasir | 1100 Kas Kecil | 4110 Penjualan Kasir | Rekap harian kasir |
| QRIS/Xendit berhasil | 1110 Bank (atau 1120 sementara) | 4100/4110 | Webhook settle |
| E-Wallet dipakai | 2140 Liabilitas E-Wallet | 4100 Penjualan | Rekap harian kasir (Y-4) |
| HPP barang terjual | 5100 HPP | 1150 Persediaan | Saat deliver/invoice |
| Tagihan supplier/UMKM | 1150 Persediaan / 5100 HPP | 2100 Utang Usaha | `in_invoice` validated |
| Bayar supplier | 2100 Utang Usaha | 1110 Bank / 1100 Kas | Payment |
| Trip ojek selesai | 1140 Piutang Jasa / 1100 Kas | 4130 Jasa Ojek | Task stage done |
| Insentif driver | 5210 Beban BBM/Operasional | 2120 Utang Insentif Driver | Rekap trip |
| Jasa kurir jastip | 1120 Piutang Pembeli / 1100 Kas | 4120 Jasa Kurir | Job done |
| Jastip prepaid | 1100/1110 Kas/Bank | 2130 Uang Muka Pelanggan | Order dibuat |
| Jastip serah barang | 2130 Uang Muka | 4140 Komisi Jastip | Foto struk diverifikasi |
| Donasi masuk | 1110 Bank | 2200 Liabilitas Donasi Terikat | Transfer masuk |
| Donasi dieksekusi | 2200 Liabilitas Donasi Terikat | 1110 Bank | Bukti kerja disetujui |

Setiap jurnal diberi **analytic account = koloni** (dari `x_namlah_koloni_code`)
supaya laporan laba-rugi bisa dipotong per koloni.

---

## 5. Mapping peran → akun & aturan akses Beranda

| Role | Fokus akun | Yang dilihat di Beranda (usulan final) | Status sekarang |
|---|---|---|---|
| member / buyer | 1120 Piutang Usaha, 2140 E-Wallet | Tagihan belanja sendiri + saldo e-wallet | Sudah (cabang else `_bills`) |
| kasir / agen | 1100 Kas, 1130 Piutang, 4110 Penjualan | Piutang pembeli + pendapatan kasir hari ini | Sudah (initial rule) |
| ratu / admin | semua akun koloninya | Utang supplier + semua piutang + ringkasan laba koloni | Sudah (admin_like) |
| kurir | 4120 Jasa Kurir, 2120 Utang Insentif | Pendapatan jasa kurir + fee belum dibayar | Sebagian (masuk cabang transport) |
| ojek / angkutan | 4130 Jasa Ojek, 5210 Beban Operasional | Pendapatan trip + beban BBM | Sebagian (cabang transport) |
| UMKM / pedagang | 2100 Utang Usaha, 1150 Persediaan | Tagihan supplier miliknya + nilai persediaan | **Belum** — masih jatuh ke "tagihan belanja saya" |
| surveyor | 5500 Beban Operasional | Tugas & honorSurvey | **Belum** — masih jatuh ke "tagihan belanja saya" |
| koperasi | 4150 Donasi, 2200 Liabilitas Donasi | Dana program masuk/terpakai | **Belum** |
| admin Institute (lintas koloni) | konsolidasi semua | Laporan gabungan per koloni | Sebagian |

Ini yang dimaksud "role bill mapping menyusul setelah CoA": setelah akun di atas
ada, `_bills()` tidak lagi menebak dari `move_type` saja, tetapi dari
**akun + analytic koloni + role**.

---

## 6. Perubahan teknis yang dibutuhkan

1. **CoA import** — CSV 40-an akun di atas ke `account.account` per company,
   idempoten via `ir.model.data` / XMLID `namlah_coa.<kode>`.
2. **Kategori produk → akun** — `product.category` (barang dagang, jasa kurir,
   jasa ojek, jastip, donasi) di-mapping ke `income_account` /
   `expense_account`. Ini menghilangkan jurnal manual.
3. **Analytic koloni** — satu `account.analytic.account` per
   `x_namlah_koloni_code`, otomatis dibuat saat koloni partner dibuat
   (`upsert_koloni_partner`). Isi `analytic_distribution` di `account.move.line`
   dari field koloni SO.
4. **Field tambahan** — `x_namlah_koloni_code` + `x_namlah_role_code` di
   `account.move.line` (index), supaya query Beranda tidak perlu join jauh.
5. **Rekap harian kasir (Y-3)** — jangan auto-invoice per SO. Kumpulkan transaksi
   `sale.order` kasir/agen per hari per koloni, lalu buat satu `account.move`
   rekap (debit 1100/1130, kredit 4110) dengan guard idempotensi berdasarkan
   tanggal + koloni + kasir. QRIS/Xendit tetap dicatat saat webhook settle.
6. **Beranda `_bills()`** — ganti cabang role dengan konfigurasi akun
   (`ir.config_parameter` JSON per role) agar tidak hardcode.
7. **Laporan** — P&L per koloni, aging piutang kasir, rekap insentif driver,
   dan arus donasi. Bisa memakai `account.report` bawaan + analytic filter.

---

## 7. Keputusan owner & implikasi implementasi

| # | Keputusan owner | Implikasi implementasi |
|---|---|---|
| Y-1 | **Hybrid bertahap** | Semua koloni pakai analytic account sekarang; `analytic_distribution` wajib di setiap `account.move.line`. Koloni besar/berlegal sendiri baru dinaikkan jadi `res.company` bila perlu. |
| Y-2 | **Namlah Institute dulu sebagai komunitas masyarakat** | Satu `res.company` untuk buku besar. Jurnal penyesuaian ke Koperasi/Yayasan disiapkan sebagai paket migrasi M0–M3, bukan mengubah struktur sekarang. |
| Y-3 | **Rekap harian saja** | Tidak ada auto-invoice per SO. Satu `account.move` rekap per hari per koloni per kasir. QRIS/Xendit tetap dicatat saat webhook settle. |
| Y-4 | **Liabilitas 2140** | Saldo e-wallet/poin = utang sampai dipakai; bukan diskon pendapatan. |
| Y-5 | **PPN 1 Jan 2027** | Akun 1145/2195 disiapkan tetapi baru aktif 1 Jan 2027 bersama legal readiness. |
| Y-6 | **Beban 5210, pendapatan gross** | Insentif driver/kurir jadi beban operasional; pendapatan 4120/4130 tetap gross. Accrual ke 2120 saat rekap trip. |
| Y-7 | **Ratu ≤ limit + PIC > limit** | Ratu koloni approves jurnal sampai **Rp 1.000.000**; di atasnya PIC Koperasi/nasional. Tersimpan di `namlah.journal_approval_limit`; jurnal > limit dibiarkan draft + `mail.activity` PIC. |

---

## 8. Roadmap implementasi bertahap

| Fase | Isi | Prasyarat |
|---|---|---|
| F0 — Rapi data | Backfill `x_namlah_koloni_code` (sudah masuk 20.0.18.0.0), bersihkan partner koloni duplikat | — |
| F1 — CoA | **SELESAI** — import 37 akun ke Namlah Institute, analytic koloni (hybrid), kategori produk | Y-1, Y-2, Y-3 |
| F2 — Jurnal | **SELESAI** — rekap harian kasir, field `account.move.line`, accrual insentif 2120, approval Y-7 Rp 1.000.000 | Y-4, Y-6, limit Y-7 |
| F3 — Beranda | **SELESAI** — `_bills()` pakai akun + analytic, mapping role via ICP, P&L per koloni (`/api/beranda/pnl`) | F1 + F2 selesai |
| F4 — Pajak & tutup buku | **SELESAI (disiapkan)** — penutupan bulan per koloni, PPN guard sampai 1 Jan 2027, template penyesuaian M0–M3. PPN tidak diaktifkan sebelum legal readiness. | Y-5, Y-7 |

Fase F0 sudah dikerjakan bersama fitur activity (lihat
`Docs/BERANDA-KPI-NOTIFIKASI-2026-11-20.md` §11). F1 selesai & terpasang (§10).
F2 selesai & terpasang (§11) setelah owner menetapkan limit Y-7 Rp 1.000.000.
F3 selesai & terpasang (§12): `_bills()` Beranda berbasis akun + analytic dan
P&L per koloni. F4 selesai & terpasang (§13): penutupan buku + paket migrasi,
PPN tetap nonaktif sampai 1 Jan 2027. Tidak ada fase berikutnya yang terjadwal
saat ini.

---

## 9. File terkait

- `Docs/Spesifikasi-Namlah-Yayasan.md` — sumber kebenaran entitas & tata kelola.
- `Docs/BERANDA-KPI-NOTIFIKASI-2026-11-20.md` — aturan tagihan sementara & temuan #9.
- `namlah-odoo-addons/namlah_core/models/account_move.py` — field koloni di invoice.
- `namlah-odoo-addons/namlah_api/controllers/beranda_notifications.py` — `_bills()`.
- `namlah-odoo-addons/namlah_api/models/sale_order.py` — backfill koloni SO.
- `namlah-odoo-addons/namlah_accounting/` — implementasi F1 (CoA, analytic, mapping kategori).

---

## 10. F1 — Implementasi & verifikasi (20 Nov 2026)

Modul baru **`namlah_accounting` 20.0.1.0.0** sudah terpasang di produksi.

| Komponen | Isi |
|---|---|
| CoA | 37 `account.account` (35 aktif + 2 akun PPN nonaktif `1145`/`2195`), XMLID `namlah_accounting.coa_<kode>` |
| Analytic plan | `Namlah Koloni` (Y-1 hybrid) |
| Analytic account | 5 kode eksisting: `KOLONI_PUSAT`, `koloni_localpilot`, `koloni_kaliwates`, `lokalmart`, `mega_lokalkaryabakti` |
| Auto-create | `res.partner.create()`/`write()` membuat analytic saat `x_namlah_koloni_code` diisi; post-init hook men-backfill data lama |
| Mapping kategori | Goods → 4100/5100, Jasa Koloni → 4120/5200, Jastip Eksternal → 4140/5200, plus kategori Namlah Kasir (4110/5100), Ojek (4130/5210), Donasi (4150/5600), dll. |

Verifikasi produksi:

- `namlah_accounting` = `installed`, `20.0.1.0.0`.
- `account_account` = 37 baris; `account_analytic_account` = 5 baris.
- ORM check: kode 1100/1120/2140/4100/4120/4130/4140/4150/5100/5210/5600
  sesuai CoA; 1145 & 2195 ada tetapi `active=False`.
- Rollback test: partner baru dengan kode koloni baru memicu analytic account
  baru; `env.cr.rollback()` dipanggil sehingga tidak ada data QA tertinggal.
- HTTP smoke: `/app/` **200**, `/api/odoo/health` **200**,
  `/api/beranda/notifications` anonim **401**.
- Registry Odoo aktif otomatis reload ke 128 modul; tidak perlu restart manual
  (service `NamlahOdoo` tetap Running).

Belum dikerjakan di F1: jurnal otomatis/rekap harian, `x_namlah_koloni_code` di
`account.move.line`, dan `_bills()` Beranda — semuanya masuk F2/F3 setelah limit
Y-7 ditetapkan. F2 sudah menyelesaikan dua poin pertama (lihat §11).

---

## 11. F2 — Jurnal rekap & approval (20 Nov 2026)

Modul `namlah_accounting` di-upgrade ke **20.0.2.0.0**.

| Komponen | Isi |
|---|---|
| Jurnal | `RKAS` — Rekap Kasir Namlah (type `general`), company Namlah Institute. BNK1/BNK2 tidak diubah. |
| Rekap kasir (Y-3) | `sale.order._namlah_rekap_kasir(tanggal)` mengumpulkan SO `x_namlah_source_app=namlah-kasir`, role `kasir`, state draft/sale/done per **hari + koloni + Semut-ID** menjadi satu `account.move` `entry`. |
| Idempotensi | `x_namlah_rekap_key = REKAP-KASIR|<tanggal>|<koloni>|<kasir>[|urutan]` di jurnal + `x_namlah_rekap_move_id` / `x_namlah_rekap_date` di SO. Late SO mendapat suffix `|2`, `|3`, … |
| Akun debit | Tunai → 1100, COD → 1130, e-wallet → 2140 (Y-4), QRIS/transfer → 1120 sementara (webhook settle menyusul). Kredit selalu 4110. |
| `account.move.line` | Field baru `x_namlah_role_code` + `x_namlah_semut_id`; `analytic_distribution` diisi otomatis dari `x_namlah_koloni_code` (Y-1). |
| Accrual driver (Y-6) | `project.task._namlah_rekap_driver(tanggal)` untuk task folded-stage dengan `x_namlah_fare > 0`: jurnal pendapatan gross 1140/4130 (kurir 4120) **dan** accrual 5210/2120. Rate insentif `namlah.driver_incentive_rate` default 10%. |
| Approval (Y-7) | `namlah.journal_approval_limit = 1000000`. ≤ limit → jurnal langsung `action_post()` dengan `x_namlah_approval=ratu`. > limit → tetap draft, `x_namlah_approval=pic`, plus satu `mail.activity` bertipe "Jurnal Perlu Approval PIC — Namlah" untuk PIC/admin. |
| Cron | `cron_rekap_kasir_harian` & `cron_rekap_trip_driver` (1 hari sekali, **nonaktif** sampai owner mengaktifkan). |

Verifikasi produksi (semua diuji dengan `env.cr.rollback()`, tanpa data tertinggal):

- SO `S00011` (Rp 1.000, koloni_localpilot) → 1 jurnal RKAS, `posted`, `ratu`,
  baris 1100/4110 seimbang, analytic `koloni_localpilot` 100%, role `kasir`;
  SO ter-marked; run kedua menghasilkan 0 (idempoten).
- SO uji Rp 2.000.000 → jurnal `draft`, `pic`, 1 activity PIC dengan summary
  "…Rp 2.000.000 · koloni_localpilot".
- Task uji ojek Rp 500.000 → jurnal pendapatan 1140/4130 Rp 500.000 dan
  accrual 5210/2120 Rp 50.000 (rate 10%), keduanya `posted`, analytic terisi;
  run kedua 0.
- QA Beranda 15 role tetap lolos; HTTP smoke `/app/` **200**,
  `/api/odoo/health` **200**, notifikasi anonim **401**.

Belum dikerjakan di F2: `_bills()` Beranda pakai akun + analytic dan laporan
P&L per koloni — masuk F3. Cron rekap masih nonaktif dan perlu disetujui owner
sebelum diaktifkan.

---

## 12. F3 — Beranda berbasis akun & P&L per koloni (20 Nov 2026)

Modul `namlah_accounting` di-upgrade ke **20.0.3.0.0**; `namlah_api` tidak diubah
manifest-nya (file yang sedang disentuh owner tetap utuh).

| Komponen | Isi |
|---|---|
| Mapping role → akun | ICP `namlah.bills.role_accounts` (JSON, `noupdate=1`) untuk 22 role. Fallback `DEFAULT_BILLS_CONFIG` di controller bila modul accounting belum ada. Bisa diubah owner tanpa update modul. |
| Sumber tagihan | `account.move.line` difilter menurut **kode akun** dari config + **koloni** (field `x_namlah_koloni_code` F2 **atau** `analytic_distribution` Y-1). Jurnal rekap `entry` F2 sekarang ikut terbaca; tidak lagi menebak `move_type`. |
| Cakupan peran baru | UMKM/pedagang (2100/1150), surveyor (5500), koperasi (4150/2200) tidak lagi jatuh ke "Tagihan Belanja Saya". Ojek/kurir tetap ringkasan `x_namlah_fare` + insentif belum dibayar (2120), kini difilter koloni. |
| Ringkasan laba | Ratu/admin/PIC mendapat item "Laba koloni …" di seksi `bills`, memakai helper `_pnl()` yang sama dengan endpoint. |
| Endpoint baru | `GET /api/beranda/pnl?koloni=<code>&date_from=<YYYY-MM-DD>&date_to=<YYYY-MM-DD>` — sesi wajib, hanya ratu/admin/PIC; ratu terkunci ke koloninya, admin/PIC lintas koloni. Respons `{ ok, pnl: { koloni, income, expense, net, accounts, hasData } }`. |

Verifikasi produksi (via `scripts/qa/beranda_f3_check.py`, semua dengan
`env.cr.rollback()`):

- 23/23 pemeriksaan lolos: config 22 role terbaca; analytic otomatis terisi di
  baris; `_bills()` kasir/ratu/member/umkm/surveyor/koperasi/ojek menampilkan
  label + item sesuai akun; filter koloni tidak membocorkan jurnal koloni lain.
- P&L uji: pendapatan Rp 580.000, beban Rp 75.000, laba bersih Rp 505.000;
  koloni lain Rp 99.000; koloni kosong `hasData=false`, net 0.
- QA regresi `scripts/qa/beranda_notifications_check.py`: 15 role tetap lolos,
  kontrak seksi tidak berubah (`ratu → chatter, tasks`; `kasir → chatter,
  activities, cart`; `member → tasks`).
- HTTP smoke: `/app/` **200**, `/api/odoo/health` **200**,
  `/api/beranda/notifications` anonim **401**, `/api/beranda/pnl` anonim **401**.
- Service `NamlahOdoo` di-restart memakai `sc.exe stop/start` (PowerShell
  `Restart-Service` gagal karena service dependen). Registry memuat ulang route
  baru — endpoint `/api/beranda/pnl` tidak lagi 404.

Belum dikerjakan di F3: cron rekap harian tetap **nonaktif** menunggu persetujuan
owner. F4 (PPN 1 Jan 2027, penutupan bulan, paket penyesuaian Koperasi/Yayasan)
belum dimulai.

---

## 13. F4 — Penutupan buku & kesiapan pajak (21 Nov 2026)

Modul `namlah_accounting` di-upgrade ke **20.0.4.0.0**. File baru:
`models/closing.py`. PPN **tidak** diaktifkan — sesuai Y-5 baru boleh aktif
1 Jan 2027 dan tetap butuh legal readiness.

| Komponen | Isi |
|---|---|
| Penutup bulanan | `account.move._namlah_close_month(period_date=None, koloni=None)` mengumpulkan baris `posted` pendapatan/beban per koloni dari field koloni **atau** analytic (Y-1), lalu membuat satu `account.move` per koloni: debit tiap pendapatan → kredit 3300, debit 3300 → kredit tiap beban. |
| Akhir tahun | Bulan Desember tambahan membuat jurnal `3300 → 3200` (atau sebaliknya bila rugi). |
| Idempotensi | `TUTUP-BULAN|<awal bulan>|<koloni>` dan `TUTUP-TAHUN|<tahun>|<koloni>`. Run kedua menghasilkan 0 jurnal. |
| Approval | Memakai helper Y-7 yang sama: ≤ Rp 1.000.000 dipost ratu, di atasnya draft + activity PIC. |
| Preview | `_namlah_close_preview(period_date)` mengembalikan income/expense/net per koloni tanpa menulis data. |
| PPN guard | ICP `namlah.ppn_activation_date = 2027-01-01` + `_namlah_ppn_active()`. Akun 1145/2195 tetap `active=False`. Modul tidak pernah mengaktifkannya otomatis. |
| Paket migrasi | `_namlah_migration_packages()` / `_namlah_migration_preview()` menyajikan template **M0–M3** (pemetaan akun, alih modal/laba, alih liabilitas, tutup buku Institute → buka Koperasi/Yayasan) beserta saldo akun terkait. Status selalu `template`; tidak ada jurnal yang dibuat otomatis. |
| Cron | `cron_tutup_bulan_namlah` (id 41, bulanan) dibuat **nonaktif** menunggu jadwal & alur approval owner. |

Verifikasi produksi (via `scripts/qa/accounting_f4_check.py`, rollback):

- 24/24 pemeriksaan lolos: rentang bulan benar; preview koloni 1
  (pendapatan Rp 750.000, beban Rp 150.000, laba Rp 600.000) dan koloni 2
  (Rp 200.000) terpisah; close bulan membuat 2 jurnal seimbang & posted,
  analytic terisi, run kedua 0; saldo 3300 koloni 1 = Rp 600.000 kredit;
  tutup Desember menghasilkan jurnal tahunan 3300 → 3200.
- PPN: `namlah.ppn_activation_date` terbaca, `_namlah_ppn_active()` False di
  2026 dan True di 2027-01-01, akun 1145/2195 masih nonaktif.
- Migrasi: paket M0–M3 terbaca, semua `status=template`, preview M0
  mengembalikan saldo 3100, dan **tidak menambah jurnal**.
- Regresi: QA F3 23/23 lolos; QA Beranda 15 role lolos dengan kontrak seksi
  tidak berubah; HTTP smoke `/app/` **200**, `/api/odoo/health` **200**,
  notifikasi dan `/api/beranda/pnl` anonim **401**.
- Setelah rollback: `account.move` = 0, tidak ada kunci `TUTUP-*`, tidak ada
  partner/analytic QA yang tertinggal.

Yang masih menunggu keputusan owner: (1) mengaktifkan cron rekap F2 & cron
tutup buku F4; (2) eksekusi paket migrasi M0–M3 setelah legal readiness;
(3) aktivasi PPN 1 Jan 2027. Semua sengaja dibiarkan nonaktif/default.

---

## 14. Integrasi Accounting OCA (26 Nov 2026)

`namlah_accounting` 20.0.4.4.0 menjadikan **`account_usability`**
(OCA/`account-financial-tools`) sebagai dependency. Modul OCA ini
menyesuaikan hierarki group accounting komuniti:

- `account.group_account_manager` kini meng-imply `group_account_user`
  (yang mencakup `group_account_basic` + `group_account_readonly`).
- Menu inti **Accounting** (`account.menu_finance`), Journal Entries,
  Review, dan Chart of Accounts menjadi terlihat bagi administrator
  tanpa modul Enterprise `account_accountant`.

Pencatatan Namlah tidak diubah: SO dan invoice trip tetap dibuat lewat
`sale.order` dan `account.move` inti (jurnal `INV`, company 1, analytic
koloni), sehingga otomatis ikut ke laporan/menu OCA. Tidak ada model
atau field baru yang diperkenalkan oleh integrasi ini.

Verifikasi produksi setelah install:

- `account_usability` = `installed` 20.0.1.0.0.
- Admin `uid=2` memiliki `group_account_invoice`, `group_account_basic`,
  `group_account_readonly`, dan `group_account_user`.
- Menu Accounting, Journal Entries, dan Chart of Accounts terlihat.
- Uji trip ojek: SO `S00075` confirmed, invoice `INV/2026/00001` `posted`,
  jurnal `INV`, akun pendapatan `4130`, analytic terisi, dan invoice
  terlihat oleh admin. Record uji lalu dihapus.

