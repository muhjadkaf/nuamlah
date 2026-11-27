# Deploy — Arabiyyun (arabiyyun.lokal.or.id)

> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


> Status: **kode siap, belum di-install**.
> - Modul Odoo baru: `namlah-odoo-addons/arabiyyun_web/` (website ke-5, domain `arabiyyun.lokal.or.id`)
> - Web app (kode terpisah): **github.com/muhjadkaf/arabiyyun** — Flutter web, publik, tanpa login
>
> Ditulis 16 Nov 2026. Pola sama dengan `mart.lokal.or.id` (LokalMart Web):
> website ke-N di instance Odoo yang sama (Odoo 20 multi-website) + Cloudflare Tunnel.
> Pelaksana deploy: **kamu** (agent hanya menyiapkan kode + instruksi).

---

## 0. Ringkasan arsitektur

```
Internet
   │ HTTPS (Cloudflare)
   ▼
Cloudflared (Windows service) ── ingress per hostname ──► 127.0.0.1:8069 (Odoo, semua website)
   ▼
Odoo 20 (multi-website)
   ├─ website #1 `website`            namlah.lokal.or.id     (Namlah — Sarang Semut; /app)
   ├─ website #2 `lokalmart_web`      mart.lokal.or.id       (LokalMart — pelanggan)
   ├─ website #3 `namlah_cctv…iot`    iot.lokal.or.id        (CCTV kios; /iot, login wajib)
   ├─ website #4 `namlah_ebook…pustaka` pustaka.lokal.or.id  (Pustaka; /pustaka)
   └─ website #5 `arabiyyun_web`     arabiyyun.lokal.or.id   (Arabiyyun; /arabiyyun-app)
```

Odoo memilih website dari header `Host` → tidak ada konfigurasi nginx. Controller statis
`/arabiyyun/*` adalah lapis kedua: host lain → 404.

App: 3 jenjang (Mubtadiʾ → Mutawassiṭ → Mutaqaddim), 6 mata pelajaran, 24 pelajaran + kuis.
**Publik tanpa login**; progres belajar tersimpan di localStorage pengunjung — Odoo tidak
menyimpan data pengguna apa pun (tidak ada model/tabel baru, tidak ada PII).

---

## 1. Commit & siapkan kode

```powershell
cd <workspace>
git add namlah-odoo-addons/arabiyyun_web Docs/DEPLOY-ARABIYYUN.md
git status   # pastikan HANYA file modul/dokumen baru
git commit -m "feat(odoo): arabiyyun_web (arabiyyun.lokal.or.id) — web app publik belajar bahasa Arab"
```

Web app sudah di-build di mesin ini (`<arabiyyun_src>/build/arabiyyun_web`,
dasar `build/web` dengan `--base-href /arabiyyun/`). Untuk build ulang (mis. konten baru):

```powershell
cd <arabiyyun_src>
git pull                                   # bila ada perubahan baru
flutter pub get
flutter analyze && flutter test
flutter build web --release --base-href /arabiyyun/
if (Test-Path build\arabiyyun_web) { Remove-Item -Recurse -Force build\arabiyyun_web }
Copy-Item -Recurse build\web build\arabiyyun_web
```

> Jika instance produksi = **PC ini sendiri** (indikasi per README), folder
> `<arabiyyun_src>/build/arabiyyun_web` sudah yang dipakai controller
> (`ARABIYYUN_WEB_ROOT` default mengarah ke sana). Rebuild = langsung live setelah restart tidak wajib
> (file statis dibaca per-request; cukup ganti folder).

## 2. Install modul (Odoo update module list + install)

```powershell
# PENTING: -d namlah = database produksi. Pastikan backup sudah ada sebelum -i/-u.
& "<venv_dir>/bin/python" "<venv_dir>/bin/odoo" `
  -c "<config_path>" -d namlah -i arabiyyun_web --stop-after-init
```

Install `-i` otomatis memasang dependensi: `website` (sudah terpasang).

Verifikasi cepat di log: `loading arabiyyun_web`, `Modules loaded.` tanpa ERROR.

## 3. Cloudflare Tunnel — tambah 1 hostname (Zero Trust dashboard)

> Service `Cloudflared` memakai **token** (`<tunnel_credential_file>`) → ingress
> diatur di **Cloudflare Zero Trust → Networks → Tunnels → <tunnel> → Public Hostname**,
> bukan di file YAML lokal.

Tambah satu public hostname (subdomain dari zona `lokal.or.id`):

| Hostname | Service | Catatan |
|---|---|---|
| `arabiyyun.lokal.or.id` | `http://127.0.0.1:8069` | Tanpa path; Host header diteruskan apa adanya (default) |

DNS (CNAME ke tunnel) otomatis dibuat Cloudflare saat public hostname ditambahkan.

**Opsi keamanan tambahan (disarankan):**
- `Cache Rule`/`Page Rule`: bypass cache untuk `arabiyyun.lokal.or.id/arabiyyun/*`
  (konten flutter_bootstrap.js/main.dart.js harus selalu segar — controller sudah mengirim
  `no-store` untuk file-file itu, tapi cache edge Cloudflare bisa menimpanya).
- Header `X-Robots-Tag: noindex` **tidak** disarankan bila kamu ingin Arabiyyun muncul di
  mesin pencari — konten edukasi publik sebaiknya terindeks. Website dibuat dengan
  `website_indexed = True` untuk alasan ini.

## 4. Verifikasi pasca-deploy

- [ ] `https://arabiyyun.lokal.or.id/` → redirect ke halaman app (homepage_url `/arabiyyun-app`);
      menampilkan hero hijau "العَرَبِيَّة — Belajar Bahasa Arab".
- [ ] Klik pelajaran → materi tampil; tombol 🔊 melafalkan teks Arab (Web Speech API, butuh koneksi pertama kali untuk voice ar-*).
- [ ] Selesaikan kuis → skor tersimpan (badge "terbaik" muncul di daftar pelajaran; refresh browser → tetap ada).
- [ ] `curl -H "Host: mart.lokal.or.id" https://arabiyyun.lokal.or.id/arabiyyun/manifest.json` → **404** (host allow-list).
- [ ] `curl -I https://arabiyyun.lokal.or.id/arabiyyun/main.dart.js` → `Cache-Control: no-store` dan `X-Content-Type-Options: nosniff`.
- [ ] Website #2/#3/#4 (mart/iot/pustaka) tidak berubah perilakunya.
- [ ] Backend: menu/website list menampilkan website ke-5 "Arabiyyun — Belajar Bahasa Arab".
- [ ] Log Odoo tidak ada error QWeb/ACL saat halaman dibuka.

## 5. Rollback

Hapus public hostname `arabiyyun.lokal.or.id` di Zero Trust (seketika mematikan akses eksternal),
lalu uninstall modul `arabiyyun_web` (Apps → cari → Uninstall) bila ingin bersih. Data pengunjung
tidak ada di server — tidak ada yang perlu dimigrasikan. Backup tetap wajib sebelum uninstall.

## 6. Risiko & catatan

- **Single point of failure**: instance Odoo adalah satu-satunya server — Arabiyyun ikut mati bila server mati. (Sama seperti web lain; monitoring disk/CPU tetap perlu.)
- **Konten edukasi = tanggung jawab redaksi**: koreksi huruf/harakat/contoh di repo `arabiyyun` (`lib/data/courses.dart`) lalu `git push` + build ulang + salin `build/arabiyyun_web` (tidak perlu `-u` modul Odoo — konten app tidak ada di DB).
- **Lisensi konten**: materi orisinal Namlah; bila menambah kutipan kitab, hormati lisensi sumber (CC/public domain/izin penerbit).
- **Ikon/logo** masih ikon default Flutter untuk v1 — ganti dengan ikon "ع" custom bila ada desain.
- **TTS**: pelafalan bergantung pada voice `ar-*` yang tersedia di browser/OS pengunjung; tidak ada audio server.
