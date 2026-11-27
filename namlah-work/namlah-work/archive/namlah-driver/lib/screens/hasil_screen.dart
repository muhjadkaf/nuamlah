import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';

/// Hasil — ringkasan pendapatan dan riwayat order selesai pengemudi.
class HasilScreen extends StatefulWidget {
  const HasilScreen({super.key});

  @override
  State<HasilScreen> createState() => _HasilScreenState();
}

class _HasilScreenState extends State<HasilScreen> {
  static void _showDetail(BuildContext context, DriverJob job) {
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kCream,
        title: Text(job.name, style: const TextStyle(fontWeight: FontWeight.w800)),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Jenis: ${job.kind == 'ojek_lokal' ? 'Ojek Lokal' : 'Kurir'}'),
            const SizedBox(height: 4),
            Text('Jemput: ${job.pickup}'),
            const SizedBox(height: 4),
            Text('Tujuan: ${job.dropoff}'),
            const SizedBox(height: 4),
            Text('Tarif: ${rupiah(job.fare)}', style: const TextStyle(fontWeight: FontWeight.w800)),
            if (job.passenger.isNotEmpty) ...[const SizedBox(height: 4), Text('Penumpang/pemesan: ${job.passenger}')],
          ],
        ),
        actions: [TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Tutup'))],
      ),
    );
  }

  List<DriverJob> _done = const [];
  DriverSummary _summary = const DriverSummary();
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    try {
      final result = await api.fetchDriverJobsAndSummary();
      if (!mounted) return;
      setState(() {
        _done = result.jobs.where((j) => j.stage == 'done').toList();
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
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_error != null) {
      return Center(child: Column(mainAxisSize: MainAxisSize.min, children: [const Icon(Icons.cloud_off_rounded, size: 46, color: kMuted), const SizedBox(height: 10), Text(_error!), const SizedBox(height: 12), OutlinedButton(onPressed: _load, child: const Text('Muat ulang'))]));
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 24),
        children: [
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(color: kDeep, borderRadius: BorderRadius.circular(20)),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Pendapatan (order selesai)', style: TextStyle(color: Color(0xFFB9CDC0), fontSize: 11, fontWeight: FontWeight.w700)),
                const SizedBox(height: 4),
                Text(rupiah(_summary.fareToday), style: const TextStyle(color: kCream, fontSize: 34, fontWeight: FontWeight.w900)),
                const SizedBox(height: 10),
                Row(
                  children: [
                    _Kpi(label: 'Selesai', value: '${_summary.done}', color: const Color(0xFF9FE3B6)),
                    const SizedBox(width: 16),
                    _Kpi(label: 'Diantar', value: '${_summary.enroute}', color: kGold),
                    const SizedBox(width: 16),
                    _Kpi(label: 'Menunggu', value: '${_summary.waiting}', color: Colors.white),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          const Text('RIWAYAT ORDER SELESAI', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, letterSpacing: 0.9, color: kMuted)),
          const SizedBox(height: 8),
          if (_done.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 30),
              child: Center(child: Text('Belum ada order selesai.\nSelesaikan order dari tab Pekerjaan.', textAlign: TextAlign.center, style: TextStyle(color: kMuted))),
            )
          else
            ..._done.map((job) => Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Card(
                    child: ListTile(
                      onTap: () => _showDetail(context, job),
                      leading: Container(
                        width: 40,
                        height: 40,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(color: job.kind == 'ojek_lokal' ? const Color(0xFFFFF1D6) : kSoft, borderRadius: BorderRadius.circular(12)),
                        child: Text(job.kind == 'ojek_lokal' ? '🏍' : '📦', style: const TextStyle(fontSize: 18)),
                      ),
                      title: Text(job.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5)),
                      subtitle: Text(job.dropoff, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5)),
                      trailing: Text(rupiah(job.fare), style: const TextStyle(fontWeight: FontWeight.w900, color: kDeep, fontSize: 13)),
                    ),
                  ),
                )),
        ],
      ),
    );
  }
}

class _Kpi extends StatelessWidget {
  final String label;
  final String value;
  final Color color;

  const _Kpi({required this.label, required this.value, required this.color});

  @override
  Widget build(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(color: Color(0xFFB9CDC0), fontSize: 9.5, fontWeight: FontWeight.w700)),
          Text(value, style: TextStyle(color: color, fontSize: 15, fontWeight: FontWeight.w900)),
        ],
      );
}
