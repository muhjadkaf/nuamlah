/// Embed reader Pustaka — implementasi dipilih saat compile:
///   web      → pustaka_reader_frame_web.dart
///   io       → pustaka_reader_frame_mobile.dart
///   lainnya  → pustaka_reader_frame_stub.dart
library;

export 'pustaka_reader_frame_stub.dart'
    if (dart.library.html) 'pustaka_reader_frame_web.dart'
    if (dart.library.io) 'pustaka_reader_frame_mobile.dart';
