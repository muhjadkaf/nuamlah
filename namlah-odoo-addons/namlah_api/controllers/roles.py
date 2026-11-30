"""/api/roles* — pengajuan & keputusan role Semut-ID (kontrak sama dengan Next)."""
import logging

from odoo import fields, http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    ROLE_COURSE_MAP, TEMPLATE_SEMUT, decide_membership, ensure_cashier_project_task,
    ensure_namlah_employee, get_actor, is_admin, is_ratu_or_admin, json_error,
    json_ok, koloni_or_admin, promote_user_to_role, read_json_body,
    request_membership, service_env,
)

_logger = logging.getLogger(__name__)

ROLE_IDS = {'member', 'surveyor', 'kurir', 'kasir', 'umkm', 'admin', 'koperasi', 'angkutan', 'ojek', 'becak', 'taxi', 'angkot', 'buskota', 'kereta', 'shuttle', 'antarkota'}
# "agen" adalah alias operasional kasir (bukan role code formal di ROLE_IDS).
CASHIER_ROLES = {'kasir', 'agen'}
_ROLE_TEMPLATE = 'role-request'


def _task_to_row(task):
    return {
        'id': task.id,
        'name': task.name or '',
        'x_namlah_semut_id': task.x_namlah_semut_id or '',
        'x_namlah_role_code': task.x_namlah_role_code or '',
        'x_namlah_koloni_code': task.x_namlah_koloni_code or '',
        'x_namlah_proof_status': task.x_namlah_proof_status or '',
        'x_namlah_mobile_status': task.x_namlah_mobile_status or '',
        'create_date': task.create_date.strftime('%Y-%m-%d %H:%M:%S') if task.create_date else '',
    }


def _find_role_task(actor, task_id):
    task = service_env()['project.task'].browse(task_id).exists()
    if not task:
        return None
    template = (task.x_namlah_template_code or '').strip()
    if template != _ROLE_TEMPLATE:
        return None
    if not is_admin(actor) and not is_ratu_or_admin(actor) and (task.x_namlah_koloni_code or '') != (actor.get('koloniCode') or ''):
        return None
    return task

def _koloni_project_and_first_stage(koloni_code):
    env = service_env()
    project = env['project.project'].search([('x_namlah_koloni_code', '=', koloni_code)], limit=1, order='id asc')
    if not project:
        return None, None
    stage = env['project.task.type'].search([('project_ids', 'in', [project.id])], limit=1, order='sequence asc')
    return project, stage


def _last_stage(project_id):
    env = service_env()
    stage = env['project.task.type'].search([('project_ids', 'in', [project_id])], limit=1, order='sequence desc')
    return stage


def _find_ratu_partner(koloni_code, exclude_partner_id):
    env = service_env()
    koloni = env['res.partner'].search([('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', koloni_code)], limit=1)
    if not koloni:
        return None
    memberships = env['x_namlah.membership'].search([
        ('x_koloni_partner_id', '=', koloni.id),
        ('x_status', '=', 'active'),
        ('x_role_code', 'in', ['ratu', 'admin']),
    ], limit=10)
    for membership in memberships:
        partner = membership.x_partner_id
        if partner and partner.id != exclude_partner_id:
            return {'partnerId': partner.id, 'semutId': partner.x_namlah_semut_id or ''}
    return None


def _dm(from_partner, from_semut, to_partner_id, to_semut, koloni_code, body):
    try:
        service_env()['x_namlah.chat.message'].create({
            'x_from_partner_id': from_partner,
            'x_to_partner_id': to_partner_id,
            'x_from_semut_id': from_semut,
            'x_to_semut_id': to_semut or False,
            'x_body': (body or '')[:900],
            'x_koloni_code': koloni_code,
        })
    except Exception:
        _logger.warning('DM gagal terkirim (non-fatal)', exc_info=True)


def _actor_partner_id(task):
    if task.x_namlah_actor_partner_id:
        return task.x_namlah_actor_partner_id.id
    return False


def _enroll_role_course(partner_id, role_code):
    """Auto-enroll ke kursus onboarding yang dipetakan untuk role (non-fatal)."""
    course_name = ROLE_COURSE_MAP.get(role_code)
    if not course_name or not partner_id:
        return
    try:
        env = service_env()
        channel = env['slide.channel'].search([('name', '=', course_name)], limit=1)
        partner = env['res.partner'].browse(partner_id).exists()
        if not channel or not partner:
            return
        channel.sudo()._action_add_members(partner, 'joined')
        _logger.info('Auto-enroll %s ke %s (role %s)', partner_id, course_name, role_code)
    except Exception:
        _logger.warning('Auto-enroll onboarding gagal (non-fatal)', exc_info=True)


_ROLE_TEMPLATE_CODE = {
    'kasir': 'MIS-KASIR-ID-01',
    'agen': 'MIS-AGEN-ID-01',
}


def _apply_membership(partner_id, koloni_code, role_code, approved, semut_id=None):
    """Keputusan role lewat activation gate ADR-002 D3 (bukan write langsung)."""
    if not partner_id:
        return
    env = service_env()
    partner = env['res.partner'].browse(partner_id)
    if not partner.exists():
        return
    koloni = env['res.partner'].search([
        ('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', koloni_code),
    ], limit=1)
    membership = env['x_namlah.membership'].sudo().search([
        ('x_partner_id', '=', partner.id),
        ('x_role_code', '=', role_code),
    ], limit=1)
    if not approved:
        decide_membership(env, membership, False, note='Role dicabut via /api/roles')
        return
    user = partner.user_ids.sudo()[:1] if getattr(partner, 'user_ids', None) else None
    vals = {
        'x_partner_id': partner.id,
        'x_user_id': user.id if user else False,
        'x_koloni_partner_id': koloni.id if koloni else False,
        'x_semut_id': semut_id or partner.x_namlah_semut_id or False,
        'x_koloni_code': koloni_code,
        'x_role_code': role_code,
        'x_template_id': _ROLE_TEMPLATE_CODE.get(role_code, TEMPLATE_SEMUT),
    }
    if membership:
        membership.sudo().write({'x_role_code': role_code})
    else:
        membership = request_membership(env, vals)
    # D2/D3: mirror tetap 'member' sebelum keputusan; role diminta hanya ada
    # di `membership.x_role_code` sampai gate aktif.
    employee = ensure_namlah_employee(
        env, partner, vals['x_semut_id'], koloni_code,
        role_code='member',
        membership_id=False)
    decide_membership(env, membership, True, note='Role disetujui via /api/roles')
    # Role hanya diakui bila membership benar-benar active (fee/course/approval).
    if not (getattr(membership, 'x_status', False) == 'active'
            and getattr(membership, 'x_active', True) is not False):
        _logger.info('Role %s untuk %s masih menunggu gate membership',
                     role_code, partner.id)
        return
    # Blok promosi: employee/partner/user grup ditulis ulang HANYA setelah aktif.
    partner.sudo().write({'x_namlah_role_code': role_code})
    if employee:
        employee.write({'x_namlah_role_code': role_code})
    if user:
        promote_user_to_role(env, user, role_code, membership=membership)
    # D2: helper menautkan membership hanya bila statusnya benar-benar active.
    # Panggilan awal menjaga employee ada lebih awal; tautan final ini memastikan
    # record pending tidak pernah menjadi sumber kanonik employee.
    ensure_namlah_employee(
        env, partner, vals['x_semut_id'], koloni_code,
        role_code=role_code, membership_id=membership.id)
    _enroll_role_course(partner_id, role_code)
    if (role_code or '').strip().lower() in CASHIER_ROLES:
        semut = (semut_id or partner.x_namlah_semut_id or '').strip()
        kol = (koloni_code or partner.x_namlah_koloni_code or '').strip()
        if semut and kol:
            try:
                ensure_cashier_project_task(env, kol, semut,
                                            wilayah=partner.x_lokal_wilayah_code or '')
            except Exception:
                _logger.warning('Gagal menyiapkan semut kasir %s/%s (non-fatal)',
                                kol, semut, exc_info=True)


class NamlahRoles(http.Controller):
    # ---------------------------------------------------------- list mine / queue
    @namlah_route('/api/roles', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def roles_list(self, scope=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        scope = (scope or request.httprequest.args.get('scope') or 'mine').strip().lower()

        env = service_env()
        if scope == 'queue':
            if not is_ratu_or_admin(actor):
                return json_error(403, 'Hanya Ratu Semut / admin yang boleh membuka antrean role.')
            tasks = env['project.task'].search([
                *koloni_or_admin(actor),
                ('x_namlah_template_code', '=', _ROLE_TEMPLATE),
                ('x_namlah_proof_status', '=', 'pending'),
            ], order='id desc', limit=100)
            return json_ok({'tasks': [_task_to_row(t) for t in tasks], 'memory': []})

        tasks = env['project.task'].search([
            ('x_namlah_semut_id', '=', actor['semutId']),
            ('x_namlah_template_code', '=', _ROLE_TEMPLATE),
        ], order='id desc', limit=20)
        return json_ok({'tasks': [_task_to_row(t) for t in tasks], 'memory': []})

    # ---------------------------------------------------------- apply
    @namlah_route('/api/roles/apply', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def roles_apply(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        body = read_json_body()
        role_code = str(body.get('roleCode') or '').strip().lower()
        if role_code not in ROLE_IDS:
            return json_error(400, 'roleCode tidak valid.')
        if role_code == (actor.get('roleCode') or '').lower():
            return json_error(400, 'Role ini sudah menjadi role aktif Anda.')

        env = service_env()
        project, stage = _koloni_project_and_first_stage(actor['koloniCode'])
        task_id = None
        task_name = f'Pengajuan Role {role_code} — {actor["semutId"]} ({actor["koloniCode"]})'
        if project:
            vals = {
                'name': task_name,
                'project_id': project.id,
                'x_namlah_semut_id': actor['semutId'],
                'x_namlah_actor_partner_id': actor['partnerId'],
                'x_namlah_role_code': role_code,
                'x_namlah_koloni_code': actor['koloniCode'],
                'x_lokal_wilayah_code': actor.get('wilayahCode') or '',
                'x_namlah_source_app': 'namlah-superapp',
                'x_namlah_template_code': _ROLE_TEMPLATE,
                'x_namlah_plan_code': f'role_request.{actor["koloniCode"]}.{actor["semutId"]}.{role_code}',
                'x_namlah_mobile_status': 'pending',
                'x_namlah_proof_status': 'pending',
            }
            if stage:
                vals['stage_id'] = stage.id
            task = env['project.task'].namlah_create_mission(vals)
            task_id = task.id
            _enroll_role_course(actor['partnerId'], role_code)
            ratu = _find_ratu_partner(actor['koloniCode'], actor['partnerId'])
            if ratu:
                _dm(actor['partnerId'], actor['semutId'], ratu['partnerId'], ratu['semutId'], actor['koloniCode'],
                    f'Pengajuan role baru: {actor["semutId"]} ({actor["koloniCode"]}) mengajukan role "{role_code}". Cek Aktivitas → task "{task_name}".')

        return json_ok({
            'request': {
                'id': str(task_id) if task_id else f'rr_local_{role_code}',
                'semutId': actor['semutId'],
                'roleCode': role_code,
                'koloniCode': actor['koloniCode'],
                'status': 'pending',
                'taskId': task_id,
                'taskCreated': task_id is not None,
            },
        }, status=201)

    # ---------------------------------------------------------- approve/reject
    @namlah_route('/api/roles/<int:request_id>/approve', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def roles_approve(self, request_id):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu yang dapat memutuskan.')
        body = read_json_body()
        action = str(body.get('action') or 'approve').strip().lower()
        reason = str(body.get('reason') or '').strip()

        task = _find_role_task(actor, request_id)
        if not task:
            return json_error(404, 'Request tidak ditemukan.')
        if (task.x_namlah_proof_status or '') != 'pending':
            return json_error(400, 'Request tidak bisa diputuskan.')

        approved = action != 'reject'
        if approved:
            _apply_membership(
                _actor_partner_id(task),
                task.x_namlah_koloni_code or actor['koloniCode'],
                task.x_namlah_role_code,
                True,
                semut_id=task.x_namlah_semut_id,
            )
        else:
            _apply_membership(
                _actor_partner_id(task),
                task.x_namlah_koloni_code or actor['koloniCode'],
                task.x_namlah_role_code,
                False,
            )

        last = _last_stage(task.project_id.id) if task.project_id else None
        task.namlah_decide_proof(approved, actor=actor, stage=last)
        if task.x_namlah_actor_partner_id:
            _dm(actor['partnerId'], actor['semutId'], task.x_namlah_actor_partner_id.id, task.x_namlah_semut_id or '', task.x_namlah_koloni_code,
                f'Role "{task.x_namlah_role_code}" untuk {task.x_namlah_semut_id} ' + ('disetujui. Role aktif berubah di aplikasi.' if approved else f'ditolak. {reason}'.strip()))
        return json_ok({'request': _task_to_row(task), 'approved': approved})

    # ---------------------------------------------------------- cancel (pemohon)
    @namlah_route('/api/roles/<string:request_id>/cancel', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def roles_cancel(self, request_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        try:
            task_id = int(request_id)
        except (TypeError, ValueError):
            return json_error(400, 'Request tidak bisa dibatalkan.')

        task = _find_role_task(actor, task_id)
        if not task:
            return json_error(400, 'Request tidak bisa dibatalkan.')
        if (task.x_namlah_semut_id or '') != actor['semutId']:
            return json_error(400, 'Request tidak bisa dibatalkan.')
        if (task.x_namlah_proof_status or '') != 'pending':
            return json_error(400, 'Request tidak bisa dibatalkan.')

        task.namlah_submit_proof(
            'rejected', actor=actor, mobile_status='cancelled',
            note=f'Dibatalkan oleh {actor["semutId"]} dari aplikasi.',
        )
        return json_ok({'request': _task_to_row(task)})

    # ---------------------------------------------------------- revoke (Ratu/Admin)
    @namlah_route('/api/roles/<string:request_id>/revoke', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def roles_revoke(self, request_id):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu yang dapat mencabut.')
        body = read_json_body()
        reason = str(body.get('reason') or '').strip()
        try:
            task_id = int(request_id)
        except (TypeError, ValueError):
            return json_error(400, 'Role tidak bisa dicabut.')

        task = _find_role_task(actor, task_id)
        if not task:
            return json_error(400, 'Role tidak bisa dicabut.')
        if (task.x_namlah_proof_status or '') != 'approved':
            return json_error(400, 'Role tidak bisa dicabut.')

        semut_id = task.x_namlah_semut_id or ''
        koloni_code = task.x_namlah_koloni_code or actor['koloniCode']
        role_code = task.x_namlah_role_code or ''
        env = service_env()
        partner = env['res.partner'].search([('x_namlah_semut_id', '=', semut_id)], limit=1)
        if partner and role_code:
            membership = env['x_namlah.membership'].search([
                ('x_partner_id', '=', partner.id),
                ('x_role_code', '=', role_code),
            ], limit=1)
            if membership:
                # D3: cabut hak lewat aksi membership, bukan write status langsung.
                decide_membership(
                    env, membership, False,
                    note=f'Role dicabut oleh {actor["semutId"]}. {reason}'.strip(),
                )
            if partner.x_namlah_role_code == role_code:
                partner.sudo().write({'x_namlah_role_code': 'member'})

        task.namlah_submit_proof(
            'rejected', actor=actor, mobile_status='revoked',
            note=f'Role dicabut oleh {actor["semutId"]}. {reason}'.strip(),
        )
        if partner:
            _dm(actor['partnerId'], actor['semutId'], partner.id, semut_id, koloni_code,
                f'Role "{role_code}" untuk {semut_id} dicabut. {reason}'.strip())
        return json_ok({'request': _task_to_row(task), 'revoked': True})

    # ---------------------------------------------------------- task decide (Ratu)
    @namlah_route('/api/roles/task/<int:task_id>/decide', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def roles_task_decide(self, task_id):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu yang dapat memutuskan.')
        body = read_json_body()
        approved = str(body.get('action') or 'approve').strip().lower() != 'reject'
        reason = str(body.get('reason') or '').strip()

        task = _find_role_task(actor, task_id)
        if not task:
            return json_error(404, 'Task bukan pengajuan role.')
        if (task.x_namlah_proof_status or '') != 'pending':
            return json_error(400, 'Task sudah diputuskan.')

        semut_id = task.x_namlah_semut_id or ''
        role_code = task.x_namlah_role_code or ''
        koloni_code = task.x_namlah_koloni_code or actor['koloniCode']
        partner_id = False
        if approved:
            env = service_env()
            partner = env['res.partner'].search([('x_namlah_semut_id', '=', semut_id)], limit=1)
            partner_id = partner.id if partner else False
            if partner:
                _apply_membership(partner.id, koloni_code, role_code, True,
                                  semut_id=semut_id)

        last = _last_stage(task.project_id.id) if task.project_id else None
        task.namlah_decide_proof(approved, actor=actor, stage=last)

        if task.x_namlah_actor_partner_id:
            _dm(actor['partnerId'], actor['semutId'], task.x_namlah_actor_partner_id.id, semut_id, koloni_code,
                f'Role "{role_code}" untuk {semut_id} ' + ('disetujui.' if approved else f'ditolak. {reason}'.strip()))

        return json_ok({'taskId': task.id, 'approved': approved})
