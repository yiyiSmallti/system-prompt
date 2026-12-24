"""手绘感贴图：全部用代码画，随机种子固定。大色块 + 画出来的高光线和暗线，不用照片、噪点、脏污。"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from kit import Tile, Cell, Band, Pic

FD = '/usr/share/fonts/opentype/noto/'
_F = {}


def font(px, kind='sans'):
    k = (px, kind)
    if k not in _F: _F[k] = ImageFont.truetype(FD+{'sans': 'NotoSansCJK-Bold.ttc', 'thin': 'NotoSansCJK-Regular.ttc', 'serif': 'NotoSerifCJK-Bold.ttc'}[kind], px, index=2)
    return _F[k]


def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def rgb(h): return np.array(hexc(h), float)/255
def mix(a, b, t): return tuple(int(round(x+(y-x)*t)) for x, y in zip(a, b))
def shade(c, k): c = hexc(c) if isinstance(c, str) else c; return tuple(int(max(0, min(255, round(v*k)))) for v in c)
def smooth(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)


def vnoise(h, w, cy, cx, rng):
    """四方连续的平滑噪声，0..1。"""
    g = rng.random((cy, cx)); y = np.arange(h)*cy/h; x = np.arange(w)*cx/w
    y0 = y.astype(int); x0 = x.astype(int); fy = y-y0; fx = x-x0; fy = fy*fy*(3-2*fy); fx = fx*fx*(3-2*fx); y1 = (y0+1) % cy; x1 = (x0+1) % cx
    a = g[y0][:, x0]*(1-fx)+g[y0][:, x1]*fx; b = g[y1][:, x0]*(1-fx)+g[y1][:, x1]*fx
    return a*(1-fy[:, None])+b*fy[:, None]


def patches(h, w, cy, cx, rng, levels=4, soft=.12):
    """像水粉笔触：把噪声分成几层平涂，边缘略软。"""
    n = vnoise(h, w, cy, cx, rng)*.65+vnoise(h, w, cy*2, cx*2, rng)*.35; lo, hi = np.percentile(n, 2), np.percentile(n, 98); n = np.clip((n-lo)/(hi-lo), 0, .9999)*levels
    f = np.floor(n); r = n-f; return np.clip((f+smooth(r, .5-soft, .5+soft)-.5)/(levels-1), 0, 1)


def blocks(h, w, rows, rng, wmin, wmax, gap_col, cols, weights, joint=2.6, hi=.045, lo=.075, jitter=.02, stagger=True, tone=.028, round_=5):
    """错缝砌块：每块挑一个颜色，上、左缘一道亮线，下、右缘一道暗线，块内两三片笔触。"""
    img = np.zeros((h, w, 3)); cols = np.array([rgb(c) for c in cols]); gap = rgb(gap_col); prev = []
    pt = patches(h, w, 9, 9, rng, 4)-.5; pt2 = patches(h, w, 26, 14, rng, 3)-.5
    ys = np.round(np.linspace(0, h, rows+1)).astype(int)
    for i in range(rows):
        y0, y1 = ys[i], ys[i+1]
        for _ in range(60):
            e = [0.0]
            while e[-1] < w-wmin: e.append(e[-1]+rng.uniform(wmin, wmax))
            e = np.array(e[:-1] if len(e) > 2 else e); off = rng.uniform(0, w); e = np.sort((e*w/(e[-1]+(wmin+wmax)/2) if e[-1] > 0 else e)+off) % w; e = np.sort(e)
            if not stagger or not len(prev) or np.min(np.abs((e[:, None]-prev[None]+w/2) % w-w/2)) > wmin*.16: break
        prev = e; x = np.arange(w)+.5; k = np.searchsorted(e, x) % len(e); left = e[k-1]; right = e[k]
        dl = (x-left) % w; dr = (right-x) % w; Y = np.arange(y1-y0)+.5; H = y1-y0
        dt, db = Y[:, None], (H-Y)[:, None]; dx = np.minimum(dl, dr)[None]; dy = np.minimum(dt, db)
        # 圆角：到边的距离在角上变圆
        rr = round_+joint; cx_ = np.clip(rr-dx, 0, None); cy_ = np.clip(rr-dy, 0, None); d = rr-np.sqrt(cx_**2+cy_**2); d = np.where((dx < rr) & (dy < rr), d, np.minimum(dx, dy))
        c = cols[rng.choice(len(cols), len(e), p=np.array(weights)/sum(weights))]*(1+rng.uniform(-jitter, jitter, (len(e), 1)))
        c = np.repeat(c[k][None], H, 0)*(1+(pt[y0:y1]*tone*2+pt2[y0:y1]*tone)[..., None])
        c = c+hi*np.maximum(smooth(joint+5.5-dt, 0, 3)*(dt > joint-.5), .75*smooth(joint+4.5-dl[None], 0, 3))[..., None]
        c = c*(1-lo*np.maximum(smooth(joint+6-db, 0, 3.5), .6*smooth(joint+4-dr[None], 0, 3))[..., None])
        m = smooth(d, joint*.55, joint*1.15)[..., None]; img[y0:y1] = gap*(1-m)+c*m
    return np.clip(img, 0, 1)


def to_img(a): return Image.fromarray((np.clip(a, 0, 1)*255+.5).astype(np.uint8))


# ---------------------------------------------------------------- 图集：架式装箱，画完拿 UV
class Atlas:
    def __init__(s, w, h, pad=6, bg=(200, 200, 200, 0), mode='RGB'):
        s.w, s.h, s.pad, s.items, s.rect = w, h, pad, [], {}; s.im = Image.new('RGBA', (w, h), bg); s.mode = mode; s.y0 = 0

    def strip(s, name, im):
        """整幅宽的横条，u 方向能重复；上下各垫几行。"""
        im = im.convert('RGBA').resize((s.w, im.height)) if im.width != s.w else im.convert('RGBA'); p = s.pad
        s.im.paste(im.crop((0, 0, s.w, 1)).resize((s.w, p)), (0, s.y0)); s.im.paste(im, (0, s.y0+p)); s.im.paste(im.crop((0, im.height-1, s.w, im.height)).resize((s.w, p)), (0, s.y0+p+im.height))
        a = s.y0+p; s.rect[name] = (0, 1-(a+im.height)/s.h, 1, 1-a/s.h); s.y0 += im.height+2*p

    def add(s, name, im, wrap=False): s.items.append((name, im.convert('RGBA'), wrap))

    def pack(s):
        """装不下就把画整体缩小 2% 再试。"""
        items = s.items; base = s.im.copy()
        for i in range(20):
            s.im = base.copy(); k = 1-.02*i; s.items = [(n, im if w or k == 1 else im.resize((round(im.width*k), round(im.height*k)), Image.LANCZOS), w) for n, im, w in items]
            if s._pack(): s.scale = k; return s
        raise RuntimeError('图集放不下')

    def _pack(s):
        """MaxRects：先放大的，挑短边最贴合的空位。"""
        free = [(0, s.y0, s.w, s.h-s.y0)]; p = s.pad; s.used = 0
        for name, im, wrap in sorted(s.items, key=lambda t: (-max(t[1].height, t[1].width), -t[1].height*t[1].width, t[0])):
            w, h = im.width+2*p, im.height+2*p; best = None
            for fx, fy, fw, fh in free:
                if fw >= w and fh >= h:
                    k = (min(fw-w, fh-h), max(fw-w, fh-h), fy, fx)
                    if best is None or k < best[0]: best = (k, fx, fy)
            if best is None: return False
            _, x, y = best; new = []
            for fx, fy, fw, fh in free:
                if x >= fx+fw or x+w <= fx or y >= fy+fh or y+h <= fy: new.append((fx, fy, fw, fh)); continue
                if x > fx: new.append((fx, fy, x-fx, fh))
                if x+w < fx+fw: new.append((x+w, fy, fx+fw-x-w, fh))
                if y > fy: new.append((fx, fy, fw, y-fy))
                if y+h < fy+fh: new.append((fx, y+h, fw, fy+fh-y-h))
            free = [r for i, r in enumerate(new) if not any(j != i and q[0] <= r[0] and q[1] <= r[1] and q[0]+q[2] >= r[0]+r[2] and q[1]+q[3] >= r[1]+r[3] and (q != r or j < i) for j, q in enumerate(new))]
            t = Image.fromarray(np.pad(np.asarray(im), ((p, p), (p, p), (0, 0)), mode='wrap' if wrap else 'edge')); s.im.paste(t, (x, y))
            s.rect[name] = ((x+p)/s.w, 1-(y+p+im.height)/s.h, (x+p+im.width)/s.w, 1-(y+p)/s.h); s.used += w*h/(s.w*s.h)
        s.used += s.y0/s.h
        return True


# ---------------------------------------------------------------- 满铺贴图
def tex_stone(rng):
    return blocks(1024, 1024, 10, rng, 150, 290, '#B9AEB2', ['#FFFBF3', '#F6F0E6', '#FBF2E8', '#EFECEB', '#F7EBDB'], [5, 4, 3, 2, 2], tone=.022, lo=.06)


def tex_slate(rng):
    h = w = 1024; rows = 16; a = np.zeros((h, w, 3)); rh = h//rows
    cols = [rgb(c) for c in ('#F2F5FC', '#E3E9F6', '#FBFBFF', '#D8E0F2', '#ECE8F8', '#E2EEF4')]; pt = patches(h, w, 20, 24, rng, 3)-.5
    for i in range(rows):
        n = 13; e = np.sort((np.arange(n)*w/n+rng.uniform(-9, 9, n)+(i % 2)*w/n/2+rng.uniform(-6, 6)) % w); x = np.arange(w)+.5; k = np.searchsorted(e, x) % n
        dl = (x-e[k-1]) % w; dr = (e[k]-x) % w; c = np.array([cols[j] for j in rng.choice(6, n, p=[.3, .24, .16, .12, .1, .08])])*(1+rng.uniform(-.045, .035, (n, 1)))
        drop = rng.uniform(-2.5, 2.5, n)[k]; Y = np.arange(rh)+.5; db = rh-Y[:, None]+drop[None]
        t = np.repeat(c[k][None], rh, 0)*(1+(Y[:, None, None]/rh-.5)*.07)
        t = t*(1-.20*smooth(18-Y[:, None], 0, 18)[..., None])                     # 上一层瓦压下来的影子
        t = t+.07*(smooth(11-db, 0, 3)*smooth(db, 4, 6))[..., None]
        t = t*(1-.42*smooth(5.5-db, 0, 2.5)[..., None])
        t = t*(1-.30*smooth(2.6-np.minimum(dl, dr), 0, 1.6)[None, :, None])
        a[i*rh:(i+1)*rh] = t
    return np.clip(a*(1+pt[..., None]*.05), 0, 1)


def tex_wall(rng):
    """教学楼外墙：白色涂装混凝土，横竖分缝，四个对拉孔，很淡的雨痕。"""
    h = w = 1024; a = np.ones((h, w, 3))*rgb('#FDFBF6'); pt = patches(h, w, 6, 5, rng, 4)-.5; a *= 1+pt[..., None]*.022
    st = vnoise(h, w, 3, 40, rng); a *= 1-.03*smooth(st, .62, .9)[..., None]
    x = np.arange(w)+.5; y = np.arange(h)+.5
    for step, axis in ((256, 0), (512, 1)):
        d = np.abs((( y if axis == 0 else x)+step/2) % step-step/2); m = smooth(3.0-d, 0, 1.8); q = (( y if axis == 0 else x) % step); hl = smooth(7-q, 0, 3)*(q > 2.5)
        m = m[:, None] if axis == 0 else m[None]; hl = hl[:, None] if axis == 0 else hl[None]
        a = a*(1-.17*m[..., None])+.02*hl[..., None]
    Y, X = np.meshgrid(y, x, indexing='ij')
    for cy in (64, 192):
        for cx in (96, 416):
            d = np.hypot((X-cx+256) % 512-256, (Y-cy+128) % 256-128); a = a*(1-.16*smooth(8.5-d, 0, 2)[..., None])+.03*(smooth(11-d, 0, 1.5)*smooth(d, 8, 9))[..., None]
    return np.clip(a, 0, 1)


def tex_pave(rng):
    return blocks(1024, 1024, 8, rng, 120, 250, '#B4A6A6', ['#FBF6EE', '#F3EBE2', '#F6EAE4', '#EDE9E8', '#F9F1E3'], [5, 4, 3, 2, 3], joint=2.2, hi=.03, lo=.05, tone=.02, jitter=.016, round_=4)


def tex_grass(rng):
    """修剪过的草坪：两三层平涂，稀疏的几撮草叶，不撒点。"""
    h = w = 1024; n = patches(h, w, 6, 6, rng, 4, .07); m = patches(h, w, 17, 15, rng, 3, .08); base = rgb('#EAF6D2')*(1-n[..., None])+rgb('#D3ECBA')*n[..., None]; base = base*(1+(m[..., None]-.5)*.035); t = (np.arange(w)+.5)/w; band = smooth(np.abs(t-.5), .243, .257)-.5; base = base*(1+band[None, :, None]*np.array([.075, .035, .085]))        # 割草机留下的深浅条，两米一道
    im = to_img(base).resize((w*2, h*2)); d = ImageDraw.Draw(im); cols = ['#F5FBDE', '#C6E5AC', '#BBDFA2', '#F1F9D8']
    for _ in range(300):
        x, y = rng.uniform(0, w*2), rng.uniform(0, h*2); c = hexc(cols[rng.integers(4)]); l = rng.uniform(26, 50); k0 = int(rng.integers(3, 6)); lean = rng.uniform(-8, 8)
        for k in range(k0):
            ox = (k-(k0-1)/2)*11; dx = ox*.7+lean; ll = l*(1-.12*abs(k-(k0-1)/2))
            for sx in (-2*w, 0, 2*w):
                for sy in (-2*h, 0, 2*h):
                    if -90 < x+sx < 2*w+90 and -90 < y+sy < 2*h+90: d.polygon([(x+sx+ox-4.5, y+sy), (x+sx+ox+4.5, y+sy), (x+sx+ox+dx, y+sy-ll)], fill=c)
    return np.asarray(im.resize((w, h), Image.LANCZOS), float)/255


def tex_deck(rng):
    """天台和后院的混凝土地面：4 米见方的分缝、水渍一样的浅色块。"""
    h = w = 1024; n = patches(h, w, 5, 5, rng, 4, .2)-.5; m = patches(h, w, 11, 8, rng, 3, .1)-.5; a = np.ones((h, w, 3))*rgb('#F4F0EC')*(1+n[..., None]*.05+m[..., None]*.025)
    x = np.arange(w)+.5
    for i, step in enumerate((512,)):
        d = np.abs((x+step/2) % step-step/2); m1 = smooth(3.4-d, 0, 1.6); hl = smooth(8-(x % step), 0, 3)*((x % step) > 3)
        a = a*(1-.27*np.maximum(m1[:, None], m1[None])[..., None])+.025*np.maximum(hl[:, None], hl[None])[..., None]
    return np.clip(a, 0, 1)


def tex_water(rng):
    h = w = 512; a = vnoise(h, w, 6, 5, rng); b = vnoise(h, w, 9, 11, rng); v = np.abs(np.sin((a*2.2+b*1.1)*math.pi*1.6)); line = smooth(v, .0, .22)
    n = patches(h, w, 5, 4, rng, 3); c = rgb('#BFE9F2')*(1-n[..., None])+rgb('#9FD8EA')*n[..., None]; return np.clip(c+(1-line[..., None])*np.array([.22, .16, .12]), 0, 1)


def tex_glass(rng):
    h = w = 256; Y, X = np.mgrid[0:h, 0:w]; t = (X+Y) % 256; s = smooth(t, 60, 66)*smooth(118-t, 0, 6)+.6*smooth(t, 134, 138)*smooth(152-t, 0, 4); return np.clip(rgb('#DDF1FA')+s[..., None]*.14, 0, 1)


# ---------------------------------------------------------------- 石雕线脚图集（横条都能重复）
def strip_plain(w, h, rng, a='#FFFDF8', b='#F3ECE2'):
    t = patches(h, w, 3, 14, rng, 4); return rgb(a)*(1-t[..., None])+rgb(b)*t[..., None]


def tex_trim(rng):
    W = 1024; at = Atlas(W, 1024, pad=8)
    ss = 2; ink = hexc('#B3A3A6'); deep = hexc('#9C8C96'); lite = (255, 255, 252)
    at.strip('plain', to_img(strip_plain(W, 150, rng)))
    at.strip('blocks', to_img(blocks(110, W, 1, rng, 110, 170, '#B9AEB2', ['#FFFDF6', '#F7F1E8', '#FCF4EA', '#F1EDEB'], [4, 3, 3, 1], tone=.02, lo=.05)))
    at.strip('plinth', to_img(blocks(180, W, 2, rng, 150, 260, '#A79AA2', ['#EAE3DD', '#E2DAD4', '#EDE4DA', '#DDD8D8'], [4, 3, 3, 2], tone=.03, lo=.08)))

    def carve(h, period, fn):
        im = to_img(strip_plain(W*ss, h*ss, rng)); d = ImageDraw.Draw(im); n = W//period
        for i in range(n): fn(d, i*period*ss, period*ss, h*ss)
        d.rectangle((0, 0, W*ss, 5), fill=lite); d.rectangle((0, h*ss-7, W*ss, h*ss), fill=ink); return im.resize((W, h), Image.LANCZOS)

    def quatre(d, x, p, h):
        c = x+p/2; m = h/2; r = min(p, h)*.44; d.rectangle((x+2, 4, x+p-2, h-6), outline=ink, width=4)
        from kit import foil
        for off, col in ((5, lite), (0, deep)): d.polygon([(a, b+off) for a, b in foil(c, m, r)], fill=col)
        d.polygon(foil(c, m+4, r*.80), fill=hexc('#C3B2B4')); d.ellipse((c-r*.17, m-r*.17, c+r*.17, m+r*.17), fill=hexc('#EFE6DE'))
    at.strip('quatre', carve(128, 128, quatre))

    def arcade(d, x, p, h):
        from kit import lancet
        L = [(a, h-b) for a, b in lancet(x+p/2, p*.33, h*.10, h*.50, h*.36, 8)]; d.polygon([(a, b+7) for a, b in L], fill=lite); d.polygon(L, fill=hexc('#BBAAB0')); d.polygon([(x+p/2+(a-x-p/2)*.8, h*.55+(b-h*.55)*.88) for a, b in L], fill=hexc('#CDBEC0'))
        d.rectangle((x-p*.08, h*.10, x+p*.08, h*.9), fill=hexc('#FBF6EE')); d.line((x+p*.09, h*.1, x+p*.09, h*.9), fill=ink, width=4)
    at.strip('arcade', carve(168, 64, arcade))

    def leaf(d, x, p, h):
        c = x+p/2; d.polygon([(c, h*.12), (c+p*.42, h*.55), (c+p*.2, h*.9), (c-p*.2, h*.9), (c-p*.42, h*.55)], fill=hexc('#D4C6C3')); d.polygon([(c, h*.2), (c+p*.26, h*.55), (c, h*.84), (c-p*.26, h*.55)], fill=hexc('#FFFBF4')); d.line((c, h*.24, c, h*.86), fill=ink, width=4)
    at.strip('leaf', carve(64, 64, leaf))

    def louver(d, x, p, h):
        for k in range(4): d.rectangle((x, h*(k+.12)/4, x+p, h*(k+.55)/4), fill=hexc('#8E8296')); d.rectangle((x, h*(k+.55)/4, x+p, h*(k+.63)/4), fill=ink)
    at.strip('louver', carve(96, 128, louver)); s = at.pack(); bg = Image.new('RGBA', at.im.size, (*hexc('#F7F1E8'), 255)); bg.alpha_composite(at.im); s.im = bg.convert('RGB'); return s


# ---------------------------------------------------------------- 校徽、花、鲸
def petal_pts(cx, cy, r, a, w=.62, notch=.13, n=7):
    pts = []
    for i in range(n+1): t = i/n; wv = math.sin(math.pi*min(t*1.02, 1)**.72)*w*.5; pts.append((t, wv))
    L = [(t*r, v*r) for t, v in pts[:-1]]+[(r*.93, r*w*.17), (r*(1-notch), 0), (r*.93, -r*w*.17)]+[(t*r, -v*r) for t, v in pts[:-1][::-1]]
    c, s = math.cos(a), math.sin(a); return [(cx+x*c-y*s, cy+x*s+y*c) for x, y in L]


def emblem(px, fg='#D9A94A', bg=None, ink='#2F3F66'):
    """校徽：五瓣樱里一个「潜」字，下面两道水纹。"""
    s = px*3; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s/2; fg = hexc(fg)
    if bg: d.ellipse((s*.02, s*.02, s*.98, s*.98), fill=hexc(bg)); d.ellipse((s*.05, s*.05, s*.95, s*.95), outline=fg, width=int(s*.018))
    for i in range(5): d.polygon(petal_pts(c, c, s*.44, -math.pi/2+i*math.tau/5, .78, .16, 10), fill=fg)
    d.ellipse((c-s*.215, c-s*.215, c+s*.215, c+s*.215), fill=hexc(ink)); d.ellipse((c-s*.195, c-s*.195, c+s*.195, c+s*.195), outline=fg, width=int(s*.012))
    f = font(int(s*.25), 'serif'); d.text((c, c-s*.03), '潜', font=f, fill=fg, anchor='mm')
    for k in (0, 1): d.line([(c-s*.12+s*.24*t, c+s*(.125+.035*k)+math.sin(t*math.tau*1.5)*s*.011) for t in np.linspace(0, 1, 30)], fill=fg, width=int(s*.014))
    return im.resize((px, px), Image.LANCZOS)


def whale_pts(x, y, s, flip=False):
    """圆胖的鲸：身体一条贝塞尔，尾巴两片。返回几个多边形。"""
    def bz(p, n=14):
        o = []
        for i in range(0, len(p)-1, 3):
            a, b, c, d = (np.array(q, float) for q in p[i:i+4])
            for t in np.linspace(0, 1, n, endpoint=False): o.append((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d)
        return o
    body = bz([(-1.0, .02), (-1.02, -.42), (-.5, -.56), (0, -.5), (.45, -.45), (.7, -.22), (1.02, -.34), (.98, -.14), (.75, .02), (.45, .22), (.05, .5), (-.95, .46), (-1.0, .02)])
    belly = bz([(-.98, .08), (-.6, .14), (-.2, .24), (.25, .3), (-.1, .46), (-.86, .47), (-.98, .08)])
    tail = bz([(.98, -.2), (1.02, -.44), (1.2, -.62), (1.46, -.6), (1.36, -.42), (1.3, -.3), (1.16, -.24), (1.34, -.2), (1.46, -.1), (1.5, .08), (1.28, .08), (1.06, -.02), (.98, -.2)])
    fin = bz([(-.35, .28), (-.3, .5), (-.1, .72), (.16, .74), (.12, .54), (0, .36), (-.12, .26), (-.2, .22), (-.3, .24), (-.35, .28)])
    k = -1 if flip else 1; return [[(x+p[0]*s*k, y+p[1]*s) for p in q] for q in (body, belly, tail, fin)]


def draw_whale(d, x, y, s, flip=False, body='#4F7FC4', belly='#E9F4FC', dark='#355E9E'):
    b, l, t, f = whale_pts(x, y, s, flip); k = -1 if flip else 1
    d.polygon(t, fill=hexc(dark)); d.polygon(b, fill=hexc(body)); d.polygon(l, fill=hexc(belly)); d.polygon(f, fill=hexc(dark))
    d.ellipse((x-.62*s*k-s*.055, y-.10*s-s*.055, x-.62*s*k+s*.055, y-.10*s+s*.055), fill=(30, 40, 80)); d.ellipse((x-.64*s*k-s*.02, y-.125*s-s*.02, x-.64*s*k+s*.02, y-.125*s+s*.02), fill=(255, 255, 255))
    d.ellipse((x-.5*s*k-s*.06, y+.0*s, x-.5*s*k+s*.06, y+.07*s), fill=(246, 178, 196))


# ---------------------------------------------------------------- 色板和印刷品图集
PAL = dict(
    iron='#333A4C', iron_l='#4A5368', gold='#E0B257', gold_d='#B4863A', bronze='#6F5644', oak='#9A6844', oak_d='#74492F', white='#FBFAF6', cream='#F6EDDC',
    alu='#CBD6E0', alu_d='#93A4B6', conc='#DAD6D0', conc_d='#BDB8B6', steel='#A3AFBC', steel_d='#7C8A9C', green='#2F8F66', green_d='#226E50', sky='#9CC8EE', sky_d='#6FA3D6',
    navy='#33456F', pink='#F6C6D6', pink_d='#E79AB4', red='#D9534F', yellow='#F4C95A', orange='#F0935A', term='#3FBF7F', rubber='#444854', wood='#D9B184', wood_d='#B98A5C',
    soil='#8A6A54', terra='#D0805E', brick='#C07A62', leaf='#79B863', leaf_d='#559A52', leaf_l='#9BD072', lily='#86C274', dark='#39425C', dim='#55607E', warm='#F6E2B6',
    curtain='#FBF5E8', bark='#7B5B53', bark_d='#5D4346', bluewall='#D9E4EE', bluewall_d='#B9CADB', roofgray='#7F93AE', roofnavy='#4E6290', sand='#EADFC8', gravel='#D8CFC4', tile_g='#C9D2D4',
    redroof='#C56C58', black='#2A2E3A', paper='#FFFDF7', cushion='#5B8FD6', crate='#C89A62', rust='#A8674E', lime='#CFE3A6', plum='#8E7FC8', stone='#F1EAE0', stone_d='#D8CFC8', slate='#5B6E98', mint='#BFE6D2', lav='#CFC8EC', peach='#F9D9C2')


def poster(w, h, bg, title, sub, art, fg='#33456F', foot=''):
    s = 2; im = Image.new('RGB', (w*s, h*s), hexc(bg)); d = ImageDraw.Draw(im); W, H = w*s, h*s
    art(d, W, H); f = font(int(W*.2) if len(title) <= 4 else int(W*.86/len(title)))
    d.text((W/2, H*.13), title, font=f, fill=hexc(fg), anchor='mm'); d.text((W/2, H*.83), sub, font=font(int(W*.8/max(len(sub), 6))), fill=hexc(fg), anchor='mm')
    if foot: d.text((W/2, H*.93), foot, font=font(int(W*.07), 'thin'), fill=hexc(fg), anchor='mm')
    d.rectangle((3, 3, W-4, H-4), outline=(255, 255, 255), width=5); return im.resize((w, h), Image.LANCZOS)


def _a_music(d, W, H):
    d.ellipse((W*.2, H*.5, W*.42, H*.64), fill=hexc('#E0608A')); d.ellipse((W*.58, H*.44, W*.8, H*.58), fill=hexc('#E0608A')); d.rectangle((W*.38, H*.27, W*.42, H*.57), fill=hexc('#E0608A')); d.rectangle((W*.76, H*.22, W*.8, H*.51), fill=hexc('#E0608A')); d.polygon([(W*.38, H*.27), (W*.8, H*.22), (W*.8, H*.3), (W*.38, H*.35)], fill=hexc('#E0608A'))
def _a_pc(d, W, H):
    d.rounded_rectangle((W*.16, H*.26, W*.84, H*.62), W*.04, fill=hexc('#2B3A4F')); d.rectangle((W*.44, H*.62, W*.56, H*.68), fill=hexc('#7F93AE')); d.rectangle((W*.3, H*.68, W*.7, H*.71), fill=hexc('#7F93AE')); d.text((W*.5, H*.44), '>_', font=font(int(W*.24)), fill=hexc('#3FBF7F'), anchor='mm')
def _a_star(d, W, H):
    d.rectangle((0, H*.22, W, H*.74), fill=hexc('#2F4380')); d.ellipse((W*.56, H*.28, W*.8, H*.45), fill=hexc('#FBE7A8')); d.ellipse((W*.5, H*.27, W*.74, H*.44), fill=hexc('#2F4380'))
    for x, y, r in ((.2, .32, .02), (.32, .5, .014), (.14, .6, .012), (.44, .36, .012), (.7, .58, .016), (.86, .5, .01), (.5, .66, .012)): d.ellipse((W*(x-r), H*y-W*r, W*(x+r), H*y+W*r), fill=(255, 255, 255))
    d.polygon([(W*.24, H*.74), (W*.36, H*.6), (W*.42, H*.63), (W*.34, H*.74)], fill=hexc('#9CC8EE'))
def _a_paint(d, W, H):
    d.ellipse((W*.16, H*.28, W*.84, H*.7), fill=hexc('#EBC79A'))
    for x, y, c in ((.32, .42, '#E0608A'), (.5, .37, '#F2C14E'), (.67, .43, '#6FA3D6'), (.7, .55, '#3FBF7F'), (.32, .56, '#8E7FC8')): d.ellipse((W*(x-.07), H*y-W*.07, W*(x+.07), H*y+W*.07), fill=hexc(c))
def _a_leaf(d, W, H):
    d.polygon([(W*.36, H*.7), (W*.64, H*.7), (W*.7, H*.54), (W*.3, H*.54)], fill=hexc('#D0805E'))
    for a in (-1, 0, 1): d.polygon([(W*.5, H*.54), (W*(.5+a*.24-.08), H*.38), (W*(.5+a*.3), H*.27), (W*(.5+a*.24+.08), H*.4)], fill=hexc('#559A52'))
def _a_book(d, W, H):
    d.polygon([(W*.14, H*.36), (W*.5, H*.42), (W*.5, H*.68), (W*.14, H*.62)], fill=hexc('#C4622D')); d.polygon([(W*.86, H*.36), (W*.5, H*.42), (W*.5, H*.68), (W*.86, H*.62)], fill=hexc('#E08A50'))
    for k in range(3): d.line((W*.2, H*(.43+.055*k), W*.45, H*(.47+.055*k)), fill=(255, 240, 225), width=5); d.line((W*.8, H*(.43+.055*k), W*.55, H*(.47+.055*k)), fill=(255, 240, 225), width=5)
def _a_ball(d, W, H):
    d.ellipse((W*.22, H*.29, W*.78, H*.29+W*.56), fill=hexc('#EE8C48')); r = (W*.22, H*.29, W*.78, H*.29+W*.56); d.arc(r, 0, 360, fill=hexc('#7A4028'), width=6); cy = H*.29+W*.28; d.line((W*.22, cy, W*.78, cy), fill=hexc('#7A4028'), width=6); d.line((W*.5, H*.29, W*.5, H*.29+W*.56), fill=hexc('#7A4028'), width=6)
def _a_cam(d, W, H):
    d.rounded_rectangle((W*.14, H*.36, W*.86, H*.66), W*.05, fill=hexc('#444854')); d.rectangle((W*.36, H*.31, W*.6, H*.37), fill=hexc('#444854')); d.ellipse((W*.33, H*.39, W*.67, H*.39+W*.34), fill=hexc('#CBD6E0')); d.ellipse((W*.39, H*.39+W*.06, W*.61, H*.39+W*.28), fill=hexc('#6FA3D6'))
def _a_whale(d, W, H): draw_whale(d, W*.46, H*.48, W*.26)
def _a_link(d, W, H):
    for x, c in ((.36, '#6FA3D6'), (.64, '#3FBF7F')): d.ellipse((W*(x-.2), H*.33, W*(x+.2), H*.33+W*.4), outline=hexc(c), width=int(W*.05))
def _a_sak(d, W, H):
    for x, y, r in ((.5, .46, .26), (.2, .66, .1), (.82, .32, .1)):
        for i in range(5): d.polygon(petal_pts(W*x, H*y, W*r, -math.pi/2+i*math.tau/5, .8), fill=hexc('#F29DB8'))
        d.ellipse((W*(x-r*.18), H*y-W*r*.18, W*(x+r*.18), H*y+W*r*.18), fill=hexc('#FBE7A8'))


def cloth(im, amp=.05, folds=5, seed=0):
    """给布上几道柔和的竖褶。"""
    a = np.asarray(im.convert('RGB'), float)/255; h, w = a.shape[:2]; x = np.linspace(0, 1, w); r = np.random.default_rng(seed); s = sum(np.sin(x*math.tau*folds*k+r.uniform(0, 6))/k for k in (1, 2.3)); y = np.linspace(0, 1, h)[:, None]
    return to_img(a*(1+amp*s[None]*(.35+.65*y))[..., None])


def banner():
    """校门横幅，字和校门背景图上的一样。"""
    s = 2; W, H = 1360, 190; im = Image.new('RGB', (W*s, H*s), hexc('#FFFBF5')); d = ImageDraw.Draw(im); navy, red = hexc('#26407F'), hexc('#D23B4C')
    d.rectangle((0, 0, W*s, 9*s), fill=hexc('#F3D9C0')); d.rectangle((0, (H-9)*s, W*s, H*s), fill=hexc('#F3D9C0'))
    d.text((W*s/2, 41*s), '共生计划 · 第一期', font=font(42*s), fill=red, anchor='mm'); d.text((W*s/2, 117*s), '欢迎 AI 特别班入学', font=font(92*s), fill=navy, anchor='mm', stroke_width=3, stroke_fill=navy)
    for x in (118, W-118-16): d.rectangle((x*s, 31*s, (x+16)*s, 159*s), fill=red)
    return cloth(im.resize((W, H), Image.LANCZOS), .022, 6, 3)


def mural():
    """东山墙的墙绘「共生」：鲸、白龙、菊花、樱花瓣，美术部画的。"""
    s = 2; W, H = 1040, 335; w, h = W*s, H*s; Y = np.linspace(0, 1, h)[:, None, None]; a = rgb('#BFE3F7')*(1-Y)+rgb('#FFE6EC')*Y; im = to_img(np.repeat(a, w, 1)); d = ImageDraw.Draw(im); rng = np.random.default_rng(5)
    d.ellipse((w*.43, h*.1, w*.43+h*.5, h*.6), fill=hexc('#FFF6D8'))
    for x, y, r in ((.08, .2, .09), (.13, .16, .12), (.18, .21, .08), (.62, .13, .07), (.66, .1, .1), (.71, .14, .07), (.9, .3, .08), (.94, .27, .1)): d.ellipse((w*x-h*r, h*y-h*r*.62, w*x+h*r, h*y+h*r*.62), fill=(255, 255, 255))
    t = np.linspace(0, 1, 60)                                                    # 白龙：一条越来越细的飘带
    cx = w*(.94-.34*t); cy = h*(.44+.17*np.sin(t*math.tau*1.35+.4)-.1*t); rr = h*(.075*(1-t)**.7+.012)
    for k, col in ((1.18, '#A9A2D8'), (1.0, '#FBFAFF')):
        for x, y, r in zip(cx, cy, rr): d.ellipse((x-r*k, y-r*k, x+r*k, y+r*k), fill=hexc(col))
    for x, y, r in list(zip(cx, cy, rr))[4::5]: d.polygon([(x-r*.5, y-r*.9), (x+r*.7, y-r*.9), (x+r*.4, y-r*2.0)], fill=hexc('#B9B2E6'))
    x, y, r = cx[0], cy[0], h*.1; d.ellipse((x-r*1.1, y-r*.8, x+r*1.1, y+r*.75), fill=hexc('#FBFAFF'))
    for k in (-.2, .45): d.polygon([(x+r*k, y-r*.6), (x+r*(k+.3), y-r*.62), (x+r*(k+.75), y-r*1.7)], fill=hexc('#C9C3EC'))
    d.ellipse((x+r*.3, y-r*.25, x+r*.52, y+r*.02), fill=(90, 78, 150))
    for k, (c, y0, am) in enumerate((('#8CC4EE', .66, .05), ('#5E9ADB', .76, .045), ('#3F74BE', .87, .035))):
        x = np.linspace(0, w, 200); y = h*(y0+am*np.sin(x/w*math.tau*(3+k)+k*1.7)); d.polygon([(0, h), *zip(x, y), (w, h)], fill=hexc(c))
        for i in range(6): q = rng.uniform(0, w); d.arc((q, h*(y0+.05), q+w*.05, h*(y0+.13)), 200, 340, fill=(255, 255, 255), width=5)
        if k == 0: draw_whale(d, w*.235, h*.5, h*.3)
    for dx in (-.09, 0, .09): d.line([(w*.2+dx*h*t_, h*.2-h*.13*math.sin(t_*math.pi*.8)) for t_ in np.linspace(0, 1, 12)], fill=(255, 255, 255), width=9)
    for x, y, r in ((.83, .84, .15), (.9, .9, .12), (.765, .92, .1)):
        for q, col in ((1, '#D9662C'), (.72, '#F0935A'), (.42, '#F7BE74')):
            for i in range(16): d.polygon(petal_pts(w*x, h*y, h*r*q, i*math.tau/16+q, .34, .0), fill=hexc(col))
    for _ in range(46): d.polygon(petal_pts(rng.uniform(0, w), rng.uniform(0, h), rng.uniform(12, 24), rng.uniform(0, 6.3), .8), fill=hexc(('#F6B4C8', '#FFD9E4', '#F29DB8')[rng.integers(3)]))
    f = font(int(h*.36), 'serif'); d.text((w*.515, h*.36), '共生', font=f, fill=(255, 255, 255), anchor='mm', stroke_width=14, stroke_fill=hexc('#33456F')); d.text((w*.515, h*.62), '人与 AI 的第一个春天', font=font(int(h*.075)), fill=hexc('#33456F'), anchor='mm', stroke_width=6, stroke_fill=(255, 255, 255))
    d.text((w*.985, h*.96), '潜川学园 美术部', font=font(int(h*.045)), fill=(255, 255, 255), anchor='rs'); return im.resize((W, H), Image.LANCZOS)


def vbanner(bg, fg, big, small, w=120, h=600):
    s = 2; im = Image.new('RGB', (w*s, h*s), hexc(bg)); d = ImageDraw.Draw(im); W, H = w*s, h*s; d.rectangle((8, 8, W-9, H-9), outline=hexc(fg), width=5)
    n = len(big); fs = min(int(W*.62), int(H*.68/n)); y = H*.055+fs*.5
    for ch in big: d.text((W*.5, y), ch, font=font(fs), fill=hexc(fg), anchor='mm'); y += fs*1.07
    y = max(y+fs*.0, H*.80)
    f2 = int(W*.17)
    for i, t in enumerate(small): d.text((W*.5, H*.86+i*f2*1.35), t, font=font(f2), fill=hexc(fg), anchor='mm')
    return cloth(im.resize((w, h), Image.LANCZOS), .03, 2, n)


def flag(bg, draw_):
    s = 2; w, h = 300, 200; im = Image.new('RGB', (w*s, h*s), hexc(bg)); draw_(im, ImageDraw.Draw(im), w*s, h*s); return cloth(im.resize((w, h), Image.LANCZOS), .045, 2, 9)


def oak_door(w, h, rng, arch_top=False):
    """带铁合页和竖拼板的橡木门扇。"""
    s = 2; W, H = w*s, h*s; im = Image.new('RGB', (W, H), hexc('#8E5F3D')); d = ImageDraw.Draw(im); n = 6
    for i in range(n):
        x0, x1 = W*i/n, W*(i+1)/n; c = shade('#9A6844', rng.uniform(.93, 1.08)); d.rectangle((x0, 0, x1, H), fill=c)
        for _ in range(5): x = rng.uniform(x0+6, x1-6); d.line((x, rng.uniform(0, H*.3), x+rng.uniform(-4, 4), rng.uniform(H*.6, H)), fill=shade(c, .92), width=4)
        d.line((x0+2, 0, x0+2, H), fill=shade(c, .66), width=6); d.line((x0+9, 0, x0+9, H), fill=shade(c, 1.14), width=4)
    for y in (.14, .5, .86):
        yy = H*y; d.rectangle((0, yy-15, W*.84, yy+15), fill=hexc('#333A4C')); d.polygon([(W*.84, yy-32), (W*.96, yy), (W*.84, yy+32)], fill=hexc('#333A4C')); d.line((0, yy-12, W*.84, yy-12), fill=hexc('#5C6680'), width=4)
        for k in range(4): d.ellipse((W*(.1+.2*k)-8, yy-8, W*(.1+.2*k)+8, yy+8), fill=hexc('#6C7690'))
    return im.resize((w, h), Image.LANCZOS)


def locker_door(w, h, kind):
    """一扇鞋柜门：透气缝、插纸的名牌框、凹进去的拉手；kind 1 到 3 贴着不同的小贴纸。"""
    s = 4; W, H = w*s, h*s; y = np.linspace(0, 1, H)[:, None, None]; im = to_img(np.broadcast_to(np.clip(rgb('#EEF3F6')*(1.03-.09*y), 0, 1), (H, W, 3)).copy()); d = ImageDraw.Draw(im); box = lambda a, b, c, e: (W*a, H*b, W*c, H*e)
    for i in range(3): q = .085+.05*i; d.rounded_rectangle(box(.28, q, .72, q+.024), 5, fill=hexc('#93A6B8')); d.line((W*.29, H*(q+.027), W*.71, H*(q+.027)), fill=(255, 255, 255), width=3)
    d.rounded_rectangle(box(.20, .285, .80, .485), 10, fill=hexc('#B4C2CF')); d.rectangle(box(.235, .305, .765, .465), fill=hexc('#FFFDF6')); d.rectangle(box(.235, .305, .765, .325), fill=hexc('#DDE3E4'))
    for i, (a, b) in enumerate(((.29, (.60, .70, .54, .66)[kind]), (.29, (.48, .52, .62, .50)[kind]))): d.line((W*a, H*(.37+.05*i), W*b, H*(.37+.05*i)), fill=hexc('#7C8AA6'), width=6 if i == 0 else 4)
    d.rounded_rectangle(box(.33, .61, .67, .735), 22, fill=hexc('#7F93A8')); d.rounded_rectangle(box(.35, .645, .65, .73), 16, fill=hexc('#A9BAC9')); d.arc(box(.33, .61, .67, .745), 20, 160, fill=(255, 255, 255), width=4)
    if kind == 1:
        for i in range(5): d.polygon(petal_pts(W*.78, H*.86, W*.13, -math.pi/2+i*math.tau/5, .85), fill=hexc('#F29DB8'))
        d.ellipse(box(.75, .838, .81, .882), fill=hexc('#F4C95A'))
    if kind == 2: d.polygon([(W*.22+W*.12*(1 if k % 2 == 0 else .45)*math.sin(k*math.pi/5), H*.86-W*.12*(1 if k % 2 == 0 else .45)*math.cos(k*math.pi/5)) for k in range(10)], fill=hexc('#6FA3D6'))
    if kind == 3: d.rectangle(box(.64, .79, .90, .95), fill=hexc('#F7D774')); d.line((W*.68, H*.85, W*.86, H*.85), fill=hexc('#A9853A'), width=4); d.line((W*.68, H*.89, W*.80, H*.89), fill=hexc('#A9853A'), width=4)
    return im.resize((w, h), Image.LANCZOS)


def bark(w, h, k):
    """樱花树皮：左边是沟、右边是棱，横着一道道浅色皮孔；上下两头留素边，怎么翻转都接得上。"""
    s = 3; W, H = w*s, h*s; rng = np.random.default_rng(70+k); x = np.linspace(0, 1, W)[None, :, None]; pt = np.stack([patches(H, W, 5, 3, rng, 3)]*3, 2)-.5; fade = np.clip(np.minimum(np.arange(H), np.arange(H)[::-1])/(H*.12), 0, 1)[:, None, None]
    a = rgb('#5A4146')*(1-smooth(x, 0, .55))+rgb('#7E5D55')*smooth(x, 0, .55); a = a+(rgb('#9A7566')-a)*smooth(x, .62, 1)*.75; im = to_img(np.clip(a*(1+pt*.16*fade), 0, 1)*np.ones((H, W, 1))); d = ImageDraw.Draw(im)
    for _ in range(15):
        y, x0, l = H*rng.uniform(.07, .93), W*rng.uniform(.10, .85), W*rng.uniform(.10, .34); t = H*rng.uniform(.004, .009); d.rounded_rectangle((x0, y-t, min(W, x0+l), y+t*1.8), 5, fill=hexc('#4E383E')); d.rounded_rectangle((x0, y-t*1.6, min(W, x0+l), y+t*.8), 5, fill=hexc(('#B08C78', '#A47F6E', '#BD9A85')[int(rng.integers(3))]))
    for _ in range(4): y0, x0 = H*rng.uniform(.08, .55), W*rng.uniform(.08, .5); y1 = y0+H*rng.uniform(.14, .34); d.line([(x0+W*.03*math.sin(q*5), y0+(y1-y0)*q) for q in np.linspace(0, 1, 9)], fill=hexc('#503A40'), width=int(W*.022))
    return im.resize((w, h), Image.LANCZOS)


def board_papers(w, h, rng, items):
    """软木公告板，上面钉着各种通知和海报。"""
    s = 2; W, H = w*s, h*s; im = Image.new('RGB', (W, H), hexc('#D8B384')); d = ImageDraw.Draw(im)
    for _ in range(130): x, y = rng.uniform(0, W), rng.uniform(0, H); r = rng.uniform(8, 26); d.ellipse((x-r, y-r*.5, x+r, y+r*.5), fill=shade('#D8B384', rng.uniform(.96, 1.05)))
    for (x, y, pw, art) in items:
        p = art.resize((int(pw*W), int(pw*W*art.height/art.width)), Image.LANCZOS); a = rng.uniform(-2.2, 2.2); p = p.convert('RGBA').rotate(a, expand=True, resample=Image.BICUBIC); sh = Image.new('RGBA', p.size, (120, 84, 60, 255)); sh.putalpha(p.getchannel('A').point(lambda v: v*110//255)); X, Y = int(x*W), int(y*H); im.paste(sh, (X+7, Y+9), sh); im.paste(p, (X, Y), p)
        c = hexc(('#D9534F', '#33456F', '#3FBF7F', '#F2C14E')[rng.integers(4)]); cx = X+p.width/2; cy = Y+p.width/2*abs(math.sin(math.radians(a)))+3; d.ellipse((cx-5, cy-4, cx+10, cy+11), fill=(150, 118, 92)); d.ellipse((cx-8, cy-8, cx+8, cy+8), fill=c); d.ellipse((cx-5, cy-6, cx, cy-1), fill=(255, 255, 255))
    return im.resize((w, h), Image.LANCZOS)


def notice(title, lines, w=220, h=300, head='#33456F'):
    s = 2; W, H = w*s, h*s; im = Image.new('RGB', (W, H), hexc('#FFFEFA')); d = ImageDraw.Draw(im); d.rectangle((0, 0, W, H*.17), fill=hexc(head)); d.text((W/2, H*.085), title, font=font(int(min(W*.13, W*.9/len(title)))), fill=(255, 255, 255), anchor='mm')
    for i, t in enumerate(lines): d.text((W*.08, H*(.26+.105*i)), t, font=font(int(W*.078), 'thin' if i else 'sans'), fill=hexc('#33456F'), anchor='lm')
    d.text((W*.92, H*.94), '潜川学园', font=font(int(W*.06), 'thin'), fill=hexc('#8894B0'), anchor='rm'); return im.resize((w, h), Image.LANCZOS)


def label(text, w, h, bg, fg, sub='', serif=False, border=None, vertical=False, size=None):
    s = 3; W, H = w*s, h*s; im = Image.new('RGB', (W, H), hexc(bg)); d = ImageDraw.Draw(im)
    if border: d.rectangle((6, 6, W-7, H-7), outline=hexc(border), width=6)
    k = 'serif' if serif else 'sans'
    if vertical:
        fs = int(min(W*.74, H*.9/len(text))); y = H/2-(len(text)-1)*fs*1.08/2
        for ch in text: d.text((W/2, y), ch, font=font(fs, k), fill=hexc(fg), anchor='mm'); y += fs*1.08
    else:
        fs = size*s if size else int(min(H*(.5 if sub else .68), W*.86/max(len(text), 1))); d.text((W/2, H*(.40 if sub else .49)), text, font=font(fs, k), fill=hexc(fg), anchor='mm')
        if sub: d.text((W/2, H*.79), sub, font=font(int(min(H*.21, W*1.4/len(sub)))), fill=hexc(fg), anchor='mm')
    return im.resize((w, h), Image.LANCZOS)


def planks(w, h, rng, n, base, dark=.62, vertical=True):
    a = np.zeros((h, w, 3)); L = w if vertical else h; e = np.round(np.linspace(0, L, n+1)).astype(int); pt = patches(h, w, 3 if vertical else 9, 60 if vertical else 7, rng, 3)-.5
    for i in range(n):
        c = rgb(base)*rng.uniform(.95, 1.05); sl = (slice(None), slice(e[i], e[i+1])) if vertical else (slice(e[i], e[i+1]), slice(None)); a[sl] = c
    a *= 1+pt[..., None]*.05; p = np.arange(L)+.5; k = np.searchsorted(e, p, side='right')-1; d0 = p-e[k]; d1 = e[np.minimum(k+1, n)]-p
    ln = smooth(2.2-np.minimum(d0, d1), 0, 1.6); hl = smooth(5.2-d0, 0, 2)*(d0 > 2)
    ln, hl = (ln[None, :, None], hl[None, :, None]) if vertical else (ln[:, None, None], hl[:, None, None]); return np.clip(a*(1-(1-dark)*ln)+.05*hl, 0, 1)


def tex_paint(rng):
    W = 2048; at = Atlas(W, 2048, pad=6)
    # 色板：每格上亮下暗，带一点笔触
    names = list(PAL); per = 32; cw = W//per; ch = 44; rows = math.ceil(len(names)/per); pal = np.zeros((rows*ch, W, 3)); y = np.linspace(0, 1, ch)[:, None, None]
    for i, n in enumerate(names):
        c = rgb(PAL[n]); g = c*(1.045-.12*y**1.4)+np.array([.0, .0, .012])*y; pal[(i//per)*ch:(i//per+1)*ch, (i % per)*cw:(i % per+1)*cw] = g
    at.im.paste(to_img(np.clip(pal, 0, 1)).convert('RGBA'), (0, 0)); at.y0 = rows*ch
    cells = {n: ((i % per+.3)/per, 1-((i//per+1)*ch-8)/2048, (i % per+.7)/per, 1-((i//per)*ch+8)/2048) for i, n in enumerate(names)}
    at.strip('plank', to_img(planks(W, 120, rng, 32, '#C79869'))); at.strip('plank_w', to_img(planks(W, 96, rng, 40, '#F4EFE6', .74)))
    at.strip('brick', to_img(blocks(144, W, 8, rng, 36, 46, '#E5D2C2', ['#C8846B', '#BE765E', '#D29178', '#B66D58'], [4, 3, 3, 2], joint=2.0, hi=.05, lo=.1, tone=.04, round_=2)))
    at.strip('mosaic', to_img(blocks(96, W, 6, rng, 32, 36, '#F6F3EE', ['#B9CEDF', '#A9C2D8', '#C8DAE7', '#9FBBD4'], [4, 3, 3, 2], joint=1.8, hi=.05, lo=.06, tone=.02, round_=2)))
    sm = np.ones((90, W, 3))*rgb('#8FA5C2'); x = np.arange(W)+.5; q = x % 64; sm *= (1-.28*smooth(4-np.abs(q-32), 0, 2)+.10*smooth(3-np.abs(q-38), 0, 1.5))[None, :, None]; at.strip('seam', to_img(sm))
    co = np.ones((64, W, 3))*rgb('#EAF1F4'); co *= (1-.13*(.5+.5*np.sin(x*math.tau/32)))[None, :, None]; at.strip('corr', to_img(co))
    nw = [notice('开学典礼', ['4月7日（周二）', '上午 8:30 集合', '地点：体育馆', '请佩戴校徽', '家长请走正门']), notice('共生计划', ['第一期 说明会', '4月8日 放学后', '图书馆 一楼', '欢迎旁听', 'AI 特别班 2年C班'], head='#3FA873'), notice('图书馆', ['新书到馆 128 册', '开放 8:00–18:30', '周三整理书架', '请勿带食物入内'], head='#C4622D'), notice('网络维护', ['每天凌晨 3:00', '约需几分钟', '请提前保存作业', '请尽量早睡'], head='#6A74B8')]
    ps = [poster(156, 218, '#FFE6EE', '轻音部', '一起组乐队吧', _a_music, '#B23A66', '社团楼 2F'), poster(156, 218, '#DDEBE6', '电脑部', '从零学编程', _a_pc, '#24584A', '周二 · 周四'), poster(156, 218, '#E3E9FA', '天文部', '屋顶观星会', _a_star, '#2F4380', '每月新月夜'),
          poster(156, 218, '#FFF3D6', '美术部', '墙绘征集中', _a_paint, '#8A5A24', '带上你的画笔'), poster(156, 218, '#E4F4DA', '园艺部', '温室开放日', _a_leaf, '#3B6E3A', '周五放学后'), poster(156, 218, '#FBE9DD', '图书委员', '每周一本好书', _a_book, '#8E3F18', '招募新委员'),
          poster(156, 218, '#FFEBD0', '篮球部', '来打球吧', _a_ball, '#8A4418', '体育馆'), poster(156, 218, '#E8EDF2', '摄影部', '樱花季作品展', _a_cam, '#38445C', '一楼走廊'), poster(156, 218, '#DCEFFB', '静水流深', '潜川学园', _a_whale, '#2F4F8A', '校训'), poster(156, 218, '#FFF0F4', '樱花祭', '4月11日 中庭', _a_sak, '#B23A66', '全校参加')]
    for i, p in enumerate(ps): at.add(f'poster{i}', p.resize((130, 182), Image.LANCZOS))
    for i in (0, 3): at.add(f'note{i}', nw[i].resize((118, 160), Image.LANCZOS))
    B = [ps[i] for i in range(10)]
    at.add('board_a', board_papers(500, 212, rng, [(.02, .06, .135, B[0]), (.17, .05, .135, B[1]), (.325, .07, .13, B[2]), (.02, .55, .11, nw[0]), (.15, .56, .11, nw[2]), (.28, .55, .11, nw[1]), (.475, .05, .2, B[9]), (.69, .07, .135, B[6]), (.845, .05, .135, B[3]), (.69, .56, .11, nw[3]), (.835, .55, .125, nw[0])]))
    at.add('board_b', board_papers(500, 212, rng, [(.02, .05, .2, nw[1]), (.235, .06, .135, B[5]), (.39, .05, .135, B[4]), (.545, .07, .135, B[7]), (.235, .57, .11, nw[2]), (.36, .56, .11, nw[3]), (.70, .05, .135, B[8]), (.85, .07, .135, B[2]), (.49, .56, .11, nw[0]), (.70, .56, .12, nw[1]), (.84, .57, .11, nw[2])]))
    at.add('banner', banner()); at.add('mural', mural())
    at.add('vb0', vbanner('#F29DB8', '#FFFFFF', '欢迎新同学', ['潜川学园', '学生会'])); at.add('vb1', vbanner('#5E9ADB', '#FFFFFF', '共生计划第一期', ['AI 特别班', '2年C班'])); at.add('vb2', vbanner('#3FA873', '#FFFFFF', '电脑部全国入选', ['祝', '贺']))
    e1, e2 = emblem(150), emblem(150, '#FFFFFF', None, '#3FA873')
    def f1(im, d, w, h): e = e1.resize((int(h*.8),)*2, Image.LANCZOS); im.paste(e, (int(w/2-h*.4), int(h*.1)), e); d.rectangle((0, h*.93, w, h), fill=hexc('#E0B257'))
    def f2(im, d, w, h):
        d.rectangle((0, h*.36, w, h*.64), fill=(255, 255, 255)); d.text((w/2, h*.5), '共生计划', font=font(int(h*.2)), fill=hexc('#2F8F66'), anchor='mm')
    def f3(im, d, w, h):
        for k, (x, y, r) in enumerate(((.5, .5, .36), (.14, .24, .14), (.87, .78, .15))):
            for i in range(5): d.polygon(petal_pts(w*x, h*y, h*r, -math.pi/2+i*math.tau/5+k*.4, .8), fill=(255, 255, 255) if k == 0 else hexc('#FBDDE7'))
            d.ellipse((w*x-h*r*.17, h*y-h*r*.17, w*x+h*r*.17, h*y+h*r*.17), fill=hexc('#E0B257'))
    at.add('flag0', flag('#33456F', f1)); at.add('flag1', flag('#3FBF7F', f2)); at.add('flag2', flag('#F29DB8', f3))
    at.add('door_oak', oak_door(150, 290, rng)); [at.add(f'lk{i}', locker_door(92, 120, i)) for i in range(4)]; [at.add(f'bed{i}', label(t, 126, 57, '#FFFDF4', '#3B6E3A', u, border='#B98A5A')) for i, (t, u) in enumerate((('三色堇', '1年A班种'), ('小葱', '园艺部种'), ('粉蝶花', '2年C班种')))]
    at.add('plate_gate', label('潜川学园', 108, 432, '#3A3230', '#EBC271', serif=True, border='#C9983F', vertical=True)); at.add('plate_tower', label('潜川学园', 400, 90, '#6F5644', '#F3D084', serif=True, border='#C9983F'))
    at.add('plate_guard', label('门卫室', 200, 62, '#FBFAF6', '#33456F', border='#33456F')); at.add('plate_visit', label('访客请登记', 210, 62, '#FFF3D6', '#8A5A24'))
    at.add('plate_staff', label('教职员室', 230, 66, '#6F5644', '#F3D084', serif=True, border='#C9983F')); at.add('plate_green', label('温室', 170, 70, '#559A52', '#FFFFFF', '园艺部管理')); at.add('plate_bike', label('自行车棚', 240, 64, '#5E9ADB', '#FFFFFF')); at.add('plate_stop', label('已停用', 150, 74, '#FFF3D6', '#C2453F', '请勿投放', border='#C2453F'))
    at.add('plate_roof', label('随手关门', 150, 56, '#FFF3D6', '#8A5A24')); at.add('plate_2c', label('2年C班', 240, 58, '#FFFFFF', '#33456F', border='#9CC8EE')); at.add('motto', label('静水流深', 340, 104, '#CFC6C2', '#6F5644', serif=True, size=72)); at.add('plate_no', label('非工作人员勿入', 260, 60, '#FFF3D6', '#C2453F')); [at.add(f'bark{i}', bark(96, 192, i)) for i in (0, 1)]
    at.add('plate_sport', label('运动区', 200, 60, '#3FA873', '#FFFFFF')); at.add('pump', label('打气点', 120, 46, '#FFFFFF', '#2E8F5E')); at.add('bread', label('午间面包', 300, 92, '#FFF3D6', '#A8562C', '潜川购买部 每日现烤')); [at.add(f'nesw{i}', label(t, 64, 64, '#E9E5E2', '#C2453F' if i == 1 else '#33456F')) for i, t in enumerate('东北西南')]
    for i, (t, c) in enumerate((('图书馆', '#8E5A34'), ('教学楼', '#33456F'), ('运动区', '#3FA873'), ('中庭', '#D9668A'))): at.add(f'dir{i}', label(t, 168, 46, c, '#FFFFFF'))
    for i, (t, c, k) in enumerate((('轻音部 招新中', '#F29DB8', '#FFFFFF'), ('电脑部 招新中', '#3FA873', '#FFFFFF'), ('天文部 招新中', '#4C6BB0', '#FFFFFF'), ('园艺部 招新中', '#FFE3A0', '#6B4A1E'))): at.add(f'stall{i}', label(t, 300, 62, c, k))
    at.add('emblem', emblem(190, '#E0B257', '#33456F')); at.add('emblem_s', Image.alpha_composite(Image.new('RGBA', (190, 190), (*hexc('#D9E4EE'), 255)), emblem(190, '#E0B257', '#33456F')))
    # 花名册、镜子、电表、配电箱
    cl = notice('班级一览', ['1年 A·B·C 班  3F', '2年 A·B 班  2F西', '2年 C 班  2F东', '3年 A·B·C 班  4F', '学生会室  3F东']); at.add('roster', cl.resize((160, 218), Image.LANCZOS))
    m = Image.new('RGB', (130, 160), hexc('#C7D0D6')); d = ImageDraw.Draw(m); d.rectangle((8, 8, 121, 151), outline=hexc('#8B9AA8'), width=4); d.ellipse((30, 22, 100, 92), fill=(255, 255, 255), outline=hexc('#55607E'), width=5); d.line((65, 57, 84, 38), fill=hexc('#D9534F'), width=5); d.rectangle((36, 108, 94, 132), fill=hexc('#2A2E3A')); d.text((65, 120), '02819', font=font(19), fill=hexc('#7FE3A8'), anchor='mm'); at.add('meter', m)
    # 旧书架侧影、花箱土、玻璃花房盆栽标签之类放不到的用色板
    at.pack(); bg = Image.new('RGBA', at.im.size, (*hexc('#E9E4DC'), 255)); bg.alpha_composite(at.im); at.im = bg.convert('RGB'); at.cells = cells; return at


# ---------------------------------------------------------------- 窗：玻璃后面画着教室、走廊、书架
def sky_on_glass(im, k=.42):
    """窗上映的天：上半偏蓝，几道斜光。"""
    a = np.asarray(im.convert('RGB'), float)/255; h, w = a.shape[:2]; Y, X = np.mgrid[0:h, 0:w]; g = np.clip(1-Y/h*1.15, 0, 1)*k; c = rgb('#CFE8F8'); a = a*(1-g[..., None])+c*g[..., None]
    t = (X*.9+Y*.55)/h; s = smooth(t % 1.5, .30, .32)*smooth(.52-t % 1.5, 0, .02)+.6*smooth(t % 1.5, .60, .61)*smooth(.665-t % 1.5, 0, .015); return to_img(a+(1-a)*(s*.20)[..., None])


def curtain(d, x0, x1, H, rng, tie=None, col='#F8F1E2'):
    n = max(3, int(abs(x1-x0)/26)); c = hexc(col); xs = np.linspace(x0, x1, n+1)
    for i in range(n):
        a, b = xs[i], xs[i+1]; f = lambda x, y: x if tie is None else (x0+(x-x0)*(1-.62*math.exp(-((y-tie)/.17)**2)))
        ys = np.linspace(0, 1, 14); L = [(f(a, y), y*H) for y in ys]; R = [(f(b, y), y*H) for y in ys]; m = [(p[0]*.55+q[0]*.45, p[1]) for p, q in zip(L, R)]
        d.polygon(L+R[::-1], fill=c); d.polygon(m+R[::-1], fill=shade(c, .88)); d.line(L, fill=shade(c, 1.05), width=3)
    if tie is not None: y = tie*H; d.rectangle((min(x0, x0+(x1-x0)*.42), y-9, max(x0, x0+(x1-x0)*.42), y+9), fill=hexc('#D9B184'))


def person(d, x, y, s, col, hair=0, pose=0):
    """教室里的人影：圆头、发型、窄肩，肩线在 y。hair 0 短发 1 长直发 2 双马尾 3 马尾；pose 1 举手 2 托腮。"""
    hy = y-.20*s; r = .125*s; dk = shade(col, .82)
    if hair == 1: d.rounded_rectangle((x-r*1.12, hy-r*.6, x+r*1.12, y+.20*s), int(r*.8), fill=dk)
    if hair == 2:
        for k in (-1, 1): d.polygon([(x+k*r*.8, hy-r*.5), (x+k*r*1.9, hy-r*.1), (x+k*r*2.1, y+.16*s), (x+k*r*1.35, y+.10*s), (x+k*r*.9, hy+r*.3)], fill=dk)
    if hair == 3: d.polygon([(x+r*.7, hy-r*.8), (x+r*1.7, hy-r*.6), (x+r*1.9, y+.12*s), (x+r*1.3, y+.02*s), (x+r*.9, hy)], fill=dk)
    d.rectangle((x-r*.34, hy+r*.6, x+r*.34, y+.04*s), fill=col)                    # 脖子
    d.polygon([(x-r*.5, y-.015*s), (x+r*.5, y-.015*s), (x+r*1.55, y+.06*s), (x+r*1.75, y+.5*s), (x-r*1.75, y+.5*s), (x-r*1.55, y+.06*s)], fill=col)
    d.ellipse((x-r, hy-r*1.08, x+r, hy+r*1.08), fill=col); d.pieslice((x-r*1.1, hy-r*1.22, x+r*1.1, hy+r*.95), 180, 360, fill=dk); d.rectangle((x-r*1.1, hy-r*.16, x-r*.74, hy+r*.35), fill=dk); d.rectangle((x+r*.74, hy-r*.16, x+r*1.1, hy+r*.35), fill=dk)
    if pose == 1: d.line([(x+r*1.3, y+.12*s), (x+r*1.9, y-.12*s), (x+r*1.75, hy-r*1.7)], fill=col, width=max(3, int(r*.62)), joint='curve')
    if pose == 2: d.line([(x+r*1.4, y+.12*s), (x+r*1.7, y+.3*s), (x+r*.75, hy+r*.8)], fill=col, width=max(3, int(r*.55)), joint='curve')


def classroom(rng, v, w=600, h=350):
    s = 2; W, H = w*s, h*s; wallc = hexc(('#8FA3BE', '#94A8BE', '#8B9EBD')[v % 3]); im = Image.new('RGB', (W, H), wallc); d = ImageDraw.Draw(im); dk, md = hexc('#4C5D80'), hexc('#64779A')
    d.polygon([(0, 0), (W, 0), (W*.9, H*.17), (W*.1, H*.17)], fill=hexc('#A9BACD'))                 # 天花
    for k in (0, 1):
        y = H*(.045+.065*k); x = .06+.05*k
        for i in range(3): a = W*(x+(1-2*x)*(i+.12)/3); b = W*(x+(1-2*x)*(i+.88)/3); d.polygon([(a, y), (b, y), (b-4, y+H*.018), (a+4, y+H*.018)], fill=(255, 252, 236))
    if v % 3 == 0:                                                                                      # 后墙：黑板 / 储物柜 / 展示栏
        d.rectangle((W*.2, H*.25, W*.8, H*.58), fill=hexc('#7C6B5C')); d.rectangle((W*.21, H*.265, W*.79, H*.565), fill=hexc('#3E6E63')); d.text((W*.5, H*.41), ('共生', '春')[v//3 % 2], font=font(int(H*.17), 'serif'), fill=hexc('#CFE3DA'), anchor='mm')
    elif v % 3 == 1:
        for i in range(12): d.rectangle((W*(.14+.06*i), H*.36, W*(.195+.06*i), H*.68), fill=hexc(('#A9B8CB', '#9DAEC4')[i % 2]))
        for i in range(5): c = hexc(('#F1B9C6', '#F2DFA0', '#B9DDF2', '#C4E4C8', '#F4D3B8')[i]); d.rectangle((W*(.2+.125*i), H*.22, W*(.285+.125*i), H*.33), fill=c)
    else:
        d.rectangle((W*.12, H*.22, W*.62, H*.5), fill=hexc('#B4A08C'))
        for i in range(8): d.rectangle((W*(.14+.058*i), H*(.25+.02*(i % 3)), W*(.185+.058*i), H*(.4+.02*(i % 3))), fill=hexc(('#F7F3EA', '#F6CAD6', '#CFE6F5')[i % 3]))
        d.rectangle((W*.7, H*.24, W*.86, H*.74), fill=hexc('#77899F')); d.rectangle((W*.72, H*.28, W*.84, H*.5), fill=hexc('#C9DCE8'))
    for r, (y, sc) in enumerate(((.74, .8), (.93, 1.15))):                                             # 两排桌椅和人
        n = 5-r; off = rng.uniform(-.03, .03)
        for i in range(n):
            x = W*((i+.5)/n+off); c = md if r == 0 else dk; w_ = W*.055*sc
            if rng.random() < (.62 if r == 0 else .42): person(d, x+rng.uniform(-14, 14), H*(y-.10*sc), H*.52*sc, c, int(rng.integers(4)), int(rng.choice(3, p=[.7, .12, .18])))
            d.rectangle((x-w_, H*(y-.02), x+w_, H*(y+.012)), fill=shade(c, 1.12)); d.rectangle((x-w_*.9, H*y, x-w_*.8, H*(y+.2)), fill=c); d.rectangle((x+w_*.8, H*y, x+w_*.9, H*(y+.2)), fill=c)
    if v == 5:                                                                                          # 2 年 C 班：靠窗趴着睡觉的蓝头发、窗台上的鲸鱼玩偶
        c = hexc('#3D5FA8'); X, Y0 = W*.66, H*.865; d.rectangle((X-W*.10, Y0, X+W*.10, Y0+H*.035), fill=hexc('#8FA3C4')); d.rounded_rectangle((X-W*.075, Y0-H*.085, X+W*.075, Y0), int(H*.04), fill=hexc('#8FB6E6'))
        d.ellipse((X-W*.044, Y0-H*.20, X+W*.044, Y0-H*.035), fill=c); d.polygon([(X-W*.04, Y0-H*.13), (X-W*.07, Y0-H*.02), (X-W*.03, Y0-H*.03)], fill=c)
        for k in (-1, 1): d.polygon([(X+k*W*.030, Y0-H*.165), (X+k*W*.072, Y0-H*.150), (X+k*W*.098, Y0-H*.085), (X+k*W*.074, Y0-H*.092), (X+k*W*.060, Y0-H*.070), (X+k*W*.040, Y0-H*.105)], fill=hexc('#2E4A8C'))
        d.ellipse((X-W*.012, Y0-H*.222, X+W*.012, Y0-H*.185), fill=hexc('#2E4A8C')); d.text((X+W*.07, Y0-H*.26), 'z', font=font(int(H*.07)), fill=(255, 255, 255), anchor='mm'); d.text((X+W*.09, Y0-H*.33), 'z', font=font(int(H*.05)), fill=(255, 255, 255), anchor='mm')
    im = sky_on_glass(im); d = ImageDraw.Draw(im)
    q = [(0, .16), (.86, 1)] if v % 2 == 0 else [(0, .13), (.88, 1)] if v == 5 else [(0, .11), (.45, .55), (.9, 1)]
    for i, (a, b) in enumerate(q):
        if v == 3 and i == 0: b = .30
        tie = .6 if (a == 0 or b == 1) and v != 3 else None
        if b == 1: curtain(d, W, W*a, H, rng, tie)
        else: curtain(d, W*a, W*b, H, rng, tie)
    if v == 5:
        draw_whale(d, W*.28, H*.925, H*.085)
        for i, (ch, c) in enumerate(zip('2年C班', ('#F29DB8', '#6FA3D6', '#3FBF7F', '#F2B24E'))): d.rounded_rectangle((W*(.2+.075*i), H*.36, W*(.262+.075*i), H*.36+W*.062), 8, fill=(255, 255, 255)); d.text((W*(.231+.075*i), H*.36+W*.03), ch, font=font(int(W*.045)), fill=hexc(c), anchor='mm')
    return im.resize((w, h), Image.LANCZOS)


def corridor(rng, v, w=520, h=190):
    s = 2; W, H = w*s, h*s; im = Image.new('RGB', (W, H), hexc('#9FB2C8')); d = ImageDraw.Draw(im); d.rectangle((0, 0, W, H*.12), fill=hexc('#B7C6D6'))
    for i in range(3): d.rectangle((W*(.05+.33*i), H*.04, W*(.27+.33*i), H*.085), fill=(255, 252, 236))
    x = W*(.08+.2*v); d.rectangle((x, H*.28, x+W*.2, H), fill=hexc('#C3A27E')); d.rectangle((x+W*.02, H*.36, x+W*.18, H*.66), fill=hexc('#7F95B4')); d.line((x+W*.1, H*.28, x+W*.1, H), fill=hexc('#8E7258'), width=5); d.rectangle((x+W*.06, H*.16, x+W*.14, H*.23), fill=(255, 255, 255))
    for i in range(4): a = W*(.42+.13*i+.0*v); d.rectangle((a, H*.36, a+W*.075, H*.7), fill=hexc(('#F1C4D0', '#CFE6F5', '#F4E3B0', '#C9E6CE')[(i+v) % 4]))
    if v: person(d, W*.72, H*.72, H*.62, hexc('#4C5D80'), 1)
    im = sky_on_glass(im, .5); return im.resize((w, h), Image.LANCZOS)


def lead_glass(w, h, rng, warm=.5, cols=('#CFE3EE', '#BFD6E6', '#DDEBF0', '#C9DDE4', '#E9EBDD'), dia=30, border=True, shelf=False):
    """铅条菱形格的哥特窗，下半透出室内暖光和书架。"""
    s = 2; W, H = w*s, h*s; Y, X = np.mgrid[0:H, 0:W]; p = dia*s; u = np.floor((X/ p)+(Y/(p*1.5))).astype(int); v = np.floor((X/p)-(Y/(p*1.5))).astype(int); r = np.random.default_rng(int(rng.integers(1 << 30))); T = r.integers(0, len(cols), (97, 89)); J = r.uniform(-.045, .045, (97, 89))
    c = np.array([rgb(k) for k in cols])[T[u % 97, v % 89]]+J[u % 97, v % 89][..., None]; t = np.clip(Y/H, 0, 1)[..., None]; c = c*(.80+.2*(1-t)); glow = np.exp(-(((X-W*.5)/(W*.42))**2+((Y-H*.72)/(H*.26))**2))[..., None]*warm; c = c*(1-glow*.75)+rgb('#FBD9A0')*glow*.75
    im = to_img(c); d = ImageDraw.Draw(im)
    if shelf:
        for k in range(3):
            y = H*(.66+.12*k); x = 0
            while x < W: b = r.uniform(9, 22); hh = r.uniform(.055, .09)*H; d.rectangle((x, y-hh, x+b-3, y), fill=mix(hexc(('#9A6B5C', '#6C7FA6', '#7F9A7A', '#B79A62', '#8A6F92')[r.integers(5)]), (200, 205, 215), .28)); x += b
            d.rectangle((0, y, W, y+9), fill=hexc('#8E7664'))
    a = np.asarray(im, float)/255; f1 = (X/p+Y/(p*1.5)) % 1; f2 = (X/p-Y/(p*1.5)) % 1; ln = np.minimum(np.minimum(f1, 1-f1), np.minimum(f2, 1-f2))*p; a = a*(1-.42*smooth(3.0-ln, 0, 1.8)[..., None]); im = to_img(a)
    if border:
        d = ImageDraw.Draw(im); b = int(8*s); n = int(H/(b*3.4)); pal = ('#A9C9E6', '#EBC6D2', '#C9DDE8', '#EBDDB4')
        for i in range(n): d.rectangle((0, H*i/n, b, H*(i+1)/n-4), fill=hexc(pal[i % 4])); d.rectangle((W-b, H*i/n, W, H*(i+1)/n-4), fill=hexc(pal[(i+2) % 4]))
        d.line((b, 0, b, H), fill=hexc('#5E6478'), width=5); d.line((W-b, 0, W-b, H), fill=hexc('#5E6478'), width=5)
    t = (X*.9+Y*.5)/W; g = smooth(t % 2.2, .5, .53)*smooth(.86-t % 2.2, 0, .03); a = np.asarray(im, float)/255; return to_img(a+(1-a)*(g*.22)[..., None]).resize((w, h), Image.LANCZOS)


def rose_glass(px):
    """玫瑰窗的彩玻璃：樱粉、天蓝、终端绿和金，圆心一朵樱。"""
    s = 2; W = px*s; c = W/2; Y, X = np.mgrid[0:W, 0:W]; r = np.hypot(X-c, Y-c)/c; a = (np.arctan2(Y-c, X-c)+math.pi/2)/(math.tau/12); k = np.round(a).astype(int) % 12; fr = np.abs(a-np.round(a))
    P = np.array([rgb(q) for q in ('#8FBFEC', '#F3B4C8')])[k % 2]; ring = np.array([rgb(q) for q in ('#A6DCC4', '#F7E0A6', '#B4D6F2', '#F8D0DC')])[(np.floor(a*2).astype(int)) % 4]
    im = np.where((r < .27)[..., None], rgb('#FBE3A6'), P); im = np.where((r > .68)[..., None], ring, im); im = im*(1.12-.34*r[..., None]); im = im+(1-im)*(.35*np.exp(-((r-.45)/.1)**2)*(fr < .25))[..., None]
    ln = smooth(.055-np.abs(np.abs(a % 1-.5)), 0, .02)*(r > .27)*np.clip(r*1.2, 0, 1); cir = sum(smooth(.012-np.abs(r-q), 0, .006) for q in (.27, .47, .68, .84)); im = im*(1-.6*np.clip(ln+cir, 0, 1)[..., None]); im = to_img(im); d = ImageDraw.Draw(im)
    for i in range(5): d.polygon(petal_pts(c, c, c*.235, -math.pi/2+i*math.tau/5, .8), fill=hexc('#F07F9F'), outline=hexc('#8A4A62'))
    d.ellipse((c-c*.045, c-c*.045, c+c*.045, c+c*.045), fill=hexc('#FFF2C4')); return im.resize((px, px), Image.LANCZOS)


def tex_window(rng):
    at = Atlas(2048, 2048, pad=6, bg=(110, 128, 160, 255))
    for v in range(6): at.add(f'class{v}', classroom(rng, v))
    for v in range(3): at.add(f'corr{v}', corridor(rng, v))
    for v in range(4): at.add(f'goth{v}', lead_glass(230, 330, rng, (.55, .2, .4, .1)[v], shelf=v in (0, 2)))
    for v in range(2): at.add(f'tall{v}', lead_glass(330, 520, rng, .5, shelf=False, dia=32))
    for v in range(2): at.add(f'lanc{v}', lead_glass(100, 230, rng, .3*v, border=False, dia=24))
    at.add('rose', rose_glass(512))
    # 楼梯间大玻璃：楼梯斜线和下楼的人
    s = 2; W, H = 520*s, 520*s; im = Image.new('RGB', (W, H), hexc('#93A8C2')); d = ImageDraw.Draw(im)
    for k in range(2):
        y = H*(.5*k+.46); d.polygon([(W*.08, y), (W*.5, y-H*.23), (W*.5, y-H*.19), (W*.08, y+H*.04)], fill=hexc('#C9D5E2')); d.polygon([(W*.5, y-H*.23), (W*.92, y-H*.46), (W*.92, y-H*.42), (W*.5, y-H*.19)], fill=hexc('#B3C2D3')); d.rectangle((W*.44, y-H*.232, W*.56, y-H*.19), fill=hexc('#D6DFE9'))
        for t in np.linspace(.1, .9, 14): yy = y-(t-.08)/.84*H*.46; d.line((W*t, yy, W*t, yy-H*.085), fill=hexc('#6D7F9C'), width=5)
        d.line((W*.08, y-H*.09, W*.92, y-H*.55), fill=hexc('#6D7F9C'), width=9); d.rectangle((W*.3, H*(.5*k+.02), W*.7, H*(.5*k+.035)), fill=(255, 252, 236))
    person(d, W*.36, H*.70, H*.17, hexc('#4C5D80'), 1); person(d, W*.66, H*.14, H*.17, hexc('#4C5D80'), 0); at.add('stair', sky_on_glass(im.resize((520, 520), Image.LANCZOS), .5))
    # 保健室：白窗帘、病床；门卫室；小窗；教职员室；磨砂
    im = Image.new('RGB', (600, 350), hexc('#A7BCCB')); d = ImageDraw.Draw(im); d.rectangle((60, 200, 330, 240), fill=(246, 250, 252)); d.rectangle((60, 170, 120, 205), fill=(255, 255, 255)); d.rectangle((60, 240, 70, 300), fill=hexc('#6D7F9C')); d.rectangle((320, 240, 330, 300), fill=hexc('#6D7F9C')); d.rectangle((410, 90, 520, 330), fill=hexc('#DCE7EC')); d.rectangle((452, 120, 478, 190), fill=hexc('#E0705F')); d.rectangle((430, 142, 500, 168), fill=hexc('#E0705F')); person(d, 372, 210, 150, hexc('#5B6D8E'), 1); im = sky_on_glass(im); d = ImageDraw.Draw(im); curtain(d, 0, 150, 350, rng, None, '#FFFFFF'); curtain(d, 600, 520, 350, rng, .6, '#FFFFFF'); at.add('nurse', im)
    im = Image.new('RGB', (230, 170), hexc('#9CB0C4')); d = ImageDraw.Draw(im); d.rectangle((0, 120, 230, 170), fill=hexc('#C3A27E')); person(d, 120, 100, 130, hexc('#3F4E70')); d.rectangle((98, 48, 142, 60), fill=hexc('#33456F')); d.rectangle((20, 30, 70, 80), fill=hexc('#F4E3B0')); d.ellipse((175, 30, 210, 65), fill=(255, 255, 255)); d.line((192, 48, 192, 36), fill=(60, 70, 90), width=3); d.line((192, 48, 201, 52), fill=(60, 70, 90), width=3); at.add('guard', sky_on_glass(im, .3))
    im = Image.new('RGB', (160, 120), hexc('#C9DAE4')); at.add('frost', sky_on_glass(im, .5))
    im = to_img(np.linspace(1, .84, 330)[:, None, None]*np.ones((330, 230, 1))*rgb('#8FA6C0')); d = ImageDraw.Draw(im); d.rectangle((26, 60, 204, 190), fill=hexc('#C8D6E2')); d.rectangle((95, 210, 135, 330), fill=hexc('#6F83A2')); person(d, 160, 250, 170, hexc('#51648A'), 2); at.add('genkan', sky_on_glass(im, .5))
    at.pack(); at.im = at.im.convert('RGB'); return at


# ---------------------------------------------------------------- 招牌（夜里发光）
def tex_sign(rng):
    at = Atlas(1024, 1024, pad=6, bg=(230, 230, 230, 255)); s = 2; px = 500; W = px*s; im = Image.new('RGB', (W, W), hexc('#FFFDF4')); d = ImageDraw.Draw(im); c = W/2
    d.ellipse((2, 2, W-3, W-3), fill=hexc('#D9A94A')); d.ellipse((W*.025, W*.025, W*.975, W*.975), fill=hexc('#FFFDF4')); d.ellipse((W*.055, W*.055, W*.945, W*.945), outline=hexc('#33405E'), width=7); d.ellipse((W*.30, W*.30, W*.70, W*.70), outline=hexc('#D9A94A'), width=7)
    for i in range(60):
        a = i*math.tau/60; r0 = .425 if i % 5 else .41; d.line((c+math.sin(a)*W*r0, c-math.cos(a)*W*r0, c+math.sin(a)*W*.443, c-math.cos(a)*W*.443), fill=hexc('#33405E'), width=4 if i % 5 else 14)
    for i, t in enumerate(('XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')):
        a = i*math.tau/12; f = font(int(W*.092), 'serif'); g = Image.new('L', (int(W*.26), int(W*.15)), 0); ImageDraw.Draw(g).text((g.width/2, g.height/2), t, font=f, fill=255, anchor='mm'); g = g.rotate(-i*30, expand=True, resample=Image.BICUBIC); im.paste(hexc('#2B3753'), (int(c+math.sin(a)*W*.352-g.width/2), int(c-math.cos(a)*W*.352-g.height/2)), g)
    for i in range(5): d.polygon(petal_pts(c, c, W*.15, -math.pi/2+i*math.tau/5, .8), fill=hexc('#F4C3D2'))
    at.add('dial', im.resize((px, px), Image.LANCZOS))
    at.add('library', label('图书馆', 380, 118, '#4A2F22', '#FFE2A6', 'LIBRARY', serif=True, border='#D9A94A')); inf = label('保健室', 300, 92, '#FFFFFF', '#2F8F66'); d = ImageDraw.Draw(inf); d.rectangle((14, 38, 48, 52), fill=hexc('#E0605A')); d.rectangle((24, 28, 38, 62), fill=hexc('#E0605A')); at.add('infirmary', inf)
    at.add('exit', label('安全出口', 230, 76, '#2FA36B', '#FFFFFF')); at.add('rest', label('休息角', 260, 78, '#FFE9EF', '#C2456C', border='#F29DB8')); at.add('teach', label('教学楼', 330, 84, '#FFFFFF', '#33456F')); at.add('roof', label('天台', 170, 70, '#FFFFFF', '#33456F'))
    at.add('club', label('社团招新', 260, 78, '#33456F', '#FFE9A8')); w = Image.new('RGB', (64, 64), (255, 250, 236)); at.add('glow', w); at.add('entr', label('玄关', 170, 70, '#33456F', '#FFFFFF')); at.pack(); at.im = at.im.convert('RGB'); return at


def tex_lamp(rng):
    y = np.linspace(0, 1, 64)[:, None, None]; a = rgb('#FFF9E8')*(1-y)+rgb('#FFE7B8')*y; return np.repeat(a, 64, 1)


# ---------------------------------------------------------------- 镂空图集
def sdf_alpha(mask, spread=6):
    """软边的 alpha：0.5 正好在轮廓上，缩小后不容易整片消失。"""
    from scipy.ndimage import distance_transform_edt as edt
    m = np.asarray(mask, float) > .5; d = edt(m)-edt(~m); return np.clip(.5+d/(2*spread), 0, 1)


def bleed(rgb_, mask):
    """把颜色往透明处外扩，免得边上发黑。"""
    from scipy.ndimage import distance_transform_edt as edt
    i = edt(~(mask > .5), return_distances=False, return_indices=True); return rgb_[i[0], i[1]]


def finish_cut(im, spread=5):
    a = np.asarray(im, float)/255; m = a[..., 3]; col = bleed(a[..., :3], m); al = sdf_alpha(m, spread); return Image.fromarray((np.dstack([col, al])*255+.5).astype(np.uint8), 'RGBA')


def blossom_card(px, rng, n, tones, spread=.335, r=(.052, .082), loose=14):
    """一团樱花：后面深、前面浅的五瓣花一层层叠上去，边上几片散瓣。"""
    s = 2; W = px*s; im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ph = rng.uniform(0, 6, 3)
    def flower(X, Y, q, a0, sq, c, line, eye):
        for i in range(5): d.polygon([(X+u, Y+v*sq) for u, v in petal_pts(0, 0, q, a0+i*math.tau/5, .88, .14, 6)], fill=(*mix(c, (255, 255, 255), .10*(i % 2)), 255), outline=(*mix(c, line, .45), 255))
        if eye: d.ellipse((X-q*.12, Y-q*.12*sq, X+q*.12, Y+q*.12*sq), fill=(*hexc('#EF9DB4'), 255))
    for layer, m in enumerate((int(n*1.1), n)):
        for k in range(m):
            a = rng.uniform(0, math.tau); q = math.sqrt(rng.random())*spread*(1+.20*math.sin(a*2+ph[0])+.12*math.sin(a*5+ph[1]))*(1.04 if layer == 0 else 1); x, y = q*math.cos(a), q*math.sin(a)*.88; z = W*rng.uniform(*r)*(1.12 if layer == 0 else 1)
            lv = 0 if layer == 0 else 1+min(3, max(0, int(k/m*3.0-y*1.6+rng.uniform(-.3, .5)))); flower(W*(.5+x), W*(.5+y), z, rng.uniform(0, 6.3), rng.uniform(.66, 1), hexc(tones[lv]), hexc(tones[0]), layer and rng.random() < .55)
    for _ in range(loose): a = rng.uniform(0, math.tau); q = rng.uniform(.38, .46); d.polygon(petal_pts(W*(.5+q*math.cos(a)), W*(.5+q*math.sin(a)*.9), W*rng.uniform(.022, .034), rng.uniform(0, 6.3), .8), fill=(*hexc(tones[3]), 255))
    return finish_cut(im.resize((px, px), Image.LANCZOS))


def leaf_card(px, rng, n, tones, size=(.07, .12), spread=.38, flower=None, shape=.46):
    s = 2; W = px*s; im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = [(math.sqrt(rng.random())*spread, rng.uniform(0, math.tau), rng.uniform(*size)) for _ in range(n)]
    for q, a, r in P[:n//2]: X, Y = W*(.5+q*math.cos(a)), W*(.5+q*math.sin(a)*.9); r *= W*1.1; d.ellipse((X-r, Y-r*.8, X+r, Y+r*.8), fill=(*hexc(tones[0]), 255))
    for k, (q, a, r) in enumerate(P):
        X, Y = W*(.5+q*math.cos(a)), W*(.5+q*math.sin(a)*.9); lv = min(len(tones)-1, max(0, int(k/n*len(tones)+(.5-Y/W)*2+rng.uniform(-.3, .6)))); c = hexc(tones[lv]); t = math.atan2(Y-W/2, X-W/2)+rng.uniform(-.9, .9)
        L = petal_pts(X, Y, W*r*1.5, t, shape, -.05, 7); d.polygon(L, fill=(*c, 255), outline=(*mix(c, hexc(tones[0]), .55), 255)); d.line((X, Y, X+math.cos(t)*W*r*1.25, Y+math.sin(t)*W*r*1.25), fill=(*mix(c, (255, 255, 230), .35), 255), width=3)
    if flower:
        for _ in range(flower[1]):
            q, a = math.sqrt(rng.random())*spread*.95, rng.uniform(0, math.tau); X, Y = W*(.5+q*math.cos(a)), W*(.5+q*math.sin(a)*.85); r = W*rng.uniform(.04, .055)
            for i in range(5): d.polygon(petal_pts(X, Y, r, i*math.tau/5+a, .8, .05), fill=(*hexc(flower[0]), 255), outline=(*mix(hexc(flower[0]), (150, 140, 160), .3), 255))
            d.ellipse((X-r*.2, Y-r*.2, X+r*.2, Y+r*.2), fill=(*hexc('#F4C95A'), 255))
    return finish_cut(im.resize((px, px), Image.LANCZOS))


def fill_card(px, leaf, rng):
    """花叶团的芯子：不透明，画满花或叶，从缝里看进去也是花叶，不是一个光面的球。"""
    s = 2; W = px*s; tones = ('#37704A', '#418350', '#4E9354', '#62A85A') if leaf else ('#D9809F', '#E595B1', '#EFA8BF', '#F5BDCE'); im = Image.new('RGBA', (W, W), (*hexc(tones[0]), 255)); d = ImageDraw.Draw(im); n = 150 if leaf else 120
    for k in range(n):
        x, y, a = W*rng.uniform(-.03, 1.03), W*rng.uniform(-.03, 1.03), rng.uniform(0, math.tau); c = hexc(tones[min(3, int(k/n*3+rng.uniform(0, 1.2)))]); o = (*mix(c, hexc(tones[0]), .6), 255)
        if leaf: r = W*rng.uniform(.13, .19); d.polygon(petal_pts(x, y, r, a, .46, -.05, 7), fill=(*c, 255), outline=o); d.line((x, y, x+math.cos(a)*r*.85, y+math.sin(a)*r*.85), fill=(*mix(c, (255, 255, 230), .22), 255), width=3)
        else: [d.polygon(petal_pts(x, y, W*rng.uniform(.085, .105), a+i*math.tau/5, .88, .14, 6), fill=(*mix(c, (255, 255, 255), .08*(i % 2)), 255), outline=o) for i in range(5)]
    return im.resize((px, px), Image.LANCZOS)


def vine_card(px, rng, n=16, tones=('#3F7F4C', '#569A52', '#74B65C', '#98CF70', '#BBE287')):
    """藤叶：细梗两边对生小叶的羽状复叶，从中间往四周垂开。"""
    s = 2; W = px*s; im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for _ in range(46): a, q, r = rng.uniform(0, math.tau), math.sqrt(rng.random())*.30, W*rng.uniform(.045, .08); X, Y = W*(.5+q*math.cos(a)), W*(.5+q*math.sin(a)*.9); d.ellipse((X-r, Y-r*.8, X+r, Y+r*.8), fill=(*hexc(tones[0]), 255))
    for k in range(n):
        a = k*2.39996+rng.uniform(-.25, .25); c = hexc(tones[1+min(3, int(k/n*3+rng.uniform(0, .95)))]); X, Y = W*(.5+.07*math.cos(a)), W*(.5+.06*math.sin(a)); l = W*rng.uniform(.30, .38)*(1 if k < n*.6 else .72); bend = rng.uniform(-.55, .55); m = 8; P = [(X, Y, a)]
        for i in range(m): b = a+bend*(i+1)/m; X += math.cos(b)*l/m; Y += math.sin(b)*l/m*.92; P.append((X, Y, b))
        d.line([p[:2] for p in P], fill=(*mix(c, hexc(tones[0]), .4), 255), width=5)
        for i, (x, y, b) in enumerate(P[1:], 1):
            for t in ((b+1.02, b-1.02) if i < m else (b,)): d.polygon(petal_pts(x, y, W*.080*(1.08-.45*i/m), t+rng.uniform(-.12, .12), .48, -.04, 6), fill=(*mix(c, (255, 255, 230), .10*(t > b)), 255), outline=(*mix(c, hexc(tones[0]), .55), 255))
    return finish_cut(im.resize((px, px), Image.LANCZOS))


def tex_cut(rng):
    at = Atlas(2048, 2048, pad=8, bg=(150, 170, 150, 0)); sak = ('#E58FAE', '#F2AFC5', '#F9C8D7', '#FEDFE8', '#FFF1F4')
    for i in range(4): at.add(f'sak{i}', blossom_card(500, rng, (92, 80, 100, 74)[i], sak))
    gr = ('#3F7F4C', '#569A52', '#74B65C', '#98CF70', '#BBE287')
    for i in range(2): at.add(f'leaf{i}', leaf_card(420, rng, 90, gr)); 
    at.add('bush', leaf_card(420, rng, 96, gr, flower=('#FFFFFF', 14))); at.add('ivy', leaf_card(420, rng, 110, ('#3B7A55', '#4F9560', '#67AC64', '#8AC474'), size=(.05, .08), spread=.42, shape=.8))
    # 铁丝网：1 米见方 16 格，四方连续
    n = 512; Y, X = np.mgrid[0:n, 0:n]+.5; p = 64.0; u = (X+Y) % p; v = (X-Y) % p; du = np.minimum(u, p-u)/math.sqrt(2); dv = np.minimum(v, p-v)/math.sqrt(2); dd = np.minimum(du, dv); hw = 2.5; al = np.clip(.5+(hw-dd)/6.5, 0, 1); over = ((np.floor((X+Y)/p)+np.floor((X-Y)/p)) % 2 == 0); c = np.where((du < dv)[..., None], rgb('#57B48C'), rgb('#3E9A74')); c = np.where(((dd < 1.0))[..., None], c*1.13, c); at.add('mesh', Image.fromarray((np.dstack([np.clip(c, 0, 1), al])*255+.5).astype(np.uint8), 'RGBA'), wrap=True)
    # 落花：密的一片和散的一片
    for i, (cnt, sp) in enumerate(((520, .30), (190, .47))):
        s = 2; W = 420*s; im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for _ in range(cnt):
            q = abs(rng.normal(0, .62))*sp; a = rng.uniform(0, math.tau); q = min(q, .46); d.polygon(petal_pts(W*(.5+q*math.cos(a)), W*(.5+q*math.sin(a)), W*rng.uniform(.020, .032), rng.uniform(0, 6.3), .8), fill=(*hexc(('#F9C8D7', '#FEDFE8', '#F2AFC5', '#FFF1F4')[rng.integers(4)]), 255))
        at.add(f'petals{i}', finish_cut(im.resize((420, 420), Image.LANCZOS), 4))
    # 紫藤花穗
    s = 2; W, H = 190*s, 420*s; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); wt = ('#8E7FC8', '#A99BDD', '#C6BBEE', '#E0D9FA')
    for k in range(230): t = k/230; w_ = .42*(1-t)**.55+.03; X = W*(.5+rng.uniform(-w_, w_)); Yc = H*(.03+.94*t**.95); r = W*rng.uniform(.06, .09)*(1.15-.5*t); c = wt[min(3, int(rng.uniform(0, 2.4)+(1-t)*1.5))]; d.ellipse((X-r, Yc-r*.8, X+r, Yc+r*.8), fill=(*hexc(c), 255), outline=(*hexc('#8272BE'), 255))
    at.add('wist', finish_cut(im.resize((190, 420), Image.LANCZOS), 4))
    # 门柱上的金色卷草纹章
    s = 3; W, H = 260*s, 400*s; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); g, gd = hexc('#E0B257'), hexc('#B4863A')
    def scroll(x, y, r, a, turns, k, w0):
        P = []; m = int(26*turns)
        for i in range(m+1): t = i/m; q = r*(1-.86*t); P.append((x+math.cos(a+k*t*turns*math.tau)*q, y+math.sin(a+k*t*turns*math.tau)*q))
        for col, off in ((gd, 5), (g, 0)):
            for i, (px_, py) in enumerate(P): w_ = w0*(1-.45*i/m); d.ellipse((px_-w_+off, py-w_+off, px_+w_+off, py+w_+off), fill=(*col, 255))
    for k in (-1, 1):
        for y, r, x in ((.24, .13, .30), (.50, .16, .33), (.76, .13, .27)): scroll(W*(.5+k*x*.62), H*y, W*r, math.pi/2 if k > 0 else math.pi/2, 1.35, -k, W*.026)
        for y0, y1, bx in ((.06, .24, .16), (.24, .5, .05), (.5, .8, .05), (.8, .95, .1)):
            t = np.linspace(0, 1, 26); xx = W*(.5+k*(bx+.12*np.sin(t*math.pi))); yy = H*(y0+(y1-y0)*t)
            for col, off in ((gd, 5), (g, 0)):
                for a, b in zip(xx, yy): d.ellipse((a-W*.02+off, b-W*.02+off, a+W*.02+off, b+W*.02+off), fill=(*col, 255))
        for y, a in ((.12, -.7), (.36, -.4), (.64, .4), (.88, .7)): d.polygon(petal_pts(W*(.5+k*.2), H*y, W*.17, (a if k > 0 else math.pi-a), .5, 0), fill=(*g, 255), outline=(*gd, 255))
    d.polygon(petal_pts(W*.5, H*.1, W*.2, -math.pi/2, .6, 0), fill=(*g, 255)); d.polygon(petal_pts(W*.5, H*.9, W*.2, math.pi/2, .6, 0), fill=(*g, 255)); e = emblem(int(W*.46), '#F0C872', '#8A6230', '#6B4A24'); im.alpha_composite(e, (int(W*.27), int(H*.5-W*.23))); at.add('crest', finish_cut(im.resize((260, 400), Image.LANCZOS), 4))
    # 花坛里的小花、草丛、睡莲叶用几何；草丛一张
    s = 2; W = 220*s; im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(70): x = rng.uniform(.12, .88); t = rng.uniform(-.2, .2); hh = rng.uniform(.4, .92); w_ = W*.018; c = gr[1+int(rng.integers(4))]; d.polygon([(W*x-w_, W), (W*x+w_, W), (W*(x+t*.5)+w_*.6, W*(1-hh*.6)), (W*(x+t), W*(1-hh)), (W*(x+t*.5)-w_*.6, W*(1-hh*.6))], fill=(*hexc(c), 255))
    at.add('tuft', finish_cut(im.resize((220, 220), Image.LANCZOS), 3))
    fl = Image.new('RGBA', (240*2, 240*2), (0, 0, 0, 0)); d = ImageDraw.Draw(fl); W = 480
    for k in range(40): x, y = rng.uniform(.1, .9), rng.uniform(.35, .95); d.line((W*x, W*y, W*(x+rng.uniform(-.05, .05)), W), fill=(*hexc('#569A52'), 255), width=7); d.ellipse((W*(x-.05), W*(y+.03), W*(x+.05), W*(y+.09)), fill=(*hexc('#74B65C'), 255))
    for k in range(26):
        x, y = rng.uniform(.12, .88), rng.uniform(.1, .72); c = ('#FFFFFF', '#F6C6D6', '#F4C95A', '#9CC8EE', '#F29DB8')[rng.integers(5)]
        for i in range(5): d.polygon(petal_pts(W*x, W*y, W*.07, i*math.tau/5+x*9, .85, .06), fill=(*hexc(c), 255), outline=(*mix(hexc(c), (120, 110, 150), .3), 255))
        d.ellipse((W*(x-.016), W*(y-.016), W*(x+.016), W*(y+.016)), fill=(*hexc('#E0A03A'), 255))
    at.add('flora', finish_cut(fl.resize((240, 240), Image.LANCZOS), 3))
    for nm, cols, eye, n in (('nemo', ('#8CC2F4', '#7FB6EE', '#A6D2F8'), '#FFFFFF', 34), ('daisy', ('#FFFFFF', '#FFF9EE', '#FBE9F0'), '#F2C14E', 24)):       # 成片的小花：天蓝粉蝶花、白雏菊
        fl = Image.new('RGBA', (480, 480), (0, 0, 0, 0)); d = ImageDraw.Draw(fl)
        for k in range(64): x, y = rng.uniform(.07, .93), rng.uniform(.52, .98); r = rng.uniform(.035, .06); d.line((W*x, W*y, W*(x+rng.uniform(-.03, .03)), W), fill=(*hexc('#569A52'), 255), width=6); d.ellipse((W*(x-r), W*(y-r*.5), W*(x+r), W*(y+r*.5)), fill=(*hexc(('#74B65C', '#5DA455', '#8CC76A')[k % 3]), 255))
        for x, y in sorted(((rng.uniform(.10, .90), rng.uniform(.38, .86)) for _ in range(n)), key=lambda q: q[1]):
            c = cols[int(rng.integers(3))]; r = W*rng.uniform(.052, .066); m = 5 if nm == 'nemo' else 9
            for i in range(m): d.polygon(petal_pts(W*x, W*y, r, i*math.tau/m+x*9, .85 if m == 5 else .5, .06), fill=(*hexc(c), 255), outline=(*mix(hexc(c), (96, 110, 160), .26), 255))
            q = r*(.44 if nm == 'nemo' else .34); d.ellipse((W*x-q, W*y-q, W*x+q, W*y+q), fill=(*hexc(eye), 255))
        at.add(nm, finish_cut(fl.resize((240, 240), Image.LANCZOS), 3))
    [at.add(f'vine{i}', vine_card(420, rng, 16-2*i)) for i in (0, 1)]; [at.add(n, fill_card(300, l, rng), wrap=True) for n, l in (('fill_s', False), ('fill_g', True))]; at.pack(); return at


# ---------------------------------------------------------------- 材质表
SHADE = '#A9A2CC'
MATERIALS = {
    'M_Stone': dict(kind='opaque', color='#F6ECDD', shade='#ABA0BC', tex='stone.png', night=0),
    'M_Trim': dict(kind='opaque', color='#FFF6E8', shade='#B4A8C4', tex='trim.png', night=0),
    'M_Slate': dict(kind='opaque', color='#6C80AE', shade='#46507E', tex='slate.png', night=0),
    'M_Concrete': dict(kind='opaque', color='#FFF9EE', shade='#B3AFD0', tex='wall.png', night=0),
    'M_Paint': dict(kind='opaque', color='#FFFFFF', shade='#A8A4CE', tex='paint.png', night=0),
    'M_Pave': dict(kind='ground', color='#F1E4D3', shade='#A89BB8', tex='pave.png', night=0),
    'M_Grass': dict(kind='ground', color='#A6CF74', shade='#5F9A72', tex='grass.png', night=0),
    'M_Deck': dict(kind='ground', color='#DAD6D3', shade='#9A97B4', tex='deck.png', night=0),
    'M_Window': dict(kind='window', color='#FFFFFF', shade='#A9B6DE', tex='window.png', night=1.4),
    'M_Glass': dict(kind='glass', color='#D8F0FA', shade='#A9C4E4', tex='glass.png', night=0, alpha=0.28),
    'M_Cut': dict(kind='cutout', color='#FFFFFF', shade='#C0AAD4', tex='cut.png', night=0),
    'M_Sign': dict(kind='sign', color='#FFFFFF', shade='#B6B2D6', tex='sign.png', night=1.6),
    'M_Lamp': dict(kind='lamp', color='#FFF1CF', shade='#E9D6C2', tex='lamp.png', night=2.4),
    'M_Water': dict(kind='water', color='#A6DDF0', shade='#6FA9D0', tex='water.png', night=0.1),
}


def save(im, path, colors=0):
    im = im if isinstance(im, Image.Image) else to_img(im)
    if colors: im = im.convert('RGB').quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    im.save(path, optimize=True)


JOBS = {'trim.png': (tex_trim, 1, 200), 'paint.png': (tex_paint, 2, 0), 'window.png': (tex_window, 3, 0), 'sign.png': (tex_sign, 4, 0), 'cut.png': (tex_cut, 5, 0), 'stone.png': (tex_stone, 6, 128), 'slate.png': (tex_slate, 7, 160), 'wall.png': (tex_wall, 8, 128),
        'pave.png': (tex_pave, 9, 128), 'grass.png': (tex_grass, 10, 128), 'deck.png': (tex_deck, 11, 96), 'water.png': (tex_water, 12, 96), 'glass.png': (tex_glass, 13, 64), 'lamp.png': (tex_lamp, 14, 64)}


def _job(a):
    name, seed, out = a; fn, k, colors = JOBS[name]; r = fn(np.random.default_rng(seed+k)); at = isinstance(r, Atlas)
    if out: save(r.im if at else r, Path(out)/name, colors)
    if at: r.im = None; r.items = []; return name, r
    return name, None


class Look:
    """画完贴图后，零件按名字取表面。每张图各用各的随机种子，几张一起画，结果和先后无关。"""
    def __init__(s, out=None, seed=20260407):
        import multiprocessing as mp
        if out: Path(out).mkdir(parents=True, exist_ok=True)
        with mp.get_context('fork').Pool(4) as p: r = dict(p.imap_unordered(_job, [(n, seed, out) for n in JOBS]))
        s.trim, s.paint, s.window, s.sign, s.cut = (r[n+'.png'] for n in ('trim', 'paint', 'window', 'sign', 'cut'))
        s.stone = Tile('M_Stone', 4.0); s.slate = Tile('M_Slate', 3.2); s.conc = Tile('M_Concrete', 3.8); s.pave = Tile('M_Pave', 4.0); s.pave2 = Tile('M_Pave', 2.6); s.grass = Tile('M_Grass', 4.0); s.deck = Tile('M_Deck', 5.2); s.water = Tile('M_Water', 3.0); s.glass = Tile('M_Glass', 1.6)
        s.lamp = Cell('M_Lamp', (.4, .1, .6, .9))

    def c(s, name): return Cell('M_Paint', s.paint.cells[name])
    def t(s, name, period=4.0): r = s.trim.rect[name]; return Band('M_Trim', r[1], r[3], period)
    def b(s, name, period=4.0): r = s.paint.rect[name]; return Band('M_Paint', r[1], r[3], period)
    def p(s, name): return Pic('M_Paint', s.paint.rect[name])
    def w(s, name): return Pic('M_Window', s.window.rect[name])
    def g(s, name): return Pic('M_Sign', s.sign.rect[name])
    def k(s, name): return Pic('M_Cut', s.cut.rect[name])
