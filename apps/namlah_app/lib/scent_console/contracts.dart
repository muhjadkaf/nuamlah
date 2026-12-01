/// Kontrak murni (tanpa Flutter UI) untuk Live Console v1.
///
/// Sumber kebenaran: `Docs/menus/scent-live-console-api.md`.
/// Helper di file ini hanya mem-parse/normalisasi JSON gateway serta menyiapkan
/// payload perintah; tidak ada pemanggilan HTTP dan tidak ada widget.

library;

/// Prefix gateway same-origin. Dio tetap memakai `baseUrl: ''`.
const String scentGatewayPrefix = '/scent/console/v1';

/// Source yang dikirim ke bus gateway untuk konsol Flutter.
const String scentConsoleSource = 'namlah-scent-console';

/// Source lama yang dipakai alur reward/draft Alkaff.
const String alkaffLegacySource = 'namlah-alkaff-console';

const String defaultLokalTheaterUrl = 'https://scent.lokal.or.id/';
const String defaultAlkaffTheaterUrl = 'https://alkaff.lokal.or.id/';

const List<String> scentKnownFeatures = [
  'chat',
  'scene',
  'coinTiers',
  'bottleShapes',
  'bottlePreview',
  'racks',
  'zoom',
  'quote',
  'variant',
  'giftQueue',
  'liveEvents',
  'avatarProxy',
  'liveConnector',
  'catalog',
  'batch',
  'presets',
];

const List<String> scentQueueFeatures = [
  'giftQueue',
  'liveEvents',
  'avatarProxy',
  'liveConnector',
];

/// Command yang diterima gateway `/scent/console/v1/control`.
/// Command Alkaff lama (presenter/reward/customDraft/…) tetap lewat bus lama.
const List<String> gatewayScentCommands = [
  'chat',
  'keyword',
  'scene',
  'viewer',
  'bottle',
  'bottleExit',
  'zoom',
  'zoomOut',
  'racks',
  'cameraZoomIn',
  'cameraZoomOut',
  'shape',
  'previewBottle',
  'fillBottle',
  'play',
  'reset',
  'split',
  'clearChat',
  'gift',
  'serveGift',
  'variant',
  'engagement',
  // Master plan: custom parfum / theater scene commands
  'pickBottle',
  'openCap',
  'closeCap',
  'pour',
  'mix',
  'shake',
  'inject',
  'applySticker',
  'setSceneProp',
  'setBackground',
  'createCustomProduct',
  'setBottleAsset',
  'playSequence',
  'stopClips',
  'setMaterial',
  'playClip',
  'listClips',
  'product',
  'process',
  'processStage',
];

bool isGatewayScentCommand(String command) =>
    gatewayScentCommands.contains(command);

const String queueUnavailableReason =
    'Tidak tersedia di target ini · brand.liveQueue=false';

/// Target theater yang dikenal gateway.
class ScentTarget {
  const ScentTarget({
    required this.id,
    required this.label,
    required this.brand,
    required this.theaterUrl,
    this.defaultChannel = 'live',
  });

  factory ScentTarget.fromJson(Map<String, dynamic> json) {
    return ScentTarget(
      id: _string(json['id']),
      label: _string(json['label'], fallback: _string(json['id'])),
      brand: _string(json['brand'], fallback: _string(json['id'])),
      theaterUrl: _string(json['theaterUrl'], fallback: defaultLokalTheaterUrl),
      defaultChannel: _string(json['defaultChannel'], fallback: 'live'),
    );
  }

  final String id;
  final String label;
  final String brand;
  final String theaterUrl;
  final String defaultChannel;

  Map<String, dynamic> toJson() => {
        'id': id,
        'label': label,
        'brand': brand,
        'theaterUrl': theaterUrl,
        'defaultChannel': defaultChannel,
      };

  @override
  String toString() => '$id ($brand)';
}

/// Dipakai bila `GET /targets` belum bisa dijangkau.
const List<ScentTarget> fallbackScentTargets = [
  ScentTarget(
    id: 'lokal',
    label: 'LOKAL · scent.lokal.or.id',
    brand: 'lokal',
    theaterUrl: defaultLokalTheaterUrl,
  ),
  ScentTarget(
    id: 'alkaff',
    label: 'ALKAFF · alkaff.lokal.or.id',
    brand: 'alkaff',
    theaterUrl: defaultAlkaffTheaterUrl,
  ),
];

/// Preset tema live yang bisa dipilih operator dari konsol Flutter.
///
/// Ini bukan target baru: tiap preset memakai target theater yang sudah ada
/// dan alur SOP yang sama (keyword → pilih 1/2/3 → mixing → quotation → DM).
class ScentLiveThemePreset {
  const ScentLiveThemePreset({
    required this.id,
    required this.label,
    required this.keyword,
    required this.target,
  });

  final String id;
  final String label;
  final String keyword;
  final String target;
}

const List<ScentLiveThemePreset> scentLiveThemePresets = [
  ScentLiveThemePreset(
    id: 'scent-kopi',
    label: 'Scent · Kopi Dingin',
    keyword: 'kopi dingin',
    target: 'lokal',
  ),
  ScentLiveThemePreset(
    id: 'scent-marbella',
    label: 'Scent · Marbella',
    keyword: 'marbella',
    target: 'lokal',
  ),
  ScentLiveThemePreset(
    id: 'alkaff-marbella',
    label: 'Alkaff · Marbella',
    keyword: 'marbella',
    target: 'alkaff',
  ),
  ScentLiveThemePreset(
    id: 'alkaff-oud',
    label: 'Alkaff · Oud',
    keyword: 'oud',
    target: 'alkaff',
  ),
  ScentLiveThemePreset(
    id: 'retro-alkaff',
    label: 'Retro Alkaff',
    keyword: 'retro',
    target: 'alkaff',
  ),
];

List<ScentLiveThemePreset> scentLiveThemesFor(String target) => scentLiveThemePresets
    .where((preset) => preset.target == target)
    .toList(growable: false);

/// Menerima baik envelop `{ok, targets:[...]}` maupun list polos.
List<ScentTarget> parseScentTargets(Object? payload) {
  final Iterable<dynamic> raw;
  if (payload is List) {
    raw = payload;
  } else if (payload is Map && payload['targets'] is List) {
    raw = payload['targets'] as List;
  } else {
    return const [];
  }

  final targets = <ScentTarget>[];
  for (final item in raw) {
    if (item is! Map) continue;
    final id = _string(item['id']);
    if (id.isEmpty || targets.any((target) => target.id == id)) continue;
    targets.add(ScentTarget.fromJson(Map<String, dynamic>.from(item)));
  }
  return targets;
}

/// Deskripsi kemampuan target hasil normalisasi gateway.
class ScentCapabilities {
  const ScentCapabilities({
    this.target = 'lokal',
    this.brand = 'lokal',
    this.service = '',
    this.contractState = 'nested',
    this.cursorStart = 0,
    this.controlPath = '/control',
    this.statePath = '/control/state',
    this.features = const <String, bool>{},
    this.commands = const <String>[],
    this.scenes = const <String>[],
    this.coinTiers = const <int>[],
    this.shapeCount = 100,
    this.emptyRackCount = 50,
    this.quality = const <String>[],
    this.orientations = const <String>[],
    this.limits = const <String, int>{},
    this.upstreamOk = false,
    this.upstreamError = '',
    this.raw = const <String, dynamic>{},
  });

  factory ScentCapabilities.fromJson(Map<String, dynamic> json) {
    final contract = json['contract'];
    final contractMap = contract is Map
        ? Map<String, dynamic>.from(contract)
        : <String, dynamic>{'state': contract};
    final upstream = json['upstream'] is Map
        ? Map<String, dynamic>.from(json['upstream'] as Map)
        : <String, dynamic>{};
    final upstreamError = upstream['error'];

    return ScentCapabilities(
      target: _string(json['target'], fallback: 'lokal'),
      brand: _string(json['brand'], fallback: 'lokal'),
      service: _string(json['service']),
      contractState: _string(contractMap['state'], fallback: 'nested'),
      cursorStart: _asInt(contractMap['cursorStart'], fallback: 0),
      controlPath: _string(contractMap['controlPath'], fallback: '/control'),
      statePath: _string(contractMap['statePath'], fallback: '/control/state'),
      features: _boolMap(json['features']),
      commands: _stringList(json['commands']),
      scenes: _stringList(json['scenes'], fallback: defaultScenes),
      coinTiers: _intList(json['coinTiers'], fallback: defaultCoinTiers),
      shapeCount: _asInt(json['shapeCount'], fallback: 100),
      emptyRackCount: _asInt(json['emptyRackCount'], fallback: 50),
      quality: _stringList(json['quality'], fallback: defaultQuality),
      orientations: _stringList(json['orientations'], fallback: defaultOrientations),
      limits: _intMap(json['limits']),
      upstreamOk: upstream['ok'] == true,
      upstreamError: upstreamError is Map
          ? _string(upstreamError['message'])
          : _string(upstreamError),
      raw: Map<String, dynamic>.from(json),
    );
  }

  /// Fallback saat gateway/capabilities belum tersedia: tetap pakai asumsi
  /// kontrak sesuai tabel di dokumen, dan tandai upstream sebagai tidak aktif.
  factory ScentCapabilities.fallback(String target) {
    final isAlkaff = target == 'alkaff';
    return ScentCapabilities(
      target: isAlkaff ? 'alkaff' : 'lokal',
      brand: isAlkaff ? 'alkaff' : 'lokal',
      contractState: isAlkaff ? 'flat' : 'nested',
      cursorStart: isAlkaff ? -1 : 0,
      features: {
        for (final feature in scentKnownFeatures)
          feature: !(isAlkaff && scentQueueFeatures.contains(feature)),
      },
      upstreamOk: false,
      upstreamError: 'Capabilities gateway belum dimuat.',
    );
  }

  final String target;
  final String brand;
  final String service;
  final String contractState;
  final int cursorStart;
  final String controlPath;
  final String statePath;
  final Map<String, bool> features;
  final List<String> commands;
  final List<String> scenes;
  final List<int> coinTiers;
  final int shapeCount;
  final int emptyRackCount;
  final List<String> quality;
  final List<String> orientations;
  final Map<String, int> limits;
  final bool upstreamOk;
  final String upstreamError;
  final Map<String, dynamic> raw;

  bool hasFeature(String feature) => features[feature] == true;
}

const List<String> defaultScenes = [
  'boot',
  'scan',
  'mix',
  'analyze',
  'result',
  'bottle',
  'racks',
];
const List<int> defaultCoinTiers = [1, 2, 5, 10, 20];
const List<String> defaultQuality = ['auto', 'low', 'medium', 'high', 'ultra'];
const List<String> defaultOrientations = ['auto', 'vertical', 'horizontal'];

/// Satu state theater yang sudah diratakan (nested LOKAL maupun flat ALKAFF).
class ScentStateSnapshot {
  const ScentStateSnapshot({
    this.contract = 'nested',
    this.scene = 'boot',
    this.status = '',
    this.theme = '—',
    this.cta = '—',
    this.products = 0,
    this.quoteUrl = '',
    this.variant = 'EDT',
    this.split = false,
    this.presenterMode = 'autopilot',
    this.robotAction = 'idle',
    this.speaking = false,
    this.mixFill = 0,
    this.labelUser = 'penonton',
    this.bottleShape = 1,
    this.layout = 'bottle',
    this.cameraZoom = 1,
    this.auto = false,
    this.quality = 'auto',
    this.webgl = true,
    this.giftQueue = 0,
    this.rewardId = '',
    this.rewardStatus = '',
    this.rewardDecision = '',
    this.draftRef = '',
    this.raw = const <String, dynamic>{},
  });

  factory ScentStateSnapshot.fromJson(Map<String, dynamic> json) {
    final source = json['state'] is Map
        ? Map<String, dynamic>.from(json['state'] as Map)
        : json;
    final flat = flattenScentState(source);
    final mode = _string(flat['presenterMode'], fallback: 'autopilot');

    return ScentStateSnapshot(
      contract: _string(json['contract'], fallback: 'nested'),
      scene: _string(flat['scene'], fallback: 'boot'),
      status: _string(flat['status']),
      theme: _string(flat['theme'], fallback: '—'),
      cta: _string(flat['cta'], fallback: '—'),
      products: _asInt(flat['products']),
      quoteUrl: _string(flat['quoteUrl']),
      variant: _string(flat['variant'], fallback: 'EDT'),
      split: flat['split'] == true,
      presenterMode: ['host', 'robot', 'autopilot'].contains(mode)
          ? mode
          : 'autopilot',
      robotAction: _string(flat['robotAction'], fallback: 'idle'),
      speaking: flat['speaking'] == true,
      mixFill: _asInt(flat['mixFill']),
      labelUser: _string(flat['labelUser'], fallback: 'penonton'),
      bottleShape: _asInt(flat['bottleShape'], fallback: 1),
      layout: _string(flat['layout'], fallback: 'bottle'),
      cameraZoom: _asDouble(flat['cameraZoom'], fallback: 1),
      auto: flat['auto'] == true,
      quality: _string(flat['quality'], fallback: 'auto'),
      webgl: flat['webgl'] != false,
      giftQueue: _asInt(flat['giftQueue']),
      rewardId: _string(flat['rewardId']),
      rewardStatus: _string(flat['rewardStatus']),
      rewardDecision: _string(flat['rewardDecision']),
      draftRef: _string(flat['draftRef']),
      raw: Map<String, dynamic>.from(flat),
    );
  }

  final String contract;
  final String scene;
  final String status;
  final String theme;
  final String cta;
  final int products;
  final String quoteUrl;
  final String variant;
  final bool split;
  final String presenterMode;
  final String robotAction;
  final bool speaking;
  final int mixFill;
  final String labelUser;
  final int bottleShape;
  final String layout;
  final double cameraZoom;
  final bool auto;
  final String quality;
  final bool webgl;
  final int giftQueue;
  final String rewardId;
  final String rewardStatus;
  final String rewardDecision;
  final String draftRef;
  final Map<String, dynamic> raw;
}

/// Group state LOKAL yang bersarang menjadi satu map datar supaya panel status
/// identik untuk kedua kontrak. Field tingkat atas tetap menang bila duplikat.
Map<String, dynamic> flattenScentState(Map source) {
  const groups = {'state', 'theater', 'scene', 'control', 'display', 'reward'};
  final flat = <String, dynamic>{};
  for (final entry in source.entries) {
    final key = '${entry.key}';
    if (entry.value is Map && groups.contains(key)) {
      for (final nested in flattenScentState(entry.value as Map).entries) {
        flat.putIfAbsent(nested.key, () => nested.value);
      }
    } else {
      flat[key] = entry.value;
    }
  }
  return flat;
}

/// Gating fitur: capabilities belum dimuat = fitur dianggap tidak tersedia.
bool featureEnabled(ScentCapabilities? capabilities, String feature) =>
    capabilities?.hasFeature(feature) ?? false;

/// Alasan kartu abu-abu, atau `null` bila fitur boleh dipakai.
String? unsupportedFeatureReason(ScentCapabilities? capabilities, String feature) {
  if (scentQueueFeatures.contains(feature) && capabilities?.target == 'alkaff') {
    return queueUnavailableReason;
  }
  if (!featureEnabled(capabilities, feature)) {
    return 'Fitur $feature tidak tersedia di target '
        '${capabilities?.target ?? 'lokal'}';
  }
  return null;
}

/// Satu perintah bus (tanpa `channel`/`source`).
class ScentConsoleCommand {
  const ScentConsoleCommand(this.command, [this.payload = const {}]);

  final String command;
  final Map<String, dynamic> payload;
}

/// Preset bawaan; daftar yang sama dijamin tersedia di kedua target.
class ScentPreset {
  const ScentPreset({
    required this.id,
    required this.label,
    required this.commands,
  });

  final String id;
  final String label;
  final List<ScentConsoleCommand> commands;
}

const List<ScentPreset> builtInScentPresets = [
  ScentPreset(
    id: 'obs-vertical',
    label: 'OBS vertikal',
    commands: [
      ScentConsoleCommand('reset'),
      ScentConsoleCommand('scene', {'scene': 'racks'}),
      ScentConsoleCommand('scene', {'scene': 'bottle'}),
    ],
  ),
  ScentPreset(
    id: 'showcase-12',
    label: 'Showcase #12',
    commands: [
      ScentConsoleCommand('reset'),
      ScentConsoleCommand('previewBottle', {'number': 12, 'zoom': true}),
      ScentConsoleCommand('cameraZoomOut'),
    ],
  ),
  ScentPreset(
    id: 'quote-mode',
    label: 'Mode quotation',
    commands: [
      ScentConsoleCommand('scene', {'scene': 'result'}),
      ScentConsoleCommand('variant', {'variant': 'EDP'}),
    ],
  ),
  ScentPreset(
    id: 'clean-start',
    label: 'Mulai bersih',
    commands: [
      ScentConsoleCommand('reset'),
      ScentConsoleCommand('clearChat'),
    ],
  ),
];

/// Maksimal command per batch sesuai kontrak gateway.
const int scentBatchLimit = 20;

ScentPreset? scentPresetById(String id) {
  for (final preset in builtInScentPresets) {
    if (preset.id == id) return preset;
  }
  return null;
}

/// Ekspansi preset menjadi daftar command siap dimasukkan ke body `/control/batch`.
List<Map<String, dynamic>> expandScentPreset(String id) {
  final preset = scentPresetById(id);
  if (preset == null) {
    throw ArgumentError.value(id, 'id', 'Preset tidak dikenal');
  }
  return [
    for (final command in preset.commands)
      <String, dynamic>{
        'command': command.command,
        'payload': Map<String, dynamic>.from(command.payload),
      },
  ];
}

/// Body universal `POST /control/batch`.
Map<String, dynamic> scentBatchBody({
  required String channel,
  required List<Map<String, dynamic>> commands,
  String source = scentConsoleSource,
}) {
  return {
    'channel': channel,
    'source': source,
    'commands': commands.take(scentBatchLimit).toList(),
  };
}

/// Parsing daftar preset dari `GET /presets`; fallback ke preset bawaan.
List<ScentPreset> parseScentPresets(Object? payload) {
  final Iterable<dynamic> raw;
  if (payload is List) {
    raw = payload;
  } else if (payload is Map && payload['presets'] is List) {
    raw = payload['presets'] as List;
  } else {
    return builtInScentPresets;
  }
  final parsed = <ScentPreset>[];
  for (final item in raw) {
    if (item is! Map) continue;
    final id = _string(item['id']);
    if (id.isEmpty) continue;
    final builtIn = scentPresetById(id);
    parsed.add(
      ScentPreset(
        id: id,
        label: _string(item['label'], fallback: id),
        commands: List<ScentConsoleCommand>.from(builtIn?.commands ?? const []),
      ),
    );
  }
  return parsed.isEmpty ? builtInScentPresets : parsed;
}

/// Pastikan URL theater memakai skema dan query minimal yang dibutuhkan.
String normalizeTheaterUrl(
  String? raw, {
  String channel = 'live',
  String orientation = 'vertical',
  String quality = 'auto',
  String fallback = defaultLokalTheaterUrl,
}) {
  var value = (raw ?? '').trim();
  if (value.isEmpty) value = fallback;
  if (!value.contains('://')) value = 'https://$value';
  final parsed = Uri.tryParse(value);
  if (parsed == null ||
      !parsed.hasScheme ||
      parsed.host.isEmpty ||
      (!parsed.host.contains('.') && parsed.host != 'localhost')) {
    return fallback;
  }
  final params = Map<String, String>.from(parsed.queryParameters);
  params.putIfAbsent('channel', () => channel);
  params.putIfAbsent('orientation', () => orientation);
  params.putIfAbsent('quality', () => quality);
  return parsed.replace(queryParameters: params).toString();
}

String _string(Object? value, {String fallback = ''}) {
  if (value == null) return fallback;
  final text = '$value'.trim();
  return text.isEmpty ? fallback : text;
}

int _asInt(Object? value, {int fallback = 0}) {
  if (value is num) return value.round();
  if (value is String) return int.tryParse(value.trim()) ?? fallback;
  return fallback;
}

double _asDouble(Object? value, {double fallback = 0}) {
  if (value is num) return value.toDouble();
  if (value is String) return double.tryParse(value.trim()) ?? fallback;
  return fallback;
}

List<String> _stringList(Object? value, {List<String>? fallback}) {
  if (value is! List) return List<String>.from(fallback ?? const <String>[]);
  final result = <String>[];
  for (final item in value) {
    final text = _string(item);
    if (text.isNotEmpty) result.add(text);
  }
  return result.isEmpty ? List<String>.from(fallback ?? const <String>[]) : result;
}

List<int> _intList(Object? value, {List<int>? fallback}) {
  if (value is! List) return List<int>.from(fallback ?? const <int>[]);
  final result = <int>[];
  for (final item in value) {
    final number = _asInt(item, fallback: -1);
    if (number >= 0) result.add(number);
  }
  return result.isEmpty ? List<int>.from(fallback ?? const <int>[]) : result;
}

Map<String, bool> _boolMap(Object? value) {
  if (value is! Map) return const <String, bool>{};
  return {
    for (final entry in value.entries) '${entry.key}': entry.value == true,
  };
}

Map<String, int> _intMap(Object? value) {
  if (value is! Map) return const <String, int>{};
  return {
    for (final entry in value.entries)
      '${entry.key}': _asInt(entry.value),
  };
}

const List<String> coinPromptKinds = [
  'welcome',
  'coinPrompt',
  'thankYou',
  'goal',
];

/// Status connector TikTok LIVE dari gateway `/live/status`.
class ScentLiveStatus {
  const ScentLiveStatus({
    this.enabled = false,
    this.connected = false,
    this.username = '',
    this.roomId = '',
    this.reason = '',
    this.lastEventAt = '',
    this.eventCount = 0,
    this.supported = true,
    this.raw = const <String, dynamic>{},
  });

  factory ScentLiveStatus.fromJson(Map<String, dynamic> json) {
    final source = json['live'] is Map
        ? Map<String, dynamic>.from(json['live'] as Map)
        : json;
    return ScentLiveStatus(
      enabled: source['enabled'] == true,
      connected: source['connected'] == true,
      username: _string(source['username']),
      roomId: _string(source['roomId'] ?? source['room_id']),
      reason: _string(source['reason']),
      lastEventAt: _string(source['lastEventAt'] ?? source['last_event_at']),
      eventCount: _asInt(source['eventCount'] ?? source['event_count']),
      supported: json['supported'] != false && source['supported'] != false,
      raw: Map<String, dynamic>.from(source),
    );
  }

  final bool enabled;
  final bool connected;
  final String username;
  final String roomId;
  final String reason;
  final String lastEventAt;
  final int eventCount;
  final bool supported;
  final Map<String, dynamic> raw;
}

/// Entri leaderboard coin drive.
class CoinDriveLeaderboardEntry {
  const CoinDriveLeaderboardEntry({
    this.username = '',
    this.coins = 0,
    this.rank = 0,
  });

  factory CoinDriveLeaderboardEntry.fromJson(Map<String, dynamic> json) {
    return CoinDriveLeaderboardEntry(
      username: _string(json['username']),
      coins: _asInt(json['coins']),
      rank: _asInt(json['rank']),
    );
  }

  final String username;
  final int coins;
  final int rank;
}

/// State coin drive dari gateway `/coin-drive/state`.
class CoinDriveState {
  const CoinDriveState({
    this.goal = 50,
    this.progress = 0,
    this.percent = 0,
    this.leaderboard = const <CoinDriveLeaderboardEntry>[],
    this.newViewers = 0,
    this.prompt = '',
    this.updatedAt = '',
    this.supported = true,
    this.raw = const <String, dynamic>{},
  });

  factory CoinDriveState.fromJson(Map<String, dynamic> json) {
    final source = json['coinDrive'] is Map
        ? Map<String, dynamic>.from(json['coinDrive'] as Map)
        : json;
    final boardRaw = source['leaderboard'];
    final board = <CoinDriveLeaderboardEntry>[];
    if (boardRaw is List) {
      for (final item in boardRaw) {
        if (item is Map) {
          board.add(
            CoinDriveLeaderboardEntry.fromJson(
              Map<String, dynamic>.from(item),
            ),
          );
        }
      }
    }
    final goal = _asInt(source['goal'], fallback: 50);
    final progress = _asInt(source['progress']);
    final percent = source['percent'] is num
        ? _asInt(source['percent'])
        : (goal > 0 ? ((progress * 100) / goal).round() : 0);

    return CoinDriveState(
      goal: goal,
      progress: progress,
      percent: percent.clamp(0, 100),
      leaderboard: board,
      newViewers: _asInt(source['newViewers'] ?? source['new_viewers']),
      prompt: _string(source['prompt']),
      updatedAt: _string(source['updatedAt'] ?? source['updated_at']),
      supported: json['supported'] != false && source['supported'] != false,
      raw: Map<String, dynamic>.from(source),
    );
  }

  final int goal;
  final int progress;
  final int percent;
  final List<CoinDriveLeaderboardEntry> leaderboard;
  final int newViewers;
  final String prompt;
  final String updatedAt;
  final bool supported;
  final Map<String, dynamic> raw;
}

/// Fallback lokal prompt koin; tidak memakai Flutter UI.
String formatCoinPrompt(
  String kind, {
  String username = 'viewer',
  int tier = 1,
  int progress = 0,
  int goal = 50,
}) {
  final safeUser = username.trim().isEmpty ? 'viewer' : username.trim();
  final safeGoal = goal <= 0 ? 50 : goal;
  final safeProgress = progress < 0 ? 0 : progress;
  final safeTier = tier <= 0 ? 1 : tier;
  switch (kind) {
    case 'welcome':
      return 'Halo @$safeUser! Kirim 1/2/5/10/20 koin untuk bantu isi rak parfum.';
    case 'thankYou':
      return 'Makasih @$safeUser! $safeTier koin masuk. Botol kamu masuk rak terisi.';
    case 'goal':
      return 'Rak penuh! $safeGoal koin terkumpul. Koin berikutnya jadi mode showcase.';
    case 'coinPrompt':
    default:
      return 'Rak $safeProgress/$safeGoal terisi. Kirim koin 1 untuk preview botol #12, atau 5 koin untuk pilih bentuk.';
  }
}

/// Preview prompt dari state coin drive; fallback ke prompt lokal bila kosong.
String coinPromptPreview(
  CoinDriveState state, {
  String kind = 'coinPrompt',
  String username = 'viewer',
  int tier = 1,
}) {
  final prompt = state.prompt.trim();
  if (prompt.isNotEmpty) return prompt;
  return formatCoinPrompt(
    kind,
    username: username,
    tier: tier,
    progress: state.progress,
    goal: state.goal,
  );
}
