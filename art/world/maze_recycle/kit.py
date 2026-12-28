"""积木库：每个函数返回一块局部坐标的 Part。约定：正面朝 -Y，x 居中，底面 z=0，往 +Y 是背后。"""
import math, random
import numpy as np
from functools import lru_cache
from geo import *
import tex

A = {}
def init(R): A.clear(); A.update(R)
def P(n): return Skin('M_Paint', A['paint'][n])
def G(n): return Skin('M_Lamp', A['paint'][n])
def J(n, flip=False): return Skin('M_Junk', A['junk'][n], flip=flip)
def B(n): return Skin('M_Bale', A['bale'][n])
def S(n): return Skin('M_Screen', A['screen'][n])
def D(n): return Skin('M_Decal', A['decal'][n])
def FL(n): return Skin('M_Floor', A['floor'][n])
def T(n, shift=0.0):
    s = Skin('M_Trim', A['trim'][n], 'band', 1/16, shift=shift); s.rows = {'metal': 2.45, 'corr': 1.95}.get(n, 0.0); return s
def TM(n, shift=0.0): return Skin('M_Trim', A['trim'][n], 'metre', 1/16, shift=shift)
def PAPER(shift=0.0): return Skin('M_Bale', A['bale']['paper'], 'band', 1/9, shift=shift)
def GLASS(): return Skin('M_Glass', (0, 0, 1, 1))
def BUB(): return Skin('M_Bubble', (0, 0, 1, 1))
def crop(sk, u0, v0, u1, v1):
    a, b, c, d = sk.r; return Skin(MATS[sk.m], (a+(c-a)*u0, b+(d-b)*v0, a+(c-a)*u1, b+(d-b)*v1), flip=sk.flip)
SHOW = {}                                                      # 名字 -> 需要在 B 通道给随机数的计数

# ───────────────────────── 通用 ─────────────────────────
def slab(w, l, h, top, side, inset=.05):
    x, y = w/2, l/2; i = inset; a = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)]; b = [(-x+i, -y+i, h), (x-i, -y+i, h), (x-i, y-i, h), (-x+i, y-i, h)]
    return join([quad(b, top)]+[quad([a[k], a[(k+1) % 4], b[(k+1) % 4], b[k]], side) for k in range(4)])

def plate(poly, t, front, side, back=None):
    """竖着的异形板：poly 是 (x,z)，正面朝 -Y，厚 t，背面在 y=0。"""
    return upright(prism(poly, 0, t, side, front, back))

def rsq(s, c=.2, n=1):
    h = s/2; c *= s
    if n == 1: return [(-h+c, -h), (h-c, -h), (h, -h+c), (h, h-c), (h-c, h), (-h+c, h), (-h, h-c), (-h, -h+c)]
    out = []
    for cx, cy, a0 in ((h-c, -h+c, -90), (h-c, h-c, 0), (-h+c, h-c, 90), (-h+c, -h+c, 180)): out += [(cx+c*math.cos(math.radians(a0+90*k/n)), cy+c*math.sin(math.radians(a0+90*k/n))) for k in range(n+1)]
    return out

def icon3(name, s, t=.16, back=True, fine=False):
    col = tex.ICON[name][1]; return plate(rsq(s, .21, 2 if fine else 1), t, J('ic_'+name), P(col), P(col) if back else None)

def panel(skin, w, h, t=.1, side='slate2', b=.03, back=True, rnd=0.0):
    return box(w, t, h, P(side), P('slate4'), b=b, skip='' if back else 'k', front=skin, rnd=rnd)

def sign(name, w, rnd, t=.14, side='teal1', legs=0.0, light=True):
    r = A['screen'][name]; h = w*(r[3]-r[1])/(r[2]-r[0]); q = [box(w+.16, t, h+.16, P(side), P('teal5'), b=.035, skip=''), quad([(-w/2, -.012, .08), (w/2, -.012, .08), (w/2, -.012, .08+h), (-w/2, -.012, .08+h)], S(name), b=rnd)]
    if light: q += [box(w*.7, .2, .07, P('teal0'), b=0, skip='').at(0, -.24, h+.2), box(w*.62, .1, .03, G('glowW'), b=0, skip='ulrk').at(0, -.2, h+.17)]+[box(.05, .3, .05, P('teal0'), b=0, skip='fk').at(x, -.2, h+.2) for x in (-w*.3, w*.3)]
    if legs: q = [join(q).at(0, 0, legs)]+[box(.14, .12, legs+.1, P('teal2'), P('teal5'), b=.02, skip='du').at(x, .02) for x in (-w*.36, w*.36)]
    return join(q)

def lamp_cage(col='glowO'):
    return join([lathe([(.245, 0), (.245, .07), (.19, .12)], 4, [P('teal1'), P('teal4')], 45, 405, smooth=False).at(0, .05, .42), quad([(-.17, .22, .42), (.17, .22, .42), (.17, -.12, .42), (-.17, -.12, .42)], P('teal1')), quad([(-.13, -.08, .54), (.13, -.08, .54), (.13, .18, .54), (-.13, .18, .54)], P('teal4')), lathe([(.02, .02), (.14, .08), (.13, .42)], 6, G(col)).at(0, .09), *[box(.03, .03, .44, P('teal1'), b=0, skip='uk').at(x, -.08) for x in (-.13, .13)]])

def post(h, s, body='teal2', edge='teal5', cap='rust2', base=True, wall=False):
    if wall: return join([box(s, s, h, P(body), P(edge), b=.05, skip='dku').at(0, -s/2), box(s+.16, s+.1, .22, P(cap), P('rust3'), b=.05, skip='k').at(0, -s/2-.08, h-.03), box(s+.24, s+.1, .5, T('hazard'), P('amber'), b=.04, skip='dk', top=P(cap)).at(0, -s/2-.12)])
    q = [box(s, s, h, P(body), P(edge), b=.05, skip='d').at(0, -s/2), box(s+.16, s+.16, .22, P(cap), P('rust3'), b=.05, skip='').at(0, -s/2-.08, h-.03)]
    if base: q.append(box(s+.24, s+.24, .5, T('hazard'), P('amber'), b=.04, skip='d', top=P(cap)).at(0, -s/2-.12))
    return join(q)

def pipe(path, r, kind='pipeR', seg=10, flange=0, cap=True, fl='rust1', shift=0.0):
    q = [tube(path, r, seg, T(kind, shift), cap=cap, capskin=P(fl))]; p = np.asarray(path, float)
    if flange:
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); n = max(1, int(round(d[-1]/flange)))
        for k in range(n+1):
            s = min(d[-1]-.045, max(.045, d[-1]*k/n)); i = min(len(p)-2, int(np.searchsorted(d, s, 'right')-1)); u = p[i+1]-p[i]; u = u/np.linalg.norm(u); c = p[i]+u*(s-d[i])
            q.append(tube([c-u*.06, c+u*.06], r*1.2, seg, P(fl), cap=True, smooth=False, capskin=P('rust3')))
    return join(q)

def link(L=1.0, W=.6, r=.09, skin=None, n=4, seg=6, broken=False):
    """一节链环，长轴沿 z，平面在 xz。broken=True 缺口在上端。"""
    a = (W/2-r); h = L/2-W/2; pts = []
    for k in range(n+1): t = math.pi*k/n; pts.append((a*math.cos(t), 0, h+a*math.sin(t)))
    for k in range(n+1): t = math.pi+math.pi*k/n; pts.append((a*math.cos(t), 0, -h+a*math.sin(t)))
    if not broken: return tube(pts, r, seg, skin or P('steel'), closed=True)
    m = n//2; p = pts[m+1:]+pts[:m]; p[-1] = (p[-1][0]+.1*W, .22*W, p[-1][2]+.12*W); p[0] = (p[0][0]-.05*W, -.16*W, p[0][2]+.2*W)
    return tube(p, [r]*(len(p)), seg, skin or P('steel'), cap=True, capskin=P('coral'))

def chain(a, b, drop, L=.95, W=.58, r=.085, skin=None, seg=5, end=False, n=4):
    """从 a 到 b 的链子，逐节互穿 90 度。end=True 末节断口。"""
    p = sag(a, b, drop, 48); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); pitch = L-2.05*r; k = max(1, int(d[-1]/pitch)); q = []
    for i in range(k):
        s = (i+.5)*pitch; c = np.array([np.interp(s, d, p[:, j]) for j in range(3)]); e = np.array([np.interp(min(d[-1], s+.1), d, p[:, j]) for j in range(3)]); u = e-c; u /= np.linalg.norm(u)+1e-9
        x = np.cross((0, 0, 1.) if abs(u[2]) < .95 else (1., 0, 0), u); x /= np.linalg.norm(x); y = np.cross(u, x); t = math.pi/2*(i % 2)+.2; x2 = x*math.cos(t)+y*math.sin(t); y2 = np.cross(u, x2)
        M = np.eye(4); M[:3, 0] = x2; M[:3, 1] = y2; M[:3, 2] = u; M[:3, 3] = c; q.append(link(L, W, r, skin, n, seg, end and i == k-1).xf(M))
    return join(q)

def wheel(r=.45, col='coral'):
    p = [(r*math.cos(t), 0, r*math.sin(t)) for t in np.linspace(0, 2*math.pi, 10, endpoint=False)]
    return join([tube(p, r*.13, 4, P(col), closed=True), tube([(0, .26, 0), (0, -.12, 0)], r*.2, 6, P('steel'), cap=True)]+[box(r*.14, r*.14, r*1.8, P(col), b=0, base=False, skip='ud').at(ry=q) for q in (0, 60, 120)])

def coil(R_, r, col, strap='cream4', n=11):
    """一盘扎好的数据线：两圈粗环、两道扎带，平放在 xy 面。"""
    ring = lambda q, k: [(q*math.cos(t), q*math.sin(t), .05*q*math.sin(2*t)) for t in np.linspace(0, 2*math.pi, k, endpoint=False)]
    return join([tube(ring(R_, n), r, 4, P(col), closed=True), tube(ring(R_-r*1.55, n-2), r*.72, 3, P(col), closed=True).at(0, 0, r*.35)]+[box(r*3.9, .16, r*2.5, P(strap), b=0, base=False, skip='').at(R_-r*.7, 0, 0).at(rz=a) for a in (35, 200)])

def rest(p, z=0.0, sink=.03):
    """把零件竖直放到 z 高度上，最低点略微陷进去。"""
    return p.at(0, 0, z-p.v[:, 2].min()-sink)

def drop(p, under=(), z=0.0, sink=.025):
    """竖直往下放，碰到地面或者 under 里的零件就停：从两边的顶点互相打射线，取最先碰上的高度。"""
    from mathutils.bvhtree import BVHTree
    dz = z-p.v[:, 2].min()
    if len(under):
        U = join(list(under)); pts = lambda q: np.concatenate([q.v, q.v[q.f].mean(1)]).tolist(); A_, B_ = (BVHTree.FromPolygons(q.v.tolist(), q.f.tolist(), all_triangles=True) for q in (U, p))
        for x, y, h in pts(p): c = A_.ray_cast((x, y, 90), (0, 0, -1))[0]; dz = dz if c is None else max(dz, c[2]-h)
        for x, y, h in pts(U): c = B_.ray_cast((x, y, -90), (0, 0, 1))[0]; dz = dz if c is None else max(dz, h-c[2])
    return p.at(0, 0, dz-sink)

def heap(rng, n, w, d, h, s=(.45, .8), names=None):
    """一小堆图标：逐个往下落，压着谁就搁在谁身上。"""
    q = []
    for i in range(n):
        nm = rng.choice(names or list(tex.ICON)); k = rng.uniform(*s); x = rng.gauss(0, .33)*w; x = max(-w/2, min(w/2, x)); y = rng.uniform(0, d)
        q.append(drop(icon3(nm, k, .13).at(x, y, 0, rng.uniform(-35, 35), rng.uniform(-80, -48), rng.uniform(-30, 30)), q))
    return join(q)

def cable(pts, r, col, seg=5, n=None, sway=None, cap=False):
    p = spline(pts, n or max(4, len(pts)*3)); return tube(p, r, seg, P(col), cap=cap, g=None if sway is None else np.linspace(0, 1, len(p))**1.6*sway)

def plug(kind, s=1.0):
    """线头：usb / rca / rj45 / din / jack，沿 -z 方向伸出，挂点在原点。"""
    if kind == 'usb': q = [box(.2, .11, .3, P('cream4'), P('white'), b=.025, base=False, skip='').at(0, 0, -.15), box(.15, .07, .2, P('steelL'), P('white'), b=0, base=False, skip='u').at(0, 0, -.4)]
    elif kind == 'rj45': q = [box(.19, .16, .34, P('skyL'), P('white'), b=.02, base=False, skip='').at(0, 0, -.17), box(.05, .05, .2, P('sky'), b=0, base=False, skip='').at(0, -.1, -.14)]
    elif kind == 'din': q = [tube([(0, 0, 0), (0, 0, -.26)], [.09, .12], 8, P('slate0'), cap=True), tube([(0, 0, -.26), (0, 0, -.42)], .09, 8, P('steelL'), cap=True)]
    else: c = {'rcaR': 'coral', 'rcaY': 'yellow', 'rcaW': 'cream4', 'jack': 'grn2'}[kind]; q = [tube([(0, 0, 0), (0, 0, -.1), (0, 0, -.3)], [.045, .1, .1], 7, P(c), cap=True), tube([(0, 0, -.3), (0, 0, -.44)], .05, 6, P('fold1'), cap=True)]
    return join(q).at(s=s)
PLUGS = ['usb', 'rj45', 'din', 'rcaR', 'rcaY', 'rcaW', 'jack']

# ───────────────────────── 一区：压缩方块、文件夹、传送带 ─────────────────────────
HUE_EDGE = ['skyL', 'fold2', 'pinkL', 'grn3', 'cream4', 'rust3', 'violetL', 'teal5']
HUE_ICON = [['mail', 'cloud', 'wifi', 'doc'], ['folder', 'bell', 'star', 'clock'], ['heart', 'bag', 'cry', 'music'], ['chat', 'call', 'lock', 'pad'], ['cal', 'cam', 'gear', 'cursor'], ['book', 'play', 'brk', 'pin'], ['bolt', 'photo', 'link', 'ques'], ['trash', 'gear', 'batt', 'shock']]
def bale(rng, w, d, h, hue, back=False, prot=1.2, strap=.55, lo=False, bot=False):
    fu, fv = min(1, w/2.6), min(1, h/2.6); u, v = rng.uniform(0, 1-fu), rng.uniform(0, 1-fv); sk = B(f'b{hue}'); f = crop(sk, u, v, u+fu, v+fv); f.flip = rng.random() < .5; du = min(1, d/2.6)
    q = [box(w, d, h, crop(sk, 0, v, du, v+fv), P(HUE_EDGE[hue]), b=.075, skip=('' if bot else 'd') if back else 'dk', front=f, top=crop(sk, u, 0, u+fu, du))]
    if rng.random() < strap:
        c = rng.choice(['teal0', 'rust1', 'teal1'])
        for x in (-w*.27, w*.27): q += [box(.13, .1, h+.03, P(c), b=0, skip='dku').at(x, -.035), quad([(x-.065, -.035, h+.03), (x+.065, -.035, h+.03), (x+.065, d*.96, h+.03), (x-.065, d*.96, h+.03)], P(c)), box(.2, .06, .16, P('steelL'), b=0, skip='k').at(x, -.075, h*.55)]
    if not lo:
        for _ in range(int(prot)+(rng.random() < prot % 1)):
            x, z = rng.uniform(-w*.34, w*.34), rng.uniform(h*.22, h*.78)
            if rng.random() < .68: s = rng.uniform(.5, .82); q.append(icon3(rng.choice(HUE_ICON[hue]), s, .2, back=False).at(x, .07, z, rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(-28, 28)))
            else: s = rng.uniform(.85, 1.25); q.append(panel(J(f'win{rng.randrange(4)}'), s, s*.72, .22, 'slate2', .02, False).at(0, 0, -s*.36).at(x, -.13, z, rng.uniform(-10, 10), rng.uniform(-10, 10), rng.uniform(-24, 24)))
    return join(q)

FOLD = [('fold1', 'fold2', 0), ('fold1', 'fold2', 0), ('fold2', 'cream4', 5), ('cream2', 'cream4', 1), ('sky', 'skyL', 2), ('mint', 'mintL', 3), ('coral', 'coralL', 4), ('teal4', 'teal6', 1)]
def folder(rng, w, d, t, tab=None, k=None, lite=False, sides='', bot=True, lip=''):
    """躺着的大文件夹：上下封皮夹一叠纸，前沿伸出标签。lite 是压在山里、只露前沿的省面版。"""
    if lite:
        c, e, ti = FOLD[k if k is not None else rng.randrange(len(FOLD))]; cv = .085; sk, E = P(c), P(e); sh = rng.random(); h = t-.02; bz = .035
        q = [box(w, d, cv, sk, b=0, skip='ku!' if bot else 'kud!'), quad([(-w/2+.05, .1, cv), (w/2-.05, .1, cv), (w/2-.05, .1, t-cv), (-w/2+.05, .1, t-cv)], PAPER(sh)), quad([(-w/2, -.02, t-cv), (w/2, -.02, t-cv), (w/2, -.02, t-bz), (-w/2, -.02, t-bz)], sk)]
        for s_ in (-1, 1): x = s_*w/2; o = slice(None, None, s_); q += [quad([(x, -.02, t-cv), (x, d, t-cv), (x, d, t), (x, bz-.02, t)][o], sk), quad([(x, -.02, t-cv), (x, bz-.02, t), (x, -.02, t-bz), (x, -.02, t-bz)][::s_] if s_ > 0 else [(x, -.02, t-cv), (x, -.02, t-bz), (x, bz-.02, t), (x, bz-.02, t)], sk)]      # 封皮端头：斜口也封上
        if 'l' in lip: q.append(quad([(-w/2, 0, cv), (w/2, 0, cv), (w/2, .1, cv), (-w/2, .1, cv)], sk))              # 俯视能看见的下封皮、仰视能看见的上封皮
        if 'u' in lip: q.append(quad([(-w/2, .1, t-cv), (w/2, .1, t-cv), (w/2, -.02, t-cv), (-w/2, -.02, t-cv)], sk))
        for c_, x in (('l', -w/2+.05), ('r', w/2-.05)):
            if c_ in sides: a, b = (d, .1) if c_ == 'l' else (.1, d); q.append(quad([(x, a, cv), (x, b, cv), (x, b, t-cv), (x, a, t-cv)], PAPER(sh+.4)))
        q += [quad([(-w/2, -.02, t-bz), (w/2, -.02, t-bz), (w/2, bz-.02, t), (-w/2, bz-.02, t)], E), quad([(-w/2, bz-.02, t), (w/2, bz-.02, t), (w/2, d, t), (-w/2, d, t)], sk)]
        if tab is not None: x = rng.uniform(-w*.3, w*.3); q.append(box(1.35, .09, .38, sk, b=0, skip='', front=B(f'tab{tab}')).at(x, -.11, t-.43 if t > .55 else t-.40, 0, rng.uniform(-5, 5)))
        return join(q)
    c, e, ti = FOLD[k if k is not None else rng.randrange(len(FOLD))]; cv = .075; sk = P(c); E = P(e); sh = rng.random()
    q = [box(w, d, cv, sk, E, b=.022, skip='k!'), box(w-.16, d-.1, t-2*cv, PAPER(sh), PAPER(sh), b=0, skip='dku!').at(0, .1, cv), box(w, d, cv, sk, E, b=.022, skip='k!').at(0, -.02, t-cv)]
    if tab is not None:
        x = rng.uniform(-w*.3, w*.3); tw = 1.35; q.append(box(tw, .07, .38, sk, E, b=.02, skip='k!', front=B(f'tab{tab}')).at(x, -.1, t-.43 if t > .55 else t-.40, 0, rng.uniform(-5, 5)))
    return join(q)

def big_folder(i, w=3.0, t=.3):
    h = w*400/512; k = [('fold1', 'fold2'), ('sky', 'skyL'), ('grn2', 'grn3'), ('coral', 'coralL')][i]; th = h*.12
    p = [(-w/2, .0), (w/2, 0), (w/2, h-th), (w/2-.1, h-th+.06), (-w*.05, h-th+.02), (-w*.1, h), (-w/2+.12, h), (-w/2, h-.1)]
    body = plate(p, t, B(f'fold{i}'), P(k[0]), P(k[0])); back = plate([(-w/2+.05, .1), (w/2-.05, .1), (w/2-.05, h-th*.2), (-w/2+.05, h-th*.2)], .1, P('cream4'), P('cream3'), P('cream3')).at(0, .12)
    return join([body, back])

def conveyor(p0, p1, w=1.5, legs=None, hang=None, rail=True, guard='rust2'):
    """传送带段，p0→p1 是带面中线（世界或局部坐标）。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); u = p1-p0; L = np.linalg.norm(u); u /= L; s = np.cross(u, (0, 0, 1.)); s /= np.linalg.norm(s); n = np.cross(s, u)
    M = np.eye(4); M[:3, 0] = u; M[:3, 1] = np.cross(n, u); M[:3, 2] = n; M[:3, 3] = p0; q = []
    q.append(quad([(0, -w/2+.12, 0), (L, -w/2+.12, 0), (L, w/2-.12, 0), (0, w/2-.12, 0)], T('belt')))
    q.append(quad([(0, w/2-.12, -.34), (L, w/2-.12, -.34), (L, -w/2+.12, -.34), (0, -w/2+.12, -.34)], P('teal0')))
    for y, f in ((-w/2, 1), (w/2-.14, -1)): q.append(box(L, .14, .46, P(guard), P('rust3'), b=.03, skip='').at(L/2, y, -.36))
    for x, a in ((0, 90), (L, -90)):
        q.append(tube([(x, -w/2+.1, -.16), (x, w/2-.1, -.16)], .17, 8, P('steel'), cap=False))
    for k in range(1, int(L/2.4)): q.append(box(.1, .05, .1, P('steelL'), b=0, skip='k').at(k*2.4, -w/2-.05, -.18)); q.append(box(.1, .05, .1, P('steelL'), b=0, skip='f').at(k*2.4, w/2, -.18))
    r = [join(q).xf(M)]
    if legs is not None:                                     # 落地支架
        m = max(2, int(L/3.4)+1)
        for k in range(m):
            c = p0+u*(L*(k+.5)/m)
            for e in (-1, 1): a = c+s*e*(w/2-.1); r.append(box(.14, .14, a[2]-.34-legs, P('teal2'), P('teal5'), b=.02, skip='ud').at(a[0], a[1]-.07, legs)); r.append(box(.3, .3, .08, P('teal1'), P('teal4'), b=.02, skip='d').at(a[0], a[1]-.15, legs))
            a, b = c-s*(w/2-.1), c+s*(w/2-.1); r.append(tube([(a[0], a[1], (a[2]+legs)*.45), (b[0], b[1], (b[2]+legs)*.45)], .04, 4, P('teal3')))
    return join(r)

def truss(p0, p1, w=1.3, h=1.2, col='teal2', edge='teal4', step=1.6):
    """高架下面的桁架。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); u = p1-p0; L = np.linalg.norm(u); u /= L; s = np.cross(u, (0, 0, 1.)); s /= np.linalg.norm(s); dn = np.array([0, 0, -h]); q = []
    for e in (-1, 1): a = p0+s*e*w/2+dn; q.append(tube([a, a+u*L], .07, 4, P(col), smooth=False))
    n = max(1, int(L/step))
    for k in range(n):
        a, b = p0+u*L*k/n, p0+u*L*(k+1)/n
        for e in (-1, 1): q.append(tube([a+s*e*w/2+(dn if k % 2 else 0), b+s*e*w/2+(0 if k % 2 else dn)], .045, 4, P(edge), smooth=False))
        if k % 2: q.append(tube([a-s*w/2+dn, a+s*w/2+dn], .045, 4, P(edge), smooth=False))
    return join(q)

def chute(rng):
    """墙上的投递口：斜罩、滑板和一堆掉出来的图标。宽 3.4。"""
    q = [box(3.2, .5, 2.2, T('metal', rng.random()), P('teal5'), b=.06, skip='dkf').at(0, .35, 2.1)]
    for x in (-1.45, 1.45): q.append(box(.28, .75, 2.3, P('rust2'), P('rust3'), b=.05, skip='k').at(x, .1, 2.05))
    q += [box(3.2, .8, .3, T('hazard'), P('amber'), b=.05, skip='k').at(0, .02, 4.25), quad([(-1.3, .16, 2.15), (1.3, .16, 2.15), (1.3, .7, 4.25), (-1.3, .7, 4.25)], P('steel')), quad([(-1.3, .85, 2.0), (1.3, .85, 2.0), (1.3, .85, 4.3), (-1.3, .85, 4.3)], P('black'))]
    q += [box(3.4, .55, .24, P('steelL'), P('white'), b=.04, skip='k').at(0, .0, 1.92), box(2.9, .85, 1.95, T('corr', rng.random()), P('teal5'), b=.05, skip='dk').at(0, .3)]
    q += [quad([(-1.2+k*.8, .62-.0, 4.02), (-1.2+k*.8+.55, .62, 4.02), (-1.2+k*.8+.55, .66, 4.16), (-1.2+k*.8, .66, 4.16)], G('glowO')) for k in range(3)]
    q.append(heap(rng, 7, 2.4, .5, .5).at(0, .05)); q += [icon3(rng.choice(['mail', 'heart', 'chat', 'photo', 'cry']), .62, .14).at(0, 0, 0, 0, 0, rng.uniform(-40, 40)).at(rx=-14.4).at(rng.uniform(-.8, .8), .16+.257*(.4+.6*k)+.02, 2.55+.6*k) for k in range(2)]       # 贴着滑板往下溜
    return join(q)

def shutter(w, h, rng, sg=None):
    q = [box(w-.5, .2, h-.6, T('corr', rng.random()), P('teal5'), b=.02, skip='dk').at(0, .3), box(w, .7, .62, T('metal', rng.random()), P('teal5'), b=.05, skip='k').at(0, .05, h-.6), box(w-.6, .3, .2, T('hazard'), P('amber'), b=.03, skip='dk').at(0, .22)]
    for x in (-w/2+.17, w/2-.17): q.append(box(.34, .6, h, P('teal2'), P('teal5'), b=.05, skip='dk').at(x, .08))
    if sg: q.append(sign(sg, min(w-1.1, 2.6), rng.random(), light=False).at(0, .2, h*.45))
    q.append(lamp_cage('glowO').at(0, .02, h-.78)); return join(q)

# ───────────────────────── 三区：显像管、主机、手机 ─────────────────────────
CRTS = ['crt_nosig', 'crt_off', 'crt_disk', 'crt_three', 'crt_smile', 'crt_load', 'crt_term', 'crt_blue', 'crt_bars', 'crt_snow', 'crt_snow2', 'crt_test', 'crt_pong', 'crt_fish', 'crt_wave', 'crt_mail']
BODY = [('cream2', 'cream4'), ('cream1', 'cream3'), ('teal4', 'teal6'), ('rust2', 'rust4'), ('slate1', 'slate3'), ('coral', 'coralL'), ('mint', 'mintL'), ('cream2', 'cream4')]
def crt(w, scr, col, rnd=0.0, ant=False, deep=True, side=True, on=True, lo=False):
    b, e = BODY[col % len(BODY)]; H = .82*w; k = P(b); E = P(e); sw, sh = .655*w, .50*w*.98; cx, cz = (-.10*w if side else 0), H*(.54 if side else .57); x0, x1, z0, z1 = cx-sw/2, cx+sw/2, cz-sh/2, cz+sh/2; bv = .05*w; r = .05*w
    q = [box(w, .46*w, H, k, E, b=bv, skip='Fk')]; X0, X1, Z0, Z1 = -w/2+bv, w/2-bv, bv, H-bv
    for p in ([(X0, 0, Z0), (X1, 0, Z0), (x1, 0, z0), (x0, 0, z0)], [(x1, 0, z0), (X1, 0, Z0), (X1, 0, Z1), (x1, 0, z1)], [(x0, 0, z1), (x1, 0, z1), (X1, 0, Z1), (X0, 0, Z1)], [(X0, 0, Z0), (x0, 0, z0), (x0, 0, z1), (X0, 0, Z1)]): q.append(quad(p, k))
    q += [quad(p, P('ink')) for p in ([(x0, 0, z0), (x1, 0, z0), (x1, r, z0), (x0, r, z0)], [(x1, 0, z0), (x1, 0, z1), (x1, r, z1), (x1, r, z0)], [(x1, 0, z1), (x0, 0, z1), (x0, r, z1), (x1, r, z1)], [(x0, 0, z1), (x0, 0, z0), (x0, r, z0), (x0, r, z1)])]
    q.append(gridquad([(x0, r, z0), (x1, r, z0), (x1, r, z1), (x0, r, z1)], S(scr) if on else P('teal0'), 3, 2 if not lo else 1, True, .045*w, b=rnd))
    kx = w*.375 if side else 0
    if lo:
        if side: q += [box(.10*w, .05*w, .10*w, P(c), b=0, skip='kd').at(kx, -.045*w, H*z) for c, z in ((e, .70), ('rust2', .50))]+[quad([(kx-.07*w, -.012*w, H*.16), (kx+.07*w, -.012*w, H*.16), (kx+.07*w, -.012*w, H*.36), (kx-.07*w, -.012*w, H*.36)], P('ink'))]
        else: q.append(box(.30*w, .035*w, .05*w, P('ink'), b=0, skip='kd').at(0, -.03*w, H*.10))
    elif side: q += [box(.10*w, .05*w, .10*w, E, b=0, skip='k').at(kx, -.045*w, H*.70), box(.10*w, .05*w, .10*w, P('rust2'), b=0, skip='k').at(kx, -.045*w, H*.50)]+[box(.12*w, .012*w, .018*w, P('ink'), b=0, skip='kud').at(kx, -.01*w, H*(.18+.07*j)) for j in range(3)]
    else: q += [box(.05*w, .04*w, .05*w, P(c), b=0, skip='k').at((j-1)*.12*w, -.035*w, H*.10) for j, c in enumerate(('coral', 'grn2', 'cream4'))]
    if deep:
        t = .30; a = [(-w/2+bv, .46*w, 0), (w/2-bv, .46*w, 0), (w/2-bv, .46*w, H-bv), (-w/2+bv, .46*w, H-bv)]; c = [(-w*t, .86*w, .06*w), (w*t, .86*w, .06*w), (w*t, .86*w, H*.8), (-w*t, .86*w, H*.8)]
        q += [quad([a[1], c[1], c[2], a[2]], k), quad([c[0], a[0], a[3], c[3]], k), quad([a[3], a[2], c[2], c[3]], k), quad([c[1], c[0], c[3], c[2]], J('crtback'))]
    if ant: q += [tube([(0, .25*w, H), (sx*.36*w, .2*w, H+.62*w)], [.014*w, .009*w], 4, P('steelL')) for sx in (-1, 1)]+[box(.2*w, .16*w, .07*w, P('slate0'), b=0, skip='d').at(0, .17*w, H)]
    return join(q)

def reel(r, t=.07):
    a = [(r*math.cos(k*math.pi/5), r*math.sin(k*math.pi/5)) for k in range(10)]; return plate(a, t, J('reel'), P('steel'))

def mainframe(kind, c, w=1.7, h=2.4, d=.85, reels=True, back=False, fine=True):
    bd, ed = {'t': ('teal4', 'teal6'), 'c': ('cream2', 'cream4'), 'o': ('rust3', 'rust4')}[c]; q = [box(w, d, h, P(bd), P(ed), b=.05, skip='d' if back else 'dk', front=J(f'mf{kind}_{c}') if w > .5*h else crop(J(f'mf{kind}_{c}'), 0, 0, max(.12, w/h/.70), 1))]
    if w <= .5*h: return q[0]                                # 墙角挤出来的窄柜：只取面板的一截，不压扁
    if not fine: return q[0]
    if kind == 'r' and reels: q += [reel(.185*w).at(sx*.219*w, -.005, .75*h, 0, 0, 25*sx) for sx in (-1, 1)]
    if kind == 'p': q += [tube([((k-1.5)*.219*w, 0, .335*h), ((k-1.5)*.219*w, -.07, .335*h)], [.075*w, .06*w], 7, P('cream4'), cap=True) for k in range(4)]
    if kind == 'd': q += [box(.3*w, .08, .04, P('steelL'), P('white'), b=0, skip='k').at(-.1*w, -.07, h*(.79-.232*k)) for k in range(4)]
    return join(q)

def pctower(i, h=1.5): w = h*176/368; b, e = [('cream2', 'cream4'), ('cream1', 'cream3'), ('teal4', 'teal6')][i % 3]; return box(w, h*.95, h, P(b), P(e), b=.03, skip='d', front=J(f'pc{i % 3}'))
def keyboard(i, w=1.3): return box(w, w*.35, .1, P('cream2' if i % 2 == 0 else 'slate1'), P('cream4' if i % 2 == 0 else 'slate3'), b=.02, skip='d', top=J(f'kb{i % 2}'))

PHC = [('pink', 'pinkL'), ('sky', 'skyL'), ('slate2', 'slate4'), ('coral', 'coralL'), ('mint', 'mintL'), ('violet', 'violetL')]
def flip_phone(i, msg, w=1.05, rnd=0.0, tilt=16):
    c, e = PHC[i % 6]; h = w*1.44; t = .17; low = box(w, t, h, P(c), P(e), b=.05, skip='k', front=crop(J(f'key{i % 6}'), .02, .02, .98, .98))
    up = join([box(w, t, h, P(c), P(e), b=.05, skip=''), quad([(-w*.40, -.012, h*.14), (w*.40, -.012, h*.14), (w*.40, -.012, h*.14+w*.8*176/136*.97), (-w*.40, -.012, h*.14+w*.8*176/136*.97)], S(f'ph{msg % 16}'), b=rnd), box(w*.3, .03, .05, P('ink'), b=0, skip='k').at(0, -.02, h*.93)]).at(rx=tilt).at(0, 0, .1)
    return join([low.at(0, 0, 0), tube([(-w*.44, t*.4, .02), (w*.44, t*.4, .02)], .11, 8, P(e), cap=True).at(0, 0, h+.02), up.at(0, 0, h+.02), tube([(w*.38, .05, 0), (w*.38, .05, .34)], .045, 5, P('slate0'), cap=True).at(0, 0, 2*h+.02) if i % 3 == 0 else None])

def shelf(rng, w=3.2, h=4.6, d=.85):
    q = [box(.12, d, h, P('teal2'), P('teal5'), b=.02, skip='dk').at(x) for x in (-w/2+.06, w/2-.06)]; z = .12; q.append(quad([(-w/2, d-.02, 0), (w/2, d-.02, 0), (w/2, d-.02, h), (-w/2, d-.02, h)], P('teal0')))
    while z < h-.9:
        q.append(box(w-.1, d, .1, P('teal3'), P('teal5'), b=.02, skip='k').at(0, .0, z)); lv = rng.choice([1.05, 1.25, 1.5]); x = -w/2+.2
        while x < w/2-.4:
            k = rng.random(); lim = w/2-.13-x
            if k < .42: t = min(lv-.15, rng.uniform(.8, 1.2), lim*368/176); ww = t*176/368; q.append(box(ww, d*.8, t, P('cream3'), b=0, skip='dk', front=J(f'pc{rng.randrange(3)}')).at(x+ww/2, .06, z+.1)); x += ww+.05
            elif k < .62: ww = min(lim, rng.uniform(.5, .8)); n = rng.randint(2, 5); q += [box(ww, d*.7, .1, P(rng.choice(['cream3', 'slate2', 'coral', 'sky', 'fold1', 'mint'])), P('cream4'), b=0, skip='dk').at(x+ww/2, .08, z+.1+j*.105) for j in range(n)]; x += ww+.08
            elif k < .85: ww = min(lv*.62, .72, lim*.82); q.append(crt(ww/.82, rng.choice(CRTS), rng.randrange(8), rng.random(), deep=False, side=False, lo=True).at(x+ww/.82/2, .05, z+.1)); x += ww/.82+.06
            else: x += rng.uniform(.2, .5)
        z += lv
    q.append(box(w, d+.05, .12, P('teal3'), P('teal5'), b=.03, skip='k').at(0, -.02, h-.12)); return join(q)

# ───────────────────────── 交互件 ─────────────────────────
def lever_base(sg, rnd):
    q = [box(.9, .7, .95, P('teal2'), P('teal5'), b=.05, skip='d', top=P('teal1')).at(0, -.05), box(1.06, .86, .16, T('hazard'), P('amber'), b=.03, skip='d').at(0, -.13), box(.18, .5, .07, P('black'), P('steel'), b=0, skip='d').at(0, .05, .95), box(.5, .03, .3, P('steelL'), P('white'), b=0, skip='k', front=S('led')).at(0, -.08, .5)]
    q += [box(.12, .12, 1.5, P('teal2'), P('teal5'), b=.02, skip='du').at(0, .62, .6), sign(sg, 1.5, rnd, light=False).at(0, .56, 1.95), box(.3, .3, .12, P('rust2'), P('rust3'), b=.03, skip='').at(0, .53, 2.72), lathe([(.13, 0), (.13, .14), (.02, .24)], 7, G('glowO')).at(0, .68, 2.84)]
    return join(q)
def lever_arm(): return join([tube([(0, 0, 0), (0, 0, .78)], .045, 6, P('steelL')), lathe([(.0, 0), (.1, .03), (.14, .13), (.1, .23), (.0, .27)], 9, P('red')).at(0, 0, .72), box(.16, .16, .16, P('steel'), P('steelL'), b=.03, base=False, skip='')])

def terminal(scr, rnd):
    q = [box(1.0, .75, .22, T('hazard'), P('amber'), b=.03, skip='d', top=P('teal1')), box(.66, .5, .74, P('cream1'), P('cream3'), b=.05, skip='du').at(0, .12, .2), box(1.1, .62, .12, P('cream2'), P('cream4'), b=.04, skip='').at(0, -.02, .92), keyboard(0, .86).at(0, -.05, 1.03, 0, -6), crt(1.12, scr, 0, rnd, True, True, False).at(0, .22, 1.04, 0, 6)]
    q += [tube(elbow([(.45, .7, .6), (.85, .9, .5), (.9, .9, 0)], .2, 3), .05, 5, P('grn1')), box(.12, .04, .12, G('glowG'), b=0, skip='k').at(.3, .08, .6)]
    return join(q)

def beacon():
    """服务器小灯塔，信标。高 4.6。"""
    q = [lathe([(1.12, 0), (1.12, .18), (.95, .3)], 8, [P('teal2'), P('teal5')], smooth=False), disc(.95, .3, 8, P('teal3'))]; z = .3
    for i, (s, h) in enumerate(((1.02, 1.0), (.88, .95), (.74, .9))):
        q += [box(s, s, h, T('rack', .13*i), P('teal5'), b=.04, skip='d', top=P('teal2')).at(0, -s/2).at(0, 0, z, 18*i)]; q += [box(s*.8, .02, .05, G('glowG'), b=0, skip='kud').at(0, -s/2-.015, h*.5).at(0, 0, z, 18*i+90*j) for j in range(4)]; z += h
    q += [lathe([(.3, 0), (.62, .05), (.62, .14), (.3, .16)], 8, P('rust2'), smooth=False).at(0, 0, z), lathe([(.27, 0), (.34, .14), (.34, .5), (.27, .64)], 8, G('glowG')).at(0, 0, z+.16), lathe([(.52, 0), (.5, .08), (.06, .5), (.03, .85)], 8, P('rust2'), smooth=False).at(0, 0, z+.8), disc(.52, z+.8, 8, P('rust1'), up=False)]
    q += [box(.045, .045, .64, P('teal1'), b=0, skip='ud').at(.44*math.cos(a), .44*math.sin(a)-.02, z+.16) for a in np.arange(4)*math.pi/2+.4]
    return join(q)

def note_stand(kind=0):
    """字条的载体：矮支架上夹着一张没发出去的纸。"""
    q = [box(.5, .4, .07, P('teal2'), P('teal5'), b=.02, skip='d').at(0, -.2), box(.07, .07, .95, P('teal2'), P('teal5'), b=0, skip='ud').at(0, 0, .05)]
    q += [box(.62, .05, .8, P('rust2'), P('rust3'), b=.02, skip='').at(0, -.03).at(0, 0, .86, 0, -14), quad([(-.25, -.05, .05), (.25, -.05, .05), (.25, -.05, .71), (-.25, -.05, .71)], B(f'page{kind % 6}')).at(0, 0, .86, 0, -14), box(.18, .06, .1, P('steelL'), P('white'), b=.015, skip='k').at(0, -.08, .72).at(0, 0, .86, 0, -14)]
    return join(q)

def gate_bars(w, h, col='rust2', edge='rust3', n=None, sg=None, rnd=0.0):
    """竖栅门（看得见后面）。底在 z=0，厚 .3，居中于 y=0。"""
    n = n or int(w/.62); q = [box(w, .24, .3, P(col), P(edge), b=.04, skip='').at(0, -.12, z) for z in (.12, h*.52, h-.34)]
    q += [box(.13, .13, h, P('teal1'), P('teal4'), b=.025, skip='d').at(-w/2+w*(k+.5)/n, -.065) for k in range(n)]+[box(.16, .3, h+.06, P(col), P(edge), b=.03, skip='d').at(x, -.15) for x in (-w/2+.08, w/2-.08)]
    if sg: q += [sign(sg, min(w*.62, 3.2), rnd, light=False).at(0, -.3, h*.52-.1)]
    return join(q)

def gate_solid(w, h, sg, rnd, back=None):
    """横板闸门，两面都能看。"""
    q = []; n = 4; ph = h/n
    for k in range(n): q.append(box(w, .34, ph-.05, T('corr' if k % 2 else 'metal', .17*k), P('teal5'), b=.05, skip='', top=P('teal3')).at(0, -.17, k*ph))
    q.append(box(w-.12, .2, h-.16, P('teal0'), b=0, skip='du').at(0, -.10, .05)); q.append(box(w+.02, .4, .34, T('hazard'), P('amber'), b=.04, skip='d').at(0, -.2, 0)); q.append(sign(sg, min(w*.6, 3.4), rnd, light=False).at(0, -.32, h*.44)); q.append(sign(back or sg, min(w*.6, 3.4), rnd*.7+.1, light=False).at(0, -.32, h*.44).at(rz=180)); return join(q)

def boom(w, scr, rnd):
    """断桥口的道闸杆：原点在左端转轴，杆沿 +x。"""
    q = [box(w, .18, .22, T('hazard'), P('amber'), b=.03, skip='').at(w/2, -.09, .82), box(w-.4, .1, .12, P('cream3'), P('cream4'), b=.02, skip='').at(w/2, -.05, .38), box(.4, .4, .4, P('teal2'), P('teal5'), b=.05, base=False, skip='').at(0, 0, .92)]
    q += [box(.06, .06, .5, P('cream2'), b=0, skip='ud').at(x, -.03, .4) for x in np.arange(.8, w-.3, 1.1)]; q.append(sign(scr, 1.9, rnd, light=False).at(w/2, -.12, .62)); q.append(sign(scr, 1.9, rnd*.6, light=False).at(0, 0, 0, 180).at(w/2, .12, .62)); q.append(lathe([(.09, 0), (.09, .1), (.01, .18)], 6, G('glowR')).at(w-.2, 0, 1.04)); return join(q)
def boom_post(): return join([box(.5, .5, 1.15, P('teal2'), P('teal5'), b=.05, skip='d').at(0, -.25), box(.62, .62, .2, T('hazard'), P('amber'), b=.03, skip='d').at(0, -.31), lathe([(.13, 0), (.13, .12), (.02, .22)], 7, G('glowR')).at(0, 0, 1.15)])

def deck(L, w, style, rng, stub=None):
    """桥面：沿 +y 从 0 到 L，面在 z=0。style: fixed / restored。"""
    q = []; a, b = (('teal3', 'teal6') if style == 'fixed' else ('grn2', 'grn4')); n = max(1, int(round(L/2)))
    for k in range(n):
        y0, y1 = L*k/n, L*(k+1)/n; sk = FL('zp3' if k % 3 == 1 else 'zp2') if style == 'fixed' else crop(FL('zp0'), 0, .02, .98, .48); X = (-w/2, -w/2+.75, w/2-.75, w/2); q += [quad([(a_, y0, 0), (b_, y0, 0), (b_, y1, 0), (a_, y1, 0)], crop(sk, (a_+w/2)/w, 0, (b_+w/2)/w, 1)) for a_, b_ in zip(X, X[1:])]
        q.append(quad([(-w/2, y1, -.3), (w/2, y1, -.3), (w/2, y0, -.3), (-w/2, y0, -.3)], P('teal1')))
        q.append(box(w-.1, .3, .4, P('teal1'), P('teal3'), b=.03, skip='u').at(0, (y0+y1)/2-.15, -.66))
    for x in (-w/2-.02, w/2+.02): q.append(box(.3, L, .5, P(a), P(b), b=.05, skip='').at(x, 0, -.36))
    q += [box(w, .12, .3, T('hazard'), P('amber'), b=0, skip='u').at(0, y, -.3) for y in (0, L-.12)]
    for x in (-w/2, w/2): q.append(rail(L, .0, 'restored' if style != 'fixed' else 'rust').xf(frame((x, 0, 0) if x > 0 else (x, L, 0), (0, 1 if x > 0 else -1, 0), (1 if x > 0 else -1, 0, 0))))
    return join(q)

def rail(L, y=0.0, style='rust', gap=0.0):
    """沿 x 从 0 到 L 的栏杆，人在 -y 侧。"""
    c, e, t = {'rust': ('rust2', 'rust4', 'rust3'), 'restored': ('grn2', 'grn4', 'grn3'), 'steel': ('teal3', 'teal6', 'teal5')}[style]; n = max(1, int(round(L/2.2))); q = []
    for k in range(n+1):
        x = min(L-.07, max(.07, L*k/n)); q.append(box(.13, .13, 1.08, P(c), P(e), b=.025, skip='d').at(x, y-.065))
    q += [tube([(0, y, 1.06), (L, y, 1.06)], .06, 6, P(t), cap=True), tube([(0, y, .62), (L, y, .62)], .035, 5, P(c)), box(L, .05, .2, P('teal2'), P('teal4'), b=0, skip='d').at(L/2, y-.025, .03)]; return join(q)

def text3d(s, size, depth, face, side, res=3, fat=0.0):
    """字体挤出的立体字，立着，正面朝 -y，居中，底在 z=0。"""
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = bpy.data.fonts.load(tex.FB, check_existing=True); c.size = size; c.extrude = depth/2; c.offset = fat; c.resolution_u = res; c.align_x = 'CENTER'
    o = bpy.data.objects.new('t', c); m = bpy.data.meshes.new_from_object(o); m.calc_loop_triangles(); v = np.array([q.co[:] for q in m.vertices]); f = np.array([t.vertices[:] for t in m.loop_triangles]); nn = np.array([t.normal[:] for t in m.loop_triangles])
    bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(m); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1); v[:, 2] -= v[:, 2].min(); h = v[:, 2].max(); out = []
    fr = np.abs(nn[:, 2]) > .5
    for mask, sk in ((fr, face), (~fr, side)):
        if mask.any(): ff = f[mask]; uv = np.stack([sk.uv(np.full(len(ff), .5), v[ff[:, k], 2]/h) for k in range(3)], 1); out.append(Part(v, ff, uv, sk.m, False))
    return join(out)
