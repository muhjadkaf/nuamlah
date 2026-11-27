# arabiyyun_web — Website kelima "Arabiyyun" (arabiyyun.lokal.or.id)

Menyajikan **web app publik belajar bahasa Arab** "Arabiyyun" di instance Odoo ini sebagai
website tersendiri (Odoo 20 multi-website + Cloudflare Tunnel).

- Domain: **arabiyyun.lokal.or.id** → `127.0.0.1:8069` (Zero Trust public hostname)
- Homepage: `/` → redirect ke `/arabiyyun-app` (homepage_url)
- Asset statis: `/arabiyyun/<path>` — host-gated (`arabiyyun.lokal.or.id` saja), anti path-traversal
- Publik, tanpa login; progres belajar tersimpan di perangkat pengunjung (SharedPreferences)

## Kode app (repo terpisah)

**github.com/muhjadkaf/arabiyyun** (Flutter web, private). Build:

```powershell
cd C:\Users\semua\Desktop\Arabiyyun
flutter build web --release --base-href /arabiyyun/
if (Test-Path build\arabiyyun_web) { Remove-Item -Recurse -Force build\arabiyyun_web }
Copy-Item -Recurse build\web build\arabiyyun_web
```

Controller membaca root dari env var `ARABIYYUN_WEB_ROOT` (default
`C:\Users\semua\Desktop\Arabiyyun\build\arabiyyun_web`).

## Deploy

Lihat **`Docs/DEPLOY-ARABIYYUN.md`** — install modul, tambah hostname di Cloudflare Zero Trust,
verifikasi, rollback.
