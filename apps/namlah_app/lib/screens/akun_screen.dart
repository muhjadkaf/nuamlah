import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../cart.dart';
import '../saved_accounts.dart';
import '../home_shell_scope.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/identity_card.dart';
import '../widgets/qr_scanner_sheet.dart';
import '../widgets/product_image.dart';
import 'auth_gate.dart';
import 'create_koloni_screen.dart';
import 'edit_profil_screen.dart';
import 'ganti_password_screen.dart';
import 'cart_screen.dart';
import 'koloni_switcher_sheet.dart';
import 'mega_screen.dart';
import 'network_screen.dart';
import 'notifikasi_screen.dart';
import 'onboarding_screen.dart';
import 'ratu_screen.dart';

class AkunScreen extends StatefulWidget {
  const AkunScreen({super.key});

  @override
  State<AkunScreen> createState() => _AkunScreenState();
}

class _AkunScreenState extends State<AkunScreen> {
  final _banner = BannerCollapseController();
  IdentityCardInfo? _identityCard;
  bool _cardLoading = true;
  String? _cardError;

  @override
  void initState() {
    super.initState();
    _loadIdentityCard();
  }

  Future<void> _loadIdentityCard() async {
    setState(() => _cardLoading = true);
    IdentityCardInfo? card;
    String? error;
    try {
      card = await context.read<ApiClient>().fetchIdentityCard();
    } catch (_) {
      error =
          'Kartu identitas belum dapat dimuat. Periksa koneksi atau sesi Anda.';
    }
    if (!mounted) return;
    setState(() {
      if (card != null) _identityCard = card;
      _cardError = error;
      _cardLoading = false;
    });
  }

  /// Kasir / Agen / Ratu memverifikasi kartu anggota orang lain lewat scan.
  /// Tier akses & field sensitif ditentukan backend (`scanIdentityCard`).
  Future<void> _scanMemberCard() async {
    final api = context.read<ApiClient>();
    final raw = await showQrScannerSheet(
      context,
      title: 'Pindai kartu anggota',
    );
    if (raw == null || raw.isEmpty || !mounted) return;
    var code = raw.trim();
    if (code.contains('/q/')) code = code.split('/q/').last.split('?').first;
    if (code.isEmpty) return;
    try {
      final card = await api.scanIdentityCard(code);
      if (!mounted) return;
      await showModalBottomSheet<void>(
        context: context,
        isScrollControlled: true,
        backgroundColor: Colors.transparent,
        builder: (_) => DraggableScrollableSheet(
          expand: false,
          initialChildSize: 0.72,
          minChildSize: 0.4,
          maxChildSize: 0.94,
          builder: (ctx, scroll) => Container(
            decoration: const BoxDecoration(
              color: kCream,
              borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
            ),
            child: ListView(
              controller: scroll,
              padding: const EdgeInsets.all(16),
              children: [
                Center(
                  child: Container(
                    width: 44,
                    height: 5,
                    decoration: BoxDecoration(
                      color: const Color(0xFFD5DDD2),
                      borderRadius: BorderRadius.circular(3),
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  card.displayName.isEmpty ? 'Kartu Anggota' : card.displayName,
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontWeight: FontWeight.w900,
                    fontSize: 17,
                    color: kInk,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  '${card.visibleSemutId} · tier ${card.tier}',
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 11, color: kMuted),
                ),
                const SizedBox(height: 14),
                IdentityCardView(card: card, baseUrl: api.baseUrl),
                const SizedBox(height: 12),
              ],
            ),
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Kartu anggota gagal dibaca: ${'$e'.replaceAll('Exception: ', '')}',
          ),
        ),
      );
    }
  }

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final identity = api.identity;
    final cart = context.watch<CartStore>();

    return NotificationListener<ScrollNotification>(
      onNotification: _banner.handleScroll,
      child: ColoredBox(
        color: kCream,
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              name: (identity?.name?.trim().isNotEmpty ?? false)
                  ? identity!.name!.trim()
                  : 'Semut',
              koloni: identity?.koloniCode?.trim() ?? '',
              role: identity?.roleCode ?? '',
              semutId: identity?.semutId ?? '',
              pageTitle: 'Akun',
              onBack: () => Navigator.of(context).maybePop(),
              trailing: [
                HeroIconButton(
                  icon: Icons.edit_rounded,
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => const EditProfilScreen()),
                  ),
                  tooltip: 'Edit Profil',
                ),
              ],
              controls: Row(
                children: [
                  Expanded(
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 8,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: kInk, width: 1.6),
                        boxShadow: const [
                          BoxShadow(
                            color: Color(0x1A000000),
                            offset: Offset(2, 2),
                            blurRadius: 0,
                          ),
                        ],
                      ),
                      child: Row(
                        children: [
                          const CircleAvatar(
                            radius: 13,
                            backgroundColor: kDeep,
                            child: Icon(
                              Icons.bug_report_rounded,
                              size: 14,
                              color: kGold,
                            ),
                          ),
                          const SizedBox(width: 9),
                          Expanded(
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const Text(
                                  'SEMUT ID',
                                  style: TextStyle(
                                    fontSize: 8,
                                    fontWeight: FontWeight.w900,
                                    letterSpacing: 1.3,
                                    color: kMuted,
                                  ),
                                ),
                                Text(
                                  identity?.semutId?.isNotEmpty == true
                                      ? identity!.semutId!
                                      : 'Kartu Anggota Koperasi Namlah',
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                    fontSize: 10.5,
                                    fontWeight: FontWeight.w800,
                                    color: kInk,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Material(
                    color: kGold,
                    borderRadius: BorderRadius.circular(999),
                    child: InkWell(
                      onTap: () => _showPrivacy(context),
                      borderRadius: BorderRadius.circular(999),
                      child: const Padding(
                        padding: EdgeInsets.symmetric(
                          horizontal: 11,
                          vertical: 7,
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              Icons.privacy_tip_outlined,
                              size: 13,
                              color: kInk,
                            ),
                            SizedBox(width: 5),
                            Text(
                              'Data & privasi',
                              style: TextStyle(
                                fontSize: 10.5,
                                fontWeight: FontWeight.w800,
                                color: kInk,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(14, 16, 14, 130),
                children: [
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Row(
                        children: [
                          CircleAvatar(
                            radius: 34,
                            backgroundColor: kDeep,
                            child: Text(
                              initialsOf(identity?.name ?? 'Semut'),
                              style: const TextStyle(
                                color: kGold,
                                fontWeight: FontWeight.w900,
                                fontSize: 20,
                              ),
                            ),
                          ),
                          const SizedBox(width: 14),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  identity?.name ?? 'Semut Koloni',
                                  style: const TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.w900,
                                    color: kDeep,
                                  ),
                                ),
                                if (identity?.login != null)
                                  Text(
                                    identity!.login!,
                                    style: const TextStyle(
                                      fontSize: 11,
                                      color: kMuted,
                                    ),
                                  ),
                                const SizedBox(height: 6),
                                Wrap(
                                  spacing: 6,
                                  runSpacing: 4,
                                  children: [
                                    if (identity?.semutId?.isNotEmpty == true)
                                      _tag(
                                        identity!.semutId!,
                                        kDeep,
                                        Colors.white,
                                      ),
                                    if (identity?.koloniCode?.isNotEmpty ==
                                        true)
                                      _tag(
                                        'Koloni ${identity!.koloniCode}',
                                        const Color(0xFFEAF1EA),
                                        kDeep,
                                      ),
                                    _tag(
                                      roleLabel(identity?.roleCode),
                                      const Color(0xFFFBF3D9),
                                      const Color(0xFF8A5A00),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                  _buildIdentityCard(api),
                  const SizedBox(height: 12),
                  if (hasAnyRole(context, const {'kasir', 'agen', 'ratu'}))
                    Card(
                      child: ListTile(
                        leading: const Icon(
                          Icons.badge_outlined,
                          color: Color(0xFFB45309),
                        ),
                        title: const Text('Pindai kartu anggota'),
                        subtitle: const Text(
                          'Verifikasi kartu identitas anggota koloni',
                        ),
                        trailing: const Icon(Icons.qr_code_scanner_rounded),
                        onTap: _scanMemberCard,
                      ),
                    ),
                  if (hasAnyRole(context, const {'kasir', 'agen', 'ratu'}))
                    const SizedBox(height: 12),
                  Card(
                    child: Column(
                      children: [
                        ListTile(
                          leading: const Icon(
                            Icons.edit_rounded,
                            color: kGreen,
                          ),
                          title: const Text('Edit Profil'),
                          subtitle: const Text('Nama, foto, dan nomor telepon'),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) => const EditProfilScreen(),
                            ),
                          ),
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.lock_outline_rounded,
                            color: kDeep,
                          ),
                          title: const Text('Ganti Password'),
                          subtitle: const Text('Perbarui password akun Anda'),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) => const GantiPasswordScreen(),
                            ),
                          ),
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.notifications_outlined,
                            color: kGold,
                          ),
                          title: const Text('Notifikasi'),
                          subtitle: const Text(
                            'DM, komentar artikel, dan kabar forum',
                          ),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () {
                            final shell = HomeShellScope.of(context);
                            Navigator.of(context).push(
                              MaterialPageRoute(
                                builder: (_) => NotifikasiScreen(
                                  onOpenKomunitas: shell.onOpenKomunitas,
                                  onOpenAktivitas: shell.onOpenAktivitas,
                                ),
                              ),
                            );
                          },
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.switch_account_rounded,
                            color: kDeep,
                          ),
                          title: const Text('Ganti Role Aktif'),
                          subtitle: Text(
                            'Role saat ini: ${roleLabel(identity?.roleCode)}',
                          ),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => _openRoleSwitcher(context),
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.assignment_rounded,
                            color: kGreen,
                          ),
                          title: const Text('Ajukan Role Tambahan'),
                          subtitle: const Text(
                            'Kirim permohonan ke Ratu tanpa logout',
                          ),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) => const PilihRoleScreen(),
                            ),
                          ),
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.location_city_rounded,
                            color: kDeep,
                          ),
                          title: const Text('Ganti Koloni'),
                          subtitle: Text(identity?.koloniCode ?? '—'),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => _openKoloniSwitcher(context),
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.approval_rounded,
                            color: Color(0xFFB3372A),
                          ),
                          title: const Text('Validasi Ratu'),
                          subtitle: const Text(
                            'Antrean produk menunggu diterbitkan',
                          ),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) => const RatuScreen(),
                            ),
                          ),
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.link_rounded,
                            color: kGreen,
                          ),
                          title: const Text('Jejaring Koloni'),
                          subtitle: const Text(
                            'Keterkaitan & obrolan Ratu antar-koloni',
                          ),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) => const NetworkScreen(),
                            ),
                          ),
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.campaign_outlined,
                            color: kGold,
                          ),
                          title: const Text('Buat Koloni Baru'),
                          subtitle: const Text(
                            'Menunggu validasi admin; Ratu aktif setelah persetujuan',
                          ),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) => const CreateKoloniScreen(),
                            ),
                          ),
                        ),
                        if (identity?.koloniCode == 'mega_lokalkaryabakti') ...[
                          const Divider(height: 1, indent: 56),
                          ListTile(
                            leading: const Icon(
                              Icons.star_rounded,
                              color: kGold,
                            ),
                            title: const Text('Kurasi Mega'),
                            subtitle: const Text(
                              'Pilih produk koloni untuk katalog Mega',
                            ),
                            trailing: const Icon(Icons.chevron_right_rounded),
                            onTap: () => Navigator.of(context).push(
                              MaterialPageRoute(
                                builder: (_) => const MegaScreen(),
                              ),
                            ),
                          ),
                        ],
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: Icon(
                            identity?.verified == true
                                ? Icons.verified_user_rounded
                                : Icons.gpp_maybe_outlined,
                            color: identity?.verified == true ? kGreen : kGold,
                          ),
                          title: Text(
                            identity?.verified == true
                                ? 'Sesi terverifikasi Odoo'
                                : 'Sesi tidak terverifikasi',
                          ),
                          subtitle: Text(
                            identity?.verified == true
                                ? 'Dikonfirmasi langsung ke server Odoo. Ketuk untuk periksa ulang.'
                                : 'Odoo tidak terjangkau — ketuk untuk coba lagi.',
                          ),
                          trailing: const Icon(Icons.refresh_rounded, size: 18),
                          onTap: () async {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text('Memeriksa sesi…'),
                                duration: Duration(seconds: 2),
                              ),
                            );
                            await context.read<ApiClient>().checkSession();
                            if (!context.mounted) return;
                            final ok =
                                context.read<ApiClient>().identity?.verified ==
                                true;
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(
                                content: Text(
                                  ok
                                      ? 'Sesi terverifikasi ✓'
                                      : 'Masih tidak terverifikasi — coba lagi nanti.',
                                ),
                              ),
                            );
                          },
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.shopping_basket_rounded,
                            color: kDeep,
                          ),
                          title: const Text('Isi keranjang'),
                          subtitle: Text(
                            cart.items.isEmpty
                                ? 'Kosong'
                                : '${cart.count} item · ${rupiah(cart.total)}',
                          ),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) => const CartScreen(),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  Card(
                    child: Column(
                      children: [
                        const ListTile(
                          leading: Icon(Icons.public_rounded, color: kGreen),
                          title: Text('Namlah Web'),
                          subtitle: Text(
                            'Versi 0.4.0 (build 5) · System of record: Odoo · Pelaksana: PT LokalMart',
                          ),
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.privacy_tip_outlined,
                            color: kDeep,
                          ),
                          title: const Text('Data & privasi'),
                          subtitle: const Text(
                            'Cookie sesi disimpan lokal di perangkat ini. Bila "Ingat saya" dicentang, kredensial login disimpan terenkripsi (Keystore) di perangkat ini.',
                          ),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () => _showPrivacy(context),
                        ),
                        const Divider(height: 1, indent: 56),
                        ListTile(
                          leading: const Icon(
                            Icons.cleaning_services_outlined,
                            color: kDeep,
                          ),
                          title: const Text('Hapus data lokal'),
                          subtitle: const Text(
                            'Hapus cookie sesi, keranjang & akun tersimpan di perangkat ini.',
                          ),
                          onTap: () => _confirm(
                            context,
                            'Hapus data lokal?',
                            'Keranjang, cookie sesi, dan kredensial "Ingat saya" di perangkat ini akan dihapus.',
                            () async {
                              await cart.clear();
                              await api.clearLocalSessionData();
                              await const SavedAccountsService().clear();
                              if (context.mounted) {
                                ScaffoldMessenger.of(context).showSnackBar(
                                  const SnackBar(
                                    content: Text('Data lokal dibersihkan.'),
                                  ),
                                );
                              }
                            },
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  Card(
                    color: const Color(0xFFFBE9E4),
                    child: ListTile(
                      leading: const Icon(
                        Icons.logout_rounded,
                        color: Color(0xFFB3372A),
                      ),
                      title: const Text(
                        'Keluar',
                        style: TextStyle(
                          color: Color(0xFFB3372A),
                          fontWeight: FontWeight.w900,
                        ),
                      ),
                      subtitle: const Text(
                        'Kembali ke layar login Portal Odoo.',
                      ),
                      onTap: () => _confirm(
                        context,
                        'Keluar dari Namlah?',
                        'Sesi di perangkat ini akan ditutup.',
                        () async {
                          await api.logout();
                          if (context.mounted) {
                            Navigator.of(context).pushAndRemoveUntil(
                              MaterialPageRoute(
                                builder: (_) => const AuthGate(),
                              ),
                              (route) => false,
                            );
                          }
                        },
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildIdentityCard(ApiClient api) {
    final card = _identityCard;
    if (card == null) {
      return Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 26),
          child: _cardLoading
              ? const Center(child: CircularProgressIndicator())
              : Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.badge_outlined, size: 34, color: kMuted),
                    const SizedBox(height: 8),
                    Text(
                      _cardError ?? 'Kartu identitas belum tersedia.',
                      textAlign: TextAlign.center,
                      style: const TextStyle(fontSize: 11, color: kMuted),
                    ),
                    const SizedBox(height: 8),
                    OutlinedButton.icon(
                      onPressed: _loadIdentityCard,
                      icon: const Icon(Icons.refresh_rounded, size: 15),
                      label: const Text('Coba lagi'),
                    ),
                  ],
                ),
        ),
      );
    }
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(12, 14, 12, 15),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(22),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFFEAF1EA), Color(0xFFF8F4E7)],
        ),
        border: Border.all(color: const Color(0xFFD8C48A)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Row(
            children: [
              const Icon(Icons.badge_rounded, size: 16, color: kDeep),
              const SizedBox(width: 6),
              const Text(
                'KARTU ANGGOTA NAMLAH',
                style: TextStyle(
                  fontSize: 10.5,
                  fontWeight: FontWeight.w900,
                  letterSpacing: 0.8,
                  color: kDeep,
                ),
              ),
              const Spacer(),
              const Text(
                'BENTUK FISIK',
                style: TextStyle(
                  fontSize: 8,
                  fontWeight: FontWeight.w800,
                  color: Color(0xFF8A5A00),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          IdentityCardView(card: card, baseUrl: api.baseUrl),
          const SizedBox(height: 10),
          const Text(
            'Tampilan ini merepresentasikan kartu fisik resmi Namlah. '
            'QR pada kartu permanen dan tercetak pada kartu anggota.',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 9,
              color: Color(0xFF5C6B5E),
              height: 1.4,
            ),
          ),
        ],
      ),
    );
  }

  static Widget _tag(String text, Color bg, Color fg) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
    decoration: BoxDecoration(
      color: bg,
      borderRadius: BorderRadius.circular(8),
    ),
    child: Text(
      text,
      style: TextStyle(color: fg, fontSize: 10, fontWeight: FontWeight.w800),
    ),
  );

  static Future<void> _openRoleSwitcher(BuildContext context) async {
    final api = context.read<ApiClient>();
    final identity = api.identity;
    final roles = identity?.roleCodes ?? const <String>[];
    final current = identity?.roleCode ?? '';
    if (roles.length <= 1) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Anda hanya punya role ini. Ajukan role lain lewat Pilih Role.',
          ),
        ),
      );
      return;
    }
    final picked = await showModalBottomSheet<String>(
      context: context,
      backgroundColor: kCream,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
      ),
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 4, 16, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Ganti Role Aktif',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w900,
                  color: kDeep,
                ),
              ),
              const SizedBox(height: 4),
              const Text(
                'Mode aplikasi ikut berganti mengikuti role yang dipilih.',
                style: TextStyle(fontSize: 11, color: kMuted),
              ),
              const SizedBox(height: 12),
              for (final role in roles)
                ListTile(
                  leading: Icon(
                    role == current
                        ? Icons.radio_button_checked_rounded
                        : Icons.radio_button_unchecked_rounded,
                    color: role == current ? kGreen : kMuted,
                  ),
                  title: Text(
                    roleLabel(role),
                    style: TextStyle(
                      fontWeight: FontWeight.w800,
                      color: role == current ? kDeep : kInk,
                    ),
                  ),
                  subtitle: Text(
                    role,
                    style: const TextStyle(fontSize: 11, color: kMuted),
                  ),
                  onTap: () => Navigator.of(context).pop(role),
                ),
            ],
          ),
        ),
      ),
    );
    if (picked == null || picked == current || !context.mounted) return;
    final result = await api.switchRole(picked);
    if (!context.mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          result.ok
              ? 'Role aktif: ${roleLabel(picked)}.'
              : (result.error ?? 'Gagal mengganti role.'),
        ),
      ),
    );
  }

  static Future<void> _openKoloniSwitcher(BuildContext context) async {
    final api = context.read<ApiClient>();
    final active = api.identity?.koloniCode ?? '';
    final picked = await showModalBottomSheet<ColonyOption>(
      context: context,
      isScrollControlled: true,
      backgroundColor: kCream,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
      ),
      builder: (sheetContext) => KoloniSwitcherSheet(activeKoloniCode: active),
    );
    if (picked == null || picked.koloniCode == active || !context.mounted) {
      return;
    }
    final result = await api.joinKoloni(picked.koloniCode);
    if (!context.mounted) return;
    final name = picked.name.isNotEmpty ? picked.name : picked.koloniCode;
    final message = !result.ok
        ? (result.error ?? 'Gagal mengajukan pindah koloni.')
        : result.pending
        ? 'Permintaan menunggu persetujuan Ratu koloni "$name". Anda tetap di koloni ini sampai disetujui.'
        : 'Berpindah ke $name.';
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(message)));
  }

  static void _confirm(
    BuildContext context,
    String title,
    String message,
    Future<void> Function() onConfirm,
  ) {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: Text(message),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Batal'),
          ),
          FilledButton.tonalIcon(
            onPressed: () async {
              Navigator.of(context).pop();
              await onConfirm();
            },
            icon: const Icon(Icons.check_rounded),
            label: const Text('Ya, lanjut'),
          ),
        ],
      ),
    );
  }

  static void _showPrivacy(BuildContext context) {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Data & privasi'),
        content: const Text(
          'Namlah menyimpan hanya cookie sesi (HMAC, httpOnly bila didukung) dan keranjang lokal di perangkat ini. '
          'Tidak ada data transaksi yang disimpan di luar Odoo. Foto & pesan tersimpan di sistem of record (Odoo) milik koperasi.\n\n'
          'Untuk menghapus akun & seluruh data Anda, hubungi Ratu Koloni atau pengurus koperasi.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Mengerti'),
          ),
        ],
      ),
    );
  }
}
