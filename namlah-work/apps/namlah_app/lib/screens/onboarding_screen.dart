import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import 'home_shell.dart';
import 'status_permintaan_screen.dart';

/// Onboarding — Daftar akun awal → Lengkapi Data → Pilih Role → Status.
/// Mirror Figma `Auth · Daftar Akun Awal`, `Akun · Lengkapi Data`, `Onboarding · Pilih Role`, `Role · Status Menunggu Validasi`.

class DaftarScreen extends StatefulWidget {
  const DaftarScreen({super.key});

  @override
  State<DaftarScreen> createState() => _DaftarScreenState();
}

class _DaftarScreenState extends State<DaftarScreen> {
  final _formKey = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _banner = BannerCollapseController();
  bool _busy = false;
  String? _error;

  List<({String code, String name})> _kolonis = const [];
  String? _koloniCode;
  bool _loadingKolonis = true;

  @override
  void initState() {
    super.initState();
    _loadKolonis();
  }

  Future<void> _loadKolonis() async {
    final api = context.read<ApiClient>();
    final kolonis = await api.fetchJoinableKolonis();
    if (!mounted) return;
    // Default: mega koloni bila tersedia, jika tidak pakai yang pertama.
    final preferred = kolonis.any((k) => k.code == 'mega_lokalkaryabakti')
        ? 'mega_lokalkaryabakti'
        : (kolonis.isNotEmpty ? kolonis.first.code : null);
    setState(() {
      _kolonis = kolonis;
      _koloniCode = preferred;
      _loadingKolonis = false;
    });
  }

  @override
  void dispose() {
    _banner.dispose();
    _name.dispose();
    _phone.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final result = await api.registerSemut(
      displayName: _name.text.trim(),
      phone: _phone.text.trim(),
      password: _password.text,
      koloniCode: _koloniCode ?? 'koloni_kaliwates',
    );
    if (!mounted) return;
    if (!result.ok) {
      setState(() {
        _error = result.error ?? 'Registrasi gagal.';
        _busy = false;
      });
      return;
    }
    final loginError = await api.login(
      result.portalLogin ?? result.semutId ?? '',
      _password.text,
    );
    if (!mounted) return;
    if (loginError != null) {
      setState(() {
        _error =
            'Akun dibuat (${result.semutId ?? ''}) tapi login awal gagal: $loginError — coba login di layar berikutnya.';
        _busy = false;
      });
      return;
    }
    await Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => const LengkapiScreen()),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: ColoredBox(
          color: kCream,
          child: Column(
            children: [
              AppHeroBanner(
                controller: _banner,
                pageTitle: 'Daftar',
                onBack: () => Navigator.of(context).maybePop(),
              ),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(16, 18, 16, 24),
                  children: [
                    const Text(
                      'Daftar',
                      style: TextStyle(
                        fontSize: 26,
                        fontWeight: FontWeight.w900,
                        color: kDeep,
                      ),
                    ),
                    const Text(
                      'Cukup satu kontak dan PIN untuk mulai menjelajah Namlah.',
                      style: TextStyle(fontSize: 12, color: kMuted),
                    ),
                    const SizedBox(height: 16),
                    const Text(
                      'Kontak Anda',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                        color: kMuted,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: const Color(0xFFFFF8EB),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: const Color(0xFFF0E4C8)),
                      ),
                      child: const Row(
                        children: [
                          Icon(Icons.chat_rounded, size: 16, color: kDeep),
                          SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'PIN dikirim lewat Telegram setelah pendaftaran. Nomor dipakai sebagai login Anda.',
                              style: TextStyle(
                                fontSize: 11,
                                color: kMuted,
                                height: 1.35,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 14),
                    Form(
                      key: _formKey,
                      child: Column(
                        children: [
                          TextFormField(
                            controller: _name,
                            decoration: const InputDecoration(
                              labelText: 'Nama lengkap',
                              prefixIcon: Icon(Icons.person_outline_rounded),
                            ),
                            validator: (v) => (v == null || v.trim().length < 2)
                                ? 'Isi nama lengkap.'
                                : null,
                          ),
                          const SizedBox(height: 12),
                          TextFormField(
                            controller: _phone,
                            keyboardType: TextInputType.phone,
                            decoration: const InputDecoration(
                              labelText: 'Nomor WhatsApp / HP',
                              prefixIcon: Icon(Icons.phone_outlined),
                            ),
                            validator: (v) {
                              final digits = (v ?? '').replaceAll(
                                RegExp(r'\D'),
                                '',
                              );
                              return digits.length < 8
                                  ? 'Nomor tidak valid (minimal 8 digit).'
                                  : null;
                            },
                          ),
                          const SizedBox(height: 12),
                          _loadingKolonis
                              ? InputDecorator(
                                  decoration: const InputDecoration(
                                    labelText: 'Koloni',
                                    prefixIcon: Icon(
                                      Icons.groups_outlined,
                                      color: kGreen,
                                    ),
                                    hintText: 'Memuat daftar koloni…',
                                  ),
                                  child: const SizedBox(height: 24),
                                )
                              : DropdownButtonFormField<String>(
                                  initialValue: _koloniCode,
                                  isExpanded: true,
                                  items: [
                                    for (final koloni in _kolonis)
                                      DropdownMenuItem<String>(
                                        value: koloni.code,
                                        child: Text(
                                          koloni.name,
                                          overflow: TextOverflow.ellipsis,
                                          style: const TextStyle(
                                            fontSize: 12.5,
                                          ),
                                        ),
                                      ),
                                  ],
                                  onChanged: (value) =>
                                      setState(() => _koloniCode = value),
                                  decoration: const InputDecoration(
                                    labelText: 'Koloni',
                                    prefixIcon: Icon(
                                      Icons.groups_outlined,
                                      color: kGreen,
                                    ),
                                  ),
                                  validator: (value) =>
                                      value == null ? 'Pilih koloni.' : null,
                                ),
                          const SizedBox(height: 12),
                          TextFormField(
                            controller: _password,
                            obscureText: true,
                            decoration: const InputDecoration(
                              labelText: 'Password akun (minimal 8 karakter)',
                              prefixIcon: Icon(Icons.lock_outline_rounded),
                            ),
                            validator: (v) => ((v ?? '').length < 8)
                                ? 'Password minimal 8 karakter.'
                                : null,
                          ),
                        ],
                      ),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 12),
                      Text(
                        _error!,
                        style: const TextStyle(
                          color: Color(0xFFB3372A),
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                    const SizedBox(height: 18),
                    FilledButton.icon(
                      onPressed: _busy ? null : _submit,
                      style: FilledButton.styleFrom(
                        backgroundColor: kGold,
                        foregroundColor: kInk,
                        side: const BorderSide(color: kInk, width: 1.8),
                        minimumSize: const Size.fromHeight(50),
                      ),
                      icon: _busy
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2.2,
                                color: kInk,
                              ),
                            )
                          : const Icon(Icons.send_rounded),
                      label: Text(
                        _busy ? 'Mendaftar…' : 'Daftar →',
                        style: const TextStyle(
                          fontWeight: FontWeight.w900,
                          color: kInk,
                        ),
                      ),
                    ),
                    const SizedBox(height: 14),
                    Center(
                      child: TextButton(
                        onPressed: () => Navigator.of(context).pop(),
                        child: const Text(
                          'Sudah punya akun? Masuk',
                          style: TextStyle(fontWeight: FontWeight.w800),
                        ),
                      ),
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

class LengkapiScreen extends StatefulWidget {
  const LengkapiScreen({super.key});

  @override
  State<LengkapiScreen> createState() => _LengkapiScreenState();
}

class _LengkapiScreenState extends State<LengkapiScreen> {
  final _phone = TextEditingController();
  final _address = TextEditingController();
  final _email = TextEditingController();
  final _banner = BannerCollapseController();
  bool _busy = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _phone.text = context.read<ApiClient>().identity?.login ?? '';
  }

  @override
  void dispose() {
    _banner.dispose();
    _phone.dispose();
    _address.dispose();
    _email.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final phone = _phone.text.trim().replaceAll(RegExp(r'[^0-9+]'), '');
    if (phone.length < 8) {
      setState(() => _error = 'Nomor HP minimal 8 digit.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    // Alamat/email belum punya kolom di server — simpan lokal agar tidak hilang.
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('profile_address', _address.text.trim());
    await prefs.setString('profile_email', _email.text.trim());
    final result = await api.updateProfile(phone: phone);
    if (!mounted) return;
    if (result.ok) {
      await Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const PilihRoleScreen()),
      );
    } else {
      setState(() {
        _busy = false;
        _error = result.error ?? 'Gagal menyimpan profil — coba lagi.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: ColoredBox(
          color: kCream,
          child: Column(
            children: [
              AppHeroBanner(
                controller: _banner,
                pageTitle: 'Lengkapi Data',
                onBack: () => Navigator.of(context).maybePop(),
              ),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(16, 18, 16, 24),
                  children: [
                    const Text(
                      'Lengkapi data untuk terhubung dengan koloni.',
                      style: TextStyle(fontSize: 13, color: kMuted),
                    ),
                    const SizedBox(height: 14),
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: const Color(0xFFFFF7E8),
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: const Color(0xFFF0D9A8)),
                      ),
                      child: const Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Komunitas terkunci sampai profil lengkap',
                            style: TextStyle(
                              fontWeight: FontWeight.w900,
                              color: kDeep,
                            ),
                          ),
                          SizedBox(height: 6),
                          Wrap(
                            spacing: 6,
                            children: [
                              Chip(label: Text('Beranda')),
                              Chip(label: Text('Diskusi')),
                              Chip(label: Text('Pesan')),
                            ],
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 16),
                    TextField(
                      controller: _phone,
                      keyboardType: TextInputType.phone,
                      decoration: const InputDecoration(
                        labelText: 'Nomor telepon',
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _address,
                      decoration: const InputDecoration(
                        labelText: 'Alamat (tersimpan di perangkat)',
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _email,
                      keyboardType: TextInputType.emailAddress,
                      decoration: const InputDecoration(
                        labelText: 'Email (opsional, tersimpan di perangkat)',
                      ),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 10),
                      Text(
                        _error!,
                        style: const TextStyle(
                          color: Color(0xFFB3372A),
                          fontWeight: FontWeight.w700,
                          fontSize: 12,
                        ),
                      ),
                    ],
                    const SizedBox(height: 20),
                    FilledButton.icon(
                      onPressed: _busy ? null : _submit,
                      icon: _busy
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2.2,
                                color: Colors.white,
                              ),
                            )
                          : const Icon(Icons.arrow_forward_rounded),
                      label: Text(_busy ? 'Menyimpan…' : 'Simpan & lanjut →'),
                      style: FilledButton.styleFrom(
                        backgroundColor: kGold,
                        foregroundColor: kInk,
                        side: const BorderSide(color: kInk, width: 1.8),
                        minimumSize: const Size.fromHeight(50),
                      ),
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

class PilihRoleScreen extends StatefulWidget {
  const PilihRoleScreen({super.key});

  @override
  State<PilihRoleScreen> createState() => _PilihRoleScreenState();
}

class _PilihRoleScreenState extends State<PilihRoleScreen> {
  final _banner = BannerCollapseController();
  bool _busy = false;

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  static const _roles = [
    ('member', 'Member', '👤', 'Belanja & ikut komunitas'),
    ('umkm', 'UMKM', '🏪', 'Toko + pengajuan produk'),
    ('kasir', 'Kasir', '🧾', 'Jualan di toko koloni'),
    ('surveyor', 'Surveyor', '🧭', 'Survey lokasi & harga'),
    ('kurir', 'Kurir', '🚚', 'Pengantaran paket koloni'),
    ('angkutan', 'Angkutan', '🚌', 'Layanan angkutan Jember'),
    ('ojek', 'Ojek', '🏍️', 'Ojek pangkalan & online'),
    ('becak', 'Becak', '🛺', 'Becak keliling Jember'),
    ('taxi', 'Taxi', '🚕', 'Taxi konvensional & online'),
    ('angkot', 'Angkot', '🚐', 'Angkot kota Jember'),
    ('buskota', 'Bus Kota', '🚌', 'DAMRI & bus kota'),
    ('kereta', 'Kereta', '🚆', 'Kereta api & penumpang'),
    ('shuttle', 'Shuttle', '🚙', 'Shuttle travel & bandara'),
    ('antarkota', 'Bus Antar Kota', '🚍', 'Bus AKAP/AKDP Terminal Tawangalun'),
    ('admin', 'Ratu Semut', '👑', 'Kendali koloni & validasi'),
    ('koperasi', 'Koperasi', '🤝', 'Advisory & pengawasan'),
  ];

  Future<void> _pick(BuildContext context, String code) async {
    if (_busy) return;
    setState(() => _busy = true);
    final api = context.read<ApiClient>();
    // 'member' adalah default tanpa pengajuan role — tidak perlu panggil API.
    if (code == 'member') {
      await Navigator.of(
        context,
      ).pushReplacement(MaterialPageRoute(builder: (_) => const HomeShell()));
      return;
    }
    final identity = api.identity;
    if (identity?.semutId == null || identity?.koloniCode == null) {
      if (mounted) setState(() => _busy = false);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Sesi belum siap — coba lagi setelah terhubung.'),
        ),
      );
      return;
    }
    final result = await api.applyRole(
      semutId: identity!.semutId!,
      roleCode: code,
      koloniCode: identity.koloniCode!,
    );
    if (!context.mounted) return;
    if (!result.ok) {
      setState(() => _busy = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(result.error ?? 'Gagal mengajukan role — coba lagi.'),
        ),
      );
      return;
    }
    await Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => StatusPermintaanScreen(roleCode: code)),
    );
  }

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    return Scaffold(
      backgroundColor: kCream,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: ColoredBox(
          color: kCream,
          child: Column(
            children: [
              AppHeroBanner(
                controller: _banner,
                pageTitle: 'Pilih Role',
                onBack: () => Navigator.of(context).maybePop(),
              ),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(16, 18, 16, 24),
                  children: [
          const Text(
            'Pilih Role Anda',
            style: TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.w900,
              color: kDeep,
            ),
          ),
          Text(
            'Semut ID ${api.identity?.semutId ?? '…'} · ${api.identity?.koloniCode ?? 'Koloni'}',
            style: const TextStyle(fontSize: 11, color: kMuted),
          ),
          const SizedBox(height: 16),
          GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 2,
              childAspectRatio: 1.5,
              mainAxisSpacing: 10,
              crossAxisSpacing: 10,
            ),
            itemCount: _roles.length,
            itemBuilder: (context, index) {
              final role = _roles[index];
              return InkWell(
                onTap: _busy ? null : () => _pick(context, role.$1),
                borderRadius: BorderRadius.circular(14),
                child: Opacity(
                  opacity: _busy ? 0.55 : 1,
                  child: Card(
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text(role.$3, style: const TextStyle(fontSize: 24)),
                          const SizedBox(height: 4),
                          Text(
                            role.$2,
                            style: const TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w900,
                              color: kDeep,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            role.$4,
                            textAlign: TextAlign.center,
                            style: const TextStyle(fontSize: 9, color: kMuted),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              );
            },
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
