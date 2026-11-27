/// Model untuk menu **CCTV Kios** (`/api/iot/*`) dan **Pustaka**
/// (`/api/pustaka/*`). Manual `fromJson`, mengikuti konvensi model lain.
///
/// Kamera sengaja tidak punya field username/password — kredensial kamera
/// tidak pernah dikirim API. `streamUrl` hanya berisi URL proxy HTTPS aman.

class IotSite {
  final int id;
  final String name;
  final String koloniCode;
  final String address;
  final int cameraCount;
  final int onlineCount;

  const IotSite({
    required this.id,
    required this.name,
    this.koloniCode = '',
    this.address = '',
    this.cameraCount = 0,
    this.onlineCount = 0,
  });

  factory IotSite.fromJson(Map<String, dynamic> json) => IotSite(
    id: (json['id'] as num?)?.toInt() ?? 0,
    name: '${json['name'] ?? ''}',
    koloniCode: '${json['koloniCode'] ?? ''}',
    address: '${json['address'] ?? ''}',
    cameraCount: (json['cameraCount'] as num?)?.toInt() ?? 0,
    onlineCount: (json['onlineCount'] as num?)?.toInt() ?? 0,
  );
}

class IotSitePage {
  final List<IotSite> sites;
  final int total;
  final int offset;
  final int limit;
  final String scope;
  final bool canManage;

  const IotSitePage({
    required this.sites,
    this.total = 0,
    this.offset = 0,
    this.limit = 0,
    this.scope = '',
    this.canManage = false,
  });

  factory IotSitePage.fromJson(Map<String, dynamic> json) => IotSitePage(
    sites: (json['sites'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => IotSite.fromJson(Map<String, dynamic>.from(e)))
        .toList(),
    total: (json['total'] as num?)?.toInt() ?? 0,
    offset: (json['offset'] as num?)?.toInt() ?? 0,
    limit: (json['limit'] as num?)?.toInt() ?? 0,
    scope: '${json['scope'] ?? ''}',
    canManage: json['canManage'] == true,
  );
}

class IotCamera {
  final int id;
  final int siteId;
  final String name;
  final String streamType;
  final String streamUrl;
  final bool canStream;
  final String status;
  final String statusLabel;
  final String lastSeen;
  final bool hasSnapshot;
  final String snapshotUrl;
  final String note;

  const IotCamera({
    required this.id,
    required this.siteId,
    required this.name,
    this.streamType = 'hls',
    this.streamUrl = '',
    this.canStream = false,
    this.status = 'offline',
    this.statusLabel = 'Offline',
    this.lastSeen = '',
    this.hasSnapshot = false,
    this.snapshotUrl = '',
    this.note = '',
  });

  factory IotCamera.fromJson(Map<String, dynamic> json) => IotCamera(
    id: (json['id'] as num?)?.toInt() ?? 0,
    siteId: (json['siteId'] as num?)?.toInt() ?? 0,
    name: '${json['name'] ?? ''}',
    streamType: '${json['streamType'] ?? 'hls'}',
    streamUrl: '${json['streamUrl'] ?? ''}',
    canStream: json['canStream'] == true,
    status: '${json['status'] ?? 'offline'}',
    statusLabel: '${json['statusLabel'] ?? 'Offline'}',
    lastSeen: '${json['lastSeen'] ?? ''}',
    hasSnapshot: json['hasSnapshot'] == true,
    snapshotUrl: '${json['snapshotUrl'] ?? ''}',
    note: '${json['note'] ?? ''}',
  );

  bool get isOnline => status == 'online';
}

class IotCameraPage {
  final IotSite site;
  final List<IotCamera> cameras;
  final int total;
  final bool canManage;

  const IotCameraPage({
    required this.site,
    required this.cameras,
    this.total = 0,
    this.canManage = false,
  });

  factory IotCameraPage.fromJson(Map<String, dynamic> json) => IotCameraPage(
    site: IotSite.fromJson(
      Map<String, dynamic>.from(json['site'] as Map? ?? const {}),
    ),
    cameras: (json['cameras'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => IotCamera.fromJson(Map<String, dynamic>.from(e)))
        .toList(),
    total: (json['total'] as num?)?.toInt() ?? 0,
    canManage: json['canManage'] == true,
  );
}

class PustakaCategory {
  final int id;
  final String name;
  final int sequence;
  final bool active;

  const PustakaCategory({
    required this.id,
    required this.name,
    this.sequence = 0,
    this.active = false,
  });

  factory PustakaCategory.fromJson(Map<String, dynamic> json) =>
      PustakaCategory(
        id: (json['id'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        sequence: (json['sequence'] as num?)?.toInt() ?? 0,
        active: json['active'] == true,
      );
}

class PustakaReview {
  final int id;
  final String author;
  final int rating;
  final String feedback;
  final String date;

  const PustakaReview({
    required this.id,
    this.author = '',
    this.rating = 0,
    this.feedback = '',
    this.date = '',
  });

  factory PustakaReview.fromJson(Map<String, dynamic> json) => PustakaReview(
    id: (json['id'] as num?)?.toInt() ?? 0,
    author: '${json['author'] ?? json['authorName'] ?? ''}',
    rating: (json['rating'] as num?)?.toInt() ?? 0,
    feedback: '${json['feedback'] ?? json['comment'] ?? ''}',
    date: '${json['date'] ?? json['createDate'] ?? ''}',
  );
}

class PustakaEntitlement {
  final int id;
  final String state;
  final String source;
  final String receiptNumber;
  final String invoiceName;
  final String grantedAt;

  const PustakaEntitlement({
    required this.id,
    this.state = '',
    this.source = '',
    this.receiptNumber = '',
    this.invoiceName = '',
    this.grantedAt = '',
  });

  factory PustakaEntitlement.fromJson(Map<String, dynamic> json) =>
      PustakaEntitlement(
        id: (json['id'] as num?)?.toInt() ?? 0,
        state: '${json['state'] ?? ''}',
        source: '${json['source'] ?? ''}',
        receiptNumber: '${json['receiptNumber'] ?? json['receipt'] ?? ''}',
        invoiceName: '${json['invoiceName'] ?? json['invoice'] ?? ''}',
        grantedAt: '${json['grantedAt'] ?? json['date'] ?? ''}',
      );

  bool get isActive => state == 'active';
}

class PustakaDiscussion {
  final bool available;
  final int? postId;
  final String url;
  final int replyCount;
  final bool canCreate;
  final List<Map<String, dynamic>> recentReplies;

  const PustakaDiscussion({
    this.available = false,
    this.postId,
    this.url = '',
    this.replyCount = 0,
    this.canCreate = false,
    this.recentReplies = const [],
  });

  factory PustakaDiscussion.fromJson(Map<String, dynamic> json) =>
      PustakaDiscussion(
        available: json['available'] == true,
        postId: (json['postId'] as num?)?.toInt(),
        url: '${json['url'] ?? ''}',
        replyCount: (json['replyCount'] as num?)?.toInt() ?? 0,
        canCreate: json['canCreate'] == true,
        recentReplies: (json['recentReplies'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => Map<String, dynamic>.from(e))
            .toList(),
      );
}

class PustakaLibraryLink {
  final String id;
  final String name;
  final String url;
  final String type; // digital | physical | catalog
  final String description;
  final String availability; // search | available | unknown

  const PustakaLibraryLink({
    required this.id,
    required this.name,
    required this.url,
    this.type = 'catalog',
    this.description = '',
    this.availability = 'search',
  });

  factory PustakaLibraryLink.fromJson(Map<String, dynamic> json) =>
      PustakaLibraryLink(
        id: '${json['id'] ?? ''}',
        name: '${json['name'] ?? ''}',
        url: '${json['url'] ?? ''}',
        type: '${json['type'] ?? 'catalog'}',
        description: '${json['description'] ?? json['note'] ?? ''}',
        availability: '${json['availability'] ?? 'search'}',
      );

  bool get isDigital => type == 'digital';
  bool get isPhysical => type == 'physical';
  bool get isCatalog => type == 'catalog';

  String get typeLabel {
    switch (type) {
      case 'digital':
        return 'Digital';
      case 'physical':
        return 'Fisik';
      case 'catalog':
      default:
        return 'Katalog';
    }
  }
}

class PustakaBook {
  final int id;
  final String title;
  final String author;
  final String category;
  final int? categoryId;
  final int year;
  final int pageCount;
  final String language;
  final String languageLabel;
  final bool isPublic;
  final bool canRead;
  final bool hasCover;
  final String coverUrl;
  final bool hasPdf;
  final bool hasEpub;
  final int readCount;
  final String description;
  final String descriptionFull;
  final String publisher;
  final String isbn;
  final bool published;
  final String access;
  final String koloniCode;
  final double percent;
  final int page;
  final String? fileUrl;
  final String source;
  final String sourceUrl;
  final String license;
  final String licenseUrl;
  final double ratingAvg;
  final int ratingCount;
  final bool canDownload;
  final bool hasEntitlement;
  final String saleMode;
  final double price;
  final bool isDigitalAsset;
  final PustakaEntitlement? entitlement;
  final PustakaDiscussion? discussion;
  final List<PustakaReview> reviews;
  final List<PustakaLibraryLink> libraryLinks;
  final String libraryNotes;

  const PustakaBook({
    required this.id,
    required this.title,
    this.author = '',
    this.category = '',
    this.categoryId,
    this.year = 0,
    this.pageCount = 0,
    this.language = 'id',
    this.languageLabel = '',
    this.isPublic = false,
    this.canRead = false,
    this.hasCover = false,
    this.coverUrl = '',
    this.hasPdf = false,
    this.hasEpub = false,
    this.readCount = 0,
    this.description = '',
    this.descriptionFull = '',
    this.publisher = '',
    this.isbn = '',
    this.published = false,
    this.access = 'member',
    this.koloniCode = '',
    this.percent = 0,
    this.page = 0,
    this.fileUrl,
    this.source = '',
    this.sourceUrl = '',
    this.license = '',
    this.licenseUrl = '',
    this.ratingAvg = 0,
    this.ratingCount = 0,
    this.canDownload = false,
    this.hasEntitlement = false,
    this.saleMode = 'free',
    this.price = 0,
    this.isDigitalAsset = true,
    this.entitlement,
    this.discussion,
    this.reviews = const [],
    this.libraryLinks = const [],
    this.libraryNotes = '',
  });

  factory PustakaBook.fromJson(Map<String, dynamic> json) => PustakaBook(
    id: (json['id'] as num?)?.toInt() ?? 0,
    title: '${json['title'] ?? ''}',
    author: '${json['author'] ?? ''}',
    category: '${json['category'] ?? ''}',
    categoryId: (json['categoryId'] as num?)?.toInt(),
    year: (json['year'] as num?)?.toInt() ?? 0,
    pageCount: (json['pageCount'] as num?)?.toInt() ?? 0,
    language: '${json['language'] ?? 'id'}',
    languageLabel: '${json['languageLabel'] ?? ''}',
    isPublic: json['isPublic'] == true,
    canRead: json['canRead'] == true,
    hasCover: json['hasCover'] == true,
    coverUrl: '${json['coverUrl'] ?? ''}',
    hasPdf: json['hasPdf'] == true,
    hasEpub: json['hasEpub'] == true,
    readCount: (json['readCount'] as num?)?.toInt() ?? 0,
    description: '${json['description'] ?? ''}',
    descriptionFull: '${json['descriptionFull'] ?? json['description'] ?? ''}',
    publisher: '${json['publisher'] ?? ''}',
    isbn: '${json['isbn'] ?? ''}',
    published: json['published'] == true,
    access: '${json['access'] ?? 'member'}',
    koloniCode: '${json['koloniCode'] ?? ''}',
    percent: (json['percent'] as num?)?.toDouble() ?? 0,
    page: (json['page'] as num?)?.toInt() ?? 0,
    fileUrl: json['fileUrl'] is String ? json['fileUrl'] as String : null,
    source: '${json['source'] ?? ''}',
    sourceUrl: '${json['sourceUrl'] ?? ''}',
    license: '${json['license'] ?? ''}',
    licenseUrl: '${json['licenseUrl'] ?? ''}',
    ratingAvg: (json['ratingAvg'] as num?)?.toDouble() ?? 0,
    ratingCount: (json['ratingCount'] as num?)?.toInt() ?? 0,
    canDownload: json['canDownload'] == true,
    hasEntitlement: json['hasEntitlement'] == true,
    saleMode: '${json['saleMode'] ?? 'free'}',
    price: (json['price'] as num?)?.toDouble() ?? 0,
    isDigitalAsset: json['isDigitalAsset'] != false,
    entitlement: json['entitlement'] is Map
        ? PustakaEntitlement.fromJson(
            Map<String, dynamic>.from(json['entitlement'] as Map))
        : null,
    discussion: json['discussion'] is Map
        ? PustakaDiscussion.fromJson(
            Map<String, dynamic>.from(json['discussion'] as Map))
        : null,
    reviews: (json['reviews'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => PustakaReview.fromJson(Map<String, dynamic>.from(e)))
        .toList(),
    libraryLinks: ((json['libraryLinks'] ?? json['libraries']) as List? ?? const [])
        .whereType<Map>()
        .map((e) => PustakaLibraryLink.fromJson(Map<String, dynamic>.from(e)))
        .toList(),
    libraryNotes: '${json['libraryNotes'] ?? json['library_notes'] ?? ''}',
  );
}

class PustakaBookPage {
  final List<PustakaBook> books;
  final int total;
  final int offset;
  final int limit;

  const PustakaBookPage({
    required this.books,
    this.total = 0,
    this.offset = 0,
    this.limit = 0,
  });

  factory PustakaBookPage.fromJson(Map<String, dynamic> json) =>
      PustakaBookPage(
        books: (json['books'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => PustakaBook.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
        total: (json['total'] as num?)?.toInt() ?? 0,
        offset: (json['offset'] as num?)?.toInt() ?? 0,
        limit: (json['limit'] as num?)?.toInt() ?? 0,
      );
}
