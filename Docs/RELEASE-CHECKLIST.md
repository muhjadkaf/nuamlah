# Release checklist — Namlah

Ditulis 26 Nov 2026. Checklist **preflight rilis berulang**, bukan pengganti
keputusan `[isi]` owner di `PRODUCTION-CUTOVER.md` dan
`../namlah-odoo-addons/NAMLAH_CUTOVER_CHECKLIST.md`.

## Aturan versi

- Kebenaran versi = field `'version'` di `namlah-odoo-addons/*/__manifest__.py`.
  Format `20.0.<major>.<minor>.<patch>`; turunannya ada di `VERSIONS.md`.
- Perubahan skema/data ⇒ bump **minor**; perbaikan kompatibel ⇒ bump **patch**;
  perubahan kontrak API ⇒ butuh keputusan owner + entri changelog.
- Versi modul Odoo tidak dicampur dengan versi rilis Flutter (`v0.x.y+z`).
- Narasi README/docs tidak boleh memuat angka versi bebas; selalu tautkan
  `VERSIONS.md`. Angka pada jalur `migrations/<versi>/` adalah nama folder, bukan
  klaim versi aktif.

## Sebelum rilis

- [ ] Manifest modul yang berubah sudah di-bump sesuai aturan di atas.
- [ ] Regenerasi `VERSIONS.md`: 43 baris, `@` modul unik, versi cocok manifest,
      tanggal generasi mutakhir.
- [ ] Ringkasan di `../README.md` dan `../namlah-odoo-addons/README.md`
      disinkronkan (tanpa angka versi bebas).
- [ ] `Docs/CHANGELOG.md` memiliki entri untuk perubahan ini (Added/Changed/Fixed/
      Removed/Security), beserta pemilik keputusan.
- [ ] Migrasi: daftar modul dengan `migrations/` (`namlah_api`, `namlah_project`),
      urutan eksekusi, nama DB staging, dan hasil verifikasi dicatat. Tidak ada
      migrasi baru yang diandaikan.
- [ ] Skrip/perubahan Python lolos sintaks: `python -m compileall namlah-odoo-addons`
      (CI juga menjalankannya).
- [ ] Tes Odoo pada DB uji: untuk tujuh modul cakupan Wave 1–3 jalankan
      `--test-enable` sesuai `RUNBOOK-LOKAL.md` §3; catat jumlah tes & hasil pada
      entri changelog (bukan angka guard yang dapat berubah).
- [ ] Uji statis ADR-001/ADR-002 dan guard lolos mode enforce:

      ```bash
      python scripts/run_adr_static_tests.py
      python scripts/check_deny_by_default.py --enforce --check-inventory --enforce-adr002
      python scripts/tests/test_guard_deny_by_default.py
      python scripts/check_project_owner.py --enforce --enforce-runtime=write --enforce-adr002
      ```

      CI menjalankan seluruh perintah di atas; jangan menurunkan flag enforce
      agar rilis "lolos". Angka tes statis dapat berubah, jangan dianggap tetap.
- [ ] Flag keamanan (`namlah.security.*`, `namlah.auth.totp.allow_server_code`)
      belum diubah tanpa konfirmasi owner; nilai/default tercatat di
      `API-SESSION-TENANT.md` §4.
- [ ] Tidak ada nilai rahasia, path absolut host tertentu, atau dump SQL di file
      yang berubah. `git check-ignore -v` untuk `x.pyc`,
      `__pycache__/x.pyc`, `.env`, `cookies.txt`, `odoo.conf`;
      `*.example` tetap ter-track.
- [ ] Backup produksi terverifikasi (dump + filestore, uji restore) **sebelum**
      deploy; artefak lokal `/tmp/opencode/nml_before_fix.dump` bukan pengganti
      backup produksi dan tidak disalin ke repo.
- [ ] Owner menyetujui freeze/deploy dan (bila ada) perubahan domain/TLS/flag.

## Saat rilis

- [ ] Deploy sesuai `RUNBOOK-PRODUKSI.md` §2; restart untuk Python, `-u` hanya
      untuk data/aset/migrasi.
- [ ] Smoke §3 runbook produksi LULUS: health, `/app/`, 401 anonim, role gate,
      scope koloni, 403 Origin/header, 2FA `/code` tetap 410 setelah aktif.
- [ ] Observasi 30 menit: tidak ada 5xx/error baru yang tidak dijelaskan.
- [ ] Jika gagal: rollback sesuai `RUNBOOK-PRODUKSI.md` §4, catat alasan & hasil.

## Sesudah rilis

- [ ] Entri changelog ditutup dengan tanggal, hasil smoke, dan tautan bukti uji.
- [ ] `Docs/VERSIONS.md` masih cocok dengan manifest (drift = 0).
- [ ] Dokumen lama yang bertentangan tetap diberi penanda `SUPERSEDED` + tanggal
      + pengganti; tidak ada dua instruksi instalasi aktif bersamaan.
- [ ] Item `[isi]` / belum diputuskan tidak ditutup secara fiktif.

## Bukti uji yang disarankan

| Bukti | Sumber |
|---|---|
| Versi 43 modul | `VERSIONS.md` (turunan manifest) |
| Hasil tes Odoo DB uji `nml` | Log tes Wave 1–3 / entri `CHANGELOG.md` |
| Uji statis ADR + guard deny-by-default/project-owner | Output runner ADR dan perintah enforce di atas |
| Status produksi & keputusan owner | `PRODUCTION-CUTOVER.md`, checklist cutover (milik owner) |
