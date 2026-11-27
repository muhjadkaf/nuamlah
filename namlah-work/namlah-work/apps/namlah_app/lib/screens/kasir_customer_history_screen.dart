import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:namlah_shared/namlah_shared.dart'
    show CashierOrder, CashierSummary, KasirContact, rupiah;

import '../api_client.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import 'kasir_struk_screen.dart';

/// Riwayat transaksi khusus SATU pelanggan kasir.
/// Dibuka dari kartu kontak (tombol Riwayat) atau dari banner pelanggan di Kasir.
/// Ketuk transaksi untuk membuka ulang struknya.
class KasirCustomerHistoryScreen extends StatefulWidget {
  const KasirCustomerHistoryScreen({super.key, required this.contact});

  final KasirContact contact;

  @override
  State<KasirCustomerHistoryScreen> createState() => _KasirCustomerHistoryScreenState();
}

class _KasirCustomerHistoryScreenState extends State<KasirCustomerHistoryScreen> {
  List<CashierOrder> _orders = const [];
  CashierSummary _summary = const CashierSummary();
  bool _loading = true;
  String? _error;
  int? _openingOrderId;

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
      final result = await context.read<ApiClient>().fetchCashierOrdersWithSummary(
            buyerId: widget.contact.id,
          );
      if (!mounted) return;
      setState(() {
        _orders = result.orders;
        _summary = result.summary;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _orders = const [];
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  Future<void> _openReceipt(CashierOrder order) async {
    if (_openingOrderId != null) return;
    setState(() => _openingOrderId = order.id);
    try {
      final detail = await context.read<ApiClient>().fetchCashierOrderDetail(order.id);
      if (!mounted) return;
      if (detail == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Detail transaksi tidak ditemukan.')),
        );
        return;
      }
      await Navigator.of(context).push<void>(
        MaterialPageRoute<void>(builder: (_) => KasirStrukScreen(receipt: detail.toReceipt())),
      );
    } finally {
      if (mounted) setState(() => _openingOrderId = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Riwayat pelanggan', style: TextStyle(fontSize: 15)),
            Text(widget.contact.name, style: const TextStyle(fontSize: 11, color: kMuted)),
          ],
        ),
        actions: [
          IconButton(tooltip: 'Muat ulang', onPressed: _load, icon: const Icon(Icons.refresh_rounded)),
        ],
      ),
      body: SafeArea(
        child: _loading
            ? const Center(child: CircularProgressIndicator(color: kGreen))
            : _error != null
                ? Center(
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
                  )
                : RefreshIndicator(
                    onRefresh: _load,
                    color: kGreen,
                    child: ListView(
                      padding: const EdgeInsets.fromLTRB(12, 12, 12, 30),
                      children: [
                        Row(
                          children: [
                            Expanded(child: _stat('Transaksi', '${_summary.countListed}')),
                            const SizedBox(width: 10),
                            Expanded(child: _stat('Total tercatat', rupiah(_summary.totalListed))),
                          ],
                        ),
                        const SizedBox(height: 12),
                        if (widget.contact.phone.isNotEmpty)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: Text('WA: ${widget.contact.phone}', style: const TextStyle(fontSize: 11, color: kMuted)),
                          ),
                        if (_orders.isEmpty)
                          const Padding(
                            padding: EdgeInsets.only(top: 30),
                            child: EmptyState(
                              icon: '🧾',
                              title: 'Belum ada transaksi',
                              description: 'Transaksi untuk pelanggan ini akan tampil di sini.',
                            ),
                          )
                        else
                          for (final order in _orders) ...[
                            Card(
                              child: InkWell(
                                onTap: _openingOrderId == null ? () => _openReceipt(order) : null,
                                borderRadius: BorderRadius.circular(12),
                                child: Padding(
                                  padding: const EdgeInsets.all(12),
                                  child: Row(
                                    children: [
                                      Container(
                                        width: 40,
                                        height: 40,
                                        alignment: Alignment.center,
                                        decoration: BoxDecoration(
                                          color: kCream,
                                          borderRadius: BorderRadius.circular(12),
                                          border: Border.all(color: kInk, width: 1.2),
                                        ),
                                        child: const Icon(Icons.receipt_long_rounded, size: 21, color: kInk),
                                      ),
                                      const SizedBox(width: 12),
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          children: [
                                            Text(order.name, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: kInk)),
                                            Text(
                                              order.dateOrder.length >= 16
                                                  ? order.dateOrder.substring(0, 16)
                                                  : order.dateOrder,
                                              style: const TextStyle(fontSize: 10.5, color: kMuted),
                                            ),
                                            const Text('Ketuk untuk buka struk', style: TextStyle(fontSize: 9.5, color: kGreen, fontWeight: FontWeight.w700)),
                                          ],
                                        ),
                                      ),
                                      if (_openingOrderId == order.id)
                                        const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen))
                                      else
                                        Text(rupiah(order.amountTotal), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: kDeep)),
                                    ],
                                  ),
                                ),
                              ),
                            ),
                            const SizedBox(height: 8),
                          ],
                      ],
                    ),
                  ),
      ),
    );
  }

  Widget _stat(String label, String value) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: kInk, width: 1.4),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kMuted, letterSpacing: 0.6)),
          const SizedBox(height: 2),
          Text(value, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w900, color: kDeep)),
        ],
      ),
    );
  }
}
