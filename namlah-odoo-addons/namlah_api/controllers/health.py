"""Health JSON — cek koneksi & server (tanpa auth)."""
import odoo
from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import json_ok


class NamlahHealth(http.Controller):
    @namlah_route('/api/odoo/health', type='http', auth='none', methods=['GET'], csrf=False, peran=['public'], scope=['public'], justification='endpoint publik/webhook sesuai desain')
    def health(self):
        uid = request.session.uid
        return json_ok({
            'status': 'connected',
            'bridge': {
                'live': True,
                'writesEnabled': True,
                'configured': True,
                'apiMode': 'json',
                'target': {
                    'urlHost': request.httprequest.host,
                    'db': get_db_name(),
                    'username': get_session_login(),
                },
            },
            'health': {
                'authenticated': bool(uid),
                'uid': uid or False,
                'apiMode': 'odoo-controller',
                'version': {
                    'server_version': odoo.release.version,
                    'server_version_info': list(odoo.release.version_info),
                    'server_serie': odoo.release.serie,
                },
            },
        })


def get_db_name():
    try:
        cfg = request.env['ir.config_parameter'].sudo().get_str('namlah.db', '')
        if cfg:
            return cfg
    except Exception:
        pass
    return request.db or 'namlah'


def get_session_login():
    try:
        return request.session.get('login') or 'anonymous'
    except Exception:
        return 'anonymous'
