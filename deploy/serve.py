#!/usr/bin/env python3
"""Server statis Flutter web + proxy same-origin ke Odoo nml (127.0.0.1:8071).

Dipakai oleh dua peran:

- Salinan kanonik di repo untuk deployment. Di host yang aktif,
  `namlah-web.service` (app.lokal.or.id) menjalankan
  `/home/mintbag/namlah-web/serve.py`, bukan file ini.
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
import hashlib
import http.server
import json
import math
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
# Bus kontrol tema SCENT berjalan di service theater Node (port 8089). Rute
# `/scent/control` dipetakan ke `/control` di upstream ini, seperti file live.
SCENT_UPSTREAM = os.environ.get("SCENT_WEB_UPSTREAM", "http://127.0.0.1:8089")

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
})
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


# ---------------------------------------------------------------------------
# Resep LIVE → produk Odoo → QR Namlah. Memanggil endpoint internal /api/*
# Namlah (bukan XML-RPC). Kredensial hanya dari environment server.
# ---------------------------------------------------------------------------

class RecipeError(Exception):
    def __init__(self, code, message, status=422):
        super().__init__(message)
        self.code = code
        self.status = status


class NamlahError(Exception):
    def __init__(self, code, message, status=502):
        super().__init__(message)
        self.code = code
        self.status = status


_RECIPE_ALIAS_RE = re.compile(r"^[A-Za-z0-9._-]{1,32}$")
_RECIPE_CLAIMS = (
    "24 jam", "bebas alergi", "afrodisiak", "menghangatkan tubuh",
    "formula produksi", "komposisi resmi", "gratis", "diskon",
    "auto-dm", "auto dm", "obat", "menyembuhkan", "dijamin",
    "halal tanpa bukti", "halal",
)
_RECIPE_BOTTLES = frozenset(("rollon", "spray", "usap"))
_RECIPE_INTENTS = frozenset(("auto", "existing", "custom"))
_NAMLAH_SESSION = {}
_NAMLAH_SESSION_LOCK = threading.RLock()
_NAMLAH_LOGIN_LOCK = threading.RLock()


def _recipe_text(value, max_len=200):
    return re.sub(r"\s+", " ", str(value if value is not None else "")).strip()[:max_len]


def _flatten_recipe_notes(notes):
    if isinstance(notes, list):
        values = notes
    elif isinstance(notes, dict):
        values = [item for value in notes.values()
                  for item in (value if isinstance(value, list) else [value])]
    else:
        values = [notes]
    return " · ".join(filter(None, (_recipe_text(item, 80) for item in values)))


def build_recipe(body):
    """Normalisasi resep penonton; pagar klaim dan opt-in nama ada di sini."""
    body = body if isinstance(body, dict) else {}
    alias = _recipe_text(body.get("alias") or body.get("userId") or body.get("username") or "viewer_demo", 32)
    if not _RECIPE_ALIAS_RE.match(alias):
        raise RecipeError("INVALID_ALIAS", "Alias harus 1-32 karakter A-Z, a-z, 0-9, titik, underscore, atau dash.")

    theme = _recipe_text(body.get("themeRef") or body.get("theme") or body.get("family"), 80)
    if not theme:
        raise RecipeError("MISSING_THEME", "Tema atau keluarga aroma wajib diisi.")

    notes = _flatten_recipe_notes(body.get("notesAman") if body.get("notesAman") is not None else body.get("notes"))
    if not notes:
        raise RecipeError("MISSING_NOTES", "Catatan aroma wajib diisi.")

    opt_in = body.get("consentOptIn") is True
    label = _recipe_text(body.get("labelName"), 32) if opt_in else ""
    product_name = _recipe_text(body.get("productName") or body.get("name"), 120)
    combined = " ".join(filter(None, (theme, notes, label, product_name))).lower()
    blocked = next((phrase for phrase in _RECIPE_CLAIMS if phrase in combined), None)
    if blocked:
        raise RecipeError("CLAIM_NOT_ALLOWED", 'Klaim tidak diizinkan: "%s".' % blocked)

    bottle_raw = _recipe_text(body.get("bottleType") or "spray", 16).lower()
    variant = _recipe_text(body.get("variant") or "EDP", 16).upper() or "EDP"
    intent = _recipe_text(body.get("intent") or "custom", 16).lower()
    price_raw = body.get("price")
    if price_raw in (None, ""):
        price = None
    else:
        try:
            price = float(price_raw)
        except (TypeError, ValueError):
            raise RecipeError("INVALID_PRICE", "Harga tidak valid.")
        if not math.isfinite(price) or price < 0:
            raise RecipeError("INVALID_PRICE", "Harga tidak valid.")

    return {
        "alias": alias,
        "themeRef": theme,
        "notesAman": notes,
        "bottleType": bottle_raw if bottle_raw in _RECIPE_BOTTLES else "spray",
        "variant": variant,
        "productRef": _recipe_text(body.get("productRef") or body.get("productId"), 64),
        "productName": product_name or theme,
        "family": _recipe_text(body.get("family"), 80),
        "labelName": label,
        "consentOptIn": opt_in,
        "intent": intent if intent in _RECIPE_INTENTS else "custom",
        "price": price,
        "quoteId": _recipe_text(body.get("quoteId"), 64),
    }


def _recipe_config():
    base = _recipe_text(os.environ.get("NAMLAH_BASE_URL") or "https://namlah.lokal.or.id", 500).rstrip("/")
    public_base = _recipe_text(os.environ.get("NAMLAH_PUBLIC_BASE_URL") or base, 500).rstrip("/")
    login = _recipe_text(os.environ.get("NAMLAH_LOGIN"), 120)
    password = os.environ.get("NAMLAH_PASSWORD") or ""
    store_raw = _recipe_text(os.environ.get("NAMLAH_STORE_PARTNER_ID"), 40)
    order_raw = _recipe_text(os.environ.get("NAMLAH_ORDER_URL"), 1000)
    category_raw = _recipe_text(os.environ.get("NAMLAH_QR_CATEGORY_ID"), 40)

    missing = [name for name, value in (
        ("NAMLAH_LOGIN", login), ("NAMLAH_PASSWORD", password),
        ("NAMLAH_STORE_PARTNER_ID", store_raw), ("NAMLAH_ORDER_URL", order_raw),
    ) if not value]
    if missing:
        raise NamlahError("NOT_CONFIGURED", "Konfigurasi Namlah belum lengkap: %s." % ", ".join(missing), 503)

    try:
        base_parts = urllib.parse.urlsplit(base)
        public_parts = urllib.parse.urlsplit(public_base)
        order_parts = urllib.parse.urlsplit(order_raw)
    except ValueError:
        raise NamlahError("NOT_CONFIGURED", "NAMLAH_BASE_URL/PUBLIC_URL/ORDER_URL bukan URL valid.", 503)
    if base_parts.scheme not in ("http", "https") or not base_parts.netloc:
        raise NamlahError("NOT_CONFIGURED", "NAMLAH_BASE_URL harus URL http/https.", 503)
    if public_parts.scheme not in ("http", "https") or not public_parts.netloc:
        raise NamlahError("NOT_CONFIGURED", "NAMLAH_PUBLIC_BASE_URL harus URL http/https.", 503)
    if order_parts.scheme not in ("http", "https") or not order_parts.netloc:
        raise NamlahError("NOT_CONFIGURED", "NAMLAH_ORDER_URL harus URL http/https.", 503)
    try:
        store_id = int(store_raw)
        category_id = int(category_raw) if category_raw else None
    except ValueError:
        raise NamlahError("NOT_CONFIGURED", "NAMLAH_STORE_PARTNER_ID/QR_CATEGORY_ID harus bilangan bulat.", 503)
    if store_id <= 0 or (category_id is not None and category_id <= 0):
        raise NamlahError("NOT_CONFIGURED", "NAMLAH_STORE_PARTNER_ID/QR_CATEGORY_ID harus positif.", 503)

    return {
        "base": base,
        "root": base + "/",
        "publicRoot": public_base + "/",
        "netloc": base_parts.netloc,
        "login": login,
        "password": password,
        "storePartnerId": store_id,
        "orderUrl": order_raw,
        "categoryId": category_id,
    }


def _namlah_call(cfg, path, method="GET", body=None, cookie=""):
    url = cfg["root"] + path.lstrip("/")
    payload = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    if cookie:
        headers["Cookie"] = cookie
    # Sengaja tidak mengirim Origin/Referer: klien non-browser diizinkan guard Namlah.
    req = urllib.request.Request(url, data=payload, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read()
            status = resp.status
            headers_out = resp.headers
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        status = exc.code
        headers_out = exc.headers
    except Exception:
        raise NamlahError("NAMLAH_OFFLINE", "Endpoint internal Namlah tidak dapat dihubungi.", 502)
    try:
        data = json.loads(raw.decode("utf-8")) if raw else {}
    except (UnicodeDecodeError, ValueError):
        data = {}
    return status, (data if isinstance(data, dict) else {}), headers_out


def _session_cookie(headers):
    lines = headers.get_all("Set-Cookie") if hasattr(headers, "get_all") else []
    if not lines:
        single = headers.get("Set-Cookie")
        lines = [single] if single else []
    pairs = []
    for line in lines:
        for match in re.finditer(r"(?:^|;\s*)(session_id|session_token)=([^;,\s]+)", str(line), re.I):
            pair = "%s=%s" % (match.group(1).lower(), match.group(2))
            if pair not in pairs:
                pairs.append(pair)
    return "; ".join(pairs)


def _namlah_session(cfg, force=False):
    key = (cfg["base"], cfg["login"])
    now = time.time()
    with _NAMLAH_SESSION_LOCK:
        cached = _NAMLAH_SESSION.get(key)
        if not force and cached and cached["expiresAt"] > now:
            return cached["cookie"]

    with _NAMLAH_LOGIN_LOCK:
        with _NAMLAH_SESSION_LOCK:
            cached = _NAMLAH_SESSION.get(key)
            if not force and cached and cached["expiresAt"] > now:
                return cached["cookie"]
        status, data, headers = _namlah_call(cfg, "/api/auth/login", "POST", {
            "login": cfg["login"], "password": cfg["password"],
        })
        if status != 200 or data.get("ok") is not True or data.get("authenticated") is not True:
            raise NamlahError("AUTH_FAILED", _recipe_text(data.get("error")) or "Login Namlah gagal.", 502)
        cookie = _session_cookie(headers)
        if not cookie:
            raise NamlahError("AUTH_FAILED", "Namlah tidak mengembalikan cookie sesi.", 502)
        with _NAMLAH_SESSION_LOCK:
            _NAMLAH_SESSION[key] = {"cookie": cookie, "expiresAt": now + 6 * 24 * 3600}
        return cookie


def _namlah_api(cfg, path, method, body, code):
    cookie = _namlah_session(cfg)
    status, data, _ = _namlah_call(cfg, path, method, body, cookie)
    if status == 401:
        key = (cfg["base"], cfg["login"])
        with _NAMLAH_SESSION_LOCK:
            _NAMLAH_SESSION.pop(key, None)
        cookie = _namlah_session(cfg, force=True)
        status, data, _ = _namlah_call(cfg, path, method, body, cookie)
    if status >= 400 or data.get("ok") is not True:
        message = _recipe_text(data.get("error"), 200) or ("Namlah API %s" % status)
        raise NamlahError("AUTH_FAILED" if status == 401 else code, message, 502)
    return data


def _recipe_sku(recipe):
    material = "|".join(str(recipe[key] or "") for key in (
        "themeRef", "notesAman", "bottleType", "variant", "productRef", "intent",
    ))
    return "SCENT-" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:12].upper()


def _recipe_product_name(recipe):
    base = recipe["productName"] or recipe["themeRef"]
    variant = recipe["variant"]
    if base.lower().endswith(variant.lower()):
        return base[:120]
    return ("%s · %s" % (base, variant))[:120]


def _recipe_product_notes(recipe, sku):
    parts = [
        "Resep otomatis Scent Theater.",
        # Username TikTok dipakai sebagai referensi internal Odoo, bukan label publik.
        "Username TikTok: @%s" % recipe["alias"],
        "Tema: %s" % recipe["themeRef"],
        "Aroma: %s" % recipe["notesAman"],
        "Bentuk: %s; varian: %s" % (recipe["bottleType"], recipe["variant"]),
    ]
    if recipe["consentOptIn"] and recipe["labelName"]:
        parts.append("Label: %s" % recipe["labelName"])
    if recipe["quoteId"]:
        parts.append("Quote: %s" % recipe["quoteId"])
    parts.append("SKU: %s" % sku)
    return "\n".join(parts)[:900]


def _recipe_qr_body(recipe):
    lines = [recipe["notesAman"], "%s · %s" % (recipe["bottleType"], recipe["variant"])]
    if recipe["consentOptIn"] and recipe["labelName"]:
        lines.append("Label: %s" % recipe["labelName"])
    lines.append("Buka halaman Namlah untuk memesan resep ini.")
    return "\n".join(lines)[:4000]


def _recipe_qr_url(cfg, value, code):
    # Odoo bisa mengembalikan host internal; pakai path /q/<kode> saja dan
    # petakan ke host publik Namlah supaya QR bisa dipindai penonton.
    try:
        parsed = urllib.parse.urlsplit(str(value or ""))
        if parsed.scheme in ("http", "https") and re.match(r"^/q/[^/]+/?$", parsed.path):
            return urllib.parse.urljoin(
                cfg["publicRoot"], parsed.path.lstrip("/") + (
                    ("?" + parsed.query) if parsed.query else ""
                )
            )
    except ValueError:
        pass
    return urllib.parse.urljoin(cfg["publicRoot"], "q/" + urllib.parse.quote(code, safe=""))


def recipe_create(body):
    """Buat produk + QR aktif via endpoint internal Namlah."""
    recipe = build_recipe(body)
    cfg = _recipe_config()
    sku = _recipe_sku(recipe)

    submission = _namlah_api(cfg, "/api/products/submissions", "POST", {
        "kind": "survey",
        "name": _recipe_product_name(recipe),
        "category": "Custom",
        "price": recipe["price"] if recipe["price"] is not None else 0,
        "storePartnerId": cfg["storePartnerId"],
        "sku": sku,
        "notes": _recipe_product_notes(recipe, sku),
    }, "PRODUCT_FAILED")
    submission_id = submission.get("id")
    if not submission_id:
        raise NamlahError("PRODUCT_FAILED", "Namlah tidak mengembalikan id submission.", 502)

    published = _namlah_api(
        cfg, "/api/products/submissions/%s" % urllib.parse.quote(str(submission_id), safe=""),
        "PATCH", {"action": "publish"}, "PRODUCT_FAILED")

    # QR sengaja tanpa productId: publish memberi product.product, /api/qr
    # memvalidasi productId sebagai product.template.
    qr_payload = {
        "name": ("QR %s" % sku)[:200],
        "kind": "custom",
        "status": "active",
        "title": ("Resep %s" % recipe["themeRef"])[:200],
        "body": _recipe_qr_body(recipe),
        "ctaLabel": "Pesan di Namlah",
        "ctaUrl": cfg["orderUrl"],
    }
    if cfg["categoryId"]:
        qr_payload["categoryId"] = cfg["categoryId"]
    qr = _namlah_api(cfg, "/api/qr", "POST", qr_payload, "QR_FAILED")
    item = qr.get("item") or {}
    code = _recipe_text(item.get("code"), 64)
    if not code:
        raise NamlahError("QR_FAILED", "Namlah tidak mengembalikan kode QR.", 502)

    return {
        "ok": True,
        "status": "created",
        "qrUrl": _recipe_qr_url(cfg, item.get("url"), code),
        "qrCode": code,
        "qrId": item.get("id"),
        "productId": published.get("productId"),
        "productRef": recipe["productRef"] or sku,
        "submissionId": submission_id,
        "recipe": {
            "themeRef": recipe["themeRef"],
            "notesAman": recipe["notesAman"],
            "bottleType": recipe["bottleType"],
            "variant": recipe["variant"],
            "labelName": recipe["labelName"],
            "intent": recipe["intent"],
            "quoteId": recipe["quoteId"],
        },
    }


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

    def _proxy(self, path, upstream=None, strip_prefix=None):
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(length) if length else None
        query = self.path.split("?", 1)[1] if "?" in self.path else ""
        upstream = upstream or UPSTREAM
        if strip_prefix and path.startswith(strip_prefix):
            path = "/" + path[len(strip_prefix):].lstrip("/")
        target = upstream + path + (("?" + query) if query else "")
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
            if low == "location" and value.startswith(upstream):
                value = value.replace(upstream, "", 1)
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

    def _handle_recipe(self):
        """Resep LIVE → produk + QR Namlah; menggantikan proxy /alkaff/api yang 404."""
        if self.command != "POST":
            self._send_json({"ok": False, "error": "METHOD_NOT_ALLOWED"}, status=405)
            return
        try:
            body = _body_object(self._read_body())
            self._send_json(recipe_create(body))
        except (RecipeError, NamlahError) as exc:
            self.close_connection = True
            self._send_json({"ok": False, "error": exc.code, "message": str(exc)}, status=exc.status)
        except ControlError as exc:
            self.close_connection = True
            self._send_json({"ok": False, "error": "BAD_REQUEST", "message": exc.error}, status=exc.status)
        except Exception:
            self.close_connection = True
            self._send_json({"ok": False, "error": "RECIPE_FAILED",
                             "message": "Resep gagal diproses."}, status=502)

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
        if path in ("/scent/control", "/scent/control/state"):
            self._proxy(path, SCENT_UPSTREAM, "/scent")
            return
        if ALKAFF_CONTROL_ENABLED and path in ("/alkaff/control", "/alkaff/control/state"):
            self._handle_control(path, parsed)
            return
        if path == "/alkaff/api/quote" or _QUOTE_ID_RE.match(path):
            self._handle_quote(path)
            return
        if path == "/alkaff/api/recipe":
            self._handle_recipe()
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
