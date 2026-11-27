""""GET /api/jastip/public — katalog Jastip yang bisa dibandingkan antar toko.

Mengelompokkan submission terbit (`x_kind='jastip'`, `x_sell_on_lokalmart=True`)
berdasarkan nama ternormalisasi (huruf kecil, tanpa satuan, tanpa tanda baca),
sehingga pelanggan bisa membandingkan harga produk yang sama dari supplier
yang berbeda di Jember / MR DIY / Toko Harli.

Public (auth='none') — data produk Jastip ini memang publik di katalog LokalMart.
"""
import re
from datetime import datetime

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import json_error, json_ok, service_env

_UNIT_RE = re.compile(r'\b\d+\s*(kg|kilo|gr|gram|g|ml|mililiter|l|ltr|liter|pcs|pc|botol|sachet|kaleng|sachet)\b')
_NON_ALNUM_RE = re.compile(r'[^a-z0-9 ]+')
_SPACE_RE = re.compile(r'\s+')


def _norm_key(name):
    text = (name or '').lower()
    text = _NON_ALNUM_RE.sub(' ', text)
    text = _UNIT_RE.sub('', text)
    return _SPACE_RE.sub(' ', text).strip()


class NamlahJastipCompareApi(http.Controller):
    @namlah_route('/api/jastip/public', type='http', auth='none', methods=['GET'], csrf=False, peran=['public'], scope=['public'], justification='endpoint publik/webhook sesuai desain')
    def jastip_compare(self):
        q = (request.httprequest.args.get('q') or '').strip().lower()
        try:
            limit = min(int(request.httprequest.args.get('limit') or 60), 100)
            offset = max(0, int(request.httprequest.args.get('offset') or 0))
        except (TypeError, ValueError):
            limit, offset = 60, 0
        try:
            env = service_env()
            domain = [('x_status', '=', 'published'), ('x_sell_on_lokalmart', '=', True), ('x_kind', '=', 'jastip')]
            if q:
                domain.append(('x_name', 'ilike', q))
            subs = env['x_namlah.product.submission'].search_read(
                domain,
                ['x_name', 'x_price', 'x_uom', 'x_sku', 'x_store_partner_id', 'x_product_id', 'create_date', 'write_date'],
                order='write_date desc',
                limit=20000,
            )
        except Exception as exc:  # model tidak ada / service_env gagal
            return json_error(503, f'Katalog jastip belum bisa dimuat: {exc}')

        store_names = {}
        store_ids = {s['x_store_partner_id'][0] for s in subs if s.get('x_store_partner_id')}
        if store_ids:
            stores = env['res.partner'].browse(list(store_ids))
            store_names = {s.id: s.name for s in stores}

        groups = {}
        for sub in subs:
            raw_name = (sub.get('x_name') or '').strip()
            key = _norm_key(raw_name)
            if not key:
                continue
            if q and q not in key and q not in raw_name.lower():
                continue
            price = sub.get('x_price') or 0.0
            if price <= 0:
                continue
            store_id = sub['x_store_partner_id'][0] if sub.get('x_store_partner_id') else None
            groups.setdefault(key, {'name': raw_name, 'prices': [], 'suppliers': []})
            groups[key]['prices'].append(price)
            groups[key]['suppliers'].append({
                'submissionId': sub['id'],
                'odooId': (sub['x_product_id'][0] if sub.get('x_product_id') else None),
                'storeName': store_names.get(store_id, 'Jastip'),
                'price': price,
                'uom': (sub.get('x_uom') or 'Unit'),
                'sku': (sub.get('x_sku') or ''),
                'since': (sub.get('write_date') or sub.get('create_date') or '').strftime('%Y-%m-%d') if isinstance(sub.get('write_date'), datetime) else str(sub.get('write_date') or '')[:10],
            })

        out = []
        for key, group in groups.items():
            prices = group['prices']
            suppliers = group['suppliers']
            suppliers.sort(key=lambda s: s['price'])
            out.append({
                'key': key,
                'name': group['name'],
                'count': len(suppliers),
                'minPrice': min(prices),
                'maxPrice': max(prices),
                'avgPrice': sum(prices) / len(prices),
                'suppliers': suppliers,
            })

        out.sort(key=lambda g: (-g['count'], g['minPrice']))
        total = len(out)
        page = out[offset:offset + limit]
        return json_ok({'groups': page, 'total': total, 'offset': offset, 'limit': limit})
