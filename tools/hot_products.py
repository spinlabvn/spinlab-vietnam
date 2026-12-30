"""Homepage "Sản phẩm hot": the best-selling products from the stock app (kho.spinlab.vn).

Reads https://kho.spinlab.vn/api/public/hot (SKUs ranked by completed sales orders: last 90 days first, then
all-time; no quantities or revenue), maps each SKU to its product page on the website (SKU tables and bike
colour/size data), and fills the #hot grid on index.html with up to 8 of those products, best seller first.
Each card is copied from the product's card on a listing page, with a "Hot" tag.

The last good list is kept in data/hot-products.json, so a build without network gives the same result.
Out-of-stock SKUs are skipped (stock app list + data/out-of-stock.json), so a sold-out product never shows as hot.
If fewer than 4 products can be matched, the current homepage cards are left alone.
Run after build_compare.py and before card_hover.py (hover photos, stock labels and brand tidy-up follow):
    python3 tools/hot_products.py
"""
import glob, json, os, re, sys, urllib.request
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from clean_urls import norm  # noqa: E402

API = 'https://kho.spinlab.vn/api/public/hot'
CACHE = os.path.join(ROOT, 'data', 'hot-products.json')
LIMIT, MIN = 8, 4
CARD = re.compile(r'<article class="p-card"[^>]*>.*?</article>', re.S)

hot, source = None, 'kho.spinlab.vn'
try:
    with urllib.request.urlopen(urllib.request.Request(API, headers={'User-Agent': 'spinlab-site-build'}), timeout=10) as r:
        hot = json.load(r).get('hot')
    if isinstance(hot, list):
        json.dump({'note': 'Mã bán chạy lấy từ kho.spinlab.vn lần gần nhất (tools/hot_products.py).',
                   'updated_at': datetime.now().isoformat(timespec='seconds'), 'hot': hot},
                  open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
except Exception:
    hot = None
if hot is None and os.path.exists(CACHE):
    hot, source = json.load(open(CACHE, encoding='utf-8')).get('hot'), 'bản lưu data/hot-products.json'
if not hot:
    print('sản phẩm hot: chưa có dữ liệu bán hàng từ kho — giữ nguyên trang chủ')
    sys.exit(0)

out = set()
try:
    with urllib.request.urlopen(urllib.request.Request(API.replace('/hot', '/stock'), headers={'User-Agent': 'spinlab-site-build'}), timeout=10) as r:
        out = {k.upper() for k in json.load(r).get('out', [])}
except Exception:
    pass
MAN = json.load(open(os.path.join(ROOT, 'data', 'out-of-stock.json'), encoding='utf-8'))
out |= {k.upper() for k in MAN.get('skus', [])}

pages = sorted(os.path.basename(f) for f in glob.glob(os.path.join(ROOT, '*.html')) if not f.endswith('v1-premium.html'))
page_of, cards = {}, {}
for f in pages:
    s = open(os.path.join(ROOT, f), encoding='utf-8').read()
    for k in re.findall(r'data-sku="([^"]+)"', s):
        page_of.setdefault(k.upper(), f)
    i = s.find('const D = {"colors"')
    if i >= 0:
        try:
            for k in json.JSONDecoder().raw_decode(s, i + len('const D = '))[0].get('skus', {}).values():
                page_of.setdefault(str(k).upper(), f)
        except ValueError:
            pass
    if f in ('index.html', 'so-sanh.html'):
        continue
    for c in CARD.findall(s):
        h = re.search(r'class="stretch" href="([^"#]+)', c)
        if h:
            cards.setdefault(norm(h.group(1)), c)

def sold_out_page(f):
    """every colour of the bike is on the manual out-of-stock list"""
    cols = MAN.get('colors', {}).get(f[:-5])
    return bool(cols) and set(re.findall(r'name="color" value="([^"]+)"', open(os.path.join(ROOT, f), encoding='utf-8').read())) <= set(cols)


chosen = []
for k in hot:
    if str(k).upper() in out:
        continue
    p = page_of.get(str(k).upper())
    if p and sold_out_page(p):
        continue
    if p and p not in chosen and p in cards:
        chosen.append(p)
    if len(chosen) == LIMIT:
        break
if len(chosen) < MIN:
    print(f'sản phẩm hot: chỉ khớp {len(chosen)} sản phẩm với trang web — giữ nguyên trang chủ')
    sys.exit(0)


def hot_card(c):
    c = re.sub(r'<img class="alt"[^>]*>', '', c)
    c = re.sub(r'(<div class="p-img[^"]*">)\s*(?:<span class="tag[^"]*">[^<]*</span>)*', r'\1<span class="tag hot">Hot</span>', c, count=1)
    return re.sub(r'\s*\n\s*', '', c)


p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
m = re.search(r'(<section class="section" id="hot".*?<div class="grid">\n)(.*?)(\n\s*</div>\n\s*</div>\n\s*</section>)', s, re.S)
if not m:
    print('sản phẩm hot: không tìm thấy mục #hot trên trang chủ')
    sys.exit(1)
body = '\n'.join('        ' + hot_card(cards[c]) for c in chosen)
t = s[:m.start(2)] + body + s[m.end(2):]
if t != s:
    open(p, 'w', encoding='utf-8').write(t)
print(f'sản phẩm hot theo đơn bán ({source}): ' + ', '.join(c[:-5] for c in chosen))
