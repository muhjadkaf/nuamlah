// ignore_for_file: avoid_web_libraries_in_flutter, deprecated_member_use
import 'dart:async';
import 'dart:convert';
import 'dart:html' as html;
import 'dart:ui_web' as ui_web;

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'scent_theater_controller.dart';
export 'scent_theater_controller.dart';

class _ChatEntry { _ChatEntry(this.user, this.text, this.at); final String user, text; final DateTime at; }

class ScentTheaterNative extends StatefulWidget {
  const ScentTheaterNative({super.key, this.controlPath = '/scent/console/v1/lokal/control', this.channel = 'live', this.brand = 'lokal', this.embedded = false, this.controller, this.enablePolling = true, this.theaterUrl = ''});
  final String controlPath; final String channel; final String brand; final bool embedded; final ScentTheaterController? controller; final bool enablePolling; final String theaterUrl;
  @override State<ScentTheaterNative> createState() => _ScentTheaterNativeState();
}

class _ScentTheaterNativeState extends State<ScentTheaterNative> {
  static int _seq = 0;
  late final String _viewType = 'namlah-theater-webgl-${_seq++}';
  late final html.IFrameElement _iframe;
  Timer? _poll; int _lastSeq = 0; String _status = 'Menunggu perintah';
  String _scene = 'boot', _processLabel = ''; int _processStage = 0;
  String _quoteQr = '', _quoteName = '', _quoteDetail = '', _quotePrice = '', _quoteUrl = '', _quoteFamily = '', _quoteImage = ''; bool _quoteFromOdoo = false;
  String _giftText = ''; String _engagement = ''; final List<_ChatEntry> _chats = [];

  Color get _brandColor => widget.brand == 'alkaff' ? const Color(0xFFD6B16A) : const Color(0xFF2E9E8E);

  @override
  void initState() {
    super.initState();
    final url = _buildUrl();
    _iframe = html.IFrameElement()
      ..src = url
      ..style.border = '0'
      ..style.width = '100%'
      ..style.height = '100%'
      ..allow = 'clipboard-write; fullscreen; autoplay';
    ui_web.platformViewRegistry.registerViewFactory(_viewType, (int viewId) => _iframe);
    widget.controller?.bind(_apply);
    _apply({'command':'status','payload':{'message':'Theater WebGL Three.js siap (produk Odoo real).'}});
    if (widget.enablePolling) _poll = Timer.periodic(const Duration(milliseconds: 1200), (_) => _fetchState());
  }

  String _buildUrl() {
    if (widget.theaterUrl.isNotEmpty) return widget.theaterUrl;
    final brand = Uri.encodeComponent(widget.brand);
    final channel = Uri.encodeComponent(widget.channel);
    return 'https://scent.lokal.or.id/?channel=$channel&brand=$brand&controls=0&embed=1&quality=high';
  }

  @override
  void dispose() { _poll?.cancel(); widget.controller?.unbind(_apply); super.dispose(); }

  Future<void> _fetchState() async {
    try {
      final base = (Uri.base.scheme == 'http' || Uri.base.scheme == 'https') ? Uri.base.origin : 'https://namlah.lokal.or.id';
      final uri = Uri.parse('$base${widget.controlPath}?channel=${Uri.encodeComponent(widget.channel)}&lastSeq=$_lastSeq');
      final resp = await Dio(BaseOptions(connectTimeout: const Duration(seconds: 5), receiveTimeout: const Duration(seconds: 5))).getUri<dynamic>(uri);
      final data = resp.data;
      if (data is! Map) return;
      final commands = (data['commands'] as List?) ?? [];
      for (final c in commands) {
        if (c is Map) _apply(Map<String, dynamic>.from(c));
      }
      final seq = data['lastSeq'];
      if (seq is num) _lastSeq = seq.toInt();
    } catch (_) {}
  }

  void _apply(Map<String, dynamic> c) {
    final cmd = '${c['command'] ?? ''}';
    final p = c['payload'] is Map ? Map<String, dynamic>.from(c['payload'] as Map) : <String, dynamic>{};
    // forward to iframe if it supports postMessage
    try { _iframe.contentWindow?.postMessage(jsonEncode({'type':'scent-command','command':cmd,'payload':p}), '*'); } catch (_) {}
    setState(() {
      switch (cmd) {
        case 'product':
          final prod = p['product'] is Map ? Map<String, dynamic>.from(p['product'] as Map) : p;
          _quoteName = '${prod['name'] ?? p['name'] ?? ''}';
          _quotePrice = prod['price'] != null ? 'Rp${_fmtPrice(prod['price'])}' : _quotePrice;
          _quoteQr = '${prod['qrUrl'] ?? p['qrUrl'] ?? _quoteQr}';
          _quoteUrl = '${prod['url'] ?? prod['orderUrl'] ?? p['url'] ?? _quoteUrl}';
          _quoteFamily = '${prod['family'] ?? p['family'] ?? _quoteFamily}';
          _quoteImage = '${prod['image128'] ?? prod['image'] ?? p['image128'] ?? _quoteImage}';
          _quoteFromOdoo = '${prod['source'] ?? ''}' == 'odoo' || p['odooId'] != null || prod['odooId'] != null;
          _quoteDetail = '${prod['description'] ?? p['description'] ?? _quoteDetail}';
          _status = 'Produk: $_quoteName';
          _scene = 'bottle';
          break;
        case 'scene': _scene = '${p['scene'] ?? p['name'] ?? _scene}'; _status = 'Scene $_scene'; break;
        case 'status': _status = '${p['message'] ?? p['status'] ?? _status}'; break;
        case 'gift': _giftText = '${p['username'] ?? ''} ${p['tier'] ?? p['gift'] ?? 'gift'}'; break;
        case 'chat': _chats.add(_ChatEntry('${p['username'] ?? 'guest'}', '${p['text'] ?? p['comment'] ?? ''}', DateTime.now())); if (_chats.length > 12) _chats.removeAt(0); break;
        case 'engagement': _engagement = '${p['text'] ?? p['title'] ?? ''}'; break;
        case 'processStage': _processStage = (p['stage'] as num?)?.toInt() ?? _processStage; _processLabel = '${p['label'] ?? _processLabel}'; _scene='process'; _status='Process $_processStage: $_processLabel'; break;
        case 'process': _scene='process'; _processStage = (p['stage'] as num?)?.toInt() ?? (_processStage==0?1:_processStage); _status='Proses parfum'; break;
        case 'pickBottle': _scene='scan'; _status='Ambil botol dari rak'; break;
        case 'openCap': _status='Tutup dibuka'; break;
        case 'closeCap': _status='Tutup dipasang'; break;
        case 'pour': _scene='mixing'; _status='Menuang parfum'; break;
        case 'mix': _scene='mixing'; _status='Mixing parfum'; break;
        case 'applySticker': _status='Stiker dipasang'; break;
        case 'setSceneProp': _status='Scene prop diperbarui'; break;
        case 'setBackground': _status='Background diperbarui'; break;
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
          final prod = p['product'] is Map ? Map<String, dynamic>.from(p['product'] as Map) : Map<String, dynamic>.from(p);
          _applyProduct(prod); _status='Produk custom dibuat'; break;
        case 'reset': _scene='boot'; _processStage=0; _processLabel=''; _quoteQr=''; _quoteName=''; _quoteDetail=''; _quotePrice=''; _quoteUrl=''; _quoteFamily=''; _quoteImage=''; _quoteFromOdoo=false; _chats.clear(); _status='Theater direset'; break;
        default: if (cmd.isNotEmpty) _status = cmd;
      }
    });
  }

  void _applyProduct(Map<String, dynamic> prod) {
    _quoteName = '${prod['name'] ?? ''}';
    _quotePrice = prod['price'] != null ? 'Rp${_fmtPrice(prod['price'])}' : _quotePrice;
    _quoteQr = '${prod['qrUrl'] ?? _quoteQr}';
    _quoteUrl = '${prod['url'] ?? prod['orderUrl'] ?? _quoteUrl}';
    _quoteFamily = '${prod['family'] ?? _quoteFamily}';
    _quoteImage = '${prod['image128'] ?? prod['image'] ?? _quoteImage}';
    _quoteFromOdoo = '${prod['source'] ?? ''}' == 'odoo' || prod['odooId'] != null;
    _quoteDetail = '${prod['description'] ?? _quoteDetail}';
    _status = 'Produk: $_quoteName';
    _scene = 'bottle';
  }

  String _fmtPrice(dynamic v) { final n = (v is num) ? v.toInt() : int.tryParse('$v') ?? 0; final s='$n'; final b=StringBuffer(); for(var i=0;i<s.length;i++){final r=s.length-i; b.write(s[i]); if(r>1&&r%3==1)b.write('.');} return b.toString(); }

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.of(context).size.width > 900;
    return ClipRRect(
      borderRadius: BorderRadius.circular(widget.embedded ? 12 : 0),
      child: Stack(children: [
        Positioned.fill(child: HtmlElementView(viewType: _viewType)),
        // premium overlay
        Positioned(top: 12, left: 12, child: _pill('LIVE THEATER 3D • WEBGL', icon: Icons.auto_awesome_rounded)),
        Positioned(top: 12, right: 12, child: _pill(_scene.toUpperCase())),
        if (_engagement.isNotEmpty) Positioned(top: 56, left: 12, right: wide?360:12, child: Center(child: _banner(_engagement))),
        if (_giftText.isNotEmpty) Positioned(top: 56, right: 12, child: _pill('🎁 $_giftText')),
        if (_chats.isNotEmpty) Positioned(left: 12, bottom: 12, width: wide?320:260, child: _chatPanel()),
        if (_quoteName.isNotEmpty || _quoteQr.isNotEmpty)
          Positioned(right: 12, bottom: 12, width: wide?300:250, child: _salesCard()),
        Positioned(left: 12, bottom: _chats.isNotEmpty ? 180 : 12, child: _pill(_status, maxW: 320)),
      ]),
    );
  }

  Widget _pill(String text, {IconData? icon, double maxW = 260}) => Container(
    constraints: BoxConstraints(maxWidth: maxW),
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
    decoration: BoxDecoration(color: Colors.black.withValues(alpha: 0.45), borderRadius: BorderRadius.circular(20), border: Border.all(color: _brandColor.withValues(alpha: 0.45))),
    child: Row(mainAxisSize: MainAxisSize.min, children: [if(icon!=null)...[Icon(icon,color:_brandColor,size:13),const SizedBox(width:6)], Flexible(child: Text(text, style: TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.w700, letterSpacing: 0.8), overflow: TextOverflow.ellipsis))]),
  );

  Widget _banner(String text) => Container(padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 9), decoration: BoxDecoration(gradient: LinearGradient(colors:[_brandColor.withValues(alpha:0.28), const Color(0xCC10242A)]), borderRadius: BorderRadius.circular(24), border: Border.all(color: _brandColor.withValues(alpha:0.65))), child: Text(text, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w700)));

  Widget _chatPanel() => Container(padding: const EdgeInsets.all(10), decoration: BoxDecoration(color: Colors.black.withValues(alpha:0.45), borderRadius: BorderRadius.circular(14), border: Border.all(color: Colors.white12)), child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
    Text('LIVE CHAT', style: TextStyle(color: _brandColor, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.1)),
    const SizedBox(height: 6),
    for (final c in _chats.reversed.take(4).toList().reversed)
      Padding(padding: const EdgeInsets.only(bottom: 3), child: RichText(maxLines: 1, overflow: TextOverflow.ellipsis, text: TextSpan(style: const TextStyle(fontSize: 11, color: Colors.white), children:[TextSpan(text:'${c.user} ', style: TextStyle(color:_brandColor,fontWeight:FontWeight.w800)), TextSpan(text:c.text, style: const TextStyle(color: Colors.white70))]))),
  ]));

  Widget _salesCard() => Container(padding: const EdgeInsets.all(12), decoration: BoxDecoration(gradient: const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors:[Color(0xF0182830), Color(0xF0101C22)]), borderRadius: BorderRadius.circular(18), border: Border.all(color: _brandColor.withValues(alpha:0.7)), boxShadow:[BoxShadow(color:_brandColor.withValues(alpha:0.12), blurRadius:24)]), child: Column(mainAxisSize: MainAxisSize.min, children:[
    Row(mainAxisAlignment: MainAxisAlignment.center, children:[Icon(Icons.qr_code_2_rounded,color:_brandColor,size:15), const SizedBox(width:6), Text('SCAN & ORDER', style: TextStyle(color:_brandColor,fontSize:10,fontWeight:FontWeight.w900,letterSpacing:1.4)), if(_quoteFromOdoo)...[const SizedBox(width:6), Container(padding: const EdgeInsets.symmetric(horizontal:5,vertical:2), decoration: BoxDecoration(color: const Color(0xFF1B5E20), borderRadius: BorderRadius.circular(8)), child: const Text('ODOO REAL', style: TextStyle(color:Colors.white,fontSize:7,fontWeight:FontWeight.w800)))]]),
    const SizedBox(height:8),
    if(_quoteQr.isNotEmpty) ClipRRect(borderRadius: BorderRadius.circular(10), child: Container(color: Colors.white, padding: const EdgeInsets.all(6), child: Image.network(_quoteQr, width: 150, height: 150, fit: BoxFit.contain, errorBuilder: (_,__,___)=>const SizedBox(width:150,height:150,child:Icon(Icons.qr_code_2,color:Colors.black26))))),
    const SizedBox(height:8),
    Text(_quoteName, style: const TextStyle(color:Colors.white,fontWeight:FontWeight.w800,fontSize:13), textAlign: TextAlign.center, maxLines:2, overflow: TextOverflow.ellipsis),
    if(_quoteFamily.isNotEmpty) Text(_quoteFamily.toUpperCase(), style: TextStyle(color:_brandColor.withValues(alpha:0.8),fontSize:8,fontWeight:FontWeight.w700,letterSpacing:1), textAlign: TextAlign.center),
    if(_quoteDetail.isNotEmpty) Padding(padding: const EdgeInsets.only(top:2), child: Text(_quoteDetail, style: const TextStyle(color:Colors.white60,fontSize:9), textAlign: TextAlign.center, maxLines:2, overflow: TextOverflow.ellipsis)),
    if(_quotePrice.isNotEmpty) Container(margin: const EdgeInsets.only(top:6), padding: const EdgeInsets.symmetric(horizontal:12,vertical:5), decoration: BoxDecoration(color:_brandColor.withValues(alpha:0.15), borderRadius: BorderRadius.circular(16)), child: Text(_quotePrice, style: TextStyle(color:_brandColor,fontSize:20,fontWeight:FontWeight.w900))),
    if(_quoteName.isNotEmpty) ...[const SizedBox(height:8), Container(width: double.infinity, padding: const EdgeInsets.symmetric(vertical:8), decoration: BoxDecoration(gradient: LinearGradient(colors:[_brandColor,_brandColor.withValues(alpha:0.75)]), borderRadius: BorderRadius.circular(10)), child: const Text('BELI SEKARANG', textAlign: TextAlign.center, style: TextStyle(color:Colors.black,fontSize:11,fontWeight:FontWeight.w900,letterSpacing:1.2)))],
  ]));
}
