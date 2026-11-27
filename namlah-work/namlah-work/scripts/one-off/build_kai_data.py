"""Unduh GAPEKA 2025 → assets Flutter (`kai_stations.json`, `kai_trains.json`).

Sumber: https://www.gapeka2025.com/api/v1 — data resmi Gapeka 2025 PT KAI (dipakai
langsung oleh aplikasi web/otre LokalMart untuk estimasi posisi kereta; bukan real-time).
Dijalankan sekali / saat Gapeka berganti (2026 berlaku 1 Des 2026).
"""
import json
import sys
import urllib.request

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = 'https://www.gapeka2025.com/api/v1'
OUT_DIR = r'C:\Users\semua\Desktop\Lokalmart\apps\namlah_app\assets\data'

UA = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}


def get_json(path):
    req = urllib.request.Request(BASE + path, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))


def is_java(lat, lng):
    # Pulau Jawa (incl. Madura barat laut tidak ada rel; kotak tetap East-Java inclusive)
    return -9.3 <= lat <= -5.6 and 105.0 <= lng <= 114.8


def main():
    stations_raw = get_json('/public-station/stations')['data']
    trains_raw = get_json('/public-train/gapeka')['data']

    stations = []
    code_to_idx = {}
    for s in stations_raw:
        pos = s.get('pos') or []
        if len(pos) != 2:
            continue
        lat, lng = float(pos[0]), float(pos[1])
        code = str(s.get('cd') or '').strip()
        if not code or code in code_to_idx:
            continue
        stations.append([code, str(s.get('nm') or '').strip(), round(lat, 5), round(lng, 5)])
        code_to_idx[code] = len(stations) - 1

    java_count = sum(1 for s in stations if is_java(s[2], s[3]))

    trains = []
    for t in trains_raw:
        paths = t.get('paths') or []
        stops = []
        for p in paths:
            code = str(p.get('st_cd') or '').strip()
            arr_ms = p.get('arriv_ms')
            dep_ms = p.get('depart_ms')
            if code not in code_to_idx or arr_ms is None or dep_ms is None:
                continue
            stops.append([code_to_idx[code], int(arr_ms), int(dep_ms)])
        if len(stops) < 2:
            continue
        java_stops = sum(1 for idx, _, _ in stops if is_java(stations[idx][2], stations[idx][3]))
        if java_stops == 0:
            continue
        trains.append({
            'c': str(t.get('tr_cd') or '').strip(),
            'n': str(t.get('tr_name') or '').strip(),
            'f': str(t.get('start_st_cd') or '').strip(),
            't': str(t.get('end_st_cd') or '').strip(),
            'd': stops,
        })

    station_out = {'stations': stations, 'source': 'GAPEKA 2025 — PT KAI'}
    train_out = {'trains': trains, 'source': 'GAPEKA 2025 — PT KAI'}

    with open(OUT_DIR + r'\kai_stations.json', 'w', encoding='utf-8') as f:
        json.dump(station_out, f, ensure_ascii=False, separators=(',', ':'))
    with open(OUT_DIR + r'\kai_trains.json', 'w', encoding='utf-8') as f:
        json.dump(train_out, f, ensure_ascii=False, separators=(',', ':'))

    import os
    s_size = os.path.getsize(OUT_DIR + r'\kai_stations.json')
    t_size = os.path.getsize(OUT_DIR + r'\kai_trains.json')
    print(f'stations total={len(stations)} (java={java_count}) bytes={s_size}')
    print(f'trains java={len(trains)} bytes={t_size}')


if __name__ == '__main__':
    main()
