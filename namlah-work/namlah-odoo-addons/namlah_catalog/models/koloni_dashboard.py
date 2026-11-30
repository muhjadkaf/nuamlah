from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

_KOLONI_PARTNER_DOMAIN = [('x_namlah_is_koloni', '=', True)]
_NONE_CODE = '__none__'


class XNamlahKoloniDashboard(models.TransientModel):
    """Dashboard Ratu — katalog koloninya sendiri.

    Scope dihitung server-side dari `company_ids` user pemanggil (company ->
    partner.`x_namlah_koloni_code`), fallback ke kode koloni partner user.
    Setiap method memverifikasi scope ekspor eksplisit — tidak mengandalkan
    restriction `ir.access` saja. `base.group_system` (Institute) melihat semua
    koloni.
    """

    _name = 'x_namlah.koloni.dashboard'
    _description = 'Dashboard Ratu — katalog koloni sendiri (scoped)'

    # ------------------------------------------------------------- scope
    @api.model
    def _koloni_codes(self):
        user = self.env.user
        if user.has_group('base.group_system'):
            partners = self.env['res.partner'].sudo().search(_KOLONI_PARTNER_DOMAIN)
            codes = [c for c in partners.mapped('x_namlah_koloni_code') if c]
            return codes or [_NONE_CODE]
        codes = [
            p.x_namlah_koloni_code
            for p in user.company_ids.partner_id
            if p.x_namlah_koloni_code
        ]
        if not codes:
            own = (user.partner_id.x_namlah_koloni_code or '').strip()
            if own:
                codes = [own]
        return codes or [_NONE_CODE]

    @api.model
    def _check_ratu(self):
        user = self.env.user
        ok = (
            user.has_group('namlah_security.group_namlah_ratu')
            or user.has_group('namlah_security.group_namlah_admin')
            or user.has_group('base.group_system')
        )
        if not ok:
            raise AccessError(_('Hanya Ratu/Admin koloni yang boleh membuka dashboard ini.'))

    @api.model
    def _scoped_submission(self, submission_id):
        self._check_ratu()
        try:
            submission_id = int(submission_id)
        except (TypeError, ValueError):
            raise UserError(_('ID submission tidak valid.'))
        sub = self.env['x_namlah.product.submission'].browse(submission_id).exists()
        if not sub:
            raise UserError(_('Submission tidak ditemukan.'))
        if (sub.x_koloni_code or '') not in self._koloni_codes():
            raise AccessError(_('Submission ini milik koloni lain.'))
        return sub

    # ------------------------------------------------------------ helpers
    @api.model
    def _koloni_name(self, codes):
        if self.env.user.has_group('base.group_system'):
            return 'Semua Koloni (Institute)'
        if not codes or codes == [_NONE_CODE]:
            return 'Koloni Anda'
        partner = self.env['res.partner'].sudo().search([
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_koloni_code', 'in', codes),
        ], limit=1)
        return partner.name or codes[0]

    @api.model
    def _sub_row(self, sub):
        return {
            'id': sub.id,
            'name': sub.x_name or '',
            'kind': sub.x_kind or 'survey',
            'price': sub.x_price or 0.0,
            'category': sub.x_category_id.complete_name if sub.x_category_id else (sub.x_category or ''),
            'uom': sub.x_uom or 'Unit',
            'status': sub.x_status or 'pending',
            'sellOnLokalmart': bool(sub.x_sell_on_lokalmart),
            'storeName': sub.x_store_partner_id.name if sub.x_store_partner_id else '',
            'submittedByName': sub.x_submitted_by_partner_id.name if sub.x_submitted_by_partner_id else '',
            'createDate': fields.Datetime.to_string(sub.create_date) if sub.create_date else '',
        }

    # ------------------------------------------------------------ queries
    @api.model
    def get_data(self):
        self._check_ratu()
        codes = self._koloni_codes()
        dom = [('x_koloni_code', 'in', codes)]
        Sub = self.env['x_namlah.product.submission']
        Task = self.env['project.task']

        pending = Sub.search_count(dom + [('x_status', '=', 'pending')])
        published = Sub.search_count(dom + [('x_status', '=', 'published')])
        rejected = Sub.search_count(dom + [('x_status', '=', 'rejected')])
        for_sale = Sub.search_count(dom + [('x_status', '=', 'published'), ('x_sell_on_lokalmart', '=', True)])

        kurasi_aktif = Task.search_count([
            ('project_id.x_namlah_is_kurasi', '=', True),
            ('x_namlah_koloni_code', 'in', codes),
            ('stage_id.fold', '=', False),
        ])
        aliansi = self.env['x_namlah.koloni.link'].search_count([
            ('x_status', '=', 'approved'),
            '|',
            ('x_from_koloni_code', 'in', codes),
            ('x_to_koloni_code', 'in', codes),
        ])
        mega = self.env['x_namlah.mega.catalog.pick'].search_count([
            ('x_active', '=', True),
            ('x_source_koloni_code', 'in', codes),
        ])

        pending_rows = Sub.search(
            dom + [('x_status', '=', 'pending')],
            limit=10, order='create_date asc',
        ).mapped(self._sub_row)
        published_rows = Sub.search(
            dom + [('x_status', '=', 'published')],
            limit=100, order='write_date desc',
        ).mapped(self._sub_row)

        return {
            'koloniCodes': codes if codes != [_NONE_CODE] else [],
            'koloniName': self._koloni_name(codes),
            'isInstitute': self.env.user.has_group('base.group_system'),
            'kpi': {
                'pending': pending,
                'published': published,
                'rejected': rejected,
                'forSale': for_sale,
                'kurasiAktif': kurasi_aktif,
                'aliansiAktif': aliansi,
                'megaPick': mega,
            },
            'pendingItems': pending_rows,
            'publishedItems': published_rows,
        }

    # ------------------------------------------------------------ actions
    @api.model
    def action_publish(self, submission_id):
        sub = self._scoped_submission(submission_id)
        if sub.x_status != 'pending':
            raise UserError(_('Hanya usulan berstatus menunggu yang bisa diterbitkan.'))
        vals = {
            'name': sub.x_name,
            'default_code': sub.x_sku or False,
            'list_price': sub.x_price or 0.0,
            'sale_ok': True,
            'purchase_ok': True,
        }
        if sub.x_image_1920:
            vals['image_1920'] = sub.x_image_1920
        product = sub.x_product_id
        if product:
            product.write(vals)
        else:
            product = self.env['product.product'].create(vals)
        sub.write({
            'x_status': 'published',
            'x_product_id': product.id,
            'x_reviewed_by_partner_id': self.env.user.partner_id.id,
        })
        task = sub.x_task_id
        if task:
            terbit = task.project_id._namlah_kurasi_stage('Terbit')
            if terbit:
                task.namlah_set_stage(stage=terbit, proof_status='approved')
            task.message_post(
                body=Markup('Produk diterbitkan sebagai <b>%s</b> lewat Dashboard Koloni Saya.') % escape(product.display_name))
        return {'ok': True, 'productId': product.id}

    @api.model
    def action_reject(self, submission_id, reason=None):
        sub = self._scoped_submission(submission_id)
        if sub.x_status != 'pending':
            raise UserError(_('Hanya usulan berstatus menunggu yang bisa ditolak.'))
        reason = (reason or '').strip()[:256] or 'Ditolak lewat Dashboard Koloni Saya.'
        sub.write({
            'x_status': 'rejected',
            'x_rejection_reason': reason,
            'x_reviewed_by_partner_id': self.env.user.partner_id.id,
        })
        task = sub.x_task_id
        if task:
            ditolak = task.project_id._namlah_kurasi_stage('Ditolak')
            if ditolak:
                task.namlah_set_stage(stage=ditolak, proof_status='rejected')
            task.message_post(
                body=Markup('Usulan produk ditolak lewat Dashboard Koloni Saya: %s') % escape(reason))
        return {'ok': True}

    @api.model
    def toggle_sell(self, submission_id):
        sub = self._scoped_submission(submission_id)
        if sub.x_status != 'published':
            raise UserError(_('Hanya produk berstatus terbit yang bisa diatur penjualannya di LokalMart.'))
        sub.write({'x_sell_on_lokalmart': not sub.x_sell_on_lokalmart})
        return {'ok': True, 'sellOnLokalmart': bool(sub.x_sell_on_lokalmart)}
