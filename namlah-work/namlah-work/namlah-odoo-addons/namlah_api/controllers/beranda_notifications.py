"""Endpoint agregat notifikasi beranda — satu panggilan mencakup semua kategori, role-aware.

Dipakai Flutter (`GET /api/beranda/notifications?since=<iso>`) untuk lonceng + pop-up
notifikasi di beranda. Sesi wajib; setiap seksi dibungkus try/except sehingga satu
gagal tidak menggagalkan yang lain. Seksi ditampilkan hanya bila relevan untuk role
dan ada isinya. Pemetaan tagihan (F3) memakai akun + analytic koloni dari ICP
`namlah.bills.role_accounts`. Laporan laba-rugi per koloni tersedia lewat
`GET /api/beranda/pnl` (ratu/admin/PIC).

Kontrak response:
    { ok, total, sections: [ { key, label, count, items: [ { title, sub, meta, target } ] } ] }
`target` item dipakai client untuk navigasi "lebih dalam":
`aktivitas | validasi | komunitas | kasir | ojek | transportasi | ewallet | akun`.
`GET /api/beranda/pnl` mengembalikan `{ ok, pnl: { koloni, income, expense, net,
accounts, hasData } }`.
"""
import json
import logging
import re
from collections import defaultdict
from datetime import datetime, timedelta
from html import unescape

from odoo import fields, http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.fields import Datetime

from .helpers import TRANSPORT_ROLES, get_actor, is_ratu_or_admin, json_error, json_ok, service_env

_logger = logging.getLogger(__name__)

TRANSPORT_PLUS = set(TRANSPORT_ROLES) | {'driver'}

# F3 — mapping role -> akun fokus Beranda. Mirror XML
# namlah_accounting/data/config_parameter.xml (noupdate). Dipakai sebagai
# fallback bila modul accounting belum terpasang / parameter belum ada.
BILLS_CONFIG_PARAM = 'namlah.bills.role_accounts'

_TRANSPORT_ROLE_CFG = {
    'label': 'Pendapatan Jasa Saya', 'target': 'transportasi',
    'accounts': ['4130', '5210'], 'income': ['4130'], 'partner': True, 'prefix': 'Trip',
}
_KURIR_CFG = {
    'label': 'Pendapatan Jasa Kurir', 'target': 'transportasi',
    'accounts': ['4120', '2120'], 'income': ['4120'], 'partner': True, 'prefix': 'Jasa',
}
_CASIR_CFG = {
    'label': 'Piutang & Pendapatan Kasir', 'target': 'kasir',
    'accounts': ['1130', '1120', '4110'], 'income': ['4110'], 'today': True, 'prefix': 'Pembeli',
}
_RATU_CFG = {
    'label': 'Tagihan & Piutang Koloni', 'target': 'kasir',
    'accounts': ['2100', '2120', '1120', '1130', '1140'], 'pnl': True, 'prefix': 'Koloni',
}
_MEMBER_CFG = {
    'label': 'Tagihan Belanja Saya', 'target': 'ewallet',
    'accounts': ['1120', '2140'], 'partner': True, 'prefix': 'Saya',
}

DEFAULT_BILLS_CONFIG = {
    'member': _MEMBER_CFG, 'buyer': _MEMBER_CFG,
    'kasir': _CASIR_CFG, 'agen': _CASIR_CFG,
    'ratu': _RATU_CFG, 'admin': _RATU_CFG, 'pic': _RATU_CFG,
    'kurir': _KURIR_CFG,
    'ojek': dict(_TRANSPORT_ROLE_CFG, target='ojek'),
    'umkm': {
        'label': 'Tagihan Supplier & Persediaan', 'target': 'kasir',
        'accounts': ['2100', '1150'], 'partner': True, 'prefix': 'Supplier',
    },
    'pedagang': {
        'label': 'Tagihan Supplier & Persediaan', 'target': 'kasir',
        'accounts': ['2100', '1150'], 'partner': True, 'prefix': 'Supplier',
    },
    'surveyor': {
        'label': 'Honor & Tugas Saya', 'target': 'aktivitas',
        'accounts': ['5500'], 'partner': True, 'prefix': 'Honor',
    },
    'koperasi': {
        'label': 'Dana Program Koloni', 'target': 'ewallet',
        'accounts': ['4150', '2200'], 'income': ['4150'], 'prefix': 'Donasi',
    },
}
for _role in TRANSPORT_ROLES | {'driver'}:
    DEFAULT_BILLS_CONFIG.setdefault(
        _role, dict(_TRANSPORT_ROLE_CFG, target='ojek') if _role == 'ojek' else _TRANSPORT_ROLE_CFG)

# Label ringkas untuk akun yang bukan sekadar "tagihan".
_BILL_PREFIX_BY_CODE = {
    '2140': 'Saldo e-wallet', '2100': 'Utang supplier', '2120': 'Insentif driver',
    '2200': 'Dana program', '1150': 'Persediaan', '1130': 'Piutang',
    '1120': 'Tagihan', '1140': 'Piutang jasa', '5500': 'Honor',
}

INCOME_ACCOUNT_TYPES = {'income', 'income_other'}
EXPENSE_ACCOUNT_TYPES = {'expense', 'expense_direct_cost', 'expense_depreciation'}


def _bills_config(env, role):
    """Konfigurasi akun per role: ICP JSON (bisa diubah owner) + fallback."""
    mapping = dict(DEFAULT_BILLS_CONFIG)
    try:
        raw = env['ir.config_parameter'].sudo().get_str(BILLS_CONFIG_PARAM, '')
        custom = json.loads(raw) if raw else None
        if isinstance(custom, dict):
            mapping.update(custom)
    except Exception:
        _logger.warning('ICP %s tidak valid; pakai default Beranda', BILLS_CONFIG_PARAM, exc_info=True)
    cfg = mapping.get(role) or mapping.get('member') or _MEMBER_CFG
    return dict(cfg)


def _accounts_by_code(env, codes):
    codes = [str(c).strip() for c in (codes or []) if str(c).strip()]
    if not codes:
        return {}
    accounts = env['account.account'].sudo().with_context(active_test=False).search(
        [('code', 'in', codes)])
    return {a.code: a.id for a in accounts}


def _koloni_line_domain(env, koloni):
    """Domain account.move.line → satu koloni (field F2 ATAU analytic Y-1)."""
    code = _s(koloni)
    if not code:
        return []
    domain = ['|', ('x_namlah_koloni_code', '=', code),
              ('move_id.x_namlah_koloni_code', '=', code)]
    analytic = env['account.analytic.account'].sudo().search([('code', '=', code)], limit=1)
    if analytic:
        domain = ['|'] + domain + [('analytic_distribution', 'ilike', '"%s"' % analytic.id)]
    return domain


def _pnl(env, koloni=None, date_from=None, date_to=None):
    """Laba-rugi ringkas per koloni dari account.move.line yang sudah posted.

    Income = credit - debit, expense = debit - credit. Analytic koloni (Y-1)
    dan field x_namlah_koloni_code (F2) keduanya dipakai supaya jurnal lama
    dan jurnal rekap baru tetap ikut terhitung.
    """
    domain = [
        ('parent_state', '=', 'posted'),
        ('account_id.account_type', 'in', sorted(INCOME_ACCOUNT_TYPES | EXPENSE_ACCOUNT_TYPES)),
    ] + _koloni_line_domain(env, koloni)
    if date_from:
        domain.append(('move_id.date', '>=', str(date_from)))
    if date_to:
        domain.append(('move_id.date', '<=', str(date_to)))

    lines = env['account.move.line'].sudo().search(domain, limit=2000)
    income = expense = 0.0
    by_code = {}
    for line in lines:
        account = line.account_id
        is_income = account.account_type in INCOME_ACCOUNT_TYPES
        amount = (float(line.credit or 0.0) - float(line.debit or 0.0)) if is_income \
            else (float(line.debit or 0.0) - float(line.credit or 0.0))
        if amount <= 0.0:
            continue
        if is_income:
            income += amount
        else:
            expense += amount
        code = account.code or str(account.id)
        row = by_code.setdefault(code, {
            'code': code, 'name': account.name or '',
            'kind': 'income' if is_income else 'expense', 'amount': 0.0,
        })
        row['amount'] += amount
    accounts = sorted(by_code.values(), key=lambda r: (r['kind'], r['code']))
    for row in accounts:
        row['amount'] = round(row['amount'], 2)
    return {
        'koloni': _s(koloni) or 'ALL',
        'dateFrom': str(date_from) if date_from else None,
        'dateTo': str(date_to) if date_to else None,
        'income': round(income, 2),
        'expense': round(expense, 2),
        'net': round(income - expense, 2),
        'accounts': accounts,
        'hasData': bool(lines),
    }

_MODEL_LABEL = {
    'project.task': 'Tugas',
    'x_namlah.product.submission': 'Submission Produk',
    'sale.order': 'Pesanan',
    'account.move': 'Faktur',
}

_MODEL_TARGET = {
    'project.task': 'aktivitas',
    'x_namlah.product.submission': 'validasi',
    'sale.order': 'kasir',
    'account.move': 'kasir',
}


def _s(value):
    return (value or '').strip()


def _as_date(value):
    """Tugas lama bisa menyimpan datetime pada field Date; normalisasi sebelum dibandingkan."""
    if isinstance(value, datetime):
        return value.date()
    return value


def _rp(value):
    try:
        amount = float(value or 0.0)
    except (TypeError, ValueError):
        amount = 0.0
    return 'Rp ' + format(int(round(amount)), ',').replace(',', '.')


def _plain(html_body):
    text = re.sub(r'<br\s*/?>', '\n', html_body or '', flags=re.I)
    text = re.sub(r'</p>', '\n', text, flags=re.I)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = unescape(text)
    lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in text.split('\n')]
    return '\n'.join(line for line in lines if line)


def _snippet(text, limit=110):
    text = _s(text)
    return text if len(text) <= limit else text[:limit - 1].rstrip() + '…'


def _parse_since(raw, default_days=7):
    raw = _s(raw)
    value = None
    if raw:
        try:
            value = datetime.fromisoformat(raw.replace('Z', '+00:00'))
            if value.tzinfo is not None:
                value = value.replace(tzinfo=None)
        except ValueError:
            value = None
    if value is None:
        value = datetime.now() - timedelta(days=default_days)
    return value


def _since_param(raw):
    """Parameter `since` opsional → string Datetime Odoo; None bila kosong/invalid."""
    raw = _s(raw)
    if not raw:
        return None
    try:
        value = datetime.fromisoformat(raw.replace('Z', '+00:00'))
        if value.tzinfo is not None:
            value = value.replace(tzinfo=None)
    except ValueError:
        return None
    return Datetime.to_string(value)


def _record_name(env, model, res_id):
    try:
        record = env[model].sudo().browse(int(res_id)).exists()
        if record:
            for field in ('x_name', 'name', 'ref'):
                name = getattr(record, field, None)
                if name:
                    return str(name)
    except Exception:
        pass
    return '%s #%d' % (_MODEL_LABEL.get(model, model), int(res_id or 0))


def _transaction_label(move):
    return '%s · %s' % (str(move.name or 'Faktur'), move.partner_id.name if move.partner_id else 'Umum')


def _target_for(model):
    return _MODEL_TARGET.get(model, 'aktivitas')


class NamlahBerandaNotifications(http.Controller):
    @namlah_route('/api/beranda/notifications', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def notifications(self, since=None, chat=None, forum=None, article=None, **_):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak aktif. Login dulu.')
        env = service_env()
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        ctx = {
            'role': _s(actor.get('roleCode')).lower(),
            'admin_like': is_ratu_or_admin(actor),
            'koloni': _s(actor.get('koloniCode')),
            'partner_id': actor.get('partnerId'),
            'uid': actor.get('uid'),
            'today_str': Datetime.to_string(today),
            'today_date': today.date(),
        }
        since_dt = _parse_since(since, default_days=7)

        sections = []
        for builder in (
            lambda: self._community(env, actor, ctx, chat, forum, article),
            lambda: self._chatter(env, actor, ctx, since_dt),
            lambda: self._activities(env, actor, ctx),
            lambda: self._tasks(env, actor, ctx),
            lambda: self._cart(env, actor, ctx),
            lambda: self._bills(env, actor, ctx),
        ):
            try:
                section = builder()
            except Exception:
                _logger.warning('Beranda notification section gagal', exc_info=True)
                section = None
            if section and (section.get('count', 0) > 0 or section.get('always')):
                sections.append(section)
        total = sum(section['count'] for section in sections)
        return json_ok({
            'sections': sections,
            'total': total,
            'generatedAt': Datetime.to_string(datetime.now()),
        })

    @namlah_route('/api/beranda/pnl', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def pnl(self, koloni=None, date_from=None, date_to=None, **_):
        """Laba-rugi ringkas per koloni (F3) — hanya ratu/admin/PIC.

        Sesi wajib. Ratu koloni terkunci pada koloninya sendiri; admin/PIC
        boleh melihat koloni mana pun lewat `?koloni=<code>`. Filter tanggal
        opsional (`YYYY-MM-DD`).
        """
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak aktif. Login dulu.')
        role = _s(actor.get('roleCode')).lower()
        admin_like = is_ratu_or_admin(actor)
        if not (admin_like or role == 'pic'):
            return json_error(403, 'Laporan laba-rugi hanya untuk Ratu/Admin/PIC.')
        own = _s(actor.get('koloniCode'))
        global_view = role in ('admin', 'pic') or (admin_like and not own)
        requested = _s(koloni)
        if requested and not global_view and requested != own:
            return json_error(403, 'Tidak bisa melihat koloni lain.')
        target = requested or ('' if global_view else own)
        try:
            data = _pnl(service_env(), target, date_from, date_to)
        except Exception:
            _logger.warning('Gagal menyusun P&L Beranda', exc_info=True)
            return json_error(500, 'Laporan belum bisa disajikan.')
        return json_ok({'pnl': data})

    # ------------------------------------------------------------- community
    def _community(self, env, actor, ctx, chat, forum, article):
        chat_since = _since_param(chat)
        forum_since = _since_param(forum)
        article_since = _since_param(article)
        dm = env['x_namlah.chat.message'].sudo().search_count(
            [('x_to_partner_id', '=', actor['partnerId']), ('create_date', '>', chat_since)]
        ) if chat_since else 0
        forum_count = 0
        if forum_since:
            try:
                forum_count = env['forum.post'].sudo().search_count([('create_date', '>', forum_since)])
            except Exception:
                forum_count = 0
        article_count = 0
        if article_since:
            article_count = env['x_namlah.article.comment'].sudo().search_count([
                ('create_date', '>', article_since),
                ('x_from_partner_id', '!=', actor['partnerId']),
            ])
        try:
            links = env['x_namlah.koloni.link'].sudo().search_count([
                ('x_to_koloni_code', '=', ctx['koloni']),
                ('x_status', '=', 'proposed'),
            ])
        except Exception:
            links = 0
        count = dm + forum_count + article_count + links
        items = []
        if dm:
            items.append({'title': 'DM tidak dibaca', 'sub': '%d pesan langsung menunggu dibalas.' % dm, 'meta': str(dm), 'target': 'komunitas'})
        if forum_count:
            items.append({'title': 'Kabar Forum', 'sub': '%d postingan forum baru di koloni.' % forum_count, 'meta': str(forum_count), 'target': 'komunitas'})
        if article_count:
            items.append({'title': 'Komentar Artikel', 'sub': '%d komentar baru pada artikel.' % article_count, 'meta': str(article_count), 'target': 'komunitas'})
        if links:
            items.append({'title': 'Jejaring Koloni', 'sub': '%d link koloni menunggu jawaban.' % links, 'meta': str(links), 'target': 'komunitas'})
        return {'key': 'community', 'label': 'Pesan Komunitas', 'icon': 'komunitas', 'count': count, 'items': items}

    # -------------------------------------------------------------- chatter
    def _chatter(self, env, actor, ctx, since_dt):
        since_odoo = Datetime.to_string(since_dt)
        partner_id = actor['partnerId']
        followers = env['mail.followers'].sudo().search([('partner_id', '=', partner_id)])
        groups = {}
        for follower in followers:
            model = _s(follower.res_model)
            if model and follower.res_id:
                groups.setdefault(model, set()).add(follower.res_id)
        count = 0
        latest = []
        for model, ids in groups.items():
            id_list = list(ids)[:500]
            base = [
                ('model', '=', model),
                ('res_id', 'in', id_list),
                ('date', '>=', since_odoo),
                ('author_id', '!=', partner_id),
                ('message_type', 'in', ['comment', 'notification']),
            ]
            try:
                message = env['mail.message'].sudo()
                count += message.search_count(base)
                latest.extend(message.search(base, order='date desc', limit=3))
            except Exception:
                continue
        latest.sort(key=lambda msg: (msg.date or datetime.min), reverse=True)
        items = []
        for msg in latest[:5]:
            author = msg.author_id.name if msg.author_id else (msg.email_from or 'Sistem')
            items.append({
                'title': _record_name(env, msg.model, msg.res_id),
                'sub': '%s · %s' % (author, _snippet(_plain(msg.body), 90)),
                'meta': msg.date.strftime('%d/%m %H:%M') if msg.date else '',
                'target': _target_for(msg.model),
            })
        return {'key': 'chatter', 'label': 'Chatter (yang saya ikuti)', 'icon': 'chatter', 'count': count, 'items': items}

    # ----------------------------------------------------------- activities
    def _activities(self, env, actor, ctx):
        activity = env['mail.activity'].sudo()
        mine = [('user_id', '=', actor['uid'])]
        count = activity.search_count(mine)
        rows = activity.search(mine, order='date_deadline asc', limit=5)
        today = fields.Date.today()
        items = []
        for act in rows:
            kind = act.activity_type_id.name if act.activity_type_id else 'Aktivitas'
            due = _as_date(act.date_deadline)
            overdue = bool(due and due < today)
            items.append({
                'title': _s(act.summary) or kind,
                'sub': '%s · %s' % (_record_name(env, act.res_model, act.res_id), due.strftime('%d/%m/%Y') if due else 'tanpa tenggat'),
                'meta': 'Terlambat' if overdue else (due.strftime('%d/%m') if due else ''),
                'target': _target_for(act.res_model),
            })
        return {'key': 'activities', 'label': 'Activities Odoo', 'icon': 'activities', 'count': count, 'items': items}

    # ---------------------------------------------------------------- tasks
    def _tasks(self, env, actor, ctx):
        task = env['project.task'].sudo()
        mine = [('user_ids', 'in', [actor['uid']]), ('stage_id.fold', '=', False)]
        week_end = (ctx['today_date'] + timedelta(days=7)).isoformat()
        # Termasuk tugas tanpa tenggat: mayoritas tugas aktif tidak punya
        # date_deadline, jadi filter ≤7 hari saja membuat seksi ini mati.
        # PostgreSQL mengurutkan NULL terakhir untuk ASC → yang bertenggat
        # tetap tampil lebih dulu.
        near_domain = [*mine, '|', ('date_deadline', '=', False), ('date_deadline', '<=', week_end)]
        count = task.search_count(near_domain)
        total_mine = task.search_count(mine)
        rows = task.search(near_domain, order='date_deadline asc', limit=5)
        items = []
        for t in rows:
            due = _as_date(t.date_deadline)
            overdue = bool(due and due < ctx['today_date'])
            items.append({
                'title': _s(t.name) or 'Tugas',
                'sub': '%s · %s' % (t.project_id.name if t.project_id else 'Project', _s(t.stage_id.name) if t.stage_id else ''),
                'meta': 'Terlambat' if overdue else (due.strftime('%d/%m') if due else 'Tanpa tenggat'),
                'target': 'aktivitas',
            })
        return {
            'key': 'tasks',
            'label': 'Tugas saya (≤7 hari / tanpa tenggat)',
            'icon': 'tasks',
            'count': count,
            'items': items,
            'extra': {'tugasSaya': total_mine},
        }

    # ----------------------------------------------------------------- cart
    def _cart(self, env, actor, ctx):
        role = ctx['role']
        if role not in ('kasir', 'agen'):
            return None
        koloni = ctx['koloni']
        domain = [('x_namlah_role_code', '=', 'kasir'), ('state', 'in', ['draft', 'sent', 'sale'])]
        if koloni:
            domain.append(('x_namlah_koloni_code', '=', koloni))
        order = env['sale.order'].sudo()
        count = order.search_count(domain)
        rows = order.search(domain, order='date_order desc', limit=5)
        items = []
        for row in rows:
            customer = None
            if row.partner_shipping_id:
                customer = row.partner_shipping_id.name
            elif row.partner_id:
                customer = row.partner_id.name
            items.append({
                'title': _s(row.name) or 'Pesanan',
                'sub': '%s · %s' % (_s(customer) or 'Umum', _rp(row.amount_total)),
                'meta': _s(row.state),
                'target': 'kasir',
            })
        return {'key': 'cart', 'label': 'Keranjang belum diproses', 'icon': 'cart', 'count': count, 'items': items}

    # ---------------------------------------------------------------- bills
    def _bills(self, env, actor, ctx):
        """F3 — tagihan/ringkasan per role dari **akun + analytic koloni**.

        Dulu cabang ini menebak dari ``move_type``. Sekarang daftar akun diambil
        dari ICP ``namlah.bills.role_accounts`` (fallback default di modul ini),
        lalu baris ``account.move.line`` difilter menurut kode akun + koloni
        (field F2 dan/atau analytic Y-1). Jurnal rekap ``entry`` dari F2 akhirnya
        ikut terbaca, begitu pula peran yang sebelumnya jatuh ke "tagihan saya"
        (UMKM, surveyor, koperasi).
        """
        role = ctx['role']
        koloni = ctx['koloni']
        cfg = _bills_config(env, role)
        label = cfg.get('label') or 'Tagihan Saya'
        target = cfg.get('target') or 'akun'
        items = []

        def outstanding_row(move_row, prefix, tgt, amount=None):
            due = move_row.invoice_date_due.strftime('%d/%m/%Y') if move_row.invoice_date_due else '-'
            value = move_row.amount_residual if amount is None else amount
            return {
                'title': '%s · %s' % (prefix, _transaction_label(move_row)),
                'sub': 'Jatuh tempo %s · sisa %s' % (due, _rp(value)),
                'meta': 'Belum lunas',
                'target': tgt,
            }

        # Transport masih memakai fare di project.task sampai rekap trip jalan;
        # koloni kini ikut difilter dan insentif 2120 dibaca dari jurnal F2.
        if role in TRANSPORT_PLUS:
            task = env['project.task'].sudo()
            task_domain = [
                ('user_ids', 'in', [actor['uid']]),
                ('x_namlah_fare', '>', 0),
                ('stage_id.fold', '=', True),
            ]
            if koloni:
                task_domain.append(('x_namlah_koloni_code', '=', koloni))
            done = task.search(task_domain)
            fare_30 = sum(float(t.x_namlah_fare or 0) for t in done)
            done_today = [t for t in done
                          if t.write_date and Datetime.to_string(t.write_date) >= ctx['today_str']]
            fare_today = sum(float(t.x_namlah_fare or 0) for t in done_today)
            if fare_30 > 0:
                items.append({
                    'title': 'Pendapatan jasa (30 hari)',
                    'sub': '%s · %d trip selesai' % (_rp(fare_30), len(done)),
                    'meta': '30 hari', 'target': target,
                })
            if fare_today > 0:
                items.append({
                    'title': 'Pendapatan hari ini', 'sub': _rp(fare_today),
                    'meta': 'hari ini', 'target': target,
                })
            code_to_id = _accounts_by_code(env, cfg.get('accounts', []))
            payable_ids = [code_to_id[c] for c in ('2120',) if c in code_to_id]
            if payable_ids:
                payable_lines = env['account.move.line'].sudo().search(
                    [('account_id', 'in', payable_ids), ('parent_state', '=', 'posted')]
                    + _koloni_line_domain(env, koloni)
                    + ['|', ('partner_id', '=', ctx.get('partner_id')),
                       ('move_id.partner_id', '=', ctx.get('partner_id'))], limit=50)
                unpaid = sum(abs(float(l.balance or 0.0)) for l in payable_lines)
                if unpaid > 0:
                    items.append({
                        'title': 'Insentif belum dibayar', 'sub': _rp(unpaid),
                        'meta': 'belum dibayar', 'target': target,
                    })
            return {'key': 'bills', 'label': label, 'icon': 'bills',
                    'count': len(items), 'items': items, 'always': bool(items)}

        code_to_id = _accounts_by_code(env, cfg.get('accounts', []))
        Line = env['account.move.line'].sudo()
        count = 0

        # Akun belum diimpor → jangan regresi; pakai aturan lama berbasis invoice.
        if not code_to_id:
            domain = [
                ('state', '=', 'posted'), ('payment_state', 'in', ['not_paid', 'partial']),
                ('move_type', '=', 'out_invoice'),
                ('partner_id', 'child_of', ctx.get('partner_id')),
            ]
            rows = env['account.move'].sudo().search(
                domain, order='invoice_date_due asc', limit=5)
            return {
                'key': 'bills', 'label': label, 'icon': 'bills',
                'count': env['account.move'].sudo().search_count(domain),
                'items': [outstanding_row(r, cfg.get('prefix') or 'Saya', target) for r in rows],
                'always': bool(rows),
            }

        income_codes = set(cfg.get('income') or [])
        income_ids = {code_to_id[c] for c in income_codes if c in code_to_id}
        bill_ids = [acct_id for code, acct_id in code_to_id.items() if code not in income_codes]

        base = [('parent_state', '=', 'posted')] + _koloni_line_domain(env, koloni)
        if cfg.get('partner') and ctx.get('partner_id'):
            base += ['|', ('partner_id', 'child_of', ctx['partner_id']),
                     ('move_id.partner_id', 'child_of', ctx['partner_id'])]

        # 1) Tagihan / utang / persediaan — satu item per jurnal.
        if bill_ids:
            lines = Line.search(base + [('account_id', 'in', bill_ids)],
                                order='date_maturity asc', limit=200)
            grouped = defaultdict(float)
            sample, prefix_of = {}, {}
            for line in lines:
                amount = abs(float(line.balance or 0.0))
                if amount < 0.01:
                    continue
                move_id = line.move_id.id
                grouped[move_id] += amount
                sample.setdefault(move_id, line)
                prefix_of.setdefault(
                    move_id, _BILL_PREFIX_BY_CODE.get(line.account_id.code)
                    or cfg.get('prefix') or 'Tagihan')
            count = len(grouped)
            ordered = sorted(grouped.items(),
                             key=lambda kv: sample[kv[0]].date_maturity or datetime.max.date())
            for move_id, amount in ordered[:5]:
                items.append(outstanding_row(
                    env['account.move'].sudo().browse(move_id),
                    prefix_of[move_id], target, amount))

        # 2) Ringkasan pendapatan. Kasir/agen memakai SO real-time bila ada;
        #    kalau belum, jatuh ke baris akun pendapatan dari jurnal F2.
        income_shown = False
        if cfg.get('today'):
            sale = env['sale.order'].sudo()
            today_domain = [('x_namlah_role_code', '=', 'kasir'),
                            ('date_order', '>=', ctx['today_str'])]
            if koloni:
                today_domain.append(('x_namlah_koloni_code', '=', koloni))
            today_orders = sale.search(today_domain)
            if today_orders:
                items.append({
                    'title': 'Pendapatan kasir hari ini',
                    'sub': '%s · %d transaksi' % (
                        _rp(sum(float(o.amount_total or 0) for o in today_orders)),
                        len(today_orders)),
                    'meta': 'summary', 'target': target,
                })
                count += 1
                income_shown = True
        if income_ids and not income_shown:
            income_lines = Line.search(base + [
                ('account_id', 'in', list(income_ids)), ('credit', '>', 0)], limit=300)
            total = sum(float(l.credit or 0.0) - float(l.debit or 0.0)
                        for l in income_lines)
            if total > 0:
                items.append({
                    'title': 'Ringkasan ' + label,
                    'sub': '%s · %d jurnal' % (
                        _rp(total), len({l.move_id.id for l in income_lines})),
                    'meta': 'summary', 'target': target,
                })
                count += 1

        # 3) Ratu/admin/PIC: ringkasan laba koloni dari helper P&L yang sama
        #    dengan endpoint /api/beranda/pnl.
        if cfg.get('pnl'):
            pnl = _pnl(env, koloni)
            if pnl['hasData']:
                items.append({
                    'title': 'Laba koloni %s' % (koloni or 'semua'),
                    'sub': 'Pendapatan %s · beban %s' % (
                        _rp(pnl['income']), _rp(pnl['expense'])),
                    'meta': 'P&L', 'target': 'akun',
                })
                count += 1

        return {'key': 'bills', 'label': label, 'icon': 'bills', 'count': count,
                'items': items[:6], 'always': bool(items)}
