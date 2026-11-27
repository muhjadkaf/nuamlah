import 'dart:async';

import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../widgets/hero_banner.dart';
import '../models.dart';
import '../widgets/empty_state.dart';
import '../widgets/selection_field.dart';
import 'create_koloni_screen.dart';

// Tema Lokalmart Studio (dark navy + cyan/warm) — konsisten dengan survey_screen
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
const _err = Color(0xFFFF6473);


InputDecoration _studioInput(String label, {String? hint, Widget? suffix}) {
  return InputDecoration(
    labelText: label,
    hintText: hint,
    suffixIcon: suffix,
    filled: true,
    fillColor: const Color(0xFF091222),
    labelStyle: const TextStyle(color: _muted, fontWeight: FontWeight.w700),
    hintStyle: const TextStyle(color: Color(0xFF5B6E93), fontWeight: FontWeight.w500),
    contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
    border: OutlineInputBorder(borderRadius: BorderRadius.circular(15), borderSide: const BorderSide(color: _line)),
    enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(15), borderSide: const BorderSide(color: _line)),
    focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(15), borderSide: const BorderSide(color: _accent, width: 1.6)),
  );
}

/// Toko — daftar UMKM koloni + pendaftaran toko baru (Ratu/admin).
class TokoScreen extends StatefulWidget {
  const TokoScreen({super.key});

  @override
  State<TokoScreen> createState() => _TokoScreenState();
}

class _TokoScreenState extends State<TokoScreen> with SingleTickerProviderStateMixin {
  final _banner = BannerCollapseController();
  late final TabController _tab;

  // --- daftar
  List<PartnerPin> _stores = const [];
  bool _loading = true;
  String? _error;

  // --- form
  final _name = TextEditingController();
  final _phone = TextEditingController();
  late String _koloniCode = '';
  List<ColonyOption> _colonies = const [];
  final _street = TextEditingController();
  final _openHours = TextEditingController();
  final _semutId = TextEditingController();
  final _notes = TextEditingController();
  double? _lat;
  double? _lng;
  bool _saving = false;

  // --- kelola profil toko (admin/Ratu)
  int? _managePartnerId;
  List<({int partnerId, String name, String semutId, String koloniCode})>
  _partners = const [];
  bool _creatingForSelection = false;
  OwnStore? _managedStore;
  bool _loadingManagedStore = false;
  bool _savingManaged = false;

  /// Hanya Ratu/admin yang boleh mengelola profil toko lintas partner.
  bool get _isManager {
    final role = context.read<ApiClient>().identity?.roleCode?.toLowerCase() ?? '';
    return role == 'admin' || role == 'ratu';
  }

  /// Partner ID opsional: kosong = toko milik sesi saat ini.
  int? _targetPartnerId() => _managePartnerId;

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 2, vsync: this);
    _koloniCode = context.read<ApiClient>().identity?.koloniCode ?? '';
    _load();
    _loadColonies();
    if (_isManager) {
      _loadManagedStore();
      _loadPartners();
    }
  }

  @override
  void dispose() {
    _banner.dispose();
    _tab.dispose();
    _name.dispose();
    _phone.dispose();
    _street.dispose();
    _openHours.dispose();
    _semutId.dispose();
    _notes.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final koloni = _koloniCode.trim();
      final pins = await context.read<ApiClient>().fetchPins(koloni);
      if (!mounted) return;
      setState(() {
        _stores = pins.where((p) => p.partnerKind.toLowerCase() == 'umkm').toList();
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _stores = const [];
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  String friendlyError(Object e) => 'Gagal memuat daftar toko.';

  Future<void> _loadColonies() async {
    try {
      final page = await context.read<ApiClient>().fetchColonies(limit: 200);
      if (!mounted) return;
      setState(() => _colonies = page.colonies);
    } catch (_) {
      // Koloni sesi tetap tersedia sebagai opsi tunggal.
    }
  }

  Future<void> _loadPartners() async {
    try {
      final rows = await context.read<ApiClient>().fetchUmkmPartners(
            koloniCode: _koloniCode.trim().isEmpty ? null : _koloniCode.trim(),
          );
      if (!mounted) return;
      setState(() => _partners = rows);
    } catch (_) {
      // Daftar toko dari fetchPins tetap dipakai sebagai fallback.
    }
  }

  Future<String?> _createKoloni() async {
    final code = await Navigator.of(context).push<String>(
      MaterialPageRoute(
        builder: (_) => const CreateKoloniScreen(selectionMode: true),
      ),
    );
    if (code == null || !mounted) return code;
    setState(() {
      _koloniCode = code;
      _colonies = [
        ..._colonies.where((c) => c.koloniCode != code),
        ColonyOption(id: 0, name: code, koloniCode: code),
      ];
    });
    await _load();
    return code;
  }

  /// Buka form "Tambah Toko" yang sudah ada, lalu pilih hasilnya otomatis.
  Future<int?> _createPartner() async {
    setState(() => _creatingForSelection = true);
    _tab.index = 1;
    return null;
  }

  Future<Position?> _currentPosition() async {
    try {
      final serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        _snack('GPS perangkat mati. Aktifkan lalu coba lagi.');
        return null;
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) {
        _snack('Izin lokasi ditolak.');
        return null;
      }
      return await Geolocator.getCurrentPosition(locationSettings: const LocationSettings(accuracy: LocationAccuracy.high));
    } catch (_) {
      _snack('Gagal mengambil lokasi.');
      return null;
    }
  }

  Future<void> _useCurrentLocation() async {
    final pos = await _currentPosition();
    if (pos == null || !mounted) return;
    setState(() {
      _lat = pos.latitude;
      _lng = pos.longitude;
    });
    _snack('Lokasi terpasang: ${pos.latitude.toStringAsFixed(5)}, ${pos.longitude.toStringAsFixed(5)}', ok: true);
  }

  Future<void> _loadManagedStore({bool force = false}) async {
    if (!_isManager) return;
    final partnerId = _targetPartnerId();
    setState(() => _loadingManagedStore = true);
    try {
      final store = await context.read<ApiClient>().fetchStore(force: force, partnerId: partnerId);
      if (!mounted) return;
      setState(() {
        _managedStore = store;
        _loadingManagedStore = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _loadingManagedStore = false);
      _snack('Gagal memuat profil toko.');
    }
  }

  Future<void> _showEditProfile() async {
    final store = _managedStore;
    if (store == null) {
      _snack('Muat profil toko terlebih dahulu.');
      return;
    }
    final name = TextEditingController(text: store.name);
    final phone = TextEditingController(text: store.phone);
    final street = TextEditingController(text: store.street);
    final openHours = TextEditingController(text: store.openHours);
    final description = TextEditingController(text: store.storeDescription);
    final payload = await showDialog<({String name, String phone, String street, String openHours, String description})>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        backgroundColor: _panel,
        title: const Text('Edit profil toko', style: TextStyle(color: _text, fontWeight: FontWeight.w900, fontSize: 17)),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(controller: name, style: const TextStyle(color: _text), decoration: _studioInput('Nama toko *')),
              const SizedBox(height: 10),
              TextField(controller: phone, style: const TextStyle(color: _text), decoration: _studioInput('Telepon / WA')),
              const SizedBox(height: 10),
              TextField(controller: street, style: const TextStyle(color: _text), decoration: _studioInput('Alamat')),
              const SizedBox(height: 10),
              TextField(controller: openHours, style: const TextStyle(color: _text), decoration: _studioInput('Jam buka')),
              const SizedBox(height: 10),
              TextField(controller: description, style: const TextStyle(color: _text), decoration: _studioInput('Deskripsi toko'), maxLines: 3),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(dialogContext).pop(), child: const Text('Batal', style: TextStyle(color: _muted))),
          FilledButton(
            onPressed: () {
              if (name.text.trim().length < 3) {
                ScaffoldMessenger.of(dialogContext).showSnackBar(const SnackBar(content: Text('Nama toko minimal 3 karakter.')));
                return;
              }
              Navigator.of(dialogContext).pop((
                name: name.text.trim(),
                phone: phone.text.trim(),
                street: street.text.trim(),
                openHours: openHours.text.trim(),
                description: description.text.trim(),
              ));
            },
            style: FilledButton.styleFrom(backgroundColor: _accent, foregroundColor: const Color(0xFF06111E)),
            child: const Text('Simpan'),
          ),
        ],
      ),
    );
    name.dispose();
    phone.dispose();
    street.dispose();
    openHours.dispose();
    description.dispose();
    if (payload == null || !mounted) return;
    final partnerId = _targetPartnerId();
    setState(() => _savingManaged = true);
    final error = await context.read<ApiClient>().updateStore(
          name: payload.name,
          phone: payload.phone,
          street: payload.street,
          openHours: payload.openHours,
          storeDescription: payload.description,
          partnerId: partnerId,
        );
    if (!mounted) return;
    setState(() => _savingManaged = false);
    if (error == null) {
      _snack('Profil toko diperbarui.', ok: true);
      await _loadManagedStore(force: true);
      await _load();
    } else {
      _snack(error);
    }
  }

  Future<void> _showUpdateLocation() async {
    final store = _managedStore;
    final latitude = TextEditingController(text: store?.latitude?.toStringAsFixed(6) ?? '');
    final longitude = TextEditingController(text: store?.longitude?.toStringAsFixed(6) ?? '');
    final payload = await showDialog<({double latitude, double longitude})>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (ctx, setLocalState) => AlertDialog(
          backgroundColor: _panel,
          title: const Text('Perbarui lokasi toko', style: TextStyle(color: _text, fontWeight: FontWeight.w900, fontSize: 17)),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(controller: latitude, style: const TextStyle(color: _text, fontFamily: 'monospace'), decoration: _studioInput('Latitude'), keyboardType: TextInputType.numberWithOptions(decimal: true, signed: true)),
              const SizedBox(height: 10),
              TextField(controller: longitude, style: const TextStyle(color: _text, fontFamily: 'monospace'), decoration: _studioInput('Longitude'), keyboardType: TextInputType.numberWithOptions(decimal: true, signed: true)),
              const SizedBox(height: 10),
              Material(
                color: _panel2,
                borderRadius: BorderRadius.circular(15),
                clipBehavior: Clip.antiAlias,
                child: InkWell(
                  onTap: () async {
                    final pos = await _currentPosition();
                    if (pos == null) return;
                    setLocalState(() {
                      latitude.text = pos.latitude.toStringAsFixed(6);
                      longitude.text = pos.longitude.toStringAsFixed(6);
                    });
                  },
                  child: const Padding(
                    padding: EdgeInsets.symmetric(vertical: 12),
                    child: Row(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.my_location_rounded, size: 18, color: _accent), SizedBox(width: 8), Text('Ambil lokasi saya', style: TextStyle(color: _text, fontWeight: FontWeight.w800))]),
                  ),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Batal', style: TextStyle(color: _muted))),
            FilledButton(
              onPressed: () {
                final lat = double.tryParse(latitude.text.trim());
                final lng = double.tryParse(longitude.text.trim());
                if (lat == null || lng == null || lat.abs() > 90 || lng.abs() > 180) {
                  ScaffoldMessenger.of(ctx).showSnackBar(const SnackBar(content: Text('Koordinat tidak valid.')));
                  return;
                }
                Navigator.of(ctx).pop((latitude: lat, longitude: lng));
              },
              style: FilledButton.styleFrom(backgroundColor: _accent, foregroundColor: const Color(0xFF06111E)),
              child: const Text('Simpan'),
            ),
          ],
        ),
      ),
    );
    latitude.dispose();
    longitude.dispose();
    if (payload == null || !mounted) return;
    final partnerId = _targetPartnerId();
    setState(() => _savingManaged = true);
    final error = await context.read<ApiClient>().updateStoreLocation(payload.latitude, payload.longitude, partnerId: partnerId);
    if (!mounted) return;
    setState(() => _savingManaged = false);
    if (error == null) {
      _snack('Lokasi toko diperbarui.', ok: true);
      await _loadManagedStore(force: true);
      await _load();
    } else {
      _snack(error);
    }
  }

  Future<void> _submit() async {
    final name = _name.text.trim();
    final phone = _phone.text.trim();
    final koloni = _koloniCode.trim();
    if (name.length < 3) {
      _snack('Nama toko minimal 3 karakter.');
      return;
    }
    if (phone.length < 5) {
      _snack('Nomor telepon/WA wajib diisi.');
      return;
    }
    if (koloni.length < 5) {
      _snack('Kode koloni tidak valid.');
      return;
    }
    setState(() => _saving = true);
    final result = await context.read<ApiClient>().createUmkmStore(
          businessName: name,
          phone: phone,
          koloniCode: koloni,
          street: _street.text.trim(),
          openHours: _openHours.text.trim(),
          storeDescription: _notes.text.trim(),
          semutId: _semutId.text.trim(),
          latitude: _lat ?? 0,
          longitude: _lng ?? 0,
        );
    if (!mounted) return;
    setState(() => _saving = false);
    if (result.ok) {
      _snack('Toko "$name" terdaftar di $koloni.', ok: true);
      final createdPartnerId = result.partnerId;
      _name.clear();
      _phone.clear();
      _street.clear();
      _openHours.clear();
      _semutId.clear();
      _notes.clear();
      setState(() {
        _lat = null;
        _lng = null;
        if (_creatingForSelection && createdPartnerId != null) {
          _managePartnerId = createdPartnerId;
        }
        _creatingForSelection = false;
        _tab.index = 0;
      });
      await _load();
      await _loadPartners();
      if (_isManager) await _loadManagedStore(force: true);
    } else {
      _snack(result.error ?? 'Gagal mendaftarkan toko.');
    }
  }

  void _snack(String message, {bool ok = false}) => ScaffoldMessenger.of(context).showSnackBar(SnackBar(backgroundColor: _panel2, content: Text(message, style: TextStyle(color: ok ? _ok : _err, fontWeight: FontWeight.w600))));

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: _bg,
      body: SafeArea(
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              pageTitle: 'Toko',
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
                        const Text('UMKM KOLONI', style: TextStyle(color: _muted, fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 2.4)),
                        const SizedBox(height: 4),
                        const Text('Toko Semut.', style: TextStyle(color: _text, fontSize: 23, fontWeight: FontWeight.w900, letterSpacing: -0.6, height: 1)),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(color: _accent.withValues(alpha: 0.14), border: Border.all(color: _accent.withValues(alpha: 0.5)), borderRadius: BorderRadius.circular(999)),
                    child: Text('${_stores.length} toko', style: const TextStyle(color: _accent, fontSize: 10, fontWeight: FontWeight.w900, letterSpacing: 1.1)),
                  ),
                ],
              ),
            ),
            // --- Tabs
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
              child: Container(
                padding: const EdgeInsets.all(4),
                decoration: BoxDecoration(color: _panel, borderRadius: BorderRadius.circular(17), border: Border.all(color: _line)),
                child: Row(
                  children: [
                    _tabPill(0, 'Daftar Toko'),
                    _tabPill(1, 'Tambah Toko'),
                  ],
                ),
              ),
            ),
            Expanded(
              child: TabBarView(
                controller: _tab,
                children: [_buildList(), _buildForm()],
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
          decoration: BoxDecoration(gradient: selected ? const LinearGradient(colors: [_accent, _accent2]) : null, borderRadius: BorderRadius.circular(13)),
          child: Center(child: Text(label, style: TextStyle(fontWeight: FontWeight.w900, fontSize: 12, color: selected ? const Color(0xFF06111E) : _muted, letterSpacing: 0.2))),
        ),
      ),
    );
  }

  Widget _buildList() {
    return Column(
      children: [
        if (_isManager) _managerPanel(),
        Expanded(child: _buildStoreList()),
      ],
    );
  }

  Widget _managerPanel() {
    final store = _managedStore;
    return Container(
      margin: const EdgeInsets.fromLTRB(14, 4, 14, 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: _panel, borderRadius: BorderRadius.circular(17), border: Border.all(color: _accent.withValues(alpha: 0.3))),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(children: [Icon(Icons.admin_panel_settings_rounded, size: 15, color: _accent), SizedBox(width: 8), Text('KELOLA TOKO · ADMIN/RATU', style: TextStyle(color: _accent, fontSize: 9, fontWeight: FontWeight.w900, letterSpacing: 1.4))]),
          const SizedBox(height: 8),
          SelectionField<int>(
            label: 'Toko target (opsional)',
            decoration: _studioInput('Toko target (opsional)', hint: 'Kosong = toko sesi ini'),
            value: _managePartnerId,
            options: [
              for (final partner in _partners)
                SelectionOption<int>(
                  value: partner.partnerId,
                  label: partner.name.isEmpty ? '#${partner.partnerId}' : partner.name,
                  subtitle: partner.semutId.isEmpty ? null : partner.semutId,
                ),
              for (final store in _stores)
                if (!_partners.any((p) => p.partnerId == store.odooId))
                  SelectionOption<int>(
                    value: store.odooId,
                    label: store.name.isEmpty ? '#${store.odooId}' : store.name,
                  ),
            ],
            currentLabel: _managePartnerId == null ? null : 'Toko #$_managePartnerId',
            createLabel: '+ Daftarkan toko baru',
            onChanged: (value) {
              setState(() => _managePartnerId = value);
              _loadManagedStore();
            },
            onCreate: _createPartner,
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: _managerButton(icon: Icons.edit_rounded, label: 'Edit profil toko', onTap: _savingManaged ? null : _showEditProfile),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _managerButton(icon: Icons.location_on_rounded, label: 'Perbarui lokasi', onTap: _savingManaged ? null : _showUpdateLocation),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: Text(
                  _loadingManagedStore
                      ? 'Memuat profil toko…'
                      : store == null
                          ? 'Profil toko belum tersedia.'
                          : '${store.name} · #${store.partnerId}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: _muted, fontSize: 10, fontFamily: 'monospace'),
                ),
              ),
              InkWell(
                onTap: _loadingManagedStore ? null : () => _loadManagedStore(force: true),
                child: const Padding(padding: EdgeInsets.symmetric(horizontal: 6, vertical: 4), child: Text('Muat ulang', style: TextStyle(color: _accent, fontSize: 10, fontWeight: FontWeight.w800))),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _managerButton({required IconData icon, required String label, required VoidCallback? onTap}) {
    return Material(
      color: _panel2,
      borderRadius: BorderRadius.circular(14),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 11, horizontal: 6),
          child: Row(mainAxisSize: MainAxisSize.min, mainAxisAlignment: MainAxisAlignment.center, children: [Icon(icon, size: 16, color: _accent), const SizedBox(width: 6), Expanded(child: Text(label, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: _text, fontSize: 10.5, fontWeight: FontWeight.w800)))]),
        ),
      ),
    );
  }

  Widget _buildStoreList() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: _accent));
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            const Icon(Icons.cloud_off_rounded, size: 40, color: _muted),
            const SizedBox(height: 10),
            Text(_error!, style: const TextStyle(color: _muted, fontSize: 12)),
            const SizedBox(height: 14),
            Material(color: _panel2, borderRadius: BorderRadius.circular(12), clipBehavior: Clip.antiAlias, child: InkWell(onTap: _load, child: const Padding(padding: EdgeInsets.symmetric(horizontal: 16, vertical: 10), child: Text('Muat ulang', style: TextStyle(color: _accent, fontWeight: FontWeight.w800))))),
          ]),
        ),
      );
    }
    if (_stores.isEmpty) {
      return ListView(
        children: const [
          SizedBox(height: 70),
          EmptyState(icon: '🏪', title: 'Belum ada toko UMKM', description: 'Daftarkan toko UMKM koloni dulu lewat tab Tambah Toko.'),
        ],
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: _accent,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(14, 6, 14, 26),
        itemCount: _stores.length,
        separatorBuilder: (_, __) => const SizedBox(height: 10),
        itemBuilder: (context, i) {
          final s = _stores[i];
          return Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(color: _panel, borderRadius: BorderRadius.circular(17), border: Border.all(color: _line)),
            child: Row(
              children: [
                Container(
                  width: 52,
                  height: 52,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(color: _panel2, borderRadius: BorderRadius.circular(15), border: Border.all(color: _line)),
                  child: const Icon(Icons.storefront_rounded, size: 24, color: _accent),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(s.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: _text)),
                      const SizedBox(height: 2),
                      if (s.phone.isNotEmpty) Text(s.phone, style: const TextStyle(fontSize: 10, color: _muted, fontFamily: 'monospace')),
                      const SizedBox(height: 2),
                      Text(s.semutId.isNotEmpty ? s.semutId : '-', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 9, color: _muted, fontFamily: 'monospace', letterSpacing: 0.6)),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(color: _warm.withValues(alpha: 0.16), border: Border.all(color: _warm.withValues(alpha: 0.55)), borderRadius: BorderRadius.circular(999)),
                  child: const Text('UMKM', style: TextStyle(color: _warm, fontSize: 8, fontWeight: FontWeight.w900, letterSpacing: 1.2)),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _buildForm() {
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 28),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(gradient: LinearGradient(colors: [_panel2.withValues(alpha: 0.9), _panel.withValues(alpha: 0.9)]), borderRadius: BorderRadius.circular(16), border: Border.all(color: _accent.withValues(alpha: 0.28))),
            child: const Row(
              children: [
                Icon(Icons.info_outline_rounded, size: 15, color: _accent),
                SizedBox(width: 8),
                Expanded(
                  child: Text('Toko UMKM yang terdaftar akan tersedia sebagai target survey produk di menu Survey.', style: TextStyle(fontSize: 11, color: _text, height: 1.4)),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          Text('DATA TOKO', style: const TextStyle(color: _muted, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.6)),
          const SizedBox(height: 6),
          TextField(controller: _name, style: const TextStyle(color: _text), decoration: _studioInput('Nama toko *', hint: 'mis. Kopi Selasih Kaliwates')),
          const SizedBox(height: 10),
          TextField(controller: _phone, style: const TextStyle(color: _text, fontFamily: 'monospace'), decoration: _studioInput('Telepon / WA *', hint: 'mis. 081234567890'), keyboardType: TextInputType.phone),
          const SizedBox(height: 10),
          // Lokasi
          SelectionField<String>(
            label: 'Koloni tujuan',
            decoration: _studioInput('Koloni tujuan'),
            value: _koloniCode.isEmpty ? null : _koloniCode,
            options: [
              for (final colony in _colonies)
                SelectionOption<String>(
                  value: colony.koloniCode,
                  label: colony.name.isEmpty
                      ? colony.koloniCode
                      : '${colony.name} · ${colony.koloniCode}',
                ),
            ],
            currentLabel: _koloniCode,
            createLabel: '+ Buat koloni baru',
            onChanged: (value) => setState(() => _koloniCode = value ?? ''),
            onCreate: _createKoloni,
          ),
          const SizedBox(height: 10),
          TextField(controller: _street, style: const TextStyle(color: _text), decoration: _studioInput('Alamat (opsional)', hint: 'Jalan, RT/RW, kecamatan'), textInputAction: TextInputAction.next),
          const SizedBox(height: 10),
          Text('LOKASI GPS', style: const TextStyle(color: _muted, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.6)),
          const SizedBox(height: 6),
          Row(
            children: [
              Expanded(
                child: Material(
                  color: _panel2,
                  borderRadius: BorderRadius.circular(15),
                  clipBehavior: Clip.antiAlias,
                  child: InkWell(
                    onTap: _useCurrentLocation,
                    child: Container(
                      padding: const EdgeInsets.symmetric(vertical: 13),
                      alignment: Alignment.center,
                      child: const Row(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.my_location_rounded, size: 18, color: _accent), SizedBox(width: 8), Text('Ambil lokasi saya', style: TextStyle(color: _text, fontWeight: FontWeight.w800))]),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: InputDecorator(
                  decoration: _studioInput('Koordinat'),
                  child: Text(
                    _lat != null ? '${_lat!.toStringAsFixed(4)}, ${_lng!.toStringAsFixed(4)}' : 'Otomatis dari koloni',
                    style: const TextStyle(color: _text, fontFamily: 'monospace', fontSize: 12),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          TextField(controller: _openHours, style: const TextStyle(color: _text), decoration: _studioInput('Jam buka (opsional)', hint: 'mis. 07:00–21:00'), textInputAction: TextInputAction.next),
          const SizedBox(height: 10),
          TextField(controller: _semutId, style: const TextStyle(color: _text, fontFamily: 'monospace'), decoration: _studioInput('Semut-ID (opsional)', hint: 'Kosongi = otomatis SMT-UMK-<NAMA>-####'), textInputAction: TextInputAction.next),
          const SizedBox(height: 10),
          TextField(controller: _notes, style: const TextStyle(color: _text), decoration: _studioInput('Deskripsi toko (opsional)', hint: 'Ciri khas / produk utama'), maxLines: 3),
          const SizedBox(height: 16),
          Material(
            borderRadius: BorderRadius.circular(17),
            clipBehavior: Clip.antiAlias,
            child: InkWell(
              onTap: _saving ? null : _submit,
              child: Container(
                height: 54,
                decoration: const BoxDecoration(gradient: LinearGradient(colors: [_accent, _accent2])),
                alignment: Alignment.center,
                child: _saving
                    ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2, color: Color(0xFF06111E)))
                    : const Row(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.add_business_rounded, size: 19, color: Color(0xFF06111E)), SizedBox(width: 10), Text('DAFTARKAN TOKO', style: TextStyle(color: Color(0xFF06111E), fontWeight: FontWeight.w900, letterSpacing: 1.2))]),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
