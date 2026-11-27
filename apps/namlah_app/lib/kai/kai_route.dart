// Pencarian rute kereta antarstasiun + estimasi harga — GAPEKA 2025.
// Harga = ESTIMASI berdasarkan model per-kelas (GAPEKA tidak memuat tarif resmi).
// Label model: KRL/Komuter (tarif KCI), Bandara (flat), Ekonomi & Eksekutif (per-km).
// Hasil bergantung hanya pada GAPEKA 2025 (berlaku tiap hari) — bukan real-time.
import 'dart:math' as math;

import 'kai_timetable.dart';

enum KaiTrainClass { commuter, bandara, ekonomi, eksekutif }

const kKaiClassLabel = <KaiTrainClass, String>{
  KaiTrainClass.commuter: 'KRL / Komuter',
  KaiTrainClass.bandara: 'KA Bandara',
  KaiTrainClass.ekonomi: 'Ekonomi',
  KaiTrainClass.eksekutif: 'Eksekutif',
};

bool isKaiFreight(KaiTrain train) {
  final n = train.name.toLowerCase();
  return n.contains('cargo') || n.contains('tanker') || n.contains('loko') || n.contains('lkms') || n.contains('service');
}

KaiTrainClass classifyKaiTrain(KaiTrain train) {
  final n = train.name.toLowerCase();
  if (n.startsWith('commuter line') || n.startsWith('ka feeder')) return KaiTrainClass.commuter;
  if (n.contains('bandara') || n.contains('airport')) return KaiTrainClass.bandara;
  if (n.startsWith('argo') || n.contains('taksaka') || n.contains('sembrengan')) return KaiTrainClass.eksekutif;
  return KaiTrainClass.ekonomi;
}

/// Estimasi tarif per-KAI (bukan tarif resmi) per perjalanan/one-way.
double estimateKaiFare(KaiTrain train, double km) {
  switch (classifyKaiTrain(train)) {
    case KaiTrainClass.commuter:
      if (km <= 25) return 5000;
      return math.min(13000.0, 5000.0 + 2000 * (((km - 25) / 10).ceil()));
    case KaiTrainClass.bandara:
      return 35000;
    case KaiTrainClass.ekonomi:
      return math.max(100000, 50000 + km * 175);
    case KaiTrainClass.eksekutif:
      return math.max(160000, 90000 + km * 375);
  }
}

double _haversineKm(double la1, double ln1, double la2, double ln2) {
  const rad = math.pi / 180;
  final dlat = (la2 - la1) * rad;
  final dlng = (ln2 - ln1) * rad;
  final a = math.sin(dlat / 2) * math.sin(dlat / 2) +
      math.cos(la1 * rad) * math.cos(la2 * rad) * math.sin(dlng / 2) * math.sin(dlng / 2);
  return 2 * 6371.0088 * math.asin(math.sqrt(a));
}

class KaiJourneyLeg {
  final KaiTrain train;
  final int boardingIndex;
  final int alightingIndex;
  final int depMs;
  final int arrMs;
  final double km;
  final double fare;

  const KaiJourneyLeg({
    required this.train,
    required this.boardingIndex,
    required this.alightingIndex,
    required this.depMs,
    required this.arrMs,
    required this.km,
    required this.fare,
  });
}

class KaiJourney {
  final List<KaiJourneyLeg> legs;
  const KaiJourney(this.legs);

  int get transfers => legs.length - 1;
  double get totalFare => legs.fold(0, (sum, leg) => sum + leg.fare);
  int get departMs => legs.first.depMs;
  int get arriveMs => legs.last.arrMs;
  int get durationMs => arriveMs - departMs;
}

/// Pencarian rute: DFS dengan pembatasan horizon 48 jam, maks [maxTransfers]
/// transit, pruning "menjauhi" tujuan (> +80 km garis lurus).
List<KaiJourney> searchKaiJourneys(
  KaiTimetable timetable, {
  required int fromIndex,
  required int toIndex,
  required int startMs,
  int maxTransfers = 2,
  int maxResults = 12,
}) {
  final stations = timetable.stations;
  final stationIndex = <int, List<({int trainIndex, int stopIndex})>>{};
  for (var ti = 0; ti < timetable.trains.length; ti++) {
    final stops = timetable.trains[ti].stops;
    for (var si = 0; si < stops.length; si++) {
      stationIndex.putIfAbsent(stops[si][0], () => []).add((trainIndex: ti, stopIndex: si));
    }
  }
  final targetDist = _haversineKm(
    stations[fromIndex].lat,
    stations[fromIndex].lng,
    stations[toIndex].lat,
    stations[toIndex].lng,
  );
  double distToTarget(int stationIndex) {
    return _haversineKm(
      stations[stationIndex].lat,
      stations[stationIndex].lng,
      stations[toIndex].lat,
      stations[toIndex].lng,
    );
  }

  final results = <KaiJourney>[];
  void dfs(int station, int timeMs, int transfers, List<KaiJourneyLeg> legs, double fareTotal, Set<int> visitedTrains, int journeyStartMs) {
    if (results.length >= maxResults) return;
    final currentDist = station == fromIndex ? targetDist : distToTarget(station);
    for (final entry in stationIndex[station] ?? const <({int trainIndex, int stopIndex})>[]) {
      final train = timetable.trains[entry.trainIndex];
      if (isKaiFreight(train)) continue;
      final stops = train.stops;
      var depAbs = stops[entry.stopIndex][2];
      while (depAbs < timeMs) {
        depAbs += 86400000;
      }
      if (depAbs - timeMs > 48 * 3600000) continue;
      if (visitedTrains.contains(entry.trainIndex)) continue;
      for (var sj = entry.stopIndex + 1; sj < stops.length; sj++) {
        final stop2 = stops[sj];
        var arrAbs = stop2[1];
        while (arrAbs < depAbs) {
          arrAbs += 86400000;
        }
        final jSt = stop2[0];
        if (jSt != toIndex && distToTarget(jSt) > currentDist + 80) continue;
        double km = 0;
        for (var k = entry.stopIndex; k < sj; k++) {
          km += _haversineKm(stations[stops[k][0]].lat, stations[stops[k][0]].lng, stations[stops[k + 1][0]].lat, stations[stops[k + 1][0]].lng);
        }
        final fare = estimateKaiFare(train, km);
        final leg = KaiJourneyLeg(
          train: train,
          boardingIndex: entry.stopIndex,
          alightingIndex: sj,
          depMs: depAbs,
          arrMs: arrAbs,
          km: km,
          fare: fare,
        );
        if (jSt == toIndex) {
          results.add(KaiJourney([...legs, leg]));
          continue;
        }
        if (transfers >= maxTransfers) continue;
        dfs(jSt, arrAbs + 420000, transfers + 1, [...legs, leg], fareTotal + fare, {...visitedTrains, entry.trainIndex}, journeyStartMs);
      }
    }
  }

  dfs(fromIndex, startMs, 0, const [], 0, const {}, startMs);

  // Unik & urutkan: paling sedikit transit → termurah → tercepat.
  final seen = <String>{};
  final unique = <KaiJourney>[];
  for (final journey in results) {
    final key = journey.legs.map((l) => '${l.train.code}:${l.boardingIndex}:${l.alightingIndex}').join('|');
    if (seen.add(key)) unique.add(journey);
  }
  unique.sort((a, b) {
    final byTransfers = a.transfers.compareTo(b.transfers);
    if (byTransfers != 0) return byTransfers;
    final byFare = a.totalFare.compareTo(b.totalFare);
    if (byFare != 0) return byFare;
    return a.durationMs.compareTo(b.durationMs);
  });
  return unique.take(maxResults).toList();
}
