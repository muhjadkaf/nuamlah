import 'package:flutter/material.dart';

/// Node tree kategori katalog (expandable) dari /api/catalog/categories.
class CategoryNode {
  final String name;
  final String path;
  final int count;
  final List<CategoryNode> children;

  const CategoryNode({required this.name, required this.path, required this.count, this.children = const []});

  factory CategoryNode.fromJson(Map<String, dynamic> json) => CategoryNode(
        name: '${json['name'] ?? ''}',
        path: '${json['path'] ?? ''}',
        count: (json['count'] as num?)?.toInt() ?? 0,
        children: ((json['children'] as List?) ?? const [])
            .whereType<Map>()
            .map((e) => CategoryNode.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
      );

  /// path daun (segmen terakhir)
  String get leaf => path.contains(' / ') ? path.split(' / ').last : path;
}

/// Warna CategoryTreeSheet — disamakan antar app Namlah / LokalMart lewat
/// dua preset bawaan.
class CategoryTreePalette {
  final Color accent;
  final Color onAccent;
  final Color text;
  final Color faintText;
  final Color tileFill;
  final Color tileBorder;
  final Color handle;
  final String? displayFontFamily;

  const CategoryTreePalette({
    required this.accent,
    required this.onAccent,
    required this.text,
    required this.faintText,
    required this.tileFill,
    required this.tileBorder,
    required this.handle,
    this.displayFontFamily,
  });

  /// Varian "Namlah" (deep green + cream + emas).
  const CategoryTreePalette.namlah()
      : accent = const Color(0xFFF0B848),
        onAccent = const Color(0xFF0C2F21),
        text = const Color(0xFFFFFDF7),
        faintText = const Color(0x99FFFDF7),
        tileFill = const Color(0x1FFFFFDF),
        tileBorder = const Color(0x33FFFDF7),
        handle = const Color(0x8CF0B848),
        displayFontFamily = null;

  /// Varian "LokalMart" (dark + emas, font display Space Grotesk).
  const CategoryTreePalette.lokalmart()
      : accent = const Color(0xFFF0B848),
        onAccent = const Color(0xFF0A0A0B),
        text = const Color(0xFFF4F4F5),
        faintText = const Color(0xFF9A9AA1),
        tileFill = const Color(0xFF1B1B1F),
        tileBorder = const Color(0x14FFFFFF),
        handle = const Color(0x669A9AA1),
        displayFontFamily = 'Space Grotesk';
}

/// Bottom sheet "Kategori" (shared mobile + customer):
/// - seluruh path kategori dapat di-expand/collapse (multi-level)
/// - pencarian men-filter tree secara rekursif
/// - tap baris = pilih kategori (path lengkap)
class CategoryTreeSheet extends StatefulWidget {
  final List<CategoryNode> roots;
  final String? selectedPath;
  final int totalCount;

  /// null = kembali ke "Semua kategori".
  final void Function(String? path) onSelect;
  final CategoryTreePalette palette;

  const CategoryTreeSheet({
    super.key,
    required this.roots,
    required this.selectedPath,
    required this.totalCount,
    required this.onSelect,
    required this.palette,
  });

  @override
  State<CategoryTreeSheet> createState() => _CategoryTreeSheetState();
}

class _CategoryTreeSheetState extends State<CategoryTreeSheet> {
  final _search = TextEditingController();
  String _q = '';

  CategoryTreePalette get p => widget.palette;

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  List<CategoryNode> get _visibleRoots {
    final q = _q.trim().toLowerCase();
    if (q.isEmpty) return widget.roots;
    return _filterNodes(widget.roots, q);
  }

  List<CategoryNode> _filterNodes(List<CategoryNode> nodes, String q) {
    final out = <CategoryNode>[];
    for (final node in nodes) {
      final kids = _filterNodes(node.children, q);
      if (node.name.toLowerCase().contains(q) || kids.isNotEmpty) {
        out.add(CategoryNode(name: node.name, path: node.path, count: node.count, children: kids));
      }
    }
    return out;
  }

  @override
  Widget build(BuildContext context) {
    final roots = _visibleRoots;
    final palette = p;
    return SafeArea(
      child: Column(
        children: [
          const SizedBox(height: 10),
          Container(width: 46, height: 5, decoration: BoxDecoration(color: palette.handle, borderRadius: BorderRadius.circular(99))),
          Padding(
            padding: const EdgeInsets.fromLTRB(18, 12, 12, 4),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    'Kategori',
                    style: TextStyle(
                      color: palette.text,
                      fontFamily: palette.displayFontFamily,
                      fontWeight: FontWeight.w800,
                      fontSize: 19,
                      letterSpacing: 0.2,
                    ),
                  ),
                ),
                if (widget.selectedPath != null)
                  TextButton.icon(
                    onPressed: () => widget.onSelect(null),
                    icon: Icon(Icons.refresh_rounded, size: 16, color: palette.accent),
                    label: Text('Reset', style: TextStyle(color: palette.accent, fontSize: 12, fontWeight: FontWeight.w800)),
                  ),
                IconButton(
                  onPressed: () => Navigator.of(context).maybePop(),
                  icon: Icon(Icons.close_rounded, color: palette.text),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 2, 16, 12),
            child: TextField(
              controller: _search,
              onChanged: (v) => setState(() => _q = v),
              style: TextStyle(color: palette.text, fontWeight: FontWeight.w600),
              decoration: InputDecoration(
                hintText: 'Cari kategori…',
                hintStyle: TextStyle(color: palette.faintText, fontWeight: FontWeight.w500),
                prefixIcon: Icon(Icons.search_rounded, size: 18, color: palette.accent),
                suffixIcon: _q.isNotEmpty
                    ? IconButton(icon: Icon(Icons.close_rounded, size: 17, color: palette.text), onPressed: () { _search.clear(); setState(() => _q = ''); })
                    : null,
                isDense: true,
                filled: true,
                fillColor: palette.tileFill,
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: BorderSide.none),
              ),
            ),
          ),
          Expanded(
            child: ListView(
              padding: const EdgeInsets.only(bottom: 20),
              children: [
                _AllTile(palette: palette, total: widget.totalCount, selected: widget.selectedPath == null, onTap: () => widget.onSelect(null)),
                if (roots.isEmpty)
                  Padding(
                    padding: const EdgeInsets.all(26),
                    child: Text('Tidak ada kategori cocok dengan pencarian.', style: TextStyle(color: palette.faintText, fontSize: 13)),
                  ),
                for (final root in roots)
                  _CategoryTile(palette: palette, node: root, depth: 0, selectedPath: widget.selectedPath, onSelect: widget.onSelect),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _AllTile extends StatelessWidget {
  final CategoryTreePalette palette;
  final int total;
  final bool selected;
  final VoidCallback onTap;

  const _AllTile({required this.palette, required this.total, required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final p = palette;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(14),
      child: Container(
        margin: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        decoration: BoxDecoration(
          color: selected ? p.accent : p.tileFill,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: p.tileBorder),
        ),
        child: Row(
          children: [
            Icon(Icons.apps_rounded, size: 18, color: selected ? p.onAccent : p.accent),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                'Semua ($total)',
                style: TextStyle(color: selected ? p.onAccent : p.text, fontWeight: FontWeight.w800, fontSize: 13),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _CategoryTile extends StatefulWidget {
  final CategoryTreePalette palette;
  final CategoryNode node;
  final int depth;
  final String? selectedPath;
  final void Function(String? path) onSelect;

  const _CategoryTile({required this.palette, required this.node, required this.depth, required this.selectedPath, required this.onSelect});

  @override
  State<_CategoryTile> createState() => _CategoryTileState();
}

class _CategoryTileState extends State<_CategoryTile> {
  bool _expanded = false;

  @override
  void initState() {
    super.initState();
    _expanded = widget.selectedPath != null && widget.selectedPath != widget.node.path && widget.selectedPath!.startsWith('${widget.node.path} / ');
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.palette;
    final node = widget.node;
    final kids = node.children;
    final selected = widget.selectedPath == node.path;
    final leaf = kids.isEmpty;
    final indent = 12.0 + widget.depth * 22.0;

    return Column(
      children: [
        InkWell(
          onTap: () => widget.onSelect(node.path),
          child: Padding(
            padding: EdgeInsets.fromLTRB(indent, 11, 16, 11),
            child: Row(
              children: [
                if (!leaf)
                  InkWell(
                    onTap: () => setState(() => _expanded = !_expanded),
                    borderRadius: BorderRadius.circular(8),
                    child: Padding(
                      padding: const EdgeInsets.all(3),
                      child: Icon(_expanded ? Icons.keyboard_arrow_down_rounded : Icons.chevron_right_rounded, size: 20, color: p.accent),
                    ),
                  )
                else
                  const SizedBox(width: 26),
                Icon(leaf ? Icons.label_outline_rounded : (_expanded ? Icons.folder_open_rounded : Icons.folder_rounded), size: 15, color: selected ? p.accent : p.faintText),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    node.name,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(color: selected ? p.accent : p.text, fontWeight: selected ? FontWeight.w800 : FontWeight.w600, fontSize: 13),
                  ),
                ),
                const SizedBox(width: 6),
                Text('${node.count}', style: TextStyle(color: p.faintText, fontSize: 11, fontWeight: FontWeight.w800)),
              ],
            ),
          ),
        ),
        if (_expanded && kids.isNotEmpty)
          for (final child in kids) _CategoryTile(palette: p, node: child, depth: widget.depth + 1, selectedPath: widget.selectedPath, onSelect: widget.onSelect),
      ],
    );
  }
}
