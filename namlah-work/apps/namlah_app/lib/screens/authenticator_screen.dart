import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';

/// Authenticator — kelola 2FA (TOTP ala Google Authenticator) untuk akun
/// **Ratu/Admin** sendiri. Pendaftaran & pengelolaan saja; alur login tidak
/// berubah. Pembatasan role ditegakkan server-side (`/api/admin/authenticator/*`).
class AuthenticatorScreen extends StatefulWidget {
  const AuthenticatorScreen({super.key});

  @override
  State<AuthenticatorScreen> createState() => _AuthenticatorScreenState();
}

class _AuthenticatorScreenState extends State<AuthenticatorScreen> {
  final _banner = BannerCollapseController();
  final _code = TextEditingController();
  final _disableCode = TextEditingController();

  bool _loading = true;
  bool _busy = false;
  bool _enabled = false;
  String _login = '';
  String? _loadError;

  // Kode TOTP live (server-side) — /app berfungsi sebagai authenticator
  Timer? _ticker;
  String _liveCode = '';
  int _secondsLeft = 0;
  int _period = 30;
  bool _liveCodeError = false;

  // Hasil setup yang menunggu verifikasi
  String? _secret;
  String? _otpauthUrl;
  String? _qrPngBase64;
  bool _showExternal = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _banner.dispose();
    _ticker?.cancel();
    _code.dispose();
    _disableCode.dispose();
    super.dispose();
  }

  Future<void> _refreshCode() async {
    if (!mounted) return;
    final res = await context.read<ApiClient>().fetchAuthenticatorCode();
    if (!mounted) return;
    setState(() {
      if (res.ok) {
        _liveCode = res.code;
        _period = res.period;
        _secondsLeft = res.secondsRemaining;
        _liveCodeError = false;
      } else {
        _liveCodeError = true;
      }
    });
  }

  void _startTicker() {
    _ticker?.cancel();
    _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted) return;
      if (_secondsLeft <= 1) {
        _refreshCode();
      } else {
        setState(() => _secondsLeft -= 1);
      }
    });
  }

  void _stopTicker() {
    _ticker?.cancel();
    _ticker = null;
    _liveCode = '';
    _secondsLeft = 0;
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _loadError = null;
    });
    try {
      final s = await context.read<ApiClient>().fetchAuthenticatorStatus();
      if (!mounted) return;
      setState(() {
        _loading = false;
        _enabled = s.enabled;
        _login = s.login;
      });
      if (s.enabled) {
        await _refreshCode();
        if (mounted) _startTicker();
      } else {
        _stopTicker();
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _loadError = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  Future<void> _activate() async {
    final sure = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Aktifkan Authenticator?'),
        content: const Text(
          'Mode standalone: kode TOTP dikelola sepenuhnya di dalam Namlah /app — tanpa aplikasi Google Authenticator atau sejenisnya.\n\n'
          'Konsekuensinya, siapa pun yang memegang sesi web admin Anda bisa melihat kode 2FA. Gunakan di perangkat pribadi.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(false), child: const Text('Batal')),
          FilledButton.icon(onPressed: () => Navigator.of(context).pop(true), icon: const Icon(Icons.verified_user_rounded), label: const Text('Aktifkan')),
        ],
      ),
    );
    if (sure != true || !mounted) return;
    setState(() => _busy = true);
    final res = await context.read<ApiClient>().activateAuthenticator();
    if (!mounted) return;
    setState(() => _busy = false);
    if (res.ok) {
      _snack('2FA aktif — kode tampil di halaman ini.');
      await _load();
    } else {
      _snack(res.error ?? 'Gagal mengaktifkan 2FA.');
    }
  }

  Future<void> _startSetup() async {
    setState(() => _busy = true);
    final res = await context.read<ApiClient>().setupAuthenticator();
    if (!mounted) return;
    setState(() {
      _busy = false;
      if (res.ok) {
        _secret = res.secret;
        _otpauthUrl = res.otpauthUrl;
        _qrPngBase64 = res.qrPngBase64;
        _code.clear();
      }
    });
    if (!res.ok && mounted) _snack(res.error ?? 'Gagal membuat setup authenticator.');
  }

  Future<void> _finishSetup() async {
    final code = _code.text.trim();
    if (code.length != 6 || int.tryParse(code) == null) {
      _snack('Kode harus 6 digit angka.');
      return;
    }
    setState(() => _busy = true);
    final res = await context.read<ApiClient>().enableAuthenticator(code);
    if (!mounted) return;
    setState(() => _busy = false);
    if (res.ok) {
      _snack('2FA aktif. Simpan perangkat authenticator Anda baik-baik.');
      setState(() {
        _secret = null;
        _otpauthUrl = null;
        _qrPngBase64 = null;
        _code.clear();
      });
      await _load();
    } else {
      _snack(res.error ?? 'Kode salah.');
    }
  }

  Future<void> _disable() async {
    final code = _disableCode.text.trim();
    if (code.length != 6 || int.tryParse(code) == null) {
      _snack('Kode harus 6 digit angka.');
      return;
    }
    final sure = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Nonaktifkan 2FA?'),
        content: const Text('Akun Anda tidak lagi dilindungi kode authenticator. Pastikan Anda memang ingin melakukannya.'),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(false), child: const Text('Batal')),
          FilledButton.tonalIcon(
            onPressed: () => Navigator.of(context).pop(true),
            icon: const Icon(Icons.gpp_bad_rounded),
            label: const Text('Nonaktifkan'),
          ),
        ],
      ),
    );
    if (sure != true || !mounted) return;
    setState(() => _busy = true);
    final res = await context.read<ApiClient>().disableAuthenticator(code);
    if (!mounted) return;
    setState(() => _busy = false);
    if (res.ok) {
      _disableCode.clear();
      _snack('2FA dinonaktifkan.');
      await _load();
    } else {
      _snack(res.error ?? 'Gagal menonaktifkan 2FA.');
    }
  }

  void _snack(String message) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  void _copy(String text, String label) {
    Clipboard.setData(ClipboardData(text: text));
    _snack('$label disalin.');
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Authenticator',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _refreshCode, tooltip: 'Muat ulang'),
            ],
          ),
          Expanded(
            child: Scaffold(
      backgroundColor: kCream,
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: kGreen))
          : _loadError != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(mainAxisSize: MainAxisSize.min, children: [
                      const Icon(Icons.lock_outline_rounded, size: 40, color: kMuted),
                      const SizedBox(height: 10),
                      Text(_loadError!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
                      const SizedBox(height: 12),
                      FilledButton.icon(onPressed: _load, icon: const Icon(Icons.refresh_rounded), label: const Text('Coba lagi')),
                    ]),
                  ),
                )
              : ListView(
                  padding: const EdgeInsets.fromLTRB(14, 14, 14, 32),
                  children: [
                    _StatusCard(enabled: _enabled, login: _login),
                    const SizedBox(height: 12),
                    if (_enabled) ...[
                      _LiveCodeCard(
                        code: _liveCode,
                        secondsLeft: _secondsLeft,
                        period: _period,
                        hasError: _liveCodeError,
                        onRefresh: _refreshCode,
                        onCopy: (c) => _copy(c, 'Kode'),
                      ),
                      const SizedBox(height: 12),
                      _DisableCard(code: _disableCode, busy: _busy, onDisable: _disable),
                    ] else if (_qrPngBase64 != null)
                      _SetupCard(
                        secret: _secret ?? '',
                        otpauthUrl: _otpauthUrl ?? '',
                        qrPngBase64: _qrPngBase64!,
                        code: _code,
                        busy: _busy,
                        onCopy: _copy,
                        onSubmit: _finishSetup,
                        onCancel: () => setState(() {
                          _secret = null;
                          _otpauthUrl = null;
                          _qrPngBase64 = null;
                          _code.clear();
                          _showExternal = false;
                        }),
                      )
                    else if (_showExternal)
                      _ExternalCard(
                        busy: _busy,
                        onBack: () => setState(() => _showExternal = false),
                        onSetup: _startSetup,
                      )
                    else
                      _ActivateCard(busy: _busy, onActivate: _activate, onShowExternal: () => setState(() => _showExternal = true)),
                    const SizedBox(height: 12),
                    const _HowItWorksCard(),
                  ],
                ),
            ),
          ),
        ],
      ),
    );
  }
}

class _StatusCard extends StatelessWidget {
  const _StatusCard({required this.enabled, required this.login});
  final bool enabled;
  final String login;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Container(
              width: 54,
              height: 54,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                color: enabled ? kGreen : const Color(0xFFFBF3D9),
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: kInk, width: 1.6),
              ),
              child: Icon(enabled ? Icons.verified_user_rounded : Icons.gpp_maybe_rounded, color: enabled ? Colors.white : const Color(0xFF8A5A00), size: 26),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(enabled ? '2FA Aktif' : '2FA Belum Aktif', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep)),
                  const SizedBox(height: 2),
                  Text(
                    enabled ? 'Akun ${login.isEmpty ? '' : '($login) '}dilindungi kode Authenticator — standalone, tanpa aplikasi eksternal.' : 'Khusus akun Ratu/Admin. Berdiri sendiri — tanpa Google Authenticator; kode 6 digit berganti tiap 30 detik.',
                    style: const TextStyle(fontSize: 11.5, color: kMuted),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _LiveCodeCard extends StatelessWidget {
  const _LiveCodeCard({
    required this.code,
    required this.secondsLeft,
    required this.period,
    required this.hasError,
    required this.onRefresh,
    required this.onCopy,
  });
  final String code;
  final int secondsLeft;
  final int period;
  final bool hasError;
  final VoidCallback onRefresh;
  final void Function(String code) onCopy;

  @override
  Widget build(BuildContext context) {
    final progress = period > 0 ? (secondsLeft / period).clamp(0.0, 1.0) : 0.0;
    final showing = code.length == 6 ? code : '••• •••';
    return Card(
      color: kDeep,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Row(
              children: [
                const Icon(Icons.key_rounded, size: 16, color: kGold),
                const SizedBox(width: 6),
                const Text('KODE AUTHENTICATOR', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, letterSpacing: 1.3, color: kGold)),
                const Spacer(),
                Text('${secondsLeft}s', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kCream)),
              ],
            ),
            const SizedBox(height: 10),
            SelectableText(
              showing.replaceAllMapped(RegExp(r'(\d{3})(\d{3})'), (m) => '${m[1]} ${m[2]}'),
              style: const TextStyle(fontFamily: 'monospace', fontSize: 40, fontWeight: FontWeight.w900, letterSpacing: 6, color: Colors.white),
            ),
            const SizedBox(height: 10),
            ClipRRect(
              borderRadius: BorderRadius.circular(99),
              child: LinearProgressIndicator(
                value: progress,
                minHeight: 5,
                backgroundColor: const Color(0x33FFFDF7),
                valueColor: AlwaysStoppedAnimation<Color>(secondsLeft <= 5 ? const Color(0xFFFF8A65) : kGold),
              ),
            ),
            const SizedBox(height: 10),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                if (hasError)
                  const Text('Gagal memuat kode — ', style: TextStyle(fontSize: 11, color: Color(0xFFFFB4A2)))
                else
                  const Text('Berlaku untuk login Odoo/web Anda', style: TextStyle(fontSize: 10.5, color: Color(0xCCFFFDF7))),
                TextButton.icon(
                  onPressed: code.length == 6 && !hasError ? () => onCopy(code) : onRefresh,
                  icon: Icon(hasError ? Icons.refresh_rounded : Icons.copy_rounded, size: 16, color: kGold),
                  label: Text(hasError ? 'Coba lagi' : 'Salin', style: const TextStyle(fontSize: 11, color: kGold, fontWeight: FontWeight.w800)),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _ActivateCard extends StatelessWidget {
  const _ActivateCard({required this.busy, required this.onActivate, required this.onShowExternal});
  final bool busy;
  final VoidCallback onActivate;
  final VoidCallback onShowExternal;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('Aktifkan Dua Langkah', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: kDeep)),
            const SizedBox(height: 4),
            const Text(
              'Mode standalone: kode TOTP dikelola sepenuhnya di dalam Namlah — tanpa Google Authenticator atau aplikasi lain. Sekali aktif, kode 6 digit langsung tampil di halaman ini.',
              style: TextStyle(fontSize: 11.5, color: kMuted, height: 1.45),
            ),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: busy ? null : onActivate,
              icon: busy
                  ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Icon(Icons.verified_user_rounded),
              label: Text(busy ? 'Mengaktifkan…' : 'Aktifkan Authenticator'),
            ),
            const SizedBox(height: 8),
            TextButton(
              onPressed: busy ? null : onShowExternal,
              child: const Text('Gunakan aplikasi authenticator eksternal (opsional)', style: TextStyle(fontSize: 11.5)),
            ),
          ],
        ),
      ),
    );
  }
}

class _ExternalCard extends StatelessWidget {
  const _ExternalCard({required this.busy, required this.onBack, required this.onSetup});
  final bool busy;
  final VoidCallback onBack;
  final VoidCallback onSetup;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('Aktivasi via Aplikasi Eksternal (Opsional)', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: kDeep)),
            const SizedBox(height: 4),
            const Text(
              'Lebih aman, tapi butuh Google Authenticator/Authy/Microsoft Authenticator di HP. Anda akan memindai QR, lalu memasukkan kode 6 digit dari aplikasi tersebut.',
              style: TextStyle(fontSize: 11.5, color: kMuted, height: 1.45),
            ),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: busy ? null : onSetup,
              icon: busy
                  ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Icon(Icons.qr_code_2_rounded),
              label: Text(busy ? 'Menyiapkan…' : 'Tampilkan QR'),
            ),
            const SizedBox(height: 8),
            TextButton(onPressed: busy ? null : onBack, child: const Text('Kembali')),
          ],
        ),
      ),
    );
  }
}

class _SetupCard extends StatelessWidget {
  const _SetupCard({
    required this.secret,
    required this.otpauthUrl,
    required this.qrPngBase64,
    required this.code,
    required this.busy,
    required this.onCopy,
    required this.onSubmit,
    required this.onCancel,
  });
  final String secret;
  final String otpauthUrl;
  final String qrPngBase64;
  final TextEditingController code;
  final bool busy;
  final void Function(String text, String label) onCopy;
  final VoidCallback onSubmit;
  final VoidCallback onCancel;

  @override
  Widget build(BuildContext context) {
    Uint8List? qrBytes;
    try {
      qrBytes = base64Decode(qrPngBase64);
    } catch (_) {
      qrBytes = null;
    }
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('Pindai QR Ini', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: kDeep)),
            const SizedBox(height: 4),
            const Text('1. Buka aplikasi authenticator → 2. "Tambah akun" / "Pindai QR" → 3. Arahkan kamera ke QR di bawah.', style: TextStyle(fontSize: 11.5, color: kMuted, height: 1.45)),
            const SizedBox(height: 12),
            if (qrBytes != null)
              Center(
                child: Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: kInk, width: 1.6)),
                  child: Image.memory(qrBytes, width: 180, height: 180, fit: BoxFit.contain),
                ),
              ),
            const SizedBox(height: 12),
            const Text('Tidak bisa pindai? Masukkan kunci ini manual:', style: TextStyle(fontSize: 11, color: kMuted)),
            const SizedBox(height: 6),
            Row(
              children: [
                Expanded(
                  child: SelectableText(
                    secret,
                    style: const TextStyle(fontFamily: 'monospace', fontSize: 13.5, fontWeight: FontWeight.w700, letterSpacing: 1.1, color: kInk),
                  ),
                ),
                IconButton(tooltip: 'Salin kunci', onPressed: () => onCopy(secret, 'Kunci'), icon: const Icon(Icons.copy_rounded, size: 20)),
              ],
            ),
            Row(
              children: [
                const Icon(Icons.link_rounded, size: 14, color: kMuted),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(otpauthUrl, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: kMuted)),
                ),
                IconButton(tooltip: 'Salin URL otpauth', onPressed: () => onCopy(otpauthUrl, 'URL otpauth'), icon: const Icon(Icons.copy_all_rounded, size: 18)),
              ],
            ),
            const SizedBox(height: 8),
            TextField(
              controller: code,
              keyboardType: TextInputType.number,
              maxLength: 6,
              autofocus: true,
              decoration: const InputDecoration(
                labelText: 'Kode 6 digit dari aplikasi',
                counterText: '',
                border: OutlineInputBorder(),
                prefixIcon: Icon(Icons.pin_rounded),
              ),
              onSubmitted: (_) => onSubmit(),
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(onPressed: busy ? null : onCancel, child: const Text('Batal')),
                ),
                const SizedBox(width: 10),
                Expanded(
                  flex: 2,
                  child: FilledButton.icon(
                    onPressed: busy ? null : onSubmit,
                    icon: busy
                        ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Icon(Icons.verified_rounded),
                    label: Text(busy ? 'Memeriksa…' : 'Verifikasi & Aktifkan'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _DisableCard extends StatelessWidget {
  const _DisableCard({required this.code, required this.busy, required this.onDisable});
  final TextEditingController code;
  final bool busy;
  final VoidCallback onDisable;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: const Color(0xFFFBE9E4),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('Nonaktifkan 2FA', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: Color(0xFFB3372A))),
            const SizedBox(height: 4),
            const Text('Masukkan kode 6 digit dari aplikasi authenticator untuk menonaktifkan perlindungan.', style: TextStyle(fontSize: 11.5, color: kMuted, height: 1.45)),
            const SizedBox(height: 12),
            TextField(
              controller: code,
              keyboardType: TextInputType.number,
              maxLength: 6,
              decoration: const InputDecoration(
                labelText: 'Kode 6 digit',
                counterText: '',
                border: OutlineInputBorder(),
                prefixIcon: Icon(Icons.pin_rounded),
              ),
              onSubmitted: (_) => onDisable(),
            ),
            const SizedBox(height: 12),
            FilledButton.tonalIcon(
              onPressed: busy ? null : onDisable,
              style: FilledButton.styleFrom(foregroundColor: const Color(0xFFB3372A)),
              icon: const Icon(Icons.gpp_bad_rounded),
              label: Text(busy ? 'Memproses…' : 'Nonaktifkan 2FA'),
            ),
          ],
        ),
      ),
    );
  }
}

class _HowItWorksCard extends StatelessWidget {
  const _HowItWorksCard();

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('CARA KERJA', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, letterSpacing: 1.3, color: kMuted)),
            const SizedBox(height: 8),
                    const Text('• Menu ini khusus akun dengan role Ratu atau Admin.', style: TextStyle(fontSize: 11.5, color: kInk, height: 1.6)),
            const Text('• Berdiri sendiri: tidak butuh Google Authenticator atau aplikasi pihak ketiga mana pun.', style: TextStyle(fontSize: 11.5, color: kInk, height: 1.6)),
            const Text('• Kunci rahasia tersimpan di server Odoo; kode di-generate server dan berganti setiap 30 detik, sekali pakai.', style: TextStyle(fontSize: 11.5, color: kInk, height: 1.6)),
            const Text('• Saat 2FA aktif, halaman ini menampilkan kode live — /app berperan sebagai authenticator itu sendiri.', style: TextStyle(fontSize: 11.5, color: kInk, height: 1.6)),
            const Text('• Konsekuensinya, sesi web admin = bisa melihat kode 2FA. Gunakan hanya di perangkat pribadi Anda.', style: TextStyle(fontSize: 11.5, color: kInk, height: 1.6)),
            const Text('• Aktivasi via aplikasi authenticator eksternal tetap tersedia (opsional, lebih aman).', style: TextStyle(fontSize: 11.5, color: kInk, height: 1.6)),
            const Text('• Kalau perangkat hilang, hubungi admin basis data untuk reset 2FA akun Anda.', style: TextStyle(fontSize: 11.5, color: kInk, height: 1.6)),
          ],
        ),
      ),
    );
  }
}
