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
    expect(product.price, 72500);
    expect(product.formattedPrice, 'Rp 72.500');
  });

  test('CartItem lineTotal × qty dan serialisasi balik', () {
    final item = CartItem(odooId: 1, name: 'Keripik Pisang', price: 18000, storeName: 'Toko Berkah', uom: 'Pc', qty: 4);
    expect(item.lineTotal, 72000);
    final restored = CartItem.fromJson(item.toJson());
    expect(restored.qty, 4);
    expect(restored.name, 'Keripik Pisang');
  });

  test('CustomerSummary.fromJson mem-parse ringkasan pesanan', () {
    final summary = CustomerSummary.fromJson({'count': 3, 'total': 250000, 'waiting': 1, 'done': 2});
    expect(summary.count, 3);
    expect(summary.total, 250000);
    expect(summary.waiting, 1);
  });

  test('rupiah memformat ribuan Indonesia', () {
    expect(rupiah(72500), 'Rp 72.500');
    expect(rupiah(1000000), 'Rp 1.000.000');
  });

  test('CustomerOrder.fromJson mem-parse baris pesanan', () {
    final order = CustomerOrder.fromJson({
      'id': 99,
      'name': 'SO00081',
      'dateOrder': '2026-11-07 16:05:52',
      'amountTotal': 125000,
      'state': 'sale',
      'items': 2,
      'customerNote': 'Pembayaran: Tunai',
    });
    expect(order.id, 99);
    expect(order.amountTotal, 125000);
    expect(order.state, 'sale');
  });
}
