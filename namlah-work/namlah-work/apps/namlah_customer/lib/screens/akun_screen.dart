import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../saved_accounts.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart' show roleLabel;
import '../widgets/member_card.dart';
import 'chat_cs_screen.dart';
import 'change_password_screen.dart';
import 'login_screen.dart';
import 'pilih_koloni_screen.dart';
import 'pin_screen.dart';

/// Rapikan kode koloni menjadi label yang enak dibaca.
String prettyKoloni(String? code) {
  if (code == null || code.trim().isEmpty) return 'Mega Koloni';
  final trimmed = code.trim();
  if (trimmed == 'mega_lokalkaryabakti') return 'Mega Koloni';
  final stripped = trimmed
      .replaceFirst(RegExp(r'^koloni_kota_'), '')
      .replaceFirst(RegExp(r'^koloni_'), '')
      .replaceAll('_', ' ')
      .replaceAll('-', ' ')
      .trim();
  final words = stripped.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).map((w) => '${w[0].toUpperCase()}${w.substring(1)}').join(' ');
  return words.isEmpty ? 'Mega Koloni' : 'Koloni $words';
}

/// Label koloni yang sedang dipakai belanja (dari activeCity).
String activeCityLabel(ApiClient api) => api.activeCity?.label ?? 'LokalMart Jember';

Widget _badge(IconData icon, String label, Color color) => Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
      decoration: BoxDecoration(
        color: kSurface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 13, color: color),
          const SizedBox(width: 6),
          Text(label, style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w700, color: color)),
        ],
      ),
    );

class AkunScreen extends StatelessWidget {
  const AkunScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final identity = api.identity;
    final semutId = identity?.semutId ?? identity?.login ?? 'LOKALMART';

    return ListView(
      padding: const EdgeInsets.fromLTRB(14, 12, 14, 30),
      children: [
        MemberCardSection(
          name: identity?.name ?? identity?.login ?? 'Mitra LokalMart',
          semutId: semutId,
          koloniLabel: prettyKoloni(identity?.koloniCode),
          roleLabel: roleLabel(identity?.roleCode, fallback: 'Member'),
          namaSapaan: identity?.namaSapaan,
        ),
        const SizedBox(height: 14),
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(color: kCard, borderRadius: BorderRadius.circular(20), border: Border.all(color: kLine)),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Expanded(child: Text('LISENSI & LENCANA INSTITUTE', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 1, color: kMuted))),
                  Text('Namlah Institute', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: kGold.withValues(alpha: 0.85))),
                ],
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  _badge(Icons.verified_user_outlined, roleLabel(identity?.roleCode, fallback: 'Anggota Konsumen'), kInk),
                  _badge(Icons.commit_rounded, 'Kurasi Warga Lvl. 1', kEmerald),
                  _badge(Icons.bolt_rounded, 'Pelopor 0% Tengkulak', kGold),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        const Text('PENGATURAN & BANTUAN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 8),
        Card(
          child: Column(
            children: [
              ListTile(
                leading: const Icon(Icons.swap_horiz_rounded, color: kGold),
                title: const Text('Pindah Koloni', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
                subtitle: Text('Belanja sekarang di: ${activeCityLabel(api)}', style: const TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.chevron_right_rounded, color: kFaint),
                onTap: () => showKoloniPicker(context),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: const Icon(Icons.record_voice_over_outlined, color: kMuted),
                title: const Text('Nama Sapaan', style: TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                subtitle: Text(
                  (identity?.namaSapaan?.trim().isNotEmpty ?? false)
                      ? 'Dipanggil "${identity!.namaSapaan!.trim()}" — ketuk untuk mengubah.'
                      : 'Belum diatur — kartu menampilkan nama asli. Ketuk untuk mengatur.',
                  style: const TextStyle(color: kMuted, fontSize: 12),
                ),
                trailing: const Icon(Icons.edit_outlined, color: kFaint),
                onTap: () => _editNamaSapaan(context),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: const Icon(Icons.support_agent_rounded, color: kGold),
                title: const Text('Chat CS (Ratu Koloni)', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
                subtitle: const Text('Tanya Ratu-ratu terdaftar di PT LokalKaryaBakti (Mega Koloni).', style: TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.chevron_right_rounded, color: kFaint),
                onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ChatCsScreen())),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: const Icon(Icons.pin_outlined, color: kMuted),
                title: const Text('PIN 6-digit', style: TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                subtitle: const Text('Buat/ubah PIN untuk masuk tanpa mengetik password.', style: TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.chevron_right_rounded, color: kFaint),
                onTap: () => _openPin(context),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: const Icon(Icons.lock_outline_rounded, color: kMuted),
                title: const Text('Ganti Password', style: TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                subtitle: const Text('Perbarui password akun Anda.', style: TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.chevron_right_rounded, color: kFaint),
                onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ChangePasswordScreen())),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: const Icon(Icons.bookmark_remove_outlined, color: kMuted),
                title: const Text('Hapus login tersimpan', style: TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                subtitle: const Text('Hapus semua akun yang tersimpan di perangkat ini.', style: TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.chevron_right_rounded, color: kFaint),
                onTap: () => _confirmClearSavedAccounts(context),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: const Icon(Icons.support_agent_rounded, color: kMuted),
                title: const Text('Pusat Bantuan LokalMart', style: TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                subtitle: const Text('Ada kendala pesanan? Hubungi layanan pelanggan.', style: TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.chevron_right_rounded, color: kFaint),
                onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ChatCsScreen())),
              ),
              const Divider(height: 1, indent: 56),
              const _InfoRow(
                icon: Icons.storefront_outlined,
                title: 'Toko Partner LokalMart',
                subtitle: 'Produk resmi PT LokalKaryaBakti',
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: Icon(identity?.verified == true ? Icons.verified_rounded : Icons.gpp_maybe_outlined, color: identity?.verified == true ? Colors.white : kMuted),
                title: Text(identity?.verified == true ? 'Sesi terverifikasi' : 'Sesi tidak terverifikasi', style: const TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                subtitle: Text(identity?.verified == true ? 'Akun Anda terhubung. Ketuk untuk periksa ulang.' : 'Sistem verifikasi tidak terjangkau — ketuk untuk coba lagi.', style: const TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.refresh_rounded, color: kFaint, size: 18),
                onTap: () => _recheckSession(context),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        Card(
          child: ListTile(
            leading: const Icon(Icons.logout_rounded, color: Color(0xFFFFB4A6)),
            title: const Text('Keluar', style: TextStyle(color: Color(0xFFFFB4A6), fontWeight: FontWeight.w800)),
            subtitle: const Text('Sesi perangkat ini akan ditutup.', style: TextStyle(color: kMuted, fontSize: 12)),
            onTap: () => _confirmLogout(context),
          ),
        ),
        const SizedBox(height: 16),
        const Text('LokalMart v0.1.0 · PT LokalKaryaBakti', textAlign: TextAlign.center, style: TextStyle(fontSize: 10.5, color: kFaint)),
      ],
    );
  }

  static Future<void> _editNamaSapaan(BuildContext context) async {
    final api = context.read<ApiClient>();
    final current = api.identity?.namaSapaan ?? '';
    final controller = TextEditingController(text: current);
    final result = await showDialog<String?>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Nama Sapaan', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text('Nama panggilan yang tampil di kartu member Anda (mis. "Kak Bram"). Kosongkan untuk memakai nama asli.', style: TextStyle(color: kMuted, fontSize: 12)),
            const SizedBox(height: 14),
            TextField(
              controller: controller,
              autofocus: true,
              maxLength: 40,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(labelText: 'Nama sapaan', hintText: 'contoh: Kak Bram', counterText: ''),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Batal', style: TextStyle(color: kMuted))),
          if (current.trim().isNotEmpty)
            TextButton(onPressed: () => Navigator.pop(ctx, ''), child: const Text('Hapus', style: TextStyle(color: Color(0xFFFFB4A6)))),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, controller.text.trim()),
            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg),
            child: const Text('Simpan'),
          ),
        ],
      ),
    );
    if (result == null) return;
    final error = await api.setNamaSapaan(result);
    if (!context.mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(error ?? (result.isEmpty ? 'Nama sapaan dihapus. Kartu memakai nama asli.' : 'Nama sapaan disimpan.'))),
    );
  }

  static Future<void> _recheckSession(BuildContext context) async {
    final api = context.read<ApiClient>();
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Memeriksa sesi…'), duration: Duration(seconds: 2)));
    await api.checkSession();
    if (!context.mounted) return;
    final ok = api.identity?.verified == true;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(ok ? 'Sesi terverifikasi ✓' : 'Masih tidak terverifikasi — coba lagi nanti atau hubungi CS.')));
  }

  static Future<void> _openPin(BuildContext context) async {
    final saved = await Navigator.of(context).push<bool>(MaterialPageRoute(builder: (_) => const PinScreen()));
    if (saved == true && context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('PIN berhasil disimpan.')));
    }
  }

  static Future<void> _confirmClearSavedAccounts(BuildContext context) async {
    const service = SavedAccountsService();
    final count = (await service.load()).length;
    if (!context.mounted) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Hapus login tersimpan?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: Text(count == 0 ? 'Tidak ada akun tersimpan di perangkat ini.' : '$count akun tersimpan akan dihapus dari perangkat ini. Anda tetap harus login manual.', style: const TextStyle(color: kMuted)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal', style: TextStyle(color: kMuted))),
          FilledButton(
            onPressed: count == 0 ? null : () => Navigator.pop(ctx, true),
            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg),
            child: const Text('Hapus'),
          ),
        ],
      ),
    );
    if (confirmed != true || !context.mounted) return;
    await service.clear();
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Login tersimpan dihapus.')));
    }
  }

  static Future<void> _confirmLogout(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Keluar dari LokalMart?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: const Text('Sesi Anda di perangkat ini akan ditutup.', style: TextStyle(color: kMuted)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal', style: TextStyle(color: kMuted))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Ya, keluar')),
        ],
      ),
    );
    if (confirmed != true || !context.mounted) return;
    final api = context.read<ApiClient>();
    await api.logout();
    if (!context.mounted) return;
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const LoginScreen()), (route) => false);
  }
}

/// Baris informasi non-interaktif (bukan tombol).
class _InfoRow extends StatelessWidget {
  const _InfoRow({required this.icon, required this.title, required this.subtitle});

  final IconData icon;
  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      child: Row(
        children: [
          Icon(icon, color: kMuted),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: const TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                Text(subtitle, style: const TextStyle(color: kMuted, fontSize: 12)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
