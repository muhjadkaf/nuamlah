"""Peta task realtime (webapp) — `GET /api/transport/map`.

Semua pembatasan data terjadi di server lewat `visible_task_domain()` dan
`serialize_task_for_map()` (lihat `task_map_shared.py`). Klien hanya merender
yang dikirim endpoint ini; sinyal Odoo Bus tidak pernah membawa koordinat.
"""
from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route

from .helpers import get_actor, is_admin, json_error, json_ok, require_api_session, service_env
from .task_map_shared import MOBILE_BY_STAGE, serialize_task_for_map, visible_task_domain


class NamlahTaskMap(http.Controller):

    @namlah_route('/api/transport/map', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_map(self, kind=None, stage=None, taskId=None, activeOnly=None, template=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not actor.get('koloniCode') and not is_admin(actor):
            return json_error(403, 'Akun belum terhubung ke koloni.')

        env = service_env()
        domain = visible_task_domain(actor)
        if kind:
            wanted_kind = str(kind).strip().lower()
            aliases = {
                'ojek': 'ojek_lokal', 'ojek_lokal': 'ojek_lokal', 'motor': 'ojek_lokal',
                'kurir': 'kurir', 'courier': 'kurir', 'delivery': 'kurir',
                'jastip': 'jastip',
            }
            wanted_kind = aliases.get(wanted_kind, wanted_kind)
            if wanted_kind:
                domain.append(('x_namlah_job_kind', '=', wanted_kind))
        if template:
            wanted_template = str(template).strip().lower()
            aliases = {
                'ojek': 'ojek_trip_flow', 'ojek_trip': 'ojek_trip_flow',
                'kurir': 'kurir_delivery_flow', 'delivery': 'kurir_delivery_flow',
            }
            domain.append(('x_namlah_template_code', '=', aliases.get(wanted_template, wanted_template)))
        wanted_stage = (str(stage or '').strip().lower())
        if wanted_stage in MOBILE_BY_STAGE:
            domain.append(('x_namlah_mobile_status', '=', MOBILE_BY_STAGE[wanted_stage]))
        elif str(activeOnly or '').lower() in ('1', 'true', 'yes'):
            domain.append(('x_namlah_mobile_status', '!=', 'driver_done'))
        if taskId:
            try:
                domain.append(('id', '=', int(taskId)))
            except (TypeError, ValueError):
                return json_error(400, 'taskId tidak valid.')

        tasks = env['project.task'].search(domain, order='write_date desc', limit=100)
        rows = []
        for task in tasks:
            row = serialize_task_for_map(env, task, actor)
            if row['myRole'] == 'customer':
                assigned = task.user_ids.sudo()
                row['counterpart'] = (assigned[0].partner_id.name if assigned else '') or 'Ojek belum ditugaskan'
            elif row['myRole'] == 'driver':
                booker = task.x_namlah_store_partner_id.sudo()
                row['counterpart'] = (booker.name if booker else '') or (task.x_namlah_passenger or 'Penumpang')
            else:
                row['counterpart'] = task.name or ''
            rows.append(row)

        # Posisi bus saat snapshot diambil dipakai klien sebagai `last` saat
        # berlangganan — tidak ada backlog, dan tidak ada celah antara fetch
        # awal dan subscribe (lihat desain §5).
        try:
            bus_last = env['bus.bus'].sudo()._bus_last_id()
        except Exception:
            bus_last = 0

        return json_ok({
            'role': actor.get('roleCode') or 'member',
            'koloniCode': actor.get('koloniCode') or '',
            'rev': max((r['revision'] for r in rows), default=0),
            'busLastId': bus_last,
            'tasks': rows,
        })
