"""Post-migration for namlah_project 20.0.5.1.0.

Adds platform foundation fields on x_namlah.work.template.
Columns are created by ORM; this migration normalizes defaults for existing rows.
"""

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    _logger.info("namlah_project 20.0.5.1.0: normalizing work template platform fields")
    cr.execute(
        """
        UPDATE x_namlah_work_template
           SET x_domain = COALESCE(NULLIF(x_domain, ''), 'operations'),
               x_creates_record = COALESCE(NULLIF(x_creates_record, ''), 'task'),
               x_version = COALESCE(NULLIF(x_version, ''), '1.0'),
               x_deprecated = COALESCE(x_deprecated, FALSE),
               x_audit_required = COALESCE(x_audit_required, TRUE)
         WHERE x_domain IS NULL OR x_domain = ''
            OR x_creates_record IS NULL OR x_creates_record = ''
            OR x_version IS NULL OR x_version = ''
            OR x_deprecated IS NULL
            OR x_audit_required IS NULL
        """
    )
