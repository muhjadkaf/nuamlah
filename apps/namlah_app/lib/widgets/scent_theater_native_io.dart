import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import '../theme.dart';

import 'scent_theater_controller.dart';
export 'scent_theater_controller.dart';

/// Native Flutter 3D theater for Live Console.
/// Polls gateway control channel and renders scene/bottle/QR/chat/gift state.
/// Designed for TikTok LIVE OBS-style display: QR screenshot-ready.
class ScentTheaterNative extends StatefulWidget {
  const ScentTheaterNative({
    super.key,
    this.controlPath = '/scent/console/v1/lokal/control',
    this.channel = 'live',
    this.brand = 'lokal',
    this.embedded = false,
    this.controller,
    this.enablePolling = true,
    this.theaterUrl = '',
  });
  final String controlPath;
  final String channel;
  final String brand;
  final bool embedded;
  final ScentTheaterController? controller;
  final bool enablePolling;
  final String theaterUrl;
  @override
  State<ScentTheaterNative> createState() => _ScentTheaterNativeState();
}

class _ChatEntry {
  _ChatEntry(this.user, this.text, this.ts);
  final String user;
  final String text;
  final DateTime ts;
}

class _ScentTheaterNativeState extends State<ScentTheaterNative>
    with SingleTickerProviderStateMixin {
  late final AnimationController _tick;
  Timer? _poll;
  final Dio _dio = Dio(BaseOptions(
      connectTimeout: const Duration(seconds: 5),
      receiveTimeout: const Duration(seconds: 8)));
  int _cursor = 0;
  String _scene = 'boot';
  String _status = 'Siap';
  String _viewer = 'penonton';
  String _baseId = 'diamond';
  String _finish = 'clear';
  String _cap = 'black';
  String _dye = 'bening';
  double _fill = 0.72;
  double _cameraZoom = 1.0;
  bool _split = false;
  // product/quote
  String _quoteName = '';
  String _quoteDetail = '';
  String _quotePrice = '';
  String _quoteUrl = '';
  String _quoteQr = '';
  String _quoteFamily = '';
  String _quoteImage = '';
  bool _quoteFromOdoo = false;
  // live overlays
  String _engagement = '';
  DateTime? _engagementUntil;
  String _giftText = '';
  DateTime? _giftUntil;
  String _processLabel = '';
  int _processStage = 0;
  final List<_ChatEntry> _chats = [];
  double _rotY = 0;
  final double _rotX = -0.22;
  double _time = 0;

  static const _dyeColors = <String, Color>{
    'bening': Color(0xFFA9DBE4),
    'amber': Color(0xFFC8792E),
    'rose': Color(0xFFD9647F),
    'emerald': Color(0xFF2F9E74),
    'azure': Color(0xFF2F8FC0),
    'violet': Color(0xFF8B5FC7),
    'gold': Color(0xFFD8A848),
    'kopi': Color(0xFF6B4328),
    'smoky': Color(0xFF4B5A62),
    'pearl': Color(0xFFE5D7C3),
  };

  static const _baseShapes = <String, String>{
    'diamond': 'Diamond',
    'round': 'Round',
    'square': 'Square',
    'tall': 'Tall',
    'shortRound': 'Short Round',
    'hex': 'Hex',
    'oval': 'Oval',
    'facetedTall': 'Faceted Tall',
    'arch': 'Arch',
    'wide': 'Wide',
  };

  void _bindController() { widget.controller?.bind(_apply); }
  void _unbindController(ScentTheaterController? c) { c?.unbind(_apply); }

  @override
  void initState() {
    super.initState();
    _bindController();
    _tick = AnimationController(vsync: this, duration: const Duration(seconds: 8))
      ..addListener(() {
        if (!mounted) return;
        setState(() {
          _time += 0.016;
          _rotY += 0.008;
          final now = DateTime.now();
          if (_engagementUntil != null && now.isAfter(_engagementUntil!)) {
            _engagement = '';
            _engagementUntil = null;
          }
          if (_giftUntil != null && now.isAfter(_giftUntil!)) {
            _giftText = '';
            _giftUntil = null;
          }
        });
      })
      ..repeat();
    if (widget.enablePolling) {
      _poll = Timer.periodic(const Duration(milliseconds: 1200), (_) => _pollCommands());
      _pollCommands();
    }
  }

  @override
  void didUpdateWidget(covariant ScentTheaterNative oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.controller != widget.controller) {
      _unbindController(oldWidget.controller);
      _bindController();
    }
    if (oldWidget.controlPath != widget.controlPath ||
        oldWidget.channel != widget.channel ||
        oldWidget.brand != widget.brand) {
      _cursor = 0;
      if (widget.enablePolling) _pollCommands();
    }
  }

  @override
  void dispose() {
    _unbindController(widget.controller);
    _poll?.cancel();
    _tick.dispose();
    _dio.close();
    super.dispose();
  }

  Future<void> _pollCommands() async {
    try {
      final res = await _dio.get(widget.controlPath, queryParameters: {
        'channel': widget.channel,
        'since': _cursor,
      });
      final data = res.data is Map
          ? Map<String, dynamic>.from(res.data as Map)
          : res.data is String
              ? (jsonDecode(res.data as String) as Map<String, dynamic>)
              : <String, dynamic>{};
      _cursor = int.tryParse('${data['cursor'] ?? _cursor}') ?? _cursor;
      final cmds = data['commands'] is List ? data['commands'] as List : const [];
      for (final c in cmds) {
        if (c is Map) _apply(Map<String, dynamic>.from(c));
      }
    } catch (_) {
      // polling silent; console still usable offline
    }
  }

  void _apply(Map<String, dynamic> c) {
    final cmd = '${c['command'] ?? ''}';
    final p = c['payload'] is Map
        ? Map<String, dynamic>.from(c['payload'] as Map)
        : <String, dynamic>{};
    setState(() {
      switch (cmd) {
        case 'product':
          _applyProduct(p);
          break;
        case 'scene':
          _scene = '${p['scene'] ?? p['name'] ?? _scene}';
          _status = 'Scene ${_scene}';
          break;
        case 'viewer':
          _viewer = '${p['username'] ?? p['name'] ?? _viewer}'.replaceAll('@', '');
          _status = 'Viewer $_viewer';
          break;
        case 'shape':
        case 'previewBottle':
        case 'fillBottle':
        case 'bottle':
        case 'zoom':
          _baseId = '${p['baseId'] ?? p['base'] ?? _baseId}';
          final shapeN = int.tryParse('${p['number'] ?? p['shape'] ?? ''}');
          if (shapeN != null) _baseId = _shapeFromNumber(shapeN);
          if (p['fill'] != null) _fill = ((num.tryParse('${p['fill']}') ?? 70) / 100).clamp(0.05, 1.0);
          _scene = 'bottle';
          _status = 'Preview botol';
          break;
        case 'bottleExit':
        case 'zoomOut':
          _cameraZoom = 1.0;
          _scene = 'result';
          _status = 'Kembali';
          break;
        case 'dye':
          if (p['number'] != null) _baseId = _shapeFromNumber(int.tryParse('${p['number']}') ?? 1);
          _dye = '${p['dye'] ?? p['color'] ?? p['value'] ?? _dye}';
          _status = 'Pewarna $_dye';
          break;
        case 'cap':
          if (p['number'] != null) _baseId = _shapeFromNumber(int.tryParse('${p['number']}') ?? 1);
          _cap = '${p['cap'] ?? p['type'] ?? p['capFinish'] ?? p['value'] ?? _cap}';
          _status = 'Tutup $_cap';
          break;
        case 'chat':
        case 'keyword':
          final user = '${p['username'] ?? p['user'] ?? 'viewer'}';
          final text = '${p['text'] ?? p['comment'] ?? p['keyword'] ?? ''}';
          if (text.trim().isNotEmpty) {
            _chats.add(_ChatEntry(user, text, DateTime.now()));
            if (_chats.length > 8) _chats.removeRange(0, _chats.length - 8);
          }
          _viewer = user.replaceAll('@', '');
          if (_scene == 'boot') _scene = 'scan';
          _status = 'Chat masuk';
          break;
        case 'engagement':
          _engagement = '${p['text'] ?? p['message'] ?? ''}';
          _engagementUntil = DateTime.now().add(const Duration(seconds: 5));
          break;
        case 'gift':
          final tier = '${p['tier'] ?? p['gift'] ?? 'gift'}';
          final user = '${p['username'] ?? 'viewer'}';
          _giftText = '$user • $tier';
          _giftUntil = DateTime.now().add(const Duration(seconds: 4));
          if (p['number'] != null) _baseId = _shapeFromNumber(int.tryParse('${p['number']}') ?? 1);
          _scene = 'mixing';
          _status = 'Gift $tier';
          break;
        case 'serveGift':
          _giftText = 'SERVED • ${p['username'] ?? ''}';
          _giftUntil = DateTime.now().add(const Duration(seconds: 3));
          _status = 'Gift served';
          break;
        case 'cameraZoomIn':
          _cameraZoom = (_cameraZoom * 1.18).clamp(0.6, 2.8);
          _status = 'Zoom in';
          break;
        case 'cameraZoomOut':
          _cameraZoom = (_cameraZoom / 1.18).clamp(0.6, 2.8);
          _status = 'Zoom out';
          break;
        case 'racks':
          _scene = 'racks';
          _status = 'Rak botol';
          break;
        case 'play':
          _scene = 'scan';
          _status = 'Play';
          break;
        case 'process':
          _scene = 'process';
          _processStage = 1;
          _processLabel = 'Formula';
          _status = 'Process';
          break;
        case 'processStage':
          _scene = 'process';
          _processStage = int.tryParse('${p['stage'] ?? p['index'] ?? 1}') ?? 1;
          _processLabel = '${p['label'] ?? p['stage'] ?? 'Stage $_processStage'}';
          _status = 'Process $_processStage';
          break;
        case 'pickBottle':
          _scene = 'scan';
          final n = int.tryParse('${p['number'] ?? p['shape'] ?? ''}');
          if (n != null) _baseId = _shapeFromNumber(n);
          _status = 'Ambil botol dari rak';
          break;
        case 'openCap':
          _status = 'Tutup dibuka';
          break;
        case 'closeCap':
          _status = 'Tutup dipasang';
          break;
        case 'pour':
          _scene = 'mixing';
          if (p['color'] != null) _dye = '${p['color']}';
          if (p['dye'] != null) _dye = '${p['dye']}';
          final ml = (p['ml'] as num?)?.toDouble();
          final vol = (p['volumeMl'] as num?)?.toDouble() ?? 30.0;
          if (ml != null && vol > 0) _fill = (_fill + (ml / vol)).clamp(0.05, 1.0);
          if (p['fillRatio'] is num) _fill = (p['fillRatio'] as num).toDouble().clamp(0.05, 1.0);
          _status = 'Menuang parfum';
          break;
        case 'mix':
          _scene = 'mixing';
          if (p['resultColor'] != null) _dye = '${p['resultColor']}';
          _status = 'Mixing parfum';
          break;
        case 'applySticker':
          _status = 'Stiker dipasang: ${p['text'] ?? p['name'] ?? ''}';
          break;
        case 'setSceneProp':
          _status = 'Scene prop: ${p['id'] ?? p['name'] ?? ''}';
          break;
        case 'setBackground':
          _status = 'Background diperbarui';
          break;
        case 'listClips':
          _status = 'Daftar clip GLTF';
          break;
        case 'playClip':
          _status = 'Play GLTF clip';
          break;
        case 'stopClips':
          _status = 'Stop GLTF clips';
          break;
        case 'setMaterial':
          _status = 'Material aset diperbarui';
          break;
        case 'playSequence':
          _scene='mixing'; _status='Skenario rak->tuang->mix->tutup->stiker';
          break;
        case 'setBottleAsset':
          _status = 'Aset 3D botol diterapkan';
          break;
        case 'createCustomProduct':
          _applyProduct(Map<String, dynamic>.from(p['product'] is Map ? p['product'] as Map : p));
          _status = 'Produk custom dibuat';
          break;
        case 'aroma':
          _status = 'Aroma ${p['text'] ?? p['aroma'] ?? ''}';
          break;
        case 'inject':
        case 'shake':
        case 'showcase':
          _scene = 'mixing';
          _status = cmd;
          if (p['dye'] != null) _dye = '${p['dye']}';
          break;
        case 'variant':
          _status = 'Variant ${p['variant'] ?? ''}';
          break;
        case 'split':
          _split = p['enabled'] == true || '${p['enabled']}' == '1';
          break;
        case 'clearChat':
          _chats.clear();
          break;
        case 'reset':
          _scene = 'boot';
          _status = 'Siap';
          _quoteName = '';
          _quoteDetail = '';
          _quotePrice = '';
          _quoteUrl = '';
          _quoteQr = '';
          _quoteFamily = '';
          _chats.clear();
          _engagement = '';
          _giftText = '';
          _processLabel = '';
          _processStage = 0;
          _cameraZoom = 1.0;
          break;
        default:
          if (cmd.isNotEmpty) _status = cmd;
      }
    });
  }

  void _applyProduct(Map<String, dynamic> p) {
    final prod = p['product'] is Map
        ? Map<String, dynamic>.from(p['product'] as Map)
        : p;
    final bottle = prod['bottle'] is Map
        ? Map<String, dynamic>.from(prod['bottle'] as Map)
        : p['bottle'] is Map
            ? Map<String, dynamic>.from(p['bottle'] as Map)
            : <String, dynamic>{};
    _quoteName = '${prod['name'] ?? prod['perfumeName'] ?? _quoteName}';
    final price = prod['price'] ?? p['price'];
    if (price is num) {
      _quotePrice = 'Rp${_fmt(price.toInt())}';
    } else if (price != null && '$price'.trim().isNotEmpty) {
      _quotePrice = '$price';
    }
    final detail = '${prod['description'] ?? prod['detail'] ?? p['detail'] ?? ''}';
    final parts = detail
        .split(RegExp(r'\n+'))
        .map((s) => s.trim())
        .where((s) => s.isNotEmpty)
        .take(3)
        .toList();
    _quoteDetail = parts.join(' • ');
    _quoteUrl = '${prod['url'] ?? prod['orderUrl'] ?? p['url'] ?? p['orderUrl'] ?? _quoteUrl}';
    _quoteQr = '${prod['qrUrl'] ?? p['qrUrl'] ?? _quoteQr}';
    _quoteFamily = '${prod['family'] ?? p['family'] ?? _quoteFamily}';
    _quoteImage = '${prod['image128'] ?? prod['image'] ?? p['image128'] ?? _quoteImage}';
    _quoteFromOdoo = '${prod['source'] ?? ''}' == 'odoo' || p['odooId'] != null || prod['odooId'] != null;
    _baseId = '${bottle['baseId'] ?? prod['baseId'] ?? _baseId}';
    _finish = '${bottle['finish'] ?? _finish}';
    _cap = '${bottle['capFinish'] ?? bottle['cap'] ?? _cap}';
    _dye = '${bottle['dye'] ?? _dye}';
    final fill = bottle['fillRatio'];
    if (fill is num) _fill = fill.toDouble().clamp(0.05, 1.0);
    _scene = 'result';
    _status = 'Produk aktif';
  }

  String _shapeFromNumber(int n) {
    const shapes = ['diamond', 'round', 'square', 'tall', 'shortRound', 'hex', 'oval', 'facetedTall', 'arch', 'wide'];
    final i = ((n - 1) % shapes.length).abs();
    return shapes[i];
  }

  String _fmt(int n) {
    final s = '$n';
    final b = StringBuffer();
    for (var i = 0; i < s.length; i++) {
      final r = s.length - i;
      b.write(s[i]);
      if (r > 1 && r % 3 == 1) b.write('.');
    }
    return b.toString();
  }

  Color get _brandColor => widget.brand == 'alkaff' ? const Color(0xFFD6B16A) : const Color(0xFF8FB9A8);
  String get _brandLabel => widget.brand == 'alkaff' ? 'ALKAFF' : 'LOKAL';

  @override
  Widget build(BuildContext context) {
    final dye = _dyeColors[_dye] ?? _dyeColors['bening']!;
    final bg = _sceneBackground();
    return Container(
      decoration: BoxDecoration(
        gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: bg),
        borderRadius: widget.embedded ? BorderRadius.circular(12) : BorderRadius.zero,
        border: widget.embedded ? Border.all(color: kLine) : null,
      ),
      child: Stack(children: [
        Positioned.fill(
          child: CustomPaint(
            painter: _Theater3DPainter(
              rotY: _rotY,
              rotX: _rotX,
              time: _time,
              baseId: _baseId,
              finish: _finish,
              cap: _cap,
              dye: dye,
              fill: _fill,
              scene: _scene,
              cameraZoom: _cameraZoom,
              brandColor: _brandColor,
              giftActive: _giftText.isNotEmpty,
              processStage: _processStage,
              hasProduct: _quoteName.isNotEmpty,
            ),
          ),
        ),
        Positioned(top: 12, left: 12, right: 12, child: _topBar()),
        Positioned(left: 12, top: 58, child: _sceneBadge()),
        if (_processLabel.isNotEmpty || _scene == 'process')
          Positioned(left: 12, top: 96, child: _processBadge()),
        if (_engagement.isNotEmpty)
          Positioned(top: 72, left: 12, right: 12, child: Center(child: _engagementBanner())),
        if (_giftText.isNotEmpty)
          Positioned(top: 110, right: 12, child: _giftBanner()),
        Positioned(left: 12, bottom: 12, child: _statusCard()),
        if (_chats.isNotEmpty)
          Positioned(left: 12, bottom: 92, width: math.min(360, MediaQuery.of(context).size.width * 0.45), child: _chatPanel()),
        if (_quoteQr.isNotEmpty || _quoteName.isNotEmpty)
          Positioned(
            right: 12,
            bottom: 12,
            width: math.min(290, MediaQuery.of(context).size.width * (_split ? 0.34 : 0.42)),
            child: _qrOverlay(),
          ),
      ]),
    );
  }

  List<Color> _sceneBackground() {
    switch (_scene) {
      case 'scan':
        return const [Color(0xFF0B1E2D), Color(0xFF122B3A), Color(0xFF050B10)];
      case 'mixing':
      case 'process':
        return const [Color(0xFF2A1C12), Color(0xFF1A1410), Color(0xFF08090C)];
      case 'result':
        return const [Color(0xFF0E2A24), Color(0xFF162E2A), Color(0xFF050D0B)];
      case 'racks':
        return const [Color(0xFF161D2A), Color(0xFF1E2430), Color(0xFF07090E)];
      default:
        return const [Color(0xFF0F2029), Color(0xFF182A32), Color(0xFF060C10)];
    }
  }

  Widget _topBar() => Row(children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
          decoration: BoxDecoration(
            gradient: LinearGradient(colors: [Colors.black.withValues(alpha: 0.55), Colors.black.withValues(alpha: 0.25)]),
            borderRadius: BorderRadius.circular(24),
            border: Border.all(color: _brandColor.withValues(alpha: 0.55)),
            boxShadow: [BoxShadow(color: _brandColor.withValues(alpha: 0.18), blurRadius: 16)],
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            Container(width: 8, height: 8, decoration: BoxDecoration(color: const Color(0xFFFF4D6D), shape: BoxShape.circle, boxShadow: const [BoxShadow(color: Color(0x88FF4D6D), blurRadius: 8)])),
            const SizedBox(width: 8),
            Text(_brandLabel, style: TextStyle(color: _brandColor, fontWeight: FontWeight.w900, letterSpacing: 1.6, fontSize: 13)),
          ]),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('LIVE THEATER 3D', style: TextStyle(color: Colors.white.withValues(alpha: 0.92), fontSize: 11, fontWeight: FontWeight.w800, letterSpacing: 1.4)),
            Text('${widget.channel} ? ${_scene.toUpperCase()}', style: const TextStyle(color: Colors.white54, fontSize: 9, letterSpacing: 1.0), overflow: TextOverflow.ellipsis),
          ]),
        ),
        _tag('@$_viewer', icon: Icons.person_rounded),
      ]);

  Widget _sceneBadge() => _glassPill('SCENE ${_scene.toUpperCase()}', icon: Icons.auto_awesome_rounded, color: _brandColor);

  Widget _processBadge() => Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          gradient: const LinearGradient(colors: [Color(0xDD3A2818), Color(0xCC24180E)]),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color(0x99D6B16A)),
          boxShadow: const [BoxShadow(color: Color(0x33221100), blurRadius: 12)],
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          const Icon(Icons.science_rounded, color: Color(0xFFF0D9B0), size: 14),
          const SizedBox(width: 6),
          Text(
            _processLabel.isEmpty ? 'PROCESS STAGE $_processStage' : 'PROCESS $_processStage ? $_processLabel',
            style: const TextStyle(color: Color(0xFFF0D9B0), fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 0.8),
          ),
        ]),
      );

  Widget _engagementBanner() => AnimatedContainer(
        duration: const Duration(milliseconds: 300),
        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 10),
        decoration: BoxDecoration(
          gradient: LinearGradient(colors: [_brandColor.withValues(alpha: 0.28), const Color(0xCC10242A)]),
          borderRadius: BorderRadius.circular(30),
          border: Border.all(color: _brandColor.withValues(alpha: 0.7)),
          boxShadow: [BoxShadow(color: _brandColor.withValues(alpha: 0.2), blurRadius: 20)],
        ),
        child: Text(_engagement, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white, fontSize: 13, fontWeight: FontWeight.w700, letterSpacing: 0.2)),
      );

  Widget _giftBanner() => TweenAnimationBuilder<double>(
        tween: Tween(begin: 0.8, end: 1.0),
        duration: const Duration(milliseconds: 350),
        curve: Curves.elasticOut,
        builder: (_, s, child) => Transform.scale(scale: s, child: child),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          decoration: BoxDecoration(
            gradient: const LinearGradient(colors: [Color(0xEE5A3410), Color(0xCC3A2008)]),
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: const Color(0xCCD6B16A)),
            boxShadow: const [BoxShadow(color: Color(0x55D6B16A), blurRadius: 18)],
          ),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            const Text('??', style: TextStyle(fontSize: 18)),
            const SizedBox(width: 8),
            Text(_giftText, style: const TextStyle(color: Color(0xFFFFE7B0), fontSize: 12, fontWeight: FontWeight.w800)),
          ]),
        ),
      );

  Widget _statusCard() => Container(
        constraints: const BoxConstraints(maxWidth: 340),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          gradient: LinearGradient(colors: [Colors.black.withValues(alpha: 0.65), Colors.black.withValues(alpha: 0.35)]),
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: Colors.white.withValues(alpha: 0.08)),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Container(width: 6, height: 6, decoration: BoxDecoration(color: _brandColor, shape: BoxShape.circle)),
            const SizedBox(width: 6),
            Expanded(child: Text(_status, style: TextStyle(color: _brandColor, fontWeight: FontWeight.w800, fontSize: 10, letterSpacing: 1.1))),
          ]),
          const SizedBox(height: 6),
          Text('${_baseShapes[_baseId] ?? _baseId} ? $_finish ? $_cap ? $_dye',
              style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w600)),
          const SizedBox(height: 4),
          _miniBar('FILL', _fill, _brandColor),
          const SizedBox(height: 2),
          Text('Zoom ${_cameraZoom.toStringAsFixed(2)}x', style: const TextStyle(color: Colors.white54, fontSize: 9)),
        ]),
      );

  Widget _miniBar(String label, double v, Color c) => Row(children: [
        SizedBox(width: 28, child: Text(label, style: const TextStyle(color: Colors.white54, fontSize: 8, fontWeight: FontWeight.w700))),
        Expanded(child: ClipRRect(borderRadius: BorderRadius.circular(4), child: LinearProgressIndicator(value: v.clamp(0, 1), minHeight: 4, backgroundColor: Colors.white12, valueColor: AlwaysStoppedAnimation(c)))),
        const SizedBox(width: 6),
        Text('${(v * 100).round()}%', style: const TextStyle(color: Colors.white70, fontSize: 8)),
      ]);

  Widget _chatPanel() => Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          gradient: LinearGradient(colors: [const Color(0xCC101820).withValues(alpha: 0.85), const Color(0x9910181D)]),
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: Colors.white.withValues(alpha: 0.08)),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(Icons.chat_bubble_rounded, color: _brandColor, size: 12),
            const SizedBox(width: 6),
            const Text('LIVE CHAT', style: TextStyle(color: Colors.white70, fontSize: 9, letterSpacing: 1.2, fontWeight: FontWeight.w800)),
          ]),
          const SizedBox(height: 8),
          for (final c in _chats.reversed.take(5).toList().reversed)
            Padding(
              padding: const EdgeInsets.only(bottom: 5),
              child: RichText(maxLines: 2, overflow: TextOverflow.ellipsis, text: TextSpan(style: const TextStyle(fontSize: 11, color: Colors.white, height: 1.3), children: [
                TextSpan(text: '${c.user} ', style: TextStyle(color: _brandColor, fontWeight: FontWeight.w800)),
                TextSpan(text: c.text, style: const TextStyle(color: Colors.white70)),
              ])),
            ),
        ]),
      );

  Widget _qrOverlay() => Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          gradient: const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [Color(0xF0182830), Color(0xF0101C22)]),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: _brandColor.withValues(alpha: 0.7), width: 1.2),
          boxShadow: [BoxShadow(color: _brandColor.withValues(alpha: 0.12), blurRadius: 28, offset: const Offset(0, 10)), const BoxShadow(color: Color(0x66000000), blurRadius: 20, offset: Offset(0, 8))],
        ),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            Icon(Icons.qr_code_2_rounded, color: _brandColor, size: 16),
            const SizedBox(width: 6),
            Flexible(child: Text('SCAN & ORDER', style: TextStyle(color: _brandColor, fontSize: 11, letterSpacing: 1.6, fontWeight: FontWeight.w900), overflow: TextOverflow.ellipsis)),
            if (_quoteFromOdoo) ...[
              const SizedBox(width: 8),
              Container(padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2), decoration: BoxDecoration(color: const Color(0xFF1B5E20), borderRadius: BorderRadius.circular(8)), child: const Text('ODOO REAL', style: TextStyle(color: Colors.white, fontSize: 7, fontWeight: FontWeight.w800, letterSpacing: 0.5))),
            ],
          ]),
          const SizedBox(height: 10),
          if (_quoteImage.isNotEmpty && _quoteQr.isNotEmpty)
            Padding(padding: const EdgeInsets.only(bottom: 8), child: ClipRRect(borderRadius: BorderRadius.circular(10), child: Image.memory(base64Decode(_quoteImage), width: 56, height: 56, fit: BoxFit.cover, errorBuilder: (_, __, ___) => const SizedBox.shrink()))),
          if (_quoteQr.isNotEmpty)
            Container(
              decoration: BoxDecoration(borderRadius: BorderRadius.circular(14), boxShadow: [BoxShadow(color: Colors.white.withValues(alpha: 0.08), blurRadius: 12)]),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(14),
                child: Container(
                  color: Colors.white,
                  padding: const EdgeInsets.all(8),
                  child: Image.network(_quoteQr, width: 170, height: 170, fit: BoxFit.contain,
                      errorBuilder: (_, __, ___) => Container(width: 170, height: 170, alignment: Alignment.center, color: Colors.white, child: const Icon(Icons.qr_code_2, color: Colors.black26, size: 64))),
                ),
              ),
            )
          else
            Container(
              width: 170, height: 170, alignment: Alignment.center,
              decoration: BoxDecoration(color: Colors.white.withValues(alpha: 0.06), borderRadius: BorderRadius.circular(14), border: Border.all(color: Colors.white12)),
              child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
                Icon(Icons.shopping_bag_outlined, color: _brandColor.withValues(alpha: 0.5), size: 40),
                const SizedBox(height: 8),
                const Text('Pilih produk\nuntuk tampilkan QR', textAlign: TextAlign.center, style: TextStyle(color: Colors.white54, fontSize: 11)),
              ]),
            ),
          const SizedBox(height: 10),
          Text(_quoteName.isEmpty ? 'Produk Pilihan' : _quoteName, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 15, height: 1.2), textAlign: TextAlign.center, maxLines: 2, overflow: TextOverflow.ellipsis),
          if (_quoteFamily.isNotEmpty)
            Padding(padding: const EdgeInsets.only(top: 2), child: Text(_quoteFamily.toUpperCase(), style: TextStyle(color: _brandColor.withValues(alpha: 0.8), fontSize: 9, letterSpacing: 1.1, fontWeight: FontWeight.w700), textAlign: TextAlign.center)),
          if (_quoteDetail.isNotEmpty)
            Padding(padding: const EdgeInsets.only(top: 4), child: Text(_quoteDetail, style: const TextStyle(color: Colors.white60, fontSize: 10, height: 1.3), textAlign: TextAlign.center, maxLines: 3, overflow: TextOverflow.ellipsis)),
          if (_quotePrice.isNotEmpty)
            Container(
              margin: const EdgeInsets.only(top: 8),
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
              decoration: BoxDecoration(color: _brandColor.withValues(alpha: 0.15), borderRadius: BorderRadius.circular(20), border: Border.all(color: _brandColor.withValues(alpha: 0.35))),
              child: Text(_quotePrice, style: TextStyle(color: _brandColor, fontSize: 22, fontWeight: FontWeight.w900, letterSpacing: 0.5)),
            ),
          if (_quoteUrl.isNotEmpty)
            Padding(padding: const EdgeInsets.only(top: 6), child: Text(_quoteUrl, style: const TextStyle(color: Colors.white38, fontSize: 8), textAlign: TextAlign.center, maxLines: 1, overflow: TextOverflow.ellipsis)),
          if (_quoteName.isNotEmpty) ...[
            const SizedBox(height: 8),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(vertical: 8),
              decoration: BoxDecoration(gradient: LinearGradient(colors: [_brandColor, _brandColor.withValues(alpha: 0.75)]), borderRadius: BorderRadius.circular(12), boxShadow: [BoxShadow(color: _brandColor.withValues(alpha: 0.3), blurRadius: 12)]),
              child: const Text('BELI SEKARANG', textAlign: TextAlign.center, style: TextStyle(color: Colors.black, fontSize: 11, fontWeight: FontWeight.w900, letterSpacing: 1.2)),
            ),
          ],
          const SizedBox(height: 6),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(color: const Color(0xFF1A3A30), borderRadius: BorderRadius.circular(12)),
            child: FittedBox(fit: BoxFit.scaleDown, child: Row(mainAxisSize: MainAxisSize.min, children: const [
              Icon(Icons.camera_alt_rounded, color: Color(0xFF8FB9A8), size: 12),
              SizedBox(width: 4),
              Text('Screenshot QR ini untuk pesan', style: TextStyle(color: Color(0xFF8FB9A8), fontSize: 9, fontWeight: FontWeight.w700)),
            ])),
          ),
        ]),
      );

  Widget _tag(String text, {IconData? icon}) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(color: Colors.black.withValues(alpha: 0.35), borderRadius: BorderRadius.circular(20), border: Border.all(color: Colors.white.withValues(alpha: 0.15))),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          if (icon != null) ...[Icon(icon, color: Colors.white70, size: 12), const SizedBox(width: 4)],
          Text(text, style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w500)),
        ]),
      );

  Widget _glassPill(String text, {IconData? icon, Color? color}) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
        decoration: BoxDecoration(color: Colors.black.withValues(alpha: 0.35), borderRadius: BorderRadius.circular(20), border: Border.all(color: (color ?? Colors.white).withValues(alpha: 0.3))),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          if (icon != null) ...[Icon(icon, color: color ?? Colors.white70, size: 13), const SizedBox(width: 6)],
          Text(text, style: TextStyle(color: color ?? Colors.white, fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.0)),
        ]),
      );
}

class _Vec3 {
  const _Vec3(this.x, this.y, this.z);
  final double x, y, z;
}

class _Face3D {
  _Face3D(this.verts, this.color);
  final List<_Vec3> verts;
  final Color color;
}

class _ProjFace {
  _ProjFace(this.pts, this.color, this.z);
  final List<Offset> pts;
  final Color color;
  final double z;
}

class _Theater3DPainter extends CustomPainter {
  _Theater3DPainter({
    required this.rotY, required this.rotX, required this.time,
    required this.baseId, required this.finish, required this.cap,
    required this.dye, required this.fill, required this.scene,
    required this.cameraZoom, required this.brandColor,
    required this.giftActive, required this.processStage, required this.hasProduct,
  });
  final double rotY, rotX, time, fill, cameraZoom;
  final String baseId, finish, cap, scene;
  final Color dye, brandColor;
  final bool giftActive, hasProduct;
  final int processStage;

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width * 0.40, size.height * 0.55);
    _drawBackdrop(canvas, size);
    _drawStage(canvas, size, center);
    _drawParticles(canvas, size, center);
    _drawBottleReflection(canvas, size, center);
    _drawBottle(canvas, center, size);
    _drawProcessRing(canvas, size, center);
    _drawHeroFrame(canvas, size);
  }

  void _drawBackdrop(Canvas canvas, Size size) {
    // cinematic vignette
    canvas.drawRect(Offset.zero & size, Paint()..shader = RadialGradient(center: const Alignment( -0.1, -0.2), radius: 1.1, colors: [Colors.transparent, Colors.black.withValues(alpha: 0.35)]).createShader(Offset.zero & size));
    // spotlights
    canvas.drawRect(Offset.zero & size, Paint()..shader = RadialGradient(colors: [brandColor.withValues(alpha: 0.14), Colors.transparent]).createShader(Rect.fromCircle(center: Offset(size.width * 0.35, size.height * 0.22), radius: size.width * 0.5)));
    canvas.drawRect(Offset.zero & size, Paint()..shader = RadialGradient(colors: [const Color(0xFF6A9BD8).withValues(alpha: 0.08), Colors.transparent]).createShader(Rect.fromCircle(center: Offset(size.width * 0.78, size.height * 0.18), radius: size.width * 0.28)));
    if (hasProduct) {
      canvas.drawRect(Offset.zero & size, Paint()..shader = RadialGradient(colors: [const Color(0xFFD6B16A).withValues(alpha: 0.08), Colors.transparent]).createShader(Rect.fromCircle(center: Offset(size.width * 0.72, size.height * 0.55), radius: size.width * 0.25)));
    }
    // horizon grid
    final gridPaint = Paint()..color = Colors.white.withValues(alpha: 0.025)..strokeWidth = 1;
    final horizon = size.height * 0.62;
    for (var i = 0; i < 14; i++) { final y = horizon + i * i * 2.0; if (y > size.height) break; canvas.drawLine(Offset(0, y), Offset(size.width, y), gridPaint); }
    for (var i = -8; i <= 8; i++) { canvas.drawLine(Offset(size.width * 0.4 + i * 30, horizon), Offset(size.width * 0.4 + i * 90, size.height), gridPaint); }
  }

  void _drawStage(Canvas canvas, Size size, Offset center) {
    final py = size.height * 0.79;
    // floor shadow
    canvas.drawOval(Rect.fromCenter(center: Offset(center.dx, py + 12), width: 420 * cameraZoom, height: 76 * cameraZoom), Paint()..color = Colors.black.withValues(alpha: 0.38));
    // podium body
    final podiumW = 320.0 * cameraZoom;
    final podiumH = 30.0 * cameraZoom;
    final rect = Rect.fromCenter(center: Offset(center.dx, py), width: podiumW, height: podiumH);
    final rrect = RRect.fromRectAndRadius(rect, const Radius.circular(10));
    canvas.drawRRect(rrect, Paint()..shader = const LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [Color(0xFF334450), Color(0xFF141D24)]).createShader(rect));
    canvas.drawRRect(rrect, Paint()..style = PaintingStyle.stroke..strokeWidth = 1.4..color = brandColor.withValues(alpha: 0.5));
    // neon ring
    final pulse = 0.22 + 0.10 * math.sin(time * 2.2);
    canvas.drawOval(Rect.fromCenter(center: Offset(center.dx, py - podiumH / 2), width: podiumW * 0.94, height: 16 * cameraZoom), Paint()..style = PaintingStyle.stroke..strokeWidth = 2.5..color = brandColor.withValues(alpha: pulse)..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4));
    canvas.drawOval(Rect.fromCenter(center: Offset(center.dx, py - podiumH / 2), width: podiumW * 0.94, height: 16 * cameraZoom), Paint()..style = PaintingStyle.stroke..strokeWidth = 1.2..color = brandColor.withValues(alpha: pulse + 0.2));
    canvas.drawOval(Rect.fromCenter(center: Offset(center.dx, py - podiumH / 2), width: podiumW * 0.56, height: 9 * cameraZoom), Paint()..style = PaintingStyle.stroke..strokeWidth = 1..color = Colors.white.withValues(alpha: 0.12));
    // light beam
    final beam = Path()..moveTo(center.dx - 40 * cameraZoom, py - podiumH)..lineTo(center.dx + 40 * cameraZoom, py - podiumH)..lineTo(center.dx + 140 * cameraZoom, size.height * 0.05)..lineTo(center.dx - 140 * cameraZoom, size.height * 0.05)..close();
    canvas.drawPath(beam, Paint()..shader = LinearGradient(begin: Alignment.bottomCenter, end: Alignment.topCenter, colors: [brandColor.withValues(alpha: 0.07), Colors.transparent]).createShader(Rect.fromLTWH(center.dx - 140, 0, 280, py)));

    if (scene == 'racks') _drawRacks(canvas, size, center, py);
  }

  void _drawRacks(Canvas canvas, Size size, Offset center, double py) {
    for (var side = -1; side <= 1; side += 2) {
      for (var i = 0; i < 4; i++) {
        final x = center.dx + side * (130.0 + i * 44.0) - 14;
        final shelf = RRect.fromRectAndRadius(Rect.fromLTWH(x, size.height * 0.28, 28, 180), const Radius.circular(8));
        canvas.drawRRect(shelf, Paint()..color = Colors.white.withValues(alpha: 0.05));
        canvas.drawRRect(shelf, Paint()..style = PaintingStyle.stroke..strokeWidth = 1..color = brandColor.withValues(alpha: 0.18));
        for (var j = 0; j < 3; j++) {
          final by = size.height * 0.36 + j * 52.0;
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(x + 14, by), width: 12, height: 30), const Radius.circular(3)), Paint()..color = brandColor.withValues(alpha: 0.10 + j * 0.03));
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(x + 14, by - 17), width: 6, height: 6), const Radius.circular(2)), Paint()..color = Colors.white.withValues(alpha: 0.12));
        }
      }
    }
  }

  void _drawParticles(Canvas canvas, Size size, Offset center) {
    final rng = math.Random(42);
    final count = giftActive ? 36 : 18;
    for (var i = 0; i < count; i++) {
      final baseX = rng.nextDouble() * size.width;
      final speed = 15 + rng.nextDouble() * 35;
      final phase = rng.nextDouble() * math.pi * 2;
      final y = (size.height - ((time * speed + rng.nextDouble() * size.height) % (size.height + 40)));
      final x = baseX + math.sin(time * 0.7 + phase) * 14;
      final r = 0.8 + rng.nextDouble() * 2.4;
      final alpha = (0.12 + 0.28 * math.sin(time + phase)).clamp(0.0, 0.55);
      final c = giftActive && i % 3 == 0 ? const Color(0xFFFFD166) : (i.isEven ? brandColor : Colors.white);
      canvas.drawCircle(Offset(x, y), r, Paint()..color = c.withValues(alpha: alpha));
    }
    // bokeh
    final bokeh = math.Random(7);
    for (var i = 0; i < 8; i++) {
      final bx = bokeh.nextDouble() * size.width;
      final by = bokeh.nextDouble() * size.height * 0.6;
      final br = 8.0 + bokeh.nextDouble() * 22;
      canvas.drawCircle(Offset(bx, by), br, Paint()..color = brandColor.withValues(alpha: 0.02 + 0.02 * math.sin(time * 0.5 + i)));
    }
    // hero sparkles
    for (var i = 0; i < 8; i++) {
      final a = time * 0.6 + i * math.pi / 4;
      final rad = 95.0 * cameraZoom + 12 * math.sin(time * 1.4 + i);
      final px = center.dx + math.cos(a) * rad;
      final py = size.height * 0.42 + math.sin(a * 0.8) * 65;
      final alpha = (0.18 + 0.35 * math.sin(time * 2.2 + i)).clamp(0.0, 0.7);
      canvas.drawCircle(Offset(px, py), 1.8 + (i % 3) * 0.6, Paint()..color = Colors.white.withValues(alpha: alpha)..maskFilter = const MaskFilter.blur(BlurStyle.normal, 1));
    }
  }

  void _drawBottleReflection(Canvas canvas, Size size, Offset center) {
    // simple reflection glow under bottle
    final ry = size.height * 0.76;
    canvas.drawOval(Rect.fromCenter(center: Offset(center.dx, ry), width: 70 * cameraZoom, height: 14 * cameraZoom), Paint()..shader = RadialGradient(colors: [dye.withValues(alpha: 0.18), Colors.transparent]).createShader(Rect.fromCenter(center: Offset(center.dx, ry), width: 90 * cameraZoom, height: 20 * cameraZoom)));
  }

  void _drawProcessRing(Canvas canvas, Size size, Offset center) {
    if (scene != 'process' && processStage <= 0) return;
    final r = 135.0 * cameraZoom;
    final rect = Rect.fromCircle(center: Offset(center.dx, size.height * 0.45), radius: r);
    canvas.drawArc(rect, -math.pi / 2, math.pi * 2, false, Paint()..style = PaintingStyle.stroke..strokeWidth = 4..color = Colors.white.withValues(alpha: 0.07));
    final sweep = (processStage.clamp(0, 8) / 8) * math.pi * 2;
    canvas.drawArc(rect, -math.pi / 2, sweep, false, Paint()..style = PaintingStyle.stroke..strokeWidth = 4..strokeCap = StrokeCap.round..color = brandColor.withValues(alpha: 0.75)..maskFilter = const MaskFilter.blur(BlurStyle.normal, 2));
    canvas.drawArc(rect, -math.pi / 2, sweep, false, Paint()..style = PaintingStyle.stroke..strokeWidth = 2.5..strokeCap = StrokeCap.round..color = brandColor);
    // stage dots
    for (var i = 0; i < 8; i++) {
      final a = -math.pi / 2 + (i / 8) * math.pi * 2;
      final dx = center.dx + math.cos(a) * r;
      final dy = size.height * 0.45 + math.sin(a) * r;
      final active = i < processStage;
      canvas.drawCircle(Offset(dx, dy), active ? 4 : 3, Paint()..color = active ? brandColor : Colors.white24);
    }
  }

  void _drawHeroFrame(Canvas canvas, Size size) {
    // cinematic corner brackets
    final p = Paint()..style = PaintingStyle.stroke..strokeWidth = 2..color = brandColor.withValues(alpha: 0.35);
    const m = 14.0; const l = 28.0;
    canvas.drawPath(Path()..moveTo(m, m + l)..lineTo(m, m)..lineTo(m + l, m), p);
    canvas.drawPath(Path()..moveTo(size.width - m - l, m)..lineTo(size.width - m, m)..lineTo(size.width - m, m + l), p);
    canvas.drawPath(Path()..moveTo(m, size.height - m - l)..lineTo(m, size.height - m)..lineTo(m + l, size.height - m), p);
    canvas.drawPath(Path()..moveTo(size.width - m - l, size.height - m)..lineTo(size.width - m, size.height - m)..lineTo(size.width - m, size.height - m - l), p);
  }

  void _drawBottle(Canvas canvas, Offset center, Size size) {
    final scale = math.min(size.width, size.height) * 0.00255 * cameraZoom;
    final faces = _buildBottleFaces();
    final projected = <_ProjFace>[];
    final cosY = math.cos(rotY), sinY = math.sin(rotY);
    final cosX = math.cos(rotX), sinX = math.sin(rotX);
    final bob = math.sin(time * 1.5) * 4.5;
    final c = Offset(center.dx, center.dy + bob);
    for (final face in faces) {
      final pts = <Offset>[];
      double avgZ = 0;
      for (final p in face.verts) {
        var x = p.x * scale, y = p.y * scale, z = p.z * scale;
        final x1 = x * cosY - z * sinY; final z1 = x * sinY + z * cosY; x = x1; z = z1;
        final y1 = y * cosX - z * sinX; final z2 = y * sinX + z * cosX; y = y1; z = z2;
        const persp = 900.0; final f = persp / (persp + z);
        pts.add(Offset(c.dx + x * f, c.dy + y * f)); avgZ += z;
      }
      avgZ /= face.verts.length;
      projected.add(_ProjFace(pts, face.color, avgZ));
    }
    projected.sort((a, b) => a.z.compareTo(b.z));
    canvas.drawOval(Rect.fromCenter(center: Offset(center.dx, size.height * 0.785 - 2), width: 95 * cameraZoom, height: 18 * cameraZoom), Paint()..color = Colors.black.withValues(alpha: 0.22));
    for (final f in projected) {
      final path = Path()..addPolygon(f.pts, true);
      canvas.drawPath(path, Paint()..color = f.color);
      canvas.drawPath(path, Paint()..color = Colors.white.withValues(alpha: 0.10)..style = PaintingStyle.stroke..strokeWidth = 0.5);
    }
    // specular highlight
    canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(c.dx - 20 * cameraZoom, c.dy - 15), width: 26 * cameraZoom, height: 170 * cameraZoom), Radius.circular(20 * cameraZoom)), Paint()..shader = LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [Colors.white.withValues(alpha: 0.14), Colors.transparent, Colors.white.withValues(alpha: 0.03)]).createShader(Rect.fromCenter(center: c, width: 120 * cameraZoom, height: 220 * cameraZoom)));
  }

  List<_Face3D> _buildBottleFaces() {
    final faces = <_Face3D>[];
    final glass = finish == 'matte' ? const Color(0xCCDDE3E8) : const Color(0x66DCE8EE);
    final capColor = (cap == 'silver' || cap == 'silverRing') ? const Color(0xFFC7D0D2) : const Color(0xFF1B2226);
    final accent = cap == 'silverRing' ? const Color(0xFFD6B16A) : null;

    // Base dimensions by shape (10 physical models)
    double bw = 58, bh = 120, bd = 46, neckW = 14, neckH = 28, capH = cap == 'silver' ? 34 : 24;
    switch (baseId) {
      case 'round': bw = 56; bh = 118; bd = 56; break;
      case 'square': bw = 62; bh = 112; bd = 62; break;
      case 'tall': bw = 46; bh = 150; bd = 40; neckH = 32; break;
      case 'shortRound': bw = 64; bh = 92; bd = 64; capH += 2; break;
      case 'hex': bw = 58; bh = 118; bd = 52; break;
      case 'oval': bw = 68; bh = 112; bd = 40; break;
      case 'facetedTall': bw = 50; bh = 146; bd = 44; break;
      case 'arch': bw = 64; bh = 110; bd = 46; break;
      case 'wide': bw = 78; bh = 96; bd = 48; break;
      case 'diamond':
      default: bw = 58; bh = 120; bd = 46;
    }

    final top = -bh / 2;
    final bottom = bh / 2;

    if (baseId == 'round' || baseId == 'shortRound') {
      _addCylinder(faces, 0, top, 0, bw / 2, bh, 16, glass);
      _addCylinder(faces, 0, bottom - (bh * fill.clamp(0.0, 1.0) * 0.9) - 4, 0, bw / 2 - 4, bh * fill.clamp(0.0, 1.0) * 0.9, 16, _liquid());
      _addCylinder(faces, 0, top - neckH, 0, neckW, neckH, 12, glass);
      _addCylinder(faces, 0, top - neckH - capH, 0, neckW + 4, capH, 12, capColor);
    } else if (baseId == 'hex') {
      _addCylinder(faces, 0, top, 0, bw / 2, bh, 6, glass);
      _addCylinder(faces, 0, bottom - (bh * fill.clamp(0.0, 1.0) * 0.9) - 4, 0, bw / 2 - 4, bh * fill.clamp(0.0, 1.0) * 0.9, 6, _liquid());
      _addCylinder(faces, 0, top - neckH, 0, neckW, neckH, 8, glass);
      _addCylinder(faces, 0, top - neckH - capH, 0, neckW + 4, capH, 8, capColor);
    } else {
      // box/prism variants with profile tweaks
      final taperTop = (baseId == 'diamond' || baseId == 'arch') ? 0.72 : (baseId == 'facetedTall' ? 0.84 : 1.0);
      final taperBottom = baseId == 'diamond' ? 0.86 : 1.0;
      _addTaperedBox(faces, 0, top, 0, bw, bh, bd, glass, taperTop: taperTop, taperBottom: taperBottom);
      final lh = bh * fill.clamp(0.0, 1.0) * 0.9;
      if (lh > 2) {
        _addTaperedBox(faces, 0, bottom - lh - 4, 0, bw - 10, lh, bd - 10, _liquid(), taperTop: taperTop, taperBottom: 1.0);
      }
      _addBox(faces, -neckW, top - neckH, -neckW, neckW * 2, neckH, neckW * 2, glass);
      _addBox(faces, -neckW - 4, top - neckH - capH, -neckW - 4, (neckW + 4) * 2, capH, (neckW + 4) * 2, capColor);
      if (accent != null) {
        _addBox(faces, -neckW - 5, top - neckH - 4, -neckW - 5, (neckW + 5) * 2, 4, (neckW + 5) * 2, accent);
      }
    }
    return faces;
  }

  Color _liquid() {
    final a = (0.82 * 255).round();
    return Color.fromARGB(a, (dye.r * 255).round(), (dye.g * 255).round(), (dye.b * 255).round());
  }

  void _addBox(List<_Face3D> faces, double x, double y, double z, double w, double h, double d, Color color) {
    _addTaperedBox(faces, x + w / 2, y, z + d / 2, w, h, d, color);
  }

  void _addTaperedBox(List<_Face3D> faces, double cx, double top, double cz, double w, double h, double d, Color color, {double taperTop = 1.0, double taperBottom = 1.0}) {
    final hwB = (w * taperBottom) / 2, hdB = (d * taperBottom) / 2;
    final hwT = (w * taperTop) / 2, hdT = (d * taperTop) / 2;
    final y0 = top, y1 = top + h;
    final v = <_Vec3>[
      _Vec3(cx - hwT, y0, cz - hdT), _Vec3(cx + hwT, y0, cz - hdT), _Vec3(cx + hwB, y1, cz - hdB), _Vec3(cx - hwB, y1, cz - hdB),
      _Vec3(cx - hwT, y0, cz + hdT), _Vec3(cx + hwT, y0, cz + hdT), _Vec3(cx + hwB, y1, cz + hdB), _Vec3(cx - hwB, y1, cz + hdB),
    ];
    const idx = [[0,1,2,3],[5,4,7,6],[0,4,5,1],[3,2,6,7],[1,5,6,2],[4,0,3,7]];
    const shades = [0.95, 0.72, 0.88, 0.78, 0.92, 0.68];
    for (var i = 0; i < idx.length; i++) {
      final f = idx[i];
      faces.add(_Face3D([v[f[0]], v[f[1]], v[f[2]], v[f[3]]], _shade(color, shades[i])));
    }
  }

  void _addCylinder(List<_Face3D> faces, double cx, double top, double cz, double r, double h, int segments, Color color) {
    final bottom = top + h;
    for (var i = 0; i < segments; i++) {
      final a0 = (i / segments) * math.pi * 2;
      final a1 = ((i + 1) / segments) * math.pi * 2;
      final x0 = cx + math.cos(a0) * r, z0 = cz + math.sin(a0) * r;
      final x1 = cx + math.cos(a1) * r, z1 = cz + math.sin(a1) * r;
      final shade = 0.68 + 0.28 * ((math.cos((a0 + a1) / 2) + 1) / 2);
      faces.add(_Face3D([
        _Vec3(x0, top, z0), _Vec3(x1, top, z1), _Vec3(x1, bottom, z1), _Vec3(x0, bottom, z0),
      ], _shade(color, shade)));
    }
    // top cap
    final topPts = <_Vec3>[];
    final botPts = <_Vec3>[];
    for (var i = 0; i < segments; i++) {
      final a = (i / segments) * math.pi * 2;
      topPts.add(_Vec3(cx + math.cos(a) * r, top, cz + math.sin(a) * r));
      botPts.add(_Vec3(cx + math.cos(a) * r, bottom, cz + math.sin(a) * r));
    }
    for (var i = 1; i < segments - 1; i++) {
      faces.add(_Face3D([topPts[0], topPts[i], topPts[i + 1]], _shade(color, 0.96)));
      faces.add(_Face3D([botPts[0], botPts[i + 1], botPts[i]], _shade(color, 0.74)));
    }
  }

  Color _shade(Color c, double f) {
    int ch(int v) => (v * f).clamp(0, 255).round();
    return Color.fromARGB((c.a * 255).round(), ch((c.r * 255).round()), ch((c.g * 255).round()), ch((c.b * 255).round()));
  }

  @override
  bool shouldRepaint(covariant _Theater3DPainter old) =>
      old.rotY != rotY || old.rotX != rotX || old.baseId != baseId || old.finish != finish || old.cap != cap || old.dye != dye || old.fill != fill || old.scene != scene || old.cameraZoom != cameraZoom || old.brandColor != brandColor || old.giftActive != giftActive || old.processStage != processStage || old.hasProduct != hasProduct;
}
