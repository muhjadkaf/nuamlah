# Namlah Web Backend (`namlah_web_backend`)

Lapisan **keamanan (restriction global) + tampilan per peran** untuk backend `/web`
Suite Namlah di Odoo 20. Scope fase ini: **Namlah Koloni (model `x_namlah.*`) +
Misi Namlah (Project)** — sesuai keputusan 14 Nov 2026.

## Policy akses (ringkas)

| Pihak | `company_ids` | Terlihat |
|---|---|---|
| Ratu (internal via `namlah_security.group_namlah_ratu` + `base.group_user`) | `[Koloni ybs]` | HANYA record company-nya → koloninya saja |
| Administrator Namlah Institute (`base.group_system`, akun `namlah@g.com`) | root + semua company pilot | **Satu-satunya** yang melihat record di luar kode koloni, termasuk global "Institute-owned" |
| Portal user | koloni-nya (di-set post_init) | data koloninya saja; tidak lebih |
| API gateway (`su=True`) | — | bypass rules; aplikasi Flutter/API tidak berubah |

Di Odoo 20 tidak ada `ir.rule` — akses terpadu di `ir.access`:

* access **dengan grup** = **permission** (di-OR) — tidak dipakai untuk mempersempit di sini;
* access **tanpa grup** = **restriction** (di-AND ke semua user) — inilah mekanisme modul ini,
  sama seperti `project_comp_rule` bawaan Project, diketatkan: `company_ids + [False]` → `company_ids`.

Karena restriction tidak bisa dikecualikan per grup, "Institute-only globals" dicapai dengan
kebijakan: **tidak ada record `company_id = NULL`** di scope ini — record tanpa kode koloni
*di-root-kan* (`base.main_company` = "Namlah Institute"). Institute admin memegang root →
melihat semua; Ratu tidak.

## Cara kerja scope

1. Koloni = `res.company` (`kind=koloni`, anak root Namlah Institute) — keputusan §4.5
   `Docs/Perencanaan-Namlah.md`.
2. `x_namlah.*` `company_id` kini **stored computed**: diturunkan dari kode koloni lewat
   mapping `partner.x_namlah_koloni_code` → `company.partner_id` (alias `namlah_institute` → root):
   - membership, submission, product image, review, review image, chat, comment ← `x_koloni_code`
   - koloni.link ← `x_from_koloni_code` (sisi pengusul = pemilik record)
   - mega.catalog.pick ← `x_source_koloni_code`
   - event → selalu root Institute
   - Tanpa kode → root Institute.
3. `project.project._compute_company_id`: kode koloni → company; lalu account/partner;
   sisanya root Institute. `project.task` ikut project (compute recursive bawaan);
   `project.milestone` pakai restriction relasional `project_id.company_id`.
4. `post_init` (idempotent & additive): backfill SQL (project → task → custom → event),
   lalu:
   - **tambah** company koloni ke `company_ids` user aktif ber-partner berkode koloni;
   - **cabut** company root dari user koloni non-admin-Institute (koloni jadi main company);
   - **promosikan** anggota `namlah_security.group_namlah_ratu` / `group_namlah_admin`
     menjadi internal (`base.group_user`, cabut `base.group_portal` yang disjoint).
   Tidak menghapus grup/record apa pun selain yang disebut.

**Dijalankan sekali di install.** Untuk DB yang sudah terpasang, langkah-langkah di atas
diterapkan manual via skrip sekali-jalan (`fix_*` di mesin owner); lihat git history.

## Tampilan per peran (menu)

| Menu | Sebelum | Sesudah |
|---|---|---|
| Koloni Link (`namlah_core.namlah_menu_koloni_link`) | group_user | **group_system** |
| Kurasi Mega (`namlah_core.namlah_menu_mega_pick`) | group_user | **group_system** |
| WhatsApp Log (`namlah_whatsapp.namlah_menu_whatsapp_log`) | group_user | **group_system** |
| Telegram Log (`namlah_telegram.namlah_menu_telegram_log`) | group_user | **group_system** |
| Kurasi Katalog (`namlah_catalog.namlah_menu_kurasi_katalog`) | group_user | **group_system** |
| `Namlah Role Ratu` / `Namlah Role Admin` | — | implied `project.group_project_user` (menu **Misi Namlah** tampil) |

Sisa menu Namlah Koloni (Beranda, Dashboard Produk Koloni, Komunitas, FAQ, Membership,
Submission, Foto Produk, Ulasan, Chat, Komentar SOP) tetap `group_user`; **kontennya**
di-scope restriction.

## Keterbatasan / catatan

- `res.partner` sengaja TIDAK diberi restriction (data master referensi lintas koloni; pola
  standar Odoo). Visibilitas partner antar-koloni tetap seperti sekarang.
- PIC LokalMart internal ikut ter-scope ke `company_ids` mereka (PIC Nasional melihat
  submission `mega_lokalkaryabakti` milik PT LKB — itu branch-nya sendiri, bukan Institute-owned;
  PIC Kecamatan hanya wilayah+koloni) — konsisten dengan "cakupan via company_ids".
- Root Institute (`base.main_company`) = hanya admin Institute — di seluruh scope modul ini,
  termasuk data "global" yang tidak berkode koloni.
- Data kanonik pilot punya dua inkonsistensi kode yang sudah dinormalisasi saat backfill:
  `namlah_institute` (project/tasks Institute) → root; alias ditambahkan di mapping.
- Keputusan data pilot (dikerjakan manual 14 Nov 2026, BUKAN di hook): project koloni
  `Ojek & Kurir Koloni LocalPilot` & `Onboarding Koloni` diubah `privacy_visibility`
  `portal` → `employees` agar tim internal koloni bisa melihat misinya (restriction company
  tetap menyaring lintas koloni).
- Menu bawaan aplikasi lain (Sales/HR/Discuss/dsb.) tetap tampil untuk internal; fase ini
  hanya menyaring menu lintas-koloni Namlah. Penyembunyian menu total = fase berikut.
- `group_namlah_admin` (Admin aplikasi Namlah) **bukan** lintas koloni — sesuai keputusan owner.
  Bila nanti admin aplikasi harus lintas koloni, beri dia company root di `company_ids`.
- Portal access records (`namlah_security`) tidak diubah; portal ikut ter-restriction koloni.
- Stage rules bawaan (`project_project_stage_rule`, `task_type_visibility_rule`) tidak diubah
  (stages tetap berbagi lintas koloni — fold stage dipakai semua).

## Verifikasi pasca-install / setelah ubah data

```powershell
& "C:\Users\semua\odoo\venv\Scripts\python.exe" "C:\Users\semua\Desktop\Lokalmart\namlah-odoo-addons\namlah_web_backend\verify_namlah_web_backend.py"
```

Skrip boot registry DB `namlah`, lalu membandingkan jumlah record yang terlihat oleh
`ratu.pilot@namlah.local` vs admin Institute per model, plus status menu, restriction
built-in, dan uji `has_access('write')` pada membership koloninya.

Terakhir diverifikasi 14 Nov 2026: ratu = [Koloni Local Pilot] saja;
`ratu has_access write membership koloninya: True`; semua restriction aktif; built-in
project restrictions nonaktif; admin Institute melihat seluruh model.

## Update setelah perubahan

```powershell
& "C:\Users\semua\odoo\venv\Scripts\python.exe" "C:\Users\semua\odoo\venv\Scripts\odoo" server -c "C:\Users\semua\odoo\odoo.conf" -d namlah -u namlah_web_backend --stop-after-init
```

Setelah install/update, **restart** proses Odoo yang jalan (registry memuat ulang) agar
caching access rights tidak basi.
