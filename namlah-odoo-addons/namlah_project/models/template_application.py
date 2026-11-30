"""Penerapan template platform per koloni/unit (Aktivitas Ratu).

Template global didefinisikan Admin; Ratu menerapkan/mengaktifkan template
di koloninya dengan parameter terbatas. Setiap aksi penting memancarkan audit event.
"""

import json
import logging

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

from .work_template import validate_proof_schema, validate_template_config

_logger = logging.getLogger(__name__)


def normalize_proof_payload(payload):
    """Normalize proof payload into a dict with 'items' list."""
    if payload is None:
        return {'items': []}
    if isinstance(payload, str):
        payload = json.loads(payload)
    if isinstance(payload, list):
        return {'items': payload}
    if isinstance(payload, dict):
        if isinstance(payload.get('items'), list):
            return payload
        return {'items': [payload]}
    raise ValueError('invalid_proof_payload')


def proof_types_satisfied(proof_schema_raw, proof_payload):
    """Check required proof types in schema against submitted payload.

    Returns (ok, missing_types, errors). This is a pure helper for static tests.
    Schema may be a list of stage/proof objects; proof items with `required: true`
    must be present in payload by type.
    """
    ok_schema, errors = validate_proof_schema(proof_schema_raw)
    if not ok_schema:
        return False, [], errors
    if not proof_schema_raw:
        return True, [], []
    schema = json.loads(proof_schema_raw) if isinstance(proof_schema_raw, str) else proof_schema_raw
    required = []
    items = schema if isinstance(schema, list) else (schema.get('stages') or schema.get('proof') or schema.get('proofs') or [])
    if isinstance(schema, dict) and not isinstance(items, list):
        items = [schema]
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        proofs = item.get('proof') or item.get('proofs') or [item]
        for p in proofs:
            if isinstance(p, dict) and p.get('required', True):
                ptype = p.get('type') or p.get('proof_type')
                if ptype:
                    required.append(ptype)
    try:
        payload_norm = normalize_proof_payload(proof_payload)
    except Exception as exc:
        return False, required, [f'invalid_payload:{exc.__class__.__name__}']
    present = {(i.get('type') or i.get('proof_type')) for i in payload_norm['items'] if isinstance(i, dict)}
    missing = [t for t in required if t not in present]
    return len(missing) == 0, missing, []


def evaluate_template_stage_transition(stage_fold, schema_raw, payload, force=False):
    """Pure decision helper for stage transition proof enforcement.

    Returns dict: {ok, blocked, missing, errors, should_audit}.
    - No schema or force -> not blocked.
    - Fold stage with required proofs missing/invalid -> blocked.
    """
    if force or not schema_raw:
        return {'ok': True, 'blocked': False, 'missing': [], 'errors': [], 'should_audit': bool(schema_raw) and not force}
    ok, missing, errs = proof_types_satisfied(schema_raw, payload)
    blocked = bool(stage_fold and (not ok or missing))
    return {
        'ok': ok and not blocked,
        'blocked': blocked,
        'missing': missing,
        'errors': errs,
        'should_audit': True,
    }


class NamlahTemplateApplication(models.Model):
    _name = 'x_namlah.template.application'
    _description = 'Penerapan Template Sarang Semut per Koloni'
    _order = 'id desc'

    x_name = fields.Char(string='Nama', compute='_compute_name', store=True)
    x_template_id = fields.Many2one('x_namlah.work.template', string='Template', required=True, index=True, ondelete='restrict')
    x_template_version = fields.Char(string='Versi Template', related='x_template_id.x_version', store=True, readonly=True)
    x_koloni_code = fields.Char(string='Kode Koloni', required=True, index=True)
    x_department_id = fields.Many2one('hr.department', string='Unit/Koloni', index=True)
    x_actor_partner_id = fields.Many2one('res.partner', string='Aktor', index=True)
    x_state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('revoked', 'Revoked'),
    ], string='Status', default='draft', required=True, index=True)
    x_applied_by_id = fields.Many2one('res.users', string='Diterapkan Oleh', readonly=True)
    x_applied_at = fields.Datetime(string='Diterapkan Pada', readonly=True)
    x_revoked_by_id = fields.Many2one('res.users', string='Dicabut Oleh', readonly=True)
    x_revoked_at = fields.Datetime(string='Dicabut Pada', readonly=True)
    x_revoke_reason = fields.Text(string='Alasan Cabut')
    x_valid_until = fields.Date(string='Berlaku Sampai')
    x_config = fields.Text(string='Konfigurasi Koloni', help='JSON parameter terbatas yang boleh disesuaikan Ratu.')
    x_notes = fields.Text(string='Catatan')
    x_audit_required = fields.Boolean(string='Wajib Audit', related='x_template_id.x_audit_required', store=True, readonly=True)

    @api.depends('x_template_id', 'x_koloni_code')
    def _compute_name(self):
        for rec in self:
            tpl = rec.x_template_id.x_code or rec.x_template_id.x_name or 'template'
            rec.x_name = f"{tpl} @ {rec.x_koloni_code or '-'}"

    @api.constrains('x_template_id', 'x_config')
    def _check_template_config(self):
        for rec in self:
            tpl = rec.x_template_id
            ok, errs = validate_template_config(
                tpl.x_creates_record, tpl.x_target_model, tpl.x_audit_required)
            if not ok:
                raise ValidationError(_('Konfigurasi template tidak valid: %s') % ', '.join(errs))
            ok_schema, schema_errs = validate_proof_schema(tpl.x_proof_schema)
            if not ok_schema:
                raise ValidationError(_('Proof schema template tidak valid: %s') % ', '.join(schema_errs))
            if rec.x_config:
                try:
                    data = json.loads(rec.x_config)
                    if not isinstance(data, dict):
                        raise ValueError('config must be object')
                except Exception as exc:
                    raise ValidationError(_('Konfigurasi penerapan harus JSON object: %s') % exc)

    def _emit_event(self, event_type, payload=None):
        self.ensure_one()
        Event = self.env.get('x_namlah.event')
        if Event is None:
            _logger.warning('x_namlah.event tidak tersedia; event %s tidak dicatat', event_type)
            return False
        body = {
            'templateId': self.x_template_id.id,
            'templateCode': self.x_template_id.x_code,
            'templateVersion': self.x_template_id.x_version,
            'koloniCode': self.x_koloni_code,
            'applicationId': self.id,
            'state': self.x_state,
        }
        if payload:
            body.update(payload)
        try:
            import uuid
            actor = False
            partner = self.x_actor_partner_id
            if partner:
                actor = getattr(partner, 'x_namlah_semut_id', False) or partner.name or str(partner.id)
            actor = actor or self.env.user.login or str(self.env.uid)
            koloni = self.x_koloni_code or 'GLOBAL'
            event_id = f'evt-{uuid.uuid4().hex[:16]}'
            idem = f'{event_type}:{self.id}:{event_id}'
            return Event.create({
                'x_event_id': event_id,
                'x_type': event_type,
                'x_waktu': fields.Datetime.now(),
                'x_asal': 'namlah_project',
                'x_aktor': actor,
                'x_koloni': koloni,
                'x_kunci_idempoten': idem,
                'x_payload': body,
            })
        except Exception:
            _logger.exception('Gagal mencatat event %s', event_type)
            return False

    _AUDIT_FIELDS = (
        'x_template_id', 'x_koloni_code', 'x_department_id', 'x_actor_partner_id',
        'x_state', 'x_valid_until', 'x_config', 'x_notes', 'x_revoke_reason',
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
                    rec._emit_event('template.application.audit', {'changes': changes})
        return res

    def action_apply(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.x_state != 'draft':
                raise UserError(_('Hanya penerapan draft yang bisa diaktifkan.'))
            tpl = rec.x_template_id
            if not tpl:
                raise UserError(_('Template wajib dipilih.'))
            if tpl.x_deprecated:
                raise UserError(_('Template sudah deprecated dan tidak bisa diterapkan.'))
            if tpl.x_valid_from and tpl.x_valid_from > today:
                raise UserError(_('Template belum berlaku.'))
            if tpl.x_valid_until and tpl.x_valid_until < today:
                raise UserError(_('Template sudah kedaluwarsa.'))
            duplicate = self.search([
                ('id', '!=', rec.id),
                ('x_template_id', '=', tpl.id),
                ('x_koloni_code', '=', rec.x_koloni_code),
                ('x_state', '=', 'active'),
            ], limit=1)
            if duplicate:
                raise UserError(_('Template ini sudah aktif untuk koloni tersebut.'))
            rec.write({
                'x_state': 'active',
                'x_applied_by_id': self.env.user.id,
                'x_applied_at': fields.Datetime.now(),
            })
            rec._emit_event('template.applied')
        return True

    def action_revoke(self, reason=None):
        for rec in self:
            if rec.x_state != 'active':
                raise UserError(_('Hanya penerapan aktif yang bisa dicabut.'))
            rec.write({
                'x_state': 'revoked',
                'x_revoked_by_id': self.env.user.id,
                'x_revoked_at': fields.Datetime.now(),
                'x_revoke_reason': reason or rec.x_revoke_reason,
            })
            rec._emit_event('template.revoked', {'reason': reason or ''})
        return True

    def check_proof_payload(self, payload):
        self.ensure_one()
        return proof_types_satisfied(self.x_template_id.x_proof_schema, payload)