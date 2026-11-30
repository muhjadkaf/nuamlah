"""ACL Namlah untuk warehouse (ADR-002 D6).

Satu ledger berarti ``company_ids`` tidak lagi bisa dipakai sebagai pembeda
koloni. Helper di bawah mengambil kode koloni dari tiga sumber kanonik:

* ``user.employee_id.x_namlah_koloni_code``
* ``user.employee_id.department_id.x_namlah_koloni_code``
* ``user.partner_id.x_namlah_koloni_code``

Sesuai ADR-002 D6, scope domain HANYA berasal dari kode koloni/department yang
sudah divalidasi lewat membership aktif (D3). Role dari membership aktif
berfungsi sebagai gate validasi, BUKAN cabang domain global: cabang role global
dapat membuka koloni lain yang memakai role yang sama sehingga dilarang. Akses
gudang mengikuti struktur ``hr.employee`` bukan ``company_ids``.

Admin/system (``base.group_system``) mendapat sentinel ``ALL`` dan domain
restriction menjadi TRUE. Fungsi di modul ini sengaja murni Python supaya bisa
diuji tanpa registry/DB; kelas ``ResUsers`` hanya adapter untuk ``ir.access``.
"""

from odoo import models

ALL_KOLONI_CODES = 'ALL'

_CODE_FIELD = 'x_namlah_koloni_code'
_DEPARTMENT_FIELD = 'x_namlah_department_id'
_ROLE_FIELD = 'x_namlah_role_code'
_ROLE_PATH = f'{_DEPARTMENT_FIELD}.employee_ids.{_ROLE_FIELD}'


def _clean_code(value):
    """Normalisasi kode koloni: string tanpa spasi, False bila kosong."""
    return (value or '').strip() or False


def allowed_koloni_codes(user):
    """Kode koloni yang boleh dilihat user.

    Return ``ALL_KOLONI_CODES`` ('ALL') untuk admin/system, otherwise a sorted
    tuple of unique non-empty codes. Tidak memakai ``company_ids``.

    ADR-002 D3/D6: scope koloni HANYA diakui bila membership aktif. Mirror
    ``x_namlah_koloni_code`` pada employee/department/partner adalah data
    turunan; bila membership tidak aktif, kembalikan tuple kosong (domain
    restriction menjadi FALSE) agar role/koloni lama tidak membuka akses.
    """
    has_group = getattr(user, 'has_group', None)
    if has_group and has_group('base.group_system'):
        return ALL_KOLONI_CODES

    # Baca lewat sudo bila tersedia: employee/department bukan data yang boleh
    # menghalangi evaluation restriction warehouse.
    reader = user.sudo() if hasattr(user, 'sudo') else user

    employee = getattr(reader, 'employee_id', None)
    partner = getattr(reader, 'partner_id', None)
    membership = getattr(employee, 'x_membership_id', None) if employee else None
    if not membership and partner:
        membership = getattr(partner, 'x_membership_id', None)
    if not _membership_is_active(membership):
        return ()

    codes = set()
    if employee:
        code = _clean_code(getattr(employee, _CODE_FIELD, None))
        if code:
            codes.add(code)
        department = getattr(employee, 'department_id', None)
        if department:
            code = _clean_code(getattr(department, _CODE_FIELD, None))
            if code:
                codes.add(code)

    if partner:
        code = _clean_code(getattr(partner, _CODE_FIELD, None))
        if code:
            codes.add(code)

    return tuple(sorted(codes))


def _membership_is_active(membership):
    """Gate D3: role hanya diakui bila membership aktif dan belum expired."""
    if not membership:
        return False
    if getattr(membership, 'x_status', None) not in ('active',):
        return False
    if getattr(membership, 'x_active', True) is False:
        return False
    return getattr(membership, 'x_renewal_state', None) not in ('expired',)


def allowed_roles(user):
    """Role yang diakui untuk user dari membership aktif (ADR-002 D3/D6).

    Sumber kanonik adalah ``hr.employee.x_membership_id``. Partner dipakai
    hanya sebagai fallback bila employee tidak punya relasi langsung. Kode
    role dari field mirror tanpa membership aktif **tidak** diterima.
    """
    reader = user.sudo() if hasattr(user, 'sudo') else user
    employee = getattr(reader, 'employee_id', None)
    partner = getattr(reader, 'partner_id', None)
    if not employee and partner:
        employee = getattr(partner, 'x_namlah_employee_id', None)
    membership = getattr(employee, 'x_membership_id', None) if employee else None
    if not membership and partner:
        membership = getattr(partner, 'x_membership_id', None)
    if not _membership_is_active(membership):
        return ()
    role = _clean_code(getattr(membership, _ROLE_FIELD, None))
    return (role,) if role else ()


def koloni_acl_domain(codes, roles=()):
    """Domain restriction deterministik untuk stock.location/picking/move.

    Scope selalu bermuara pada ``codes`` yang sudah divalidasi (D3/D6):

    * sentinel 'ALL' -> ``[]`` (TRUE, admin melihat semua);
    * ``codes`` kosong dan bukan sentinel -> ``[('id', '=', False)]`` (FALSE),
      terlepas dari nilai ``roles`` (fail closed);
    * ada kode -> kode koloni langsung ATAU kode pada department terkait.

    ``roles`` tetap diterima untuk kompatibilitas pemanggil lama, tetapi
    sengaja TIDAK dipakai sebagai scope. ADR-002 D6 melarang cabang role global
    ``x_namlah_department_id.employee_ids.x_namlah_role_code`` karena dapat
    membuka koloni lain yang kebetulan memakai role yang sama.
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
        # ``roles`` diteruskan hanya untuk kompatibilitas tanda tangan helper;
        # D6 melarang role melebarkan scope di luar kode koloni tervalidasi.
        return koloni_acl_domain(allowed_koloni_codes(self), allowed_roles(self))
