"""API JSON untuk Admin Institute — Manajemen QR Code Namlah (web app /app/).

Auth: `get_actor()` + `is_admin()` — HANYA Administrator Institute (lintas-koloni).
Ratu koloni & role lain ditolak 403 (keputusan produk 19 Nov 2026).

Publik (tanpa login): lihat `q_landing.py` — `/q/<kode>` & `/q/<kode>/image`.
"""
import logging
import re

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    is_admin,
    json_error,
    json_ok,
    read_json_body,
    service_env,
)

_logger = logging.getLogger(__name__)

_IMAGE_RE = re.compile(r'^data:image/(jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=\s]+)$')
_MAX_IMAGE_CHARS = 6_000_000  # ~4.5 MB biner
_KINDS = {'product', 'activity', 'custom', 'identity'}
_STATUSES = {'draft', 'active', 'revoked'}
_HEX_RE = re.compile(r'^#[0-9a-fA-F]{6}$')


def _base_url():
    try:
        host = request.httprequest.host_url or ''
    except Exception:
        host = ''
    return host if host.endswith('/') else host + '/'


def _qr_url(code):
    return f'{_base_url()}q/{code}'


def _parse_image(value):
    """Return (payload | None, error | None). String kosong = hapus gambar; None = tidak diubah."""
    value = (value or '').strip()
    if value == '':
        return '', None
    match = _IMAGE_RE.match(value)
    if not match:
        return None, 'Format gambar tidak dikenal (gunakan data:image/jpeg|png|webp;base64,...).'
    payload = match.group(2).replace('\n', '').replace('\r', '').replace(' ', '')
    if len(payload) > _MAX_IMAGE_CHARS:
        return None, 'Gambar terlalu besar (maks ~4.5 MB).'
    return payload, None


def _clean_text(value, max_len=600):
    return (str(value) if value is not None else '').strip()[:max_len]


def _qr_dict(rec):
    category = rec.x_category_id
    product = rec.x_product_id
    task = rec.x_task_id
    title = (rec.x_title or '').strip() or (product.name if product else '') or (task.name if task else '') or rec.x_name
    return {
        'id': rec.id,
        'name': rec.x_name or '',
        'code': rec.x_code or '',
        'url': _qr_url(rec.x_code),
        'kind': rec.x_kind or 'custom',
        'title': title,
        'body': (rec.x_body or '').strip(),
        'ctaLabel': (rec.x_cta_label or '').strip(),
        'ctaUrl': (rec.x_cta_url or '').strip(),
        'status': rec.x_status or 'draft',
        'hasImage': bool(rec.x_image),
        'scanCount': int(rec.x_scan_count or 0),
        'lastScan': rec.x_last_scan.strftime('%Y-%m-%d %H:%M:%S') if rec.x_last_scan else '',
        'categoryId': category.id if category else 0,
        'categoryName': category.name if category else '',
        'categoryColor': (category.x_color or '#1F7A4D') if category else '',
        'productId': product.id if product else 0,
        'productName': product.name if product else '',
        'productBarcode': (product.barcode or '') if product else '',
        'taskId': task.id if task else 0,
        'taskName': task.name if task else '',
        'partnerId': rec.x_partner_id.id if rec.x_partner_id else 0,
        'semutId': rec.x_semut_id or '',
        'createDate': rec.create_date.strftime('%Y-%m-%d %H:%M:%S') if rec.create_date else '',
        'writeDate': rec.write_date.strftime('%Y-%m-%d %H:%M:%S') if rec.write_date else '',
    }


def _category_dict(rec):
    return {
        'id': rec.id,
        'name': rec.name or '',
        'sequence': int(rec.sequence or 10),
        'description': (rec.description or '').strip(),
        'color': (rec.x_color or '#1F7A4D'),
        'qrCount': int(rec.qr_count or 0),
    }


def _parse_ref_ids(env, body):
    """Validasi productId / taskId; return (product, task, error)."""
    product = False
    task = False
    raw_product = body.get('productId', None)
    if raw_product not in (None, '', 0, '0'):
        try:
            pid = int(raw_product)
        except (TypeError, ValueError):
            return False, False, 'productId tidak valid.'
        product = env['product.template'].sudo().browse(pid).exists()
        if not product:
            return False, False, 'Produk tidak ditemukan.'
    raw_task = body.get('taskId', None)
    if raw_task not in (None, '', 0, '0'):
        try:
            tid = int(raw_task)
        except (TypeError, ValueError):
            return False, False, 'taskId tidak valid.'
        task = env['project.task'].sudo().browse(tid).exists()
        if not task:
            return False, False, 'Aktivitas tidak ditemukan.'
    return product, task, None


def _parse_identity_ref(env, body, require=False):
    """Validasi partnerId / semutId untuk QR kartu identitas.

    Return (partner, semut_id, error). Untuk QR non-identitas tidak wajib.
    """
    raw_partner = body.get('partnerId', None)
    partner = False
    if raw_partner not in (None, '', 0, '0'):
        try:
            pid = int(raw_partner)
        except (TypeError, ValueError):
            return False, '', 'partnerId tidak valid.'
        partner = env['res.partner'].sudo().browse(pid).exists()
        if not partner:
            return False, '', 'Partner tidak ditemukan.'

    semut_id = _clean_text(body.get('semutId'), 40).upper()
    if not semut_id and partner:
        semut_id = (partner.x_namlah_semut_id or '').strip()
    if not partner and semut_id:
        partner = env['res.partner'].sudo().search(
            [('x_namlah_semut_id', '=', semut_id)], limit=1)
    if require and (not partner or not semut_id):
        return False, '', 'Kartu identitas wajib memiliki partner dan Semut-ID.'
    return partner, semut_id, None


class NamlahQrApi(http.Controller):

    # ---------------------------------------------------------------- list
    @namlah_route('/api/qr', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def list_qr(self, q=None, category=None, kind=None, status=None, limit=500, offset=0, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh membuka Manajemen QR.')
        env = service_env()
        try:
            limit = min(max(int(limit or 500), 1), 500)
            offset = max(int(offset or 0), 0)
        except (TypeError, ValueError):
            limit, offset = 500, 0

        domain = []
        query = _clean_text(q, 120)
        if query:
            domain += ['|', '|', '|',
                       ('x_name', 'ilike', query),
                       ('x_code', 'ilike', query),
                       ('x_title', 'ilike', query),
                       ('x_body', 'ilike', query)]
        try:
            category_id = int(category) if category not in (None, '', '0') else None
        except (TypeError, ValueError):
            category_id = None
        if category_id:
            domain.append(('x_category_id', '=', category_id))
        kind_clean = (kind or '').strip().lower()
        if kind_clean and kind_clean in _KINDS:
            domain.append(('x_kind', '=', kind_clean))
        status_clean = (status or '').strip().lower()
        if status_clean and status_clean in _STATUSES:
            domain.append(('x_status', '=', status_clean))

        total = env['x_namlah.qr'].sudo().search_count(domain)
        rows = env['x_namlah.qr'].sudo().search(domain, order='id desc', limit=limit, offset=offset)
        return json_ok({'items': [_qr_dict(r) for r in rows], 'total': total})

    # ---------------------------------------------------------------- create
    @namlah_route('/api/qr', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def create_qr(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh membuat QR.')
        body = read_json_body()
        env = service_env()

        name = _clean_text(body.get('name'), 200)
        if not name:
            return json_error(400, 'Nama QR wajib diisi.')

        kind = (body.get('kind') or 'product').strip().lower()
        if kind not in _KINDS:
            return json_error(400, 'Jenis QR tidak valid (product|activity|custom|identity).')
        status = (body.get('status') or 'active').strip().lower()
        if status not in _STATUSES:
            return json_error(400, 'Status tidak valid (draft|active|revoked).')

        category = False
        raw_cat = body.get('categoryId', None)
        if raw_cat not in (None, '', 0, '0'):
            try:
                cid = int(raw_cat)
            except (TypeError, ValueError):
                return json_error(400, 'categoryId tidak valid.')
            category = env['x_namlah.qr.category'].sudo().browse(cid).exists()
            if not category:
                return json_error(400, 'Kategori tidak ditemukan.')

        product, task, err = _parse_ref_ids(env, body)
        if err:
            return json_error(400, err)

        partner, semut_id, err = _parse_identity_ref(
            env, body, require=(kind == 'identity'))
        if err:
            return json_error(400, err)

        image_payload, err = _parse_image(body.get('image'))
        if err:
            return json_error(400, err)

        cta_url = _clean_text(body.get('ctaUrl'), 1000)
        if cta_url and not (cta_url.startswith('http://') or cta_url.startswith('https://')):
            return json_error(400, 'URL tombol harus diawali http:// atau https://.')

        vals = {
            'x_name': name,
            'x_category_id': category.id if category else False,
            'x_kind': kind,
            'x_product_id': product.id if product else False,
            'x_task_id': task.id if task else False,
            'x_title': _clean_text(body.get('title'), 200),
            'x_body': _clean_text(body.get('body'), 4000),
            'x_cta_label': _clean_text(body.get('ctaLabel'), 80),
            'x_cta_url': cta_url,
            'x_status': status,
            'x_partner_id': partner.id if partner else False,
            'x_semut_id': semut_id,
        }
        if image_payload:
            vals['x_image'] = image_payload
        rec = env['x_namlah.qr'].sudo().create(vals)
        return json_ok({'item': _qr_dict(rec)}, status=201)

    # ---------------------------------------------------------------- update
    @namlah_route('/api/qr/<int:qr_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['public'], scope=['public'], justification='endpoint publik/webhook sesuai desain')
    def update_qr(self, qr_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh mengubah QR.')
        body = read_json_body()
        env = service_env()
        rec = env['x_namlah.qr'].sudo().browse(qr_id).exists()
        if not rec:
            return json_error(404, 'QR tidak ditemukan.')

        vals = {}
        if 'name' in body:
            name = _clean_text(body.get('name'), 200)
            if not name:
                return json_error(400, 'Nama QR tidak boleh kosong.')
            vals['x_name'] = name
        if 'kind' in body:
            kind = (body.get('kind') or '').strip().lower()
            if kind not in _KINDS:
                return json_error(400, 'Jenis QR tidak valid.')
            vals['x_kind'] = kind
        if 'status' in body:
            status = (body.get('status') or '').strip().lower()
            if status not in _STATUSES:
                return json_error(400, 'Status tidak valid.')
            vals['x_status'] = status
        if vals.get('x_kind', rec.x_kind) == 'identity':
            identity_body = dict(body)
            identity_body.setdefault('partnerId', rec.x_partner_id.id or 0)
            identity_body.setdefault('semutId', rec.x_semut_id or '')
            partner, semut_id, err = _parse_identity_ref(
                env, identity_body, require=True)
            if err:
                return json_error(400, err)
            vals['x_partner_id'] = partner.id
            vals['x_semut_id'] = semut_id
        if 'categoryId' in body:
            raw_cat = body.get('categoryId')
            if raw_cat in (None, '', 0, '0'):
                vals['x_category_id'] = False
            else:
                try:
                    cid = int(raw_cat)
                except (TypeError, ValueError):
                    return json_error(400, 'categoryId tidak valid.')
                category = env['x_namlah.qr.category'].sudo().browse(cid).exists()
                if not category:
                    return json_error(400, 'Kategori tidak ditemukan.')
                vals['x_category_id'] = category.id
        if 'productId' in body or 'taskId' in body:
            product, task, err = _parse_ref_ids(env, body)
            if err:
                return json_error(400, err)
            if 'productId' in body:
                vals['x_product_id'] = product.id if product else False
            if 'taskId' in body:
                vals['x_task_id'] = task.id if task else False
        if 'title' in body:
            vals['x_title'] = _clean_text(body.get('title'), 200)
        if 'body' in body:
            vals['x_body'] = _clean_text(body.get('body'), 4000)
        if 'ctaLabel' in body:
            vals['x_cta_label'] = _clean_text(body.get('ctaLabel'), 80)
        if 'ctaUrl' in body:
            cta_url = _clean_text(body.get('ctaUrl'), 1000)
            if cta_url and not (cta_url.startswith('http://') or cta_url.startswith('https://')):
                return json_error(400, 'URL tombol harus diawali http:// atau https://.')
            vals['x_cta_url'] = cta_url
        if 'image' in body:
            image_payload, err = _parse_image(body.get('image'))
            if err:
                return json_error(400, err)
            vals['x_image'] = image_payload if image_payload else False

        if vals:
            rec.write(vals)
        return json_ok({'item': _qr_dict(rec)})

    # ---------------------------------------------------------------- delete
    @namlah_route('/api/qr/<int:qr_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['public'], scope=['public'], justification='endpoint publik/webhook sesuai desain')
    def delete_qr(self, qr_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh menghapus QR.')
        env = service_env()
        rec = env['x_namlah.qr'].sudo().browse(qr_id).exists()
        if not rec:
            return json_error(404, 'QR tidak ditemukan.')
        rec.unlink()
        return json_ok({'deleted': qr_id})

    # ------------------------------------------------------- categories CRUD
    @namlah_route('/api/qr/categories', type='http', auth='none', methods=['GET'], csrf=False, peran=['public'], scope=['public'], justification='endpoint publik/webhook sesuai desain')
    def list_qr_categories(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh membuka kategori QR.')
        env = service_env()
        rows = env['x_namlah.qr.category'].sudo().search([], order='sequence, name')
        return json_ok({'items': [_category_dict(r) for r in rows]})

    @namlah_route('/api/qr/categories', type='http', auth='none', methods=['POST'], csrf=False, peran=['public'], scope=['public'], justification='endpoint publik/webhook sesuai desain')
    def create_qr_category(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh membuat kategori QR.')
        body = read_json_body()
        env = service_env()
        name = _clean_text(body.get('name'), 120)
        if not name:
            return json_error(400, 'Nama kategori wajib diisi.')
        color = (body.get('color') or '#1F7A4D').strip()
        if not _HEX_RE.match(color):
            color = '#1F7A4D'
        try:
            sequence = int(body.get('sequence') or 10)
        except (TypeError, ValueError):
            sequence = 10
        rec = env['x_namlah.qr.category'].sudo().create({
            'name': name,
            'sequence': sequence,
            'description': _clean_text(body.get('description'), 200),
            'x_color': color,
        })
        return json_ok({'item': _category_dict(rec)}, status=201)

    @namlah_route('/api/qr/categories/<int:category_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['public'], scope=['public'], justification='endpoint publik/webhook sesuai desain')
    def update_qr_category(self, category_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh mengubah kategori QR.')
        body = read_json_body()
        env = service_env()
        rec = env['x_namlah.qr.category'].sudo().browse(category_id).exists()
        if not rec:
            return json_error(404, 'Kategori tidak ditemukan.')
        vals = {}
        if 'name' in body:
            name = _clean_text(body.get('name'), 120)
            if not name:
                return json_error(400, 'Nama kategori tidak boleh kosong.')
            vals['name'] = name
        if 'description' in body:
            vals['description'] = _clean_text(body.get('description'), 200)
        if 'color' in body:
            color = (body.get('color') or '').strip()
            if _HEX_RE.match(color):
                vals['x_color'] = color
        if 'sequence' in body:
            try:
                vals['sequence'] = int(body.get('sequence'))
            except (TypeError, ValueError):
                return json_error(400, 'sequence tidak valid.')
        if vals:
            rec.write(vals)
        return json_ok({'item': _category_dict(rec)})

    @namlah_route('/api/qr/categories/<int:category_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['public'], scope=['public'], justification='endpoint publik/webhook sesuai desain')
    def delete_qr_category(self, category_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh menghapus kategori QR.')
        env = service_env()
        rec = env['x_namlah.qr.category'].sudo().browse(category_id).exists()
        if not rec:
            return json_error(404, 'Kategori tidak ditemukan.')
        rec.unlink()  # x_category_id ondelete='set null' → QR tetap ada, tanpa kategori
        return json_ok({'deleted': category_id})
