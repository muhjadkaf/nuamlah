import 'dart:io';
import 'dart:typed_data';

import 'package:path_provider/path_provider.dart';

/// Simpan bytes ke file sementara (mobile/desktop) & kembalikan path.
Future<String> saveBytes(Uint8List bytes, String filename) async {
  final dir = await getTemporaryDirectory();
  final sep = dir.path.endsWith('/') || dir.path.endsWith('\\') ? '' : '/';
  final file = File('${dir.path}$sep$filename');
  await file.writeAsBytes(bytes, flush: true);
  return file.path;
}
