import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:namlah_shared/namlah_shared.dart' show DriverJob, DriverSummary, rupiah;

import 'trip_route_screen.dart';
import '../api_client.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';

/// Paket — papan kerja kurir/(agen antar). Antrean order yang menunggu,
/// dalam perjalanan, dan selesai; terima & selesaikan langsung dari koloni.
class PaketScreen extends StatefulWidget {
  const PaketScreen({super.key});

  @override
  State<PaketScreen> createState() => _PaketScreenState();
}

class _PaketScreenState extends State<PaketScreen> {
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }
  List<DriverJob> _jobs = const [];
  DriverSummary _summary = const DriverSummary();
  bool _loading = true;
  String? _error;
  final Set<int> _busy = {};
  String _filter = 'all'; // all | waiting | enroute | done

  @override
  void initState() {
    super.initState();
    _load();
  }

  bool get _isRatu {
    final role = context.read<ApiClient>().identity?.roleCode?.toLowerCase() ?? '';
    return role == 'ratu' || role == 'admin';
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final result = await context.read<ApiClient>().fetchDriverJobsAndSummary();
      if (!mounted) return;
      setState(() {
        _jobs = result.jobs;
        _summary = result.summary;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _jobs = const [];
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  List<DriverJob> get _visible => switch (_filter) {
        'waiting' => _jobs.where((j) => j.stage == 'waiting').toList(),
        'enroute' => _jobs.where((j) => j.stage == 'enroute').toList(),
        'done' => _jobs.where((j) => j.stage == 'done').toList(),
        _ => _jobs,
      };

  Future<void> _accept(DriverJob job) async {
    final fareCtrl = TextEditingController(text: '${job.fare}');
    final ok = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text('Ambil Order #${job.id}'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(job.name, style: const TextStyle(fontSize: 12, color: kMuted)),
            const SizedBox(height: 8),
            Text('${job.pickup}  →  ${job.dropoff}', style: const TextStyle(fontSize: 11.5, color: kInk)),
            if (job.distanceMeters > 0 || job.durationSeconds > 0) ...[
              const SizedBox(height: 6),
              Text('Jarak ≈ ${(job.distanceMeters / 1000).toStringAsFixed(1).replaceAll('.', ',')} km · ±${(job.durationSeconds / 60).ceil()} menit', style: const TextStyle(fontSize: 11, color: kMuted)),
            ],
            const SizedBox(height: 12),
            TextField(
              controller: fareCtrl,
              keyboardType: TextInputType.number,
              autofocus: true,
              decoration: const InputDecoration(
                labelText: 'Tarif (Rp)',
                prefixText: 'Rp ',
                helperText: 'Rekomendasi aplikasi — boleh diubah sesuai kesepakatan.',
              ),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(dialogContext).pop(false), child: const Text('Batal')),
          FilledButton(onPressed: () => Navigator.of(dialogContext).pop(true), child: const Text('Ambil')),
        ],
      ),
    );
    final raw = fareCtrl.text.trim().replaceAll('.', '').replaceAll(',', '.');
    final fare = double.tryParse(raw);
    fareCtrl.dispose();
    if (ok != true) return;
    if (!mounted) return;
    setState(() => _busy.add(job.id));
    final error = await context.read<ApiClient>().acceptJob(job.id, fare: fare);
    if (!mounted) return;
    setState(() => _busy.remove(job.id));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(error ?? 'Order #${job.id} diterima — mulai antar.')),
    );
    if (error == null) await _load();
  }

  Future<void> _complete(DriverJob job) async {
    final api = context.read<ApiClient>();
    final note = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Selesaikan Antaran'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('${job.name}${job.passenger.isNotEmpty ? ' · ${job.passenger}' : ''}', style: const TextStyle(fontSize: 12, color: kMuted)),
            const SizedBox(height: 10),
            TextField(
              controller: note,
              autofocus: true,
              decoration: const InputDecoration(labelText: 'Catatan (opsional)', hintText: 'mis. diterima ibu penjaga toko / titip ke warung'),
              maxLength: 200,
              maxLines: 2,
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(dialogContext).pop(false), child: const Text('Batal')),
          FilledButton(onPressed: () => Navigator.of(dialogContext).pop(true), child: const Text('Selesai')),
        ],
      ),
    );
    if (ok != true) return;
    setState(() => _busy.add(job.id));
    final error = await api.completeJob(job.id, note: note.text.trim());
    if (!mounted) return;
    setState(() => _busy.remove(job.id));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(error ?? 'Order #${job.id} selesai.')),
    );
    if (error == null) await _load();
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Paket',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
            ],
          ),
          Expanded(
            child: Scaffold(
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: kGreen))
          : _error != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(mainAxisSize: MainAxisSize.min, children: [
                      const Icon(Icons.wifi_off_rounded, size: 40, color: kMuted),
                      const SizedBox(height: 10),
                      Text(_error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
                      const SizedBox(height: 10),
                      OutlinedButton(onPressed: _load, child: const Text('Coba lagi')),
                    ]),
                  ),
                )
              : RefreshIndicator(
                  onRefresh: _load,
                  color: kGreen,
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(12, 12, 12, 30),
                    children: [
                      _SummaryRow(summary: _summary),
                      const SizedBox(height: 12),
                      SingleChildScrollView(
                        scrollDirection: Axis.horizontal,
                        child: Row(
                          children: [
                            for (final (value, label) in const [
                              ('all', 'Semua'),
                              ('waiting', 'Menunggu'),
                              ('enroute', 'Antar'),
                              ('done', 'Selesai'),
                            ])
                              Padding(
                                padding: const EdgeInsets.only(right: 8),
                                child: ChoiceChip(
                                  label: Text(label),
                                  selected: _filter == value,
                                  onSelected: (_) => setState(() => _filter = value),
                                ),
                              ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 10),
                      if (_visible.isEmpty)
                        const Padding(
                          padding: EdgeInsets.only(top: 40),
                          child: EmptyState(icon: '📦', title: 'Tidak ada order', description: 'Antaran baru akan muncul di sini. Tarik ke bawah untuk muat ulang.'),
                        )
                      else
                        for (final job in _visible) ...[
                          _JobCard(
                            job: job,
                            busy: _busy.contains(job.id),
                            isRatu: _isRatu,
                            onAccept: _accept,
                            onComplete: _complete,
                          ),
                          const SizedBox(height: 10),
                        ],
                    ],
                  ),
                ),
            ),
          ),
        ],
      ),
    );
  }
}

class _SummaryRow extends StatelessWidget {
  const _SummaryRow({required this.summary});
  final DriverSummary summary;

  @override
  Widget build(BuildContext context) {
    Widget cell(String label, String value, Color color) => Expanded(
          child: Container(
            padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 10),
            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: kInk, width: 1.4)),
            child: Column(
              children: [
                Text(value, style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900, color: color)),
                Text(label, textAlign: TextAlign.center, style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: kMuted, letterSpacing: 0.6)),
              ],
            ),
          ),
        );
    return Row(
      children: [
        cell('Menunggu', '${summary.waiting}', kDeep),
        const SizedBox(width: 8),
        cell('Antar', '${summary.enroute}', const Color(0xFFB58B2A)),
        const SizedBox(width: 8),
        cell('Selesai', '${summary.done}', kGreen),
        const SizedBox(width: 8),
        cell('Setor hari ini', rupiah(summary.fareToday), kGreen),
      ],
    );
  }
}

class _JobCard extends StatelessWidget {
  const _JobCard({required this.job, required this.busy, required this.isRatu, required this.onAccept, required this.onComplete});
  final DriverJob job;
  final bool busy;
  final bool isRatu;
  final void Function(DriverJob) onAccept;
  final void Function(DriverJob) onComplete;

  bool get _claimable => job.assignedNames.isEmpty || job.assignedToMe || isRatu;

  Color get _stageColor => switch (job.stage) {
        'waiting' => const Color(0xFFB58B2A),
        'enroute' => kDeep,
        'done' => kGreen,
        _ => kMuted,
      };

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 40,
                  height: 40,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(11), border: Border.all(color: kInk, width: 1.3)),
                  child: const Icon(Icons.local_shipping_rounded, size: 22, color: kInk),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(job.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: kInk)),
                      if (job.passenger.isNotEmpty)
                        Text(job.passenger, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, color: kMuted)),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
                  decoration: BoxDecoration(color: _stageColor, borderRadius: BorderRadius.circular(999)),
                  child: Text(job.stageName, style: const TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.w800)),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(Icons.radio_button_checked_rounded, size: 15, color: kGreen),
                const SizedBox(width: 6),
                Expanded(child: Text(job.pickup.isEmpty ? 'Titik ambil belum diisi' : job.pickup, style: const TextStyle(fontSize: 11.5, color: kInk))),
              ],
            ),
            Padding(
              padding: const EdgeInsets.only(left: 7),
              child: Container(width: 1.5, height: 10, color: const Color(0xFFC9D3C4)),
            ),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(Icons.location_on_rounded, size: 15, color: Color(0xFFB3372A)),
                const SizedBox(width: 6),
                Expanded(child: Text(job.dropoff.isEmpty ? 'Tujuan belum diisi' : job.dropoff, style: const TextStyle(fontSize: 11.5, color: kInk))),
              ],
            ),
            if (job.distanceMeters > 0 || job.durationSeconds > 0 || (job.pickupLat != null && job.dropoffLat != null))
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Row(
                  children: [
                    if (job.distanceMeters > 0 || job.durationSeconds > 0) ...[
                      const Icon(Icons.route_rounded, size: 14, color: kMuted),
                      const SizedBox(width: 4),
                      Text('${(job.distanceMeters / 1000).toStringAsFixed(1).replaceAll('.', ',')} km · ±${(job.durationSeconds / 60).ceil()} mnt', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
                      const SizedBox(width: 8),
                    ],
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(999), border: Border.all(color: const Color(0xFFE4E8DE))),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(job.paymentMethod == 'ewallet' ? Icons.account_balance_wallet_outlined : Icons.payments_outlined, size: 12, color: kDeep),
                          const SizedBox(width: 4),
                          Text(job.paymentMethod == 'ewallet' ? 'E-Wallet' : 'COD', style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: kDeep)),
                        ],
                      ),
                    ),
                    const Spacer(),
                    if (job.pickupLat != null && job.pickupLng != null && job.dropoffLat != null && job.dropoffLng != null)
                      TextButton.icon(
                        onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => TripRouteScreen.fromJob(job))),
                        style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2)),
                        icon: const Icon(Icons.map_rounded, size: 15, color: kDeep),
                        label: const Text('Lihat Rute', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kDeep)),
                      ),
                  ],
                ),
              ),
            const SizedBox(height: 10),
            Row(
              children: [
                const Icon(Icons.payments_rounded, size: 14, color: kMuted),
                const SizedBox(width: 4),
                Text(rupiah(job.fare), style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: kDeep)),
                const Spacer(),
                if (job.stage == 'waiting' && _claimable)
                  FilledButton(
                    onPressed: busy ? null : () => onAccept(job),
                    style: FilledButton.styleFrom(backgroundColor: kGreen, padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8)),
                    child: const Text('Terima', style: TextStyle(fontWeight: FontWeight.w800)),
                  )
                else if (job.stage == 'enroute' && (job.assignedToMe || isRatu))
                  FilledButton(
                    onPressed: busy ? null : () => onComplete(job),
                    style: FilledButton.styleFrom(backgroundColor: kDeep, padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8)),
                    child: const Text('Selesai', style: TextStyle(fontWeight: FontWeight.w800)),
                  )
                else if (job.assignedToMe)
                  const Text('Milik saya', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kGreen))
                else if (job.assignedNames.isNotEmpty)
                  Flexible(child: Text('Diambil: ${job.assignedNames.join(', ')}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: kMuted))),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
