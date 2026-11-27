import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'chat_thread_screen.dart';

/// Layar "Chat CS" — daftar Ratu/Admin terdaftar di seluruh koloni PT LokalKaryaBakti.
/// Hanya penjual ratu/admin yang boleh dihubungi (member biasa tidak tampil).
class ChatCsScreen extends StatefulWidget {
  const ChatCsScreen({super.key, this.note});

  /// Konteks opsional (mis. ditolak saat checkout jastip) — tampil sebagai banner.
  final String? note;

  @override
  State<ChatCsScreen> createState() => _ChatCsScreenState();
}

class _ChatCsScreenState extends State<ChatCsScreen> {
  bool _loading = true;
  List<Map<String, dynamic>> _contacts = const [];
  String _query = '';

  static String initials(String name) {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return '?';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts.first.substring(0, 1) + parts[1].substring(0, 1)).toUpperCase();
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      final contacts = await context.read<ApiClient>().fetchSocialContacts();
      if (!mounted) return;
      setState(() {
        _contacts = contacts;
        _loading = false;
      });
    });
  }

  List<Map<String, dynamic>> get _visible {
    final query = _query.trim().toLowerCase();
    if (query.isEmpty) return _contacts;
    return _contacts.where((c) {
      final hay = '${c['name'] ?? ''} ${c['semutId'] ?? ''} ${c['koloniName'] ?? ''} ${c['koloniCode'] ?? ''}'.toLowerCase();
      return hay.contains(query);
    }).toList();
  }

  @override
  Widget build(BuildContext context) {
    final shopping = context.watch<ApiClient>().shoppingLabel;
    final visible = _visible;
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(
        backgroundColor: kBg,
        foregroundColor: kInk,
        title: const Text('Chat CS', style: TextStyle(fontFamily: kFontDisplay, color: kInk, fontWeight: FontWeight.w800)),
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(24),
          child: Align(alignment: Alignment.centerLeft, child: Padding(padding: const EdgeInsets.only(left: 64, bottom: 8), child: Text('$shopping · ${_contacts.length} Ratu Koloni', style: const TextStyle(color: kMuted, fontSize: 11)))),
        ),
      ),
      body: Column(
        children: [
          if (widget.note != null && widget.note!.isNotEmpty)
            Container(
              width: double.infinity,
              margin: const EdgeInsets.fromLTRB(14, 10, 14, 0),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(color: const Color(0x14F2B90C), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0x44F2B90C))),
              child: Text(widget.note!, style: const TextStyle(color: kInk, fontSize: 11.5, height: 1.4)),
            ),
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 12, 14, 8),
            child: TextField(
              onChanged: (value) => setState(() => _query = value),
              decoration: InputDecoration(
                hintText: 'Cari nama ratu atau koloni…',
                prefixIcon: const Icon(Icons.search_rounded, size: 20, color: kMuted),
                border: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide(color: kLine)),
                enabledBorder: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide(color: kLine)),
                focusedBorder: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide(color: Colors.white, width: 1.4)),
              ),
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator(color: Colors.white))
                : visible.isEmpty
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Icon(Icons.support_agent_rounded, size: 46, color: kFaint),
                            const SizedBox(height: 10),
                            Text(_query.isEmpty ? 'Daftar CS belum bisa dimuat.' : 'Tidak ada ratu yang cocok.', style: const TextStyle(color: kMuted)),
                            const SizedBox(height: 12),
                            if (_query.isEmpty)
                              OutlinedButton.icon(
                                onPressed: _load,
                                icon: const Icon(Icons.refresh_rounded, size: 16, color: kInk),
                                label: const Text('Muat ulang', style: TextStyle(color: kInk)),
                              ),
                          ],
                        ),
                      )
                    : ListView.separated(
                        padding: const EdgeInsets.fromLTRB(14, 0, 14, 14),
                        itemCount: visible.length,
                        separatorBuilder: (_, _) => const Divider(height: 1),
                        itemBuilder: (context, index) {
                          final contact = visible[index];
                          return ListTile(
                            contentPadding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                            leading: CircleAvatar(
                              radius: 23,
                              backgroundColor: kSurface2,
                              child: Text(initials('${contact['name'] ?? ''}'), style: const TextStyle(fontFamily: kFontDisplay, color: kInk, fontWeight: FontWeight.w800, fontSize: 13)),
                            ),
                            title: Text('${contact['name'] ?? 'Ratu'}', style: const TextStyle(color: kInk, fontWeight: FontWeight.w800)),
                            subtitle: Text('${contact['koloniName'] ?? 'Koloni'}${(contact['semutId'] ?? '').toString().isNotEmpty ? ' · ${contact['semutId']}' : ''}', style: const TextStyle(color: kMuted, fontSize: 11), maxLines: 1, overflow: TextOverflow.ellipsis),
                            trailing: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(999)),
                              child: const Text('CS', style: TextStyle(color: kBg, fontSize: 10, fontWeight: FontWeight.w900, letterSpacing: 1.2)),
                            ),
                            onTap: () => Navigator.of(context).push(
                              MaterialPageRoute(
                                builder: (_) => ChatThreadScreen(
                                  partnerId: (contact['partnerId'] as num?)?.toInt() ?? 0,
                                  partnerName: '${contact['name'] ?? 'Ratu'}',
                                  roleLabel: 'Ratu Koloni',
                                ),
                              ),
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }
}
