"""Endpoint khusus KPI beranda Namlah — detail lebih kaya untuk pop-up kartu.

Dipakai Flutter (`GET /api/kpi/detail?kind=koloni|semut|validasi|order|tugas`)
untuk mengisi pop-up detail kartu KPI di beranda. Sesi wajib; role-aware:

* Ratu/Admin  → agregat global (setara /api/admin/stats, ditambah tren & rincian).
* Semut biasa → agregat koloni sendiri / data miliknya (bukan angka admin-only).

Tidak pernah melempar error untuk sesi valid — bila data kosong, balas rows kosong.
Nilai angka dikirim mentah (integer); string rupiah/angka dirows sudah diformat.
"""
import logging
from datetime import datetime, timedelta

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.fields import Datetime

from .helpers import get_actor, is_ratu_or_admin, json_error, json_ok, service_env

_logger = logging.getLogger(__name__)

_KINDS = ('koloni', 'semut', 'validasi', 'order', 'tugas')


def _s(value):
    return (value or '').strip()


def _rp(value):
    try:
        amount = float(value or 0.0)
    except (TypeError, ValueError):
        amount = 0.0
    return 'Rp ' + format(int(round(amount)), ',').replace(',', '.')


def _count_semut(env, extra=()):
    domain = [('x_namlah_semut_id', '!=', False), ('x_namlah_semut_id', '!=', ''), *extra]
    return env['res.partner'].sudo().search_count(domain)


def _rows(*pairs):
    return [{'label': str(label), 'value': str(value)} for label, value in pairs]


class NamlahKpi(http.Controller):
    @namlah_route('/api/kpi/detail', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def detail(self, kind=None, **_):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak aktif. Login dulu.')
        kind = _s(kind or '').lower()
        if kind not in _KINDS:
            return json_error(400, "kind wajib salah satu: %s." % ', '.join(_KINDS))

        env = service_env()
        ctx = {
            'admin_like': is_ratu_or_admin(actor),
            'koloni': _s(actor.get('koloniCode')),
            'wilayah': _s(actor.get('wilayahCode')),
        }
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        ctx['today_str'] = Datetime.to_string(today)
        ctx['week_start_str'] = Datetime.to_string(today - timedelta(days=6))
        ctx['month_start_str'] = Datetime.to_string(today.replace(day=1))
        ctx['deadline_7d'] = (today + timedelta(days=7)).date().isoformat()

        handler = {
            'koloni': self._koloni,
            'semut': self._semut,
            'validasi': self._validasi,
            'order': self._order,
            'tugas': self._tugas,
        }[kind]
        try:
            payload = handler(env, actor, ctx)
        except Exception:
            _logger.warning('KPI detail gagal kind=%s', kind, exc_info=True)
            payload = {'value': 0, 'valueSub': None, 'rows': []}
        return json_ok({'kind': kind, **payload})

    # ---------------------------------------------------------------- koloni
    def _koloni(self, env, actor, ctx):
        rows = []
        koloni = ctx['koloni']
        if koloni:
            rows.append({'label': 'Koloni Anda', 'value': koloni})
        if ctx['wilayah']:
            rows.append({'label': 'Wilayah Anda', 'value': ctx['wilayah']})
        koloni_domain = [('x_namlah_is_koloni', '=', True)]
        total = env['res.partner'].sudo().search_count(koloni_domain)
        kota = env['res.partner'].sudo().search_count(
            [*koloni_domain, ('x_namlah_koloni_code', 'like', 'koloni_kota_%')]
        )
        new_month = env['res.partner'].sudo().search_count(
            [*koloni_domain, ('create_date', '>=', ctx['month_start_str'])]
        )
        rows.append({'label': 'Koloni kota', 'value': str(kota)})
        rows.append({'label': 'Sub-koloni / kecamatan', 'value': str(max(total - kota, 0))})
        rows.append({'label': 'Koloni baru bulan ini', 'value': str(new_month)})
        if koloni:
            anggota = _count_semut(env, [('x_namlah_koloni_code', '=', koloni)])
            rows.append({'label': 'Semut di koloni Anda', 'value': str(anggota)})
        return {'value': total, 'valueSub': None, 'rows': rows}

    # ---------------------------------------------------------------- semut
    def _semut(self, env, actor, ctx):
        koloni = ctx['koloni']
        kol_mine = _count_semut(env, [('x_namlah_koloni_code', '=', koloni)]) if koloni else 0
        total = _count_semut(env)
        new_month = _count_semut(env, [('create_date', '>=', ctx['month_start_str'])])
        rows = []
        if koloni:
            rows.append({'label': 'Semut di koloni Anda', 'value': str(kol_mine)})
        rows.append({'label': 'Semut baru bulan ini (seluruh jaringan)', 'value': str(new_month)})
        rows.append({'label': 'Role Anda', 'value': _s(actor.get('roleCode')) or 'member'})
        if koloni:
            role_counts = []
            for role in ('ratu', 'admin', 'member', 'kasir', 'pedagang', 'umkm', 'kurir', 'ojek', 'surveyor'):
                count = _count_semut(env, [('x_namlah_koloni_code', '=', koloni), ('x_namlah_role_code', '=', role)])
                if count:
                    role_counts.append((role, count))
            role_counts.sort(key=lambda item: item[1], reverse=True)
            for role, count in role_counts[:5]:
                rows.append({'label': 'Role · %s' % role, 'value': str(count)})
        rows.append({'label': 'Semut terdaftar (seluruh jaringan)', 'value': str(total)})
        if ctx['admin_like']:
            return {'value': total, 'valueSub': None, 'rows': rows}
        return {'value': kol_mine, 'valueSub': '%d di seluruh jaringan' % total, 'rows': rows}

    # ------------------------------------------------------------- validasi
    def _validasi(self, env, actor, ctx):
        sub = env['x_namlah.product.submission'].sudo()
        koloni = ctx['koloni']
        pending_all = sub.search_count([('x_status', '=', 'pending')])
        rows = []

        if ctx['admin_like']:
            if koloni:
                mine_koloni = sub.search_count([('x_status', '=', 'pending'), ('x_koloni_code', '=', koloni)])
                rows.append({'label': 'Pending dari koloni Anda', 'value': str(mine_koloni)})
            latest = sub.search([('x_status', '=', 'pending')], limit=5, order='id desc')
            for s in latest:
                rows.append({'label': (s.x_name or 'Produk')[:80], 'value': _rp(s.x_price)})
            if len(latest) == 0:
                rows.append({'label': 'Antrean kosong', 'value': '0'})
            value = pending_all
        else:
            mine_domain = [('x_submitted_by_partner_id', '=', actor['partnerId'])]
            mine_pending = sub.search_count([*mine_domain, ('x_status', '=', 'pending')])
            mine_published = sub.search_count([*mine_domain, ('x_status', '=', 'published')])
            mine_rejected = sub.search_count([*mine_domain, ('x_status', '=', 'rejected')])
            rows.append({'label': 'Pengajuan saya terbit', 'value': str(mine_published)})
            rows.append({'label': 'Pengajuan saya ditolak', 'value': str(mine_rejected)})
            latest = sub.search(mine_domain, limit=5, order='id desc')
            for s in latest:
                rows.append({'label': (s.x_name or 'Produk')[:80], 'value': _s(s.x_status) or 'pending'})
            rows.append({'label': 'Antrean pending (semua koloni)', 'value': str(pending_all)})
            value = mine_pending
        if ctx['admin_like']:
            rows.insert(0, {'label': 'Antrean pending (semua)', 'value': str(pending_all)})
        return {'value': value, 'valueSub': None, 'rows': rows}

    # ---------------------------------------------------------------- order
    def _order(self, env, actor, ctx):
        sale = env['sale.order'].sudo()
        koloni = ctx['koloni']

        def amount_sum(records):
            return sum(float(o.amount_total or 0.0) for o in records)

        if ctx['admin_like']:
            orders_today = sale.search([('date_order', '>=', ctx['today_str'])])
            orders_week = sale.search([('date_order', '>=', ctx['week_start_str'])])
            count_today = len(orders_today)
            sum_today = amount_sum(orders_today)
            kasir_total = sale.search_count([('x_namlah_role_code', '=', 'kasir')])
            rows = [
                {'label': 'Transaksi hari ini', 'value': str(count_today)},
                {'label': 'Nilai hari ini', 'value': _rp(sum_today)},
                {'label': 'Transaksi 7 hari terakhir', 'value': str(len(orders_week))},
                {'label': 'Nilai 7 hari terakhir', 'value': _rp(amount_sum(orders_week))},
                {'label': 'Rata-rata / transaksi hari ini', 'value': _rp(sum_today / count_today) if count_today else 'Rp 0'},
                {'label': 'Struk kasir tercatat (semua koloni)', 'value': str(kasir_total)},
            ]
            return {'value': count_today, 'valueSub': _rp(sum_today), 'rows': rows}

        domain = [('x_namlah_role_code', '=', 'kasir')]
        if koloni:
            domain.append(('x_namlah_koloni_code', '=', koloni))
        kasir = sale.search(domain, order='date_order desc')
        today_rows = [o for o in kasir if o.date_order and Datetime.to_string(o.date_order) >= ctx['today_str']]
        week_rows = [o for o in kasir if o.date_order and Datetime.to_string(o.date_order) >= ctx['week_start_str']]
        sum_today = amount_sum(today_rows)
        sum_all = amount_sum(kasir)
        scope = 'koloni Anda' if koloni else 'semua koloni'
        rows = [
            {'label': 'Transaksi kasir hari ini (%s)' % scope, 'value': str(len(today_rows))},
            {'label': 'Nilai hari ini (%s)' % scope, 'value': _rp(sum_today)},
            {'label': 'Total struk kasir (%s)' % scope, 'value': str(len(kasir))},
            {'label': 'Nilai total (%s)' % scope, 'value': _rp(sum_all)},
            {'label': 'Transaksi 7 hari terakhir', 'value': str(len(week_rows))},
            {'label': 'Nilai 7 hari terakhir', 'value': _rp(amount_sum(week_rows))},
        ]
        return {'value': len(today_rows), 'valueSub': _rp(sum_today), 'rows': rows}

    # ---------------------------------------------------------------- tugas
    def _tugas(self, env, actor, ctx):
        task = env['project.task'].sudo()
        koloni = ctx['koloni']
        mine_domain = [('user_ids', 'in', [actor['uid']]), ('stage_id.fold', '=', False)]
        n_mine = task.search_count(mine_domain)
        n_deadline = task.search_count(
            [*mine_domain, ('date_deadline', '!=', False), ('date_deadline', '<=', ctx['deadline_7d'])]
        )
        rows = _rows(
            ('Tugas saya (belum selesai)', n_mine),
            ('Deadline 7 hari ke depan', n_deadline),
        )
        if koloni:
            projects = env['project.project'].sudo().search([('x_namlah_koloni_code', '=', koloni)])
            rows.append({'label': 'Proyek koloni', 'value': str(len(projects))})
            if projects:
                board = task.search_count([('project_id', 'in', projects.ids)])
                rows.append({'label': 'Tugas di papan koloni (semua)', 'value': str(board)})
                stages = env['project.task.type'].sudo().search(
                    [('project_ids', 'in', projects.ids)], order='sequence asc'
                )
                for stage in stages[:6]:
                    count = task.search_count([('project_id', 'in', projects.ids), ('stage_id', '=', stage.id)])
                    if count:
                        rows.append({'label': 'Fase · %s' % _s(stage.name), 'value': str(count)})
        else:
            rows.append({'label': 'Koloni Anda', 'value': '-'})
        return {'value': n_mine, 'valueSub': None, 'rows': rows}
