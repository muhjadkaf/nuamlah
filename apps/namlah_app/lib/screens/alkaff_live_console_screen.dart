import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../theme.dart';

/// Konsol manual sutradara untuk Alkaff Scent Theater.
///
/// TIDAK memakai iframe/pratinjau. Perintah dikirim ke bus kontrol bersama
/// lewat `/alkaff/control`, lalu theater yang dibuka di perangkat lain
/// (mis. `https://alkaf.lokal.or.id/?channel=live`) melakukan polling.
///
/// Ini SIMULASI: bukan API TikTok, tidak ada auto-DM, dan CTA tetap
/// dimulai dari penonton.
class AlkaffLiveConsoleScreen extends StatefulWidget {
  const AlkaffLiveConsoleScreen({super.key});

  @override
  State<AlkaffLiveConsoleScreen> createState() => _AlkaffLiveConsoleScreenState();
}

class _AlkaffLiveConsoleScreenState extends State<AlkaffLiveConsoleScreen> {
  static const String _source = 'namlah-alkaff-console';
  static const String _theaterBase = 'https://alkaf.lokal.or.id';
  static const List<String> _scenes = ['boot', 'scan', 'mix', 'analyze', 'result'];

  late final Dio _dio;
  Timer? _stateTimer;

  final _channelController = TextEditingController(text: 'live');
  final _username = TextEditingController(text: 'viewer_demo');
  final _comment = TextEditingController(text: 'kopi dingin');
  final _speakText = TextEditingController();

  final List<_ChatLine> _chat = [];
  String _channel = 'live';
  String _scene = 'boot';
  String _status = 'MENYIAPKAN';
  String _theme = '—';
  String _cta = '—';
  int _products = 0;
  bool _split = false;
  String _presenterMode = 'autopilot';
  String _robotAction = 'idle';
  bool _speaking = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _dio = Dio(BaseOptions(
      baseUrl: '',
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 15),
    ));
    _stateTimer = Timer.periodic(
      const Duration(milliseconds: 1500),
      (_) => _pollState(),
    );
    _pollState();
  }

  @override
  void dispose() {
    _stateTimer?.cancel();
    _channelController.dispose();
    _username.dispose();
    _comment.dispose();
    _speakText.dispose();
    _dio.close();
    super.dispose();
  }

  Future<void> _pollState() async {
    try {
      final response = await _dio.get(
        '/alkaff/control/state',
        queryParameters: {'channel': _channel},
      );
      if (!mounted) return;
      final data = response.data;
      if (data is! Map) return;
      final state = data['state'];
      if (state is! Map) return;
      setState(() {
        _scene = '${state['scene'] ?? 'boot'}';
        _status = '${state['status'] ?? ''}';
        _theme = '${state['theme'] ?? '—'}';
        _cta = '${state['cta'] ?? '—'}';
        _products = state['products'] is int ? state['products'] as int : 0;
        _split = state['split'] is bool ? state['split'] as bool : false;
        final mode = '${state['presenterMode'] ?? 'autopilot'}';
        if (['host', 'robot', 'autopilot'].contains(mode)) _presenterMode = mode;
        _robotAction = '${state['robotAction'] ?? 'idle'}';
        _speaking = state['speaking'] is bool ? state['speaking'] as bool : false;
      });
    } catch (_) {
      // Bus belum aktif — panel tetap menampilkan status terakhir.
    }
  }

  Future<void> _send(String command, [Map<String, dynamic> payload = const {}]) async {
    try {
      await _dio.post(
        '/alkaff/control',
        data: {
          'source': _source,
          'channel': _channel,
          'command': command,
          'payload': payload,
        },
        options: Options(contentType: Headers.jsonContentType),
      );
      if (!mounted) return;
      setState(() => _error = null);
    } on DioException catch (error) {
      if (!mounted) return;
      setState(() => _error = 'Gagal mengirim perintah: ${error.message}');
    }
  }

  void _submitComment() {
    final user = _username.text.trim().isEmpty ? 'viewer_demo' : _username.text.trim();
    final text = _comment.text.trim();
    if (text.isEmpty) return;
    final clock = DateTime.now().toString().split(' ').last.substring(0, 8);
    setState(() {
      _chat.insert(0, _ChatLine(user, text, clock));
      if (_chat.length > 20) _chat.removeLast();
    });
    _send('chat', {'username': user, 'comment': text});
    _comment.clear();
  }

  void _quickKeyword(String keyword) {
    _comment.text = keyword;
    _submitComment();
  }

  void _applyChannel(String value) {
    final next = value.trim().isEmpty ? 'live' : value.trim();
    setState(() {
      _channel = next;
      _channelController.text = next;
    });
    _pollState();
  }

  String get _theaterUrl => '$_theaterBase/?controls=0&channel=${Uri.encodeComponent(_channel)}';

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Alkaff Live Console')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(18),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 820),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                _sectionTitle('KANAL BERSAMA'),
                const SizedBox(height: 8),
                TextField(
                  controller: _channelController,
                  onSubmitted: _applyChannel,
                  decoration: const InputDecoration(
                    labelText: 'Channel (harus sama dengan theater)',
                    helperText: 'Contoh: live',
                    isDense: true,
                  ),
                ),
                const SizedBox(height: 8),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: kSurface3,
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Buka URL ini di HP/browser lain untuk mengecek theater:',
                        style: TextStyle(color: kMuted, fontSize: 11),
                      ),
                      const SizedBox(height: 4),
                      SelectableText(
                        _theaterUrl,
                        style: const TextStyle(color: kGreen, fontSize: 12),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                _sectionTitle('STATUS THEATER'),
                const SizedBox(height: 8),
                _statusCard(),
                const SizedBox(height: 16),
                _sectionTitle('MODE PRESENTER'),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  children: [
                    for (final mode in const [
                      {'key': 'host', 'label': 'Host 100%'},
                      {'key': 'robot', 'label': 'Robot manual'},
                      {'key': 'autopilot', 'label': 'Autopilot'},
                    ])
                      ChoiceChip(
                        label: Text(mode['label']!, style: const TextStyle(fontSize: 11)),
                        selected: _presenterMode == mode['key'],
                        onSelected: (_) =>
                            _send('presenter', {'mode': mode['key']!}),
                      ),
                  ],
                ),
                const SizedBox(height: 8),
                if (_presenterMode == 'host')
                  _infoCard(
                    'Host mengambil alih audio dari mic OBS. CG pabrik tetap '
                    'jadi latar; robot dan narasi theater dimatikan.',
                  ),
                if (_presenterMode == 'autopilot')
                  _infoCard(
                    'Robot mengikuti script lima adegan otomatis. Tombol '
                    'Auto/Reset dan keyword tetap berfungsi.',
                  ),
                if (_presenterMode == 'robot') ...[
                  _infoCard(
                    'Operator mengendalikan robot. Teks kosong memakai narasi '
                    'scene; teks diucapkan lewat Web Speech id-ID.',
                  ),
                  const SizedBox(height: 8),
                  TextField(
                    controller: _speakText,
                    decoration: const InputDecoration(
                      labelText: 'Teks untuk robot dibacakan',
                      hintText: 'Kosongkan untuk narasi scene',
                      isDense: true,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: OutlinedButton.icon(
                          onPressed: () => _send('speak', {'text': _speakText.text.trim()}),
                          icon: const Icon(Icons.record_voice_over_outlined, size: 18),
                          label: Text(_speaking ? 'Bicara…' : 'Bicara'),
                        ),
                      ),
                      const SizedBox(width: 6),
                      Expanded(
                        child: DropdownButtonFormField<String>(
                          key: ValueKey(_robotAction),
                          initialValue: [
                            'idle', 'scan', 'mix', 'qc', 'pour', 'point',
                          ].contains(_robotAction)
                              ? _robotAction
                              : 'idle',
                          isDense: true,
                          decoration: const InputDecoration(
                            labelText: 'Gerak robot',
                            isDense: true,
                          ),
                          items: const [
                            DropdownMenuItem(value: 'idle', child: Text('Idle')),
                            DropdownMenuItem(value: 'scan', child: Text('Scan')),
                            DropdownMenuItem(value: 'mix', child: Text('Mix')),
                            DropdownMenuItem(value: 'qc', child: Text('QC')),
                            DropdownMenuItem(value: 'pour', child: Text('Pour')),
                            DropdownMenuItem(value: 'point', child: Text('Point')),
                          ],
                          onChanged: (value) {
                            if (value != null) _send('robot', {'action': value});
                          },
                        ),
                      ),
                    ],
                  ),
                ],
                const SizedBox(height: 16),
                _sectionTitle('KOMEN LIVE (SIMULASI)'),
                const SizedBox(height: 8),
                TextField(
                  controller: _username,
                  decoration: const InputDecoration(
                    labelText: 'Username TikTok',
                    prefixText: '@',
                    isDense: true,
                  ),
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _comment,
                  onSubmitted: (_) => _submitComment(),
                  decoration: const InputDecoration(
                    labelText: 'Komen / perintah viewer',
                    isDense: true,
                  ),
                ),
                const SizedBox(height: 10),
                FilledButton.icon(
                  onPressed: _submitComment,
                  icon: const Icon(Icons.send_rounded),
                  label: const Text('Kirim ke theater'),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  children: [
                    for (final keyword in ['kopi dingin', 'vanilla', 'floral', 'musk'])
                      ActionChip(
                        label: Text(keyword, style: const TextStyle(fontSize: 11)),
                        onPressed: () => _quickKeyword(keyword),
                      ),
                  ],
                ),
                const SizedBox(height: 16),
                _sectionTitle('SUTRADARA ADEGAN'),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    for (final scene in _scenes)
                      ChoiceChip(
                        label: Text(scene.toUpperCase(), style: const TextStyle(fontSize: 11)),
                        selected: _scene == scene,
                        onSelected: (_) => _send('scene', {'scene': scene}),
                      ),
                  ],
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: () => _send('play'),
                        icon: const Icon(Icons.play_arrow_rounded, size: 18),
                        label: const Text('Auto'),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: () => _send('reset'),
                        icon: const Icon(Icons.restart_alt_rounded, size: 18),
                        label: const Text('Reset'),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: () => _send('split', {'enabled': !_split}),
                        icon: const Icon(Icons.camera_alt_outlined, size: 18),
                        label: Text(_split ? 'Full' : 'Split'),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: () => _send('clearChat'),
                        icon: const Icon(Icons.clear_all_rounded, size: 18),
                        label: const Text('Hapus chat'),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                _sectionTitle('LOG KOMEN'),
                const SizedBox(height: 8),
                if (_chat.isEmpty)
                  const Text(
                    'Belum ada komen simulasi.',
                    style: TextStyle(color: kMuted, fontSize: 12),
                  )
                else
                  Column(
                    children: [
                      for (final line in _chat.take(8))
                        Container(
                          width: double.infinity,
                          margin: const EdgeInsets.only(bottom: 6),
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                          decoration: BoxDecoration(
                            color: kSurface3,
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  Text(
                                    '@${line.user}',
                                    style: const TextStyle(
                                      color: kGreen,
                                      fontSize: 11,
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                  const Spacer(),
                                  Text(
                                    line.time,
                                    style: const TextStyle(color: kMuted, fontSize: 9),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 2),
                              Text(
                                line.text,
                                style: const TextStyle(color: kInk, fontSize: 12),
                              ),
                            ],
                          ),
                        ),
                    ],
                  ),
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: kSurface3,
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: const Text(
                    'SIMULASI MANUAL. Tidak terhubung ke API TikTok, tidak ada auto-DM. '
                    'CTA tetap dimulai dari penonton. Harga dan supplier tidak ditampilkan. '
                    'Konsol ini tidak memuat pratinjau/iframe; cek theater dari perangkat lain.',
                    style: TextStyle(color: kMuted, fontSize: 11, height: 1.4),
                  ),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 8),
                  Text(_error!, style: const TextStyle(color: Colors.red, fontSize: 11)),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _infoCard(String text) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: kSurface3,
        borderRadius: BorderRadius.circular(10),
      ),
      child: Text(text, style: const TextStyle(color: kMuted, fontSize: 11)),
    );
  }

  Widget _sectionTitle(String title) => Text(
        title,
        style: const TextStyle(
          color: kGreen,
          fontSize: 11,
          fontWeight: FontWeight.w800,
          letterSpacing: 1.2,
        ),
      );

  Widget _statusCard() {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF0A1712), Color(0xFF10261C)],
        ),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.science_outlined, color: kGold, size: 16),
              const SizedBox(width: 8),
              Text(
                _scene.toUpperCase(),
                style: const TextStyle(
                  color: Color(0xFFE8F3EE),
                  fontSize: 14,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const Spacer(),
              Text(
                _status,
                style: const TextStyle(color: Color(0xFF7ED5B2), fontSize: 10),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'Tema: $_theme',
            style: const TextStyle(color: Color(0xFFDCEBE4), fontSize: 12),
          ),
          Text(
            'CTA: $_cta · $_products produk · channel $_channel',
            style: const TextStyle(color: Color(0xFF9CB4A9), fontSize: 11),
          ),
        ],
      ),
    );
  }
}

class _ChatLine {
  const _ChatLine(this.user, this.text, this.time);

  final String user;
  final String text;
  final String time;
}
