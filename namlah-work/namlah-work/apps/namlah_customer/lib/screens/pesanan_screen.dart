import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';

class PesananScreen extends StatefulWidget {
  const PesananScreen({super.key});

  @override
  State<PesananScreen> createState() => _PesananScreenState();
}

class _PesananScreenState extends State<PesananScreen> {
  List<CustomerOrder> _orders = const [];
  CustomerSummary _summary = const CustomerSummary();
  bool _loading = true;
  bool _syncing = false;
  String? _error;

  Future<void> _syncNow() async {
    final api = context.read<ApiClient>();
    final messenger = ScaffoldMessenger.of(context);
    setState(() => _syncing = true);
    final sent = await api.syncOfflineOrders();
    if (!mounted) return;
    setState(() => _syncing = false);
    messenger.showSnackBar(SnackBar(
      content: Text(sent > 0 ? '$sent pesanan terkirim ke server.' : 'Belum bisa mengirim — periksa jaringan Anda.'),
    ));
    if (sent > 0) await _load();
  }

  Future<void> _dropQueued(QueuedOrder order) async {
    final api = context.read<ApiClient>();
    await api.offline.remove(order.id);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Pesanan tertunda dihapus.')));
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    try {
      final results = await Future.wait([api.fetchMyOrders(), api.fetchMySummary()]);
      // Sambil menyegarkan, coba kirim pesanan tertunda bila jaringan kembali.
      unawaited(api.syncOfflineOrders().catchError((_) => 0));
      if (!mounted) return;
      setState(() {
        _orders = results[0] as List<CustomerOrder>;
        _summary = results[1] as CustomerSummary;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: Colors.white));
    return RefreshIndicator(
      color: Colors.white,
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 24),
        children: [
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 14),
              child: Card(
                color: kSurface2,
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                  child: Row(
                    children: [
                      const Icon(Icons.cloud_off_rounded, size: 20, color: Color(0xFFF59E0B)),
                      const SizedBox(width: 10),
                      Expanded(child: Text('Riwayat gagal dimuat: $_error', style: const TextStyle(color: kMuted, fontSize: 10.5, height: 1.3))),
                      TextButton(onPressed: _load, child: const Text('Ulangi', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800))),
                    ],
                  ),
                ),
              ),
            ),
          if (_error == null)
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Pesanan & Pelacakan', style: TextStyle(fontFamily: kFontDisplay, fontSize: 17, fontWeight: FontWeight.w800, letterSpacing: -0.3, color: kInk)),
                      SizedBox(height: 3),
                      Text('Status pengiriman langsung koloni', style: TextStyle(fontSize: 11.5, color: kMuted)),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(color: kEmerald.withValues(alpha: 0.15), borderRadius: BorderRadius.circular(999)),
                  child: Text('${_orders.length} Aktif', style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: kEmerald)),
                ),
              ],
            ),
          if (_error == null) const SizedBox(height: 14),
          if (_error == null)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Row(
                children: [
                  Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [const Text('TOTAL PESANANMU', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)), const SizedBox(height: 4), Text('${_summary.count}', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 26, color: kInk))])),
                  const SizedBox(width: 16),
                  Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text('NILAI TOTAL', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)), const SizedBox(height: 4), Text(rupiah(_summary.total), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 18, color: kInk))])),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          AnimatedBuilder(
            animation: context.read<ApiClient>().offline,
            builder: (context, _) {
              final queued = context.read<ApiClient>().offline.queue;
              if (queued.isEmpty) return const SizedBox.shrink();
              return Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Text('MENUNGGU SINKRONISASI', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: Color(0xFFF59E0B))),
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 1),
                        decoration: BoxDecoration(color: const Color(0xFFF59E0B), borderRadius: BorderRadius.circular(999)),
                        child: Text('${queued.length}', style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Colors.black)),
                      ),
                      const Spacer(),
                      _syncing
                          ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kMuted))
                          : TextButton.icon(
                              onPressed: _syncNow,
                              icon: const Icon(Icons.cloud_upload_outlined, size: 16),
                              label: const Text('Kirim sekarang', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800)),
                            ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  ...queued.map((order) => _PendingCard(order: order, onDrop: () => _dropQueued(order))),
                  const SizedBox(height: 14),
                ],
              );
            },
          ),
          if (_error == null) ...[
            const Text('RIWAYAT PESANAN', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
            const SizedBox(height: 8),
          ],
          if (_error != null)
            const SizedBox.shrink()
          else if (_orders.isEmpty)
            const Padding(padding: EdgeInsets.symmetric(vertical: 30), child: Center(child: Column(children: [Icon(Icons.receipt_long_outlined, size: 44, color: kFaint), SizedBox(height: 10), Text('Belum ada pesanan.', style: TextStyle(color: kMuted))])))
          else
            ..._orders.map((order) => Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Card(
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Column(
                        children: [
                          Row(
                            children: [
                              Container(width: 44, height: 44, decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(12)), alignment: Alignment.center, child: const Icon(Icons.receipt_rounded, size: 20, color: kMuted)),
                              const SizedBox(width: 10),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Row(
                                      children: [
                                        Expanded(child: Text(order.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk))),
                                        _StatusChip(state: order.state),
                                      ],
                                    ),
                                    const SizedBox(height: 2),
                                    Text('${shortDate(order.dateOrder)} · ${order.items} item', style: const TextStyle(fontSize: 10.5, color: kMuted)),
                                  ],
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 10),
                          Row(
                            children: [
                              const Expanded(child: Text('Total', style: TextStyle(color: kMuted, fontSize: 12))),
                              Text(rupiah(order.amountTotal), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 15, color: kGold)),
                            ],
                          ),
                          const SizedBox(height: 12),
                          _OrderTracker(state: order.state),
                        ],
                      ),
                    ),
                  ),
                )),
        ],
      ),
    );
  }
}

class _OrderTracker extends StatelessWidget {
  static const _steps = ['Diterima Koloni', 'Kurir Menjemput', 'Dalam Perjalanan', 'Tiba di Tujuan'];

  final String state;

  const _OrderTracker({required this.state});

  int get _step {
    final s = state.toLowerCase();
    if (s.contains('done') || s.contains('selesai') || s.contains('tiba')) return 3;
    if (s.contains('sale') || s.contains('kirim') || s.contains('transit') || s.contains('jalan')) return 2;
    if (s.contains('pick') || s.contains('jemput') || s.contains('siap')) return 1;
    return 0;
  }

  @override
  Widget build(BuildContext context) {
    final step = _step;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        GridView.builder(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount: 4, childAspectRatio: 3.4, mainAxisSpacing: 4, crossAxisSpacing: 6),
          itemCount: _steps.length,
          itemBuilder: (context, i) {
            final reached = i <= step;
            return Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  height: 5,
                  decoration: BoxDecoration(color: reached ? kEmerald : Colors.white.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(999)),
                ),
                const SizedBox(height: 4),
                Text(
                  _steps[i],
                  maxLines: 2,
                  style: TextStyle(fontSize: 8, fontWeight: reached ? FontWeight.w700 : FontWeight.w500, color: reached ? kInk : kMuted, height: 1.1),
                ),
              ],
            );
          },
        ),
        const SizedBox(height: 10),
        Row(
          children: [
            const Icon(Icons.two_wheeler_rounded, size: 14, color: kGold),
            const SizedBox(width: 6),
            const Expanded(child: Text('Kurir Semut Koloni', style: TextStyle(fontSize: 10.5, color: kMuted))),
            Text(_steps[step], style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: kEmerald)),
          ],
        ),
      ],
    );
  }
}

class _PendingCard extends StatelessWidget {
  final QueuedOrder order;
  final VoidCallback onDrop;

  const _PendingCard({required this.order, required this.onDrop});

  @override
  Widget build(BuildContext context) {
    final d = DateTime.fromMillisecondsSinceEpoch(order.createdAt);
    final stamp = '${d.day.toString().padLeft(2, '0')}/${d.month.toString().padLeft(2, '0')}/${d.year} ${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            children: [
              Row(
                children: [
                  Container(width: 44, height: 44, decoration: BoxDecoration(color: const Color(0x33F59E0B), borderRadius: BorderRadius.circular(12)), alignment: Alignment.center, child: const Icon(Icons.cloud_upload_outlined, size: 20, color: Color(0xFFF59E0B))),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('$stamp · ${order.delivery ? 'Diantar' : 'Ambil di toko'}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 11.5, color: kInk)),
                        const SizedBox(height: 2),
                        Text('${order.totalQty} item · ${order.paymentMethod}', style: const TextStyle(fontSize: 10.5, color: kMuted)),
                      ],
                    ),
                  ),
                  IconButton(
                    tooltip: 'Hapus dari antrian',
                    onPressed: onDrop,
                    icon: const Icon(Icons.delete_outline_rounded, size: 20, color: kMuted),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  const Expanded(child: Text('Total (tersimpan)', style: TextStyle(color: kMuted, fontSize: 11.5))),
                  Text(rupiah(order.total), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 14, color: Color(0xFFF59E0B))),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _StatusChip extends StatelessWidget {
  final String state;

  const _StatusChip({required this.state});

  @override
  Widget build(BuildContext context) {
    final (label, isMuted) = switch (state) {
      'draft' => ('BELUM BAYAR', true),
      'sent' => ('MENUNGGU', true),
      'sale' => ('DIPROSES', false),
      'done' => ('SAMPAI', true),
      'cancel' => ('BATAL', true),
      _ => (state.toUpperCase(), false),
    };
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: isMuted ? kSurface2 : Colors.white,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Text(label, style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 0.6, color: isMuted ? kMuted : kBg)),
    );
  }
}
