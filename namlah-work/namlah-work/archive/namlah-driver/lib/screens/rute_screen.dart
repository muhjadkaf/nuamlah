import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart' show kAngkotRoutes;

/// Angkutan — pilih jalur resmi Jember + aktifkan layanan (GPS dibagikan ke koloni).
/// Mencontoh perilaku Namlah: aktivasi via PIN portal Odoo, layanan tersimpan di partner Odoo.
class RuteScreen extends StatefulWidget {
  const RuteScreen({super.key});

  @override
  State<RuteScreen> createState() => _RuteScreenState();
}

class _RuteScreenState extends State<RuteScreen> {
  String _route = '';
  bool _active = false;
  bool _busy = false;
  final _pin = TextEditingController();
  String? _message;
  bool _success = false;
  bool _showRetry = false;

  @override
  void dispose() {
    _pin.dispose();
    super.dispose();
  }

  Future<void> _toggle(bool value) async {
    final api = context.read<ApiClient>();
    final semutId = api.identity?.semutId ?? '';
    final koloni = api.identity?.koloniCode ?? '';
    if (semutId.isEmpty || koloni.isEmpty) {
      setState(() {
        _message = 'Identitas sesi belum lengkap — Odoo mungkin tidak terjangkau.';
        _success = false;
        _showRetry = true;
      });
      return;
    }
    if (_pin.text.trim().length < 4) {
      setState(() {
        _message = 'PIN portal Odoo (min. 4 digit) wajib diisi.';
        _success = false;
        _showRetry = false;
      });
      return;
    }
    if (value && _route.isEmpty) {
      setState(() {
        _message = 'Pilih jalur dulu sebelum mengaktifkan layanan.';
        _success = false;
        _showRetry = false;
      });
      return;
    }
    double? latitude;
    double? longitude;
    if (value) {
      // Bagikan posisi asli ke koloni — jangan aktifkan layanan tanpa titik nyata.
      try {
        if (!await Geolocator.isLocationServiceEnabled()) {
          setState(() {
            _message = 'GPS mati. Aktifkan lokasi dulu agar koloni bisa melihat armada.';
            _success = false;
            _showRetry = false;
          });
          return;
        }
        var permission = await Geolocator.checkPermission();
        if (permission == LocationPermission.denied) permission = await Geolocator.requestPermission();
        if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) {
          setState(() {
            _message = 'Izin lokasi ditolak. Berikan izin lokasi di pengaturan aplikasi untuk membagikan posisi.';
            _success = false;
            _showRetry = false;
          });
          return;
        }
        final pos = await Geolocator.getCurrentPosition(locationSettings: const LocationSettings(accuracy: LocationAccuracy.high)).timeout(const Duration(seconds: 12));
        latitude = pos.latitude;
        longitude = pos.longitude;
      } catch (e) {
        setState(() {
          _message = 'Gagal mendapat lokasi — periksa GPS Anda. ($e)';
          _success = false;
          _showRetry = false;
        });
        return;
      }
    }
    setState(() {
      _busy = true;
      _message = null;
      _showRetry = false;
    });
    final error = await api.setAngkutanService(
      semutId: semutId,
      koloniCode: koloni,
      pin: _pin.text.trim(),
      routeCode: _route,
      active: value,
      latitude: latitude,
      longitude: longitude,
    );
    if (!mounted) return;
    setState(() {
      _busy = false;
      _active = error == null ? value : _active;
      _success = error == null;
      _message = error ?? (value ? 'Layanan $_route aktif. Koloni bisa melihat posisi armada di peta.' : 'Layanan dinonaktifkan.');
    });
  }

  Future<void> _retrySession() async {
    final api = context.read<ApiClient>();
    setState(() {
      _busy = true;
      _message = null;
    });
    await api.checkSession();
    if (!mounted) return;
    final ok = api.identity?.authenticated == true;
    setState(() {
      _busy = false;
      _showRetry = !ok;
      _message = ok
          ? 'Identitas termuat — Anda bisa aktifkan layanan sekarang.'
          : 'Masih tidak terhubung ke Odoo. Periksa jaringan lalu coba lagi.';
      _success = ok;
    });
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 24),
      children: [
        const Text('JALUR ANGKUTAN JEMBER', style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 4),
        const Text('Aktifkan layanan saat Anda mulai berkeliling. Koloni akan melihat posisi armada di peta.', style: TextStyle(fontSize: 11.5, color: kMuted)),
        const SizedBox(height: 14),
        ...kAngkotRoutes.map((route) {
          final selected = _route == route.code;
          return Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Card(
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: BorderSide(color: selected ? kDeep : kLine, width: selected ? 2 : 1),
              ),
              child: ListTile(
                leading: Container(
                  width: 34,
                  height: 34,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(color: Color(int.parse('FF${route.color.replaceFirst('#', '')}', radix: 16)), borderRadius: BorderRadius.circular(10)),
                  child: Text(route.code, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 13)),
                ),
                title: Text(route.relation, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5)),
                subtitle: Text('Jalur ${route.code}', style: const TextStyle(fontSize: 10.5)),
                trailing: Icon(selected ? Icons.radio_button_checked_rounded : Icons.radio_button_unchecked_rounded, color: selected ? kDeep : kMuted),
                onTap: () => setState(() {
                  _route = route.code;
                  _message = null;
                }),
              ),
            ),
          );
        }),
        const SizedBox(height: 6),
        TextField(
          controller: _pin,
          obscureText: true,
          keyboardType: TextInputType.number,
          textInputAction: TextInputAction.done,
          onSubmitted: (_) => _toggle(true),
          maxLength: 6,
          decoration: const InputDecoration(labelText: 'PIN portal Odoo', hintText: '4–6 digit', counterText: ''),
        ),
        const SizedBox(height: 12),
        Container(
          decoration: BoxDecoration(color: kDeep, borderRadius: BorderRadius.circular(18)),
          child: SwitchListTile(
            value: _active,
            onChanged: _busy ? null : _toggle,
            activeThumbColor: kGold,
            title: Row(
              children: [
                if (_busy) const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kGold)),
                if (_busy) const SizedBox(width: 10),
                Text(_active ? 'Layanan Aktif' : 'Layanan Nonaktif', style: const TextStyle(color: kCream, fontWeight: FontWeight.w800, fontSize: 15)),
              ],
            ),
            subtitle: Text(_route.isEmpty ? 'Pilih jalur di atas' : 'Jalur $_route · bagikan lokasi ke koloni', style: const TextStyle(color: Color(0xFFB9CDC0), fontSize: 11)),
            secondary: const Icon(Icons.route_rounded, color: kGold, size: 30),
          ),
        ),
        if (_message != null) ...[
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(color: _success ? const Color(0xFFEEF8EE) : const Color(0xFFFBE9E4), borderRadius: BorderRadius.circular(14)),
            child: Row(
              children: [
                Expanded(child: Text(_message!, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: _success ? const Color(0xFF1F7A4D) : const Color(0xFFB3372A)))),
                if (_showRetry)
                  TextButton.icon(
                    onPressed: _busy ? null : _retrySession,
                    icon: const Icon(Icons.refresh_rounded, size: 16, color: Color(0xFFB3372A)),
                    label: const Text('Coba lagi', style: TextStyle(color: Color(0xFFB3372A), fontWeight: FontWeight.w800)),
                  ),
              ],
            ),
          ),
        ],
      ],
    );
  }
}
