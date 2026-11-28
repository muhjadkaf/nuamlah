#!/usr/bin/env bash
# Build Flutter web Namlah untuk hostname app.lokal.or.id (same-origin API).
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLUTTER="${FLUTTER:-/home/mintbag/flutter-sdk/bin/flutter}"
APP="$REPO_ROOT/apps/namlah_app"
WWW="${NAMLAH_WEB_WWW:-/home/mintbag/namlah-web/www}"
ORIGIN="${NAMLAH_WEB_ORIGIN:-https://app.lokal.or.id}"

cd "$APP"
"$FLUTTER" build web --release \
  --base-href / \
  --target lib/main.dart \
  --dart-define="NAMLAH_API_BASE=$ORIGIN" \
  --dart-define="LOKALMART_API_BASE=$ORIGIN"

rm -rf "$WWW"
mkdir -p "$WWW"
cp -a "$APP/build/web/." "$WWW/"

# main.dart.js tidak di-hash oleh Flutter. Beri query versi supaya CDN/proxy
# tidak menyajikan bundle lama setelah deploy.
MAIN_HASH="$(sha256sum "$WWW/main.dart.js" | cut -c1-12)"
BOOT_HASH="$(sha256sum "$WWW/flutter_bootstrap.js" | cut -c1-12)"
python3 - "$WWW" "$MAIN_HASH" "$BOOT_HASH" <<'PY'
import pathlib
import sys

www = pathlib.Path(sys.argv[1])
main_hash, boot_hash = sys.argv[2:]

bootstrap = www / 'flutter_bootstrap.js'
text = bootstrap.read_text()
old = '"mainJsPath":"main.dart.js"'
new = f'"mainJsPath":"main.dart.js?v={main_hash}"'
if old not in text:
    raise SystemExit('flutter_bootstrap.js: mainJsPath tidak ditemukan')
bootstrap.write_text(text.replace(old, new, 1))

index = www / 'index.html'
text = index.read_text()
old = 'src="flutter_bootstrap.js"'
new = f'src="flutter_bootstrap.js?v={boot_hash}"'
if old not in text:
    raise SystemExit('index.html: script flutter_bootstrap.js tidak ditemukan')
index.write_text(text.replace(old, new, 1))
PY

echo "Build siap di $WWW (main.dart.js?v=$MAIN_HASH)"
