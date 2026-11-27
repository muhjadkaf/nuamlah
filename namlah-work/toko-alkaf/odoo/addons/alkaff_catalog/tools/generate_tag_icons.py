"""Buat file ikon PNG untuk setiap tag klasifikasi parfum Alkaff.

Ikon diambil dari emoji di depan `product.tag.name` supaya simbol di kanban
selalu konsisten dengan label teksnya. Font yang dipakai: Noto Color Emoji.

Jalankan dari root modul:
    python3 tools/generate_tag_icons.py
"""

import html
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

MODULE = Path(__file__).resolve().parents[1]
TAG_XML = MODULE / 'data' / 'product_tag.xml'
ICON_DIR = MODULE / 'static' / 'icon'
FONT_CANDIDATES = (
    '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',
)
CANVAS = 128
FONT_SIZE = 109
OUTPUT_SIZE = 64


def font_path():
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    found = subprocess.run(
        ['fc-match', '-f', '%{file}', 'Noto Color Emoji'],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if found and Path(found).exists():
        return found
    raise RuntimeError('Font Noto Color Emoji tidak ditemukan.')


def render(emoji, font):
    img = Image.new('RGBA', (CANVAS, CANVAS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.text((0, 0), emoji, font=font, embedded_color=True)
    bbox = img.getbbox()
    if bbox is None:
        raise ValueError('Emoji %r tidak punya glyph di font yang dipakai.' % emoji)
    cropped = img.crop(bbox)
    # Ruang gelap di sekitar glyph dirapikan jadi kanvas persegi.
    side = max(cropped.size)
    square = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    square.paste(cropped, ((side - cropped.width) // 2, (side - cropped.height) // 2))
    return square.resize((OUTPUT_SIZE, OUTPUT_SIZE), Image.Resampling.LANCZOS)


def main():
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(font_path(), FONT_SIZE)
    root = ET.parse(TAG_XML).getroot()
    records = [node for node in root if node.tag == 'record']
    made = []
    for record in records:
        field = next(f for f in record.findall('field') if f.get('name') == 'name')
        label = field.text or ''
        emoji = label.split(' ', 1)[0]
        target = ICON_DIR / ('%s.png' % record.get('id'))
        render(emoji, font).save(target, format='PNG', optimize=True)
        made.append((record.get('id'), label, target.name))
    print('Dibuat %d ikon di %s' % (len(made), ICON_DIR))
    for xmlid, label, filename in made:
        print('  %-40s %s' % (xmlid, html.unescape(label)))


if __name__ == '__main__':
    main()
