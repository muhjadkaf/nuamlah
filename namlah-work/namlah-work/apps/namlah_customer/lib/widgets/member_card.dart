import 'dart:typed_data';

import 'package:barcode_widget/barcode_widget.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';

/// Kartu member LokalMart — desain kartu identitas dengan Lokal ID, nama,
/// foto, dan barcode. Dipakai di halaman Akun.
class MemberCard extends StatelessWidget {
  const MemberCard({
    super.key,
    required this.name,
    required this.semutId,
    required this.koloniLabel,
    required this.roleLabel,
    this.avatarBytes,
    this.namaSapaan,
  });

  final String name;
  final String semutId;
  final String koloniLabel;
  final String roleLabel;
  final Uint8List? avatarBytes;

  /// Nama panggilan (sapaan). Jika diisi, tampil besar di kartu; nama asli tetap tercantum kecil.
  final String? namaSapaan;

  static String initials(String value) {
    final parts = value.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return 'LM';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts.first.substring(0, 1) + parts[1].substring(0, 1)).toUpperCase();
  }

  Widget _photo() {
    const size = 58.0;
    if (avatarBytes != null && avatarBytes!.isNotEmpty) {
      return ClipRRect(
        borderRadius: BorderRadius.circular(12),
        child: Image.memory(
          avatarBytes!,
          width: size,
          height: size,
          fit: BoxFit.cover,
          errorBuilder: (_, _, _) => _initialsAvatar(size),
        ),
      );
    }
    return _initialsAvatar(size);
  }

  Widget _initialsAvatar(double size) => Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          color: const Color(0x33F4BD42),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color(0x55F4BD42)),
        ),
        alignment: Alignment.center,
        child: Text(initials(name), style: const TextStyle(fontFamily: kFontDisplay, color: Color(0xFFF4BD42), fontWeight: FontWeight.w800, fontSize: 19)),
      );

  @override
  Widget build(BuildContext context) {
    final cleanId = semutId.trim().isEmpty ? 'LOKAL-ID' : semutId.trim();
    final cleanSapaan = (namaSapaan ?? '').trim();
    final bigName = cleanSapaan.isNotEmpty ? cleanSapaan : (name.trim().isEmpty ? 'Mitra LokalMart' : name.trim());
    final showRealName = cleanSapaan.isNotEmpty && cleanSapaan.toLowerCase() != name.trim().toLowerCase();
    return Container(
      width: double.infinity,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(20),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFF1C1B16), Color(0xFF2A2410), Color(0xFF12100A)],
          stops: [0.0, 0.55, 1.0],
        ),
        border: Border.all(color: const Color(0x66F4BD42), width: 1.4),
        boxShadow: const [BoxShadow(color: Color(0x55000000), blurRadius: 18, offset: Offset(0, 8))],
      ),
      child: Stack(
        children: [
          // aksen dekoratif
          Positioned(right: -30, top: -30, child: Container(width: 130, height: 130, decoration: BoxDecoration(shape: BoxShape.circle, color: const Color(0x14F4BD42)))),
          Positioned(right: 60, bottom: -45, child: Container(width: 90, height: 90, decoration: BoxDecoration(shape: BoxShape.circle, color: const Color(0x0DF4BD42)))),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 14, 16, 14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Image.asset('assets/icon/icon.png', width: 26, height: 26),
                    const SizedBox(width: 8),
                    const Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('LOKALMART', style: TextStyle(fontFamily: kFontDisplay, color: Color(0xFFF4BD42), fontSize: 12.5, fontWeight: FontWeight.w800, letterSpacing: 2.2)),
                        Text('KARTU MEMBER', style: TextStyle(color: Color(0xBFFFFFFF), fontSize: 8.5, fontWeight: FontWeight.w700, letterSpacing: 3.2)),
                      ],
                    ),
                    const Spacer(),
                    _photo(),
                  ],
                ),
                const SizedBox(height: 10),
                Text(
                  bigName,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontFamily: kFontDisplay, color: Colors.white, fontSize: 19, fontWeight: FontWeight.w700, letterSpacing: 0.3),
                ),
                if (showRealName)
                  Text(
                    'Nama: ${name.trim()}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(color: Color(0xBFFFFFFF), fontSize: 9.5, fontWeight: FontWeight.w600, letterSpacing: 0.4),
                  ),
                const SizedBox(height: 2),
                Row(
                  children: [
                    const Text('LOKAL ID', style: TextStyle(color: Color(0x99FFFFFF), fontSize: 8, fontWeight: FontWeight.w800, letterSpacing: 1.6)),
                    const SizedBox(width: 6),
                    Text(cleanId, style: const TextStyle(color: Color(0xFFF4BD42), fontSize: 12.5, fontWeight: FontWeight.w800, letterSpacing: 1.4)),
                  ],
                ),
                const SizedBox(height: 10),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 10),
                  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(10)),
                  child: Column(
                    children: [
                      BarcodeWidget(
                        barcode: Barcode.code128(),
                        data: cleanId,
                        drawText: false,
                        color: Colors.black,
                        backgroundColor: Colors.white,
                        height: 46,
                      ),
                      const SizedBox(height: 3),
                      Text(cleanId, style: const TextStyle(color: Colors.black87, fontSize: 10.5, fontWeight: FontWeight.w800, letterSpacing: 3.4)),
                    ],
                  ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    const Icon(Icons.storefront_rounded, size: 12, color: Color(0xBFFFFFFF)),
                    const SizedBox(width: 5),
                    Flexible(
                      child: Text(koloniLabel, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: Color(0xBFFFFFFF), fontSize: 10, fontWeight: FontWeight.w700)),
                    ),
                    const Spacer(),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2.5),
                      decoration: BoxDecoration(border: Border.all(color: const Color(0x66F4BD42)), borderRadius: BorderRadius.circular(999)),
                      child: Text(roleLabel.toUpperCase(), style: const TextStyle(color: Color(0xFFF4BD42), fontSize: 8.5, fontWeight: FontWeight.w800, letterSpacing: 1.4)),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Memuat foto (sekali per sesi layar) lalu menampilkan kartu member.
class MemberCardSection extends StatefulWidget {
  const MemberCardSection({
    super.key,
    required this.name,
    required this.semutId,
    required this.koloniLabel,
    required this.roleLabel,
    this.namaSapaan,
  });

  final String name;
  final String semutId;
  final String koloniLabel;
  final String roleLabel;
  final String? namaSapaan;

  @override
  State<MemberCardSection> createState() => _MemberCardSectionState();
}

class _MemberCardSectionState extends State<MemberCardSection> {
  Uint8List? _avatar;
  bool _loaded = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final bytes = await context.read<ApiClient>().fetchAvatarBytes();
    if (!mounted) return;
    setState(() {
      _avatar = bytes;
      _loaded = true;
    });
  }

  @override
  Widget build(BuildContext context) => MemberCard(
        name: widget.name,
        semutId: widget.semutId,
        koloniLabel: widget.koloniLabel,
        roleLabel: widget.roleLabel,
        avatarBytes: _loaded ? _avatar : null,
        namaSapaan: widget.namaSapaan,
      );
}
