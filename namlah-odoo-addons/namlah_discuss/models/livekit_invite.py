"""LiveKit external invite + audit trail for Sarang Semut Discuss.

Secrets (URL/API key/secret) are read from ir.config_parameter or env vars;
never stored on records. Tokens are generated on demand and not persisted raw.
"""

import base64
import hashlib
import hmac
import json
import logging
import os
import time
import uuid

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

PARAM_URL = 'namlah_discuss.livekit_url'
PARAM_KEY = 'namlah_discuss.livekit_api_key'
PARAM_SECRET = 'namlah_discuss.livekit_api_secret'


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def _jwt_hs256(payload: dict, secret: str) -> str:
    header = {'alg': 'HS256', 'typ': 'JWT'}
    segments = [
        _b64url(json.dumps(header, separators=(',', ':')).encode()),
        _b64url(json.dumps(payload, separators=(',', ':')).encode()),
    ]
    signing_input = '.'.join(segments).encode()
    sig = hmac.new(secret.encode(), signing_input, hashlib.sha256).digest()
    segments.append(_b64url(sig))
    return '.'.join(segments)


class NamlahLivekitInvite(models.Model):
    _name = 'x_namlah.livekit.invite'
    _description = 'LiveKit Invite / Call Audit'
    _order = 'id desc'

    x_name = fields.Char(string='Room', required=True, index=True)
    x_channel_id = fields.Many2one('discuss.channel', string='Channel', ondelete='set null', index=True)
    x_inviter_partner_id = fields.Many2one('res.partner', string='Inviter', index=True)
    x_inviter_user_id = fields.Many2one('res.users', string='Inviter User', index=True)
    x_external_contact = fields.Char(string='External Contact', help='Email/phone/identifier tamu eksternal.')
    x_scope = fields.Selection([
        ('internal', 'Internal'),
        ('external', 'External Guest'),
        ('alliance', 'Alliance'),
    ], default='internal', required=True, index=True)
    x_state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('revoked', 'Revoked'),
    ], default='draft', required=True, index=True)
    x_expires_at = fields.Datetime(string='Expires At')
    x_revoked_at = fields.Datetime(string='Revoked At')
    x_revoke_reason = fields.Text(string='Revoke Reason')
    x_audit_note = fields.Text(string='Audit Note')
    x_koloni_code = fields.Char(string='Koloni Code', index=True)
    x_allow_recording = fields.Boolean(string='Allow Recording', default=False)
    x_token_hint = fields.Char(string='Token Hint', help='Non-secret reference only; never store raw secrets.')
    x_identity = fields.Char(string='Identity', help='LiveKit participant identity.')
    x_last_token_at = fields.Datetime(string='Last Token Issued At', readonly=True)
    x_audit_log = fields.Text(string='Audit Log', readonly=True)

    @api.model
    def _livekit_config(self):
        ICP = self.env['ir.config_parameter'].sudo()
        url = os.environ.get('LIVEKIT_URL') or ICP.get_str(PARAM_URL, '')
        key = os.environ.get('LIVEKIT_API_KEY') or ICP.get_str(PARAM_KEY, '')
        secret = os.environ.get('LIVEKIT_API_SECRET') or ICP.get_str(PARAM_SECRET, '')
        return {'url': (url or '').strip(), 'api_key': (key or '').strip(), 'api_secret': (secret or '').strip()}

    @api.model
    def is_livekit_configured(self):
        cfg = self._livekit_config()
        return bool(cfg['url'] and cfg['api_key'] and cfg['api_secret'])

    def _append_audit(self, event, payload=None):
        self.ensure_one()
        entry = {
            'ts': fields.Datetime.now().isoformat() if hasattr(fields.Datetime.now(), 'isoformat') else str(fields.Datetime.now()),
            'event': event,
            'uid': self.env.uid,
            'payload': payload or {},
        }
        log = []
        if self.x_audit_log:
            try:
                log = json.loads(self.x_audit_log)
            except Exception:
                log = [{'raw': self.x_audit_log}]
        log.append(entry)
        self.sudo().write({'x_audit_log': json.dumps(log, ensure_ascii=False)[-64000:]})
        try:
            Event = self.env['x_namlah.event'].sudo()
            Event.create({
                'x_event_id': f'evt-{uuid.uuid4().hex[:16]}',
                'x_type': event,
                'x_waktu': fields.Datetime.now(),
                'x_asal': 'namlah_discuss',
                'x_aktor': self.env.user.login or str(self.env.uid),
                'x_koloni': self.x_koloni_code or 'GLOBAL',
                'x_kunci_idempoten': f'{event}:{self.id}:{uuid.uuid4().hex[:8]}',
                'x_payload': {'invite_id': self.id, 'room': self.x_name, **(payload or {})},
            })
        except Exception:
            _logger.exception('Failed to emit LiveKit audit event %s', event)

    def action_activate(self):
        for rec in self:
            if rec.x_state == 'revoked':
                raise UserError(_('Invite yang sudah dicabut tidak bisa diaktifkan.'))
            rec.write({'x_state': 'active'})
            rec._append_audit('livekit.invite_activated', {'scope': rec.x_scope})
        return True

    def action_revoke(self, reason=None):
        for rec in self:
            if rec.x_state == 'revoked':
                continue
            rec.write({
                'x_state': 'revoked',
                'x_revoked_at': fields.Datetime.now(),
                'x_revoke_reason': reason or rec.x_revoke_reason,
            })
            rec._append_audit('livekit.invite_revoked', {'reason': reason or ''})
        return True

    def action_issue_token(self):
        self.ensure_one()
        result = self.generate_join_token()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('LiveKit Token Issued'),
                'message': _('Token dibuat untuk %s (hint: %s). Ambil token via RPC/API; token tidak disimpan mentah.') % (result['identity'], self.x_token_hint or ''),
                'type': 'success',
                'sticky': False,
            },
        }

    def generate_join_token(self, identity=None, ttl=3600, can_publish=True, can_subscribe=True):
        """Generate a LiveKit join token. Does not store raw token/secret."""
        self.ensure_one()
        if self.x_state != 'active':
            raise UserError(_('Invite harus aktif sebelum token dibuat.'))
        if self.x_expires_at and self.x_expires_at < fields.Datetime.now():
            self.write({'x_state': 'expired'})
            self._append_audit('livekit.invite_expired', {})
            raise UserError(_('Invite sudah kedaluwarsa.'))
        cfg = self._livekit_config()
        if not (cfg['api_key'] and cfg['api_secret']):
            raise UserError(_('Konfigurasi LiveKit belum lengkap (URL/API key/secret).'))

        ident = (identity or self.x_identity or self.x_external_contact or self.env.user.login or f'user-{self.env.uid}').strip()
        now = int(time.time())
        ttl = max(60, min(int(ttl), 24 * 3600))
        payload = {
            'iss': cfg['api_key'],
            'sub': ident,
            'nbf': now - 10,
            'exp': now + ttl,
            'jti': uuid.uuid4().hex,
            'video': {
                'roomJoin': True,
                'room': self.x_name,
                'canPublish': bool(can_publish),
                'canSubscribe': bool(can_subscribe),
                'canPublishData': bool(can_publish),
            },
            'metadata': json.dumps({'invite_id': self.id, 'scope': self.x_scope, 'koloni': self.x_koloni_code or ''}),
        }
        if self.x_allow_recording:
            payload['video']['roomRecord'] = True
        token = _jwt_hs256(payload, cfg['api_secret'])
        hint = f'{cfg["api_key"][:4]}...{token[-6:]}'
        self.sudo().write({
            'x_last_token_at': fields.Datetime.now(),
            'x_token_hint': hint,
            'x_identity': ident,
        })
        self._append_audit('livekit.token_issued', {'identity': ident, 'ttl': ttl, 'hint': hint})
        return {
            'url': cfg['url'],
            'token': token,
            'room': self.x_name,
            'identity': ident,
            'expires_in': ttl,
        }
