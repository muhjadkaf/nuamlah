"""GET /api/catalog/snapshot — snapshot katalog terbit untuk offline-first LokalMart.

Mengeluarkan JSON (opsional gzip via header `Accept-Encoding: gzip`) berisi
seluruh produk terbit yang dijual di LokalMart + tree kategori beserta jumlah.
Dipakai app LokalMart untuk sinkronisasi 04.00 / saat login / saat dibuka
(delta lewat `?since=<unix-detik>` mengirim hanya produk yang berubah).

Catatan payload: gambar base64 hanya dibawa untuk produk non-`jastip` dan
dibatasi < 40 KB; pelanggan jastip bisa menarik foto nanti on-demand.
"""
import gzip
import json
import logging
from collections import Counter
from datetime import datetime

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .catalog import _build_product, _tree_with_counts
from .helpers import get_actor, json_error, service_env

_logger = logging.getLogger(__name__)

_MAX_IMAGE_B64 = 54613  # ~40 KB biner


class NamlahCatalogSnapshot(http.Controller):
    @namlah_route('/api/catalog/snapshot', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def catalog_snapshot(self):
        try:
            since = int(request.httprequest.args.get('since') or 0)
        except (TypeError, ValueError):
            since = 0
        try:
            limit = min(int(request.httprequest.args.get('limit') or 40000), 40000)
        except (TypeError, ValueError):
            limit = 40000

        env = service_env()
        domain = [('x_status', '=', 'published'), ('x_sell_on_lokalmart', '=', True)]
        if since > 0:
            domain.append(('write_date', '>=', datetime.utcfromtimestamp(since)))
        subs = env['x_namlah.product.submission'].search(domain, order='id asc', limit=limit)

        product_ids = list({s.x_product_id.id for s in subs if s.x_product_id})
        products_by_id = {p.id: p for p in (env['product.product'].search([('id', 'in', product_ids)]) if product_ids else [])}

        rows = []
        for sub in subs:
            row = _build_product(sub, products_by_id)
            img = row.get('image') or ''
            if row.get('kind') == 'jastip' or not img or len(img) > _MAX_IMAGE_B64:
                row['image'] = None
            rows.append(row)

        counter = Counter()
        for sub in subs:
            path = (sub.x_category or '').strip() or 'Lainnya'
            counter[path] += 1

        payload = {
            'version': 1,
            'generatedAt': datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
            'since': since,
            'count': len(rows),
            'products': rows,
            'categories': {'tree': _tree_with_counts(counter), 'total': sum(counter.values())},
        }
        body = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        headers = [('Content-Type', 'application/json; charset=utf-8'), ('Cache-Control', 'no-store')]
        accept = request.httprequest.headers.get('Accept-Encoding', '') or ''
        if 'gzip' in accept.lower():
            headers.append(('Content-Encoding', 'gzip'))
            body = gzip.compress(body, compresslevel=9)
        return request.make_response(body, headers)
