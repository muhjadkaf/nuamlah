// ignore: deprecated_member_use, avoid_web_libraries_in_flutter — konsol web sengaja memakai dart:html untuk iframe + postMessage.
import 'dart:convert';
import 'dart:html' as html;
import 'dart:ui_web' as ui_web;

import 'package:flutter/material.dart';

import '../theme.dart';

/// Konsol manual untuk mengendalikan Alkaff Scent Theater di iframe.
///
/// Ini SIMULASI: tidak terhubung ke API TikTok dan tidak mengirim DM.
/// Perintah dikirim lewat postMessage ke https://alkaff.lokal.or.id.
class AlkaffLiveConsoleScreen extends StatefulWidget {
  const AlkaffLiveConsoleScreen({super.key});

  @override
  State<AlkaffLiveConsoleScreen> createState() => _AlkaffLiveConsoleScreenState();
}

class _AlkaffLiveConsoleScreenState extends State<AlkaffLiveConsoleScreen> {
  static const String _theaterOrigin = 'https://alkaff.lokal.or.id';
  static const String _theaterUrl = '$_theaterOrigin/?controls=0';
  static const String _source = 'namlah-alkaff-console';
  static const List<String> _scenes = ['boot', 'scan', 'mix', 'analyze', 'result'];

  static int _seq = 0;
  late final String _viewType = 'namlah-alkaff-console-${_seq++}';
  late html.IFrameElement _frame;
  late html.EventListener _stateListener;

  final _username = TextEditingController(text: 'viewer_demo');
  final _comment = TextEditingController(text: 'kopi dingin');

  final List<_ChatLine> _chat = [];
  String _scene = 'boot';
  String _status = 'MENYIAPKAN';
  String _theme = '—';
  String _cta = '—';
  int _products = 0;
  bool _split = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _frame = html.IFrameElement()
      ..src = _theaterUrl
      ..style.border = '0'
      ..style.width = '100%'
      ..style.height = '100%'
      ..allow = 'fullscreen; autoplay; clipboard-write';
    ui_web.platformViewRegistry.registerViewFactory(
      _viewType,
      (int viewId) => _frame,
    );
    _stateListener = (event) => _onTheaterMessage(event);
    html.window.addEventListener('message', _stateListener);
  }

  @override
  void dispose() {
    html.window.removeEventListener('message', _stateListener);
    _username.dispose();
    _comment.dispose();
    super.dispose();
  }

  void _onTheaterMessage(html.Event event) {
    if (event is! html.MessageEvent) return;
    if (event.origin != _theaterOrigin) return;
    Map<String, dynamic> data;
    try {
      final raw = event.data;
      if (raw is String) {
        data = Map<String, dynamic>.from(jsonDecode(raw) as Map);
      } else if (raw is Map) {
        data = Map<String, dynamic>.from(raw);
      } else {
        return;
      }
    } catch (_) {
      return;
    }
    if (data['source'] != 'alkaff-app') return;
    if (!mounted) return;
    setState(() {
      _scene = '${data['scene'] ?? 'boot'}';
      _status = '${data['status'] ?? ''}';
      _theme = '${data['theme'] ?? '—'}';
      _cta = '${data['cta'] ?? '—'}';
      _products = data['products'] is int ? data['products'] as int : 0;
      _split = data['split'] is bool ? data['split'] as bool : false;
      _error = null;
    });
  }

  void _send(String command, [Map<String, dynamic> payload = const {}]) {
    final message = jsonEncode({
      'source': _source,
      'command': command,
      'payload': payload,
    });
    _frame.contentWindow?.postMessage(message, _theaterOrigin);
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

  void _openFullTheater() {
    html.window.open('$_theaterOrigin/?controls=0', 'alkaff_theater');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Alkaff Live Console'),
        actions: [
          IconButton(
            tooltip: 'Buka theater penuh',
            icon: const Icon(Icons.open_in_new_rounded),
            onPressed: _openFullTheater,
          ),
        ],
      ),
      body: LayoutBuilder(
        builder: (context, constraints) {
          if (constraints.maxWidth >= 1100) {
            return Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Expanded(flex: 3, child: _preview()),
                SizedBox(width: 340, child: _panel()),
              ],
            );
          }
          return SingleChildScrollView(
            child: Column(
              children: [
                SizedBox(height: 340, child: _preview()),
                _panel(),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _preview() {
    return Container(
      color: const Color(0xFF050B09),
      padding: const EdgeInsets.all(16),
      child: Column(
        children: [
          Row(
            children: [
              const Icon(Icons.monitor_rounded, color: kGold, size: 18),
              const SizedBox(width: 8),
              const Text(
                'PRATINJAU THEATER',
                style: TextStyle(color: kGold, fontSize: 12, letterSpacing: 1.6),
              ),
              const Spacer(),
              Text(
                _status,
                style: const TextStyle(color: Color(0xFF7ED5B2), fontSize: 12),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Expanded(
            child: Center(
              child: AspectRatio(
                aspectRatio: 16 / 9,
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(14),
                  child: HtmlElementView(viewType: _viewType),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _panel() {
    return Container(
      decoration: BoxDecoration(
        color: kCream,
        border: Border(left: BorderSide(color: kLine)),
      ),
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _sectionTitle('STATUS ADEGAN'),
            const SizedBox(height: 8),
            _statusCard(),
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
                'CTA tetap dimulai dari penonton. Harga dan supplier tidak ditampilkan.',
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
                style: const TextStyle(color: Color(0xFFE8F3EE), fontSize: 14, fontWeight: FontWeight.w700),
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
            'CTA: $_cta · $_products produk',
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
