part of '../namlah_api.dart';

/// Klien untuk `Misi Namlah` dan katalog template program kerja.
///
/// Cache misi memakai key sendiri, tidak memakai cache Kanban `Aktivitas`.
typedef _AppliedTask = ({int id, String kind, String roleCode, String planCode});

mixin NamlahApiMisi on NamlahApiContract {
  Future<List<WorkTemplate>> fetchWorkTemplates({String? kind}) async {
    final params = <String, dynamic>{};
    if (kind != null && kind.trim().isNotEmpty) params['kind'] = kind.trim();
    final res = await dio.get<dynamic>(
      '/api/activity/templates',
      queryParameters: params,
    );
    final data = jsonMap(res);
    if (data['ok'] != true) {
      throw Exception(data['error'] ?? 'Katalog template gagal dimuat.');
    }
    return (data['templates'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => WorkTemplate.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  Future<({bool ok, String? error, List<_AppliedTask> tasks})> applyWorkTemplate({
    required int templateId,
    String? koloniCode,
    int? assigneePartnerId,
    List<String>? roleCodes,
  }) async {
    final body = <String, dynamic>{};
    if (koloniCode != null && koloniCode.trim().isNotEmpty) {
      body['koloniCode'] = koloniCode.trim();
    }
    if (assigneePartnerId != null) body['assigneePartnerId'] = assigneePartnerId;
    if (roleCodes != null && roleCodes.isNotEmpty) body['roleCodes'] = roleCodes;

    try {
      final res = await dio.post<dynamic>(
        '/api/activity/templates/$templateId/apply',
        data: body,
      );
      final data = jsonMap(res);
      if (data['ok'] != true) {
        return (
          ok: false,
          error: (data['error'] ?? 'Template gagal dipakai.').toString(),
          tasks: const <_AppliedTask>[],
        );
      }
      final tasks = <_AppliedTask>[];
      for (final raw in (data['tasks'] as List? ?? const []).whereType<Map>()) {
        final row = Map<String, dynamic>.from(raw);
        tasks.add((
          id: (row['id'] as num?)?.toInt() ?? 0,
          kind: (row['kind'] ?? '').toString(),
          roleCode: (row['roleCode'] ?? '').toString(),
          planCode: (row['planCode'] ?? '').toString(),
        ));
      }
      return (ok: true, error: null, tasks: tasks);
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Template gagal dipakai.'),
        tasks: const <_AppliedTask>[],
      );
    }
  }

  Future<TemplateActionResult> executeTemplateAction({
    required int templateId,
    required String actionCode,
    String? koloniCode,
    String? email,
    String? name,
    String? roleCode,
    String? targetRoleCode,
    String? membershipId,
    String? partnerId,
    String? mode,
    String? reason,
    int? taskId,
  }) async {
    final body = <String, dynamic>{
      'actionCode': actionCode,
      if (koloniCode != null && koloniCode.trim().isNotEmpty)
        'koloniCode': koloniCode.trim(),
      if (email != null && email.trim().isNotEmpty) 'email': email.trim(),
      if (name != null && name.trim().isNotEmpty) 'name': name.trim(),
      if (roleCode != null && roleCode.trim().isNotEmpty) 'roleCode': roleCode.trim(),
      if (targetRoleCode != null && targetRoleCode.trim().isNotEmpty)
        'roleCode': targetRoleCode.trim(),
      if (membershipId != null && membershipId.trim().isNotEmpty)
        'membershipId': membershipId,
      if (partnerId != null && partnerId.trim().isNotEmpty)
        'partnerId': partnerId,
      if (mode != null && mode.trim().isNotEmpty) 'mode': mode.trim(),
      if (reason != null && reason.trim().isNotEmpty) 'reason': reason.trim(),
      if (taskId != null) 'taskId': taskId,
    };
    try {
      final res = await dio.post<dynamic>(
        '/api/activity/templates/$templateId/membership',
        data: body,
      );
      final data = jsonMap(res);
      if (data['ok'] != true) {
        return (
          ok: false,
          error: (data['error'] ?? 'Aksi template gagal.').toString(),
          actionCode: actionCode,
          taskId: null,
          result: null,
        );
      }
      final rawResult = data['result'];
      return (
        ok: true,
        error: null,
        actionCode: (data['actionCode'] ?? actionCode).toString(),
        taskId: (data['taskId'] as num?)?.toInt(),
        result: rawResult is Map ? Map<String, dynamic>.from(rawResult) : null,
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Aksi template gagal.'),
        actionCode: actionCode,
        taskId: null,
        result: null,
      );
    }
  }

  Future<List<TemplateAuditRow>> fetchTemplateAudit(int templateId) async {
    final res = await dio.get<dynamic>(
      '/api/activity/templates/$templateId/audit',
    );
    final data = jsonMap(res);
    if (data['ok'] != true) {
      throw Exception(data['error'] ?? 'Audit template gagal dimuat.');
    }
    return (data['audit'] as List? ?? const [])
        .whereType<Map>()
        .map((e) {
          final row = Map<String, dynamic>.from(e);
          final payload = row['payload'];
          return (
            id: (row['id'] as num?)?.toInt() ?? 0,
            type: (row['type'] ?? '').toString(),
            waktu: (row['waktu'] ?? '').toString(),
            aktor: (row['aktor'] ?? '').toString(),
            koloni: (row['koloni'] ?? '').toString(),
            taskId: (row['taskId'] as num?)?.toInt(),
            payload: payload is Map ? Map<String, dynamic>.from(payload) : <String, dynamic>{},
          );
        })
        .toList();
  }

  Future<List<MissionTask>> fetchMissions({
    String? roleCode,
    String? koloniCode,
    int limit = 100,
    bool forceRefresh = false,
  }) async {
    final role = (roleCode ?? identity?.roleCode ?? '').trim().toLowerCase();
    final koloni = (koloniCode ?? identity?.koloniCode ?? '').trim();
    final key = '${NamlahApi._misiCacheKey}_${koloni}_$role';

    if (!forceRefresh) {
      try {
        final prefs = await SharedPreferences.getInstance();
        final raw = prefs.getString(key);
        if (raw != null && raw.isNotEmpty) {
          final cached = (json.decode(raw) as List)
              .whereType<Map>()
              .map((e) => MissionTask.fromJson(Map<String, dynamic>.from(e)))
              .toList();
          if (cached.isNotEmpty) return cached;
        }
      } catch (_) {
        // Cache rusak → jatuh ke jaringan.
      }
    }

    final params = <String, dynamic>{'limit': '$limit'};
    if (role.isNotEmpty) params['roleCode'] = role;
    if (koloni.isNotEmpty) params['koloniCode'] = koloni;

    final res = await dio.get<dynamic>('/api/missions', queryParameters: params);
    final data = jsonMap(res);
    if (data['ok'] != true) {
      throw Exception(data['error'] ?? 'Misi gagal dimuat.');
    }
    final list = (data['missions'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => MissionTask.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(key, json.encode(list.map((e) => e.toJson()).toList()));
    } catch (_) {
      // Cache opsional; kegagalan menulis tidak boleh menggagalkan permintaan.
    }
    return list;
  }

  Future<MissionTask?> fetchMissionDetail(int missionId) async {
    final res = await dio.get<dynamic>('/api/missions/$missionId');
    final data = jsonMap(res);
    if (data['ok'] != true) {
      throw Exception(data['error'] ?? 'Detail misi gagal dimuat.');
    }
    final raw = data['mission'];
    if (raw is! Map) return null;
    return MissionTask.fromJson(Map<String, dynamic>.from(raw));
  }
}
