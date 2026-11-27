import 'package:flutter/material.dart';

import '../theme.dart';

/// Satu pilihan dropdown. `value == null` dipakai untuk opsi kosong; opsi
/// "buat baru" ditandai [isCreate] dan tidak pernah mengirim nilai ke form.
class SelectionOption<T> {
  final T? value;
  final String label;
  final String? subtitle;
  final bool isCreate;

  const SelectionOption({
    this.value,
    required this.label,
    this.subtitle,
    this.isCreate = false,
  });
}

/// Dropdown referensi yang mencegah salah ketik ID/kode.
///
/// [onCreate] membuka halaman/create screen yang sudah ada. Jika halaman
/// tersebut mengembalikan nilai, nilai itu otomatis dipilih kembali.
class SelectionField<T> extends StatelessWidget {
  final String label;
  final List<SelectionOption<T>> options;
  final T? value;
  final ValueChanged<T?>? onChanged;
  final Future<T?> Function()? onCreate;
  final String createLabel;
  final String? emptyLabel;
  final String? currentLabel;
  final bool enabled;
  final InputDecoration? decoration;
  final String? errorText;

  const SelectionField({
    super.key,
    required this.label,
    required this.options,
    this.value,
    this.onChanged,
    this.onCreate,
    this.createLabel = '+ Buat data baru',
    this.emptyLabel = '— Kosong —',
    this.currentLabel,
    this.enabled = true,
    this.decoration,
    this.errorText,
  });

  @override
  Widget build(BuildContext context) {
    final all = <SelectionOption<T>>[];

    if (emptyLabel != null) {
      all.add(SelectionOption<T>(label: emptyLabel!));
    }

    final current = options.where((o) => !o.isCreate && o.value == value).firstOrNull;
    if (current == null && value != null) {
      all.add(SelectionOption<T>(value: value, label: currentLabel ?? '$value'));
    }
    all.addAll(options);

    if (onCreate != null) {
      all.add(SelectionOption<T>(label: createLabel, isCreate: true));
    }

    final baseDecoration = decoration ?? InputDecoration(labelText: label);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: DropdownButtonFormField<SelectionOption<T>>(
        // FormField tidak mereset _value saat initialValue berubah. Kunci ini
        // memaksa widget dibuat ulang saat nilai berasal dari "buat baru".
        key: ValueKey(value),
        initialValue: current ?? (value == null && emptyLabel != null ? all.first : null),
        isExpanded: true,
        decoration: baseDecoration.copyWith(errorText: errorText),
        items: [
          for (final option in all)
            DropdownMenuItem<SelectionOption<T>>(
              value: option,
              child: Row(
                children: [
                  if (option.isCreate) ...[
                    const Icon(Icons.add_circle_outline, size: 17, color: kGold),
                    const SizedBox(width: 8),
                  ],
                  Expanded(
                    child: Text(
                      option.label,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        color: option.isCreate ? kGold : null,
                        fontWeight: option.isCreate ? FontWeight.w800 : null,
                      ),
                    ),
                  ),
                  if (option.subtitle != null)
                    Text(
                      option.subtitle!,
                      style: const TextStyle(fontSize: 10, color: kMuted),
                    ),
                ],
              ),
            ),
        ],
        onChanged: enabled
            ? (option) async {
                if (option == null) {
                  onChanged?.call(null);
                  return;
                }
                if (option.isCreate) {
                  final created = await onCreate?.call();
                  if (created != null) onChanged?.call(created);
                  return;
                }
                onChanged?.call(option.value);
              }
            : null,
      ),
    );
  }
}
