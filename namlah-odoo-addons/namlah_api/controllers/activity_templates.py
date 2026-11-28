"""Katalog template program kerja + misi berbasis role.

Dua permukaan API:
- `/api/activity/templates*`: katalog pusat (read-only untuk koperasi) dan
  pemakaian template oleh Ratu/admin → project.task lewat Service API owner.
- `/api/missions*`: daftar/detail task dengan `x_namlah_role_code` yang cocok
  dengan actor dalam scope koloni. Tidak memakai `plan_code` sebagai penentu.
"""
import json
import logging
from uuid import uuid4

from odoo import http

from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.addons.namlah_api.controllers.colonies import (
    MembershipActionError,
    invite_member,
    set_member_role,
)
from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    is_admin,
    is_ratu_or_admin,
    json_error,
    json_ok,
    koloni_scope_error,
    read_json_body,
    service_env,
)
from odoo.addons.namlah_project.models.mission_service import _NAMLAH_PROOF_STATUSES

_logger = logging.getLogger(__name__)

_MODEL = 'x_namlah.work.template'


def _split_codes(value):
    return [part.strip() for part in str(value or '').split(',') if part.strip()]


def _template_payload(row):
    try:
        metadata = json.loads(row.x_metadata or '{}')
        if not isinstance(metadata, dict):
            metadata = {}
    except (TypeError, ValueError):
        metadata = {}
    return {
        'id': row.id,
        'templateCode': row.x_code,
        'name': row.x_name,
        'kind': row.x_kind,
        'menuCode': row.x_menu_code or '*',
        'metadata': metadata,
        'actionCode': str(metadata.get('actionCode') or ''),
        'targetRoleCode': str(metadata.get('targetRoleCode') or ''),
        'dataFlow': [
            str(step) for step in (metadata.get('dataFlow') or [])
            if str(step).strip()
        ],
        'requireActiveTask': bool(row.x_require_active_task),
        'roleCodes': _split_codes(row.x_role_code),
        'stepCodes': _split_codes(row.x_step_codes),
        'requiredProof': row.x_required_proof or 'none',
        'sop': row.x_sop or '',
        'platformOwned': bool(row.x_platform_owned),
    }


def _task_payload(task):
    stage = task.stage_id
    return {
        'id': task.id,
        'name': task.name,
        'roleCode': task.x_namlah_role_code or '',
        'templateCode': task.x_namlah_template_code or '',
        'planCode': task.x_namlah_plan_code or '',
        'stepCode': stage.x_namlah_sop_step_code if stage else '',
        'stageName': stage.name if stage else '',
        'proofStatus': task.x_namlah_proof_status or 'none',
        'mobileStatus': task.x_namlah_mobile_status or '',
        'koloniCode': task.x_namlah_koloni_code or '',
        'assigneeIds': task.user_ids.ids,
    }


def _scope_ok(actor, koloni_code):
    if is_admin(actor):
        return True
    code = (koloni_code or '').strip()
    return not code or code == (actor.get('koloniCode') or '').strip()


def _resolve_user(env, partner_id):
    if partner_id in (None, '', False):
        return False, None
    try:
        pid = int(partner_id)
    except (TypeError, ValueError):
        return False, 'assigneePartnerId harus berupa angka.'
    if pid <= 0:
        return False, 'assigneePartnerId tidak valid.'
    user = env['res.users'].sudo().search([('partner_id', '=', pid)], limit=1)
    if not user:
        return False, 'Partner tidak memiliki user Odoo.'
    return user, None


def _resolve_stage(env, step_codes):
    for code in step_codes:
        stage = env['project.task.type'].sudo().search([
            ('x_namlah_sop_step_code', '=', code),
        ], limit=1, order='sequence, id')
        if stage:
            return stage
    return env['project.task.type']


def _create_template_tasks(env, row, actor, koloni_code, body):
    """Buat misi dari template lewat Service API pemilik project (ADR-001).

    Dipakai oleh `/apply` dan oleh tombol aksi membership agar setiap
    perubahan data keanggotaan selalu memiliki misi yang bisa diaudit.
    """
    roles = _split_codes(body.get('roleCodes')) or _split_codes(row.x_role_code)
    if row.x_kind == 'misi' and not roles:
        raise ValueError('Template misi memerlukan roleCodes.')

    user, error = _resolve_user(env, body.get('assigneePartnerId'))
    if error:
        raise ValueError(error)

    project = env['project.project'].sudo().search([
        ('x_namlah_koloni_code', '=', koloni_code),
    ], limit=1, order='id asc')
    stage = _resolve_stage(env, _split_codes(row.x_step_codes))
    proof = row.x_required_proof if row.x_required_proof in _NAMLAH_PROOF_STATUSES else 'none'
    if not user and row.x_kind == 'misi':
        # Misi aksi (undang/role) ditujukan ke Ratu/admin yang menjalankan SOP.
        user, _ = _resolve_user(env, actor.get('partnerId'))

    created = []
    for role in roles or ['']:
        suffix = uuid4().hex[:12].upper()
        plan_code = f'tpl.{row.x_code}.{koloni_code}.{role or "aktivitas"}.{suffix}'
        vals = {
            'name': row.x_name if not role else f'{row.x_name} — {role}',
            'project_id': project.id if project else False,
            'description': row.x_sop or '',
            'date_deadline': False,
            'x_namlah_job_kind': row.x_kind,
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_source_app': 'namlah-superapp',
            'x_namlah_template_code': row.x_code,
            'x_namlah_plan_code': plan_code,
            'x_namlah_role_code': role or False,
            'x_namlah_proof_status': proof,
            'x_namlah_actor_partner_id': actor['partnerId'],
            'x_namlah_semut_id': actor.get('semutId') or '',
            'x_namlah_mobile_status': 'synced',
        }
        if stage:
            vals['stage_id'] = stage.id
        if user:
            vals['user_ids'] = [(6, 0, [user.id])]
            vals['x_namlah_assignee_ids'] = [(6, 0, [user.id])]
        task = env['project.task'].namlah_create_mission(vals)
        created.append((task, {
            'id': task.id,
            'kind': row.x_kind,
            'roleCode': role or '',
            'planCode': plan_code,
        }))
    return created


def _load_action_template(env, template_id, actor, koloni_code=None):
    row = env[_MODEL].sudo().browse(template_id).exists()
    if not row or not row.x_active:
        raise MembershipActionError(404, 'Template tidak ditemukan.')
    payload = _template_payload(row)
    if not payload['actionCode']:
        raise MembershipActionError(400, 'Template ini tidak memiliki aksi keanggotaan.')
    koloni_code = (koloni_code or actor.get('koloniCode') or '').strip()
    if not koloni_code:
        raise MembershipActionError(400, 'koloniCode wajib diisi.')
    if not is_admin(actor) and koloni_code != (actor.get('koloniCode') or '').strip():
        raise MembershipActionError(403, 'Anda tidak memiliki akses ke koloni ini.')
    return row, payload, koloni_code


def _resolve_action_task(env, row, body, actor, koloni_code):
    """Gunakan misi yang dikirim klien, atau buat bila belum ada."""
    task_id = body.get('taskId')
    if task_id not in (None, '', False):
        try:
            task_id = int(task_id)
        except (TypeError, ValueError):
            raise MembershipActionError(400, 'taskId tidak valid.')
        task = env['project.task'].sudo().browse(task_id).exists()
        if (
            not task
            or (task.x_namlah_template_code or '') != row.x_code
            or (task.x_namlah_koloni_code or '') != koloni_code
            or (task.stage_id and task.stage_id.fold)
        ):
            raise MembershipActionError(400, 'Misi template tidak ditemukan atau sudah selesai.')
        return task
    try:
        created = _create_template_tasks(env, row, actor, koloni_code, body)
    except ValueError as err:
        raise MembershipActionError(400, str(err))
    except Exception:
        _logger.exception('Gagal membuat misi untuk aksi template %s', row.x_code)
        raise MembershipActionError(400, 'Gagal membuat misi dari template. Periksa data Odoo.')
    return created[0][0] if created else env['project.task']


def _close_action_task(task, actor, note):
    if not task:
        return
    try:
        task.namlah_decide_proof(True, actor=actor, mobile_status='done')
        task.message_post(body=note, subtype_xmlid='mail.mt_note')
    except Exception:
        _logger.exception('Gagal menutup misi aksi template %s', task.id)


class NamlahActivityTemplates(http.Controller):
    """Dipasang dari `namlah_api/controllers/__init__.py`."""

    @namlah_route(
        '/api/activity/templates', type='http', auth='none', methods=['GET'],
        csrf=False, peran=['member'], scope=['koloni'],
    )
    def activity_templates(self, kind=None):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid.')
        wanted = str(kind or '').strip()
        domain = [('x_active', '=', True)]
        if wanted in ('aktivitas', 'misi'):
            domain.append(('x_kind', '=', wanted))
        rows = service_env()[_MODEL].sudo().search(domain, order='x_sequence, id')
        return json_ok({
            'templates': [_template_payload(row) for row in rows],
            'total': len(rows),
        })

    @namlah_route(
        '/api/activity/templates/<int:template_id>', type='http', auth='none',
        methods=['GET'], csrf=False, peran=['member'], scope=['koloni'],
    )
    def activity_template_detail(self, template_id):
        if not get_actor():
            return json_error(401, 'Sesi tidak valid.')
        row = service_env()[_MODEL].sudo().browse(template_id).exists()
        if not row or not row.x_active:
            return json_error(404, 'Template tidak ditemukan.')
        return json_ok({'template': _template_payload(row)})

    @namlah_route(
        '/api/activity/templates/<int:template_id>/apply', type='http',
        auth='none', methods=['POST'], csrf=False,
        peran=['member'], scope=['koloni'],
    )
    def activity_template_apply(self, template_id):
        """Ratu/admin memakai template; server yang menentukan Aktivitas vs Misi."""
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh memakai template.')

        env = service_env()
        row = env[_MODEL].sudo().browse(template_id).exists()
        if not row or not row.x_active:
            return json_error(404, 'Template tidak ditemukan.')

        body = read_json_body()
        koloni_code = str(body.get('koloniCode') or '').strip() or (actor.get('koloniCode') or '').strip()
        scope_error = koloni_scope_error(actor, koloni_code)
        if scope_error:
            return scope_error

        kind = row.x_kind
        try:
            # Service API milik namlah_project (ADR-001): tidak menulis
            # project.task langsung dari controller.
            created = _create_template_tasks(env, row, actor, koloni_code, body)
        except ValueError as err:
            return json_error(400, str(err))
        except Exception:
            _logger.exception('Gagal memakai template %s untuk koloni %s', row.x_code, koloni_code)
            return json_error(400, 'Gagal membuat tugas dari template. Periksa data Odoo.')
        tasks = [payload for _, payload in created]
        return json_ok({
            'templateCode': row.x_code,
            'kind': kind,
            'koloniCode': koloni_code,
            'tasks': tasks,
            'total': len(tasks),
        })

    @namlah_route(
        '/api/activity/templates/<int:template_id>/membership', type='http',
        auth='none', methods=['POST'], csrf=False,
        peran=['member'], scope=['koloni'],
    )
    def activity_template_membership(self, template_id):
        """Jalankan aksi template: undang Semut ID baru atau beri/blokir peran ID.

        Aksi hanya berjalan lewat template aktif, selalu memiliki misi terkait,
        dan setiap perubahan ditulis ke `x_namlah.event` untuk audit.
        """
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh menjalankan aksi template.')

        env = service_env()
        body = read_json_body()
        try:
            requested_code = str(body.get('koloniCode') or '').strip()
            row, meta, koloni_code = _load_action_template(
                env, template_id, actor, requested_code,
            )
            body['koloniCode'] = koloni_code
            task = _resolve_action_task(env, row, body, actor, koloni_code)
            action = meta['actionCode']
            if action == 'invite_member':
                result = invite_member(
                    env, actor, body, template_code=row.x_code, task=task,
                )
            elif action == 'set_role':
                role_code = meta['targetRoleCode'] or str(body.get('roleCode') or '').strip().lower()
                mode = str(body.get('mode') or '').strip().lower()
                if not role_code:
                    raise MembershipActionError(400, 'Template belum menentukan peran sasaran.')
                if mode not in ('grant', 'revoke'):
                    raise MembershipActionError(400, 'Pilih mode grant atau revoke.')
                allowed = meta['metadata'].get('allowedActions') or []
                if allowed and mode not in [str(item) for item in allowed]:
                    raise MembershipActionError(400, 'Mode ini tidak diizinkan template.')
                member_ref = body.get('membershipId') or body.get('memberRef')
                ref_is_partner = False
                if member_ref in (None, '', False):
                    member_ref = body.get('partnerId')
                    ref_is_partner = bool(member_ref)
                if member_ref in (None, '', False):
                    raise MembershipActionError(400, 'membershipId wajib diisi.')
                try:
                    member_ref = int(member_ref)
                except (TypeError, ValueError):
                    raise MembershipActionError(400, 'membershipId tidak valid.')
                result = set_member_role(
                    env, actor, member_ref,
                    dict(body, roleCode=role_code, mode=mode),
                    template_code=row.x_code, task=task,
                    member_ref_is_partner=ref_is_partner,
                )
            else:
                raise MembershipActionError(400, f'Aksi template {action} belum didukung.')
        except MembershipActionError as err:
            return json_error(err.status, err.message)

        _close_action_task(task, actor, (
            f'Aksi template {row.x_code} ({action}) selesai oleh {actor.get("semutId") or actor["partnerId"]}.'
        ))
        return json_ok({
            'templateCode': row.x_code,
            'actionCode': action,
            'koloniCode': koloni_code,
            'taskId': task.id if task else None,
            'result': result,
        })

    @namlah_route(
        '/api/activity/templates/<int:template_id>/audit', type='http',
        auth='none', methods=['GET'], csrf=False,
        peran=['member'], scope=['koloni'],
    )
    def activity_template_audit(self, template_id):
        """Riwayat penambahan/perubahan/pengurangan data dari satu template."""
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh melihat audit template.')
        env = service_env()
        row = env[_MODEL].sudo().browse(template_id).exists()
        if not row or not row.x_active:
            return json_error(404, 'Template tidak ditemukan.')
        domain = [
            ('x_asal', '=', f'template:{row.x_code}'),
            ('x_type', 'like', 'membership.%'),
        ]
        if not is_admin(actor) and (actor.get('koloniCode') or '').strip():
            domain.append(('x_koloni', '=', (actor.get('koloniCode') or '').strip()))
        events = env['x_namlah.event'].sudo().search(domain, limit=100, order='x_waktu desc, id desc')
        audit = [{
            'id': ev.id,
            'type': ev.x_type,
            'waktu': ev.x_waktu.strftime('%Y-%m-%d %H:%M:%S') if ev.x_waktu else '',
            'aktor': ev.x_aktor or '',
            'koloni': ev.x_koloni or '',
            'taskId': ev.x_task_id.id if ev.x_task_id else None,
            'payload': ev.x_payload or {},
        } for ev in events]
        return json_ok({'templateCode': row.x_code, 'audit': audit, 'total': len(audit)})

    @namlah_route(
        '/api/missions', type='http', auth='none', methods=['GET'],
        csrf=False, peran=['member'], scope=['koloni'],
    )
    def missions_list(self, koloniCode=None, roleCode=None, limit=None):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid.')
        role = str(roleCode or actor.get('roleCode') or '').strip().lower()
        if not role:
            return json_error(403, 'Actor tidak memiliki role misi.')
        koloni = str(koloniCode or actor.get('koloniCode') or '').strip()
        if not koloni:
            return json_error(403, 'Actor tidak memiliki koloni.')
        scope_error = koloni_scope_error(actor, koloni)
        if scope_error:
            return scope_error
        try:
            size = min(max(int(limit or 100), 1), 200)
        except (TypeError, ValueError):
            return json_error(400, 'limit harus berupa angka.')
        rows = service_env()['project.task'].sudo().search([
            ('x_namlah_role_code', '=', role),
            ('x_namlah_koloni_code', '=', koloni),
        ], limit=size, order='id desc')
        return json_ok({
            'missions': [_task_payload(task) for task in rows],
            'total': len(rows),
            'roleCode': role,
            'koloniCode': koloni,
        })

    @namlah_route(
        '/api/missions/<int:mission_id>', type='http', auth='none',
        methods=['GET'], csrf=False, peran=['member'], scope=['koloni'],
    )
    def mission_detail(self, mission_id):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid.')
        task = service_env()['project.task'].sudo().browse(mission_id).exists()
        if not task or not task.x_namlah_role_code:
            return json_error(404, 'Misi tidak ditemukan.')
        if not _scope_ok(actor, task.x_namlah_koloni_code):
            return json_error(404, 'Misi tidak ditemukan.')
        if not is_ratu_or_admin(actor):
            if (task.x_namlah_role_code or '').lower() != (actor.get('roleCode') or '').lower():
                return json_error(403, 'Misi ini bukan untuk role Anda.')
        return json_ok({'mission': _task_payload(task)})
