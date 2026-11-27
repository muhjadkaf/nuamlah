"""Helper bersama untuk peta task realtime (`/api/transport/map` + Odoo Bus).

Prinsip: aturan akses dan shaping payload ada di SERVER. Bus hanya membawa
sinyal "{taskId, revision, stage}" — tidak pernah koordinat/nama/tarif — lalu
klien mengambil data lewat endpoint yang sudah difilter oleh helper di sini.
"""
import logging

from odoo import fields

from .helpers import TRANSPORT_ROLES, is_admin, is_ratu_or_admin

_logger = logging.getLogger(__name__)

TASK_JOB_KINDS = ('ojek_lokal', 'kurir', 'jastip')
STAGE_BY_STEP = {'driver_waiting': 'waiting', 'driver_enroute': 'enroute', 'driver_done': 'done'}
# mobile_status -> stage key (dipakai stage_key saat stage SOP tidak ada)
STAGE_BY_MOBILE = dict(STAGE_BY_STEP)
# stage key -> mobile_status (dipakai filter ?stage= di endpoint)
MOBILE_BY_STAGE = {v: k for k, v in STAGE_BY_STEP.items()}
STALE_SECONDS = 300  # 5 menit


def stage_key(task):
    """Stage task dari SOP stage (sumber utama) atau mobile_status (fallback)."""
    step = (task.stage_id.x_namlah_sop_step_code if task.stage_id else '') or ''
    key = STAGE_BY_STEP.get(step.strip())
    if key:
        return key
    return STAGE_BY_MOBILE.get((task.x_namlah_mobile_status or '').strip(), 'waiting')


def schedule_trip_activity(env, task, actor, event):
    """Buat `mail.activity` untuk trip ojék — best-effort, tidak menggagalkan transaksi.

    Dipanggil saat trip dibuat, diambil, dan diselesaikan supaya trip ikut
    terlihat di Activities Odoo / notifikasi beranda, bukan hanya di peta.
    """
    try:
        users = set()
        uid = actor.get('uid') if actor else None
        assigned = task.user_ids.ids
        if event == 'book':
            if uid:
                users.add(uid)
            users.update(assigned)
        else:
            if uid in assigned:
                users.add(uid)
            users.update(assigned)
            passenger = (task.x_namlah_passenger or '').strip()
            if passenger:
                partner = env['res.partner'].sudo().search(
                    [('x_namlah_semut_id', '=', passenger)], limit=1)
                if partner:
                    users.update(partner.user_ids.ids)
        users.discard(False)
        users.discard(None)
        if not users:
            return 0

        activity_model = env['mail.activity'].sudo()
        activity_type = env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        if not activity_type:
            activity_type = env['mail.activity.type'].sudo().search([], limit=1)
        summary = {
            'book': 'Trip ojék baru',
            'accept': 'Trip ojék diambil',
            'complete': 'Trip ojék selesai',
        }.get(event, 'Trip ojék')
        pickup = task.x_namlah_pickup or 'Jemput'
        dropoff = task.x_namlah_dropoff or 'Tujuan'
        note = f'{pickup} → {dropoff} · Trip #{task.id}'
        deadline = fields.Date.today()
        made = 0
        for user_id in users:
            try:
                activity_model.create({
                    'res_model': 'project.task',
                    'res_id': task.id,
                    'activity_type_id': activity_type.id if activity_type else False,
                    'user_id': user_id,
                    'summary': summary,
                    'note': note,
                    'date_deadline': deadline,
                })
                made += 1
            except Exception as err:
                _logger.warning('trip activity user %s gagal: %s', user_id, err)
        return made
    except Exception as err:
        _logger.warning('trip activity task %s gagal: %s', task.id if task else '?', err)
        return 0


def visible_task_domain(actor):
    """Domain project.task yang BOLEH dilihat actor. Satu sumber kebenaran akses."""
    if not actor:
        return [('id', '=', 0)]
    domain = [('x_namlah_job_kind', 'in', list(TASK_JOB_KINDS))]
    if is_admin(actor):
        return domain  # system admin: lintas koloni
    if not actor.get('koloniCode'):
        return [('id', '=', 0)]
    domain.append(('x_namlah_koloni_code', '=', actor['koloniCode']))
    role = (actor.get('roleCode') or 'member').lower()
    if role in TRANSPORT_ROLES:
        # pengemudi: task yang ditugaskan ke saya + antrean waiting di koloninya
        return domain + ['|', ('user_ids', 'in', [actor['uid']]),
                         '&', ('user_ids', '=', False), ('x_namlah_mobile_status', '=', 'driver_waiting')]
    if role in ('ratu', 'admin') or is_ratu_or_admin(actor):
        # ratu/admin koloni: semua task aktif di koloninya (bukan hanya yang di-assign)
        return domain
    # customer / semut biasa: HANYA task yang ia pesan
    return domain + ['|', ('x_namlah_passenger', '=', actor.get('semutId') or '\x00'),
                     ('x_namlah_store_partner_id', '=', actor.get('partnerId') or 0)]


def is_booker(task, actor):
    semut = (actor.get('semutId') or '').strip()
    if semut and (task.x_namlah_passenger or '') == semut:
        return True
    partner_id = actor.get('partnerId')
    return bool(partner_id) and task.x_namlah_store_partner_id.id == partner_id


def is_assigned(task, actor):
    return actor['uid'] in task.user_ids.ids


def my_role(task, actor):
    if is_booker(task, actor):
        return 'customer'
    if is_ratu_or_admin(actor):
        return 'admin'
    if is_assigned(task, actor) or (actor.get('roleCode') or '').lower() in TRANSPORT_ROLES:
        return 'driver'
    return 'viewer'


def _fresh_coords(partner):
    """Kembalikan (lat, lng, stale) — koordinat hanya bila belum basi."""
    updated = partner.x_namlah_location_updated_at
    if not partner.x_namlah_transport_active or not updated:
        return None, None, True
    lat, lng = partner.x_namlah_latitude or 0.0, partner.x_namlah_longitude or 0.0
    if not lat and not lng:
        return None, None, True
    elapsed = (fields.Datetime.now() - updated).total_seconds()
    stale = elapsed > STALE_SECONDS or elapsed < -120
    return (lat, lng, stale) if not stale else (None, None, True)


def serialize_task_for_map(env, task, actor):
    """Payload satu task — sudah dibatasi sesuai role actor."""
    st = stage_key(task)
    role = my_role(task, actor)
    pickup = {
        'label': task.x_namlah_pickup or '',
        'lat': task.x_namlah_origin_lat or None,
        'lng': task.x_namlah_origin_lng or None,
    }
    dropoff = {
        'label': task.x_namlah_dropoff or '',
        'lat': task.x_namlah_dest_lat or None,
        'lng': task.x_namlah_dest_lng or None,
    }
    driver_row = None
    if st == 'enroute':
        drv_user = task.user_ids.sudo()[:1]
        partner = drv_user.partner_id if drv_user else None
        if partner:
            lat, lng, stale = _fresh_coords(partner)
            driver_row = {
                'partnerId': partner.id,
                'name': partner.name or '',
                'semutId': partner.x_namlah_semut_id or '',
                'locationUpdatedAt': partner.x_namlah_location_updated_at.strftime('%Y-%m-%d %H:%M:%S') if partner.x_namlah_location_updated_at else None,
                'stale': stale,
            }
            if not stale:
                driver_row.update({'lat': lat, 'lng': lng})
    assigned = task.user_ids.ids
    rating_key = 'x_namlah_customer_rating' if role == 'customer' else 'x_namlah_driver_rating'
    Task = env['project.task']
    raw_route = getattr(task, 'x_namlah_route_points', '') or ''
    if hasattr(Task, '_namlah_route_points'):
        route_points = Task._namlah_route_points(raw_route)
    else:
        import json
        try:
            route_points = json.loads(raw_route or '[]')
        except (TypeError, ValueError, json.JSONDecodeError):
            route_points = []
    stamp = lambda value: value.strftime('%Y-%m-%d %H:%M:%S') if value else None
    return {
        'taskId': task.id,
        'name': task.name or '',
        'kind': task.x_namlah_job_kind or '',
        'templateCode': task.x_namlah_template_code or '',
        'stage': st,
        'stageName': (task.stage_id.name if task.stage_id else '') or st.title(),
        'pickup': pickup,
        'dropoff': dropoff,
        'fare': task.x_namlah_fare or 0,
        'paymentMethod': task.x_namlah_payment_method or 'cod',
        'distanceMeters': int(task.x_namlah_distance_m or 0),
        'durationSeconds': int(task.x_namlah_duration_s or 0),
        'etaSeconds': int(task.x_namlah_duration_s or 0) if st != 'done' else 0,
        'routePoints': route_points,
        'saleOrderId': task.x_namlah_sale_order_id.id if task.x_namlah_sale_order_id else None,
        'invoiceId': getattr(task, 'x_namlah_invoice_id', False).id if getattr(task, 'x_namlah_invoice_id', False) else None,
        'paymentStatus': getattr(task, 'x_namlah_payment_status', '') or 'unpaid',
        'departedAt': stamp(getattr(task, 'x_namlah_departed_at', False)),
        'arrivedAt': stamp(getattr(task, 'x_namlah_arrived_at', False)),
        'counterpart': '',
        'myRole': role,
        'driver': driver_row,
        'canAccept': (actor.get('roleCode') or '').lower() in TRANSPORT_ROLES
                     and st == 'waiting' and (not assigned or actor['uid'] in assigned),
        'canComplete': st == 'enroute' and (actor['uid'] in assigned or is_ratu_or_admin(actor)),
        'canRate': st == 'done' and role in ('customer', 'driver') and not (task[rating_key] or 0),
        'revision': int(task.write_date.timestamp()) if task.write_date else 0,
    }


def task_audience(env, task):
    """User yang menerima sinyal perubahan task ini."""
    users = set()
    booker = task.x_namlah_store_partner_id.sudo()
    if booker:
        users.update(booker.user_ids.sudo().ids)
    users.update(task.user_ids.sudo().ids)
    koloni = (task.x_namlah_koloni_code or '').strip()
    if koloni:
        ratu = env['res.partner'].sudo().search([
            ('x_namlah_koloni_code', '=', koloni),
            ('x_namlah_role_code', 'in', ['ratu', 'admin']),
        ], limit=50)
        for p in ratu:
            users.update(p.user_ids.sudo().ids)
        # Ratu/admin berdasarkan membership (bukan roleCode partner) juga dapat sinyal.
        try:
            memberships = env['x_namlah.membership'].sudo().search([
                ('x_koloni_code', '=', koloni),
                ('x_role_code', 'in', ['ratu', 'admin']),
                ('x_status', '=', 'active'),
            ], limit=50)
            for member in memberships:
                if member.x_partner_id:
                    users.update(member.x_partner_id.sudo().user_ids.ids)
                if member.x_user_id:
                    users.add(member.x_user_id.id)
        except Exception:
            pass
    try:
        group = env.ref('base.group_system')
        # Odoo 20: field pada res.users adalah `group_ids` (bukan `groups_id`).
        users.update(env['res.users'].sudo().search([('group_ids', 'in', [group.id])], limit=50).ids)
    except Exception as err:
        _logger.warning('task_map audience group_system gagal: %s', err)
    users.discard(False)
    users.discard(None)
    return env['res.users'].sudo().browse(sorted(users))


def notify_task_update(env, task, revision=None):
    """Publish sinyal ringan ke Odoo Bus — best-effort, tidak menggagalkan transaksi."""
    try:
        if not hasattr(env['res.users'], '_bus_send'):
            return 0
        rev = revision or (int(task.write_date.timestamp()) if task.write_date else 0)
        payload = {'taskId': task.id, 'revision': rev, 'stage': stage_key(task), 'ts': rev}
        sent = 0
        for user in task_audience(env, task):
            try:
                user._bus_send('namlah.task_update', payload)
                sent += 1
            except Exception as err:
                _logger.warning('task_map bus _bus_send user %s gagal: %s', user.id, err)
        return sent
    except Exception as err:
        _logger.warning('task_map bus publish task %s gagal: %s', task.id, err)
        return 0
