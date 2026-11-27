# `Validasi Produk` — Arsitektur & Review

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
| Label launcher | `Validasi Produk` |
| Kategori | `Kurasi` |
| Role yang melihat | `ratu`, `admin` (`beranda_screen.dart:253-259`) |
| `instituteOnly` | tidak |
| Alias | tidak ada (juga dapat dibuka dari submenu "Validasi Ratu" di Akun Saya) |
| File UI utama | `apps/namlah_app/lib/screens/ratu_screen.dart` |
| Layar turunan | widget antrean submission di file yang sama, dialog alasan penolakan, panel antrean role, panel permintaan bergabung koloni |

## 2. Perilaku semestinya

- **Happy path:** Ratu/admin membuka menu → tiga antrean submission dimuat (`pending`, `published`, `rejected`) bersama antrean perubahan role dan permintaan bergabung → Ratu memilih Terbitkan atau menolak dengan alasan → `PATCH /api/products/submissions/:id` menulis status, `product.product`, dan task kurasi terkait → daftar dimuat ulang.
- **Empty state:** Belum ada submission → ketiga tab antrean kosong; tidak ada role/join request → panel terkait kosong; daftar ditolak menampilkan pesan bila kosong.
- **Error state:** `403` bila bukan Ratu/admin; `404` bila submission bukan milik koloni actor; `400` bila status bukan `pending` untuk publish/reject; alasan penolakan wajib diisi oleh dialog (`ratu_screen.dart:221-247`). Kegagalan jaringan ditampilkan sebagai SnackBar/empty state dengan tombol muat ulang.
- **Batas kewenangan:** Hanya Ratu/admin yang boleh `scope=queue` dan aksi `publish`/`reject` (`products.py:140-146,288-303`). Ratu tidak boleh memindahkan `x_koloni_code` submission ke koloni lain; hanya admin Institute yang boleh mengosongkan/menetapkan koloni lain (`products.py:317-331`). Keputusan role dan join request juga dibatasi `is_ratu_or_admin` (`roles.py:166-168`; `colonies.py:858-861,876-884`).

## 3. Arsitektur (alur data)

```text
UI widget (RatuScreen._load)
  → ApiClient.fetchSubmissionQueue('pending'|'published'|'rejected')
  → GET /api/products/submissions?scope=queue&status=<status>   (3 panggilan)
  → NamlahProducts.submissions (products.py:125)
  → x_namlah.product.submission (x_koloni_code, x_status, x_product_id)
  → tidak ada

UI widget (Terbitkan / Tolak)
  → ApiClient.patchSubmission(id, action, reason, edits)
  → PATCH /api/products/submissions/:id
  → products.submissions_action (products.py:252)
  → x_namlah.product.submission → product.product → project.task kurasi
  → tidak ada

UI widget (panel antrean role)
  → ApiClient.fetchRoleQueue + decideRoleTask / decideRoleRequest
  → GET /api/roles?scope=queue · POST /api/roles/task/:id/decide · POST /api/roles/:id/approve
  → roles.roles_list / roles_task_decide / roles_approve (roles.py:158,345,237)
  → project.task (template role-request) + x_namlah.membership + res.partner
  → notifikasi DM non-fatal (x_namlah.chat.message)

UI widget (panel permintaan bergabung)
  → ApiClient.fetchColonyJoinRequests + decideColonyJoinRequest
  → GET /api/colonies/requests?scope=queue · POST /api/colonies/requests/:id/{approve,reject}
  → colonies.colonies_requests / _decide_join_request (colonies.py:850,868,872,876)
  → project.task (template koloni-join-request) + x_namlah.membership
  → DM ke Ratu koloni tujuan (non-fatal)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `ratu_screen.dart:61-84,99-141,162,221-247,305-330` | tiga antrean submission, aksi, role, join request |
| Klien | `fase2_validasi_kurasi.dart:326,343`; `fase1_parity.dart:226,247,264,516,533` | submission + role + join queue |
| Route | `GET /api/products/submissions`; `PATCH /api/products/submissions/:id`; `GET /api/roles`; `POST /api/roles/task/:id/decide`; `POST /api/roles/:id/approve`; `GET /api/colonies/requests`; `POST /api/colonies/requests/:id/approve`; `POST /api/colonies/requests/:id/reject` | deklarasi `peran=['member'], scope=['koloni']`; guard ratu/admin di handler |
| Controller | `products.py:125-146,252-315`; `roles.py:158-174,237,345`; `colonies.py:850-884` | `namlah_route` deny-by-default + `is_ratu_or_admin` |
| Model | `x_namlah.product.submission`, `x_product_id` → `product.product`, `project.task`, `x_namlah.membership`, `res.partner`, `x_namlah.chat.message` | scope koloni melalui `koloni_or_global`/`koloni_or_admin`; acl rinci: `perlu verifikasi` |
| Eksternal | tidak ada | Auto-enroll kursus saat approve role bersifat non-fatal di Odoo (`roles.py:98-112`) |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/products/submissions` | `scope=queue`, `status` = `pending`/`published`/`rejected` | `submissions[]` | `403` bukan ratu/admin; `401` anonim |
| `PATCH /api/products/submissions/:id` | `action` = `publish`/`reject`/`edit`/`withdraw`, `reason`, `edits` opsional | `productId` saat publish; `ok: true` untuk aksi lain | `400` status/field; `403` role/scope; `404` submission di koloni lain |
| `GET /api/roles` | `scope=queue` | `tasks[]`, `memory[]` | `403` bukan ratu/admin |
| `POST /api/roles/task/:id/decide` | `action`, `reason` opsional | `ok: true` | `403` role/scope; `404` task bukan `role-request` |
| `POST /api/roles/:id/approve` | `action` | `ok: true` | `403` role/scope |
| `GET /api/colonies/requests` | `scope=queue` | `tasks[]` | `403` bukan ratu/admin |
| `POST /api/colonies/requests/:id/approve` · `.../reject` | `reason` opsional | `ok: true` | `403` bukan ratu/admin koloni tujuan; `404` bukan `koloni-join-request` |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: submission berstatus `pending` dengan `x_koloni_code`, `x_store_partner_id`, `x_submitted_by_partner_id`; project dan stage untuk task kurasi/role/join; actor ratu/admin dengan koloni aktif.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk antrean ini; flag keamanan mutasi umum tetap berlaku (`_decorators.py:85-99`).
- Layanan eksternal: tidak ada. Foto produk disimpan sebagai lampiran Odoo; auto-enroll kursus dan DM memakai model Odoo, bukan webhook luar.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `ratu_screen.dart:61-84,99-141,162,221-247,305-330` |
| Klien | `fase2_validasi_kurasi.dart:326-363`; `fase1_parity.dart:226-279,516-553` |
| Route backend | `products.py:125,156,252`; `roles.py:158,237,345`; `colonies.py:850,868,872` |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas Validasi Produk) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: menu menggabungkan tiga antrean berbeda (produk, role, join) dalam satu layar `RatuScreen`; status matriks bergantung pada seed antrean.
- Risiko: publish membuat `product.product` baru atau memperbarui yang sudah tertaut barcode; keputusan salah sulit dibatalkan. Ratu hanya boleh mengubah koloni ke koloninya sendiri. Task kurasi bisa tidak tersinkron bila stage tidak ditemukan.
- Perlu keputusan owner: SLA validasi dan aturan penolakan (alasan wajib saat ini), serta apakah antrean role/join harus tetap berada di menu yang sama dengan Validasi Produk.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `ratu` dan `admin` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (terbitkan, tolak dengan alasan, putuskan role, setujui/tolak join).
- [ ] Origin/role jahat ditolak (`403`), termasuk Ratu yang mencoba koloni lain.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../DASHBOARD-RATU.md`](../DASHBOARD-RATU.md)
- [`../PRODUK-KATALOG-2026-11-16.md`](../PRODUK-KATALOG-2026-11-16.md)
- [`../NAMLAH-FIELDS-AUDIT-2026-11-17.md`](../NAMLAH-FIELDS-AUDIT-2026-11-17.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`
