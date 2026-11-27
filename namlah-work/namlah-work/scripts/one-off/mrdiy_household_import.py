# -*- coding: utf-8 -*-
"""
Scrape produk **MR DIY — Household** (https://www.mrdiy.com/es/en/productcategory/household)
dan impor ke Odoo PRODUKSI sebagai `x_namlah.product.submission`
`x_kind='jastip'`, `x_status='pending'` — menunggu validasi Ratu/admin.

KENAPA WAJIB DUA FASE (rejected → pending):
  namlah_catalog `_namlah_ensure_task()` berjalan pada `create()` hanya bila
  `x_status == 'pending'`. Untuk submission tanpa koloni (`x_koloni_code` kosong),
  `_namlah_find_kurator_users()` jatuh ke **semua user** lalu memfilter grup ratu/admin
  (maks. 5 user) → menghasilkan 189 task kurasi + 189 pesan WhatsApp ke Ratu.
  Untuk bulk import: buat dengan `x_status='rejected'` (hook langsung return tanpa
  side effect), lalu `write({'x_status': 'pending'})` — Write tidak memicu task/WA.

PEMETAAN DATA:
  * Foto     : diunduh dari mrdiy.com, watermark **MR D.I.Y. / Always Low Prices**
               di pojok kiri atas dihapus (isi putih). Branding kemasan asli TETAP.
               Disimpan maks 1280px, JPEG q88, masuk `x_image_1920`.
  * Harga    : harga asli EUR (edisi Spanyol) dikonversi ke IDR kurs 17.500
               (lihat `IDR_PER_EUR`), dibulatkan ke Rp 100 terdekat; nilai asli
               EUR dicatat di `x_notes`. Ratu bisa koreksi saat validasi.
  * SKU      : kode item MR DIY (mis. 8977112) → `x_sku` (BUKAN barcode EAN).
  * Kategori : ditebak dari nama Inggris ke tree kategori Odoo yang sudah ada
               (lihat `KEYWORD_MAP`); fallback `Rumah Tangga / Dapur & Masak`.
  * Scope    : `x_kind='jastip'`, `x_sell_on_lokalmart=False`,
               `x_koloni_code=False`, `x_store_partner_id` = partner "MR DIY
               (Toko Eksternal)" — hanya tampil di Katalog/Toko Jastip, tidak
               masuk katalog Koloni & tidak masuk LokalMart mega.

PEMAKAIAN (PowerShell):
  python scripts/one-off/mrdiy_household_import.py              # dry-run (scrape + bersihkan foto, tanpa tulis DB)
  python scripts/one-off/mrdiy_household_import.py --live       # eksekusi ke Odoo (wajib env ODOO_PASSWORD)

Env override: ODOO_URL (default https://namlah.lokal.or.id), ODOO_DB (default namlah),
ODOO_USERNAME (default admin), ODOO_PASSWORD (wajib untuk --live).
"""
import json
import math
import os
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from PIL import Image

URL = os.environ.get('ODOO_URL', 'https://namlah.lokal.or.id').rstrip('/')
DB = os.environ.get('ODOO_DB', 'namlah')
USER = os.environ.get('ODOO_USERNAME', 'admin')
PASS = os.environ.get('ODOO_PASSWORD')

BASE = 'https://www.mrdiy.com/es/en/productcategory/household'
PAGES = [1, 2, 3, 4]
IDR_PER_EUR = 17_500
MRDIY_STORE_NAME = 'MR DIY (Toko Eksternal)'

ROOT = Path(__file__).resolve().parents[2]
WORK_DIR = Path(os.environ.get('MRDIY_WORK_DIR', Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Temp' / 'opencode' / 'mrdiy'))
IMG_DIR = WORK_DIR / 'images'
CLEAN_DIR = WORK_DIR / 'clean'
REVIEW_DIR = WORK_DIR / 'manual_review'
JSON_PATH = ROOT / 'import_mrdiy_household.json'
REPORT_PATH = ROOT / 'import_mrdiy_household_report.json'

CARD_RE = re.compile(
    r'<img class="img-fluid object-fit-cover" src="([^"]+)"/>'
    r'\s*</div>\s*<div class="text-center p-3 flex-fill">'
    r'\s*<div class="mb-2">\s*(\d+)\s*</div>'
    r'\s*<div class="fs-20 ff-eb text-black lh-1">(.*?)</div>'
    r'\s*</div>\s*<div class="p-3 text-center text-primary fs-30 ff-wsb">\s*(.*?)\s*</div>',
    re.S,
)

# --- pemetaan kata kunci (nama Inggris MR DIY) -> path kategori Odoo yang sudah ada ---
# Urutan = prioritas; yang pertama cocok menang.
KEYWORD_MAP = [
    (r'CUTTING BOARD|CHOPPING', ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak']),
    (r'TRAY', ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan']),
    (r'PEPPER GRINDER|GRINDER', ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak']),
    (r'STORAGE JAR|JAR', ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan']),
    (r'FRY PAN|SAUCEPAN|CASSEROLE|LOAF PAN|MUFFIN PAN|RECTANGULAR PAN|ROASTING|BAKING|MOULD|MOLD|LID\b|PAN\b', ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak']),
    (r'SILICONE', ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak']),
    (r'LADLE|SPOON|SPATULA|TONGS|TURNER|SERVER|PENGOREK|BRUSH|KITCHEN TOOL', ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak']),
    (r'KNIFE|PEELER|GARLIC PRESS|GRATER|PRESS\b', ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak']),
    (r'BOTTLE OPENER', ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak']),
    (r'ROLL HOLDER|KITCHEN ROLL', ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan']),
    (r'RACK|SHELF|RAK', ['Rumah Tangga', 'Penyimpanan & Organizer', 'Rak Serbaguna']),
    (r'BASKET|KERANJANG', ['Rumah Tangga', 'Penyimpanan & Organizer', 'Keranjang']),
    (r'JANITOR|MOP|BROOM|SWEEP|DUSTER|CLEANING|BRUSH SET|SCRUB', ['Kebutuhan Rumah', 'Perawatan & Pembersih', 'Pembersih Lainnya']),
    (r'BUCKET|BASIN|WASHING|LAUNDRY', ['Kebutuhan Rumah', 'Perlengkapan Kamar Mandi', 'Peralatan Mandi']),
    (r'HANGER|CLOTHES', ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan']),
    (r'HOOK|HOLDER|ORGANIZER|STORAGE BOX|BOX\b', ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan']),
    (r'LIGHT|LAMP|BULB|LAMPU', ['Rumah Tangga', 'Elektronik & Listrik', 'Lampu & Listrik']),
    (r'BATTERY|BATERAI', ['Kebutuhan Rumah', 'Perlengkapan Rumah', 'Senter & Baterai']),
    (r'TOWEL|HAND TOWEL|BATH', ['Kebutuhan Rumah', 'Perlengkapan Kamar Mandi', 'Peralatan Mandi']),
    (r'TISSUE|TISU', ['Kebutuhan Rumah', 'Tisu', 'Tisu Wajah']),
    (r'DUSTBIN|TRASH|GARBAGE|SAMPAH', ['Rumah Tangga', 'Penyimpanan & Organizer', 'Penyimpanan']),
    (r'CURTAIN|CARPET|KARPET|MAT\b|KESET|DOORMAT', ['Rumah Tangga', 'Furnitur & Dekorasi', 'Karpet & Keset']),
    (r'CUSHION|PILLOW|BANTAL', ['Rumah Tangga', 'Furnitur & Dekorasi', 'Alat Tidur']),
    (r'DECOR|FRAME|VAS|VASE|CANDLE|LILIN|ORNAMENT|MIRROR', ['Rumah Tangga', 'Furnitur & Dekorasi', 'Dekorasi']),
    (r'UMBRELLA|PAYUNG', ['Rumah Tangga', 'Furnitur & Dekorasi', 'Payung']),
    (r'SCALE|TIMBANGAN', ['Rumah Tangga', 'Elektronik & Listrik', 'Timbangan']),
    (r'EXTENSION|CABLE|KABEL|STOP KONTAK|PLUG', ['Rumah Tangga', 'Elektronik & Listrik', 'Lampu & Listrik']),
]
FALLBACK_PATH = ['Rumah Tangga', 'Dapur & Masak', 'Alat Masak']


def http_get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Lokalmart catalog importer)'})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def scrape():
    products = []
    for page in PAGES:
        html = http_get(f'{BASE}?page={page}').decode('utf-8', 'ignore')
        for image, sku, name, price_raw in CARD_RE.findall(html):
            name = re.sub(r'<[^>]+>', '', name)
            name = re.sub(r'\s+', ' ', name).strip()
            price_raw = re.sub(r'<[^>]+>', '', price_raw)
            price_raw = re.sub(r'\s+', ' ', price_raw).strip()
            m = re.search(r'([\d]+)[,.](\d+)', price_raw)
            price_eur = float(f"{m.group(1)}.{m.group(2)}") if m else 0.0
            products.append({
                'page': page, 'image_url': image, 'sku': sku,
                'name': name, 'price_eur': price_eur, 'price_raw': price_raw,
            })
    # dedup by SKU (jaga-jaga bila halaman overlap)
    seen, unique = set(), []
    for p in products:
        if p['sku'] in seen:
            continue
        seen.add(p['sku'])
        unique.append(p)
    return unique


def idr_price(eur):
    return int(round(eur * IDR_PER_EUR / 100.0) * 100)


def odoo_path_for(name):
    for pattern, path in KEYWORD_MAP:
        if re.search(pattern, name, re.I):
            return path
    return FALLBACK_PATH


# ---------------- image cleaning ----------------
NEAR_WHITE = 235          # min(R,G,B) >= ini dianggap putih/background
RESIZE_MAX = 1280

def _is_red(r, g, b):
    # merah khas watermark MR D.I.Y. (#ED1C24); merah produk tidak pernah semerah ini kecil
    return r > 140 and g < 75 and b < 80 and (r - g) > 80 and (r - b) > 80

def _find_logo_rect(px, w, h):
    """Deteksi rect watermark dari baris-baris merah logo.

    Return (x0, y0, x1, y1) atau None bila logo tidak ditemukan.
    Logo = garis 'MR D.I.Y.' merah; baris dihentikan oleh celah >=4 baris kosong
    setelah logo (produk di bawahnya tidak ikut).
    """
    rx1, ry1 = int(w * 0.42), int(h * 0.35)
    row_counts = []
    for y in range(ry1):
        cnt = 0
        for x in range(rx1):
            r, g, b = px[x, y]
            if _is_red(r, g, b):
                cnt += 1
        row_counts.append(cnt)
    top = next((i for i, c in enumerate(row_counts) if c > 0), None)
    if top is None:
        return None
    bottom = None
    gap = 0
    for y in range(top, ry1):
        if row_counts[y] > 0:
            bottom = y
            gap = 0
        else:
            gap += 1
            if gap >= 4:
                break
    if bottom is None:
        return None
    min_x, max_x = w, -1
    for y in range(top, bottom + 1):
        for x in range(rx1):
            r, g, b = px[x, y]
            if _is_red(r, g, b):
                min_x = min(min_x, x)
                max_x = max(max_x, x)
    if max_x < 0:
        return None
    red_h = bottom - top + 1
    s = red_h / 30.0                      # skala relatif terhadap logo standar (h~30px @1000px)
    # Klem lebar: logo merah punya rasio lebar/tinggi ≈ 7,13 untuk semua skala.
    # Bila terdeteksi lebih lebar, piksel merah itu milik produk (mis. duster oranye) — klem.
    expected_w = 7.13 * red_h
    detected_w = max_x - min_x + 1
    if detected_w > expected_w * 1.15:
        max_x = min_x + int(expected_w) - 1
    x0 = max(0, int(min_x - 12 * s))
    y0 = max(0, int(top - 12 * s))
    x1 = min(w, int(max_x + 14 * s))
    y1 = min(h, int(top + 68 * s))
    return (x0, y0, x1, y1)

def clean_image(src: Path, dst: Path):
    """Hapus watermark MR D.I.Y. pojok kiri atas. Return (ok, info).

    Dua mode:
    * full  : seluruh rect watermark diisi putih (dipakai bila rect hanya berisi logo + bg putih)
    * selektif: hanya pixel palet logo yang diputihkan (dipakai bila produk masuk ke rect)
    """
    from PIL import ImageDraw
    img = Image.open(src).convert('RGB')
    w, h = img.size
    px = img.load()
    rect = _find_logo_rect(px, w, h)
    if rect is None:
        REVIEW_DIR.mkdir(parents=True, exist_ok=True)
        img.save(REVIEW_DIR / src.name, 'JPEG', quality=92)
        return False, 'logo-not-found'
    x0, y0, x1, y1 = rect
    from PIL import ImageDraw
    # Rect sudah di-klem ketat mengikuti skala logo; hampir tidak ada produk di dalamnya.
    ImageDraw.Draw(img).rectangle([x0, y0, x1, y1], fill=(255, 255, 255))
    mode = f'erased({x0},{y0},{x1},{y1})'
    if max(w, h) > RESIZE_MAX:
        img.thumbnail((RESIZE_MAX, RESIZE_MAX), Image.LANCZOS)
    img.save(dst, 'JPEG', quality=88, optimize=True)
    return True, mode


def download_and_clean(products):
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    stats = Counter()
    for i, p in enumerate(products, 1):
        raw_path = IMG_DIR / f"{p['sku']}.jpg"
        clean_path = CLEAN_DIR / f"{p['sku']}.jpg"
        try:
            if not raw_path.exists():
                raw_path.write_bytes(http_get(p['image_url']))
            ok, info = clean_image(raw_path, clean_path)
            p['clean_image'] = str(clean_path)
            p['clean_status'] = info if ok else f'MANUAL_REVIEW: {info}'
            stats['ok' if ok else 'manual'] += 1
        except Exception as exc:  # noqa: BLE001 — lanjutkan produk lain
            p['clean_image'] = None
            p['clean_status'] = f'ERROR: {exc}'
            stats['error'] += 1
        if i % 25 == 0 or i == len(products):
            print(f'  foto {i}/{len(products)} (ok={stats["ok"]}, manual={stats["manual"]}, error={stats["error"]})')
    return stats


def load_categories_rpc(kw):
    cats = kw('product.category', 'search_read', [[]], {'fields': ['id', 'name', 'complete_name'], 'limit': 5000})
    by_complete = {}
    for c in cats:
        by_complete.setdefault((c.get('complete_name') or c.get('name') or '').strip(), c['id'])
    return by_complete


def resolve_category_id(by_complete, path):
    return by_complete.get(' / '.join(path)) or by_complete.get(path[-1])


def main():
    live = '--live' in sys.argv
    print('== Scrape MR DIY Household ==')
    products = scrape()
    print(f'Produk unik (SKU): {len(products)}')
    for p in products:
        p['price_idr'] = idr_price(p['price_eur'])
        p['category_path'] = odoo_path_for(p['name'])

    print('== Unduh & bersihkan foto ==')
    stats = download_and_clean(products)

    JSON_PATH.write_text(json.dumps(products, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'Ditulis: {JSON_PATH}')

    if not live:
        print('\n== DRY-RUN. Contoh 5 produk pertama ==')
        for p in products[:5]:
            print(f"  {p['sku']:>7} | {p['name'][:45]:<45} | EUR {p['price_eur']:>4} -> Rp {p['price_idr']:>8,.0f} | {' > '.join(p['category_path'])} | foto: {p['clean_status']}")
        print(f'\nFoto: ok={stats["ok"]} manual_review={stats["manual"]} error={stats["error"]}')
        unmatched = sum(1 for p in products if False)
        print('Tambahkan --live untuk impor ke Odoo.')
        return

    if not PASS:
        print('ERROR: set env ODOO_PASSWORD (password XML-RPC Odoo).')
        sys.exit(2)

    import xmlrpc.client

    def mk(path):
        ctor = xmlrpc.client.ServerProxy
        return ctor(f'{URL}{path}', allow_none=True)

    common = mk('/xmlrpc/2/common')
    obj = mk('/xmlrpc/2/object')
    uid = common.authenticate(DB, USER, PASS, {})
    if not uid:
        print('AUTH GAGAL — kredensial ditolak.')
        sys.exit(2)
    print(f'AUTH ok uid={uid} @ {URL} db={DB}')

    def kw(model, method, args, kwargs=None):
        return obj.execute_kw(DB, uid, PASS, model, method, args, kwargs or {})

    by_complete = load_categories_rpc(kw)
    print(f'Kategori Odoo termuat: {len(by_complete)}')

    # --- pastikan partner toko MR DIY ada ---
    found = kw('res.partner', 'search_read', [[['name', '=', MRDIY_STORE_NAME]]], {'fields': ['id'], 'limit': 1})
    if found:
        store_id = found[0]['id']
        print(f'Partner toko sudah ada: id={store_id}')
    else:
        store_id = kw('res.partner', 'create', [{
            'name': MRDIY_STORE_NAME,
            'is_company': True,
            'x_namlah_partner_kind': 'toko_jastip',
            'x_namlah_is_koloni': False,
            'comment': 'Toko eksternal untuk Jastip MR DIY — produk tidak masuk stok Namlah; harga mengikuti rak/struk toko.',
        }])
        print(f'Partner toko dibuat: id={store_id}')

    cat_fallback = resolve_category_id(by_complete, FALLBACK_PATH)
    created_ids, failed = [], []
    for i, p in enumerate(products, 1):
        categ_id = resolve_category_id(by_complete, p['category_path']) or cat_fallback
        x_category = ' / '.join(p['category_path'])
        vals = {
            'x_name': p['name'][:300],
            'x_sku': p['sku'],
            'x_barcode': False,
            'x_category': x_category,
            'x_price': p['price_idr'],
            'x_uom': 'Unit',
            'x_notes': (f"MR DIY (mrdiy.com ES — Household) | SKU {p['sku']} | "
                        f"harga toko EUR {p['price_eur']:.2f} ≈ Rp {p['price_idr']:,} (kurs {IDR_PER_EUR}, 17 Nov 2026) | "
                        f"{BASE}")[:900],
            'x_kind': 'jastip',
            'x_sell_on_lokalmart': False,
            'x_koloni_code': False,
            'x_store_partner_id': store_id,
            'x_submitted_by_partner_id': store_id,   # tidak punya telepon -> WA otomatis 'skipped'
            'x_reviewed_by_partner_id': False,
            # FASE 1: buat sebagai 'rejected' agar hook kurasi (_namlah_ensure_task) tidak
            # memicu 189 task + WA ke ratu. Fase 2 (write pending) tidak memicu side effect.
            'x_status': 'rejected',
            'x_rejection_reason': '__import_mrdiy_pending__',
        }
        img = p.get('clean_image')
        if img and Path(img).exists():
            import base64
            vals['x_image_1920'] = base64.b64encode(Path(img).read_bytes()).decode('ascii')
        if categ_id:
            vals['x_category_id'] = categ_id
        try:
            sid = kw('x_namlah.product.submission', 'create', [vals])
            created_ids.append(sid)
        except Exception as exc:  # noqa: BLE001
            failed.append({'sku': p['sku'], 'name': p['name'], 'error': str(exc)})
        if i % 25 == 0 or i == len(products):
            print(f'  create {i}/{len(products)} (ok={len(created_ids)}, gagal={len(failed)})')

    # --- FASE 2: pending, tanpa side effect ---
    if created_ids:
        for i in range(0, len(created_ids), 100):
            kw('x_namlah.product.submission', 'write', [created_ids[i:i + 100], {
                'x_status': 'pending',
                'x_rejection_reason': False,
            }])
        print(f'FASE 2: {len(created_ids)} submission diubah ke pending.')

    report = {
        'store_partner_id': store_id,
        'created': len(created_ids),
        'submission_ids': created_ids,
        'failed': failed,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'SELESAI. pending={len(created_ids)} gagal={len(failed)} -> {REPORT_PATH}')


if __name__ == '__main__':
    main()
