import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  sqfliteFfiInit();
  databaseFactory = databaseFactoryFfi;

  group('CatalogSnapshot', () {
    test('fromJson parse products & categories', () {
      final now = DateTime.now().toUtc();
      final snapshot = CatalogSnapshot.fromJson({
        'version': 1,
        'since': 0,
        'generatedAt': '${now.toIso8601String().replaceAll('+00:00', 'Z')}',
        'products': [
          {'id': 'product_1', 'odooId': 11, 'submissionId': 101, 'name': 'Beras 5kg', 'code': 'BR-5', 'price': 70000, 'formattedPrice': 'Rp 70.000', 'category': 'Sembako', 'uom': 'Sak', 'stock': 5, 'kind': 'koloni', 'koloniCode': 'koloni_kaliwates', 'storeName': 'Toko Koloni'},
          {'id': 'product_2', 'odooId': 12, 'submissionId': 102, 'name': 'Oatside 1L', 'code': 'JST-1', 'price': 48000, 'formattedPrice': 'Rp 48.000', 'category': 'Minuman', 'uom': 'Pouch', 'stock': 30, 'kind': 'jastip', 'storeName': 'Toko Harli'},
        ],
        'categories': {
          'tree': [
            {'name': 'Sembako', 'path': 'Sembako', 'count': 1, 'children': []},
            {'name': 'Minuman', 'path': 'Minuman', 'count': 1, 'children': []},
          ],
          'total': 2,
        },
      });
      expect(snapshot.products, hasLength(2));
      expect(snapshot.products.first.submissionId, 101);
      expect(snapshot.products.first.name, 'Beras 5kg');
      expect(snapshot.products.last.kind, 'jastip');
      expect(snapshot.categories.map((c) => c.name), containsAll(['Sembako', 'Minuman']));
      expect(snapshot.generatedAt, isNotNull);
    });
  });

  group('SnapshotStore', () {
    SnapshotStore? store;

    setUp(() async {
      // pakai database sementara bernama unik per test
      final name = 'test_snapshot_${DateTime.now().microsecondsSinceEpoch}.db';
      final dir = Directory.systemTemp;
      final path = '${dir.path}/$name';
      // sqflite_ffi bisa membuka path absolut; set via databaseName tidak mendukung absolut,
      // jadi gunakan databaseFactoryFfi dengan path absolut lewat openDatabase manual.
      store = SnapshotStore(databaseName: path);
    });

    tearDown(() async {
      await store?.clear();
      await store?.close();
      store = null;
    });

    test('replaceAll + read + count', () async {
      final snapshot = CatalogSnapshot.fromJson({
        'version': 1,
        'generatedAt': DateTime.now().toUtc().toIso8601String(),
        'products': [
          {'id': 'product_1', 'odooId': 1, 'submissionId': 1, 'name': 'Beras 5kg', 'code': 'BR-5', 'price': 70000, 'formattedPrice': 'Rp 70.000', 'category': 'Sembako', 'categoryPath': 'Sembako', 'uom': 'Sak', 'kind': 'koloni', 'koloniCode': 'koloni_kaliwates', 'storeName': 'Koloni'},
          {'id': 'product_2', 'odooId': 2, 'submissionId': 2, 'name': 'Oatside 1L', 'code': 'JST-1', 'price': 48000, 'formattedPrice': 'Rp 48.000', 'category': 'Minuman', 'categoryPath': 'Minuman / Minuman Susu', 'uom': 'Pouch', 'kind': 'jastip', 'storeName': 'Toko Harli'},
        ],
      });
      await store!.replaceAll(snapshot);
      expect(await store!.count(), 2);
      final all = await store!.read(limit: 10);
      expect(all, hasLength(2));
      final koloni = await store!.read(kind: 'koloni');
      expect(koloni.single.name, 'Beras 5kg');
      final search = await store!.read(q: 'Beras');
      expect(search.single.code, 'BR-5');
      final kategori = await store!.read(categoryPath: 'Minuman / Minuman Susu');
      expect(kategori.single.name, 'Oatside 1L');
      final at = await store!.generatedAt();
      expect(at, isNotNull);
      await store!.clear();
      expect(await store!.count(), 0);
    });
  });
}
