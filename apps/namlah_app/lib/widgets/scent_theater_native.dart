import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import '../theme.dart';

class ScentTheaterController {
  void Function(Map<String, dynamic> command)? _apply;
  void push(Map<String, dynamic> command) => _apply?.call(command);
  void pushAll(List<Map<String, dynamic>> commands) {
    for (final c in commands) { push(c); }
  }
}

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
  });
  final String controlPath;
  final String channel;
  final String brand;
  final bool embedded;
  final ScentTheaterController? controller;
  final bool enablePolling;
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

  void _bindController() { widget.controller?._apply = _apply; }
  void _unbindController(ScentTheaterController? c) { if (c?._apply == _apply) c?._apply = null; }

  @override
  void initState() {
    super.initState();
    _bindController();
    _tick = AnimationController(vsync: this, duration: const Duration(seconds: 8))
      ..addListener(() {
        if (!mounted) return;
        setState(() {
          _rotY += 0.010;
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
              baseId: _baseId,
              finish: _finish,
              cap: _cap,
              dye: dye,
              fill: _fill,
              scene: _scene,
              cameraZoom: _cameraZoom,
              brandColor: _brandColor,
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
        return const [Color(0xFF15242E), Color(0xFF091015)];
      case 'mixing':
      case 'process':
        return const [Color(0xFF201A14), Color(0xFF090D10)];
      case 'result':
        return const [Color(0xFF182A26), Color(0xFF081010)];
      case 'racks':
        return const [Color(0xFF1C2028), Color(0xFF090B10)];
      default:
        return const [Color(0xFF18252B), Color(0xFF070C10)];
    }
  }

  Widget _topBar() => Row(children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          decoration: BoxDecoration(
            color: Colors.black45,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: _brandColor.withValues(alpha: 0.45)),
          ),
          child: Text(_brandLabel,
              style: TextStyle(color: _brandColor, fontWeight: FontWeight.w800, letterSpacing: 1.2)),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            'LIVE THEATER 3D • ${widget.channel}',
            style: const TextStyle(color: Colors.white70, fontSize: 11, letterSpacing: 1.1),
            overflow: TextOverflow.ellipsis,
          ),
        ),
        _tag('@$_viewer'),
      ]);

  Widget _sceneBadge() => _tag('SCENE ${_scene.toUpperCase()}');

  Widget _processBadge() => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(color: const Color(0xCC3A2818), borderRadius: BorderRadius.circular(10), border: Border.all(color: const Color(0x88D6B16A))),
        child: Text(
          _processLabel.isEmpty ? 'PROCESS STAGE $_processStage' : 'PROCESS $_processStage • $_processLabel',
          style: const TextStyle(color: Color(0xFFF0D9B0), fontSize: 11, fontWeight: FontWeight.w700),
        ),
      );

  Widget _engagementBanner() => Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
        decoration: BoxDecoration(color: const Color(0xCC10242A), borderRadius: BorderRadius.circular(20), border: Border.all(color: _brandColor.withValues(alpha: 0.6))),
        child: Text(_engagement, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white, fontSize: 13, fontWeight: FontWeight.w600)),
      );

  Widget _giftBanner() => Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(color: const Color(0xCC4A3110), borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0xAAD6B16A))),
        child: Text('🎁 $_giftText', style: const TextStyle(color: Color(0xFFFFE7B0), fontSize: 12, fontWeight: FontWeight.w700)),
      );

  Widget _statusCard() => Container(
        constraints: const BoxConstraints(maxWidth: 320),
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(color: Colors.black54, borderRadius: BorderRadius.circular(12), border: Border.all(color: Colors.white10)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(_status, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 12)),
          const SizedBox(height: 2),
          Text(
            '${_baseShapes[_baseId] ?? _baseId} • $_finish • $_cap • $_dye',
            style: const TextStyle(color: Colors.white70, fontSize: 10),
          ),
          Text(
            'Zoom ${_cameraZoom.toStringAsFixed(2)}x • Fill ${(_fill * 100).round()}%',
            style: const TextStyle(color: Colors.white54, fontSize: 10),
          ),
        ]),
      );

  Widget _chatPanel() => Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(color: const Color(0x9910181D), borderRadius: BorderRadius.circular(12), border: Border.all(color: Colors.white10)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('LIVE CHAT', style: TextStyle(color: Colors.white54, fontSize: 9, letterSpacing: 1.1, fontWeight: FontWeight.w700)),
          const SizedBox(height: 6),
          for (final c in _chats.reversed.take(4).toList().reversed)
            Padding(
              padding: const EdgeInsets.only(bottom: 4),
              child: RichText(text: TextSpan(style: const TextStyle(fontSize: 11, color: Colors.white), children: [
                TextSpan(text: '${c.user}: ', style: TextStyle(color: _brandColor, fontWeight: FontWeight.w700)),
                TextSpan(text: c.text),
              ])),
            ),
        ]),
      );

  Widget _qrOverlay() => Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: const Color(0xF0142128),
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: _brandColor.withValues(alpha: 0.65)),
          boxShadow: const [BoxShadow(color: Color(0x44000000), blurRadius: 18, offset: Offset(0, 8))],
        ),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Text('SCAN & ORDER', style: TextStyle(color: _brandColor, fontSize: 10, letterSpacing: 1.3, fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          if (_quoteQr.isNotEmpty)
            ClipRRect(
              borderRadius: BorderRadius.circular(10),
              child: Container(
                color: Colors.white,
                padding: const EdgeInsets.all(6),
                child: Image.network(
                  _quoteQr,
                  width: 180,
                  height: 180,
                  fit: BoxFit.contain,
                  errorBuilder: (_, __, ___) => Container(width: 180, height: 180, alignment: Alignment.center, color: Colors.white, child: const Text('QR', style: TextStyle(color: Colors.black54))),
                ),
              ),
            )
          else
            Container(
              width: 180, height: 180, alignment: Alignment.center,
              decoration: BoxDecoration(color: Colors.white10, borderRadius: BorderRadius.circular(10)),
              child: const Text('QR siap setelah\nQuote dibuat', textAlign: TextAlign.center, style: TextStyle(color: Colors.white70, fontSize: 11)),
            ),
          const SizedBox(height: 8),
          Text(_quoteName.isEmpty ? 'Produk' : _quoteName, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 14), textAlign: TextAlign.center),
          if (_quoteFamily.isNotEmpty)
            Text(_quoteFamily, style: const TextStyle(color: Colors.white60, fontSize: 10), textAlign: TextAlign.center),
          if (_quoteDetail.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 2),
              child: Text(_quoteDetail, style: const TextStyle(color: Colors.white70, fontSize: 10), textAlign: TextAlign.center, maxLines: 3, overflow: TextOverflow.ellipsis),
            ),
          if (_quotePrice.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 4),
              child: Text(_quotePrice, style: TextStyle(color: _brandColor, fontSize: 22, fontWeight: FontWeight.w900)),
            ),
          if (_quoteUrl.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 2),
              child: Text(_quoteUrl, style: const TextStyle(color: Colors.white54, fontSize: 9), textAlign: TextAlign.center, maxLines: 2, overflow: TextOverflow.ellipsis),
            ),
          const SizedBox(height: 4),
          const Text('Screenshot QR ini untuk pesan', style: TextStyle(color: Color(0xFF8FB9A8), fontSize: 10, fontWeight: FontWeight.w600)),
        ]),
      );

  Widget _tag(String text) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(color: const Color(0xAA13242A), borderRadius: BorderRadius.circular(20), border: Border.all(color: Colors.white24)),
        child: Text(text, style: const TextStyle(color: Colors.white, fontSize: 11)),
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
    required this.rotY,
    required this.rotX,
    required this.baseId,
    required this.finish,
    required this.cap,
    required this.dye,
    required this.fill,
    required this.scene,
    required this.cameraZoom,
    required this.brandColor,
  });
  final double rotY, rotX, fill, cameraZoom;
  final String baseId, finish, cap, scene;
  final Color dye, brandColor;

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width * 0.42, size.height * 0.58);
    _drawStage(canvas, size, center);
    _drawBottle(canvas, center, size);
  }

  void _drawStage(Canvas canvas, Size size, Offset center) {
    final floorRect = Rect.fromLTWH(0, size.height * 0.56, size.width, size.height * 0.44);
    final floor = Paint()
      ..shader = const LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: [Color(0x00000000), Color(0x55304048), Color(0x88101820)])
          .createShader(floorRect);
    canvas.drawRect(floorRect, floor);
    // platform
    canvas.drawOval(Rect.fromCenter(center: Offset(center.dx, size.height * 0.79), width: 320 * cameraZoom, height: 58 * cameraZoom), Paint()..color = const Color(0x44000000));
    canvas.drawOval(Rect.fromCenter(center: Offset(center.dx, size.height * 0.775), width: 280 * cameraZoom, height: 44 * cameraZoom), Paint()..color = const Color(0xFF182228));
    canvas.drawOval(Rect.fromCenter(center: Offset(center.dx, size.height * 0.775), width: 280 * cameraZoom, height: 44 * cameraZoom), Paint()..style = PaintingStyle.stroke..strokeWidth = 1.2..color = brandColor.withValues(alpha: 0.35));
    // glow
    canvas.drawCircle(Offset(center.dx, size.height * 0.40), 180 * cameraZoom, Paint()..color = brandColor.withValues(alpha: 0.08));
    // side racks hint
    if (scene == 'racks') {
      final rackPaint = Paint()..color = const Color(0x22FFFFFF)..style = PaintingStyle.stroke..strokeWidth = 1;
      for (var i = 0; i < 4; i++) {
        final x = size.width * 0.12 + i * 34.0;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(x, size.height * 0.38, 18, 120), const Radius.circular(4)), rackPaint);
      }
      for (var i = 0; i < 4; i++) {
        final x = size.width * 0.78 - i * 34.0;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(x, size.height * 0.38, 18, 120), const Radius.circular(4)), rackPaint);
      }
    }
  }

  void _drawBottle(Canvas canvas, Offset center, Size size) {
    final scale = math.min(size.width, size.height) * 0.00235 * cameraZoom;
    final faces = _buildBottleFaces();
    final projected = <_ProjFace>[];
    final cosY = math.cos(rotY), sinY = math.sin(rotY);
    final cosX = math.cos(rotX), sinX = math.sin(rotX);
    for (final face in faces) {
      final pts = <Offset>[];
      double avgZ = 0;
      for (final p in face.verts) {
        var x = p.x * scale, y = p.y * scale, z = p.z * scale;
        // rotate Y
        final x1 = x * cosY - z * sinY;
        final z1 = x * sinY + z * cosY;
        x = x1; z = z1;
        // rotate X
        final y1 = y * cosX - z * sinX;
        final z2 = y * sinX + z * cosX;
        y = y1; z = z2;
        const persp = 900.0;
        final f = persp / (persp + z);
        pts.add(Offset(center.dx + x * f, center.dy + y * f));
        avgZ += z;
      }
      avgZ /= face.verts.length;
      projected.add(_ProjFace(pts, face.color, avgZ));
    }
    projected.sort((a, b) => a.z.compareTo(b.z));
    for (final f in projected) {
      final path = Path()..addPolygon(f.pts, true);
      canvas.drawPath(path, Paint()..color = f.color);
      canvas.drawPath(path, Paint()..color = const Color(0x28FFFFFF)..style = PaintingStyle.stroke..strokeWidth = 0.7);
    }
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
      old.rotY != rotY || old.rotX != rotX || old.baseId != baseId || old.finish != finish || old.cap != cap || old.dye != dye || old.fill != fill || old.scene != scene || old.cameraZoom != cameraZoom || old.brandColor != brandColor;
}
