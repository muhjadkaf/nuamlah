/// Diekstrak dari app LokalMart/Namlah (sumber asli: models.dart app terkait).
// ---------------------------------------------------------------------------
// Fase 1 parity (mirror FIGMA_PARITY_SPEC.md in namlah-superapp/docs)
// ---------------------------------------------------------------------------

/// Profil anggota dari `GET /api/account/profile`.
class Profile {
  final String semutId;
  final String displayName;
  final String namaSapaan;
  final String phone;
  final String koloniCode;
  final String? image; // data URL atau null

  const Profile({required this.semutId, required this.displayName, required this.namaSapaan, required this.phone, required this.koloniCode, required this.image});

  factory Profile.fromJson(Map<String, dynamic> json) => Profile(
        semutId: '${json['semutId'] ?? ''}',
        displayName: '${json['displayName'] ?? ''}',
        namaSapaan: '${json['namaSapaan'] ?? ''}',
        phone: '${json['phone'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        image: json['image'] is String && (json['image'] as String).isNotEmpty ? json['image'] as String : null,
      );
}

/// Counter unread dari `GET /api/social/unread?chat&forum&article`.
class UnreadCounts {
  final int dm;
  final int forum;
  final int articleComments;
  final int pendingLinks;

  const UnreadCounts({this.dm = 0, this.forum = 0, this.articleComments = 0, this.pendingLinks = 0});

  factory UnreadCounts.fromJson(Map<String, dynamic> json) => UnreadCounts(
        dm: (json['dm'] as num?)?.toInt() ?? 0,
        forum: (json['forum'] as num?)?.toInt() ?? 0,
        articleComments: (json['articleComments'] as num?)?.toInt() ?? 0,
        pendingLinks: (json['pendingLinks'] as num?)?.toInt() ?? 0,
      );

  int get total => dm + forum + articleComments + pendingLinks;
}
