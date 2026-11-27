import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';

class JobsScreen extends StatefulWidget {
  const JobsScreen({super.key});

  @override
  State<JobsScreen> createState() => _JobsScreenState();
}

class _JobsScreenState extends State<JobsScreen> {
  List<DriverJob> _jobs = const [];
  DriverSummary _summary = const DriverSummary();
  bool _loading = true;
  bool _refreshing = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final result = await context.read<ApiClient>().fetchDriverJobsAndSummary();
      if (!mounted) return;
      setState(() {
        _jobs = result.jobs;
        _summary = result.summary;
        _loading = false;
        _refreshing = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _refreshing = false;
        _error = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  Future<void> _accept(DriverJob job) async {
    final api = context.read<ApiClient>();
    final ok = await showDialog<bool>(
          context: context,
          builder: (ctx) => AlertDialog(
            title: const Text('Ambil order?'),
            content: Text('${job.passenger} · ${rupiah(job.fare)}\n\nJemput: ${job.pickup}\nTujuan: ${job.dropoff}'),
            actions: [
              TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Belum')),
              FilledButton(style: FilledButton.styleFrom(backgroundColor: kGreen), onPressed: () => Navigator.pop(ctx, true), child: const Text('Ambil')),
            ],
          ),
        ) ??
        false;
    if (!ok || !mounted) return;
    final error = await api.acceptJob(job.id);
    if (!mounted) return;
    if (error != null) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error)));
      return;
    }
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Order diambil. Antar sekarang!')));
    await _load();
  }

  Future<void> _complete(DriverJob job) async {
    final api = context.read<ApiClient>();
    final noteController = TextEditingController();
    String? note;
    try {
      note = await showDialog<String>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: const Text('Selesaikan order?'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text('${job.passenger} · ${rupiah(job.fare)} · ${job.stageName}'),
              const SizedBox(height: 10),
              TextField(controller: noteController, decoration: const InputDecoration(labelText: 'Catatan (opsional)', hintText: 'Contoh: barang sampai ke penerima')),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Batal')),
            FilledButton(style: FilledButton.styleFrom(backgroundColor: kGreen), onPressed: () => Navigator.pop(ctx, noteController.text.trim()), child: const Text('Selesai')),
          ],
        ),
      );
    } finally {
      noteController.dispose();
    }
    if (note == null || !mounted) return;
    final error = await api.completeJob(job.id, note: note);
    if (!mounted) return;
    if (error != null) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error)));
      return;
    }
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Order selesai. Mantap!')));
    await _load();
  }

  Future<void> _openInMaps(String query) async {
    final uri = Uri.https('www.google.com', '/maps/search/${Uri.encodeComponent(query)}');
    final messenger = ScaffoldMessenger.of(context);
    try {
      if (await canLaunchUrl(uri) && await launchUrl(uri, mode: LaunchMode.externalApplication)) return;
    } catch (_) {
      // lanjut ke fallback
    }
    if (mounted) messenger.showSnackBar(SnackBar(content: Text('Tidak bisa membuka peta — alamat tersimpan: $query')));
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_error != null) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.cloud_off_rounded, size: 46, color: kMuted),
            const SizedBox(height: 10),
            Text(_error!, textAlign: TextAlign.center),
            const SizedBox(height: 12),
            OutlinedButton(onPressed: _load, child: const Text('Muat ulang')),
          ],
        ),
      );
    }

    final waiting = _jobs.where((j) => j.stage == 'waiting').toList();
    final enroute = _jobs.where((j) => j.stage == 'enroute').toList();
    final done = _jobs.where((j) => j.stage == 'done').toList();

    return RefreshIndicator(
      onRefresh: () async {
        setState(() => _refreshing = true);
        await _load();
      },
      color: kGreen,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 24),
        children: [
          _SummaryStrip(summary: _summary),
          if (_refreshing) const Padding(padding: EdgeInsets.only(top: 8), child: LinearProgressIndicator(minHeight: 3, color: kGold)),
          if (_jobs.isEmpty) ...[
            const SizedBox(height: 90),
            const Center(child: Text('Belum ada pekerjaan. Tarik ke bawah untuk muat ulang.', style: TextStyle(color: kMuted))),
          ],
          _Section(title: 'Menunggu ${waiting.length}', icon: Icons.schedule_rounded, children: waiting.map((j) => _JobCard(job: j, onAccept: _accept, onComplete: _complete, onOpenMaps: _openInMaps)).toList()),
          _Section(title: 'Sedang Diantar ${enroute.length}', icon: Icons.local_shipping_rounded, children: enroute.map((j) => _JobCard(job: j, onAccept: _accept, onComplete: _complete, onOpenMaps: _openInMaps)).toList()),
          _Section(title: 'Sampai ${done.length}', icon: Icons.check_circle_rounded, children: done.map((j) => _JobCard(job: j, onAccept: _accept, onComplete: _complete, onOpenMaps: _openInMaps)).toList()),
        ],
      ),
    );
  }
}

class _SummaryStrip extends StatelessWidget {
  final DriverSummary summary;

  const _SummaryStrip({required this.summary});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(color: kDeep, borderRadius: BorderRadius.circular(18)),
      child: Row(
        children: [
          Expanded(child: _Metric(label: 'Menunggu', value: '${summary.waiting}', tone: Colors.white)),
          Expanded(child: _Metric(label: 'Diantar', value: '${summary.enroute}', tone: kGold)),
          Expanded(child: _Metric(label: 'Sampai', value: '${summary.done}', tone: const Color(0xFF9FE3B6))),
          Container(width: 1, height: 34, color: Colors.white24),
          Expanded(child: _Metric(label: 'Hasil', value: rupiah(summary.fareToday), tone: Colors.white, small: true)),
        ],
      ),
    );
  }
}

class _Metric extends StatelessWidget {
  final String label;
  final String value;
  final Color tone;
  final bool small;

  const _Metric({required this.label, required this.value, required this.tone, this.small = false});

  @override
  Widget build(BuildContext context) => Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text(label, style: const TextStyle(color: Color(0xFFB9CDC0), fontSize: 9.5, fontWeight: FontWeight.w700)),
          const SizedBox(height: 2),
          Text(value, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(color: tone, fontSize: small ? 12 : 17, fontWeight: FontWeight.w900)),
        ],
      );
}

class _Section extends StatelessWidget {
  final String title;
  final IconData icon;
  final List<Widget> children;

  const _Section({required this.title, required this.icon, required this.children});

  @override
  Widget build(BuildContext context) {
    if (children.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 14, color: kMuted),
              const SizedBox(width: 6),
              Text(title.toUpperCase(), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, letterSpacing: 0.8, color: kMuted)),
            ],
          ),
          const SizedBox(height: 8),
          ...children.expand((c) => [c, const SizedBox(height: 10)]),
        ],
      ),
    );
  }
}

class _JobCard extends StatelessWidget {
  final DriverJob job;
  final ValueChanged<DriverJob> onAccept;
  final ValueChanged<DriverJob> onComplete;
  final ValueChanged<String> onOpenMaps;

  const _JobCard({required this.job, required this.onAccept, required this.onComplete, required this.onOpenMaps});

  bool get _isOjek => job.kind == 'ojek_lokal';

  @override
  Widget build(BuildContext context) {
    final isWaiting = job.stage == 'waiting';
    final isEnroute = job.stage == 'enroute';
    final dimmed = job.stage == 'done';
    return Opacity(
      opacity: dimmed ? 0.72 : 1,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                    decoration: BoxDecoration(
                      color: _isOjek ? const Color(0xFFFFF1D6) : kSoft,
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(_isOjek ? 'OJEK' : 'KURIR', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w900, letterSpacing: 0.7, color: _isOjek ? const Color(0xFF8A5A00) : kDeep)),
                  ),
                  if (job.assignedToMe) ...[
                    const SizedBox(width: 8),
                    const Icon(Icons.person_pin_circle_rounded, size: 14, color: kGreen),
                    const SizedBox(width: 3),
                    const Text('Saya', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kGreen)),
                  ],
                  const Spacer(),
                  Text(rupiah(job.fare), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep)),
                ],
              ),
              const SizedBox(height: 8),
              Text(job.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, height: 1.3, color: kInk)),
              if (job.assignedNames.isNotEmpty) ...[
                const SizedBox(height: 6),
                Wrap(
                  spacing: 6,
                  children: [
                    const Icon(Icons.groups_rounded, size: 13, color: kMuted),
                    Expanded(child: Text('Bersama: ${job.assignedNames.join(', ')}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: kMuted))),
                  ],
                ),
              ],
              const SizedBox(height: 8),
              _AddressRow(icon: Icons.trip_origin_rounded, text: job.pickup, color: kGreen),
              const SizedBox(height: 2),
              _AddressRow(icon: Icons.location_on_rounded, text: job.dropoff, color: const Color(0xFFB3372A)),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () => onOpenMaps(job.stage == 'enroute' ? job.dropoff : job.pickup),
                      icon: const Icon(Icons.map_rounded, size: 16),
                      label: Text(job.stage == 'enroute' ? 'Peta Tujuan' : 'Peta Jemput', style: const TextStyle(fontWeight: FontWeight.w800)),
                      style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(40), foregroundColor: kDeep),
                    ),
                  ),
                  const SizedBox(width: 8),
                  if (isWaiting)
                    Expanded(
                      child: FilledButton.icon(
                        onPressed: () => onAccept(job),
                        style: FilledButton.styleFrom(backgroundColor: kGreen, minimumSize: const Size.fromHeight(40)),
                        icon: const Icon(Icons.directions_bike_rounded, size: 16),
                        label: const Text('Ambil', style: TextStyle(fontWeight: FontWeight.w800)),
                      ),
                    )
                  else if (isEnroute)
                    Expanded(
                      child: FilledButton.icon(
                        onPressed: () => onComplete(job),
                        style: FilledButton.styleFrom(backgroundColor: kGold, foregroundColor: kDeep, minimumSize: const Size.fromHeight(40)),
                        icon: const Icon(Icons.flag_rounded, size: 16),
                        label: const Text('Sampai', style: TextStyle(fontWeight: FontWeight.w900)),
                      ),
                    )
                  else
                    Expanded(
                      child: Container(
                        height: 40,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(color: kSoft, borderRadius: BorderRadius.circular(999)),
                        child: const Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(Icons.check_circle_rounded, size: 15, color: kGreen),
                            SizedBox(width: 6),
                            Text('Selesai', style: TextStyle(fontWeight: FontWeight.w800, color: kGreen)),
                          ],
                        ),
                      ),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _AddressRow extends StatelessWidget {
  final IconData icon;
  final String text;
  final Color color;

  const _AddressRow({required this.icon, required this.text, required this.color});

  @override
  Widget build(BuildContext context) => Row(
        children: [
          Icon(icon, size: 14, color: color),
          const SizedBox(width: 6),
          Expanded(child: Text(text, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, color: kInk))),
        ],
      );
}
