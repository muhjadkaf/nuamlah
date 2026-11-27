"""Fixture negatif: route /api/... memakai @http.route biasa (bukan namlah_route)."""
from odoo import http


class BadPlainRouteController(http.Controller):

    @http.route('/api/selftest/bad3', type='http', auth='none', methods=['GET'], csrf=False)
    def bad_plain_route(self, **kw):
        return 'bad'
