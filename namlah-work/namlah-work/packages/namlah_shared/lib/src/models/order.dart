/// Diekstrak dari app LokalMart/Namlah (sumber asli: models.dart app terkait).
/// Baris pesanan dari /api/orders/mine.
class CustomerOrder {
  final int id;
  final String name;
  final String dateOrder;
  final double amountTotal;
  final String state;
  final int items;
  final String note;

  const CustomerOrder({
    required this.id,
    required this.name,
    required this.dateOrder,
    required this.amountTotal,
    required this.state,
    required this.items,
    required this.note,
  });

  factory CustomerOrder.fromJson(Map<String, dynamic> json) => CustomerOrder(
        id: (json['id'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        dateOrder: '${json['dateOrder'] ?? ''}',
        amountTotal: (json['amountTotal'] as num?)?.toDouble() ?? 0,
        state: '${json['state'] ?? 'draft'}',
        items: (json['items'] as num?)?.toInt() ?? 0,
        note: '${json['customerNote'] ?? ''}',
      );
}

class CompareRow {
  final int odooId;
  final String name;
  final double price;
  final String storeName;
  final String storeKind;
  final bool inStock;
  final int matchScore;

  const CompareRow({
    required this.odooId,
    required this.name,
    required this.price,
    required this.storeName,
    required this.storeKind,
    required this.inStock,
    required this.matchScore,
  });

  factory CompareRow.fromJson(Map<String, dynamic> json) => CompareRow(
        odooId: (json['odooId'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? 'Produk'}',
        price: (json['price'] as num?)?.toDouble() ?? 0,
        storeName: '${json['storeName'] ?? 'Toko'}',
        storeKind: '${json['storeKind'] ?? 'lokalmart'}',
        inStock: json['inStock'] == true,
        matchScore: (json['sameNameScore'] as num?)?.toInt() ?? 0,
      );
}

class CompareResult {
  final List<CompareRow> matches;

  const CompareResult({this.matches = const []});

  factory CompareResult.fromJson(Map<String, dynamic> json) {
    final rows = (json['matches'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => CompareRow.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    return CompareResult(matches: rows);
  }
}

class CustomerSummary {
  final int count;
  final double total;
  final int waiting;
  final int done;

  const CustomerSummary({this.count = 0, this.total = 0, this.waiting = 0, this.done = 0});

  factory CustomerSummary.fromJson(Map<String, dynamic>? json) {
    if (json == null) return const CustomerSummary();
    double d(String key) => (json[key] as num?)?.toDouble() ?? 0;
    int i(String key) => (json[key] as num?)?.toInt() ?? 0;
    return CustomerSummary(count: i('count'), total: d('total'), waiting: i('waiting'), done: i('done'));
  }
}
