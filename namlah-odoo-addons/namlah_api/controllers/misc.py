"""Sisanya: buyers, compare, cs, forum/spaces, account/profile, avatar,
transport/service, projects/from-template."""
import base64
import logging
import re

from odoo import fields, http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    ROLE_COURSE_MAP, TEMPLATE_SEMUT, decide_membership, ensure_namlah_employee,
    get_actor, is_central_actor, is_ratu_or_admin, json_error, json_ok, read_json_body,
    request_membership, require_api_session, service_env,
)
from .forum_helpers import get_forum, get_koloni_tag, koloni_post_domain, post_payload

def _to_base64(value):
    raw = getattr(value, 'content', value)
    if isinstance(raw, memoryview):
        raw = raw.tobytes()
    try:
        return base64.b64encode(raw).decode('ascii')
    except Exception:
        return None

_logger = logging.getLogger(__name__)
MEGA_CODE = 'mega_lokalkaryabakti'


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


class NamlahMisc(http.Controller):
    # -------------------------------------------- buyers
    @namlah_route('/api/buyers', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def buyers_list(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        # ADR-002 D2: buyer bukan identitas Semut. Scope memakai koloni aktor
        # (dari sesi), bukan Semut-ID aktor yang ditiru ke partner buyer.
        partners = env['res.partner'].search([
            ('x_namlah_koloni_code', '=', actor['koloniCode']),
            ('x_namlah_partner_kind', '=', 'buyer'),
            ('active', '=', True),
        ], limit=500, order='name asc')
        buyers = [{
            'id': p.id,
            'name': p.name or '',
            'phone': p.phone or (p.mobile if 'mobile' in p._fields else '') or '',
            'address': p.street or '',
        } for p in partners]
        return json_ok({'buyers': buyers})

    @namlah_route('/api/buyers', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def buyers_create(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        name = str(body.get('name') or '').strip()
        if not name:
            return json_error(400, 'Nama pembeli wajib diisi.')
        env = service_env()
        koloni = env['res.partner'].search([('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', actor['koloniCode'])], limit=1)
        # ADR-002 D2: buyer adalah kontak lokal, bukan actor/Semut dan bukan
        # role istimewa. Tidak ada Semut-ID aktor maupun role kasir di sini.
        partner = env['res.partner'].create({
            'name': name,
            'parent_id': koloni.id if koloni else False,
            'type': 'delivery',
            'phone': str(body.get('phone') or '').strip() or False,
            'street': str(body.get('address') or '').strip() or False,
            'x_namlah_semut_id': False,
            'x_namlah_koloni_code': actor['koloniCode'],
            'x_namlah_role_code': False,
            'x_namlah_partner_kind': 'buyer',
        })
        return json_ok({
            'buyer': {
                'id': partner.id,
                'name': partner.name or '',
                'phone': partner.phone or '',
                'address': partner.street or '',
            },
        }, status=201)

    @namlah_route('/api/buyers/<int:buyer_id>', type='http', auth='none', methods=['PUT', 'PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def buyers_update(self, buyer_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        env = service_env()
        # Buyer tidak punya Semut-ID aktor; scope memakai koloni dari sesi.
        partner = env['res.partner'].search([
            ('id', '=', buyer_id),
            ('x_namlah_koloni_code', '=', actor['koloniCode']),
            ('x_namlah_partner_kind', '=', 'buyer'),
        ], limit=1)
        if not partner:
            return json_error(404, 'Pembeli tidak ditemukan atau bukan milik akun agen ini.')
        vals = {}
        if 'name' in body:
            name = str(body['name'] or '').strip()
            if not name:
                return json_error(400, 'Nama pembeli wajib diisi.')
            vals['name'] = name
        if 'phone' in body:
            vals['phone'] = str(body['phone'] or '').strip() or False
        if 'address' in body:
            vals['street'] = str(body['address'] or '').strip() or False
        if vals:
            partner.write(vals)
        return json_ok({
            'buyer': {
                'id': partner.id,
                'name': partner.name or '',
                'phone': partner.phone or (partner.mobile if 'mobile' in partner._fields else '') or '',
                'address': partner.street or '',
            },
        })

    @namlah_route('/api/buyers/<int:buyer_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['member'], scope=['koloni'])
    def buyers_delete(self, buyer_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        # Buyer tidak punya Semut-ID aktor; scope memakai koloni dari sesi.
        partner = env['res.partner'].search([
            ('id', '=', buyer_id),
            ('x_namlah_koloni_code', '=', actor['koloniCode']),
            ('x_namlah_partner_kind', '=', 'buyer'),
        ], limit=1)
        if not partner:
            return json_error(404, 'Pembeli tidak ditemukan atau bukan milik akun agen ini.')
        partner.write({'active': False})
        return json_ok({})

    # -------------------------------------------- compare
    @namlah_route('/api/compare/product/<int:product_id>', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def compare_product(self, product_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        products = env['product.product'].search([('active', '=', True)], limit=12, order='list_price asc')
        similar = [p for p in products if p.id != product_id][:6]
        result = []
        for p in similar:
            result.append({
                'id': p.id,
                'name': p.name or '',
                'defaultCode': p.default_code or '',
                'listPrice': p.list_price or 0.0,
                'uom': p.uom_id.name if p.uom_id else '',
                'image': _to_base64(p.image_1920) if p.image_1920 else None,
            })
        return json_ok({'id': product_id, 'products': result})

    # -------------------------------------------- cs contacts
    @namlah_route('/api/cs/contacts', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def cs_contacts(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Silakan login dulu.')
        env = service_env()
        memberships = env['x_namlah.membership'].search([('x_role_code', 'in', ['ratu', 'admin']), ('x_status', '=', 'active')], limit=2000)
        seen = set()
        items = []
        for m in memberships:
            pid = m.x_partner_id.id if m.x_partner_id else 0
            if not pid or pid in seen:
                continue
            seen.add(pid)
            p = m.x_partner_id
            k = m.x_koloni_partner_id
            items.append({
                'partnerId': p.id,
                'name': p.name or '',
                'semutId': p.x_namlah_semut_id or '',
                'roleCode': (m.x_role_code or 'ratu').lower(),
                'koloniCode': (p.x_namlah_koloni_code or k.x_namlah_koloni_code or '') if p else '',
                'koloniName': k.name if k else 'Koloni',
                'kind': 'ratu',
            })
        items.sort(key=lambda c: (0 if c['koloniCode'] == actor['koloniCode'] else 1, str(c['koloniName']).lower(), str(c['name']).lower()))
        return json_ok({'total': len(items), 'contacts': items})

    # -------------------------------------------- forum posts (native website_forum)
    @namlah_route('/api/forum/posts', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def forum_posts_list(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        koloni = actor.get('koloniCode') or ''
        args = request.httprequest.args
        parent_raw = args.get('parentId')
        space_raw = args.get('forumId')
        koloni_param = (args.get('koloniCode') or koloni or '').strip()
        try:
            parent_id = int(parent_raw) if parent_raw not in (None, '') else None
        except (TypeError, ValueError):
            parent_id = None
        try:
            space_id = int(space_raw) if space_raw not in (None, '') else None
        except (TypeError, ValueError):
            space_id = None

        env = service_env()
        central = is_central_actor(actor, env=env)
        forum_id = get_forum(env)
        tag_domain = [] if central else koloni_post_domain(env, koloni_param)
        domain = [('forum_id', '=', space_id)] if space_id else [('forum_id', '=', forum_id)]
        domain += tag_domain
        domain += [('state', '=', 'active')]
        if parent_id is not None:
            domain.append(('parent_id', '=', parent_id))
        else:
            domain.append(('parent_id', '=', False))

        rows = env['forum.post'].search(domain, limit=50, order='create_date asc')
        if parent_id is None:
            rows = rows.sorted(key=lambda p: -p.create_date.timestamp())

        posts = [post_payload(row, koloni_param) for row in rows]
        return json_ok({'koloniCode': koloni_param, 'posts': posts, 'centralAccess': central})

    @namlah_route('/api/forum/posts', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def forum_posts_create(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body() or {}
        koloni = str(body.get('koloniCode') or actor.get('koloniCode') or '').strip()
        text = str(body.get('body') or body.get('message') or '').strip()
        title = str(body.get('title') or '').strip()[:200]
        try:
            space_id = int(body.get('forumId') or 0)
        except (TypeError, ValueError):
            space_id = 0
        try:
            parent_id = int(body.get('parentId') or 0)
        except (TypeError, ValueError):
            parent_id = 0
        if not text:
            return json_error(400, 'Isi post wajib diisi.')
        if len(text) > 4000:
            return json_error(400, 'Isi post maksimal 4000 karakter.')
        if not title:
            title = text[:72]

        env = service_env()
        central = is_central_actor(actor, env=env)
        forum_id = get_forum(env)
        tag_id = get_koloni_tag(env, koloni) if koloni else None
        if not central and not koloni:
            return json_error(400, 'koloniCode wajib diisi.')
        target_space = space_id if space_id else forum_id

        values = {
            'name': title,
            'content': text,
            'forum_id': target_space,
            'tag_ids': [(6, 0, [tag_id])] if tag_id else [(5, 0, 0)],
            'state': 'active',
        }
        if parent_id:
            parent = env['forum.post'].browse(parent_id)
            if not parent.exists():
                return json_error(404, 'Post induk tidak ditemukan.')
            parent_tag_ids = parent.tag_ids.ids
            if tag_id and tag_id not in parent_tag_ids:
                values['tag_ids'] = [(6, 0, list(set(parent_tag_ids) | {tag_id}))]
            values['parent_id'] = parent.id

        created = env['forum.post'].create(values)
        return json_ok({'ok': True, 'post': post_payload(created, koloni)}, status=201)

    # -------------------------------------------- forum spaces (native single space bound to koloni tag)
    @namlah_route('/api/forum/spaces', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def forum_spaces(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        koloni = actor.get('koloniCode') or ''
        central = is_central_actor(actor, env=env)
        forum_id = get_forum(env)
        tag_domain = [] if central else koloni_post_domain(env, koloni)
        base_domain = tag_domain + [('forum_id', '=', forum_id)]
        total = env['forum.post'].search_count(base_domain + [('state', '=', 'active'), ('parent_id', '=', False)])
        latest = env['forum.post'].search(base_domain + [('state', '=', 'active'), ('parent_id', '=', False)], limit=1, order='create_date desc')
        forum = env['forum.forum'].browse(forum_id)
        return json_ok({'spaces': [{
            'id': forum.id,
            'name': forum.name or 'Namlah Forum',
            'description': forum.description or '',
            'sequence': forum.sequence or 15,
            'postCount': total,
            'latestTitle': (latest.name if latest else '') or '',
            'latestAt': latest.create_date.strftime('%Y-%m-%d %H:%M:%S') if latest and latest.create_date else '',
        }]})

    # -------------------------------------------- account profile
    @namlah_route('/api/account/profile', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def profile_get(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        partner = env['res.partner'].browse(actor['partnerId'])
        image = _to_base64(partner.image_128) if partner.image_128 else None
        return json_ok({
            'profile': {
                'semutId': partner.x_namlah_semut_id or actor['semutId'],
                'displayName': partner.name or '',
                'namaSapaan': partner.x_namlah_nama_sapaan or '',
                'phone': partner.phone or '',
                'koloniCode': partner.x_namlah_koloni_code or actor['koloniCode'],
                'image': f'data:image/png;base64,{image}' if image else None,
            },
        })

    @namlah_route('/api/account/profile', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def profile_update(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        env = service_env()
        partner = env['res.partner'].browse(actor['partnerId'])
        vals = {}
        if 'displayName' in body:
            name = str(body['displayName'] or '').strip()
            if len(name) < 2 or len(name) > 80:
                return json_error(400, 'Nama tampilan 2–80 karakter.')
            vals['name'] = name
        if 'namaSapaan' in body:
            s = str(body['namaSapaan'] or '').strip()
            if len(s) > 80:
                return json_error(400, 'Nama sapaan maksimal 80 karakter.')
            vals['x_namlah_nama_sapaan'] = s or False
        if 'phone' in body:
            phone = str(body['phone'] or '').strip()
            digits = ''.join(ch for ch in phone if ch.isdigit())
            if len(digits) < 8 or len(digits) > 16:
                return json_error(400, 'Telepon tidak valid (minimal 8 digit).')
            vals['phone'] = phone
        img = str(body.get('image') or '').strip()
        if img:
            raw = img.split(',', 1)[1] if ',' in img else img
            vals['image_1920'] = raw
        if vals:
            partner.write(vals)
        return json_ok({'saved': list(vals.keys())})

    # -------------------------------------------- avatar
    @namlah_route('/api/auth/avatar', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def avatar(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak terhubung ke partner LokalMart.')
        env = service_env()
        partner = env['res.partner'].browse(actor['partnerId'])
        for name in ('image_512', 'image_256', 'image_128', 'image_1920'):
            if getattr(partner, name, None):
                return json_ok({'image': _to_base64(getattr(partner, name)), 'mime': 'image/png', 'partnerId': actor['partnerId']})
        return json_ok({'image': None, 'partnerId': actor['partnerId']})

    # -------------------------------------------- transport service
    @namlah_route('/api/transport/service', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def transport_service(self):
        body = read_json_body()
        semut_id = str(body.get('semutId') or '').strip()
        portal_login = str(body.get('portalLogin') or '').strip()
        pin = str(body.get('pin') or '').strip()
        koloni_code = str(body.get('koloniCode') or '').strip()
        route_code = str(body.get('routeCode') or '').strip().upper()
        try:
            active = bool(body.get('active'))
        except Exception:
            active = False
        lat = body.get('latitude')
        lng = body.get('longitude')
        if not semut_id or len(pin) < 4 or not koloni_code:
            return json_error(400, 'semutId, PIN portal, dan koloniCode wajib diisi.')

        # verify PIN via auth-like check
        from .auth import _resolve_identifier, _pin_authenticate
        user = _resolve_identifier(semut_id)
        if not user or not _pin_authenticate(user, pin):
            return json_error(401, 'PIN salah atau akun tidak ditemukan.')
        partner = service_env()['res.partner'].browse(user.partner_id.id) if user.partner_id else None
        if not partner:
            return json_error(404, 'Partner tidak ditemukan.')
        # ADR-002 D3: endpoint ini hanya menulis rute/lokasi. Mirror
        # `angkutan` berasal dari hr.employee + membership aktif; pengajuan
        # role angkutan wajib lewat request_semut/approval namlah_membership,
        # bukan write langsung ke partner.
        vals = {
            'x_namlah_semut_id': semut_id,
            'x_namlah_transport_route': route_code or False,
            'x_namlah_transport_active': active,
            'x_namlah_location_source': 'namlah-superapp-angkutan',
        }
        if lat is not None:
            try:
                vals['x_namlah_latitude'] = float(lat)
            except Exception:
                pass
        if lng is not None:
            try:
                vals['x_namlah_longitude'] = float(lng)
            except Exception:
                pass
        partner.write(vals)
        return json_ok({'ok': True, 'transportRoute': route_code or None, 'transportActive': active})

    # -------------------------------------------- store profile (alias umkm/store)
    @namlah_route('/api/store/profile', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def store_profile_get(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        partner = env['res.partner'].browse(actor['partnerId'])
        import base64
        raw = getattr(partner, 'image_128', None)
        image = f"data:image/png;base64,{base64.b64encode(raw.content if hasattr(raw, 'content') else raw).decode('ascii')}" if raw else None
        return json_ok({
            'profile': {
                'id': partner.id,
                'name': partner.name or '',
                'phone': partner.phone or '',
                'email': partner.email or '',
                'street': partner.street or '',
                'street2': partner.street2 or '',
                'city': partner.city or '',
                'zip': getattr(partner, 'zip', '') or '',
                'website': partner.website or '',
                'image': image,
                'latitude': partner.x_namlah_latitude if isinstance(partner.x_namlah_latitude, (int, float)) else None,
                'longitude': partner.x_namlah_longitude if isinstance(partner.x_namlah_longitude, (int, float)) else None,
            },
        })

    @namlah_route('/api/store/profile', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def store_profile_patch(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if (actor.get('roleCode') or '').lower() not in ('umkm', 'admin', 'ratu', 'member'):
            return json_error(403, 'Menu Toko hanya untuk role UMKM.')
        body = read_json_body()
        env = service_env()
        partner = env['res.partner'].browse(actor['partnerId'])
        vals = {}
        if 'name' in body:
            name = str(body['name'] or '').strip()[:90]
            if len(name) < 2:
                return json_error(400, 'Nama toko terlalu pendek.')
            vals['name'] = name
        if 'phone' in body:
            vals['phone'] = str(body['phone'] or '').strip()[:40] or False
        if 'street' in body:
            vals['street'] = str(body['street'] or '').strip()[:180] or False
        if 'street2' in body:
            vals['street2'] = str(body['street2'] or '').strip()[:120] or False
        if 'city' in body:
            vals['city'] = str(body['city'] or '').strip()[:80] or False
        if 'zip' in body:
            vals['zip'] = str(body['zip'] or '').strip()[:16] or False
        if 'website' in body:
            website = str(body['website'] or '').strip()[:200]
            if website and not (website.lower().startswith('http://') or website.lower().startswith('https://') or website.lower().startswith('www.')):
                return json_error(400, 'Website harus diawali http://, https://, atau www.')
            vals['website'] = website or False
        img = str(body.get('image') or '').strip()
        if img:
            raw = img.split(',', 1)[1] if ',' in img else img
            vals['image_1920'] = raw
        if vals:
            partner.write(vals)
        return json_ok({})

    # -------------------------------------------- umkm store create
    @namlah_route('/api/umkm/store/create', type='http', auth='none', methods=['POST', 'GET'], csrf=False, peran=['member'], scope=['koloni'])
    def umkm_store_create(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Silakan login dulu.')
        body = read_json_body()
        business_name = str(body.get('businessName') or '').strip()
        phone = str(body.get('phone') or '').strip()
        koloni_code = str(body.get('koloniCode') or '').strip().lower()
        if len(business_name) < 3 or len(business_name) > 80:
            return json_error(400, 'Nama toko wajib diisi (3–80 karakter).')
        if not phone:
            return json_error(400, 'Nomor telepon/WA tidak valid.')
        if len(koloni_code) < 5:
            return json_error(400, 'Pilih koloni dari daftar.')

        env = service_env()
        koloni = env['res.partner'].search([
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_partner_kind', '=', 'koloni'),
            ('x_namlah_koloni_code', '=', koloni_code),
        ], limit=1)
        if not koloni:
            return json_error(400, f'Koloni {koloni_code} tidak ditemukan di Odoo.')

        # Semut-ID: use provided or generate
        semut_in = str(body.get('semutId') or '').strip()
        final_semut = semut_in or f'SMT-UMK-{business_name[:3].upper()}-{int(__import__("time").time())}'
        if env['res.partner'].search_count([('x_namlah_semut_id', '=', final_semut)]):
            return json_error(409, 'Semut-ID sudah dipakai toko lain.')

        lat = float(body.get('latitude')) if body.get('latitude') not in (None, '') else (koloni.x_namlah_latitude if isinstance(koloni.x_namlah_latitude, (int, float)) else 0)
        lng = float(body.get('longitude')) if body.get('longitude') not in (None, '') else (koloni.x_namlah_longitude if isinstance(koloni.x_namlah_longitude, (int, float)) else 0)

        partner = env['res.partner'].create({
            'name': business_name,
            'type': 'contact',
            'phone': phone,
            'street': str(body.get('street') or '').strip() or False,
            'customer_rank': 1,
            'x_namlah_semut_id': final_semut,
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_partner_kind': 'umkm',
            'x_namlah_is_koloni': False,
            'x_namlah_latitude': lat,
            'x_namlah_longitude': lng,
            'x_namlah_lokasi_gps': f'{lat},{lng}',
            'x_namlah_open_hours': str(body.get('openHours') or '').strip() or False,
            'x_namlah_store_description': str(body.get('storeDescription') or '').strip() or False,
            'x_namlah_location_source': 'namlah-umkm-register',
        })
        # ADR-002 D3: pendaftaran UMKM masuk gate membership. Endpoint publik
        # hanya meminta membership pending; aktif/role menyusul setelah gate
        # (course + approval) terpenuhi lewat helper, bukan auto-approve.
        membership_vals = {
            'x_partner_id': partner.id,
            'x_user_id': actor['uid'],
            'x_koloni_partner_id': koloni.id,
            'x_semut_id': final_semut,
            'x_koloni_code': koloni_code,
            'x_role_code': 'umkm',
            'x_template_id': TEMPLATE_SEMUT,
            'x_course_code': ROLE_COURSE_MAP.get('umkm') or '',
        }
        membership = request_membership(env, membership_vals)
        # Employee kanonik dibuat lebih awal, tetapi tanpa role aktif sampai
        # membership disetujui (gate course + approval).
        employee = ensure_namlah_employee(
            env, partner, final_semut, koloni_code, role_code=False)
        active = False
        if membership and hasattr(membership, '_gates_status'):
            try:
                gates = membership._gates_status()
                approval = getattr(membership, 'x_approval_mode', False) or 'none'
                if gates.get('ready') and approval in ('none', 'free'):
                    active = bool(decide_membership(
                        env, membership, True,
                        note='UMKM store create via /api/umkm/store/create'))
            except Exception:
                _logger.warning('Gate membership UMKM gagal', exc_info=True)
        if active:
            employee = ensure_namlah_employee(
                env, partner, final_semut, koloni_code,
                role_code='umkm', membership_id=membership.id)
            if employee and hasattr(partner, '_fields') and \
                    'x_namlah_role_code' in partner._fields:
                partner.sudo().write({'x_namlah_role_code': 'umkm'})
        if request.httprequest.method == 'GET':
            return json_ok({'usage': 'POST /api/umkm/store/create'})
        return json_ok({
            'partnerId': partner.id,
            'semutId': final_semut,
            'koloniCode': koloni_code,
            'koloniPartnerId': koloni.id,
            'membershipId': getattr(membership, 'id', False),
            'status': 'active' if active else 'pending',
            'approvalRequired': not active,
        })

    # -------------------------------------------- umkm onboard
    @namlah_route('/api/umkm/onboard', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def umkm_onboard(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        business_name = str(body.get('businessName') or '').strip()
        if len(business_name) < 2:
            return json_error(400, 'businessName wajib diisi untuk onboarding UMKM real.')
        env = service_env()
        project = env['project.project'].namlah_ensure_project({
            'name': f'Onboard {business_name}'[:200],
            'x_namlah_koloni_code': actor['koloniCode'],
            'x_lokal_wilayah_code': actor.get('wilayahCode') or '',
            'x_namlah_source_app': 'namlah-umkm',
            'x_namlah_template_code': 'umkm_onboarding_basic',
            'x_namlah_plan_code': f'umkm_onboarding.{actor["semutId"]}.{int(__import__("time").time())}',
        })
        return json_ok({'id': project.id, 'name': project.name})

    # -------------------------------------------- blog posts
    @namlah_route('/api/blog/posts', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def blog_posts(self, id=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        try:
            if id:
                post = env['blog.post'].browse(int(id)).exists()
                if not post:
                    return json_error(404, 'Artikel tidak ditemukan.')
                import base64
                img = f"data:image/jpeg;base64,{base64.b64encode(post.image_1920.content if hasattr(post.image_1920, 'content') else (post.image_1920 or b'')).decode('ascii')}" if post.image_1920 else None
                return json_ok({
                    'post': {
                        'id': post.id,
                        'title': post.name or '',
                        'body': post.content or '',
                        'image': img,
                        'author': post.create_uid.name if post.create_uid else '',
                        'createdAt': post.create_date.strftime('%Y-%m-%d %H:%M:%S') if post.create_date else '',
                    },
                })
            posts = env['blog.post'].search([], limit=20, order='create_date desc')
            posts_list = []
            for p in posts:
                posts_list.append({
                    'id': p.id,
                    'title': p.name or '',
                    'createdAt': p.create_date.strftime('%Y-%m-%d %H:%M:%S') if p.create_date else '',
                })
            return json_ok({'posts': posts_list})
        except Exception as error:
            _logger.error('blog.posts gagal', exc_info=True)
            return json_error(502, 'Gagal memuat artikel.')

    # -------------------------------------------- meta (schema-audit & portal-login)
    @namlah_route('/api/odoo/schema-audit', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def schema_audit(self):
        env = service_env()
        models = ['res.partner', 'res.users', 'project.task', 'project.task.type', 'sale.order', 'account.move.line', 'x_namlah.product.submission', 'x_namlah.product.image', 'x_namlah.product.review', 'x_namlah.membership', 'x_namlah.koloni.link', 'x_namlah.chat.message', 'x_namlah.article.comment', 'x_namlah.product.review.image', 'x_namlah.mega.catalog.pick', 'x_namlah.product.review.image']
        result = {}
        for model in models:
            try:
                env[model].fields_get([])
                result[model] = 'ok'
            except Exception:
                result[model] = 'error'
        return json_ok({'status': 'ok' if all(v == 'ok' for v in result.values()) else 'degraded', 'models': result})

    @namlah_route('/api/odoo/portal-login', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def portal_login(self):
        return json_error(501, 'Endpoint ini telah digantikan /api/auth/login.')

    # -------------------------------------------- checkout
    # Mesin checkout dipindah ke controllers/checkout.py (alur eCommerce native Odoo).

    # -------------------------------------------- catalog jastip
    @namlah_route('/api/catalog/jastip', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def catalog_jastip(self, offset=None, limit=None, q=None, category=None, categoryPath=None):
        """Alias /api/catalog/products?scope=jastip — payload identik (paginasi + foto)."""
        from .catalog import catalog_products_impl
        try:
            off = max(0, int(offset or request.httprequest.args.get('offset') or 0))
        except (TypeError, ValueError):
            off = 0
        try:
            lim = int(limit or request.httprequest.args.get('limit') or 48)
        except (TypeError, ValueError):
            lim = 48
        return catalog_products_impl('jastip', q, lim, off, category, None)

    # -------------------------------------------- projects from template
    @namlah_route('/api/projects/from-template', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def projects_from_template(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        role_code = str(body.get('roleCode') or '').strip().lower()
        template_code = str(body.get('templateCode') or '').strip().lower()
        if not role_code or not template_code:
            return json_error(400, 'roleCode dan templateCode wajib diisi.')
        env = service_env()
        tmpl_codes = ['cashier_transaction_flow', 'member_shopping_flow', 'umkm_onboarding_basic', 'umkm_promotion_sprint', 'survey_lokasi', 'setup_kasir', 'kurir_delivery', 'donation_execution_plan']
        if template_code not in tmpl_codes:
            return json_error(400, 'templateCode tidak valid.')

        # Simple: upsert project with plan_code = <tmpl>.<semutId>.<timestamp>
        import time
        ts = int(time.time())
        project_name = f'{template_code}.{actor["semutId"]}.{ts}'
        project = env['project.project'].namlah_ensure_project({
            'name': project_name[:200],
            'x_namlah_koloni_code': actor['koloniCode'],
            'x_lokal_wilayah_code': actor.get('wilayahCode') or '',
            'x_namlah_source_app': 'namlah-superapp',
            'x_namlah_template_code': template_code,
            'x_namlah_plan_code': project_name,
        })
        return json_ok({'id': project.id, 'name': project.name})


