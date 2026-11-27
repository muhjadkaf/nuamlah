# Namlah eWallet (`namlah_wallet`)

Saldo **E-Wallet pribadi** disimpan dengan fitur native Odoo *Coupons & Loyalty*
(modul `loyalty`), **bukan** jurnal akuntansi:

| Konsep Odoo | Isi |
|---|---|
| `loyalty.program` (program_type=`ewallet`) | Program **E-Wallet Namlah** (dibuat modul ini, `portal_visible`) |
| `loyalty.rule` | Beli produk *Top-up eWallet* → `reward_point_mode=money`, 1 poin = 1 IDR |
| `loyalty.reward` | Discount `per_point`, `discount=1`, applicability `order` (1 poin = Rp 1) |
| `loyalty.card` | Kartu per anggota Namlah (`partner_id`); `points` = saldo (computed dari history, 1 poin = 1 IDR) |
| `loyalty.history` | Buku besar mutasi (issued = top-up, used = pembayaran/penyesuaian) |

## Alur

1. **Lihat saldo/mutasi** — app `/app/` → menu **E-Wallet** → `GET /api/wallet`
   (kartu dibuat otomatis saat pertama dibuka, saldo 0) dan
   `GET /api/wallet/history`.
2. **Top-up via kasir/agen** — anggota ajukan `POST /api/wallet/topup`
   (`amount`, `note?`; nominal Rp 10 rb–Rp 100 jt, maks 1 antrean pending per
   anggota). Kasir/agen/Ratu/admin menyetujui di layar yang sama (section
   *Antrean Persetujuan*): `POST /api/wallet/topups/<id>/approve` →
   saldo masuk sebagai `loyalty.history` (`_adjust_points`), record
   `x_namlah.wallet.topup` → `approved` (idempotent, row lock `FOR UPDATE`).
   Tolak: `POST /api/wallet/topups/<id>/reject`.
3. **Bayar pesanan pakai saldo** — checkout dengan `paymentMethod='ewallet'`
   (app `/app/` → Checkout → E-Wallet). Syarat: saldo ≥ total order
   (**tidak** ada bayar parsial). Saat `action_confirm`, reward line E-Wallet
   dibuat (potongan sebesar total) dan saldo otomatis terpotong (saldo
   dipakai = potongan yang benar-benar terpakai).

## Model baru

`x_namlah.wallet.topup` (`mail.thread`): `partner_id`, `user_id`,
`x_koloni_code`, `amount`, `note`, `state` (pending/approved/rejected),
`reject_reason`, `approved_by`, `approved_at`, `card_id`.
ACL: user internal CRUD; portal read milik sendiri (semua mutasi lewat API sudo).

## Deploy

```powershell
& "C:\Users\semua\odoo\venv\Scripts\python.exe" "C:\Users\semua\odoo\venv\Scripts\odoo" `
  -c "C:\Users\semua\odoo\odoo.conf" -d namlah -i namlah_wallet --stop-after-init
# setelahnya restart service (auto via marker RESTART_ODOO_NAMLAH, atau Restart-Service NamlahOdoo)
```
