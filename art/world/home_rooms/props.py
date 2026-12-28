"""小道具：书、杯子、鞋袜、植物、衣服、包、线材……都用本地坐标，正面朝 -Y，底在 z=0。单位米。"""
import math
import random

import numpy as np

from geo import *
from paint import PNAMES
import tex_home as TH

HUV = TH.home_uv()
SUV = TH.screen_uv()
R = random.Random(303)


# ------------------------------------------------------------ 贴图映射

def tex(p, name, axis='-y', uv=None):
    """给零件某个朝向的大面贴图集里的图"""
    return pocket(p, uv or HUV[name], axis)


def planar(p, name, axis='-y', uv=None, flipu=False):
    """整个零件按投影铺一张图（袋子、软包装）"""
    U, W = {'-y': (0, 2), '+z': (0, 1), '-x': (1, 2), '+x': (1, 2)}[axis]
    r = uv or HUV[name]
    a, b = p.v[:, U], p.v[:, W]
    q = np.where(p.f < 0, 0, p.f)
    u = (a - a.min()) / (np.ptp(a) + 1e-9)
    if flipu:
        u = 1 - u
    w = (b - b.min()) / (np.ptp(b) + 1e-9)
    p.uv = np.stack([r[0] + u[q] * (r[2] - r[0]), r[1] + w[q] * (r[3] - r[1])], -1)
    p.col = None
    return p


def wrap_uv(p, name=None, uv=None, turns=1.0, a0=0.0):
    """圆柱面绕一圈铺图（罐子标签），侧面才用"""
    r = uv or HUV[name]
    q = np.where(p.f < 0, 0, p.f)
    an = (np.arctan2(p.v[:, 1], p.v[:, 0]) / math.tau + a0) % 1.0
    A = an[q]
    A = np.where(A - A[:, :1] > .5, A - 1, A)
    A = np.where(A - A[:, :1] < -.5, A + 1, A)
    A = A * turns
    A = A - np.floor(A.min(1, keepdims=True))
    A = np.clip(A, 0, 1)
    z = p.v[:, 2]
    w = (z - z.min()) / (np.ptp(z) + 1e-9)
    p.uv = np.stack([r[0] + A * (r[2] - r[0]), r[1] + w[q] * (r[3] - r[1])], -1)
    p.col = None
    return p


def wd(p, tone='oak', g=None, rng=None):
    """木纹：g 是纹路方向（默认最长的一边），棱边用更亮的那条"""
    rng = rng or R
    ext = np.ptp(p.v, axis=0)
    gi = 'xyz'.index(g) if g else int(np.argmax(ext))
    v0, v1, ve = TH.wood_uv(tone)
    n, _ = face_normals(p.v, p.f)
    ax = np.argmax(np.abs(n), 1)
    q = np.where(p.f < 0, 0, p.f)
    P = p.v[q]
    u = np.zeros(q.shape)
    w = np.zeros(q.shape)
    ou, ov = rng.random(), rng.random()
    for a in range(3):
        s = ax == a
        if not s.any():
            continue
        if a == gi:                               # 端面：横过来取一小条
            al, ac = [i for i in range(3) if i != a]
        else:
            al, ac = gi, [i for i in range(3) if i not in (a, gi)][0]
        lo, sp = p.v[:, ac].min(), max(ext[ac], 1e-6)
        k = min(1.0, .77 / sp)
        off = ov * (.8 - sp * k) if a != gi else .4 * ov
        u[s] = P[s][:, :, al] / 1.75 + ou
        w[s] = v1 - (np.clip(off + (P[s][:, :, ac] - lo) * k, 0, .8)) / .8 * (v1 - v0)
    e = p.e
    if e.any():
        w[e] = ve
        u[e] = P[e][:, :, gi] / 1.75 + ou
    base = np.floor(u.min(1, keepdims=True))
    p.uv = np.stack([u - base, w], -1)
    p.m, p.col = 'M_wood', None
    return p


def sf(p, cell, size=1.0, ax='xz', org=None, rot90=False):
    """布料、砖面：按平面投影铺 surf 里的一格；尺寸超过一格时按面分格重复"""
    r = TH.surf_uv(cell)
    A, B = ['xyz'.index(c) for c in ax]
    q = np.where(p.f < 0, 0, p.f)
    o = p.v.min(0) if org is None else np.array(org, float)
    a, b = (p.v[:, A] - o[A]) / size, (p.v[:, B] - o[B]) / size
    if rot90:
        a, b = b, a
    a, b = a[q], b[q]
    a = a - np.floor(a.min(1, keepdims=True) + 1e-5)
    b = b - np.floor(b.min(1, keepdims=True) + 1e-5)
    a, b = np.clip(a, 0, 1), np.clip(b, 0, 1)
    p.uv = np.stack([r[0] + a * (r[2] - r[0]), r[1] + b * (r[3] - r[1])], -1)
    p.m, p.col = 'M_surf', None
    return p


def sfg(P, cell, size, nu=None):
    """位置网格做布面：UV 按弧长铺，褶皱不拉伸贴图"""
    P = np.asarray(P, float)
    p = sheet(P)
    du = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]
    dv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))]
    r = TH.surf_uv(cell)
    U = np.repeat(du[:, None], P.shape[1], 1).reshape(-1) / size
    V = np.repeat(dv[None, :], P.shape[0], 0).reshape(-1) / size
    a, b = U[p.f], V[p.f]
    a = np.clip(a - np.floor(a.min(1, keepdims=True) + 1e-5), 0, 1)
    b = np.clip(b - np.floor(b.min(1, keepdims=True) + 1e-5), 0, 1)
    p.uv = np.stack([r[0] + a * (r[2] - r[0]), r[1] + b * (r[3] - r[1])], -1)
    p.m = 'M_surf'
    return p


def decal(name, w, h=None, uv=None, m=None):
    """贴片：正面朝 -Y，中心在原点"""
    r = uv or HUV[name]
    if h is None:
        px = {n: (a, b) for n, a, b, _, _ in TH.HOME}
        h = w * px[name][1] / px[name][0]
    return quad(w, h, r, m).ghost()


# ------------------------------------------------------------ 书

PXW = {n: w for n, w, h, _, _ in TH.HOME}


def book(i, h=.21, d=.15, x=0.0, lean=0.0):
    """竖着的一本书，书脊朝 -Y，左下角在 x"""
    n = 'book%d' % (i % len(TH.BOOKS))
    w = PXW[n] / 190 * .20
    r = HUV[n]
    V = [(0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h), (0, d, 0), (w, d, 0), (w, d, h), (0, d, h)]
    p = Part(V, [(0, 1, 2, 3), (4, 0, 3, 7), (1, 5, 6, 2)], ang=20)
    c = r[0] + (r[2] - r[0]) * .16
    p.uv = np.array([[(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]] + [[(c, r[1] + .002), (c + .0008, r[1] + .002), (c + .0008, r[3] - .002), (c, r[3] - .002)]] * 2)
    t = Part([(.002, .003, h - .003), (w - .002, .003, h - .003), (w - .002, d, h - .003), (.002, d, h - .003)], [(0, 1, 2, 3)], col='paper')
    g = Grp([p, t])
    if lean:
        g.ry(lean)
    g.move(x, 0, 0)
    return g, w


def bookrow(x0, x1, d=.15, h=(.17, .235), rng=None, fill=1.0, lean=True, ids=None):
    """一排书。返回零件；剩的空位里最后一本斜靠"""
    rng = rng or R
    g, x = Grp(), x0
    end = x0 + (x1 - x0) * fill
    pool = list(ids) if ids else rng.sample(range(len(TH.BOOKS)), len(TH.BOOKS))
    k = 0
    while True:
        i = pool[k % len(pool)]
        k += 1
        hh = rng.uniform(*h)
        w = PXW['book%d' % i] / 190 * .20
        if x + w > end:
            break
        b, w = book(i, hh, d * rng.uniform(.84, 1.0), x)
        g.add(b.move(0, rng.uniform(0, .012), 0))
        x += w + .0015
    if lean and end < x1 - .06:
        b, w = book(pool[k % len(pool)], h[0], d * .9)
        g.add(b.ry(-15).move(x + .052, .004, 0))
    return g


def bookflat(i, w=.15, l=.21, z=0.0, rz=0.0, cover=None, th=None):
    """平放的书，书脊朝 -Y"""
    n = 'book%d' % (i % len(TH.BOOKS))
    r = HUV[n]
    th = th or PXW[n] / 190 * .20
    b = box(-l / 2, -w / 2, 0, l / 2, w / 2, th, 0, 'b')
    n_, _ = face_normals(b.v, b.f)
    g = Grp()
    for k in range(len(b.f)):
        q = Part(b.v[b.f[k]], [(0, 1, 2, 3)], ang=20)
        nn = n_[k]
        if nn[1] < -.5:                            # 书脊，竖排转成横的
            q.uv = np.array([[(r[2], r[3] - (c[0] + l / 2) / l * (r[3] - r[1])) if c[2] > th / 2 else (r[0], r[3] - (c[0] + l / 2) / l * (r[3] - r[1])) for c in q.v]])
        elif nn[2] > .5:
            if cover:
                cr = HUV[cover]
                q.uv = np.array([[(cr[0] + (c[1] + w / 2) / w * (cr[2] - cr[0]), cr[3] - (c[0] + l / 2) / l * (cr[3] - cr[1])) for c in q.v]])
            else:
                c0 = r[0] + (r[2] - r[0]) * .16
                q.uv = np.array([[(c0, r[1] + .003), (c0 + .001, r[1] + .003), (c0 + .001, r[1] + .006), (c0, r[1] + .006)]])
        else:
            q.col = 'paper'
        g.add(q)
    return g.rz(rz).move(0, 0, z), th


def bookstack(ids, rng=None, w=.155, l=.215, cover=None):
    rng = rng or R
    g, z = Grp(), 0
    for k, i in enumerate(ids):
        b, th = bookflat(i, w * rng.uniform(.88, 1.04), l * rng.uniform(.9, 1.04), z, rng.uniform(-9, 9), cover if k == len(ids) - 1 else None)
        g.add(b)
        z += th + .0005
    return g


# ------------------------------------------------------------ 杯碗瓶罐

def mug(col='white', r=.042, h=.092, band=None, fill=None, seg=18):
    g = Grp()
    g.add(lathe([(r * .82, 0), (r * .96, .006), (r, .02), (r, h), (r - .005, h), (r - .006, .03 if fill else .012), (0, .03 if fill else .012)], seg, col=col, edge=(3,)))
    if band:
        g.add(lathe([(r + .0012, h * .42), (r + .0012, h * .64)], seg, col=band))
    if fill:
        g.add(lathe([(r - .005, h * .55), (0, h * .55)], seg, col=fill))
    t = np.linspace(-80, 80, 8)
    g.add(tube([(r - .003 + .027 * math.cos(math.radians(a)), 0, h * .5 + .028 * math.sin(math.radians(a))) for a in t], .0052, 6, col=col))
    return g


def glass_cup(r=.034, h=.10, col='ice'):
    return Grp([lathe([(r * .85, 0), (r, h), (r - .003, h), (r * .82, .01), (0, .01)], 12, col=col, edge=(1,))])


def plate(r=.11, col='white', rim=None, seg=18):
    g = Grp([lathe([(r * .55, 0), (r * .62, .004), (r, .018), (r, .021), (r * .62, .009), (0, .008)], seg, col=col, edge=(2,))])
    if rim:
        g.add(lathe([(r * .985, .0205), (r * .88, .0178)], seg, col=rim).flip().move(0, 0, .0012))
    return g


def bowl(r=.065, h=.055, col='navy', inner='white', seg=16):
    a = [(0, .002), (r * .42, .002), (r * .45, 0), (r * .5, .006), (r * .82, h * .5), (r, h)]
    return Grp([lathe(a, seg, col=col), lathe([(r, h), (r - .005, h), (r * .78, h * .5), (r * .4, .012), (0, .010)], seg, col=inner, edge=(0,))])


def can(label='soda', r=.033, h=.118, seg=16, lie=False):
    g = Grp()
    g.add(lathe([(r * .82, 0), (r, .010)], seg, col='chrome'))
    g.add(wrap_uv(lathe([(r, .010), (r, h - .014)], seg), label))
    g.add(lathe([(r, h - .014), (r * .84, h - .003), (r * .84, h), (r * .78, h - .004), (0, h - .004)], seg, col='chrome', edge=(2,)))
    g.add(cbox(0, .008, h - .004, .014, .02, .002, 0, 'b', col='silver'))
    if lie:
        g.add(lathe([(0, .007), (r * .70, .005), (r * .82, 0)], seg, col='silver'))
        g.ry(90).move(0, 0, r)
    return g


def pet(label='tea', liquid='amber', r=.032, h=.215, lie=False, empty=False, seg=14):
    """塑料瓶"""
    b = 'ice' if empty else liquid
    g = Grp()
    g.add(lathe([(r * .8, 0), (r, .008), (r, h * .34)], seg, col=b))
    g.add(wrap_uv(lathe([(r + .0008, h * .34), (r + .0008, h * .62)], seg), label))
    g.add(lathe([(r, h * .62), (r, h * .70), (r * .74, h * .84), (r * .40, h * .90), (r * .40, h * .925)], seg, col='ice'))
    g.add(cyl(r * .46, h * .075, 10, .002, col='white').move(0, 0, h * .925))
    if lie:                                          # 躺着看得到瓶底
        g.add(lathe([(0, .006), (r * .45, .001), (r * .8, 0)], seg, col=b))
        g.ry(90).move(0, 0, r)
    return g


def cupnoodle(open_=True):
    g = Grp()
    g.add(wrap_uv(lathe([(.034, 0), (.047, .105)], 18), 'cupnoodle'))
    g.add(lathe([(.047, .105), (.050, .106), (.050, .110), (.045, .110), (.044, .07), (0, .07)], 18, col='white', edge=(2,)))
    if open_:
        g.add(lathe([(.0445, .072), (0, .072)], 14, col='curry').move(0, 0, .001))
        P, y, z = [], .046, .110                    # 掀开卷起来的盖子
        for v in np.linspace(0, 1, 8):
            hw = .046 * math.sqrt(max(.02, 1 - (2 * v - 1) ** 2))
            P.append([(u * hw, y, z) for u in (-1, -.5, 0, .5, 1)])
            a = math.radians(55 + 85 * v)
            y, z = y + math.cos(a) * .0125, z + math.sin(a) * .0125
        g.add(sheet(np.array(P), 'silver', 75).both(.0006))
        for s, z in ((-.007, .1120), (.009, .1172)):   # 一次性筷子，一根压着一根
            g.add(box(-.0032, -.12, 0, .0032, .10, .005, .001, col='straw').rz(8 + s * 900).move(s, 0, z))
    return g


def pencup(col='navy', n=5, rng=None, tall=.10):
    rng = rng or R
    g = Grp([lathe([(.034, 0), (.038, .004), (.038, tall), (.034, tall), (.033, .01), (0, .01)], 12, col=col, edge=(2,))])
    cs = ['red', 'blue', 'mustard', 'green', 'black', 'pink', 'white', 'orange']
    for i in range(n):
        a, t = rng.uniform(0, 360), rng.uniform(8, 19)
        c = rng.choice(cs)
        q = Grp([cyl(.0038, .15, 6, col=c), lathe([(.0038, .15), (.0012, .162), (0, .163)], 6, col='straw' if i % 2 else c)])
        if i == 0:
            q = Grp([box(-.012, -.0016, 0, .012, .0016, .17, .001, col='steel')])
        g.add(q.ry(t).rz(a).move(-.010 * math.cos(math.radians(a)), -.010 * math.sin(math.radians(a)), .012))
    return g


# ------------------------------------------------------------ 鞋袜、线

def shoe(col='brown', sole='choco', inn='soil', L=.275, W=.098, kind='loafer', trim=None):
    """一只鞋，脚尖朝 -Y，脚跟在 +Y"""
    ts = np.array([0, .05, .13, .24, .36, .46, .56, .68, .80, .90, .97, 1.0])
    hw = np.interp(ts, [0, .06, .2, .4, .6, .75, .9, .97, 1], [.30, .62, .76, .74, .90, 1.0, .86, .52, .16]) * W / 2
    hh = np.interp(ts, [0, .06, .3, .45, .56, .7, .85, 1], [.058, .070, .060, .066, .078, .058, .046, .022] if kind == 'loafer' else [.070, .084, .072, .080, .092, .066, .052, .026])
    op = np.interp(ts, [0, .04, .10, .40, .47, .5, 1], [0, .55, .74, .72, .30, 0, 0])
    z0 = .018 if kind == 'loafer' else .026
    out, inside = [], []
    for t, w, h, o in zip(ts, hw, hh, op):
        y = L / 2 - t * L
        a = [(-w, z0), (-w * 1.03, z0 + h * .40), (-w * .88, z0 + h * .82), (-w * max(o, .34), z0 + h)]
        out.append([(x, y, z) for x, z in a] + [(-x, y, z) for x, z in a[::-1]])
        dp = z0 + .012 if o > .5 else z0 + h * (1 - o * .6)
        inside.append([(-w * max(o, .34), y, z0 + h), (-w * max(o, .34) * .84, y, (dp + z0 + h) / 2 if o > .1 else z0 + h * 1.01), (0, y, dp if o > .1 else z0 + h * 1.045),
                       (w * max(o, .34) * .84, y, (dp + z0 + h) / 2 if o > .1 else z0 + h * 1.01), (w * max(o, .34), y, z0 + h)])
    out, inside = np.array(out), np.array(inside)
    g = Grp([sheet(out[:, :4], col, 75), sheet(out[:, 4:], col, 75)])
    k = 6
    for e, fl in ((0, 1), (-1, 0)):                 # 鞋跟、鞋尖封口
        q = Part(out[e], [(0, i, i + 1) for i in range(1, 7)], ang=75, col=col)
        g.add(q.flip() if (face_normals(q.v, q.f)[0][:, 1].sum() > 0) != bool(fl) else q)
    g.add(sheet(inside[:k], inn, 75), sheet(inside[k - 1:], trim or col, 75))
    S = []
    for t, w in zip(ts, hw):
        y = L / 2 - t * L
        y += .004 if t == 0 else -.004 if t == 1 else 0
        w = w + .004
        S.append([(-w, y, 0), (-w, y, z0), (-w + .006, y, z0 + .002)])
    S = np.array(S)
    M = S * (-1, 1, 1)
    g.add(sheet(S, sole, 60), sheet(M, sole, 60, flip=True))
    for e in (0, -1):
        r = [S[e][j] for j in range(3)] + [M[e][j] for j in (2, 1, 0)]
        q = Part(r, [(0, 1, 4, 5), (1, 2, 3, 4)], col=sole)
        n, _ = face_normals(q.v, q.f)
        g.add(q.flip() if n[0][1] * (1 if e == 0 else -1) < 0 else q)
    if kind == 'sneaker':
        for i in range(4):                          # 鞋带
            y = L / 2 - (.50 + i * .055) * L
            z = z0 + float(np.interp(.50 + i * .055, ts, hh)) * 1.02
            g.add(tube([(-.018, y, z - .001), (0, y - .002, z + .006), (.018, y, z - .001)], .0026, 5, col='white'))
        for s in (-1, 1):                           # 侧面色条
            g.add(sheet(np.array([[(s * (float(np.interp(t, ts, hw)) * 1.035 + .0015), L / 2 - t * L, z0 + float(np.interp(t, ts, hh)) * (.16 + .52 * u)) for u in (0, 1)] for t in (.36, .42, .48, .54)]), trim or 'green', flip=s > 0))
    else:
        t = .56
        w, h = float(np.interp(t, ts, hw)), float(np.interp(t, ts, hh))
        g.add(tube([(-w * .92, L / 2 - t * L, z0 + h * .84), (-w * .4, L / 2 - t * L, z0 + h * 1.09), (w * .4, L / 2 - t * L, z0 + h * 1.09), (w * .92, L / 2 - t * L, z0 + h * .84)], 1, 6, flat=(.026, .006), col=col))
    return g


def pair(fn, gap=.115, **kw):
    a, b = fn(**kw), fn(**kw)
    return Grp().add(a.rz(3).move(-gap / 2), b.rz(-4).move(gap / 2, .006))


def slipper(col='sage', sole='latte'):
    g = Grp()
    L, W = .27, .10
    ts = np.linspace(0, 1, 9)
    hw = np.interp(ts, [0, .1, .35, .7, .9, 1], [.45, .8, .78, 1, .8, .35]) * W / 2
    P = [(w, L / 2 - t * L) for t, w in zip(ts, hw)]
    poly = [(x, y) for x, y in P[::-1]] + [(-x, y) for x, y in P]
    g.add(prism(poly, 0, .018, .004, col=sole))
    A = []
    for t in np.linspace(.42, .86, 5):
        w = float(np.interp(t, ts, hw)) + .003
        h = .062 - .03 * abs(t - .55) * 2
        A.append([(w * math.cos(a), L / 2 - t * L, .012 + h * math.sin(a)) for a in np.linspace(0, math.pi, 8)])
    g.add(sheet(np.array(A), col, 75).both(.004))
    return g


def sock(col='shirt', band='green', bend=70, L=.21, seed=0):
    """一只丢在地上的袜子"""
    r = random.Random(seed)
    b = math.radians(bend)
    pts = [(0, 0, .016), (0, -.05, .018), (0, -.095, .020), (math.sin(b) * .03, -.12 - .01, .020), (math.sin(b) * .075, -.12 - math.cos(b) * .045, .017), (math.sin(b) * .115, -.12 - math.cos(b) * .07, .012)]
    C = curve(pts, 11)
    C[:, 2] += [r.uniform(-.004, .006) for _ in C]
    rr = np.interp(np.linspace(0, 1, 11), [0, .1, .45, .6, .9, 1], [.95, 1.0, .92, 1.06, .92, .5])
    p = tube(C, rr, 8, col=col, flat=(.082, .034))
    p.v[:, 2] = np.maximum(p.v[:, 2], .001)
    C2 = C[:3].copy()
    C2[0] += (0, .003, 0)                         # 罗口比袜筒长一点，两层的口不贴在同一个面上
    c2 = tube(C2, rr[:3] * 1.04, 8, col=band, flat=(.082, .034))
    c2.v[:, 2] = np.maximum(c2.v[:, 2], .0015)
    return Grp([p, c2])


def cable(pts, r=.0028, n=None, col='cable', seg=5):
    return tube(curve(pts, n or max(8, len(pts) * 5)), r, seg, col=col)


def coil(r, turns, th=.003, col='cable', z=.003, n=22):
    t = np.linspace(0, math.tau * turns, int(n * turns))
    q = r * (1 + .12 * np.sin(t * .37 + 1))
    return tube(np.c_[q * np.cos(t), q * np.sin(t) * .8, z + th * 1.1 * (t / math.tau) * .6 + .002 * np.sin(t * 2.3)], th, 5, col=col)


# ------------------------------------------------------------ 植物

def leaf(L, W, droop=.5, fold=.25, col='leaf', nu=3, tip=1.0, twist=0.0):
    """一片叶子：从原点往 +X 长，往下垂；两面都做"""
    P = []
    for t in np.linspace(0, 1, nu + 1):
        w = W / 2 * math.sin(math.pi * min(1, t ** .72)) * (1 if t < .999 else 0) + (.0006 if t in (0, 1) else 0)
        x = L * t * (1 - .12 * droop * t)
        z = L * (.32 * t - (droop * .62 + .12) * t * t)
        P.append([(x, -w, z + fold * w), (x, 0, z), (x, w, z + fold * w)])
    p = sheet(np.array(P), col, 75, flip=True)
    if p.v[:, 2].size and face_normals(p.v, p.f)[0][:, 2].mean() < 0:
        p.flip()
    if twist:
        p.rx(twist)
    return p.both(.0004)


def pot(r=.12, h=.2, col='white', saucer=True, seg=18, rim=True, band=None):
    g = Grp()
    k = r * .10
    g.add(lathe([(r * .70, .008), (r * .74, .012), (r * .95, h - k * 1.4), (r, h - k * 1.4), (r, h), (r - k, h), (r - k * 1.1, h - .02), (0, h - .02)] if rim else
                [(r * .70, .004), (r * .76, .01), (r, h), (r - k, h), (r - k * 1.1, h - .02), (0, h - .02)], seg, col=col, edge=(4,) if rim else (2,)))
    g.add(lathe([(r - k * 1.05, h - .018), (0, h - .012)], seg, col='soil').move(0, 0, .001))
    if band:
        g.add(lathe([(r * .86 + .001, h * .40), (r * .905 + .001, h * .58)], seg, col=band))
    if saucer:
        g.add(lathe([(r * .78, 0), (r * .92, .012), (r * .88, .014), (0, .008)], seg, col=col if col != 'white' else 'linen', edge=(1,)))
    return g


def rubber(h=1.35, n=26, seed=1, pr=.17, ph=.30, col='white'):
    """橡皮树：一根主干加大椭圆叶"""
    r = random.Random(seed)
    g = pot(pr, ph, col)
    top = curve([(0, 0, ph - .03), (.02, .01, h * .45), (-.03, .02, h * .72), (.01, 0, h)], 9)
    g.add(tube(top, np.linspace(.014, .006, 9), 7, col='bark'))
    b = curve([top[3], top[3] + (.10, -.05, .16), top[3] + (.15, -.08, .36)], 6)
    g.add(tube(b, np.linspace(.009, .005, 6), 6, col='bark'))
    for i in range(n):
        t = (i + .6) / n
        base = top[0] + (top[-1] - top[0]) * 0 + np.array([np.interp(.26 + .74 * t, np.linspace(0, 1, 9), top[:, k]) for k in range(3)])
        if i % 4 == 1:
            base = b[min(5, 2 + i // 4)]
        L = r.uniform(.27, .36) * (1.12 - .42 * t)
        q = leaf(L, L * .54, .55 * (1 - t) + .1, .22, r.choice(['leaf', 'leaf3', 'leaf', 'leaf2']), 5)
        g.add(q.ry(-35 * t - 8).rz(i * 137.5 + r.uniform(-14, 14)).move(*base).sway(lambda v, z=base[2]: np.full(len(v), .06 + .10 * min(1, z / h))))
    return g


def monstera(h=.85, n=9, seed=3, pr=.15, ph=.26, col='terra'):
    """龟背竹：带缺口的大心形叶"""
    r = random.Random(seed)
    g = pot(pr, ph, col)
    for i in range(n):
        a = i * 137.5 + r.uniform(-12, 12)
        t = (i + .5) / n
        H, out = h * (.62 + .46 * t), .10 + .24 * (1 - t) + r.uniform(0, .05)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        st = curve([(0, 0, ph - .03), (ca * out * .35, sa * out * .35, H * .62), (ca * out, sa * out, H)], 6)
        g.add(tube(st, .005, 5, col='moss'))
        L = r.uniform(.20, .27) * (1.1 - .25 * t)
        o = []
        for k in range(25):                         # 外轮廓：宽叶瓣之间夹窄裂口
            u = k / 24 * 2 - 1
            th = u * math.pi * .95
            rad = L * (.60 + .22 * math.cos(th)) * (.66 if k % 3 == 0 and 0 < k < 24 and k != 12 else 1)
            o.append((L * .30 + rad * math.cos(th) * 1.0, rad * math.sin(th) * .96))
        c0 = np.array([L * .22, 0])
        V = [(c0[0], c0[1], 0)] + [(x, y, -.10 * L * ((x / L) ** 2 + (y / L) ** 2) * 3 + .03 * L) for x, y in o]
        F = [(0, k, k + 1) for k in range(1, 25)]
        q = Part(V, F, ang=75, col=r.choice(['leaf', 'leaf3', 'leaf2', 'leaf']))
        g.add(q.both(.0005).ry(24 + 18 * (1 - t)).rz(a).move(*st[-1]).sway(.09 + .08 * t))
    return g


def vine(path, n, size=.05, seed=0, cols=('leaf', 'leaf2', 'leaf3'), sway=.10):
    """垂下来的藤：path 是曲线，叶子左右交替"""
    r = random.Random(seed)
    C = curve(path, max(8, n))
    g = Grp([tube(C, .0022, 4, col='moss')])
    for i in range(n):
        t = (i + .5) / n
        p = np.array([np.interp(t, np.linspace(0, 1, len(C)), C[:, k]) for k in range(3)])
        s = size * r.uniform(.75, 1.2) * (1.05 - .3 * t)
        V = [(0, 0, 0), (s * .22, -s * .48, .01), (s * .74, -s * .34, -.004), (s * 1.08, 0, -s * .20), (s * .74, s * .34, -.004), (s * .22, s * .48, .01), (s * .52, 0, .012 * s / .05)]
        q = Part(V, [(6, 0, 1), (6, 1, 2), (6, 2, 3), (6, 3, 4), (6, 4, 5), (6, 5, 0)], ang=70, col=r.choice(cols))
        if face_normals(q.v, q.f)[0][:, 2].mean() < 0:
            q.flip()
        g.add(q.both(.0004).ry(r.uniform(15, 62)).rz((180 if i % 2 else 0) + r.uniform(-60, 60) + 90).move(*p).sway(sway * (.2 + .8 * t)))
    return g


def pothos(r_=.07, h=.11, col='white', n=16, seed=0, size=.055, spread=.10):
    """小盆绿萝"""
    r = random.Random(seed)
    g = pot(r_, h, col, False, 14)
    for i in range(n):
        a = i * 137.5
        L = size * r.uniform(1.1, 1.7)
        q = leaf(L, L * .72, r.uniform(.2, .9), .2, r.choice(['leaf', 'leaf2', 'leaf3']), 3)
        ro = spread * r.uniform(.1, .6)
        g.add(q.ry(r.uniform(-50, 5)).rz(a).move(ro * math.cos(math.radians(a)) * .6, ro * math.sin(math.radians(a)) * .6, h + r.uniform(-.005, size * 1.0)).sway(.07))
    return g


def cactus(col='yellow', seed=0):
    g = pot(.042, .06, col, False, 12)
    g.add(ball(.026, .026, .040, 10, 6, 'leaf3').move(0, 0, .085))
    g.add(ball(.012, .012, .018, 7, 4, 'leaf').move(.028, 0, .10), ball(.009, .009, .006, 6, 3, 'pink').move(0, 0, .126))
    return g


def herb(col='terra', seed=0, tint=('leaf2', 'leaf'), r_=.05, h=.085):
    r = random.Random(seed)
    g = pot(r_, h, col, False, 12)
    for i in range(16):
        a, d = r.uniform(0, 360), r.uniform(0, r_ * .8)
        q = leaf(r.uniform(.035, .055), .026, .3, .15, r.choice(tint), 2)
        g.add(q.ry(r.uniform(-75, -20)).rz(a).move(d * math.cos(math.radians(a)), d * math.sin(math.radians(a)), h + r.uniform(-.01, .055)).sway(.08))
    return g


def flower(s=.018, col='sakura', mid='sakura3'):
    """五瓣小花，朝 +Z"""
    V, F = [(0, 0, 0)], []
    for i in range(5):
        a = i * math.tau / 5
        k = len(V)
        V += [(s * .62 * math.cos(a - .42), s * .62 * math.sin(a - .42), s * .18), (s * math.cos(a), s * math.sin(a), s * .28), (s * .62 * math.cos(a + .42), s * .62 * math.sin(a + .42), s * .18)]
        F += [(0, k, k + 1), (0, k + 1, k + 2)]
    return Grp([Part(V, F, ang=80, col=col).both(.0003), lathe([(s * .2, s * .05), (0, s * .16)], 4, col=mid)])


def uplit(g, up=(.25, -.45, .85)):
    """花瓣这类小碎片：法线统一朝亮处，不然一半会掉进暗面，看着脏"""
    for p in g:
        p.nv = np.tile(np.array(up) / np.linalg.norm(up), (len(p.v), 1))
    return g


def sakura_vase():
    """插着樱花枝的玻璃瓶"""
    r = random.Random(4)
    g = Grp([lathe([(.028, 0), (.036, .01), (.040, .06), (.022, .13), (.026, .15), (.022, .15), (.018, .13), (0, .13)], 14, col='foam', edge=(4,))])
    for pts in ([(0, 0, .02), (.02, -.01, .20), (.10, -.03, .38), (.21, -.04, .47)], [(0, 0, .02), (-.01, .01, .22), (-.07, .03, .40), (-.10, .05, .55)], [(.05, -.02, .29), (.04, -.08, .40), (.06, -.12, .48)]):
        C = curve(pts, 9)
        g.add(tube(C, np.linspace(.0045, .002, 9), 5, col='bark'))
        for i in range(12):
            t = r.uniform(.38, 1)
            p = [np.interp(t, np.linspace(0, 1, 9), C[:, k]) for k in range(3)]
            f = flower(r.uniform(.019, .028), r.choice(['sakura', 'sakura2', 'sakura']))
            g.add(uplit(f.ry(r.uniform(-70, 70)).rz(r.uniform(0, 360)).move(p[0] + r.uniform(-.014, .014), p[1] + r.uniform(-.014, .014), p[2] + .006).sway(.06)))
    return g


# ------------------------------------------------------------ 布：窗帘、衣服、包

def curtain(w, h, waves=6, amp=.045, top=.35, seed=0, nz=8, cell=None, col=None, size=1.2, sway=.22, flare=.06, m=None, per=6):
    """一片窗帘：宽 w（收拢后的），顶在 z=0，往下 h；起伏越往下越大"""
    r = random.Random(seed)
    n = waves * per
    P = []
    ph = [r.uniform(-.35, .35) for _ in range(waves + 2)]
    for i in range(n + 1):
        u = i / n
        row = []
        k = u * waves
        j = int(k)
        phs = ph[j] + (ph[j + 1] - ph[j]) * (k - j)
        for t in np.linspace(0, 1, nz + 1):
            a = amp * (top + (1 - top) * t ** .7) * (1 + .22 * math.sin(k * 1.7 + seed))
            y = a * math.sin(k * math.tau + phs * t * 2)
            x = (u - .5) * w * (1 + flare * t) + amp * .28 * math.sin(k * math.tau * 2 + .6) * t
            row.append((x, y, -h * t))
        P.append(row)
    P = np.array(P)
    if cell:
        p = sfg(P[:, ::-1], cell, size)
    else:
        p = sheet(P[:, ::-1], col)
    n_ = face_normals(p.v, p.f)[0]
    if n_[:, 1].mean() > 0:
        p.flip()
    if m:
        p.m = m
    q = p.both(.004)
    return q.sway(lambda v: sway * np.clip(-v[:, 2] / h, 0, 1) ** 1.5)


def shirt(col='shirt', w=.46, h=.66, sleeve=.52, collar=True, seed=0, front=None, open_=False, sway=0.0, cuff=None, inner='shirt', cell=None, size=.5, slim=.0, lo=False):
    """挂在衣架上的上衣：衣架挂钩在 z=0，正面朝 -Y"""
    r = random.Random(seed)
    g = Grp()
    nu, nv = (8, 4) if lo else (10, 7)
    z0 = -.10
    k1, k2 = r.uniform(0, 6), r.uniform(0, 6)

    def surf_(s):
        P = []
        for u in np.linspace(-1, 1, nu + 1):
            row = []
            for v in np.linspace(0, 1, nv + 1):
                wd_ = w / 2 * (1 - slim * v + .05 * v * v)
                x = u * wd_
                z = z0 - .075 * abs(u) ** 1.4 * (1 - v) ** 2 - v * h - (.012 * math.cos(u * 3) if v > .95 else 0)
                t = (.030 + .030 * math.sin(min(1, v * 2.2) * math.pi / 2)) * math.sqrt(max(0, 1 - abs(u) ** 2.6))
                f = (.010 * math.sin(u * 8.5 + k1) + .006 * math.sin(u * 15 + k2)) * min(1, v * 1.6)
                neck = .05 * max(0, 1 - (abs(u) / .30) ** 2) * (1 - v) ** 6 if s > 0 else .012 * max(0, 1 - (abs(u) / .30) ** 2) * (1 - v) ** 6
                row.append((x, -s * t + f, z - neck))
            P.append(row)
        return np.array(P)
    F, B = surf_(1), surf_(-1)

    def cl(P, fl):
        p = sfg(P, cell, size) if cell else sheet(P, col, 75)
        n_ = face_normals(p.v, p.f)[0]
        if (n_[:, 1].mean() > 0) != fl:
            p.flip()
        return p
    if open_:                                     # 敞着的开衫：前片分两半
        a, b = F[:5].copy(), F[6:].copy()
        a[-1, :, 0] -= .02 + .05 * np.linspace(0, 1, nv + 1); b[0, :, 0] += .02 + .05 * np.linspace(0, 1, nv + 1)
        g.add(cl(a, False).both(.003), cl(b, False).both(.003))
        g.add(cl(B, True).both(.003))
    else:
        g.add(cl(F, False), cl(B, True))
        E = np.array([F[:, -1], B[:, -1]])
        g.add(sheet(E, 'shade1' if not cell else None, 75).both(.001) if not cell else None)
    if front:
        px = HUV[front]
        d = []
        for u in np.linspace(-.42, .42, 5):
            row = []
            for v in np.linspace(.16, .56, 5):
                i, j = (u + 1) / 2 * nu, v * nv
                a, b_ = int(i), int(j)
                p = F[a, b_] * (1 - i + a) * (1 - j + b_) + F[a + 1, b_] * (i - a) * (1 - j + b_) + F[a, b_ + 1] * (1 - i + a) * (j - b_) + F[a + 1, b_ + 1] * (i - a) * (j - b_)
                row.append(p + (0, -.0035, 0))
            d.append(row)
        q = sheet(np.array(d)[:, ::-1], None, 75, uv=(px[0], px[1], px[2], px[3])).ghost()
        if face_normals(q.v, q.f)[0][:, 1].mean() > 0:
            q.flip()
        g.add(q)
    for s in (-1, 1):                             # 袖子
        x0 = s * w / 2 * .93
        L = sleeve
        C = curve([(x0 - s * .035, 0, z0 - .105), (x0 + s * .045, -.004, z0 - .16 - L * .10), (x0 + s * .075, -.012, z0 - .12 - L * .55), (x0 + s * .070, -.020 + r.uniform(-.015, .015), z0 - .10 - L)], 5 if lo else 7)
        p = tube(C, np.linspace(1, .66 if L > .3 else .95, len(C)), 6 if lo else 8, cap=True, col=col, flat=(.055, .135))
        if cell:
            sf(p, cell, size, 'xz')
        g.add(p)
        if cuff or (collar and L > .3):
            E = C[-2:].copy()
            E[1] += (E[1] - E[0]) / np.linalg.norm(E[1] - E[0]) * .003                     # 袖口长出 3 毫米
            g.add(tube(E, (.72, .70), 8, col=cuff or 'white', flat=(.058, .140)))
    if collar:
        for s in (-1, 1):
            g.add(Part([(0, -.040, z0 - .052), (s * .055, -.012, z0 + .008), (s * .092, -.022, z0 - .024), (s * .050, -.052, z0 - .068)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], col='white').both(.002))
        g.add(tube([(-.055, -.012, z0 + .006), (-.04, .024, z0 + .014), (.04, .024, z0 + .014), (.055, -.012, z0 + .006)], 1, 6, col='white', flat=(.004, .034)))
        for i in range(5):
            g.add(cyl(.0055, .003, 5, col='silver').rx(90).move(0, -.062 - .004 * (i > 0), z0 - .14 - i * .092))
    g.add(tube(curve([(-w * .40, 0, z0 - .050), (-.05, 0, z0 + .018), (0, 0, z0 + .030), (.05, 0, z0 + .018), (w * .40, 0, z0 - .050)], 7), .0055, 5, col='latte'))
    g.add(tube(curve([(0, 0, z0 + .028), (0, 0, -.045), (.020, 0, -.026), (.012, 0, .002), (-.012, 0, .002), (-.020, 0, -.018)], 9), .0022, 3, col='chrome'))
    if sway:
        g.sway(lambda v: sway * np.clip(-v[:, 2] / (h + .1), 0, 1) ** 1.3)
    return g


def necktie(col='tie', h=.44):
    P = [[(-.018, 0, 0), (0, -.006, 0), (.018, 0, 0)], [(-.012, 0, -.035), (0, -.006, -.035), (.012, 0, -.035)], [(-.022, 0, -h * .5), (0, -.007, -h * .5), (.022, 0, -h * .5)],
         [(-.034, 0, -h * .88), (0, -.008, -h * .88), (.034, 0, -h * .88)], [(-.002, 0, -h), (0, -.004, -h), (.002, 0, -h)]]
    p = sheet(np.array(P), col)
    if face_normals(p.v, p.f)[0][:, 1].mean() > 0:
        p.flip()
    return Grp([p, cbox(0, 0, -.030, .036, .014, .034, .005, col=col)])


def towel(w=.34, h=.62, name='towel', sway=.35, seed=0, back=.55):
    """搭在杆子上的毛巾：杆子在原点，沿 x"""
    r = random.Random(seed)
    P = []
    k = r.uniform(0, 6)
    n = 8
    for u in np.linspace(-1, 1, n + 1):
        row = []
        for t in np.linspace(-back, 1, 13):
            s = 1 if t > 0 else -1
            z = -abs(t) * h
            y = -s * (.014 + .012 * min(1, abs(t) * 6)) if abs(t) > .02 else 0
            y += .010 * math.sin(u * 5 + k) * abs(t)
            row.append((u * w / 2 * (1 + .02 * abs(t)), y, z + (.012 if abs(t) < .02 else 0)))
        P.append(row)
    P = np.array(P)
    p = sheet(P, None, 80, uv=HUV[name])
    if face_normals(p.v, p.f)[0][:, 2].sum() < 0:
        p.flip()
    return Grp([p.both(.004).sway(lambda v: sway * np.clip(-v[:, 2] / h, 0, 1) ** 1.3)])


def crumple(w, d, h, seed=0, col='shirt', n=12, cell=None, size=.6, tx=None):
    """丢成一团的衣服、毯子：贴着地的起伏布面"""
    u = np.linspace(-1, 1, n + 1)
    U, V = np.meshgrid(u, u, indexing='ij')
    ed = np.clip(1 - np.maximum(np.abs(U), np.abs(V)) ** 5, 0, 1)
    a = np.arctan2(V, U)
    k = 1 + .13 * np.sin(a * 3 + seed) + .08 * np.sin(a * 5 + seed * 2.1)
    x, y = U * w / 2 * k, V * d / 2 * k
    N = np.abs(noise2(U * 1.9 + seed, V * 1.9 + 5, seed) * 2 - 1)
    N2 = np.abs(noise2(U * 3.7 + 11, V * 3.7 + seed, seed + 3) * 2 - 1)
    z = h * ed ** .6 * (.35 + .75 * (1 - N) ** 2 * (1 - .55 * np.hypot(U, V)) + .28 * (1 - N2) ** 2) + .002
    P = np.stack([x, y, z], -1)
    if cell:
        p = sfg(P, cell, size)
    elif tx:
        p = sheet(P, None, 80, uv=HUV[tx])
    else:
        p = sheet(P, col, 80)
    if face_normals(p.v, p.f)[0][:, 2].sum() < 0:
        p.flip()
    p.sh = cavity(z, 1.6 / max(h, .02), .66, 1.2)
    return Grp([p])


def shopbag(w=.24, d=.14, h=.26, seed=0, name='bagprint', full=.8, handles=True):
    """便利店塑料袋"""
    r = random.Random(seed)
    n, m = 20, 7
    P = []
    for j in range(m + 1):
        t = j / m
        row = []
        for i in range(n + 1):
            a = i / n * math.tau
            c, s = math.cos(a), math.sin(a)
            e = .55
            sx, sy = abs(c) ** e * math.copysign(1, c), abs(s) ** e * math.copysign(1, s)
            pin = 1 - .30 * (t ** 3) * (1 - full * .5)
            wob = 1 + .06 * math.sin(a * 5 + seed + t * 4) * (.4 + t) + .04 * math.sin(a * 9 + t * 7)
            row.append((sx * w / 2 * wob * (.93 + .10 * math.sin(t * math.pi)), sy * d / 2 * wob * pin * (1 - .72 * max(0, t - .72) / .28), h * t * (1 + .03 * math.sin(a * 3 + seed))))
        P.append(row)
    P = np.array(P)
    p = sheet(P, None, 75)
    if (face_normals(p.v, p.f)[0] * (p.v[p.f[:, 0]] * (1, 1, 0))).sum() < 0:
        p.flip()
    planar(p, name)
    g = Grp([p.both(.002)])
    if handles:
        for s in (-1, 1):
            C = curve([(s * w * .40, -.01, h * .97), (s * w * .36, -.02, h * 1.14), (s * w * .20, -.018, h * 1.20), (s * w * .10, -.01, h * .97)], 8)
            g.add(tube(C, 1, 6, col='white', flat=(.022, .004)))
    return g


def softpack(name, w, h, d=.05, seed=0, lie=False, open_=False):
    """薯片袋一类的软包装：中间鼓、上下压边"""
    P = []
    for t in np.linspace(0, 1, 9):
        row = []
        b = max(.05, math.sin(math.pi * min(1, max(0, (t - .06) / .88))) ** .55)
        for i in range(9):
            u = i / 8 * 2 - 1
            row.append((u * w / 2 * (1 - .05 * b), -d / 2 * b * math.sqrt(max(0, 1 - abs(u) ** 2.4)) - .002 * math.sin(u * 7 + t * 9 + seed) * b, h * t))
        P.append(row)
    P = np.array(P)
    a = sheet(np.transpose(P, (1, 0, 2)), None, 75, uv=HUV[name])
    if face_normals(a.v, a.f)[0][:, 1].mean() > 0:
        a.flip()
    b = a.copy()
    b.v = b.v * (1, -1, 1)
    b.flip()
    g = Grp([a, b])
    if lie:
        g.rx(-90).move(0, -h / 2, d / 2 * .92)
    return g


def backpack():
    """书包：靠放在地上，正面朝 -Y"""
    g = Grp()

    def blob(w, d, h, e=.42, taper=.12, n=20, m=12, col='navy', bot=.0):
        P = []
        for t in (1 - np.cos(np.linspace(0, math.pi, m + 1))) / 2:
            k = (1 - abs(2 * t - 1) ** 5.5) ** .42
            tp = 1 - taper * t
            P.append([(math.copysign(abs(math.cos(a)) ** e, math.cos(a)) * w / 2 * k * tp, math.copysign(abs(math.sin(a)) ** e, math.sin(a)) * d / 2 * k * tp, h * t) for a in np.linspace(0, math.tau, n + 1)])
        p = sheet(np.array(P), col, 75)
        if (face_normals(p.v, p.f)[0] * (p.v[p.f[:, 0]] * (1, 1, 0))).sum() < 0:
            p.flip()
        return p
    g.add(blob(.32, .17, .46, col='navy'))
    g.add(blob(.26, .09, .24, col='denim', m=10).move(0, -.095, .035))
    g.add(blob(.20, .05, .13, col='denim', m=8).move(0, -.085, .29))
    for z, y, w in ((.248, -.137, .20), (.415, -.108, .14)):
        g.add(tube(curve([(-w / 2, y + .02, z - .006), (-w * .3, y, z), (w * .3, y, z), (w / 2, y + .02, z - .006)], 8), .004, 5, col='silver'))
    g.add(tube(curve([(-.045, .03, .45), (-.035, .03, .50), (.035, .03, .50), (.045, .03, .45)], 8), 1, 6, col='ink', flat=(.02, .008)))
    for s in (-1, 1):
        g.add(tube(curve([(s * .07, .07, .43), (s * .13, .12, .40), (s * .15, .13, .22), (s * .14, .10, .06), (s * .125, .06, .03)], 11), 1, 6, col='ink', flat=(.045, .012)))
    g.add(cyl(.002, .05, 5, col='chrome').move(.10, -.145, .20))
    g.add(ball(.020, .013, .013, 10, 6, 'whale').move(.10, -.150, .19), Part([(.118, -.150, .19), (.135, -.158, .200), (.135, -.142, .200)], [(0, 1, 2)], col='whale').both(.001))
    g.add(cbox(-.06, -.142, .10, .05, .004, .05, .001, col='green'))
    g.add(tex(cbox(-.06, -.145, .102, .046, .003, .046, 0), 'badge')[0])
    return g


def headphones():
    """白色有线头戴耳机，平放"""
    g = Grp()
    g.add(tube([(.078 * math.cos(a), .085 * math.sin(a), .022 + .002 * math.sin(a)) for a in np.linspace(0, math.pi, 15)], 1, 7, col='white', flat=(.026, .010)))
    for s in (-1, 1):
        g.add(cyl(.036, .022, 14, .006, col='white', bottom=True).ry(90 * s).move(s * .070, -.012, .038))
        g.add(cyl(.032, .014, 14, .005, col='graph', bottom=True).ry(-90 * s).move(s * .070, -.012, .038))
    return g


def hanger_plate(name, w, h):
    return Grp([card(w, h, HUV[name], .004)])


def outlet(two=True):
    return Grp().add(tex(box(-.035, -.006, -.057, .035, 0, .057, .002, 'n', col='paper'), 'switch' if not two else 'outlet'))


def lever(col='black', s=1):
    """门把手：装在面朝 -Y 的门板上，把手往 s 方向伸"""
    g = Grp([box(-.021, -.008, -.085, .021, 0, .085, .004, 'n', col=col)])
    g.add(cyl(.011, .045, 10, col=col).rx(90).move(0, -.006, .02))
    g.add(tube([(0, -.048, .02), (s * .025, -.050, .02), (s * .115, -.050, .018)], (.0105, .0105, .009), 8, col=col))
    g.add(cyl(.009, .006, 10, .001, col='chrome').rx(90).move(0, -.007, -.045))
    return g


def whale_plush(col='plush', small=False):
    """鲸鱼抱枕，头朝 -X。small：摆件大小，眼睛做简单点"""
    n, m = 14, 9
    P = []
    for t in (0, .012, .04, .10, .20, .33, .48, .63, .77, .89, 1):
        x = -.17 + .34 * t
        r = float(np.interp(t, (0, .012, .04, .10, .20, .33, .48, .63, .77, .89, 1), (.001, .026, .048, .068, .082, .087, .081, .064, .043, .026, .016)))
        P.append([(x, r * 1.12 * math.cos(a), .078 + r * .90 * math.sin(a) + .05 * max(0, t - .6) ** 1.2) for a in np.linspace(0, math.tau, n + 1)])
    P = np.array(P)
    p = sheet(P, col, 80)
    c = np.array([0, 0, .078])
    if ((p.v[p.f[:, 0]] - c) * face_normals(p.v, p.f)[0]).sum() < 0:
        p.flip()
    cz = p.v[p.f].mean(1)                         # 肚皮按绕身体的角度分，分界是一条顺着身子的线
    t = (cz[:, 0] + .17) / .34
    b = np.arctan2((cz[:, 2] - .078 - .05 * np.maximum(0, t - .6) ** 1.2) / .90, np.abs(cz[:, 1]) / 1.12) < math.radians(-25)
    a_, b_ = p.copy(), p.copy()
    a_.f, a_.e, a_.b = p.f[~b], p.e[~b], p.b[~b]
    b_.f, b_.e, b_.b = p.f[b], p.e[b], p.b[b]
    b_.col = 'whale2'
    g = Grp([compact(a_), compact(b_)])
    for s in (-1, 1):
        g.add(leaf(.085, .055, .3, .1, col, 3).rz(s * 62).move(-.03, s * .07, .062))
        g.add(leaf(.105, .068, -.2, .1, col, 3).rz(s * 46).ry(-34).move(.150, 0, .120))
        g.add(ball(.0095, .0055, .0120, 6 if small else 8, 4 if small else 6, 'black').move(-.112, s * .0835, .096))
        if not small:
            g.add(ball(.0036, .003, .0040, 5, 4, 'white').move(-.1155, s * .0885, .1015))
    return g


def carton(w, d, h, print_=None, label=None, open_=False, col='card', lx=0.0, tape='tape', seed=0):
    """纸箱：正面朝 -Y"""
    r = random.Random(seed)
    g = Grp()
    b = box(-w / 2, -d / 2, 0, w / 2, d / 2, h, .004, 'bt' if open_ else 'b', col=col)
    if print_:
        g.add(tex(b, print_))
    else:
        g.add(b)
    if open_:
        g.add(box(-w / 2 + .004, -d / 2 + .004, h * .55, w / 2 - .004, d / 2 - .004, h, 0, 'bt', col='card').flip())
        g.add(Part([(-w / 2, -d / 2, h * .55), (w / 2, -d / 2, h * .55), (w / 2, d / 2, h * .55), (-w / 2, d / 2, h * .55)], [(0, 1, 2, 3)], col='choco'))
        for i, (x, y, L, D, a) in enumerate(((0, -d / 2, w, d * .46, 0), (0, d / 2, w, d * .46, 180), (-w / 2, 0, d, w * .30, 270), (w / 2, 0, d, w * .30, 90))):
            f = Part([(-L / 2, 0, 0), (L / 2, 0, 0), (L / 2 - .012, -D, 0), (-L / 2 + .012, -D, 0)], [(3, 2, 1, 0)], col=col).both(.004)
            g.add(f.rx(r.uniform(18, 46)).rz(a).move(x, y, h))
        for i in range(7):                          # 缓冲纸
            q = crumple(w * .4, d * .4, h * .2, i + seed, 'linen', 5)
            g.add(q.rz(i * 50).move(r.uniform(-.22, .22) * w, r.uniform(-.22, .22) * d, h * .56))
    else:
        g.add(Part([(-w / 2 + .004, -.024, h + .0012), (w / 2 - .004, -.024, h + .0012), (w / 2 - .004, .024, h + .0012), (-w / 2 + .004, .024, h + .0012)], [(0, 1, 2, 3)], col=tape))
        g.add(Part([(-w / 2 - .0012, .024, h * .72), (-w / 2 - .0012, -.024, h * .72), (-w / 2 - .0012, -.024, h), (-w / 2 - .0012, .024, h)], [(0, 1, 2, 3)], col=tape))
    if label:
        lw = min(.15, w * .5)
        g.add(flatq(lw, lw * 96 / 136, HUV[label]).rz(r.uniform(-6, 6)).move(lx, -d * .22, h + .0025) if not open_ else
              quad(lw, lw * 96 / 136, HUV[label]).move(w * .2, -d / 2 - .002, h * .5))
    return g
