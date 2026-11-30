import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)

MEGA_CODE = 'mega_lokalkaryabakti'
BASIS_KOLONI = [MEGA_CODE, 'koloni_mitramart']
KIND_LABELS = {'survey': 'Survey', 'umkm': 'UMKM', 'koloni': 'Koloni'}


def _format_rupiah(amount):
    try:
        value = int(round(float(amount or 0)))
    except (TypeError, ValueError):
        value = 0
    return 'Rp ' + format(value, ',').replace(',', '.')


class NamlahPortalMember(http.Controller):

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _actor(self):
        user = request.env.user
        partner = user.partner_id
        memberships = request.env['x_namlah.membership'].sudo().search(
            [('x_user_id', '=', user.id), ('x_status', '=', 'active')], order='id desc',
        )
        membership = memberships[:1]
        koloni_code = (
            user.x_namlah_active_koloni_code
            or (membership.x_koloni_code if membership else '')
            or partner.x_namlah_koloni_code
            or ''
        ).strip()
        return {
            'uid': user.id,
            'name': partner.name or 'Semut',
            'semut_id': partner.x_namlah_semut_id or partner.ref or '',
            'koloni_code': koloni_code,
        }

    def _catalog_domain(self, koloni_code):
        codes = [c for c in (koloni_code, *BASIS_KOLONI) if c]
        return [
            ('x_status', '=', 'published'),
            ('x_sell_on_lokalmart', '=', True),
            ('x_koloni_code', 'in', list(dict.fromkeys(codes))),
        ]

    def _filter_query(self, subs, q):
        q = (q or '').strip().lower()
        if not q:
            return subs

        def _match(sub):
            haystack = ' '.join(str(v or '') for v in (
                sub.x_name, sub.x_sku, sub.x_barcode, sub.x_category,
            )).lower()
            return q in haystack

        return subs.filtered(_match)

    def _payload(self, sub):
        return {
            'id': sub.id,
            'name': sub.x_name or f'Produk #{sub.id}',
            'sku': sub.x_sku or '',
            'category': sub.x_category or 'Produk Koloni',
            'price': sub.x_price or 0,
            'price_label': _format_rupiah(sub.x_price or 0),
            'uom': sub.x_uom or 'Unit',
            'kind': KIND_LABELS.get(sub.x_kind or 'koloni', 'Koloni'),
            'store': sub.x_store_partner_id.name if sub.x_store_partner_id else '',
            'notes': sub.x_notes or '',
            'via_mega': sub.x_koloni_code == MEGA_CODE,
            'image_url': f'/web/image/x_namlah.product.submission/{sub.id}/x_image_1920?unique={int(sub.write_date.timestamp()) if sub.write_date else 0}',
            'has_image': bool(sub.x_image_1920),
        }

    # ------------------------------------------------------------------
    # Halaman Peta — koloni & toko UMKM
    # ------------------------------------------------------------------
    @http.route('/namlah/peta', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def peta(self, **kwargs):
        import json as _json
        actor = self._actor()
        partners = request.env['res.partner'].sudo().search([
            ('active', '=', True),
            ('x_namlah_latitude', '!=', False),
            ('x_namlah_longitude', '!=', False),
            '|',
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_partner_kind', '=', 'umkm'),
        ], limit=200)
        markers = []
        for partner in partners:
            kind = 'koloni' if partner.x_namlah_is_koloni else 'umkm'
            markers.append({
                'name': partner.name or 'Toko',
                'lat': float(partner.x_namlah_latitude),
                'lng': float(partner.x_namlah_longitude),
                'kind': 'Koloni' if kind == 'koloni' else 'UMKM',
                'kindKey': kind,
            })
        return request.render('namlah_portal_member.peta_page', {
            'page_name': 'namlah_peta',
            'actor': actor,
            'markers_json': _json.dumps(markers, ensure_ascii=False),
            'marker_count': len(markers),
            'center': markers[0] if markers else {'lat': -8.17, 'lng': 113.70},
        })

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------
    @http.route('/namlah/katalog', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def katalog(self, q=None, **kwargs):
        actor = self._actor()
        query = (q or '').strip()
        subs = request.env['x_namlah.product.submission'].sudo().search(
            self._catalog_domain(actor['koloni_code']), order='id desc', limit=200,
        )
        subs = self._filter_query(subs, query)
        products = [self._payload(sub) for sub in subs]
        cart_count = int(sum(float(i.get('qty') or 0) for i in (request.session.get('namlah_cart') or [])))
        return request.render('namlah_portal_member.katalog_home', {
            'page_name': 'namlah_katalog',
            'actor': actor,
            'products': products,
            'query': query,
            'total': len(products),
            'cart_count': cart_count,
        })

    @http.route('/namlah/katalog/<int:submission_id>', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def katalog_detail(self, submission_id, **kwargs):
        actor = self._actor()
        sub = request.env['x_namlah.product.submission'].sudo().search([
            ('id', '=', submission_id),
            *self._catalog_domain(actor['koloni_code']),
        ], limit=1)
        cart_count = int(sum(float(i.get('qty') or 0) for i in (request.session.get('namlah_cart') or [])))
        if not sub:
            return request.render('namlah_portal_member.katalog_detail', {
                'page_name': 'namlah_katalog',
                'actor': actor,
                'product': None,
                'error': 'Produk tidak ditemukan atau belum terbit.',
                'cart_count': cart_count,
            }, status=404)
        product = self._payload(sub)
        product['product_id'] = sub.x_product_id.id if sub.x_product_id else None
        return request.render('namlah_portal_member.katalog_detail', {
            'page_name': 'namlah_katalog',
            'actor': actor,
            'product': product,
            'error': '',
            'cart_count': cart_count,
        })
