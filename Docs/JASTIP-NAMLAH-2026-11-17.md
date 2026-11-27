# Jastip Namlah — Toko Eksternal (Mr DIY / Indomaret) — Fase 0–2

> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


Tanggal: 2026-11-17 · Status: **terpasang & teruji di `namlah` (pilot)**; toko demo `NONAKTIF`
(sengaja) sampai izin toko tercatat — lihat §6.

Pertanyaan pemilik: "produk dari toko eksternal seperti Indomaret dan Mr DIY ini adalah
jastip, sistemnya seperti jasa kirim paket yang mengambil di gudang di toko, lalu menjalankan
task delivery ke pemesan — bagaimana mengaturnya?" Jawaban: sebagai **jastip murni (perjanjian
beli-titip) + tugas kurir**, bukan jual-beli barang. Dokumen ini mencatat rancangan, apa yang
sudah dibangun, konfigurasi, dan yang masih menunggu keputusan owner.

> Status per 17 Nov 2026: modul `namlah_jastip` terpasang & teruji di `namlah` (pilot); toko
> demo `NONAKTIF` (sengaja) sampai izin toko tercatat — lihat §6. Katalog jastip sudah berisi
> **17.527 produk** (`x_kind='jastip'`, termasuk 6 DEMO) berkat pekerjaan aplikasi sebelumnya
> (commit `61ef422` dkk — namlah_core sudah mengenal kind `jastip` & `usedgoods`, endpoint
> `/api/catalog/jastip` aktif). Modul ini menambahkan **lapisan program**: konfigurasi fee,
> gerbang izin toko, pembuatan SO + job kurir, halaman web & menu **Toko**.

## 0. Konteks yang sudah ada (bukan fitur dari modul ini)

- `namlah_core` sudah punya `x_kind: (' survey'|'umkm'|'koloni'|'usedgoods'|'jastip')` —
  produk toko eksternal **sudah** menandai `x_kind='jastip'` (17.527 submission per 17 Nov
  2026, termasuk 6 DEMO) dan **dikecualikan dari katalog LokalMart** (`x_kind != 'jastip'`
  di `catalog.py`), sekaligus ada scope `jastip` di `/api/catalog/products` dan endpoint
  `/api/catalog/jastip` — dipakai tab Jastip di aplikasi (commit `61ef422`, `ad3f826`).
- Modul ini tidak men-tag ulang produk apa pun; hanya menyediakan **lapisan program**
  (konfigurasi, order, izin toko, web) di atasnya.

## 1. Posisi bisnis

| Aspek | Desain |
|---|---|
| Kontrak | **Beli-titip + pengantaran**, bukan jual-beli. Namlah bukan penjual barang Mr DIY/Indomaret. |
| Kepemilikan barang | Tidak pernah — kurir beli di toko atas nama pembeli; **tidak masuk stok** (`is_storable=False`, tanpa `stock.picking`). |
| Harga | **`priceModel: struk`** — barang mengikuti struk toko; angka di aplikasi hanya estimasi. Beda > 10 % → kurir konfirmasi pembeli via WA/Telegram dulu. |
| Model transaksi | **`both` (pembeli pilih per order)** — `cod` (bayar ke kurir: **struk + fee titip + fee antar**) atau `prepaid` (bayar di muka, QRIS/Xendit, harga estimasi). Selisih struk vs estimasi ditagih/dikembalikan manual. |
| Fee | `fee_jastip` flat **Rp 10.000** (default) + opsional `fee_jastip_percent` (% barang, default 0) · `fee_antar` = **Rp 5.000** (fare kurir) · batas subtotal barang/order `max_order_total` = **Rp 5.000.000**. |
| Cakupan | Pilot: Kota Jember (Kaliwates) — koloni `koloni_kaliwates`; katalog master jastip = mega koloni (`mega_lokalkaryabakti`). |

Estimasi margin per pesanan = fee (flat + %); tidak ada markup barang (transparansi + UU PK).
Fee Antar sebaiknya diteruskan ke kurir (belum di-payout otomatis — dicatat manual di fase 2+).

## 2. Gerbang izin toko (F0/"bukti jenis izin")

Setiap toko jastip = `res.partner` dengan `x_namlah_partner_kind='toko_jastip'`. Field `x_jastip_*`:

| Field | Isi |
|---|---|
| `x_jastip_chain` | `mr_diy` / `indomaret` / `other` |
| `x_jastip_store_code` | kode/ID gerai (opsional, dari toko) |
| `x_jastip_active` | **aktif = bisa dipakai** (butuh izin tercatat dulu) |
| **`x_jastip_permit_status`** | **`none` belum ada · `lisan` persetujuan lisan (dicatat) · `tertulis` (surat/WA/email) · `mou` MOU/kontrak** |
| `x_jastip_permit_date` / `x_jastip_permit_ref` / `x_jastip_permit_note` | kapan, nomor surat/kontak, isi persetujuan & lingkupnya |
| `x_jastip_permit_file` | scan/foto bukti izin (attachment) |
| `x_jastip_permit_noted_by` / `x_jastip_permit_noted_at` | tercatat otomatis siapa mencatat & kapan (hook write/create) |

**Aturan (gerbang aktif default):** pesanan **ditolak** bila toko non-aktif, **atau**
`permit_status = none` (dengan `require_store_permit=True`). Mencatat izin cukup lewat form
partner (tab **Jastip (Toko Eksternal)**): isi status + tanggal + rujukan + unggah bukti →
aktifkan toggle → toko langsung bisa dipakai.

Pesan kesalahan: `403` "Toko … belum mencatat izin/persetujuan…" — bawaan API.

## 3. Konfigurasi ("Pengaturan Jastip", menu Namlah Koloni ▸ Jastip)

`x_namlah.jastip.config` (singleton) — menu **Pengaturan Jastip** (hanya group system/admin):

| Setting | Default | Efek |
|---|---|---|
| Program Jastip aktif (`x_active`) | on | off → semua order ditolak |
| Chain: Mr DIY / Indomaret / lainnya | on / on / **off** | order ditolak dari chain non-aktif |
| Model transaksi (`cod`/`prepaid`/`both`) | `both` | COD: cod/transfer/cash. Prepaid: qris/xendit. `both` = pembeli pilih per order |
| Xendit prepaid | modul `payment_xendit` **terpasang** | Provider `xendit` terbuat tapi **tanpa API key**. Begitu `secret_key` + `webhook_token` diisi (Settings ▸ Payment Providers), order `qris`/`xendit` otomatis dapat `redirectUrl` Xendit & transaksi ter-link ke SO (`sale_order_ids`). Tanpa kunci: `payment.status` = `error`/`not_configured`, order tetap terkonfirmasi. **Kurir tidak bisa menyelesaikan order prepaid yang belum lunas** (guard 409 di `/api/driver/jobs/<id>/complete`) |
| Fee jasa titip (`fee_jastip`) | Rp 10.000 | flat per pesanan |
| Fee jasa titip % (`fee_jastip_percent`) | 0 | tambahan % dari subtotal barang |
| Fee antar (`fee_antar`) | Rp 5.000 | fare ke kurir (x_namlah_fare di task) |
| Batas order (`max_order_total`) | Rp 5.000.000 | subtotal barang maks; lebih → ditolak |
| Gerbang izin (`require_store_permit`) | on | lihat §2 |
| Syarat & ketentuan (`terms_text`) | terisi | tampil di `/jastip` & `/api/jastip/config` |

RBAC: baca = semua user internal; tulis = admin Institute (`group_namlah_admin`) & system.
Tampilan toko: menu **Toko Jastip (Toko Eksternal)** · pesanan: menu **Pesanan Jastip**.

## 4. Alur order (end-to-end, COD)

```
LokalMart app / web (mart.lokal.or.id) tab Jastip
  → GET /api/jastip/products?kind=jastip        # produk terbit kind=jastip (bukan sell_on_lokalmart)
  → GET /api/jastip/stores                       # toko aktif + badge izin (pilih toko / otomatis)
  → POST /api/jastip/order {items, storeId, shipAddress, clientRef, paymentMethod: cod}
        server-side: validasi sesi → cek toko (aktif + izin + chain aktif)
                     → validasi item (submission published, kind=jastip)
                     → estimasi total (list_price) → cek max_order_total
                     → SO: baris item + baris Jasa Titip (fee_jastip+%) + baris Kurir Antar (fee_antar)
             → x_is_jastip=True, priceModel=struk, action_confirm
             → project.task driver_jobs kind='jastip' (auto-create project+stage bila belum ada;
               pickup=toko, dropoff=pembeli, x_namlah_store_partner_id, fare=fee_antar,
               description = daftar belanjaan)
  → Kurir (role kurir, koloni toko): /api/driver/jobs → Ambil → beli di toko
       + POST /api/jastip/jobs/<task_id>/receipt {images[]} (foto struk, wajib)
  → antar → "Selesai". Pembeli bayar: struk + fee (COD) — final = struk.
```

Idempotensi via `clientRef` (replay → order sama, `replayed: true`). `/api/orders/mine`
menampilkan order ini juga (SO biasa). Task jastip muncul di driver app & portal kurir
(filter `x_namlah_job_kind in ['ojek_lokal','kurir','jastip']` — sudah dipatch di
`namlah_api` & `namlah_portal_driver`).

`/api/jastip/config` (publik): aktif, fee, batas, model transaksi, rantai yang diaktifkan,
`priceModel: struk`, T&C — dipakai app/web menampilkan aturan. `/api/jastip/stores`
(publik): daftar toko + `permitStatus`, `usable`, GPS untuk peta.

## 5. Web (menu **Toko** di namlah.lokal.or.id)

Menu baru **Toko** (parent menu website 1, dibuat post-init hook — navbar header
merender `website.menu_id.child_id`):

| Menu | URL | Isi |
|---|---|---|
| Jastip — Toko Eksternal | `/jastip` | hero, 5 langkah alur, kartu fee & aturan, S&K (dari config), status izin, daftar toko + badge + pencarian (nama/alamat/kode), CTA pesan di LokalMart |
| Katalog Koloni | `/katalog` | (sudah ada) katalog koloni terbit |

Halaman dibuat oleh modul `namlah_jastip` (template `jastip_page` + controller public).

## 6. Data DEMO (sengaja aman)

Modul membawa objek bertanda `[DEMO]`:

- 2 toko demo: `[DEMO] Mr DIY Jember`, `[DEMO] Indomaret Jember` — **`x_jastip_active=False`,
  `permit_status=none`** → tidak bisa dipakai sampai izin nyata dicatat. Lokasi = titik
  perkiraan Jember (lat/lng), bukan alamat resmi.
- 6 produk demo (+ submission `kind=jastip`, published, `x_sell_on_lokalmart=False` →
  hanya katalog jastip): Semen Tiga Roda, Cat Dulux, Paku beton, Obeng set, Air mineral,
  MamyPoko — harga = **estimasi**, tanpa foto, `[DEMO]` di nama.

**Mengganti dengan yang riil (fase berikutnya):**
1. Catat izin 2 toko (atau toko riil) — §2 — lalu aktifkan di form partner.
2. Impor katalog Mr DIY/Indomaret: pipeline yang sama dengan Alfagift/Klik
   (`import_normalized.json` → validator yang saya usulkan di `PRODUK-KATALOG-2026-11-16.md`
   → `import_lokalmart.cjs`-style dengan `x_kind='jastip'`, harga = estimasi,
   `x_sell_on_lokalmart=False`).
3. Hapus/arsipkan produk & toko `[DEMO]` (menu Submission/Produk → filter `[DEMO]`).
4. Titik resmi toko: GPS dari Google Maps share → `x_namlah_latitude/longitude` di form partner.

## 7. API (ringkas)

| Route | Auth | Fungsi |
|---|---|---|
| `GET /api/jastip/config` | publik | fee, batas order, model transaksi, rantai aktif, T&C (`ok:true`) |
| `GET /api/jastip/stores?koloni=&chain=&q=` | publik | daftar toko + `usable` (aktif & izin ok) + GPS |
| `POST /api/jastip/order` | sesi | buat order (items, storeId, shipAddress, clientRef, paymentMethod) — validasi gerbang; balasan: `saleOrderId`, `subtotalBarang`, `feeJastip`, `feeAntar`, `maxOrderTotal`, `priceModel:struk`, `taskId` |
| `POST /api/jastip/jobs/<task_id>/receipt` | kurir koloni / ratu / admin | unggah 1–4 foto struk (data-URL, <3 MB each) sebagai `ir.attachment` pada task; `proof_status=submitted` |

Contoh body order:
```json
{ "items": [{"productId": 123, "qty": 1}], "storeId": 47,
  "shipName": "Penerima", "shipAddress": "Jl. …", "clientRef": "flutter.abc.123",
  "paymentMethod": "cod" }
```

## 8. Verifikasi yang sudah dijalankan (17 Nov 2026)

- **Unit test** (`test_jastip.py`, 10 kasus: happy path, replay, gerbang izin, gerbang nonaktif,
  batas order, fee %, prepaid menolak COD, model `both` COD, model `both` QRIS + flag
  `x_jastip_prepaid`, link transaksi ke order) — **0 fail** di DB salinan (`namlah_jastip_test`,
  restore dari dump `namlah`; salinan dihapus setelah lolos).
- Install modul (`-i namlah_jastip -u namlah_api`, lalu `-i payment_xendit`) di `namlah`: bersih;
  service `NamlahOdoo` **di-restart** — aktif.
- HTTP: `/jastip` 200 · `/api/jastip/config` & `/api/jastip/stores` merespons `ok:true`
  (config terlive: `transactionModel: both`, T&C poin 8).
- Catatan prepaid tanpa API key: `payment.status` = `error`/`not_configured` (assertion
  `Environment required` dari `payment_xendit` di lingkungan uji) — order tetap terkonfirmasi;
  tagihan QRIS muncul setelah kunci provider diisi.
- Fix sampingan: `t-esc` → `t-out` di template (Odoo 20 me-render `t-esc` sebagai kosong);
  CSV akses `ir.model.access.csv` → `ir.access.csv` (Odoo 20 hanya punya model `ir.access`);
  `namlah_theme/security/ir.access.csv` dikonversi (ditemukan saat instalasi — file lama
  `ir.model.access.csv` mati, tidak direferensikan manifest).
- **Insiden 404 (±19:2x–19:33)** — dua manifest (`namlah_api`, `namlah_jastip`) tertulis
  ulang dengan **UTF-8 BOM** (`Set-Content -Encoding UTF8` di PowerShell 5.1); Odoo gagal
  memuat keduanya → 404 di `/jastip`, `/api/jastip/*`, `/api/catalog/jastip`. Diperbaiki:
  manifest ditulis ulang tanpa BOM; service restart; semua 200 kembali.
- **`ir_asset` #132 (`namlah_pin.css` dari modul `namlah_portal_auth` yang TIDAK ter-install)
  di-nonaktifkan** (`active=false`) — path CSS itu membuat semua halaman web 500 (error di
  `web.frontend_layout`). Bukan milik modul ini; bila `namlah_portal_auth` terpasang dengan
  benar nanti, biarkan nonaktif atau aktifkan manual.

## 9. Yang belum / fase berikutnya

1. **Produk Mr DIY/Indomaret riil** — impor kurasi (butuh keputusan legal soal pemakaian
   data/harga/gambar pihak ketiga; lihat catatan legal `PRODUK-KATALOG-2026-11-16.md` §3-P2).
2. **Izin toko riil** — Mr DIY & Indomaret **belum** MOU; manfaatkan gerbang: tanpa lisan
   tertulis, toko DEMO tetap nonaktif. Hubungi toko / legal untuk mencatat izin (F0 item).
3. **Xendit prepaid — kunci provider belum diisi**. Modul `payment_xendit` terpasang & ter-link ke order (jalan tanpa kunci: status `error`, order tetap terkonfirmasi). Yang tersisa: `secret_key`, `webhook_token`, publikasi provider, arahkan webhook ke domain (lokal.or.id/nasional), dan uji 1 transaksi nyata Rp 5.000. Selisih struk vs estimasi: proses manual (tagih/refund) — kebijakan & batas atas di bawah ini.
4. **Flutter app (`namlah_app`)** — tab Jastip + wiring ke `/api/jastip/*` belum dibuat
   (tampilan customer ada di `apps/namlah_customer`, hasil promosi dari `archive/namlah-customer`).
5. **Settlement kurir** — `fee_antar` jadi `x_namlah_fare` (masuk KPI `fareToday`); payout
   otomatis belum ada.
6. **Harga estimasi** — re-sync dari sumber berkala (fase 2+); selama tidak disync, selalu
   tampilkan "estimasi — final struk" di app.
7. `namlah_stage` **rusak** (tabel `x_namlah.article*`, `x_namlah.koloni.dashboard` hilang
   sebelum pekerjaan ini) — tidak disentuh; butuh keputusan restore dari dump bila ingin dipakai.

## 10. Keputusan owner yang masih dibutuhkan

1. Fee final: Rp 10.000 + Rp 5.000 flat? perlu `fee_jastip_percent`? Naik/turun per kota?
2. Model transaksi: sekarang **`both`** (COD & prepaid sama-sama bisa dipilih). Mau dikembalikan ke COD saja atau prepaid saja? Jika tetap `both`, putuskan batas atas prepaid & prosedur penagihan/refund selisih otomatis (fase 3).
3. Batas order Rp 5.000.000 — setuju?
4. Izin yang ditargetkan: lisan dulu (dicatat) atau langsung berusaha tertulis/MOU per gerai?
   Siapa yang menghubungi Mr DIY / Indomaret / head office mereka?
5. Apakah kurir jastip = kurir eksisting koloni (koloni toko), atau role baru `jastip`?
   (Sekarang: role kurir koloni toko menerima job kind `jastip` — paling minim perubahan.)
6. Nama fasilitas di app: "Jastip" / "Titip" / "Beli Dulu"? (Istilah & label di menu sudah
   "Jastip"; tinggal ganti string.)
7. Saat produk riil diimpor: markup estimasi atau lepas tanpa markup (transparansi penuh)?

## 11. Backup & rollback

- Dump sebelum instal: `<backup_dir>/backup-pre-jastip-20261117-020328-namlah.dump`
  (dan `-namlah_stage-…dump`) · dump pra-perbaikan katalog: `backup-pre-produkfix-…dump` ·
  dump penulisan config/prepaid: `backup-jastiptest-20261117-022529.dump` (salinan uji,
  **telah dihapus** bersama DB `namlah_jastip_test`).
- Rollback instalasi (opsional): `-u namlah_jastip` tidak bisa uninstall otomatis dari CLI;
  rollback = restore dump `backup-pre-jastip-20261117-020328-namlah.dump` dengan
  `pg_restore --clean --if-exists` + restart service. **Hati-hati:** semua data pasca-install
  (termasuk SO jastip uji) hilang — pastikan tidak ada data penting sebelum rollback.
- Menghapus demo: menu **Submission Produk** / **Submission Produk** → filter `DEMO` → hapus;
  toko demo → **Toko Jastip** → nama mengandung `[DEMO]` → hapus/arsipkan.
