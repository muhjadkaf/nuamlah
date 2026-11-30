# Rancangan Gerbang Mutasi Terpusat di Aktivitas / Project

> **Status:** Proposed — menunggu ratifikasi owner.  
> **Tanggal:** 27 Nov 2026.  
> **Terhubung:** [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md), [`RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](RENCANA-PEMISAHAN-AKTIVITAS-MISI.md), [`ARSITEKTUR-NAMLAH-PROJECT.md`](ARSITEKTUR-NAMLAH-PROJECT.md).

## 1. Masalah

Saat ini pengamanan mutasi baru berada di dekorator API `namlah_route` (`menu_template_guard`):

- berlaku untuk `POST/PUT/PATCH/DELETE` pada `/api/*`;
- mengecualikan `/api/auth` dan `/api/odoo`;
- Level 1 hanya memeriksa template/SOP aktif per menu;
- Level 2 hanya memeriksa tugas aktif untuk prefix lapangan tertentu.

Akibatnya:

1. Tulisan langsung melalui UI Odoo, ORM, server action, atau modul yang tidak memakai `namlah_route` **tidak melewati gerbang**.
2. `Aktivitas` belum menjadi pusat izin dan pemantauan; baru menjadi kanban task + katalog template.
3. Belum ada antrean persetujuan Ratu/admin dan audit terpusat yang tampil di menu tersebut.

Dokumen ini merancang gerbang yang **fail-closed**, dan tetap tunduk pada ADR-001: `namlah_project` tetap pemilik tunggal domain `project.*`.

## 2. Prinsip

1. **Satu gerbang untuk semua mutasi data Namlah.** Tidak ada `create/write/unlink` langsung ke model yang dilindungi tanpa permintaan mutasi yang sah.
2. **`namlah_project` tetap pemilik `project.*`.** Semua pembuatan/perubahan task tetap lewat Service API `namlah_create_mission`, `namlah_assign`, `namlah_set_stage`, `namlah_submit_proof`, `namlah_decide_proof`.
3. **Gerbang generik bukan pemilik domain.** Logika pembungkus diletakkan di `namlah_core` sebagai mixin + model audit; modul pemilik model mengaktifkan opt-in.
4. **Fail-closed.** Bila konteks tidak memuat bukti permintaan yang disetujui, mutasi ditolak. Mode `log` hanya untuk masa transisi.
5. **Audit append-only.** Setiap mutasi tercatat sebelum dan sesudah perubahan, lengkap dengan actor, task, template, dan keputusan.
6. **Ratu scope koloni; admin global.** Ratu hanya menyetujui mutasi koloninya; admin boleh lintas koloni.

## 3. Arsitektur

```text
Actor di menu (Aktivitas / Misi / Koloni / Kasir / dll.)
        │
        ▼
namlah_api: namlah_gated_route
        │  pilih template aktif + actionCode
        ▼
namlah_project Service API  ──► project.task (milik tunggal)
        │
        ▼
x_namlah.mutation.request   (draft → needs_approval → approved → executed)
        │  Ratu/admin memutus via Aktivitas tab Persetujuan
        ▼
x_namlah.gate.execute()
        │  context: x_namlah_request_id=<id>, bukan boolean bebas
        ▼
Mixin x_namlah.gated pada model target
        │  validasi request + task + approval + scope
        ▼
create/write/unlink asli Odoo
        │
        ▼
x_namlah.mutation.audit + x_namlah.event  ──► hook _namlah_on_mission_event()
```

### 3.1 Komponen baru

| Komponen | Modul | Peran |
|---|---|---|
| `x_namlah.gated.mixin` | `namlah_core` | `create/write/unlink` validator; opt-in per model |
| `x_namlah.mutation.request` | `namlah_core` | Envelope izin + status + bukti keputusan |
| `x_namlah.mutation.audit` | `namlah_core` | Log append-only sebelum/sesudah |
| `x_namlah.gate.execute()` | `namlah_core` | Satu-satunya eksekutor mutasi yang dilindungi |
| Field kebijakan template | `namlah_project` | `x_risk_level`, `x_approval_policy`, `x_target_models` |
| `namlah_gated_route` | `namlah_api` | Menggantikan/menempel `menu_template_guard` |
| Tab **Persetujuan** + **Audit** | Flutter `AktivitasScreen` | Antrean Ratu/admin dan monitoring |

`namlah_core` sudah memiliki `x_namlah.event` dan vocabulary lintas modul (ADR-001 butir 4), sehingga penempatan gerbang generik di sana tidak memindahkan kepemilikan Project.

## 4. Kontrak gerbang

### 4.1 Context yang diakui

Gerbang **tidak** mempercayai boolean seperti `x_namlah_gate_bypass`. Satu-satunya bukti yang diterima:

```python
context = {
    'x_namlah_request_id': 123,      # wajib, FK ke mutation.request
    'x_namlah_gate_exec': True,      # penanda internal eksekutor
}
```

`x_namlah.gate.execute()` mengecek:

1. request berstatus `approved`;
2. `x_task_id` masih aktif (stage belum fold, proof bukan `required/pending`);
3. template masih `x_active=True` dan `x_menu_code` cocok dengan menu asal;
4. actor adalah approver yang sah untuk koloni request;
5. `x_operation` dan `x_target_model` sesuai dengan payload;
6. request belum pernah dieksekusi (idempotensi).

Bila lolos, eksekutor memanggil `super()` dengan context di atas dan langsung menulis audit. Bila gagal, `AccessError` dilempar dan transaksi di-rollback.

Pengecualian sistem hanya diberikan bila `env.uid == SUPERUSER_ID` **dan** `x_namlah_system=True`, dipakai oleh migrasi/cron perdana. Model audit dan event sendiri tidak mengaktifkan mixin agar tidak terjadi rekursi.

### 4.2 Model `x_namlah.mutation.request`

| Field | Fungsi |
|---|---|
| `x_name` / `x_action_code` | Kode aksi dari metadata template (`actionCode`) |
| `x_task_id` | Task `project.task` yang menjadi sumber izin |
| `x_template_id` | Template SOP aktif |
| `x_actor`, `x_koloni` | Pelaku dan scope |
| `x_operation` | `create` / `write` / `unlink` |
| `x_target_model`, `x_target_id` | Model dan record yang diubah |
| `x_payload`, `x_before`, `x_after` | JSON diff |
| `x_status` | `draft`, `needs_approval`, `approved`, `rejected`, `executed`, `failed`, `cancelled` |
| `x_approver`, `x_approved_at`, `x_reason` | Audit keputusan |
| `x_correlation_id` | Menyatukan beberapa mutasi dalam satu SOP |

### 4.3 Kebijakan approval pada template

Ditambahkan di `x_namlah.work.template` (pemilik: `namlah_project`):

- `x_risk_level`: `rendah` / `sedang` / `tinggi`;
- `x_approval_policy`: `auto` / `ratu` / `admin`;
- `x_target_models`: daftar model yang boleh disentuh template, dipisah koma.

Contoh:

| Action code | Risiko | Policy |
|---|---|---|
| `invite_member` | sedang | `ratu` |
| `set_role` (`kasir_id`/`agen_id`) | tinggi | `ratu` |
| `revoke_member` | tinggi | `ratu` |
| `adjust_wallet` | tinggi | `admin` |
| `journal_post` | tinggi | `admin` |
| `submit_proof` | rendah | `auto` (tetap diaudit) |

Approval `auto` tetap membutuhkan task aktif dan tetap menulis audit; hanya tidak menahan eksekusi.

## 5. Perubahan API

Endpoint baru di `namlah_api`, semuanya via `namlah_gated_route`:

| Method | Path | Peran | Fungsi |
|---|---|---|---|
| `POST` | `/api/activity/mutations` | actor ber-task | Ajukan mutasi; membuat/mengambil task lewat Service API |
| `GET` | `/api/activity/approvals` | ratu/admin | Antrean `needs_approval` (scope koloni untuk ratu) |
| `POST` | `/api/activity/mutations/<id>/decide` | ratu/admin | `approve` / `reject` + alasan |
| `GET` | `/api/activity/mutations/<id>/audit` | ratu/admin, actor terkait | Riwayat satu mutasi |
| `GET` | `/api/activity/audit` | ratu/admin | Monitoring dengan filter task/template/actor/model |

Endpoint lama yang sudah ada (`/api/activity/templates`, `/api/activity/templates/<id>/membership`, `/api/activity/templates/<id>/audit`, `/api/missions`) tetap dipertahankan sebagai kompatibilitas, tetapi implementasinya dialihkan ke `namlah_gate.execute()`.

`menu_template_guard` tidak dihapus mendadak; ia menjadi fallback sampai seluruh controller migrat ke `namlah_gated_route`.

## 6. Perubahan tampilan

### Flutter `AktivitasScreen`

Empat tab:

1. **Kanban** — existing.
2. **Template program kerja** — existing.
3. **Persetujuan** — ratu/admin; baris: action, actor, koloni, risiko, waktu, tombol Setujui/Tolak.
4. **Audit** — ratu/admin; filter task/template/actor; detail sebelum → sesudah.

`MisiScreen` tetap terpisah dan tidak menampilkan antrean approval, sesuai pemisahan Aktivitas vs Misi.

### Odoo Project

- Smartbutton **Mutasi** di form `project.task` (jumlah request + audit).
- Action **Audit Mutasi** di menu Project dengan domain `x_task_id != False`.
- Tidak menambah menu baru di luar `Aktivitas`/`Project` agar tidak mengaburkan kepemilikan.

## 7. Rollout

1. **Fase G0 — schema & shadow.** Tambah model/mixin/field, set `ir.config_parameter x_namlah.gate.mode = 'log'`. Update modul via `state='to upgrade'` + restart `odoo-nml` (prosedur yang sudah dipakai; tanpa `-u`). Catat semua pelanggaran tanpa menolak.
2. **Fase G1 — migrasi controller.** Alihkan controller prioritas (`colonies.py`, `activity_templates.py`, `cashier.py`, `roles.py`) ke `namlah_gated_route`.
3. **Fase G2 — opt-in model.** Aktifkan mixin pada: `x_namlah.membership`, `res.partner`, `product.template`, `sale.order`, `account.move`, `project.task`. Model `x_namlah.event`, `x_namlah.mutation.*`, dan tabel internal Odoo tidak diopt-in.
4. **Fase G3 — enforce.** Setelah log 0 pelanggaran, ubah mode ke `enforce`. Backup DB `nml` wajib sebelum perubahan ini.
5. **Fase G4 — UI.** Tambah tab Persetujuan/Audit, jalankan `deploy/build.sh`, hard refresh, uji smoke.

Selama rollout: jangan menyentuh `127.0.0.1:8069`, `odoo-pusaka.service`, atau DB `namlah_local`. Kredensial dan token tetap hanya dari environment/file sementara.

## 8. Kriteria penerimaan

- [ ] Tulisan langsung ke model ter-opt-in tanpa `x_namlah_request_id` ditolak (`AccessError`).
- [ ] Mutasi dengan template nonaktif ditolak (`403`/`AccessError`).
- [ ] Mutasi tanpa task aktif ditolak untuk semua aksi, bukan hanya prefix lapangan.
- [ ] Ratu koloni A tidak dapat menyetujui mutasi koloni B; admin dapat.
- [ ] Setiap mutasi berhasil menghasilkan tepat satu `x_namlah.mutation.audit` dan satu `x_namlah.event`.
- [ ] `check_project_owner.py` tetap OK; `check_deny_by_default.py --enforce --check-inventory` tetap 0 violasi.
- [ ] `check_menu_docs.py --enforce` tetap 0 masalah setelah dokumentasi route baru ditambahkan.
- [ ] `flutter analyze --no-pub lib` tetap 0 error.
- [ ] `deploy/build.sh` menghasilkan `www/main.dart.js` baru dan smoke route `200/ok=true`.

## 9. Pertanyaan yang perlu diputuskan owner

1. Daftar model prioritas di Fase G2 sudah cukup, atau perlu termasuk `product.product`, `stock.move`, dan `res.users`?
2. Mode awal: `log` dulu (disarankan) atau langsung `enforce`?
3. Ratu boleh approve untuk koloninya saja dan admin global — disetujui?
4. Apakah rebuild & deploy web (`deploy/build.sh`) dilakukan bersamaan dengan Fase G4, atau setelah rancangan ini diratifikasi terpisah?

## 10. Status

Rancangan ini **belum diimplementasikan**. Implementasi baru dimulai setelah keputusan owner pada pasal 9.
