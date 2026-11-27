import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:namlah/cart.dart';
import 'package:namlah/models.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  group('CartStore', () {
    test('add menumpuk qty item yang sama dan urutan item stabil', () async {
      final cart = CartStore();
      await cart.add(odooId: 7, name: 'Keripik', price: 12000, qty: 2);
      await cart.add(odooId: 3, name: 'Kopi', price: 8000, qty: 1);
      await cart.add(odooId: 7, name: 'Keripik', price: 12000, qty: 1);
      expect(cart.count, 4);
      expect(cart.items.map((i) => i.odooId), [7, 3]);
      expect(cart.items.first.qty, 3);
      expect(cart.total, 44000);
    });

    test('setQty <= 0 menghapus item', () async {
      final cart = CartStore();
      await cart.add(odooId: 7, name: 'Keripik', price: 12000, qty: 2);
      await cart.setQty(7, 0);
      expect(cart.items, isEmpty);
    });
  });

  group('models', () {
    test('NamlahProduct.fromJson mem-parse payload katalog Odoo', () {
      final product = NamlahProduct.fromJson({
        'id': 'product_12',
        'odooId': 12,
        'name': 'Beras Rojolele 5kg',
        'code': 'BSL-5',
        'price': 72500,
        'formattedPrice': 'Rp72.500',
        'category': 'Pangan',
        'storeName': 'Tani Kaliwates',
        'image': null,
      });
      expect(product.odooId, 12);
      expect(product.category, 'Pangan');
    });

    test('decodeDataUri menolak string bukan data-uri', () {
      expect(decodeDataUri('https://example.com/x.jpg'), isNull);
      expect(decodeDataUri('data:image/jpeg;base64,@@@'), isNull);
      expect(decodeDataUri(null), isNull);
    });

    test('roleLabel memetakan kode role ke label Indonesia', () {
      expect(roleLabel('admin'), 'Administrator');
      expect(roleLabel('surveyor'), 'Surveyor');
      expect(roleLabel('umkm'), 'UMKM');
      expect(roleLabel('ojek'), 'Ojek');
      expect(roleLabel('angkot'), 'Angkot');
      expect(roleLabel('kereta'), 'Kereta');
      expect(roleLabel('member'), 'Semut Koloni');
      expect(roleLabel(null), 'Semut Koloni');
    });
  });
}
