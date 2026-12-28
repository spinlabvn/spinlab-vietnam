"""Seasonal looks for every page, switched by data/settings.json (admin page: Sản phẩm → Giao diện theo mùa):
- "christmas": snowflake pattern on the page background, a string of lights under the header,
  falling snow over the homepage slider and listing banners, and a snow edge on the footer.
- "tet" (Lunar New Year): apricot (mai) and peach (đào) blossom pattern, red lanterns hanging under the header,
  falling blossoms over the slider and listing banners, and a red/gold cloud edge on the footer.
  "tet_style": "simple" gives a lighter Tết look instead: the normal page background, a static row of mai and đào
  blossoms under the header, a string of firecrackers (dây pháo) hanging at each side, and a red/gold line on the footer.
Only one look is applied; "tet" wins if both are on.
Idempotent; run before clean_urls.py:
    python3 tools/season.py
"""
import glob, json, math, os, random, re
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SET = json.load(open(os.path.join(ROOT, 'data', 'settings.json'), encoding='utf-8'))
TET = SET.get('tet', False)
SIMPLE = TET and SET.get('tet_style') == 'simple'
ON = SET.get('christmas', False) and not TET


def svg(w, h, body):
    return 'url("data:image/svg+xml,' + quote(f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}'>{body}</svg>", safe="/:=' ") + '")'


def flake(x, y, r, color, op):
    """six-armed snowflake: three crossing strokes, each arm with a small V branch"""
    d = ''
    for k in range(6):
        a = math.radians(60 * k)
        ex, ey = x + r * math.cos(a), y + r * math.sin(a)
        d += f'M{x:.1f} {y:.1f}L{ex:.1f} {ey:.1f}'
        bx, by = x + r * .6 * math.cos(a), y + r * .6 * math.sin(a)
        for s in (-1, 1):
            b = a + s * math.radians(40)
            d += f'M{bx:.1f} {by:.1f}L{bx + r * .32 * math.cos(b):.1f} {by + r * .32 * math.sin(b):.1f}'
    return f"<path d='{d}' stroke='{color}' stroke-opacity='{op}' stroke-width='1.3' stroke-linecap='round' fill='none'/>"


def star(x, y, r, color, op):
    """four-point sparkle"""
    q = r * .28
    return (f"<path d='M{x} {y - r}Q{x + q} {y - q} {x + r} {y}Q{x + q} {y + q} {x} {y + r}Q{x - q} {y + q} {x - r} {y}Q{x - q} {y - q} {x} {y - r}Z'"
            f" fill='{color}' fill-opacity='{op}'/>")


RED, GOLD = '#8E210A', '#C9961E'
PATTERN = svg(220, 220, flake(42, 48, 13, RED, .09) + flake(150, 34, 7, GOLD, .32) + flake(118, 128, 16, RED, .07)
              + flake(34, 168, 8, GOLD, .3) + flake(190, 178, 11, RED, .08) + star(92, 70, 5, GOLD, .35)
              + star(178, 98, 3.5, GOLD, .3) + star(70, 200, 4, GOLD, .3) + star(12, 104, 3, RED, .12))


def snow(size, n, rmin, rmax, omin, omax, seed):
    rnd = random.Random(seed)
    return svg(size, size, ''.join(
        f"<circle cx='{rnd.uniform(0, size):.0f}' cy='{rnd.uniform(0, size):.0f}' r='{rnd.uniform(rmin, rmax):.1f}' fill='#fff' fill-opacity='{rnd.uniform(omin, omax):.2f}'/>"
        for _ in range(n)))


NEAR = snow(300, 26, 1.6, 3.4, .6, .95, 7)
FAR = snow(200, 34, .8, 1.8, .35, .7, 11)
# garland: dark-green wire with red, gold and green bulbs; the glow layer pulses under every other bulb
WIRE = "<path d='M0 3Q18 11 36 3Q54 11 72 3' stroke='#25472F' stroke-width='1.4' fill='none'/>"
BULB = lambda x, y, c: f"<rect x='{x - 1.6}' y='{y - 1}' width='3.2' height='3' rx='.6' fill='#25472F'/><ellipse cx='{x}' cy='{y + 5}' rx='3.2' ry='4.4' fill='{c}'/><ellipse cx='{x - 1}' cy='{y + 3.6}' rx='.9' ry='1.4' fill='#fff' fill-opacity='.55'/>"
LIGHTS = svg(72, 18, WIRE + BULB(18, 7, '#D7263D') + BULB(36, 3, '#F4B400') + BULB(54, 7, '#2E9E4F'))
GLOW = svg(144, 18, "<defs><radialGradient id='g'><stop offset='0' stop-color='#fff3b0' stop-opacity='.95'/><stop offset='1' stop-color='#fff3b0' stop-opacity='0'/></radialGradient></defs>"
           "<circle cx='18' cy='12' r='8' fill='url(#g)'/><circle cx='108' cy='8' r='8' fill='url(#g)'/>")
DRIFT = svg(160, 18, "<path d='M0 0H160V7Q146 15 128 8Q112 2 96 9Q80 16 62 8Q46 1 30 9Q14 16 0 8Z' fill='#fff'/>")

CSS = f'''/* Christmas */
body{{background-color:#FFFBF4;background-image:{PATTERN};background-size:220px 220px}}
.header::before,.header::after{{content:"";position:absolute;left:0;right:0;bottom:-18px;height:22px;pointer-events:none}}
.header::after{{background:{LIGHTS} 0 0/88px 22px repeat-x}}
.header::before{{background:{GLOW} 0 0/176px 22px repeat-x;animation:xglow 1.8s ease-in-out infinite alternate}}
.hero::after,.list-hero::before{{content:"";position:absolute;inset:0;z-index:4;pointer-events:none;background-image:{NEAR},{FAR};background-size:300px 300px,200px 200px;animation:xsnow 16s linear infinite}}
.list-hero::before{{z-index:1}}
.footer{{position:relative;background-image:{FAR};background-size:200px 200px;animation:xfall 40s linear infinite}}
.footer::before{{content:"";position:absolute;left:0;right:0;top:-1px;height:18px;background:{DRIFT} 0 0/160px 18px repeat-x;pointer-events:none}}
@keyframes xsnow{{to{{background-position:60px 300px,-40px 200px}}}}
@keyframes xfall{{to{{background-position:0 200px}}}}
@keyframes xglow{{from{{opacity:.15}}to{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.header::before,.hero::after,.list-hero::before,.footer{{animation:none}}}}
'''
CSS_RX = re.compile(r'/\* Christmas \*/\n.*?@media \(prefers-reduced-motion:reduce\)\{[^\n]*\n', re.S)


# ---- Tết ----
MAI, DAO, TRED, TGOLD = '#E9A800', '#E57A9B', '#C4161C', '#F2B705'


def blossom(x, y, r, petal, op, rot=0, centre='#C4161C'):
    """five-petal blossom (mai / đào) with a small red centre and stamen dots"""
    out = ''
    for k in range(5):
        a = math.radians(rot + 72 * k)
        cx, cy = x + r * .52 * math.cos(a), y + r * .52 * math.sin(a)
        out += f"<ellipse cx='{cx:.1f}' cy='{cy:.1f}' rx='{r * .5:.1f}' ry='{r * .36:.1f}' transform='rotate({rot + 72 * k:.0f} {cx:.1f} {cy:.1f})' fill='{petal}' fill-opacity='{op}'/>"
    out += f"<circle cx='{x}' cy='{y}' r='{r * .17:.1f}' fill='{centre}' fill-opacity='{min(1, op * 1.6):.2f}'/>"
    return out


def petal(x, y, r, color, op, rot):
    return f"<ellipse cx='{x}' cy='{y}' rx='{r}' ry='{r * .62:.1f}' transform='rotate({rot} {x} {y})' fill='{color}' fill-opacity='{op}'/>"


TET_PATTERN = svg(260, 260, blossom(46, 52, 13, MAI, .12, 10) + blossom(176, 44, 7, DAO, .14, 30) + blossom(136, 150, 15, MAI, .09, 50)
                  + blossom(36, 200, 8, DAO, .12, 0) + petal(98, 84, 3.2, DAO, .18, 30) + petal(214, 118, 2.8, MAI, .22, -20)
                  + petal(90, 236, 2.8, MAI, .2, 60) + petal(226, 220, 2.6, DAO, .18, 10))


def lantern(x, cord, w=9):
    """red lantern on a cord hanging from y=0: gold caps, darker ribs, gold tassel"""
    top, h = cord, w * 2
    return (f"<line x1='{x}' y1='0' x2='{x}' y2='{top}' stroke='#7A1A10' stroke-width='1'/>"
            f"<rect x='{x - w * .45:.1f}' y='{top}' width='{w * .9:.1f}' height='2.6' rx='.8' fill='{TGOLD}'/>"
            f"<ellipse cx='{x}' cy='{top + 2 + h / 2:.1f}' rx='{w}' ry='{h / 2:.1f}' fill='{TRED}'/>"
            f"<ellipse cx='{x}' cy='{top + 2 + h / 2:.1f}' rx='{w * .45:.1f}' ry='{h / 2:.1f}' fill='none' stroke='#8E0E12' stroke-width='.8'/>"
            f"<line x1='{x}' y1='{top + 2}' x2='{x}' y2='{top + 2 + h}' stroke='#8E0E12' stroke-width='.8'/>"
            f"<ellipse cx='{x - w * .45:.1f}' cy='{top + 2 + h * .35:.1f}' rx='{w * .18:.1f}' ry='{h * .18:.1f}' fill='#fff' fill-opacity='.35'/>"
            f"<rect x='{x - w * .45:.1f}' y='{top + h + .6:.1f}' width='{w * .9:.1f}' height='2.6' rx='.8' fill='{TGOLD}'/>"
            f"<path d='M{x} {top + h + 3.2:.1f}V{top + h + 10:.1f}M{x - 1.6} {top + h + 4:.1f}L{x - 2.2} {top + h + 9.5:.1f}M{x + 1.6} {top + h + 4:.1f}L{x + 2.2} {top + h + 9.5:.1f}' stroke='{TGOLD}' stroke-width='1' stroke-linecap='round'/>")


LANTERNS = svg(260, 44, lantern(60, 3, 8) + lantern(190, 9, 6.5))
LANTERN_GLOW = svg(260, 44, "<defs><radialGradient id='g'><stop offset='0' stop-color='#FFD24A' stop-opacity='.7'/><stop offset='1' stop-color='#FFD24A' stop-opacity='0'/></radialGradient></defs>"
                   "<circle cx='60' cy='14' r='15' fill='url(#g)'/><circle cx='190' cy='18' r='12' fill='url(#g)'/>")


def falling(size, n, seed, big):
    rnd = random.Random(seed)
    body = ''
    for _ in range(n):
        x, y = rnd.uniform(8, size - 8), rnd.uniform(8, size - 8)
        if rnd.random() < (.45 if big else .2):
            body += blossom(round(x), round(y), rnd.uniform(5, 8) if big else rnd.uniform(3, 4.5), rnd.choice([MAI, MAI, DAO]), rnd.uniform(.75, .95), rnd.uniform(0, 72), '#B3121E')
        else:
            body += petal(round(x), round(y), round(rnd.uniform(2.4, 4) if big else rnd.uniform(1.6, 2.6), 1), rnd.choice([MAI, DAO, '#FFD54F']), round(rnd.uniform(.6, .9), 2), round(rnd.uniform(0, 180)))
    return svg(size, size, body)


T_NEAR, T_FAR = falling(320, 14, 3, True), falling(220, 18, 5, False)
CLOUD_EDGE = svg(120, 16, f"<path d='M0 0H120V6Q110 6 106 10Q100 16 92 11Q86 6 80 10Q72 16 64 10Q60 7 60 6Q60 7 56 10Q48 16 40 10Q34 6 28 11Q20 16 14 10Q10 6 0 6Z' fill='{TRED}'/>"
                    f"<path d='M0 6Q10 6 14 10Q20 16 28 11Q34 6 40 10Q48 16 56 10Q60 7 60 6Q60 7 64 10Q72 16 80 10Q86 6 92 11Q100 16 106 10Q110 6 120 6' stroke='{TGOLD}' stroke-width='1.4' fill='none'/>")
FOOT_BLOSSOM = svg(260, 260, blossom(60, 70, 12, MAI, .09, 0) + blossom(190, 180, 9, DAO, .08, 30) + petal(150, 60, 3, MAI, .12, 20) + petal(50, 200, 3, DAO, .1, 70))

TET_CSS = f'''/* Tet */
body{{background-color:#FFFAF0;background-image:{TET_PATTERN};background-size:260px 260px}}
.header::before,.header::after{{content:"";position:absolute;left:0;right:0;bottom:-44px;height:44px;pointer-events:none}}
.header::after{{background:{LANTERNS} 0 0/260px 44px repeat-x;transform-origin:50% 0;animation:tsway 3.2s ease-in-out infinite alternate}}
.header::before{{background:{LANTERN_GLOW} 0 0/260px 44px repeat-x;animation:tglow 2.4s ease-in-out infinite alternate}}
.hero::after,.list-hero::before{{content:"";position:absolute;inset:0;z-index:4;pointer-events:none;background-image:{T_NEAR},{T_FAR};background-size:320px 320px,220px 220px;animation:tfall 22s linear infinite}}
.list-hero::before{{z-index:1}}
.footer{{position:relative;background-image:{FOOT_BLOSSOM};background-size:260px 260px}}
.footer::before{{content:"";position:absolute;left:0;right:0;top:-1px;height:16px;background:{CLOUD_EDGE} 0 0/120px 16px repeat-x;pointer-events:none}}
@keyframes tfall{{to{{background-position:120px 320px,-60px 220px}}}}
@keyframes tsway{{from{{transform:skewX(-1.5deg)}}to{{transform:skewX(1.5deg)}}}}
@keyframes tglow{{from{{opacity:.25}}to{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.header::before,.header::after,.hero::after,.list-hero::before{{animation:none}}}}
'''


def cracker(x, y, tilt):
    """one red firecracker with gold bands and a short fuse, tilted a little off the cord"""
    return (f"<g transform='rotate({tilt} {x} {y + 6})'><rect x='{x - 3.2}' y='{y}' width='6.4' height='12' rx='1.4' fill='{TRED}'/>"
            f"<rect x='{x - 3.2}' y='{y + 1.6}' width='6.4' height='1.4' fill='{TGOLD}'/><rect x='{x - 3.2}' y='{y + 9}' width='6.4' height='1.4' fill='{TGOLD}'/>"
            f"<rect x='{x - 1.6}' y='{y + 1}' width='1' height='10' fill='#fff' fill-opacity='.3'/></g>")


def phao(n=8):
    """dây pháo: red knot on top, firecrackers in pairs along a cord, gold tassel at the bottom"""
    x, h = 14, 12 + n * 10 + 16
    out = f"<line x1='{x}' y1='0' x2='{x}' y2='{h - 14}' stroke='#7A1A10' stroke-width='1.2'/>"
    out += f"<path d='M{x} 6L{x - 7} 2L{x - 7} 10Z M{x} 6L{x + 7} 2L{x + 7} 10Z' fill='{TRED}'/><circle cx='{x}' cy='6' r='2.4' fill='{TGOLD}'/>"
    for k in range(n):
        y = 12 + k * 10
        out += cracker(x - 4, y, -22) + cracker(x + 4, y + 4, 22)
    yb = 12 + n * 10 + 2
    out += f"<circle cx='{x}' cy='{yb}' r='2.6' fill='{TGOLD}'/><path d='M{x - 3} {yb + 2}L{x - 4} {h}M{x} {yb + 2}V{h}M{x + 3} {yb + 2}L{x + 4} {h}' stroke='{TGOLD}' stroke-width='1.2' stroke-linecap='round'/>"
    return svg(28, h, out), h


PHAO, PHAO_H = phao()
GARLAND = svg(120, 18, "<path d='M0 4Q30 12 60 4Q90 12 120 4' stroke='#6B3E1E' stroke-width='1.2' fill='none'/>"
              + blossom(16, 7, 6, MAI, 1, 10, '#B3121E') + blossom(46, 9, 5, DAO, 1, 40, '#B3121E') + blossom(76, 7, 6, MAI, 1, 25, '#B3121E')
              + blossom(104, 8, 5, DAO, 1, 0, '#B3121E') + petal(31, 12, 2, '#4E8A3A', .9, 30) + petal(90, 12, 2, '#4E8A3A', .9, -30))

TET_SIMPLE_CSS = f'''/* Tet */
.header::before,.header::after{{content:"";position:absolute;left:0;right:0;pointer-events:none}}
.header::after{{bottom:-16px;height:18px;background:{GARLAND} 0 0/120px 18px repeat-x}}
.header::before{{top:100%;height:{PHAO_H * 1.3:.0f}px;background:{PHAO} left 2px top 0/{28 * 1.3:.0f}px {PHAO_H * 1.3:.0f}px no-repeat,{PHAO} right 2px top 0/{28 * 1.3:.0f}px {PHAO_H * 1.3:.0f}px no-repeat;transform-origin:50% 0;animation:tswing 2.8s ease-in-out infinite alternate}}
@media (max-width:767px){{.header::before{{height:{PHAO_H * .8:.0f}px;background-size:{28 * .8:.0f}px {PHAO_H * .8:.0f}px;background-position:left 0 top 0,right 0 top 0}}}}
.footer{{border-top:4px solid {TRED};box-shadow:inset 0 2px 0 {TGOLD}}}
@keyframes tswing{{from{{transform:skewX(-2deg)}}to{{transform:skewX(2deg)}}}}
@media (prefers-reduced-motion:reduce){{.header::before{{animation:none}}}}
'''
TET_RX = re.compile(r'/\* Tet \*/\n.*?@media \(prefers-reduced-motion:reduce\)\{[^\n]*\n', re.S)

n = 0
for f in sorted(glob.glob(os.path.join(ROOT, '*.html')) + glob.glob(os.path.join(ROOT, 'tools', 'hidden-pages', '*.html'))):   # hidden pages too, so they match when restored
    s = open(f, encoding='utf-8').read()
    if 'class="header"' not in s:
        continue
    t = TET_RX.sub('', CSS_RX.sub('', s))
    if ON or TET:
        t = t.replace('</style>', ((TET_SIMPLE_CSS if SIMPLE else TET_CSS) if TET else CSS) + '</style>', 1)
    if t != s:
        open(f, 'w', encoding='utf-8').write(t)
        n += 1
print(f'giao diện theo mùa: {("Tết đơn giản" if SIMPLE else "Tết") if TET else "Giáng sinh" if ON else "tắt"} — cập nhật {n} trang')
