"""/api/transport/* — Ojek/kurir koloni (webapp).

Kontrak sesi: auth='none' + require_api_session() + get_actor() — sama dengan
endpoint Namlah lain (sesi Odoo, tanpa password di sisi app).

Alur: ojek login → membuka menu Ojek → isi kendaraan & WhatsApp →
aktifkan "Tampil di Peta" → lokasi GPS dipublikasikan (app meng-POST posisi
berkala selama menu dibuka) → semut lain di koloni melihat pin ojek di Peta,
tap → sheet foto + WA + kendaraan → tap "Hubungi WA" (wa.me).
"""
from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

import logging
_logger = logging.getLogger(__name__)

from .helpers import DRIVER_ROLES, get_actor, is_admin, is_ratu_or_admin, json_error, json_ok, koloni_or_admin, read_json_body, require_api_session, service_env

_STAGE_STEP_TO_KEY = {'driver_waiting': 'waiting', 'driver_enroute': 'enroute', 'driver_done': 'done'}


def _wa_forward_trip(env, task, driver_partner, actor, pickup, dropoff, notes, fare, payment_method, distance_m, duration_s):
    """Teruskan detail pesanan ke WhatsApp pengemudi — best-effort."""
    try:
        from odoo.addons.namlah_whatsapp.services.whatsapp_sender import send_whatsapp
        km = f"{distance_m / 1000:.1f}".replace('.', ',')
        menit = max(1, int(duration_s or 0) // 60)
        fare_text = 'Rp {:,.0f}'.format(fare).replace(',', '.')
        label = 'Pengiriman Kurir' if (task.x_namlah_job_kind or '') == 'kurir' else 'Perjalanan Ojek'
        body = (
            f'🚚 {label} baru\n'
            f'Pemesan : {actor.get("name")} ({actor.get("semutId") or "admin"})\n'
            f'Jemput  : {pickup}\n'
            f'Tujuan  : {dropoff}\n'
            f'Jarak   : {km} km · ±{menit} menit\n'
            f'Ongkos  : {fare_text} ({"COD" if payment_method == "cod" else "E-Wallet"})\n'
            + (f'Catatan : {notes}\n' if notes else '')
            + f'ID      : #{task.id}\n'
            'Buka Namlah → Ojek → Antrean Trip untuk menerima.'
        )
        send_whatsapp(env, driver_partner, body, res_model='project.task', res_id=task.id, koloni_code=actor.get('koloniCode') or 'koloni_kaliwates')
    except Exception as err:
        _logger.warning('namlah_whatsapp gagal forward trip: %s', err)

TRANSPORT_ROLES = DRIVER_ROLES  # {'kurir','ojek','angkutan','becak','taxi','angkot','buskota','kereta','shuttle','antarkota','admin','ratu'}


def _driver_rating_payload(env, partner):
    """Rata-rata rating dua arah untuk kartu pengemudi (limit kecil — terikat tugas lokal ojek)."""
    users = partner.user_ids.sudo().ids
    empty = {'customerRatingAvg': None, 'customerRatingCount': 0, 'driverRatingAvg': None, 'driverRatingCount': 0}
    if not users:
        return empty
    rows = env['project.task'].search([('user_ids', 'in', users), ('x_namlah_job_kind', '=', 'ojek_lokal')])
    cr = [r.x_namlah_customer_rating for r in rows if r.x_namlah_customer_rating]
    dr = [r.x_namlah_driver_rating for r in rows if r.x_namlah_driver_rating]
    return {
        'customerRatingAvg': round(sum(cr) / len(cr), 1) if cr else None,
        'customerRatingCount': len(cr),
        'driverRatingAvg': round(sum(dr) / len(dr), 1) if dr else None,
        'driverRatingCount': len(dr),
    }


def _parse_route_points(env, raw):
    """Terima [[lat,lng], ...] / [{lat,lng}, ...] / JSON string dari app."""
    Task = env['project.task']
    if hasattr(Task, '_namlah_route_points'):
        return Task._namlah_route_points(raw)
    import json
    try:
        data = json.loads(raw) if isinstance(raw, str) else (raw or [])
        out = []
        for item in data:
            if isinstance(item, dict):
                lat, lng = item.get('lat'), item.get('lng')
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                lat, lng = item[0], item[1]
            else:
                continue
            lat, lng = float(lat), float(lng)
            if -90 <= lat <= 90 and -180 <= lng <= 180:
                out.append([lat, lng])
        return out
    except (TypeError, ValueError, json.JSONDecodeError):
        return []


def _to_base64(value):
    if not value:
        return None
    import base64

    if isinstance(value, bytes):
        return value.decode('utf-8', errors='ignore')
    return str(value)


def _effective_role(env, partner):
    """Role tampilan HANYA dari membership aktif (ADR-002 D2/D3).

    Mirror `res.partner.x_namlah_role_code` bukan sumber kebenaran dan tidak
    boleh dipakai untuk mengakui role sebelum membership disetujui.
    """
    try:
        Member = env['x_namlah.membership'].sudo()
        fields_map = getattr(Member, '_fields', {})
        domain = [('x_partner_id', '=', partner.id), ('x_status', '=', 'active')]
        if 'x_active' in fields_map:
            domain.append(('x_active', '!=', False))
        row = Member.search(domain, limit=1, order='id desc')
        if row and row.x_role_code:
            return row.x_role_code
    except Exception:
        _logger.debug('role aktif transport tidak tersedia; menolak (fail closed).',
                      exc_info=True)
    return 'pending'


def _serialize_partner(env, partner, *, with_vehicle=True):
    img = _to_base64(partner.image_128) if partner.image_128 else None
    data = {
        'partnerId': partner.id,
        'semutId': partner.x_namlah_semut_id or '',
        'name': partner.name or '',
        'phone': partner.phone or '',
        'mobile': partner.phone or '',
        'roleCode': _effective_role(env, partner),
        'koloniCode': partner.x_namlah_koloni_code or '',
        'transportActive': bool(partner.x_namlah_transport_active),
        'transportRoute': partner.x_namlah_transport_route or '',
        'latitude': partner.x_namlah_latitude or 0.0,
        'longitude': partner.x_namlah_longitude or 0.0,
        'locationUpdatedAt': partner.x_namlah_location_updated_at.strftime('%Y-%m-%d %H:%M:%S') if partner.x_namlah_location_updated_at else None,
        'image': f'data:image/png;base64,{img}' if img else None,
    }
    if with_vehicle:
        data.update({
            'vehicleType': partner.x_namlah_vehicle_type or '',
            'vehiclePlate': partner.x_namlah_vehicle_plate or '',
            'vehicleColor': partner.x_namlah_vehicle_color or '',
        })
    return data


def _actor_role(actor):
    return (actor.get('roleCode') or '').lower()


class NamlahTransportApp(http.Controller):

    # ---------------------------------------------------------- profile sendiri
    @namlah_route('/api/transport/profile', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_profile(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        partner = env['res.partner'].browse(actor['partnerId'])
        return json_ok({'profile': _serialize_partner(env, partner)})

    @namlah_route('/api/transport/profile', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_profile_save(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        if _actor_role(actor) not in TRANSPORT_ROLES:
            return json_error(403, 'Role akun Anda belum terdaftar sebagai pengemudi.')

        env = service_env()
        partner = env['res.partner'].browse(actor['partnerId'])
        vals = {}
        for key, field in (('vehicleType', 'x_namlah_vehicle_type'), ('vehiclePlate', 'x_namlah_vehicle_plate'), ('vehicleColor', 'x_namlah_vehicle_color')):
            if key in body:
                value = str(body[key] or '').strip()[:64]
                vals[field] = value or False
        if 'phone' in body:
            phone = str(body['phone'] or '').strip()
            digits = ''.join(ch for ch in phone if ch.isdigit())
            if len(digits) < 8 or len(digits) > 16:
                return json_error(400, 'Telepon tidak valid (minimal 8 digit).')
            vals['phone'] = phone
        if vals:
            partner.write(vals)
        return json_ok({'saved': list(vals.keys())})

    # ---------------------------------------------------------- ONLINE & GPS toggle
    @namlah_route('/api/transport/online', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_online(self, role=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        wanted = str(role or request.httprequest.args.get('role') or 'ojek').strip().lower()
        koloni_code = (actor.get('koloniCode') or '').strip()
        if not koloni_code and not is_admin(actor):
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        roles = {'ojek'} if wanted == 'ojek' else (TRANSPORT_ROLES if wanted == 'transport' else {wanted})

        env = service_env()
        # ADR-002 D3: driver aktif = partner dengan membership aktif. Mirror
        # partner tidak boleh menjadi satu-satunya penentu role (fail closed).
        try:
            Member = env['x_namlah.membership'].sudo()
            member_fields = getattr(Member, '_fields', {})
            member_domain = [
                ('x_status', '=', 'active'),
                ('x_role_code', 'in', list(roles)),
            ]
            if 'x_active' in member_fields:
                member_domain.append(('x_active', '!=', False))
            if koloni_code and 'x_koloni_code' in member_fields:
                member_domain.append(('x_koloni_code', '=', koloni_code))
            memberships = Member.search(member_domain)
            partner_ids = list(dict.fromkeys(
                row.x_partner_id.id for row in memberships if row.x_partner_id))
        except Exception:
            _logger.exception('Gagal memeriksa membership driver; menolak (fail closed).')
            partner_ids = []
        if not partner_ids:
            return json_ok({'koloniCode': koloni_code, 'role': wanted, 'drivers': []})
        domain = [('id', 'in', partner_ids), ('x_namlah_transport_active', '=', True)]
        if koloni_code:
            domain.append(('x_namlah_koloni_code', '=', koloni_code))
        rows = env['res.partner'].search(domain, limit=60)
        drivers = []
        for p in rows:
            payload = _serialize_partner(env, p)
            payload.update(_driver_rating_payload(env, p))
            drivers.append(payload)
        return json_ok({'koloniCode': koloni_code, 'role': wanted, 'drivers': drivers})

    @namlah_route('/api/transport/gps', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_gps(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        role = _actor_role(actor)
        if role not in TRANSPORT_ROLES:
            return json_error(403, 'Role akun Anda belum terdaftar sebagai pengemudi.')
        body = read_json_body()
        try:
            active = bool(body.get('active'))
        except Exception:
            active = False
        lat = body.get('latitude')
        lng = body.get('longitude')
        if active:
            try:
                lat = float(lat)
                lng = float(lng)
            except (TypeError, ValueError):
                return json_error(400, 'latitude & longitude wajib angka saat mengaktifkan.')
            if not (-90 <= lat <= 90 and -180 <= lng <= 180):
                return json_error(400, 'Koordinat di luar rentang normal.')
            if abs(lat) > 0.01 and abs(lng) > 0.01:
                vals_extra = {'x_namlah_latitude': lat, 'x_namlah_longitude': lng}
            else:
                return json_error(400, 'Koordinat tidak masuk akal (0,0). Tolak.')
        else:
            vals_extra = {}

        env = service_env()
        partner = env['res.partner'].browse(actor['partnerId'])
        vals = {
            'x_namlah_transport_active': active,
            'x_namlah_location_source': 'namlah-webapp-ojek',
        }
        vals.update(vals_extra)
        if active:
            import datetime
            vals['x_namlah_location_updated_at'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        partner.write(vals)
        return json_ok({'transportActive': active, 'roleCode': role})

    # ---------------------------------------------------------- pesan ojek / trip
    @namlah_route('/api/transport/book', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_book(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        try:
            fare = float(body.get('fare') or 0)
        except (TypeError, ValueError):
            fare = 0
        try:
            origin_lat = float(body.get('originLat')) if body.get('originLat') not in (None, '') else None
            origin_lng = float(body.get('originLng')) if body.get('originLng') not in (None, '') else None
            dest_lat = float(body.get('destLat')) if body.get('destLat') not in (None, '') else None
            dest_lng = float(body.get('destLng')) if body.get('destLng') not in (None, '') else None
            distance_m = int(body.get('distanceMeters') or 0)
            duration_s = int(body.get('durationSeconds') or 0)
        except (TypeError, ValueError):
            origin_lat = origin_lng = dest_lat = dest_lng = None
            distance_m = duration_s = 0
        payment_method = str(body.get('paymentMethod') or 'cod').strip().lower()
        if payment_method not in ('cod', 'ewallet'):
            payment_method = 'cod'
        requested_kind = str(body.get('jobKind') or 'ojek').strip().lower()
        job_kind = 'kurir' if requested_kind in ('kurir', 'courier', 'delivery') else 'ojek_lokal'
        template_code = 'kurir_delivery_flow' if job_kind == 'kurir' else 'ojek_trip_flow'
        kind_label = 'Kurir' if job_kind == 'kurir' else 'Ojek'
        pickup = str(body.get('pickup') or '').strip()[:120]
        dropoff = str(body.get('dropoff') or '').strip()[:120]
        notes = str(body.get('notes') or '').strip()[:400]
        try:
            driver_partner_id = int(body.get('driverPartnerId') or 0)
        except (TypeError, ValueError):
            driver_partner_id = 0
        if not pickup or not dropoff:
            return json_error(400, 'Titik jemput dan tujuan wajib diisi.')
        if fare < 0:
            fare = 0

        env = service_env()
        route_points = _parse_route_points(env, body.get('routePoints'))
        koloni_code = (actor.get('koloniCode') or '').strip()
        if not koloni_code:
            koloni_code = 'koloni_kaliwates'
        project = env['project.project'].search([('x_namlah_template_code', '=', 'driver_jobs'), ('x_namlah_koloni_code', '=', koloni_code)], limit=1)
        if not project:
            return json_error(404, 'Project pengemudi koloni belum siap — hubungi admin koloni.')
        stages = env['project.task.type'].search([('project_ids', 'in', [project.id])], order='sequence asc')
        stage = next((s for s in stages if (s.x_namlah_sop_step_code or '').strip() == 'driver_waiting'), None)
        if not stage:
            return json_error(500, 'Stage driver_waiting belum dikonfigurasi.')

        task = env['project.task'].namlah_create_mission({
            'name': f'Trip {kind_label} #{actor["semutId"]} · {pickup[:40]} → {dropoff[:40]}',
            'project_id': project.id,
            'stage_id': stage.id,
            'user_ids': [(5, 0, 0)],  # jangan auto-assign pembuat; kosong = bisa diambil semua pengemudi koloni
            'x_namlah_job_kind': job_kind,
            'x_namlah_pickup': pickup,
            'x_namlah_dropoff': dropoff,
            'x_namlah_fare': fare,
            'x_namlah_passenger': actor['semutId'],
            'x_namlah_origin_lat': origin_lat,
            'x_namlah_origin_lng': origin_lng,
            'x_namlah_dest_lat': dest_lat,
            'x_namlah_dest_lng': dest_lng,
            'x_namlah_distance_m': distance_m,
            'x_namlah_duration_s': duration_s,
            'x_namlah_route_points': __import__('json').dumps(route_points) if route_points else '',
            'x_namlah_payment_method': payment_method,
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_plan_code': f'{template_code}.{koloni_code}.{int(__import__("time").time())}',
            'x_namlah_source_app': 'namlah-webapp',
            'x_namlah_template_code': template_code,
            'x_namlah_proof_status': 'required',
            'x_namlah_mobile_status': 'driver_waiting',
            'x_namlah_role_code': 'kurir' if job_kind == 'kurir' else 'ojek',
            'x_namlah_store_partner_id': actor['partnerId'],
            'x_namlah_semut_id': actor['semutId'],
        })
        if driver_partner_id:
            drv = env['res.partner'].browse(driver_partner_id).exists()
            # pilih driver eksplisit dianggap sah meski sedang offline (pelanggan memilih mereka)
            if drv:
                drv_user = drv.user_ids.sudo()[:1]
                if drv_user:
                    task.namlah_assign([(6, 0, [drv_user.id])], actor=actor)
                _wa_forward_trip(env, task, drv, actor, pickup, dropoff, notes, fare, payment_method, distance_m, duration_s)
        order = env['sale.order'].sudo()
        if hasattr(task, '_namlah_ensure_trip_sale_order'):
            try:
                order = task._namlah_ensure_trip_sale_order()
            except Exception as err:
                _logger.warning('Gagal membuat SO untuk trip %s: %s', task.id, err, exc_info=True)
        summary = {
            'taskId': task.id,
            'koloniCode': koloni_code,
            'driverPartnerId': driver_partner_id or None,
            'jobKind': job_kind,
            'templateCode': template_code,
            'routePointCount': len(route_points),
            'saleOrderId': order.id if order else None,
            'saleOrderName': order.name if order else '',
        }
        return json_ok({'booked': summary})

    # ---------------------------------------------------------- riwayat trip (dua arah)
    @namlah_route('/api/transport/history', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_history(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        sem = actor['semutId']
        uid = actor['uid']
        privileged = is_ratu_or_admin(actor)
        domain = [('x_namlah_job_kind', 'in', ('ojek_lokal', 'kurir', 'jastip'))]
        if not privileged:
            domain += ['|', ('x_namlah_passenger', '=', sem), ('user_ids', 'in', [uid])]
        elif not is_admin(actor):
            # Ratu dibatasi ke koloni (kecuali admin lintas-koloni)
            koloni_code = (actor.get('koloniCode') or '').strip()
            if koloni_code:
                domain.append(('x_namlah_koloni_code', '=', koloni_code))
        tasks = env['project.task'].search(domain, order='create_date desc', limit=60)

        user_partner_cache = {}

        def partner_name_of(user_id):
            if user_id not in user_partner_cache:
                user = env['res.users'].browse(user_id)
                user_partner_cache[user_id] = (user.sudo().partner_id.name or f'#{user_id}') if user.exists() else f'#{user_id}'
            return user_partner_cache[user_id]

        rows = []
        for t in tasks:
            assigned = t.user_ids.ids
            my_role = 'customer' if (sem and (t.x_namlah_passenger or '') == sem) else 'driver'
            step = (t.stage_id.x_namlah_sop_step_code if t.stage_id else '') or ''
            stage = _STAGE_STEP_TO_KEY.get(step, 'waiting')
            stage_name = (t.stage_id.name or '') if t.stage_id else 'Menunggu'
            counterpart = (assigned and partner_name_of(assigned[0])) or (t.x_namlah_passenger or 'Penumpang')
            if my_role == 'customer':
                counterpart = (assigned and partner_name_of(assigned[0])) or 'Ojek belum ditugaskan'
            else:
                store = env['res.partner'].browse(t.x_namlah_store_partner_id.id) if t.x_namlah_store_partner_id else None
                counterpart = (store.name if store else (t.x_namlah_passenger or 'Penumpang'))
            rows.append({
                'id': t.id,
                'name': t.name,
                'myRole': my_role,
                'pickup': t.x_namlah_pickup or '',
                'dropoff': t.x_namlah_dropoff or '',
                'pickupLat': t.x_namlah_origin_lat or None,
                'pickupLng': t.x_namlah_origin_lng or None,
                'dropoffLat': t.x_namlah_dest_lat or None,
                'dropoffLng': t.x_namlah_dest_lng or None,
                'fare': t.x_namlah_fare or 0,
                'distanceMeters': int(t.x_namlah_distance_m or 0),
                'durationSeconds': int(t.x_namlah_duration_s or 0),
                'paymentMethod': t.x_namlah_payment_method or 'cod',
                'jobKind': t.x_namlah_job_kind or '',
                'templateCode': t.x_namlah_template_code or '',
                'saleOrderId': t.x_namlah_sale_order_id.id if t.x_namlah_sale_order_id else None,
                'saleOrderName': t.x_namlah_sale_order_id.name if t.x_namlah_sale_order_id else '',
                'invoiceId': t.x_namlah_invoice_id.id if getattr(t, 'x_namlah_invoice_id', False) else None,
                'invoiceName': t.x_namlah_invoice_id.name if getattr(t, 'x_namlah_invoice_id', False) else '',
                'canViewReceipt': stage == 'done' and bool(getattr(t, 'x_namlah_invoice_id', False)),
                'stage': stage,
                'stageName': stage_name,
                'counterpart': counterpart,
                'createdAt': t.create_date.strftime('%Y-%m-%d %H:%M:%S') if t.create_date else None,
                'customerRating': t.x_namlah_customer_rating or 0,
                'driverRating': t.x_namlah_driver_rating or 0,
                'canRate': stage == 'done',
            })
        return json_ok({'jobs': rows})

    # ---------------------------------------------------------- rating dua arah
    @namlah_route('/api/transport/rate', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_rate(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        try:
            task_id = int(body.get('taskId') or 0)
        except (TypeError, ValueError):
            task_id = 0
        try:
            score = int(body.get('score') or 0)
        except (TypeError, ValueError):
            score = 0
        role = str(body.get('role') or '').strip().lower()
        if not task_id or score < 1 or score > 5:
            return json_error(400, 'taskId & score (1-5) wajib diisi.')
        if role not in ('customer', 'driver'):
            return json_error(400, "role harus 'customer' atau 'driver'.")

        env = service_env()
        task = env['project.task'].browse(task_id).exists()
        if not task or (task.x_namlah_job_kind or '') not in ('ojek_lokal', 'kurir', 'jastip'):
            return json_error(404, 'Trip tidak ditemukan.')
        step = (task.stage_id.x_namlah_sop_step_code if task.stage_id else '') or ''
        if step != 'driver_done':
            return json_error(409, 'Trip belum selesai — rating hanya setelah trip selesai.')

        is_booker = bool(actor.get('semutId')) and (task.x_namlah_passenger or '') == actor['semutId']
        is_assigned = actor['uid'] in task.user_ids.ids
        privileged = is_ratu_or_admin(actor)
        if role == 'customer':
            if not (is_booker or privileged):
                return json_error(403, 'Hanya pemesan/admin yang boleh menilai ojek.')
            task.write({'x_namlah_customer_rating': score})
        else:
            if not (is_assigned or privileged):
                return json_error(403, 'Hanya ojek yang ditugaskan/admin yang boleh menilai penumpang.')
            task.write({'x_namlah_driver_rating': score})
        return json_ok({'taskId': task.id, 'role': role, 'score': score})
