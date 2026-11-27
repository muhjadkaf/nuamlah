"""Fixture positif: route /api/... dengan deklarasi peran."""
from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route


class GoodWithRoleController(http.Controller):

    @namlah_route('/api/selftest/ok', methods=['GET'], peran=['member'],
                  scope=['api:selftest'])
    def good_with_role(self, **kw):
        return 'ok'
