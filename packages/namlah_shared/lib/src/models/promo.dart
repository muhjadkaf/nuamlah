/// Promo / program LokalMart dari `GET /api/customer/promo` (Odoo `lokalmart.promo`).
class LokalMartPromo {
  final int id;
  final String title;
  final String subtitle;
  final String? image; // data URI (base64) atau null
  final String ctaLabel;
  final String ctaUrl;

  const LokalMartPromo({
    required this.id,
    required this.title,
    this.subtitle = '',
    this.image,
    this.ctaLabel = '',
    this.ctaUrl = '',
  });

  factory LokalMartPromo.fromJson(Map<String, dynamic> json) => LokalMartPromo(
        id: (json['id'] as num?)?.toInt() ?? 0,
        title: '${json['title'] ?? ''}',
        subtitle: '${json['subtitle'] ?? ''}',
        image: (json['image'] as String?)?.isNotEmpty == true ? json['image'] as String : null,
        ctaLabel: '${json['ctaLabel'] ?? ''}',
        ctaUrl: '${json['ctaUrl'] ?? ''}',
      );
}
