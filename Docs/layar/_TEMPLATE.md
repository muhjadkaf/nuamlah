# `<Nama Layar>` — Doc Layar

> Menu induk: [`../menus/<slug>.md`](../menus/<slug>.md)
> File UI: `apps/namlah_app/lib/screens/<file>.dart`
> Status: <salah satu label di [`../menus/_TEMPLATE.md`](../menus/_TEMPLATE.md)>
> Review terakhir: <YYYY-MM-DD>

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `<persis di kode>` |
| File | `apps/namlah_app/lib/screens/<file>.dart` |
| Menu induk | `<nama menu>` |
| Dipanggil dari | `<widget/layar pemanggil>` |
| Argumen routed | `<daftar argumen>` |

## 2. Tampilan & interaksi

- **Tampilan utama:** <ringkasan widget yang tampil>.
- **Aksi pengguna:** <tombol/form/gesture utama>.
- **Empty/error state:** <perilaku bila kosong atau gagal>.

## 3. Alur data

```text
<widget>
  → ApiClient.<method>
  → <METHOD> /api/...
  → <controller Odoo>
  → <model>
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `<file:baris>` | |
| Klien | `<file:baris>` | |
| Route | `<METHOD> /api/...` | |
| Controller | `<file:baris>` | |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `<file:baris>` |
| Route backend | `<file:baris>` |
| Smoke test | `belum ada` / `2026-11-27 (read-only)` |

## 6. Gap & referensi

- Gap/risiko: <... atau `tidak ada`>.
- Referensi: <doc menu induk, doc terkait>.
