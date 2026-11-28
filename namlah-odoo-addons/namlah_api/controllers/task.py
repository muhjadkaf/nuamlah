"""Tasks API — create/update/archive + stage mission & proof (kontrak Next)."""
import logging
from datetime import datetime

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

# Fase 2: satu-satunya daftar status proof ada di owner namlah_project.
from odoo.addons.namlah_project.models.mission_service import _NAMLAH_PROOF_STATUSES

from .helpers import get_actor, is_admin, is_ratu_or_admin, json_error, json_ok, read_json_body, service_env

_logger = logging.getLogger(__name__)


def _find_task(task_id):
    """Resolve taskId: angka → id; namlah_task.<suffix> → external id / plan_code / name."""
    env = service_env()
    raw = str(task_id or '').strip()
    if not raw:
        return None
    if raw.isdigit():
        return env['project.task'].browse(int(raw)).exists() or None
    suffix = raw[len('namlah_task.'):] if raw.startswith('namlah_task.') else raw
    # external id lookup (modul yang membuat external id namlah_task.*)
    try:
        record = env.ref(f'namlah_task.{suffix}', raise_if_not_found=False)
        if record:
            return record
    except Exception:
        pass
    task = env['project.task'].search([('x_namlah_plan_code', '=', raw)], limit=1)
    if task:
        return task
    task = env['project.task'].search([('x_namlah_plan_code', '=', suffix)], limit=1)
    if task:
        return task
    task = env['project.task'].search([('name', 'ilike', raw)], limit=1)
    return task or None


def _resolve_stage(stage_code):
    env = service_env()
    stage = env['project.task.type'].search([('x_namlah_sop_step_code', '=', stage_code)], limit=1)
    if stage:
        return stage
    stage = env['project.task.type'].search([('name', 'ilike', stage_code)], limit=1)
    return stage or None


def _can_manage(actor):
    """Tulis task hanya Ratu/admin (termasuk PIC ber-membership ratu/admin)."""
    return bool(actor) and is_ratu_or_admin(actor)


def _koloni_scope_ok(actor, koloni_code):
    """Admin lintas koloni; Ratu non-admin hanya koloninya sendiri."""
    if is_admin(actor):
        return True
    code = (koloni_code or '').strip()
    return not code or code == (actor.get('koloniCode') or '').strip()


def _task_scope_ok(actor, task):
    return _koloni_scope_ok(actor, task.x_namlah_koloni_code)


def _parse_due_date(value):
    """Terima YYYY-MM-DD; kembalikan (nilai untuk Odoo, pesan galat)."""
    raw = str(value or '').strip()
    if not raw:
        return False, None
    try:
        return datetime.strptime(raw, '%Y-%m-%d').strftime('%Y-%m-%d'), None
    except ValueError:
        return None, 'dueDate harus berformat YYYY-MM-DD.'


def _resolve_project(env, project_id, koloni_code, actor):
    """Project eksplisit, atau project koloni. Empty recordset = tanpa project."""
    if project_id not in (None, '', False):
        try:
            project_id = int(project_id)
        except (TypeError, ValueError):
            return None, 'projectId harus berupa angka.'
        if project_id <= 0:
            return None, 'projectId tidak valid.'
        project = env['project.project'].browse(project_id).exists()
        if not project:
            return None, 'Project tidak ditemukan.'
        if not _koloni_scope_ok(actor, project.x_namlah_koloni_code):
            return None, 'Project ini bukan milik koloni Anda.'
        return project, None
    if koloni_code:
        project = env['project.project'].search([
            ('x_namlah_koloni_code', '=', koloni_code),
        ], limit=1, order='id asc')
        return project, None
    return env['project.project'], None


def _resolve_assignee(env, partner_id):
    """assigneePartnerId -> user Odoo (partner harus punya user)."""
    try:
        partner_id = int(partner_id)
    except (TypeError, ValueError):
        return None, 'assigneePartnerId harus berupa angka.'
    if partner_id <= 0:
        return None, 'assigneePartnerId tidak valid.'
    partner = env['res.partner'].browse(partner_id).exists()
    if not partner:
        return None, 'Partner penerima tugas tidak ditemukan.'
    user = partner.user_ids.sudo()[:1]
    if not user:
        return None, 'Partner penerima tugas belum memiliki user Odoo.'
    return user, None


_PRIORITY_VALUES = {
    '0': '0', 'low': '0',
    '1': '1', 'medium': '1',
    '2': '2', 'high': '2',
    '3': '3', 'urgent': '3',
}


def _parse_priority(value):
    raw = str(value or '').strip().lower()
    if raw not in _PRIORITY_VALUES:
        return None, 'priority harus low|medium|high|urgent (atau 0..3).'
    return _PRIORITY_VALUES[raw], None


def _audit(task, actor, action):
    """Jejak actor asli di chatter — identitas gateway tetap teknis (uid=2)."""
    who = actor.get('semutId') or actor.get('login') or 'uid=%s' % actor.get('uid')
    try:
        task.message_post(
            body=f'Aktivitas: {action} · oleh {who} ({actor.get("roleCode") or "-"})',
            subtype_xmlid='mail.mt_note',
        )
    except Exception:
        _logger.warning('task audit chatter gagal untuk task %s', task.id, exc_info=True)


class NamlahTasks(http.Controller):
    # ---------------------------------------------------------- options
    @namlah_route('/api/tasks/stages', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def task_stages(self, koloniCode=None, projectId=None):
        """Daftar stage untuk dropdown form aktivitas (Ratu/admin)."""
        actor = get_actor()
        if not _can_manage(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh melihat daftar tahap.')
        koloni_code = str(koloniCode or request.httprequest.args.get('koloniCode') or '').strip()
        raw_project = projectId if projectId not in (None, '', False) else request.httprequest.args.get('projectId')

        env = service_env()
        projects = env['project.project']
        if raw_project not in (None, '', False):
            try:
                project_id = int(raw_project)
            except (TypeError, ValueError):
                return json_error(400, 'projectId harus berupa angka.')
            if project_id <= 0:
                return json_error(400, 'projectId tidak valid.')
            projects = env['project.project'].browse(project_id).exists()
            if not projects:
                return json_error(404, 'Project tidak ditemukan.')
            if not _koloni_scope_ok(actor, projects.x_namlah_koloni_code):
                return json_error(403, 'Anda tidak memiliki akses ke koloni ini.')
        elif koloni_code:
            if not _koloni_scope_ok(actor, koloni_code):
                return json_error(403, 'Anda tidak memiliki akses ke koloni ini.')
            projects = env['project.project'].search([
                ('x_namlah_koloni_code', '=', koloni_code),
            ], limit=50, order='id asc')
        elif not is_admin(actor):
            projects = env['project.project'].search([
                ('x_namlah_koloni_code', '=', (actor.get('koloniCode') or '').strip()),
            ], limit=50, order='id asc')

        scoped = bool(raw_project not in (None, '', False) or koloni_code or not is_admin(actor))
        if not scoped:
            stages = env['project.task.type'].search([], limit=200, order='sequence asc, id asc')
        elif not projects:
            stages = env['project.task.type']
        else:
            stages = env['project.task.type'].search([
                ('project_ids', 'in', projects.ids),
            ], limit=200, order='sequence asc, id asc')

        items = []
        for stage in stages:
            name = (stage.name or '').strip()
            if not name:
                continue
            code = ''
            if 'x_namlah_sop_step_code' in stage._fields:
                code = (stage.x_namlah_sop_step_code or '').strip()
            items.append({
                'id': stage.id,
                'stageCode': code or name,
                'name': name,
                'sequence': stage.sequence if 'sequence' in stage._fields else 10,
            })
        items.sort(key=lambda row: (row['sequence'], row['id']))
        return json_ok({'stages': items, 'total': len(items)})

    # ---------------------------------------------------------- create
    @namlah_route('/api/tasks', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def task_create(self):
        actor = get_actor()
        if not _can_manage(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh membuat aktivitas.')

        body = read_json_body()
        title = str(body.get('title') or '').strip()
        if not title:
            return json_error(400, 'title wajib diisi.')

        koloni_code = str(body.get('koloniCode') or '').strip() or (actor.get('koloniCode') or '').strip()
        if not _koloni_scope_ok(actor, koloni_code):
            return json_error(403, 'Anda tidak memiliki akses ke koloni ini.')

        env = service_env()
        project, error = _resolve_project(env, body.get('projectId'), koloni_code, actor)
        if error:
            return json_error(400, error)

        user, error = (None, None)
        if body.get('assigneePartnerId') not in (None, '', False):
            user, error = _resolve_assignee(env, body.get('assigneePartnerId'))
            if error:
                return json_error(400, error)

        due_date, error = _parse_due_date(body.get('dueDate'))
        if error:
            return json_error(400, error)

        stage = None
        stage_code = str(body.get('stageCode') or '').strip()
        if stage_code:
            stage = _resolve_stage(stage_code)
            if not stage:
                return json_error(400, f'Stage dengan kode {stage_code} tidak ditemukan di Odoo.')

        kind = str(body.get('kind') or 'umum').strip()[:32] or 'umum'
        template_code = str(body.get('templateCode') or '').strip()
        if not template_code and project and (project.x_namlah_template_code or '') == 'driver_jobs':
            template_code = ('kurir_delivery_flow' if kind in ('kurir', 'jastip')
                             else 'ojek_trip_flow' if kind == 'ojek_lokal' else '')
        vals = {
            'name': title[:200],
            'project_id': project.id if project else False,
            'description': str(body.get('description') or '').strip(),
            'date_deadline': due_date or False,
            # Belum ada field khusus "jenis tugas"; x_namlah_job_kind adalah
            # Char yang dipakai Kanban sebagai `jobKind` (lihat koloni.py).
            'x_namlah_job_kind': kind,
            'x_namlah_koloni_code': koloni_code or False,
            'x_namlah_source_app': 'namlah-superapp',
            'x_namlah_template_code': template_code or False,
            'x_namlah_actor_partner_id': actor['partnerId'],
            'x_namlah_semut_id': actor.get('semutId') or '',
            'x_namlah_role_code': actor.get('roleCode') or '',
            'x_namlah_mobile_status': 'synced',
        }
        if stage:
            vals['stage_id'] = stage.id
        if user:
            vals['user_ids'] = [(6, 0, [user.id])]
            vals['x_namlah_assignee_ids'] = [(6, 0, [user.id])]

        try:
            # Service API owner: create() tetap yang mempublish misi.dibuat.
            task = env['project.task'].namlah_create_mission(vals)
        except Exception as err:
            _logger.exception('task create gagal untuk actor %s', actor.get('uid'))
            return json_error(400, str(err) or 'Gagal membuat aktivitas.')
        _audit(task, actor, 'dibuat')
        return json_ok({'id': task.id})

    # ---------------------------------------------------------- update
    @namlah_route('/api/tasks/<string:task_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def task_update(self, task_id):
        actor = get_actor()
        if not _can_manage(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh mengubah aktivitas.')

        body = read_json_body()
        env = service_env()
        task = _find_task(task_id)
        if not task:
            return json_error(404, f'Task Odoo tidak ditemukan untuk {task_id}.')
        if not _task_scope_ok(actor, task):
            return json_error(403, 'Task ini bukan milik koloni Anda.')

        vals = {}
        assignee_ids = None
        if 'title' in body:
            title = str(body.get('title') or '').strip()
            if not title:
                return json_error(400, 'title tidak boleh kosong.')
            vals['name'] = title[:200]
        if 'assigneePartnerId' in body:
            # Assignee (user_ids + x_namlah_assignee_ids) ditulis lewat
            # Service API owner — bukan write() langsung dari controller.
            if body.get('assigneePartnerId') in (None, '', False):
                assignee_ids = [(5, 0, 0)]
            else:
                user, error = _resolve_assignee(env, body.get('assigneePartnerId'))
                if error:
                    return json_error(400, error)
                assignee_ids = [(6, 0, [user.id])]
        if 'dueDate' in body:
            due_date, error = _parse_due_date(body.get('dueDate'))
            if error:
                return json_error(400, error)
            vals['date_deadline'] = due_date
        if 'description' in body:
            vals['description'] = str(body.get('description') or '').strip()
        if 'priority' in body:
            priority, error = _parse_priority(body.get('priority'))
            if error:
                return json_error(400, error)
            vals['priority'] = priority
        active_value = None
        if 'active' in body:
            if not isinstance(body.get('active'), bool):
                return json_error(400, 'active harus bernilai true/false.')
            active_value = body['active']

        stage_code = str(body.get('stageCode') or '').strip() if 'stageCode' in body else ''
        stage = None
        if stage_code:
            stage = _resolve_stage(stage_code)
            if not stage:
                return json_error(400, f'Stage dengan kode {stage_code} tidak ditemukan di Odoo.')
        if not vals and assignee_ids is None and active_value is None and not stage:
            return json_error(400, 'Tidak ada perubahan yang dikirim.')

        try:
            if vals:
                # TODO domain-field: name/date_deadline/description/priority belum
                # punya Service API owner; tulisan langsung tetap dipertahankan
                # sampai kontrak tersedia. Jangan menambah API baru di sini.
                task.sudo().write(vals)
            if assignee_ids is not None:
                # Service API owner: user_ids + x_namlah_assignee_ids + misi.diambil.
                task.namlah_assign(assignee_ids, actor=actor)
            if active_value is not None:
                # Archive/unarchive lewat Service API owner, bukan write() langsung.
                task.namlah_set_active(
                    active_value, actor=actor,
                    reason='update via PATCH /api/tasks/<task_id>',
                )
            if stage:
                # Stage tetap lewat Service API owner (guard proof + event misi.*).
                task.sudo().namlah_set_stage(stage=stage, actor=actor)
        except Exception as err:
            _logger.exception('task update gagal untuk task %s', task.id)
            return json_error(400, str(err) or 'Gagal memperbarui aktivitas.')
        _audit(task, actor, 'diperbarui')
        return json_ok({'ok': True})

    # ---------------------------------------------------------- archive
    @namlah_route('/api/tasks/<string:task_id>/delete', type='http', auth='none', methods=['POST', 'DELETE'], csrf=False, peran=['member'], scope=['koloni'])
    def task_delete(self, task_id):
        actor = get_actor()
        if not _can_manage(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh menghapus aktivitas.')

        task = _find_task(task_id)
        if not task:
            return json_error(404, f'Task Odoo tidak ditemukan untuk {task_id}.')
        if not _task_scope_ok(actor, task):
            return json_error(403, 'Task ini bukan milik koloni Anda.')

        try:
            # "Hapus" = arsipkan. Task dipakai event/riwayat, jangan hard-delete.
            task.namlah_set_active(
                False, actor=actor,
                reason=f'arsip via DELETE /api/tasks/{task_id}',
            )
        except Exception as err:
            _logger.exception('task archive gagal untuk task %s', task.id)
            return json_error(400, str(err) or 'Gagal mengarsipkan aktivitas.')
        _audit(task, actor, 'diarsipkan')
        return json_ok({'ok': True})

    # ---------------------------------------------------------- status
    @namlah_route('/api/tasks/<string:task_id>/status', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def update_status(self, task_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni. Login ulang atau hubungi Ratu Koloni.')

        body = read_json_body()
        stage_code = str(body.get('stageCode') or '').strip()
        if not stage_code:
            return json_error(400, 'taskId dan stageCode wajib diisi untuk update task real.')

        task = _find_task(task_id)
        if not task:
            return json_error(404, f'Task Odoo tidak ditemukan untuk {task_id}.')
        if not _task_scope_ok(actor, task):
            return json_error(403, 'Task ini bukan milik koloni Anda.')

        stage = _resolve_stage(stage_code)
        if not stage:
            return json_error(400, f'Stage dengan kode {stage_code} tidak ditemukan di Odoo.')

        # Fase 2: stage + proof ditulis lewat Service API owner. Tanpa
        # ``proofStatus``, required proof ditentukan dari field stage (SOP).
        override = body.get('proofStatus')
        proof_status = None
        if isinstance(override, str) and override.strip().lower() in _NAMLAH_PROOF_STATUSES:
            proof_status = override.strip().lower()

        task.sudo().namlah_set_stage(
            stage_code=stage_code,
            stage=stage,
            actor=actor,
            proof_status=proof_status,
        )
        task.message_post(body=f'Stage → {stage.name} · oleh {actor["semutId"]} ({actor["roleCode"]})', subtype_xmlid='mail.mt_note')
        return json_ok({'taskId': task.id, 'stageId': stage.id, 'stageCode': stage_code, 'task': {'id': task.id, 'name': task.name}})

    # ---------------------------------------------------------- proof
    @namlah_route('/api/tasks/<string:task_id>/proof', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def submit_proof(self, task_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni. Login ulang atau hubungi Ratu Koloni.')

        body = read_json_body()
        status = str(body.get('status') or 'submitted').strip().lower()
        note = str(body.get('note') or '').strip()
        if status not in _NAMLAH_PROOF_STATUSES:
            return json_error(400, f'proof status tidak dikenal: {status}.')

        task = _find_task(task_id)
        if not task:
            return json_error(404, f'Task Odoo tidak ditemukan untuk {task_id}.')
        if not _task_scope_ok(actor, task):
            return json_error(403, 'Task ini bukan milik koloni Anda.')

        task.sudo().namlah_submit_proof(
            status,
            note=note or f'Proof status → {status} (oleh {actor["semutId"]}).',
            actor=actor,
        )
        return json_ok({'proof': {'taskId': str(task.id), 'status': status, 'note': note}})
