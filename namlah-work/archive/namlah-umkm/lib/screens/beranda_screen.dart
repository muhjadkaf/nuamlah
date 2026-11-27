import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'lokasi_screen.dart';
import 'tambah_produk_screen.dart';

Uint8List? _decodeDataUri(String? uri) {
  if (uri == null) return null;
  final idx = uri.indexOf('base64,');
  if (idx < 0) return null;
  try {
    return base64Decode(uri.substring(idx + 7));
  } catch (e) {
    debugPrint('BerandaScreen: data URI gagal didekode: $e');
    return null;
  }
}

class BerandaScreen extends StatefulWidget {
  const BerandaScreen({super.key});

  @override
  State<BerandaScreen> createState() => _BerandaScreenState();
}

class _BerandaScreenState extends State<BerandaScreen> {
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    try {
      await api.fetchStore(force: true);
      if (!mounted) return;
      setState(() {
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

  Future<void> _reverify() async {
    final api = context.read<ApiClient>();
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Memeriksa verifikasi sesi…'), duration: Duration(seconds: 2)));
    await api.checkSession();
    if (!mounted) return;
    final ok = api.identity?.verified == true;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(ok ? 'Sesi terverifikasi ✓' : 'Masih tidak terverifikasi — coba lagi nanti.')));
    setState(() {});
  }

  Future<void> _updateLocation() async {
    final api = context.read<ApiClient>();
    final store = api.store;
    if (store != null && store.hasLocation) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Membuka peta toko Anda…')));
    }
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const LokasiScreen()));
    if (!mounted) return;
    await _load();
  }

  @override
  Widget build(BuildContext context) {
    final store = context.watch<ApiClient>().store;

    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: kAccent));
    }
    if (_error != null) {
      return Center(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          const Icon(Icons.cloud_off_rounded, size: 46, color: kFaint),
          const SizedBox(height: 10),
          Padding(padding: const EdgeInsets.symmetric(horizontal: 36), child: Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted))),
          const SizedBox(height: 12),
          FilledButton(onPressed: _load, style: FilledButton.styleFrom(backgroundColor: kAccent, foregroundColor: kBg), child: const Text('Muat ulang')),
        ]),
      );
    }

    return RefreshIndicator(
      color: kAccent,
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 10, 14, 30),
        children: [
          if (context.watch<ApiClient>().identity?.verified == false) ...[
            Container(
              padding: const EdgeInsets.all(10),
              margin: const EdgeInsets.only(bottom: 10),
              decoration: BoxDecoration(color: const Color(0xFFFEF3C7), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFF0D9A8))),
              child: Row(
                children: [
                  const Icon(Icons.gpp_maybe_outlined, size: 16, color: Color(0xFF8A5A00)),
                  const SizedBox(width: 8),
                  const Expanded(child: Text('Sesi belum terverifikasi — sistem tidak terjangkau.', style: TextStyle(fontSize: 11, color: Color(0xFF8A5A00), height: 1.35))),
                  IconButton(tooltip: 'Periksa ulang', onPressed: _reverify, icon: const Icon(Icons.refresh_rounded, size: 18, color: Color(0xFF8A5A00))),
                ],
              ),
            ),
          ],
          // Profil toko
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                children: [
                  Row(
                    children: [
                      CircleAvatar(
                        radius: 34,
                        backgroundColor: kSurface2,
                        backgroundImage: _decodeDataUri(store?.image) == null ? null : MemoryImage(_decodeDataUri(store?.image)!),
                        child: _decodeDataUri(store?.image) == null
                            ? Text(_initials(store?.name ?? 'T'), style: const TextStyle(fontFamily: kFontDisplay, color: kInk, fontWeight: FontWeight.w800, fontSize: 20))
                            : null,
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(store?.name ?? 'Toko Saya', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 16, color: kInk)),
                            Text(store?.koloniCode ?? '', style: const TextStyle(fontSize: 10.5, color: kMuted)),
                            const SizedBox(height: 4),
                            Text(store?.phone.isNotEmpty == true ? store!.phone : 'Nomor telepon belum diisi', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, color: kMuted)),
                          ],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      const Icon(Icons.schedule_rounded, size: 16, color: kMuted),
                      const SizedBox(width: 6),
                      Expanded(child: Text(store?.openHours.isNotEmpty == true ? store!.openHours : 'Jam buka belum diisi', style: const TextStyle(fontSize: 11.5, color: kMuted))),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Icon(Icons.pin_drop_rounded, size: 16, color: store?.hasLocation == true ? kAccent : kFaint),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Text(
                          store?.hasLocation == true
                              ? 'Titik toko terpasang di peta LokalMart'
                              : 'Titik toko belum diatur — isi dari menu Lokasi Toko',
                          style: TextStyle(fontSize: 11.5, color: store?.hasLocation == true ? kAccent : kMuted, fontWeight: store?.hasLocation == true ? FontWeight.w700 : FontWeight.w400),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          // Statistik toko
          Row(
            children: [
              _StatCard(label: 'PRODUK', value: '${store?.stats.total ?? 0}'),
              const SizedBox(width: 8),
              _StatCard(label: 'DIJUAL LM', value: '${store?.stats.forSale ?? 0}', accent: true),
              const SizedBox(width: 8),
              _StatCard(label: 'HANYA PETA', value: '${store?.stats.mapOnly ?? 0}'),
            ],
          ),
          const SizedBox(height: 12),
          // Aksi utama
          Card(
            child: InkWell(
              borderRadius: BorderRadius.circular(18),
              onTap: _updateLocation,
              child: const Padding(
                padding: EdgeInsets.all(14),
                child: Row(
                  children: [
                    Icon(Icons.my_location_rounded, color: kAccent),
                    SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Perbarui Lokasi GPS Toko', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
                          Text('Ketukan & simpan titik tepat di depan toko Anda.', style: TextStyle(fontSize: 11, color: kMuted)),
                        ],
                      ),
                    ),
                    Icon(Icons.chevron_right_rounded, color: kMuted),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(height: 10),
          Card(
            child: InkWell(
              borderRadius: BorderRadius.circular(18),
              onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const TambahProdukScreen())).then((_) => _load()),
              child: const Padding(
                padding: EdgeInsets.all(14),
                child: Row(
                  children: [
                    Icon(Icons.add_business_rounded, color: kAccent),
                    SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Tambah Produk Toko', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
                          Text('Foto + harga + centang dijual di LokalMart atau hanya di peta.', style: TextStyle(fontSize: 11, color: kMuted)),
                        ],
                      ),
                    ),
                    Icon(Icons.chevron_right_rounded, color: kMuted),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  static String _initials(String name) {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return 'T';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts.first.substring(0, 1) + parts[1].substring(0, 1)).toUpperCase();
  }
}

class _StatCard extends StatelessWidget {
  final String label;
  final String value;
  final bool accent;

  const _StatCard({required this.label, required this.value, this.accent = false});

  @override
  Widget build(BuildContext context) => Expanded(
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(value, style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 22, color: accent ? kAccent : kInk)),
                const SizedBox(height: 2),
                Text(label, style: const TextStyle(fontSize: 8.5, fontWeight: FontWeight.w800, letterSpacing: 0.8, color: kMuted)),
              ],
            ),
          ),
        ),
      );
}
