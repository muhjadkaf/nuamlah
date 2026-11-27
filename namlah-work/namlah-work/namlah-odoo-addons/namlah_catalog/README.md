# Namlah Katalog — Lokalmart (`namlah_catalog`)

Implementasi alur **asal-usul produk** Namlah: dari usulan semut/UMKM sampai
terbit sebagai master product, dengan jejak audit lewat **task project per koloni**.

## Dashboard Koloni Saya (menu seq 6)

Menu **Namlah Koloni ▸ Dashboard Koloni Saya** (client action
`namlah_catalog.koloni_ratu_dashboard`) adalah alat kerja **Ratu/Admin koloninya
sendiri** (Institute juga boleh): KPI koloninya (antrean/terbit/dijual LM/task
kurasi/aliansi/Mega pick), antrean validasi terlama dengan aksi
**Terbitkan / Tolak** langsung, dan tabel produk terbit dengan tombol **Edit**
(form submission) serta toggle **Jual di LM** (on/off `x_sell_on_lokalmart`).

Scope dihitung server-side dari `company_ids` user pemanggil (company →
partner `x_namlah_koloni_code`; fallback: kode koloni partner user; Institute
`base.group_system` → semua koloni) — bukan sekadar mengandalkan restriction
`ir.access`. Lihat `Docs/DASHBOARD-RATU.md` untuk desain lengkap.

## Alur

## Dashboard Produk Koloni (menu seq 5)

Menu **Namlah Koloni ▸ Dashboard Produk Koloni** (client action
`namlah_catalog.koloni_product_dashboard`) adalah pusat kendali Institute/Admin —
satu layar untuk seluruh katalog koloni:

* KPI global: antrean validasi, produk terbit, dijual di Lokalmart, task kurasi
  berjalan, ditolak, aliansi aktif, kurasi Mega aktif, jumlah koloni terpantau
* Tabel **Katalog per Koloni**: antrean/terbit/dijual LM/ditolak per koloni
  (kolom Aksi → buka task Kurasi Katalog koloni tsb.)
* Tabel **Antrean Validasi Terlama**: 8 usulan pending tertua, tombol Validasi
  membuka form submission langsung
* Akses cepat ke Submission Produk, Kurasi Katalog, Kurasi Mega, Foto/Ulasan
  Produk, Koloni Link, Membership, dan Katalog publik (/katalog)

```
x_namlah.product.submission (pending)
  → create: project "Kurasi Katalog — <koloni>" dibuat otomatis (1 per koloni)
  → task "Kurasi: <nama>" dibuat otomatis (assignee = user yang partner-nya
          terhubung ke koloni; ratu diprioritaskan) — assignees kosong bila
          belum ada user koloni (normal di pilot)
  → tahap Diusulkan → Validasi Ratu → tombol "Terbitkan Master"
       (buat/link product.product, submission → published, task → Terbit)
     atau "Tolak Usulan" (submission → rejected + alasan, task → Ditolak)
```

Project kurasi punya `x_namlah_is_kurasi=True` + `x_namlah_plan_code='kurasi_katalog'`.
Menu **Namlah Koloni ▸ Kurasi Katalog** menampilkan semua task kurasi lintas koloni
untuk oversight Namlah Institute (cukup dashboard — tanpa tombol approval).

## Fasilitas lain

- **Aliansi Ratu** (`x_namlah.koloni.link`): status `revoked` + tombol *Cabut Aliansi*
  memutus dua arah sekaligus (A→B dan B→A). Aliansi = semua produk kedua koloni bisa
  dijual lintas koloni; kedua ratu saling setuju; Institute bisa kelola dari backend.
- **Lokasi virtual & titipan (fase b)**: tombol *Buat Lokasi Titipan* di form partner:
  - `Namlah Virtual` (view, top)
  - `└─ Virtual — <koloni>` (view)
      - `Titipan — <Partner>` (inventory) — barang bukan milik koloni (konsinyasi); publikasi mudah via `stock.quant` dengan owner = partner
      - `Dalam Kurir — <koloni>` (transit) — paket dalam perjalanan di jaringan kurir
  Struktur dibuat idempotent (aman klik berulang).
- **Moderasi kategori (fase c)**: `product.category` punya `x_namlah_status`
  (`pending` → `approved`), `x_namlah_koloni_code`, `x_namlah_proposed_by_partner_id`.
  Institute menekan *Setujui Kategori* untuk mengesahkan kategori usulan ratu;
  kategori resmi default `approved`. Kategori dikelola terpusat via aplikasi Namlah /
  backend Odoo (Institute merapikan).
- **Jasa template (fase d)**: 6 produk jasa di kategori **Jasa Koloni** (Kurir Paket,
  Kurir Makanan, Pijat & Refleksi, Antar Jemput Sekolah, Jasa Titip, Perbaikan Rumah
  Ringan). Ratu koloni boleh submit jasa varian sendiri (mis. pijat refleksi kaki)
  lewat submission yang sama.

## Data pilot (seed `seed_kurasi_warehouses.cjs`)

Gudang: `TDC01` (Toko Demo Koloni), `UJT01` (Koloni Uji Coba Timur), `PTLKB` (PT LKB).
Lokasi virtual sudah dibuat untuk `koloni_localpilot` + `koloni_koloni_uji_coba_timur`
termasuk `Titipan — Toko Kopi Aceh` (kontrakan UMKM).

## Instalasi & test

```powershell
& "C:\Users\semua\odoo\venv\Scripts\python.exe" "C:\Users\semua\odoo\venv\Scripts\odoo" `
  -c "C:\Users\semua\odoo\odoo.conf" -d namlah -u namlah_catalog --test-enable --stop-after-init
```

Semua test pas (9/9; error tearDownClass yang tersisa = noise filestore Windows).
Modul bergantung `namlah_core`, `namlah_project`, `namlah_whatsapp`, `sale`, `stock`.
**Restart server Odoo** agar tombol/metode baru aktif di UI & alur WA (Python tidak
di-reload otomatis). Notifikasi WA ke ratu saat usulan baru masuk bersifat opsional —
bila `namlah_whatsapp` tidak terpasang/diran, gagalnya senyap.
