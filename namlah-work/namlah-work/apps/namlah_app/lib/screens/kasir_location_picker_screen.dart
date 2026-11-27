import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';
import 'package:namlah_shared/namlah_shared.dart' show NamlahMapView;
import 'package:permission_handler/permission_handler.dart';

import '../theme.dart';

/// Pilih titik lokasi pelanggan dengan mengetuk peta (pin).
///
/// Dipanggil dari editor kontak kasir. Mengembalikan [LatLng] yang dipilih
/// lewat `Navigator.pop`; koordinat ini dikirim ke `/api/cashier/contacts`
/// dan disimpan Odoo sebagai koordinat `res.partner`.
class KasirLocationPickerScreen extends StatefulWidget {
  const KasirLocationPickerScreen({
    super.key,
    this.initial,
    this.contactName = '',
  });

  /// Titik yang sudah ada (saat mengedit kontak), boleh null.
  final LatLng? initial;

  /// Nama kontak — hanya dipakai untuk judul.
  final String contactName;

  @override
  State<KasirLocationPickerScreen> createState() => _KasirLocationPickerScreenState();
}

class _KasirLocationPickerScreenState extends State<KasirLocationPickerScreen> {
  static const LatLng _defaultCenter = LatLng(-8.172, 113.699);

  late LatLng _initialCenter;
  LatLng? _point;
  bool _busy = false;
  String? _message;
  bool _messageError = false;

  @override
  void initState() {
    super.initState();
    _point = widget.initial;
    _initialCenter = widget.initial ?? _defaultCenter;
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
        _fail('Izin lokasi ditolak. Aktifkan izin Lokasi di Setelan HP.');
        return;
      }
      if (!await Geolocator.isLocationServiceEnabled()) {
        _fail('Aktifkan GPS/Lokasi di HP terlebih dahulu.');
        return;
      }
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
          timeLimit: Duration(seconds: 20),
        ),
      );
      if (!mounted) return;
      final found = LatLng(position.latitude, position.longitude);
      setState(() {
        _point = found;
        _initialCenter = found;
        _busy = false;
        _message = 'Posisi GPS ditemukan. Geser pin dengan mengetuk peta bila perlu.';
      });
    } catch (e) {
      _fail('Gagal membaca GPS: ${e.toString().replaceFirst('Exception: ', '')}');
    }
  }

  void _fail(String message) {
    if (!mounted) return;
    setState(() {
      _message = message;
      _messageError = true;
      _busy = false;
    });
  }

  void _save() {
    final point = _point;
    if (point == null) return;
    Navigator.of(context).pop(point);
  }

  @override
  Widget build(BuildContext context) {
    final point = _point;
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Atur Lokasi', style: TextStyle(fontSize: 16)),
            if (widget.contactName.isNotEmpty)
              Text(widget.contactName,
                  style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.normal)),
          ],
        ),
      ),
      body: Stack(
        children: [
          NamlahMapView(
            // ValueKey membuat peta dibuat ulang saat center berubah ( GPS ).
            key: ValueKey('${_initialCenter.latitude},${_initialCenter.longitude}'),
            initialCenter: _initialCenter,
            initialZoom: 15.5,
            minZoom: 5,
            maxZoom: 19,
            onTap: (_, latLng) => setState(() {
              _point = latLng;
              _message = null;
            }),
            userAgentPackageName: 'app.lokalmart.namlah',
            children: [
              if (point != null)
                MarkerLayer(
                  markers: [
                    Marker(
                      point: point,
                      width: 80,
                      height: 80,
                      alignment: Alignment.topCenter,
                      child: const Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.location_pin, color: kDeep, size: 42),
                          Text(
                            'KORDINAT',
                            style: TextStyle(
                              fontSize: 9,
                              fontWeight: FontWeight.w800,
                              color: Colors.white,
                              backgroundColor: Color(0xAA0C2F21),
                            ),
                          ),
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
                        padding: const EdgeInsets.all(9),
                        decoration: BoxDecoration(
                          color: _messageError ? const Color(0x1FFB6F5B) : const Color(0x1A1F7A4D),
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(
                            color: _messageError ? const Color(0x40FB6F5B) : const Color(0x401F7A4D),
                          ),
                        ),
                        child: Text(
                          _message!,
                          style: TextStyle(
                            fontSize: 11.5,
                            color: _messageError ? const Color(0xFFB91C1C) : kGreen,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                      const SizedBox(height: 10),
                    ],
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: _busy ? null : _useGps,
                            icon: _busy
                                ? const SizedBox(
                                    height: 16,
                                    width: 16,
                                    child: CircularProgressIndicator(strokeWidth: 2, color: kGreen),
                                  )
                                : const Icon(Icons.my_location_rounded, size: 18),
                            label: const Text('Pakai GPS'),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: FilledButton.icon(
                            onPressed: point == null ? null : _save,
                            style: FilledButton.styleFrom(backgroundColor: kGreen),
                            icon: const Icon(Icons.check_rounded),
                            label: const Text('Simpan Titik'),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text(
                      point == null
                          ? 'Ketuk peta untuk menaruh pin lokasi pelanggan.'
                          : '${point.latitude.toStringAsFixed(6)}, ${point.longitude.toStringAsFixed(6)} · ketuk peta untuk memindahkan pin',
                      textAlign: TextAlign.center,
                      style: const TextStyle(fontSize: 10.5, color: kMuted),
                    ),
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
