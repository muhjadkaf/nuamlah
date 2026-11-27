import 'package:flutter/material.dart';

const kGreen = Color(0xFF1F7A4D);
const kDeep = Color(0xFF0C2F21);
const kDeep2 = Color(0xFF123B2B);
const kGold = Color(0xFFF0B848);
const kCream = Color(0xFFFFFDF7);
const kInk = Color(0xFF142018);
const kMuted = Color(0xFF6B7A6D);
const kLine = Color(0xFFE4E8DE);
const kSoft = Color(0xFFEAF1EA);

ThemeData buildDriverTheme() {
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
    scaffoldBackgroundColor: kCream,
    appBarTheme: const AppBarTheme(
      backgroundColor: kDeep,
      foregroundColor: kCream,
      elevation: 0,
      scrolledUnderElevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(bottom: Radius.circular(28))),
      titleTextStyle: TextStyle(color: kCream, fontSize: 17, fontWeight: FontWeight.w800, letterSpacing: 0.2),
    ),
    navigationBarTheme: const NavigationBarThemeData(
      backgroundColor: kDeep,
      indicatorColor: kGold,
      height: 68,
      labelTextStyle: WidgetStatePropertyAll(TextStyle(color: kCream, fontSize: 10.5, fontWeight: FontWeight.w700)),
      iconTheme: WidgetStatePropertyAll(IconThemeData(color: kCream)),
    ),
    cardTheme: CardThemeData(
      elevation: 2,
      shadowColor: const Color(0x24000000),
      color: Colors.white,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16), side: BorderSide(color: kLine)),
    ),
    inputDecorationTheme: const InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kLine)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kLine)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kGreen, width: 1.6)),
      labelStyle: TextStyle(color: kMuted),
      contentPadding: EdgeInsets.symmetric(horizontal: 14, vertical: 12),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: kGreen,
        foregroundColor: Colors.white,
        shape: const StadiumBorder(),
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        textStyle: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14),
      ),
    ),
    snackBarTheme: const SnackBarThemeData(backgroundColor: kDeep, behavior: SnackBarBehavior.floating, contentTextStyle: TextStyle(color: kCream)),
    dividerTheme: const DividerThemeData(color: Color(0x1A142018), thickness: 1),
  );
}
