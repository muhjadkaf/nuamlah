#!/usr/bin/env bash
# Jalankan tes Odoo Wave 1 di mesin lokal dengan DB `nml` (port 8071).
# Tidak menyentuh config asli, instance 8069, atau DB lain; tidak pernah drop DB.
set -euo pipefail
umask 077

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PY=/home/mintbag/odoo-dev/venv/bin/python
ODOO_ROOT=/home/mintbag/odoo-dev/odoo-20.0.post20261114
ADDONS="$REPO_ROOT/namlah-odoo-addons"
SRC_CONF=/home/mintbag/odoo-dev/odoo.conf
PGBIN=/home/mintbag/odoo-dev/venv/lib/python3.12/site-packages/pgserver/pginstall/bin
DB=nml
PORT=8071
CONF=/tmp/opencode/namlah-nml-test.conf

for path in "$PY" "$SRC_CONF" "$ODOO_ROOT/odoo" "$PGBIN/pg_isready"; do
    if [ ! -e "$path" ]; then
        echo "Tidak ditemukan: $path" >&2
        exit 1
    fi
done

read_conf() {
    "$PY" - "$SRC_CONF" "$1" <<'PY'
import configparser
import sys

c = configparser.ConfigParser(interpolation=None)
c.read(sys.argv[1])
print(c.get('options', sys.argv[2], fallback=''))
PY
}

# Rahasia hanya masuk environment; tidak dicetak dan tidak ditulis ke file.
export PGHOST PGUSER PGPASSWORD
PGHOST="$(read_conf db_host)"
PGUSER="$(read_conf db_user)"
PGPASSWORD="$(read_conf db_password)"

mkdir -p "$(dirname "$CONF")"
"$PY" - "$SRC_CONF" "$CONF" "$ADDONS" "$ODOO_ROOT" "$DB" "$PORT" <<'PY'
import configparser
import os
import sys

src, dst, addons, root, db, port = sys.argv[1:]
c = configparser.ConfigParser(interpolation=None)
c.read(src)
o = c['options']
# Buang kunci sensitif dan logfile: config turunan harus bebas rahasia.
for key in ('db_password', 'admin_passwd', 'logfile'):
    if key in o:
        del o[key]
o['addons_path'] = ','.join([
    os.path.join(root, 'odoo', 'addons'),
    os.path.join(root, 'addons'),
    addons,
])
o['db_name'] = db
o['db_filter'] = db
o['http_port'] = port
o['workers'] = '0'
with open(dst, 'w', encoding='utf-8') as fh:
    c.write(fh)
os.chmod(dst, 0o600)
PY

# Pastikan Postgres lokal tersedia. DB `nml` tidak di-drop / dihapus.
"$PGBIN/pg_isready" -h "$PGHOST" -U "$PGUSER" >/dev/null

cd "$ODOO_ROOT"
"$PY" -m odoo server -c "$CONF" -d "$DB" \
    -i namlah_pinjam,namlah_catalog,namlah_jastip,namlah_whatsapp,namlah_telegram \
    -u namlah_security,namlah_api,namlah_pinjam,namlah_catalog,namlah_jastip,namlah_whatsapp,namlah_telegram \
    --without-demo=True \
    --test-enable \
    --test-tags '/namlah_security,/namlah_api,/namlah_pinjam,/namlah_catalog,/namlah_jastip,/namlah_whatsapp,/namlah_telegram' \
    --stop-after-init --log-level=test
