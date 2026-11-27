# Review Kondisi Workspace Lokalmart / Namlah

> ⚠️ **SUPERSEDED — 26 Nov 2026 (narasi struktur & kredensial).** Dokumen ini adalah
> review historis commit `3356472` (14 Nov 2026): menyebut 5 app, submodule
> `namlah-mobile`, `--recurse-submodules`, git-dependency privat, dan kredensial
> pilot lama. Nilai kredensial sudah diredaksi. **Pengganti:** `README.md` di root
> repo (struktur konsolidasi), `Spesifikasi-Namlah-Yayasan.md` (keputusan produk),
> `API-SESSION-TENANT.md` (sesi/tenant), dan `DEPLOY-LINUX-SELFHOST.md` (setup).
> Riwayat temuan tetap dipertahankan sebagai arsip.

- **Repo:** `github.com/muhjadkaf/lokalmart` (privat)
- **Commit yang direview:** `3356472` — "Snapshot Lokalmart/Namlah - repository privat" (14 Nov 2026)
- **Tanggal review & tindak lanjut:** 14 Nov 2026

## Ringkasan eksekutif

Repo ini adalah **snapshot arsip kondisi terkini** (satu commit squash, tanpa branch strategy/tag/release), bukan repo produksi dengan riwayat. Isinya: **backend Odoo 20** (`namlah-odoo-addons`, 341 file) + **5 aplikasi Flutter** (mobile, customer, driver, agen, umkm) + tooling quotation + skrip impor/backfill sekali pakai. Working tree bersih; ~2,35 MiB pack; 678 file ter-track.

Secara mekanis repo rapi (gitignore baik, tidak ada blob raksasa / `.env` / keystore ter-track), tapi secara struktur ia pilot satu-commit: duplikasi antar-app, endpoint tidak konsisten, beberapa artefak dan kredensial pilot tertinggal — sebagian besar sudah ditindaklanjuti (lihat bagian Tindak lanjut).

## Hal yang sudah baik

- `.gitignore` rapi: `node_modules/`, `build/`, `.env*`, `*.key`, `*.jks`, `*.keystore`, artefak impor (`import_*.json`, `backfill_report.json`, `dryrun*.txt`), log — tidak ada yang ter-track. 0 file `__pycache__`/`node_modules` di git, 0 file >1 MB.
- Tidak ada `.env`, keystore Android, atau kredensial produksi asli yang ter-commit. `namlah-mobile/keystore.properties` & `upload-keystore.jks` ada di disk tapi tidak ter-track.
- README `namlah-mobile`, `namlah-driver`, dan `namlah-odoo-addons` informatif; status proyek (pilot selesai, cutover belum) terdokumentasi di `NAMLAH_ODOO_ONLY_ROADMAP.md` & `NAMLAH_CUTOVER_CHECKLIST.md`.
- Artefak besar lokal (APK 60 MB di `namlah-apk/`, dump ~19 MB, folder build 2+ GB) tidak ikut ter-commit.

## Masalah yang ditemukan

### Keamanan
1. **`namlah-odoo-addons/xmlrpc/tmp/server.key.org` — private key self-signed ter-track** (`*.key` ter-ignore, ekstensi `.org` lolos). Seluruh folder `xmlrpc/` adalah vendored duplicate `node_modules/xmlrpc` v1.3.2 + `.idea/` + sertifikat tmp.
2. **Kredensial pilot hardcoded di skrip ter-track** (nilai sengaja **diredaksi** di dokumen ini): `seed_*_pilot.cjs/.py`, `verify_*.cjs`, skrip Python, dan `scripts/one-off/*.cjs` memuat kata sandi/uji bawaannya. Semua kini baca dari env var (lihat Tindak lanjut). Kredensial lama **harus dianggap bocor** dan sudah dirotasi; jangan menuliskan nilainya kembali di mana pun.
3. **`namlah-umkm/pubspec.yaml.bak`** ter-track (file backup nyasar).

### Struktur & hygiene
4. Root penuh file kerja sekali pakai (`import_lokalmart.cjs`, `backfill_*.cjs`, `fix_categories.cjs`, `restore_catalog.cjs`, `retry_failed.cjs`, `probe-odoo.js`, `raw_categories.txt`) — kini dipindah ke `scripts/one-off/` dengan README.
5. `xmlrpc/` vendored — kini dihapus dari tracking dan disk.
6. `Docs/` kosong — kini diisi (indeks, review, API base URL, status cutover).
7. ~~namlah-mobile punya `.git` sendiri (tanpa remote)~~ — **diselesaikan**: `namlah-mobile` kini git **submodule** ke remote terpisah `muhjadkaf/namlah-mobile` (private, branch `main`, pin `e5caffd`). Riwayat pengembangan mobile ada di GitHub; root repo hanya menyimpan gitlink. Clone dengan `--recurse-submodules`.
8. `namlah-apk/` (APK 60 MB) tidak ter-track — sebaiknya di-publish via GitHub Releases (belum dilakukan; menunggu go-ahead).
9. `blockchain.html` (materi edukasi tidak terkait) — dipindah ke `Docs/blockchain.html`.

### Konsistensi & duplikasi kode
10. Lima app Flutter fork-copy: `api_client.dart`, `theme.dart`, `auth_gate.dart`, `login_screen.dart`, helper `rupiah()`, `data_image.dart` (agen—umkm identik). Kini ada `namlah_shared` (repo terpisah `github.com/muhjadkaf/namlah-shared`, `v0.2.0`) dipakai semua app; migrasi penuh (api_client/theme/auth) butuh task terpisah.
11. **Backend host tidak konsisten**: customer → `namlah.lokal.or.id` (Odoo langsung), empat app lain → `namlah-lokalmart.vercel.app` (proxy Vercel). Kemungkinan disengaja (proxy), belum disatukan — didokumentasikan di `API-BASE-URL.md`, menunggu keputusan owner.
12. Dependency drift: Dart `^3.9.0` (mobile) vs `^3.13.7` (lainnya); `flutter_secure_storage` v11 vs v9 vs tidak ada; `flutter_lints` v5 vs v6.
13. README default Flutter template di customer/agen/umkm; README mobile basi (0.2.0+2 vs pubspec 0.3.1+4) — kini diperbaiki.

### Dokumentasi & proses
14. Doc drift di odoo-addons (tabel README berhenti di `namlah_catalog`) — belum disentuh.
15. CI tidak ada; test minimal (masing-masing app 1 file test, Odoo hanya 3 modul bertest) — kini ada workflow CI (analyze/test Flutter + compile/manifest check Odoo).
16. Cutover checklist belum dieksekusi — **pilot feature-complete, bukan produksi**; lihat `PRODUCTION-CUTOVER.md`.

## Tindak lanjut yang sudah dilakukan (14 Nov 2026)

**P0**
- `namlah-odoo-addons/xmlrpc/` dihapus dari tracking & disk (private key `server.key.org` ikut terhapus dari index; riwayat commit lama masih memuatnya).
- `namlah-umkm/pubspec.yaml.bak` dihapus.
- **Semua** skrip `.cjs`/`.py` (25 file) kini membaca kredensial dari env var fail-fast: `ODOO_URL`, `ODOO_DB`, `ODOO_USERNAME`, `ODOO_PASSWORD`, dan `NAMLAH_PILOT_{KURIR,KASIR,MEMBER,RATU,SURVEYOR}_PASSWORD`, `NAMLAH_SMOKE_PASSWORD`, `NAMLAH_PILOT_MEMBER_PIN`. Tidak ada lagi literal kredensial pilot sebagai password; baris yang mencetak password dihapus. `node --check` 21/21 OK; `python -m py_compile` 4/4 OK.
- `.gitignore`: `xmlrpc/` (bukan hanya `tmp/`), `*.bak`, `*.key.*`.

**P1**
- Skrip impor/backfill root → `scripts/one-off/` (path `__dirname` diperbaiki ke root repo) + `scripts/one-off/README.md`.
- `blockchain.html` → `Docs/blockchain.html`.
- README asli ditulis untuk `namlah-customer`, `namlah-agen`, `namlah-umkm`; `namlah-mobile/README.md` dikoreksi (versi 0.3.1+4, host `namlah.lokal.or.id`).
- API base URL: **didokumentasikan** di `Docs/API-BASE-URL.md`, sengaja belum disatukan (menunggu keputusan owner tentang nasib proxy Vercel).
- `namlah-mobile` dipindah ke repo terpisah (private) + submodule di root (pin `e5caffd`).

**P2**
- `namlah_shared` dibuat, lalu di-extract ke repo terpisah `github.com/muhjadkaf/namlah-shared` (private, `v0.3.2`). Isi: `rupiah()`, `DataImage`, `roleLabel`, `CategoryNode`+`CategoryTreeSheet`, `NamlahMapView` (OSM), rute angkot Jember, `SessionIdentity`, `NamlahApiClientBase` (dio/PersistentCookieJar/checkSession/login/logout). Fase 3: semua app migrasi ke base class; yang divergen (customer, mobile) override.
- `flutter analyze` bersih di semua app (2 info pre-existing yang tidak terkait); `flutter test` lulus: agen 4/4, umkm 3/3, customer 5/5, driver 3/3, mobile 8/8.
- `.github/workflows/ci.yml`: matrix 5 app (pub get → analyze → test) + shared package + compile `__manifest__.py` & syntax check skrip.
- `Docs/` diisi: indeks, review ini, `API-BASE-URL.md`, `PRODUCTION-CUTOVER.md`.
- Cutover checklist: **tidak dieksekusi** — diblokir keputusan/resource owner (domain, hosting, backup, SMTP, monitoring, rotasi secrets).

## Sprint 4 minggu (18 Nov 2026) — Fase A–D + release v0.4.0

- **Fase A (security)**: `/api/partners/locations`, `/api/koloni/kanban`, `/api/odoo/schema-audit`, `/api/activity`, `/api/activity/koloni` sekarang memerlukan sesi (401 bila anonim); PIN brute-force dibatasi 5 percobaan / 15 menit / `(identifier, IP)`.
- **Fase B (spec publik)**: `github.com/muhjadkaf/namlah-protocol` publik — **draf v0.1**; conformance-suite lokal 20/20.
- **Fase C (deny-by-default `/v0/*`)**: `namlah_route()` dekorator + `scripts/check_deny_by_default.py` + job `deny-by-default` di CI — setiap route `/v0` wajib menyebutkan `peran=`.
- **Fase D (event log opt-in)**: `x_namlah.event` (append-only, ULID, `kunci_idempoten` unique per aktor). `namlah_project` menerbitkan event `misi.dibuat`, `misi.diambil`, `misi.selesai`. Belum terhubung ke WA/Telegram (butuh modul-upgrade Odoo manual).
- **App APK `namlah-v0.4.0-release.apk`**: cukup UI, seluruh akses Odoo via `namlah-shared v0.4.4`.
- Submodule `namlah-mobile` di-release tag `v0.4.0` (draft release).

## Keputusan yang masih menunggu owner

2. **Topologi backend**: apakah proxy `namlah-lokalmart.vercel.app` dipensiunkan (semua app → `namlah.lokal.or.id`)?
3. **Riwayat git & private key**: `server.key.org` masih ada di commit `3356472`. Mau rewrite history (amend + force-push) atau cukup rotasi/abaikan karena self-signed test cert?
4. ~~GitHub Release + tag~~ — **disiapkan**: tag + draft release `v0.3.1` di repo `namlah-mobile` (belum publik sampai Anda klik Publish).
5. **Commit & push** — P0–P2 sudah di-commit lokal di root repo; push `main` menunggu persetujuan Anda.
6. ~~**Migrasi namlah-mobile**~~ — **selesai sebagian**: mobile sudah git-dep ke `namlah-shared` (roleLabel/kategori/peta); sisa: migrasi `rupiah.format()` -> `rupiah()` (masih `NumberFormat` di theme.dart mobile).
7. **Cutover produksi** — lihat `PRODUCTION-CUTOVER.md`.
