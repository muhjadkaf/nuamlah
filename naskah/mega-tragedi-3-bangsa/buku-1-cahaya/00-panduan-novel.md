# Panduan Penulisan Ulang Buku I — Mode Novel

> Dokumen ini dipakai agen yang menulis ulang Bab 1–10. Sumber ringkas ada di `versi-ringkas/bab-XX.md`.
> Hasil akhir menimpa `bab-XX.md` di folder ini, lalu PDF cetak di-build ulang.

---

## 1. Tujuan

Ubah ringkasan reflektif menjadi **novel**: adegan, tokoh, dialog, indra, keputusan, akibat, dan ketegangan. Yang tadinya dijelaskan sebagai hukum harus **terjadi** di dalam adegan.

**Rumus:** *Jangan mengatakan "cahaya tidak habis karena dilihat". Tunjukkan seseorang/pen cahaya dipandang berulang kali sampai yang memandang berubah, sementara cahaya tetap sama.*

---

## 2. Target panjang

- **7.200–7.800 kata** untuk badan tiap bab (tidak termasuk epigraf dan Lembar Arsip).
- **7–9 adegan** per bab, dipisahkan baris `* * *`.
- Rata-rata adegan 900–1.100 kata. Tiap adegan punya:
  1. tempat/waktu yang_jelas (walau tempat itu masih "sebelum ada tempat"),
  2. satu tindakan nyata,
  3. satu konflik atau keputusan,
  4. satu detail indrawi (cahaya, suara, bau, suhu, tekstur),
  5. satu lanjutan yang menggantung ke adegan berikutnya.

---

## 3. Pagar kanon (tidak boleh dilanggar)

- Tuhan **tidak pernah** menjadi tokoh dialog. Firman ditulis sebagai **peristiwa**, bukan percakapan panjang.
- Iblis/al-Ḥārith **tidak bertobat**; makar berlangsung sampai kiamat; tidak ada rekonsiliasi final.
- **Tidak ada** adegan pasca-kiamat rekaan atau hisab detail.
- Bukan dualisme: api menguji, tidak memusnahkan; kuasa jin terbatas atas izin; daya cipta tetap milik Tuhan.
- Istilah `kristal`, `makar abadi`, dan "asap sebagai bahan jin" adalah **istilah novel**, bukan frasa literal sumber. Penandaan tetap ada di Lembar Arsip.
- Jin berasal dari `نار السموم`, bukan asap; asap hanya metafora novel bila dipakai.
- `Umm al-Kitāb`/Lauh tidak berubah; yang bisa dihapus adalah catatan amal. (Bab 4 Buku III, bukan di sini.)
- Nama, urutan artefak, dan angka yang bersaing tetap seperti di sumber ringkas; celah dicatat di **Catatan versi**, bukan dikarang bebas.

---

## 4. Bahasa dan sudut pandang

- Narasi **orang ketiga**. Fokal boleh berpindah antar-bab (Qalam, Lauh, Adam, Hawwa’, malaikat), tapi stabil di dalam satu adegan.
- **Dilarang** menyapa pembaca di narasi: tidak ada `kau`, `engkau`, `kamu`, `Bayangkan`, `Jangan`, `Pikirkan`, `perhatikan`.
- **Diperbolehkan** `kau/engkau` hanya di dalam **dialog antar tokoh** (di antara tanda kutip).
- Dialog kubebaskan, tetapi:
  - beri tanda kutip yang jelas,
  - jangan membuat Tuhan bersuara sebagai tokoh,
  - jangan menambah klaim teologis baru; dialog hanya mengungkap karakter, keraguan, hasad, atau ketaatan yang sudah ada di sumber.
- Di **Catatan versi** Lembar Arsip, tambahkan tepat kalimat ini:
  `Dialog dan monolog interior dalam bab ini adalah hasil adaptasi novel, bukan frasa sumber.`

---

## 5. Format file

```text
# Bab N — Judul

> *Epigraf satu kalimat dari sumber ringkas, tanpa sitasi.*

[Adegan 1]

* * *

[Adegan 2]

... 7–9 adegan ...

---

### Lembar Arsip — Bab N: Judul

**Yang terjadi di bab ini:** ...
**Dari naskah:**
- [Jxx:nn] — ...
**Catatan versi:** ... + kalimat wajib tentang dialog adaptasi
**Hukum yang bekerja:** ...
**Istilah novel:** ...
**Untuk pembaca:** ...
```

- Epigraf **salin persis** dari file `versi-ringkas/bab-XX.md`.
- Lembar Arsip **salin persis** dari file `versi-ringkas/bab-XX.md`, lalu tambahkan kalimat wajib di `Catatan versi`. Jangan mengubah sitasi.
- Badan bab **bebas sitasi** `Jxx:nn`, `TP:nn`, `IND:`, `DJ:`.

---

## 6. Cara mengembangkan satu bab

1. Baca file `versi-ringkas/bab-XX.md` sampai selesai, termasuk tiga geraknya.
2. Baca `01-peta-kisah-tambahan.md` bagian bab yang bersangkutan. **Wajib memakai minimal 2 kisah/detail bertanda `(BARU)`** dari peta itu, kecuali bab itu memang tidak punya entri `(BARU)`.
3. Baca `../00-bible-dunia.md` §1.1 dan §5, `../04-epigraf-dan-glosarium.md` §1–3.
4. Petakan tiga gerak itu menjadi 7–9 adegan causal. Jangan mengubah urutan peristiwa pokok; kisah tambahan disisipkan **di antara** peristiwa pokok, bukan menggantikannya.
5. Untuk setiap adegan, tanya: *Siapa yang melakukan apa, dengan tangan apa, dan apa yang berubah setelahnya?*
6. Ubah kalimat-kalimat penjelas menjadi tindakan. Contoh:
   - Ringkas: "Ia menyesal sebelum tanda hitam hilang."
   - Novel: Adam berdiri, melihat bayangnya di genangan, menggosok wajah berulang sampai kulitnya perih, lalu berhenti karena air matanya jatuh lebih dulu daripada air yang ia cari.
7. Ulangi sampai target kata tercapai. Jangan menambah peristiwa baru yang bertentangan dengan sumber; boleh menambah **detail indrawi, dialog, dan monolog interior**.

---

## 7. Coba sebelum selesai

- [ ] Badan 7.200–7.800 kata.
- [ ] 7–9 pemisah `* * *` (artinya 8–10 adegan).
- [ ] Tidak ada sitasi di badan.
- [ ] Tidak ada sapaan pembaca di narasi (dialog dikecualikan).
- [ ] Lembar Arsip enam field lengkap + kalimat wajib di Catatan versi.
- [ ] Tuhan tidak berdialog; Iblis tidak bertobat; tidak ada adegan pasca-kiamat.
- [ ] Tiap adegan punya tindakan, konflik, dan detail indrawi.
