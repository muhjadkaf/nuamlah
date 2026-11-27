import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import '../widgets/selection_field.dart';
import 'create_koloni_screen.dart';

/// Log WhatsApp — riwayat pesan WA yang dikirim/di-skip/gagal via modul
/// `namlah_whatsapp` (maks 50 terakhir). Khusus ratu/admin.
class WhatsAppLogScreen extends StatefulWidget {
  const WhatsAppLogScreen({super.key});

  @override
  State<WhatsAppLogScreen> createState() => _WhatsAppLogScreenState();
}

class _WhatsAppLogScreenState extends State<WhatsAppLogScreen> {
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  List<Map<String, dynamic>> _logs = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final logs = await context.read<ApiClient>().fetchWhatsappLogs(limit: 50);
      if (!mounted) return;
      setState(() {
        _logs = logs;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  /// Hanya Ratu/admin yang boleh mengelola log & mengirim pesan manual.
  bool _canManage(ApiClient api) {
    final role = api.identity?.roleCode ?? '';
    return role == 'admin' || role == 'ratu';
  }

  int? _logId(Map<String, dynamic> row) {
    final raw = row['id'];
    if (raw is num) return raw.toInt();
    return int.tryParse('$raw');
  }

  void _snack(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(message)));
  }

  /// Jalankan aksi tulis, tampilkan galatnya, lalu segarkan daftar log.
  Future<void> _mutate(
    Future<String?> Function() action,
    String successMessage,
  ) async {
    String? error;
    try {
      error = await action();
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    if (error != null) {
      _snack(error);
      return;
    }
    await _load();
    if (!mounted) return;
    _snack(successMessage);
  }

  Future<void> _retryLog(Map<String, dynamic> row) async {
    final id = _logId(row);
    if (id == null) {
      _snack('Log ini tidak memiliki ID — tidak bisa dikirim ulang.');
      return;
    }
    final api = context.read<ApiClient>();
    await _mutate(
      () => api.retryWhatsappLog(id),
      'Pesan WhatsApp dikirim ulang.',
    );
  }

  Future<void> _deleteLog(Map<String, dynamic> row) async {
    final id = _logId(row);
    if (id == null) {
      _snack('Log ini tidak memiliki ID — tidak bisa dihapus.');
      return;
    }
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        backgroundColor: kCream,
        title: const Text(
          'Hapus log WhatsApp?',
          style: TextStyle(color: kInk, fontWeight: FontWeight.w900),
        ),
        content: const Text(
          'Catatan pesan ini akan dihapus dari log. Tindakan ini tidak bisa dibatalkan.',
          style: TextStyle(fontSize: 12, color: kMuted),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Batal'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            style: FilledButton.styleFrom(
              backgroundColor: const Color(0xFFB3372A),
              foregroundColor: Colors.white,
            ),
            child: const Text('Hapus'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    final api = context.read<ApiClient>();
    await _mutate(() => api.deleteWhatsappLog(id), 'Log WhatsApp dihapus.');
  }

  Future<void> _showEditLog(Map<String, dynamic> row) async {
    final id = _logId(row);
    if (id == null) {
      _snack('Log ini tidak memiliki ID — tidak bisa diedit.');
      return;
    }
    final api = context.read<ApiClient>();
    final state = (row['state'] as String?) ?? '';
    final note = (row['note'] as String?) ?? (row['error'] as String?) ?? '';
    final saved = await showModalBottomSheet<bool>(
      context: context,
      backgroundColor: kCream,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        side: BorderSide(color: kInk, width: 2),
      ),
      builder: (_) => _WhatsappLogEditSheet(
        initialStatus: state,
        initialNote: note,
        onSave: (status, noteText) async {
          try {
            return await api.updateWhatsappLog(
              id,
              status: status,
              note: noteText,
            );
          } catch (e) {
            return friendlyError(e);
          }
        },
      ),
    );
    if (saved != true || !mounted) return;
    await _load();
    if (!mounted) return;
    _snack('Log WhatsApp diperbarui.');
  }

  Future<void> _showSendSheet() async {
    final api = context.read<ApiClient>();
    final koloni = api.identity?.koloniCode?.trim() ?? '';
    final sent = await showModalBottomSheet<bool>(
      context: context,
      backgroundColor: kCream,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        side: BorderSide(color: kInk, width: 2),
      ),
      builder: (_) => _WhatsappSendSheet(
        initialKoloni: koloni,
        onSend: (phone, message, koloniCode) async {
          try {
            final result = await api.sendWhatsappMessage(
              phone: phone,
              message: message,
              koloniCode: koloniCode.isEmpty ? null : koloniCode,
            );
            return result.ok
                ? null
                : (result.error ?? 'Pesan WhatsApp gagal dikirim.');
          } catch (e) {
            return friendlyError(e);
          }
        },
      ),
    );
    if (sent != true || !mounted) return;
    await _load();
    if (!mounted) return;
    _snack('Pesan WhatsApp dikirim.');
  }

  ButtonStyle get _logActionStyle => OutlinedButton.styleFrom(
    backgroundColor: kCream,
    foregroundColor: kInk,
    side: const BorderSide(color: kInk, width: 1.2),
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
    minimumSize: Size.zero,
    tapTargetSize: MaterialTapTargetSize.shrinkWrap,
    textStyle: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800),
  );

  Color _stateColor(String s) => switch (s) {
    'sent' => kGreen,
    'skipped' => Color(0xFFC57A23),
    'failed' => const Color(0xFFB3372A),
    _ => kMuted,
  };

  String _stateLabel(String s) => switch (s) {
    'sent' => 'Terkirim',
    'skipped' => 'Dilewati',
    'failed' => 'Gagal',
    _ => s,
  };

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final canManage = _canManage(api);
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'WhatsApp Log',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              if (canManage)
                HeroChip(
                  label: 'Kirim pesan',
                  icon: Icons.send_rounded,
                  active: true,
                  onTap: _showSendSheet,
                ),
              HeroIconButton(
                icon: Icons.refresh_rounded,
                onTap: _load,
                tooltip: 'Muat ulang',
              ),
            ],
          ),
          Expanded(
            child: Scaffold(
              body: _loading
                  ? const Center(
                      child: CircularProgressIndicator(color: kGreen),
                    )
                  : _error != null
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(24),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Icon(
                              Icons.wifi_off_rounded,
                              size: 40,
                              color: kMuted,
                            ),
                            const SizedBox(height: 10),
                            Text(
                              _error!,
                              textAlign: TextAlign.center,
                              style: const TextStyle(
                                fontSize: 12,
                                color: kMuted,
                              ),
                            ),
                            const SizedBox(height: 10),
                            OutlinedButton(
                              onPressed: _load,
                              child: const Text('Coba lagi'),
                            ),
                          ],
                        ),
                      ),
                    )
                  : _logs.isEmpty
                  ? Column(
                      children: const [
                        SizedBox(height: 80),
                        EmptyState(
                          icon: '📭',
                          title: 'Belum ada pesan WA',
                          description:
                              'Pesan yang dikirim modul akan tampil di sini.',
                        ),
                      ],
                    )
                  : RefreshIndicator(
                      onRefresh: _load,
                      color: kGreen,
                      child: ListView.separated(
                        padding: const EdgeInsets.fromLTRB(12, 12, 12, 30),
                        itemCount: _logs.length,
                        separatorBuilder: (_, __) => const Divider(height: 18),
                        itemBuilder: (context, i) {
                          final r = _logs[i];
                          final name = (r['name'] as String?) ?? '';
                          final state = (r['state'] as String?) ?? '';
                          final error = (r['error'] as String?) ?? '';
                          final phone = (r['phone'] as String?) ?? '';
                          final partner = (r['partnerName'] as String?) ?? '';
                          final date = (r['date'] as String?) ?? '';
                          return Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              CircleAvatar(
                                radius: 18,
                                backgroundColor: _stateColor(
                                  state,
                                ).withValues(alpha: 0.18),
                                child: Icon(
                                  Icons.chat_rounded,
                                  size: 17,
                                  color: _stateColor(state),
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Row(
                                      children: [
                                        Expanded(
                                          child: Text(
                                            name.isNotEmpty
                                                ? name
                                                : '(tanpa judul)',
                                            maxLines: 2,
                                            overflow: TextOverflow.ellipsis,
                                            style: const TextStyle(
                                              fontWeight: FontWeight.w800,
                                              fontSize: 13,
                                              color: kInk,
                                            ),
                                          ),
                                        ),
                                        Container(
                                          padding: const EdgeInsets.symmetric(
                                            horizontal: 8,
                                            vertical: 3,
                                          ),
                                          decoration: BoxDecoration(
                                            color: _stateColor(state),
                                            borderRadius: BorderRadius.circular(
                                              999,
                                            ),
                                          ),
                                          child: Text(
                                            _stateLabel(state),
                                            style: const TextStyle(
                                              color: Colors.white,
                                              fontSize: 9.5,
                                              fontWeight: FontWeight.w800,
                                            ),
                                          ),
                                        ),
                                      ],
                                    ),
                                    const SizedBox(height: 2),
                                    if (partner.isNotEmpty || phone.isNotEmpty)
                                      Text(
                                        [partner, phone]
                                            .where((s) => s.isNotEmpty)
                                            .join(' · '),
                                        style: const TextStyle(
                                          fontSize: 11,
                                          color: kMuted,
                                        ),
                                      ),
                                    if (error.isNotEmpty)
                                      Text(
                                        'Alasan: $error',
                                        style: const TextStyle(
                                          fontSize: 10.5,
                                          color: Color(0xFFB3372A),
                                        ),
                                      ),
                                    const SizedBox(height: 2),
                                    Text(
                                      date,
                                      style: const TextStyle(
                                        fontSize: 9.5,
                                        color: kMuted,
                                      ),
                                    ),
                                    if (canManage) ...[
                                      const SizedBox(height: 6),
                                      Wrap(
                                        spacing: 6,
                                        runSpacing: 4,
                                        children: [
                                          OutlinedButton.icon(
                                            onPressed: () => _retryLog(r),
                                            icon: const Icon(
                                              Icons.replay_rounded,
                                              size: 14,
                                            ),
                                            label: const Text('Retry'),
                                            style: _logActionStyle,
                                          ),
                                          OutlinedButton.icon(
                                            onPressed: () => _showEditLog(r),
                                            icon: const Icon(
                                              Icons.edit_rounded,
                                              size: 14,
                                            ),
                                            label: const Text('Edit'),
                                            style: _logActionStyle,
                                          ),
                                          OutlinedButton.icon(
                                            onPressed: () => _deleteLog(r),
                                            icon: const Icon(
                                              Icons.delete_outline_rounded,
                                              size: 14,
                                            ),
                                            label: const Text('Hapus'),
                                            style: _logActionStyle,
                                          ),
                                        ],
                                      ),
                                    ],
                                  ],
                                ),
                              ),
                            ],
                          );
                        },
                      ),
                    ),
            ),
          ),
        ],
      ),
    );
  }
}

Widget _sheetField(
  TextEditingController controller, {
  required String label,
  IconData? icon,
  TextInputType keyboardType = TextInputType.text,
  int maxLines = 1,
}) {
  return Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: TextField(
      controller: controller,
      keyboardType: keyboardType,
      maxLines: maxLines,
      decoration: InputDecoration(
        labelText: label,
        prefixIcon: icon == null ? null : Icon(icon, size: 18),
        alignLabelWithHint: maxLines > 1,
      ),
    ),
  );
}

/// Sheet edit status/catatan log WhatsApp.
class _WhatsappLogEditSheet extends StatefulWidget {
  final String initialStatus;
  final String initialNote;
  final Future<String?> Function(String status, String note) onSave;

  const _WhatsappLogEditSheet({
    required this.initialStatus,
    required this.initialNote,
    required this.onSave,
  });

  @override
  State<_WhatsappLogEditSheet> createState() => _WhatsappLogEditSheetState();
}

class _WhatsappLogEditSheetState extends State<_WhatsappLogEditSheet> {
  late String _status = widget.initialStatus;
  late final TextEditingController _note = TextEditingController(
    text: widget.initialNote,
  );
  bool _saving = false;
  String? _error;

  static const _statuses = <String, String>{
    'sent': 'Terkirim',
    'skipped': 'Dilewati',
    'failed': 'Gagal',
  };

  @override
  void dispose() {
    _note.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final status = _status.trim();
    if (status.isEmpty) {
      setState(() => _error = 'Pilih status log terlebih dahulu.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    final error = await widget.onSave(status, _note.text);
    if (!mounted) return;
    if (error != null) {
      setState(() {
        _error = error;
        _saving = false;
      });
      return;
    }
    Navigator.of(context).pop(true);
  }

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          18,
          10,
          18,
          18 + MediaQuery.of(context).viewInsets.bottom,
        ),
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4.5,
                  decoration: BoxDecoration(
                    color: const Color(0xFFD8D8D0),
                    borderRadius: BorderRadius.circular(3),
                  ),
                ),
              ),
              const SizedBox(height: 14),
              const Text(
                'Edit log WhatsApp',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w900,
                  color: kInk,
                ),
              ),
              const SizedBox(height: 14),
              SelectionField<String>(
                label: 'Status',
                value: _status.isEmpty ? null : _status,
                emptyLabel: null,
                options: [
                  for (final entry in _statuses.entries)
                    SelectionOption<String>(
                      value: entry.key,
                      label: entry.value,
                      subtitle: entry.key,
                    ),
                ],
                currentLabel: _status,
                onChanged: (value) =>
                    setState(() => _status = value ?? ''),
              ),
              _sheetField(
                _note,
                label: 'Catatan',
                icon: Icons.notes_rounded,
                maxLines: 3,
              ),
              if (_error != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Text(
                    _error!,
                    style: const TextStyle(
                      fontSize: 11.5,
                      fontWeight: FontWeight.w700,
                      color: Color(0xFFB3372A),
                    ),
                  ),
                ),
              const SizedBox(height: 6),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _saving
                          ? null
                          : () => Navigator.of(context).pop(false),
                      child: const Text('Batal'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: FilledButton.icon(
                      onPressed: _saving ? null : _submit,
                      icon: const Icon(Icons.save_rounded),
                      label: Text(_saving ? 'Menyimpan…' : 'Simpan'),
                      style: FilledButton.styleFrom(
                        backgroundColor: kGold,
                        foregroundColor: kInk,
                        side: const BorderSide(color: kInk, width: 1.8),
                      ),
                    ),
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

/// Sheet kirim pesan WhatsApp manual (admin/Ratu).
class _WhatsappSendSheet extends StatefulWidget {
  final String initialKoloni;
  final Future<String?> Function(
    String phone,
    String message,
    String koloniCode,
  )
  onSend;

  const _WhatsappSendSheet({required this.initialKoloni, required this.onSend});

  @override
  State<_WhatsappSendSheet> createState() => _WhatsappSendSheetState();
}

class _WhatsappSendSheetState extends State<_WhatsappSendSheet> {
  late final TextEditingController _phone = TextEditingController();
  late final TextEditingController _message = TextEditingController();
  late String _koloniCode = widget.initialKoloni;
  List<ColonyOption> _colonies = const [];
  bool _sending = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadColonies();
  }

  @override
  void dispose() {
    _phone.dispose();
    _message.dispose();
    super.dispose();
  }

  Future<void> _loadColonies() async {
    try {
      final colonies = await context.read<ApiClient>().fetchColonies(limit: 200);
      if (!mounted) return;
      setState(() => _colonies = colonies.colonies);
    } catch (_) {
      // Koloni yang dipilih tetap tersedia sebagai opsi tunggal.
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
    return code;
  }

  Future<void> _submit() async {
    final phone = _phone.text.trim();
    final message = _message.text.trim();
    if (phone.isEmpty || message.isEmpty) {
      setState(() => _error = 'Nomor tujuan dan isi pesan wajib diisi.');
      return;
    }
    setState(() {
      _sending = true;
      _error = null;
    });
    final error = await widget.onSend(phone, message, _koloniCode.trim());
    if (!mounted) return;
    if (error != null) {
      setState(() {
        _error = error;
        _sending = false;
      });
      return;
    }
    Navigator.of(context).pop(true);
  }

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          18,
          10,
          18,
          18 + MediaQuery.of(context).viewInsets.bottom,
        ),
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4.5,
                  decoration: BoxDecoration(
                    color: const Color(0xFFD8D8D0),
                    borderRadius: BorderRadius.circular(3),
                  ),
                ),
              ),
              const SizedBox(height: 14),
              const Text(
                'Kirim pesan WhatsApp',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w900,
                  color: kInk,
                ),
              ),
              const SizedBox(height: 14),
              _sheetField(
                _phone,
                label: 'Nomor tujuan',
                icon: Icons.phone_rounded,
                keyboardType: TextInputType.phone,
              ),
              _sheetField(
                _message,
                label: 'Isi pesan',
                icon: Icons.chat_rounded,
                maxLines: 4,
              ),
              SelectionField<String>(
                label: 'Koloni (opsional)',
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
                onChanged: (value) =>
                    setState(() => _koloniCode = value ?? ''),
                onCreate: _createKoloni,
              ),
              if (_error != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Text(
                    _error!,
                    style: const TextStyle(
                      fontSize: 11.5,
                      fontWeight: FontWeight.w700,
                      color: Color(0xFFB3372A),
                    ),
                  ),
                ),
              const SizedBox(height: 6),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _sending
                          ? null
                          : () => Navigator.of(context).pop(false),
                      child: const Text('Batal'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: FilledButton.icon(
                      onPressed: _sending ? null : _submit,
                      icon: _sending
                          ? const SizedBox(
                              width: 14,
                              height: 14,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: kInk,
                              ),
                            )
                          : const Icon(Icons.send_rounded),
                      label: Text(_sending ? 'Mengirim…' : 'Kirim'),
                      style: FilledButton.styleFrom(
                        backgroundColor: kGold,
                        foregroundColor: kInk,
                        side: const BorderSide(color: kInk, width: 1.8),
                      ),
                    ),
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
