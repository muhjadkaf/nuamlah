import logging
from datetime import datetime

from odoo import http
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import (
    PEDAGANG_COURSE_NAME,
    course_completed,
    service_env,
)

_logger = logging.getLogger(__name__)

KIND_LABELS = {'survey': 'Survey', 'umkm': 'UMKM', 'koloni': 'Koloni'}
STATUS_LABELS = {'pending': 'Menunggu Ratu', 'published': 'Terbit', 'rejected': 'Ditolak'}


def _format_rupiah(amount):
    try:
        value = int(round(float(amount or 0)))
        return 'Rp ' + format(value, ',').replace(',', '.')
    except (TypeError, ValueError):
        return 'Rp 0'


def _actor_portal():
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
    koloni_name = koloni_code
    if koloni_code:
        koloni = request.env['res.partner'].sudo().search(
            [('x_namlah_koloni_code', '=', koloni_code), ('x_namlah_is_koloni', '=', True)], limit=1,
        )
        if koloni:
            koloni_name = koloni.name
    roles = []
    for row in memberships:
        if row.x_role_code and row.x_role_code not in roles:
            roles.append(row.x_role_code)
    if not roles and partner.x_namlah_role_code:
        roles = [partner.x_namlah_role_code]
    is_umkm_base = any(r in ('umkm', 'ratu', 'admin') for r in roles)
    can_write = is_umkm_base and (
        any(r in ('ratu', 'admin') for r in roles)
        or course_completed(partner.id, PEDAGANG_COURSE_NAME)
    )
    partner_id = partner.id
    return {
        'uid': user.id,
        'partner_id': partner_id,
        'name': partner.name or 'Semut',
        'semut_id': partner.x_namlah_semut_id or partner.ref or '',
        'koloni_code': koloni_code,
        'koloni_name': koloni_name or koloni_code or 'Toko Koloni',
        'roles': [r.lower() for r in roles],
        'is_umkm': any(r == 'umkm' for r in roles),
        'can_write': can_write,
    }


class NamlahPortalUmkm(http.Controller):

    # ------------------------------- helpers
    def _store(self, koloni_code):
        env = service_env()
        return env['res.partner'].search([
            ('x_namlah_koloni_code', '=', koloni_code),
            ('x_namlah_is_koloni', '=', True),
        ], limit=1)

    def _submissions(self, koloni_code):
        env = service_env()
        return env['x_namlah.product.submission'].search([
            ('x_koloni_code', '=', koloni_code),
        ], order='id desc')

    def _ctx(self, actor, page_name, message=None, style=None, **extra):
        orders = self._submissions(actor['koloni_code']) if actor['koloni_code'] else []
        summary = {
            'total': len(orders),
            'published': len([o for o in orders if o.x_status == 'published']),
            'pending': len([o for o in orders if o.x_status == 'pending']),
            'sell_on': len([o for o in orders if o.x_sell_on_lokalmart]),
        }
        rows = []
        for sub in orders[:20]:
            rows.append({
                'id': sub.id,
                'name': sub.x_name or f'Produk #{sub.id}',
                'sku': sub.x_sku or '',
                'category': sub.x_category or 'Produk Koloni',
                'price_label': _format_rupiah(sub.x_price or 0),
                'status': sub.x_status or 'pending',
                'status_label': STATUS_LABELS.get(sub.x_status or 'pending', 'Menunggu'),
                'kind': KIND_LABELS.get(sub.x_kind or 'koloni', 'Koloni'),
                'sell_on_lokalmart': bool(sub.x_sell_on_lokalmart),
                'image_url': f'/web/image/x_namlah.product.submission/{sub.id}/x_image_1920?unique={int(sub.write_date.timestamp()) if sub.write_date else 0}',
            })
        ctx = {
            'page_name': page_name,
            'actor': actor,
            'summary': summary,
            'products': rows,
            'message': message or '',
            'message_style': 'ok' if (style or 'ok') == 'ok' else 'err',
        }
        ctx.update(extra)
        return ctx

    def _guard_write(self, actor):
        if not (actor.get('is_umkm') or any(r in ('ratu', 'admin') for r in actor.get('roles', []))):
            return False, 'Halaman ini untuk Pedagang UMKM / Ratu / Admin koloni.'
        if not actor.get('can_write'):
            return False, 'Onboarding Wajib Pedagang belum selesai. Buka /slides/6, selesaikan materi dan lulus kuis — lalu kembali ke halaman ini.'
        return True, None

    # ------------------------------- dashboard
    @http.route('/namlah/toko', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def toko_home(self, msg=None, style=None, **kwargs):
        actor = _actor_portal()
        if not actor['koloni_code']:
            return request.render('namlah_portal_umkm.toko_no_koloni', {
                'page_name': 'namlah_toko_no_koloni',
                'actor': actor,
            })
        store = self._store(actor['koloni_code'])
        return request.render('namlah_portal_umkm.toko_home', {
            **self._ctx(actor, 'namlah_toko', message=msg, style=style),
            'store': {
                'name': store.name if store else actor['koloni_name'],
                'phone': (store.phone or '') if store else '',
                'street': (store.street or '') if store else '',
                'image_url': f"/web/image/res.partner/{store.id}/image_1920" if store else '',
            } if store else {},
        })

    # ------------------------------- profile
    @http.route('/namlah/toko/profil', type='http', auth='user', website=True, sitemap=False, methods=['GET', 'POST'])
    def toko_profile(self, msg=None, style=None, **kwargs):
        actor = _actor_portal()
        allowed, reason = self._guard_write(actor)
        if not allowed:
            return request.redirect('/namlah/toko')
        if request.httprequest.method == 'POST':
            allowed, reason = self._guard_write(actor)
            if not allowed:
                return request.redirect('/namlah/toko')
            store = self._store(actor['koloni_code'])
            if not store:
                return request.render('namlah_portal_umkm.toko_profil', {
                    'page_name': 'namlah_toko_profil',
                    'actor': actor,
                    'store': {},
                    'message': 'Toko koloni belum ditemukan. Hubungi PIC Wilayah.',
                    'message_style': 'err',
                })
            name = (request.params.get('name') or '').strip()[:80]
            phone = ''.join(c for c in (request.params.get('phone') or '') if c.isdigit() or c in '+()-').strip()[:32]
            street = (request.params.get('street') or '').strip()[:255]
            latitude = request.params.get('latitude') or ''
            longitude = request.params.get('longitude') or ''
            vals = {}
            if name:
                vals['name'] = name
            if phone:
                vals['phone'] = phone
            if street:
                vals['street'] = street
            try:
                vals['x_namlah_latitude'] = float(latitude)
                vals['x_namlah_longitude'] = float(longitude)
            except (TypeError, ValueError):
                pass
            if vals:
                store.sudo().write(vals)
            return request.redirect('/namlah/toko?msg=Profil+toko+tersimpan&style=ok')
        store = self._store(actor['koloni_code'])
        return request.render('namlah_portal_umkm.toko_profil', {
            'page_name': 'namlah_toko_profil',
            'actor': actor,
            'store': {
                'name': store.name if store else '',
                'phone': store.phone if store else '',
                'street': store.street if store else '',
                'latitude': store.x_namlah_latitude or '',
                'longitude': store.x_namlah_longitude or '',
            } if store else {},
            'message': msg or '',
            'message_style': 'ok' if (style or 'ok') == 'ok' else 'err',
        })

    # ------------------------------- produk tambah
    @http.route('/namlah/toko/tambah', type='http', auth='user', website=True, sitemap=False, methods=['GET', 'POST'])
    def toko_tambah(self, msg=None, style=None, **kwargs):
        actor = _actor_portal()
        allowed, reason = self._guard_write(actor)
        if not allowed:
            return request.render('namlah_portal_umkm.toko_ditolak', {
                'page_name': 'namlah_toko_ditolak',
                'actor': actor,
                'reason': reason,
            }, status=403)
        if request.httprequest.method == 'POST':
            allowed, reason = self._guard_write(actor)
            if not allowed:
                return request.redirect('/namlah/toko')
            name = (request.params.get('name') or '').strip()[:120]
            price = request.params.get('price') or '0'
            category = (request.params.get('category') or 'Produk Toko').strip()[:128]
            notes = (request.params.get('notes') or '').strip()[:2000]
            try:
                price = float(str(price).replace(',', '.'))
            except ValueError:
                price = 0.0
            if not name:
                return request.redirect('/namlah/toko/tambah?msg=Nama+produk+wajib+diisi&style=err')
            env = service_env()
            sku = f'TOKO-{actor["koloni_code"][:8].upper()}-{int(datetime.utcnow().timestamp()) % 1000000}'
            env['x_namlah.product.submission'].create({
                'x_name': name,
                'x_sku': sku,
                'x_price': price,
                'x_uom': 'PCS',
                'x_category': category,
                'x_notes': notes,
                'x_kind': 'umkm',
                'x_status': 'pending',
                'x_koloni_code': actor['koloni_code'],
                'x_store_partner_id': self._store(actor['koloni_code']).id if self._store(actor['koloni_code']) else False,
                'x_submitted_by_partner_id': actor['partner_id'],
            })
            return request.redirect('/namlah/toko?msg=Produk+dikirim+ke+Ratu+untuk+kurasi&style=ok')
        return request.render('namlah_portal_umkm.toko_tambah', {
            'page_name': 'namlah_toko_tambah',
            'actor': actor,
            'message': msg or '',
            'message_style': 'ok' if (style or 'ok') == 'ok' else 'err',
        })

    # ------------------------------- sell toggle
    @http.route('/namlah/toko/sell-toggle/<int:submission_id>', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def toko_sell_toggle(self, submission_id, **kwargs):
        actor = _actor_portal()
        allowed, reason = self._guard_write(actor)
        if not allowed:
            return request.redirect('/namlah/toko')
        env = service_env()
        sub = env['x_namlah.product.submission'].search([
            ('id', '=', submission_id),
            ('x_koloni_code', '=', actor['koloni_code']),
        ], limit=1)
        if not sub:
            return request.redirect('/namlah/toko?msg=Produk+tidak+ditemukan&style=err')
        sub.write({'x_sell_on_lokalmart': not bool(sub.x_sell_on_lokalmart)})
        return request.redirect('/namlah/toko?msg=Status+jual+diubah&style=ok')
