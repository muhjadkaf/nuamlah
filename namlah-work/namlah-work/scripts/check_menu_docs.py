#!/usr/bin/env python3
"""Cek konsistensi dokumentasi menu terhadap matriks dan inventaris route.

Tanpa dependensi di luar stdlib. Dijalankan dari direktori mana pun; semua path
dihitung relatif terhadap root repo (tempat skrip ini berada).

Yang diperiksa:
1. Setiap entri tabel ``Docs/MENU-MATRIX.md`` kolom ``Dokumen`` harus menunjuk
   ke file yang ada.
2. Setiap ``Docs/menus/*.md`` kecuali ``_TEMPLATE.md`` harus memiliki baris
   ``> Status:`` dan minimal 9 heading ``## ``.
3. Token ``/api/...`` di doc menu harus ada di ``scripts/api_route_inventory.json``
   (placeholder dinormalisasi menjadi ``*``).

Token contoh generik (``/api/...``), notasi kelompok (``/api/iot/*``,
``/api/trace/``), tautan ke doc lain, route yang sengaja didokumentasikan sebagai
gap/tidak ada, dan baris berisi penanda persis ``(route historis, tidak aktif)``
tidak dihitung sebagai masalah.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX = ROOT / "Docs" / "MENU-MATRIX.md"
MENU_DIR = ROOT / "Docs" / "menus"
INVENTORY = ROOT / "scripts" / "api_route_inventory.json"

TOKEN_RE = re.compile(r"/api/[A-Za-z0-9_./{}<>:$-]+")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
MD_PATH_RE = re.compile(r"[A-Za-z0-9_./-]+\.md")
MARKER = "(route historis, tidak aktif)"
# Route yang memang sedang dinyatakan tidak ada di doc (gap yang terdokumentasi)
# bukan kesalahan penulisan, jadi tidak gagalkan pemeriksaan.
GAP_RE = re.compile(
    r"tidak ada|belum ada|tidak tersedia|belum tersedia|tidak dipakai|"
    r"belum dipanggil|tidak aktif|historis|\bgap\b|❌",
    re.IGNORECASE,
)
MAX_DITAMPILKAN = 30


def normalisasi(path: str) -> str:
    """Samakan placeholder dan tanda baca agar doc dan inventory sejajar."""
    path = path.split("?", 1)[0].split("#", 1)[0]
    # Alternatif seperti `:id/{approve,reject}` terpotong koma oleh regex token;
    # potong bagian kurung kurawal yang belum tutup sebelum normalisasi.
    if path.count("{") > path.count("}"):
        path = path.split("{", 1)[0]
    path = re.sub(r"<[^>]*>", "*", path)
    path = re.sub(r"\{[^}]*\}", "*", path)
    path = re.sub(r":[A-Za-z_][A-Za-z0-9_]*", "*", path)
    path = re.sub(r"\$[A-Za-z_][A-Za-z0-9_]*", "*", path)
    path = re.sub(r"/{2,}", "/", path)
    path = path.rstrip(" \t`'\").,;:!")
    return path.rstrip("/") or "/"


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def muat_inventaris(masalah: list[str]) -> set[str]:
    try:
        data = json.loads(INVENTORY.read_text(encoding="utf-8"))
        routes = data["routes"]
        if not isinstance(routes, list):
            raise TypeError("'routes' bukan list")
        return {normalisasi(str(r["path"])) for r in routes if "path" in r}
    except (OSError, ValueError, TypeError, KeyError) as exc:
        masalah.append(f"{rel(INVENTORY)}:1: inventaris tidak bisa dibaca ({exc})")
        return set()


def cek_matriks(masalah: list[str]) -> None:
    if not MATRIX.exists():
        masalah.append(f"{rel(MATRIX)}:1: file matriks tidak ditemukan")
        return
    baris = MATRIX.read_text(encoding="utf-8").splitlines()
    indeks_dokumen = None
    for no, teks in enumerate(baris, 1):
        if not teks.lstrip().startswith("|"):
            if indeks_dokumen is not None and teks.startswith("## "):
                break
            continue
        sel = [s.strip() for s in teks.strip().strip("|").split("|")]
        if indeks_dokumen is None:
            if "Dokumen" in sel:
                indeks_dokumen = sel.index("Dokumen")
            continue
        if all(re.fullmatch(r":?-+:?", s or "-") for s in sel):
            continue
        if indeks_dokumen >= len(sel):
            continue
        sel_dok = sel[indeks_dokumen]
        targets = [m.group(1) for m in LINK_RE.finditer(sel_dok)]
        if not targets:
            targets = MD_PATH_RE.findall(sel_dok)
        for target in targets:
            if "://" in target:
                continue
            doc = (MATRIX.parent / target.split("#", 1)[0]).resolve()
            if not doc.is_file():
                masalah.append(
                    f"{rel(MATRIX)}:{no}: Dokumen {target} tidak ditemukan"
                )


def token_ignored(line: str, token: str, target: str | None) -> bool:
    if "..." in token or "*" in token:
        return True
    if target and (
        target.lower().endswith((".md", ".html", ".pdf"))
        or "://" in target
        or "#" in target
    ):
        return True
    if MARKER in line or GAP_RE.search(line):
        return True
    return False


def cek_doc(known: set[str], masalah: list[str]) -> tuple[int, int]:
    docs = sorted(
        p for p in MENU_DIR.glob("*.md") if p.name != "_TEMPLATE.md"
    )
    tercek = 0
    for doc in docs:
        isi = doc.read_text(encoding="utf-8")
        baris = isi.splitlines()
        if not any(re.match(r"^\s*>\s*Status:", b) for b in baris):
            masalah.append(f"{rel(doc)}:1: baris > Status: tidak ditemukan")
        n_heading = sum(1 for b in baris if b.startswith("## "))
        if n_heading < 9:
            masalah.append(
                f"{rel(doc)}:1: hanya {n_heading} heading '## ' (minimal 9)"
            )

        for no, line in enumerate(baris, 1):
            link_targets = [m.group(1) for m in LINK_RE.finditer(line)]
            for token in TOKEN_RE.findall(line):
                target = None
                for candidate in link_targets:
                    if token in candidate:
                        target = candidate
                        break
                if token_ignored(line, token, target):
                    continue
                norm = normalisasi(token)
                tercek += 1
                if norm in known:
                    continue
                # Notasi kelompok (mis. `/api/iot`) bukan route tunggal.
                if any(k.startswith(norm + "/") for k in known):
                    continue
                masalah.append(f"{rel(doc)}:{no}: {token} route tidak ditemukan")
    return len(docs), tercek


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--enforce",
        action="store_true",
        help="keluar dengan kode 1 bila ada masalah (default: hanya peringatan)",
    )
    args = parser.parse_args()

    masalah: list[str] = []
    known = muat_inventaris(masalah)
    cek_matriks(masalah)
    n_doc, tercek = cek_doc(known, masalah)

    print(f"{n_doc} doc, {tercek} route tercek, {len(masalah)} masalah")
    for item in masalah[:MAX_DITAMPILKAN]:
        print(item)
    if len(masalah) > MAX_DITAMPILKAN:
        print(f"... {len(masalah) - MAX_DITAMPILKAN} masalah lagi (dibatasi 30 baris)")
    return 1 if args.enforce and masalah else 0


if __name__ == "__main__":
    sys.exit(main())
