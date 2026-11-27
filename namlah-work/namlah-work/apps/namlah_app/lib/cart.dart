import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

class CartItem {
  final int odooId;
  final String name;
  final double price;
  final String? image;
  int qty;

  CartItem({required this.odooId, required this.name, required this.price, required this.image, required this.qty});

  Map<String, dynamic> toJson() => {'odooId': odooId, 'name': name, 'price': price, 'image': image, 'qty': qty};

  factory CartItem.fromJson(Map<String, dynamic> json) => CartItem(
        odooId: (json['odooId'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? 'Produk'}',
        price: (json['price'] as num?)?.toDouble() ?? 0,
        image: json['image'] as String?,
        qty: (json['qty'] as num?)?.toInt() ?? 1,
      );
}

/// Keranjang lokal — persisten via SharedPreferences (nyaman tanpa sinyal).
class CartStore extends ChangeNotifier {
  static const _prefKey = 'namlah_cart_v1';

  final List<CartItem> items = [];

  int get count => items.fold(0, (sum, item) => sum + item.qty);
  double get total => items.fold(0, (sum, item) => sum + item.price * item.qty);

  Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_prefKey);
    items.clear();
    if (raw != null) {
      try {
        final decoded = json.decode(raw);
        if (decoded is List) {
          for (final e in decoded) {
            if (e is Map) items.add(CartItem.fromJson(Map<String, dynamic>.from(e)));
          }
        }
      } catch (_) {
        /* keranjang rusak — mulai bersih */
      }
    }
    notifyListeners();
  }

  Future<void> _persist() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_prefKey, json.encode(items.map((e) => e.toJson()).toList()));
  }

  int _indexOf(int odooId) => items.indexWhere((item) => item.odooId == odooId);

  Future<void> add({required int odooId, required String name, required double price, String? image, int qty = 1}) async {
    final index = _indexOf(odooId);
    if (index >= 0) {
      items[index].qty += qty;
    } else {
      items.add(CartItem(odooId: odooId, name: name, price: price, image: image, qty: qty));
    }
    await _persist();
    notifyListeners();
  }

  Future<void> setQty(int odooId, int qty) async {
    final index = _indexOf(odooId);
    if (index < 0) return;
    if (qty <= 0) {
      items.removeAt(index);
    } else {
      items[index].qty = qty;
    }
    await _persist();
    notifyListeners();
  }

  Future<void> remove(int odooId) async {
    items.removeWhere((item) => item.odooId == odooId);
    await _persist();
    notifyListeners();
  }

  Future<void> clear() async {
    items.clear();
    await _persist();
    notifyListeners();
  }

  List<Map<String, dynamic>> checkoutItems() =>
      items.map((e) => {'productId': e.odooId, 'qty': e.qty}).toList();
}
