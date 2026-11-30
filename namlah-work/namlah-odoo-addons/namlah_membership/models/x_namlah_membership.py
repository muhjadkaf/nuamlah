"""Activation workflow `x_namlah.membership` — ADR-002 (D3/D5/D7).

Aturan penting:

* Satu ledger (D1): `company_id` BUKAN pembeda koloni. Koloni dibedakan oleh
  `hr.department.x_namlah_koloni_code`; invoice fee wajib memakai
  `analytic_distribution` dari `account.move._namlah_analytic_distribution()`.
* Tidak bergantung pada `namlah_api` / `namlah_qr` (hindari circular import).
  Fitur QR dipanggil lewat `env.get('x_namlah.qr')` + `hasattr` dan gagal silent.
* Semua aksi penulisan bersifat sudo, tetapi hak akses user asli dicek lebih
  dulu dengan `has_group` (admin/system atau Ratu sesuai `x_approval_mode`).
* Field skema (`x_kind`, `x_fee_mode`, `x_valid_until`, ...) adalah milik Agen A
  (lihat ADR-002 §5). Semua write difilter lewat `_fields` supaya modul tetap
  bisa dipasang sebelum/bersamaan dengan perubahan skema tersebut.
"""

import calendar
import logging
from datetime import date, datetime, timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

_logger = logging.getLogger(__name__)

DEFAULT_MONTHS = 12
DEFAULT_DUE_DAYS = 30
REMINDER_MONTHS = 1
PAID_STATES = ('paid', 'in_payment')
GROUP_RATU = 'namlah_security.group_namlah_ratu'
GROUP_ADMIN = 'namlah_security.group_namlah_admin'
GROUP_SYSTEM = 'base.group_system'

# Salinan lokal ROLE_COURSE_MAP (namlah_api sengaja tidak dijadikan dependency).
# Nama channel harus sama persis dengan seed e-learning Namlah.
COURSE_ONBOARDING = 'Onboarding Wajib Semut Ratu'
COURSE_KURIR = 'Onboarding Wajib Kurir & Angkutan'
COURSE_KASIR = 'Onboarding Wajib Kasir'
COURSE_PEDAGANG = 'Onboarding Wajib Pedagang'
ROLE_COURSE_MAP = {
    'ratu': COURSE_ONBOARDING,
    'member': COURSE_ONBOARDING,
    'kurir': COURSE_KURIR,
    'ojek': COURSE_KURIR,
    'angkutan': COURSE_KURIR,
    'becak': COURSE_KURIR,
    'taxi': COURSE_KURIR,
    'angkot': COURSE_KURIR,
    'buskota': COURSE_KURIR,
    'kereta': COURSE_KURIR,
    'shuttle': COURSE_KURIR,
    'antarkota': COURSE_KURIR,
    'kasir': COURSE_KASIR,
    'agen': COURSE_KASIR,
    'umkm': COURSE_PEDAGANG,
    'pedagang': COURSE_PEDAGANG,
}


# ------------------------------------------------------------------ pure helpers
def _as_datetime(value):
    """Normalisasi Datetime/Date/str ke datetime; kosong = sekarang."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    text = str(value or '').strip()
    if text:
        try:
            return datetime.fromisoformat(text)
        except ValueError:
            pass
    return datetime.now()


def _as_date(value):
    """Normalisasi Date/Datetime/str ke date; None bila kosong/invalid."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value or '').strip()[:10]
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _add_months(value, months):
    """Tambah bulan tanpa dateutil; menjaga hari tetap valid (31 -> 28/30)."""
    base = _as_datetime(value)
    total = base.month - 1 + int(months or 0)
    year = base.year + total // 12
    month = total % 12 + 1
    day = min(base.day, calendar.monthrange(year, month)[1])
    return base.replace(year=year, month=month, day=day)


def _add_months_date(value, months):
    result = _add_months(value, months)
    return result.date() if isinstance(result, datetime) else result


def _param_bool(params, key, default=True):
    """Baca flag ir.config_parameter dengan aman (Odoo 20 get_param/get_str)."""
    if params is None:
        return default
    getter = getattr(params, 'get_param', None) or getattr(params, 'get_str', None)
    if getter is None:
        return default
    try:
        raw = getter(key, '1' if default else '0')
    except Exception:
        return default
    return str(raw).strip().lower() not in ('', '0', 'false', 'no', 'off')


def _param_int(params, key, default):
    if params is None:
        return default
    getter = getattr(params, 'get_int', None) or getattr(params, 'get_param', None)
    if getter is None:
        return default
    try:
        return int(getter(key, default))
    except (TypeError, ValueError, Exception):
        return default


class XNamlahMembershipActivation(models.Model):
    _inherit = 'x_namlah.membership'

    # ------------------------------------------------------------ util internal
    @api.model
    def _safe_vals(self, target, vals):
        """Filter vals ke field yang benar-benar ada (kompatibel Agen A)."""
        known = getattr(target, '_fields', None)
        if known is None:
            return dict(vals or {})
        return {key: value for key, value in (vals or {}).items() if key in known}

    def _safe_write(self, vals):
        return self.sudo().write(self._safe_vals(self, vals))

    @api.model
    def _template_from(self, vals):
        """Terima x_template_id sebagai id, record, atau kode template."""
        ref = (vals or {}).get('x_template_id') or (vals or {}).get('template_id')
        model = self.env['x_namlah.work.template'].sudo()
        if not ref:
            return None
        if hasattr(ref, '_name'):
            return ref.sudo() if hasattr(ref, 'sudo') else ref
        try:
            found = model.browse(int(ref)).exists()
        except (TypeError, ValueError):
            found = model.search([('x_code', '=', str(ref))], limit=1)
        return found or None

    @api.model
    def _config_for(self, template=None, vals=None):
        """Konfigurasi membership dari template (ADR-002 §5), fallback aman."""
        vals = vals or {}

        def pick(field, default, override=None):
            if override not in (None, False, ''):
                return override
            if template is not None and field in getattr(template, '_fields', {}):
                value = getattr(template, field, None)
                if value not in (None, False, '', 0):
                    return value
            return default

        fee_mode = pick('x_membership_fee_mode', 'free', vals.get('x_fee_mode'))
        course = pick('x_course_code', '', vals.get('x_course_code'))
        approval = pick('x_approval_mode', 'none', vals.get('x_approval_mode'))
        months = pick('x_membership_months', DEFAULT_MONTHS, vals.get('x_membership_months'))
        return {
            'fee_mode': fee_mode,
            'fee_amount': vals.get('x_fee_amount') or 0.0,
            'fee_product_id': vals.get('x_fee_product_id') or False,
            'course_code': course or '',
            'course_required': bool(course) or bool(vals.get('x_course_required')),
            'approval_mode': approval or 'none',
            'months': int(months or DEFAULT_MONTHS),
            'creates_department': bool(pick('x_creates_department', False)),
            'koloni_role_code': pick('x_koloni_role_code', 'ratu') or 'ratu',
        }

    def _config(self):
        template = getattr(self, 'x_template_id', None) if 'x_template_id' in self._fields else None
        return self._config_for(template)

    def _request_payload(self, vals, kind, config):
        """Payload dasar pendaftaran: selalu pending, tanpa efek aktivasi."""
        payload = dict(vals or {})
        payload.update({
            'x_kind': kind,
            'x_status': 'pending',
            'x_active': True,
            'x_role_code': payload.get('x_role_code') or 'member',
            'x_fee_mode': config['fee_mode'],
            'x_fee_amount': config['fee_amount'],
            'x_course_required': config['course_required'],
            'x_course_code': config['course_code'],
            'x_approval_mode': config['approval_mode'],
        })
        if 'x_valid_until' in self._fields and not payload.get('x_valid_until'):
            payload['x_valid_until'] = _add_months_date(fields.Date.today(), config['months'])
        return payload

    # ------------------------------------------------------------- permintaan
    @api.model
    def request_semut(self, vals):
        """Buat membership Semut baru dengan status pending (idempoten per Semut-ID)."""
        vals = dict(vals or {})
        template = self._template_from(vals)
        config = self._config_for(template, vals)
        semut_id = vals.get('x_semut_id')
        if semut_id and 'x_semut_id' in self._fields:
            existing = self.sudo().search([
                ('x_kind', '=', 'semut'), ('x_semut_id', '=', semut_id),
                ('x_status', 'in', ('pending', 'active')),
            ], limit=1)
            if existing:
                return existing
        payload = self._request_payload(vals, 'semut', config)
        return self.sudo().create(self._safe_vals(self, payload))

    @api.model
    def request_koloni(self, vals):
        """Buat department draft + partner koloni + membership pending (butuh admin)."""
        vals = dict(vals or {})
        code = (vals.get('x_koloni_code') or vals.get('koloni_code')
                or vals.get('x_namlah_koloni_code') or '').strip()
        if not code:
            raise AccessError(_('Kode koloni wajib untuk pendaftaran koloni baru.'))

        template = self._template_from(vals)
        config = self._config_for(template, vals)
        name = vals.get('x_koloni_name') or vals.get('name') or 'Koloni %s' % code

        # Idempoten: kembalikan permintaan yang sudah ada, jangan duplikasi.
        domain = [('x_koloni_code', '=', code), ('x_status', 'in', ('pending', 'active'))]
        if 'x_kind' in self._fields:
            domain.append(('x_kind', '=', 'koloni'))
        founder_id = vals.get('x_partner_id')
        if founder_id and 'x_partner_id' in self._fields:
            domain.append(('x_partner_id', '=', founder_id))
        existing = self.sudo().search(domain, limit=1)
        if existing:
            return existing

        Department = self.env['hr.department'].sudo()
        department = Department.search([('x_namlah_koloni_code', '=', code)], limit=1)
        if not department:
            department = Department.create(self._safe_vals(Department, {
                'name': name,
                'x_namlah_koloni_code': code,
                'x_namlah_status': 'draft',
                # Draft = tidak aktif. Diaktifkan hanya oleh action_approve admin.
                'active': False,
            }))

        Partner = self.env['res.partner'].sudo()
        partner = Partner.search([
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_koloni_code', '=', code),
        ], limit=1)
        if not partner:
            partner = Partner.create(self._safe_vals(Partner, {
                'name': name,
                'is_company': True,
                'x_namlah_is_koloni': True,
                'x_namlah_partner_kind': 'koloni',
                'x_namlah_koloni_code': code,
                'email': vals.get('email') or False,
                'phone': vals.get('phone') or False,
            }))

        payload = self._request_payload(vals, 'koloni', config)
        payload.update({
            'x_koloni_code': code,
            'x_koloni_partner_id': partner.id,
            'x_role_code': config['koloni_role_code'],
            'x_approval_mode': 'admin',  # D5: validasi admin Namlah WAJIB
        })
        if 'x_department_id' in self._fields:
            payload['x_department_id'] = department.id
        if 'x_template_id' in self._fields and template is not None:
            payload['x_template_id'] = template.id
        return self.sudo().create(self._safe_vals(self, payload))

    # ------------------------------------------------------------------- gates
    def _fee_gate(self):
        """Fee lunas di SATU ledger dengan analytic_distribution koloni."""
        mode = getattr(self, 'x_fee_mode', False) or 'free'
        amount = float(getattr(self, 'x_fee_amount', 0.0) or 0.0)
        if mode != 'paid' or amount <= 0:
            return True
        code = getattr(self, 'x_koloni_code', False)
        if not code:
            return False

        Move = self.env['account.move'].sudo()
        if not hasattr(Move, '_namlah_analytic_distribution'):
            return False
        distribution = Move._namlah_analytic_distribution(code) or {}
        analytic_keys = {str(key) for key in distribution if key}
        if not analytic_keys:
            return False

        company = getattr(self.env, 'company', None)
        ledger_id = company.id if company else False
        domain = [
            ('move_type', 'in', ('out_invoice', 'out_receipt', 'in_invoice')),
            ('state', '=', 'posted'),
        ]
        if ledger_id:
            domain.append(('company_id', '=', ledger_id))
        koloni_partner = getattr(self, 'x_koloni_partner_id', None)
        founder = getattr(self, 'x_partner_id', None)
        # Tagihan bisa ditujukan ke partner koloni ATAU ke founder.
        if koloni_partner and founder and koloni_partner.id != founder.id:
            domain += ['|', ('partner_id', '=', koloni_partner.id),
                       ('partner_id', '=', founder.id)]
        elif koloni_partner or founder:
            domain.append(('partner_id', '=', (koloni_partner or founder).id))
        for move in Move.search(domain, limit=200):
            move_company = getattr(move, 'company_id', None)
            if ledger_id and move_company and move_company.id != ledger_id:
                continue  # satu ledger, company lain tidak boleh melunasi
            payment_state = getattr(move, 'payment_state', False)
            residual = float(getattr(move, 'amount_residual', 1.0) or 0.0)
            if payment_state not in PAID_STATES and residual > 0.0:
                continue
            paid_amount = 0.0
            for line in getattr(move, 'invoice_line_ids', []):
                line_dist = getattr(line, 'analytic_distribution', None) or {}
                if not analytic_keys.intersection({str(key) for key in line_dist if key}):
                    continue
                paid_amount += float(getattr(line, 'price_subtotal', 0.0) or 0.0)
            if paid_amount + 1.0 >= amount:  # toleransi pembulatan 1 satuan
                return True
        return False

    def _course_gate(self):
        """Course wajib: slide.channel.partner.member_status='completed'."""
        required = getattr(self, 'x_course_required', False)
        course_code = getattr(self, 'x_course_code', False)
        if not required and not course_code:
            return True
        partner = getattr(self, 'x_partner_id', None)
        user = getattr(self, 'x_user_id', None)
        if not partner and user:
            partner = getattr(user, 'partner_id', None)
        if not partner:
            return False
        channel_name = course_code or ROLE_COURSE_MAP.get(
            getattr(self, 'x_role_code', ''), COURSE_ONBOARDING)
        Channel = self.env['slide.channel'].sudo()
        channel = Channel.search([('name', '=', channel_name)], limit=1)
        if not channel:
            return False
        row = self.env['slide.channel.partner'].sudo().search([
            ('partner_id', '=', partner.id),
            ('channel_id', '=', channel.id),
            ('member_status', '=', 'completed'),
        ], limit=1)
        return bool(row)

    def _approval_gate(self):
        if getattr(self, 'x_status', False) in ('rejected', 'blocked'):
            return False
        mode = getattr(self, 'x_approval_mode', False) or 'none'
        if mode in ('none', 'free'):
            return True
        return bool(getattr(self, 'x_approved_by_id', None) and getattr(self, 'x_approved_at', None))

    def _gates_status(self):
        """Dict gate untuk pemakaian agen lain: {fee, course, approval, ready}."""
        self.ensure_one()
        fee = bool(self._fee_gate())
        course = bool(self._course_gate())
        approval = bool(self._approval_gate())
        return {
            'fee': fee,
            'course': course,
            'approval': approval,
            'ready': fee and course and approval,
        }

    # ------------------------------------------------------------- keputusan
    def _check_decision_right(self, mode):
        """User asli (sebelum sudo) harus admin/system atau Ratu sesuai mode."""
        self.ensure_one()
        user = self.env.user
        is_admin = (user.has_group(GROUP_SYSTEM) or user.has_group(GROUP_ADMIN))
        if is_admin:
            return True
        if mode == 'admin':
            raise AccessError(_('Persetujuan koloni hanya untuk Admin Namlah.'))
        if not user.has_group(GROUP_RATU):
            raise AccessError(_('Anda tidak berhak memutus membership ini.'))
        user_code = getattr(getattr(user, 'partner_id', None), 'x_namlah_koloni_code', False)
        koloni_code = getattr(self, 'x_koloni_code', False)
        if user_code and koloni_code and user_code != koloni_code:
            raise AccessError(_('Ratu hanya dapat memutus anggota koloninya sendiri.'))
        return True

    def _call_qr_hook(self, method, *args):
        """Hook QR dinamis: aman bila namlah_qr belum terpasang."""
        # env.get() mengembalikan None bila model belum terpasang, atau
        # recordset KOSONG (falsy) bila terpasang — cek None, bukan truthiness.
        qr = self.env.get('x_namlah.qr')
        if qr is None or not hasattr(qr, method):
            return False
        try:
            getattr(qr.sudo(), method)(*args)
            return True
        except Exception:
            _logger.warning('Hook QR %s gagal (best-effort)', method, exc_info=True)
            return False

    def _write_target(self, target, vals):
        good = self._safe_vals(target, vals)
        if good:
            target.sudo().write(good)
        return bool(good)

    def _activate_koloni(self):
        """Efek approve koloni: department, analytic, grup Ratu, role, QR."""
        self.ensure_one()
        code = getattr(self, 'x_koloni_code', False) or ''
        Department = self.env['hr.department'].sudo()
        department = getattr(self, 'x_department_id', None)
        if not department and code:
            department = Department.search([('x_namlah_koloni_code', '=', code)], limit=1)
        if department:
            analytic = None
            if code and hasattr(self.env['res.partner'], '_namlah_ensure_analytic_for_code'):
                analytic = self.env['res.partner'].sudo()._namlah_ensure_analytic_for_code(
                    code, getattr(self, 'x_koloni_partner_id', None) or None)
            dvals = {'x_namlah_status': 'active', 'active': True}
            if analytic and 'x_namlah_analytic_account_id' in department._fields:
                dvals['x_namlah_analytic_account_id'] = analytic.id
            self._write_target(department, dvals)
            if 'x_department_id' in self._fields and not getattr(self, 'x_department_id', None):
                self._safe_write({'x_department_id': department.id})

        group = self.env.ref(GROUP_RATU, raise_if_not_found=False)
        user = getattr(self, 'x_user_id', None)
        founder = getattr(self, 'x_partner_id', None)
        if not user and founder:
            user = founder.user_ids.sudo()[:1] if hasattr(founder, 'user_ids') else None
        if group and user:
            user.sudo().write({'group_ids': [(4, group.id)]})

        role = self._config()['koloni_role_code'] or 'ratu'
        mirror = {}
        if code:
            mirror['x_namlah_koloni_code'] = code
        if getattr(self, 'x_semut_id', False):
            mirror['x_namlah_semut_id'] = self.x_semut_id
        Employee = self.env['hr.employee'].sudo()
        employee = Employee.search([
            '|', ('x_namlah_semut_id', '=', getattr(self, 'x_semut_id', False) or '__none__'),
                 ('partner_id', '=', founder.id if founder else -1),
        ], limit=1) if founder or self.x_semut_id else Employee.browse()
        if employee:
            self._write_target(employee, dict(mirror, x_namlah_role_code=role))
        if founder:
            kind = 'ratu' if role == 'ratu' else role
            self._write_target(founder, dict(
                mirror, x_namlah_role_code=role, x_namlah_partner_kind=kind))

        return True

    def action_activate(self):
        """Aktifkan membership HANYA bila semua gate terpenuhi (idempoten)."""
        result = False
        for rec in self:
            if rec.x_status == 'active':
                result = True
                continue
            if rec.x_status in ('rejected', 'blocked'):
                continue
            if not rec._gates_status()['ready']:
                continue
            vals = {'x_status': 'active', 'x_active': True}
            if 'x_course_completed' in rec._fields:
                vals['x_course_completed'] = True
            rec._safe_write(vals)
            result = True
        return result

    def action_approve(self, note=None):
        """Setujui membership; koloni: department/analytic/role/QR (sudo + ACL)."""
        approver = self.env.user
        for rec in self:
            rec._check_decision_right(getattr(rec, 'x_approval_mode', False) or 'none')
        for rec in self.sudo():
            if getattr(rec, 'x_approved_by_id', None) and getattr(rec, 'x_approved_at', None):
                continue  # idempoten: keputusan sudah tercatat
            rec._safe_write({
                'x_approved_by_id': approver.id,
                'x_approved_at': fields.Datetime.now(),
                'x_decision_note': note or '',
            })
            if getattr(rec, 'x_kind', False) == 'koloni':
                rec._activate_koloni()
            # Persetujuan memenuhi gate approval → aktifkan membership bila
            # gate fee/course juga sudah terpenuhi (ADR-002 D3/D5).
            rec.action_activate()
            # QR role hanya diterbitkan untuk membership aktif (D7).
            rec._call_qr_hook('_ensure_role_qr', rec)
        return True

    def action_reject(self, note=None):
        """Tolak membership (idempoten), dengan jejak keputusan yang sama."""
        decider = self.env.user
        for rec in self:
            rec._check_decision_right(getattr(rec, 'x_approval_mode', False) or 'none')
        for rec in self.sudo():
            if rec.x_status == 'rejected' and getattr(rec, 'x_approved_by_id', None):
                continue
            rec._safe_write({
                'x_approved_by_id': decider.id,
                'x_approved_at': fields.Datetime.now(),
                'x_decision_note': note or '',
                'x_status': 'rejected',
                'x_active': False,
            })
        return True

    # --------------------------------------------------------------- perpanjang
    def action_renew(self):
        """Konfirmasi Semut-ID/role-ID, perpanjang x_valid_until, reset reminder."""
        now = fields.Datetime.now()
        today = fields.Date.today()
        for rec in self.sudo():
            months = rec._config()['months']
            current = _as_date(getattr(rec, 'x_valid_until', None))
            base = max(today, current) if current else today
            vals = {
                'x_semut_id_confirmed_at': now,
                'x_role_id_confirmed_at': now,
                'x_valid_until': _add_months_date(base, months),
                'x_renewal_state': 'valid',
                'x_last_reminder_at': False,
                'x_reminder_count': 0,
                'x_next_reminder_at': _add_months(now, REMINDER_MONTHS),
                'x_active': True,
            }
            if rec.x_status == 'pending' and rec._gates_status()['ready']:
                vals['x_status'] = 'active'
            rec._safe_write(vals)
        return True

    # --------------------------------------------------------------------- cron
    @api.model
    def cron_membership_reminder(self):
        """Cron bulanan: WA/Telegram best-effort + jejak reminder (idempoten)."""
        now = fields.Datetime.now()
        domain = [('x_status', 'in', ('pending', 'active'))]
        if 'x_next_reminder_at' in self._fields:
            domain += ['|', ('x_next_reminder_at', '=', False),
                       ('x_next_reminder_at', '<=', now)]
        records = self.sudo().search(domain)
        params = self.env['ir.config_parameter'].sudo()
        use_wa = _param_bool(params, 'namlah.membership.reminder_whatsapp', True)
        use_tg = _param_bool(params, 'namlah.membership.reminder_telegram', True)
        sent = 0
        for rec in records:
            partner = getattr(rec, 'x_partner_id', None)
            if not partner:
                partner = getattr(getattr(rec, 'x_user_id', None), 'partner_id', None)
            if not partner:
                continue
            body = _('Pengingat Namlah: konfirmasi Semut-ID & role-ID Anda. '
                     'Koloni %s berlaku s.d. %s.') % (
                         getattr(rec, 'x_koloni_code', '-') or '-',
                         getattr(rec, 'x_valid_until', '-') or '-')
            if use_wa:
                try:
                    from odoo.addons.namlah_whatsapp.services.whatsapp_sender import send_whatsapp
                    send_whatsapp(self.env, partner, body,
                                  res_model='x_namlah.membership', res_id=rec.id,
                                  koloni_code=getattr(rec, 'x_koloni_code', False))
                    sent += 1
                except ImportError:
                    _logger.debug('namlah_whatsapp tidak terpasang; reminder WA dilewati')
                except Exception:
                    _logger.warning('Reminder WA membership gagal', exc_info=True)
            if use_tg:
                try:
                    from odoo.addons.namlah_telegram.services.telegram_sender import send_telegram
                    send_telegram(self.env, partner, body, purpose='notification',
                                  res_model='x_namlah.membership', res_id=rec.id,
                                  koloni_code=getattr(rec, 'x_koloni_code', False))
                    sent += 1
                except ImportError:
                    _logger.debug('namlah_telegram tidak terpasang; reminder Telegram dilewati')
                except Exception:
                    _logger.warning('Reminder Telegram membership gagal', exc_info=True)
            rec._safe_write({
                'x_last_reminder_at': now,
                'x_reminder_count': int(getattr(rec, 'x_reminder_count', 0) or 0) + 1,
                'x_next_reminder_at': _add_months(now, REMINDER_MONTHS),
            })
        return sent

    @api.model
    def _renewal_state_of(self, record, today=None, due_days=DEFAULT_DUE_DAYS):
        """valid | due | expired berdasarkan x_valid_until (murni tanggal)."""
        today = today or fields.Date.today()
        until = _as_date(getattr(record, 'x_valid_until', None))
        if not until:
            return 'valid'
        if until < today:
            return 'expired'
        if (until - today).days <= int(due_days or 0):
            return 'due'
        return 'valid'

    def _revoke_role_access(self):
        """Cabut akses role saat expired: mirror role -> member + nonaktifkan QR."""
        self.ensure_one()
        role = 'member'
        koloni_code = getattr(self, 'x_koloni_code', False)
        founder = getattr(self, 'x_partner_id', None)
        Employee = self.env['hr.employee'].sudo()
        employees = Employee.search([
            ('x_namlah_semut_id', '=', getattr(self, 'x_semut_id', False) or '__none__'),
        ])
        for employee in employees:
            self._write_target(employee, {
                'x_namlah_role_code': role,
                'x_namlah_koloni_code': koloni_code or False,
            })
        if founder:
            self._write_target(founder, {
                'x_namlah_role_code': role,
                'x_namlah_partner_kind': role,
            })
            user = getattr(founder, 'user_ids', None)
            group = self.env.ref(GROUP_RATU, raise_if_not_found=False)
            if user and group and getattr(self, 'x_kind', False) == 'koloni':
                # Lepas grup Ratu hanya bila tidak ada membership koloni aktif lain.
                today = fields.Date.today()
                others = self.sudo().search_count([
                    ('x_partner_id', '=', founder.id),
                    ('x_kind', '=', 'koloni'),
                    ('x_status', '=', 'active'),
                    ('id', '!=', self.id),
                    ('x_valid_until', '>=', today),
                ])
                if not others:
                    try:
                        user.sudo().write({'group_ids': [(3, group.id)]})
                    except Exception:
                        _logger.warning('Gagal mencabut grup Ratu', exc_info=True)
        # QR role: dua nama hook didukung, keduanya opsional.
        self._call_qr_hook('_revoke_role_qr', self)
        self._call_qr_hook('_disable_role_qr', self)
        return True

    @api.model
    def cron_membership_renewal_state(self):
        """Cron harian: hitung valid/due/expired;Expired mencabut akses role."""
        today = fields.Date.today()
        params = self.env['ir.config_parameter'].sudo()
        due_days = _param_int(params, 'namlah.membership.due_days', DEFAULT_DUE_DAYS)
        records = self.sudo().search([('x_status', 'in', ('pending', 'active'))])
        changed = 0
        for rec in records:
            state = self._renewal_state_of(rec, today, due_days)
            previous = getattr(rec, 'x_renewal_state', False)
            vals = {}
            if state != previous:
                vals['x_renewal_state'] = state
            if state == 'expired' and previous != 'expired':
                rec._revoke_role_access()
                vals['x_active'] = False
            elif state == 'valid' and previous == 'expired':
                vals['x_active'] = True
            if vals:
                rec._safe_write(vals)
                changed += 1
        return changed


class ResUsersNamlahMembership(models.Model):
    """Scope ACL membership berdasarkan koloni, bukan company_ids (one ledger)."""

    _inherit = 'res.users'

    def x_namlah_membership_acl_domain(self):
        self.ensure_one()
        if self.has_group('base.group_system') or \
                self.has_group('namlah_security.group_namlah_admin'):
            return []
        partner = self.partner_id
        own = [('x_partner_id', '=', partner.id if partner else -1)]
        code = (partner.x_namlah_koloni_code or '').strip() if partner else ''
        if not code:
            return own
        return ['|', own[0], ('x_koloni_code', '=', code)]
