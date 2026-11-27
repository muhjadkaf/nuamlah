import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'customer_auth_store.dart';
import 'customer_pin_pad.dart';

/// Ganti PIN — satu-satunya "password" akun LokalMart.
/// PIN lama diverifikasi secara lokal (hash), lalu hash baru disimpan.
/// Bila online, server juga di-update agar login di HP/portal tetap sinkron.
class ChangePinScreen extends StatefulWidget {
  const ChangePinScreen({super.key});

  @override
  State<ChangePinScreen> createState() => _ChangePinScreenState();
}

class _ChangePinScreenState extends State<ChangePinScreen> with SingleTickerProviderStateMixin {
  final _store = const CustomerAuthStore();
  final _current = <String>[];
  final _next = <String>[];
  int _pinLength = 6;
  int _stage = 0; // 0 = isi PIN lama, 1 = pilih panjang, 2 = isi PIN baru
  bool _busy = false;
  String? _error;
  CustomerAccount? _account;

  @override
  void initState() {
    super.initState();
    _loadAccount();
  }

  Future<void> _loadAccount() async {
    final account = await _store.load();
    if (!mounted) return;
    setState(() {
      _account = account;
      _pinLength = account?.pinLength ?? 6;
    });
  }

  void _onKey(String digit) {
    if (_busy) return;
    final list = _stage == 0 ? _current : _next;
    if (list.length >= _pinLength) return;
    setState(() {
      list.add(digit);
      _error = null;
    });
    if (_stage == 0 && list.length == _pinLength) _verifyCurrent();
    if (_stage == 2 && list.length == _pinLength) _applyChange();
  }

  void _onBackspace() {
    if (_busy) return;
    final list = _stage == 0 ? _current : _next;
    if (list.isEmpty) return;
    setState(() => list.removeLast());
  }

  Future<void> _verifyCurrent() async {
    setState(() => _busy = true);
    final ok = await _store.verify(_current.join());
    if (!mounted) return;
    if (!ok) {
      setState(() {
        _busy = false;
        _current.clear();
        _error = 'PIN lama salah.';
      });
      return;
    }
    setState(() {
      _busy = false;
      _stage = 1;
      _error = null;
    });
  }

  Future<void> _applyChange() async {
    setState(() => _busy = true);
    final newPin = _next.join();
    final ok = await _store.changePin(oldPin: _current.join(), newPin: newPin);
    if (!mounted) return;
    if (ok == null) {
      setState(() {
        _busy = false;
        _next.clear();
        _error = 'Gagal menyimpan PIN.';
      });
      return;
    }
    // Coba update server juga (jika online). Diabaikan bila offline.
    try {
      final api = context.read<ApiClient>();
      final error = await api.changePin(currentPin: _current.join(), pin: newPin);
      if (!mounted) return;
      if (error != null) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('PIN lokal diperbarui; server diselaraskan nanti.')));
      }
    } catch (_) {
      // offline — abaikan
    }
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('PIN diganti.')));
    Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SizedBox(height: 12),
            Row(
              children: [
                IconButton(onPressed: () => Navigator.of(context).pop(), icon: const Icon(Icons.arrow_back_ios_new_rounded, color: kDeep)),
                const Text('Ganti PIN', style: TextStyle(fontSize: 19, fontWeight: FontWeight.w900, color: kDeep)),
              ],
            ),
            const Padding(padding: EdgeInsets.symmetric(horizontal: 24), child: Text('PIN = satu-satunya password akun LokalMart Anda (4 atau 6 digit).', style: TextStyle(fontSize: 11, color: kMuted, height: 1.4))),
            if (_error != null) ...[
              const SizedBox(height: 6),
              Padding(padding: const EdgeInsets.symmetric(horizontal: 24), child: Text(_error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: Color(0xFFB3372A)))),
            ],
            const SizedBox(height: 12),
            if (_account != null)
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Akun saat ini', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
                    const SizedBox(height: 4),
                    Text(
                      _account!.name,
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: kDeep),
                    ),
                    Text(
                      '${_account!.identifier} · ${_account!.koloniCode}',
                      style: const TextStyle(fontSize: 10, color: kMuted),
                    ),
                  ],
                ),
              ),
            if (_stage == 1) ...[
              const Padding(padding: EdgeInsets.symmetric(horizontal: 24), child: Text('PANJANG PIN BARU', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.3, color: kMuted))),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 24),
                child: Row(
                  children: [
                    for (final length in const [4, 6])
                      Expanded(
                        child: Padding(
                          padding: EdgeInsets.only(right: length == 4 ? 8 : 0),
                          child: OutlinedButton(
                            onPressed: () => setState(() {
                              _pinLength = length;
                              _next.clear();
                              _stage = 2;
                            }),
                            style: OutlinedButton.styleFrom(backgroundColor: _pinLength == length ? kGold : Colors.white, side: const BorderSide(color: kInk, width: 1.6), minimumSize: const Size.fromHeight(44)),
                            child: Text('$length digit', style: const TextStyle(fontWeight: FontWeight.w800, color: kDeep)),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
              const Spacer(),
            ] else ...[
              const Text('', textAlign: TextAlign.center),
              Padding(padding: const EdgeInsets.symmetric(horizontal: 24), child: Text(_stage == 0 ? 'PIN LAMA' : 'PIN BARU', textAlign: TextAlign.center, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.4, color: kMuted))),
              const SizedBox(height: 10),
              Row(mainAxisAlignment: MainAxisAlignment.center, children: [
                for (var i = 0; i < _pinLength; i++)
                  Container(
                    margin: const EdgeInsets.symmetric(horizontal: 10),
                    width: 13,
                    height: 13,
                    decoration: BoxDecoration(color: (_stage == 0 ? _current : _next).length > i ? kDeep : const Color(0xFFE3E8DE), border: Border.all(color: kInk, width: 1.2), shape: BoxShape.circle),
                  ),
              ]),
              const Spacer(),
              AbsorbPointer(
                absorbing: _busy,
                child: CustomerPinPad(length: _pinLength, onKey: _onKey, onBackspace: _onBackspace),
              ),
            ],
            const SizedBox(height: 16),
          ],
        ),
      ),
    );
  }
}
