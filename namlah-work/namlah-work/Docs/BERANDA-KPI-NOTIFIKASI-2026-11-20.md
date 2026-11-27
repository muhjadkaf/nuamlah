# Beranda: kartu KPI detail + Lonceng Notifikasi (20 Nov 2026)

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


Dokumen rancangan + implementasi + hasil uji + review untuk dua fitur beranda
super-app Namlah:

1. **Kartu KPI bisa diklik** → pop-up detail dengan drill-down ke menu utama.
2. **Lonceng Notifikasi** → satu pop-up agregat (komunitas, chatter, activities,
   tugas, keranjang, tagihan) dengan aturan per role.

Status: **live di produksi** (`https://namlah.lokal.or.id/app/`), modul
`namlah_api` **20.0.18.0.0** (tindak lanjut temuan 1, 2, 3 & 4 — lihat §10–11).

---

## 1. Tujuan & keputusan

| Keputusan | Isi |
|---|---|
| Deploy flow | Ubah kode → deploy & uji produksi → **baru** commit/push. HTTP smoke test cukup. |
| KPI | Kartu tidak boleh hanya angka; harus ada penjelasan + tautan ke menu. Bila butuh data baru, backend ikut diubah. |
| Notifikasi | Pop-up **saja** (tanpa halaman baru), item harus bisa diklik ke info lebih dalam. |
| Chatter | Semua chatter diikutsertakan, tapi **hanya follower record** yang dapat notifikasi; pesan sendiri dikecualikan. |
| Cart | Member/pembeli → keranjang pembeli sendiri; kasir/agen → keranjang belum diproses; role tanpa keranjang → seksi disembunyikan. |
| Tagihan | Final sejak F3: akun + analytic koloni dari ICP `namlah.bills.role_accounts` (22 role), bukan tebakan `move_type`. Lihat rancangan akuntansi §12. |
| Restart Odoo | `Restart-Service`/`Stop-Service` PowerShell gagal ("Cannot access dependent services"). Yang berhasil: `sc.exe stop NamlahOdoo` lalu `sc.exe start NamlahOdoo` (dipakai setelah F3 untuk memuat route baru). |

---

## 2. Arsitektur

```
Flutter Beranda
 ├─ HeroBanner(trailing: [_NotifBell])
 │    └─ badge = total server + (cart.count bila role bukan kasir/agen)
 │         └─ showBerandaNotifications() ─┐
 ├─ KPI card tap → _KpiDetailDialog      │  (dialog, bukan route)
 │    └─ GET /api/kpi/detail?kind=…       │
 └─ item tap → _openNotifTarget(target) ──┘
        ↓ navigasi: aktivitas | validasi | komunitas | kasir | ojek |
                   transportasi | ewallet | akun | checkout

GET  /api/beranda/notifications?since&chat&forum&article   (sesi wajib)
POST (tidak ada) — read-state disimpan client-local via SharedPreferences
```

Sesi dibaca dari session Odoo (`get_actor()`), **bukan dari body request**.
Data dibaca dengan `service_env()` (identitas teknis uid 2) agar satu seksi
gagal tidak menggagalkan seksi lain — setiap builder dibungkus `try/except`.

---

## 3. Endpoint KPI detail

`GET /api/kpi/detail?kind=koloni|semut|validasi|order|tugas` (auth: sesi)

- Dipakai dialog detail kartu KPI; role-aware di backend.
- Flutter punya fallback ke data KPI lama bila endpoint gagal, sehingga app
  tetap usable saat backend belum di-update.
- Dokumen implementasi awal: commit `1623ff2`, endpoint aktif terdeteksi dari
  HTTP 401 untuk request anonim.

---

## 4. Endpoint notifikasi beranda

### 4.1 Kontrak

```
GET /api/beranda/notifications?since=<iso>&chat=<iso>&forum=<iso>&article=<iso>
```

Response:

```json
{
  "ok": true,
  "total": 21,
  "generatedAt": "2026-11-20 07:31:12",
  "sections": [
    {
      "key": "chatter",
      "label": "Chatter (yang saya ikuti)",
      "icon": "chatter",
      "count": 19,
      "items": [
        { "title": "Kurasi: Test Koloni Assign",
          "sub": "Ratu Pilot · semua kabar record…",
          "meta": "19/11 16:20",
          "target": "validasi" }
      ]
    }
  ]
}
```

- `total` = jumlah `count` semua seksi → angka badge.
- `count` = jumlah record sebenarnya; `items` dibatasi 3–5 baris per seksi.
- Seksi hanya dikirim bila `count > 0` **atau** `always = true` (ringkasan
  pendapatan). Kosong → seksi tidak tampil (role tanpa cart/tagihan otomatis
  tersembunyi).
- `target` dipetakan di `beranda_screen.dart` ke menu: `aktivitas`,
  `validasi`, `komunitas`, `kasir`, `ojek`, `transportasi`, `ewallet`, `akun`,
  `checkout`.

### 4.2 Seksi & sumber data

| Key | Label | Sumber & filter | Target |
|---|---|---|---|
| `community` | Pesan Komunitas | DM `x_namlah.chat.message` ke partner (`chat`), forum `forum.post` (`forum`), komentar `x_namlah.article.comment` dari orang lain (`article`), link `x_namlah.koloni.link` status `proposed` untuk koloni actor | `komunitas` |
| `chatter` | Chatter (yang saya ikuti) | `mail.followers` partner → model + res_id; `mail.message` pada record itu, `date >= since`, `author_id != partner`, `message_type in ('comment','notification')` | per model (tugas→`aktivitas`, submission→`validasi`, SO/faktur→`kasir`) |
| `activities` | Activities Odoo | `mail.activity` dengan `user_id = uid` (semua model), diurutkan `date_deadline` | per model |
| `tasks` | Tugas saya (≤7 hari / tanpa tenggat) | `project.task`, `user_ids` mengandung uid, stage belum fold, **`date_deadline` kosong ATAU `<= today+7`** (yang bertenggat diurutkan lebih dulu) | `aktivitas` |
| `cart` | Keranjang belum diproses | **kasir/agen saja**: `sale.order` `x_namlah_role_code = kasir`, state `draft/sent/sale`, difilter koloni | `kasir` |
| `bills` | Role-aware (lihat matriks) | `account.move` posted & belum lunas / ringkasan `sale.order` / ringkasan `project.task.x_namlah_fare` | `kasir`, `ewallet`, `ojek`, `transportasi` |

Catatan: hanya `chatter` yang benar-benar memakai parameter `since`.
Seksi lain adalah **snapshot kondisi saat ini** (masih aktif/belum selesai),
jadi tidak perlu filter waktu.

### 4.3 Matriks role — seksi `bills`

| Role actor | Yang ditampilkan | Label seksi | Target |
|---|---|---|---|
| `ratu`, `admin` (atau membership ratu/admin aktif) | `in_invoice` supplier + `out_invoice` piutang anggota, belum lunas, difilter koloni | Tagihan & Piutang Koloni | `kasir` |
| `kasir`, `agen` | Piutang `out_invoice` pembeli + ringkasan pendapatan kasir hari ini | Piutang & Pendapatan Kasir | `kasir` |
| `ojek`, `kurir`, `angkot`, `becak`, `taxi`, `buskota`, `kereta`, `shuttle`, `antarkota` | Ringkasan pendapatan jasa 30 hari + hari ini dari tugas selesai ber-`x_namlah_fare` | Pendapatan Jasa Saya | `ojek` / `transportasi` |
| Lainnya (`member`, `surveyor`, `umkm`, …) | Tagihan belanja sendiri via `partner_id child_of actor.partner` | Tagihan Belanja Saya | `ewallet` |

Role tanpa data tetap tidak melihat seksi bersangkutan. **Ringkasan pendapatan
hanya muncul bila nilainya > 0**; bila 0, seksi dihilangkan dan `count` tidak
ditambah (tidak ada lagi item "Rp 0" dengan badge 0). Tagihan untuk role
akuntansi/UMKM lanjutan sengaja ditunda sampai CoA beres.

### 4.4 Status "dibaca"

Tidak ada endpoint server-side. `lastReadTimes()` /
`markAllRead()` memakai `SharedPreferences`:

| Key | Dipakai untuk |
|---|---|
| `lastRead_chat` | param `chat` |
| `lastRead_forum` | param `forum` |
| `lastRead_article` | param `article` |
| `lastRead_beranda` | param `since` (chatter) |

Tombol **Tandai semua dibaca** menulis keempatnya = sekarang. Konsekuensi:
status baca **per-device**, bukan sinkron lintas perangkat.dicatat sebagai
temuan review.

---

## 5. UI

- Lonceng `Icons.notifications_rounded` di `HeroBanner.trailing`, badge merah
  `99+` bila > 99.
- Badge = `notif.total` dari server + `cart.count` lokal untuk member biasa;
  kasir/agen tidak menambah `cart.count` karena sudah dihitung server.
- Dialog (max 460×600) berisi header, tombol "Tandai semua dibaca", daftar
  seksi scrollable, tiap item ada chevron + `onTap` → tutup dialog lalu
  navigasi ke menu.
- Fallback bila endpoint baru gagal: `fetchUnread()` lama, sehingga pop-up
  tetap menampilkan kategori komunitas.

---

## 6. Deploy & rollback (runbook)

```powershell
# 1. Update modul (DB production)
& '<venv_dir>/bin/python' '<venv_dir>/bin/odoo' `
  -c '<config_path>' -d namlah -u namlah_api --stop-after-init

# 2. Restart Odoo — HARUS dari terminal elevated (user yang menjalankan)
$p = (Get-NetTCPConnection -State Listen -LocalPort 8069).OwningProcess
Stop-Process -Id $p -Force
Start-Sleep 3
Start-ScheduledTask -TaskName Namlah-Odoo

# 3. Build & swap web
cd <workspace>/apps/namlah_app
flutter pub get
flutter build web --target lib/main.dart --base-href /app/ --release
cd build
Copy-Item namlah_web "namlah_web.bak-<stamp>" -Recurse
Remove-Item namlah_web -Recurse; Copy-Item web namlah_web -Recurse

# 4. Smoke test
Invoke-WebRequest https://namlah.lokal.or.id/app/                         # 200
Invoke-WebRequest https://namlah.lokal.or.id/api/odoo/health              # 200
Invoke-WebRequest https://namlah.lokal.or.id/api/beranda/notifications    # 401 (anonim)
```

Rollback frontend: ganti `build\namlah_web` dengan backup
`namlah_web.bak-20261119-234227` (build sebelum fitur notifikasi) atau
`namlah_web.bak-20261119-164058` (sebelum kartu KPI). Rollback backend:
`namlah_api 20.0.15.0.0` + restart.

---

## 7. Hasil uji per role

Metode: `scripts/qa/beranda_notifications_check.py` dijalankan lewat
`odoo shell` pada DB produksi, memanggil builder seksi langsung dengan env
service untuk setiap user aktif yang memiliki `x_namlah_semut_id` +
`x_namlah_koloni_code`.Script **tidak mengubah data**.

Ketersediaan data saat uji:

| Data | Jumlah |
|---|---|
| `mail.followers` | 35.702 |
| `mail.activity` | 0 |
| `project.task` open | 81 (hanya **1** yang punya `date_deadline` — sebelum perbaikan §10) |
| `sale.order` ber-`x_namlah_role_code=kasir` | 1 (koloni kosong, state `draft`) |
| `account.move` posted belum lunas | 0 |

Ringkasan setelah perbaikan §10 (count/item dari tiap seksi):

| Role (contoh uid) | community | chatter | activities | tasks | cart | bills | admin-like |
|---|---|---|---|---|---|---|---|
| ratu (7, 30) | 0–1 | 2–19 / 2–3 | 0 | 1–9 / 1–5 | – | 0 (tanpa tagihan) | ya |
| kasir (6, 31) | 0–1 | 0–19 / 3 | 0 | 0–9 / 5 | 0 | 0 (ringkasan Rp 0 disembunyikan) | tidak |
| member (9, 28, 41) | 0 | 0–1 | 0 | 0 | – | 0 | tidak |
| ojek (14, 35, 37) | 0–1 | 0–17 / 3 | 0 | 0–8 / 5 | – | 0 (ringkasan Rp 0 disembunyikan) | tidak |
| kurir (5) | 0 | 0 | 0 | 0 | – | 0 | tidak |
| angkot/becak/buskota/kereta/shuttle/taxi/antarkota | 0 | 0 | 0 | 0 | – | 0 | tidak |
| surveyor (8, 32), umkm (33) | 0–1 | 0–19 / 3 | 0 | 0–9 / 5 | – | 0 | tidak |
| admin (bot uid 26, uid 2) | 0 | 1 | 0 | 0–32 / 5 | – | 0 | ya |

Keterangan:
- `–` = seksi memang tidak dibuat untuk role itu (cart hanya kasir/agen).
- Seksi dengan `count = 0` tidak dikirim sama sekali — termasuk ringkasan
  pendapatan bernilai 0 (perbaikan temuan 3).
- Semua builder selesai tanpa exception; 15 role teruji
  (`admin, angkot, antarkota, becak, buskota, kasir, kereta, kurir, member,
  ojek, ratu, shuttle, surveyor, taxi, umkm`), tidak ada role di partner yang
  terlewat.
- Smoke HTTP produksi: `/app/` 200, `/api/odoo/health` 200,
  `/api/beranda/notifications` anonim **401** (bukan 404 → routing aktif
  setelah restart).

### 7.1 Uji HTTP end-to-end per role (terisolasi)

Untuk memastikan `request.session` → `get_actor()` benar-benar bekerja (bukan
hanya memanggil builder), digunakan instance Odoo QA sementara pada port 8070
dengan `data_dir` dan session store di folder temp — **DB produksi yang sama,
tanpa mengubah data**. Sesi dibuat untuk 10 user perwakilan, lalu endpoint
dipanggil lewat HTTP dengan cookie `session_id`:

| uid | role | HTTP | total | seksi yang kembali (setelah perbaikan) |
|---|---|---|---|---|
| 6 | kasir | 200 | 0 | (kosong — ringkasan Rp 0 tidak tampil) |
| 7 | ratu | 200 | 3 | `chatter:2`, `tasks:1` |
| 9 | member | 200 | 1 | `chatter:1` |
| 14 | ojek | 200 | 0 | (kosong) |
| 5 | kurir | 200 | 0 | (kosong) |
| 31 | kasir | 200 | 29 | `community:1`, `chatter:19`, `tasks:9` |
| 32 | surveyor | 200 | 29 | `community:1`, `chatter:19`, `tasks:9` |
| 33 | umkm | 200 | 29 | `community:1`, `chatter:19`, `tasks:9` |
| 41 | member | 200 | 0 | (kosong — tidak ada seksi relevan) |
| 17 | angkot | 200 | 0 | (kosong) |

Semua 200, response `ok: true`, dan seksi yang muncul **konsisten** dengan
hasil uji builder langsung di atas. Instance QA dan file sesi temp sudah
dihapus setelah uji; produksi tidak berubah.

---

## 8. Review

### Yang sudah baik

1. **Satu panggilan untuk semua kategori** — badge dan pop-up tidak perlu 6
   request; hemat bandwidth dan konsisten.
2. **Role-aware di server**, bukan di UI — role tanpa keranjang/tagihan
   tidak pernah menerima seksi itu, jadi tidak ada kebocoran data lintas role.
3. **Chatter benar-benar follower-scope** dan pesan sendiri dikecualikan —
   sesuai syarat.
4. **Toleran gagal** — `try/except` per seksi membuat satu query bermasalah
   tidak mengosongkan seluruh pop-up; Flutter juga punya fallback `fetchUnread`.
5. **Drill-down nyata** — setiap item punya `target` yang memetakan ke menu
   yang sudah ada, bukan sekadar teks.

### Temuan & rekomendasi

| # | Prioritas | Temuan | Rekomendasi |
|---|---|---|---|
| 1 | ~~Tinggi~~ **SELESAI** | Seksi Tasks dulu efektif mati: 80 dari 81 tugas aktif tanpa `date_deadline`. | **Diperbaiki §10**: tugas tanpa tenggat kini ikut (meta "Tanpa tenggat", urutan setelah yang bertenggat). Uji ulang: 9 tugas muncul untuk kasir/ratu/surveyor/umkm, 8 untuk ojek, 32 untuk admin. |
| 2 | ~~Tinggi — laten~~ **SELESAI** | Seksi **Activities** kosong karena `mail.activity` = 0; tidak ada kode di addons yang membuat activity. | **Diperbaiki §11**: `mail.activity` dibuat otomatis saat SO dibuat/dikonfirmasi dan task dibuat/selesai; assignee berbasis role + koloni. |
| 3 | ~~Sedang~~ **SELESAI** | Ringkasan pendapatan dulu memakai `always = true`: badge 0 tapi ada item "Rp 0". | **Diperbaiki §10**: ringkasan 0 disembunyikan; ringkasan > 0 dihitung 1 notifikasi agar badge konsisten. |
| 4 | ~~Sedang~~ **SELESAI** | **Cart kasir/agen kosong**: satu-satunya SO kasir punya `x_namlah_koloni_code` kosong, jadi gugur oleh filter koloni. | **Diperbaiki §11**: koloni SO diisi otomatis dari partner/project/membership/user dengan fallback `namlah.default_koloni`; data lama di-backfill saat update modul. |
| 5 | Sedang | Read-state **hanya lokal per perangkat**; tidak ada `POST .../read`. | Tambahkan endpoint mark-read server bila sinkronisasi antar-perangkat diperlukan. |
| 6 | Rendah | Chatter menghitung `message_type='notification'` otomatis (mis. "Welcome Bot!"), yang bukan percakapan manusia. | Pertimbangkan hanya `comment`, atau beri prefiks "Otomatis" agar jelas. |
| 7 | Rendah | Item **keranjang lokal** bertarget `checkout` → membuka **Katalog Koloni**, bukan layar keranjang/checkout. | Arahkan ke layar Cart bila tersedia, atau ubah teks jadi "buka Katalog untuk checkout" (sudah demikian). |
| 8 | Rendah | `sub` chatter memotong HTML jadi teks; pesan panjang terpotong 90 karakter. | Sudah ada `meta` tanggal; pertimbangkan expand-to-full saat item diketuk. |
| 9 | ~~Sedang~~ **SELESAI** | Pemetaan tagihan untuk `surveyor`, `umkm`, dan role akuntansi masih memakai cabang "tagihan belanja saya". | **Diperbaiki F3**: `_bills()` kini membaca akun + analytic koloni dari ICP `namlah.bills.role_accounts` (22 role). Lihat `Docs/AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md` §12. |

### Kesimpulan

Fitur **berjalan sesuai rancangan** untuk semua role yang teruji: tidak ada
exception, seksi tersaring benar, role-aware bekerja, dan endpoint live di
produksi (uji builder langsung **dan** uji HTTP end-to-end dengan 10 sesi
perwakilan keduanya lolos, sebelum dan sesudah perbaikan). Temuan 1 dan 3 sudah
diperbaiki dan diverifikasi ulang (§10). Yang tersisa adalah **kualitas data**
(koloni SO kosong → cart kasir, activity belum pernah dibuat → seksi activities
laten) dan keputusan owner soal sinkronisasi read-state (temuan 5) serta CoA
(temuan 9).

---

## 9. File terkait

| File | Peran |
|---|---|
| `namlah-odoo-addons/namlah_api/controllers/beranda_notifications.py` | Endpoint agregat + aturan role |
| `namlah-odoo-addons/namlah_api/controllers/kpi.py` | Endpoint detail KPI |
| `namlah-odoo-addons/namlah_api/__manifest__.py` | Versi 20.0.17.0.0 + daftar endpoint |
| `packages/namlah_shared/lib/src/models/notifications.dart` | Model `BerandaNotifications` |
| `packages/namlah_shared/lib/src/namlah_api.dart` | `fetchBerandaNotifications`, `lastReadTimes`, `markAllRead` |
| `apps/namlah_app/lib/screens/beranda_notifications_dialog.dart` | Pop-up + fallback + item klik |
| `apps/namlah_app/lib/screens/beranda_screen.dart` | Lonceng, badge, KPI dialog, target navigasi |
| `scripts/qa/beranda_notifications_check.py` | Skrip uji per role (read-only) |

---

## 10. Tindak lanjut temuan 1 & 3 (20 Nov 2026)

Disetujui owner, dikerjakan dengan alur yang sama: ubah kode → update modul →
restart → smoke → commit/push.

| Perubahan | Sebelum | Sesudah |
|---|---|---|
| `tasks` | Hanya tugas dengan `date_deadline <= today+7`; 81 tugas aktif, 80 tanpa deadline → seksi mati | Domain `[ '*', ('date_deadline','=',False), ('date_deadline','<=',week_end) ]`; label "Tugas saya (≤7 hari / tanpa tenggat)"; meta "Tanpa tenggat"; urutan NULL terakhir (Postgres ASC) |
| `bills` kasir | Ringkasan "Pendapatan kasir hari ini" selalu tampil walau 0 transaksi | Hanya tampil bila ada transaksi hari ini; `count` ditambah 1 agar badge = item tampil |
| `bills` transport | 2 item "Rp 0" selalu tampil, `count = 0` | Item hanya bila `fare_30 > 0` / `fare_today > 0`; `count = len(items)` |

Versi modul naik `20.0.16.0.0` → **`20.0.17.0.0`**. Tidak ada perubahan Flutter,
jadi **tidak perlu rebuild web**.

Verifikasi setelah perbaikan:
- `odoo shell` + skrip QA: tasks muncul untuk 10 user (9 untuk kasir/ratu/
  surveyor/umkm, 8 ojek, 32 admin), ringkasan Rp 0 hilang dari semua role.
- HTTP end-to-end 10 sesi: semua 200; contoh kasir uid 31
  `community:1, chatter:19, tasks:9` (total 29), ratu uid 7
  `chatter:2, tasks:1` (total 3), kasir uid 6 dan ojek uid 14 → kosong.
- Produksi: `/app/` 200, health 200, endpoint anonim 401.
- Restart memakai task elevated **`Namlah-Odoo-Restart`** (sudah tersedia);
  sempat terjadi kegagalan bind port 8069 karena proses lama belum lepas, lalu
  dipulihkan dengan menghentikan dua proses Odoo dan menjalankan ulang task —
  PID aktif `12852`.

---

## 11. Tindak lanjut temuan 2 & 4 — Activity + koloni SO (20 Nov 2026)

Disetujui owner dengan rincian: field koloni teks di SO (`x_namlah_koloni_code`),
activity untuk **order dan task**, lalu mulai rancangan akuntansi.

### 11.1 Koloni SO otomatis + backfill

`x_namlah_koloni_code` sebenarnya sudah ada di `namlah_core`, tetapi S00011
terisi kosong karena transaksi kasir dibuat tanpa actor koloni. Perbaikan:

- `models/sale_order.py` mengisi koloni saat `create()`/`write()` bila kosong.
  Urutan sumber: **field eksplisit → partner (invoice/shipping) → project →
  task → membership Semut-ID aktif → actor partner → partner user → parameter
  `namlah.default_koloni`** (default `koloni_localpilot`).
- `migrations/20.0.18.0.0/post-migration.py` menjalankan
  `_namlah_backfill_koloni_code()` sekali saat update modul; aman dijalankan
  ulang dan **tidak** memicu activity (context `namlah_skip_activity=True`).
- Parameter bisa diubah owner lewat Settings ▸ System Parameters
  `namlah.default_koloni`.

Dampak: SO S00011 kini lolos filter `x_namlah_koloni_code = koloni_localpilot`
pada seksi `cart` kasir/agen Beranda.

### 11.2 Activity otomatis

`models/activity.py` membuat `mail.activity` dengan tipe Namlah tersendiri
(dibuat otomatis bila belum ada, fallback "To-Do"):

| Event | Tipe activity | Assignee | Tenggat |
|---|---|---|---|
| `sale.order` dibuat | `Order Baru — Namlah` | kasir/agen koloni (fallback ratu/admin → admin) | hari ini |
| `sale.order` → `sale`/`done` | `Order Dikonfirmasi — Namlah` | ratu/admin koloni (fallback admin) | +1 hari |
| `project.task` dibuat | `Task Baru — Namlah` | `user_ids` task (fallback ratu/admin) | `date_deadline` task / hari ini |
| `project.task` masuk stage `fold` | `Task Selesai — Namlah` | ratu/admin koloni (fallback admin) | `date_deadline` / hari ini |

- Idempoten: satu activity per (model, record, tipe, user, summary).
- Non-fatal: exception activity dicatat di log Odoo, tidak menggagalkan order.
- Assignee memakai partner dengan `x_namlah_koloni_code` + `x_namlah_role_code`
  yang cocok; user portal kasir sengaja diikutsertakan karena builder Beranda
  membaca activity dengan `sudo()`.
- Context `namlah_skip_activity` dipakai backfill/migrasi agar tidak banjir
  activity lama.

### 11.3 Verifikasi

- `py_compile` semua file baru lolos.
- Setelah update modul: `MODULE_VERSION = 20.0.18.0.0`,
  S00011 `x_namlah_koloni_code = koloni_localpilot`, dan ada activity untuk
  order S00011 (dicek lewat `odoo shell` + skrip QA yang sama di §7).
- Smoke HTTP produksi tetap: `/app/` 200, `/api/odoo/health` 200,
  `/api/beranda/notifications` anonim **401**.

### 11.4 File baru

| File | Peran |
|---|---|
| `namlah-odoo-addons/namlah_api/models/activity.py` | helper pembuat `mail.activity` + mapping role |
| `namlah-odoo-addons/namlah_api/models/sale_order.py` | auto-fill koloni + activity order + backfill |
| `namlah-odoo-addons/namlah_api/models/project_task.py` | activity task baru/selesai |
| `namlah-odoo-addons/namlah_api/migrations/20.0.18.0.0/post-migration.py` | backfill koloni SO lama |

Rancangan lanjutan: `Docs/AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md`.
