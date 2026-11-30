# ADR-001 — `namlah_project` sebagai pemilik tunggal domain Project

> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


- **Status:** Accepted (disetujui owner teknis 22 Nov 2026)
- **Tanggal:** 22 Nov 2026
- **Tertoolak oleh:** perubahan modifikasi Project yang tersebar di 6 addon
- **Terhubung dengan:** [`ARSITEKTUR-NAMLAH-PROJECT.md`](ARSITEKTUR-NAMLAH-PROJECT.md)

## Konteks

Pengetahuan tentang siklus hidup misi Namlah saat ini tersebar:

- field `x_namlah_*` untuk `project.*` ada di `namlah_core`;
- view Project ada di `namlah_views`;
- guard, compute, event, dan menu ada di `namlah_project`;
- record rule Project ada di `namlah_web_backend`;
- notifikasi ada di `namlah_whatsapp` dan `namlah_telegram` lewat override `write()`;
- logika stage/proof ditulis ulang di `namlah_api` dan portal.

Dampaknya: perubahan kecil harus menyentuh banyak file, urutan override sulit
diprediksi, dan konsumen bisa langsung menulis ke Odoo tanpa melalui kontrak Namlah.

## Keputusan

1. **`namlah_project` adalah satu-satunya pemilik** schema, view, perilaku,
   event, hook, dan record rule untuk model `project.*`.
2. Semua **mutasi inti misi** (create/stage/proof/assign/archive) dari modul lain
   **wajib** memanggil Service API (`namlah_create_mission`, `namlah_assign`,
   `namlah_set_stage`, `namlah_submit_proof`, `namlah_decide_proof`, dan method
   struktural pada amandemen 2026-11-28). **Baca** lintas modul diizinkan;
   penulisan **field domain konsumen** (sale order, invoice, rating, akuntansi)
   adalah pengecualian yang wajib tercatat di allowlist checker per field + alasan.
3. Efek samping (WA/Telegram) **wajib** memakai hook
   `_namlah_on_mission_event()`, bukan override `write()`.
4. `namlah_core` tetap menyimpan model `x_namlah.event` dan vocabulary non-Project;
   field `project.*` dipindahkan ke `namlah_project`.
5. Konsumen dinyatakan benar hanya jika `depends` memuat `namlah_project`,
   bukan sekadar `project`.

## Alternatif yang dipertimbangkan

| Alternatif | Mengapa ditolak |
|------------|-----------------|
| Biarkan tersebar, tambah konvensi penamaan | Tidak mencegah duplikasi logika; override `write()` tetap bertumpuk |
| Buat modul baru `namlah_project_core` | Menambah layer tanpa mengurangi jumlah pemilik; `namlah_project` sudah ada dan sudah di-install |
| Pindahkan semua field ke tiap konsumen | Field sama akan didefinisikan berulang; konflik `ir.model.fields` |

## Konsekuensi

**Positif**

- Satu tempat untuk mengubah aturan proof/guard/event.
- Urutan eksekusi deterministic (hook dipanggil owner).
- Kontrak bisa diuji dan diverifikasi CI.

**Negatif / biaya**

- 4 file field, 1 file view, 1 compute company, dan 3 record rule harus dipindah.
- ~7 manifest perlu update `depends`.
- Field berpindah kepemilikan modul; harus migrasi dengan `-u`, bukan reinstall.

## Rencana & status implementasi

Lihat Fase 1–4 di `ARSITEKTUR-NAMLAH-PROJECT.md`.

- **Fase 0** selesai (dokumen ini + arsitektur) — ADR diratifikasi owner teknis
  22 Nov 2026.
- **Fase 1** selesai: Service API + hook ditambahkan di `namlah_project`;
  tidak ada schema, field, atau view yang dipindah. Branch
  `feat/namlah-project-fase1` sudah digabung ke `master`.
- **Fase 2–4** selesai dan dieksekusi (25 Nov 2026): Service API dipakai
  konsumen, schema/view/record rule Project pindah ke `namlah_project`, dan CI
  guard kepemilikan `project.*` aktif.

> Catatan 25 Nov 2026: Fase 3–4 dieksekusi di DB dev lokal `namlah` dengan
> backup `<backup_dir>/backup-pre-fase3-20261125-090558.dump` dan
> jendela `-u` terkontrol. Prasyarat untuk environment produksi di bawah tetap
> berlaku saat menerapkan ke sana.

## Amandemen 2026-11-27 — `Aktivitas` dan `Misi Namlah` dua menu

Arahan owner hasil wawancara: `namlah_project` tetap menjadi satu-satunya
pemilik domain Project, tetapi `Aktivitas` dan `Misi Namlah` **tidak boleh lagi
dianggap satu menu**. Keduanya memakai `project.task`, namun berbeda fungsi,
domain, filter, izin, dan bukti pengujian:

- `Aktivitas` = **penugasan yang dibuat dan ditetapkan oleh Ratu/admin**. Fokus
  pada membuat task, menetapkan penerima, memantau stage, dan mengarsipkan.
- `Misi Namlah` = **penugasan berbasis role** (`x_namlah_role_code`, misalnya
  kurir, surveyor, driver, kasir). `x_namlah_plan_code` hanya metadata opsional,
  bukan penentu Misi.

Alias `Misi Namlah` → `AktivitasScreen` (`beranda_screen.dart:580-582`)
**sudah dihapus di root**; launcher membuka `MisiScreen()` dan route
`/api/missions*` aktif. Katalog template program kerja dimiliki platform pusat
(Sarang Semut) dan diakses Ratu lewat tab di menu `Aktivitas`, bukan menu
tersendiri; koperasi bersifat read-only. Jenis template menentukan hasil:
template aktivitas mencetak `Aktivitas`, template misi mencetak `Misi` per role.
Guard template level 1 (mutasi tanpa template aktif ditolak `403`) dan level 2
(pelaksanaan lapangan wajib tugas aktif) aktif di root. Proof per stage milik
`namlah_project` dan stage `fold` ditolak selama `required`/`pending`. Akses
record wajib berasal dari tugas aktif atau grant `x_namlah.data_access`;
Ratu/admin bypass hanya dengan alasan tercatat. Rencana lengkap, tahapan D0–D3,
dan kriteria penerimaan ada di
[`RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](RENCANA-PEMISAHAN-AKTIVITAS-MISI.md).
Kontrak operasionalnya ada di
[`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md) dan
[`GATE-MATRIX.md`](GATE-MATRIX.md). Amandemen ini kini mencatat keadaan final
yang dituju, bukan rencana yang masih menunggu implementasi.

## Amandemen 2026-11-28 — perluasan Service API struktural & batas mutasi

Audit membuktikan klaim "semua akses ke `project.*` lewat Service API" terlalu
luas. Keputusan yang berlaku sekarang (menggantikan poin 2 di atas):

- **Mutasi inti misi** (create/stage/proof/assign/archive) wajib lewat Service
  API `namlah_project`. **Baca** lintas modul diizinkan; penulisan field domain
  konsumen (sale order, invoice, rating, akuntansi) dicatat sebagai pengecualian
  di allowlist checker.
- Tujuh method Service API yang ditambahkan/diperkuat di `namlah_project`:

  | Method | Fungsi |
  | --- | --- |
  | `namlah_ensure_project` | Pastikan `project.project` ada (idempoten) sebelum dipakai konsumen. |
  | `namlah_patch_project` | Mutasi field inti `project.project` lewat owner. |
  | `namlah_ensure_stage` | Pastikan `project.task.type` untuk `step_code` ada (idempoten). |
  | `namlah_patch_stage` | Mutasi konfigurasi stage (urutan, `required_proof`, `fold`) lewat owner. |
  | `namlah_set_active` | Aktif/nonaktifkan (archive) record Project milik owner. |
  | `namlah_ensure_milestone` | Pastikan `project.milestone` ada (idempoten). |
  | `namlah_set_stage(..., force=True, reason=...)` | Satu-satunya jalan resmi melewati guard fold; alasan wajib dan tercatat di event. |

- `namlah_force_fold` **dilarang di luar `namlah_project`**. Konsumen yang
  sebelumnya memakainya dipindah ke `namlah_set_stage(force=True, reason=...)`.
- `scripts/check_project_owner.py` (CI job `project-owner`) kini memindai
  pemakaian runtime `env['project.*']`: mode `warn` untuk baca, `enforce` untuk
  tulis/`force_fold`, dengan allowlist per field dan alasan. Rincian di
  [`GATE-MATRIX.md`](GATE-MATRIX.md).

## Catatan ratifikasi

Keputusan desain disetujui owner teknis 22 Nov 2026:

- [x] Owner teknis menyetujui pemindahan field keluar dari `namlah_core`.

Prasyarat operasional yang **wajib dipenuhi sebelum Fase 3** (bukan syarat
status `Accepted`):

- [ ] Environment produksi memiliki backup DB sebelum Fase 3. Uji restore ke
      staging juga belum tercatat; artefak lokal bukan pengganti backup produksi.
- [ ] Jendela `-u` modul disepakati (perubahan Python cukup restart, XML butuh `-u`).
- [ ] Smoke kredensial pasca deploy/`-u` belum dijalankan (login per peran,
      401/403, scope koloni, 2FA `/code`). Jangan menulis nilai kredensial di repo.

Catatan audit 30 Nov 2026: guard `check_project_owner.py` memiliki flag
`--enforce-adr002` untuk temuan company-as-koloni dan flag tersebut kini
dijalankan di CI bersama `check_deny_by_default.py --enforce-adr002`. Status
`Accepted` ADR-001 tidak berubah; verifikasi DB/live tetap menjadi blocker owner.
