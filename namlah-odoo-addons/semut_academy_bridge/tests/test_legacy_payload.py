"""Regresi payload lama, audiens token, dan idempotensi sync jembatan akademi."""
import base64
import hashlib
import hmac
import json
import time
from unittest.mock import patch

from odoo.addons.namlah_api.controllers import _decorators as decorators
from odoo.tests import TransactionCase, tagged

from ..controllers import main as bridge


class _FakeResponse(dict):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.headers = {}


class _FakeHTTPRequest:
    def __init__(self, body, remote_addr='203.0.113.10'):
        self.remote_addr = remote_addr
        self.headers = {}
        self.args = {}
        self._raw = json.dumps(body).encode('utf-8')

    def get_data(self, cache=True):
        return self._raw


class _FakeRequest:
    def __init__(self, body):
        self.httprequest = _FakeHTTPRequest(body)


def _json_ok(data, status=200, headers=None):
    return _FakeResponse(dict(data, ok=True, _status=status))


def _json_error(status, error, **extra):
    return _FakeResponse(dict(ok=False, error=error, _status=status, **extra))


@tagged('post_install', '-at_install')
class TestLegacyPayload(TransactionCase):

    def setUp(self):
        super().setUp()
        self.controller = bridge.SemutAcademyBridge()
        self.user = self.env.user
        self.env['ir.config_parameter'].sudo().set_str(
            bridge.TOKEN_SECRET_KEY, 'rahasia-uji-token-jangan-dipakai-produksi',
        )

    def _call(self, method, body, origin=''):
        fake_request = _FakeRequest(body)
        if origin:
            fake_request.httprequest.headers['Origin'] = origin
        with patch.object(bridge, 'service_env', return_value=self.env), \
                patch.object(bridge, 'request', fake_request), \
                patch.object(bridge, 'read_json_body', return_value=body), \
                patch.object(bridge, 'json_ok', side_effect=_json_ok), \
                patch.object(bridge, 'json_error', side_effect=_json_error), \
                patch.object(decorators, '_csrf_guard', return_value=None):
            endpoint = getattr(self.controller, method)
            # Odoo 20 membungkus route http dengan Response.load(result).
            # Tes memanggil endpoint aslinya supaya envelope dict bisa
            # diperiksa langsung, tanpa mengubah perilaku HTTP produksi.
            original = getattr(endpoint, '__func__', endpoint)
            original = getattr(original, 'original_endpoint', original)
            return original(self.controller)

    def _token(self, audience=None):
        with patch.object(bridge, 'service_env', return_value=self.env):
            return bridge._make_token(self.user.id, audience=audience)

    def _read(self, token, expected_aud=None):
        with patch.object(bridge, 'service_env', return_value=self.env):
            return bridge._read_token(token, expected_aud)

    def _synced_data(self):
        raw = self.env['ir.config_parameter'].sudo().get_str(
            bridge.SYNCED_KEY.format(self.user.id), '{}',
        )
        return json.loads(raw or '{}')

    def _academy_tracking(self):
        return self.env['gamification.karma.tracking'].sudo().search([
            ('user_id', '=', self.user.id),
            ('reason', 'like', 'Semut Academy:%'),
        ])

    def test_token_legacy_diterima_token_baru_bertanda_audiens(self):
        legacy = self._token()
        self.assertEqual(self._read(legacy), self.user.id)
        self.assertEqual(self._read(legacy, 'akademi'), self.user.id)
        self.assertEqual(self._read(legacy, 'semut'), self.user.id)

        baru = self._token(audience='semut')
        self.assertNotEqual(baru, legacy)
        self.assertEqual(self._read(baru), self.user.id)
        self.assertEqual(self._read(baru, 'semut'), self.user.id)

        expired_payload = f'{self.user.id}:{int(time.time()) - 60}'
        secret = 'rahasia-uji-token-jangan-dipakai-produksi'
        sig = hmac.new(secret.encode(), expired_payload.encode(), hashlib.sha256).hexdigest()
        expired = base64.urlsafe_b64encode(expired_payload.encode()).decode().rstrip('=') + '.' + sig
        self.assertIsNone(self._read(expired))

    def test_audiens_salah_dan_tamper_ditolak(self):
        token = self._token(audience='akademi')
        self.assertIsNone(self._read(token, 'semut'))
        self.assertIsNone(self._read(token[:-1] + ('0' if token[-1] != '0' else '1'), 'akademi'))
        self.assertIsNone(self._read('bukan.token'))

    def test_sync_memvalidasi_audiens_token(self):
        token = self._token(audience='akademi')
        events = [{'kind': 'lesson', 'id': 'A1', 'xp': 5}]
        ditolak = self._call('sync', {'token': token, 'events': events})
        self.assertEqual(ditolak['_status'], 401)

        diterima = self._call('sync', {
            'token': token, 'client': 'akademi', 'events': events,
        })
        self.assertEqual(diterima['_status'], 200)
        self.assertEqual(diterima['karmaAwarded'], 5)

        lewat_origin = self._call('sync', {
            'token': token,
            'events': [{'kind': 'lesson', 'id': 'A3', 'xp': 5}],
        }, origin='https://akademi.lokal.or.id')
        self.assertEqual(lewat_origin['_status'], 200)

        token_legacy = self._token()
        self.assertEqual(
            self._call('sync', {'token': token_legacy, 'events': [
                {'kind': 'lesson', 'id': 'A2', 'xp': 5},
            ]})['_status'],
            200,
        )

    def test_duplikat_kind_id_tiga_kali_dihitung_satu(self):
        token = self._token(audience='semut')
        events = [
            {'kind': 'lesson', 'id': 'L1', 'xp': 10, 'totalXp': 900},
            {'kind': 'lesson', 'id': 'L1', 'xp': 50, 'totalXp': 5000},
            {'kind': 'lesson', 'id': 'L1', 'xp': 500, 'totalXp': 90000},
        ]
        response = self._call('sync', {'token': token, 'events': events, 'totalXp': 99999})

        self.assertEqual(response['_status'], 200)
        self.assertEqual(set(response), {'ok', 'karmaAwarded', 'badgesGranted', 'totalKarma', '_status'})
        self.assertEqual(response['karmaAwarded'], 10)
        self.assertEqual(response['badgesGranted'], [])
        self.assertEqual(len(self._academy_tracking()), 1)
        data = self._synced_data()
        self.assertEqual(data['keys'].count('lesson:L1'), 1)
        self.assertIn('L1', data['lessons'])

        ulang = self._call('sync', {'token': token, 'events': events})
        self.assertEqual(ulang['karmaAwarded'], 0)
        self.assertEqual(len(self._academy_tracking()), 1)

    def test_xp_non_numerik_tidak_menimbulkan_gagal(self):
        token = self._token(audience='semut')
        events = [
            {'kind': 'lesson', 'id': 'X1', 'xp': 'bukan-angka'},
            {'kind': 'song', 'id': 'S1', 'xp': {'nilai': 1}},
        ]
        response = self._call('sync', {'token': token, 'events': events})
        self.assertEqual(response['_status'], 200)
        self.assertEqual(response['karmaAwarded'], 0)
        self.assertEqual(len(self._academy_tracking()), 0)

    def test_badge_gagal_tidak_ditandai_selesai_dan_bisa_retry(self):
        token = self._token(audience='semut')
        body = {'token': token, 'events': [{'kind': 'badge', 'id': 'first'}]}
        with patch.object(bridge, '_badge_create', side_effect=Exception('badge gagal')):
            response = self._call('sync', body)
        self.assertEqual(response['badgesGranted'], [])
        data = self._synced_data()
        self.assertNotIn('first', data['badges'])
        self.assertNotIn('badge:first', data['keys'])

        retry = self._call('sync', body)
        self.assertEqual(len(retry['badgesGranted']), 1)
        data = self._synced_data()
        self.assertIn('first', data['badges'])
        self.assertIn('badge:first', data['keys'])

    def test_total_karma_adalah_nilai_final_setelah_tracking(self):
        tracking = self.env['gamification.karma.tracking'].sudo()
        tracking.create({
            'user_id': self.user.id,
            'old_value': 0,
            'new_value': 100,
            'reason': 'Seed uji karma awal',
            'origin_ref': f'res.users,{self.user.id}',
        })
        self.user.invalidate_recordset(['karma'])
        self.assertEqual(int(self.user.karma), 100)

        token = self._token(audience='akademi')
        response = self._call('sync', {
            'token': token,
            'client': 'akademi',
            'events': [
                {'kind': 'lesson', 'id': 'T1', 'xp': 20},
                {'kind': 'quiz_answered', 'id': 'Q1', 'correct': True, 'first_try': True},
            ],
            'totalXp': 9999,
        })
        # +20 lesson dan +20 quiz_answered (benar, first-try) sesuai kontrak.
        self.assertEqual(response['karmaAwarded'], 40)
        self.assertEqual(response['totalKarma'], 140)
        self.assertEqual(int(self.user.karma), 140)
        self.assertEqual(len(self._academy_tracking()), 2)

    def test_login_terkena_rate_limit_dan_menghasilkan_audiens(self):
        with patch.object(bridge, 'rate_check', return_value=False):
            blocked = self._call('login', {'login': '08123456789', 'pin': '1234'})
        self.assertEqual(blocked['_status'], 429)
        self.assertEqual(blocked.headers['Retry-After'], '900')

        # login() mencari res.users.login dalam bentuk ter-normalisasi (62…).
        # Buat pengguna uji khusus agar jalur pencarian nyata diuji, bukan mock.
        partner = self.env['res.partner'].create({'name': 'Akademi Login Uji'})
        user = self.env['res.users'].sudo().create({
            'name': 'Akademi Login Uji',
            'login': '628123456789',
            'partner_id': partner.id,
        })
        self.assertTrue(self.env['res.users'].sudo().search([
            ('login', '=', '628123456789'),
        ]))
        with patch.object(bridge, 'rate_check', return_value=True), \
                patch.object(bridge, 'verify_pin', return_value=True), \
                patch.object(bridge, 'rate_record') as recorded:
            ok = self._call('login', {
                'login': '08123456789', 'pin': '1234', 'client': 'akademi',
            })
        self.assertEqual(ok['_status'], 200)
        self.assertEqual(ok['uid'], user.id)
        self.assertEqual(self._read(ok['token'], 'akademi'), user.id)
        self.assertIsNone(self._read(ok['token'], 'semut'))
        recorded.assert_not_called()

    def test_profile_menerima_bearer_token(self):
        token = self._token(audience='semut')
        body = {}
        fake_request = _FakeRequest(body)
        fake_request.httprequest.headers['Authorization'] = f'Bearer {token}'
        with patch.object(bridge, 'service_env', return_value=self.env), \
                patch.object(bridge, 'request', fake_request), \
                patch.object(bridge, 'read_json_body', return_value=body), \
                patch.object(bridge, 'json_ok', side_effect=_json_ok), \
                patch.object(bridge, 'json_error', side_effect=_json_error), \
                patch.object(decorators, '_csrf_guard', return_value=None):
            endpoint = self.controller.profile
            original = getattr(endpoint, 'original_endpoint', endpoint)
            response = original(self.controller)
        self.assertEqual(response['_status'], 200)
        self.assertEqual(set(response) - {'_status'}, {'ok', 'uid', 'name', 'karma', 'badges'})
        self.assertEqual(response['uid'], self.user.id)
