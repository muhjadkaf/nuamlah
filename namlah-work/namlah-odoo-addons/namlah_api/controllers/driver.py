""" Driver Jobs API — kontrak sama dengan `namlah-superapp` (`lib/driverJobs.ts`) """
import logging

from odoo import fields, http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import DRIVER_ROLES, TRANSPORT_ROLES, KURIR_COURSE_NAME, course_completed, get_actor, is_admin, is_ratu_or_admin, jastip_paid_total, json_error, json_ok, koloni_or_admin, read_json_body, service_env
from .transport_share import send_trip_receipt

_logger = logging.getLogger(__name__)

STAGE_KEYS = {'driver_waiting': 'waiting', 'driver_enroute': 'enroute', 'driver_done': 'done'}


class NamlahDriver(http.Controller):
    # ---------------------------------------------------------- helpers
    @staticmethod
    def _koloni_projects(actor):
        return service_env()['project.project'].search([
            ('x_namlah_template_code', '=', 'driver_jobs'),
            *koloni_or_admin(actor, 'x_namlah_koloni_code'),
        ], limit=is_admin(actor) and 200 or 5)

    @staticmethod
    def _stages_for(project_ids):
        stages = service_env()['project.task.type'].search([('project_ids', 'in', project_ids)], order='sequence asc')
        out = []
        for stage in stages:
            step = (stage.x_namlah_sop_step_code or '').strip()
            out.append({'id': stage.id, 'name': stage.name, 'step': step, 'fold': bool(stage.fold)})
        return out

    @staticmethod
    def _load_task(actor, task_id):
        projects = NamlahDriver._koloni_projects(actor)
        if not projects:
            return None, None, 'Koloni Anda belum memiliki project pengemudi.'
        task = service_env()['project.task'].search([
            ('id', '=', task_id),
            ('project_id', 'in', projects.ids),
        ], limit=1)
        if not task:
            return None, None, 'Tugas tidak ditemukan di koloni Anda.'
        # Admin lintas-koloni bisa melihat banyak project driver_jobs. Stage
        # harus diambil dari project task itu sendiri, bukan dari gabungan
        # semua project (kalau tidak, step driver_waiting/driver_done bisa
        # salah petakan ke stage project lain).
        stages = NamlahDriver._stages_for([task.project_id.id])
        return task, stages, None

    @staticmethod
    def _find_stage_id(stages, step):
        for stage in stages:
            if stage['step'] == step:
                return stage['id']
        return None

    # ---------------------------------------------------------- list
    @namlah_route('/api/driver/jobs', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def list_jobs(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni. Login ulang atau hubungi Ratu Koloni.')
        role = (actor['roleCode'] or '').lower()
        if role not in DRIVER_ROLES and not is_ratu_or_admin(actor):
            return json_error(403, 'Role akun Anda belum terdaftar sebagai pengemudi.')
        if role in TRANSPORT_ROLES and role not in ('admin', 'ratu') and not course_completed(actor.get('partnerId'), KURIR_COURSE_NAME):
            return json_error(403, 'Onboarding Wajib Kurir & Angkutan belum selesai — buka kursus /slides/4 dan lulus kuisnya.')

        projects = self._koloni_projects(actor)
        if not projects:
            return json_ok({'jobs': [], 'summary': {'waiting': 0, 'enroute': 0, 'done': 0, 'fareToday': 0}})

        stages = self._stages_for(projects.ids)
        stage_by_id = {s['id']: s for s in stages}
        tasks = service_env()['project.task'].search([
            ('project_id', 'in', projects.ids),
            ('x_namlah_job_kind', 'in', ['ojek_lokal', 'kurir', 'jastip']),
        ], order='write_date desc', limit=100)

        user_ids = set()
        for task in tasks:
            user_ids.update(task.user_ids.ids)
        names = {}
        if user_ids:
            for user in service_env()['res.users'].browse(list(user_ids)):
                names[user.id] = (user.name or user.login or '').strip()

        jobs = []
        for task in tasks:
            stage_id = task.stage_id.id if task.stage_id else None
            stage = stage_by_id.get(stage_id) or {}
            jobs.append({
                'id': task.id,
                'name': task.name,
                'kind': (task.x_namlah_job_kind or 'kurir'),
                'fare': task.x_namlah_fare or 0,
                'pickup': task.x_namlah_pickup or '',
                'dropoff': task.x_namlah_dropoff or '',
                'pickupLat': task.x_namlah_origin_lat or None,
                'pickupLng': task.x_namlah_origin_lng or None,
                'dropoffLat': task.x_namlah_dest_lat or None,
                'dropoffLng': task.x_namlah_dest_lng or None,
                'distanceMeters': int(task.x_namlah_distance_m or 0),
                'durationSeconds': int(task.x_namlah_duration_s or 0),
                'paymentMethod': task.x_namlah_payment_method or 'cod',
                'passenger': task.x_namlah_passenger or '',
                'stage': STAGE_KEYS.get(stage.get('step') or '', 'waiting'),
                'stageName': stage.get('name') or 'Menunggu',
                'assignedToMe': actor['uid'] in task.user_ids.ids,
                'assignedNames': [names[i] for i in task.user_ids.ids if i in names],
            })
        order = {'waiting': 0, 'enroute': 1, 'done': 2}
        jobs.sort(key=lambda j: order.get(j['stage'], 0))
        done = [j for j in jobs if j['stage'] == 'done']
        return json_ok({
            'jobs': jobs,
            'summary': {
                'waiting': len([j for j in jobs if j['stage'] == 'waiting']),
                'enroute': len([j for j in jobs if j['stage'] == 'enroute']),
                'done': len(done),
                'fareToday': sum(j['fare'] for j in done),
            },
        })

    # ---------------------------------------------------------- accept
    @namlah_route('/api/driver/jobs/<int:task_id>/accept', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def accept_job(self, task_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        role = (actor['roleCode'] or '').lower()
        if role not in DRIVER_ROLES and not is_ratu_or_admin(actor):
            return json_error(403, 'Role akun Anda belum terdaftar sebagai pengemudi.')
        if role in TRANSPORT_ROLES and role not in ('admin', 'ratu') and not course_completed(actor.get('partnerId'), KURIR_COURSE_NAME):
            return json_error(403, 'Onboarding Wajib Kurir & Angkutan belum selesai — buka kursus /slides/4 dan lulus kuisnya.')

        task, stages, error = self._load_task(actor, task_id)
        if error:
            return json_error(404 if task is None else 403, error)

        body = read_json_body()
        try:
            fare_override = float(body.get('fare')) if body.get('fare') not in (None, '') else None
        except (TypeError, ValueError):
            fare_override = None

        waiting_id = self._find_stage_id(stages, 'driver_waiting')
        enroute_id = self._find_stage_id(stages, 'driver_enroute')
        if not waiting_id or not enroute_id:
            return json_error(500, 'Stage driver_jobs belum dikonfigurasi di project pengemudi.')

        current_stage_id = task.stage_id.id if task.stage_id else None
        if current_stage_id != waiting_id:
            return json_error(409, 'Tugas ini sudah diambil atau sudah selesai.')

        assigned = task.user_ids.ids
        if assigned and actor['uid'] not in assigned:
            return json_error(409, 'Tugas ini sudah diambil pengemudi lain.')

        # Fase 2: assignment dan stage lewat Service API owner (event misi.diambil).
        task.namlah_assign([(4, actor['uid'])], actor=actor)
        extra = {}
        if fare_override is not None and fare_override >= 0:
            extra['x_namlah_fare'] = fare_override
        if hasattr(task, 'x_namlah_departed_at') and not task.x_namlah_departed_at:
            extra['x_namlah_departed_at'] = fields.Datetime.now()
        task.namlah_set_stage(
            stage=enroute_id,
            actor=actor,
            mobile_status='driver_enroute',
            extra_vals=extra,
        )
        task.message_post(body=f"Order diambil oleh {actor['semutId']} dari aplikasi pengemudi." + (f" Tarif disesuaikan jadi Rp {fare_override:,.0f}." if fare_override is not None else ''), subtype_xmlid='mail.mt_note')
        return json_ok({'taskId': task.id, 'fare': task.x_namlah_fare})

    # ---------------------------------------------------------- complete
    @namlah_route('/api/driver/jobs/<int:task_id>/complete', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def complete_job(self, task_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        role = (actor['roleCode'] or '').lower()
        if role in TRANSPORT_ROLES and role not in ('admin', 'ratu') and not course_completed(actor.get('partnerId'), KURIR_COURSE_NAME):
            return json_error(403, 'Onboarding Wajib Kurir & Angkutan belum selesai — buka kursus /slides/4 dan lulus kuisnya.')

        body = read_json_body()
        note = str(body.get('note') or '').strip()

        task, stages, error = self._load_task(actor, task_id)
        if error:
            return json_error(404 if task is None else 403, error)

        done_id = self._find_stage_id(stages, 'driver_done')
        if not done_id:
            return json_error(500, 'Stage selesai belum dikonfigurasi di project pengemudi.')

        role = (actor['roleCode'] or '').lower()
        privileged = role in ('ratu', 'admin')
        assigned = task.user_ids.ids
        if not privileged and actor['uid'] not in assigned:
            return json_error(403, 'Tugas ini bukan tugas Anda.')

        # ---- guard jastip prepaid: kurir tidak bisa menyelesaikan sebelum lunas
        if (task.x_namlah_job_kind or '') == 'jastip' and task.x_namlah_sale_order_id:
            jastip_so = task.x_namlah_sale_order_id
            if getattr(jastip_so, 'x_jastip_prepaid', False):
                if jastip_paid_total(jastip_so) + 1.0 < (jastip_so.amount_total or 0.0):
                    return json_error(409, 'Order jastip ini PREPAID dan belum lunas (QRIS/Xendit). '
                                           'Konfirmasi pembayaran dulu sebelum menyelesaikan.')

        stage_vals = {}
        if hasattr(task, 'x_namlah_arrived_at') and not task.x_namlah_arrived_at:
            stage_vals['x_namlah_arrived_at'] = fields.Datetime.now()
        task.namlah_set_stage(
            stage=done_id,
            actor=actor,
            proof_status='submitted',
            mobile_status='driver_done',
            extra_vals=stage_vals,
        )
        task.message_post(
            body=note or f"Order selesai ({actor['semutId']}) via aplikasi pengemudi.",
            subtype_xmlid='mail.mt_note',
        )

        # Satu trip = satu SO + satu invoice customer. Invoice menggantikan
        # jurnal rekap pendapatan internal agar tidak dobel pendapatan.
        receipt = None
        receipt_error = None
        env = service_env()
        kind = (task.x_namlah_job_kind or '').strip().lower()
        if hasattr(task, '_namlah_trip_receipt'):
            try:
                invoice = env['account.move'].sudo()
                billable = kind in ('ojek_lokal', 'kurir') and float(task.x_namlah_fare or 0) > 0
                jastip_with_so = kind == 'jastip' and bool(task.x_namlah_sale_order_id)
                if billable or jastip_with_so:
                    invoice = task._namlah_ensure_trip_invoice()
                receipt = task._namlah_trip_receipt()
                if invoice:
                    logs = send_trip_receipt(env, task, receipt, actor=actor)
                    task.message_post(
                        body=(
                            f'Invoice {invoice.name or ""} dibuat untuk trip #{task.id}. '
                            f'Struk dikirim ke customer via WhatsApp ({len(logs)} log).'
                        ),
                        subtype_xmlid='mail.mt_note',
                    )
            except Exception as err:
                receipt_error = str(err) or 'Gagal membuat struk.'
                _logger.warning('Struk trip %s gagal: %s', task.id, err, exc_info=True)
        return json_ok({
            'taskId': task.id,
            'receipt': receipt,
            'invoiceId': receipt.get('invoiceId') if receipt else None,
            'receiptError': receipt_error,
        })
