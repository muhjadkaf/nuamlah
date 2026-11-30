"""Post-init hook untuk mengisi analytic account koloni yang sudah ada.

Odoo 20 memanggil hook dengan signature ``hook(env)``.
"""

import logging
from lxml import etree

from odoo.tools import convert_file, file_open

_logger = logging.getLogger(__name__)

_SAFE_DATA_FILES = [
    'data/account_account.xml',
    'data/product_category.xml',
    'data/product_trip.xml',
    'data/journal.xml',
]

# Unique-key hints for reconciling existing DB records to module xmlids.
_UNIQUE_HINTS = {
    'account.account': ['code'],
    'account.journal': ['code'],
    'product.category': ['name'],
    'product.template': ['default_code', 'name'],
    'product.product': ['default_code'],
}


def _xml_records(module, filename):
    path = f'{module}/{filename}'
    with file_open(path, 'rb') as fh:
        root = etree.parse(fh).getroot()
    for rec in root.xpath('//record'):
        rid = rec.get('id')
        model = rec.get('model')
        if not rid or not model:
            continue
        vals = {}
        for f in rec.xpath('./field'):
            name = f.get('name')
            if not name:
                continue
            if f.get('ref'):
                vals[name] = ('ref', f.get('ref'))
            elif f.get('eval'):
                vals[name] = ('eval', f.get('eval'))
            else:
                vals[name] = ('text', (f.text or '').strip())
        yield rid, model, vals


def _reconcile_xmlids(env, module, filename):
    """Map existing records to xmlids when convert_file conflicts on unique codes."""
    imd = env['ir.model.data'].sudo()
    reconciled = 0
    for rid, model_name, vals in _xml_records(module, filename):
        xmlid = f'{module}.{rid}'
        if imd.search([('module', '=', module), ('name', '=', rid)], limit=1):
            continue
        if model_name not in env:
            continue
        Model = env[model_name].sudo()
        hints = _UNIQUE_HINTS.get(model_name, [])
        domain = []
        for hint in hints:
            if hint not in vals or vals[hint][0] != 'text':
                continue
            value = vals[hint][1]
            if value:
                domain = [(hint, '=', value)]
                break
        if not domain:
            continue
        # company-aware for account/journal
        if 'company_id' in Model._fields and model_name in ('account.account', 'account.journal'):
            company = env.company
            candidate = Model.search(domain + [('company_id', 'in', [company.id, False])], limit=1)
        else:
            candidate = Model.search(domain, limit=1)
        if not candidate:
            continue
        imd.create({
            'module': module,
            'name': rid,
            'model': model_name,
            'res_id': candidate.id,
            'noupdate': True,
        })
        reconciled += 1
    if reconciled:
        _logger.info('namlah_accounting: reconciled %s xmlids from %s', reconciled, filename)
    return reconciled


def _load_safe_data_file(env, module, filename):
    """Load a data file safely; reconcile xmlids on unique-code conflicts."""
    cr = env.cr
    try:
        with cr.savepoint():
            convert_file(env, module, filename, {}, mode='init', noupdate=True)
        _logger.info('namlah_accounting: loaded %s', filename)
        return
    except Exception as exc:
        _logger.warning(
            'namlah_accounting: direct load skipped for %s: %s', filename, exc,
        )
    try:
        with cr.savepoint():
            _reconcile_xmlids(env, module, filename)
            convert_file(env, module, filename, {}, mode='init', noupdate=True)
        _logger.info('namlah_accounting: loaded %s after xmlid reconciliation', filename)
    except Exception as exc:
        _logger.warning(
            'namlah_accounting: skipped %s after reconciliation attempt: %s', filename, exc,
        )


def post_init_hook(env):
    env['res.partner'].sudo()._namlah_backfill_analytic_accounts()
    for filename in _SAFE_DATA_FILES:
        _load_safe_data_file(env, 'namlah_accounting', filename)
