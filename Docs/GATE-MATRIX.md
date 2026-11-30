# Matriks Gate Namlah — Auth, Role, Template, Proof & Akses Record

> Status: ringkasan gate operasional, diselaraskan 2026-11-28 dengan checkout
> utama (root). SOP langkah demi langkah ada di
> [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md). Daftar menu ada di
> [`MENU-MATRIX.md`](MENU-MATRIX.md). **Riwayat:** salinan mirror
> `namlah-work/` sudah **dihapus 28 Nov 2026** (commit `24f3c7a`); sumber
> sekarang root (`namlah-odoo-addons/`, `apps/`, `packages/`, `Docs/`,
> `scripts/`, `deploy/`), bukan mirror lama.

## 1. Sumber aturan

| Lapisan | Implementasi | File sumber |
| --- | --- | --- |
| Dekorator route | `namlah_route` mewajibkan `peran` dan `scope`; `public` butuh `justification`; `cors='*'` ditolak. | `namlah_api/controllers/_decorators.py` |
| CSRF/origin | Mutasi dicek `origin_allowed()` (`namlah.security.origin_check_enabled`, default aktif) dan opsional header `X-Namlah-Client`. | `_decorators.py` (`_csrf_guard`) |
| Role & scope | `get_actor()`, `is_admin()`, `is_ratu_or_admin()`, `koloni_or_admin()`, `koloni_scope_error()`. | `namlah_api/controllers/helpers.py` |
| eLearning | `course_completed()` + `ROLE_COURSE_MAP`, dipanggil per handler. | `helpers.py`, `cashier.py`, `driver.py`, `umkm.py`, `dashboard.py` |
| Template/SOP | `menu_template_guard()`, `MENU_ROUTE_MAP`, `MUTATION_ALLOWLIST`, `FIELD_EXECUTION_PREFIXES`. | `helpers.py`, `namlah_project/data/work_templates.xml` |
| Akses record | `record_access_check()` / `_record_access_decision()` dan `x_namlah.data_access`. | `helpers.py`, `namlah_project/models/data_access.py` |
| Proof & fold | `x_namlah_proof_status`, `_namlah_check_fold_guard()`, Service API `namlah_project`. | `namlah_project/models/project_task.py`, `mission_service.py` |
| Kepemilikan `project.*` | Runtime scan `env['project.*']`: `warn` untuk baca, `enforce` untuk tulis/`force_fold`; allowlist per field + alasan. | `scripts/check_project_owner.py` (CI `project-owner`) |
| Gate khusus | handler Kurasi Mega, Jastip, Pustaka, Akademi, QR. | `colonies.py`, `driver.py`, `namlah_ebook/controllers/api_ebook.py`, `akademi_core/controllers/api.py`, `services/gate.py`, `namlah_qr/controllers/qr_admin.py` |

## 2. Matriks lapisan gate

| Lapisan | Aturan | Berlaku untuk | Perilaku gagal |
| --- | --- | --- | --- |
| Sesi/auth | `get_actor()` harus ada; `auth='none'` berarti token divalidasi manual oleh dekorator/helper, bukan sesi cookie. `/api/auth*` dan `/api/odoo*` dikecualikan dari guard template supaya login/health tetap jalan. | Semua `/api/*` | `401` "Sesi tidak valid." atau pesan sesi serupa. |
| Role/scope deklaratif | `namlah_route()` menolak route tanpa `peran` dan `scope`; `public` wajib beralasan. | Semua route terdaftar | `RuntimeError` saat impor modul (bukan respons HTTP) bila deklarasi hilang. |
| Scope koloni | `admin` (`roleCode='admin'`) lintas koloni; `ratu` hanya koloninya; member terikat koloni dan (untuk daftar akses) `partnerId` sendiri. Ratu/admin bypass record access dengan jejak tercatat. | Handler dengan `koloni_scope_error()` / `koloni_or_admin()` | `403` "Anda tidak memiliki akses ke koloni ini." atau `404` untuk record yang disamarkan. |
| CSRF/origin | Mutasi `POST/PUT/PATCH/DELETE` wajib melewati origin allowlist; header `X-Namlah-Client` diwajibkan bila flag `namlah.security.require_client_header` aktif. | Mutasi API | `403` "Origin/Referer tidak diizinkan." / "Header X-Namlah-Client wajib untuk mutasi API."; `503` bila pemeriksaan gagal (fail closed). |
| eLearning | Selesai kursus = `slide.channel.partner.member_status='completed'`. Petakan per peran: `ratu` → Onboarding Wajib Semut Ratu; `kasir`/`agen` → Onboarding Wajib Kasir; `kurir`, `ojek`, `angkutan`, `becak`, `taxi`, `angkot`, `buskota`, `kereta`, `shuttle`, `antarkota` → Onboarding Wajib Kurir & Angkutan; `umkm`/`pedagang` → Onboarding Wajib Pedagang. Ratu/admin dibebaskan di helper kasir/pedagang. | Handler kasir, driver/transport, UMKM, dashboard/Ratu | `403` sebelum aksi peran dijalankan. **Bukan guard terpusat** — tetap per handler. |
| Template level 1 | Setiap mutasi wajib memiliki template aktif untuk `menuCode` hasil `MENU_ROUTE_MAP` (fallback `*`). Koperasi tidak boleh mengubah katalog pusat. | `POST/PUT/PATCH/DELETE` kecuali `/api/auth*`, `/api/odoo*` | `403` "Menu <slug> belum memiliki template/SOP aktif…" (label docs: `TEMPLATE_MISSING`). Template tidak ada saat penulisan → `404` untuk aksi yang memerlukan template. |
| Template level 2 | Bila `x_require_active_task=true` dan route berada di `/api/driver/`, `/api/survey/`, `/api/products/submissions`, `/api/cashier/`, `/api/transport/`, `/api/iot/`, actor harus punya tugas aktif: stage belum `fold` dan proof bukan `required`/`pending`. Ratu/admin dibebaskan. | Pelaksanaan lapangan | `403` "Anda belum memiliki tugas aktif dari template …". |
| Akses record | Sumber izin: `task` (tugas aktif cocok template/role/koloni), `grant` (`x_namlah.data_access` state `granted`, operasi cocok, belum kedaluwarsa), `ratu` (Ratu/admin, dicatat otomatis), atau `none`. | Mutasi dengan identifier; endpoint `/api/activity/access*` dikecualikan dari guard ini tetapi tetap kena level 1. | `403` "Ajukan lewat Aktivitas/Misi Namlah." + event `access.denied`. `GET .../check` mengembalikan `allowed=false`, `source='none'`. |
| Proof/fold | Stage `fold` ditolak bila proof `required`/`pending`. `namlah_decide_proof()` menulis `approved`/`rejected` lebih dulu, lalu memindahkan stage. `force=True` butuh `reason`. | Semua penutupan Aktivitas/Misi lewat Service API | `409` "Proses proof terlebih dahulu…" (label docs: `PROOF_REQUIRED`); `400` bila `force=True` tanpa alasan. |
| Audit/event | Event ditulis via helper `namlah_project`; event gagal bersifat fail-silent. `GET /api/activity/templates/<id>/audit` hanya memfilter `x_type like membership.%`. | `membership.*`, `misi.*`, `data_access.*`, `access.denied` | Tidak memblokir bisnis; audit harus dicek terpisah saat rapor. |

### Guard runtime `env['project.*']` (CI `project-owner`)

Selain `_inherit`, `scripts/check_project_owner.py` memindai pemakaian runtime
`env['project.*']` di luar `namlah_project`:

| Akses | Mode checker | Perlakuan |
| --- | --- | --- |
| Baca (`search`, `browse`, `search_read`, tanpa mutasi) | `warn` | Dilaporkan sebagai peringatan; CI tidak gagal. |
| Tulis (`create`, `write`, `unlink`, termasuk lewat record set) | `enforce` | CI gagal kecuali field masuk allowlist per field + alasan. |
| `namlah_force_fold` di luar owner | `enforce` | Dilarang; gunakan `namlah_set_stage(force=True, reason=...)`. |

Allowlist berlaku **per field**, bukan per modul secara umum: setiap entri harus
menyebut modul, field, dan alasan bisnis. Yang lazim dikecualikan adalah
penulisan field domain konsumen — sale order, invoice, rating, dan akuntansi —
karena memang domain modul tersebut, bukan mutasi inti misi. Semua mutasi inti
misi (create/stage/proof/assign/archive) tetap wajib lewat Service API
`namlah_project` (daftar method:
[`ADR-001`](ADR-001-pemilik-modul-project.md), amandemen 2026-11-28).

Respons aktual selalu `{ok:false, error:"..."}` dengan HTTP status. Label
seperti `TEMPLATE_MISSING`, `PROOF_REQUIRED`, atau `ACCESS_DENIED` hanya
ringkasan dokumentasi, bukan field `error.code`.

## 3. Matriks actor × kewenangan

| Actor | Koloni | Tugas | Bisa mengajukan akses | Bisa memutus `requested` | Bisa mencabut `granted` | Catatan |
| --- | --- | --- | --- | --- | --- | --- |
| Member | Terikat koloni aktif | Hanya tugas ber-`roleCode` sendiri | Ya, untuk dirinya | Tidak | Tidak | Bisa **Batalkan** `requested` milik sendiri; alasan wajib; event `data_access.cancelled`. |
| Ratu | Koloninya sendiri | Penugasan di koloninya | Ya | Ya (`/grant` atau `/reject`) | Ya (`/revoke`) | Scope koloni berlaku untuk keputusan akses; dapat bypass tugas aktif dengan jejak. |
| Admin (`roleCode='admin'`) | Lintas koloni | Penugasan lintas koloni | Ya | Ya | Ya | Tidak dibatasi `koloni_scope_error()`; tetap tunduk template level 1. |
| Publik/guest | — | — | Tidak | Tidak | Tidak | Hanya route dengan `scope='public'` + justification (mis. scan identity QR). |

Detail tombol **Batalkan** vs **Cabut** (keduanya
`POST /api/activity/access/<id>/revoke`): lihat
[`SOP-GERAK-DATA.md#tata-cara-tombol-di-ui`](SOP-GERAK-DATA.md#tata-cara-tombol-di-ui)
dan [`SOP-GERAK-DATA.md#kontrak-apiactivityaccess`](SOP-GERAK-DATA.md#kontrak-apiactivityaccess).

## 4. Gate khusus

| Gate | Syarat utama | Route/context | Gagal |
| --- | --- | --- | --- |
| **Kurasi Mega** | `is_admin(actor)` **atau** (`koloniCode == 'mega_lokalkaryabakti'` dan `is_ratu_or_admin(actor)`). | `GET/POST /api/koloni/mega-picks` (daftar kandidat, `toggleMegaPick`). | `403` "Kurasi Mega hanya untuk Ratu koloni mega_lokalkaryabakti / admin." |
| **Jastip prepaid** | Kurir harus onboarded dan ditugaskan; untuk task `jastip` dengan SO `x_jastip_prepaid`, total pembayaran `done` non-refund + toleransi 1,0 harus mencapai `amount_total`. | Penyelesaian job di `/api/driver/…`; refund `done` tidak dihitung lunas. | `403` peran/tugas salah; `409` "Order jastip ini PREPAID dan belum lunas (QRIS/Xendit)." |
| **Pustaka** | Buku `x_access='public'` atau actor internal, atau koloni buku kosong/sama dengan koloni actor. Satu-satunya route berkas: `/api/pustaka/books/<int:book_id>/file?format=pdf|epub`. | `GET /api/pustaka/books`, `/<id>`, `/cover`, `/file`, `/progress`. Tidak ada endpoint `/download`. | `401` belum login; `403` "Anda tidak memiliki akses ke buku ini."; `404` buku/berkas tidak ada. |
| **Akademi** | `auth='user'` pada sesi portal, bukan token `device_session` biasa. Gate server-side `akademi_core.services.gate` dengan hard gate kode `PREREQUISITE_UNMET`; waiver aktif `akademi.gate.waiver` dapat membuka gate dengan alasan. Kunci jawaban dan skor dihitung server. | `/api/akademi/v1/courses`, `/tree`, `/lessons/*`, `/problems/*`, `/me/*`, `/forum/*`. | `401` sesi portal tidak aktif; `403` prasyarat belum terpenuhi; `404` record tidak ada. |
| **QR Namlah** | CRUD QR/kategori hanya `is_admin()` (Administrator Institute, lintas koloni). Scan identity publik tetap tersedia lewat route identity-scan. | `/api/qr`, `/api/qr/<id>`, `/api/qr/categories` (GET/POST/PATCH/DELETE). | `403` bila bukan admin; kartu `revoked` → `410` pada route publik. |
| **Membership via template** | Hanya Ratu/admin; template aktif `AKT-SEMUT-BARU-01`, `MIS-SEMUT-BARU-01`, `MIS-KASIR-ID-01`, `MIS-AGEN-ID-01`. | `POST /api/activity/templates/<id>/membership`; audit `membership.*` via `/audit`. | `403` bukan Ratu/admin; `404` template tidak ada; `400` role/koloni tidak valid. |

## 5. Perilaku gagal ringkas

| Status | Arti | Tindakan |
| --- | --- | --- |
| `400` | Body/query tidak lengkap atau tidak valid (alasan kosong, `resId<=0`, operasi asing, `expiresAt` salah). | Perbaiki payload; alasan wajib untuk `request`, `reject`, dan `revoke`. |
| `401` | Sesi tidak valid / portal belum login. | Login ulang; untuk Akademi gunakan sesi portal. |
| `403` | Role/scope/CSRF/template/tugas/akses record/eLearning/gate khusus ditolak. | Baca pesan `error`; cek tabel di atas. Untuk akses record, ajukan lewat Aktivitas/Misi. |
| `404` | Record/template disamarkan atau tidak ada di scope. | Jangan dicoba lintas koloni tanpa grant. |
| `409` | Konflik proof atau Jastip prepaid belum lunas. | Kirim bukti / konfirmasi pembayaran, lalu ulangi. |
| `410` | QR kartu revoked pada route publik. | Cetak ulang identitas setelah verifikasi admin. |
| `503` | Pemeriksaan keamanan/template sedang tidak tersedia (fail closed). | Coba lagi setelah layanan pulih; jangan bypass guard. |

## 6. Catatan terbuka

- Inventory root aktual (30 Nov 2026): **281 route/102 file**, diverifikasi dengan
  `python3 scripts/check_deny_by_default.py --enforce --check-inventory --enforce-adr002`
  → 0 violation. Angka **263 route/98 file** adalah snapshot gate root sebelum
  perubahan gate ADR-002; **282/275** adalah angka historis dari mirror lama
  `namlah-work/` (**sudah dihapus 28 Nov 2026**, commit `24f3c7a`), bukan angka
  root. Lihat [`MENU-MATRIX.md`](MENU-MATRIX.md).
- Smoke write per role belum diverifikasi menyeluruh; bukti yang ada terbatas
  pada 16/16 langkah dengan 4 akun uji.
- Belum ada cron yang mengubah `x_state='expired'` otomatis; guard memakai
  perbandingan `x_expires_at > now()`.
- Login belum memakai 2FA meskipun enam API TOTP tersedia.

## 7. Catatan membership activation (ADR-002, modul `namlah_membership`)

Gate baru untuk `x_namlah.membership` (`_gates_status()` → `fee/course/approval/ready`):

| Gate | Syarat | Kegagalan |
| --- | --- | --- |
| `fee` | `free` atau invoice lunas di **satu ledger** dengan `analytic_distribution` koloni (`account.move._namlah_analytic_distribution`). | `x_status` tetap `pending`; `action_activate()` tidak menulis `active`. |
| `course` | `slide.channel.partner.member_status='completed'` pada channel sesuai `ROLE_COURSE_MAP`/`x_course_code`. | Sama seperti di atas. |
| `approval` | Mode `none` lolos; koloni baru wajib `admin`; `ratu`/`ratu_or_admin` butuh `x_approved_by_id` + `x_approved_at`. | `403`/`AccessError` lewat `action_approve()`, audit tidak ditulis. |

Koloni baru = `hr.department` `draft` + partner koloni + membership `pending`;
department/role/QR hanya aktif setelah approval admin. Template pusat
`AKT-SEMUT-BARU-01` (anggota, `ratu_or_admin`) dan `AKT-KOLONI-BARU-01`
(koloni, `admin`, `x_creates_department=True`) yang menentukan gate
fee/course/approval; QR role diterbitkan dari `action_activate()` setelah gate
terpenuhi, bukan saat pendaftaran (D4/D7). ACL memakai
`x_namlah_koloni_code` (bukan `company_ids`); cron harian menandai
`valid|due|expired` dan mencabut role saat expired, cron bulanan mengirim
pengingat WA/Telegram secara best-effort.
