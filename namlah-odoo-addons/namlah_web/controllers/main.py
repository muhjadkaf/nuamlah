import copy
import json
import base64
import mimetypes
import os
import pathlib
import re
import urllib.error
import urllib.parse
import urllib.request

from odoo import http
from odoo.http import request, Response

# Root build Flutter web (apps/namlah_app/build/namlah_web). Bisa di-override via env var.
# Default dihitung dari lokasi modul agar tidak bergantung pada path mesin tertentu.
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
ROOT = pathlib.Path(
    os.environ.get('NAMLAH_WEB_ROOT')
    or _REPO_ROOT / 'apps' / 'namlah_app' / 'build' / 'namlah_web'
).resolve()

# Hanya layani pada host ini — host lain mendapat 404.
ALLOWED_HOSTS = frozenset({'namlah.lokal.or.id'})

# serve.py yang sama dengan theater. Konsol di /app mem-proxy endpoint ini
# supaya memakai origin yang sama dengan webapp Namlah.
# Gateway konsol universal: upstream lokal, satu origin (namlah.lokal.or.id).
# Alkaff/scent/retro adalah profile theater, bukan upstream terpisah.
SCENT_CONSOLE_UPSTREAMS = {
    'lokal': {
        'env': 'SCENT_CONSOLE_LOKAL_UPSTREAM',
        'default': 'http://127.0.0.1:8089',
    },
}

_SCENT_CHANNEL_RE = re.compile(r'^[A-Za-z0-9_.-]{1,64}$')
_SCENT_QUOTE_ID_RE = re.compile(r'^[A-Za-z0-9_-]{1,64}$')
_SCENT_USERNAME_RE = re.compile(r'^@?[A-Za-z0-9_.]{1,32}$')
_SCENT_BODY_BYTES = 256 * 1024
_SCENT_BATCH_MAX = 20
_SCENT_TIMEOUT = 15

_SCENT_COMMANDS = (
    'chat', 'keyword', 'scene', 'viewer', 'bottle', 'bottleExit', 'zoom',
    'zoomOut', 'racks', 'cameraZoomIn', 'cameraZoomOut', 'shape',
    'previewBottle', 'fillBottle', 'play', 'reset', 'split', 'clearChat',
    'gift', 'serveGift', 'variant', 'engagement',
    'inject', 'shake', 'dye', 'cap', 'aroma', 'showcase',
    # Theater master plan / custom parfum commands
    'pickBottle', 'openCap', 'closeCap', 'pour', 'mix', 'applySticker',
    'setSceneProp', 'setBackground', 'createCustomProduct',
    'setBottleAsset', 'listClips', 'playClip', 'stopClips', 'setMaterial', 'playSequence',
    'process', 'processStage', 'product',
)
_SCENT_SCENES = (
    'boot', 'scan', 'mix', 'analyze', 'result', 'bottle', 'racks',
    'inject', 'shake',
)
_SCENT_COIN_TIERS = (1, 2, 5, 10, 20)
_SCENT_BOTTLE_FINISHES = ({'id': 'clear', 'label': 'Bening'}, {'id': 'matte', 'label': 'Matte'})
_SCENT_CAP_FINISHES = (
    {'id': 'black', 'label': 'Hitam'},
    {'id': 'silver', 'label': 'Silver'},
    {'id': 'silverRing', 'label': 'Silver + cincin'},
    {'id': 'blackRim', 'label': 'Hitam tekstur + rim'},
)
_SCENT_REAL_BOTTLE_BASE_COUNT = 10
_SCENT_PROMPT_KINDS = frozenset({
    'welcome', 'coinPrompt', 'thankYou', 'goal',
})
_SCENT_QUALITY = ('auto', 'low', 'medium', 'high', 'ultra')
_SCENT_ORIENTATIONS = ('auto', 'vertical', 'horizontal')
_SCENT_LIMITS = {
    'commandsPerChannel': 200,
    'liveEventsPerChannel': 80,
    'giftQueue': 100,
    'avatarBytes': 2000000,
    'bodyBytes': _SCENT_BODY_BYTES,
}

# menyediakan endpoint-nya dengan supported:false, bukan error.
_SCENT_LOKAL_ONLY_FEATURES = (
    'giftQueue', 'liveEvents', 'avatarProxy', 'liveConnector',
)

# Alkaff/scent/retro adalah profile theater, bukan upstream terpisah.
_SCENT_TARGETS = {
    'lokal': {
        'id': 'lokal',
        'label': 'LOKAL A? scent.lokal.or.id',
        'brand': 'lokal',
        'theaterUrl': 'https://scent.lokal.or.id/',
        'defaultChannel': 'live',
        'service': 'lokal-scent-theater',
        'capabilitiesPath': '/api/capabilities',
        'controlPath': '/control',
        'statePath': '/control/state',
        'healthPath': '/api/health',
        'giftQueuePath': '/api/gift-queue',
        'giftServePath': '/api/gift-queue/serve',
        'liveEventsPath': '/api/live-events',
        'liveStatusPath': '/api/live/status',
        'liveStartPath': '/api/live/start',
        'liveStopPath': '/api/live/stop',
        'coinDrivePath': '/api/coin-drive/state',
        'coinPromptPath': '/api/coin-drive/prompt',
        'quotePath': '/api/quote',
        'catalogPath': '/api/recommendations',
        'contract': {
            'state': 'nested',
            'cursorStart': 0,
            'controlPath': '/control',
            'statePath': '/control/state',
        },
    },
    'alkaff': {
        'id': 'alkaff',
        'label': 'ALKAFF (profile theater)',
        'brand': 'alkaff',
        'theaterUrl': 'https://scent.lokal.or.id/?profile=alkaff',
        'defaultChannel': 'live',
        'service': 'lokal-scent-theater',
        'capabilitiesPath': '/api/capabilities',
        'controlPath': '/control',
        'statePath': '/control/state',
        'healthPath': '/api/health',
        'giftQueuePath': '/api/gift-queue',
        'giftServePath': '/api/gift-queue/serve',
        'liveEventsPath': '/api/live-events',
        'liveStatusPath': '/api/live/status',
        'liveStartPath': '/api/live/start',
        'liveStopPath': '/api/live/stop',
        'coinDrivePath': '/api/coin-drive/state',
        'coinPromptPath': '/api/coin-drive/prompt',
        'quotePath': '/api/quote',
        'catalogPath': '/api/recommendations',
        'contract': {
            'state': 'nested',
            'cursorStart': 0,
            'controlPath': '/control',
            'statePath': '/control/state',
        },
    },
}

_SCENT_PRESETS = (
    {
        'id': 'obs-vertical',
        'label': 'OBS vertikal',
        'commands': (
            {'command': 'reset', 'payload': {}},
            {'command': 'scene', 'payload': {'scene': 'racks'}},
            {'command': 'scene', 'payload': {'scene': 'bottle'}},
        ),
    },
    {
        'id': 'showcase-12',
        'label': 'Showcase #12',
        'commands': (
            {'command': 'reset', 'payload': {}},
            {'command': 'previewBottle', 'payload': {'number': 12}},
            {'command': 'cameraZoomOut', 'payload': {}},
        ),
    },
    {
        'id': 'quote-mode',
        'label': 'Mode quotation',
        'commands': (
            {'command': 'scene', 'payload': {'scene': 'result'}},
            {'command': 'variant', 'payload': {'variant': 'EDP'}},
        ),
    },
    {
        'id': 'clean-start',
        'label': 'Mulai bersih',
        'commands': (
            {'command': 'reset', 'payload': {}},
            {'command': 'clearChat', 'payload': {}},
        ),
    },
)
_SCENT_PRESET_MAP = {preset['id']: preset for preset in _SCENT_PRESETS}

_HOP_HEADERS = {
    'connection', 'keep-alive', 'proxy-authenticate', 'proxy-authorization',
    'te', 'trailers', 'transfer-encoding', 'upgrade', 'content-length', 'host',
}

_MIME = {
    '.html': 'text/html; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.mjs': 'application/javascript; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.map': 'application/json; charset=utf-8',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif',
    '.svg': 'image/svg+xml',
    '.ico': 'image/x-icon',
    '.webp': 'image/webp',
    '.woff': 'font/woff',
    '.woff2': 'font/woff2',
    '.ttf': 'font/ttf',
    '.otf': 'font/otf',
    '.wasm': 'application/wasm',
    '.bin': 'application/octet-stream',
    '.txt': 'text/plain; charset=utf-8',
}

# File yang TIDAK boleh di-cache lama: shell aplikasi, entry JS & manifest.
# `flutter build web` menghasilkan main.dart.js dengan konten baru tapi nama sama,
# jadi harus no-store agar pengguna langsung memakai versi terbaru (bukan cache edge/browser).
_NO_STORE = {'index.html', 'manifest.json', 'flutter_bootstrap.js', 'flutter.js', 'main.dart.js', 'version.json'}


def _host_allowed():
    host = (request.httprequest.host or '').split(':', 1)[0].strip().lower()
    return host in ALLOWED_HOSTS


def _json_response(payload, status=200):
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    response = Response(
        body, status=status, content_type='application/json; charset=utf-8'
    )
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


# --------------------------------------------------------------------------
# Helper gateway konsol (semua path upstream berasal dari whitelist statis).
# --------------------------------------------------------------------------

def _scent_error(code, message, target=None, status=400):
    return _json_response({
        'ok': False,
        'error': {'code': code, 'message': message},
        'target': target,
    }, status=status)


def _scent_params():
    raw = request.httprequest.query_string or b''
    if isinstance(raw, bytes):
        raw = raw.decode('utf-8', 'replace')
    return urllib.parse.parse_qs(raw.lstrip('?'), keep_blank_values=True)


def _scent_first(params, key, default=''):
    values = params.get(key)
    if not values:
        return default
    return values[0]


def _scent_target(params):
    raw = _scent_first(params, 'target', 'lokal') or 'lokal'
    if raw not in _SCENT_TARGETS:
        return None, raw
    return raw, None


def _scent_channel(params, target):
    default = _SCENT_TARGETS[target]['defaultChannel']
    channel = _scent_first(params, 'channel', default) or default
    if not _SCENT_CHANNEL_RE.fullmatch(channel):
        return None, channel
    return channel, None


def _scent_int(params, key, default, minimum, maximum, target):
    raw = _scent_first(params, key, str(default))
    try:
        value = int(str(raw))
    except (TypeError, ValueError):
        return None, _scent_error(
            'INVALID_BODY', '%s harus berupa bilangan bulat' % key, target)
    if value < minimum:
        return None, _scent_error('INVALID_BODY', '%s di luar rentang' % key, target)
    return min(value, maximum), None


def _scent_upstream(target):
    setting = SCENT_CONSOLE_UPSTREAMS.get(target) or SCENT_CONSOLE_UPSTREAMS['lokal']
    upstream = (os.environ.get(setting['env']) or setting['default']).rstrip('/')
    parts = urllib.parse.urlsplit(upstream)
    if parts.scheme not in ('http', 'https') or not parts.netloc:
        return None
    return upstream


def _scent_query(items):
    """Query dibangun ulang dari whitelist, bukan diteruskan mentah-mentah."""
    return [(key, str(value)) for key, value in items if value is not None]


def _scent_method(expected, target_id=None):
    actual = (request.httprequest.method or 'GET').upper()
    if actual not in expected:
        return _scent_error(
            'METHOD_NOT_ALLOWED',
            'Method %s tidak diizinkan pada endpoint ini' % actual,
            target_id, status=405,
        )
    return None


def _scent_public_target(target_id):
    info = _SCENT_TARGETS[target_id]
    return {key: info[key] for key in (
        'id', 'label', 'brand', 'theaterUrl', 'defaultChannel'
    )}


def _scent_static_capabilities(target_id):
    info = _SCENT_TARGETS[target_id]
    features = {key: True for key in (
        'chat', 'scene', 'coinTiers', 'bottleShapes', 'bottlePreview', 'racks',
        'zoom', 'quote', 'variant', 'giftQueue', 'liveEvents', 'avatarProxy',
        'liveConnector', 'catalog', 'batch', 'presets',
        'injection', 'shaking', 'dyeing', 'aromaBoard', 'capMechanisms',
        'bottleModels50',
    )}
    return {
        'ok': True,
        'target': target_id,
        'brand': info['brand'],
        'service': info['service'],
        'contract': copy.deepcopy(info['contract']),
        'features': features,
        'commands': list(_SCENT_COMMANDS),
        'scenes': list(_SCENT_SCENES),
        'coinTiers': list(_SCENT_COIN_TIERS),
        'bottleFinishes': [dict(item) for item in _SCENT_BOTTLE_FINISHES],
        'capFinishes': [dict(item) for item in _SCENT_CAP_FINISHES],
        'realBottleBaseCount': _SCENT_REAL_BOTTLE_BASE_COUNT,
        'shapeCount': 100,
        'emptyRackCount': 50,
        'quality': list(_SCENT_QUALITY),
        'orientations': list(_SCENT_ORIENTATIONS),
        'limits': copy.deepcopy(_SCENT_LIMITS),
    }


def _scent_unsupported(target_id, channel=None, **extra):
    payload = {
        'ok': True,
        'supported': False,
        'target': target_id,
        'reason': 'brand.liveQueue=false',
    }
    if channel is not None:
        payload['channel'] = channel
    payload.update(extra)
    return payload


def _scent_with_target(payload, target_id):
    result = dict(payload) if isinstance(payload, dict) else {'data': payload}
    result['ok'] = True
    result['target'] = target_id
    return result


def _scent_upstream_message(payload, fallback='Upstream tidak merespons'):
    error = payload.get('error') if isinstance(payload, dict) else None
    if isinstance(error, dict):
        return str(error.get('message') or fallback)
    if error:
        return str(error)
    return fallback


def _scent_username(value, target_id, required=False):
    """Validasi username TikTok, buang '@' depan sebelum dikirim ke upstream."""
    if value is None and not required:
        return None, None
    if not isinstance(value, str) or not _SCENT_USERNAME_RE.fullmatch(value):
        return None, _scent_error(
            'INVALID_BODY', 'Username TikTok tidak valid', target_id)
    return (value[1:] if value.startswith('@') else value), None


def _scent_sign_api_key(body, target_id):
    if 'signApiKey' not in body or body['signApiKey'] is None:
        return None, None
    key = body['signApiKey']
    if not isinstance(key, str):
        return None, _scent_error(
            'INVALID_BODY', 'signApiKey harus berupa teks', target_id)
    return key, None


def _scent_prompt_kind(body, target_id):
    if 'kind' not in body or body['kind'] is None:
        return None, None
    kind = body['kind']
    if not isinstance(kind, str) or kind not in _SCENT_PROMPT_KINDS:
        return None, _scent_error(
            'INVALID_BODY', 'Kind prompt tidak dikenal', target_id)
    return kind, None


def _scent_redact_text(text, secret=None):
    if not isinstance(text, str):
        return text
    return text.replace(secret, '[redacted]') if secret and secret in text else text


def _scent_sanitize_response(value, secret=None):
    """Hapus signApiKey dari payload sebelum response dikirim ke klien."""
    if isinstance(value, dict):
        return {
            key: _scent_sanitize_response(item, secret)
            for key, item in value.items()
            if str(key).lower() != 'signapikey'
        }
    if isinstance(value, (list, tuple)):
        return [_scent_sanitize_response(item, secret) for item in value]
    return _scent_redact_text(value, secret)


class NamlahWebController(http.Controller):

    @http.route(['/app', '/app/', '/app/<path:path>'], type='http', auth='public', methods=['GET'], sitemap=False)
    def namlah_static(self, path=None, **kwargs):
        if not _host_allowed():
            return request.not_found()

        rel = (path or 'index.html').lstrip('/')
        try:
            target = (ROOT / rel).resolve()
        except (OSError, ValueError):
            return request.not_found()
        if target != ROOT and ROOT not in target.parents:
            return request.not_found()
        if not target.is_file():
            return request.not_found()

        ext = target.suffix.lower()
        content_type = _MIME.get(ext) or mimetypes.guess_type(str(target))[0] or 'application/octet-stream'
        cache = 'no-store' if target.name in _NO_STORE else 'public, max-age=3600'
        try:
            body = target.read_bytes()
        except OSError:
            return request.not_found()

        response = Response(body, status=200, content_type=content_type)
        response.headers['Cache-Control'] = cache
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        return response

    # ------------------------------------------------------------------
    # Proxy dasar. Dipakai oleh jembatan lama dan gateway konsol; helper
    # `_scent_fetch` di bawah memakai as_response=False untuk membaca JSON.
    # ------------------------------------------------------------------
    def _proxy_to(self, path, upstream, method=None, query=None, body=None,
                  forward_headers=False, as_response=True):
        method = method or (request.httprequest.method or 'GET').upper()
        url = upstream.rstrip('/') + path
        if query is None and forward_headers:
            query = request.httprequest.query_string
        if query:
            if isinstance(query, bytes):
                query = query.decode('latin-1')
            elif isinstance(query, (list, tuple)):
                query = urllib.parse.urlencode(query)
            url += '?' + str(query).lstrip('?')

        data = body
        if data is None and forward_headers:
            length = int(request.httprequest.headers.get('Content-Length', 0) or 0)
            data = request.httprequest.get_data(cache=False) if length else None
        if data is not None and not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode('utf-8')

        headers = {'Accept': 'application/json'}
        if data is not None:
            headers['Content-Type'] = 'application/json'
        if forward_headers:
            original_host = request.httprequest.headers.get('Host', '')
            for key, value in request.httprequest.headers.items():
                if key.lower() not in _HOP_HEADERS:
                    headers[key] = value
            headers['Host'] = urllib.parse.urlsplit(upstream).netloc
            headers['X-Forwarded-Proto'] = request.httprequest.headers.get(
                'X-Forwarded-Proto', 'https'
            )
            headers['X-Forwarded-Host'] = original_host
        else:
            headers['Host'] = urllib.parse.urlsplit(upstream).netloc

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        result = {
            'ok': True, 'status': 200, 'data': b'', 'error': None,
            'content_type': 'application/json; charset=utf-8',
        }
        try:
            with urllib.request.urlopen(req, timeout=_SCENT_TIMEOUT) as resp:
                result['data'] = resp.read()
                result['status'] = getattr(resp, 'status', 200)
                result['content_type'] = resp.headers.get(
                    'Content-Type', 'application/json; charset=utf-8'
                )
        except urllib.error.HTTPError as exc:
            result['data'] = exc.read()
            result['status'] = exc.code
            result['content_type'] = exc.headers.get(
                'Content-Type', 'application/json; charset=utf-8'
            )
        except Exception as exc:
            result['ok'] = False
            result['status'] = 502
            result['error'] = str(exc) or 'Upstream tidak tersedia'

        if as_response:
            response = Response(
                result['data'], status=result['status'],
                content_type=result['content_type'],
            )
            response.headers['Cache-Control'] = 'no-store'
            response.headers['X-Content-Type-Options'] = 'nosniff'
            return response
        return result

    def _scent_fetch(self, target_id, path, method='GET', query=None, body=None):
        upstream = _scent_upstream(target_id)
        if not upstream:
            return None, 'Upstream %s tidak dikonfigurasi' % target_id
        result = self._proxy_to(
            path, upstream, method=method, query=query, body=body,
            forward_headers=False, as_response=False,
        )
        if not result['ok']:
            return None, result['error']
        try:
            payload = json.loads(result['data'].decode('utf-8')) if result['data'] else {}
        except (UnicodeDecodeError, ValueError):
            return None, 'Upstream mengembalikan JSON tidak valid'
        if result['status'] >= 400:
            return None, _scent_upstream_message(payload, 'Upstream menolak request')
        if isinstance(payload, dict) and payload.get('ok') is False:
            return None, _scent_upstream_message(payload, 'Upstream gagal')
        return payload, None

    def _scent_body(self, target_id):
        try:
            length = int(request.httprequest.headers.get('Content-Length', 0) or 0)
        except (TypeError, ValueError):
            return None, _scent_error('INVALID_BODY', 'Content-Length tidak valid', target_id)
        if length > _SCENT_BODY_BYTES:
            return None, _scent_error(
                'INVALID_BODY', 'Body melebihi 256 KiB', target_id, 413)
        raw = request.httprequest.get_data(cache=False) or b''
        if not isinstance(raw, bytes):
            raw = str(raw).encode('utf-8')
        if len(raw) > _SCENT_BODY_BYTES:
            return None, _scent_error(
                'INVALID_BODY', 'Body melebihi 256 KiB', target_id, 413)
        try:
            body = json.loads(raw.decode('utf-8')) if raw else {}
        except (UnicodeDecodeError, ValueError):
            return None, _scent_error('INVALID_BODY', 'Body harus JSON valid', target_id)
        if not isinstance(body, dict):
            return None, _scent_error('INVALID_BODY', 'Body harus objek JSON', target_id)
        return body, None

    def _scent_source(self, body):
        source = body.get('source', 'namlah-scent-console')
        return str(source)[:128] or 'namlah-scent-console'

    def _scent_command_body(self, target_id, channel, command, payload, source):
        return {
            'channel': channel,
            'source': source,
            'command': command,
            'payload': payload if isinstance(payload, dict) else {},
        }

    def _scent_send_command(self, target_id, channel, command, payload, source):
        return self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['controlPath'], method='POST',
            body=self._scent_command_body(target_id, channel, command, payload, source),
        )

    def _scent_command_id(self, target_id, payload, command, head=None):
        item = payload.get('command') if isinstance(payload, dict) else None
        if isinstance(item, dict):
            value = item.get('id', item.get('seq'))
            if value is not None:
                return value
        if head is not None:
            return head
        return None

    def _scent_validate_commands(self, commands, target_id):
        if not isinstance(commands, list) or not commands:
            return None, _scent_error(
                'INVALID_BODY', 'commands harus berisi minimal satu perintah', target_id)
        if len(commands) > _SCENT_BATCH_MAX:
            return None, _scent_error(
                'INVALID_BODY', 'Maksimal 20 command per batch', target_id, 413)
        cleaned = []
        for item in commands:
            if not isinstance(item, dict):
                return None, _scent_error('INVALID_BODY', 'Command harus objek', target_id)
            command = item.get('command')
            if not isinstance(command, str) or command not in _SCENT_COMMANDS:
                return None, _scent_error(
                    'INVALID_BODY', 'Command tidak dikenal', target_id)
            payload = item.get('payload', {})
            if payload is None:
                payload = {}
            if not isinstance(payload, dict):
                return None, _scent_error(
                    'INVALID_BODY', 'Payload harus objek', target_id)
            cleaned.append({'command': command, 'payload': payload})
        return cleaned, None

    def _scent_run_batch(self, target_id, channel, commands, source):
        cursor = _SCENT_TARGETS[target_id]['contract']['cursorStart']
        results = []
        for index, item in enumerate(commands):
            payload, error = self._scent_send_command(
                target_id, channel, item['command'], item['payload'], source)
            if error:
                results.append({
                    'index': index,
                    'command': item['command'],
                    'ok': False,
                    'error': error,
                })
                continue
            command_id = self._scent_command_id(
                target_id, payload, item['command'],
                payload.get('head') if isinstance(payload, dict) else None)
            if isinstance(command_id, int) and command_id > cursor:
                cursor = command_id
            results.append({
                'index': index,
                'command': item['command'],
                'ok': True,
                'id': command_id,
            })
        return {
            'ok': True,
            'target': target_id,
            'channel': channel,
            'results': results,
            'cursor': cursor,
        }

    # ------------------------------------------------------------------
    # Endpoint gateway /scent/console/v1/
    # ------------------------------------------------------------------

    @http.route(
        '/scent/console/v1/targets', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_targets(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        error = _scent_method({'GET'})
        if error:
            return error
        return _json_response({
            'ok': True,
            'targets': [_scent_public_target(key) for key in ('lokal', 'alkaff')],
        })

    @http.route(
        '/scent/console/v1/capabilities', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_capabilities(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'GET'}, target_id)
        if error:
            return error

        payload = _scent_static_capabilities(target_id)
        upstream, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['capabilitiesPath'])
        if error:
            payload['upstream'] = {'ok': False, 'error': error}
            return _json_response(payload)

        upstream_features = upstream.get('features') if isinstance(upstream, dict) else None
        if isinstance(upstream_features, dict):
            payload['features'].update(upstream_features)
        health = upstream.get('health') if isinstance(upstream, dict) else None
        payload['upstream'] = {
            'ok': True,
            'health': health if isinstance(health, dict) else {},
        }
        return _json_response(payload)

    @http.route(
        '/scent/console/v1/control', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_control(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id, 400)
        method = (request.httprequest.method or 'GET').upper()

        if method == 'GET':
            start = _SCENT_TARGETS[target_id]['contract']['cursorStart']
            since, error = _scent_int(params, 'since', start, start, 2 ** 31 - 1, target_id)
            if error:
                return error
            limit, error = _scent_int(params, 'limit', 40, 1, 200, target_id)
            if error:
                return error
            payload, error = self._scent_fetch(
                target_id, _SCENT_TARGETS[target_id]['controlPath'],
                query=_scent_query((('channel', channel), ('since', since), ('limit', limit))),
            )
            if error:
                return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
            result = _scent_with_target(payload, target_id)
            result['channel'] = channel
            result.setdefault('commands', [])
            result.setdefault('cursor', since)
            return _json_response(result)

        if method != 'POST':
            return _scent_error('METHOD_NOT_ALLOWED', 'Method tidak diizinkan', target_id, 405)

        body, error = self._scent_body(target_id)
        if error:
            return error
        command = body.get('command')
        if not isinstance(command, str) or command not in _SCENT_COMMANDS:
            return _scent_error('INVALID_BODY', 'Command tidak dikenal', target_id)
        payload, error = self._scent_send_command(
            target_id, channel, command, body.get('payload', {}),
            self._scent_source(body),
        )
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        command_id = self._scent_command_id(
            target_id, payload, command,
            payload.get('head') if isinstance(payload, dict) else None)
        return _json_response({
            'ok': True,
            'target': target_id,
            'channel': channel,
            'command': {'id': command_id} if command_id is not None else {},
        })

    @http.route(
        '/scent/console/v1/control/batch', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_control_batch(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'POST'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id)
        body, error = self._scent_body(target_id)
        if error:
            return error
        commands, error = self._scent_validate_commands(body.get('commands'), target_id)
        if error:
            return error
        return _json_response(
            self._scent_run_batch(target_id, channel, commands, self._scent_source(body)))

    @http.route(
        '/scent/console/v1/state', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_state(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id)
        contract = _SCENT_TARGETS[target_id]['contract']['state']
        method = (request.httprequest.method or 'GET').upper()
        path = _SCENT_TARGETS[target_id]['statePath']

        if method == 'GET':
            payload, error = self._scent_fetch(
                target_id, path, query=_scent_query((('channel', channel),)))
            if error:
                return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
            state = payload.get('state') if isinstance(payload, dict) and 'state' in payload else payload
            return _json_response({
                'ok': True, 'target': target_id, 'channel': channel,
                'contract': contract, 'state': state,
            })

        if method != 'POST':
            return _scent_error('METHOD_NOT_ALLOWED', 'Method tidak diizinkan', target_id, 405)

        body, error = self._scent_body(target_id)
        if error:
            return error
        state = body.get('state')
        if not isinstance(state, dict):
            return _scent_error(
                'INVALID_BODY', 'Body harus berisi objek state', target_id)
        if target_id == 'lokal':
            upstream_body = {'channel': channel, 'state': state}
        else:
            upstream_body = {'channel': channel}
            upstream_body.update(state)
        payload, error = self._scent_fetch(
            target_id, path, method='POST', body=upstream_body)
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        result_state = payload.get('state') if isinstance(payload, dict) and 'state' in payload else state
        return _json_response({
            'ok': True, 'target': target_id, 'channel': channel,
            'contract': contract, 'state': result_state,
        })

    @http.route(
        '/scent/console/v1/gift-queue', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_gift_queue(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id)

        method = (request.httprequest.method or 'GET').upper()
        path = _SCENT_TARGETS[target_id]['giftQueuePath']
        if method == 'GET':
            payload, error = self._scent_fetch(
                target_id, path, query=_scent_query((('channel', channel),)))
            if error:
                return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
            result = _scent_with_target(payload, target_id)
            result.setdefault('channel', channel)
            return _json_response(result)
        if method != 'POST':
            return _scent_error('METHOD_NOT_ALLOWED', 'Method tidak diizinkan', target_id, 405)
        body, error = self._scent_body(target_id)
        if error:
            return error
        body['channel'] = channel
        payload, error = self._scent_fetch(target_id, path, method='POST', body=body)
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        result = _scent_with_target(payload, target_id)
        result.setdefault('channel', channel)
        return _json_response(result)

    @http.route(
        '/scent/console/v1/gift-queue/serve', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_gift_serve(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'POST'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id)

        body, error = self._scent_body(target_id)
        if error:
            return error
        if not body.get('id'):
            return _scent_error('INVALID_BODY', 'id antrian wajib diisi', target_id)
        body['channel'] = channel
        payload, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['giftServePath'],
            method='POST', body=body,
        )
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        result = _scent_with_target(payload, target_id)
        result.setdefault('channel', channel)
        return _json_response(result)

    @http.route(
        '/scent/console/v1/live-events', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_live_events(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'GET'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id)

        since, error = _scent_int(params, 'since', 0, 0, 2 ** 31 - 1, target_id)
        if error:
            return error
        payload, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['liveEventsPath'],
            query=_scent_query((('channel', channel), ('since', since))),
        )
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        result = _scent_with_target(payload, target_id)
        result['channel'] = channel
        return _json_response(result)

    @http.route(
        '/scent/console/v1/health', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_health(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'GET'}, target_id)
        if error:
            return error
        payload, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['healthPath'])
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        return _json_response(_scent_with_target(payload, target_id))

    # ------------------------------------------------------------------
    # LIVE + Coin Drive
    # supported:false (HTTP 200) tanpa membuka proxy ke upstream mana pun.
    # ------------------------------------------------------------------

    @http.route(
        '/scent/console/v1/live/status', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_live_status(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'GET'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id, 400)

        payload, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['liveStatusPath'],
            query=_scent_query((('channel', channel),)),
        )
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        result = _scent_with_target(payload, target_id)
        result.setdefault('channel', channel)
        return _json_response(_scent_sanitize_response(result))

    @http.route(
        '/scent/console/v1/asset/upload', type='http', auth='public',
        methods=['POST', 'OPTIONS'], csrf=False, sitemap=False,
    )
    def scent_asset_upload(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        error = _scent_method({'POST'})
        if error:
            return error
        # Custom body read: allow larger payload for base64 assets (up to ~12MB body for 8MB binary)
        try:
            length = int(request.httprequest.headers.get('Content-Length', 0) or 0)
        except (TypeError, ValueError):
            return _scent_error('INVALID_BODY', 'Content-Length tidak valid', status=400)
        max_body = 12 * 1024 * 1024
        if length > max_body:
            return _scent_error('INVALID_BODY', 'Payload terlalu besar', status=413)
        raw_body = request.httprequest.get_data(cache=False, as_text=False) or b''
        if len(raw_body) > max_body:
            return _scent_error('INVALID_BODY', 'Payload terlalu besar', status=413)
        try:
            body = json.loads(raw_body.decode('utf-8')) if raw_body else {}
        except Exception:
            return _scent_error('INVALID_BODY', 'Body harus JSON', status=400)
        if not isinstance(body, dict):
            return _scent_error('INVALID_BODY', 'Body harus objek JSON', status=400)
        filename = str(body.get('filename') or body.get('name') or 'theater-asset').strip()[:120]
        mimetype = str(body.get('mimetype') or body.get('contentType') or '').strip().lower()
        data = body.get('data') or body.get('base64') or body.get('dataUrl') or body.get('data_url') or ''
        if not isinstance(data, str) or not data.strip():
            return _scent_error('INVALID_BODY', 'data/base64 wajib diisi', status=400)
        raw = data.strip()
        if raw.startswith('data:'):
            try:
                header, b64 = raw.split(',', 1)
                if ';base64' in header:
                    if not mimetype and ':' in header:
                        mimetype = header.split(':',1)[1].split(';',1)[0].strip().lower()
                    raw = b64
            except Exception:
                return _scent_error('INVALID_BODY', 'Format data URL tidak valid', status=400)
        allowed = {
            'image/png', 'image/jpeg', 'image/jpg', 'image/webp', 'image/gif', 'image/svg+xml',
            'model/gltf-binary', 'model/gltf+json', 'application/octet-stream',
        }
        if not mimetype:
            # infer from filename
            lower = filename.lower()
            if lower.endswith('.glb'): mimetype = 'model/gltf-binary'
            elif lower.endswith('.gltf'): mimetype = 'model/gltf+json'
            elif lower.endswith('.png'): mimetype = 'image/png'
            elif lower.endswith('.jpg') or lower.endswith('.jpeg'): mimetype = 'image/jpeg'
            elif lower.endswith('.webp'): mimetype = 'image/webp'
            elif lower.endswith('.gif'): mimetype = 'image/gif'
            elif lower.endswith('.svg'): mimetype = 'image/svg+xml'
        if mimetype not in allowed:
            return _scent_error('INVALID_BODY', f'mimetype tidak diizinkan: {mimetype}', status=400)
        try:
            bin_data = base64.b64decode(raw, validate=True)
        except Exception:
            return _scent_error('INVALID_BODY', 'base64 tidak valid', status=400)
        max_bytes = 8 * 1024 * 1024  # 8MB
        if len(bin_data) > max_bytes:
            return _scent_error('INVALID_BODY', 'Ukuran aset melebihi 8MB', status=413)
        if len(bin_data) == 0:
            return _scent_error('INVALID_BODY', 'File kosong', status=400)
        # store as public attachment for theater loading
        att_vals = {
            'name': filename,
            'raw': bin_data,
            'mimetype': mimetype,
            'public': True,
            'res_model': 'scent.theater.asset',
            'res_id': 0,
            'description': 'Scent Theater asset upload',
        }
        try:
            att = request.env['ir.attachment'].sudo().create(att_vals)
        except Exception as e:
            return _scent_error('UPSTREAM_ERROR', f'Gagal simpan attachment: {e}', status=500)
        url = f'/web/content/{att.id}?download=false'
        return _json_response({
            'ok': True,
            'id': att.id,
            'url': url,
            'mimetype': mimetype,
            'filename': filename,
            'size': len(bin_data),
        })

    @http.route(
        '/scent/console/v1/custom-product/create', type='http', auth='public',
        methods=['POST', 'OPTIONS'], csrf=False, sitemap=False,
    )
    def scent_custom_product_create(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        error = _scent_method({'POST'})
        if error:
            return error
        # custom body read (allow larger payload)
        try:
            length = int(request.httprequest.headers.get('Content-Length', 0) or 0)
        except (TypeError, ValueError):
            return _scent_error('INVALID_BODY', 'Content-Length tidak valid', status=400)
        max_body = 2 * 1024 * 1024
        if length > max_body:
            return _scent_error('INVALID_BODY', 'Payload terlalu besar', status=413)
        raw_body = request.httprequest.get_data(cache=False, as_text=False) or b''
        if len(raw_body) > max_body:
            return _scent_error('INVALID_BODY', 'Payload terlalu besar', status=413)
        try:
            body = json.loads(raw_body.decode('utf-8')) if raw_body else {}
        except Exception:
            return _scent_error('INVALID_BODY', 'Body harus JSON', status=400)
        if not isinstance(body, dict):
            return _scent_error('INVALID_BODY', 'Body harus objek JSON', status=400)

        draft = body.get('draft') if isinstance(body.get('draft'), dict) else body
        customer_name = str(draft.get('customerName') or draft.get('brand') or 'Customer LIVE').strip()[:120]
        product_name = str(draft.get('name') or f"Custom Parfum {customer_name}").strip()[:120]
        sku = str(draft.get('sku') or '').strip()[:64]
        price = float(draft.get('price') or 0)
        description = str(draft.get('description') or '').strip()
        bottle = draft.get('bottle') if isinstance(draft.get('bottle'), dict) else {}
        cap = draft.get('cap') if isinstance(draft.get('cap'), dict) else {}
        sticker = draft.get('sticker') if isinstance(draft.get('sticker'), dict) else {}
        mix = draft.get('mix') if isinstance(draft.get('mix'), list) else []
        do_quote = bool(body.get('createQuotation', True))
        do_bom = bool(body.get('createBom', True))
        do_reserve = bool(body.get('reserveStock', True))
        do_deduct = bool(body.get('deductStock', True))
        warehouse_id = body.get('warehouseId')

        env = request.env(su=True)
        result = {'ok': True, 'steps': []}

        # 1) Customer
        partner = env['res.partner'].search([('name', '=', customer_name)], limit=1)
        if not partner:
            partner = env['res.partner'].create({'name': customer_name, 'customer_rank': 1})
            result['steps'].append({'step': 'partner', 'action': 'created', 'id': partner.id})
        else:
            result['steps'].append({'step': 'partner', 'action': 'found', 'id': partner.id})

        # 2) Product template
        categ = env['product.category'].search([('name', '=', 'Custom Parfum')], limit=1)
        if not categ:
            theater = env['product.category'].search([('name', '=', 'Theater')], limit=1)
            categ = env['product.category'].create({'name': 'Custom Parfum', 'parent_id': theater.id if theater else False})
        tmpl_vals = {
            'name': product_name,
            'type': 'consu',
            'is_storable': True,
            'sale_ok': True,
            'purchase_ok': False,
            'list_price': price,
            'categ_id': categ.id,
            'description_sale': description,
            'theater_component_type': 'custom',
        }
        if sku:
            tmpl_vals['default_code'] = sku
        tmpl = env['product.template'].create(tmpl_vals)
        product = tmpl.product_variant_id
        result['product'] = {'id': tmpl.id, 'variant_id': product.id, 'name': tmpl.name, 'sku': tmpl.default_code}

        # 3) Quotation / Sale Order
        sale_order = None
        if do_quote:
            so_vals = {
                'partner_id': partner.id,
                'origin': sku or 'Theater Live Console',
                'note': description,
                'order_line': [(0, 0, {
                    'product_id': product.id,
                    'name': product_name,
                    'product_uom_qty': 1,
                    'price_unit': price,
                })],
            }
            sale_order = env['sale.order'].create(so_vals)
            result['sale_order'] = {'id': sale_order.id, 'name': sale_order.name, 'state': sale_order.state}

        # 4) BOM + components
        bom = None
        component_lines = []
        def _add_component(item, qty=1.0, label='component'):
            if not isinstance(item, dict):
                return
            pid = item.get('odooId') or item.get('product_id') or item.get('id')
            if not pid:
                return
            prod_t = env['product.template'].browse(int(pid))
            if not prod_t.exists():
                return
            pv = prod_t.product_variant_id
            component_lines.append({'product': pv, 'qty': float(qty), 'label': label, 'tmpl_id': prod_t.id})

        _add_component(bottle, 1.0, 'bottle')
        _add_component(cap, 1.0, 'cap')
        _add_component(sticker, 1.0, 'sticker')
        for m in mix:
            if isinstance(m, dict):
                ml = float(m.get('ml') or m.get('qty') or 0)
                qty = ml / 1000.0 if ml > 0 else 0.001
                _add_component(m, qty, 'liquid')

        if do_bom and component_lines and 'mrp.bom' in env:
            bom_vals = {
                'product_tmpl_id': tmpl.id,
                'product_id': product.id,
                'type': 'normal',
                'product_qty': 1.0,
                'bom_line_ids': [(0, 0, {
                    'product_id': c['product'].id,
                    'product_qty': c['qty'],
                }) for c in component_lines],
            }
            bom = env['mrp.bom'].create(bom_vals)
            result['bom'] = {'id': bom.id, 'components': len(component_lines)}
        elif do_bom:
            result['bom'] = {'id': None, 'skipped': 'mrp.bom not available or no components'}

        # 5) Reserve / deduct stock
        stock_result = {'reserved': False, 'deducted': False, 'warnings': []}
        if (do_reserve or do_deduct) and sale_order:
            try:
                sale_order.action_confirm()
                stock_result['sale_state'] = sale_order.state
                pickings = sale_order.picking_ids
                stock_result['picking_ids'] = pickings.ids
                if do_reserve:
                    for pick in pickings:
                        try:
                            pick.action_assign()
                        except Exception as e:
                            stock_result['warnings'].append(f'reserve {pick.name}: {e}')
                    stock_result['reserved'] = True
                if do_deduct:
                    for pick in pickings:
                        try:
                            for mv in pick.move_ids:
                                mv.quantity = mv.product_uom_qty
                            pick.button_validate()
                        except Exception as e:
                            stock_result['warnings'].append(f'deduct {pick.name}: {e}')
                    stock_result['deducted'] = not stock_result['warnings']
            except Exception as e:
                stock_result['warnings'].append(str(e))
        result['stock'] = stock_result

        # 6) Update product description with references
        refs = {
            'sale_order_id': sale_order.id if sale_order else None,
            'sale_order_name': sale_order.name if sale_order else None,
            'bom_id': bom.id if bom else None,
            'components': [{'tmpl_id': c['tmpl_id'], 'qty': c['qty'], 'label': c['label']} for c in component_lines],
        }
        tmpl.write({'description_sale': (description or '') + '\nCUSTOM_BUILD_JSON:' + json.dumps(refs, ensure_ascii=False)})
        result['references'] = refs
        return _json_response(result)

    @http.route(
        '/scent/console/v1/live/start', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_live_start(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'POST'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id, 400)

        body, error = self._scent_body(target_id)
        if error:
            return error
        username, error = _scent_username(body.get('username'), target_id, required=True)
        if error:
            return error
        api_key, error = _scent_sign_api_key(body, target_id)
        if error:
            return error
        upstream_body = {'channel': channel, 'username': username}
        if api_key is not None:
            upstream_body['signApiKey'] = api_key
        payload, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['liveStartPath'],
            method='POST', body=upstream_body,
        )
        if error:
            return _scent_error(
                'UPSTREAM_ERROR', _scent_redact_text(error, api_key),
                target_id, 502)
        result = _scent_with_target(payload, target_id)
        result.setdefault('channel', channel)
        return _json_response(_scent_sanitize_response(result, api_key))

    @http.route(
        '/scent/console/v1/live/stop', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_live_stop(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'POST'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id, 400)

        payload, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['liveStopPath'],
            method='POST', body={},
        )
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        result = _scent_with_target(payload, target_id)
        result.setdefault('channel', channel)
        return _json_response(_scent_sanitize_response(result))

    @http.route(
        '/scent/console/v1/coin-drive/state', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_coin_drive_state(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'GET'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id, 400)

        payload, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['coinDrivePath'],
            query=_scent_query((('channel', channel),)),
        )
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        result = _scent_with_target(payload, target_id)
        result.setdefault('channel', channel)
        return _json_response(_scent_sanitize_response(result))

    @http.route(
        '/scent/console/v1/coin-drive/prompt', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_coin_drive_prompt(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'POST'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id, 400)

        body, error = self._scent_body(target_id)
        if error:
            return error
        username, error = _scent_username(body.get('username'), target_id)
        if error:
            return error
        kind, error = _scent_prompt_kind(body, target_id)
        if error:
            return error
        upstream_body = {'channel': channel}
        if username is not None:
            upstream_body['username'] = username
        if kind is not None:
            upstream_body['kind'] = kind
        payload, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['coinPromptPath'],
            method='POST', body=upstream_body,
        )
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        result = _scent_with_target(payload, target_id)
        result.setdefault('channel', channel)
        return _json_response(_scent_sanitize_response(result))

    @http.route(
        '/scent/console/v1/quote', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_quote(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        method = (request.httprequest.method or 'GET').upper()
        path = _SCENT_TARGETS[target_id]['quotePath']
        body = None
        if method == 'POST':
            body, error = self._scent_body(target_id)
            if error:
                return error
        elif method != 'GET':
            return _scent_error('METHOD_NOT_ALLOWED', 'Method tidak diizinkan', target_id, 405)
        payload, error = self._scent_fetch(target_id, path, method=method, body=body)
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        return _json_response(_scent_with_target(payload, target_id))

    @http.route(
        '/scent/console/v1/quote/<path:quote_id>', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_quote_detail(self, quote_id=None, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'GET'}, target_id)
        if error:
            return error
        if not _SCENT_QUOTE_ID_RE.fullmatch(quote_id or ''):
            return _scent_error('INVALID_BODY', 'ID quotation tidak valid', target_id)
        path = '%s/%s' % (_SCENT_TARGETS[target_id]['quotePath'], quote_id)
        payload, error = self._scent_fetch(target_id, path)
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        return _json_response(_scent_with_target(payload, target_id))

    @http.route(
        '/scent/console/v1/catalog', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_catalog(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'GET'}, target_id)
        if error:
            return error
        keyword = _scent_first(params, 'keyword', '')
        limit, error = _scent_int(params, 'limit', 20, 1, 100, target_id)
        if error:
            return error
        payload, error = self._scent_fetch(
            target_id, _SCENT_TARGETS[target_id]['catalogPath'],
            query=_scent_query((('keyword', keyword), ('limit', limit))),
        )
        if error:
            return _scent_error('UPSTREAM_ERROR', error, target_id, 502)
        products = payload.get('products', []) if isinstance(payload, dict) else []
        theme = payload.get('theme') if isinstance(payload, dict) else None
        return _json_response({
            'ok': True,
            'target': target_id,
            'keyword': payload.get('keyword', keyword) if isinstance(payload, dict) else keyword,
            'theme': theme if isinstance(theme, dict) else {},
            'products': products if isinstance(products, list) else [],
            'limit': limit,
        })

    @http.route(
        '/scent/console/v1/presets', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_presets(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        error = _scent_method({'GET'})
        if error:
            return error
        return _json_response({
            'ok': True,
            'presets': [
                {
                    'id': preset['id'],
                    'label': preset['label'],
                    'commands': [copy.deepcopy(command) for command in preset['commands']],
                }
                for preset in _SCENT_PRESETS
            ],
        })

    @http.route(
        '/scent/console/v1/presets/<path:preset_id>/apply', type='http',
        auth='public', methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_preset_apply(self, preset_id=None, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'POST'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id)
        preset = _SCENT_PRESET_MAP.get(preset_id or '')
        if preset is None:
            return _scent_error('UNSUPPORTED', 'Preset tidak dikenal', target_id, 404)
        body, error = self._scent_body(target_id)
        if error:
            return error
        commands = [copy.deepcopy(command) for command in preset['commands']]
        result = self._scent_run_batch(
            target_id, channel, commands, self._scent_source(body))
        result['preset'] = preset['id']
        return _json_response(result)

    @http.route(
        '/scent/console/v1/theater-url', type='http', auth='public',
        methods=['GET', 'POST'], csrf=False, sitemap=False,
    )
    def scent_theater_url(self, **kwargs):
        if not _host_allowed():
            return request.not_found()
        params = _scent_params()
        target_id, bad_target = _scent_target(params)
        if bad_target is not None:
            return _scent_error('INVALID_TARGET', 'Target tidak dikenal', bad_target)
        error = _scent_method({'GET'}, target_id)
        if error:
            return error
        channel, bad_channel = _scent_channel(params, target_id)
        if bad_channel is not None:
            return _scent_error('INVALID_CHANNEL', 'Channel tidak valid', target_id)
        info = _SCENT_TARGETS[target_id]
        orientation = _scent_first(params, 'orientation', 'vertical') or 'vertical'
        quality = _scent_first(params, 'quality', 'auto') or 'auto'
        if orientation not in _SCENT_ORIENTATIONS:
            return _scent_error('INVALID_BODY', 'Orientasi tidak valid', target_id)
        if quality not in _SCENT_QUALITY:
            return _scent_error('INVALID_BODY', 'Quality tidak valid', target_id)
        query = urllib.parse.urlencode(_scent_query((
            ('brand', info['brand']),
            ('channel', channel),
            ('orientation', orientation),
            ('quality', quality),
        )))
        url = info['theaterUrl'].rstrip('/') + '/?' + query
        return _json_response({
            'ok': True,
            'target': target_id,
            'brand': info['brand'],
            'channel': channel,
            'orientation': orientation,
            'quality': quality,
            'url': url,
            'theaterUrl': url,
        })
