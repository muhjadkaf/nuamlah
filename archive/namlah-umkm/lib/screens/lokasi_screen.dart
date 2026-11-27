import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';
import 'package:namlah_shared/namlah_shared.dart' show NamlahMapView;
import 'package:permission_handler/permission_handler.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';

class LokasiScreen extends StatefulWidget {
  const LokasiScreen({super.key});

  @override
  State<LokasiScreen> createState() => _LokasiScreenState();
}

class _LokasiScreenState extends State<LokasiScreen> {
  LatLng? _point;
  late LatLng _initialCenter;
  bool _busy = false;
  bool _saving = false;
  String? _message;
  bool _messageError = false;

  @override
  void initState() {
    super.initState();
    final store = context.read<ApiClient>().store;
    final has = store != null && store.hasLocation;
    if (has) {
      final lat = store.latitude!, lng = store.longitude!;
      _point = LatLng(lat, lng);
      _initialCenter = LatLng(lat, lng);
    } else {
      _initialCenter = const LatLng(-8.172, 113.699);
    }
  }

  Future<void> _useGps() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _message = null;
      _messageError = false;
    });
    try {
      final status = await Permission.locationWhenInUse.request();
      if (!status.isGranted) {
        setState(() {
          _message = 'Izin lokasi ditolak. Aktifkan izin Lokasi untuk UMKM LokalMart di Setelan HP.';
          _messageError = true;
          _busy = false;
        });
        return;
      }
      final serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        setState(() {
          _message = 'Aktifkan GPS/Lokasi di HP terlebih dahulu.';
          _messageError = true;
          _busy = false;
        });
        return;
      }
      final position = await Geolocator.getCurrentPosition(locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 20)));
      if (!mounted) return;
      setState(() {
        _point = LatLng(position.latitude, position.longitude);
        _initialCenter = LatLng(position.latitude, position.longitude);
        _message = 'Posisi ditemukan: ${position.latitude.toStringAsFixed(5)}, ${position.longitude.toStringAsFixed(5)}';
        _busy = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _message = 'Gagal membaca GPS: ${e.toString().replaceFirst('Exception: ', '')}';
        _messageError = true;
        _busy = false;
      });
    }
  }

  Future<void> _save() async {
    if (_saving || _point == null) return;
    setState(() {
      _saving = true;
      _message = null;
      _messageError = false;
    });
    final api = context.read<ApiClient>();
    final error = await api.updateStoreLocation(_point!.latitude, _point!.longitude);
    if (!mounted) return;
    setState(() => _saving = false);
    if (error == null) {
      setState(() {
        _message = 'Titik toko berhasil disimpan.';
        _messageError = false;
      });
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Titik toko tersimpan di peta.'), duration: Duration(seconds: 2)));
    } else {
      setState(() {
        _message = error;
        _messageError = true;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final point = _point;
    return Scaffold(
      appBar: AppBar(title: const Text('Lokasi Toko Saya', style: TextStyle(fontFamily: kFontDisplay, color: kInk))),
      body: Stack(
        children: [
          NamlahMapView(
            key: ValueKey('${_initialCenter.latitude},${_initialCenter.longitude}'),
            initialCenter: _initialCenter,
            initialZoom: 15.5,
            minZoom: 10,
            maxZoom: 18,
            onTap: (_, latLng) => setState(() => _point = latLng),
            userAgentPackageName: 'app.lokalmart.namlah_umkm',
            children: [
              if (point != null)
                MarkerLayer(
                  markers: [
                    Marker(
                      point: point,
                      width: 72,
                      height: 72,
                      alignment: Alignment.topCenter,
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: const [
                          Icon(Icons.storefront_rounded, color: kAccent, size: 38),
                          Text('TOKO SAYA', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: Colors.white, backgroundColor: Color(0xAA0A0A0B))),
                        ],
                      ),
                    ),
                  ],
                ),
            ],
          ),
          Positioned(
            left: 12,
            right: 12,
            bottom: 12,
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    if (_message != null) ...[
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: _messageError ? const Color(0x1FFB6F5B) : const Color(0x1A34D399),
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(color: _messageError ? const Color(0x40FB6F5B) : const Color(0x4026D399)),
                        ),
                        child: Text(_message!, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: _messageError ? const Color(0xFFFFB4A6) : kAccent)),
                      ),
                      const SizedBox(height: 10),
                    ],
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: _busy ? null : _useGps,
                            icon: _busy
                                ? const SizedBox(height: 16, width: 16, child: CircularProgressIndicator(strokeWidth: 2, color: kAccent))
                                : const Icon(Icons.my_location_rounded, size: 18),
                            label: const Text('Gunakan GPS', style: TextStyle(fontWeight: FontWeight.w700)),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: FilledButton.icon(
                            onPressed: _saving || point == null ? null : _save,
                            style: FilledButton.styleFrom(backgroundColor: kAccent, foregroundColor: kBg),
                            icon: _saving
                                ? const SizedBox(height: 16, width: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.black))
                                : const Icon(Icons.check_rounded),
                            label: const Text('Simpan Titik', style: TextStyle(fontWeight: FontWeight.w800)),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    const Text('Ketuk peta untuk memindahkan titik toko.', textAlign: TextAlign.center, style: TextStyle(fontSize: 10.5, color: kMuted)),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
