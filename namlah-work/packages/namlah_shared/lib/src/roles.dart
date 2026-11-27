/// Kode role moda transportasi — sumber kebenaran tunggal (urutan tampilan standar).
/// Kode ini terdaftar juga di `x_namlah.membership` (Odoo) & ROLE_IDS (API).
const List<String> transportRoleCodes = ['ojek', 'becak', 'taxi', 'angkot', 'buskota', 'kereta', 'shuttle', 'antarkota'];

/// True bila role termasuk moda transportasi.
bool isTransportRole(String? role) =>
    transportRoleCodes.contains((role ?? '').toLowerCase());

/// Label bahasa Indonesia untuk kode role Namlah — sumber kebenaran tunggal
/// dipakai semua app (member/ratu/kurir/kasir/umkm/agen/surveyor/...).
///
/// `fallback` dipakai hanya untuk kode yang tidak dikenal (atau `null`).
/// Tiap app memilih fallback sesuai konteksnya (default: 'Semut Koloni').
String roleLabel(String? role, {String fallback = 'Semut Koloni'}) {
  switch ((role ?? '').toLowerCase()) {
    case 'admin':
      return 'Administrator';
    case 'ratu':
      return 'Ratu Semut';
    case 'koperasi':
      return 'Koperasi';
    case 'kurir':
      return 'Kurir';
    case 'ojek':
      return 'Ojek';
    case 'becak':
      return 'Becak';
    case 'taxi':
      return 'Taxi';
    case 'angkot':
      return 'Angkot';
    case 'buskota':
      return 'Bus Kota';
    case 'kereta':
      return 'Kereta';
    case 'shuttle':
      return 'Shuttle';
    case 'antarkota':
      return 'Bus Antar Kota';
    case 'angkutan':
      return 'Angkutan';
    case 'kasir':
      return 'Kasir';
    case 'umkm':
      return 'UMKM';
    case 'surveyor':
      return 'Surveyor';
    case 'merchant':
    case 'store':
      return 'Toko';
    case 'member':
      return 'Semut Koloni';
    default:
      return fallback;
  }
}
