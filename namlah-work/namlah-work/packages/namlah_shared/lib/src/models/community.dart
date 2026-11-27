/// Diekstrak dari app LokalMart/Namlah (sumber asli: models.dart app terkait).
import 'text_utils.dart';

/// Ruang diskusi (forum Odoo) — `GET /api/forum/spaces`.
class ForumSpace {
  final int id;
  final String name;
  final String description;
  final int postCount;

  const ForumSpace({required this.id, required this.name, required this.description, required this.postCount});

  factory ForumSpace.fromJson(Map<String, dynamic> json) => ForumSpace(
        id: json['id'] is num ? (json['id'] as num).toInt() : 0,
        name: cleanText(json['name']),
        description: cleanText(json['description']),
        postCount: json['postCount'] is num ? (json['postCount'] as num).toInt() : 0,
      );
}

class ForumPost {
  final String id;
  final int odooId;
  final String title;
  final String body;
  final String author;
  final String forum;
  final int? forumId;
  final String createdAt;
  final String koloniCode;
  final int? parentId;
  final int childCount;

  const ForumPost({
    required this.id,
    required this.odooId,
    required this.title,
    required this.body,
    required this.author,
    required this.forum,
    required this.forumId,
    required this.createdAt,
    required this.koloniCode,
    required this.parentId,
    required this.childCount,
  });

  factory ForumPost.fromJson(Map<String, dynamic> json) => ForumPost(
        id: '${json['id'] ?? json['odooId']}',
        odooId: json['odooId'] is num ? (json['odooId'] as num).toInt() : int.tryParse('${json['odooId']}') ?? 0,
        title: '${json['title'] ?? ''}',
        body: '${json['body'] ?? ''}',
        author: '${json['author'] ?? 'Anonim'}',
        forum: '${json['forum'] ?? 'Forum'}',
        forumId: json['forumId'] is num ? (json['forumId'] as num).toInt() : null,
        createdAt: '${json['createdAt'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        parentId: json['parentId'] is num ? (json['parentId'] as num).toInt() : null,
        childCount: json['childCount'] is num ? (json['childCount'] as num).toInt() : 0,
      );
}

class BlogPostSummary {
  final int id;
  final String name;
  final String subtitle;
  final String excerpt;
  final String authorName;
  final String postDate;
  final int visits;
  final String blogName;
  final String koloniCode;

  const BlogPostSummary({
    required this.id,
    required this.name,
    required this.subtitle,
    required this.excerpt,
    required this.authorName,
    required this.postDate,
    required this.visits,
    required this.blogName,
    required this.koloniCode,
  });

  factory BlogPostSummary.fromJson(Map<String, dynamic> json) => BlogPostSummary(
        id: json['id'] is num ? (json['id'] as num).toInt() : 0,
        name: cleanText(json['name']),
        subtitle: cleanText(json['subtitle']),
        excerpt: cleanText(json['excerpt']),
        authorName: cleanText(json['authorName']),
        postDate: cleanText(json['postDate']),
        visits: json['visits'] is num ? (json['visits'] as num).toInt() : 0,
        blogName: cleanText(json['blogName']).isEmpty ? 'Blog Koloni' : cleanText(json['blogName']),
        koloniCode: cleanText(json['koloniCode']),
      );
}

/// Detail artikel lengkap — `GET /api/blog/posts?id=N`.
class BlogPostDetail {
  final int id;
  final String name;
  final String subtitle;
  final String excerpt;
  final String authorName;
  final String postDate;
  final int visits;
  final String blogName;
  final String contentHtml;

  const BlogPostDetail({
    required this.id,
    required this.name,
    required this.subtitle,
    required this.excerpt,
    required this.authorName,
    required this.postDate,
    required this.visits,
    required this.blogName,
    required this.contentHtml,
  });

  factory BlogPostDetail.fromJson(Map<String, dynamic> json) => BlogPostDetail(
        id: json['id'] is num ? (json['id'] as num).toInt() : 0,
        name: cleanText(json['name']),
        subtitle: cleanText(json['subtitle']),
        excerpt: cleanText(json['excerpt']),
        authorName: cleanText(json['authorName']),
        postDate: cleanText(json['postDate']),
        visits: json['visits'] is num ? (json['visits'] as num).toInt() : 0,
        blogName: cleanText(json['blogName']).isEmpty ? 'Blog Koloni' : cleanText(json['blogName']),
        contentHtml: '${json['contentHtml'] ?? ''}',
      );

  /// Isi artikel sebagai teks polos (HTML dibuang, paragraf jadi baris baru).
  String get contentText {
    var text = contentHtml;
    text = text.replaceAll(RegExp(r'<(script|style)[\s\S]*?</\1>', caseSensitive: false), '');
    text = text.replaceAll(RegExp(r'<br\s*/?>', caseSensitive: false), '\n');
    text = text.replaceAll(RegExp(r'</(p|div|li|h[1-6]|blockquote)>', caseSensitive: false), '\n\n');
    text = text.replaceAll(RegExp(r'<li[^>]*>', caseSensitive: false), '• ');
    text = text.replaceAll(RegExp(r'<[^>]+>'), '');
    text = text
        .replaceAll('&nbsp;', ' ')
        .replaceAll('&amp;', '&')
        .replaceAll('&lt;', '<')
        .replaceAll('&gt;', '>')
        .replaceAll('&quot;', '"')
        .replaceAll('&#039;', "'")
        .replaceAll('&apos;', "'");
    return text.replaceAll(RegExp(r'[ \t]+\n'), '\n').replaceAll(RegExp(r'\n{3,}'), '\n\n').trim();
  }
}

class SocialContact {
  final int partnerId;
  final String name;
  final String semutId;
  final String roleCode;
  final String koloniCode;
  final String koloniName;
  final String kind;

  const SocialContact({
    required this.partnerId,
    required this.name,
    required this.semutId,
    required this.roleCode,
    required this.koloniCode,
    required this.koloniName,
    required this.kind,
  });

  factory SocialContact.fromJson(Map<String, dynamic> json) => SocialContact(
        partnerId: json['partnerId'] is num ? (json['partnerId'] as num).toInt() : 0,
        name: '${json['name'] ?? 'Semut'}',
        semutId: '${json['semutId'] ?? ''}',
        roleCode: '${json['roleCode'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        koloniName: '${json['koloniName'] ?? ''}',
        kind: '${json['kind'] ?? 'member'}',
      );
}

class ChatMessage {
  final int id;
  final int fromPartnerId;
  final int toPartnerId;
  final String fromSemutId;
  final String body;
  final String createdAt;

  const ChatMessage({
    required this.id,
    required this.fromPartnerId,
    required this.toPartnerId,
    required this.fromSemutId,
    required this.body,
    required this.createdAt,
  });

  factory ChatMessage.fromJson(Map<String, dynamic> json) => ChatMessage(
        id: json['id'] is num ? (json['id'] as num).toInt() : 0,
        fromPartnerId: json['fromPartnerId'] is num ? (json['fromPartnerId'] as num).toInt() : 0,
        toPartnerId: json['toPartnerId'] is num ? (json['toPartnerId'] as num).toInt() : 0,
        fromSemutId: '${json['fromSemutId'] ?? ''}',
        body: '${json['body'] ?? ''}',
        createdAt: '${json['createdAt'] ?? ''}',
      );
}

class KanbanTask {
  final int id;
  final String name;
  final String project;
  final List<String> userNames;
  final String? deadline;

  /// Field trip ojék (kosong untuk tugas biasa).
  final String jobKind;
  final String pickup;
  final String dropoff;
  final double? pickupLat;
  final double? pickupLng;
  final double? dropoffLat;
  final double? dropoffLng;
  final int fare;
  final String stageKey;

  const KanbanTask({
    required this.id,
    required this.name,
    required this.project,
    required this.userNames,
    required this.deadline,
    this.jobKind = '',
    this.pickup = '',
    this.dropoff = '',
    this.pickupLat,
    this.pickupLng,
    this.dropoffLat,
    this.dropoffLng,
    this.fare = 0,
    this.stageKey = '',
  });

  bool get isTrip => jobKind == 'ojek_lokal';
  bool get hasTripCoords => pickupLat != null && pickupLng != null && dropoffLat != null && dropoffLng != null;

  factory KanbanTask.fromJson(Map<String, dynamic> json) => KanbanTask(
        id: json['id'] is num ? (json['id'] as num).toInt() : 0,
        name: '${json['name'] ?? ''}',
        project: '${json['project'] ?? 'Project'}',
        userNames: (json['userNames'] as List?)?.map((e) => '$e').toList() ?? const [],
        deadline: json['deadline'] as String?,
        jobKind: '${json['jobKind'] ?? ''}',
        pickup: '${json['pickup'] ?? ''}',
        dropoff: '${json['dropoff'] ?? ''}',
        pickupLat: (json['pickupLat'] as num?)?.toDouble(),
        pickupLng: (json['pickupLng'] as num?)?.toDouble(),
        dropoffLat: (json['dropoffLat'] as num?)?.toDouble(),
        dropoffLng: (json['dropoffLng'] as num?)?.toDouble(),
        fare: (json['fare'] as num?)?.toInt() ?? 0,
        stageKey: '${json['stageKey'] ?? ''}',
      );
}

class KanbanPhase {
  final int id;
  final String name;
  final List<KanbanTask> tasks;

  KanbanPhase({required this.id, required this.name, required this.tasks});

  factory KanbanPhase.fromJson(Map<String, dynamic> json) => KanbanPhase(
        id: json['id'] is num ? (json['id'] as num).toInt() : 0,
        name: '${json['name'] ?? ''}',
        tasks: (json['tasks'] as List? ?? const []).map((e) => KanbanTask.fromJson(Map<String, dynamic>.from(e as Map))).toList(),
      );
}

class ElearningEvent {
  final String id;
  final String kind; // course_joined | course_completed | quiz_passed
  final String title;
  final String detail;
  final String semutId;
  final String updatedAt;

  const ElearningEvent({required this.id, required this.kind, required this.title, required this.detail, required this.semutId, required this.updatedAt});

  factory ElearningEvent.fromJson(Map<String, dynamic> json) => ElearningEvent(
        id: '${json['id'] ?? ''}',
        kind: '${json['kind'] ?? ''}',
        title: '${json['title'] ?? ''}',
        detail: '${json['detail'] ?? ''}',
        semutId: '${json['semutId'] ?? ''}',
        updatedAt: '${json['updatedAt'] ?? ''}',
      );
}
