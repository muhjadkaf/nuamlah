"""API JSON IoT/CCTV Namlah — dipakai menu **CCTV Kios** di web app.

Kontrak (semua lewat session Odoo, bukan body):

- GET  /api/iot/sites                       daftar kios yang boleh dilihat actor
- GET  /api/iot/sites/<id>/cameras          kamera di kios (tanpa kredensial)
- GET  /api/iot/cameras/<id>/snapshot       JPEG snapshot (no-store)
- POST/PATCH/DELETE /api/iot/sites/...      kelola kios (internal)
- POST/PATCH/DELETE /api/iot/cameras/...    kelola kamera (internal)
- POST /api/iot/cameras/<id>/status|heartbeat|snapshot/upload  (internal)

Endpoint sengaja tidak di-host-gate ke `iot.lokal.or.id` karena web app
dilayani dari `namlah.lokal.or.id`. Halaman website lama (/iot) tetap
host-gated seperti sebelumnya.

Keamanan: `x_username` / `x_password` TIDAK pernah dikirim. `x_stream_url`
hanya dikembalikan bila merupakan URL proxy HTTPS di host IoT (bukan RTSP
langsung yang memuat kredensial kamera).
"""
import base64
import binascii
import logging
import re
from urllib.parse import urlparse

from odoo import fields, http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import Response, request

from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    is_ratu_or_admin,
    json_error,
    json_ok,
    read_json_body,
    service_env,
)

_logger = logging.getLogger(__name__)

_STREAM_HOSTS = frozenset({'iot.lokal.or.id'})
_SENSITIVE_QUERY = ('pass', 'pwd', 'secret', 'token', 'auth', 'credential')
_STATUS_LABEL = {
    'online': 'Online',
    'offline': 'Offline',
    'maintenance': 'Maintenance',
}


def _as_int(value, default=0, low=0, high=100):
    try:
        number = int(value or default)
    except (TypeError, ValueError):
        number = default
    return min(high, max(low, number))


def _actor():
    actor = get_actor()
    if not actor:
        return None, json_error(401, 'Silakan login dulu untuk membuka CCTV Kios.')
    return actor, None


_MAX_SNAPSHOT_BYTES = 5 * 1024 * 1024
_STREAM_TYPES = frozenset({'hls', 'mjpeg', 'webrtc', 'iframe'})
_CAMERA_STATUSES = frozenset({'online', 'offline', 'maintenance'})


def _is_internal(actor):
    if is_ratu_or_admin(actor):
        return True
    try:
        user = request.env['res.users'].sudo().browse(actor['uid'])
        return bool(user.exists() and user.has_group('base.group_user'))
    except Exception:
        return False


def _manage_actor():
    """Gate manual untuk semua endpoint kelola IoT/CCTV."""
    actor = get_actor()
    if not actor:
        return None, json_error(401, 'Silakan login dulu untuk mengelola CCTV.')
    if not _is_internal(actor):
        return None, json_error(403, 'Hanya ratu/admin atau user internal yang boleh mengelola CCTV.')
    return actor, None


def _text(value):
    if value is None:
        return ''
    return str(value).strip()


def _decode_snapshot(value):
    """Decode base64 (boleh data URL) → base64 siap simpan; (None, error) bila invalid."""
    if value is None or value is False or value == '':
        return None, None
    if isinstance(value, str):
        text = value.strip()
        if text.lower().startswith('data:') and ',' in text:
            text = text.split(',', 1)[1]
        text = re.sub(r'\s', '', text)
        if not text:
            return None, None
        if len(text) > ((_MAX_SNAPSHOT_BYTES + 2) // 3) * 4 + 64:
            return None, 'Snapshot terlalu besar.'
        try:
            raw = base64.b64decode(text, validate=True)
        except (ValueError, binascii.Error):
            return None, 'Data base64 snapshot tidak valid.'
    elif isinstance(value, (bytes, bytearray, memoryview)):
        raw = bytes(value)
    else:
        return None, 'Data base64 snapshot tidak valid.'
    if not raw:
        return None, None
    if len(raw) > _MAX_SNAPSHOT_BYTES:
        return None, 'Ukuran snapshot maksimal 5 MB.'
    return base64.b64encode(raw).decode('ascii'), None


def _site_write_vals(body, creating=False):
    vals = {}
    if creating or 'name' in body:
        name = _text(body.get('name'))
        if not name:
            return None, 'Nama kios wajib diisi.'
        vals['name'] = name
    for key, field in (
        ('koloniCode', 'x_koloni_code'),
        ('address', 'x_address'),
        ('note', 'x_note'),
    ):
        if key in body:
            vals[field] = _text(body.get(key))
    if 'sequence' in body:
        vals['sequence'] = _as_int(body.get('sequence'), 10, 0, 1000000)
    if 'active' in body:
        vals['active'] = bool(body.get('active'))
    return vals, None


def _camera_write_vals(body, creating=False):
    vals = {}
    if creating or 'name' in body:
        name = _text(body.get('name'))
        if not name:
            return None, 'Nama kamera wajib diisi.'
        vals['name'] = name
    if creating or 'streamUrl' in body:
        stream_url = _text(body.get('streamUrl'))
        if not stream_url:
            return None, 'Stream URL wajib diisi.'
        vals['x_stream_url'] = stream_url
    if creating or 'streamType' in body:
        stream_type = (_text(body.get('streamType')) or 'hls').lower()
        if stream_type not in _STREAM_TYPES:
            return None, 'Tipe stream tidak dikenali.'
        vals['x_stream_type'] = stream_type
    if creating or 'status' in body:
        status = (_text(body.get('status')) or 'offline').lower()
        if status not in _CAMERA_STATUSES:
            return None, 'Status kamera tidak dikenali.'
        vals['x_status'] = status
    for key, field in (
        ('note', 'x_note'),
        ('username', 'x_username'),
        ('password', 'x_password'),
    ):
        if key in body:
            vals[field] = _text(body.get(key))
    if 'sequence' in body:
        vals['sequence'] = _as_int(body.get('sequence'), 10, 0, 1000000)
    for key in ('snapshotBase64', 'imageBase64'):
        if key in body:
            encoded, err = _decode_snapshot(body.get(key))
            if err:
                return None, f'{key}: {err}'
            if encoded:
                vals['x_snapshot'] = encoded
                vals['x_snapshot_at'] = fields.Datetime.now()
    return vals, None


def _koloni_of(env, actor):
    """Koloni actor: pakai field partner, fallback membership aktif (sama seperti /iot)."""
    code = (actor.get('koloniCode') or '').strip()
    if not code:
        row = env['x_namlah.membership'].sudo().search([
            ('x_user_id', '=', actor['uid']),
            ('x_status', '=', 'active'),
        ], limit=1, order='id desc')
        if row:
            code = (row.x_koloni_code or '').strip()
    return code


def _site_visible(site, internal, koloni):
    if internal:
        return True
    site_koloni = (site.x_koloni_code or '').strip()
    return not site_koloni or site_koloni == koloni


def _safe_stream_url(raw):
    """URL proxy IoT boleh dikirim; URL RTSP/berkredensial tidak pernah."""
    value = (raw or '').strip()
    if not value:
        return ''
    if value.startswith('//'):
        return ''
    if value.startswith('/'):
        return 'https://iot.lokal.or.id' + value if value.startswith('/cam/') else ''
    try:
        parsed = urlparse(value)
    except Exception:
        return ''
    if parsed.scheme != 'https' or parsed.username or parsed.password:
        return ''
    if (parsed.hostname or '').lower() not in _STREAM_HOSTS:
        return ''
    query = (parsed.query or '').lower()
    if any(word in query for word in _SENSITIVE_QUERY):
        return ''
    return value


def _site_dict(site):
    cams = site.camera_ids.filtered('active')
    return {
        'id': site.id,
        'name': site.name or '',
        'koloniCode': site.x_koloni_code or '',
        'address': site.x_address or '',
        'cameraCount': len(cams),
        'onlineCount': len(cams.filtered(lambda c: c.x_status == 'online')),
    }


def _camera_dict(cam):
    stream = _safe_stream_url(cam.x_stream_url)
    return {
        'id': cam.id,
        'siteId': cam.site_id.id,
        'name': cam.name or '',
        'streamType': cam.x_stream_type or 'hls',
        'streamUrl': stream,
        'canStream': bool(stream),
        'status': cam.x_status or 'offline',
        'statusLabel': _STATUS_LABEL.get(cam.x_status, cam.x_status or 'Offline'),
        'lastSeen': cam.x_last_seen.strftime('%Y-%m-%d %H:%M') if cam.x_last_seen else '',
        'note': cam.x_note or '',
        'hasSnapshot': bool(cam.x_snapshot),
        'snapshotUrl': f'/api/iot/cameras/{cam.id}/snapshot' if cam.x_snapshot else '',
    }


def _snapshot_bytes(value):
    """Binary attachment di Odoo 20 → bytes; kompatibel dengan base64 lama."""
    if not value:
        return None
    content = getattr(value, 'content', None)
    if content is not None:
        return content
    try:
        return base64.b64decode(value)
    except Exception:
        return value if isinstance(value, bytes) else None


class NamlahIotApi(http.Controller):

    @namlah_route('/api/iot/sites', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_sites(self):
        actor, err = _actor()
        if err:
            return err
        env = service_env()
        internal = _is_internal(actor)
        koloni = _koloni_of(env, actor)
        q = (request.httprequest.args.get('q') or '').strip()
        limit = _as_int(request.httprequest.args.get('limit'), 50, 1, 100)
        offset = _as_int(request.httprequest.args.get('offset'), 0, 0, 1000000)
        domain = [('active', '=', True)]
        if q:
            domain += ['|', ('name', 'ilike', q), ('x_address', 'ilike', q)]
        sites = env['x_namlah.cctv.site'].sudo().search(domain, order='sequence, name')
        rows = [_site_dict(s) for s in sites if _site_visible(s, internal, koloni)]
        return json_ok({
            'sites': rows[offset:offset + limit],
            'total': len(rows),
            'offset': offset,
            'limit': limit,
            'scope': 'all' if internal else koloni,
            'canManage': internal,
        })

    @namlah_route('/api/iot/sites/<int:site_id>/cameras', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_cameras(self, site_id):
        actor, err = _actor()
        if err:
            return err
        env = service_env()
        site = env['x_namlah.cctv.site'].sudo().browse(site_id)
        if not site.exists() or not site.active:
            return json_error(404, 'Kios tidak ditemukan.')
        internal = _is_internal(actor)
        if not _site_visible(site, internal, _koloni_of(env, actor)):
            return json_error(403, 'Anda tidak memiliki akses ke kios ini.')
        limit = _as_int(request.httprequest.args.get('limit'), 100, 1, 200)
        cameras = site.camera_ids.filtered('active').sorted(lambda c: (c.sequence, c.id))
        rows = [_camera_dict(c) for c in cameras]
        return json_ok({
            'site': _site_dict(site),
            'cameras': rows[:limit],
            'total': len(rows),
            'canManage': internal,
        })

    @namlah_route('/api/iot/cameras/<int:camera_id>/snapshot', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_snapshot(self, camera_id):
        actor, err = _actor()
        if err:
            return err
        env = service_env()
        cam = env['x_namlah.cctv.camera'].sudo().browse(camera_id)
        if not cam.exists() or not cam.active:
            return request.not_found()
        if not _site_visible(cam.site_id, _is_internal(actor), _koloni_of(env, actor)):
            return json_error(403, 'Anda tidak memiliki akses ke kamera ini.')
        body = _snapshot_bytes(cam.x_snapshot)
        if body is None:
            return request.not_found()
        return Response(body, status=200, mimetype='image/jpeg', headers={
            'Cache-Control': 'no-store, max-age=0',
            'X-Content-Type-Options': 'nosniff',
        })

    # ------------------------------------------------ manage: kios (internal)

    @namlah_route('/api/iot/sites', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_site_create(self):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        vals, err = _site_write_vals(body, creating=True)
        if err:
            return json_error(400, err)
        site = service_env()['x_namlah.cctv.site'].sudo().create(vals)
        return json_ok({'id': site.id})

    @namlah_route('/api/iot/sites/<int:site_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_site_update(self, site_id):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        site = service_env()['x_namlah.cctv.site'].sudo().browse(site_id)
        if not site.exists():
            return json_error(404, 'Kios tidak ditemukan.')
        vals, err = _site_write_vals(body)
        if err:
            return json_error(400, err)
        if vals:
            site.write(vals)
        return json_ok({})

    @namlah_route('/api/iot/sites/<int:site_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_site_archive(self, site_id):
        _, err = _manage_actor()
        if err:
            return err
        site = service_env()['x_namlah.cctv.site'].sudo().browse(site_id)
        if not site.exists():
            return json_error(404, 'Kios tidak ditemukan.')
        site.camera_ids.write({'active': False})
        site.write({'active': False})
        return json_ok({})

    # --------------------------------------------- manage: kamera (internal)

    @namlah_route('/api/iot/sites/<int:site_id>/cameras', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_camera_create(self, site_id):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        env = service_env()
        site = env['x_namlah.cctv.site'].sudo().browse(site_id)
        if not site.exists() or not site.active:
            return json_error(404, 'Kios tidak ditemukan.')
        vals, err = _camera_write_vals(body, creating=True)
        if err:
            return json_error(400, err)
        vals['site_id'] = site.id
        cam = env['x_namlah.cctv.camera'].sudo().create(vals)
        return json_ok({'id': cam.id})

    @namlah_route('/api/iot/cameras', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_camera_create_with_site_id(self):
        """Alias untuk klien yang mengirim `siteId` di body."""
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        site_id = _as_int(body.get('siteId'), 0, 0, 1000000)
        if not site_id:
            return json_error(400, 'siteId wajib diisi.')
        return self.iot_camera_create(site_id)

    @namlah_route('/api/iot/cameras/<int:camera_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_camera_update(self, camera_id):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        cam = service_env()['x_namlah.cctv.camera'].sudo().browse(camera_id)
        if not cam.exists():
            return json_error(404, 'Kamera tidak ditemukan.')
        vals, err = _camera_write_vals(body)
        if err:
            return json_error(400, err)
        if vals:
            cam.write(vals)
        return json_ok({})

    @namlah_route('/api/iot/cameras/<int:camera_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_camera_archive(self, camera_id):
        _, err = _manage_actor()
        if err:
            return err
        cam = service_env()['x_namlah.cctv.camera'].sudo().browse(camera_id)
        if not cam.exists():
            return json_error(404, 'Kamera tidak ditemukan.')
        cam.write({'active': False})
        return json_ok({})

    @namlah_route('/api/iot/cameras/<int:camera_id>/status', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_camera_status(self, camera_id):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        status = (_text(body.get('status')) or '').lower()
        if status not in _CAMERA_STATUSES:
            return json_error(400, 'Status harus online|offline|maintenance.')
        cam = service_env()['x_namlah.cctv.camera'].sudo().browse(camera_id)
        if not cam.exists() or not cam.active:
            return json_error(404, 'Kamera tidak ditemukan.')
        getattr(cam, {
            'online': 'action_mark_online',
            'offline': 'action_mark_offline',
            'maintenance': 'action_mark_maintenance',
        }[status])()
        return json_ok({'status': status})

    @namlah_route('/api/iot/cameras/<int:camera_id>/heartbeat', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_camera_heartbeat(self, camera_id):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        cam = service_env()['x_namlah.cctv.camera'].sudo().browse(camera_id)
        if not cam.exists() or not cam.active:
            return json_error(404, 'Kamera tidak ditemukan.')
        vals = {}
        raw = body.get('snapshotBase64', body.get('imageBase64'))
        if raw not in (None, False, ''):
            encoded, err = _decode_snapshot(raw)
            if err:
                return json_error(400, err)
            if encoded:
                vals['x_snapshot'] = encoded
                vals['x_snapshot_at'] = fields.Datetime.now()
        cam.action_mark_online()  # set x_status=online + x_last_seen=now
        if vals:
            cam.write(vals)
        return json_ok({})

    @namlah_route('/api/iot/cameras/<int:camera_id>/snapshot/upload', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def iot_snapshot_upload(self, camera_id):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        encoded, err = _decode_snapshot(body.get('imageBase64'))
        if err:
            return json_error(400, err)
        if not encoded:
            return json_error(400, 'imageBase64 wajib diisi.')
        cam = service_env()['x_namlah.cctv.camera'].sudo().browse(camera_id)
        if not cam.exists() or not cam.active:
            return json_error(404, 'Kamera tidak ditemukan.')
        cam.write({'x_snapshot': encoded, 'x_snapshot_at': fields.Datetime.now()})
        return json_ok({})
