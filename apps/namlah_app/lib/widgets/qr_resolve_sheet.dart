import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart' show QrTransaction, rupiah;
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../services/file_saver.dart';
import '../theme.dart';
import '../screens/qr_form_screen.dart';
import '../screens/survey_screen.dart';
import 'identity_card.dart';
import 'qr_landing_preview.dart';

/// Callback hasil resolver — semuanya diinject pemanggil. Backend yang
/// menentukan aksi (field `actions`); UI hanya merender apa yang diizinkan.
class QrResolveActions {
  const QrResolveActions({
    this.onEdit,
    this.onOpenLanding,
    this.onTransactions,
    this.onRevoke,
    this.onExport,
    this.onScanIdentity,
    this.onSurvey,
    this.onRegister,
  });

  final Future<void> Function(Map<String, dynamic> result)? onEdit;
  final Future<void> Function(Map<String, dynamic> result)? onOpenLanding;
  final Future<void> Function(Map<String, dynamic> result)? onTransactions;
  final Future<void> Function(Map<String, dynamic> result)? onRevoke;
  final Future<void> Function(String format, Map<String, dynamic> result)?
  onExport;
  final Future<void> Function(Map<String, dynamic> result)? onScanIdentity;
  final Future<void> Function(Map<String, dynamic> result)? onSurvey;
  final Future<void> Function(Map<String, dynamic> result)? onRegister;
}

/// Resolver + sheet satu langkah: beranda, manajemen QR, dan tracing memakai
/// jalur yang sama. `raw` adalah hasil scan apa adanya (tanpa uppercase).
Future<void> showQrScanFlow(
  BuildContext context,
  String raw, {
  QrResolveActions? actions,
  bool isAdmin = false,
}) async {
  final api = context.read<ApiClient>();
  final effective =
      actions ?? defaultQrResolveActions(context, isAdmin: isAdmin);
  final loading = ScaffoldMessenger.of(context).showSnackBar(
    const SnackBar(
      content: Text('Memverifikasi QR…'),
      duration: Duration(seconds: 3),
    ),
  );
  try {
    final response = await api.resolveQrCode(raw);
    loading.close();
    if (!context.mounted) return;
    // Bawa hasil scan asli supaya aksi daftar tidak kehilangan `raw`.
    final result = <String, dynamic>{...response, 'raw': raw};
    await showQrResolveSheet(
      context,
      result: result,
      raw: raw,
      actions: effective,
    );
  } catch (e) {
    loading.close();
    if (!context.mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          'Gagal memverifikasi QR: ${'$e'.replaceAll('Exception: ', '')}',
        ),
      ),
    );
  }
}

/// Aksi standar sesuai keputusan owner: scan semua peran, mutasi admin saja.
QrResolveActions defaultQrResolveActions(
  BuildContext context, {
  required bool isAdmin,
  Future<void> Function()? onChanged,
}) {
  final api = context.read<ApiClient>();

  Future<int?> idOf(Map<String, dynamic> result) => findQrRecordId(api, result);

  return QrResolveActions(
    onEdit: isAdmin
        ? (result) async {
            final item = await findQrItem(api, result);
            if (!context.mounted) return;
            if (item != null) {
              await Navigator.of(context).push<bool>(
                MaterialPageRoute(builder: (_) => QrFormScreen(existing: item)),
              );
            } else {
              await Navigator.of(context).push<bool>(
                MaterialPageRoute(
                  builder: (_) => QrFormScreen(scanPrefill: result),
                ),
              );
            }
            if (onChanged != null) await onChanged();
          }
        : null,
    onOpenLanding: (result) async {
      final url = _landingUrl(result, api.baseUrl);
      if (!context.mounted) return;
      await showQrLandingPreview(context, url: url, title: _titleOf(result));
    },
    onTransactions: (result) async {
      final id = await idOf(result);
      if (!context.mounted) return;
      if (id == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'QR tidak ditemukan di registry untuk melihat transaksi.',
            ),
          ),
        );
        return;
      }
      await showQrTransactionsSheet(
        context,
        title: 'Transaksi · ${_titleOf(result)}',
        loader: () => api.fetchQrTransactions(id),
      );
    },
    onRevoke: isAdmin
        ? (result) async {
            final id = await idOf(result);
            if (!context.mounted) return;
            if (id == null) {
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('QR tidak ditemukan di registry.'),
                ),
              );
              return;
            }
            final confirmed = await _confirmRevoke(context, _titleOf(result));
            if (!confirmed || !context.mounted) return;
            try {
              await api.revokeQrCode(id);
              if (!context.mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text(
                    'QR dicabut permanen. Kode lama tidak dapat diaktifkan kembali.',
                  ),
                ),
              );
              if (onChanged != null) await onChanged();
            } catch (e) {
              if (!context.mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(content: Text(_cleanRevokeError(api, e))),
              );
            }
          }
        : null,
    onExport: isAdmin
        ? (format, result) async {
            try {
              final data = await api.exportQrRegistry(format);
              if (data['ok'] != true) {
                if (!context.mounted) return;
                final message = '${data['error'] ?? ''}'.trim();
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(
                    content: Text(
                      'Export gagal: ${message.isEmpty || message.toLowerCase() == 'null' ? 'Backend menolak permintaan export.' : message}',
                    ),
                  ),
                );
                return;
              }
              final filename =
                  '${data['filename'] ?? 'qr-registry-${DateTime.now().millisecondsSinceEpoch}.${format.toLowerCase()}'}';
              final content = '${data['content'] ?? ''}';
              final path = await saveBytes(utf8.encode(content), filename);
              if (!context.mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(
                  content: Text(
                    path == filename
                        ? 'Diunduh: $filename'
                        : 'Tersimpan: $path',
                  ),
                ),
              );
            } catch (e) {
              if (!context.mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(
                  content: Text(
                    'Export gagal: ${'$e'.replaceAll('Exception: ', '')}',
                  ),
                ),
              );
            }
          }
        : null,
    onScanIdentity: (result) async {
      final entity = result['entity'];
      final map = entity is Map
          ? Map<String, dynamic>.from(entity)
          : const <String, dynamic>{};
      final semutId = '${map['semutId'] ?? result['identityKey'] ?? ''}'.trim();
      if (semutId.isEmpty || semutId.toLowerCase() == 'null') {
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('QR ini tidak memuat Semut-ID.')),
          );
        }
        return;
      }
      try {
        final card = await api.scanIdentityCard(semutId);
        if (!context.mounted) return;
        await showModalBottomSheet<void>(
          context: context,
          isScrollControlled: true,
          backgroundColor: Colors.transparent,
          builder: (sheetCtx) => DraggableScrollableSheet(
            expand: false,
            initialChildSize: 0.7,
            maxChildSize: 0.92,
            builder: (ctx, scroll) => Container(
              decoration: const BoxDecoration(
                color: kCream,
                borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
              ),
              child: ListView(
                controller: scroll,
                padding: const EdgeInsets.all(16),
                children: [
                  Center(
                    child: Container(
                      width: 44,
                      height: 5,
                      decoration: BoxDecoration(
                        color: const Color(0xFFD5DDD2),
                        borderRadius: BorderRadius.circular(3),
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    card.displayName.isEmpty
                        ? 'Kartu Anggota'
                        : card.displayName,
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      fontWeight: FontWeight.w900,
                      fontSize: 17,
                      color: kInk,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${card.visibleSemutId} · tier ${card.tier}',
                    textAlign: TextAlign.center,
                    style: const TextStyle(fontSize: 11, color: kMuted),
                  ),
                  const SizedBox(height: 14),
                  IdentityCardView(card: card, baseUrl: api.baseUrl),
                  const SizedBox(height: 12),
                ],
              ),
            ),
          ),
        );
      } catch (e) {
        if (!context.mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              'Kartu anggota gagal dibaca: ${'$e'.replaceAll('Exception: ', '')}',
            ),
          ),
        );
      }
    },
    onSurvey: (result) async {
      if (!context.mounted) return;
      await Navigator.of(context).push<void>(
        MaterialPageRoute<void>(
          builder: (_) => SurveyScreen(scanPrefill: result),
        ),
      );
    },
    onRegister: isAdmin
        ? (result) async {
            final raw = '${result['raw'] ?? result['code'] ?? ''}'.trim();
            if (!context.mounted) return;
            await Navigator.of(context).push<bool>(
              MaterialPageRoute(
                builder: (_) => QrFormScreen(
                  scanPrefill: <String, dynamic>{...result, 'raw': raw},
                ),
              ),
            );
            if (onChanged != null) await onChanged();
          }
        : null,
  );
}

/// Cari record QR di registry berdasarkan `id`/`code` hasil resolver.
Future<Map<String, dynamic>?> findQrItem(
  ApiClient api,
  Map<String, dynamic> result,
) async {
  final directId =
      (result['id'] as num?)?.toInt() ?? (result['qrId'] as num?)?.toInt();
  final code = '${result['code'] ?? ''}'.trim();
  if (code.isNotEmpty) {
    final page = await api.fetchQrCodes(q: code, limit: 30);
    for (final item in page.items) {
      if ('${item['code'] ?? ''}'.trim() == code) return item;
    }
    if (page.items.length == 1) return page.items.first;
  }
  if (directId != null && directId > 0) {
    final page = await api.fetchQrCodes(limit: 500);
    for (final item in page.items) {
      if ((item['id'] as num?)?.toInt() == directId) return item;
    }
  }
  return null;
}

Future<int?> findQrRecordId(ApiClient api, Map<String, dynamic> result) async {
  final direct =
      (result['id'] as num?)?.toInt() ?? (result['qrId'] as num?)?.toInt();
  if (direct != null && direct > 0) return direct;
  final item = await findQrItem(api, result);
  return item == null ? null : (item['id'] as num?)?.toInt();
}

String _titleOf(Map<String, dynamic> result) {
  final title = '${result['title'] ?? ''}'.trim();
  if (title.isNotEmpty && title.toLowerCase() != 'null') return title;
  final code = '${result['code'] ?? ''}'.trim();
  return code.isNotEmpty ? 'QR $code' : 'QR Namlah';
}

String _landingUrl(Map<String, dynamic> result, String baseUrl) {
  final raw = '${result['url'] ?? ''}'.trim();
  if (raw.startsWith('http://') || raw.startsWith('https://')) return raw;
  if (raw.isNotEmpty) {
    final root = baseUrl.replaceAll(RegExp(r'/+$'), '');
    return '$root${raw.startsWith('/') ? '' : '/'}$raw';
  }
  final code = '${result['code'] ?? ''}'.trim();
  return code.isEmpty
      ? ''
      : '${baseUrl.replaceAll(RegExp(r'/+$'), '')}/q/$code';
}

Future<bool> _confirmRevoke(BuildContext context, String title) async {
  final typed = TextEditingController();
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: const Text('Cabut QR permanen?'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            '“$title” akan dicabut permanen. Kode lama akan kembali 410 selamanya dan TIDAK ada tombol aktifkan lagi.',
          ),
          const SizedBox(height: 10),
          TextField(
            controller: typed,
            decoration: const InputDecoration(
              labelText: 'Ketik CABUT untuk mengonfirmasi',
            ),
            textCapitalization: TextCapitalization.characters,
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(ctx).pop(false),
          child: const Text('Batal'),
        ),
        FilledButton(
          style: FilledButton.styleFrom(backgroundColor: Colors.redAccent),
          onPressed: () =>
              Navigator.of(ctx).pop(typed.text.trim().toUpperCase() == 'CABUT'),
          child: const Text('Cabut permanen'),
        ),
      ],
    ),
  );
  typed.dispose();
  return ok == true;
}

/// Pesan gagal cabut: pakai formatter klien agar body 409/backend tidak
/// tampil sebagai dump `DioException`, tanpa menggandakan awalan pesan.
String _cleanRevokeError(ApiClient api, Object error) {
  final message = api
      .errorMessage(error, 'Gagal mencabut QR.')
      .trim()
      .replaceFirst(RegExp(r'^Exception:\s*'), '');
  if (message.isEmpty || message.toLowerCase() == 'null') {
    return 'Gagal mencabut QR.';
  }
  if (message.toLowerCase().startsWith('gagal mencabut qr')) return message;
  return 'Gagal mencabut QR: $message';
}

Future<void> showQrResolveSheet(
  BuildContext context, {
  required Map<String, dynamic> result,
  required String raw,
  required QrResolveActions actions,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    builder: (sheetContext) =>
        QrResolveSheet(result: result, raw: raw, actions: actions),
  );
}

class QrResolveSheet extends StatelessWidget {
  const QrResolveSheet({
    super.key,
    required this.result,
    required this.raw,
    required this.actions,
  });

  final Map<String, dynamic> result;
  final String raw;
  final QrResolveActions actions;

  @override
  Widget build(BuildContext context) {
    final ok = result['ok'] == true;
    final revoked =
        '${result['status'] ?? ''}' == 'revoked' ||
        '${result['error'] ?? ''}'.toLowerCase().contains('dicabut');
    final canAct = ok && !revoked;
    final effectiveActions = _effectiveActions(result);
    // QR belum terdaftar: backend/admin bisa menawarkan "Daftarkan QR".
    if (!ok &&
        actions.onRegister != null &&
        !effectiveActions.contains('register')) {
      effectiveActions.add('register');
    }
    final entity = result['entity'];
    final entityMap = entity is Map
        ? Map<String, dynamic>.from(entity)
        : const <String, dynamic>{};

    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.68,
      minChildSize: 0.4,
      maxChildSize: 0.92,
      builder: (context, scrollController) => Container(
        decoration: const BoxDecoration(
          color: kCream,
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
        child: ListView(
          controller: scrollController,
          padding: const EdgeInsets.all(18),
          children: [
            Center(
              child: Container(
                width: 44,
                height: 5,
                decoration: BoxDecoration(
                  color: const Color(0xFFD5DDD2),
                  borderRadius: BorderRadius.circular(3),
                ),
              ),
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Container(
                  width: 42,
                  height: 42,
                  decoration: BoxDecoration(
                    color: revoked
                        ? const Color(0xFFFEECEC)
                        : const Color(0xFFE4F5EA),
                    borderRadius: BorderRadius.circular(13),
                  ),
                  child: Icon(
                    revoked ? Icons.block_rounded : Icons.qr_code_2_rounded,
                    color: revoked ? Colors.redAccent : kGreen,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        ok
                            ? _titleOf(result)
                            : (revoked
                                  ? 'QR ini dicabut permanen'
                                  : 'QR belum terdaftar'),
                        style: const TextStyle(
                          fontWeight: FontWeight.w900,
                          fontSize: 16,
                          color: kInk,
                        ),
                      ),
                      Text(
                        ok
                            ? 'Terverifikasi oleh resolver Namlah'
                            : '${result['error'] ?? ''}',
                        style: const TextStyle(fontSize: 11, color: kMuted),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            if (ok) ...[
              _infoCard([
                ('Kode', '${result['code'] ?? ''}'),
                ('Jenis identitas', '${result['identityType'] ?? '-'}'),
                ('Kunci identitas', '${result['identityKey'] ?? '-'}'),
                ('Status', '${result['status'] ?? '-'}'),
                ('Kategori QR', '${result['kind'] ?? '-'}'),
                ('Tier akses', '${result['tier'] ?? '-'}'),
                if ('${entityMap['semutId'] ?? ''}'.isNotEmpty)
                  ('Semut-ID', '${entityMap['semutId']}'),
                if ('${entityMap['serial'] ?? ''}'.isNotEmpty)
                  ('Serial', '${entityMap['serial']}'),
                if ((entityMap['productId'] as num?)?.toInt() != null &&
                    (entityMap['productId'] as num).toInt() > 0)
                  ('Produk ID', '${(entityMap['productId'] as num).toInt()}'),
              ]),
              const SizedBox(height: 12),
              SelectableText(
                _landingUrl(result, ''),
                style: const TextStyle(fontSize: 11, color: kMuted),
              ),
            ] else
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: const Color(0xFFE4E8DE)),
                ),
                child: Text(
                  revoked
                      ? 'Kartu/QR ini sudah dicabut permanen. Hubungi Admin Institute untuk identitas pengganti — kode lama tidak dihidupkan kembali.'
                      : 'Kode yang dipindai belum ada di registry Namlah. Hanya Admin Institute yang bisa mendaftarkannya.',
                  style: const TextStyle(
                    fontSize: 12,
                    color: kInk,
                    height: 1.4,
                  ),
                ),
              ),
            const SizedBox(height: 16),
            if (canAct)
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  if (effectiveActions.contains('edit') &&
                      actions.onEdit != null)
                    _action(
                      icon: Icons.edit_rounded,
                      label: 'Edit',
                      color: kDeep,
                      onTap: () => _run(context, () => actions.onEdit!(result)),
                    ),
                  if (effectiveActions.contains('open_landing') &&
                      actions.onOpenLanding != null)
                    _action(
                      icon: Icons.open_in_new_rounded,
                      label: 'Buka landing',
                      color: kGreen,
                      onTap: () =>
                          _run(context, () => actions.onOpenLanding!(result)),
                    ),
                  if (effectiveActions.contains('transactions') &&
                      actions.onTransactions != null)
                    _action(
                      icon: Icons.receipt_long_rounded,
                      label: 'Transaksi',
                      color: const Color(0xFF0F766E),
                      onTap: () =>
                          _run(context, () => actions.onTransactions!(result)),
                    ),
                  if (effectiveActions.contains('scan_identity') &&
                      actions.onScanIdentity != null)
                    _action(
                      icon: Icons.badge_outlined,
                      label: 'Pindai kartu anggota',
                      color: const Color(0xFFB45309),
                      onTap: () =>
                          _run(context, () => actions.onScanIdentity!(result)),
                    ),
                  if (effectiveActions.contains('survey_prefill') &&
                      actions.onSurvey != null)
                    _action(
                      icon: Icons.assignment_rounded,
                      label: 'Isi survey',
                      color: const Color(0xFF6D28D9),
                      onTap: () =>
                          _run(context, () => actions.onSurvey!(result)),
                    ),
                  if (effectiveActions.contains('revoke') &&
                      actions.onRevoke != null &&
                      !revoked)
                    _action(
                      icon: Icons.block_rounded,
                      label: 'Cabut permanen',
                      color: Colors.redAccent,
                      onTap: () =>
                          _run(context, () => actions.onRevoke!(result)),
                    ),
                  if (effectiveActions.contains('export') &&
                      actions.onExport != null)
                    _action(
                      icon: Icons.download_rounded,
                      label: 'Export',
                      color: kDeep,
                      onTap: () => _pickExportFormat(context),
                    ),
                ],
              )
            else ...[
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  if (effectiveActions.contains('register') &&
                      actions.onRegister != null)
                    _action(
                      icon: Icons.add_rounded,
                      label: 'Daftarkan QR',
                      color: kGreen,
                      onTap: () =>
                          _run(context, () => actions.onRegister!(result)),
                    ),
                  _action(
                    icon: Icons.link_rounded,
                    label: 'Buka link',
                    color: kDeep,
                    onTap: () async {
                      final uri = Uri.tryParse(raw);
                      if (uri == null ||
                          (uri.scheme != 'http' && uri.scheme != 'https')) {
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                              content: Text(
                                'Hasil scan bukan URL yang bisa dibuka.',
                              ),
                            ),
                          );
                        }
                        return;
                      }
                      await showQrLandingPreview(
                        context,
                        url: raw,
                        title: 'Landing QR',
                      );
                    },
                  ),
                ],
              ),
              if (actions.onRegister == null)
                const Padding(
                  padding: EdgeInsets.only(top: 10),
                  child: Text(
                    'Hubungi Admin Institute bila QR ini memang harus terdaftar.',
                    style: TextStyle(fontSize: 11, color: kMuted),
                  ),
                ),
            ],
            const SizedBox(height: 16),
          ],
        ),
      ),
    );
  }

  List<String> _effectiveActions(Map<String, dynamic> data) {
    final rawActions = data['actions'];
    if (rawActions is List && rawActions.isNotEmpty) {
      return rawActions.map((e) => '$e').toList();
    }
    // Fallback bila backend belum mengirim `actions` (kompatibilitas mundur).
    // Selalu kembalikan list mutable agar caller bisa menambah `register`.
    final tier = '${data['tier'] ?? ''}';
    if (tier == 'admin') {
      return ['edit', 'open_landing', 'transactions', 'revoke', 'export'];
    }
    if (tier == 'ops' || tier == 'owner') {
      return ['open_landing', 'transactions', 'scan_identity'];
    }
    if (tier == 'surveyor') return ['open_landing', 'survey_prefill'];
    return ['open_landing'];
  }

  Widget _infoCard(List<(String, String)> rows) {
    return Container(
      padding: const EdgeInsets.fromLTRB(14, 10, 14, 10),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE4E8DE)),
      ),
      child: Column(
        children: [
          for (final (label, value) in rows)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 3),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SizedBox(
                    width: 112,
                    child: Text(
                      label,
                      style: const TextStyle(
                        fontSize: 10.5,
                        color: kMuted,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  Expanded(
                    child: Text(
                      value,
                      style: const TextStyle(
                        fontSize: 11.5,
                        color: kInk,
                        fontWeight: FontWeight.w800,
                        fontFamily: 'monospace',
                      ),
                    ),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }

  Widget _action({
    required IconData icon,
    required String label,
    required Color color,
    required Future<void> Function() onTap,
  }) {
    return FilledButton.icon(
      onPressed: onTap,
      style: FilledButton.styleFrom(
        backgroundColor: color,
        foregroundColor: Colors.white,
        shape: const StadiumBorder(),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
      ),
      icon: Icon(icon, size: 17),
      label: Text(
        label,
        style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12),
      ),
    );
  }

  Future<void> _run(
    BuildContext context,
    Future<void> Function() callback,
  ) async {
    // Tutup sheet lebih dulu. Memanggil callback sebelum pop bisa membuat
    // pop() menutup halaman baru yang justru dibuka callback tersebut.
    final navigator = Navigator.of(context);
    if (navigator.canPop()) navigator.pop();
    await callback();
  }

  Future<void> _pickExportFormat(BuildContext context) async {
    final format = await showModalBottomSheet<String>(
      context: context,
      backgroundColor: kCream,
      showDragHandle: true,
      builder: (ctx) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'Export registry QR',
              style: TextStyle(
                fontWeight: FontWeight.w900,
                fontSize: 16,
                color: kInk,
              ),
            ),
            ListTile(
              leading: const Icon(Icons.table_chart_rounded, color: kGreen),
              title: const Text('CSV'),
              onTap: () => Navigator.of(ctx).pop('csv'),
            ),
            ListTile(
              leading: const Icon(Icons.data_object_rounded, color: kDeep),
              title: const Text('JSON'),
              onTap: () => Navigator.of(ctx).pop('json'),
            ),
          ],
        ),
      ),
    );
    if (format == null || !context.mounted) return;
    await _run(context, () => actions.onExport!(format, result));
  }
}

/// Tampilkan transaksi pemilik QR — nominal penuh hanya untuk tier berhak.
Future<void> showQrTransactionsSheet(
  BuildContext context, {
  required Future<Map<String, dynamic>> Function() loader,
  String title = 'Transaksi Pemilik QR',
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    builder: (sheetContext) =>
        _QrTransactionsSheet(title: title, loader: loader),
  );
}

class _QrTransactionsSheet extends StatefulWidget {
  const _QrTransactionsSheet({required this.title, required this.loader});
  final String title;
  final Future<Map<String, dynamic>> Function() loader;

  @override
  State<_QrTransactionsSheet> createState() => _QrTransactionsSheetState();
}

class _QrTransactionsSheetState extends State<_QrTransactionsSheet> {
  late final Future<Map<String, dynamic>> _future = widget.loader();

  @override
  Widget build(BuildContext context) {
    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.78,
      minChildSize: 0.4,
      maxChildSize: 0.94,
      builder: (context, scrollController) => Container(
        decoration: const BoxDecoration(
          color: kCream,
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
        child: ListView(
          controller: scrollController,
          padding: const EdgeInsets.all(18),
          children: [
            Center(
              child: Container(
                width: 44,
                height: 5,
                decoration: BoxDecoration(
                  color: const Color(0xFFD5DDD2),
                  borderRadius: BorderRadius.circular(3),
                ),
              ),
            ),
            const SizedBox(height: 12),
            Text(
              widget.title,
              style: const TextStyle(
                fontWeight: FontWeight.w900,
                fontSize: 17,
                color: kInk,
              ),
            ),
            const SizedBox(height: 4),
            const Text(
              'Semua order pemilik QR · nominal penuh · terbaru lebih dulu',
              style: TextStyle(fontSize: 11, color: kMuted),
            ),
            const SizedBox(height: 14),
            FutureBuilder<Map<String, dynamic>>(
              future: _future,
              builder: (context, snap) {
                if (snap.connectionState != ConnectionState.done) {
                  return const Padding(
                    padding: EdgeInsets.all(28),
                    child: Center(
                      child: CircularProgressIndicator(color: kGreen),
                    ),
                  );
                }
                if (snap.hasError) {
                  return Padding(
                    padding: const EdgeInsets.all(20),
                    child: Text(
                      'Gagal memuat transaksi: ${snap.error}',
                      style: const TextStyle(color: Colors.redAccent),
                    ),
                  );
                }
                final data = snap.data ?? const <String, dynamic>{};
                final items =
                    (data['items'] is List
                            ? data['items'] as List
                            : const <Object?>[])
                        .whereType<Map>()
                        .map((e) => Map<String, dynamic>.from(e))
                        .toList();
                if (items.isEmpty) {
                  return const Padding(
                    padding: EdgeInsets.symmetric(vertical: 30),
                    child: Center(
                      child: Text(
                        'Belum ada transaksi untuk pemilik QR ini.',
                        style: TextStyle(color: kMuted),
                      ),
                    ),
                  );
                }
                return Column(
                  children: [
                    for (final item in items) _transactionCard(item),
                    const SizedBox(height: 6),
                    Align(
                      alignment: Alignment.centerLeft,
                      child: Text(
                        'Total ditampilkan: ${data['total'] ?? items.length}',
                        style: const TextStyle(
                          fontSize: 10.5,
                          color: kMuted,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _transactionCard(Map<String, dynamic> item) {
    final tx = QrTransaction.fromJson(item);
    final amount = tx.amountTotal;
    final lineLabels = tx.lines.map((line) {
      final label = '${line['name'] ?? line['product'] ?? ''}'.trim();
      final qty = line['qty'];
      return '• ${label.isEmpty ? '-' : label}${qty == null ? '' : ' × $qty'}';
    }).toList();
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE4E8DE)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  tx.name.isEmpty ? 'Order' : tx.name,
                  style: const TextStyle(
                    fontWeight: FontWeight.w900,
                    fontSize: 12.5,
                    color: kInk,
                  ),
                ),
              ),
              Text(
                rupiah(amount),
                style: const TextStyle(
                  fontWeight: FontWeight.w900,
                  fontSize: 13,
                  color: kGreen,
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Row(
            children: [
              Text(
                tx.date.isEmpty ? '-' : tx.date,
                style: const TextStyle(fontSize: 10.5, color: kMuted),
              ),
              const SizedBox(width: 10),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                decoration: BoxDecoration(
                  color: const Color(0xFFE4F5EA),
                  borderRadius: BorderRadius.circular(999),
                ),
                child: Text(
                  tx.state.isEmpty ? '-' : tx.state,
                  style: const TextStyle(
                    fontSize: 8.5,
                    fontWeight: FontWeight.w900,
                    color: kGreen,
                  ),
                ),
              ),
            ],
          ),
          if (lineLabels.isNotEmpty) ...[
            const SizedBox(height: 6),
            for (final label in lineLabels)
              Padding(
                padding: const EdgeInsets.only(top: 2),
                child: Text(
                  label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 10, color: kMuted),
                ),
              ),
          ],
        ],
      ),
    );
  }
}
