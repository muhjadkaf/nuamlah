import 'qr_resolve.dart';

/// Kartu identitas digital Semut — data dari `/api/identity/card` & `/api/identity/scan/<kode>`.
///
/// Backend yang menentukan [tier]; client tidak pernah boleh menganggap semua
/// field tersedia. Field opsional sengaja nullable/bernilai kosong untuk tier
/// tamu dan koloni lain.
class IdentityCardInfo {
  final String kind;
  final String code;
  final String url;
  final String status;
  final String tier;
  final String semutId;
  final String semutIdMasked;
  final String roleCode;
  final String roleLabel;
  final bool memberActive;

  final String nama;
  final String namaSapaan;
  final String koloniCode;
  final bool avatar;

  final String phone;
  final String email;
  final String address;

  final bool subscriptionActive;
  final String subscriptionLabel;

  final double walletBalance;
  final String walletBalanceDisplay;
  final String walletCardCode;

  /// Hanya dikirim backend untuk tier `ops|owner|admin`; null bila tidak ada.
  final List<QrTransaction>? transactions;

  const IdentityCardInfo({
    this.kind = 'identity',
    this.code = '',
    this.url = '',
    this.status = 'active',
    this.tier = 'public',
    this.semutId = '',
    this.semutIdMasked = '',
    this.roleCode = 'member',
    this.roleLabel = 'Semut Koloni',
    this.memberActive = false,
    this.nama = '',
    this.namaSapaan = '',
    this.koloniCode = '',
    this.avatar = false,
    this.phone = '',
    this.email = '',
    this.address = '',
    this.subscriptionActive = false,
    this.subscriptionLabel = '',
    this.walletBalance = 0,
    this.walletBalanceDisplay = '',
    this.walletCardCode = '',
    this.transactions,
  });

  bool get isOwner => tier == 'owner' || tier == 'admin';
  bool get canSeeBiodata => tier != 'public' && tier != 'other_colony';
  bool get canSeeWallet => isOwner || tier == 'ops';

  String get displayName =>
      namaSapaan.trim().isNotEmpty ? namaSapaan.trim() : nama.trim();
  String get visibleSemutId => canSeeBiodata ? semutId : semutIdMasked;
  String get statusLabel =>
      memberActive ? 'Anggota aktif' : 'Status tidak aktif';

  factory IdentityCardInfo.fromJson(Map<String, dynamic> json) {
    final subscription = json['subscription'];
    final wallet = json['wallet'];
    final subMap = subscription is Map
        ? Map<String, dynamic>.from(subscription)
        : const <String, dynamic>{};
    final walletMap = wallet is Map
        ? Map<String, dynamic>.from(wallet)
        : const <String, dynamic>{};
    final rawTransactions = json['transactions'];
    final transactions = rawTransactions is List
        ? rawTransactions
              .whereType<Map>()
              .map((e) => QrTransaction.fromJson(Map<String, dynamic>.from(e)))
              .toList()
        : null;
    return IdentityCardInfo(
      kind: '${json['kind'] ?? 'identity'}',
      code: '${json['code'] ?? ''}',
      url: '${json['url'] ?? ''}',
      status: '${json['status'] ?? 'active'}',
      tier: '${json['tier'] ?? 'public'}',
      semutId: '${json['semutId'] ?? ''}',
      semutIdMasked: '${json['semutIdMasked'] ?? ''}',
      roleCode: '${json['roleCode'] ?? 'member'}',
      roleLabel: '${json['roleLabel'] ?? 'Semut Koloni'}',
      memberActive: json['memberActive'] == true,
      nama: '${json['nama'] ?? ''}',
      namaSapaan: '${json['namaSapaan'] ?? ''}',
      koloniCode: '${json['koloniCode'] ?? ''}',
      avatar: json['avatar'] == true,
      phone: '${json['phone'] ?? ''}',
      email: '${json['email'] ?? ''}',
      address: '${json['address'] ?? ''}',
      subscriptionActive: subMap['active'] == true,
      subscriptionLabel: '${subMap['label'] ?? ''}',
      walletBalance: (walletMap['balance'] as num?)?.toDouble() ?? 0,
      walletBalanceDisplay: '${walletMap['balanceDisplay'] ?? ''}',
      walletCardCode: '${walletMap['cardCode'] ?? ''}',
      transactions: transactions,
    );
  }
}
