#!/usr/bin/env python3
"""Smoke test alur write per role menggunakan akun uji di DB `nml`.

Skrip stdlib saja. Kredensial dibaca dari environment variable
`NAMLAH_QA_PASSWORD` (dan opsional `NAMLAH_SMOKE_BASE`), tidak pernah dicetak
atau ditulis ke laporan. Login dilakukan per akun dengan CookieJar terpisah.

Akun uji yang dipakai ( dibuat 2026-11-27 ):
- `uji_ratu` (ratu, koloni_kaliwates)
- `uji_kasir` (kasir, koloni_kaliwates; kursus onboarding już ditandai completed)
- `uji_surveyor` (surveyor, koloni_kaliwates)
- `uji_driver` (ojek, koloni_kaliwates)

Contoh::

    NAMLAH_QA_PASSWORD=<dari secret store> \
      python3 scripts/smoke_write_roles.py --out Docs/MENU-WRITE-2026-11-27.md
"""

from __future__ import annotations

import argparse
import datetime
import http.cookiejar
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "Docs" / "MENU-WRITE-2026-11-27.md"
TIMEOUT = 20
MAX_BYTES = 4 * 1024 * 1024
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
MARK = "[UJI 2026-11-27]"

ROLES = [
    ("uji_ratu", "ratu"),
    ("uji_kasir", "kasir"),
    ("uji_surveyor", "surveyor"),
    ("uji_driver", "ojek"),
]


def env_required(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        print(f"Environment variable {name} wajib diisi.", file=sys.stderr)
        raise SystemExit(2)
    return value


def buat_opener() -> urllib.request.OpenerDirector:
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def kirim(base: str, method: str, path: str, body: dict | None, opener, origin: str):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"User-Agent": USER_AGENT, "Origin": origin, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            http, raw = resp.status, resp.read(MAX_BYTES)
    except urllib.error.HTTPError as exc:
        http, raw = exc.code, exc.read(MAX_BYTES)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        print(f"  GAGAL jaringan: {type(exc).__name__}", file=sys.stderr)
        return 0, None
    try:
        return http, json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return http, None


def sukses(payload: object) -> bool:
    return isinstance(payload, dict) and payload.get("ok") is True


def ringkas(payload: object) -> str:
    if not isinstance(payload, dict):
        return "bukan JSON"
    if payload.get("ok") is True:
        return "ok=true"
    return f"error={str(payload.get('error') or '')[:120]}"


def jalankan(base: str, origin: str, login: str, password: str) -> list[dict]:
    hasil: list[dict] = []

    def catat(nama: str, method: str, path: str, body: dict | None, opener,
              ok_expected: bool = True, http_expected: int = 200):
        http, payload = kirim(base, method, path, body, opener, origin)
        ok = sukses(payload) if ok_expected else (not sukses(payload))
        status = "OK" if (http == http_expected and ok) else "GAGAL"
        hasil.append({
            "nama": nama, "method": method, "path": path,
            "http": http, "ok": ok, "status": status, "detail": ringkas(payload),
        })
        print(f"  {nama}: {method} {path} | {http} | {status}")
        return payload

    opener = buat_opener()
    http, payload = kirim(base, "POST", "/api/auth/login",
                          {"login": login, "password": password}, opener, origin)
    if http != 200 or not sukses(payload):
        hasil.append({
            "nama": "Login", "method": "POST", "path": "/api/auth/login",
            "http": http, "ok": False, "status": "GAGAL", "detail": ringkas(payload),
        })
        print(f"  Login GAGAL (http={http})")
        return hasil
    print(f"  Login OK ({login})")
    hasil.append({
        "nama": "Login", "method": "POST", "path": "/api/auth/login",
        "http": http, "ok": True, "status": "OK", "detail": "ok=true",
    })

    ident = catat("Identitas", "GET", "/api/auth/identity", None, opener)
    role = (ident or {}).get("roleCode", "") if isinstance(ident, dict) else ""

    if login == "uji_ratu":
        catat("Submit produk (ratu)", "POST", "/api/products/submissions", {
            "kind": "survey", "name": f"{MARK} Ratu", "price": 25000,
            "storePartnerId": 6,
        }, opener)
        # Gate baru: Ratu koloni kaliwates bukan Ratu koloni MEGA -> 403.
        catat("Kurasi Mega gate (negatif)", "GET", "/api/koloni/mega-picks", None,
              opener, ok_expected=False, http_expected=403)

    elif login == "uji_kasir":
        contact = catat("Buat kontak pembeli", "POST", "/api/cashier/contacts", {
            "name": f"{MARK} Pembeli", "phone": "081234567899",
            "address": "Jl. Uji Smoke", "latitude": -8.18, "longitude": 112.0,
        }, opener)
        contact_id = None
        if isinstance(contact, dict):
            try:
                contact_id = int(((contact.get("contact") or {}).get("id")) or 0)
            except (TypeError, ValueError):
                contact_id = 0
        if contact_id:
            catat("Ubah kontak pembeli", "PUT", f"/api/cashier/contacts/{contact_id}", {
                "name": f"{MARK} Pembeli Diubah", "phone": "081234567898",
            }, opener)
        else:
            hasil.append({
                "nama": "Ubah kontak pembeli", "method": "PUT",
                "path": "/api/cashier/contacts/<id>", "http": 0, "ok": False,
                "status": "GAGAL", "detail": "id kontak tidak tersedia",
            })

    elif login == "uji_surveyor":
        catat("Submit produk (surveyor)", "POST", "/api/products/submissions", {
            "kind": "survey", "name": f"{MARK} Surveyor", "price": 27000,
            "storePartnerId": 6,
        }, opener)

    elif login == "uji_driver":
        catat("Simpan profil driver", "POST", "/api/transport/profile", {
            "vehicleType": "motor", "vehiclePlate": "UJI-2026",
            "vehicleColor": "hitam", "phone": "081234567897",
        }, opener)
        catat("Peta trip", "GET", "/api/transport/map", None, opener)
        # Matikan status online: aman, tidak mengirim WA / membuat trip.
        catat("GPS nonaktif", "POST", "/api/transport/gps", {"active": False}, opener)

    return hasil


def tulis_laporan(out: Path, base: str, hasil_per_role: dict[str, list[dict]]) -> None:
    tanggal = datetime.date.today().isoformat()
    baris = [
        "# Smoke Test Alur Write per Role — Namlah",
        "",
        f"> Tanggal: {tanggal}. Baseline: `{base}`. Akun uji dibuat 2026-11-27 di DB `nml`.",
        "> Kredensial tidak dicatat. Label `teruji sebagian` tetap dipakai:",
        "> hasil ini membuktikan alur write untuk akun uji tertentu, bukan seluruh alur produksi.",
        "",
    ]
    total_ok = total = 0
    for login, items in hasil_per_role.items():
        lolos = sum(1 for x in items if x["status"] == "OK")
        total_ok += lolos
        total += len(items)
        baris += [
            f"## {login}",
            "",
            f"Hasil: **{lolos}/{len(items)} OK**.",
            "",
            "| Uji | Method | Path | HTTP | Status | Keterangan |",
            "| --- | --- | --- | ---: | --- | --- |",
        ]
        for x in items:
            baris.append(
                f"| {x['nama']} | `{x['method']}` | `{x['path']}` | {x['http']} | "
                f"{x['status']} | {x['detail']} |"
            )
        baris.append("")
    baris += [
        "## Ringkasan",
        "",
        f"**{total_ok}/{total} langkah OK.**",
        "",
        "- Data uji diberi prefix `[UJI 2026-11-27]` agar mudah dibersihkan.",
        "- Gate Kurasi Mega diuji secara negatif: Ratu koloni `koloni_kaliwates` ditolak 403.",
        "- Tidak ada pemesanan tiket, pembayaran, atau notifikasi WhatsApp yang dikirim.",
        "- Status Produk yang dibuat tetap `pending` dan perlu Kurasi bila ingin dipakai.",
        "",
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(baris), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test write per role (akun uji).")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Path laporan Markdown.")
    args = parser.parse_args()

    base = os.environ.get("NAMLAH_SMOKE_BASE", "http://127.0.0.1:8071").rstrip("/")
    origin = urllib.parse.urlsplit(base)._replace(path="", query="", fragment="").geturl()
    password = env_required("NAMLAH_QA_PASSWORD")

    hasil_per_role: dict[str, list[dict]] = {}
    for login, role in ROLES:
        print(f"== {login} ({role}) ==")
        hasil_per_role[login] = jalankan(base, origin, login, password)

    out = Path(args.out).expanduser()
    if not out.is_absolute():
        out = ROOT / out
    tulis_laporan(out, base, hasil_per_role)
    print(f"Laporan: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    total = sum(1 for v in hasil_per_role.values() for x in v)
    lolos = sum(1 for v in hasil_per_role.values() for x in v if x["status"] == "OK")
    print(f"Ringkasan: {lolos}/{total} langkah OK")
    return 0 if lolos == total else 1


if __name__ == "__main__":
    sys.exit(main())
