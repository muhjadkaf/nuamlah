import 'dart:convert';

import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';

import 'catalog_snapshot.dart';
import '../models/catalog.dart';

/// Penyimpanan katalog LokalMart untuk mode offline.
///
/// Tabel `products` menyimpan JSON produk apa adanya (`CatalogProduct.toJson`)
/// plus kolom index untuk pencarian cepat di jam 05.00 tanpa jaringan.
/// `meta` menyimpan waktu snapshot terakhir.
class SnapshotStore {
  SnapshotStore({String? databaseName}) : _databaseName = databaseName ?? _defaultDbName;

  static const _defaultDbName = 'lokalmart_snapshot.db';
  static const schemaVersion = 1;

  final String _databaseName;
  Database? _db;

  /// Lokasi dirujuk di doc — untuk test/override (jangan panggil sendiri).
  String get databaseName => _databaseName;

  Future<Database> get database async {
    if (_db != null) return _db!;
    String? pathOverride;
    try {
      final dir = await getApplicationDocumentsDirectory();
      pathOverride = dir.path;
    } catch (_) {/* non-Android / test tanpa path_provider */}
    final dbPath = pathOverride != null ? p.join(pathOverride, _databaseName) : _databaseName;
    _db = await openDatabase(
      dbPath,
      version: schemaVersion,
      onCreate: (db, version) async {
        final batch = db.batch();
        batch.execute('''
          CREATE TABLE products(
            submissionId INTEGER PRIMARY KEY,
            json TEXT NOT NULL,
            name TEXT NOT NULL DEFAULT '',
            code TEXT NOT NULL DEFAULT '',
            kind TEXT NOT NULL DEFAULT '',
            koloniCode TEXT NOT NULL DEFAULT '',
            categoryPath TEXT NOT NULL DEFAULT '',
            price REAL NOT NULL DEFAULT 0
          )
        ''');
        batch.execute('CREATE INDEX IF NOT EXISTS idx_products_name ON products(name COLLATE NOCASE)');
        batch.execute('CREATE INDEX IF NOT EXISTS idx_products_kind ON products(kind)');
        batch.execute('CREATE INDEX IF NOT EXISTS idx_products_koloni ON products(koloniCode)');
        batch.execute('CREATE INDEX IF NOT EXISTS idx_products_category ON products(categoryPath)');
        batch.execute('CREATE INDEX IF NOT EXISTS idx_products_code ON products(code)');
        batch.execute('''
          CREATE TABLE meta(
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
          )
        ''');
        await batch.commit(noResult: true);
      },
    );
    return _db!;
  }

  Future<void> replaceAll(CatalogSnapshot snapshot) async {
    final db = await database;
    final batch = db.batch();
    if (snapshot.since == 0) {
      batch.delete('products');
    }
    for (final product in snapshot.products) {
      batch.insert(
        'products',
        {
          'submissionId': product.submissionId != 0 ? product.submissionId : product.odooId,
          'json': jsonEncode(product.toJson()),
          'name': product.name,
          'code': product.code,
          'kind': product.kind,
          'koloniCode': product.koloniCode,
          'categoryPath': product.categoryPath,
          'price': product.price,
        },
        conflictAlgorithm: ConflictAlgorithm.replace,
      );
    }
    for (final entry in <String, String>{
      'generatedAt': snapshot.generatedAt?.toUtc().toIso8601String() ?? '',
      'version': '${snapshot.version}',
      'count': '${snapshot.products.length}',
    }.entries) {
      batch.insert('meta', {'key': entry.key, 'value': entry.value}, conflictAlgorithm: ConflictAlgorithm.replace);
    }
    await batch.commit(noResult: true);
  }

  Future<DateTime?> generatedAt() async {
    final db = await database;
    final rows = await db.query('meta', columns: ['value'], where: 'key = ?', whereArgs: ['generatedAt'], limit: 1);
    if (rows.isEmpty) return null;
    final raw = '${rows.first['value'] ?? ''}'.trim();
    return raw.isEmpty ? null : DateTime.tryParse(raw);
  }

  Future<int> count() async {
    final db = await database;
    final rows = await db.rawQuery('SELECT COUNT(*) AS c FROM products');
    return (rows.first['c'] as int?) ?? 0;
  }

  /// Pencarian untuk katalog offline. Semua argumen dikosongkan = ambil teratas `limit`.
  Future<List<CatalogProduct>> read({
    String? q,
    String? kind,
    String? koloniCode,
    String? categoryPath,
    int limit = 24,
    int offset = 0,
  }) async {
    final db = await database;
    final clauses = <String>[];
    final args = <Object?>[];
    final query = (q ?? '').trim();
    if (query.isNotEmpty) {
      clauses.add('(name LIKE ? OR code LIKE ?)');
      args.addAll(['%$query%', '%$query%']);
    }
    if (kind != null && kind.trim().isNotEmpty) {
      clauses.add('kind = ?');
      args.add(kind.trim());
    }
    if (koloniCode != null && koloniCode.trim().isNotEmpty) {
      clauses.add('koloniCode = ?');
      args.add(koloniCode.trim());
    }
    if (categoryPath != null && categoryPath.trim().isNotEmpty) {
      clauses.add('categoryPath = ?');
      args.add(categoryPath.trim());
    }
    final where = clauses.isEmpty ? '' : 'WHERE ${clauses.join(' AND ')}';
    final rows = await db.rawQuery('SELECT json FROM products $where ORDER BY submissionId DESC LIMIT ? OFFSET ?', [...args, limit, offset]);
    return rows
        .map((row) => CatalogProduct.fromJson(Map<String, dynamic>.from(jsonDecode('${row['json'] ?? '{}'}') as Map)))
        .toList(growable: false);
  }

  /// Sisa umur data = selisih `generatedAt` dengan sekarang (untuk lencana "data <jam>").
  Future<Duration?> age() async {
    final at = await generatedAt();
    return at == null ? null : DateTime.now().toUtc().difference(at);
  }

  Future<void> clear() async {
    final db = await database;
    await db.transaction((txn) async {
      await txn.delete('products');
      await txn.delete('meta');
    });
  }

  Future<void> close() async {
    final db = _db;
    if (db != null) {
      await db.close();
      _db = null;
    }
  }
}
