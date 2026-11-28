import 'package:flutter_test/flutter_test.dart';
import 'package:namlah_shared/namlah_shared.dart';

void main() {
  group('QrTransaction.fromJson', () {
    test('membaca payload backend amount_total/order_line', () {
      final tx = QrTransaction.fromJson({
        'name': 'SO-001',
        'date': '2026-11-28 10:00:00',
        'amount_total': 125000,
        'state': 'sale',
        'lines': [
          {'name': 'Kopi', 'qty': 2, 'price': 25000},
        ],
      });

      expect(tx.name, 'SO-001');
      expect(tx.amountTotal, 125000);
      expect(tx.lines, hasLength(1));
      expect(tx.lines.single['name'], 'Kopi');
    });

    test('tetap menerima alias amountTotal/lines', () {
      final tx = QrTransaction.fromJson({
        'name': 'SO-002',
        'amountTotal': 75000,
        'lines': [
          {'name': 'Beras', 'qty': 1, 'price': 75000},
        ],
      });

      expect(tx.amountTotal, 75000);
      expect(tx.lines.single['qty'], 1);
    });
  });

  group('QrResolveResult', () {
    test('QR dicabut tidak dihitung ketemu walaupun ok true', () {
      final result = QrResolveResult.fromJson({
        'ok': true,
        'status': 'revoked',
        'code': 'abc123',
        'actions': ['edit'],
      });

      expect(result.isRevoked, isTrue);
      expect(result.isFound, isFalse);
    });

    test('actions berasal dari backend, bukan ditebak klien', () {
      final result = QrResolveResult.fromJson({
        'ok': true,
        'status': 'active',
        'tier': 'surveyor',
        'actions': ['open_landing', 'survey_prefill'],
        'entity': {'semutId': 'SMT-0001'},
      });

      expect(result.actions, ['open_landing', 'survey_prefill']);
      expect(result.semutId, 'SMT-0001');
      expect(result.tier, 'surveyor');
    });
  });
}
