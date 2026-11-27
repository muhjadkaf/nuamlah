import 'package:flutter/material.dart';

import '../theme.dart';

/// Identitas brand LokalMart (PT Lokal Karya Bakti).
///
/// Kandidat A — turunan dari logo keluarga Pak Karya Bakti (ant smiley sapaan Namlah):
/// ant yang sama, tanpa cap sekolah (itu identitas Namlah internal, bukan customer).
///
/// - Deep #0C2F21 = latar / struktur
/// - Cream #FFFDF7 = permukaan utama (background)
/// - Gold #F0B848 = aksen (antena, CTA, highlight)
/// - Ink #142018 = teks utama
/// - Muted #6B7A6D = teks sekunder
/// Warna pegangan yang sama dengan Namlah supaya transisi desain ringan;
/// yang membedakan = ikon/antena (assets/brand/).
class LokalMartBrand {
  LokalMartBrand._();

  // Semua konstan ini sengaja merujuk ke theme Namlah sehingga tidak ada hex yang di-copy-paste.
  static const deep = kDeep;
  static const cream = kCream;
  static const gold = kGold;
  static const ink = kInk;
  static const muted = kMuted;
  static const green = kGreen;

  static const heroGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [kDeep, Color(0xFF145C3C)],
  );
}

/// ─── Bahasa visual customer APK lama ───
/// Di build DART_DARK_MODE=true (mart2.lokal.or.id) aplikasi customer memakai
/// palet & tipografi Namlah Customer APK: Inter + Space Grotesk, hitam pekat,
/// kartu abu-abu, aksen putih. Build terang (mart.lokal.or.id) tetap memakai
/// tema Namlah hijau-krema seperti sebelumnya.
const kFontBody = kDark ? 'Inter' : 'Roboto';
const kFontDisplay = kDark ? 'Space Grotesk' : 'Roboto';
const kFaint = kDark ? Color(0xFF62626A) : Color(0xFF8A968C);
const kAccent = kDark ? Color(0xFFFFFFFF) : kGreen;

/// Palet permukaan yang otomatis mengikuti mode build.
const cBg = kDark ? kDeep : kCream;
const cSurface = kDark ? kCream : Colors.white;
const cSurface2 = kDark ? Color(0xFF1B1B1F) : Color(0xFFF2F6F0);
const cLine = kDark ? Color(0x14FFFFFF) : Color(0xFFE4E8DE);
const cInk = kInk;
const cMuted = kMuted;

/// Tombol bulat "+" / keranjang: putih di mode gelap, hijau di mode terang.
const cRoundBg = kDark ? Color(0xFFFFFFFF) : kDeep;
const cRoundFg = kDark ? kDeep : kGold;

/// Tema customer LokalMart — setara buildNamlahTheme, diberi nama agar
/// alur customer punya titik masuk sendiri (nanti bisa override warna/font
/// tanpa menyentuh aplikasi Namlah).
ThemeData buildLokalMartTheme() => kDark ? _buildCustomerDarkTheme() : buildNamlahTheme();

ThemeData _buildCustomerDarkTheme() {
  const scheme = ColorScheme.dark(
    primary: kAccent,
    onPrimary: kBg,
    secondary: kAccent,
    onSecondary: kBg,
    surface: kCream,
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
      backgroundColor: kCream,
      foregroundColor: kInk,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(bottom: Radius.circular(26))),
      titleTextStyle: TextStyle(fontFamily: kFontDisplay, color: kInk, fontSize: 15, fontWeight: FontWeight.w800, letterSpacing: 0.3),
    ),
    navigationBarTheme: const NavigationBarThemeData(
      backgroundColor: kCream,
      indicatorColor: Color(0x33FFFFFF),
      elevation: 0,
      height: 66,
      labelTextStyle: WidgetStatePropertyAll(TextStyle(color: kInk, fontSize: 10, fontWeight: FontWeight.w700)),
      iconTheme: WidgetStatePropertyAll(IconThemeData(color: kInk)),
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      color: kCream,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18), side: const BorderSide(color: kLine)),
    ),
    inputDecorationTheme: const InputDecorationTheme(
      filled: true,
      fillColor: Color(0xFF1B1B1F),
      border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kLine)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: kLine)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide(color: Colors.white, width: 1.6)),
      labelStyle: TextStyle(color: kMuted),
      hintStyle: TextStyle(color: kFaint),
      contentPadding: EdgeInsets.symmetric(horizontal: 14, vertical: 12),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, shape: const StadiumBorder(), padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 13)),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, shape: const StadiumBorder(), padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 13)),
    ),
    snackBarTheme: const SnackBarThemeData(backgroundColor: Color(0xFF1B1B1F), behavior: SnackBarBehavior.floating, contentTextStyle: TextStyle(color: kInk)),
    bottomSheetTheme: const BottomSheetThemeData(backgroundColor: kCream, shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24)))),
    dividerTheme: const DividerThemeData(color: kLine, thickness: 1),
    floatingActionButtonTheme: const FloatingActionButtonThemeData(backgroundColor: Colors.white, foregroundColor: kBg),
    textTheme: const TextTheme(
      titleLarge: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, color: kInk, letterSpacing: -0.2),
      titleMedium: TextStyle(fontWeight: FontWeight.w800, color: kInk),
      bodyMedium: TextStyle(color: kInk),
      bodySmall: TextStyle(color: kMuted),
    ),
  );
}
