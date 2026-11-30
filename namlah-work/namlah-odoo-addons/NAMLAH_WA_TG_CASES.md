# Namlah — Katalog Kasus Kirim WA & Telegram

Daftar **semua** tempat data dikirim ke WhatsApp / Telegram di ekosistem Namlah
(`namlah_whatsapp`, `namlah_telegram`, `namlah_email`, `namlah_catalog`, portal),
beserta **template pesannya apa adanya** (verbatim dari kode), siapa penerimanya,
dan bagaimana log/persetujuannya.

Legenda:
- **Tujuan** = `purpose` pada `x_namlah.telegram.message` (Telegram saja; WA tidak punya field purpose).
- Semua pengirim **tidak pernah melempar exception** — kegagalan dicatat di log.
- Status log yang umum: `sent` | `failed` | `skipped` (dengan `error`: `dry_run`, `no_phone`, `opt_out`, `no_chat`, `belum_terhubung`, `bot_disabled`, `not_configured`, `wa_disabled`).
- **Dry-run** aktif default di kedua modul (tidak ada jaringan yang dihubungi).

---

## A. WhatsApp — `namlah_whatsapp`

Konektor **Meta WhatsApp Cloud API** (Graph API). Setting: *General Settings ▸ WhatsApp Namlah*.
Cakupan penerima: `all` | `opt_in` (hanya partner dengan **Namlah WA Opt-in**).
Nomor dinormalisasi ke `62…` (`0812… → 62812…`). Override per partner: field
**No. WhatsApp (override)**; fallback field **Phone**.

### Case WS-01 — Pesanan berubah status → pelanggan (otomatis)
- **Trigger:** `sale.order.write()` dengan nilai `state` berubah ke `sent | sale | done | cancel`.
- **Penerima:** `partner_id` order (pelanggan).
- **Jenis:** notifikasi otomatis (utility).
- **Template** (`_namlah_wa_order_text`, otomatis):

  ```
  <jika state = sent|draft>
  Halo {sapaan}, berikut rincian penawaran *{order_name}* dari Namlah Lokalmart:

  - 2x Gula Pasir 1kg (diskon 10%)
  ...
  (maks. 8 baris + "... +N item lainnya")

  Total: *Rp 30.000*

  Balas WA ini atau datang ke kasir untuk memproses pesanan.

  [opsional] Koloni: {koloni_code}

  <jika state = sale|done|cancel>
  Halo {sapaan}, pesanan *{order_name}* {label}.

  - 2x Gula Pasir 1kg (diskon 10%)
  ...

  Total: *Rp 30.000*

  <jika state = sale:> Terima kasih! Pesanan sedang kami proses.

  [opsional] Koloni: {koloni_code}
  ```

  `{label}`: `sent` = "penawaran terkirim" · `sale` = "dikonfirmasi" · `done` = "selesai" · `cancel` = "dibatalkan"
  `{sapaan}` = `partner.x_namlah_nama_sapaan` → fallback `partner.name` → `'Kakak'`.

### Case WS-02 — Tombol **Kirim WA** di form `sale.order` (manual)
- **Lokasi:** tombol header `sale.order` → `action_send_whatsapp()`.
- **Penerima:** pelanggan order.
- **Template:** sama dengan WS-01 + baris tambahan di akhir: `(pesan dikirim manual dari Odoo)`.
- Setelah kirim: toast `X terkirim · Y dilewati · Z gagal` dan catatan chatter `📲 WhatsApp: …`.

### Case WS-03 — Semut ditugaskan ke task → assignee baru (otomatis)
- **Trigger:** `project.task.write({'user_ids': …})` — hanya user yang **baru** masuk.
- **Penerima:** partner dari user-user baru.
- **Template:**

  ```
  Halo! Anda ditugaskan task *{task_name}* di project "{project_name}".
  Cek detailnya di aplikasi/Odoo Namlah.
  ```

### Case WS-04 — Task masuk stage *fold* (selesai) → semua assignee (otomatis)
- **Trigger:** `project.task.write({'stage_id': …})` dan stage `fold = True`.
- **Penerima:** semua assignee task.
- **Template:** `Task *{task_name}* masuk stage '{stage_name}' (selesai).`

### Case WS-05 — Tombol **Kabari WA** di form `project.task` (manual)
- **Lokasi:** tombol header `project.task` → `action_send_whatsapp()`.
- **Penerima:** semua assignee task.
- **Template** (`_namlah_wa_task_text(manual=True)`):

  ```
  Update task *{task_name}* (project "{project_name}"):
  - Stage: {stage_name}
  [- Proof: {proof_status}]   (bila != none)
  [- Plan: {plan_code}]       (bila terisi)
  [- Koloni: {koloni_code}]   (bila terisi)
  (pesan dikirim manual dari Odoo)
  ```

### Case WS-06 — Usulan produk baru masuk kurasi → Ratu (otomatis)
- **Trigger:** `x_namlah.product.submission` membuat task kurasi (`_namlah_ensure_task`).
- **Penerima:** assignee task (`assignees.mapped('partner_id')`) → fallback submitter.
- **Template:**

  ```
  Usulan produk baru "{nama_produk}" di koloni {koloni_code} menunggu validasi ratu.
  Cek task "Kurasi: {nama_produk}" di Project.
  ```

### Case WS-07 — Log & consent
- Semua percobaan tercatat di **Namlah Koloni ▸ WhatsApp Log** (`x_namlah.whatsapp.message`)
  dengan `res_model`, `res_id`, `phone`, `state`, `error`, `message_id`.
- Mode `opt_in`: partner tanpa centang *Namlah WA Opt-in* → `skipped` / `opt_out`.
- Catatan chatter otomatis di record sumber: `📲 WhatsApp: X terkirim, Y dilewati, Z gagal`.

---

## B. Telegram — `namlah_telegram`

Bot **Telegram Bot API** (`api.telegram.org`). Setting: *General Settings ▸ Telegram Namlah*.
Hanya bisa mengirim ke `chat_id` yang **pernah /start** ke bot (proses linking di
`/namlah/telegram/link` wajib dulu). Log: `x_namlah.telegram.message`.

### Case TG-01 — Pesanan berubah status → pelanggan (otomatis)
- **Trigger:** `sale.order.write()` state → `sent | sale | done | cancel`.
- **Penerima:** `partner_id` order (yang sudah terhubung ke bot).
- **Tujuan** (purpose): `notification`.
- **Template** (`_namlah_tg_order_text`): sama dengan WS-01, dengan dua perbedaan:
  - `Balas pesan ini atau datang ke kasir…` (bukan "Balas WA ini")
  - catatan manual: `_(pesan dikirim manual dari Odoo)_` (Markdown miring)

### Case TG-02 — Tombol **Kirim Telegram** di form `sale.order` (manual)
- **Lokasi:** tombol header `sale.order` → `action_send_telegram()`.
- **Template:** TG-01 + `_(pesan dikirim manual dari Odoo)_`. Toast: `X terkirim · Y dilewati · Z gagal`.

### Case TG-03 — Semut ditugaskan ke task → assignee baru (otomatis)
- **Trigger:** `project.task.write({'user_ids': …})` — user baru saja.
- **Penerima:** partner user-user baru.
- **Tujuan:** `notification`.
- **Template:**

  ```
  Halo! Anda ditugaskan task *{task_name}* di project "{project_name}".
  Cek detailnya di aplikasi/Odoo Namlah.
  ```

### Case TG-04 — Task masuk stage *fold* → semua assignee (otomatis)
- **Trigger:** `project.task.write({'stage_id': …})` + stage fold.
- **Penerima:** semua assignee.
- **Template:** `Task *{task_name}* masuk stage '{stage_name}' (selesai).`

### Case TG-05 — Tombol **Kabari Telegram** di form `project.task` (manual)
- **Lokasi:** tombol header `project.task` → `action_send_telegram()`.
- **Template** (`_namlah_tg_task_text(manual=True)`):

  ```
  Update task *{task_name}* (project "{project_name}"):
  - Stage: {stage_name}
  [- Proof: {proof_status}]
  [- Plan: {plan_code}]
  [- Koloni: {koloni_code}]
  _(pesan dikirim manual dari Odoo)_
  ```

### Case TG-06 — PIN LokalMart dikirim saat linking & `/pin` (via bot)
- **Trigger:** customer registrasi → diarahkan ke bot → `/start <kode>`;
  perintah `/pin` (kirim ulang kapan pun); `/pin` saat lupa.
- **Penerima:** partner yang di-link saat itu.
- **Tujuan:** `otp`.
- **Template** (isi **tidak disimpan** di log — di-redaksi demi keamanan):

  ```
  PIN LokalMart Anda: {pin}
  Login: nomor telepon Anda
  Jangan sebarkan PIN ini. Kirim ulang kapan pun lewat /pin.
  ```

- Log tercatat sebagai `PIN LokalMart (login)` / `PIN LokalMart dikirim (isi pesan disembunyikan demi keamanan).`

### Case TG-07 — OTP pemulihan (reset PIN / password / verifikasi email) via bot
- **Trigger:** `namlah.email.otp.send(...)` dengan `channel=telegram`
  (dari halaman pemulihan / verifikasi email).
- **Penerima:** partner terhubung (chat_id dari akun).
- **Tujuan:** `otp`.
- **Template** (`_send_telegram_otp`; `{label}` = `Verifikasi Email` | `Atur Ulang PIN` | `Atur Ulang Password`):

  ```
  🔐 *Namlah — {label}*

  Kode OTP Anda: *{code}*

  Berlaku {OTP_TTL_MINUTES} menit, hanya sekali pakai.
  Jangan bagikan ke siapa pun — tim Namlah tidak pernah meminta kode ini.
  Jika Anda tidak meminta, abaikan pesan ini.
  ```

  (`OTP_TTL_MINUTES` = 10 · cooldown kirim ulang 60 detik · maks 5 percobaan.)

### Case TG-08 — Konfirmasi pesanan dari **Telegram Mini App** → pembeli (otomatis)
- **Trigger:** `POST /namlah/telegram/app/api/checkout` (checkout berhasil).
- **Penerima:** partner (diidentifikasi dari `init_data` Telegram).
- **Tujuan:** `notification`.
- **Template:**

  ```
  ✅ Pesanan *{order_name}* tercatat!
  {N} jenis item — total *Rp {total}*
  Kami proses segera. Terima kasih sudah berbelanja di Namlah!
  ```

### Case TG-09 — CS bot AI (incoming, bukan kirim)
- Pelanggan tanya langsung ke bot (`/tanya` atau teks bebas) → dijawab Gemini/CS AI.
- Bukan kasus kirim; tidak menghasilkan `x_namlah.telegram.message` arah `out` dari record.

---

## C. Share-link (bukan API kirim) — portal

### Case SH-01 — "Bagikan via WhatsApp" struk (Member Portal)
- **Lokasi:** halaman struk `namlah_portal_member` → tombol dengan `href=wa.me/{phone}?text=…`.
- **Penerima:** pelanggan (dibuka di perangkatnya, pre-filled).
- **Template:**

  ```
  *STRUK - Namlah Lokalmart*
  No: {order_name}
  Pembeli: {customer_name}

  2 x Gula Pasir 1kg = Rp 30.000
  ...

  *TOTAL: {Rp …}*
  Pembayaran: {tunai/transfer/QRIS}
  ```

### Case SH-02 — "Kirim via WhatsApp" struk kasir (Kasir Portal)
- **Lokasi:** halaman struk kasir → `wa.me/{phone}?text=…`.
- **Template:**

  ```
  *STRUK KASIR - Namlah Lokalmart*
  Agen: {agent_name} ({semut_id})
  No: {order_name}
  Pembeli: {customer_name|Walk-in}

  2 x Gula Pasir 1kg = Rp 30.000

  *TOTAL: {Rp …}*
  Pembayaran: {payment}
  {note_lines}
  ```

---

## D. Ringkasan matriks

| ID | Kanal | Trigger | Ke mana | Penerima | Tujuan/purpose | Manual? |
|----|-------|---------|---------|----------|----------------|---------|
| WS-01 | WA | `sale.order.state` berubah | Pelanggan | `partner_id` | — | Otomatis |
| WS-02 | WA | tombol **Kirim WA** (sale.order) | Pelanggan | `partner_id` | — | Manual |
| WS-03 | WA | `user_ids` task berubah | Semut baru | assignee baru | — | Otomatis |
| WS-04 | WA | `stage_id` task → fold | Semua assignee | assignees | — | Otomatis |
| WS-05 | WA | tombol **Kabari WA** (project.task) | Semua assignee | assignees | — | Manual |
| WS-06 | WA | usulan produk masuk kurasi | Ratu | assignee task/submitter | — | Otomatis |
| TG-01 | TG | `sale.order.state` berubah | Pelanggan (linked) | `partner_id` | notification | Otomatis |
| TG-02 | TG | tombol **Kirim Telegram** | Pelanggan (linked) | `partner_id` | notification | Manual |
| TG-03 | TG | `user_ids` task berubah | Semut baru (linked) | assignee baru | notification | Otomatis |
| TG-04 | TG | `stage_id` task → fold | Semua assignee (linked) | assignees | notification | Otomatis |
| TG-05 | TG | tombol **Kabari Telegram** | Semua assignee (linked) | assignees | notification | Manual |
| TG-06 | TG | registrasi `/start <kode>`, `/pin` | Customer (linked) | partner saat itu | otp | Otomatis |
| TG-07 | TG | OTP reset/verifikasi | Pembeli (linked) | partner pemilik akun | otp | Otomatis |
| TG-08 | TG | checkout Mini App berhasil | Pembeli (linked) | partner (init_data) | notification | Otomatis |
| SH-01 | WA link | struk member | Pelanggan | perangkat pelanggan | — | Manual (share) |
| SH-02 | WA link | struk kasir | Pelanggan | perangkat pelanggan | — | Manual (share) |

Catatan:
- Telegram **wajib** linking (`x_namlah_telegram_chat_id`) — bezit `belum_terhubung` bila belum.
- WA bisa berjalan tanpa linking asal partner punya nomor (+ opt-in bila `send_mode=opt_in`).
- Template di luar jendela 24 jam WA wajib pakai **template Meta yang di-approve** (di field
  `namlah_whatsapp.template_name`), atau Meta menolak `131047`.
