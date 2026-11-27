# Namlah Pinjam — Barang Pinjaman & Gratis (`namlah_pinjam`)

Modul Odoo 20 untuk mengelola **barang pinjaman** dan **barang/mainan gratis** milik
koloni. Keputusan owner 21 Nov 2026:

| Keputusan | Implementasi |
|---|---|
| Pintu masuk di katalog barang bekas | `x_namlah.product.submission.x_tawaran` = `jual` / `gratis` / `pinjam`. Field ini diisi dari dropdown **Tawaran barang** di form mobile *Barang Bekas*; `jual` → `sale.order`, `gratis`/`pinjam` → modul ini. Tidak ada tab produk "Pinjam Namlah" terpisah |
| Dua alur: dipinjam & gratis | `x_namlah.pinjam.x_mode` = `pinjam` / `gratis`, merujuk ke `x_submission_id`. `pinjam` wajib jatuh tempo & foto kembali; `gratis` keluar sekali |
| Stok ditanggung koloni | Lokasi virtual `Namlah Virtual ▸ Virtual — <koloni> ▸ Pinjaman/Dipinjam/Mainan Gratis — <koloni>`; `stock.move` keluar–masuk |
| QR menulis sejarah & riwayat | `x_namlah.qr.unit` per serial + `x_namlah.qr.ledger` append-only pada saat ambil & kembali |
| 1 transaksi = 1 task | Project auto `Pinjam — <koloni>`, task `pinjam_transaksi` dengan stage Diajukan → Siap Diambil → Dipinjam → Menunggu Kembali → Selesai |
| Activities wajib foto & follow-up | `mail.activity` untuk peminjam + kasir/ratu. `mail.activity.type`: `Pinjam — Bukti Ambil (Foto)`, `Pinjam — Follow-up Kembali`, `Pinjam — Verifikasi Kembali (Foto)` |
| Boleh siapa saja yang terdaftar | Peminjam wajib punya Semut-ID + koloni (termasuk koloni LokalMart). Koloni lain hanya jika `x_namlah.koloni.link` status `approved` |
| Jaminan/biaya, kuota, bukti foto | `x_pinjam_deposit` di submission → `x_deposit` + `x_deposit_state` (held/refunded/forfeited). **0 = tanpa biaya**. `x_pinjam_due_date` → `x_due_date` + deadline task. Kuota via ICP, foto wajib sebelum `action_confirm` / `action_return` |

## Alur

```
POST /api/products/submissions
  {kind: "usedgoods", tawaran: "jual"|"gratis"|"pinjam", deposit, dueDate}
  → x_namlah.product.submission
      x_tawaran = koin, x_pinjam_deposit = jaminan/biaya (0 = tanpa biaya),
      x_pinjam_due_date = YYYY-MM-DD (opsional; fallback namlah.pinjam.max_days)
  → Ratu publish → x_product_id + sale_ok=(tawaran == "jual")

GET /api/pinjam/items?mode=pinjam|gratis
  → baca submission terbit dengan x_tawaran pinjam/gratis (deposit & dueDate ikut)

POST /api/pinjam/request  {submissionId, ...}  (actor dari session Odoo)
  → x_namlah.pinjam (draft, x_submission_id, x_deposit, x_due_date)
    + project.task "Pinjam — <koloni>" (date_deadline = dueDate)
  → mail.activity: unggah bukti foto + follow-up

POST /api/pinjam/<id>/photo   {kind: out, photo: data:image/...}
  → x_photo_out + ir.attachment di task + proof_status=approved

POST /api/pinjam/<id>/confirm (kasir/ratu/admin)
  → stock.move keluar + QR ledger "dipinjamkan"
  → state=dipinjam, deposit=held, stage=Dipinjam
  → activity follow-up jatuh tempo + WA ke peminjam

POST /api/pinjam/<id>/photo   {kind: in, photo: ...}
POST /api/pinjam/<id>/return  (kasir/ratu/admin)
  → stock.move masuk + QR ledger "dikembalikan"
  → state=kembali, deposit=refunded, stage=Menunggu Kembali → Selesai
```

Untuk `mode=gratis`, langkah `return` tidak dipakai; `confirm` langsung `state=gratis`
dan task `Selesai`.

## Tampilan mobile *Barang Bekas*

Form **Jual / Gratis / Pinjam** kini punya dropdown **Tawaran barang**:

- **Dijual** → field *Harga jual (Rp) wajib*.
- **Diberikan Gratis** → harga dipaksa 0, tanpa foto kembali.
- **Dipinjamkan (wajib kembali)** → field *Jaminan / biaya pinjam (Rp)*
  (isi **0** untuk pinjam tanpa biaya) dan *Batas waktu kembali* (date picker;
  kosongkan untuk memakai `namlah.pinjam.max_days`).

Tab **Saya** menampilkan koin, nominal jaminan/biaya ("Tanpa biaya" bila 0),
dan tanggal kembali pada tiap pengajuan.

> Catatan kebijakan: saat ini "biaya" dipakai sebagai **jaminan refundable**
> (`x_deposit_state` held → refunded saat barang kembali). Jika yang dimaksud
> **biaya sewa non-refundable**, perlu penambahan field tersendiri.

## Endpoint

| Method | Path | Keterangan |
|---|---|---|
| GET | `/api/pinjam/items?mode=pinjam\|gratis` | Katalog barang bekas terbit dengan koin pinjam/gratis (koloni sendiri + aliansi); `submissions` = alias respons |
| POST | `/api/pinjam/request` | Ajukan pinjam/gratis (butuh sesi + Semut-ID) |
| GET | `/api/pinjam/mine` | Riwayat transaksi peminjam saat ini |
| GET | `/api/pinjam/queue?state=dipinjam` | Antrean kasir/ratu/admin |
| POST | `/api/pinjam/<id>/photo` | Unggah `out`/`in` photo (base64 / data URL) |
| POST | `/api/pinjam/<id>/confirm` | Serahkan barang |
| POST | `/api/pinjam/<id>/return` | Terima kembali + verifikasi |
| POST | `/api/pinjam/<id>/lost` | Tandai hilang/rusak (deposit dilewatkan) |
| GET | `/api/pinjam/serial/<serial>` | Riwayat QR + semua transaksi serial tersebut |

Semua endpoint memakai `auth='none'` seperti API Namlah lain, tetapi identitas
actor **selalu** di-resolve dari session (`get_actor()`), bukan dari body.

## Konfigurasi (`ir.config_parameter`)

| Key | Default | Arti |
|---|---|---|
| `namlah.pinjam.max_active` | `1` | Maks. pinjaman aktif per Semut-ID |
| `namlah.pinjam.max_gratis` | `1` | Maks. barang gratis per Semut-ID |
| `namlah.pinjam.max_days` | `7` | Jatuh tempo default bila `dueDate` submission kosong |

## Instalasi & test

```powershell
& "C:\Users\semua\odoo\venv\Scripts\python.exe" "C:\Users\semua\odoo\venv\Scripts\odoo" `
  -c "C:\Users\semua\odoo\odoo.conf" -d namlah -i namlah_pinjam --test-enable --stop-after-init
```

Perubahan Python cukup restart server Odoo (tanpa `-u`); perubahan XML atau ACL
perlu `-u namlah_pinjam`.

## Catatan desain

- Portal/member **tidak** diberi ACL langsung ke model `x_namlah.pinjam` (pola
  `namlah_security`: ACL portal bisa melebarkan baca lintas koloni). Semua akses
  mobile lewat API dengan `service_env()` + pemeriksaan server-side.
- Koin didefinisikan di `namlah_core` agar `namlah_api` bisa menulisnya tanpa
  dependensi ke `namlah_pinjam`. Mesin transaksi tetap di modul ini karena satu
  submission bisa dipinjam berulang kali oleh actor berbeda.
- Master produk hasil publish submission `gratis`/`pinjam` diberi `sale_ok=False`
  agar tidak masuk keranjang LokalMart.
- Jaminan/deposit baru tercatat sebagai liabilitas di transaksi (`x_deposit_state`);
  jurnal otomatis ke akun `2130 Uang Muka` belum dibuat agar tidak mengikat kebijakan
  akuntansi sebelum keputusan akuntan (lihat `Docs/AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md`).
- `stock.move` dibuat best-effort; bila gagal, alasan tersimpan di `x_stock_note`
  dan QR ledger tetap menjadi jejak audit utama.
