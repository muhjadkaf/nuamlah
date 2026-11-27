import 'dart:async';

import 'package:flutter/widgets.dart';
import 'package:geolocator/geolocator.dart';
import 'package:namlah_shared/namlah_shared.dart' show TransportProfile;

import '../api_client.dart';

/// Kenapa posisi tidak bisa dibaca — dipakai untuk pesan yang bisa ditindaklanjuti.
enum GpsIssue { none, serviceOff, denied, deniedForever, unknown }

/// Publisher GPS ojék yang hidup di seluruh aplikasi, bukan hanya saat menu Ojek
/// terbuka. Timer tidak dimatikan saat layar di-dispose; hanya bisa dimatikan
/// manual lewat toggle "Tampil di Peta".
class DriverGpsService extends ChangeNotifier with WidgetsBindingObserver {
  DriverGpsService._();

  static final DriverGpsService instance = DriverGpsService._();

  /// Sinyal tetap hidup walau driver diam (fallback bila stream tidak emit).
  static const pingInterval = Duration(seconds: 30);

  /// Update saat driver bergerak — ini yang bikin peta terasa realtime.
  static const moveInterval = Duration(seconds: 5);
  static const moveDistanceFilter = 10; // meter

  ApiClient? _api;
  Timer? _timer;
  StreamSubscription<Position>? _positionStream;
  DateTime? _lastMovePublish;
  bool _active = false;
  bool _busy = false;
  DateTime? _lastPublished;
  GpsIssue _issue = GpsIssue.none;
  String? _message;
  bool _observing = false;

  bool get active => _active;
  bool get busy => _busy;
  DateTime? get lastPublished => _lastPublished;
  GpsIssue get issue => _issue;
  String? get message => _message;

  /// Pesan izin siap tampil, atau null bila tidak ada masalah izin.
  String? get permissionMessage => _issue == GpsIssue.none ? null : _permissionMessage();

  /// Pasang klien & sinkronkan status dari profil. Aman dipanggil berulang.
  Future<void> attach(ApiClient api, {TransportProfile? profile}) async {
    _api = api;
    if (!_observing) {
      WidgetsBinding.instance.addObserver(this);
      _observing = true;
    }
    try {
      final p = profile ?? await api.fetchTransportProfile();
      if (p == null) return;
      _active = p.transportActive;
      if (_active) {
        _startTracking();
        await publish(silent: true);
      } else {
        _stopTracking();
      }
      notifyListeners();
    } catch (_) {
      // Profil gagal dimuat — jangan mengubah status yang sudah ada.
    }
  }

  /// Tidak menghentikan timer: GPS sengaja tetap aktif lintas layar.
  void detach() {}

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && _active) {
      unawaited(publish(silent: true));
    }
  }

  void _startTracking() {
    _startTimer();
    _positionStream?.cancel();
    _positionStream = Geolocator.getPositionStream(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.high,
        distanceFilter: moveDistanceFilter,
        timeLimit: moveInterval,
      ),
    ).listen(
      (position) {
        final now = DateTime.now();
        final last = _lastMovePublish;
        if (last != null && now.difference(last) < moveInterval) return;
        _lastMovePublish = now;
        unawaited(_sendPosition(position, silent: true));
      },
      onError: (Object error) {
        _issue = GpsIssue.unknown;
        notifyListeners();
      },
      cancelOnError: false,
    );
  }

  void _startTimer() {
    _timer?.cancel();
    _timer = Timer.periodic(pingInterval, (_) {
      unawaited(publish(silent: true));
    });
  }

  void _stopTracking() {
    _timer?.cancel();
    _timer = null;
    _positionStream?.cancel();
    _positionStream = null;
    _lastMovePublish = null;
  }

  /// Nyalakan/matikan GPS. Mengembalikan false bila izin/publish gagal.
  Future<bool> setActive(bool value) async {
    if (value) {
      final ok = await publish(silent: false, requestPermission: true);
      if (!ok) return false;
      _active = true;
      _startTracking();
    } else {
      _stopTracking();
      final api = _api;
      if (api != null) {
        final error = await api.toggleTransportGps(active: false);
        if (error != null) {
          _message = error;
          notifyListeners();
          return false;
        }
      }
      _active = false;
      _lastPublished = null;
      _issue = GpsIssue.none;
      _message = null;
    }
    notifyListeners();
    return true;
  }

  /// Kirim satu posisi ke server. [silent] = tanpa permintaan izin/pesan UI.
  Future<bool> publish({bool silent = false, bool requestPermission = true}) async {
    final position = await _readPosition(requestPermission: requestPermission);
    if (position == null) {
      if (!silent) notifyListeners();
      return false;
    }
    return _sendPosition(position, silent: silent);
  }

  /// Kirim posisi yang sudah tersedia (dari stream) tanpa membaca GPS lagi.
  Future<bool> _sendPosition(Position position, {required bool silent}) async {
    final api = _api;
    if (api == null || _busy) return false;
    _busy = true;
    if (!silent) notifyListeners();
    try {
      final error = await api.toggleTransportGps(
        active: true,
        latitude: position.latitude,
        longitude: position.longitude,
      );
      if (error != null) {
        _message = error;
        if (!silent) notifyListeners();
        return false;
      }
      _lastPublished = DateTime.now();
      _issue = GpsIssue.none;
      _message = null;
      if (!silent) notifyListeners();
      return true;
    } finally {
      _busy = false;
      if (!silent) notifyListeners();
    }
  }

  Future<Position?> _readPosition({required bool requestPermission}) async {
    try {
      final serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        _issue = GpsIssue.serviceOff;
        return null;
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied && requestPermission) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied) {
        _issue = GpsIssue.denied;
        return null;
      }
      if (permission == LocationPermission.deniedForever) {
        _issue = GpsIssue.deniedForever;
        return null;
      }
      _issue = GpsIssue.none;
      return await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
      );
    } catch (_) {
      _issue = GpsIssue.unknown;
      return null;
    }
  }

  String _permissionMessage() => switch (_issue) {
        GpsIssue.serviceOff => 'Layanan lokasi perangkat mati. Aktifkan Lokasi di pengaturan perangkat.',
        GpsIssue.deniedForever =>
          'Izin lokasi diblokir di Opera. Klik ikon gembok → Site settings → Location → Allow, lalu muat ulang halaman.',
        GpsIssue.denied =>
          'Izin lokasi ditolak. Izinkan saat prompt muncul, atau lewat ikon gembok di address bar.',
        GpsIssue.unknown =>
          'Lokasi gagal dibaca. Periksa izin lokasi browser/perangkat lalu coba lagi.',
        GpsIssue.none => 'Posisi belum bisa dibaca.',
      };

  @override
  void dispose() {
    _stopTracking();
    if (_observing) {
      WidgetsBinding.instance.removeObserver(this);
      _observing = false;
    }
    super.dispose();
  }
}
