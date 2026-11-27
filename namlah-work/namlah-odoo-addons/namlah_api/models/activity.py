"""Pembuat mail.activity otomatis untuk Sale Order & Task Namlah.

Aktivitas yang dibuat di sini yang dibaca seksi "Activities Odoo" pada
``GET /api/beranda/notifications``. Semua kegagalan sengaja ditelan: aktivitas
adalah pelengkap, transaksi bisnis tidak boleh gagal karena activity tooltip.

Assignees diambil dari partner dengan koloni + role yang sama. Portal user
kasir/agen SENGaja ikut diikutsertakan (walaupun domain UI mail.activity hanya
internal) karena notifikasi Beranda membaca activity dengan ``sudo()``.
"""
import logging
from datetime import timedelta

from odoo import fields

_logger = logging.getLogger(__name__)

SKIP_CONTEXT = 'namlah_skip_activity'

SO_TYPE_NEW = 'Order Baru — Namlah'
SO_TYPE_CONFIRMED = 'Order Dikonfirmasi — Namlah'
TASK_TYPE_NEW = 'Task Baru — Namlah'
TASK_TYPE_DONE = 'Task Selesai — Namlah'

ROLE_KASIR = ('kasir', 'agen')
ROLE_RATU = ('ratu', 'admin')


def _rp(value):
    try:
        amount = float(value or 0.0)
    except (TypeError, ValueError):
        amount = 0.0
    return 'Rp ' + format(int(round(amount)), ',').replace(',', '.')


def _activity_type(env, name):
    """Cari/tipe activity Namlah. Fallback ke To-Do bila tipe tidak bisa dibuat."""
    activity_type = env['mail.activity.type'].sudo().search([('name', '=', name)], limit=1)
    if activity_type:
        return activity_type
    try:
        return env['mail.activity.type'].sudo().create({
            'name': name,
            'category': 'default',
        })
    except Exception:
        _logger.warning('Gagal membuat mail.activity.type %s; pakai To-Do', name, exc_info=True)
        return env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)


def _users_for_roles(env, koloni_code, roles, include_admin=True):
    """User aktif pada koloni + role tertentu; fallback admin bila kosong."""
    users = env['res.users'].sudo()
    code = (koloni_code or '').strip()
    if code:
        domain = [('active', '=', True), ('partner_id.x_namlah_koloni_code', '=', code)]
        if roles:
            domain.append(('partner_id.x_namlah_role_code', 'in', list(roles)))
        users = users.search(domain)
    if not users and include_admin:
        users = env['res.users'].sudo().browse(2).exists().filtered('active')
    return users


def _ensure_activity(env, res_model, res_id, type_name, users, summary, note='', date_deadline=None):
    """Buat activity bila belum ada (idempoten per model + record + tipe + user + summary)."""
    if env.context.get(SKIP_CONTEXT) or not users or not res_id:
        return 0
    model = env['ir.model'].sudo().search([('model', '=', res_model)], limit=1)
    activity_type = _activity_type(env, type_name)
    if not model or not activity_type:
        return 0
    activity = env['mail.activity'].sudo()
    deadline = date_deadline or fields.Date.today()
    made = 0
    for user in users:
        if not user.active:
            continue
        exists = activity.search([
            ('res_model_id', '=', model.id),
            ('res_id', '=', int(res_id)),
            ('activity_type_id', '=', activity_type.id),
            ('user_id', '=', user.id),
            ('summary', '=', summary),
        ], limit=1)
        if exists:
            continue
        try:
            activity.create({
                'res_model_id': model.id,
                'res_id': int(res_id),
                'activity_type_id': activity_type.id,
                'user_id': user.id,
                'summary': summary,
                'note': note or '',
                'date_deadline': deadline,
                'automated': True,
            })
            made += 1
        except Exception:
            _logger.warning('Gagal membuat activity %s untuk %s #%s / user %s',
                            type_name, res_model, res_id, user.id, exc_info=True)
    return made


def notify_sale_order(order, event):
    """event: 'new' | 'confirmed'."""
    if order.env.context.get(SKIP_CONTEXT):
        return 0
    koloni = (order.x_namlah_koloni_code or '').strip()
    if not koloni:
        return 0
    confirmed = event == 'confirmed'
    users = _users_for_roles(order.env, koloni,
                             ROLE_RATU if confirmed else ROLE_KASIR)
    if not users:
        return 0
    verb = 'dikonfirmasi' if confirmed else 'baru'
    amount = _rp(order.amount_total)
    summary = '[Namlah] Order %s %s · %s · %s' % (
        verb, order.name or '-', amount, koloni)
    note = (
        '<p>Order <strong>%s</strong> %s atas nama %s.</p>'
        '<p>Nilai: %s · Koloni: %s · Status: %s</p>'
        '<p>Buka pesanan ini untuk memprosesnya dari menu Kasir.</p>'
    ) % (
        order.name or '-', verb, order.partner_id.name or 'Umum',
        amount, koloni, order.state or '-',
    )
    deadline = fields.Date.today()
    if confirmed:
        deadline = deadline + timedelta(days=1)
    return _ensure_activity(order.env, 'sale.order', order.id,
                            SO_TYPE_CONFIRMED if confirmed else SO_TYPE_NEW,
                            users, summary, note=note, date_deadline=deadline)


def notify_task(task, event):
    """event: 'new' | 'done'."""
    if task.env.context.get(SKIP_CONTEXT):
        return 0
    koloni = (task.x_namlah_koloni_code or '').strip()
    if not koloni and task.project_id:
        koloni = (task.project_id.x_namlah_koloni_code or '').strip()
    if not koloni and task.x_namlah_sale_order_id:
        koloni = (task.x_namlah_sale_order_id.x_namlah_koloni_code or '').strip()
    if not koloni:
        return 0
    done = event == 'done'
    if done:
        users = _users_for_roles(task.env, koloni, ROLE_RATU)
    else:
        users = task.user_ids.filtered('active') or _users_for_roles(
            task.env, koloni, ROLE_RATU)
    if not users:
        return 0
    verb = 'selesai' if done else 'baru'
    summary = '[Namlah] Task %s %s · %s' % (verb, task.name or '-', koloni)
    note = (
        '<p>Tugas <strong>%s</strong> %s.</p>'
        '<p>Koloni: %s · Tahap: %s · Tenggat: %s</p>'
    ) % (
        task.name or '-', verb, koloni,
        task.stage_id.name or '-',
        task.date_deadline.strftime('%d/%m/%Y') if task.date_deadline else '-',
    )
    deadline = task.date_deadline or fields.Date.today()
    return _ensure_activity(task.env, 'project.task', task.id,
                            TASK_TYPE_DONE if done else TASK_TYPE_NEW,
                            users, summary, note=note, date_deadline=deadline)
