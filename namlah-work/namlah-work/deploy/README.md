# Deploy Namlah (self-hosted)

Ringkasan deployment yang dipakai di mesin lokal (`nml`) per 27 Nov 2026.

## Arsitektur

| Host | Tujuan | Upstream |
| --- | --- | --- |
| `nml.lokal.or.id` | Odoo DB `nml` (web + API) | `127.0.0.1:8071` |
| `app.lokal.or.id` | Flutter web superapp Namlah | `127.0.0.1:8085` → proxy `/api/` ke `8071` |
| `namlah.lokal.or.id` | PC lama (LAN pilot) | `192.168.3.6:8069` (dikembalikan 27 Nov 2026) |

`nml` dan `app` memakai tunnel Cloudflare khusus `nml-app`
(`f0bab5e8-6938-4d3e-94e0-de4e4e9dd509`), unit `deploy/cloudflared-nml.service`.
`namlah.lokal.or.id` tetap memakai tunnel lama `namlah`
(`0038b34c-2121-495c-ac1f-81d8fff0f345`) ke PC lama `192.168.3.6:8069`.
Semua memakai Public Hostname + CNAME proxied, bukan A record. Tunnel dipisah
karena koneksi tunnel lama sering menghasilkan `502` di edge Cloudflare untuk
`nml`/`app`.

Zone `lokal.or.id` sudah mengaktifkan **Always Use HTTPS**: `http://` otomatis
di-redirect `301` ke `https://` (menghindari badge browser "Not secure").

## Build Flutter web

Sumber: `apps/namlah_app`. Flutter SDK `3.50.1` / Dart `3.14.0`.

```bash
./deploy/build.sh
```

Script melakukan:

```bash
flutter build web --release --base-href / --target lib/main.dart \
  --dart-define=NAMLAH_API_BASE=https://app.lokal.or.id \
  --dart-define=LOKALMART_API_BASE=https://app.lokal.or.id
```

Artifact disalin ke `www/` (di luar repo; diabaikan oleh `.gitignore`).

## Server statis + proxy

`deploy/serve.py` menyajikan file Flutter dan meneruskan path Odoo
(`/api/`, `/discuss`, `/web/`, `/q/`, `/trace/`, dll.) ke `127.0.0.1:8071`.
Dengan begitu Flutter memakai API **same-origin** dan tidak memerlukan CORS.

Jalankan sebagai systemd user service:

```bash
systemctl --user daemon-reload
systemctl --user enable --now namlah-web.service
```

Unit ada di `deploy/namlah-web.service`. Port default `8085`, hanya bind `127.0.0.1`.

## Odoo

Config contoh: `deploy/odoo-nml.conf.example` (tanpa kredensial).
DB `nml` memakai port `8071`; instance `8069` tidak tersentuh.

Modul pendukung yang harus ada di `addons_path`:

- `namlah-odoo-addons` (repo ini)
- OCA `account-financial-tools` branch `20.0` (modul `account_usability`)

### Allow-list origin login Flutter

Endpoint `/api/auth/login` menolak request POST dengan `Origin`/`Referer` di luar
daftar berikut (respons `403 Origin/Referer tidak diizinkan.`):

```text
namlah.security.allowed_origins = https://app.lokal.or.id, https://nml.lokal.or.id, https://namlah.lokal.or.id
namlah.web_base_url             = https://app.lokal.or.id
```

Keduanya adalah `ir.config_parameter` di DB `nml` (bukan file di repo). Identifier
boleh email, nomor HP, Semut-ID, atau login polos seperti `admin`. Setelah mengubah
parameter, tidak perlu restart jika tidak mengubah kode Python.

## Verifikasi cepat

```bash
curl -sS https://app.lokal.or.id/api/odoo/health
curl -sS https://nml.lokal.or.id/api/odoo/health
```

Keduanya harus mengembalikan `"status":"connected","ok":true`.

> Jangan simpan token Cloudflare/GitHub di repo. Token aktif tersimpan di luar
> working copy dengan izin `600`.
