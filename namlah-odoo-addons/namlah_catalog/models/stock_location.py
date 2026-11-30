"""Warehouse Namlah: koloni/department di lokasi, picking, dan move (ADR-002 D6).

Field ``x_namlah_department_id`` + ``x_namlah_koloni_code`` diisi otomatis dari
lokasi asal/tujuan (dan, untuk ``stock.location``, dari parent view lokasi).
Nilai eksplisit pada ``vals`` selalu menang. Semua turunan ditulis lewat
``super().write()`` supaya tidak memicu recursion.
"""

from odoo import api, fields, models

_DEPARTMENT_FIELD = 'x_namlah_department_id'
_CODE_FIELD = 'x_namlah_koloni_code'
_KOLONI_FIELDS = (_DEPARTMENT_FIELD, _CODE_FIELD)


def _clean_code(value):
    return (value or '').strip() or False


def _record_id(value):
    """Accept an int id, a recordset, or False."""
    if not value:
        return False
    if isinstance(value, int):
        return value
    return getattr(value, 'id', value)


def _direct_vals(record):
    if not record:
        return {}
    return {
        _DEPARTMENT_FIELD: _record_id(record[_DEPARTMENT_FIELD]),
        _CODE_FIELD: _clean_code(record[_CODE_FIELD]),
    }


def _location_vals(location):
    """Ambil koloni dari lokasi, naik ke parent bila lokasi belum berkode."""
    if not location:
        return {}
    vals = _direct_vals(location)
    if vals[_DEPARTMENT_FIELD] or vals[_CODE_FIELD]:
        return vals
    seen = {location.id}
    parent = location.location_id
    while parent and parent.id not in seen:
        seen.add(parent.id)
        vals = _direct_vals(parent)
        if vals[_DEPARTMENT_FIELD] or vals[_CODE_FIELD]:
            return vals
        parent = parent.location_id
    return {}


def _finalize(env, vals):
    """Lengkapi department <-> code secara silang (idempoten)."""
    department_id = _record_id(vals.get(_DEPARTMENT_FIELD))
    code = _clean_code(vals.get(_CODE_FIELD))
    Department = env['hr.department'].sudo()
    if code and not department_id:
        department = Department.search([(_CODE_FIELD, '=', code)], limit=1)
        department_id = department.id if department else False
    if department_id and not code:
        department = Department.browse(department_id).exists()
        if department:
            code = _clean_code(department[_CODE_FIELD])
    return {_DEPARTMENT_FIELD: department_id, _CODE_FIELD: code}


def _derive(env, explicit, sources, existing=None):
    """Gabungkan existing -> sources -> explicit, lalu normalisasi."""
    merged = {
        _DEPARTMENT_FIELD: _record_id((existing or {}).get(_DEPARTMENT_FIELD)),
        _CODE_FIELD: _clean_code((existing or {}).get(_CODE_FIELD)),
    }
    for source in sources:
        if not source:
            continue
        candidate = source if isinstance(source, dict) else (
            _location_vals(source) if source._name == 'stock.location' else _direct_vals(source)
        )
        for field in _KOLONI_FIELDS:
            if candidate.get(field):
                merged[field] = candidate[field]
    for field in _KOLONI_FIELDS:
        if field in explicit:
            merged[field] = _record_id(explicit[field]) if field == _DEPARTMENT_FIELD else _clean_code(explicit[field])
    return _finalize(env, merged)


def _delta(record, derived):
    return {
        field: value
        for field, value in derived.items()
        if (record[field].id if field == _DEPARTMENT_FIELD else record[field]) != value
    }


def _apply_groups(model_class, groups):
    for values, records in groups.items():
        super(model_class, records).write(dict(values))


def _group_delta(groups, record, delta):
    if delta:
        key = tuple(sorted(delta.items()))
        groups[key] = groups.get(key, record.browse()) | record


class StockLocation(models.Model):
    _inherit = 'stock.location'

    x_namlah_department_id = fields.Many2one(
        'hr.department', string='Namlah Koloni (Department)', index=True,
    )
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        groups = {}
        for record, vals in zip(records, vals_list):
            Location = record.env['stock.location']
            parent_id = vals.get('location_id')
            parent = Location.browse(parent_id) if parent_id else record.location_id
            derived = _derive(record.env, vals, [_location_vals(parent)])
            _group_delta(groups, record, _delta(record, derived))
        _apply_groups(StockLocation, groups)
        return records

    def write(self, vals):
        result = super().write(vals)
        groups = {}
        for record in self:
            sources = [_location_vals(record.location_id)]
            derived = _derive(record.env, vals, sources, existing=_direct_vals(record))
            _group_delta(groups, record, _delta(record, derived))
        _apply_groups(StockLocation, groups)
        return result

    @api.model
    def _namlah_backfill_location_koloni(self):
        """Backfill idempoten; panggil dari migrasi/shell dengan env sudo.

        Contoh (jangan jalankan pada DB live tanpa backup):
            env['stock.location'].sudo()._namlah_backfill_location_koloni()
        """
        groups = {}
        count = 0
        for location in self.sudo().search([]):
            derived = _derive(location.env, {}, [_location_vals(location)])
            delta = _delta(location, derived)
            if delta:
                _group_delta(groups, location, delta)
                count += 1
        _apply_groups(StockLocation, groups)
        return count

    @api.model
    def _namlah_backfill_stock_koloni(self):
        """Backfill seluruh model warehouse; aman diulang."""
        return {
            'location': self._namlah_backfill_location_koloni(),
            'picking': self.env['stock.picking'].sudo()._namlah_backfill_picking_koloni(),
            'move': self.env['stock.move'].sudo()._namlah_backfill_move_koloni(),
        }


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    x_namlah_department_id = fields.Many2one(
        'hr.department', string='Namlah Koloni (Department)', index=True,
    )
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        groups = {}
        for record, vals in zip(records, vals_list):
            sources = [
                _location_vals(record.location_id),
                _location_vals(record.location_dest_id),
            ]
            derived = _derive(record.env, vals, sources)
            _group_delta(groups, record, _delta(record, derived))
        _apply_groups(StockPicking, groups)
        return records

    def write(self, vals):
        result = super().write(vals)
        groups = {}
        for record in self:
            sources = [
                _location_vals(record.location_id),
                _location_vals(record.location_dest_id),
            ]
            derived = _derive(record.env, vals, sources, existing=_direct_vals(record))
            _group_delta(groups, record, _delta(record, derived))
        _apply_groups(StockPicking, groups)
        return result

    @api.model
    def _namlah_backfill_picking_koloni(self):
        groups = {}
        count = 0
        for picking in self.sudo().search([]):
            sources = [
                _location_vals(picking.location_id),
                _location_vals(picking.location_dest_id),
            ]
            derived = _derive(picking.env, {}, sources)
            delta = _delta(picking, derived)
            if delta:
                _group_delta(groups, picking, delta)
                count += 1
        _apply_groups(StockPicking, groups)
        return count


class StockMove(models.Model):
    _inherit = 'stock.move'

    x_namlah_department_id = fields.Many2one(
        'hr.department', string='Namlah Koloni (Department)', index=True,
    )
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        groups = {}
        for record, vals in zip(records, vals_list):
            sources = [
                _location_vals(record.location_id),
                _location_vals(record.location_dest_id),
                _direct_vals(record.picking_id),
            ]
            derived = _derive(record.env, vals, sources)
            _group_delta(groups, record, _delta(record, derived))
        _apply_groups(StockMove, groups)
        return records

    def write(self, vals):
        result = super().write(vals)
        groups = {}
        for record in self:
            sources = [
                _location_vals(record.location_id),
                _location_vals(record.location_dest_id),
                _direct_vals(record.picking_id),
            ]
            derived = _derive(record.env, vals, sources, existing=_direct_vals(record))
            _group_delta(groups, record, _delta(record, derived))
        _apply_groups(StockMove, groups)
        return result

    @api.model
    def _namlah_backfill_move_koloni(self):
        groups = {}
        count = 0
        for move in self.sudo().search([]):
            sources = [
                _location_vals(move.location_id),
                _location_vals(move.location_dest_id),
                _direct_vals(move.picking_id),
            ]
            derived = _derive(move.env, {}, sources)
            delta = _delta(move, derived)
            if delta:
                _group_delta(groups, move, delta)
                count += 1
        _apply_groups(StockMove, groups)
        return count
