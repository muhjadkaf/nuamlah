# Namlah Membership — Activation Workflow

Modul Odoo 20 untuk ADR-002 D3/D5/D7: `x_namlah.membership` bukan lagi sekadar
flag `x_active`, melainkan **activation gate** untuk Semut-ID dan role-ID.

## Dependensi

`namlah_core`, `namlah_hr`, `namlah_project`, `namlah_accounting`, `namlah_security`.
**Tidak** bergantung pada `namlah_api` maupun `namlah_qr` (hindari circular).
Fitur QR dipanggil dinamis lewat `env.get('x_namlah.qr')` + `hasattr`, sehingga
modul tetap aman bila `namlah_qr` belum terpasang.

## Alur

1. `request_semut(vals)` / `request_koloni(vals)` → membership `pending`.
   `request_koloni` membuat `hr.department` (`x_namlah_status='draft'`, nonaktif)
   dan `res.partner` koloni; department/user/role **tidak** diaktifkan di sini.
2. `action_activate()` → hanya menulis `x_status='active'` bila `_gates_status()`
   mengembalikan `ready=True`.
3. `action_approve(note=None)` / `action_reject(note=None)` → audit keputusan.
   Saat approve koloni: department aktif, analytic dibuat via
   `_namlah_ensure_analytic_for_code()`, grup `group_namlah_ratu` diberikan ke
   founder, role `ratu` ditulis ke employee/partner, lalu hook QR
   `_ensure_role_qr` dipanggil bila tersedia.
4. `action_renew()` → konfirmasi Semut-ID/role-ID, perpanjang `x_valid_until`
   sesuai `x_membership_months` template, reset pengingat.
5. Cron: `cron_membership_reminder()` (bulanan, WA/Telegram best-effort) dan
   `cron_membership_renewal_state()` (harian, `valid|due|expired`; expired
   mencabut role ke `member` dan menonaktifkan QR via hook dinamis).

## Gate (`_gates_status()`)

| Gate | Lulus bila |
| --- | --- |
| `fee` | `x_fee_mode='free'` / tanpa nominal, **atau** ada invoice `posted` + lunas di **satu ledger** (`company_id = env.company`) dengan `analytic_distribution` koloni dari `account.move._namlah_analytic_distribution(code)`. |
| `course` | `slide.channel.partner.member_status='completed'` untuk channel sesuai `x_course_code` / `ROLE_COURSE_MAP` (nama channel, bukan ID). |
| `approval` | Mode `none` lolos; selain itu wajib ada `x_approved_by_id` + `x_approved_at`. |
| `ready` | Ketiga gate di atas true. |

Semua method idempoten. Hak keputusan dicek sebelum `sudo()`: admin/system untuk
`x_approval_mode='admin'`; Ratu (koloni sendiri) atau admin untuk mode `ratu` /
`ratu_or_admin`. ACL memakai `x_namlah_koloni_code` pada `hr.department`,
bukan `company_ids` (D1: satu ledger).

## Asumsi

- Field skema `x_kind`, `x_template_id`, `x_fee_mode`, `x_valid_until`, dll.
  (ADR-002 §5) dibuat oleh Agen A di `namlah_core`/modul schema; semua write
  difilter lewat `_fields` agar modul tetap bisa diinstall sebelum skema itu ada.
- Nama field template mengikuti ADR-002 §5 (`x_membership_fee_mode`,
  `x_course_code`, `x_approval_mode`, `x_membership_months`,
  `x_koloni_role_code`).
- Nama channel e-learning disalin dari `namlah_api/controllers/helpers.py`
  agar tidak perlu dependency ke modul API.
- QR role (`_ensure_role_qr`, `_revoke_role_qr`, `_disable_role_qr`) akan
  disediakan modul QR; bila belum ada, hook dilewati tanpa error. Saat ini
  `namlah_qr` hanya punya `_ensure_role_qr`, sehingga expired mencabut akses
  lewat role `member` (pemindaian QR tetap memeriksa status membership live
  sesuai D7) dan tidak mencabut QR secara permanen.
- `ir.config_parameter`: `namlah.membership.reminder_whatsapp` / `_telegram`
  (default aktif), `namlah.membership.due_days` (default 30).

## Test

`tests/test_membership_activation.py` adalah test unit **statis** (stub `odoo`,
tanpa DB/live server): menguji `_gates_status` + aktivasi, approval koloni
(termasuk idempotensi dan penolakan Ratu untuk mode `admin`), cron reminder
(WA/Telegram best-effort), dan pencabutan role saat expired.

```bash
python -m unittest discover -s namlah-odoo-addons/namlah_membership/tests -p 'test_*.py' -v
python -m py_compile namlah-odoo-addons/namlah_membership/models/x_namlah_membership.py
```
