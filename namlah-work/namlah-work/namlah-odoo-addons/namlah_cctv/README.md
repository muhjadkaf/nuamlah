# namlah_cctv — Namlah IoT · CCTV Kios

Modul Odoo 20 untuk **memantau kamera CCTV kios/outlet koloni** lewat website
**https://iot.lokal.or.id** (website ke-3 di instance Odoo yang sama — pola sama
dengan `mart.lokal.or.id`/`lokalmart_web`).

## Yang disediakan

- Model `x_namlah.cctv.site` (kios/lokasi) & `x_namlah.cctv.camera` (kamera per kios).
- Backend: menu **Namlah Koloni → CCTV Kios** (Lokasi/Kios, Kamera) — hanya user internal.
- Website IoT (host-gated ke `iot.lokal.or.id`, host lain → 404):
  - `/iot` — daftar kios + ringkasan kamera (butuh login).
  - `/iot/site/<id>` — grid player kamera (butuh login + koloni cocok).
  - `/iot/snapshot/<id>` — snapshot JPEG terakhir (butuh login + koloni cocok).
- Kontrol akses: internal (group_user) = semua kios; portal Semut = hanya koloni
  sendiri (+ kios global). Publik → diarahkan ke `/namlah/pin`.
- Stream **tidak** di-proxy oleh Odoo — browser membuka URL stream langsung
  (HLS/MJPEG/WebRTC/iframe) yang disajikan gateway **go2rtc/mediamtx** di server.

## Arsitektur stream (ringkas)

```
Kamera RTSP/ONVIF ──LAN──▶ go2rtc/mediamtx (127.0.0.1:1984) ──cloudflared path /cam/*──▶ iot.lokal.or.id/cam/...
Odoo ──────────────────────────────────────cloudflared iot.lokal.or.id (lainnya)──▶ halaman /iot
```

Contoh ingress cloudflared (`config.yml`):

```yaml
ingress:
  - hostname: iot.lokal.or.id
    path: /cam/.*
    service: http://127.0.0.1:1984
  - hostname: iot.lokal.or.id
    service: http://127.0.0.1:8069
  - service: http_status:404
```

Stream URL yang diisi di form kamera, misalnya:

| Tipe | Contoh URL |
|---|---|
| HLS | `https://iot.lokal.or.id/cam/stream.m3u8?src=kios01_kasir` |
| MJPEG | `https://iot.lokal.or.id/cam/stream.mjpeg?src=kios01_kasir` |
| WebRTC | `https://iot.lokal.or.id/cam/webrtc?src=kios01_kasir` |
| Embed | `https://dvrdvs.local/...` (iframe bebas — tanggung jawab admin) |

> Jika versi go2rtc tidak mendukung `base_path: /cam`, buat hostname khusus
> `cam.lokal.or.id → 127.0.0.1:1984` dan pakai URL `https://cam.lokal.or.id/...`.

go2rtc config contoh (`go2rtc.yaml`):

```yaml
streams:
  kios01_kasir: rtsp://admin:PASSWORD@192.168.3.60:554/Streaming/Channels/101
  kios01_gudang: rtsp://admin:PASSWORD@192.168.3.61:554/Streaming/Channels/101
api:
  listen: ":1984"
  base_path: /cam      # jika didukung versimu; jika tidak, lihat opsi hostname di atas
```

## Instalasi

```powershell
# update module list + install
python "C:\Users\semua\odoo\venv\Scripts\odoo" -c "C:\Users\semua\odoo\odoo.conf" -d namlah -i namlah_cctv --stop-after-init
# setelah edit XML
python "C:\Users\semua\odoo\venv\Scripts\odoo" -c "C:\Users\semua\odoo\odoo.conf" -d namlah -u namlah_cctv --stop-after-init
```

## Catatan keamanan

- `/iot*` **wajib login**; publik tidak melihat daftar kamera.
- Portal hanya koloni sendiri (ir.rule + filter di controller).
- Stream URL JANGAN berisi password kamera jika tidak perlu — pakai token go2rtc.
- Halaman ini sebaiknya tidak diindeks search engine (sudah `sitemap=False`;
  disarankan juga `X-Robots-Tag: noindex` di Cloudflare untuk path `/iot*`).
