#!/usr/bin/env python3
"""Enrich Pustaka (x_namlah.ebook) records in Odoo DB nml.

For each book:
- generate a professional cover (PIL) when missing -> x_cover
- convert EPUB -> PDF when PDF missing and EPUB exists -> x_file_pdf/x_file_pdf_name
- compute page count from generated PDF (pdfinfo) or EPUB spine estimate -> x_page_count

Designed to run inside Odoo shell:
  cd /home/mintbag/odoo-dev/odoo-20.0.post20261114
  timeout 3600 env PYTHONPATH=/home/mintbag/odoo-dev/odoo-20.0.post20261114 \
    ../venv/bin/python -m odoo shell -d nml -c ../odoo-nml.conf --no-http <<'PY'
  exec(open('/home/mintbag/Desktop/NUAMLAH/tools/pustaka_enrich.py').read(), globals())
  # or: run(env)
  PY

Safe to rerun: only fills missing cover/PDF and updates page_count when >0.
Does not delete EPUBs or fabricate copyrighted content.
"""
from __future__ import annotations

import base64
import io
import os
import re
import shutil
import subprocess
import tempfile
import textwrap
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

BRAND = "PUSTAKA NUAMLAH"
MODEL = "x_namlah.ebook"
FONT_REGULAR = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
FONT_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
FONT_SERIF = [
    "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
]


def _pick_font(paths, size):
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def slugify(text):
    text = (text or "").strip().lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"[\s_-]+", "-", text).strip("-")
    return text[:80] or "book"


def wrap_text(draw, text, font, max_width):
    words = (text or "").split()
    if not words:
        return [""]
    lines = []
    cur = words[0]
    for w in words[1:]:
        trial = cur + " " + w
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    # break very long single words
    out = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        if bbox[2] - bbox[0] <= max_width:
            out.append(line)
            continue
        chunk = ""
        for ch in line:
            trial = chunk + ch
            bbox = draw.textbbox((0, 0), trial, font=font)
            if bbox[2] - bbox[0] <= max_width or not chunk:
                chunk = trial
            else:
                out.append(chunk)
                chunk = ch
        if chunk:
            out.append(chunk)
    return out or [""]


def make_cover(title, author, publisher, year, out_path):
    W, H = 1200, 1800
    # deterministic accent from title
    seed = sum(ord(c) for c in (title or "book"))
    palettes = [
        ((20, 52, 86), (42, 94, 140), (214, 175, 93)),   # navy/gold
        ((44, 62, 80), (72, 102, 130), (231, 196, 122)),  # slate/gold
        ((31, 73, 58), (54, 112, 88), (216, 187, 120)),   # green/gold
        ((74, 44, 72), (112, 72, 108), (223, 190, 130)),  # plum/gold
        ((70, 48, 35), (112, 79, 60), (217, 186, 120)),   # brown/gold
    ]
    bg, bg2, accent = palettes[seed % len(palettes)]
    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)
    # gradient-ish bands
    for y in range(H):
        t = y / H
        r = int(bg[0] * (1 - t * 0.35) + bg2[0] * (t * 0.35))
        g = int(bg[1] * (1 - t * 0.35) + bg2[1] * (t * 0.35))
        b = int(bg[2] * (1 - t * 0.35) + bg2[2] * (t * 0.35))
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    # decorative border
    margin = 70
    draw.rectangle([margin, margin, W - margin, H - margin], outline=accent, width=4)
    draw.rectangle([margin + 18, margin + 18, W - margin - 18, H - margin - 18], outline=(accent[0], accent[1], accent[2], 180), width=2)
    # top brand
    brand_font = _pick_font(FONT_BOLD, 34)
    small_font = _pick_font(FONT_REGULAR, 30)
    author_font = _pick_font(FONT_REGULAR, 42)
    pub_font = _pick_font(FONT_REGULAR, 32)
    footer_font = _pick_font(FONT_REGULAR, 28)

    bw = draw.textbbox((0, 0), BRAND, font=brand_font)[2]
    draw.text(((W - bw) / 2, 140), BRAND, fill=accent, font=brand_font)
    draw.line([(W * 0.25, 200), (W * 0.75, 200)], fill=accent, width=2)

    # title
    title = (title or "Untitled").strip()
    max_w = W - 220
    size = 72
    lines = []
    for size in range(72, 38, -4):
        f = _pick_font(FONT_BOLD, size)
        lines = wrap_text(draw, title, f, max_w)
        line_h = f.getbbox("Ag")[3] - f.getbbox("Ag")[1]
        if len(lines) * (line_h + 18) <= 620:
            title_font = f
            break
    else:
        title_font = _pick_font(FONT_BOLD, 38)
        lines = wrap_text(draw, title, title_font, max_w)
    line_h = title_font.getbbox("Ag")[3] - title_font.getbbox("Ag")[1]
    block_h = len(lines) * (line_h + 18)
    y = 520 - block_h / 2
    for line in lines[:10]:
        bbox = draw.textbbox((0, 0), line, font=title_font)
        lw = bbox[2] - bbox[0]
        draw.text(((W - lw) / 2, y), line, fill=(245, 245, 240), font=title_font)
        y += line_h + 18

    # author
    author = (author or "").strip()
    if author:
        draw.line([(W * 0.35, 920), (W * 0.65, 920)], fill=accent, width=2)
        a_lines = wrap_text(draw, author, author_font, max_w)
        ay = 970
        for line in a_lines[:3]:
            bbox = draw.textbbox((0, 0), line, font=author_font)
            lw = bbox[2] - bbox[0]
            draw.text(((W - lw) / 2, ay), line, fill=(230, 225, 215), font=author_font)
            ay += 56

    # publisher/year
    meta_parts = []
    if publisher and str(publisher).strip():
        meta_parts.append(str(publisher).strip())
    if year and int(year) > 0:
        meta_parts.append(str(int(year)))
    meta = " • ".join(meta_parts)
    if meta:
        m_lines = wrap_text(draw, meta, pub_font, max_w)
        my = 1450
        for line in m_lines[:2]:
            bbox = draw.textbbox((0, 0), line, font=pub_font)
            lw = bbox[2] - bbox[0]
            draw.text(((W - lw) / 2, my), line, fill=(210, 205, 195), font=pub_font)
            my += 44

    # footer
    footer = "Namlah Library Collection"
    bbox = draw.textbbox((0, 0), footer, font=footer_font)
    fw = bbox[2] - bbox[0]
    draw.text(((W - fw) / 2, H - 150), footer, fill=accent, font=footer_font)

    img.save(out_path, format="JPEG", quality=92, optimize=True)
    return out_path


# ---------- EPUB -> HTML/PDF ----------

NS = {
    "c": "urn:oasis:names:tc:opendocument:xmlns:container",
    "opf": "http://www.idpf.org/2007/opf",
    "dc": "http://purl.org/dc/elements/1.1/",
    "xhtml": "http://www.w3.org/1999/xhtml",
}


def _read_zip_text(zf, name):
    with zf.open(name) as f:
        return f.read()


def _find_opf(zf):
    try:
        data = _read_zip_text(zf, "META-INF/container.xml")
        root = ET.fromstring(data)
        for rf in root.findall(".//c:rootfile", NS):
            p = rf.attrib.get("full-path")
            if p:
                return p
    except Exception:
        pass
    # fallback
    for n in zf.namelist():
        if n.lower().endswith(".opf"):
            return n
    return None


def _opf_items_spine(opf_bytes, opf_path):
    root = ET.fromstring(opf_bytes)
    manifest = {}
    for item in root.findall(".//opf:manifest/opf:item", NS):
        iid = item.attrib.get("id")
        href = item.attrib.get("href", "")
        mt = item.attrib.get("media-type", "")
        if iid:
            manifest[iid] = (href, mt)
    # fallback without namespace
    if not manifest:
        for item in root.iter():
            if item.tag.endswith("item") and item.attrib.get("id"):
                manifest[item.attrib["id"]] = (item.attrib.get("href", ""), item.attrib.get("media-type", ""))
    spine = []
    for ref in root.findall(".//opf:spine/opf:itemref", NS):
        idref = ref.attrib.get("idref")
        if idref and idref in manifest:
            spine.append(manifest[idref])
    if not spine:
        for ref in root.iter():
            if ref.tag.endswith("itemref"):
                idref = ref.attrib.get("idref")
                if idref and idref in manifest:
                    spine.append(manifest[idref])
    return spine


def _resolve(base, href):
    if not href:
        return href
    href = href.split("#")[0]
    return os.path.normpath(os.path.join(os.path.dirname(base), href))


def _extract_body(html_bytes):
    # crude but robust: strip xml decl, extract body inner HTML; fallback to whole doc
    text = html_bytes.decode("utf-8", errors="replace")
    # remove xml declaration
    text = re.sub(r"<\?xml[^>]*\?>", "", text, flags=re.I)
    # remove doctype
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text, flags=re.I)
    m = re.search(r"<body[^>]*>(.*)</body>", text, flags=re.I | re.S)
    if m:
        body = m.group(1)
    else:
        # strip html/head wrapper
        body = re.sub(r"</?(html|head|meta|link|title)[^>]*>", "", text, flags=re.I)
    # remove scripts
    body = re.sub(r"<script[^>]*>.*?</script>", "", body, flags=re.I | re.S)
    return body


def epub_to_pdf(epub_bytes, out_pdf_path, workdir):
    with zipfile.ZipFile(io.BytesIO(epub_bytes)) as zf:
        zf.extractall(workdir)
        opf_path = _find_opf(zf)
        if not opf_path:
            raise RuntimeError("No OPF found in EPUB")
        opf_bytes = _read_zip_text(zf, opf_path)
        spine = _opf_items_spine(opf_bytes, opf_path)

    sections = []
    for href, mt in spine:
        if not any(mt.endswith(x) for x in ("html", "xhtml", "xml")) and not href.lower().endswith((".xhtml", ".html", ".htm", ".xml")):
            continue
        full = _resolve(opf_path, href)
        abs_path = os.path.join(workdir, full)
        if not os.path.exists(abs_path):
            # try as-is
            abs_path = os.path.join(workdir, href)
        if not os.path.exists(abs_path):
            continue
        with open(abs_path, "rb") as f:
            body = _extract_body(f.read())
        # rewrite relative src/href to file:// paths relative to workdir
        base_dir = os.path.dirname(abs_path)
        def repl_src(m):
            attr = m.group(1)
            quote = m.group(2)
            val = m.group(3)
            if re.match(r"^(https?:|data:|mailto:|#|file:)", val, re.I):
                return m.group(0)
            target = os.path.normpath(os.path.join(base_dir, val.split("#")[0]))
            frag = ("#" + val.split("#", 1)[1]) if "#" in val else ""
            return f'{attr}={quote}file://{target}{frag}{quote}'
        body = re.sub(r"\b(src|href)=(['\"])([^'\"]+)\2", repl_src, body, flags=re.I)
        sections.append(f'<section class="epub-section">{body}</section>')

    if not sections:
        # fallback: include any html/xhtml files
        for root, _, files in os.walk(workdir):
            for fn in sorted(files):
                if fn.lower().endswith((".xhtml", ".html", ".htm")):
                    p = os.path.join(root, fn)
                    with open(p, "rb") as f:
                        body = _extract_body(f.read())
                    sections.append(f'<section class="epub-section">{body}</section>')

    html_doc = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/>
<style>
@page {{ size: A4; margin: 20mm 18mm 20mm 18mm; }}
body {{ font-family: 'Noto Serif', 'DejaVu Serif', serif; font-size: 12pt; line-height: 1.55; color: #111; }}
img {{ max-width: 100%; height: auto; }}
h1,h2,h3,h4 {{ font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; page-break-after: avoid; }}
.epub-section {{ page-break-after: always; }}
.epub-section:last-child {{ page-break-after: auto; }}
table {{ border-collapse: collapse; max-width: 100%; }}
td,th {{ border: 1px solid #999; padding: 4px; }}
pre,code {{ white-space: pre-wrap; word-wrap: break-word; font-size: 10pt; }}
blockquote {{ border-left: 3px solid #999; margin-left: 0; padding-left: 12px; color: #333; }}
</style></head><body>
{''.join(sections)}
</body></html>"""
    html_path = os.path.join(workdir, "book.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_doc)

    # Prefer soffice in Odoo shell (chromium can SIGTRAP under Odoo env).
    outdir = os.path.dirname(out_pdf_path)
    cmd = [
        "soffice", "--headless", "--norestore", "--nolockcheck",
        "--nodefault", "--nofirststartwizard",
        "--convert-to", "pdf", "--outdir", outdir, html_path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    produced = os.path.join(outdir, Path(html_path).stem + ".pdf")
    if proc.returncode != 0 or not os.path.exists(produced) or os.path.getsize(produced) < 1000:
        err = ((proc.stdout or "") + "\n" + (proc.stderr or ""))[-500:]
        raise RuntimeError(f"soffice failed: {proc.returncode} {err}")
    if os.path.abspath(produced) != os.path.abspath(out_pdf_path):
        shutil.move(produced, out_pdf_path)
    return out_pdf_path


def pdf_page_count(pdf_path):
    try:
        proc = subprocess.run(["/usr/bin/pdfinfo", pdf_path], capture_output=True, text=True, timeout=30)
        if proc.returncode == 0:
            for line in proc.stdout.splitlines():
                if line.lower().startswith("pages:"):
                    n = int(line.split(":", 1)[1].strip())
                    if n > 0:
                        return n
    except Exception:
        pass
    return 0


def epub_page_estimate(epub_bytes):
    try:
        with zipfile.ZipFile(io.BytesIO(epub_bytes)) as zf:
            opf_path = _find_opf(zf)
            if not opf_path:
                return 0
            spine = _opf_items_spine(_read_zip_text(zf, opf_path), opf_path)
            total_chars = 0
            docs = 0
            for href, mt in spine:
                if not any(mt.endswith(x) for x in ("html", "xhtml", "xml")) and not href.lower().endswith((".xhtml", ".html", ".htm", ".xml")):
                    continue
                full = _resolve(opf_path, href)
                try:
                    data = _read_zip_text(zf, full)
                except Exception:
                    continue
                text = re.sub(r"<[^>]+>", " ", data.decode("utf-8", errors="replace"))
                text = re.sub(r"\s+", " ", text).strip()
                if text:
                    docs += 1
                    total_chars += len(text)
            if total_chars > 0:
                return max(1, round(total_chars / 2500))
            return max(0, docs)
    except Exception:
        return 0


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _sql_read(env, book_id, fields):
    cols = ", ".join(['"id"'] + [f'"{f}"' for f in fields if f != "id"])
    env.cr.execute(f'SELECT {cols} FROM "x_namlah_ebook" WHERE id=%s', (book_id,))
    row = env.cr.fetchone()
    if not row:
        return None
    keys = ["id"] + [f for f in fields if f != "id"]
    return dict(zip(keys, row))


def process_book(env, book_id, stats, dry_run=False):
    M = env[MODEL].sudo()
    meta_fields = ["id", "name", "x_author", "x_publisher", "x_year", "x_page_count", "x_file_epub_name", "x_file_pdf_name"]
    try:
        data = _sql_read(env, book_id, meta_fields)
        if not data:
            stats["failures"].append({"id": book_id, "error": "not found"})
            return
    except Exception as e:
        stats["failures"].append({"id": book_id, "error": f"read failed: {e}"})
        return

    name = data.get("name") or f"book-{book_id}"
    page_count = int(data.get("x_page_count") or 0)

    Att = env["ir.attachment"].sudo()
    def _has_bin(field):
        return bool(Att.search_count([("res_model", "=", MODEL), ("res_field", "=", field), ("res_id", "=", book_id)]))

    has_cover = _has_bin("x_cover")
    has_pdf = _has_bin("x_file_pdf")
    has_epub = _has_bin("x_file_epub")

    def _read_bin(field):
        att = Att.search([("res_model", "=", MODEL), ("res_field", "=", field), ("res_id", "=", book_id)], limit=1)
        if not att:
            return False
        # Odoo 20: use raw/db_datas, not datas
        try:
            raw = att.raw
            if raw:
                return base64.b64encode(bytes(raw)).decode("ascii")
        except Exception:
            pass
        try:
            data = att.read(["db_datas"])[0].get("db_datas")
            if isinstance(data, bytes):
                data = data.decode("ascii")
            return data or False
        except Exception:
            return False

    vals = {}
    generated_pdf_bytes = None
    tmpdir = tempfile.mkdtemp(prefix="pustaka_enrich_")
    try:
        # Cover
        if not has_cover:
            try:
                cover_path = os.path.join(tmpdir, "cover.jpg")
                make_cover(
                    title=name,
                    author=data.get("x_author") or "",
                    publisher=data.get("x_publisher") or "",
                    year=data.get("x_year") or 0,
                    out_path=cover_path,
                )
                with open(cover_path, "rb") as f:
                    vals["x_cover"] = _b64(f.read())
            except Exception as e:
                stats["failures"].append({"id": book_id, "name": name, "stage": "cover", "error": str(e)})

        # EPUB -> PDF
        epub_bytes = None
        if (not has_pdf and has_epub) or (page_count <= 1 and has_epub):
            try:
                epub_b64 = _read_bin("x_file_epub")
                if epub_b64:
                    epub_bytes = base64.b64decode(epub_b64)
            except Exception as e:
                stats["failures"].append({"id": book_id, "name": name, "stage": "read_epub", "error": str(e)})

        if not has_pdf and has_epub and epub_bytes:
            try:
                out_pdf = os.path.join(tmpdir, f"{slugify(name)}.pdf")
                work = os.path.join(tmpdir, "epub")
                os.makedirs(work, exist_ok=True)
                epub_to_pdf(epub_bytes, out_pdf, work)
                with open(out_pdf, "rb") as f:
                    generated_pdf_bytes = f.read()
                vals["x_file_pdf"] = _b64(generated_pdf_bytes)
                vals["x_file_pdf_name"] = f"{slugify(name)}.pdf"
                has_pdf = True
            except Exception as e:
                stats["failures"].append({"id": book_id, "name": name, "stage": "pdf", "error": str(e)})

        # Page count
        if page_count <= 1:
            try:
                new_count = 0
                if generated_pdf_bytes:
                    pdf_tmp = os.path.join(tmpdir, "count.pdf")
                    with open(pdf_tmp, "wb") as f:
                        f.write(generated_pdf_bytes)
                    new_count = pdf_page_count(pdf_tmp)
                elif has_pdf:
                    pdf_b64 = _read_bin("x_file_pdf")
                    if pdf_b64:
                        pdf_tmp = os.path.join(tmpdir, "count.pdf")
                        with open(pdf_tmp, "wb") as f:
                            f.write(base64.b64decode(pdf_b64))
                        new_count = pdf_page_count(pdf_tmp)
                if new_count <= 0 and epub_bytes:
                    new_count = epub_page_estimate(epub_bytes)
                if new_count > 0 and new_count != page_count:
                    vals["x_page_count"] = new_count
            except Exception as e:
                stats["failures"].append({"id": book_id, "name": name, "stage": "pagecount", "error": str(e)})

        wrote = []
        if vals and not dry_run:
            # write binaries via ir.attachment to avoid broken-field ORM prefetch
            for bf in ("x_cover", "x_file_pdf"):
                if bf in vals:
                    att = Att.search([("res_model", "=", MODEL), ("res_field", "=", bf), ("res_id", "=", book_id)], limit=1)
                    raw_bytes = base64.b64decode(vals[bf])
                    att_vals = {
                        "name": bf,
                        "raw": raw_bytes,
                        "res_model": MODEL,
                        "res_field": bf,
                        "res_id": book_id,
                        "type": "binary",
                    }
                    if att:
                        att.write({"raw": raw_bytes})
                    else:
                        Att.create(att_vals)
                    wrote.append(bf)
            # scalar fields via SQL
            scalar = {k: v for k, v in vals.items() if k not in ("x_cover", "x_file_pdf")}
            if scalar:
                sets = ", ".join([f'"{k}"=%s' for k in scalar.keys()])
                params = list(scalar.values()) + [book_id]
                env.cr.execute(f'UPDATE "x_namlah_ebook" SET {sets} WHERE id=%s', params)
                wrote.extend(scalar.keys())
            env.cr.commit()
            if "x_cover" in vals:
                stats["covers_added"] += 1
            if "x_file_pdf" in vals:
                stats["pdfs_added"] += 1
            if "x_page_count" in vals:
                stats["pagecounts_updated"] += 1
        elif vals:
            stats["dry_run_writes"] += 1
            wrote = list(vals.keys())

        stats["processed"] += 1
        print(f"[OK] {book_id} {name[:60]} -> {','.join(wrote) or 'noop'}")
    except Exception as e:
        env.cr.rollback()
        stats["failures"].append({"id": book_id, "name": name, "error": str(e)})
        print(f"[ERR] {book_id} {name[:60]}: {e}")
    finally:
        # free memory
        try:
            rec.invalidate_recordset(["x_cover", "x_file_pdf", "x_file_epub"])
        except Exception:
            pass
        shutil.rmtree(tmpdir, ignore_errors=True)


def run(env, limit=None, ids=None, only_ids=None, dry_run=False, commit_every=1):
    """Run enrichment. Pass env from Odoo shell."""
    M = env[MODEL].sudo()
    domain = []
    if ids:
        domain.append(("id", "in", list(ids)))
    if only_ids:
        domain.append(("id", "in", list(only_ids)))
    book_ids = M.search(domain, order="id asc").ids
    if limit:
        book_ids = book_ids[:int(limit)]

    stats = {
        "total": len(book_ids),
        "processed": 0,
        "covers_added": 0,
        "pdfs_added": 0,
        "pagecounts_updated": 0,
        "dry_run_writes": 0,
        "failures": [],
    }
    print(f"Starting enrichment for {len(book_ids)} books (dry_run={dry_run})")
    for i, bid in enumerate(book_ids, 1):
        print(f"-- {i}/{len(book_ids)} id={bid}")
        process_book(env, bid, stats, dry_run=dry_run)
        # periodic cache clear to limit memory
        if i % 10 == 0:
            try:
                env.invalidate_all()
            except Exception:
                pass
    # final summary
    print("\n=== ENRICHMENT SUMMARY ===")
    print(f"Total targeted: {stats['total']}")
    print(f"Processed: {stats['processed']}")
    print(f"Covers added: {stats['covers_added']}")
    print(f"PDFs added: {stats['pdfs_added']}")
    print(f"Page counts updated: {stats['pagecounts_updated']}")
    print(f"Failures: {len(stats['failures'])}")
    for f in stats['failures'][:50]:
        print(f" - {f}")
    return stats


if __name__ == "__main__":
    # When executed as script, do not auto-run all books.
    # Usage in Odoo shell:
    #   exec(open('/home/mintbag/Desktop/NUAMLAH/tools/pustaka_enrich.py').read(), globals())
    #   stats = run(env)
    if "env" not in globals():
        print("Run inside Odoo shell: exec(open('/home/mintbag/Desktop/NUAMLAH/tools/pustaka_enrich.py').read(), globals()); run(env)")
