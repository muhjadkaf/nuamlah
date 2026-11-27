import 'package:flutter_test/flutter_test.dart';

import 'package:namlah_shared/namlah_shared.dart';

void main() {
  test('DriverJob.fromJson mem-parse payload backend', () {
    final job = DriverJob.fromJson({
      'id': 3106,
      'name': 'Jemput Ibu Ratna ke Pasar Gerung',
      'kind': 'ojek_lokal',
      'fare': 15000,
      'pickup': 'Jl. Mawar 12, Kaliwates',
      'dropoff': 'Pasar Gerung, Kaliwates',
      'passenger': 'Ibu Ratna',
      'stage': 'enroute',
      'stageName': 'Diantar',
      'assignedToMe': true,
      'assignedNames': ['Sigit Pramudya'],
    });
    expect(job.id, 3106);
    expect(job.kind, 'ojek_lokal');
    expect(job.fare, 15000);
    expect(job.stage, 'enroute');
    expect(job.assignedToMe, isTrue);
    expect(job.assignedNames, ['Sigit Pramudya']);
  });

  test('DriverSummary.fromJson mem-parse ringkasan order', () {
    final summary = DriverSummary.fromJson({'waiting': 2, 'enroute': 1, 'done': 4, 'fareToday': 63000});
    expect(summary.waiting, 2);
    expect(summary.enroute, 1);
    expect(summary.done, 4);
    expect(summary.fareToday, 63000);
  });

  test('rupiah memformat ribuan Indonesia', () {
    expect(rupiah(15000), 'Rp 15.000');
    expect(rupiah(18000), 'Rp 18.000');
    expect(rupiah(1250000), 'Rp 1.250.000');
  });
}
