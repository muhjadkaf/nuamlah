from odoo import http


class SelftestWildcardCors(http.Controller):

    @http.route('/namlah/selftest/webhook', methods=['POST'], auth='public',
                csrf=False, cors='*')
    def webhook(self):
        return {}
