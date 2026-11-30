"""
Controller kecil untuk Komunitas Namlah (backend, internal user).

Dipakai oleh client action OWL Komunitas untuk menandai pesan channel
sebagai terbaca (set last seen) — operasi ini privat di Odoo, jadi lewat
route auth='user', bukan RPC.
"""
import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class NamlahKomunitasController(http.Controller):

    @http.route('/namlah/komunitas/seen', type='jsonrpc', auth='user', methods=['POST'], csrf=False)
    def seen(self, channel_id=None, **_):
        try:
            channel_id = int(channel_id or 0)
        except (TypeError, ValueError):
            channel_id = 0
        if not channel_id:
            return {'ok': False}
        env = request.env
        channel = env['discuss.channel'].browse(channel_id).exists()
        if not channel:
            return {'ok': False}
        last = env['mail.message'].search(
            [('model', '=', 'discuss.channel'), ('res_id', '=', channel.id), ('message_type', '=', 'comment')],
            order='id desc', limit=1,
        )
        if not last:
            return {'ok': True, 'seen': False}
        partner = env.user.partner_id
        member = env['discuss.channel.member'].search(
            [('channel_id', '=', channel.id), ('partner_id', '=', partner.id)], limit=1,
        )
        if not member:
            try:
                channel._add_members(partners=partner)
                member = env['discuss.channel.member'].search(
                    [('channel_id', '=', channel.id), ('partner_id', '=', partner.id)], limit=1,
                )
            except Exception:
                member = env['discuss.channel.member'].browse()
        if member:
            member._set_last_seen_message(last, notify=False)
            return {'ok': True, 'seen': True}
        return {'ok': True, 'seen': False}

    @http.route('/namlah/komunitas/dm', type='jsonrpc', auth='user', methods=['POST'], csrf=False)
    def dm(self, partner_id=None, **_):
        """Get-or-create channel chat 1:1 dengan partner internal."""
        try:
            partner_id = int(partner_id or 0)
        except (TypeError, ValueError):
            partner_id = 0
        if not partner_id or partner_id == request.env.user.partner_id.id:
            return {'ok': False, 'error': 'Partner tidak valid.'}
        partner = request.env['res.partner'].browse(partner_id).exists()
        if not partner:
            return {'ok': False, 'error': 'Partner tidak ditemukan.'}
        channel = request.env['discuss.channel']._get_or_create_chat([partner.id])
        return {'ok': True, 'channelId': channel.id}

    @http.route('/namlah/komunitas/members', type='jsonrpc', auth='user', methods=['POST'], csrf=False)
    def members(self, **_):
        """Direktori semua internal user aktif untuk Komunitas (lintas koloni)."""
        env = request.env
        users = env['res.users'].sudo().search_read(
            [('share', '=', False), ('active', '=', True)],
            ['id', 'name', 'login', 'partner_id', 'x_namlah_semut_id', 'x_namlah_active_koloni_code'],
            order='name asc',
            limit=500,
        )
        partner_ids = [u['partner_id'][0] for u in users if u.get('partner_id')]
        partners = env['res.partner'].sudo().search_read(
            [('id', 'in', partner_ids)],
            ['id', 'x_namlah_koloni_code', 'x_namlah_role_code', 'x_namlah_nama_sapaan'],
        ) if partner_ids else []
        by_pid = {p['id']: p for p in partners}
        out = []
        my_uid = env.user.id
        for u in users:
            pid = u['partner_id'][0] if u.get('partner_id') else False
            p = by_pid.get(pid, {})
            out.append({
                'id': u['id'],
                'name': u.get('name') or '',
                'login': u.get('login') or '',
                'partnerId': pid,
                'isSelf': u['id'] == my_uid,
                'semutId': u.get('x_namlah_semut_id') or '',
                'koloni': p.get('x_namlah_koloni_code') or u.get('x_namlah_active_koloni_code') or '',
                'role': p.get('x_namlah_role_code') or '',
                'sapaan': p.get('x_namlah_nama_sapaan') or '',
            })
        return {'ok': True, 'members': out}
