import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';

/// Daftar pembeli tersimpan milik agen yang sedang login.
/// Kontak hanya terlihat oleh agen pembuatnya (di-scope server per semutId).
class BuyersScreen extends StatefulWidget {
  const BuyersScreen({super.key});

  @override
  State<BuyersScreen> createState() => _BuyersScreenState();
}

class _BuyersScreenState extends State<BuyersScreen> {
  final _search = TextEditingController();
  List<Buyer> _buyers = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _search.addListener(() => setState(() {}));
    _load();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final buyers = await api.fetchBuyers();
      if (!mounted) return;
      setState(() {
        _buyers = buyers;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString().replaceFirst('Exception: ', '');
        _loading = false;
      });
    }
  }

  List<Buyer> get _visible {
    final q = _search.text.trim().toLowerCase();
    if (q.isEmpty) return _buyers;
    return _buyers.where((b) => '${b.name} ${b.phone} ${b.address}'.toLowerCase().contains(q)).toList();
  }

  Future<void> _addBuyer() async {
    final draft = await _BuyerFormDialog.show(context);
    if (draft == null || !mounted) return;
    final api = context.read<ApiClient>();
    try {
      await api.createBuyer(name: draft.name, phone: draft.phone, address: draft.address);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Pembeli tersimpan.')));
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString().replaceFirst('Exception: ', ''))));
    }
  }

  Future<void> _editBuyer(Buyer buyer) async {
    final draft = await _BuyerFormDialog.show(context, initial: buyer);
    if (draft == null || !mounted) return;
    final api = context.read<ApiClient>();
    try {
      await api.updateBuyer(buyer.id, name: draft.name, phone: draft.phone, address: draft.address);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Pembeli diperbarui.')));
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString().replaceFirst('Exception: ', ''))));
    }
  }

  Future<void> _deleteBuyer(Buyer buyer) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Hapus pembeli?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: Text('"${buyer.name}" akan diarsipkan dan tidak muncul lagi di pilihan. Riwayat transaksi tetap tersimpan.', style: const TextStyle(color: kMuted)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal', style: TextStyle(color: kMuted))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), style: FilledButton.styleFrom(backgroundColor: const Color(0xFFFFB4A6), foregroundColor: kBg), child: const Text('Hapus')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    final api = context.read<ApiClient>();
    try {
      await api.deleteBuyer(buyer.id);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Pembeli dihapus.')));
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString().replaceFirst('Exception: ', ''))));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Pembeli Saya', style: TextStyle(fontFamily: kFontDisplay, color: kInk))),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _addBuyer,
        backgroundColor: Colors.white,
        foregroundColor: kBg,
        icon: const Icon(Icons.person_add_alt_1_rounded),
        label: const Text('Tambah Pembeli', style: TextStyle(fontWeight: FontWeight.w800)),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 10, 14, 6),
            child: TextField(
              controller: _search,
              decoration: const InputDecoration(
                hintText: 'Cari nama / no. HP / alamat…',
                prefixIcon: Icon(Icons.search_rounded, color: kMuted),
                isDense: true,
              ),
            ),
          ),
          Expanded(child: _buildBody()),
        ],
      ),
    );
  }

  Widget _buildBody() {
    if (_loading) return const Center(child: CircularProgressIndicator(color: Colors.white));
    if (_error != null) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.cloud_off_rounded, size: 44, color: kFaint),
            const SizedBox(height: 10),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 32),
              child: Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
            ),
            const SizedBox(height: 12),
            FilledButton(onPressed: _load, style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Muat ulang')),
          ],
        ),
      );
    }
    final visible = _visible;
    if (visible.isEmpty) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.people_alt_outlined, size: 48, color: kFaint),
            const SizedBox(height: 10),
            Text(_search.text.trim().isEmpty ? 'Belum ada pembeli tersimpan.' : 'Tidak ada pembeli cocok.', style: const TextStyle(color: kMuted)),
            const SizedBox(height: 6),
            const Text('Simpan pembeli saat checkout agar bisa dipilih saat repeat order.', style: TextStyle(color: kFaint, fontSize: 11.5)),
          ],
        ),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: Colors.white,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(14, 4, 14, 90),
        itemCount: visible.length,
        separatorBuilder: (_, _) => const SizedBox(height: 8),
        itemBuilder: (context, index) {
          final buyer = visible[index];
          return Card(
            child: ListTile(
              leading: CircleAvatar(
                backgroundColor: kSurface2,
                child: Text(_initials(buyer.name), style: const TextStyle(color: kInk, fontWeight: FontWeight.w800)),
              ),
              title: Text(buyer.name, style: const TextStyle(color: kInk, fontWeight: FontWeight.w800)),
              subtitle: Text(
                [if (buyer.phone.isNotEmpty) buyer.phone, if (buyer.address.isNotEmpty) buyer.address].join('\n'),
                style: const TextStyle(color: kMuted, fontSize: 12),
              ),
              isThreeLine: buyer.address.isNotEmpty && buyer.phone.isNotEmpty,
              onTap: () => _editBuyer(buyer),
              trailing: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  IconButton(icon: const Icon(Icons.edit_outlined, color: kMuted), onPressed: () => _editBuyer(buyer), tooltip: 'Ubah'),
                  IconButton(icon: const Icon(Icons.delete_outline_rounded, color: Color(0xFFFFB4A6)), onPressed: () => _deleteBuyer(buyer), tooltip: 'Hapus'),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  static String _initials(String name) {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return '?';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts.first.substring(0, 1) + parts[1].substring(0, 1)).toUpperCase();
  }
}

class _BuyerDraft {
  final String name;
  final String phone;
  final String address;

  const _BuyerDraft({required this.name, required this.phone, required this.address});
}

class _BuyerFormDialog extends StatefulWidget {
  final Buyer? initial;

  const _BuyerFormDialog({this.initial});

  static Future<_BuyerDraft?> show(BuildContext context, {Buyer? initial}) {
    return showDialog<_BuyerDraft>(
      context: context,
      builder: (_) => _BuyerFormDialog(initial: initial),
    );
  }

  @override
  State<_BuyerFormDialog> createState() => _BuyerFormDialogState();
}

class _BuyerFormDialogState extends State<_BuyerFormDialog> {
  late final TextEditingController _name;
  late final TextEditingController _phone;
  late final TextEditingController _address;
  bool _showNameError = false;

  @override
  void initState() {
    super.initState();
    _name = TextEditingController(text: widget.initial?.name ?? '');
    _phone = TextEditingController(text: widget.initial?.phone ?? '');
    _address = TextEditingController(text: widget.initial?.address ?? '');
  }

  @override
  void dispose() {
    _name.dispose();
    _phone.dispose();
    _address.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      backgroundColor: kSurface2,
      title: Text(widget.initial == null ? 'Tambah Pembeli' : 'Ubah Pembeli', style: const TextStyle(color: kInk, fontWeight: FontWeight.w800)),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          TextField(
            controller: _name,
            autofocus: true,
            decoration: InputDecoration(
              labelText: 'Nama pembeli *',
              prefixIcon: const Icon(Icons.person_outline_rounded, color: kMuted),
              errorText: _showNameError ? 'Nama pembeli wajib diisi' : null,
            ),
            onChanged: (_) { if (_showNameError) setState(() {}); },
          ),
          const SizedBox(height: 8),
          TextField(controller: _phone, keyboardType: TextInputType.phone, decoration: const InputDecoration(labelText: 'No. HP / WA', prefixIcon: Icon(Icons.phone_outlined, color: kMuted))),
          const SizedBox(height: 8),
          TextField(controller: _address, maxLines: 2, decoration: const InputDecoration(labelText: 'Alamat (opsional)', prefixIcon: Icon(Icons.place_outlined, color: kMuted))),
        ],
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: const Text('Batal', style: TextStyle(color: kMuted))),
        FilledButton(
          onPressed: () {
            final name = _name.text.trim();
            if (name.isEmpty) {
              setState(() => _showNameError = true);
              return;
            }
            Navigator.pop(context, _BuyerDraft(name: name, phone: _phone.text.trim(), address: _address.text.trim()));
          },
          style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg),
          child: const Text('Simpan'),
        ),
      ],
    );
  }
}
