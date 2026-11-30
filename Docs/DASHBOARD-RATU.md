# Dashboard Koloni Saya (Ratu Namlah) — Rancangan & Implementasi

> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).

> **ADR-002 §11.1 (30 Nov 2026) menggantikan scope `company_ids` di dokumen ini:**
> satu `res.company` pembukuan; koloni = `hr.department` + `x_namlah_koloni_code`
> + membership `active`. `company_ids` hanya transitional (ADR-002 §7.5, sunset
> 2026-12-31). Prinsip, `_koloni_codes()`, dan catatan di bawah adalah desain
> 15 Nov 2026 — baca sebagai historis, bukan panduan scope aktif.


- Tanggal: 15 Nov 2026
- Modul: `namlah_catalog` (v20.0.4.0.0)
- Persona: **Ratu Namlah saja** (PIC LokalMart menyusul — perlu keputusan owner)
- Platform: **Backend Odoo** (`/web`, client action fullscreen)
- Prinsip scope: **domain di Python (server-side) dari `company_ids` user** — bukan sekadar mengandalkan restriction `ir.access` (defense in depth), dan JS tidak mengirim filter koloni apa pun.

## Masalah

Dashboard yang ada ("Dashboard Produk Koloni") adalah alat Institute: JS-nya
`searchCount` lintas koloni tanpa domain; untuk Ratu datanya hanya tersaring
kebetulan lewat restriction `company_ids` (`namlah_web_backend`). Portal
`/namlah/ratu` menampilkan "Produk terbit" sebagai angka mati. Tidak ada satu
layar tempat Ratu melihat **koloninya sendiri**: KPI produk, antrean validasi,
aksi Terbitkan/Tolak, dan kelola produk terbit (edit / jual di LokalMart on-off).

## Desain

### Model `x_namlah.koloni.dashboard` (TransientModel) — hanya `@api.model`

| Method | Peran |
|---|---|
| `_koloni_codes()` | Institute (`base.group_system`) → semua kode koloni (partner `x_namlah_is_koloni`). Ratu/Admin → kode dari `company_ids` user (company → partner.`x_namlah_koloni_code`), fallback partner user sendiri. Tidak ada → `['__none__']` (tidak melihat apa pun). |
| `_check_ratu()` | Gate: `group_namlah_ratu` / `group_namlah_admin` / `base.group_system`, else `AccessError`. |
| `get_data()` | KPI + baris untuk koloninya: antrean/terbit/ditolak/dijual-LM, task kurasi berjalan, aliansi aktif, Mega pick aktif, 10 usulan terlama (aksi Terbitkan/Tolak), 100 produk terbit terbaru (aksi Edit / Jual-di-LM toggle). |
| `action_publish(id)` | Hanya submission `pending` + ter-scope koloni caller. Buat/link `product.product`, submission → `published`, task terkait → stage Terbit. |
| `action_reject(id, reason)` | Hanya submission `pending` + ter-scope. Submission → `rejected`, task → Ditolak. |
| `toggle_sell(id)` | Hanya submission `published` + ter-scope. Flip `x_sell_on_lokalmart`. |

Scope tiap method = `x_koloni_code IN codes_caller` (cek eksplisit, bukan
mengandalkan restriction). Semua return `dict` polos untuk `orm.call` dari JS.

### UI — client action `namlah_catalog.koloni_ratu_dashboard`

Header: "Produk Koloni Saya" + nama koloni + tombol Muat Ulang.
KPI 7 tile: Menunggu Validasi, Produk Terbit, Dijual di Lokalmart, Task Kurasi
Berjalan, Usulan Ditolak, Aliansi Aktif, Kurasi Mega Aktif.
Tabel 1 — **Perlu Validasi** (terlama): nama, toko, tipe, harga, pengaju, sejak +
tombol **Terbitkan** / **Tolak** (dialog alasan).
Tabel 2 — **Produk Terbit**: nama, kategori, harga + tombol **Edit** (form
submission) dan toggle **Jual di LM** (on/off).

### Menu

`Namlah Koloni ▸ Dashboard Koloni Saya` (seq 6), groups:
`namlah_security.group_namlah_ratu`, `namlah_security.group_namlah_admin`,
`base.group_system`.

### Keamanan & catatan

- ACL baru di `ir.access.csv` untuk TransientModel (cru ratu/admin, system).
- Tidak ada record persisten selain yang sudah ada; metode menulis lewat ORM +
  `check_access` user panggilan, dan tiap metode memverifikasi scope.
- `namlah_security` ditambahkan ke `depends` (tidak ada siklus: depends pada
  `namlah_core` saja).
- Institute tetap melihat versi all-koloni dari aksi ini (berguna untuk cek),
  dashboard Institute yang lama **tidak diubah**.
- PIC LokalMart belum termasuk: butuh keputusan hierarki wilayah→koloni
  (`x_lokalmart_kind`/level/wilayah code) — lihat Perencanaan-Lokalmart §0a.1.

## Tidak termasuk (sengaja)

- Edit harga massal / kategori massal — via form submission (tombol Edit).
- Publish/unpublish produk `product.product` langsung — hanya flag
  `x_sell_on_lokalmart` di submission; master product tetap `sale_ok`.
- Data penjualan per produk (GMV koloni) — menyusul; butuh definisi KPI
  resmi dari owner.
- PIC LokalMart, scope wilayah L1–L4.

## Verifikasi

Test ditambah di `tests/test_koloni_dashboard.py` (scope + publish + toggle).
**Agent tidak menjalankan instance Odoo (aturan 14 Nov 2026)** — pemilik
menjalankan:

```powershell
& "<venv_dir>/bin/python" "<venv_dir>/bin/odoo" `
  -c "<config_path>" -d namlah -u namlah_catalog --test-enable --stop-after-init
```

Lalu **restart Odoo** agar menu/action baru aktif.
