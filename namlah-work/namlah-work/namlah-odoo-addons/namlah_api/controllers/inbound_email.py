"""Ingester email masuk (catch-all @lokal.or.id) → channel Discuss.

Cloudflare Email Routing → Worker `lokalmart-inbound-email` → POST raw MIME
ke route ini (auth='none' + shared secret di header `X-Inbound-Secret`).

Setiap email valid di-post ke channel Discuss `Inbound LokalMart`:
  * author  = partner yang cocok dengan alamat From, bila ada; selain itu partner OdooBot
  * body    = header ringkas (From/To/Tanggal) + isi HTML (disanitasi) atau plain text
  * lampiran = disimpan sebagai ir.attachment dan di-post di pesan
  * email dari mailer-daemon/postmaster dan auto-reply diabaikan (bounce guard)

Secret disimpan di ir.config_parameter `namlah.inbound_email_secret` —
di-generate sekali otomatis saat request pertama bila belum ada (tampilkan via
Settings → Technical → Parameters; baca dengan `sudo env`).
"""
import base64
import email
import email.policy
import email.utils
import hmac
import logging
import secrets

from odoo import SUPERUSER_ID, fields, http
from odoo.api import Environment
from odoo.http import request
from odoo.tools import html_sanitize
from markupsafe import Markup

_logger = logging.getLogger(__name__)

INBOUND_CHANNEL_NAME = 'Inbound LokalMart'
MAX_RAW_BYTES = 20 * 1024 * 1024  # 20 MB

_SKIP_SUBJECT_MARKERS = (
    'undeliverable', 'delivery status', 'mail delivery failed', 'delivery failure',
    'auto-reply', 'out of office', 'automatic reply', 'vacation reply',
)
_SKIP_FROM_MARKERS = ('mailer-daemon', 'postmaster', 'mail delivery system', 'noreply', 'no-reply')


def _inbound_secret(env):
    icp = env['ir.config_parameter'].sudo()
    secret = (icp.get_str('namlah.inbound_email_secret', '') or '').strip()
    if not secret:
        secret = secrets.token_urlsafe(32)
        icp.set_str('namlah.inbound_email_secret', secret)
        _logger.info('namlah inbound email: generated namlah.inbound_email_secret (lihat Settings - Technical - Parameters)')
    return secret


def _decode_payload(part):
    """Isi sebuah MIME part sebagai text (str). None bila bukan text."""
    try:
        content = part.get_content()
        if isinstance(content, str):
            return content
    except Exception:
        pass
    payload = part.get_payload(decode=True)
    if not payload:
        return None
    try:
        charset = part.get_content_charset() or 'utf-8'
        return payload.decode(charset, errors='replace')
    except Exception:
        return payload.decode('utf-8', errors='replace')


def _parse_email(raw):
    """Parse raw MIME → dict(from, to, subject, date, html, text, attachments=[(name, bytes, mimetype)])."""
    msg = email.message_from_bytes(raw, policy=email.policy.default)
    from_h = str(msg.get('From') or '')
    to_h = str(msg.get('To') or '')
    subject = str(msg.get('Subject') or '')
    date_h = str(msg.get('Date') or '')

    html_part = None
    text_part = None
    attachments = []
    for part in msg.walk():
        if part.is_multipart():
            continue
        ctype = (part.get_content_type() or '').lower()
        filename = part.get_filename()
        disposition = (part.get('Content-Disposition') or '').lower()
        is_attachment = bool(filename) or 'attachment' in disposition
        if ctype == 'text/html' and not is_attachment:
            html_part = _decode_payload(part)
        elif ctype == 'text/plain' and not is_attachment:
            text_part = _decode_payload(part)
        elif is_attachment:
            try:
                payload = part.get_payload(decode=True)
            except Exception:
                payload = None
            if payload:
                attachments.append((filename or f'attachment-{len(attachments) + 1}', payload, ctype))
    return {'from': from_h, 'to': to_h, 'subject': subject, 'date': date_h,
            'html': html_part, 'text': text_part, 'attachments': attachments}


def _should_skip(parsed):
    from_l = parsed['from'].lower()
    subject_l = parsed['subject'].lower()
    if any(marker in from_l for marker in _SKIP_FROM_MARKERS):
        return 'pengirim sistem/noreply'
    if any(marker in subject_l for marker in _SKIP_SUBJECT_MARKERS):
        return 'auto-reply / bounce'
    return None


def _find_or_create_channel(env):
    channel = env['discuss.channel'].sudo().search(
        [('name', '=', INBOUND_CHANNEL_NAME)], limit=1)
    if channel:
        return channel
    channel = env['discuss.channel'].sudo().create({
        'name': INBOUND_CHANNEL_NAME,
        'channel_type': 'channel',
        'description': 'Semua email masuk ke @lokal.or.id (catch-all) — diposting otomatis.',
    })
    # Semua internal user jadi member, supaya channel tampil di sidebar Discuss mereka.
    internal_users = env.ref('base.group_user').all_user_ids.filtered('active')
    channel._add_members(users=internal_users, post_joined_message=False)
    return channel


def _resolve_author(env, from_header):
    name, addr = email.utils.parseaddr(from_header or '')
    addr = (addr or '').strip().lower()
    if addr and '@' in addr:
        partner = env['res.partner'].sudo().search(
            [('email', 'ilike', addr)], limit=1)
        if partner:
            return partner
    return env.ref('base.partner_root')  # OdooBot


class NamlahInboundEmail(http.Controller):

    @http.route('/namlah/inbound/email', type='http', auth='none', methods=['POST'],
                csrf=False)
    def inbound_email(self):
        public_env = request.env
        env = Environment(public_env.cr, SUPERUSER_ID, dict(public_env.context))
        company_id = int(env.ref('base.main_company').id or 1)
        env = Environment(public_env.cr, SUPERUSER_ID, dict(public_env.context, allowed_company_ids=[company_id]))
        try:
            content_length = int(request.httprequest.content_length or 0)
        except (TypeError, ValueError):
            content_length = 0
        if content_length > MAX_RAW_BYTES:
            return request.make_response('payload too large', [('Content-Type', 'text/plain')], status=413)

        provided = (request.httprequest.headers.get('X-Inbound-Secret') or '').strip()
        expected = _inbound_secret(env)
        if not provided or not hmac.compare_digest(provided, expected):
            _logger.warning('namlah inbound email: secret salah dari %s', request.httprequest.remote_addr)
            return request.make_response('forbidden', [('Content-Type', 'text/plain')], status=403)

        raw = request.httprequest.get_data(cache=True) or b''
        if not raw:
            return request.make_response('empty body', [('Content-Type', 'text/plain')], status=400)

        try:
            parsed = _parse_email(raw)
        except Exception as err:
            _logger.warning('namlah inbound email: gagal parse MIME: %s', err)
            return request.make_response('invalid MIME', [('Content-Type', 'text/plain')], status=400)

        skip_reason = _should_skip(parsed)
        if skip_reason:
            _logger.info('namlah inbound email: dilewati (%s) from=%s subject=%r', skip_reason, parsed['from'], parsed['subject'])
            return request.make_json_response({'ok': True, 'skipped': skip_reason})

        channel = _find_or_create_channel(env)
        author = _resolve_author(env, parsed['from'])

        html_body = parsed['html']
        if html_body:
            body_html = html_sanitize(html_body)
        else:
            text = (parsed['text'] or '').strip()
            if not text:
                text = '(email tanpa isi teks)'
            escaped = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            body_html = '<pre style="white-space:pre-wrap;font-family:inherit;margin:0">%s</pre>' % escaped

        header_html = (
            '<p style="margin:0 0 8px;color:#71717a;font-size:12px;">'
            '<strong>Dari:</strong> %s<br/>'
            '<strong>Kepada:</strong> %s<br/>'
            '<strong>Tanggal:</strong> %s</p>' % (
                (parsed['from'] or '-').replace('&', '&amp;').replace('<', '&lt;'),
                (parsed['to'] or '-').replace('&', '&amp;').replace('<', '&lt;'),
                (parsed['date'] or '-').replace('&', '&amp;').replace('<', '&lt;'),
            )
        )

        attachment_ids = []
        for name, payload, mimetype in parsed['attachments']:
            att = env['ir.attachment'].sudo().create({
                'name': name,
                'datas': base64.b64encode(payload).decode('ascii'),
                'mimetype': mimetype,
            })
            attachment_ids.append(att.id)

        message = channel.message_post(
            body=Markup(header_html) + body_html,
            message_type='comment',
            author_id=author.id,
            subject=parsed['subject'][:255] if parsed['subject'] else False,
            attachment_ids=attachment_ids or None,
        )
        _logger.info('namlah inbound email: from=%s to=%s subject=%r → channel %s (message %s)',
                     parsed['from'], parsed['to'], parsed['subject'], channel.id, message.id)
        return request.make_json_response({'ok': True, 'channel_id': channel.id, 'message_id': message.id})

    @http.route('/namlah/inbound/email/status', type='http', auth='none', methods=['GET'])
    def inbound_email_status(self):
        return request.make_json_response({'ok': True, 'channel': INBOUND_CHANNEL_NAME})
