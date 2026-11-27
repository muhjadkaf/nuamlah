import 'package:flutter/material.dart';

import '../theme.dart';

/// Keypad numerik 1–9/0 dengan titik indikator — dipakai di layar unlock,
/// set PIN, dan ganti PIN (ulang).
class CustomerPinPad extends StatelessWidget {
  const CustomerPinPad({
    super.key,
    required this.length,
    required this.onKey,
    this.onBackspace,
    this.enabled = true,
  });

  /// Jumlah digit yang diharapkan (4 atau 6) — titik indikator ikut sejumlah ini.
  final int length;
  final void Function(String digit) onKey;
  final VoidCallback? onBackspace;
  final bool enabled;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        for (final row in const [['1', '2', '3'], ['4', '5', '6'], ['7', '8', '9']])
          _Row(keys: row, onKey: onKey, enabled: enabled),
        const SizedBox(height: 2),
        _Row(keys: const ['', '0', 'back'], onKey: onKey, onBackspace: onBackspace, enabled: enabled),
      ],
    );
  }
}

class _Row extends StatelessWidget {
  const _Row({required this.keys, required this.onKey, this.onBackspace, this.enabled = true});

  final List<String> keys;
  final void Function(String digit) onKey;
  final VoidCallback? onBackspace;
  final bool enabled;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        for (final key in keys)
          if (key.isEmpty) const SizedBox(width: 84, height: 84)
          else SizedBox(width: 84, height: 84, child: Padding(padding: const EdgeInsets.all(5), child: _Key(label: key, onTap: () {
                if (!enabled) return;
                if (key == 'back') {
                  onBackspace?.call();
                } else {
                  onKey(key);
                }
              }))),
      ],
    );
  }
}

class _Key extends StatelessWidget {
  const _Key({required this.label, required this.onTap});

  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final isBack = label == 'back';
    return Material(
      color: isBack ? Colors.transparent : kCream,
      borderRadius: BorderRadius.circular(999),
      child: InkWell(
        onTap: onTap,
        customBorder: const CircleBorder(),
        child: Center(
          child: isBack
              ? const Icon(Icons.backspace_outlined, size: 24, color: kDeep)
              : Text(label, style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w700, color: kDeep)),
        ),
      ),
    );
  }
}
