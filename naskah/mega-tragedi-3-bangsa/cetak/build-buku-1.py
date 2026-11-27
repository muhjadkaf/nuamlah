#!/usr/bin/env python3
"""Susun HTML cetak Buku I — Cahaya dari 10 bab + surat pembaca.

Jalankan, lalu render PDF dengan Chromium:
  chromium --headless --disable-gpu --no-sandbox --no-pdf-header-footer \
    --print-to-pdf=buku-1-cahaya.pdf buku-1-cahaya.html
"""

import html
import re
from pathlib import Path

import markdown

BASE = Path(__file__).resolve().parent
BOOK = BASE.parent / "buku-1-cahaya"
OUT_HTML = BASE / "buku-1-cahaya.html"

CHAPTERS = [BOOK / f"bab-{n:02d}.md" for n in range(1, 11)]
LETTER = BOOK / "surat-untuk-pembaca.md"

CSS = r"""
@page { size: A5; margin: 17mm 15mm 19mm 15mm; }
@page:first { margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  font-family: "Liberation Serif", "DejaVu Serif", Georgia, serif;
  font-size: 10.6pt;
  line-height: 1.62;
  color: #24211d;
  background: #fff;
  hyphens: auto;
  -webkit-hyphens: auto;
  lang: id;
}
.cover { width: 148mm; height: 210mm; margin: 0; page-break-after: always; }
.cover img { display: block; width: 148mm; height: 210mm; }

.title-page { page-break-after: always; text-align: center; padding-top: 34mm; }
.title-page .series { font-size: 10pt; letter-spacing: 3.5px; color: #8b2430; text-transform: uppercase; }
.title-page .book { font-size: 30pt; margin: 16mm 0 4mm; color: #171717; letter-spacing: 4px; }
.title-page .sub { font-size: 13pt; font-style: italic; color: #5d5548; }
.title-page .rule { width: 70mm; margin: 14mm auto; border: 0; border-top: 1px solid #c9a24a; }
.title-page .meta { font-size: 9.5pt; color: #6c6457; line-height: 1.9; }

.toc { page-break-after: always; }
.toc h2 { font-size: 17pt; letter-spacing: 2px; color: #8b2430; text-align: center; margin: 0 0 12mm; }
.toc ol { list-style: none; padding: 0; margin: 0; }
.toc li { border-bottom: 1px dotted #cfc6b6; padding: 2.6mm 0; font-size: 10.5pt; }
.toc li .n { display: inline-block; width: 9mm; color: #8b2430; font-weight: bold; }
.toc .letter { margin-top: 9mm; font-style: italic; color: #5d5548; }

h1 {
  font-size: 19pt;
  color: #171717;
  margin: 0 0 7mm;
  page-break-before: always;
  page-break-after: avoid;
  line-height: 1.25;
}
h1 code { font-family: "Liberation Serif", serif; font-size: 1em; font-weight: normal; color: #8b2430; background: none; }
h1::after {
  content: "";
  display: block;
  width: 24mm;
  border-top: 1.5px solid #c9a24a;
  margin-top: 5mm;
}
h2 {
  font-size: 16pt;
  color: #171717;
  margin: 0 0 7mm;
  page-break-before: always;
  page-break-after: avoid;
}
h3 { font-size: 11.5pt; color: #8b2430; margin: 7mm 0 4mm; page-break-after: avoid; }
p { margin: 0 0 3.4mm; text-align: justify; }
blockquote {
  margin: 0 0 8mm;
  padding: 3mm 0 3mm 6mm;
  border-left: 2px solid #c9a24a;
  font-style: italic;
  font-size: 11pt;
  color: #4b4339;
  page-break-after: avoid;
}
blockquote p { margin: 0; text-align: left; }
code {
  font-family: "Noto Naskh Arabic", "DejaVu Sans", sans-serif;
  font-size: 0.97em;
  color: #7a2230;
  background: #f7f2e8;
  padding: 0 1px;
}
.tanda { text-align: center; color: #c9a24a; margin: 5mm 0; letter-spacing: 6px; }
.arsip {
  margin-top: 9mm;
  padding: 5mm 5mm 4mm;
  background: #faf7f1;
  border-top: 1px solid #c9a24a;
  font-size: 8.6pt;
  line-height: 1.5;
  color: #4a4238;
}
.arsip p { margin: 0 0 2.4mm; text-align: left; }
.arsip ul { margin: 1mm 0 3mm; padding-left: 5mm; }
.arsip li { margin-bottom: 1.2mm; }
.arsip h3 { margin-top: 0; }
.arsip strong { color: #7a2230; }
.surat p { text-align: justify; }
.surat em { color: #7a2230; }
.colophon { page-break-before: always; text-align: center; padding-top: 20mm; font-size: 9pt; color: #6c6457; }
.colophon h2 { page-break-before: avoid; border: 0; }
"""


def convert(text: str) -> str:
    return markdown.markdown(text, extensions=["extra", "sane_lists"])


def chapter_html(path: Path) -> tuple[str, str]:
    raw = path.read_text(encoding="utf-8")
    title_match = re.match(r"^#\s+(.+)$", raw)
    title = title_match.group(1).replace("`", "") if title_match else path.stem
    if title_match:
        raw = raw[title_match.end():].lstrip("\n")

    if "\n---\n" in raw:
        body, arsip = raw.split("\n---\n", 1)
    else:
        body, arsip = raw, ""

    body = re.sub(r"(?m)^\* \* \*\s*$", '<div class="tanda">✦</div>', body)
    body_html = f"<h1>{html.escape(title)}</h1>\n" + convert(body)
    arsip_html = f'<section class="arsip">{convert(arsip)}</section>' if arsip.strip() else ""
    return body_html + arsip_html, title


def main() -> None:
    chapters = [chapter_html(p) for p in CHAPTERS]
    letter_raw = LETTER.read_text(encoding="utf-8")

    toc_items = "\n".join(
        f'<li><span class="n">{i:02d}</span>{html.escape(title)}</li>'
        for i, (_, title) in enumerate(chapters, 1)
    )

    document = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<title>Buku I — Cahaya | Mega Tragedi 3 Bangsa</title>
<style>{CSS}</style>
</head>
<body>

<div class="cover"><img src="cover-buku-1.svg" alt="Cover Buku I Cahaya"></div>

<section class="title-page">
  <div class="series">Mega Tragedi 3 Bangsa</div>
  <div class="book">CAHAYA</div>
  <div class="sub">Adam: Patung yang Bersin</div>
  <hr class="rule">
  <div class="meta">
    Buku pertama dari trilogi<br>
    Sepuluh bab dan satu surat untuk pembaca<br>
    Disusun dari Biharul Anwar
  </div>
</section>

<section class="toc">
  <h2>Daftar Isi</h2>
  <ol>{toc_items}</ol>
  <div class="letter">Surat untuk pembaca yang belum pernah belajar metafisik</div>
</section>

{''.join(part for part, _ in chapters)}

<section class="surat">{convert(letter_raw)}</section>

<section class="colophon">
  <h2>Mega Tragedi 3 Bangsa</h2>
  <p>Buku I — Cahaya</p>
  <p>Adam: Patung yang Bersin</p>
  <p>28 bab • 3 buku • satu jejak yang tidak hilang</p>
</section>

</body>
</html>
"""
    OUT_HTML.write_text(document, encoding="utf-8")
    print(f"OK {OUT_HTML}")


if __name__ == "__main__":
    main()
