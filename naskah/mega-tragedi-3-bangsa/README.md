# Mega Tragedi 3 Bangsa — Proyek Buku Cetak

Trilogi **Buku Cahaya · Buku Api · Buku Tanah**, dirancang sejak awal sebagai **tiga jilid cetak dalam satu set** (bukan serial episodik). Pembaca yang disapa adalah remaja pemikir yang belum pernah belajar metafisik atau filsafat Islam; tokoh utamanya adalah **Adam dan keturunannya**.

**Status saat ini:** **28 bab + 3 "Surat untuk pembaca" sudah selesai ditulis** di `buku-1-cahaya/`, `buku-2-api/`, dan `buku-3-tanah/`. World building tetap menjadi pagar: hukum, tokoh, kronologi, artefak, epigraf, dan kerangka bab tidak diubah saat prosa ditulis. Verifikasi terakhir: 28 bab lolos cek format, 298 grup sitasi / 331 penanda rentang-angka dengan 0 ujung gagal.

---

## 1. Daftar file dan urutan baca

| File | Isi | Urutan |
|---|---|---|
| `00-bible-dunia.md` | **Induk.** Premis, pagar sumber, kosmologi, tiga bangsa, 7 hukum cahaya, makar, ibadah, gaya | 1 |
| `01-daftar-tokoh.md` | Adam, Iblis/al-Ḥārith, pendukung per buku, figur yang dilarang disalahgambarkan | 2 |
| `02-peta-sumber-jilid.md` | Peta klaster file Biharul Anwar → material world building; celah & kehati-hatian | 3 |
| `03-kronologi-dan-artefak.md` | 19 tahap kronologi, 11 artefak benang merah, peta kristal, kalender | 4 |
| `04-epigraf-dan-glosarium.md` | Bank epigraf, template Lembar Arsip, glosarium Arab, aturan gaya | 5 |
| `05-kerangka-bab-buku-cetak.md` | **10 + 9 + 9 bab** lengkap dengan epigraf, adegan, hukum, artefak, dan Surat untuk pembaca | 6 |

Saat prosa mulai ditulis, tambahkan direktori:

```
buku-1-cahaya/   bab-01.md … bab-10.md   surat-untuk-pembaca.md
buku-2-api/      bab-01.md … bab-09.md   surat-untuk-pembaca.md
buku-3-tanah/    bab-01.md … bab-09.md   surat-untuk-pembaca.md
```

---

## 2. Cara baca sitasi

`Jxx:nn` adalah **penanda lokasi ganda** pada file laporan `biharul-anwar-jilid-xx-*.md`. Angka `nn` bisa berupa:

1. **Nomor baris markdown** laporan (mis. `J54:66` = baris 66, tempat riwayat Qalam tersungkur), atau
2. **Halaman internal reader** `?page=nn` / kolom `nn (nn−2)` (mis. `J54:202` = halaman internal 202, baris yang sama dengan `J54:66`).

Keduanya sah dan kadang dipakai bersisian untuk satu riwayat yang sama. Cara praktis membedakannya:

- Buka file yang sesuai dengan kode `Jxx` (daftar lengkap di `02-peta-sumber-jilid.md`).
- Jika `nn` **melebihi jumlah baris file**, maka `nn` pasti halaman internal.
- Jika `nn` masih dalam jumlah baris, cocokkan isi baris itu dengan klaim; jika cocok, itu nomor baris.
- `TP`, `IND`, `DJ` **selalu** nomor baris: masing-masing `biharul-anwar-tema-penciptaan.md`, `biharul-anwar-indeks-tematik-54-58.md`, `biharul-anwar-daftar-jilid.md`.
- Kode laporan agen `F60`, `F58`, dll. sudah diseragamkan menjadi `J60`, `J58`. Kode `J11A` = jilid 11 *adam-iblis*; `J11N` = jilid 11 *kisah para nabi*.

Penomoran halaman laporan memakai `internal (cetak)` dengan `cetak = internal − 2`; angka sitasi memakai **internal**, bukan cetak. Verifikasi terakhir: **727 grup sitasi / 0 gagal** — setiap angka ditemukan sebagai baris markdown atau penanda halaman internal pada file yang bersangkutan.

Naskah sumber adalah **laporan "Pendalaman"** (ringkasan + frasa Arab pendek + tautan ablibrary), **bukan terjemahan hadits lengkap**. Terjemahan Indonesia di dokumen proyek adalah **terjemahan kerja**.

---

## 3. Aturan yang tidak boleh dilanggar

1. **Tuhan bukan tokoh.** Ia hukum, firman, artefak, dan akibat — bukan karakter yang berdialog panjang.
2. **Pembaca bukan tokoh.** Remaja disapa hanya di "Surat untuk pembaca" pada akhir tiap buku.
3. **Iblis tidak bertobat.** Makar berlangsung sampai kiamat; tidak ada rekonsiliasi final.
4. **Bukan dualisme.** Jin ada yang beriman; pengaruh makhluk berjalan atas izin; daya cipta milik Tuhan.
5. **Adegan dulu, hukum kemudian.** Pembaca melihat akibat, lalu menamainya di Lembar Arsip.
6. **Jujur soal istilah.** *Kristal*, *asap sebagai bahan jin*, dan *makar abadi* adalah **istilah novel**, harus ditandai demikian; pengganti bersumber ada di `00-bible-dunia.md` §1.1.
7. **Tidak ada adegan pasca-kiamat yang direka.** Akhir hanya memakai frasa yang ada: matahari dari barat, bumi diganti, zaman berputar, ‘Arsy-cermin.
8. **Celah sumber dibiarkan.** `J76:88` h. 106–111 tidak terbaca; jilid 12–53 dan 120+ tidak ada di workspace; `J61`–`J63` tersedia tetapi belum diekstraksi.

**Koreksi tercatat:** `J106` ternyata **ada** (`biharul-anwar-jilid-106-tatimmat-kitab-al-ijazat.md`), memuat ijazah 63–80; laporan agen pembaca yang menyatakan tidak ada sudah dibatalkan di `02-peta-sumber-jilid.md`.

---

## 4. Format buku cetak

- **Epigraf** 1–2 kalimat di awal tiap bab.
- **Lembar Arsip** di akhir bab: sitasi `Jxx:nn` sesuai §2, catatan "ini salah satu versi; Biharul Anwar sendiri merukankan versi lain", dan satu hukum yang bekerja.
- **Surat untuk pembaca yang belum pernah belajar metafisik** — tepat satu halaman di akhir tiap buku.
- **Glosarium Arab ringan** di akhir jilid 3 (atau ringkas di tiap buku).
- Nada: **reflektif dengan tensi gelap**. Bukan "orang baik vs orang jahat", melainkan tiga cara gagal menjaga amanah.
- Ilustrasi/imajinasi: kristal/hologram adalah **metafora visual**, bukan klaim literal naskah.

---

## 5. Siap untuk tahap berikutnya

Kerangka 28 bab sudah ada di `05-kerangka-bab-buku-cetak.md`. Langkah berikutnya, bila diperintahkan: menulis prosa **Buku 1 bab 1** dengan membaca kembali `J54:368` dan `J54:66` sebagai sitasi langsung, lalu menempelkan Lembar Arsip sesuai template di `04-epigraf-dan-glosarium.md`.
