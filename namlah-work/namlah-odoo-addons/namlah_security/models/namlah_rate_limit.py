"""Throttle DB-backed untuk endpoint auth/OTP/registrasi.

Multi-worker aman: tidak ada threading.Lock/dict in-memory. Identifier dan IP
disimpan sebagai HMAC-SHA256 dengan kunci ICP `namlah.security.rate_hmac_key`
(yang di-generate runtime bila belum ada) — tidak ada email/HP/IP plaintext.
"""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

from odoo import api, fields, models

HMAC_KEY_PARAM = 'namlah.security.rate_hmac_key'


class NamlahRateLimit(models.Model):
    _name = 'namlah.rate.limit'
    _description = 'Namlah — Catatan Rate Limit (technical)'
    _order = 'create_date desc'

    scope = fields.Char(string='Scope', required=True, index=True)
    identifier_hash = fields.Char(string='Identifier (HMAC)', required=True, index=True)
    ip_hash = fields.Char(string='IP (HMAC)', index=True)
    metadata = fields.Json(string='Metadata minimal', default=dict)

    def init(self):
        # ACL: technical rate-limit/credential store
        self._cr.execute("""
            CREATE INDEX IF NOT EXISTS namlah_rate_limit_scope_hash_date_idx
            ON namlah_rate_limit (scope, identifier_hash, create_date)
        """)

    @api.model
    def _hmac_key(self):
        # ACL: technical rate-limit/credential store
        params = self.env['ir.config_parameter'].sudo()
        key = (params.get_str(HMAC_KEY_PARAM, '') or '').strip()
        if not key:
            key = secrets.token_hex(32)
            params.set_str(HMAC_KEY_PARAM, key)
        return key.encode('utf-8')

    @api.model
    def _digest(self, value):
        raw = str(value or '').strip().lower()
        if not raw:
            return ''
        return hmac.new(self._hmac_key(), raw.encode('utf-8'), hashlib.sha256).hexdigest()

    @api.model
    def record(self, scope, identifier, ip, metadata=None):
        """Tulis satu kejadian. Return record yang dibuat."""
        # ACL: technical rate-limit/credential store
        safe = {}
        for key, value in (metadata or {}).items():
            if key in ('scope', 'action', 'route', 'result'):
                safe[str(key)] = str(value)[:64]
        values = {
            'scope': str(scope or '')[:64],
            'identifier_hash': self._digest(identifier),
            'ip_hash': self._digest(ip),
            'metadata': safe,
        }
        return self.sudo().create(values)

    @api.model
    def count_since(self, scope, identifier, ip, since):
        """Jumlah kejadian untuk (scope, identifier, ip) sejak `since`."""
        # ACL: technical rate-limit/credential store
        if isinstance(since, datetime):
            since = fields.Datetime.to_string(since)
        domain = [
            ('scope', '=', str(scope or '')[:64]),
            ('identifier_hash', '=', self._digest(identifier)),
            ('create_date', '>=', since),
        ]
        ip_hash = self._digest(ip)
        if ip_hash:
            domain.append(('ip_hash', '=', ip_hash))
        return self.sudo().search_count(domain)

    @api.model
    def cleanup_old(self, days=1):
        """Hapus catatan lebih tua dari `days` hari; return jumlah yang dihapus."""
        # ACL: technical rate-limit/credential store
        try:
            days = max(1, int(days))
        except (TypeError, ValueError):
            days = 1
        cutoff = fields.Datetime.to_string(datetime.utcnow() - timedelta(days=days))
        rows = self.sudo().search([('create_date', '<', cutoff)])
        count = len(rows)
        rows.unlink()
        return count
