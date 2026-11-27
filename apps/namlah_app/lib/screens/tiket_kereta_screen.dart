import 'dart:async';

import 'package:flutter/material.dart';

import 'package:namlah_shared/namlah_shared.dart' show rupiah;

import '../kai/kai_route.dart';
import '../kai/kai_timetable.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/hero_banner.dart';

/// Tiket Kereta — cari rute antarstasiun + estimasi harga (GAPEKA 2025).
/// Estimasi dihitung di perangkat; bukan tarif resmi KAI. Tidak membutuhkan
/// jaringan selain sekali muat aset timetable.
class TiketKeretaScreen extends StatefulWidget {
  const TiketKeretaScreen({super.key});

  @override
  State<TiketKeretaScreen> createState() => _TiketKeretaScreenState();
}

class _TiketKeretaScreenState extends State<TiketKeretaScreen> {
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }
  KaiTimetable? _timetable;
  String? _error;

  int _from = 8; // JR (Jember)
  int _to = 391; // GMR (Gambir)
  TimeOfDay _start = TimeOfDay.now();
  String _sort = 'transfers'; // transfers | fare | duration
  List<KaiJourney> _results = const [];
  bool _searching = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _error = null);
    try {
      final tt = await KaiTimetable.load();
      if (!mounted) return;
      setState(() => _timetable = tt);
      _search();
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = 'GAPEKA 2025 tidak bisa dimuat: $e');
    }
  }

  Future<void> _search() async {
    final tt = _timetable;
    if (tt == null) return;
    setState(() => _searching = true);
    final startMs = (_start.hour * 3600 + _start.minute * 60) * 1000;
    final results = searchKaiJourneys(
      tt,
      fromIndex: _from,
      toIndex: _to,
      startMs: startMs,
      maxTransfers: 2,
      maxResults: 16,
    );
    if (!mounted) return;
    setState(() {
      _results = _sorted(results);
      _searching = false;
    });
  }

  List<KaiJourney> _sorted(List<KaiJourney> input) {
    final list = [...input];
    switch (_sort) {
      case 'fare':
        list.sort((a, b) => a.totalFare.compareTo(b.totalFare));
      case 'duration':
        list.sort((a, b) => a.durationMs.compareTo(b.durationMs));
      default:
        list.sort((a, b) {
          final byTransfers = a.transfers.compareTo(b.transfers);
          if (byTransfers != 0) return byTransfers;
          final byFare = a.totalFare.compareTo(b.totalFare);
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
    final tt = _timetable;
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
                if (tt == null)
                  const Padding(padding: EdgeInsets.symmetric(vertical: 14), child: CircularProgressIndicator(color: kGreen))
                else ...[
                  _StationPicker(
                    label: 'Dari',
                    selectedIndex: _from,
                    stations: tt.stations,
                    onSelected: (index) { setState(() => _from = index); _search(); },
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      const Icon(Icons.swap_vert_rounded, size: 20, color: kMuted),
                      const Spacer(),
                      TextButton.icon(
                        onPressed: () { setState(() { final tmp = _from; _from = _to; _to = tmp; }); _search(); },
                        icon: const Icon(Icons.swap_horiz_rounded, size: 16),
                        label: const Text('Tukar'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 2),
                  _StationPicker(
                    label: 'Ke',
                    selectedIndex: _to,
                    stations: tt.stations,
                    onSelected: (index) { setState(() => _to = index); _search(); },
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
                              onSelected: (_) { setState(() => _sort = value); setState(() { _results = _sorted(_results); }); },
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
          // ---------------- hasil ----------------
          Expanded(
            child: _results.isEmpty && !_searching
                ? const EmptyState(icon: '🚆', title: 'Tidak ada rute', description: 'Ganti asal/tujuan atau jam berangkat Anda.')
                : ListView.separated(
                    padding: const EdgeInsets.fromLTRB(12, 12, 12, 30),
                    itemCount: _results.length,
                    separatorBuilder: (_, __) => const SizedBox(height: 10),
                    itemBuilder: (context, i) => _JourneyCard(journey: _results[i], fmt: _fmt, dur: _dur, transfersLabel: _transfersLabel),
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

class _StationPicker extends StatefulWidget {
  const _StationPicker({required this.label, required this.selectedIndex, required this.stations, required this.onSelected});
  final String label;
  final int selectedIndex;
  final List<KaiStation> stations;
  final void Function(int index) onSelected;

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
    _controller = TextEditingController(text: _labelFor(widget.selectedIndex));
    _focusNode.addListener(() {
      if (_focusNode.hasFocus) setState(() {});
    });
  }

  @override
  void didUpdateWidget(covariant _StationPicker oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.selectedIndex != widget.selectedIndex) {
      _controller.text = _labelFor(widget.selectedIndex);
    }
  }

  String _labelFor(int index) => '${widget.stations[index].name} (${widget.stations[index].code})';

  @override
  void dispose() {
    _controller.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return RawAutocomplete<KaiStation>(
      textEditingController: _controller,
      focusNode: _focusNode,
      displayStringForOption: (s) => '${s.name} (${s.code})',
      optionsBuilder: (value) {
        final q = value.text.trim().toLowerCase();
        if (q.isEmpty) return widget.stations;
        final tokens = q.split(RegExp(r'\s+')).where((t) => t.isNotEmpty).toList();
        return widget.stations.where((s) {
          final hay = '${s.name} ${s.code}'.toLowerCase();
          return tokens.every(hay.contains);
        });
      },
      onSelected: (s) {
        final index = widget.stations.indexOf(s);
        if (index >= 0) widget.onSelected(index);
      },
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
                      title: Text('${option.name} (${option.code})', style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: kInk)),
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
  const _JourneyCard({required this.journey, required this.fmt, required this.dur, required this.transfersLabel});
  final KaiJourney journey;
  final String Function(int) fmt;
  final String Function(int) dur;
  final String Function(int) transfersLabel;

  @override
  Widget build(BuildContext context) {
    final first = journey.legs.first;
    final last = journey.legs.last;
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
                      Text(rupiah(journey.totalFare), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep)),
                      const Text('ESTIMASI', style: TextStyle(fontSize: 8, fontWeight: FontWeight.w800, color: kMuted, letterSpacing: 0.7)),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Text(fmt(first.depMs), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kInk)),
                  const SizedBox(width: 6),
                  Expanded(child: Container(height: 2, color: const Color(0xFFD5DDD2))),
                  const SizedBox(width: 6),
                  Text(fmt(last.arrMs), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kInk)),
                ],
              ),
              const SizedBox(height: 4),
              for (final leg in journey.legs) ...[
                Row(
                  children: [
                    Container(width: 30, height: 22, alignment: Alignment.center, decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(6), border: Border.all(color: kInk, width: 1)), child: Text(leg.train.code, style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w900, color: kDeep))),
                    const SizedBox(width: 8),
                    Expanded(child: Text(leg.train.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: kInk))),
                    Text('${leg.km.toStringAsFixed(0)} km', style: const TextStyle(fontSize: 10, color: kMuted)),
                  ],
                ),
                const SizedBox(height: 3),
              ],
              const SizedBox(height: 2),
              Row(
                children: const [
                  Icon(Icons.info_outline_rounded, size: 12, color: kMuted),
                  SizedBox(width: 4),
                  Expanded(child: Text('Harga estimasi — GAPEKA tidak memuat tarif resmi. Konfirmasi di Access by KAI.', style: TextStyle(fontSize: 9.5, color: kMuted))),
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
                Text('Estimasi total ±${rupiah(journey.totalFare)} · ${dur(journey.durationMs)} · ${journey.legs.fold(0.0, (s, l) => s + l.km).toStringAsFixed(0)} km', style: const TextStyle(fontSize: 11, color: kMuted)),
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
                const Text('GAPEKA 2025 berlaku tiap hari. Harga estimasi — BUKAN tarif resmi KAI. Cek jadwal & kursi kosong di Access by KAI / kai.id sebelum berangkat.', style: TextStyle(fontSize: 9.5, color: kMuted, height: 1.4)),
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
  final KaiJourneyLeg leg;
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
                Text('KA ${leg.train.code} · ${leg.train.name}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kDeep)),
                const SizedBox(height: 3),
                Text(leg.train.relation, style: const TextStyle(fontSize: 10.5, color: kMuted)),
                const SizedBox(height: 3),
                Row(
                  children: [
                    const Icon(Icons.trip_origin_rounded, size: 11, color: kGreen),
                    const SizedBox(width: 4),
                    Text(fmt(leg.depMs), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kInk)),
                    const SizedBox(width: 12),
                    const Icon(Icons.location_on_rounded, size: 11, color: Color(0xFFB3372A)),
                    const SizedBox(width: 4),
                    Text(fmt(leg.arrMs), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kInk)),
                  ],
                ),
              ],
            ),
          ),
          Text(rupiah(leg.fare), style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: kDeep)),
        ],
      ),
    );
  }
}
