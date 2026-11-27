import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:namlah_shared/namlah_shared.dart' show TripHistory, rupiah;

import '../api_client.dart';
import '../services/trip_share.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import 'trip_receipt_screen.dart';
import 'trip_route_screen.dart';

/// Riwayat Trip — daftar perjalanan ojek dua arah:
/// pemesan melihat trip yang dipesannya (bisa nilai ojek),
/// pengemudi melihat trip yang ditugaskan (bisa nilai penumpang).
class TripHistoryView extends StatefulWidget {
  const TripHistoryView({super.key});

  @override
  State<TripHistoryView> createState() => _TripHistoryViewState();
}

class _TripHistoryViewState extends State<TripHistoryView> {
  List<TripHistory> _trips = const [];
  bool _loading = true;
  String? _error;
  int? _ratingBusy; // id task yang sedang disimpan ratingnya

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
      final trips = await context.read<ApiClient>().fetchTripHistory();
      if (!mounted) return;
      setState(() {
        _trips = trips;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _trips = const [];
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  Future<void> _rate(TripHistory trip, int score) async {
    setState(() => _ratingBusy = trip.id);
    final api = context.read<ApiClient>();
    final role = trip.myRole == 'customer' ? 'customer' : 'driver';
    final err = await api.rateTrip(taskId: trip.id, score: score, role: role);
    if (!mounted) return;
    setState(() => _ratingBusy = null);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(err ?? 'Rating tersimpan — terima kasih!')),
    );
    if (err == null) {
      setState(() {
        _trips = _trips.map((t) {
          if (t.id != trip.id) return t;
          return TripHistory(
            id: t.id,
            name: t.name,
            myRole: t.myRole,
            pickup: t.pickup,
            dropoff: t.dropoff,
            pickupLat: t.pickupLat,
            pickupLng: t.pickupLng,
            dropoffLat: t.dropoffLat,
            dropoffLng: t.dropoffLng,
            fare: t.fare,
            distanceMeters: t.distanceMeters,
            durationSeconds: t.durationSeconds,
            paymentMethod: t.paymentMethod,
            jobKind: t.jobKind,
            templateCode: t.templateCode,
            saleOrderId: t.saleOrderId,
            saleOrderName: t.saleOrderName,
            invoiceId: t.invoiceId,
            invoiceName: t.invoiceName,
            canViewReceipt: t.canViewReceipt,
            stage: t.stage,
            stageName: t.stageName,
            counterpart: t.counterpart,
            createdAt: t.createdAt,
            customerRating: trip.myRole == 'customer' ? score : t.customerRating,
            driverRating: trip.myRole == 'driver' ? score : t.driverRating,
            canRate: t.canRate,
          );
        }).toList();
      });
    }
  }

  Future<void> _openReceipt(TripHistory trip) async {
    try {
      final receipt = await context.read<ApiClient>().fetchTripReceipt(trip.id);
      if (!mounted) return;
      await Navigator.of(context).push(
        MaterialPageRoute(builder: (_) => TripReceiptScreen(receipt: receipt)),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(friendlyError(e))));
    }
  }

  String _shortDate(String? raw) {
    if (raw == null || raw.length < 16) return '';
    // YYYY-MM-DD HH:MM:SS → dd/MM HH:mm
    final day = raw.substring(8, 10);
    final month = raw.substring(5, 7);
    final time = raw.substring(11, 16);
    return '$day/$month $time';
  }

  Color _stageColor(String stage) => switch (stage) {
        'waiting' => const Color(0xFFB58B2A),
        'enroute' => kDeep,
        'done' => kGreen,
        _ => kMuted,
      };

  String _kmText(num meters) => '${(meters / 1000).toStringAsFixed(1).replaceAll('.', ',')} km';

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_error != null) {
      return Center(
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
      );
    }
    if (_trips.isEmpty) {
      return ListView(
        padding: const EdgeInsets.all(24),
        children: const [
          SizedBox(height: 40),
          EmptyState(icon: '🛵', title: 'Belum ada trip', description: 'Riwayat trip yang Anda pesan maupun yang Anda antar akan tampil di sini. Selesaikan trip untuk bisa memberi rating.'),
        ],
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 28),
        itemCount: _trips.length,
        separatorBuilder: (_, __) => const SizedBox(height: 10),
        itemBuilder: (context, index) => _tripCard(_trips[index]),
      ),
    );
  }

  Widget _tripCard(TripHistory trip) {
    final counterpartLabel = trip.myRole == 'customer' ? 'Ojek' : 'Penumpang';
    final ratingLabel = trip.myRole == 'customer' ? 'Nilai ojek' : 'Nilai penumpang';
    final myRating = trip.myRole == 'customer' ? trip.customerRating : trip.driverRating;
    final payment = trip.paymentMethod == 'ewallet' ? 'E-Wallet' : 'COD';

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
                  child: Icon(trip.myRole == 'customer' ? Icons.hail_rounded : Icons.two_wheeler_rounded, size: 22, color: kInk),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('${trip.pickup.isEmpty ? 'Jemput' : trip.pickup} → ${trip.dropoff.isEmpty ? 'Tujuan' : trip.dropoff}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w800, color: kInk)),
                      Text('$counterpartLabel: ${trip.counterpart} · ${_shortDate(trip.createdAt)}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: kMuted)),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
                  decoration: BoxDecoration(color: _stageColor(trip.stage), borderRadius: BorderRadius.circular(999)),
                  child: Text(trip.stageName, style: const TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.w800)),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                const Icon(Icons.payments_rounded, size: 14, color: kMuted),
                const SizedBox(width: 4),
                Text(rupiah(trip.fare), style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: kDeep)),
                const SizedBox(width: 10),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(999), border: Border.all(color: const Color(0xFFE4E8DE))),
                  child: Text(payment, style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: kDeep)),
                ),
                const Spacer(),
                if (trip.distanceMeters > 0)
                  Text('${_kmText(trip.distanceMeters)} · ±${(trip.durationSeconds / 60).ceil()} mnt', style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w700)),
              ],
            ),
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Row(
                children: [
                  if (trip.hasCoords)
                    TextButton.icon(
                      onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => TripRouteScreen.fromHistory(trip))),
                      style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2)),
                      icon: const Icon(Icons.map_rounded, size: 15, color: kDeep),
                      label: const Text('Lihat Rute', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kDeep)),
                    ),
                  if (trip.canViewReceipt || trip.invoiceId != null)
                    TextButton.icon(
                      onPressed: () => _openReceipt(trip),
                      style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2)),
                      icon: const Icon(Icons.receipt_long_rounded, size: 15, color: kDeep),
                      label: const Text('Lihat struk', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kDeep)),
                    ),
                  TextButton.icon(
                    onPressed: () => copyTripLink(context, trip.id),
                    style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2)),
                    icon: const Icon(Icons.ios_share_rounded, size: 15, color: kGreen),
                    label: const Text('Bagikan', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kGreen)),
                  ),
                ],
              ),
            ),
            if (trip.stage == 'done')
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Row(
                  children: [
                    Text('$ratingLabel:', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kMuted)),
                    const SizedBox(width: 6),
                    _starRow(trip, myRating),
                    if (_ratingBusy == trip.id)
                      const Padding(
                        padding: EdgeInsets.only(left: 8),
                        child: SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen)),
                      ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _starRow(TripHistory trip, int current) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        for (var i = 1; i <= 5; i++)
          InkWell(
            borderRadius: BorderRadius.circular(999),
            onTap: _ratingBusy == trip.id ? null : () => _rate(trip, i),
            child: Padding(
              padding: const EdgeInsets.all(2),
              child: Icon(i <= current ? Icons.star_rounded : Icons.star_border_rounded, size: 22, color: i <= current ? kGold : kMuted),
            ),
          ),
      ],
    );
  }
}
