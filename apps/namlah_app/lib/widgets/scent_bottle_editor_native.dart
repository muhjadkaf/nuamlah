import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../scent_console/api.dart';
import '../theme.dart';

class BottleBase {
  final String id, name, silhouette, finish, capFinish;
  final String? defaultDye;
  const BottleBase(this.id, this.name, this.silhouette, this.finish, this.capFinish, [this.defaultDye]);
}

const bottleBases = <BottleBase>[
  BottleBase('diamond', 'Diamond Slim', 'diamond', 'clear', 'black'),
  BottleBase('squircleClear', 'Kotak Lembut Bening', 'squircle', 'clear', 'black'),
  BottleBase('tallCylinder', 'Silinder Panjang', 'cylinder', 'clear', 'silver'),
  BottleBase('cylinderClear', 'Silinder Bening', 'cylinder', 'clear', 'black'),
  BottleBase('cylinderMatte', 'Silinder Matte', 'cylinder', 'matte', 'black'),
  BottleBase('squircleMatte', 'Kotak Lembut Matte', 'squircle', 'matte', 'silver'),
  BottleBase('bevelRect', 'Persegi Bevel', 'bevelRect', 'clear', 'silverRing'),
  BottleBase('frameSquare', 'Frame Kotak', 'frameSquare', 'clear', 'blackRim'),
  BottleBase('frameTall', 'Frame Tinggi', 'frameTall', 'clear', 'blackRim'),
  BottleBase('facetedTall', 'Facet Hitam', 'facetedTall', 'matte', 'blackRim', 'smoky'),
];

const dyePresets = <String, (String, Color)>{
  'bening': ('Bening Kristal', Color(0xFFA9DBE4)),
  'amber': ('Amber Hangat', Color(0xFFC8792E)),
  'rose': ('Rose Pink', Color(0xFFD9647F)),
  'emerald': ('Emerald Hijau', Color(0xFF2F9E74)),
  'azure': ('Azure Biru', Color(0xFF2F8FC0)),
  'violet': ('Violet Ungu', Color(0xFF8B5FC7)),
  'gold': ('Emas Cair', Color(0xFFD8A848)),
  'kopi': ('Kopi Tua', Color(0xFF6B4328)),
  'smoky': ('Smoky Grey', Color(0xFF4B5A62)),
  'pearl': ('Pearl Glow', Color(0xFFE5D7C3)),
  'custom': ('Custom', Color(0xFFA9DBE4)),
};

const capLabels = {
  'black': 'Hitam',
  'silver': 'Silver',
  'silverRing': 'Silver + cincin',
  'blackRim': 'Hitam tekstur + rim',
};
const capTypes = {
  'screw': 'Ulir', 'crown': 'Mahkota', 'cork': 'Gabus', 'pump': 'Pompa',
  'dropper': 'Pipet', 'magnetic': 'Magnet', 'ball': 'Bola', 'flip': 'Flip-top',
};
const finishVariants = {
  'standard': 'Standard', 'transparentMatte': 'Transparent Matte',
  'coloredMatte': 'Colored Matte', 'coloredShiny': 'Colored Shiny',
};

class ScentBottleEditorNative extends StatefulWidget {
  const ScentBottleEditorNative({super.key, required this.api, required this.target, required this.channel});
  final ScentConsoleApi api;
  final String target;
  final String channel;
  @override
  State<ScentBottleEditorNative> createState() => _ScentBottleEditorNativeState();
}

class _ScentBottleEditorNativeState extends State<ScentBottleEditorNative> {
  String _baseId = bottleBases.first.id;
  String _finish = 'clear';
  String _finishVariant = 'standard';
  String _cap = 'black';
  String _capType = 'screw';
  String _dye = 'bening';
  Color _customColor = const Color(0xFFA9DBE4);
  double _fill = 70;
  double _capOpen = 0;
  double _roughness = 0.06;
  double _transmission = 0.94;
  double _thickness = 0.45;
  double _clearcoat = 1.0;
  double _opacity = 1.0;
  double _envMapIntensity = 1.4;
  double _rotX = 0, _rotY = 0, _rotZ = 0;
  String _rotationMode = 'vertical';
  bool _wireframe = false;
  bool _showCap = true, _showLiquid = true, _showLabel = true, _showFoot = true, _showRuler = true;
  final _name = TextEditingController(text: 'Parfum Baru');
  final _desc = TextEditingController();
  final _top = TextEditingController();
  final _heart = TextEditingController();
  final _baseNote = TextEditingController();
  final _volume = TextEditingController(text: '30');
  final _width = TextEditingController(text: '4.0');
  final _height = TextEditingController(text: '8.0');
  final _depth = TextEditingController(text: '3.0');
  final _price = TextEditingController(text: '150000');
  final _sku = TextEditingController();
  final _customHex = TextEditingController(text: '#A9DBE4');
  String _status = 'Siap. Semua konfigurasi botol/tutup/isi parfum disimpan ke produk.';
  bool _busy = false;
  Map<String, dynamic>? _productCard;

  BottleBase get _base => bottleBases.firstWhere((b) => b.id == _baseId, orElse: () => bottleBases.first);
  Color get _liquidColor => _dye == 'custom' ? _customColor : (dyePresets[_dye]?.$2 ?? const Color(0xFFA9DBE4));

  @override
  void dispose() {
    for (final c in [_name,_desc,_top,_heart,_baseNote,_volume,_width,_height,_depth,_price,_sku,_customHex]) { c.dispose(); }
    super.dispose();
  }

  String _hex(Color c) => '#${c.value.toRadixString(16).padLeft(8,'0').substring(2).toUpperCase()}';
  String _fmt(int n) { final s='$n'; final b=StringBuffer(); for (var i=0;i<s.length;i++){ final r=s.length-i; b.write(s[i]); if(r>1&&r%3==1)b.write('.'); } return b.toString(); }

  void _applyRotationMode(String mode) {
    setState(() {
      _rotationMode = mode;
      if (mode == 'vertical') { _rotX=0; _rotY=0; _rotZ=0; }
      else if (mode == 'horizontal') { _rotX=0; _rotY=0; _rotZ=90; }
      else if (mode == '90') { _rotX=0; _rotY=90; _rotZ=0; }
      else if (mode == '180') { _rotX=0; _rotY=180; _rotZ=0; }
    });
  }

  void _applyFinishVariant(String v) {
    setState(() {
      _finishVariant = v;
      if (v == 'transparentMatte') { _finish='matte'; _roughness=0.72; _transmission=0.32; _opacity=0.96; }
      else if (v == 'coloredMatte') { _finish='matte'; _roughness=0.82; _transmission=0.15; _opacity=0.95; }
      else if (v == 'coloredShiny') { _finish='clear'; _roughness=0.06; _transmission=0.94; _opacity=1; }
      else { _roughness = _finish=='matte'?0.65:0.06; _transmission=_finish=='matte'?0.2:0.94; _opacity=1; }
    });
  }

  Map<String, dynamic> _payload() {
    final b = _base;
    final volume = int.tryParse(_volume.text) ?? 30;
    final price = int.tryParse(_price.text.replaceAll(RegExp(r'[^0-9]'), '')) ?? 0;
    final code = _sku.text.trim().isEmpty
        ? 'LKL-${b.id.toUpperCase()}-${volume}ML-${DateTime.now().millisecondsSinceEpoch.toRadixString(36).toUpperCase()}'
        : _sku.text.trim();
    final notes = {
      'top': _top.text.trim().isEmpty ? <String>[] : [_top.text.trim()],
      'heart': _heart.text.trim().isEmpty ? <String>[] : [_heart.text.trim()],
      'base': _baseNote.text.trim().isEmpty ? <String>[] : [_baseNote.text.trim()],
    };
    final bottleCfg = {
      'baseId': b.id, 'baseName': b.name, 'silhouette': b.silhouette,
      'finish': _finish, 'finishVariant': _finishVariant,
      'capFinish': _cap, 'capType': _capType, 'capOpen': _capOpen,
      'dye': _dye, 'dyeName': dyePresets[_dye]?.$1 ?? _dye, 'liquidColor': _hex(_liquidColor),
      'fillRatio': (_fill / 100).clamp(0.0, 1.0),
      'volumeMl': volume,
      'widthCm': double.tryParse(_width.text) ?? 4,
      'heightCm': double.tryParse(_height.text) ?? 8,
      'depthCm': double.tryParse(_depth.text) ?? 3,
      'material': {'roughness': _roughness, 'transmission': _transmission, 'thickness': _thickness, 'clearcoat': _clearcoat, 'opacity': _opacity, 'envMapIntensity': _envMapIntensity},
      'rotation': {'mode': _rotationMode, 'x': _rotX, 'y': _rotY, 'z': _rotZ},
      'visibility': {'cap': _showCap, 'liquid': _showLiquid, 'label': _showLabel, 'foot': _showFoot, 'ruler': _showRuler, 'wireframe': _wireframe},
    };
    final desc = [
      _desc.text.trim(),
      'Botol: ${b.name} (${_finish == 'matte' ? 'Matte' : 'Bening'}, varian $_finishVariant)',
      'Tutup: ${capLabels[_cap] ?? _cap} (${capTypes[_capType] ?? _capType}), buka ${(_capOpen*100).round()}%',
      'Isi parfum: ${dyePresets[_dye]?.$1 ?? _dye} ${_hex(_liquidColor)}, fill ${_fill.round()}%',
      'Ukuran: $volume ml • ${_width.text}×${_height.text}×${_depth.text} cm',
      if (_top.text.trim().isNotEmpty || _heart.text.trim().isNotEmpty || _baseNote.text.trim().isNotEmpty)
        'Notes: Top ${_top.text.trim().isEmpty ? '-' : _top.text.trim()}; Heart ${_heart.text.trim().isEmpty ? '-' : _heart.text.trim()}; Base ${_baseNote.text.trim().isEmpty ? '-' : _baseNote.text.trim()}',
      'BOTTLE_CONFIG_JSON:${jsonEncode(bottleCfg)}',
    ].where((s) => s.isNotEmpty).join('\n');
    return {
      'name': _name.text.trim().isEmpty ? 'Parfum Baru' : _name.text.trim(),
      'price': price, 'code': code, 'description': desc, 'notes': notes,
      'variant': '$volume ml', 'family': b.name, 'bottle': bottleCfg,
    };
  }

  Future<void> _applyLive() async {
    final p = _payload();
    setState(() { _busy = true; _status = 'Mengirim produk ke LIVE...'; });
    try {
      await widget.api.sendControl(target: widget.target, channel: widget.channel, command: 'product', payload: {
        'product': {...p, 'url': _productCard?['url'], 'qrUrl': _productCard?['qrUrl']}, 'username': 'editor'
      });
      setState(() { _status = 'Produk diterapkan ke LIVE. Semua konfigurasi botol/tutup/isi parfum tersimpan di payload produk.'; _productCard = {...p, 'qrStatus': 'Diterapkan ke LIVE'}; });
    } catch (e) { setState(() => _status = 'Gagal kirim LIVE: $e'); }
    finally { if (mounted) setState(() => _busy = false); }
  }

  Future<void> _createQuote() async {
    final p = _payload();
    setState(() { _busy = true; _status = 'Membuat Quote + QR...'; });
    try {
      final body = {
        'channel': widget.channel, 'brand': widget.target, 'source': 'namlah-bottle-editor',
        'name': p['name'], 'variant': p['variant'], 'family': p['family'], 'notes': p['notes'],
        'price': p['price'], 'cta': p['code'], 'description': p['description'], 'bottle': p['bottle'],
      };
      final res = await widget.api.createQuote(target: widget.target, body: body);
      final quote = (res['quote'] is Map) ? Map<String, dynamic>.from(res['quote']) : res;
      final url = quote['url']?.toString() ?? '';
      final fullUrl = url.isEmpty ? '' : (url.startsWith('http') ? url : 'https://scent.lokal.or.id$url');
      final qrUrl = fullUrl.isEmpty ? '' : 'https://api.qrserver.com/v1/create-qr-code/?size=220x220&margin=10&data=${Uri.encodeComponent(fullUrl)}';
      await widget.api.sendControl(target: widget.target, channel: widget.channel, command: 'product', payload: {'product': {...p, 'url': fullUrl, 'qrUrl': qrUrl}, 'username': 'editor'});
      setState(() { _productCard = {...p, 'url': fullUrl, 'qrUrl': qrUrl, 'qrStatus': 'QR Quote siap • tampil di LIVE'}; _status = 'Quote dibuat & dikirim ke LIVE: $fullUrl'; });
    } catch (e) { setState(() => _status = 'Gagal membuat quote: $e'); }
    finally { if (mounted) setState(() => _busy = false); }
  }

  Future<void> _createNamlahQr() async {
    final p = _payload();
    setState(() { _busy = true; _status = 'Membuat QR Namlah...'; });
    try {
      final dio = Dio(BaseOptions(baseUrl: '', connectTimeout: const Duration(seconds: 10)));
      final resp = await dio.post('/api/qr', data: {
        'name': '${p['name']} • ${p['variant']}',
        'kind': 'custom', 'status': 'active',
        'title': p['name'], 'body': '${p['description']}\nHarga: Rp${p['price']}',
        'ctaLabel': 'Lihat produk', 'ctaUrl': 'https://scent.lokal.or.id/',
      });
      final data = resp.data is Map ? Map<String, dynamic>.from(resp.data) : <String, dynamic>{};
      final item = data['item'] is Map ? Map<String, dynamic>.from(data['item']) : data;
      final url = item['url']?.toString() ?? (item['code'] != null ? 'https://namlah.lokal.or.id/q/${item['code']}' : '');
      final qrUrl = url.isEmpty ? '' : 'https://api.qrserver.com/v1/create-qr-code/?size=220x220&margin=10&data=${Uri.encodeComponent(url)}';
      await widget.api.sendControl(target: widget.target, channel: widget.channel, command: 'product', payload: {'product': {...p, 'url': url, 'qrUrl': qrUrl}, 'username': 'editor'});
      setState(() { _productCard = {...p, 'url': url, 'qrUrl': qrUrl, 'qrStatus': 'QR Namlah aktif • tampil di LIVE'}; _status = 'QR Namlah dibuat & dikirim ke LIVE: $url'; });
    } catch (e) { setState(() => _status = 'QR Namlah gagal: $e. Gunakan Quote + QR lokal.'); }
    finally { if (mounted) setState(() => _busy = false); }
  }

  void _exportConfig() {
    final json = const JsonEncoder.withIndent('  ').convert(_payload());
    Clipboard.setData(ClipboardData(text: json));
    setState(() => _status = 'Konfigurasi produk+botol disalin ke clipboard (JSON).');
  }

  Future<void> _importConfig() async {
    final ctrl = TextEditingController();
    final ok = await showDialog<bool>(context: context, builder: (ctx) => AlertDialog(
      title: const Text('Import konfigurasi JSON'),
      content: TextField(controller: ctrl, maxLines: 10, decoration: const InputDecoration(hintText: 'Tempel JSON produk/bottle config')),
      actions: [TextButton(onPressed: ()=>Navigator.pop(ctx,false), child: const Text('Batal')), FilledButton(onPressed: ()=>Navigator.pop(ctx,true), child: const Text('Import'))],
    ));
    if (ok != true) return;
    try {
      final raw = jsonDecode(ctrl.text);
      if (raw is! Map) throw Exception('JSON harus object');
      final map = Map<String, dynamic>.from(raw);
      final bottle = map['bottle'] is Map ? Map<String, dynamic>.from(map['bottle']) : map;
      setState(() {
        _name.text = '${map['name'] ?? _name.text}';
        _desc.text = '${map['description'] ?? _desc.text}'.split('BOTTLE_CONFIG_JSON:').first.trim();
        _price.text = '${map['price'] ?? _price.text}';
        _sku.text = '${map['code'] ?? _sku.text}';
        _baseId = '${bottle['baseId'] ?? _baseId}';
        _finish = '${bottle['finish'] ?? _finish}';
        _finishVariant = '${bottle['finishVariant'] ?? _finishVariant}';
        _cap = '${bottle['capFinish'] ?? _cap}';
        _capType = '${bottle['capType'] ?? _capType}';
        _capOpen = (bottle['capOpen'] is num) ? (bottle['capOpen'] as num).toDouble().clamp(0,1) : _capOpen;
        _dye = '${bottle['dye'] ?? _dye}';
        _fill = ((bottle['fillRatio'] is num ? (bottle['fillRatio'] as num).toDouble() : _fill/100) * 100).clamp(0,100);
        _volume.text = '${bottle['volumeMl'] ?? _volume.text}';
        _width.text = '${bottle['widthCm'] ?? _width.text}';
        _height.text = '${bottle['heightCm'] ?? _height.text}';
        _depth.text = '${bottle['depthCm'] ?? _depth.text}';
        final mat = bottle['material'] is Map ? Map<String,dynamic>.from(bottle['material']) : <String,dynamic>{};
        _roughness = (mat['roughness'] as num?)?.toDouble() ?? _roughness;
        _transmission = (mat['transmission'] as num?)?.toDouble() ?? _transmission;
        _thickness = (mat['thickness'] as num?)?.toDouble() ?? _thickness;
        _clearcoat = (mat['clearcoat'] as num?)?.toDouble() ?? _clearcoat;
        _opacity = (mat['opacity'] as num?)?.toDouble() ?? _opacity;
        _envMapIntensity = (mat['envMapIntensity'] as num?)?.toDouble() ?? _envMapIntensity;
        final rot = bottle['rotation'] is Map ? Map<String,dynamic>.from(bottle['rotation']) : <String,dynamic>{};
        _rotationMode = '${rot['mode'] ?? _rotationMode}';
        _rotX = (rot['x'] as num?)?.toDouble() ?? _rotX;
        _rotY = (rot['y'] as num?)?.toDouble() ?? _rotY;
        _rotZ = (rot['z'] as num?)?.toDouble() ?? _rotZ;
        final vis = bottle['visibility'] is Map ? Map<String,dynamic>.from(bottle['visibility']) : <String,dynamic>{};
        _showCap = vis['cap'] as bool? ?? _showCap;
        _showLiquid = vis['liquid'] as bool? ?? _showLiquid;
        _showLabel = vis['label'] as bool? ?? _showLabel;
        _showFoot = vis['foot'] as bool? ?? _showFoot;
        _showRuler = vis['ruler'] as bool? ?? _showRuler;
        _wireframe = vis['wireframe'] as bool? ?? _wireframe;
        final hex = '${bottle['liquidColor'] ?? ''}';
        if (hex.startsWith('#') && hex.length >= 7) {
          _customHex.text = hex.toUpperCase();
          final v = int.tryParse(hex.substring(1,7), radix: 16);
          if (v != null) _customColor = Color(0xFF000000 | v);
        }
        _status = 'Konfigurasi diimpor. Semua field botol/tutup/isi parfum diperbarui.';
      });
    } catch (e) {
      setState(() => _status = 'Import gagal: $e');
    }
  }


  @override
  Widget build(BuildContext context) {
    final b = _base;
    final dye = _liquidColor;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(16), border: Border.all(color: kLine)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(children: [
          const Expanded(child: Text('EDITOR BOTOL & QR (NATIVE, PARITAS THEATER)', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 1.2))),
          IconButton(onPressed: _busy?null:_exportConfig, tooltip: 'Export JSON', icon: const Icon(Icons.copy_all_rounded, size: 18)),
          IconButton(onPressed: _busy?null:_importConfig, tooltip: 'Import JSON', icon: const Icon(Icons.file_open_outlined, size: 18)),
        ]),
        const Text('Semua konfigurasi botol, tutup, dan isi parfum disimpan ke produk/Odoo payload.', style: TextStyle(color: kMuted, fontSize: 11)),
        const SizedBox(height: 12),
        LayoutBuilder(builder: (ctx, c) {
          final wide = c.maxWidth > 900;
          final preview = _preview(b, dye);
          final form = _form();
          return wide
              ? Row(crossAxisAlignment: CrossAxisAlignment.start, children: [SizedBox(width: 300, child: preview), const SizedBox(width: 16), Expanded(child: form)])
              : Column(children: [preview, const SizedBox(height: 12), form]);
        }),
        const SizedBox(height: 10),
        Wrap(spacing: 8, runSpacing: 8, children: [
          FilledButton.icon(onPressed: _busy ? null : _applyLive, icon: const Icon(Icons.live_tv, size: 18), label: const Text('Terapkan ke LIVE')),
          OutlinedButton.icon(onPressed: _busy ? null : _createQuote, icon: const Icon(Icons.qr_code_2, size: 18), label: const Text('Buat Quote + QR')),
          OutlinedButton.icon(onPressed: _busy ? null : _createNamlahQr, icon: const Icon(Icons.verified_outlined, size: 18), label: const Text('Buat QR Namlah')),
        ]),
        const SizedBox(height: 8),
        Text(_status, style: const TextStyle(color: kMuted, fontSize: 11)),
        if (_productCard != null) ...[const SizedBox(height: 12), _productCardWidget(_productCard!)],
      ]),
    );
  }

  Widget _preview(BottleBase b, Color liquid) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(14)),
      child: Column(children: [
        SizedBox(height: 300, child: CustomPaint(
          painter: _BottlePainter(base: b, finish: _finish, cap: _cap, liquid: liquid, fill: _fill/100, capOpen: _capOpen, roughness: _roughness, transmission: _transmission, opacity: _opacity, wireframe: _wireframe, showCap: _showCap, showLiquid: _showLiquid, showLabel: _showLabel, showFoot: _showFoot, showRuler: _showRuler, rotY: _rotY, rotZ: _rotZ),
          size: const Size(260, 300),
        )),
        const SizedBox(height: 8),
        Text('${b.name} • ${_finish == 'matte' ? 'Matte' : 'Bening'} • ${capLabels[_cap]}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600), textAlign: TextAlign.center),
        Text('${_volume.text} ml • ${_width.text}×${_height.text}×${_depth.text} cm • fill ${_fill.round()}%', style: const TextStyle(color: kMuted, fontSize: 11)),
        Text('Cap ${capTypes[_capType]} ${( _capOpen*100).round()}% • rot ${_rotationMode}', style: const TextStyle(color: kMuted, fontSize: 10)),
      ]),
    );
  }

  InputDecoration _dec(String label) => InputDecoration(labelText: label, isDense: true, border: const OutlineInputBorder());
  Widget _slider(String label, double value, double min, double max, int divisions, ValueChanged<double> onChanged, {String? display}) {
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Row(children: [Expanded(child: Text(label, style: const TextStyle(fontSize: 11, color: kMuted))), Text(display ?? value.toStringAsFixed(2), style: const TextStyle(fontSize: 11))]),
      Slider(value: value.clamp(min,max), min: min, max: max, divisions: divisions, onChanged: onChanged),
    ]);
  }

  Widget _section(String title, List<Widget> children) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(color: kSurface3.withValues(alpha: 0.35), borderRadius: BorderRadius.circular(12), border: Border.all(color: kLine.withValues(alpha: 0.5))),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(title, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, letterSpacing: 0.8)), const SizedBox(height: 8), ...children]),
    );
  }

  Widget _form() {
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      _section('MODEL & FINISHING', [
        DropdownButtonFormField<String>(value: _baseId, decoration: _dec('Model botol'), items: [for (final b in bottleBases) DropdownMenuItem(value: b.id, child: Text(b.name))], onChanged: (v) { if (v==null) return; final b = bottleBases.firstWhere((x)=>x.id==v); setState(() { _baseId=v; _finish=b.finish; _cap=b.capFinish; if (b.defaultDye!=null) _dye=b.defaultDye!; _applyFinishVariant(_finishVariant); }); }),
        const SizedBox(height: 8),
        Row(children: [
          Expanded(child: DropdownButtonFormField<String>(value: _finish, decoration: _dec('Finishing'), items: const [DropdownMenuItem(value:'clear',child:Text('Bening')), DropdownMenuItem(value:'matte',child:Text('Matte'))], onChanged: (v)=>setState((){ _finish=v??'clear'; _applyFinishVariant(_finishVariant); }))),
          const SizedBox(width: 8),
          Expanded(child: DropdownButtonFormField<String>(value: _finishVariant, decoration: _dec('Finish variant'), items: [for (final e in finishVariants.entries) DropdownMenuItem(value:e.key,child:Text(e.value))], onChanged: (v)=>_applyFinishVariant(v??'standard'))),
        ]),
      ]),
      _section('TUTUP & ISI PARFUM', [
        Row(children: [
          Expanded(child: DropdownButtonFormField<String>(value: _cap, decoration: _dec('Tutup'), items: [for (final e in capLabels.entries) DropdownMenuItem(value:e.key,child:Text(e.value))], onChanged: (v)=>setState(()=>_cap=v??'black'))),
          const SizedBox(width: 8),
          Expanded(child: DropdownButtonFormField<String>(value: _capType, decoration: _dec('Tipe tutup'), items: [for (final e in capTypes.entries) DropdownMenuItem(value:e.key,child:Text(e.value))], onChanged: (v)=>setState(()=>_capType=v??'screw'))),
        ]),
        _slider('Cap open', _capOpen, 0, 1, 20, (v)=>setState(()=>_capOpen=v), display: '${(_capOpen*100).round()}%'),
        Row(children: [
          Expanded(child: DropdownButtonFormField<String>(value: _dye, decoration: _dec('Pewarna/isi'), items: [for (final e in dyePresets.entries) DropdownMenuItem(value:e.key,child:Text(e.value.$1))], onChanged: (v)=>setState(()=>_dye=v??'bening'))),
          const SizedBox(width: 8),
          Expanded(child: TextField(controller: _customHex, decoration: _dec('Custom hex'), onChanged: (v){ final t=v.trim(); if(RegExp(r'^#?[0-9a-fA-F]{6}$').hasMatch(t)){ final n=t.startsWith('#')?t.substring(1):t; final val=int.tryParse(n, radix:16); if(val!=null) setState((){ _customColor=Color(0xFF000000|val); _dye='custom'; _customHex.text='#${n.toUpperCase()}'; }); }})),
        ]),
        _slider('Fill level', _fill, 0, 100, 20, (v)=>setState(()=>_fill=v), display: '${_fill.round()}%'),
      ]),
      _section('MATERIAL & TAMPILAN', [
        _slider('Roughness', _roughness, 0, 1, 20, (v)=>setState(()=>_roughness=v)),
        _slider('Transmission', _transmission, 0, 1, 20, (v)=>setState(()=>_transmission=v)),
        _slider('Thickness', _thickness, 0, 2, 40, (v)=>setState(()=>_thickness=v)),
        _slider('Clearcoat', _clearcoat, 0, 1, 20, (v)=>setState(()=>_clearcoat=v)),
        _slider('Opacity', _opacity, 0.1, 1, 18, (v)=>setState(()=>_opacity=v)),
        _slider('Env intensity', _envMapIntensity, 0, 3, 30, (v)=>setState(()=>_envMapIntensity=v)),
        Wrap(spacing: 8, runSpacing: 0, children: [
          FilterChip(label: const Text('Cap'), selected: _showCap, onSelected: (v)=>setState(()=>_showCap=v)),
          FilterChip(label: const Text('Liquid'), selected: _showLiquid, onSelected: (v)=>setState(()=>_showLiquid=v)),
          FilterChip(label: const Text('Label'), selected: _showLabel, onSelected: (v)=>setState(()=>_showLabel=v)),
          FilterChip(label: const Text('Foot'), selected: _showFoot, onSelected: (v)=>setState(()=>_showFoot=v)),
          FilterChip(label: const Text('Ruler'), selected: _showRuler, onSelected: (v)=>setState(()=>_showRuler=v)),
          FilterChip(label: const Text('Wireframe'), selected: _wireframe, onSelected: (v)=>setState(()=>_wireframe=v)),
        ]),
      ]),
      _section('ROTASI', [
        DropdownButtonFormField<String>(value: _rotationMode, decoration: _dec('Mode rotasi'), items: const [
          DropdownMenuItem(value:'vertical',child:Text('Vertical')),
          DropdownMenuItem(value:'horizontal',child:Text('Horizontal')),
          DropdownMenuItem(value:'90',child:Text('90°')),
          DropdownMenuItem(value:'180',child:Text('180°')),
          DropdownMenuItem(value:'freehand',child:Text('Freehand')),
        ], onChanged: (v)=>_applyRotationMode(v??'vertical')),
        _slider('Rot X', _rotX, -180, 180, 72, (v)=>setState((){ _rotX=v; _rotationMode='freehand'; }), display: '${_rotX.round()}°'),
        _slider('Rot Y', _rotY, -180, 180, 72, (v)=>setState((){ _rotY=v; _rotationMode='freehand'; }), display: '${_rotY.round()}°'),
        _slider('Rot Z', _rotZ, -180, 180, 72, (v)=>setState((){ _rotZ=v; _rotationMode='freehand'; }), display: '${_rotZ.round()}°'),
      ]),
      _section('DETAIL PARFUM / PRODUK', [
        TextField(controller: _name, decoration: _dec('Nama parfum')),
        const SizedBox(height: 8),
        TextField(controller: _desc, decoration: _dec('Deskripsi parfum'), maxLines: 2),
        const SizedBox(height: 8),
        Row(children: [Expanded(child: TextField(controller: _top, decoration: _dec('Top'))), const SizedBox(width:8), Expanded(child: TextField(controller: _heart, decoration: _dec('Heart'))), const SizedBox(width:8), Expanded(child: TextField(controller: _baseNote, decoration: _dec('Base')))]),
        const SizedBox(height: 8),
        Row(children: [Expanded(child: TextField(controller: _volume, decoration: _dec('Volume ml'), keyboardType: TextInputType.number)), const SizedBox(width:8), Expanded(child: TextField(controller: _width, decoration: _dec('Lebar cm'), keyboardType: TextInputType.number)), const SizedBox(width:8), Expanded(child: TextField(controller: _height, decoration: _dec('Tinggi cm'), keyboardType: TextInputType.number)), const SizedBox(width:8), Expanded(child: TextField(controller: _depth, decoration: _dec('Dalam cm'), keyboardType: TextInputType.number))]),
        const SizedBox(height: 8),
        Row(children: [Expanded(child: TextField(controller: _price, decoration: _dec('Harga manual (Rp)'), keyboardType: TextInputType.number)), const SizedBox(width:8), Expanded(child: TextField(controller: _sku, decoration: _dec('SKU/kode (opsional)')))]),
      ]),
    ]);
  }


  Widget _productCardWidget(Map<String, dynamic> p) {
    final bottle = p['bottle'] is Map ? Map<String, dynamic>.from(p['bottle']) : <String, dynamic>{};
    final qrUrl = p['qrUrl']?.toString() ?? '';
    final url = p['url']?.toString() ?? '';
    final price = p['price'] is num ? (p['price'] as num).toInt() : int.tryParse('${p['price']}') ?? 0;
    final mat = bottle['material'] is Map ? Map<String,dynamic>.from(bottle['material']) : <String,dynamic>{};
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0x44D6B16A))),
      child: Wrap(spacing: 16, runSpacing: 12, crossAxisAlignment: WrapCrossAlignment.start, children: [
        ConstrainedBox(constraints: const BoxConstraints(maxWidth: 460), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('${p['name']}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          Text('${p['description'] ?? ''}'.split('BOTTLE_CONFIG_JSON:').first.trim(), style: const TextStyle(color: kMuted, fontSize: 12)),
          const SizedBox(height: 8),
          Text('Botol: ${bottle['baseName'] ?? ''} • ${bottle['finish'] ?? ''} • ${bottle['finishVariant'] ?? ''}', style: const TextStyle(fontSize: 12)),
          Text('Tutup: ${bottle['capFinish'] ?? ''} • ${bottle['capType'] ?? ''} • open ${(((bottle['capOpen'] as num?)?.toDouble() ?? 0)*100).round()}%', style: const TextStyle(fontSize: 12)),
          Text('Isi parfum: ${bottle['dyeName'] ?? bottle['dye'] ?? ''} ${bottle['liquidColor'] ?? ''} • fill ${(((bottle['fillRatio'] as num?)?.toDouble() ?? 0)*100).round()}%', style: const TextStyle(fontSize: 12)),
          Text('Ukuran: ${bottle['volumeMl'] ?? ''} ml • ${bottle['widthCm'] ?? ''}×${bottle['heightCm'] ?? ''}×${bottle['depthCm'] ?? ''} cm', style: const TextStyle(fontSize: 12)),
          Text('Material: r=${mat['roughness'] ?? '-'} t=${mat['transmission'] ?? '-'} th=${mat['thickness'] ?? '-'}', style: const TextStyle(color: kMuted, fontSize: 11)),
          const SizedBox(height: 6),
          Text('Rp${_fmt(price)}', style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: Color(0xFFD6B16A))),
          Text('${p['qrStatus'] ?? ''}', style: const TextStyle(color: kMuted, fontSize: 11)),
          if (url.isNotEmpty) SelectableText(url, style: const TextStyle(color: kGreen, fontSize: 11)),
        ])),
        if (qrUrl.isNotEmpty) Column(children: [ClipRRect(borderRadius: BorderRadius.circular(12), child: Image.network(qrUrl, width: 180, height: 180, fit: BoxFit.cover)), const SizedBox(height: 4), const Text('Screenshot untuk pesan', style: TextStyle(color: kMuted, fontSize: 10))]),
      ]),
    );
  }
}

class _BottlePainter extends CustomPainter {
  _BottlePainter({required this.base, required this.finish, required this.cap, required this.liquid, required this.fill, required this.capOpen, required this.roughness, required this.transmission, required this.opacity, required this.wireframe, required this.showCap, required this.showLiquid, required this.showLabel, required this.showFoot, required this.showRuler, required this.rotY, required this.rotZ});
  final BottleBase base; final String finish, cap; final Color liquid; final double fill, capOpen, roughness, transmission, opacity, rotY, rotZ;
  final bool wireframe, showCap, showLiquid, showLabel, showFoot, showRuler;
  @override
  void paint(Canvas canvas, Size size) {
    final c = Offset(size.width / 2, size.height / 2 + 18);
    final rotScale = (1 - (rotY.abs() % 180) / 180 * 0.35).clamp(0.65, 1.0);
    final bw = 86.0 * rotScale, bh = 150.0;
    final bodyRect = Rect.fromCenter(center: c, width: bw, height: bh);
    RRect body;
    switch (base.silhouette) {
      case 'diamond': body = RRect.fromRectAndRadius(bodyRect, const Radius.circular(18)); break;
      case 'squircle': case 'frameSquare': body = RRect.fromRectAndRadius(bodyRect, const Radius.circular(22)); break;
      case 'bevelRect': body = RRect.fromRectAndRadius(bodyRect, const Radius.circular(6)); break;
      case 'frameTall': case 'facetedTall': body = RRect.fromRectAndRadius(Rect.fromCenter(center: c, width: 72*rotScale, height: 170), const Radius.circular(10)); break;
      default: body = RRect.fromRectAndRadius(Rect.fromCenter(center: c, width: 78*rotScale, height: 160), const Radius.circular(30));
    }
    final glassAlpha = ((finish == 'matte' ? 0.78 : 0.22 + (1-transmission)*0.35) * opacity).clamp(0.05, 1.0);
    final glassColor = finish == 'matte' ? const Color(0xFFCFD8DE).withValues(alpha: glassAlpha) : const Color(0xFFDDE8EE).withValues(alpha: glassAlpha);
    final glassPaint = Paint()..color = glassColor..style = PaintingStyle.fill;
    final stroke = Paint()..color = const Color(0x88FFFFFF)..style = PaintingStyle.stroke..strokeWidth = wireframe ? 1.0 : 1.5;
    canvas.save();
    canvas.translate(c.dx, c.dy);
    canvas.rotate(rotZ * 3.1415926535 / 180);
    canvas.translate(-c.dx, -c.dy);
    canvas.drawRRect(body, glassPaint);
    if (wireframe) {
      final w = Paint()..color=const Color(0x55D6B16A)..style=PaintingStyle.stroke..strokeWidth=1;
      for (var i=0;i<8;i++){ final y=body.outerRect.top + i*(body.outerRect.height/7); canvas.drawLine(Offset(body.outerRect.left,y), Offset(body.outerRect.right,y), w); }
      for (var i=0;i<5;i++){ final x=body.outerRect.left + i*(body.outerRect.width/4); canvas.drawLine(Offset(x,body.outerRect.top), Offset(x,body.outerRect.bottom), w); }
    }
    if (showLiquid) {
      final fillH = body.outerRect.height * fill.clamp(0.0,1.0);
      final fillRect = Rect.fromLTWH(body.outerRect.left + 4, body.outerRect.bottom - fillH - 4, body.outerRect.width - 8, fillH.clamp(0.0, body.outerRect.height-8));
      canvas.save(); canvas.clipRRect(body.deflate(4));
      canvas.drawRect(fillRect, Paint()..color = liquid.withValues(alpha: (0.45 + (1-roughness)*0.35).clamp(0.2,0.9)));
      canvas.restore();
    }
    canvas.drawRRect(body, stroke);
    if (showLabel) {
      final label = RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(c.dx, c.dy+18), width: bw*0.55, height: 34), const Radius.circular(4));
      canvas.drawRRect(label, Paint()..color=const Color(0xCCF3EBDD));
    }
    final neckRect = Rect.fromCenter(center: Offset(c.dx, body.outerRect.top - 12), width: bw*0.3, height: 24);
    canvas.drawRRect(RRect.fromRectAndRadius(neckRect, const Radius.circular(4)), Paint()..color=const Color(0x66DDE8EE));
    canvas.drawRRect(RRect.fromRectAndRadius(neckRect, const Radius.circular(4)), stroke);
    if (showCap) {
      final capLift = capOpen * 34;
      final capRect = Rect.fromCenter(center: Offset(c.dx, body.outerRect.top - 30 - capLift), width: bw*0.36, height: 20);
      Color capColor = cap == 'silver' || cap == 'silverRing' ? const Color(0xFFC9D2D9) : const Color(0xFF2C3035);
      canvas.drawRRect(RRect.fromRectAndRadius(capRect, const Radius.circular(4)), Paint()..color=capColor);
      if (cap == 'silverRing' || cap == 'blackRim') {
        canvas.drawRect(Rect.fromLTWH(capRect.left, capRect.bottom-4, capRect.width, 3), Paint()..color=const Color(0xFFD6B16A));
      }
    }
    if (showFoot) {
      canvas.drawOval(Rect.fromCenter(center: Offset(c.dx, body.outerRect.bottom + 10), width: bw*0.9, height: 16), Paint()..color=const Color(0x22000000));
    }
    canvas.restore();
    if (showRuler) {
      final p = Paint()..color=const Color(0x88D6B16A)..strokeWidth=1;
      canvas.drawLine(Offset(20, 40), Offset(20, size.height-30), p);
      for (var i=0;i<6;i++){ final y=40.0+i*((size.height-70)/5); canvas.drawLine(Offset(16,y), Offset(24,y), p); }
      final tp = TextPainter(text: TextSpan(text: base.name, style: const TextStyle(color: Color(0x88D6B16A), fontSize: 9)), textDirection: TextDirection.ltr)..layout();
      tp.paint(canvas, Offset(28, size.height-44));
    }
  }
  @override
  bool shouldRepaint(covariant _BottlePainter old) => old.base!=base||old.finish!=finish||old.cap!=cap||old.liquid!=liquid||old.fill!=fill||old.capOpen!=capOpen||old.roughness!=roughness||old.transmission!=transmission||old.opacity!=opacity||old.wireframe!=wireframe||old.showCap!=showCap||old.showLiquid!=showLiquid||old.showLabel!=showLabel||old.showFoot!=showFoot||old.rotY!=rotY||old.rotZ!=rotZ;
}
