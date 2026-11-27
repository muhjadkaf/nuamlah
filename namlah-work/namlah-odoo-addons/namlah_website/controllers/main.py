"""/katalog — etalase publik produk koloni terbit Namlah.

Hanya menampilkan produk yang sudah lolos kurasi (Ratu Koloni):
x_namlah.product.submission dengan x_status='published' & x_sell_on_lokalmart.
"""
import base64
import json
import logging
import re

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)

_PUBLISHED = [('x_status', '=', 'published'), ('x_sell_on_lokalmart', '=', True)]


def _fmt_rupiah(value):
    try:
        return 'Rp ' + format(int(float(value or 0)), ',d').replace(',', '.')
    except (TypeError, ValueError):
        return 'Rp 0'


def _image_uri(submission):
    if not submission.x_image_1920:
        return ''
    raw = submission.x_image_1920
    if isinstance(raw, bytes):
        encoded = base64.b64encode(raw).decode('ascii')
    else:
        encoded = str(raw)
    return f'data:image/jpeg;base64,{encoded}'


class NamlahKatalog(http.Controller):

    @http.route('/katalog', type='http', auth='public', website=True, sitemap=True)
    def katalog(self, q='', **kwargs):
        q = (q or '').strip()
        env = request.env(user=2, su=True)
        domain = list(_PUBLISHED)
        submissions = env['x_namlah.product.submission'].search(domain, order='id desc', limit=60)
        if q and len(q) >= 2:
            ql = q.lower()
            submissions = submissions.filtered(
                lambda s: any(ql in str(v or '').lower() for v in (s.x_name, s.x_barcode, s.x_sku, s.x_category))
            )

        total_published = env['x_namlah.product.submission'].search_count(domain)
        koloni_count = len({s.x_koloni_code for s in submissions if s.x_koloni_code})

        cards = []
        for s in submissions:
            cards.append({
                'id': s.id,
                'name': s.x_name or 'Produk',
                'category': s.x_category or 'Produk Koloni',
                'koloni': (s.x_koloni_code or '').replace('koloni_', 'Koloni ').title(),
                'price': _fmt_rupiah(s.x_price),
                'image': _image_uri(s),
                'store': s.x_store_partner_id.name if s.x_store_partner_id else '',
            })

        return request.render('namlah_website.katalog_page', {
            'q': q,
            'cards': cards,
            'total_published': total_published,
            'shown_koloni': koloni_count,
            'page_name': 'katalog',
        })


class NamlahGuestCall(http.Controller):

    @http.route('/call/<string:slug>', type='http', auth='public', website=True,
                sitemap=False, methods=['GET'])
    def guest_call(self, slug, inv='', **kwargs):
        """Halaman panggilan untuk orang tanpa akun Namlah (via undangan)."""
        slug = (slug or '').lower()
        valid = bool(re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', slug))
        invite = (inv or '').strip()
        call_title = 'Panggilan Namlah'
        if invite:
            try:
                parts = invite.split('.')
                if len(parts) == 3:
                    payload = parts[1] + '=' * (-len(parts[1]) % 4)
                    claims = json.loads(base64.urlsafe_b64decode(payload.encode()).decode('utf-8'))
                    src = claims.get('source') or {}
                    title = (src.get('title') or '').strip()
                    if title:
                        call_title = title
            except Exception:
                pass
        return request.render('namlah_website.call_page', {
            'slug': slug,
            'room': ('namlah-' + slug) if valid else '',
            'invite': invite,
            'valid': valid,
            'call_title': call_title,
            'page_name': 'call',
        })
