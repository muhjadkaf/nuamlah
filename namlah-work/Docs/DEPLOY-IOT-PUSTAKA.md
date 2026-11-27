# Deploy — Namlah IoT (CCTV) & Namlah Pustaka (Ebook)

> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


> Status: **kode siap, belum di-install**. Dua modul baru di `namlah-odoo-addons/`:
> - `namlah_cctv` — website **iot.lokal.or.id** → pantau kamera kios koloni (`/iot`)
> - `namlah_ebook` — website **pustaka.lokal.or.id** → pustaka ebook (`/pustaka`)
>
> Ditulis 15 Nov 2026. Pola sama dengan `mart.lokal.or.id`/`namlah.lokal.or.id`:
> website ke-N di instance Odoo yang sama (Odoo 20 multi-website) + Cloudflare Tunnel.
> Pelaksana deploy: **kamu** (agent hanya menyiapkan kode + instruksi).

---

## 0. Ringkasan arsitektur

```
Internet
   │ HTTPS (Cloudflare)
   ▼
Cloudflared (Windows service) ── ingress per hostname ──► 127.0.0.1:8069 (Odoo, semua website)
   │                             (opsional cam.lokal.or.id ──► 127.0.0.1:1984 go2rtc)
   ▼
Odoo 20 (multi-website)
   ├─ website #1 `website`            namlah.lokal.or.id   (Namlah — Sarang Semut)
   ├─ website #2 `lokalmart_web`      mart.lokal.or.id     (LokalMart — pelanggan)
   ├─ website #3 `namlah_cctv…iot`    iot.lokal.or.id      (CCTV kios; /iot, login wajib)
   └─ website #4 `namlah_ebook…pustaka` pustaka.lokal.or.id (Pustaka; /pustaka)

go2rtc/mediamtx (RTSP kamera → HLS/MJPEG/WebRTC; opsional, hanya untuk live view)
```

Odoo memilih website dari header `Host` → tiap domain otomatis ke website yang tepat;
tidak ada konfigurasi nginx. Host allow-list di controller adalah lapis kedua
(mis. akses `iot.lokal.or.id/iot` lewat host lain → 404).

---

## 1. Siapkan kode di repo

```powershell
cd <workspace>
git add namlah-odoo-addons/namlah_cctv namlah-odoo-addons/namlah_ebook Docs/DEPLOY-IOT-PUSTAKA.md
git status   # pastikan HANYA file-file modul/dokumen baru, bukan pekerjaan user lain
git commit -m "feat(odoo): namlah_cctv (iot.lokal.or.id) + namlah_ebook (pustaka.lokal.or.id)"
git push origin master   # jika repo target deploy adalah repo ini
```

> Jika instance produksi mengambil kode dari repo ini: `git pull` di PC server, lalu lanjut ke §3.
> Jika instance produksi = **PC ini sendiri** (indikasi per README), langkah pull tidak perlu —
> `namlah-odoo-addons/` di sini sudah yang dipakai Odoo (`addons_path`).

## 2. (Jika server ≠ laptop ini) salin/tarik kode ke server

Sama seperti alur `namlah_portal` dll: `git pull` + restart Odoo service.

## 3. Install modul (Odoo update module list + install)

```powershell
# PENTING: -d namlah = database produksi. Pastikan backup sudah ada sebelum -i/-u.
& "<venv_dir>/bin/python" "<venv_dir>/bin/odoo" `
  -c "<config_path>" -d namlah -i namlah_cctv,namlah_ebook --stop-after-init

# setelah edit XML/CSV saja:
& "<venv_dir>/bin/python" "<venv_dir>/bin/odoo" `
  -c "<config_path>" -d namlah -u namlah_cctv,namlah_ebook --stop-after-init
```

Install `-i` otomatis memasang dependensi: `website`, `portal`, `namlah_core`, `namlah_security`, `namlah_portal`.

Verifikasi cepat di log: `loading namlah_cctv`, `loading namlah_ebook`, `Modules loaded.` tanpa ERROR.

## 4. Cloudflare Tunnel — tambah 2 hostname (Zero Trust dashboard)

> Service `Cloudflared` memakai **token** (`<tunnel_credential_file>`) → ingress
> diatur di **Cloudflare Zero Trust → Networks → Tunnels → <tunnel> → Public Hostname**,
> bukan di file YAML lokal.

Tambah dua public hostnames (subdomain dari zona `lokal.or.id`):

| Hostname | Service | Catatan |
|---|---|---|
| `iot.lokal.or.id` | `http://127.0.0.1:8069` | Tidak perlu path; Host header diteruskan apa adanya (default) |
| `pustaka.lokal.or.id` | `http://127.0.0.1:8071` | DB `nml`; website "Namlah Pustaka" terikat domain ini |

DNS (CNAME ke tunnel) otomatis dibuat Cloudflare saat public hostname ditambahkan.

**Opsi keamanan tambahan (disarankan):**
- `iot.lokal.or.id` → **WAF/Access**: batasi negara (Indonesia saja) atau pakai
  Cloudflare Access (OTP email) untuk permukaan CCTV. Jangan andalkan security-by-obscurity.
- Tambahkan `Cache Rule`/`Page Rule` "Disable cache" untuk `iot.lokal.or.id/iot*` dan
  header `X-Robots-Tag: noindex` untuk `iot.lokal.or.id` & `pustaka.lokal.or.id`.

## 5. (Opsional tapi wajib untuk live-view) go2rtc/mediamtx di server

go2rtc meng-transcode RTSP kamera jadi HLS/MJPEG/WebRTC yang bisa dibuka browser.

1. Unduh binary go2rtc untuk Windows dari GitHub releases (`go2rtc_win64.zip`), taruh di
   `<go2rtc_dir>/go2rtc.exe`.
2. `go2rtc.yaml`:
   ```yaml
   streams:
     kios01_kasir: rtsp://admin:PASSWORD@192.168.3.60:554/Streaming/Channels/101
     kios01_gudang: rtsp://admin:PASSWORD@192.168.3.61:554/Streaming/Channels/101
   api:
     listen: ":1984"
     base_path: /cam    # jika versimu mendukung base_path
   ```
3. Jalankan sebagai service (Task Scheduler "At startup", atau nssm):
   `<go2rtc_dir>/go2rtc.exe <go2rtc_dir>/go2rtc.yaml`
4. Ingress tunnel — **pilihan A** (paling sederhana, disarankan):
   hostname `cam.lokal.or.id` → `http://127.0.0.1:1984`, lalu isi Stream URL di
   kamera sebagai `https://cam.lokal.or.id/stream.m3u8?src=kios01_kasir`.
   **Pilihan B** (satu hostname): path rule `iot.lokal.or.id/cam/*` →
   `http://127.0.0.1:1984` (hanya tersedia di locally-managed tunnel/config.yml;
   dashboard token tunnel umumnya tidak mendukung `path`) — butuh `base_path: /cam`
   di go2rtc agar path cocok.
5. Uji: `curl http://127.0.0.1:1984/api/streams` (lokal), lalu buka dari luar LAN
   `https://cam.lokal.or.id/stream.mjpeg?src=kios01_kasir` (browser: harus menampilkan video).

> Tanpa go2rtc, modul tetap berguna: admin bisa mengunggah **snapshot** manual ke
> tiap kamera (ditampilkan besar saat status `offline`), dan menyematkan URL stream apa pun
> yang sudah ada (DVR cloud, dll.) lewat tipe `iframe`.

## 6. Isi data awal (lewat backend Odoo)

**CCTV** — menu *Namlah Koloni → CCTV Kios*:
1. `Lokasi/Kios` → Buat: nama, koloni, alamat, (opsional) partner kios.
2. `Kamera` → Buat per kamera: lokasi, tipe stream (HLS/MJPEG/WebRTC/embed), Stream URL, status.
3. Isi snapshot (foto still) bila ada → tampil di kartu kamera & mode offline.
4. Verifikasi dari jaringan luar (4G): `https://iot.lokal.or.id/iot`
   → login Semut (PIN) → harus melihat hanya kios koloninya.
   User internal (login backend) → semua kios. Anonim → halaman "Masuk dulu".

**Pustaka** — menu *Namlah Koloni → Pustaka (Ebook)*:
1. `Kategori` → buat kategori (mis. "Buku Koperasi", "Pendidikan", "Religi").
2. `Ebook` → Buat: judul, penulis, ringkasan, cover, upload **PDF/EPUB**, pilih Akses:
   - `Publik` — siapa pun boleh baca (tanpa login);
   - `Anggota Semut` — login wajib; kosongkan Koloni = semua Semut; isi Koloni = khusus koloni itu.
3. Centang **Terbit**. Verifikasi `https://pustaka.lokal.or.id/pustaka`.

## 7. Checklist verifikasi pasca-deploy

- [ ] `https://iot.lokal.or.id/` → redirect ke `/iot`;anonim → "Masuk dulu" (atau /namlah/pin).
- [ ] `https://iot.lokal.or.id/iot` (login Semut koloni A) → hanya kios koloni A; koloni B → halaman "Bukan kios kolonimu" saat akses langsung URL.
- [ ] `https://iot.lokal.or.id/iot` host lain (`curl -H "Host: mart.lokal.or.id" …/iot`) → 404.
- [ ] `https://pustaka.lokal.or.id/` → `/pustaka`; buku Publik bisa dibaca tanpa login;
      buku Anggota → halaman masuk; buku koloni lain → tidak muncul di katalog.
- [ ] `https://pustaka.lokal.or.id/pustaka/file/<id>?fmt=pdf` anonim untuk buku Publik → PDF terbuka inline; untuk buku Anggota → 404.
- [ ] Backend: kedua menu baru tampil di **Namlah Koloni**; membuat buku/kamera dari form berfungsi.
- [ ] Log Odoo tidak ada error QWeb/ACL saat halaman dibuka.

## 8. Rollback

Hapus 2 public hostnames di Zero Trust (seketika mematikan akses eksternal), lalu
`-u` mati — modul tetap terpasang tapi tidak dapat diakses publik. Untuk hapus bersih:
Apps → cari `namlah_cctv`/`namlah_ebook` → Uninstall (data kios/kamera/buku ikut terhapus
kecuali Anda expor dulu). Backup `pg_dump` sebelum uninstall.

## 9. Risiko & catatan

- **JANGAN** ekspos port RTSP (554) / DVR langsung ke internet — selalu lewat tunnel + go2rtc.
- Kredensial kamera di form Odoo bersifat referensi (browser tidak mengirimnya); tetap jaga kerahasiaan DB.
- `iot` berisi gambar fisik nyata — perhatikan privasi karyawan/pelanggan kios; pasang pemberitahuan di lokasi.
- eBook: hormati lisensi — hanya karya yang boleh didistribusikan Namlah (milik sendiri / CC / public domain / izin penulis).
- Satu instance Odoo = single point of failure; CCTV mematikan kalau server mati. Pantau disk (`odoo.conf` data_dir) — attachment (PDF/snapshot) menumpuk.
