#!/usr/bin/env python3
"""Tes gateway /scent/console/v1/ tanpa Odoo hidup.

Controller dimuat dengan stub modul `odoo` dan `urllib.request.urlopen`
di-mock, sehingga tidak ada server Odoo maupun upstream yang dibutuhkan.
"""
import importlib.util
import io
import json
import os
import sys
import types
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

_REPO_ROOT = Path(__file__).resolve().parents[2]
_CONTROLLER = (
    _REPO_ROOT / 'namlah-odoo-addons' / 'namlah_web'
    / 'controllers' / 'main.py'
)
_ALLOWED_HOST = 'namlah.lokal.or.id'


class FakeHeaders(dict):
    """Dict dengan `get` case-insensitive seperti header Werkzeug."""

    def get(self, key, default=None):
        lowered = str(key).lower()
        for name, value in self.items():
            if str(name).lower() == lowered:
                return value
        return default


class FakeResponse:
    def __init__(self, body=b'', status=200,
                 content_type='application/json; charset=utf-8'):
        self.body = body if isinstance(body, bytes) else str(body).encode('utf-8')
        self.status = status
        self.headers = {}
        self.content_type = content_type

    @property
    def response(self):
        return self.body

    def json(self):
        return json.loads(self.body.decode('utf-8'))


class FakeHTTPRequest:
    def __init__(self, host=_ALLOWED_HOST, path='/', method='GET', query='',
                 data=b'', headers=None):
        self.host = host
        self.path = path
        self.method = method
        self.query_string = query.encode('utf-8') if isinstance(query, str) else query
        self._data = data
        self.headers = FakeHeaders(headers or {})

    def get_data(self, cache=True, parse_form_data=False):
        return self._data


class FakeRequest:
    def __init__(self, httprequest):
        self.httprequest = httprequest

    def not_found(self):
        return FakeResponse(b'Not Found', status=404, content_type='text/plain')


class FakeUpstreamResponse:
    def __init__(self, payload=None, status=200, raw=None, headers=None):
        if raw is None:
            raw = json.dumps(payload if payload is not None else {}).encode('utf-8')
        self._raw = raw if isinstance(raw, bytes) else raw.encode('utf-8')
        self.status = status
        self.headers = FakeHeaders(headers or {})

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def _http_error(url, status, payload):
    return urllib.error.HTTPError(
        url, status, 'Upstream error',
        FakeHeaders({'Content-Type': 'application/json; charset=utf-8'}),
        io.BytesIO(json.dumps(payload).encode('utf-8')),
    )


def _load_controller():
    previous = {
        name: sys.modules.get(name) for name in ('odoo', 'odoo.http')
    }
    odoo = types.ModuleType('odoo')
    http_module = types.ModuleType('odoo.http')

    class Controller:
        pass

    def route(*args, **kwargs):
        return lambda handler: handler

    http_module.Controller = Controller
    http_module.route = route
    http_module.request = FakeRequest(FakeHTTPRequest())
    http_module.Response = FakeResponse
    odoo.http = http_module
    sys.modules['odoo'] = odoo
    sys.modules['odoo.http'] = http_module

    spec = importlib.util.spec_from_file_location(
        'namlah_web_scent_console_under_test', _CONTROLLER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, previous


class ScentConsoleGatewayTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.main, cls._previous_modules = _load_controller()

    @classmethod
    def tearDownClass(cls):
        for name, module in cls._previous_modules.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    def setUp(self):
        env = patch.dict(os.environ, {
            'SCENT_CONSOLE_LOKAL_UPSTREAM': 'http://127.0.0.1:8089',
            'SCENT_CONSOLE_ALKAFF_UPSTREAM': 'http://127.0.0.1:8088',
        }, clear=False)
        env.start()
        self.addCleanup(env.stop)

        self.calls = []
        self.responses = []

        def fake_urlopen(req, timeout=None):
            self.calls.append({
                'url': req.full_url,
                'method': req.get_method(),
                'data': req.data,
                'headers': dict(req.headers),
            })
            response = self.responses.pop(0) if self.responses else FakeUpstreamResponse()
            if isinstance(response, Exception):
                raise response
            return response

        urlopen_patch = patch.object(
            self.main.urllib.request, 'urlopen', side_effect=fake_urlopen)
        urlopen_patch.start()
        self.addCleanup(urlopen_patch.stop)

    def _queue(self, *responses):
        self.responses.extend(responses)

    def _call(self, handler_name, method='GET', path='/', query='', body=None,
              host=_ALLOWED_HOST, kwargs=None):
        data = b''
        if body is not None:
            data = body if isinstance(body, bytes) else json.dumps(body).encode('utf-8')
        headers = {'Host': host}
        if data:
            headers['Content-Length'] = str(len(data))
        httprequest = FakeHTTPRequest(
            host=host, path=path, method=method, query=query,
            data=data, headers=headers,
        )
        self.main.request = FakeRequest(httprequest)
        handler = getattr(self.main.NamlahWebController(), handler_name)
        response = handler(**(kwargs or {}))
        try:
            payload = json.loads(response.body.decode('utf-8'))
        except (UnicodeDecodeError, ValueError):
            payload = None
        return response, payload

    @staticmethod
    def _body(call):
        return json.loads(call['data'].decode('utf-8')) if call['data'] else None

    @staticmethod
    def _query(call):
        return parse_qs(urlsplit(call['url']).query)

    # -------------------------------------------------------------- tests

    def test_targets_and_host_gate(self):
        response, payload = self._call('scent_targets')
        self.assertEqual(response.status, 200)
        self.assertTrue(payload['ok'])
        self.assertEqual([item['id'] for item in payload['targets']],
                         ['lokal', 'alkaff'])
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')

        response, _ = self._call('scent_targets', host='evil.example')
        self.assertEqual(response.status, 404)
        self.assertEqual(self.calls, [])

    def test_invalid_target_and_channel(self):
        response, payload = self._call(
            'scent_capabilities', query='target=bogus')
        self.assertEqual(payload['error']['code'], 'INVALID_TARGET')
        self.assertEqual(payload['target'], 'bogus')

        response, payload = self._call(
            'scent_control', query='target=lokal&channel=bad%2Fchannel')
        self.assertEqual(response.status, 400)
        self.assertEqual(payload['error']['code'], 'INVALID_CHANNEL')

        response, payload = self._call(
            'scent_live_events', method='POST', query='target=lokal')
        self.assertEqual(response.status, 405)
        self.assertEqual(payload['error']['code'], 'METHOD_NOT_ALLOWED')
        self.assertEqual(payload['target'], 'lokal')

    def test_control_get_mapping_lokal_vs_alkaff(self):
        self._queue(
            FakeUpstreamResponse({'ok': True, 'commands': [], 'cursor': 0}),
            FakeUpstreamResponse({'ok': True, 'commands': [], 'cursor': -1}),
        )
        _, lokal = self._call(
            'scent_control',
            query='target=lokal&channel=live&since=0&limit=5')
        self.assertTrue(lokal['ok'])
        self.assertEqual(lokal['target'], 'lokal')
        self.assertEqual(self.calls[0]['url'],
                         'http://127.0.0.1:8089/control?channel=live&since=0&limit=5')

        _, alkaff = self._call('scent_control', query='target=alkaff')
        self.assertEqual(alkaff['target'], 'alkaff')
        self.assertEqual(self.calls[1]['url'],
                         'http://127.0.0.1:8088/alkaff/control'
                         '?channel=live&since=-1&limit=40')
        self.assertEqual(self.calls[0]['method'], 'GET')
        self.assertEqual(self.calls[1]['method'], 'GET')

    def test_control_post_mapping_lokal_vs_alkaff(self):
        self._queue(
            FakeUpstreamResponse({'ok': True, 'command': {'id': 12}}),
            FakeUpstreamResponse({'ok': True, 'channel': 'live', 'head': 7}),
        )
        body = {
            'source': 'namlah-scent-console',
            'command': 'scene',
            'payload': {'scene': 'racks'},
        }
        _, lokal = self._call(
            'scent_control', method='POST',
            query='target=lokal&channel=live', body=body)
        self.assertEqual(lokal['command']['id'], 12)
        self.assertEqual(self.calls[0]['url'], 'http://127.0.0.1:8089/control')
        self.assertEqual(self._body(self.calls[0]), {
            'channel': 'live', 'source': 'namlah-scent-console',
            'command': 'scene', 'payload': {'scene': 'racks'},
        })

        _, alkaff = self._call(
            'scent_control', method='POST',
            query='target=alkaff&channel=live', body=body)
        self.assertEqual(alkaff['command']['id'], 7)
        self.assertEqual(self.calls[1]['url'],
                         'http://127.0.0.1:8088/alkaff/control')
        self.assertEqual(self._body(self.calls[1])['command'], 'scene')

    def test_capabilities_alkaff_fallback_uses_python_upstream(self):
        self._queue(RuntimeError('upstream mati'))
        _, payload = self._call('scent_capabilities', query='target=alkaff')
        self.assertEqual(self.calls[0]['url'],
                         'http://127.0.0.1:8088/alkaff/api/capabilities')
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['contract']['state'], 'flat')
        self.assertEqual(payload['contract']['cursorStart'], -1)
        for feature in ('giftQueue', 'liveEvents', 'avatarProxy', 'liveConnector'):
            self.assertFalse(payload['features'][feature])
        self.assertIn('previewBottle', payload['commands'])
        self.assertIn('engagement', payload['commands'])
        self.assertFalse(payload['upstream']['ok'])
        self.assertIn('upstream mati', payload['upstream']['error'])

    def test_lokal_only_endpoints_return_supported_false(self):
        cases = (
            ('scent_gift_queue', 'GET', '', None),
            ('scent_live_events', 'GET', '', None),
            ('scent_health', 'GET', '', None),
            ('scent_gift_serve', 'POST', '', {'id': '1'}),
        )
        for handler, method, query, body in cases:
            with self.subTest(handler=handler):
                response, payload = self._call(
                    handler, method=method, query='target=alkaff' + query,
                    body=body)
                self.assertEqual(response.status, 200)
                self.assertTrue(payload['ok'])
                self.assertFalse(payload['supported'])
                self.assertEqual(payload['target'], 'alkaff')
                self.assertEqual(payload['reason'], 'brand.liveQueue=false')
        self.assertEqual(self.calls, [])

    def test_batch_results_and_partial_failure(self):
        self._queue(
            FakeUpstreamResponse({'ok': True, 'command': {'id': 13}}),
            _http_error('http://127.0.0.1:8089/control', 400,
                        {'error': 'perintah ditolak'}),
            FakeUpstreamResponse({'ok': True, 'command': {'id': 15}}),
        )
        body = {
            'channel': 'live',
            'source': 'namlah-scent-console',
            'commands': [
                {'command': 'reset', 'payload': {}},
                {'command': 'scene', 'payload': {'scene': 'racks'}},
                {'command': 'cameraZoomOut', 'payload': {}},
            ],
        }
        _, payload = self._call(
            'scent_control_batch', method='POST',
            query='target=lokal&channel=live', body=body)
        self.assertTrue(payload['ok'])
        self.assertEqual(len(self.calls), 3)
        results = payload['results']
        self.assertEqual([item['index'] for item in results], [0, 1, 2])
        self.assertTrue(results[0]['ok'])
        self.assertEqual(results[0]['id'], 13)
        self.assertFalse(results[1]['ok'])
        self.assertEqual(results[1]['command'], 'scene')
        self.assertTrue(results[2]['ok'])
        self.assertEqual(payload['cursor'], 15)

        self.calls.clear()
        body['commands'] = [{'command': 'reset', 'payload': {}}] * 21
        response, payload = self._call(
            'scent_control_batch', method='POST',
            query='target=lokal&channel=live', body=body)
        self.assertEqual(response.status, 413)
        self.assertEqual(payload['error']['code'], 'INVALID_BODY')
        self.assertEqual(self.calls, [])

    def test_state_conversion_nested_vs_flat(self):
        self._queue(
            FakeUpstreamResponse({'ok': True}),
            FakeUpstreamResponse({
                'ok': True, 'channel': 'live',
                'state': {'scene': 'mix', 'bottleShape': 7},
            }),
        )
        _, lokal = self._call(
            'scent_state', method='POST', query='target=lokal&channel=live',
            body={'state': {'scene': 'racks', 'extra': 'nested'}})
        self.assertEqual(lokal['contract'], 'nested')
        self.assertEqual(self._body(self.calls[0]), {
            'channel': 'live',
            'state': {'scene': 'racks', 'extra': 'nested'},
        })

        _, alkaff = self._call(
            'scent_state', method='POST', query='target=alkaff&channel=live',
            body={'state': {
                'scene': 'mix', 'bottleShape': 7, 'giftQueue': [],
                'tidakDiizinkan': 'buang',
            }})
        flat = self._body(self.calls[1])
        self.assertEqual(alkaff['contract'], 'flat')
        self.assertEqual(flat['channel'], 'live')
        self.assertEqual(flat['scene'], 'mix')
        self.assertEqual(flat['bottleShape'], 7)
        self.assertEqual(flat['giftQueue'], [])
        self.assertNotIn('tidakDiizinkan', flat)
        self.assertNotIn('state', flat)
        self.assertEqual(alkaff['state']['bottleShape'], 7)

    def test_preset_apply_uses_batch(self):
        self._queue(
            FakeUpstreamResponse({'ok': True, 'command': {'id': 21}}),
            FakeUpstreamResponse({'ok': True, 'command': {'id': 22}}),
            FakeUpstreamResponse({'ok': True, 'command': {'id': 23}}),
        )
        _, payload = self._call(
            'scent_preset_apply', method='POST',
            query='target=alkaff&channel=live',
            kwargs={'preset_id': 'showcase-12'})
        self.assertEqual(payload['preset'], 'showcase-12')
        self.assertEqual([item['command'] for item in payload['results']],
                         ['reset', 'previewBottle', 'cameraZoomOut'])
        self.assertTrue(all(item['ok'] for item in payload['results']))
        self.assertEqual(payload['cursor'], 23)
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(self._body(self.calls[1])['payload'], {'number': 12})
        self.assertTrue(all('/alkaff/control' in call['url']
                            for call in self.calls))

        _, listing = self._call('scent_presets')
        self.assertEqual([item['id'] for item in listing['presets']], [
            'obs-vertical', 'showcase-12', 'quote-mode', 'clean-start',
        ])

        _, unknown = self._call(
            'scent_preset_apply', method='POST',
            query='target=lokal', kwargs={'preset_id': 'unknown'})
        self.assertEqual(unknown['error']['code'], 'UNSUPPORTED')

    def test_live_status_maps_lokal(self):
        self._queue(FakeUpstreamResponse({
            'ok': True,
            'live': {
                'enabled': True, 'connected': True, 'username': 'akun_live',
            },
            'supported': True,
        }))
        response, payload = self._call(
            'scent_live_status', query='target=lokal&channel=live')
        self.assertEqual(response.status, 200)
        self.assertTrue(payload['ok'])
        self.assertTrue(payload['supported'])
        self.assertEqual(payload['target'], 'lokal')
        self.assertEqual(payload['channel'], 'live')
        self.assertEqual(payload['live']['username'], 'akun_live')
        self.assertEqual(
            self.calls[0]['url'],
            'http://127.0.0.1:8089/api/live/status?channel=live',
        )
        self.assertEqual(self.calls[0]['method'], 'GET')
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')

    def test_live_start_forwards_sign_api_key_but_never_returns_it(self):
        self._queue(FakeUpstreamResponse({
            'ok': True,
            'live': {'enabled': True, 'connected': False, 'username': 'akun_live'},
            'message': 'Menghubungkan',
            'signApiKey': 'rahasia-123',
            'debug': {'signApiKey': 'rahasia-123'},
        }))
        response, payload = self._call(
            'scent_live_start', method='POST',
            query='target=lokal&channel=live',
            body={'username': '@akun_live', 'signApiKey': 'rahasia-123'},
        )
        self.assertEqual(response.status, 200)
        self.assertEqual(self.calls[0]['url'],
                         'http://127.0.0.1:8089/api/live/start')
        self.assertEqual(self.calls[0]['method'], 'POST')
        self.assertEqual(self._body(self.calls[0]), {
            'channel': 'live',
            'username': 'akun_live',
            'signApiKey': 'rahasia-123',
        })
        self.assertEqual(payload['live']['username'], 'akun_live')
        self.assertNotIn('signApiKey', payload)
        self.assertNotIn('signApiKey', payload['debug'])
        self.assertNotIn('rahasia-123', response.body.decode('utf-8'))

    def test_live_start_rejects_invalid_username(self):
        bodies = (
            {'username': 'bad/name'},
            {'username': 'a' * 33},
            {'username': 123},
            {'username': ''},
            {},
        )
        for body in bodies:
            with self.subTest(body=body):
                response, payload = self._call(
                    'scent_live_start', method='POST',
                    query='target=lokal', body=body)
                self.assertEqual(response.status, 400)
                self.assertEqual(payload['error']['code'], 'INVALID_BODY')
        self.assertEqual(self.calls, [])

    def test_live_stop_maps_lokal(self):
        self._queue(FakeUpstreamResponse({
            'ok': True,
            'live': {'enabled': False, 'reason': 'dihentikan'},
            'message': 'Connector dihentikan',
        }))
        response, payload = self._call(
            'scent_live_stop', method='POST',
            query='target=lokal&channel=live', body={})
        self.assertEqual(response.status, 200)
        self.assertEqual(payload['live']['enabled'], False)
        self.assertEqual(payload['target'], 'lokal')
        self.assertEqual(self.calls[0]['url'],
                         'http://127.0.0.1:8089/api/live/stop')
        self.assertEqual(self.calls[0]['method'], 'POST')
        self.assertEqual(self._body(self.calls[0]), {})

    def test_live_and_coin_drive_alkaff_unsupported_without_proxy(self):
        cases = (
            ('scent_live_status', 'GET', None),
            ('scent_live_start', 'POST', {
                'username': 'viewer', 'signApiKey': 'rahasia-123',
            }),
            ('scent_live_stop', 'POST', {}),
            ('scent_coin_drive_state', 'GET', None),
            ('scent_coin_drive_prompt', 'POST', {'kind': 'welcome'}),
        )
        for handler, method, body in cases:
            with self.subTest(handler=handler):
                response, payload = self._call(
                    handler, method=method,
                    query='target=alkaff&channel=live', body=body)
                self.assertEqual(response.status, 200)
                self.assertTrue(payload['ok'])
                self.assertFalse(payload['supported'])
                self.assertEqual(payload['target'], 'alkaff')
                self.assertEqual(payload['reason'], 'brand.liveQueue=false')
                self.assertEqual(payload['channel'], 'live')
                self.assertNotIn('rahasia-123', response.body.decode('utf-8'))
        self.assertEqual(self.calls, [])

    def test_coin_drive_state_and_prompt_mapping(self):
        self._queue(
            FakeUpstreamResponse({
                'ok': True,
                'channel': 'live',
                'goal': 50,
                'progress': 18,
                'leaderboard': [],
                'newViewers': 2,
                'prompt': {},
                'updatedAt': 1,
            }),
            FakeUpstreamResponse({
                'ok': True,
                'command': 'welcome',
                'prompt': 'Halo @viewer_baru! Kirim koin untuk isi rak.',
                'allowed': True,
            }),
        )
        response, state = self._call(
            'scent_coin_drive_state', query='target=lokal&channel=live')
        self.assertEqual(response.status, 200)
        self.assertEqual(state['goal'], 50)
        self.assertEqual(state['progress'], 18)
        self.assertEqual(state['target'], 'lokal')
        self.assertEqual(
            self.calls[0]['url'],
            'http://127.0.0.1:8089/api/coin-drive/state?channel=live',
        )

        response, prompt = self._call(
            'scent_coin_drive_prompt', method='POST',
            query='target=lokal&channel=live',
            body={
                'username': '@viewer_baru',
                'kind': 'welcome',
                'ignored': 'buang',
            },
        )
        self.assertEqual(response.status, 200)
        self.assertEqual(
            self.calls[1]['url'],
            'http://127.0.0.1:8089/api/coin-drive/prompt',
        )
        self.assertEqual(self._body(self.calls[1]), {
            'channel': 'live',
            'username': 'viewer_baru',
            'kind': 'welcome',
        })
        self.assertEqual(prompt['command'], 'welcome')
        self.assertIn('Halo @viewer_baru', prompt['prompt'])

        response, payload = self._call(
            'scent_coin_drive_prompt', method='POST',
            query='target=lokal', body={'kind': 'bogus'})
        self.assertEqual(response.status, 400)
        self.assertEqual(payload['error']['code'], 'INVALID_BODY')
        self.assertEqual(len(self.calls), 2)

    def test_body_size_limit_and_theater_url(self):
        oversized = b'{"command":"reset","payload":{"x":"' + (b'a' * (256 * 1024)) + b'"}}'
        response, payload = self._call(
            'scent_control', method='POST', query='target=lokal',
            body=oversized)
        self.assertEqual(response.status, 413)
        self.assertEqual(payload['error']['code'], 'INVALID_BODY')
        self.assertEqual(self.calls, [])

        response, payload = self._call('scent_theater_url', query=(
            'target=alkaff&channel=live&orientation=horizontal&quality=high'))
        self.assertEqual(response.status, 200)
        self.assertEqual(
            payload['theaterUrl'],
            'https://alkaff.lokal.or.id/?brand=alkaff&channel=live'
            '&orientation=horizontal&quality=high',
        )


if __name__ == '__main__':
    unittest.main(verbosity=2)
