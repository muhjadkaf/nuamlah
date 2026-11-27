import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../home_shell_scope.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/collapsible_banner.dart';
import '../widgets/empty_state.dart';

/// Pesanan Saya — riwayat sale.order pelanggan dari `GET /api/orders/mine`.
/// Menampilkan ringkasan (jumlah & nilai belanja) dan daftar pesanan terbaru.
class CustomerOrdersScreen extends StatefulWidget {
  const CustomerOrdersScreen({super.key});

  @override
  State<CustomerOrdersScreen> createState() => _CustomerOrdersScreenState();
}

class _CustomerOrdersScreenState extends State<CustomerOrdersScreen> {
  late Future<({List<CustomerOrder> orders, CustomerSummary summary})> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<({List<CustomerOrder> orders, CustomerSummary summary})> _load() async {
    final api = context.read<ApiClient>();
    final results = await Future.wait([api.fetchMyOrders(), api.fetchMySummary()]);
    return (orders: results[0] as List<CustomerOrder>, summary: results[1] as CustomerSummary);
  }

  Future<void> _refresh() async {
    final future = _load();
    setState(() => _future = future);
    await future.catchError((_) => (orders: const <CustomerOrder>[], summary: const CustomerSummary()));
  }

  @override
  Widget build(BuildContext context) {
    final shell = HomeShellScope.of(context);

    return Column(
      children: [
        CollapsibleBanner(
          title: shell.title,
          subtitle: shell.subtitle,
        ),
        Expanded(
          child: FutureBuilder<({List<CustomerOrder> orders, CustomerSummary summary})>(
            future: _future,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Center(child: CircularProgressIndicator(color: kGreen));
              }
              if (snapshot.hasError) {
                return EmptyState(
                  icon: '📡',
                  title: 'Gagal memuat pesanan',
                  description: '${snapshot.error}',
                  actionLabel: 'Coba lagi',
                  onAction: _refresh,
                );
              }
              final data = snapshot.data!;
              final orders = data.orders;
              if (orders.isEmpty) {
                return EmptyState(
                  icon: '🧾',
                  title: 'Belum ada pesanan',
                  description: 'Pesanan yang Anda buat di LokalMart akan tampil di sini.',
                  actionLabel: 'Muat ulang',
                  onAction: _refresh,
                );
              }
              return RefreshIndicator(
                color: kGreen,
                onRefresh: _refresh,
                child: ListView.builder(
                  padding: const EdgeInsets.fromLTRB(14, 16, 14, 130),
                  itemCount: orders.length + 1,
                  itemBuilder: (context, index) {
                    if (index == 0) return _SummaryCard(summary: data.summary);
                    return Padding(
                      padding: const EdgeInsets.only(top: 10),
                      child: _OrderCard(order: orders[index - 1]),
                    );
                  },
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({required this.summary});

  final CustomerSummary summary;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            _SummaryCell(label: 'Pesanan', value: '${summary.count}'),
            _SummaryCell(label: 'Menunggu', value: '${summary.waiting}'),
            _SummaryCell(label: 'Selesai', value: '${summary.done}'),
            _SummaryCell(label: 'Total belanja', value: rupiah(summary.total), wide: true),
          ],
        ),
      ),
    );
  }
}

class _SummaryCell extends StatelessWidget {
  const _SummaryCell({required this.label, required this.value, this.wide = false});

  final String label;
  final String value;
  final bool wide;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      flex: wide ? 2 : 1,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(value, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w900, color: kDeep)),
          const SizedBox(height: 2),
          Text(label.toUpperCase(), style: const TextStyle(fontSize: 8, fontWeight: FontWeight.w800, letterSpacing: 0.8, color: kMuted)),
        ],
      ),
    );
  }
}

({String label, Color bg, Color fg}) _stateMeta(String state) {
  switch (state.toLowerCase()) {
    case 'draft':
      return (label: 'Menunggu konfirmasi', bg: const Color(0xFFFBF3D9), fg: const Color(0xFF8A5A00));
    case 'sent':
      return (label: 'Terkirim ke koloni', bg: const Color(0xFFE3EDFB), fg: const Color(0xFF1D4E89));
    case 'sale':
      return (label: 'Sedang disiapkan', bg: const Color(0xFFEAF1EA), fg: kDeep);
    case 'done':
      return (label: 'Selesai', bg: const Color(0xFFE2F4E9), fg: kGreen);
    case 'cancel':
      return (label: 'Dibatalkan', bg: const Color(0xFFFBE9E4), fg: const Color(0xFFB3372A));
    default:
      return (label: state, bg: const Color(0xFFEAF1EA), fg: kDeep);
  }
}

class _OrderCard extends StatelessWidget {
  const _OrderCard({required this.order});

  final CustomerOrder order;

  @override
  Widget build(BuildContext context) {
    final meta = _stateMeta(order.state);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(order.name.isEmpty ? 'Pesanan' : order.name, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: kDeep)),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                  decoration: BoxDecoration(color: meta.bg, borderRadius: BorderRadius.circular(999)),
                  child: Text(meta.label, style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: meta.fg)),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Row(
              children: [
                const Icon(Icons.schedule_rounded, size: 13, color: kMuted),
                const SizedBox(width: 4),
                Text(timeAgo(order.dateOrder), style: const TextStyle(fontSize: 11, color: kMuted)),
                const SizedBox(width: 12),
                const Icon(Icons.shopping_bag_outlined, size: 13, color: kMuted),
                const SizedBox(width: 4),
                Text('${order.items} item', style: const TextStyle(fontSize: 11, color: kMuted)),
                const Spacer(),
                Text(rupiah(order.amountTotal), style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w900, color: kDeep)),
              ],
            ),
            if (order.note.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text(order.note, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: kMuted, fontStyle: FontStyle.italic)),
            ],
          ],
        ),
      ),
    );
  }
}
