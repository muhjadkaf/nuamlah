"""Idempotent reconciliation/load for accounting data conflicts on DB namlah."""

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    from odoo import SUPERUSER_ID, api
    try:
        from odoo.addons.namlah_accounting.hooks import _load_safe_data_file, _SAFE_DATA_FILES
    except Exception:
        _logger.exception('namlah_accounting migration: cannot import hooks')
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    for filename in _SAFE_DATA_FILES:
        try:
            _load_safe_data_file(env, 'namlah_accounting', filename)
        except Exception:
            _logger.exception('namlah_accounting migration: failed %s', filename)
