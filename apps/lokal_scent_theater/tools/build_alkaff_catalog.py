"""Bangun katalog teater Alkaff dari CSV katalog Odoo yang sudah ada.

Sumber (keduanya di toko-alkaf, bukan data baru):
- data/katalog-alkaff-odoo/katalog_parfum_alkaff_odoo.csv
- data/pengetahuan-parfum/05_tema_layanan.csv

Output:
- data/alkaff/products.json
- data/alkaff/themes.json

Pagar konten mengikuti sumber: `Sales Price` dipakai bila terisi, `Cost Price`
tidak pernah dipakai, dan notes adalah keluarga wewangian, bukan komposisi
resmi pabrik.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
TOKO = APP.parent.parent / "toko-alkaf"
CATALOG_CSV = TOKO / "data/katalog-alkaff-odoo/katalog_parfum_alkaff_odoo.csv"
THEME_CSV = TOKO / "data/pengetahuan-parfum/05_tema_layanan.csv"
OUT = APP / "data/alkaff"

NOTES_RE = re.compile(
    r"Notes:\s*Top\s+(.*?);\s*Heart\s+(.*?);\s*Base\s+(.*?)\.\s*Karakter:",
    re.IGNORECASE | re.DOTALL,
)
STOPWORDS = {"parfum", "alkaff", "dengan", "untuk", "dari", "yang"}

# Palet deterministik berdasarkan keluarga wewangian; hanya warna visual botol.
PALETTES = {
    "aquatik": ("#2fa9c4", "#14566a", "#8adfec"),
    "floral": ("#d98cb3", "#7c3f5d", "#f6c9df"),
    "gourmand": ("#c99352", "#6b4423", "#f2d29b"),
    "amber": ("#b98b45", "#5d4119", "#f0cf86"),
    "oud": ("#8a6a4f", "#3f2d20", "#d6b394"),
    "woody": ("#8a8261", "#403c2b", "#d4cda6"),
    "citrus": ("#d8b843", "#7a6414", "#f8e394"),
    "musk": ("#b9a7d6", "#4a3f66", "#ded2f2"),
    "laundry": ("#9fc7d8", "#416577", "#d6eaf3"),
    "herbal": ("#8fb18d", "#3f5b3e", "#cbe5c8"),
}
DEFAULT_PALETTE = ("#b6a58b", "#584e40", "#e2d6c0")


def palette(family: str) -> tuple[str, str, str]:
    lowered = family.lower()
    for key, colors in PALETTES.items():
        if key in lowered:
            return colors
    return DEFAULT_PALETTE


def split_notes(names: str) -> list[str]:
    return [part.strip().lower() for part in names.split(",") if part.strip()]


def build_products() -> list[dict]:
    with CATALOG_CSV.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    products = []
    for row in rows:
        name = (row.get("Name") or "").strip()
        ref = (row.get("Internal Reference") or "").strip()
        if not name or not ref or (row.get("Active") or "").upper() != "TRUE":
            continue
        description = row.get("Description") or ""
        found = NOTES_RE.search(description)
        if found:
            notes = {
                "top": split_notes(found.group(1)),
                "heart": split_notes(found.group(2)),
                "base": split_notes(found.group(3)),
            }
        else:
            notes = {"top": [], "heart": [], "base": []}

        family = (row.get("Product Category") or "Parfum").strip()
        color, liquid, accent = palette(family)
        aliases = [name.lower(), ref.lower()]
        aliases.extend(
            token.lower()
            for token in re.findall(r"[A-Za-z0-9]+", name)
            if len(token) >= 4 and token.lower() not in STOPWORDS
        )
        raw_price = (row.get("Sales Price") or "").strip()
        try:
            price = int(float(raw_price)) if raw_price else None
        except ValueError:
            price = None

        products.append(
            {
                "id": ref,
                "name": name,
                "fullName": name,
                "brand": "Alkaff",
                "aliases": list(dict.fromkeys(aliases)),
                "family": family,
                "notes": notes,
                "variants": ["EDT", "EDP", "EXTRAIT"],
                "price": price,
                "color": color,
                "liquid": liquid,
                "accent": accent,
                "caveat": "Notes adalah gambaran keluarga wewangian, bukan komposisi resmi pabrik.",
                # Provenansi Odoo: theater tidak mengarang SKU. `id` dan
                # `defaultCode` sama-sama berasal dari kolom Internal Reference
                # pada file import product.template/product.product Odoo.
                "odoo": {
                    "model": "product.product",
                    "templateModel": "product.template",
                    "defaultCode": ref,
                    "templateCode": ref,
                    "source": CATALOG_CSV.name,
                    "sourceType": "odoo_import_snapshot",
                    "productCategory": (row.get("Product Category") or "").strip(),
                    "productType": (row.get("Product Type") or "").strip(),
                    "active": (row.get("Active") or "").strip().upper() == "TRUE",
                    "canBeSold": (row.get("Can be Sold") or "").strip().upper() == "TRUE",
                    "salesPriceVerified": price is not None,
                    "notesAreIllustrative": True,
                },
            }
        )
    return products


def build_themes(products: list[dict]) -> list[dict]:
    known = {product["id"] for product in products}
    with THEME_CSV.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    themes = []
    for row in rows:
        cta = (row.get("CTA Keyword") or "").strip().upper()
        theme_name = (row.get("Tema") or "").strip()
        if not cta or not theme_name:
            continue
        refs = [part.strip() for part in (row.get("Contoh Internal Reference") or "").split("·")]
        selected = [ref for ref in refs if ref in known][:3]
        if not selected:
            continue

        aliases = [cta.lower()]
        aliases.extend(
            token.lower()
            for token in re.findall(r"[A-Za-z0-9]+", theme_name)
            if len(token) >= 3 and token.lower() not in STOPWORDS
        )
        aliases.extend(
            note.strip().lower()
            for note in (row.get("Notes Kunci") or "").split(",")
            if note.strip()
        )
        themes.append(
            {
                "keyword": cta.lower(),
                "aliases": list(dict.fromkeys(aliases)),
                "theme": theme_name,
                "cta": cta,
                "family": (row.get("Keluarga") or "").strip(),
                "notes": (row.get("Notes Kunci") or "").strip().replace(", ", " · "),
                "products": selected,
                "caveat": (row.get("Risiko / Caveat") or "").strip(),
            }
        )
    return themes


def main() -> None:
    products = build_products()
    themes = build_themes(products)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "products.json").write_text(
        json.dumps(products, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "themes.json").write_text(
        json.dumps(themes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Alkaff catalog: {len(products)} products, {len(themes)} themes -> {OUT}")


if __name__ == "__main__":
    main()
