"""Pengajuan, keputusan, dan pengecekan akses data Aktivitas/Misi.

Guard `menu_template_guard` memakai `record_access_check` dari helpers untuk
menolak mutasi yang menyentuh record tanpa tugas aktif atau grant. Endpoint di
sini adalah antarmuka untuk mengajukan dan mengelola grant tersebut.
"""
import logging
from datetime import datetime

from odoo import http
from odoo.exceptions import UserError

from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    is_admin,
    is_ratu_or_admin,
    json_error,
    json_ok,
    koloni_scope_error,
    read_json_body,
    record_access_check,
    service_env,
)

_logger = logging.getLogger(__name__)

_MODEL = 'x_namlah.data_access'
_OPERATIONS = ('read', 'write', 'create', 'unlink', 'export')


def _coerce_id(value):
    if value in (None, '', False):
        return 0
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return 0


def _parse_datetime(value):
    """False = kosong, None = format salah, datetime = valid."""
    if value in (None, '', False):
        return False
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    text = str(value).strip().replace('Z', '')
    for fmt in (
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%S.%f',
        '%Y-%m-%d',
    ):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _load_access(env, access_id):
    return env[_MODEL].sudo().browse(access_id).exists()


def _decision_scope_error(actor, access):
    """Ratu hanya mengelola koloninya; Admin lintas-koloni."""
    if is_admin(actor):
        return None
    code = (access.x_koloni_code or '').strip()
    if code and code != (actor.get('koloniCode') or '').strip():
        return json_error(404, 'Pengajuan akses tidak ditemukan.')
    if not code and not is_ratu_or_admin(actor):
        return json_error(404, 'Pengajuan akses tidak ditemukan.')
    return None


class NamlahActivityAccess(http.Controller):
    """Endpoint pengajuan akses record-level untuk member/Ratu."""

    @namlah_route(
        '/api/activity/access', type='http', auth='none', methods=['GET'],
        csrf=False, peran=['member'], scope=['koloni'],
    )
    def activity_access_list(self, templateCode=None, taskId=None, state=None, limit=None):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid.')
        env = service_env()
        domain = []
        template_code = str(templateCode or '').strip()
        if template_code:
            domain.append(('x_template_id.x_code', '=', template_code))
        task_id = _coerce_id(taskId)
        if task_id:
            domain.append(('x_task_id', '=', task_id))
        wanted_state = str(state or '').strip().lower()
        if wanted_state:
            domain.append(('x_state', '=', wanted_state))
        if not is_admin(actor):
            koloni_code = (actor.get('koloniCode') or '').strip()
            if koloni_code:
                domain.append(('x_koloni_code', '=', koloni_code))
            if not is_ratu_or_admin(actor):
                domain.append(('x_partner_id', '=', _coerce_id(actor.get('partnerId'))))
        try:
            size = min(max(int(limit or 100), 1), 200)
        except (TypeError, ValueError):
            return json_error(400, 'limit harus berupa angka.')
        rows = env[_MODEL].sudo().search(domain, limit=size, order='id desc')
        return json_ok({
            'accesses': [row._namlah_payload() for row in rows],
            'total': len(rows),
        })

    @namlah_route(
        '/api/activity/access/request', type='http', auth='none', methods=['POST'],
        csrf=False, peran=['member'], scope=['koloni'],
    )
    def activity_access_request(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid.')
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus berupa JSON object.')

        env = service_env()
        template_code = str(body.get('templateCode') or '').strip()
        if not template_code:
            return json_error(400, 'templateCode wajib diisi.')
        template = env['x_namlah.work.template'].sudo().search([
            ('x_code', '=', template_code), ('x_active', '=', True),
        ], limit=1)
        if not template:
            return json_error(404, 'Template tidak ditemukan.')

        model = str(body.get('model') or '').strip()
        res_id = _coerce_id(body.get('resId'))
        operation = str(body.get('operation') or '').strip().lower()
        reason = str(body.get('reason') or '').strip()
        if not model:
            return json_error(400, 'model wajib diisi.')
        if res_id <= 0:
            return json_error(400, 'resId harus berupa ID record yang valid.')
        if operation not in _OPERATIONS:
            return json_error(400, 'operation tidak dikenal.')
        if not reason:
            return json_error(400, 'Alasan pengajuan wajib diisi.')

        koloni_code = str(body.get('koloniCode') or '').strip() or (actor.get('koloniCode') or '').strip()
        if not is_admin(actor):
            scope_error = koloni_scope_error(actor, koloni_code)
            if scope_error:
                return scope_error

        task_id = _coerce_id(body.get('taskId'))
        if task_id:
            task = env['project.task'].sudo().browse(task_id).exists()
            if not task:
                return json_error(404, 'Misi/tugas tidak ditemukan.')
            if (task.x_namlah_template_code or '').strip() != template.x_code:
                return json_error(400, 'Misi/tugas tidak cocok dengan template ini.')
            if not is_admin(actor) and (task.x_namlah_koloni_code or '').strip():
                scope_error = koloni_scope_error(actor, task.x_namlah_koloni_code)
                if scope_error:
                    return scope_error

        try:
            access = env[_MODEL].sudo().namlah_request_access({
                'templateCode': template.x_code,
                'taskId': task_id or False,
                'model': model,
                'resId': res_id,
                'operation': operation,
                'reason': reason,
                'roleCode': actor.get('roleCode') or '',
                'koloniCode': koloni_code,
            }, actor=actor)
        except UserError as err:
            return json_error(400, str(err))
        except Exception:
            _logger.exception('Gagal mengajukan akses data template %s', template.x_code)
            return json_error(400, 'Gagal mengajukan akses. Periksa data Odoo.')
        return json_ok({'access': access._namlah_payload()})

    @namlah_route(
        '/api/activity/access/<int:access_id>/grant', type='http', auth='none',
        methods=['POST'], csrf=False, peran=['member'], scope=['koloni'],
    )
    def activity_access_grant(self, access_id):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh menyetujui akses.')
        env = service_env()
        access = _load_access(env, access_id)
        if not access:
            return json_error(404, 'Pengajuan akses tidak ditemukan.')
        scope_error = _decision_scope_error(actor, access)
        if scope_error:
            return scope_error
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus berupa JSON object.')
        expires_at = _parse_datetime(body.get('expiresAt'))
        if expires_at is None:
            return json_error(400, 'expiresAt tidak valid.')
        try:
            access.action_grant(
                note=str(body.get('note') or '').strip(),
                expires_at=expires_at or None,
                actor=actor,
            )
        except UserError as err:
            return json_error(400, str(err))
        except Exception:
            _logger.exception('Gagal menyetujui pengajuan akses %s', access_id)
            return json_error(400, 'Gagal menyetujui pengajuan. Periksa data Odoo.')
        return json_ok({'access': access._namlah_payload()})

    @namlah_route(
        '/api/activity/access/<int:access_id>/reject', type='http', auth='none',
        methods=['POST'], csrf=False, peran=['member'], scope=['koloni'],
    )
    def activity_access_reject(self, access_id):
        return self._decision(access_id, 'reject')

    @namlah_route(
        '/api/activity/access/<int:access_id>/revoke', type='http', auth='none',
        methods=['POST'], csrf=False, peran=['member'], scope=['koloni'],
    )
    def activity_access_revoke(self, access_id):
        return self._decision(access_id, 'revoke')

    def _decision(self, access_id, kind):
        """Kesamaan alur reject/revoke/cancel: alasan wajib.

        Ratu/admin memutuskan atau mencabut grant; pemohon hanya boleh
        membatalkan pengajuan `requested` miliknya sendiri lewat endpoint revoke.
        """
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid.')
        env = service_env()
        access = _load_access(env, access_id)
        if not access:
            return json_error(404, 'Pengajuan akses tidak ditemukan.')
        privileged = is_ratu_or_admin(actor)
        owner = (
            _coerce_id(actor.get('partnerId'))
            == _coerce_id(access.x_partner_id.id if access.x_partner_id else 0)
        )
        self_cancel = (
            kind == 'revoke' and owner and access.x_state == 'requested'
        )
        if not privileged and not self_cancel:
            return json_error(403, 'Hanya Ratu/admin yang boleh memutuskan akses.')
        # Pembatalan oleh pemohon sudah diikat ke partner-nya sendiri; scope
        # koloni tetap diperiksa untuk keputusan Ratu.
        if not self_cancel:
            scope_error = _decision_scope_error(actor, access)
            if scope_error:
                return scope_error
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus berupa JSON object.')
        reason = str(body.get('reason') or '').strip()
        if not reason:
            return json_error(400, 'Alasan wajib diisi.')
        try:
            if self_cancel:
                access.action_cancel(reason=reason, actor=actor)
            elif kind == 'reject':
                access.action_reject(reason=reason, actor=actor)
            else:
                access.action_revoke(reason=reason, actor=actor)
        except UserError as err:
            return json_error(400, str(err))
        except Exception:
            _logger.exception('Gagal %s pengajuan akses %s', kind, access_id)
            return json_error(400, 'Gagal memproses pengajuan. Periksa data Odoo.')
        return json_ok({'access': access._namlah_payload()})

    @namlah_route(
        '/api/activity/access/check', type='http', auth='none', methods=['GET'],
        csrf=False, peran=['member'], scope=['koloni'],
    )
    def activity_access_check(self, model=None, resId=None, operation=None, templateCode=None):
        actor = get_actor()
        if not actor:
            return json_ok({
                'allowed': False,
                'source': 'none',
                'reason': 'Sesi tidak valid.',
            })
        decision = record_access_check(actor, context={
            'templateCode': templateCode,
            'model': model,
            'resId': resId,
            'operation': operation,
        }, record=True)
        return json_ok({
            'allowed': bool(decision.get('allowed')),
            'source': decision.get('source') or 'none',
            'reason': decision.get('reason') or '',
        })
