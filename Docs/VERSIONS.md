# VERSIONS — versi modul Odoo (turunan manifest)

**Tanggal generasi: 2026-11-30. Sumber kebenaran: kolom `version` di
`namlah-odoo-addons/*/__manifest__.py` (43 manifest).** Tabel ini adalah turunan;
jangan mengoreksi versi di narasi README/docs — perbaiki manifest, lalu regenerasi
tabel ini dan sinkronkan ringkasan di `../README.md` serta
`../namlah-odoo-addons/README.md`.

Format versi modul Odoo: `20.0.<major>.<minor>.<patch>`. Ini **berbeda** dari versi
rilis aplikasi Flutter (mis. `v0.4.0+5`) dan tidak dicampur dalam satu kolom.

## Label status (netral)

| Label | Arti |
|---|---|
| `terpasang & terverifikasi di uji lokal` | Modul termasuk dalam cakupan tes Odoo Wave 1–3 pada database uji `nml` (terakhir: 72 tes, 0 failed/0 error, 26 Nov 2026). Ini **bukan** klaim produksi. |
| `belum diverifikasi di sesi ini` | Manifest ada dan dapat dibaca, tetapi tidak ada hasil uji untuk modul ini dalam sesi verifikasi Wave 1–3. Tidak berarti modul rusak atau belum terpasang di host lain. |

Kolom **sumber status** menunjukkan darimana label di atas berasal. Angka
pelanggaran guard deny-by-default sengaja tidak dicantumkan karena dapat berubah;
cara menjalankan guard ada di `RELEASE-CHECKLIST.md`.

## Daftar 43 modul

| modul | versi | status | sumber status | tanggal generasi |
|---|---|---|---|---|
| `akademi_core` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + gate statis akademi; belum uji Odoo live | 2026-11-27 |
| `arabiyyun_web` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `lokalmart_company` | `20.0.1.1.0` | belum diverifikasi di sesi ini | manifest + ADR-002 §7.5 hook bootstrap satu ledger; seed root admin berlabel `ADR-002 D3 BYPASS` hanya bila modul membership absen; belum uji Odoo live | 2026-11-30 |
| `lokalmart_web` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_accounting` | `20.0.4.4.1` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-30 |
| `namlah_angkot` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_api` | `20.0.4.2.0` | terpasang & terverifikasi di uji lokal | Wave 1–3 — tes Odoo di DB `nml`; +63 tes statis ADR-002 (gate actor/mirror/transport; belum uji Odoo live) | 2026-11-30 |
| `namlah_catalog` | `20.0.5.0.0` | belum diverifikasi di sesi ini | manifest + 19 tes statis ADR-002 (scope gudang bermembership aktif, domain tanpa role global); belum uji Odoo live | 2026-11-30 |
| `namlah_cctv` | `20.0.3.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_core` | `20.0.10.0.0` | belum diverifikasi di sesi ini | manifest + 13 tes statis ADR-002; belum uji Odoo live | 2026-11-30 |
| `namlah_discuss` | `20.0.5.6.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-30 |
| `namlah_ebook` | `20.0.3.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_email` | `20.0.1.1.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_email_theme` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_hr` | `20.0.2.0.0` | belum diverifikasi di sesi ini | manifest + 10 tes statis ADR-002 (constraint membership aktif); belum uji Odoo live | 2026-11-30 |
| `namlah_jastip` | `20.0.2.1.0` | terpasang & terverifikasi di uji lokal | Wave 1–3 — tes Odoo di DB `nml`; +4 tes statis ADR-002 (scope fail-closed; belum uji Odoo live atas perubahan ini) | 2026-11-30 |
| `namlah_lokalmart_accounting` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_membership` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + 14 tes statis ADR-002 (urutan approval + x_active); belum uji Odoo live | 2026-11-30 |
| `namlah_pinjam` | `20.0.1.0.1` | terpasang & terverifikasi di uji lokal | Wave 1–3 — tes Odoo di DB `nml`; +7 tes statis ADR-002 (scope fail-closed; belum uji Odoo live atas perubahan ini) | 2026-11-30 |
| `namlah_portal` | `20.0.2.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_portal_auth` | `20.0.3.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_portal_driver` | `20.0.4.1.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_portal_kasir` | `20.0.3.0.0` | belum diverifikasi di sesi ini | manifest + 6 tes statis ADR-002 (role dari membership aktif); belum uji Odoo live | 2026-11-30 |
| `namlah_portal_komunitas` | `20.0.3.0.1` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_portal_member` | `20.0.3.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_portal_ratu` | `20.0.3.0.1` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_portal_umkm` | `20.0.2.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_project` | `20.0.5.1.0` | belum diverifikasi di sesi ini | manifest + 5 tes statis ADR-002; belum uji Odoo live | 2026-11-30 |
| `namlah_qr` | `20.0.1.4.0` | belum diverifikasi di sesi ini | manifest + 35 tes statis ADR-002 (role ID kanonik + Semut-ID + scan gate); versi 20.0.1.3.0 yang terpasang di produksi `namlah`, 1.4.0 menunggu `-u` owner | 2026-11-30 |
| `namlah_qr_trace` | `20.0.2.0.0` | belum diverifikasi di sesi ini | manifest + rule koloni/department ADR-002; belum uji Odoo live | 2026-11-30 |
| `namlah_security` | `20.0.1.4.0` | terpasang & terverifikasi di uji lokal | Wave 1–3 — tes Odoo di DB `nml` | 2026-11-26 |
| `namlah_subscription` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_telegram` | `20.0.3.0.2` | terpasang & terverifikasi di uji lokal | Wave 1–3 — tes Odoo di DB `nml` | 2026-11-26 |
| `namlah_theme` | `20.0.4.1.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_views` | `20.0.2.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_violin_elearning` | `20.0.6.0.1` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_wallet` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_web` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_web_backend` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_website` | `20.0.1.6.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `namlah_whatsapp` | `20.0.1.0.0` | terpasang & terverifikasi di uji lokal | Wave 1–3 — tes Odoo di DB `nml` | 2026-11-26 |
| `pandu_abi_prokercab` | `20.0.1.0.0` | belum diverifikasi di sesi ini | manifest + tidak ada hasil uji sesi ini | 2026-11-26 |
| `semut_academy_bridge` | `20.0.2.0.0` | belum diverifikasi di sesi ini | manifest + gate statis akademi; belum uji Odoo live | 2026-11-27 |

> **Catatan `namlah_qr` (28 Nov 2026):** versi `20.0.1.3.0` terpasang di DB produksi
> `namlah` lewat `-u namlah_qr`; migrasi backfill registry berjalan dan service
> `NamlahOdoo` sudah direstart. Verifikasi statik/build/test lolos, deny-by-default
> guard melaporkan 281 route tanpa violation. Smoke anonim (`/api/qr*` 403, landing
> 200 + `noindex`) dan snapshot DB produksi lolos. Smoke dengan sesi login per peran
> masih menunggu kredensial uji. Deploy perlu menyalin folder `namlah_qr` root ke
> addon path `Lokalmart\namlah-odoo-addons` yang dipakai `odoo.conf`.
>
> **Catatan ADR-002 (30 Nov 2026):** manifest `namlah_qr` naik ke `20.0.1.4.0`
> untuk `identity_type='role'`, tetapi versi yang terpasang di produksi masih
> `20.0.1.3.0`. Update modul beserta `namlah_core`, `namlah_hr`,
> `namlah_membership`, `namlah_project`, `namlah_catalog`, dan `namlah_api`
> menunggu jendela `-u` + backup DB milik owner (lihat ADR-002 §10/Y12).

## Cara regenerasi / pengecekan drift

```bash
# Dari root repo. Tidak menjalankan Odoo/PostgreSQL.
python3 - <<'PY'
import ast, glob, os
for path in sorted(glob.glob('namlah-odoo-addons/*/__manifest__.py')):
    data = ast.literal_eval(open(path, encoding='utf-8').read())
    print(os.path.basename(os.path.dirname(path)), data['version'])
PY
```

Output harus 43 baris dan cocok dengan kolom **modul | versi** di atas. Pengecekan
drift otomatis di CI menjadi tanggung jawab pemilik CI; dokumen ini hanya
menyediakan format dan daftar modul. Lihat `RELEASE-CHECKLIST.md` untuk urutan
bump-versi saat rilis.
