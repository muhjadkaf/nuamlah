import 'package:flutter/material.dart';

const kBg = Color(0xFF0A0A0B);
const kSurface = Color(0xFF131316);
const kSurface2 = Color(0xFF1B1B1F);
const kSurface3 = Color(0xFF212126);
const kLine = Color(0x14FFFFFF);
const kInk = Color(0xFFF4F4F5);
const kMuted = Color(0xFF9A9AA1);
const kFaint = Color(0xFF62626A);
const kAccent = Color(0xFFFFFFFF);

const kFontBody = 'Inter';
const kFontDisplay = 'Space Grotesk';

ThemeData buildAgenTheme() {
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
      backgroundColor: kSurface,
      foregroundColor: kInk,
      elevation: 0,
      scrolledUnderElevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(bottom: Radius.circular(26))),
      titleTextStyle: TextStyle(color: kInk, fontSize: 15, fontWeight: FontWeight.w800, letterSpacing: 0.3),
    ),
    navigationBarTheme: const NavigationBarThemeData(
      backgroundColor: kSurface,
      indicatorColor: Color(0x33FFFFFF),
      height: 66,
      labelTextStyle: WidgetStatePropertyAll(TextStyle(color: kInk, fontSize: 10.5, fontWeight: FontWeight.w700)),
      iconTheme: WidgetStatePropertyAll(IconThemeData(color: kInk)),
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      color: kSurface,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18), side: BorderSide(color: kLine)),
    ),
    inputDecorationTheme: const InputDecorationTheme(
      filled: true,
      fillColor: kSurface2,
      border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kLine)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kLine)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kAccent, width: 1.6)),
      labelStyle: TextStyle(color: kMuted),
      hintStyle: TextStyle(color: kFaint),
      contentPadding: EdgeInsets.symmetric(horizontal: 14, vertical: 12),
    ),
    snackBarTheme: const SnackBarThemeData(backgroundColor: kSurface2, behavior: SnackBarBehavior.floating, contentTextStyle: TextStyle(color: kInk)),
    bottomSheetTheme: const BottomSheetThemeData(backgroundColor: kSurface, shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24)))),
    dividerTheme: const DividerThemeData(color: kLine, thickness: 1),
  );
}
