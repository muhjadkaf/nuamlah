import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'friendly_error.dart';

/// Buka dialog kontrol akses data/record yang masih terkait aktivitas/template.
///
/// [templateCode]/[taskId] diisi dari konteks pemanggil (kartu tugas, detail
/// misi, atau SOP template) supaya pengajuan tidak perlu mengetik ulang.
Future<void> showActivityAccessDialog(
  BuildContext context, {
  String templateCode = '',
  int? taskId,
  String model = 'project.task',
  int? resId,
  String operation = 'read',
}) {
  final api = context.read<ApiClient>();
  return showDialog<void>(
    context: context,
    builder: (_) => _ActivityAccessDialog(
      api: api,
      templateCode: templateCode,
      taskId: taskId,
      model: model,
      resId: resId,
      operation: operation,
    ),
  );
}

class _ActivityAccessDialog extends StatefulWidget {
  final ApiClient api;
  final String templateCode;
  final int? taskId;
  final String model;
  final int? resId;
  final String operation;

  const _ActivityAccessDialog({
    required this.api,
    required this.templateCode,
    required this.taskId,
    required this.model,
    required this.resId,
    required this.operation,
  });

  @override
  State<_ActivityAccessDialog> createState() => _ActivityAccessDialogState();
}

class _ActivityAccessDialogState extends State<_ActivityAccessDialog> {
  static const _operations = ['read', 'write', 'create', 'unlink', 'export'];

  late Future<List<ActivityAccess>> _accesses;
  final _model = TextEditingController();
  final _resId = TextEditingController();
  final _template = TextEditingController();
  final _task = TextEditingController();
  final _reason = TextEditingController();
  late String _operation;
  AccessCheckResult? _lastCheck;
  bool _busy = false;

  /// Ratu/admin memutuskan pengajuan; member hanya mengajukan/mencabut miliknya.
  bool get _privileged {
    final role = widget.api.identity?.roleCode?.toLowerCase() ?? '';
    return role == 'ratu' || role == 'admin';
  }

  @override
  void initState() {
    super.initState();
    _model.text = widget.model;
    _resId.text = widget.resId?.toString() ?? '';
    _template.text = widget.templateCode;
    _task.text = widget.taskId?.toString() ?? '';
    _operation = _operations.contains(widget.operation)
        ? widget.operation
        : 'read';
    _accesses = _fetchAccesses();
  }

  @override
  void dispose() {
    _model.dispose();
    _resId.dispose();
    _template.dispose();
    _task.dispose();
    _reason.dispose();
    super.dispose();
  }

  Future<List<ActivityAccess>> _fetchAccesses() {
    return widget.api.fetchAccesses(
      templateCode: _template.text.trim(),
      taskId: int.tryParse(_task.text.trim()),
      limit: 100,
    );
  }

  void _refresh() {
    if (!mounted) return;
    setState(() => _accesses = _fetchAccesses());
  }

  /// Cocokkan `requestedBy` dengan identitas sesi; bila server tidak mengirim
  /// peminta, baris tetap ditampilkan agar tidak hilang dari daftar member.
  bool _isMine(ActivityAccess row) {
    final identity = widget.api.identity;
    if (identity?.partnerId != null &&
        row.partnerId != null &&
        row.partnerId == identity!.partnerId) {
      return true;
    }
    final tokens = [
      identity?.semutId,
      identity?.login,
      identity?.name,
    ].whereType<String>().map((e) => e.trim().toLowerCase()).where((e) => e.isNotEmpty).toList();
    if (tokens.isEmpty) return true;
    final owner = row.requestedBy.trim().toLowerCase();
    if (owner.isEmpty) return true;
    return tokens.any((token) => owner.contains(token) || token.contains(owner));
  }

  List<ActivityAccess> _visible(List<ActivityAccess> rows) =>
      _privileged ? rows : rows.where(_isMine).toList();

  void _snack(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _submitRequest() async {
    if (_busy) return;
    if (_template.text.trim().isEmpty) {
      _snack('Kode template wajib diisi untuk pengajuan akses.');
      return;
    }
    final resId = int.tryParse(_resId.text.trim());
    if (resId == null || resId <= 0) {
      _snack('Isi resId record yang ingin diakses.');
      return;
    }
    if (_reason.text.trim().isEmpty) {
      _snack('Alasan pengajuan wajib diisi.');
      return;
    }
    setState(() => _busy = true);
    try {
      final result = await widget.api.requestAccess(
        templateCode: _template.text.trim(),
        taskId: int.tryParse(_task.text.trim()),
        model: _model.text.trim(),
        resId: resId,
        operation: _operation,
        reason: _reason.text.trim(),
      );
      if (!mounted) return;
      if (!result.ok) {
        _snack(result.error ?? 'Pengajuan akses gagal.');
        return;
      }
      _reason.clear();
      _refresh();
      _snack('Akses diajukan. Menunggu keputusan Ratu/admin.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _runCheck() async {
    if (_busy) return;
    final resId = int.tryParse(_resId.text.trim());
    if (resId == null || resId <= 0) {
      _snack('Isi resId record yang ingin dicek.');
      return;
    }
    setState(() => _busy = true);
    try {
      final result = await widget.api.checkAccess(
        model: _model.text.trim(),
        resId: resId,
        operation: _operation,
        templateCode: _template.text.trim(),
      );
      if (!mounted) return;
      setState(() => _lastCheck = result);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  /// Alasan keputusan: `grant` boleh kosong, `reject`/`revoke` wajib.
  Future<String?> _askReason(String decision) async {
    final controller = TextEditingController();
    final required = decision != 'grant';
    final value = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kCream,
        title: Text(
          decision == 'grant'
              ? 'Setujui akses?'
              : decision == 'reject'
                  ? 'Tolak akses?'
                  : 'Cabut akses?',
        ),
        content: TextField(
          controller: controller,
          maxLines: 3,
          autofocus: true,
          decoration: InputDecoration(
            labelText: required ? 'Alasan (wajib)' : 'Catatan (opsional)',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Batal', style: TextStyle(color: kInk)),
          ),
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(controller.text.trim()),
            child: const Text('Kirim', style: TextStyle(color: kDeep)),
          ),
        ],
      ),
    );
    controller.dispose();
    final text = value?.trim() ?? '';
    if (required && text.isEmpty) _snack('Alasan keputusan wajib diisi.');
    return text;
  }

  Future<void> _decide(ActivityAccess row, String decision) async {
    if (_busy) return;
    String? reason;
    if (decision == 'grant') {
      reason = _reason.text.trim().isEmpty ? null : _reason.text.trim();
    } else {
      reason = await _askReason(decision);
      if (reason == null || reason.isEmpty) return;
    }
    if (!mounted) return;
    setState(() => _busy = true);
    try {
      final result = await widget.api.decideAccess(
        row.id,
        decision,
        reason: decision == 'grant' ? null : reason,
        note: decision == 'grant' ? reason : null,
      );
      if (!mounted) return;
      if (!result.ok) {
        _snack(result.error ?? 'Keputusan akses gagal.');
        return;
      }
      _refresh();
      _snack(
        decision == 'grant'
            ? 'Akses disetujui.'
            : decision == 'reject'
                ? 'Pengajuan ditolak.'
                : 'Akses dicabut.',
      );
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _showAudit(ActivityAccess row) {
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kCream,
        title: Text('Audit akses #${row.id}'),
        content: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              _AuditLine(label: 'Status', value: row.stateLabel),
              _AuditLine(label: 'Template', value: row.templateCode),
              _AuditLine(label: 'Tugas', value: '${row.taskId ?? '—'}'),
              _AuditLine(label: 'Record', value: '${row.model} #${row.resId}'),
              _AuditLine(label: 'Operasi', value: row.operation),
              _AuditLine(label: 'Alasan', value: row.reason),
              _AuditLine(label: 'Diminta oleh', value: row.requestedBy),
              _AuditLine(
                label: 'Pemohon',
                value: row.partnerId == null ? '—' : '#${row.partnerId}',
              ),
              _AuditLine(label: 'Peran pemohon', value: row.roleCode),
              _AuditLine(label: 'Diputus oleh', value: row.grantedBy),
              _AuditLine(label: 'Disetujui', value: row.grantedAt ?? '—'),
              _AuditLine(label: 'Kedaluwarsa', value: row.expiresAt ?? '—'),
              _AuditLine(label: 'Catatan', value: row.note),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Tutup', style: TextStyle(color: kInk)),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final check = _lastCheck;
    return AlertDialog(
      backgroundColor: kCream,
      title: const Text('Akses Data & Record'),
      content: SizedBox(
        width: double.maxFinite,
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              _section('Pengajuan akses', [
                TextField(
                  controller: _template,
                  decoration: const InputDecoration(
                    labelText: 'Kode template',
                    helperText: 'Diisi otomatis dari aktivitas/misi bila ada.',
                  ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _task,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Task ID (opsional)',
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: TextField(
                        controller: _resId,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'resId record',
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _model,
                  decoration: const InputDecoration(
                    labelText: 'Model Odoo',
                    helperText: 'Mis. project.task atau res.partner.',
                  ),
                ),
                const SizedBox(height: 8),
                DropdownButtonFormField<String>(
                  initialValue: _operation,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Operasi'),
                  items: [
                    for (final op in _operations)
                      DropdownMenuItem<String>(value: op, child: Text(op)),
                  ],
                  onChanged: (value) =>
                      setState(() => _operation = value ?? 'read'),
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _reason,
                  maxLines: 2,
                  decoration: const InputDecoration(
                    labelText: 'Alasan / catatan audit',
                  ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    OutlinedButton.icon(
                      onPressed: _busy ? null : _runCheck,
                      icon: const Icon(Icons.search_rounded, size: 16),
                      label: const Text('Cek Akses'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: kDeep,
                        side: const BorderSide(color: kDeep),
                      ),
                    ),
                    ElevatedButton.icon(
                      onPressed: _busy ? null : _submitRequest,
                      icon: const Icon(Icons.send_rounded, size: 16),
                      label: const Text('Ajukan Akses'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: kDeep,
                        foregroundColor: kCream,
                      ),
                    ),
                  ],
                ),
                if (check != null) ...[
                  const SizedBox(height: 10),
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: check.allowed
                          ? const Color(0xFFEAF7EE)
                          : const Color(0xFFFFF4E0),
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: kInk, width: 1),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          check.allowed
                              ? Icons.check_circle_rounded
                              : Icons.lock_outline_rounded,
                          size: 18,
                          color: check.allowed ? kGreen : kDeep,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            '${check.allowed ? 'Diizinkan' : 'Ditolak'} · sumber: ${_sourceLabel(check.source)}'
                            '${check.reason.isEmpty ? '' : ' · ${check.reason}'}',
                            style: const TextStyle(fontSize: 11, color: kInk),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ]),
              _section(
                'Daftar pengajuan',
                [
                  FutureBuilder<List<ActivityAccess>>(
                    future: _accesses,
                    builder: (context, snapshot) {
                      if (snapshot.connectionState != ConnectionState.done) {
                        return const LinearProgressIndicator(minHeight: 3);
                      }
                      if (snapshot.hasError) {
                        return Text(
                          'Daftar akses gagal dimuat: ${friendlyError(snapshot.error!)}',
                          style: const TextStyle(
                            fontSize: 12,
                            color: Color(0xFFB3372A),
                          ),
                        );
                      }
                      final rows = _visible(snapshot.data ?? const []);
                      if (rows.isEmpty) {
                        return const Text(
                          'Belum ada pengajuan akses untuk konteks ini.',
                          style: TextStyle(fontSize: 12, color: kMuted),
                        );
                      }
                      return Column(
                        children: [
                          for (final row in rows)
                            _AccessTile(
                              access: row,
                              privileged: _privileged,
                              busy: _busy,
                              onDecide: (decision) => _decide(row, decision),
                              onAudit: () => _showAudit(row),
                            ),
                        ],
                      );
                    },
                  ),
                ],
                action: IconButton(
                  onPressed: _refresh,
                  tooltip: 'Muat ulang daftar akses',
                  icon: const Icon(Icons.refresh_rounded, size: 18, color: kDeep),
                ),
              ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: _busy ? null : () => Navigator.of(context).pop(),
          child: const Text('Tutup', style: TextStyle(color: kInk)),
        ),
      ],
    );
  }

  /// Sumber izin dari server — dipakai untuk label hasil `Cek Akses`.
  static String _sourceLabel(String source) {
    switch (source) {
      case 'task':
        return 'tugas aktif';
      case 'grant':
        return 'hibah akses';
      case 'ratu':
        return 'Ratu/admin';
      case 'none':
      default:
        return 'tanpa izin';
    }
  }

  Widget _section(
    String title,
    List<Widget> children, {
    Widget? action,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(
                title,
                style: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: kDeep,
                ),
              ),
              if (action != null) ...[
                const Spacer(),
                action,
              ],
            ],
          ),
          const SizedBox(height: 6),
          ...children,
        ],
      ),
    );
  }
}

/// Satu baris pengajuan akses dengan badge status dan tombol keputusan.
class _AccessTile extends StatelessWidget {
  final ActivityAccess access;
  final bool privileged;
  final bool busy;
  final void Function(String decision) onDecide;
  final VoidCallback onAudit;

  const _AccessTile({
    required this.access,
    required this.privileged,
    required this.busy,
    required this.onDecide,
    required this.onAudit,
  });

  Color get _statusColor {
    if (access.isPending) return const Color(0xFFB58B2A);
    if (access.isGranted) return kGreen;
    return const Color(0xFFB3372A);
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: kInk, width: 1),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  '#${access.id} · ${access.operation} · ${access.model} #${access.resId}',
                  style: const TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    color: kInk,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                decoration: BoxDecoration(
                  color: _statusColor.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  access.stateLabel,
                  style: TextStyle(fontSize: 10, color: _statusColor),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            '${access.templateCode.isEmpty ? '—' : access.templateCode}'
            '${access.taskId == null ? '' : ' · tugas #${access.taskId}'}'
            '${access.roleCode.isEmpty ? '' : ' · ${access.roleCode}'}'
            '${access.requestedBy.isEmpty ? '' : ' · ${access.requestedBy}'}',
            style: const TextStyle(fontSize: 10, color: kMuted),
          ),
          if (access.reason.isNotEmpty) ...[
            const SizedBox(height: 4),
            Text(
              access.reason,
              style: const TextStyle(fontSize: 11, color: kInk),
            ),
          ],
          const SizedBox(height: 6),
          Wrap(
            spacing: 6,
            runSpacing: 4,
            children: [
              if (privileged && access.isPending) ...[
                TextButton(
                  onPressed: busy ? null : () => onDecide('grant'),
                  child: const Text('Setujui', style: TextStyle(color: kGreen)),
                ),
                TextButton(
                  onPressed: busy ? null : () => onDecide('reject'),
                  child: const Text(
                    'Tolak',
                    style: TextStyle(color: Color(0xFFB3372A)),
                  ),
                ),
              ],
              // Ratu/admin mencabut grant; member hanya membatalkan
              // pengajuan sendiri yang masih menunggu keputusan.
              if (privileged
                      ? !access.isRejected && !access.isRevoked
                      : access.isPending)
                TextButton(
                  onPressed: busy ? null : () => onDecide('revoke'),
                  child: Text(
                    privileged ? 'Cabut' : 'Batalkan',
                    style: const TextStyle(color: Color(0xFFB3372A)),
                  ),
                ),
              TextButton(
                onPressed: onAudit,
                child: const Text('Audit', style: TextStyle(color: kDeep)),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// Baris detail pada dialog audit akses.
class _AuditLine extends StatelessWidget {
  final String label;
  final String value;

  const _AuditLine({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: RichText(
        text: TextSpan(
          style: const TextStyle(fontSize: 11, color: kInk),
          children: [
            TextSpan(
              text: '$label: ',
              style: const TextStyle(fontWeight: FontWeight.w700, color: kDeep),
            ),
            TextSpan(text: value.isEmpty ? '—' : value),
          ],
        ),
      ),
    );
  }
}
