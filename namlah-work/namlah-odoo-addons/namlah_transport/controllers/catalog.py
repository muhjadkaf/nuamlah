"""Endpoint baca katalog transportasi & jadwal kereta Namlah (Fase 1).

Semua endpoint memakai session actor dan membatasi data dengan domain koloni
di server. ACL hanya memberi akses; data referensi global (tanpa koloni) sengaja
ikut tampil untuk actor yang sah, tetapi record milik koloni lain tidak pernah
tampil. Tidak ada endpoint tulis/booking di Fase 1.
"""
import json
import math

from odoo import http
from odoo.http import request

from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    is_admin,
    json_error,
    json_ok,
    require_api_session,
    service_env,
)

DAY_MS = 86400000
TRANSFER_BUFFER_MS = 7 * 60 * 1000
HORIZON_MS = 48 * 60 * 60 * 1000
MODES = ('all', 'angkot', 'akdp', 'rail')
DISCLAIMER = 'ESTIMASI'


# ------------------------------------------------------------------ umum

def _actor_error(actor):
    """403 bila actor tidak ada / non-admin tanpa koloni aktif."""
    if not actor:
        return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
    if not is_admin(actor) and not (actor.get('koloniCode') or '').strip():
        return json_error(403, 'Akun ini tidak memiliki koloni aktif.')
    return None


def _scope_domain(actor, field='x_koloni_code'):
    """Domain server-side: admin lintas koloni; lainnya global + koloni sendiri."""
    if is_admin(actor):
        return []
    code = (actor.get('koloniCode') or '').strip()
    return ['|', '|', (field, '=', False), (field, '=', ''), (field, '=', code)]


def _arg(name, passed=None):
    args = getattr(getattr(request, 'httprequest', None), 'args', {}) or {}
    return passed if passed is not None else args.get(name)


def _int_param(name, passed, default, minimum, maximum=None):
    """Parsing aman untuk query integer; kembalikan (nilai, respons_error)."""
    raw = _arg(name, passed)
    if raw is None or str(raw).strip() == '':
        return default, None
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return None, json_error(400, '%s harus berupa bilangan bulat.' % name)
    if value < minimum:
        value = minimum
    if maximum is not None and value > maximum:
        value = maximum
    return value, None


def _date_iso(value):
    """Odoo 20 dapat mengembalikan Date baik sebagai objek maupun string ISO."""
    if not value:
        return None
    if isinstance(value, str):
        return value
    isoformat = getattr(value, 'isoformat', None)
    return isoformat() if callable(isoformat) else str(value)


def _lines_from_json(raw):
    """Polyline disimpan sebagai JSON; rusak/ kosong → array kosong."""
    try:
        value = json.loads(raw or '[]')
    except (TypeError, ValueError):
        return []
    return value if isinstance(value, list) else []


def _flat_points(lines):
    """Kontrak detail memakai titik datar [[lat, lng], ...].

    Sumber Dart menyimpan beberapa jalur bersarang; diratakan di server agar
    klien tidak perlu tahu bentuk penyimpanan Odoo.
    """
    points = []
    for line in lines:
        if not isinstance(line, list):
            continue
        for point in line:
            if (isinstance(point, list) and len(point) >= 2
                    and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                            for v in point[:2])):
                points.append([point[0], point[1]])
    return points


def _serialize_route(route):
    """Ringkasan rute TANPA polyline penuh (polyline hanya di detail)."""
    return {
        'id': route.id,
        'code': route.x_code or '',
        'relation': route.x_relation or '',
        'mode': route.x_mode or '',
        'color': route.x_color or '',
        'distanceKm': route.x_distance_km_cache or 0.0,
        'durationMin': route.x_duration_min_cache or 0,
        'fareEstimate': route.x_fare_estimate or 0,
        'source': route.x_source or '',
        'license': route.x_license or '',
    }


def _attribution(label, license_name, url, effective_from, effective_to):
    return {
        'label': label or '',
        'license': license_name or '',
        'url': url or '',
        'effectiveFrom': _date_iso(effective_from),
        'effectiveTo': _date_iso(effective_to),
    }


# -------------------------------------------------------------- pencarian KA

def _haversine_km(lat1, lng1, lat2, lng2):
    radius = 6371.0088
    lat1, lng1, lat2, lng2 = [math.radians(float(v)) for v in (lat1, lng1, lat2, lng2)]
    dlat, dlng = lat2 - lat1, lng2 - lng1
    value = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 2 * radius * math.asin(min(1.0, math.sqrt(value)))


def _estimate_kai_fare(train_class, km):
    """Estimasi tarif mengikuti `kai_route.dart` — BUKAN tarif resmi KAI."""
    if train_class == 'commuter':
        if km <= 25:
            return 5000
        return int(min(13000.0, 5000.0 + 2000 * math.ceil((km - 25) / 10)))
    if train_class == 'bandara':
        return 35000
    if train_class == 'eksekutif':
        return int(max(160000.0, 90000.0 + km * 375))
    return int(max(100000.0, 50000.0 + km * 175))


def _is_freight(train):
    name = (train.x_name or '').lower()
    return any(word in name for word in ('cargo', 'tanker', 'loko', 'lkms', 'service'))


def _absolute_ms(stop, field_name):
    """Ubah waktu setempat + offset hari menjadi ms monoton sejak hari 0."""
    return (stop.x_day_offset or 0) * DAY_MS + (getattr(stop, field_name) or 0)


def _load_timetable(env, actor):
    """Muat stasiun/kereta/perhentian yang boleh dilihat actor."""
    stations = env['x_namlah.rail.station'].search([
        ('x_active', '=', True), *_scope_domain(actor),
    ])
    station_by_code = {station.x_code: station for station in stations if station.x_code}
    station_by_id = {station.id: station for station in stations}
    trains = env['x_namlah.rail.train'].search([
        ('x_active', '=', True), *_scope_domain(actor),
    ])
    train_ids = trains.ids
    stops_by_train = {}
    if train_ids:
        stops = env['x_namlah.rail.stop'].search(
            [('x_train_id', 'in', train_ids)],
            order='x_train_id, x_sequence',
        )
        for stop in stops:
            stops_by_train.setdefault(stop.x_train_id.id, []).append(stop)
    return station_by_code, station_by_id, trains, stops_by_train


def _search_journeys(station_by_code, station_by_id, trains, stops_by_train,
                     from_code, to_code, start_ms, max_transfers, max_results):
    """DFS jadwal KA dengan transfer, meniru batas `kai_route.dart`."""
    from_station = station_by_code.get(from_code)
    to_station = station_by_code.get(to_code)
    from_id, to_id = from_station.id, to_station.id

    def distance_to(station_id):
        station = station_by_id.get(station_id)
        if not station:
            return 0.0
        return _haversine_km(station.x_lat, station.x_lng, to_station.x_lat, to_station.x_lng)

    station_index = {}
    for train in trains:
        if _is_freight(train):
            continue
        stops = stops_by_train.get(train.id) or []
        for sequence, stop in enumerate(stops):
            if stop.x_station_id.id in station_by_id:
                station_index.setdefault(stop.x_station_id.id, []).append((train, stops, sequence))

    results = []

    def dfs(station_id, time_ms, transfers, legs, visited):
        if len(results) >= max_results:
            return
        current_distance = distance_to(station_id)
        for train, stops, boarding in station_index.get(station_id, []):
            if train.id in visited:
                continue
            depart_ms = _absolute_ms(stops[boarding], 'x_departure_ms')
            while depart_ms < time_ms:
                depart_ms += DAY_MS
            if depart_ms - time_ms > HORIZON_MS:
                continue
            for alighting in range(boarding + 1, len(stops)):
                next_stop = stops[alighting]
                next_id = next_stop.x_station_id.id
                arrive_ms = _absolute_ms(next_stop, 'x_arrival_ms')
                while arrive_ms < depart_ms:
                    arrive_ms += DAY_MS
                if next_id not in station_by_id:
                    continue
                # Pembatasan "menjauhi tujuan" seperti implementasi Dart lama.
                if next_id != to_id and distance_to(next_id) > current_distance + 80:
                    continue
                km = 0.0
                for index in range(boarding, alighting):
                    here = station_by_id.get(stops[index].x_station_id.id)
                    there = station_by_id.get(stops[index + 1].x_station_id.id)
                    if here and there:
                        km += _haversine_km(here.x_lat, here.x_lng, there.x_lat, there.x_lng)
                fare = _estimate_kai_fare(train.x_class, km)
                leg = {
                    'trainCode': train.x_code or '',
                    'trainName': train.x_name or '',
                    'className': train.x_class or '',
                    'fromCode': station_by_id[station_id].x_code or '',
                    'toCode': next_stop.x_station_id.x_code or '',
                    'departMs': depart_ms,
                    'arriveMs': arrive_ms,
                    'dayOffset': depart_ms // DAY_MS,
                }
                if next_id == to_id:
                    results.append(_build_journey(legs + [leg], fare))
                    if len(results) >= max_results:
                        return
                    continue
                if transfers >= max_transfers:
                    continue
                dfs(next_id, arrive_ms + TRANSFER_BUFFER_MS, transfers + 1,
                    legs + [leg], visited | {train.id})

    dfs(from_id, start_ms, 0, [], set())

    unique = {}
    for journey in results:
        key = tuple(
            (leg['trainCode'], leg['fromCode'], leg['departMs'],
             leg['toCode'], leg['arriveMs'])
            for leg in journey['legs']
        )
        unique.setdefault(key, journey)
    journeys = sorted(
        unique.values(),
        key=lambda item: (item['transfers'], item['totalFareEstimate'], item['durationMs']),
    )
    return journeys[:max_results]


def _build_journey(legs, fare_total):
    depart_ms = legs[0]['departMs']
    arrive_ms = legs[-1]['arriveMs']
    return {
        'legs': legs,
        'departMs': depart_ms,
        'arriveMs': arrive_ms,
        'durationMs': arrive_ms - depart_ms,
        'transfers': len(legs) - 1,
        'totalFareEstimate': fare_total,
        'disclaimer': DISCLAIMER,
    }


# ---------------------------------------------------------------- controller

class NamlahTransportCatalog(http.Controller):

    @namlah_route('/api/transport/routes', type='http', auth='none', methods=['GET'], csrf=False,
                  peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_routes(self, mode=None, q=None):
        actor = get_actor()
        error = _actor_error(actor)
        if error:
            return error
        mode = str(_arg('mode', mode) or 'all').strip().lower()
        if mode not in MODES:
            return json_error(400, 'mode harus salah satu dari all|angkot|akdp|rail.')
        query = str(_arg('q', q) or '').strip()
        domain = [('x_active', '=', True), *_scope_domain(actor)]
        if mode != 'all':
            domain.append(('x_mode', '=', mode))
        if query:
            domain += ['|', ('x_code', 'ilike', query), ('x_relation', 'ilike', query)]
        routes = service_env()['x_namlah.transport.route'].search(domain, order='x_code, id')
        return json_ok({'routes': [_serialize_route(route) for route in routes]})

    @namlah_route('/api/transport/routes/<int:route_id>', type='http', auth='none', methods=['GET'], csrf=False,
                  peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_route_detail(self, route_id):
        actor = get_actor()
        error = _actor_error(actor)
        if error:
            return error
        route = service_env()['x_namlah.transport.route'].search([
            ('id', '=', route_id), ('x_active', '=', True), *_scope_domain(actor),
        ], limit=1)
        if not route:
            return json_error(404, 'Rute tidak ditemukan atau di luar koloni actor.')
        attribution = _attribution(
            route.x_source, route.x_license, route.x_source_url,
            route.x_effective_from, route.x_effective_to,
        )
        return json_ok({
            'route': _serialize_route(route),
            'lines': _flat_points(_lines_from_json(route.x_lines_json)),
            'attribution': attribution,
        })

    @namlah_route('/api/rail/stations', type='http', auth='none', methods=['GET'], csrf=False,
                  peran=['member'], scope=['koloni'])
    @require_api_session()
    def rail_stations(self, q=None, limit=None):
        actor = get_actor()
        error = _actor_error(actor)
        if error:
            return error
        query = str(_arg('q', q) or '').strip()
        if query and len(query) < 2:
            return json_error(400, 'q minimal 2 karakter.')
        # 465 stasiun GAPEKA perlu bisa ditampilkan sekaligus untuk picker UI.
        limit, error = _int_param('limit', limit, 100, 1, 500)
        if error:
            return error
        domain = [('x_active', '=', True), *_scope_domain(actor)]
        if query:
            domain += ['|', ('x_code', 'ilike', query), ('x_name', 'ilike', query)]
        stations = service_env()['x_namlah.rail.station'].search(domain, limit=limit, order='x_code, id')
        return json_ok({'stations': [{
            'code': station.x_code or '',
            'name': station.x_name or '',
            'lat': station.x_lat or 0.0,
            'lng': station.x_lng or 0.0,
        } for station in stations]})

    @namlah_route('/api/rail/journeys/search', type='http', auth='none', methods=['GET'], csrf=False,
                  peran=['member'], scope=['koloni'])
    @require_api_session()
    def rail_journeys_search(self, **kwargs):
        actor = get_actor()
        error = _actor_error(actor)
        if error:
            return error
        from_code = str(_arg('from', kwargs.get('from')) or '').strip().upper()
        to_code = str(_arg('to', kwargs.get('to')) or '').strip().upper()
        if not from_code or not to_code:
            return json_error(400, 'Parameter from dan to wajib diisi (kode stasiun).')
        start_ms, error = _int_param('startMs', kwargs.get('startMs'), 0, 0)
        if error:
            return error
        max_transfers, error = _int_param('maxTransfers', kwargs.get('maxTransfers'), 2, 0, 3)
        if error:
            return error
        max_results, error = _int_param('maxResults', kwargs.get('maxResults'), 16, 1, 50)
        if error:
            return error

        env = service_env()
        station_by_code, station_by_id, trains, stops_by_train = _load_timetable(env, actor)
        if from_code not in station_by_code or to_code not in station_by_code:
            return json_error(400, 'Kode stasiun asal/tujuan tidak ditemukan.')
        if from_code == to_code:
            return json_ok({'journeys': [], 'disclaimer': DISCLAIMER})
        journeys = _search_journeys(
            station_by_code, station_by_id, trains, stops_by_train,
            from_code, to_code, start_ms, max_transfers, max_results,
        )
        return json_ok({'journeys': journeys, 'disclaimer': DISCLAIMER})

    @namlah_route('/api/transport/reference/sources', type='http', auth='none', methods=['GET'], csrf=False,
                  peran=['member'], scope=['koloni'])
    @require_api_session()
    def transport_reference_sources(self):
        actor = get_actor()
        error = _actor_error(actor)
        if error:
            return error
        env = service_env()
        domain = _scope_domain(actor)
        sources = {}

        def collect(rows, with_license=True):
            for row in rows:
                label = (row.x_source or '').strip()
                if not label:
                    continue
                license_name = (getattr(row, 'x_license', '') or '').strip() if with_license else ''
                url = (getattr(row, 'x_source_url', '') or '').strip() if with_license else ''
                effective_from = row.x_effective_from if hasattr(row, 'x_effective_from') else None
                effective_to = row.x_effective_to if hasattr(row, 'x_effective_to') else None
                key = (label, license_name, url, _date_iso(effective_from), _date_iso(effective_to))
                sources.setdefault(key, _attribution(*key))

        collect(env['x_namlah.transport.route'].search(domain))
        collect(env['x_namlah.rail.station'].search(domain), with_license=False)
        collect(env['x_namlah.rail.train'].search(domain), with_license=False)
        # Aturan tarif tidak punya kolom lisensi/URL; atribusinya mengikuti rute.
        collect(env['x_namlah.transport.fare.rule'].search(domain), with_license=False)
        ordered = sorted(sources.values(), key=lambda item: (
            item['label'], item['license'], item['url'], item['effectiveFrom'] or '',
        ))
        return json_ok({'sources': ordered})
