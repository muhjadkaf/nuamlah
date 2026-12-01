import 'package:flutter_test/flutter_test.dart';
import 'package:namlah/api_client.dart';

void main() {
  test('buildCustomPerfumeDraft menyertakan komponen, mix, sticker, dan CUSTOM_PERFUME_JSON', () {
    final api = ApiClient(baseUrl: 'http://localhost');
    final draft = api.buildCustomPerfumeDraft(
      customerName: 'Nadia',
      bottle: {'id': 1, 'name': 'Botol A', 'list_price': 50000, 'default_code': 'BTL-A'},
      cap: {'id': 2, 'name': 'Tutup Hitam', 'list_price': 10000, 'default_code': 'CAP-B'},
      mix: [
        {'odooId': 10, 'name': 'Rose', 'ml': 15, 'color': '#D9647F', 'price': 30000},
        {'odooId': 11, 'name': 'Amber', 'ml': 15, 'color': '#C8792E', 'price': 20000},
      ],
      sticker: {'text': 'Nadia', 'assetUrl': 'https://example.com/sticker.png', 'scale': 1.2},
      volumeMl: 30,
      price: 110000,
      batchId: 'BATCH-1',
    );

    expect(draft['name'], contains('Nadia'));
    expect(draft['bottle'], isA<Map>());
    expect(draft['cap'], isA<Map>());
    expect(draft['mix'], isA<List>());
    expect((draft['mix'] as List).length, 2);
    expect(draft['sticker'], isA<Map>());
    expect(draft['price'], 110000);
    expect(draft['description'], contains('CUSTOM_PERFUME_JSON:'));
    expect(draft['description'], contains('Nadia'));
    expect(draft['description'], contains('Rose'));
  });
}
