import 'dart:async';

import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import 'package:namlah_shared/namlah_shared.dart' show KasirContact;

import '../api_client.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import 'kasir_customer_history_screen.dart';
import 'kasir_location_picker_screen.dart';

/// Kelola kontak dari menu kasir — dipakai user internal (kasir/agen, Ratu,
/// admin) untuk melihat & mengedit pembeli yang pernah dibuatnya sendiri
/// maupun kontak yang terdaftar di bawah partner koloninya.
///
/// Mengetuk "Pakai" mengembalikan [KasirContact] ke pemanggil agar bisa
/// langsung dipilih sebagai pembeli pada transaksi kasir berikutnya.
/// Tombol Riwayat membuka transaksi lama pelanggan tersebut.
class KasirContactsScreen extends StatefulWidget {
  const KasirContactsScreen({super.key, this.startWithEditor = false});

  /// Buka dialog tambah kontak begitu layar tampil (dipakai tombol "Tambah"
  /// di banner pelanggan Kasir).
  final bool startWithEditor;

  @override
  State<KasirContactsScreen> createState() => _KasirContactsScreenState();
}

class _KasirContactsScreenState extends State<KasirContactsScreen> {
  final _search = TextEditingController();
  Timer? _debounce;

  List<KasirContact> _contacts = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
    if (widget.startWithEditor) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _openEditor();
      });
    }
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _search.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final list = await context.read<ApiClient>().fetchCashierContacts(query: _search.text.trim());
      if (!mounted) return;
      setState(() {
        _contacts = list;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _contacts = const [];
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  void _onSearchChanged(String _) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), _load);
  }

  Future<void> _openEditor({KasirContact? contact}) async {
    final name = TextEditingController(text: contact?.name ?? '');
    final phone = TextEditingController(text: contact?.phone ?? '');
    final address = TextEditingController(text: contact?.address ?? '');
    LatLng? pickedPoint = contact != null && contact.hasCoordinates
        ? LatLng(contact.latitude!, contact.longitude!)
        : null;
    var saving = false;
    String? error;
    KasirContact? savedContact;

    final saved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) {
          return AlertDialog(
            title: Text(contact == null ? 'Tambah kontak' : 'Edit kontak'),
            content: SizedBox(
              width: double.maxFinite,
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (contact != null)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                          decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(8)),
                          child: Text(
                            contact.isOwn ? 'Pembeli buatan Anda' : 'Kontak koloni',
                            style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kMuted),
                          ),
                        ),
                      ),
                    TextField(
                      controller: name,
                      decoration: const InputDecoration(labelText: 'Nama kontak / pembeli'),
                      textInputAction: TextInputAction.next,
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: phone,
                      decoration: const InputDecoration(labelText: 'No. WhatsApp', hintText: '0812xxxxxxx'),
                      keyboardType: TextInputType.phone,
                      textInputAction: TextInputAction.next,
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: address,
                      decoration: const InputDecoration(labelText: 'Alamat (opsional)'),
                      maxLines: 2,
                    ),
                    const SizedBox(height: 10),
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: kCream,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: const Color(0xFFE4E8DE)),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          const Row(
                            children: [
                              Icon(Icons.location_on_outlined, size: 18, color: kGreen),
                              SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Koordinat lokasi',
                                  style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: kInk),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Text(
                            pickedPoint == null
                                ? 'Belum ada titik lokasi'
                                : '${pickedPoint!.latitude.toStringAsFixed(6)}, ${pickedPoint!.longitude.toStringAsFixed(6)}',
                            style: const TextStyle(fontSize: 11, color: kMuted),
                          ),
                          const SizedBox(height: 8),
                          OutlinedButton.icon(
                            onPressed: () async {
                              final picked = await Navigator.of(context).push<LatLng>(
                                MaterialPageRoute<LatLng>(
                                  builder: (_) => KasirLocationPickerScreen(
                                    initial: pickedPoint,
                                    contactName: name.text.trim(),
                                  ),
                                ),
                              );
                              if (picked != null && dialogContext.mounted) {
                                setDialogState(() => pickedPoint = picked);
                              }
                            },
                            icon: const Icon(Icons.pin_drop_outlined, size: 18),
                            label: Text(pickedPoint == null ? 'Atur di peta' : 'Ubah titik di peta'),
                          ),
                        ],
                      ),
                    ),
                    if (error != null)
                      Padding(
                        padding: const EdgeInsets.only(top: 10),
                        child: Text(error!, style: const TextStyle(color: Color(0xFFB91C1C), fontSize: 11, fontWeight: FontWeight.w700)),
                      ),
                  ],
                ),
              ),
            ),
            actions: [
              TextButton(onPressed: () => Navigator.of(dialogContext).pop(false), child: const Text('Batal')),
              FilledButton(
                onPressed: saving || name.text.trim().isEmpty
                    ? null
                    : () async {
                        setDialogState(() {
                          saving = true;
                          error = null;
                        });
                        try {
                          final api = context.read<ApiClient>();
                          if (contact == null) {
                            savedContact = await api.createCashierContact(
                              name: name.text.trim(),
                              phone: phone.text.trim(),
                              address: address.text.trim(),
                              latitude: pickedPoint?.latitude,
                              longitude: pickedPoint?.longitude,
                            );
                          } else {
                            savedContact = await api.updateCashierContact(
                              contact.id,
                              name: name.text.trim(),
                              phone: phone.text.trim(),
                              address: address.text.trim(),
                              latitude: pickedPoint?.latitude,
                              longitude: pickedPoint?.longitude,
                            );
                          }
                          if (!dialogContext.mounted) return;
                          Navigator.of(dialogContext).pop(true);
                        } catch (e) {
                          if (!dialogContext.mounted) return;
                          setDialogState(() {
                            saving = false;
                            error = friendlyError(e);
                          });
                        }
                      },
                style: FilledButton.styleFrom(backgroundColor: kGreen),
                child: saving
                    ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                    : const Text('Simpan'),
              ),
            ],
          );
        },
      ),
    );

    name.dispose();
    phone.dispose();
    address.dispose();

    if (saved == true && mounted) {
      await _load();
      if (!mounted) return;
      if (contact == null && savedContact != null && Navigator.of(context).canPop()) {
        // Kontak baru langsung jadi pelanggan aktif di Kasir.
        Navigator.of(context).pop(savedContact);
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(contact == null ? 'Kontak baru tersimpan.' : 'Kontak diperbarui.')),
      );
    }
  }

  /// Buka picker peta langsung dari kartu kontak, lalu simpan titiknya ke
  /// koordinat partner (tanpa harus membuka form edit).
  Future<void> _pickLocationFor(KasirContact contact) async {
    final initial = contact.hasCoordinates
        ? LatLng(contact.latitude!, contact.longitude!)
        : null;
    final picked = await Navigator.of(context).push<LatLng>(
      MaterialPageRoute<LatLng>(
        builder: (_) => KasirLocationPickerScreen(
          initial: initial,
          contactName: contact.name,
        ),
      ),
    );
    if (picked == null || !mounted) return;
    try {
      await context.read<ApiClient>().updateCashierContact(
            contact.id,
            latitude: picked.latitude,
            longitude: picked.longitude,
          );
      await _load();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Koordinat partner berhasil disimpan.')),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(friendlyError(e))),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        title: const Text('Kontak Koloni'),
        actions: [
          IconButton(tooltip: 'Muat ulang', onPressed: _load, icon: const Icon(Icons.refresh_rounded)),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _openEditor(),
        backgroundColor: kGreen,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.person_add_alt_1_rounded),
        label: const Text('Tambah kontak'),
      ),
      body: SafeArea(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(12, 12, 12, 6),
              child: TextField(
                controller: _search,
                onChanged: _onSearchChanged,
                decoration: InputDecoration(
                  prefixIcon: const Icon(Icons.search_rounded),
                  hintText: 'Cari nama, WA, atau alamat…',
                  suffixIcon: _search.text.isNotEmpty
                      ? IconButton(
                          icon: const Icon(Icons.close_rounded),
                          onPressed: () {
                            _search.clear();
                            _load();
                          },
                        )
                      : null,
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 6),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      _loading ? 'Memuat kontak…' : '${_contacts.length} kontak tersedia',
                      style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700),
                    ),
                  ),
                  const Text('Pakai = pilih pembeli · jam = lihat riwayat', style: TextStyle(fontSize: 10, color: kMuted)),
                ],
              ),
            ),
            Expanded(child: _buildBody()),
          ],
        ),
      ),
    );
  }

  Widget _buildBody() {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
              const SizedBox(height: 12),
              OutlinedButton(onPressed: _load, child: const Text('Coba lagi')),
            ],
          ),
        ),
      );
    }
    if (_contacts.isEmpty) {
      return const EmptyState(
        icon: '👥',
        title: 'Belum ada kontak',
        description: 'Tambah pembeli baru atau kontak koloni akan tampil di sini.',
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(12, 4, 12, 90),
        itemCount: _contacts.length,
        separatorBuilder: (_, __) => const SizedBox(height: 8),
        itemBuilder: (context, i) => _contactCard(_contacts[i]),
      ),
    );
  }

  Widget _contactCard(KasirContact c) {
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 10, 8, 10),
        child: Row(
          children: [
            CircleAvatar(
              backgroundColor: c.isOwn ? kGreen : kCream,
              foregroundColor: c.isOwn ? Colors.white : kInk,
              child: Icon(c.isOwn ? Icons.person_rounded : Icons.group_outlined, size: 20),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(c.name, maxLines: 1, overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: kInk)),
                  const SizedBox(height: 2),
                  Text(
                    c.phone.isNotEmpty ? c.phone : 'Tanpa nomor WA',
                    style: const TextStyle(fontSize: 10.5, color: kMuted),
                  ),
                  if (c.address.isNotEmpty)
                    Text(c.address, maxLines: 1, overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 10, color: kMuted)),
                  if (c.hasCoordinates)
                    Text('📍 ${c.coordinateLabel}', maxLines: 1, overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 10, color: kGreen)),
                  const SizedBox(height: 4),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(
                      color: c.isOwn ? const Color(0xFFE7F4E9) : const Color(0xFFEEF1EA),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      c.isOwn ? 'Pembeli saya' : 'Kontak koloni',
                      style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: c.isOwn ? kGreen : kMuted),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 4),
            Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                IconButton(
                  tooltip: 'Pakai sebagai pembeli',
                  onPressed: () => Navigator.of(context).pop(c),
                  icon: const Icon(Icons.check_circle_outline_rounded, color: kGreen),
                ),
                IconButton(
                  tooltip: 'Atur koordinat di peta',
                  onPressed: c.canEdit ? () => _pickLocationFor(c) : null,
                  icon: Icon(
                    c.hasCoordinates ? Icons.location_on_rounded : Icons.location_on_outlined,
                    size: 20,
                    color: c.hasCoordinates ? kGreen : kMuted,
                  ),
                ),
                IconButton(
                  tooltip: 'Lihat riwayat transaksi',
                  onPressed: () => Navigator.of(context).push<void>(
                    MaterialPageRoute<void>(
                      builder: (_) => KasirCustomerHistoryScreen(contact: c),
                    ),
                  ),
                  icon: const Icon(Icons.history_rounded, size: 20, color: kDeep),
                ),
                if (c.canEdit)
                  IconButton(
                    tooltip: 'Edit kontak',
                    onPressed: () => _openEditor(contact: c),
                    icon: const Icon(Icons.edit_outlined, size: 20, color: kInk),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
