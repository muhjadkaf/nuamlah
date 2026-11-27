import 'package:flutter_test/flutter_test.dart';

import 'package:namlah_shared/namlah_shared.dart';

void main() {
  test('OwnStore.fromJson mem-parse profil & statistik', () {
    final store = OwnStore.fromJson({
      'partnerId': 2015,
      'koloniCode': 'koloni_kaliwates',
      'name': 'Koloni Kecamatan Kaliwates',
      'phone': '+6281234567890',
      'street': 'Jl. Mega Koloni',
      'openHours': '08.00-21.00',
      'storeDescription': 'Toko sembako',
      'latitude': -8.171,
      'longitude': 113.7,
      'locationSource': 'app_gps',
      'locationUpdatedAt': '2026-11-09 10:00:00',
      'image': null,
      'stats': {'total': 12, 'forSale': 10, 'mapOnly': 2},
    });
    expect(store.partnerId, 2015);
    expect(store.koloniCode, 'koloni_kaliwates');
    expect(store.hasLocation, isTrue);
    expect(store.stats.forSale, 10);
    expect(store.stats.mapOnly, 2);
  });

  test('StoreProduct.fromJson mem-parse baris produk', () {
    final p = StoreProduct.fromJson({
      'submissionId': 42,
      'productId': 900,
      'name': 'Keripik Pisang',
      'sku': 'LM-001',
      'price': 18000,
      'uom': 'PCS',
      'status': 'published',
      'sellOnLokalmart': false,
      'image': 'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ==',
    });
    expect(p.submissionId, 42);
    expect(p.sellOnLokalmart, isFalse);
    expect(p.price, 18000);
  });

  test('rupiah memformat ribuan Indonesia', () {
    expect(rupiah(18000), 'Rp 18.000');
    expect(rupiah(1250000), 'Rp 1.250.000');
  });
}
