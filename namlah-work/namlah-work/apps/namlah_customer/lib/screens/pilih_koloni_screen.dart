import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';

/// Tampilkan pemilih koloni sebagai bottom sheet.
/// Dipanggil dari Beranda / Login.
Future<void> showKoloniPicker(BuildContext context) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    builder: (_) => const _KoloniPickerBody(),
  );
}

class _KoloniPickerBody extends StatefulWidget {
  const _KoloniPickerBody();

  @override
  State<_KoloniPickerBody> createState() => _KoloniPickerBodyState();
}

class _KoloniPickerBodyState extends State<_KoloniPickerBody> {
  final _search = TextEditingController();
  Timer? _debounce;
  List<CityKoloni> _all = const [];
  List<CityKoloni> _visible = const [];
  bool _loading = true;
  bool _switching = false;
  String? _error;
  double? _userLat;
  double? _userLng;

  @override
  void initState() {
    super.initState();
    _load();
    _search.addListener(_onSearchChanged);
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    // Mulai GPS bersamaan dengan pemuatan daftar (non-blok).
    final posFuture = api.getPosition(requestPermission: false).catchError((_) => null);
    try {
      final all = await api.fetchAllKolonis();
      final pos = await posFuture;
      if (!mounted) return;
      setState(() {
        _userLat = pos?.lat;
        _userLng = pos?.lng;
        _all = all;
        _visible = _sorted(all);
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  List<CityKoloni> _sorted(List<CityKoloni> source) {
    final list = [...source];
    if (_userLat != null && _userLng != null) {
      list.sort((a, b) => a.distanceKm(_userLat!, _userLng!).compareTo(b.distanceKm(_userLat!, _userLng!)));
    }
    return list;
  }

  void _onSearchChanged() {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 200), () {
      if (!mounted) return;
      final q = _search.text.trim().toLowerCase();
      setState(() {
        final matched = q.isEmpty
            ? _all
            : _all.where((c) => '${c.city} ${c.province} ${c.code}'.toLowerCase().contains(q)).toList();
        _visible = _sorted(matched);
      });
    });
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _search.dispose();
    super.dispose();
  }

  String _label(CityKoloni c) => c.city;

  String? _subtitle(CityKoloni c) {
    final province = c.province.trim();
    if (province.isEmpty) return c.code;
    if (province.toLowerCase().contains(c.city.toLowerCase())) return c.code;
    return province;
  }

  String? _distanceLabel(CityKoloni c) {
    if (_userLat == null || _userLng == null) return null;
    final km = c.distanceKm(_userLat!, _userLng!);
    if (km >= 1000) return '${(km / 1000).toStringAsFixed(1)} ribu km';
    return '${km.toStringAsFixed(km < 10 ? 1 : 0)} km';
  }

  Future<void> _switchTo(CityKoloni city) async {
    if (_switching) return;
    setState(() => _switching = true);
    final messenger = ScaffoldMessenger.of(context);
    final api = context.read<ApiClient>();
    String? error;
    if (api.identity == null) {
      await api.selectCity(city);
    } else {
      error = await api.switchColony(city.code);
    }
    if (!mounted) return;
    if (error != null) {
      setState(() => _switching = false);
      messenger.showSnackBar(SnackBar(content: Text(error)));
      return;
    }
    messenger.showSnackBar(SnackBar(content: Text('Pindah ke ${_label(city)}')));
    Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final active = context.watch<ApiClient>().activeCity;
    final sheetHeight = MediaQuery.of(context).size.height * 0.82;
    return Material(
      color: kBg,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(26)),
      child: SafeArea(
        top: false,
        child: SizedBox(
          height: sheetHeight,
          child: Column(
            children: [
              const SizedBox(height: 10),
              Container(width: 44, height: 5, decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(999))),
              const SizedBox(height: 12),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 18),
                child: Row(
                  children: [
                    const Text('Pindah Koloni', style: TextStyle(fontFamily: kFontDisplay, color: kInk, fontSize: 19, fontWeight: FontWeight.w800)),
                    const Spacer(),
                    if (_userLat != null)
                      const Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.my_location_rounded, size: 13, color: kGold),
                          SizedBox(width: 4),
                          Text('Terdekat', style: TextStyle(color: kGold, fontSize: 10.5, fontWeight: FontWeight.w800)),
                        ],
                      ),
                  ],
                ),
              ),
              if (active != null)
                Padding(
                  padding: const EdgeInsets.fromLTRB(18, 6, 18, 0),
                  child: Row(
                    children: [
                      const Icon(Icons.storefront_rounded, size: 14, color: kGold),
                      const SizedBox(width: 6),
                      const Text('Belanja di: ', style: TextStyle(color: kMuted, fontSize: 11)),
                      Expanded(
                        child: Text(
                          active.label,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: kGold, fontSize: 11, fontWeight: FontWeight.w800),
                        ),
                      ),
                    ],
                  ),
                ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 10, 16, 8),
                child: TextField(
                  controller: _search,
                  autofocus: false,
                  decoration: const InputDecoration(
                    hintText: 'Cari koloni, mis. Kaliwates, Surabaya…',
                    prefixIcon: Icon(Icons.search_rounded, size: 18, color: kMuted),
                    border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide.none),
                    enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide.none),
                    focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide.none),
                    fillColor: kSurface2,
                    filled: true,
                    isDense: true,
                    contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                  ),
                ),
              ),
              Expanded(
                child: _loading
                    ? const Center(child: CircularProgressIndicator(color: Colors.white))
                    : _error != null
                        ? Center(
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                const Icon(Icons.cloud_off_rounded, size: 36, color: kFaint),
                                const SizedBox(height: 8),
                                Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
                                const SizedBox(height: 10),
                                TextButton(onPressed: _load, child: const Text('Muat ulang')),
                              ],
                            ),
                          )
                        : _visible.isEmpty
                            ? const Center(child: Text('Tidak ada koloni cocok.', style: TextStyle(color: kMuted)))
                            : ListView.separated(
                                padding: const EdgeInsets.fromLTRB(10, 2, 10, 16),
                                itemCount: _visible.length,
                                separatorBuilder: (_, _) => const Divider(height: 1),
                                itemBuilder: (context, index) {
                                  final city = _visible[index];
                                  final isActive = active?.code == city.code;
                                  final distance = _distanceLabel(city);
                                  final initial = _label(city).trim().isEmpty ? 'L' : _label(city).trim().substring(0, 1).toUpperCase();
                                  return ListTile(
                                    contentPadding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                    leading: CircleAvatar(
                                      radius: 19,
                                      backgroundColor: isActive ? kGold : kSurface2,
                                      child: Text(initial, style: TextStyle(color: isActive ? kBg : kInk, fontWeight: FontWeight.w800, fontSize: 13)),
                                    ),
                                    title: Text(_label(city), style: const TextStyle(color: kInk, fontWeight: FontWeight.w800, fontSize: 13), maxLines: 1, overflow: TextOverflow.ellipsis),
                                    subtitle: Row(
                                      children: [
                                        Flexible(
                                          child: Text(
                                            _subtitle(city) ?? city.code,
                                            maxLines: 1,
                                            overflow: TextOverflow.ellipsis,
                                            style: const TextStyle(color: kMuted, fontSize: 10.5),
                                          ),
                                        ),
                                        if (distance != null) ...[
                                          const SizedBox(width: 8),
                                          const Icon(Icons.directions_walk_rounded, size: 11, color: kFaint),
                                          const SizedBox(width: 3),
                                          Text(distance, style: const TextStyle(color: kMuted, fontSize: 10, fontWeight: FontWeight.w700)),
                                        ],
                                      ],
                                    ),
                                    trailing: isActive
                                        ? Container(
                                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                            decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(999)),
                                            child: const Text('Aktif', style: TextStyle(color: kGold, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 0.6)),
                                          )
                                        : const Icon(Icons.chevron_right_rounded, color: kFaint),
                                    onTap: _switching || isActive ? null : () => _switchTo(city),
                                  );
                                },
                              ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
