import base64
import logging
from urllib.parse import quote

from odoo import fields, http
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    has_active_role,
    is_ratu_or_admin,
    course_completed,
    service_env,
)

_logger = logging.getLogger(__name__)

PHOTO_TASK_TEMPLATE = 'product_photo_survey'
_ROLE_IDS = ['member', 'surveyor', 'kurir', 'kasir', 'umkm', 'koperasi', 'ratu', 'admin',
             'ojek', 'becak', 'taxi', 'angkot', 'buskota', 'kereta', 'shuttle', 'antarkota']
_STATUSES = ['none', 'required', 'submitted', 'approved', 'rejected']


class NamlahPortalRatu(http.Controller):

    # ------------------------------------------------------------ helpers
    def _guard(self, required):
        actor = get_actor()
        if not actor:
            return None, 'Sesi tidak terhubung ke partner koloni.'
        if required == 'ratu':
            if not is_ratu_or_admin(actor):
                return actor, 'Hanya PIC/Admin yang bisa membuka halaman ini.'
            if not course_completed(actor.get('partnerId')):
                return actor, 'Onboarding Wajib Semut Ratu belum selesai. Buka /slides/2, selesaikan semua materi dan luluskan kuisnya — akses terbuka otomatis setelah lulus.'
            return actor, None
        if required == 'surveyor':
            if not has_active_role(actor, ['surveyor']):
                return actor, 'Halaman khusus role Surveyor.'
            return actor, None
        return actor, None

    def _task_row(self, row, is_internal=False):
        proof = (getattr(row, 'x_namlah_proof_status', '') or 'none').lower()
        if proof not in _STATUSES:
            proof = 'none'
        surveyor = row.x_namlah_surveyor_partner_id.name if row.x_namlah_surveyor_partner_id else '-'
        store = getattr(row, 'x_namlah_surveyor_store_partner_id', False) or False
        store_name = store and store.name or '-'
        href = (f'/web#id={row.id}&model=project.task&view_type=form' if is_internal else '/namlah/ratu/foto')
        return {
            'id': row.id,
            'name': row.name or f'Task {row.id}',
            'stage': row.stage_id.name if row.stage_id else 'Tanpa Stage',
            'semut_id': row.x_namlah_semut_id or '',
            'surveyor': surveyor,
            'kind': row.x_namlah_photo_kind or 'existing',
            'proof': proof,
            'has_images': bool(row.x_namlah_product_id),
            'x_surveyor_partner_id': row.x_namlah_surveyor_partner_id.id if row.x_namlah_surveyor_partner_id else False,
            'koloni_code': row.x_namlah_koloni_code or '',
            'href': href,
        }

    # ------------------------------------------------------- Ratu pages
    @http.route('/namlah/ratu', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def ratu_dashboard(self, **kwargs):
        actor, error = self._guard('ratu')
        if error:
            return request.render('namlah_portal_ratu.forbidden', {
                'message': error,
            }, status=403)
        koloni = actor['koloniCode']
        env = service_env()
        is_internal = request.env.user.has_group('base.group_user')

        tasks = env['project.task'].search([('x_namlah_koloni_code', '=', koloni)], limit=100, order='write_date desc')
        sales = env['sale.order'].search([('x_namlah_koloni_code', '=', koloni)], limit=20, order='date_order desc')
        memberships = env['x_namlah.membership'].search_count([('x_koloni_code', '=', koloni), ('x_status', '=', 'active')])
        published = env['x_namlah.product.submission'].search_count([('x_status', '=', 'published'), ('x_koloni_code', '=', koloni)])

        tx_sum = sum(s.amount_total or 0 for s in sales)

        stages = {}
        for task in tasks:
            stage_name = task.stage_id.name if task.stage_id else 'Tanpa Stage'
            stages.setdefault(stage_name, []).append(self._task_row(task, is_internal))
        stage_list = [
            {'name': stage_name, 'tasks': stage_tasks}
            for stage_name, stage_tasks in sorted(stages.items(), key=lambda kv: kv[0])
        ]

        late = [t for t in (self._task_row(t, is_internal) for t in tasks) if t['proof'] != 'approved'][:6]
        needing = [t for t in (self._task_row(t, is_internal) for t in tasks) if t['proof'] == 'submitted'][:6]

        return request.render('namlah_portal_ratu.ratu_dashboard', {
            'actor': actor,
            'koloni_code': koloni,
            'metrics': [
                {'label': 'Task aktif', 'value': len(tasks), 'detail': 'project.task'},
                {'label': 'Sales order', 'value': len(sales), 'detail': 'sale.order'},
                {'label': 'Anggota aktif', 'value': memberships, 'detail': 'x_namlah.membership'},
                {'label': 'Produk terbit', 'value': published, 'detail': 'x_namlah.product.submission'},
            ],
            'sales': [
                {
                    'id': s.id,
                    'name': s.name or f'SO-{s.id}',
                    'customer': s.partner_id.name if s.partner_id else '-',
                    'amount': f'Rp {s.amount_total:,.0f}'.replace(',', '.'),
                    'date': str(s.date_order)[:10] if s.date_order else '',
                    'state': (s.state or 'draft').capitalize(),
                    'href': f'/web#id={s.id}&model=sale.order&view_type=form' if is_internal else False,
                } for s in sales
            ],
            'tx_sum': f'Rp {tx_sum:,.0f}'.replace(',', '.'),
            'stages': stage_list,
            'late': late,
            'needing': needing,
        })

    @http.route('/namlah/ratu/foto', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def ratu_foto(self, status=None, **kwargs):
        actor, error = self._guard('ratu')
        if error:
            return request.render('namlah_portal_ratu.forbidden', {'message': error}, status=403)
        active = (status or '').strip().lower()
        if active not in _STATUSES:
            active = ''
        domain = [
            ('x_namlah_template_code', '=', PHOTO_TASK_TEMPLATE),
            ('x_namlah_koloni_code', '=', actor['koloniCode']),
        ]
        if active:
            domain.append(('x_namlah_proof_status', '=', active))
        env = service_env()
        tasks = env['project.task'].search(domain, limit=60, order='id desc')
        rows = []
        for task in tasks:
            images = env['x_namlah.product.image'].search([('x_task_id', '=', task.id)], order='id asc')
            rows.append({
                **self._task_row(task),
                'images': [{
                    'id': img.id,
                    'status': img.x_status,
                    'has_image': bool(img.x_image_1920),
                } for img in images],
            })
        return request.render('namlah_portal_ratu.ratu_foto', {
            'actor': actor,
            'tasks': rows,
            'active_status': active,
        })

    # ----------------------------------------- Surveyor photo tasks
    @http.route('/namlah/survey/foto', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def survey_foto(self, submitted=None, **kwargs):
        actor, error = self._guard('surveyor')
        if error:
            return request.render('namlah_portal_ratu.forbidden', {'message': error}, status=403)
        env = service_env()
        tasks = env['project.task'].search([
            ('x_namlah_template_code', '=', PHOTO_TASK_TEMPLATE),
            ('x_namlah_koloni_code', '=', actor['koloniCode']),
            ('x_namlah_surveyor_partner_id', '=', actor['partnerId']),
        ], limit=60, order='id desc')
        rows = []
        for task in tasks:
            images = env['x_namlah.product.image'].search([('x_task_id', '=', task.id)], order='id asc')
            rows.append({
                **self._task_row(task),
                'images': [{
                    'id': img.id,
                    'status': img.x_status,
                } for img in images],
            })
        return request.render('namlah_portal_ratu.survey_foto', {
            'actor': actor,
            'tasks': rows,
            'submitted': submitted == '1',
        })

    # ----------------------------------------- Ratu photo decide (approve/reject)
    @http.route('/namlah/ratu/foto/<int:task_id>/decide', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def ratu_foto_decide(self, task_id, action=None, reason=None, **kwargs):
        actor, error = self._guard('ratu')
        if error:
            return request.redirect('/namlah/ratu/foto?msg=' + quote(error))
        action = (action or '').strip().lower()
        if action not in ('approve', 'reject'):
            return request.redirect('/namlah/ratu/foto?msg=Aksi+tidak+valid')

        env = service_env()
        task = env['project.task'].browse(task_id)
        if not task.exists() or task.x_namlah_koloni_code != actor['koloniCode']:
            return request.redirect('/namlah/ratu/foto?msg=Tugas+tidak+ditemukan')
        if task.x_namlah_template_code != PHOTO_TASK_TEMPLATE:
            return request.redirect('/namlah/ratu/foto?msg=Ini+bukan+tugas+foto')

        images = env['x_namlah.product.image'].search([('x_task_id', '=', task.id)], limit=20)
        note = (reason or '').strip()[:240]
        if action == 'approve':
            if not images:
                return request.redirect('/namlah/ratu/foto?msg=Tidak+ada+foto+untuk+disetujui')
            for image in images:
                image.write({'x_status': 'approved', 'x_approved_by_partner_id': actor['partnerId']})
            task.namlah_submit_proof(
                'approved', actor=actor, mobile_status='done',
                note=f'Foto disetujui oleh Ratu ({actor["semutId"]}).{" " + note if note else ""}',
            )
            return request.redirect('/namlah/ratu/foto?msg=Tugas+foto+disetujui')

        if not images:
            return request.redirect('/namlah/ratu/foto?msg=Tidak+ada+foto')
        for image in images:
            image.write({'x_status': 'rejected', 'x_rejection_reason': note or 'Ditolak oleh Ratu.'})
        task.namlah_submit_proof(
            'rejected', actor=actor,
            note=f'Foto ditolak oleh Ratu ({actor["semutId"]}).{" " + note if note else ""}',
        )
        return request.redirect('/namlah/ratu/foto?msg=Tugas+foto+ditolak')

    # ----------------------------------------- Surveyor submit photos
    @http.route('/namlah/survey/foto/<int:task_id>/submit', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def survey_foto_submit(self, task_id, images=None, **kwargs):
        actor, error = self._guard('surveyor')
        if error:
            return request.redirect('/namlah/survey/foto?submitted=1')
        if not images:
            return request.redirect('/namlah/survey/foto?submitted=1')

        env = service_env()
        task = env['project.task'].browse(task_id)
        if not task.exists():
            return request.redirect('/namlah/survey/foto')
        if task.x_namlah_koloni_code != actor['koloniCode']:
            return request.redirect('/namlah/survey/foto')
        if task.x_namlah_surveyor_partner_id and task.x_namlah_surveyor_partner_id.id != actor['partnerId']:
            return request.redirect('/namlah/survey/foto')

        lines = [line.strip() for line in str(images).split('\n') if line.strip()]
        created = 0
        for line in lines[:6]:
            payload = line.split(',', 1)[-1] if ',' in line else line
            if len(payload) < 100 and not payload.startswith(('data:image/', 'iVBOR', '/9j/')):
                continue
            env['x_namlah.product.image'].create({
                'x_task_id': task.id,
                'x_name': f'Submission {task.id}',
                'x_image_1920': payload,
                'x_source': 'survey_task',
                'x_uploaded_by_partner_id': actor['partnerId'],
                'x_koloni_code': actor['koloniCode'],
                'x_status': 'pending',
            })
            created += 1

        if created:
            task.namlah_submit_proof(
                'submitted', actor=actor,
                note=f'Foto diupload oleh {actor["semutId"]} ({created} files).',
            )
        return request.redirect('/namlah/survey/foto?submitted=1')
