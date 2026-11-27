import 'package:flutter/material.dart';

/// Palet flagship LokalMart — diselaraskan dengan mockup interaktif.
const kBg = Color(0xFF0A0A0B);
const kSurface = Color(0xFF131316);
const kSurface2 = Color(0xFF1B1B1F);
const kSurface3 = Color(0xFF212126);
const kCard = Color(0xFF181A1C);
const kElevated = Color(0xFF222528);
const kLine = Color(0x14FFFFFF);
const kInk = Color(0xFFF7F8F7);
const kMuted = Color(0xFF949E99);
const kFaint = Color(0xFF62626A);
const kAccent = Color(0xFFFFFFFF);
const kGold = Color(0xFFF4BD42);
const kEmerald = Color(0xFF31A866);

const kFontBody = 'Inter';
const kFontDisplay = 'Space Grotesk';

ThemeData buildCustomerTheme() {
  const scheme = ColorScheme.dark(
    primary: kAccent,
    onPrimary: kBg,
    secondary: kAccent,
    onSecondary: kBg,
    surface: kSurface,
    onSurface: kInk,
    outline: kLine,
  );

  final base = ThemeData(
    brightness: Brightness.dark,
    scaffoldBackgroundColor: kBg,
    colorScheme: scheme,
    useMaterial3: true,
    fontFamily: kFontBody,
  );

  return base.copyWith(
    appBarTheme: const AppBarTheme(
      backgroundColor: Color(0xF0131316),
      foregroundColor: kInk,
      elevation: 0,
      scrolledUnderElevation: 0,
      shape: Border(bottom: BorderSide(color: kLine)),
      titleTextStyle: TextStyle(color: kInk, fontSize: 15, fontWeight: FontWeight.w800, letterSpacing: 0.3),
    ),
    navigationBarTheme: const NavigationBarThemeData(
      backgroundColor: Color(0xF5131316),
      indicatorColor: Color(0x33FFFFFF),
      height: 70,
      labelTextStyle: WidgetStatePropertyAll(TextStyle(color: kInk, fontSize: 10, fontWeight: FontWeight.w700)),
      iconTheme: WidgetStatePropertyAll(IconThemeData(color: kInk)),
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      color: kCard,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18), side: const BorderSide(color: kLine)),
    ),
    inputDecorationTheme: const InputDecorationTheme(
      filled: true,
      fillColor: kCard,
      border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(16)), borderSide: BorderSide(color: kLine)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(16)), borderSide: BorderSide(color: kLine)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(16)), borderSide: BorderSide(color: kGold, width: 1.4)),
      labelStyle: TextStyle(color: kMuted),
      hintStyle: TextStyle(color: kFaint),
      contentPadding: EdgeInsets.symmetric(horizontal: 14, vertical: 12),
    ),
    snackBarTheme: const SnackBarThemeData(
      backgroundColor: kElevated,
      behavior: SnackBarBehavior.floating,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.all(Radius.circular(14))),
      contentTextStyle: TextStyle(color: kInk, fontSize: 12.5, fontWeight: FontWeight.w600),
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: kSurface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(28))),
    ),
    dividerTheme: const DividerThemeData(color: kLine, thickness: 1),
    textSelectionTheme: const TextSelectionThemeData(
      cursorColor: kGold,
      selectionColor: Color(0x55F4BD42),
      selectionHandleColor: kGold,
    ),
  );
}

String shortDate(String iso) {
  final parts = iso.split(' ');
  if (parts.isEmpty) return iso;
  final d = parts[0].split('-');
  if (d.length != 3) return iso;
  const bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
  final month = int.tryParse(d[1]);
  return '${int.tryParse(d[2]) ?? 0} ${month == null ? d[1] : bulan[month - 1]} ${d[0]}';
}
