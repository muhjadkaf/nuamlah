part of '../namlah_api.dart';

mixin NamlahApiKoloniOffline on NamlahApiContract {
  // â”€â”€ Keranjang persist (SharedPreferences) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
  // ---------------------------------------------------------------------------
  // Lokasi & koloni kota (LokalMart per kota)
  // ---------------------------------------------------------------------------
  Future<List<CityKoloni>> loadBundledCities() async => const [];

  Future<void> _saveCitiesCache(List<CityKoloni> cities) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(NamlahApi._citiesCacheKey, json.encode(cities.map((c) => {
            'code': c.code,
            'city': c.city,
            'province': c.province,
            'latitude': c.latitude,
            'longitude': c.longitude,
          }).toList()));
    } catch (_) {}
  }

  Future<List<CityKoloni>?> _loadCitiesCache() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(NamlahApi._citiesCacheKey);
      if (raw == null || raw.isEmpty) return null;
      final decoded = json.decode(raw) as List;
      return decoded.whereType<Map>().map((e) => CityKoloni.fromJson(Map<String, dynamic>.from(e))).toList();
    } catch (_) {
      return null;
    }
  }

  Future<List<CityKoloni>> fetchCityKolonis() async {
    // Cache lokal dulu (agar bottom sheet instan di HP lambat).
    final cached = await _loadCitiesCache();
    // Coba network 2×.
    for (var attempt = 0; attempt < 2; attempt++) {
      try {
        final res = await dio.get<dynamic>('/api/koloni/cities');
        final data = jsonMap(res);
        if (data['ok'] != true) break;
        final cities = (data['cities'] as List? ?? const []).whereType<Map>().map((e) => CityKoloni.fromJson(Map<String, dynamic>.from(e))).toList();
        if (cities.isNotEmpty) await _saveCitiesCache(cities);
        return cities;
      } catch (_) {
        if (attempt == 0) await Future<void>.delayed(const Duration(seconds: 2));
      }
    }
    return cached ?? const [];
  }

  /// Semua koloni (kota & sub-koloni) untuk pemilih koloni — dari aset lokal
  /// yang dibundel ke APK (langsung tersedia), disegarkan di latar dari jaringan.
  Future<List<CityKoloni>> fetchAllKolonis() async {
    // 1) Bundled aset (instan, offline-friendly).
    final bundled = await loadBundledCities();
    if (bundled.isNotEmpty) {
      bundled.sort((a, b) => a.city.compareTo(b.city));
      unawaited(fetchCityKolonis()); // segar cache di background — tidak menunggu
      return bundled;
    }
    // 2) Fallback ke cache Prefs.
    final cached = await _loadCitiesCache();
    if (cached != null && cached.isNotEmpty) {
      cached.sort((a, b) => a.city.compareTo(b.city));
      return cached;
    }
    // 3) Terakhir, network.
    final list = await fetchCityKolonis();
    list.sort((a, b) => a.city.compareTo(b.city));
    return list;
  }

  /// Simpan kota/koloni pilihan manual (persist + pakai untuk scope katalog).
  Future<void> selectCity(CityKoloni city) async {
    activeCity = city;
    await _saveCity(city);
    _catalogMem = null;
    unawaited(fetchStoreStatus(force: true));
    _notifyChanged();
  }

  /// Pindah koloni aktif: join di backend + pilih koloni di app.
  /// Mengembalikan pesan error, atau null bila sukses.
  Future<String?> switchColony(String koloniCode) async {
    final target = koloniCode.trim();
    if (target.isEmpty) return 'Kode koloni kosong.';
    try {
      final res = await dio.post<dynamic>('/api/colonies/${Uri.encodeComponent(target)}/join');
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal berpindah koloni.'}';
      // Cari entry koloni target (untuk judul & scope katalog).
      final candidates = await fetchCityKolonis();
      final match = candidates.where((c) => c.code == target).cast<CityKoloni?>().firstWhere((_) => true, orElse: () => null);
      final koloni = match ?? CityKoloni(code: target, city: target, province: '', latitude: 0, longitude: 0);
      await selectCity(koloni);
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal berpindah koloni.');
    }
  }

  /// Koloni kota terakhir yang terdeteksi (dari cache lokal).
  Future<CityKoloni?> loadSavedCity() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(NamlahApi._cityKey);
      if (raw == null || raw.isEmpty) return null;
      activeCity = CityKoloni.fromJson(Map<String, dynamic>.from(json.decode(raw)));
      return activeCity;
    } catch (_) {
      return null;
    }
  }

  Future<void> _saveCity(CityKoloni city) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(NamlahApi._cityKey, json.encode({
        'code': city.code,
        'city': city.city,
        'province': city.province,
        'latitude': city.latitude,
        'longitude': city.longitude,
      }));
    } catch (_) {
      /* abaikan */
    }
  }

  /// Deteksi lokasi perangkat → koloni kota terdekat (mis. Jember → LokalMart Jember).
  Future<bool> isOnline() async {
    try {
      final res = await dio.get<dynamic>(
        '/api/odoo/health',
        options: Options(
          validateStatus: (s) => s != null && s < 500,
          receiveTimeout: const Duration(seconds: 4),
          sendTimeout: const Duration(seconds: 2),
        ),
      );
      return res.statusCode != null && res.statusCode! < 500;
    } catch (_) {
      return false;
    }
  }

  /// Koloni yang dipakai untuk status toko (mengikuti pilihan kota/koloni aktif).
  /// ganti koloni, dan HP kembali online.
  Future<StoreStatus> fetchStoreStatus({bool force = false}) async {
    if (!force) {
      final cached = await StoreStatusCache.read(_storeKoloniCode);
      if (cached != null) _storeStatus = cached;
    }
    try {
      final res = await dio.get<dynamic>(
        '/api/store/status',
        queryParameters: {'koloni': _storeKoloniCode},
        options: Options(
          validateStatus: (s) => s != null && s < 500,
          receiveTimeout: const Duration(seconds: 4),
          sendTimeout: const Duration(seconds: 2),
        ),
      );
      final data = jsonMap(res);
      if (data['ok'] == true) {
        _storeStatus = StoreStatus.fromJson(Map<String, dynamic>.from(data));
        await StoreStatusCache.write(_storeStatus);
      }
    } catch (_) {
      // jaringan/server gagal → pertahankan cache/default (fail-open: buka)
    }
    _notifyChanged();
    return _storeStatus;
  }

  /// True bila checkout harus masuk antrean offline (jaringan putus ATAU toko tutup/maintenance).
  Future<bool> get checkoutInOfflineMode async => !(await isOnline()) || !_storeStatus.isOpen;

  /// Simpan pesanan ke antrian offline (snapshot item & alamat). Mengembalikan pesanan yang dibuat.
  Future<QueuedOrder> enqueueOrder({
    required List<CartItem> items,
    required bool delivery,
    String? shipName,
    String? shipPhone,
    String? shipAddress,
    String note = '',
    String paymentMethod = 'Tunai',
    double? total,
  }) async {
    final now = DateTime.now().millisecondsSinceEpoch;
    final id = 'qo-$now-${now % 100000}';
    final lines = items
        .map((i) => QueuedLine(
              productId: i.odooId,
              name: i.name,
              price: i.price,
              qty: i.qty,
              image: i.image,
              uom: i.uom,
              storeName: i.storeName,
            ))
        .toList();
    final sum = total ?? items.fold<double>(0, (s, i) => s + i.price * i.qty);
    final order = QueuedOrder(
      id: id,
      createdAt: now,
      delivery: delivery,
      shipName: (shipName ?? '').trim(),
      shipPhone: (shipPhone ?? '').trim(),
      shipAddress: (shipAddress ?? '').trim(),
      note: note.trim(),
      paymentMethod: paymentMethod,
      lines: lines,
      total: sum,
    );
    await _offline.enqueue(order);
    return order;
  }

  /// Kirim semua pesanan tertunda ke backend (idempotent via clientRef).
  /// Mengembalikan jumlah pesanan yang berhasil terkirim.
  Future<int> syncOfflineOrders() async {
    final pending = _offline.queue;
    if (pending.isEmpty) return 0;
    var sent = 0;
    const knownPaymentMethods = {'cod', 'cash', 'transfer', 'qris', 'xendit'};
    final remaining = <QueuedOrder>[];
    for (final order in pending) {
      final rawMethod = order.paymentMethod.trim().toLowerCase();
      try {
        final res = await dio.post<dynamic>('/api/checkout', data: {
          'clientRef': order.id,
          'items': order.lines.map((l) => {'productId': l.productId, 'qty': l.qty}).toList(),
          'fulfillment': order.delivery ? 'deliver' : 'pickup',
          if (order.shipName.isNotEmpty) 'shipName': order.shipName,
          if (order.shipPhone.isNotEmpty) 'shipPhone': order.shipPhone,
          if (order.shipAddress.isNotEmpty) 'shipAddress': order.shipAddress,
          'note': order.note.isNotEmpty ? 'Pembayaran: ${order.paymentMethod} · ${order.note}' : 'Pembayaran: ${order.paymentMethod}',
          if (knownPaymentMethods.contains(rawMethod)) 'paymentMethod': rawMethod,
        });
        final data = jsonMap(res);
        if (data['ok'] == true) {
          sent += 1;
        } else {
          remaining.add(order);
        }
      } catch (_) {
        remaining.add(order);
      }
    }
    await _offline.replaceAll(remaining);
    _notifyChanged();
    return sent;
  }


  /// Muat halaman pertama katalog dari cache lokal (memory + SharedPreferences).
  /// Sengaja TIDAK memanggil jaringan agar membuka katalog tidak refresh.
  Future<CatalogPage?> loadCatalogCache() async {
    if (_catalogMem != null) return _catalogMem;
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(_catalogCacheKey);
      if (raw == null || raw.isEmpty) return null;
      final decoded = json.decode(raw);
      if (decoded is! Map) return null;
      final page = CatalogPage(
        products: (decoded['products'] as List? ?? const []).whereType<Map>().map((e) => CatalogProduct.fromJson(Map<String, dynamic>.from(e))).toList(),
        total: (decoded['total'] as num?)?.toInt() ?? 0,
        hasMore: decoded['hasMore'] == true,
        categories: (decoded['categories'] as List? ?? const []).whereType<Map>().map((e) => CatalogCategory.fromJson(Map<String, dynamic>.from(e))).toList(),
      );
      if (page.products.isEmpty) return null;
      // Guard: cache lama bisa berisi payload dengan image kosong (mis. saat filestore service berbeda akun).
      // Buang cache seperti itu agar aplikasi selalu menarik data segar dari server.
      final hasAnyImage = page.products.any((p) => (p.image ?? '').trim().isNotEmpty);
      if (!hasAnyImage) {
        await prefs.remove(_catalogCacheKey);
        _catalogMem = null;
        return null;
      }
      _catalogMem = page;
      return page;
    } catch (_) {
      return null;
    }
  }

  Future<void> _saveCatalogCache(CatalogPage page) async {
    _catalogMem = page;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_catalogCacheKey, json.encode({
        'products': page.products.map((e) => e.toJson()).toList(),
        'total': page.total,
        'hasMore': page.hasMore,
        'categories': page.categories.map((e) => e.toJson()).toList(),
      }));
    } catch (_) {
      /* abaikan */
    }
  }
}
