"""Orders API — riwayat pesanan pelanggan (read-only)."""
from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import get_actor, json_error, json_ok, service_env

_WAITING = {'draft', 'sent', 'sale'}


class NamlahOrders(http.Controller):
    @namlah_route('/api/orders/mine', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def mine(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')

        env = service_env()
        rows = env['sale.order'].search([
            '|',
            ('partner_id', '=', actor['partnerId']),
            ('partner_shipping_id', 'child_of', actor['partnerId']),
        ], limit=50, order='date_order desc')

        orders = []
        for row in rows:
            note = (row.note or '').strip()
            orders.append({
                'id': row.id,
                'name': row.name or f'SO-{row.id}',
                'dateOrder': row.date_order.strftime('%Y-%m-%d %H:%M:%S') if row.date_order else '',
                'amountTotal': row.amount_total or 0.0,
                'state': row.state or '',
                'items': len(row.order_line),
                'customerNote': note,
            })

        return json_ok({
            'orders': orders,
            'summary': {
                'count': len(orders),
                'total': sum(o['amountTotal'] for o in orders),
                'waiting': sum(1 for o in orders if o['state'] in _WAITING),
                'done': sum(1 for o in orders if o['state'] == 'done'),
            },
        })
