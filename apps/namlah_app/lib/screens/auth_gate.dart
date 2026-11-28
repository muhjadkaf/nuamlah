import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'complete_profile_screen.dart';
import 'home_shell.dart';
import 'login_screen.dart';

/// Peran arbitrary dari sesi aktif (roleCode saat ini ATAU roleCodes yang
/// dimiliki akun), dibandingkan case-insensitive.
bool hasAnyRole(BuildContext context, Set<String> roles) {
  final identity = context.read<ApiClient>().identity;
  if (identity == null) return false;
  final wanted = roles.map((r) => r.toLowerCase()).toSet();
  final current = (identity.roleCode ?? '').toLowerCase();
  if (wanted.contains(current)) return true;
  return identity.roleCodes.any((r) => wanted.contains(r.toLowerCase()));
}

/// Admin Institute = akun dengan peran `admin` (aktif maupun multi-role).
bool isInstituteAdmin(BuildContext context) =>
    hasAnyRole(context, const {'admin'});

class AuthGate extends StatefulWidget {
  const AuthGate({super.key});

  @override
  State<AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<AuthGate> {
  late Future<bool> _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<ApiClient>().checkSession();
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<bool>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return Scaffold(
            backgroundColor: kCream,
            body: Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Container(
                    width: 88,
                    height: 88,
                    decoration: BoxDecoration(
                      color: kCream,
                      borderRadius: BorderRadius.circular(18),
                      border: Border.all(color: kInk, width: 2.2),
                      boxShadow: const [
                        BoxShadow(
                          color: Color(0x1F000000),
                          offset: Offset(3, 3),
                          blurRadius: 0,
                        ),
                      ],
                    ),
                    alignment: Alignment.center,
                    child: const Icon(
                      Icons.bug_report_rounded,
                      size: 46,
                      color: kInk,
                    ),
                  ),
                  const SizedBox(height: 18),
                  const SizedBox(
                    width: 26,
                    height: 26,
                    child: CircularProgressIndicator(
                      strokeWidth: 2.6,
                      color: kGold,
                    ),
                  ),
                ],
              ),
            ),
          );
        }
        if (snapshot.data == true) {
          final identity = context.read<ApiClient>().identity;
          // Administrator / Ratu tidak wajib terdaftar sebagai semut di koloni —
          // mereka adalah akun pengawas lintas-koloni.
          final roleCode = (identity?.roleCode ?? '').toLowerCase();
          final roleCodes = (identity?.roleCodes ?? const []).map(
            (r) => r.toLowerCase(),
          );
          final privileged =
              roleCodes.any((r) => r == 'ratu' || r == 'admin') ||
              roleCode == 'ratu' ||
              roleCode == 'admin';
          final semutId = identity?.semutId?.trim() ?? '';
          final koloniCode = identity?.koloniCode?.trim() ?? '';
          if (!privileged && (semutId.isEmpty || koloniCode.isEmpty)) {
            return const CompleteProfileScreen();
          }
          return const HomeShell();
        }
        return const LoginScreen();
      },
    );
  }
}
