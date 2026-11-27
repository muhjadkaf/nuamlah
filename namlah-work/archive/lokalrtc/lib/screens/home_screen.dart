import 'package:flutter/material.dart';

import '../config.dart';
import '../main.dart';
import '../token_service.dart';
import 'call_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.config});

  final AppConfig config;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _name = TextEditingController();
  final _room = TextEditingController();
  final _url = TextEditingController();
  final _token = TextEditingController();
  final _endpoint = TextEditingController();

  JoinMode? _modeOverride;
  bool _joining = false;
  String? _error;

  AppConfig get _base => widget.config;
  JoinMode get _effectiveMode => _modeOverride ?? _base.autoMode;

  @override
  void dispose() {
    _name.dispose();
    _room.dispose();
    _url.dispose();
    _token.dispose();
    _endpoint.dispose();
    super.dispose();
  }

  Future<void> _join() async {
    setState(() {
      _joining = true;
      _error = null;
    });
    try {
      final room = normalizeRoom(_room.text);
      if (room.isEmpty) {
        throw const CredentialException('Nama room tidak valid — isi minimal 1 karakter (a-z, 0-9).');
      }
      final name = _name.text.trim();
      final mode = _effectiveMode;
      final identity = 'web-${DateTime.now().microsecondsSinceEpoch.toRadixString(16)}';

      final JoinCredentials creds;
      switch (mode) {
        case JoinMode.unconfigured:
          throw const CredentialException(
            'Server belum diatur. Isi "Opsi lanjutan" (URL LiveKit + mode), atau jalankan:\n'
            'flutter run -d chrome --dart-define=LK_DEV=true --dart-define=LK_URL=ws://localhost:7880',
          );
        case JoinMode.token:
          creds = await fromPrebakedToken(
            url: _base.effectiveUrl(_url.text),
            token: _token.text.trim().isNotEmpty ? _token.text : _base.prebakedToken,
            room: room,
          );
        case JoinMode.endpoint:
          final ep = _endpoint.text.trim().isNotEmpty ? _endpoint.text.trim() : _base.tokenUrl;
          if (ep.isEmpty) {
            throw const CredentialException('Token endpoint kosong — isi di Opsi lanjutan atau set LK_TOKEN_URL.');
          }
          creds = await fromEndpoint(
            endpoint: ep,
            fallbackUrl: _base.effectiveUrl(_url.text),
            room: room,
            identity: identity,
            name: name,
          );
        case JoinMode.dev:
          creds = await fromDevKeys(url: _base.effectiveUrl(_url.text), room: room, name: name);
      }

      if (!mounted) return;
      await Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => CallScreen(credentials: creds, displayName: name, room: room),
        ),
      );
    } on CredentialException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } catch (e) {
      if (mounted) setState(() => _error = 'Gagal masuk room: $e');
    } finally {
      if (mounted) setState(() => _joining = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final mode = _effectiveMode;
    return Scaffold(
      appBar: AppBar(
        title: const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('LokalRTC', style: TextStyle(fontWeight: FontWeight.w900)),
            Text('Panggilan Namlah / LokalMart', style: TextStyle(fontSize: 11, color: kCream)),
          ],
        ),
      ),
      body: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 480),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const SizedBox(height: 8),
                const Center(
                  child: Text('🐝', style: TextStyle(fontSize: 56)),
                ),
                const SizedBox(height: 4),
                const Center(
                  child: Text('Masuk room tanpa unduh aplikasi',
                      style: TextStyle(color: kMuted, fontSize: 13)),
                ),
                const SizedBox(height: 16),
                if (mode == JoinMode.dev)
                  Container(
                    margin: const EdgeInsets.only(bottom: 12),
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: Colors.amber.shade100,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: kInk),
                    ),
                    child: const Text(
                      'MODE DEV LOKAL — token dimint di dalam app dengan devkey/secret PUBLIK. '
                      'Jangan dipakai untuk produksi.',
                      style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700),
                    ),
                  ),
                if (mode == JoinMode.unconfigured)
                  Container(
                    margin: const EdgeInsets.only(bottom: 12),
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: Colors.red.shade50,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: Colors.red.shade300),
                    ),
                    child: const Text(
                      'Server LiveKit belum dikonfigurasi. Buka “Opsi lanjutan” di bawah atau set --dart-define.',
                      style: TextStyle(fontSize: 11),
                    ),
                  ),
                HardCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Text('Nama tampilan', style: TextStyle(fontWeight: FontWeight.w800)),
                      const SizedBox(height: 6),
                      TextField(
                        controller: _name,
                        decoration: const InputDecoration(
                          hintText: 'mis. Andi (Ratu Koloni)',
                          prefixIcon: Icon(Icons.badge_outlined),
                        ),
                      ),
                      const SizedBox(height: 14),
                      const Text('Nama room', style: TextStyle(fontWeight: FontWeight.w800)),
                      const SizedBox(height: 6),
                      TextField(
                        controller: _room,
                        decoration: const InputDecoration(
                          prefixIcon: Icon(Icons.meeting_room_outlined),
                          hintText: 'mis. rapat-ratu',
                          prefixText: 'namlah-',
                          prefixStyle: TextStyle(fontWeight: FontWeight.w800, color: kGreenDeep),
                        ),
                        textInputAction: TextInputAction.go,
                        onSubmitted: (_) => _joining ? null : _join(),
                      ),
                      const SizedBox(height: 16),
                      FilledButton(
                        onPressed: _joining ? null : _join,
                        child: _joining
                            ? const SizedBox(
                                height: 22,
                                width: 22,
                                child: CircularProgressIndicator(strokeWidth: 3),
                              )
                            : const Text('Masuk Room →'),
                      ),
                      if (_error != null) ...[
                        const SizedBox(height: 10),
                        Text(_error!, style: TextStyle(color: Colors.red.shade800, fontSize: 12)),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                HardCard(
                  padding: EdgeInsets.zero,
                  child: Theme(
                    data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
                    child: ExpansionTile(
                      title: const Text('Opsi lanjutan',
                          style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                      leading: const Icon(Icons.tune),
                      childrenPadding: const EdgeInsets.fromLTRB(14, 0, 14, 14),
                      children: [
                        DropdownButtonFormField<JoinMode>(
                          initialValue: _effectiveMode == JoinMode.unconfigured ? null : _effectiveMode,
                          decoration: const InputDecoration(labelText: 'Mode token'),
                          items: const [
                            DropdownMenuItem(value: JoinMode.dev, child: Text('Dev lokal (devkey/secret)')),
                            DropdownMenuItem(value: JoinMode.token, child: Text('Token jadi (tempel)')),
                            DropdownMenuItem(value: JoinMode.endpoint, child: Text('Token endpoint (HTTP)')),
                          ],
                          onChanged: (v) => setState(() => _modeOverride = v),
                        ),
                        const SizedBox(height: 8),
                        TextField(
                          controller: _url,
                          decoration: const InputDecoration(
                            labelText: 'URL LiveKit',
                            hintText: 'wss://rtc.lokal.or.id',
                          ),
                        ),
                        if ((_modeOverride ?? _effectiveMode) == JoinMode.token) ...[
                          const SizedBox(height: 8),
                          TextField(
                            controller: _token,
                            maxLines: 3,
                            decoration: const InputDecoration(labelText: 'Token (tempel)'),
                          ),
                        ],
                        if ((_modeOverride ?? _effectiveMode) == JoinMode.endpoint) ...[
                          const SizedBox(height: 8),
                          TextField(
                            controller: _endpoint,
                            decoration: const InputDecoration(
                              labelText: 'Token endpoint URL',
                              hintText: 'https://lokal.or.id/api/livekit/token',
                            ),
                          ),
                        ],
                        const SizedBox(height: 6),
                        const Text(
                          'Kosong = pakai default dari --dart-define (LK_URL / LK_TOKEN / LK_TOKEN_URL / LK_DEV).',
                          style: TextStyle(fontSize: 11, color: kMuted),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 18),
                const Text(
                  'Self-hosted di rtc.lokal.or.id — media tidak keluar dari infra Namlah.\n'
                  'Butuh LK_DEV=true + livekit-server lokal untuk mencoba di localhost.',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 11, color: kMuted),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
