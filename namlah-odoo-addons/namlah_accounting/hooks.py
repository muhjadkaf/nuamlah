"""Post-init hook untuk mengisi analytic account koloni yang sudah ada.

Odoo 20 memanggil hook dengan signature ``hook(env)``.
"""

import logging
import os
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
        Model = env[model_name].sudo().with_context(active_test=False)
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
        # company-aware for account/journal (Odoo 20: company_ids on accounts)
        if model_name in ('account.account', 'account.journal'):
            company = env.company
            if 'company_id' in Model._fields:
                candidate = Model.search(domain + [('company_id', 'in', [company.id, False])], limit=1)
            elif 'company_ids' in Model._fields:
                candidate = Model.search(domain + [('company_ids', 'in', [company.id])], limit=1)
                if not candidate:
                    candidate = Model.search(domain, limit=1)
            else:
                candidate = Model.search(domain, limit=1)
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


def _xmlid_exists(env, module, xmlid):
    imd = env['ir.model.data'].sudo()
    if '.' in xmlid:
        mod, name = xmlid.split('.', 1)
    else:
        mod, name = module, xmlid
    return bool(imd.search([('module', '=', mod), ('name', '=', name)], limit=1))


def _missing_external_record_ids(env, module, filename):
    missing = []
    for rid, _model_name, _vals in _xml_records(module, filename):
        mod, name = rid.split('.', 1) if '.' in rid else (module, rid)
        if mod != module and not _xmlid_exists(env, module, rid):
            missing.append(rid)
    return set(missing)


def _filter_xml_missing_refs(env, module, filename, skip_record_ids=None):
    import os, tempfile
    skip_record_ids = set(skip_record_ids or [])
    path = f'{module}/{filename}'
    with file_open(path, 'rb') as fh:
        root = etree.parse(fh).getroot()
    changed = 0
    for rec in list(root.xpath('//record')):
        rid = rec.get('id')
        if rid in skip_record_ids:
            rec.getparent().remove(rec)
            changed += 1
            continue
        mod, name = rid.split('.', 1) if '.' in (rid or '') else (module, rid)
        if mod != module and not _xmlid_exists(env, module, rid):
            rec.getparent().remove(rec)
            changed += 1
            continue
        for f in list(rec.xpath('./field[@ref]')):
            ref = f.get('ref')
            if not ref:
                continue
            if not _xmlid_exists(env, module, ref):
                # drop optional missing external refs; keep required? unknown -> drop field
                rec.remove(f)
                changed += 1
    if changed == 0:
        return None
    fd, tmp = tempfile.mkstemp(suffix='.xml')
    os.close(fd)
    etree.ElementTree(root).write(tmp, encoding='utf-8', xml_declaration=True)
    return tmp


def _load_filtered_temp(env, module, filename, skip_ids):
    from odoo.tools.convert import convert_xml_import
    tmp = _filter_xml_missing_refs(env, module, filename, skip_ids)
    if not tmp:
        return False
    try:
        with open(tmp, 'rb') as fh:
            convert_xml_import(env, module, fh, {}, mode='init', noupdate=True)
        _logger.info('namlah_accounting: loaded %s with filtered missing refs/records', filename)
        return True
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def _load_safe_data_file(env, module, filename):
    """Load a data file safely; reconcile xmlids and skip missing external records."""
    cr = env.cr
    for attempt in ('direct', 'reconciled'):
        try:
            with cr.savepoint():
                if attempt == 'reconciled':
                    _reconcile_xmlids(env, module, filename)
                convert_file(env, module, filename, {}, mode='init', noupdate=True)
            _logger.info('namlah_accounting: loaded %s (%s)', filename, attempt)
            return
        except Exception as exc:
            _logger.warning('namlah_accounting: %s load skipped for %s: %s', attempt, filename, exc)
            msg = str(exc) + str(exc.__cause__ or '') + str(exc.__context__ or '')
            if 'Cannot update missing record' in msg:
                skip_ids = _missing_external_record_ids(env, module, filename)
                if skip_ids:
                    try:
                        with cr.savepoint():
                            _reconcile_xmlids(env, module, filename)
                            if _load_filtered_temp(env, module, filename, skip_ids):
                                return
                    except Exception as exc2:
                        _logger.warning('namlah_accounting: filtered load failed for %s: %s', filename, exc2)
    _logger.warning('namlah_accounting: gave up loading %s', filename)


def post_init_hook(env):
    env['res.partner'].sudo()._namlah_backfill_analytic_accounts()
    for filename in _SAFE_DATA_FILES:
        _load_safe_data_file(env, 'namlah_accounting', filename)
