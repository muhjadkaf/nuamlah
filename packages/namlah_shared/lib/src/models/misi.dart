/// Model untuk menu `Misi Namlah` dan katalog template program kerja.
///
/// Misi ditentukan oleh `roleCode`, bukan oleh `planCode`; template hanya
/// cetakan yang dipilih Ratu dari menu Aktivitas.

class MissionTask {
  final int id;
  final String name;
  final String roleCode;
  final String templateCode;
  final String planCode;
  final String stepCode;
  final String stageName;
  final String proofStatus;
  final String mobileStatus;
  final String koloniCode;
  final List<int> assigneeIds;

  const MissionTask({
    required this.id,
    required this.name,
    required this.roleCode,
    required this.templateCode,
    required this.planCode,
    required this.stepCode,
    required this.stageName,
    required this.proofStatus,
    required this.mobileStatus,
    required this.koloniCode,
    required this.assigneeIds,
  });

  factory MissionTask.fromJson(Map<String, dynamic> json) {
    return MissionTask(
      id: (json['id'] as num?)?.toInt() ?? 0,
      name: (json['name'] ?? '').toString(),
      roleCode: (json['roleCode'] ?? '').toString(),
      templateCode: (json['templateCode'] ?? '').toString(),
      planCode: (json['planCode'] ?? '').toString(),
      stepCode: (json['stepCode'] ?? '').toString(),
      stageName: (json['stageName'] ?? '').toString(),
      proofStatus: (json['proofStatus'] ?? 'none').toString(),
      mobileStatus: (json['mobileStatus'] ?? '').toString(),
      koloniCode: (json['koloniCode'] ?? '').toString(),
      assigneeIds: (json['assigneeIds'] as List?)
              ?.map((e) => (e as num?)?.toInt() ?? 0)
              .where((id) => id > 0)
              .toList() ??
          const [],
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'name': name,
        'roleCode': roleCode,
        'templateCode': templateCode,
        'planCode': planCode,
        'stepCode': stepCode,
        'stageName': stageName,
        'proofStatus': proofStatus,
        'mobileStatus': mobileStatus,
        'koloniCode': koloniCode,
        'assigneeIds': assigneeIds,
      };
}

class WorkTemplate {
  final int id;
  final String templateCode;
  final String name;
  final String kind;
  /// Slug menu superapp yang memakai template ini; `*` berarti template umum.
  final String menuCode;
  /// Metadata SOP (versi, KPI, SLA, referensi dokumen) dari platform.
  final Map<String, dynamic> metadata;
  /// Bila true, pelaksana lapangan wajib memiliki tugas aktif hasil template.
  final bool requireActiveTask;
  /// Aksi khusus yang dijalankan lewat tombol di Aktivitas/Misi
  /// (mis. `invite_member`, `set_role`). Kosong untuk template biasa.
  final String actionCode;
  /// Peran ID yang menjadi sasaran aksi (mis. `kasir`, `agen`).
  final String targetRoleCode;
  /// Tahap alur data yang dipantau (undang → verifikasi → aktifkan → audit).
  final List<String> dataFlow;
  final List<String> roleCodes;
  final List<String> stepCodes;
  final String requiredProof;
  final String sop;
  final bool platformOwned;

  const WorkTemplate({
    required this.id,
    required this.templateCode,
    required this.name,
    required this.kind,
    required this.menuCode,
    required this.metadata,
    required this.requireActiveTask,
    required this.actionCode,
    required this.targetRoleCode,
    required this.dataFlow,
    required this.roleCodes,
    required this.stepCodes,
    required this.requiredProof,
    required this.sop,
    required this.platformOwned,
  });

  bool get isMisi => kind == 'misi';
  bool get hasAction => actionCode.isNotEmpty;
  String? get sopVersion => metadata['sopVersion']?.toString();

  factory WorkTemplate.fromJson(Map<String, dynamic> json) {
    List<String> strings(String key) => (json[key] as List?)
            ?.map((e) => e.toString())
            .where((value) => value.isNotEmpty)
            .toList() ??
        const <String>[];
    final rawMetadata = json['metadata'];
    return WorkTemplate(
      id: (json['id'] as num?)?.toInt() ?? 0,
      templateCode: (json['templateCode'] ?? '').toString(),
      name: (json['name'] ?? '').toString(),
      kind: (json['kind'] ?? 'aktivitas').toString(),
      menuCode: (json['menuCode'] ?? '*').toString(),
      metadata: rawMetadata is Map
          ? Map<String, dynamic>.from(rawMetadata)
          : const <String, dynamic>{},
      requireActiveTask: json['requireActiveTask'] as bool? ?? false,
      actionCode: (json['actionCode'] ?? '').toString(),
      targetRoleCode: (json['targetRoleCode'] ?? '').toString(),
      dataFlow: strings('dataFlow'),
      roleCodes: strings('roleCodes'),
      stepCodes: strings('stepCodes'),
      requiredProof: (json['requiredProof'] ?? 'none').toString(),
      sop: (json['sop'] ?? '').toString(),
      platformOwned: json['platformOwned'] as bool? ?? true,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'templateCode': templateCode,
        'name': name,
        'kind': kind,
        'menuCode': menuCode,
        'metadata': metadata,
        'requireActiveTask': requireActiveTask,
        'actionCode': actionCode,
        'targetRoleCode': targetRoleCode,
        'dataFlow': dataFlow,
        'roleCodes': roleCodes,
        'stepCodes': stepCodes,
        'requiredProof': requiredProof,
        'sop': sop,
        'platformOwned': platformOwned,
      };
}

/// Satu pengajuan akses data/record yang masih terkait aktivitas/template.
///
/// Status (`state`) ditentukan backend: `requested`/`pending`, `granted`,
/// `rejected`, `revoked`, atau `expired`. Semua keputusan tercatat di server.
class ActivityAccess {
  final int id;
  final String templateCode;
  final int? taskId;
  final String model;
  final int resId;
  final String operation;
  final String state;
  final String reason;
  final String requestedBy;
  /// Identitas pemohon/penyetuju yang dikirim Odoo bila nama tidak tersedia.
  final int? partnerId;
  final String roleCode;
  final String grantedBy;
  final String? grantedAt;
  final String? expiresAt;
  final String note;

  const ActivityAccess({
    required this.id,
    required this.templateCode,
    required this.taskId,
    required this.model,
    required this.resId,
    required this.operation,
    required this.state,
    required this.reason,
    required this.requestedBy,
    this.partnerId,
    this.roleCode = '',
    required this.grantedBy,
    required this.grantedAt,
    required this.expiresAt,
    required this.note,
  });

  /// Backend Odoo memakai `requested`; kontrak lama memakai `pending`.
  bool get isPending => state == 'pending' || state == 'requested';
  bool get isGranted => state == 'granted' || state == 'approved';
  bool get isRejected => state == 'rejected';
  bool get isRevoked => state == 'revoked' || state == 'expired';

  /// Label status yang aman ditampilkan (backend bisa menambah status baru).
  String get stateLabel {
    switch (state) {
      case 'pending':
      case 'requested':
        return 'Diajukan';
      case 'granted':
      case 'approved':
        return 'Disetujui';
      case 'rejected':
        return 'Ditolak';
      case 'revoked':
        return 'Dicabut';
      case 'expired':
        return 'Kedaluwarsa';
      default:
        return state.isEmpty ? '—' : state;
    }
  }

  factory ActivityAccess.fromJson(Map<String, dynamic> json) {
    return ActivityAccess(
      id: (json['id'] as num?)?.toInt() ?? 0,
      templateCode: (json['templateCode'] ?? '').toString(),
      taskId: (json['taskId'] as num?)?.toInt(),
      model: (json['model'] ?? '').toString(),
      resId: (json['resId'] as num?)?.toInt() ?? 0,
      operation: (json['operation'] ?? 'read').toString(),
      state: (json['state'] ?? 'pending').toString(),
      reason: (json['reason'] ?? '').toString(),
      requestedBy: (json['requestedBy'] ?? json['requestedByName'] ?? '').toString(),
      partnerId: (json['partnerId'] as num?)?.toInt(),
      roleCode: (json['roleCode'] ?? '').toString(),
      grantedBy: (json['grantedBy'] ?? '').toString(),
      grantedAt: json['grantedAt']?.toString(),
      expiresAt: json['expiresAt']?.toString(),
      note: (json['note'] ?? '').toString(),
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'templateCode': templateCode,
        'taskId': taskId,
        'model': model,
        'resId': resId,
        'operation': operation,
        'state': state,
        'reason': reason,
        'requestedBy': requestedBy,
        'partnerId': partnerId,
        'roleCode': roleCode,
        'grantedBy': grantedBy,
        'grantedAt': grantedAt,
        'expiresAt': expiresAt,
        'note': note,
      };
}
