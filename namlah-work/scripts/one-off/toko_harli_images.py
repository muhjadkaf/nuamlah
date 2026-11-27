# -*- coding: utf-8 -*-
"""
Isi x_image_1920 untuk 19 submission produk Toko Harli (partner 56, jastip/pending)
dengan gambar packshot dari internet (prioritas situs resmi merek).

- Download gambar -> validasi (content-type image/*, ukuran >= 2KB)
- Konversi ke JPEG maks 1024px latar putih (pola MR DIY)
- Cocokkan submission by nama (persis, dari toko_harli_products.json)
- Append sumber foto ke x_notes (traceability untuk Ratu)
- x_status TETAP pending — tidak ada perubahan status

Pakai: ODOO_URL/ODOO_DB/ODOO_USERNAME/ODOO_PASSWORD env (default: namlah.lokal.or.id,
db namlah). --dry-run untuk hanya download & lapor tanpa tulis Odoo.
"""
import base64
import io
import json
import os
import sys
import urllib.request
from pathlib import Path

URL = os.environ.get('ODOO_URL', 'https://namlah.lokal.or.id').rstrip('/')
DB = os.environ.get('ODOO_DB', 'namlah')
USER = os.environ.get('ODOO_USERNAME', 'bot@namlah.lokal.or.id')
PASS = os.environ.get('ODOO_PASSWORD')
DRY = '--dry-run' in sys.argv
ROOT = Path(__file__).resolve().parents[0]
DATA = json.loads((ROOT / 'toko_harli_products.json').read_text(encoding='utf-8'))
PARTNER_ID = 56
OUT = ROOT.parent / 'toko_harli_images_report.json'

# nama persis seperti di JSON -> (image_url, source_page)
IMAGES = {
    'Tepung Terigu Cakra Kembar 1kg': ('https://minio1.bogasari.com/prod-bogasari/product-image-website-image-website-20210820813886.jpeg', 'bogasari.com/product/1310afda-524f-4264-baba-e3006d96ccfc'),
    'Tepung Terigu Kunci Biru 1kg': ('https://minio1.bogasari.com/prod-bogasari/product-image-website-image-website-20210821451318.jpeg', 'bogasari.com/product/5180cc9d-9da8-4b1e-8d59-952fb78e0b94'),
    'Tepung Terigu Segitiga Biru 1kg': ('https://minio1.bogasari.com/prod-bogasari/product-image-website-image-website-20210820522572.jpeg', 'bogasari.com/product/2398ceba-c210-4017-a40b-daa17038fae5'),
    'Tepung Terigu Kunci Biru 25kg': ('https://minio1.bogasari.com/prod-bogasari/product-image-website-image-website-20210821451318.jpeg', 'bogasari.com/product/5180cc9d-9da8-4b1e-8d59-952fb78e0b94'),
    'Tepung Terigu Cakra Kembar 25kg (sak)': ('https://minio1.bogasari.com/prod-bogasari/product-image-website-image-website-20210820813886.jpeg', 'bogasari.com/product/1310afda-524f-4264-baba-e3006d96ccfc'),
    'Blue Band Margarin Serba Guna 1kg': ('https://sedapfoodgroup.com/wp-content/uploads/2024/09/Blue-Band-Serbaguna-1-kg.webp', 'sedapfoodgroup.com (distributor, packshot kaleng 1kg); alternatif lazcdn'),
    'Blue Band Margarin Serba Guna 500gr': ('https://www.blueband.com/en-pk/-/media/Project/Upfield/Brands/Blue-Band-Global/Blue-Band-Global--PK/Assets/Products/New-SKUs/Blueband-500g.jpg?revision=4e96c943ad324eeba7858552dfc2ad7e', 'blueband.com (packshot regional 500g tub; varian Serbaguna 500g tidak ada di katalog resmi ID)'),
    'Blue Band Margarin Serba Guna 250gr': ('https://www.blueband.com/id-id/-/media/Project/Upfield/Brands/Blue-Band-Global/Blueband-Consumer-ID/Assets/Product/BlueBandSerbagunaTUBBebasLemak250gclean.png?rev=c44c93d5a3be4a97b48cc2b5fcd79d01', 'blueband.com (RESMI ID, Serbaguna Tub 250g)'),
    'Amanda Margarin 1kg': ('https://img.lazcdn.com/g/p/2cf8e62a7143ba6e3d76a89fece2d828.png_720x720q80.png', 'lazada.co.id (Amanda Margarin Krim 1kg)'),
    'MamaSuka Pancake Mix 190gr': ('https://mamasuka.com/storage/products/20230516050642.jpg', 'mamasuka.com/produk/pancake-mix-original (RESMI)'),
    'Kecap ABC Jerigen 6kg': ('https://img.lazcdn.com/g/ff/kf/Sa89171063b7446d2837758f90e804a954.jpg_720x720q80.jpg_.webp', 'lazada.co.id (Kecap Manis ABC jerigen 6kg); fallback tokoelmanna.com'),
    'Sambal ABC Jerigen 5,7kg': ('https://pasarbadung.com/wp-content/uploads/2025/05/abc_abc_saus_sambal_asli_-5-7_kg-__full02.jpg.webp', 'pasarbadung.com (ABC Sambal Asli 5,7kg)'),
    'Lee Kum Kee Saus Plum (Plum Sauce) Kaleng 2,31kg': ('https://cdn-akamai.lkk.com/foodservices/-/media/id-site---food-service/plum-sauce231kgid.png?bc=white&h=315&w=600&hash=1C01D53C03F02AD7806B4EB341DE0E2E&v=639306396203361697', 'id.lkk.com (RESMI foodservices)'),
    'Winchees Gold Keju 2kg': ('https://kejuwincheez.com/public/assets/images/wincheez_gold_2kg.png', 'kejuwincheez.com/product/P0004 (RESMI)'),
    'Oatside Oat Milk Chocolate Hazelnut 1L': ('https://organic-village.shop/wp-content/uploads/2023/03/Oatside-Hazelnut-Organic-Village-01-1200x1200.jpg', 'organic-village.shop (packshot Oatside Hazelnut 1L)'),
    'Sunbay Susu Evaporasi 380gr': ('https://img.lazcdn.com/g/ff/kf/S65935462e2e54f99a34a240f95475d5bm.jpg_720x720q80.jpg_.webp', 'lazada.co.id (Sunbay Evaporated Milk 380g)'),
    'Bernadi Two Go Beef Burger 140gr': ('https://bernardi.co.id/wp-content/uploads/2018/11/Foto-Website-25.png', 'bernardi.co.id/bernardi-product/burger-two-go/ (RESMI)'),
    'Prochiz Slice 10s': ('https://garudafood.co.id/cfind/source/thumb/images/products/prochiz/2024-agustus/cover_w370_h370_prochiz%2012.png', 'garudafood.co.id/prochiz-id (RESMI, Prochiz Cheddar Slices 10s)'),
}
SKIP = {'Keripik Lumba-Lumba Pisang Asin 300gr': 'tidak ada gambar langsung yang bisa diakses (situs resmi mati/redirect Shopee; FB CDN tidak bisa diunduh) — perlu foto dari toko'}

def download(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Lokalmart catalog importer)'})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
        ctype = resp.headers.get('Content-Type', '')
    if len(data) < 2048:
        raise ValueError(f'terlalu kecil ({len(data)} bytes)')
    if 'image' not in ctype.lower() and not url.lower().split('?')[0].split('/')[-1].rsplit('.', 1)[-1] in ('jpg', 'jpeg', 'png', 'webp'):
        print(f'  peringatan: content-type {ctype} (tetap dicoba dibuka PIL)')
    from PIL import Image
    img = Image.open(io.BytesIO(data)).convert('RGB')
    if max(img.size) > 1024:
        img.thumbnail((1024, 1024))
    bg = Image.new('RGB', img.size, (255, 255, 255))
    bg.paste(img, (0, 0)) if img.mode == 'RGBA' else None
    buf = io.BytesIO()
    (bg if img.mode == 'RGBA' else img).save(buf, 'JPEG', quality=88)
    return buf.getvalue()

def main():
    report = {'updated': [], 'skipped': list(SKIP.items()), 'failed': []}
    images = {}
    for name, (url, src) in IMAGES.items():
        try:
            images[name] = (download(url), src)
            print(f'OK   {name} ({len(images[name][0])//1024} KB)')
        except Exception as exc:
            print(f'FAIL {name}: {exc}')
            report['failed'].append({'name': name, 'url': url, 'error': str(exc)})

    if DRY:
        OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f'\nDRY-RUN. {len(images)} gambar terunduh, {len(report["failed"])} gagal -> {OUT}')
        return

    if not PASS:
        print('ERROR: set env ODOO_PASSWORD.')
        sys.exit(2)

    import xmlrpc.client
    common = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/common', allow_none=True)
    obj = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/object', allow_none=True)
    uid = common.authenticate(DB, USER, PASS, {})
    if not uid:
        print('AUTH GAGAL.')
        sys.exit(2)

    def kw(model, method, args, kwargs=None):
        return obj.execute_kw(DB, uid, PASS, model, method, args, kwargs or {})

    subs = kw('x_namlah.product.submission', 'search_read',
              [[['x_store_partner_id', '=', PARTNER_ID]]],
              {'fields': ['x_name', 'x_notes'], 'limit': 100})
    by_name = {s['x_name']: s for s in subs}
    print(f'\nSubmission ditemukan: {len(subs)}')

    for name, (jpeg, src) in images.items():
        s = by_name.get(name)
        if not s:
            print(f'  MISS submission "{name}" — lewati')
            report['failed'].append({'name': name, 'error': 'submission tidak ditemukan'})
            continue
        note = (s.get('x_notes') or '') + f'\nFoto (referensi Ratu): {src}'
        try:
            kw('x_namlah.product.submission', 'write', [[s['id']], {
                'x_image_1920': base64.b64encode(jpeg).decode('ascii'),
                'x_notes': note,
            }])
            print(f'  UPDATED #{s["id"]} {name}')
            report['updated'].append({'id': s['id'], 'name': name, 'image_source': src})
        except Exception as exc:
            print(f'  FAIL write #{s["id"]} {name}: {exc}')
            report['failed'].append({'name': name, 'error': str(exc)})

    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\nSELESAI. updated={len(report["updated"])} skipped={len(report["skipped"])} failed={len(report["failed"])} -> {OUT}')

if __name__ == '__main__':
    main()
