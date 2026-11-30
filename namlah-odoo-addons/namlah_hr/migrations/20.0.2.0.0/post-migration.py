"""ADR-002 (20.0.2.0.0) — backfill koloni `hr.department` dan relasi employee.

* partner `x_namlah_is_koloni=True` → satu `hr.department` per kode koloni;
  department baru berstatus `active` dan memakai analytic account yang sudah
  dikelola `namlah_accounting` bila modul itu terpasang;
* partner dengan `x_namlah_semut_id` → `x_namlah_employee_id` bila cocok dengan
  tepat satu `hr.employee` (ambiguitas dilewati, tidak auto-merge).

Idempoten: hanya field kosong yang diisi; dijalankan ulang tidak menambah
department/analytic account baru.
"""

import logging
import re

_logger = logging.getLogger(__name__)

_SYNC_SKIP_CONTEXT = {'namlah_skip_employee_partner_sync': True}


def _code_from_partner(partner):
    """Kode koloni fallback bila partner koloni lama belum punya kode."""
    code = (partner.x_namlah_koloni_code or '').strip()
    if code:
        return code
    raw = re.sub(r'[^0-9a-z]+', '_', (partner.name or '').lower()).strip('_')
    return raw or 'koloni_%s' % partner.id


def _analytic_for(env, code, partner):
    """Pakai helper namlah_accounting bila ada; jika tidak, cari yang sudah ada."""
    Partner = env['res.partner'].sudo()
    if hasattr(Partner, '_namlah_ensure_analytic_for_code'):
        return Partner._namlah_ensure_analytic_for_code(code, partner)
    Analytic = env['account.analytic.account'].sudo()
    if 'code' in Analytic._fields:
        return Analytic.search([('code', '=', code)], limit=1)
    return Analytic.browse()


def migrate(cr, version):
    if not version:
        # Instalasi baru: tidak ada data lama.
        return

    from odoo import SUPERUSER_ID, api

    env = api.Environment(cr, SUPERUSER_ID, {})
    Partner = env['res.partner'].sudo()
    Department = env['hr.department'].sudo()
    Employee = env['hr.employee'].sudo()
    if ('x_namlah_is_koloni' not in Partner._fields
            or 'x_namlah_status' not in Department._fields
            or 'x_namlah_employee_id' not in Partner._fields):
        _logger.warning('ADR-002: field HR belum tersedia; backfill dilewati')
        return

    created_departments = 0
    for partner in Partner.search([('x_namlah_is_koloni', '=', True)]):
        code = _code_from_partner(partner)
        department = Department.search(
            [('x_namlah_koloni_code', '=', code)], limit=1)
        if not department:
            department = Department.create({
                'name': partner.name or code,
                'x_namlah_koloni_code': code,
                'x_namlah_status': 'active',
            })
            created_departments += 1

        partner_vals = {}
        department_vals = {}
        if not partner.x_namlah_koloni_code:
            partner_vals['x_namlah_koloni_code'] = code
        if not department.x_namlah_analytic_account_id:
            analytic = _analytic_for(env, code, partner)
            if analytic:
                department_vals['x_namlah_analytic_account_id'] = analytic.id
        if partner_vals:
            partner.with_context(**_SYNC_SKIP_CONTEXT).write(partner_vals)
        if department_vals:
            department.write(department_vals)

    linked = 0
    partners = Partner.search([
        ('x_namlah_semut_id', '!=', False),
        ('x_namlah_employee_id', '=', False),
    ])
    for partner in partners:
        matches = Employee.search(
            [('x_namlah_semut_id', '=', partner.x_namlah_semut_id)], limit=2)
        if len(matches) != 1:
            # Kosong / duplikat Semut-ID: jangan menebak.
            continue
        partner.with_context(**_SYNC_SKIP_CONTEXT).write(
            {'x_namlah_employee_id': matches.id})
        linked += 1

    _logger.info(
        'ADR-002 HR: %s department dibuat, %s partner terhubung ke employee',
        created_departments, linked)
