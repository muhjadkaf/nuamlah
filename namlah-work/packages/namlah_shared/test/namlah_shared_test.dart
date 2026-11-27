import 'package:flutter_test/flutter_test.dart';
import 'package:namlah_shared/namlah_shared.dart';

void main() {
  group('rupiah', () {
    test('format ribuan dengan pemisah titik', () {
      expect(rupiah(0), 'Rp 0');
      expect(rupiah(4000), 'Rp 4.000');
      expect(rupiah(1234567), 'Rp 1.234.567');
    });
  });

  group('roleLabel', () {
    test('kode dikenal', () {
      expect(roleLabel('admin'), 'Administrator');
      expect(roleLabel('ratu'), 'Ratu Semut');
      expect(roleLabel('koperasi'), 'Koperasi');
      expect(roleLabel('kurir'), 'Kurir');
      expect(roleLabel('ojek'), 'Ojek');
      expect(roleLabel('becak'), 'Becak');
      expect(roleLabel('taxi'), 'Taxi');
      expect(roleLabel('angkot'), 'Angkot');
      expect(roleLabel('buskota'), 'Bus Kota');
      expect(roleLabel('kereta'), 'Kereta');
      expect(roleLabel('shuttle'), 'Shuttle');
      expect(roleLabel('antarkota'), 'Bus Antar Kota');
      expect(roleLabel('angkutan'), 'Angkutan');
      expect(roleLabel('kasir'), 'Kasir');
      expect(roleLabel('umkm'), 'UMKM');
      expect(roleLabel('surveyor'), 'Surveyor');
      expect(roleLabel('merchant'), 'Toko');
      expect(roleLabel('store'), 'Toko');
      expect(roleLabel('member'), 'Semut Koloni');
    });
    test('fallback default & custom', () {
      expect(roleLabel(null), 'Semut Koloni');
      expect(roleLabel('xyz'), 'Semut Koloni');
      expect(roleLabel('xyz', fallback: 'Member'), 'Member');
    });
  });

  group('CategoryNode.fromJson', () {
    test('parse tree rekursif', () {
      final node = CategoryNode.fromJson({
        'name': 'A',
        'path': 'A',
        'count': 3,
        'children': [
          {'name': 'B', 'path': 'A / B', 'count': 2},
        ],
      });
      expect(node.name, 'A');
      expect(node.children.single.path, 'A / B');
      expect(node.children.single.leaf, 'B');
      expect(node.children.single.count, 2);
    });
  });

  group('SessionIdentity', () {
    test('unauthenticated default & namaSapaan opsional', () {
      const id = SessionIdentity.unauthenticated();
      expect(id.authenticated, isFalse);
      expect(id.namaSapaan, isNull);
      const id2 = SessionIdentity(authenticated: true, namaSapaan: 'Kakak');
      expect(id2.namaSapaan, 'Kakak');
    });
  });

  group('kAngkotRoutes', () {
    test('semua kode unik & baris punya koordinat', () {
      final codes = kAngkotRoutes.map((r) => r.code).toList();
      expect(codes.toSet().length, codes.length);
      for (final r in kAngkotRoutes) {
        expect(r.lines, isNotEmpty, reason: r.code);
        for (final line in r.lines) {
          for (final p in line) {
            expect(p.length, 2);
          }
        }
      }
    });
    test('statistik rute wajar', () {
      for (final r in kAngkotRoutes) {
        expect(angkotRouteDistanceKm(r), greaterThan(1));
        final fare = angkotRouteFare(r);
        expect(fare == kAngkotFareKota || fare == kAngkotFareAkdp, isTrue);
      }
    });
  });

  group('IdentityCardInfo', () {
    const base = {
      'code': 'smtbudi1234',
      'url': '/q/smtbudi1234',
      'semutId': 'SMT-BUDI-1234',
      'semutIdMasked': 'SMT-BU••••1234',
      'roleLabel': 'Semut Koloni',
      'memberActive': true,
      'nama': 'Budi Santoso',
      'namaSapaan': 'Budi',
      'koloniCode': 'koloni_kaliwates',
      'subscription': {'active': true, 'label': 'Langganan aktif'},
      'wallet': {'balance': 12500.0, 'balanceDisplay': 'Rp 12.500'},
    };

    test('tamu & koloni lain hanya dapat ID termask', () {
      for (final tier in ['public', 'other_colony']) {
        final card = IdentityCardInfo.fromJson({...base, 'tier': tier});
        expect(card.canSeeBiodata, isFalse);
        expect(card.canSeeWallet, isFalse);
        expect(card.visibleSemutId, 'SMT-BU••••1234');
      }
    });

    test('pemilik dan kasir dapat saldo, anggota koloni sama tidak', () {
      final owner = IdentityCardInfo.fromJson({...base, 'tier': 'owner'});
      expect(owner.canSeeBiodata, isTrue);
      expect(owner.canSeeWallet, isTrue);
      expect(owner.visibleSemutId, 'SMT-BUDI-1234');
      expect(owner.walletBalanceDisplay, 'Rp 12.500');

      final same = IdentityCardInfo.fromJson({...base, 'tier': 'same_colony'});
      expect(same.canSeeBiodata, isTrue);
      expect(same.canSeeWallet, isFalse);

      final ops = IdentityCardInfo.fromJson({...base, 'tier': 'ops'});
      expect(ops.canSeeWallet, isTrue);
    });
  });
}
