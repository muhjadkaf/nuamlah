"""
Controller kecil untuk Komunitas Namlah (backend, internal user).

Dipakai oleh client action OWL Komunitas untuk menandai pesan channel
sebagai terbaca (set last seen), DM, dan direktori anggota. Akses dibatasi
oleh scope koloni/aliansi; akses pusat (ADR-005) melewati batas koloni.
"""
import logging

from odoo import http
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import (
    actor_has_active_membership,
    actor_koloni_scope_codes,
    ally_koloni_codes,
    get_actor,
    is_central_actor,
    service_env,
)

_logger = logging.getLogger(__name__)


def _actor_scope(actor):
    env = service_env()
    return env, actor_koloni_scope_codes(actor, env=env)


def _channel_koloni_allowed(env, actor, channel):
    kol = (getattr(channel, 'x_namlah_koloni_code', None) or '').strip()
    if not kol:
        return True
    if is_central_actor(actor, env=env):
        return True
    return kol in ally_koloni_codes(env, (actor or {}).get('koloniCode'))


def _membership_primary(env, partner_id):
    rows = env['x_namlah.membership'].sudo().search([
        ('x_partner_id', '=', partner_id),
        ('x_status', '=', 'active'),
        ('x_active', '=', True),
    ], order='id desc', limit=20)
    chosen = rows[:1]
    for row in rows:
        if (getattr(row, 'x_koloni_code', False) or '').strip():
            chosen = row
            break
    if not chosen:
        return {'koloni': '', 'role': '', 'semutId': ''}
    row = chosen[0]
    koloni = (
        (getattr(row.x_koloni_partner_id, 'x_namlah_koloni_code', False) or '').strip()
        or (getattr(row, 'x_koloni_code', False) or '').strip()
    )
    return {
        'koloni': koloni,
        'role': (getattr(row, 'x_role_code', False) or '').strip().lower(),
        'semutId': (getattr(row, 'x_semut_id', False) or '').strip(),
    }


class NamlahKomunitasController(http.Controller):

    @http.route('/namlah/komunitas/scope', type='jsonrpc', auth='user', methods=['POST'], csrf=False)
    def scope(self, **_):
        actor = get_actor()
        if not actor or not actor_has_active_membership(actor):
            return {'ok': False, 'error': 'Membership aktif diperlukan.'}
        env = service_env()
        central = is_central_actor(actor, env=env)
        codes = None if central else sorted(ally_koloni_codes(env, actor.get('koloniCode')))
        return {
            'ok': True,
            'centralAccess': central,
            'koloniCode': actor.get('koloniCode') or '',
            'allowedKoloniCodes': codes,
        }

    @http.route('/namlah/komunitas/seen', type='jsonrpc', auth='user', methods=['POST'], csrf=False)
    def seen(self, channel_id=None, **_):
        actor = get_actor()
        if not actor or not actor_has_active_membership(actor):
            return {'ok': False, 'error': 'Membership aktif diperlukan.'}
        try:
            channel_id = int(channel_id or 0)
        except (TypeError, ValueError):
            channel_id = 0
        if not channel_id:
            return {'ok': False}
        env = service_env()
        channel = env['discuss.channel'].sudo().browse(channel_id).exists()
        if not channel or not _channel_koloni_allowed(env, actor, channel):
            return {'ok': False}
        last = env['mail.message'].sudo().search(
            [('model', '=', 'discuss.channel'), ('res_id', '=', channel.id), ('message_type', '=', 'comment')],
            order='id desc', limit=1,
        )
        if not last:
            return {'ok': True, 'seen': False}
        partner = env['res.partner'].sudo().browse(actor['partnerId']).exists()
        member = env['discuss.channel.member'].sudo().search(
            [('channel_id', '=', channel.id), ('partner_id', '=', partner.id)], limit=1,
        )
        if not member:
            try:
                channel.sudo()._add_members(partners=partner)
                member = env['discuss.channel.member'].sudo().search(
                    [('channel_id', '=', channel.id), ('partner_id', '=', partner.id)], limit=1,
                )
            except Exception:
                member = env['discuss.channel.member'].sudo().browse()
        if member:
            member.sudo()._set_last_seen_message(last, notify=False)
            return {'ok': True, 'seen': True}
        return {'ok': True, 'seen': False}

    @http.route('/namlah/komunitas/dm', type='jsonrpc', auth='user', methods=['POST'], csrf=False)
    def dm(self, partner_id=None, **_):
        """Get-or-create channel chat 1:1, dibatasi scope koloni/aliansi."""
        actor = get_actor()
        if not actor or not actor_has_active_membership(actor):
            return {'ok': False, 'error': 'Membership aktif diperlukan.'}
        try:
            partner_id = int(partner_id or 0)
        except (TypeError, ValueError):
            partner_id = 0
        if not partner_id or partner_id == actor.get('partnerId'):
            return {'ok': False, 'error': 'Partner tidak valid.'}
        env = service_env()
        partner = env['res.partner'].sudo().browse(partner_id).exists()
        if not partner or partner.x_namlah_is_koloni:
            return {'ok': False, 'error': 'Partner tidak ditemukan.'}
        if not is_central_actor(actor, env=env):
            allowed = ally_koloni_codes(env, actor.get('koloniCode'))
            target_koloni = (partner.x_namlah_koloni_code or '').strip()
            if not target_koloni or target_koloni not in allowed:
                # izinkan juga bila partner punya membership aktif di koloni yang diizinkan
                m = _membership_primary(env, partner.id)
                if not m['koloni'] or m['koloni'] not in allowed:
                    return {'ok': False, 'error': 'Target di luar koloni/aliansi Anda.'}
        channel = env['discuss.channel'].sudo()._get_or_create_chat([partner.id])
        return {'ok': True, 'channelId': channel.id}

    @http.route('/namlah/komunitas/members', type='jsonrpc', auth='user', methods=['POST'], csrf=False)
    def members(self, **_):
        """Direktori anggota, dibatasi scope koloni/aliansi kecuali akses pusat."""
        actor = get_actor()
        if not actor or not actor_has_active_membership(actor):
            return {'ok': False, 'error': 'Membership aktif diperlukan.'}
        env = service_env()
        central = is_central_actor(actor, env=env)
        allowed = None if central else ally_koloni_codes(env, actor.get('koloniCode'))

        domain = [('share', '=', False), ('active', '=', True)]
        users = env['res.users'].sudo().search_read(
            domain,
            ['id', 'name', 'login', 'partner_id'],
            order='name asc',
            limit=1000,
        )
        partner_ids = [u['partner_id'][0] for u in users if u.get('partner_id')]
        partners = env['res.partner'].sudo().browse(partner_ids).exists()
        by_pid = {p.id: p for p in partners}
        out = []
        my_uid = actor.get('uid')
        for u in users:
            pid = u['partner_id'][0] if u.get('partner_id') else False
            p = by_pid.get(pid)
            if not p:
                continue
            m = _membership_primary(env, p.id)
            koloni = m['koloni'] or (p.x_namlah_koloni_code or '').strip()
            if not central:
                if not koloni or koloni not in allowed:
                    continue
            out.append({
                'id': u['id'],
                'name': u.get('name') or '',
                'login': u.get('login') or '',
                'partnerId': pid,
                'isSelf': u['id'] == my_uid,
                'semutId': m['semutId'] or (p.x_namlah_semut_id or ''),
                'koloni': koloni,
                'role': m['role'] or (p.x_namlah_role_code or ''),
                'sapaan': p.x_namlah_nama_sapaan or '',
            })
        return {'ok': True, 'members': out, 'centralAccess': central}
