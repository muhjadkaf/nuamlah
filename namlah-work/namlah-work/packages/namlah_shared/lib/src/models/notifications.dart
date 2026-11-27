/// Model agregat notifikasi beranda (`GET /api/beranda/notifications`).
/// Satu panggilan mencakup semua kategori; role-aware.
library;

/// Satu item notifikasi (baris dalam pop-up beranda).
class BerandaNotifItem {
  final String title;
  final String sub;
  final String meta;
  final String target;

  /// id task trip ojék — bila ada, notifikasi membuka detail trip langsung.
  final int? taskId;

  const BerandaNotifItem({
    required this.title,
    required this.sub,
    required this.meta,
    required this.target,
    this.taskId,
  });

  factory BerandaNotifItem.fromJson(Map<String, dynamic> json) => BerandaNotifItem(
        title: '${json['title'] ?? ''}',
        sub: '${json['sub'] ?? ''}',
        meta: '${json['meta'] ?? ''}',
        target: '${json['target'] ?? ''}',
        taskId: (json['taskId'] as num?)?.toInt(),
      );
}

/// Satu kategori notifikasi beranda (mis. Pesan Komunitas, Chatter, dst).
class BerandaNotifSection {
  final String key;
  final String label;
  final String icon;
  final int count;
  final List<BerandaNotifItem> items;

  const BerandaNotifSection({
    required this.key,
    required this.label,
    required this.icon,
    required this.count,
    required this.items,
  });

  factory BerandaNotifSection.fromJson(Map<String, dynamic> json) => BerandaNotifSection(
        key: '${json['key'] ?? ''}',
        label: '${json['label'] ?? ''}',
        icon: '${json['icon'] ?? json['key'] ?? ''}',
        count: (json['count'] as num?)?.toInt() ?? 0,
        items: (json['items'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => BerandaNotifItem.fromJson(Map<String, dynamic>.from(e)))
            .toList(growable: false),
      );
}

/// Respons agregat notifikasi beranda.
class BerandaNotifications {
  final int total;
  final List<BerandaNotifSection> sections;
  final String? generatedAt;

  const BerandaNotifications({
    required this.total,
    required this.sections,
    this.generatedAt,
  });

  factory BerandaNotifications.fromJson(Map<String, dynamic> json) => BerandaNotifications(
        total: (json['total'] as num?)?.toInt() ?? 0,
        generatedAt: json['generatedAt'] is String ? json['generatedAt'] as String : null,
        sections: (json['sections'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => BerandaNotifSection.fromJson(Map<String, dynamic>.from(e)))
            .toList(growable: false),
      );
}
