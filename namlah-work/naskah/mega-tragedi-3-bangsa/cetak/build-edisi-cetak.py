#!/usr/bin/env python3
"""Susun edisi cetak Buku II dan Buku III dari prosa markdown.

Pakai CSS yang sama dengan Buku I agar ketiga jilid serasi.
Jalankan:
  python3 build-edisi-cetak.py --book 2 3
"""

import argparse
import html
import importlib.util
import re
import shutil
import subprocess
from pathlib import Path

import markdown

BASE = Path(__file__).resolve().parent

# Pakai style sheet Buku I supaya ketiga buku benar-benar serasi.
_spec = importlib.util.spec_from_file_location("build_buku_1", BASE / "build-buku-1.py")
_b1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_b1)
CSS = _b1.CSS

BOOKS = {
    2: {
        "dir": "buku-2-api",
        "chapters": 9,
        "cover": "cover-buku-2.svg",
        "title": "API",
        "subtitle": "Anak-Anak Adam: Api yang Menyamar",
        "number": "BUKU II",
        "meta": "9 bab dan satu surat untuk pembaca",
        "cover_meta": "9 BAB + SURAT UNTUK PEMBACA",
        "epigraph": "Hasad memakan iman seperti api memakan kayu.",
        "pdf": "buku-2-api.pdf",
        "html": "buku-2-api.html",
    },
    3: {
        "dir": "buku-3-tanah",
        "chapters": 9,
        "cover": "cover-buku-3.svg",
        "title": "TANAH",
        "subtitle": "Benang Merah: Dari Cincin Adam ke Kristal Akhir",
        "number": "BUKU III",
        "meta": "9 bab dan surat penutup trilogi",
        "cover_meta": "9 BAB + SURAT PENUTUP",
        "epigraph": "Allah memasang hijab antara penyakit dan obat.",
        "pdf": "buku-3-tanah.pdf",
        "html": "buku-3-tanah.html",
    },
}


def convert(text: str) -> str:
    return markdown.markdown(text, extensions=["extra", "sane_lists"])


def chapter_html(path: Path) -> tuple[str, str]:
    raw = path.read_text(encoding="utf-8")
    match = re.match(r"^#\s+(.+)$", raw)
    title = match.group(1).replace("`", "") if match else path.stem
    if match:
        raw = raw[match.end():].lstrip("\n")

    if "\n---\n" in raw:
        body, archive = raw.split("\n---\n", 1)
    else:
        body, archive = raw, ""

    body = re.sub(r"(?m)^\* \* \*\s*$", '<div class="tanda">✦</div>', body)
    main = f"<h1>{html.escape(title)}</h1>\n" + convert(body)
    notes = f'<section class="arsip">{convert(archive)}</section>' if archive.strip() else ""
    return main + notes, title


def build(number: int) -> Path:
    cfg = BOOKS[number]
    folder = BASE.parent / cfg["dir"]
    chapters = [chapter_html(folder / f"bab-{n:02d}.md") for n in range(1, cfg["chapters"] + 1)]
    letter = (folder / "surat-untuk-pembaca.md").read_text(encoding="utf-8")

    toc = "\n".join(
        f'<li><span class="n">{i:02d}</span>{html.escape(title)}</li>'
        for i, (_, title) in enumerate(chapters, 1)
    )

    document = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<title>{cfg['number']} — {cfg['title']} | Mega Tragedi 3 Bangsa</title>
<style>{CSS}</style>
</head>
<body>

<div class="cover"><img src="{cfg['cover']}" alt="Cover {cfg['number']} {cfg['title']}"></div>

<section class="title-page">
  <div class="series">Mega Tragedi 3 Bangsa</div>
  <div class="book">{cfg['title']}</div>
  <div class="sub">{html.escape(cfg['subtitle'])}</div>
  <hr class="rule">
  <div class="meta">
    Buku {"dua" if number == 2 else "ketiga"} dari trilogi<br>
    {cfg['meta']}<br>
    Disusun dari Biharul Anwar
  </div>
</section>

<section class="toc">
  <h2>Daftar Isi</h2>
  <ol>{toc}</ol>
  <div class="letter">Surat untuk pembaca</div>
</section>

{''.join(part for part, _ in chapters)}

<section class="surat">{convert(letter)}</section>

<section class="colophon">
  <h2>Mega Tragedi 3 Bangsa</h2>
  <p>{cfg['number']} — {cfg['title']}</p>
  <p>{html.escape(cfg['subtitle'])}</p>
  <p>28 bab • 3 buku • satu jejak yang tidak hilang</p>
</section>

</body>
</html>
"""
    out_html = BASE / cfg["html"]
    out_html.write_text(document, encoding="utf-8")

    chromium = shutil.which("chromium") or shutil.which("chromium-browser")
    if not chromium:
        raise RuntimeError("Chromium tidak ditemukan; HTML sudah dibuat, render PDF manual.")

    out_pdf = BASE / cfg["pdf"]
    subprocess.run(
        [
            chromium,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            "--virtual-time-budget=8000",
            f"--print-to-pdf={out_pdf}",
            out_html.name,
        ],
        cwd=BASE,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_pdf


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, nargs="+", choices=[2, 3], default=[2, 3])
    args = parser.parse_args()
    for number in args.book:
        print(f"OK {build(number)}")


if __name__ == "__main__":
    main()
