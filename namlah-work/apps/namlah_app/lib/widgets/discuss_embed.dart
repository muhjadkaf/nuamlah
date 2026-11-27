/// Embed Discuss (Komunitas Odoo) — implementasi dipilih saat compile:
///   web      → discuss_embed_web.dart   (iframe same-origin)
///   io       → discuss_embed_mobile.dart (WebView + cookie suntik)
///   lainnya  → discuss_embed_stub.dart
library;

export 'discuss_embed_stub.dart'
    if (dart.library.html) 'discuss_embed_web.dart'
    if (dart.library.io) 'discuss_embed_mobile.dart';
