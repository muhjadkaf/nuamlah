import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../services/qr_exporter.dart';
import '../theme.dart';
import '../widgets/qr_landing_preview.dart';

/// Form tambah/edit QR Namlah — dipakai layar Manajemen QR (Admin Institute).
///
/// Selain field lama, form ini mengelola identitas (Semut-ID ↔ partner),
/// pemilik QR (sumber transaksi), galeri foto landing, blok konten, dan
/// pratinjau landing. Backend yang memvalidasi kunci identitas unik.
class QrFormScreen extends StatefulWidget {
  const QrFormScreen({super.key, this.existing, this.scanPrefill});

  /// Item QR dari API (Map) untuk mode edit; null = mode tambah.
  final Map<String, dynamic>? existing;

  /// Hasil resolver / register dari alur scan admin (opsional).
  final Map<String, dynamic>? scanPrefill;

  @override
  State<QrFormScreen> createState() => _QrFormScreenState();
}

/// Satu foto galeri. Foto lama hanya dibaca (id dari API); foto baru
/// membawa bytes dan bisa diurutkan/dijadikan cover.
class _GalleryPhoto {
  _GalleryPhoto({
    this.id,
    this.bytes,
    this.caption = '',
    this.sequence = 0,
    this.isCover = false,
  });

  final String? id;
  final Uint8List? bytes;
  String caption;
  int sequence;
  bool isCover;

  bool get isNew => bytes != null;
}

class _BlockRow {
  _BlockRow({String name = '', String value = ''})
    : nameController = TextEditingController(text: name),
      valueController = TextEditingController(text: value);

  final TextEditingController nameController;
  final TextEditingController valueController;

  String get name => nameController.text;
  String get value => valueController.text;

  void dispose() {
    nameController.dispose();
    valueController.dispose();
  }
}

class _LandingBlock {
  _LandingBlock({
    required this.type,
    this.title = '',
    this.text = '',
    this.caption = '',
    this.url = '',
    List<_BlockRow>? rows,
  }) : rows = rows ?? <_BlockRow>[];

  String type; // text | image | spec | transaction
  String title;
  String text;
  String caption;
  String url;
  List<_BlockRow> rows;

  Map<String, dynamic> toJson() {
    final data = <String, dynamic>{'type': type};
    if (title.trim().isNotEmpty) data['title'] = title.trim();
    switch (type) {
      case 'text':
        if (text.trim().isNotEmpty) data['text'] = text.trim();
        break;
      case 'image':
        if (caption.trim().isNotEmpty) data['caption'] = caption.trim();
        if (url.trim().isNotEmpty) data['url'] = url.trim();
        break;
      case 'spec':
        data['items'] = [
          for (final row in rows)
            if (row.name.trim().isNotEmpty)
              {'name': row.name.trim(), 'value': row.value.trim()},
        ];
        break;
    }
    return data;
  }
}

class _QrFormScreenState extends State<QrFormScreen> {
  final _name = TextEditingController();
  final _title = TextEditingController();
  final _body = TextEditingController();
  final _ctaLabel = TextEditingController();
  final _ctaUrl = TextEditingController();
  final _productQuery = TextEditingController();

  // Identitas & relasi
  final _semutId = TextEditingController();
  final _partnerId = TextEditingController();
  final _identityKey = TextEditingController();
  final _ownerSemutId = TextEditingController();
  final _serial = TextEditingController();
  final _taskId = TextEditingController();

  Timer? _debounce;
  Timer? _previewDebounce;
  Future<Uint8List?>? _previewFuture;

  String _kind = 'product';
  String _status = 'active';
  int? _categoryId;
  int? _productId;
  String? _productName;
  String _productCode = '';
  Uint8List? _imageBytes;
  bool _imageCleared = false;

  String _identityType = 'custom';
  List<_GalleryPhoto> _gallery = <_GalleryPhoto>[];
  List<_LandingBlock> _blocks = <_LandingBlock>[];
  bool _showTransactions = false;
  int _transactionLimit = 5;
  bool _galleryTouched = false;
  bool _lookingUpIdentity = false;

  bool _saving = false;
  bool _productSearching = false;
  List<CatalogProduct> _productHits = const [];

  List<Map<String, dynamic>> _categories = const [];
  bool _loadingCategories = true;

  bool get _isEdit => widget.existing != null;

  static const _identityTypes = [
    ('semut', 'Semut-ID', Icons.badge_outlined),
    ('product', 'Produk', Icons.inventory_2_outlined),
    ('serial', 'Serial', Icons.numbers_rounded),
    ('activity', 'Aktivitas', Icons.flag_rounded),
    ('custom', 'Kustom', Icons.interests_rounded),
  ];

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    if (e != null) {
      _name.text = (e['name'] as String?) ?? '';
      _title.text = (e['title'] as String?) ?? '';
      _body.text = (e['body'] as String?) ?? '';
      _ctaLabel.text = (e['ctaLabel'] as String?) ?? '';
      _ctaUrl.text = (e['ctaUrl'] as String?) ?? '';
      _kind = (e['kind'] as String?) ?? 'product';
      _status = (e['status'] as String?) ?? 'active';
      _categoryId = (e['categoryId'] as num?)?.toInt();
      final pid = (e['productId'] as num?)?.toInt() ?? 0;
      _productId = pid > 0 ? pid : null;
      _productName = (e['productName'] as String?)?.trim().isNotEmpty == true
          ? e['productName'] as String
          : null;
      _productCode = (e['productBarcode'] as String?) ?? '';

      _identityType = (e['identityType'] as String?)?.trim().isNotEmpty == true
          ? e['identityType'] as String
          : _defaultIdentityType(_kind);
      _semutId.text = (e['semutId'] as String?) ?? '';
      _partnerId.text = '${(e['partnerId'] as num?)?.toInt() ?? 0}';
      if (_partnerId.text == '0') _partnerId.clear();
      _identityKey.text = (e['identityKey'] as String?) ?? '';
      _ownerSemutId.text = (e['ownerSemutId'] as String?) ?? '';
      final taskId = e['taskId'];
      _taskId.text = taskId == null ? '' : '$taskId';
      if (_taskId.text == '0') _taskId.clear();
      _showTransactions = e['showTransactions'] == true;
      _transactionLimit = ((e['transactionLimit'] as num?)?.toInt() ?? 5).clamp(
        1,
        20,
      );
      if (_identityType == 'serial') _serial.text = _identityKey.text;
      _gallery = _parseGallery(e['images']);
      _blocks = _parseBlocks(e['landingBlocks']);
    } else {
      _applyScanPrefill();
      _identityType = _defaultIdentityType(_kind);
    }
    _name.addListener(_schedulePreview);
    _title.addListener(_schedulePreview);
    _loadCategories();
    _schedulePreview();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _previewDebounce?.cancel();
    _name.dispose();
    _title.dispose();
    _body.dispose();
    _ctaLabel.dispose();
    _ctaUrl.dispose();
    _productQuery.dispose();
    _semutId.dispose();
    _partnerId.dispose();
    _identityKey.dispose();
    _ownerSemutId.dispose();
    _serial.dispose();
    _taskId.dispose();
    for (final block in _blocks) {
      for (final row in block.rows) {
        row.dispose();
      }
    }
    super.dispose();
  }

  String _defaultIdentityType(String kind) => switch (kind) {
    'identity' => 'semut',
    'product' => 'product',
    'activity' => 'activity',
    _ => 'custom',
  };

  /// Prefill dari hasil scan: kode `/q/...`, `SMT-...`, entity produk/serial.
  void _applyScanPrefill() {
    final p = widget.scanPrefill;
    if (p == null) return;
    String text(dynamic value) => value == null ? '' : '$value'.trim();
    final entity = p['entity'];
    final map = entity is Map
        ? Map<String, dynamic>.from(entity)
        : <String, dynamic>{};

    var raw = text(p['raw']);
    if (raw.isEmpty) raw = text(p['code']);
    var code = raw;
    if (code.contains('/q/')) code = code.split('/q/').last.split('?').first;
    if (code.contains('/trace/')) {
      code = code.split('/trace/').last.split('?').first;
    }

    // Scan-mentah SMT-... sering datang tanpa identityKey dari resolver.
    final smtPattern = RegExp(r'SMT-[A-Za-z0-9_-]+', caseSensitive: false);
    final smtToken =
        smtPattern.firstMatch(code)?.group(0) ??
        smtPattern.firstMatch(raw)?.group(0) ??
        '';

    final key = text(p['identityKey']);
    final semut = text(map['semutId']);
    final serial = text(map['serial']);
    final type = text(p['identityType']);
    final kind = text(p['kind']);

    if (kind == 'identity' ||
        type == 'semut' ||
        key.toUpperCase().startsWith('SMT-') ||
        (smtToken.isNotEmpty &&
            type.isEmpty &&
            kind.isEmpty &&
            serial.isEmpty &&
            !key.toUpperCase().startsWith('NAM-'))) {
      _kind = 'identity';
      _identityType = 'semut';
    } else if (serial.isNotEmpty || key.toUpperCase().startsWith('NAM-')) {
      _identityType = 'serial';
      _serial.text = serial.isNotEmpty ? serial : key;
    } else if (type == 'product') {
      _identityType = 'product';
    }

    if (key.isNotEmpty) {
      _identityKey.text = key;
    } else if (smtToken.isNotEmpty) {
      _identityKey.text = smtToken.toUpperCase();
    }
    if (semut.isNotEmpty) {
      _semutId.text = semut;
    } else if (smtToken.isNotEmpty) {
      _semutId.text = smtToken.toUpperCase();
    }
    if (_identityType == 'serial' && _identityKey.text.isEmpty) {
      _identityKey.text = _serial.text;
    }
    _name.text = text(p['title']).isNotEmpty
        ? text(p['title'])
        : (code.isNotEmpty ? 'QR $code' : 'QR baru');
  }

  List<_GalleryPhoto> _parseGallery(dynamic raw) {
    if (raw is! List) return <_GalleryPhoto>[];
    return raw.whereType<Map>().map((e) {
      final map = Map<String, dynamic>.from(e);
      return _GalleryPhoto(
        id: '${map['id'] ?? ''}'.isEmpty ? null : '${map['id']}',
        caption: '${map['caption'] ?? ''}',
        sequence: (map['sequence'] as num?)?.toInt() ?? 10,
        isCover: map['isCover'] == true,
      );
    }).toList();
  }

  List<_LandingBlock> _parseBlocks(dynamic raw) {
    Object? value = raw;
    if (value is String && value.trim().isNotEmpty) {
      try {
        value = jsonDecode(value);
      } catch (e) {
        debugPrint('landingBlocks bukan JSON valid, diabaikan: $e');
        return <_LandingBlock>[];
      }
    }
    // Backend terbaru mengirim List; string JSON lama tetap didukung.
    if (value is! List) return <_LandingBlock>[];
    return value.whereType<Map>().map((e) {
      final map = Map<String, dynamic>.from(e);
      final type = '${map['type'] ?? 'text'}';
      final rowsRaw = map['items'] ?? map['rows'] ?? map['values'];
      final rows = <_BlockRow>[];
      if (rowsRaw is List) {
        for (final row in rowsRaw.whereType<Map>()) {
          final r = Map<String, dynamic>.from(row);
          rows.add(
            _BlockRow(name: '${r['name'] ?? ''}', value: '${r['value'] ?? ''}'),
          );
        }
      }
      return _LandingBlock(
        type: _blockTypes.any((t) => t.$1 == type) ? type : 'text',
        title: '${map['title'] ?? ''}',
        text: '${map['text'] ?? ''}',
        caption: '${map['caption'] ?? ''}',
        url: '${map['url'] ?? ''}',
        rows: rows,
      );
    }).toList();
  }

  static const _blockTypes = [
    ('text', 'Teks', Icons.text_fields_rounded),
    ('image', 'Foto + caption', Icons.image_rounded),
    ('spec', 'Tabel spesifikasi', Icons.table_chart_rounded),
    ('transaction', 'Ringkasan transaksi', Icons.receipt_long_rounded),
  ];

  Future<void> _loadCategories() async {
    try {
      final items = await context.read<ApiClient>().fetchQrCategories();
      if (mounted) setState(() => _categories = items);
    } catch (e) {
      debugPrint('Gagal memuat kategori QR: $e');
      if (mounted) setState(() => _categories = const []);
    } finally {
      if (mounted) setState(() => _loadingCategories = false);
    }
  }

  String _effectiveLabel() {
    final t = _title.text.trim();
    if (t.isNotEmpty) return t;
    final p = (_productName ?? '').trim();
    if (p.isNotEmpty) return p;
    final n = _name.text.trim();
    return n.isNotEmpty ? n : 'NAMLAH';
  }

  void _schedulePreview() {
    _previewDebounce?.cancel();
    _previewDebounce = Timer(const Duration(milliseconds: 320), () {
      if (!mounted) return;
      final code = (widget.existing?['code'] as String?) ?? 'kodeunik';
      final data =
          (widget.existing?['url'] as String?) ??
          'https://namlah.lokal.or.id/q/$code';
      setState(() {
        _previewFuture = renderQrCardPng(
          QrCardSpec(data: data, label: _effectiveLabel(), code: code),
        );
      });
    });
  }

  void _onKindChanged(String value) {
    setState(() {
      _kind = value;
      _identityType = _defaultIdentityType(value);
      if (value == 'identity' &&
          _semutId.text.isNotEmpty &&
          _identityKey.text.isEmpty) {
        _identityKey.text = _semutId.text.trim().toUpperCase();
      }
    });
    _schedulePreview();
  }

  // -------------------------------------------- product search (opsional)
  void _onProductQueryChanged(String value) {
    _debounce?.cancel();
    final q = value.trim();
    if (q.length < 2) {
      setState(() => _productHits = const []);
      return;
    }
    _debounce = Timer(const Duration(milliseconds: 380), () async {
      setState(() => _productSearching = true);
      try {
        final page = await context.read<ApiClient>().fetchCatalogPage(
          query: q,
          limit: 6,
        );
        if (mounted) setState(() => _productHits = page.products);
      } catch (_) {
        if (mounted) setState(() => _productHits = const []);
      } finally {
        if (mounted) setState(() => _productSearching = false);
      }
    });
  }

  // ------------------------------------------------------ identitas / owner
  Future<void> _lookupIdentity() async {
    final semut = _semutId.text.trim().toUpperCase();
    if (semut.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Isi Semut-ID terlebih dahulu.')),
      );
      return;
    }
    setState(() => _lookingUpIdentity = true);
    try {
      final data = await context.read<ApiClient>().lookupIdentityQr(semut);
      if (data['ok'] != true) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('${data['error'] ?? 'Identitas tidak ditemukan.'}'),
          ),
        );
        return;
      }
      final item = data['item'];
      if (item is Map) {
        final map = Map<String, dynamic>.from(item);
        if (!mounted) return;
        setState(() {
          _partnerId.text = '${(map['partnerId'] as num?)?.toInt() ?? 0}';
          if (_partnerId.text == '0') _partnerId.clear();
          _semutId.text = '${map['semutId'] ?? semut}';
          if (_identityKey.text.trim().isEmpty) {
            _identityKey.text = '${map['identityKey'] ?? semut}';
          }
          if (_ownerSemutId.text.trim().isEmpty) {
            _ownerSemutId.text = '${map['ownerSemutId'] ?? semut}';
          }
          if (_title.text.trim().isEmpty) {
            _title.text = '${map['title'] ?? 'Kartu Anggota Namlah'}';
          }
          if (_name.text.trim().isEmpty) {
            _name.text = '${map['name'] ?? 'Kartu Anggota'}';
          }
        });
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(
                'Identitas ditemukan (QR #${map['id'] ?? '-'}). Data diisi otomatis.',
              ),
            ),
          );
        }
      } else if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Data identitas tidak tersedia pada respons server.'),
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Identitas tidak ditemukan: ${'$e'.replaceAll('Exception: ', '')}',
          ),
        ),
      );
    } finally {
      if (mounted) setState(() => _lookingUpIdentity = false);
    }
  }

  // ----------------------------------------------------------------- image
  Future<void> _pickImage() async {
    final picked = await ImagePicker().pickImage(
      source: ImageSource.gallery,
      maxWidth: 1024,
      maxHeight: 1024,
      imageQuality: 82,
    );
    if (picked == null) return;
    final bytes = await picked.readAsBytes();
    if (!mounted) return;
    setState(() {
      _imageBytes = bytes;
      _imageCleared = false;
    });
  }

  void _clearImage() {
    setState(() {
      _imageBytes = null;
      _imageCleared = true;
    });
  }

  Future<void> _pickGallery() async {
    final picked = await ImagePicker().pickMultiImage(
      maxWidth: 1280,
      maxHeight: 1280,
      imageQuality: 80,
    );
    if (picked.isEmpty || !mounted) return;
    final fresh = <_GalleryPhoto>[];
    for (final file in picked) {
      fresh.add(
        _GalleryPhoto(
          bytes: await file.readAsBytes(),
          sequence: (_gallery.length + fresh.length + 1) * 10,
        ),
      );
    }
    if (!mounted) return;
    setState(() {
      _gallery = [..._gallery, ...fresh];
      _galleryTouched = true;
      if (_gallery.isNotEmpty && !_gallery.any((p) => p.isCover)) {
        _gallery.first.isCover = true;
      }
    });
  }

  void _removeGalleryPhoto(int index) {
    setState(() {
      _gallery.removeAt(index);
      _galleryTouched = true;
      if (_gallery.isNotEmpty && !_gallery.any((p) => p.isCover)) {
        _gallery.first.isCover = true;
      }
    });
  }

  void _moveGalleryPhoto(int index, int delta) {
    final target = index + delta;
    if (target < 0 || target >= _gallery.length) return;
    setState(() {
      final item = _gallery.removeAt(index);
      _gallery.insert(target, item);
      for (var i = 0; i < _gallery.length; i++) {
        _gallery[i].sequence = (i + 1) * 10;
      }
      _galleryTouched = true;
    });
  }

  void _setCover(int index) {
    setState(() {
      for (var i = 0; i < _gallery.length; i++) {
        _gallery[i].isCover = i == index;
      }
      _galleryTouched = true;
    });
  }

  // --------------------------------------------------------- landing blocks
  Future<void> _editBlock(_LandingBlock? existing) async {
    final index = existing == null ? -1 : _blocks.indexOf(existing);
    var type = existing?.type ?? 'text';
    final title = TextEditingController(text: existing?.title ?? '');
    final text = TextEditingController(text: existing?.text ?? '');
    final caption = TextEditingController(text: existing?.caption ?? '');
    final url = TextEditingController(text: existing?.url ?? '');
    final rows = <_BlockRow>[
      for (final r in existing?.rows ?? const <_BlockRow>[])
        _BlockRow(name: r.name, value: r.value),
    ];
    if (rows.isEmpty) rows.add(_BlockRow());

    final saved = await showModalBottomSheet<_LandingBlock>(
      context: context,
      isScrollControlled: true,
      backgroundColor: kCream,
      builder: (sheetCtx) => StatefulBuilder(
        builder: (sheetCtx, setSheet) => Padding(
          padding: EdgeInsets.only(
            bottom: MediaQuery.viewInsetsOf(sheetCtx).bottom,
          ),
          child: SingleChildScrollView(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    existing == null
                        ? 'Tambah blok landing'
                        : 'Edit blok landing',
                    style: const TextStyle(
                      fontWeight: FontWeight.w900,
                      fontSize: 16,
                      color: kInk,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Wrap(
                    spacing: 8,
                    children: [
                      for (final (v, label, icon) in _blockTypes)
                        ChoiceChip(
                          selected: type == v,
                          avatar: Icon(icon, size: 14),
                          label: Text(label),
                          onSelected: (_) => setSheet(() => type = v),
                        ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: title,
                    decoration: const InputDecoration(
                      labelText: 'Judul blok (opsional)',
                    ),
                  ),
                  const SizedBox(height: 10),
                  if (type == 'text')
                    TextField(
                      controller: text,
                      maxLines: 5,
                      decoration: const InputDecoration(
                        labelText: 'Isi teks',
                        alignLabelWithHint: true,
                      ),
                    )
                  else if (type == 'image')
                    Column(
                      children: [
                        TextField(
                          controller: caption,
                          decoration: const InputDecoration(
                            labelText: 'Caption foto',
                          ),
                        ),
                        const SizedBox(height: 10),
                        TextField(
                          controller: url,
                          decoration: const InputDecoration(
                            labelText: 'URL foto (opsional)',
                            hintText: 'https://…',
                          ),
                        ),
                      ],
                    )
                  else if (type == 'spec')
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Baris spesifikasi',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            color: kInk,
                          ),
                        ),
                        const SizedBox(height: 6),
                        for (var i = 0; i < rows.length; i++)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: Row(
                              children: [
                                Expanded(
                                  child: TextField(
                                    controller: rows[i].nameController,
                                    decoration: const InputDecoration(
                                      labelText: 'Nama',
                                      isDense: true,
                                    ),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: TextField(
                                    controller: rows[i].valueController,
                                    decoration: const InputDecoration(
                                      labelText: 'Nilai',
                                      isDense: true,
                                    ),
                                  ),
                                ),
                                IconButton(
                                  icon: const Icon(Icons.close_rounded),
                                  onPressed: () {
                                    rows[i].dispose();
                                    setSheet(() => rows.removeAt(i));
                                  },
                                ),
                              ],
                            ),
                          ),
                        TextButton.icon(
                          onPressed: () =>
                              setSheet(() => rows.add(_BlockRow())),
                          icon: const Icon(Icons.add_rounded),
                          label: const Text('Tambah baris'),
                        ),
                      ],
                    )
                  else
                    const Text(
                      'Blok ini menampilkan ringkasan transaksi pemilik QR (hanya untuk tier yang diizinkan backend).',
                      style: TextStyle(fontSize: 11.5, color: kMuted),
                    ),
                  const SizedBox(height: 16),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.end,
                    children: [
                      TextButton(
                        onPressed: () => Navigator.of(sheetCtx).pop(),
                        child: const Text('Batal'),
                      ),
                      const SizedBox(width: 8),
                      FilledButton(
                        onPressed: () => Navigator.of(sheetCtx).pop(
                          _LandingBlock(
                            type: type,
                            title: title.text,
                            text: text.text,
                            caption: caption.text,
                            url: url.text,
                            rows: [
                              for (final r in rows)
                                _BlockRow(name: r.name, value: r.value),
                            ],
                          ),
                        ),
                        child: const Text('Simpan blok'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
    for (final row in rows) {
      row.dispose();
    }
    title.dispose();
    text.dispose();
    caption.dispose();
    url.dispose();
    if (saved == null || !mounted) return;
    setState(() {
      if (index >= 0) {
        _blocks[index] = saved;
      } else {
        _blocks = [..._blocks, saved];
      }
    });
  }

  void _openLandingPreview() {
    final url =
        (widget.existing?['url'] as String?) ??
        '${widget.scanPrefill?['url'] ?? ''}';
    if (url.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Simpan QR terlebih dahulu untuk melihat pratinjau landing.',
          ),
        ),
      );
      return;
    }
    showQrLandingPreview(context, url: url.trim(), title: 'Pratinjau landing');
  }

  // ------------------------------------------------------------------ save
  Future<void> _save() async {
    final name = _name.text.trim();
    if (name.isEmpty) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Nama QR wajib diisi.')));
      return;
    }
    final ctaUrl = _ctaUrl.text.trim();
    if (ctaUrl.isNotEmpty &&
        !ctaUrl.startsWith('http://') &&
        !ctaUrl.startsWith('https://')) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('URL tombol harus diawali http:// atau https://'),
        ),
      );
      return;
    }
    if (_kind == 'identity' && _semutId.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Semut-ID wajib diisi untuk QR identitas.'),
        ),
      );
      return;
    }
    if (_blocks.length > 20) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Maksimal 20 blok konten landing.')),
      );
      return;
    }

    setState(() => _saving = true);
    final api = context.read<ApiClient>();

    var key = _identityKey.text.trim();
    if (key.isEmpty) {
      if (_identityType == 'semut' && _semutId.text.trim().isNotEmpty) {
        key = _semutId.text.trim().toUpperCase();
      } else if (_identityType == 'serial' && _serial.text.trim().isNotEmpty) {
        key = _serial.text.trim().toUpperCase();
      } else if (_identityType == 'product' && _productCode.isNotEmpty) {
        key = _productCode;
      }
    }

    final body = <String, dynamic>{
      'name': name,
      'kind': _kind,
      'status': _status,
      'categoryId': _categoryId ?? 0,
      'title': _title.text.trim(),
      'body': _body.text.trim(),
      'ctaLabel': _ctaLabel.text.trim(),
      'ctaUrl': ctaUrl,
      'productId': _productId ?? 0,
      'taskId': int.tryParse(_taskId.text.trim()) ?? 0,
      'partnerId': int.tryParse(_partnerId.text.trim()) ?? 0,
      'semutId': _semutId.text.trim(),
      'identityType': _identityType,
      'identityKey': key,
      'ownerSemutId': _ownerSemutId.text.trim(),
      'showTransactions': _showTransactions,
      'transactionLimit': _transactionLimit,
      'landingBlocks': [for (final block in _blocks) block.toJson()],
    };
    if (_imageBytes != null) {
      body['image'] = 'data:image/jpeg;base64,${base64Encode(_imageBytes!)}';
    } else if (_imageCleared) {
      body['image'] = '';
    }
    if (_galleryTouched) {
      // Backend mengganti seluruh galeri dengan base64 yang dikirim.
      body['images'] = [
        for (final photo in _gallery.where((p) => p.isNew))
          {
            'base64': 'data:image/jpeg;base64,${base64Encode(photo.bytes!)}',
            'caption': photo.caption,
            'sequence': photo.sequence,
            'isCover': photo.isCover,
          },
      ];
    }

    try {
      if (_isEdit) {
        await api.updateQrCode((widget.existing!['id'] as num).toInt(), body);
      } else {
        await api.createQrCode(body);
      }
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } catch (e) {
      if (!mounted) return;
      setState(() => _saving = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))),
      );
    }
  }

  // ---------------------------------------------------------------- widgets
  @override
  Widget build(BuildContext context) {
    final saving = _saving;
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        backgroundColor: kDeep,
        foregroundColor: kCream,
        title: Text(
          _isEdit ? 'Edit QR' : 'Tambah QR',
          style: const TextStyle(fontWeight: FontWeight.w900),
        ),
        actions: [
          if (saving)
            const Padding(
              padding: EdgeInsets.all(16),
              child: SizedBox(
                width: 18,
                height: 18,
                child: CircularProgressIndicator(strokeWidth: 2, color: kCream),
              ),
            ),
        ],
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
          child: SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              onPressed: saving ? null : _save,
              style: FilledButton.styleFrom(
                backgroundColor: kDeep,
                foregroundColor: kCream,
                padding: const EdgeInsets.symmetric(vertical: 14),
                shape: const StadiumBorder(),
              ),
              icon: const Icon(Icons.save_rounded),
              label: Text(
                _isEdit ? 'Simpan Perubahan' : 'Buat QR',
                style: const TextStyle(
                  fontWeight: FontWeight.w900,
                  letterSpacing: .4,
                ),
              ),
            ),
          ),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // ------------------------------------------------ preview QR
          Center(
            child: Container(
              width: 240,
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(24),
                boxShadow: const [
                  BoxShadow(
                    color: Color(0x330C2F21),
                    blurRadius: 22,
                    offset: Offset(0, 10),
                  ),
                ],
              ),
              clipBehavior: Clip.antiAlias,
              child: FutureBuilder<Uint8List?>(
                future: _previewFuture,
                builder: (context, snap) {
                  final bytes = snap.data;
                  return AspectRatio(
                    aspectRatio: kQrCardAspect,
                    child: bytes == null
                        ? Container(
                            color: Colors.white,
                            alignment: Alignment.center,
                            child: const SizedBox(
                              width: 26,
                              height: 26,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: kGreen,
                              ),
                            ),
                          )
                        : Image.memory(
                            bytes,
                            fit: BoxFit.cover,
                            gaplessPlayback: true,
                          ),
                  );
                },
              ),
            ),
          ),
          const SizedBox(height: 6),
          const Center(
            child: Text(
              'Pratinjau kartu QR (sesuai hasil export)',
              style: TextStyle(
                fontSize: 10,
                color: kMuted,
                fontWeight: FontWeight.w700,
              ),
            ),
          ),
          const SizedBox(height: 12),
          Center(
            child: OutlinedButton.icon(
              onPressed: _openLandingPreview,
              icon: const Icon(Icons.open_in_new_rounded, size: 16),
              label: const Text('Pratinjau landing /q/'),
              style: OutlinedButton.styleFrom(shape: const StadiumBorder()),
            ),
          ),
          const SizedBox(height: 18),

          _sectionLabel('DATA QR'),
          _field(
            'Nama / label default',
            _name,
            hint: 'mis. Kopi Selasih 250g',
            required: true,
          ),
          const SizedBox(height: 12),
          const Text(
            'Jenis',
            style: TextStyle(fontWeight: FontWeight.w800, color: kInk),
          ),
          const SizedBox(height: 6),
          _kindSelector(),
          const SizedBox(height: 12),
          _categoryPicker(),
          const SizedBox(height: 12),
          _statusSwitch(),

          const SizedBox(height: 18),
          _sectionLabel('IDENTITAS & RELASI'),
          _identityTypePicker(),
          const SizedBox(height: 12),
          if (_kind == 'identity') ...[
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: _field(
                    'Semut-ID',
                    _semutId,
                    hint: 'SMT-BUDI-1234',
                    required: true,
                  ),
                ),
                const SizedBox(width: 8),
                Padding(
                  padding: const EdgeInsets.only(top: 2),
                  child: IconButton.filledTonal(
                    tooltip: 'Cari identitas berdasarkan Semut-ID',
                    onPressed: _lookingUpIdentity ? null : _lookupIdentity,
                    icon: _lookingUpIdentity
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.search_rounded),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            _field(
              'Partner ID (opsional — diisi otomatis)',
              _partnerId,
              hint: '0 = cari dari Semut-ID',
              keyboard: TextInputType.number,
            ),
            const SizedBox(height: 8),
          ],
          _field(
            'Kunci identitas',
            _identityKey,
            hint: 'SMT-… / default_code / NAM-… / task:<id>',
          ),
          const SizedBox(height: 8),
          _field(
            'Serial / kode unit (opsional)',
            _serial,
            hint: 'NAM-KALI-2607-000317',
          ),
          const SizedBox(height: 8),
          _field(
            'Owner Semut-ID (sumber transaksi)',
            _ownerSemutId,
            hint: 'Kosong = mengikuti Semut-ID identitas',
          ),
          const SizedBox(height: 8),
          _field(
            'ID tugas proyek (opsional)',
            _taskId,
            hint: 'mis. 123',
            keyboard: TextInputType.number,
          ),
          const Padding(
            padding: EdgeInsets.only(top: 6),
            child: Text(
              'Kunci identitas unik. QR dicabut permanen tidak bisa dipakai ulang kuncinya.',
              style: TextStyle(fontSize: 10.5, color: kMuted),
            ),
          ),

          if (_kind == 'product') ...[
            const SizedBox(height: 18),
            _sectionLabel('TAUTAN PRODUK (OPSIONAL)'),
            _productPicker(),
          ],

          const SizedBox(height: 18),
          _sectionLabel('KONTEN LANDING'),
          _field(
            'Judul di bawah QR & landing',
            _title,
            hint: 'Kosongkan = nama produk / nama aktivitas',
          ),
          const SizedBox(height: 12),
          _field(
            'Deskripsi',
            _body,
            hint: 'Ceritakan singkat produk/aktivitas ini…',
            maxLines: 4,
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: _field(
                  'Teks tombol',
                  _ctaLabel,
                  hint: 'mis. Lihat Produk',
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                flex: 2,
                child: _field(
                  'URL tombol',
                  _ctaUrl,
                  hint: 'https://…',
                  keyboard: TextInputType.url,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _transactionSettings(),
          const SizedBox(height: 12),
          _blocksEditor(),

          const SizedBox(height: 18),
          _sectionLabel('GAMBAR LANDING (OPSIONAL)'),
          _imagePicker(),
          const SizedBox(height: 12),
          _galleryPicker(),
          const SizedBox(height: 24),
        ],
      ),
    );
  }

  Widget _sectionLabel(String label) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Row(
      children: [
        Container(
          width: 22,
          height: 3,
          decoration: BoxDecoration(
            color: kGold,
            borderRadius: BorderRadius.circular(3),
          ),
        ),
        const SizedBox(width: 8),
        Text(
          label,
          style: const TextStyle(
            fontWeight: FontWeight.w900,
            fontSize: 11,
            color: kMuted,
            letterSpacing: 1.2,
          ),
        ),
      ],
    ),
  );

  Widget _field(
    String label,
    TextEditingController controller, {
    String? hint,
    bool required = false,
    int maxLines = 1,
    TextInputType keyboard = TextInputType.text,
  }) {
    return TextField(
      controller: controller,
      maxLines: maxLines,
      keyboardType: keyboard,
      decoration: InputDecoration(
        labelText: required ? '$label *' : label,
        hintText: hint,
        hintStyle: const TextStyle(color: Color(0xFF9AA796)),
        border: const OutlineInputBorder(
          borderRadius: BorderRadius.all(Radius.circular(14)),
        ),
      ),
    );
  }

  Widget _kindSelector() {
    const kinds = [
      ('product', 'Produk', Icons.shopping_bag_rounded),
      ('activity', 'Aktivitas', Icons.flag_rounded),
      ('custom', 'Kustom', Icons.interests_rounded),
      ('identity', 'Identitas', Icons.badge_outlined),
    ];
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: [
        for (final (value, label, icon) in kinds)
          ChoiceChip(
            selected: _kind == value,
            avatar: Icon(icon, size: 16),
            label: Text(label),
            onSelected: (_) => _onKindChanged(value),
          ),
      ],
    );
  }

  Widget _identityTypePicker() {
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: [
        for (final (value, label, icon) in _identityTypes)
          ChoiceChip(
            selected: _identityType == value,
            avatar: Icon(icon, size: 14),
            label: Text(label),
            onSelected: (_) => setState(() {
              _identityType = value;
              if (value == 'serial' && _serial.text.trim().isNotEmpty) {
                _identityKey.text = _serial.text.trim().toUpperCase();
              }
              if (value == 'semut' && _semutId.text.trim().isNotEmpty) {
                _identityKey.text = _semutId.text.trim().toUpperCase();
              }
            }),
          ),
      ],
    );
  }

  Widget _categoryPicker() {
    final items = [
      const DropdownMenuItem<int?>(value: null, child: Text('Tanpa kategori')),
      for (final c in _categories)
        DropdownMenuItem<int?>(
          value: (c['id'] as num).toInt(),
          child: Text(c['name'] as String),
        ),
    ];
    return Row(
      children: [
        Expanded(
          child: _loadingCategories
              ? const LinearProgressIndicator(color: kGreen)
              : DropdownButtonFormField<int?>(
                  initialValue: _categoryId,
                  decoration: const InputDecoration(labelText: 'Kategori'),
                  items: items,
                  onChanged: (v) => setState(() => _categoryId = v),
                ),
        ),
        const SizedBox(width: 8),
        IconButton.filledTonal(
          tooltip: 'Tambah kategori baru',
          onPressed: _quickAddCategory,
          icon: const Icon(Icons.add_rounded),
        ),
      ],
    );
  }

  Future<void> _quickAddCategory() async {
    final controller = TextEditingController();
    final created = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Kategori Baru'),
        content: TextField(
          controller: controller,
          autofocus: true,
          decoration: const InputDecoration(
            labelText: 'Nama kategori',
            hintText: 'mis. Stiker Produk, Promo, Aktivitas',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Batal'),
          ),
          FilledButton(
            onPressed: () async {
              final name = controller.text.trim();
              if (name.isEmpty) return;
              try {
                final item = await ctx.read<ApiClient>().createQrCategory({
                  'name': name,
                });
                if (ctx.mounted) Navigator.of(ctx).pop(item);
              } catch (e) {
                if (ctx.mounted) {
                  ScaffoldMessenger.of(ctx).showSnackBar(
                    SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))),
                  );
                }
              }
            },
            child: const Text('Buat'),
          ),
        ],
      ),
    );
    if (created != null && mounted) {
      setState(() {
        _categories = [..._categories, created];
        _categoryId = (created['id'] as num).toInt();
      });
    }
  }

  Widget _statusSwitch() {
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE4E8DE)),
      ),
      child: SwitchListTile(
        value: _status == 'active',
        onChanged: (v) => setState(() => _status = v ? 'active' : 'draft'),
        activeThumbColor: kGreen,
        title: const Text(
          'QR aktif',
          style: TextStyle(fontWeight: FontWeight.w800, color: kInk),
        ),
        subtitle: Text(
          _status == 'active'
              ? 'Landing /q/<kode> bisa dibuka publik'
              : 'Landing menampilkan halaman "belum aktif"',
          style: const TextStyle(fontSize: 11),
        ),
        secondary: Icon(
          _status == 'active'
              ? Icons.public_rounded
              : Icons.visibility_off_rounded,
          color: kDeep,
        ),
      ),
    );
  }

  Widget _productPicker() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        TextField(
          controller: _productQuery,
          onChanged: _onProductQueryChanged,
          decoration: InputDecoration(
            labelText: 'Cari produk (nama / kode)',
            prefixIcon: const Icon(Icons.search_rounded),
            suffixIcon: _productSearching
                ? const Padding(
                    padding: EdgeInsets.all(12),
                    child: SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    ),
                  )
                : null,
          ),
        ),
        if (_productId != null)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: InputChip(
              avatar: const Icon(Icons.shopping_bag_rounded, size: 16),
              label: Text(
                _productName ?? 'Produk #$_productId',
                style: const TextStyle(fontWeight: FontWeight.w800),
              ),
              onDeleted: () => setState(() {
                _productId = null;
                _productName = null;
                _productCode = '';
              }),
            ),
          ),
        if (_productHits.isNotEmpty)
          Container(
            margin: const EdgeInsets.only(top: 8),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: const Color(0xFFE4E8DE)),
            ),
            constraints: const BoxConstraints(maxHeight: 220),
            child: ListView.separated(
              shrinkWrap: true,
              padding: EdgeInsets.zero,
              itemCount: _productHits.length,
              separatorBuilder: (_, __) => const Divider(height: 1),
              itemBuilder: (context, i) {
                final p = _productHits[i];
                return ListTile(
                  dense: true,
                  leading: const Icon(
                    Icons.inventory_2_outlined,
                    size: 20,
                    color: kDeep,
                  ),
                  title: Text(
                    p.name,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontWeight: FontWeight.w700,
                      fontSize: 13,
                    ),
                  ),
                  subtitle: Text(
                    '${p.formattedPrice}${p.code.isNotEmpty ? ' · ${p.code}' : ''}',
                    style: const TextStyle(fontSize: 11, color: kMuted),
                  ),
                  onTap: () => setState(() {
                    _productId = p.odooId;
                    _productName = p.name;
                    _productCode = p.code;
                    _productHits = const [];
                    _productQuery.clear();
                    if (_title.text.trim().isEmpty) _title.text = p.name;
                    if (_identityType == 'product' && p.code.isNotEmpty) {
                      _identityKey.text = p.code;
                    }
                    _schedulePreview();
                  }),
                );
              },
            ),
          ),
        const Padding(
          padding: EdgeInsets.only(top: 6),
          child: Text(
            'Opsional. Kode produk dipakai sebagai kunci identitas bila jenis = Produk.',
            style: TextStyle(fontSize: 10.5, color: kMuted),
          ),
        ),
      ],
    );
  }

  Widget _transactionSettings() {
    const options = [1, 3, 5, 10, 15, 20];
    final limit = options.contains(_transactionLimit) ? _transactionLimit : 5;
    return Container(
      padding: const EdgeInsets.fromLTRB(12, 4, 12, 4),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE4E8DE)),
      ),
      child: Column(
        children: [
          SwitchListTile(
            value: _showTransactions,
            onChanged: (v) => setState(() => _showTransactions = v),
            activeThumbColor: kGreen,
            contentPadding: EdgeInsets.zero,
            title: const Text(
              'Tampilkan transaksi pemilik',
              style: TextStyle(
                fontWeight: FontWeight.w800,
                fontSize: 13,
                color: kInk,
              ),
            ),
            subtitle: const Text(
              'Hanya tier ops|owner|admin yang menerima nominal penuh dari backend.',
              style: TextStyle(fontSize: 10.5),
            ),
            secondary: const Icon(Icons.receipt_long_rounded, color: kDeep),
          ),
          if (_showTransactions)
            Row(
              children: [
                const Expanded(
                  child: Text(
                    'Jumlah transaksi terakhir',
                    style: TextStyle(fontSize: 12, color: kMuted),
                  ),
                ),
                DropdownButton<int>(
                  value: limit,
                  items: [
                    for (final n in options)
                      DropdownMenuItem<int>(
                        value: n,
                        child: Text('$n transaksi'),
                      ),
                  ],
                  onChanged: (v) => setState(() => _transactionLimit = v ?? 5),
                ),
              ],
            ),
        ],
      ),
    );
  }

  Widget _blocksEditor() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Expanded(
              child: Text(
                'Blok konten landing',
                style: TextStyle(fontWeight: FontWeight.w800, color: kInk),
              ),
            ),
            TextButton.icon(
              onPressed: _blocks.length >= 20 ? null : () => _editBlock(null),
              icon: const Icon(Icons.add_rounded, size: 16),
              label: const Text('Tambah'),
            ),
          ],
        ),
        if (_blocks.isEmpty)
          const Padding(
            padding: EdgeInsets.only(bottom: 4),
            child: Text(
              'Belum ada blok. Judul & deskripsi di atas tetap tampil sebagai konten default.',
              style: TextStyle(fontSize: 10.5, color: kMuted),
            ),
          )
        else
          for (var i = 0; i < _blocks.length; i++)
            Container(
              margin: const EdgeInsets.only(bottom: 8),
              padding: const EdgeInsets.fromLTRB(12, 6, 4, 6),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: const Color(0xFFE4E8DE)),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      '${_blockTypes.firstWhere((t) => t.$1 == _blocks[i].type).$2}${_blocks[i].title.trim().isNotEmpty ? ' · ${_blocks[i].title}' : ''}',
                      style: const TextStyle(
                        fontWeight: FontWeight.w800,
                        fontSize: 12,
                        color: kInk,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.arrow_upward_rounded, size: 16),
                    onPressed: i == 0
                        ? null
                        : () => setState(() {
                            final b = _blocks.removeAt(i);
                            _blocks.insert(i - 1, b);
                          }),
                  ),
                  IconButton(
                    icon: const Icon(Icons.arrow_downward_rounded, size: 16),
                    onPressed: i == _blocks.length - 1
                        ? null
                        : () => setState(() {
                            final b = _blocks.removeAt(i);
                            _blocks.insert(i + 1, b);
                          }),
                  ),
                  IconButton(
                    icon: const Icon(Icons.edit_outlined, size: 16),
                    onPressed: () => _editBlock(_blocks[i]),
                  ),
                  IconButton(
                    icon: const Icon(
                      Icons.delete_outline_rounded,
                      size: 16,
                      color: Colors.redAccent,
                    ),
                    onPressed: () => setState(() => _blocks.removeAt(i)),
                  ),
                ],
              ),
            ),
      ],
    );
  }

  Widget _imagePicker() {
    final hasExistingImage =
        widget.existing != null &&
        widget.existing!['hasImage'] == true &&
        !_imageCleared &&
        _imageBytes == null;
    final showPreview = _imageBytes != null || hasExistingImage;
    return Row(
      children: [
        if (showPreview)
          Stack(
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(14),
                child: _imageBytes != null
                    ? Image.memory(
                        _imageBytes!,
                        width: 84,
                        height: 84,
                        fit: BoxFit.cover,
                      )
                    : Container(
                        width: 84,
                        height: 84,
                        color: const Color(0xFFEAF1EA),
                        alignment: Alignment.center,
                        child: const Icon(Icons.image_rounded, color: kDeep),
                      ),
              ),
              Positioned(
                top: -6,
                right: -6,
                child: IconButton(
                  icon: const Icon(
                    Icons.cancel_rounded,
                    color: Colors.redAccent,
                    size: 22,
                  ),
                  onPressed: _clearImage,
                  tooltip: 'Hapus gambar',
                ),
              ),
            ],
          ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              OutlinedButton.icon(
                onPressed: _pickImage,
                icon: const Icon(Icons.photo_library_outlined),
                label: const Text('Pilih cover'),
                style: OutlinedButton.styleFrom(shape: const StadiumBorder()),
              ),
              const SizedBox(height: 6),
              const Text(
                'Cover bisa juga diambil dari foto galeri di bawah.',
                style: TextStyle(fontSize: 10.5, color: kMuted),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _galleryPicker() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Expanded(
              child: Text(
                'Galeri foto landing (maks 8)',
                style: TextStyle(fontWeight: FontWeight.w800, color: kInk),
              ),
            ),
            Text(
              '${_gallery.length}/8',
              style: const TextStyle(
                fontSize: 11,
                color: kMuted,
                fontWeight: FontWeight.w700,
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        if (_gallery.isNotEmpty)
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (var i = 0; i < _gallery.length; i++)
                _galleryPhotoCard(i, _gallery[i]),
            ],
          ),
        const SizedBox(height: 8),
        OutlinedButton.icon(
          onPressed: _gallery.length >= 8 ? null : _pickGallery,
          icon: const Icon(Icons.photo_library_outlined),
          label: const Text('Tambah foto'),
          style: OutlinedButton.styleFrom(shape: const StadiumBorder()),
        ),
        if (_isEdit)
          const Padding(
            padding: EdgeInsets.only(top: 6),
            child: Text(
              'Foto lama hanya ditampilkan. Menyimpan perubahan galeri akan mengganti seluruh foto dengan foto baru yang diunggah.',
              style: TextStyle(fontSize: 10, color: kMuted),
            ),
          ),
      ],
    );
  }

  /// Key stabil per foto: caption tidak tertukar saat urutan galeri diubah.
  Widget _galleryPhotoCard(int index, _GalleryPhoto photo) {
    final photoKey = photo.id ?? 'new-${photo.bytes.hashCode}';
    return SizedBox(
      key: ValueKey<String>(photoKey),
      width: 104,
      child: Card(
        margin: EdgeInsets.zero,
        child: Padding(
          padding: const EdgeInsets.all(6),
          child: Column(
            children: [
              Stack(
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(8),
                    child: photo.bytes != null
                        ? Image.memory(
                            photo.bytes!,
                            width: 90,
                            height: 66,
                            fit: BoxFit.cover,
                          )
                        : Container(
                            width: 90,
                            height: 66,
                            color: const Color(0xFFEAF1EA),
                            alignment: Alignment.center,
                            child: const Icon(
                              Icons.image_outlined,
                              color: kDeep,
                            ),
                          ),
                  ),
                  if (photo.isCover)
                    Positioned(
                      left: 4,
                      top: 4,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 5,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: kGold,
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: const Text(
                          'COVER',
                          style: TextStyle(
                            fontSize: 7.5,
                            fontWeight: FontWeight.w900,
                            color: kDeep,
                          ),
                        ),
                      ),
                    ),
                ],
              ),
              TextFormField(
                key: ValueKey<String>('caption-$photoKey'),
                initialValue: photo.caption,
                onChanged: (v) => photo.caption = v,
                decoration: const InputDecoration(
                  hintText: 'Caption',
                  isDense: true,
                  contentPadding: EdgeInsets.symmetric(
                    horizontal: 6,
                    vertical: 4,
                  ),
                ),
                maxLines: 1,
              ),
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  IconButton(
                    icon: const Icon(Icons.arrow_left_rounded, size: 16),
                    onPressed: index == 0
                        ? null
                        : () => _moveGalleryPhoto(index, -1),
                  ),
                  IconButton(
                    icon: const Icon(Icons.star_border_rounded, size: 16),
                    tooltip: 'Jadikan cover',
                    onPressed: () => _setCover(index),
                  ),
                  IconButton(
                    icon: const Icon(Icons.arrow_right_rounded, size: 16),
                    onPressed: index == _gallery.length - 1
                        ? null
                        : () => _moveGalleryPhoto(index, 1),
                  ),
                  IconButton(
                    icon: const Icon(
                      Icons.close_rounded,
                      size: 16,
                      color: Colors.redAccent,
                    ),
                    onPressed: () => _removeGalleryPhoto(index),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
