/// API Namlah — satu paket untuk seluruh akses ke backend Odoo `namlah_api`.
/// Diekstrak dari app-app LokalMart/Namlah; jangan fork-copy, tambah endpoint di sini.
import 'dart:async';
import 'dart:convert';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:latlong2/latlong.dart';

import 'api_client_base.dart';
import 'models/catalog.dart';
import 'models/koloni.dart';
import 'models/community.dart';
import 'models/identity_card.dart';
import 'models/task_map.dart';
import 'models/cashier.dart';
import 'models/umkm.dart';
import 'models/driver.dart';
import 'models/ojek_route.dart';
import 'models/notifications.dart';
import 'models/trip_history.dart';
import 'models/trip_receipt.dart';
import 'models/transport.dart';
import 'models/discuss.dart';
import 'models/chatter.dart';
import 'models/order.dart';
import 'models/wallet.dart';
import 'categories.dart';
import 'models/map.dart';
import 'models/store_status.dart';
import 'models/offline_order.dart';
import 'models/auth.dart';
import 'models/promo.dart';
import 'models/jastip_compare.dart';
import 'models/pustaka_iot.dart';
import 'models/misi.dart';
import 'offline_sync.dart';
import 'package:archive/archive.dart';
import 'snapshot/catalog_snapshot.dart';
import 'snapshot/snapshot_store.dart';


part 'namlah_api_parts/api_contract.dart';
part 'namlah_api_parts/driver_umkm.dart';
part 'namlah_api_parts/catalog_kasir.dart';
part 'namlah_api_parts/koloni_offline.dart';
part 'namlah_api_parts/auth_pin.dart';
part 'namlah_api_parts/katalog_lanjutan_komunitas.dart';
part 'namlah_api_parts/checkout_wallet.dart';
part 'namlah_api_parts/fase1_parity.dart';
part 'namlah_api_parts/fase2_validasi_kurasi.dart';
part 'namlah_api_parts/katalog_belanja.dart';
part 'namlah_api_parts/discuss_keranjang_transport.dart';
part 'namlah_api_parts/chatter_auth_qr_trace.dart';
part 'namlah_api_parts/pustaka_iot.dart';
part 'namlah_api_parts/misi.dart';

class NamlahApi extends NamlahApiClientBase with NamlahApiContract, NamlahApiDriverUmkm, NamlahApiCatalogKasir, NamlahApiKoloniOffline, NamlahApiAuthPin, NamlahApiKatalogLanjutan, NamlahApiCheckoutWallet, NamlahApiFase1Parity, NamlahApiFase2Validasi, NamlahApiKatalogBelanja, NamlahApiDiscussTransport, NamlahApiChatterTrace, NamlahApiPustakaIot, NamlahApiMisi {
  NamlahApi({
    required String baseUrl,
    Duration connectTimeout = const Duration(seconds: 15),
    Duration receiveTimeout = const Duration(seconds: 90),
  }) : super(baseUrl: baseUrl, connectTimeout: connectTimeout, receiveTimeout: receiveTimeout);

  static const _cityKey = 'lokalmart_city_v1';
  static const _citiesCacheKey = 'koloni_cities_cache_v2';
  /// Cache misi memakai key sendiri, tidak berbagi dengan Kanban Aktivitas.
  static const _misiCacheKey = 'namlah_misi_cache_v1';

  static Future<CatalogPage> _catalogOfflineFallback({
    required String kind,
    required String query,
    required String? categoryPath,
    required String? category,
    required String? scope,
    required int offset,
    required int limit,
  }) async {
    final store = SnapshotStore();
    final discCount = await store.count();
    if (discCount == 0) {
      throw DioException(requestOptions: RequestOptions(path: '/api/catalog/products'), error: 'snapshot kosong');
    }
    final effectiveKind = kind.isNotEmpty ? kind : (scope == 'jastip' ? 'jastip' : '');
    final rows = await store.read(
      q: query.isEmpty ? null : query,
      kind: effectiveKind.isEmpty ? null : effectiveKind,
      categoryPath: categoryPath ?? category,
      limit: limit,
      offset: offset,
    );
    final data = {
      'products': rows.map((p) => p.toJson()).toList(growable: false),
      'total': discCount,
      'hasMore': (offset + rows.length) < discCount,
      'nextOffset': offset + rows.length,
    };
    return CatalogPage.fromJson(data);
  }
  static const _cartKey = 'customer_cart_v1';

  /// Keranjang "Umum" memakai key lama agar cart existing tidak hilang.

  StoreStatus get storeStatus => _storeStatus;

  /// Toko sedang buka (selalu true bila status belum pernah terambil).
  bool get isStoreOpen => _storeStatus.isOpen;

  OfflineSync get offline => _offline;
  List<QueuedOrder> get pendingOrders => _offline.queue;
  int get pendingOrdersCount => _offline.pendingCount;

  List<String> get _catalogScopeParams {
    final code = (identity?.koloniCode ?? activeCity?.shoppingKoloniCode ?? '').trim();
    if (code.isEmpty || code == 'mega_lokalkaryabakti') return const ['scope=koloni'];
    return ['scope=koloni', 'koloni=${Uri.encodeComponent(code)}'];
  }

  /// Label toko aktif, mis. "LokalMart Jember".
  String get shoppingLabel => activeCity?.label ?? 'LokalMart Jember';

  String get _catalogCacheKey {
    final code = activeCity?.shoppingKoloniCode ?? 'mega_lokalkaryabakti';
    return 'customer_catalog_${code}_v3';
  }

  /// Bundled cities dari asset app (override di app jika ada koloni-cities.json).
  /// Default: kosong — fallback ke cache lokal lalu network.
  Future<List<CityKoloni>> loadBundledCities() async => const [];

  /// Koloni yang dipakai untuk status toko (mengikuti pilihan kota/koloni aktif).
  String get _storeKoloniCode => activeCity?.shoppingKoloniCode ?? 'mega_lokalkaryabakti';


  @override
  Future<void> init() async {
    await super.init();
    await _offline.init();
    _connectivitySub?.cancel();
    _wasOffline = true;
    _connectivitySub = OfflineSync.listenConnectivity((online) {
      if (online && _wasOffline) {
        _wasOffline = false;
        unawaited(syncOfflineOrders().catchError((_) => 0));
        unawaited(fetchStoreStatus(force: true));
      } else if (!online) {
        _wasOffline = true;
      }
    });
    unawaited(syncOfflineOrders().catchError((_) => 0));
    unawaited(() async {
      await loadSavedCity();
      await fetchStoreStatus(force: true);
    }());
  }

  @override
  Future<void> onClearLocalSession() async {
    _catalogMem = null;
    store = null;
  }

  @override
  Future<bool> checkSession() async {
    try {
      final res = await dio.get<dynamic>('/api/auth/session');
      final data = jsonMap(res);
      if (data['authenticated'] != true) {
        identity = const SessionIdentity.unauthenticated();
        notifyListeners();
        return false;
      }
      final sessionUser = (data['user'] as Map?)?.cast<String, dynamic>();
      String? name = sessionUser?['name'] as String? ?? sessionUser?['login'] as String?;
      String? login = sessionUser?['login'] as String?;
      String? expiresAt = data['expiresAt'] as String?;
      bool verified = data['verified'] == true;
      final rawUid = sessionUser?['uid'];
      int? uid = rawUid is num ? rawUid.toInt() : null;
      List<String> roleCodes = const [];
      List<({String roleCode, String koloniCode})> memberships = const [];
      try {
        final idRes = await dio.get<dynamic>('/api/auth/identity');
        final idData = jsonMap(idRes);
        if (idData['ok'] == true) {
          name = idData['name'] as String? ?? name;
          login = idData['login'] as String? ?? login;
          uid = (idData['uid'] as num?)?.toInt() ?? uid;
          roleCodes = (idData['roleCodes'] as List? ?? const []).map((e) => '$e').toList();
          memberships = (idData['memberships'] as List? ?? const [])
              .whereType<Map>()
              .map((e) {
                final m = Map<String, dynamic>.from(e);
                return (roleCode: '${m['roleCode'] ?? ''}', koloniCode: '${m['koloniCode'] ?? ''}');
              })
              .where((m) => m.roleCode.isNotEmpty)
              .toList();
          if (roleCodes.isEmpty && idData['roleCode'] != null) roleCodes = ['${idData['roleCode']}'];
          final centralAccess = idData['centralAccess'] == true;
          final hasActiveMembership = idData['hasActiveMembership'] == true ||
              memberships.isNotEmpty ||
              ((idData['semutId'] as String?)?.trim().isNotEmpty ?? false);
          identity = SessionIdentity(
            authenticated: true,
            semutId: idData['semutId'] as String?,
            koloniCode: idData['koloniCode'] as String?,
            roleCode: idData['roleCode'] as String?,
            partnerId: (idData['partnerId'] as num?)?.toInt(),
            uid: uid,
            name: name,
            login: login,
            verified: true,
            expiresAt: expiresAt,
            roleCodes: roleCodes,
            memberships: memberships,
            namaSapaan: idData['namaSapaan'] as String?,
            centralAccess: centralAccess,
            hasActiveMembership: hasActiveMembership,
          );
          notifyListeners();
          return true;
        }
      } catch (e) {
        debugPrint('NamlahApi: identity gagal dimuat: $e');
      }
      identity = SessionIdentity(
        authenticated: true,
        name: name,
        login: login,
        uid: uid,
        verified: verified,
        expiresAt: expiresAt,
        roleCodes: roleCodes,
        memberships: memberships,
      );
      notifyListeners();
      return true;
    } catch (e) {
      lastError = errorMessage(e, 'Sesi tidak bisa diverifikasi.');
      notifyListeners();
      return false;
    }
  }

  void _notifyChanged() => notifyListeners();
}
