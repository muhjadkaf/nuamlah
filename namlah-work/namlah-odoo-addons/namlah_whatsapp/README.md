# Namlah WhatsApp — Lokalmart (`namlah_whatsapp`)

Konektor **Meta WhatsApp Cloud API** resmi untuk Odoo 20 Community. Melaporkan
status pesanan & aktivitas task/koloni ke pelanggan dan para semut.

## Cakupan

| Event | Kapan | Penerima |
|---|---|---|
| Quotation terkirim (`state=sent`) | saat "Mark as Quotation Sent" | Pelanggan (partner_id order) |
| Pesanan dikonfirmasi (`state=sale`) | saat Konfirmasi | Pelanggan |
| Pesanan selesai (`state=done`) | saat lock/done | Pelanggan |
| Pesanan dibatalkan (`state=cancel`) | saat Cancel | Pelanggan |
| Tombol **Kirim WA** di sale.order | manual | Pelanggan |
| Semut ditugaskan ke task | `user_ids` berubah | Assignee yang baru |
| Task masuk stage fold (selesai) | `stage_id` → fold | Semua assignee |
| Tombol **Kabari WA** di task | manual | Semua assignee |

Isi pesan quotation/order menyertakan daftar item + **diskon per baris** (harga promo) dan
total — cocok untuk berbagi *promo quotation* langsung ke pelanggan.

## Instalasi (lokal)

```powershell
# 1. stop server Odoo dulu bila perlu (Ctrl+C), lalu:
& "C:\Users\semua\odoo\venv\Scripts\python.exe" "C:\Users\semua\odoo\venv\Scripts\odoo" `
  -c "C:\Users\semua\odoo\odoo.conf" -d namlah -i namlah_whatsapp --test-enable --stop-after-init

# 2. restart server
& "C:\Users\semua\odoo\venv\Scripts\python.exe" "C:\Users\semua\odoo\venv\Scripts\odoo" -c "C:\Users\semua\odoo\odoo.conf"
```

## Konfigurasi (General Settings ▸ WhatsApp Namlah)

1. **Mode simulasi (dry-run)** aktif secara default — tidak ada jaringan yang dihubungi;
   semua pesan tercatat di menu **Namlah Koloni ▸ WhatsApp Log** (status Dilewati/`dry_run`).
2. Isi kredensial dari Meta Business ▸ WhatsApp ▸ API Setup:
   - **Phone Number ID** — ID nomor pengirim terdaftar.
   - **Access Token** — sebaiknya *System User token* (permanen), bukan token temporer 24 jam.
3. **Cakupan penerima**: `all` = semua partner dengan nomor WA; `opt_in` = hanya partner
   dengan centang *Namlah WA Opt-in* (form Partner / menu Kontak).
4. Nomor tujuan dinormalisasi otomatis ke format 62 (0812… → 62812…). Override per partner
   lewat field **No. WhatsApp (override)**; bila kosong, field **Phone** yang dipakai
   (Odoo 20 tidak lagi punya field `mobile` di `res.partner`).
5. Matikan **Mode simulasi** → kirim sungguhan.

## Template vs teks bebas (penting di Meta)

- Pesan **prakarsa bisnis** (notifikasi otomatis) di luar jendela 24 jam wajib memakai
  **message template yang sudah di-approve**, dan bersifat *utility* (bukan promosi).
- Cara termudah: approve satu template generik berisi satu variabel, mis.
  `Namlah Lokalmart: {{1}}` (kategori Utility, bahasa Indonesia), isi `Nama template`
  + `Bahasa template` di Settings. Seluruh teks pesan akan dikirim sebagai `{{1}}`.
- Tanpa template, teks bebas dikirim apa adanya — Meta akan menolak dengan error
  `131047` (re-engagement required) di luar jendela 24 jam. Gagal ini tercatat di WhatsApp Log.
- Promo quotation sebaiknya tetap terkirim: pelanggan yang pernah chat dalam 24 jam
  bisa menerima teks bebas; selain itu pakai template.

## Observabilitas

- Menu **Namlah Koloni ▸ WhatsApp Log**: semua percobaan kirim (sent/skipped/failed + error).
- Catatan chatter otomatis di dokumen sumber: `📲 WhatsApp: X terkirim, Y dilewati, Z gagal`.
- Error Meta umum: `190` (token salah/kadaluarsa), `131047` (perlu template), `131026`
  (nomor tidak terdaftar WA), `131048` (limit).

## Struktur

- `services/whatsapp_client.py` — client Graph API + normalisasi nomor.
- `services/whatsapp_sender.py` — resolve penerima, hormati cakupan, tulis log + chatter.
- `models/sale_order.py` — hook `write(state)` + tombol `action_send_whatsapp`.
- `models/project_task.py` — hook `write(stage_id/user_ids)` + tombol `action_send_whatsapp`.
- `x_namlah.whatsapp.message` — model log (mail.thread).
