#!/usr/bin/env python3
"""Seed idempotent katalog transportasi Namlah lewat `odoo shell`.

Contoh (tanpa kredensial — sesi/shell Odoo yang dipakai):

    SEED_MODE=dry-run odoo shell -d <db> --no-http < scripts/seed_transport_catalog.py
    SEED_MODE=write   odoo shell -d <db> --no-http < scripts/seed_transport_catalog.py

`SEED_MODE` juga menerima `--dry-run` / `--write`. Default: dry-run.
Data referensi ditulis global (`company_id=False`, `x_koloni_code` kosong).
"""
import hashlib
import json
import math
import os
import re
import sys
from datetime import date
from pathlib import Path

# Saat dijalankan lewat `odoo shell < script`, `__file__` tidak tersedia;
# fallback ke direktori kerja (root repo) bila perlu.
ROOT = Path(globals().get('__file__', str(Path.cwd() / 'scripts/seed_transport_catalog.py'))).resolve().parents[1]
DAY_MS = 86400000
LEGACY_DATE = date(2026, 11, 30)

ROUTE_SOURCE = 'Wikimedia Commons/ODbL-1.0'
ROUTE_LICENSE = 'ODbL-1.0'
# Nama berkas/data tercatat di apps/namlah_app/README.md (bagian Kredit).
ROUTE_URL = 'https://commons.wikimedia.org/wiki/Data:Jalur_Lintasan_Angkutan_Kota_Jember.map'
RAIL_SOURCE = 'GAPEKA 2025'
RAIL_URL = 'https://www.gapeka2025.com/api/v1'

MODE_RAW = globals().get('SEED_MODE') or os.environ.get('SEED_MODE') or 'dry-run'
_ARGV = list(sys.argv or [])
if '--write' in _ARGV:
    MODE_RAW = 'write'
elif '--dry-run' in _ARGV:
    MODE_RAW = 'dry-run'
MODE = 'write' if str(MODE_RAW).strip().lower().lstrip('-') == 'write' else 'dry-run'
WRITE = MODE == 'write'


# ------------------------------------------------------------------ sumber

def _find_asset(filename):
    """Cari aset di repo, abaikan direktori build hasil kompilasi Flutter."""
    direct = ROOT / 'apps/namlah_app/assets/data' / filename
    if direct.is_file():
        return direct
    candidates = [
        path for path in ROOT.rglob(filename)
        if 'build' not in path.parts and '.dart_tool' not in path.parts
    ]
    if not candidates:
        raise SystemExit('Sumber tidak ditemukan: %s' % filename)
    return sorted(candidates, key=lambda item: (len(item.parts), str(item)))[0]


DART_ROUTES = ROOT / 'packages/namlah_shared/lib/src/transport_routes.dart'
STATIONS_JSON = _find_asset('kai_stations.json')
TRAINS_JSON = _find_asset('kai_trains.json')
SOURCE_FILES = (DART_ROUTES, STATIONS_JSON, TRAINS_JSON)


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------- transformer

_ROUTE_RE = re.compile(
    r"AngkotRoute\(\s*code:\s*'((?:\\.|[^'])*)'\s*,\s*relation:\s*'((?:\\.|[^'])*)'\s*,"
    r"\s*color:\s*'((?:\\.|[^'])*)'\s*,\s*lines:\s*\["
)


def _dart_string(value):
    return (value or '').replace("\\'", "'").replace('\\n', '\n')


def parse_routes(text):
    """Parsing konstructor AngkotRoute tanpa mengeksekusi kode Dart."""
    rows = []
    for match in _ROUTE_RE.finditer(text):
        index = match.end() - 1
        depth = 0
        quote = None
        end = None
        while index < len(text):
            char = text[index]
            if quote:
                if char == '\\':
                    index += 2
                    continue
                if char == quote:
                    quote = None
            elif char in "'\"":
                quote = char
            elif char == '[':
                depth += 1
            elif char == ']':
                depth -= 1
                if depth == 0:
                    end = index
                    break
            index += 1
        if end is None:
            continue
        # Regex memakan '[' pembuka; bungkus kembali supaya menjadi JSON array.
        raw = text[match.end():end].strip().rstrip(',').strip()
        lines = json.loads('[' + raw + ']')
        rows.append({
            'code': _dart_string(match.group(1)),
            'relation': _dart_string(match.group(2)),
            'color': _dart_string(match.group(3)),
            'lines': lines,
        })
    return rows


def haversine_km(lat1, lng1, lat2, lng2):
    radius = 6371.0
    lat1, lng1, lat2, lng2 = [math.radians(float(v)) for v in (lat1, lng1, lat2, lng2)]
    dlat, dlng = lat2 - lat1, lng2 - lng1
    value = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 2 * radius * math.asin(min(1.0, math.sqrt(value)))


def route_distance_km(lines):
    """Rata-rata jarak semua arah, mengikuti `angkotRouteDistanceKm`."""
    if not lines:
        return 0.0
    total = 0.0
    for line in lines:
        for index in range(1, len(line)):
            total += haversine_km(line[index - 1][0], line[index - 1][1],
                                  line[index][0], line[index][1])
    return total / len(lines)


def route_values(row):
    code = row['code']
    is_akdp = code.upper().startswith('DAMRI')
    mode = 'akdp' if is_akdp else 'angkot'
    km = route_distance_km(row['lines'])
    minutes = int(min(600, max(1, math.ceil(km / (40 if is_akdp else 20) * 60))))
    fare = 15000 if is_akdp else 4000
    return {
        'x_code': code,
        'x_relation': row['relation'],
        'x_mode': mode,
        'x_color': row['color'],
        'x_lines_json': json.dumps(row['lines'], ensure_ascii=False, separators=(',', ':')),
        'x_distance_km_cache': round(km, 6),
        'x_duration_min_cache': minutes,
        'x_fare_estimate': fare,
        'x_source': ROUTE_SOURCE,
        'x_license': ROUTE_LICENSE,
        'x_source_url': ROUTE_URL,
        'x_active': True,
        'x_effective_from': False,
        'x_effective_to': LEGACY_DATE,
        'x_koloni_code': False,
        'company_id': False,
    }


def classify_train(name):
    """Kelas KA mengikuti `classifyKaiTrain` di kai_route.dart."""
    text = (name or '').lower()
    if text.startswith('commuter line') or text.startswith('ka feeder'):
        return 'commuter'
    if 'bandara' in text or 'airport' in text:
        return 'bandara'
    if text.startswith('argo') or 'taksaka' in text or 'sembrengan' in text:
        return 'eksekutif'
    return 'ekonomi'


# ------------------------------------------------------------------- upsert

class Stats:
    """Akumulator perubahan per model."""

    def __init__(self, label):
        self.label = label
        self.created = 0
        self.updated = 0
        self.unchanged = 0

    def add(self, action):
        setattr(self, action, getattr(self, action) + 1)

    @property
    def changes(self):
        return self.created + self.updated

    def report(self):
        prefix = 'WRITE' if WRITE else 'DRY-RUN'
        print('%s %-28s dibuat=%d diperbarui=%d tidak-berubah=%d perubahan=%d'
              % (prefix, self.label, self.created, self.updated, self.unchanged, self.changes))


def _same(current, wanted):
    if isinstance(wanted, float):
        return abs(float(current or 0.0) - wanted) < 1e-6
    # Many2one: bandingkan id, bukan objek recordset. Dua recordset yang
    # menunjuk ke baris yang sama tidak selalu dianggap sama oleh `==`.
    # Perlu dua arah karena nilai baru bisa berupa int id, sedangkan nilai
    # lama sudah berupa recordset (atau sebaliknya).
    if hasattr(wanted, 'id') or hasattr(current, 'id'):
        return getattr(current, 'id', current) == getattr(wanted, 'id', wanted)
    return current == wanted


def diff_values(record, values):
    return {key: value for key, value in values.items() if not _same(record[key], value)}


def apply_values(model, record, values, stats):
    if record is None:
        if WRITE:
            model.create(values)
        stats.add('created')
        return
    changes = diff_values(record, values)
    if changes:
        if WRITE:
            record.write(changes)
        stats.add('updated')
    else:
        stats.add('unchanged')


def commit(env, label):
    if not WRITE:
        return
    env.cr.commit()
    print('commit model: %s' % label)


# ------------------------------------------------------------------- runner

def seed(env):
    print('mode: %s' % MODE)
    for path in SOURCE_FILES:
        print('checksum %-20s %s' % (path.name, checksum(path)))

    dart_text = DART_ROUTES.read_text(encoding='utf-8')
    stations_data = json.loads(STATIONS_JSON.read_text(encoding='utf-8'))
    trains_data = json.loads(TRAINS_JSON.read_text(encoding='utf-8'))
    route_rows = parse_routes(dart_text)
    station_rows = stations_data['stations']
    train_rows = trains_data['trains']
    stop_count = sum(len(row['d']) for row in train_rows)
    print('sumber: rute=%d stasiun=%d kereta=%d perhentian=%d'
          % (len(route_rows), len(station_rows), len(train_rows), stop_count))

    if not route_rows or not station_rows or not train_rows:
        raise SystemExit('Sumber kosong; seed dibatalkan (fail closed).')

    # -------------------------------------------------- rute + aturan tarif
    route_model = env['x_namlah.transport.route']
    fare_model = env['x_namlah.transport.fare.rule']
    route_stats = Stats('transport.route')
    fare_stats = Stats('transport.fare.rule')
    existing_routes = {
        (row.x_code, row.x_mode): row
        for row in route_model.search([('x_source', '=', ROUTE_SOURCE)])
    }
    for row in route_rows:
        values = route_values(row)
        key = (values['x_code'], values['x_mode'])
        apply_values(route_model, existing_routes.get(key), values, route_stats)
    if WRITE:
        env.flush_all()  # Odoo 20: flush model-level sudah dihapus
    commit(env, 'transport.route')

    existing_fares = {
        (row.x_route_id.id, row.x_kind): row
        for row in fare_model.search([('x_source', '=', ROUTE_SOURCE)])
    }
    for row in route_rows:
        values = route_values(row)
        route = route_model.search([
            ('x_source', '=', ROUTE_SOURCE),
            ('x_code', '=', values['x_code']),
            ('x_mode', '=', values['x_mode']),
        ], limit=1)
        if not route:
            # dry-run: rute belum dibuat; hitung jumlah rule yang akan dibuat.
            apply_values(fare_model, None, {'x_kind': 'reference'}, fare_stats)
            continue
        fare_values = {
            'x_route_id': route.id,
            'x_kind': 'reference',
            'x_base': float(values['x_fare_estimate']),
            'x_per_km': 0.0,
            'x_min': float(values['x_fare_estimate']),
            'x_max': float(values['x_fare_estimate']),
            'x_currency': 'IDR',
            'x_estimate_only': True,
            'x_source': ROUTE_SOURCE,
            'x_effective_from': False,
            'x_effective_to': LEGACY_DATE,
            'x_koloni_code': False,
            'company_id': False,
        }
        apply_values(fare_model, existing_fares.get((route.id, 'reference')), fare_values, fare_stats)
    route_stats.report()
    fare_stats.report()
    commit(env, 'transport.fare.rule')

    # ---------------------------------------------------------------- stasiun
    station_model = env['x_namlah.rail.station']
    station_stats = Stats('rail.station')
    existing_stations = {
        row.x_code: row
        for row in station_model.search([('x_source', '=', RAIL_SOURCE)])
    }
    existing_station_ids = {code: row.id for code, row in existing_stations.items()}
    for code, name, lat, lng in station_rows:
        values = {
            'x_code': code,
            'x_name': name,
            'x_lat': float(lat),
            'x_lng': float(lng),
            'x_source': RAIL_SOURCE,
            'x_active': True,
            'x_koloni_code': False,
            'company_id': False,
        }
        apply_values(station_model, existing_stations.get(code), values, station_stats)
    station_stats.report()
    commit(env, 'rail.station')
    if WRITE:
        # Stasiun baru hasil commit cần ikut dipakai sebagai relasi KA/perhentian.
        existing_station_ids = {
            row.x_code: row.id
            for row in station_model.search([('x_source', '=', RAIL_SOURCE)])
        }

    # ----------------------------------------------------------------- kereta
    train_model = env['x_namlah.rail.train']
    train_stats = Stats('rail.train')
    existing_trains = {
        row.x_code: row
        for row in train_model.search([('x_source', '=', RAIL_SOURCE)])
    }
    # `existing_station_ids` sudah diperbarui setelah commit stasiun (mode write).
    train_keys = {}
    for row in train_rows:
        values = {
            'x_code': row['c'],
            'x_name': row['n'],
            'x_from_station_id': existing_station_ids.get(row['f'], False),
            'x_to_station_id': existing_station_ids.get(row['t'], False),
            'x_class': classify_train(row['n']),
            'x_source': RAIL_SOURCE,
            'x_active': True,
            'x_koloni_code': False,
            'company_id': False,
        }
        apply_values(train_model, existing_trains.get(row['c']), values, train_stats)
        train_keys[row['c']] = (row['c'], row['f'], row['t'], values['x_class'])
    if WRITE:
        env.flush_all()  # Odoo 20: flush model-level sudah dihapus
    train_stats.report()
    commit(env, 'rail.train')

    # ------------------------------------------------------------ perhentian
    stop_model = env['x_namlah.rail.stop']
    stop_stats = Stats('rail.stop')
    train_by_code = {
        row.x_code: row
        for row in train_model.search([('x_source', '=', RAIL_SOURCE)])
    }
    existing_stop_rows = stop_model.search_read(
        [('x_source', '=', RAIL_SOURCE)],
        ['x_train_id', 'x_sequence', 'x_station_id', 'x_arrival_ms',
         'x_departure_ms', 'x_day_offset'],
    )
    existing_stops = {
        (item['x_train_id'][0], item['x_sequence']): item
        for item in existing_stop_rows
    }
    for row in train_rows:
        train = train_by_code.get(row['c'])
        if not train:
            if WRITE:
                raise SystemExit('Kereta %s belum tersedia saat seed perhentian.' % row['c'])
            # Dry-run pada DB kosong: kereta belum dibuat, hitung rencana saja.
            for _entry in row['d']:
                apply_values(stop_model, None, {'x_sequence': 1}, stop_stats)
            continue
        for sequence, entry in enumerate(row['d'], start=1):
            station_index, arrival_ms, departure_ms = entry
            station_code = '' if station_index >= len(station_rows) else station_rows[station_index][0]
            station_id = existing_station_ids.get(station_code, False)
            # Offset diambil dari waktu tiba; waktu berangkat yang lewat tengah
            # malam sengaja dibiarkan > 86400000 agar tetap monoton (22 kasus).
            base_day = int(arrival_ms) // DAY_MS
            values = {
                'x_train_id': train.id,
                'x_sequence': sequence,
                'x_station_id': station_id,
                'x_arrival_ms': int(arrival_ms) - base_day * DAY_MS,
                'x_departure_ms': int(departure_ms) - base_day * DAY_MS,
                'x_day_offset': base_day,
                'x_source': RAIL_SOURCE,
            }
            key = (train.id, sequence)
            record = None
            if key in existing_stops:
                record = stop_model.browse(existing_stops[key]['id'])
            apply_values(stop_model, record, values, stop_stats)
    stop_stats.report()
    commit(env, 'rail.stop')

    total = sum(item.changes for item in
                (route_stats, fare_stats, station_stats, train_stats, stop_stats))
    print('total sumber: rute=%d stasiun=%d kereta=%d perhentian=%d'
          % (len(route_rows), len(station_rows), len(train_rows), stop_count))
    print('total perubahan: %d (%s)' % (total, 'ditulis' if WRITE else 'rencana, tidak ada yang ditulis'))
    return total


env = globals().get('env')
if env is None:
    raise SystemExit('Jalankan skrip ini lewat `odoo shell -d <db>` (variabel `env` tidak tersedia).')
seed(env)
