"""API JSON untuk Admin Institute — Manajemen QR Code Namlah (web app /app/).

Auth: `get_actor()` + `is_admin()` — HANYA Administrator Institute (lintas-koloni).
Ratu koloni & role lain ditolak 403 (keputusan produk 19 Nov 2026).

Publik (tanpa login): lihat `q_landing.py` — `/q/<kode>` & `/q/<kode>/image`.
Scan untuk semua peran login: `qr_resolve.py` — `/api/qr/resolve`.
"""
import csv
import io
import json
import logging
import re
from datetime import datetime

from odoo import http
from .route_compat import namlah_route
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    is_admin,
    json_error,
    json_ok,
    read_json_body,
    service_env,
)

from .identity_shared import (
    access_tier,
    can_view_transactions,
    field,
    is_role_qr,
    landing_blocks,
    normalize_identity_key,
    owner_transaction_count,
    owner_transactions,
    qr_snapshot,
)
from ..models.x_namlah_qr import active_membership_for_partner, membership_role_access, role_identity_key

_logger = logging.getLogger(__name__)

_IMAGE_RE = re.compile(r'^data:image/(jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=\s]+)$')
_RAW_B64_RE = re.compile(r'^[A-Za-z0-9+/=\s]+$')
_MAX_IMAGE_CHARS = 6_000_000  # ~4.5 MB biner
_MAX_IMAGES = 8
_MAX_CAPTION = 120
_KINDS = {'product', 'activity', 'custom', 'identity', 'identity_role'}
_IDENTITY_TYPES = {'semut', 'product', 'serial', 'activity', 'custom', 'role'}
_BLOCK_TYPES = {'text', 'image', 'spec', 'transaction'}
_STATUSES = {'draft', 'active', 'revoked'}
_HEX_RE = re.compile(r'^#[0-9a-fA-F]{6}$')

_KIND_TO_IDENTITY = {
    'identity': 'semut',
    'identity_role': 'role',
    'product': 'product',
    'activity': 'activity',
    'custom': 'custom',
}


# ---------------------------------------------------------------- utilities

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
    value = str(value or '').strip()
    if value == '':
        return '', None
    if value.startswith('data:'):
        match = _IMAGE_RE.match(value)
        if not match:
            return None, 'Format gambar tidak dikenal (gunakan data:image/jpeg|png|webp;base64,...).'
        payload = match.group(2)
    else:
        # Klien Flutter mengirim base64 mentah untuk galeri foto.
        if not _RAW_B64_RE.match(value):
            return None, 'Format gambar tidak dikenal (base64 atau data URI diperlukan).'
        payload = value
    payload = payload.replace('\n', '').replace('\r', '').replace(' ', '')
    if not payload:
        return None, 'Isi gambar kosong.'
    if len(payload) > _MAX_IMAGE_CHARS:
        return None, 'Gambar terlalu besar (maks ~4.5 MB).'
    return payload, None


def _clean_text(value, max_len=600):
    return (str(value) if value is not None else '').strip()[:max_len]


def _as_bool(value):
    if isinstance(value, bool):
        return value
    return str(value or '').strip().lower() in ('1', 'true', 'yes', 'on')


def _has_field(model, name):
    return name in getattr(model, '_fields', {})


def _qr_dict(rec):
    """Payload kanonik dari model + field kompatibilitas untuk klien lama."""
    item = dict(qr_snapshot(rec) or {})
    # Snapshot membawa string JSON mentah; helper menerima list ATAU string JSON
    # dan mengembalikan list blok bersih untuk form edit.
    item['landingBlocks'] = landing_blocks(
        item.get('landingBlocks', field(rec, 'x_landing_blocks', '')))
    category = field(rec, 'x_category_id', False)
    product = field(rec, 'x_product_id', False)
    task = field(rec, 'x_task_id', False)
    item.setdefault('id', rec.id)
    item.setdefault('name', field(rec, 'x_name', '') or '')
    item.setdefault('code', field(rec, 'x_code', '') or '')
    item.setdefault('url', _qr_url(item.get('code') or ''))
    item.setdefault('kind', field(rec, 'x_kind', 'custom') or 'custom')
    item.setdefault('status', field(rec, 'x_status', 'draft') or 'draft')
    item.setdefault('title', field(rec, 'x_title', '') or '')
    item.setdefault('body', field(rec, 'x_body', '') or '')
    item.setdefault('hasImage', bool(field(rec, 'x_image', False)))
    item.setdefault('categoryId', category.id if category else 0)
    item.setdefault('productId', product.id if product else 0)
    item.setdefault('taskId', task.id if task else 0)
    item.setdefault('partnerId', field(rec, 'x_partner_id', False).id if field(rec, 'x_partner_id', False) else 0)
    item.setdefault('semutId', field(rec, 'x_semut_id', '') or '')
    item.setdefault('scanCount', int(field(rec, 'x_scan_count', 0) or 0))
    item.setdefault('showTransactions', bool(field(rec, 'x_show_transactions', False)))
    item.setdefault('transactionLimit', int(field(rec, 'x_transaction_limit', 5) or 5))
    item.setdefault('identityType', field(rec, 'x_identity_type', '') or '')
    item.setdefault('identityKey', field(rec, 'x_identity_key', '') or '')
    item.setdefault('ownerPartnerId', field(rec, 'x_owner_partner_id', False).id if field(rec, 'x_owner_partner_id', False) else 0)
    item.setdefault('ownerSemutId', field(rec, 'x_owner_semut_id', '') or '')
    item.setdefault('images', [])
    # Field lama yang dipakai QR manager / form saat ini.
    item.setdefault('categoryName', category.name if category else '')
    item.setdefault('categoryColor', (field(category, 'x_color', '#1F7A4D') or '#1F7A4D') if category else '')
    item.setdefault('productName', product.name if product else '')
    item.setdefault('productBarcode', (field(product, 'barcode', '') or '') if product else '')
    item.setdefault('taskName', task.name if task else '')
    item.setdefault('ctaLabel', field(rec, 'x_cta_label', '') or '')
    item.setdefault('ctaUrl', field(rec, 'x_cta_url', '') or '')
    item.setdefault('lastScan', field(rec, 'x_last_scan', False).strftime('%Y-%m-%d %H:%M:%S') if field(rec, 'x_last_scan', False) else '')
    item.setdefault('createDate', rec.create_date.strftime('%Y-%m-%d %H:%M:%S') if rec.create_date else '')
    item.setdefault('writeDate', rec.write_date.strftime('%Y-%m-%d %H:%M:%S') if rec.write_date else '')
    return item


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
    if not semut_id and partner and _has_field(partner, 'x_namlah_semut_id'):
        semut_id = (partner.x_namlah_semut_id or '').strip()
    if not partner and semut_id and _has_field(env['res.partner'], 'x_namlah_semut_id'):
        partner = env['res.partner'].sudo().search(
            [('x_namlah_semut_id', '=', semut_id)], limit=1)
    if require and (not partner or not semut_id):
        return False, '', 'Kartu identitas wajib memiliki partner dan Semut-ID.'
    return partner, semut_id, None


def _active_semut_membership(env, body, partner, semut_id, current=None):
    """Gate ADR-002 D3/D7 untuk QR Semut-ID: wajib membership aktif.

    `membershipId` bila dikirim dipakai; bila tidak, membership dicari dari
    partnerId/semutId. Keduanya tetap divalidasi `membership_role_access()`
    (status active, x_active, renewal/valid_until). Return (membership, error).
    """
    raw_membership = body.get('membershipId')
    if raw_membership in (None, '', 0, '0'):
        current_membership = field(current, 'x_membership_id', False) if current else False
        raw_membership = current_membership.id if current_membership else 0
    if raw_membership not in (None, '', 0, '0'):
        try:
            membership_id = int(raw_membership)
        except (TypeError, ValueError):
            return False, 'membershipId tidak valid.'
        membership = env['x_namlah.membership'].sudo().browse(membership_id).exists()
        if not membership:
            return False, 'Membership tidak ditemukan.'
    else:
        membership = active_membership_for_partner(env, partner, semut_id)
    if not membership:
        return False, ('Semut-ID hanya untuk membership aktif '
                       '(tidak ada membership untuk partner/Semut-ID ini).')

    allowed, reason = membership_role_access(membership)
    status = str(field(membership, 'x_status', '') or '').strip().lower()
    if status != 'active' or not allowed:
        return False, f'Semut-ID hanya untuk membership aktif ({status or reason}).'

    # QR Semut-ID harus terikat ke membership orang yang sama — jangan pakai
    # membership aktif milik partner lain hanya karena admin mengirim ID-nya.
    membership_partner = field(membership, 'x_partner_id', False)
    if membership_partner and partner and membership_partner.id != partner.id:
        return False, 'Membership tidak cocok dengan partner/Semut-ID yang diberikan.'
    membership_semut = _clean_text(field(membership, 'x_semut_id', ''), 40).upper()
    if membership_semut and semut_id and membership_semut != semut_id:
        return False, 'Membership tidak cocok dengan partner/Semut-ID yang diberikan.'
    return membership, None


def _parse_landing_blocks(value):
    blocks = landing_blocks(value)
    if not blocks:
        return [], None
    cleaned = []
    for block in blocks:
        btype = str(block.get('type') or '').strip().lower()
        if btype not in _BLOCK_TYPES:
            return None, 'Jenis blok landing tidak dikenal (text|image|spec|transaction).'
        item = {'type': btype}
        limits = {'title': 120, 'caption': _MAX_CAPTION, 'name': 120,
                  'value': 500, 'text': 4000, 'url': 1000}
        for key in ('title', 'text', 'caption', 'imageId', 'url', 'name', 'value'):
            if key in block:
                item[key] = _clean_text(block.get(key), limits.get(key, 500))
        if btype == 'spec':
            raw_spec = block.get('items') or block.get('rows') or block.get('values') or []
            if isinstance(raw_spec, dict):
                raw_spec = [{'name': key, 'value': val} for key, val in raw_spec.items()]
            if not isinstance(raw_spec, list):
                raw_spec = []
            rows = []
            for row in raw_spec[:20]:
                if isinstance(row, dict):
                    rows.append({
                        'name': _clean_text(row.get('name'), 120),
                        'value': _clean_text(row.get('value'), 500),
                    })
            item['items'] = rows
        cleaned.append(item)
    return cleaned, None


def _blocks_write_value(env, blocks):
    model = env['x_namlah.qr'].sudo()
    if not _has_field(model, 'x_landing_blocks'):
        return None
    if model._fields['x_landing_blocks'].type == 'json':
        return blocks
    return json.dumps(blocks, ensure_ascii=False)


def _parse_gallery(value):
    """Return (rows | None, error | None). `None` berarti tidak dikirim."""
    if value is None:
        return None, None
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        return None, '`images` harus berupa daftar foto.'
    if len(value) > _MAX_IMAGES:
        return None, f'Maksimal {_MAX_IMAGES} foto per QR.'
    rows = []
    any_cover = False
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            return None, 'Setiap foto harus berupa objek JSON.'
        raw = item.get('base64', item.get('image', item.get('data')))
        payload, err = _parse_image(raw)
        if err:
            return None, f'Foto {index + 1}: {err}'
        if payload == '':
            continue
        if not payload:
            return None, f'Foto {index + 1} belum memiliki base64.'
        try:
            sequence = int(item.get('sequence') or ((index + 1) * 10))
        except (TypeError, ValueError):
            sequence = (index + 1) * 10
        is_cover = bool(item.get('isCover', False))
        any_cover = any_cover or is_cover
        rows.append({
            'x_image': payload,
            'x_caption': _clean_text(item.get('caption'), _MAX_CAPTION),
            'x_sequence': sequence,
            'x_is_cover': is_cover,
        })
    if rows and not any_cover:
        rows[0]['x_is_cover'] = True
    return rows, None


def _role_identity_vals(env, body, current=None):
    """Validasi QR role (ADR-002 D7): membershipId + kunci `<role>@<koloni>`.

    QR role TIDAK menyimpan partner/Semut-ID — privacy by design.
    Return (vals, error).
    """
    model = env['x_namlah.qr'].sudo()
    if not _has_field(model, 'x_membership_id') or not _has_field(model, 'x_role_code'):
        return {}, 'Model QR belum mendukung QR role; lakukan update modul namlah_qr.'

    raw_membership = body.get('membershipId')
    if raw_membership in (None, '', 0, '0'):
        current_membership = field(current, 'x_membership_id', False) if current else False
        raw_membership = current_membership.id if current_membership else 0
    try:
        membership_id = int(raw_membership)
    except (TypeError, ValueError):
        return {}, 'membershipId tidak valid.'
    if not membership_id:
        return {}, 'QR role wajib memiliki membershipId.'
    membership = env['x_namlah.membership'].sudo().browse(membership_id).exists()
    if not membership:
        return {}, 'Membership tidak ditemukan.'
    # ADR-002 D3/D7: QR role hanya boleh terbit untuk membership aktif. Scan
    # memang menurunkan tier bila status berubah, tetapi jalur admin tidak boleh
    # menerbitkan QR role baru dari pendaftaran pending/rejected/blocked.
    allowed, reason = membership_role_access(membership)
    status = str(field(membership, 'x_status', '') or '').strip().lower()
    if status != 'active' or not allowed:
        return {}, f'QR role hanya untuk membership aktif ({status or reason}).'

    # ADR-002 D7: role/koloni kanonik HANYA dari membership aktif. Body klien
    # tidak boleh menimpa nilai membership, termasuk lewat identityKey.
    role_code = _clean_text(field(membership, 'x_role_code', ''), 40)
    koloni_code = _clean_text(field(membership, 'x_koloni_code', ''), 40)
    expected = role_identity_key(role_code, koloni_code)
    if not expected:
        return {}, 'Role/koloni pada membership belum lengkap.'

    raw_key = body.get('identityKey')
    if raw_key in (None, ''):
        raw_key = field(current, 'x_identity_key', '') if current else ''
    if raw_key not in (None, ''):
        key = normalize_identity_key(env, raw_key, 'role')
        if key != expected:
            return {}, f'Kunci role harus <roleCode>@<koloniCode> ({expected}).'
    else:
        key = expected

    duplicate_domain = [('x_identity_type', '=', 'role'), ('x_identity_key', '=', key)]
    if current:
        duplicate_domain.append(('id', '!=', current.id))
    if model.search_count(duplicate_domain):
        return {}, 'Kunci role ini sudah dipakai QR lain.'

    vals = {
        'x_identity_type': 'role',
        'x_identity_key': key,
        'x_role_code': role_code.upper(),
        'x_membership_id': membership_id,
        'x_ref': f'x_namlah.membership,{membership_id}',
        # Tidak ada data pribadi pada QR role.
        'x_partner_id': False,
        'x_semut_id': False,
        'x_owner_partner_id': False,
        'x_owner_semut_id': False,
        'x_kind': 'identity_role',
    }
    return vals, None


def _identity_vals(env, body, kind, current=None, require=False):
    """Val dari field identitas/owner/landing. Return (vals, error)."""
    vals = {}
    model = env['x_namlah.qr'].sudo()

    requested_type = str(body.get('identityType')
                         or (field(current, 'x_identity_type', '') if current else '')
                         or _KIND_TO_IDENTITY.get(kind, 'custom')).strip().lower()
    if requested_type == 'role':
        return _role_identity_vals(env, body, current=current)
    require_semut = requested_type == 'semut'

    current_partner = field(current, 'x_partner_id', False) if current else False
    current_semut = field(current, 'x_semut_id', '') if current else ''

    # partnerId / semutId: wajib untuk QR Semut-ID / identity, opsional untuk
    # QR produk, serial, aktivitas, dan kustom.
    if require or require_semut or 'partnerId' in body or 'semutId' in body:
        identity_body = dict(body)
        identity_body.setdefault('partnerId', current_partner.id if current_partner else 0)
        identity_body.setdefault('semutId', current_semut)
        partner, semut_id, err = _parse_identity_ref(
            env, identity_body, require=require or require_semut)
        if err:
            return {}, err
        vals['x_partner_id'] = partner.id if partner else False
        vals['x_semut_id'] = semut_id
    else:
        partner = current_partner
        semut_id = current_semut

    # Pemilik QR = sumber transaksi. Identity otomatis memakai partner/semutnya.
    owner_semut = _clean_text(body.get('ownerSemutId'), 40).upper()
    if not owner_semut and current:
        owner_semut = field(current, 'x_owner_semut_id', '') or ''
    if not owner_semut and (require or require_semut or semut_id):
        owner_semut = semut_id
    owner_partner = partner if (require or require_semut
                                or 'partnerId' in body or 'semutId' in body) else (
        field(current, 'x_owner_partner_id', False) if current else False)
    if not owner_partner and current:
        owner_partner = field(current, 'x_owner_partner_id', False) or False
    if _has_field(model, 'x_owner_partner_id') and (owner_partner or 'ownerSemutId' in body):
        vals['x_owner_partner_id'] = owner_partner.id if owner_partner else False
    if _has_field(model, 'x_owner_semut_id') and (owner_semut or 'ownerSemutId' in body):
        vals['x_owner_semut_id'] = owner_semut

    # Jenis + kunci identitas kanonik, dicek duplikat sebelum create/write.
    raw_type = body.get('identityType')
    if raw_type in (None, ''):
        raw_type = field(current, 'x_identity_type', '') if current else ''
    if raw_type in (None, ''):
        raw_type = _KIND_TO_IDENTITY.get(kind, 'custom')
    identity_type = str(raw_type or '').strip().lower()
    if identity_type not in _IDENTITY_TYPES:
        return {}, 'Jenis identitas tidak valid (semut|product|serial|activity|custom).'
    if _has_field(model, 'x_identity_type'):
        vals['x_identity_type'] = identity_type

    # ADR-002 D3/D7: penerbitan Semut-ID oleh admin (POST/PATCH) tidak boleh
    # mendahului aktivasi membership. QR produk/serial/activity/custom tidak
    # terkena gate ini; QR role sudah lewat `_role_identity_vals()`.
    if identity_type == 'semut':
        membership, err = _active_semut_membership(
            env, body, partner, semut_id, current=current)
        if err:
            return {}, err
        if _has_field(model, 'x_membership_id'):
            vals['x_membership_id'] = membership.id

    raw_key = body.get('identityKey')
    if raw_key in (None, ''):
        raw_key = field(current, 'x_identity_key', '') if current else ''
    if raw_key not in (None, ''):
        identity_key = normalize_identity_key(env, raw_key, identity_type)
        if _has_field(model, 'x_identity_key'):
            vals['x_identity_key'] = identity_key
            if _has_field(model, 'x_identity_type'):
                duplicate_domain = [
                    ('x_identity_type', '=', identity_type),
                    ('x_identity_key', '=', identity_key),
                ]
            else:
                duplicate_domain = [('x_identity_key', '=', identity_key)]
            if current:
                duplicate_domain.append(('id', '!=', current.id))
            if model.search_count(duplicate_domain):
                return {}, 'Kunci identitas ini sudah dipakai QR lain.'

    if 'showTransactions' in body and _has_field(model, 'x_show_transactions'):
        vals['x_show_transactions'] = _as_bool(body.get('showTransactions'))
    if 'transactionLimit' in body and _has_field(model, 'x_transaction_limit'):
        try:
            limit = int(body.get('transactionLimit') or 0)
        except (TypeError, ValueError):
            return {}, 'transactionLimit tidak valid.'
        vals['x_transaction_limit'] = min(max(limit, 0), 20)
    if 'landingBlocks' in body and _has_field(model, 'x_landing_blocks'):
        blocks, err = _parse_landing_blocks(body.get('landingBlocks'))
        if err:
            return {}, err
        vals['x_landing_blocks'] = _blocks_write_value(env, blocks or [])
    return vals, None


class NamlahQrApi(http.Controller):

    # ---------------------------------------------------------------- list
    @namlah_route('/api/qr', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def list_qr(self, q=None, category=None, kind=None, status=None, limit=500, offset=0,
                identityType=None, identityKey=None, ownerSemutId=None, membershipId=None,
                 includeRevoked=False, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh membuka Manajemen QR.')
        env = service_env()
        try:
            limit = min(max(int(limit or 500), 1), 500)
            offset = max(int(offset or 0), 0)
        except (TypeError, ValueError):
            limit, offset = 500, 0

        model = env['x_namlah.qr'].sudo()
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

        identity_type = (identityType or '').strip().lower()
        if identity_type:
            if identity_type not in _IDENTITY_TYPES:
                return json_error(400, 'identityType tidak valid.')
            domain.append(('x_identity_type', '=', identity_type)
                          if _has_field(model, 'x_identity_type') else ('id', '=', 0))
        identity_key = normalize_identity_key(env, identityKey, identity_type or None)
        if identity_key:
            domain.append(('x_identity_key', '=', identity_key)
                          if _has_field(model, 'x_identity_key') else ('id', '=', 0))
        owner_semut = _clean_text(ownerSemutId, 40).upper()
        if owner_semut:
            domain.append(('x_owner_semut_id', '=', owner_semut)
                          if _has_field(model, 'x_owner_semut_id') else ('id', '=', 0))
        if membershipId not in (None, '', 0, '0'):
            try:
                membership_value = int(membershipId)
            except (TypeError, ValueError):
                return json_error(400, 'membershipId tidak valid.')
            domain.append(('x_membership_id', '=', membership_value)
                          if _has_field(model, 'x_membership_id') else ('id', '=', 0))

        status_clean = (status or '').strip().lower()
        if status_clean and status_clean in _STATUSES:
            domain.append(('x_status', '=', status_clean))
        elif not _as_bool(includeRevoked):
            domain.append(('x_status', '!=', 'revoked'))

        total = model.search_count(domain)
        rows = model.search(domain, order='id desc', limit=limit, offset=offset)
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

        kind = str(body.get('kind') or 'product').strip().lower()
        if kind not in _KINDS:
            return json_error(400, 'Jenis QR tidak valid (product|activity|custom|identity).')
        status = str(body.get('status') or 'active').strip().lower()
        if status not in _STATUSES:
            return json_error(400, 'Status tidak valid (draft|active|revoked).')
        if status == 'revoked':
            return json_error(400, 'QR baru tidak boleh dibuat langsung dalam status revoked; gunakan Cabut setelah tersimpan.')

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

        identity_vals, err = _identity_vals(env, body, kind, require=(kind == 'identity'))
        if err:
            return json_error(400, err)

        image_payload, err = _parse_image(body.get('image'))
        if err:
            return json_error(400, err)

        gallery, err = _parse_gallery(body.get('images'))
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
        }
        vals.update(identity_vals)
        if image_payload:
            vals['x_image'] = image_payload
        elif gallery:
            cover = next((row for row in gallery if row['x_is_cover']), gallery[0])
            vals['x_image'] = cover['x_image']
        if gallery and _has_field(env['x_namlah.qr'], 'x_image_ids'):
            vals['x_image_ids'] = [(0, 0, row) for row in gallery]

        try:
            rec = env['x_namlah.qr'].sudo().create(vals)
        except Exception as exc:
            _logger.warning('Gagal membuat QR: %s', exc)
            return json_error(400, str(exc).strip() or 'Data QR tidak valid.')
        return json_ok({'item': _qr_dict(rec)}, status=201)

    # ---------------------------------------------------------------- update
    @namlah_route('/api/qr/<int:qr_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def update_qr(self, qr_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh mengubah QR.')
        body = read_json_body()
        env = service_env()
        rec = env['x_namlah.qr'].sudo().browse(qr_id).exists()
        if not rec:
            return json_error(404, 'QR tidak ditemukan.')
        # Pencabutan bersifat final: tidak ada reaktivasi / edit kembali.
        if field(rec, 'x_status', '') == 'revoked':
            return json_error(409, 'QR ini sudah dicabut permanen dan tidak dapat diubah.')
        if 'status' in body and str(body.get('status') or '').strip().lower() == 'revoked':
            return json_error(409, 'Gunakan endpoint /api/qr/<id>/revoke untuk mencabut QR.')

        vals = {}
        if 'name' in body:
            name = _clean_text(body.get('name'), 200)
            if not name:
                return json_error(400, 'Nama QR tidak boleh kosong.')
            vals['x_name'] = name
        if 'kind' in body:
            kind = str(body.get('kind') or '').strip().lower()
            if kind not in _KINDS:
                return json_error(400, 'Jenis QR tidak valid.')
            vals['x_kind'] = kind
        if 'status' in body:
            status = str(body.get('status') or '').strip().lower()
            if status not in _STATUSES:
                return json_error(400, 'Status tidak valid.')
            vals['x_status'] = status

        effective_kind = vals.get('x_kind', field(rec, 'x_kind', 'custom'))
        identity_vals, err = _identity_vals(
            env, body, effective_kind, current=rec,
            require=effective_kind == 'identity')
        if err:
            return json_error(400, err)
        vals.update(identity_vals)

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

        gallery, err = _parse_gallery(body.get('images'))
        if err:
            return json_error(400, err)
        if 'image' in body:
            image_payload, err = _parse_image(body.get('image'))
            if err:
                return json_error(400, err)
            # `image:''` tetap menghapus cover, walaupun galeri ikut dikirim.
            vals['x_image'] = image_payload if image_payload else False
        elif gallery is not None:
            if gallery:
                cover = next((row for row in gallery if row['x_is_cover']), gallery[0])
                vals['x_image'] = cover['x_image']
            elif 'images' in body:
                vals['x_image'] = False
        if gallery is not None and _has_field(env['x_namlah.qr'], 'x_image_ids'):
            vals['x_image_ids'] = [(5, 0, 0)] + [(0, 0, row) for row in gallery]

        if vals:
            try:
                rec.write(vals)
            except Exception as exc:
                _logger.warning('Gagal mengubah QR %s: %s', qr_id, exc)
                return json_error(400, str(exc).strip() or 'Data QR tidak valid.')
        return json_ok({'item': _qr_dict(rec)})

    # ---------------------------------------------------------- transaksi
    @namlah_route('/api/qr/<int:qr_id>/transactions', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def qr_transactions(self, qr_id, limit=5, **_):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        rec = env['x_namlah.qr'].sudo().browse(qr_id).exists()
        if not rec:
            return json_error(404, 'QR tidak ditemukan.')
        if is_role_qr(rec):
            # ADR-002 D7: QR role tidak pernah membuka transaksi pribadi.
            return json_error(403, 'QR role tidak menyediakan transaksi pribadi.')
        tier = access_tier(actor, rec)
        if not can_view_transactions(tier):
            return json_error(403, 'Transaksi pemilik hanya tersedia untuk tier ops|owner|admin.')
        try:
            limit = min(max(int(limit or 5), 1), 20)
        except (TypeError, ValueError):
            limit = 5
        partner = field(rec, 'x_owner_partner_id', False) or field(rec, 'x_partner_id', False)
        semut_id = field(rec, 'x_owner_semut_id', '') or field(rec, 'x_semut_id', '') or ''
        items = owner_transactions(partner, semut_id, limit, env=env)
        total = owner_transaction_count(partner, semut_id, env=env)
        return json_ok({'total': total, 'items': items})

    # ------------------------------------------------------------- revoke
    @namlah_route('/api/qr/<int:qr_id>/revoke', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def revoke_qr(self, qr_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh mencabut QR.')
        env = service_env()
        rec = env['x_namlah.qr'].sudo().browse(qr_id).exists()
        if not rec:
            return json_error(404, 'QR tidak ditemukan.')
        if field(rec, 'x_status', '') == 'revoked':
            return json_error(409, 'QR ini sudah dicabut permanen.')
        try:
            rec.sudo().action_revoke()  # final, menulis x_revoked_at / x_revoked_by_id
        except Exception as exc:
            _logger.warning('Gagal mencabut QR %s: %s', qr_id, exc)
            return json_error(400, str(exc).strip() or 'Gagal mencabut QR.')
        return json_ok({'item': _qr_dict(rec)})

    # ----------------------------------------------------- identity lookup
    @namlah_route('/api/qr/identity/lookup', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def lookup_identity(self, semutId=None, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh mencari identitas QR.')
        clean = _clean_text(semutId, 40).upper()
        if not clean:
            return json_error(400, 'semutId wajib diisi.')
        env = service_env()
        if not _has_field(env['res.partner'], 'x_namlah_semut_id'):
            return json_error(422, 'Field Semut-ID belum tersedia di partner.')
        partner = env['res.partner'].sudo().search(
            [('x_namlah_semut_id', '=', clean)], limit=1)
        if not partner:
            return json_error(404, 'Semut-ID tidak ditemukan.')
        rec = env['x_namlah.qr'].sudo()._ensure_identity_qr(partner)
        if not rec:
            return json_error(422, 'Partner belum memiliki Semut-ID yang aktif.')
        if field(rec, 'x_status', '') == 'revoked':
            return json_error(410, 'QR identitas ini sudah dicabut permanen.')
        return json_ok({'item': _qr_dict(rec)})

    # -------------------------------------------------------------- export
    @namlah_route('/api/qr/export', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def export_registry(self, format='csv', **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh mengekspor registry QR.')
        fmt = str(format or 'csv').strip().lower()
        if fmt not in ('csv', 'json'):
            return json_error(400, 'format harus csv atau json.')
        env = service_env()
        rows = []
        for rec in env['x_namlah.qr'].sudo().search([], order='id desc'):
            snap = qr_snapshot(rec)
            rows.append({
                'code': snap.get('code') or field(rec, 'x_code', '') or '',
                'identityType': snap.get('identityType') or field(rec, 'x_identity_type', '') or '',
                'identityKey': snap.get('identityKey') or field(rec, 'x_identity_key', '') or '',
                'owner': snap.get('ownerSemutId') or snap.get('semutId') or '',
                'status': snap.get('status') or field(rec, 'x_status', '') or '',
                'scanCount': int(snap.get('scanCount') or 0),
            })
        stamp = datetime.utcnow().strftime('%Y%m%d')
        if fmt == 'json':
            filename = f'namlah-qr-registry-{stamp}.json'
            mime = 'application/json; charset=utf-8'
            content = json.dumps(rows, ensure_ascii=False, indent=2)
        else:
            filename = f'namlah-qr-registry-{stamp}.csv'
            mime = 'text/csv; charset=utf-8'
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow(['Kode', 'Jenis', 'Kunci Identitas', 'Pemilik', 'Status', 'Jumlah Scan'])
            for row in rows:
                writer.writerow([
                    row['code'], row['identityType'], row['identityKey'],
                    row['owner'], row['status'], row['scanCount'],
                ])
            content = buffer.getvalue()
        # Bukan attachment: Flutter menyimpan `content` langsung ke storage.
        return json_ok({'filename': filename, 'mime': mime, 'content': content})

    # ---------------------------------------------------------------- delete
    @namlah_route('/api/qr/<int:qr_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['member'], scope=['koloni'])
    def delete_qr(self, qr_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh menghapus QR.')
        env = service_env()
        rec = env['x_namlah.qr'].sudo().browse(qr_id).exists()
        if not rec:
            return json_error(404, 'QR tidak ditemukan.')
        if field(rec, 'x_status', '') == 'revoked':
            return json_error(409, 'QR yang sudah dicabut permanen tidak dapat dihapus.')
        rec.unlink()
        return json_ok({'deleted': qr_id})

    # ------------------------------------------------------- categories CRUD
    @namlah_route('/api/qr/categories', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def list_qr_categories(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh membuka kategori QR.')
        env = service_env()
        rows = env['x_namlah.qr.category'].sudo().search([], order='sequence, name')
        return json_ok({'items': [_category_dict(r) for r in rows]})

    @namlah_route('/api/qr/categories', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def create_qr_category(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh membuat kategori QR.')
        body = read_json_body()
        env = service_env()
        name = _clean_text(body.get('name'), 120)
        if not name:
            return json_error(400, 'Nama kategori wajib diisi.')
        color = str(body.get('color') or '#1F7A4D').strip()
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

    @namlah_route('/api/qr/categories/<int:category_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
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
            color = str(body.get('color') or '').strip()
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

    @namlah_route('/api/qr/categories/<int:category_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['member'], scope=['koloni'])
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
