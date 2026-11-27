import 'package:flutter/material.dart';

/// true bila aplikasi dibangun dengan `--dart-define=DART_DARK_MODE=true`
const kDark = bool.fromEnvironment('DART_DARK_MODE', defaultValue: false);

// ─── Identitas terang (Namlah berlaku untuk kedua app) ───
const kGreen = Color(0xFF1F7A4D);
const kGold = Color(0xFFF0B848);

// ─── Palet yang berubah tergantung mode ───
const kDeep = kDark ? Color(0xFF0A0A0B) : Color(0xFF0C2F21); // latar (`kBg`)
const kCream = kDark ? Color(0xFF131316) : Color(0xFFFFFDF7); // permukaan kartu / appbar
const kInk = kDark ? Color(0xFFF4F4F5) : Color(0xFF142018); // teks / ikon
const kMuted = kDark ? Color(0xFF9A9AA1) : Color(0xFF6B7A6D); // teks sekunder
const kSurface2 = kDark ? Color(0xFF1B1B1F) : Colors.white; // kartu
const kSurface3 = kDark ? Color(0xFF212126) : Color(0xFFEAF1EA); // pressed
const kLine = kDark ? Color(0x14FFFFFF) : Color(0x1A142018); // garis
const kBg = kDark ? Color(0xFF0A0A0B) : Color(0xFFFFFDF7); // scaffold
ThemeData buildNamlahTheme() {
  final base = ColorScheme.fromSeed(
    seedColor: kGreen,
    primary: kGreen,
    secondary: kGold,
    surface: kCream,
    brightness: Brightness.light,
  );

  return ThemeData(
    useMaterial3: true,
    colorScheme: base,
    scaffoldBackgroundColor: kBg,
    fontFamily: 'Roboto',
    appBarTheme: const AppBarTheme(
      backgroundColor: kCream,
      foregroundColor: kInk,
      elevation: 0,
      centerTitle: false,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(bottom: Radius.circular(28))),
      titleTextStyle: TextStyle(color: kInk, fontSize: 17, fontWeight: FontWeight.w800, letterSpacing: 0.2),
    ),
    navigationBarTheme: const NavigationBarThemeData(
      backgroundColor: Colors.transparent,
      indicatorColor: kGold,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      labelTextStyle: WidgetStatePropertyAll(TextStyle(color: kInk, fontSize: 10.5, fontWeight: FontWeight.w700)),
      iconTheme: WidgetStatePropertyAll(IconThemeData(color: kInk, size: 24)),
    ),
    cardTheme: CardThemeData(
      elevation: 2,
      shadowColor: const Color(0x24000000),
      color: kSurface2,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16), side: BorderSide(color: kLine)),
      margin: EdgeInsets.zero,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: kSurface2,
      border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kLine)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kLine)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kGreen, width: 1.6)),
      labelStyle: const TextStyle(color: kMuted),
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: kGold,
        foregroundColor: kDeep,
        disabledBackgroundColor: const Color(0xFF2B2B30),
        disabledForegroundColor: kMuted,
        shape: const StadiumBorder(),
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        textStyle: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(backgroundColor: kGold, foregroundColor: kDeep, shape: const StadiumBorder(), padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 13)),
    ),
    chipTheme: ChipThemeData(
      backgroundColor: kSurface3,
      selectedColor: kGold,
      labelStyle: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: kInk),
      secondaryLabelStyle: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kDeep),
      side: BorderSide(color: kLine),
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
    ),
    dividerTheme: DividerThemeData(color: kLine, thickness: 1),
    snackBarTheme: SnackBarThemeData(backgroundColor: kCream, behavior: SnackBarBehavior.floating, contentTextStyle: const TextStyle(color: kInk)),
    floatingActionButtonTheme: const FloatingActionButtonThemeData(backgroundColor: kGold, foregroundColor: kDeep),
    textTheme: const TextTheme(
      titleLarge: TextStyle(fontWeight: FontWeight.w800, color: kInk, letterSpacing: -0.2),
      titleMedium: TextStyle(fontWeight: FontWeight.w800, color: kInk),
      bodyMedium: TextStyle(color: kInk),
      bodySmall: TextStyle(color: kMuted),
    ),
  );
}
