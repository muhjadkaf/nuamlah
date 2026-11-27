import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:livekit_client/livekit_client.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/participant_tile.dart';
import '../widgets/sarang_semut.dart';
import '../widgets/hero_banner.dart';

class _ChatMsg {
  _ChatMsg({required this.sender, required this.text, required this.isSelf});
  final String sender;
  final String text;
  final bool isSelf;
}

/// Panggilan suara/video via LiveKit (self-hosted rtc.lokal.or.id).
/// Bisa dipakai untuk room Discuss (`channelId`) maupun room trip (`taskId`);
/// token tetap diambil dari `/api/livekit/token` dengan sesi aktif.
class CallScreen extends StatefulWidget {
  const CallScreen({
    super.key,
    this.channelId,
    this.taskId,
    this.room,
    required this.channelName,
  });

  final int? channelId;
  final int? taskId;
  final String? room;
  final String channelName;

  @override
  State<CallScreen> createState() => _CallScreenState();
}

class _CallScreenState extends State<CallScreen> {
  final _banner = BannerCollapseController();
  Room? _room;
  String _roomName = '';
  Object? _error;
  bool _connecting = true;
  bool _micOn = true;
  bool _camOn = true;
  bool _chatOpen = false;
  final List<_ChatMsg> _messages = [];
  final _chatInput = TextEditingController();
  final _chatScroll = ScrollController();

  @override
  void initState() {
    super.initState();
    _connect();
  }

  Future<void> _connect() async {
    final client = context.read<ApiClient>();
    try {
      // Minta izin mic & kamera dulu — tanpa ini LiveKit gagal publish media.
      final permissions = await [Permission.microphone, Permission.camera].request();
      if (permissions[Permission.microphone]?.isGranted != true) {
        if (mounted) {
          setState(() {
            _connecting = false;
            _error = 'Izin mikrofon diperlukan untuk panggilan. Aktifkan di Settings > Apps > Namlah.';
          });
        }
        return;
      }

      final creds = await client.fetchLivekitToken(
        channelId: widget.channelId,
        taskId: widget.taskId,
        room: widget.room,
      );
      _roomName = creds.room;

      final room = Room();
      _room = room;
      room.addListener(_onRoomChanged);
      room.events.on<DataReceivedEvent>(_onData);
      await room.connect(creds.url, creds.token);

      try {
        await room.localParticipant?.setMicrophoneEnabled(true);
        _micOn = true;
      } catch (_) {
        _micOn = false;
      }
      try {
        await room.localParticipant?.setCameraEnabled(true);
        _camOn = true;
      } catch (_) {
        _camOn = false;
      }
      if (mounted) setState(() => _connecting = false);
    } catch (e) {
      if (mounted) {
        setState(() {
          _connecting = false;
          _error = e;
        });
      }
    }
  }

  void _onRoomChanged() {
    if (mounted) setState(() {});
  }

  void _onData(DataReceivedEvent event) {
    if (event.topic != 'chat') return;
    try {
      final map = jsonDecode(utf8.decode(event.data)) as Map<String, dynamic>;
      final text = (map['text'] ?? '').toString().trim();
      if (text.isEmpty) return;
      setState(() {
        _messages.add(_ChatMsg(
          sender: (map['name'] ?? 'Peserta').toString(),
          text: text,
          isSelf: false,
        ));
      });
      _scrollChat();
    } catch (_) {
      // payload bukan JSON — abaikan
    }
  }

  void _scrollChat() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_chatScroll.hasClients) {
        _chatScroll.animateTo(
          _chatScroll.position.maxScrollExtent,
          duration: const Duration(milliseconds: 200),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _toggleMic() async {
    final room = _room;
    if (room == null) return;
    _micOn = !_micOn;
    await room.localParticipant?.setMicrophoneEnabled(_micOn);
    if (mounted) setState(() {});
  }

  Future<void> _toggleCamera() async {
    final room = _room;
    if (room == null) return;
    _camOn = !_camOn;
    await room.localParticipant?.setCameraEnabled(_camOn);
    if (mounted) setState(() {});
  }

  Future<void> _sendChat() async {
    final room = _room;
    final text = _chatInput.text.trim();
    if (room == null || text.isEmpty) return;
    final sender = context.read<ApiClient>().identity?.name ?? 'Anda';
    final payload = jsonEncode({'name': sender, 'text': text});
    await room.localParticipant?.publishData(utf8.encode(payload), reliable: true, topic: 'chat');
    setState(() {
      _messages.add(_ChatMsg(sender: sender, text: text, isSelf: true));
      _chatInput.clear();
    });
    _scrollChat();
  }

  Future<void> _leave() async {
    final room = _room;
    _room = null;
    if (room != null) {
      room.removeListener(_onRoomChanged);
      await room.disconnect();
      await room.dispose();
    }
    if (mounted) Navigator.of(context).pop();
  }

  @override
  void dispose() {
    _banner.dispose();
    _chatInput.dispose();
    _chatScroll.dispose();
    final room = _room;
    if (room != null) {
      room.removeListener(_onRoomChanged);
      unawaited(room.disconnect().then((_) => room.dispose()));
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_error != null) {
      return ColoredBox(
        color: kCream,
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              pageTitle: 'Panggilan',
              onBack: () => Navigator.of(context).maybePop(),
            ),
            Expanded(
              child: Scaffold(
                body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.error_outline, size: 48, color: Colors.redAccent),
                const SizedBox(height: 12),
                const Text('Gagal masuk room', style: TextStyle(fontWeight: FontWeight.w800)),
                const SizedBox(height: 6),
                Text('$_error', textAlign: TextAlign.center, style: const TextStyle(fontSize: 12)),
                const SizedBox(height: 16),
                FilledButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Kembali')),
              ],
            ),
          ),
        ),
              ),
            ),
          ],
        ),
      );
    }

    final room = _room;
    final name = context.read<ApiClient>().identity?.name ?? 'Anda';
    final participants = <({String name, bool isSelf, bool micMuted, VideoTrack? video})>[];

    if (room != null) {
      final lp = room.localParticipant;
      if (lp != null) {
        participants.add((
          name: name,
          isSelf: true,
          micMuted: lp.audioTrackPublications.isEmpty || lp.audioTrackPublications.first.muted,
          video: lp.videoTrackPublications.where((p) => p.track != null).firstOrNull?.track,
        ));
      }
      for (final rp in room.remoteParticipants.values) {
        participants.add((
          name: rp.name.isNotEmpty ? rp.name : rp.identity,
          isSelf: false,
          micMuted: rp.audioTrackPublications.isEmpty || rp.audioTrackPublications.first.muted,
          video: rp.videoTrackPublications.where((p) => p.track != null).firstOrNull?.track,
        ));
      }
    }

    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Panggilan',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
      backgroundColor: nkInk,
      body: Stack(
        children: [
          // ---- video grid
          Positioned.fill(
            child: _connecting
                ? const Center(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        CircularProgressIndicator(color: nkGold),
                        SizedBox(height: 12),
                        Text('Menghubungkan ke room…', style: TextStyle(color: nkCream)),
                      ],
                    ),
                  )
                : Padding(
                    padding: const EdgeInsets.fromLTRB(10, 64, 10, 84),
                    child: participants.isEmpty
                        ? const Center(child: Text('Belum ada peserta…', style: TextStyle(color: nkCream)))
                        : GridView.count(
                            crossAxisCount: participants.length <= 1 ? 1 : (participants.length <= 4 ? 2 : 3),
                            mainAxisSpacing: 10,
                            crossAxisSpacing: 10,
                            childAspectRatio: participants.length <= 1 ? 16 / 10 : 4 / 3,
                            children: [
                              for (final p in participants)
                                ParticipantTile(
                                  name: p.name,
                                  isSelf: p.isSelf,
                                  micMuted: p.micMuted,
                                  videoTrack: p.video,
                                ),
                            ],
                          ),
                  ),
          ),

          // ---- top bar
          Positioned(
            top: 10,
            left: 10,
            right: 10,
            child: Row(
              children: [
                Expanded(
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                    decoration: BoxDecoration(
                      color: Colors.black45,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: nkGold, width: 1.5),
                    ),
                    child: Row(
                      children: [
                        const Icon(Icons.phone_rounded, size: 16, color: nkGold),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            '${widget.channelName}  ·  $_roomName',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(color: nkCream, fontWeight: FontWeight.w700, fontSize: 13),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                  decoration: BoxDecoration(color: Colors.black45, borderRadius: BorderRadius.circular(12)),
                  child: Row(
                    children: [
                      const Icon(Icons.people, size: 16, color: nkCream),
                      const SizedBox(width: 6),
                      Text('${participants.length}',
                          style: const TextStyle(color: nkCream, fontWeight: FontWeight.w700)),
                    ],
                  ),
                ),
              ],
            ),
          ),

          // ---- chat panel
          if (_chatOpen)
            Positioned(
              right: 10,
              bottom: 84,
              top: 64,
              width: 320,
              child: Container(
                decoration: BoxDecoration(
                  color: nkCreamSoft,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
                ),
                child: Column(
                  children: [
                    Row(
                      children: [
                        const Padding(
                          padding: EdgeInsets.all(12),
                          child: Text('Obrolan room', style: TextStyle(fontWeight: FontWeight.w800)),
                        ),
                        const Spacer(),
                        IconButton(onPressed: () => setState(() => _chatOpen = false), icon: const Icon(Icons.close)),
                      ],
                    ),
                    Expanded(
                      child: ListView.builder(
                        controller: _chatScroll,
                        padding: const EdgeInsets.symmetric(horizontal: 12),
                        itemCount: _messages.length,
                        itemBuilder: (_, i) {
                          final m = _messages[i];
                          return Align(
                            alignment: m.isSelf ? Alignment.centerRight : Alignment.centerLeft,
                            child: Container(
                              margin: const EdgeInsets.symmetric(vertical: 3),
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                              decoration: BoxDecoration(
                                color: m.isSelf ? nkGreenDeep : Colors.white,
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
                              ),
                              constraints: const BoxConstraints(maxWidth: 240),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    m.sender,
                                    style: TextStyle(
                                      fontSize: 10,
                                      fontWeight: FontWeight.w800,
                                      color: m.isSelf ? nkGold : nkMuted,
                                    ),
                                  ),
                                  Text(m.text,
                                      style: TextStyle(fontSize: 13, color: m.isSelf ? Colors.white : nkInk)),
                                ],
                              ),
                            ),
                          );
                        },
                      ),
                    ),
                    Padding(
                      padding: const EdgeInsets.all(8),
                      child: Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _chatInput,
                              decoration: const InputDecoration(
                                hintText: 'Ketik pesan…',
                                isDense: true,
                                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                              ),
                              textInputAction: TextInputAction.send,
                              onSubmitted: (_) => _sendChat(),
                            ),
                          ),
                          const SizedBox(width: 6),
                          IconButton.filled(
                            onPressed: _sendChat,
                            icon: const Icon(Icons.send_rounded),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),

          // ---- bottom controls
          Positioned(
            bottom: 14,
            left: 0,
            right: 0,
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                _CircleBtn(
                  icon: _micOn ? Icons.mic : Icons.mic_off,
                  label: _micOn ? 'Mic' : 'Bisu',
                  active: _micOn,
                  onTap: _toggleMic,
                ),
                const SizedBox(width: 12),
                _CircleBtn(
                  icon: _camOn ? Icons.videocam : Icons.videocam_off,
                  label: _camOn ? 'Kamera' : 'Kamera off',
                  active: _camOn,
                  onTap: _toggleCamera,
                ),
                const SizedBox(width: 12),
                _CircleBtn(
                  icon: Icons.chat_bubble_outline_rounded,
                  label: 'Chat',
                  active: _chatOpen,
                  onTap: () => setState(() => _chatOpen = !_chatOpen),
                ),
                const SizedBox(width: 12),
                _CircleBtn(
                  icon: Icons.call_end,
                  label: 'Keluar',
                  active: true,
                  danger: true,
                  onTap: _leave,
                ),
              ],
            ),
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

class _CircleBtn extends StatelessWidget {
  const _CircleBtn({
    required this.icon,
    required this.label,
    required this.onTap,
    this.active = true,
    this.danger = false,
  });

  final IconData icon;
  final String label;
  final VoidCallback onTap;
  final bool active;
  final bool danger;

  @override
  Widget build(BuildContext context) {
    final bg = danger ? Colors.red.shade600 : (active ? nkGold : Colors.grey.shade700);
    final fg = danger ? Colors.white : (active ? nkInk : Colors.white70);
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Material(
          color: bg,
          shape: const CircleBorder(side: BorderSide(color: Color(0xFFE4E8DE), width: 1.4)),
          child: IconButton(
            onPressed: onTap,
            icon: Icon(icon, color: fg),
            iconSize: 26,
          ),
        ),
        const SizedBox(height: 4),
        Text(label, style: const TextStyle(color: nkCream, fontSize: 11, fontWeight: FontWeight.w600)),
      ],
    );
  }
}
