"""API Jastip Namlah — /api/jastip/*

Publik (GET):  config + daftar toko (bukan data sensitif).
Session (POST): order (butuh sesi actor) + upload foto struk oleh kurir.
"""
import base64
import logging
import re

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.exceptions import UserError, ValidationError
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    is_ratu_or_admin,
    json_error,
    json_ok,
    read_json_body,
    service_env,
)

_logger = logging.getLogger(__name__)

MAX_IMAGES = 4
MAX_IMAGE_BYTES = 3 * 1024 * 1024
# whitelist ketat: hanya JPEG/PNG/WebP asli (magic bytes dicek saat upload)
_DATA_URL_RE = re.compile(r'^data:image/(jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=\s]+)$', re.S)
_EXT_BY_MIME = {'jpeg': 'jpg', 'jpg': 'jpg', 'png': 'png', 'webp': 'webp'}
_MIME_BY_EXT = {'jpg': 'image/jpeg', 'png': 'image/png', 'webp': 'image/webp'}


def _parse_image_data_url(s):
    """Validasi data URL gambar secara ketat.

    Return (ext, raw_bytes) bila valid, None bila tidak. SVG sengaja TIDAK
    diizinkan (bisa menyimpan JS -> stored XSS saat operator membuka lampiran).
    """
    m = _DATA_URL_RE.match(str(s or '').strip())
    if not m:
        return None
    ext = _EXT_BY_MIME.get(m.group(1).lower())
    if not ext:
        return None
    try:
        raw = base64.b64decode(re.sub(r'\s', '', m.group(2)), validate=True)
    except Exception:
        return None
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        return None
    if ext == 'jpg' and not raw.startswith(b'\xff\xd8\xff'):
        return None
    if ext == 'png' and not raw.startswith(b'\x89PNG\r\n\x1a\n'):
        return None
    if ext == 'webp' and not (len(raw) > 12 and raw[:4] == b'RIFF' and raw[8:12] == b'WEBP'):
        return None
    return ext, raw


class NamlahJastipApi(http.Controller):

    # ------------------------------------------------------ GET /api/jastip/config
    @namlah_route('/api/jastip/config', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def jastip_config(self, **kwargs):
        env = service_env()
        cfg = env['x_namlah.jastip.config'].get_config()
        return json_ok(cfg.public_config())

    # ------------------------------------------------------ GET /api/jastip/stores
    @namlah_route('/api/jastip/stores', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def jastip_stores(self, koloni='', chain='', q='', **kwargs):
        env = service_env()
        stores = env['x_namlah.jastip.config'].list_stores(
            koloni=(koloni or '').strip(), chain=(chain or '').strip().lower(), q=(q or '').strip())
        return json_ok({'stores': stores, 'total': len(stores)})

    # ------------------------------------------------------ POST /api/jastip/order
    @namlah_route('/api/jastip/order', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def jastip_order(self, **kwargs):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke anggota koloni aktif. Login ulang.')
        body = read_json_body()
        env = service_env()
        try:
            payload = env['x_namlah.jastip.config'].create_order(actor, body)
        except UserError as exc:
            env.cr.rollback()
            return json_error(403, str(exc))
        except (ValidationError, ValueError) as exc:
            env.cr.rollback()
            return json_error(400, str(exc))
        except Exception:
            env.cr.rollback()
            _logger.exception('jastip order gagal')
            return json_error(500, 'Gagal membuat order jastip. Coba lagi; jika berulang hubungi Institute.')
        return json_ok(payload)

    # --------------------------------------------- POST /api/jastip/jobs/<id>/receipt
    @namlah_route('/api/jastip/jobs/<int:task_id>/receipt', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def jastip_receipt(self, task_id, **kwargs):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke anggota koloni aktif.')
        body = read_json_body()

        images = body.get('images') or []
        if not isinstance(images, list):
            images = []
        cleaned = []
        for img in images[:MAX_IMAGES * 2]:  # jangan proses input raksasa
            parsed = _parse_image_data_url(img)
            if parsed:
                cleaned.append(parsed)
            if len(cleaned) >= MAX_IMAGES:
                break
        if not cleaned:
            return json_error(400, 'Minimal 1 foto valid (JPEG/PNG/WebP, masing-masing < 3MB).')

        env = service_env()
        task = env['project.task'].search([('id', '=', task_id)], limit=1)
        if not task:
            return json_error(404, 'Tugas tidak ditemukan.')
        if (task.x_namlah_job_kind or '') != 'jastip':
            return json_error(400, 'Ini bukan tugas jastip.')

        role = (actor.get('roleCode') or '').lower()
        privileged = _privileged_actor(env, actor)
        if not privileged:
            roles = _actor_roles(env, actor)
            if role != 'kurir' and 'kurir' not in roles:
                return json_error(403, 'Hanya kurir dengan membership aktif yang boleh mengunggah bukti.')
            # ADR-002 §11.1: scope koloni dari employee/department + membership
            # aktif, bukan dari company dan bukan mirror partner saja.
            codes = _actor_koloni_codes(env, actor)
            if not codes or (task.x_namlah_koloni_code or '') not in codes:
                return json_error(403, 'Tugas bukan milik koloni aktif Anda.')
            if actor['uid'] not in task.user_ids.ids:
                return json_error(403, 'Tugas ini belum Anda terima (Ambil dulu).')

        created = 0
        for idx, (ext, raw) in enumerate(cleaned):
            env['ir.attachment'].sudo().create({
                'name': f'receipt-jastip-{task.id}-{idx}.{ext}',
                'datas': base64.b64encode(raw).decode('ascii'),
                'res_model': 'project.task',
                'res_id': task.id,
                'mimetype': _MIME_BY_EXT[ext],
            })
            created += 1
        task.namlah_submit_proof('submitted', mobile_status='proof_submitted')
        task.message_post(body=f'Kurir mengunggah {created} foto struk via aplikasi.',
                          subtype_xmlid='mail.mt_note')
        return json_ok({'created': created, 'taskId': task.id})


# Import di akhir sengaja menjaga nomor baris dekorator route tetap stabil
# (baseline scripts/api_route_inventory.json).
from odoo.addons.namlah_jastip.models.jastip_config import (  # noqa: E402
    _actor_koloni_codes, _actor_roles, _privileged_actor,
)
