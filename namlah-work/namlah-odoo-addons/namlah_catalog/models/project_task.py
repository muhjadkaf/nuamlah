from markupsafe import Markup, escape

from odoo import _, fields, models

# Aksi Terbitkan/Tolak sudah menulis x_status lebih dulu; flag ini mencegah
# write() di bawah memicu ulang aksi yang sama saat task dipindah stage.
NAMLAH_SUBMISSION_SYNC_SKIP = 'namlah_skip_submission_stage_sync'


class ProjectTask(models.Model):
    _inherit = 'project.task'

    x_submission_id = fields.Many2one(
        'x_namlah.product.submission',
        string='Usulan Produk',
        readonly=True,
        copy=False,
        ondelete='set null',
    )

    def write(self, vals):
        """Sinkronkan stage task kurasi ke status submission (dua arah).

        Perpindahan ke stage Terbit/Ditolak menjalankan aksi lengkap (membuat
        product master, reviewer, alasan) — bukan sekadar mengubah x_status.
        Kembali ke stage Diusulkan/Validasi Ratu mengembalikan usulan yang
        ditolak ke pending. Produk yang sudah published tidak pernah diundur.
        """
        sync = 'stage_id' in vals and not self.env.context.get(NAMLAH_SUBMISSION_SYNC_SKIP)
        before = {task.id: task.stage_id.id for task in self} if sync else {}
        result = super().write(vals)
        if not before:
            return result

        Submission = self.env['x_namlah.product.submission']
        for task in self:
            if before.get(task.id) == task.stage_id.id:
                continue
            project = task.project_id
            if not project or not (
                project.x_namlah_is_kurasi or task.x_namlah_plan_code == 'kurasi_katalog'
            ):
                continue
            sub = task.x_submission_id or Submission.search(
                [('x_task_id', '=', task.id)], limit=1)
            if not sub:
                continue

            terbit = project._namlah_kurasi_stage('Terbit')
            ditolak = project._namlah_kurasi_stage('Ditolak')
            scoped = task.with_context(**{NAMLAH_SUBMISSION_SYNC_SKIP: True})

            if terbit and task.stage_id.id == terbit.id:
                if sub.x_status == 'pending':
                    scoped.action_terbitkan_master()
                continue
            if ditolak and task.stage_id.id == ditolak.id:
                if sub.x_status == 'pending':
                    scoped.action_tolak_submission()
                continue

            # Kembali dari Ditolak sebelum produk diterbitkan → antre lagi.
            if sub.x_status == 'rejected' and not sub.x_product_id:
                reopen = [
                    stage.id for stage in (
                        project._namlah_kurasi_stage('Diusulkan'),
                        project._namlah_kurasi_stage('Validasi Ratu'),
                    ) if stage
                ]
                if reopen and task.stage_id.id in reopen:
                    sub.with_context(**{NAMLAH_SUBMISSION_SYNC_SKIP: True}).write({
                        'x_status': 'pending',
                        'x_rejection_reason': False,
                        'x_reviewed_by_partner_id': False,
                    })
        return result

    # ─────────────────────────────────────────────
    # Penerbitan master produk
    # ─────────────────────────────────────────────

    def _namlah_resolve_submission(self):
        self.ensure_one()
        return self.x_submission_id or self.env['x_namlah.product.submission'].search(
            [('x_task_id', '=', self.id)], limit=1)

    def _namlah_product_vals(self, sub):
        vals = {
            'name': sub.x_name,
            'default_code': sub.x_sku or False,
            'list_price': sub.x_price or 0.0,
            # Koin barang bekas: hanya yang "dijual" yang boleh masuk keranjang.
            'sale_ok': (sub.x_tawaran or 'jual') == 'jual',
            'purchase_ok': True,
        }
        if sub.x_image_1920:
            vals['image_1920'] = sub.x_image_1920
        return vals

    def action_terbitkan_master(self):
        """Ratu klik: buat/hubungkan product.product dari submission, pindah ke stage Terbit."""
        for task in self:
            sub = task._namlah_resolve_submission()
            if not sub:
                from odoo.exceptions import UserError
                raise UserError(_('Task ini bukan task kurasi produk.'))
            product = sub.x_product_id
            if product:
                product.write(task._namlah_product_vals(sub))
            else:
                product = self.env['product.product'].create(task._namlah_product_vals(sub))
            sub.write({
                'x_status': 'published',
                'x_product_id': product.id,
                'x_reviewed_by_partner_id': self.env.user.partner_id.id,
            })
            terbit = task.project_id._namlah_kurasi_stage('Terbit')
            if terbit:
                task.with_context(**{NAMLAH_SUBMISSION_SYNC_SKIP: True}).namlah_set_stage(
                    stage=terbit, proof_status='approved'
                )
            task.message_post(body=Markup('Produk diterbitkan sebagai <b>%s</b>.') % escape(product.display_name))
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Katalog',
                'message': 'Produk diterbitkan & submission jadi Published.',
                'type': 'success',
                'sticky': False,
            },
        }

    def action_tolak_submission(self):
        for task in self:
            sub = task._namlah_resolve_submission()
            if not sub:
                from odoo.exceptions import UserError
                raise UserError(_('Task ini bukan task kurasi produk.'))
            sub.write({
                'x_status': 'rejected',
                'x_rejection_reason': sub.x_rejection_reason or 'Ditolak oleh reviewer',
                'x_reviewed_by_partner_id': self.env.user.partner_id.id,
            })
            ditolak = task.project_id._namlah_kurasi_stage('Ditolak')
            if ditolak:
                task.with_context(**{NAMLAH_SUBMISSION_SYNC_SKIP: True}).namlah_set_stage(
                    stage=ditolak, proof_status='rejected'
                )
            task.message_post(body=Markup('Usulan produk ditolak: %s') % escape(sub.x_rejection_reason or ''))
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Katalog',
                'message': 'Usulan produk ditolak.',
                'type': 'warning',
                'sticky': False,
            },
        }
