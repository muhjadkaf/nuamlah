"""ACL Namlah untuk warehouse (ADR-002 D6).

Satu ledger berarti ``company_ids`` tidak lagi bisa dipakai sebagai pembeda
koloni. Helper di bawah mengambil kode koloni dari tiga sumber kanonik:

* ``user.employee_id.x_namlah_koloni_code``
* ``user.employee_id.department_id.x_namlah_koloni_code``
* ``user.partner_id.x_namlah_koloni_code``

Admin/system (``base.group_system``) mendapat sentinel ``ALL`` dan domain
restriction menjadi TRUE. Fungsi di modul ini sengaja murni Python supaya bisa
diuji tanpa registry/DB; kelas ``ResUsers`` hanya adapter untuk ``ir.access``.
"""

from odoo import models

ALL_KOLONI_CODES = 'ALL'

_CODE_FIELD = 'x_namlah_koloni_code'
_DEPARTMENT_FIELD = 'x_namlah_department_id'


def _clean_code(value):
    """Normalisasi kode koloni: string tanpa spasi, False bila kosong."""
    return (value or '').strip() or False


def allowed_koloni_codes(user):
    """Kode koloni yang boleh dilihat user.

    Return ``ALL_KOLONI_CODES`` ('ALL') untuk admin/system, otherwise a sorted
    tuple of unique non-empty codes. Tidak memakai ``company_ids``.
    """
    has_group = getattr(user, 'has_group', None)
    if has_group and has_group('base.group_system'):
        return ALL_KOLONI_CODES

    # Baca lewat sudo bila tersedia: employee/department bukan data yang boleh
    # menghalangi evaluation restriction warehouse.
    reader = user.sudo() if hasattr(user, 'sudo') else user
    codes = set()

    employee = getattr(reader, 'employee_id', None)
    if employee:
        code = _clean_code(getattr(employee, _CODE_FIELD, None))
        if code:
            codes.add(code)
        department = getattr(employee, 'department_id', None)
        if department:
            code = _clean_code(getattr(department, _CODE_FIELD, None))
            if code:
                codes.add(code)

    partner = getattr(reader, 'partner_id', None)
    if partner:
        code = _clean_code(getattr(partner, _CODE_FIELD, None))
        if code:
            codes.add(code)

    return tuple(sorted(codes))


def koloni_acl_domain(codes):
    """Domain restriction deterministik untuk stock.location/picking/move.

    * sentinel 'ALL' -> ``[]`` (TRUE, admin melihat semua);
    * tanpa kode -> ``[('id', '=', False)]`` (FALSE, tidak ada data);
    * ada kode -> kode koloni langsung ATAU kode pada department terkait.
    """
    if codes == ALL_KOLONI_CODES:
        return []
    values = sorted({code for code in (codes or ()) if code})
    if not values:
        return [('id', '=', False)]
    return [
        '|',
        (_CODE_FIELD, 'in', values),
        (f'{_DEPARTMENT_FIELD}.{_CODE_FIELD}', 'in', values),
    ]


class ResUsers(models.Model):
    _inherit = 'res.users'

    def x_namlah_allowed_koloni_codes(self):
        """Adapter untuk dipanggil dari domain ``ir.access`` (safe_eval)."""
        self.ensure_one()
        codes = allowed_koloni_codes(self)
        return [] if codes == ALL_KOLONI_CODES else list(codes)

    def x_namlah_stock_acl_domain(self):
        """Domain restriction warehouse untuk user ini.

        Dipanggil dari ``security/ir.access.csv`` lewat
        ``user.x_namlah_stock_acl_domain()``. Karena ``ir.access`` menyimpan
        domain sebagai string dan ``user`` tersedia di eval context, domain
        dievaluasi ulang per user (cache ``_access_domain`` sudah keyed by uid).
        """
        self.ensure_one()
        return koloni_acl_domain(allowed_koloni_codes(self))
