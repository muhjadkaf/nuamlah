#!/usr/bin/env bash
# Build Flutter web Namlah untuk hostname app.lokal.or.id (same-origin API).
set -euo pipefail

FLUTTER=/home/mintbag/flutter-sdk/bin/flutter
APP=/home/mintbag/Desktop/NUAMLAH/namlah-work/apps/namlah_app
WWW=/home/mintbag/namlah-web/www
ORIGIN=https://app.lokal.or.id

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
