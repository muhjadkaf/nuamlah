/// Diekstrak dari namlah-customer/offline.dart (hanya model; OfflineSync ada di offline_sync.dart).
class QueuedLine {
  const QueuedLine({
    required this.productId,
    required this.name,
    required this.price,
    required this.qty,
    this.image,
    this.uom = 'PCS',
    this.storeName = '',
  });

  final int productId;
  final String name;
  final double price;
  final int qty;
  final String? image;
  final String uom;
  final String storeName;

  double get lineTotal => price * qty;

  factory QueuedLine.fromJson(Map<String, dynamic> json) => QueuedLine(
        productId: (json['productId'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        price: (json['price'] as num?)?.toDouble() ?? 0,
        qty: (json['qty'] as num?)?.toInt() ?? 1,
        image: json['image'] is String ? json['image'] as String : null,
        uom: '${json['uom'] ?? 'PCS'}',
        storeName: '${json['storeName'] ?? ''}',
      );

  Map<String, dynamic> toJson() => {
        'productId': productId,
        'name': name,
        'price': price,
        'qty': qty,
        'image': image,
        'uom': uom,
        'storeName': storeName,
      };
}

class QueuedOrder {
  const QueuedOrder({
    required this.id,
    required this.createdAt,
    required this.delivery,
    required this.shipName,
    required this.shipPhone,
    required this.shipAddress,
    required this.note,
    required this.paymentMethod,
    required this.lines,
    required this.total,
  });

  final String id;
  final int createdAt;
  final bool delivery;
  final String shipName;
  final String shipPhone;
  final String shipAddress;
  final String note;
  final String paymentMethod;
  final List<QueuedLine> lines;
  final double total;

  int get totalQty => lines.fold(0, (sum, line) => sum + line.qty);

  factory QueuedOrder.fromJson(Map<String, dynamic> json) => QueuedOrder(
        id: '${json['id'] ?? ''}',
        createdAt: (json['createdAt'] as num?)?.toInt() ?? 0,
        delivery: json['delivery'] == true,
        shipName: '${json['shipName'] ?? ''}',
        shipPhone: '${json['shipPhone'] ?? ''}',
        shipAddress: '${json['shipAddress'] ?? ''}',
        note: '${json['note'] ?? ''}',
        paymentMethod: '${json['paymentMethod'] ?? 'Tunai'}',
        lines: (json['lines'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => QueuedLine.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
        total: (json['total'] as num?)?.toDouble() ?? 0,
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'createdAt': createdAt,
        'delivery': delivery,
        'shipName': shipName,
        'shipPhone': shipPhone,
        'shipAddress': shipAddress,
        'note': note,
        'paymentMethod': paymentMethod,
        'lines': lines.map((line) => line.toJson()).toList(),
        'total': total,
      };
}
