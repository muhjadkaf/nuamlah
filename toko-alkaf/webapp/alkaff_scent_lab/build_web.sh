#!/usr/bin/env bash
# Build Flutter Web dengan nomor build unik.
#
# Nomor build ditulis ke version.json dan dipakai theater sebagai query string
# pada asset (plate JPG + narasi MP3). Dengan begitu Opera/tablet/PC tidak
# perlu hard refresh saat build baru di-deploy.
set -euo pipefail

cd "$(dirname "$0")"
STAMP="$(date +%s)"
FLUTTER="${FLUTTER:-/home/mintbag/flutter-sdk/bin/flutter}"

"$FLUTTER" build web --release --no-wasm-dry-run --build-number="$STAMP"

# Theater mem-polling version.json untuk reload otomatis setelah build baru.
printf '{"build_number":"%s"}\n' "$STAMP" > build/web/version.json

# Cache-buster shell Flutter: HP tanpa hard refresh tetap mengambil main.dart.js
# dan flutter_bootstrap.js yang baru setelah build.
sed -i "s|src=\"flutter_bootstrap.js\"|src=\"flutter_bootstrap.js?v=$STAMP\"|" build/web/index.html
sed -i "s|\"main.dart.js\"|\"main.dart.js?v=$STAMP\"|g" build/web/flutter_bootstrap.js

echo "BUILD_NUMBER=$STAMP"
