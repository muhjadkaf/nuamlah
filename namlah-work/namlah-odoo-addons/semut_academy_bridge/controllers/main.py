"""Jembatan Semut Academy (belajar.lokal.or.id) -> eLearning Odoo.

Endpoint:
  POST /api/semut/academy/login  {login, pin} -> {token, uid, name}
  POST /api/semut/academy/sync   {token, events:[...], totalXp} -> {karmaAwarded, badgesGranted, totalKarma}

Autentikasi memakai PIN portal Namlah (ir.config_parameter `namlah.pin.<uid>`,
hashed dengan pepper yang sama). Token = HMAC-SHA256 bertanggal-kedaluwarsa
(30 hari), bukan sesi Odoo, sehingga tidak bergantung cookie lintas-origin.

Idempoten: per uid, server mencatat id yang sudah diberikan karma/badge
(ir.config_parameter `namlah.semut.synced.<uid>`) sehingga sync berulang aman.
"""
import base64
import hashlib
import hmac
import json
import time

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request
import logging

from odoo.addons.namlah_api.controllers.helpers import (
    hash_pin, service_env, read_json_body, json_error, json_ok,
)

_logger = logging.getLogger(__name__)

TOKEN_TTL = 30 * 24 * 3600
TOKEN_SECRET_KEY = 'namlah.semut_academy.token_secret'
SYNCED_KEY = 'namlah.semut.synced.{}'
CORS_ORIGIN = 'https://belajar.lokal.or.id'

# Semut Academy badge id -> external id modul ini
BADGE_REF = {
    'first': 'semut_academy_bridge.badge_sm_first',
    'kalimba1': 'semut_academy_bridge.badge_sm_kalimba1',
    'kalimba3': 'semut_academy_bridge.badge_sm_kalimba3',
    'kalimba-all': 'semut_academy_bridge.badge_sm_kalimba_all',
    'biola1': 'semut_academy_bridge.badge_sm_biola1',
    'biola-all': 'semut_academy_bridge.badge_sm_biola_all',
    'arab1': 'semut_academy_bridge.badge_sm_arab1',
    'arab-all': 'semut_academy_bridge.badge_sm_arab_all',
    'songs5': 'semut_academy_bridge.badge_sm_songs5',
    'songs10': 'semut_academy_bridge.badge_sm_songs10',
    'akhlak-all': 'semut_academy_bridge.badge_sm_akhlak_all',
    'tasawuf-all': 'semut_academy_bridge.badge_sm_tasawuf_all',
    'all': 'semut_academy_bridge.badge_sm_all',
}


def _icp_get(key, default=''):
    try:
        return service_env()['ir.config_parameter'].sudo().get_str(key, default)
    except Exception:
        return default


def _icp_set(key, value):
    env = service_env()
    param = env['ir.config_parameter'].sudo().search([('key', '=', key)], limit=1)
    if param:
        param.write({'value': value})
    else:
        env['ir.config_parameter'].sudo().set_str(key, value)


def _secret():
    s = _icp_get(TOKEN_SECRET_KEY, '')
    if not s:
        import secrets as _secrets
        s = _secrets.token_hex(32)
        _icp_set(TOKEN_SECRET_KEY, s)
    return s


def _make_token(uid):
    exp = int(time.time()) + TOKEN_TTL
    payload = f'{uid}:{exp}'
    sig = hmac.new(_secret().encode(), payload.encode(), hashlib.sha256).hexdigest()
    token = base64.urlsafe_b64encode(payload.encode()).decode().rstrip('=') + '.' + sig
    return token


def _read_token(token):
    try:
        b64, sig = token.rsplit('.', 1)
        payload = base64.urlsafe_b64decode(b64 + '=' * (-len(b64) % 4)).decode()
        uid_s, exp_s = payload.split(':', 1)
        expect = hmac.new(_secret().encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expect, sig):
            return None
        if int(exp_s) < int(time.time()):
            return None
        return int(uid_s)
    except Exception:
        return None


def _normalize_login(raw):
    digits = ''.join(ch for ch in str(raw or '') if ch.isdigit())
    if not digits:
        return ''
    if digits.startswith('0062'):
        digits = digits[2:]
    elif digits.startswith('0'):
        digits = '62' + digits[1:]
    elif digits.startswith('8'):
        digits = '62' + digits
    return digits


def _synced(uid):
    try:
        raw = _icp_get(SYNCED_KEY.format(uid), '{}')
        return json.loads(raw) if raw else {}
    except Exception:
        return {}


def _save_synced(uid, data):
    _icp_set(SYNCED_KEY.format(uid), json.dumps(data))


class SemutAcademyBridge(http.Controller):

    @namlah_route('/api/semut/academy/login', type='http', auth='none', methods=['POST', 'OPTIONS'], csrf=False,
                cors=CORS_ORIGIN, peran=['member'], scope=['koloni'])
    def login(self, **_):
        body = read_json_body()
        login = _normalize_login(body.get('login'))
        pin = str(body.get('pin') or '').strip()
        if not login or not pin:
            return json_error(400, 'login dan pin wajib diisi.')
        env = service_env()
        user = env['res.users'].sudo().search([('login', '=', login)], limit=1)
        if not user:
            return json_error(401, 'Login atau PIN salah.')
        stored = _icp_get(f'namlah.pin.{user.id}', '')
        if not stored or stored != hash_pin(pin):
            return json_error(401, 'Login atau PIN salah.')
        return json_ok({'token': _make_token(user.id), 'uid': user.id, 'name': user.partner_id.name or user.login})

    @namlah_route('/api/semut/academy/sync', type='http', auth='none', methods=['POST', 'OPTIONS'], csrf=False,
                cors=CORS_ORIGIN, peran=['member'], scope=['koloni'])
    def sync(self, **_):
        body = read_json_body()
        uid = _read_token(str(body.get('token') or ''))
        if not uid:
            return json_error(401, 'Token tidak valid atau kedaluarsa. Login ulang.')
        env = service_env()
        user = env['res.users'].sudo().browse(uid).exists()
        if not user:
            return json_error(404, 'User tidak ditemukan.')

        synced = _synced(uid)
        lessons_done = set(synced.get('lessons') or [])
        songs_done = set(synced.get('songs') or [])
        badges_done = set(synced.get('badges') or [])
        karma_award = 0
        badge_names = []

        for ev in (body.get('events') or []):
            kind = ev.get('kind')
            eid = str(ev.get('id') or '')
            xp = int(ev.get('xp') or 0)
            if kind == 'lesson' and eid and eid not in lessons_done:
                lessons_done.add(eid)
                karma_award += max(0, xp)
            elif kind == 'song' and eid and eid not in songs_done:
                songs_done.add(eid)
                karma_award += max(0, xp)
            elif kind == 'badge' and eid in BADGE_REF and eid not in badges_done:
                badge = env.ref(BADGE_REF[eid], raise_if_not_found=False)
                if badge:
                    try:
                        env['gamification.badge_user'].sudo().create({
                            'badge_id': badge.id,
                            'user_id': user.id,
                        })
                        badge_names.append(badge.name)
                    except Exception:
                        # badge sudah pernah diklaim misalnya — anggap selesai agar tidak berulang
                        _logger.warning('Semut Academy: badge create gagal untuk %s/%s', uid, eid, exc_info=True)
                    badges_done.add(eid)

        if karma_award:
            old_karma = int(user.karma or 0)
            env['gamification.karma.tracking'].sudo().create({
                'user_id': user.id,
                'old_value': old_karma,
                'new_value': old_karma + karma_award,
                'reason': f'Semut Academy: {karma_award} karma dari progres belajar',
                'origin_ref': f'res.users,{user.id}',
            })

        _save_synced(uid, {
            'lessons': sorted(lessons_done),
            'songs': sorted(songs_done),
            'badges': sorted(badges_done),
        })

        return json_ok({
            'karmaAwarded': karma_award,
            'badgesGranted': badge_names,
            'totalKarma': int(user.karma or 0),
        })
