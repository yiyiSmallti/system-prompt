# -*- coding: utf-8 -*-
"""五家店共用的东西：门窗墙、窗外背景、植物、杯碟瓶罐、书、画框、吊灯、灯串、热气。"""
import math
import random

import kit
from kit import (G, Room, Tile, archpoly, arcpts, ball, bar, box, card, cyl, disc, floor, frame, lathe, lerp, loft, prism, rrect, sheet, slab, smooth_path, soft, tube, wall)
from paint import Atlas, al, cool, hx, mat, mix, rgb, tone

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau

# ------------------------------------------------------------------ 共用贴图和材质

LEAF = Atlas('leaf.png', 'M_Leaf', 1024, 512, alpha=True, ss=3)


def _monstera(c, base, dark, vein):
    w, h = c.w, c.h
    pts = []
    for i in range(61):
        a = tau * i / 60
        r = 1 - .18 * cos(a) - .06 * cos(2 * a)
        x = w / 2 + sin(a) * r * w * .43
        y = h * .50 + cos(a) * r * h * .42
        pts.append((x, y))
    c.poly(pts, base)
    c.poly([(w / 2, h * .04)] + [p for p in pts if p[0] > w / 2] + [(w / 2, h * .96)], tone(base, -.03))
    for k in (-1, 1):
        for t, l in ((.26, .40), (.42, .46), (.58, .44), (.73, .34)):
            x0, y0 = w / 2, h * (t + .06)
            x1, y1 = w / 2 + k * w * l, h * (t - .08)
            c.line([(x0, y0), (x1, y1)], vein, 2.2)
        for t in (.34, .50, .66, .80):
            x0, y0 = w / 2 + k * w * .16, h * (t + .035)
            c.poly([(x0, y0), (w / 2 + k * w * .56, h * (t - .10)), (w / 2 + k * w * .56, h * (t - .035))], (0, 0, 0, 0))
        for t in (.38, .54, .70):
            c.ell(w / 2 + k * w * .10, h * t, 3.2, 6, (0, 0, 0, 0))
    c.line([(w / 2, h * .03), (w / 2, h * .97)], vein, 3.4)


def _plain_leaf(c, base, vein, wide=.44, side=True):
    w, h = c.w, c.h
    P = []
    for s in (1, -1):
        q = [(w / 2 + s * wide * w * sin(pi * (t / 16) ** .82), h * (.985 - .97 * t / 16)) for t in range(17)]
        P += q if s > 0 else q[::-1]
    c.poly(P, base)
    c.poly([p for p in P if p[0] >= w / 2 - .01], tone(base, -.035))
    c.line([(w / 2, h * .98), (w / 2, h * .04)], vein, w * .035)
    if side:
        for t in range(2, 9):
            y = h * (1 - t / 10)
            for s in (-1, 1):
                c.line([(w / 2, y), (w / 2 + s * w * .33 * sin(pi * t / 10.5), y - h * .07)], vein, max(1, w * .014))


def _wheat_card(c):
    w, h = c.w, c.h
    for i, (x, a, l) in enumerate(((.5, -90, .96), (.40, -97, .9), (.61, -83, .92), (.30, -104, .82), (.71, -76, .84), (.46, -93, .78), (.55, -86, .72))):
        c.wheat(w * .5 + (x - .5) * w * .22, h * .99, h * l, a, ('#E9BE62', '#F2CD78', '#DDAE52')[i % 3], '#C99A48')


def _sprig(c, base, vein):
    w, h = c.w, c.h
    c.line([(w / 2, h), (w / 2, h * .08)], vein, 3)
    for i in range(7):
        y = h * (.92 - i * .125)
        for s in (-1, 1):
            c.leaf(w / 2, y, w * .46, h * .085, -90 + s * 58, base if (i + s) % 2 else tone(base, .05), vein)
    c.leaf(w / 2, h * .12, h * .11, w * .2, -90, tone(base, .06), vein)


def _net(c, col):
    w, h = c.w, c.h
    n = 8
    for i in range(-n, 2 * n):
        c.line([(i * w / n, 0), (i * w / n + h, h)], col, 3.2)
        c.line([(i * w / n, h), (i * w / n + h, 0)], col, 3.2)


L_MONS = LEAF.cell('mons', 236, 236, lambda c: _monstera(c, '#4C9A63', '#2F7350', '#9CD08D'))
L_LONG = LEAF.cell('long', 104, 236, lambda c: _plain_leaf(c, '#5FA968', '#A9D694'))
L_FICUS = LEAF.cell('ficus', 128, 180, lambda c: _plain_leaf(c, '#3F8A5C', '#8CC58A', .47))
L_OLIVE = LEAF.cell('olive', 128, 236, lambda c: _sprig(c, '#8DAE86', '#6E8E6C'))
L_POTH = LEAF.cell('poth', 96, 116, lambda c: _plain_leaf(c, '#7DBE66', '#D8EDA8', .48, False))
L_WHEAT = LEAF.cell('wheat', 170, 236, _wheat_card)
L_NET = LEAF.cell('net', 128, 128, lambda c: _net(c, '#F4F2FA'))
L_FLOWER = LEAF.cell('flower', 96, 96, lambda c: [c.ell(48 + 25 * cos(tau * i / 5 - pi / 2), 48 + 25 * sin(tau * i / 5 - pi / 2), 20, 20, ('#F6BFCB', '#F9CDD6')[i % 2]) for i in range(5)] + [c.ell(48, 48, 12, 12, '#F3D27A')])


def shared_mats():
    mat('M_Leaf', 'cutout', '#FFFFFF', '#AFB6DC', tex='leaf.png')
    mat('M_Sky', 'opaque', '#FFFFFF', '#FFFFFF', tex='sky.png')
    mat('M_Glass', 'glass', '#E2F5F6', '#CFE4F0', alpha=.11)
    mat('M_Steam', 'glass', '#FFFFFF', '#F1ECFA', tex='steam.png', alpha=.55)


SKY = Tile('M_Sky', 1, 1, jit=False)


class _Full:
    """整张贴图铺一遍（背景板、热气）。"""

    def __init__(s, m, u0=0.0, u1=1.0):
        s.mat, s.root, s.u0, s.u1 = m, None, u0, u1

    def uv(s, g, i, W, zr):
        return [(lerp(s.u0, s.u1, a), lerp(.008, .992, b)) for a, b, _, _ in g.c[i]]  # 上下各收一点，免得平铺采样到对边


class Kit:
    """一间房的工具箱：房间、建造器、图集、常用画法。"""

    def __init__(s, rid, title, name, seed, aw=2048, ah=2048, gw=512, gh=512):
        s.r = Room(rid, name, seed)
        s.b = s.r.b
        s.T = title
        s.rng = s.r.rng
        s.A = Atlas(f'{rid}_atlas.png', f'M_{title}_Props', aw, ah)
        s.S = Atlas(f'{rid}_glow.png', f'M_{title}_Sign', gw, gh)

    def sw(s, c, **k):
        return s.A.sw(c, **k)

    def cell(s, key, w, h, fn, **k):
        return s.A.cell(key, w, h, fn, **k)

    def glow(s, key, w, h, fn, **k):
        return s.S.cell(key, w, h, fn, **k)

    def light(s, c, k=.05):
        """发光色块（灯泡、灯管）。"""
        return s.S.sw(c, k=k)


# ------------------------------------------------------------------ 房子

def shell(K, x0, x1, D, H, openings, inner, outer, floor_g=None, T=.2, back=None, left=None, right=None, step=.45, floor_paint=None, fstep=.3, col=True):
    """四面墙加地面。openings 是正墙（y=0）上的洞 [(x0,x1,z0,z1)]。inner(段名) 返回 [(z0,z1,画法)]。"""
    b, r = K.b, K.r
    y0 = T / 2

    def run(name, p0, p1, holes):
        for z0, z1, p in inner(name):
            hs = [(a, c, max(z0, d), min(z1, e)) for a, c, d, e in holes if d < z1 and e > z0]
            b.put(wall(p0, p1, z0, z1, hs, step), p, zr=(0, H))
    run('left', (x0, y0), (x0, D), left or [])
    run('back', (x0, D), (x1, D), back or [])
    run('right', (x1, D), (x1, y0), right or [])
    run('front', (x1, y0), (x0, y0), [(x1 - q[1], x1 - q[0], q[2], q[3]) for q in openings])
    # 外立面
    b.put(wall((x0 - .4, -y0), (x1 + .4, -y0), 0, H + .25, [(q[0] - x0 + .4, q[1] - x0 + .4, q[2], q[3]) for q in openings], 1.2), outer)
    # 洞口四壁
    for a, c, d, e in openings:
        b.put(wall((a, -y0), (a, y0), d, e, (), 3), outer)
        b.put(wall((c, y0), (c, -y0), d, e, (), 3), outer)
        b.put(floor(a, c, -y0, y0, e, 3, up=False), outer)
        if d > .01:
            b.put(floor(a, c, -y0, y0, d, 3), outer)
    if floor_paint is not None:
        b.put(floor(x0, x1, y0, D, 0, fstep), floor_paint)
    if col:
        W = x1 - x0
        cx = (x0 + x1) / 2
        t = .5
        r.col(W + 2 * t, D + 5, .4, cx, D / 2 - 1.5, -.4)
        r.col(t, D + .2, H, x0 - t / 2, D / 2, 0)
        r.col(t, D + .2, H, x1 + t / 2, D / 2, 0)
        r.col(W + 2 * t, t, H, cx, D + t / 2, 0)
        r.col(W + 2 * t, D + 1, .3, cx, D / 2, H)
        # 正墙：洞口之间补实，窗洞整个封住，只留门
        doors = sorted([q for q in openings if q[2] < .01])
        xs = [x0 - t]
        for q in doors:
            xs += [q[0], q[1]]
        xs.append(x1 + t)
        for i in range(0, len(xs), 2):
            r.col(xs[i + 1] - xs[i], T, H, (xs[i] + xs[i + 1]) / 2, 0, 0)
        for q in doors:
            r.col(q[1] - q[0], T, H - q[3], (q[0] + q[1]) / 2, 0, q[3])


def outside(K, x0, x1, H, pave, tint=None, depth=4.6, porch=None, u=(0, 1)):
    """窗外：门廊地面、街面和弧形渐变背景板。门廊三面用看不见的墙封住。"""
    b, r = K.b, K.r
    a, c = x0 - 2.2, x1 + 2.2
    w = (c - a) / 2
    px0, px1 = porch or (-1.6, 1.6)

    def dome(p, q):
        an = pi * p
        t = min(1, q / .74)
        k = 1 if q < .74 else cos((q - .74) / .26 * pi / 2)
        z = 5.0 * t if q < .74 else 3.7 + 1.6 * sin((q - .74) / .26 * pi / 2) + 1.3
        z = q * 5.4 if q < .74 else 4.0 + (H - 3.0) * sin((q - .74) / .26 * pi / 2)
        return (-w * cos(an), depth * max(.001, sin(an)) ** .8 * max(k, .02), z)
    with b.loose():
        with b.at((a + c) / 2, -.1, 0, face=0, name='窗外'):
            b.put(sheet(dome, 16, 7), _Full(tint or 'M_Sky', *u))
        g = G()
        n = 20
        P = [(-w * cos(pi * i / n), depth * sin(pi * i / n) ** .8 if 0 < i < n else 0) for i in range(n + 1)]
        with b.at((a + c) / 2, -.1, 0, face=0):
            for i in range(n):
                q = [(P[i][0], 1.45), (P[i][0], max(1.45, P[i][1])), (P[i + 1][0], max(1.45, P[i + 1][1])), (P[i + 1][0], 1.45)]
                g.face([g.p(x, y, -.02) for x, y in q][::-1], [(x / w / 2 + .5, y / depth, x, y) for x, y in q][::-1], 't', 'xy')
            b.put(g, K.sw('#DCD6DC').flat(.7))
    n = max(1, round((c - a) / 1.45 * pave.h / pave.w))
    for i in range(n):
        b.put(floor(lerp(a, c, i / n), lerp(a, c, (i + 1) / n), -1.55, -.1, 0, 9), pave)
    r.col(.2, 1.5, H, px0 - .1, -.85, 0)
    r.col(.2, 1.5, H, px1 + .1, -.85, 0)
    r.col(px1 - px0 + .4, .2, H, (px0 + px1) / 2, -1.6, 0)


def casing(K, x0, x1, z0, z1, paint, w=.09, d=.03, y=.1, sill=True, face=0, sillp=None, legs=False):
    """室内一侧的窗套门套：贴脸加窗台板。"""
    b = K.b
    cx, W, H = (x0 + x1) / 2, x1 - x0, z1 - z0
    with b.at(cx, y, z0, face=face):
        for s in (-1, 1):
            b.put(box(w, d, H + w, .008, 'k'), paint, s * (W / 2 + w / 2), -d / 2, 0)
        b.put(box(W, d, w, .008, 'klr'), paint, 0, -d / 2, H)
        b.put(box(W + 2 * w + .06, d + .02, .035, .01, 'k'), paint, 0, -(d + .02) / 2, H + w)
        if sill and z0 > .05:
            b.put(box(W + 2 * w + .04, .16, .04, .012, 'k'), sillp or paint, 0, -.08 + .02, -.04)
            b.put(box(W + 2 * w - .02, d, .07, .008, 'kt'), paint, 0, -d / 2, -.11)


def window(K, x0, x1, z0, z1, fp, gp, cols=2, rows=1, y=0.0, t=.055, d=.07, top=0.0):
    """窗框、窗棂、玻璃。top>0 时上面再分一排亮窗。"""
    b = K.b
    cx, W, H = (x0 + x1) / 2, x1 - x0, z1 - z0
    with b.at(cx, y, z0):
        for s in (-1, 1):
            b.put(box(t, d, H, .008), fp, s * (W / 2 - t / 2), 0, 0)
        for z in (0, H - t):
            b.put(box(W - 2 * t, d, t, .008, 'lr'), fp, 0, 0, z)
        zs = [t]
        Ht = H - 2 * t
        if top:
            b.put(box(W - 2 * t, d * .8, t * .8, .006, 'lr'), fp, 0, 0, H - t - top)
        for i in range(1, cols):
            b.put(box(t * .7, d * .75, Ht, .006, 'bt'), fp, -W / 2 + W * i / cols, 0, t)
        for j in range(1, rows):
            b.put(box(W - 2 * t, d * .6, t * .55, .005, 'lr'), fp, 0, 0, t + (Ht - top) * j / rows)
        b.put(box(W - 2 * t, .012, Ht, 0, 'lrbt'), gp, 0, 0, t)


def leafcard(b, cell, l, w, x=0, y=0, z=0, yaw=0, up=40, droop=.35, fold=.12, sway=.6, roll=0, nv=3):
    """一片叶子：从原点往外长，中间下折，叶尖下垂。"""
    def f(u, v):
        s = (u - .5) * w
        d = v * l
        zz = -droop * l * v * v + abs(u - .5) * 2 * fold * w
        return (s, -d, zz)
    g = sheet(f, 2, nv, two=True, crease=75)
    b.put(g, cell, x, y, z, rx=-up, ry=0, rz=yaw, sway=lambda a, q, c: min(1, abs(q) / l) * sway)


def pot(K, r, h, col, x=0, y=0, z=0, style='taper', soil=True, band=None):
    b = K.b
    p = K.sw(col)
    if style == 'taper':
        pr = [(r * .72, 0), (r * .94, h * .82), (r, h * .84), (r, h), (r * .88, h), (r * .86, h * .86)]
    elif style == 'round':
        pr = [(r * .55, 0), (r * .86, h * .2), (r, h * .5), (r * .9, h * .85), (r * .82, h), (r * .74, h), (r * .74, h * .88)]
    else:
        pr = [(r, 0), (r, h), (r * .9, h), (r * .88, h * .88)]
    b.put(lathe(pr, 14, crease=38), p, x, y, z)
    if band:
        b.put(lathe([(r * .86, h * .34), (r * .905, h * .58)], 14), K.sw(band), x, y, z, k=(1.012, 1.012, 1))
    if soil:
        b.put(disc(r * .87, 12, h * .87), K.sw('#6B4A3E').flat(.6), x, y, z)


def plant(K, kind, x, y, z=0, s=1.0, col='#F4EFE6', seed=1, potr=.17, poth=.32, style='taper', band=None, stand=None):
    """落地绿植：mons 龟背竹、ficus 琴叶榕、olive 橄榄、long 长叶。"""
    b = K.b
    rg = random.Random(seed)
    with b.at(x, y, z, k=s, name='绿植'):
        z0 = 0
        if stand:
            for i in range(4):
                a = tau * (i + .5) / 4
                b.put(bar((cos(a) * potr * .8, sin(a) * potr * .8, .22), (cos(a) * potr * 1.02, sin(a) * potr * 1.02, 0), .014, 6), stand)
            b.put(lathe([(potr * .82, .16), (potr * .86, .16), (potr * .86, .19), (potr * .82, .19)], 12), stand)
            z0 = .17
        pot(K, potr, poth, col, 0, 0, z0, style, band=band)
        zz = z0 + poth * .86
        stem = K.sw('#7C9A5C')
        if kind == 'mons':
            for i in range(11):
                a, L = i * 137.5 + rg.uniform(-15, 15), rg.uniform(.35, .85)
                ra = math.radians(a)
                rr = .10 + .22 * (i / 11)
                top = (sin(ra) * rr, -cos(ra) * rr, zz + L)
                b.put(tube(smooth_path([(sin(ra) * .03, -cos(ra) * .03, zz - .03), (sin(ra) * rr * .45, -cos(ra) * rr * .45, zz + L * .6), top], 3), [.009] * 7, 5, False), stem, sway=lambda p, q, r, L=L: max(0, r - zz) / L * .5)
                l = rg.uniform(.26, .36)
                leafcard(b, L_MONS, l, l * .98, *top, yaw=a, up=rg.uniform(-5, 40), droop=.45, fold=.18, sway=.9)
        elif kind == 'ficus':
            H = 1.05
            tr = K.sw('#8A6A50')
            path = smooth_path([(0, 0, zz - .04), (.02, .01, zz + .35), (-.02, -.01, zz + .7), (.01, 0, zz + H)], 3)
            b.put(tube(path, [lerp(.022, .010, i / (len(path) - 1)) for i in range(len(path))], 6, True), tr)
            for i in range(17):
                t = .22 + .78 * i / 16
                a = i * 137.5
                l = lerp(.30, .22, t) * rg.uniform(.9, 1.1)
                k = min(len(path) - 1, int(t * (len(path) - 1)))
                p = path[k]
                leafcard(b, L_FICUS, l, l * .72, p[0], p[1], zz - .04 + t * (H + .02), yaw=a, up=lerp(12, 66, t), droop=.4, fold=.16, sway=.7)
        elif kind == 'olive':
            tr = K.sw('#9A8468')
            H = 1.0
            b.put(tube([(0, 0, zz - .04), (.015, 0, zz + .4), (0, .01, zz + H * .75)], [.02, .016, .010], 6, True), tr)
            for i in range(15):
                t = .34 + .66 * i / 14
                a = i * 137.5 + rg.uniform(-12, 12)
                l = rg.uniform(.34, .46) * (1.1 - .3 * t)
                leafcard(b, L_OLIVE, l, l * .52, 0, 0, zz + t * H * .74, yaw=a, up=lerp(18, 62, t), droop=.25, fold=.05, sway=.8, nv=2)
        else:
            for i in range(13):
                a = i * 137.5
                l = rg.uniform(.45, .75)
                ra = math.radians(a)
                leafcard(b, L_LONG, l, l * .26, sin(ra) * .02, -cos(ra) * .02, zz - .02, yaw=a, up=rg.uniform(42, 78), droop=.55, fold=.22, sway=.8, nv=4)


def pothos(K, x, y, z, n=5, L=.6, seed=3, potc='#F4EFE6', r=.09, face=180, spread=150, hangpot=False):
    """垂下来的绿萝。"""
    b = K.b
    rg = random.Random(seed)
    with b.at(x, y, z, face=face, name='绿萝'):
        pot(K, r, r * 1.5, potc, style='round')
        z0 = r * 1.35
        for i in range(n):
            a = math.radians(lerp(-spread / 2, spread / 2, i / max(1, n - 1)) + rg.uniform(-8, 8))
            l = L * rg.uniform(.55, 1.1)
            dx, dy = sin(a), -cos(a)
            pts = smooth_path([(dx * r * .4, dy * r * .4, z0), (dx * r * 1.15, dy * r * 1.15, z0 + .03), (dx * r * 1.45, dy * r * 1.45, z0 - l * .45), (dx * r * 1.5 + rg.uniform(-.04, .04), dy * r * 1.4, z0 - l)], 3)
            b.put(tube(pts, .0045, 4, False), K.sw('#7C9A5C'), sway=lambda p, q, s, l=l: max(0, z0 - s) / l)
            m = max(3, int(l / .085))
            for k in range(m):
                p = pts[min(len(pts) - 1, 2 + int(k / m * (len(pts) - 2)))]
                leafcard(b, L_POTH, .085, .07, *p, yaw=math.degrees(a) + rg.choice([-60, 55, -20, 25]), up=rg.uniform(-35, 5), droop=.3, fold=.12, sway=.8, nv=1)
        for k in range(5):
            a = k * 72 + 10
            leafcard(b, L_POTH, .09, .075, 0, 0, z0, yaw=a, up=42, droop=.3, fold=.12, sway=.3, nv=1)


# ------------------------------------------------------------------ 小件

def cup(K, x, y, z, col, r=.042, h=.066, saucer=None, drink=None, hang=0, seg=10, handle=True, lite=False):
    b = K.b
    p = K.sw(col)
    if lite:
        with b.at(x, y, z, face=180 + hang, name='杯子'):
            b.put(lathe([(r * .6, 0), (r * .94, h * .5), (r, h)], 7, crease=60), p)
            b.put(disc(r * .97, 7, h * .93), K.sw(tone(col, -.16)).flat(.5))
            if handle:
                b.put(tube([(r * .85, 0, h * .8), (r * 1.5, 0, h * .66), (r * .75, 0, h * .28)], r * .13, 4, False), p)
        return
    with b.at(x, y, z, face=180 + hang, name='杯子'):
        dz = 0
        if saucer:
            b.put(lathe([(r * .7, 0), (r * 1.62, .013), (r * 1.5, .014), (0, .006)], seg, crease=60), K.sw(saucer))
            dz = .006
        pr = [(r * .58, 0), (r * .92, h * .5), (r, h), (r * .9, h), (r * .84, h * .72)]
        if not drink:
            pr += [(r * .5, h * .2), (0, h * .2)]
        b.put(lathe(pr, seg, crease=48), p, z=dz)
        if drink:
            b.put(disc(r * .86, seg, h * .74), drink, z=dz)
        if handle:
            hp = [(r * .9, 0, h * .8), (r * 1.45, 0, h * .78), (r * 1.55, 0, h * .45), (r * .8, 0, h * .28)]
            b.put(tube(smooth_path(hp, 2), r * .12, 5, False), p, z=dz)


def wrap(r, z0, z1, seg, span=70, out=.0012):
    """贴在瓶罐上的标签：折线对着瓶身的棱，不会被棱角戳穿。"""
    seg = kit._sg(seg, r)
    st = 360 / seg
    A = [-span] + [st * i - 180 for i in range(seg + 1) if -span + 4 < st * i - 180 < span - 4] + [span]
    g = G(70)
    g.dim = (r * 2, r * 2, z1 - z0)
    R = [r * cos(math.radians(st / 2)) / cos(math.radians((a + 180) % st - st / 2)) + out for a in A]
    P = [(sin(math.radians(a)) * q, -cos(math.radians(a)) * q) for a, q in zip(A, R)]
    for i in range(len(A) - 1):
        u, v = (A[i] + span) / span / 2, (A[i + 1] + span) / span / 2
        q = [(P[i], z0, u, 0), (P[i + 1], z0, v, 0), (P[i + 1], z1, v, 1), (P[i], z1, u, 1)]
        g.face([g.p(p[0], p[1], z) for p, z, _, _ in q], [(a, c, a * 2 * r, c * (z1 - z0)) for _, _, a, c in q], 'side', 'cl')
    return g


def bottle(K, x, y, z, col, h=.28, r=.036, cap='#D8AE5E', label=None, glass=None, seg=10, shape='wine'):
    b = K.b
    if shape == 'wine':
        pr = [(r * .8, 0), (r, .012), (r, h * .58), (r * .75, h * .68), (r * .36, h * .78), (r * .34, h * .94)]
    elif shape == 'jug':
        pr = [(r * .85, 0), (r, .02), (r, h * .7), (r * .6, h * .86), (r * .5, h * .94)]
    else:
        pr = [(r * .9, 0), (r, .01), (r, h * .72), (r * .55, h * .82), (r * .5, h * .93)]
    with b.at(x, y, z, name='瓶子'):
        b.put(lathe(pr, seg, crease=55), K.sw(col))
        k = pr[-1][0] * 1.18
        b.put(cyl(k, h * .07, 8, .003), K.sw(cap), z=h * .93)
        if label:
            b.put(wrap(r, h * .16, h * .5, seg, 75), label)


def jar(K, x, y, z, body, h=.17, r=.055, lid='#B98552', label=None, fill=None, seg=12, knob=True):
    """玻璃罐或搪瓷罐。"""
    b = K.b
    with b.at(x, y, z, name='罐子'):
        b.put(lathe([(r * .92, 0), (r, .012), (r, h * .84), (r * .9, h * .9)] if seg > 9 else [(r, 0), (r, h * .84), (r * .9, h * .9)], seg, crease=50), body)
        b.put(cyl(r * .94, h * .12, seg, .006 if seg > 9 else 0), K.sw(lid), z=h * .89)
        if knob:
            b.put(ball(.012, seg=6, rows=4), K.sw(lid), z=h * 1.01 + .008)
        if label:
            b.put(wrap(r, h * .2, h * .66, seg, 70), label)


def books(K, x, y, z, length, cols, seed=1, h=(.17, .25), d=.15, face=180, lean=True, cell=None):
    """一排书，沿局部 +x，从左往右；书脊朝正面。"""
    b = K.b
    rg = random.Random(seed)
    with b.at(x, y, z, face=face, name='书'):
        cx = 0
        while cx < length - .015:
            t = rg.uniform(.016, .042)
            if cx + t > length:
                break
            hh = rg.uniform(*h)
            c = rg.choice(cols)
            dd = d * rg.uniform(.82, 1)
            an = 0
            if lean and rg.random() < .08 and cx > .1:
                an = -7
            b.put(box(t - .002, dd, hh, 0, 'kb'), {'t': K.sw('#F3EAD8'), 'b': K.sw('#F3EAD8'), '*': K.sw(c)}, cx + t / 2, -dd / 2, 0, ry=an)
            if rg.random() < .6:
                b.put(box(t - .001, .001, .012, 0, 'kbtlr'), K.sw('#F1D9A0'), cx + t / 2, -dd - .0012, hh * .78)
            cx += t + (.02 if an else 0)


def bookstack(K, x, y, z, cols, n=3, seed=1, w=.16, d=.22):
    b = K.b
    rg = random.Random(seed)
    zz = z
    for i in range(n):
        t = rg.uniform(.02, .035)
        with b.at(x, y, zz, face=180 + rg.uniform(-14, 14), name='书堆'):
            b.put(box(w, d, t, .003, 'b'), {'r': K.sw('#F3EAD8'), 'f': K.sw('#F3EAD8'), 'k': K.sw('#F3EAD8'), '*': K.sw(rg.choice(cols))})
        zz += t
    return zz


def pic(K, cell, w, h, fcol, x=0, z=0, y=0.0, f=.028, d=.028, matte=None, bev=.006):
    """墙上的画框，局部坐标里背面贴 y=0。z 是画框下沿。"""
    b = K.b
    p = K.sw(fcol) if isinstance(fcol, str) else fcol
    o = [(-w / 2 - f, 0), (w / 2 + f, 0), (w / 2 + f, h + 2 * f), (-w / 2 - f, h + 2 * f)]
    i = [(-w / 2, f), (w / 2, f), (w / 2, h + f), (-w / 2, h + f)]
    with b.at(x, y, z, name='画框'):
        b.put(frame(o, i, d, bev), p, 0, -d, 0)
        b.put(card(w, h), cell, 0, -.010, f)


def board(K, cell, w, h, x=0, y=0, z=0, t=.018, edge='#F3EAD8', bev=.004, **kw):
    """一块有厚度的牌子，正面贴图。"""
    K.b.put(box(w, t, h, bev, 'k'), {'f': cell, '*': K.sw(edge) if isinstance(edge, str) else edge}, x, y - t / 2, z, **kw)


def pendant(K, x, y, z, H, shade, inner, bulb, r=.17, h=.16, style='dome', cord='#2B2A33', cap=None, seg=16):
    """吊灯：天花座、线、灯罩（内外两层）、灯泡。z 是灯罩下沿。"""
    b = K.b
    cp = K.sw(cord)
    with b.at(x, y, 0, name='吊灯'):
        b.put(cyl(.05, .03, 10, 0, top=False, bottom=True), cap or cp, z=H - .03)
        b.put(tube([(0, 0, H - .03), (0, 0, z + h)], .006, 5, False), cp)
        if style == 'dome':
            pr = [(r, 0), (r * .97, h * .22), (r * .80, h * .55), (r * .42, h * .84), (r * .2, h * .92), (r * .2, h * 1.12), (.012, h * 1.2)]
        elif style == 'cone':
            pr = [(r, 0), (r * .985, h * .08), (r * .3, h * .82), (r * .24, h * .86), (r * .24, h * 1.06), (.012, h * 1.14)]
        elif style == 'globe':
            pr = None
        else:
            pr = [(r * .92, 0), (r, h * .1), (r, h * .7), (r * .5, h * .95), (.02, h)]
        if pr:
            b.put(lathe(pr, seg, crease=46), shade, z=z)
            q = [(0, pr[3][1] + .004)] + [(a * .955, c + .004) for a, c in pr[:4]][::-1]
            b.put(lathe(q, seg, crease=60), inner, z=z)
            b.put(lathe([(r * .955, .004), (r, 0)], seg), shade, z=z)
            b.put(ball(.036, seg=10, rows=6), bulb, z=z + h * .34)
            b.put(cyl(.018, h * .62, 8, 0, top=False), cp, z=z + h * .5)
        else:
            b.put(ball(r, seg=seg, rows=9), bulb, z=z + r)
            b.put(cyl(r * .3, .04, 10, .006), shade, z=z + 2 * r - .012)
            b.put(cyl(.014, h, 6, 0), shade, z=z + 2 * r)


def spot(K, x, y, H, body, lens, yaw=180, tilt=35):
    """轨道射灯。"""
    b = K.b
    with b.at(x, y, H, face=yaw, name='射灯'):
        b.put(box(.047, .11, .036, .004, 't'), body, 0, 0, -.036)  # 接头包住轨道
        b.put(tube([(0, 0, -.03), (0, 0, -.085)], .007, 5, False), body)
        m = lathe([(0, -.022), (.031, -.020), (.036, .105), (.031, .105), (.029, .090)], 10, crease=45)
        b.put(m, body, 0, 0, -.085, rx=90 + tilt)
        b.put(disc(.030, 10, .092), lens, 0, 0, -.085, rx=90 + tilt)


def track(K, x0, x1, y, H, body, along='x'):
    b = K.b
    L = x1 - x0
    if along == 'x':
        b.put(box(L, .035, .025, .003, 't'), body, (x0 + x1) / 2, y, H - .025)
    else:
        b.put(box(.035, L, .025, .003, 't'), body, y, (x0 + x1) / 2, H - .025)


def bulbs(K, p0, p1, n, sag, bulb, cord, r=.022):
    """一串灯泡。"""
    b = K.b
    pts = []
    for i in range(n * 2 + 1):
        t = i / (n * 2)
        pts.append((lerp(p0[0], p1[0], t), lerp(p0[1], p1[1], t), lerp(p0[2], p1[2], t) - sag * 4 * t * (1 - t)))
    b.put(tube(pts, .005, 4, False), cord)
    for i in range(n):
        p = pts[i * 2 + 1]
        b.put(cyl(.010, .03, 6, 0, top=False), cord, p[0], p[1], p[2] - .03)
        b.put(ball(r, rz=r * 1.25, seg=7, rows=5), bulb, p[0], p[1], p[2] - .03 - r * 1.1)


STEAM = _Full('M_Steam')


def steam(K, x, y, z, h=.45, w=.22, face=180, n=2):
    """热气：两三片弯曲的贴片。"""
    b = K.b
    with b.loose():
        for i in range(n):
            ph = i * 1.9
            with b.at(x + .03 * sin(ph), y + .03 * i, z, face=face + (i * 50 - 25 * (n - 1)), name='热气'):
                b.put(sheet(lambda u, v: ((u - .5) * w * (1 + .35 * v) + .06 * sin(v * 5 + ph) * v, .05 * sin(v * 4 + u * 2 + ph), v * h), 2, 5, two=True), STEAM, sway=lambda a, q, c: c / h)


def beam(K, x, y, z0, z1, r, m, n=3):
    """灯下的光锥：n 片交叉贴片，柔边在贴图里。"""
    b = K.b
    with b.loose():
        for i in range(n):
            b.put(card(2 * r, z1 - z0, two=True), _Full(m), x, y, z0, rz=180 * i / n + 12)


def mat_rug(K, cell, w, d, x, y, z=.0, h=.012, face=180, edge='#8A6A5A', bev=.005):
    b = K.b
    with b.at(x, y, z, face=face, name='地垫'):
        b.put(box(w, d, h, bev, 'b', n=(max(1, round(w / .3)), max(1, round(d / .3)), 1)), {'t': cell, '*': K.sw(edge)})


def rope(b, p0, p1, sag, r, paint, n=8, seg=6):
    pts = [(lerp(p0[0], p1[0], i / n), lerp(p0[1], p1[1], i / n), lerp(p0[2], p1[2], i / n) - sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]
    b.put(tube(pts, r, seg, False), paint)


def fluted(w, h, n, d=.018, seg=3):
    """竖条半圆饰面，正面朝 -Y。"""
    p = w / n
    P = []
    for i in range(n):
        for k in range(seg):
            a = pi * k / seg
            P.append((-w / 2 + i * p + p / 2 - cos(a) * p / 2, -sin(a) * d))
    P.append((w / 2, 0))
    g = G(75)
    g.dim = (w, d, h)
    for i in range(len(P) - 1):
        a, c = P[i], P[i + 1]
        u0, u1 = (a[0] + w / 2) / w, (c[0] + w / 2) / w
        g.face([g.p(a[0], a[1], 0), g.p(c[0], c[1], 0), g.p(c[0], c[1], h), g.p(a[0], a[1], h)], [(u0, 0, a[0], 0), (u1, 0, c[0], 0), (u1, 1, c[0], h), (u0, 1, a[0], h)], 'f', 'xz')
    return g


def curtain(K, w, h, paint, folds=7, amp=.035, x=0, y=0, z=0, rows=5, gather=.75, two=True, sway=.8, seg=6, hem=None, bottom=0.0):
    """布帘：上紧下松的褶。z 是下沿，正面朝 -Y。"""
    ph = K.rng.uniform(0, 6)

    def f(u, v):
        k = lerp(1.25, gather, v)
        a = u * folds * tau
        yy = amp * k * (sin(a) + .25 * sin(2 * a + ph + v * 2))
        xx = (u - .5) * w + .3 * amp * cos(a * 2) + .012 * sin(v * 5 + ph) * (1 - v)
        return (xx, yy, bottom * sin(u * 3 + ph) * (1 - v) + v * h)
    K.b.put(sheet(f, folds * seg, rows, two=two), paint, x, y, z, sway=lambda a, q, c: (1 - c / h) * sway)


def crate(K, w, d, h, paint, x=0, y=0, z=0, slats=3, t=.014, face=180, bottom=True):
    """木条箱。"""
    b = K.b
    with b.at(x, y, z, face=face, name='木箱'):
        if bottom:
            b.put(box(w - .01, d - .01, t, 0, 'b'), paint, 0, 0, .004)
        sh = h / slats
        for i in range(slats):
            z0 = i * sh + sh * .08
            for s in (-1, 1):
                b.put(box(w, t, sh * .84, .003), paint, 0, s * (d / 2 - t / 2), z0)
                b.put(box(t, d - 2 * t, sh * .84, .003, 'fk'), paint, s * (w / 2 - t / 2), 0, z0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.put(box(.022, .022, h, .003, 'b'), paint, sx * (w / 2 - t - .011), sy * (d / 2 - t - .011), 0)


def basket(K, rx, ry, h, cell, x=0, y=0, z=0, flare=1.18, rim=None, seg=12, face=180, inside=None):
    """藤编篮：外圈贴编织纹，里面一层，粗边。"""
    b = K.b
    with b.at(x, y, z, face=face, name='藤篮'):
        half = pi * (rx + ry) / 2 * (1 + flare) / 2

        def fit(c, n):
            return c.part(0, 0, 1, max(.12, min(1, h / (half * 2 / n) * c.w / c.h)))
        k = (rx, ry, 1)
        for a in (0, 180):
            b.put(lathe([(1, 0), (flare, h)], seg // 2, a - 90, a + 90), fit(cell, 2), k=k)
        q = inside or cell
        b.put(lathe([(flare * .95, h), (.96, .012)], seg), fit(q, 1) if not isinstance(q, kit.Sw) else q, k=k)
        b.put(disc(.96, seg, .012), q, k=k)
        P = [(sin(tau * i / seg) * rx * flare * .98, -cos(tau * i / seg) * ry * flare * .98, h) for i in range(seg)]
        b.put(tube(P, .009, 4, closed=True), rim or cell)


# ------------------------------------------------------------------ 线脚、墙裙、门

def _seg(p0, p1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    nx, ny = dy / L, -dx / L
    return L, (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, math.degrees(math.atan2(nx, ny))


def trim(b, p0, p1, z, d, h, paint, bev=.006, skip='k', n=None):
    """贴墙的通长线脚（踢脚、腰线、顶线）。p0→p1 右手边是室内。"""
    L, cx, cy, yaw = _seg(p0, p1)
    with b.at(cx, cy, z, face=yaw):
        b.put(box(L, d, h, bev, skip, n=(n or max(1, round(L / 2)), 1, 1)), paint, 0, -d / 2, 0)


def wainscot(b, p0, p1, z0, z1, paint, pitch=.62, gap=.12, d=.016, inner=None):
    """墙裙上的凸起芯板。"""
    L, cx, cy, yaw = _seg(p0, p1)
    n = max(1, round(L / pitch))
    p = L / n
    with b.at(cx, cy, z0, face=yaw):
        for i in range(n):
            x = -L / 2 + p * (i + .5)
            b.put(box(p - gap, d, z1 - z0, .012, 'k'), paint, x, -d / 2, 0)
            if inner:
                b.put(box(p - gap - .1, d * .7, z1 - z0 - .1, .008, 'k'), inner, x, -d - d * .35 + .001, .05)


def door_leaf(K, w, h, fp, gp, t=.045, stile=.085, bottom=.26, top=.1, mid=0, cols=1, hp=None, handle='bar', kick=None, panel=None, sidex=1):
    """一扇门：原点在合页一侧的底边，往 +x（sidex=-1 时往 -x）长。"""
    b = K.b
    s = sidex
    z0 = .012
    b.put(box(stile, t, h - z0, .006), fp, s * stile / 2, 0, z0)
    b.put(box(stile, t, h - z0, .006), fp, s * (w - stile / 2), 0, z0)
    iw = w - 2 * stile
    cx = s * w / 2
    b.put(box(iw, t * .92, bottom, .005, 'lr'), fp, cx, 0, z0)
    if panel:
        b.put(box(iw - .08, t * 1.25, bottom - .09, .012), panel, cx, 0, z0 + .045)
    b.put(box(iw, t * .92, top, .005, 'lr'), fp, cx, 0, h - top)
    gz0, gz1 = z0 + bottom, h - top
    if mid:
        b.put(box(iw, t * .92, .07, .005, 'lr'), fp, cx, 0, mid)
    for i in range(1, cols):
        b.put(box(.022, t * .8, gz1 - gz0, .004, 'bt'), fp, s * (stile + iw * i / cols), 0, gz0)
    b.put(box(iw, .010, gz1 - gz0, 0, 'lrbt'), gp, cx, 0, gz0)
    hp = hp or fp
    hx_ = s * (w - stile * .5 - .01)
    for k in (-1, 1):
        if handle == 'bar':
            y = k * (t / 2 + .045)
            b.put(tube([(hx_, y, .82), (hx_, y, 1.32)], .013, 8), hp)
            for z in (.88, 1.26):
                b.put(tube([(hx_, k * t / 2, z), (hx_, y, z)], .009, 6, False), hp)
        elif handle == 'lever':
            y = k * (t / 2 + .04)
            b.put(cyl(.024, .012, 10, .003), hp, hx_, k * (t / 2 + .006), 1.0, rx=90 if k < 0 else -90)
            b.put(tube([(hx_, k * t / 2, 1.0), (hx_, y, 1.0), (hx_ - s * .10, y, 1.0)], .010, 7), hp)
        if kick:
            b.put(box(w - .04, .003, .16, 0, 'kb' if k < 0 else 'fb'), kick, cx, k * (t / 2 + .0015), z0 + .012)


def door_jamb(K, x0, x1, h, fp, d=.16, t=.05, sill=None):
    """门框：两根立柱、门楣、门槛条。"""
    b = K.b
    for s, x in ((1, x0), (-1, x1)):
        b.put(box(t, d, h, .008, 'b'), fp, x + s * t / 2, 0, 0)
    b.put(box(x1 - x0 - 2 * t, d, t, .008, 'lr'), fp, (x0 + x1) / 2, 0, h - t)
    b.put(box(x1 - x0 - .002, .26, .010, .004, 'b'), sill or fp, (x0 + x1) / 2, 0, 0)


def swing_doors(K, half, h, fp, gp, sec=.9, deg=95, t=.05, **kw):
    """对开平开门，往门外开，门轴在两侧。"""
    b, r = K.b, K.r
    for n, s in (('DoorL', -1), ('DoorR', 1)):
        with b.into('A_' + n, (s * half, 0, 0)):
            with b.at(s * half, 0, 0, name='门'):
                door_leaf(K, half - .003, h, fp, gp, sidex=-s, t=t, **kw)
        r.col(half, .07, h, s * half / 2, 0, 0, name='C_' + n)
        r.piv['C_' + n] = b.w(s * half, 0, 0)
        # Unity 里绕 +y 转正角是俯视顺时针
        r.mover('A_' + n, 'turn', [0, 1, 0], deg if s < 0 else -deg, sec, 'near')


def slide_doors(K, half, h, fp, gp, sec=.8, travel=None, y=0.0, **kw):
    """对开感应推拉门。"""
    b, r = K.b, K.r
    for n, s in (('DoorL', -1), ('DoorR', 1)):
        with b.into('A_' + n, (s * half / 2, y, 0)):
            with b.at(s * half, y, 0, name='门'):
                door_leaf(K, half - .002, h, fp, gp, sidex=-s, **kw)
        r.col(half, .07, h, s * half / 2, y, 0, name='C_' + n)
        r.piv['C_' + n] = b.w(s * half / 2, y, 0)
        r.mover('A_' + n, 'slide', [s, 0, 0], travel or half - .08, sec, 'near')


def arcshell(r0, r1, h0, h1, a0, a1, seg=14, round_=.02, crease=60):
    """弧形靠背：平面是一段圆环，上沿收圆，两端封口。角度 0 在 -Y。"""
    e = min(round_, (r1 - r0) * .45)
    prof = [(r1, h0), (r1, h1 - e), (r1 - e, h1), (r0 + e, h1), (r0, h1 - e), (r0, h0)]
    g = lathe(prof, seg, a0, a1, tags=['o', 'bev', 'bev', 'bev', 'i'], crease=crease)
    # 外壁、内壁的贴图坐标各自铺满 0..1
    for i, t in enumerate(g.t):
        if t in 'oi':
            g.c[i] = [(c[0], (g.v[q][2] - h0) / (h1 - e - h0), c[2], c[3]) for c, q in zip(g.c[i], g.f[i])]
    for a, rev in ((a0, False), (a1, True)):
        t = math.radians(a)
        ids = [g.p(q[0] * math.sin(t), -q[0] * math.cos(t), q[1]) for q in prof]
        cor = [(.5, (q[1] - h0) / (h1 - h0), q[0], q[1]) for q in prof]
        if rev:
            ids, cor = ids[::-1], cor[::-1]
        g.face(ids, cor, 'cap', 'xz')
    return g


def wire(b, pts, r, paint, n=4, seg=5, **k):
    b.put(tube(smooth_path(pts, n), r, seg, True), paint, **k)


# ------------------------------------------------------------------ 机台、柜体用的侧轮廓挤出

def extr(P, w, tags=None, crease=35, nx=1):
    """侧轮廓 [(y,z)] 沿 x 挤出：从正面底部往上、翻过顶、从背面下来，法线朝外。每段一个标签。"""
    g = G(crease)
    ln = [0]
    for i in range(1, len(P)):
        ln.append(ln[-1] + math.dist(P[i], P[i - 1]))
    g.dim = (w, max(p[0] for p in P) - min(p[0] for p in P), max(p[1] for p in P) - min(p[1] for p in P))
    for i in range(len(P) - 1):
        a, c = P[i], P[i + 1]
        for k in range(nx):
            u0, u1 = k / nx, (k + 1) / nx
            x0, x1 = (u0 - .5) * w, (u1 - .5) * w
            g.face([g.p(x0, *a), g.p(x1, *a), g.p(x1, *c), g.p(x0, *c)], [(u0, 0, x0, ln[i]), (u1, 0, x1, ln[i]), (u1, 1, x1, ln[i + 1]), (u0, 1, x0, ln[i + 1])], tags[i] if tags else f's{i}', 'xz')
    return g


def sidepanel(b, P, x, t, paint, bev=.006, grow=.012):
    """柜体侧板：同一条侧轮廓做成有厚度的板，x 是板的中心。"""
    Q = [tuple(q) for q in kit._inset(P[::-1], -grow)] if grow else P[::-1]
    Q = [(y, max(0.0, z)) for y, z in Q]
    b.put(prism(Q, t, bev, back=True), paint, x + t / 2, 0, 0, rz=90)


def cabinet(K, P, W, paints, side, neon=None, t=.03, tags=None, upto=None, r=.009):
    """机台外壳：中间一条折面、两块侧板、侧板外沿一圈发光包边。"""
    b = K.b
    b.put(extr(P, W - 2 * t, tags), paints)
    for s in (-1, 1):
        sidepanel(b, P, s * (W / 2 - t / 2), t, side)
        if neon:
            Q = [tuple(q) for q in kit._inset(P[::-1], -.016)][::-1]
            Q = [(y, max(.01, z)) for y, z in Q][:upto or len(P) - 1]
            b.put(tube([(s * (W / 2 - t / 2), y, z) for y, z in Q], r, 4, False, up=(1, 0, 0)), neon)
