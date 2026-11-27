import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import 'package:namlah_shared/namlah_shared.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';

/// E-Wallet pribadi Namlah - saldo disimpan di modul `loyalty` Odoo
/// (program_type=ewallet, 1 poin = 1 IDR). Menu ini mengelola saldo Anda:
/// lihat saldo & mutasi, ajukan top-up (disetujui kasir/agen/Ratu/admin),
/// dan (untuk peran tersebut) setujui permintaan top-up koloni.
class EwalletScreen extends StatefulWidget {
  const EwalletScreen({super.key});

  @override
  State<EwalletScreen> createState() => _EwalletScreenState();
}

class _EwalletScreenState extends State<EwalletScreen> {
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }
  WalletInfo? _wallet;
  List<WalletHistoryItem> _history = const [];
  List<TopupRequest> _mine = const [];
  List<TopupRequest> _queue = const [];
  bool _loading = true;
  bool _busy = false;
  String? _error;

  bool get _canApprove => _wallet?.canApprove == true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    setState(() => _error = null);
    try {
      final wallet = await api.fetchWallet();
      final history = await api.fetchWalletHistory(limit: 30);
      final mine = await api.fetchTopups(scope: 'mine');
      var queue = const <TopupRequest>[];
      if (wallet.canApprove) {
        try {
          queue = await api.fetchTopups(scope: 'queue');
        } catch (e) {
          debugPrint('EwalletScreen: antrean persetujuan gagal dimuat: $e');
        }
      }
      if (!mounted) return;
      setState(() {
        _wallet = wallet;
        _history = history;
        _mine = mine;
        _queue = queue;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'Gagal memuat E-Wallet — tarik ke bawah untuk coba lagi.';
      });
    }
  }

  Future<void> _submitTopup(double amount, String note) async {
    final api = context.read<ApiClient>();
    final res = await api.requestTopup(amount: amount, note: note);
    if (!mounted) return;
    if (res.ok) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text('Permintaan top-up ${rupiah(amount)} dikirim. Menunggu persetujuan kasir/Ratu.'),
      ));
      await _load();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(res.error ?? 'Top-up gagal.')));
    }
  }

  Future<void> _approve(TopupRequest t) async {
    setState(() => _busy = true);
    final res = await context.read<ApiClient>().approveTopup(t.id);
    if (!mounted) return;
    setState(() => _busy = false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(res.ok ? 'Top-up ${t.partnerName} (${rupiah(t.amount)}) disetujui — saldo masuk.' : (res.error ?? 'Gagal menyetujui.')),
    ));
    await _load();
  }

  Future<void> _reject(TopupRequest t) async {
    final reason = await showDialog<String>(
      context: context,
      builder: (context) {
        final controller = TextEditingController();
        return AlertDialog(
          title: const Text('Tolak permintaan top-up?'),
          content: TextField(
            controller: controller,
            decoration: const InputDecoration(labelText: 'Alasan penolakan (opsional)'),
            textCapitalization: TextCapitalization.sentences,
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Batal')),
            FilledButton(
              style: FilledButton.styleFrom(backgroundColor: const Color(0xFFB3372A)),
              onPressed: () => Navigator.of(context).pop(controller.text.trim()),
              child: const Text('Tolak'),
            ),
          ],
        );
      },
    );
    if (!mounted || reason == null) return;
    setState(() => _busy = true);
    final res = await context.read<ApiClient>().rejectTopup(t.id, reason: reason);
    if (!mounted) return;
    setState(() => _busy = false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(res.ok ? 'Permintaan top-up ditolak.' : (res.error ?? 'Gagal menolak.')),
    ));
    await _load();
  }

  Future<void> _showTopupDialog() async {
    final amountController = TextEditingController();
    final noteController = TextEditingController();
    final amount = await showDialog<double>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Top Up E-Wallet'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: amountController,
              keyboardType: TextInputType.number,
              inputFormatters: [FilteringTextInputFormatter.digitsOnly],
              decoration: const InputDecoration(labelText: 'Nominal (Rp)', prefixIcon: Icon(Icons.payments_outlined)),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: noteController,
              decoration: const InputDecoration(labelText: 'Catatan (opsional, mis. via kasir X)'),
              textCapitalization: TextCapitalization.sentences,
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Batal')),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(double.tryParse(amountController.text)),
            child: const Text('Kirim permintaan'),
          ),
        ],
      ),
    );
    if (!mounted || amount == null) return;
    if (amount < 10000) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Minimal top-up Rp 10.000.')));
      return;
    }
    await _submitTopup(amount, noteController.text);
  }

  @override
  Widget build(BuildContext context) {
    final wallet = _wallet;

    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'E-Wallet Namlah',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
            ],
          ),
          Expanded(
            child: Scaffold(
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(16, 16, 16, 28),
                children: [
                  if (_error != null) ...[
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(color: const Color(0xFFFBE9E4), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE8B7AB))),
                      child: Text(_error!, style: const TextStyle(color: Color(0xFFB3372A), fontWeight: FontWeight.w600, fontSize: 12)),
                    ),
                    const SizedBox(height: 12),
                  ],
                  _BalanceCard(wallet: wallet),
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      onPressed: _busy ? null : _showTopupDialog,
                      icon: const Icon(Icons.add_circle_outline_rounded),
                      label: const Text('Top Up Saldo'),
                    ),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'Pembayaran pesanan: pilih “E-Wallet” saat checkout — saldo terpotong otomatis.',
                    style: TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w600),
                  ),
                  if (_canApprove) ...[
                    const SizedBox(height: 18),
                    _SectionHeader(label: 'Antrean Persetujuan (${_queue.length})'),
                    const SizedBox(height: 8),
                    if (_queue.isEmpty)
                      const _InfoCard(child: Text('Tidak ada permintaan top-up menunggu.', style: TextStyle(color: kMuted, fontWeight: FontWeight.w600)))
                    else
                      for (final t in _queue)
                        _TopupTile(
                          topup: t,
                          busy: _busy,
                          showActions: true,
                          onApprove: () => _approve(t),
                          onReject: () => _reject(t),
                        ),
                  ],
                  const SizedBox(height: 18),
                  const _SectionHeader(label: 'Permintaan Saya'),
                  const SizedBox(height: 8),
                  if (_mine.isEmpty)
                    const _InfoCard(child: Text('Belum ada permintaan top-up. Tekan “Top Up Saldo” di atas untuk mengajukan.', style: TextStyle(color: kMuted, fontWeight: FontWeight.w600)))
                  else
                    for (final t in _mine) _TopupTile(topup: t, busy: false),
                  const SizedBox(height: 18),
                  const _SectionHeader(label: 'Riwayat Mutasi'),
                  const SizedBox(height: 8),
                  if (_history.isEmpty)
                    const _InfoCard(child: Text('Belum ada mutasi saldo.', style: TextStyle(color: kMuted, fontWeight: FontWeight.w600)))
                  else
                    for (final h in _history) _HistoryTile(item: h),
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

class _BalanceCard extends StatelessWidget {
  const _BalanceCard({required this.wallet});
  final WalletInfo? wallet;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: const LinearGradient(colors: [kDeep, kGreen], begin: Alignment.topLeft, end: Alignment.bottomRight),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: kInk, width: 2),
        boxShadow: const [BoxShadow(offset: Offset(4, 4), color: Color(0x33000000))],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.account_balance_wallet_rounded, color: kGold, size: 22),
              const SizedBox(width: 8),
              Text(wallet?.programName ?? 'E-Wallet Namlah', style: const TextStyle(color: kCream, fontWeight: FontWeight.w800, fontSize: 13, letterSpacing: 0.3)),
              const Spacer(),
              const Icon(Icons.bug_report_rounded, color: kGold, size: 18),
            ],
          ),
          const SizedBox(height: 14),
          Text(wallet != null ? rupiah(wallet!.balance) : 'Rp 0',
              style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 34, letterSpacing: 0.4)),
          const SizedBox(height: 8),
          Row(
            children: [
              if (wallet != null)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  decoration: BoxDecoration(color: Colors.white.withValues(alpha: 0.14), borderRadius: BorderRadius.circular(999), border: Border.all(color: kGold, width: 1)),
                  child: Text('Kartu ${wallet!.code}', style: const TextStyle(color: kCream, fontSize: 10.5, fontWeight: FontWeight.w800, letterSpacing: 1.2)),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _SectionHeader extends StatelessWidget {
  const _SectionHeader({required this.label});
  final String label;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(width: 28, height: 3, decoration: BoxDecoration(color: kGold, borderRadius: BorderRadius.circular(3))),
        const SizedBox(width: 8),
        Text(label.toUpperCase(), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 11.5, color: kMuted, letterSpacing: 1.4)),
      ],
    );
  }
}

class _InfoCard extends StatelessWidget {
  const _InfoCard({required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0xFFE4E8DE))),
        child: child,
      );
}

class _TopupTile extends StatelessWidget {
  const _TopupTile({required this.topup, required this.busy, this.showActions = false, this.onApprove, this.onReject});
  final TopupRequest topup;
  final bool busy;
  final bool showActions;
  final VoidCallback? onApprove;
  final VoidCallback? onReject;

  Color get _stateColor => switch (topup.state) {
        'approved' => kGreen,
        'rejected' => const Color(0xFFB3372A),
        _ => kGold,
      };

  String get _stateLabel => switch (topup.state) {
        'approved' => 'Disetujui',
        'rejected' => 'Ditolak',
        _ => 'Menunggu',
      };

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0xFFE4E8DE))),
      child: Row(
        children: [
          Container(
            width: 42,
            height: 42,
            alignment: Alignment.center,
            decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(12), border: Border.all(color: kInk, width: 1.3)),
            child: const Icon(Icons.arrow_downward_rounded, color: kGreen),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(rupiah(topup.amount), style: const TextStyle(fontWeight: FontWeight.w900, color: kInk, fontSize: 14)),
                if (topup.partnerName.isNotEmpty) Text('${topup.partnerName}${topup.koloniCode.isNotEmpty ? ' · ${topup.koloniCode}' : ''}', style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w600)),
                if (topup.note.isNotEmpty) Text(topup.note, style: const TextStyle(fontSize: 10.5, color: kMuted)),
                if (topup.state == 'rejected' && topup.rejectReason.isNotEmpty) Text('Alasan: ${topup.rejectReason}', style: const TextStyle(fontSize: 10.5, color: Color(0xFFB3372A))),
                Text(topup.createdAt, style: const TextStyle(fontSize: 9.5, color: kMuted)),
              ],
            ),
          ),
          if (showActions) ...[
            IconButton(
              tooltip: 'Setujui',
              onPressed: busy ? null : onApprove,
              icon: const Icon(Icons.check_circle_rounded, color: kGreen, size: 30),
            ),
            IconButton(
              tooltip: 'Tolak',
              onPressed: busy ? null : onReject,
              icon: const Icon(Icons.cancel_rounded, color: Color(0xFFB3372A), size: 30),
            ),
          ] else
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(color: _stateColor.withValues(alpha: 0.14), borderRadius: BorderRadius.circular(999), border: Border.all(color: _stateColor, width: 1)),
              child: Text(_stateLabel, style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: _stateColor)),
            ),
        ],
      ),
    );
  }
}

class _HistoryTile extends StatelessWidget {
  const _HistoryTile({required this.item});
  final WalletHistoryItem item;

  @override
  Widget build(BuildContext context) {
    final positive = item.amount >= 0;
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0xFFE4E8DE))),
      child: Row(
        children: [
          Container(
            width: 42,
            height: 42,
            alignment: Alignment.center,
            decoration: BoxDecoration(color: positive ? const Color(0xFFE7F3EC) : const Color(0xFFFBF0E4), borderRadius: BorderRadius.circular(12)),
            child: Icon(positive ? Icons.south_rounded : Icons.north_rounded, color: positive ? kGreen : const Color(0xFFB3372A)),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(item.description.isEmpty ? (positive ? 'Top-up' : 'Pembayaran') : item.description, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: kInk)),
                Text(item.date, style: const TextStyle(fontSize: 9.5, color: kMuted)),
              ],
            ),
          ),
          Text('${positive ? '+' : '−'} ${rupiah(item.amount.abs())}', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: positive ? kGreen : const Color(0xFFB3372A))),
        ],
      ),
    );
  }
}
