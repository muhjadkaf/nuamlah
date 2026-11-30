"""Partner APIs — search / surveyors / lokasi (kontrak sama dengan Next)."""
import logging

from odoo import fields, http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import get_actor, is_ratu_or_admin, is_admin, json_error, json_ok, read_json_body, require_api_session, service_env

_logger = logging.getLogger(__name__)


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        text = ''.join(ch for ch in str(value or '') if (ch.isdigit() or ch in '.-'))
        try:
            return float(text) if text else None
        except ValueError:
            return None


def _text(value, fallback=''):
    if value is False or value is None:
        return fallback
    return str(value).strip()


def _active_membership_roles(env, partner_ids):
    """ADR-002 D3: role tampilan dari membership aktif, bukan mirror partner.

    Membership aktif = ``x_status='active'``, ``x_active`` tidak False, dan
    belum kedaluwarsa (``x_valid_until`` / ``x_renewal_state``). Field yang
    belum terpasang di DB lama dilewati, bukan diasumsikan aktif.
    """
    partner_ids = list(partner_ids or [])
    if not partner_ids:
        return {}
    try:
        Member = env['x_namlah.membership'].sudo()
    except Exception:
        return {}
    fields_map = getattr(Member, '_fields', {})
    domain = [('x_partner_id', 'in', partner_ids), ('x_status', '=', 'active')]
    if 'x_active' in fields_map:
        domain.append(('x_active', '=', True))
    if 'x_valid_until' in fields_map:
        domain += ['|', ('x_valid_until', '=', False),
                   ('x_valid_until', '>=', fields.Date.today())]
    if 'x_renewal_state' in fields_map:
        domain.append(('x_renewal_state', '!=', 'expired'))
    roles = {}
    for membership in Member.search(domain, limit=500):
        partner = membership.x_partner_id
        if not partner or partner.id in roles:
            continue
        role_code = (membership.x_role_code or '').strip().lower()
        if role_code:
            roles[partner.id] = role_code
    return roles


class NamlahPartners(http.Controller):
    # ---------------------------------------------------------- search
    @namlah_route('/api/partners/search', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def search(self, q=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')

        query = (q or request.httprequest.args.get('q') or '').strip()
        if len(query) < 2:
            return json_ok({'partners': []})

        # Capability: ratu/admin lintas koloni; member hanya koloni sendiri.
        koloni_filter = []
        if not is_ratu_or_admin(actor):
            koloni_filter = [('x_namlah_koloni_code', '=', actor['koloniCode'])]
        rows = service_env()['res.partner'].search([
            '|', '|',
            ('name', 'ilike', query),
            ('ref', 'ilike', query),
            ('phone', 'ilike', query),
        ] + koloni_filter, limit=8, order='write_date desc')
        partners = []
        for row in rows:
            if row.is_company and not (row.x_namlah_koloni_code or ''):
                continue
            partners.append({
                'id': row.id,
                'name': row.name or '',
                'phone': row.phone or '',
                'koloniCode': row.x_namlah_koloni_code or '',
            })
        return json_ok({'partners': partners})

    # ---------------------------------------------------------- surveyors
    @namlah_route('/api/partners/surveyors', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def surveyors(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu Semut / admin yang boleh melihat daftar surveyor.')

        env = service_env()
        koloni_filter = [('x_namlah_is_koloni', '=', True)]
        if not is_admin(actor):
            koloni_filter.append(('x_namlah_koloni_code', '=', actor['koloniCode']))
        kolonis = env['res.partner'].search(koloni_filter, limit=is_admin(actor) and 200 or 1)
        if not kolonis:
            return json_ok({'surveyors': []})

        memberships = env['x_namlah.membership'].search([
            ('x_koloni_partner_id', 'in', kolonis.ids),
            ('x_status', '=', 'active'),
            ('x_role_code', '=', 'surveyor'),
        ], limit=60)
        partner_ids = list({m.x_partner_id.id for m in memberships if m.x_partner_id})
        if not partner_ids:
            return json_ok({'surveyors': []})

        partners = env['res.partner'].browse(partner_ids)
        surveyors = [
            {'partnerId': p.id, 'name': p.name or '', 'semutId': p.x_namlah_semut_id or ''}
            for p in partners
        ]
        return json_ok({'surveyors': surveyors})

    # ---------------------------------------------------------- locations GET
    @namlah_route('/api/partners/locations', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def locations(self, koloniCode=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        koloni_code = (koloniCode or request.httprequest.args.get('koloniCode') or '').strip()
        own_koloni = (actor.get('koloniCode') or '').strip()
        if not koloni_code:
            koloni_code = own_koloni
        if not is_ratu_or_admin(actor) and koloni_code != own_koloni:
            return json_error(403, 'Anda tidak memiliki akses ke lokasi koloni ini.')

        env = service_env()
        rows = env['res.partner'].search([
            '|', ('x_namlah_latitude', '!=', False), ('x_namlah_longitude', '!=', False),
        ], limit=120, order='write_date desc')
        # ADR-002 D3: source role tampilan adalah membership aktif, bukan
        # mirror `x_namlah_role_code` yang bisa tertinggal dari masa pending.
        active_roles = _active_membership_roles(env, rows.ids)

        pins = []
        for row in rows:
            lat = row.x_namlah_latitude if row.x_namlah_latitude else None
            lng = row.x_namlah_longitude if row.x_namlah_longitude else None
            if lat is None or lng is None:
                continue
            if koloni_code and (row.x_namlah_koloni_code or '') != koloni_code:
                continue
            is_company = bool(row.is_company)
            pins.append({
                'id': f'partner_{row.id}',
                'odooId': row.id,
                'name': row.name or f'Partner {row.id}',
                'ref': row.ref or '',
                'latitude': lat,
                'longitude': lng,
                'partnerKind': row.x_namlah_partner_kind or ('koloni' if is_company else 'semut'),
                'roleCode': active_roles.get(row.id) or ('' if is_company else 'pending'),
                'semutId': row.x_namlah_semut_id or row.ref or '',
                'koloniCode': row.x_namlah_koloni_code or (row.ref if is_company else ''),
                'isCompany': is_company,
                'updatedAt': (row.x_namlah_location_updated_at.strftime('%Y-%m-%dT%H:%M:%S') if row.x_namlah_location_updated_at else (row.write_date.strftime('%Y-%m-%dT%H:%M:%S') if row.write_date else '')),
                'phone': row.phone or '',
                'image': (f'data:image/png;base64,{row.image_128.decode()}' if row.image_128 else None),
                'transportRoute': row.x_namlah_transport_route or '',
                'transportActive': bool(row.x_namlah_transport_active) if row.x_namlah_transport_active else False,
                'vehicleType': row.x_namlah_vehicle_type or '',
                'vehiclePlate': row.x_namlah_vehicle_plate or '',
                'vehicleColor': row.x_namlah_vehicle_color or '',
            })

        return json_ok({'source': 'odoo_live', 'pins': pins, 'createdFields': 0})

    # ---------------------------------------------------------- locations POST
    @namlah_route('/api/partners/locations', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def locations_update(self):
        body = read_json_body()
        semut_id = str(body.get('semutId') or '').strip()
        pin = str(body.get('pin') or '').strip()
        latitude = _to_float(body.get('latitude'))
        longitude = _to_float(body.get('longitude'))
        label = str(body.get('label') or '').strip()
        source = str(body.get('source') or 'namlah-superapp').strip()
        transport_route = str(body.get('transportRoute') or '').strip()

        # ADR-002 D2/D3: roleCode/koloniCode dari body sengaja diabaikan.
        # Mirror role/koloni berasal dari hr.employee + membership aktif;
        # endpoint ini HANYA menulis data lokasi/profil non-role.
        if not semut_id or len(pin) < 4:
            return json_error(400, 'semutId dan PIN portal wajib diisi.')
        if latitude is None or longitude is None:
            return json_error(400, 'latitude dan longitude wajib valid.')

        # Verifikasi PIN portal tanpa mengganggu sesi saat ini
        from .auth import _pin_authenticate, _resolve_identifier
        user = _resolve_identifier(semut_id)
        if not user or not _pin_authenticate(user, pin):
            return json_error(401, 'PIN salah atau akun tidak ditemukan.')
        portal_login = user.login
        partner = service_env()['res.partner'].browse(user.partner_id.id) if user.partner_id else None
        if not partner:
            return json_error(404, f'Partner portal untuk {semut_id} tidak ditemukan di Odoo.')

        env = service_env()

        now = fields.Datetime.now()
        vals = {
            'x_namlah_latitude': latitude,
            'x_namlah_longitude': longitude,
            'x_namlah_lokasi_gps': f'{latitude},{longitude}',
            'x_namlah_semut_id': semut_id,
            'x_namlah_location_source': source,
            'x_namlah_location_updated_at': now,
        }
        if label:
            vals['comment'] = label
        if transport_route:
            vals['x_namlah_transport_route'] = transport_route
        if body.get('transportActive') is not None:
            vals['x_namlah_transport_active'] = bool(body.get('transportActive'))

        partner.write(vals)
        return json_ok({
            'source': 'odoo_live',
            'createdFields': 0,
            'partner': {
                'id': f'partner_{partner.id}',
                'odooId': partner.id,
                'semutId': partner.x_namlah_semut_id or semut_id,
                'portalLogin': portal_login,
                'latitude': latitude,
                'longitude': longitude,
                # Baca mirror kanonik, jangan echokan nilai dari body.
                'roleCode': partner.x_namlah_role_code or '',
                'koloniCode': partner.x_namlah_koloni_code or '',
                'updatedAt': now.strftime('%Y-%m-%d %H:%M:%S'),
                'transportRoute': transport_route or None,
                'transportActive': bool(body.get('transportActive')) if body.get('transportActive') is not None else None,
            },
        })
