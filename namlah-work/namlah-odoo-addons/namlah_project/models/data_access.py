"""Pengajuan dan pemberian akses data lintas model untuk Aktivitas/Misi.

Model ini bukan `project.*`: ia adalah antrean izin yang dipakai guard API
`setelah` tugas aktif actor tidak lagi menjadi dasar akses. Penulisan dibatasi
Ratu/admin lewat Service API/aksi backend; anggota hanya mengajukan.
"""
import logging
from uuid import uuid4

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

_OPERATIONS = ('read', 'write', 'create', 'unlink', 'export')


class NamlahDataAccess(models.Model):
    """Izin record-level untuk operasi API yang tidak lagi dicakup tugas aktif."""

    _name = 'x_namlah.data_access'
    _description = 'Pengajuan Akses Data Namlah'
    _order = 'id desc'

    x_code = fields.Char(
        string='Kode Pengajuan', required=True, index=True,
        default=lambda self: f'ACC-{uuid4().hex[:12].upper()}',
    )
    x_template_id = fields.Many2one(
        'x_namlah.work.template', string='Template Program Kerja',
        required=True, ondelete='cascade', index=True,
    )
    x_task_id = fields.Many2one(
        'project.task', string='Misi/Tugas', ondelete='set null', index=True,
    )
    x_partner_id = fields.Many2one(
        'res.partner', string='Pemohon', required=True, ondelete='cascade', index=True,
    )
    x_role_code = fields.Char(string='Role Pemohon', index=True)
    x_model = fields.Char(string='Model Odoo', required=True, index=True)
    x_res_id = fields.Integer(string='ID Record', required=True)
    x_operation = fields.Selection(
        [(value, value.capitalize()) for value in _OPERATIONS],
        string='Operasi', required=True, index=True,
    )
    x_state = fields.Selection(
        [
            ('requested', 'Diajukan'),
            ('granted', 'Disetujui'),
            ('rejected', 'Ditolak'),
            ('revoked', 'Dicabut'),
            ('expired', 'Kedaluwarsa'),
        ],
        string='Status', default='requested', required=True, index=True,
    )
    x_reason = fields.Text(string='Alasan Pengajuan/Penolakan')
    x_koloni_code = fields.Char(string='Kode Koloni', index=True)
    x_granted_by_id = fields.Many2one(
        'res.partner', string='Disetujui Oleh', ondelete='set null', index=True,
    )
    x_granted_at = fields.Datetime(string='Waktu Persetujuan')
    x_expires_at = fields.Datetime(string='Berlaku Sampai')
    x_note = fields.Text(string='Catatan Ratu/Admin')

    _x_code_unique = models.Constraint(
        'unique(x_code)',
        'Kode pengajuan akses harus unik.',
    )

    # ---------------------------------------------------------------- helpers
    @api.model
    def _namlah_actor_partner_id(self, actor=None):
        if actor and actor.get('partnerId'):
            try:
                return int(actor['partnerId'])
            except (TypeError, ValueError):
                pass
        return self.env.user.partner_id.id

    @api.model
    def _namlah_actor_label(self, actor=None):
        if actor:
            return (actor.get('semutId') or '').strip() or f'uid={actor.get("partnerId") or "-"}'
        return f'uid={self.env.uid}'

    @api.model
    def _namlah_int(self, value):
        if value in (None, '', False):
            return 0
        try:
            return int(str(value).strip())
        except (TypeError, ValueError):
            return 0

    @api.model
    def _namlah_template(self, template=None, template_code=None, template_id=None):
        if template:
            return template
        model = self.env['x_namlah.work.template'].sudo()
        if self._namlah_int(template_id):
            return model.browse(self._namlah_int(template_id)).exists()
        code = str(template_code or '').strip()
        if not code:
            return model
        return model.search([('x_code', '=', code), ('x_active', '=', True)], limit=1)

    def _namlah_payload(self):
        self.ensure_one()
        return {
            'id': self.id,
            'accessId': self.id,
            'code': self.x_code,
            'templateCode': self.x_template_id.x_code if self.x_template_id else '',
            'templateId': self.x_template_id.id if self.x_template_id else None,
            'taskId': self.x_task_id.id if self.x_task_id else None,
            'partnerId': self.x_partner_id.id if self.x_partner_id else None,
            'requestedBy': self.x_partner_id.name if self.x_partner_id else '',
            'roleCode': self.x_role_code or '',
            'model': self.x_model or '',
            'resId': self.x_res_id,
            'operation': self.x_operation or '',
            'state': self.x_state or '',
            'reason': self.x_reason or '',
            'koloniCode': self.x_koloni_code or '',
            'grantedById': self.x_granted_by_id.id if self.x_granted_by_id else None,
            'grantedBy': self.x_granted_by_id.name if self.x_granted_by_id else '',
            'grantedAt': self.x_granted_at.strftime('%Y-%m-%d %H:%M:%S') if self.x_granted_at else '',
            'expiresAt': self.x_expires_at.strftime('%Y-%m-%d %H:%M:%S') if self.x_expires_at else '',
            'note': self.x_note or '',
        }

    # ------------------------------------------------------------------ event
    @api.model
    def _namlah_publish_access_event(self, access, event_type=None, actor=None, payload=None):
        """Tulis event audit; helper task dipakai bila pengajuan bertaut misi.

        Supports both signatures:
        - (access_record, event_type, actor=None, payload=None)
        - (event_type, actor=None, payload=None) for legacy callers where self/record is implied.
        """
        # Backward-compatible arg normalization
        if isinstance(access, str) and (event_type is None or isinstance(event_type, dict) or isinstance(event_type, str) and event_type not in ('',)):
            # Heuristic: legacy call (event_type, actor, payload)
            # If event_type looks like a known actor/payload positional, shift.
            # Legacy: self._namlah_publish_access_event('data_access.granted', actor, {...})
            # So access=str event, event_type=actor, actor=payload
            if event_type is None or isinstance(event_type, dict) or (isinstance(event_type, str) and not event_type.startswith('data_access.') and not event_type.startswith('misi.') and not event_type.startswith('task.')):
                # likely legacy: (event_type, actor, payload)
                legacy_event = access
                legacy_actor = event_type
                legacy_payload = actor
                record = self if isinstance(self, models.Model) and self._name == 'x_namlah.data_access' and len(self) == 1 else self.env['x_namlah.data_access']
                event_type, actor, payload = legacy_event, legacy_actor, legacy_payload
                access = record
        record = access if isinstance(access, models.Model) and access._name == 'x_namlah.data_access' else None
        if record is None and isinstance(self, models.Model) and self._name == 'x_namlah.data_access' and len(self) == 1:
            record = self
        if record is None:
            record = self.env['x_namlah.data_access']
        event_type = str(event_type or '').strip()
        try:
            env = self.env(user=2, su=True)  # service env (append-only event)
            body = dict(payload or {})
            if record:
                body.update({
                    'accessId': record.id,
                    'accessCode': record.x_code,
                    'state': record.x_state,
                })
            actor_label = self._namlah_actor_label(actor)
            koloni = (record.x_koloni_code or '').strip() if record else str((payload or {}).get('koloniCode') or '').strip()
            key = f'data_access.{record.id if record else uuid4().hex}.{event_type}.{uuid4().hex[:8]}'
            task = record.x_task_id if record and record.x_task_id else self.env['project.task']
            if task:
                task._namlah_publish_event(event_type, task, actor_label, koloni, key, body)
                return True
            asal = f'template:{record.x_template_id.x_code}' if record and record.x_template_id else 'aktivitas'
            env['x_namlah.event'].create({
                'x_event_id': f'acc_{uuid4().hex}',
                'x_type': event_type,
                'x_asal': asal,
                'x_aktor': actor_label,
                'x_koloni': koloni,
                'x_kunci_idempoten': key,
                'x_payload': body,
                'x_task_id': False,
                'company_id': self.env.company.id,
            })
            return True
        except Exception:
            _logger.exception('Namlah: gagal publish event akses %s', event_type)
            return False

    # ----------------------------------------------------------- service API
    @api.model
    def namlah_request_access(self, vals, actor=None):
        """Buat pengajuan `requested` (idempoten untuk pasangan yang sama)."""
        vals = dict(vals or {})
        template_code = str(vals.get('templateCode') or vals.get('x_template_code') or '').strip()
        template = self._namlah_template(
            template_code=template_code,
            template_id=vals.get('templateId') or vals.get('x_template_id'),
        )
        if not template:
            raise UserError('Template/SOP aktif tidak ditemukan.')

        model = str(vals.get('model') or vals.get('x_model') or '').strip()
        if not model:
            raise UserError('Model wajib diisi.')
        res_id = self._namlah_int(vals.get('resId') or vals.get('x_res_id'))
        if res_id <= 0:
            raise UserError('resId harus berupa ID record yang valid.')
        operation = str(vals.get('operation') or vals.get('x_operation') or '').strip().lower()
        if operation not in _OPERATIONS:
            raise UserError(f'Operasi tidak dikenal: {operation or "-"}')

        task_id = self._namlah_int(vals.get('taskId') or vals.get('x_task_id'))
        if task_id:
            task = self.env['project.task'].sudo().browse(task_id).exists()
            if not task:
                raise UserError('Misi/tugas tidak ditemukan.')
            if (task.x_namlah_template_code or '').strip() != template.x_code:
                raise UserError('Misi/tugas tidak cocok dengan template ini.')

        partner_id = self._namlah_int(vals.get('partnerId') or vals.get('x_partner_id'))
        partner_id = partner_id or self._namlah_actor_partner_id(actor)
        role_code = str(
            vals.get('roleCode') or vals.get('x_role_code')
            or (actor or {}).get('roleCode') or ''
        ).strip().lower()
        koloni_code = str(
            vals.get('koloniCode') or vals.get('x_koloni_code')
            or (actor or {}).get('koloniCode') or ''
        ).strip()
        reason = str(vals.get('reason') or vals.get('x_reason') or '').strip()
        if not reason:
            raise UserError('Alasan pengajuan wajib diisi.')

        domain = [
            ('x_state', '=', 'requested'),
            ('x_template_id', '=', template.id),
            ('x_partner_id', '=', partner_id),
            ('x_model', '=', model),
            ('x_res_id', '=', res_id),
            ('x_operation', '=', operation),
            ('x_koloni_code', '=', koloni_code),
        ]
        existing = self.sudo().search(domain, limit=1, order='id desc')
        if existing:
            return existing

        record = self.sudo().create({
            'x_code': f'ACC-{uuid4().hex[:12].upper()}',
            'x_template_id': template.id,
            'x_task_id': task_id or False,
            'x_partner_id': partner_id,
            'x_role_code': role_code,
            'x_model': model,
            'x_res_id': res_id,
            'x_operation': operation,
            'x_state': 'requested',
            'x_reason': reason,
            'x_koloni_code': koloni_code,
        })
        record._namlah_publish_access_event('data_access.requested', actor, {
            'model': model,
            'resId': res_id,
            'operation': operation,
            'reason': reason,
            'koloniCode': koloni_code,
        })
        return record

    _AUDIT_FIELDS = (
        'x_template_id', 'x_task_id', 'x_partner_id', 'x_model', 'x_res_id',
        'x_operation', 'x_state', 'x_reason', 'x_koloni_code', 'x_expires_at', 'x_note',
    )

    @staticmethod
    def _audit_val(v):
        if hasattr(v, 'ids'):
            return v.ids
        if hasattr(v, 'id'):
            return v.id
        return v

    def write(self, vals):
        tracked = [f for f in self._AUDIT_FIELDS if f in vals]
        old = {}
        if tracked:
            for rec in self:
                old[rec.id] = {f: self._audit_val(rec[f]) for f in tracked}
        res = super().write(vals)
        if tracked:
            for rec in self:
                before = old.get(rec.id, {})
                after = {f: self._audit_val(rec[f]) for f in tracked}
                changes = {f: {'before': before.get(f), 'after': after.get(f)}
                           for f in tracked if before.get(f) != after.get(f)}
                if changes:
                    rec._namlah_publish_access_event(rec, 'data_access.audit.write', payload={'changes': changes})
        return res

    # ------------------------------------------------------------ keputusan
    def action_grant(self, note=None, expires_at=None, actor=None):
        """Ratu/admin menyetujui pengajuan `requested`."""
        self.ensure_one()
        if self.x_state != 'requested':
            raise UserError('Hanya pengajuan berstatus Diajukan yang bisa disetujui.')
        vals = {
            'x_state': 'granted',
            'x_granted_by_id': self._namlah_actor_partner_id(actor),
            'x_granted_at': fields.Datetime.now(),
            'x_note': str(note or '').strip(),
        }
        if expires_at:
            vals['x_expires_at'] = expires_at
        self.sudo().write(vals)
        self._namlah_publish_access_event('data_access.granted', actor, {
            'note': vals['x_note'],
            'expiresAt': str(expires_at or ''),
            'koloniCode': self.x_koloni_code,
        })
        return self

    def action_reject(self, reason=None, actor=None):
        """Ratu/admin menolak pengajuan `requested`."""
        self.ensure_one()
        if self.x_state != 'requested':
            raise UserError('Hanya pengajuan berstatus Diajukan yang bisa ditolak.')
        alasan = str(reason or '').strip() or 'Ditolak oleh Ratu/admin.'
        self.sudo().write({'x_state': 'rejected', 'x_reason': alasan, 'x_note': ''})
        self._namlah_publish_access_event('data_access.rejected', actor, {
            'reason': alasan,
            'koloniCode': self.x_koloni_code,
        })
        return self

    def action_revoke(self, reason=None, actor=None):
        """Ratu/admin mencabut grant yang masih berlaku."""
        self.ensure_one()
        if self.x_state != 'granted':
            raise UserError('Hanya akses berstatus Disetujui yang bisa dicabut.')
        alasan = str(reason or '').strip() or 'Dicabut oleh Ratu/admin.'
        self.sudo().write({'x_state': 'revoked', 'x_reason': alasan})
        self._namlah_publish_access_event('data_access.revoked', actor, {
            'reason': alasan,
            'koloniCode': self.x_koloni_code,
        })
        return self

    def action_cancel(self, reason=None, actor=None):
        """Pemohon membatalkan pengajuan sendiri yang masih `requested`.

        Berbeda dari `action_revoke` (Ratu/admin mencabut grant), aksi ini
        hanya menutup antrean sebelum keputusan dijatuhkan.
        """
        self.ensure_one()
        if self.x_state != 'requested':
            raise UserError('Hanya pengajuan berstatus Diajukan yang bisa dibatalkan.')
        alasan = str(reason or '').strip() or 'Dibatalkan oleh pemohon.'
        self.sudo().write({'x_state': 'revoked', 'x_reason': alasan, 'x_note': ''})
        self._namlah_publish_access_event('data_access.cancelled', actor, {
            'reason': alasan,
            'koloniCode': self.x_koloni_code,
        })
        return self

    @api.model
    def _namlah_record_ratu_access(self, actor=None, template=None, template_code=None,
                                   model=None, res_id=0, operation=None,
                                   role_code=None, koloni_code=None):
        """Catat grant idempoten untuk Ratu/admin saat guard melewati akses."""
        model = str(model or '').strip()
        res_id = self._namlah_int(res_id)
        operation = str(operation or '').strip().lower()
        if not (model and res_id and operation):
            return None
        template = self._namlah_template(template=template, template_code=template_code)
        partner_id = self._namlah_actor_partner_id(actor)
        domain = [
            ('x_state', '=', 'granted'),
            ('x_partner_id', '=', partner_id),
            ('x_model', '=', model),
            ('x_res_id', '=', res_id),
            ('x_operation', '=', operation),
        ]
        if template:
            domain.append(('x_template_id', '=', template.id))
        elif str(template_code or '').strip():
            domain.append(('x_template_id.x_code', '=', str(template_code).strip()))
        if str(role_code or '').strip():
            domain.append(('x_role_code', '=', str(role_code).strip().lower()))
        if str(koloni_code or '').strip():
            domain.append(('x_koloni_code', '=', str(koloni_code).strip()))
        existing = self.sudo().search(domain, limit=1, order='id desc')
        if existing:
            return existing
        if not template:
            raise UserError('Template/SOP aktif tidak ditemukan.')
        record = self.sudo().create({
            'x_code': f'ACC-{uuid4().hex[:12].upper()}',
            'x_template_id': template.id,
            'x_partner_id': partner_id,
            'x_role_code': str(role_code or '').strip().lower(),
            'x_model': model,
            'x_res_id': res_id,
            'x_operation': operation,
            'x_state': 'granted',
            'x_koloni_code': str(koloni_code or '').strip(),
            'x_granted_by_id': partner_id,
            'x_granted_at': fields.Datetime.now(),
            'x_note': 'Tercatat otomatis untuk Ratu/admin.',
        })
        record._namlah_publish_access_event('data_access.granted', actor, {
            'source': 'ratu',
            'model': model,
            'resId': res_id,
            'operation': operation,
            'koloniCode': record.x_koloni_code,
        })
        return record
