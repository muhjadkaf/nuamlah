"""F2 — helper jurnal Namlah: analytic koloni, approval Y-7, activity PIC.

Modul ini sengaja tidak bergantung pada ``namlah_api`` supaya tetap bisa
di-update tanpa menyentuh module API yang sedang dikembangkan owner. Helper di
sini dipakai oleh rekap kasir (sale_order.py) dan rekap driver (project_task.py).
"""
import logging
import uuid

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

APPROVAL_PARAM = 'namlah.journal_approval_limit'
APPROVAL_DEFAULT = 1000000.0
ACTIVITY_APPROVAL = 'Jurnal Perlu Approval PIC — Namlah'

ROLE_RATU = 'ratu'
ROLE_PIC = 'pic'


class AccountMoveNamlah(models.Model):
    _inherit = 'account.move'

    x_namlah_rekap_key = fields.Char(
        string='Namlah Rekap Key', index=True, copy=False, readonly=True,
        help='Kunci idempotensi: REKAP-KASIR|<tanggal>|<koloni>|<kasir>[|urutan]')
    x_namlah_approval = fields.Selection([
        ('none', 'Tanpa approval'),
        ('ratu', 'Disetujui Ratu'),
        ('pic', 'Menunggu approval PIC'),
    ], string='Namlah Approval', default='none', copy=False, index=True)
    x_namlah_role_code = fields.Char(string='Namlah Role Code', index=True, copy=False)

    _NAMLAH_AUDIT_FIELDS = (
        'state', 'amount_total', 'partner_id', 'journal_id', 'date',
        'x_namlah_approval', 'x_namlah_rekap_key', 'x_namlah_role_code',
    )

    @staticmethod
    def _namlah_audit_val(v):
        if hasattr(v, 'ids'):
            return v.ids
        if hasattr(v, 'id'):
            return v.id
        return v

    def write(self, vals):
        tracked = [f for f in self._NAMLAH_AUDIT_FIELDS if f in vals and f in self._fields]
        old = {}
        if tracked:
            for rec in self:
                old[rec.id] = {f: self._namlah_audit_val(rec[f]) for f in tracked}
        res = super().write(vals)
        Event = self.env.get('x_namlah.event')
        if tracked and Event is not None:
            for rec in self:
                before = old.get(rec.id, {})
                after = {f: self._namlah_audit_val(rec[f]) for f in tracked}
                changes = {f: {'before': before.get(f), 'after': after.get(f)}
                           for f in tracked if before.get(f) != after.get(f)}
                if not changes:
                    continue
                try:
                    event_id = f'evt-{uuid.uuid4().hex[:16]}'
                    Event.sudo().create({
                        'x_event_id': event_id,
                        'x_type': 'account.move.audit.write',
                        'x_waktu': fields.Datetime.now(),
                        'x_asal': 'namlah_accounting',
                        'x_aktor': self.env.user.login or str(self.env.uid),
                        'x_koloni': 'GLOBAL',
                        'x_kunci_idempoten': f'account.move.audit.write:{rec.id}:{event_id}',
                        'x_payload': {'move_id': rec.id, 'move_name': rec.name, 'changes': changes},
                    })
                except Exception:
                    _logger.exception('account.move audit write failed for %s', rec.id)
        return res

    # ------------------------------------------------------------- analytic (Y-1)
    @api.model
    def _namlah_analytic_distribution(self, koloni_code):
        """Distribution JSON {analytic_id: 100} untuk kode koloni (idempoten)."""
        code = (koloni_code or '').strip()
        if not code:
            return {}
        analytic = self.env['res.partner'].sudo()._namlah_ensure_analytic_for_code(code)
        return {str(analytic.id): 100.0} if analytic else {}

    # --------------------------------------------------------------- approval (Y-7)
    @api.model
    def _namlah_approval_limit(self):
        # Odoo 20: get_param() diganti get_float()/get_str()/get_int().
        return float(self.env['ir.config_parameter'].sudo().get_float(
            APPROVAL_PARAM, APPROVAL_DEFAULT) or APPROVAL_DEFAULT)

    @api.model
    def _namlah_decide_approval(self, amount):
        return ROLE_RATU if float(amount or 0.0) <= self._namlah_approval_limit() else ROLE_PIC

    @api.model
    def _namlah_pic_users(self):
        """PIC koperasi/nasional: role pic/admin ATAU nama mengandung 'PIC'."""
        users = self.env['res.users'].sudo().search([
            ('active', '=', True),
            '|', ('partner_id.x_namlah_role_code', 'in', ('pic', 'admin')),
                 ('partner_id.name', 'ilike', 'PIC'),
        ])
        return users or self.env['res.users'].sudo().browse(2).exists().filtered('active')

    @api.model
    def _namlah_activity_type(self, name):
        ActivityType = self.env['mail.activity.type'].sudo()
        found = ActivityType.search([('name', '=', name)], limit=1)
        if found:
            return found
        try:
            return ActivityType.create({'name': name, 'category': 'default'})
        except Exception:
            _logger.warning('Gagal buat mail.activity.type %s; pakai To-Do', name, exc_info=True)
            return self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)

    def _namlah_request_pic_approval(self, amount, koloni_code, label):
        """Buat satu mail.activity per PIC untuk jurnal yang melewati limit."""
        self.ensure_one()
        if self.x_namlah_approval != ROLE_PIC:
            return 0
        model = self.env['ir.model'].sudo().search([('model', '=', 'account.move')], limit=1)
        activity_type = self._namlah_activity_type(ACTIVITY_APPROVAL)
        users = self._namlah_pic_users()
        if not model or not activity_type or not users:
            return 0
        rupiah = 'Rp ' + format(int(round(float(amount or 0.0))), ',').replace(',', '.')
        summary = '[Namlah] %s perlu approval PIC · %s · %s' % (
            label, rupiah, (koloni_code or '').strip() or '-')
        Activity = self.env['mail.activity'].sudo()
        made = 0
        for user in users:
            exists = Activity.search([
                ('res_model_id', '=', model.id),
                ('res_id', '=', self.id),
                ('activity_type_id', '=', activity_type.id),
                ('summary', '=', summary),
            ], limit=1)
            if exists:
                continue
            try:
                Activity.create({
                    'res_model_id': model.id,
                    'res_id': self.id,
                    'activity_type_id': activity_type.id,
                    'user_id': user.id,
                    'summary': summary,
                    'note': (
                        '<p>Jurnal <strong>%s</strong> bernilai %s (koloni %s) melewati '
                        'limit approval ratu. Mohon ditinjau dan dipost oleh PIC.</p>'
                    ) % (label, rupiah, (koloni_code or '').strip() or '-'),
                    'date_deadline': fields.Date.today(),
                    'automated': True,
                })
                made += 1
            except Exception:
                _logger.warning('Gagal activity approval PIC untuk move %s / user %s',
                                self.id, user.id, exc_info=True)
        return made

    def _namlah_post_or_request(self, amount, koloni_code, label):
        """Post bila disetujui ratu; bila tidak, biarkan draft + tagihan PIC."""
        self.ensure_one()
        if self.x_namlah_approval == ROLE_RATU:
            try:
                self.action_post()
                return 'posted'
            except Exception:
                _logger.warning('Gagal posting jurnal rekap %s; dibiarakan draft', self.id,
                                exc_info=True)
                return 'draft'
        self._namlah_request_pic_approval(amount, koloni_code, label)
        return 'draft'


class AccountMoveLineNamlah(models.Model):
    _inherit = 'account.move.line'

    x_namlah_role_code = fields.Char(string='Namlah Role Code', index=True, copy=False)
    x_namlah_semut_id = fields.Char(string='Namlah Semut ID', index=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        prepared = []
        for raw in vals_list:
            vals = dict(raw or {})
            if not vals.get('analytic_distribution') and vals.get('x_namlah_koloni_code'):
                distribution = self.env['account.move']._namlah_analytic_distribution(
                    vals['x_namlah_koloni_code'])
                if distribution:
                    vals['analytic_distribution'] = distribution
            prepared.append(vals)
        return super().create(prepared)

    def write(self, vals):
        if 'x_namlah_koloni_code' in vals and not vals.get('analytic_distribution'):
            for line in self:
                code = vals['x_namlah_koloni_code'] or line.x_namlah_koloni_code
                distribution = self.env['account.move']._namlah_analytic_distribution(code)
                if distribution:
                    super(AccountMoveLineNamlah, line).write({'analytic_distribution': distribution})
        return super().write(vals)
