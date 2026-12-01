import 'dart:convert';
import 'package:namlah_shared/namlah_shared.dart';

/// Klien HTTP Namlah — seluruh endpoint & logika API ada di paket `namlah_shared`.
/// Subclass ini hanya mengisi konfigurasi app (baseUrl + timeout).
///
/// Default host: `https://namlah.lokal.or.id` (proxy Vercel dihentikan 14 Nov 2026
/// — lihat `Docs/API-BASE-URL.md`). Override per build dengan
/// `--dart-define=NAMLAH_API_BASE=<url>`.
class ApiClient extends NamlahApi {
  ApiClient({String? baseUrl})
      : super(
          baseUrl: baseUrl ?? const String.fromEnvironment('NAMLAH_API_BASE', defaultValue: 'https://namlah.lokal.or.id'),
          connectTimeout: const Duration(seconds: 12),
          receiveTimeout: const Duration(seconds: 45),
        );
}

/// Klien HTTP untuk aplikasi pelanggan LokalMart (customer portal).
/// Host sama, override terpisah via `--dart-define=LOKALMART_API_BASE=<url>`.
class CustomerApiClient extends ApiClient {
  CustomerApiClient()
      : super(
          baseUrl: const String.fromEnvironment('LOKALMART_API_BASE', defaultValue: 'https://namlah.lokal.or.id'),
        );
}

extension TheaterCatalogApi on ApiClient {
  /// Produk real Odoo untuk alur penjualan Live Console/theater.
  /// Menggunakan session Dio yang sama (namlah_shared/NamlahApi).
  Future<List<Map<String, dynamic>>> fetchTheaterOdooProducts({
    int limit = 40,
    String category = 'parfum',
  }) async {
    final res = await dio.post<dynamic>('/web/dataset/call_kw/product.template/search_read', data: {
      'jsonrpc': '2.0',
      'method': 'call',
      'params': {
        'model': 'product.template',
        'method': 'search_read',
        'args': [
          [
            ['sale_ok', '=', true],
            '|',
            ['categ_id.name', 'ilike', category],
            ['categ_id.name', 'ilike', 'cologne'],
          ]
        ],
        'kwargs': {
          'fields': ['id', 'name', 'list_price', 'default_code', 'categ_id', 'description_sale', 'image_128', 'qty_available', 'virtual_available', 'uom_name'],
          'limit': limit,
          'order': 'list_price asc',
        },
      },
      'id': DateTime.now().millisecondsSinceEpoch,
    });
    final data = res.data is Map ? Map<String, dynamic>.from(res.data as Map) : <String, dynamic>{};
    final result = data['result'];
    if (result is List) {
      return result.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList();
    }
    return const [];
  }

  /// Komponen theater dari Odoo: botol/tutup/parfum cair/stiker/packaging.
  /// Konvensi kategori: Bottle/Cap/Perfume Liquid/Sticker/Packaging (atau ilike).
  /// Fallback: list kosong jika kategori belum ada.
  Future<List<Map<String, dynamic>>> fetchTheaterComponents({
    required String kind, // bottle|cap|liquid|sticker|packaging
    int limit = 60,
    bool inStockOnly = false,
  }) async {
    final cats = switch (kind) {
      'bottle' => ['Bottle', 'Botol', 'BTL'],
      'cap' => ['Cap', 'Tutup', 'Bottle Cap'],
      'liquid' => ['Perfume Liquid', 'Parfum Cair', 'Parfum & Cologne', 'Fragrance Oil', 'Parfum'],
      'sticker' => ['Sticker', 'Label', 'Stiker'],
      'packaging' => ['Packaging', 'Box', 'Kemasan'],
      _ => [kind],
    };
    // Build OR domain over category name/complete_name ilike any keyword.
    final orTerms = <dynamic>[];
    for (final c in cats) {
      orTerms.add(['categ_id.name', 'ilike', c]);
      orTerms.add(['categ_id.complete_name', 'ilike', c]);
    }
    // Odoo domain: ['&', ['sale_ok','=',true], '|', t1, '|', t2, ...]
    dynamic orDomain = orTerms.isNotEmpty ? orTerms.first : ['id', '>', 0];
    for (var i = 1; i < orTerms.length; i++) {
      orDomain = ['|', orTerms[i], orDomain];
    }
    final domain = <dynamic>[
      ['sale_ok', '=', true],
      orDomain,
    ];
    if (kind == 'bottle') {
      // Also include BTL-coded templates even if category naming differs.
      domain[1] = ['|', ['default_code', 'like', 'BTL-%'], orDomain];
    }
    if (inStockOnly) domain.add(['qty_available', '>', 0]);
    final fields = ['id','name','list_price','default_code','categ_id','description_sale','image_128','qty_available','virtual_available','uom_name','product_variant_ids','attribute_line_ids','theater_component_type','bottle_shape_base','bottle_silhouette','bottle_finish','bottle_cap_finish','bottle_cap_type','bottle_dye','theater_3d_asset_url','theater_compat_json'];
    final res = await dio.post<dynamic>('/web/dataset/call_kw/product.template/search_read', data: {
      'jsonrpc': '2.0', 'method': 'call',
      'params': {
        'model': 'product.template', 'method': 'search_read', 'args': [domain],
        'kwargs': {
          'fields': fields,
          'limit': limit, 'order': 'list_price asc, id asc',
        },
      },
      'id': DateTime.now().millisecondsSinceEpoch,
    });
    final data = res.data is Map ? Map<String, dynamic>.from(res.data as Map) : <String, dynamic>{};
    final result = data['result'];
    if (result is List) return result.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList();
    return const [];
  }

  /// Membuat draft produk custom parfum sebagai quotation/order payload.
  /// Tidak memaksa create product.template; aman default: create quotation via gateway/endpoint yang tersedia.
  Map<String, dynamic> buildCustomPerfumeDraft({
    required String customerName,
    required Map<String, dynamic> bottle,
    Map<String, dynamic>? cap,
    required List<Map<String, dynamic>> mix,
    Map<String, dynamic>? sticker,
    int? volumeMl,
    int? price,
    String? sku,
    String? batchId,
  }) {
    final totalMl = volumeMl ?? mix.fold<int>(0, (s, m) => s + ((m['ml'] as num?)?.toInt() ?? 0));
    final name = 'Custom Parfum - ${customerName.trim().isEmpty ? "Customer" : customerName.trim()}';
    final code = (sku ?? '').trim().isNotEmpty ? sku!.trim() : 'CSTM-${DateTime.now().millisecondsSinceEpoch.toRadixString(36).toUpperCase()}';
    final mixDesc = mix.map((m) => '${m['name'] ?? m['sku'] ?? 'Parfum'} ${m['ml'] ?? ''}ml ${m['color'] ?? ''}'.trim()).join('; ');
    final desc = [
      'Custom parfum untuk ${customerName.trim()}',
      'Botol: ${bottle['name'] ?? bottle['baseName'] ?? bottle['sku'] ?? '-'}',
      if (cap != null) 'Tutup: ${cap['name'] ?? cap['sku'] ?? cap['type'] ?? '-'}',
      'Mix: $mixDesc',
      if (sticker != null) 'Stiker: ${sticker['text'] ?? sticker['name'] ?? '-'}',
      'Volume: ${totalMl}ml',
      if (batchId != null) 'Batch: $batchId',
      'CUSTOM_PERFUME_JSON:${_jsonEncodeSafe({'type':'custom_perfume','customerBrand':customerName.trim(),'bottle':bottle,'cap':cap,'mix':mix,'sticker':sticker,'volumeMl':totalMl,'batchId':batchId,'price':price,'sku':code})}',
    ].join('\n');
    return {
      'name': name, 'code': code, 'price': price ?? 0, 'description': desc,
      'variant': '${totalMl}ml', 'family': 'Custom Parfum',
      'bottle': bottle, 'cap': cap, 'mix': mix, 'sticker': sticker,
      'customerBrand': customerName.trim(), 'batchId': batchId,
    };
  }

    String _jsonEncodeSafe(Object? v) {
    try { return jsonEncode(v); } catch (_) { return '{}'; }
  }
}