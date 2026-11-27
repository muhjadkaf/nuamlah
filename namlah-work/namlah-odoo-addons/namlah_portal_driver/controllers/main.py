import logging
import re

from odoo import http
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import KURIR_COURSE_NAME, course_completed, jastip_paid_total

_logger = logging.getLogger(__name__)

DRIVER_ROLES = ('kurir', 'driver', 'ojek', 'angkutan',
                'becak', 'taxi', 'angkot', 'buskota', 'kereta', 'shuttle', 'antarkota')
STAGE_KEYS = {'driver_waiting': 'waiting', 'driver_enroute': 'enroute', 'driver_done': 'done'}
STAGE_LABELS = {'waiting': 'Menunggu', 'enroute': 'Diantar', 'done': 'Sampai'}
KIND_LABELS = {'ojek_lokal': 'Ojek Lokal', 'kurir': 'Kurir', 'jastip': 'Jastip'}


def _format_rupiah(amount):
    try:
        value = int(round(float(amount or 0)))
    except (TypeError, ValueError):
        value = 0
    return 'Rp ' + format(value, ',').replace(',', '.')


class NamlahPortalDriver(http.Controller):

    # ------------------------------------------------------------------
    # Context helpers
    # ------------------------------------------------------------------
    def _actor(self):
        """Identitas actor dari sesi portal (sudo, manual isolation)."""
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
        roles = []
        for row in memberships:
            if row.x_role_code and row.x_role_code not in roles:
                roles.append(row.x_role_code)
        if not roles and partner.x_namlah_role_code:
            roles = [partner.x_namlah_role_code]
        koloni_name = koloni_code
        if koloni_code:
            koloni = request.env['res.partner'].sudo().search(
                [('x_namlah_koloni_code', '=', koloni_code), ('x_namlah_is_koloni', '=', True)], limit=1,
            )
            if koloni:
                koloni_name = koloni.name
        return {
            'uid': user.id,
            'partner_id': partner.id,
            'name': partner.name or user.name or 'Pengemudi',
            'semut_id': partner.x_namlah_semut_id or partner.ref or '',
            'koloni_code': koloni_code,
            'koloni_name': koloni_name,
            'roles': [r.lower() for r in roles],
        }

    def _is_driver(self, actor):
        roles = actor['roles']
        if any(r in DRIVER_ROLES for r in roles):
            return True
        return any(r in ('ratu', 'admin') for r in roles)

    def _koloni_projects(self, koloni_code):
        if not koloni_code:
            return request.env['project.project'].sudo()
        return request.env['project.project'].sudo().search([
            ('x_namlah_template_code', '=', 'driver_jobs'),
            ('x_namlah_koloni_code', '=', koloni_code),
        ], limit=5)

    def _stages_for(self, project_ids):
        stages = request.env['project.task.type'].sudo().search(
            [('project_ids', 'in', project_ids)], order='sequence asc',
        )
        return [
            {'id': s.id, 'name': s.name, 'step': (s.x_namlah_sop_step_code or '').strip(), 'fold': bool(s.fold)}
            for s in stages
        ]

    def _stage_id(self, stages, step):
        for stage in stages:
            if stage['step'] == step:
                return stage['id']
        return None

    def _load_task(self, actor, task_id):
        projects = self._koloni_projects(actor['koloni_code'])
        if not projects:
            return None, None, 'Wilayah Anda belum memiliki project pengemudi.'
        task = request.env['project.task'].sudo().search([
            ('id', '=', task_id),
            ('project_id', 'in', projects.ids),
        ], limit=1)
        if not task:
            return None, None, 'Tugas tidak ditemukan di wilayah Anda.'
        stages = self._stages_for(projects.ids)
        return task, stages, None

    def _task_payload(self, task, actor, stage_by_id):
        stage = stage_by_id.get(task.stage_id.id if task.stage_id else None) or {}
        users = task.user_ids
        return {
            'id': task.id,
            'name': task.name or f'Job {task.id}',
            'kind': KIND_LABELS.get(task.x_namlah_job_kind or '', task.x_namlah_job_kind or 'Kurir'),
            'fare': task.x_namlah_fare or 0,
            'fare_label': _format_rupiah(task.x_namlah_fare or 0),
            'pickup': task.x_namlah_pickup or '—',
            'dropoff': task.x_namlah_dropoff or '—',
            'passenger': task.x_namlah_passenger or '',
            'stage': STAGE_KEYS.get(stage.get('step') or '', 'waiting'),
            'stage_name': stage.get('name') or 'Menunggu',
            'assigned_to_me': actor['uid'] in users.ids,
            'assigned_names': ', '.join(u.name or u.login or '' for u in users),
            'updated': task.write_date.strftime('%d %b %Y %H:%M') if task.write_date else '',
        }

    def _jobs(self, actor):
        projects = self._koloni_projects(actor['koloni_code'])
        if not projects:
            return [], []
        stages = self._stages_for(projects.ids)
        stage_by_id = {s['id']: s for s in stages}
        tasks = request.env['project.task'].sudo().search([
            ('project_id', 'in', projects.ids),
            ('x_namlah_job_kind', 'in', ['ojek_lokal', 'kurir', 'jastip']),
        ], order='write_date desc', limit=100)
        jobs = [self._task_payload(task, actor, stage_by_id) for task in tasks]
        order = {'waiting': 0, 'enroute': 1, 'done': 2}
        jobs.sort(key=lambda j: order.get(j['stage'], 0))
        return jobs, stages

    def _summary(self, jobs):
        done = [j for j in jobs if j['stage'] == 'done']
        return {
            'waiting': len([j for j in jobs if j['stage'] == 'waiting']),
            'enroute': len([j for j in jobs if j['stage'] == 'enroute']),
            'done': len(done),
            'fare_total': _format_rupiah(sum(j['fare'] for j in done)),
        }

    def _guard_driver(self):
        """(actor, allowed, reason) — semua moda transportasi wajib onboarding, PIC/Admin bypass."""
        actor = self._actor()
        roles = actor['roles']
        if not (self._is_driver(actor) or any(r in ('ratu', 'admin') for r in roles)):
            return actor, False, None
        if any(r in ('ratu', 'admin') for r in roles):
            return actor, True, None
        if not course_completed(actor.get('partner_id'), KURIR_COURSE_NAME):
            return actor, False, (
                'Onboarding Wajib Kurir & Angkutan belum selesai. Buka /slides/4, '
                'selesaikan semua materi dan luluskan kuisnya — akses terbuka otomatis setelah lulus.'
            )
        return actor, True, None

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------
    @http.route('/namlah/driver', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def driver_home(self, stage=None, msg=None, style=None, **kwargs):
        actor, allowed, reason = self._guard_driver()
        if not allowed:
            return request.render('namlah_portal_driver.driver_forbidden', {
                'page_name': 'namlah_driver_forbidden',
                'message': reason,
            }, status=403)
        jobs, stages = self._jobs(actor)
        summary = self._summary(jobs)
        valid = ('waiting', 'enroute', 'done')
        active_tab = (stage or '').strip().lower()
        if active_tab not in valid:
            active_tab = ''
        visible = [j for j in jobs if not active_tab or j['stage'] == active_tab]
        return request.render('namlah_portal_driver.driver_home', {
            'page_name': 'namlah_driver',
            'actor': actor,
            'jobs': visible,
            'all_jobs': jobs,
            'summary': summary,
            'active_tab': active_tab,
            'message': (msg or '').strip()[:200],
            'message_style': 'ok' if (style or 'ok') == 'ok' else 'err',
        })

    @http.route('/namlah/driver/jobs/<int:task_id>', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def driver_job_detail(self, task_id, msg=None, style=None, **kwargs):
        actor, allowed, reason = self._guard_driver()
        if not allowed:
            return request.render('namlah_portal_driver.driver_forbidden', {
                'page_name': 'namlah_driver_forbidden',
                'message': reason,
            }, status=403)
        task, stages, error = self._load_task(actor, task_id)
        if error:
            return request.render('namlah_portal_driver.driver_job_detail', {
                'page_name': 'namlah_driver_job',
                'actor': actor,
                'job': None,
                'error': error,
                'message': '',
                'message_style': 'err',
            }, status=404)
        stage_by_id = {s['id']: s for s in stages}
        job = self._task_payload(task, actor, stage_by_id)
        return request.render('namlah_portal_driver.driver_job_detail', {
            'page_name': 'namlah_driver_job',
            'actor': actor,
            'job': job,
            'error': '',
            'message': (msg or '').strip()[:200],
            'message_style': 'ok' if (style or 'ok') == 'ok' else 'err',
        })

    # ------------------------------------------------------------------
    # Actions (form POST + redirect, CSRF default aktif)
    # ------------------------------------------------------------------
    @http.route('/namlah/driver/jobs/<int:task_id>/accept', type='http', auth='user',
                website=True, sitemap=False, methods=['POST'])
    def driver_job_accept(self, task_id, **kwargs):
        actor, allowed, reason = self._guard_driver()
        if not allowed:
            return request.render('namlah_portal_driver.driver_forbidden', {
                'page_name': 'namlah_driver_forbidden',
                'message': reason,
            }, status=403)
        task, stages, error = self._load_task(actor, task_id)
        if error:
            return request.redirect('/namlah/driver?style=err&msg=' + _enc(error))

        waiting_id = self._stage_id(stages, 'driver_waiting')
        enroute_id = self._stage_id(stages, 'driver_enroute')
        if not waiting_id or not enroute_id:
            return request.redirect('/namlah/driver?style=err&msg=Stage%20driver_jobs%20belum%20dikonfigurasi')

        current_stage_id = task.stage_id.id if task.stage_id else None
        if current_stage_id != waiting_id:
            return request.redirect(f'/namlah/driver/jobs/{task_id}?style=err&msg=Tugas%20ini%20sudah%20diambil%20atau%20selesai')
        assigned = task.user_ids.ids
        if assigned and actor['uid'] not in assigned:
            return request.redirect(f'/namlah/driver/jobs/{task_id}?style=err&msg=Sudah%20diambil%20pengemudi%20lain')

        task.namlah_assign([(4, actor['uid'])])
        task.namlah_set_stage(stage=enroute_id, mobile_status='driver_enroute')
        task.message_post(
            body=f"Order diambil oleh {actor['semut_id']} dari Portal Driver.",
            subtype_xmlid='mail.mt_note',
        )
        return request.redirect(f'/namlah/driver/jobs/{task_id}?msg=Job%20diambil.%20Selamat%20jalan!')

    @http.route('/namlah/driver/jobs/<int:task_id>/complete', type='http', auth='user',
                website=True, sitemap=False, methods=['POST'])
    def driver_job_complete(self, task_id, note=None, **kwargs):
        actor, allowed, reason = self._guard_driver()
        if not allowed:
            return request.render('namlah_portal_driver.driver_forbidden', {
                'page_name': 'namlah_driver_forbidden',
                'message': reason,
            }, status=403)
        task, stages, error = self._load_task(actor, task_id)
        if error:
            return request.redirect('/namlah/driver?style=err&msg=' + _enc(error))

        done_id = self._stage_id(stages, 'driver_done')
        if not done_id:
            return request.redirect('/namlah/driver?style=err&msg=Stage%20selesai%20belum%20dikonfigurasi')

        privileged = any(r in ('ratu', 'admin') for r in actor['roles'])
        assigned = task.user_ids.ids
        if not privileged and actor['uid'] not in assigned:
            return request.redirect(f'/namlah/driver/jobs/{task_id}?style=err&msg=Tugas%20ini%20bukan%20tugas%20Anda')

        # ---- guard jastip prepaid: kurir tidak bisa menyelesaikan sebelum lunas (sama dgn API)
        if (task.x_namlah_job_kind or '') == 'jastip' and task.x_namlah_sale_order_id:
            jastip_so = task.x_namlah_sale_order_id
            if getattr(jastip_so, 'x_jastip_prepaid', False):
                if jastip_paid_total(jastip_so) + 1.0 < (jastip_so.amount_total or 0.0):
                    return request.redirect(
                        f'/namlah/driver/jobs/{task_id}?style=err&msg=Order%20jastip%20PREPAID%20belum%20lunas%20'
                        f'(QRIS%2FXendit).%20Konfirmasi%20pembayaran%20dulu')

        note = (note or '').strip()[:200]
        task.namlah_set_stage(
            stage=done_id,
            proof_status='submitted',
            mobile_status='driver_done',
        )
        task.message_post(
            body=note or f"Order selesai ({actor['semut_id']}) via Portal Driver.",
            subtype_xmlid='mail.mt_note',
        )
        return request.redirect(f'/namlah/driver/jobs/{task_id}?msg=Job%20selesai.%20Terima%20kasih!')


def _enc(text):
    from urllib.parse import quote
    return quote(text or '', safe='')
