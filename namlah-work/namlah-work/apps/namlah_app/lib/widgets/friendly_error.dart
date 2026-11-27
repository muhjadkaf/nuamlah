/// Terjemahkan exception Dio/HTTP jadi pesan yang manusiawi (Bahasa Indonesia).
String friendlyError(Object error) {
  final raw = error.toString().toLowerCase();

  if (raw.contains('tidak terhubung ke partner koloni') ||
      raw.contains('403') && (raw.contains('discuss') || raw.contains('channel'))) {
    return 'Akun Anda belum terhubung ke Semut/Koloni.\nChannel Komunitas khusus anggota koloni — hubungi admin koloni Anda.';
  }
  if (raw.contains('403')) {
    return 'Akses ditolak. Akun Anda belum memenuhi syarat untuk konten ini.';
  }
  if (raw.contains('401') || raw.contains('sesi tidak') || raw.contains('sesi berakhir')) {
    return 'Sesi berakhir. Silakan masuk lagi.';
  }
  if (raw.contains('timeout') || raw.contains('koneksi lambat')) {
    return 'Koneksi lambat / terputus. Periksa jaringan, lalu coba lagi.';
  }
  if (raw.contains('404')) {
    return 'Data belum tersedia di server.';
  }
  if (raw.contains('socket') || raw.contains('network') || raw.contains('failed host lookup')) {
    return 'Tidak bisa terhubung ke server. Periksa jaringan Anda.';
  }
  return 'Terjadi kesalahan saat memuat data. Coba lagi.';
}
