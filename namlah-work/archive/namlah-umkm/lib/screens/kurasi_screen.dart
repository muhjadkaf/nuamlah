import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';

/// Antrean kurasi katalog untuk Ratu koloni: usulan produk/jasa menunggu keputusan.
class KurasiScreen extends StatefulWidget {
  const KurasiScreen({super.key});

  @override
  State<KurasiScreen> createState() => _KurasiScreenState();
}

class _KurasiScreenState extends State<KurasiScreen> {
  late Future<List<KurasiItem>> _future;
  final Set<int> _busy = {};

  @override
  void initState() {
    super.initState();
    _future = context.read<ApiClient>().fetchKurasiQueue();
  }

  Future<void> _reload() async {
    setState(() {
      _future = context.read<ApiClient>().fetchKurasiQueue();
    });
  }

  Future<void> _spend(int submissionId, Future<String?> Function() action, String ok) async {
    setState(() => _busy.add(submissionId));
    final error = await action();
    if (!mounted) return;
    setState(() => _busy.remove(submissionId));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(error ?? ok), backgroundColor: error == null ? kAccent : null),
    );
    await _reload();
  }

  Future<void> _reject(BuildContext context, KurasiItem item) async {
    final controller = TextEditingController(text: 'Tidak sesuai');
    String? reason;
    try {
      reason = await showDialog<String>(
        context: context,
        builder: (ctx) => AlertDialog(
          backgroundColor: kSurface2,
          title: const Text('Tolak usulan', style: TextStyle(color: kInk, fontWeight: FontWeight.w800, fontSize: 16)),
          content: TextField(
            controller: controller,
            maxLength: 140,
            style: const TextStyle(color: kInk),
            decoration: const InputDecoration(
              hintText: 'Alasan penolakan…',
              hintStyle: TextStyle(color: kMuted),
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Batal', style: TextStyle(color: kMuted))),
            FilledButton(
              style: FilledButton.styleFrom(backgroundColor: const Color(0xFF7F1D1D), foregroundColor: kInk),
              onPressed: () => Navigator.of(ctx).pop(controller.text.trim()),
              child: const Text('Tolak'),
            ),
          ],
        ),
      );
    } finally {
      controller.dispose();
    }
    if (reason == null || !context.mounted) return;
    final reasonText = reason.trim().isEmpty ? 'Tidak sesuai' : reason.trim();
    await _spend(item.submissionId, () => context.read<ApiClient>().rejectKurasi(item.submissionId, reasonText), 'Usulan ditolak');
  }

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      color: kAccent,
      onRefresh: _reload,
      child: FutureBuilder<List<KurasiItem>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator(color: kAccent));
          }
          if (snapshot.hasError) {
            return ListView(
              padding: const EdgeInsets.all(24),
              children: [
                const SizedBox(height: 40),
                const Icon(Icons.wifi_off_rounded, size: 44, color: kMuted),
                const SizedBox(height: 12),
                Center(child: Text('${snapshot.error}', textAlign: TextAlign.center, style: const TextStyle(color: kMuted, fontSize: 12))),
                const SizedBox(height: 16),
                Center(
                  child: OutlinedButton(onPressed: _reload, child: const Text('Coba lagi')),
                ),
              ],
            );
          }
          final items = snapshot.data ?? const [];
          if (items.isEmpty) {
            return ListView(
              padding: const EdgeInsets.all(24),
              children: const [
                SizedBox(height: 64),
                Icon(Icons.task_alt_rounded, size: 52, color: kAccent),
                SizedBox(height: 12),
                Center(child: Text('Antrean kurasi kosong', style: TextStyle(color: kInk, fontWeight: FontWeight.w800, fontSize: 15))),
                SizedBox(height: 6),
                Center(child: Text('Semua usulan koloni sudah diproses.', style: TextStyle(color: kMuted, fontSize: 12))),
              ],
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.all(12),
            itemCount: items.length,
            separatorBuilder: (_, _) => const SizedBox(height: 10),
            itemBuilder: (context, index) {
              final item = items[index];
              final busy = _busy.contains(item.submissionId);
              return Card(
                color: kSurface2,
                child: Padding(
                  padding: const EdgeInsets.all(10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          DataImage(image: item.image, size: 60, radius: 10),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(item.name, maxLines: 2, overflow: TextOverflow.ellipsis,
                                    style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: kInk, height: 1.25)),
                                const SizedBox(height: 3),
                                Text('${item.price.toStringAsFixed(0)} · ${item.uom}', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 12, color: kAccent)),
                                const SizedBox(height: 3),
                                Text('${item.kind}${item.category.isNotEmpty ? ' · ${item.category}' : ''}',
                                    maxLines: 1, overflow: TextOverflow.ellipsis,
                                    style: const TextStyle(fontSize: 9.5, color: kMuted)),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text('Oleh ${item.submittedBy.isEmpty ? 'tanpa nama' : item.submittedBy}${item.createdAt.isNotEmpty ? ' · ${item.createdAt}' : ''}',
                          style: const TextStyle(fontSize: 10, color: kFaint)),
                      if (item.notes.isNotEmpty) ...[
                        const SizedBox(height: 6),
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(8),
                          decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(8)),
                          child: Text(item.notes, style: const TextStyle(fontSize: 11, color: kMuted, height: 1.35)),
                        ),
                      ],
                      const SizedBox(height: 8),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.end,
                        children: [
                          TextButton.icon(
                            onPressed: busy ? null : () => _reject(context, item),
                            icon: const Icon(Icons.close_rounded, size: 16),
                            label: const Text('Tolak'),
                            style: TextButton.styleFrom(foregroundColor: const Color(0xFFF87171)),
                          ),
                          const SizedBox(width: 8),
                          busy
                              ? const Padding(
                                  padding: EdgeInsets.symmetric(horizontal: 12),
                                  child: SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kAccent)),
                                )
                              : FilledButton.icon(
                                  onPressed: () => _spend(item.submissionId, () => context.read<ApiClient>().approveKurasi(item.submissionId), 'Produk diterbitkan'),
                                  icon: const Icon(Icons.check_rounded, size: 16),
                                  label: const Text('Terbitkan'),
                                  style: FilledButton.styleFrom(backgroundColor: kAccent, foregroundColor: kBg),
                                ),
                        ],
                      ),
                    ],
                  ),
                ),
              );
            },
          );
        },
      ),
    );
  }
}
