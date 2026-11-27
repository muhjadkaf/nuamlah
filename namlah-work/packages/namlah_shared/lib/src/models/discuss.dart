/// Komunitas Odoo Discuss (API /api/discuss/* di namlah_discuss).

class DiscussChannelLastMessage {
  final int id;
  final String body;
  final String author;
  final String date;

  const DiscussChannelLastMessage({required this.id, required this.body, required this.author, required this.date});

  factory DiscussChannelLastMessage.fromJson(Map<String, dynamic> json) => DiscussChannelLastMessage(
        id: (json['id'] as num?)?.toInt() ?? 0,
        body: '${json['body'] ?? ''}',
        author: '${json['author'] ?? ''}',
        date: '${json['date'] ?? ''}',
      );
}

class DiscussChannel {
  final int id;
  final String name;
  final String description;
  final String category;
  final bool isReadonly;
  final bool canPost;
  final int unread;
  final DiscussChannelLastMessage? lastMessage;

  const DiscussChannel({
    required this.id,
    required this.name,
    required this.description,
    required this.category,
    required this.isReadonly,
    required this.canPost,
    required this.unread,
    this.lastMessage,
  });

  factory DiscussChannel.fromJson(Map<String, dynamic> json) => DiscussChannel(
        id: (json['id'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? 'Channel'}',
        description: '${json['description'] ?? ''}',
        category: '${json['category'] ?? ''}',
        isReadonly: json['isReadonly'] == true,
        canPost: json['canPost'] == true,
        unread: (json['unread'] as num?)?.toInt() ?? 0,
        lastMessage: json['lastMessage'] is Map ? DiscussChannelLastMessage.fromJson(Map<String, dynamic>.from(json['lastMessage'] as Map)) : null,
      );
}

class DiscussMessage {
  final int id;
  final String body;
  final int authorId;
  final String author;
  final bool isSelf;
  final int? parentId;
  final String date;

  const DiscussMessage({
    required this.id,
    required this.body,
    required this.authorId,
    required this.author,
    required this.isSelf,
    this.parentId,
    required this.date,
  });

  factory DiscussMessage.fromJson(Map<String, dynamic> json) => DiscussMessage(
        id: (json['id'] as num?)?.toInt() ?? 0,
        body: '${json['body'] ?? ''}',
        authorId: (json['authorId'] as num?)?.toInt() ?? 0,
        author: '${json['author'] ?? ''}',
        isSelf: json['isSelf'] == true,
        parentId: json['parentId'] is num ? (json['parentId'] as num).toInt() : null,
        date: '${json['date'] ?? ''}',
      );
}
