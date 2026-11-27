# eLearning Biola (namlah_violin_elearning)

Modul Odoo **murni berbasis website_slides** — tanpa controller, view, atau aset kustom.

## Isi kursus

**Belajar Biola: Dari Nol hingga Mahir** (channel_type `training`, enroll `public`)

- 21 artikel (Level 1–4) — konten rich HTML murni: kuis kilat klik-jawab di artikel,
  accordion latihan, checklist Interaktif, glosarium
- 25 gambar edukatif SVG di `static/src/img/`
- 3 video tutorial native (YouTube) di Level 1, 2, 3
- 5 kuis per level + kuis akhir — penilaian oleh engine eLearning Odoo bawaan
- "Ringkasan & Cheatsheet Kursus" sebagai materi bonus

## Instalasi / update

1. Letakkan modul di addons path
2. Install / upgrade modul (`-u namlah_violin_elearning`)
3. Buka menu eLearning di website

## Catatan teknis

- Konten interaktif ditulis dengan `<details>`, radio + `:checked`, dan checkbox —
  aman terhadap sanitizer `html_content` Odoo (no `<script>`).
- File `course.xml` memakai `noupdate="1"` — re-import tidak menimpa perubahan konten di DB.
  Untuk menyegarkan konten setelah edit XML, jalankan update module lalu push isinya ke DB
  (lihat skrip sinkron di repo Lokalmart, folder catatan task).
