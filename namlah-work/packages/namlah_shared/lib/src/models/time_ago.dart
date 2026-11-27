String timeAgo(String iso) {
  if (iso.isEmpty) return '';
  final s = iso.trim();
  // Server (Odoo) menulis create_date sebagai naive UTC ('YYYY-MM-DD HH:MM:SS').
  // Dart mencoba tanpa offset = dianggap waktu lokal, jadi harus dinyatakan UTC eksplisit.
  final hasZone = s.endsWith('Z') || RegExp(r'[+-]\d{2}:?\d{2}$').hasMatch(s);
  var parsed = DateTime.tryParse(s);
  if (parsed != null && !hasZone) {
    parsed = DateTime.utc(parsed.year, parsed.month, parsed.day, parsed.hour, parsed.minute, parsed.second, parsed.millisecond);
  }
  if (parsed == null) return iso;
  final diff = DateTime.now().difference(parsed.toLocal());
  if (diff.inMinutes < 1) return 'baru saja';
  if (diff.inMinutes < 60) return '${diff.inMinutes} menit lalu';
  if (diff.inHours < 24) return '${diff.inHours} jam lalu';
  if (diff.inDays < 30) return '${diff.inDays} hari lalu';
  return '${parsed.day.toString().padLeft(2, '0')}-${parsed.month.toString().padLeft(2, '0')}-${parsed.year}';
}
