"""/api/kurasi* — antrean kurasi produk/jasa untuk Ratu koloni.

Kontrak dipakai aplikasi Namlah (kartu Ratu):
- GET  /api/kurasi/queue                      daftar usulan pending untuk koloni aktor
- POST /api/kurasi/<submission_id>/approve    terbitkan master (task Kurasi -> Terbit)
- POST /api/kurasi/<submission_id>/reject     tolak usulan; body {"reason": "..."}

Semua endpoint wajib role ratu/admin dan koloni aktor = koloni usulan.
"""

import logging

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route

from .helpers import get_actor, is_ratu_or_admin, is_admin, json_error, json_ok, koloni_or_admin, read_json_body, service_env
from .umkm import _sub_image

_logger = logging.getLogger(__name__)

_RATU_ROLES = ('ratu', 'admin')


def _kurasi_actor():
    actor = get_actor()
    if not actor:
        return None, json_error(403, 'Sesi tidak terhubung ke koloni.')
    role = (actor.get('roleCode') or '').strip().lower()
    if role not in _RATU_ROLES:
        return None, json_error(403, 'Khusus Ratu/Admin koloni.')
    return actor, None


def _submission_payload(env, sub):
    return {
        'submissionId': sub.id,
        'taskId': sub.x_task_id.id if sub.x_task_id else None,
        'name': sub.x_name or '',
        'sku': sub.x_sku or '',
        'price': sub.x_price or 0.0,
        'uom': sub.x_uom or 'PCS',
        'kind': sub.x_kind or '',
        'category': sub.x_category or '',
        'notes': sub.x_notes or '',
        'submittedBy': (sub.x_submitted_by_partner_id.name if sub.x_submitted_by_partner_id else ''),
        'koloniCode': sub.x_koloni_code or '',
        'createdAt': sub.create_date.strftime('%Y-%m-%d %H:%M:%S') if sub.create_date else '',
        'image': _sub_image(sub),
    }


class NamlahKurasi(http.Controller):

    @namlah_route('/api/kurasi/queue', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def queue(self):
        actor, err = _kurasi_actor()
        if err:
            return err
        env = service_env()
        subs = env['x_namlah.product.submission'].search([
            *koloni_or_admin(actor),
            ('x_status', '=', 'pending'),
        ], limit=100, order='id desc')
        items = [_submission_payload(env, s) for s in subs]
        return json_ok({'count': len(items), 'items': items})

    @namlah_route('/api/kurasi/<int:submission_id>/approve', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def approve(self, submission_id):
        actor, err = _kurasi_actor()
        if err:
            return err
        env = service_env()
        sub = env['x_namlah.product.submission'].search([
            ('id', '=', submission_id),
            *koloni_or_admin(actor),
        ], limit=1)
        if not sub:
            return json_error(404, 'Usulan tidak ditemukan di koloni Anda.')
        if sub.x_status == 'published':
            return json_ok({'submissionId': sub.id, 'status': 'published', 'idempotent': True})
        task = sub.x_task_id
        if not task:
            return json_error(409, 'Task kurasi belum dibuat untuk usulan ini.')
        task.sudo().action_terbitkan_master()
        sub.invalidate_recordset()
        return json_ok({
            'submissionId': sub.id,
            'productId': sub.x_product_id.id if sub.x_product_id else None,
            'status': 'published',
        })

    @namlah_route('/api/kurasi/<int:submission_id>/reject', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def reject(self, submission_id):
        actor, err = _kurasi_actor()
        if err:
            return err
        body = read_json_body()
        reason = str(body.get('reason') or '').strip()[:255] or 'Ditolak oleh ratu'
        env = service_env()
        sub = env['x_namlah.product.submission'].search([
            ('id', '=', submission_id),
            *koloni_or_admin(actor),
        ], limit=1)
        if not sub:
            return json_error(404, 'Usulan tidak ditemukan di koloni Anda.')
        if sub.x_status == 'rejected':
            return json_ok({'submissionId': sub.id, 'status': 'rejected', 'idempotent': True})
        sub.write({'x_rejection_reason': reason})
        task = sub.x_task_id
        if not task:
            return json_error(409, 'Task kurasi belum dibuat untuk usulan ini.')
        task.sudo().action_tolak_submission()
        return json_ok({'submissionId': sub.id, 'status': 'rejected', 'reason': reason})
