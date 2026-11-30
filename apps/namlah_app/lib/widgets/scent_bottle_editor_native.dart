import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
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
};

const capLabels = {'black': 'Hitam', 'silver': 'Silver', 'silverRing': 'Silver + cincin', 'blackRim': 'Hitam tekstur + rim'};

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
  String _cap = 'black';
  String _dye = 'bening';
  double _fill = 70;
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
  String _status = 'Siap. Harga manual; QR Quote lokal selalu bisa dibuat.';
  bool _busy = false;
  Map<String, dynamic>? _productCard;

  BottleBase get _base => bottleBases.firstWhere((b) => b.id == _baseId, orElse: () => bottleBases.first);

  @override
  void dispose() { for (final c in [_name,_desc,_top,_heart,_baseNote,_volume,_width,_height,_depth,_price,_sku]) { c.dispose(); } super.dispose(); }

  Map<String, dynamic> _payload() {
    final b = _base;
    final volume = int.tryParse(_volume.text) ?? 30;
    final price = int.tryParse(_price.text.replaceAll(RegExp(r'[^0-9]'), '')) ?? 0;
    final code = _sku.text.trim().isEmpty ? 'LKL-${b.id.toUpperCase()}-${volume}ML-${DateTime.now().millisecondsSinceEpoch.toRadixString(36).toUpperCase()}' : _sku.text.trim();
    final notes = {'top': _top.text.trim().isEmpty ? <String>[] : [_top.text.trim()], 'heart': _heart.text.trim().isEmpty ? <String>[] : [_heart.text.trim()], 'base': _baseNote.text.trim().isEmpty ? <String>[] : [_baseNote.text.trim()]};
    final desc = [_desc.text.trim(), 'Botol: ${b.name} ($_finish, tutup $_cap, pewarna $_dye)', 'Ukuran: $volume ml · ${_width.text}×${_height.text}×${_depth.text} cm', if (_top.text.trim().isNotEmpty || _heart.text.trim().isNotEmpty || _baseNote.text.trim().isNotEmpty) 'Notes: Top ${_top.text.trim().isEmpty ? '-' : _top.text.trim()}; Heart ${_heart.text.trim().isEmpty ? '-' : _heart.text.trim()}; Base ${_baseNote.text.trim().isEmpty ? '-' : _baseNote.text.trim()}'].where((s) => s.isNotEmpty).join('\n');
    return {
      'name': _name.text.trim().isEmpty ? 'Parfum Baru' : _name.text.trim(),
      'price': price, 'code': code, 'description': desc, 'notes': notes,
      'variant': '$volume ml', 'family': b.name,
      'bottle': {'baseId': b.id, 'baseName': b.name, 'finish': _finish, 'capFinish': _cap, 'dye': _dye, 'volumeMl': volume, 'widthCm': double.tryParse(_width.text) ?? 4, 'heightCm': double.tryParse(_height.text) ?? 8, 'depthCm': double.tryParse(_depth.text) ?? 3},
    };
  }

  Future<void> _applyLive() async {
    final p = _payload();
    setState(() { _busy = true; _status = 'Mengirim produk ke LIVE...'; });
    try {
      await widget.api.sendControl(target: widget.target, channel: widget.channel, command: 'product', payload: {'product': {...p, 'url': _productCard?['url'], 'qrUrl': _productCard?['qrUrl']}, 'username': 'editor'});
      setState(() { _status = 'Produk diterapkan ke LIVE. Buat Quote+QR untuk QR screenshot.'; _productCard = {...p, 'qrStatus': 'Diterapkan ke LIVE'}; });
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
      setState(() { _productCard = {...p, 'url': fullUrl, 'qrUrl': qrUrl, 'qrStatus': 'QR Quote siap — tampil di LIVE'}; _status = 'Quote dibuat & dikirim ke LIVE: $fullUrl'; });
    } catch (e) { setState(() => _status = 'Gagal membuat quote: $e'); }
    finally { if (mounted) setState(() => _busy = false); }
  }

  Future<void> _createNamlahQr() async {
    final p = _payload();
    setState(() { _busy = true; _status = 'Membuat QR Namlah...'; });
    try {
      final dio = Dio(BaseOptions(baseUrl: '', connectTimeout: const Duration(seconds: 10)));
      final resp = await dio.post('/api/qr', data: {
        'name': '${p['name']} · ${p['variant']}',
        'kind': 'custom', 'status': 'active',
        'title': p['name'], 'body': '${p['description']}\nHarga: Rp${p['price']}',
        'ctaLabel': 'Lihat produk', 'ctaUrl': 'https://scent.lokal.or.id/',
      });
      final data = resp.data is Map ? Map<String, dynamic>.from(resp.data) : <String, dynamic>{};
      final item = data['item'] is Map ? Map<String, dynamic>.from(data['item']) : data;
      final url = item['url']?.toString() ?? (item['code'] != null ? 'https://namlah.lokal.or.id/q/${item['code']}' : '');
      final qrUrl = url.isEmpty ? '' : 'https://api.qrserver.com/v1/create-qr-code/?size=220x220&margin=10&data=${Uri.encodeComponent(url)}';
      await widget.api.sendControl(target: widget.target, channel: widget.channel, command: 'product', payload: {'product': {...p, 'url': url, 'qrUrl': qrUrl}, 'username': 'editor'});
      setState(() { _productCard = {...p, 'url': url, 'qrUrl': qrUrl, 'qrStatus': 'QR Namlah aktif — tampil di LIVE'}; _status = 'QR Namlah dibuat & dikirim ke LIVE: $url'; });
    } catch (e) { setState(() => _status = 'QR Namlah gagal: $e. Gunakan Quote + QR lokal.'); }
    finally { if (mounted) setState(() => _busy = false); }
  }

  @override
  Widget build(BuildContext context) {
    final b = _base;
    final dye = dyePresets[_dye] ?? dyePresets['bening']!;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(16), border: Border.all(color: kLine)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        const Text('EDITOR BOTOL & QR (NATIVE)', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 1.2)),
        const SizedBox(height: 4),
        const Text('Pilih model botol fisik asli, atur tutup/pewarna/ukuran/harga manual, lalu kirim ke LIVE dengan QR.', style: TextStyle(color: kMuted, fontSize: 11)),
        const SizedBox(height: 12),
        LayoutBuilder(builder: (ctx, c) {
          final wide = c.maxWidth > 760;
          final preview = _preview(b, dye.$2);
          final form = _form();
          return wide ? Row(crossAxisAlignment: CrossAxisAlignment.start, children: [SizedBox(width: 280, child: preview), const SizedBox(width: 16), Expanded(child: form)]) : Column(children: [preview, const SizedBox(height: 12), form]);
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
        SizedBox(height: 260, child: CustomPaint(painter: _BottlePainter(base: b, finish: _finish, cap: _cap, liquid: liquid, fill: _fill / 100), size: const Size(220, 260))),
        const SizedBox(height: 8),
        Text('${b.name} · ${_finish == 'matte' ? 'Matte' : 'Bening'} · ${capLabels[_cap]}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600), textAlign: TextAlign.center),
        Text('${_volume.text} ml · ${_width.text}×${_height.text}×${_depth.text} cm', style: const TextStyle(color: kMuted, fontSize: 11)),
      ]),
    );
  }

  Widget _form() {
    InputDecoration dec(String label) => InputDecoration(labelText: label, isDense: true, border: const OutlineInputBorder());
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      DropdownButtonFormField<String>(value: _baseId, decoration: dec('Model botol'), items: [for (final b in bottleBases) DropdownMenuItem(value: b.id, child: Text(b.name))], onChanged: (v) { if (v == null) return; final b = bottleBases.firstWhere((x) => x.id == v); setState(() { _baseId = v; _finish = b.finish; _cap = b.capFinish; if (b.defaultDye != null) _dye = b.defaultDye!; }); }),
      const SizedBox(height: 8),
      Row(children: [
        Expanded(child: DropdownButtonFormField<String>(value: _finish, decoration: dec('Finishing'), items: const [DropdownMenuItem(value: 'clear', child: Text('Bening')), DropdownMenuItem(value: 'matte', child: Text('Matte'))], onChanged: (v) => setState(() => _finish = v ?? 'clear'))),
        const SizedBox(width: 8),
        Expanded(child: DropdownButtonFormField<String>(value: _cap, decoration: dec('Tutup'), items: [for (final e in capLabels.entries) DropdownMenuItem(value: e.key, child: Text(e.value))], onChanged: (v) => setState(() => _cap = v ?? 'black'))),
      ]),
      const SizedBox(height: 8),
      Row(children: [
        Expanded(child: DropdownButtonFormField<String>(value: _dye, decoration: dec('Pewarna'), items: [for (final e in dyePresets.entries) DropdownMenuItem(value: e.key, child: Text(e.value.$1))], onChanged: (v) => setState(() => _dye = v ?? 'bening'))),
        const SizedBox(width: 8),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text('Isi: ${_fill.round()}%', style: const TextStyle(fontSize: 11, color: kMuted)), Slider(value: _fill, min: 0, max: 100, divisions: 20, onChanged: (v) => setState(() => _fill = v))])),
      ]),
      const SizedBox(height: 8),
      TextField(controller: _name, decoration: dec('Nama parfum')),
      const SizedBox(height: 8),
      TextField(controller: _desc, decoration: dec('Deskripsi parfum'), maxLines: 2),
      const SizedBox(height: 8),
      Row(children: [Expanded(child: TextField(controller: _top, decoration: dec('Top'))), const SizedBox(width: 8), Expanded(child: TextField(controller: _heart, decoration: dec('Heart'))), const SizedBox(width: 8), Expanded(child: TextField(controller: _baseNote, decoration: dec('Base')))]),
      const SizedBox(height: 8),
      Row(children: [Expanded(child: TextField(controller: _volume, decoration: dec('Volume ml'), keyboardType: TextInputType.number)), const SizedBox(width: 8), Expanded(child: TextField(controller: _width, decoration: dec('Lebar cm'), keyboardType: TextInputType.number)), const SizedBox(width: 8), Expanded(child: TextField(controller: _height, decoration: dec('Tinggi cm'), keyboardType: TextInputType.number)), const SizedBox(width: 8), Expanded(child: TextField(controller: _depth, decoration: dec('Dalam cm'), keyboardType: TextInputType.number))]),
      const SizedBox(height: 8),
      Row(children: [Expanded(child: TextField(controller: _price, decoration: dec('Harga manual (Rp)'), keyboardType: TextInputType.number)), const SizedBox(width: 8), Expanded(child: TextField(controller: _sku, decoration: dec('SKU/kode (opsional)')))]),
    ]);
  }

  Widget _productCardWidget(Map<String, dynamic> p) {
    final bottle = p['bottle'] is Map ? Map<String, dynamic>.from(p['bottle']) : <String, dynamic>{};
    final qrUrl = p['qrUrl']?.toString() ?? '';
    final url = p['url']?.toString() ?? '';
    final price = p['price'] is num ? (p['price'] as num).toInt() : int.tryParse('${p['price']}') ?? 0;
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0x44D6B16A))),
      child: Wrap(spacing: 16, runSpacing: 12, crossAxisAlignment: WrapCrossAlignment.start, children: [
        ConstrainedBox(constraints: const BoxConstraints(maxWidth: 420), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('${p['name']}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          Text('${p['description'] ?? ''}', style: const TextStyle(color: kMuted, fontSize: 12)),
          const SizedBox(height: 8),
          Text('Botol: ${bottle['baseName'] ?? ''} · ${bottle['finish'] ?? ''} · ${bottle['capFinish'] ?? ''} · ${bottle['dye'] ?? ''}', style: const TextStyle(fontSize: 12)),
          Text('Ukuran: ${bottle['volumeMl'] ?? ''} ml · ${bottle['widthCm'] ?? ''}×${bottle['heightCm'] ?? ''}×${bottle['depthCm'] ?? ''} cm', style: const TextStyle(fontSize: 12)),
          const SizedBox(height: 6),
          Text('Rp${_fmt(price)}', style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: Color(0xFFD6B16A))),
          Text('${p['qrStatus'] ?? ''}', style: const TextStyle(color: kMuted, fontSize: 11)),
          if (url.isNotEmpty) SelectableText(url, style: const TextStyle(color: kGreen, fontSize: 11)),
        ])),
        if (qrUrl.isNotEmpty) Column(children: [ClipRRect(borderRadius: BorderRadius.circular(12), child: Image.network(qrUrl, width: 180, height: 180, fit: BoxFit.cover)), const SizedBox(height: 4), const Text('Screenshot untuk pesan', style: TextStyle(color: kMuted, fontSize: 10))]),
      ]),
    );
  }

  String _fmt(int n) { final s = '$n'; final b = StringBuffer(); for (var i = 0; i < s.length; i++) { final r = s.length - i; b.write(s[i]); if (r > 1 && r % 3 == 1) b.write('.'); } return b.toString(); }
}

class _BottlePainter extends CustomPainter {
  _BottlePainter({required this.base, required this.finish, required this.cap, required this.liquid, required this.fill});
  final BottleBase base; final String finish, cap; final Color liquid; final double fill;
  @override
  void paint(Canvas canvas, Size size) {
    final c = Offset(size.width / 2, size.height / 2 + 10);
    final bw = 86.0, bh = 150.0;
    final bodyRect = Rect.fromCenter(center: c, width: bw, height: bh);
    RRect body;
    switch (base.silhouette) {
      case 'diamond': body = RRect.fromRectAndRadius(bodyRect, const Radius.circular(18)); break;
      case 'squircle': case 'frameSquare': body = RRect.fromRectAndRadius(bodyRect, const Radius.circular(22)); break;
      case 'bevelRect': body = RRect.fromRectAndRadius(bodyRect, const Radius.circular(6)); break;
      case 'frameTall': case 'facetedTall': body = RRect.fromRectAndRadius(Rect.fromCenter(center: c, width: 72, height: 170), const Radius.circular(10)); break;
      default: body = RRect.fromRectAndRadius(Rect.fromCenter(center: c, width: 78, height: 160), const Radius.circular(30));
    }
    final glassPaint = Paint()..color = finish == 'matte' ? const Color(0xCCCFD8DE) : const Color(0x55DDE8EE)..style = PaintingStyle.fill;
    final stroke = Paint()..color = const Color(0x88FFFFFF)..style = PaintingStyle.stroke..strokeWidth = 1.5;
    canvas.drawRRect(body, glassPaint);
    final fillH = body.outerRect.height * fill.clamp(0, 1);
    if (fillH > 2) {
      canvas.save(); canvas.clipRRect(body.deflate(4));
      canvas.drawRect(Rect.fromLTWH(body.outerRect.left, body.outerRect.bottom - 4 - fillH, body.outerRect.width, fillH), Paint()..color = liquid.withValues(alpha: 0.85));
      canvas.restore();
    }
    canvas.drawRRect(body, stroke);
    final neckRect = Rect.fromCenter(center: Offset(c.dx, body.outerRect.top - 14), width: 28, height: 28);
    canvas.drawRRect(RRect.fromRectAndRadius(neckRect, const Radius.circular(4)), glassPaint);
    canvas.drawRRect(RRect.fromRectAndRadius(neckRect, const Radius.circular(4)), stroke);
    Color capColor = const Color(0xFF1B2226);
    if (cap == 'silver' || cap == 'silverRing') capColor = const Color(0xFFC7D0D2);
    final capRect = Rect.fromCenter(center: Offset(c.dx, neckRect.top - 14), width: 34, height: cap == 'silver' ? 34 : 26);
    canvas.drawRRect(RRect.fromRectAndRadius(capRect, const Radius.circular(6)), Paint()..color = capColor);
    if (cap == 'silverRing' || cap == 'blackRim') {
      canvas.drawRect(Rect.fromLTWH(capRect.left, capRect.bottom - 4, capRect.width, 3), Paint()..color = cap == 'silverRing' ? const Color(0xFFE0C07A) : const Color(0xFF8B9499));
    }
  }
  @override
  bool shouldRepaint(covariant _BottlePainter old) => old.base.id != base.id || old.finish != finish || old.cap != cap || old.liquid != liquid || old.fill != fill;
}
