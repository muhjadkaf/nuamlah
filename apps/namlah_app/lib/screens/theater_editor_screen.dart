import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../scent_console/editor_bridge.dart';
import '../theme.dart';
import '../widgets/theater_editor_embed.dart';
import '../widgets/theater_editor_embed_controller.dart';
import 'auth_gate.dart';

/// Default URL Theater Editor (app terpisah). Bisa dioverride dari UI.
/// Same-origin dengan Sarang Semut webapp untuk deploy satu server.
const String kDefaultTheaterEditorUrl = 'https://namlah.lokal.or.id/theater-editor/';

/// Admin-gated host untuk Theater Editor (Scentmod) dengan bridge postMessage scaffold.
class TheaterEditorScreen extends StatefulWidget {
  const TheaterEditorScreen({super.key});

  @override
  State<TheaterEditorScreen> createState() => _TheaterEditorScreenState();
}

class _TheaterEditorScreenState extends State<TheaterEditorScreen> {
  final _urlController = TextEditingController(text: kDefaultTheaterEditorUrl);
  final _brandProfileController = TextEditingController(text: 'scent');
  final _channelController = TextEditingController(text: 'live');
  final TheaterEditorEmbedController _embedController = TheaterEditorEmbedController();

  String _loadedUrl = kDefaultTheaterEditorUrl;
  bool _editorReady = false;
  bool _dirty = false;
  String? _draftId;
  String? _publishedId;
  String _status = 'Menunggu editor siap...';
  Map<String, dynamic>? _lastDraftConfig;

  @override
  void dispose() {
    _urlController.dispose();
    _brandProfileController.dispose();
    _channelController.dispose();
    _embedController.dispose();
    super.dispose();
  }

  bool _isAuthorized(BuildContext context) {
    if (isInstituteAdmin(context)) return true;
    final identity = context.read<ApiClient>().identity;
    final login = (identity?.login ?? '').toLowerCase().trim();
    return login == 'namlah@lokal.or.id';
  }

  String _buildEditorUrl() {
    final raw = _urlController.text.trim().isEmpty
        ? kDefaultTheaterEditorUrl
        : _urlController.text.trim();
    final uri = Uri.tryParse(raw);
    if (uri == null) return raw;
    final params = Map<String, String>.from(uri.queryParameters);
    params['brandProfile'] = _brandProfileController.text.trim().isEmpty
        ? 'scent'
        : _brandProfileController.text.trim();
    params['channel'] = _channelController.text.trim().isEmpty
        ? 'live'
        : _channelController.text.trim();
    // Origin hardening: editor ignores messages not from this host origin.
    // For same-origin /theater-editor/ deploy this matches Uri.base.origin.
    final hostOrigin = Uri.base.origin;
    if (hostOrigin.isNotEmpty && !hostOrigin.startsWith('null')) {
      params['hostOrigin'] = hostOrigin;
    }
    return uri.replace(queryParameters: params).toString();
  }

  void _loadEditor() {
    setState(() {
      _loadedUrl = _buildEditorUrl();
      _editorReady = false;
      _status = 'Memuat editor...';
    });
  }

  void _send(ScentmodEditorMessage message) {
    _embedController.send(message.toJson());
  }

  Future<Map<String, dynamic>?> _fetchBackendConfig() async {
    final brand = _brandProfileController.text.trim().isEmpty ? 'scent' : _brandProfileController.text.trim();
    final channel = _channelController.text.trim().isEmpty ? 'live' : _channelController.text.trim();
    try {
      final api = context.read<ApiClient>();
      final draftResp = await api.dio.get<dynamic>('/scentmod/v1/config/draft', queryParameters: {'profile': brand, 'channel': channel});
      final draftData = draftResp.data is Map ? Map<String, dynamic>.from(draftResp.data as Map) : <String, dynamic>{};
      final draftCfg = draftData['config'];
      if (draftCfg is Map) {
        final cfg = Map<String, dynamic>.from(draftCfg);
        _draftId = (cfg['id'] ?? _draftId)?.toString();
        final inner = cfg['config'];
        if (inner is Map) return Map<String, dynamic>.from(inner);
        return cfg;
      }
    } catch (_) {}
    try {
      final api = context.read<ApiClient>();
      final pubResp = await api.dio.get<dynamic>('/scentmod/v1/config/published', queryParameters: {'brandProfile': brand, 'channel': channel});
      final pubData = pubResp.data is Map ? Map<String, dynamic>.from(pubResp.data as Map) : <String, dynamic>{};
      final pubCfg = pubData['config'];
      if (pubCfg is Map) {
        final cfg = Map<String, dynamic>.from(pubCfg);
        _publishedId = (cfg['id'] ?? _publishedId)?.toString();
        final inner = cfg['config'];
        if (inner is Map) return Map<String, dynamic>.from(inner);
        return cfg;
      }
    } catch (_) {}
    return null;
  }

  Future<void> _sendInit() async {
    final identity = context.read<ApiClient>().identity;
    final brandProfile = _brandProfileController.text.trim().isEmpty ? 'scent' : _brandProfileController.text.trim();
    final channel = _channelController.text.trim().isEmpty ? 'live' : _channelController.text.trim();
    final backendConfig = await _fetchBackendConfig();
    if (backendConfig != null) _lastDraftConfig = backendConfig;
    _send(ScentmodEditorMessage(
      type: ScentmodEditorTypes.init,
      payload: {
        'brandProfile': brandProfile,
        'channel': channel,
        'draftId': _draftId,
        'publishedId': _publishedId,
        'user': {
          'login': identity?.login,
          'name': identity?.name,
          'roleCode': identity?.roleCode,
          'roleCodes': identity?.roleCodes ?? const [],
        },
        'permissions': {
          'canSaveDraft': true,
          'canPublish': _isAuthorized(context),
        },
      },
    ));
    _send(ScentmodEditorMessage(
      type: ScentmodEditorTypes.loadConfig,
      payload: {
        'config': _lastDraftConfig ?? {
          'schema': 'namlah.scent.scene-config',
          'version': 1,
          'brandProfile': brandProfile,
          'channel': channel,
          'status': 'draft',
          'assets': [],
          'bottles': [],
          'layout': {'props': [], 'cameraPresets': [], 'lights': []},
          'bindings': {'productPresets': [], 'commandPresets': []},
        },
      },
    ));
  }

  void _onEditorMessage(Map<String, dynamic> raw) {
    final msg = ScentmodEditorMessage.fromJson(raw);
    switch (msg.type) {
      case ScentmodEditorTypes.ready:
        setState(() {
          _editorReady = true;
          _status = 'Editor siap.';
        });
        _sendInit();
        break;
      case ScentmodEditorTypes.draftChanged:
        setState(() {
          _dirty = msg.payload['dirty'] == true;
          _draftId = msg.payload['draftId']?.toString() ?? _draftId;
          _status = _dirty ? 'Draft berubah (belum tersimpan).' : 'Draft sinkron.';
        });
        break;
      case ScentmodEditorTypes.saveDraft:
        _handleSaveDraft(msg);
        break;
      case ScentmodEditorTypes.publish:
        _handlePublish(msg);
        break;
      case ScentmodEditorTypes.previewCommand:
        _handlePreviewCommand(msg);
        break;
            case ScentmodEditorTypes.requestAssetUpload:
        unawaited(_handleAssetUpload(msg));
        break;
      case ScentmodEditorTypes.requestCreateCustomVariant:
        unawaited(_handleCreateCustomVariant(msg));
        break;
      case ScentmodEditorTypes.requestProductSearch:
        unawaited(_handleProductSearch(msg));
        break;
      default:
        break;
    }
  }

  Future<void> _handleSaveDraft(ScentmodEditorMessage msg) async {
    final config = msg.payload['config'];
    if (config is Map) _lastDraftConfig = Map<String, dynamic>.from(config);
    _draftId = msg.payload['draftId']?.toString() ?? _draftId;
    try {
      final api = context.read<ApiClient>();
      final brand = _brandProfileController.text.trim().isEmpty ? 'scent' : _brandProfileController.text.trim();
      final channel = _channelController.text.trim().isEmpty ? 'live' : _channelController.text.trim();
      final resp = await api.dio.post<dynamic>('/scentmod/v1/config/draft', data: {
        'id': int.tryParse(_draftId ?? ''),
        'brandProfile': brand,
        'channel': channel,
        'name': 'SceneConfig $brand',
        'config': _lastDraftConfig ?? config,
      });
      final data = resp.data is Map ? Map<String, dynamic>.from(resp.data as Map) : <String, dynamic>{};
      final cfg = data['config'] is Map ? Map<String, dynamic>.from(data['config'] as Map) : data;
      final ok = data['ok'] == true || resp.statusCode == 200 || resp.statusCode == 201;
      final draftId = (cfg['id'] ?? data['draftId'] ?? _draftId ?? 'draft-local').toString();
      final revision = cfg['revision'] is int ? cfg['revision'] as int : 1;
      setState(() { _draftId = draftId; _dirty = !ok; _status = ok ? 'Draft tersimpan ($draftId).' : 'Save draft tidak OK.'; });
      _send(ScentmodEditorMessage(type: ScentmodEditorTypes.saveAck, requestId: msg.requestId, payload: {'ok': ok, 'draftId': draftId, 'revision': revision}));
    } catch (e) {
      setState(() => _status = 'Save draft gagal: $e');
      _send(ScentmodEditorMessage(type: ScentmodEditorTypes.saveAck, requestId: msg.requestId, payload: {'ok': false, 'draftId': _draftId ?? 'draft-local', 'revision': 0, 'error': '$e'}));
      _showTodo('Save draft gagal: $e');
    }
  }

  Future<void> _handlePublish(ScentmodEditorMessage msg) async {
    if (!_isAuthorized(context)) {
      _send(ScentmodEditorMessage(type: ScentmodEditorTypes.publishAck, requestId: msg.requestId, payload: {'ok': false, 'error': 'Hanya Administrator namlah@lokal.or.id / admin institute yang boleh publish.'}));
      _showTodo('Publish ditolak: butuh admin institute / namlah@lokal.or.id.');
      return;
    }
    final draftId = msg.payload['draftId']?.toString() ?? _draftId;
    try {
      final api = context.read<ApiClient>();
      final brand = _brandProfileController.text.trim().isEmpty ? 'scent' : _brandProfileController.text.trim();
      final channel = _channelController.text.trim().isEmpty ? 'live' : _channelController.text.trim();
      final resp = await api.dio.post<dynamic>('/scentmod/v1/config/publish', data: {
        'config_id': int.tryParse(draftId ?? ''),
        'brandProfile': brand,
        'channel': channel,
      });
      final data = resp.data is Map ? Map<String, dynamic>.from(resp.data as Map) : <String, dynamic>{};
      final pub = data['published'] is Map ? Map<String, dynamic>.from(data['published'] as Map) : data;
      final ok = data['ok'] == true || resp.statusCode == 200;
      final publishedId = (pub['id'] ?? data['publishedId'] ?? draftId ?? '').toString();
      final revision = pub['revision'] is int ? pub['revision'] as int : 1;
      setState(() { _publishedId = publishedId; _status = ok ? 'Published ($publishedId).' : 'Publish tidak OK.'; });
      _send(ScentmodEditorMessage(type: ScentmodEditorTypes.publishAck, requestId: msg.requestId, payload: {'ok': ok, 'publishedId': publishedId, 'revision': revision, if (!ok) 'error': '${data['error'] ?? 'Publish gagal'}'}));
    } catch (e) {
      _send(ScentmodEditorMessage(type: ScentmodEditorTypes.publishAck, requestId: msg.requestId, payload: {'ok': false, 'publishedId': null, 'revision': 0, 'error': '$e'}));
      _showTodo('Publish gagal: $e');
    }
  }


  Future<void> _handleAssetUpload(ScentmodEditorMessage msg) async {
    // NOTE (token/session bridge): upload is mediated by Flutter host using
    // ApiClient (Dio). On web same-origin this uses browser cookies/session.
    // On native WebView, do not assume WebView cookie == Dio auth; keep host-
    // mediated upload or add an explicit secure token bridge. No insecure token
    // flow is implemented here.
    final data = (msg.payload['data'] ?? msg.payload['base64'] ?? '').toString();
    final fileMeta = msg.payload['fileMeta'] is Map ? Map<String, dynamic>.from(msg.payload['fileMeta'] as Map) : <String, dynamic>{};
    final filename = (msg.payload['filename'] ?? fileMeta['name'] ?? 'asset.bin').toString();
    final mimetype = (msg.payload['mimetype'] ?? fileMeta['type'] ?? 'application/octet-stream').toString();
    final brand = _brandProfileController.text.trim().isEmpty ? 'scent' : _brandProfileController.text.trim();
    if (data.isEmpty) {
      _send(ScentmodEditorMessage(type: ScentmodEditorTypes.error, requestId: msg.requestId, payload: {'code': 'NO_DATA', 'message': 'Asset upload missing base64 data.'}));
      return;
    }
    try {
      final api = context.read<ApiClient>();
      final resp = await api.dio.post<dynamic>('/scentmod/v1/asset/upload', data: {
        'brandProfile': brand,
        'filename': filename,
        'mimetype': mimetype,
        'data': data,
        'name': filename,
      });
      final body = resp.data is Map ? Map<String, dynamic>.from(resp.data as Map) : <String, dynamic>{};
      final ok = body['ok'] == true;
      final asset = body['asset'] is Map ? Map<String, dynamic>.from(body['asset'] as Map) : <String, dynamic>{};
      setState(() => _status = ok ? 'Asset terupload: ${asset['name'] ?? filename}' : 'Upload aset gagal');
      if (!ok) {
        _send(ScentmodEditorMessage(type: ScentmodEditorTypes.error, requestId: msg.requestId, payload: {'code': 'UPLOAD_FAILED', 'message': '${body['error'] ?? 'Upload gagal'}'}));
      } else {
        _send(ScentmodEditorMessage(
          type: ScentmodEditorTypes.assetUploaded,
          requestId: msg.requestId,
          payload: {'ok': true, 'asset': asset, 'fileMeta': fileMeta},
        ));
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Asset terupload: ${asset['url'] ?? asset['id'] ?? filename}')));
      }
    } catch (e) {
      setState(() => _status = 'Upload aset gagal: $e');
      _send(ScentmodEditorMessage(type: ScentmodEditorTypes.error, requestId: msg.requestId, payload: {'code': 'UPLOAD_ERROR', 'message': '$e'}));
    }
  }
  Future<void> _handleCreateCustomVariant(ScentmodEditorMessage msg) async {
    final payload = msg.payload;
    final brand = (payload['brandProfile'] ?? _brandProfileController.text.trim()).toString().trim();
    final dedupKey = (payload['dedupKey'] ?? payload['dedup_key'] ?? '').toString().trim();
    final templateId = payload['templateId'] ?? payload['template_id'];
    final components = payload['components'] is Map ? Map<String, dynamic>.from(payload['components'] as Map) : <String, dynamic>{};
    final overrides = payload['overrides'] is Map ? Map<String, dynamic>.from(payload['overrides'] as Map) : <String, dynamic>{};
    final presetKey = (payload['presetKey'] ?? '').toString().trim();
    try {
      final api = context.read<ApiClient>();
      final resp = await api.dio.post<dynamic>('/scentmod/v1/product/custom-variant', data: {
        'brandProfile': brand.isEmpty ? 'scent' : brand,
        if (dedupKey.isNotEmpty) 'dedupKey': dedupKey,
        if (templateId != null) 'templateId': templateId,
        'components': components,
        'overrides': overrides,
      });
      final body = resp.data is Map ? Map<String, dynamic>.from(resp.data as Map) : <String, dynamic>{};
      final ok = body['ok'] == true;
      final product = body['product'] is Map ? Map<String, dynamic>.from(body['product'] as Map) : <String, dynamic>{};
      setState(() => _status = ok ? 'Custom variant dibuat: ${product['name'] ?? product['id'] ?? ''}' : 'Custom variant gagal');
      _send(ScentmodEditorMessage(
        type: ScentmodEditorTypes.customVariantCreated,
        requestId: msg.requestId,
        payload: {
          'ok': ok,
          if (!ok) 'error': body['error']?.toString() ?? 'Create custom variant failed',
          'product': product,
          if (presetKey.isNotEmpty) 'presetKey': presetKey,
        },
      ));
      if (ok && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Custom variant: ${product['name'] ?? product['id']}')));
      } else if (!ok) {
        _showTodo('Custom variant gagal: ${body['error'] ?? 'unknown'}');
      }
    } catch (e) {
      setState(() => _status = 'Custom variant gagal: $e');
      _send(ScentmodEditorMessage(
        type: ScentmodEditorTypes.customVariantCreated,
        requestId: msg.requestId,
        payload: {'ok': false, 'error': '$e', if (presetKey.isNotEmpty) 'presetKey': presetKey},
      ));
      _showTodo('Custom variant gagal: $e');
    }
  }

  Future<void> _handleProductSearch(ScentmodEditorMessage msg) async {
    final payload = msg.payload;
    final query = (payload['query'] ?? '').toString().trim();
    final limit = payload['limit'] is num ? (payload['limit'] as num).toInt() : 20;
    final offset = payload['offset'] is num ? (payload['offset'] as num).toInt() : 0;
    final includeVariants = payload['includeVariants'] == true;
    try {
      final api = context.read<ApiClient>();
      final result = await api.searchEditorProducts(
        query: query,
        limit: limit,
        offset: offset,
        includeVariants: includeVariants,
      );
      final ok = result['ok'] == true;
      final items = result['items'] is List ? List<dynamic>.from(result['items'] as List) : const <dynamic>[];
      setState(() => _status = ok
          ? 'Pencarian produk: "${query}" (${items.length} hasil)'
          : 'Pencarian produk gagal: ${result['error'] ?? 'unknown'}');
      _send(ScentmodEditorMessage(
        type: ScentmodEditorTypes.productSearchResults,
        requestId: msg.requestId,
        payload: {
          'ok': ok,
          'query': query,
          'items': items,
          'total': result['total'] ?? items.length,
          'limit': result['limit'] ?? limit,
          'offset': result['offset'] ?? offset,
          if (!ok) 'error': (result['error'] ?? 'Gagal mencari produk').toString(),
        },
      ));
    } catch (e) {
      setState(() => _status = 'Pencarian produk gagal: $e');
      _send(ScentmodEditorMessage(
        type: ScentmodEditorTypes.productSearchResults,
        requestId: msg.requestId,
        payload: {
          'ok': false,
          'query': query,
          'items': const <dynamic>[],
          'error': '$e',
        },
      ));
    }
  }

  void _handlePreviewCommand(ScentmodEditorMessage msg) {
    final command = msg.payload['command'];
    final payload = msg.payload['payload'];
    setState(() => _status = 'Preview command: $command');
    // MVP scaffold: preview ditampilkan sebagai status/snackbar; integrasi theater runtime menyusul.
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Preview command: $command ${payload is Map ? '' : ''} (scaffold)')),
    );
  }

  void _showTodo(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    final authorized = _isAuthorized(context);
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        title: const Text('Theater Editor / Scentmod'),
        actions: [
          IconButton(
            tooltip: 'Kirim init ulang',
            onPressed: authorized && _editorReady ? _sendInit : null,
            icon: const Icon(Icons.sync),
          ),
        ],
      ),
      body: !authorized
          ? const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text(
                  'Akses ditolak. Theater Editor hanya untuk Administrator namlah@lokal.or.id / admin institute.',
                  textAlign: TextAlign.center,
                ),
              ),
            )
          : Column(
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(12, 12, 12, 8),
                  child: Column(
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _urlController,
                              decoration: const InputDecoration(
                                labelText: 'Editor URL',
                                isDense: true,
                                border: OutlineInputBorder(),
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          FilledButton(onPressed: _loadEditor, child: const Text('Muat')),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _brandProfileController,
                              decoration: const InputDecoration(
                                labelText: 'Brand profile',
                                isDense: true,
                                border: OutlineInputBorder(),
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: TextField(
                              controller: _channelController,
                              decoration: const InputDecoration(
                                labelText: 'Channel',
                                isDense: true,
                                border: OutlineInputBorder(),
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              _status,
                              style: TextStyle(
                                fontSize: 12,
                                color: _dirty ? Colors.orange.shade800 : kMuted,
                              ),
                            ),
                          ),
                          if (_editorReady)
                            const Padding(
                              padding: EdgeInsets.only(left: 8),
                              child: Icon(Icons.check_circle, size: 16, color: Colors.green),
                            ),
                        ],
                      ),
                    ],
                  ),
                ),
                const Divider(height: 1),
                Expanded(
                  child: TheaterEditorFrame(
                    url: _loadedUrl,
                    controller: _embedController,
                    onMessage: _onEditorMessage,
                  ),
                ),
              ],
            ),
    );
  }
}
