from markupsafe import Markup, escape

from odoo import _, api, fields, models


class XNamlahProductSubmission(models.Model):
    _inherit = 'x_namlah.product.submission'

    x_task_id = fields.Many2one(
        'project.task',
        string='Task Kurasi',
        readonly=True,
        copy=False,
        ondelete='set null',
    )

    @api.model_create_multi
    def create(self, vals_list):
        submissions = super().create(vals_list)
        for sub in submissions:
            sub._namlah_link_product()
            sub._namlah_ensure_task()
        return submissions

    # ─────────────────────────────────────────────
    # Tautan otomatis ke master product by SKU
    # ─────────────────────────────────────────────
    def _namlah_link_product(self):
        """Autofill x_product_id bila kosong & SKU cocok dengan product (exact, case-insensitive)."""
        for sub in self:
            if sub.x_product_id:
                continue
            sku = (sub.x_sku or '').strip()
            if not sku:
                continue
            product = self.env['product.product'].sudo().search(
                [('default_code', '=ilike', sku)], limit=1)
            if product:
                sub.x_product_id = product.id

    # ─────────────────────────────────────────────
    # Pembuat task kurasi
    # ─────────────────────────────────────────────

    def _namlah_find_kurator_users(self):
        """User (portal/internal) yang partner-nya terhubung ke koloni ini; ratu diprioritaskan."""
        self.ensure_one()
        code = (self.x_koloni_code or '').strip()
        partner_domain = [('x_namlah_koloni_code', '=', code)] if code else []
        partners = self.env['res.partner'].search(partner_domain)
        users = self.env['res.users'].search([('partner_id', 'in', partners.ids)])
        ratu_group = self.env.ref('namlah_security.group_namlah_ratu', raise_if_not_found=False)
        admin_group = self.env.ref('namlah_security.group_namlah_admin', raise_if_not_found=False)
        groups = self.env['res.groups']
        if ratu_group:
            groups |= ratu_group
        if admin_group:
            groups |= admin_group
        if groups:
            ratu_users = users.filtered(lambda u: bool(set(u.all_group_ids.ids) & set(groups.ids)))
            if ratu_users:
                return ratu_users[:5]
        return users[:5]

    def _namlah_koloni_company_id(self):
        """Company koloni pemilik task kurasi.

        Di produksi `namlah_web_backend` mengisi `company_id` submission dari
        kode koloni. Pada DB yang belum memasang modul itu field masih default
        company root, sehingga task/project kurasi akan tersembunyi dari Ratu
        oleh record rule multi-company. Petakan ulang lewat partner koloni
        yang menjadi `partner_id` company.
        """
        self.ensure_one()
        code = (self.x_koloni_code or '').strip()
        company = self.env['res.company']
        if code:
            partners = self.env['res.partner'].sudo().search([
                ('x_namlah_koloni_code', '=', code),
            ])
            company = self.env['res.company'].sudo().search([
                ('partner_id', 'in', partners.ids),
            ], limit=1)
        if company:
            return company.id
        own = self.company_id
        if own and code and (own.partner_id.x_namlah_koloni_code or '').strip() == code:
            return own.id
        return False

    def _namlah_ensure_task(self):
        self.ensure_one()
        if self.x_task_id:
            return self.x_task_id
        if self.x_status != 'pending':
            return False

        Project = self.env['project.project']
        company_id = self._namlah_koloni_company_id()
        project = Project._namlah_get_kurasi_project(
            self.x_koloni_code, company_id=company_id)
        stage = project._namlah_kurasi_stage('Diusulkan')
        assignees = self._namlah_find_kurator_users()
        submitted_semut = (
            getattr(self.x_submitted_by_partner_id, 'x_namlah_semut_id', False) or ''
        )
        description = Markup(
            '<p>Usulan <b>%(name)s</b> (%(kind)s) dari <b>%(by)s</b> menunggu validasi ratu.</p>'
            '<ul><li>SKU: %(sku)s</li><li>Harga: Rp %(price)s</li><li>Kategori usulan: %(cat)s</li></ul>'
            '<p>%(notes)s</p>'
        ) % {
            'name': escape(self.x_name or ''),
            'kind': escape(self.x_kind or ''),
            'by': escape(self.x_submitted_by_partner_id.name or '?'),
            'sku': escape(self.x_sku or '-'),
            'price': f'{self.x_price or 0:,.0f}'.replace(',', '.'),
            'cat': escape(self.x_category or '-'),
            'notes': escape(self.x_notes or ''),
        }

        vals = {
            'name': f'Kurasi: {self.x_name}',
            'project_id': project.id,
            'stage_id': stage.id if stage else False,
            'user_ids': [(6, 0, assignees.ids)],
            'x_namlah_koloni_code': self.x_koloni_code,
            'x_namlah_plan_code': 'kurasi_katalog',
            'x_namlah_semut_id': submitted_semut,
            'x_namlah_role_code': 'ratu',
            'description': description,
            'x_submission_id': self.id,
        }
        if company_id:
            vals['company_id'] = company_id
        task = self.env['project.task'].namlah_create_mission(vals)
        self.x_task_id = task.id
        task.message_post(body=Markup('Task kurasi dibuat untuk usulan produk <b>%s</b>.') % escape(self.x_name or ''))

        # Notifikasi WA ke ratu terkait (best-effort, tidak menggagalkan transaksi)
        try:
            from odoo.addons.namlah_whatsapp.services.whatsapp_sender import send_whatsapp
            targets = assignees.mapped('partner_id') or self.x_submitted_by_partner_id
            if targets:
                body = (
                    f'Usulan produk baru "{self.x_name}" di koloni '
                    f'{self.x_koloni_code or "Umum"} menunggu validasi ratu. '
                    f'Cek task "Kurasi: {self.x_name}" di Project.'
                )
                send_whatsapp(
                    self.env, targets, body,
                    res_model='x_namlah.product.submission', res_id=self.id,
                    koloni_code=self.x_koloni_code,
                )
        except Exception:
            pass
        return task

    def action_view_task(self):
        self.ensure_one()
        if not self.x_task_id:
            self._namlah_ensure_task()
        task = self.x_task_id
        if not task:
            return {'type': 'ir.actions.client', 'tag': 'display_notification',
                    'params': {'title': 'Katalog', 'message': 'Task kurasi tidak tersedia (usulan ini tidak pending).',
                               'type': 'warning', 'sticky': False}}
        return {
            'type': 'ir.actions.act_window',
            'name': 'Task Kurasi',
            'res_model': 'project.task',
            'res_id': task.id,
            'view_mode': 'form',
        }
