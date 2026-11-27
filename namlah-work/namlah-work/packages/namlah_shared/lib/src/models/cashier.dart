/// Diekstrak dari app LokalMart/Namlah (sumber asli: models.dart app terkait).
/// Pembeli tersimpan milik agen (tersimpan di server, scoped per semutId agen).
class Buyer {
  final int id;
  final String name;
  final String phone;
  final String address;

  const Buyer({required this.id, required this.name, this.phone = '', this.address = ''});

  factory Buyer.fromJson(Map<String, dynamic> json) => Buyer(
        id: (json['id'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        phone: '${json['phone'] ?? ''}',
        address: '${json['address'] ?? ''}',
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'name': name,
        'phone': phone,
        'address': address,
      };
}

/// Kontak yang bisa dikelola dari menu kasir: pembeli buatan agen ini
/// (`source='own'`) maupun kontak di bawah partner koloni (`source='koloni'`).
class KasirContact {
  final int id;
  final String name;
  final String phone;
  final String address;
  final String kind;
  final String semutId;
  final String source;
  final bool canEdit;

  /// Titik lokasi partner di peta (x_namlah_latitude / x_namlah_longitude).
  final double? latitude;
  final double? longitude;

  const KasirContact({
    required this.id,
    required this.name,
    this.phone = '',
    this.address = '',
    this.kind = 'contact',
    this.semutId = '',
    this.source = 'koloni',
    this.canEdit = true,
    this.latitude,
    this.longitude,
  });

  factory KasirContact.fromJson(Map<String, dynamic> json) => KasirContact(
        id: (json['id'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        phone: '${json['phone'] ?? ''}',
        address: '${json['address'] ?? ''}',
        kind: '${json['kind'] ?? 'contact'}',
        semutId: '${json['semutId'] ?? ''}',
        source: '${json['source'] ?? 'koloni'}',
        canEdit: json['canEdit'] != false,
        latitude: (json['latitude'] as num?)?.toDouble(),
        longitude: (json['longitude'] as num?)?.toDouble(),
      );

  bool get isOwn => source == 'own' || kind == 'buyer';
  bool get hasCoordinates => latitude != null && longitude != null;

  String get coordinateLabel => hasCoordinates
      ? '${latitude!.toStringAsFixed(6)}, ${longitude!.toStringAsFixed(6)}'
      : 'Belum ada titik lokasi';

  Map<String, dynamic> toJson() => {
        'id': id,
        'name': name,
        'phone': phone,
        'address': address,
        'latitude': latitude,
        'longitude': longitude,
      };
}

/// Hasil checkout kasir. `error == null` berarti sukses.
class CheckoutResult {
  final String? error;
  final int? saleOrderId;

  const CheckoutResult({this.error, this.saleOrderId});

  bool get ok => error == null;
}

/// QRIS dinamis dari InterActive (dibuat saat checkout dengan metode QRIS).
/// `content` adalah payload EMV yang dirender menjadi gambar QR di struk.
class QrisSnapshot {
  final String content;
  final String invoiceId;
  final String nmid;
  final String requestDate;
  final String expiresAt;
  final int amountRupiah;
  final String reference;

  const QrisSnapshot({
    required this.content,
    required this.invoiceId,
    this.nmid = '',
    this.requestDate = '',
    this.expiresAt = '',
    required this.amountRupiah,
    required this.reference,
  });
}

/// Hasil permintaan buat invoice QRIS ke superapp (/api/qris/create-invoice).
class QrisCreateResult {
  final QrisSnapshot? data;
  final String? error;
  const QrisCreateResult({this.data, this.error});
  bool get ok => data != null;
}

/// Hasil cek status pembayaran QRIS (/api/qris/check-status).
class QrisStatusResult {
  final bool paid;
  final String methodBy;
  final String customerName;
  final String? error;
  const QrisStatusResult({this.paid = false, this.methodBy = '', this.customerName = '', this.error});
}

/// Baris struk yang ditampilkan setelah checkout.
class ReceiptLine {
  final String name;
  final double basePrice;
  final double sellPrice;
  final int qty;

  const ReceiptLine({required this.name, required this.basePrice, required this.sellPrice, required this.qty});

  double get lineTotal => sellPrice * qty;
}

/// Snapshot transaksi untuk layar struk (dibuat sebelum keranjang dibersihkan).
class ReceiptSnapshot {
  final String agentName;
  final String semutId;
  final String koloniCode;
  final DateTime date;
  final int? saleOrderId;
  final List<ReceiptLine> lines;
  final String paymentMethod;
  final String note;
  final String buyerName;
  final String buyerPhone;
  final String buyerAddress;

  /// Terisi bila pembayaran = QRIS. Null bila QRIS tidak dibuat (nonaktif/gagal).
  final QrisSnapshot? qris;

  /// Pesan error bila pembuatan QRIS gagal; null bila sukses / bukan QRIS.
  final String? qrisError;

  const ReceiptSnapshot({
    required this.agentName,
    required this.semutId,
    required this.koloniCode,
    required this.date,
    required this.saleOrderId,
    required this.lines,
    required this.paymentMethod,
    required this.note,
    required this.buyerName,
    required this.buyerPhone,
    required this.buyerAddress,
    this.qris,
    this.qrisError,
  });

  double get total => lines.fold(0, (sum, line) => sum + line.lineTotal);
  int get itemCount => lines.fold(0, (sum, line) => sum + line.qty);
  double get totalMargin => lines.fold(0, (sum, line) => sum + (line.sellPrice - line.basePrice) * line.qty);
}

/// Baris order kasir dari /api/cashier/orders (Riwayat).
class CashierOrder {
  final int id;
  final String name;
  final String dateOrder;
  final double amountTotal;
  final String customerName;
  final int buyerId;
  final String note;
  final String planCode;

  const CashierOrder({
    required this.id,
    required this.name,
    required this.dateOrder,
    required this.amountTotal,
    required this.customerName,
    this.buyerId = 0,
    required this.note,
    required this.planCode,
  });

  factory CashierOrder.fromJson(Map<String, dynamic> json) => CashierOrder(
        id: (json['id'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        dateOrder: '${json['dateOrder'] ?? ''}',
        amountTotal: (json['amountTotal'] as num?)?.toDouble() ?? 0,
        customerName: '${json['customerName'] ?? 'Umum'}',
        buyerId: (json['buyerId'] as num?)?.toInt() ?? 0,
        note: '${json['note'] ?? ''}',
        planCode: '${json['planCode'] ?? ''}',
      );
}

class CashierSummary {
  final int todayCount;
  final double todayTotal;
  final int countListed;
  final double totalListed;

  const CashierSummary({this.todayCount = 0, this.todayTotal = 0, this.countListed = 0, this.totalListed = 0});

  factory CashierSummary.fromJson(Map<String, dynamic>? json) {
    if (json == null) return const CashierSummary();
    double d(String key) => (json[key] as num?)?.toDouble() ?? 0;
    int i(String key) => (json[key] as num?)?.toInt() ?? 0;
    return CashierSummary(todayCount: i('todayCount'), todayTotal: d('todayTotal'), countListed: i('countListed'), totalListed: d('totalListed'));
  }
}

/// Detail sale.order kasir dari `GET /api/cashier/orders/<id>` — dipakai untuk
/// membuka ulang struk dari tab Riwayat (parity dengan `/namlah/kasir/struk/<id>`).
class CashierOrderDetail {
  final int saleOrderId;
  final String name;
  final DateTime date;
  final String agentName;
  final String semutId;
  final String koloniCode;
  final String buyerName;
  final String buyerPhone;
  final String buyerAddress;
  final List<ReceiptLine> lines;
  final String paymentMethod;
  final String note;
  final double amountTotal;

  const CashierOrderDetail({
    required this.saleOrderId,
    required this.name,
    required this.date,
    required this.agentName,
    required this.semutId,
    required this.koloniCode,
    required this.buyerName,
    required this.buyerPhone,
    required this.buyerAddress,
    required this.lines,
    required this.paymentMethod,
    required this.note,
    required this.amountTotal,
  });

  factory CashierOrderDetail.fromJson(Map<String, dynamic> json) => CashierOrderDetail(
        saleOrderId: (json['saleOrderId'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        date: DateTime.tryParse('${json['date'] ?? ''}') ?? DateTime.now(),
        agentName: '${json['agentName'] ?? 'Agen'}',
        semutId: '${json['semutId'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        buyerName: '${json['buyerName'] ?? 'Umum'}',
        buyerPhone: '${json['buyerPhone'] ?? ''}',
        buyerAddress: '${json['buyerAddress'] ?? ''}',
        lines: (json['lines'] as List? ?? const [])
            .whereType<Map>()
            .map((e) {
              final m = Map<String, dynamic>.from(e);
              return ReceiptLine(
                name: '${m['name'] ?? ''}',
                basePrice: (m['basePrice'] as num?)?.toDouble() ?? 0,
                sellPrice: (m['sellPrice'] as num?)?.toDouble() ?? 0,
                qty: (m['qty'] as num?)?.toInt() ?? 0,
              );
            })
            .toList(),
        paymentMethod: '${json['paymentMethod'] ?? 'Tunai'}',
        note: '${json['note'] ?? ''}',
        amountTotal: (json['amountTotal'] as num?)?.toDouble() ?? 0,
      );

  ReceiptSnapshot toReceipt() => ReceiptSnapshot(
        agentName: agentName,
        semutId: semutId,
        koloniCode: koloniCode,
        date: date,
        saleOrderId: saleOrderId,
        lines: lines,
        paymentMethod: paymentMethod,
        note: note,
        buyerName: buyerName,
        buyerPhone: buyerPhone,
        buyerAddress: buyerAddress,
      );
}
