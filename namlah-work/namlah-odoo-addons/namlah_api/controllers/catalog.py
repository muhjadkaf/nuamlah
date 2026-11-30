"""Katalog — produk terbit (published) untuk LokalMart. Sederhana untuk pilot."""
import logging
import time
from collections import Counter

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import get_actor, has_active_role, is_ratu_or_admin, json_error, json_ok, read_json_body, service_env

_logger = logging.getLogger(__name__)

MEGA_CODE = 'mega_lokalkaryabakti'
_BASIS_KOLONI = ['mega_lokalkaryabakti', 'koloni_mitramart']


def _scope_domain(actor, scope, koloni_param):
    """Domain ORM untuk scope katalog (dipakai products & categories)."""
    koloni_code = actor.get('koloniCode') if actor else ''
    is_privileged = (actor or {}).get('roleCode') in ('ratu', 'admin')
    scope = (scope or '').strip().lower()
    koloni_param = (koloni_param or '').strip()
    scope_koloni = koloni_param or koloni_code or MEGA_CODE
    if scope == 'mega':
        return [('x_koloni_code', '=', MEGA_CODE), ('x_sell_on_lokalmart', '=', True), ('x_kind', '!=', 'jastip')]
    if scope == 'koloni':
        if is_privileged and not koloni_param and not koloni_code:
            # Ratu/Admin tanpa koloni aktif: hak akses lintas-koloni penuh.
            return [('x_sell_on_lokalmart', '=', True), ('x_kind', '!=', 'jastip')]
        target = scope_koloni if scope_koloni else MEGA_CODE
        koloni_in = [target] + (_BASIS_KOLONI if target != MEGA_CODE else []) + [False, '']
        return [('x_sell_on_lokalmart', '=', True), ('x_kind', '!=', 'jastip'), ('x_koloni_code', 'in', koloni_in)]
    if scope == 'jastip':
        return [('x_kind', '=', 'jastip')]
    if is_privileged and not koloni_code and not koloni_param:
        return [('x_sell_on_lokalmart', '=', True), ('x_kind', '!=', 'jastip')]
    return [('x_koloni_code', 'in', [koloni_code] + (_BASIS_KOLONI if koloni_code else [])),
            ('x_sell_on_lokalmart', '=', True), ('x_kind', '!=', 'jastip')]


def _split_path(path):
    """Normalisasi path kategori: 'A > B' / 'A / B' -> ['A', 'B']."""
    segs = []
    for part in str(path or '').replace('>', '/').split('/'):
        part = part.strip()
        if part and part.lower() != 'null':
            segs.append(part)
    return segs


def _add_node(nodes, segs, count, prefix=''):
    name = segs[0]
    path = prefix + name
    node = next((n for n in nodes if n['name'] == name), None)
    if node is None:
        node = {'name': name, 'path': path, 'count': 0, 'children': []}
        nodes.append(node)
    node['count'] += count
    if len(segs) > 1:
        _add_node(node['children'], segs[1:], count, path + ' / ')


def _sort_nodes(nodes):
    nodes.sort(key=lambda n: n['name'].lower())
    for node in nodes:
        _sort_nodes(node['children'])
    return nodes


def _tree_with_counts(counter):
    tree = []
    for path, count in counter.items():
        segs = _split_path(path)
        if not segs:
            segs = ['Lainnya']
        _add_node(tree, segs, count)
    return _sort_nodes(tree)


def _to_base64(value):
    raw = getattr(value, 'content', value)
    if isinstance(raw, memoryview):
        raw = raw.tobytes()
    import base64
    try:
        return base64.b64encode(raw).decode('ascii')
    except Exception:
        return None


def _short_category(name):
    if not name:
        return 'Produk Koloni'
    parts = str(name).split(' / ')
    last = (parts[-1] if parts else str(name)).strip()
    if '·' in last and last.split('·')[-1].strip():
        return last.split('·')[-1].strip()
    return last


def _rel_name(value):
    if hasattr(value, 'name'):
        try:
            return value.name or ''
        except Exception:
            pass
    if isinstance(value, (list, tuple)) and len(value) > 1:
        return value[1] or ''
    return str(value or '') if value else ''


def _rel_id(value):
    if hasattr(value, 'id'):
        try:
            return int(value.id)
        except (TypeError, ValueError):
            pass
    if isinstance(value, (list, tuple)) and len(value) >= 1:
        try:
            return int(value[0])
        except (TypeError, ValueError):
            return None
    if isinstance(value, int):
        return value
    return None


def _build_product(sub, products_by_id):
    product = products_by_id.get(_rel_id(sub.x_product_id))
    price = sub.x_price or 0.0
    category_name = _rel_name(sub.x_category) if False else (_rel_name(getattr(sub, 'categ_id', False)) or 'Produk Koloni')
    category_path = getattr(product, 'categ_id', False) and product.categ_id.complete_name or (_rel_name(sub.x_category) or 'Produk Koloni')
    image = None
    img = _to_base64(sub.x_image_1920)
    if img:
        image = f'data:image/jpeg;base64,{img}'
    elif product and product.image_128:
        pimg = _to_base64(product.image_128)
        if pimg:
            image = f'data:image/png;base64,{pimg}'
    return {
        'id': f'product_{product.id if product else sub.id}',
        'odooId': product.id if product else None,
        'submissionId': sub.id,
        'name': (product.name if product else sub.x_name) or f'Produk #{sub.id}',
        'code': (product.default_code if product else sub.x_sku) or f'ODOO-{sub.id}',
        'price': price,
        'formattedPrice': f'Rp {int(price):,}'.replace(',', '.'),
        'category': _short_category(category_path),
        'uom': _rel_name(product.uom_id) or sub.x_uom or 'Unit' if product else sub.x_uom or 'Unit',
        'stock': product.qty_available if product else 0,
        'updatedAt': (sub.write_date.strftime('%Y-%m-%d %H:%M:%S') if sub.write_date else ''),
        'image': image,
        'storeName': _rel_name(sub.x_store_partner_id),
        'kind': sub.x_kind or 'koloni',
        'viaSource': 'Mega Koloni' if (sub.x_koloni_code == MEGA_CODE and getattr(sub, 'x_sell_on_lokalmart', True)) else '',
        'categoryPath': category_path,
        'koloniCode': sub.x_koloni_code or '',
        'storeLat': getattr(sub.x_store_partner_id, 'x_namlah_latitude', None) if sub.x_store_partner_id else None,
        'storeLng': getattr(sub.x_store_partner_id, 'x_namlah_longitude', None) if sub.x_store_partner_id else None,
    }


def catalog_products_impl(scope, q, limit, offset, category, koloni, kind=None):
    actor = get_actor()
    koloni_code = actor.get('koloniCode') if actor else ''
    scope = (scope or request.httprequest.args.get('scope') or '').strip().lower()
    q = (q or request.httprequest.args.get('q') or '').strip()
    try:
        limit = min(int(limit or request.httprequest.args.get('limit') or 400), 500)
    except (TypeError, ValueError):
        limit = 400
    try:
        offset = max(0, int(offset or request.httprequest.args.get('offset') or 0))
    except (TypeError, ValueError):
        offset = 0
    category = (category or request.httprequest.args.get('category') or '').strip()
    category_path = (request.httprequest.args.get('categoryPath') or '').strip()
    koloni_param = (koloni or request.httprequest.args.get('koloni') or '').strip()
    if kind is None:
        kind = (request.httprequest.args.get('kind') or '').strip().lower()
    scope_koloni = koloni_param or koloni_code or MEGA_CODE

    env = service_env()
    base_domain = [('x_status', '=', 'published'), *_scope_domain(actor, scope, koloni_param)]
    if kind:
        base_domain += [('x_kind', '=', kind)]
    if category_path:
        base_domain += [
            '|',
            ('x_category', '=', category_path),
            ('x_category', 'ilike', category_path + ' / %'),
        ]

    if q and len(q) >= 2:
        search_scope = MEGA_CODE if scope == 'mega' else (None if scope == 'jastip' else scope_koloni)
        q_domain = [*base_domain]
        if search_scope:
            q_domain.append(('x_koloni_code', '=', search_scope))
        subs = env['x_namlah.product.submission'].search([
            *q_domain,
        ], limit=200, order='id desc')
        ql = q.lower()
        subs = subs.filtered(lambda s: any(ql in str(v or '').lower() for v in (s.x_name, s.x_barcode, s.x_sku)))[: min(limit, 100)]
        submission_ids = [s.id for s in subs]
        product_ids = list({s.x_product_id.id for s in subs if s.x_product_id})
        products_by_id = {p.id: p for p in (env['product.product'].search([('id', 'in', product_ids)], limit=len(product_ids) if product_ids else 1) if product_ids else [])}
        return json_ok({'products': [_build_product(s, products_by_id) for s in subs], 'total': len(subs)})

    total = env['x_namlah.product.submission'].search_count(base_domain)
    subs = env['x_namlah.product.submission'].search([
        *base_domain,
    ], limit=limit, order='id desc', offset=offset)

    if category:
        subs = subs.filtered(lambda s: (s.x_category or '').lower().find(category.lower()) >= 0)
    product_ids = list({s.x_product_id.id for s in subs if s.x_product_id})
    products_by_id = {p.id: p for p in (env['product.product'].search([('id', 'in', product_ids)], limit=len(product_ids) if product_ids else 1) if product_ids else [])}
    return json_ok({
        'products': [_build_product(s, products_by_id) for s in subs],
        'total': total,
        'hasMore': (offset + len(subs)) < total,
        'nextOffset': offset + len(subs),
    })


class NamlahCatalog(http.Controller):
    @namlah_route('/api/catalog/products', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def catalog_products(self, scope=None, q=None, limit=None, offset=None, category=None, koloni=None):
        return catalog_products_impl(scope, q, limit, offset, category, koloni)

    @namlah_route('/api/catalog/categories', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def catalog_categories(self, scope=None, koloni=None):
        """Tree kategori (expandable) untuk katalog — root → anak dengan jumlah produk."""
        actor = get_actor()
        scope = (scope or request.httprequest.args.get('scope') or '').strip().lower()
        koloni_param = (koloni or request.httprequest.args.get('koloni') or '').strip()
        env = service_env()
        domain = [('x_status', '=', 'published'), *_scope_domain(actor, scope, koloni_param)]
        subs = env['x_namlah.product.submission'].search_read(domain, ['x_category'])
        counter = Counter()
        for sub in subs:
            path = (sub.get('x_category') or '').strip() or 'Lainnya'
            counter[path] += 1
        return json_ok({'tree': _tree_with_counts(counter), 'total': sum(counter.values())})
