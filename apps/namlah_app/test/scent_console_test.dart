// Unit test helper kontrak Scent Live Console — tanpa network/widget.

import 'package:flutter_test/flutter_test.dart';
import 'package:namlah/scent_console/contracts.dart';

void main() {
  group('parseScentTargets', () {
    test('membaca dua target dari envelop gateway', () {
      final targets = parseScentTargets({
        'ok': true,
        'targets': [
          {
            'id': 'lokal',
            'label': 'LOKAL · scent.lokal.or.id',
            'brand': 'lokal',
            'theaterUrl': 'https://scent.lokal.or.id/',
            'defaultChannel': 'live',
          },
          {
            'id': 'alkaff',
            'label': 'ALKAFF · alkaff.lokal.or.id',
            'brand': 'alkaff',
            'theaterUrl': 'https://alkaff.lokal.or.id/',
          },
        ],
      });

      expect(targets.map((target) => target.id), ['lokal', 'alkaff']);
      expect(targets.last.brand, 'alkaff');
      expect(targets.last.defaultChannel, 'live');
      expect(targets.last.theaterUrl, 'https://alkaff.lokal.or.id/');
    });

    test('mengabaikan entri tanpa id dan duplikat', () {
      final targets = parseScentTargets([
        {'brand': 'lokal'},
        {'id': 'lokal', 'brand': 'lokal'},
        {'id': 'lokal', 'brand': 'duplikat'},
        {'id': 'alkaff', 'brand': 'alkaff'},
      ]);
      expect(targets.length, 2);
      expect(targets.first.brand, 'lokal');
    });
  });

  group('capabilities', () {
    test('parse kontrak, fitur, command, dan limit', () {
      final caps = ScentCapabilities.fromJson({
        'ok': true,
        'target': 'lokal',
        'brand': 'lokal',
        'contract': {
          'state': 'nested',
          'cursorStart': 0,
          'controlPath': '/control',
          'statePath': '/control/state',
        },
        'features': {'chat': true, 'giftQueue': true, 'batch': false},
        'commands': ['scene', 'racks', 'previewBottle'],
        'scenes': ['boot', 'racks'],
        'coinTiers': [1, 2, 5],
        'shapeCount': 100,
        'limits': {'commandsPerChannel': 200, 'giftQueue': 100},
        'upstream': {'ok': true, 'health': {'ok': true}},
      });

      expect(caps.contractState, 'nested');
      expect(caps.cursorStart, 0);
      expect(caps.statePath, '/control/state');
      expect(featureEnabled(caps, 'chat'), isTrue);
      expect(featureEnabled(caps, 'batch'), isFalse);
      expect(caps.commands, contains('previewBottle'));
      expect(caps.limits['giftQueue'], 100);
      expect(caps.upstreamOk, isTrue);
    });

    test('gating memakai default aman untuk ALKAFF', () {
      final caps = ScentCapabilities.fallback('alkaff');
      expect(caps.contractState, 'flat');
      expect(caps.cursorStart, -1);
      expect(featureEnabled(caps, 'racks'), isTrue);
      expect(featureEnabled(caps, 'giftQueue'), isFalse);
      expect(featureEnabled(caps, 'liveEvents'), isFalse);
      expect(featureEnabled(null, 'chat'), isFalse);
    });
  });

  group('normalisasi state', () {
    test('state nested (LOKAL) diratakan dengan field default', () {
      final state = ScentStateSnapshot.fromJson({
        'ok': true,
        'target': 'lokal',
        'contract': 'nested',
        'state': {
          'theater': {
            'scene': 'racks',
            'status': 'ready',
            'cameraZoom': 1.35,
            'bottleShape': 42,
            'mixFill': 70,
          },
          'reward': {'rewardId': 'RW-9', 'rewardStatus': 'active'},
        },
      });

      expect(state.contract, 'nested');
      expect(state.scene, 'racks');
      expect(state.cameraZoom, 1.35);
      expect(state.bottleShape, 42);
      expect(state.mixFill, 70);
      expect(state.rewardId, 'RW-9');
      expect(state.variant, 'EDT');
      expect(state.labelUser, 'penonton');
      expect(state.webgl, isTrue);
      expect(state.split, isFalse);
    });

    test('state flat (ALKAFF) membaca field theater tambahan', () {
      final state = ScentStateSnapshot.fromJson({
        'ok': true,
        'target': 'alkaff',
        'contract': 'flat',
        'state': {
          'scene': 'bottle',
          'split': true,
          'speaking': true,
          'layout': 'split',
          'auto': true,
          'quality': 'high',
          'giftQueue': 3,
          'products': '4',
          'presenterMode': 'robot',
        },
      });

      expect(state.contract, 'flat');
      expect(state.scene, 'bottle');
      expect(state.split, isTrue);
      expect(state.speaking, isTrue);
      expect(state.layout, 'split');
      expect(state.auto, isTrue);
      expect(state.quality, 'high');
      expect(state.giftQueue, 3);
      expect(state.products, 4);
      expect(state.presenterMode, 'robot');
    });
  });

  group('preset', () {
    test('ekspansi command batch sesuai empat preset bawaan', () {
      final vertical = expandScentPreset('obs-vertical');
      expect(vertical.map((item) => item['command']),
          ['reset', 'scene', 'scene']);
      expect(vertical[1]['payload'], {'scene': 'racks'});
      expect(vertical[2]['payload'], {'scene': 'bottle'});

      final showcase = expandScentPreset('showcase-12');
      expect(showcase[1]['command'], 'previewBottle');
      expect(showcase[1]['payload'], {'number': 12, 'zoom': true});
      expect(showcase.last['command'], 'cameraZoomOut');

      expect(expandScentPreset('quote-mode').map((item) => item['command']),
          ['scene', 'variant']);
      expect(expandScentPreset('clean-start').map((item) => item['command']),
          ['reset', 'clearChat']);
    });

    test('body batch memakai source konsol dan membatasi 20 command', () {
      final commands = List<Map<String, dynamic>>.generate(
        25,
        (index) => {'command': 'chat', 'payload': {'comment': '$index'}},
      );
      final body = scentBatchBody(channel: 'live', commands: commands);
      expect(body['channel'], 'live');
      expect(body['source'], scentConsoleSource);
      expect((body['commands'] as List).length, scentBatchLimit);
    });

    test('preset tidak dikenal menimbulkan error', () {
      expect(() => expandScentPreset('tidak-ada'), throwsArgumentError);
    });
  });

  group('teater URL', () {
    test('menambahkan skema dan query minimal', () {
      final url = normalizeTheaterUrl(
        'scent.lokal.or.id/',
        channel: 'demo',
      );
      final uri = Uri.parse(url);
      expect(uri.scheme, 'https');
      expect(uri.host, 'scent.lokal.or.id');
      expect(uri.queryParameters['channel'], 'demo');
      expect(uri.queryParameters['orientation'], 'vertical');
      expect(uri.queryParameters['quality'], 'auto');
    });

    test('mempertahankan query yang sudah ada', () {
      final url = normalizeTheaterUrl(
        'https://alkaff.lokal.or.id/?channel=live&orientation=horizontal',
      );
      final params = Uri.parse(url).queryParameters;
      expect(params['orientation'], 'horizontal');
      expect(params['channel'], 'live');
      expect(params['quality'], 'auto');
    });

    test('input rusak jatuh ke fallback', () {
      expect(
        normalizeTheaterUrl('not a url', fallback: defaultAlkaffTheaterUrl),
        startsWith('https://alkaff.lokal.or.id/'),
      );
    });
  });

  group('gating fitur tidak didukung', () {
    test('kartu ALKAFF memakai alasan brand.liveQueue=false', () {
      final caps = ScentCapabilities.fallback('alkaff');
      expect(unsupportedFeatureReason(caps, 'giftQueue'),
          'Tidak tersedia di target ini · brand.liveQueue=false');
      expect(unsupportedFeatureReason(caps, 'liveEvents'),
          'Tidak tersedia di target ini · brand.liveQueue=false');
      expect(unsupportedFeatureReason(caps, 'scene'), isNull);
    });

    test('fitur yang mati di LOKAL tetap diberi alasan generik', () {
      final caps = ScentCapabilities.fallback('lokal');
      expect(unsupportedFeatureReason(caps, 'giftQueue'), isNull);
      expect(unsupportedFeatureReason(null, 'batch'),
          'Fitur batch tidak tersedia di target lokal');
    });
  });

  group('live status', () {
    test('parse status connected/waiting dari envelope live', () {
      final connected = ScentLiveStatus.fromJson({
        'ok': true,
        'live': {
          'enabled': true,
          'connected': true,
          'username': 'akun_live',
          'roomId': '123',
          'reason': '',
          'lastEventAt': '2026-11-30T10:00:00Z',
          'eventCount': 7,
        },
      });
      expect(connected.enabled, isTrue);
      expect(connected.connected, isTrue);
      expect(connected.username, 'akun_live');
      expect(connected.roomId, '123');
      expect(connected.eventCount, 7);
      expect(connected.supported, isTrue);

      final waiting = ScentLiveStatus.fromJson({
        'enabled': true,
        'connected': false,
        'username': 'akun_live',
        'reason': 'username offline',
      });
      expect(waiting.enabled, isTrue);
      expect(waiting.connected, isFalse);
      expect(waiting.reason, 'username offline');
      expect(waiting.supported, isTrue);
    });

    test('parse supported:false sebagai data', () {
      final status = ScentLiveStatus.fromJson({
        'ok': true,
        'supported': false,
        'target': 'alkaff',
        'reason': 'brand.liveQueue=false',
      });
      expect(status.supported, isFalse);
      expect(status.enabled, isFalse);
      expect(status.connected, isFalse);
    });
  });

  group('coin drive', () {
    test('parse leaderboard dan progress', () {
      final state = CoinDriveState.fromJson({
        'ok': true,
        'goal': 50,
        'progress': 18,
        'percent': 36,
        'newViewers': 4,
        'prompt': 'Rak 18/50 terisi.',
        'updatedAt': '2026-11-30T10:00:00Z',
        'leaderboard': [
          {'username': 'top1', 'coins': 10, 'rank': 1},
          {'username': 'top2', 'coins': 8, 'rank': 2},
        ],
      });
      expect(state.supported, isTrue);
      expect(state.goal, 50);
      expect(state.progress, 18);
      expect(state.percent, 36);
      expect(state.newViewers, 4);
      expect(state.leaderboard.length, 2);
      expect(state.leaderboard.first.username, 'top1');
      expect(state.leaderboard.first.coins, 10);
      expect(state.leaderboard.first.rank, 1);
      expect(state.prompt, contains('18/50'));
    });

    test('command engagement masuk allowlist', () {
      expect(isGatewayScentCommand('engagement'), isTrue);
      expect(gatewayScentCommands, contains('engagement'));
    });

    test('format prompt fallback memuat tier/goal', () {
      final welcome = formatCoinPrompt('welcome', username: 'budi');
      expect(welcome, contains('@budi'));
      expect(welcome, contains('1/2/5/10/20 koin'));

      final thankYou = formatCoinPrompt(
        'thankYou',
        username: 'sari',
        tier: 5,
        progress: 18,
        goal: 50,
      );
      expect(thankYou, contains('@sari'));
      expect(thankYou, contains('5 koin'));

      final goal = formatCoinPrompt('goal', goal: 50);
      expect(goal, contains('50 koin'));

      final prompt = formatCoinPrompt('coinPrompt', progress: 18, goal: 50);
      expect(prompt, contains('18/50'));
    });
  });

  group('scentLiveThemePresets', () {
    test('retro alkaff tersedia di target ALKAFF dengan keyword retro', () {
      final presets = scentLiveThemesFor('alkaff');
      expect(presets.map((preset) => preset.id), contains('retro-alkaff'));
      final retro = presets.firstWhere((preset) => preset.id == 'retro-alkaff');
      expect(retro.label, 'Retro Alkaff');
      expect(retro.keyword, 'retro');
      expect(retro.target, 'alkaff');
    });

    test('target LOKAL dan ALKAFF punya preset sendiri', () {
      expect(
        scentLiveThemesFor('lokal').every((preset) => preset.target == 'lokal'),
        isTrue,
      );
      expect(
        scentLiveThemesFor('alkaff')
            .every((preset) => preset.target == 'alkaff'),
        isTrue,
      );
      expect(scentLiveThemesFor('lokal'), isNotEmpty);
      expect(scentLiveThemesFor('alkaff'), isNotEmpty);
    });
  });
}
