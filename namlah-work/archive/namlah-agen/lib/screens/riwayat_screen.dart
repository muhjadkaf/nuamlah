import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';

class RiwayatScreen extends StatefulWidget {
  const RiwayatScreen({super.key});

  @override
  State<RiwayatScreen> createState() => _RiwayatScreenState();
}

class _RiwayatScreenState extends State<RiwayatScreen> {
  static const _bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];

  static String _formatDate(String raw) {
    final normalized = raw.replaceFirst(' ', 'T');
    final dt = DateTime.tryParse(normalized);
    if (dt == null) return raw;
    final local = dt.toLocal();
    final hh = local.hour.toString().padLeft(2, '0');
    final mm = local.minute.toString().padLeft(2, '0');
    return '${local.day} ${_bulan[local.month - 1]} ${local.year} · $hh:$mm';
  }

  static String _prettifyNote(String note) => note.replaceFirst(RegExp(r'^Pembayaran:\s*', caseSensitive: false), 'Bayar: ');


  List<CashierOrder> _orders = const [];
  CashierSummary _summary = const CashierSummary();
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final result = await context.read<ApiClient>().fetchCashierOrdersWithSummary();
      if (!mounted) return;
      setState(() {
        _orders = result.orders;
        _summary = result.summary;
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
    if (_error != null) {
      return Center(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          const Icon(Icons.cloud_off_rounded, size: 46, color: kFaint),
          const SizedBox(height: 10),
          Padding(padding: const EdgeInsets.symmetric(horizontal: 36), child: Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted))),
          const SizedBox(height: 12),
          FilledButton(onPressed: _load, style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Muat ulang')),
        ]),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: Colors.white,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 24),
        children: [
          // Today summary card
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('HARI INI', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
                  const SizedBox(height: 6),
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(rupiah(_summary.todayTotal), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 30, color: kInk)),
                      const SizedBox(width: 10),
                      Padding(
                        padding: const EdgeInsets.only(bottom: 6),
                        child: Text('${_summary.todayCount} order', style: const TextStyle(color: kMuted, fontWeight: FontWeight.w600)),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text('Total tercatat: ${_summary.countListed} order · ${rupiah(_summary.totalListed)}', style: const TextStyle(fontSize: 10.5, color: kFaint)),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          const Text('RIWAYAT TERBARU', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
          const SizedBox(height: 8),
          if (_orders.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 30),
              child: Center(child: Column(children: [Icon(Icons.receipt_long_outlined, size: 44, color: kFaint), SizedBox(height: 10), Text('Belum ada transaksi kasir.', style: TextStyle(color: kMuted))])),
            )
          else
            ..._orders.map((order) => Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Card(
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Row(
                        children: [
                          Container(
                            width: 44,
                            height: 44,
                            decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(12)),
                            alignment: Alignment.center,
                            child: const Icon(Icons.receipt_rounded, size: 20, color: kMuted),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Expanded(child: Text(order.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk))),
                                    Text(rupiah(order.amountTotal), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk)),
                                  ],
                                ),
                                const SizedBox(height: 2),
                                Text(order.customerName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, color: kMuted)),
                                Row(
                                  children: [
                                    if (order.dateOrder.isNotEmpty) Expanded(child: Text(_formatDate(order.dateOrder), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: kFaint))),
                                  ],
                                ),
                                if (order.note.isNotEmpty) Text(_prettifyNote(order.note), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: kFaint)),
                              ],
                            ),
                          ),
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
