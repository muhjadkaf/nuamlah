"""API JSON Admin Institute — Namlah QR Trace (serial produk + karton/koli + ledger).

Auth: `get_actor()` + `is_admin()` — HANYA Administrator Institute (pola sama
dengan `namlah_qr`). Ratu koloni ditolak 403 untuk endpoint admin.

ADR-002 §11.1: pemilik koloni kanonik = `hr.department` +
`x_namlah_koloni_code`. Input `toCompanyId`/`x_owner_company_id` dan field
mirror company hanya ADR-002 §7.5 transitional (satu ledger Yayasan), dipakai
sebagai sumber backfill/kompatibilitas, BUKAN pembeda koloni aktif.
Sunset mirror: 2026-12-31 setelah verifikasi staging.
"""
import logging
from datetime import datetime, timedelta

from odoo import fields
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo import http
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

_OWNER_KINDS = {'partner', 'koloni', 'konsumen'}
_UNIT_STATUSES = ['in_stock', 'in_transit', 'on_display', 'sold', 'expired', 'disposed', 'returned']
TERMINAL_STATUSES = ('sold', 'disposed')
_MAX_GENERATE = 2000
_MAX_BULK = 5000


def _actor_partner_id(actor):
    partner_id = (actor or {}).get('partnerId')
    return int(partner_id) if partner_id else False


def _actor_partner_name(env, actor):
    partner_id = _actor_partner_id(actor)
    if not partner_id:
        return ''
    partner = env['res.partner'].sudo().browse(partner_id).exists()
    return partner.name if partner else ''


def _parse_date(value):
    if not value:
        return False
    try:
        return fields.Date.from_string(str(value)[:10])
    except Exception:
        return False


def _to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_bool(value):
    return str(value or '').strip().lower() in ('1', 'true', 'yes', 'on')


def _base_url():
    try:
        host = request.httprequest.host_url or ''
    except Exception:
        host = ''
    return host if host.endswith('/') else host + '/'


def _unit_dict(rec, include_ledger=False, ledger_limit=20):
    batch = rec.batch_id
    expiry = batch.x_expiry_date
    days_left = (expiry - fields.Date.today()).days if expiry else None
    item = {
        'id': rec.id,
        'serial': rec.x_serial or '',
        'seq': int(rec.x_seq or 0),
        'batchId': batch.id if batch else 0,
        'batchCode': batch.x_code if batch else '',
        'factory': batch.x_factory_partner_id.name if batch and batch.x_factory_partner_id else '',
        'product': batch.x_product_id.name if batch and batch.x_product_id else '',
        'cartonId': rec.x_carton_id.id if rec.x_carton_id else 0,
        'cartonCode': rec.x_carton_id.x_code if rec.x_carton_id else '',
        'ownerKind': rec.x_owner_kind or '',
        'ownerName': rec.owner_label(),
        'ownerPartnerId': rec.x_owner_partner_id.id if rec.x_owner_partner_id else 0,
        'ownerDepartmentId': rec.x_owner_department_id.id if rec.x_owner_department_id else 0,
        'ownerKoloniCode': rec.x_owner_koloni_code or '',
        'ownerDepartmentName': rec.x_owner_department_id.name if rec.x_owner_department_id else '',
        # ADR-002 §7.5 transitional: legacy mirror, bukan scope koloni.
        'ownerCompanyId': rec.x_owner_company_id.id if rec.x_owner_company_id else 0,
        'status': rec.x_status or 'in_stock',
        'location': (rec.x_location_name or '').strip(),
        'lastScanAt': rec.x_last_scan_at.strftime('%Y-%m-%d %H:%M:%S') if rec.x_last_scan_at else '',
        'lastScanBy': rec.x_last_scan_by_id.name if rec.x_last_scan_by_id else '',
        'productionDate': batch.x_production_date.strftime('%Y-%m-%d') if batch and batch.x_production_date else '',
        'expiryDate': expiry.strftime('%Y-%m-%d') if expiry else '',
        'daysToExpiry': days_left,
        'isNearExpiry': days_left is not None and days_left <= 30 and rec.x_status not in TERMINAL_STATUSES,
        'isExpired': bool(expiry and expiry < fields.Date.today() and rec.x_status not in TERMINAL_STATUSES),
        'soId': rec.x_so_id.id if rec.x_so_id else 0,
        'soName': rec.x_so_id.name if rec.x_so_id else '',
        'soldAt': rec.x_sold_at.strftime('%Y-%m-%d %H:%M:%S') if rec.x_sold_at else '',
    }
    if include_ledger:
        rows = rec.env['x_namlah.qr.ledger'].sudo().search(
            [('unit_id', '=', rec.id)], order='id desc', limit=ledger_limit)
        item['ledger'] = [{
            'id': row.id,
            'at': row.x_at.strftime('%Y-%m-%d %H:%M:%S') if row.x_at else '',
            'method': row.x_method or '',
            'fromKind': row.x_from_kind or '',
            'fromName': row.x_from_name or '',
            'toKind': row.x_to_kind or '',
            'toName': row.x_to_name or '',
            'actor': row.x_actor_partner_id.name if row.x_actor_partner_id else '',
            'location': (row.x_location_name or '').strip(),
            'note': (row.x_note or '').strip(),
            'documentRef': (row.x_document_ref or '').strip(),
        } for row in rows]
    return item


def _batch_dict(rec, include_units=False):
    env = rec.env
    total_units = env['x_namlah.qr.unit'].sudo().search_count([('batch_id', '=', rec.id)])
    sold = env['x_namlah.qr.unit'].sudo().search_count([('batch_id', '=', rec.id), ('x_status', 'in', TERMINAL_STATUSES)])
    item = {
        'id': rec.id,
        'code': rec.x_code or '',
        'factoryId': rec.x_factory_partner_id.id if rec.x_factory_partner_id else 0,
        'factory': rec.x_factory_partner_id.name if rec.x_factory_partner_id else '',
        'factoryCode': rec.x_factory_code or '',
        'productId': rec.x_product_id.id if rec.x_product_id else 0,
        'product': rec.x_product_id.name if rec.x_product_id else '',
        'productionDate': rec.x_production_date.strftime('%Y-%m-%d') if rec.x_production_date else '',
        'expiryDate': rec.x_expiry_date.strftime('%Y-%m-%d') if rec.x_expiry_date else '',
        'qtyPlanned': int(rec.x_qty_planned or 0),
        'qtyGenerated': total_units,
        'qtySoldOrDisposed': sold,
        'firstOwnerKind': rec.x_first_owner_kind or 'factory',
        'firstOwnerPartnerId': rec.x_first_owner_partner_id.id if rec.x_first_owner_partner_id else 0,
        'firstOwnerPartnerName': rec.x_first_owner_partner_id.name if rec.x_first_owner_partner_id else '',
        'firstOwnerDepartmentId': rec.x_first_owner_department_id.id if rec.x_first_owner_department_id else 0,
        'firstOwnerKoloniCode': rec.x_first_owner_koloni_code or '',
        'firstOwnerDepartmentName': rec.x_first_owner_department_id.name if rec.x_first_owner_department_id else '',
        # ADR-002 §7.5 transitional: legacy mirror, bukan scope koloni.
        'firstOwnerCompanyId': rec.x_first_owner_company_id.id if rec.x_first_owner_company_id else 0,
        'firstOwnerCompanyName': rec.x_first_owner_company_id.name if rec.x_first_owner_company_id else '',
        'status': rec.x_status or 'draft',
        'notes': (rec.x_notes or '').strip(),
    }
    if include_units:
        units = env['x_namlah.qr.unit'].sudo().search([('batch_id', '=', rec.id)], order='x_seq asc', limit=500)
        item['units'] = [_unit_dict(u) for u in units]
    return item


def _carton_dict(rec, include_units=True):
    item = {
        'id': rec.id,
        'code': rec.x_code or '',
        'factoryId': rec.x_factory_partner_id.id if rec.x_factory_partner_id else 0,
        'factory': rec.x_factory_partner_id.name if rec.x_factory_partner_id else '',
        'productId': rec.x_product_id.id if rec.x_product_id else 0,
        'product': rec.x_product_id.name if rec.x_product_id else '',
        'status': rec.x_status or 'sealed',
        'ownerKind': rec.x_owner_kind or '',
        'ownerName': rec.x_owner_name or '',
        'ownerPartnerId': rec.x_owner_partner_id.id if rec.x_owner_partner_id else 0,
        'ownerDepartmentId': rec.x_owner_department_id.id if rec.x_owner_department_id else 0,
        'ownerKoloniCode': rec.x_owner_koloni_code or '',
        'ownerDepartmentName': rec.x_owner_department_id.name if rec.x_owner_department_id else '',
        # ADR-002 §7.5 transitional: legacy mirror, bukan scope koloni.
        'ownerCompanyId': rec.x_owner_company_id.id if rec.x_owner_company_id else 0,
        'location': (rec.x_location_name or '').strip(),
        'unitCount': int(rec.x_unit_count or 0),
    }
    if include_units:
        item['units'] = [_unit_dict(u) for u in rec.x_unit_ids]
    return item


def _unit_domain(q, status, batch_id, factory_id, product_id, owner_kind, expiry_filter):
    domain = []
    query = (q or '').strip()
    if query:
        domain += ['|', '|', ('x_serial', 'ilike', query), ('batch_id.x_code', 'ilike', query),
                   ('batch_id.x_factory_partner_id.name', 'ilike', query)]
    status_clean = (status or '').strip().lower()
    if status_clean and status_clean in _UNIT_STATUSES:
        domain.append(('x_status', '=', status_clean))
    if _to_int(batch_id):
        domain.append(('batch_id', '=', _to_int(batch_id)))
    if _to_int(factory_id):
        domain.append(('batch_id.x_factory_partner_id', '=', _to_int(factory_id)))
    if _to_int(product_id):
        domain.append(('batch_id.x_product_id', '=', _to_int(product_id)))
    kind_clean = (owner_kind or '').strip().lower()
    if kind_clean and kind_clean in _OWNER_KINDS:
        domain.append(('x_owner_kind', '=', kind_clean))
    return domain


def _filter_expiry(items, expiry_filter):
    mode = (expiry_filter or '').strip().lower()
    if not mode:
        return items
    today = fields.Date.today()
    out = []
    for item in items:
        days = item.get('daysToExpiry')
        if days is None:
            continue
        if mode == 'soon' and days <= 30 and item.get('status') not in TERMINAL_STATUSES:
            out.append(item)
        elif mode == 'expired' and days < 0 and item.get('status') not in TERMINAL_STATUSES:
            out.append(item)
        elif mode == 'ok' and days >= 0:
            out.append(item)
    return out


def _clean_code(value):
    return (value or '').strip()


def _department_by_code(env, code):
    code = _clean_code(code)
    if not code:
        return env['hr.department'].sudo()
    return env['hr.department'].sudo().search(
        [('x_namlah_koloni_code', '=', code)], limit=1)


def _legacy_company_code(env, company_id):
    """ADR-002 §7.5 transitional: company lama → kode koloni (mirror/backfill)."""
    company = env['res.company'].sudo().browse(_to_int(company_id)).exists()
    if not company:
        return None, ''
    partner = company.partner_id
    return company, _clean_code(getattr(partner, 'x_namlah_koloni_code', False))


def _default_koloni_code(env):
    """Kode Institute untuk owner awal tanpa pabrik (ADR-002 §7.5 transitional)."""
    partner = getattr(getattr(env, 'company', None), 'partner_id', None)
    return _clean_code(getattr(partner, 'x_namlah_koloni_code', False)) or 'namlah_institute'


def _resolve_to_party(env, to_kind, to_partner_id=None, to_company_id=None,
                      to_department_id=None, to_koloni_code=None):
    """Resolve penerima transfer ADR-002 §11.1.

    Koloni wajib punya `hr.department` dan/atau `x_namlah_koloni_code`.
    `to_company_id` diterima hanya untuk kompatibilitas ADR-002 §7.5
    transitional: dipakai sebagai sumber kode koloni dari partner company,
    lalu hasil tulis tetap memakai department/kode + mirror satu ledger.
    """
    if to_kind == 'partner':
        partner = env['res.partner'].sudo().browse(_to_int(to_partner_id)).exists()
        if not partner:
            return None, 'Mitra/PT tidak ditemukan.'
        return {
            'kind': 'partner', 'partner_id': partner.id,
            'department_id': False, 'koloni_code': '',
            'company_id': False, 'name': partner.name,
        }, None
    if to_kind == 'koloni':
        department = env['hr.department'].sudo()
        dept_id = _to_int(to_department_id)
        if dept_id:
            department = department.browse(dept_id).exists()
            if not department:
                return None, 'Department koloni tidak ditemukan.'
        code = _clean_code(to_koloni_code)
        if department and not code:
            code = _clean_code(department.x_namlah_koloni_code)
        elif code and not department:
            department = _department_by_code(env, code)
        if not code and not department and _to_int(to_company_id):
            company, legacy_code = _legacy_company_code(env, to_company_id)
            if not company:
                return None, 'Company legacy tidak ditemukan.'
            code = legacy_code
            if code:
                department = _department_by_code(env, code)
        if not code and not department:
            return None, 'Koloni tidak ditemukan: isi toDepartmentId atau toKoloniCode.'
        code = code or _clean_code(department.x_namlah_koloni_code)
        company = getattr(env, 'company', None)
        return {
            'kind': 'koloni', 'partner_id': False,
            'department_id': department.id if department else False,
            'koloni_code': code,
            # ADR-002 §7.5 transitional: mirror satu ledger, bukan scope koloni.
            'company_id': company.id if company else False,
            'name': (department.name if department else code) or 'Koloni ?',
        }, None
    if to_kind == 'konsumen':
        return {
            'kind': 'konsumen', 'partner_id': False,
            'department_id': False, 'koloni_code': '',
            'company_id': False, 'name': 'Konsumen',
        }, None
    return None, 'to_kind tidak valid (partner|koloni|konsumen).'


def _owner_vals(party):
    """Nilai field owner unit/kardus (ADR-002 §11.1 + mirror §7.5)."""
    return {
        'x_owner_kind': party['kind'],
        'x_owner_partner_id': party.get('partner_id') or False,
        'x_owner_department_id': party.get('department_id') or False,
        'x_owner_koloni_code': party.get('koloni_code') or '',
        'x_owner_company_id': party.get('company_id') or False,
    }


def _record_owner_vals(rec):
    """Salin owner dari unit/kardus lain tanpa mengubah koloni."""
    return {
        'x_owner_kind': rec.x_owner_kind,
        'x_owner_partner_id': rec.x_owner_partner_id.id if rec.x_owner_partner_id else False,
        'x_owner_department_id': rec.x_owner_department_id.id if rec.x_owner_department_id else False,
        'x_owner_koloni_code': rec.x_owner_koloni_code or '',
        'x_owner_company_id': rec.x_owner_company_id.id if rec.x_owner_company_id else False,
    }


def _first_owner_vals(env, body):
    """Val `x_first_owner_*` ADR-002 §11.1 (legacy company hanya input §7.5)."""
    kind = (body.get('firstOwnerKind') or 'factory').strip().lower()
    if kind not in ('factory', 'buyer'):
        kind = 'factory'
    vals = {
        'x_first_owner_kind': kind,
        'x_first_owner_partner_id': _to_int(body.get('firstOwnerPartnerId')) or False,
        'x_first_owner_department_id': False,
        'x_first_owner_koloni_code': False,
        'x_first_owner_company_id': False,
    }
    dept_id = body.get('firstOwnerDepartmentId')
    code = body.get('firstOwnerKoloniCode')
    legacy_company_id = body.get('firstOwnerCompanyId')
    if _to_int(dept_id) or _clean_code(code) or _to_int(legacy_company_id):
        party, err = _resolve_to_party(
            env, 'koloni', None, legacy_company_id, dept_id, code)
        if err:
            return None, err
        vals.update({
            'x_first_owner_department_id': party['department_id'],
            'x_first_owner_koloni_code': party['koloni_code'],
            'x_first_owner_company_id': party['company_id'],
        })
    return vals, None


def _first_owner_from_batch(env, batch):
    """Owner awal untuk serial baru; company lama hanya fallback §7.5."""
    partner = batch.x_first_owner_partner_id
    department = batch.x_first_owner_department_id
    code = _clean_code(batch.x_first_owner_koloni_code)
    legacy_company_id = batch.x_first_owner_company_id.id if batch.x_first_owner_company_id else False
    if partner:
        return {
            'kind': 'partner', 'partner_id': partner.id,
            'department_id': False, 'koloni_code': '',
            'company_id': False, 'name': partner.name,
        }, None
    if department or code or legacy_company_id:
        party, err = _resolve_to_party(
            env, 'koloni', None, legacy_company_id,
            department.id if department else None, code)
        if err:
            return None, err
        return party, None
    if (batch.x_first_owner_kind or '').strip().lower() == 'factory':
        factory = batch.x_factory_partner_id
        if factory:
            return {
                'kind': 'partner', 'partner_id': factory.id,
                'department_id': False, 'koloni_code': '',
                'company_id': False, 'name': factory.name,
            }, None
        party, err = _resolve_to_party(
            env, 'koloni', None, None, None, _default_koloni_code(env))
        if not err:
            return party, None
        _logger.warning('QR Trace: default koloni tidak tersedia: %s', err)
    return {
        'kind': 'konsumen', 'partner_id': False,
        'department_id': False, 'koloni_code': '',
        'company_id': False, 'name': 'Konsumen',
    }, None


def _write_ledger(env, unit, frm, to, method, actor_partner_id, actor_name, location, note, document_ref=''):
    env['x_namlah.qr.ledger'].sudo().create({
        'unit_id': unit.id,
        'x_method': method,
        'x_from_kind': frm.get('kind') or '',
        'x_from_name': frm.get('name') or '',
        'x_to_kind': to.get('kind') or '',
        'x_to_name': to.get('name') or '',
        'x_actor_partner_id': actor_partner_id or False,
        'x_location_name': location or '',
        'x_note': note or '',
        'x_document_ref': document_ref or '',
    })


def _unit_from_name(unit):
    return {'kind': unit.x_owner_kind or '', 'name': unit.owner_label()}


class NamlahTraceApi(http.Controller):

    # ------------------------------------------------------------- summary
    @namlah_route('/api/trace/summary', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def summary(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute yang boleh membuka Tracing.')
        env = service_env()
        unit_model = env['x_namlah.qr.unit'].sudo()
        total = unit_model.search_count([])
        by_status = {}
        for status in _UNIT_STATUSES:
            by_status[status] = unit_model.search_count([('x_status', '=', status)])
        near_expiry = 0
        expired = 0
        today = fields.Date.today()
        horizon = today + timedelta(days=30)
        batch_model = env['x_namlah.qr.batch'].sudo()
        for batch in batch_model.search([('x_expiry_date', '!=', False)]):
            if batch.x_expiry_date < today:
                expired += unit_model.search_count([('batch_id', '=', batch.id), ('x_status', 'not in', TERMINAL_STATUSES)])
            elif batch.x_expiry_date <= horizon:
                near_expiry += unit_model.search_count([('batch_id', '=', batch.id), ('x_status', 'not in', TERMINAL_STATUSES)])
        return json_ok({
            'totalUnits': total,
            'byStatus': by_status,
            'nearExpiry30': near_expiry,
            'expired': expired,
            'batches': batch_model.search_count([]),
            'cartons': env['x_namlah.qr.carton'].sudo().search_count([]),
        })

    # ------------------------------------------------------------- batches
    @namlah_route('/api/trace/batches', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def list_batches(self, q=None, status=None, factory_id=None, product_id=None, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        env = service_env()
        domain = []
        query = (q or '').strip()
        if query:
            domain += ['|', '|', ('x_code', 'ilike', query),
                       ('x_factory_partner_id.name', 'ilike', query),
                       ('x_product_id.name', 'ilike', query)]
        if _to_int(status) == 0 and (status or '').strip():
            clean = (status or '').strip().lower()
            if clean in ('draft', 'printing', 'active', 'closed'):
                domain.append(('x_status', '=', clean))
        if _to_int(factory_id):
            domain.append(('x_factory_partner_id', '=', _to_int(factory_id)))
        if _to_int(product_id):
            domain.append(('x_product_id', '=', _to_int(product_id)))
        rows = env['x_namlah.qr.batch'].sudo().search(domain, order='x_production_date desc, id desc', limit=200)
        return json_ok({'items': [_batch_dict(r) for r in rows], 'total': len(rows)})

    @namlah_route('/api/trace/batches', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def create_batch(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        body = read_json_body()
        env = service_env()

        factory = False
        if _to_int(body.get('factoryId')):
            factory = env['res.partner'].sudo().browse(_to_int(body.get('factoryId'))).exists()
            if not factory:
                return json_error(400, 'Pabrik tidak ditemukan.')
        product = False
        if _to_int(body.get('productId')):
            product = env['product.template'].sudo().browse(_to_int(body.get('productId'))).exists()
            if not product:
                return json_error(400, 'Produk tidak ditemukan.')

        production = _parse_date(body.get('productionDate')) or fields.Date.today()
        expiry = _parse_date(body.get('expiryDate'))
        owner_vals, err = _first_owner_vals(env, body)
        if err:
            return json_error(400, err)

        vals = {
            'x_code': (body.get('code') or '').strip().upper(),
            'x_factory_partner_id': factory.id if factory else False,
            'x_factory_code': (body.get('factoryCode') or '').strip().upper()[:6],
            'x_product_id': product.id if product else False,
            'x_production_date': production,
            'x_expiry_date': expiry or False,
            'x_qty_planned': max(_to_int(body.get('qtyPlanned'), 100), 0),
            'x_status': (body.get('status') or 'draft').strip().lower() if (body.get('status') or '') in ('draft', 'printing', 'active', 'closed') else 'draft',
            'x_notes': (body.get('notes') or '').strip(),
        }
        vals.update(owner_vals)
        batch = env['x_namlah.qr.batch'].sudo().create(vals)
        return json_ok({'item': _batch_dict(batch)}, status=201)

    @namlah_route('/api/trace/batches/<int:batch_id>', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def batch_detail(self, batch_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        env = service_env()
        batch = env['x_namlah.qr.batch'].sudo().browse(batch_id).exists()
        if not batch:
            return json_error(404, 'Batch tidak ditemukan.')
        return json_ok({'item': _batch_dict(batch, include_units=True)})

    @namlah_route('/api/trace/batches/<int:batch_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def update_batch(self, batch_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        body = read_json_body()
        env = service_env()
        batch = env['x_namlah.qr.batch'].sudo().browse(batch_id).exists()
        if not batch:
            return json_error(404, 'Batch tidak ditemukan.')
        vals = {}
        for key, field in (('notes', 'x_notes'),):
            if key in body:
                vals[field] = (body.get(key) or '').strip()
        if 'code' in body:
            code = (body.get('code') or '').strip().upper()
            if not code:
                return json_error(400, 'Kode batch tidak boleh kosong.')
            vals['x_code'] = code
        if 'factoryId' in body:
            vals['x_factory_partner_id'] = _to_int(body.get('factoryId')) or False
        if 'factoryCode' in body:
            vals['x_factory_code'] = (body.get('factoryCode') or '').strip().upper()[:6]
        if 'productId' in body:
            vals['x_product_id'] = _to_int(body.get('productId')) or False
        if 'productionDate' in body:
            vals['x_production_date'] = _parse_date(body.get('productionDate')) or False
        if 'expiryDate' in body:
            vals['x_expiry_date'] = _parse_date(body.get('expiryDate')) or False
        if 'qtyPlanned' in body:
            vals['x_qty_planned'] = max(_to_int(body.get('qtyPlanned'), 0), 0)
        if 'status' in body:
            status = (body.get('status') or '').strip().lower()
            if status in ('draft', 'printing', 'active', 'closed'):
                vals['x_status'] = status
        first_owner_keys = {
            'firstOwnerKind', 'firstOwnerPartnerId', 'firstOwnerDepartmentId',
            'firstOwnerKoloniCode', 'firstOwnerCompanyId',
        }
        if first_owner_keys & set(body):
            owner_vals, err = _first_owner_vals(env, body)
            if err:
                return json_error(400, err)
            vals.update(owner_vals)
        if vals:
            batch.write(vals)

        # Owner bulk untuk semua unit batch (opsional)
        bulk = body.get('bulkOwner')
        if isinstance(bulk, dict):
            party, err = _resolve_to_party(
                env, (bulk.get('kind') or '').strip().lower(),
                bulk.get('partnerId'), bulk.get('companyId'),
                bulk.get('departmentId'), bulk.get('koloniCode'))
            if err:
                return json_error(400, err)
            owner_vals = _owner_vals(party)
            unit_model = env['x_namlah.qr.unit'].sudo()
            units = unit_model.search([('batch_id', '=', batch.id)])
            for unit in units:
                unit.write(owner_vals)
            return json_ok({'item': _batch_dict(batch, include_units=True), 'updatedUnits': len(units)})
        return json_ok({'item': _batch_dict(batch, include_units=True)})

    @namlah_route('/api/trace/batches/<int:batch_id>/generate', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def generate_serials(self, batch_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        body = read_json_body()
        env = service_env()
        batch = env['x_namlah.qr.batch'].sudo().browse(batch_id).exists()
        if not batch:
            return json_error(404, 'Batch tidak ditemukan.')
        qty = max(_to_int(body.get('qty'), 0), 0)
        if qty <= 0:
            return json_error(400, 'qty harus > 0.')
        if qty > _MAX_GENERATE:
            return json_error(400, f'Maks {_MAX_GENERATE} serial per panggilan.')

        if batch.x_status == 'draft':
            batch.write({'x_status': 'printing'})
        factory_code = batch.factory_code()
        month = batch.serial_month()
        seq = batch.next_serial_seq()
        partner_id = _actor_partner_id(actor)
        first_owner, err = _first_owner_from_batch(env, batch)
        if err:
            return json_error(400, err)
        first_vals = _owner_vals(first_owner)

        created = []
        for i in range(qty):
            unit_seq = seq + i
            serial = f'NAM-{factory_code}-{month}-{unit_seq:05d}'
            unit = env['x_namlah.qr.unit'].sudo().create({
                'x_serial': serial,
                'batch_id': batch.id,
                'x_seq': unit_seq,
                'x_status': 'in_stock',
                **first_vals,
            })
            env['x_namlah.qr.ledger'].sudo().create({
                'unit_id': unit.id,
                'x_method': 'print',
                'x_from_kind': '',
                'x_from_name': '',
                'x_to_kind': first_owner['kind'],
                'x_to_name': unit.owner_label(),
                'x_actor_partner_id': partner_id,
                'x_note': 'Serial terbit dari batch ' + (batch.x_code or ''),
            })
            created.append(unit)
        return json_ok({
            'generated': len(created),
            'sampleSerial': created[0].x_serial if created else '',
            'lastSerial': created[-1].x_serial if created else '',
            'item': _batch_dict(batch),
        }, status=201)

    # ------------------------------------------------------------- cartons
    @namlah_route('/api/trace/cartons', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def create_carton(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        body = read_json_body()
        env = service_env()
        raw_ids = body.get('unitIds') or []
        unit_ids = [u for u in (_to_int(i) for i in raw_ids) if u]
        if not unit_ids:
            return json_error(400, 'Pilih minimal satu serial unit.')
        units = env['x_namlah.qr.unit'].sudo().search([('id', 'in', unit_ids)])
        if len(units) != len(set(unit_ids)):
            return json_error(400, 'Ada serial yang tidak ditemukan.')
        assigned = units.filtered(lambda u: u.x_carton_id)
        if assigned:
            codes = ', '.join(assigned.mapped('x_serial')[:3])
            return json_error(400, f'Serial sudah masuk kardus lain: {codes}')
        factory_id = _to_int(body.get('factoryId')) or (units[0].batch_id.x_factory_partner_id.id if units[0].batch_id.x_factory_partner_id else False)
        product_id = _to_int(body.get('productId')) or (units[0].batch_id.x_product_id.id if units[0].batch_id.x_product_id else False)
        first = units[0]
        carton = env['x_namlah.qr.carton'].sudo().create({
            'x_factory_partner_id': factory_id,
            'x_product_id': product_id,
            'x_status': 'sealed',
            'x_location_name': first.x_location_name or '',
            **_record_owner_vals(first),
        })
        units.write({'x_carton_id': carton.id})
        return json_ok({'item': _carton_dict(carton)}, status=201)

    @namlah_route('/api/trace/cartons/<int:carton_id>', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def carton_detail(self, carton_id, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        env = service_env()
        carton = env['x_namlah.qr.carton'].sudo().browse(carton_id).exists()
        if not carton:
            return json_error(404, 'Kardus tidak ditemukan.')
        return json_ok({'item': _carton_dict(carton)})

    # ------------------------------------------------------------- lookup & transfer
    @namlah_route('/api/trace/lookup', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def lookup(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        body = read_json_body()
        env = service_env()
        code = (body.get('code') or '').strip().upper()
        if not code:
            return json_error(400, 'code wajib diisi.')
        unit = env['x_namlah.qr.unit'].sudo().search([('x_serial', '=', code)], limit=1)
        if unit:
            return json_ok({'kind': 'unit', 'item': _unit_dict(unit, include_ledger=True)})
        carton = env['x_namlah.qr.carton'].sudo().search([('x_code', '=', code)], limit=1)
        if carton:
            return json_ok({'kind': 'carton', 'item': _carton_dict(carton)})
        return json_error(404, 'Kode tidak ditemukan di sistem.')

    @namlah_route('/api/trace/transfer', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def transfer(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        body = read_json_body()
        env = service_env()
        code = (body.get('code') or '').strip().upper()
        if not code:
            return json_error(400, 'code wajib diisi.')
        to_kind = (body.get('toKind') or '').strip().lower()
        party, err = _resolve_to_party(
            env, to_kind, body.get('toPartnerId'), body.get('toCompanyId'),
            body.get('toDepartmentId'), body.get('toKoloniCode'))
        if err:
            return json_error(400, err)
        location = (body.get('location') or '').strip()
        note = (body.get('note') or '').strip()
        new_status = (body.get('status') or '').strip().lower()
        if new_status and new_status not in _UNIT_STATUSES:
            return json_error(400, 'status tidak valid.')
        partner_id = _actor_partner_id(actor)
        owner_vals = _owner_vals(party)

        # 1) Unit tunggal
        unit = env['x_namlah.qr.unit'].sudo().search([('x_serial', '=', code)], limit=1)
        if unit:
            frm = _unit_from_name(unit)
            vals = dict(owner_vals)
            vals.update({
                'x_last_scan_at': fields.Datetime.now(),
                'x_last_scan_by_id': partner_id,
                'x_location_name': location or unit.x_location_name,
            })
            if new_status == 'sold':
                vals['x_sold_at'] = fields.Datetime.now()
            if new_status:
                vals['x_status'] = new_status
            unit.write(vals)
            _write_ledger(env, unit, frm, party, 'scan_unit', partner_id, '', location, note)
            return json_ok({'kind': 'unit', 'item': _unit_dict(unit, include_ledger=True), 'moved': 1})

        # 2) Kardus → semua isi pindah
        carton = env['x_namlah.qr.carton'].sudo().search([('x_code', '=', code)], limit=1)
        if not carton:
            return json_error(404, 'Kode tidak ditemukan.')
        owner_before = {'kind': carton.x_owner_kind, 'name': carton.x_owner_name or ''}
        moved = 0
        for unit in carton.x_unit_ids:
            frm = _unit_from_name(unit)
            vals = dict(owner_vals)
            vals.update({
                'x_last_scan_at': fields.Datetime.now(),
                'x_last_scan_by_id': partner_id,
                'x_location_name': location or unit.x_location_name,
            })
            if new_status == 'sold':
                vals['x_sold_at'] = fields.Datetime.now()
            if new_status:
                vals['x_status'] = new_status
            unit.write(vals)
            _write_ledger(env, unit, frm, party, 'scan_carton', partner_id, '', location,
                          note or ('via kardus ' + (carton.x_code or '')))
            moved += 1
        carton_vals = dict(owner_vals)
        carton_vals['x_location_name'] = location or carton.x_location_name
        carton.write(carton_vals)
        return json_ok({
            'kind': 'carton',
            'moved': moved,
            'ownerBefore': owner_before,
            'item': _carton_dict(carton),
        })

    # ------------------------------------------------------------- units
    @namlah_route('/api/trace/units', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def list_units(self, q=None, status=None, batch_id=None, factory_id=None, product_id=None,
                   owner_kind=None, expiry=None, limit=300, offset=0, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        env = service_env()
        limit = min(max(_to_int(limit, 300), 1), 1000)
        offset = max(_to_int(offset, 0), 0)
        domain = _unit_domain(q, status, batch_id, factory_id, product_id, owner_kind, expiry)
        rows = env['x_namlah.qr.unit'].sudo().search(domain, order='id desc', limit=5000)
        items = [_unit_dict(r) for r in rows]
        items = _filter_expiry(items, expiry)
        total = len(items)
        return json_ok({'items': items[offset:offset + limit], 'total': total})

    @namlah_route('/api/trace/units/<string:serial>', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def unit_passport(self, serial, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        env = service_env()
        unit = env['x_namlah.qr.unit'].sudo().search([('x_serial', '=', (serial or '').strip().upper())], limit=1)
        if not unit:
            return json_error(404, 'Serial tidak ditemukan.')
        return json_ok({'item': _unit_dict(unit, include_ledger=True, ledger_limit=50)})

    @namlah_route('/api/trace/units/<string:serial>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def update_unit(self, serial, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        body = read_json_body()
        env = service_env()
        unit = env['x_namlah.qr.unit'].sudo().search([('x_serial', '=', (serial or '').strip().upper())], limit=1)
        if not unit:
            return json_error(404, 'Serial tidak ditemukan.')
        vals = {}
        new_status = (body.get('status') or '').strip().lower()
        if new_status:
            if new_status not in _UNIT_STATUSES:
                return json_error(400, 'status tidak valid.')
            vals['x_status'] = new_status
            if new_status == 'sold':
                vals['x_sold_at'] = fields.Datetime.now()
        if 'location' in body:
            vals['x_location_name'] = (body.get('location') or '').strip()
        if 'soId' in body:
            vals['x_so_id'] = _to_int(body.get('soId')) or False
        if 'owner' in body and isinstance(body['owner'], dict):
            owner = body['owner']
            party, err = _resolve_to_party(
                env, (owner.get('kind') or '').strip().lower(),
                owner.get('partnerId'), owner.get('companyId'),
                owner.get('departmentId'), owner.get('koloniCode'))
            if err:
                return json_error(400, err)
            vals.update(_owner_vals(party))
        frm_name = unit.owner_label()
        if vals:
            unit.write(vals)
            env['x_namlah.qr.ledger'].sudo().create({
                'unit_id': unit.id,
                'x_method': 'manual',
                'x_from_name': frm_name,
                'x_to_kind': unit.x_owner_kind,
                'x_to_name': unit.owner_label(),
                'x_actor_partner_id': _actor_partner_id(actor),
                'x_location_name': vals.get('x_location_name', unit.x_location_name) or '',
                'x_note': (body.get('note') or 'Edit manual dari web app').strip(),
            })
        return json_ok({'item': _unit_dict(unit, include_ledger=True, ledger_limit=50)})

    @namlah_route('/api/trace/units/bulk-edit', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def bulk_edit_units(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        body = read_json_body()
        env = service_env()
        filters = body.get('filters') or {}
        domain = _unit_domain(filters.get('q'), filters.get('status'), filters.get('batchId'),
                              filters.get('factoryId'), filters.get('productId'),
                              filters.get('ownerKind'), filters.get('expiry'))
        set_values = body.get('set') or {}
        if not isinstance(set_values, dict) or not set_values:
            return json_error(400, 'set tidak boleh kosong.')
        allowed = {'status': 'x_status', 'location': 'x_location_name'}
        partner_id = _actor_partner_id(actor)
        rows = env['x_namlah.qr.unit'].sudo().search(domain, limit=_MAX_BULK)
        updated = 0
        batch_updates = {}
        for unit in rows:
            vals = {}
            if 'status' in set_values:
                status = (set_values.get('status') or '').strip().lower()
                if status not in _UNIT_STATUSES:
                    return json_error(400, 'status tidak valid.')
                vals['x_status'] = status
                if status == 'sold':
                    vals['x_sold_at'] = fields.Datetime.now()
            if 'location' in set_values:
                vals['x_location_name'] = (set_values.get('location') or '').strip()
            owner = set_values.get('owner')
            if isinstance(owner, dict):
                party, err = _resolve_to_party(
                    env, (owner.get('kind') or '').strip().lower(),
                    owner.get('partnerId'), owner.get('companyId'),
                    owner.get('departmentId'), owner.get('koloniCode'))
                if err:
                    return json_error(400, err)
                vals.update(_owner_vals(party))
            if vals:
                frm = _unit_from_name(unit)
                unit.write(vals)
                env['x_namlah.qr.ledger'].sudo().create({
                    'unit_id': unit.id,
                    'x_method': 'manual',
                    'x_from_name': frm['name'],
                    'x_to_kind': unit.x_owner_kind,
                    'x_to_name': unit.owner_label(),
                    'x_actor_partner_id': partner_id,
                    'x_location_name': vals.get('x_location_name', unit.x_location_name) or '',
                    'x_note': 'Bulk edit via filter',
                })
                updated += 1
        return json_ok({'updated': updated, 'capped': len(rows) >= _MAX_BULK})

    # ------------------------------------------------------------- partners lookup
    @namlah_route('/api/trace/partners', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def partners_lookup(self, q=None, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        query = (q or '').strip()
        env = service_env()
        domain = [('x_namlah_is_koloni', '!=', True)]
        if query:
            domain += ['|', ('name', 'ilike', query), ('ref', 'ilike', query)]
        rows = env['res.partner'].sudo().search(domain, limit=8, order='name')
        return json_ok({'items': [{'id': p.id, 'name': p.name or '', 'ref': p.ref or ''} for p in rows]})

    # ------------------------------------------------------------- seed demo
    @namlah_route('/api/trace/seed-demo', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def seed_demo(self, **_):
        actor = get_actor()
        if not actor or not is_admin(actor):
            return json_error(403, 'Hanya Admin Institute.')
        body = read_json_body()
        env = service_env()
        factory_code = (body.get('factoryCode') or 'KALI').strip().upper()[:6] or 'KALI'
        qty = max(min(_to_int(body.get('qty'), 24), 500), 1)
        actor_partner_id = _actor_partner_id(actor)

        partner = env['res.partner'].sudo().search(
            [('name', 'ilike', 'Mitra Tani Kaliwates (DEMO)')], limit=1)
        if not partner:
            partner = env['res.partner'].sudo().create({
                'name': 'Mitra Tani Kaliwates (DEMO)',
                'is_company': True,
                'x_namlah_role_code': 'manufaktur',
                'ref': 'MITRA-KALI-DEMO',
            })

        product = env['product.template'].sudo().search(
            [('name', 'ilike', 'Kopi Selasih 250g (DEMO)')], limit=1)
        if not product:
            product = env['product.template'].sudo().create({
                'name': 'Kopi Selasih 250g (DEMO)',
                'type': 'consu',
                'list_price': 25000.0,
            })

        batch = env['x_namlah.qr.batch'].sudo().search(
            [('x_factory_partner_id', '=', partner.id),
             ('x_notes', 'ilike', 'DEMO-TRACE')], limit=1)
        if not batch:
            batch = env['x_namlah.qr.batch'].sudo().create({
                'x_factory_partner_id': partner.id,
                'x_factory_code': factory_code,
                'x_product_id': product.id,
                'x_production_date': fields.Date.today() - timedelta(days=7),
                'x_expiry_date': fields.Date.today() + timedelta(days=180),
                'x_qty_planned': qty,
                'x_first_owner_kind': 'factory',
                'x_status': 'active',
                'x_notes': 'DEMO-TRACE — data uji untuk Tracing.',
            })

        unit_model = env['x_namlah.qr.unit'].sudo()
        current = unit_model.search_count([('batch_id', '=', batch.id)])
        created_units = 0
        if current < qty:
            factory_code = batch.factory_code()
            month = batch.serial_month()
            seq = batch.next_serial_seq()
            for i in range(qty - current):
                unit_seq = seq + i
                serial = f'NAM-{factory_code}-{month}-{unit_seq:05d}'
                unit = unit_model.create({
                    'x_serial': serial,
                    'batch_id': batch.id,
                    'x_seq': unit_seq,
                    'x_owner_kind': 'partner',
                    'x_owner_partner_id': partner.id,
                    'x_status': 'in_stock',
                })
                env['x_namlah.qr.ledger'].sudo().create({
                    'unit_id': unit.id,
                    'x_method': 'print',
                    'x_to_kind': 'partner',
                    'x_to_name': partner.name,
                    'x_actor_partner_id': actor_partner_id,
                    'x_note': 'Serial demo dari batch ' + (batch.x_code or ''),
                })
                created_units += 1

        # Kardus demo: pastikan ada 2 kardus berisi 8 unit masing-masing
        carton_model = env['x_namlah.qr.carton'].sudo()
        cartons = carton_model.search([('x_factory_partner_id', '=', partner.id),
                                       ('x_product_id', '=', product.id)], limit=2)
        created_cartons = 0
        if len(cartons) < 2:
            loose = unit_model.search([('batch_id', '=', batch.id), ('x_carton_id', '=', False)],
                                      order='x_seq asc', limit=16)
            for chunk_start in (0, 8):
                chunk = loose[chunk_start:chunk_start + 8]
                if len(chunk) < 8 or len(cartons) + created_cartons >= 2:
                    continue
                carton = carton_model.create({
                    'x_factory_partner_id': partner.id,
                    'x_product_id': product.id,
                    'x_status': 'sealed',
                    'x_owner_kind': 'partner',
                    'x_owner_partner_id': partner.id,
                })
                chunk.write({'x_carton_id': carton.id})
                created_cartons += 1

        return json_ok({
            'batchId': batch.id,
            'batchCode': batch.x_code,
            'createdUnits': created_units,
            'createdCartons': created_cartons,
            'totalUnits': unit_model.search_count([('batch_id', '=', batch.id)]),
            'factoryId': partner.id,
            'productId': product.id,
            'item': _batch_dict(batch),
        }, status=201)
