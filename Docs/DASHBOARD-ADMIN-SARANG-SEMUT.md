# Dashboard Admin Sarang Semut

> Status: **DRAFT usulan** (30 Nov 2026)  
> Dasar: wawancara Bagian 4 & 7, GATE-MATRIX, kebutuhan kontrol real-time.

## 1. Tujuan

Dashboard admin adalah pusat kendali real-time untuk mengevaluasi, mereview, melihat, mengontrol, dan mengedit pergerakan record data yang melewati gate platform.

## 2. Persona

| Persona | Scope | Aksi utama |
|---|---|---|
| Administrator/Raja Koloni | Semua koloni/data | semua aksi, override dengan alasan, audit global |
| Ratu Koloni | Koloni sendiri + aliansi | approve/reject, reassign, apply template, moderasi, kontrol unit |
| Auditor | read-only sesuai izin | lihat audit, ekspor laporan |

## 3. Widget utama

1. **Gate Health** — template hilang, proof tertunda, approval tertunda, akses ditolak, SLA overdue.
2. **Task/Record Flow** — antrean task dan record langsung hasil template, difilter per domain/status/template.
3. **Event Stream** — pergerakan record terbaru (template applied, proof submitted, approved/rejected, published, moderated).
4. **Membership & Role** — pending, expired, due reminder, bypass backend.
5. **Catalog Curation** — submission produk/kategori, status kurasi.
6. **Community Moderation** — laporan, konten tersembunyi, insiden LiveKit.
7. **KPI Unit** — throughput, SLA, backlog, completion, rating kelas.

## 4. Aksi kontrol

| Aksi | Wajib alasan | Audit |
|---|---:|---:|
| Approve/reject | Ya | Ya |
| Reassign | Ya | Ya |
| Force stage | Ya, kuat | Ya + event khusus |
| Grant/revoke access | Ya | Ya |
| Hide/unhide content | Ya | Ya |
| Apply/deactivate template di koloni | Ya | Ya |
| Edit record sensitif | Ya | Ya, before/after |

## 5. Sumber data

- `x_namlah.work.template`, template application, task/record hasil template.
- `x_namlah.event` / event audit.
- `x_namlah.data_access`.
- membership, catalog submission, discuss moderation, e-learning completion.

## 6. Prinsip UX

- Real-time/near-real-time (polling/websocket/event bus).
- Filter global: unit, aliansi, domain, template, role, status, periode.
- Drill-down dari metrik ke record sumber.
- Aksi massal hanya untuk kasus aman dan tetap teraudit.
- Backend Odoo sumber utama; web/mobile menampilkan ringkasan operasional.