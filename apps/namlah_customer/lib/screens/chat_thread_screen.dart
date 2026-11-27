import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';

/// Percakapan sederhana dengan anggota koloni (CS) — polling berkala.
class ChatThreadScreen extends StatefulWidget {
  const ChatThreadScreen({super.key, required this.partnerId, required this.partnerName, required this.roleLabel});

  final int partnerId;
  final String partnerName;
  final String roleLabel;

  @override
  State<ChatThreadScreen> createState() => _ChatThreadScreenState();
}

class _ChatThreadScreenState extends State<ChatThreadScreen> {
  final _input = TextEditingController();
  final _scroll = ScrollController();
  Timer? _poll;
  List<Map<String, dynamic>> _messages = const [];
  bool _loading = true;
  bool _sending = false;
  String? _error;
  int? _myPartnerId;

  @override
  void initState() {
    super.initState();
    final identity = context.read<ApiClient>().identity;
    _myPartnerId = identity?.partnerId;
    _load();
    _poll = Timer.periodic(const Duration(seconds: 4), (_) => _load(silent: true));
  }

  @override
  void dispose() {
    _poll?.cancel();
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _load({bool silent = false}) async {
    final api = context.read<ApiClient>();
    try {
      final messages = await api.fetchSocialMessages(widget.partnerId);
      if (!mounted) return;
      setState(() {
        _messages = messages;
        _loading = silent ? _loading : false;
        _error = null;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loading = silent ? _loading : false;
        _error = 'Gagal memuat percakapan — ketuk untuk coba lagi.';
      });
    }
    if (!silent && _messages.isNotEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) _scroll.jumpTo(_scroll.position.maxScrollExtent);
      });
    }
  }

  Future<void> _send() async {
    final text = _input.text.trim();
    if (text.isEmpty || _sending) return;
    setState(() => _sending = true);
    final ok = await context.read<ApiClient>().sendSocialMessage(widget.partnerId, text);
    if (!mounted) return;
    setState(() {
      _sending = false;
      if (!ok) _error = 'Gagal mengirim pesan. Coba lagi.';
    });
    if (!ok) return;
    _input.clear();
    await _load(silent: true);
  }

  bool _isMine(Map<String, dynamic> message) {
    final from = message['fromPartnerId'];
    if (_myPartnerId != null && from is num) return from.toInt() == _myPartnerId;
    return false;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(
        backgroundColor: kBg,
        foregroundColor: kInk,
        leading: const BackButton(color: kInk),
        title: Row(
          children: [
            CircleAvatar(radius: 16, backgroundColor: kSurface2, child: Text(widget.partnerName.substring(0, 1).toUpperCase(), style: const TextStyle(fontFamily: kFontDisplay, color: kInk, fontWeight: FontWeight.w800, fontSize: 12))),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(widget.partnerName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: kInk, fontWeight: FontWeight.w800, fontSize: 14)),
                  Text(widget.roleLabel, style: const TextStyle(color: kMuted, fontSize: 10)),
                ],
              ),
            ),
          ],
        ),
      ),
      body: Column(
        children: [
          if (_error != null)
            GestureDetector(
              onTap: () => _load(),
              child: Container(width: double.infinity, padding: const EdgeInsets.all(8), color: const Color(0x1FFB6F5B), child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [const Icon(Icons.refresh_rounded, size: 14, color: Color(0xFFFFB4A6)), const SizedBox(width: 6), Flexible(child: Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: Color(0xFFFFB4A6), fontSize: 11, fontWeight: FontWeight.w600)))])),
            ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator(color: Colors.white))
                : ListView.builder(
                    controller: _scroll,
                    padding: const EdgeInsets.all(14),
                    itemCount: _messages.length,
                    itemBuilder: (context, index) {
                      final message = _messages[index];
                      final mine = _isMine(message);
                      return Align(
                        alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
                        child: Container(
                          margin: const EdgeInsets.symmetric(vertical: 3),
                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                          constraints: const BoxConstraints(maxWidth: 280),
                          decoration: BoxDecoration(
                            color: mine ? Colors.white : kSurface2,
                            borderRadius: BorderRadius.circular(14),
                          ),
                          child: Text('${message['body'] ?? ''}', style: TextStyle(color: mine ? kBg : kInk, fontSize: 12.5, height: 1.35)),
                        ),
                      );
                    },
                  ),
          ),
          SafeArea(
            child: Container(
              padding: const EdgeInsets.fromLTRB(10, 8, 10, 10),
              decoration: const BoxDecoration(border: Border(top: BorderSide(color: kLine))),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _input,
                      textInputAction: TextInputAction.send,
                      onSubmitted: (_) => _send(),
                      decoration: const InputDecoration(hintText: 'Tulis pesan…', border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide.none), filled: true, fillColor: kSurface2, contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 10)),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(
                    onPressed: _sending ? null : _send,
                    style: IconButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg),
                    icon: _sending
                        ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.black))
                        : const Icon(Icons.send_rounded),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
