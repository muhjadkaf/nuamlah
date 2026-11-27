import 'package:flutter_test/flutter_test.dart';

import 'package:namlah_shared/namlah_shared.dart';

void main() {
  test('CatalogProduct.fromJson mem-parse payload katalog', () {
    final product = CatalogProduct.fromJson({
      'odooId': 12,
      'name': 'Beras Rojolele 5kg',
      'code': 'BSL-5',
      'price': 72500,
      'formattedPrice': 'Rp 72.500',
      'category': 'Pangan',
      'uom': 'Kg',
      'stock': 96,
      'image': 'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ==',
      'storeName': 'Toko Berkah',
    });
    expect(product.odooId, 12);
    expect(product.name, 'Beras Rojolele 5kg');
    expect(product.price, 72500);
    expect(product.stock, 96);
  });

  test('CartItem lineTotal × qty dan serialisasi balik', () {
    final item = CartItem(odooId: 1, name: 'Keripik Pisang', price: 18000, storeName: 'Toko Berkah', uom: 'Pc', qty: 3);
    expect(item.lineTotal, 54000);
    final restored = CartItem.fromJson(item.toJson());
    expect(restored.qty, 3);
    expect(restored.price, 18000);
    expect(restored.storeName, 'Toko Berkah');
  });

  test('CashierSummary.fromJson mem-parse ringkasan riwayat', () {
    final summary = CashierSummary.fromJson({'todayCount': 2, 'todayTotal': 175000, 'countListed': 5, 'totalListed': 340000});
    expect(summary.todayCount, 2);
    expect(summary.todayTotal, 175000);
    expect(summary.countListed, 5);
  });

  test('rupiah memformat ribuan Indonesia', () {
    expect(rupiah(72500), 'Rp 72.500');
    expect(rupiah(1250000), 'Rp 1.250.000');
  });
}
