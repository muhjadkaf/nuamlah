// GAPEKA 2025 — PT Kereta Api Indonesia (data publik https://www.gapeka2025.com/api/v1).
// BUKAN real-time — posisi KA diperkirakan dari jadwal GAPEKA (Grafik Perjalanan
// Kereta Api 2025; berlaku hingga GAPEKA 2026, 1 Des 2026). Posisi adalah
// interpolasi lurus antar stasiun (perkiraan), bukan GPS.
import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/services.dart' show rootBundle;
import 'package:latlong2/latlong.dart';

class KaiStation {
  final String code;
  final String name;
  final double lat;
  final double lng;
  const KaiStation(this.code, this.name, this.lat, this.lng);
}

class KaiTrain {
  final String code;
  final String name;
  final String from;
  final String to;

  /// Perhentian: [stationIndex, arrivMs, departMs] — ms dari 00:00; KA lewat
  /// tengah malam tetap monoton (mis. 79.200.000 → 100.000.000+).
  final List<List<int>> stops;
  const KaiTrain(this.code, this.name, this.from, this.to, this.stops);

  String get relation => '$from → $to';
}

class KaiTimetable {
  final List<KaiStation> stations;
  final List<KaiTrain> trains;
  const KaiTimetable({required this.stations, required this.trains});

  static KaiTimetable? _cache;

  static Future<KaiTimetable> load() async {
    if (_cache != null) return _cache!;
    final stationsRaw = await rootBundle.loadString('assets/data/kai_stations.json');
    final trainsRaw = await rootBundle.loadString('assets/data/kai_trains.json');
    final stationsJson = json.decode(stationsRaw) as Map<String, dynamic>;
    final trainsJson = json.decode(trainsRaw) as Map<String, dynamic>;
    final stations = (stationsJson['stations'] as List)
        .map((s) => KaiStation(s[0] as String, s[1] as String, (s[2] as num).toDouble(), (s[3] as num).toDouble()))
        .toList();
    final trains = (trainsJson['trains'] as List)
        .map((t) {
          final m = t as Map<String, dynamic>;
          final stops = (m['d'] as List)
              .map((d) => (d as List).map((e) => (e as num).toInt()).toList())
              .toList();
          return KaiTrain(m['c'] as String, m['n'] as String, m['f'] as String, m['t'] as String, stops);
        })
        .toList();
    _cache = KaiTimetable(stations: stations, trains: trains);
    return _cache!;
  }
}

String formatKaiMs(int ms) {
  final s = (ms ~/ 1000) % 86400;
  final h = s ~/ 3600;
  final m = (s % 3600) ~/ 60;
  return '${h.toString().padLeft(2, '0')}:${m.toString().padLeft(2, '0')}';
}

class KaiPosition {
  final KaiTrain train;
  final String status; // 'enroute' | 'dwell'
  final LatLng position;
  final KaiStation? approaching;
  final int approachingInMs;
  final String desc;

  const KaiPosition({
    required this.train,
    required this.status,
    required this.position,
    this.approaching,
    this.approachingInMs = 0,
    required this.desc,
  });
}

/// Posisi semua KA yang sedang berjalan menurut jadwal — perkiraan lurus antar stasiun.
List<KaiPosition> estimateTrainPositions(KaiTimetable timetable, DateTime now) {
  final baseMs = (now.hour * 3600 + now.minute * 60 + now.second) * 1000;
  final out = <KaiPosition>[];
  for (final train in timetable.trains) {
    for (final candidate in [baseMs, baseMs + 86400000]) {
      final first = train.stops.first;
      final last = train.stops.last;
      if (candidate < first[1] || candidate >= last[2]) continue;
      final position = _positionWithin(train, candidate, timetable);
      if (position != null) out.add(position);
      break;
    }
  }
  return out;
}

KaiPosition? _positionWithin(KaiTrain train, int nowMs, KaiTimetable timetable) {
  for (var i = 0; i < train.stops.length; i++) {
    final stop = train.stops[i];
    final arr = stop[1];
    final dep = stop[2];
    if (nowMs >= arr && nowMs < dep) {
      final s = timetable.stations[stop[0]];
      return KaiPosition(
        train: train,
        status: 'dwell',
        position: LatLng(s.lat, s.lng),
        approaching: s,
        approachingInMs: 0,
        desc: 'Berhenti di Stasiun ${s.name} — jadwal ${formatKaiMs(arr)}–${formatKaiMs(dep)} WIB',
      );
    }
    if (i + 1 < train.stops.length) {
      final next = train.stops[i + 1];
      final nextArr = next[1];
      if (nowMs >= dep && nowMs < nextArr) {
        final a = timetable.stations[stop[0]];
        final b = timetable.stations[next[0]];
        final span = math.max(1, nextArr - dep);
        final f = ((nowMs - dep) / span).clamp(0.0, 1.0);
        return KaiPosition(
          train: train,
          status: 'enroute',
          position: LatLng(a.lat + (b.lat - a.lat) * f, a.lng + (b.lng - a.lng) * f),
          approaching: b,
          approachingInMs: nextArr - nowMs,
          desc: 'Antara ${a.name} → ${b.name} · tiba ${formatKaiMs(nextArr)} WIB (perkiraan jadwal)',
        );
      }
    }
  }
  return null;
}

/// KA yang singgah/lewat stasiun [stationCode] pada suatu hari (untuk sheet jadwal).
List<({KaiTrain train, KaiStation station, int arrivMs, int departMs})> trainsAtStation(KaiTimetable timetable, String stationCode) {
  final out = <({KaiTrain train, KaiStation station, int arrivMs, int departMs})>[];
  for (final train in timetable.trains) {
    for (final stop in train.stops) {
      final s = timetable.stations[stop[0]];
      if (s.code == stationCode) {
        out.add((train: train, station: s, arrivMs: stop[1], departMs: stop[2]));
        break;
      }
    }
  }
  out.sort((a, b) => a.arrivMs.compareTo(b.arrivMs));
  return out;
}
