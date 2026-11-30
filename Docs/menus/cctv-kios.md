# `CCTV Kios` — Arsitektur & Review

> Status: Bergantung data/role
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## Label status (pakai persis)

| Label | Arti |
| --- | --- |
| `API lengkap, belum diuji live` | UI + method klien + route backend ditemukan oleh audit statis; smoke test per role belum tercatat. |
| `API lengkap, teruji live` | Ada bukti smoke test tanggal tertentu di `../MENU-SMOKE-YYYY-MM-DD.md`. |
| `Bergantung data/role` | Kode ada; perilaku bergantung seed, koloni, atau role tertentu. |
| `Alias menu lain` | Tidak punya layar sendiri; membuka menu lain. |
| `Statis/simulasi` | Tidak memakai Odoo; data lokal atau iframe simulasi. |
| `Gap teridentifikasi` | Ada ketidaksesuaian kode/kontrak yang belum diperbaiki. |

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `CCTV Kios` |
| Kategori | `Koloni` |
| Role yang melihat | `ratu`, `admin` (`beranda_screen.dart:424-431`) |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/iot_screen.dart` |
| Layar turunan | tab Monitoring dan Kelola di file yang sama; form kios/kamera dan sheet unggah snapshot di file yang sama; stream dibuka di browser eksternal |

## 2. Perilaku semestinya

- **Happy path:** Ratu/admin membuka menu → daftar kios dimuat dari `GET /api/iot/sites` sesuai scope koloni → memilih kios memuat kamera dari `GET /api/iot/sites/<id>/cameras` → snapshot JPEG diambil per kamera dari `GET /api/iot/cameras/<id>/snapshot` dan ditampilkan sebagai byte → tombol stream membuka URL proxy HTTPS di aplikasi eksternal → admin/Ratu internal dapat mengelola kios, kamera, status, heartbeat, dan unggah snapshot.
- **Empty state:** Belum ada kios → tab Monitoring kosong; kios tanpa kamera → daftar kamera kosong; kamera tanpa `x_snapshot` → `hasSnapshot: false`, grid tetap tampil dengan ikon status dan tidak memanggil snapshot (`iot_screen.dart:340-342`).
- **Error state:** Fetch gagal → `friendlyError(e)`; snapshot gagal ditelan dengan aman karena bersifat opsional (`iot_screen.dart:352-365`); stream gagal → SnackBar "Stream tidak bisa dibuka di perangkat ini." (`iot_screen.dart:367-378`). Backend mengembalikan `401` tanpa sesi, `403` bila kios/kamera di luar scope, `404` bila kios/kamera/snapshot tidak ada, dan `403` bila bukan internal untuk endpoint kelola (`api_cctv.py:58-87,277-339`).
- **Batas kewenangan:** `_canManage` di UI hanya untuk `admin`/`ratu` (`iot_screen.dart:108-111`), sedangkan backend `_manage_actor()` menerima Ratu/admin **atau** user internal `base.group_user` (`api_cctv.py:70-87`). Ratu/admin selalu dianggap internal oleh `_is_internal`, sehingga daftar kios memakai `scope='all'`; pembatasan `_site_visible` berdasarkan koloni aktif berlaku untuk actor bukan internal. `x_username`/`x_password` tidak pernah dikirim dalam respons kamera; `x_stream_url` hanya dikembalikan bila HTTPS di `iot.lokal.or.id` tanpa kredensial/query sensitif (`api_cctv.py:16-18,207-227,242-257`).

## 3. Arsitektur (alur data)

```text
UI widget (_IotScreenState._load)
  → ApiClient.fetchIotSites(q, limit, offset)
  → GET /api/iot/sites?q=...&limit=50&offset=0
  → NamlahIotApi.iot_sites (api_cctv.py:275)
  → x_namlah.cctv.site
  → tidak ada layanan eksternal

UI widget (_SiteCamerasPanel._load)
  → ApiClient.fetchIotCameras(siteId)
  → GET /api/iot/sites/<id>/cameras?limit=100
  → NamlahIotApi.iot_cameras (api_cctv.py:300)
  → x_namlah.cctv.camera (field aman saja)
  → URL stream proxy opsional

UI widget (_SiteCamerasPanel._loadSnapshot)
  → api.dio.get<List<int>>(api.iotSnapshotUrl(cam.id), ResponseType.bytes)
  → GET /api/iot/cameras/<id>/snapshot
  → NamlahIotApi.iot_snapshot (api_cctv.py:322)
  → x_namlah.cctv.camera.x_snapshot → JPEG `no-store`
  → tidak ada

UI widget (_openStream)
  → Uri.tryParse(cam.streamUrl) → launchUrl(mode: externalApplication)
  → tanpa route Odoo baru; memakai `streamUrl` dari respons kamera
  → _safe_stream_url membatasi ke HTTPS iot.lokal.or.id
  → browser/pemutar eksternal

UI widget (form kios/kamera pada tab Kelola)
  → ApiClient.createIotSite / updateIotSite / deleteIotSite
    ApiClient.createIotCamera / updateIotCamera / deleteIotCamera
    ApiClient.setIotCameraStatus / iotCameraHeartbeat / uploadIotCameraSnapshot
  → POST/PATCH/DELETE /api/iot/sites... · /api/iot/cameras...
    POST /api/iot/cameras/<id>/status|heartbeat|snapshot/upload
  → NamlahIotApi (api_cctv.py:343-513)
  → x_namlah.cctv.site + x_namlah.cctv.camera + attachment snapshot
  → tidak ada
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `iot_screen.dart:100-154,325-378,530,725-873,1219-1413`; `beranda_screen.dart:424-431,648-649` | Dua tab; snapshot sebagai byte, stream via `launchUrl` |
| Klien | `pustaka_iot.dart:7-261` | 11 method IoT + `iotSnapshotUrl()`; session/cookie Odoo dikirim otomatis |
| Route | `GET /api/iot/sites`; `GET /api/iot/sites/<id>/cameras`; `GET /api/iot/cameras/<id>/snapshot`; 10 route kelola/mutasi (lihat §4 dan catatan inventaris di §7) | `peran=['member'], scope=['koloni']` di decorator; `_actor`/`_site_visible`/`_manage_actor` di handler |
| Controller | `api_cctv.py:58-87,207-339,343-513` | Endpoint JSON tidak di-host-gate ke IoT host; halaman website lama tetap host-gated (`api_cctv.py:12-14`) |
| Model | `x_namlah.cctv.site`, `x_namlah.cctv.camera`, attachment `x_snapshot` | ACL/company scope rinci: `perlu verifikasi` |
| Eksternal | browser/pemutar via `https://iot.lokal.or.id/cam/...` | Hanya URL proxy aman yang dikirim; bukan RTSP berkredensial |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/iot/sites` | `q`, `limit`, `offset` | `sites[]`, `total`, `scope`, `canManage` | `401` sesi; `ok: false` |
| `GET /api/iot/sites/<id>/cameras` | `limit` | `site`, `cameras[]`, `total`, `canManage` | `401`; `403` scope; `404` kios tidak ada |
| `GET /api/iot/cameras/<id>/snapshot` | tanpa query | JPEG biner, `Cache-Control: no-store` | `401`; `403` scope; `404` kamera/snapshot tidak ada |
| `POST /api/iot/sites` | `name`, `sequence`, `active`, `koloniCode`, `address`, `note` | `id` | `401/403` bukan internal; `400` validasi |
| `PATCH /api/iot/sites/<id>` | field partial | `ok: true` | `403` bukan internal; `404` kios tidak ada |
| `DELETE /api/iot/sites/<id>` | tanpa body | `ok: true` | `403` bukan internal; `404` kios tidak ada |
| `POST /api/iot/sites/<id>/cameras` · `POST /api/iot/cameras` | kamera + `siteId`; opsi `username`, `password`, `snapshotBase64` | `ok: true` / `id` | `400` field/stream invalid; `403` bukan internal |
| `PATCH /api/iot/cameras/<id>` · `DELETE /api/iot/cameras/<id>` | field partial / tanpa body | `ok: true` | `403` bukan internal; `404` kamera tidak ada |
| `POST /api/iot/cameras/<id>/status` | `status` = `online`/`offline`/`maintenance` | `ok: true` | `400` status invalid; `403`; `404` |
| `POST /api/iot/cameras/<id>/heartbeat` | `snapshotBase64` opsional | `ok: true` | `400` snapshot > 5 MB; `403`; `404` |
| `POST /api/iot/cameras/<id>/snapshot/upload` | `imageBase64` | `ok: true` | `400` base64/size invalid; `403`; `404` |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: `x_namlah.cctv.site` aktif dengan `x_koloni_code`, minimal satu `x_namlah.cctv.camera` aktif; untuk snapshot perlu attachment `x_snapshot`; untuk stream perlu URL proxy HTTPS yang diizinkan.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel untuk endpoint JSON; flag keamanan mutasi umum tetap berlaku (`_decorators.py:91-95`). Daftar host stream bersifat konstanta kode `_STREAM_HOSTS = {'iot.lokal.or.id'}` (`api_cctv.py:41`), bukan nilai yang dicatat di sini.
- Layanan eksternal: proxy IoT `iot.lokal.or.id` dipakai hanya untuk stream; snapshot tetap diambil dari Odoo melalui `/api/iot/*`, bukan dari kamera langsung.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `iot_screen.dart:100-154,325-378,530,725-873,1219-1413`; `beranda_screen.dart:424-431,648-649` |
| Klien | `pustaka_iot.dart:7-40,42-261` |
| Route backend | `api_cctv.py:275,300,322,343,357,375,389,408,422,440,451,472,497` |
| Inventaris route | `scripts/api_route_inventory.json`: 281 route/102 file total per 30 Nov 2026 (242 adalah snapshot historis), 13 entri `/api/iot` (3 baca + 10 kelola) |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas CCTV Kios) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: matriks menulis "10 API IoT", sedangkan inventaris mencatat **13 entri** `/api/iot`: 3 endpoint baca (`sites`, `sites/<id>/cameras`, `cameras/<id>/snapshot`) dan 10 endpoint kelola. Klien memiliki 11 method IoT ditambah `iotSnapshotUrl()`. Selisih ini adalah perbedaan cara hitung, bukan route hilang; status tetap mengikuti matriks.
- Risiko: form klien mengirim `username`/`password` kamera ke backend bila diisi (`pustaka_iot.dart:137-138,175-176`), tetapi field tersebut tidak pernah dikembalikan dalam respons kamera (`api_cctv.py:242-257`). Snapshot dibatasi maksimal 5 MB (`api_cctv.py:65,120`); unggah hanya tersedia di web browser (`iot_screen.dart:858`). Ratu/admin selalu lolos `_is_internal` sehingga melihat semua kios (`scope='all'`), di luar pembatasan koloni.
- Perlu keputusan owner: apakah daftar host proxy IoT perlu menjadi `ir.config_parameter` agar bisa diubah tanpa deploy, dan apakah user internal bukan Ratu/admin memang boleh melihat lintas koloni seperti `_is_internal` saat ini.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `ratu` dan `admin` → daftar kios sesuai scope tampil tanpa error.
- [ ] Empty state kios/kamera/snapshot tampil bila data kosong.
- [ ] Aksi utama berhasil (buka kios, muat snapshot JPEG, buka stream, kelola kios/kamera untuk internal).
- [ ] Origin/role jahat ditolak (`403`/`401`), termasuk kios koloni lain dan endpoint kelola oleh member biasa.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../DEPLOY-IOT-PUSTAKA.md`](../DEPLOY-IOT-PUSTAKA.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/namlah_cctv/README.md`
