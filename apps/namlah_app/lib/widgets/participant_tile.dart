import 'package:flutter/material.dart';
import 'package:flutter_webrtc/flutter_webrtc.dart' as rtc;
import 'package:livekit_client/livekit_client.dart';

import 'sarang_semut.dart';

/// Satu petak peserta: video (kalau ada) atau avatar inisial + label nama.
class ParticipantTile extends StatelessWidget {
  const ParticipantTile({
    super.key,
    required this.name,
    required this.isSelf,
    required this.micMuted,
    required this.videoTrack,
  });

  final String name;
  final bool isSelf;
  final bool micMuted;
  final VideoTrack? videoTrack;

  String get _initials {
    final parts = name.trim().split(RegExp(r'\s+')).where((s) => s.isNotEmpty).toList();
    if (parts.isEmpty) return '?';
    if (parts.length == 1) return parts[0].substring(0, 1).toUpperCase();
    return (parts[0].substring(0, 1) + parts[parts.length - 1].substring(0, 1)).toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(14),
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: nkInk,
          border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
          borderRadius: BorderRadius.circular(14),
        ),
        child: Stack(
          fit: StackFit.expand,
          children: [
            if (videoTrack != null)
              VideoTrackRenderer(
                videoTrack!,
                fit: rtc.RTCVideoViewObjectFit.RTCVideoViewObjectFitCover,
                mirrorMode: isSelf ? VideoViewMirrorMode.mirror : VideoViewMirrorMode.auto,
              )
            else
              Center(
                child: CircleAvatar(
                  radius: 34,
                  backgroundColor: nkGold,
                  child: Text(
                    _initials,
                    style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 22, color: nkInk),
                  ),
                ),
              ),
            Positioned(
              left: 8,
              bottom: 8,
              right: 8,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Flexible(
                    child: DecoratedBox(
                      decoration: BoxDecoration(
                        color: Colors.black54,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        child: Text(
                          isSelf ? '$name (Anda)' : name,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: nkCream, fontSize: 12, fontWeight: FontWeight.w600),
                        ),
                      ),
                    ),
                  ),
                  if (micMuted)
                    const DecoratedBox(
                      decoration: BoxDecoration(color: Colors.redAccent, shape: BoxShape.circle),
                      child: Padding(
                        padding: EdgeInsets.all(5),
                        child: Icon(Icons.mic_off, size: 14, color: Colors.white),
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
}
