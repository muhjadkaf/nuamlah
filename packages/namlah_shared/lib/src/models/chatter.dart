/// Pesan chatter per-record dari `/api/messages/<model>/<res_id>` (mail.message).
class ChatterMessage {
  final int id;
  final String date;
  final String body;
  final int? authorId;
  final String authorName;
  final int? parentId;
  final String type;

  const ChatterMessage({
    required this.id,
    required this.date,
    required this.body,
    this.authorId,
    this.authorName = '',
    this.parentId,
    this.type = 'comment',
  });

  factory ChatterMessage.fromJson(Map<String, dynamic> json) => ChatterMessage(
    id: (json['id'] as num?)?.toInt() ?? 0,
    date: '${json['date'] ?? ''}',
    body: '${json['body'] ?? ''}',
    authorId: (json['authorId'] as num?)?.toInt(),
    authorName: '${json['authorName'] ?? ''}',
    parentId: (json['parentId'] as num?)?.toInt(),
    type: '${json['type'] ?? 'comment'}',
  );
}
