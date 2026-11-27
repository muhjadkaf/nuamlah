"""project.task — activity Namlah saat task dibuat dan saat tahap selesai.

Seksi "Activities Odoo" di Beranda sebelumnya kosong karena tidak ada kode yang
membuat ``mail.activity``. Task/Order Namlah kini menulis activity secara otomatis.
"""
import logging

from odoo import api, models

from .activity import SKIP_CONTEXT, notify_task

_logger = logging.getLogger(__name__)


class ProjectTaskNamlah(models.Model):
    _inherit = 'project.task'

    @api.model_create_multi
    def create(self, vals_list):
        tasks = super().create(vals_list)
        if not self.env.context.get(SKIP_CONTEXT):
            for task in tasks:
                try:
                    notify_task(task, 'new')
                except Exception:
                    _logger.warning('Activity task baru gagal untuk %s', task.id, exc_info=True)
        return tasks

    def write(self, vals):
        before = {task.id: task.stage_id.id for task in self} if 'stage_id' in vals else {}
        result = super().write(vals)
        if not self.env.context.get(SKIP_CONTEXT) and 'stage_id' in vals:
            for task in self:
                stage = task.stage_id
                if before.get(task.id) != stage.id and stage and stage.fold:
                    try:
                        notify_task(task, 'done')
                    except Exception:
                        _logger.warning('Activity task selesai gagal untuk %s', task.id,
                                        exc_info=True)
        return result
