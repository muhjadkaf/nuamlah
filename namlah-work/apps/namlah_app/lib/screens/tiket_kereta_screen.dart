import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:namlah_shared/namlah_shared.dart'
    show RailJourney, RailJourneyLeg, RailJourneyResult, RailStation, rupiah;

import '../api_client.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/hero_banner.dart';

/// Tiket Kereta — jadwal & estimasi tarif dari Odoo (`/api/rail/*`).
/// Fase 1 read-only: tidak ada tombol pesan/bayar/kursi. Estimasi harga tetap
/// diberi label, dan rujukan tetap Access by KAI. Jika API gagal, data terakhir
/// yang berhasil diambil dipakai dengan penanda "data tersimpan — bukan data
/// terbaru" + waktu cache.
class TiketKeretaScreen extends StatefulWidget {
  const TiketKeretaScreen({super.key});

  @override
  State<TiketKeretaScreen> createState() => _TiketKeretaScreenState();
}

class _TiketKeretaScreenState extends State<TiketKeretaScreen> {
  final _banner = BannerCollapseController();

  static const _stationsCacheKey = 'namlah_rail_stations_cache_v1';
  static const _journeysCachePrefix = 'namlah_rail_journeys_cache_v1:';

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  // Kode default diverifikasi dari aset kai_stations.json (JR = Jember,
  // GMR = Gambir). Bila tidak ada di respons server, tetap dipakai agar
  // validasi dari server (bukan diganti diam-diam oleh klien).
  String _from = 'JR';
  String _to = 'GMR';
  List<RailStation> _stations = const [];
  TimeOfDay _start = TimeOfDay.now();
  String _sort = 'transfers'; // transfers | fare | duration
  List<RailJourney> _results = const [];
  bool _searching = false;
  bool _loadingStations = true;
  String _disclaimer = 'ESTIMASI';
  String? _error;
  DateTime? _stationsCachedAt;
  DateTime? _journeysCachedAt;
  int _searchSeq = 0;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    setState(() {
      _loadingStations = true;
      _error = null;
    });
    List<RailStation>? fresh;
    Object? stationsError;
    try {
      fresh = await api.fetchRailStations(limit: 500);
    } catch (e) {
      stationsError = e;
    }
    if (!mounted) return;
    if (fresh != null) {
      // Salin ke variabel final agar promosi null-safe berlaku di dalam closure.
      final stations = fresh;
      setState(() {
        _stations = stations;
        _stationsCachedAt = null;
        _loadingStations = false;
      });
      await _saveStations(stations);
    } else {
      final cached = await _readStationsCache();
      if (!mounted) return;
      if (cached != null) {
        setState(() {
          _stations = cached.stations;
          _stationsCachedAt = cached.savedAt;
          _loadingStations = false;
        });
      } else {
        setState(() {
          _stations = const [];
          _loadingStations = false;
          _error = 'Stasiun tidak bisa dimuat: ${stationsError ?? 'tidak ada cache tersimpan'}';
        });
      }
    }
    await _search();
  }

  Future<void> _search() async {
    final seq = ++_searchSeq;
    if (!mounted) return;
    setState(() => _searching = true);
    final api = context.read<ApiClient>();
    final startMs = (_start.hour * 3600 + _start.minute * 60) * 1000;
    RailJourneyResult? fresh;
    Object? searchError;
    try {
      fresh = await api.searchRailJourneys(
        from: _from,
        to: _to,
        startMs: startMs,
        maxTransfers: 2,
        maxResults: 16,
      );
    } catch (e) {
      searchError = e;
    }
    if (!mounted || seq != _searchSeq) return;

    if (fresh != null) {
      final result = fresh;
      setState(() {
        _results = _sorted(result.journeys);
        _disclaimer = result.disclaimer;
        _journeysCachedAt = null;
        _searching = false;
        if (_error?.startsWith('Jadwal tidak bisa dimuat') ?? false) _error = null;
      });
      await _saveJourneys(_from, _to, result);
      return;
    }

    final cached = await _readJourneysCache(_from, _to);
    if (!mounted || seq != _searchSeq) return;
    if (cached != null) {
      setState(() {
        _results = _sorted(cached.journeys);
        _disclaimer = cached.disclaimer;
        _journeysCachedAt = cached.savedAt;
        _searching = false;
        _error = null;
      });
    } else {
      setState(() {
        _results = const [];
        _searching = false;
        _error = 'Jadwal tidak bisa dimuat: ${searchError ?? 'tidak ada cache tersimpan'}';
      });
    }
  }

  Future<void> _saveStations(List<RailStation> stations) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_stationsCacheKey, json.encode({
            'savedAtMs': DateTime.now().millisecondsSinceEpoch,
            'stations': stations.map((e) => e.toJson()).toList(),
          }));
    } catch (e) {
      debugPrint('TiketKeretaScreen: gagal menyimpan cache stasiun: $e');
    }
  }

  Future<({List<RailStation> stations, DateTime savedAt})?> _readStationsCache() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(_stationsCacheKey);
      if (raw == null || raw.isEmpty) return null;
      final map = json.decode(raw) as Map<String, dynamic>;
      final savedAtMs = (map['savedAtMs'] as num?)?.toInt() ?? 0;
      if (savedAtMs <= 0) return null;
      final stations = (map['stations'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => RailStation.fromJson(Map<String, dynamic>.from(e)))
          .toList();
      if (stations.isEmpty) return null;
      return (stations: stations, savedAt: DateTime.fromMillisecondsSinceEpoch(savedAtMs));
    } catch (e) {
      debugPrint('TiketKeretaScreen: cache stasiun tidak bisa dibaca: $e');
      return null;
    }
  }

  Future<void> _saveJourneys(String from, String to, RailJourneyResult result) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('$_journeysCachePrefix$from:$to', json.encode({
            'savedAtMs': DateTime.now().millisecondsSinceEpoch,
            'disclaimer': result.disclaimer,
            'journeys': result.journeys.map((e) => e.toJson()).toList(),
          }));
    } catch (e) {
      debugPrint('TiketKeretaScreen: gagal menyimpan cache jadwal: $e');
    }
  }

  Future<({List<RailJourney> journeys, String disclaimer, DateTime savedAt})?> _readJourneysCache(String from, String to) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString('$_journeysCachePrefix$from:$to');
      if (raw == null || raw.isEmpty) return null;
      final map = json.decode(raw) as Map<String, dynamic>;
      final savedAtMs = (map['savedAtMs'] as num?)?.toInt() ?? 0;
      if (savedAtMs <= 0) return null;
      final journeys = (map['journeys'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => RailJourney.fromJson(Map<String, dynamic>.from(e)))
          .toList();
      return (
        journeys: journeys,
        disclaimer: '${map['disclaimer'] ?? 'ESTIMASI'}',
        savedAt: DateTime.fromMillisecondsSinceEpoch(savedAtMs),
      );
    } catch (e) {
      debugPrint('TiketKeretaScreen: cache jadwal tidak bisa dibaca: $e');
      return null;
    }
  }

  List<RailJourney> _sorted(List<RailJourney> input) {
    final list = [...input];
    switch (_sort) {
      case 'fare':
        list.sort((a, b) => (a.totalFareEstimate ?? double.maxFinite).compareTo(b.totalFareEstimate ?? double.maxFinite));
      case 'duration':
        list.sort((a, b) => a.durationMs.compareTo(b.durationMs));
      default:
        list.sort((a, b) {
          final byTransfers = a.transfers.compareTo(b.transfers);
          if (byTransfers != 0) return byTransfers;
          final byFare = (a.totalFareEstimate ?? double.maxFinite).compareTo(b.totalFareEstimate ?? double.maxFinite);
          if (byFare != 0) return byFare;
          return a.durationMs.compareTo(b.durationMs);
        });
    }
    return list;
  }

  String _fmt(int ms) {
    final dayOffset = ms >= 86400000 ? ' (+${ms ~/ 86400000})' : '';
    final h = (ms ~/ 3600000) % 24;
    final m = (ms % 3600000) ~/ 60000;
    return '${h.toString().padLeft(2, '0')}:${m.toString().padLeft(2, '0')}$dayOffset';
  }

  String _dur(int ms) {
    final h = ms ~/ 3600000;
    final m = (ms % 3600000) ~/ 60000;
    return h > 0 ? '${h}j ${m}m' : '${m}m';
  }

  String _transfersLabel(int n) => switch (n) {
         0 => 'langsung',
         1 => '1 transit',
         _ => '$n transit',
       };

  @override
  Widget build(BuildContext context) {
    final cached = _stationsCachedAt ?? _journeysCachedAt;
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Tiket Kereta',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
            ],
          ),
          Expanded(
            child: Scaffold(
              body: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  // ---------------- pilih rute ----------------
                  Container(
                    color: Colors.white,
                    padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
                    decoration: const BoxDecoration(border: Border(bottom: BorderSide(color: Color(0xFFE4E8DE)))),
                    child: Column(
                      children: [
                        if (_loadingStations)
                          const Padding(padding: EdgeInsets.symmetric(vertical: 14), child: CircularProgressIndicator(color: kGreen))
                        else ...[
                          _StationPicker(
                            label: 'Dari',
                            selectedCode: _from,
                            stations: _stations,
                            onSelected: (code) { setState(() => _from = code); _search(); },
                          ),
                          const SizedBox(height: 8),
                          Row(
                            children: [
                              const Icon(Icons.swap_vert_rounded, size: 20, color: kMuted),
                              const Spacer(),
                              TextButton.icon(
                                onPressed: () {
                                  setState(() {
                                    final tmp = _from;
                                    _from = _to;
                                    _to = tmp;
                                  });
                                  _search();
                                },
                                icon: const Icon(Icons.swap_horiz_rounded, size: 16),
                                label: const Text('Tukar'),
                              ),
                            ],
                          ),
                          const SizedBox(height: 2),
                          _StationPicker(
                            label: 'Ke',
                            selectedCode: _to,
                            stations: _stations,
                            onSelected: (code) { setState(() => _to = code); _search(); },
                          ),
                          const SizedBox(height: 10),
                          Row(
                            children: [
                              IconButton(
                                tooltip: 'Jam berangkat (perkiraan)',
                                onPressed: () async {
                                  final picked = await showTimePicker(context: context, initialTime: _start);
                                  if (picked == null || !mounted) return;
                                  setState(() => _start = picked);
                                  _search();
                                },
                                icon: const Icon(Icons.schedule_rounded),
                              ),
                              Text('Berangkat sejak ${_start.format(context)} WIB', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: kInk)),
                              const Spacer(),
                              _searching ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen)) : const SizedBox.shrink(),
                            ],
                          ),
                          const SizedBox(height: 2),
                          SingleChildScrollView(
                            scrollDirection: Axis.horizontal,
                            child: Row(
                              children: [
                                for (final (value, label, icon) in [
                                  ('transfers', 'Paling Sedikit Transit', Icons.swap_horiz_rounded),
                                  ('fare', 'Termurah', Icons.payments_rounded),
                                  ('duration', 'Tercepat', Icons.speed_rounded),
                                ])
                                  Padding(
                                    padding: const EdgeInsets.only(right: 8),
                                    child: ChoiceChip(
                                      avatar: Icon(icon, size: 15),
                                      label: Text(label),
                                      selected: _sort == value,
                                      onSelected: (_) => setState(() {
                                        _sort = value;
                                        _results = _sorted(_results);
                                      }),
                                    ),
                                  ),
                              ],
                            ),
                          ),
                        ],
                        if (_error != null) Text(_error!, style: const TextStyle(color: Color(0xFFB3372A), fontSize: 12)),
                      ],
                    ),
                  ),
                  if (cached != null)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          if (_stationsCachedAt != null)
                            Text('data tersimpan — bukan data terbaru · stasiun ${_formatSavedAt(_stationsCachedAt!)}', style: const TextStyle(color: Color(0xFF8A5A00), fontSize: 10.5, fontWeight: FontWeight.w800)),
                          if (_journeysCachedAt != null)
                            Text('data tersimpan — bukan data terbaru · jadwal ${_formatSavedAt(_journeysCachedAt!)}', style: const TextStyle(color: Color(0xFF8A5A00), fontSize: 10.5, fontWeight: FontWeight.w800)),
                        ],
                      ),
                    ),
                  // ---------------- hasil ----------------
                  Expanded(
                    child: _results.isEmpty && !_searching
                        ? EmptyState(icon: '🚆', title: 'Tidak ada rute', description: 'Ganti asal/tujuan atau jam berangkat Anda.', actionLabel: 'Muat ulang', onAction: _load)
                        : ListView.separated(
                            padding: const EdgeInsets.fromLTRB(12, 12, 12, 30),
                            itemCount: _results.length,
                            separatorBuilder: (_, __) => const SizedBox(height: 10),
                            itemBuilder: (context, i) => _JourneyCard(
                              journey: _results[i],
                              disclaimer: _disclaimer,
                              fmt: _fmt,
                              dur: _dur,
                              transfersLabel: _transfersLabel,
                            ),
                          ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

String _twoDigits(int value) => value.toString().padLeft(2, '0');

String _formatSavedAt(DateTime time) {
  return '${time.year.toString().padLeft(4, '0')}-${_twoDigits(time.month)}-${_twoDigits(time.day)} ${_twoDigits(time.hour)}:${_twoDigits(time.minute)}';
}

class _StationPicker extends StatefulWidget {
  const _StationPicker({required this.label, required this.selectedCode, required this.stations, required this.onSelected});
  final String label;
  final String selectedCode;
  final List<RailStation> stations;
  final void Function(String code) onSelected;

  @override
  State<_StationPicker> createState() => _StationPickerState();
}

class _StationPickerState extends State<_StationPicker> {
  late final TextEditingController _controller;
  late final FocusNode _focusNode;

  @override
  void initState() {
    super.initState();
    _focusNode = FocusNode();
    _controller = TextEditingController(text: _labelFor(widget.selectedCode));
    _focusNode.addListener(() {
      if (_focusNode.hasFocus) setState(() {});
    });
  }

  @override
  void didUpdateWidget(covariant _StationPicker oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.selectedCode != widget.selectedCode || oldWidget.stations != widget.stations) {
      _controller.text = _labelFor(widget.selectedCode);
    }
  }

  String _labelFor(String code) {
    for (final station in widget.stations) {
      if (station.code == code) return station.label;
    }
    return code;
  }

  @override
  void dispose() {
    _controller.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return RawAutocomplete<RailStation>(
      textEditingController: _controller,
      focusNode: _focusNode,
      displayStringForOption: (s) => s.label,
      optionsBuilder: (value) {
        final q = value.text.trim().toLowerCase().replaceAll(RegExp(r'[()]'), ' ');
        if (q.trim().isEmpty) return widget.stations;
        final tokens = q.split(RegExp(r'\s+')).where((t) => t.isNotEmpty).toList();
        return widget.stations.where((s) {
          final hay = '${s.name} ${s.code}'.toLowerCase();
          return tokens.every(hay.contains);
        });
      },
      onSelected: (s) => widget.onSelected(s.code),
      fieldViewBuilder: (context, ctrl, node, onFieldSubmitted) => TextField(
        controller: ctrl,
        focusNode: node,
        decoration: InputDecoration(
          labelText: widget.label,
          prefixIcon: const Icon(Icons.train_rounded),
          isDense: true,
        ),
        onSubmitted: (_) => onFieldSubmitted(),
      ),
      optionsViewBuilder: (context, onSelected, options) {
        return Align(
          alignment: Alignment.topLeft,
          child: Material(
            elevation: 4,
            borderRadius: BorderRadius.circular(12),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxHeight: 280, maxWidth: 360),
              child: ListView(
                shrinkWrap: true,
                padding: const EdgeInsets.symmetric(vertical: 4),
                children: [
                  for (final option in options.take(40))
                    ListTile(
                      dense: true,
                      title: Text(option.label, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: kInk)),
                      onTap: () => onSelected(option),
                    ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

class _JourneyCard extends StatelessWidget {
  const _JourneyCard({required this.journey, required this.disclaimer, required this.fmt, required this.dur, required this.transfersLabel});
  final RailJourney journey;
  final String disclaimer;
  final String Function(int) fmt;
  final String Function(int) dur;
  final String Function(int) transfersLabel;

  @override
  Widget build(BuildContext context) {
    final first = journey.legs.isEmpty ? null : journey.legs.first;
    final last = journey.legs.isEmpty ? null : journey.legs.last;
    final fare = journey.totalFareEstimate == null ? '—' : rupiah(journey.totalFareEstimate!);
    return Card(
      child: InkWell(
        onTap: () => _showDetail(context),
        borderRadius: BorderRadius.circular(16),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                    decoration: BoxDecoration(color: kDeep, borderRadius: BorderRadius.circular(999)),
                    child: Text(transfersLabel(journey.transfers).toUpperCase(), style: const TextStyle(color: kGold, fontSize: 9.5, fontWeight: FontWeight.w900, letterSpacing: 0.6)),
                  ),
                  const SizedBox(width: 8),
                  Text('±${dur(journey.durationMs)}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kMuted)),
                  const Spacer(),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(fare, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep)),
                      Text(disclaimer.toUpperCase(), style: const TextStyle(fontSize: 8, fontWeight: FontWeight.w800, color: kMuted, letterSpacing: 0.7)),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Text(first == null ? '—' : fmt(first.departMs), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kInk)),
                  const SizedBox(width: 6),
                  Expanded(child: Container(height: 2, color: const Color(0xFFD5DDD2))),
                  const SizedBox(width: 6),
                  Text(last == null ? '—' : fmt(last.arriveMs), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kInk)),
                ],
              ),
              const SizedBox(height: 4),
              for (final leg in journey.legs) ...[
                Row(
                  children: [
                    Container(width: 30, height: 22, alignment: Alignment.center, decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(6), border: Border.all(color: kInk, width: 1)), child: Text(leg.trainCode, style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w900, color: kDeep))),
                    const SizedBox(width: 8),
                    Expanded(child: Text(leg.trainName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: kInk))),
                    Text('${leg.fromCode}→${leg.toCode}', style: const TextStyle(fontSize: 10, color: kMuted)),
                  ],
                ),
                const SizedBox(height: 3),
              ],
              const SizedBox(height: 2),
              const Row(
                children: [
                  Icon(Icons.info_outline_rounded, size: 12, color: kMuted),
                  SizedBox(width: 4),
                  Expanded(child: Text('Harga estimasi — BUKAN tarif resmi KAI. Konfirmasi di Access by KAI.', style: TextStyle(fontSize: 9.5, color: kMuted))),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _showDetail(BuildContext context) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      backgroundColor: kCream,
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 4, 18, 18),
          child: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                const Text('Detail Rute', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 16, color: kDeep)),
                const SizedBox(height: 2),
                Text('Estimasi total ${journey.totalFareEstimate == null ? '—' : rupiah(journey.totalFareEstimate!)} · ${dur(journey.durationMs)} · ${transfersLabel(journey.transfers)}', style: const TextStyle(fontSize: 11, color: kMuted)),
                const SizedBox(height: 12),
                for (var i = 0; i < journey.legs.length; i++) ...[
                  _DetailLeg(index: i + 1, leg: journey.legs[i], fmt: fmt),
                  if (i != journey.legs.length - 1) ...[
                    Padding(
                      padding: const EdgeInsets.only(left: 13),
                      child: Container(width: 2.4, height: 18, color: const Color(0xFFD5DDD2)),
                    ),
                    const SizedBox(height: 6),
                  ],
                ],
                const SizedBox(height: 10),
                const Text('Jadwal & estimasi dari katalog Odoo. Harga estimasi — BUKAN tarif resmi KAI. Cek jadwal & kursi kosong di Access by KAI / kai.id sebelum berangkat.', style: TextStyle(fontSize: 9.5, color: kMuted, height: 1.4)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _DetailLeg extends StatelessWidget {
  const _DetailLeg({required this.index, required this.leg, required this.fmt});
  final int index;
  final RailJourneyLeg leg;
  final String Function(int) fmt;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0xFFE4E8DE))),
      padding: const EdgeInsets.all(11),
      child: Row(
        children: [
          CircleAvatar(radius: 17, backgroundColor: kDeep, child: Text('$index', style: const TextStyle(color: kGold, fontWeight: FontWeight.w900, fontSize: 13))),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('KA ${leg.trainCode} · ${leg.trainName}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kDeep)),
                const SizedBox(height: 3),
                Text('${leg.fromCode} → ${leg.toCode} · ${leg.className}', style: const TextStyle(fontSize: 10.5, color: kMuted)),
                const SizedBox(height: 3),
                Row(
                  children: [
                    const Icon(Icons.trip_origin_rounded, size: 11, color: kGreen),
                    const SizedBox(width: 4),
                    Text(fmt(leg.departMs), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kInk)),
                    const SizedBox(width: 12),
                    const Icon(Icons.location_on_rounded, size: 11, color: Color(0xFFB3372A)),
                    const SizedBox(width: 4),
                    Text(fmt(leg.arriveMs), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kInk)),
                    if (leg.dayOffset > 0)
                      Padding(
                        padding: const EdgeInsets.only(left: 6),
                        child: Text('+${leg.dayOffset}h', style: const TextStyle(fontSize: 9.5, color: kMuted)),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
