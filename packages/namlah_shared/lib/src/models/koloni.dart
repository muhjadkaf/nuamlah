/// Diekstrak dari app LokalMart/Namlah (sumber asli: models.dart app terkait).
import 'text_utils.dart';
import 'dart:typed_data';
import 'dart:math' as math;

export 'package:namlah_shared/namlah_shared.dart' show SessionIdentity;

/// Koloni kota (departemen LokalMart) — hasil deteksi lokasi pengguna.
class CityKoloni {
  final String code;
  final String city;
  final String province;
  final double latitude;
  final double longitude;

  const CityKoloni({
    required this.code,
    required this.city,
    required this.province,
    required this.latitude,
    required this.longitude,
  });

  factory CityKoloni.fromJson(Map<String, dynamic> json) => CityKoloni(
    code: '${json['code'] ?? ''}',
    city: '${json['city'] ?? json['name'] ?? ''}',
    province: '${json['province'] ?? ''}',
    latitude: (json['latitude'] as num?)?.toDouble() ?? 0,
    longitude: (json['longitude'] as num?)?.toDouble() ?? 0,
  );

  /// Taruhan belanja: kota mana pun (koloni kota atau sub-koloni).
  String get displayName {
    if (code.startsWith('koloni_kota_')) return 'LokalMart $city';
    return city;
  }

  /// Kode sub-koloni/kota yang dipakai untuk scope katalog.
  /// Kota Jember sengaja belanja dari katalog Mega (PT LokalKaryaBakti) sampai
  /// koloni kota Jember terisi produknya; sub-koloni belanja dari dirinya sendiri.
  String get shoppingKoloniCode {
    const megaScopeCities = {'koloni_kota_jember': 'mega_lokalkaryabakti'};
    return megaScopeCities[code] ?? code;
  }

  String get label => displayName;

  double distanceKm(double lat, double lng) {
    const earthRadiusKm = 6371.0;
    final dLat = _rad(lat - latitude);
    final dLng = _rad(lng - longitude);
    final a =
        (1 - math.cos(dLat)) / 2 +
        math.cos(_rad(latitude)) *
            math.cos(_rad(lat)) *
            (1 - math.cos(dLng)) /
            2;
    return earthRadiusKm * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a));
  }

  static double _rad(double deg) => deg * 3.141592653589793 / 180;
}

/// Satu koloni yang dapat digabungi (`GET /api/colonies`).
class ColonyOption {
  final int id;
  final String name;
  final String koloniCode;
  const ColonyOption({
    required this.id,
    required this.name,
    required this.koloniCode,
  });

  factory ColonyOption.fromJson(Map<String, dynamic> json) => ColonyOption(
    id: (json['id'] as num?)?.toInt() ?? 0,
    name: '${json['name'] ?? ''}',
    koloniCode: '${json['koloniCode'] ?? ''}',
  );
}

/// Satu halaman daftar koloni (pencarian + paginasi).
class ColonyPage {
  final List<ColonyOption> colonies;
  final int total;
  final int offset;
  final bool hasMore;

  const ColonyPage({
    required this.colonies,
    required this.total,
    required this.offset,
    required this.hasMore,
  });
}

/// Koloni member terdaftar (`GET /api/koloni/members`) — admin/Ratu.
class KoloniMember {
  final int membershipId;
  final int partnerId;
  final String name;
  final String semutId;
  final String phone;
  final String kind;
  final String role;
  final double? latitude;
  final double? longitude;
  final bool active;

  const KoloniMember({
    required this.membershipId,
    required this.partnerId,
    required this.name,
    required this.semutId,
    required this.phone,
    required this.kind,
    required this.role,
    required this.latitude,
    required this.longitude,
    required this.active,
  });

  factory KoloniMember.fromJson(Map<String, dynamic> json) => KoloniMember(
    membershipId:
        (json['membershipId'] as num?)?.toInt() ??
        (json['membership_id'] as num?)?.toInt() ??
        0,
    partnerId: (json['partnerId'] as num?)?.toInt() ?? 0,
    name: '${json['name'] ?? ''}',
    semutId: '${json['semutId'] ?? ''}',
    phone: '${json['phone'] ?? ''}',
    kind: '${json['kind'] ?? ''}',
    role: '${json['role'] ?? ''}',
    latitude: (json['latitude'] as num?)?.toDouble(),
    longitude: (json['longitude'] as num?)?.toDouble(),
    active: json['active'] != false,
  );
}

/// Detail satu koloni — Ratu/admin.
class KoloniDetail {
  final String name;
  final String semutId;
  final String phone;
  final String ratuName;
  final String ratuSemutId;
  final List<KoloniMember> members;
  final Map<String, int> byKind;
  final int total;

  const KoloniDetail({
    required this.name,
    required this.semutId,
    required this.phone,
    required this.ratuName,
    required this.ratuSemutId,
    required this.members,
    required this.byKind,
    required this.total,
  });

  factory KoloniDetail.fromJson(Map<String, dynamic> json) {
    final koloni = (json['koloni'] as Map?) ?? const {};
    final ratu = (json['ratu'] as Map?) ?? const {};
    return KoloniDetail(
      name: '${koloni['name'] ?? ''}',
      semutId: '${koloni['semutId'] ?? ''}',
      phone: '${koloni['phone'] ?? ''}',
      ratuName: '${ratu['name'] ?? ''}',
      ratuSemutId: '${ratu['semutId'] ?? ''}',
      members: (json['members'] as List? ?? const [])
          .whereType<Map>()
          .map((m) => KoloniMember.fromJson(Map<String, dynamic>.from(m)))
          .toList(),
      byKind: Map<String, int>.from((json['byKind'] as Map?) ?? const {}),
      total: (json['total'] as num?)?.toInt() ?? 0,
    );
  }
}

/// Pengajuan produk dari `x_namlah.product.submission` (lillian API submissions).
class ProductSubmission {
  final int id;
  final String name;
  final String barcode;
  final String sku;
  final String category;
  final double price;
  final String uom;
  final String notes;
  final String? image;
  final int? productId;
  final int? storePartnerId;
  final String storeName;
  final String koloniCode;
  final String kind;
  final String status;
  final String rejectionReason;
  final String submittedByName;
  final String createdAt;
  final bool barcodeMatch;
  final String linkedProductName;

  /// Koin barang bekas: jual / gratis / pinjam.
  final String tawaran;
  final double pinjamDeposit;
  final String? pinjamDueDate;

  const ProductSubmission({
    required this.id,
    required this.name,
    required this.barcode,
    required this.sku,
    required this.category,
    required this.price,
    required this.uom,
    required this.notes,
    required this.image,
    required this.productId,
    required this.storePartnerId,
    required this.storeName,
    required this.koloniCode,
    required this.kind,
    required this.status,
    required this.rejectionReason,
    required this.submittedByName,
    required this.createdAt,
    this.barcodeMatch = false,
    this.linkedProductName = '',
    this.tawaran = 'jual',
    this.pinjamDeposit = 0,
    this.pinjamDueDate,
  });

  factory ProductSubmission.fromJson(Map<String, dynamic> json) =>
      ProductSubmission(
        id: (json['id'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        barcode: '${json['barcode'] ?? ''}',
        sku: '${json['sku'] ?? ''}',
        category: '${json['category'] ?? ''}',
        price: (json['price'] as num?)?.toDouble() ?? 0,
        uom: '${json['uom'] ?? 'Unit'}',
        notes: '${json['notes'] ?? ''}',
        image: json['image'] is String && (json['image'] as String).isNotEmpty
            ? json['image'] as String
            : null,
        productId: (json['productId'] as num?)?.toInt(),
        storePartnerId: (json['storePartnerId'] as num?)?.toInt(),
        storeName: '${json['storeName'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        kind: '${json['kind'] ?? 'umkm'}',
        status: '${json['status'] ?? 'pending'}',
        rejectionReason: '${json['rejectionReason'] ?? ''}',
        submittedByName: '${json['submittedByName'] ?? ''}',
        createdAt: '${json['createdAt'] ?? ''}',
        barcodeMatch: json['barcodeMatch'] == true,
        linkedProductName: '${json['linkedProductName'] ?? ''}',
        tawaran: '${json['tawaran'] ?? 'jual'}',
        pinjamDeposit: (json['pinjamDeposit'] as num?)?.toDouble() ?? 0,
        pinjamDueDate:
            json['pinjamDueDate'] is String &&
                (json['pinjamDueDate'] as String).isNotEmpty
            ? json['pinjamDueDate'] as String
            : null,
      );

  Uint8List? imageBytes() => decodeDataUri(image);
}

/// Node jaringan koloni (`GET /api/koloni/network`).
class KoloniNetworkNode {
  final int odooId;
  final String name;
  final String koloniCode;
  final bool isMe;
  final bool isMega;
  final bool linked;
  final String? pending;
  final int? linkId;

  const KoloniNetworkNode({
    required this.odooId,
    required this.name,
    required this.koloniCode,
    required this.isMe,
    required this.isMega,
    required this.linked,
    required this.pending,
    required this.linkId,
  });

  factory KoloniNetworkNode.fromJson(Map<String, dynamic> json) =>
      KoloniNetworkNode(
        odooId: (json['odooId'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        isMe: json['isMe'] == true,
        isMega: json['isMega'] == true,
        linked: json['linked'] == true,
        pending: json['pending'] is String ? json['pending'] as String : null,
        linkId: (json['linkId'] as num?)?.toInt(),
      );
}

/// Baris keterkaitan antar-koloni.
class KoloniLinkRow {
  final int id;
  final String fromCode;
  final String toCode;
  final String message;
  final String status;
  final String fromPartnerName;
  final String toPartnerName;
  final String rejectionReason;
  final String createdAt;
  final String direction;

  const KoloniLinkRow({
    required this.id,
    required this.fromCode,
    required this.toCode,
    required this.message,
    required this.status,
    required this.fromPartnerName,
    required this.toPartnerName,
    required this.rejectionReason,
    required this.createdAt,
    required this.direction,
  });

  factory KoloniLinkRow.fromJson(Map<String, dynamic> json) => KoloniLinkRow(
    id: (json['id'] as num?)?.toInt() ?? 0,
    fromCode: '${json['fromCode'] ?? ''}',
    toCode: '${json['toCode'] ?? ''}',
    message: '${json['message'] ?? ''}',
    status: '${json['status'] ?? 'proposed'}',
    fromPartnerName: '${json['fromPartnerName'] ?? ''}',
    toPartnerName: '${json['toPartnerName'] ?? ''}',
    rejectionReason: '${json['rejectionReason'] ?? ''}',
    createdAt: '${json['createdAt'] ?? ''}',
    direction: '${json['direction'] ?? 'outgoing'}',
  );
}

/// Kandidat kurasi Mega (`GET /api/koloni/mega-picks`).
class MegaCandidate {
  final int submissionId;
  final int productId;
  final String name;
  final double price;
  final String formattedPrice;
  final String? image;
  final String storeName;
  final String sourceKoloniCode;
  final bool curated;

  const MegaCandidate({
    required this.submissionId,
    required this.productId,
    required this.name,
    required this.price,
    required this.formattedPrice,
    required this.image,
    required this.storeName,
    required this.sourceKoloniCode,
    required this.curated,
  });

  factory MegaCandidate.fromJson(Map<String, dynamic> json) => MegaCandidate(
    submissionId: (json['submissionId'] as num?)?.toInt() ?? 0,
    productId: (json['productId'] as num?)?.toInt() ?? 0,
    name: '${json['name'] ?? ''}',
    price: (json['price'] as num?)?.toDouble() ?? 0,
    formattedPrice: '${json['formattedPrice'] ?? ''}',
    image: json['image'] is String && (json['image'] as String).isNotEmpty
        ? json['image'] as String
        : null,
    storeName: '${json['storeName'] ?? ''}',
    sourceKoloniCode: '${json['sourceKoloniCode'] ?? ''}',
    curated: json['curated'] == true,
  );
}
