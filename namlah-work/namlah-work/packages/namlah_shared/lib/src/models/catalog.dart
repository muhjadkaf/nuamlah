/// Diekstrak & digabung dari app LokalMart/Namlah (models.dart per app).
/// Produk katalog dari /api/catalog/products (superset LokalMart + Namlah).
/// - `availableCities`: label kota jastip (LokalMart)
/// - `categoryPath`, `koloniCode`, `storeLat`, `storeLng`: katalog Namlah
class CatalogProduct {
  final String id;
  final int odooId;
  final String name;
  final String code;
  final double price;
  final String formattedPrice;
  final String category;
  final String categoryPath;
  final String koloniCode;
  final String uom;
  final int? stock;
  final String? image;
  final String storeName;
  final double? storeLat;
  final double? storeLng;
  final String kind;

  /// id submission Odoo (untuk aksi backend, mis. pindah produk antar katalog).
  final int submissionId;

  /// Daftar nama kota/kabupaten tempat produk jastip tersedia (dari tag kota produk).
  /// Kosong untuk produk LokalMart biasa atau produk jastip tanpa tag kota.
  final List<String> availableCities;

  const CatalogProduct({
    this.id = '',
    required this.odooId,
    this.submissionId = 0,
    required this.name,
    required this.code,
    required this.price,
    required this.formattedPrice,
    required this.category,
    this.categoryPath = '',
    this.koloniCode = '',
    required this.uom,
    this.stock,
    this.image,
    required this.storeName,
    this.storeLat,
    this.storeLng,
    this.kind = 'koloni',
    this.availableCities = const [],
  });

  factory CatalogProduct.fromJson(Map<String, dynamic> json) {
    final odooId = (json['odooId'] as num?)?.toInt() ?? int.tryParse('${json['odooId'] ?? ''}') ?? 0;
    return CatalogProduct(
      id: '${json['id'] ?? json['odooId'] ?? odooId}',
      odooId: odooId,
      submissionId: (json['submissionId'] as num?)?.toInt() ?? 0,
      name: '${json['name'] ?? 'Produk'}',
      code: '${json['code'] ?? ''}',
      price: (json['price'] as num?)?.toDouble() ?? 0,
      formattedPrice: '${json['formattedPrice'] ?? ''}',
      category: '${json['category'] ?? 'Produk LokalMart'}',
      categoryPath: '${json['categoryPath'] ?? ''}',
      koloniCode: '${json['koloniCode'] ?? ''}',
      uom: '${json['uom'] ?? 'Pc'}',
      stock: json['stock'] is num ? (json['stock'] as num).toInt() : null,
      image: json['image'] is String && (json['image'] as String).isNotEmpty ? json['image'] as String : null,
      storeName: '${json['storeName'] ?? ''}',
      storeLat: json['storeLat'] is num ? (json['storeLat'] as num).toDouble() : null,
      storeLng: json['storeLng'] is num ? (json['storeLng'] as num).toDouble() : null,
      kind: '${json['kind'] ?? 'koloni'}',
      availableCities: (json['availableCities'] as List? ?? const []).whereType<String>().map((e) => e.trim()).where((e) => e.isNotEmpty).toList(),
    );
  }

  /// Label ringkas: "Tersedia di: Jember, Malang (+3)".
  String get availableCitiesLabel {
    final cities = availableCities.where((c) => c.trim().isNotEmpty).toList();
    if (cities.isEmpty) return '';
    final visible = cities.take(2).join(', ');
    final extra = cities.length - 2;
    return 'Tersedia di: $visible${extra > 0 ? ' (+$extra)' : ''}';
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'odooId': odooId,
        'submissionId': submissionId,
        'name': name,
        'code': code,
        'price': price,
        'formattedPrice': formattedPrice,
        'category': category,
        'categoryPath': categoryPath,
        'koloniCode': koloniCode,
        'uom': uom,
        'stock': stock,
        'image': image,
        'storeName': storeName,
        'storeLat': storeLat,
        'storeLng': storeLng,
        'availableCities': availableCities,
      };
}

/// Item keranjang belanja.
/// `price` = harga katalog (modal), `sellPrice` = harga jual agen (bisa dinaikkan).
class CartItem {
  final int odooId;
  final String name;
  final double price;
  double? sellPrice;
  final String? image;
  final String storeName;
  final String uom;
  final List<String> availableCities;
  int qty;

  CartItem({
    required this.odooId,
    required this.name,
    required this.price,
    this.sellPrice,
    this.image,
    required this.storeName,
    required this.uom,
    this.availableCities = const [],
    this.qty = 1,
  });

  /// Harga yang dipakai pembeli bayar (harga agen bila diset, jika tidak harga katalog).
  double get effectiveSellPrice => sellPrice ?? price;
  bool get hasMarkup => (sellPrice ?? price) > price;
  double get margin => effectiveSellPrice - price;

  Map<String, dynamic> toJson() => {
        'odooId': odooId,
        'name': name,
        'price': price,
        'sellPrice': sellPrice,
        'image': image,
        'storeName': storeName,
        'uom': uom,
        'availableCities': availableCities,
        'qty': qty,
      };

  factory CartItem.fromJson(Map<String, dynamic> json) => CartItem(
        odooId: (json['odooId'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        price: (json['price'] as num?)?.toDouble() ?? 0,
        sellPrice: (json['sellPrice'] as num?)?.toDouble(),
        image: json['image'] is String ? json['image'] as String : null,
        storeName: '${json['storeName'] ?? ''}',
        uom: '${json['uom'] ?? 'Pc'}',
        availableCities: (json['availableCities'] as List? ?? const []).whereType<String>().map((e) => e.trim()).where((e) => e.isNotEmpty).toList(),
        qty: (json['qty'] as num?)?.toInt() ?? 1,
      );

  double get lineTotal => effectiveSellPrice * qty;
}

/// Kategori katalog + jumlah produk (dari read_group Odoo).
class CatalogCategory {
  final String name;
  final int count;

  const CatalogCategory({required this.name, required this.count});

  factory CatalogCategory.fromJson(Map<String, dynamic> json) => CatalogCategory(
        name: '${json['name'] ?? ''}',
        count: (json['count'] as num?)?.toInt() ?? 0,
      );

  Map<String, dynamic> toJson() => {'name': name, 'count': count};
}

/// Satu halaman katalog (paginasi server-side + daftar kategori).
class CatalogPage {
  final List<CatalogProduct> products;
  final int total;
  final bool hasMore;
  final List<CatalogCategory> categories;

  const CatalogPage({
    required this.products,
    required this.total,
    required this.hasMore,
    required this.categories,
  });

  factory CatalogPage.fromJson(Map<String, dynamic> json) => CatalogPage(
        products: (json['products'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => CatalogProduct.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
        total: (json['total'] as num?)?.toInt() ?? 0,
        hasMore: json['hasMore'] == true,
        categories: (json['categories'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => CatalogCategory.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
      );
}
