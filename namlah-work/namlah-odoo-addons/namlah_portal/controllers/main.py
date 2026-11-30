import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)

# Role code -> (label, kelas badge). Dipakai untuk chip role di hero.
ROLE_LABELS = {
    'member': 'Member',
    'surveyor': 'Surveyor',
    'kurir': 'Kurir',
    'driver': 'Driver/Ojek',
    'kasir': 'Kasir',
    'umkm': 'UMKM',
    'koperasi': 'Koperasi',
    'ratu': 'Ratu Koloni',
    'admin': 'Admin Namlah',
    'ojek': 'Ojek',
    'becak': 'Becak',
    'taxi': 'Taxi',
    'angkot': 'Angkot',
    'buskota': 'Bus Kota',
    'kereta': 'Kereta',
    'shuttle': 'Shuttle',
    'antarkota': 'Bus Antar Kota',
}


def _format_rupiah(amount):
    try:
        value = int(round(float(amount or 0)))
    except (TypeError, ValueError):
        value = 0
    return 'Rp ' + format(value, ',').replace(',', '.')


class NamlahPortal(http.Controller):

    # ------------------------------------------------------------------
    # Context helpers
    # ------------------------------------------------------------------
    def _membership(self):
        user = request.env.user
        memberships = request.env['x_namlah.membership'].sudo().search(
            [('x_user_id', '=', user.id), ('x_status', '=', 'active')],
            order='id desc',
        )
        return memberships

    def _koloni_partner(self, koloni_code):
        if not koloni_code:
            return request.env['res.partner']
        return request.env['res.partner'].sudo().search(
            [('x_namlah_koloni_code', '=', koloni_code), ('x_namlah_is_koloni', '=', True)],
            limit=1,
        )

    def _namlah_context(self):
        user = request.env.user
        partner = user.partner_id
        memberships = self._membership()
        membership = memberships[:1]
        is_internal = request.env.user.has_group('base.group_user')
        koloni_code = (
            user.x_namlah_active_koloni_code
            or (membership.x_koloni_code if membership else '')
            or partner.x_namlah_koloni_code
            or ''
        ).strip()
        koloni = self._koloni_partner(koloni_code)
        roles = []
        for row in memberships:
            if row.x_role_code and row.x_role_code not in roles:
                roles.append(row.x_role_code)
        if not roles and partner.x_namlah_role_code:
            roles = [partner.x_namlah_role_code]
        role_chips = [
            {'code': code, 'label': ROLE_LABELS.get(code, code.title())}
            for code in roles
        ] or [{'code': 'member', 'label': ROLE_LABELS['member']}]

        # Aktivitas live: 5 task + 3 SO terbaru koloni ini
        tasks, orders = [], []
        if koloni_code:
            task_rows = request.env['project.task'].sudo().search(
                [('x_namlah_koloni_code', '=', koloni_code)],
                limit=5, order='write_date desc',
            )
            for row in task_rows:
                href = f'/web#id={row.id}&model=project.task&view_type=form' if is_internal else '/namlah/aktivitas'
                tasks.append({
                    'id': row.id,
                    'name': row.name or f'Task {row.id}',
                    'project': row.project_id.name if row.project_id else 'Odoo Project',
                    'stage': row.stage_id.name if row.stage_id else '',
                    'updated': row.write_date.strftime('%d %b %Y %H:%M') if row.write_date else '',
                    'href': href,
                })
            order_rows = request.env['sale.order'].sudo().search(
                [('x_namlah_koloni_code', '=', koloni_code)],
                limit=3, order='date_order desc',
            )
            for row in order_rows:
                href = f'/web#id={row.id}&model=sale.order&view_type=form' if is_internal else '/namlah/aktivitas'
                orders.append({
                    'id': row.id,
                    'name': row.name or f'SO {row.id}',
                    'amount': _format_rupiah(row.amount_total),
                    'state': row.state or '',
                    'updated': row.date_order.strftime('%d %b %Y %H:%M') if row.date_order else '',
                    'href': href,
                })

        # eLearning milestones koloni: bergabung / menyelesaikan kursus / lulus kuis
        elearnings = []
        if koloni_code:
            partner_ids = request.env['res.partner'].sudo().search(
                [('x_namlah_koloni_code', '=', koloni_code)], limit=1000).ids
            if partner_ids:
                channel_partner = request.env['slide.channel.partner'].sudo()
                for row in channel_partner.search(
                        [('partner_id', 'in', partner_ids)], limit=40, order='create_date desc'):
                    stamp = row.create_date
                    elearnings.append({
                        'kind': 'join',
                        'title': f'{row.partner_id.name} bergabung kursus',
                        'meta': row.channel_id.name or 'Kursus',
                        'updated': stamp.strftime('%d %b %Y %H:%M') if stamp else '',
                        'href': '/slides',
                        'sort': stamp,
                    })
                    if row.member_status == 'completed':
                        stamp2 = row.write_date
                        elearnings.append({
                            'kind': 'complete',
                            'title': f'{row.partner_id.name} menyelesaikan kursus',
                            'meta': row.channel_id.name or 'Kursus',
                            'updated': stamp2.strftime('%d %b %Y %H:%M') if stamp2 else '',
                            'href': '/slides',
                            'sort': stamp2,
                        })
                slide_partner = request.env['slide.slide.partner'].sudo()
                for row in slide_partner.search(
                        [('partner_id', 'in', partner_ids), ('completed', '=', True)],
                        limit=40, order='write_date desc'):
                    slide = row.slide_id
                    if (slide.slide_type or '') != 'quiz':
                        continue
                    elearnings.append({
                        'kind': 'quiz',
                        'title': f'{row.partner_id.name} lulus kuis',
                        'meta': f'{(slide.channel_id.name or "Kursus")} — {slide.name or "Kuis"}',
                        'updated': row.write_date.strftime('%d %b %Y %H:%M') if row.write_date else '',
                        'href': '/slides',
                        'sort': row.write_date,
                    })
                elearnings.sort(key=lambda e: (e['sort'] is not None, e['sort'] or ''), reverse=True)
                elearnings = [
                    {k: v for k, v in e.items() if k != 'sort'} for e in elearnings[:6]
                ]

        return {
            'partner': partner,
            'semut_id': partner.x_namlah_semut_id or partner.ref or '',
            'koloni_code': koloni_code,
            'koloni_name': koloni.name if koloni else (koloni_code or 'Belum terikat koloni'),
            'role_chips': role_chips,
            'member_since': membership.x_joined_at.strftime('%d %B %Y') if membership and membership.x_joined_at else '',
            'is_kurir': any(r in ('kurir', 'driver') for r in roles),
            'is_kasir': 'kasir' in roles,
            'is_umkm': 'umkm' in roles,
            'is_surveyor': 'surveyor' in roles,
            'is_ratu': any(r in ('ratu', 'admin') for r in roles),
            'internal_user': is_internal,
            'activity_tasks': tasks,
            'activity_orders': orders,
            'activity_elearning': elearnings,
        }

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------
    @http.route('/namlah', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def home(self, **kwargs):
        values = self._namlah_context()
        values.update({
            'page_name': 'namlah_home',
            'no_breadcrumbs': True,
        })
        return request.render('namlah_portal.portal_home', values)

    @http.route('/namlah/segera-hadir', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def coming_soon(self, fitur=None, **kwargs):
        feature = (fitur or 'Fitur ini').strip()[:80]
        return request.render('namlah_portal.coming_soon', {
            'page_name': 'namlah_coming_soon',
            'feature': feature,
        })

    @http.route('/namlah/aktivitas', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def activity_page(self, **kwargs):
        values = self._namlah_context()
        values.update({
            'page_name': 'namlah_activity',
        })
        return request.render('namlah_portal.activity_page', values)
