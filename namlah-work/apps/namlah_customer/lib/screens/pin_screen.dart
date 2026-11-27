import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';

/// Layar set / ganti PIN 6-digit.
class PinScreen extends StatefulWidget {
  const PinScreen({super.key});

  @override
  State<PinScreen> createState() => _PinScreenState();
}

class _PinScreenState extends State<PinScreen> {
  final _formKey = GlobalKey<FormState>();
  final _current = TextEditingController();
  final _pin = TextEditingController();
  final _confirmPin = TextEditingController();
  bool _obscureCurrent = true;
  bool _obscurePin = true;
  bool _useCurrentPin = true; // customer LokalMart tidak punya password — hanya PIN
  bool _busy = false;
  String? _error;
  bool? _enabled;
  bool _statusUnknown = false;

  @override
  void initState() {
    super.initState();
    _loadStatus();
  }

  Future<void> _loadStatus() async {
    setState(() => _statusUnknown = false);
    final enabled = await context.read<ApiClient>().fetchPinStatus();
    if (!mounted) return;
    setState(() {
      _enabled = enabled;
      if (enabled == null) {
        _statusUnknown = true;
      } else if (enabled == false) {
        // Belum punya PIN → verifikasi pakai password portal.
        _useCurrentPin = false;
      }
    });
  }

  @override
  void dispose() {
    _current.dispose();
    _pin.dispose();
    _confirmPin.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final current = _current.text.trim();
    final error = await api.changePin(
      currentPin: _useCurrentPin ? current : null,
      currentPassword: _useCurrentPin ? null : current,
      pin: _pin.text.trim(),
    );
    if (!mounted) return;
    if (error == null) {
      Navigator.of(context).pop(true);
    } else {
      setState(() {
        _error = error;
        _busy = false;
      });
    }
  }

  Future<void> _deletePin() async {
    final current = _current.text.trim();
    if (current.isEmpty) {
      setState(() => _error = _useCurrentPin ? 'Isi PIN lama Anda untuk menghapus PIN.' : 'Isi password portal untuk menghapus PIN.');
      return;
    }
    if (_useCurrentPin && !RegExp(r'^\d{6}$').hasMatch(current)) {
      setState(() => _error = 'PIN lama harus 6 digit angka.');
      return;
    }
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Hapus PIN?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: const Text('Anda tidak bisa lagi masuk dengan PIN 6 digit sampai membuat PIN baru.', style: TextStyle(color: kMuted)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal', style: TextStyle(color: kMuted))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), style: FilledButton.styleFrom(backgroundColor: const Color(0xFFFFB4A6), foregroundColor: kBg), child: const Text('Hapus')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final error = await api.deletePin(currentPin: _useCurrentPin ? current : null, currentPassword: _useCurrentPin ? null : current);
    if (!mounted) return;
    if (error == null) {
      Navigator.of(context).pop(true);
    } else {
      setState(() {
        _error = error;
        _busy = false;
      });
    }
  }

  String? _pinValidator(String? value) {
    if (value == null || value.isEmpty) return 'Isi PIN Anda.';
    if (!RegExp(r'^\d{6}$').hasMatch(value)) return 'PIN harus 6 digit angka.';
    return null;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(
        backgroundColor: kBg,
        title: const Text('PIN 6-digit', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        iconTheme: const IconThemeData(color: kInk),
      ),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Form(
                key: _formKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(color: kSurface, borderRadius: BorderRadius.circular(16), border: Border.all(color: kLine)),
                      child: Row(
                        children: [
                          Icon(Icons.pin_rounded, color: kGold, size: 28),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Text(
                              _enabled == true
                                  ? 'PIN aktif — Anda bisa masuk dengan PIN 6 digit selain password portal.'
                                  : _statusUnknown
                                      ? 'Status PIN belum diketahui — periksa jaringan lalu muat ulang.'
                                      : 'Belum ada PIN — buat sekarang agar masuk lebih mudah.',
                              style: const TextStyle(color: kMuted, fontSize: 12, height: 1.4),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 16),
                    if (_statusUnknown) ...[
                      Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(color: const Color(0x1FFB6F5B), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0x40FB6F5B))),
                        child: Row(
                          children: [
                            const Expanded(child: Text('Status PIN tidak bisa dimuat. PIN mungkin sudah ada — verifikasi akan dicek saat Anda menyimpan.', style: TextStyle(color: Color(0xFFFFB4A6), fontSize: 11.5, height: 1.35))),
                            const SizedBox(width: 8),
                            IconButton(tooltip: 'Muat ulang status PIN', onPressed: _loadStatus, icon: const Icon(Icons.refresh_rounded, color: Color(0xFFFFB4A6))),
                          ],
                        ),
                      ),
                      const SizedBox(height: 12),
                    ],
                    if (_enabled == true || _statusUnknown) ...[
                      SegmentedButton<bool>(
                        showSelectedIcon: false,
                        segments: const [
                          ButtonSegment(value: true, label: Text('PIN lama')),
                          ButtonSegment(value: false, label: Text('Password')),
                        ],
                        selected: {_useCurrentPin},
                        onSelectionChanged: (value) => setState(() => _useCurrentPin = value.first),
                        style: ButtonStyle(
                          backgroundColor: WidgetStateProperty.resolveWith((states) {
                            return states.contains(WidgetState.selected) ? kGold : kSurface3;
                          }),
                          foregroundColor: WidgetStateProperty.resolveWith((states) {
                            return states.contains(WidgetState.selected) ? kBg : kInk;
                          }),
                          textStyle: const WidgetStatePropertyAll<TextStyle>(
                            TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 11.5),
                          ),
                          padding: const WidgetStatePropertyAll<EdgeInsets>(
                            EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                    ],
                    TextFormField(
                      controller: _current,
                      obscureText: _obscureCurrent,
                      style: const TextStyle(color: kInk, fontFamily: kFontDisplay, fontSize: 14, letterSpacing: 2),
                      cursorColor: kGold,
                      autocorrect: false,
                      enableSuggestions: false,
                      keyboardType: _useCurrentPin ? TextInputType.number : TextInputType.visiblePassword,
                      maxLength: _useCurrentPin ? 6 : null,
                      decoration: InputDecoration(
                        labelText: _useCurrentPin ? 'PIN lama 6 digit' : 'Password portal saat ini',
                        prefixIcon: Icon(_useCurrentPin ? Icons.pin_outlined : Icons.lock_outline_rounded),
                        counterText: '',
                        suffixIcon: IconButton(
                          icon: Icon(_obscureCurrent ? Icons.visibility_off_outlined : Icons.visibility_outlined),
                          onPressed: () => setState(() => _obscureCurrent = !_obscureCurrent),
                        ),
                      ),
                      validator: (value) {
                        final text = (value ?? '').trim();
                        if (text.isEmpty) return _useCurrentPin ? 'Isi PIN lama Anda.' : 'Isi password saat ini.';
                        if (_useCurrentPin && !RegExp(r'^\d{6}$').hasMatch(text)) return 'PIN lama harus 6 digit angka.';
                        return null;
                      },
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _pin,
                      obscureText: _obscurePin,
                      style: const TextStyle(color: kInk, fontFamily: kFontDisplay, fontSize: 14, letterSpacing: 2),
                      cursorColor: kGold,
                      keyboardType: TextInputType.number,
                      maxLength: 6,
                      decoration: InputDecoration(
                        labelText: 'PIN baru (6 digit)',
                        prefixIcon: const Icon(Icons.pin_outlined),
                        counterText: '',
                        suffixIcon: IconButton(
                          icon: Icon(_obscurePin ? Icons.visibility_off_outlined : Icons.visibility_outlined),
                          onPressed: () => setState(() => _obscurePin = !_obscurePin),
                        ),
                      ),
                      validator: _pinValidator,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _confirmPin,
                      obscureText: true,
                      style: const TextStyle(color: kInk, fontFamily: kFontDisplay, fontSize: 14, letterSpacing: 2),
                      cursorColor: kGold,
                      keyboardType: TextInputType.number,
                      maxLength: 6,
                      decoration: const InputDecoration(labelText: 'Ulangi PIN', prefixIcon: Icon(Icons.pin_outlined), counterText: ''),
                      validator: (value) {
                        final base = _pinValidator(value);
                        if (base != null) return base;
                        if (value != _pin.text) return 'PIN tidak sama.';
                        return null;
                      },
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 10),
                      Container(
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(color: const Color(0x1FFB6F5B), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0x40FB6F5B))),
                        child: Text(_error!, style: const TextStyle(color: Color(0xFFFFB4A6), fontSize: 12, fontWeight: FontWeight.w600)),
                      ),
                    ],
                    const SizedBox(height: 16),
                    FilledButton(
                      onPressed: _busy ? null : _submit,
                      style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, padding: const EdgeInsets.symmetric(vertical: 15)),
                      child: _busy
                          ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2.4, color: Colors.black))
                          : const Text('SIMPAN PIN', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 14, letterSpacing: 1.4)),
                    ),
                    if (_enabled == true) ...[
                      const SizedBox(height: 8),
                      TextButton.icon(
                        onPressed: _busy ? null : _deletePin,
                        icon: const Icon(Icons.delete_outline_rounded, color: Color(0xFFFFB4A6), size: 18),
                        label: const Text('Hapus PIN', style: TextStyle(color: Color(0xFFFFB4A6), fontWeight: FontWeight.w700)),
                      ),
                    ],
                    const SizedBox(height: 10),
                    const Text(
                      'PIN 6-digit hanya untuk perangkat ini. Jangan bagikan ke siapa pun.',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 10.5, color: kMuted),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
