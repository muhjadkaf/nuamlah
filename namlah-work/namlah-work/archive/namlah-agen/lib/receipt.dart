import 'package:intl/intl.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import 'package:namlah_shared/namlah_shared.dart';

final _dateFmt = DateFormat('dd MMM yyyy, HH:mm');

/// Normalisasi nomor WA Indonesia ke format internasional tanpa simbol (62...).
String normalizeWaPhone(String raw) {
  var digits = raw.replaceAll(RegExp(r'[^0-9]'), '');
  if (digits.startsWith('0')) {
    digits = '62${digits.substring(1)}';
  } else if (digits.startsWith('8')) {
    digits = '62$digits';
  } else if (digits.startsWith('0062')) {
    digits = digits.substring(2);
  }
  return digits;
}

/// Teks struk rapi untuk pembeli. TIDAK memuat harga modal/margin agen.
String buildReceiptText(ReceiptSnapshot s) {
  final buf = StringBuffer();
  buf.writeln('*AGEN LOKALMART — Struk Belanja*');
  buf.writeln('Agen: ${s.agentName}${s.semutId.isNotEmpty ? ' · ${s.semutId}' : ''}');
  if (s.koloniCode.isNotEmpty) buf.writeln('Koloni: ${s.koloniCode}');
  buf.writeln('Tanggal: ${_dateFmt.format(s.date)}');
  if (s.saleOrderId != null) buf.writeln('No. Order: SO-${s.saleOrderId}');
  buf.writeln();
  buf.writeln('Pembeli: ${s.buyerName.isEmpty ? 'Umum' : s.buyerName}');
  if (s.buyerPhone.trim().isNotEmpty) buf.writeln('HP: ${s.buyerPhone.trim()}');
  if (s.buyerAddress.trim().isNotEmpty) buf.writeln('Alamat: ${s.buyerAddress.trim()}');
  buf.writeln();
  buf.writeln('— Daftar Belanja —');
  for (var i = 0; i < s.lines.length; i++) {
    final line = s.lines[i];
    buf.writeln('${i + 1}. ${line.name}');
    buf.writeln('   ${line.qty} x ${rupiah(line.sellPrice)} = ${rupiah(line.lineTotal)}');
  }
  buf.writeln();
  buf.writeln('*TOTAL: ${rupiah(s.total)}* (${s.itemCount} item)');
  buf.writeln('Pembayaran: ${s.paymentMethod}');
  if (s.qris != null) {
    buf.writeln('Invoice QRIS: ${s.qris!.invoiceId}');
    if (s.qris!.requestDate.isNotEmpty) buf.writeln('QRIS berlaku 30 menit sejak ${s.qris!.requestDate} WIB');
  }
  if (s.note.trim().isNotEmpty) buf.writeln('Catatan: ${s.note.trim()}');
  buf.writeln();
  buf.writeln('Terima kasih sudah berbelanja 🙏');
  return buf.toString();
}

/// Buka chat WhatsApp pembeli dengan teks struk terisi. Fallback ke share sheet.
Future<void> shareReceiptWhatsApp(ReceiptSnapshot s) async {
  final text = buildReceiptText(s);
  final phone = normalizeWaPhone(s.buyerPhone);
  if (phone.length >= 9) {
    final uri = Uri.parse('https://wa.me/$phone?text=${Uri.encodeComponent(text)}');
    final launched = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (launched) return;
  }
  await Share.share(text, subject: 'Struk Belanja Agen LokalMart');
}

/// Bagikan teks struk lewat share sheet (aplikasi apapun).
Future<void> shareReceiptText(ReceiptSnapshot s) {
  return Share.share(buildReceiptText(s), subject: 'Struk Belanja Agen LokalMart');
}


