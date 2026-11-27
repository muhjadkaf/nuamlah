# Namlah Odoo 20 Community (Lokal) + Suite Modul `namlah_*`

Instansi Odoo **20.0-20261111 Community** (self-host) dengan suite modul kustom untuk
adopsi sistem Namlah/Lokalmart — menggantikan provisioning manual lewat
`scripts/provision-*.mjs` + Odoo Studio di instance SaaS (`edu-lokalmart.odoo.com`).
Panduan instalasi Linux/self-host (satu-satunya panduan instalasi aktif):
**`../Docs/DEPLOY-LINUX-SELFHOST.md`** (prasyarat, venv, `odoo.conf`, systemd,
proxy/TLS, health check, backup). `PILOT-LOCAL-VERCEL.md` adalah catatan historis
pilot lama — proxy Vercel sudah dipensiunkan (`../Docs/API-BASE-URL.md`).

> **Sumber versi:** `__manifest__.py` tiap modul. Tabel lengkap 41 modul ada di
> **`../Docs/VERSIONS.md`** (turunan manifest, tanggal generasi tercantum); README
> ini sengaja **tidak** memuat angka versi bebas. Dari 41 modul, hanya 13 yang
> punya README per-modul — pola/templatnya ada di
> `../Docs/MODULE-README-TEMPLATE.md`.
> **Status:** `terpasang & terverifikasi di uji lokal` hanya untuk tujuh modul
> dalam cakupan tes Wave 1–3 pada DB uji `nml` (72 tes, 0 failed/0 error); sisanya
> `belum diverifikasi di sesi ini`. Ini bukan klaim produksi — lihat
> `../Docs/PRODUCTION-CUTOVER.md` dan checklist cutover milik owner.
> Catatan kompatibilitas API: `../Docs/ODOO20-API-NOTES.md`.

## Suite modul (urutan dependensi)

| Modul | Isi | Status |
|---|---|---|
| `namlah_core` | Semua field `x_namlah_*` (partner/users/project/task/type/milestone/sale/move/move.line) + 9 model custom `x_namlah.*` + koin `x_tawaran` (`jual`/`gratis`/`pinjam`), `x_pinjam_deposit` (0 = tanpa biaya) & `x_pinjam_due_date` di submission barang bekas + ACL `base.group_user` + menu *Namlah Koloni* | belum diverifikasi di sesi ini |
| `namlah_security` | Kategori *Namlah*, privilege *Namlah Koloni*, 8 grup peran (Member, Surveyor, Kurir, Kasir, UMKM, Koperasi, Ratu Semut, Admin Namlah; semua imply portal) + `ir.access` (portal `r`/`cru`, Ratu `cru`, Admin `crud` pada model custom) | terpasang & terverifikasi di uji lokal |
| `namlah_views` | View inheritance native **non-Project**: page **Namlah** di form Partner/Users/Order/Journal + domain `user_ids` → `x_namlah_is_assignable` + kolom koloni di list task. View Project sudah pindah ke `namlah_project` sejak Fase 3 | belum diverifikasi di sesi ini |
| `namlah_project` | **Pemilik domain `project.*` Namlah (ADR-001, Fase 0–4 selesai 25 Nov 2026)**: schema field `x_namlah_*`/`x_lokal_wilayah_code`, inherit view form/list/kanban, record rule multi-company, **guard server-side** (task tak bisa masuk stage `fold` terminal selama `proof_status='required'`), field computed `x_namlah_needs_validation`, menu **Misi Namlah**, **Service API `namlah_*` + hook event misi**. Baca `namlah_project/README.md` + `../Docs/ARSITEKTUR-NAMLAH-PROJECT.md` sebelum mengubah modul Project | belum diverifikasi di sesi ini |
| `namlah_hr` | `hr.department.x_namlah_koloni_code`, `hr.employee.x_namlah_semut_id/x_namlah_role_code/x_namlah_koloni_code` + tampilan form/list HR | belum diverifikasi di sesi ini |
| `namlah_api` | **Fase 1+2 sebagian full rewrite Odoo-only**: API gateway JSON langsung di Odoo — `auth/*` (login·session·logout·identity·pin·change-password·sapaan), `semut/verify`, `driver/jobs`, `tasks/<id>/status|proof`, `koloni/kanban`, `cashier/orders` (idempotent), `partners/search|surveyors|locations`, `orders/mine`, `/api/odoo/health`, dan (baru) `kurasi/*` untuk ratu. Kontrak JSON identik dengan `namlah-superapp/app/api/*`. Lihat `NAMLAH_ODOO_ONLY_ROADMAP.md` | terpasang & terverifikasi di uji lokal |
| `namlah_whatsapp` | **Konektor Meta WhatsApp Cloud API (resmi)**: notifikasi otomatis status pesanan (sent→sale→done→cancel) + aktivitas task (assignee baru, stage fold/selesai), tombol **Kirim WA** di sale.order & **Kabari WA** di task, log `x_namlah.whatsapp.message` (menu *Namlah Koloni ▸ WhatsApp Log*), pengaturan di *General Settings ▸ WhatsApp Namlah* (dry-run default, cakupan all/opt-in, template opsional). Detail: `namlah_whatsapp/README.md` | terpasang & terverifikasi di uji lokal |
| `namlah_catalog` | **Fase (a)–(d) kurasi katalog**: usulan produk/jasa → task kurasi **per koloni** (project auto-create `Kurasi Katalog — <koloni>`, stage Diusulkan → Validasi Ratu → Terbit/Ditolak) + tombol **Terbitkan Master** (buat/link `product.product` otomatis dari submission) + tombol **Tolak Usulan**; menu **Kurasi Katalog** (lintaskoloni, untuk Institute); **aliansi Ratu** dua-arah + dicabut via tombol *Cabut Aliansi* (status `revoked`); **lokasi virtual & titipan** (tombol *Buat Lokasi Titipan* di partner: `Namlah Virtual ▸ Virtual — <koloni> ▸ Titipan — <Partner>` + `Dalam Kurir`); **moderasi kategori** (`x_namlah_status` pending/approved + tombol *Setujui Kategori*); **6 jasa template** (Kurir Paket/Makanan, Pijat, Antar Jemput, Jastip, Perbaikan Rumah) di kategori *Jasa Koloni*; gudang pilot di-seed (`TDC01`, `UJT01`, `PTLKB`). Detail: `namlah_catalog/README.md` | terpasang & terverifikasi di uji lokal |

| `namlah_cctv` | **CCTV kios koloni**: model `x_namlah.cctv.site/.camera` + backend (Namlah Koloni → CCTV Kios) + website **Namlah IoT** (`iot.lokal.or.id`, `/iot`, `/iot/site/<id>`, login wajib, portal hanya koloni sendiri) | belum diverifikasi di sesi ini |
| `namlah_ebook` | **Pustaka digital**: ebook (PDF/EPUB attachment) + kategori + progres baca; backend (Namlah Koloni → Pustaka (Ebook)) + website **Namlah Pustaka** (`pustaka.lokal.or.id`, `/pustaka`, `/pustaka/baca/<id>`, publik boleh baca buku `public`, `member` wajib login) | belum diverifikasi di sesi ini |
| `arabiyyun_web` | **Web app publik belajar bahasa Arab** (3 jenjang · 6 mata pelajaran · 24 pelajaran + kuis, tanpa login): website **Arabiyyun** (`arabiyyun.lokal.or.id`, `/arabiyyun-app` + controller statis `/arabiyyun/*` host-gated). Kode app di repo terpisah `muhjadkaf/arabiyyun` (Flutter web). Deploy: `../Docs/DEPLOY-ARABIYYUN.md` | belum diverifikasi di sesi ini |
| `namlah_qr` | **Manajemen & Engineering QR Code**: QR unik `/q/<kode>` + landing publik bertema Namlah; API `/api/qr*` (hanya Admin Institute, 403 untuk role lain); kategori QR; tile "QR Namlah" di beranda web app `/app/` (batch export PNG/PDF, 12 stiker/halaman + label di bawah QR yang diatur admin). Detail: `../Docs/QR-NAMLAH.md` | belum diverifikasi di sesi ini |
| `namlah_qr_trace` | **Serialisasi & pelacakan produk Namlah**: serial per unit `NAM-<pabrik>-<YYMM>-<seq>`, kardus manifest, ledger perpindahan (append-only), expiry/batch control, endpoint `/api/trace/*` (Admin Institute) + publik `/trace/<serial>`; tile **Tracing Namlah** di beranda web app. Detail: `../Docs/QR-TRACE.md` | belum diverifikasi di sesi ini |
| `namlah_pinjam` | **Mesin transaksi barang pinjaman & mainan gratis koloni** (pintu masuk: menu *Barang Bekas* + koin `jual`/`gratis`/`pinjam` di submission): 1 transaksi = 1 `project.task` di project `Pinjam — <koloni>` (stage Diajukan→Dipinjam→Menunggu Kembali→Selesai) + `mail.activity` bukti foto & follow-up; stok virtual per koloni + `stock.move`; QR per unit & ledger ambil/kembali; Semut-ID + aliansi `approved`, jaminan/biaya + batas waktu dari submission, kuota; API `/api/pinjam/*`. Form mobile *Barang Bekas* punya dropdown koin, jaminan (0 = tanpa biaya) & date picker kembali. Detail: `namlah_pinjam/README.md` | terpasang & terverifikasi di uji lokal |


### Modul lain yang tercantum di manifest

Tabel di atas bukan daftar lengkap. Berikut **27 modul berikutnya** supaya README ini
mencakup seluruh 41 manifest; versi & tanggal generasi tetap di
`../Docs/VERSIONS.md`.

| Modul | Isi singkat | Status |
|---|---|---|
| `lokalmart_company` | Struktur company/wilayah, koloni & PIC LokalMart | belum diverifikasi di sesi ini |
| `lokalmart_web` | Website customer portal LokalMart (`mart.lokal.or.id`) | belum diverifikasi di sesi ini |
| `namlah_accounting` | CoA, analytic koloni, rekap kasir & penutupan buku | belum diverifikasi di sesi ini |
| `namlah_angkot` | Peta jalur angkot Jember ber-branding Namlah | belum diverifikasi di sesi ini |
| `namlah_discuss` | Komunitas di atas Odoo Discuss (channel koloni, Kabar, forum, CS) | belum diverifikasi di sesi ini |
| `namlah_email` | Fondasi OTP email (verifikasi, lupa PIN/password) | belum diverifikasi di sesi ini |
| `namlah_email_theme` | Layout email Odoo bertema Namlah | belum diverifikasi di sesi ini |
| `namlah_jastip` | Belanja toko eksternal oleh kurir (Fase 0–2) | terpasang & terverifikasi di uji lokal |
| `namlah_lokalmart_accounting` | Template CoA lokal + overlay namlah & taxonomy pasca-reset | belum diverifikasi di sesi ini |
| `namlah_portal` | Beranda koloni & navigasi per role di portal | belum diverifikasi di sesi ini |
| `namlah_portal_auth` | Login PIN untuk portal | belum diverifikasi di sesi ini |
| `namlah_portal_driver` | Portal pengemudi: job koloni, ambil & selesaikan job | belum diverifikasi di sesi ini |
| `namlah_portal_kasir` | Portal kasir posko: transaksi, struk & notifikasi | belum diverifikasi di sesi ini |
| `namlah_portal_komunitas` | Kabar koloni, direktori anggota & pesan | belum diverifikasi di sesi ini |
| `namlah_portal_member` | Katalog koloni & detail produk untuk member | belum diverifikasi di sesi ini |
| `namlah_portal_ratu` | Dashboard Ratu/Admin, validasi foto & antrean tugas | belum diverifikasi di sesi ini |
| `namlah_portal_umkm` | Etalase & produk Toko UMKM | belum diverifikasi di sesi ini |
| `namlah_subscription` | Status langganan Namlah | belum diverifikasi di sesi ini |
| `namlah_telegram` | Bot Telegram: notifikasi, OTP & pemulihan akun | terpasang & terverifikasi di uji lokal |
| `namlah_theme` | Tema backend Odoo & Home View Namlah | belum diverifikasi di sesi ini |
| `namlah_violin_elearning` | Kursus biola berbasis `website_slides` | belum diverifikasi di sesi ini |
| `namlah_wallet` | E-wallet pribadi & top-up via kasir/agen | belum diverifikasi di sesi ini |
| `namlah_web` | Superapp Flutter web same-origin di `/app/` | belum diverifikasi di sesi ini |
| `namlah_web_backend` | Webapp Ratu koloni di `/web` (scope `res.company`) | belum diverifikasi di sesi ini |
| `namlah_website` | Website publik Lokalmart ber-brand Namlah | belum diverifikasi di sesi ini |
| `pandu_abi_prokercab` | Program kerja cabang Pandu ABI sebagai koloni/aktivitas | belum diverifikasi di sesi ini |
| `semut_academy_bridge` | Jembatan Semut Academy → eLearning (karma & badge) | belum diverifikasi di sesi ini |

## Pemetaan dengan provisioning SaaS (`namlah-superapp/scripts/`)

| Skrip SaaS | Digantikan oleh |
|---|---|
| `provision-odoo.mjs` | `namlah_core` |
| `provision-odoo-security.mjs` | `namlah_security` (grup+ACL). Record rule koloni-scope **sengaja tidak** dipasang — lihat catatan desain di bawah |
| `provision-namlah-views.mjs` | `namlah_views` (page Namlah di form native — bukan shadow view) |
| `provision-task-assign.mjs` | `namlah_core` (field + domain) + `namlah_views` (tampilan + domain `user_ids`). Backfill flag = data, tetap skrip pilot |
| `provision-product-gallery-review.mjs` / `provision-product-submissions.mjs` | `namlah_core` + `namlah_security` |
| `provision-umkm-fields.mjs` | `namlah_core` |
| `provision-social-features.mjs` | `namlah_core` + `namlah_security` (chat & comment) |
| `provision-colony-network.mjs` | `namlah_core` + `namlah_security` (koloni.link, mega.catalog.pick) |
| `provision-driver-jobs.mjs` | field driver di `namlah_core`; project/stage/seed = tetap skrip |
| `provision-employee-department.mjs` | field di `namlah_hr`; pembuatan departemen/karyawan = tetap skrip |
| `provision-agen-kasir.mjs` / `provision-ratu-mega.mjs` / `provision-pilot-koloni.mjs` / `provision-koloni-kota.mjs` / `provision-departemen-kota.mjs` | data/seed pilot, tetap skrip |
| `provision-forum-spaces.mjs` | butuh `website_forum`; forum = data, tetap skrip |

**Catatan desain `namlah_security`:** di Odoo 20, baris `ir.access` dengan grup = *memberikan*
akses (OR), bukan membatasi (AND). Memberikan portal ACL ke model bisnis (`sale.order` dst.)
akan melebarkan baca portal lintas koloni — jadi sengaja tidak dipasang. Pembatasan antar koloni
tetap di layer Superapp (service account + domain), sama seperti SaaS. Portal hanya diberi akses
ke model custom, dan untuk chat/comment dibatasi domain "percakapan/koloni sendiri".
Backfill `res.users.x_namlah_is_assignable` di SaaS didefinisikan sebagai data, bukan schema.

## Cara menjalankan

Semua path dan nilai di bawah adalah placeholder; isi sesuai host deploy seperti
di `../Docs/DEPLOY-LINUX-SELFHOST.md`.

```bash
# start server (atau: sudo systemctl start odoo)
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path>

# stop: systemctl stop odoo, atau Ctrl+C bila dijalankan foreground

# update suite setelah edit data XML/CSV/aset modul
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path> -d <nama_db> \
  -u namlah_core,namlah_security,namlah_views,namlah_hr --stop-after-init

# install modul baru
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path> -d <nama_db> \
  -i namlah_views --stop-after-init

# Catatan: perubahan kode Python (controllers/model) cukup dengan RESTART service
# (Python dimuat ulang setiap boot). `-u <modul>` hanya dibutuhkan jika ada perubahan
# data XML/CSV/aset modul.
```

## Verifikasi

Jalankan dari checkout (lihat `../Docs/DEPLOY-LINUX-SELFHOST.md` untuk `<workspace>`
dan environment Node):

```bash
cd <workspace>/namlah-odoo-addons
node verify_local_odoo.cjs
```

Catatan historis hasil verifikasi: semua 18 model & field OK; 6 modul installed; 8 grup
Namlah; 14/14 view terdaftar; XML-RPC create/read/unlink `x_namlah.membership` OK;
guard stage lipat OK.

Uji Phase 1 API (Odoo-only, setelah seed pilot kurir):

```bash
node seed_driver_pilot.cjs   # data uji idempoten
curl -c cookies.txt -X POST -H "Content-Type: application/json" \
  -d '{"login":"<user_uji>","password":"<dari secret store>"}' \
  http://127.0.0.1:8069/api/auth/login
curl -b cookies.txt http://127.0.0.1:8069/api/driver/jobs
```

`cookies.txt` dan artefak uji lokal lain sudah diabaikan oleh `.gitignore`.

## Konfigurasi & variabel lingkungan

Semua nilai diisi dari secret store / environment file pada host deploy;
**jangan menulis nilai asli di repo atau dokumen**. Lokasi dan contoh konfigurasi
ada di `../Docs/DEPLOY-LINUX-SELFHOST.md`.

| Hal | Nama variabel lingkungan / placeholder |
|---|---|
| URL instance | `ODOO_URL` (mis. `http://127.0.0.1:8069`) |
| Database | `ODOO_DB` (`<nama_db>`, PostgreSQL 17) |
| User Odoo | `ODOO_USERNAME` (`<user_lokal>`) |
| Password user Odoo | `ODOO_PASSWORD` (`<dari secret store>`) |
| Master password DB manager | `ODOO_MASTER_PASSWORD` (`<dari secret store>`) |
| User/role PostgreSQL | `PGUSER` (`<db_user>`) |
| Password PostgreSQL | `PGPASSWORD` (`<dari secret store>`) |
| Path config Odoo | `ODOO_CONF_PATH` (`<config_path>`, mode `640`, diabaikan git) |
| Path log Odoo | `ODOO_LOG_PATH` (`<log_path>`) |
| Direktori source Odoo | `ODOO_SRC_DIR` (`<odoo_src>`) |
| Direktori venv Python | `ODOO_VENV_DIR` (`<venv_dir>`) |
| Akses publik | dikelola di layer tunnel/host; kredensialnya tidak dicatat di sini |

## OCA addons (`<oca_addons_dir>`)

Repo OCA (branch **20.0**, shallow clone) ditambahkan ke `addons_path` di
`odoo.conf` (backup: `odoo.conf.bak-*`): `mis-builder`, `account-financial-tools`,
`account-invoicing`, `account-reconcile`, `bank-statement-import`, `l10n-indonesia`.
Repo kosong (belum di-port ke 20.0) otomatis di-skip Odoo.

**Kondisi OCA untuk Odoo 20 (per Nov 2026):** mayoritas modul akuntansi belum
di-port. Tabel berikut adalah catatan historis pemasangan di DB lokal, **bukan**
bagian dari 41 modul Namlah dan tidak diverifikasi ulang pada sesi Wave 1–3;
status produksinya tetap mengikuti checklist cutover milik owner. Versi modul OCA
dibaca dari manifest masing-masing di `<oca_addons_dir>`, bukan dari README ini.

Yang termuat & terpasang:

| Modul | Fungsi | Status |
|---|---|---|
| `account_usability` | Menu hilang yang sering dibutuhkan + opsi Saxon Accounting (COGS saat invoice) | ✅ installed |
| `account_move_line_tax_editable` | Edit pajak di baris jurnal yang belum posted | ✅ installed |
| `account_invoice_triple_discount` | Diskon tiga tingkat di baris invoice/bill | ✅ installed |
| `mis_builder` | MIS Builder (laporan keuangan custom) | ❌ belum installable di 20.0 (manifest `installable: False`) |

Modul lain (account_financial_report / financial-reporting, bank-statement-import,
l10n-indonesia, tax balance, dll.) **branch 20.0 masih kosong** — tunggu port OCA,
lalu `git -C <repo> pull` dan `-i <modul>`. `mis_builder` juga butuh dependency
`OCA/reporting-engine` (`report_xlsx`) dan `OCA/server-ux` (`date_range`) yang belum
ditambahkan — clone bila sudah siap di-port.

## Mengarahkan klien ke Odoo lokal (opsional, dev)

> Catatan historis (superseded 26 Nov 2026): referensi proyek `namlah-superapp`
> dan proxy Vercel berasal dari pilot lama. Struktur aktif:
> `apps/namlah_app` + `packages/namlah_shared`; base URL menurut
> `../Docs/API-BASE-URL.md`.

Di file environment lokal pengembangan (hanya untuk `npm run dev`; **jangan
di-commit**, pola `.env.*` ada di `.gitignore`):

```
ODOO_URL=http://127.0.0.1:8069
ODOO_DB=<nama_db>
ODOO_USERNAME=<user_lokal>
ODOO_PASSWORD=<dari secret store>
```

Isi placeholder dari secret store; jangan commit file ini (pola `.env.*` sudah
ada di `.gitignore`).

Instance lokal **belum berisi data** (user portal, koloni, produk) — seed/migrasi lewat skrip
`scripts/*.mjs` yang sudah ada di superapp (jalankan dengan env lokal, bukan produksi), atau
pindah data dari `edu-lokalmart.odoo.com`.

## Kebutuhan server lokal

Install ± 2 GB; database + filestore tumbuh sesuai pemakaian. Siapkan minimal 5–8 GB
kosong dan cek kapasitas disk sebelum impor data besar.

## Belum / tidak termasuk

- `wkhtmltopdf` (PDF report) — opsional, belum dipasang.
- `rl-renderPM` — dilewati (tidak ada wheel Windows).
- Record rule koloni-scope (`ir.access` restriction) — sengaja tidak dipasang; lihat catatan desain.
- Data pilot (koloni, user portal, produk, HR) — tetap lewat skrip pilot.
- Auto-start service — gunakan unit systemd pada `../Docs/DEPLOY-LINUX-SELFHOST.md`.
