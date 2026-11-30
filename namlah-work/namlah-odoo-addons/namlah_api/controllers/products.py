"""/api/products/*, /api/catalog/* — submission, review, gallery, katalog."""
import logging
import re

from markupsafe import Markup, escape

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import get_actor, has_active_role, is_admin, is_ratu_or_admin, json_error, json_ok, koloni_or_global, read_json_body, service_env

_logger = logging.getLogger(__name__)


def _to_base64(value):
    raw = getattr(value, 'content', value)
    if isinstance(raw, memoryview):
        raw = raw.tobytes()
    import base64
    try:
        return base64.b64encode(raw).decode('ascii')
    except Exception:
        return None


def _sync_kurasi_stage(sub, stage_name):
    """Jaga stage task kurasi tetap mengikuti x_status yang ditulis controller API.

    Dipanggil setelah x_status diubah, sehingga write() di namlah_catalog tidak
    menjalankan ulang aksi terbit/tolak (guard: hanya untuk submission pending).
    """
    task = sub.x_task_id
    if not task or not hasattr(task.project_id, '_namlah_kurasi_stage'):
        return
    stage = task.project_id._namlah_kurasi_stage(stage_name)
    if stage and task.stage_id.id != stage.id:
        # Fase 2: lewat Service API; context skip mencegah loop sync submission.
        ctx = {'namlah_skip_submission_stage_sync': True}
        proof = 'approved' if stage_name == 'Terbit' else 'rejected' if stage_name == 'Ditolak' else None
        task.with_context(**ctx).namlah_set_stage(stage=stage, proof_status=proof)


SUB_FIELDS = [
    'id', 'x_name', 'x_barcode', 'x_sku', 'x_category', 'x_price', 'x_uom', 'x_notes',
    'x_image_1920', 'x_product_id', 'x_store_partner_id', 'x_koloni_code', 'x_kind', 'x_status',
    'x_rejection_reason', 'x_submitted_by_partner_id', 'x_reviewed_by_partner_id',
    'x_sell_on_lokalmart', 'create_date', 'write_date',
]


def _rel_id(value):
    if isinstance(value, (list, tuple)) and len(value) >= 1:
        try:
            return int(value[0])
        except (TypeError, ValueError):
            return None
    if isinstance(value, int):
        return value
    return None


def _rel_name(value):
    if hasattr(value, 'name'):
        try:
            return (value.name or '') or ''
        except Exception:
            pass
    if isinstance(value, (list, tuple)) and len(value) > 1:
        return value[1] or ''
    return str(value or '') if value else ''


def _sub_to_row(sub):
    return {
        'id': sub.id,
        'name': sub.x_name or '',
        'barcode': sub.x_barcode or '',
        'barcodeMatch': bool(sub.x_product_id),
        'linkedProductName': sub.x_product_id.name if sub.x_product_id else '',
        'sku': sub.x_sku or '',
        'category': sub.x_category or '',
        'price': sub.x_price or 0.0,
        'uom': sub.x_uom or 'Unit',
        'notes': sub.x_notes or '',
        'image': f'data:image/jpeg;base64,{_to_base64(sub.x_image_1920)}' if sub.x_image_1920 else None,
        'productId': _rel_id(sub.x_product_id),
        'storePartnerId': _rel_id(sub.x_store_partner_id),
        'storeName': _rel_name(sub.x_store_partner_id),
        'koloniCode': sub.x_koloni_code or '',
        'kind': sub.x_kind or 'survey',
        'status': sub.x_status or 'pending',
        'rejectionReason': sub.x_rejection_reason or '',
        'sellOnLokalmart': bool(sub.x_sell_on_lokalmart),
        'submittedByPartnerId': _rel_id(sub.x_submitted_by_partner_id),
        'submittedByName': _rel_name(sub.x_submitted_by_partner_id),
        'reviewedByPartnerId': _rel_id(sub.x_reviewed_by_partner_id),
        'reviewedByName': _rel_name(sub.x_reviewed_by_partner_id),
        'createdAt': sub.create_date.strftime('%Y-%m-%d %H:%M:%S') if sub.create_date else '',
        'updatedAt': sub.write_date.strftime('%Y-%m-%d %H:%M:%S') if sub.write_date else '',
    }


class NamlahProducts(http.Controller):
    # ---------------------------- lookup barcode (auto-isi nama)
    @namlah_route('/api/products/lookup', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def products_lookup(self, barcode=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        barcode = (barcode or request.httprequest.args.get('barcode') or '').strip()
        if not barcode or len(barcode) < 3:
            return json_ok({'found': False})
        variant = service_env()['product.product'].search([('barcode', '=', barcode)], limit=1)
        if not variant:
            return json_ok({'found': False})
        return json_ok({
            'found': True,
            'productId': variant.id,
            'name': variant.product_tmpl_id.name or variant.name or '',
            'price': variant.lst_price or 0.0,
        })

    # ---------------------------- count pending
    @namlah_route('/api/products/submissions', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def submissions(self, scope=None, status=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        scope = (scope or request.httprequest.args.get('scope') or 'mine').strip().lower()
        status = (status or request.httprequest.args.get('status') or 'pending').strip().lower()

        env = service_env()
        if scope == 'count':
            if not is_ratu_or_admin(actor):
                return json_ok({'pending': 0})
            pending = env['x_namlah.product.submission'].search_count([*koloni_or_global(actor), ('x_status', '=', 'pending')])
            return json_ok({'pending': pending})

        if scope == 'queue':
            if not is_ratu_or_admin(actor):
                return json_error(403, 'Hanya Ratu Semut / admin yang boleh membuka antrean validasi.')
            if status not in ('pending', 'published', 'rejected'):
                status = 'pending'
            subs = env['x_namlah.product.submission'].search([*koloni_or_global(actor), ('x_status', '=', status)], limit=50, order='id desc')
            return json_ok({'koloniCode': actor['koloniCode'], 'submissions': [_sub_to_row(s) for s in subs]})

        if scope == 'store':
            subs = env['x_namlah.product.submission'].search([*koloni_or_global(actor), ('x_store_partner_id', '=', actor['partnerId'])], limit=60, order='id desc')
            return json_ok({'submissions': [_sub_to_row(s) for s in subs]})

        subs = env['x_namlah.product.submission'].search([*koloni_or_global(actor), ('x_submitted_by_partner_id', '=', actor['partnerId'])], limit=60, order='id desc')
        return json_ok({'submissions': [_sub_to_row(s) for s in subs]})

    # ---------------------------- create
    @namlah_route('/api/products/submissions', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def submissions_create(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        name = str(body.get('name') or '').strip()
        try:
            price = float(body.get('price') or 0)
        except (TypeError, ValueError):
            price = -1
        kind_early = str(body.get('kind') or 'survey').strip().lower()
        barcode_early = str(body.get('barcode') or '').strip()

        if len(name) < 2 and not barcode_early:
            return json_error(400, 'Nama produk wajib diisi (atau scan barcode produk).')
        if price < 0:
            return json_error(400, 'Harga produk wajib angka ≥ 0.')

        kind = str(body.get('kind') or 'survey').strip().lower()
        if kind not in ('survey', 'umkm', 'koloni', 'usedgoods', 'jastip'):
            kind = 'survey'
        actor_ratu_or_admin = is_ratu_or_admin(actor)
        # usedgoods: semua semut terhubung boleh mengajukan (tidak butuh role khusus)
        # jastip (harga toko luar MR DIY): surveyor/ratu/admin — tim lapangan
        role_ok = actor_ratu_or_admin or kind == 'usedgoods' or (kind == 'jastip' and has_active_role(actor, ['surveyor'])) or (kind == 'survey' and has_active_role(actor, ['surveyor'])) or (kind == 'umkm' and has_active_role(actor, ['umkm']))
        if not role_ok:
            return json_error(403, 'Role ini tidak boleh mengajukan produk.')

        image = str(body.get('image') or '').strip()
        image_b64 = image if (re.match(r'^data:image/(jpeg|jpg|png|webp);base64,', image or '') and len(image) <= 4_200_000) else None

        env = service_env()
        store_partner_id = None
        if kind in ('usedgoods', 'jastip'):
            # Barang bekas / jastip toko luar: tandai partner pengaju sebagai "toko" sementara
            req = body.get('storePartnerId') or actor['partnerId']
            try:
                store_partner_id = int(req) if req not in (None, '', False) else int(actor['partnerId'])
            except (TypeError, ValueError):
                store_partner_id = int(actor['partnerId'])
        elif kind == 'umkm':
            req = body.get('storePartnerId')
            try:
                requested = int(req) if req not in (None, '', False) else None
            except (TypeError, ValueError):
                requested = None
            store_partner_id = requested if (is_admin and requested) else actor['partnerId']
        else:
            req = body.get('storePartnerId')
            try:
                store_partner_id = int(req) if req not in (None, '', False) else None
            except (TypeError, ValueError):
                store_partner_id = None
            if not store_partner_id:
                return json_error(400, 'Pilih UMKM tujuan survey.')
            target = env['res.partner'].search([('id', '=', store_partner_id), ('x_namlah_koloni_code', '=', actor['koloniCode'])], limit=1)
            if not target:
                return json_error(400, 'UMKM target tidak ditemukan di koloni ini.')

        try:
            product_id = int(body.get('productId') or 0)
        except (TypeError, ValueError):
            product_id = 0

        # ------------------------------------------------- link produk via barcode
        # Barcode dikenal -> tautkan otomatis (publish -> UPDATE, bukan create baru).
        if product_id <= 0 and barcode_early:
            variant = env['product.product'].search([('barcode', '=', barcode_early)], limit=1)
            product_id = variant.id if variant else 0
            if variant and not name.strip():
                name = variant.product_tmpl_id.name or ''
        vals = {
            'x_name': (name.strip() or f'Produk Baru {barcode_early}'),
            'x_barcode': barcode_early,
            'x_sku': str(body.get('sku') or '').strip(),
            'x_category': str(body.get('category') or '').strip(),
            'x_price': price,
            'x_uom': str(body.get('uom') or 'Unit').strip()[:32] or 'Unit',
            'x_notes': str(body.get('notes') or '').strip()[:900],
            'x_store_partner_id': store_partner_id or False,
            'x_koloni_code': actor['koloniCode'],
            'x_kind': kind,
            'x_status': 'pending',
            'x_submitted_by_partner_id': actor['partnerId'],
            'x_reviewed_by_partner_id': False,
            'x_sell_on_lokalmart': True,
        }
        if image_b64:
            vals['x_image_1920'] = image_b64.split(',', 1)[1] if ',' in image_b64 else image_b64
        if product_id > 0:
            vals['x_product_id'] = product_id
        submission = env['x_namlah.product.submission'].create(vals)
        return json_ok({'id': submission.id})

    # ---------------------------- action on submission
    @namlah_route('/api/products/submissions/<int:submission_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def submissions_action(self, submission_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        action = str(body.get('action') or 'edit').strip().lower()

        env = service_env()
        sub = env['x_namlah.product.submission'].search([('id', '=', submission_id)], limit=1)
        sub_code = (sub.x_koloni_code or '').strip() if sub else ''
        actor_koloni = (actor['koloniCode'] or '').strip()
        is_global_submission = bool(sub) and not sub_code and (sub.x_kind or '') == 'jastip'
        if not sub or (sub_code != actor_koloni and not is_admin(actor) and not is_global_submission):
            return json_error(404, 'Submission tidak ditemukan di koloni ini.')
        status = sub.x_status or 'pending'
        is_owner = (
            bool(sub.x_store_partner_id and sub.x_store_partner_id.id == actor['partnerId'])
            or bool(sub.x_submitted_by_partner_id and sub.x_submitted_by_partner_id.id == actor['partnerId'])
        )

        if action == 'withdraw':
            # Pemilik boleh menarik usulan sendiri selama masih menunggu.
            # Model hanya punya pending/published/rejected (tidak ada status
            # 'withdrawn'), jadi ditutup sebagai rejected dengan alasan jelas.
            if not is_owner:
                return json_error(403, 'Hanya pemilik submission yang boleh menarik usulan.')
            if status != 'pending':
                return json_error(400, 'Hanya submission berstatus menunggu yang bisa ditarik.')
            sub.write({
                'x_status': 'rejected',
                'x_rejection_reason': str(body.get('reason') or 'Ditarik oleh pemilik.').strip()[:256],
            })
            _sync_kurasi_stage(sub, 'Ditolak')
            return json_ok({'ok': True})

        if action in ('publish', 'reject'):
            if not is_ratu_or_admin(actor):
                return json_error(403, 'Hanya Ratu Semut / admin yang boleh memvalidasi.')
            if status != 'pending':
                return json_error(400, 'Hanya submission berstatus menunggu yang bisa divalidasi.')
            if action == 'publish':
                edits = self._filter_koloni_edit(self._collect_edits(body), actor)
                if edits:
                    sub.write(edits)
                product_id = self._publish_submission(sub, actor['partnerId'])
                if not product_id:
                    return json_error(500, 'Submission gagal diterbitkan.')
                return json_ok({'productId': product_id})
            sub.write({'x_status': 'rejected', 'x_rejection_reason': str(body.get('reason') or 'Ditolak ratu koloni.').strip()[:256], 'x_reviewed_by_partner_id': actor['partnerId']})
            _sync_kurasi_stage(sub, 'Ditolak')
            return json_ok({})

        # edit
        actor_ratu_or_admin = is_ratu_or_admin(actor)
        if not actor_ratu_or_admin and not (is_owner and status == 'pending'):
            return json_error(403, 'Hanya submission milik sendiri yang berstatus menunggu yang bisa diedit.')
        if status != 'pending':
            return json_error(400, 'Produk sudah divalidasi dan tidak bisa diedit lagi di sini.')
        edits = self._filter_koloni_edit(self._collect_edits(body), actor)
        if not edits:
            return json_error(400, 'Tidak ada perubahan yang dikirim.')
        sub.write(edits)
        return json_ok({})

    @staticmethod
    def _filter_koloni_edit(edits, actor):
        """`x_koloni_code` tidak boleh diubah sembarangan lewat API — Ratu/admin
        boleh menetapkan ke koloninya sendiri, hanya Administrator (roleCode
        'admin') yang boleh mengosongkan/menetapkan ke koloni lain."""
        if 'x_koloni_code' not in edits:
            return edits
        if is_admin(actor):
            return edits
        new_code = (edits['x_koloni_code'] or '').strip()
        own = (actor.get('koloniCode') or '').strip()
        if new_code and new_code == own and is_ratu_or_admin(actor):
            return edits
        edits.pop('x_koloni_code', None)
        return edits

    @staticmethod
    def _collect_edits(body):
        edits = {}
        name = str(body.get('name') or '').strip()
        if name:
            edits['x_name'] = name
        if 'barcode' in body:
            edits['x_barcode'] = str(body.get('barcode') or '').strip()
        if 'sku' in body:
            edits['x_sku'] = str(body.get('sku') or '').strip()
        if 'koloniCode' in body:
            edits['x_koloni_code'] = str(body.get('koloniCode') or '').strip()
        if 'category' in body:
            edits['x_category'] = str(body.get('category') or '').strip()
        if 'uom' in body:
            edits['x_uom'] = str(body.get('uom') or '').strip()[:32]
        if 'notes' in body:
            edits['x_notes'] = str(body.get('notes') or '').strip()[:900]
        if 'price' in body:
            try:
                price = float(body.get('price') or 0)
                if price >= 0:
                    edits['x_price'] = price
            except (TypeError, ValueError):
                pass
        img = str(body.get('image') or '').strip()
        if img and re.match(r'^data:image/(jpeg|jpg|png|webp);base64,', img or '') and len(img) <= 4_200_000:
            edits['x_image_1920'] = img.split(',', 1)[1] if ',' in img else img
        return edits

    @staticmethod
    def _publish_submission(sub, reviewed_by_partner_id):
        sub_id = sub.id
        env = service_env()
        submission = env['x_namlah.product.submission'].browse(sub_id)
        name = submission.x_name or submission.x_sku or f'Produk #{submission.id}'
        price = submission.x_price or 0.0
        category_id = None
        raw_category = (submission.x_category or '').strip()
        if raw_category:
            categ = env['product.category'].search([('name', 'ilike', raw_category)], limit=1)
            if not categ:
                categ = env['product.category'].create({'name': raw_category})
            category_id = categ.id
        vals = {
            'name': name,
            'list_price': price,
            'sale_ok': True,
            'active': True,
            'invoice_policy': 'order',
        }
        if submission.x_barcode:
            vals['barcode'] = submission.x_barcode
        notes = (submission.x_notes or '').strip()
        if notes:
            vals['description_sale'] = notes
            vals['description'] = str(Markup('<p>%s</p>') % escape(notes).replace('\n', Markup('<br/>')))
        img = submission.x_image_1920
        if img:
            vals['image_1920'] = img
        if category_id:
            vals['categ_id'] = category_id
        if submission.x_product_id:
            product = submission.x_product_id
            product.write(vals)
            product_id = product.id
        else:
            vals['default_code'] = submission.x_sku or f'NAMLAH-SUB-{sub_id}'
            product = env['product.product'].create(vals)
            product_id = product.id
        submission.write({
            'x_status': 'published',
            'x_product_id': product_id,
            'x_reviewed_by_partner_id': reviewed_by_partner_id,
            'x_rejection_reason': False,
        })
        _sync_kurasi_stage(submission, 'Terbit')
        return product_id

    # ---------------------------- pindahkan produk antar katalog
    @namlah_route('/api/products/move', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def products_move(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu Semut / admin yang boleh memindahkan produk.')
        body = read_json_body()
        raw_ids = body.get('ids') or []
        ids = []
        for raw in raw_ids if isinstance(raw_ids, list) else []:
            try:
                i = int(raw)
            except (TypeError, ValueError):
                continue
            if i > 0 and i not in ids:
                ids.append(i)
        ids = ids[:100]
        if not ids:
            return json_error(400, 'Tidak ada produk yang dipilih.')
        env = service_env()

        # koloni target: tidak ada → tidak diubah; 'global' → kosongkan koloni; kode → set
        koloni_key = body.get('koloniCode')
        koloni_target = None
        if koloni_key is not None:
            koloni_target = str(koloni_key).strip()
            if koloni_target and koloni_target.lower() != 'global':
                partner = env['res.partner'].search([
                    ('x_namlah_is_koloni', '=', True),
                    ('x_namlah_koloni_code', '=', koloni_target),
                ], limit=1)
                if not partner:
                    return json_error(400, f'Koloni {koloni_target} tidak ditemukan.')

        # kind target: tidak ada → tidak diubah
        kind_key = body.get('kind')
        kind_target = None
        if kind_key is not None:
            kind_target = str(kind_key).strip().lower()
            if kind_target and kind_target not in ('survey', 'umkm', 'koloni', 'usedgoods', 'jastip'):
                return json_error(400, f'Kind "{kind_target}" tidak dikenali.')

        # kategori target: tidak ada → tidak diubah; path lengkap e.g. 'Makanan / Teh & Kopi'
        categ_key = body.get('categoryPath')
        categ = None
        if categ_key is not None:
            path = str(categ_key).strip()
            if path:
                categ_id = env['x_namlah.product.submission']._category_id_from_text(path)
                if categ_id:
                    categ = env['product.category'].browse(categ_id)
                if not categ:
                    return json_error(400, f'Kategori "{path}" tidak ditemukan — pilih dari tree.')
                status = getattr(categ, 'x_namlah_status', False)
                if status and status != 'approved':
                    return json_error(400, f'Kategori "{path}" belum disetujui.')

        subs = env['x_namlah.product.submission'].search([
            ('id', 'in', ids),
            ('x_status', '=', 'published'),
            *koloni_or_global(actor),
        ])
        moved = []
        failed = []
        for sub in subs:
            vals = {}
            if koloni_target is not None:
                vals['x_koloni_code'] = False if koloni_target.lower() == 'global' else (koloni_target or False)
            if kind_target:
                vals['x_kind'] = kind_target
            if categ is not None:
                vals['x_category_id'] = categ.id
                vals['x_category'] = categ.complete_name or categ.name or ''
            if not vals:
                failed.append({'id': sub.id, 'reason': 'Tidak ada perubahan yang dipilih.'})
                continue
            try:
                sub.write(vals)
                if categ is not None and sub.x_product_id:
                    sub.x_product_id.write({'categ_id': categ.id})
                moved.append(sub.id)
            except Exception as exc:
                _logger.exception('products/move gagal untuk submission %s', sub.id)
                failed.append({'id': sub.id, 'reason': str(exc) or 'Galat tidak dikenal.'})
        for i in [i for i in ids if i not in {s.id for s in subs}]:
            failed.append({'id': i, 'reason': 'Produk tidak ditemukan / bukan submission terbit di koloni ini.'})
        return json_ok({'moved': len(moved), 'ids': moved, 'failed': failed})

    # ---------------------------- gallery
    @namlah_route('/api/products/<int:odoo_id>/gallery', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def gallery(self, odoo_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        images = env['x_namlah.product.image'].search([
            ('x_product_id', '=', odoo_id),
            ('x_status', '=', 'approved'),
        ], limit=30, order='x_is_main desc, x_sequence asc, id asc')
        out = []
        for img in images:
            out.append({
                'id': img.id,
                'image': f'data:image/jpeg;base64,{_to_base64(img.x_image_1920)}' if img.x_image_1920 else None,
                'isMain': bool(img.x_is_main),
                'sequence': img.x_sequence or 0,
                'koloniCode': img.x_koloni_code or '',
            })
        return json_ok({'images': out})

    # ---------------------------- reviews
    @namlah_route('/api/products/<int:odoo_id>/reviews', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def reviews(self, odoo_id, status=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        rows = env['x_namlah.product.review'].search([
            ('x_product_id', '=', odoo_id),
            ('x_status', '=', 'approved'),
        ], limit=30, order='id desc')
        out = []
        for row in rows:
            out.append({
                'id': row.id,
                'rating': row.x_rating or 0,
                'comment': row.x_comment or '',
                'partnerId': _rel_id(row.x_partner_id),
                'partnerName': _rel_name(row.x_partner_id),
                'semutId': row.x_semut_id or '',
                'koloniCode': row.x_koloni_code or '',
                'createdAt': row.create_date.strftime('%Y-%m-%d %H:%M:%S') if row.create_date else '',
            })
        return json_ok({'reviews': out})

    @namlah_route('/api/products/<int:odoo_id>/reviews', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def reviews_create(self, odoo_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        try:
            rating = int(body.get('rating') or 0)
        except (TypeError, ValueError):
            rating = 0
        if rating < 1 or rating > 5:
            return json_error(400, 'Rating harus antara 1 sampai 5.')
        comment = str(body.get('comment') or '').strip()

        env = service_env()
        order_id = body.get('orderId')
        try:
            order_id = int(order_id) if order_id not in (None, '', False) else None
        except (TypeError, ValueError):
            order_id = None

        images = body.get('images') or []
        if not isinstance(images, list):
            images = []
        cleaned_images = [str(item) for item in images if item and str(item).startswith('data:image/')][:3]

        vals = {
            'x_product_id': odoo_id,
            'x_submission_id': False,
            'x_order_id': order_id or False,
            'x_partner_id': actor['partnerId'],
            'x_semut_id': actor['semutId'],
            'x_koloni_code': actor['koloniCode'],
            'x_rating': rating,
            'x_comment': comment or '',
            'x_status': 'pending',
        }
        review = env['x_namlah.product.review'].create(vals)
        for seq, img in enumerate(cleaned_images):
            raw = img.split(',', 1)[1] if ',' in img else img
            env['x_namlah.product.review.image'].create({
                'x_review_id': review.id,
                'x_image_1920': raw,
                'x_koloni_code': actor['koloniCode'],
            })
        return json_ok({'id': review.id}, status=201)

    @namlah_route('/api/products/<int:odoo_id>/reviews/<int:review_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def reviews_action(self, odoo_id, review_id):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu Semut / admin yang boleh moderasi review.')
        body = read_json_body()
        action = str(body.get('action') or '').strip().lower()
        if action not in ('approve', 'reject'):
            return json_error(400, 'Action harus approve atau reject.')
        env = service_env()
        review = env['x_namlah.product.review'].search([('id', '=', review_id), ('x_product_id', '=', odoo_id)], limit=1)
        if not review:
            return json_error(404, 'Review tidak ditemukan.')
        if action == 'approve':
            review.write({'x_status': 'approved', 'x_reviewed_by_partner_id': actor['partnerId'], 'x_rejection_reason': False})
        else:
            review.write({'x_status': 'rejected', 'x_rejection_reason': str(body.get('reason') or 'Ditolak ratu koloni.').strip()[:256], 'x_reviewed_by_partner_id': actor['partnerId']})
        return json_ok({})
