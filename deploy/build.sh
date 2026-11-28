#!/usr/bin/env bash
# Build Flutter web Namlah untuk hostname app.lokal.or.id (same-origin API).
# Untuk host namlah.lokal.or.id (/app via modul namlah_web), pakai
# deploy/build-namlah-web.sh karena base-href harus /app/.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLUTTER="${FLUTTER:-/path/to/flutter-sdk/bin/flutter}"
APP="$REPO_ROOT/apps/namlah_app"
WWW="${NAMLAH_WEB_WWW:-$REPO_ROOT/deploy/www}"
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
echo "Build siap di $WWW"
