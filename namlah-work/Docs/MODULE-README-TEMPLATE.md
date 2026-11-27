# Template README modul Odoo

Ditulis 26 Nov 2026. Template ini untuk README per-modul. **Jangan menulis angka
versi di README modul** — versi aktual ada di `VERSIONS.md` (turunan manifest).
Backfill README modul menyusul setelah owner menyetujui cakupannya; README yang
sudah ada tetap dihormati.

Prioritas backfill: modul dengan `migrations/` (`namlah_api`, `namlah_project`),
lalu tujuh modul dengan status `terpasang & terverifikasi di uji lokal`, lalu
modul baru/dev.

---

## `<nama_modul>` — < satu kalimat tujuan & domain >

> Status: <salin label persis dari `Docs/VERSIONS.md`>.
> Versi: lihat [`Docs/VERSIONS.md`](../Docs/VERSIONS.md) (sumber: `__manifest__.py`).

### Tujuan & domain

- <Masalah bisnis/teknis yang diselesaikan modul; batas tanggung jawabnya.>
- <Modul ini tidak melakukan ... bila ada risiko tumpang tindih.>

### Dependensi

- Modul Odoo: `<nama_modul_dependensi>` (alasan singkat).
- OCA / modul eksternal: `<nama>` atau "tidak ada".
- App/klien terkait: <mis. `apps/namlah_app`, `namlah_web`>.

### Route / model / objek utama

| Jenis | Nama | Catatan |
|---|---|---|
| Model | `<model>` | <field utama / aturan akses> |
| Route | `<method> /api/...` | `peran=[...]`, `scope=[...]` (wajib, deny-by-default) |
| Hook / cron | `<nama>` | <efek & frekuensi; `ir.cron` Odoo 20 tanpa argumen/`numbercall`> |

### Konfigurasi (nama saja, tanpa nilai)

| Parameter / env | Default | Fungsi |
|---|---|---|
| `<namlah.*>` | `<default>` | <fungsi; nilai dari secret store> |

### Cara uji

```bash
# dari root repo; DB uji, bukan produksi
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path> -d <nama_db> \
  -u <nama_modul> --test-enable --stop-after-init
python scripts/check_deny_by_default.py --enforce
```

<Langkah smoke spesifik modul: health, role, scope koloni, expected status code.>

### Migrasi & rollback

- `migrations/`: <ada / tidak ada; versi folder; apa yang dilakukan>.
- Rollback: `git revert <commit>` + restart; bila skema/data berubah, ikuti
  `RUNBOOK-PRODUKSI.md` §4 (dump + filestore yang sudah diuji).
- Risiko/data yang tidak bisa di-rollback: <sebutkan atau "tidak ada">.

### Dokumen terkait

<`../Docs/API-SESSION-TENANT.md`, `../Docs/ADR-001-pemilik-modul-project.md`,
route/feature doc, dll.>

### Konvensi penulisan (ringkas)

- Versi & status hanya dari tabel pusat; tidak ada angka versi bebas.
- Path relatif/placeholder; tanpa path absolut mesin tertentu dan tanpa nilai
  kredensial.
- Error handling: 4xx untuk expected/validasi/authz, 5xx generik untuk bug dengan
  log `exc_info=True` di server; jangan mengubah error menjadi sukses. Konvensi
  lengkap ada di `RENCANA-PERBAIKAN-NAMLAH.md` §5 (dibaca saja).
