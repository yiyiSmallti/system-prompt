"""住宅。九种户型，每种都按宅地尺寸和一组参数生成；同一户型的几栋在尺寸、镜像、墙面、屋面、院子上都不一样。

宅地架：x 沿街面向右，y 往院子里，z 上；(0,0) 是面对房子时宅地的左前角。
"""
from parts import *


class Body:
    __slots__ = ('r', 'z0', 'z1', 'tex', 'holes', 'open', 'col')


class House:
    def __init__(h, k, **s):
        h.k, h.s = k, s
        x0, y0, x1, y1 = s['lot']
        f = s['front']
        o = {'S': (x0, y0), 'E': (x1, y0), 'N': (x1, y1), 'W': (x0, y1)}[f]
        h.z = s['z']
        h.F = yaw_fr(o[0], o[1], h.z, f)
        h.W, h.D = (x1 - x0, y1 - y0) if f in 'SN' else (y1 - y0, x1 - x0)
        h.m = s.get('mir', 0)
        h.np = s['np']
        h.trim = s.get('trim', 'white')
        h.fr_ = s.get('fr', h.trim)
        h.B = []
        k.lots.append(dict(rect=s['lot'], z=h.z, ground=s.get('ground', 'g_grass'), id=s.get('id', '')))

    # ---- 镜像坐标
    def X(h, x):
        return h.W - x if h.m else x

    def R(h, x0, y0, x1, y1):
        return (h.W - x1, y0, h.W - x0, y1) if h.m else (x0, y0, x1, y1)

    def P(h, x, y, z=0.):
        return h.F.p(h.X(x), y, z)

    def at(h, x, y, z=0., yaw=0.):
        return h.F.at(h.X(x), y, z, -yaw if h.m else yaw)

    def sp(h, x, L, y, z=0.):
        """占 [x, x+L] 这一段的架，x 总从左端起。"""
        return h.F.at(h.W - x - L if h.m else x, y, z)

    def sd(h, s):
        return s.translate(str.maketrans('lr', 'rl')) if h.m else s

    def dir(h, dx, dy):
        return h.F.d(-dx if h.m else dx, dy, 0)[:2]

    def prop(h, id, x, y, dx=0., dy=-1., z=0., scale=1.):
        h.k.prop(id, h.P(x, y, z), h.dir(dx, dy), scale)

    def pad(h, tex, *r):
        """铺地：一块矩形或一串点（宅地坐标）。"""
        if len(r) == 4 and not isinstance(r[0], tuple):
            r = rc(*r)
        q = [h.P(*p)[:2] for p in r]
        h.k.paint.append((tex, q if signed(q) > 0 else q[::-1], h.z))

    # ---- 房体
    def body(h, x0, y0, x1, y1, z0, z1, tex, open='', col=True, base=0., bt='conc', corner=None, solid=True):
        b = Body()
        b.r = h.R(x0, y0, x1, y1)
        b.z0, b.z1, b.tex, b.open, b.col = z0, z1, tex, h.sd(open), col
        b.holes = {c: [] for c in 'frbl'}
        h.B.append(b)
        if solid and z0 < 1.:
            h.k.solid.append([h.F.p(*p, 0)[:2] for p in rc(*b.r)])
        if base:
            h.base(b, base, tex=bt)
        if corner:
            h.corners(b, corner)
        return b

    def fr(h, b, f, z=0.):
        """某个面的墙面架，v 从宅地地面算。"""
        f = h.sd(f)
        x0, y0, x1, y1 = b.r
        a = dict(f=(x0, y0, x1, y0), r=(x1, y0, x1, y1), b=(x1, y1, x0, y1), l=(x0, y1, x0, y0))[f]
        W, L = h.F.wall(*a, z)
        return f, W, L

    def win(h, b, f, u, v, w, hh, pane='lace', fr=None, hole=True, **kw):
        f2, W, L = h.fr(b, f)
        if h.m:
            u = L - u - w
            if kw.get('bo'):
                kw['bo'] = -kw['bo']
        if hole:
            b.holes[f2].append((u, v - b.z0, w, hh))
        h.k.win(W, u, v, w, hh, pane, fr or h.fr_, **kw)
        return W, u

    def door(h, b, f, u, z=.45, w=.92, hh=2.12, tex='d_oak', fr=None, **kw):
        f2, W, L = h.fr(b, f, z)
        if h.m:
            u = L - u - w
            if kw.get('lamp'):
                kw['lamp'] = w - kw['lamp']
        b.holes[f2].append((u - .05, z - b.z0, w + .1, hh + .05))
        h.k.door(W, u, w, hh, tex, fr or h.s.get('dfr', 'bronze'), **kw)
        return W, u

    def eq(h, fn, b, f, u, *a, w=0., **kw):
        """墙上的设备，u 是左端（ac、vent、fan 是中心，w 给 0）。"""
        f2, W, L = h.fr(b, f)
        if h.m:
            u = L - u - w
            if fn == 'ac':
                kw['side'] = -kw.get('side', 1)
        return getattr(h.k, fn)(W, u, *a, **kw)

    def wf(h, b, f, d=0., z=0.):
        f2, W, L = h.fr(b, f, z)
        return W.at(0, 0, d), L

    def uu(h, L, u, w=0.):
        return L - u - w if h.m else u

    def base(h, b, hgt=.42, out=.04, tex='conc'):
        x0, y0, x1, y1 = b.r
        i = h.B.index(b)                                      # 相接的房体各差一点，免得共面
        hgt, out = hgt - .005 * i, out + .002 * i
        if h.k.R[tex]['kind'] == 'sw':
            h.k.box(h.F, x0 - out, y0 - out, -.1, x1 + out, y1 + out, hgt, tex, .015, skip='z')
        else:
            h.k.box(h.F, x0 - out, y0 - out, -.1, x1 + out, y1 + out, hgt, tex, 0., skip='z', top='conc')

    def band(h, b, z, hgt=.13, out=.035, tex=None, bev=.0):
        x0, y0, x1, y1 = b.r
        h.k.box(h.F, x0 - out, y0 - out, z, x1 + out, y1 + out, z + hgt, tex or h.trim, bev)

    def corners(h, b, tex=None, w=.09, out=.02):
        x0, y0, x1, y1 = b.r
        t = tex or h.trim
        for x, y, s in ((x0, y0, 'XY'), (x1, y0, 'xY'), (x1, y1, 'xy'), (x0, y1, 'Xy')):
            h.k.box(h.F, x - (out if x == x0 else w), y - (out if y == y0 else w), b.z0, x + (w if x == x0 else out), y + (w if y == y0 else out), b.z1, t, skip='zZ')

    def balc(h, b, f, u, w, d, v, dry=None, futon=(), pane='lace', doors=None, **kw):
        """带落地窗、晾衣和被子的阳台。"""
        W, L = h.wf(b, f)
        u = h.uu(L, u, w)
        k = h.k
        k.balcony(W, u, u + w, d, v, **kw)
        for i, (du, dw, p) in enumerate(doors or ((w / 2 - .85, 1.7, pane),)):
            f2 = h.sd(f)
            du = w - du - dw if h.m else du
            b.holes[f2].append((u + du, v + .06 - b.z0, dw, 1.98))
            k.win(W, u + du, v + .06, dw, 1.98, p, h.fr_, sill=False)
        hh = kw.get('h', 1.08)
        if dry:
            for x in (u + .25, u + w - .25):
                k.box(W, x - .02, v + 1.72, 0, x + .02, v + 1.76, d * .72, 'alu', skip='z')
            k.clothes(W.p(u + .15, v + 1.78, d * .62), W.p(u + w - .15, v + 1.78, d * .62), dry, seed=h.np)
        for fu, tx in futon:
            k.futon(W.at(0, 0, d - .05), u + (w - fu - .95 if h.m else fu), v + hh + .02, .95, tx)
        return W, u

    def service(h, b, f, u, v):
        """电线进户点。"""
        W, L = h.wf(b, f)
        k = h.k
        k.service.append((k.bracket(W.p(h.uu(L, u), v, 0), W), W.z))

    def finish(h):
        """墙面、远景墙、碰撞。"""
        k, F = h.k, h.F
        for b in h.B:
            x0, y0, x1, y1 = b.r
            for f in 'frbl':
                if f in b.open:
                    continue
                t = b.tex if isinstance(b.tex, str) else b.tex.get(f if not h.m else h.sd(f), b.tex['*'])
                f2, W, L = h.fr(b, h.sd(f), b.z0)
                k.wallgrid(W, L, b.z1 - b.z0, t, b.holes[f], 0., b.z0)
                k.quad(W.p(0, 0, 0), W.p(L, 0, 0), W.p(L, b.z1 - b.z0, 0), W.p(0, b.z1 - b.z0, 0), t, sink=k.far)
            if b.col:
                k.cprism(F, rc(*b.r), b.z0 - (.1 if b.z0 < .5 else 0.), b.z1)

    # ---- 门前
    def steps(h, x0, x1, y, d=1.1, tex='conc', n=2, top=None, z=.3, side=False):
        """门前平台加一级踏步，y 是墙面。"""
        F, k = h.F, h.k
        a, b = sorted((h.X(x0), h.X(x1)))
        k.box(F, a, y - d, -.05, b, y + .02, z, tex, .02, skip='zY', top=top)
        for i in range(1, n):
            k.box(F, a + .06, y - d - .32 * i, -.05, b - .06, y - d + .02, z - z / n * i, tex, .02, skip='zY', top=top)
        k.cbox(F, a, y - d, -.1, b, y, z)

    def yard(h, style='cb', hgt=1.25, gx=None, gw=1.9, gate='bars', gtex='white', post='s_rubble', sides='rb', back=None, side=None, opens=(), lamp=False, mailbox='red', plate='r', ph=None, y=0., closed=True):
        """前墙加院门，两侧和后墙。sides 是实际的左右（不随镜像），opens 是前面不砌墙的段。"""
        k, F, W, D = h.k, h.F, h.W, h.D
        cut = []
        pw = .32
        if gx is not None:
            gx0 = h.W - gx - gw if h.m else gx
            cut.append((gx0 - pw - .01, gx0 + gw + pw + .01))
        for a, b in opens:
            a, b = sorted((h.X(a), h.X(b)))
            cut.append((a, b))
        cut.sort()
        x = .1
        seg = []
        for a, b in cut:
            if a - x > .12:
                seg.append((x, a))
            x = max(x, b)
        if W - .1 - x > .12:
            seg.append((x, W - .1))
        for a, b in seg:
            k.gwall(F, a, y, b, y, style, hgt)
        ph = ph or hgt + .18
        if gx is not None:
            for i, c in enumerate((gx0 - pw / 2 - .005, gx0 + gw + pw / 2 + .005)):
                k.post(F, c, y, ph, pw, post, lamp=lamp and i == (plate == 'r'))
                k.cbox(F, c - pw / 2, y - pw / 2, -.1, c + pw / 2, y + pw / 2, 1.3)
            c = gx0 + gw + pw / 2 + .005 if plate == 'r' else gx0 - pw / 2 - .005
            Wp = Fr(F.p(c, y - pw / 2 - .001, 0), F.x, F.z, tuple(-q for q in F.y))
            k.nameplate(Wp, 0, min(1.32, ph - .16), h.np, mailbox)
            if gate:
                k.gate(F, gx0, gx0 + gw, y, min(1.25, hgt), gate, gtex, col=closed)
        side = side or style
        back = back or side
        hgt = max(hgt, 1.1) if side != 'low' else hgt         # 正面是矮台时，侧面围栏照样要够高
        if 'l' in sides:
            k.gwall(F, 0, D - .1 if 'b' in sides else D, 0, -.1, side, hgt)
        if 'r' in sides:
            k.gwall(F, W, -.1, W, D - .1 if 'b' in sides else D, side, hgt)
        if 'b' in sides:
            y = D + .006 * (h.np % 3)                         # 相邻两家后墙首尾相搭，错开几毫米
            k.gwall(F, W + .07, y, -.07, y, back, hgt)

    def bars(h, x0, x1, y, z0=1.35, hgt=1.8):
        """把房侧的窄缝封住（只有碰撞）。"""
        a, b = sorted((h.X(x0), h.X(x1)))
        h.k.cbox(h.F, a, y - .05, -.1, b, y + .05, hgt)

    def sidegate(h, x0, x1, y, tex='bronze', hgt=1.5):
        """房子和侧墙之间的小门，顺便封住窄缝。"""
        a, b = sorted((h.X(x0), h.X(x1)))
        k, F = h.k, h.F
        n = max(2, round((b - a) / .14))
        for z in (.12, hgt - .06):
            k.box(F, a, y - .02, z, b, y + .02, z + .05, tex, skip='xX')
        for i in range(n):
            t = a + (b - a) * (i + .5) / n
            k.box(F, t - .04, y - .012, .17, t + .04, y + .012, hgt - .06, tex, skip='zZ')
        k.cbox(F, a, y - .05, -.1, b, y + .05, hgt)

    def carport(h, x0, x1, y0, y1, z=2.35, tex='alu', fall=.18):
        """铝合金车棚：四根柱、横梁、半透明弧顶。"""
        k = h.k
        a, b = sorted((h.X(x0), h.X(x1)))
        F = h.F
        for y in (y0 + .4, y1 - .4):
            k.box(F, a + .05, y - .05, 0, a + .15, y + .05, z + fall, tex, .008, skip='z')
            k.box(F, b - .15, y - .05, 0, b - .05, y + .05, z, tex, .008, skip='z')
            k.beam(F.p(a, y, z + fall), F.p(b, y, z), .07, .11, tex, .008)
        for t in (0., 1.):
            x = a + (b - a) * t
            k.beam(F.p(x, y0, z + fall * (1 - t) + .05), F.p(x, y1, z + fall * (1 - t) + .05), .07, .12, tex, .008)
        n = 4
        for i in range(n + 1):
            t = i / n
            y = y0 + (y1 - y0) * t
            k.beam(F.p(a, y, z + fall + .1), F.p(b, y, z + .1), .035, .05, tex, skip='')
        P = [F.p(a + .02, y0 + .02, z + fall + .135), F.p(b - .02, y0 + .02, z + .135), F.p(b - .02, y1 - .02, z + .135), F.p(a + .02, y1 - .02, z + fall + .135)]
        k.quad(*P, 'glass')
        k.quad(*[add(p, UP, -.012) for p in P[::-1]], 'glass')
        k.quad(*P, 'skyl', sink=k.far)

    def path(h, x, y0, y1, w=1., tex='g_flag'):
        h.pad(tex, x - w / 2, y0, x + w / 2, y1)

    def stones(h, pts, r=.27):
        """汀步。"""
        for i, (x, y) in enumerate(pts):
            G = h.at(x, y, 0, 37 * i)
            h.k.lathe(Fr(G.o, G.d(1.15, 0, 0), G.d(0, .85 + .1 * (i % 3), 0), G.z), [(r, 0), (r * .96, .045), (0, .05)], 7, 'conc', False)


def slab(k, F, x0, y0, x1, y1, z0, z1, tex, b=.02, skip=''):
    k.box(F, x0, y0, z0, x1, y1, z1, tex, b, skip)


# ================================================================ A 和风
def wafu(k, **s):
    h = House(k, **s)
    F = h.F
    roof, w1, w2 = s.get('roof', 'r_navy'), s.get('w1', 'w_wood_d'), s.get('w2', 'w_shikkui')
    x0, y0 = s.get('dx', 1.5), s.get('dy', 4.6)
    x1, y1 = x0 + s.get('bw', 10.6), y0 + s.get('bd', 7.5)
    r = 1.25
    a = h.body(x0, y0, x1, y1, 0, 2.6, w1, base=.4, corner='wd')
    h.body(x0, y0, x1, y1, 2.6, 3.12, w2, col=False, solid=False)
    h.band(a, 2.56, .12, .035, 'wd')
    u = h.body(x0 + r, y0 + r, x1 - r, y1 - r, 3.3, 5.9, w2, corner='wd')
    k.skirt(F, *h.R(x0, y0, x1, y1), r, 3.1, .42, roof, .6, trim='wd', sof='wl', gut='bronze', downs=(('f', .12), ('b', .12)))
    k.hip(F, *h.R(x0 + r, y0 + r, x1 - r, y1 - r), 5.9, .52, roof, .78, 'wd', 'wl', 'bronze', 3.55, (0, 3), 1.05, 'w_shikkui')
    h.band(u, 5.32, .1, .03, 'wd')
    bw = x1 - x0
    # 外廊
    for i in range(3):
        h.win(a, 'f', .5 + i * 1.86, .47, 1.8, 2.0, s.get('pane', 'shoji') if i != 1 else 'room', 'wd', sill=False)
    e0, e1 = x0 + .35, x0 + 6.25
    A, B = sorted((h.X(e0), h.X(e1)))
    k.box(F, A, y0 - .95, .3, B, y0 - .04, .43, 'wm', .015, top='g_deck')
    for i in range(4):
        t = A + .1 + (B - A - .2) * i / 3
        k.box(F, t - .05, y0 - .88, 0, t + .05, y0 - .78, .3, 'wd', skip='zZ')
        k.box(F, t - .1, y0 - .93, -.05, t + .1, y0 - .73, .06, 'conc', skip='z')
        if i in (0, 3):
            k.box(F, t - .055, y0 - .86, .43, t + .055, y0 - .75, 2.78, 'wd', .01, skip='zZ')
    k.box(F, h.X(x0 + 3.3) - .5, y0 - 1.5, -.05, h.X(x0 + 3.3) + .5, y0 - 1.05, .2, 'conc', .04, skip='z')
    k.cbox(F, A, y0 - .95, -.1, B, y0, .43)
    # 玄关
    px = x0 + bw - 3.1
    h.door(a, 'f', bw - 2.25, .42, 1.3, 2.08, 'd_koushi', 'wd', handle='pull')
    h.steps(px, px + 2.6, y0, 1.35, 'conc', 2, 'g_step', .28)
    A, B = sorted((h.X(px), h.X(px + 2.6)))
    for t in (A + .12, B - .12):
        k.box(F, t - .075, y0 - 1.3, .28, t + .075, y0 - 1.15, 2.5, 'wm', .012, skip='zZ')
        k.box(F, t - .12, y0 - 1.35, .28, t + .12, y0 - 1.1, .38, 'conc', .02, skip='z')
    k.ceil(F, A, y0 - 1.4, B, y0, 2.5, 'wl', 'wd')
    k.gable(F, A, y0 - 1.4, B, y0 + .75, 2.5, .42, roof, .28, .32, wall='w_shikkui', trim='wd', gut=None, axis='y', vent=False)
    W, L = h.wf(a, 'f')
    k.wlamp(W, h.uu(L, bw - 2.55), 2.1)
    # 二层
    n = x1 - x0 - 2 * r
    h.win(u, 'f', .75, 4.1, 1.7, 1.12, s.get('pane2', 'shoji'), 'wd', bo=1)
    h.win(u, 'f', n - 2.5, 4.1, 1.7, 1.12, 'shoji', 'wd')
    for uu in (.75, n - 2.5):
        W, L = h.wf(u, 'f')
        t = h.uu(L, uu, 1.7)
        k.rail([W.p(t - .1, 4.05, .16), W.p(t + 1.8, 4.05, .16)], .5, 'wd', 'bars', .16, 9, .06, far=False)
        for q in (t - .08, t + 1.74):
            k.box(W, q, 4.08, 0, q + .04, 4.14, .16, 'wd', skip='z')
    m = y1 - y0 - 2 * r
    h.win(u, 'l', m / 2 - .8, 4.1, 1.6, 1.12, 'lace', 'wd')
    h.win(u, 'r', m / 2 - .3, 4.3, .6, .85, 'frost', 'wd')
    h.win(u, 'b', .9, 4.1, 1.65, 1.12, 'lemon', 'wd', bo=-1)
    h.win(u, 'b', n - 2.4, 4.1, 1.65, 1.12, 'lace', 'wd')
    # 侧面和背面
    h.win(a, 'l', 1.2, 1.25, 1.65, 1.1, 'shoji', 'wd', hood=.4, hoodtex='wd')
    h.win(a, 'l', 4.7, 1.25, 1.65, 1.1, 'lace', 'wd')
    h.eq('ac', a, 'l', 3.75, 0., 2.3)
    h.win(a, 'r', 1.1, 1.5, .6, .75, 'frost', 'wd', grill=True)
    h.win(a, 'r', 3.2, 1.5, .6, .75, 'frost', 'wd', grill=True)
    h.win(a, 'r', 5., 1.3, 1.6, 1.05, 'plant', 'wd')
    h.eq('meter', a, 'r', .35, 1.55, w=.2, top=2.5)
    h.eq('gas', a, 'r', 2.2, .3, w=.3)
    h.eq('vent', a, 'r', 2.5, 2.3)
    h.door(a, 'b', 2.2, .42, .82, 2.05, 'd_dark', handle='lever')
    h.eq('heater', a, 'b', 3.5, 1., w=.4)
    h.eq('fan', a, 'b', 1.1, 2.15)
    h.win(a, 'b', .5, 1.3, 1.3, .6, 'frost', 'wd')
    h.win(a, 'b', 5.2, .47, 1.8, 2., 'lace', 'wd', sill=False)
    h.win(a, 'b', 7.8, 1.25, 1.65, 1.1, 'lace', 'wd', hood=.4, hoodtex='wd')
    h.service(u, 'f', .3, 5.65)
    h.finish()
    return h, a, u


def wafu_yard(h, gx=None, sides='rb', tree='pine', back=None):
    """白灰瓦墙、带顶的院门、汀步、石灯笼。"""
    k, F = h.k, h.F
    gx = h.W - 5.4 if gx is None else gx
    gw = 1.9
    h.yard('plaster', 1.4, None, sides=sides, back=back, side='plaster', opens=((gx - .2, gx + gw + .2),))
    a = h.W - gx - gw if h.m else gx
    for t in (a - .1, a + gw + .1):
        k.box(F, t - .1, -.1, -.05, t + .1, .1, 2.2, 'wm', .015, skip='zZ')
        k.box(F, t - .15, -.15, -.05, t + .15, .15, .12, 'conc', .02, skip='z')
        k.box(F, t - .06, .45, -.05, t + .06, .57, 2.1, 'wm', .01, skip='zZ')
        k.beam(F.p(t, .1, 1.95), F.p(t, .55, 1.95), .08, .1, 'wm')
    k.box(F, a - .45, -.07, 1.98, a + gw + .45, .07, 2.12, 'wd', .012)
    k.ceil(F, a - .35, -.55, a + gw + .35, .55, 2.2, 'wl')
    k.gable(F, a - .35, -.42, a + gw + .35, .42, 2.2, .5, h.s.get('roof', 'r_navy'), .26, .2, wall='wl', trim='wd', gut=None, vent=False)
    k.gate(F, a, a + gw, 0, 1.75, 'wood')
    k.cbox(F, a - .2, -.1, -.1, a + gw + .2, .1, 2.2)
    Wp = Fr(F.p(a + gw + .1, -.101, 0), F.x, F.z, tuple(-q for q in F.y))
    k.nameplate(Wp, 0, 1.5, h.np, None)
    k.mbox(Wp.at(.52, 0, 0.03), 0, 1.0, 'dgreen')
    k.lamp(F.p(a + gw / 2, -.1, 2.0), rng=5, kind='lantern')
    G = F.at(a + gw / 2, -.3, 2.12)
    k.lathe(G, [(.05, -.2), (.1, -.14), (.1, -.04), (.05, 0)], 8, 'M_lamp', caps='z')
    k.box(G, -.008, -.008, 0, .008, .008, .09, 'dark', skip='zZ')           # 吊杆


# ================================================================ B 昭和灰泥
def showa(k, **s):
    h = House(k, **s)
    F = h.F
    roof, w1, w2 = s.get('roof', 'r_red'), s.get('w1', 'w_cream'), s.get('w2', None)
    w2 = w2 or w1
    x0, y0 = s.get('dx', 1.7), s.get('dy', 4.3)
    x1, y1 = x0 + s.get('bw', 9.6), y0 + s.get('bd', 7.7)
    r = 1.35
    bw, bd = x1 - x0, y1 - y0
    a = h.body(x0, y0, x1, y1, 0, 3.05, w1, base=.42, bt=s.get('bt', 'conc'))
    u = h.body(x0, y0 + r, x1 - r, y1, 3.05, 5.8, w2)
    k.skirt(F, *h.R(x0, y0, x1, y1), r, 3.05, .36, roof, .5, h.sd('fr'), trim=h.trim, gut=h.trim, wall=w1, downs=((h.sd('r'), .2 if not h.m else bd - .2),))
    k.hip(F, *h.R(x0, y0 + r, x1 - r, y1), 5.8, .42, roof, .62, h.trim, 'offwhite', h.trim, 0., (2, 3))
    # 只在两层齐平的两面加腰线
    X0, Y0, X1, Y1 = u.r
    W, L = h.wf(u, 'l')
    k.box(W, 0, 3.0, 0, L, 3.14, .035, h.trim, skip='z')
    W, L = h.wf(u, 'b')
    k.box(W, 0, 3.0, 0, L, 3.14, .035, h.trim, skip='z')
    # 玄关：混凝土雨棚、圆柱、竖条毛玻璃
    dx = bw - 2.9
    h.door(a, 'f', dx, .45, .95, 2.1, s.get('door', 'd_oak'), side=True, lamp=-.3)
    h.steps(x0 + dx - .5, x0 + dx + 1.75, y0, 1.25, 'conc', 2, 'g_terra', .3)
    W, L = h.wf(a, 'f')
    c0 = h.uu(L, dx - .6, 2.4)
    k.canopy(W, c0, c0 + 2.4, 2.72, 1.3, 'offwhite', .15, 'offwhite')
    k.cyl(F.at(h.X(x0 + dx - .4), y0 - 1.12, 0), .075, .28, 2.72, 10, h.trim, caps='')
    # 出窗：屋顶、三面玻璃、花台
    b0, bww = .8, 2.7
    A = h.uu(L, b0, bww)
    k.box(W, A, .95, 0, A + bww, 1.12, .52, h.trim, .015, skip='z')
    k.box(W, A, .45, 0, A + bww, .95, .4, w1 if h.k.R[w1]['kind'] == 'sw' else 'offwhite', .012, skip='zY')
    k.box(W, A - .06, 2.42, 0, A + bww + .06, 2.52, .6, h.trim, .015, skip='z')
    k.lean(W, A - .1, A + bww + .1, 2.72, .68, .3, roof, h.trim, th=.05, far=False)
    Q = W.at(0, 0, .5)
    for i in range(2):
        k.win(Q, A + .06 + i * 1.3, 1.16, 1.28, 1.22, s.get('pane', 'plant'), h.fr_, 'slide', sill=False)
    for x, sg in ((A, 0), (A + bww, 1)):
        G = Fr(W.p(x, 0, 0), W.z, W.y, tuple(-q for q in W.x)) if not sg else Fr(W.p(x, 0, .5), tuple(-q for q in W.z), W.y, W.x)
        k.ring(G, 0, 1.12, .5, 1.3, .05, -.03, 0, h.fr_, out=False)
        k.glass(G, .05, 1.17, .4, 1.2, -.02, 'ps_lace', .3)
    b_ = a.holes[h.sd('f')]
    b_.append((A + .05, 1.12, bww - .1, 1.3))
    # 二层正面
    n = bw - r
    h.win(u, 'f', .7, 3.98, 1.75, 1.2, s.get('pane2', 'lace'), bo=1, hood=.35, hoodtex=h.trim)
    h.win(u, 'f', n - 2.5, 3.98, 1.6, 1.2, 'lemon', hood=.35, hoodtex=h.trim)
    W, L = h.wf(u, 'f')
    t = h.uu(L, .7, 1.75)
    k.rail([W.p(t - .06, 3.9, .03), W.p(t - .06, 3.9, .24), W.p(t + 1.81, 3.9, .24), W.p(t + 1.81, 3.9, .03)], .5, h.trim, 'bars', .15, 9, .05, far=False)
    for i, c in enumerate(s.get('flw', ('pink', 'white', 'yellow'))):
        k.pot(W.p(t + .35 + i * .5, 3.93, .13), .075, .13, 'terra', 'l_f' + c, .3)
    # 右侧二层
    h.win(u, 'r', 1.3, 4.05, 1.3, 1.05, 'rose')
    h.win(u, 'r', 4., 4.3, .6, .8, 'frost')
    h.win(a, 'r', 2., 1.35, 1.3, 1.05, 'lace', grill=True)
    h.win(a, 'r', 4.8, 1.6, .6, .7, 'frost', grill=True)
    h.eq('meter', a, 'r', .5, 1.5, w=.2, top=2.9)
    h.eq('gas', a, 'r', 3.8, .32, w=.3)
    h.eq('vent', a, 'r', 5.6, 2.4)
    # 左侧
    h.win(a, 'l', 1., 1.35, 1.65, 1.1, 'lace', hood=.35, hoodtex=h.trim)
    h.win(a, 'l', 4.9, 1.35, 1.2, 1.1, 'plant')
    h.eq('ac', a, 'l', 3.6, 0., 5.0)
    h.win(u, 'l', 1.2, 4., 1.65, 1.15, 'lace')
    h.win(u, 'l', 4.3, 4.3, .6, .8, 'room')
    # 背面：阳台和后门
    h.balc(u, 'b', n - 4.4, 3.9, 1.15, 3.2, s.get('dry', 'stb'), s.get('futon', ((.3, 'f_flower'),)), 'lace', doors=((.5, 1.7, 'pd_lace'), (2.4, .9, 'pd_plant')), tex=h.trim, style=s.get('rail', 'bars'))
    h.win(u, 'b', .5, 4., 1.3, 1.1, 'orange')
    h.door(a, 'b', 1.2, .42, .82, 2.05, 'd_white', handle='lever')
    h.eq('heater', a, 'b', 2.5, 1., w=.4)
    h.win(a, 'b', 3.4, 1.4, 1.2, .8, 'frost')
    h.eq('fan', a, 'b', 5., 2.2)
    h.win(a, 'b', 6., .47, 1.75, 2.0, 'lace', sill=False)
    h.service(u, 'f', n - .25, 5.22)
    h.finish()
    return h, a, u


# ================================================================ C 白方块
def cube(k, **s):
    h = House(k, **s)
    F = h.F
    w, ac = s.get('w1', 'w_white'), s.get('w2', 'w_wood_l')
    x0, y0 = s.get('dx', 1.), s.get('dy', 3.6)
    cw = 3.5                                                 # 车位宽
    bw, bd = s.get('bw', 10.6), s.get('bd', 8.4)
    x1, y1 = x0 + bw, y0 + bd
    z2, zt = 2.95, 6.2
    a = h.body(x0 + cw, y0 + 1., x1 + .6, y1, 0, z2, {'f': ac, '*': w}, base=.3, bt='concd')
    u = h.body(x0, y0, x1, y1 - .6, z2, zt, w)
    R = h.R(x0, y0, x1, y1 - .6)
    # 二层挑出部分的底面
    for r in ((x0, y0, x0 + cw, y1 - .6), (x0 + cw, y0, x1, y0 + 1.)):
        q = h.R(*r)
        k.rect(F.p(q[0], q[3], z2), F.x, tuple(-c for c in F.y), q[2] - q[0], q[3] - q[1], 'wl', a=.72)
    h.band(u, z2 - .02, .16, .03, s.get('trim2', 'bronze'))
    k.flatroof(F, rc(*R), zt, .5, 'w_white', s.get('cap', 'offwhite'))
    q = h.R(x1, y0 + 1., x1 + .6, y1)
    k.box(F, q[0] - .012, q[1] - .012, z2 - .03, q[2] + .012, q[3] + .012, z2 + .1, 'offwhite', .015, skip='')
    q = h.R(x0 + cw, y1 - .6, x1, y1)
    k.box(F, q[0] - .012, q[1] - .012, z2 - .03, q[2] + .012, q[3] + .012, z2 + .1, 'offwhite', .015, skip='')
    # 车位外侧的清水墙和柱
    q = h.R(x0, y0 + 3.4, x0 + .18, y1 - .6)
    k.box(F, q[0], q[1], -.1, q[2], q[3], z2, 'w_conc', skip='zZ')
    k.cbox(F, q[0], q[1], -.1, q[2], q[3], z2)
    k.box(F, q[0], q[1], 0, q[2], q[3], z2, 'conc', skip='zZ', sink=k.far)
    q = h.R(x0 + .04, y0 + .05, x0 + .18, y0 + .19)
    k.box(F, q[0], q[1], -.1, q[2], q[3], z2, 'bronze', .01, skip='zZ')
    k.cbox(F, q[0], q[1], -.1, q[2], q[3], z2)
    q = h.R(x0 + .18, y1 - .72, x0 + cw, y1 - .6)
    k.box(F, q[0], q[1], -.1, q[2], q[3], z2, 'w_conc', skip='zZ')
    k.cbox(F, q[0], q[1], -.1, q[2], q[3], z2)
    G = Fr(h.P(x0 + cw / 2, y0 + 3., z2 - .001), F.x, tuple(-c for c in F.y), tuple(-c for c in F.z))
    k.lathe(G, [(.13, 0), (.13, .02), (.1, .025)], 12, 'offwhite')
    k.disc(G, .1, 12, 'M_lamp', .024)
    k.lamp(h.P(x0 + cw / 2, y0 + 3., z2 - .2), rng=6)
    # 正门
    h.door(a, 'f', .75, .3, 1., 2.2, s.get('door', 'd_dark'), 'bronze', side=True)
    q = (x0 + cw + .3, x0 + cw + 2.6)
    h.steps(*q, y0 + 1., 1.2, 'concd', 2, 'g_step', .2)
    W, L = h.wf(a, 'f')
    for i in range(7):                                       # 木格栅
        t = h.uu(L, 2.75 + i * .13, .05)
        k.box(W, t, .05, .1, t + .05, z2 - .06, .19, 'wm', skip='yY')
    for v in (.42, z2 - .5):                                 # 格栅后面的横档，连到墙上
        t = h.uu(L, 2.72, .89)
        k.box(W, t, v, 0, t + .89, v + .06, .1, 'wm', skip='zZ')
    h.win(a, 'f', 4.1, .75, 2.6, 1.6, 'pw_big', 'bronze', 'case', mull=(3, 1))
    # 二层正面：画框大窗、三条竖缝窗
    W, L = h.wf(u, 'f')
    t = h.uu(L, bw - 5., 4.4)
    fd = .42
    for r in ((t, 3.6, t + 4.4, 3.72), (t, 5.62, t + 4.4, 5.74), (t, 3.72, t + .12, 5.62), (t + 4.28, 3.72, t + 4.4, 5.62)):
        k.box(W, r[0], r[1], 0, r[2], r[3], fd, s.get('trim2', 'bronze'), .012, skip='z')
    h.win(u, 'f', bw - 4.88, 3.72, 2.55, 1.9, s.get('pane', 'pw_big'), 'bronze', 'case', mull=(2, 1), sill=False)
    h.win(u, 'f', bw - 2.25, 3.72, 1.53, 1.9, 'pd_lace', 'bronze', 'fix', sill=False)
    for i in range(3):
        h.win(u, 'f', 1.1 + i * .85, 3.65, .4, 1.9, 'ps_long', 'bronze', 'fix', sill=False)
    # 侧面、背面
    h.win(u, 'l', 1.4, 4.7, 2.2, .55, 'pw_blind', 'bronze', 'fix')
    h.win(u, 'l', 4.8, 3.9, 1.4, 1.3, 'lace', 'bronze', 'case')
    h.win(u, 'r', 1., 3.9, 1.6, 1.3, 'navy', 'bronze', 'case')
    h.win(u, 'r', 4.2, 4.6, .6, .8, 'frost', 'bronze', 'fix')
    h.win(a, 'r', 1.4, 1.5, 1.6, .55, 'blind', 'bronze', 'fix')
    h.win(a, 'r', 4.4, 1.5, .6, .8, 'frost', 'bronze', 'fix')
    h.eq('ac', a, 'r', 6.2, 0., 2.6)
    h.eq('meter', a, 'r', .5, 1.45, w=.2)
    h.eq('vent', a, 'r', 3.6, 2.3)
    n = bw + .6 - cw
    h.win(a, 'b', .8, .32, 2.6, 2.1, 'pd_room', 'bronze', sill=False)
    h.win(a, 'b', 4.4, 1.3, 1.5, .8, 'frost', 'bronze')
    h.eq('heater', a, 'b', 6.4, .9, w=.4)
    h.balc(u, 'b', 1., 4.6, 1.25, 3.15, s.get('dry', 'bts'), s.get('futon', ()), 'lace', style='panel', tex='bronze', doors=((.6, 2.4, 'pd_lace'),))
    h.win(u, 'b', bw - 2.7, 3.9, 1.6, 1.3, 'lace', 'bronze', 'case')
    # 屋顶：楼梯间、栏杆、设备
    q = h.R(x1 - 3.6, y1 - 4., x1 - 1., y1 - 1.2)
    f0 = zt - .5
    c = h.body(x1 - 3.6, y1 - 4., x1 - 1., y1 - 1.2, f0, f0 + 2.35, w, col=False, solid=False)
    k.flatroof(F, rc(*q), f0 + 2.35, .16, 'w_white', s.get('cap', 'offwhite'), drain=False)
    h.door(c, 'l', 1., f0 + .1, .82, 1.95, 'd_grey', handle='lever')
    P = [h.P(x0 + .35, y1 - .9, f0), h.P(x0 + .35, y0 + .3, f0), h.P(x1 - .3, y0 + .3, f0), h.P(x1 - .3, y1 - .9, f0)]
    k.rail(P if not h.m else P[::-1], 1.2, 'bronze', 'pipe', post=2.4, far=False)
    G = h.sp(x0 + 1.2, .75, y0 + 5.2, f0)
    k.box(G, 0, 0, .1, .75, .65, 1.75, 'offwhite', .02, skip='z')
    k.box(G, -.05, -.05, 0, .8, .7, .1, 'conc', .015, skip='z')
    k.tube([G.p(.2, .65, .4), G.p(.2, 1.1, .4), G.p(.2, 1.1, .02)], .03, 6, 'lgray', caps=False)
    k.antenna(h.P(x1 - 1.4, y1 - 1.6, f0 + 2.4), 30)
    h.service(u, 'f', bw - .3, zt - .35)
    h.finish()
    return h, a, u


# ================================================================ D 单坡金属
def shedh(k, **s):
    h = House(k, **s)
    F = h.F
    w, ac, roof = s.get('w1', 'w_metal_navy'), s.get('w2', 'w_wood_l'), s.get('roof', 'r_msilver')
    x0, y0 = s.get('dx', 1.6), s.get('dy', 4.4)
    bw, bd = s.get('bw', 8.6), s.get('bd', 7.5)
    x1, y1 = x0 + bw, y0 + bd
    fr = s.get('fr', 'offwhite')
    z2 = 2.95
    rw, rd = 2.6, 1.5                                        # 门廊凹进
    a = h.body(x0 + rw, y0, x1, y1, 0, z2, {'f': w, 'l': ac, '*': w}, base=.35, bt='concd')
    b = h.body(x0, y0 + rd, x0 + rw, y1, 0, z2, {'f': ac, '*': w}, open='r', base=.35, bt='concd')
    ze = s.get('ze', 5.35)
    p = s.get('p', .22)
    low = s.get('low', 'y')
    u = h.body(x0, y0, x1, y1, z2, ze, w)
    q = h.R(x0, y0, x0 + rw, y0 + rd)
    k.rect(F.p(q[0], q[3], z2), F.x, tuple(-c for c in F.y), q[2] - q[0], q[3] - q[1], 'wl', a=.72)
    zt = k.shed(F, *h.R(x0, y0, x1, y1), ze, p, roof, .55, .4, .4, fr, w, 'wl', fr, ze, low=h.sd(low) if low in 'lr' else low)
    h.band(u, z2 - .04, .12, .025, fr)
    # 门廊
    h.door(b, 'f', 1.35, .35, .95, 2.15, s.get('door', 'd_oak'), 'bronze')
    h.steps(x0 + .02, x0 + rw - .02, y0 + rd, rd, 'concd', 2, 'g_step', .22)
    q = h.R(x0 + .05, y0 + .05, x0 + .18, y0 + .18)
    k.box(F, q[0], q[1], .2, q[2], q[3], z2, 'wm', .01, skip='zZ')
    G = Fr(h.P(x0 + 1.3, y0 + .75, z2 - .001), F.x, tuple(-c for c in F.y), tuple(-c for c in F.z))
    k.disc(G, .1, 12, 'M_lamp', .012)
    k.lathe(G, [(.13, 0), (.13, .015), (.1, .018)], 12, 'offwhite')
    k.lamp(h.P(x0 + 1.3, y0 + .75, z2 - .2), rng=5)
    W, L = h.wf(b, 'f')
    k.win(W, h.uu(L, .3, .55), .35, .55, 2.1, 'ps_long', 'bronze', 'fix', sill=False)
    b.holes[h.sd('f')].append((h.uu(L, .3, .55), .35, .55, 2.1))
    # 正面
    h.win(a, 'f', .8, .42, 2.6, 2.05, s.get('pane', 'pd_room'), fr, sill=False)
    h.win(a, 'f', 4.1, 1.35, 1.3, 1.1, 'blind', fr, 'case')
    h.win(u, 'f', .7, 3.85, 3.4, .75, s.get('pane2', 'pw_blind'), fr, 'case', mull=(3, 1))
    h.win(u, 'f', bw - 2.9, 3.55, 1.7, 1.35, 'lace', fr)
    # 木露台
    A, B = sorted((h.X(x0 + rw + .3), h.X(x1)))
    k.box(F, A, y0 - 1.5, .2, B, y0 - .03, .33, 'wm', .012, top='g_deck')
    for t in (A + .15, (A + B) / 2, B - .15):
        k.box(F, t - .05, y0 - 1.42, -.05, t + .05, y0 - 1.32, .2, 'wd', skip='zZ')
    k.cbox(F, A, y0 - 1.5, -.1, B, y0, .33)
    # 右侧：钢木阳台
    h.balc(u, 'r', bd - 4.7, 3.9, 1.3, 3.1, s.get('dry', 'ts'), s.get('futon', ((.3, 'f_sky'),)), 'lace', doors=((1.1, 1.75, 'pd_lace'),), style='panel', tex='bronze', slab='offwhite')
    h.win(a, 'r', 1., 1.4, 1.5, .95, 'plant', fr)
    h.win(a, 'r', 5.2, 1.5, .6, .8, 'frost', fr)
    h.eq('ac', a, 'r', 3.6, 0., 2.7)
    h.eq('meter', a, 'r', .4, 1.45, w=.2, top=2.8)
    h.eq('vent', a, 'r', 6.4, 2.3)
    # 左侧、背面
    h.win(u, 'l', 1.2, 3.9, .5, 1.1, 'ps_lace', fr, 'fix')
    h.win(u, 'l', 2.2, 3.9, .5, 1.1, 'ps_lace', fr, 'fix')
    h.win(u, 'l', bd - 2.6, 3.9, 1.6, 1.1, 'navy', fr)
    h.win(b, 'l', 1.3, 1.35, 1.6, 1.1, 'lace', fr)
    h.eq('gas', b, 'l', .5, .3, w=.3)
    h.win(u, 'b', 1., 3.9, 1.65, 1.1, 'lemon', fr)
    h.win(u, 'b', 5.2, 4.1, .6, .85, 'frost', fr)
    h.win(a, 'b', 1., 1.35, 1.65, 1.1, 'lace', fr)
    h.eq('heater', a, 'b', 3.6, .9, w=.4)
    h.door(a, 'b', 4.6, .35, .82, 2.05, 'd_grey', handle='lever')
    h.eq('fan', a, 'b', 3.3, 2.2)
    h.service(u, 'f', bw - .3, ze - .3)
    h.finish()
    return h, a, u


# ================================================================ E 南欧
def nanou(k, **s):
    h = House(k, **s)
    F = h.F
    w, roof = s.get('w1', 'w_pink'), s.get('roof', 'r_terra')
    x0, y0 = s.get('dx', 1.9), s.get('dy', 5.4)
    bw, bd = s.get('bw', 9.8), s.get('bd', 6.8)
    x1, y1 = x0 + bw, y0 + bd
    ww, wd = 4.1, 1.9                                        # 前伸的一翼
    ze = 5.7
    sh = s.get('shut', 'louver_mint')
    a = h.body(x0, y0, x1, y1, 0, ze, w, base=.45, bt='s_brick')
    b = h.body(x0, y0 - wd, x0 + ww, y0, 0, ze, w, open='b', base=.45, bt='s_brick')
    k.gable(F, *h.R(x0, y0, x1, y1), ze, .45, roof, .45, .3, wall=w, trim=h.trim, gut=h.trim, downs=(2, 3), vent=False)
    q = h.R(x0, y0 - wd, x0 + ww, y0 + 1.6)
    zr = k.gable(F, *q, ze, .5, roof, .4, .32, wall=w, trim=h.trim, gut=None, axis='y', vent=False)
    # 山花：三根陶管和圆窗
    W, L = h.wf(b, 'f')
    for i, (t, v) in enumerate(((-.17, 0), (.17, 0), (0, .28))):
        G = W.at(L / 2 + t, ze + .22 + v, 0)
        k.lathe(G, [(.105, -.02), (.105, .06), (.075, .06), (.075, .0)], 10, 'terra', False)
        k.disc(G, .076, 10, 'dark', .004)
    # 腰线
    for bb, fs in ((a, 'rbl'), (b, 'frl')):
        for f in fs:
            W, L = h.wf(bb, f)
            k.box(W, 0, 2.98, 0, L, 3.12, .045, h.trim, .012, skip='z')
    W, L = h.wf(a, 'f')
    t = h.uu(L, ww, bw - ww)
    k.box(W, t, 2.98, 0, t + bw - ww, 3.12, .045, h.trim, skip='z')
    # 前翼：落地窗加花箱小铁栏，楼下大拱窗
    h.win(b, 'f', ww / 2 - .85, 3.35, 1.7, 1.95, s.get('pane2', 'pd_lace'), sill=False, shut=sh)
    W, L = h.wf(b, 'f')
    c = L / 2
    k.box(W, c - 1.05, 3.16, 0, c + 1.05, 3.26, .5, h.trim, .015, skip='z')
    k.rail([W.p(c - 1., 3.26, .03), W.p(c - 1., 3.26, .45), W.p(c + 1., 3.26, .45), W.p(c + 1., 3.26, .03)], .95, 'black', 'bars', .125, 9, .06, far=False)
    k.fbox(W.at(0, 0, .47), c - .9, 3.55, 1.8, s.get('flw', ('red', 'white', 'pink')), 'terra')
    h.win(b, 'f', ww / 2 - .95, 1.0, 1.9, 1.45, s.get('pane', 'pw_plant'), kind='case', mull=(3, 2), shut=sh)
    h.win(b, h.s.get('wingwin', 'l'), .55, 1.3, .8, 1.15, 'ps_lace', kind='case')
    # 拱廊：两跨半圆拱，顶上一小条陶瓦
    ax0, ax1, ad = x0 + ww + .02, x1 - .3, 1.55
    A, B = sorted((h.X(ax0), h.X(ax1)))
    G, L = F.wall(A, y0 - ad, B, y0 - ad, 0)
    n = 2
    sp = (B - A - .3) / n
    pts = [(0, .1)]
    for i in range(n):
        l, rr = .3 + i * sp, (sp - .3) / 2
        cx = l + rr
        pts += [(l, .1), (l, 1.65)] + [(cx - rr * math.cos(math.pi * j / 10), 1.65 + rr * .78 * math.sin(math.pi * j / 10)) for j in range(1, 10)] + [(l + 2 * rr, 1.65), (l + 2 * rr, .1)]
    pts += [(L, .1), (L, 2.72), (0, 2.72)]
    k.prism(G, pts, -.28, 0, 'cream' if w != 'w_cream' else 'offwhite', 'zZ')
    for i in range(n + 1):
        t = i * sp
        k.box(G, t - .03, -.1, -.31, t + .33, .34, .03, 's_brick', skip='y', top='conc')
        k.cbox(G, t, -.1, -.28, t + .3, 2.7, 0)
    for t in ((A, 1), (B, 0)):                               # 两头的短墙
        Q, l = F.wall(t[0], y0, t[0], y0 - ad + .28, 0) if t[1] else F.wall(t[0], y0 - ad + .28, t[0], y0, 0)
        k.rect(Q.p(0, 2.2, 0), Q.x, Q.y, l, .52, 'cream' if w != 'w_cream' else 'offwhite')
        k.rect(Q.p(l, 2.2, -.2), tuple(-c for c in Q.x), Q.y, l, .52, 'cream' if w != 'w_cream' else 'offwhite')
        k.rect(Q.p(0, 2.2, -.2), Q.x, Q.z, l, .2, 'cream', a=.8)
    W, L = h.wf(a, 'f')
    t = h.uu(L, ww + .02, bw - ww - .32)
    k.lean(W, t, t + bw - ww - .32, 3.2, ad + .22, .26, roof, h.trim, side=.08, th=.07)
    k.quad(F.p(A, y0, 2.73), F.p(B, y0, 2.73), F.p(B, y0 - ad, 2.73), F.p(A, y0 - ad, 2.73), 'offwhite', ao=.7)
    h.door(a, 'f', ww + 1.3, .45, .98, 2.1, s.get('door', 'd_mint'), h.trim, lamp=1.35)
    h.win(a, 'f', ww + 3.2, 1.2, 1.5, 1.2, 'lace', kind='case', shut=None)
    h.steps(ax0 + .1, ax1 - .1, y0, ad - .3, 'conc', 1, 'g_terra', .3)
    h.k.box(F, *sorted((h.X(ax0 + .4), h.X(ax0 + 2.2)))[:1], y0 - ad - .4, -.05, sorted((h.X(ax0 + .4), h.X(ax0 + 2.2)))[1], y0 - ad + .3, .15, 'conc', .02, skip='z', top='g_terra')
    # 二层拱廊上方
    h.win(a, 'f', ww + 1.1, 4.0, 1.2, 1.2, 'rose', kind='case', shut=sh, flowers=('pink', 'white'))
    h.win(a, 'f', ww + 3.7, 4.0, 1.2, 1.2, 'lace', kind='case', shut=sh)
    # 侧面、背面
    h.win(a, 'l', 1., 1.3, 1.2, 1.2, 'lace', kind='case', shut=sh)
    h.win(a, 'l', 3.6, 1.3, .6, .9, 'frost')
    h.win(a, 'l', 1., 4., 1.2, 1.2, 'lace', kind='case', shut=sh)
    h.win(a, 'l', 4.2, 4.2, .6, .9, 'plant', kind='case')
    h.eq('ac', a, 'l', 5.4, 0., 4.9)
    h.win(a, 'r', 1.4, 1.3, 1.4, 1.2, 'lace', kind='case', shut=sh)
    h.win(a, 'r', 1.4, 4., 1.4, 1.2, 'lemon', kind='case', shut=sh, flowers=('yellow', 'white'))
    h.win(a, 'r', 4.6, 1.6, .6, .8, 'frost')
    h.win(a, 'r', 4.6, 4.2, .6, .9, 'lace', kind='case')
    h.eq('meter', a, 'r', 5.7, 1.5, w=.2, top=2.9)
    h.eq('gas', a, 'r', .4, .32, w=.3)
    h.balc(a, 'b', 1., 4.2, 1.1, 3.25, s.get('dry', 'tts'), s.get('futon', ((.4, 'f_lemon'),)), 'lace', doors=((1.2, 1.7, 'pd_lace'),), tex='black')
    h.win(a, 'b', 6.6, 4., 1.3, 1.2, 'lace', kind='case', shut=sh)
    h.win(a, 'b', 1.6, .48, 1.75, 2., 'plant', sill=False)
    h.door(a, 'b', 4.6, .42, .82, 2.05, 'd_white', handle='lever')
    h.eq('heater', a, 'b', 5.9, .95, w=.4)
    h.win(a, 'b', 7.2, 1.4, 1.2, .8, 'frost')
    # 烟囱
    cx, cy = h.X(x1 - 2.2), y0 + 4.7
    k.box(F, cx - .32, cy - .32, 6., cx + .32, cy + .32, 8., w, skip='zZ')
    k.box(F, cx - .4, cy - .4, 8., cx + .4, cy + .4, 8.1, h.trim, .015)
    for i in (-.15, .15):
        k.lathe(F.at(cx + i, cy, 8.1), [(.11, 0), (.09, .28), (.12, .3), (.12, .36), (.08, .36), (.07, .2)], 8, 'terra')
    h.service(a, 'f', bw - .25, 5.5)
    h.finish()
    return h, a, b


# ================================================================ F 窄三层
def narrow(k, **s):
    h = House(k, **s)
    F = h.F
    w1, w2, w3 = s.get('w1', 'w_tile_gray'), s.get('w2', 'w_sid_blue'), s.get('w3', 'w_white')
    x0, y0 = s.get('dx', 1.5), s.get('dy', 2.6)
    bw, bd = s.get('bw', 5.6), s.get('bd', 9.)
    x1, y1 = x0 + bw, y0 + bd
    z1, z2, z3 = 2.85, 5.6, 8.2
    st = 1.35                                                # 三层退台
    a = h.body(x0, y0, x1, y1, 0, z1, w1, base=.3, bt='concd')
    b = h.body(x0, y0, x1, y1, z1, z2, w2)
    c = h.body(x0, y0 + st, x1, y1, z2, z3, w3, col=False, solid=False)
    h.band(b, z1 - .06, .16, .05, h.trim, .012)
    h.band(c, z2 - .05, .12, .035, h.trim)
    # 车库：凹进的卷帘门
    gw = 2.65
    W, L = h.wf(a, 'f')
    t = h.uu(L, .3, gw)
    a.holes[h.sd('f')].append((t, .0, gw, 2.3))
    kk = .5
    k.quad(W.p(t, 0, -kk), W.p(t + gw, 0, -kk), W.p(t + gw, 2.3, -kk), W.p(t, 2.3, -kk), s.get('shutter', 'shut_beige'))
    for u0, sg in ((t, 1), (t + gw, -1)):
        G = Fr(W.p(u0, 0, 0 if sg > 0 else -kk), tuple(-c * sg for c in W.z), W.y, tuple(c * sg for c in W.x))
        k.rect(G.o, G.x, G.y, kk, 2.3, w1, a=.85)
        k.box(W, u0 - (.0 if sg > 0 else .06), 0, -kk, u0 + (.06 if sg > 0 else 0.), 2.3, -kk + .05, 'alu', skip='yYz')
    k.rect(W.p(t, 2.3, -kk), W.x, W.z, gw, kk, 'offwhite', a=.7)
    k.box(W, t, 2.12, -kk, t + gw, 2.3, -kk + .16, 'alu', .01, skip='zY')
    k.box(W, t + gw / 2 - .12, .5, -kk, t + gw / 2 + .12, .55, -kk + .03, 'steel', skip='z')
    # 门
    h.door(a, 'f', gw + 1.15, .3, .95, 2.1, s.get('door', 'd_navy'), 'bronze', lamp=-.32)
    h.steps(x0 + gw + .75, x0 + bw - .1, y0, .9, 'concd', 1, 'g_step', .18)
    t = h.uu(L, gw + .7, bw - gw - .75)
    k.canopy(W, t, t + bw - gw - .75, 2.62, .85, 'bronze', .09, 'wl')
    # 二层正面：转角凸窗和竖窗
    W, L = h.wf(b, 'f')
    t = h.uu(L, .35, 2.7)
    dd = .55
    k.box(W, t, 3.45, 0, t + 2.7, 5.25, dd, w3, skip='z')
    k.box(W, t - .04, 5.25, 0, t + 2.74, 5.35, dd + .05, h.trim, .015, skip='z')
    k.box(W, t - .04, 3.36, 0, t + 2.74, 3.46, dd + .05, h.trim, .015, skip='z')
    Q = W.at(0, 0, dd + .085)
    k.win(Q, t + .35, 3.8, 2., 1.2, s.get('pane', 'pw_room'), 'bronze')
    h.win(b, 'f', 3.75, 3.6, .55, 1.5, 'ps_long', 'bronze', 'fix')
    h.win(b, 'f', 4.6, 3.6, .55, 1.5, 'ps_long', 'bronze', 'fix')
    # 三层露台
    W, L = h.wf(c, 'f')
    q = h.R(x0, y0, x1, y0 + st)
    k.box(F, q[0] - .008, q[1] - .008, z2 - .1, q[2] + .008, q[3] + .02, z2 + .02, 'offwhite', skip='Y', top='g_conc')
    P = [F.p(q[0] + .06, q[3], z2 + .02), F.p(q[0] + .06, q[1] + .06, z2 + .02), F.p(q[2] - .06, q[1] + .06, z2 + .02), F.p(q[2] - .06, q[3], z2 + .02)]
    k.rail(P, 1.1, s.get('railt', 'white'), s.get('rails', 'panel'), far=False)
    k.box(F, q[0], q[1], z2, q[2], q[1] + .1, z2 + 1.1, 'skyl' if s.get('rails', 'panel') == 'panel' else 'white', sink=k.far, skip='z')
    h.win(c, 'f', .8, z2 + .08, 2.6, 2., 'pd_lace', 'bronze', sill=False)
    c0 = h.uu(L, .3, 4.4)
    k.clothes(W.p(c0, z2 + 1.8, .75), W.p(c0 + 4.4, z2 + 1.8, .75), s.get('dry', 'sbts'), seed=h.np)
    for t in (c0 + .1, c0 + 4.3):
        k.box(W, t - .02, z2 + 1.75, 0, t + .02, z2 + 1.79, .85, 'alu', skip='z')
    for fu, tx in s.get('futon', ((3.9, 'f_rose'),)):
        k.futon(W.at(0, 0, st - .06), h.uu(L, fu, .95), z2 + 1.14, .95, tx)
    # 屋顶
    if s.get('top', 'flat') == 'flat':
        k.flatroof(F, rc(*h.R(x0, y0 + st, x1, y1)), z3, .4, 'w_white', h.trim)
        G = h.sp(x0 + 1., 1.7, y0 + 5., z3 - .4)
        k.solar(Fr(G.o, G.x, G.y, G.z).pitch(12), 0, 0, 1, 1, 1.7, 1.1, .3)
        for t in (.1, 1.55):
            k.box(G, t, .05, 0, t + .05, .1, .32, 'alu', skip='z')
            k.box(G, t, 1., 0, t + .05, 1.05, .5, 'alu', skip='z')
        k.antenna(h.P(x1 - .8, y1 - 1., z3 - .4), 70)
        k.cyl(h.at(x1 - 1.4, y0 + 3.2, 0), .16, z3 - .4, z3 + .1, 10, 'alu')
        k.lathe(h.at(x1 - 1.4, y0 + 3.2, z3 + .1), [(.24, 0), (.24, .06), (0, .16)], 10, 'alu')
    else:
        k.shed(F, *h.R(x0, y0 + st, x1, y1), z3, .2, s.get('roof', 'r_slate'), .4, .28, .3, h.trim, w3, 'offwhite', h.trim, z3, low='Y')
    # 侧面和背面
    for f, x in (('l', 0), ('r', .4)):
        h.win(b, f, 1.6 + x, 3.7, 1.3, 1.1, 'lace' if f == 'l' else 'navy', 'bronze')
        h.win(b, f, 5.2 + x, 4.1, .6, .8, 'frost', 'bronze')
        h.win(c, f, 1.5 + x, 6.4, 1.3, 1.1, 'orange' if f == 'l' else 'lace', 'bronze')
        h.win(c, f, 5. + x, 6.7, .6, .8, 'frost', 'bronze')
        h.win(a, f, 5. + x, 1.4, .6, .8, 'frost', 'bronze', grill=True)
    h.eq('ac', b, 'r', 4.1, 3.0, 4.6, wallhung=True)
    h.eq('ac', a, 'l', 3.4, 0., 6.2)
    h.eq('meter', a, 'r', 1., 1.4, w=.2, top=2.7)
    h.eq('gas', a, 'r', 2., .3, w=.3)
    h.eq('vent', b, 'r', 6.4, 5.)
    h.eq('vent', c, 'l', 6.2, 7.6)
    h.win(b, 'b', .7, 3.7, 1.6, 1.1, 'lace', 'bronze')
    h.win(b, 'b', 3.4, 3.9, 1.2, .9, 'frost', 'bronze')
    h.win(c, 'b', .7, 6.4, 1.6, 1.1, 'lemon', 'bronze')
    h.win(c, 'b', 3.4, 6.4, 1.6, 1.1, 'lace', 'bronze')
    h.door(a, 'b', .9, .3, .82, 2.05, 'd_grey', handle='lever')
    h.eq('heater', a, 'b', 2.4, .9, w=.4)
    h.win(a, 'b', 3.5, 1.4, 1.2, .8, 'frost', 'bronze')
    # 雨水管
    for f in 'rl':
        W, L = h.wf(b, f)
        t = h.uu(L, bd - .2 if f == 'r' else .2)
        k.tube([W.p(t, z3 - .2, .06), W.p(t, .1, .06)], .035, 6, h.trim, caps=False)
        for v in (1.2, 4.2, 7.):
            k.box(W, t - .05, v, 0, t + .05, v + .03, .1, h.trim, skip='z')
    h.service(b, 'f', bw - .25, 5.3)
    h.finish()
    return h, a, b


# ================================================================ G 曲尺带院
def lshape(k, **s):
    h = House(k, **s)
    F = h.F
    w, roof = s.get('w1', 'w_sid_mint'), s.get('roof', 'r_slate')
    x0, x1 = s.get('dx', 1.4), s.get('dx', 1.4) + s.get('bw', 11.4)
    y0, y1 = s.get('dy', 8.2), s.get('dy', 8.2) + s.get('bd', 5.4)
    ww, wd = s.get('ww', 4.6), s.get('wd', 4.5)
    bw, bd = x1 - x0, y1 - y0
    ze, z1 = 5.75, 3.0
    a = h.body(x0, y0, x1, y1, 0, ze, w, base=.42, corner=h.trim)
    b = h.body(x1 - ww, y0 - wd, x1, y0, 0, z1, s.get('w2', w), open='b', base=.42, corner=h.trim)
    k.gable(F, *h.R(x0, y0, x1, y1), ze, .5, roof, .55, .4, wall=w, trim=h.trim, gut=h.trim, downs=(0, 2, 3))
    k.gable(F, *h.R(x1 - ww, y0 - wd, x1, y0), z1, .5, roof, .45, .38, wall=s.get('w2', w), trim=h.trim, gut=h.trim, axis='y', downs=())
    for f in 'rbl':
        W, L = h.wf(a, f)
        k.box(W, -.02, 2.98, 0, L + .02, 3.12, .035, h.trim, skip='z')
    W, L = h.wf(a, 'f')
    t = h.uu(L, 0, bw - ww)
    k.box(W, t, 2.98, 0, t + bw - ww, 3.12, .035, h.trim, skip='z')
    # 前翼（客厅或工作间）
    h.win(b, 'f', ww / 2 - 1., .95, 2., 1.5, s.get('pane', 'pw_shop'), kind='case', mull=(4, 1), flowers=s.get('flw', ('yellow', 'blue')))
    W, L = h.wf(b, 'f')
    k.box(W, L / 2 - .3, 3.25, 0, L / 2 + .3, 3.75, .05, h.trim, .012, skip='z', front=('Z', 'louver'))
    h.win(b, 'r', 1.2, 1.3, 1.65, 1.15, 'lace', hood=.35, hoodtex=h.trim)
    h.eq('ac', b, 'r', 3.6, 0., 2.6)
    h.win(b, 'l', .9, .45, 1.75, 2.05, 'pd_plant', sill=False)
    # 主屋：玄关在拐角，露台朝院子
    dx = bw - ww - 1.35
    h.door(a, 'f', dx, .42, .95, 2.12, s.get('door', 'd_blue'), h.trim, lamp=-.3)
    h.steps(x0 + dx - .35, x0 + bw - ww, y0, 1.2, 'conc', 2, 'g_brick', .28)
    W, L = h.wf(a, 'f')
    t = h.uu(L, dx - .5, 1.8)
    k.lean(W, t, t + 1.8, 2.98, 1.1, .3, roof, h.trim, th=.06, side=.03)
    for q in (t + .15,) if not h.m else (t + 1.65,):
        k.beam(W.p(q, 2.35, .02), W.p(q, 2.72, .8), .08, .08, h.trim)
    nx = dx - .75
    h.win(a, 'f', .5, .45, 1.8, 2.05, 'pd_lace', sill=False)
    if nx > 4.6:
        h.win(a, 'f', 2.6, .45, 1.8, 2.05, 'pd_room', sill=False)
    A, B = sorted((h.X(x0 + .25), h.X(x0 + min(nx, 4.7))))
    k.box(F, A, y0 - 1.8, .28, B, y0 - .04, .4, 'wm', .012, top='g_deck')
    for t in (A + .15, B - .15):
        k.box(F, t - .05, y0 - 1.7, -.05, t + .05, y0 - 1.6, .28, 'wd', skip='zZ')
    k.box(F, (A + B) / 2 - .6, y0 - 2.15, -.05, (A + B) / 2 + .6, y0 - 1.8, .2, 'wm', .012, skip='z')
    k.cbox(F, A, y0 - 1.8, -.1, B, y0, .4)
    # 二层
    h.balc(a, 'f', .4, 4.2, 1.1, 3.2, s.get('dry', 'bst'), s.get('futon', ((2.9, 'f_check'),)), 'lace', doors=((.5, 1.7, 'pd_lace'), (2.6, 1., 'ps_plant')), tex=h.trim, style=s.get('rail', 'bars'))
    h.win(a, 'f', bw - ww + .7, 4.2, 1.2, 1.05, 'rose', kind='case')
    h.win(a, 'f', bw - ww + 2.6, 4.2, 1.2, 1.05, 'lace', kind='case')
    h.win(a, 'r', bd / 2 - .8, 4., 1.6, 1.15, 'lace', hood=.3, hoodtex=h.trim)
    h.win(a, 'r', 1.2, 1.5, .6, .8, 'frost', grill=True)
    h.eq('meter', a, 'r', 3.4, 1.45, w=.2, top=2.9)
    h.eq('gas', a, 'r', 2.4, .3, w=.3)
    h.win(a, 'l', bd / 2 - .8, 4., 1.6, 1.15, 'green' if s.get('g', 0) else 'orange', hood=.3, hoodtex=h.trim)
    h.win(a, 'l', bd / 2 - .8, 1.3, 1.6, 1.15, 'lace')
    h.eq('ac', a, 'l', .9, 0., 4.8)
    h.win(a, 'b', 1., 4., 1.65, 1.15, 'lace', bo=1)
    h.win(a, 'b', 5., 4.3, .6, .8, 'frost')
    h.win(a, 'b', 7.6, 4., 1.65, 1.15, 'lemon')
    h.win(a, 'b', .9, 1.35, 1.65, 1.1, 'lace')
    h.door(a, 'b', 4.4, .42, .82, 2.05, 'd_white', handle='lever')
    h.eq('heater', a, 'b', 5.8, .95, w=.4)
    h.eq('fan', a, 'b', 7., 2.2)
    h.win(a, 'b', 7.6, 1.4, 1.3, .8, 'frost')
    h.service(a, 'l', bd - .3, 4.95)
    h.finish()
    return h, a, b


# ================================================================ H 平房
def hiraya(k, **s):
    h = House(k, **s)
    F = h.F
    w, w2, roof = s.get('w1', 'w_shikkui'), s.get('w2', 'w_wood_d'), s.get('roof', 'r_slate')
    x0, y0 = s.get('dx', 1.3), s.get('dy', 5.)
    bw, bd = s.get('bw', 11.8), s.get('bd', 6.8)
    x1, y1 = x0 + bw, y0 + bd
    ze = 2.95
    tr = s.get('trim', 'wd')
    a = h.body(x0, y0, x1, y1, 0, 1.15, w2, base=.38)
    b = h.body(x0, y0, x1, y1, 1.15, ze, w, col=False, solid=False)
    k.cprism(F, rc(*a.r), 1., ze)
    h.band(a, 1.1, .09, .022, tr)
    h.corners(b, tr)
    if s.get('hip', 0):
        zr = k.hip(F, *h.R(x0, y0, x1, y1), ze, .5, roof, .85, tr, 'wl', 'bronze', 0., (0, 3), 1.5, 'w_shikkui')
    else:
        zr = k.gable(F, *h.R(x0, y0, x1, y1), ze, .46, roof, .95, .55, wall=w, trim=tr, gut='bronze', downs=(1, 2, 3))

    def dw(f, u, v, ww, hh, pane, **kw):
        """跨上下两种墙面的门窗洞。"""
        h.win(b, f, u, v, ww, hh, pane, tr, **kw)
        if v < 1.15:
            f2, W, L = h.fr(a, f)
            a.holes[f2].append((h.uu(L, u, ww), v, ww, 1.15 - v))
            b.holes[f2][-1] = (h.uu(L, u, ww), 0., ww, v + hh - 1.15)
    # 缘侧：四扇落地窗、木地板、檐柱、垂下的竹帘
    n = 4 if bw > 11.4 else 3
    for i in range(n):
        dw('f', .45 + i * 1.72, .42, 1.66, 2., ('shoji', 'room', 'lace', 'shoji')[i], sill=False)
    e0, e1 = x0 + .25, x0 + .6 + n * 1.72
    A, B = sorted((h.X(e0), h.X(e1)))
    k.box(F, A, y0 - 1.05, .26, B, y0 - .04, .4, 'wm', .015, top='g_deck')
    m = 4
    for i in range(m):
        t = A + .12 + (B - A - .24) * i / (m - 1)
        k.box(F, t - .055, y0 - .95, .4, t + .055, y0 - .84, 2.5, tr, .01, skip='zZ')
        k.box(F, t - .1, y0 - 1.0, -.05, t + .1, y0 - .8, .26, 'conc', .015, skip='z')
    k.beam(F.p(A, y0 - .9, 2.48), F.p(B, y0 - .9, 2.48), .1, .16, tr)
    W, L = h.wf(b, 'f')
    sp = (B - A - .24) / (m - 1)                             # 竹帘挂在两根檐柱之间、柱子里侧
    q, qw = A + .12 + sp * (1 if not h.m else m - 3) + .08 - a.r[0], sp - .16
    for sg, zz in ((1, .01), (-1, 0)):
        P = [W.p(q, 1.2, .74 + zz), W.p(q + qw, 1.2, .74 + zz), W.p(q + qw, 2.4, .78 + zz), W.p(q, 2.4, .78 + zz)]
        k.quad(*(P if sg > 0 else [P[1], P[0], P[3], P[2]]), 'sudare', g=(.3, .3, 0, 0))
    k.box(F, h.X((e0 + e1) / 2) - .55, y0 - 1.62, -.05, h.X((e0 + e1) / 2) + .55, y0 - 1.15, .19, 'conc', .04, skip='z')
    k.cbox(F, A, y0 - 1.05, -.1, B, y0, .4)
    # 玄关
    dx = bw - 2.7
    f2, W, L = h.fr(a, 'f')
    q = h.uu(L, dx, 1.3)
    a.holes[f2].append((q - .05, .4, 1.4, .75))
    b.holes[f2].append((q - .05, 0., 1.4, 1.4))
    f3, Wd, _ = h.fr(a, 'f', .4)
    k.door(Wd, q, 1.3, 2.1, 'd_koushi', tr, handle='pull')
    k.wlamp(W, h.uu(L, dx - .35), 2.05)
    h.steps(x0 + dx - .4, x0 + dx + 1.7, y0, 1.1, 'conc', 2, 'g_step', .26)
    # 侧面、背面
    dw('r', 1.2, 1.3, 1.6, 1.05, 'lace', hood=.35, hoodtex=tr)
    dw('r', 4.2, 1.5, .6, .75, 'frost', grill=True)
    h.eq('meter', b, 'r', .4, 1.5, w=.2, top=2.7)
    h.eq('gas', a, 'r', 3.4, .3, w=.3)
    dw('l', 1., 1.3, 1.6, 1.05, 'plant')
    dw('l', 4.2, 1.3, 1.3, 1.05, 'lace')
    h.eq('ac', a, 'l', 3.4, 0., 2.4)
    dw('b', 1., 1.35, 1.3, .8, 'frost')
    h.eq('fan', b, 'b', 2.8, 2.2)
    h.eq('heater', b, 'b', 3.4, 1.2, w=.4)
    dw('b', 4.6, 1.3, 1.65, 1.05, 'lace')
    dw('b', 7.4, .42, 1.75, 2., 'lace', sill=False)
    dw('b', bw - 1.6, 1.5, .6, .75, 'frost')
    k.antenna(h.P(x0 + 2.2, (y0 + y1) / 2, zr + .2), 15)
    h.service(b, 'f', bw - .3, 2.75)
    h.finish()
    return h, a, b


# ================================================================ I 两代居
def nisetai(k, **s):
    h = House(k, **s)
    F = h.F
    w1, w2, roof = s.get('w1', 'w_tile_brick'), s.get('w2', 'w_white'), s.get('roof', 'r_slate')
    x0, y0 = s.get('dx', 1.3), s.get('dy', 4.8)
    bw, bd = s.get('bw', 9.4), s.get('bd', 7.2)
    x1, y1 = x0 + bw, y0 + bd
    z2, ze = 3.0, 5.8
    a = h.body(x0, y0, x1, y1, 0, z2, w1, base=.4)
    u = h.body(x0, y0, x1, y1, z2, ze, w2, corner=h.trim)
    h.band(a, z2 - .06, .16, .058, h.trim, .012)
    k.gable(F, *h.R(x0, y0, x1, y1), ze, .42, roof, .6, .42, wall=w2, trim=h.trim, gut=h.trim, downs=(0, 1, 2, 3))
    if s.get('solar', 1):
        c = 1 / math.sqrt(1 + .42 ** 2)
        S = Fr(F.p(h.R(x0 + 1.4, 0, x0 + 1.4 + 5.15, 0)[0], y0 + .55, ze + .55 * .42), F.x, F.d(0, c, .42 * c), F.d(0, -.42 * c, c))
        k.solar(S, 0, 0, 5, 1, 1., 1.6, .2)
    # 一层
    h.door(a, 'f', bw - 1.7, .42, .95, 2.1, s.get('door', 'd_oak'), 'bronze', lamp=-.3)
    h.steps(x0 + bw - 2.2, x0 + bw - .3, y0, 1.1, 'conc', 2, 'g_conc', .28)
    h.win(a, 'f', .7, .45, 1.8, 2.05, s.get('pane', 'pd_lace'), sill=False)
    h.win(a, 'f', 3.2, .45, 1.8, 2.05, 'pd_plant', sill=False)
    h.win(a, 'f', 5.7, 1.35, 1.2, 1.1, 'blind')
    # 二层长阳台
    h.balc(u, 'f', .3, 6.6, 1.25, 3.12, s.get('dry', 'sttbs'), s.get('futon', ((.5, 'f_dot'), (1.7, 'f_sky'))), 'lace', doors=((.5, 1.75, 'pd_lace'), (3.6, 1.75, 'pd_rose')), style=s.get('rail', 'bars'), tex=s.get('railt', 'white'), solid=s.get('solid', 0.))
    h.win(u, 'f', bw - 2., 4.1, 1.2, 1.1, 'lace')
    # 外楼梯：沿右墙从后往前上到二层的门
    sw, n = 1.05, 19
    rise = 3.08 / n
    ty = .235
    ys = y0 + 1.5
    X = x1 + .06
    ye = ys + n * ty
    W, L = h.wf(u, 'r')
    st = s.get('stair', 'steel')
    for i in range(n - 1):                                   # 从 y 大的一头起步，往街面方向上
        q = h.R(X, ye - (i + 1) * ty, X + sw, ye - i * ty + .03)
        k.box(F, q[0] + .02, q[1], (i + 1) * rise - .04, q[2] - .02, q[3], (i + 1) * rise, st, skip='xX')
    for e in (0., sw):
        p, q = h.P(X + e, ye + .1, -.02), h.P(X + e, ys, 3.08 - .06)
        k.beam(p, q, .05, .24, st, .008)
    q = h.R(X, ys - 1.25, X + sw, ys + .02)
    k.box(F, q[0], q[1], 2.96, q[2], q[3], 3.08, st, .01)
    for yy in (ys - 1.18, ys - .06):
        q = h.P(X + sw - .06, yy)
        k.tube([q, h.P(X + sw - .06, yy, 2.96)], .045, 8, st, caps=False)
        k.box(h.at(X + sw - .06, yy), -.12, -.12, -.02, .12, .12, .04, 'conc', skip='z')
    k.rail([h.P(X + sw, ye - .05, 0), h.P(X + sw, ys, 3.08)], 1.05, st, 'pipe', post=1.4, far=False, ends=False)
    P = [h.P(X + sw, ys, 3.08), h.P(X + sw, ys - 1.22, 3.08), h.P(X, ys - 1.22, 3.08)]
    k.rail(P, 1.05, st, 'bars', .13, 9, far=False)
    q = h.R(X - .06, ys - 1.25, X + sw + .06, ye + .15)
    k.cbox(F, q[0], q[1], -.1, q[2], q[3], 2.2)
    k.box(F, q[0], q[3] - .3, 0, q[2], q[3], .3, st, skip='zxXyYZ', sink=k.far)
    h.door(u, 'r', .5, 3.1, .9, 2.1, s.get('door2', 'd_mint'), 'bronze', lamp=1.2)
    t = h.uu(L, .2, 1.5)
    k.canopy(W, t, t + 1.5, 5.36, .95, h.trim, .08, 'offwhite')
    # 侧面、背面
    h.win(u, 'r', 3.6, 4., 1.5, 1.1, 'navy')
    h.win(a, 'r', 5.9, 1.5, .6, .8, 'frost', grill=True)
    h.win(a, 'l', 1.2, 1.3, 1.65, 1.15, 'lace', hood=.35, hoodtex=h.trim)
    h.win(a, 'l', 4.8, 1.5, .6, .8, 'frost')
    h.win(u, 'l', 1.2, 4., 1.65, 1.15, 'orange', bo=1)
    h.win(u, 'l', 5., 4.2, .6, .8, 'frost')
    h.eq('ac', a, 'l', 3.8, 0., 2.6)
    h.eq('ac', u, 'l', 4.1, 3.2, 5., wallhung=True)
    for i in range(2):
        h.eq('meter', a, 'l', 6.2 + i * .28, 1.4, w=.2, top=2.8)
        h.eq('gas', a, 'l', .3 + i * .4, .3, w=.3)
        h.eq('heater', a if i == 0 else a, 'b', 3.2 + i * .6, .9, w=.4)
    h.win(a, 'b', .8, 1.35, 1.65, 1.1, 'lace')
    h.door(a, 'b', 4.8, .42, .82, 2.05, 'd_grey', handle='lever')
    h.win(a, 'b', 6.6, 1.35, 1.65, 1.1, 'lace')
    h.win(u, 'b', .8, 4., 1.65, 1.15, 'lace', bo=1)
    h.win(u, 'b', 4., 4.2, .6, .8, 'frost')
    h.win(u, 'b', 6.6, 4., 1.65, 1.15, 'plant')
    h.eq('fan', a, 'b', 2.8, 2.2)
    h.service(u, 'f', bw - .25, 5.12)
    h.finish()
    return h, a, u
