# `E-Wallet` — Arsitektur & Review

> Status: Bergantung data/role
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## Label status (pakai persis)

| Label | Arti |
| --- | --- |
| `API lengkap, belum diuji live` | UI + method klien + route backend ditemukan oleh audit statis; smoke test per role belum tercatat. |
| `API lengkap, teruji live` | Ada bukti smoke test tanggal tertentu di `../MENU-SMOKE-YYYY-MM-DD.md`. |
| `Bergantung data/role` | Kode ada; perilaku bergantung seed, koloni, atau role tertentu. |
| `Alias menu lain` | Tidak punya layar sendiri; membuka menu lain. |
| `Statis/simulasi` | Tidak memakai Odoo; data lokal atau iframe simulasi. |
| `Gap teridentifikasi` | Ada ketidaksesuaian kode/kontrak yang belum diperbaiki. |

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `E-Wallet` |
| Kategori | `Niaga` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/ewallet_screen.dart` |
| Layar turunan | dialog ajukan top-up, dialog alasan penolakan, widget `_TopupTile` (file yang sama) |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → saldo, mutasi, dan "permintaan saya" dimuat → ajukan top-up minimal Rp 10.000 → status `pending` → kasir/agen/ratu/admin menyetujui → saldo bertambah dan mutasi tampil.
- **Empty state:** Belum ada mutasi/top-up → daftar kosong; antrean persetujuan hanya dimuat bila `wallet.canApprove`.
- **Error state:** `403` "Khusus kasir/agen/Ratu/admin." bila role mencoba `scope=queue`, approve, atau reject. Top-up gagal menampilkan `res.error`.
- **Batas kewenangan:** Semua role boleh melihat saldo sendiri dan mengajukan top-up. Hanya `kasir`, `agen`, `ratu`, `admin` yang boleh menyetujui/menolak; admin punya cakupan lebih luas pada antrean.

## 3. Arsitektur (alur data)

```text
UI widget (EwalletScreen)
  → ApiClient.fetchWallet
  → GET /api/wallet
  → wallet.py (NamlahWalletApi)
  → loyalty.card (program_type='ewallet') + res.partner

UI widget (EwalletScreen)
  → ApiClient.fetchWalletHistory / fetchTopups
  → GET /api/wallet/history · GET /api/wallet/topups?scope=mine|queue
  → wallet.py
  → loyalty.history + x_namlah.wallet.topup

UI widget (dialog top-up)
  → ApiClient.requestTopup
  → POST /api/wallet/topup
  → wallet.py
  → x_namlah.wallet.topup (status pending)

UI widget (tombol setujui/tolak)
  → ApiClient.approveTopup / rejectTopup
  → POST /api/wallet/topups/:id/approve · POST /api/wallet/topups/:id/reject
  → wallet.py
  → x_namlah.wallet.topup + loyalty.history + loyalty.card
  → tidak ada layanan eksternal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `ewallet_screen.dart:50-56,80,94,128,171-175` | saldo, mutasi, top-up, approve/reject |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/checkout_wallet.dart:63-131` | semua method wallet |
| Route | `GET /api/wallet`, `GET /api/wallet/history`, `GET /api/wallet/topups`, `POST /api/wallet/topup`, `POST /api/wallet/topups/:id/approve`, `POST /api/wallet/topups/:id/reject` | `peran=['member']`, `scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/wallet.py:107,115,128,162,194,211` | `_APPROVER_ROLES` di `:35` |
| Model | `loyalty.card`, `loyalty.history`, `x_namlah.wallet.topup`, `res.partner` | `wallet.py:52,70,144-155` |
| Eksternal | tidak ada | pembayaran kasir dicatat manual lewat top-up |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/wallet` | tanpa parameter | `wallet`, `canApprove` | `401/403` |
| `GET /api/wallet/history` | `limit` | `history[]` | `401/403` |
| `GET /api/wallet/topups` | `scope=mine` / `queue` | `items[]` | `403` bila queue bukan approver |
| `POST /api/wallet/topup` | `amount` ≥ 10.000, `note` opsional | `ok`, `topup` | `400` nominal; `403` sesi |
| `POST /api/wallet/topups/:id/approve` | tanpa body | `ok: true` | `403` role; `409` sudah diproses |
| `POST /api/wallet/topups/:id/reject` | `reason` opsional | `ok: true` | `403` role; `409` sudah diproses |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: `res.partner` dengan kartu loyalty `program_type='ewallet'`, akun approver aktif, dan koloni terhubung.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk saldo/top-up.
- Layanan eksternal: tidak ada. Mutasi API wajib membawa header `X-Namlah-Client` (`_decorators.py:95`).
- Minimal top-up divalidasi di UI (`ewallet_screen.dart:171-173`); batas server perlu verifikasi bila ada.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `ewallet_screen.dart:50-56,80,94,128,171-175,235-248` |
| Klien | `checkout_wallet.dart:63-131` |
| Route backend | `wallet.py:107,115,128,162,194,211` |
| Commit terakhir terkait | `39ce073` |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: tidak ada route yang hilang; status bergantung keberadaan approver dan kartu loyalty.
- Risiko: tanpa kasir/agen/ratu/admin aktif, top-up tetap `pending` dan saldo tidak berubah. Penolakan tanpa alasan membuat pengguna sulit melacak sebab.
- Perlu keputusan owner: tentukan SLA persetujuan, batas nominal server, dan apakah alasan penolakan wajib diisi.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (ajukan top-up, setujui/tolak sebagai approver).
- [ ] Origin/role jahat ditolak (`403`).
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md`](../AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md)
- [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md)
- `namlah-odoo-addons/namlah_wallet/README.md`
