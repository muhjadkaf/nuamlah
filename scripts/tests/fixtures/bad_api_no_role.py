"""Fixture negatif: route /api/... memakai namlah_route tanpa peran."""
from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route


class BadNoRoleController(http.Controller):

    @namlah_route('/api/selftest/bad', methods=['GET'])
    def bad_no_role(self, **kw):
        return 'bad'
