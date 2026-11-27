# Deploy LiveKit (SFU voice/video Komunitas) — 15 Nov 2026

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


Operator runbook. Server: PC ini (`lokal.or.id`), Windows 11, service **Cloudflared** (token-managed Zero Trust tunnel) + **postgresql-x64-17** + **NamlahOdoo**.

Keputusan owner: panggilan Komunitas memakai **LiveKit self-hosted** — bukan RTC/SFU Odoo Discuss. Chat Discuss tetap via `/api/discuss/*`. Token dari `namlah_api` ≥ 20.0.9.0.0 (`POST /api/livekit/token`, identitas dari sesi).

## 1. Status (15 Nov 2026)

| Item | Status |
|---|---|
| `livekit-server` v1.13.11 (Windows amd64) | ✅ Terpasang `<livekit_dir>/livekit-server.exe` |
| Konfigurasi prod `<livekit_dir>/livekit.yaml` (kunci API baru, port 7880, RTC UDP 50000–60000 + tcp 7881, `use_external_ip: true`) | ✅ dibuat (kunci HANYA di file yaml, jangan commit) |
| Wrapper service Windows `namlah_livekit_service.py` (pola sama dengan `namlah_odoo_service.py`) | ✅ |
| Installer elevated `install_livekit_service.ps1` | ✅ — **BELUM dijalankan (butuh PowerShell Administrator)** |
| Update modul Odoo `namlah_api` (endpoint `/api/livekit/token`) | ✅ script installer melakukannya (`stop → odoo -u → start`) |
| Service `NamlahLiveKit` AUTO_START + restart-on-crash | ✅ Terverifikasi RUNNING (pid 7656), AUTO_START |
| Cloudflare Zero Trust: public hostname `rtc.lokal.or.id` → `http://127.0.0.1:7880` | ✅ Ditambahkan owner 15 Nov 2026 (tunnel config version 2 → 3); DNS CNAME → `*.cfargotunnel.com` (proxied); `GET https://rtc.lokal.or.id/` → 200 OK |
| Odoo System Parameters `namlah.livekit.*` | ✅ Ditulis 15 Nov 2026 via SQL (before: 0 → after: 4); module `namlah_api` terkonfirmasi `20.0.9.0.0` |
| Redeploy `/app` (build terbaru + Telepon) | ✅ `build/namlah_web` (backup `namlah_web.bak-20261115-194644`); catatan: edge Cloudflare bisa menahan `main.dart.js` lama sampai 1 jam (cache `max-age=3600` di controller) — Ctrl+F5 jika Telepon belum muncul
| Router: forward UDP 50000–60000 + TCP 7881 ke PC ini (hanya bila peserta dari luar LAN) | ⏳ pilihan owner — lihat §4 |
| Uji call 2-device | ⏳ BELUM — endpoint terverifikasi hidup (401 tanpa sesi, JSON namlah_api), `/app` redeploy (backup `namlah_web.bak-20261115-194644`); uji 2-device butuh login |

## 2. Cara install (owner, 1 perintah, elevated)

PowerShell **sebagai Administrator**:
```powershell
powershell -ExecutionPolicy Bypass -File <livekit_dir>/install_livekit_service.ps1
```
Script melakukan: buat service `NamlahLiveKit` (AUTO_START, restart-on-crash 5/10/30 dtk) → start → stop `NamlahOdoo` → `odoo -u namlah_api` → start `NamlahOdoo` → verifikasi. Log: `<livekit_dir>/install_livekit_service.log`.

Kandidat verifikasi manual: `sc.exe query NamlahLiveKit` (STATE: RUNNING) dan `netstat -ano | findstr :7880`.

## 3. Cloudflare Zero Trust (aktivasi WSS publik)

Zero Trust → **Networks → Tunnels** → pilih tunnel yang melayani `lokal.or.id` → **Public Hostnames → Add**:

- Subdomain: `rtc` · Domain: `lokal.or.id` · Service type: `HTTP` · URL: `127.0.0.1:7880`

Tunnel mengurus TLS (WSS `wss://rtc.lokal.or.id`). Tidak perlu config lokal; jangan pakai `config.yml` lokal (itu template staging). Disarankan aktifkan WebSocket (default ON untuk HTTP services).

## 4. Media WebRTC — LAN vs internet

Signaling (WSS) lewat tunnel; **media tidak lewat Cloudflare tunnel** (tunnel tidak membawa UDP).

- **LAN kantor** (peserta satu jaringan, 192.168.3.x): bekerja tanpa ubah router (ICE host candidate TCP/UDP langsung). Terbukti lewat log dev server (peserta Electron connect TCP host candidate, EXCELLENT).
- **Peserta dari internet**: Server menawarkan srflx candidate (public IP 125.166.117.118), tetapi **port UDP RTC (50000–60000) dan TCP 7881 harus ter-forward dari router ke PC ini**, atau panggilan akan gagal meskipun WSS terhubung. Alternatif tanpa buka port: TURN berbayar (mis. Twilio ICE) — trade-off privasi/biaya; UMR/spek diskusikan dulu.
- Sementara best-effort: hanya peserta LAN + peserta yang bisa TCP-direct yang akan stabil.

## 5. Setelah install — System Parameters (Odoo)

Settings → Technical → System Parameters → tambah/ubah:

| Key | Value |
|---|---|
| `namlah.livekit.url` | `wss://rtc.lokal.or.id` |
| `namlah.livekit.api_key` | dari `<livekit_dir>/livekit.yaml` (bagian `keys`) |
| `namlah.livekit.api_secret` | dari `livekit.yaml` |
| `namlah.livekit.ttl_seconds` | `3600` |

Lalu smoke test: login web `namlah.lokal.or.id` → Komunitas → buka channel → tombol **Telepon** (butuh 2 peserta/tab).

## 6. Operasional

- Log server call: stderr/stdout service → lihat Windows Event Viewer (Application) + stdout capture (wrapper tidak mem-pipe file; tambahkan redirect bila perlu — atau log via `log_level` + Event Viewer).
- Restart: `Restart-Service NamlahLiveKit` (elevated).
- Upgrade LiveKit: stop service → gantikan `livekit-server.exe` → start.
- Kunci bocor / dicurigai: ganti `keys` di `livekit.yaml` → `Restart-Service NamlahLiveKit` + update `namlah.livekit.*` di Odoo.
- Service reset bila crash: `sc.exe failure NamlahLiveKit reset= 86400 actions= restart/5000/restart/10000/restart/30000` (sudah di-set oleh installer).
- Catatan DPIA: suara/wajah = data pribadi — server self-hosted (media tetap di PC ini), recording default off. Update `DPIA-ROPA-draf.md` saat fitur call rilis untuk pilot.

## 7. Rollback

`Stop-Service NamlahLiveKit` → uninstall: `sc.exe delete NamlahLiveKit` → pulihkan `namlah_api` ke 20.0.8.0.0 (`git -C <workspace> checkout namlah-odoo-addons/namlah_api/__manifest__.py namlah-odoo-addons/namlah_api/controllers`) → `odoo -u namlah_api` → hapus System Parameters → Cloudflare: hapus public hostname `rtc.lokal.or.id`.

## 8. Known issues

- `namlah_api` belum pernah di-update di produksi — jalankan installer saat traffic tenang (ada restart NamlahOdoo ±30–60 dtk).
- `install_livekit_service.ps1` membuat log ke `<livekit_dir>/install_livekit_service.log` — periksa bila gagal.
- Kunci di `install_livekit_service.ps1` tidak disimpan (hanya `livekit.yaml`).
