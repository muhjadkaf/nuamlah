import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';

/// Sheet "Ganti Koloni" — searchable + paginasi agar jaringan koloni bisa tumbuh
/// tanpa membuat daftar memanjang atau lambat.
class KoloniSwitcherSheet extends StatefulWidget {
  final String activeKoloniCode;

  const KoloniSwitcherSheet({super.key, required this.activeKoloniCode});

  @override
  State<KoloniSwitcherSheet> createState() => KoloniSwitcherSheetState();
}

class KoloniSwitcherSheetState extends State<KoloniSwitcherSheet> {
  final _searchController = TextEditingController();
  final _scrollController = ScrollController();
  List<ColonyOption> _colonies = const [];
  int _total = 0;
  bool _hasMore = false;
  bool _loading = true;
  bool _loadingMore = false;
  String? _error;
  Timer? _debounce;

  @override
  void initState() {
    super.initState();
    _scrollController.addListener(_onScroll);
    _load(reset: true);
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _searchController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _onScroll() {
    if (!_scrollController.hasClients) return;
    final position = _scrollController.position;
    if (position.pixels > position.maxScrollExtent - 240) {
      _load(reset: false);
    }
  }

  Future<void> _load({required bool reset}) async {
    if (!reset && (_loadingMore || !_hasMore)) return;
    if (reset) {
      setState(() {
        _loading = true;
        _error = null;
      });
    } else {
      setState(() => _loadingMore = true);
    }
    final api = context.read<ApiClient>();
    try {
      final page = await api.fetchColonies(
        query: _searchController.text,
        offset: reset ? 0 : _colonies.length,
        limit: 50,
      );
      if (!mounted) return;
      setState(() {
        _colonies = reset ? page.colonies : [..._colonies, ...page.colonies];
        _total = page.total;
        _hasMore = page.hasMore;
        _loading = false;
        _loadingMore = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString().replaceFirst('Exception: ', '');
        _loading = false;
        _loadingMore = false;
      });
    }
  }

  void _onQueryChanged(String value) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), () => _load(reset: true));
  }

  @override
  Widget build(BuildContext context) {
    final height = MediaQuery.of(context).size.height;
    return SafeArea(
      child: SizedBox(
        height: height * 0.78,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    children: [
                      const Expanded(child: Text('Ganti Koloni', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep))),
                      Text('$_total koloni', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
                    ],
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _searchController,
                    onChanged: _onQueryChanged,
                    decoration: const InputDecoration(
                      hintText: 'Cari koloni…',
                      prefixIcon: Icon(Icons.search_rounded, size: 18, color: kMuted),
                      isDense: true,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 6),
            Expanded(
              child: _error != null
                  ? ListView(
                      children: [
                        const SizedBox(height: 40),
                        Icon(Icons.cloud_off_rounded, size: 40, color: kMuted),
                        const SizedBox(height: 8),
                        Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
                        const SizedBox(height: 12),
                        Center(child: OutlinedButton(onPressed: () => _load(reset: true), child: const Text('Coba lagi'))),
                      ],
                    )
                  : _loading
                      ? const Center(child: CircularProgressIndicator(color: kGreen))
                      : _colonies.isEmpty
                          ? ListView(
                              children: const [
                                SizedBox(height: 50),
                                Icon(Icons.place_outlined, size: 40, color: kMuted),
                                SizedBox(height: 8),
                                Text('Tidak ada koloni yang cocok.', textAlign: TextAlign.center, style: TextStyle(color: kMuted)),
                              ],
                            )
                          : ListView.builder(
                              controller: _scrollController,
                              padding: const EdgeInsets.fromLTRB(8, 0, 8, 12),
                              itemCount: _colonies.length + (_loadingMore ? 1 : 0),
                              itemBuilder: (context, index) {
                                if (index >= _colonies.length) {
                                  return const Padding(padding: EdgeInsets.all(14), child: Center(child: CircularProgressIndicator(color: kGreen)));
                                }
                                final c = _colonies[index];
                                final isActive = c.koloniCode == widget.activeKoloniCode;
                                return ListTile(
                                  leading: Icon(isActive ? Icons.check_circle_rounded : Icons.place_outlined, color: isActive ? kGreen : kMuted),
                                  title: Text(c.name.isNotEmpty ? c.name : c.koloniCode, style: TextStyle(fontWeight: FontWeight.w800, color: isActive ? kDeep : kInk)),
                                  subtitle: Text(c.koloniCode, style: const TextStyle(fontSize: 11, color: kMuted)),
                                  trailing: isActive
                                      ? const Chip(label: Text('AKTIF', style: TextStyle(fontSize: 9, color: Colors.white)), backgroundColor: kGreen, side: BorderSide.none, visualDensity: VisualDensity.compact)
                                      : null,
                                  onTap: () => Navigator.of(context).pop(c),
                                );
                              },
                            ),
            ),
          ],
        ),
      ),
    );
  }
}
