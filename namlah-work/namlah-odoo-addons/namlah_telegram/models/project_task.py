from odoo import fields, models

from ..services.telegram_sender import send_telegram


class ProjectTask(models.Model):
    _inherit = 'project.task'

    def _namlah_on_mission_event(self, event_type, payload):
        """Fase 2: efek samping Telegram lewat hook owner, bukan override write().

        Owner memanggil hook ini setelah event ``misi.*`` berhasil ditulis.
        Exception di sini ditangkap owner, jadi tidak membatalkan write task.
        """
        res = super()._namlah_on_mission_event(event_type, payload)
        if event_type == 'misi.selesai':
            for task in self:
                stage_name = payload.get('new_stage') or task.stage_id.name or '-'
                task._namlah_tg_notify_assignees(
                    f"Task *{task.name}* masuk stage '{stage_name}' (selesai)."
                )
        elif event_type == 'misi.diambil':
            new_ids = payload.get('assignee_ids') or []
            if new_ids:
                partners = self.env['res.users'].browse(new_ids).mapped('partner_id')
                for task in self:
                    if partners:
                        send_telegram(
                            self.env, partners,
                            (f'Halo! Anda ditugaskan task *{task.name}* di project "{task.project_id.name}".\n'
                             f'Cek detailnya di aplikasi/Odoo Namlah.'),
                            purpose='notification', res_model='project.task', res_id=task.id,
                            koloni_code=task.x_namlah_koloni_code,
                        )
        return res

    def _namlah_tg_task_text(self, manual=False):
        self.ensure_one()
        lines = [f'Update task *{self.name}* (project "{self.project_id.name}"):']
        lines.append(f'- Stage: {self.stage_id.name}')
        if self.x_namlah_proof_status and self.x_namlah_proof_status != 'none':
            lines.append(f'- Proof: {self.x_namlah_proof_status}')
        if self.x_namlah_plan_code:
            lines.append(f'- Plan: {self.x_namlah_plan_code}')
        if getattr(self, 'x_namlah_koloni_code', False):
            lines.append(f'- Koloni: {self.x_namlah_koloni_code}')
        if manual:
            lines.append('_(pesan dikirim manual dari Odoo)_')
        return '\n'.join(lines)

    def _namlah_tg_notify_assignees(self, body=None):
        partners = self.mapped('user_ids.partner_id')
        if not partners:
            return self.env['x_namlah.telegram.message']
        return send_telegram(
            self.env, partners,
            body or self._namlah_tg_task_text(),
            purpose='notification', res_model='project.task', res_id=self.id,
            koloni_code=self.x_namlah_koloni_code,
        )

    def action_send_telegram(self):
        """Tombol 'Kabari Telegram' — kabarkan status task ke semua assignee."""
        logs = self.env['x_namlah.telegram.message']
        for task in self:
            logs += task._namlah_tg_notify_assignees(task._namlah_tg_task_text(manual=True))
        sent = len(logs.filtered(lambda m: m.state == 'sent'))
        failed = len(logs.filtered(lambda m: m.state == 'failed'))
        skipped = len(logs) - sent - failed
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Telegram',
                'message': f'{sent} terkirim · {skipped} dilewati · {failed} gagal (lihat Menu Namlah Koloni › Telegram Log).',
                'type': 'danger' if failed else 'success',
                'sticky': False,
            },
        }
