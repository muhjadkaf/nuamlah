/// Konfigurasi LokalRTC dari `--dart-define` (build time).
///
/// Semua nilai boleh dioverride di form "Opsi lanjutan" pada layar utama,
/// kecuali yang ditandai FINAL (hanya build-time).
library;

const _defaultIceServers = [
  // STUN publik (Google) — cukup untuk demo/LAN. Produksi HARUS set TURN
  // di sisi LiveKit (livekit.yaml / rtc.*.yaml) — lihat Docs/RTC-DISCUSS-PROPOSAL.md.
  'stun:stun.l.google.com:19302',
];

class AppConfig {
  const AppConfig({
    required this.url,
    required this.tokenUrl,
    required this.prebakedToken,
    required this.devMode,
  });

  factory AppConfig.fromEnvironment() => const AppConfig(
        url: String.fromEnvironment('LK_URL', defaultValue: ''),
        tokenUrl: String.fromEnvironment('LK_TOKEN_URL', defaultValue: ''),
        prebakedToken: String.fromEnvironment('LK_TOKEN', defaultValue: ''),
        devMode: bool.fromEnvironment('LK_DEV', defaultValue: false),
      );

  /// URL WebSocket server LiveKit, mis. `wss://rtc.lokal.or.id`.
  final String url;

  /// Endpoint penerbit token (opsional). Kontraknya kompatibel dengan
  /// `POST /api/livekit/token` Odoo: kirim `{"room": "namlah-<slug>"}`,
  /// balas `{"token": "<JWT>", "url": "wss://…"?}`.
  final String tokenUrl;

  /// Token jadi (opsional, untuk uji cepat tanpa endpoint).
  final String prebakedToken;

  /// DEV LOKAL SAJA: mint token di dalam app memakai devkey/secret PUBLIK
  /// (`livekit-server --dev`). Jangan pernah set `--dart-define=LK_DEV=true`
  /// untuk build produksi yang dipublikasikan.
  final bool devMode;

  /// URL efektif: override form → dart-define → (dev) ws://localhost:7880.
  String effectiveUrl(String override) {
    if (override.trim().isNotEmpty) return override.trim();
    if (url.trim().isNotEmpty) return url.trim();
    if (devMode) return 'ws://localhost:7880';
    return '';
  }

  /// Mode auto: token jadi > endpoint > dev > belum dikonfigurasi.
  JoinMode get autoMode {
    if (prebakedToken.trim().isNotEmpty) return JoinMode.token;
    if (tokenUrl.trim().isNotEmpty) return JoinMode.endpoint;
    if (devMode) return JoinMode.dev;
    return JoinMode.unconfigured;
  }

  static const List<String> iceServers = _defaultIceServers;
}

enum JoinMode { unconfigured, dev, token, endpoint }
