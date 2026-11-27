#!/usr/bin/env python3
"""Bangun content/curriculum.json dari peta kurikulum kanonik v1.0.0.

Skrip ini berdiri sendiri (stdlib saja) dan dipakai sekali saat authoring.
Angka capstone 17-20 ditulis eksplisit di bawah dan tidak boleh diganti oleh
angka ilustratif dari latihan lain.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

TEMPLATE_VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "content" / "curriculum.json"

# Otoritas durasi: Docs/akademi/KURIKULUM-MULTI-COURSE.md (total 560 menit).
# Agregat 455 menit dari dokumen detail dipakai untuk kode/tipe/urutan saja.
DURATION_TARGETS = {
    "SCI-00": 70,
    "MTH-01": 150,
    "PHY-01": 80,
    "PHY-02": 120,
    "PHY-03": 140,
}

LESSON_TYPES = {
    "concept": ["stimulus", "idea", "contrast", "cfu"],
    "simulation": ["stimulus", "simulation", "guided_question", "cfu"],
    "worked_example": ["stimulus", "worked_step", "unit_check", "guided_question", "cfu"],
    "prediction": ["stimulus", "prediction", "answer_reveal", "cfu"],
    "challenge": ["stimulus", "question", "feedback", "explanation", "cfu"],
    "review": ["summary", "mixed_review", "cfu"],
}

BLOCK_UI = {
    "stimulus": ["MathRenderer", "Chip"],
    "idea": ["MathRenderer", "FeedbackBanner"],
    "contrast": ["TwoColumnCard", "ConfidenceSlider"],
    "simulation": ["SliderPanel", "ResetButton"],
    "guided_question": ["NumericInput", "ConfidenceSlider"],
    "worked_step": ["ExplanationStepper", "MathRenderer"],
    "unit_check": ["UnitChip"],
    "prediction": ["DirectionPicker", "ConfidenceSlider"],
    "answer_reveal": ["FeedbackBanner", "ExplanationStepper"],
    "question": ["OptionList", "ConfidenceSlider"],
    "feedback": ["FeedbackBanner"],
    "explanation": ["ExplanationStepper"],
    "summary": ["SummaryCard", "MasteryBar"],
    "mixed_review": ["OptionList", "MasteryBar"],
    "cfu": ["OptionList", "FeedbackBanner"],
}

BLOCK_BODY = {
    "stimulus": "Bacalah satu situasi di bawah. Satu layar hanya memuat satu ide dan satu keputusan.",
    "idea": "Satu ide utama lesson ini dinyatakan dalam satu kalimat sebelum angka apa pun dihitung.",
    "contrast": "Bandingkan dua keadaan: kiri menunjukkan besaran, kanan menunjukkan perubahannya.",
    "simulation": "Geser kontrol yang tersedia, lalu catat satu hal yang berubah dan satu hal yang tetap.",
    "guided_question": "Sekarang giliranmu. Jelaskan langkah terakhir dengan satuan yang menyertainya.",
    "worked_step": "Ikuti langkah bernomor. Satuan dicek sebelum hasil akhir ditulis.",
    "unit_check": "Cek satuan dengan membatalkan faktor yang sama pada pembilang dan penyebut.",
    "prediction": "Tebak dulu arah atau orde jawaban. Tidak apa-apa salah; hitungan belum ditampilkan.",
    "answer_reveal": "Arah mengikuti kaidah perubahan. Sekarang kita lihat angkanya.",
    "question": "Pilih satu jawaban atau masukkan satu nilai beserta satuannya.",
    "feedback": "Alasan konseptual dahulu, bukti kedua, koreksi arah ketiga, angka terakhir.",
    "explanation": "Penjelasan dibuka bertahap, satu ide per langkah, diakhiri cek cepat.",
    "summary": "Tiga poin utama dirangkum sebelum latihan campuran dibuka.",
    "mixed_review": "Item lama, transfer dekat, dan konteks baru diacak dengan perbandingan 50/30/20.",
    "cfu": "Jawab satu pertanyaan pemahaman untuk membuka lesson berikutnya.",
}


def L(code, title, ltype, minutes, concepts, prereqs, difficulty, unit,
      qtype, stem, answer, *, options=None, tags=(), weight=1.0,
      on_fail="ulang_blok", rationale="", hints=None, tolerance=0.01,
      answer_unit=None, param_bounds=None, canonical=None):
    return {
        "code": code, "title": title, "ltype": ltype, "minutes": minutes,
        "concepts": list(concepts), "prereqs": list(prereqs),
        "difficulty": difficulty, "unit": unit, "qtype": qtype,
        "stem": stem, "answer": answer, "options": options,
        "tags": list(tags), "weight": weight, "on_fail": on_fail,
        "rationale": rationale, "hints": hints, "tolerance": tolerance,
        "answer_unit": answer_unit, "param_bounds": param_bounds,
        "canonical": canonical,
    }


def C(code, title, lessons):
    return {"code": code, "title": title, "lessons": lessons}


SCI = [
    C("SCI-00-C1", "1. Kaidah Ukuran", [
        L("SCI-00-C1-L01", "Satuan ikut dihitung, atau hanya angkanya?", "simulation", 6,
          ["C"], [], "easy", "m", "numeric_unit",
          "Nyatakan 25 cm dalam meter sebelum masuk ke persamaan fisika.",
          {"value": 0.25, "unit": "m"},
          tags=["dimensi", "konversi-satuan", "si", "awal"], rationale="1 m = 100 cm, sehingga 25 cm = 0,25 m."),
        L("SCI-00-C1-L02", "Bolehkah mulai hitung sebelum satuan diperiksa?", "challenge", 8,
          ["C"], ["SCI-00-C1-L01"], "medium", "V", "mcq",
          "Sebelum menghitung ggl dengan Blv, satuan apa yang harus muncul lebih dulu?",
          "C", options=[("A", "T"), ("B", "Ω"), ("C", "V"), ("D", "N")],
          tags=["audit-satuan", "pra-hitung"], rationale="T·m·(m/s) berpokok menjadi V."),
        L("SCI-00-C1-L03", "Berapa besar jawaban sebelum kalkulator menyala?", "prediction", 6,
          ["C"], ["SCI-00-C1-L01"], "easy", "V", "mcq",
          "Orde besaran ggl untuk data latihan ℓ = 0,50 m, v = 10 m/s, B = 0,4 T?",
          "B", options=[("A", "0,02 V"), ("B", "2 V"), ("C", "200 V"), ("D", "2000 V")],
          tags=["orde-besaran", "estimasi"], rationale="Pembulatan 0,4 × 0,5 × 10 mendekati 2, sehingga ordinya 10 pangkat nol."),
    ]),
    C("SCI-00-C2", "2. Kaidah Arah", [
        L("SCI-00-C2-L04", "Ke mana arah jari telunjuk, ibu jari, dan telapak tangan?", "simulation", 8,
          ["C"], ["SCI-00-C1-L01"], "medium", None, "direction",
          "Ke mana arah v × B bila v ke kanan dan B masuk bidang?",
          "atas", options=[("A", "atas"), ("B", "bawah"), ("C", "masuk bidang"), ("D", "keluar bidang")],
          tags=["tangan-kanan", "perkalian-silang"], rationale="Kanan dikali masuk memberi arah atas menurut tangan kanan."),
        L("SCI-00-C2-L05", "Medan yang mana: yang datang atau yang dibuat?", "concept", 6,
          ["C"], ["SCI-00-C2-L04"], "medium", "T", "direction",
          "Fluks masuk bidang bertambah. Ke mana arah medan induksi?",
          "keluar bidang", options=[("A", "keluar bidang"), ("B", "masuk bidang"), ("C", "ke atas"), ("D", "ke bawah")],
          tags=["medan-asal", "medan-induksi", "lenz"], rationale="Medan induksi menentang pertambahan fluks masuk."),
        L("SCI-00-C2-L06", "Lenz melawan arus, atau melawan perubahan?", "prediction", 8,
          ["C"], ["SCI-00-C2-L05"], "medium", "V", "direction",
          "Arus pada kumparan dinaikkan dari 0 ke 4 A. Apa arah ggl induksinya?",
          "menentang kenaikan arus", options=[("A", "menentang kenaikan arus"), ("B", "searah kenaikan arus"), ("C", "nol"), ("D", "keluar bidang")],
          tags=["lenz", "lawan-perubahan"], rationale="Lenz menentang perubahan arus, bukan arus itu sendiri."),
    ]),
    C("SCI-00-C3", "3. Kaidah Kekekalan", [
        L("SCI-00-C3-L07", "Ke mana energi pergi ketika angka-angka berubah?", "concept", 6,
          ["C"], ["SCI-00-C1-L02"], "medium", "W", "numeric_unit",
          "Daya primer trafo 440 W dan tegangan sekunder 550 V. Berapa arus sekunder?",
          {"value": 0.80, "unit": "A"}, tags=["kekekalan-energi", "daya", "trafo"],
          rationale="Daya kekal, sehingga I_s = 440 W / 550 V = 0,80 A."),
        L("SCI-00-C3-L08", "Bisakah 30 detik membuktikan hitunganmu?", "challenge", 8,
          ["C"], ["SCI-00-C3-L07"], "medium", "W", "find_error",
          "Jalur mekanik memberi 0,08 W sedangkan jalur listrik memberi 0,80 W. Di baris mana kesalahannya?",
          "baris yang menghilangkan faktor panjang 0,50 m",
          options=[("A", "faktor panjang hilang"), ("B", "arus dibagi"), ("C", "tegangan naik"), ("D", "tanda minus hilang")],
          tags=["cek-daya", "cross-check"], rationale="Panjang 0,50 m harus tetap menjadi faktor pada B·I·ℓ·v."),
        L("SCI-00-C3-L09", "Bisakah kawat 50 cm bikin 2,0 volt?", "worked_example", 9,
          ["C"], ["SCI-00-C1-L01", "SCI-00-C1-L02", "SCI-00-C2-L04", "SCI-00-C3-L08"], "hard", "V", "mcq",
          "Kawat 0,50 m digeser 10 m/s dalam medan 0,4 T masuk bidang dengan R = 5 Ω. Tentukan arah arus dan audit dayanya.",
          "A", options=[("A", "Q→P, CCW, 0,40 A, 0,80 W"), ("B", "P→Q, CW, 0,40 A, 0,80 W"), ("C", "Q→P, CCW, 10 A, 0,08 W"), ("D", "tanpa arus")],
          tags=["worked-example", "ggl-gerak", "nomor-18"], rationale="ε = 2,0 V, I = 0,40 A, arah Q→P (CCW), dan kedua jalur daya sama di 0,80 W."),
    ]),
    C("SCI-00-C4", "4. Kaidah Konsistensi & Model", [
        L("SCI-00-C4-L10", "Apakah grafik itu gambar, atau laju?", "simulation", 8,
          ["C"], ["SCI-00-C2-L06"], "medium", "Wb/s", "mcq",
          "Segmen grafik fluks terhadap waktu horizontal. Berapa ggl induksinya?",
          "A", options=[("A", "nol"), ("B", "maksimum"), ("C", "negatif"), ("D", "sama dengan fluks")],
          tags=["grafik", "fluks", "turunan"], rationale="Garis horizontal memiliki turunan nol, sehingga ggl bernilai nol."),
    ]),
]

MTH = [
    C("MTH-01-C1", "1. Bilangan & Estimasi", [
        L("MTH-01-C1-L01", "Berapa angka yang boleh kamu tulis?", "concept", 7,
          ["M1"], [], "easy", "V", "numeric_unit",
          "Tuliskan 50,3 mV dalam volt memakai notasi ilmiah.",
          {"value": 0.0503, "unit": "V"}, tags=["notasi-ilmiah", "angka-signifikan"],
          rationale="50,3 mV = 5,03 × 10 pangkat minus dua V."),
        L("MTH-01-C1-L02", "Seberapa jauh dari puluhan ke ratusan?", "prediction", 6,
          ["M1"], ["MTH-01-C1-L01"], "easy", None, "mcq",
          "Orde hasil 0,4 × 0,50 × 10 tanpa kalkulator?",
          "A", options=[("A", "10⁰"), ("B", "10⁻²"), ("C", "10²"), ("D", "10³")],
          tags=["orde-besaran", "estimasi"], rationale="Hasil kasar sekitar dua, jadi pangkatnya nol."),
        L("MTH-01-C1-L03", "Bolehkah simbol dipindah sebelum nilainya diketahui?", "simulation", 7,
          ["M1", "M4"], ["MTH-01-C1-L01"], "medium", "H", "mcq",
          "Dari k = N_s/N_p, bagaimana V_s dinyatakan?",
          "C", options=[("A", "V_p/k"), ("B", "V_p + k"), ("C", "k·V_p"), ("D", "k/V_p")],
          tags=["aljabar", "substitusi"], rationale="Rasio lilitan mengalikan tegangan primer pada trafo ideal."),
    ]),
    C("MTH-01-C2", "2. Persamaan & Dimensi", [
        L("MTH-01-C2-L04", "Mengapa satuan boleh dibatalkan, tapi angka tidak?", "simulation", 8,
          ["M1", "M4"], ["MTH-01-C1-L03"], "medium", "A", "numeric_unit",
          "Sederhanakan satuan V/Ω.",
          {"value": 1.0, "unit": "A"}, tags=["persamaan-berantai", "dimensi"],
          rationale="Volt per ohm sama dengan ampere menurut Hukum Ohm."),
        L("MTH-01-C2-L05", "Apa satuan hasil kalau luas ikut mengalikan?", "challenge", 8,
          ["M4"], ["MTH-01-C2-L04"], "medium", "H", "mcq",
          "Besaran yang diberikan pada soal 19 adalah gaya per satuan panjang. Apa satuannya?",
          "A", options=[("A", "N/m"), ("B", "N"), ("C", "m/N"), ("D", "tanpa satuan")],
          tags=["analisis-dimensi", "newton-per-meter"], rationale="F dibagi ℓ bersatuan N/m."),
        L("MTH-01-C2-L06", "Mengapa 20 cm² bukan 2 × 10⁻¹ m²?", "worked_example", 9,
          ["M4"], ["MTH-01-C1-L01", "MTH-01-C1-L02", "MTH-01-C2-L05"], "hard", "m²", "numeric_unit",
          "Untuk N = 500, ℓ = 0,25 m, A = 20 cm², dan ΔI/Δt = 20 A/s, berapa ggl induksinya?",
          {"value": 50.3, "unit": "mV"},
          tags=["konversi-luas", "nomor-17"], rationale="20 cm² = 2 × 10⁻³ m², L = 2,513 × 10⁻³ H, ε = 50,3 mV."),
    ]),
    C("MTH-01-C3", "3. Geometri & Proyeksi", [
        L("MTH-01-C3-L07", "Berapa luas bidang yang sebenarnya dipakai fluks?", "simulation", 7,
          ["M4"], ["MTH-01-C2-L06"], "easy", "m²", "numeric_unit",
          "Nyatakan 20 cm² dalam meter persegi.",
          {"value": 0.002, "unit": "m²"}, tags=["geometri", "luas"], rationale="Faktor konversi cm ke m dikuadratkan: 20 × 10 pangkat minus empat m²."),
        L("MTH-01-C3-L08", "Mengapa cos θ muncul, bukan sin θ?", "simulation", 8,
          ["M2", "M4"], ["MTH-01-C3-L07"], "medium", "Wb", "numeric_unit",
          "Normal bidang tegak lurus medan. Berapa fluksnya?",
          {"value": 0.0, "unit": "Wb"}, tags=["trigonometri", "cos", "fluks"], rationale="Cos 90 derajat bernilai nol."),
        L("MTH-01-C3-L09", "Di mana kemiringan grafik berubah jadi laju?", "concept", 7,
          ["M3"], ["MTH-01-C1-L02"], "medium", "Wb/s", "mcq",
          "Segmen grafik fluks terhadap waktu horizontal. Berapa ε?",
          "A", options=[("A", "nol"), ("B", "maksimum"), ("C", "negatif"), ("D", "sama dengan fluks")],
          tags=["grafik", "kemiringan", "laju"], rationale="ε mengikuti kemiringan fluks, bukan ketinggian grafik."),
    ]),
    C("MTH-01-C4", "4. Laju & Vektor", [
        L("MTH-01-C4-L10", "Samaakah laju rata-rata dengan laju sesaat?", "concept", 7,
          ["M3"], ["MTH-01-C3-L09"], "medium", "A/s", "numeric_unit",
          "Hitung ΔI/Δt untuk arus yang naik 0 ke 4 A dalam 0,2 s.",
          {"value": 20.0, "unit": "A/s"}, tags=["laju-rata-rata", "delta"], rationale="4 dibagi 0,2 sama dengan 20 A/s."),
        L("MTH-01-C4-L11", "Ke mana panah hasil perkalian silang?", "simulation", 8,
          ["M2"], ["MTH-01-C1-L03"], "medium", None, "direction",
          "Tentukan arah x̂ dikali negatif ẑ.",
          "+ŷ", options=[("A", "+ŷ"), ("B", "−ŷ"), ("C", "+ẑ"), ("D", "−ẑ")],
          tags=["vektor", "perkalian-silang"], rationale="Kanan dikali masuk memberi arah atas."),
        L("MTH-01-C4-L12", "Apa yang berubah pada tiga orientasi silang?", "challenge", 8,
          ["M2"], ["MTH-01-C4-L11"], "medium", None, "direction",
          "Tentukan arah ŷ dikali negatif ẑ.",
          "−x̂", options=[("A", "−x̂"), ("B", "+x̂"), ("C", "+ŷ"), ("D", "−ẑ")],
          tags=["orientasi", "silang-3d"], rationale="Aturan anti-komutatif dan siklus tangan kanan memberi arah kiri."),
    ]),
    C("MTH-01-C5", "5. Transfer & Integrasi", [
        L("MTH-01-C5-L13", "Berapa kali lipat kalau skalanya berubah?", "prediction", 6,
          ["M4"], ["MTH-01-C1-L03", "MTH-01-C2-L04"], "easy", None, "numeric_unit",
          "Tentukan k untuk N_s = 2000 dan N_p = 400.",
          {"value": 5.0, "unit": "1"}, tags=["proporsi", "rasio", "trafo"], rationale="2000 dibagi 400 sama dengan lima."),
        L("MTH-01-C5-L14", "Bisakah satu rantai menyelesaikan seluruh trafo?", "worked_example", 9,
          ["M5", "M4"], ["MTH-01-C5-L13", "MTH-01-C2-L04"], "medium", "V", "numeric_unit",
          "Trafo ideal dengan N_p = 400, N_s = 2000, V_p = 110 V, I_p = 4 A. Berapa V_s dan I_s?",
          {"value": 550.0, "unit": "V"},
          tags=["persamaan-berantai", "trafo", "nomor-20"], rationale="k = 5, V_s = 550 V, I_s = 0,80 A, daya 440 W kekal."),
        L("MTH-01-C5-L15", "Mana kaidah yang dipakai di soal ini?", "review", 8,
          ["M5", "M4"], [], "hard", None, "mcq",
          "Soal kanonik mana yang memakai gaya per satuan panjang bersatuan N/m?",
          "C", options=[("A", "17"), ("B", "18"), ("C", "19"), ("D", "20")],
          tags=["latihan-campuran", "transfer"], rationale="Soal 19 memakai F/L dalam N/m."),
    ]),
]

PHY1 = [
    C("PHY-01-C1", "1. Muatan, Arus, Tegangan", [
        L("PHY-01-C1-L01", "Bagaimana muatan diskrit menjelaskan Q = ne?", "simulation", 6,
          ["E1"], [], "easy", "C", "mcq",
          "Berapa muatan total 3,20 × 10 pangkat sembilan belas elektron bila e = 1,60 × 10 pangkat minus sembilan belas C?",
          "B", options=[("A", "1,60 C"), ("B", "5,12 C"), ("C", "0,512 C"), ("D", "5,12 × 10¹⁹ C")],
          tags=["muatan", "kuantisasi"], rationale="Pangkat saling menutup sehingga hasilnya 5,12 C."),
        L("PHY-01-C1-L02", "Ke mana muatan mengalir saat kita menulis I = Q/Δt?", "simulation", 7,
          ["E1"], ["PHY-01-C1-L01"], "easy", "A", "numeric_unit",
          "Muatan 0,80 C lewat suatu penampang dalam 2,0 s. Berapa arusnya?",
          {"value": 0.40, "unit": "A"}, tags=["arus", "laju-muatan"], rationale="0,80 dibagi 2,0 sama dengan 0,40 A."),
        L("PHY-01-C1-L03", "Mengapa tegangan adalah energi per muatan, bukan energi?", "concept", 7,
          ["E1"], ["PHY-01-C1-L01", "PHY-01-C1-L02"], "medium", "V", "numeric_unit",
          "Sumber ideal 2,0 V memindahkan muatan 0,40 C. Berapa energinya?",
          {"value": 0.80, "unit": "J"}, tags=["tegangan", "energi-per-muatan"], rationale="2,0 J/C dikali 0,40 C sama dengan 0,80 J."),
    ]),
    C("PHY-01-C2", "2. Hukum Ohm & Rangkaian", [
        L("PHY-01-C2-L01", "Apa yang dikatakan kemiringan grafik V–I tentang resistor?", "simulation", 9,
          ["E1"], ["PHY-01-C1-L02", "PHY-01-C1-L03"], "medium", "Ω", "numeric_unit",
          "Dengan R = 5 Ω dan ε = 2,0 V, berapa arusnya?",
          {"value": 0.40, "unit": "A"}, tags=["ohm", "grafik-VI"], rationale="I = ε/R = 2,0/5 = 0,40 A."),
        L("PHY-01-C2-L02", "Mengapa rangkaian seri punya satu arus dan banyak penurunan tegangan?", "simulation", 8,
          ["E1"], ["PHY-01-C2-L01"], "medium", "V", "mcq",
          "Rangkaian diputus. Apa yang terjadi pada arus dan ggl sumber?",
          "A", options=[("A", "arus nol, ggl tetap ada"), ("B", "arus tetap, ggl nol"), ("C", "keduanya nol"), ("D", "keduanya tetap")],
          tags=["rangkaian-seri", "pembagian-tegangan"], rationale="Tanpa lintasan tertutup arus nol, tetapi ggl sumber tetap ada."),
        L("PHY-01-C2-L03", "Bagaimana panjang, luas, dan suhu mengubah hambatan?", "simulation", 8,
          ["E1"], ["PHY-01-C2-L01"], "medium", "Ω", "numeric_unit",
          "Untuk ℓ = 0,50 m, A = 2,0 × 10 pangkat minus enam m², dan ρ = 1,0 × 10 pangkat minus tujuh Ω·m, berapa R?",
          {"value": 0.025, "unit": "Ω"}, tags=["resistivitas", "geometri-kawat"], rationale="R = ρℓ/A = 0,025 Ω."),
    ]),
    C("PHY-01-C3", "3. Daya, Energi, Audit", [
        L("PHY-01-C3-L01", "Mengapa P = VI = I²R = V²/R bukan tiga rumus berbeda?", "worked_example", 9,
          ["E2"], ["PHY-01-C2-L01"], "medium", "W", "numeric_unit",
          "Trafo ideal menyalurkan 550 V dan 0,80 A. Berapa dayanya?",
          {"value": 440.0, "unit": "W"}, tags=["daya", "watt", "audit"], rationale="Daya = 550 V × 0,80 A = 440 W."),
        L("PHY-01-C3-L02", "Berapa energi yang sebenarnya terpakai selama satu jam?", "simulation", 7,
          ["E2"], ["PHY-01-C3-L01"], "medium", "J", "numeric_unit",
          "Daya 0,80 W bekerja selama 10 s. Berapa energinya?",
          {"value": 8.0, "unit": "J"}, tags=["energi", "kWh"], rationale="Energi = daya kali waktu = 0,80 W × 10 s = 8,0 J."),
        L("PHY-01-C3-L03", "Ke mana pergi daya dari sumber setelah melewati beban?", "simulation", 10,
          ["E2"], ["PHY-01-C3-L01", "PHY-01-C3-L02"], "hard", "W", "numeric_unit",
          "Trafo ideal memiliki V_p = 110 V dan I_p = 4 A. Berapa daya sekunder bila V_s = 550 V dan I_s = 0,80 A?",
          {"value": 440.0, "unit": "W"}, tags=["audit-daya", "sankey"], rationale="Kedua sisi memberi 440 W, sehingga rugi nol."),
    ]),
]

PHY2 = [
    C("PHY-02-C1", "1. Sumber Medan", [
        L("PHY-02-C1-L01", "Seberapa kuat medan di sekitar kawat lurus berarus?", "simulation", 8,
          ["B1"], ["PHY-01-C1-L02"], "medium", "T", "numeric_unit",
          "Untuk I = 0,4 A dan d = 10 cm, berapa medan di tempat kawat Q?",
          {"value": 8e-7, "unit": "T"}, tags=["kawat-lurus", "invers-jarak"], rationale="B = 2 × 10 pangkat minus tujuh kali 0,4 dibagi 0,10 sama dengan 8 × 10 pangkat minus tujuh T."),
        L("PHY-02-C1-L02", "Bagaimana tangan kanan memberi arah medan dan gaya?", "concept", 7,
          ["B3"], ["PHY-02-C1-L01"], "easy", "T", "direction",
          "Bila kawat P berarus ke atas dan gaya bersifat tolak, ke mana arus kawat Q?",
          "ke bawah", options=[("A", "ke bawah"), ("B", "ke atas"), ("C", "masuk bidang"), ("D", "keluar bidang")],
          tags=["tangan-kanan", "tarik-tolak"], rationale="Arus berlawanan arah menghasilkan gaya tolak."),
        L("PHY-02-C1-L03", "Apa bedanya n dan N pada solenoida B = μ₀nI?", "simulation", 9,
          ["B1"], ["PHY-02-C1-L01", "PHY-02-C1-L02"], "medium", "T", "numeric_unit",
          "Untuk N = 500 dan ℓ = 0,25 m, berapa kerapatan lilitan n?",
          {"value": 2000.0, "unit": "m⁻¹"}, tags=["solenoida", "n-vs-N"], rationale="n = N/ℓ = 500/0,25 = 2000 per meter."),
        L("PHY-02-C1-L04", "Apa yang diketahui dari kerapatan garis medan?", "concept", 7,
          ["B3"], ["PHY-02-C1-L01", "PHY-02-C1-L02"], "easy", "T", "mcq",
          "Perbandingan kerapatan garis medan 2 : 1 memberi perbandingan B berapa?",
          "A", options=[("A", "2 : 1"), ("B", "1 : 2"), ("C", "1 : 1"), ("D", "4 : 1")],
          tags=["peta-medan", "kerapatan-garis"], rationale="Kerapatan garis sebanding dengan besarnya medan."),
    ]),
    C("PHY-02-C2", "2. Gaya", [
        L("PHY-02-C2-L01", "Berapa gaya pada kawat berarus dalam medan F = BIℓ?", "simulation", 8,
          ["B2"], ["PHY-02-C1-L02"], "medium", "N", "numeric_unit",
          "Untuk B = 0,4 T, I = 0,40 A, ℓ = 0,50 m, dan sudut 90 derajat, berapa gaya magnet?",
          {"value": 0.08, "unit": "N"}, tags=["gaya-magnet", "BIl"], rationale="F = BIℓ = 0,4 × 0,40 × 0,50 = 0,08 N."),
        L("PHY-02-C2-L02", "Mengapa dua kawat sejajar saling tarik atau tolak?", "simulation", 9,
          ["B2"], ["PHY-02-C1-L01", "PHY-02-C1-L02"], "hard", "N/m", "mcq",
          "Dengan I_P = 0,4 A ke atas, d = 10 cm, F/L = 4 × 10 pangkat minus tujuh N/m, dan gaya tolak, berapa I_Q?",
          "A", options=[("A", "0,50 A ke bawah"), ("B", "0,50 A ke atas"), ("C", "0,05 A ke bawah"), ("D", "0,25 A ke bawah")],
          tags=["gaya-antar-kawat", "N-per-m"], rationale="I_Q = 0,50 A ke bawah karena gaya tolak berarti arus berlawanan."),
        L("PHY-02-C2-L03", "Bagaimana gaya seimbang dan audit daya saling menguatkan?", "simulation", 8,
          ["B2", "E2"], ["PHY-02-C2-L01"], "hard", "W", "numeric_unit",
          "Gaya magnet 0,08 N menarik kawat dengan kecepatan 10 m/s. Berapa dayanya?",
          {"value": 0.80, "unit": "W"}, tags=["keseimbangan-gaya", "audit-daya"], rationale="Daya = Fv = 0,08 × 10 = 0,80 W."),
    ]),
    C("PHY-02-C3", "3. Fluks", [
        L("PHY-02-C3-L01", "Apa arti Φ = BA cos θ dan satuan Wb?", "simulation", 8,
          ["B1"], ["PHY-02-C1-L02"], "medium", "Wb", "numeric_unit",
          "Untuk A = 2 × 10 pangkat minus tiga m², B = 0,4 T, dan θ = 0 derajat, berapa fluks per lilitan?",
          {"value": 8e-4, "unit": "Wb"}, tags=["fluks", "weber"], rationale="Fluks = BA cos 0 derajat = 8 × 10 pangkat minus empat Wb."),
        L("PHY-02-C3-L02", "Kajian tuntas: Fluks versus Perubahan Fluks", "worked_example", 12,
          ["I1"], ["PHY-02-C3-L01"], "hard", "V", "numeric_unit",
          "Fluks turun dari 0,050 Wb menjadi 0,020 Wb dalam 0,05 s untuk satu lilitan. Berapa |ε|?",
          {"value": 0.60, "unit": "V"}, tags=["worked_example", "dPhi-dt", "gradien"],
          rationale="Perubahan fluks 0,030 Wb dibagi 0,05 s memberi 0,60 V."),
        L("PHY-02-C3-L03", "Bagaimana rantai konsep B ke Φ ke ε bekerja?", "concept", 7,
          ["I1"], ["PHY-02-C3-L01", "PHY-02-C3-L02"], "medium", "V", "numeric_unit",
          "Medan tetap, luas tetap, sudut tetap. Berapa ggl induksinya?",
          {"value": 0.0, "unit": "V"}, tags=["peta-konsep", "transfer"], rationale="Tanpa perubahan fluks tidak ada ggl."),
    ]),
    C("PHY-02-C4", "4. Aplikasi & Pengukuran", [
        L("PHY-02-C4-L01", "Bagaimana membaca meter medan dan eksperimen virtual?", "simulation", 8,
          ["B1"], ["PHY-02-C1-L01", "PHY-02-C2-L02"], "easy", "T", "numeric_unit",
          "Probe menunjukkan 800 nT. Nyatakan dalam tesla.",
          {"value": 8e-7, "unit": "T"}, tags=["meter-medan", "konversi-satuan"], rationale="800 nanotesla sama dengan 8 × 10 pangkat minus tujuh T."),
        L("PHY-02-C4-L02", "Kapan besaran itu N, dan kapan N/m?", "challenge", 6,
          ["B2"], ["PHY-02-C2-L02"], "medium", "N/m", "mcq",
          "Data soal 19 memberi 4 × 10 pangkat minus tujuh sebagai gaya per satuan panjang. Apa satuannya?",
          "B", options=[("A", "N"), ("B", "N/m"), ("C", "J"), ("D", "W")],
          tags=["diagnostik-satuan", "asumsi"], rationale="Besaran per satuan panjang bersatuan N/m."),
    ]),
]

PHY3 = [
    C("PHY-03-C1", "1. Faraday–Lenz dan ggl gerak", [
        L("PHY-03-C1-L01", "Kapan kawat diam tetap bisa menghasilkan ggl?", "simulation", 8,
          ["I1"], [], "medium", "V", "mcq",
          "Gelung N = 50 mengalami fluks naik linier 0 ke 0,04 Wb dalam 0,2 s, lalu konstan. Kapan voltmeter menyentuh angka bukan nol?",
          "B", options=[("A", "sepanjang waktu"), ("B", "hanya saat fluks naik"), ("C", "hanya saat fluks konstan"), ("D", "tidak pernah")],
          tags=["induksi", "fluks", "faraday"], rationale="Hanya zona miring yang memberi ggl, besarnya 10 V."),
        L("PHY-03-C1-L02", "Lenz melawan apa, sebenarnya?", "concept", 7,
          ["I1"], ["PHY-03-C1-L01"], "medium", "V", "direction",
          "Medan masuk bidang bertambah kuat melalui gelung diam. Ke mana arus induksinya?",
          "CCW", options=[("A", "CCW"), ("B", "CW"), ("C", "tidak ada arus"), ("D", "searah medan luar")],
          tags=["lenz", "arah"], rationale="Medan induksi keluar bidang sehingga arusnya CCW."),
        L("PHY-03-C1-L03", "Dari Lorentz ke ε = Blv", "simulation", 9,
          ["I2"], ["PHY-03-C1-L02"], "medium", "V", "direction",
          "Kawat PQ vertikal digeser ke kanan dalam medan 0,4 T masuk bidang. Ujung mana yang potensial lebih tinggi?",
          "P (atas)", options=[("A", "P (atas)"), ("B", "Q (bawah)"), ("C", "sama potensial"), ("D", "bergantung R")],
          tags=["ggl-gerak", "lorentz", "blv"], rationale="v × B ke atas sehingga muatan positif menumpuk di P."),
    ]),
    C("PHY-03-C2", "2. Induktansi & trafo", [
        L("PHY-03-C2-L04", "Mengapa induktansi memakai N², bukan N?", "simulation", 9,
          ["I3"], ["PHY-03-C1-L01"], "medium", "H", "mcq",
          "Jika A dan ℓ tetap sedangkan N digandakan, bagaimana induktansi L?",
          "B", options=[("A", "naik dua kali"), ("B", "naik empat kali"), ("C", "naik delapan kali"), ("D", "tetap")],
          tags=["induktansi", "solenoida", "N-kuadrat"], rationale="Fluks berbanding N dan ikutan berbanding N, sehingga L berbanding N²."),
        L("PHY-03-C2-L05", "Trafo ideal: tegangan naik, arus turun", "simulation", 8,
          ["I4"], ["PHY-03-C2-L04"], "medium", "W", "numeric_unit",
          "Trafo dengan N_p = 200, N_s = 1000, V_p = 50 V, I_p = 2 A. Berapa V_s dan I_s?",
          {"value": 250.0, "unit": "V"}, tags=["trafo", "rasio", "daya"], rationale="k = 5, V_s = 250 V, I_s = 0,40 A, daya 100 W."),
    ]),
    C("PHY-03-C3", "3. Capstone soal 17 sampai 20", [
        L("PHY-03-C3-L06", "Strategi lima langkah sebagai alur kerja", "challenge", 7,
          ["I3"], ["PHY-03-C1-L01", "PHY-03-C1-L02", "PHY-03-C1-L03", "PHY-03-C2-L04", "PHY-03-C2-L05"], "medium", None, "order",
          "Urutkan alur kerja: ε, arah, Φ, audit, B, dΦ/dt.",
          ["B", "Φ", "dΦ/dt", "ε", "arah", "audit"], tags=["strategi", "audit", "capstone"],
          rationale="Audit menutup alur tanpa menghasilkan besaran baru."),
        L("PHY-03-C3-L07", "Bedah soal 17: ggl self-induksi solenoida", "worked_example", 9,
          ["I3"], ["PHY-03-C3-L06", "PHY-03-C2-L04"], "hard", "mV", "numeric_unit",
          "Solenoida N = 500, A = 2 × 10⁻³ m², ℓ = 25 cm. Arus naik 0 ke 4 A dalam 0,2 s. Berapa ggl dan arahnya?",
          {"value": 50.3, "unit": "mV"},
          tags=["capstone", "nomor-17", "induktansi", "lenz"],
          rationale="L = 2,513 × 10⁻³ H, ΔI/Δt = 20 A/s, ε = 50,3 mV menentang kenaikan arus.",
          hints=[("Apa yang berubah pada kumparan?", "Gunakan L = μ₀N²A/ℓ dan ubah 25 cm menjadi 0,25 m.", "Hitung L lebih dulu, lalu kalikan dengan 20 A/s.")],
          canonical="PHY-03-Q17"),
        L("PHY-03-C3-L08", "Bedah soal 18: ggl gerak, arah, dan audit daya", "worked_example", 9,
          ["I2"], ["PHY-03-C3-L06", "PHY-03-C1-L03"], "hard", "V", "mcq",
          "Kawat ℓ = 50 cm digeser 10 m/s dalam B = 0,4 T masuk bidang dengan R = 5 Ω. Tentukan ε, I, arah, dan audit daya.",
          "B", options=[("A", "0,20 V; 0,040 A"), ("B", "2,0 V; 0,40 A; Q→P; 0,80 W"), ("C", "2,0 V; 0,40 A; P→Q"), ("D", "2,0 V; 10 A")],
          tags=["capstone", "nomor-18", "ggl-gerak", "audit-daya"],
          rationale="ε = 2,0 V, I = 0,40 A, arah Q→P (CCW), audit 0,80 W.",
          hints=[("Apa luas yang disapu kawat?", "Gunakan ε = Blv dan arah v × B.", "Ubah 50 cm menjadi 0,50 m, lalu bagi ε dengan 5 Ω.")],
          canonical="PHY-03-Q18"),
        L("PHY-03-C3-L09", "Bedah soal 19: gaya antar kawat dan keputusan satuan", "worked_example", 9,
          ["B2"], ["PHY-03-C3-L06"], "hard", "A", "mcq",
          "Kawat P berarus 0,4 A ke atas, jarak 10 cm, gaya per satuan panjang 4 × 10⁻⁷ N/m bersifat tolak. Berapa dan ke mana arus Q?",
          "B", options=[("A", "0,05 A ke bawah"), ("B", "0,50 A ke bawah"), ("C", "0,50 A ke atas"), ("D", "0,25 A ke bawah")],
          tags=["capstone", "nomor-19", "gaya-kawat", "N-per-m"],
          rationale="I_Q = 0,50 A ke bawah karena gaya tolak berarti arus berlawanan.",
          hints=[("Apa informasi dari kata tolak?", "Gunakan F/L = 2 × 10⁻⁷ I₁I₂/d dengan satuan N/m.", "Substitusi I_P = 0,4 A dan d = 0,10 m, lalu tentukan arahnya.")],
          canonical="PHY-03-Q19"),
        L("PHY-03-C3-L10", "Bedah soal 20: trafo ideal dan kekekalan daya", "worked_example", 8,
          ["I4"], ["PHY-03-C3-L06", "PHY-03-C2-L05"], "medium", "V", "mcq",
          "Trafo ideal N_p = 400, N_s = 2000, V_p = 110 V, I_p = 4 A. Tentukan k, V_s, I_s, dan daya.",
          "B", options=[("A", "550 V; 20 A"), ("B", "k = 5; 550 V; 0,80 A; 440 W"), ("C", "22 V; 20 A"), ("D", "550 V; 4 A")],
          tags=["capstone", "nomor-20", "trafo", "daya"],
          rationale="k = 5, V_s = 550 V, I_s = 0,80 A, daya 440 W kekal.",
          hints=[("Rasio apa yang menentukan tegangan?", "Gunakan k = N_s/N_p dan I berbanding terbalik dengan k.", "Daya primer 440 W dibagi 550 V memberi 0,80 A.")],
          canonical="PHY-03-Q20"),
    ]),
    C("PHY-03-C4", "4. Penguasaan & transfer", [
        L("PHY-03-C4-L11", "Ulasan campuran dan tantangan forum soal 19", "review", 8,
          ["I1", "I2", "I3", "I4"], ["PHY-03-C3-L07", "PHY-03-C3-L08", "PHY-03-C3-L09", "PHY-03-C3-L10"], "medium", None, "mcq",
          "Skenario mana yang paling tepat memakai ε = −L dI/dt?",
          "B", options=[("A", "kawat geser pada rel"), ("B", "arus kumparan naik 0 ke 4 A"), ("C", "trafo dengan beban tetap"), ("D", "kawat lurus berarus tetap")],
          tags=["mixed-review", "forum", "asumsi"], rationale="Induksi diri dipakai bila arus pada kumparan berubah.", on_fail="review_lesson"),
        L("PHY-03-C4-L12", "Tantangan mata kuliah: 12 konteks induksi", "challenge", 10,
          ["I4"], ["PHY-03-C4-L11"], "hard", "W", "numeric_unit",
          "Course Challenge memakai 12 konteks induksi. Data kanonik soal 20 memberi 550 V dan 0,80 A. Berapa daya sekunder?",
          {"value": 440.0, "unit": "W"}, tags=["course-challenge", "simulasi", "transfer"],
          rationale="Daya sekunder 550 V × 0,80 A = 440 W, sama dengan daya primer."),
    ]),
]

COURSES = [
    ("SCI-00", "Kaidah Berpikir Sains", SCI, ["K", "C"], [], "Kaidah observasi, model, prediksi, uji, serta audit asumsi dan satuan."),
    ("MTH-01", "Matematika untuk Sains", MTH, ["M1", "M2", "M3", "M4", "M5"], ["K"], "Aljabar, vektor, laju, proporsi, dan sistem konservasi untuk sains."),
    ("PHY-01", "Listrik & Rangkaian DC", PHY1, ["E1", "E2"], ["M1", "M2"], "Arus, tegangan, Hukum Ohm, rangkaian DC, daya, dan audit energi."),
    ("PHY-02", "Medan Magnet & Gaya", PHY2, ["B1", "B2", "B3"], ["M2", "M4", "E1"], "Sumber medan, arah, superposisi, gaya kawat, dan gaya antar kawat."),
    ("PHY-03", "Induksi Elektromagnetik", PHY3, ["I1", "I2", "I3", "I4"], ["B1", "B2", "B3", "E1", "E2", "M2", "M3", "M4"], "Fluks, ggl gerak, induktansi, trafo ideal, dan audit daya."),
]

CANONICAL = [
    {
        "code": "PHY-03-Q17", "lesson_code": "PHY-03-C3-L07",
        "given": {"N": 500, "A_m2": 0.002, "length_cm": 25, "dI_dt_A_s": 20,
                  "display": {"A": "2 × 10⁻³ m²", "length": "25 cm"}},
        "results": {"L_H": 0.002513, "emf_mV": 50.3, "direction": "menentang kenaikan arus"},
        "explanation": ["ℓ = 0,25 m", "L = μ₀N²A/ℓ = 2,513 × 10⁻³ H", "ε = L·ΔI/Δt = 50,3 mV"],
    },
    {
        "code": "PHY-03-Q18", "lesson_code": "PHY-03-C3-L08",
        "given": {"length_cm": 50, "v_m_s": 10, "B_T": 0.4, "R_ohm": 5,
                  "display": {"length": "50 cm"}},
        "results": {"emf_V": 2.0, "I_A": 0.40, "direction": "Q→P", "rotation": "CCW", "power_W": 0.80,
                    "power_unit": "W"},
        "explanation": ["ℓ = 0,50 m", "ε = Blv = 2,0 V", "I = ε/R = 0,40 A", "audit B·I·ℓ·v = I²R = 0,80 W"],
    },
    {
        "code": "PHY-03-Q19", "lesson_code": "PHY-03-C3-L09",
        "given": {"I_P_A": 0.4, "d_cm": 10, "F_per_length": 4e-7, "F_per_length_unit": "N/m",
                  "relation": "tolak", "display": {"d": "10 cm", "force": "4 × 10⁻⁷ N/m"}},
        "results": {"I_Q_A": 0.50, "direction": "ke bawah"},
        "explanation": ["d = 0,10 m", "F/L = μ₀I_P I_Q/(2πd)", "tolak berarti arus berlawanan", "I_Q = 0,50 A ke bawah"],
    },
    {
        "code": "PHY-03-Q20", "lesson_code": "PHY-03-C3-L10",
        "given": {"N_p": 400, "N_s": 2000, "V_p_V": 110, "I_p_A": 4},
        "results": {"k": 5, "V_s_V": 550, "I_s_A": 0.80, "power_W": 440, "power_unit": "W"},
        "explanation": ["k = 2000/400 = 5", "V_s = 5 × 110 = 550 V", "P = 110 × 4 = 440 W", "I_s = 440/550 = 0,80 A"],
    },
]

BANNED = ("xp", "x_local", "local_xp", "score_local")


def rescale_minutes(specs, target):
    """Skalakan durasi secara proporsional, bulatkan, lalu pas di lesson terakhir.

    Setiap lesson tetap berada pada rentang 1..15 menit yang diizinkan
    SCHEMA-LESSON.json. Bila lesson terakhir tidak dapat menyerap sisa,
    sisa dialihkan ke lesson dengan pecahan terbesar/kecil secara deterministik.
    """
    total = sum(spec["minutes"] for spec in specs)
    if total <= 0:
        raise ValueError("Total durasi awal tidak valid")
    raw = [spec["minutes"] * target / total for spec in specs]
    minutes = [min(15, max(1, round(value))) for value in raw]
    delta = target - sum(minutes)

    order = sorted(
        range(len(specs)),
        key=lambda index: (-(raw[index] - int(raw[index])), index),
    )
    last = len(specs) - 1
    if delta > 0:
        for index in [last] + [item for item in order if item != last]:
            while delta > 0 and minutes[index] < 15:
                minutes[index] += 1
                delta -= 1
            if delta == 0:
                break
    elif delta < 0:
        reverse = sorted(
            range(len(specs)),
            key=lambda index: (raw[index] - int(raw[index]), index),
        )
        for index in [last] + [item for item in reverse if item != last]:
            while delta < 0 and minutes[index] > 1:
                minutes[index] -= 1
                delta += 1
            if delta == 0:
                break
    if delta:
        raise ValueError(f"Sisa durasi tidak terserap untuk target {target}")

    for spec, value in zip(specs, minutes):
        spec["minutes"] = value
    return minutes


def slug(code):
    return code.lower().replace(" ", "-")


def xml_name(code):
    return "problem_" + code.lower().replace(" ", "_").replace("-", "_")


def make_blocks(ltype, stem):
    blocks = []
    for index, kind in enumerate(LESSON_TYPES[ltype], start=1):
        block = {
            "id": f"b{index}-{kind}",
            "type": kind,
            "title": f"Langkah {index}: {kind.replace('_', ' ')}",
            "body": BLOCK_BODY[kind] + " " + stem,
            "ui_components": BLOCK_UI[kind],
            "microcopy": "Satuan dulu, baru hitung." if kind == "unit_check" else "Satu ide dulu. Kita lihat apa yang berubah.",
            "duration_seconds": 40,
        }
        if kind == "simulation":
            block["params"] = {"min": 0, "max": 20, "step": 1}
        blocks.append(block)
    return blocks


def make_hints(spec):
    if spec["hints"]:
        custom = spec["hints"][0]
        texts = list(custom)
    else:
        texts = [
            "Apa yang berubah pada situasi ini?",
            f"Gunakan kaidah yang sesuai dengan {', '.join(spec['concepts']) or 'materi lesson ini'}.",
            "Substitusikan data yang diberikan, lalu sertakan satuan pada hasil akhir.",
        ]
    return [[{"level": level, "text": texts[level - 1], "karma_cost": -5,
              "reveal_after_attempt": level} for level in (1, 2, 3)]]


def make_question(spec):
    qid = "q1"
    question = {
        "id": qid,
        "type": spec["qtype"],
        "stem": spec["stem"],
        "answer": spec["answer"],
        "feedback_key": "correct",
        "mastery_weight": 1.0,
        "diagram_alt": "Tanpa diagram. Seluruh data ada pada teks soal.",
    }
    if spec["qtype"] in ("mcq", "direction"):
        question["options"] = [{"key": key, "text": text} for key, text in (spec["options"] or [])]
        if not question["options"]:
            raise ValueError(f"Opsi wajib untuk {spec['code']}")
    if spec["qtype"] in ("numeric_unit", "sim_param"):
        question["unit"] = (spec["answer"].get("unit") if isinstance(spec["answer"], dict) else None) or spec["unit"] or "1"
        question["tolerance"] = spec["tolerance"]
    if spec["qtype"] == "sim_param":
        question["param_bounds"] = spec["param_bounds"] or {"min": 0, "max": 20, "step": 1}
    if spec["qtype"] == "select_two":
        question["options"] = [{"key": key, "text": text} for key, text in (spec["options"] or [])]
    if spec["qtype"] == "order":
        question["items"] = [{"key": str(i), "text": text} for i, text in enumerate(spec["answer"], start=1)]
    if spec["qtype"] == "find_error":
        question["source_lines"] = [
            "Baris 1: tuliskan besaran yang diketahui beserta satuannya.",
            "Baris 2: ubah semua panjang ke meter.",
            "Baris 3: substitusikan nilai ke rumus.",
            "Baris 4: nyatakan hasil akhir beserta satuan SI.",
        ]
    if spec["qtype"] == "short_reasoning":
        question["rubric_keywords"] = ["perubahan", "satuan", "kekekalan"]
    return question


def make_feedback(spec):
    rule = spec["rationale"] or "Kaidah diterapkan dengan benar."
    return {
        "correct": {
            "headline": "Benar!",
            "reason": "Kamu memilih kaidah yang sesuai dengan besaran yang berubah.",
            "evidence": rule,
            "next_step": "Lanjut ke blok berikutnya.",
            "karma_delta": 20,
        },
        "unit_error": {
            "headline": "Belum tepat — hampir!",
            "reason": "Angkanya mendekat, tetapi satuan belum dikonversi ke bentuk yang diminta.",
            "evidence": "Periksa faktor konversi sebelum angka masuk ke persamaan.",
            "next_step": "Buka lagi langkah pengecekan satuan.",
            "karma_delta": 5,
        },
        "concept_confusion": {
            "headline": "Menarik, kita telusuri pelan-pelan.",
            "reason": "Besaran yang besar belum tentu menjadi besaran yang berubah.",
            "evidence": rule,
            "next_step": "Ulang blok perbandingan sebelum menjawab lagi.",
            "karma_delta": 5,
        },
    }


def make_explanation(spec):
    unit = spec["answer"].get("unit", "") if isinstance(spec["answer"], dict) else (spec["unit"] or "")
    return [
        {"step": 1, "title": "Baca data", "body": spec["stem"]},
        {"step": 2, "title": "Terapkan kaidah", "body": spec["rationale"] or "Gunakan kaidah yang sesuai dengan perubahan pada data."},
        {"step": 3, "title": "Cek cepat", "body": "Bandingkan hasil dengan satuan dan batas logika sebelum mengirim jawaban.",
         "unit_check": unit or "sesuai", "equation": "hasil = kaidah(data)"},
    ]


def make_lesson(course_code, chapter, spec, index):
    code = spec["code"]
    question = make_question(spec)
    answer_key = {
        "q1": {
            "value": spec["answer"],
            "rationale": spec["rationale"] or "Jawaban mengikuti kaidah lesson ini.",
            "x-access": "server_only",
        }
    }
    if question.get("unit"):
        answer_key["q1"]["unit"] = question["unit"]
    if "tolerance" in question:
        answer_key["q1"]["tolerance"] = question["tolerance"]
    lesson = {
        "id": slug(code),
        "course_id": slug(course_code),
        "chapter": chapter["title"],
        "lesson_type": spec["ltype"],
        "objectives": [f"LO1: {spec['title']}"],
        "prerequisites": [slug(p) for p in spec["prereqs"]],
        "blocks": make_blocks(spec["ltype"], spec["stem"]),
        "questions": [question],
        "hints": make_hints(spec),
        "feedback_map": make_feedback(spec),
        "explanation_steps": make_explanation(spec),
        "cfu": {
            "question_id": "q1",
            "prompt": spec["stem"],
            "expected_answer": spec["answer"],
            "passing_score": 0.55,
            "max_attempts": 3,
            "on_fail": spec["on_fail"],
        },
        "tags": spec["tags"] or ["akademi", slug(course_code)],
        "estimated_seconds": spec["minutes"] * 60,
        "difficulty": spec["difficulty"],
        "unit": spec["unit"],
        "answer_key": answer_key,
        "image": {
            "src": None,
            "alt_text": f"Tanpa diagram. {spec['title']}. Seluruh data tersedia pada teks soal.",
        },
        "mastery_weight": spec["weight"],
        "template_version": TEMPLATE_VERSION,
        "x-code": code,
        "x-title": spec["title"],
        "x-concepts": spec["concepts"],
        "x-external-id": "lesson_" + slug(code).replace("-", "_"),
        "x-chapter-code": chapter["code"],
        "x-sequence": index,
        "x-maps_to": [int(item) for item in CANONICAL_BY_LESSON.get(code, [])],
    }
    return lesson


CANONICAL_BY_LESSON = {item["lesson_code"]: [item["code"][-2:]] for item in CANONICAL}


def make_problem(course_code, spec):
    question = make_question(spec)
    code = spec["canonical"] or f"{spec['code']}-Q1"
    answer_key = {
        "value": spec["answer"],
        "rationale": spec["rationale"] or "Jawaban mengikuti kaidah lesson ini.",
        "x-access": "server_only",
    }
    if question.get("unit"):
        answer_key["unit"] = question["unit"]
    if "tolerance" in question:
        answer_key["tolerance"] = question["tolerance"]
    stem_answer = json.dumps({"answer": spec["answer"], "rationale": spec["rationale"]}, sort_keys=True)
    problem = {
        "code": code,
        "xml_id": xml_name(code),
        "lesson_code": spec["code"],
        "course_code": course_code,
        "concept": spec["concepts"][0] if spec["concepts"] else "C",
        "type": spec["qtype"],
        "stem": spec["stem"],
        "answer": spec["answer"],
        "answer_key": answer_key,
        "options": question.get("options", []),
        "hints": make_hints(spec),
        "feedback_map": make_feedback(spec),
        "explanation": [step["body"] for step in make_explanation(spec)],
        "variant_seed": hashlib.sha256((spec["stem"] + stem_answer).encode("utf-8")).hexdigest()[:16],
        "mastery_weight": min(max(round(1.0 / max(len(spec["concepts"]), 1), 2), 0.5), 2.0),
        "template_version": TEMPLATE_VERSION,
    }
    if spec["canonical"]:
        problem["canonical"] = True
        problem["canonical_data"] = next(item for item in CANONICAL if item["code"] == spec["canonical"])
    return problem


def build():
    courses = []
    problems = []
    lesson_codes = set()
    problem_codes = set()
    for course_code, name, chapters, concepts, extra_prereqs, description in COURSES:
        specs = [spec for chapter in chapters for spec in chapter["lessons"]]
        rescale_minutes(specs, DURATION_TARGETS[course_code])
        out_chapters = []
        for chapter_index, chapter in enumerate(chapters, start=1):
            lessons = []
            for lesson_index, spec in enumerate(chapter["lessons"], start=1):
                if spec["code"] in lesson_codes:
                    raise ValueError(f"Kode lesson duplikat: {spec['code']}")
                lesson_codes.add(spec["code"])
                lessons.append(make_lesson(course_code, chapter, spec, lesson_index))
                problem = make_problem(course_code, spec)
                if problem["code"] in problem_codes:
                    raise ValueError(f"Kode problem duplikat: {problem['code']}")
                problem_codes.add(problem["code"])
                problems.append(problem)
            out_chapters.append({
                "code": chapter["code"],
                "title": chapter["title"],
                "sequence": chapter_index,
                "external_id": "chapter_" + slug(chapter["code"]).replace("-", "_"),
                "lessons": lessons,
            })
        courses.append({
            "code": course_code,
            "name": name,
            "external_id": "course_" + slug(course_code).replace("-", "_"),
            "tag": {"name": course_code, "external_id": "tag_" + slug(course_code).replace("-", "_")},
            "description": description,
            "enrollment": {"enroll": "invite", "visibility": "connected"},
            "duration_minutes": DURATION_TARGETS[course_code],
            "concepts": concepts,
            "prerequisites": list(extra_prereqs),
            "chapters": out_chapters,
        })
    return {
        "schema": "SCHEMA-LESSON.json",
        "template_version": TEMPLATE_VERSION,
        "language": "id",
        "tag_group": "Akademi",
        "total_minutes": sum(DURATION_TARGETS.values()),
        "answer_key_policy": {
            "access": "server_only",
            "allowed_groups": ["akademi.group_teacher", "base.group_system"],
            "note": "Kunci jawaban tidak dikirim ke browser.",
        },
        "units": {"power": "W", "energy": "J", "notes_only": ["V·A", "V·A·s"]},
        "canonical_problems": CANONICAL,
        "courses": courses,
        "problems": problems,
    }


def main():
    data = build()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lessons = sum(len(ch["lessons"]) for course in data["courses"] for ch in course["chapters"])
    print(
        f"Ditulis {OUTPUT}: {len(data['courses'])} course, {lessons} lesson, "
        f"{len(data['problems'])} problem, {data['total_minutes']} menit"
    )


if __name__ == "__main__":
    main()
