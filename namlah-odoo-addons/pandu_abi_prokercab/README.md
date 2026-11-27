# Pandu ABI — PROKERCAB (Odoo 20)

Mengubah dokumen **PROGRAM KERJA CABANG (PROKERCAB) Pimpinan Cabang Pandu
Ahlulbait Indonesia Kabupaten Jember, Periode 2025–2030** menjadi data Odoo
Namlah yang bisa dipakai langsung sebagai **aktivitas koloni Pandu**.

## Pemetaan dokumen → Odoo

| Sumber dokumen | Record Odoo |
|---|---|
| Koloni Pandu Jember | `hr.department` + `res.partner` dengan `x_namlah_koloni_code = koloni_pandu_jember` |
| PROKERCAB Jember 2025–2030 | `project.project` `PROKERCAB Pandu ABI Kabupaten Jember 2025–2030` |
| `1. DEPARTEMEN KADERISASI DAN ORGANISASI` | `project.task` `DEPT-01` (induk) |
| `Program 1: Melaksanakan Pedoman dan SOP Perkaderan Pandu ABI` | `project.task` `PROG-01` (subtask, `x_namlah_plan_code = PROKERCAB-JEMBER-2025-2030-KADER-01`) |
| `Keluaran (Output)` | `x_pabi_output` pada task PROG-01 |
| `Manfaat (Outcome)` | `x_pabi_outcome` pada task PROG-01 |

Kedua task memakai `x_namlah_koloni_code = koloni_pandu_jember`, sehingga
langsung tampil di feed **`/api/activity/koloni?koloniCode=koloni_pandu_jember`**
dan di menu **Project ▸ PROKERCAB Pandu ABI ▸ Aktivitas Koloni Pandu**.

Kode `koloni_pandu_jember` sengaja sama dengan fallback koloni Pandu Jember di
`packages/namlah_shared/lib/src/namlah_api.dart` agar Superapp dan Odoo
menggunakan identitas koloni yang identik.

## Instal / update

```powershell
$PY = "C:\Users\semua\odoo\venv\Scripts\python.exe"
$ODOO = "C:\Users\semua\odoo\venv\Scripts\odoo"
$CFG = "C:\Users\semua\odoo\odoo.conf"

# instal modul baru
& $PY $ODOO -c $CFG -d namlah -i pandu_abi_prokercab --stop-after-init

# atau setelah edit kode XML
& $PY $ODOO -c $CFG -d namlah -u pandu_abi_prokercab --stop-after-init
```

Restart server Odoo setelah instal/update agar registry memuat modul baru.

## Verifikasi

1. Buka **Project ▸ PROKERCAB Pandu ABI** — harus ada 1 project PROKERCAB.
2. Buka project tersebut → tab **Tasks/Activities** — harus ada task Departemen
   dengan 1 subtask Program 1.
3. Buka subtask Program 1 → halaman **PROKERCAB** — field Keluaran & Manfaat
   terisi sesuai dokumen.
4. `GET /api/activity/koloni?koloniCode=koloni_pandu_jember` (dengan sesi)
   harus mengembalikan task-task di atas.

## Menambah program/departemen berikutnya

Edit `data/prokercab_data.xml`, tambahkan `<record model="project.task">`
dengan `x_pabi_kind`, `x_pabi_code`, `x_pabi_output`, dan `x_pabi_outcome`, lalu
 Jalankan `-u pandu_abi_prokercab`. Karena data memakai `noupdate="1"`, catatan
yang sudah diedit pengguna tidak akan ditimpa.
