"""Live "Hết hàng" (out of stock) labels from the stock app (kho.spinlab.vn).

The page asks https://kho.spinlab.vn/api/public/stock for the SKUs that are out of stock
(stock at Kho chính + Showroom ≤ 0) and marks:
- on a product page: each out-of-stock row of the SKU table, and a note under the price when the
  selected size/colour is out of stock;
- on any page: product cards whose product page has SKUs that are ALL out of stock.
SKUs that the stock app does not know are left alone. If the stock app cannot be reached, only the manual list applies.
Manual list: data/out-of-stock.json — "skus" (always out) and "colors" (page -> colour values out, e.g. a Story bike colour;
the colour option gets a "Hết hàng" tag and a note shows while it is selected; a card is marked when every colour is out).
The list is kept for 5 minutes in sessionStorage.

Idempotent; run after card_hover.py and before clean_urls.py (so the English pages get it too):
    python3 tools/stock_live.py
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from clean_urls import norm  # noqa: E402

API = 'https://kho.spinlab.vn/api/public/stock'
CSS = '''/* Live stock */
.stock-out-tag{display:inline-block;margin-left:8px;padding:1px 8px;border-radius:99px;background:#fde8e8;color:#b42318;font-size:12px;font-weight:700;white-space:nowrap;vertical-align:middle}
.sku-table tr.is-out td{color:#98a2b3}
.sku-table tr.is-out .stock-out-tag{color:#b42318}
.stock-note{margin:6px 0 0;padding:8px 12px;border-radius:10px;background:#fde8e8;color:#b42318;font-weight:600;font-size:14px}
.p-card .stock-out-card{position:absolute;bottom:10px;left:10px;z-index:2;padding:3px 10px;border-radius:99px;background:#b42318;color:#fff;font-size:12px;font-weight:700;pointer-events:none}
.p-card.is-out .p-img img{opacity:.55}
.size-opts label.is-out span{color:#98a2b3;border-style:dashed;text-decoration:line-through;text-decoration-thickness:1px}
.size-opts label.is-out input:checked+span{color:#fff;background:#98a2b3;border-color:#98a2b3}
.stock-out-tag[hidden]{display:none}
.buy legend .stock-out-tag{margin-left:6px;padding:0 8px;font-size:11px;letter-spacing:0;text-transform:none}
'''
JS = '''// Live stock: "Hết hàng" labels from kho.spinlab.vn (tools/stock_live.py)
(() => {
  const EN = (document.documentElement.lang || '').startsWith('en');
  const OUT = EN ? 'Out of stock' : 'Hết hàng';
  const NOTE = EN ? 'This size is out of stock — contact us to pre-order' : 'Mã này đang tạm hết hàng — liên hệ để đặt trước';
  const CNOTE = EN ? 'This colour is out of stock — contact us to pre-order' : 'Màu này đang tạm hết hàng — liên hệ để đặt trước';
  const ANOTE = EN ? 'This bike is out of stock — contact us to pre-order' : 'Xe đang tạm hết hàng — liên hệ để đặt trước';
  const MAN = __MANUAL__;
  const KEY = 'spl-stock-out', TTL = 300e3;
  const load = async () => {
    try { const c = JSON.parse(sessionStorage.getItem(KEY) || 'null'); if (c && Date.now() - c.t < TTL) return c.out; } catch (_) {}
    const r = await fetch('__API__', { cache: 'no-store' }); if (!r.ok) throw 0;
    const out = (await r.json()).out || [];
    try { sessionStorage.setItem(KEY, JSON.stringify({ t: Date.now(), out })); } catch (_) {}
    return out;
  };
  const PAGES = __PAGES__;
  const pageOf = (href) => { try { return new URL(href, location.href).pathname.replace(/^\\/(en\\/)?/, '').replace(/\\.html$/, '').replace(/\\/$/, '') || 'index'; } catch (_) { return ''; } };
  load().catch(() => []).then((list) => {
    const out = new Set(list.concat(MAN.skus).map((s) => s.toUpperCase()));
    const isOut = (s) => out.has(String(s || '').trim().toUpperCase());
    const tag = (cls) => { const b = document.createElement('span'); b.className = cls; b.textContent = OUT; return b; };
    // Bảng mã sản phẩm
    const rows = [...document.querySelectorAll('.sku-table tbody tr[data-sku]')];
    rows.forEach((tr) => { if (!isOut(tr.dataset.sku)) return; tr.classList.add('is-out');
      const td = [...tr.cells].find((c) => c.textContent.trim() === tr.dataset.sku) || tr.cells[0]; td.appendChild(tag('stock-out-tag')); });
    // Mã đang chọn (dưới giá)
    const price = document.querySelector('.buy .price-row');
    // Màu hết hàng (danh sách nhập tay)
    const cols = [...document.querySelectorAll('input[name="color"]')].filter((i) => MAN.colors.includes(i.value));
    cols.forEach((i) => { const l = i.closest('label'); if (l) { l.classList.add('is-out'); l.title = OUT; } });
    const allCols = document.querySelectorAll('input[name="color"]').length, allOut = cols.length > 0 && cols.length === allCols;
    const leg = document.getElementById('color-name'), legTag = tag('stock-out-tag'); legTag.hidden = true; if (leg) leg.after(legTag);
    const colOut = () => { const i = document.querySelector('input[name="color"]:checked'); return !!i && MAN.colors.includes(i.value); };
    if (price && (rows.length || cols.length)) {
      const note = document.createElement('p'); note.className = 'stock-note'; note.hidden = true; note.textContent = NOTE;
      price.after(note);
      const skus = [...new Set(rows.map((r) => r.dataset.sku))];
      const cur = () => {
        const z = document.getElementById('sz-sku'); if (z && z.textContent.trim() && z.textContent.trim() !== '—') return z.textContent.trim();
        const i = document.querySelector('input[data-sku]:checked'); if (i) return i.dataset.sku;
        const r = document.querySelector('.sku-table tbody tr.on[data-sku]'); if (r) return r.dataset.sku;
        return skus.length === 1 ? skus[0] : '';
      };
      const upd = () => { const c = colOut(), t = c ? (allOut ? ANOTE : CNOTE) : NOTE, h = !(c || isOut(cur()));
        if (legTag.hidden === c) legTag.hidden = !c;
        if (note.textContent !== t) note.textContent = t;   // write only on change: the observer below watches .buy
        if (note.hidden !== h) note.hidden = h; };
      upd();
      new MutationObserver(upd).observe(document.querySelector('.buy'), { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class', 'checked'] });
      document.addEventListener('change', upd);
    }
    // Thẻ sản phẩm: hết hàng khi mọi mã của trang sản phẩm đều hết
    document.querySelectorAll('.p-card').forEach((c) => {
      const a = c.querySelector('a.stretch'); const skus = a && PAGES[pageOf(a.getAttribute('href'))];
      const pg = a && pageOf(a.getAttribute('href'));
      if (!(MAN.allOut.includes(pg) || (skus && skus.every(isOut))) || c.querySelector('.stock-out-card')) return;
      c.classList.add('is-out');
      const img = c.querySelector('.p-img'); if (img) { if (getComputedStyle(img).position === 'static') img.style.position = 'relative'; img.appendChild(tag('stock-out-card')); }
    });
  }).catch(() => {});
})();
'''
CSS_RX = re.compile(r'/\* Live stock \*/\n(?:[.][^\n]*\n)+')
JS_RX = re.compile(r'// Live stock:.*?\}\)\(\);\n', re.S)
CARD_HREF = re.compile(r'<article class="p-card"[^>]*>.*?class="stretch" href="([^"#]+)', re.S)

files = sorted(f for f in glob.glob(os.path.join(ROOT, '*.html')) if not f.endswith('v1-premium.html'))
MANUAL = json.load(open(os.path.join(ROOT, 'data', 'out-of-stock.json'), encoding='utf-8'))
all_out = []   # pages whose every colour is on the manual list
for pg, out_cols in MANUAL.get('colors', {}).items():
    f = os.path.join(ROOT, pg + '.html')
    if os.path.exists(f) and set(re.findall(r'name="color" value="([^"]+)"', open(f, encoding='utf-8').read())) <= set(out_cols):
        all_out.append(pg)
skus_of = {}
for f in files:
    s = open(f, encoding='utf-8').read()
    k = list(dict.fromkeys(re.findall(r'<tr data-sku="([^"]+)"', s)))
    if k:
        skus_of[os.path.basename(f)[:-5]] = k

n = 0
for f in files:
    s = open(f, encoding='utf-8').read()
    t = JS_RX.sub('', CSS_RX.sub('', s))
    me = os.path.basename(f)[:-5]
    pages = {}
    if me in skus_of:
        pages[me] = skus_of[me]
    for h in CARD_HREF.findall(t):
        p = norm(h)[:-5]
        if p in skus_of:
            pages[p] = skus_of[p]
    man_cols = MANUAL.get('colors', {}).get(me, [])
    card_out = any(norm(h)[:-5] in all_out for h in CARD_HREF.findall(t))   # a card links to a bike with every colour out
    if (pages or man_cols or card_out) and '</script>\n</body>' in t:
        t = t.replace('</style>', CSS + '</style>', 1)
        man = dict(skus=MANUAL.get('skus', []), colors=man_cols, allOut=all_out)
        js = JS.replace('__API__', API).replace('__PAGES__', json.dumps(pages, separators=(',', ':'))).replace('__MANUAL__', json.dumps(man, ensure_ascii=False, separators=(',', ':')))
        i = t.rindex('</script>\n</body>')  # inside the page's main script, like the other page scripts
        t = t[:i] + js + t[i:]
    if t != s:
        open(f, 'w', encoding='utf-8').write(t)
        n += 1
print(f'nhãn hết hàng theo kho: {len(skus_of)} trang sản phẩm có mã; cập nhật {n} trang')
