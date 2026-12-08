"""Image alt text with the product name (search engines read it; screen readers too):
gallery thumbnails and colour swatches said only "Ảnh 1" / "Đen" — they now repeat their button's full label
(e.g. "Polygon TAMBORA 4 – ảnh 1", "Emume Basic – Đen"), also in the scripts that rebuild the thumbnails
when another colour or version is chosen. Category tiles, banners and article cards whose photo had an empty alt
take the heading next to it ("Xe địa hình", "Lốp gravel Vittoria", the article title). Idempotent; run after card_brand.py and before build_en.py:
    python3 tools/img_alt.py
"""
import glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# <button ... data-alt="X" ...><img ... alt="Y">  ->  alt="X"
STATIC = re.compile(r'(<button\b[^>]*\bdata-alt="([^"]+)"[^>]*>\s*<img\b[^>]*?\balt=")[^"]*(")')
# script templates: data-alt="${…} – ảnh ${i+1}"><img src="${u}…" alt="Ảnh ${i+1}">
TEMPLATE = re.compile(r'(data-alt="([^"]*\$\{[^"]*)"><img src="[^"]*" alt=")[^"]*(")')

# <a …><img … alt=""> … <h3>Heading</h3> or <div class="cat-label">Label <span>…</a>  ->  alt="Heading"
LINK = re.compile(r'<a\b[^>]*>(?:(?!</a>).)*?</a>', re.S)
EMPTY = re.compile(r'(<img\b(?![^>]*class="(?:alt|bg|brand-logo)")(?![^>]*Zalo)[^>]*?\balt=")(")')
HEAD = re.compile(r'<h3[^>]*>(.*?)</h3>|<div class="cat-label">([^<]+)', re.S)


def by_heading(m):
    a = m.group(0)
    h = HEAD.search(a)
    if not h or not EMPTY.search(a):
        return a
    text = re.sub(r'<[^>]+>', '', h.group(1) or h.group(2)).strip()
    return EMPTY.sub(lambda x: x.group(1) + text + x.group(2), a, 1) if text else a


n = 0
for f in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
    s = open(f, encoding='utf-8').read()
    t = STATIC.sub(lambda m: m.group(1) + m.group(2) + m.group(3), s)
    t = TEMPLATE.sub(lambda m: m.group(1) + m.group(2) + m.group(3), t)
    t = LINK.sub(by_heading, t)
    if t != s:
        open(f, 'w', encoding='utf-8').write(t)
        n += 1
print(f'alt ảnh theo tên sản phẩm: cập nhật {n} trang')
