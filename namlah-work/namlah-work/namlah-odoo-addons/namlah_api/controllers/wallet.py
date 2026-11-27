"""/api/wallet* - E-Wallet pribadi Namlah.

Saldo disimpan dengan modul native Odoo `loyalty` (program_type=ewallet):
`loyalty.card.points` (computed dari `loyalty.history`) = saldo, 1 poin = 1 IDR.

Kontrak (dipakai layar E-Wallet di app Namlah):

- GET  /api/wallet                  saldo + info kartu (auto-create kartu 0 bila belum ada)
- GET  /api/wallet/history?limit=50 mutasi saldo (top-up/pembayaran/penyesuaian)
- POST /api/wallet/topup            ajukan top-up; body {"amount": number, "note"?: string}
- GET  /api/wallet/topups?scope=mine|queue   mine = permintaan saya; queue = antrean
                                    persetujuan (role kasir/agen/ratu/admin, koloni-scoped)
- POST /api/wallet/topups/<id>/approve   setujui (role kasir/agen/ratu/admin); idempotent
- POST /api/wallet/topups/<id>/reject    tolak; body {"reason"?: string}
- Pembayaran checkout: paymentMethod='ewallet' (lihat checkout.py) - saldo dipotong
  otomatis saat SO dikonfirmasi.
"""
import logging

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route

from .helpers import (
    get_actor,
    has_active_role,
    is_admin,
    json_error,
    json_ok,
    read_json_body,
    service_env,
)

_logger = logging.getLogger(__name__)

_APPROVER_ROLES = ('kasir', 'agen', 'ratu', 'admin')


def _actor():
    actor = get_actor()
    if not actor:
        return None, json_error(403, 'Sesi tidak terhubung ke partner koloni.')
    return actor, None


def _can_approve(actor):
    return has_active_role(actor, _APPROVER_ROLES)


def _ensure_card(env, actor):
    program = env.ref('namlah_wallet.ewallet_program')
    return program._namlah_ensure_ewallet_card(
        env['res.partner'].browse(actor['partnerId']))


def _wallet_payload(env, actor):
    program = env.ref('namlah_wallet.ewallet_program')
    card = _ensure_card(env, actor)
    return {
        'cardId': card.id,
        'programName': program.name,
        'code': card.code,
        'balance': card.points,
        'balanceDisplay': card.points_display,
        'currency': program.currency_id.name or 'IDR',
        'pointName': card.point_name or 'Rp',
    }


def _history_payload(env, card, limit):
    lines = env['loyalty.history'].sudo().search(
        [('card_id', '=', card.id)], limit=limit, order='points_changed_date desc, id desc')
    items = []
    for line in lines:
        delta = (line.issued or 0.0) - (line.used or 0.0)
        items.append({
            'id': line.id,
            'description': line.description or '',
            'amount': delta,
            'type': 'topup' if delta >= 0 else 'usage',
            'date': line.points_changed_date.strftime('%Y-%m-%d %H:%M:%S') if line.points_changed_date else '',
            'orderModel': line.order_model or '',
            'orderId': line.order_id or None,
        })
    return items


def _topup_payload(env, topup):
    partner = topup.partner_id
    return {
        'id': topup.id,
        'partnerId': partner.id,
        'partnerName': partner.name or '',
        'koloniCode': topup.x_koloni_code or '',
        'amount': topup.amount,
        'note': topup.note or '',
        'state': topup.state,
        'rejectReason': topup.reject_reason or '',
        'processedBy': topup.approved_by.name if topup.approved_by else '',
        'processedAt': topup.approved_at.strftime('%Y-%m-%d %H:%M:%S') if topup.approved_at else '',
        'cardId': topup.card_id.id if topup.card_id else None,
        'createdAt': topup.create_date.strftime('%Y-%m-%d %H:%M:%S') if topup.create_date else '',
    }


class NamlahWallet(http.Controller):

    @namlah_route('/api/wallet', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def wallet(self):
        actor, err = _actor()
        if err:
            return err
        env = service_env()
        return json_ok({'wallet': _wallet_payload(env, actor), 'canApprove': _can_approve(actor)})

    @namlah_route('/api/wallet/history', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def history(self, limit=50, **_kw):
        actor, err = _actor()
        if err:
            return err
        try:
            limit = max(1, min(int(limit), 200))
        except (TypeError, ValueError):
            limit = 50
        env = service_env()
        card = _ensure_card(env, actor)
        return json_ok({'history': _history_payload(env, card, limit)})

    @namlah_route('/api/wallet/topup', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def topup(self):
        actor, err = _actor()
        if err:
            return err
        body = read_json_body()
        try:
            amount = float(body.get('amount') or 0)
        except (TypeError, ValueError):
            return json_error(400, 'amount harus angka.')
        if amount < 10_000:
            return json_error(400, 'Nominal top-up minimal Rp 10.000.')
        if amount > 100_000_000:
            return json_error(400, 'Nominal top-up maksimal Rp 100.000.000.')
        note = str(body.get('note') or '').strip()[:255]
        env = service_env()
        Topup = env['x_namlah.wallet.topup'].sudo()
        pending = Topup.search([
            ('partner_id', '=', actor['partnerId']),
            ('state', '=', 'pending'),
        ], limit=1)
        if pending:
            return json_error(409, 'Masih ada permintaan top-up yang menunggu persetujuan.',
                              topupId=pending.id)
        partner = env['res.partner'].browse(actor['partnerId']).sudo()
        topup = Topup.create({
            'partner_id': partner.id,
            'user_id': env['res.users'].browse(actor['uid']).id if actor.get('uid') else False,
            'x_koloni_code': actor.get('koloniCode') or '',
            'amount': amount,
            'note': note or False,
        })
        return json_ok({'topup': _topup_payload(env, topup)}, status=201)

    @namlah_route('/api/wallet/topups', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def topups(self, scope='mine', **_kw):
        actor, err = _actor()
        if err:
            return err
        scope = (scope or 'mine').strip().lower()
        env = service_env()
        Topup = env['x_namlah.wallet.topup'].sudo()
        if scope == 'queue':
            if not _can_approve(actor):
                return json_error(403, 'Khusus kasir/agen/Ratu/admin.')
            domain = [('state', '=', 'pending')]
            if not is_admin(actor):
                koloni = actor.get('koloniCode') or ''
                domain += ['|', ('x_koloni_code', '=', koloni), ('x_koloni_code', '=', False)]
            rows = Topup.search(domain, limit=100, order='id asc')
        else:
            rows = Topup.search([('partner_id', '=', actor['partnerId'])],
                                limit=20, order='id desc')
        return json_ok({'items': [_topup_payload(env, t) for t in rows], 'scope': scope})

    def _scoped_topup(self, actor, topup_id):
        env = service_env()
        topup = env['x_namlah.wallet.topup'].sudo().search([('id', '=', int(topup_id))], limit=1)
        if not topup:
            return None, json_error(404, 'Permintaan top-up tidak ditemukan.')
        if not is_admin(actor):
            koloni = actor.get('koloniCode') or ''
            if (topup.x_koloni_code or '') not in (koloni, ''):
                return None, json_error(403, 'Permintaan top-up koloni lain.')
        return topup, None

    @namlah_route('/api/wallet/topups/<int:topup_id>/approve', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def approve_topup(self, topup_id):
        actor, err = _actor()
        if err:
            return err
        if not _can_approve(actor):
            return json_error(403, 'Khusus kasir/agen/Ratu/admin.')
        topup, err = self._scoped_topup(actor, topup_id)
        if err:
            return err
        if topup.state == 'approved':
            return json_ok({'topup': _topup_payload(service_env(), topup), 'idempotent': True})
        if topup.state != 'pending':
            return json_error(409, 'Permintaan sudah diproses.')
        topup.action_approve()
        return json_ok({'topup': _topup_payload(service_env(), topup)})

    @namlah_route('/api/wallet/topups/<int:topup_id>/reject', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def reject_topup(self, topup_id):
        actor, err = _actor()
        if err:
            return err
        if not _can_approve(actor):
            return json_error(403, 'Khusus kasir/agen/Ratu/admin.')
        topup, err = self._scoped_topup(actor, topup_id)
        if err:
            return err
        if topup.state == 'rejected':
            return json_ok({'topup': _topup_payload(service_env(), topup), 'idempotent': True})
        if topup.state != 'pending':
            return json_error(409, 'Permintaan sudah diproses.')
        body = read_json_body()
        reason = str(body.get('reason') or '').strip()[:255]
        topup.action_reject(reason)
        return json_ok({'topup': _topup_payload(service_env(), topup)})
