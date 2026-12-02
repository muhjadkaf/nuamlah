/// Identitas sesi portal Odoo (hasil /api/auth/session + /api/auth/identity) —
/// dipakai bersama oleh semua app Namlah/LokalMart.
///
/// `namaSapaan` mulai dipakai LokalMart; app lawas boleh mengabaikannya.
class SessionIdentity {
  final bool authenticated;
  final String? semutId;
  final String? koloniCode;
  final String? roleCode;
  final int? partnerId;
  final int? uid;
  final String? name;
  final String? login;
  final bool verified;
  final String? namaSapaan;
  final String? expiresAt;

  /// Semua role yang dimiliki user (dari /api/auth/identity).
  final List<String> roleCodes;

  /// Membership user: pasangan (roleCode, koloniCode) yang aktif.
  final List<({String roleCode, String koloniCode})> memberships;

  /// ADR-005: akses lintas koloni (koloni pusat / system admin).
  final bool centralAccess;

  /// True bila user punya membership aktif kanonik.
  final bool hasActiveMembership;

  const SessionIdentity({
    this.authenticated = false,
    this.semutId,
    this.koloniCode,
    this.roleCode,
    this.partnerId,
    this.uid,
    this.name,
    this.login,
    this.verified = false,
    this.namaSapaan,
    this.expiresAt,
    this.roleCodes = const [],
    this.memberships = const [],
    this.centralAccess = false,
    this.hasActiveMembership = false,
  });

  const SessionIdentity.unauthenticated() : this(authenticated: false);

  /// True bila user punya koloni aktif (koloniCode tidak kosong).
  bool get hasColony => (koloniCode ?? '').isNotEmpty;

  /// Akses Komunitas: butuh membership aktif atau akses pusat.
  bool get canAccessKomunitas => centralAccess || hasActiveMembership;
}
