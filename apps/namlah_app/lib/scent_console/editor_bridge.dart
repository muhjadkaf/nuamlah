/// Kontrak postMessage scaffold untuk Theater Editor <-> Namlah Webapp host.
///
/// Lihat `Docs/SCENECONFIG-V1.md` § "Kontrak postMessage".
library;

class ScentmodEditorMessage {
  const ScentmodEditorMessage({
    required this.type,
    this.version = 1,
    this.requestId = '',
    this.payload = const <String, dynamic>{},
  });

  factory ScentmodEditorMessage.fromJson(Map<String, dynamic> json) {
    final rawPayload = json['payload'];
    return ScentmodEditorMessage(
      type: '${json['type'] ?? ''}',
      version: json['version'] is int ? json['version'] as int : 1,
      requestId: '${json['requestId'] ?? ''}',
      payload: rawPayload is Map
          ? Map<String, dynamic>.from(rawPayload)
          : const <String, dynamic>{},
    );
  }

  final String type;
  final int version;
  final String requestId;
  final Map<String, dynamic> payload;

  Map<String, dynamic> toJson() => <String, dynamic>{
        'type': type,
        'version': version,
        if (requestId.isNotEmpty) 'requestId': requestId,
        'payload': payload,
      };
}

class ScentmodEditorTypes {
  static const init = 'scentmod.editor.init';
  static const loadConfig = 'scentmod.editor.loadConfig';
  static const saveAck = 'scentmod.editor.saveAck';
  static const publishAck = 'scentmod.editor.publishAck';
  static const error = 'scentmod.editor.error';
  static const assetUploaded = 'scentmod.editor.assetUploaded';
  static const customVariantCreated = 'scentmod.editor.customVariantCreated';

  static const ready = 'scentmod.editor.ready';
  static const draftChanged = 'scentmod.editor.draftChanged';
  static const saveDraft = 'scentmod.editor.saveDraft';
  static const publish = 'scentmod.editor.publish';
  static const previewCommand = 'scentmod.editor.previewCommand';
  static const requestAssetUpload = 'scentmod.editor.requestAssetUpload';
  static const requestCreateCustomVariant = 'scentmod.editor.requestCreateCustomVariant';
  static const requestProductSearch = 'scentmod.editor.requestProductSearch';
  static const productSearchResults = 'scentmod.editor.productSearchResults';
}
