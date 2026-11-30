from odoo import fields, models


class ProjectTask(models.Model):
    _inherit = 'project.task'

    x_namlah_pinjam_id = fields.Many2one(
        'x_namlah.pinjam',
        string='Transaksi Pinjam',
        ondelete='set null',
        index=True,
        copy=False,
    )
    x_namlah_pinjam_mode = fields.Selection(
        string='Mode Pinjam',
        related='x_namlah_pinjam_id.x_mode',
        store=True,
        readonly=True,
    )
    x_namlah_pinjam_serial = fields.Char(
        string='Serial QR',
        related='x_namlah_pinjam_id.x_serial',
        store=True,
        readonly=True,
    )

    def action_pinjam_confirm(self):
        for task in self:
            if task.x_namlah_pinjam_id:
                task.x_namlah_pinjam_id.action_confirm()
        return True

    def action_pinjam_return(self):
        for task in self:
            if task.x_namlah_pinjam_id:
                task.x_namlah_pinjam_id.action_return()
        return True

    def action_pinjam_cancel(self):
        for task in self:
            if task.x_namlah_pinjam_id:
                task.x_namlah_pinjam_id.action_cancel()
        return True
