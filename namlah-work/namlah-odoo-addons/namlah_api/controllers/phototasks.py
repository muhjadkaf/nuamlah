"""Tugas foto Surveyor/Ratu — kontrak sama dengan Next (`lib/odooBridge/photoTask.ts`)."""
import base64
import logging

from odoo import fields, http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    get_actor, has_active_role, is_ratu_or_admin, json_error, json_ok,
    koloni_or_admin, read_json_body, service_env,
)

_logger = logging.getLogger(__name__)
PHOTO_TASK_TEMPLATE = 'product_photo_survey'
MAX_TASK_PHOTOS = 5

_IMAGE_READ_FIELDS = [
    'id', 'x_product_id', 'x_submission_id', 'x_task_id', 'x_image_1920', 'x_koloni_code',
    'x_source', 'x_uploaded_by_partner_id', 'x_status', 'x_rejection_reason',
    'x_approved_by_partner_id', 'x_sequence', 'x_is_main', 'create_date',
]


def _task_to_row(task):
    images = _list_task_images(task.id)
    return {
        'id': task.id,
        'name': task.name or '',
        'kind': (task.x_namlah_photo_kind or 'existing'),
        'productId': task.x_namlah_product_id.id if task.x_namlah_product_id else None,
        'productName': task.x_namlah_product_name or '',
        'barcode': task.x_namlah_barcode or '',
        'category': task.x_namlah_category or '',
        'price': task.x_namlah_price or 0.0,
        'uom': task.x_namlah_uom or 'Unit',
        'notes': task.x_namlah_photo_notes or '',
        'storePartnerId': task.x_namlah_store_partner_id.id if task.x_namlah_store_partner_id else None,
        'storeName': task.x_namlah_store_partner_id.name if task.x_namlah_store_partner_id else '',
        'koloniCode': task.x_namlah_koloni_code or '',
        'surveyorPartnerId': task.x_namlah_surveyor_partner_id.id if task.x_namlah_surveyor_partner_id else None,
        'surveyorSemutId': task.x_namlah_surveyor_semut_id or '',
        'surveyorName': task.x_namlah_surveyor_partner_id.name if task.x_namlah_surveyor_partner_id else '',
        'proofStatus': task.x_namlah_proof_status or '',
        'mobileStatus': task.x_namlah_mobile_status or '',
        'deadline': task.date_deadline.strftime('%Y-%m-%d') if task.date_deadline else None,
        'createdAt': task.create_date.strftime('%Y-%m-%d %H:%M:%S') if task.create_date else '',
        'images': images,
    }


def _to_base64(value):
    if not value:
        return None
    raw = getattr(value, 'content', value)
    if isinstance(raw, memoryview):
        raw = raw.tobytes()
    try:
        return base64.b64encode(raw).decode('ascii')
    except Exception:
        return None


def _image_to_row(img):
    image_b64 = _to_base64(img.x_image_1920)
    return {
        'id': img.id,
        'productId': img.x_product_id.id if img.x_product_id else None,
        'submissionId': img.x_submission_id.id if img.x_submission_id else None,
        'taskId': img.x_task_id.id if img.x_task_id else None,
        'image': f'data:image/jpeg;base64,{image_b64}' if image_b64 else None,
        'koloniCode': img.x_koloni_code or '',
        'source': img.x_source or 'manual',
        'uploadedByPartnerId': img.x_uploaded_by_partner_id.id if img.x_uploaded_by_partner_id else None,
        'uploadedByName': img.x_uploaded_by_partner_id.name if img.x_uploaded_by_partner_id else '',
        'status': img.x_status or 'pending',
        'rejectionReason': img.x_rejection_reason or '',
        'approvedByPartnerId': img.x_approved_by_partner_id.id if img.x_approved_by_partner_id else None,
        'approvedByName': img.x_approved_by_partner_id.name if img.x_approved_by_partner_id else '',
        'sequence': img.x_sequence or 0,
        'isMain': bool(img.x_is_main),
        'createdAt': img.create_date.strftime('%Y-%m-%d %H:%M:%S') if img.create_date else '',
    }


def _list_task_images(task_id):
    env = service_env()
    images = env['x_namlah.product.image'].search([('x_task_id', '=', task_id)], limit=60, order='id asc')
    return [_image_to_row(img) for img in images]


def _koloni_project(koloni_code):
    env = service_env()
    return env['project.project'].search([('x_namlah_koloni_code', '=', koloni_code)], limit=1, order='id asc')


def _first_stage(project_id):
    env = service_env()
    stage = env['project.task.type'].search([('project_ids', 'in', [project_id])], limit=1, order='sequence asc')
    return stage


def _dm(from_partner_id, from_semut, to_partner_id, to_semut, koloni_code, body):
    try:
        service_env()['x_namlah.chat.message'].create({
            'x_from_partner_id': from_partner_id,
            'x_to_partner_id': to_partner_id,
            'x_from_semut_id': from_semut,
            'x_to_semut_id': to_semut or False,
            'x_body': (body or '')[:900],
            'x_koloni_code': koloni_code,
        })
    except Exception:
        _logger.warning('DM tugas foto gagal (non-fatal)', exc_info=True)


class NamlahPhotoTasks(http.Controller):
    # ------------------------------------------------- Ratu list
    @namlah_route('/api/ratu/photo-tasks', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def ratu_list(self, status=None):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu Semut / admin yang boleh membuka antrean tugas foto.')
        status = (status or request.httprequest.args.get('status') or '').strip().lower()

        domain = [
            ('x_namlah_template_code', '=', PHOTO_TASK_TEMPLATE),
            *koloni_or_admin(actor, 'x_namlah_koloni_code'),
        ]
        if status:
            domain.append(('x_namlah_proof_status', '=', status))
        env = service_env()
        tasks = env['project.task'].search(domain, limit=60, order='id desc')
        return json_ok({'koloniCode': actor['koloniCode'], 'tasks': [_task_to_row(t) for t in tasks]})

    # ------------------------------------------------- Ratu create
    @namlah_route('/api/ratu/photo-tasks', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def ratu_create(self):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu Semut / admin yang boleh membuat tugas foto.')
        body = read_json_body()
        kind = (str(body.get('kind') or 'existing').strip().lower())
        if kind not in ('existing', 'new'):
            kind = 'existing'
        try:
            surveyor_partner_id = int(body.get('surveyorPartnerId') or 0)
        except (TypeError, ValueError):
            surveyor_partner_id = 0
        if surveyor_partner_id <= 0:
            return json_error(400, 'Pilih surveyor tujuan.')
        try:
            store_partner_id = int(body.get('storePartnerId') or 0)
        except (TypeError, ValueError):
            store_partner_id = 0
        try:
            product_id = int(body.get('productId') or 0)
        except (TypeError, ValueError):
            product_id = 0
        try:
            price = float(body.get('price') or 0)
        except (TypeError, ValueError):
            price = 0.0
        if price < 0:
            price = 0.0

        env = service_env()
        koloni = _koloni_project(actor['koloniCode'])
        if not koloni:
            return json_error(500, 'Project koloni belum ditemukan — hubungi admin Odoo.')
        stage = _first_stage(koloni.id)

        # Surveyor harus di koloni yang sama
        surveyor = env['res.partner'].search([('id', '=', surveyor_partner_id)], limit=1)
        if not surveyor:
            return json_error(400, 'Surveyor tidak ditemukan.')
        if (surveyor.x_namlah_koloni_code or '') != actor['koloniCode']:
            return json_error(400, 'Surveyor bukan anggota koloni ini.')

        product_name = str(body.get('productName') or '').strip()
        barcode = str(body.get('barcode') or '').strip()
        category = str(body.get('category') or '').strip()
        uom = (str(body.get('uom') or 'Unit').strip() or 'Unit')
        notes = str(body.get('notes') or '').strip()[:900]

        if kind == 'existing':
            if product_id <= 0:
                return json_error(400, 'Pilih produk yang akan difoto.')
            product = env['product.product'].search([('id', '=', product_id)], limit=1)
            if not product:
                return json_error(400, 'Produk tidak ditemukan.')
            if not product_name:
                product_name = product.name or ''
            if not barcode:
                barcode = product.barcode or product.default_code or ''
            if not category:
                category = product.categ_id.name or ''
            if not uom or uom == 'Unit':
                uom = (product.uom_id.name if product.uom_id else 'Unit')
            if not price:
                price = float(product.list_price or 0.0)
        else:
            if len(product_name) < 2:
                return json_error(400, 'Nama produk wajib diisi.')

        surveyor_semut = str(body.get('surveyorSemutId') or '').strip() or (surveyor.x_namlah_semut_id or '')
        surveyor_name = str(body.get('surveyorName') or '').strip() or (surveyor.name or '')
        task = env['project.task'].namlah_create_mission({
            'name': f'Foto produk: {product_name}'[:200],
            'project_id': koloni.id,
            **({'stage_id': stage.id} if stage else {}),
            'x_namlah_semut_id': actor['semutId'],
            'x_namlah_actor_partner_id': actor['partnerId'],
            'x_namlah_role_code': 'surveyor',
            'x_namlah_koloni_code': actor['koloniCode'],
            'x_namlah_source_app': 'namlah-superapp',
            'x_namlah_template_code': PHOTO_TASK_TEMPLATE,
            'x_namlah_mobile_status': 'pending',
            'x_namlah_proof_status': 'pending',
            'x_namlah_product_id': product_id if (kind == 'existing' and product_id > 0) else False,
            'x_namlah_photo_kind': kind,
            'x_namlah_surveyor_partner_id': surveyor_partner_id,
            'x_namlah_surveyor_semut_id': surveyor_semut,
            'x_namlah_store_partner_id': store_partner_id if store_partner_id > 0 else False,
            'x_namlah_product_name': product_name,
            'x_namlah_barcode': barcode,
            'x_namlah_category': category,
            'x_namlah_price': price,
            'x_namlah_uom': uom,
            'x_namlah_photo_notes': notes,
        })
        _dm(actor['partnerId'], actor['semutId'], surveyor_partner_id, surveyor_semut, actor['koloniCode'],
            f'Tugas foto baru: "{product_name}". Cek tab Survey → Tugas Foto. Ratu: {actor["semutId"]}.')
        return json_ok({'id': task.id})

    # ------------------------------------------------- Surveyor list
    @namlah_route('/api/survey/photo-tasks', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def surveyor_list(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not has_active_role(actor, ['surveyor']):
            return json_error(403, 'Tab ini khusus role surveyor.')
        env = service_env()
        tasks = env['project.task'].search([
            ('x_namlah_template_code', '=', PHOTO_TASK_TEMPLATE),
            ('x_namlah_koloni_code', '=', actor['koloniCode']),
            ('x_namlah_surveyor_partner_id', '=', actor['partnerId']),
        ], limit=60, order='id desc')
        return json_ok({'tasks': [_task_to_row(t) for t in tasks]})

    # ------------------------------------------------- Surveyor submit photos
    @namlah_route('/api/survey/photo-tasks/<int:task_id>/photos', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def surveyor_submit(self, task_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not has_active_role(actor, ['surveyor']):
            return json_error(403, 'Tab ini khusus role surveyor.')

        body = read_json_body()
        images = body.get('images') or []
        if not isinstance(images, list):
            images = []
        MAX = 4_200_000
        cleaned = [str(item) for item in images if item and str(item).startswith('data:image/')]
        cleaned = [c for c in cleaned if len(c) <= MAX][:MAX_TASK_PHOTOS]
        if not cleaned:
            return json_error(400, 'Minimal 1 foto valid (JPEG/PNG/WebP <3MB).')

        env = service_env()
        task = env['project.task'].search([('id', '=', task_id)], limit=1)
        if not task:
            return json_error(404, 'Tugas tidak ditemukan.')
        if (task.x_namlah_koloni_code or '') != actor['koloniCode']:
            return json_error(403, 'Tugas bukan milik koloni ini.')
        if (task.x_namlah_template_code or '') != PHOTO_TASK_TEMPLATE:
            return json_error(400, 'Ini bukan tugas foto.')
        assignee_id = task.x_namlah_surveyor_partner_id.id if task.x_namlah_surveyor_partner_id else 0
        if assignee_id != actor['partnerId']:
            return json_error(403, 'Tugas ini ditugaskan ke surveyor lain.')
        if (task.x_namlah_proof_status or '') == 'approved':
            return json_error(400, 'Tugas sudah disetujui — foto tidak bisa diubah lagi.')

        kind = task.x_namlah_photo_kind or 'existing'
        product_id = task.x_namlah_product_id.id if task.x_namlah_product_id else None
        created = 0
        for seq, img_b64 in enumerate(cleaned):
            raw = img_b64.split(',', 1)[1] if ',' in img_b64 else img_b64
            env['x_namlah.product.image'].create({
                'x_product_id': product_id if (kind == 'existing' and product_id) else False,
                'x_task_id': task.id,
                'x_image_1920': raw,
                'x_koloni_code': actor['koloniCode'],
                'x_source': 'survey_task',
                'x_uploaded_by_partner_id': actor['partnerId'],
                'x_status': 'pending',
                'x_sequence': seq,
            })
            created += 1
        task.namlah_submit_proof('submitted', actor=actor, mobile_status='submitted')
        return json_ok({'created': created})

    # ------------------------------------------------- Ratu decide (approve/reject)
    @namlah_route('/api/ratu/photo-tasks/<int:task_id>/decide', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def ratu_decide(self, task_id):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu Semut / admin yang bisa memutuskan tugas foto.')

        body = read_json_body()
        action = str(body.get('action') or '').strip().lower()
        reason = str(body.get('reason') or '').strip()
        if action not in ('approve', 'reject'):
            return json_error(400, 'Action harus approve atau reject.')

        env = service_env()
        task = env['project.task'].search([('id', '=', task_id)], limit=1)
        if not task:
            return json_error(404, 'Tugas tidak ditemukan.')
        if (task.x_namlah_koloni_code or '') != actor['koloniCode']:
            return json_error(403, 'Tugas bukan milik koloni ini.')
        if (task.x_namlah_template_code or '') != PHOTO_TASK_TEMPLATE:
            return json_error(400, 'Ini bukan tugas foto.')

        images = env['x_namlah.product.image'].search([('x_task_id', '=', task.id)], order='id asc')
        pending = images.filtered(lambda i: i.x_status == 'pending')
        kind = task.x_namlah_photo_kind or 'existing'

        if action == 'reject':
            for img in pending:
                img.write({'x_status': 'rejected', 'x_rejection_reason': reason or 'Ditolak ratu koloni.'})
            task.namlah_submit_proof(
                'rejected', actor=actor, mobile_status='done',
                note=f'Tugas foto ditolak Ratu. {reason}'.strip(),
            )
            _dm(actor['partnerId'], actor['semutId'],
                task.x_namlah_surveyor_partner_id.id if task.x_namlah_surveyor_partner_id else 0,
                task.x_namlah_surveyor_semut_id or '', actor['koloniCode'],
                f'Tugas foto "{task.name}" ditolak. {reason} Unggah foto ulang di tab Survey → Tugas Foto.'.strip())
            return json_ok({'productId': None})

        if not pending and not images:
            return json_error(400, 'Belum ada foto yang bisa disetujui.')

        product_id = task.x_namlah_product_id.id if task.x_namlah_product_id else None
        first_image = pending[0] if pending else images[0]

        if kind == 'new' and not product_id:
            submission = env['x_namlah.product.submission'].create({
                'x_name': task.x_namlah_product_name or task.name,
                'x_barcode': task.x_namlah_barcode or '',
                'x_category': task.x_namlah_category or '',
                'x_price': task.x_namlah_price or 0.0,
                'x_uom': task.x_namlah_uom or 'Unit',
                'x_notes': (f'Dibuat dari tugas foto Ratu ({actor["semutId"]}). {task.x_namlah_photo_notes or ""}').strip(),
                **({'x_image_1920': first_image.x_image_1920} if first_image.x_image_1920 else {}),
                'x_store_partner_id': task.x_namlah_store_partner_id.id if task.x_namlah_store_partner_id else False,
                'x_koloni_code': actor['koloniCode'],
                'x_kind': 'survey',
                'x_status': 'pending',
                'x_submitted_by_partner_id': actor['partnerId'],
                'x_reviewed_by_partner_id': False,
                'x_sell_on_lokalmart': True,
            })
            # terbitkan langsung
            try:
                category = (task.x_namlah_category or '').strip()
                category_id = None
                if category:
                    category_rec = env['product.category'].search([('name', 'ilike', category)], limit=1)
                    if not category_rec:
                        category_rec = env['product.category'].create({'name': category})
                    category_id = category_rec.id
                product_vals = {
                    'name': submission.x_name,
                    'list_price': submission.x_price,
                    'sale_ok': True,
                    'active': True,
                    'invoice_policy': 'order',
                    'default_code': f'NAMLAH-SUB-{submission.id}',
                }
                if category_id:
                    product_vals['categ_id'] = category_id
                if submission.x_barcode:
                    product_vals['barcode'] = submission.x_barcode
                product = env['product.product'].create(product_vals)
                submission.write({
                    'x_status': 'published',
                    'x_product_id': product.id,
                    'x_reviewed_by_partner_id': actor['partnerId'],
                    'x_rejection_reason': False,
                })
                product_id = product.id
            except Exception:
                _logger.error('publishSubmission gagal', exc_info=True)
                return json_error(500, 'Produk gagal diterbitkan.')

        if not product_id:
            return json_error(400, 'Produk tidak ditemukan untuk tugas ini.')

        target_images = pending if pending else images
        for img in target_images:
            img.write({'x_status': 'approved', 'x_approved_by_partner_id': actor['partnerId'], 'x_product_id': product_id})
        first_image.write({'x_is_main': True})
        task.namlah_submit_proof('approved', actor=actor, mobile_status='done')

        # Notifikasi surveyor
        _dm(actor['partnerId'], actor['semutId'],
            task.x_namlah_surveyor_partner_id.id if task.x_namlah_surveyor_partner_id else 0,
            task.x_namlah_surveyor_semut_id or '', actor['koloniCode'],
            f'Tugas foto "{task.name}" disetujui. Produk terbit di katalog.')
        return json_ok({'productId': product_id})
