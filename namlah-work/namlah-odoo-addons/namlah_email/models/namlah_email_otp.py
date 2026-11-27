import logging
import secrets
from datetime import date, timedelta

from odoo import fields, models

_logger = logging.getLogger(__name__)

FROM_EMAIL = 'Namlah <no-reply@lokal.or.id>'
OTP_TTL_MINUTES = 10
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_COOLDOWN_SECONDS = 60

_PURPOSE_LABELS = {
    'verify_email': 'Verifikasi Email',
    'reset_pin': 'Atur Ulang PIN',
    'reset_password': 'Atur Ulang Password',
}

_PURPOSE_TEXTS = {
    'verify_email': (
        'Masukkan kode 6 digit di bawah ini untuk memverifikasi email Anda '
        'pada aplikasi Namlah. Setelah terverifikasi, Anda bisa memakai '
        'pemulihan PIN/password lewat email kapan pun.'
    ),
    'reset_pin': (
        'Kami menerima permintaan atur ulang PIN Anda. Masukkan kode 6 digit '
        'di bawah ini pada halaman pemulihan untuk menyetel PIN baru. '
        'Jika Anda tidak melakukan permintaan ini, abaikan email ini.'
    ),
    'reset_password': (
        'Kami menerima permintaan atur ulang password Anda. Masukkan kode 6 digit '
        'di bawah ini pada halaman pemulihan untuk menyetel password baru. '
        'Jika Anda tidak melakukan permintaan ini, abaikan email ini.'
    ),
}

_SUBJECTS = {
    'verify_email': 'Kode verifikasi email Namlah Anda',
    'reset_pin': 'Kode atur ulang PIN Namlah Anda',
    'reset_password': 'Kode atur ulang password Namlah Anda',
}


# Palet resmi Namlah — Sarang Semut (selaras namlah_theme / namlah_website)
NM_CREAM = '#FFF3C9'
NM_PAPER = '#FFFDF4'
NM_SURFACE = '#FFFEF0'
NM_GOLD = '#F4BD42'
NM_GOLD_DEEP = '#C57A23'
NM_INK = '#102017'
NM_GREEN = '#31A866'
NM_GREEN_DEEP = '#1F7A4D'
NM_MUTED = '#4E5A50'


def _render_email_html(code, purpose, brand='Namlah'):
    label = _PURPOSE_LABELS.get(purpose, 'Verifikasi')
    body_text = _PURPOSE_TEXTS.get(purpose, _PURPOSE_TEXTS['verify_email'])
    brand_upper = (brand or 'Namlah').upper()
    tahun = date.today().year
    return f"""<!DOCTYPE html>
<html lang="id">
  <head>
    <meta charset="utf-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1"/>
    <title>{label} — {brand}</title>
  </head>
  <body style="margin:0;padding:0;background:{NM_CREAM};font-family:'Inter Namlah',Arial,Helvetica,sans-serif;color:{NM_INK};">
    <div style="max-width:480px;margin:24px auto;background:{NM_PAPER};border:2px solid {NM_INK};border-radius:16px;overflow:hidden;">
      <div style="height:6px;background:{NM_GREEN};line-height:6px;font-size:6px;">&nbsp;</div>
      <div style="background:{NM_INK};color:{NM_PAPER};padding:20px 24px;">
        <p style="margin:0;font-size:11px;letter-spacing:3px;color:{NM_GOLD};text-transform:uppercase;font-weight:700;">{brand_upper} &middot; SARANG SEMUT</p>
        <h1 style="margin:6px 0 0;font-size:22px;font-weight:800;letter-spacing:-0.5px;color:{NM_PAPER};">{label}</h1>
      </div>
      <div style="padding:24px;">
        <p style="margin:0 0 16px;font-size:14px;line-height:1.6;color:{NM_INK};">{body_text}</p>
        <div style="text-align:center;margin:20px 0;">
          <div style="display:inline-block;background:{NM_CREAM};color:{NM_INK};border:2px solid {NM_INK};font-size:28px;font-weight:800;letter-spacing:10px;padding:14px 22px 14px 32px;border-radius:12px;">{code}</div>
        </div>
        <p style="margin:0;font-size:12px;line-height:1.6;color:{NM_MUTED};">
          Kode berlaku <strong>{OTP_TTL_MINUTES} menit</strong> dan hanya bisa dipakai satu kali.
          Jangan bagikan kode ini ke siapa pun, termasuk tim {brand}.<br/>
          Jika Anda tidak merasa meminta ini, abaikan email ini — akun Anda tetap aman.
        </p>
      </div>
      <div style="background:{NM_SURFACE};border-top:2px dashed {NM_INK};padding:14px 24px;">
        <p style="margin:0;font-size:11px;color:{NM_MUTED};">&copy; {tahun} {brand} — Sarang Semut. Email ini dikirim otomatis, jangan dibalas.</p>
      </div>
    </div>
  </body>
</html>"""


class NamlahEmailOtp(models.Model):
    _name = 'namlah.email.otp'
    _description = 'Namlah Email OTP'
    _order = 'create_date desc'

    user_id = fields.Many2one('res.users', required=True, ondelete='cascade', index=True)
    email = fields.Char(required=True)
    purpose = fields.Selection(
        selection=[('verify_email', 'Verifikasi Email'),
                   ('reset_pin', 'Reset PIN'),
                   ('reset_password', 'Reset Password')],
        required=True, index=True,
    )
    code_hash = fields.Char(required=True, index=True)
    expires_at = fields.Datetime(required=True)
    attempts = fields.Integer(default=0)
    consumed = fields.Boolean(default=False, index=True)

    # ---------------------------------------------------------- helpers
    @staticmethod
    def _otp_salt(env):
        icp = env['ir.config_parameter'].sudo()
        salt = (icp.get_str('namlah.email_otp_salt', '') or '').strip()
        if not salt:
            salt = secrets.token_hex(32)
            row = icp.search([('key', '=', 'namlah.email_otp_salt')], limit=1)
            if row:
                row.write({'value': salt})
            else:
                icp.create({'key': 'namlah.email_otp_salt', 'value': salt})
        return salt

    @staticmethod
    def _hash_code(env, code):
        import hashlib
        return hashlib.sha256(f'{NamlahEmailOtp._otp_salt(env)}:{code}'.encode('utf-8')).hexdigest()

    # ---------------------------------------------------------- API publik
    @classmethod
    def _issue(cls, env, user, purpose, channel='email'):
        """Kirim OTP ke channel user (email atau telegram). Return (ok, message)."""
        is_tg = channel == 'telegram'
        if is_tg:
            chat_id = ((user.partner_id.x_namlah_telegram_chat_id if user.partner_id else '') or '').strip()
            if not chat_id:
                return False, 'Telegram belum terhubung pada akun ini. Buat tautan linking dulu (/namlah/telegram/link).'
            destination = chat_id
        else:
            destination = user._namlah_email_address()
            if not destination:
                return False, 'Email belum terdaftar pada akun ini.'

        # Cooldown kirim ulang
        latest = env['namlah.email.otp'].sudo().search([
            ('user_id', '=', user.id), ('purpose', '=', purpose),
        ], limit=1)
        if latest and (fields.Datetime.now() - latest.create_date).total_seconds() < OTP_RESEND_COOLDOWN_SECONDS:
            return False, 'Tunggu 1 menit sebelum meminta kode lagi.'

        # Konsumsi OTP lama yang belum dipakai
        stale = env['namlah.email.otp'].sudo().search([
            ('user_id', '=', user.id), ('purpose', '=', purpose), ('consumed', '=', False),
        ])
        stale.write({'consumed': True})

        code = f'{secrets.randbelow(1_000_000):06d}'
        env['namlah.email.otp'].sudo().create({
            'user_id': user.id,
            'email': destination,
            'purpose': purpose,
            'code_hash': cls._hash_code(env, code),
            'expires_at': fields.Datetime.now() + timedelta(minutes=OTP_TTL_MINUTES),
        })

        if is_tg:
            return cls._send_telegram_otp(env, user, destination, purpose, code)

        brand = 'Namlah'
        mail = env['mail.mail'].sudo().create({
            'subject': _SUBJECTS.get(purpose, 'Kode Namlah'),
            'body_html': _render_email_html(code, purpose, brand),
            'email_to': destination,
            'email_from': FROM_EMAIL,
            'auto_delete': True,
        })
        try:
            mail.send(raise_exception=True)
        except Exception as err:
            otp = env['namlah.email.otp'].sudo().search([
                ('user_id', '=', user.id), ('purpose', '=', purpose), ('consumed', '=', False),
            ], order='id desc', limit=1)
            otp.write({'consumed': True})
            _logger.warning('Namlah OTP (%s) gagal terkirim ke user %s: %s', purpose, user.id, err)
            return False, 'Gagal mengirim email OTP. Periksa konfigurasi server SMTP (Settings → Outgoing Mail Servers) atau hubungi admin.'
        return True, 'Kode OTP dikirim ke email Anda.'

    @classmethod
    def _send_telegram_otp(cls, env, user, chat_id, purpose, code):
        """Kirim OTP lewat Telegram Bot API (bila bot terkonfigurasi / dry-run)."""
        label = _PURPOSE_LABELS.get(purpose, 'Verifikasi')
        body = (
            f'🔐 *Namlah — {label}*\n\n'
            f'Kode OTP Anda: *{code}*\n\n'
            f'Berlaku {OTP_TTL_MINUTES} menit, hanya sekali pakai. '
            f'Jangan bagikan ke siapa pun — tim Namlah tidak pernah meminta kode ini.\n'
            f'Jika Anda tidak meminta, abaikan pesan ini.'
        )
        icp = env['ir.config_parameter'].sudo()
        enabled = icp.get_bool('namlah_telegram.enabled', True)
        dry_run = icp.get_bool('namlah_telegram.dry_run', True)
        token = str(icp.get_str('namlah_telegram.bot_token', '') or '').strip()

        log = {
            'name': f'OTP {label}',
            'partner_id': user.partner_id.id if user.partner_id else False,
            'chat_id': chat_id,
            'direction': 'out',
            'purpose': 'otp',
            'body': body,
            'sent_by_user_id': env.user.id or False,
        }
        if not enabled:
            cls._log_telegram(env, log, 'skipped', 'bot_disabled')
            return False, 'Bot Telegram nonaktif (admin bisa mengaktifkan di Settings).'
        if dry_run:
            cls._log_telegram(env, log, 'skipped', 'dry_run')
            return True, 'Kode OTP (dry-run) tercatat — matikan Mode simulasi di Settings untuk kirim sungguhan.'
        if not token:
            cls._log_telegram(env, log, 'skipped', 'not_configured')
            return False, 'Bot Telegram belum dikonfigurasi (token belum diisi admin).'

        import requests
        try:
            resp = requests.post(
                f'https://api.telegram.org/bot{token}/sendMessage',
                json={'chat_id': chat_id, 'text': body, 'parse_mode': 'Markdown', 'disable_web_page_preview': True},
                timeout=15,
            )
        except Exception as err:
            cls._log_telegram(env, log, 'failed', f'network: {err}')
            return False, 'Gagal mengirim OTP via Telegram.'

        if resp.status_code == 200:
            cls._log_telegram(env, log, 'sent', '')
            return True, 'Kode OTP dikirim ke Telegram Anda.'
        cls._log_telegram(env, log, 'failed', f'http_{resp.status_code}: {resp.text[:200]}')
        return False, 'Gagal mengirim OTP via Telegram.'

    @classmethod
    def _log_telegram(cls, env, vals, state, error):
        try:
            env['x_namlah.telegram.message'].sudo().create({**vals, 'state': state, 'error': error})
        except Exception:
            pass  # telegram module opsional

    @classmethod
    def _verify(cls, env, user, purpose, code):
        """Verifikasi OTP. Return status string: ok / invalid / expired / too_many."""
        otp = env['namlah.email.otp'].sudo().search([
            ('user_id', '=', user.id), ('purpose', '=', purpose), ('consumed', '=', False),
        ], limit=1)
        if not otp:
            return 'invalid'
        if fields.Datetime.now() > otp.expires_at:
            otp.write({'consumed': True})
            return 'expired'
        if otp.attempts >= OTP_MAX_ATTEMPTS:
            otp.write({'consumed': True})
            return 'too_many'
        if otp.code_hash != cls._hash_code(env, str(code or '').strip()):
            otp.attempts += 1
            if otp.attempts >= OTP_MAX_ATTEMPTS:
                otp.write({'consumed': True})
            return 'invalid'
        otp.write({'consumed': True})
        return 'ok'
