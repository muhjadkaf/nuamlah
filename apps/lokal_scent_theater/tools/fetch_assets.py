#!/usr/bin/env python3
"""Unduh aset CC0 dari Poly Haven ke public/assets/polyhaven.

Sumber dan lisensi tercatat di ASSETS.md. Script ini idempoten: file yang sudah
ada dengan ukuran yang sama tidak diunduh ulang.

Usage:
    python tools/fetch_assets.py
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "assets" / "polyhaven"
API = "https://api.polyhaven.com/files/"
UA = {"User-Agent": "Mozilla/5.0 (LOKAL Scent Theater asset fetcher)"}

HDRIS = {"studio_small_09": [("hdri", "1k", "hdr")]}
TEXTURES = {
    "concrete_floor_02": [
        ("Diffuse", "1k", "jpg"),
        ("Rough", "1k", "jpg"),
        ("nor_gl", "1k", "jpg"),
    ]
}
MODELS = [
    "wine_bottles_01",
    "industrial_microscope",
    "modular_industrial_pipes_01",
]


def get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def download(url: str, target: Path, expected_size: int | None = None) -> str:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and (expected_size is None or target.stat().st_size == expected_size):
        return "cached"
    request = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
    if expected_size is not None and len(payload) != expected_size:
        raise RuntimeError(f"Ukuran tidak cocok untuk {target}: {len(payload)} != {expected_size}")
    target.write_bytes(payload)
    return f"{len(payload) / 1e6:.2f} MB"


def fetch_hdris() -> None:
    for asset, selections in HDRIS.items():
        files = get_json(API + asset)
        for kind, resolution, fmt in selections:
            item = files[kind][resolution][fmt]
            name = Path(item["url"]).name
            status = download(item["url"], OUT / "hdri" / name, item["size"])
            print(f"HDRI  {asset:26} {name:38} {status}")


def fetch_textures() -> None:
    for asset, selections in TEXTURES.items():
        files = get_json(API + asset)
        for kind, resolution, fmt in selections:
            item = files[kind][resolution][fmt]
            name = Path(item["url"]).name
            status = download(item["url"], OUT / "textures" / name, item["size"])
            print(f"TEX   {asset:26} {name:38} {status}")


def fetch_models() -> None:
    for asset in MODELS:
        files = get_json(API + asset)
        item = files["gltf"]["1k"]["gltf"]
        name = Path(item["url"]).name
        status = download(item["url"], OUT / "models" / asset / name, item["size"])
        print(f"GLTF  {asset:26} {name:38} {status}")
        for relative, child in item["include"].items():
            target = OUT / "models" / asset / relative
            status = download(child["url"], target, child["size"])
            print(f"      {'':26} {relative:38} {status}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fetch_hdris()
    fetch_textures()
    fetch_models()
    print("\nSelesai. Aset tersimpan di", OUT)


if __name__ == "__main__":
    main()
