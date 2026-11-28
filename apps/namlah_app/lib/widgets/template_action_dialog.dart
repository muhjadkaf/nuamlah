import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'activity_access_dialog.dart';

/// Dialog SOP + formulir + audit untuk aksi template keanggotaan.
///
/// Dipakai oleh Aktivitas dan Misi agar Ratu/admin mempelajari SOP, menjalankan
/// aksi, lalu melihat arus penambahan/perubahan/pengurangan data di satu tempat.
Future<bool> showTemplateActionDialog(
  BuildContext context, {
  required WorkTemplate template,
  String? koloniCode,
}) async {
  final api = context.read<ApiClient>();
  final result = await showDialog<bool>(
    context: context,
    builder: (_) => _TemplateActionDialog(
      api: api,
      template: template,
      koloniCode: koloniCode ?? api.identity?.koloniCode ?? '',
    ),
  );
  return result == true;
}

/// Pemilih template Misi yang punya aksi, dipakai tombol di layar Misi.
Future<void> showMisiTemplateActions(BuildContext context) async {
  final api = context.read<ApiClient>();
  List<WorkTemplate> rows;
  try {
    rows = (await api.fetchWorkTemplates(kind: 'misi'))
        .where((row) => row.hasAction)
        .toList();
  } catch (_) {
    rows = const [];
  }
  if (!context.mounted) return;
  if (rows.isEmpty) {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Belum ada template misi dengan aksi keanggotaan aktif.'),
      ),
    );
    return;
  }
  final picked = await showDialog<WorkTemplate>(
    context: context,
    builder: (ctx) => AlertDialog(
      backgroundColor: kCream,
      title: const Text('Aksi SOP Misi Namlah'),
      content: SizedBox(
        width: double.maxFinite,
        child: ListView.separated(
          shrinkWrap: true,
          itemCount: rows.length,
          separatorBuilder: (_, __) => const Divider(height: 1),
          itemBuilder: (context, index) {
            final row = rows[index];
            return ListTile(
              leading: const Icon(Icons.fact_check_rounded, color: kDeep),
              title: Text(row.name),
              subtitle: Text(
                '${row.templateCode} · ${row.actionCode}'
                '${row.targetRoleCode.isEmpty ? '' : ' · ${row.targetRoleCode}'}',
              ),
              onTap: () => Navigator.of(ctx).pop(row),
            );
          },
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
  if (picked == null || !context.mounted) return;
  await showTemplateActionDialog(
    context,
    template: picked,
    koloniCode: api.identity?.koloniCode,
  );
}

class _TemplateActionDialog extends StatefulWidget {
  final ApiClient api;
  final WorkTemplate template;
  final String koloniCode;

  const _TemplateActionDialog({
    required this.api,
    required this.template,
    required this.koloniCode,
  });

  @override
  State<_TemplateActionDialog> createState() => _TemplateActionDialogState();
}

class _TemplateActionDialogState extends State<_TemplateActionDialog> {
  late Future<List<({int partnerId, String name, String semutId, String role})>>
      _members;
  late Future<List<TemplateAuditRow>> _audit;
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _reason = TextEditingController();
  late final TextEditingController _koloni;
  String? _memberRef;
  bool _isPartnerRef = false;
  String _mode = 'grant';
  String _roleCode = '';
  bool _busy = false;

  bool get _isInvite => widget.template.actionCode == 'invite_member';

  @override
  void initState() {
    super.initState();
    _roleCode = widget.template.targetRoleCode;
    _koloni = TextEditingController(text: widget.koloniCode);
    _members = widget.api.fetchKoloniMemberOptions(koloniCode: widget.koloniCode);
    _audit = widget.api.fetchTemplateAudit(widget.template.id);
  }

  @override
  void dispose() {
    _name.dispose();
    _email.dispose();
    _reason.dispose();
    _koloni.dispose();
    super.dispose();
  }

  void _refreshAudit() {
    if (!mounted) return;
    setState(() => _audit = widget.api.fetchTemplateAudit(widget.template.id));
  }

  Future<void> _submit() async {
    if (_busy) return;
    if (!_isInvite && _memberRef == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Pilih anggota yang akan diubah perannya.')),
      );
      return;
    }
    setState(() => _busy = true);
    try {
      final res = await widget.api.executeTemplateAction(
        templateId: widget.template.id,
        actionCode: widget.template.actionCode,
        koloniCode: _koloni.text,
        name: _isInvite ? _name.text : null,
        email: _isInvite ? _email.text : null,
        roleCode: _isInvite ? _roleCode : null,
        targetRoleCode: _isInvite ? null : _roleCode,
        membershipId: !_isInvite && !_isPartnerRef ? _memberRef : null,
        partnerId: !_isInvite && _isPartnerRef ? _memberRef : null,
        mode: _isInvite ? null : _mode,
        reason: _reason.text,
      );
      if (!mounted) return;
      if (!res.ok) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(res.error ?? 'Aksi template gagal.')),
        );
        return;
      }
      _refreshAudit();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'SOP ${widget.template.templateCode} selesai. ${res.result?['semutId'] ?? ''}',
          ),
        ),
      );
      Navigator.of(context).pop(true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final template = widget.template;
    return AlertDialog(
      backgroundColor: kCream,
      title: Text('SOP: ${template.name}'),
      content: SizedBox(
        width: double.maxFinite,
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              _section('Ringkasan SOP', [
                Text('Kode: ${template.templateCode} · SOP v${template.sopVersion ?? '-'}',
                    style: const TextStyle(fontSize: 12, color: kMuted)),
                const SizedBox(height: 6),
                Text(template.sop.isEmpty ? '-' : template.sop,
                    style: const TextStyle(fontSize: 13, color: kInk)),
              ]),
              if (template.dataFlow.isNotEmpty)
                _section('Alur data yang dipantau', [
                  Wrap(
                    spacing: 6,
                    runSpacing: 4,
                    children: [
                      for (final step in template.dataFlow)
                        Chip(
                          label: Text(step, style: const TextStyle(fontSize: 11)),
                          visualDensity: VisualDensity.compact,
                        ),
                    ],
                  ),
                ]),
              _section(_isInvite ? 'Undang Semut ID baru' : 'Peran ID', [
                TextField(
                  controller: _koloni,
                  decoration: const InputDecoration(
                    labelText: 'Kode koloni',
                    helperText: 'Wajib diisi untuk Ratu/admin lintas koloni.',
                  ),
                  onChanged: (value) => setState(() {
                    _memberRef = null;
                    _members = widget.api.fetchKoloniMemberOptions(
                      koloniCode: value.trim(),
                    );
                  }),
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _name,
                  enabled: _isInvite,
                  decoration: const InputDecoration(labelText: 'Nama'),
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _email,
                  enabled: _isInvite,
                  keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(labelText: 'Email'),
                ),
                const SizedBox(height: 8),
                if (!_isInvite)
                  FutureBuilder<
                      List<({int partnerId, String name, String semutId, String role})>>(
                    future: _members,
                    builder: (context, snapshot) {
                      final members = snapshot.data ?? const [];
                      return DropdownButtonFormField<String>(
                        key: ValueKey(_memberRef),
                        initialValue: _memberRef,
                        isExpanded: true,
                        decoration: const InputDecoration(
                          labelText: 'Anggota koloni',
                        ),
                        items: [
                          for (final member in members)
                            DropdownMenuItem<String>(
                              value: 'partner:${member.partnerId}',
                              child: Text(
                                '${member.name.isEmpty ? member.semutId : member.name} · ${member.role}',
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                        ],
                        onChanged: (value) {
                          if (value == null) return;
                          final parts = value.split(':');
                          setState(() {
                            _memberRef = parts.last;
                            _isPartnerRef = parts.first == 'partner';
                          });
                        },
                      );
                    },
                  ),
                if (!_isInvite) const SizedBox(height: 8),
                DropdownButtonFormField<String>(
                  initialValue: _roleCode,
                  decoration: const InputDecoration(labelText: 'Peran'),
                  items: [
                    if (_isInvite)
                      const DropdownMenuItem<String>(
                          value: 'member', child: Text('member')),
                    for (final role in ['kasir', 'agen'])
                      DropdownMenuItem<String>(value: role, child: Text(role)),
                  ],
                  onChanged: (value) => setState(() => _roleCode = value ?? ''),
                ),
                if (!_isInvite) ...[
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    initialValue: _mode,
                    decoration: const InputDecoration(labelText: 'Keputusan'),
                    items: const [
                      DropdownMenuItem(value: 'grant', child: Text('Beri akses')),
                      DropdownMenuItem(
                          value: 'revoke', child: Text('Blokir akses')),
                    ],
                    onChanged: (value) => setState(() => _mode = value ?? 'grant'),
                  ),
                ],
                const SizedBox(height: 8),
                TextField(
                  controller: _reason,
                  maxLines: 2,
                  decoration: const InputDecoration(
                    labelText: 'Alasan / catatan audit (opsional)',
                  ),
                ),
              ]),
              _section('Riwayat perubahan data', [
                FutureBuilder<List<TemplateAuditRow>>(
                  future: _audit,
                  builder: (context, snapshot) {
                    if (snapshot.connectionState != ConnectionState.done) {
                      return const LinearProgressIndicator(minHeight: 3);
                    }
                    if (snapshot.hasError) {
                      return Text(
                        'Audit gagal dimuat: ${snapshot.error}',
                        style: const TextStyle(
                          fontSize: 12,
                          color: Color(0xFFFF6473),
                        ),
                      );
                    }
                    final rows = snapshot.data ?? const [];
                    if (rows.isEmpty) {
                      return const Text('Belum ada perubahan data dari template ini.',
                          style: TextStyle(fontSize: 12, color: kMuted));
                    }
                    return Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (final row in rows.take(5))
                          Padding(
                            padding: const EdgeInsets.only(bottom: 6),
                            child: Text(
                              '${row.waktu} · ${row.type} · ${row.aktor}'
                              '${row.payload['semutId'] == null ? '' : ' · ${row.payload['semutId']}'}',
                              style: const TextStyle(fontSize: 11, color: kInk),
                            ),
                          ),
                      ],
                    );
                  },
                ),
              ]),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: _busy ? null : () => Navigator.of(context).pop(false),
          child: const Text('Tutup', style: TextStyle(color: kInk)),
        ),
        TextButton.icon(
          onPressed: _busy
              ? null
              : () => showActivityAccessDialog(
                  context,
                  templateCode: template.templateCode,
                  model: 'project.task',
                ),
          icon: const Icon(Icons.lock_open_rounded, size: 16),
          label: const Text('Kelola Akses'),
          style: TextButton.styleFrom(foregroundColor: kDeep),
        ),
        ElevatedButton(
          onPressed: _busy ? null : _submit,
          style: ElevatedButton.styleFrom(
            backgroundColor: kDeep,
            foregroundColor: kCream,
          ),
          child: _busy
              ? const SizedBox(
                  width: 14,
                  height: 14,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Text('Jalankan SOP'),
        ),
      ],
    );
  }

  Widget _section(String title, List<Widget> children) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title,
              style: const TextStyle(
                  fontSize: 13, fontWeight: FontWeight.w700, color: kDeep)),
          const SizedBox(height: 6),
          ...children,
        ],
      ),
    );
  }
}
