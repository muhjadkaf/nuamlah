# `Log WhatsApp` — Arsitektur & Review

> Status: teruji sebagian
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Log WhatsApp` |
| Kategori | `Kurasi` |
| Role yang melihat | `ratu`, `admin` (UI juga membatasi kelola ke ratu/admin, `whatsapp_log_screen.dart:14,62`) |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/whatsapp_log_screen.dart` |
| Layar turunan | tidak ada (satu layar daftar + dialog aksi) |

## 2. Perilaku semestinya

- **Happy path:** Ratu/admin membuka menu → daftar 50 log terakhir tampil → memilih log untuk retry, ubah status/catatan, atau hapus; tombol kirim manual mengirim pesan WhatsApp ke nomor tertentu → entri log baru dibuat.
- **Empty state:** Belum ada log → widget `EmptyState` tampil.
- **Error state:** `fetchWhatsappLogs` melempar `Exception` dari `error` server dan ditampilkan sebagai teks ramah (`whatsapp_log_screen.dart:53-58`); mutasi (retry/update/delete/send) mengembalikan string error alih-alih melempar, lalu ditampilkan sebagai pesan gagal.
- **Batas kewenangan:** Anggota biasa tidak melihat menu; handler memakai guard `peran=['member'], scope=['koloni']` dengan pembatasan internal di `admin.py`. Hanya ratu/admin yang boleh mengirim manual dan mengubah/menghapus log.

## 3. Arsitektur (alur data)

```text
UI widget (WhatsAppLogScreen)
  → ApiClient.fetchWhatsappLogs / retryWhatsappLog / updateWhatsappLog / deleteWhatsappLog / sendWhatsappMessage
  → GET   /api/whatsapp/logs[?limit=&koloniCode=]
  → POST  /api/whatsapp/logs/<id>/retry
  → PATCH /api/whatsapp/logs/<id>
  → DELETE /api/whatsapp/logs/<id>
  → POST  /api/whatsapp/send
  → namlah_api/controllers/admin.py
  → model log WhatsApp (namlah_whatsapp) → gateway WhatsApp eksternal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/whatsapp_log_screen.dart:47,110,151,176,208` | daftar + retry/update/delete/send |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:413-513` | 5 method klien |
| Route | `GET /api/whatsapp/logs` | `peran=['member'], scope=['koloni']`, `admin.py:164` |
| Route | `POST /api/whatsapp/logs/<int:log_id>/retry` | `admin.py:199` |
| Route | `PATCH /api/whatsapp/logs/<int:log_id>` | `admin.py:260` |
| Route | `DELETE /api/whatsapp/logs/<int:log_id>` | `admin.py:301` |
| Route | `POST /api/whatsapp/send` | `admin.py:326` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/admin.py:164,199,260,301,326` | guard deny-by-default + hak ratu/admin |
| Model | log WhatsApp (`namlah_whatsapp` / models terkait) | status, note, nomor, koloni |
| Eksternal | gateway WhatsApp (nomor tujuan; jangan dicatat di doc) | dikirim via server, bukan dari Flutter langsung |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/whatsapp/logs` | `limit` (default 50), opsional `koloniCode` | `ok`, `logs[]` | `401/403` + `error` |
| `POST /api/whatsapp/logs/<id>/retry` | opsional `note` | `ok`, log diperbarui | `403`, `404`, error gateway |
| `PATCH /api/whatsapp/logs/<id>` | `status`, opsional `note` | `ok` | `403`, validasi status |
| `DELETE /api/whatsapp/logs/<id>` | `id` di path | `ok` | `403`, `404` |
| `POST /api/whatsapp/send` | `phone`, `message`, opsional `koloniCode` | `ok`, `id` log baru | `403`, nomor/validasi pesan, error gateway |

> Nomor telepon dan isi pesan adalah data sensitif; jangan menyimpan contoh nyata di dokumentasi atau log.

## 5. Prasyarat & konfigurasi

- Seed/data minimum: akun `ratu`/`admin` aktif, koloni bersesuaian, dan minimal satu log untuk menguji retry/update/delete.
- Parameter `ir.config_parameter`: kredensial/gateway WhatsApp (nama saja; nilai tidak dicantumkan di sini).
- Layanan eksternal: gateway WhatsApp yang dipanggil Odoo; Flutter tidak menyimpan kredensial gateway.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/whatsapp_log_screen.dart:14,47,110,151,176,208` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:413-513` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/admin.py:164,199,260,301,326` |
| Inventaris | `scripts/api_route_inventory.json:17,27,37,47,57` |
| Commit terakhir terkait | tidak tersedia (workspace bukan git repo) |
| Status | teruji sebagian |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — endpoint `whatsapp/logs` OK; retry/update/delete dan kirim manual belum diuji. |

## 7. Gap, risiko & keputusan owner

- Gap dokumentasi: dokumen `../FULL-FEATURE-PLAN-2026-11-16.md:22` masih menandai WhatsApp dengan ❌, padahal matriks (`../MENU-MATRIX.md`) menyebut kode kini punya 5 API aktif untuk menu ini dan audit `../WEBAPP-AUDIT-20261116.md:106` hanya melihat 4 entri. Dokumen lama perlu direvisi.
- Hitungan API (dikoreksi 2026-11-27): **5 API aktif** — `GET /api/whatsapp/logs`, `POST /api/whatsapp/logs/<id>/retry`, `PATCH /api/whatsapp/logs/<id>`, `DELETE /api/whatsapp/logs/<id>`, `POST /api/whatsapp/send` (`fase1_parity.dart:413-513`, `admin.py:164-326`, inventaris 5 entri). Angka 6 adalah catatan historis doc 16 Nov, bukan jumlah route aktif.
- Risiko: Pengiriman manual dapat dikirim ke nomor salah bila validasi `phone` longgar; pastikan nomor dinormalisasi di server dan audit trail tetap lengkap.
- Risiko: Retry dapat mengirim duplikat bila pengguna menekan berkali-kali; perlu proteksi status/idempotensi di server.
- Perlu keputusan owner: hitungan API sudah dikoreksi menjadi 5 aktif di matriks dan doc ini (angka 6 historis doc 16 Nov); tentukan apakah tombol kirim manual tetap dipertahankan untuk ratu/admin.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `ratu`/`admin` → daftar log tampil (atau empty state) tanpa error.
- [ ] Empty state tampil bila belum ada log.
- [ ] Aksi utama berhasil: retry satu log gagal → status berubah; update catatan → tersimpan; hapus → hilang dari daftar.
- [ ] Kirim pesan manual → entri log baru muncul dengan status terkirim.
- [ ] Origin/role jahat ditolak (`403`) saat mencoba mutasi log sebagai anggota biasa.
- [ ] Tidak ada error baru di log Odoo/tunnel gateway.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md) — status & catatan 5 API aktif (angka 6 historis doc 16 Nov).
- [`../FULL-FEATURE-PLAN-2026-11-16.md`](../FULL-FEATURE-PLAN-2026-11-16.md) — penanda ❌ yang sudah basi.
- [`../WEBAPP-AUDIT-20261116.md`](../WEBAPP-AUDIT-20261116.md) — temuan historis 4 entri.
- `scripts/api_route_inventory.json` — 5 entri route WhatsApp.
