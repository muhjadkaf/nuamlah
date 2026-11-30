"""Kredensial PIN berbasis KDF (scrypt) — menggantikan hash SHA-256 legacy.

PIN plaintext TIDAK pernah disimpan. Kolom `hash`/`salt` berbentuk hex; `params`
menyimpan parameter scrypt yang dipakai sehingga verifikasi tetap konsisten bila
parameter global diubah di masa depan.
"""
import hashlib
import hmac
import secrets

from odoo import api, fields, models

SCRYPT_PARAMS = {
    'n': 16384,       # 2^14 — ~16 MiB per verifikasi
    'r': 8,
    'p': 1,
    'dklen': 32,
}
_SCRYPT_MAXMEM = 32 * 1024 * 1024


class NamlahPinCredential(models.Model):
    _name = 'namlah.pin.credential'
    _description = 'Namlah — Kredensial PIN (scrypt)'
    _order = 'user_id'

    _sql_constraints = [
        ('pin_credential_user_uniq', 'unique(user_id)', 'Satu kredensial PIN per user.'),
    ]

    user_id = fields.Many2one('res.users', required=True, ondelete='cascade', index=True)
    kdf = fields.Char(string='KDF', required=True, default='scrypt')
    salt = fields.Char(string='Salt (hex)', required=True)
    hash = fields.Char(string='Hash PIN (hex)', required=True)
    params = fields.Json(string='Parameter KDF', default=lambda: dict(SCRYPT_PARAMS))
    created_at = fields.Datetime(string='Dibuat', required=True, default=fields.Datetime.now)
    rotated_at = fields.Datetime(string='Terakhir diputar')

    @api.model
    def make_values(self, uid, pin):
        """Nilai penyimpanan baru untuk `uid` — tidak pernah mengembalikan PIN."""
        params = dict(SCRYPT_PARAMS)
        salt = secrets.token_hex(16)
        digest = hashlib.scrypt(
            str(pin).encode('utf-8'),
            salt=bytes.fromhex(salt),
            n=params['n'], r=params['r'], p=params['p'],
            dklen=params['dklen'], maxmem=_SCRYPT_MAXMEM,
        ).hex()
        return {
            'user_id': uid,
            'kdf': 'scrypt',
            'salt': salt,
            'hash': digest,
            'params': params,
            'created_at': fields.Datetime.now(),
            'rotated_at': fields.Datetime.now(),
        }

    def match_pin(self, pin):
        """Verifikasi constant-time memakai salt + params milik record ini."""
        self.ensure_one()
        if self.kdf != 'scrypt' or not pin or not self.salt or not self.hash:
            return False
        params = self.params or SCRYPT_PARAMS
        try:
            digest = hashlib.scrypt(
                str(pin).encode('utf-8'),
                salt=bytes.fromhex(self.salt),
                n=int(params.get('n', SCRYPT_PARAMS['n'])),
                r=int(params.get('r', SCRYPT_PARAMS['r'])),
                p=int(params.get('p', SCRYPT_PARAMS['p'])),
                dklen=int(params.get('dklen', SCRYPT_PARAMS['dklen'])),
                maxmem=_SCRYPT_MAXMEM,
            ).hex()
        except (TypeError, ValueError, OverflowError):
            return False
        return hmac.compare_digest(self.hash, digest)
