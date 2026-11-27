#!/usr/bin/env python3
"""Cek cepat 10 bab hasil rewrite novel Buku I.

Laporan: kata badan, jumlah adegan, sitasi di badan, sapaan pembaca di narasi,
kelengkapan Lembar Arsip, kalimat wajib adaptasi dialog, dan total kata.

Jalankan: python3 verifikasi-novel.py
"""

import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
WAJIB = "Dialog dan monolog interior dalam bab ini adalah hasil adaptasi novel, bukan frasa sumber."
FIELD = [
    "**Yang terjadi di bab ini:**",
    "**Dari naskah:**",
    "**Catatan versi:**",
    "**Hukum yang bekerja:**",
    "**Istilah novel:**",
    "**Untuk pembaca:**",
]
SAPAAN = re.compile(r"\b(kau|engkau|kamu|Bayangkan|Jangan|Pikirkan|perhatikan)\b", re.I)
SITASI = re.compile(r"\b(?:J\d+[A-Z]?(?::\d+)?|TP|IND|DJ)(?::\d+|\[)")


def pecah(path: Path) -> tuple[str, str]:
    raw = path.read_text(encoding="utf-8")
    # Badan mulai setelah epigraf (baris > *...*) dan berakhir sebelum --- arsip.
    lines = raw.splitlines()
    start = 0
    for i, line in enumerate(lines):
        if line.startswith("> "):
            start = i + 1
            break
    end = len(lines)
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].strip() == "---":
            end = i
            break
    body = "\n".join(lines[start:end])
    arsip = "\n".join(lines[end + 1:]) if end < len(lines) else ""
    return body, arsip


def tanpa_dialog(teks: str) -> str:
    teks = re.sub(r'"[^"]*"', "", teks)
    teks = re.sub(r"\u201c[^\u201d]*\u201d", "", teks)
    return teks


def cek(path: Path) -> dict:
    body, arsip = pecah(path)
    narasi = tanpa_dialog(body)
    kata = len(body.split())
    adegan = len(re.findall(r"(?m)^\* \* \*\s*$", body))
    sitasi = SITASI.findall(body)
    sapa = SAPAAN.findall(narasi)
    field = [f for f in FIELD if f in arsip]
    return {
        "file": path.name,
        "kata": kata,
        "adegan": adegan + 1,
        "pemisah": adegan,
        "sitasi": len(sitasi),
        "sapa": sorted(set(x.lower() for x in sapa)),
        "field": len(field),
        "wajib": WAJIB in arsip,
    }


def main() -> None:
    hasil = [cek(BASE / f"bab-{n:02d}.md") for n in range(1, 11)]
    lebar = max(len(h["file"]) for h in hasil)
    print(f"{'Bab':<{lebar}} {'Kata':>6} {'Adegan':>7} {'Pemisah':>8} {'Sitasi':>7} {'Field':>6} {'Wajib':>6}  Sapaan")
    print("-" * 92)
    for h in hasil:
        print(
            f"{h['file']:<{lebar}} {h['kata']:>6} {h['adegan']:>7} {h['pemisah']:>8} "
            f"{h['sitasi']:>7} {h['field']:>6} {'ya' if h['wajib'] else 'TIDAK':>6}  "
            f"{','.join(h['sapa']) or '-'}"
        )
    total = sum(h["kata"] for h in hasil)
    print("-" * 92)
    print(f"TOTAL kata badan: {total:,}")
    print(f"Perkiraan halaman A5 (≈170 kata/halaman): {total / 170:.0f} + 6 awal/akhir")
    buruk = [
        h["file"]
        for h in hasil
        if not (7200 <= h["kata"] <= 7800)
        or not (7 <= h["pemisah"] <= 9)
        or h["sitasi"]
        or h["sapa"]
        or h["field"] != 6
        or not h["wajib"]
    ]
    print("Perlu diperbaiki:", ", ".join(buruk) if buruk else "tidak ada")


if __name__ == "__main__":
    main()
