# Katalog Template Sarang Semut

> Status: **DRAFT usulan** (30 Nov 2026)  
> Dasar: wawancara fondasi Bagian 4, ADR-001, GATE-MATRIX, `x_namlah.work.template`.

## 1. Prinsip

- **Template adalah definisi SOP global/platform**. Admin yang membuat/mengubah.
- **Aktivitas adalah menu kontrol Ratu** untuk memilih/menerapkan template di koloninya.
- Pekerjaan penting wajib lewat template jika butuh **validasi Ratu/Admin** dan/atau **proof of work**.
- Hasil template bisa berupa **project task** (ada assignee/misi) atau **record langsung** (tanpa assignee), tetapi tetap wajib jejak `template_id`, versi, status, event, dan audit.
- Template punya **versi, masa berlaku, riwayat perubahan**.

## 2. Model konsep

| Objek | Peran | Owner |
|---|---|---|
| `x_namlah.work.template` | Definisi SOP/template platform | Admin platform |
| Penerapan template koloni | Konfigurasi aktif/nonaktif, parameter terbatas per koloni | Ratu koloni (sesuai izin) |
| `project.task` / record eksekusi | Hasil penerapan template | `namlah_project` / domain owner |
| Proof record/event | Bukti stage | domain owner + audit |
| Audit/event | Jejak perubahan dan keputusan | platform audit |

## 3. Field minimum template (usulan)

| Field | Wajib | Keterangan |
|---|---:|---|
| `code` | Ya | Kode stabil, mis. `MIS-KURIR-01`. |
| `name` | Ya | Nama manusia. |
| `kind` | Ya | `aktivitas` hasil kontrol/menu, `misi` operasional, `review` kurasi/approval, `onboarding` membership/e-learning. |
| `domain` | Ya | `membership`, `catalog`, `logistics`, `community`, `elearning`, `finance`, `security`, dll. |
| `menu_code` | Ya | Konteks menu/gate. |
| `role_codes` | Sesuai tipe | Role yang boleh/harus menjalankan. |
| `step_codes` / stages | Ya | Tahapan kerja. |
| `proof_schema` | Sesuai tipe | Proof per stage: QR, GPS, foto, file, teks, konfirmasi pihak, checklist. |
| `approval_mode` | Sesuai tipe | `none`, `ratu`, `admin`, `ratu_or_admin`, `buyer`, `external`. |
| `sla` | Opsional | Batas waktu per stage/total. |
| `reminder_policy` | Opsional | Reminder otomatis, eskalasi, overdue. |
| `kpi_schema` | Opsional | Metrik keberhasilan. |
| `creates_record` | Ya | `task`, `record`, `both`. |
| `target_model` | Jika record | Model target, mis. membership/submission/shipment. |
| `version` | Ya | Versi template. |
| `valid_from`/`valid_until` | Opsional | Masa berlaku. |
| `active` | Ya | Bisa dipakai. |
| `platform_owned` | Ya | Hanya Admin ubah definisi. |
| `metadata` | Opsional | JSON schema ekstensi. |

## 4. Katalog tipe template awal

| Kode tipe | Contoh | Hasil | Proof khas | Approval |
|---|---|---|---|---|
| Pendaftaran semut | daftar akun → pilih koloni → Semut-ID | record + task opsional | OTP/telepon, verifikasi | none/admin |
| Aktivasi peran-ID | kurir/kasir/surveyor/marketer | membership/task | kursus, dokumen, approval | Ratu/Admin |
| Kurasi produk/jasa | submission katalog | task kurasi | foto, data produk, review | Ratu/Admin |
| Kurasi kategori | usulan kategori baru | task kurasi | justifikasi, contoh | Admin/Ratu sesuai kebijakan |
| Pengiriman/logistik | pickup → transit → delivered | task misi | QR produk, GPS, QR penerima, foto | Ratu/Admin/buyer confirm |
| Survei lokasi/produk | survei lapangan | task misi | GPS, foto, form | Ratu/Admin |
| Pembelian/fulfillment | order → bayar → kirim | record + task | bukti bayar, konfirmasi pembeli | buyer + Ratu/Admin sesuai kasus |
| Moderasi komunitas | laporan konten/forum | task review | screenshot/link, alasan | Ratu/Admin |
| Publikasi artikel | draft → review → publish | record/task | konten, review | Ratu/Admin |
| Onboarding e-learning | enroll → selesai → lulus | record + task | completion, kuis/skor | sistem/Admin |
| Audit/sensus | audit koloni/data | task | checklist, lampiran | Admin/Ratu |

## 5. Proof schema (usulan)

| Tipe proof | Data minimum | Validasi | Contoh |
|---|---|---|---|
| `qr_product` | QR payload/id produk | produk cocok task | kurir ambil barang |
| `qr_semut` | Semut-ID/role QR | penerima/aktor valid | serah terima |
| `gps` | lat,lng,accuracy,timestamp | dalam radius/SLA opsional | sampai lokasi |
| `photo` | file/hash/timestamp | file ada, ukuran/tipe valid | bukti kirim/survei |
| `file` | attachment | tipe/ukuran | dokumen |
| `text` | catatan | non-empty jika wajib | laporan |
| `checklist` | item bool | semua wajib terpenuhi | audit |
| `buyer_confirm` | buyer id + timestamp | buyer cocok order | konfirmasi terima |
| `course_complete` | course id + completion | server-side completion | onboarding |

## 6. Lifecycle template

1. **Draft** — dibuat Admin.
2. **Review** — dicek SOP, proof, role, SLA.
3. **Published** — tersedia di katalog platform.
4. **Applied** — Ratu mengaktifkan/menerapkan ke koloni (parameter terbatas).
5. **Deprecated** — versi lama tidak untuk tugas baru.
6. **Archived** — histori saja.

Aturan: perubahan definisi global membuat **versi baru**; tugas lama tetap menunjuk versi lama.

## 7. Gate eksekusi

- Mutasi penting dicek: template aktif ada, aktor punya role, scope koloni/aliansi valid.
- Task tidak boleh `fold/selesai` jika proof wajib belum terpenuhi.
- Force-stage hanya oleh aktor berwenang dengan alasan wajib dan audit.
- Record langsung tanpa assignee tetap memancarkan event `template.applied`/`record.created`.

## 8. Backlog implementasi

- Tambah field `domain`, `creates_record`, `target_model`, `proof_schema`, `version`, `valid_from/until` pada `x_namlah.work.template` (atau model pelengkap).
- Buat model `x_namlah.template.application` per koloni.
- Buat proof engine generik per stage.
- Buat dashboard penerapan template oleh Ratu.