#!/usr/bin/env python3
"""Server statis Flutter web + proxy same-origin ke Odoo nml (127.0.0.1:8071).

Dipakai oleh dua peran:

- `namlah-web.service` (app.lokal.or.id): menyajikan build Namlah, meneruskan
  path Odoo (`/api/`, `/discuss`, `/web/`, `/q/`, `/trace/`, ...) ke Odoo.
- `alkaff-web.service` (alkaff/alkaf.lokal.or.id): menyajikan build Three.js bersama
  di `apps/lokal_scent_theater/dist`, meneruskan `/alkaff/api/` ke Odoo bila perlu,
  dan menyediakan bus kontrol `/alkaff/control` + `/alkaff/control/state`.

Bus memakai satu file JSON (`ALKAFF_CONTROL_STATE`) dengan lock lintas-proses.
Konsol di `/app` (Odoo `namlah_web`) mem-proxy endpoint yang sama ke sini,
sehingga console dan theater memakai antrean/state yang identik.

Hanya mendengar di 127.0.0.1; akses publik lewat tunnel Cloudflare.
"""
import contextlib
import copy
import http.server
import json
import mimetypes
import os
import re
import socketserver
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WWW = os.path.abspath(
    os.environ.get("ALKAFF_WEB_WWW")
    or os.environ.get("NAMLAH_WEB_WWW")
    or os.path.join(_REPO_ROOT, "apps", "lokal_scent_theater", "dist")
)
UPSTREAM = (
    os.environ.get("ALKAFF_WEB_UPSTREAM")
    or os.environ.get("NAMLAH_WEB_UPSTREAM")
    or "http://127.0.0.1:8071"
).rstrip("/")
PORT = int(os.environ.get("ALKAFF_WEB_PORT") or os.environ.get("NAMLAH_WEB_PORT") or "8085")

ALKAFF_CONTROL_STATE = os.path.abspath(
    os.environ.get("ALKAFF_CONTROL_STATE")
    or os.path.join(_REPO_ROOT, "deploy", "runtime", "alkaff-control.json")
)
ALKAFF_CONTROL_ENABLED = (
    os.environ.get("ALKAFF_CONTROL_ENABLED", "1").strip().lower() not in ("0", "false", "no")
)

PROXY_PREFIXES = (
    "/api", "/discuss", "/web", "/website", "/mail", "/webdav", "/q",
    "/trace", "/calendar", "/odoo", "/robots.txt", "/alkaff/api",
)
HOP_HEADERS = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade", "content-length", "host",
}
CACHE_CONTROL = {
    ".js": "public, max-age=3600",
    ".mjs": "public, max-age=3600",
    ".css": "public, max-age=3600",
    ".wasm": "public, max-age=3600",
    ".json": "public, max-age=3600",
    ".png": "public, max-age=86400",
    ".jpg": "public, max-age=86400",
    ".jpeg": "public, max-age=86400",
    ".webp": "public, max-age=86400",
    ".svg": "public, max-age=86400",
    ".ico": "public, max-age=86400",
    ".woff": "public, max-age=31536000, immutable",
    ".woff2": "public, max-age=31536000, immutable",
    ".ttf": "public, max-age=31536000, immutable",
}

# Bus kontrol: kontrak yang dipakai konsol Namlah dan theater Alkaff.
_CHANNEL_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_CONTROL_COMMANDS = frozenset({
    "keyword", "scene", "play", "reset", "split", "chat", "clearChat",
    "presenter", "speak", "robot", "reward", "rewardReplay", "rewardClear",
    "rewardRevoke", "customDraft", "gift", "variant",
    "viewer", "bottle", "zoom", "bottleExit", "zoomOut", "racks",
    "cameraZoomIn", "cameraZoomOut", "shape", "previewBottle", "fillBottle",
    "serveGift",
    "inject", "shake", "dye", "cap", "aroma", "showcase",
    # Diterima supaya command tidak ditolak bila dikirim tidak sengaja, tetapi
    # TIDAK mengaktifkan liveQueue/connector/antrian gift untuk Alkaff.
    "engagement",
})
# Nama pendek dipakai sebagian skrip; keduanya menunjuk whitelist yang sama.
_COMMANDS = _CONTROL_COMMANDS
_DEFAULT_STATE = {
    "scene": "boot",
    "status": "MENYIAPKAN",
    "theme": "—",
    "cta": "—",
    "products": 0,
    "quoteUrl": "",
    "brand": "alkaff",
    "split": False,
    "presenterMode": "autopilot",
    "robotAction": "idle",
    "speaking": False,
    "chat": {"username": "", "comment": "", "time": ""},
    "rewardId": "",
    "rewardTier": "",
    "rewardDelivery": "",
    "rewardPoints": 0,
    "rewardName": "",
    "rewardRecipe": "",
    "rewardStatus": "",
    "rewardDecision": "",
    "draftRef": "",
    "draftNoticeVisible": False,
    "qrVisible": False,
    "qrCodeMasked": "",
    "qrWindowMs": 0,
    "qrStartedAt": 0,
    "qrEndedAt": 0,
    "bottleType": "",
    "bottlePhoto": "",
    "bottleName": "",
    # Field theater konsol universal (flat mengikuti kontrak bus Alkaff).
    "mixFill": 0,
    "labelUser": "penonton",
    "bottleShape": 1,
    "layout": "horizontal",
    "cameraZoom": 1.0,
    "auto": False,
    "quality": "auto",
    "webgl": False,
    "giftQueue": 0,
}
MAX_BODY = 256 * 1024
MAX_COMMANDS = 500
MAX_CHANNELS = 100
MAX_LIMIT = 200

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows hanya untuk develop/test
    fcntl = None

_CONTROL_LOCK = threading.RLock()

# Quotation teater 3D disimpan singkat di memori (simulasi, bukan transaksi).
_QUOTES = {}
_QUOTE_LOCK = threading.RLock()
_QUOTE_ID_RE = re.compile(r"^/alkaff/api/quote/([A-Za-z0-9-]+)$")


class ControlError(Exception):
    def __init__(self, status, error):
        super().__init__(error)
        self.status = status
        self.error = error


def safe_path(raw_path):
    decoded = urllib.parse.unquote(raw_path)
    # normpath memakai "\\" di Windows; lstrip keduanya supaya path tetap relatif.
    normalized = os.path.normpath(decoded).lstrip("/\\")
    if normalized.startswith("..") or os.path.isabs(normalized):
        return None
    return os.path.join(WWW, normalized)


def is_proxy_path(path):
    for prefix in PROXY_PREFIXES:
        base = prefix.rstrip("/")
        if path == base or path.startswith(base + "/"):
            return True
    return False


def _default_channel(channel):
    return {"head": 0, "commands": [], "state": copy.deepcopy(_DEFAULT_STATE)}


def _load_state_unlocked():
    try:
        with open(ALKAFF_CONTROL_STATE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError("state bukan objek")
    except FileNotFoundError:
        return {"channels": {}}
    except (OSError, ValueError, TypeError):
        return {"channels": {}}
    if not isinstance(data.get("channels"), dict):
        data["channels"] = {}
    return data


def _save_state_unlocked(data):
    directory = os.path.dirname(ALKAFF_CONTROL_STATE) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".alkaff-control-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, sort_keys=True)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, ALKAFF_CONTROL_STATE)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextlib.contextmanager
def control_state(write=False):
    """Buka state dengan lock. Perubahan hanya ditulis bila `write=True`."""
    with _CONTROL_LOCK:
        lock_fh = None
        if fcntl is not None:
            directory = os.path.dirname(ALKAFF_CONTROL_STATE) or "."
            os.makedirs(directory, exist_ok=True)
            lock_fh = open(ALKAFF_CONTROL_STATE + ".lock", "a+")
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        try:
            data = _load_state_unlocked()
            yield data
            if write:
                _save_state_unlocked(data)
        finally:
            if lock_fh is not None:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
                lock_fh.close()


def _check_channel(channel):
    if not isinstance(channel, str) or not _CHANNEL_RE.fullmatch(channel):
        raise ControlError(400, "channel tidak valid")
    return channel


def _channel_bucket(channels, channel):
    bucket = channels.setdefault(channel, _default_channel(channel))
    if not isinstance(bucket, dict):
        bucket = _default_channel(channel)
        channels[channel] = bucket
    if not isinstance(bucket.get("head"), int):
        bucket["head"] = 0
    if not isinstance(bucket.get("commands"), list):
        bucket["commands"] = []
    if not isinstance(bucket.get("state"), dict):
        bucket["state"] = copy.deepcopy(_DEFAULT_STATE)
    return bucket


def _body_object(raw):
    if not raw:
        return {}
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ControlError(400, "body bukan JSON")
    if not isinstance(data, dict):
        raise ControlError(400, "body harus objek JSON")
    return data


def quote_create(body):
    """Simpan quotation yang dikirim theater; harga selalu perlu diverifikasi."""
    suffix = uuid.uuid4().hex[:6].upper()
    quote_id = f"ALK-{format(int(time.time()), 'X')}-{suffix}"
    price = body.get("price")
    quote = {
        "id": quote_id,
        "productId": str(body.get("productId") or ""),
        "product": str(body.get("name") or body.get("productId") or "Parfum"),
        "name": str(body.get("name") or "Parfum"),
        "variant": str(body.get("variant") or "EDT"),
        "family": str(body.get("family") or "Parfum"),
        "notes": body.get("notes") if isinstance(body.get("notes"), dict) else {},
        "price": price if isinstance(price, (int, float)) else None,
        "priceNote": (
            "Harga eceran referensi katalog — wajib diverifikasi sebelum transaksi."
            if isinstance(price, (int, float))
            else "Harga belum tersedia di katalog; silakan DM kak untuk harga resmi."
        ),
        "cta": str(body.get("cta") or "QUOTE"),
        "userId": str(body.get("userId") or "guest"),
        "brand": "alkaff",
        "createdAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "url": f"/quote/{quote_id}?brand=alkaff",
    }
    with _QUOTE_LOCK:
        _QUOTES[quote_id] = quote
        if len(_QUOTES) > 200:
            _QUOTES.pop(next(iter(_QUOTES)))
    return quote


def quote_read(quote_id):
    with _QUOTE_LOCK:
        found = _QUOTES.get(quote_id)
        return dict(found) if found else None


def control_append(channel, body):
    """Antrekan satu perintah konsol. Mengembalikan head terbaru."""
    channel = _check_channel(channel)
    command = str(body.get("command", "")).strip()
    if command not in _CONTROL_COMMANDS:
        raise ControlError(400, "perintah tidak dikenal")
    payload = body.get("payload", {})
    if not isinstance(payload, dict):
        raise ControlError(400, "payload harus objek")
    source = str(body.get("source", ""))[:128]
    now = int(time.time())
    with control_state(write=True) as data:
        channels = data["channels"]
        if len(channels) >= MAX_CHANNELS and channel not in channels:
            raise ControlError(429, "terlalu banyak channel")
        bucket = _channel_bucket(channels, channel)
        head = int(bucket["head"]) + 1
        bucket["head"] = head
        bucket["commands"].append({
            "seq": head,
            "source": source,
            "command": command,
            "payload": payload,
            "ts": now,
        })
        del bucket["commands"][:-MAX_COMMANDS]
        bucket["updatedAt"] = now
    return {"ok": True, "channel": channel, "head": head}


def control_poll(channel, since_raw="-1", limit_raw="40"):
    """Ambil perintah baru. `since=-1` = bootstrap tanpa replay."""
    channel = _check_channel(channel)
    bootstrap = str(since_raw).strip() == "-1"
    if not bootstrap:
        try:
            since = int(str(since_raw))
        except (TypeError, ValueError):
            raise ControlError(400, "since tidak valid")
        if since < 0:
            raise ControlError(400, "since tidak valid")
    try:
        limit = int(str(limit_raw))
    except (TypeError, ValueError):
        raise ControlError(400, "limit tidak valid")
    limit = max(1, min(limit, MAX_LIMIT))
    with control_state(write=False) as data:
        bucket = data["channels"].get(channel) or {}
        head = bucket.get("head", 0) if isinstance(bucket, dict) else 0
        if not isinstance(head, int):
            head = 0
        if bootstrap:
            return {"ok": True, "channel": channel, "cursor": head,
                    "commands": [], "head": head}
        commands = bucket.get("commands", []) if isinstance(bucket, dict) else []
        selected = []
        for item in commands:
            if not isinstance(item, dict):
                continue
            try:
                seq = int(item.get("seq", 0))
            except (TypeError, ValueError):
                continue
            if seq > since:
                selected.append(item)
            if len(selected) >= limit:
                break
        cursor = int(selected[-1]["seq"]) if selected else head
        return {"ok": True, "channel": channel, "cursor": cursor,
                "commands": selected, "head": head}


def control_publish(channel, body):
    """Theater mempublikasikan state terbaru."""
    channel = _check_channel(channel)
    update = {key: value for key, value in body.items()
              if key in _DEFAULT_STATE and key not in ("channel", "source")}
    now = int(time.time())
    with control_state(write=True) as data:
        channels = data["channels"]
        if len(channels) >= MAX_CHANNELS and channel not in channels:
            raise ControlError(429, "terlalu banyak channel")
        bucket = _channel_bucket(channels, channel)
        state = bucket["state"]
        state.update(update)
        state["updatedAt"] = now
        bucket["updatedAt"] = now
        result = dict(state)
    return {"ok": True, "channel": channel, "state": result}


def control_read(channel):
    """Konsol membaca state theater (dengan default aman)."""
    channel = _check_channel(channel)
    with control_state(write=False) as data:
        bucket = data["channels"].get(channel) or {}
        state = copy.deepcopy(_DEFAULT_STATE)
        if isinstance(bucket, dict) and isinstance(bucket.get("state"), dict):
            state.update(bucket["state"])
    return {"ok": True, "channel": channel, "state": state}


_CAPABILITY_COMMANDS = (
    "chat", "keyword", "scene", "viewer", "bottle", "bottleExit",
    "zoom", "zoomOut", "racks", "cameraZoomIn", "cameraZoomOut",
    "shape", "previewBottle", "fillBottle", "play", "reset",
    "split", "clearChat", "gift", "serveGift", "variant",
    "inject", "shake", "dye", "cap", "aroma", "showcase",
)
_CAPABILITY_SCENES = (
    "boot", "scan", "mix", "analyze", "result", "bottle", "racks",
    "inject", "shake",
)
_CAPABILITY_BOTTLE_FINISHES = ({"id": "clear", "label": "Bening"}, {"id": "matte", "label": "Matte"})
_CAPABILITY_CAP_FINISHES = (
    {"id": "black", "label": "Hitam"},
    {"id": "silver", "label": "Silver"},
    {"id": "silverRing", "label": "Silver + cincin"},
    {"id": "blackRim", "label": "Hitam tekstur + rim"},
)
_CAPABILITY_REAL_BOTTLE_BASE_COUNT = 10
_CAPABILITY_LIMITS = {
    "commandsPerChannel": 200,
    "liveEventsPerChannel": 80,
    "giftQueue": 100,
    "avatarBytes": 2_000_000,
    "bodyBytes": 262_144,
}


def alkaff_capabilities():
    """Kapabilitas statis Alkaff: kontrak flat, tanpa connector/antrian LIVE."""
    contract = {
        "state": "flat",
        "cursorStart": -1,
        "controlPath": "/alkaff/control",
        "statePath": "/alkaff/control/state",
    }
    commands = list(_CAPABILITY_COMMANDS)
    commands.extend(sorted(_CONTROL_COMMANDS - set(commands)))
    return {
        "ok": True,
        "brand": "alkaff",
        "service": "alkaff-scent-theater",
        "liveQueue": False,
        # `contract` nested dipakai gateway; field flat memudahkan client lama.
        "contract": contract,
        "contractState": "flat",
        "stateMode": "flat",
        "cursorStart": -1,
        "features": {
            "chat": True,
            "scene": True,
            "coinTiers": True,
            "bottleShapes": True,
            "bottlePreview": True,
            "racks": True,
            "zoom": True,
            "quote": True,
            "variant": True,
            "giftQueue": False,
            "liveEvents": False,
            "avatarProxy": False,
            "liveConnector": False,
            "liveQueue": False,
            "catalog": True,
            "batch": True,
            "presets": True,
            "injection": True,
            "shaking": True,
            "dyeing": True,
            "aromaBoard": True,
            "capMechanisms": True,
            "bottleModels50": True,
        },
        "commands": commands,
        "scenes": list(_CAPABILITY_SCENES),
        "coinTiers": [1, 2, 5, 10, 20],
        "bottleFinishes": list(_CAPABILITY_BOTTLE_FINISHES),
        "capFinishes": list(_CAPABILITY_CAP_FINISHES),
        "realBottleBaseCount": _CAPABILITY_REAL_BOTTLE_BASE_COUNT,
        "shapeCount": 100,
        "emptyRackCount": 50,
        "quality": ["auto", "low", "medium", "high", "ultra"],
        "orientations": ["auto", "vertical", "horizontal"],
        "limits": dict(_CAPABILITY_LIMITS),
    }


class Handler(http.server.SimpleHTTPRequestHandler):
    server_version = "NamlahWeb/1.0"
    protocol_version = "HTTP/1.1"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WWW, **kwargs)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send_bytes(self, data, status=200, content_type="application/octet-stream", extra=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _send_json(self, payload, status=200):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(data, status=status, content_type="application/json; charset=utf-8",
                         extra={"Cache-Control": "no-store",
                                "X-Content-Type-Options": "nosniff"})

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length < 0:
            raise ControlError(400, "Content-Length tidak valid")
        if length > MAX_BODY:
            raise ControlError(413, "body terlalu besar")
        return self.rfile.read(length) if length else b""

    def _serve_file(self, filepath):
        ext = os.path.splitext(filepath)[1].lower()
        ctype = mimetypes.guess_type(filepath)[0] or "application/octet-stream"
        if ext in (".html", ".js", ".mjs", ".css", ".json"):
            ctype = ctype + "; charset=utf-8" if "charset" not in ctype else ctype
        try:
            with open(filepath, "rb") as fh:
                data = fh.read()
        except OSError:
            self._send_bytes(b"Not found", status=404)
            return
        headers = {}
        if CACHE_CONTROL.get(ext):
            headers["Cache-Control"] = CACHE_CONTROL[ext]
        if ext == ".html":
            headers["Cache-Control"] = "no-cache"
        if os.path.basename(filepath) == "version.json":
            # polling auto-reload harus selalu membaca nomor build terbaru
            headers["Cache-Control"] = "no-store"
        self._send_bytes(data, content_type=ctype, extra=headers)

    def _proxy(self, path):
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(length) if length else None
        query = self.path.split("?", 1)[1] if "?" in self.path else ""
        target = UPSTREAM + path + (("?" + query) if query else "")
        headers = {}
        for key, value in self.headers.items():
            if key.lower() not in HOP_HEADERS:
                headers[key] = value
        headers["Host"] = self.headers.get("Host", "app.lokal.or.id")
        headers["X-Forwarded-Proto"] = self.headers.get("X-Forwarded-Proto", "https")
        headers["X-Forwarded-Host"] = headers["Host"]
        req = urllib.request.Request(target, data=body, headers=headers, method=self.command)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                status = resp.status
                response_headers = dict(resp.headers.items())
        except urllib.error.HTTPError as exc:
            data = exc.read()
            status = exc.code
            response_headers = dict(exc.headers.items())
        except Exception as exc:  # pragma: no cover - jaringan lokal
            self._send_bytes(("Upstream error: %s" % exc).encode(), status=502)
            return
        sent = {}
        for key, value in response_headers.items():
            low = key.lower()
            if low in HOP_HEADERS or low in ("content-encoding", "content-length"):
                continue
            if low == "location" and value.startswith(UPSTREAM):
                value = value.replace(UPSTREAM, "", 1)
            sent[key] = value
        self._send_bytes(data, status=status,
                         content_type=response_headers.get("Content-Type", "application/octet-stream"),
                         extra=sent)

    def _handle_quote(self, path):
        """Quote endpoint untuk teater 3D; menggantikan rute yang tidak ada di Odoo."""
        try:
            if path == "/alkaff/api/quote" and self.command == "POST":
                self._send_json(quote_create(_body_object(self._read_body())))
                return
            match = _QUOTE_ID_RE.match(path)
            if match and self.command == "GET":
                found = quote_read(match.group(1))
                if found is None:
                    self._send_json({"error": "Quotation tidak ditemukan"}, status=404)
                else:
                    self._send_json(found)
                return
        except ControlError as exc:
            self.close_connection = True
            self._send_json({"error": exc.error}, status=exc.status)
            return
        self._send_json({"error": "method tidak diizinkan"}, status=405)

    def _handle_control(self, path, parsed):
        if not ALKAFF_CONTROL_ENABLED:
            self._send_json({"error": "bus kontrol dinonaktifkan"}, status=404)
            return
        params = urllib.parse.parse_qs(parsed.query)
        channel = (params.get("channel") or ["live"])[0]
        try:
            if path == "/alkaff/control":
                if self.command == "POST":
                    payload = control_append(channel, _body_object(self._read_body()))
                elif self.command == "GET":
                    payload = control_poll(
                        channel,
                        (params.get("since") or ["-1"])[0],
                        (params.get("limit") or ["40"])[0],
                    )
                else:
                    self._send_json({"error": "method tidak diizinkan"}, status=405)
                    return
            elif path == "/alkaff/control/state":
                if self.command == "POST":
                    payload = control_publish(channel, _body_object(self._read_body()))
                elif self.command == "GET":
                    payload = control_read(channel)
                else:
                    self._send_json({"error": "method tidak diizinkan"}, status=405)
                    return
            else:  # pragma: no cover - dipanggil hanya untuk dua path di atas
                self._send_json({"error": "tidak ditemukan"}, status=404)
                return
        except ControlError as exc:
            # Body bisa belum terbaca (validasi channel/method/ukuran):
            # tutup koneksi agar HTTP/1.1 keep-alive tidak bergeser.
            self.close_connection = True
            self._send_json({"error": exc.error}, status=exc.status)
            return
        self._send_json(payload)

    def _handle(self):
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"
        if ALKAFF_CONTROL_ENABLED and path in ("/alkaff/control", "/alkaff/control/state"):
            self._handle_control(path, parsed)
            return
        if path == "/alkaff/api/capabilities":
            # Statis: tidak boleh jatuh ke _proxy() (/alkaff/api/*) atau aktifkan
            # connector/antrian LIVE untuk Alkaff.
            if self.command in ("GET", "HEAD"):
                self._send_json(alkaff_capabilities())
            else:
                self._send_json({"error": "method tidak diizinkan"}, status=405)
            return
        if path == "/alkaff/api/quote" or _QUOTE_ID_RE.match(path):
            self._handle_quote(path)
            return
        filepath = safe_path(parsed.path)
        if filepath and os.path.isfile(filepath):
            self._serve_file(filepath)
            return
        if is_proxy_path(path):
            self._proxy(parsed.path)
            return
        if filepath and os.path.isdir(filepath):
            index = os.path.join(filepath, "index.html")
            if os.path.isfile(index):
                self._serve_file(index)
                return
        # Quotation memakai path /quote/<id>; engine yang sama menyajikan quote.html.
        if re.fullmatch(r"/quote/[A-Za-z0-9_-]+", path):
            quote_page = os.path.join(WWW, "quote.html")
            if os.path.isfile(quote_page):
                self._serve_file(quote_page)
                return
        self._serve_file(os.path.join(WWW, "index.html"))

    do_GET = _handle
    do_HEAD = _handle
    do_POST = _handle
    do_PUT = _handle
    do_PATCH = _handle
    do_DELETE = _handle
    do_OPTIONS = _handle


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    if not os.path.isfile(os.path.join(WWW, "index.html")):
        raise SystemExit("index.html belum ada di %s" % WWW)
    with Server(("127.0.0.1", PORT), Handler) as httpd:
        sys.stderr.write(
            "Web listening on 127.0.0.1:%d (www=%s, upstream=%s, control=%s, state=%s)\n"
            % (PORT, WWW, UPSTREAM,
               "on" if ALKAFF_CONTROL_ENABLED else "off", ALKAFF_CONTROL_STATE)
        )
        httpd.serve_forever()
