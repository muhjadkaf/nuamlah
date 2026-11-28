import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import 'package:namlah_shared/namlah_shared.dart'
    show CategoryNode, PartnerPin, ProductSubmission, rupiah, timeAgo;

import '../api_client.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import '../widgets/selection_field.dart';
import 'barcode_scan_screen.dart';

// Tema Lokalmart Studio (meniru Studio repo: dark navy + cyan/warm accent)
const _bg = Color(0xFF050914);
const _panel = Color(0xFF101D33);
const _panel2 = Color(0xFF162640);
const _line = Color(0xFF263854);
const _text = Color(0xFFF4F8FF);
const _muted = Color(0xFF9FB1CE);
const _accent = Color(0xFF56E4FF);
const _accent2 = Color(0xFFA88BFF);
const _warm = Color(0xFFFB923C);
const _ok = Color(0xFF39DC86);
const _warn = Color(0xFFFFD166);
const _err = Color(0xFFFF6473);

InputDecoration _studioInput(
  String label, {
  String? hint,
  String? prefix,
  Widget? suffixIcon,
}) {
  return InputDecoration(
    labelText: label,
    hintText: hint,
    prefixText: prefix,
    suffixIcon: suffixIcon,
    filled: true,
    fillColor: const Color(0xFF091222),
    labelStyle: const TextStyle(color: _muted, fontWeight: FontWeight.w700),
    hintStyle: const TextStyle(
      color: Color(0xFF5B6E93),
      fontWeight: FontWeight.w500,
    ),
    prefixStyle: const TextStyle(color: _accent, fontWeight: FontWeight.w800),
    contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(15),
      borderSide: const BorderSide(color: _line),
    ),
    enabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(15),
      borderSide: const BorderSide(color: _line),
    ),
    focusedBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(15),
      borderSide: const BorderSide(color: _accent, width: 1.6),
    ),
    errorBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(15),
      borderSide: const BorderSide(color: _err, width: 1.2),
    ),
  );
}

/// Survey — app surveyor lapangan gaya Studio.
/// Scan barcode → lookup → foto tampak depan → harga → Kirim → antrean Ratu.
class SurveyScreen extends StatefulWidget {
  const SurveyScreen({super.key, this.scanPrefill});

  /// Hasil resolver QR (atau entity produk/serial) dari aksi `survey_prefill`.
  /// Backend yang menentukan isi field; UI hanya memakai apa yang dikirim.
  final Map<String, dynamic>? scanPrefill;

  @override
  State<SurveyScreen> createState() => _SurveyScreenState();
}

class _SurveyScreenState extends State<SurveyScreen>
    with SingleTickerProviderStateMixin {
  final _banner = BannerCollapseController();
  late final TabController _tab;

  // --- form
  final _name = TextEditingController();
  final _price = TextEditingController();
  final _barcode = TextEditingController();
  final _sku = TextEditingController();
  String _category = '';
  List<String> _categories = const [];
  String _uom = 'Unit';
  final _notes = TextEditingController();
  List<PartnerPin> _stores = const [];
  int? _storePartnerId;
  bool _loadingStores = true;
  String? _storesError;
  bool _submitting = false;
  String _source = 'umkm'; // umkm | mrdiy
  String? _imageDataUri;

  static const _uoms = <String, String>{
    'Unit': 'Unit',
    'pcs': 'pcs',
    'kg': 'kg',
    'liter': 'liter',
    'box': 'box',
    'dus': 'dus',
  };

  // --- riwayat submission saya
  List<ProductSubmission> _mine = const [];
  bool _loadingMine = true;
  String? _mineError;

  /// Edit/tarik submission dilakukan pemiliknya selama masih `pending`.
  /// Backend juga mengizinkan Ratu/admin mengedit submission di koloninya.

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 2, vsync: this);
    _loadStores();
    _loadCategories();
    _loadMine();
    _applyScanPrefill();
  }

  /// Prefill formulir dari hasil scan QR (produk / serial / barcode).
  /// Barcode yang dikenal dipakai `lookupProduct` untuk mengisi nama & SKU;
  /// field lain diambil dari `entity` bila tersedia.
  Future<void> _applyScanPrefill() async {
    final prefill = widget.scanPrefill;
    if (prefill == null) return;
    final entity = prefill['entity'];
    final map = entity is Map
        ? Map<String, dynamic>.from(entity)
        : <String, dynamic>{};

    String text(dynamic value) => value == null ? '' : '$value'.trim();

    var barcode = text(map['barcode']);
    if (barcode.isEmpty) barcode = text(map['defaultCode']);
    if (barcode.isEmpty) barcode = text(map['sku']);
    if (barcode.isEmpty) barcode = text(map['serial']);
    if (barcode.isEmpty) barcode = text(prefill['identityKey']);
    if (barcode.isEmpty) barcode = text(prefill['code']);

    final sku = text(map['sku']).isNotEmpty
        ? text(map['sku'])
        : text(prefill['identityKey']);
    var name = text(map['name']);
    if (name.isEmpty) name = text(map['productName']);
    if (name.isEmpty) name = text(prefill['title']);

    setState(() {
      if (barcode.isNotEmpty) _barcode.text = barcode;
      if (sku.isNotEmpty) _sku.text = sku;
      if (name.isNotEmpty) _name.text = name;
    });

    if (barcode.isEmpty) return;
    try {
      final hit = await context.read<ApiClient>().lookupProduct(barcode);
      if (!mounted || !hit.found || hit.name.isEmpty) return;
      setState(() {
        if (_name.text.trim().isEmpty) _name.text = hit.name;
        if (_sku.text.trim().isEmpty && hit.productId > 0) {
          _sku.text = '${hit.productId}';
        }
      });
    } catch (_) {
      // Barcode baru — Ratu yang menulis nama produk; biarkan prefill apa adanya.
    }
  }

  @override
  void dispose() {
    _banner.dispose();
    _tab.dispose();
    _name.dispose();
    _price.dispose();
    _barcode.dispose();
    _sku.dispose();
    _notes.dispose();
    super.dispose();
  }

  Future<void> _loadStores() async {
    setState(() {
      _loadingStores = true;
      _storesError = null;
    });
    try {
      final koloni = context.read<ApiClient>().identity?.koloniCode ?? '';
      final pins = await context.read<ApiClient>().fetchPins(koloni);
      if (!mounted) return;
      setState(() {
        _stores = pins.where((p) => p.partnerKind == 'umkm').toList();
        if (_stores.length == 1) _storePartnerId = _stores.first.odooId;
        _loadingStores = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _stores = const [];
        _loadingStores = false;
        _storesError = friendlyError(e);
      });
    }
  }

  /// Kategori berasal dari katalog yang sudah ada (backend). Tidak ada
  /// endpoint pembuatan kategori, jadi dropdown ini murni seleksi referensi;
  /// kategori baru otomatis dikenal setelah produk pertamanya dikirim.
  Future<void> _loadCategories() async {
    try {
      final roots = await context.read<ApiClient>().fetchCategoryTree();
      if (!mounted) return;
      final paths = <String>{};
      void collect(List<CategoryNode> nodes) {
        for (final node in nodes) {
          if (node.path.isNotEmpty) paths.add(node.path);
          collect(node.children);
        }
      }

      collect(roots);
      setState(() => _categories = paths.toList()..sort());
    } catch (_) {
      // Biarkan pilihan saat ini tetap tersedia bila katalog belum termuat.
    }
  }

  Future<void> _pickImage(ImageSource source) async {
    try {
      final picked = await ImagePicker().pickImage(
        source: source,
        maxWidth: 1280,
        imageQuality: 82,
        maxHeight: 1280,
      );
      if (picked == null) return;
      final bytes = await picked.readAsBytes();
      final ext = picked.path.split('.').last.toLowerCase();
      final mime = ext == 'png' ? 'png' : (ext == 'webp' ? 'webp' : 'jpeg');
      setState(
        () => _imageDataUri = 'data:image/$mime;base64,${base64Encode(bytes)}',
      );
    } catch (e) {
      debugPrint('Survey: gagal mengambil foto — $e');
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Foto gagal diambil. Silakan coba lagi.'),
          ),
        );
      }
    }
  }

  Future<void> _loadMine() async {
    setState(() {
      _loadingMine = true;
      _mineError = null;
    });
    try {
      final mine = await context.read<ApiClient>().fetchMySubmissions();
      if (!mounted) return;
      setState(() {
        _mine = mine;
        _loadingMine = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _mine = const [];
        _loadingMine = false;
        _mineError = friendlyError(e);
      });
    }
  }

  /// Desimal memakai koma agar parser harga yang sama dengan form baru (titik = ribuan).
  String _priceForEdit(double price) => price == price.roundToDouble()
      ? price.toStringAsFixed(0)
      : price.toStringAsFixed(2).replaceAll('.', ',');

  Future<void> _editSubmission(ProductSubmission submission) async {
    final name = TextEditingController(text: submission.name);
    final price = TextEditingController(text: _priceForEdit(submission.price));
    final notes = TextEditingController(text: submission.notes);
    final payload =
        await showDialog<({String name, double price, String notes})>(
          context: context,
          builder: (dialogContext) => AlertDialog(
            backgroundColor: _panel,
            title: const Text(
              'Edit submission',
              style: TextStyle(
                color: _text,
                fontWeight: FontWeight.w900,
                fontSize: 17,
              ),
            ),
            content: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  TextField(
                    controller: name,
                    style: const TextStyle(color: _text),
                    decoration: _studioInput('Nama produk *'),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: price,
                    style: const TextStyle(
                      color: _text,
                      fontWeight: FontWeight.w800,
                    ),
                    decoration: _studioInput('Harga', prefix: 'Rp '),
                    keyboardType: TextInputType.number,
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: notes,
                    style: const TextStyle(color: _text),
                    decoration: _studioInput('Catatan'),
                    maxLines: 3,
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(dialogContext).pop(),
                child: const Text('Batal', style: TextStyle(color: _muted)),
              ),
              FilledButton(
                onPressed: () {
                  final parsedPrice = double.tryParse(
                    price.text.trim().replaceAll('.', '').replaceAll(',', '.'),
                  );
                  if (name.text.trim().isEmpty ||
                      parsedPrice == null ||
                      parsedPrice < 0) {
                    ScaffoldMessenger.of(dialogContext).showSnackBar(
                      const SnackBar(
                        content: Text(
                          'Nama wajib diisi dan harga harus angka ≥ 0.',
                        ),
                      ),
                    );
                    return;
                  }
                  Navigator.of(dialogContext).pop((
                    name: name.text.trim(),
                    price: parsedPrice,
                    notes: notes.text.trim(),
                  ));
                },
                style: FilledButton.styleFrom(
                  backgroundColor: _accent,
                  foregroundColor: const Color(0xFF06111E),
                ),
                child: const Text('Simpan'),
              ),
            ],
          ),
        );
    name.dispose();
    price.dispose();
    notes.dispose();
    if (payload == null || !mounted) return;
    final result = await context.read<ApiClient>().patchSubmission(
      submission.id,
      'edit',
      edits: {
        'name': payload.name,
        'price': payload.price,
        'notes': payload.notes,
      },
    );
    if (!mounted) return;
    if (!result.ok) {
      _snack(result.error ?? 'Gagal menyimpan perubahan submission.');
      return;
    }
    _snack('Submission #${submission.id} diperbarui.', ok: true);
    await _loadMine();
  }

  Future<void> _withdrawSubmission(ProductSubmission submission) async {
    final reason = TextEditingController();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        backgroundColor: _panel,
        title: const Text(
          'Tarik submission?',
          style: TextStyle(
            color: _text,
            fontWeight: FontWeight.w900,
            fontSize: 17,
          ),
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Submission #${submission.id} · ${submission.name}',
              style: const TextStyle(color: _muted, fontSize: 11),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: reason,
              style: const TextStyle(color: _text),
              decoration: _studioInput('Alasan penarikan *'),
              maxLines: 3,
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Batal', style: TextStyle(color: _muted)),
          ),
          FilledButton(
            onPressed: () {
              if (reason.text.trim().isEmpty) {
                ScaffoldMessenger.of(dialogContext).showSnackBar(
                  const SnackBar(
                    content: Text('Alasan penarikan wajib diisi.'),
                  ),
                );
                return;
              }
              Navigator.of(dialogContext).pop(true);
            },
            style: FilledButton.styleFrom(
              backgroundColor: _err,
              foregroundColor: Colors.white,
            ),
            child: const Text('Tarik'),
          ),
        ],
      ),
    );
    final alasan = reason.text.trim();
    reason.dispose();
    if (confirmed != true || alasan.isEmpty || !mounted) return;
    final result = await context.read<ApiClient>().patchSubmission(
      submission.id,
      'withdraw',
      reason: alasan,
    );
    if (!mounted) return;
    if (!result.ok) {
      _snack(result.error ?? 'Gagal menarik submission.');
      return;
    }
    _snack('Submission #${submission.id} ditarik.', ok: true);
    await _loadMine();
  }

  Future<void> _scanBarcode() async {
    final code = await Navigator.of(context).push<String?>(
      MaterialPageRoute(builder: (_) => const BarcodeScanScreen()),
    );
    if (code == null || !mounted) return;
    setState(() => _barcode.text = code);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        backgroundColor: _panel2,
        content: Text(
          'Barcode terbaca: $code',
          style: const TextStyle(color: _text, fontFamily: 'monospace'),
        ),
      ),
    );
    try {
      final hit = await context.read<ApiClient>().lookupProduct(code);
      if (!mounted) return;
      if (hit.found && hit.name.isNotEmpty) {
        setState(() {
          if (_name.text.trim().isEmpty) _name.text = hit.name;
        });
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: _panel2,
            content: Text(
              'Produk dikenal: ${hit.name}',
              style: const TextStyle(color: _ok),
            ),
            duration: const Duration(seconds: 3),
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            backgroundColor: _panel2,
            content: Text(
              'Barcode baru — Ratu akan menulis nama produk.',
              style: TextStyle(color: _warn),
            ),
            duration: Duration(seconds: 3),
          ),
        );
      }
    } catch (_) {
      /* abaikan — Ratu yang menulis nama bila barcode baru */
    }
    if (!mounted) return;
    await _pickImage(ImageSource.camera);
  }

  Future<void> _submit() async {
    final name = _name.text.trim();
    final hasBarcode = _barcode.text.trim().isNotEmpty;
    final price =
        double.tryParse(
          _price.text.trim().replaceAll('.', '').replaceAll(',', '.'),
        ) ??
        -1;
    if (name.length < 2 && !hasBarcode) {
      _snack('Nama produk wajib diisi (atau scan barcode yang terdaftar).');
      return;
    }
    if (price < 0) {
      _snack('Harga wajib angka ≥ 0.');
      return;
    }
    if (_source == 'mrdiy' && price <= 0) {
      _snack('Harga toko MR DIY wajib diisi (> 0).');
      return;
    }
    if (_source == 'mrdiy' && (_imageDataUri ?? '').isEmpty) {
      _snack('Foto produk wajib — ambil langsung dari MR DIY.');
      return;
    }
    if (_source == 'umkm' && _storePartnerId == null) {
      _snack('Pilih toko UMKM tujuan survey dulu.');
      return;
    }
    setState(() => _submitting = true);
    final isMrDiy = _source == 'mrdiy';
    final result = isMrDiy
        ? await context.read<ApiClient>().submitJastip(
            name: name,
            price: price,
            category: _category.trim(),
            notes: _notes.text.trim(),
            store: 'MR DIY',
            barcode: _barcode.text.trim(),
            image: _imageDataUri,
          )
        : await context.read<ApiClient>().submitProductSurvey(
            name: name,
            price: price,
            storePartnerId: _storePartnerId!,
            barcode: _barcode.text.trim(),
            sku: _sku.text.trim(),
            category: _category.trim(),
            uom: _uom.trim().isEmpty ? 'Unit' : _uom.trim(),
            notes: _notes.text.trim(),
            image: _imageDataUri,
          );
    if (!mounted) return;
    setState(() => _submitting = false);
    if (result.ok) {
      _snack(
        'Terkirim ke antrean Ratu${result.id != null ? ' (#${result.id})' : ''}.',
        ok: true,
      );
      _name.clear();
      _price.clear();
      _barcode.clear();
      _sku.clear();
      _category = '';
      _uom = 'Unit';
      _notes.clear();
      _imageDataUri = null;
      await _loadMine();
      if (mounted) setState(() => _tab.index = 1);
    } else {
      _snack(result.error ?? 'Submission gagal dikirim.');
    }
  }

  void _snack(String message, {bool ok = false}) =>
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: _panel2,
          content: Text(message, style: TextStyle(color: ok ? _ok : _err)),
        ),
      );

  Future<void> _refresh() async {
    if (_tab.index == 0) {
      await _loadStores();
    } else {
      await _loadMine();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: _bg,
      body: SafeArea(
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              pageTitle: 'Survey',
              onBack: () => Navigator.of(context).maybePop(),
            ),
            // --- Hero heading strip
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 10, 16, 6),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'SURVEY LAPANGAN',
                          style: TextStyle(
                            color: _muted,
                            fontSize: 9.5,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 2.4,
                          ),
                        ),
                        const SizedBox(height: 4),
                        const Text(
                          'Scan. Foto. Kirim.',
                          style: TextStyle(
                            color: _text,
                            fontSize: 23,
                            fontWeight: FontWeight.w900,
                            letterSpacing: -0.6,
                            height: 1,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 5,
                    ),
                    decoration: BoxDecoration(
                      color: _warm.withValues(alpha: 0.15),
                      border: Border.all(color: _warm.withValues(alpha: 0.6)),
                      borderRadius: BorderRadius.circular(999),
                    ),
                    child: const Text(
                      'BETA',
                      style: TextStyle(
                        color: _warm,
                        fontSize: 9,
                        fontWeight: FontWeight.w900,
                        letterSpacing: 1.8,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            // --- Studio-style segmented tabs
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
              child: Container(
                padding: const EdgeInsets.all(4),
                decoration: BoxDecoration(
                  color: _panel,
                  borderRadius: BorderRadius.circular(17),
                  border: Border.all(color: _line),
                ),
                child: Row(
                  children: [_tabPill(0, 'Produk Baru'), _tabPill(1, 'Saya')],
                ),
              ),
            ),
            // --- Tabs
            Expanded(
              child: TabBarView(
                controller: _tab,
                children: [_buildForm(), _buildMine()],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _tabPill(int index, String label) {
    final selected = _tab.index == index;
    return Expanded(
      child: GestureDetector(
        onTap: () => setState(() => _tab.index = index),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
          padding: const EdgeInsets.symmetric(vertical: 10),
          decoration: BoxDecoration(
            gradient: selected
                ? const LinearGradient(colors: [_accent, _accent2])
                : null,
            borderRadius: BorderRadius.circular(13),
          ),
          child: Center(
            child: Text(
              label,
              style: TextStyle(
                fontWeight: FontWeight.w900,
                fontSize: 12,
                color: selected ? const Color(0xFF06111E) : _muted,
                letterSpacing: 0.2,
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildForm() {
    final isMrDiy = _source == 'mrdiy';
    return RefreshIndicator(
      onRefresh: _refresh,
      color: _accent,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 4, 14, 26),
        children: [
          // Sumber: UMKM koloni atau MR DIY (harga toko via jasa titip)
          Container(
            padding: const EdgeInsets.all(4),
            decoration: BoxDecoration(
              color: _panel,
              borderRadius: BorderRadius.circular(17),
              border: Border.all(color: _line),
            ),
            child: Row(
              children: [
                Expanded(
                  child: ChoiceChip(
                    label: const Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.storefront_rounded, size: 15),
                        SizedBox(width: 6),
                        Text(
                          'UMKM KOLONI',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            fontSize: 11,
                            letterSpacing: 1,
                          ),
                        ),
                      ],
                    ),
                    selected: !isMrDiy,
                    onSelected: (_) => setState(() => _source = 'umkm'),
                    selectedColor: _accent,
                    labelStyle: TextStyle(
                      color: !isMrDiy ? const Color(0xFF06111E) : _text,
                    ),
                    side: BorderSide.none,
                    backgroundColor: const Color(0xFF091222),
                    padding: const EdgeInsets.symmetric(vertical: 11),
                  ),
                ),
                const SizedBox(width: 6),
                Expanded(
                  child: ChoiceChip(
                    label: const Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.shopping_bag_rounded, size: 15),
                        SizedBox(width: 6),
                        Text(
                          'MR DIY',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            fontSize: 11,
                            letterSpacing: 1,
                          ),
                        ),
                      ],
                    ),
                    selected: isMrDiy,
                    onSelected: (_) => setState(() => _source = 'mrdiy'),
                    selectedColor: _warm,
                    labelStyle: TextStyle(
                      color: isMrDiy ? const Color(0xFF1B1204) : _text,
                    ),
                    side: BorderSide.none,
                    backgroundColor: const Color(0xFF091222),
                    padding: const EdgeInsets.symmetric(vertical: 11),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          // Info capsule
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: [
                  _panel2.withValues(alpha: 0.9),
                  _panel.withValues(alpha: 0.9),
                ],
              ),
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: _accent.withValues(alpha: 0.28)),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Padding(
                  padding: EdgeInsets.only(top: 1),
                  child: Icon(
                    Icons.info_outline_rounded,
                    size: 15,
                    color: _accent,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    isMrDiy
                        ? 'Harga MR DIY tidak dipublikasi di internet. Isi nama, harga rak, kategori & foto apa adanya — Ratu menerbitkan ke Katalog Jastip.'
                        : 'Masuk antrean Validasi Produk Ratu. Produk terbit setelah disetujui & masuk katalog koloni.',
                    style: const TextStyle(
                      fontSize: 11,
                      color: _text,
                      height: 1.4,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          if (!isMrDiy) ...[
            Text(
              'TOKO SURVEI',
              style: const TextStyle(
                color: _muted,
                fontSize: 9,
                fontWeight: FontWeight.w800,
                letterSpacing: 1.6,
              ),
            ),
            const SizedBox(height: 6),
            if (_loadingStores)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 20),
                child: Center(child: CircularProgressIndicator(color: _accent)),
              )
            else if (_storesError != null)
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: _panel,
                  borderRadius: BorderRadius.circular(15),
                  border: Border.all(color: _err.withValues(alpha: 0.5)),
                ),
                child: Text(
                  _storesError!,
                  style: const TextStyle(color: _err, fontSize: 12),
                ),
              )
            else if (_stores.isEmpty)
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: _panel,
                  borderRadius: BorderRadius.circular(15),
                  border: Border.all(color: _line),
                ),
                child: const Text(
                  'Belum ada toko UMKM terdaftar di koloni ini. Minta Ratu mendaftarkan UMKM dulu.',
                  style: TextStyle(color: _muted, fontSize: 12, height: 1.4),
                ),
              )
            else
              DropdownButtonFormField<int>(
                key: ValueKey(
                  'stores-${_stores.length}-${_storePartnerId ?? 'none'}',
                ),
                initialValue: _storePartnerId,
                dropdownColor: _panel2,
                icon: const Icon(Icons.expand_more_rounded, color: _accent),
                decoration: _studioInput('Toko UMKM tujuan *'),
                isExpanded: true,
                selectedItemBuilder: (context) => [
                  for (final store in _stores)
                    Text(
                      store.name,
                      style: const TextStyle(color: _text),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                ],
                items: [
                  for (final store in _stores)
                    DropdownMenuItem(
                      value: store.odooId,
                      child: Text(
                        store.name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(color: _text),
                      ),
                    ),
                ],
                onChanged: (v) => setState(() => _storePartnerId = v),
              ),
            const SizedBox(height: 12),
          ],
          Text(
            'PRODUK',
            style: const TextStyle(
              color: _muted,
              fontSize: 9,
              fontWeight: FontWeight.w800,
              letterSpacing: 1.6,
            ),
          ),
          const SizedBox(height: 6),
          TextField(
            controller: _name,
            style: const TextStyle(color: _text),
            decoration: _studioInput(
              'Nama produk *',
              hint: 'mis. Kopi Selasih 250g',
            ),
            textInputAction: TextInputAction.next,
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                flex: 2,
                child: TextField(
                  controller: _price,
                  style: const TextStyle(
                    color: _text,
                    fontWeight: FontWeight.w800,
                  ),
                  decoration: _studioInput('Harga *', prefix: 'Rp '),
                  keyboardType: TextInputType.number,
                  textInputAction: TextInputAction.next,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: SelectionField<String>(
                  label: 'Satuan',
                  decoration: _studioInput('Satuan'),
                  value: _uom,
                  emptyLabel: null,
                  options: [
                    for (final entry in _uoms.entries)
                      SelectionOption<String>(
                        value: entry.key,
                        label: entry.value,
                      ),
                  ],
                  currentLabel: _uom,
                  onChanged: (value) => setState(() => _uom = value ?? 'Unit'),
                ),
              ),
            ],
          ),
          SelectionField<String>(
            label: 'Kategori',
            decoration: _studioInput('Kategori'),
            value: _category.isEmpty ? null : _category,
            options: [
              for (final path in _categories)
                SelectionOption<String>(value: path, label: path),
            ],
            currentLabel: _category,
            onChanged: (value) => setState(() => _category = value ?? ''),
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _barcode,
                  onChanged: (_) => setState(() {}),
                  style: const TextStyle(
                    color: _text,
                    fontFamily: 'monospace',
                    letterSpacing: 1.1,
                  ),
                  decoration: _studioInput('Barcode', hint: 'Scan atau ketik'),
                  textInputAction: TextInputAction.next,
                ),
              ),
              const SizedBox(width: 10),
              Material(
                color: _accent,
                borderRadius: BorderRadius.circular(16),
                clipBehavior: Clip.antiAlias,
                child: InkWell(
                  onTap: _scanBarcode,
                  child: const SizedBox(
                    width: 52,
                    height: 52,
                    child: Icon(
                      Icons.qr_code_scanner_rounded,
                      color: Color(0xFF06111E),
                      size: 26,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: TextField(
                  controller: _sku,
                  style: const TextStyle(color: _text),
                  decoration: _studioInput('SKU'),
                  textInputAction: TextInputAction.next,
                ),
              ),
            ],
          ),
          if (_barcode.text.trim().isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(
                'Barcode terisi — nama diisi otomatis bila pernah terdaftar; jika baru, Ratu menulis nama.',
                style: const TextStyle(
                  fontSize: 10,
                  color: _muted,
                  height: 1.35,
                ),
              ),
            ),
          const SizedBox(height: 10),
          TextField(
            controller: _notes,
            style: const TextStyle(color: _text),
            decoration: _studioInput(
              'Catatan',
              hint: 'Kondisi stok, kemasan, asal produk…',
            ),
            maxLines: 3,
          ),
          const SizedBox(height: 12),
          // Foto produk
          Text(
            'FOTO PRODUK',
            style: const TextStyle(
              color: _muted,
              fontSize: 9,
              fontWeight: FontWeight.w800,
              letterSpacing: 1.6,
            ),
          ),
          const SizedBox(height: 6),
          if (_imageDataUri == null)
            Row(
              children: [
                Expanded(
                  child: _studioOutlineButton(
                    icon: Icons.photo_camera_rounded,
                    label: 'Kamera',
                    onTap: () => _pickImage(ImageSource.camera),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _studioOutlineButton(
                    icon: Icons.photo_library_rounded,
                    label: 'Galeri',
                    onTap: () => _pickImage(ImageSource.gallery),
                  ),
                ),
              ],
            )
          else
            Stack(
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(17),
                  child: Image.memory(
                    base64Decode(_imageDataUri!.split(',').last),
                    height: 180,
                    width: double.infinity,
                    fit: BoxFit.cover,
                  ),
                ),
                Positioned(
                  top: 8,
                  right: 8,
                  child: Material(
                    color: Colors.black54,
                    borderRadius: BorderRadius.circular(12),
                    clipBehavior: Clip.antiAlias,
                    child: IconButton(
                      onPressed: () => setState(() => _imageDataUri = null),
                      icon: const Icon(
                        Icons.close_rounded,
                        color: Colors.white,
                      ),
                      tooltip: 'Hapus foto',
                    ),
                  ),
                ),
              ],
            ),
          const SizedBox(height: 16),
          Material(
            borderRadius: BorderRadius.circular(17),
            clipBehavior: Clip.antiAlias,
            child: InkWell(
              onTap: _submitting ? null : _submit,
              child: Container(
                height: 56,
                decoration: const BoxDecoration(
                  gradient: LinearGradient(colors: [_accent, _accent2]),
                ),
                alignment: Alignment.center,
                child: _submitting
                    ? const SizedBox(
                        width: 22,
                        height: 22,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Color(0xFF06111E),
                        ),
                      )
                    : const Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.send_rounded,
                            size: 19,
                            color: Color(0xFF06111E),
                          ),
                          SizedBox(width: 10),
                          Text(
                            'KIRIM UNTUK VALIDASI',
                            style: TextStyle(
                              color: Color(0xFF06111E),
                              fontWeight: FontWeight.w900,
                              letterSpacing: 1.2,
                            ),
                          ),
                        ],
                      ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _studioOutlineButton({
    required IconData icon,
    required String label,
    required VoidCallback onTap,
  }) {
    return Material(
      color: _panel2,
      borderRadius: BorderRadius.circular(15),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 13),
          alignment: Alignment.center,
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, size: 18, color: _accent),
              const SizedBox(width: 8),
              Text(
                label,
                style: const TextStyle(
                  color: _text,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildMine() {
    if (_loadingMine) {
      return const Center(child: CircularProgressIndicator(color: _accent));
    }
    if (_mineError != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.cloud_off_rounded, size: 40, color: _muted),
              const SizedBox(height: 10),
              Text(
                _mineError!,
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 12, color: _muted),
              ),
              const SizedBox(height: 14),
              SizedBox(
                height: 40,
                child: Material(
                  color: _panel2,
                  borderRadius: BorderRadius.circular(12),
                  clipBehavior: Clip.antiAlias,
                  child: InkWell(
                    onTap: _loadMine,
                    child: const Center(
                      child: Text(
                        'Muat ulang',
                        style: TextStyle(
                          color: _accent,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      );
    }
    if (_mine.isEmpty) {
      return ListView(
        children: const [
          SizedBox(height: 70),
          EmptyState(
            icon: '🧭',
            title: 'Belum ada submission',
            description:
                'Produk hasil survey Anda akan tampil di sini setelah dikirim.',
          ),
        ],
      );
    }
    return RefreshIndicator(
      onRefresh: _loadMine,
      color: _accent,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(14, 6, 14, 26),
        itemCount: _mine.length,
        separatorBuilder: (_, __) => const SizedBox(height: 10),
        itemBuilder: (context, i) {
          final s = _mine[i];
          final (label, color) = switch (s.status) {
            'pending' => ('Menunggu Validasi', _warn),
            'approved' || 'published' => ('Terbit', _ok),
            'rejected' => ('Ditolak', _err),
            _ => (s.status, _muted),
          };
          return Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: _panel,
              borderRadius: BorderRadius.circular(17),
              border: Border.all(color: _line),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 48,
                      height: 48,
                      alignment: Alignment.center,
                      decoration: BoxDecoration(
                        color: _panel2,
                        borderRadius: BorderRadius.circular(13),
                        border: Border.all(color: _line),
                      ),
                      child: const Icon(
                        Icons.inventory_2_rounded,
                        size: 23,
                        color: _accent,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            s.name,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontWeight: FontWeight.w800,
                              fontSize: 12.5,
                              color: _text,
                              height: 1.3,
                            ),
                          ),
                          if (s.storeName.isNotEmpty)
                            Text(
                              s.storeName,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontSize: 10.5,
                                color: _muted,
                              ),
                            ),
                          const SizedBox(height: 2),
                          Text(
                            '${rupiah(s.price)} · ${timeAgo(s.createdAt)}',
                            style: const TextStyle(
                              fontSize: 9.5,
                              color: _muted,
                              fontFamily: 'monospace',
                            ),
                          ),
                          if (s.status == 'rejected' &&
                              s.rejectionReason.isNotEmpty)
                            Text(
                              'Alasan ditolak: ${s.rejectionReason}',
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 10, color: _err),
                            ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 9,
                        vertical: 5,
                      ),
                      decoration: BoxDecoration(
                        color: color.withValues(alpha: 0.16),
                        border: Border.all(color: color.withValues(alpha: 0.6)),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        label.toUpperCase(),
                        style: TextStyle(
                          color: color,
                          fontSize: 8,
                          fontWeight: FontWeight.w800,
                          letterSpacing: 0.8,
                        ),
                      ),
                    ),
                  ],
                ),
                if (s.status == 'pending') ...[
                  const SizedBox(height: 10),
                  const Divider(color: _line, height: 1),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: _submissionAction(
                          icon: Icons.edit_rounded,
                          label: 'Edit',
                          color: _accent,
                          onTap: () => _editSubmission(s),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: _submissionAction(
                          icon: Icons.undo_rounded,
                          label: 'Tarik',
                          color: _err,
                          onTap: () => _withdrawSubmission(s),
                        ),
                      ),
                    ],
                  ),
                ],
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _submissionAction({
    required IconData icon,
    required String label,
    required Color color,
    required VoidCallback onTap,
  }) {
    return Material(
      color: _panel2,
      borderRadius: BorderRadius.circular(13),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 9),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, size: 15, color: color),
              const SizedBox(width: 6),
              Text(
                label,
                style: TextStyle(
                  color: color,
                  fontSize: 11,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
