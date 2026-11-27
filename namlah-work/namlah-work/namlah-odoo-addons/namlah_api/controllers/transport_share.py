"""Tautan struk trip bertanda tangan — dipakai WhatsApp & deep-link aplikasi.

Endpoint `/api/transport/share` membuat token HMAC dari server; aplikasi tidak
pernah menyimpan secret. `/api/transport/share/resolve` bisa dibuka tanpa sesi
karena bukti akses ada pada token + kedaluwarsa, bukan pada password.
"""
import hashlib
import hmac
import logging
import time

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import get_actor, json_error, json_ok, read_json_body, require_api_session, service_env
from .task_map_shared import visible_task_domain

_logger = logging.getLogger(__name__)

SECRET_PARAM = 'namlah.transport.share_secret'
PEPPER_PARAM = 'namlah.pin_pepper'
BASE_URL_PARAM = 'namlah.web_base_url'
DEFAULT_BASE_URL = 'https://namlah.lokal.or.id/app/'
DEFAULT_TTL = 7 * 24 * 3600
MAX_TTL = 30 * 24 * 3600


def _share_secret(env):
    cfg = env['ir.config_parameter'].sudo()
    secret = cfg.get_str(SECRET_PARAM, '').strip() or cfg.get_str(PEPPER_PARAM, '').strip()
    return (secret or 'namlah').encode('utf-8')


def _sign(env, task_id, expires):
    payload = f'trip|{int(task_id)}|{int(expires)}'.encode('utf-8')
    return hmac.new(_share_secret(env), payload, hashlib.sha256).hexdigest()


def make_share(env, task, ttl=DEFAULT_TTL):
    """Buat URL struk trip. Token terikat id task + waktu kedaluwarsa."""
    try:
        ttl = int(ttl or DEFAULT_TTL)
    except (TypeError, ValueError):
        ttl = DEFAULT_TTL
    ttl = max(60, min(ttl, MAX_TTL))
    expires = int(time.time()) + ttl
    token = f'{expires}.{_sign(env, task.id, expires)}'
    cfg = env['ir.config_parameter'].sudo()
    base = (cfg.get_str(BASE_URL_PARAM, '').strip() or DEFAULT_BASE_URL).rstrip('/')
    url = f'{base}/?trip={task.id}&t={token}'
    return {
        'taskId': task.id,
        'token': token,
        'url': url,
        'expiresAt': time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(expires)),
    }


def resolve_share(env, task_id, token):
    """Validasi token. Return (task, error)."""
    try:
        task_id = int(task_id)
    except (TypeError, ValueError):
        return None, 'trip tidak valid.'
    parts = str(token or '').split('.', 1)
    if len(parts) != 2:
        return None, 'Tautan struk tidak lengkap.'
    try:
        expires = int(parts[0])
    except (TypeError, ValueError):
        return None, 'Tautan struk tidak valid.'
    if expires < int(time.time()):
        return None, 'Tautan struk sudah kedaluwarsa. Minta struk baru dari aplikasi.'
    expected = _sign(env, task_id, expires)
    if not hmac.compare_digest(parts[1], expected):
        return None, 'Tautan struk tidak sah.'
    task = env['project.task'].sudo().browse(task_id).exists()
    if not task or (task.x_namlah_job_kind or '') not in ('ojek_lokal', 'kurir', 'jastip'):
        return None, 'Trip tidak ditemukan.'
    return task, None


def receipt_message(receipt, url=None):
    """Teks struk WhatsApp — data asli trip, bukan template umum."""
    rupiah = 'Rp {:,.0f}'.format(float(receipt.get('fare') or 0)).replace(',', '.')
    lines = [
        '🧾 *Struk Perjalanan Namlah*',
        f'No. Trip : #{receipt.get("taskId") or "-"}',
    ]
    if receipt.get('saleOrderName'):
        lines.append(f'SO       : {receipt["saleOrderName"]}')
    if receipt.get('invoiceName'):
        lines.append(f'Invoice  : {receipt["invoiceName"]} ({receipt.get("invoiceState") or "draft"})')
    lines += [
        f'Rute     : {receipt.get("pickup") or "Jemput"} → {receipt.get("dropoff") or "Tujuan"}',
        f'Jarak    : {(receipt.get("distanceMeters") or 0) / 1000:.1f} km · ±{(receipt.get("durationSeconds") or 0) // 60} menit',
        f'Tarif    : {rupiah}',
        f'Bayar    : {receipt.get("paymentLabel") or "COD / Tunai"}',
    ]
    driver = receipt.get('driver') or {}
    if driver.get('name'):
        vehicle = ' · '.join(x for x in (driver.get('vehicleType'), driver.get('vehiclePlate')) if x)
        lines.append(f'Driver   : {driver["name"]}' + (f' ({vehicle})' if vehicle else ''))
    if receipt.get('departedAt'):
        lines.append(f'Berangkat: {receipt["departedAt"]}')
    if receipt.get('arrivedAt'):
        lines.append(f'Tiba     : {receipt["arrivedAt"]}')
    if url:
        lines.append(f'Buka struk & pantau trip: {url}')
    lines.append('Terima kasih sudah menggunakan Namlah.')
    return '\n'.join(lines)


def send_trip_receipt(env, task, receipt=None, actor=None):
    """Kirim struk ke customer via WhatsApp Cloud + log/chatter. Best-effort."""
    try:
        from odoo.addons.namlah_whatsapp.services.whatsapp_sender import send_whatsapp
    except Exception as err:
        _logger.warning('namlah_whatsapp tidak tersedia untuk struk trip %s: %s', task.id, err)
        return []
    receipt = receipt or task._namlah_trip_receipt()
    customer = task._namlah_trip_customer()
    if not customer:
        _logger.warning('Trip %s tidak punya customer untuk kirim struk', task.id)
        return []
    url = make_share(env, task)['url']
    body = receipt_message(receipt, url)
    koloni = (task.x_namlah_koloni_code or '').strip() or None
    try:
        return send_whatsapp(
            env, customer, body,
            res_model='project.task', res_id=task.id, koloni_code=koloni)
    except Exception as err:
        _logger.warning('Gagal kirim struk trip %s via WhatsApp: %s', task.id, err)
        return []


class NamlahTransportShare(http.Controller):

    @namlah_route('/api/transport/share', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_share(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        try:
            task_id = int(body.get('taskId') or 0)
        except (TypeError, ValueError):
            task_id = 0
        if not task_id:
            return json_error(400, 'taskId wajib diisi.')
        env = service_env()
        task = env['project.task'].search(
            visible_task_domain(actor) + [('id', '=', task_id)], limit=1)
        if not task:
            return json_error(404, 'Trip tidak ditemukan atau bukan milik Anda.')
        ttl = body.get('expiresIn') or body.get('ttlSeconds') or DEFAULT_TTL
        share = make_share(env, task, ttl)
        share['receipt'] = task._namlah_trip_receipt()
        return json_ok(share)

    @namlah_route('/api/transport/share/resolve', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def transport_share_resolve(self, trip=None, t=None):
        if not trip:
            return json_error(400, 'trip wajib diisi.')
        env = service_env()
        token = t or request.httprequest.args.get('token')
        if token:
            task, error = resolve_share(env, trip, token)
            if error:
                return json_error(403, error)
        else:
            # Tanpa token: akses internal lewat sesi (riwayat/beranda aplikasi).
            if not getattr(request.session, 'uid', None):
                return json_error(401, 'Sesi tidak aktif. Login dulu.')
            actor = get_actor()
            if not actor:
                return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
            try:
                task_id = int(trip)
            except (TypeError, ValueError):
                return json_error(400, 'trip tidak valid.')
            task = env['project.task'].search(
                visible_task_domain(actor) + [('id', '=', task_id)], limit=1)
            if not task:
                return json_error(404, 'Trip tidak ditemukan atau bukan milik Anda.')
        receipt = task._namlah_trip_receipt()
        return json_ok({
            'taskId': task.id,
            'receipt': receipt,
            'share': make_share(env, task),
        })
