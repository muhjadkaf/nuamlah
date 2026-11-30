# IMPLEMENTASI — Namlah Akademi (runbook QA)

> Disusun 27 Nov 2026 oleh agen `qa`. Berlaku untuk checkout utama
> `/home/mintbag/Desktop/NUAMLAH`. Bahasa: Indonesia; tanpa karakter CJK.
>
> Dokumen ini adalah **runbook operasional**. Kontrak teknis ada di
> [`IMPLEMENTASI-KONTRAK.md`](IMPLEMENTASI-KONTRAK.md), aturan validasi di
> [`VALIDASI-QA.md`](VALIDASI-QA.md), dan urutan fase di
> [`RENCANA-AKADEMI-LOKAL.md`](RENCANA-AKADEMI-LOKAL.md) §5.1 / §5.4.
>
> **Publish produksi tetap terkunci:** `namlah.akademi.publish_enabled=False`
> sampai reviewer guru **dan** admin Odoo menandatangani. Gate teknis hijau
> bukanlah izin publish. Semua konten awalnya `draft`.

---

## 1. Kepemilikan dan batas suntingan

| Pemilik | File yang disentuh agen `qa` |
| --- | --- |
| `qa` | `scripts/qa/check_akademi_static.py`, `namlah-odoo-addons/verify_semut_academy_bridge.cjs`, `Docs/akademi/IMPLEMENTASI.md` (file ini) |
| Koordinator | `scripts/api_route_inventory.json`, `__manifest__.py` kerangka, `Docs/VERSIONS.md`; **riwayat:** dulu ada salinan mirror `namlah-work` (sudah dihapus 28 Nov 2026) |
| `bridge` | `namlah-odoo-addons/semut_academy_bridge/**` |
| `models` / `api` / `ui` / `gate` / `content` | `namlah-odoo-addons/akademi_core/**`, `content/**` sesuai kontrak |

Aturan keras:

* **Jangan menyunting source ebook milik user** (`namlah_ebook/**`,
  `naskah/**`, `toko-alkaf/**`, `odoo-data/**`). Perbaikan inventory ebook
  menjadi tanggung jawab koordinator.
* **Jangan menyunting `scripts/api_route_inventory.json`** dari agen `qa`.
  Koordinator akan regenerate setelah agen `api` dan `ui` selesai.
* **Riwayat:** dulu ada mirror `namlah-work/` dan aturan lamanya adalah jangan
  menyentuhnya selain lewat script tes lokal yang sudah disediakan. Mirror itu
  **sudah dihapus 28 Nov 2026** (commit `24f3c7a`; lihat
  [`../README.md`](../README.md)); aturan lama hanya catatan historis.

---

## 2. Urutan deploy aman (RENCANA §5.1)

1. **Backup & baseline.** Backup DB `nml`, ICP `namlah.semut.synced.*`, dan
   `namlah.semut_academy.token_secret`. Catat baseline `verify_namlah_api.cjs`
   dan `verify_namlah_portal.cjs`. Jangan rotasi secret token. Siapkan rollback
   ICP.
2. **Perbaiki drift bridge.** Pastikan `_icp_set()` memakai fallback
   `set_param` ke `set_str`; uji ulang regresi lama sebelum menambah fitur.
3. **Set dua allowlist (ditambah, bukan ditimpa).** Isi
   `namlah.security.allowed_origins` dan
   `namlah.semut_academy.allowed_origins` dengan
   `https://belajar.lokal.or.id` **dan** `https://akademi.lokal.or.id`.
   Flag `namlah.security.origin_check_enabled` tetap aktif. Uji OPTIONS dua
   origin (204 + `Access-Control-Allow-Origin` persis origin) dan origin asing
   (403).
4. **Upgrade bridge ke `20.0.2.0.0`.** Perubahan: token `uid:exp[:aud]` dengan
   format lama tetap diterima, `client='akademi'`, handler event baru
   (`quiz_answered`, `course_mastered`, `forum_post`), idempotensi `kind:id`,
   lock per uid, rate limit login, dan CORS dari ICP. Kontrak lama harus
   identik: `{ok, karmaAwarded, badgesGranted, totalKarma}`.
5. **Install `akademi_core` `20.0.1.0.0`.** Tambah model/ACL/data/event secara
   aditif; `answer_key_json` server-only; `namlah.akademi.publish_enabled`
   default `False`. Tidak ada field `xp`, `xp_local`, `xpLocal`, `local_xp`,
   atau `score_local`.
6. **Regenerate inventory (koordinator).** Setelah agen `api` dan `ui` selesai,
   koordinator menjalankan `python3 scripts/check_deny_by_default.py
   --write-inventory` lalu meninjau diff. Agen `qa` tidak mengubah file
   inventory.
7. **Jalankan gate** sesuai §3 di bawah. Gate merah = deploy dihentikan.
8. **Tanda tangan publish.** Reviewer guru memverifikasi empat tupel kanonik;
   admin Odoo mengaktifkan flag publish hanya setelah P1–P11 hijau.

Rollback L3 bila bridge regress: aktifkan flag default lama, revert file bridge,
`-u semut_academy_bridge` ke `20.0.1.0.0`, pulihkan backup ICP dan token secret.
Jangan menghapus riwayat `karma.tracking` atau `akademi.attempt`; koreksi
memakai event baru.

---

## 3. Perintah gate kanonik

Jalankan dari root repo:

```bash
python3 scripts/qa/check_akademi_static.py
python3 scripts/check_deny_by_default.py --enforce --check-inventory
python3 scripts/tests/test_guard_deny_by_default.py
bash scripts/tests/run_local_nml_tests.sh
node namlah-odoo-addons/verify_semut_academy_bridge.cjs
```

Untuk regresi lama (dijalankan di mesin dengan Node dan Odoo live):

```bash
node namlah-odoo-addons/verify_namlah_api.cjs
node namlah-odoo-addons/verify_namlah_portal.cjs
```

Untuk verifikasi bridge, siapkan env tanpa menuliskannya ke file:

```bash
export NAMLAH_PILOT_MEMBER_PIN='...'
export NAMLAH_PILOT_MEMBER_PASSWORD='...'
# opsional:
export NAMLAH_BASE_URL='http://127.0.0.1:8069'
export NAMLAH_PILOT_MEMBER_LOGIN='member.pilot@namlah.local'
export NAMLAH_LEGACY_TOKEN='...'   # bila kosong: Q5 token lama di-skip
```

`NAMLAH_LEGACY_TOKEN` tidak wajib; bila tidak diset, script mencetak persis
`SKIP: NAMLAH_LEGACY_TOKEN belum diset` dan tetap menilai check lainnya.

---

## 4. Hasil gate yang benar-benar dijalankan

Dicatat pada 27 Nov 2026 di checkout utama dan (**riwayat**) di salinan mirror
lama `namlah-work` yang **sudah dihapus 28 Nov 2026** (commit `24f3c7a`),
lingkungan Python 3.12.3. **Tidak ada binary `node`**, sehingga gate Node
tidak tereksekusi lokal dan dilaporkan apa adanya.

| Perintah | Hasil nyata | Keterangan |
| --- | --- | --- |
| `python3 scripts/qa/check_akademi_static.py` | **PASS** (exit 0): 13 PASS, 0 FAIL, 0 SKIP | Dijalankan ulang setelah semua agen selesai. Manifest `akademi_core` `20.0.1.0.0` dan bridge `20.0.2.0.0`; 18 + 8 file .py compile; 5 + 2 file .xml parse; `NO-LOCAL-XP` hijau pada kedua modul (kunci wire lama `'xp'` tetap didukung); `answer_key_json` ber-`groups`; ICP publish `False`; tanpa `cors='*'`; enam angka kanonik hadir. (**Riwayat**) Salinan mirror lama `namlah-work`
(sudah dihapus) juga **13 PASS** saat itu. |
| `python3 namlah-odoo-addons/akademi_core/tools/validate_content.py` | **PASS** (exit 0) | `Validasi berhasil: 5 course, 20 chapter, 58 lesson, 58 problem, 560 menit, 4 angka kanonik.` |
| `python3 -m unittest discover -s namlah-odoo-addons/akademi_core/tests -p 'test_content*.py'` | **PASS** (exit 0): 13 test OK | Termasuk total 560 menit, target per course `70/150/80/120/140`, identitas lesson kanonik, dan deteksi duplikat. |
| `python3 scripts/check_deny_by_default.py --enforce --check-inventory --enforce-adr002` | **PASS** (exit 0): 0 violation pada **281 route / 102 file** (checkout utama, 30 Nov 2026). | Inventory diregenerate koordinator dari source aktual. Angka **263 route/98 file** adalah snapshot historis. (**Riwayat**) Salinan mirror lama `namlah-work` (sudah dihapus) dulu: **0 violation pada 275 route / 100 file** karena ebook milik user di mirror berbeda dari checkout utama. Source `namlah_ebook` tidak disunting. |
| `python3 scripts/tests/test_guard_deny_by_default.py` | **PASS** (exit 0): 9 test OK | (**Riwayat**) Dijalankan juga di mirror lama `namlah-work` (sudah dihapus): 9 test OK saat itu. Guard tidak vacuous. |
| `bash /tmp/opencode/run_akademi_odoo_tests.sh` | **PASS** (exit 0): 87 modul termuat; **0 failed, 0 error(s) of 11 tests** | DB uji segar `nml_akademi_test`; DB `nml` / `namlah_local` tidak disentuh. `tests.stats`: `semut_academy_bridge` 11 test, `web` 6 test. Satu `Traceback: badge gagal` di log adalah exception yang sengaja dipicu test retry badge, bukan kegagalan. |
| Seed nyata di `odoo shell -d nml_akademi_test` | **PASS**: 147 objek dibuat; import kedua **0 dibuat / 147 dilewati** | 5 `slide.channel`, 78 `slide.slide`, 58 `akademi.problem`; 0 course dan 0 lesson ber-`website_published=True`; `namlah.akademi.publish_enabled='False'`. Hanya DB uji yang di-commit. |
| `node namlah-odoo-addons/verify_semut_academy_bridge.cjs` | **tidak tereksekusi lokal — binary `node` tidak tersedia** | (**Riwayat**) Skrip Q1–Q9 sudah ditulis dan disalin ke mirror lama `namlah-work` (sudah dihapus); perlu dijalankan pada instance Odoo live. |

Catatan tambahan (bukan gate yang dieksekusi di sini):

* `verify_namlah_api.cjs` sekarang memuat **52 check**, bukan 44. Baseline
  lama **44/44** tetap menjadi patokan regresi historis; angka 52 harus
  dilaporkan apa adanya bila script dijalankan.
* Angka **72/72** berasal dari **72 method test Odoo** (`def test_*`) yang
  terdaftar di addons, bukan dari 72 checker Node. Gate Wave 1–3 itu belum
  dijalankan ulang dalam sesi ini.
* Regresi bridge dan portal memerlukan Odoo + Node live; jangan mengklaim Q1–Q9
  hijau hanya karena `py_compile` dan simulasi stub lulus.

---

## 5. Permintaan lintas batas — status akhir

Semua permintaan sebelumnya sudah diselesaikan oleh koordinator/agen pemilik:

1. `bridge`: variabel lokal `xp` diganti istilah karma; kunci wire lama
   `ev.get('xp')` dipertahankan. `sync()`/`profile()` meneruskan `client` ke
   `_read_token(expected_aud=...)`; token lama tanpa aud tetap diterima.
2. `ui`: `portal_templates.xml` well-formed (`hidden="hidden"`), parse PASS.
3. `content`: kurikulum memuat angka kanonik dan total durasi **560′**;
   agregat **455′** dari dokumen detail tidak dipakai sebagai total.
4. `koordinator`: inventory diregenerate di kedua checkout; `namlah_ebook`
   milik user tidak disunting. Nama grup tag `"Akademi"` dipakai konsisten.
5. `api`: `POST /problems/<id>/hints` ditambahkan; feedback reason-first
   `reason, evidence, correction, result, next`.

Selama harness Odoo 20 ditemukan dan diperbaiki lima inkompatibilitas runtime
yang tidak terlihat oleh gate statis: `res.groups.category_id` → `privilege_id`
 + `res.groups.privilege`; `_sql_constraints` → `models.Constraint`;
 `post_init_hook(env)` (hook diimpor langsung dari `__init__.py`); ICP via
 `set_str` (bukan `<record>` yang menabrak unique key); dan model badge
 `gamification.badge.user`. Tes bridge juga disesuaikan memanggil
 `original_endpoint` karena Odoo 20 membungkus route `http` dengan
 `Response.load()`.

Tidak ada perubahan yang menaikkan publish flag; semua konten tetap draft.

---

## 6. Kriteria hijau sebelum origin akademi aktif

| Gate | Syarat |
| --- | --- |
| Regresi lama | `verify_namlah_api.cjs` hijau untuk 52 check yang ada sekarang; `verify_namlah_portal.cjs` hijau |
| Tes Odoo | 72 method tes Wave 1–3 hijau (`72/72`) |
| Guard | `test_guard_deny_by_default.py` hijau dan `--enforce --check-inventory` hijau setelah inventory diregenerate koordinator |
| Static | `check_akademi_static.py` 0 FAIL; SKIP hanya untuk artefak yang memang belum dibuat |
| Bridge | Q1–Q9 hijau, termasuk preflight dua origin, 403 origin asing, token lama, aud salah, 429 + `Retry-After`, replay idempoten, dan envelope lama |
| Konten | Empat tupel kanonik ditandatangani guru reviewer fisika |
| Publish | `namlah.akademi.publish_enabled=False` sampai admin membuka gate; status aktual produksi ada di §7 |

> **Peringatan:** menonaktifkan `namlah.security.origin_check_enabled`,
> menimpa allowlist, atau mengisi `cors='*'` untuk "mengejar hijau" adalah
> pelanggaran deny-by-default dan membatalkan gate ini.

---

## 7. Status produksi (27 Nov 2026)

- Commit `ab59e12` sudah di-push ke `origin/main` (seluruh perubahan workspace
  atas persetujuan pemilik).
- DB produksi `nml`: `akademi_core` `20.0.1.0.0` terpasang, bridge
  `20.0.2.0.0`, seed **147 objek**, dan `namlah.akademi.publish_enabled=True`.
- Website `Namlah Akademi` memakai domain `https://akademi.lokal.or.id`.
- DNS publik: CNAME `akademi.lokal.or.id` → `nml.lokal.or.id` (proxied
  Cloudflare) dan ingress `nml-app-tunnel` memetakan hostname tersebut ke
  `http://127.0.0.1:8071`. `web.base.url` dikunci ke
  `https://akademi.lokal.or.id` (`web.base.url.freeze=True`).
- Lima course aktif:
  `/slides/kaidah-berpikir-sains-8`, `/slides/matematika-untuk-sains-9`,
  `/slides/listrik-rangkaian-dc-10`, `/slides/medan-magnet-gaya-11`,
  `/slides/induksi-elektromagnetik-12`.
- Sesuai kontrak, `enroll='invite'` dan `visibility='connected'` dipertahankan:
  pengunjung tanpa undangan/login diarahkan ke
  `/slides?invite_error=no_rights`.
- Server Odoo untuk DB `nml` berjalan lewat `odoo-nml.service` di port `8071`
  dan `https://akademi.lokal.or.id/slides` merespons HTTP 200. Resolver lokal
  yang masih menyimpan NXDOMAIN lama perlu diperbarui; DNS publik sudah
  mengembalikan alamat Cloudflare.
- Admin Odoo (pemilik) menyetujui pembukaan gate publish. Tanda tangan reviewer
  konten fisika masih tertunda dan perlu dilengkapi terpisah.
