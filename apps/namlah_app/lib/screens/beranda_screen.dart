import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../cart.dart';
import '../theme.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import '../widgets/qr_resolve_sheet.dart';
import '../widgets/qr_scanner_sheet.dart';
import 'auth_gate.dart';
import 'beranda_notifications_dialog.dart';
import 'akun_screen.dart';
import 'aktivitas_screen.dart';
import 'misi_screen.dart';
import 'alkaff_live_console_screen.dart';
import 'theater_editor_screen.dart';
import 'authenticator_screen.dart';
import 'barang_bekas_screen.dart';
import 'catalog_screen.dart';
import 'ewallet_screen.dart';
import 'jastip_screen.dart';
import 'koloni_admin_screen.dart';
import 'kasir_screen.dart';
import 'komunitas_screen.dart';
import 'trip_route_screen.dart';
import 'kurasi_katalog_screen.dart';
import 'map_screen.dart';
import 'network_screen.dart';
import 'ojek_screen.dart';
import 'iot_screen.dart';
import 'paket_screen.dart';
import 'pustaka_screen.dart';
import 'qr_manager_screen.dart';
import 'trace_screen.dart';
import 'ratu_screen.dart';
import 'survey_screen.dart';
import 'task_map_screen.dart';
import 'toko_screen.dart';
import 'tiket_kereta_screen.dart';
import 'transportasi_screen.dart';
import 'whatsapp_log_screen.dart';

/// Data ringkas KPI beranda (dari `/api/admin/stats` + fallback).
typedef _KpiData = ({
  int semut,
  int validasi,
  int order,
  int tugas,
  int orderNilai,
  int koloniTerdaftar,
});

/// Jenis kartu KPI yang bisa diklik di beranda.
enum _KpiType { koloni, semut, validasi, order, tugas }

/// Format angka menjadi rupiah, mis. `Rp 1.250.000`.
String _rp(num value) =>
    'Rp ${value.toStringAsFixed(0).replaceAllMapped(RegExp(r'(\d{1,3})(?=(\d{3})+(?!\d))'), (m) => '${m[1]}.')}';

/// Beranda Namlah — Home View ala Odoo Enterprise (Sarang Semut).
/// Banner atas bisa ciut/expand saat scroll; semua navigasi lewat tile beranda.
class BerandaScreen extends StatefulWidget {
  const BerandaScreen({super.key});

  @override
  State<BerandaScreen> createState() => _BerandaScreenState();
}

class _BerandaScreenState extends State<BerandaScreen> {
  final _search = TextEditingController();
  final _searchFocus = FocusNode();
  final _banner = BannerCollapseController();
  String _category = 'Semua';
  String _grouping = 'category';
  late Future<_KpiData> _kpiFuture;
  int _notifCount = 0;

  @override
  void initState() {
    super.initState();
    _search.addListener(() => setState(() {}));
    _kpiFuture = _fetchKpis();
    _refreshNotifCount();
  }

  /// Muat jumlah notifikasi beranda (untuk badge di lonceng banner).
  Future<void> _refreshNotifCount() async {
    try {
      final api = context.read<ApiClient>();
      final last = await api.lastReadTimes();
      final res = await api.fetchBerandaNotifications(
        since: last['beranda'],
        chat: last['chat'],
        forum: last['forum'],
        article: last['article'],
      );
      if (!mounted) return;
      setState(() => _notifCount = res.total);
    } catch (_) {
      if (!mounted) return;
      setState(() => _notifCount = 0);
    }
  }

  /// Buka pop-up notifikasi beranda.
  Future<void> _showNotifications() async {
    await showBerandaNotifications(context, _openNotifTarget);
    if (mounted) _refreshNotifCount();
  }

  /// Item trip langsung membuka rute; item lain membuka tab tujuan.
  Future<void> _openNotifTarget(String target, int? taskId) async {
    if (taskId != null) {
      await _openTrip(taskId);
      return;
    }
    switch (target) {
      case 'aktivitas':
        _open('Aktivitas');
        break;
      case 'validasi':
        _open('Validasi Produk');
        break;
      case 'komunitas':
        _open('Komunitas');
        break;
      case 'kasir':
        _open('Kasir');
        break;
      case 'ojek':
        _open('Ojek');
        break;
      case 'peta_trip':
        _open('Peta Trip');
        break;
      case 'transportasi':
        _open('Transportasi');
        break;
      case 'ewallet':
        _open('E-Wallet');
        break;
      case 'akun':
        _open('Akun Saya');
        break;
      case 'checkout':
        _open('Katalog Koloni');
        break;
    }
  }

  Future<void> _openTrip(int taskId) async {
    try {
      final trip = await context.read<ApiClient>().resolveTripShare(
        taskId: taskId,
      );
      if (!mounted || trip == null) return;
      await Navigator.of(context).push(
        MaterialPageRoute(builder: (_) => TripRouteScreen.fromHistory(trip)),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(friendlyError(e))));
    }
  }

  @override
  void dispose() {
    _banner.dispose();
    _search.dispose();
    _searchFocus.dispose();
    super.dispose();
  }

  Future<_KpiData> _fetchKpis() async {
    final api = context.read<ApiClient>();
    int semut = 0,
        validasi = 0,
        order = 0,
        tugas = 0,
        orderNilai = 0,
        koloniTerdaftar = 0;
    // Admin/Ratu: endpoint khusus /api/admin/stats (satu request saja).
    try {
      final stats = await api.fetchAdminStats();
      semut = stats.semutTerdaftar;
      validasi = stats.menungguValidasi;
      order = stats.orderHariIni;
      orderNilai = stats.orderNilaiHariIni.toInt();
      tugas = stats.tugasSaya;
      koloniTerdaftar = stats.koloniTerdaftar;
    } catch (_) {
      // Fallback: coba hitung langsung via API koloni (tanpa /api/admin/stats)
      try {
        final queue = await api.fetchSubmissionQueue(status: 'pending');
        validasi = queue.length;
      } catch (_) {
        validasi = 0;
      }
      try {
        final kanban = await api.fetchKanban(api.identity?.koloniCode ?? '');
        tugas = kanban.expand((p) => p.tasks).length;
      } catch (_) {
        tugas = 0;
      }
    }
    return (
      semut: semut,
      validasi: validasi,
      order: order,
      tugas: tugas,
      orderNilai: orderNilai,
      koloniTerdaftar: koloniTerdaftar,
    );
  }

  // Ratu/admin melihat semua aplikasi; role semut hanya pembatas akses
  // dalam satu koloni — tiap role melihat aplikasi yang relevan di bawah.
  // `instituteOnly` = hanya Administrator Institute (role 'admin'), bukan Ratu.
  List<_AppAction> _allActions(BuildContext context) {
    final identity = context.read<ApiClient>().identity;
    final role = identity?.roleCode?.toLowerCase() ?? '';
    final isAdmin = role == 'admin' || role == 'ratu';
    final canKomunitas = identity?.canAccessKomunitas ?? false;
    final actions = <_AppAction>[
      const _AppAction(
        'Katalog Koloni',
        Icons.storefront_rounded,
        'Produk & jasa',
        'Niaga',
        logo: 'assets/icon/menu/katalog_koloni.svg',
      ),
      const _AppAction(
        'Katalog Jastip',
        Icons.shopping_bag_rounded,
        'Produk toko luar via jastip',
        'Niaga',
        logo: 'assets/icon/menu/katalog_jastip.svg',
      ),
      const _AppAction(
        'Komunitas',
        Icons.groups_rounded,
        'Kabar, Forum & Chat',
        'Komunitas',
      ),
      const _AppAction(
        'Aktivitas',
        Icons.view_kanban_rounded,
        'Kanban tugas & template SOP',
        'Koloni',
      ),
      const _AppAction(
        'Peta Koloni',
        Icons.map_rounded,
        'Lihat wilayah & rute',
        'Koloni',
      ),
      const _AppAction(
        'Validasi Produk',
        Icons.fact_check_rounded,
        'Antrean submission',
        'Kurasi',
        roles: {'ratu', 'admin'},
      ),
      const _AppAction(
        'Misi Namlah',
        Icons.flag_rounded,
        'Penugasan berbasis role',
        'Koloni',
      ),
      const _AppAction(
        'Kurasi Katalog',
        Icons.swap_horiz_rounded,
        'Pindah produk antar katalog',
        'Kurasi',
        roles: {'ratu', 'admin'},
      ),
      const _AppAction(
        'Kasir',
        Icons.point_of_sale_rounded,
        'Jualan agen & koloni',
        'Niaga',
        logo: 'assets/icon/menu/kasir.svg',
        roles: {'kasir', 'agen'},
      ),
      const _AppAction(
        'Paket',
        Icons.local_shipping_rounded,
        'Antaran kurir koloni',
        'Niaga',
        logo: 'assets/icon/menu/paket.svg',
        roles: {
          'kurir',
          'ojek',
          'angkutan',
          'becak',
          'taxi',
          'angkot',
          'buskota',
          'kereta',
          'shuttle',
          'antarkota',
        },
      ),
      const _AppAction(
        'Survey',
        Icons.assignment_rounded,
        'Survey produk UMKM',
        'Komunitas',
        roles: {'surveyor'},
      ),
      const _AppAction(
        'Toko',
        Icons.storefront_rounded,
        'UMKM koloni · daftar & kelola',
        'Niaga',
        logo: 'assets/icon/menu/toko.svg',
        roles: {'ratu', 'admin'},
      ),
      const _AppAction(
        'Transportasi',
        Icons.directions_bus_rounded,
        'Angkot & DAMRI Jember',
        'Niaga',
        logo: 'assets/icon/menu/transportasi.svg',
        roles: {
          'ojek',
          'becak',
          'taxi',
          'angkot',
          'buskota',
          'kereta',
          'shuttle',
          'antarkota',
          'angkutan',
        },
      ),
      const _AppAction(
        'Ojek',
        Icons.two_wheeler_rounded,
        'Ojek koloni di peta',
        'Niaga',
        logo: 'assets/icon/menu/ojek.svg',
      ),
      const _AppAction(
        'Peta Trip',
        Icons.route_rounded,
        'Posisi task & driver realtime',
        'Niaga',
      ),
      const _AppAction(
        'E-Wallet',
        Icons.account_balance_wallet_rounded,
        'Saldo & top-up',
        'Niaga',
        logo: 'assets/icon/menu/e_wallet.svg',
      ),
      const _AppAction(
        'Barang Bekas',
        Icons.recycling_rounded,
        'Jual / gratis barang bekas',
        'Niaga',
        logo: 'assets/icon/menu/barang_bekas.svg',
      ),
      const _AppAction(
        'Tiket Kereta',
        Icons.confirmation_number_rounded,
        'Rute & estimasi harga',
        'Niaga',
        logo: 'assets/icon/menu/tiket_kereta.svg',
      ),
      const _AppAction(
        'Log WhatsApp',
        Icons.chat_rounded,
        'Riwayat WA',
        'Kurasi',
        roles: {'ratu', 'admin'},
      ),
      const _AppAction(
        'Authenticator',
        Icons.enhanced_encryption_rounded,
        'Kunci 2FA akun Ratu/Admin',
        'Kurasi',
        roles: {'ratu', 'admin'},
      ),
      const _AppAction(
        'Jejaring Koloni',
        Icons.hub_rounded,
        'Aliansi antar koloni',
        'Koloni',
        roles: {'ratu', 'admin'},
      ),
      const _AppAction(
        'Koloni',
        Icons.hive_rounded,
        'Kelola semua koloni & anggota',
        'Koloni',
        roles: {'admin'},
      ),
      // Scan QR dibuka untuk SEMUA peran login (termasuk surveyor).
      const _AppAction(
        'Pindai QR',
        Icons.qr_code_scanner_rounded,
        'Pindai & cek QR Namlah',
        'Koloni',
      ),
      const _AppAction(
        'QR Namlah',
        Icons.qr_code_2_rounded,
        'Stiker & export QR',
        'Koloni',
        roles: {'admin'},
        instituteOnly: true,
      ),
      const _AppAction(
        'Tracing Namlah',
        Icons.qr_code_scanner_rounded,
        'Serial produk & kepemilikan',
        'Koloni',
        roles: {
          'admin', 'ratu', 'koperasi', 'kasir', 'agen', 'umkm', 'manufaktur',
          'surveyor', 'member', 'kurir', 'ojek', 'becak', 'taxi', 'angkot',
          'buskota', 'kereta', 'shuttle', 'antarkota',
        },
      ),
      const _AppAction(
        'Membership',
        Icons.group_add_rounded,
        'Semut terdaftar',
        'Koloni',
      ),
      const _AppAction(
        'Pustaka',
        Icons.menu_book_rounded,
        'Katalog ebook & progres baca',
        'Komunitas',
        logo: 'assets/icon/menu/pustaka.svg',
      ),
      const _AppAction(
        'CCTV Kios',
        Icons.videocam_rounded,
        'Pantau kamera kios koloni',
        'Koloni',
        logo: 'assets/icon/menu/cctv_kios.svg',
        roles: {'ratu', 'admin'},
      ),
      const _AppAction(
        'Live Console',
        Icons.movie_filter_rounded,
        'Kontrol theater LOKAL & ALKAFF',
        'Kurasi',
      ),
      const _AppAction(
        'Theater Editor',
        Icons.view_in_ar_rounded,
        'Editor Scentmod / Theater (admin)',
        'Kurasi',
        instituteOnly: true,
      ),
      const _AppAction(
        'Akun Saya',
        Icons.person_rounded,
        'Profil & pengaturan',
        'Akun',
      ),
    ];
    final filtered = isAdmin
        ? actions
            .where((a) => !a.instituteOnly || role == 'admin')
            .toList(growable: false)
        : actions
            .where(
              (a) =>
                  !a.instituteOnly &&
                  (a.roles.isEmpty || a.roles.contains(role)),
            )
            .toList(growable: false);
    if (canKomunitas) return filtered;
    return filtered
        .where((a) => a.label != 'Komunitas')
        .toList(growable: false);
  }

  static const _categoryOrder = [
    'Niaga',
    'Koloni',
    'Komunitas',
    'Kurasi',
    'Akun',
  ];

  List<_AppAction> get _searched {
    final apps = _allActions(context);
    final q = _search.text.trim().toLowerCase();
    return apps.where((a) {
      if (_category != 'Semua' && a.category != _category) return false;
      if (q.isEmpty) return true;
      return a.label.toLowerCase().contains(q) ||
          a.subtitle.toLowerCase().contains(q);
    }).toList();
  }

  List<String> _presentCategories(List<_AppAction> apps) {
    final cats = apps.map((a) => a.category).toSet();
    return _categoryOrder.where(cats.contains).toList();
  }

  Widget _buildControls(BuildContext context) {
    final apps = _allActions(context);
    final present = _presentCategories(apps);
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        HeroSearchField(
          controller: _search,
          focusNode: _searchFocus,
          hintText: 'Cari aplikasi…',
        ),
        const SizedBox(height: 10),
        SizedBox(
          height: 34,
          child: Row(
            children: [
              Expanded(
                child: SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  physics: const BouncingScrollPhysics(),
                  child: Row(
                    children: [
                      for (final entry in [
                        ('Semua', 'Semua'),
                        for (final c in present) (c, c),
                      ])
                        HeroChip(
                          label: entry.$2,
                          active: _category == entry.$1,
                          onTap: () => setState(() => _category = entry.$1),
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: 10),
              HeroChip(
                label: 'Kategori',
                icon: Icons.grid_view_rounded,
                active: _grouping == 'category',
                onTap: () => setState(() => _grouping = 'category'),
              ),
              HeroChip(
                label: 'A–Z',
                icon: Icons.sort_by_alpha_rounded,
                active: _grouping == 'az',
                onTap: () => setState(() => _grouping = 'az'),
              ),
            ],
          ),
        ),
      ],
    );
  }

  List<Widget> _resultsSections() {
    final results = _searched;
    if (results.isEmpty) {
      return const [
        Padding(
          padding: EdgeInsets.symmetric(vertical: 14),
          child: Text(
            'Tidak ada aplikasi cocok dengan pencarian Anda.',
            textAlign: TextAlign.center,
            style: TextStyle(color: kMuted, fontWeight: FontWeight.w600),
          ),
        ),
      ];
    }
    if (_grouping == 'az') {
      return [
        _AppGrid(
          apps: [...results]..sort((a, b) => a.label.compareTo(b.label)),
          onOpen: _open,
        ),
      ];
    }
    final sections = <Widget>[];
    for (final cat in _presentCategories(results)) {
      final inCat = results.where((a) => a.category == cat).toList();
      if (inCat.isEmpty) continue;
      sections.add(_SectionTitle(label: cat));
      sections.add(const SizedBox(height: 10));
      sections.add(_AppGrid(apps: inCat, onOpen: _open));
      sections.add(const SizedBox(height: 14));
    }
    return sections;
  }

  Route _push(Widget screen) => MaterialPageRoute(builder: (_) => screen);

  /// Pintu scan terpadu: hasil scan apa adanya → resolver → sheet sesuai peran.
  Future<void> _openQrScanner() async {
    final isAdmin = isInstituteAdmin(context);
    final raw = await showQrScannerSheet(context);
    if (raw == null || raw.isEmpty || !mounted) return;
    await showQrScanFlow(context, raw, isAdmin: isAdmin);
  }

  void _open(String label) {
    switch (label) {
      case 'Katalog Koloni':
        Navigator.of(context).push(_push(const CatalogScreen()));
        break;
      case 'Katalog Jastip':
        Navigator.of(context).push(_push(const JastipScreen()));
        break;
      case 'Komunitas':
        Navigator.of(context).push(_push(const KomunitasScreen()));
        break;
      case 'Aktivitas':
        Navigator.of(context).push(_push(const AktivitasScreen()));
        break;
      case 'Misi Namlah':
        Navigator.of(context).push(_push(const MisiScreen()));
        break;
      case 'Peta Koloni':
        Navigator.of(context).push(_push(const MapScreen()));
        break;
      case 'Validasi Produk':
        Navigator.of(context).push(_push(const RatuScreen()));
        break;
      case 'Kurasi Katalog':
        Navigator.of(context).push(_push(const KurasiKatalogScreen()));
        break;
      case 'Kasir':
        Navigator.of(context).push(_push(const KasirScreen()));
        break;
      case 'Paket':
        Navigator.of(context).push(_push(const PaketScreen()));
        break;
      case 'Survey':
        Navigator.of(context).push(_push(const SurveyScreen()));
        break;
      case 'Toko':
        Navigator.of(context).push(_push(const TokoScreen()));
        break;
      case 'Transportasi':
        Navigator.of(context).push(_push(const TransportasiScreen()));
        break;
      case 'E-Wallet':
        Navigator.of(context).push(_push(const EwalletScreen()));
        break;
      case 'Ojek':
        Navigator.of(context).push(_push(const OjekScreen()));
        break;
      case 'Peta Trip':
        Navigator.of(context).push(_push(const TaskMapScreen()));
        break;
      case 'Barang Bekas':
        Navigator.of(context).push(_push(const BarangBekasScreen()));
        break;
      case 'Tiket Kereta':
        Navigator.of(context).push(_push(const TiketKeretaScreen()));
        break;
      case 'Log WhatsApp':
        Navigator.of(context).push(_push(const WhatsAppLogScreen()));
        break;
      case 'Authenticator':
        Navigator.of(context).push(_push(const AuthenticatorScreen()));
        break;
      case 'Koloni':
        Navigator.of(context).push(_push(const KoloniScreen()));
        break;
      case 'Pindai QR':
        _openQrScanner();
        break;
      case 'QR Namlah':
        Navigator.of(context).push(_push(const QrManagerScreen()));
        break;
      case 'Tracing Namlah':
        Navigator.of(context).push(_push(const TraceScreen()));
        break;
      case 'Jejaring Koloni':
        Navigator.of(context).push(_push(const NetworkScreen()));
        break;
      case 'Membership':
      case 'Akun Saya':
        Navigator.of(context).push(_push(const AkunScreen()));
        break;
      case 'Pustaka':
        Navigator.of(context).push(_push(const PustakaScreen()));
        break;
      case 'CCTV Kios':
        Navigator.of(context).push(_push(const IotScreen()));
        break;
      case 'Live Console':
        Navigator.of(context).push(_push(const AlkaffLiveConsoleScreen()));
        break;
      case 'Theater Editor':
        Navigator.of(context).push(_push(const TheaterEditorScreen()));
        break;
    }
  }

  /// Buka pop-up detail KPI (kartu mini di bawah banner).
  /// Tombol di dalam pop-up merujuk ke menu terkait di beranda.
  void _showKpiDetail(_KpiType type, _KpiData data) {
    final api = context.read<ApiClient>();
    showDialog<void>(
      context: context,
      builder: (ctx) => _KpiDetailDialog(
        type: type,
        data: data,
        koloni: api.identity?.koloniCode ?? '',
        role: api.identity?.roleCode ?? '',
        onOpenMenu: (label) {
          Navigator.of(ctx).pop();
          _open(label);
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final cart = context.watch<CartStore>();
    final identity = api.identity;
    final koloni = identity?.koloniCode ?? '';
    final name = (identity?.name?.trim().isNotEmpty ?? false)
        ? identity!.name!.trim()
        : 'Semut';
    final role = identity?.roleCode ?? '';
    final roleLower = role.toLowerCase();
    // Member biasa: keranjang milik pembeli (client-side) ditambahkan ke badge;
    // kasir/agen: keranjang belum diproses sudah dihitung server.
    final badgeCount =
        _notifCount +
        ((roleLower == 'kasir' || roleLower == 'agen') ? 0 : cart.count);
    final semutId = identity?.semutId ?? '';

    return NotificationListener<ScrollNotification>(
      onNotification: _banner.handleScroll,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            name: name,
            koloni: koloni,
            role: role,
            semutId: semutId,
            onSearch: () {
              _banner.expand();
              _searchFocus.requestFocus();
            },
            controls: _buildControls(context),
            trailing: [
              _NotifBell(count: badgeCount, onTap: _showNotifications),
            ],
          ),
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _KpiRow(kpiFuture: _kpiFuture, onCardTap: _showKpiDetail),
                  const SizedBox(height: 18),
                  _SectionTitle(
                    label:
                        (_search.text.trim().isNotEmpty || _category != 'Semua')
                        ? 'Hasil (${_searched.length})'
                        : 'Semua Aplikasi',
                  ),
                  const SizedBox(height: 10),
                  ..._resultsSections(),
                  const SizedBox(height: 18),
                  const _SectionTitle(label: 'Akses Cepat'),
                  const SizedBox(height: 10),
                  _QuickAccess(
                    onOpen: _open,
                    actions: _allActions(context).take(6).toList(),
                  ),
                  const SizedBox(height: 18),
                  const _Footer(),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _KpiRow extends StatelessWidget {
  const _KpiRow({required this.kpiFuture, required this.onCardTap});
  final Future<_KpiData> kpiFuture;
  final void Function(_KpiType type, _KpiData data) onCardTap;

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<_KpiData>(
      future: kpiFuture,
      builder: (context, snapshot) {
        final k =
            snapshot.data ??
            (
              semut: 0,
              validasi: 0,
              order: 0,
              tugas: 0,
              orderNilai: 0,
              koloniTerdaftar: 0,
            );
        final width = MediaQuery.of(context).size.width;
        final cross = width < 700 ? 2 : (width < 1000 ? 3 : 5);
        return GridView.count(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          crossAxisCount: cross,
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          childAspectRatio: width < 600 ? 2.6 : 3.4,
          children: [
            _KpiCard(
              icon: Icons.groups_rounded,
              value: '${k.koloniTerdaftar}',
              label: 'KOLONI TERDAFTAR',
              highlight: false,
              onTap: () => onCardTap(_KpiType.koloni, k),
            ),
            _KpiCard(
              icon: Icons.people_alt_rounded,
              value: '${k.semut}',
              label: 'SEMUT TERDAFTAR',
              highlight: false,
              onTap: () => onCardTap(_KpiType.semut, k),
            ),
            _KpiCard(
              icon: Icons.hourglass_top_rounded,
              value: '${k.validasi}',
              label: 'MENUNGGU VALIDASI',
              highlight: true,
              onTap: () => onCardTap(_KpiType.validasi, k),
            ),
            _KpiCard(
              icon: Icons.shopping_cart_rounded,
              value: '${k.order}',
              sub: _rp(k.orderNilai),
              label: 'ORDER HARI INI',
              highlight: false,
              leaf: true,
              onTap: () => onCardTap(_KpiType.order, k),
            ),
            _KpiCard(
              icon: Icons.task_alt_rounded,
              value: '${k.tugas}',
              label: 'TUGAS SAYA',
              highlight: false,
              onTap: () => onCardTap(_KpiType.tugas, k),
            ),
          ],
        );
      },
    );
  }
}

class _KpiCard extends StatelessWidget {
  const _KpiCard({
    required this.icon,
    required this.value,
    required this.label,
    this.sub,
    this.highlight = false,
    this.leaf = false,
    required this.onTap,
  });
  final IconData icon;
  final String value;
  final String? sub;
  final String label;
  final bool highlight;
  final bool leaf;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: '$label: $value. Ketuk untuk melihat detail.',
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(16),
          child: Ink(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: kInk, width: 1.8),
              boxShadow: const [
                BoxShadow(offset: Offset(3, 3), color: Color(0x1F000000)),
              ],
            ),
            child: Stack(
              children: [
                Row(
                  children: [
                    Container(
                      width: 48,
                      height: 48,
                      alignment: Alignment.center,
                      decoration: BoxDecoration(
                        color: highlight ? kGold : (leaf ? kGreen : kCream),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: kInk, width: 1.4),
                      ),
                      child: Icon(
                        icon,
                        color: highlight || leaf ? Colors.white : kInk,
                        size: 22,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            value,
                            style: const TextStyle(
                              fontSize: 22,
                              fontWeight: FontWeight.w900,
                              color: kInk,
                            ),
                          ),
                          if (sub != null)
                            Text(
                              sub!,
                              style: const TextStyle(
                                fontSize: 10.5,
                                fontWeight: FontWeight.w800,
                                color: kGreen,
                              ),
                            ),
                          Text(
                            label,
                            maxLines: 2,
                            style: const TextStyle(
                              fontSize: 8.5,
                              fontWeight: FontWeight.w800,
                              color: kMuted,
                              letterSpacing: 0.5,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const Positioned(
                  top: 0,
                  right: 0,
                  child: Icon(
                    Icons.info_outline_rounded,
                    size: 13,
                    color: kMuted,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Satu baris detail di dalam pop-up KPI.
typedef _DetailRow = ({String label, String value});

/// Hasil pemuatan detail KPI untuk pop-up (`live: true` = dari `/api/kpi/detail`).
typedef _KpiDetail = ({
  List<_DetailRow> rows,
  int value,
  String? valueSub,
  bool live,
});

/// Pop-up detail kartu KPI beranda.
/// Menampilkan angka besar + detail tambahan (live dari API bila tersedia),
/// lalu tombol yang merujuk ke menu terkait di Menu Utama webapp.
class _KpiDetailDialog extends StatefulWidget {
  const _KpiDetailDialog({
    required this.type,
    required this.data,
    required this.koloni,
    required this.role,
    required this.onOpenMenu,
  });
  final _KpiType type;
  final _KpiData data;
  final String koloni;
  final String role;
  final void Function(String label) onOpenMenu;

  @override
  State<_KpiDetailDialog> createState() => _KpiDetailDialogState();
}

class _KpiDetailDialogState extends State<_KpiDetailDialog> {
  late final Future<_KpiDetail> _detailFuture = _loadDetail();

  ({
    String title,
    IconData icon,
    Color accent,
    Color iconColor,
    String target,
    String description,
    String valueText,
    String? valueSub,
  })
  get _meta {
    final d = widget.data;
    switch (widget.type) {
      case _KpiType.koloni:
        // Menu "Koloni" hanya untuk Administrator Institute; Ratu/lainnya diarahkan
        // ke Peta Koloni agar tidak membuka layar yang kosong.
        final isInstitute = widget.role.toLowerCase() == 'admin';
        return (
          title: 'Koloni Terdaftar',
          icon: Icons.groups_rounded,
          accent: kCream,
          iconColor: kInk,
          target: isInstitute ? 'Koloni' : 'Peta Koloni',
          description: 'Jumlah koloni yang terdaftar di jaringan Namlah.',
          valueText: '${d.koloniTerdaftar}',
          valueSub: null,
        );
      case _KpiType.semut:
        return (
          title: 'Semut Terdaftar',
          icon: Icons.people_alt_rounded,
          accent: kCream,
          iconColor: kInk,
          target: 'Membership',
          description:
              'Jumlah semut/mitra yang terdaftar di seluruh jaringan Namlah.',
          valueText: '${d.semut}',
          valueSub: null,
        );
      case _KpiType.validasi:
        return (
          title: 'Menunggu Validasi',
          icon: Icons.hourglass_top_rounded,
          accent: kGold,
          iconColor: Colors.white,
          target: 'Validasi Produk',
          description:
              'Produk/submission yang menunggu kurasi Ratu atau Admin.',
          valueText: '${d.validasi}',
          valueSub: null,
        );
      case _KpiType.order:
        return (
          title: 'Order Hari Ini',
          icon: Icons.shopping_cart_rounded,
          accent: kGreen,
          iconColor: Colors.white,
          target: 'Kasir',
          description: 'Transaksi yang tercatat hari ini di kasir koloni/agen.',
          valueText: '${d.order}',
          valueSub: _rp(d.orderNilai),
        );
      case _KpiType.tugas:
        return (
          title: 'Tugas Saya',
          icon: Icons.task_alt_rounded,
          accent: kCream,
          iconColor: kInk,
          target: 'Aktivitas',
          description:
              'Misi & tugas yang di-assign ke Anda di papan kanban koloni.',
          valueText: '${d.tugas}',
          valueSub: null,
        );
    }
  }

  /// Ambil detail tambahan dari API. Tidak pernah melempar —
  /// bila gagal, jatuh ke endpoint/angka dasar dari kartu.
  Future<_KpiDetail> _loadDetail() async {
    final api = context.read<ApiClient>();
    final meta = _meta;
    // Jalur utama: endpoint KPI khusus (role-aware, satu request).
    try {
      final d = await api.fetchKpiDetail(kind: widget.type.name);
      if (d.rows.isNotEmpty) {
        return (
          rows: d.rows
              .map((r) => (label: r.label, value: r.value))
              .toList(growable: false),
          value: d.value,
          valueSub: d.valueSub,
          live: true,
        );
      }
    } catch (_) {
      // Backend belum menyajikan /api/kpi/detail — fallback di bawah.
    }
    return (
      rows: await _loadLegacyDetail(),
      value: _metaValue,
      valueSub: meta.valueSub,
      live: false,
    );
  }

  int get _metaValue => switch (widget.type) {
    _KpiType.koloni => widget.data.koloniTerdaftar,
    _KpiType.semut => widget.data.semut,
    _KpiType.validasi => widget.data.validasi,
    _KpiType.order => widget.data.order,
    _KpiType.tugas => widget.data.tugas,
  };

  /// Fallback: endpoint-endpoint lama (dipakai bila /api/kpi/detail belum ada).
  Future<List<_DetailRow>> _loadLegacyDetail() async {
    final api = context.read<ApiClient>();
    final rows = <_DetailRow>[];
    switch (widget.type) {
      case _KpiType.koloni:
        if (widget.koloni.isNotEmpty) {
          rows.add((label: 'Koloni Anda', value: widget.koloni));
        }
        try {
          final page = await api.fetchColonies(limit: 5);
          rows.add((label: 'Total koloni (daftar)', value: '${page.total}'));
          for (final c in page.colonies) {
            final name = c.name.trim();
            rows.add((
              label: name.isEmpty ? c.koloniCode : name,
              value: c.koloniCode,
            ));
          }
        } catch (_) {
          rows.add((
            label: 'Total koloni terdaftar',
            value: '${widget.data.koloniTerdaftar}',
          ));
        }
        return rows;
      case _KpiType.semut:
        if (widget.koloni.isNotEmpty) {
          try {
            final detail = await api.fetchKoloniMembers(widget.koloni);
            rows.add((
              label: 'Anggota koloni ${widget.koloni}',
              value: '${detail.total}',
            ));
            if (detail.ratuName.trim().isNotEmpty) {
              rows.add((label: 'Ratu koloni', value: detail.ratuName));
            }
            for (final e in detail.byKind.entries.take(4)) {
              rows.add((label: 'Jenis: ${e.key}', value: '${e.value}'));
            }
            return rows;
          } catch (_) {
            // Bukan Ratu/Admin atau API gagal — pakai angka dasar.
          }
        }
        rows.add((
          label: 'Total semut terdaftar',
          value: '${widget.data.semut}',
        ));
        if (widget.koloni.isNotEmpty) {
          rows.add((label: 'Koloni Anda', value: widget.koloni));
        }
        return rows;
      case _KpiType.validasi:
        try {
          final queue = await api.fetchSubmissionQueue(status: 'pending');
          rows.add((label: 'Antrean pending (API)', value: '${queue.length}'));
          for (final s in queue.take(5)) {
            rows.add((label: s.name, value: s.price > 0 ? _rp(s.price) : '-'));
          }
          if (queue.length > 5) {
            rows.add((
              label: 'Dan lainnya',
              value: '+${queue.length - 5} pengajuan',
            ));
          }
        } catch (_) {
          rows.add((
            label: 'Antrean menunggu',
            value: '${widget.data.validasi}',
          ));
        }
        return rows;
      case _KpiType.order:
        try {
          final res = await api.fetchCashierOrdersWithSummary();
          rows.add((
            label: 'Transaksi hari ini',
            value: '${res.summary.todayCount}',
          ));
          rows.add((
            label: 'Nilai hari ini',
            value: _rp(res.summary.todayTotal),
          ));
          rows.add((
            label: 'Total struk tercatat',
            value: '${res.summary.countListed}',
          ));
          rows.add((
            label: 'Nilai total tercatat',
            value: _rp(res.summary.totalListed),
          ));
        } catch (_) {
          rows.add((label: 'Order hari ini', value: '${widget.data.order}'));
          rows.add((
            label: 'Nilai order hari ini',
            value: _rp(widget.data.orderNilai),
          ));
        }
        return rows;
      case _KpiType.tugas:
        try {
          final phases = await api.fetchKanban(widget.koloni);
          var total = 0;
          final phaseRows = <_DetailRow>[];
          for (final p in phases) {
            total += p.tasks.length;
            if (p.tasks.isNotEmpty) {
              phaseRows.add((
                label: 'Fase · ${p.name}',
                value: '${p.tasks.length} tugas',
              ));
            }
          }
          rows.add((label: 'Total tugas di papan', value: '$total'));
          rows.addAll(phaseRows.take(6));
        } catch (_) {
          rows.add((label: 'Tugas saya', value: '${widget.data.tugas}'));
        }
        return rows;
    }
  }

  @override
  Widget build(BuildContext context) {
    final meta = _meta;
    return Dialog(
      insetPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 32),
      backgroundColor: Colors.transparent,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 440, maxHeight: 620),
        child: Container(
          decoration: BoxDecoration(
            color: kCream,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: kInk, width: 1.8),
            boxShadow: const [
              BoxShadow(offset: Offset(4, 4), color: Color(0x33000000)),
            ],
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              // ── Header ────────────────────────────────────────────────
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 14, 6, 0),
                child: Row(
                  children: [
                    Container(
                      width: 46,
                      height: 46,
                      alignment: Alignment.center,
                      decoration: BoxDecoration(
                        color: meta.accent,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: kInk, width: 1.4),
                      ),
                      child: Icon(meta.icon, color: meta.iconColor, size: 22),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            meta.title,
                            style: const TextStyle(
                              fontSize: 15.5,
                              fontWeight: FontWeight.w900,
                              color: kInk,
                              letterSpacing: 0.2,
                            ),
                          ),
                          Text(
                            'Detail · Beranda Namlah',
                            style: const TextStyle(
                              fontSize: 10,
                              fontWeight: FontWeight.w600,
                              color: kMuted,
                              letterSpacing: 0.4,
                            ),
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      tooltip: 'Tutup',
                      icon: const Icon(Icons.close_rounded),
                      color: kInk,
                      onPressed: () => Navigator.of(context).pop(),
                    ),
                  ],
                ),
              ),
              // ── Angka utama (live dari /api/kpi/detail bila tersedia) ─
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 8, 20, 0),
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: FutureBuilder<_KpiDetail>(
                    future: _detailFuture,
                    builder: (context, snapshot) {
                      final d = snapshot.data;
                      final valueText = d != null
                          ? '${d.value}'
                          : meta.valueText;
                      final valueSub = d?.valueSub ?? meta.valueSub;
                      return Row(
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Text(
                            valueText,
                            style: const TextStyle(
                              fontSize: 38,
                              height: 1.0,
                              fontWeight: FontWeight.w900,
                              color: kInk,
                              letterSpacing: -0.5,
                            ),
                          ),
                          if (valueSub != null && valueSub.isNotEmpty) ...[
                            const SizedBox(width: 12),
                            Padding(
                              padding: const EdgeInsets.only(bottom: 3),
                              child: Text(
                                valueSub,
                                style: const TextStyle(
                                  fontSize: 12.5,
                                  fontWeight: FontWeight.w800,
                                  color: kGreen,
                                ),
                              ),
                            ),
                          ],
                        ],
                      );
                    },
                  ),
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 6, 20, 0),
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: Text(
                    meta.description,
                    style: const TextStyle(
                      fontSize: 11.5,
                      color: kMuted,
                      fontWeight: FontWeight.w500,
                      height: 1.35,
                    ),
                  ),
                ),
              ),
              const Divider(
                height: 18,
                thickness: 1.2,
                indent: 20,
                endIndent: 20,
              ),
              // ── Detail ────────────────────────────────────────────────
              Flexible(
                child: SingleChildScrollView(
                  padding: const EdgeInsets.fromLTRB(20, 0, 20, 4),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'DETAIL',
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.w900,
                          color: kMuted,
                          letterSpacing: 1.4,
                        ),
                      ),
                      const SizedBox(height: 6),
                      FutureBuilder<_KpiDetail>(
                        future: _detailFuture,
                        builder: (context, snapshot) {
                          if (snapshot.connectionState !=
                              ConnectionState.done) {
                            return const Padding(
                              padding: EdgeInsets.symmetric(vertical: 14),
                              child: Row(
                                children: [
                                  SizedBox(
                                    width: 18,
                                    height: 18,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                      color: kGreen,
                                    ),
                                  ),
                                  SizedBox(width: 10),
                                  Text(
                                    'Memuat detail…',
                                    style: TextStyle(
                                      fontSize: 12,
                                      color: kMuted,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                ],
                              ),
                            );
                          }
                          final rows =
                              snapshot.data?.rows ?? const <_DetailRow>[];
                          if (rows.isEmpty) {
                            return const Padding(
                              padding: EdgeInsets.symmetric(vertical: 10),
                              child: Text(
                                'Belum ada detail tambahan untuk kartu ini.',
                                style: TextStyle(
                                  fontSize: 12,
                                  color: kMuted,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            );
                          }
                          return Column(
                            children: [
                              for (final row in rows)
                                Padding(
                                  padding: const EdgeInsets.symmetric(
                                    vertical: 4,
                                  ),
                                  child: Row(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Expanded(
                                        flex: 3,
                                        child: Text(
                                          row.label,
                                          style: const TextStyle(
                                            fontSize: 12,
                                            color: kInk,
                                            fontWeight: FontWeight.w600,
                                            height: 1.3,
                                          ),
                                        ),
                                      ),
                                      const SizedBox(width: 12),
                                      Expanded(
                                        flex: 2,
                                        child: Text(
                                          row.value,
                                          textAlign: TextAlign.end,
                                          style: const TextStyle(
                                            fontSize: 12,
                                            color: kDeep,
                                            fontWeight: FontWeight.w800,
                                            height: 1.3,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                            ],
                          );
                        },
                      ),
                    ],
                  ),
                ),
              ),
              const Divider(
                height: 14,
                thickness: 1.2,
                indent: 20,
                endIndent: 20,
              ),
              // ── Footer: rujukan ke Menu Utama ─────────────────────────
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 0, 20, 16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Text(
                      'Butuh informasi lebih lanjut? Buka menunya di Menu Utama:',
                      style: TextStyle(
                        fontSize: 10.5,
                        color: kMuted,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        TextButton(
                          onPressed: () => Navigator.of(context).pop(),
                          child: const Text(
                            'Tutup',
                            style: TextStyle(
                              color: kMuted,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: FilledButton.icon(
                            onPressed: () => widget.onOpenMenu(meta.target),
                            icon: const Icon(
                              Icons.open_in_new_rounded,
                              size: 17,
                            ),
                            label: Text(
                              'Buka ${meta.target}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontWeight: FontWeight.w800,
                                fontSize: 13,
                              ),
                            ),
                          ),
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
    );
  }
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle({required this.label});
  final String label;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 28,
          height: 3,
          decoration: BoxDecoration(
            color: kGold,
            borderRadius: BorderRadius.circular(3),
          ),
        ),
        const SizedBox(width: 8),
        Text(
          label.toUpperCase(),
          style: const TextStyle(
            fontWeight: FontWeight.w900,
            fontSize: 11.5,
            color: kMuted,
            letterSpacing: 1.4,
          ),
        ),
      ],
    );
  }
}

class _AppGrid extends StatelessWidget {
  const _AppGrid({required this.apps, required this.onOpen});
  final List<_AppAction> apps;
  final void Function(String label) onOpen;

  @override
  Widget build(BuildContext context) {
    if (apps.isEmpty) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 14),
        child: Text(
          'Tidak ada aplikasi cocok dengan pencarian Anda.',
          textAlign: TextAlign.center,
          style: TextStyle(color: kMuted, fontWeight: FontWeight.w600),
        ),
      );
    }
    return LayoutBuilder(
      builder: (context, constraints) {
        final w = constraints.maxWidth;
        final cross = w < 420 ? 3 : (w < 900 ? 5 : (w < 1400 ? 6 : 8));
        return GridView.count(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          crossAxisCount: cross,
          crossAxisSpacing: 10,
          mainAxisSpacing: 10,
          childAspectRatio: 1.12,
          children: [
            for (final a in apps)
              Material(
                color: Colors.transparent,
                child: InkWell(
                  onTap: () => onOpen(a.label),
                  borderRadius: BorderRadius.circular(16),
                  child: Container(
                    padding: const EdgeInsets.fromLTRB(4, 10, 4, 8),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: kInk, width: 1.6),
                      boxShadow: const [
                        BoxShadow(
                          offset: Offset(2, 2),
                          color: Color(0x1A000000),
                        ),
                      ],
                    ),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Container(
                          width: 38,
                          height: 38,
                          alignment: Alignment.center,
                          decoration: a.logo == null
                              ? BoxDecoration(
                                  color: kCream,
                                  borderRadius: BorderRadius.circular(11),
                                  border: Border.all(color: kInk, width: 1.3),
                                )
                              : null,
                          child: a.logo == null
                              ? Icon(a.icon, size: 20, color: kInk)
                              : SvgPicture.asset(
                                  a.logo!,
                                  width: 38,
                                  height: 38,
                                  fit: BoxFit.contain,
                                ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          a.label,
                          textAlign: TextAlign.center,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 9.5,
                            fontWeight: FontWeight.w800,
                            color: kInk,
                            height: 1.15,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

class _QuickAccess extends StatelessWidget {
  const _QuickAccess({required this.onOpen, required this.actions});
  final void Function(String) onOpen;
  final List<_AppAction> actions;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final cross = constraints.maxWidth < 560 ? 1 : 2;
        return GridView.builder(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          itemCount: actions.length,
          gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: cross,
            mainAxisSpacing: 12,
            crossAxisSpacing: 12,
            childAspectRatio: cross == 1 ? 3.2 : 4.2,
          ),
          itemBuilder: (context, i) {
            final a = actions[i];
            return Material(
              color: Colors.transparent,
              child: InkWell(
                onTap: () => onOpen(a.label),
                borderRadius: BorderRadius.circular(16),
                child: Container(
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: kInk, width: 1.8),
                    boxShadow: const [
                      BoxShadow(offset: Offset(3, 3), color: Color(0x1F000000)),
                    ],
                  ),
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  child: Row(
                    children: [
                      Container(
                        width: 46,
                        height: 46,
                        alignment: Alignment.center,
                        decoration: a.logo == null
                            ? BoxDecoration(
                                color: kInk,
                                borderRadius: BorderRadius.circular(12),
                              )
                            : null,
                        child: a.logo == null
                            ? Icon(a.icon, color: kGold, size: 22)
                            : SvgPicture.asset(
                                a.logo!,
                                width: 46,
                                height: 46,
                                fit: BoxFit.contain,
                              ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              a.label,
                              style: const TextStyle(
                                fontWeight: FontWeight.w800,
                                fontSize: 12.5,
                                color: kInk,
                              ),
                            ),
                            Text(
                              a.subtitle,
                              style: const TextStyle(
                                fontSize: 10,
                                color: kMuted,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const Icon(Icons.chevron_right_rounded, color: kMuted),
                    ],
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }
}

class _Footer extends StatelessWidget {
  const _Footer();

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const SizedBox(height: 8),
        Row(
          children: const [
            Expanded(child: Divider(thickness: 1.4, color: Color(0xFFE4E8DE))),
            SizedBox(width: 10),
            Text(
              'Namlah Sarang Semut · Home View · PT Lokal Karya Bakti · Odoo 20 Community',
              style: TextStyle(
                fontSize: 10.5,
                color: kMuted,
                fontWeight: FontWeight.w600,
              ),
            ),
            SizedBox(width: 10),
            Expanded(child: Divider(thickness: 1.4, color: Color(0xFFE4E8DE))),
          ],
        ),
      ],
    );
  }
}

/// Lonceng notifikasi beranda dengan badge angka.
class _NotifBell extends StatelessWidget {
  const _NotifBell({required this.count, required this.onTap});
  final int count;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Stack(
      clipBehavior: Clip.none,
      children: [
        HeroIconButton(
          icon: Icons.notifications_rounded,
          onTap: onTap,
          tooltip: 'Notifikasi',
        ),
        if (count > 0)
          Positioned(
            right: 0,
            top: 0,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
              decoration: BoxDecoration(
                color: const Color(0xFFFF5340),
                borderRadius: BorderRadius.circular(9),
                border: Border.all(color: Colors.white, width: 1.4),
              ),
              child: Text(
                count > 99 ? '99+' : '$count',
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 8.5,
                  fontWeight: FontWeight.w900,
                  height: 1.0,
                ),
              ),
            ),
          ),
      ],
    );
  }
}

class _AppAction {
  const _AppAction(
    this.label,
    this.icon,
    this.subtitle,
    this.category, {
    this.roles = const {},
    this.instituteOnly = false,
    this.logo,
  });
  final String label;
  final IconData icon;
  final String subtitle;

  /// Logo SVG kustom di `assets/icon/menu/`; null = pakai [icon] Material.
  final String? logo;

  /// Kategori untuk filter & pengelompokan di panel pencarian.
  final String category;

  /// Kode role yang boleh melihat aplikasi ini; kosong = semua semut.
  /// Ratu/admin selalu melihat aplikasi non-instituteOnly.
  final Set<String> roles;

  /// Hanya `role == 'admin'` (Administrator Institute), bukan Ratu koloni.
  final bool instituteOnly;
}
