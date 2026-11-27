#!/usr/bin/env python3
"""Smoke test read-only untuk endpoint menu Namlah lewat web app.

Skrip stdlib saja. Login sekali (cookie disimpan di CookieJar), lalu GET semua
endpoint yang tercantum di ENDPOINTS. Tidak ada penulisan data: hanya GET
kecuali POST /api/auth/login untuk uji guard origin.

Kredensial dibaca dari environment variable NAMLAH_SMOKE_LOGIN dan
NAMLAH_SMOKE_PASSWORD; tidak pernah dicetak atau ditulis ke laporan.

Jalankan dari direktori mana pun::

    NAMLAH_SMOKE_LOGIN=<login> NAMLAH_SMOKE_PASSWORD=<dari secret store> \
      python3 scripts/smoke_menus.py --out Docs/MENU-SMOKE-2026-11-27.md
"""

from __future__ import annotations

import argparse
import datetime
import http.cookiejar
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "Docs" / "MENU-SMOKE-2026-11-27.md"
TIMEOUT = 20
MAX_BYTES = 4 * 1024 * 1024

# Cloudflare menolak User-Agent bawaan urllib (error 1010), jadi pakai UA browser.
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
ORIGIN_JAHAT = "https://jahat.example"

ENDPOINTS = [
    "/api/odoo/health",
    "/api/auth/session",
    "/api/auth/identity",
    "/api/admin/stats",
    "/api/beranda/notifications",
    "/api/kpi/detail",
    "/api/catalog/categories",
    "/api/catalog/products?q=kopi",
    "/api/colonies",
    "/api/koloni/kanban",
    "/api/koloni/members",
    "/api/koloni/network",
    "/api/koloni/roles",
    "/api/products/submissions",
    "/api/kurasi/queue",
    "/api/activity/koloni",
    "/api/tasks/stages",
    "/api/cashier/orders",
    "/api/cashier/contacts",
    "/api/admin/authenticator/status",
    "/api/whatsapp/logs",
    "/api/iot/sites",
    "/api/pustaka/categories",
    "/api/pustaka/books",
    "/api/qr/categories",
    "/api/qr",
    "/api/trace/summary",
    "/api/trace/batches",
    "/api/trace/units",
    "/api/trace/partners",
    "/api/wallet",
    "/api/wallet/history",
    "/api/wallet/topups",
    "/api/discuss/channels",
    "/api/blog/posts",
    "/api/forum/spaces",
    "/api/forum/posts",
    "/api/umkm/map-points",
    "/api/partners/locations",
    "/api/transport/profile",
    "/api/transport/history",
    "/api/jastip/public",
    "/api/social/unread",
    "/api/cs/contacts",
    "/api/roles",
    "/api/identity/card",
]

SAFE_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,39}$")
SENSITIVE_KEY = re.compile(
    r"token|secret|password|passwd|cookie|session|credential|authorization|private",
    re.IGNORECASE,
)


def minta_env(nama: str) -> str:
    nilai = os.environ.get(nama, "")
    if not nilai:
        print(f"Environment variable {nama} belum diisi.", file=sys.stderr)
        raise SystemExit(1)
    return nilai


def buat_opener(dengan_cookie: bool):
    if dengan_cookie:
        return urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
    return urllib.request.build_opener()


def post_login(base: str, origin: str, login: str, password: str, opener) -> tuple[int, object]:
    """Kirim login; kembalikan (http, payload). Body tidak pernah dicetak."""
    data = json.dumps({"login": login, "password": password}).encode("utf-8")
    req = urllib.request.Request(
        base + "/api/auth/login",
        data=data,
        headers={
            "User-Agent": USER_AGENT,
            "Origin": origin,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            http, raw = resp.status, resp.read(MAX_BYTES)
    except urllib.error.HTTPError as exc:
        http, raw = exc.code, exc.read(MAX_BYTES)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        print(f"Login gagal (jaringan: {type(exc).__name__}).", file=sys.stderr)
        return 0, None
    try:
        return http, json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return http, None


def ok_payload(payload: object) -> bool | None:
    if isinstance(payload, dict) and isinstance(payload.get("ok"), bool):
        return payload["ok"]
    return None


def format_ok(payload: object) -> str:
    nilai = ok_payload(payload)
    if nilai is True:
        return "true"
    if nilai is False:
        return "false"
    return "-"


def ringkasan(payload: object) -> str:
    """Hitung field list utama; hanya nama field dan jumlah yang dikeluarkan."""
    if isinstance(payload, list):
        return f"list={len(payload)}"
    if not isinstance(payload, dict):
        return "-"

    ditemukan: list[tuple[str, int]] = []

    def kumpulkan(obj: object, awalan: str, kedalaman: int) -> None:
        if not isinstance(obj, dict) or kedalaman > 2:
            return
        for kunci, nilai in obj.items():
            if (
                not isinstance(kunci, str)
                or not SAFE_KEY.fullmatch(kunci)
                or SENSITIVE_KEY.search(kunci)
            ):
                continue
            label = f"{awalan}{kunci}"
            if isinstance(nilai, list):
                ditemukan.append((label, len(nilai)))
            elif isinstance(nilai, dict) and kedalaman < 2:
                kumpulkan(nilai, label + ".", kedalaman + 1)

    kumpulkan(payload, "", 0)
    if not ditemukan:
        return "-"
    ditemukan.sort(key=lambda item: (-item[1], item[0]))
    return ", ".join(f"{nama}={jumlah}" for nama, jumlah in ditemukan[:3])


def identitas_sesi(base: str, origin: str, opener) -> dict:
    """Ambil roleCode/koloniCode untuk query read-only; nilainya tidak dicetak."""
    req = urllib.request.Request(
        base + "/api/auth/identity",
        headers={"User-Agent": USER_AGENT, "Origin": origin, "Accept": "application/json"},
        method="GET",
    )
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            payload = json.loads(resp.read(MAX_BYTES).decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError, UnicodeDecodeError):
        return {}
    if not isinstance(payload, dict):
        return {}
    return {
        k: v
        for k in ("roleCode", "koloniCode")
        if isinstance((v := payload.get(k)), str)
    }


def daftar_endpoint(identitas: dict) -> list[tuple[str, str]]:
    """Kembalikan (endpoint request, label aman untuk output)."""
    daftar = []
    for endpoint in ENDPOINTS:
        label = endpoint
        if endpoint == "/api/kpi/detail":
            endpoint += "?kind=koloni"
            label = endpoint
        elif endpoint == "/api/koloni/kanban" and identitas.get("koloniCode"):
            kode = urllib.parse.quote(identitas["koloniCode"], safe="")
            endpoint += f"?koloniCode={kode}"
            label = "/api/koloni/kanban?koloniCode=<koloni sesi>"
        daftar.append((endpoint, label))
    return daftar


def klasifikasi(http: int, ok: bool | None) -> str:
    if http in (401, 403):
        return "AKSES"
    if http == 404:
        return "DATA"
    if 200 <= http < 300 and ok is not False:
        return "OK"
    return "GAGAL"


def get_endpoint(base: str, origin: str, endpoint: str, opener, label: str = "") -> dict:
    req = urllib.request.Request(
        base + endpoint,
        headers={
            "User-Agent": USER_AGENT,
            "Origin": origin,
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            http, raw = resp.status, resp.read(MAX_BYTES)
    except urllib.error.HTTPError as exc:
        http, raw = exc.code, exc.read(MAX_BYTES)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {
            "endpoint": label or endpoint,
            "http": 0,
            "ok": "-",
            "ringkasan": "-",
            "status": "GAGAL",
            "kesalahan": type(exc).__name__,
        }
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        payload = None
    ok = ok_payload(payload)
    return {
        "endpoint": label or endpoint,
        "http": http,
        "ok": format_ok(payload),
        "ringkasan": ringkasan(payload),
        "status": klasifikasi(http, ok),
        "kesalahan": "",
    }


def tulis_laporan(
    out: Path,
    base: str,
    akun: str,
    hasil: list[dict],
    origin_hasil: dict,
    jumlah: dict[str, int],
) -> None:
    waktu = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    tanggal = datetime.date.today().isoformat()
    baris: list[str] = [
        "# Smoke Test Menu Namlah — 2026-11-27",
        "",
        f"> Tanggal: {tanggal} ({waktu})  ",
        f"> Base URL: `{base}` (proxy `/api/` ke Odoo `nml` di `127.0.0.1:8071`)  ",
        f"> Akun yang dipakai: `{akun}`  ",
        "> Kredensial dibaca dari environment variable dan tidak disimpan di sini.  ",
        "> Batasan: hanya akun admin yang diuji. Menu khusus ratu, kasir, surveyor, dan driver "
        "belum diuji. Endpoint yang bergantung seed/ID koloni dapat berstatus `DATA` (404). "
        "Query read-only `?kind=koloni` dan `?koloniCode=<koloni sesi>` ditambahkan sesuai "
        "kontrak endpoint.",
        "",
        "## Ringkasan",
        "",
        "| Status | Jumlah |",
        "| --- | ---: |",
    ]
    for status in ("OK", "AKSES", "DATA", "GAGAL"):
        baris.append(f"| {status} | {jumlah[status]} |")
    baris += [
        f"| **Total endpoint** | **{len(hasil)}** |",
        "",
        "Arti status: `OK` = 2xx dan `ok` bukan false; `AKSES` = 401/403 (perlu role/koloni lain); "
        "`DATA` = 404 (perlu seed/ID); `GAGAL` = 5xx atau error lain.",
        "",
        "## Hasil endpoint",
        "",
        "| Endpoint | HTTP | ok | Ringkasan aman | Status |",
        "| --- | ---: | --- | --- | --- |",
    ]
    for item in hasil:
        ringkasan_sel = item["ringkasan"].replace("|", "/")
        if item["kesalahan"]:
            ringkasan_sel = f"error={item['kesalahan']}"
        baris.append(
            f"| `GET {item['endpoint']}` | {item['http']} | {item['ok']} | "
            f"{ringkasan_sel} | {item['status']} |"
        )

    baris += [
        "",
        "## Uji origin jahat",
        "",
        f"`POST /api/auth/login` dengan `Origin: {ORIGIN_JAHAT}` "
        "(opener tanpa cookie): "
        f"HTTP **{origin_hasil['http']}**, `ok={origin_hasil['ok']}` → "
        f"**{origin_hasil['status']}**"
        + (" (ditolak oleh guard origin)." if origin_hasil["status"] == "OK"
           else " (guard tidak berperilaku seperti diharapkan)."),
        "",
        "## Kesimpulan",
        "",
        f"Dari {len(hasil)} endpoint read-only: {jumlah['OK']} OK, {jumlah['AKSES']} AKSES, "
        f"{jumlah['DATA']} DATA, {jumlah['GAGAL']} GAGAL. "
        + (
            "Tidak ada endpoint dengan status GAGAL. "
            if jumlah["GAGAL"] == 0
            else "Endpoint dengan status GAGAL perlu ditindaklanjuti (lihat tabel). "
        )
        + (
            "Guard origin menolak permintaan login dari origin jahat."
            if origin_hasil["status"] == "OK"
            else "Guard origin perlu diperiksa."
        )
        + " Status AKSES/DATA bukan kegagalan aplikasi, melainkan batas akun dan data uji.",
        "",
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(baris), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test endpoint menu Namlah (read-only).")
    parser.add_argument(
        "--out",
        default=str(DEFAULT_OUT),
        help="Path laporan Markdown (relatif terhadap root repo bila tidak absolut).",
    )
    args = parser.parse_args()

    out = Path(args.out).expanduser()
    if not out.is_absolute():
        out = ROOT / out

    base = os.environ.get("NAMLAH_SMOKE_BASE", "https://app.lokal.or.id").rstrip("/")
    origin = urllib.parse.urlsplit(base)._replace(path="", query="", fragment="").geturl()
    login = minta_env("NAMLAH_SMOKE_LOGIN")
    password = minta_env("NAMLAH_SMOKE_PASSWORD")

    opener = buat_opener(dengan_cookie=True)
    http, payload = post_login(base, origin, login, password, opener)
    if http < 200 or http >= 300 or ok_payload(payload) is not True:
        print(f"Login gagal (http={http}); laporan tidak dibuat.", file=sys.stderr)
        return 1
    print(f"Login: OK (http={http})")

    identitas = identitas_sesi(base, origin, opener)
    hasil = [
        get_endpoint(base, origin, ep, opener, label)
        for ep, label in daftar_endpoint(identitas)
    ]
    for item in hasil:
        print(
            f"GET {item['endpoint']} | {item['http']} | {item['ok']} | "
            f"{item['ringkasan']} | {item['status']}"
        )

    origin_hasil = post_login(
        base, ORIGIN_JAHAT, login, password, buat_opener(dengan_cookie=False)
    )
    origin_item = {
        "http": origin_hasil[0],
        "ok": format_ok(origin_hasil[1]),
        "status": "OK" if origin_hasil[0] == 403 else "GAGAL",
    }
    print(
        f"POST /api/auth/login Origin={ORIGIN_JAHAT} | {origin_item['http']} | "
        f"{origin_item['ok']} | {origin_item['status']}"
    )

    jumlah = {status: 0 for status in ("OK", "AKSES", "DATA", "GAGAL")}
    for item in hasil:
        jumlah[item["status"]] += 1
    print(
        "Ringkasan: "
        + " ".join(f"{status}={jumlah[status]}" for status in ("OK", "AKSES", "DATA", "GAGAL"))
    )

    role_code = identitas.get("roleCode", "")
    label_role = {"admin": "administrator"}.get(role_code, role_code)
    akun = f"{login} (role {label_role or 'administrator'})"

    tulis_laporan(out, base, akun, hasil, origin_item, jumlah)
    print(f"Laporan: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
