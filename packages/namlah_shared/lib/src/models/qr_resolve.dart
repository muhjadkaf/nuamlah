/// Hasil resolver QR terpadu — `GET /api/qr/resolve?code=...`.
///
/// Backend yang menentukan [tier], [actions], dan isi [entity] sesuai peran
/// pemindai. Klien tidak boleh menebak field yang tidak dikirim.
class QrResolveResult {
  final bool ok;
  final String code;
  final String identityType;
  final String identityKey;
  final String url;
  final String status;
  final String kind;
  final String title;
  final String tier;
  final Map<String, dynamic> entity;
  final List<String> actions;
  final String error;

  const QrResolveResult({
    this.ok = false,
    this.code = '',
    this.identityType = '',
    this.identityKey = '',
    this.url = '',
    this.status = '',
    this.kind = '',
    this.title = '',
    this.tier = 'public',
    this.entity = const <String, dynamic>{},
    this.actions = const <String>[],
    this.error = '',
  });

  bool get isRevoked => status == 'revoked';

  /// QR ditemukan dan masih bisa dipakai (revoked tidak dihitung ketemu).
  bool get isFound => ok && !isRevoked;

  String get semutId => '${entity['semutId'] ?? ''}';
  int get productId {
    final value = entity['productId'];
    if (value is num) return value.toInt();
    return int.tryParse('$value') ?? 0;
  }

  String get serial => '${entity['serial'] ?? ''}';

  factory QrResolveResult.fromJson(Map<String, dynamic> json) {
    final rawEntity = json['entity'];
    final actions = (json['actions'] as List? ?? const [])
        .where((e) => e != null)
        .map((e) => '$e')
        .where((e) => e.isNotEmpty)
        .toList();
    return QrResolveResult(
      ok: json['ok'] == true,
      code: '${json['code'] ?? ''}',
      identityType: '${json['identityType'] ?? ''}',
      identityKey: '${json['identityKey'] ?? ''}',
      url: '${json['url'] ?? ''}',
      status: '${json['status'] ?? ''}',
      kind: '${json['kind'] ?? ''}',
      title: '${json['title'] ?? ''}',
      tier: '${json['tier'] ?? 'public'}',
      entity: rawEntity is Map
          ? Map<String, dynamic>.from(rawEntity)
          : const <String, dynamic>{},
      actions: actions,
      error: '${json['error'] ?? ''}',
    );
  }
}

/// Satu baris transaksi pemilik QR (dari `/api/qr/<id>/transactions`
/// atau `card['transactions']` pada payload identitas).
class QrTransaction {
  final String name;
  final String date;
  final double amountTotal;
  final String state;
  final List<Map<String, dynamic>> lines;

  const QrTransaction({
    this.name = '',
    this.date = '',
    this.amountTotal = 0,
    this.state = '',
    this.lines = const <Map<String, dynamic>>[],
  });

  factory QrTransaction.fromJson(Map<String, dynamic> json) {
    final rawLines = json['lines'] ?? json['order_line'];
    final lines = (rawLines is List ? rawLines : const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
    return QrTransaction(
      name: '${json['name'] ?? ''}',
      date: '${json['date'] ?? json['date_order'] ?? ''}',
      amountTotal:
          ((json['amountTotal'] ?? json['amount_total']) as num?)?.toDouble() ??
          0,
      state: '${json['state'] ?? ''}',
      lines: lines,
    );
  }
}
