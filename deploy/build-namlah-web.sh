#!/usr/bin/env bash
# Build Flutter web Namlah untuk https://namlah.lokal.or.id/app/.
#
# Modul Odoo `namlah_web` menyajikan build ini di /app dan hanya pada host
# namlah.lokal.or.id. Karena itu base-href wajib /app/ (bukan /) agar aset
# diminta dari /app/assets/... dan tidak jatuh ke route Odoo lain.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLUTTER="${FLUTTER:-/path/to/flutter-sdk/bin/flutter}"
APP="$REPO_ROOT/apps/namlah_app"
DEST="${NAMLAH_WEB_ROOT:-$APP/build/namlah_web}"
ORIGIN="${NAMLAH_WEB_ORIGIN:-https://namlah.lokal.or.id}"

cd "$APP"
"$FLUTTER" build web --release \
  --base-href /app/ \
  --target lib/main.dart \
  --dart-define="NAMLAH_API_BASE=$ORIGIN" \
  --dart-define="LOKALMART_API_BASE=$ORIGIN"

rm -rf "$DEST"
mkdir -p "$DEST"
cp -a "$APP/build/web/." "$DEST/"
echo "Build siap di $DEST"
