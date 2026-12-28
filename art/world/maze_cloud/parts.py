"""建筑构件：隔离带墙、面板墙、拱廊、服务窗口、抽屉墙、栏杆、楼梯、闸门、云桥、家具。

每个函数返回一个 Geo，同样的参数只造一次。局部坐标：墙沿 x（中心在 0），正面朝 -y，z=0 是地面，
半墙的背面在 y=0（两面背靠背拼成一堵）。单位米。
"""
import math
import random
from functools import lru_cache
import numpy as np
from geo import *

P = 6.6; A = P / 2; H = 3.84


def part(fn):
    """同样的参数只造一次；顺手把构件名记在 Geo 上，统计面数用。"""
    @lru_cache(maxsize=None)
    def make(*a, **k): g = fn(*a, **k); g.tag = fn.__name__; return g
    make.__name__ = fn.__name__; make.__doc__ = fn.__doc__; return make


# ---------------------------------------------------------------- 通用线脚
def plinth(g, x0, x1, t, h=.50, z=0., st='marble'):
    extrude(g, [(-t - .10, z), (-t - .10, z + h - .06), (-t - .05, z + h), (-t, z + h)], x0, x1, [st, 'pearl', 'pearl'])


def entab(g, x0, x1, t, z, back=0.):
    """墙头：腰线、齿饰、挑檐、压顶，总高 1.06。"""
    extrude(g, [(-t, z), (-t - .06, z + .04), (-t - .06, z + .50), (-t - .10, z + .53), (-t - .10, z + .77), (-t - .21, z + .82), (-t - .21, z + .95), (-t - .15, z + 1.02), (back, z + 1.06)],
            x0, x1, ['pearl', 'frieze', 'pearl', 'dentil', 'pearl', 'white', 'gold', 'white'])


def course(g, x0, x1, t, z, h=.20, d=.10, st='white', back=None):
    """一道腰线（上皮在 z+h）。"""
    pr = [(-t, z), (-t - d, z + .04), (-t - d, z + h - .04), (-t - d + .04, z + h)] + ([(-t, z + h)] if back is None else [(back, z + h)])
    extrude(g, pr, x0, x1, ['pearl', st, 'gold', 'white'])


def rect_mould(g, x0, x1, z0, z1, y, d=.03, w=.07, st='white'):
    p = [(x0, z0), (x0, z1), (x1, z1), (x1, z0), (x0, z0)]
    O, Y, Z = path_frames(p, y)
    for k in (0, -1): Z[k] = (-1, 0, -1)                      # 首尾接成斜角
    sweep(g, [(0, 0), (-d, 0), (-d, w), (0, w)], O, Y, Z, ['pearl', st, 'pearl'])


def bar(g, x0, x1, y0, y1, z0, z1, st='white', skip='b', bev=0., **k): box(g, x0, x1, y0, y1, z0, z1, st, bev=bev, skip=skip, **k)


def column(g, ax, ay, z0, z1, st='white', ch=.05, x=0., y=0.):
    """方柱身：四个大面加四条倒角，上下不封口（由线脚圈盖住）。"""
    p = [(-ax + ch, -ay), (ax - ch, -ay), (ax, -ay + ch), (ax, ay - ch), (ax - ch, ay), (-ax + ch, ay), (-ax, ay - ch), (-ax, -ay + ch)]; u = 0.
    for i in range(8): (a, b), (c, d) = p[i], p[(i + 1) % 8]; quad(g, (x + a, y + b, z0), (x + c, y + d, z0), (x + c, y + d, z1), (x + a, y + b, z1), st, u0=u); u += math.dist((a, b), (c, d)) / U


def collar(g, ax, ay, prof, sts, x=0., y=0.):
    """套在方柱外面的线脚圈。prof=[(比柱身外扩多少, z)…] 外侧自下而上；最后一段可以收到中心（外扩写 None）。"""
    if isinstance(sts, str): sts = [sts] * (len(prof) - 1)
    q = lambda o, z: [(x + i * (ax + o), y + j * (ay + o), z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for (o0, z0), (o1, z1), st in zip(prof, prof[1:], sts):
        a = q(o0, z0)
        if o1 is None: quad(g, *a, st, vr=(.55, .95)); continue
        b = q(o1, z1); vr = (0, 1) if abs(z1 - z0) >= abs(o1 - o0) * .5 else (.6, .95)
        for i in range(4): j = (i + 1) % 4; quad(g, a[i], a[j], b[j], b[i], st, vr=vr)


def slope_box(g, x0, x1, y0, y1, a0, a1, b0, b1, st='white', top='white', mat='M_Arch', ends=True):
    """沿 y 方向起坡的梁：y0 处高度 a0..a1，y1 处 b0..b1。"""
    L = (y1 - y0) / U
    v0, v1 = TRIM[st]
    for x, s in ((x0, -1), (x1, 1)):
        q = [(x, y1, b0), (x, y0, a0), (x, y0, a1), (x, y1, b1)] if s < 0 else [(x, y0, a0), (x, y1, b0), (x, y1, b1), (x, y0, a1)]
        quad(g, *q, mat=mat, uv=[(0, v0), (L, v0), (L, v1), (0, v1)])
    quad(g, (x0, y0, a1), (x1, y0, a1), (x1, y1, b1), (x0, y1, b1), top, mat, vr=(.6, .9))
    quad(g, (x1, y0, a0), (x0, y0, a0), (x0, y1, b0), (x1, y1, b0), 'pearl', mat, vr=(.1, .5))
    if ends:
        quad(g, (x0, y0, a0), (x1, y0, a0), (x1, y0, a1), (x0, y0, a1), st, mat); quad(g, (x1, y1, b0), (x0, y1, b0), (x0, y1, b1), (x1, y1, b1), st, mat)


# ---------------------------------------------------------------- 一区西：巨型隔离带
@part
def post_queue(h=5.15):
    """银杆金球，底座像一只倒扣的碗。"""
    g = Geo(); lathe(g, [(.78, 0), (.78, .10), (.72, .16), (.50, .30), (.27, .66)], 12, ['marble', 'gold', 'silver', 'silver']); lathe(g, [(.27, .66), (.32, .72), (.23, .82)], 10, 'gold'); lathe(g, [(.23, .82), (.23, h - .34)], 10, 'silver')
    lathe(g, [(.23, h - .34), (.30, h - .30), (.30, h - .02), (.36, h + .05), (.17, h + .18)], 10, ['gold', 'lilac', 'gold', 'white']); ball(g, 0, 0, h + .46, .33, 'gold', 9, 5); return g


BELTS = [('belt_lilac', 'belt_white', 'belt_text', 'belt_white', 'belt_lilac'), ('belt_white', 'belt_lilac', 'belt_text', 'belt_lilac', 'belt_white'),
         ('belt_lilac', 'belt_text', 'belt_white', 'belt_lilac', 'belt_white'), ('belt_white', 'belt_text', 'belt_lilac', 'belt_white', 'belt_text')]


@part
def belt_wall(v=0):
    """五条一米多高的布带上下压着，绷在两根银杆之间：排队护栏长成了墙。两面都是正面。"""
    g = Geo(); rs = random.Random(v * 7 + 1); n = 6; xs = np.linspace(-A, A, n); q = 1 - (xs / A) ** 2
    extrude(g, [(-.17, 0), (-.17, .15), (-.12, .20), (.12, .20), (.17, .15), (.17, 0)], -A, A, ['marble', 'gold', 'pearl', 'gold', 'marble'])
    for i, st in enumerate(BELTS[v % len(BELTS)]):
        z0 = .13 + i * 1.0; h = 1.10; yo = .05 if i % 2 else -.05; sag = .085 + .02 * (i % 2) + rs.uniform(-.01, .01); bul = rs.uniform(-.06, .06); t = .026
        v0, v1 = TRIM[st]; ct = lambda k: v0 + (v1 - v0) * k
        def row(dy, k, puff=0.): return np.stack([xs, yo + bul * q + dy * (1 + puff), z0 + h * k - sag * q], 1)
        u = .445 + xs * .168 if st == 'belt_text' else xs / U + .5             # 字正好排在两个卡扣之间
        for s in (-1, 1):
            R = [row(s * t, 0), row(s * (t + .012), .5), row(s * t, 1)]; ur = u if s < 0 else (.445 - xs * .168 if st == 'belt_text' else 1 - u); uu = [np.stack([ur, np.full(n, ct(k))], 1) for k in (0, .5, 1)]
            if s > 0: R = [r[::-1] for r in R]; uu = [a[::-1] for a in uu]
            sheet(g, np.stack(R), np.stack(uu), 'M_Cloth', sway=np.tile(q * .22 if s < 0 else q[::-1] * .22, (3, 1)))
        for k, a, b in ((1, row(-t, 1), row(t, 1)), (0, row(t, 0), row(-t, 0))): sheet(g, np.stack([a, b]), np.stack([np.stack([u, np.full(n, ct(.96 if k else .03))], 1)] * 2), 'M_Cloth', sway=np.tile(q * .22, (2, 1)))
        for sx in (-1, 1):                                              # 收带器的卡扣
            x = sx * (A - .47); bar(g, x - .10, x + .10, yo - .085, yo + .085, z0 + .03 - sag * .28, z0 + h - .03 - sag * .28, 'silver', skip='tb')
    return g


# ---------------------------------------------------------------- 面板墙（一区东、大厅、各小厅）
PH = 5.60


@part
def pier(w=.96, h=PH, crown='ball', st='white'):
    """方柱：石座、柱身嵌淡紫条、柱头、金球。"""
    g = Geo(); a = w / 2; b = a - .07; collar(g, a, a, [(.08, 0), (.08, .45), (.03, .52), (-.12, .52)], ['marble', 'pearl', 'pearl']); column(g, b, b, .50, h - .40, st)
    for s in (0, 90, 180, 270): q = Geo(); face(q, rrect(-.13, .13, .92, h - .77, .12, 1), -b - .008, uv_trim('gold', .9, h - .8)); face(q, rrect(-.10, .10, .95, h - .8, .09, 1), -b - .018, uv_trim('lilac', .9, h - .8)); g.put(q, rot=s)
    collar(g, a, a, [(-.12, h - .42), (0, h - .40), (0, h - .30), (.07, h - .25), (.07, h + .03), (.04, h + .06), (None, 0)], ['pearl', 'gold', 'pearl', 'white', 'white', 'white'])
    if crown == 'ball': lathe(g, [(.20, h + .06), (.18, h + .14), (.10, h + .20)], 8, 'white'); ball(g, 0, 0, h + .42, .26, 'gold', 9, 5)
    return g


def lamp_ball(g, x, y, z, r, n=10, m=6):
    """灯：平涂的灯色，全部贴到灯图的亮块上。"""
    k = Geo(); ball(k, x, y, z, r, 'white', n, m); V, F, T, M, S, G, B = k.arrays(); g.add(V, F, np.full_like(T, .5), 'M_Lamp', smooth=True)


def mullions(g, w, sill, spring, rise, y, cols=3, rows=2, st='silver', th=.05, d=.07, cx=0.):
    """窗棂：竖条到拱边，横条到起拱线，拱顶放射。"""
    for i in range(1, cols):
        x = -w / 2 + w * i / cols; top = spring + rise * math.sqrt(max(0, 1 - (2 * x / w) ** 2)); bar(g, cx + x - th / 2, cx + x + th / 2, y - d, y, sill, top, st, skip='btk')
    for j in range(1, rows + 1): z = sill + (spring - sill) * j / rows; bar(g, cx - w / 2, cx + w / 2, y - d * .8, y, z - th / 2, z + th / 2, st, skip='lrk')


@part
def panel_wall(kind='sky1', v=0, PH=PH):
    """5.6 米高（可调）的半堵墙：石座、墙身（盲拱天空 / 叫号屏 / 海报 / 错视画）、腰线齿饰挑檐。"""
    g = Geo(); t = .30; z0, z1 = .50, PH - 1.06; R = [(-A, z0), (A, z0), (A, z1), (-A, z1)]; wt = uv_trim('white', z0 - .3, z1); plinth(g, -A, A, t); entab(g, -A, A, t, z1)
    if kind in ('sky1', 'sky2', 'mural', 'mural2', 'stall'):
        sp = dict(sky1=[(0, 4.5, .98, 2.62, 1.50)], sky2=[(-1.52, 2.34, .98, 3.02, 1.10), (1.52, 2.34, .98, 3.02, 1.10)], mural=[(0, 4.3, .50, 2.55, 1.6)], mural2=[(0, 4.3, .50, 2.55, 1.6)], stall=[(0, 4.4, .98, PH - 3.72, 2.02)])[kind]; holes = []
        for i, (cx, w, sill, spring, rise) in enumerate(sp):
            p = arch_path(w, sill, spring, rise, 10 if w > 3 else 8, cx); holes.append(p); d = .20; reveal(g, p, -t, -t + d, 'pearl')
            if kind[0] == 's':
                quad(g, (cx - w / 2, -t, sill), (cx + w / 2, -t, sill), (cx + w / 2, -t + d, sill), (cx - w / 2, -t + d, sill), 'pearl', vr=(.6, .9))
                nm = 'sky_a' if (v + i) % 2 == 0 else 'sky_b'; hh = spring + rise - sill; k = min(1, w / hh / .5); face(g, p, -t + d, uv_rect('sky', nm, (cx - w / 2, cx + w / 2, sill, sill + hh), sub=(.5 - .5 * k, .02, .5 + .5 * k, .98)), 'M_Sky', b=1 + i)
                mullions(g, w, sill, spring, rise, -t + d, 2 if kind == 'sky2' else 4, 2 if kind == 'stall' else 1, 'white', .075, .09, cx)
                course(g, cx - w / 2 - .20, cx + w / 2 + .20, t, sill - .14, .14, .13)
            else: face(g, p, -t + d, uv_rect('props', 'mural_lane' if kind == 'mural' else 'mural_lane2', (cx - w / 2, cx + w / 2, sill, sill + w * 1.5)), 'M_Prop')
            moulding(g, p, [(0, 0), (-.09, .045), (0, .23)], ['gold', 'white'], y=-t)
            zt = spring + rise; face(g, [(cx - .13, zt - .10), (cx + .13, zt - .10), (cx + .20, zt + .30), (cx - .20, zt + .30)], -t - .15, uv_trim('lilac', zt - .1, zt + .3)); reveal(g, [(cx - .13, zt - .10), (cx - .20, zt + .30), (cx + .20, zt + .30), (cx + .13, zt - .10)], -t - .15, -t, 'white', closed=True, inward=False)
        face(g, R, -t, wt, holes=holes)
    else:
        face(g, R, -t, wt)
        if kind == 'led':
            w, h = 4.5, 2.81; zc = 2.98; box(g, -w / 2 - .16, w / 2 + .16, -t - .16, -t, zc - h / 2 - .16, zc + h / 2 + .16, 'lilac', bev=.04, skip='k'); nm = 'led%d' % (1 + v % 8); rquad(g, (-w / 2, -t - .165, zc - h / 2), (w / 2, -t - .165, zc - h / 2), (w / 2, -t - .165, zc + h / 2), (-w / 2, -t - .165, zc + h / 2), 'signs', nm, 'M_Sign', b=1)
            rect_mould(g, -w / 2, w / 2, zc - h / 2, zc + h / 2, -t - .16, .05, .05, 'gold'); bar(g, -w / 2 - .3, w / 2 + .3, -t - .10, -t, .86, 1.22, 'ink', bev=.02, skip='k'); rquad(g, (-w / 2, -t - .105, .90), (w / 2, -t - .105, .90), (w / 2, -t - .105, 1.18), (-w / 2, -t - .105, 1.18), 'signs', 'ticker', 'M_Sign', b=2)
            for s in (-1, 1):
                for j in range(3): bar(g, s * 2.72 - .16, s * 2.72 + .16, -t - .05, -t, 2.35 + j * .5, 2.72 + j * .5, 'silver', bev=.02, skip='k')
        elif kind == 'poster':
            for i in range(3):
                x = (i - 1) * 1.95; w, h = 1.24, 1.88; zc = 2.55; nm = 'p%d' % (1 + (v + i) % 6); box(g, x - w / 2 - .09, x + w / 2 + .09, -t - .07, -t, zc - h / 2 - .09, zc + h / 2 + .09, 'gold' if (v + i) % 2 else 'silver', bev=.03, skip='k'); rquad(g, (x - w / 2, -t - .074, zc - h / 2), (x + w / 2, -t - .074, zc - h / 2), (x + w / 2, -t - .074, zc + h / 2), (x - w / 2, -t - .074, zc + h / 2), 'signs', nm, 'M_Sign', b=i + 1)
                bar(g, x - .30, x + .30, -t - .22, -t - .12, zc + h / 2 + .22, zc + h / 2 + .30, 'gold', bev=.02, skip=''); bar(g, x - .02, x + .02, -t - .14, -t, zc + h / 2 + .24, zc + h / 2 + .28, 'gold', skip='k')
            rect_mould(g, -A + .55, A - .55, 1.15, 4.05, -t, .035, .07, 'mist')
        else:                                                           # 素墙：三块凸线框加腰带
            for i in range(3): x = (i - 1) * 1.85; rect_mould(g, x - .76, x + .76, 1.35, 4.12, -t, .04, .08, 'white'); face(g, rrect(x - .62, x + .62, 1.49, 3.98, .04, 1), -t - .006, uv_trim('mist' if (i + v) % 2 else 'pearl', 1.4, 4.1))
            course(g, -A, A, t, .92, .16, .07)
    return g


@part
def back_plain(h, z=-.6, y=.10, st='white'):
    """半堵墙的素背面（只在远处或高处看得见）。"""
    g = Geo(); extrude(g, [(0, h), (y, h), (y, .3), (y + .06, .24), (y + .06, z)], -A, A, ['white', st, 'gold', 'pearl']); return g


# ---------------------------------------------------------------- 外圈拱廊
@part
def arcade(h=10., curtain=0, glass=True, v=0, w=4.5):
    """高大的拱窗，真的开着口，看得见外面的云。半厚 0.36，两面都做。"""
    g = Geo(); t = .36; z0, z1 = .50, h - 1.06; rise = w / 2 * .98; sill = 1.12; spring = z1 - rise - .62; p = arch_path(w, sill, spring, rise, 10); R = [(-A, z0), (A, z0), (A, z1), (-A, z1)]
    plinth(g, -A, A, t); entab(g, -A, A, t, z1, back=t); face(g, R, -t, uv_trim('white', z0 - 1, z1), holes=[p]); face(g, [(-A, -.6), (A, -.6), (A, h), (-A, h)], t, uv_trim('white', -1, h), holes=[p], back=True)
    reveal(g, p, -t, t, 'pearl'); quad(g, (-w / 2, -t, sill), (w / 2, -t, sill), (w / 2, t, sill), (-w / 2, t, sill), 'white', vr=(.6, .9))
    moulding(g, p, [(0, 0), (-.11, .06), (0, .33)], ['gold', 'white'], y=-t); course(g, -w / 2 - .34, w / 2 + .34, t, sill - .18, .18, .18)
    zt = spring + rise; key = [(-.17, zt - .16), (-.27, zt + .44), (.27, zt + .44), (.17, zt - .16)]; face(g, key[::-1], -t - .20, uv_trim('lilac', zt - .2, zt + .5)); reveal(g, key, -t - .20, -t, 'white', closed=True, inward=False)
    for s in (-1, 1): rect_mould(g, *sorted((s * (w / 2 + .46), s * (A - .52))), 1.5, spring + .4, -t, .03, .05, 'white') if A - .52 - w / 2 - .46 > .1 else None
    # 窗棂：金色细条，拱顶一把扇骨
    y = .06
    for i in range(1, 4): x = -w / 2 + w * i / 4; top = spring + rise * math.sqrt(1 - (2 * x / w) ** 2); bar(g, x - .04, x + .04, y - .05, y + .05, sill, top, 'white', skip='bt')
    for z in (sill + (spring - sill) * .5, spring): bar(g, -w / 2, w / 2, y - .045, y + .045, z - .045, z + .045, 'gold', skip='lr')
    if glass: face(g, p, y, uv_trim('white', sill, zt), 'M_Glass')
    for i in range(5): x = -w / 2 + w * (i + .5) / 5; lathe(g, [(.060, sill), (.100, sill + .18), (.048, sill + .56)], 6, 'white', whole=True, x=x, y=-.16)          # 窗台上一排小柱
    extrude(g, [(-.07, sill + .55), (-.25, sill + .55), (-.25, sill + .64), (-.23, sill + .66), (-.07, sill + .66), (-.07, sill + .55)], -w / 2, w / 2, ['pearl', 'white', 'gold', 'white', 'white'])
    if curtain:
        for s in ((-1, 1) if curtain == 2 else (-1 if v % 2 else 1,)):
            n = 9; xs = np.linspace(0, 1, n); zs = np.array([sill + .72, sill + 1.9, spring - .9, spring + .55]); wd = np.array([.62, .50, 1.05, 1.55]); V = []; uv = []
            for z, ww in zip(zs, wd): x = -w / 2 + .03 + xs * ww; V.append(np.stack([x, -.21 - .055 * np.cos(xs * math.tau * 4), np.full(n, z)], 1)); uv.append(np.stack([RECT['props']['fabric'][0] + (RECT['props']['fabric'][2] - RECT['props']['fabric'][0]) * xs * .92, np.full(n, RECT['props']['fabric'][1] + (RECT['props']['fabric'][3] - RECT['props']['fabric'][1]) * (.05 + .9 * (z - zs[0]) / (zs[-1] - zs[0])))], 1))
            V = np.array(V); uv = np.array(uv); sw = np.tile(np.array([.5, .3, .1, 0])[:, None], (1, n))
            if s > 0: V = (V * (-1, 1, 1))[:, ::-1]; uv = uv[:, ::-1];
            sheet(g, V, uv, 'M_Prop', sway=sw)
            bar(g, *sorted((s * (w / 2 - .02), s * (w / 2 - .58))), -.30, -.12, sill + 1.84, sill + 1.98, 'gold', skip='')
    return g


@part
def pier_tall(h=10.3, w=1.16):
    """外圈的高壁柱，柱身几道金箍，顶上一盏灯。"""
    g = Geo(); a = w / 2; b = a - .06; collar(g, a, a, [(.10, 0), (.10, .54), (.04, .60), (.04, .72), (-.12, .76)], ['marble', 'pearl', 'gold', 'gold']); column(g, b, b, .70, h - .55, ch=.06); Z = (h * .38, h * .72)
    for z in Z: collar(g, b, b, [(-.06, z), (.06, z + .02), (.06, z + .13), (-.06, z + .15)], 'gold')
    for s in (0, 90, 180, 270):
        q = Geo()
        for z0, z1 in ((1.05, Z[0] - .25), (Z[0] + .4, Z[1] - .25)): face(q, rrect(-.13, .13, z0, z1, .12, 1), -b - .014, uv_trim('mist', z0, z1))
        g.put(q, rot=s)
    collar(g, a, a, [(-.12, h - .60), (.04, h - .57), (.04, h - .44), (.14, h - .38), (.14, h - .04), (.10, h), (None, 0)], ['pearl', 'dentil', 'pearl', 'white', 'white', 'white']); lathe(g, [(.30, h), (.12, h + .40)], 8, 'gold'); lamp_ball(g, 0, 0, h + .78, .42, 9, 5); return g


# ---------------------------------------------------------------- 服务窗口墙
def service_window(g, cx, z, pic, sign, t, lod=0, bid=1, frame='lilac', num=None, w=1.92):
    """一扇服务窗口：内缩的窗、淡紫窗框、伸出来的台面、灯牌、铃、窗号。"""
    sill, spring, rise = z + 1.08, z + 2.76, .42; p = arch_path(w, sill, spring, rise, 6 if lod < 1 else 4 if lod < 2 else 3, cx); d = .19
    reveal(g, p, -t - (.06 if lod > 1 else 0), -t + d, 'gold' if lod > 1 else 'pearl', b=bid); face(g, p, -t + d, uv_rect('windows', pic, (cx - 1.06, cx + 1.06, sill - .02, sill + 2.10)), 'M_Window', b=bid)
    moulding(g, p, *(([(0, 0), (-.075, 0), (-.075, .13), (0, .15)], ['gold', frame, 'pearl']) if lod < 1 else ([(0, 0), (-.075, .015), (0, .155)], ['gold', frame]) if lod < 2 else ([(-.06, 0), (0, .155)], [frame])), y=-t, b=bid)
    if lod == 1: extrude(g, [(-t, sill - .15), (-t - .28, sill - .11), (-t - .30, sill - .05), (-t - .28, sill), (-t + d, sill)], cx - 1.12, cx + 1.12, ['pearl', 'gold', 'white', 'white'], caps=True)
    elif lod < 1:
        box(g, cx - 1.12, cx + 1.12, -t - .30, -t + d, sill - .09, sill, 'white', bev=.025, skip='k', top='white'); bar(g, cx - 1.05, cx + 1.05, -t - .25, -t, sill - .15, sill - .09, 'gold', skip='ktb'); quad(g, (cx - 1.05, -t, sill - .15), (cx + 1.05, -t, sill - .15), (cx + 1.05, -t - .25, sill - .15), (cx - 1.05, -t - .25, sill - .15), 'pearl', vr=(.1, .3))
    else: extrude(g, [(-t, sill - .10), (-t - .24, sill - .10), (-t - .24, sill), (-t + d, sill)], cx - 1.12, cx + 1.12, ['pearl', 'gold', 'white'])
    if sign:
        sw, sh = 2.06, .335; z0 = spring + rise + .075; box(g, cx - sw / 2 - .05, cx + sw / 2 + .05, -t - .12, -t, z0 - .04, z0 + sh + .04, 'gold' if sign != 'helpme' else 'ink', bev=.02 if lod < 1 else 0, skip='k' if lod < 2 else 'klr'); rquad(g, (cx - sw / 2, -t - .125, z0), (cx + sw / 2, -t - .125, z0), (cx + sw / 2, -t - .125, z0 + sh), (cx - sw / 2, -t - .125, z0 + sh), 'signs', sign, 'M_Sign', b=bid + .5)
    if lod == 0:
        for s in (-1, 1): face(g, [(cx + s * .86 - .05, z + .62), (cx + s * .86 + .05, z + .62), (cx + s * .86 + .05, sill - .15), (cx + s * .86 - .05, sill - .15)], -t - .18, uv_trim('white', z, z + 1)); bar(g, cx + s * .86 - .05, cx + s * .86 + .05, -t - .18, -t, z + .62, sill - .15, 'white', skip='tkf')
        rect_mould(g, cx - .68, cx + .68, z + .60 if z > .1 else .62, sill - .24, -t, .025, .05, 'mist')
        bx = cx + .66; by = -t - .13; lathe(g, [(.115, sill), (.105, sill + .03)], 8, 'ink', x=bx, y=by); lathe(g, [(.095, sill + .03), (.078, sill + .085), (.0, sill + .125)], 8, 'gold', whole=True, x=bx, y=by); lathe(g, [(.022, sill + .115), (.0, sill + .165)], 5, 'gold', x=bx, y=by)
        box(g, cx - .80, cx - .54, by - .09, by + .10, sill, sill + .035, 'mist', bev=0, skip='b')          # 一叠表格
    if num is not None:
        r = RECT['signs']['nums']; q = (r[2] - r[0]) / 16; uv = [(r[0] + q * num, r[1]), (r[0] + q * (num + 1), r[1]), (r[0] + q * (num + 1), r[3]), (r[0] + q * num, r[3])]; x = cx + 1.27; bar(g, x - .15, x + .15, -t - .05, -t, z + 2.28, z + 2.58, 'gold', skip='k'); quad(g, (x - .13, -t - .055, z + 2.30), (x + .13, -t - .055, z + 2.30), (x + .13, -t - .055, z + 2.56), (x - .13, -t - .055, z + 2.56), mat='M_Sign', uv=uv, b=bid + .7)
    return p


@part
def window_storey(pics, signs=('help', 'help2'), lod=0, base=True, nums=None, t=.30, top=True):
    """一层窗口墙（6.6 宽 × 3.84 高，两扇窗）。"""
    g = Geo(); holes = [service_window(g, (i * 2 - 1) * 1.60, 0, pics[i], signs[i], t, lod, i + 1, num=None if nums is None else nums[i]) for i in range(2)]
    z0 = .50 if base else 0.; z1 = H - .20 if top else H
    if base: plinth(g, -A, A, t)
    face(g, [(-A, z0), (A, z0), (A, z1), (-A, z1)], -t, uv_trim('white', -.6, H), holes=holes)
    if top: course(g, -A, A, t, H - .20, .20, .10, 'white')
    if lod < 2:
        for x in (0,): bar(g, x - .17, x + .17, -t - .06, -t, z0, z1, 'white', bev=.02, skip='bkt'); face(g, rrect(x - .07, x + .07, z0 + .5, z1 - .4, .06, 2), -t - .066, uv_trim('lilac', z0, z1))
    return g


@part
def wall_crown(t=.30, h=1.10):
    g = Geo(); entab(g, -A, A, t, 0); return g


@part
def big_window(pic, h=4.9):
    """人比真人大一圈的橱窗：镜面走廊用，七扇长得一样。净宽 5.2。"""
    g = Geo(); t = .30; w = 4.36; z0 = .02
    box(g, -2.6, 2.6, -t, t * .2, 0, 4.72, 'mist', bev=.03, skip='b'); q = rrect(-w / 2, w / 2, .16, .16 + w, .30, 4); face(g, q, -t - .055, uv_rect('windows', pic, (-w / 2, w / 2, .16, .16 + w)), 'M_Window', b=1)
    p = q + [q[0]]; O, Y, Z = path_frames(p[::-1], -t); sweep(g, [(0, .0), (-.10, 0), (-.10, .11), (0, .13)], O, Y, Z, ['gold', 'lilac', 'pearl'])
    for s in (-1, 1):
        for k in range(3): x = s * (2.31 + k * .1); bar(g, x - .035, x + .035, -t - .05, -t, .10, 4.62, 'lilac' if k != 1 else 'white', bev=.015, skip='kb')
    return g


@part
def drawer_wall(v=0, h=5.0, t=.35):
    """档案抽屉墙：每一格都是一句说过的话，有几格没关好。"""
    g = Geo(); rs = random.Random(v * 31 + 5); z0, z1 = .50, h - .55; plinth(g, -A, A, t, st='marble')
    r = RECT['props']['drawers']; hh = z1 - z0
    for i in range(2):
        x0 = -A + i * A; quad(g, (x0, -t, z0), (x0 + A, -t, z0), (x0 + A, -t, z1), (x0, -t, z1), mat='M_Prop', uv=[(r[0], r[1]), (r[2], r[1]), (r[2], r[1] + (r[3] - r[1]) * .8), (r[0], r[1] + (r[3] - r[1]) * .8)])
    n = 8; dz = (r[3] - r[1]) / 10; du = (r[2] - r[0]) / 4; cz_ = hh / n
    for _ in range(9):
        i, j = rs.randrange(8), rs.randrange(n); d = rs.choice((.05, .08, .14, .34)); x0 = -A + i * A / 4 + .03; x1 = x0 + A / 4 - .06; a = z0 + j * cz_ + .03; b = a + cz_ - .06; u0 = r[0] + du * (i % 4); vv = r[1] + dz * j
        quad(g, (x0, -t - d, a), (x1, -t - d, a), (x1, -t - d, b), (x0, -t - d, b), mat='M_Prop', uv=[(u0 + du * .04, vv + dz * .05), (u0 + du * .96, vv + dz * .05), (u0 + du * .96, vv + dz * .95), (u0 + du * .04, vv + dz * .95)]); bar(g, x0, x1, -t - d, -t, a, b, 'pearl', skip='fkt' if d > .2 else 'fk')
        if d > .2: quad(g, (x0 + .03, -t - d + .03, b - .05), (x1 - .03, -t - d + .03, b - .05), (x1 - .03, -t, b - .05), (x0 + .03, -t, b - .05), 'white')
    for k in range(5): x = -A + k * A / 2; bar(g, x - .05, x + .05, -t - .05, -t, z0, z1, 'silver', skip='btk')
    for j in (2, 5): course(g, -A, A, t, z0 + j * cz_ - .04, .08, .06, 'silver')
    extrude(g, [(-t, z1), (-t - .09, z1 + .06), (-t - .09, z1 + .30), (-t - .16, z1 + .36), (-t - .16, z1 + .48), (0, z1 + .55)], -A, A, ['pearl', 'dentil', 'gold', 'white', 'white']); return g


@part
def screen_wall(v=0, h=2 * H):
    """一二区交界：两层楼高的叫号屏墙。"""
    g = Geo(); t = .32; z1 = h - 1.06; plinth(g, -A, A, t, .7); face(g, [(-A, .7), (A, .7), (A, z1), (-A, z1)], -t, uv_trim('white', -.5, z1)); entab(g, -A, A, t, z1)
    w, hh = 5.3, 3.31; zc = 4.05; box(g, -w / 2 - .18, w / 2 + .18, -t - .22, -t, zc - hh / 2 - .18, zc + hh / 2 + .18, 'lilac', bev=.05, skip='k'); rquad(g, (-w / 2, -t - .225, zc - hh / 2), (w / 2, -t - .225, zc - hh / 2), (w / 2, -t - .225, zc + hh / 2), (-w / 2, -t - .225, zc + hh / 2), 'signs', 'led%d' % (1 + v % 8), 'M_Sign', b=1); rect_mould(g, -w / 2, w / 2, zc - hh / 2, zc + hh / 2, -t - .22, .05, .06, 'gold')
    bar(g, -A + .4, A - .4, -t - .12, -t, 1.55, 1.98, 'ink', bev=.03, skip='k'); rquad(g, (-2.75, -t - .125, 1.585), (2.75, -t - .125, 1.585), (2.75, -t - .125, 1.945), (-2.75, -t - .125, 1.945), 'signs', 'ticker', 'M_Sign', b=2)
    for i in range(7): x = -A + .9 + i * .8; face(g, rrect(x - .28, x + .28, .92, 1.36, .05, 1), -t - .008, uv_trim('mist' if i % 2 else 'pearl', .9, 1.4))
    return g


# ---------------------------------------------------------------- 栏杆、楼板边、楼梯
@part
def balustrade(L=P, h=1.16, ends=True, t=.10):
    """玻璃栏板、银立柱、金扶手。正面 -y 朝走道。"""
    g = Geo(); a = L / 2; extrude(g, [(-t, 0), (-t, .13), (-t + .03, .16), (t - .03, .16), (t, .13), (t, 0)], -a, a, ['pearl', 'gold', 'white', 'gold', 'pearl'], caps=ends); n = max(2, round(L / 1.65)) + 1
    for i in range(n):
        x = -a + .05 + (L - .10) * i / (n - 1); box(g, x - .035, x + .035, -.035, .035, .16, h - .05, 'silver', bev=.0, skip='bt')
    quad(g, (-a, -.006, .22), (a, -.006, .22), (a, -.006, h - .12), (-a, -.006, h - .12), 'white', 'M_Glass'); quad(g, (a, .006, .22), (-a, .006, .22), (-a, .006, h - .12), (a, .006, h - .12), 'white', 'M_Glass')
    tube(g, [(-a, 0, h), (a, 0, h)], .062, 8, 'gold', caps=ends); return g


@part
def fascia(L=P, d=1.5):
    """楼板朝空处的侧边：线脚、齿饰、往里收的底。正面 -y 朝外，上皮 z=0。"""
    g = Geo(); extrude(g, [(.55, -d), (.12, -d * .55), (.12, -.62), (0, -.56), (0, -.30), (-.10, -.24), (-.10, -.06), (-.04, 0), (.0, 0)], -L / 2, L / 2, ['pearl', 'soffit', 'pearl', 'dentil', 'pearl', 'white', 'gold', 'white']); return g


@part
def stairs(w, n=23, run=P, rise=H, carpet=0.):
    """直跑楼梯，朝 +y 上行，中心在原点。carpet 是地毯半宽。"""
    g = Geo(); d = run / n; h = rise / n; xs = [-w / 2, w / 2] if not carpet else [-w / 2, -carpet, carpet, w / 2]; sts = ['white'] if not carpet else ['white', 'lilac', 'white']
    for i in range(n):
        y = -run / 2 + i * d; z = i * h
        for a, b, st in zip(xs, xs[1:], sts):
            quad(g, (a, y, z), (b, y, z), (b, y, z + h - .035), (a, y, z + h - .035), 'pearl' if st == 'white' else st, vr=(.1, .5)); quad(g, (a, y, z + h - .035), (b, y, z + h - .035), (b, y - .03, z + h), (a, y - .03, z + h), 'gold')
            quad(g, (a, y - .03, z + h), (b, y - .03, z + h), (b, y + d, z + h), (a, y + d, z + h), st, vr=(.55, .85))
    return g


@part
def stair_rail(run=P, rise=H, w=.30, h=1.12, n=6):
    """楼梯边的斜墙帽和扶手，朝 +y 上行。"""
    g = Geo(); y0, y1 = -run / 2, run / 2; slope_box(g, -w / 2, w / 2, y0, y1, -.4, .30, rise - .4, rise + .30, 'white', 'white', ends=True)
    for x in (-w / 2 - .012, w / 2 + .012): s = 1 if x > 0 else -1; q = [(x, y0, .06), (x, y1, rise + .06), (x, y1, rise + .14), (x, y0, .14)]; quad(g, *(q if s > 0 else [q[1], q[0], q[3], q[2]]), 'gold')
    for i in range(n): k = (i + .5) / n; y = y0 + run * k; z = rise * k + .30; box(g, -.035, .035, y - .035, y + .035, z - .08, z + h - .34, 'silver', bev=0, skip='bt')
    tube(g, [(0, y0 - .25, h), (0, y0, h), (0, y1, rise + h), (0, y1 + .25, rise + h)], .062, 8, 'gold', caps=True); return g


@part
def spiral(n=46, rise=2 * H, r0=.95, r1=2.9, a0=0., turn=650.):
    """旋转楼梯：中柱、扇形踏步、外侧玻璃栏板和金扶手。a0 起步角、turn 总转角（度，逆时针上行）。"""
    g = Geo(); h = rise / n; da = math.radians(turn) / n; s0 = math.radians(a0); C = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
    for i in range(n):
        a, b = s0 + i * da, s0 + (i + 1) * da; z = i * h; zt = z + h; zb = max(-.0, zt - .32)
        quad(g, C(r0, a, z), C(r1, a, z), C(r1, a, zt), C(r0, a, zt), 'pearl', vr=(.1, .6)); quad(g, C(r0, a, zt), C(r1, a, zt), C(r1, b, zt), C(r0, b, zt), 'white', vr=(.5, .85))
        quad(g, C(r1, a, zb), C(r1, b, zb), C(r1, b, zt + .02), C(r1, a, zt + .02), 'white')
        if i > 1: quad(g, C(r1, a, zb), C(r0, a, zb), C(r0, b, zb + h * .0), C(r1, b, zb + h * .0), 'soffit', vr=(.1, .9))
        m = (a + b) / 2; rr = r1 - .07
        if i % 2 == 0: p = C(rr, m, 0); box(g, p[0] - .028, p[0] + .028, p[1] - .028, p[1] + .028, zt, zt + 1.02, 'silver', bev=0, skip='bt')
        q = [C(rr, a, zt + .12), C(rr, b, zt + .12 + h), C(rr, b, zt + .90 + h), C(rr, a, zt + .90)]; quad(g, *q, 'white', 'M_Glass'); quad(g, q[1], q[0], q[3], q[2], 'white', 'M_Glass')
    rr = r1 - .07; tube(g, [C(rr, s0 + math.radians(turn) * k / 64, rise * k / 64 + h + 1.04) for k in range(65)], .055, 6, 'gold', caps=True)
    lathe(g, [(r0 + .12, 0), (r0 + .12, .3), (r0 + .02, .4)], 20, ['marble', 'gold']); lathe(g, [(r0 + .02, .4), (r0 + .02, rise + 1.1)], 20, 'white')
    for z in (rise * .25, rise * .5, rise * .75): lathe(g, [(r0 + .02, z), (r0 + .07, z + .03), (r0 + .07, z + .16), (r0 + .02, z + .19)], 20, 'gold')
    lathe(g, [(r0 + .02, rise + 1.1), (r0 + .16, rise + 1.16), (r0 + .16, rise + 1.34), (0, rise + 1.55)], 20, ['gold', 'white', 'white']); return g


# ---------------------------------------------------------------- 闸门
@part
def gate_frame(led='led1', h=7.25, lamps=True):
    """门闸的塔柱和横梁，净宽 5.2，净高 7.25。中心在门线上，两面都是正面。"""
    g = Geo()
    for s in (-1, 1):
        x = s * 2.98; collar(g, .37, .52, [(.09, 0), (.09, .52), (.04, .60), (.04, .70), (-.06, .74)], ['marble', 'pearl', 'gold', 'gold'], x); column(g, .37, .52, .70, h + .05, x=x); collar(g, .37, .52, [(-.06, 4.70), (.05, 4.72), (.05, 4.84), (-.06, 4.86)], 'gold', x)
        for f in (0, 180): q = Geo(); face(q, rrect(-.13, .13, 1.0, 4.45, .12, 2), -.535, uv_trim('lilac', .8, 4.5)); face(q, rrect(-.13, .13, 5.1, h - .25, .12, 2), -.535, uv_trim('mist', 5, h)); g.put(q, x=x, rot=f)
        if lamps: lathe(g, [(.20, h + 1.5), (.11, h + 1.70)], 8, 'gold', x=x); lamp_ball(g, x, 0, h + 2.0, .34, 9, 5)
    box(g, -A, A, -.46, .46, h, h + 1.36, 'white', bev=.06, skip='')
    for f in (0, 180):
        q = Geo(); extrude(q, [(-.46, h + .02), (-.52, h + .05), (-.52, h + .15), (-.46, h + .18)], -A, A, 'gold'); extrude(q, [(-.46, h + 1.2), (-.58, h + 1.26), (-.58, h + 1.42), (0, h + 1.5)], -A, A, ['pearl', 'white', 'white']); w, hh = 1.76, 1.10
        box(q, -w / 2 - .1, w / 2 + .1, -.60, -.44, h + .02, h + hh + .22, 'lilac', bev=.04, skip='k'); rquad(q, (-w / 2, -.605, h + .12), (w / 2, -.605, h + .12), (w / 2, -.605, h + .12 + hh), (-w / 2, -.605, h + .12 + hh), 'signs', led, 'M_Sign', b=3 + f / 180)
        for s in (-1, 1): face(q, rrect(*sorted((s * 1.15, s * 2.45)), h + .34, h + 1.02, .10, 2), -.468, uv_trim('mist', h + .3, h + 1.1)); quad(q, *[(s * 1.8 + a, -.475, h + .68 + c) for a, c in ((0, -.13), (.13, 0), (0, .13), (-.13, 0))], 'gold')
        g.put(q, rot=f)
    return g


@part
def gate_leaf(sign='gate_A', st='lilac', w=5.2, h=4.72):
    """沉进地里的门扇，原点在门底中心。"""
    g = Geo(); a = w / 2; box(g, -a, a, -.13, .13, 0, h, 'silver', bev=.04, skip='b')
    for f in (0, 180):
        q = Geo(); y = -.135
        for s in (-1, 1): x0, x1 = sorted((s * .92, s * (a - .16))); face(q, rrect(x0, x1, .30, h - .62, .10, 3), y, uv_trim(st, .1, h - .4)); rect_mould(q, x0 + .16, x1 - .16, .48, h - .80, y, .035, .06, 'gold')
        face(q, rrect(-.80, .80, .30, h - .62, .10, 3), y, uv_trim('white' if st != 'white' else 'mist', .1, h)); sw, sh = 1.36, 1.60; z = 1.72; box(q, -sw / 2 - .10, sw / 2 + .10, y - .09, y, z - .10, z + sh + .10, 'gold', bev=.03, skip='k'); rquad(q, (-sw / 2, y - .095, z), (sw / 2, y - .095, z), (sw / 2, y - .095, z + sh), (-sw / 2, y - .095, z + sh), 'signs', sign, 'M_Sign', b=1 + f / 180)
        rect_mould(q, -.64, .64, .46, 1.42, y, .035, .05, 'gold'); face(q, rrect(-.50, .50, .60, 1.28, .05, 1), y - .006, uv_trim('mist' if st != 'white' else 'pearl', .2, 1.5)); c = [(0, .70), (.24, .94), (0, 1.18), (-.24, .94)]; face(q, c, y - .05, uv_trim('gold', .7, 1.2)); [quad(q, (c[i][0] * 1.35, y - .006, .94 + (c[i][1] - .94) * 1.35), (c[(i + 1) % 4][0] * 1.35, y - .006, .94 + (c[(i + 1) % 4][1] - .94) * 1.35), (c[(i + 1) % 4][0], y - .05, c[(i + 1) % 4][1]), (c[i][0], y - .05, c[i][1]), 'white') for i in range(4)]
        extrude(q, [(y, 3.52), (y - .04, 3.55), (y - .04, 3.90), (y, 3.93)], -.74, .74, ['gold', 'frieze', 'gold'])
        extrude(q, [(y, h - .42), (y - .05, h - .38), (y - .05, h - .24), (y, h - .20)], -a + .06, a - .06, ['gold', 'dentil', 'gold']); g.put(q, rot=f)
    return g


@part
def dock_gate(w=5.4, h=1.5):
    """云桥没到时拦在桥头的小闸，随桥一起沉下去。"""
    g = Geo(); a = w / 2
    for z in (.45, .95): tube(g, [(-a, 0, z), (a, 0, z)], .05, 6, 'silver')
    tube(g, [(-a, 0, h - .1), (a, 0, h - .1)], .07, 8, 'gold')
    for i in range(7): x = -a + .06 + (w - .12) * i / 6; box(g, x - .03, x + .03, -.03, .03, 0, h - .12, 'silver', bev=0, skip='b')
    for f in (0, 180):
        q = Geo(); box(q, -1.0, 1.0, -.10, -.045, .52, .52 + .39, 'gold', bev=.015, skip='k'); rquad(q, (-.96, -.105, .54), (.96, -.105, .54), (.96, -.105, .87), (-.96, -.105, .87), 'signs', 'way10', 'M_Sign', b=1); g.put(q, rot=f)
    return g


def beacon(g):
    """长明灯塔信标：白塔身、淡紫环带、灯室、金顶。2.5 米。"""
    lathe(g, [(.62, 0), (.62, .16), (.54, .22), (.54, .30)], 14, ['marble', 'gold', 'white']); lathe(g, [(.44, .30), (.40, .72)], 14, 'white'); lathe(g, [(.40, .72), (.375, 1.0)], 14, 'lilac'); lathe(g, [(.375, 1.0), (.335, 1.42)], 14, 'white')
    lathe(g, [(.335, 1.42), (.50, 1.50), (.50, 1.58), (.24, 1.60)], 14, ['gold', 'gold', 'white']); lathe(g, [(.24, 1.60), (.24, 2.02)], 12, 'white', 'M_Glass'); lamp_ball(g, 0, 0, 1.82, .17, 10, 6)
    for i in range(6): a = i / 6 * math.tau; bar(g, .245 * math.cos(a) - .014, .245 * math.cos(a) + .014, .245 * math.sin(a) - .014, .245 * math.sin(a) + .014, 1.60, 2.02, 'gold', skip='bt')
    lathe(g, [(.24, 2.02), (.34, 2.04), (.31, 2.10), (.15, 2.28), (.03, 2.36)], 14, ['gold', 'gold', 'lilac', 'lilac']); ball(g, 0, 0, 2.42, .06, 'gold', 8, 6)
    for i in range(10): a = i / 10 * math.tau; bar(g, .47 * math.cos(a) - .01, .47 * math.cos(a) + .01, .47 * math.sin(a) - .01, .47 * math.sin(a) + .01, 1.58, 1.76, 'silver', skip='b')
    tube(g, [(.47 * math.cos(i / 16 * math.tau), .47 * math.sin(i / 16 * math.tau), 1.77) for i in range(16)], .014, 5, 'gold', closed=True)
    return g


# ---------------------------------------------------------------- 家具和小件
@part
def terminal(scr='scr_ticket'):
    """取号机 / 评价机：弧面机身、斜屏、出票口、顶上一圈灯。正面 -y。"""
    g = Geo(); box(g, -.62, .62, -.52, .52, 0, .12, 'marble', bev=.03, skip='b'); box(g, -.50, .50, -.40, .40, .12, .20, 'gold', bev=.02, skip='b')
    prof = [(-.34, .20), (-.34, .86), (-.42, 1.02), (-.14, 1.98), (.02, 2.06), (.16, 1.98), (.32, .20)]; extrude(g, prof, -.44, .44, ['white', 'pearl', 'lilac', 'gold', 'white', 'white'], caps=True, cap_st='white')
    f = lambda x, k, o=0.: (x, -.42 + .28 * k - .96 * o, 1.02 + .96 * k + .28 * o)      # 斜屏上的点，o 是离屏距离
    q = lambda x0, x1, k0, k1, o: [f(x0, k0, o), f(x1, k0, o), f(x1, k1, o), f(x0, k1, o)]
    rquad(g, *q(-.36, .36, .06, .92, .012), 'signs', scr, 'M_Sign', b=1)
    for x in (-.40, .40): tube(g, [f(x, .02, .02), f(x, .97, .02)], .022, 6, 'gold')
    box(g, -.20, .20, -.40, -.33, .66, .74, 'ink', bev=.01, skip='k'); r = RECT['props']['forms']; e = r[0] + (r[2] - r[0]) / 3; quad(g, (-.10, -.41, .44), (.10, -.41, .44), (.10, -.405, .70), (-.10, -.405, .70), mat='M_Prop', uv=[(r[0], r[1]), (e, r[1]), (e, r[3]), (r[0], r[3])])
    for z in (.32, .40, .48): bar(g, -.34, -.20, -.355, -.33, z, z + .03, 'silver', skip='k');
    lathe(g, [(.10, 2.04), (.10, 2.10), (.06, 2.14)], 8, 'gold', y=.02); lathe(g, [(.06, 2.14), (.06, 2.34)], 8, 'silver', y=.02); tube(g, [(.30 * math.cos(i / 16 * math.tau), .02 + .30 * math.sin(i / 16 * math.tau), 2.38) for i in range(16)], .035, 6, 'gold', closed=True)
    k = Geo(); lathe(k, [(.0, 2.33), (.22, 2.35), (.24, 2.40), (0, 2.44)], 14, 'white', y=.02); V, F, T, M, S, G, B = k.arrays(); g.add(V, F, np.full_like(T, .5), 'M_Lamp', smooth=True); return g


@part
def lever_base():
    """拉杆的底座（不动的部分）。正面 -y。"""
    g = Geo(); box(g, -.42, .42, -.34, .34, 0, .14, 'marble', bev=.03, skip='b'); prof = [(-.26, .14), (-.26, .78), (-.18, .98), (.18, .98), (.26, .78), (.26, .14)]; extrude(g, prof, -.30, .30, ['white', 'lilac', 'white', 'lilac', 'white'], caps=True)
    for s in (-1, 1): lathe_x(g, s * .30, s * .36, .16, .80, 'gold')
    sw, sh = .40, .47; r = RECT['signs']['gate_P']; rquad(g, (-sw / 2, -.265, .20), (sw / 2, -.265, .20), (sw / 2, -.265, .20 + sh), (-sw / 2, -.265, .20 + sh), 'signs', 'gate_P', 'M_Sign', b=1); return g


def lathe_x(g, x0, x1, r, z, st, y=0., n=12):
    """横着的圆盘（轴沿 x）。"""
    k = Geo(); a, b = min(x0, x1), max(x0, x1); lathe(k, [(0, a), (r, a), (r, b), (0, b)], n, st); V, F, T, M, S, G, B = k.arrays(); W = np.stack([V[:, 2], V[:, 0] + y, V[:, 1] + z], 1); g.add(W, F, T, 'M_Arch', smooth=False)


@part
def lever_arm():
    """拉杆的杆（A_ 对象，原点在转轴）。"""
    g = Geo(); tube(g, [(0, 0, 0), (0, 0, .62)], .035, 8, 'silver', caps=True); ball(g, 0, 0, .70, .11, 'gold', 12, 8); lathe(g, [(.05, .30), (.06, .33), (.06, .38), (.05, .41)], 8, 'gold')
    for s in (-1, 1): bar(g, s * .34 - .02, s * .34 + .02, -.03, .03, -.03, .24, 'silver', skip=''), tube(g, [(s * .34, 0, .22), (0, 0, .26)], .025, 6, 'silver')
    return g


@part
def seat_row(n=4, st='lilac'):
    """候诊椅：一根银梁上 n 个淡紫软座。正面 -y。"""
    g = Geo(); w = .60; L = n * w; tube(g, [(-L / 2, .05, .30), (L / 2, .05, .30)], .045, 6, 'silver', caps=True)
    for s in (-1, 1): x = s * (L / 2 - .3); bar(g, x - .03, x + .03, -.05, .15, .04, .30, 'silver', skip='bt'); box(g, x - .04, x + .04, -.32, .38, 0, .05, 'silver', bev=0, skip='b')
    for i in range(n):
        x = -L / 2 + w * (i + .5); q = .265; prof = [(-.25, .40), (-.24, .47), (.16, .45), (.24, .54), (.34, .92), (.38, .92), (.29, .50), (.20, .39)]; extrude(g, prof, x - q, x + q, [st, st, st, st, 'gold', 'frieze', 'white'], caps=True, cap_st='white')
    for i in range(n + 1): x = -L / 2 + w * i; bar(g, x - .025, x + .025, -.18, .24, .615, .655, 'silver', skip=''), bar(g, x - .015, x + .015, .0, .05, .32, .62, 'silver', skip='btk')
    return g


@part
def desk_form():
    """填单台：斜面台、台灯、表格、笔。双面。"""
    g = Geo(); box(g, -1.5, 1.5, -.12, .12, 0, .92, 'white', bev=.02, skip='b')
    for s in (-1, 1): box(g, s * 1.42 - .10, s * 1.42 + .10, -.42, .42, 0, .10, 'marble', bev=.02, skip='b'); box(g, s * 1.42 - .06, s * 1.42 + .06, -.34, .34, .10, .94, 'lilac', bev=.02, skip='b')
    extrude(g, [(-.52, .90), (-.52, .96), (0, 1.12), (.52, .96), (.52, .90), (-.52, .90)], -1.62, 1.62, ['gold', 'white', 'white', 'gold', 'pearl'], caps=True); r = RECT['props']['forms']; rs = random.Random(3)
    for f in (0, 180):
        q = Geo()
        for i in range(3): x = -1.05 + i * 1.0; k = (r[2] - r[0]) / 3; a = lambda y: .96 + (.52 + y) / .52 * .16 + .008; quad(q, (x - .15, -.46, a(-.46)), (x + .15, -.46, a(-.46)), (x + .15, -.06, a(-.06)), (x - .15, -.06, a(-.06)), mat='M_Prop', uv=[(r[0] + k * i, r[1]), (r[0] + k * (i + 1), r[1]), (r[0] + k * (i + 1), r[3]), (r[0] + k * i, r[3])]); tube(q, [(x + .22, -.40, a(-.40) + .012), (x + .26, -.16, a(-.16) + .012)], .010, 5, 'gold')
        g.put(q, rot=f)
    for x in (-.55, .55): lathe(g, [(.09, 1.11), (.09, 1.15), (.02, 1.17)], 8, 'gold', x=x); lathe(g, [(.018, 1.17), (.018, 1.50)], 6, 'gold', x=x); lathe(g, [(.19, 1.46), (.17, 1.50), (.07, 1.62), (.02, 1.64)], 10, ['gold', 'lilac', 'gold'], x=x); lamp_ball(g, x, 0, 1.48, .07, 8, 5)
    return g


@part
def queue_post(h=1.02):
    """普通大小的一米线护栏杆。"""
    g = Geo(); lathe(g, [(.19, 0), (.19, .03), (.05, .07), (.032, .10)], 10, ['silver'] * 3); lathe(g, [(.032, .10), (.032, h - .12)], 8, 'silver'); lathe(g, [(.045, h - .12), (.045, h - .02), (.03, h)], 8, ['lilac', 'gold']); ball(g, 0, 0, h + .03, .045, 'gold', 8, 5); return g


@part
def queue_belt(L, h=1.02):
    """两根小护栏之间的带子，沿 x。"""
    g = Geo(); n = 7; xs = np.linspace(-L / 2, L / 2, n); q = 1 - (2 * xs / L) ** 2; v0, v1 = TRIM['belt_lilac']; z = h - .07 - .05 * q
    V = np.stack([np.stack([xs, xs * 0, z - .045], 1), np.stack([xs, xs * 0, z + .045], 1)]); uv = np.stack([np.stack([xs / U, xs * 0 + v0], 1), np.stack([xs / U, xs * 0 + v1], 1)]); sheet(g, V, uv, 'M_Cloth', two=True, sway=np.tile(q * .25, (2, 1))); return g


@part
def hang_sign(name, L=4.2, drop=1.4, poles=True):
    """吊着的指示牌：两面都有字，原点在牌底中心；drop 是吊杆长度。"""
    g = Geo(); r = RECT['signs'][name]; h = L * (r[3] - r[1]) / (r[2] - r[0]); a = L / 2; box(g, -a - .08, a + .08, -.10, .10, 0, h + .16, 'gold', bev=.04, skip='')
    for f in (0, 180): q = Geo(); rquad(q, (-a, -.105, .08), (a, -.105, .08), (a, -.105, .08 + h), (-a, -.105, .08 + h), 'signs', name, 'M_Sign', b=1); g.put(q, rot=f)
    if poles:
        for s in (-1, 1): tube(g, [(s * a * .7, 0, h + .14), (s * a * .7, 0, h + .16 + drop)], .03, 6, 'silver')
    return g


@part
def sign_gantry(name, L=3.6):
    """指示牌门架：两根银杆立在口子两边的柱头上（从金球里穿出来），横杆底下吊一块双面牌。原点在地面，牌底离地 7.1 米。"""
    g = Geo(); r = RECT['signs'][name]; h = L * (r[3] - r[1]) / (r[2] - r[0]); z = 7.1; q = z + h + .52; g.put(hang_sign(name, L, q - z - h - .16), 0, 0, z); tube(g, [(-P / 2 - .35, 0, q), (P / 2 + .35, 0, q)], .06, 7, 'gold')
    for s in (-1, 1): x = s * P / 2; lathe(g, [(.055, 5.7), (.045, q)], 7, 'silver', x=x); lathe(g, [(.13, q - .16), (.13, q - .02), (.07, q + .04), (.0, q + .26)], 8, ['gold', 'gold', 'gold'], x=x); tube(g, [(x - s * .02, 0, q - .85), (x - s * .8, 0, q - .03)], .025, 5, 'silver')
    return g


@part
def standee(name='p1'):
    """落地海报架。正面 -y。"""
    g = Geo(); w, h = .86, 1.30; box(g, -.34, .34, -.26, .26, 0, .05, 'silver', bev=.015, skip='b'); tube(g, [(0, .05, .05), (0, .05, .62)], .025, 6, 'silver'); box(g, -w / 2 - .05, w / 2 + .05, -.04, .04, .52, .52 + h + .10, 'gold', bev=.02, skip='')
    for f in (0, 180): q = Geo(); rquad(q, (-w / 2, -.045, .57), (w / 2, -.045, .57), (w / 2, -.045, .57 + h), (-w / 2, -.045, .57 + h), 'signs', name, 'M_Sign', b=1); g.put(q, rot=f)
    return g


@part
def globe_lamp(h=3.2):
    """细高的地灯。"""
    g = Geo(); lathe(g, [(.24, 0), (.24, .08), (.10, .16), (.05, .30)], 10, ['marble', 'gold', 'silver']); lathe(g, [(.05, .30), (.045, h - .5)], 8, 'silver'); lathe(g, [(.045, h - .5), (.13, h - .42), (.15, h - .36), (.05, h - .34)], 10, 'gold'); lamp_ball(g, 0, 0, h - .14, .24, 12, 7); return g


@part
def carpet_strip(L, w=2.6, st='lilac'):
    """一条长毯，沿 y，离地 1.5 厘米带厚度。"""
    g = Geo(); r = RECT['props']['carpet']; n = max(1, round(L / (w * 1.0)));
    for i in range(n): y0 = -L / 2 + L * i / n; y1 = y0 + L / n; quad(g, (-w / 2, y0, .02), (w / 2, y0, .02), (w / 2, y1, .02), (-w / 2, y1, .02), mat='M_Prop', uv=[(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])])
    for x, s in ((-w / 2, -1), (w / 2, 1)): q = [(x, -L / 2, 0), (x, L / 2, 0), (x, L / 2, .02), (x, -L / 2, .02)]; quad(g, *(q if s > 0 else [q[1], q[0], q[3], q[2]]), 'gold')
    for y, s in ((-L / 2, -1), (L / 2, 1)): q = [(-w / 2, y, 0), (w / 2, y, 0), (w / 2, y, .02), (-w / 2, y, .02)]; quad(g, *(q if s < 0 else [q[1], q[0], q[3], q[2]]), 'gold')
    return g


# ---------------------------------------------------------------- 中殿
@part
def nave_pier(h=16.5, storeys=4):
    """中殿的壁柱：每层一道金箍，顶上托肋拱。"""
    g = Geo(); a = .56; box(g, -a - .1, a + .1, -a - .1, a + .1, 0, .62, 'marble', bev=.05, skip='b'); box(g, -a + .06, a - .06, -a + .06, a - .06, .62, h - .7, 'white', bev=.06, skip='bt')
    for k in range(1, storeys + 1): z = k * H - .24; box(g, -a, a, -a, a, z, z + .26, 'gold' if k % 2 == 0 else 'dentil', bev=.03, skip='')
    for s in (0, 90, 180, 270):
        q = Geo()
        for k in range(storeys): z0 = max(.9, k * H + .40); z1 = (k + 1) * H - .55; face(q, rrect(-.14, .14, z0, min(z1, h - 1.0), .13, 2), -a + .046, uv_trim('lilac' if k == 0 else 'mist', z0, z1))
        g.put(q, rot=s)
    box(g, -a - .02, a + .02, -a - .02, a + .02, h - .7, h - .5, 'gold', bev=.02, skip=''); box(g, -a - .16, a + .16, -a - .16, a + .16, h - .5, h, 'white', bev=.07, skip='b'); return g


@part
def rib(span=13.2, rise=4.2, d=.62, w=.62, n=20):
    """跨中殿的肋拱，沿 x，两脚在 z=0。"""
    g = Geo(); an = np.linspace(math.pi, 0, n + 1); O = np.stack([np.cos(an) * span / 2, an * 0, np.sin(an) * rise], 1); T_ = np.gradient(O, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; Z = np.stack([-T_[:, 2], an * 0, T_[:, 0]], 1); Y = np.tile((0., 1., 0.), (n + 1, 1)); a = w / 2
    pr = [(-a, 0), (-a, .10), (-a + .07, .12), (-a + .07, d - .12), (-a, d - .10), (-a, d), (a, d), (a, d - .10), (a - .07, d - .12), (a - .07, .12), (a, .10), (a, 0), (-a, 0)]
    sweep(g, pr, O, Y, Z, ['white', 'gold', 'lilac', 'gold', 'white', 'white', 'white', 'gold', 'lilac', 'gold', 'white', 'soffit'], smooth=True); return g


@part
def tube_run(pts, r=.30, rings=3.3, st='silver'):
    """气送管：下半是银槽（外白内淡紫），上半罩玻璃，两道金边，隔几米一个箍。pts 是元组。"""
    g = Geo(); P_ = np.array(pts, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]); n = max(2, int(L[-1] / rings) + 1)
    flat = [k for k in range(len(P_) - 1) if np.hypot(*(P_[k + 1] - P_[k])[:2]) > .1 * np.linalg.norm(P_[k + 1] - P_[k])]                # 竖直段的槽口朝向跟最近的斜段走，不然会拧 90 度
    for k in range(len(P_) - 1):
        p, e = P_[k], P_[k + 1]; m = max(1, round((L[k + 1] - L[k]) / 13.2)); d = (e - p) / np.linalg.norm(e - p); f = min(flat, key=lambda i: abs(i - k)) if flat else None; s = np.cross((P_[f + 1] - P_[f]) if flat else (0, 1., 0), (0, 0, 1.)); s /= np.linalg.norm(s); t = np.cross(s, d); c = lambda a, q, o: q + (s * math.cos(a) + t * math.sin(a)) * o
        for i in range(m):
            a_, b_ = p + (e - p) * i / m, p + (e - p) * (i + 1) / m
            for A0, A1, mat, sts, cnt in ((math.pi - .15, math.tau + .15, 'M_Arch', 'white', 4), (.15, math.pi - .15, 'M_Glass', 'white', 3)):
                an = np.linspace(A0, A1, cnt + 1)
                for j in range(cnt):
                    q = [c(an[j], a_, r), c(an[j + 1], a_, r), c(an[j + 1], b_, r), c(an[j], b_, r)]; quad(g, *q[::-1], sts, mat, smooth=False, vr=(.1 + .2 * j, .3 + .2 * j))
                    if mat == 'M_Arch' and r > .29: quad(g, *[c(x, y, r - .035) for x, y in ((an[j], a_), (an[j + 1], a_), (an[j + 1], b_), (an[j], b_))], 'mist', mat, vr=(.1 + .2 * j, .3 + .2 * j))
            for A0 in (math.pi - .15, .15): x = c(A0, a_, r + .012), c(A0, b_, r + .012); tube(g, x, .032, 4, 'gold', smooth=False)
    for s in np.linspace(.12, L[-1] - .12, n):
        i = min(len(P_) - 2, max(0, np.searchsorted(L, s) - 1)); d = (P_[i + 1] - P_[i]) / (L[i + 1] - L[i]); p = P_[i] + d * (s - L[i]); tube(g, [p - d * .10, p - d * .05, p + d * .05, p + d * .10], 0, 10, 'lilac', rs=[r, r + .06, r + .06, r])
    return g


@part
def capsule():
    """气送管里的文件筒（A_ 对象，沿 x）。"""
    g = Geo(); tube(g, [(-.34, 0, 0), (.34, 0, 0)], .20, 10, 'lilac', caps=True)
    for x in (-.30, .30): tube(g, [(x - .05, 0, 0), (x + .05, 0, 0)], .225, 10, 'gold', caps=True)
    return g


@part
def cloud_bridge(L, w=5.4, seed=0):
    """云桥：白桥面、金边、两侧玻璃栏，底下托着一团云。沿 y，原点在桥中心，上皮 z=0。"""
    g = Geo(); a = w / 2; n = max(2, round(L / 1.65)); r = RECT['props']['carpet']
    for i in range(n): y0 = -L / 2 + L * i / n; y1 = y0 + L / n; quad(g, (-a + .5, y0, 0), (a - .5, y0, 0), (a - .5, y1, 0), (-a + .5, y1, 0), mat='M_Floor', uv=[(x / 13.2, y / 13.2) for x, y in ((-a + .5, y0), (a - .5, y0), (a - .5, y1), (-a + .5, y1))])
    for s in (-1, 1):
        x0, x1 = sorted((s * (a - .5), s * a)); quad(g, (x0, -L / 2, 0), (x1, -L / 2, 0), (x1, L / 2, 0), (x0, L / 2, 0), mat='M_Arch', uv=[(0, TRIM['mist'][0] + .01), (0, TRIM['mist'][1] - .01), (L / U, TRIM['mist'][1] - .01), (L / U, TRIM['mist'][0] + .01)])
        k = Geo(); k.put(balustrade(L), rot=90 if s < 0 else 270); g.put(k, x=s * (a - .14))
        q = Geo(); extrude(q, [(.5, -.62), (.10, -.42), (.10, -.30), (0, -.26), (0, -.04), (.04, 0)], -L / 2, L / 2, ['pearl', 'pearl', 'pearl', 'gold', 'white']); g.put(q, x=s * a, rot=90 if s > 0 else 270)
    for s in (-1, 1): q = Geo(); extrude(q, [(.5, -.62), (0, -.42), (0, -.04), (.04, 0)], -a, a, ['pearl', 'gold', 'white']); g.put(q, y=s * L / 2, rot=0 if s < 0 else 180)
    quad(g, (a - .5, -L / 2 + .5, -.62), (-a + .5, -L / 2 + .5, -.62), (-a + .5, L / 2 - .5, -.62), (a - .5, L / 2 - .5, -.62), 'soffit'); return g


@part
def bay(pic, sign='help', lod=1, base=False):
    """单窗开间，3.3 宽 × 3.84 高：圆厅看台和服务塔用，按需要缩放。"""
    g = Geo(); t = .30; p = service_window(g, 0, 0, pic, sign, t, lod, 1); a = A / 2; z0 = .50 if base else 0.
    if base: plinth(g, -a, a, t)
    face(g, [(-a, z0), (a, z0), (a, H - .2), (-a, H - .2)], -t, uv_trim('white', -.6, H), holes=[p]); course(g, -a, a, t, H - .2, .20, .10); return g


@part
def niche(d=1.35):
    """闸门旁的壁龛：灯塔嵌在里面，不占走道。宽 3.3、高一层，正面 -y。"""
    g = Geo(); t = .30; a = A / 2; p = arch_path(1.80, 0, 2.05, .90, 10); q = [(-a, 0)] + p + [(a, 0), (a, H - .2), (-a, H - .2)]; face(g, q[::-1] if area2(q) < 0 else q, -t, uv_trim('white', -.6, H)); reveal(g, p, -t, d, 'pearl', smooth=True); face(g, p, d, uv_trim('lilac', 0, 3))
    moulding(g, p, [(0, 0), (-.06, 0), (-.06, .09), (-.12, .11), (-.12, .22), (0, .26)], ['gold', 'gold', 'pearl', 'white', 'pearl'], y=-t); course(g, -a, a, t, H - .2, .20, .10)
    for s in (-1, 1): x0, x1 = sorted((s * .90, s * a)); plinth(g, x0, x1, t)
    quad(g, (-.9, -t, .012), (.9, -t, .012), (.9, d, .012), (-.9, d, .012), 'marble')
    for i in range(9): b = math.pi * i / 8; tube(g, [(.42 * math.cos(b), d - .03, 1.98 + .42 * math.sin(b)), (.80 * math.cos(b), d - .03, 1.98 + .80 * math.sin(b))], .022, 4, 'gold')
    ball(g, 0, -t - .13, 3.10, .12, 'gold', 8, 5); return g


# ---------------------------------------------------------------- 组装时补的零件
@part
def ledge(t=.30, L=P):
    """悬崖窗墙的收头：楼板边上一道檐口，上皮 z=0。"""
    g = Geo(); extrude(g, [(-t, -.30), (-t - .12, -.24), (-t - .12, -.10), (-t - .18, -.06), (-t - .18, .0), (-t - .14, .03), (0, .03)], -L / 2, L / 2, ['pearl', 'dentil', 'pearl', 'gold', 'white', 'white']); return g


@part
def win_pier(h, w=.88, storey=H, crown=True):
    """窗口墙之间的方柱，每层一道箍，高度任意。"""
    g = Geo(); a = w / 2; b = a - .05; collar(g, a, a, [(.07, 0), (.07, .48), (-.05, .55)], ['marble', 'pearl']); column(g, b, b, .52, h - .30); k = 1
    while k * storey < h - .8: z = k * storey - .22; collar(g, b, b, [(-.04, z), (.055, z + .06), (-.04, z + .19)], ['gold' if k % 2 else 'silver', 'white']); k += 1
    for f in (0, 90, 180, 270):
        q = Geo()
        for i in range(k):
            z0, z1 = max(.95, i * storey + .45), min((i + 1) * storey - .6, h - .75)
            if z1 - z0 > .5: face(q, rrect(-.09, .09, z0, z1, .085, 1) if i < 2 else [(-.08, z0), (.08, z0), (.08, z1), (-.08, z1)], -b - .012, uv_trim('lilac' if i == 0 else 'mist', z0, z1))
        g.put(q, rot=f)
    collar(g, a, a, [(-.06, h - .33), (.03, h - .27), (.12, h - .17), (.12, h + .04), (None, 0)], ['gold', 'pearl', 'white', 'white'])
    if crown: lathe(g, [(.15, h + .04), (.08, h + .19)], 6, 'white'); ball(g, 0, 0, h + .37, .22, 'gold', 9, 5)
    return g


@part
def newel(h=1.34, top=True):
    """栏杆拐角的小柱；紧挨着别的柱子时用平顶的。"""
    g = Geo(); column(g, .16, .16, 0, h - .05, ch=.025); collar(g, .16, .16, [(-.03, h - .08), (.04, h - .06), (.04, h - .01), (.02, h), (None, 0)], ['pearl', 'gold', 'gold', 'gold'])
    if top: ball(g, 0, 0, h + .12, .13, 'gold', 10, 6)
    return g


@part
def note_stand():
    """放字条的小讲台。正面 -y。"""
    g = Geo(); lathe(g, [(.22, 0), (.22, .05), (.06, .10), (.04, .16)], 10, ['marble', 'gold', 'silver']); lathe(g, [(.04, .16), (.04, .98)], 8, 'silver'); k = Geo(); box(k, -.22, .22, -.02, .02, -.17, .17, 'lilac', bev=.01, skip=''); r = RECT['props']['forms']; e = r[0] + (r[2] - r[0]) / 3; quad(k, (-.115, -.026, -.14), (.115, -.026, -.14), (.115, -.026, .15), (-.115, -.026, .15), mat='M_Prop', uv=[(r[0], r[1]), (e, r[1]), (e, r[3]), (r[0], r[3])]); bar(k, -.06, .06, -.045, -.02, .12, .17, 'gold', skip='k'); g.put(k, z=1.06, tilt=-52); return g


@part
def led_tower(h=7.6):
    """叫号厅中央的四面叫号柱。"""
    g = Geo(); box(g, -1.25, 1.25, -1.25, 1.25, 0, .55, 'marble', bev=.06, skip='b'); box(g, -.95, .95, -.95, .95, .55, h - .5, 'white', bev=.08, skip='bt'); box(g, -1.05, 1.05, -1.05, 1.05, h - .5, h - .36, 'gold', bev=.03, skip=''); box(g, -1.22, 1.22, -1.22, 1.22, h - .36, h, 'white', bev=.08, skip='b')
    for i, f in enumerate((0, 90, 180, 270)):
        q = Geo(); w, hh = 3.2, 2.0; box(q, -w / 2 - .12, w / 2 + .12, -1.72, -1.52, 4.2, 4.44 + hh, 'lilac', bev=.05, skip=''); rquad(q, (-w / 2, -1.725, 4.32), (w / 2, -1.725, 4.32), (w / 2, -1.725, 4.32 + hh), (-w / 2, -1.725, 4.32 + hh), 'signs', 'led%d' % (1 + (i * 3 + 1) % 8), 'M_Sign', b=i + 1)
        for s in (-1, 1): bar(q, s * .5 - .05, s * .5 + .05, -1.54, -.9, 5.2, 5.3, 'silver', skip='fk')
        rect_mould(q, -.62, .62, 1.0, 3.7, -.95, .04, .08, 'mist'); w, hh = .92, 1.394; rquad(q, (-w / 2, -.965, 1.65), (w / 2, -.965, 1.65), (w / 2, -.965, 1.65 + hh), (-w / 2, -.965, 1.65 + hh), 'signs', 'p%d' % (1 + i), 'M_Sign', b=i + 5); g.put(q, rot=f)
    lathe(g, [(.5, h), (.5, h + .12), (.2, h + .3)], 12, ['white', 'gold']); lamp_ball(g, 0, 0, h + .75, .5, 12, 8); return g


@part
def portal(w=5.4, h=7.2, H_=2 * H, t=.30):
    """两层楼高的门洞（半堵墙）：方洞圆角、一圈线脚、洞顶一颗金扣。"""
    g = Geo(); r = .55; a = w / 2; p = [(-a, 0), (-a, h - r)] + [(-a + r - r * math.cos(x), h - r + r * math.sin(x)) for x in np.linspace(0, math.pi / 2, 5)[1:]] + [(a - r + r * math.sin(x), h - r + r * math.cos(x)) for x in np.linspace(0, math.pi / 2, 5)] + [(a, 0)]
    q = [(-A, 0)] + p + [(A, 0), (A, H_), (-A, H_)]; q = [v for i, v in enumerate(q) if i == 0 or math.dist(v, q[i - 1]) > 1e-6]; face(g, q[::-1] if area2(q) < 0 else q, -t, uv_trim('white', -1, H_)); reveal(g, p, -t, 0, 'pearl'); moulding(g, p, [(0, 0), (-.06, 0), (-.06, .09), (-.12, .11), (-.12, .22), (0, .26)], ['gold', 'gold', 'pearl', 'white', 'pearl'], y=-t)
    for s in (-1, 1): x0, x1 = sorted((s * a, s * A)); plinth(g, x0 + (.0 if s > 0 else 0), x1, t)
    ball(g, 0, -t - .16, h + .12, .16, 'gold', 8, 5); return g


@part
def tube_stand(mouth=True, h=2.35):
    """套在墩顶上的管座，把原来的金球罩在里面。mouth 是接管口的；不是的话往上收成一根细柱，托住从上面过的管子。"""
    g = Geo(); lathe(g, [(.48, 0), (.48, .09), (.40, .15), (.40, .60), (.36, .68), (.26, .70)], 10, ['gold', 'white', 'white', 'gold', 'gold'])
    if not mouth: lathe(g, [(.27, .69), (.085, .84), (.065, 1.05), (.065, h - .16), (.20, h - .07), (.20, h + .03)], 8, ['white', 'white', 'silver', 'gold', 'gold'])
    return g


@part
def exit_portal():
    """入口背后的大门：关着，牌子写「出口（维护中）」。13.2 米宽，正面 -y。"""
    g = Geo(); t = .40; W = P; h = 9.4; p = arch_path(6.4, 0, 4.6, 3.0, 16); hb = 8.45; q = [(-W, 0)] + p + [(W, 0), (W, hb), (-W, hb)]; face(g, q[::-1] if area2(q) < 0 else q, -t, uv_trim('white', -1, h)); face(g, [(-W, hb), (W, hb), (W, h), (-W, h)], -t, uv_trim('white', -1, h)); d = .55; reveal(g, p, -t, -t + d, 'pearl')
    moulding(g, p, [(0, 0), (-.08, 0), (-.08, .12), (-.20, .16), (-.20, .46), (-.08, .50), (-.08, .62), (0, .66)], ['gold', 'gold', 'pearl', 'white', 'pearl', 'lilac', 'pearl'], y=-t)
    for s in (-1, 1): x0, x1 = sorted((s * 3.2, s * W)); plinth(g, x0, x1, t, .6)
    entab(g, -W, W, t, h, back=.1); y = -t + d; face(g, p, y, uv_trim('mist', 0, 8))
    for s in (-1, 1):                                                   # 两扇门板，各两块凸镶板和一根竖拉手
        for z0, z1 in ((.5, 2.3), (2.7, 4.7)): x0, x1 = sorted((s * .35, s * 2.85)); plate(g, rrect(x0, x1, z0, z1, .12, 2), y - .10, y, uv_trim('white', z0 - 1, z1), side='pearl', bev=.03); rect_mould(g, x0 + .2, x1 - .2, z0 + .2, z1 - .2, y - .10, .03, .06, 'gold')
        tube(g, [(s * .16, y - .02, 1.5), (s * .16, y - .22, 1.55), (s * .16, y - .22, 3.0), (s * .16, y - .02, 3.05)], .045, 8, 'gold')
    bar(g, -.035, .035, y - .05, y, 0, 7.4, 'gold', skip='bk')
    for i in range(1, 8): a = math.pi * i / 8; tube(g, [(.9 * math.cos(a), y - .03, 5.0 + .9 * math.sin(a)), (3.0 * math.cos(a), y - .03, 5.0 + 2.5 * math.sin(a))], .04, 5, 'gold')
    lathe_h(g, .9, 5.0, y); w, hh = 5.0, .894; box(g, -w / 2 - .12, w / 2 + .12, -t - .55, -t - .30, 7.55, 7.79 + hh, 'gold', bev=.05, skip=''); rquad(g, (-w / 2, -t - .555, 7.67), (w / 2, -t - .555, 7.67), (w / 2, -t - .555, 7.67 + hh), (-w / 2, -t - .555, 7.67 + hh), 'signs', 'way6', 'M_Sign', b=1)
    for s in (-1, 1): bar(g, s * 1.8 - .06, s * 1.8 + .06, -t - .32, -t, 8.0, 8.12, 'silver', skip='k')
    for s in (-1, 1): x = s * 4.95; w, hh = 1.55, 2.35; box(g, x - w / 2 - .1, x + w / 2 + .1, -t - .09, -t, 1.7, 1.9 + hh, 'gold', bev=.03, skip='k'); rquad(g, (x - w / 2, -t - .095, 1.8), (x + w / 2, -t - .095, 1.8), (x + w / 2, -t - .095, 1.8 + hh), (x - w / 2, -t - .095, 1.8 + hh), 'signs', 'p5' if s < 0 else 'p1', 'M_Sign', b=2 + s)
    return g


def lathe_h(g, r, z, y):
    """门楣上的半圆花心。"""
    p = [(r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, math.pi, 13)]; plate(g, p, y - .12, y, uv_trim('lilac', z, z + r), side='gold', bev=.03)


@part
def floor_plate(side='', sub=2):
    """一格地面：靠墙的边走一圈石边，中间是映着天空的地砖（UV 在摆放时按世界坐标重算）。side 是有墙的方向。"""
    g = Geo(); b = .52; a = A; xs = [-a, -a + b, a - b, a]; W, E, S, N = ('W' in side, 'E' in side, 'S' in side, 'N' in side); v0, v1 = TRIM['border']
    x0, x1, y0, y1 = (-a + b if W else -a), (a - b if E else a), (-a + b if S else -a), (a - b if N else a)
    gx, gy = np.linspace(x0, x1, sub + 1), np.linspace(y0, y1, sub + 1)
    for i in range(sub):
        for j in range(sub): quad(g, (gx[i], gy[j], 0), (gx[i + 1], gy[j], 0), (gx[i + 1], gy[j + 1], 0), (gx[i], gy[j + 1], 0), mat='M_Floor', uv=[(0, 0)] * 4)
    def st(xa, xb, ya, yb, horiz, flip):
        n = sub if (xb - xa if horiz else yb - ya) > 1 else 1
        for i in range(n):
            if horiz: X0, X1 = xa + (xb - xa) * i / n, xa + (xb - xa) * (i + 1) / n; q = [(X0, ya, 0), (X1, ya, 0), (X1, yb, 0), (X0, yb, 0)]; uv = [((X0 + a) / U, v1 if flip else v0), ((X1 + a) / U, v1 if flip else v0), ((X1 + a) / U, v0 if flip else v1), ((X0 + a) / U, v0 if flip else v1)]
            else: Y0, Y1 = ya + (yb - ya) * i / n, ya + (yb - ya) * (i + 1) / n; q = [(xa, Y0, 0), (xb, Y0, 0), (xb, Y1, 0), (xa, Y1, 0)]; uv = [((Y0 + a) / U, v1 if flip else v0), ((Y0 + a) / U, v0 if flip else v1), ((Y1 + a) / U, v0 if flip else v1), ((Y1 + a) / U, v1 if flip else v0)]
            quad(g, *q, uv=uv)
    if S: st(-a, a, -a, -a + b, True, True)
    if N: st(-a, a, a - b, a, True, False)
    if W: st(-a, -a + b, y0, y1, False, True)
    if E: st(a - b, a, y0, y1, False, False)
    return g


@part
def soffit(w=P, d=P, z=-.45):
    """悬空楼板的底面。"""
    g = Geo(); v0, v1 = TRIM['soffit']
    for i in range(4): y0 = -d / 2 + d * i / 4; y1 = y0 + d / 4; quad(g, (w / 2, y0, z), (-w / 2, y0, z), (-w / 2, y1, z), (w / 2, y1, z), uv=[(0, v0), (w / U, v0), (w / U, v1), (0, v1)])
    return g


@part
def slab_edge(L=P, d=.45):
    """悬空楼板的薄边。正面 -y 朝外，上皮 z=0。"""
    g = Geo(); extrude(g, [(.10, -d), (0, -d + .06), (0, -.24), (-.09, -.19), (-.09, -.05), (-.04, 0), (0, 0)], -L / 2, L / 2, ['pearl', 'dentil', 'pearl', 'white', 'gold', 'white']); return g


@part
def storey_plain(t=.30):
    """一层没有窗的墙：三块线脚面板。"""
    g = Geo(); face(g, [(-A, 0), (A, 0), (A, H - .20), (-A, H - .20)], -t, uv_trim('white', -.6, H)); course(g, -A, A, t, H - .20, .20, .10, 'white')
    for x0, x1, st in ((-2.72, -1.02, 'mist'), (-.80, .80, 'pearl'), (1.02, 2.72, 'mist')): face(g, rrect(x0 + .16, x1 - .16, .72, H - .74, .10, 2), -t - .008, uv_trim(st, -.6, H)); rect_mould(g, x0, x1, .55, H - .56, -t, .04, .08, 'white')
    return g


@part
def gate_jambs(h=7.2):
    """嵌在门洞里的闸门导轨：两根细金柱，门扇在中间升降。"""
    g = Geo()
    for s in (-1, 1): x0, x1 = sorted((s * 2.60, s * 2.72)); box(g, x0, x1, -.24, .24, 0, 4.95, 'white', bev=.02, skip='b'); box(g, *sorted((s * 2.56, s * 2.74)), -.28, .28, 4.95, 5.10, 'gold', bev=.02, skip=''); box(g, *sorted((s * 2.56, s * 2.74)), -.28, .28, 0, .30, 'marble', bev=.02, skip='b'); lamp_ball(g, s * 2.60, 0, 5.30, .16, 8, 5)
    return g


@part
def jamb_strip():
    """橱窗之间的窄墙，两面都做。"""
    g = Geo(); box(g, -.13, .13, -.33, .33, 0, 4.86, 'white', bev=.02, skip='b'); box(g, -.16, .16, -.38, .38, 4.86, 5.0, 'gold', bev=.02, skip=''); return g


@part
def mirror_back():
    """第六扇窗的背面：从花园看过去是一块素净的门板。正面 -y。"""
    g = Geo(); box(g, -2.6, 2.6, -.30, -.04, 0, 4.72, 'white', bev=.03, skip='bk')
    for s in (-1, 1): x0, x1 = sorted((s * .18, s * 2.36)); face(g, rrect(x0 + .2, x1 - .2, .62, 4.10, .10, 2), -.308, uv_trim('mist', 0, 4.7)); rect_mould(g, x0, x1, .42, 4.30, -.30, .04, .08, 'lilac')
    bar(g, -.05, .05, -.33, -.30, .1, 4.62, 'gold', skip='k'); return g


@part
def drop_wall(d=3.8):
    """桥身和楼板往云里垂下去的裙墙：檐口、腰线、长条面板。上皮 z=0，正面 -y。"""
    g = Geo(); extrude(g, [(0, -d), (0, -.62), (-.07, -.56), (-.07, -.38), (-.03, -.34), (-.03, -.24), (-.14, -.18), (-.14, -.05), (-.09, 0), (0, 0)], -A, A, ['white', 'pearl', 'dentil', 'pearl', 'pearl', 'pearl', 'white', 'gold', 'white'])
    for i in range(3): x = -A + P * (i + .5) / 3; face(g, rrect(x - .82, x + .82, -d + .2, -.95, .20, 3), -.010, uv_trim('mist', -d, 0)); 
    for i in range(4): x = -A + P * i / 3; box(g, max(-A, x - .14), min(A, x + .14), -.07, 0, -d, -.56, 'white', bev=.02, skip='kb')
    return g


@part
def deep_wall(h=H):
    """云底下那一截墙，只露一点点，没有窗。"""
    g = Geo(); quad(g, (-A, -.30, 0), (A, -.30, 0), (A, -.30, h), (-A, -.30, h), 'white'); return g
