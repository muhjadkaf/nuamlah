import 'package:flutter/material.dart';

import 'config.dart';
import 'screens/home_screen.dart';

void main() => runApp(const LokalRtcApp());

const kGreenDeep = Color(0xFF0C2F21);
const kGreen = Color(0xFF1F4D2E);
const kGreenSoft = Color(0xFF2F6B3F);
const kGold = Color(0xFFC9A227);
const kCream = Color(0xFFFAF6EE);
const kInk = Color(0xFF201A17);
const kMuted = Color(0xFF6B6259);

class LokalRtcApp extends StatelessWidget {
  const LokalRtcApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'LokalRTC — Panggilan Namlah',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        scaffoldBackgroundColor: kCream,
        colorScheme: ColorScheme.fromSeed(
          seedColor: kGreen,
          primary: kGreen,
          secondary: kGold,
        ),
        appBarTheme: const AppBarTheme(
          backgroundColor: kGreenDeep,
          foregroundColor: kCream,
          centerTitle: false,
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            backgroundColor: kGold,
            foregroundColor: kInk,
            textStyle: const TextStyle(fontWeight: FontWeight.w800, fontSize: 17),
            padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 20),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(14),
              side: const BorderSide(color: kInk, width: 2),
            ),
          ),
        ),
        inputDecorationTheme: InputDecorationTheme(
          filled: true,
          fillColor: Colors.white,
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: const BorderSide(color: kInk, width: 2),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: const BorderSide(color: kInk, width: 2),
          ),
          focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: const BorderSide(color: kGreen, width: 2.5),
          ),
        ),
      ),
      home: HomeScreen(config: AppConfig.fromEnvironment()),
    );
  }
}

/// Kartu bergaya SARANG SEMUT: border ink + hard shadow.
class HardCard extends StatelessWidget {
  const HardCard({super.key, required this.child, this.padding = const EdgeInsets.all(16)});

  final Widget child;
  final EdgeInsets padding;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: padding,
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: kInk, width: 2),
        boxShadow: const [BoxShadow(color: kInk, offset: Offset(4, 4), blurRadius: 0)],
      ),
      // Material dibutuhkan agar ListTile/ExpansionTile di dalamnya menggambar
      // background & splash di Material, bukan di DecoratedBox (assertion Flutter).
      child: Material(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        clipBehavior: Clip.antiAlias,
        child: child,
      ),
    );
  }
}
