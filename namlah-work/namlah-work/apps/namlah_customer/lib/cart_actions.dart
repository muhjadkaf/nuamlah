import '../api_client.dart';
import 'models.dart';

/// Tambahkan produk katalog ke keranjang lokal (persist via SharedPreferences).
Future<List<CartItem>> addCatalogProductToCart(ApiClient api, CatalogProduct product) async {
  final cart = await api.loadCart();
  final next = List<CartItem>.from(cart);
  final existing = next.where((e) => e.odooId == product.odooId).firstOrNull;
  if (existing != null) {
    existing.qty += 1;
  } else {
    next.add(CartItem(odooId: product.odooId, name: product.name, price: product.price, image: product.image, storeName: product.storeName, uom: product.uom, availableCities: product.availableCities));
  }
  await api.saveCart(next);
  return next;
}
