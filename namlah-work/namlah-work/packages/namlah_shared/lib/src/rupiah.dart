/// Formats [value] as Indonesian rupiah, e.g. `Rp 72.500`.
///
/// Shared implementation (used by agen, umkm, customer, driver). Accepts
/// any [num]; decimals are truncated via [num.toStringAsFixed] with 0 digits.
String rupiah(num value) {
  final s = value.toStringAsFixed(0);
  final buf = StringBuffer('Rp ');
  for (var i = 0; i < s.length; i++) {
    if (i > 0 && (s.length - i) % 3 == 0) buf.write('.');
    buf.write(s[i]);
  }
  return buf.toString();
}
