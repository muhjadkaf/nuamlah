"""/api/umkm/* — toko & produk UMKM (kontrak sama dengan Next, `lib/umkmStores.ts`)."""
import logging
import re

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    PEDAGANG_COURSE_NAME,
    course_completed,
    get_actor,
    is_admin,
    is_ratu_or_admin,
    json_error,
    json_ok,
    read_json_body,
    service_env,
)

_logger = logging.getLogger(__name__)

SUB_FIELDS = [
    'id', 'x_name', 'x_sku', 'x_price', 'x_uom', 'x_status', 'x_koloni_code',
    'x_store_partner_id', 'x_product_id', 'x_sell_on_lokalmart', 'x_image_1920',
]

_KOLONI_CODE_RE = re.compile(r'^(koloni_[a-z0-9_-]{3,80}|mega_lokalkaryabakti|koloni_mitramart)$')

# Partner yang boleh dipakai sebagai target toko: partner koloni (toko koloni,
# dipakai owner/daya saat ini) maupun partner UMKM per semut.
_STORE_PARTNER_KINDS = {'koloni', 'umkm', 'toko_jastip', 'koperasi'}


def _to_base64(value):
    raw = getattr(value, 'content', value)
    if isinstance(raw, memoryview):
        raw = raw.tobytes()
    import base64
    try:
        return base64.b64encode(raw).decode('ascii')
    except Exception:
        return None


def _require_pedagang_onboarded(actor):
    """True bila actor adalah pedagang (umkm) yang lulus onboarding; ratu/admin bypass."""
    role = (actor.get('roleCode') or '').lower()
    if role in ('ratu', 'admin'):
        return True
    if role != 'umkm':
        return False
    return course_completed(actor.get('partnerId'), PEDAGANG_COURSE_NAME)


def _own_store(actor):
    env = service_env()
    koloni = env['res.partner'].search([
        ('x_namlah_is_koloni', '=', True),
        ('x_namlah_koloni_code', '=', actor['koloniCode']),
    ], limit=1)
    return koloni


def _requested_partner_id(value):
    """Normalisasi partnerId (body/query) -> int atau None."""
    if value in (None, '', False):
        return None
    try:
        partner_id = int(value)
    except (TypeError, ValueError):
        return -1
    return partner_id if partner_id > 0 else -1


def _store_target(actor, requested_id):
    """Resolusi toko yang dikelola; mengembalikan ``(partner, error)``.

    Owner (non Ratu/Admin) selalu memakai toko koloninya sendiri sehingga
    perilaku lama tidak berubah. Ratu hanya boleh menarget partner di koloninya;
    Admin boleh menarget partner toko/UMKM mana pun.
    """
    partner_id = _requested_partner_id(requested_id)
    if partner_id is None:
        return _own_store(actor), None
    if not is_ratu_or_admin(actor):
        # partnerId diabaikan untuk owner -- tetap toko koloni sendiri.
        return _own_store(actor), None
    if partner_id < 0:
        return None, (400, 'partnerId tidak valid.')
    env = service_env()
    partner = env['res.partner'].sudo().browse(partner_id).exists()
    if not partner:
        return None, (404, 'Partner toko tidak ditemukan.')
    kind = (partner.x_namlah_partner_kind or '').strip().lower()
    is_store = bool(partner.x_namlah_is_koloni) or kind in _STORE_PARTNER_KINDS or bool(
        partner.x_namlah_open_hours or partner.x_namlah_store_description
        or partner.x_namlah_lokasi_gps
    )
    if not is_store:
        return None, (400, 'Partner ini bukan toko / UMKM.')
    if not is_admin(actor):
        target_code = (partner.x_namlah_koloni_code or '').strip()
        if target_code != (actor.get('koloniCode') or '').strip():
            return None, (403, 'Ratu hanya bisa mengelola toko di koloninya sendiri.')
    return partner, None


def _store_koloni_code(partner, actor):
    return (partner.x_namlah_koloni_code or '').strip() or (actor.get('koloniCode') or '').strip()


def _partner_image(row):
    if not row.image_128:
        return None
    raw = _to_base64(row.image_128)
    return f'data:image/png;base64,{raw}' if raw else None


def _sub_image(sub):
    if not sub.x_image_1920:
        return None
    raw = _to_base64(sub.x_image_1920)
    return f'data:image/jpeg;base64,{raw}' if raw else None


def _parse_num(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        try:
            return float(re.sub(r'[^0-9.-]+', '', str(value)))
        except ValueError:
            return default


class NamlahUmkm(http.Controller):
    # ------------------------------- store profile
    @namlah_route('/api/umkm/store', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def store_profile(self, partnerId=None, partner_id=None, **kwargs):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke koloni.')
        requested = partnerId if partnerId not in (None, '') else partner_id
        if requested in (None, ''):
            requested = (request.httprequest.args.get('partnerId')
                         or request.httprequest.args.get('partner_id'))
        koloni, error = _store_target(actor, requested)
        if error:
            return json_error(*error)
        if not koloni:
            return json_error(404, 'Koloni Anda tidak ditemukan.')
        env = service_env()
        koloni_code = _store_koloni_code(koloni, actor)
        subs = env['x_namlah.product.submission'].search([
            ('x_koloni_code', '=', koloni_code),
            ('x_status', '=', 'published'),
        ], limit=400)
        for_sale = sum(1 for s in subs if s.x_sell_on_lokalmart is not False)
        image = _partner_image(koloni)
        return json_ok({
            'partnerId': koloni.id,
            'store': {
                'partnerId': koloni.id,
                'koloniCode': koloni_code,
                'name': koloni.name or '',
                'phone': koloni.phone or '',
                'street': koloni.street or '',
                'openHours': koloni.x_namlah_open_hours or '',
                'storeDescription': koloni.x_namlah_store_description or '',
                'latitude': koloni.x_namlah_latitude or None,
                'longitude': koloni.x_namlah_longitude or None,
                'locationSource': koloni.x_namlah_location_source or '',
                'locationUpdatedAt': koloni.x_namlah_location_updated_at.strftime('%Y-%m-%dT%H:%M:%S') if koloni.x_namlah_location_updated_at else '',
                'image': image,
                'stats': {
                    'total': len(subs),
                    'forSale': for_sale,
                    'mapOnly': len(subs) - for_sale,
                },
            },
        })

    @namlah_route('/api/umkm/store', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def store_update(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke koloni.')
        if not _require_pedagang_onboarded(actor):
            return json_error(403, 'Onboarding Wajib Pedagang belum selesai — buka kursus /slides/6 dan lulus kuisnya.')
        body = read_json_body()
        requested = body.get('partnerId')
        if requested in (None, ''):
            requested = body.get('partner_id')
        koloni, error = _store_target(actor, requested)
        if error:
            return json_error(*error)
        if not koloni:
            return json_error(404, 'Koloni Anda tidak ditemukan.')
        vals = {}
        if isinstance(body.get('name'), str):
            vals['name'] = body['name'].strip()[:200] or False
        if isinstance(body.get('phone'), str):
            vals['phone'] = re.sub(r'[^0-9+\-\s()]', '', body['phone']).strip()[:64] or False
        if isinstance(body.get('street'), str):
            vals['street'] = body['street'].strip()[:255] or False
        if isinstance(body.get('openHours'), str):
            vals['x_namlah_open_hours'] = body['openHours'].strip()[:128] or False
        if isinstance(body.get('storeDescription'), str):
            vals['x_namlah_store_description'] = body['storeDescription'].strip()[:2000] or False
        if isinstance(body.get('imageBase64'), str) and body['imageBase64']:
            raw = body['imageBase64'].split(',', 1)[1] if ',' in body['imageBase64'] else body['imageBase64']
            vals['image_1920'] = raw
        if vals:
            koloni.write(vals)
        return json_ok({'partnerId': koloni.id})

    # ------------------------------- location
    @namlah_route('/api/umkm/store/location', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def store_location(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke koloni.')
        if not _require_pedagang_onboarded(actor):
            return json_error(403, 'Onboarding Wajib Pedagang belum selesai — buka kursus /slides/6 dan lulus kuisnya.')
        body = read_json_body()
        try:
            latitude = float(body.get('latitude'))
            longitude = float(body.get('longitude'))
        except (TypeError, ValueError):
            return json_error(400, 'Koordinat tidak valid.')
        if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
            return json_error(400, 'Koordinat di luar batas.')
        requested = body.get('partnerId')
        if requested in (None, ''):
            requested = body.get('partner_id')
        koloni, error = _store_target(actor, requested)
        if error:
            return json_error(*error)
        if not koloni:
            return json_error(404, 'Koloni Anda tidak ditemukan.')
        from datetime import datetime, timezone
        koloni.write({
            'x_namlah_latitude': latitude,
            'x_namlah_longitude': longitude,
            'x_namlah_location_source': 'app_gps',
            'x_namlah_location_updated_at': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S'),
            'x_namlah_lokasi_gps': f'{latitude:.6f},{longitude:.6f}',
        })
        return json_ok({'partnerId': koloni.id})

    # ------------------------------- list products
    @namlah_route('/api/umkm/products', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def products_list(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke koloni.')
        env = service_env()
        subs = env['x_namlah.product.submission'].search([
            ('x_koloni_code', '=', actor['koloniCode']),
        ], limit=200, order='id desc')
        products = []
        product_images = {}
        product_ids = list({s.x_product_id.id for s in subs if s.x_product_id})
        if product_ids:
            prods = env['product.product'].search([('id', 'in', product_ids)], limit=len(product_ids))
            for p in prods:
                img = _partner_image(p)
                if img:
                    product_images[p.id] = img
        for sub in subs:
            product_id = sub.x_product_id.id if sub.x_product_id else None
            img = (product_images.get(product_id) if product_id else None) or _sub_image(sub)
            products.append({
                'submissionId': sub.id,
                'productId': product_id,
                'name': sub.x_name or '',
                'sku': sub.x_sku or '',
                'price': sub.x_price or 0.0,
                'uom': sub.x_uom or 'PCS',
                'status': sub.x_status or '',
                'sellOnLokalmart': bool(sub.x_sell_on_lokalmart),
                'image': img,
            })
        return json_ok({'products': products})

    # ------------------------------- create product
    @namlah_route('/api/umkm/products', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def products_create(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke koloni.')
        if not _require_pedagang_onboarded(actor):
            return json_error(403, 'Onboarding Wajib Pedagang belum selesai — buka kursus /slides/6 dan lulus kuisnya.')
        body = read_json_body()
        name = str(body.get('name') or '').strip()
        if not name:
            return json_error(400, 'Nama produk wajib diisi.')
        price = _parse_num(body.get('price'), 0.0)
        if price < 0:
            price = 0.0
        env = service_env()
        koloni = _own_store(actor)
        if not koloni:
            return json_error(404, 'Koloni Anda tidak ditemukan.')
        sku_raw = str(body.get('sku') or '').strip()
        sku = sku_raw or f'TOKO-{actor["koloniCode"][:8].upper()}-{int(__import__("time").time() * 1000).to_bytes(6, "big").hex().upper()}'
        uom = str(body.get('uom') or 'PCS').strip()[:32] or 'PCS'
        category = str(body.get('category') or 'Produk Toko').strip()[:128] or 'Produk Toko'
        image_b64 = body.get('imageBase64') if isinstance(body.get('imageBase64'), str) else None
        # Usulan masuk kurasi ratu (namlah_catalog): submission pending -> task
        # kurasi dibuat otomatis per koloni; master produk dibuat saat ratu
        # menekan "Terbitkan Master". TIDAK publish langsung.
        sub_vals = {
            'x_name': name,
            'x_sku': sku,
            'x_price': price,
            'x_uom': uom,
            'x_category': category,
            'x_kind': 'koloni',
            'x_status': 'pending',
            'x_koloni_code': actor['koloniCode'],
            'x_store_partner_id': koloni.id,
            'x_submitted_by_partner_id': actor['partnerId'],
            'x_reviewed_by_partner_id': False,
            'x_sell_on_lokalmart': bool(body.get('sellOnLokalmart', True)),
            'x_notes': 'Usulan produk dari aplikasi UMKM LokalMart — menunggu validasi Ratu (Kurasi Katalog).',
        }
        if image_b64:
            sub_vals['x_image_1920'] = image_b64.split(',', 1)[1] if ',' in image_b64 else image_b64
        submission = env['x_namlah.product.submission'].create(sub_vals)
        return json_ok({'submissionId': submission.id, 'status': 'pending'})

    # ------------------------------- sell toggle
    @namlah_route('/api/umkm/products/<int:submission_id>/sell-toggle', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def sell_toggle(self, submission_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke koloni.')
        if not _require_pedagang_onboarded(actor):
            return json_error(403, 'Onboarding Wajib Pedagang belum selesai — buka kursus /slides/6 dan lulus kuisnya.')
        env = service_env()
        sub = env['x_namlah.product.submission'].search([('id', '=', submission_id), ('x_koloni_code', '=', actor['koloniCode'])], limit=1)
        if not sub:
            return json_error(404, 'Produk tidak ditemukan di toko Anda.')
        sub.write({'x_sell_on_lokalmart': not bool(sub.x_sell_on_lokalmart)})
        return json_ok({'submissionId': sub.id, 'sellOnLokalmart': bool(sub.x_sell_on_lokalmart)})

    # ------------------------------- partner options (manage)
    @namlah_route('/api/umkm/partners', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def partner_options(self, koloniCode=None, q=None):
        """Daftar partner toko/UMKM untuk dropdown manage (Ratu/admin)."""
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu / admin yang boleh melihat daftar partner toko.')
        koloni = str(koloniCode or request.httprequest.args.get('koloniCode') or '').strip().lower()
        if koloni == 'all':
            koloni = ''
        search = str(q or request.httprequest.args.get('q') or '').strip()
        if not is_admin(actor):
            own = (actor.get('koloniCode') or '').strip()
            if koloni and koloni != own:
                return json_error(403, 'Ratu hanya bisa melihat partner di koloninya sendiri.')
            koloni = own

        env = service_env()
        domain = [
            '|',
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_partner_kind', 'in', sorted(_STORE_PARTNER_KINDS)),
        ]
        if koloni:
            domain.append(('x_namlah_koloni_code', '=', koloni))
        if search:
            domain += ['|', '|',
                ('name', 'ilike', search),
                ('x_namlah_semut_id', 'ilike', search),
                ('phone', 'ilike', search),
            ]
        partners = env['res.partner'].search(domain, limit=100, order='name asc')
        items = []
        for partner in partners:
            kind = partner.x_namlah_partner_kind or ('koloni' if partner.x_namlah_is_koloni else '')
            items.append({
                'partnerId': partner.id,
                'name': partner.name or '',
                'semutId': partner.x_namlah_semut_id or '',
                'koloniCode': partner.x_namlah_koloni_code or '',
                'kind': kind,
            })
        return json_ok({'partners': items, 'total': len(items)})

    # ------------------------------- map points
    @namlah_route('/api/umkm/map-points', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def map_points(self, koloni=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke koloni.')
        koloni_param = (koloni or request.httprequest.args.get('koloni') or '').strip().lower()
        if koloni_param == 'all':
            koloni_code = None
        elif _KOLONI_CODE_RE.match(koloni_param):
            koloni_code = koloni_param
        else:
            koloni_code = actor['koloniCode']

        env = service_env()
        domain = [('x_namlah_is_koloni', '=', True), ('x_namlah_latitude', '!=', False), ('x_namlah_longitude', '!=', False)]
        if koloni_code:
            # subtree (koloni ini + anak-anaknya)
            codes = self._koloni_subtree(koloni_code)
            domain = [('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', 'in', list(codes)), ('x_namlah_latitude', '!=', False), ('x_namlah_longitude', '!=', False)]
        partners = env['res.partner'].search(domain, limit=60, order='name asc')

        # Gather submissions for those kolonis
        koloni_codes = list({p.x_namlah_koloni_code for p in partners if p.x_namlah_koloni_code})
        subs_by_koloni = {}
        if koloni_codes:
            subs = env['x_namlah.product.submission'].search([
                ('x_status', '=', 'published'),
                ('x_koloni_code', 'in', koloni_codes),
            ], limit=5000, order='id desc')
            for sub in subs:
                subs_by_koloni.setdefault(sub.x_koloni_code, []).append(sub)

        product_ids = list({s.x_product_id.id for lst in subs_by_koloni.values() for s in lst if s.x_product_id})
        product_images = {}
        if product_ids:
            prods = env['product.product'].search([('id', 'in', product_ids)], limit=len(product_ids))
            for p in prods:
                img = _partner_image(p)
                if img:
                    product_images[p.id] = img

        points = []
        for p in partners:
            code = p.x_namlah_koloni_code or ''
            products = []
            for sub in (subs_by_koloni.get(code, []) or [])[:30]:
                product_id = sub.x_product_id.id if sub.x_product_id else None
                img = (product_images.get(product_id) if product_id else None) or _sub_image(sub)
                products.append({
                    'submissionId': sub.id,
                    'name': sub.x_name or '',
                    'price': sub.x_price or 0.0,
                    'uom': sub.x_uom or 'PCS',
                    'sellOnLokalmart': bool(sub.x_sell_on_lokalmart),
                    'image': img,
                })
            image = _partner_image(p)
            points.append({
                'partnerId': p.id,
                'koloniCode': code,
                'roleKind': p.x_namlah_partner_kind or '',
                'name': p.name or '',
                'phone': p.phone or '',
                'street': p.street or '',
                'openHours': p.x_namlah_open_hours or '',
                'storeDescription': p.x_namlah_store_description or '',
                'latitude': p.x_namlah_latitude if p.x_namlah_latitude else None,
                'longitude': p.x_namlah_longitude if p.x_namlah_longitude else None,
                'image': image,
                'products': products,
            })
        return json_ok({'koloniCode': koloni_code or 'all', 'count': len(points), 'points': points})

    @staticmethod
    def _koloni_subtree(root):
        env = service_env()
        visited = {root}
        queue = [root]
        while queue:
            current = queue.pop(0)
            params = env['ir.config_parameter'].sudo().search([('key', 'like', 'namlah.koloni.parent.%'), ('value', '=', current)], limit=50)
            for param in params:
                child = (param.key or '').replace('namlah.koloni.parent.', '', 1).strip()
                if child and child not in visited:
                    visited.add(child)
                    queue.append(child)
        return visited
