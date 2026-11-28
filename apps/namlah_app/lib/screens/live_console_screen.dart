import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../theme.dart';

/// Konsol sutradara Live Console untuk dua tema: ALKAFF dan SCENT.
///
/// TIDAK memakai iframe/pratinjau. Perintah dikirim ke bus kontrol tema
/// (`/alkaff/control` atau `/scent/control` lewat proxy same-origin), lalu
/// theater yang dibuka di perangkat lain melakukan polling.
///
/// Ini SIMULASI: bukan API TikTok, tidak ada auto-DM, dan CTA tetap
/// dimulai dari penonton.
enum LiveConsoleTheme { alkaff, scent }

class LiveConsoleConfig {
  const LiveConsoleConfig({
    required this.id,
    required this.label,
    required this.theaterBase,
    required this.controlBase,
    required this.source,
    required this.keywords,
    required this.defaultComment,
    required this.rewardEnabled,
  });

  final String id;
  final String label;
  final String theaterBase;
  final String controlBase;
  final String source;
  final List<String> keywords;
  final String defaultComment;
  final bool rewardEnabled;

  String get statePath => '$controlBase/state';
}

const Map<LiveConsoleTheme, LiveConsoleConfig> kLiveConsoleThemes = {
  LiveConsoleTheme.alkaff: LiveConsoleConfig(
    id: 'alkaff',
    label: 'ALKAFF',
    theaterBase: 'https://alkaf.lokal.or.id',
    controlBase: '/alkaff/control',
    source: 'namlah-alkaff-console',
    keywords: ['kopi', 'vanilla', 'marbella', 'office', 'attar', 'floral', 'gift', 'oud'],
    defaultComment: 'kopi',
    rewardEnabled: true,
  ),
  LiveConsoleTheme.scent: LiveConsoleConfig(
    id: 'lokal',
    label: 'SCENT',
    theaterBase: 'https://scent.lokal.or.id',
    controlBase: '/scent/control',
    source: 'lokal-live-console',
    keywords: ['kopi dingin', 'marbella', 'office', 'hadiah', 'attar', 'urban', 'fruity'],
    defaultComment: 'kopi dingin',
    rewardEnabled: false,
  ),
};

class LiveConsoleScreen extends StatefulWidget {
  const LiveConsoleScreen({super.key, this.initialTheme = LiveConsoleTheme.alkaff});

  final LiveConsoleTheme initialTheme;

  @override
  State<LiveConsoleScreen> createState() => _LiveConsoleScreenState();
}

class _LiveConsoleScreenState extends State<LiveConsoleScreen> {
  static const List<String> _scenes = ['boot', 'scan', 'mix', 'analyze', 'result'];
  static const List<int> _coinTiers = [1, 2, 5, 10, 20];

  late final Dio _dio;
  Timer? _stateTimer;

  late LiveConsoleTheme _activeTheme;
  final _channelController = TextEditingController(text: 'live');
  final _username = TextEditingController(text: 'viewer_demo');
  final _comment = TextEditingController();
  final _speakText = TextEditingController();

  // Panel reward + decision engine.
  final _rewardAlias = TextEditingController(text: 'viewer_demo');
  final _rewardKeyword = TextEditingController(text: 'kopi dingin');
  final _rewardNotes = TextEditingController();
  final _rewardLabel = TextEditingController();
  final _adminToken = TextEditingController();

  final List<_ChatLine> _chat = [];
  String _channel = 'live';
  String _scene = 'boot';
  String _status = 'MENYIAPKAN';
  String _theme = '—';
  String _cta = '—';
  int _products = 0;
  String _quoteUrl = '';
  String _variant = 'EDT';
  bool _split = false;
  String _presenterMode = 'autopilot';
  String _robotAction = 'idle';
  bool _speaking = false;
  String? _error;

  Map<String, dynamic> _allowlist = {'products': {}, 'themes': []};
  String? _selectedProductRef;
  String? _selectedTheme;
  Map<String, dynamic>? _decision;
  String? _decisionError;
  String _points = '5';
  String _delivery = 'spray';
  String _intent = 'auto';
  bool _consentOptIn = false;
  String _odooSync = 'Draft lokal tersimpan. Sinkron Odoo opsional (perlu sesi login).';
  bool _deciding = false;
  String _rewardId = '';
  String _rewardStatus = '';
  String _rewardDecision = '';
  String _draftRef = '';
  String _adminDrafts = '—';
  List<dynamic> _adminDraftRows = const [];

  @override
  void initState() {
    super.initState();
    _activeTheme = widget.initialTheme;
    _comment.text = _config.defaultComment;
    _rewardKeyword.text = _config.defaultComment;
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
    _loadAllowlist();
  }

  @override
  void dispose() {
    _stateTimer?.cancel();
    _channelController.dispose();
    _username.dispose();
    _comment.dispose();
    _speakText.dispose();
    _rewardAlias.dispose();
    _rewardKeyword.dispose();
    _rewardNotes.dispose();
    _rewardLabel.dispose();
    _adminToken.dispose();
    _dio.close();
    super.dispose();
  }

  Future<void> _pollState() async {
    try {
      final response = await _dio.get(
        _statePath,
        queryParameters: {'channel': _channel},
      );
      if (!mounted) return;
      final data = response.data;
      if (data is! Map) return;
      // Bus ALKAFF membungkus state di `state`; bus SCENT mengembalikan
      // field state langsung di top-level. Terima keduanya supaya pemilih tema
      // memakai satu konsol.
      final wrapped = data['state'];
      final state = wrapped is Map ? wrapped : data;
      setState(() {
        _scene = '${state['scene'] ?? 'boot'}';
        _status = '${state['status'] ?? ''}';
        _theme = '${state['theme'] ?? '—'}';
        _cta = '${state['cta'] ?? '—'}';
        _products = state['products'] is int ? state['products'] as int : 0;
        _quoteUrl = '${state['quoteUrl'] ?? ''}';
        _split = state['split'] is bool ? state['split'] as bool : false;
        final mode = '${state['presenterMode'] ?? 'autopilot'}';
        if (['host', 'robot', 'autopilot'].contains(mode)) _presenterMode = mode;
        _robotAction = '${state['robotAction'] ?? 'idle'}';
        _speaking = state['speaking'] is bool ? state['speaking'] as bool : false;
        _rewardId = '${state['rewardId'] ?? ''}';
        _rewardStatus = '${state['rewardStatus'] ?? ''}';
        _rewardDecision = '${state['rewardDecision'] ?? ''}';
        _draftRef = '${state['draftRef'] ?? ''}';
      });
    } catch (_) {
      // Bus belum aktif — panel tetap menampilkan status terakhir.
    }
  }

  Future<void> _send(String command, [Map<String, dynamic> payload = const {}]) async {
    try {
      await _dio.post(
        _controlPath,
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

  /// Pilihan 1/2/3 mengikuti state machine teater 3D (WaitingChoice → Mixing).
  void _sendChoice(int choice) {
    final user = _username.text.trim().isEmpty ? 'viewer_demo' : _username.text.trim();
    final clock = DateTime.now().toString().split(' ').last.substring(0, 8);
    setState(() {
      _chat.insert(0, _ChatLine(user, '$choice', clock));
      if (_chat.length > 20) _chat.removeLast();
    });
    _send('chat', {'username': user, 'comment': '$choice'});
  }

  Future<void> _copyQuoteKeyword() async {
    final keyword = "DM ${_cta == '—' ? 'QUOTE' : _cta}";
    await Clipboard.setData(ClipboardData(text: keyword));
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Tersalin: $keyword — viewer yang memulai DM')),
    );
  }

  void _applyChannel(String value) {
    final next = value.trim().isEmpty ? 'live' : value.trim();
    setState(() {
      _channel = next;
      _channelController.text = next;
    });
    _pollState();
  }

  Future<void> _loadAllowlist() async {
    if (!_rewardEnabled) {
      _allowlist = {'products': {}, 'themes': []};
      return;
    }
    try {
      final response = await _dio.get('/alkaff/reward/allowlist');
      final data = response.data;
      if (data is! Map) return;
      final products = data['products'];
      final themes = data['themes'];
      if (!mounted) return;
      setState(() {
        if (products is Map) _allowlist = Map<String, dynamic>.from(data);
        if (themes is List && themes.isNotEmpty) {
          _selectedTheme ??= '${themes.first}';
        }
        if (products is Map && products.isNotEmpty) {
          _selectedProductRef ??= '${products.keys.first}';
        }
      });
    } catch (_) {
      // Allowlist belum tersedia; panel tetap bisa dipakai dengan input manual.
    }
  }

  String _errorFrom(Object error) {
    if (error is DioException) {
      final data = error.response?.data;
      if (data is Map && data['error'] != null) return '${data['error']}';
      return '${error.message}';
    }
    return '$error';
  }

  Future<void> _decide() async {
    setState(() {
      _deciding = true;
      _decisionError = null;
      _decision = null;
      _odooSync = 'Draft lokal tersimpan. Sinkron Odoo opsional (perlu sesi login).';
    });
    try {
      final response = await _dio.post('/alkaff/reward/decide', data: {
        'source': _source,
        'channel': _channel,
        'alias': _rewardAlias.text.trim(),
        'keyword': _rewardKeyword.text.trim(),
        'points': _points,
        'delivery': _delivery,
        'intent': _intent,
        'consentOptIn': _consentOptIn,
        'labelName': _consentOptIn ? _rewardLabel.text.trim() : '',
        'notesAman': _rewardNotes.text.trim(),
      });
      final data = response.data;
      if (!mounted) return;
      if (data is Map && data['ok'] == true) {
        setState(() => _decision = Map<String, dynamic>.from(data));
        final draft = data['draft'];
        if (draft is Map) await _syncDraftToOdoo(Map<String, dynamic>.from(draft));
      } else {
        setState(() => _decisionError = _errorFrom(data is Map && data['error'] != null
            ? data['error'] : 'Keputusan gagal'));
      }
    } catch (error) {
      if (!mounted) return;
      setState(() => _decisionError = _errorFrom(error));
    } finally {
      if (mounted) setState(() => _deciding = false);
    }
  }

  Future<void> _syncDraftToOdoo(Map<String, dynamic> draft) async {
    try {
      final response = await _dio.post('/alkaff/api/custom-request', data: {
        'jsonrpc': '2.0',
        'method': 'call',
        'id': 1,
        'params': {
          'alias': draft['alias'] ?? '',
          'labelName': draft['labelName'] ?? '',
          'consentOptIn': draft['consentOptIn'] == true,
          'themeRef': draft['themeRef'] ?? '',
          'notesAman': draft['notesAman'] ?? '',
          'bottleType': draft['bottleType'] ?? 'spray',
          'intent': draft['intent'] ?? 'custom',
          'reason': draft['reason'] ?? '',
        },
      });
      final payload = response.data;
      final result = payload is Map ? payload['result'] : null;
      if (result is Map && result['ok'] == true) {
        final saved = result['draft'];
        setState(() => _odooSync = 'Draft masuk Odoo: ${saved is Map ? saved['draftRef'] : 'ok'}'
            ' · status draft, belum dipublish.');
      } else {
        setState(() => _odooSync = 'Draft lokal tersimpan; Odoo: '
            '${result is Map ? (result['error'] ?? 'gagal') : 'sesi belum login'}');
      }
    } catch (_) {
      if (!mounted) return;
      setState(() => _odooSync = 'Draft lokal tersimpan; Odoo belum tersinkron '
          '(perlu sesi login Odoo di browser).');
    }
  }

  Future<void> _applyDecision() async {
    final decision = _decision;
    if (decision == null) return;
    if (decision['decision'] == 'custom_draft') {
      final command = decision['draftCommand'];
      final payload = command is Map ? command['payload'] : null;
      await _send('customDraft', payload is Map
          ? Map<String, dynamic>.from(payload)
          : <String, dynamic>{});
      return;
    }
    final payload = decision['rewardPayload'];
    if (payload is! Map) return;
    final out = Map<String, dynamic>.from(payload);
    // Operator boleh mengganti ref sebelum kirim; server tetap memverifikasi
    // allowlist + URL sebelum membuat QR.
    if (_selectedProductRef != null && _selectedProductRef!.isNotEmpty) {
      out['productRef'] = _selectedProductRef;
    }
    if (_selectedTheme != null && _selectedTheme!.isNotEmpty) {
      out['recipeRef'] = _selectedTheme;
    }
    await _send('reward', out);
  }

  Future<void> _loadAdminDrafts() async {
    final token = _adminToken.text.trim();
    if (token.isEmpty) {
      setState(() => _adminDrafts = 'Isi token admin dari environment dulu.');
      return;
    }
    try {
      final response = await _dio.get(
        '/alkaff/reward/drafts',
        options: Options(headers: {'X-Admin-Token': token}),
      );
      final data = response.data;
      final rows = data is Map && data['drafts'] is List ? data['drafts'] as List : const [];
      if (!mounted) return;
      setState(() {
        _adminDraftRows = rows;
        _adminDrafts = rows.isEmpty ? 'Belum ada draft.' : '${rows.length} draft ditemukan.';
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _adminDrafts = _errorFrom(error));
    }
  }

  Future<void> _reviewDraft(String ref, String action) async {
    final token = _adminToken.text.trim();
    if (token.isEmpty) return;
    try {
      await _dio.post(
        '/alkaff/reward/drafts/$ref/$action',
        data: {'source': 'alkaff-admin', 'adminToken': token, 'approvedBy': 'konsol'},
      );
      await _loadAdminDrafts();
    } catch (error) {
      if (!mounted) return;
      setState(() => _adminDrafts = _errorFrom(error));
    }
  }

  Map<String, dynamic> get _productsMap {
    final products = _allowlist['products'];
    if (products is! Map) return {};
    return Map<String, dynamic>.from(
      products.map((key, value) => MapEntry('$key', value)),
    );
  }

  List<String> get _themesList {
    final themes = _allowlist['themes'];
    if (themes is! List) return const [];
    return themes.map((item) => '$item').toList();
  }

  LiveConsoleConfig get _config => kLiveConsoleThemes[_activeTheme]!;
  String get _source => _config.source;
  String get _controlPath => _config.controlBase;
  String get _statePath => _config.statePath;
  List<String> get _scentKeywords => _config.keywords;
  bool get _rewardEnabled => _config.rewardEnabled;

  String get _theaterUrl =>
      '${_config.theaterBase}/?brand=${_config.id}&controls=0'
      '&channel=${Uri.encodeComponent(_channel)}';

  void _switchTheme(LiveConsoleTheme theme) {
    if (_activeTheme == theme) return;
    setState(() {
      _activeTheme = theme;
      _comment.text = _config.defaultComment;
      _rewardKeyword.text = _config.defaultComment;
      _quoteUrl = '';
      _decision = null;
      _decisionError = null;
      _rewardId = '';
      _rewardStatus = '';
      _rewardDecision = '';
    });
    _pollState();
    if (_rewardEnabled) _loadAllowlist();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Live Console · ${_config.label}')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(18),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 820),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                _sectionTitle('TEMA LIVE'),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  children: [
                    for (final theme in LiveConsoleTheme.values)
                      ChoiceChip(
                        label: Text(kLiveConsoleThemes[theme]!.label,
                            style: const TextStyle(fontSize: 11)),
                        selected: _activeTheme == theme,
                        onSelected: (_) => _switchTheme(theme),
                      ),
                  ],
                ),
                const SizedBox(height: 16),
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
                _sectionTitle('ALUR 3D · RESEP & QUOTATION'),
                const SizedBox(height: 8),
                _scentFlowPanel(),
                if (_rewardEnabled) ...[
                  const SizedBox(height: 16),
                  _sectionTitle('REWARD → PRODUK / DRAFT CUSTOM'),
                  const SizedBox(height: 8),
                  _rewardPanel(),
                ],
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
                    for (final keyword in _scentKeywords)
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

  /// Panel alur penuh Lokal Scent di dalam menu Sarang Semut:
  /// keyword → rekomendasi → pilih 1/2/3 → mixing → quotation → DM viewer.
  Widget _scentFlowPanel() {
    final waitingChoice = _status == 'waiting-choice';
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: kSurface3,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            waitingChoice
                ? 'Teater menunggu pilihan viewer: kirim 1 / 2 / 3.'
                : 'Komentar → rekomendasi → pilih 1/2/3 → mixing → quotation → DM.',
            style: const TextStyle(color: kMuted, fontSize: 11),
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 6,
            children: [
              for (final choice in [1, 2, 3])
                ActionChip(
                  label: Text('Pilih $choice', style: const TextStyle(fontSize: 11)),
                  onPressed: () => _sendChoice(choice),
                ),
            ],
          ),
          const SizedBox(height: 12),
          const Text('Pilih koin (simulasi efek, bukan pembayaran)',
              style: TextStyle(color: kMuted, fontSize: 10)),
          const SizedBox(height: 6),
          Wrap(
            spacing: 6,
            children: [
              for (final coins in _coinTiers)
                ActionChip(
                  label: Text('$coins koin', style: const TextStyle(fontSize: 11)),
                  onPressed: () => _send('gift', {'tier': coins}),
                ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: DropdownButtonFormField<String>(
                  key: ValueKey(_variant),
                  initialValue: _variant,
                  isDense: true,
                  decoration: const InputDecoration(
                    labelText: 'Variant quotation',
                    isDense: true,
                  ),
                  items: const [
                    DropdownMenuItem(value: 'EDT', child: Text('EDT')),
                    DropdownMenuItem(value: 'EDP', child: Text('EDP')),
                    DropdownMenuItem(value: 'EXTRAIT', child: Text('EXTRAIT')),
                  ],
                  onChanged: (value) {
                    if (value != null) {
                      setState(() => _variant = value);
                      _send('variant', {
                        'userId': _username.text.trim().isEmpty
                            ? 'viewer_demo'
                            : _username.text.trim(),
                        'variant': value,
                      });
                    }
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          const Text('Quotation', style: TextStyle(color: kMuted, fontSize: 10)),
          const SizedBox(height: 4),
          SelectableText(
            _quoteUrl.isEmpty ? 'Belum ada quotation dari theater.' : _quoteUrl,
            style: const TextStyle(color: kGreen, fontSize: 12),
          ),
          const SizedBox(height: 8),
          OutlinedButton.icon(
            onPressed: _quoteUrl.isEmpty ? null : _copyQuoteKeyword,
            icon: const Icon(Icons.copy_all_outlined, size: 18),
            label: const Text('Salin keyword DM'),
          ),
        ],
      ),
    );
  }

  Widget _rewardPanel() {
    final products = _productsMap;
    final themes = _themesList;
    final decision = _decision;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: kSurface3,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _rewardAlias,
                  decoration: const InputDecoration(
                    labelText: 'Alias penonton', prefixText: '@', isDense: true,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: TextField(
                  controller: _rewardKeyword,
                  decoration: const InputDecoration(
                    labelText: 'Tema / keyword', isDense: true,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              for (final value in ['1', '5'])
                ChoiceChip(
                  label: Text('$value poin', style: const TextStyle(fontSize: 11)),
                  selected: _points == value,
                  onSelected: (_) => setState(() => _points = value),
                ),
              const SizedBox(width: 4),
              DropdownButton<String>(
                value: _delivery,
                isDense: true,
                items: const [
                  DropdownMenuItem(value: 'rollon', child: Text('Roll-on')),
                  DropdownMenuItem(value: 'spray', child: Text('Spray')),
                  DropdownMenuItem(value: 'usap', child: Text('Usap')),
                ],
                onChanged: (value) {
                  if (value != null) setState(() => _delivery = value);
                },
              ),
              DropdownButton<String>(
                value: _intent,
                isDense: true,
                items: const [
                  DropdownMenuItem(value: 'auto', child: Text('Otomatis')),
                  DropdownMenuItem(value: 'existing', child: Text('Existing')),
                  DropdownMenuItem(value: 'custom', child: Text('Custom/rebrand')),
                ],
                onChanged: (value) {
                  if (value != null) setState(() => _intent = value);
                },
              ),
            ],
          ),
          const SizedBox(height: 8),
          if (themes.isNotEmpty)
            DropdownButtonFormField<String>(
              initialValue: _selectedTheme ?? themes.first,
              isDense: true,
              decoration: const InputDecoration(labelText: 'Resep/tema allowlist', isDense: true),
              items: [
                for (final theme in themes)
                  DropdownMenuItem(value: theme, child: Text(theme)),
              ],
              onChanged: (value) {
                if (value != null) setState(() => _selectedTheme = value);
              },
            ),
          if (products.isNotEmpty) ...[
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              initialValue: _selectedProductRef ?? products.keys.first,
              isDense: true,
              decoration: const InputDecoration(labelText: 'Produk allowlist', isDense: true),
              items: [
                for (final entry in products.entries)
                  DropdownMenuItem(
                    value: entry.key,
                    child: Text('${entry.key} · ${entry.value['name'] ?? ''}'),
                  ),
              ],
              onChanged: (value) {
                if (value != null) setState(() => _selectedProductRef = value);
              },
            ),
          ],
          const SizedBox(height: 8),
          TextField(
            controller: _rewardNotes,
            maxLines: 2,
            decoration: const InputDecoration(
              labelText: 'Notes aman (edukasi; bukan formula produksi)',
              isDense: true,
            ),
          ),
          const SizedBox(height: 6),
          CheckboxListTile(
            value: _consentOptIn,
            dense: true,
            contentPadding: EdgeInsets.zero,
            title: const Text('Opt-in: nama boleh jadi label produk nyata',
                style: TextStyle(fontSize: 11)),
            onChanged: (value) => setState(() => _consentOptIn = value == true),
          ),
          if (_consentOptIn)
            TextField(
              controller: _rewardLabel,
              decoration: const InputDecoration(
                labelText: 'Label nama penonton', isDense: true,
              ),
            ),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: FilledButton.icon(
                  onPressed: _deciding ? null : _decide,
                  icon: const Icon(Icons.auto_awesome_outlined, size: 18),
                  label: Text(_deciding ? 'Menganalisis…' : 'Analisis'),
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: decision == null ? null : _applyDecision,
                  icon: const Icon(Icons.send_rounded, size: 18),
                  label: const Text('Terapkan'),
                ),
              ),
            ],
          ),
          if (_decisionError != null) ...[
            const SizedBox(height: 8),
            Text(_decisionError!, style: const TextStyle(color: Colors.red, fontSize: 11)),
          ],
          if (decision != null) ...[
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: const Color(0xFF0A1712),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Keputusan: ${decision['decision']}',
                    style: const TextStyle(color: kGold, fontSize: 12, fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 4),
                  Text('${decision['reason'] ?? ''}',
                      style: const TextStyle(color: kMuted, fontSize: 11)),
                  const SizedBox(height: 4),
                  Text('${decision['notice'] ?? ''}',
                      style: const TextStyle(color: kMuted, fontSize: 10, height: 1.4)),
                  if (decision['product'] is Map)
                    Text(
                      'Produk: ${decision['product']['ref']} · ${decision['product']['name']}',
                      style: const TextStyle(color: kGreen, fontSize: 11),
                    ),
                  if (decision['draft'] is Map)
                    Text(
                      'Draft: ${decision['draft']['draftRef']} · ${decision['draft']['status']}',
                      style: const TextStyle(color: kGreen, fontSize: 11),
                    ),
                  const SizedBox(height: 4),
                  Text(_odooSync, style: const TextStyle(color: kMuted, fontSize: 10)),
                ],
              ),
            ),
          ],
          const SizedBox(height: 8),
          Wrap(
            spacing: 6,
            children: [
              ActionChip(
                label: const Text('Ulangi QR'),
                onPressed: _rewardId.isEmpty
                    ? null
                    : () => _send('rewardReplay', {'rewardId': _rewardId}),
              ),
              ActionChip(
                label: const Text('Hapus'),
                onPressed: () => _send('rewardClear', {'rewardId': _rewardId}),
              ),
              ActionChip(
                label: const Text('Cabut'),
                onPressed: _rewardId.isEmpty
                    ? null
                    : () => _send('rewardRevoke', {'rewardId': _rewardId}),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            'Reward: $_rewardId · $_rewardStatus · $_rewardDecision · $_draftRef',
            style: const TextStyle(color: kMuted, fontSize: 10),
          ),
          const Divider(height: 20),
          TextField(
            controller: _adminToken,
            obscureText: true,
            decoration: const InputDecoration(
              labelText: 'Token admin (dari environment, tidak disimpan)',
              isDense: true,
            ),
          ),
          const SizedBox(height: 6),
          OutlinedButton.icon(
            onPressed: _loadAdminDrafts,
            icon: const Icon(Icons.admin_panel_settings_outlined, size: 18),
            label: const Text('Muat draft untuk review'),
          ),
          const SizedBox(height: 4),
          Text(_adminDrafts, style: const TextStyle(color: kMuted, fontSize: 10)),
          for (final row in _adminDraftRows.take(5))
            if (row is Map)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        '${row['draftRef']} · ${row['status']} · ${row['alias']}',
                        style: const TextStyle(color: kMuted, fontSize: 10),
                      ),
                    ),
                    TextButton(
                      onPressed: () => _reviewDraft('${row['draftRef']}', 'approve'),
                      child: const Text('Setujui'),
                    ),
                    TextButton(
                      onPressed: () => _reviewDraft('${row['draftRef']}', 'reject'),
                      child: const Text('Tolak'),
                    ),
                  ],
                ),
              ),
          const SizedBox(height: 6),
          const Text(
            'QR hanya untuk produk existing terverifikasi. Custom draft tidak '
            'memiliki QR, harga, atau janji produk jadi. Pembelian tetap '
            'dimulai penonton; tidak ada auto-cart/auto-DM.',
            style: TextStyle(color: kMuted, fontSize: 10, height: 1.4),
          ),
        ],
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
