import 'dart:async';

import 'package:flutter/material.dart';
import 'dart:convert';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';

import '../scent_console/api.dart';
import '../scent_console/contracts.dart';
import '../theme.dart';
import '../widgets/scent_console_embed.dart';
import '../widgets/scent_bottle_editor_native.dart';
import '../widgets/scent_theater_native.dart';

class LiveConsoleProfile {
  LiveConsoleProfile({required this.id, required this.name, required this.target, required this.keyword, this.channel = 'live', this.theaterUrl = ''});
  final String id; String name; String target; String keyword; String channel; String theaterUrl;
  Map<String, dynamic> toJson() => {'id': id, 'name': name, 'target': target, 'keyword': keyword, 'channel': channel, 'theaterUrl': theaterUrl};
  static LiveConsoleProfile fromJson(Map<String, dynamic> j) => LiveConsoleProfile(id: '${j['id'] ?? ''}', name: '${j['name'] ?? 'Profil'}', target: '${j['target'] ?? 'lokal'}', keyword: '${j['keyword'] ?? 'kopi dingin'}', channel: '${j['channel'] ?? 'live'}', theaterUrl: '${j['theaterUrl'] ?? ''}');
}

/// Live Console - konsol sutradara universal (LOKAL/ALKAFF/Retro/profil custom).
/// Semua perintah theater lewat gateway same-origin `/scent/console/v1/`.
class AlkaffLiveConsoleScreen extends StatefulWidget {
  const AlkaffLiveConsoleScreen({super.key});

  @override
  State<AlkaffLiveConsoleScreen> createState() => _AlkaffLiveConsoleScreenState();
}

class _AlkaffLiveConsoleScreenState extends State<AlkaffLiveConsoleScreen> {
  static const Duration _pollInterval = Duration(milliseconds: 1500);

  late final ScentConsoleApi _api;
  Timer? _stateTimer;
  bool _polling = false;

  final _channelController = TextEditingController(text: 'live');
  final _username = TextEditingController(text: 'viewer_demo');
  final _comment = TextEditingController(text: 'kopi dingin');
  final _speakText = TextEditingController();
  final _liveUsername = TextEditingController();

  // Panel reward + decision engine (Alkaff-only).
  final _rewardAlias = TextEditingController(text: 'viewer_demo');
  final _rewardKeyword = TextEditingController(text: 'kopi dingin');
  final _rewardNotes = TextEditingController();
  final _rewardLabel = TextEditingController();
  final _adminToken = TextEditingController();

  final List<_ChatLine> _chat = [];
  String _target = 'lokal';
  List<ScentTarget> _targets = fallbackScentTargets;
  ScentCapabilities _capabilities = ScentCapabilities.fallback('lokal');
  ScentStateSnapshot _state = const ScentStateSnapshot();
  String _theaterUrl = defaultLokalTheaterUrl;
  String _channel = 'live';
  String _scene = 'boot';
  String _status = 'MENYIAPKAN';
  String _theme = 'â€”';
  String _cta = 'â€”';
  int _products = 0;
  String _quoteUrl = '';
  String _variant = 'EDT';
  bool _split = false;
  String _theaterMode = 'native'; // native | web
  String _presenterMode = 'autopilot';
  String _robotAction = 'idle';
  bool _speaking = false;
  int _bottleNumber = 12;
  List<dynamic> _giftQueue = const [];
  List<dynamic> _liveEvents = const [];
  int _eventCursor = 0;
  String? _queueError;
  String? _error;
  ScentLiveStatus _liveStatus = const ScentLiveStatus();
  CoinDriveState _coinDrive = const CoinDriveState();
  bool _liveBusy = false;
  DateTime _lastLiveRefresh = DateTime.fromMillisecondsSinceEpoch(0);

  Map<String, dynamic> _allowlist = {'products': {}, 'themes': []};
  String? _selectedProductRef;
  String? _selectedTheme;
  String _liveThemePresetId = 'scent-kopi';
  List<LiveConsoleProfile> _profiles = [];
  String _activeProfileId = 'lokal';
  Map<String, dynamic>? _decision;
  String? _decisionError;
  List<Map<String, dynamic>> _odooProducts = const [];
  bool _odooLoading = false;
  String? _odooError;
  // Master plan: custom parfum components/draft
  List<Map<String, dynamic>> _compBottles = const [], _compCaps = const [], _compLiquids = const [];
  bool _compLoading = false; String? _compError;
  Map<String, dynamic>? _draftBottle, _draftCap;
  final List<Map<String, dynamic>> _draftMix = [];
  final _draftCustomer = TextEditingController(text: 'Customer LIVE');
  final _draftBrand = TextEditingController();
  final _stickerText = TextEditingController(text: 'Nama Pemesan');
  final _stickerAssetUrl = TextEditingController();
  double _stickerScale = 1.0, _stickerX = 0, _stickerY = 0.18, _stickerRot = 0;
  double _rackScale = 1.0, _rackX = 0, _rackY = 0, _rackZ = 0;
  String _bgColor = '#0b1418';
  String _scenePropId = 'racks';
  bool _scenePropVisible = true;
  final _assetUrlCtrl = TextEditingController();
  final _bannerUrlCtrl = TextEditingController();
  final _bgUrlCtrl = TextEditingController();
  String _matTarget = 'bottle';
  String _matColor = '#c8a96a';
  double _matMetalness = 0.2;
  double _matRoughness = 0.5;
  double _matOpacity = 1.0;
  double _matUvOffsetX = 0.0;
  double _matUvOffsetY = 0.0;
  double _matUvScaleX = 1.0;
  double _matUvScaleY = 1.0;
  double _matUvRot = 0.0;
  String? _compatWarning;
  String _draftStatus = 'Belum ada draft';
  Map<String, dynamic>? _customProduct;
  Map<String, dynamic>? _lastQuotation;
  Map<String, dynamic>? _activeOdooProduct;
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
  String _adminDrafts = 'â€”';
  List<dynamic> _adminDraftRows = const [];


  List<LiveConsoleProfile> _defaultProfiles() => [
    LiveConsoleProfile(id: 'lokal', name: 'LOKAL / Scent', target: 'lokal', keyword: 'kopi dingin'),
    LiveConsoleProfile(id: 'alkaff', name: 'ALKAFF', target: 'alkaff', keyword: 'marbella'),
    LiveConsoleProfile(id: 'retro', name: 'Retro', target: 'lokal', keyword: 'retro', channel: 'retro'),
  ];

  Future<void> _loadProfiles() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString('live_console_profiles');
    if (raw != null && raw.isNotEmpty) {
      try {
        final list = (jsonDecode(raw) as List).whereType<Map>().map((e) => LiveConsoleProfile.fromJson(Map<String, dynamic>.from(e))).toList();
        if (list.isNotEmpty) _profiles = list;
      } catch (_) {}
    }
    if (_profiles.isEmpty) _profiles = _defaultProfiles();
    _activeProfileId = prefs.getString('live_console_active_profile') ?? _profiles.first.id;
    if (!_profiles.any((p) => p.id == _activeProfileId)) _activeProfileId = _profiles.first.id;
  }

  Future<void> _saveProfiles() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('live_console_profiles', jsonEncode(_profiles.map((p) => p.toJson()).toList()));
    await prefs.setString('live_console_active_profile', _activeProfileId);
  }

  LiveConsoleProfile get _activeProfile => _profiles.firstWhere((p) => p.id == _activeProfileId, orElse: () => _profiles.isNotEmpty ? _profiles.first : _defaultProfiles().first);

  Future<void> _applyProfile(LiveConsoleProfile p, {bool persist = true}) async {
    _activeProfileId = p.id;
    final nextTarget = p.target == 'alkaff' ? 'alkaff' : 'lokal';
    _channel = p.channel.isEmpty ? 'live' : p.channel;
    _channelController.text = _channel;
    _comment.text = p.keyword;
    if (p.theaterUrl.isNotEmpty) _theaterUrl = p.theaterUrl;
    if (persist) await _saveProfiles();
    if (_target != nextTarget) {
      await _changeTarget(nextTarget);
    } else {
      _target = nextTarget;
      await _loadTargetData();
      await _loadAllowlist();
    }
    if (mounted) setState(() {});
  }

  Future<void> _addOrEditProfile({LiveConsoleProfile? existing}) async {
    final name = TextEditingController(text: existing?.name ?? '');
    final keyword = TextEditingController(text: existing?.keyword ?? 'kopi dingin');
    final channel = TextEditingController(text: existing?.channel ?? 'live');
    final theaterUrl = TextEditingController(text: existing?.theaterUrl ?? '');
    String target = existing?.target ?? 'lokal';
    final ok = await showDialog<bool>(context: context, builder: (ctx) => StatefulBuilder(builder: (ctx, setD) => AlertDialog(
      title: Text(existing == null ? 'Tambah Profil Console' : 'Edit Profil Console'),
      content: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min, children: [
        TextField(controller: name, decoration: const InputDecoration(labelText: 'Nama profil')),
        DropdownButtonFormField<String>(value: target, decoration: const InputDecoration(labelText: 'Target'), items: const [DropdownMenuItem(value:'lokal', child: Text('LOKAL/Scent')), DropdownMenuItem(value:'alkaff', child: Text('ALKAFF'))], onChanged: (v){ setD(()=> target = v ?? 'lokal'); }),
        TextField(controller: keyword, decoration: const InputDecoration(labelText: 'Keyword default')),
        TextField(controller: channel, decoration: const InputDecoration(labelText: 'Channel')),
        TextField(controller: theaterUrl, decoration: const InputDecoration(labelText: 'Theater URL (opsional)')),
      ])),
      actions: [TextButton(onPressed: ()=>Navigator.pop(ctx,false), child: const Text('Batal')), FilledButton(onPressed: ()=>Navigator.pop(ctx,true), child: const Text('Simpan'))],
    )));
    if (ok != true) return;
    final id = existing?.id ?? 'p-${DateTime.now().millisecondsSinceEpoch.toRadixString(36)}';
    final prof = LiveConsoleProfile(id: id, name: name.text.trim().isEmpty ? 'Profil' : name.text.trim(), target: target, keyword: keyword.text.trim().isEmpty ? 'kopi dingin' : keyword.text.trim(), channel: channel.text.trim().isEmpty ? 'live' : channel.text.trim(), theaterUrl: theaterUrl.text.trim());
    setState(() {
      final idx = _profiles.indexWhere((p) => p.id == id);
      if (idx >= 0) _profiles[idx] = prof; else _profiles.add(prof);
      _activeProfileId = prof.id;
    });
    await _saveProfiles();
    await _applyProfile(prof, persist: true);
  }

  Future<void> _deleteProfile(LiveConsoleProfile p) async {
    if (_profiles.length <= 1) return;
    setState(() { _profiles.removeWhere((x) => x.id == p.id); if (_activeProfileId == p.id) _activeProfileId = _profiles.first.id; });
    await _saveProfiles();
    await _applyProfile(_activeProfile, persist: true);
  }
  @override
  void initState() {
    super.initState();
    _api = ScentConsoleApi();
    WidgetsBinding.instance.addPostFrameCallback((_) { if (mounted) _fetchOdooProducts(); });
    _stateTimer = Timer.periodic(_pollInterval, (_) => _pollState());
    _initialize();
  }

  @override
  void dispose() {
    _stateTimer?.cancel();
    _channelController.dispose();
    _username.dispose();
    _comment.dispose();
    _draftCustomer.dispose();
    _draftBrand.dispose();
    _stickerText.dispose();
    _stickerAssetUrl.dispose();
    _assetUrlCtrl.dispose();
    _bannerUrlCtrl.dispose();
    _bgUrlCtrl.dispose();
    _speakText.dispose();
    _liveUsername.dispose();
    _rewardAlias.dispose();
    _rewardKeyword.dispose();
    _rewardNotes.dispose();
    _rewardLabel.dispose();
    _adminToken.dispose();
    _api.close();
    super.dispose();
  }

  String get _busSource => _target == 'alkaff'
      ? alkaffLegacySource
      : scentConsoleSource;

  String get _targetLabel {
    for (final target in _targets) {
      if (target.id == _target) return target.label;
    }
    return _target == 'alkaff'
        ? 'ALKAFF Â· alkaff.lokal.or.id'
        : 'LOKAL Â· scent.lokal.or.id';
  }

  String get _brand => _capabilities.brand.isEmpty
      ? _target
      : _capabilities.brand;

  List<String> get _quickKeywords => _target == 'alkaff'
      ? const [
          'kopi dingin', 'vanilla', 'marbella', 'attar', 'floral', 'gift',
          'oud', 'kopi',
        ]
      : const [
          'kopi', 'vanilla', 'marbella', 'office', 'attar', 'floral', 'gift',
          'oud',
        ];

  List<ScentLiveThemePreset> get _liveThemeOptions =>
      scentLiveThemesFor(_target);

  ScentLiveThemePreset get _activeLiveTheme {
    for (final preset in _liveThemeOptions) {
      if (preset.id == _liveThemePresetId) return preset;
    }
    return _liveThemeOptions.first;
  }

  int get _shapeMax =>
      _capabilities.shapeCount > 1 ? _capabilities.shapeCount : 100;

  List<String> get _scenes {
    if (_capabilities.scenes.isNotEmpty) return _capabilities.scenes;
    return defaultScenes;
  }

  List<int> get _coinTiers {
    if (_capabilities.coinTiers.isNotEmpty) return _capabilities.coinTiers;
    return defaultCoinTiers;
  }

  Future<void> _initialize() async {
    await _loadProfiles();
    try {
      final targets = await _api.fetchTargets();
      if (!mounted) return;
      setState(() => _targets = targets);
    } catch (_) {}
    await _applyProfile(_activeProfile, persist: false);
  }

  /// Ganti target tanpa reload aplikasi: reset status, muat capabilities,
  /// polling state, perbarui theater URL, dan ganti profil keyword/source.
  Future<void> _changeTarget(String next) async {
    if (next == _target) return;
    setState(() {
      _target = next;
      _resetForTarget(next);
    });
    await _loadTargetData();
  }

  void _resetForTarget(String target) {
    _channel = 'live';
    _channelController.text = 'live';
    _scene = 'boot';
    _status = 'MENYIAPKAN';
    _theme = 'â€”';
    _cta = 'â€”';
    _liveThemePresetId = scentLiveThemesFor(target).first.id;
    _products = 0;
    _quoteUrl = '';
    _variant = 'EDT';
    _split = false;
    _presenterMode = 'autopilot';
    _robotAction = 'idle';
    _speaking = false;
    _state = const ScentStateSnapshot();
    _capabilities = ScentCapabilities.fallback(target);
    _chat.clear();
    _giftQueue = const [];
    _liveEvents = const [];
    _eventCursor = 0;
    _queueError = null;
    _error = null;
    _liveStatus = const ScentLiveStatus();
    _coinDrive = const CoinDriveState();
    _liveBusy = false;
    _lastLiveRefresh = DateTime.fromMillisecondsSinceEpoch(0);
    _decision = null;
    _decisionError = null;
    _theaterUrl = target == 'alkaff'
        ? defaultAlkaffTheaterUrl
        : defaultLokalTheaterUrl;
  }

  Future<void> _loadTargetData() async {
    try {
      final capabilities = await _api.fetchCapabilities(_target);
      if (mounted) setState(() => _capabilities = capabilities);
    } catch (error) {
      if (mounted) {
        setState(() => _error = 'Capabilities belum dimuat: ${_errorFrom(error)}');
      }
    }
    await _refreshTheaterUrl();
    await _refreshGiftQueue();
    await _refreshLiveEvents();
    await _refreshLiveAndCoinDrive(force: true);
    unawaited(_pollState());
  }

  Future<void> _refreshTheaterUrl() async {
    try {
      final url = await _api.fetchTheaterUrl(
        target: _target,
        channel: _channel,
        fallback: _theaterUrl,
      );
      if (mounted) setState(() => _theaterUrl = url);
    } catch (_) {
      // URL fallback dari target tetap ditampilkan.
    }
  }

  Future<void> _pollState() async {
    if (_polling) return;
    _polling = true;
    try {
      final snapshot = await _api.fetchState(
        target: _target,
        channel: _channel,
      );
      if (!mounted) return;
      setState(() {
        _state = snapshot;
        _scene = snapshot.scene;
        _status = snapshot.status;
        _theme = snapshot.theme;
        _cta = snapshot.cta;
        _products = snapshot.products;
        _quoteUrl = snapshot.quoteUrl;
        _variant = snapshot.variant;
        _split = snapshot.split;
        _presenterMode = snapshot.presenterMode;
        _robotAction = snapshot.robotAction;
        _speaking = snapshot.speaking;
        final shape = snapshot.bottleShape;
        if (shape >= 1 && shape <= _shapeMax) _bottleNumber = shape;
        _rewardId = snapshot.rewardId;
        _rewardStatus = snapshot.rewardStatus;
        _rewardDecision = snapshot.rewardDecision;
        _draftRef = snapshot.draftRef;
      });
      unawaited(_refreshLiveAndCoinDrive());
    } catch (_) {
      // Bus belum aktif â€” panel tetap menampilkan status terakhir.
    } finally {
      _polling = false;
    }
  }


  Future<void> _fetchTheaterComponents() async {
    if (_compLoading) return;
    setState(() { _compLoading = true; _compError = null; });
    try {
      final api = context.read<ApiClient>();
      final results = await Future.wait([
        api.fetchTheaterComponents(kind: 'bottle', limit: 30),
        api.fetchTheaterComponents(kind: 'cap', limit: 30),
        api.fetchTheaterComponents(kind: 'liquid', limit: 40),
      ]);
      if (!mounted) return;
      setState(() {
        _compBottles = results[0]; _compCaps = results[1]; _compLiquids = results[2]; _compLoading = false;
        if (_compBottles.isEmpty && _compCaps.isEmpty && _compLiquids.isEmpty) {
          _compError = 'Komponen Odoo belum ditemukan. Gunakan kategori Bottle/Cap/Perfume Liquid, atau lanjutkan dengan draft manual.';
        }
      });
    } catch (e) {
      if (!mounted) return;
      setState(() { _compLoading = false; _compError = 'Gagal memuat komponen: $e'; });
    }
  }

  void _addMixIngredient(Map<String, dynamic> p) {
    final name = '${p['name'] ?? 'Parfum'}';
    final color = _extractLiquidColor(p);
    setState(() {
      _draftMix.add({'odooId': p['id'], 'sku': p['default_code'], 'name': name, 'ml': 5, 'color': color, 'price': p['list_price']});
    });
    _sendScentCommand('pour', {'dye': color, 'ml': 5, 'name': name, 'odooId': p['id']});
  }

  String _extractLiquidColor(Map<String, dynamic> p) {
    final desc = '${p['description_sale'] ?? p['description'] ?? ''}';
    final m = RegExp(r'#([0-9a-fA-F]{6})').firstMatch(desc);
    if (m != null) return '#${m.group(1)}';
    const palette = ['#C8792E','#D9647F','#2F9E74','#2F8FC0','#8B5FC7','#D8A848','#6B4328','#4B5A62','#E5D7C3','#A9DBE4'];
    final id = (p['id'] as num?)?.toInt() ?? 0;
    return palette[id % palette.length];
  }

  Future<void> _uploadTheaterAsset(String target) async {
    try {
      final api = context.read<ApiClient>();
      final files = await FilePicker.pickFiles(
        withData: true,
        type: FileType.custom,
        allowedExtensions: target == 'asset' ? ['glb', 'gltf', 'png', 'jpg', 'jpeg', 'webp'] : ['png', 'jpg', 'jpeg', 'webp', 'gif', 'svg'],
      );
      if (files.isEmpty) return;
      final f = files.single;
      final bytes = f.bytes;
      if (bytes == null) { if (mounted) setState(() => _draftStatus = 'Gagal baca file upload.'); return; }
      if (bytes.length > 8 * 1024 * 1024) { if (mounted) setState(() => _draftStatus = 'File terlalu besar (maks 8MB).'); return; }
      final ext = (f.extension ?? '').toLowerCase();
      final mime = switch (ext) {
        'glb' => 'model/gltf-binary',
        'gltf' => 'model/gltf+json',
        'png' => 'image/png',
        'jpg' || 'jpeg' => 'image/jpeg',
        'webp' => 'image/webp',
        'gif' => 'image/gif',
        'svg' => 'image/svg+xml',
        _ => 'application/octet-stream',
      };
      if (mounted) setState(() => _draftStatus = 'Mengunggah aset ${f.name}...');
      final dataUrl = 'data:$mime;base64,${base64Encode(bytes)}';
      final resp = await api.dio.post<dynamic>('/scent/console/v1/asset/upload', data: {
        'filename': f.name, 'mimetype': mime, 'data': dataUrl,
      });
      final data = resp.data is Map ? Map<String, dynamic>.from(resp.data as Map) : <String, dynamic>{};
      if (data['ok'] != true) {
        if (mounted) setState(() => _draftStatus = 'Upload gagal: ${data['error'] ?? resp.data}');
        return;
      }
      final url = '${data['url'] ?? ''}';
      final fullUrl = url.startsWith('http') ? url : '${api.dio.options.baseUrl}$url';
      if (!mounted) return;
      setState(() {
        if (target == 'asset') _assetUrlCtrl.text = fullUrl;
        if (target == 'banner') _bannerUrlCtrl.text = fullUrl;
        if (target == 'bg') _bgUrlCtrl.text = fullUrl;
        if (target == 'sticker') _stickerAssetUrl.text = fullUrl;
        _draftStatus = 'Upload berhasil: ${f.name}';
      });
      if (target == 'asset') _apply3dAsset();
      if (target == 'banner') _applyBanner();
      if (target == 'bg') _applyBackgroundUrl();
      if (target == 'sticker') _applySticker();
    } catch (e) {
      if (mounted) setState(() => _draftStatus = 'Upload error: $e');
    }
  }

  void _apply3dAsset() {
    final url = _assetUrlCtrl.text.trim();
    if (url.isEmpty) return;
    // Apply to selected component in draft and send to theater.
    if (_draftBottle != null) _draftBottle = {..._draftBottle!, 'theater_3d_asset_url': url};
    _sendScentCommand('setSceneProp', {'id': 'bottleAsset', 'assetUrl': url, 'url': url, 'visible': true});
    _sendScentCommand('product', {'product': {...?_customProduct, 'bottle': {...?_draftBottle, 'theater_3d_asset_url': url, 'assetUrl': url}}});
    setState(() => _draftStatus = 'Aset 3D diterapkan: $url');
  }

  void _applyBanner() {
    final url = _bannerUrlCtrl.text.trim();
    _sendScentCommand('setSceneProp', {'id': 'banner', 'imageUrl': url, 'assetUrl': url, 'visible': url.isNotEmpty || _scenePropVisible, 'scale': _rackScale, 'position': {'x': _rackX, 'y': _rackY, 'z': _rackZ}});
    setState(() => _draftStatus = url.isEmpty ? 'Banner disembunyikan' : 'Banner diterapkan');
  }

  void _applyBackgroundUrl() {
    final url = _bgUrlCtrl.text.trim();
    if (url.isNotEmpty) {
      _sendScentCommand('setBackground', {'imageUrl': url, 'assetUrl': url, 'color': _bgColor});
      setState(() => _draftStatus = 'Background image diterapkan');
    } else {
      _applyBackground();
    }
  }

  void _applyMaterial() {
    final payload = <String, dynamic>{
      'target': _matTarget,
      'color': _matColor,
      'metalness': _matMetalness,
      'roughness': _matRoughness,
      'opacity': _matOpacity,
      'uvOffset': [_matUvOffsetX, _matUvOffsetY],
      'uvScale': [_matUvScaleX, _matUvScaleY],
      'uvRotation': _matUvRot * 3.1415926535 / 180.0,
    };
    _sendScentCommand('setMaterial', payload);
    setState(() => _draftStatus = 'Material diterapkan ke $_matTarget');
  }

  Map<String, dynamic> _buildCurrentDraft() {
    final customer = _draftCustomer.text.trim().isEmpty ? 'Customer LIVE' : _draftCustomer.text.trim();
    final brand = _draftBrand.text.trim().isEmpty ? customer : _draftBrand.text.trim();
    final api = context.read<ApiClient>();
    final draft = api.buildCustomPerfumeDraft(
      customerName: brand,
      bottle: _draftBottle ?? {'name':'Botol default','baseId':'diamond'},
      cap: _draftCap,
      mix: List<Map<String, dynamic>>.from(_draftMix),
      sticker: {
        'text': _stickerText.text.trim().isEmpty ? brand : _stickerText.text.trim(),
        'assetUrl': _stickerAssetUrl.text.trim(),
        'scale': _stickerScale, 'x': _stickerX, 'y': _stickerY, 'rotation': _stickerRot,
      },
      volumeMl: _draftMix.fold<int>(0, (s,m)=>s+((m['ml'] as num?)?.toInt()??0)),
      price: _draftMix.fold<int>(0, (s,m)=>s+((m['price'] as num?)?.toInt()??0)) + (((_draftBottle?['list_price'] as num?)?.toInt() ?? 0)) + (((_draftCap?['list_price'] as num?)?.toInt() ?? 0)),
    );
    return draft;
  }

  void _saveDraftOnly() {
    final draft = _buildCurrentDraft();
    setState(() { _customProduct = draft; _draftStatus = 'Draft tersimpan lokal (belum quotation/order Odoo).'; });
    _sendScentCommand('createCustomProduct', {'product': draft, 'draftOnly': true, 'username': 'editor'});
  }

  Future<void> _createQuotation() async {
    final draft = _buildCurrentDraft();
    setState(() { _customProduct = draft; _draftStatus = 'Membuat quotation...'; });
    try {
      final quote = await _api.createQuote(target: _target, body: {
        'channel': _channel, 'brand': _target, 'source': 'namlah-custom-perfume',
        'name': draft['name'], 'variant': draft['variant'], 'family': 'Custom Parfum',
        'price': draft['price'], 'description': draft['description'],
        'bottle': draft['bottle'], 'mix': draft['mix'], 'cap': draft['cap'], 'sticker': draft['sticker'],
      });
      final q = quote['quote'] is Map ? Map<String, dynamic>.from(quote['quote']) : quote;
      final url = '${q['url'] ?? ''}';
      final fullUrl = url.startsWith('http') ? url : (url.isNotEmpty ? 'https://scent.lokal.or.id$url' : '');
      final qrUrl = fullUrl.isNotEmpty ? 'https://api.qrserver.com/v1/create-qr-code/?size=220x220&margin=10&data=${Uri.encodeComponent(fullUrl)}' : '';
      final updated = {...draft, 'url': fullUrl, 'qrUrl': qrUrl, 'quotation': q};
      setState(() { _customProduct = updated; _lastQuotation = q; _draftStatus = fullUrl.isNotEmpty ? 'Quotation dibuat: $fullUrl' : 'Quotation dibuat (URL tidak tersedia).'; });
      await _sendScentCommand('product', {'product': {...updated, 'source': 'custom'}, 'username': 'editor'});
    } catch (e) {
      setState(() => _draftStatus = 'Gagal membuat quotation: $e');
    }
  }

  Future<void> _createOdooOrderDraft() async {
    final draft = _buildCurrentDraft();
    setState(() { _customProduct = draft; _draftStatus = 'Membuat quotation + product + BOM + reserve/deduct stok...'; });
    try {
      final api = context.read<ApiClient>();
      final res = await api.dio.post<dynamic>('/scent/console/v1/custom-product/create', data: {
        'draft': draft,
        'createQuotation': true,
        'createBom': true,
        'reserveStock': true,
        'deductStock': true,
      });
      final data = res.data is Map ? Map<String, dynamic>.from(res.data as Map) : <String, dynamic>{};
      if (data['ok'] == true) {
        final so = data['sale_order'] is Map ? Map<String, dynamic>.from(data['sale_order']) : null;
        final prod = data['product'] is Map ? Map<String, dynamic>.from(data['product']) : null;
        final bom = data['bom'] is Map ? Map<String, dynamic>.from(data['bom']) : null;
        final stock = data['stock'] is Map ? Map<String, dynamic>.from(data['stock']) : null;
        final updated = {
          ...draft,
          'odooProductId': prod?['id'],
          'odooVariantId': prod?['variant_id'],
          'odooOrderId': so?['id'],
          'odooOrderName': so?['name'],
          'odooBomId': bom?['id'],
          'stockResult': stock,
        };
        setState(() {
          _customProduct = updated;
          _draftStatus = 'OK: SO ${so?['name'] ?? '-'} | Product ${prod?['id'] ?? '-'} | BOM ${bom?['id'] ?? '-'} | reserved=${stock?['reserved']} deducted=${stock?['deducted']}';
        });
        await _sendScentCommand('createCustomProduct', {'product': updated, 'username': 'editor', 'odoo': data});
      } else {
        setState(() => _draftStatus = 'Gagal create custom product: ${data['error'] ?? data}');
      }
    } catch (e) {
      setState(() => _draftStatus = 'Gagal create custom product Odoo: $e');
    }
  }

  Future<void> _createCustomPerfume() async {
    final customer = _draftCustomer.text.trim().isEmpty ? 'Customer LIVE' : _draftCustomer.text.trim();
    final brand = _draftBrand.text.trim().isEmpty ? customer : _draftBrand.text.trim();
    final api = context.read<ApiClient>();
    final draft = api.buildCustomPerfumeDraft(
      customerName: brand,
      bottle: _draftBottle ?? {'name':'Botol default','baseId':'diamond'},
      cap: _draftCap,
      mix: List<Map<String, dynamic>>.from(_draftMix),
      sticker: {'text': _stickerText.text.trim().isEmpty ? brand : _stickerText.text.trim(), 'scale': _stickerScale, 'x': _stickerX, 'y': _stickerY, 'rotation': _stickerRot},
      volumeMl: _draftMix.fold<int>(0, (s,m)=>s+((m['ml'] as num?)?.toInt()??0)),
      price: _draftMix.fold<int>(0, (s,m)=>s+((m['price'] as num?)?.toInt()??0)) + (( _draftBottle?['list_price'] as num?)?.toInt() ?? 0) + (((_draftCap?['list_price'] as num?)?.toInt() ?? 0)),
    );
    setState(() => _customProduct = draft);
    await _sendScentCommand('createCustomProduct', {'product': draft, 'username': 'editor'});
    // create quote for sales flow
    try {
      final quote = await _api.createQuote(target: _target, body: {
        'channel': _channel, 'brand': _target, 'source': 'namlah-custom-perfume',
        'name': draft['name'], 'variant': draft['variant'], 'family': 'Custom Parfum',
        'price': draft['price'], 'description': draft['description'],
        'bottle': draft['bottle'], 'mix': draft['mix'], 'cap': draft['cap'], 'sticker': draft['sticker'],
      });
      final q = quote['quote'] is Map ? Map<String, dynamic>.from(quote['quote']) : quote;
      final url = '${q['url'] ?? ''}';
      final fullUrl = url.startsWith('http') ? url : (url.isNotEmpty ? 'https://scent.lokal.or.id$url' : '');
      final qrUrl = fullUrl.isNotEmpty ? 'https://api.qrserver.com/v1/create-qr-code/?size=220x220&margin=10&data=${Uri.encodeComponent(fullUrl)}' : '';
      final updated = {...draft, 'url': fullUrl, 'qrUrl': qrUrl};
      setState(() => _customProduct = updated);
      await _sendScentCommand('product', {'product': {...updated, 'source': 'custom'}, 'username': 'editor'});
    } catch (_) {}
  }

  Map<String, dynamic>? _decodeDescJson(Map<String, dynamic> p) {
    // Prefer explicit Odoo theater_compat_json field
    final tj = p['theater_compat_json'];
    if (tj is String && tj.trim().isNotEmpty && tj.trim() != 'false') {
      try { final d = jsonDecode(tj); if (d is Map) return Map<String, dynamic>.from(d); } catch (_) {}
    }
    if (tj is Map) return Map<String, dynamic>.from(tj);
    final desc = '${p['description_sale'] ?? p['description'] ?? ''}';
    for (final marker in ['CUSTOM_PERFUME_JSON:', 'BOTTLE_CONFIG_JSON:', 'COMPAT_JSON:']) {
      final i = desc.indexOf(marker);
      if (i >= 0) {
        final raw = desc.substring(i + marker.length).trim();
        try { final d = jsonDecode(raw); if (d is Map) return Map<String, dynamic>.from(d); } catch (_) {}
      }
    }
    return null;
  }

  bool? _isCapCompatible(Map<String, dynamic> cap, Map<String, dynamic>? bottle) {
    if (bottle == null) return null;
    final capMeta = _decodeDescJson(cap) ?? {};
    final bottleMeta = _decodeDescJson(bottle) ?? {};
    final allowedBases = (capMeta['compatibleBases'] ?? capMeta['capCompatibility'] ?? capMeta['baseIds']);
    final bottleBase = '${bottleMeta['baseId'] ?? bottle['bottle_shape_base'] ?? bottle['default_code'] ?? bottle['name'] ?? ''}'.toLowerCase();
    if (allowedBases is List && allowedBases.isNotEmpty) {
      final ok = allowedBases.map((e) => '$e'.toLowerCase()).any((b) => bottleBase.contains(b) || b.contains(bottleBase));
      if (ok) return true;
      // if cap declares bases, non-match is incompatible
      return false;
    }
    final compatCaps = bottleMeta['compatibleCaps'];
    final capSku = '${cap['default_code'] ?? ''}'.toUpperCase();
    if (compatCaps is List && compatCaps.isNotEmpty && capSku.isNotEmpty) {
      return compatCaps.map((e) => '$e'.toUpperCase()).contains(capSku);
    }
    final capType = '${capMeta['capType'] ?? cap['bottle_cap_type'] ?? ''}'.toLowerCase();
    final bottleCapType = '${bottleMeta['capType'] ?? bottle['bottle_cap_type'] ?? ''}'.toLowerCase();
    if (capType.isNotEmpty && bottleCapType.isNotEmpty) return capType == bottleCapType;
    final fit = capMeta['fitDiameter'];
    final neck = bottleMeta['neckDiameter'] ?? bottleMeta['neck'];
    if (fit is num && neck is num) return (fit - neck).abs() <= 2.0;
    return null; // unknown - allow with warning
  }

  void _selectBottle(Map<String, dynamic> p) {
    final compat = _draftCap == null ? null : _isCapCompatible(_draftCap!, p);
    setState(() {
      _draftBottle = p;
      _compatWarning = compat == false ? 'Tutup terpilih mungkin tidak kompatibel dengan botol ini. Cek metadata Odoo/kompatibilitas.' : (compat == null && _draftCap != null ? 'Kompatibilitas tutup-botol belum terverifikasi di data Odoo (diizinkan, perlu cek fisik).' : null);
    });
    _sendScentCommand('pickBottle', {'odooId': p['id'], 'name': p['name'], 'sku': p['default_code']});
  }

  void _selectCap(Map<String, dynamic> p) {
    final compat = _isCapCompatible(p, _draftBottle);
    if (compat == false) {
      setState(() => _compatWarning = 'Tutup "${p['name']}" tidak kompatibel dengan botol terpilih berdasarkan metadata. Pilih tutup lain atau perbarui metadata Odoo.');
      return;
    }
    setState(() {
      _draftCap = p;
      _compatWarning = compat == null && _draftBottle != null ? 'Kompatibilitas tutup-botol belum terverifikasi di data Odoo (diizinkan, perlu cek fisik).' : null;
    });
    _sendScentCommand('setCap', {'odooId': p['id'], 'name': p['name'], 'sku': p['default_code']});
  }

  void _applySticker() {
    final assetUrl = _stickerAssetUrl.text.trim();
    final payload = <String, dynamic>{
      'text': _stickerText.text.trim(),
      'scale': _stickerScale,
      'x': _stickerX, 'y': _stickerY, 'rotation': _stickerRot,
      'type': assetUrl.isNotEmpty ? 'image' : 'text',
      if (assetUrl.isNotEmpty) 'assetUrl': assetUrl,
      if (assetUrl.isNotEmpty) 'imageUrl': assetUrl,
    };
    _sendScentCommand('applySticker', payload);
    setState(() {});
  }

  void _applySceneProp() {
    _sendScentCommand('setSceneProp', {
      'id': _scenePropId,
      'scale': _rackScale,
      'position': {'x': _rackX, 'y': _rackY, 'z': _rackZ},
      'rotation': {'x': 0, 'y': 0, 'z': 0},
      'visible': _scenePropVisible,
    });
  }

  void _applyBackground() {
    final c = _bgColor.trim();
    _sendScentCommand('setBackground', {'color': c, 'preset': c});
  }

  Widget _customPerfumePanel() {
    Widget compTile(Map<String, dynamic> p, VoidCallback onTap, {bool selected=false}) {
      final name = '${p['name'] ?? '-'}';
      final price = (p['list_price'] as num?)?.toInt() ?? 0;
      final qty = (p['qty_available'] as num?)?.toDouble();
      return ListTile(
        dense: true,
        selected: selected,
        title: Text(name, style: const TextStyle(fontSize: 12)),
        subtitle: Text('Rp$price${qty!=null ? ' • stok ${qty.toStringAsFixed(0)}' : ''}${p['default_code']!=null ? ' • ${p['default_code']}' : ''}', style: const TextStyle(fontSize: 10, color: kMuted)),
        trailing: const Icon(Icons.add_circle_outline, size: 18),
        onTap: onTap,
      );
    }
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(12), border: Border.all(color: kLine)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        const Text('CUSTOM PARFUM (MASTER PLAN)', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 1.1)),
        const SizedBox(height: 4),
        const Text('Pilih botol/tutup/parfum cair dari Odoo (realita stok). Mixing menghasilkan produk custom dengan merek nama pemesan.', style: TextStyle(color: kMuted, fontSize: 11)),
        const SizedBox(height: 8),
        Wrap(spacing: 8, runSpacing: 8, children: [
          FilledButton.tonal(onPressed: _compLoading ? null : _fetchTheaterComponents, child: Text(_compLoading ? 'Memuat...' : 'Muat Komponen Odoo')),
          OutlinedButton(onPressed: () => _sendScentCommand('pickBottle', {'number': 1}), child: const Text('Pick Bottle')),
          OutlinedButton(onPressed: () => _sendScentCommand('openCap', {}), child: const Text('Open Cap')),
          OutlinedButton(onPressed: () => _sendScentCommand('closeCap', {}), child: const Text('Close Cap')),
          OutlinedButton(onPressed: () => _sendScentCommand('shake', {}), child: const Text('Shake/Mix')),
        ]),
        if (_compError != null) Padding(padding: const EdgeInsets.only(top:8), child: Text(_compError!, style: const TextStyle(color: Colors.orangeAccent, fontSize: 11))),
        if (_compBottles.isNotEmpty) ...[const SizedBox(height:8), const Text('Botol stok Odoo', style: TextStyle(fontSize:11,fontWeight:FontWeight.w700)), for (final p in _compBottles.take(6)) compTile(p, ()=>_selectBottle(p), selected: _draftBottle?['id']==p['id'])],
        if (_compCaps.isNotEmpty) ...[const SizedBox(height:8), const Text('Tutup stok Odoo', style: TextStyle(fontSize:11,fontWeight:FontWeight.w700)), for (final p in _compCaps.take(6)) compTile(p, ()=>_selectCap(p), selected: _draftCap?['id']==p['id'])],
        if (_compLiquids.isNotEmpty) ...[const SizedBox(height:8), const Text('Parfum cair / bahan mixing Odoo', style: TextStyle(fontSize:11,fontWeight:FontWeight.w700)), for (final p in _compLiquids.take(8)) compTile(p, ()=>_addMixIngredient(p))],
        if (_compatWarning != null) Padding(padding: const EdgeInsets.only(top:8), child: Text(_compatWarning!, style: TextStyle(color: _compatWarning!.contains('tidak kompatibel') ? Colors.redAccent : Colors.orangeAccent, fontSize: 11))),
        const SizedBox(height: 10),
        const Text('STIKER BOTOL', style: TextStyle(fontSize:11,fontWeight:FontWeight.w700)),
        const SizedBox(height: 6),
        TextField(controller: _stickerText, decoration: const InputDecoration(labelText:'Teks stiker / nama merek', isDense:true, border: OutlineInputBorder())),
        const SizedBox(height: 6),
        TextField(controller: _stickerAssetUrl, decoration: const InputDecoration(labelText:'URL aset stiker (PNG/SVG/JPG) - opsional', isDense:true, border: OutlineInputBorder()), onChanged: (_) => setState((){})),
        Align(alignment: Alignment.centerLeft, child: OutlinedButton.icon(onPressed: ()=>_uploadTheaterAsset('sticker'), icon: const Icon(Icons.upload, size:16), label: const Text('Upload Stiker'))),
        if (_stickerAssetUrl.text.trim().isNotEmpty)
          Padding(padding: const EdgeInsets.only(top:8), child: ClipRRect(borderRadius: BorderRadius.circular(8), child: Image.network(_stickerAssetUrl.text.trim(), height: 90, fit: BoxFit.contain, errorBuilder: (_,__,___)=>const Text('Preview aset gagal dimuat. Pastikan URL publik.', style: TextStyle(color: Colors.orangeAccent, fontSize:10))))),
        Row(children: [Expanded(child: Text('Scale ${_stickerScale.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_stickerScale,min:0.4,max:2.0,onChanged:(v)=>setState(()=>_stickerScale=v)))]),
        Row(children: [Expanded(child: Text('X ${_stickerX.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_stickerX,min:-1,max:1,onChanged:(v)=>setState(()=>_stickerX=v)))]),
        Row(children: [Expanded(child: Text('Y ${_stickerY.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_stickerY,min:-1,max:1,onChanged:(v)=>setState(()=>_stickerY=v)))]),
        Row(children: [Expanded(child: Text('Rot ${_stickerRot.toStringAsFixed(0)}°', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_stickerRot,min:-180,max:180,onChanged:(v)=>setState(()=>_stickerRot=v)))]),
        Align(alignment: Alignment.centerLeft, child: OutlinedButton.icon(onPressed: _applySticker, icon: const Icon(Icons.label_outline, size:16), label: const Text('Terapkan Stiker'))),
        const SizedBox(height: 10),
        const Text('SCENE / RAK / BACKGROUND', style: TextStyle(fontSize:11,fontWeight:FontWeight.w700)),
        DropdownButtonFormField<String>(value: _scenePropId, decoration: const InputDecoration(labelText:'Scene prop', isDense:true, border: OutlineInputBorder()), items: const [
          DropdownMenuItem(value:'racks', child: Text('Rak botol')),
          DropdownMenuItem(value:'banner', child: Text('Banner')),
          DropdownMenuItem(value:'table', child: Text('Meja/podium')),
          DropdownMenuItem(value:'camera', child: Text('Camera preset')),
        ], onChanged: (v)=>setState(()=>_scenePropId=v??'racks')),
        const SizedBox(height: 6),
        SwitchListTile(contentPadding: EdgeInsets.zero, dense:true, title: const Text('Prop visible', style: TextStyle(fontSize:12)), value: _scenePropVisible, onChanged: (v)=>setState(()=>_scenePropVisible=v)),
        Row(children: [Expanded(child: Text('Scale ${_rackScale.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_rackScale,min:0.2,max:3.0,onChanged:(v)=>setState(()=>_rackScale=v)))]),
        Row(children: [Expanded(child: Text('X ${_rackX.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_rackX,min:-5,max:5,onChanged:(v)=>setState(()=>_rackX=v)))]),
        Row(children: [Expanded(child: Text('Y ${_rackY.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_rackY,min:-3,max:3,onChanged:(v)=>setState(()=>_rackY=v)))]),
        Row(children: [Expanded(child: Text('Z ${_rackZ.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_rackZ,min:-5,max:5,onChanged:(v)=>setState(()=>_rackZ=v)))]),
        Wrap(spacing:8, runSpacing:8, children: [
          OutlinedButton(onPressed: _applySceneProp, child: const Text('Terapkan Scene Prop')),
          OutlinedButton(onPressed: (){ setState(()=>_bgColor='#0b1418'); _applyBackground(); }, child: const Text('BG Gelap')),
          OutlinedButton(onPressed: (){ setState(()=>_bgColor='#1b2430'); _applyBackground(); }, child: const Text('BG Studio')),
          OutlinedButton(onPressed: (){ setState(()=>_bgColor='#2a1010'); _applyBackground(); }, child: const Text('BG Warm')),
          OutlinedButton(onPressed: (){ setState(()=>_bgColor='#102a1f'); _applyBackground(); }, child: const Text('BG Emerald')),
        ]),
        const SizedBox(height: 10),
        const Text('ASET 3D / BANNER / BACKGROUND (EDITABLE)', style: TextStyle(fontSize:11,fontWeight:FontWeight.w700)),
        const SizedBox(height: 6),
        TextField(controller: _assetUrlCtrl, decoration: const InputDecoration(labelText:'URL aset 3D botol/komponen (GLB/GLTF/PNG)', isDense:true, border: OutlineInputBorder())),
        const SizedBox(height: 6),
        Wrap(spacing:8, runSpacing:8, children: [
          OutlinedButton.icon(onPressed: _apply3dAsset, icon: const Icon(Icons.view_in_ar_outlined, size:16), label: const Text('Terapkan Aset 3D')),
          OutlinedButton.icon(onPressed: ()=>_uploadTheaterAsset('asset'), icon: const Icon(Icons.upload_file, size:16), label: const Text('Upload Aset')),
        ]),
        const SizedBox(height: 6),
        TextField(controller: _bannerUrlCtrl, decoration: const InputDecoration(labelText:'URL banner/image scene (PNG/JPG/SVG)', isDense:true, border: OutlineInputBorder())),
        Wrap(spacing:8, runSpacing:8, children: [
          OutlinedButton(onPressed: _applyBanner, child: const Text('Terapkan Banner')),
          OutlinedButton.icon(onPressed: ()=>_uploadTheaterAsset('banner'), icon: const Icon(Icons.upload, size:16), label: const Text('Upload Banner')),
        ]),
        const SizedBox(height: 6),
        TextField(controller: _bgUrlCtrl, decoration: const InputDecoration(labelText:'URL background image/HDR (opsional)', isDense:true, border: OutlineInputBorder())),
        Wrap(spacing:8, runSpacing:8, children: [
          OutlinedButton(onPressed: _applyBackgroundUrl, child: const Text('Terapkan Background URL')),
          OutlinedButton.icon(onPressed: ()=>_uploadTheaterAsset('bg'), icon: const Icon(Icons.upload, size:16), label: const Text('Upload BG')),
        ]),
        const SizedBox(height: 10),
        const Text('MATERIAL / UV EDITOR', style: TextStyle(fontSize:11,fontWeight:FontWeight.w700)),
        const SizedBox(height: 6),
        DropdownButtonFormField<String>(value: _matTarget, decoration: const InputDecoration(labelText:'Target material', isDense:true, border: OutlineInputBorder()), items: const [
          DropdownMenuItem(value:'bottle', child: Text('Botol')),
          DropdownMenuItem(value:'cap', child: Text('Tutup')),
          DropdownMenuItem(value:'sticker', child: Text('Stiker')),
          DropdownMenuItem(value:'banner', child: Text('Banner')),
          DropdownMenuItem(value:'all', child: Text('Semua')),
        ], onChanged: (v)=>setState(()=>_matTarget=v??'bottle')),
        const SizedBox(height: 6),
        TextField(decoration: const InputDecoration(labelText:'Warna (hex, mis. #c8a96a)', isDense:true, border: OutlineInputBorder()), controller: TextEditingController(text: _matColor), onChanged: (v)=>_matColor=v.trim()),
        Row(children: [Expanded(child: Text('Metalness ${_matMetalness.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_matMetalness,min:0,max:1,onChanged:(v)=>setState(()=>_matMetalness=v)))]),
        Row(children: [Expanded(child: Text('Roughness ${_matRoughness.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_matRoughness,min:0,max:1,onChanged:(v)=>setState(()=>_matRoughness=v)))]),
        Row(children: [Expanded(child: Text('Opacity ${_matOpacity.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_matOpacity,min:0.05,max:1,onChanged:(v)=>setState(()=>_matOpacity=v)))]),
        Row(children: [Expanded(child: Text('UV Off X ${_matUvOffsetX.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_matUvOffsetX,min:-2,max:2,onChanged:(v)=>setState(()=>_matUvOffsetX=v)))]),
        Row(children: [Expanded(child: Text('UV Off Y ${_matUvOffsetY.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_matUvOffsetY,min:-2,max:2,onChanged:(v)=>setState(()=>_matUvOffsetY=v)))]),
        Row(children: [Expanded(child: Text('UV Scale X ${_matUvScaleX.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_matUvScaleX,min:0.1,max:5,onChanged:(v)=>setState(()=>_matUvScaleX=v)))]),
        Row(children: [Expanded(child: Text('UV Scale Y ${_matUvScaleY.toStringAsFixed(2)}', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_matUvScaleY,min:0.1,max:5,onChanged:(v)=>setState(()=>_matUvScaleY=v)))]),
        Row(children: [Expanded(child: Text('UV Rot ${_matUvRot.toStringAsFixed(0)}?', style: const TextStyle(fontSize:10,color:kMuted))), Expanded(flex:3, child: Slider(value:_matUvRot,min:-180,max:180,onChanged:(v)=>setState(()=>_matUvRot=v)))]),
        Align(alignment: Alignment.centerLeft, child: OutlinedButton.icon(onPressed: _applyMaterial, icon: const Icon(Icons.tune, size:16), label: const Text('Terapkan Material/UV'))),
        const SizedBox(height: 8),
        TextField(controller: _draftCustomer, decoration: const InputDecoration(labelText:'Nama pemesan / merek custom', isDense:true, border: OutlineInputBorder())),
        const SizedBox(height: 8),
        if (_draftMix.isNotEmpty) ...[
          const Text('Mix draft', style: TextStyle(fontSize:11,fontWeight:FontWeight.w700)),
          for (var i=0;i<_draftMix.length;i++) ListTile(dense:true, title: Text('${_draftMix[i]['name']} ${_draftMix[i]['ml']}ml', style: const TextStyle(fontSize:12)), subtitle: Text('${_draftMix[i]['color']}', style: const TextStyle(fontSize:10,color:kMuted)), trailing: IconButton(icon: const Icon(Icons.delete_outline,size:18), onPressed: ()=>setState(()=>_draftMix.removeAt(i)))),
        ],
        const SizedBox(height: 8),
        Wrap(spacing:8, runSpacing:8, children: [
          OutlinedButton.icon(onPressed: _saveDraftOnly, icon: const Icon(Icons.save_outlined), label: const Text('Simpan Draft')),
          FilledButton.icon(onPressed: _createQuotation, icon: const Icon(Icons.request_quote_outlined), label: const Text('Buat Quotation + QR')),
          FilledButton.tonalIcon(onPressed: _createOdooOrderDraft, icon: const Icon(Icons.inventory_2_outlined), label: const Text('Quotation+Product+BOM+Reserve/Deduct')),
        ]),
        const SizedBox(height: 6),
        Text(_draftStatus, style: const TextStyle(fontSize:11, color:kMuted)),
        if (_customProduct != null) ...[
          const SizedBox(height: 8),
          SelectableText('${_customProduct!['name']}\nRp${_customProduct!['price']}\n${_customProduct!['url'] ?? ''}\n${_customProduct!['odooOrderId'] != null ? 'Odoo sale.order #${_customProduct!['odooOrderId']}' : ''}', style: const TextStyle(fontSize:11, color:kMuted)),
        ],
      ]),
    );
  }

  Future<void> _fetchOdooProducts() async {
    if (_odooLoading) return;
    setState(() { _odooLoading = true; _odooError = null; });
    try {
      final api = context.read<ApiClient>();
      final list = await api.fetchTheaterOdooProducts(limit: 40, category: 'parfum');
      if (!mounted) return;
      setState(() { _odooProducts = list; _odooLoading = false; if (list.isEmpty) _odooError = 'Tidak ada produk parfum ditemukan di Odoo.'; });
    } catch (e) {
      if (!mounted) return;
      setState(() { _odooLoading = false; _odooError = 'Gagal memuat produk Odoo: $e'; });
    }
  }

  String _rp(num v) {
    final n = v.round();
    final s = '$n'; final b = StringBuffer();
    for (var i = 0; i < s.length; i++) { final r = s.length - i; b.write(s[i]); if (r > 1 && r % 3 == 1) b.write('.'); }
    return 'Rp$b';
  }

  Future<void> _sendOdooProductToTheater(Map<String, dynamic> p) async {
    final name = '${p['name'] ?? 'Produk'}';
    final price = (p['list_price'] as num?)?.toDouble() ?? 0;
    final code = '${p['default_code'] ?? ''}'.trim();
    final cat = p['categ_id'] is List && (p['categ_id'] as List).length > 1 ? '${(p['categ_id'] as List)[1]}' : 'Parfum';
    final desc = '${p['description_sale'] ?? ''}'.trim();
    final productPayload = <String, dynamic>{
      'name': name,
      'price': price,
      'description': desc.isEmpty ? cat : desc,
      'family': cat,
      'sku': code,
      'odooId': p['id'],
      'source': 'odoo',
      'image128': '${p['image_128'] ?? ''}',
      'bottle': {'baseId': 'diamond', 'finish': 'clear', 'capFinish': 'black', 'dye': 'bening', 'fillRatio': 0.72},
    };
    // Try to create quote for QR via gateway
    try {
      final q = await _api.createQuote(target: _target, body: {
        'product': productPayload,
        'channel': _channel,
        'source': 'live-console-odoo',
      });
      final qr = '${q['qrUrl'] ?? q['qr_url'] ?? q['qr'] ?? ''}';
      final url = '${q['url'] ?? q['orderUrl'] ?? q['quoteUrl'] ?? ''}';
      if (qr.isNotEmpty) productPayload['qrUrl'] = qr;
      if (url.isNotEmpty) { productPayload['url'] = url; productPayload['orderUrl'] = url; }
    } catch (_) {}

    await _send('product', {'product': productPayload});
    if (!mounted) return;
    setState(() { _activeOdooProduct = p; _quoteUrl = '${productPayload['url'] ?? _quoteUrl}'; });
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Produk Odoo dikirim ke theater: $name'), behavior: SnackBarBehavior.floating));
  }

  Widget _odooProductsPanel() {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(12), border: Border.all(color: kLine)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(children: [
          const Icon(Icons.inventory_2_rounded, color: kGreen, size: 18),
          const SizedBox(width: 8),
          const Expanded(child: Text('Produk Real dari Odoo', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13))),
          FilledButton.icon(onPressed: _odooLoading ? null : _fetchOdooProducts, icon: _odooLoading ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.sync_rounded, size: 16), label: Text(_odooLoading ? 'Memuat...' : 'Muat Produk')),
        ]),
        const SizedBox(height: 6),
        const Text('Alur penjualan theater memakai produk real Odoo (nama, harga, SKU, kategori). Tap produk untuk kirim ke theater + QR.', style: TextStyle(color: kMuted, fontSize: 11)),
        if (_odooError != null) Padding(padding: const EdgeInsets.only(top: 8), child: Text(_odooError!, style: const TextStyle(color: Color(0xFFFF8A80), fontSize: 11))),
        if (_activeOdooProduct != null) ...[
          const SizedBox(height: 8),
          Container(padding: const EdgeInsets.all(10), decoration: BoxDecoration(color: kGreen.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(10), border: Border.all(color: kGreen.withValues(alpha: 0.3))),
            child: Row(children: [
              const Icon(Icons.check_circle_rounded, color: kGreen, size: 16), const SizedBox(width: 8),
              Expanded(child: Text('Aktif di theater: ${_activeOdooProduct!['name']} ? ${_rp((_activeOdooProduct!['list_price'] as num?) ?? 0)}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600))),
            ]),
          ),
        ],
        const SizedBox(height: 10),
        if (_odooProducts.isEmpty && !_odooLoading)
          OutlinedButton.icon(onPressed: _fetchOdooProducts, icon: const Icon(Icons.cloud_download_outlined, size: 18), label: const Text('Muat Produk Parfum Odoo'))
        else
          SizedBox(
            height: 320,
            child: ListView.separated(
              itemCount: _odooProducts.length,
              separatorBuilder: (_, __) => const Divider(height: 1, color: kLine),
              itemBuilder: (context, i) {
                final p = _odooProducts[i];
                final name = '${p['name'] ?? ''}';
                final price = (p['list_price'] as num?)?.toDouble() ?? 0;
                final code = '${p['default_code'] ?? ''}'.trim();
                final cat = p['categ_id'] is List && (p['categ_id'] as List).length > 1 ? '${(p['categ_id'] as List)[1]}' : '';
                final img = '${p['image_128'] ?? ''}';
                final active = _activeOdooProduct?['id'] == p['id'];
                return ListTile(
                  dense: true,
                  contentPadding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                  leading: ClipRRect(borderRadius: BorderRadius.circular(8), child: img.isNotEmpty
                      ? Image.memory(base64Decode(img), width: 44, height: 44, fit: BoxFit.cover, errorBuilder: (_, __, ___) => _prodPlaceholder())
                      : _prodPlaceholder()),
                  title: Text(name, maxLines: 2, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 12, fontWeight: active ? FontWeight.w700 : FontWeight.w500)),
                  subtitle: Text('${_rp(price)}${code.isNotEmpty ? ' ? $code' : ''}${cat.isNotEmpty ? '\n$cat' : ''}', style: const TextStyle(fontSize: 10, color: kMuted)),
                  trailing: FilledButton.tonal(
                    onPressed: () => _sendOdooProductToTheater(p),
                    style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8), minimumSize: const Size(0, 34)),
                    child: Text(active ? 'Aktif' : 'Tampilkan', style: const TextStyle(fontSize: 11)),
                  ),
                  onTap: () => _sendOdooProductToTheater(p),
                );
              },
            ),
          ),
      ]),
    );
  }

  Widget _prodPlaceholder() => Container(width: 44, height: 44, decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(8), border: Border.all(color: kLine)), child: const Icon(Icons.local_florist_rounded, color: kMuted, size: 20));
  Future<void> _sendScentCommand(String command, [Map<String, dynamic> payload = const <String, dynamic>{}]) => _send(command, payload);

  Future<void> _send(
    String command, [
    Map<String, dynamic> payload = const <String, dynamic>{},
  ]) async {
    try {
      if (isGatewayScentCommand(command)) {
        await _api.sendControl(
          target: _target,
          channel: _channel,
          command: command,
          payload: payload,
          source: _busSource,
        );
      } else if (_target == 'alkaff') {
        // Command lama Alkaff di luar allowlist gateway (reward, presenterâ€¦).
        await _api.legacyControl(
          channel: _channel,
          command: command,
          payload: payload,
        );
      } else {
        if (!mounted) return;
        setState(() => _error = 'Perintah $command hanya tersedia di target ALKAFF.');
        return;
      }
      if (!mounted) return;
      setState(() => _error = null);
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = 'Gagal mengirim perintah: ${_errorFrom(error)}');
    }
  }

  Future<void> _applyPreset(String id) async {
    try {
      if (featureEnabled(_capabilities, 'presets')) {
        // Endpoint gateway menjalankan preset sebagai satu batch atomik per target.
        await _api.applyPreset(
          target: _target,
          channel: _channel,
          presetId: id,
        );
      } else if (featureEnabled(_capabilities, 'batch')) {
        // Gateway lama belum punya /presets/<id>/apply: kirim ekspansi lokal.
        await _api.sendBatch(
          target: _target,
          channel: _channel,
          commands: expandScentPreset(id),
          source: _busSource,
        );
      } else {
        for (final command in expandScentPreset(id)) {
          await _send(
            '${command['command']}',
            Map<String, dynamic>.from(command['payload'] as Map),
          );
        }
      }
      if (!mounted) return;
      setState(() => _error = null);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Preset $id diterapkan ke $_target')),
      );
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = 'Preset gagal: ${_errorFrom(error)}');
    }
  }

  Future<void> _refreshGiftQueue() async {
    if (!featureEnabled(_capabilities, 'giftQueue')) {
      if (mounted) {
        setState(() {
          _giftQueue = const [];
          _queueError = unsupportedFeatureReason(_capabilities, 'giftQueue');
        });
      }
      return;
    }
    try {
      final payload = await _api.fetchGiftQueue(
        target: _target,
        channel: _channel,
      );
      if (!mounted) return;
      if (payload['supported'] == false) {
        setState(() {
          _giftQueue = const [];
          _queueError = queueUnavailableReason;
        });
        return;
      }
      final queue = payload['queue'] ?? payload['items'];
      setState(() {
        _giftQueue = queue is List ? queue : const [];
        _queueError = null;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _queueError = _errorFrom(error));
    }
  }

  Future<void> _serveGift(Object id) async {
    try {
      await _api.serveGift(target: _target, channel: _channel, id: id);
      await _refreshGiftQueue();
    } catch (error) {
      if (!mounted) return;
      setState(() => _queueError = _errorFrom(error));
    }
  }

  Future<void> _refreshLiveEvents() async {
    if (!featureEnabled(_capabilities, 'liveEvents')) {
      if (mounted) setState(() => _liveEvents = const []);
      return;
    }
    try {
      final payload = await _api.fetchLiveEvents(
        target: _target,
        channel: _channel,
        since: _eventCursor,
      );
      if (!mounted) return;
      if (payload['supported'] == false) {
        setState(() => _liveEvents = const []);
        return;
      }
      final events = payload['events'] ?? payload['items'];
      final cursor = payload['cursor'];
      setState(() {
        _liveEvents = events is List ? events : const [];
        if (cursor is num) _eventCursor = cursor.round();
      });
    } catch (_) {
      // Feed kosong belum mengganggu alur lain.
    }
  }

  bool get _liveConnectorEnabled =>
      _target != 'alkaff' && featureEnabled(_capabilities, 'liveConnector');

  Future<void> _refreshLiveAndCoinDrive({bool force = false}) async {
    if (!mounted) return;
    if (!_liveConnectorEnabled) {
      setState(() {
        _liveStatus = ScentLiveStatus(
          supported: false,
          reason: _target == 'alkaff' ? 'brand.liveQueue=false' : '',
        );
        _coinDrive = CoinDriveState(
          supported: false,
          prompt: '',
        );
      });
      return;
    }
    final now = DateTime.now();
    if (!force && now.difference(_lastLiveRefresh) < const Duration(seconds: 5)) {
      return;
    }
    _lastLiveRefresh = now;
    try {
      final results = await Future.wait<Object>([
        _api.fetchLiveStatus(target: _target, channel: _channel),
        _api.fetchCoinDrive(target: _target, channel: _channel),
      ]);
      if (!mounted) return;
      setState(() {
        final live = results[0];
        final coin = results[1];
        if (live is ScentLiveStatus) _liveStatus = live;
        if (coin is CoinDriveState) _coinDrive = coin;
      });
    } catch (_) {
      // Status live/coin drive bersifat informasional; polling berikutnya mencoba lagi.
    }
  }

  Future<void> _connectLive() async {
    final username = _liveUsername.text.trim().replaceFirst(RegExp(r'^@'), '');
    if (username.isEmpty) {
      setState(() => _error = 'Isi username TikTok LIVE terlebih dahulu.');
      return;
    }
    setState(() {
      _liveBusy = true;
      _error = null;
    });
    try {
      final status = await _api.startLive(
        target: _target,
        channel: _channel,
        username: username,
      );
      if (!mounted) return;
      setState(() {
        _liveStatus = status;
        _liveBusy = false;
      });
      await _refreshLiveAndCoinDrive(force: true);
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _liveBusy = false;
        _error = 'Gagal menghubungkan LIVE: ${_errorFrom(error)}';
      });
    }
  }

  Future<void> _disconnectLive() async {
    setState(() {
      _liveBusy = true;
      _error = null;
    });
    try {
      final status = await _api.stopLive(target: _target, channel: _channel);
      if (!mounted) return;
      setState(() {
        _liveStatus = status;
        _liveBusy = false;
      });
      await _refreshLiveAndCoinDrive(force: true);
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _liveBusy = false;
        _error = 'Gagal memutuskan LIVE: ${_errorFrom(error)}';
      });
    }
  }

  Future<void> _copyCoinPrompt(String kind) async {
    final username = _liveUsername.text.trim().replaceFirst(RegExp(r'^@'), '');
    try {
      final payload = await _api.requestCoinPrompt(
        target: _target,
        channel: _channel,
        username: username.isEmpty ? null : username,
        kind: kind,
      );
      if (!mounted) return;
      if (payload['supported'] == false) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text(queueUnavailableReason)),
        );
        return;
      }
      if (payload['allowed'] == false) {
        final reason = '${payload['reason'] ?? 'cooldown'}';
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Prompt belum bisa dikirim: $reason')),
        );
        return;
      }
      final prompt = '${payload['prompt'] ?? ''}'.trim().isNotEmpty
          ? '${payload['prompt']}'.trim()
          : formatCoinPrompt(
              kind,
              username: username.isEmpty ? 'viewer' : username,
              progress: _coinDrive.progress,
              goal: _coinDrive.goal,
            );
      await Clipboard.setData(ClipboardData(text: prompt));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Prompt koin disalin ke clipboard.')),
      );
      await _refreshLiveAndCoinDrive(force: true);
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = 'Gagal menyiapkan prompt: ${_errorFrom(error)}');
    }
  }

  Future<void> _openTheater() async {
    try {
      final url = await _api.fetchTheaterUrl(
        target: _target,
        channel: _channel,
        fallback: _theaterUrl,
      );
      if (!mounted) return;
      setState(() => _theaterUrl = url);
      final uri = Uri.tryParse(url);
      if (uri == null) throw const FormatException('URL theater tidak valid');
      final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
      if (!opened && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Browser tidak dapat membuka theater.')),
        );
      }
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = 'Gagal membuka theater: ${_errorFrom(error)}');
    }
  }

  String get _consoleUrl {
    final base = Uri.tryParse(_theaterUrl);
    final origin = base == null ? (_target == 'alkaff' ? defaultAlkaffTheaterUrl : defaultLokalTheaterUrl) : '${base.origin}/';
    return Uri.parse(origin).resolve('console.html').replace(queryParameters: {
      'brand': _target,
      'channel': _channel,
    }).toString();
  }

  Future<void> _openConsole() async {
    final uri = Uri.parse(_consoleUrl);
    final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!opened && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Browser tidak dapat membuka console.')),
      );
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
    unawaited(_refreshLiveEvents());
  }

  void _quickKeyword(String keyword) {
    _comment.text = keyword;
    _submitComment();
  }

  /// Pilih preset tema live. Bila preset milik target lain, target diganti
  /// dulu supaya keyword dikirim ke bus/gateway yang benar.
  Future<void> _applyLiveThemePreset(String id) async {
    ScentLiveThemePreset preset;
    try {
      preset = scentLiveThemePresets.firstWhere((item) => item.id == id);
    } catch (_) {
      return;
    }
    setState(() => _liveThemePresetId = id);
    if (preset.target != _target) await _changeTarget(preset.target);
    if (!mounted) return;
    // _changeTarget mengreset preset ke tema pertama target; kembalikan
    // pilihan operator sebelum keyword dikirim.
    if (_liveThemePresetId != id) setState(() => _liveThemePresetId = id);
    _quickKeyword(preset.keyword);
  }

  /// Pilihan 1/2/3 mengikuti state machine teater 3D (WaitingChoice â†’ Mixing).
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
    final keyword = "DM ${_cta == 'â€”' ? 'QUOTE' : _cta}";
    await Clipboard.setData(ClipboardData(text: keyword));
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Tersalin: $keyword â€” viewer yang memulai DM')),
    );
  }

  void _applyChannel(String value) {
    final next = value.trim().isEmpty ? 'live' : value.trim();
    setState(() {
      _channel = next;
      _channelController.text = next;
      _eventCursor = 0;
    });
    unawaited(_pollState());
    unawaited(_refreshTheaterUrl());
    unawaited(_refreshGiftQueue());
    unawaited(_refreshLiveEvents());
    unawaited(_refreshLiveAndCoinDrive(force: true));
  }

  Future<void> _loadAllowlist() async {
    try {
      final data = await _api.legacyGet('/alkaff/reward/allowlist');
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
    if (error is ScentConsoleException) return error.message;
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
      final data = await _api.legacyPost('/alkaff/reward/decide', data: {
        'source': alkaffLegacySource,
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
      final payload = await _api.legacyPost('/alkaff/api/custom-request', data: {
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
      if (!mounted) return;
      final result = payload is Map ? payload['result'] : null;
      if (result is Map && result['ok'] == true) {
        final saved = result['draft'];
        setState(() => _odooSync = 'Draft masuk Odoo: ${saved is Map ? saved['draftRef'] : 'ok'}'
            ' Â· status draft, belum dipublish.');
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
      final data = await _api.legacyGet(
        '/alkaff/reward/drafts',
        headers: {'X-Admin-Token': token},
      );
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
      await _api.legacyPost(
        '/alkaff/reward/drafts/$ref/$action',
        data: {
          'source': 'alkaff-admin',
          'adminToken': token,
          'approvedBy': 'konsol',
        },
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

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Live Console')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(18),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 820),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                _sectionTitle('PROFIL CONSOLE'),
                const SizedBox(height: 8),
                Wrap(spacing: 8, runSpacing: 8, children: [
                  for (final p in _profiles)
                    ChoiceChip(
                      label: Text(p.name, style: const TextStyle(fontSize: 11)),
                      selected: p.id == _activeProfileId,
                      onSelected: (_) => _applyProfile(p),
                    ),
                  ActionChip(label: const Text('+ Profil'), onPressed: () => _addOrEditProfile()),
                  if (_profiles.any((p) => p.id == _activeProfileId))
                    ActionChip(label: const Text('Edit'), onPressed: () => _addOrEditProfile(existing: _activeProfile)),
                  if (_profiles.length > 1)
                    ActionChip(label: const Text('Hapus'), onPressed: () => _deleteProfile(_activeProfile)),
                ]),
                const SizedBox(height: 8),
                _targetHeaderCard(),
                const SizedBox(height: 12),
                _sectionTitle('KEMAMPUAN TARGET'),
                const SizedBox(height: 8),
                _capabilitiesCard(),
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
                        'URL theater (dari /theater-url gateway):',
                        style: TextStyle(color: kMuted, fontSize: 11),
                      ),
                      const SizedBox(height: 4),
                      SelectableText(
                        _theaterUrl,
                        style: const TextStyle(color: kGreen, fontSize: 12),
                      ),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          OutlinedButton.icon(
                            onPressed: _openTheater,
                            icon: const Icon(Icons.open_in_new_rounded, size: 18),
                            label: const Text('Buka theater'),
                          ),
                          FilledButton.icon(
                            onPressed: _openConsole,
                            icon: const Icon(Icons.edit_note_rounded, size: 18),
                            label: const Text('Buka Console Web (Editor Botol & QR)'),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      const Text(
                        'Editor botol/ukuran/parfum/harga manual + QR Quote/Namlah ada di Console Web.',
                        style: TextStyle(color: kMuted, fontSize: 11),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                _sectionTitle('THEATER 3D (TERINTEGRASI)'),
                const SizedBox(height: 8),
                SegmentedButton<String>(
                  segments: const [
                    ButtonSegment(value: 'native', label: Text('Native 3D', style: TextStyle(fontSize: 11)), icon: Icon(Icons.view_in_ar_outlined, size: 16)),
                    ButtonSegment(value: 'web', label: Text('Web 3D Full', style: TextStyle(fontSize: 11)), icon: Icon(Icons.public, size: 16)),
                  ],
                  selected: <String>{_theaterMode},
                  onSelectionChanged: (s) { if (s.isNotEmpty) setState(() => _theaterMode = s.first); },
                ),
                const SizedBox(height: 8),
                Container(
                  height: 520,
                  decoration: BoxDecoration(borderRadius: BorderRadius.circular(12), border: Border.all(color: kLine)),
                  clipBehavior: Clip.antiAlias,
                  child: _theaterMode == 'web'
                      ? ScentConsoleFrame(url: _theaterUrl)
                      : ScentTheaterNative(
                          controlPath: '${ScentConsoleApi.prefix}/$_target/control',
                          channel: _channel,
                          brand: _target,
                          embedded: true,
                          theaterUrl: _theaterUrl,
                        ),
                ),
                const SizedBox(height: 8),
                Wrap(spacing: 8, runSpacing: 8, children: [
                  OutlinedButton.icon(
                    onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => Scaffold(
                      backgroundColor: Colors.black,
                      body: SafeArea(child: _theaterMode == 'web'
                          ? ScentConsoleFrame(url: _theaterUrl)
                          : ScentTheaterNative(controlPath: '${ScentConsoleApi.prefix}/$_target/control', channel: _channel, brand: _target, theaterUrl: _theaterUrl)),
                    ))),
                    icon: const Icon(Icons.fullscreen_rounded, size: 18),
                    label: Text(_theaterMode == 'web' ? 'Layar Penuh Theater Web' : 'Layar Penuh Theater Native'),
                  ),
                  OutlinedButton.icon(
                    onPressed: _openTheater,
                    icon: const Icon(Icons.open_in_new_rounded, size: 18),
                    label: const Text('Buka Theater Web Tab'),
                  ),
                ]),
                const SizedBox(height: 6),
                Text(
                  _theaterMode == 'web'
                      ? 'Mode Web 3D: embed theater Three.js full fidelity di dalam Flutter webapp (fungsi/desain web asli).'
                      : 'Mode Native 3D: render theater Flutter Canvas 3D terintegrasi command bus (QR/chat/gift/process/scene/botol).',
                  style: const TextStyle(color: kMuted, fontSize: 11),
                ),
                const SizedBox(height: 16),
                _sectionTitle('PRODUK ODOO REAL (ALUR PENJUALAN)'),
                const SizedBox(height: 8),
                _odooProductsPanel(),
                const SizedBox(height: 16),
                _sectionTitle('CUSTOM PARFUM / MASTER PLAN'),
                const SizedBox(height: 8),
                _customPerfumePanel(),
                const SizedBox(height: 16),
                _sectionTitle('EDITOR BOTOL & QR (NATIVE)'),
                const SizedBox(height: 8),
                ScentBottleEditorNative(api: _api, target: _target, channel: _channel),
                const SizedBox(height: 12),
                ExpansionTile(
                  tilePadding: EdgeInsets.zero,
                  title: const Text('Console web lengkap (fallback)', style: TextStyle(fontSize: 12, color: kMuted)),
                  children: [
                    Container(
                      height: 720,
                      decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(12), border: Border.all(color: kLine)),
                      clipBehavior: Clip.antiAlias,
                      child: ScentConsoleFrame(url: _consoleUrl),
                    ),
                    const SizedBox(height: 8),
                    SelectableText(_consoleUrl, style: const TextStyle(color: kMuted, fontSize: 11)),
                  ],
                ),
                const SizedBox(height: 16),
                _sectionTitle('STATUS THEATER'),
                const SizedBox(height: 8),
                _statusCard(),
                const SizedBox(height: 16),
                _sectionTitle('ALUR 3D Â· SCENT THEATER'),
                const SizedBox(height: 8),
                _scentFlowPanel(),
                const SizedBox(height: 16),
                _sectionTitle('SUTRADARA ADEGAN'),
                const SizedBox(height: 8),
                _scenePanel(),
                const SizedBox(height: 16),
                _sectionTitle('BOTOL 1â€“100'),
                const SizedBox(height: 8),
                _bottlePanel(),
                const SizedBox(height: 16),
                _sectionTitle('PRESET THEATER'),
                const SizedBox(height: 8),
                _presetPanel(),
                const SizedBox(height: 16),
                _sectionTitle('REWARD â†’ PRODUK / DRAFT CUSTOM'),
                const SizedBox(height: 8),
                if (_target == 'alkaff')
                  _rewardPanel()
                else
                  _unsupportedCard(
                    'Reward, QR, dan custom draft hanya tersedia di target ALKAFF.',
                  ),
                const SizedBox(height: 16),
                _sectionTitle('AKUISISI KOIN LIVE'),
                const SizedBox(height: 8),
                _liveCoinPanel(),
                const SizedBox(height: 16),
                _sectionTitle('ANTRIAN GIFT & LIVE EVENT'),
                const SizedBox(height: 8),
                _giftPanel(),
                const SizedBox(height: 12),
                _liveEventsPanel(),
                const SizedBox(height: 16),
                _sectionTitle('MODE PRESENTER'),
                const SizedBox(height: 8),
                if (_target == 'alkaff') ...[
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
                            label: Text(_speaking ? 'Bicaraâ€¦' : 'Bicara'),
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
                ] else
                  _unsupportedCard(
                    'Mode presenter/robot hanya tersedia di target ALKAFF.',
                  ),
                const SizedBox(height: 16),
                _sectionTitle('KOMEN LIVE (SIMULASI)'),
                const SizedBox(height: 8),
                TextField(
                  controller: _username,
                  decoration: const InputDecoration(
                    labelText: 'Username',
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
                    for (final keyword in _quickKeywords)
                      ActionChip(
                        label: Text(keyword, style: const TextStyle(fontSize: 11)),
                        onPressed: () => _quickKeyword(keyword),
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
                    'SIMULASI MANUAL. Bukan pembayaran dan bukan API TikTok resmi. '
                    'Koin/diamonds/gift queue hanya label simulasi. Tidak ada auto-DM; '
                    'CTA dan pembelian tetap dimulai dari penonton. Harga dan supplier '
                    'tidak ditampilkan. Cek theater dari perangkat lain lewat URL di atas.',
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

  Widget _targetHeaderCard() {
    final upstream = _capabilities.upstreamOk ? 'aktif' : 'tidak aktif';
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
              const Icon(Icons.track_changes_outlined, color: kGold, size: 16),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  _targetLabel,
                  style: const TextStyle(
                    color: Color(0xFFE8F3EE),
                    fontSize: 13,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: _capabilities.upstreamOk
                      ? const Color(0xFF1D4A34)
                      : const Color(0xFF303430),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  upstream.toUpperCase(),
                  style: const TextStyle(color: Color(0xFFBCE5D1), fontSize: 9),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            'Target aktif: ${_target.toUpperCase()} Â· brand: $_brand Â· '
            'bus: ${_capabilities.contractState} Â· cursor awal: '
            '${_capabilities.cursorStart}',
            style: const TextStyle(color: Color(0xFF9CB4A9), fontSize: 11),
          ),
          Text(
            'Sumber: $_busSource Â· ${_capabilities.service.isEmpty ? 'gateway' : _capabilities.service}',
            style: const TextStyle(color: Color(0xFF7ED5B2), fontSize: 10),
          ),
          if (_capabilities.upstreamError.isNotEmpty)
            Text(
              _capabilities.upstreamError,
              style: const TextStyle(color: kMuted, fontSize: 10),
            ),
        ],
      ),
    );
  }

  Widget _capabilitiesCard() {
    final active = <String>[];
    final inactive = <String>[];
    for (final feature in scentKnownFeatures) {
      if (featureEnabled(_capabilities, feature)) {
        active.add(feature);
      } else {
        inactive.add(feature);
      }
    }
    final limits = _capabilities.limits.entries
        .map((entry) => '${entry.key}=${entry.value}')
        .join(' Â· ');

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: kSurface3,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Brand ${_capabilities.brand} Â· kontrak ${_capabilities.contractState} '
            'Â· cursorStart ${_capabilities.cursorStart} Â· '
            '${_capabilities.commands.length} command',
            style: const TextStyle(color: kInk, fontSize: 11, height: 1.4),
          ),
          const SizedBox(height: 8),
          const Text('Fitur aktif', style: TextStyle(color: kGreen, fontSize: 10)),
          const SizedBox(height: 4),
          Wrap(
            spacing: 4,
            runSpacing: 4,
            children: [
              for (final feature in active)
                Chip(
                  label: Text(feature, style: const TextStyle(fontSize: 9)),
                  backgroundColor: const Color(0xFF1D4A34),
                  labelStyle: const TextStyle(color: Color(0xFFDCEBE4)),
                  visualDensity: VisualDensity.compact,
                  materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  padding: EdgeInsets.zero,
                ),
            ],
          ),
          if (inactive.isNotEmpty) ...[
            const SizedBox(height: 8),
            const Text('Tidak aktif', style: TextStyle(color: kMuted, fontSize: 10)),
            const SizedBox(height: 4),
            Wrap(
              spacing: 4,
              runSpacing: 4,
              children: [
                for (final feature in inactive)
                  Chip(
                    label: Text(feature, style: const TextStyle(fontSize: 9)),
                    backgroundColor: const Color(0xFF303430),
                    labelStyle: const TextStyle(color: kMuted),
                    visualDensity: VisualDensity.compact,
                    materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                    padding: EdgeInsets.zero,
                  ),
              ],
            ),
          ],
          if (limits.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text('Limits: $limits',
                style: const TextStyle(color: kMuted, fontSize: 10, height: 1.4)),
          ],
        ],
      ),
    );
  }

  /// Panel alur penuh Scent theater:
  /// keyword â†’ rekomendasi â†’ pilih 1/2/3 â†’ mixing â†’ quotation â†’ DM viewer.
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
                : 'Komentar â†’ rekomendasi â†’ pilih 1/2/3 â†’ mixing â†’ quotation â†’ DM.',
            style: const TextStyle(color: kMuted, fontSize: 11),
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            key: ValueKey('live-theme-$_target'),
            initialValue: _activeLiveTheme.id,
            isDense: true,
            decoration: const InputDecoration(
              labelText: 'Tema live',
              helperText: 'Preset memakai alur SOP yang sama',
              isDense: true,
            ),
            items: [
              for (final preset in _liveThemeOptions)
                DropdownMenuItem(value: preset.id, child: Text(preset.label)),
            ],
            onChanged: (value) {
              if (value != null) unawaited(_applyLiveThemePreset(value));
            },
          ),
          const SizedBox(height: 8),
          Text(
            'Tema theater: $_theme Â· CTA: $_cta',
            style: const TextStyle(color: kMuted, fontSize: 10),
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
            label: const Text('Salin DM manual'),
          ),
          const SizedBox(height: 4),
          const Text(
            'Tidak ada auto-DM. Viewer yang memulai DM dengan keyword di atas.',
            style: TextStyle(color: kMuted, fontSize: 10),
          ),
        ],
      ),
    );
  }

  Widget _scenePanel() {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: kSurface3,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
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
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => _send('cameraZoomIn'),
                  icon: const Icon(Icons.zoom_in_rounded, size: 18),
                  label: const Text('Perbesar +'),
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => _send('cameraZoomOut'),
                  icon: const Icon(Icons.zoom_out_rounded, size: 18),
                  label: const Text('Perkecil âˆ’'),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _bottlePanel() {
    final max = _shapeMax;
    final number = _bottleNumber < 1 ? 1 : (_bottleNumber > max ? max : _bottleNumber);
    final user = _username.text.trim().isEmpty ? 'viewer_demo' : _username.text.trim();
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
            'Pilih desain #$number dari $_state.bottleShape/$max bentuk '
            'Â· isi ${_state.mixFill}%',
            style: const TextStyle(color: kMuted, fontSize: 11),
          ),
          Slider(
            value: number.toDouble(),
            min: 1,
            max: max.toDouble(),
            divisions: max > 1 ? max - 1 : null,
            label: '#$number',
            onChanged: (value) =>
                setState(() => _bottleNumber = value.round()),
          ),
          Wrap(
            spacing: 6,
            children: [
              ActionChip(
                label: Text('Tampilkan #$number', style: const TextStyle(fontSize: 11)),
                onPressed: () => _send('bottle', {
                  'number': number,
                  'username': user,
                }),
              ),
              ActionChip(
                label: Text('Preview #$number', style: const TextStyle(fontSize: 11)),
                onPressed: () => _send('previewBottle', {
                  'number': number,
                  'zoom': true,
                }),
              ),
              ActionChip(
                label: const Text('Isi botol', style: TextStyle(fontSize: 11)),
                onPressed: () => _send('fillBottle', {'number': number}),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _presetPanel() {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: kSurface3,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Preset dijalankan gateway lewat /presets/<id>/apply (batch).',
            style: TextStyle(color: kMuted, fontSize: 11),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              for (final preset in builtInScentPresets)
                ActionChip(
                  label: Text(preset.label, style: const TextStyle(fontSize: 11)),
                  onPressed: () => _applyPreset(preset.id),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _liveCoinPanel() {
    if (_target == 'alkaff' || !_liveStatus.supported || !_coinDrive.supported) {
      return _unsupportedCard(queueUnavailableReason);
    }
    final status = _liveStatus;
    final coin = _coinDrive;
    final statusLabel = status.connected
        ? 'ONLINE'
        : (status.enabled ? 'WAITING' : 'OFFLINE');
    final statusColor = status.connected
        ? const Color(0xFF7ED5B2)
        : (status.enabled ? kGold : kMuted);
    final goal = coin.goal <= 0 ? 50 : coin.goal;
    final progress = coin.progress.clamp(0, goal);
    final percent = coin.percent.clamp(0, 100);

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: kSurface3,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'Connector TikTok LIVE â€” simulasi, bukan pembayaran. Viewer memulai DM.',
            style: TextStyle(color: kMuted, fontSize: 11),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _liveUsername,
            decoration: const InputDecoration(
              labelText: 'Username TikTok LIVE',
              prefixText: '@',
              isDense: true,
            ),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: FilledButton.icon(
                  onPressed: _liveBusy ? null : _connectLive,
                  icon: const Icon(Icons.podcasts_outlined, size: 18),
                  label: Text(_liveBusy ? 'Memprosesâ€¦' : 'Hubungkan LIVE'),
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: _liveBusy ? null : _disconnectLive,
                  icon: const Icon(Icons.stop_circle_outlined, size: 18),
                  label: const Text('Putuskan'),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: const Color(0xFF0A1712),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Icon(Icons.circle, size: 10, color: statusColor),
                    const SizedBox(width: 6),
                    Text(
                      statusLabel,
                      style: TextStyle(
                        color: statusColor,
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const Spacer(),
                    Text(
                      status.username.isEmpty ? 'â€”' : '@${status.username}',
                      style: const TextStyle(color: kMuted, fontSize: 10),
                    ),
                  ],
                ),
                if (status.reason.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text(
                      status.reason,
                      style: const TextStyle(color: kMuted, fontSize: 10),
                    ),
                  ),
                if (status.roomId.isNotEmpty)
                  Text(
                    'Room: ${status.roomId} Â· event ${status.eventCount}',
                    style: const TextStyle(color: kMuted, fontSize: 10),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 10),
          Text(
            'Rak $progress/$goal terisi Â· $percent%',
            style: const TextStyle(color: kInk, fontSize: 12, fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 6),
          ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: LinearProgressIndicator(
              value: goal <= 0 ? 0 : progress / goal,
              minHeight: 8,
              backgroundColor: const Color(0xFF303430),
              valueColor: const AlwaysStoppedAnimation<Color>(kGreen),
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Viewer baru: ${coin.newViewers} Â· leaderboard 5 teratas',
            style: const TextStyle(color: kMuted, fontSize: 10),
          ),
          const SizedBox(height: 4),
          if (coin.leaderboard.isEmpty)
            const Text(
              'Belum ada kontributor koin.',
              style: TextStyle(color: kMuted, fontSize: 11),
            )
          else
            for (final entry in coin.leaderboard.take(5))
              Padding(
                padding: const EdgeInsets.only(bottom: 2),
                child: Text(
                  '#${entry.rank > 0 ? entry.rank : '-'} @${entry.username} Â· ${entry.coins} koin',
                  style: const TextStyle(color: kInk, fontSize: 11),
                ),
              ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              ActionChip(
                label: const Text('Salin prompt koin', style: TextStyle(fontSize: 11)),
                onPressed: () => _copyCoinPrompt('coinPrompt'),
              ),
              ActionChip(
                label: const Text('Sapa viewer baru', style: TextStyle(fontSize: 11)),
                onPressed: () => _copyCoinPrompt('welcome'),
              ),
              ActionChip(
                label: const Text('Prompt terima kasih', style: TextStyle(fontSize: 11)),
                onPressed: () => _copyCoinPrompt('thankYou'),
              ),
            ],
          ),
          const SizedBox(height: 8),
          const Text(
            'Simulasi saja: koin bukan pembayaran TikTok. Tidak ada auto-DM; '
            'viewer yang memulai CTA.',
            style: TextStyle(color: kMuted, fontSize: 10, height: 1.4),
          ),
        ],
      ),
    );
  }

  Widget _giftPanel() {
    final reason = unsupportedFeatureReason(_capabilities, 'giftQueue');
    if (reason != null) return _unsupportedCard(reason);
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: kSurface3,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'Antrean gift â€” simulasi, bukan pembayaran.',
            style: TextStyle(color: kMuted, fontSize: 11),
          ),
          const SizedBox(height: 8),
          if (_queueError != null)
            Text(_queueError!,
                style: const TextStyle(color: Colors.red, fontSize: 11)),
          if (_giftQueue.isEmpty)
            const Text('Belum ada gift masuk.',
                style: TextStyle(color: kMuted, fontSize: 11)),
          for (final row in _giftQueue.take(5))
            if (row is Map)
              Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        '@${row['username'] ?? 'viewer'} Â· '
                        '${row['giftName'] ?? 'gift'} Â· ${row['tier'] ?? row['coins'] ?? ''} koin',
                        style: const TextStyle(color: kInk, fontSize: 11),
                      ),
                    ),
                    TextButton(
                      onPressed: row['id'] == null
                          ? null
                          : () => _serveGift(row['id'] as Object),
                      child: const Text('Layani'),
                    ),
                  ],
                ),
              ),
          const SizedBox(height: 4),
          OutlinedButton.icon(
            onPressed: _refreshGiftQueue,
            icon: const Icon(Icons.refresh_rounded, size: 18),
            label: const Text('Muat ulang antrean'),
          ),
        ],
      ),
    );
  }

  Widget _liveEventsPanel() {
    final reason = unsupportedFeatureReason(_capabilities, 'liveEvents');
    if (reason != null) return _unsupportedCard(reason);
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: kSurface3,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text('Live event terbaru (chat/gift simulasi)',
              style: TextStyle(color: kMuted, fontSize: 11)),
          const SizedBox(height: 8),
          if (_liveEvents.isEmpty)
            const Text('Belum ada event.',
                style: TextStyle(color: kMuted, fontSize: 11)),
          for (final row in _liveEvents.take(6))
            if (row is Map)
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text(
                  '${row['type'] ?? 'event'} Â· @${row['username'] ?? '-'} Â· '
                  '${row['comment'] ?? row['giftName'] ?? ''}',
                  style: const TextStyle(color: kInk, fontSize: 11),
                ),
              ),
          const SizedBox(height: 4),
          OutlinedButton.icon(
            onPressed: _refreshLiveEvents,
            icon: const Icon(Icons.refresh_rounded, size: 18),
            label: const Text('Muat ulang event'),
          ),
        ],
      ),
    );
  }

  Widget _unsupportedCard(String reason) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0xFF303430),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        children: [
          const Icon(Icons.block_outlined, color: kMuted, size: 16),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              reason,
              style: const TextStyle(color: kMuted, fontSize: 11, height: 1.4),
            ),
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
                    child: Text('${entry.key} Â· ${entry.value['name'] ?? ''}'),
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
                  label: Text(_deciding ? 'Menganalisisâ€¦' : 'Analisis'),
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
                      'Produk: ${decision['product']['ref']} Â· ${decision['product']['name']}',
                      style: const TextStyle(color: kGreen, fontSize: 11),
                    ),
                  if (decision['draft'] is Map)
                    Text(
                      'Draft: ${decision['draft']['draftRef']} Â· ${decision['draft']['status']}',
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
            'Reward: $_rewardId Â· $_rewardStatus Â· $_rewardDecision Â· $_draftRef',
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
                        '${row['draftRef']} Â· ${row['status']} Â· ${row['alias']}',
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
            'CTA: $_cta Â· $_products produk Â· channel $_channel',
            style: const TextStyle(color: Color(0xFF9CB4A9), fontSize: 11),
          ),
          const SizedBox(height: 6),
          Text(
            'Fill ${_state.mixFill}% Â· bentuk #${_state.bottleShape} '
            'Â· label @${_state.labelUser} Â· zoom ${_state.cameraZoom.toStringAsFixed(2)}Ã— '
            'Â· layout ${_state.layout} Â· split $_split',
            style: const TextStyle(color: Color(0xFF9CB4A9), fontSize: 10),
          ),
          Text(
            'Auto $_state.auto Â· quality $_state.quality Â· webgl $_state.webgl '
            'Â· giftQueue $_state.giftQueue Â· presenter $_presenterMode',
            style: const TextStyle(color: Color(0xFF7ED5B2), fontSize: 10),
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

