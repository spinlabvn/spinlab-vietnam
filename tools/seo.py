"""Search engine tags for every page (Vietnamese and English), plus sitemap.xml and robots.txt.

Each page gets, in one block before </head>:
  - canonical URL and absolute hreflang links (vi, en, x-default),
  - Open Graph / Twitter tags (title, description, image) for link previews,
  - JSON-LD structured data: the store (BicycleStore) and the website name "Spinlab" on the homepage,
    Product + price on product pages, BreadcrumbList wherever the page has a breadcrumb.
The homepage also gets a heading (h1) with the brand name for screen readers and search engines.
Idempotent; run LAST, after build_en.py:
    python3 tools/seo.py
"""
import glob, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://spinlab.vn'
SKIP = {'v1-premium.html'}                       # old design draft: kept out of Google
ORG_ID = SITE + '/#store'
SOCIAL = ['https://www.facebook.com/profile.php?id=61573821032401', 'https://www.instagram.com/spinlabvn/',
          'https://www.youtube.com/@Spinlabvn', 'https://www.tiktok.com/@spinlab.vn']
LOGO = SITE + '/img/favicon/icon-192.png'
H1 = {False: 'Spinlab — Nhà phân phối xe đạp Polygon và lốp Vittoria chính hãng',
      True: 'Spinlab — Official distributor of Polygon bikes and Vittoria tyres'}

BLOCK_RX = re.compile(r'\n?<!-- seo -->.*?<!-- /seo -->', re.S)
ALT_RX = re.compile(r'\s*<link rel="alternate" hreflang="[^"]*" href="[^"]*">')
H1_RX = re.compile(r'<h1 class="sr-only" data-seo>.*?</h1>')
T = lambda s: html.unescape(re.sub(r'<[^>]+>', '', s or '')).strip()
A = lambda s: html.escape(s, quote=True)


def page_url(rel):
    """'index.html' -> https://spinlab.vn/, 'en/home.html' -> .../en/home, 'xe-road.html' -> .../xe-road"""
    if rel == 'index.html':
        return SITE + '/'
    return SITE + '/' + rel[:-5]


def absu(u):
    if not u:
        return ''
    if u.startswith('//'):
        return 'https:' + u
    if u.startswith('http'):
        return u
    return SITE + '/' + u.lstrip('/')


def store(en):
    return {'@type': 'BicycleStore', '@id': ORG_ID, 'name': 'Spinlab', 'alternateName': ['Spinlab Việt Nam', 'Công ty TNHH Spinlab Việt Nam'],
            'legalName': 'Công ty TNHH Spinlab Việt Nam', 'taxID': '0318844446', 'url': SITE + '/', 'logo': LOGO, 'image': LOGO,
            'description': H1[en], 'telephone': '+84399337533',
            'address': {'@type': 'PostalAddress', 'streetAddress': '13 đường 14, khu phố 4, phường An Khánh',
                        'addressLocality': 'Thành phố Hồ Chí Minh', 'addressCountry': 'VN'},
            'brand': [{'@type': 'Brand', 'name': b} for b in ('Polygon', 'Vittoria', 'Story Bike', 'Emume')],
            'sameAs': SOCIAL}


def website(en):
    return {'@type': 'WebSite', '@id': SITE + '/#website', 'name': 'Spinlab', 'alternateName': ['Spinlab Việt Nam', 'spinlab.vn'],
            'url': SITE + '/', 'inLanguage': ['vi', 'en'], 'publisher': {'@id': ORG_ID}}


def breadcrumb(s, url):
    nav = re.search(r'<nav class="crumbs"[^>]*>(.*?)</nav>', s, re.S)
    if not nav:
        return None
    items = []
    for li in re.findall(r'<li[^>]*>(.*?)</li>', nav.group(1), re.S):
        m = re.search(r'href="([^"]+)"', li)
        items.append((T(li), absu(m.group(1)) if m else url))
    if len(items) < 2:
        return None
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(items)]}


def vnd(label):
    d = re.sub(r'\D', '', label or '')
    return int(d) if d else None


def product(s, url, desc):
    if '<span class="p-price big">' not in s:
        return None
    main = re.search(r'<main id="main".*?</main>', s, re.S)
    m = main.group(0) if main else s
    name = T(re.search(r'<h1[^>]*>(.*?)</h1>', m, re.S).group(1)) if '<h1' in m else ''
    if not name:
        return None
    imgs = []
    for src in re.findall(r'<img[^>]*?(?:id="g-main"[^>]*?src="([^"]+)"|src="([^"]+)"[^>]*?id="g-main")', m):
        imgs.append(absu(src[0] or src[1]))
    for src in re.findall(r'<button[^>]*class="[^"]*thumb[^"]*"[^>]*>\s*<img[^>]*src="([^"]+)"', m)[:5]:
        u = absu(src)
        if u not in imgs:
            imgs.append(u)
    brand = T((re.search(r'<span class="p-brand">(.*?)</span>', m, re.S) or re.search(r'()', '')).group(1)).split('·')[0].strip()
    brand = brand.title() if brand.isupper() else brand
    p = {'@type': 'Product', 'name': name, 'url': url}
    if imgs:
        p['image'] = imgs
    if desc:
        p['description'] = desc
    if brand:
        p['brand'] = {'@type': 'Brand', 'name': brand}
    sku = re.search(r'id="sz-sku"[^>]*>([^<]+)<', m)
    if sku and sku.group(1).strip():
        p['sku'] = sku.group(1).strip()
    # price: per-SKU map on Vittoria pages, otherwise the page price; none when it says "Liên hệ"
    pmap = re.search(r'const P = (\{[^}]*\})', s)
    prices = sorted({v for v in (vnd(x) for x in json.loads(pmap.group(1)).values()) if v}) if pmap else []
    if not prices:
        one = vnd(re.search(r'<span class="p-price big">([^<]*)</span>', m).group(1))
        prices = [one] if one else []
    seller = {'@id': ORG_ID}
    if len(prices) > 1:
        p['offers'] = {'@type': 'AggregateOffer', 'priceCurrency': 'VND', 'lowPrice': prices[0], 'highPrice': prices[-1],
                       'offerCount': len(prices), 'itemCondition': 'https://schema.org/NewCondition', 'seller': seller}
    elif prices:
        p['offers'] = {'@type': 'Offer', 'priceCurrency': 'VND', 'price': prices[0], 'url': url,
                       'itemCondition': 'https://schema.org/NewCondition', 'seller': seller}
    return p


def process(rel, s):
    en = rel.startswith('en/')
    url = page_url(rel)
    # hreflang: relative links from build_en, or the absolute ones of an earlier run of this script
    alts = dict(re.findall(r'<link rel="alternate" hreflang="(vi|en)" href="([^"]*)">', s))
    s = BLOCK_RX.sub('', s)
    s = H1_RX.sub('', s)
    if os.path.basename(rel) in SKIP:
        return s.replace('</head>', '<!-- seo --><meta name="robots" content="noindex"><!-- /seo -->\n</head>', 1), None
    s = ALT_RX.sub('', s)
    alts = {k: (SITE + '/' if v in ('/', '/trangchu') else absu(v)) for k, v in alts.items() if k in ('vi', 'en')}
    title = T((re.search(r'<title>(.*?)</title>', s, re.S) or re.search(r'()', '')).group(1))
    desc = html.unescape((re.search(r'<meta name="description" content="([^"]*)"', s) or re.search(r'()', '')).group(1))
    main = re.search(r'<main id="main".*?</main>', s, re.S)
    m = main.group(0) if main else s
    img = re.search(r'id="g-main"[^>]*src="([^"]+)"|src="([^"]+)"[^>]*id="g-main"', m)
    img = (img.group(1) or img.group(2)) if img else ''
    if not img:  # share picture named by the page itself (homepage: its banners are too wide to share)
        og = re.search(r'data-og="([^"]+)"', m)
        img = og.group(1) if og else ''
    if not img:
        first = re.search(r'<img[^>]*src="((?:https?:)?//[^"]+|/?img/[^"]+)"', m)
        img = first.group(1) if first else LOGO
    img = absu(img)
    is_home = rel in ('index.html', 'en/home.html')
    prod = product(s, url, desc)
    graph = []
    if is_home:
        graph += [store(en), website(en)]
    if prod:
        graph.append(prod)
    bc = breadcrumb(s, url)
    if bc:
        graph.append(bc)
    lines = [f'<link rel="canonical" href="{A(url)}">']
    for k in ('vi', 'en'):
        if k in alts:
            lines.append(f'<link rel="alternate" hreflang="{k}" href="{A(alts[k])}">')
    if 'vi' in alts:
        lines.append(f'<link rel="alternate" hreflang="x-default" href="{A(alts["vi"])}">')
    lines += [f'<meta property="og:type" content="{"product" if prod else "website"}">',
              '<meta property="og:site_name" content="Spinlab">',
              f'<meta property="og:locale" content="{"en_US" if en else "vi_VN"}">',
              f'<meta property="og:title" content="{A(title)}">',
              f'<meta property="og:description" content="{A(desc)}">',
              f'<meta property="og:url" content="{A(url)}">',
              f'<meta property="og:image" content="{A(img)}">',
              '<meta name="twitter:card" content="summary_large_image">']
    if graph:
        data = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, separators=(',', ':'))
        lines.append('<script type="application/ld+json">' + data.replace('</', '<\\/') + '</script>')
    s = s.replace('</head>', '<!-- seo -->\n' + '\n'.join(lines) + '\n<!-- /seo -->\n</head>', 1)
    if is_home and not re.search(r'<h1[\s>]', m):
        s = re.sub(r'(<main id="main"[^>]*>)', lambda x: x.group(1) + f'<h1 class="sr-only" data-seo>{A(H1[en])}</h1>', s, 1)
    return s, (url, alts)


entries = []
n = 0
files = sorted(os.path.basename(f) for f in glob.glob(os.path.join(ROOT, '*.html'))) + \
        sorted('en/' + os.path.basename(f) for f in glob.glob(os.path.join(ROOT, 'en', '*.html')))
for rel in files:
    p = os.path.join(ROOT, rel)
    s = open(p, encoding='utf-8').read()
    if '<html' not in s:
        continue
    t, entry = process(rel, s)
    if entry:
        entries.append(entry)
    if t != s:
        open(p, 'w', encoding='utf-8').write(t)
        n += 1

# sitemap.xml: every public page, with its other-language version
out = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for url, alts in entries:
    out.append(f'<url><loc>{html.escape(url)}</loc>' + ''.join(
        f'<xhtml:link rel="alternate" hreflang="{k}" href="{html.escape(v)}"/>' for k, v in sorted(alts.items())) + '</url>')
out.append('</urlset>')
open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write(
    'User-agent: *\nDisallow: /tools/\nDisallow: /data/\nDisallow: /v1-premium\n\n' f'Sitemap: {SITE}/sitemap.xml\n')
print(f'SEO: cập nhật {n} trang; sitemap.xml {len(entries)} địa chỉ; robots.txt')
