# -*- coding: utf-8 -*-
"""三只头目和一只稀有精英。坐标先按「脚底 z = 0」搭，最后整体挪到身体中心在原点。四只共用同一种弱点：A_core（品红晶体）+ A_CoreRing（白环和四个内指箭头）。"""
import math, random
import numpy as np
from mathutils import Matrix, Vector
from kit import *
from scene import Part, Creature, Rig
from small import mm


def nrm(v): v = np.array(v, float); return v / np.linalg.norm(v)


def frame(x, y, z, at):
    """由三根轴（列）拼变换。"""
    return Matrix(((x[0], y[0], z[0], at[0]), (x[1], y[1], z[1], at[1]), (x[2], y[2], z[2], at[2]), (0, 0, 0, 1)))


def weak(parts, at, s, parent='Body', M=None):
    """放弱点：晶体稍靠前，环在后，环转到哪个角度箭头都不蹭晶体；都绕自己的中心动。"""
    g, r = core(s); M = M or Matrix.Identity(4); a = np.array(at, float); f = np.array(M.to_3x3() @ Vector((0, -1, 0)))
    a_ = a + f * 0.14 * s; parts.append(Part('A_core', g.at(T(*a_), M), tuple(a_), parent, 'turn', (0, 0, 1), (0, 360), '弱点核心：自转、呼吸，挨打时往里缩'))
    parts.append(Part('A_CoreRing', r.at(T(*a), M), tuple(a), parent, 'turn', (0, 1, 0), (0, 360), '弱点外圈：四个箭头指着核心，慢转'))


# ================================================================ 云端回廊 · 无限排队
def boss_queue(A):
    m = mm('boss_queue'); PP, PR, ST, DK, GD, MN, NV, GV, SN, GA, GB = (m(k) for k in ('Paper', 'Print', 'Strip', 'Dark', 'Gold', 'Mint', 'Navy', 'Glove', 'Screen', 'GlowA', 'GlowB'))
    rnd = random.Random(404); TL = 2.4
    ctl = [(0.0, 1.36, 1.0), (0.35, 1.18, 1.0), (0.8, 0.93, 0.98), (1.3, 0.71, 0.94), (1.75, 0.60, 0.90), (2.1, 0.69, 0.82), (2.5, 0.92, 0.72), (2.85, 1.07, 0.66), (3.12, 0.98, 0.66), (3.32, 0.62, 0.80), (3.55, 0.36, 0.95)]
    CC = np.array(smooth2d(ctl, 8, closed=False)); rx = lambda z: float(np.interp(z, CC[:, 0], CC[:, 1])); ry = lambda z: rx(z) * float(np.interp(z, CC[:, 0], CC[:, 2]))

    def P(th, z, off=0.0): return np.array(((rx(z) + off) * math.cos(th), (ry(z) + off) * math.sin(th), z))
    body = loft([[tuple(P(TAU * j / 18, z, -0.07)) for j in range(18)] for z in (0.05, 0.35, 0.8, 1.3, 1.75, 2.1, 2.5, 2.85, 3.12, 3.32, 3.55)], DK, True, True, lim=80)

    def wrap(zc, w, amp, phi, off, a0, laid, n=22, flare=0.045, lift=0.03, glow=None, pf=P, zmin=0.012):
        """一圈号票纸带：从背后起头绕一圈，尾巴压在头上，下沿往外翘。laid 按角度记着已经缠上去的纸带，后来的碰到就垫高骑过去，不会互相戳穿。"""
        st = TAU / (n - 1); k0 = round(a0 / st); rows, gl, mine, us = [], [], [], rnd.random()
        for i in range(n + 1):
            t = i / n; th = (k0 + i) * st; e = np.array((math.cos(th), math.sin(th), 0.0)); z = zc + amp * math.cos(th - phi); o = off + lift * t
            lo, hi = pf(th, max(zmin, z - w / 2), o + flare), pf(th, z + w / 2, o); out = lambda p: float((p - pf(th, p[2])) @ e); up = 0.0
            for a, b in laid.get((k0 + i) % (n - 1), ()):
                for p in (lo + (hi - lo) * f for f in np.linspace(0, 1, 7)):
                    q = (p[2] - a[2]) / (b[2] - a[2])
                    if -0.08 <= q <= 1.08: up = max(up, out(a + (b - a) * min(1.0, max(0.0, q))) + 0.022 - out(p))
            lo, hi = lo + e * up, hi + e * up; rows.append([lo, hi]); mine.append(((k0 + i) % (n - 1), (lo, hi)))
            if glow: d = lo + e * 0.017; gl.append([d, d + nrm(hi - lo) * 0.030])
        for k, q in mine: laid.setdefault(k, []).append(q)
        g = strip(rows, ST, 0.016, TL, back=PP, u0=us, b=rnd.random())
        if glow: g += strip(gl, glow, 0.010, one=True)
        return g
    on = {}
    for i, z in enumerate(np.arange(0.17, 3.25, 0.205)):
        body += wrap(float(z), 0.31 + rnd.uniform(-0.02, 0.03), rnd.uniform(0.02, 0.075), rnd.uniform(0, TAU), 0.0, math.pi / 2 + rnd.uniform(-0.6, 0.6), on, glow=(GA if i % 6 == 1 else GB if i % 6 == 4 else None))
    body += wrap(2.44, 0.30, 0.40, 0.5, 0.02, math.pi / 2, on); body += wrap(2.52, 0.28, 0.36, math.pi - 0.4, 0.02, math.pi / 2 + 0.3, on)  # 胸口交叉的两圈
    # 拖在地上的纸带尾巴，像排队的迷宫
    for a0, span, r1, w in ((-2.55, 1.75, 1.92, 0.30), (-0.30, 1.9, 1.98, 0.28), (1.55, 1.8, 1.90, 0.30)):
        rows = []
        for i in range(17):
            t = i / 16; th = a0 + span * t; r = 1.30 + (r1 - 1.30) * t ** 1.15; k = min(1.0, t * 1.5); d = np.array((math.cos(th), math.sin(th), 0)); q = nrm(np.array((0, 0, 1.0)) * (1 - k) + d * k * -1 + np.array((0, 0, 0.04)))
            c = d * r + np.array((0, 0, 0.02 + (w / 2 + 0.10) * (1 - k) + 0.36 * max(0, t - 0.8) ** 1.2)); rows.append([c - q * w / 2, c + q * w / 2])
        body += strip(rows, ST, 0.016, TL, back=PP, u0=rnd.random(), b=rnd.random())
    # 腰上的弱点座：一只取号机的圆口，下面吐着一张票
    yb, zb = -0.80, 1.93; body += socket(0.56, NV, DK, GB, 26, back=0.44).at(T(0, yb, zb), FRONT)
    for i in range(8): body += button(0.030, 0.026, 8, GD, 0).at(T(0, yb, zb), FRONT, RZ(22.5 + 45 * i), T(0.684, 0, 0.108), RY(64))
    rows = [[P(a, zb - 0.09, 0.140), P(a, zb + 0.09, 0.130)] for a in np.linspace(-math.pi / 2, math.pi * 1.5, 25)]; body += strip(rows, MN, 0.030)
    body += box(0.62, 0.24, 0.17, 0.03, NV).at(T(0, yb + 0.02, zb - 0.76)); body += box(0.46, 0.05, 0.030, 0, GA).at(T(0, yb - 0.10, zb - 0.715))
    path = curve3([(0, yb - 0.095, zb - 0.785), (0, yb - 0.165, zb - 0.845), (0, yb - 0.235, zb - 0.985), (0, yb - 0.275, zb - 1.17)], 5)
    body += strip([[np.array(p) + np.array((dx, 0, 0)) for p in path[::-1]] for dx in (-0.20, 0.20)], PR, 0.014, rect=A.rect('stub'), back=PP)
    # 叫号屏的背带和工牌
    for s in (-1, 1):
        q = curve3([(0.40 * s, -0.86, 3.02), (0.42 * s, -0.66, 3.23), (0.44 * s, -0.10, 3.36), (0.46 * s, 0.42, 3.22), (0.50 * s, 0.80, 2.86), (0.46 * s, 0.78, 2.4)], 10); body += ribbon(q, 0.15, (-1, 0, 0), MN, 0.03, m=2)
        body += box(0.36, 0.34, 0.24, 0.04, NV).at(T(1.02 * s, 0.0, 3.06), RY(18 * s))
    parts = [Part('Body', body, note='号票纸带缠成的身子，里面是空的')]
    # 胸口叫号屏
    ps = (0, -0.93, 2.80); g = plate(cham_rect(1.40, 0.80, 0.08), 0.22, 0.028, NV); g += plate(cham_rect(1.30, 0.70, 0.06), 0.05, 0.012, DK, holes=[rc(1.16, 0.58)], open_back=True).at(T(0, 0, 0.125))
    g += quad(1.17, 0.59, SN, A.rect('led'), 0.115); g += plate(rc(1.235, 0.655), 0.030, 0, GA, holes=[rc(1.17, 0.59)], open_back=True).at(T(0, 0, 0.150))
    g += box(1.48, 0.09, 0.30, 0.025, NV).at(T(0, 0.425, 0.075), RX(8))
    for i in range(3): g += button(0.026, 0.024, 8, (GB, GA, '#FF4B5C')[i], 0).at(T(0.42 + 0.08 * i, -0.352, 0.148))
    for i in range(5): g += box(0.030, 0.016, 0.02, 0, '#6C7BC4', skip=('-z',)).at(T(-0.55 + 0.05 * i, -0.352, 0.156))
    for s in (-1, 1): g += box(0.12, 0.44, 0.16, 0.025, GD).at(T(0.735 * s, 0, 0.02))
    g += (plate(rrect(0.42, 0.21, 0.02, 1), 0.024, 0.0, PR, side=NV, back=NV, rect=A.rect('badge')) + box(0.09, 0.115, 0.036, 0.008, GD).at(T(0, 0.152, 0))).at(T(0.50, -0.555, 0.168), RZ(5), RX(-4))
    parts.append(Part('A_Screen', g.at(T(*ps), RX(5), FRONT), ps, 'Body', 'turn', (1, 0, 0), (-12, 12), '胸口叫号屏，报号时往前一探'))
    weak(parts, (0, yb - 0.10, zb), 0.80)
    # 脑袋：纸带裹着的空壳，外面扣一张裂了缝的标准微笑
    hc = 3.98

    def HP(th, z, off=0.0):
        k = max(-0.97, min(0.97, (z - hc) / 0.52)); r = math.sqrt(1 - k * k); return np.array(((0.42 * r + off) * math.cos(th), 0.05 + (0.39 * r + off) * math.sin(th), z))
    hd = ellipsoid(0.40, 0.37, 0.50, 16, 8, DK).at(T(0, 0.05, hc)); hd += ellipsoid(0.40, 0.37, 0.52, 14, 3, PP, z0=0.70, z1=1.0).at(T(0, 0.05, hc + 0.015))
    oh = {}
    for z, a, f in ((3.58, 0.03, 0.3), (3.76, 0.05, 2.0), (3.95, 0.09, 4.4), (4.13, 0.06, 1.2), (4.30, 0.05, 5.2)): hd += wrap(z, 0.25, a, f, 0.015, math.pi / 2 + rnd.uniform(-0.4, 0.4), oh, n=18, flare=0.035, lift=0.026, pf=HP, glow=GA if z == 3.95 else None)
    hp = (0, 0.02, 3.46); parts.append(Part('A_Head', hd, hp, 'Body', 'turn', (0, 0, 1), (-40, 40), '脑袋，里面空的'))
    MW, MH = 0.86, 1.012; g, S = mask(MW, MH, 0.20, 26, PR, GV, A.rect('face'), back=DK, F=(1.0, 0.95, 0.80, 0.55, 0.28))
    for s in (-1, 1):
        cx, cy = 0.2143 * MW * s, 0.0576 * MH; g += strip([[S(cx + r * 1.02 * math.cos(a), cy + r * math.sin(a), 0.014) for r in (0.082, 0.112)] for a in np.radians(np.linspace(166, 14, 9))], GA, 0.018, one=True)
    fm = (0, -0.36, 3.95); parts.append(Part('A_FaceMask', g.at(T(*fm), RX(7), FRONT), (0, -0.33, 4.45), 'A_Head', 'turn', (1, 0, 0), (-70, 5), '微笑面具，原点在额头；半血时往上一掀，里面什么都没有'))
    # 王冠：七根排队护栏和隔离带
    g = Geo(); tops = []; cc = np.array((0, 0.27, 4.02))
    for i in range(7):
        a = math.radians(-72 + 24 * i); d = np.array((math.sin(a), 0, math.cos(a))); M = aim(d, (0, 1, 0), cc); tops.append(d)
        g += lathe([(0.0, 0.50), (0.105, 0.50), (0.118, 0.518), (0.100, 0.548), (0.022, 0.572)], 10, GD, cap0=False, cap1=False).at(M); g += lathe([(0.024, 0.56), (0.024, 0.93)], 7, GD, cap0=False, cap1=False).at(M)
        g += lathe([(0.030, 0.905), (0.052, 0.915), (0.052, 1.005), (0.030, 1.015)], 8, NV).at(M); g += ellipsoid(0.046, 0.046, 0.046, 8, 5, GD).at(M, T(0, 0, 1.045))
    for d0, d1 in zip(tops[:-1], tops[1:]):
        rows = []
        for t in np.linspace(0, 1, 7): d = nrm(d0 * (1 - t) + d1 * t); c = cc + d * (0.96 - 0.10 * math.sin(math.pi * t)); rows.append([c - d * 0.040, c + d * 0.040])
        g += strip(rows, MN, 0.018)
    parts.append(Part('A_Crown', g, tuple(cc), 'A_Head', 'turn', (0, 1, 0), (-20, 20), '排队护栏拼成的王冠'))
    # 肩上的两卷热敏纸
    for s, n in ((1, 'L'), (-1, 'R')):
        pr = np.array((1.13 * s, -0.10, 3.36)); M = aim((0.60 * s, -0.74, 0.22), (0, 0, 1), pr)
        g = plate(circle(0.42, 24), 0.42, 0.022, PR, side=PP, back=PR, holes=[circle(0.135, 12)], rect=A.rect('roll'), brect=A.rect('roll')); g += lathe([(0.134, 0.10), (0.134, 0.16), (0.08, 0.17), (0, 0.17)], 12, GB, cap0=False, orient=False); g += lathe([(0.055, 0.12), (0.055, 0.235), (0.035, 0.255), (0, 0.255)], 8, GD, cap0=False, orient=False)
        parts.append(Part(f'A_Roll{n}', g.at(M), tuple(pr), 'Body', 'turn', tuple(nrm((0.60 * s, -0.74, 0.22))), (0, 360), '肩上的纸卷，出票时飞转'))
    # 十二只光轮一样张开的手，每只端着一张营业笑容

    def sleeve(path, r0, r1, k, n, flare=1.20):
        """纸带一节一节套出来的袖管。"""
        p = np.array(path, float); fr = frames(p, (0, 1, 0)); g = Geo(); L = len(p) - 1
        def at(t): i = min(L - 1, int(t * L)); f = t * L - i; return p[i] + (p[i + 1] - p[i]) * f, fr[i if f < 0.5 else i + 1]
        for q in range(k):
            t0, t1 = q / k, min(1.0, (q + 1.12) / k); (c0, f0), (c1, f1) = at(t0), at(t1); a0 = rnd.uniform(-0.16, 0.16); a1 = rnd.uniform(-0.16, 0.16); ra, rb = r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1; us = rnd.random()
            def rg(c, f, r, w): return [tuple(c + r * (math.cos(TAU * j / n) * f[1] + math.sin(TAU * j / n) * f[2]) + f[0] * w * r * (a0 * math.cos(TAU * j / n) + a1 * math.sin(TAU * j / n))) for j in range(n)]
            rings = [rg(c0, f0, ra * 0.98, 1), rg(c1, f1, rb * flare, 1), rg(c1, f1, rb * 0.80, 1)]; cir = TAU * ra * flare / TL
            g += loft(rings, [ST if i < n else PP for i in range(2 * n)], False, False, orient=False, lim=50, uv=lambda i, j, e: (us + cir * j / n, 0.02 + 0.96 * i)).rand(rnd.random())
        return g
    for i in range(12):
        s = 1 if i < 6 else -1; th, R, yw = ((-20, 2.30, 0.30), (2, 2.34, 0.34), (24, 2.34, 0.34), (45, 2.34, 0.34), (66, 2.34, 0.34), (37, 1.58, 0.10))[i % 6]; a = math.radians(th); big = R > 2
        H = np.array((0.46 * s, 0.34 if big else 0.22, 2.98)); W = np.array((s * R * math.cos(a), yw - 0.05, 3.04 + R * math.sin(a))); E = H + 0.54 * (W - H) + np.array((s * math.sin(a), 0, -math.cos(a))) * (0.26 if big else 0.16)
        path = curve3([H, E, W], 10); g = sleeve(path, 0.115, 0.082, 6 if big else 4, 7); d = nrm((0.80 * s, -0.55, 0.16)); hs = 0.40 if big else 0.36
        h = glove(GV, NV, (46, 38, 46), 16, (52, -6), 6, 3, 2, MN, (0.40, 0.45, 0.40), 8).at(SC(hs)); M = aim(d, (0, 0, -1), W); g += (h if s > 0 else h.mirror()).at(M)
        nm = f'{i + 1:02d}'; parts.append(Part(f'A_Arm{nm}', g, tuple(H), 'Body', 'free', (0, 1, 0), (-25, 25), '光轮手臂，原点在背后的肩；十二只挨得近，要一起往同一边摆'))
        k = i % 4 if s > 0 else (i + 1) % 4; mw = 0.50 if big else 0.42; mh = mw * 450 / 380; b = W + d * hs * 0.44 + np.array((0, 0, hs * 0.10)); q, _ = mask(mw, mh, 0.13, 16, PR, GV, A.rect(f'mask{k}'), PR, A.rect(f'mask{4 + i % 2}'), F=(1.0, 0.90, 0.58))
        parts.append(Part(f'A_Mask{nm}', q.at(T(*b), RZ(10 * s), RX(6), RY(rnd.uniform(-9, 9)), T(0, 0, mh / 2), FRONT).rand(rnd.random()), tuple(b), f'A_Arm{nm}', 'turn', (0, 0, 1), (0, 180), '端着的笑脸；绕竖轴翻 180 度，背面是真心'))
    # 身前两条粗胳膊：一只递票，一只「请稍候」
    for s, n in ((1, 'L'), (-1, 'R')):
        Sh = np.array((0.98 * s, -0.10, 2.86)); E = np.array((1.52 * s, -0.36, 2.16)); W = np.array((1.40 * s, -1.02, 1.62)) if s > 0 else np.array((-1.36, -1.14, 1.96))
        parts.append(Part(f'A_Arm{n}', sleeve(curve3([Sh, (1.34 * s, -0.16, 2.60), E], 10), 0.20, 0.165, 4, 10), tuple(Sh), 'Body', 'free', (1, 0, 0), (-90, 60), '前臂膀，原点在肩'))
        g = sleeve(curve3([E, (E + W) / 2 + np.array((0.06 * s, 0, -0.05)), W], 10), 0.175, 0.145, 4, 10); g += ellipsoid(0.18, 0.18, 0.18, 10, 6, DK).at(T(*E))
        if s > 0: h = glove(GV, NV, (70, 62, 66, 74), 9, (40, 46), 8, 4, 3, MN, (0.40, 0.45, 0.45, 0.38), 10).at(SC(0.70)).mirror(); M = aim((0.02, -0.16, 1), (0, 1, 0), W)
        else: h = glove(GV, NV, (6, 4, 4, 8), 15, (46, 14), 8, 4, 3, MN, (0.42, 0.48, 0.47, 0.40), 10).at(SC(0.72)); M = aim((-0.06, -0.10, 1), (0, 1, 0), W)
        parts.append(Part(f'A_Forearm{n}', g + h.at(M), tuple(E), f'A_Arm{n}', 'free', (1, 0, 0), (-80, 60), '小臂和手，' + ('捏着号票' if s > 0 else '「请稍候」')))
    pt = np.array((1.44, -1.24, 1.86)); g = plate(rrect(0.78, 1.17, 0.02, 1), 0.024, 0.0, PR, side=PP, back=PP, rect=A.rect('ticket')).at(T(0, 0.545, 0))
    parts.append(Part('A_Ticket', g.at(T(*pt), RY(6), RX(-7), FRONT), tuple(pt), 'A_ForearmL', 'turn', (1, 0, 0), (-40, 40), '您的号码 A0404，前面还有 ∞ 人'))
    # 散着的纸带
    k = 0
    for pts, w, side in (([(1.36, -0.40, 3.06), (1.46, -0.58, 2.62), (1.30, -0.60, 2.12), (1.44, -0.66, 1.62), (1.34, -0.72, 1.16), (1.56, -0.84, 0.86)], 0.24, (1, 0.1, 0)), ([(-1.36, -0.40, 3.06), (-1.44, -0.56, 2.56), (-1.62, -0.52, 2.06), (-1.50, -0.60, 1.55), (-1.66, -0.70, 1.10), (-1.52, -0.86, 0.80)], 0.24, (1, -0.1, 0)),
                         ([(0.55, 0.62, 3.05), (0.92, 1.00, 2.55), (0.80, 1.28, 1.95), (1.10, 1.52, 1.40), (1.02, 1.80, 0.90)], 0.28, (-1, 0.3, 0)), ([(-0.55, 0.62, 3.05), (-0.88, 1.06, 2.60), (-1.10, 1.26, 2.05), (-0.92, 1.60, 1.45), (-1.20, 1.86, 0.98)], 0.28, (-1, -0.3, 0)),
                         ([(0.20, 0.60, 2.50), (0.12, 1.10, 1.95), (0.32, 1.42, 1.45), (0.10, 1.72, 0.95), (0.22, 2.02, 0.62)], 0.30, (-1, 0, 0)), ([(-0.16, 0.50, 4.10), (-0.30, 0.92, 3.80), (-0.12, 1.26, 3.36), (-0.34, 1.50, 2.90)], 0.20, (-1, 0, 0))):
        k += 1; q = curve3(pts, 14); parts.append(Part(f'A_Strip{k}', ribbon(q, w, side, ST, 0.016, TL, 2, back=PP, u0=rnd.random(), g=lambda t: t), tuple(q[0]), 'A_Head' if k == 6 else 'Body', 'turn', (1, 0, 0), (-25, 25), '散着的纸带，顶点色 G 是摆动量'))
    atk = {'Body': (8, 0, -6, 0, -0.25, 0), 'A_Head': (14, 0, 8), 'A_FaceMask': (-26, 0, 0), 'A_Crown': (0, 9, 0, 0, 0, 0.05), 'A_Screen': (-8, 0, 0, 0, -0.10, 0.02), }
    for i in range(12):
        s = 1 if i < 6 else -1; j = i % 6; atk[f'A_Arm{i + 1:02d}'] = ((-10, 0, -34 * s), (4, 0, -40 * s), (14, 6 * s, -30 * s), (26, 4 * s, -14 * s), (22, -14 * s, 0), (20, 10 * s, -22 * s))[j]; atk[f'A_Mask{i + 1:02d}'] = (0, 0, 180 if (i * 5) % 3 == 0 else 0)
    for i, q in enumerate(((-20, 0, -14), (-26, 0, 18), (34, 0, 10), (30, 0, -14), (38, 0, 0), (30, 0, 0))): atk[f'A_Strip{i + 1}'] = q
    rig = Rig(parts, atk)  # 右手「请稍候」直接推到脸前，左手把号票甩过来
    rig.aim('A_ArmR', (-0.54, -0.26, -0.70), (0, -1, 0), (-0.42, -0.90, -0.10), (0, 0, 1)).aim('A_ForearmR', (0.16, -0.78, -0.20), (-0.06, -0.10, 1), (0.10, -0.95, 0.16), (-0.18, 0.10, 1), 0, 0, 0, 1.30)
    rig.aim('A_ArmL', (0.54, -0.26, -0.70), (0, -1, 0), (0.92, -0.30, -0.25), (0, 0, 1)).aim('A_ForearmL', (-0.12, -0.66, -0.54), (0.02, -0.16, 1), (0.42, -0.72, 0.45), (0.25, -0.10, 1), 0, 0, 0, 1.12).aim('A_Ticket', (0, -1, 0), (0, 0, 1), (-0.22, -0.97, -0.06), (0.16, 0, 1)); atk = rig.pose
    # 下面三对手和肩上的纸带让开挥出去的胳膊（角度是搜出来的，过渡路上也不打架）；蓄力时身体后仰、光轮张开
    low = {'A_Arm01': (0, 6, 5), 'A_Arm02': (-9, -5, 0), 'A_Arm03': (-1, -5, 0), 'A_Arm07': (-7, 13, -4), 'A_Arm08': (-16, 4, -13), 'A_Arm09': (16, -5, -4)}; atk.update({**low, 'A_Strip1': (-22, 4, 16), 'A_Strip2': (-56, 3, -29)})
    wind = {k: v for k, v in atk.items() if k.startswith(('A_Mask', 'A_Strip'))}; wind.update({k: low[k] for k in ('A_Arm01', 'A_Arm02', 'A_Arm07', 'A_Arm08')}); wind.update({f'A_Arm{k:02d}': (-8, 0, 0) for k in (3, 4, 5, 6, 9, 10, 11, 12)})
    wind.update({'Body': (-7, 0, 5, 0, 0.12, 0), 'A_Head': (-8, 0, -4), 'A_Strip1': (-3, 6, -10), 'A_Strip2': (-9, 8, 11)})
    far = queue_far(A, m, P, HP)
    return Creature('boss_queue', '无限排队', parts, {'attack': atk, 'windup': wind}, ('#FF9A2E', '#3FF0B4'), (12000, 25000), far=far, notes='出招走 windup → attack，收招原路返回，胳膊和光轮不打架', ink=0.013, ao=0.55, hero=dict(eye=(-3.6, -10.4, 1.5), look=(0.0, -0.3, 2.95), lens=46), icon=dict(eye=(-1.6, -10.0, 3.3), look=(0, 0, 3.35), size=5.4, pose=None), lamps=[dict(pos=(0, -1.4, 2.8), color='#FF9A2E', range=6), dict(pos=(0, -1.4, 1.9), color='#FF2E86', range=5)])


def queue_far(A, m, P, HP):
    g = loft([[tuple(P(TAU * j / 7, z, 0.03)) for j in range(7)] for z in (0.02, 0.8, 1.75, 2.85, 3.3)], m('Strip'), False, False, lim=80, uv=lambda i, j, k: (0.9 * j, (0.02, 0.8, 1.75, 2.85, 3.3)[i] / 0.45)); g += ellipsoid(0.44, 0.40, 0.52, 6, 3, m('Paper')).at(T(0, 0.05, 3.98))
    g += quad(0.86, 1.01, m('Print'), A.rect('face')).at(T(0, -0.46, 3.95), FRONT); g += quad(1.40, 0.80, m('Screen'), A.rect('led')).at(T(0, -1.00, 2.80), FRONT); g += lathe([(0.68, 0), (0.62, 0.12), (0, 0.12)], 8, m('Navy'), cap0=False, orient=False).at(T(0, -0.80, 1.93), FRONT); g += gem(0.27, 0.42, 4, 0.22, ('M_CoreA', 'M_CoreB', 'M_CoreC')).at(T(0, -1.02, 1.93))
    for s in (-1, 1):
        for th, R in ((-20, 2.3), (2, 2.34), (24, 2.34), (45, 2.34), (66, 2.34), (37, 1.58)):
            a = math.radians(th); W = np.array((s * R * math.cos(a), 0.29, 3.04 + R * math.sin(a))); g += tube([(0.46 * s, 0.34, 2.98), W], 0.10, 3, m('Paper'), None); g += quad(0.50, 0.59, m('Print'), A.rect('mask0')).at(T(W[0] + 0.14 * s, W[1] - 0.10, W[2] + 0.34), FRONT)
        g += lathe([(0.42, -0.21), (0.42, 0.21), (0, 0.21)], 6, m('Paper'), cap0=True, orient=False).at(aim((0.6 * s, -0.74, 0.22), (0, 0, 1), (1.13 * s, -0.1, 3.36))); g += tube([(0.98 * s, -0.1, 2.86), (1.52 * s, -0.36, 2.16), (1.38 * s, -1.05, 1.80)], 0.17, 4, m('Paper'), None)
    g += quad(0.78, 1.17, m('Print'), A.rect('ticket')).at(T(1.44, -1.30, 2.40), FRONT)
    return g


# ================================================================ 静默书库 · 目录守卫
def boss_index(A):
    m = mm('boss_index'); WD, WK, BR, PP, PR, DK, RB, GL, GA, GB = (m(k) for k in ('Wood', 'WoodDark', 'Brass', 'Paper', 'Print', 'Dark', 'Ribbon', 'Glass', 'GlowA', 'GlowB')); rnd = random.Random(808)
    COV = [m('Cov' + q) for q in 'AABCDEBFC'] + [WK, m('CovD'), m('CovA')]

    def book(t, w, h, i, kind='sp', bt=None, bv=0.008, bul=0.16):
        """一本书：书脊朝 -Y，厚沿 X，高沿 Z，中心在原点。kind 选书脊字块（见 tex.py 的 spine）。"""
        cv = COV[i]; bt = bt or max(0.018, t * 0.13); g = box(t - 2 * bt + 0.004, w - 0.045, h - 0.06, 0, PP, skip=('-y',)).at(T(0, -0.012, 0))
        for s in (-1, 1): g += box(bt, w, h, min(bv, bt * 0.4), cv).at(T(s * (t / 2 - bt / 2), 0, 0))
        k = 4; pts = [(-t / 2 + t * j / k, -w / 2 - t * bul * math.sin(math.pi * j / k)) for j in range(k + 1)]; u0, v0, u1, v1 = A.rect(f'{kind}{i}')
        g += loft([[(x, y, z) for x, y in pts] for z in (-h / 2, h / 2)], PR, wrap=False, orient=False, lim=80, uv=lambda a, j, e: (u0 + (u1 - u0) * j / k, v0 + (v1 - v0) * a))
        for z, fl in ((h / 2, 1), (-h / 2, -1)): g.add([(x, y, z) for x, y in pts], [tuple(range(k + 1))[::fl]], cv, lim=0)
        g.add([(-t / 2, -w / 2, -h / 2), (-t / 2, -w / 2, h / 2), (t / 2, -w / 2, h / 2), (t / 2, -w / 2, -h / 2)], [(0, 1, 2, 3)], cv, lim=0)  # 书脊里侧
        return g
    W, D, H, zc = 2.06, 1.08, 1.42, 2.43
    # 胸腔：一整只卡片目录柜
    body = box(W - 0.08, D - 0.08, H, 0.02, WK).at(T(0, 0, zc))
    for sx in (-1, 1):
        for sy in (-1, 1): body += box(0.12, 0.12, H + 0.02, 0.022, WD).at(T(sx * (W / 2 - 0.04), sy * (D / 2 - 0.04), zc)); body += box(0.17, 0.17, 0.09, 0.02, BR).at(T(sx * (W / 2 - 0.03), sy * (D / 2 - 0.03), zc - H / 2 + 0.05)); body += box(0.17, 0.17, 0.07, 0.02, BR).at(T(sx * (W / 2 - 0.03), sy * (D / 2 - 0.03), zc + H / 2 - 0.04))
    body += box(W + 0.18, D + 0.18, 0.09, 0.03, WD).at(T(0, 0, zc + H / 2 + 0.040)); body += box(W + 0.06, D + 0.06, 0.05, 0.016, BR).at(T(0, 0, zc + H / 2 + 0.108)); body += box(W - 0.20, D - 0.16, 0.10, 0.03, WD).at(T(0, 0, zc + H / 2 + 0.175))
    body += box(W + 0.12, D + 0.12, 0.11, 0.03, WD).at(T(0, 0, zc - H / 2 - 0.045))

    def drawer(w, h, i, tray=0.0):
        """抽屉：面板朝 +w，黄铜标签框、标签、拉手；tray 大于 0 时带盒身和一排卡片。"""
        g = box(w, h, 0.06, 0.013, WD, skip=() if tray else ('-z',)); fw, fh = w * 0.62, min(h * 0.42, w * 0.62 * 0.45); g += plate(rc(fw + 0.036, fh + 0.036), 0.026, 0.0, BR, holes=[rc(fw, fh)], open_back=True).at(T(0, h * 0.13, 0.036)); g += quad(fw + 0.002, fh + 0.002, PR, A.rect(f'lb{i % 13}'), 0.036).at(T(0, h * 0.13, 0))
        g += lathe([(0.013, 0), (0.013, 0.020), (0.033, 0.034), (0.026, 0.054), (0, 0.056)], 7, BR, cap0=False, orient=False).at(T(0, -h * 0.27, 0.028))
        if tray:
            for sx in (-1, 1): g += box(0.022, h - 0.04, tray, 0, WK).at(T(sx * (w / 2 - 0.028), -0.008, -0.03 - tray / 2))
            g += box(w - 0.05, 0.020, tray, 0, WK).at(T(0, -h / 2 + 0.022, -0.03 - tray / 2)); g += box(w - 0.05, h - 0.06, 0.02, 0, WK).at(T(0, -0.01, -0.02 - tray))
            for k in range(5): g += box(w - 0.09, h - 0.05 + 0.012 * (k % 3), 0.034, 0, (PP, '#FFF6DC', PP, '#F4D9C0', PP)[k]).at(T(0, 0.004 + 0.006 * (k % 3), -0.06 - (tray - 0.10) * (k + 0.5) / 5), RX(-7))
        return g.rand(rnd.random())
    parts = [Part('Body', body, note='卡片目录柜就是胸腔')]; n = 0; lab = 0
    for sx in (-1, 1):
        for r in range(5):
            x, z = sx * 0.755, zc + (2 - r) * 0.262; pop = {0: 0.0, 2: 0.10, 4: 0.03}.get(r, 0.0)
            if r % 2 == 0: n += 1; q = (x, -D / 2 - 0.02 - pop, z); parts.append(Part(f'A_Drawer{n}', drawer(0.44, 0.243, lab, 0.62).at(T(*q), FRONT), q, 'Body', 'slide', (0, -1, 0), (0, 0.55), '抽屉，弹出来撞人；里面是一排目录卡'))
            else: body += drawer(0.44, 0.243, lab).at(T(x, -D / 2 - 0.02, z), FRONT)
            lab += 1
    for sx, M in ((1, LEFT), (-1, RIGHT)):
        for r in range(5):
            for c in (-1, 1): body += drawer(0.42, 0.243, lab).at(M, T(c * 0.222, zc + (2 - r) * 0.262, W / 2 - 0.02)); lab += 1
    # 正中的弱点座
    body += box(1.04, 0.05, H - 0.06, 0.012, WD).at(T(0, -D / 2 + 0.005, zc)); body += socket(0.47, BR, DK, GA, 28).at(T(0, -D / 2 - 0.03, zc), FRONT)
    for i in range(12): body += plate([(-0.030, 0), (0.030, 0), (0, 0.085)], 0.045, 0.008, BR, open_back=True).at(T(0, -D / 2 - 0.05, zc), FRONT, RZ(30 * i + 15), T(0, 0.585, 0))
    # 背后：两层书架
    k = 0
    for r in range(2):
        x = -0.86; z0 = zc - 0.66 + r * 0.68; body += box(1.84, 0.10, 0.05, 0.012, WD).at(T(0, D / 2 + 0.01, z0 - 0.015))
        while x < 0.78: t = rnd.choice((0.076, 0.082, 0.089, 0.096)); h = rnd.uniform(0.49, 0.61); k += 7; body += book(t, 0.20, h, k % 12, bv=0).at(T(x + t / 2, D / 2 + 0.0, z0 + 0.012 + h / 2), RZ(180), RY(rnd.choice((0, 0, 0, 4)))); x += t + 0.012
    body += box(1.84, 0.10, 0.05, 0.012, WD).at(T(0, D / 2 + 0.01, zc + 0.695))
    # 柜顶一排露头的卡片
    for i in range(9): x = -0.80 + i * 0.20; body += plate([(-0.10, 0), (0.10, 0), (0.10, 0.17), (0.02, 0.17), (0.0, 0.22), (-0.08, 0.22), (-0.10, 0.17)], 0.016, 0, PP if i % 3 else '#F4D9C0', open_back=False).at(T(x, 0.18 + 0.10 * (i % 2), zc + H / 2 + 0.21), RZ(rnd.uniform(-10, 10)), RX(rnd.uniform(-6, 6)), FRONT)
    # 腹部：三本横放的厚书，再往下是腰轴
    for t, w, h, i, z, yaw in ((0.17, 0.92, 1.38, 3, 1.565, 3), (0.14, 0.82, 1.16, 7, 1.405, -5), (0.17, 0.90, 1.30, 2, 1.245, 2)): body += book(t, w, h, i, 'sh', bv=0.012).at(T(0, 0, z), RZ(yaw), RY(-90))
    body += tube([(-0.62, 0.02, 1.08), (0.62, 0.02, 1.08)], 0.10, 10, BR, 'round'); body += lathe([(0.30, 0.90), (0.36, 1.02), (0.30, 1.16)], 14, DK, 1, 0.9); body += lathe([(0.0, 0.62), (0.12, 0.74), (0.22, 0.90), (0.27, 0.92)], 12, BR, 1, 0.9, cap1=False)
    weak(parts, (0, -D / 2 - 0.10, zc), 0.70)
    # 腿：书当腿甲，黄铜膝盖和虫爪
    for s, nn in ((1, 'L'), (-1, 'R')):
        HP, KN, AN = np.array((0.52 * s, 0.0, 1.08)), np.array((0.80 * s, -0.24, 0.70)), np.array((0.86 * s, 0.06, 0.17)); d = KN - HP
        g = book(0.32, 0.44, 0.56, 5 if s > 0 else 8, 'sw', bv=0.014).at(aim(-d, (0, 1, 0), (HP + KN) / 2)); g += ellipsoid(0.15, 0.15, 0.15, 10, 6, BR).at(T(*HP))
        g += tube([HP + d * 0.1, KN], 0.10, 8, DK, None); parts.append(Part(f'A_Leg{nn}', g, tuple(HP), 'Body', 'turn', (1, 0, 0), (-60, 60), '大腿，原点在胯'))
        d = AN - KN; g = book(0.28, 0.36, 0.52, 9 if s > 0 else 11, 'sw', bv=0.012).at(aim(-d, (0, 1, 0), (KN + AN) / 2)); g += ellipsoid(0.17, 0.18, 0.16, 10, 6, BR).at(T(*KN)); g += spike(KN + np.array((0.02 * s, -0.12, 0.02)), KN + np.array((0.08 * s, -0.36, 0.16)), 0.075, 6, BR)
        for q in (0.35, 0.75): c = KN + d * q; g += spike(c + np.array((0.10 * s, 0.10, 0)), c + np.array((0.34 * s, 0.24, 0.10)), 0.050, 5, BR)
        g += ring_at([KN, AN], 0.93, 0.16, 0.09, 10, BR); g += loft([[(x * k * 0.20 + 0.86 * s, y * k * 0.32 - 0.05, z) for x, y in circle(1, 10)] for k, z in ((0.95, 0.0), (1.0, 0.05), (0.72, 0.15), (0.45, 0.20))], WD, lim=70)
        for a, l in ((-28, 0.34), (0, 0.38), (28, 0.34), (180, 0.26)): r = math.radians(a); v = np.array((math.sin(r), -math.cos(r), 0)); c = np.array((0.86 * s, -0.05, 0.075)) + v * (0.24 if a != 180 else 0.26); g += spike(c - v * 0.06, c + v * l + np.array((0, 0, -0.045)), 0.075, 6, BR, mid=c + v * l * 0.5 + np.array((0, 0, 0.07)))
        parts.append(Part(f'A_Shin{nn}', g, tuple(KN), f'A_Leg{nn}', 'turn', (1, 0, 0), (-70, 40), '小腿和虫爪，原点在膝'))
    # 肩甲：四本书叠成扇形
    for s, nn in ((1, 'L'), (-1, 'R')):
        pv = np.array((1.10 * s, 0.0, 2.94)); g = ellipsoid(0.22, 0.24, 0.22, 10, 6, BR).at(T(*pv))
        for k, (a, i) in enumerate(((14, 2), (40, 3), (66, 4), (92, 0))):
            r = math.radians(a); rho = np.array((s * math.sin(r), 0, math.cos(r))); ta = np.array((math.cos(r) * s, 0, -math.sin(r))) * s; R0 = 0.44 + 0.035 * k; c = pv + rho * R0
            g += book(0.185, 0.40, 1.02 - 0.05 * k, i, 'sb', bv=0.012).at(frame(ta, -rho, np.cross(ta, -rho), c), RY(180 if s > 0 else 0))
            for y in (-0.30, 0.30): g += ellipsoid(0.034, 0.034, 0.034, 6, 4, BR).at(T(*(pv + rho * (R0 + 0.225) + np.array((0, y, 0)))))
        parts.append(Part(f'A_Pauldron{nn}', g, tuple(pv), 'Body', 'turn', (0, 1, 0), (-25, 25), '书叠的肩甲'))

    def fist(ax, at, f, s, r=0.033):
        """握住一根杆的黄铜手：ax 杆的方向，f 从手腕指向杆。"""
        ax = nrm(ax); f = nrm(np.array(f) - ax * np.dot(f, ax)); M = aim(ax, np.cross(ax, f), at); g = Geo()
        for i in range(4): g += arc(r + 0.040, rec(0.055, 0.068), -150, 138, 6, BR).at(M, T(0, 0, (i - 1.5) * 0.080))
        g += box(0.10, 0.20, 0.32, 0.025, BR).at(M, T(-r - 0.058, 0, 0)); g += tube([(-r - 0.02, 0.10, 0.17), (0.0, r + 0.075, 0.21), (r + 0.05, r * 0.4, 0.20)], [0.045, 0.040, 0.034], 6, BR).at(M); return g
    # 右臂持枪、左臂持盾
    LA = nrm((-0.20, -0.16, 1.0)); GR, SR = np.array((-1.80, -1.00, 2.02)), np.array((1.66, -0.96, 1.90))
    for s, nn in ((1, 'L'), (-1, 'R')):
        SH = np.array((1.16 * s, -0.02, 2.86)); EL = np.array((1.60 * s, -0.10, 2.22)); G0 = SR if s > 0 else GR; v = nrm(G0 - EL); WR = G0 - v * 0.12
        g = tube([SH, EL], 0.125, 9, DK, 'round') + ring_at([SH, EL], 0.45, 0.13, 0.12, 10, BR) + ring_at([SH, EL], 0.72, 0.13, 0.08, 10, BR); parts.append(Part(f'A_Arm{nn}', g, tuple(SH), 'Body', 'free', (1, 0, 0), (-100, 60), '上臂，原点在肩'))
        L = np.linalg.norm(WR - EL); g = ellipsoid(0.17, 0.17, 0.17, 10, 6, BR).at(T(*EL)) + spike(EL + np.array((0.05 * s, 0.08, 0)), EL + np.array((0.26 * s, 0.34, 0.12)), 0.075, 6, BR) + tube([EL, WR], 0.10, 8, DK, 'flat')
        g += book(0.30, 0.36, L * 0.72, 10 if s > 0 else 6, 'sf', bv=0.012).at(aim(v, (-s, 0, 0), EL + v * L * 0.55), RY(0 if s > 0 else 180)); g += ring_at([EL, WR], 0.96, 0.15, 0.09, 10, BR); g += fist(LA if s < 0 else (0, 0, 1), G0, v, s)
        parts.append(Part(f'A_Forearm{nn}', g, tuple(EL), f'A_Arm{nn}', 'free', (1, 0, 0), (-90, 60), '书脊护臂和黄铜手，' + ('握盾' if s > 0 else '握枪')))
    # 长枪：抽屉里那根穿卡片的铜杆，枪尖是钢笔尖
    g = tube([(0, 0, -1.25), (0, 0, 2.05)], 0.045, 8, BR, None); g += lathe([(0, -1.42), (0.05, -1.36), (0.085, -1.28), (0.06, -1.20), (0.045, -1.18)], 9, BR, cap1=False)
    for z in (-1.05, -0.35, 0.36): g += lathe([(0.045, -0.04), (0.075, -0.02), (0.075, 0.02), (0.045, 0.04)], 9, BR, cap0=False, cap1=False).at(T(0, 0, z))
    g += lathe([(0.05, 0.42), (0.24, 0.40), (0.27, 0.43), (0.16, 0.56), (0.06, 0.72)], 14, m('CovB'), cap0=True, cap1=False); g += lathe([(0.225, 0.401), (0.262, 0.390), (0.292, 0.412), (0.287, 0.440), (0.238, 0.466)], 14, BR, cap0=False, cap1=False)
    for i in range(7): g += plate(rrect(0.60, 0.375, 0.02, 1), 0.014, 0, PR, side=PP, back=PP, rect=A.rect(f'card{i % 3}')).at(T(0, 0, 0.98 + i * 0.105), RZ((0, 14, -10, 24, -4, 9, -17)[i]), RX((-24, -16, -28, -10, -20, -30, -14)[i]), T(0, -0.10, 0), FRONT, RX(-52)).rand(rnd.random())
    g += lathe([(0.045, 1.80), (0.10, 1.86), (0.115, 2.02), (0.085, 2.12)], 10, DK, cap0=False); nib = [(0.075, 2.06), (0.150, 2.30), (0.165, 2.44), (0.120, 2.66), (0.045, 2.92), (0.0, 3.06), (-0.045, 2.92), (-0.120, 2.66), (-0.165, 2.44), (-0.150, 2.30), (-0.075, 2.06)]
    nb = Geo(); nb.add([(x, -0.055 * math.sqrt(max(0, 1 - (x / 0.17) ** 2)) - 0.006, z) for x, z in nib] + [(x, 0.030 - 0.055 * math.sqrt(max(0, 1 - (x / 0.17) ** 2)) + 0.03, z) for x, z in nib] + [(0, -0.085, 2.40), (0, 0.02, 2.40)], [(j, (j + 1) % 11, 22) for j in range(11)] + [(11 + (j + 1) % 11, 11 + j, 23) for j in range(11)] + [((j + 1) % 11, j, 11 + j, 11 + (j + 1) % 11) for j in range(11)], BR, lim=40); g += nb
    g += box(0.014, 0.014, 0.50, 0, GA).at(T(0, -0.062, 2.74), RX(-2.5)); g += button(0.034, 0.016, 8, GA, 0).at(T(0, -0.082, 2.46), FRONT)
    ml = aim(LA, (0, 1, 0), GR); parts.append(Part('A_Lance', g.at(ml), tuple(GR), 'A_ForearmR', 'free', (1, 0, 0), (-60, 60), '钢笔尖长枪，杆上串着一叠目录卡；原点在握把'))
    # 盾：一张巨大的索引卡
    c = np.array((1.86, -1.24, 1.90)); g = plate(rrect(1.06, 1.484, 0.05, 2), 0.05, 0.012, PR, side=PP, back=m('CovB'), rect=A.rect('shield')); g += plate(rrect(1.16, 1.584, 0.07, 2), 0.085, 0.018, BR, holes=[rrect(1.03, 1.454, 0.03, 1)])
    for sx in (-1, 1):
        for sz in (-1, 1): g += plate(cham_rect(0.22, 0.22, 0.06), 0.13, 0.018, BR).at(T(sx * 0.50, sz * 0.712, 0)); g += ellipsoid(0.034, 0.034, 0.026, 6, 4, GB).at(T(sx * 0.50, sz * 0.712, 0.068))
    g += plate([(-0.24, 0), (0.24, 0), (0.18, 0.16), (-0.18, 0.16)], 0.06, 0.012, m('CovD')).at(T(-0.20, 0.785, 0)); g += quad(0.27, 0.12, PR, A.rect('lb11'), 0.034).at(T(-0.20, 0.858, 0)); g += box(0.10, 1.2, 0.05, 0.012, BR).at(T(-0.14, 0, -0.045)); g += box(0.36, 0.09, 0.05, 0.012, BR).at(T(-0.20, 0, -0.10))
    g = g.at(T(*c), RZ(13), RX(2), FRONT); z26 = np.array((0, 0, 0.26)); g += tube([SR - z26, SR + z26], 0.045, 8, BR, 'round'); d = (c - SR) * 0.93
    for q in (-1, 1): g += tube([SR + z26 * 0.88 * q, SR + d + z26 * 0.88 * q], 0.038, 6, BR, None)
    parts.append(Part('A_Shield', g, tuple(SR), 'A_ForearmL', 'free', (0, 0, 1), (-40, 40), '索引卡盾牌「禁止外借」，原点在握把'))
    # 头：一本倒扣的书当头盔，黑洞洞的脸上两道烛火
    hv = np.array((0, -0.12, 3.24)); g = tube([(0, -0.02, 3.10), (0, -0.12, 3.34), (0, -0.22, 3.56)], 0.17, 9, DK, None) + ring_at([(0, -0.02, 3.18), (0, -0.16, 3.46)], 0.3, 0.175, 0.08, 10, BR) + ring_at([(0, -0.02, 3.18), (0, -0.16, 3.46)], 0.8, 0.175, 0.07, 10, BR); g += loft([[(x * w, y * d + yo, z) for x, y in circle(1, 14)] for z, w, d, yo in ((3.44, 0.14, 0.16, -0.36), (3.52, 0.27, 0.32, -0.33), (3.68, 0.39, 0.43, -0.29), (3.90, 0.45, 0.47, -0.26), (4.12, 0.42, 0.44, -0.24), (4.26, 0.26, 0.30, -0.22))], DK, lim=75)
    cov = [(0.88, -0.27), (0.83, -0.205), (0.42, -0.02), (0.0, 0.08), (-0.42, -0.02), (-0.83, -0.205), (-0.88, -0.27), (-0.83, -0.29), (-0.42, -0.095), (0.0, 0.0), (0.42, -0.095), (0.83, -0.29)]; pg = [(0.79, -0.285), (0.42, -0.105), (0.0, -0.01), (-0.42, -0.105), (-0.79, -0.285), (-0.76, -0.40), (-0.60, -0.385), (-0.30, -0.245), (0.0, -0.13), (0.30, -0.245), (0.60, -0.385), (0.76, -0.40)]
    g += plate(cov, 1.10, 0.014, COV[0]).at(T(0, -0.22, 4.34), RX(-7), FRONT); g += plate(pg, 1.02, 0.02, PP).at(T(0, -0.22, 4.34), RX(-7), FRONT)
    for sg in (-1, 1):
        for k in range(3): f = 0.3 + 0.2 * k; q = [(x, (1 - f) * a + f * b) for x, a, b in ((0.10, -0.04, -0.16), (0.30, -0.08, -0.24), (0.52, -0.16, -0.34), (0.72, -0.25, -0.385))]; g += strip([[(sg * x, z - 0.005, 0.516), (sg * x, z + 0.005, 0.516)] for x, z in (q if sg > 0 else q[::-1])], '#D9B99A', 0.006, one=True).at(T(0, -0.22, 4.34), RX(-7), FRONT)
        # 眼睛：两道往上挑的烛火，外圈橙、里面白热
        ey = np.array([(0.060, -0.070), (0.150, -0.105), (0.330, 0.015), (0.400, 0.150), (0.215, 0.085), (0.080, 0.020)]); c = ey.mean(0); g += plate([(x * sg, z) for x, z in ey], 0.16, 0.012, GA).at(T(0, -0.665, 3.86), RZ(9 * sg), FRONT); g += plate([(x * sg, z) for x, z in c + (ey - c) * 0.56], 0.05, 0, GB, open_back=True).at(T(0, -0.665, 3.86), RZ(9 * sg), FRONT, T(0, 0, 0.066))
        g += plate([(sg * x, z) for x, z in ((0.030, -0.11), (0.16, -0.155), (0.41, 0.0), (0.42, -0.14), (0.27, -0.30), (0.10, -0.40), (0.030, -0.40))], 0.12, 0.018, BR).at(T(0, -0.645, 3.86), RZ(7 * sg), RX(5), FRONT)  # 面甲
        for k in range(3): g += box(0.13, 0.03, 0.020, 0, DK, skip=('-z',)).at(T(0, -0.645, 3.86), RZ(7 * sg), RX(5), FRONT, T(0.15 * sg, -0.215 - 0.050 * k, 0.064), RZ(22 * sg))
        g += ellipsoid(0.10, 0.10, 0.10, 8, 5, BR).at(T(0.45 * sg, -0.22, 3.92)) + spike((0.47 * sg, -0.22, 3.92), (0.80 * sg, -0.02, 4.02), 0.065, 5, BR)
    g += tube([(0, -0.58, 4.388), (0, 0.38, 4.50)], 0.055, 8, BR, 'round'); g += plate([(0.050, 0.26), (-0.050, 0.26), (-0.040, -0.10), (0, -0.22), (0.040, -0.10)], 0.10, 0.016, BR).at(T(0, -0.735, 3.90), RX(3), FRONT)
    parts.append(Part('A_Head', g, tuple(hv), 'Body', 'turn', (0, 0, 1), (-32, 32), '倒扣的书当头盔'))
    for s, nn in ((1, 'L'), (-1, 'R')):
        pv = (0.24 * s, -0.52, 3.50); q = curve3([(0.20 * s, -0.46, 3.52), (0.52 * s, -0.66, 3.44), (0.66 * s, -0.94, 3.42), (0.52 * s, -1.22, 3.48), (0.20 * s, -1.36, 3.58)], 8); g = sweep(q, bev(0.11, 0.09, 0.028), BR, up=(0, 0, 1), scale=[1.15, 1.25, 1.2, 1.1, 1.0, 0.86, 0.70, 0.46, 0.12])
        for t in (3, 5): g += spike(q[t], q[t] + np.array((-0.17 * s, -0.02, 0.03)), 0.040, 5, BR)
        parts.append(Part(f'A_Mandible{nn}', g, pv, 'A_Head', 'turn', (0, 0, 1), (-35, 25) if s > 0 else (-25, 35), '大颚，咔嗒咔嗒地合'))
    HZ_ = 0.30; q = curve3([(0, -0.48, 4.20 + HZ_), (0, -0.85, 4.23 + HZ_), (0, -1.10, 4.44 + HZ_), (0, -1.12, 4.80 + HZ_)], 8); g = sweep(q, [(0.13 * math.cos(TAU * j / 8), 0.13 * math.sin(TAU * j / 8)) for j in range(8)], BR, up=(1, 0, 0), scale=[1.25, 1.15, 1.05, 0.98, 0.90, 0.84, 0.78, 0.72, 0.68], lim=60)
    for t in (0.18, 0.45, 0.72): g += ring_at(q, t, 0.135 - 0.03 * t, 0.075, 10, m('CovB') if t == 0.45 else WD, 1.22)
    for s in (-1, 1):
        u = lambda x, y, z: (x * s, y, z + HZ_); g += spike(u(0.02, -1.12, 4.76), u(0.50, -1.02, 5.28), 0.092, 7, BR, mid=u(0.34, -1.13, 4.84)); g += spike(u(0.26, -1.11, 4.93), u(0.14, -1.10, 5.22), 0.055, 6, BR); g += spike(u(0.38, -1.08, 5.03), u(0.68, -1.04, 5.06), 0.045, 5, BR)
    g += ellipsoid(0.066, 0.066, 0.066, 8, 5, GA).at(T(0, -1.17, 4.74 + HZ_)); parts.append(Part('A_Horn', g, (0, -0.52, 4.14 + HZ_), 'A_Head', 'turn', (1, 0, 0), (-25, 30), '独角仙的大角，角根挂在书脊上'))
    for s, k in ((1, 1), (-1, 2)):
        q = curve3([(0.10 * s, 0.26, 4.40), (0.14 * s, 0.56, 4.24), (0.19 * s, 0.67, 3.88), (0.16 * s, 0.62, 3.62), (0.21 * s, 0.70, 3.44)], 10); parts.append(Part(f'A_Ribbon{k}', ribbon(q, 0.13, (-1, 0, 0), RB, 0.016, g=lambda t: t), tuple(q[0]), 'A_Head', 'turn', (1, 0, 0), (-25, 25), '书签带，顶点色 G 是摆动量'))
    # 背上的翅膀：封面当鞘翅，五张索引页当后翅
    def leaf(s, a, L, w0, w1, y, lean, cup, r0=0.10, n=4, k=6, shape=None):
        a = math.radians(a); l = np.array((s * math.sin(a), 0, math.cos(a))); r = np.array((math.cos(a), 0, -s * math.sin(a))); PV = np.array((0.32 * s, 0, 3.02)); rows = []
        for i in range(n + 1):
            u = i / n - 0.5; row = []
            for j in range(k + 1): t = j / k; w = (w0 + (w1 - w0) * t) if shape is None else w1 * float(np.interp(t, shape[0], shape[1])); row.append(PV + l * (r0 + L * t) + r * u * w + np.array((0, y + lean * t + cup * (1 - 4 * u * u) * math.sin(math.pi * min(1, t + 0.15)) + 0.10 * math.sin(2.2 * t + a), 0)))
            rows.append(row)
        return rows
    el = ((0, 0.12, 0.35, 0.65, 0.86, 0.95, 1.0), (0.40, 0.70, 0.96, 1.0, 0.80, 0.58, 0.22))
    for s, nn in ((1, 'L'), (-1, 'R')):
        pv = (0.32 * s, 0.70, 3.02); rows = leaf(s, 24, 2.18, 0, 1.02, 0.66, 0.34, -0.13, n=5, k=8, shape=el); g = strip(rows, PR, 0.075, rect=A.rect('endp'), brect=A.rect('cover'), back=PR, edge=BR); g += lathe([(0, -0.16), (0.09, -0.15), (0.09, 0.15), (0, 0.16)], 9, BR).at(T(*pv))
        parts.append(Part(f'A_Elytra{nn}', g, pv, 'Body', 'free', (0, 1, 0), (-40, 40), '封面做的鞘翅，背面是烫金的「目录」，里面贴着借阅记录'))
        for k, (a, L, w1) in enumerate(((46, 2.16, 0.98), (63, 2.10, 0.98), (80, 1.98, 0.94), (97, 1.80, 0.88), (114, 1.56, 0.80))):
            rows = leaf(s, a, L, 0.42, w1, 0.71 + 0.045 * k, 0.30 - 0.03 * k, 0.09 if k % 2 else 0.05); parts.append(Part(f'A_Page{nn}{k + 1}', strip(rows, PR, 0.014, rect=A.rect(f'page{k % 2}'), brect=A.rect(f'page{(k + 1) % 2}'), back=PR, edge=GB, g=None).sway(lambda p: min(1.0, max(0.0, (math.dist((p[0], p[2]), (0.32 * s, 3.02)) - 0.5) / 1.8))), pv, 'Body', 'free', (0, 1, 0), (-60, 30) if s > 0 else (-30, 60), '索引页后翅，绕根部开合扇动'))
    body += box(0.98, 0.20, 0.24, 0.04, WD).at(T(0, 0.62, 3.02))
    # 中间一对小胳膊：盖章的、拿放大镜的
    for s, nn in ((1, 'L'), (-1, 'R')):
        SH = (0.98 * s, -0.48, 1.83); EL = (1.16 * s, -0.92, 1.42); HD = np.array((0.74 * s, -1.30, 1.40)); g = tube([SH, EL], 0.052, 7, BR, 'round') + tube([EL, HD], 0.044, 7, BR, 'round') + ellipsoid(0.085, 0.085, 0.085, 8, 5, DK).at(T(*EL)) + ellipsoid(0.095, 0.095, 0.095, 8, 5, DK).at(T(*SH))
        if s > 0:
            M = T(*HD) @ RY(-8) @ RX(8) @ FRONT; g += box(0.36, 0.36, 0.11, 0.018, '#D6263A').at(M, T(0, 0, 0.20)); g += quad(0.335, 0.335, PR, A.rect('stamp'), 0.2565).at(M); g += lathe([(0.06, -0.12), (0.085, -0.06), (0.045, 0.02), (0.06, 0.12), (0.10, 0.145)], 9, WD, cap1=False).at(M)
        else:
            M = T(*HD) @ RY(14) @ FRONT; g += arc(0.215, bev(0.050, 0.060, 0.014), 0, 360, 20, BR).at(M, T(0, 0.30, 0)); g += disc(0.196, 18, GL, None, 0.004).at(M, T(0, 0.30, 0)) + disc(0.196, 18, GL, None, 0.004).at(M, T(0, 0.30, 0), RY(180)); g += tube([(0, 0.095, 0), (0, -0.16, 0)], 0.036, 7, WD, 'round').at(M)
        parts.append(Part(f'A_SmallArm{nn}', g, SH, 'Body', 'free', (1, 0, 0), (-60, 60), '小胳膊：' + ('「逾期」章' if s > 0 else '放大镜')))
    atk = {'Body': (15, 0, -16, 0, -0.35, -0.02), 'A_Head': (-10, 0, 18), 'A_LegL': (-34, 0, 6), 'A_ShinL': (24, 0, 0), 'A_LegR': (22, 0, -6), 'A_ShinR': (18, 0, 0),
           'A_ElytraL': (0, -4, 0, 0, 0, 0.05), 'A_ElytraR': (0, 4, 0, 0, 0, 0.05), 'A_Ribbon1': (4, 0, -16), 'A_Ribbon2': (4, 0, -16), 'A_MandibleL': (0, 0, 22), 'A_MandibleR': (0, 0, -22), 'A_Horn': (8, 0, 0), 'A_SmallArmL': (-24, 0, 14), 'A_SmallArmR': (-20, 0, -18), 'A_PauldronL': (0, -12, 0), 'A_PauldronR': (0, 12, 0)}
    rig = Rig(parts, atk); W0 = np.array((-1.60, -0.10, 2.22)); r0 = GR - W0; l0 = SR - np.array((1.60, -0.10, 2.22))
    rig.aim('A_ArmR', (-0.44, -0.08, -0.64), (0, -1, 0), (-0.78, 0.10, -0.42), (0, -1, 0)).aim('A_ForearmR', r0, LA, (-0.62, -0.74, 0.02), (-0.86, -0.42, -0.28)).aim('A_Lance', LA, (0, -1, 0), (-0.83, -0.54, 0.12), (0, 0, 1))
    rig.aim('A_ArmL', (0.44, -0.08, -0.64), (0, -1, 0), (0.80, 0.12, -0.10), (0, -1, 0)).aim('A_ForearmL', l0, (0, 0, 1), (0.62, -0.66, 0.30), (-0.20, 0.25, 1)); rod = tuple(rig.world('A_ForearmL') @ Vector((0, 0, 1))); rig.aim('A_Shield', (0, 0, 1), (0, -1, 0), rod, (-0.34, -0.93, 0.10)); atk = rig.pose  # 盾绕着握杆转过来，把「禁止外借」亮给人看
    for i, q in enumerate((0.40, 0.18, 0.52, 0.50, 0.30, 0.14)): atk[f'A_Drawer{i + 1}'] = (0, 0, 0, 0, -q, 0)
    for s, nn in ((1, 'L'), (-1, 'R')):
        for k in range(5): atk[f'A_Page{nn}{k + 1}'] = (0, s * (5 * k - 12), 0)
    wind = {k: v for k, v in atk.items() if not k.startswith(('A_Drawer', 'A_Page'))}; wind.update({'Body': (-6, 0, 12, 0, 0.14, 0), 'A_Head': (4, 0, -10), 'A_Ribbon1': (0, 0, 8), 'A_Ribbon2': (0, 0, 8), 'A_LegL': (10, 0, 4), 'A_ShinL': (0, 0, 0), 'A_LegR': (-8, 0, -4), 'A_ShinR': (10, 0, 0), 'A_Horn': (-14, 0, 0)})
    wind = Rig(parts, wind).aim('A_Lance', LA, (0, -1, 0), (-0.22, 0.10, 0.97), (0, -1, 0)).pose  # 蓄力：胳膊先往外撑开，枪竖着，枪尾就不会扫到柜子
    far = index_far(A, m, COV); return Creature('boss_index', '目录守卫', parts, {'attack': atk, 'windup': wind}, ('#FF9A4D', '#FFE08A'), (12000, 25000), far=far, notes='出招走 windup → attack，收招原路返回，枪尾不扫到柜子', ink=0.013, ao=0.50, hero=dict(eye=(-4.4, -10.4, 1.7), look=(-0.15, -0.4, 2.75), lens=44), icon=dict(eye=(-1.8, -10.0, 3.0), look=(0, 0, 3.05), size=5.2, pose=None), lamps=[dict(pos=(0, -1.0, 3.6), color='#FF9A4D', range=5), dict(pos=(0, -1.1, 2.43), color='#FF2E86', range=5)])


def index_far(A, m, COV):
    PR, WD, BR = m('Print'), m('Wood'), m('Brass'); g = box(2.14, 1.16, 1.60, 0, WD).at(T(0, 0, 2.42)); g += box(1.3, 0.9, 0.52, 0, COV[3]).at(T(0, 0, 1.40)); g += gem(0.24, 0.37, 5, 0.22, ('M_CoreA', 'M_CoreB', 'M_CoreC')).at(T(0, -0.72, 2.43)); g += lathe([(0.58, 0), (0.50, 0.10), (0, 0.10)], 8, BR, cap0=False, orient=False).at(T(0, -0.58, 2.43), FRONT)
    g += plate([(0.72, -0.42), (0.72, -0.26), (0, 0.07), (-0.72, -0.26), (-0.72, -0.42), (0, -0.05)], 1.0, 0, COV[0]).at(T(0, -0.26, 4.04), FRONT); g += box(0.62, 0.66, 0.50, 0, m('Dark')).at(T(0, -0.26, 3.60)); g += tube([(0, -0.52, 4.06), (0, -1.1, 4.4), (0, -1.12, 4.85)], [0.15, 0.12, 0.08], 4, BR, 'flat')
    for s in (-1, 1):
        g += tube([(0, -1.12, 4.76), (0.46 * s, -1.02, 5.26)], [0.08, 0.02], 3, BR, None); g += box(0.62, 0.95, 0.62, 0, COV[2]).at(T(1.36 * s, 0, 3.10), RY(38 * s)); g += quad(0.20, 0.09, m('GlowA')).at(T(0.19 * s, -0.62, 3.62), RY(-26 * s), FRONT)
        g += tube([(0.5 * s, 0, 1.1), (0.8 * s, -0.24, 0.7), (0.86 * s, 0.0, 0.02)], 0.20, 4, COV[5], 'flat'); g += tube([(1.16 * s, 0, 2.86), (1.6 * s, -0.1, 2.22), (1.7 * s, -0.95, 1.95)], 0.16, 4, COV[4], 'flat')
        for a, L, w, k in ((24, 2.2, 0.9, 'endp'), (54, 2.2, 1.0, 'page0'), (80, 2.0, 0.95, 'page1'), (106, 1.7, 0.85, 'page0')): q = quad(w, L, PR, A.rect(k)).at(T(0.32 * s, 0.80, 3.02), RY(a * s), T(0, 0, 0.15 + L / 2), FRONT); g += q; g += quad(w, L, PR, A.rect('cover' if k == 'endp' else k)).at(T(0.32 * s, 0.82, 3.02), RY(a * s), T(0, 0, 0.15 + L / 2), BACK)
    LA = nrm((-0.20, -0.16, 1.0)); GR = np.array((-1.80, -1.0, 2.02)); g += tube([GR - LA * 1.3, GR + LA * 2.3, GR + LA * 3.0], [0.05, 0.10, 0.0], 3, BR, None); g += quad(1.16, 1.58, PR, A.rect('shield')).at(T(1.86, -1.24, 1.90), RZ(13), FRONT); g += quad(1.16, 1.58, COV[2]).at(T(1.86, -1.22, 1.90), RZ(13), BACK)
    return g


# ================================================================ 回收站 · 压缩巨兽
def arch(hw, top, bot, r, k=4):
    """倒 U 形的外沿（从右下往上绕到左下），给鲸头的壳用。"""
    P = [(hw, bot)] + [(hw - r + r * math.cos(a), top - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, k + 1)] + [(-hw + r + r * math.cos(a), top - r + r * math.sin(a)) for a in np.linspace(math.pi / 2, math.pi, k + 1)] + [(-hw, bot)]; return P


def ushell(o, i): return o + i[::-1]


def boss_compactor(A):
    m = mm('boss_compactor'); ST, SD, SL, BG, DK, HZ, PR, SN, GA, GB = (m(k) for k in ('Steel', 'SteelDark', 'SteelLight', 'Beige', 'Dark', 'Hazard', 'Print', 'Screen', 'GlowA', 'GlowB')); BIN = [m('Bin' + q) for q in 'ABCD']

    def ex(outline, y0, y1, b, mat, **k): return plate(outline, y1 - y0, b, mat, **k).at(T(0, (y0 + y1) / 2, 0), FRONT)

    def sec(w, h, zc, r, y, k=3): return [(x, y, z + zc) for x, z in rrect(w, h, r, k)]
    # ---- 头：一只压实箱，前端是黄黑警戒唇
    HW, TOP, BOT = 1.42, 3.30, 1.10; o, i = arch(HW, TOP, BOT, 0.66, 5), arch(1.12, 2.80, BOT, 0.20, 2)
    body = ex(ushell(o, i), -2.32, 0.52, 0.03, ST).paint(DK, lambda c: abs(c[0]) < 1.135 and c[2] < 2.82 and c[1] > -2.30)
    body += ex(ushell(arch(HW + 0.13, TOP + 0.13, BOT - 0.10, 0.74, 5), arch(1.05, 2.70, BOT - 0.10, 0.18, 2)), -2.66, -2.28, 0.055, HZ)
    for y in (-1.74, -1.16, -0.58, 0.0): body += ex(ushell(arch(HW + 0.085, TOP + 0.085, BOT + 0.05, 0.72, 5), arch(HW - 0.02, TOP - 0.02, BOT + 0.05, 0.65, 5)), y - 0.07, y + 0.07, 0.022, SL)
    body += ex(ushell(arch(HW + 0.10, TOP + 0.10, BOT - 0.04, 0.72, 5), arch(HW - 0.02, TOP - 0.02, BOT - 0.04, 0.65, 5)), 0.36, 0.58, 0.03, SD)
    for s in (-1, 1): body += box(0.17, 2.62, 0.13, 0.035, SL).at(T(s * (HW - 0.02), -0.98, BOT + 0.02)); body += box(0.030, 2.30, 0.030, 0, GA).at(T(s * (HW + 0.075), -0.98, BOT + 0.02))
    for y in (-1.45, -0.87, -0.29):
        for s in (-1, 1):
            for z in (1.42, 1.98, 2.50): body += disc(0.040, 6, SL, None, 0.0, 0.022).at(T(s * (HW + 0.002), y, z), RZ(90 * s), FRONT)
    # ---- 身子：三节伸缩套筒，节缝里透绿光
    segs = [((2.62, 2.10, 2.16, 0.62), (2.34, 1.92, 2.16, 0.58), 0.45, 1.16, ST), ((2.14, 1.74, 2.18, 0.52), (1.92, 1.58, 2.22, 0.48), 1.10, 1.76, SD), ((1.72, 1.42, 2.25, 0.42), (1.44, 1.20, 2.32, 0.36), 1.70, 2.33, ST)]
    for a, b, y0, y1, mt in segs:
        body += loft([sec(a[0] - 0.10, a[1] - 0.10, a[2], a[3], y0), sec(*a, y0 + 0.03), sec(a[0], a[1], a[2], a[3], y0 + 0.20), sec(a[0] - 0.05, a[1] - 0.05, a[2], a[3], y0 + 0.22), sec(b[0] - 0.03, b[1] - 0.03, b[2], b[3], y1 - 0.18), sec(b[0] + 0.06, b[1] + 0.06, b[2], b[3], y1 - 0.15), sec(b[0] + 0.06, b[1] + 0.06, b[2], b[3], y1 - 0.02), sec(b[0] - 0.05, b[1] - 0.05, b[2], b[3], y1)], mt, True, True, lim=55)
        q = sec(b[0] - 0.09, b[1] - 0.09, b[2], b[3] - 0.03, y1 - 0.02), sec(b[0] - 0.11, b[1] - 0.11, b[2] + 0.01, b[3] - 0.04, y1 + 0.055); body += loft(q, GA, False, True)
    # ---- 肚皮：旧电脑米黄的褶子，从下巴一直褶到身子底下
    def pleats(hw, zb, y, amp, zt=None, n=8, k=4, rr=None, dy=0.0):
        """朝上开口的船底形截面：底下 n 道鼓起的褶子，两侧收到 zt。"""
        R0 = rr or min(0.47, hw * 0.44); L0, L1 = hw - R0, math.pi / 2 * R0; tot = 2 * (L0 + L1); P = []
        for i in range(n * k + 1):
            q = -tot / 2 + tot * i / (n * k); sg = -1 if q < 0 else 1; q = abs(q); t = max(0.0, q - L0) / R0; x, z, nx, nz = min(q, L0) + R0 * math.sin(t), zb + R0 - R0 * math.cos(t), math.sin(t), -math.cos(t)
            u = amp * abs(math.sin(math.pi * i / k)) ** 0.75; P.append((sg * (x + nx * u), y, z + nz * u))
        return P + ([(hw * 0.86, y, zt), (-hw * 0.86, y, zt)] if zt else [(hw * 0.92, y + dy, zb + R0 - 0.05), (hw * 0.70, y + dy, zb + 0.13), (-hw * 0.70, y + dy, zb + 0.13), (-hw * 0.92, y + dy, zb + R0 - 0.05)])
    sac = [(1.02, 0.60, 0.16, 0.0, 1.10), (1.26, 0.33, 0.25, 0.035, 1.25), (1.31, 0.30, 0.42, 0.075, 1.38), (1.26, 0.44, 0.78, 0.075, 1.42), (1.10, 0.76, 1.16, 0.065, 1.50), (0.90, 1.08, 1.56, 0.05, 1.66), (0.70, 1.36, 1.95, 0.02, 1.90)]
    body += loft([pleats(hw, zb, y, am, zt) for hw, zb, y, am, zt in sac], BG, True, True, lim=38)
    # ---- 喉咙：弱点挂在伸出来的顶杆上，压板落下来之前会缩回去
    body += box(2.30, 0.10, 1.80, 0.02, DK).at(T(0, 0.36, 1.96)); cy, cz = -1.52, 1.60
    th = tube([(0, 0.50, cz), (0, -0.85, cz)], 0.30, 12, SD, None) + tube([(0, -0.80, cz), (0, cy + 0.12, cz)], 0.19, 12, SL, None) + ring_at([(0, -0.62, cz), (0, -0.90, cz)], 0.5, 0.30, 0.15, 12, HZ, 1.16); th += ring_at([(0, -0.05, cz), (0, -0.25, cz)], 0.5, 0.30, 0.10, 12, SL, 1.12)
    th += socket(0.58, SL, DK, GB, 26).at(T(0, cy, cz), FRONT) + lathe([(0.0, -0.26), (0.42, -0.22), (0.719, -0.06)], 26, SD, cap0=False, cap1=False).at(T(0, cy, cz), FRONT)
    for i in range(6): th += box(0.10, 0.10, 0.12, 0.02, HZ if i % 2 else SD).at(T(0, cy, cz), FRONT, RZ(60 * i + 30), T(0.745, 0, 0.03))
    # ---- 头顶：两只液压缸、排气口、管线
    for s in (-1, 1):
        x = 0.56 * s; body += lathe([(0.27, 0.0), (0.27, 0.07), (0.205, 0.09), (0.205, 0.62), (0.235, 0.64), (0.235, 0.74), (0.15, 0.78), (0, 0.78)], 14, SL, cap0=False).at(T(x, -1.45, TOP - 0.02)); body += lathe([(0.212, 0.30), (0.222, 0.32), (0.222, 0.38), (0.212, 0.40)], 14, GB, cap0=False, cap1=False).at(T(x, -1.45, TOP - 0.02))
        q = curve3([(x, -1.27, TOP + 0.50), (x * 1.1, -0.95, TOP + 0.62), (x * 1.5, -0.55, TOP + 0.30), (x * 1.9, -0.10, TOP - 0.02), (x * 2.0, 0.60, TOP - 0.42)], 9); body += tube(q, 0.052, 6, DK, None)
    body += lathe([(0.44, 0.0), (0.42, 0.10), (0.33, 0.14), (0.33, 0.52), (0.40, 0.58), (0.43, 0.70), (0.35, 0.72), (0.28, 0.50), (0, 0.44)], 16, SD, cap0=False).at(T(0, 0.08, TOP + 0.04)); body += lathe([(0.337, 0.24), (0.352, 0.26), (0.352, 0.40), (0.337, 0.42)], 16, HZ, cap0=False, cap1=False).at(T(0, 0.08, TOP + 0.04)); body += lathe([(0.30, 0.0), (0, 0.02)], 14, GA, cap0=False).at(T(0, 0.08, TOP + 0.53))

    def crt(w, h, d, scr, case, mat=SN, ant=False):
        """老显像管显示器，屏幕朝 +w，中心在机壳正中。"""
        g = plate(rrect(w, h, 0.07, 2), 0.13, 0.022, case, holes=[rrect(w * 0.80, h * 0.74, 0.05, 2)], open_back=True).at(T(0, 0, d / 2 - 0.065)); sc_ = screen(w * 0.82, h * 0.76, 0.05, 0.045, mat, A.rect(scr)).at(T(0, 0.012 * h, d / 2 - 0.085)); g += sc_
        def r(k, z, kk): return [(x * k, y * kk, z) for x, y in rrect(w, h, 0.07, 2)]
        g += loft([r(1.0, d / 2 - 0.13, 1.0), r(0.96, d / 2 - 0.30 * d, 0.96), r(0.62, -d / 2 + 0.10, 0.66), r(0.58, -d / 2, 0.62)][::-1], case, True, False, lim=45)
        for k in range(2): g += button(0.022, 0.020, 7, GB if k else DK, 0).at(T(w * (0.30 + 0.08 * k), -h * 0.435, d / 2 - 0.002))
        for k in range(4): g += box(0.055, 0.016, 0.012, 0, DK, skip=('-z',)).at(T(-w * 0.36 + 0.075 * k, -h * 0.435, d / 2 + 0.004))
        if ant:
            for s in (-1, 1): g += tube([(0, h * 0.42, 0), (0.17 * s, h / 2 + 0.34, -0.03)], 0.012, 4, SL, None) + ellipsoid(0.028, 0.028, 0.028, 6, 4, GB).at(T(0.17 * s, h / 2 + 0.35, -0.03))
        return g
    # ---- 藤壶一样长在身上的旧显示器、键盘、铭牌
    body += crt(0.66, 0.54, 0.52, 'nosig', BG, ant=True).at(T(-0.86, -0.50, TOP + 0.20), RZ(-26), RY(-10), FRONT); body += crt(0.54, 0.45, 0.44, 'sad', BG).at(T(0.92, -0.62, TOP + 0.10), RZ(30), RY(12), FRONT); body += crt(0.46, 0.38, 0.38, 'bars', SL).at(T(-1.16, 0.95, 2.86), RZ(-64), RY(-10), FRONT); body += crt(0.44, 0.36, 0.36, 'nosig', BG).at(T(0.86, 1.42, 3.02), RZ(118), RY(8), FRONT)
    body += plate(rrect(0.78, 0.30, 0.03, 1), 0.05, 0.012, PR, side=BG, rect=A.rect('keys')).at(T(0.10, -0.62, TOP + 0.075), RZ(-13))
    for s in (-1, 1):
        M = RZ(90 * s) @ FRONT; body += plate(rrect(0.96, 0.377, 0.03, 1), 0.035, 0.008, PR, side=DK, rect=A.rect('plate'), open_back=True).at(T(s * (HW + 0.012), -0.87, 1.52), M); body += plate(rrect(0.43, 0.403, 0.03, 1), 0.035, 0.008, PR, side='#E2433C', rect=A.rect('warn'), open_back=True).at(T(s * (HW + 0.012), -1.45, 2.30), M)
        body += plate(circle(0.19, 14), 0.07, 0.012, PR, side=SL, rect=A.rect('gauge'), open_back=True).at(T(s * (HW + 0.02), -0.29, 2.34), M)
        for k in range(4): body += box(0.40, 0.045, 0.05, 0.010, DK, skip=('-z',)).at(T(s * (HW + 0.004), -0.29, 1.74 + 0.085 * k), M, RX(25))
        for k in range(4): body += tube([(s * (HW - 0.02), -0.70, 1.92 + 0.21 * k), (s * (HW + 0.10), -0.70, 1.92 + 0.21 * k), (s * (HW + 0.10), -1.04, 1.92 + 0.21 * k), (s * (HW - 0.02), -1.04, 1.92 + 0.21 * k)], 0.020, 4, GB if k == 3 else SL, None)
        body += plate(rrect(0.62, 0.248, 0.03, 1), 0.22, 0.010, PR, side=BG, rect=A.rect('no07'), open_back=True).at(T(s * 1.245, 0.80, 2.24), M)
    parts = [Part('Body', body, note='压实箱脑袋和伸缩套筒身子'), Part('A_Throat', th, (0, 0.36, cz), 'Body', 'slide', (0, 1, 0), (0, 1.3), '喉咙里的顶杆，托着弱点；张嘴时伸出来，压板落下前要先缩到底，不然会被压穿')]; weak(parts, (0, cy - 0.10, cz), 0.86, 'A_Throat')
    # ---- 下颌：料斗，铰链在喉咙下面；静止时半张
    hg = np.array((0, 0.10, 1.10)); jo = [(1.34, 1.06)] + [(1.34 - 0.46 + 0.46 * math.cos(a), 0.34 + 0.46 + 0.46 * math.sin(a)) for a in np.linspace(0, -math.pi / 2, 5)] + [(-1.34 + 0.46 + 0.46 * math.cos(a), 0.34 + 0.46 + 0.46 * math.sin(a)) for a in np.linspace(-math.pi / 2, -math.pi, 5)] + [(-1.34, 1.06)]; ji = [(1.10, 1.06)] + [(1.10 - 0.2 + 0.2 * math.cos(a), 0.58 + 0.2 + 0.2 * math.sin(a)) for a in np.linspace(0, -math.pi / 2, 3)] + [(-1.10 + 0.2 + 0.2 * math.cos(a), 0.58 + 0.2 + 0.2 * math.sin(a)) for a in np.linspace(-math.pi / 2, -math.pi, 3)] + [(-1.10, 1.06)]
    g = ex(ushell(jo, ji), -2.42, 0.06, 0.03, SD).paint(DK, lambda c: abs(c[0]) < 1.115 and c[2] > 0.565 and c[1] > -2.40)
    cor = lambda hw, bot, r, n: [(hw, 1.11)] + [(hw - r + r * math.cos(a), bot + r + r * math.sin(a)) for a in np.linspace(0, -math.pi / 2, n)] + [(-hw + r + r * math.cos(a), bot + r + r * math.sin(a)) for a in np.linspace(-math.pi / 2, -math.pi, n)] + [(-hw, 1.11)]; g += ex(ushell(cor(1.45, 0.64, 0.30, 4), cor(1.03, 0.965, 0.08, 2)), -2.76, -2.38, 0.05, HZ); g += box(2.06, 0.14, 1.0 - 0.56, 0.03, DK).at(T(0, 0.0, 0.80))
    g += loft([pleats(hw, zb, y, am, rr=rr, dy=max(0.0, min(0.18, -1.0 - y))) for hw, zb, y, am, rr in ((1.27, 0.70, -2.62, 0.0, 0.26), (1.32, 0.56, -2.67, 0.045, 0.32), (1.36, 0.43, -2.61, 0.085, 0.40), (1.38, 0.33, -2.44, 0.10, 0.47), (1.38, 0.29, -2.10, 0.10, 0.47), (1.36, 0.31, -1.0, 0.09, 0.47), (1.35, 0.33, 0.07, 0.07, 0.47))], BG, True, True, lim=38)
    for k in range(7): g += box(2.06, 0.10, 0.07, 0.012, SL, skip=('-z',)).at(T(0, -2.14 + 0.31 * k, 0.60))
    for k in range(6): x = -0.80 + 0.32 * k; g += box(0.23, 0.18, 0.34, 0.03, SL, skip=('-z',), k=0.58).at(T(x, -2.54, 1.12 + (0.02 if k in (0, 5) else 0)))
    for s in (-1, 1):
        for k in range(4): g += box(0.16, 0.24, 0.26 - 0.03 * k, 0.025, SL, skip=('-z',), k=0.58).at(T(1.22 * s, -2.10 + 0.46 * k, 1.18 - 0.012 * k))
        g += lathe([(0.24, 0), (0.24, 0.14), (0.19, 0.19), (0, 0.19)], 14, SL, orient=False).at(T(1.26 * s, 0.02, 0.94), RY(90 * s)); g += lathe([(0.12, 0.188), (0.10, 0.215), (0, 0.215)], 10, GB, cap0=False, orient=False).at(T(1.26 * s, 0.02, 0.94), RY(90 * s))
    parts.append(Part('A_Jaw', g.at(T(*hg), RX(11), T(*-hg)), tuple(hg), 'Body', 'turn', (1, 0, 0), (-11, 24), '下颌料斗，铰链在喉咙下；-11 度合上，再往下是全张'))
    # ---- 上颚：压板和两根活塞杆
    pz = 2.61; g = box(2.12, 1.72, 0.18, 0.03, SL).at(T(0, -1.62, pz)); g += box(2.14, 0.07, 0.24, 0.015, HZ).at(T(0, -2.50, pz))
    for a in range(4):
        for b in range(3): g += box(0.40, 0.42, 0.17, 0.02, ST, skip=('+z',), k=1.0).at(T(-0.78 + 0.52 * a, -2.10 + 0.52 * b, pz - 0.16), SC(1, 1, 1))
    for k in range(6): g += box(0.23, 0.15, 0.26, 0.028, SL, skip=('-z',), k=0.55).at(T(-0.86 + 0.344 * k, -2.42, pz - 0.20), RX(180))
    for s in (-1, 1): g += tube([(0.56 * s, -1.45, pz + 0.05), (0.56 * s, -1.45, pz + 1.40)], 0.115, 12, SL, None)
    g += box(1.86, 0.03, 0.035, 0, GA).at(T(0, -2.545, pz + 0.01)); parts.append(Part('A_PressTop', g, (0, -1.62, pz), 'Body', 'slide', (0, 0, -1), (0, 1.15), '上颚压板，往下砸；砸之前先把 A_Throat 缩到底。活塞杆藏在头顶的液压缸里'))
    # ---- 眼睛：两台显示器，压着铁眉毛
    for s, n in ((1, 'L'), (-1, 'R')):
        pv = np.array((1.80 * s, -2.30, 3.02)); M = T(*pv) @ RZ(17 * s) @ RX(5) @ RY(-6 * s); g = crt(1.16, 0.94, 0.80, 'eye' + n, BG).at(M, FRONT); g += box(1.36, 0.52, 0.15, 0.035, SD).at(M, T(0, -0.32, 0.545), RY(13 * s), RX(9)); g += box(1.20, 0.05, 0.050, 0, GB).at(M, T(0, -0.585, 0.505), RY(13 * s), RX(9))
        g += box(0.70, 0.40, 0.12, 0.03, SD).at(M, T(0, 0.02, -0.52)); g += tube([(1.62 * s, -2.06, 2.62), (1.26 * s, -1.70, 2.36)], 0.17, 9, DK, None); parts.append(Part(f'A_Eye{n}', g, tuple(pv), 'Body', 'free', (0, 0, 1), (-25, 18) if s > 0 else (-18, 25), '显像管眼睛，跟着玩家转'))
    # ---- 尾巴：三只分类垃圾桶一只套一只，盖子掀着当背鳍

    def bin_(w0, h0, w1, h1, L, mt, lab, lid=True):
        """垃圾桶：桶口在 z = 0，桶底朝 +Z，局部 +Y 朝上。"""
        def r(w, h, z, k=2): return [(x, y, z) for x, y in rrect(w, h, min(w, h) * 0.20, k)]
        g = loft([r(w0 - 0.16, h0 - 0.16, 0.02), r(w0 + 0.05, h0 + 0.05, -0.02), r(w0 + 0.10, h0 + 0.10, 0.02), r(w0 + 0.10, h0 + 0.10, 0.12), r(w0, h0, 0.15), r(w1 + 0.03, h1 + 0.03, L - 0.10), r(w1 - 0.05, h1 - 0.05, L)], mt, True, True, lim=50).paint(DK, lambda c: c[2] < 0.021 and abs(c[0]) + abs(c[1]) < 0.01)
        for s in (-1, 1):
            g += plate(rrect(0.42 * h0, 0.42 * h0, 0.03, 1), 0.030, 0.006, PR, side='#FFFFFF', rect=A.rect(lab), open_back=True).at(T(s * ((w0 + w1) / 4 + 0.022), 0.02, L * 0.52), RY(math.degrees(math.atan2(w0 - w1, 2 * L)) * -s), RZ(0), Matrix(((0, 0, s, 0), (0, 1, 0, 0), (-s, 0, 0, 0), (0, 0, 0, 1))))
            g += lathe([(0.0, -0.06), (0.13, -0.06), (0.17, -0.035), (0.17, 0.035), (0.13, 0.06), (0, 0.06)], 12, DK).at(T(s * (w1 / 2 + 0.05), -h1 * 0.36, L - 0.10), RY(90)); g += button(0.075, 0.02, 8, GB, 0).at(T(s * (w1 / 2 + 0.108), -h1 * 0.36, L - 0.10), RY(90 * s))
        for x in (-0.26, 0.26): g += tube([(x * w0, h0 / 2 + 0.02, 0.18), (x * (w0 + w1) / 2, (h0 + h1) / 4 + 0.03, L * 0.55), (x * w1, h1 / 2 + 0.0, L - 0.12)], 0.035, 5, mt, None)
        if lid:
            P = [(0.40 * w0, 0), (0.44 * w0, 0.14 * h0), (0.34 * w0, 0.62 * h0), (0.20 * w0, 0.80 * h0), (-0.20 * w0, 0.80 * h0), (-0.34 * w0, 0.62 * h0), (-0.44 * w0, 0.14 * h0), (-0.40 * w0, 0)]
            g += (plate(P, 0.08, 0.02, mt) + plate([(x * 0.70, 0.10 * h0 + y * 0.72) for x, y in P], 0.03, 0.01, SL, open_back=True).at(T(0, 0, 0.05)) + tube([(-0.40 * w0, 0, 0), (0.40 * w0, 0, 0)], 0.055, 7, DK, 'round')).at(T(0, h0 / 2 + 0.09, 0.05), RX(-10), RY(180))
        return g
    pv = np.array((0, 2.22, 2.32)); prev = 'Body'
    for k, (dm, L, pitch, mt, lab) in enumerate((((1.56, 1.36, 1.24, 1.10), 1.02, 10, BIN[0], 'bin0'), ((1.30, 1.16, 1.00, 0.90), 0.90, 24, BIN[1], 'bin1'), ((1.04, 0.94, 0.78, 0.72), 0.76, 40, BIN[2], 'bin2'))):
        d = np.array((0, math.cos(math.radians(pitch)), math.sin(math.radians(pitch)))); g = bin_(*dm, L, mt, lab).at(aim(d, (0, 0, 1), pv)); parts.append(Part(f'A_Tail{k + 1}', g, tuple(pv), prev, 'free', (1, 0, 0), (-28, 28), ('可回收物', '厨余垃圾', '有害垃圾')[k] + '桶，一节尾巴')); prev = f'A_Tail{k + 1}'; pv = pv + d * (L - 0.10)
    # ---- 尾鳍：两只回收箭头
    g = lathe([(0.0, -0.13), (0.26, -0.10), (0.30, 0.0), (0.26, 0.10), (0.0, 0.13)], 14, BIN[3]) + lathe([(0.12, 0.125), (0.10, 0.15), (0, 0.15)], 10, GB, cap0=False) + lathe([(0.12, 0.125), (0.10, 0.15), (0, 0.15)], 10, GB, cap0=False).at(RX(180))
    c = smooth2d([(0.05, 0.10), (0.42, 0.46), (0.98, 0.60), (1.42, 0.40)], 4, False); n0 = len(c); lft, rgt = [], []
    for j, q in enumerate(c): a = np.array(c[max(0, j - 1)]); b = np.array(c[min(n0 - 1, j + 1)]); t = nrm(b - a); w = 0.18 + 0.05 * math.sin(math.pi * j / (n0 - 1)); lft.append(tuple(np.array(q) + w * np.array((-t[1], t[0])))); rgt.append(tuple(np.array(q) - w * np.array((-t[1], t[0]))))
    t = nrm(np.array(c[-1]) - np.array(c[-2])); nn = np.array((-t[1], t[0])); e = np.array(c[-1]); hd = [tuple(e + nn * 0.42 - t * 0.10), tuple(e + t * 0.62), tuple(e - nn * 0.42 - t * 0.10)]; arrow = rgt + hd[::-1] + lft[::-1]
    lobe = plate(arrow, 0.15, 0.035, BIN[3], back=BIN[3]); lobe += strip([[(q[0] - 0.02 * nx, q[1] - 0.02 * ny, 0.084), (q[0] + 0.02 * nx, q[1] + 0.02 * ny, 0.084)] for q, (nx, ny) in zip(c, [(-nrm(np.array(c[min(n0 - 1, j + 1)]) - np.array(c[max(0, j - 1)]))[1], nrm(np.array(c[min(n0 - 1, j + 1)]) - np.array(c[max(0, j - 1)]))[0]) for j in range(n0)])], GA, 0.014, one=True)
    g += lobe + lobe.mirror(); M = aim((0, 0.94, -0.34), (0, 0.5, 1), pv + np.array((0, 0.10, 0.06))); parts.append(Part('A_Fluke', g.at(M), tuple(pv), 'A_Tail3', 'turn', (1, 0, 0), (-40, 40), '两只回收箭头拼的尾鳍'))
    # ---- 胸鳍：桶盖叠成的鳍，根上一只轮子
    for s, n in ((1, 'L'), (-1, 'R')):
        pv = np.array((1.46 * s, -0.28, 1.02)); X = nrm((0.84 * s, 0.34, -0.42)); Z = nrm(np.cross(X, (0, 1, 0)) * s); Y = np.cross(Z, X); g = Geo(); P = smooth2d([(0.10, -0.34), (0.70, -0.46), (1.25, -0.34), (1.72, 0.10), (1.30, 0.26), (0.70, 0.34), (0.10, 0.34)], 3)
        g += plate(P, 0.12, 0.032, BIN[3]); g += plate([(x * 0.74 + 0.06, y * 0.80) for x, y in P], 0.10, 0.028, SL).at(T(0, 0, 0.075)); g += plate([(x * 0.46 + 0.08, y * 0.62) for x, y in P], 0.10, 0.028, BIN[3]).at(T(0, 0, 0.135))
        for k in range(3): g += tube([(0.35 + 0.22 * k, -0.30 + 0.03 * k, 0.066), (0.95 + 0.20 * k, 0.02 + 0.03 * k, 0.066)], 0.018, 4, GA, None).at(T(0.10, 0, 0.0)) if k else Geo()
        g = g.at(frame(X, Y, Z, pv)); w = lathe([(0.0, -0.13), (0.27, -0.13), (0.35, -0.08), (0.35, 0.08), (0.27, 0.13), (0.0, 0.13)], 18, DK) + lathe([(0.20, 0.13), (0.18, 0.165), (0.0, 0.165)], 12, SL, cap0=False) + lathe([(0.08, 0.166), (0.06, 0.185), (0, 0.185)], 8, GB, cap0=False)
        g += w.at(T(*(pv + np.array((0.06 * s, 0, 0)))), RY(90 * s)); parts.append(Part(f'A_Fin{n}', g, tuple(pv), 'Body', 'free', (0, 1, 0), (-45, 45), '桶盖叠的胸鳍，根上是轮子'))
    # ---- 压块、警示灯
    for k, (p, r) in enumerate((((-0.10, 0.12, TOP + 0.80), (18, 24, 30)), ((0.52, 0.02, TOP + 0.20), (4, 0, 24)), ((-0.36, -2.02, 0.385), (11, 0, -20)), ((0.40, -1.72, 0.425), (11, 0, 30)))):
        g = crate(0.42 - 0.03 * k, 0.028, PR, DK, [A.rect(f'junk{(q + k) % 3}') for q in range(6)]); parts.append(Part(f'A_Cube{k + 1}', g.at(T(*p), RX(r[0]), RY(r[1]), RZ(r[2])), p, 'A_Jaw' if k > 1 else 'Body', 'free', (0, 0, 1), (0, 360), '压好的垃圾块，从排气口喷出来砸人'))
    p = (0, -2.12, TOP + 0.05); g = lathe([(0.17, 0), (0.17, 0.07), (0.13, 0.09)], 12, DK, cap0=False) + lathe([(0.125, 0.09), (0.125, 0.20), (0.09, 0.27), (0, 0.29)], 12, GB, cap0=False) + box(0.03, 0.26, 0.10, 0.008, SL).at(T(0, 0, 0.15)); parts.append(Part('A_Beacon', g.at(T(*p)), p, 'Body', 'turn', (0, 0, 1), (0, 360), '警示灯，开压之前先闪'))
    atk = {'Body': (-9, 0, -7, 0, -0.3, 0.15), 'A_Jaw': (19, 0, 0), 'A_PressTop': (0, 0, 0, 0, 0, 0.02), 'A_Throat': (0, 0, 0, 0, -0.10, 0), 'A_CoreRing': (0, 45, 0), 'A_EyeL': (6, 0, -8), 'A_EyeR': (6, 0, 8), 'A_Tail1': (16, 0, 10), 'A_Tail2': (18, 0, 14), 'A_Tail3': (14, 0, 12), 'A_Fluke': (-26, 0, 0), 'A_FinL': (0, -34, -10), 'A_FinR': (0, 34, 10), 'A_Cube1': (40, 30, 0, -0.25, -0.2, 0.85), 'A_Cube2': (30, 60, 20, 0.45, -0.3, 1.0), 'A_Cube3': (0, 0, 20, 0.05, -0.2, 0.25), 'A_Cube4': (20, 10, 0, 0.1, -0.35, 0.35)}
    slam = {'A_Throat': (0, 0, 0, 0, 1.3, 0), 'A_PressTop': (0, 0, 0, 0, 0, -1.15), 'A_Jaw': (-11, 0, 0)}; gulp = {'Body': (-5, 0, 0, 0, 0.2, 0.06), 'A_Throat': (0, 0, 0, 0, 1.3, 0), 'A_Jaw': (19, 0, 0)}  # 先张嘴缩喉咙，再合嘴砸到底
    far = compactor_far(A, m, BIN); return Creature('boss_compactor', '压缩巨兽', parts, {'attack': atk, 'gulp': gulp, 'slam': slam}, ('#7CFF9B', '#FFB52E'), (12000, 25000), far=far, hover=0.35, notes='砸人走 gulp → slam；收回时压板先抬起来，A_Throat 再伸出来', ink=0.013, ao=0.55, hero=dict(eye=(-6.4, -10.4, 1.2), look=(0.2, 0.1, 2.15), lens=43), icon=dict(view=(-3.9, -10.0, 1.5), pose=None), collider='box', lamps=[dict(pos=(0, -2.0, 1.8), color='#FF2E86', range=5), dict(pos=(0, -2.9, 2.6), color='#7CFF9B', range=6)])


def compactor_far(A, m, BIN):
    ST, SD, HZ, SN, BG, SL = m('Steel'), m('SteelDark'), m('Hazard'), m('Screen'), m('Beige'), m('SteelLight'); f = lambda P, y0, y1, mt, **k: plate(P, y1 - y0, 0, mt, **k).at(T(0, (y0 + y1) / 2, 0), FRONT)
    g = Geo()
    for P, sg in ((arch(1.46, 3.34, 1.05, 0.6, 1), 1), (arch(1.10, 2.75, 1.05, 0.2, 1), -1)):
        q = loft([[(x, y, z) for x, z in P[::sg]] for y in (0.5, -2.4)], ST, False, False, orient=False, wrap=False, lim=30); g += q
    g += f(ushell(arch(1.55, 3.43, 1.0, 0.7, 1), arch(1.05, 2.70, 1.0, 0.18, 1)), -2.66, -2.40, HZ, open_back=True); g += quad(2.3, 1.8, m('Dark')).at(T(0, 0.25, 1.9), FRONT)
    g += gem(0.30, 0.45, 4, 0.22, ('M_CoreA', 'M_CoreB', 'M_CoreC')).at(T(0, -1.72, 1.60)); g += lathe([(0.72, 0), (0.64, 0.1), (0, 0.1)], 5, SL, cap0=False, orient=False).at(T(0, -1.52, 1.60), FRONT)
    g += loft([[(x, y, z + zc) for x, z in rrect(w, h, 0.4, 1)] for w, h, zc, y in ((2.6, 2.1, 2.16, 0.4), (1.6, 1.35, 2.3, 2.3))], ST, False, True); hg = T(0, 0.10, 1.10) @ RX(11) @ T(0, -0.10, -1.10)
    g += (box(2.76, 2.5, 0.36, 0, BG).at(T(0, -1.20, 0.43)) + box(2.8, 0.34, 0.74, 0, HZ).at(T(0, -2.56, 0.70)) + box(0.24, 2.3, 0.50, 0, SD, skip=('-z',)).at(T(1.22, -1.25, 0.84)) + box(0.24, 2.3, 0.50, 0, SD, skip=('-z',)).at(T(-1.22, -1.25, 0.84))).at(hg); g += loft([[(-w, y, z0), (w, y, z0), (w, y, 1.3), (-w, y, 1.3)] for w, y, z0 in ((1.25, 0.1, 0.30), (0.75, 1.7, 1.2))], BG, False, False); g += box(2.1, 1.7, 0.34, 0, SL, skip=('+z',)).at(T(0, -1.62, 2.52))
    for s, n in ((1, 'L'), (-1, 'R')):
        M = T(1.80 * s, -2.30, 3.02) @ RZ(17 * s) @ RY(-6 * s); g += box(1.16, 0.78, 0.94, 0, BG).at(M); g += quad(0.95, 0.72, SN, A.rect('eye' + n), 0.395).at(M, FRONT); g += box(1.36, 0.52, 0.15, 0, SD, skip=('-z',)).at(M, T(0, -0.32, 0.545), RY(13 * s))
        X = nrm((0.84 * s, 0.34, -0.42)); p = np.array((1.46 * s, -0.28, 1.02)); Y = np.array((0, 0.45, 0)); q = [p - Y, p + X * 1.2 - Y, p + X * 1.72, p + X * 1.0 + Y, p + Y]; g += Geo().add(q + q, [(0, 1, 2, 3, 4)[::s], (9, 8, 7, 6, 5)[::s]], BIN[3], lim=0); g += lathe([(0.21, 0), (0.21, 0.75)], 4, SL, cap0=False).at(T(0.56 * s, -1.45, 3.28))
    p = np.array((0, 2.22, 2.32))
    for k, (w0, w1, L, a) in enumerate(((1.6, 1.24, 1.02, 10), (1.34, 1.0, 0.9, 24), (1.08, 0.78, 0.76, 40))): d = np.array((0, math.cos(math.radians(a)), math.sin(math.radians(a)))); g += tube([p, p + d * L], [w0 * 0.66, w1 * 0.66], 4, BIN[k], 'flat', a0=math.pi / 4, caps=(False, True)); p = p + d * (L - 0.1)
    for s in (-1, 1): q = [(0, -0.1, 0), (0.9 * s, 0.35, 0), (1.0 * s, 0.05, 0), (1.9 * s, 0.5, 0), (1.1 * s, 0.95, 0), (0, 0.3, 0)]; g += Geo().add(q + q, [tuple(range(6)), tuple(range(6, 12))[::-1]], BIN[3], lim=0).at(aim((0, 0.94, -0.34), (0, 0.5, 1), p + np.array((0, 0.1, 0.06))))
    return g


# ================================================================ 全城稀有精英 · 死循环
def elite_loop(A):
    m = mm('elite_loop'); PL, PD, ED, DK, TO, PR, GA, GB = (m(k) for k in ('Plate', 'PlateDark', 'Edge', 'Dark', 'Tooth', 'Print', 'GlowA', 'GlowB')); rnd = random.Random(202)
    Z0, R = 2.42, 1.72; PH, SPAN, N, PLT = 119.0, 343.0, 24, {4: 0, 8: 1, 12: 2, 16: 3}  # 脖子的角度、身子绕过的角度、节数；从脖子往尾巴走是逆时针
    kw = ((0, 0.07, 0.16, 0.38, 0.62, 0.80, 0.93, 1.0), (0.37, 0.41, 0.45, 0.44, 0.355, 0.255, 0.170, 0.075)); wid = lambda q: float(np.interp(q, *kw))

    def F(ph, r=0.0, y=0.0):
        """环上的局部坐标：+X 朝蛇头方向（顺时针），+Y 朝外，+Z 朝正面。"""
        a = math.radians(ph); return frame((math.sin(a), 0, -math.cos(a)), (math.cos(a), 0, math.sin(a)), (0, -1, 0), ((R + r) * math.cos(a), y, Z0 + (R + r) * math.sin(a)))
    sp = np.array([wid((i + 0.5) / N) ** 0.55 for i in range(N)]); edge = PH + SPAN * np.concatenate([[0], np.cumsum(sp / sp.sum())])

    def pt(ph, r, y): a = math.radians(ph); return ((R + r) * math.cos(a), y, Z0 + (R + r) * math.sin(a))
    VK = 0.62
    def ring(q, w, k, front):
        """一圈截面：十个点，尖端往前推成箭头形。front 是这一圈的角度。"""
        d = 0.74 * w * k; ww = w * k; pr = ((0, -d), (0.52, -0.90 * d), (1.0, -0.34 * d), (1.0, 0.34 * d), (0.52, 0.90 * d), (0, d), (-0.52, 0.90 * d), (-1.0, 0.34 * d), (-1.0, -0.34 * d), (-0.52, -0.90 * d))
        return [pt(front - math.degrees(VK * w * (1 - abs(r)) / R), r * ww, y) for r, y in pr][::-1]
    parts = []; segs = []
    for i in range(N):
        a0, a1 = edge[i], edge[i + 1]; D = a1 - a0; w = wid((i + 0.5) / N); wb, wf = wid((i + 1) / N), wid(i / N); mt = PL if i % 2 == 0 else PD
        sh = lambda t: a1 - D * t  # t = 0 尾侧，t = 1 头侧
        wl = lambda t: wb + (wf - wb) * t
        rg = [ring(0, wl(0), 0.80, sh(-0.16)), ring(0, wl(0.1), 0.92, sh(0.06)), ring(0, wl(0.55), 1.0, sh(0.55)), ring(0, wl(0.95), 1.10, sh(0.93)), ring(0, wl(1.0), 1.12, sh(1.0)), ring(0, wl(1.0), 1.02, sh(1.045)), ring(0, wl(1.0), 0.72, sh(0.98))]
        mats = [mt] * 30 + [ED] * 20 + [DK] * 10; g = loft(rg, mats, False, False, orient=False, lim=34)
        fl = [[pt(sh(t), 0.64 * wl(t) * math.cos(TAU * j / 8), 0.50 * wl(t) * math.sin(TAU * j / 8)) for j in range(8)] for t in (-0.32, 0.5, 1.30)]; g += loft(fl, DK, False, False, orient=False, lim=80).flip()
        # 两面的箭头光线
        for sg in (-1, 1):
            for t0, t1, gm, lim_ in ((0.70, 0.86, GA, 1.0), (0.26, 0.36, GB, 0.52)):
                if gm == GB and (i in PLT or i > 18): continue
                rows = []
                for r, dk in ((-1.0, 0.34), (-0.52, 0.90), (0, 1.0), (0.52, 0.90), (1.0, 0.34)):
                    if abs(r) > lim_ + 0.01: continue
                    row = []
                    for t in (t0, t1): k = float(np.interp(t, (0.06, 0.55, 0.93), (0.92, 1.0, 1.10))); ww = wl(t); row.append(pt(sh(t) - math.degrees(VK * ww * (1 - abs(r)) / R), r * ww * k * (1.0 if abs(r) < 1 else 1.0), sg * (0.74 * ww * k * dk + 0.012 + 0.010 * abs(r))))
                    rows.append(row)
                g += strip(rows[::sg], gm, 0.012, one=True)
        # 背脊：箭头形的刺；肚子：浅色腹甲
        if 0 < i < N - 5:
            hh = w * (1.0 if i % 2 == 0 else 0.62); g += plate([(-0.62 * hh, -0.05), (0.30 * hh, -0.05), (0.18 * hh, 0.22 * hh), (0.44 * hh, 0.22 * hh), (-0.30 * hh, 0.98 * hh), (-0.40 * hh, 0.22 * hh), (-0.66 * hh, 0.22 * hh)], 0.30 * w, 0.045 * w, ED if i % 2 == 0 else mt).at(F((a0 + a1) / 2, w * 1.0 - 0.01))
        g += box(D * math.pi / 180 * (R - w) * 0.62, 0.05, 0.50 * w, 0.012, ED).at(F((a0 + a1) / 2 - 2, -w * 1.02))
        if i < N - 5:
            for sg in (-1, 1): g += box(0.50 * w, 0.10 * w, 0.12 * w, 0.0, ED, skip=()).at(F((a0 * 0.35 + a1 * 0.65), w * 0.80, sg * 0.50 * w), RZ(24))
        if i in (0, 1):  # 颈侧往后掠的箭羽
            for sg in (-1, 1): h = 0.62 - 0.16 * i; g += plate([(0.20, 0), (0.02, 0.62 * h), (-0.46 * h, h), (-0.34 * h, 0.52 * h), (-0.62 * h, 0.40 * h), (-0.40, 0)], 0.055, 0.018, ED if i == 0 else PD).at(F((a0 + a1) / 2 + 2, w * 0.10, sg * 0.60 * w), frame((1, 0, 0), (0, -0.28, sg * 0.96), (0, -sg * 0.96, -0.28), (0, 0, 0)))
        if i in PLT:
            for sg in (-1, 1):  # 两行代码一块的牌子，前后各一块；下半圈的倒过来装，字才是正的
                k = PLT[i] if sg < 0 else 3 - PLT[i]; L = 0.64; top = 0.74 * w * 1.12; mid = (a0 + a1) / 2 + 1.0; M = F(mid, 0, 0) @ RY(0 if sg < 0 else 180) @ RZ(180 if (mid % 360) > 195 else 0)
                g += plate(rrect(L + 0.06, L * 208 / 480 + 0.06, 0.03, 1), 0.075, 0.012, ED).at(M, T(0, 0, top - 0.012))
                for q in (0, 1): g += plate(rrect(L, L * 104 / 480 - 0.010, 0.02, 1), 0.030, 0, PR, side=DK, rect=A.rect(f'c{2 * k + q}'), open_back=True).at(M, T(0, (0.5 - q) * L * 104 / 480, top + 0.036))
        if i == N - 1: g += spike(pt(a1 - 2, 0, 0), pt(a1 + 5.0, 0, 0), 0.062, 6, ED)
        p = pt(a0, 0, 0); segs.append((g, p)); parts.append(Part(f'A_Seg{i + 1:02d}', g.rand(rnd.random()), p, f'A_Seg{i:02d}' if i else 'Body', 'free', (0, 1, 0), (-22, 22), '蛇身一节，原点在靠头一侧的关节；一节挂一节，在圈的平面里弯，就能把圈解开' if i else '脖子，整条蛇挂在它上面'))
    # ---- 头：一个大箭头，从中线裂成上下颚，咬着自己的尾巴尖
    HM = F(PH - 1.0) @ RZ(-11)

    def slab(st, mat, k=0.5):
        """一串 (u, 上沿, 下沿, 半厚) 的六边形截面。"""
        rg = [[(u, a, 0.30 * d), (u, a, -0.30 * d), (u, a + (b - a) * k, -d), (u, b, -0.80 * d), (u, b, 0.80 * d), (u, a + (b - a) * k, d)] for u, a, b, d in st]; return loft(rg, mat, True, True, lim=36)
    up = slab([(-0.20, 0.30, -0.26, 0.27), (0.02, 0.44, -0.14, 0.35), (0.24, 0.52, 0.02, 0.40), (0.56, 0.44, 0.075, 0.35), (0.90, 0.31, 0.085, 0.25), (1.20, 0.19, 0.09, 0.15), (1.36, 0.115, 0.095, 0.05)], PL); up += slab([(0.10, 0.10, -0.03, 0.30), (0.56, 0.085, 0.035, 0.27), (1.10, 0.095, 0.055, 0.12)], DK)
    up += plate([(0.50, 0.36), (0.16, 0.44), (-0.46, 1.02), (-0.30, 0.62), (-0.42, 0.52), (-0.10, 0.34), (0.20, 0.22)], 0.34, 0.05, PD); up += plate([(0.62, 0.36), (0.20, 0.50), (-0.12, 0.80), (0.0, 0.50), (0.28, 0.32)], 0.20, 0.04, ED)
    for sg in (-1, 1):
        S = SC(1, 1, sg)
        up += strip([[(0.98, 0.215, 0.215), (0.98, 0.245, 0.185)][::1], [(0.60, 0.33, 0.325), (0.60, 0.37, 0.285)], [(0.26, 0.40, 0.365), (0.26, 0.44, 0.325)], [(-0.02, 0.37, 0.30), (-0.02, 0.40, 0.275)]][::-1], GA, 0.012).at(T(0, 0, 0.012), S) if sg > 0 else strip([[(0.98, 0.215, 0.227), (0.98, 0.245, 0.197)], [(0.60, 0.33, 0.337), (0.60, 0.37, 0.297)], [(0.26, 0.40, 0.377), (0.26, 0.44, 0.337)], [(-0.02, 0.37, 0.312), (-0.02, 0.40, 0.287)]][::-1], GA, 0.012).at(S)
        up += plate([(0.12, 0.33), (0.60, 0.235), (0.66, 0.285), (0.22, 0.44)], 0.10, 0.02, ED).at(S, T(0, 0, 0.375), RX(-8)) if sg > 0 else plate([(0.12, 0.33), (0.60, 0.235), (0.66, 0.285), (0.22, 0.44)], 0.10, 0.02, ED).at(S, T(0, 0, 0.375), RX(-8))
        for k in range(5): u = 0.52 + 0.17 * k; up += cone_tooth(0.040, 0.15 - 0.014 * k, 0.0, 4, TO).at(T(u, 0.085, sg * (0.235 - 0.042 * k)), RX(90), RZ(0))
        up += plate([(1.16, 0.15), (1.24, 0.13), (1.22, 0.165)], 0.03, 0, DK).at(T(0, 0, sg * 0.115))
    for sg in (-1, 1):  # 后掠的角和腮刺
        up += spike((0.02, 0.33, 0.20 * sg), (-0.86, 0.74, 0.58 * sg), 0.105, 6, ED, mid=(-0.40, 0.42, 0.50 * sg)); up += spike((0.02, 0.06, 0.27 * sg), (-0.62, -0.06, 0.66 * sg), 0.075, 5, PD, mid=(-0.26, 0.04, 0.58 * sg))
    parts.append(Part('A_Head', up.at(HM), tuple(HM.to_translation()), 'A_Seg01', 'free', (0, 1, 0), (-35, 35), '箭头形的头（上颚和头骨）'))
    for sg, nn in ((1, 'F'), (-1, 'B')):
        E = T(0.395, 0.225, 0) @ (RX(0) if sg > 0 else RX(180) @ SC(1, 1, 1)); e = lathe([(0.135, -0.09), (0.150, 0.03), (0.135, 0.055), (0.118, 0.058)], 16, ED, cap0=False, cap1=False, orient=False) + disc(0.120, 16, GA, None, 0.050, 0.02); e += arc(0.058, rec(0.026, 0.012), 30, 310, 9, DK).at(T(0, 0, 0.068)) + plate([(0.0, 0.0), (0.075, 0.035), (0.075, -0.035)], 0.014, 0, DK).at(T(0.058 * math.cos(math.radians(318)), 0.058 * math.sin(math.radians(318)), 0.066), RZ(235))
        q = E @ T(0, 0, 0.352); parts.append(Part(f'A_Eye{nn}', e.at(HM, q), tuple((HM @ q).to_translation()), 'A_Head', 'turn', (0, 1, 0), (0, 360), '眼睛，瞳孔是转圈的箭头，一直在转'))
    jv = (0.10, -0.10, 0); lo = slab([(-0.10, -0.12, -0.36, 0.25), (0.10, -0.09, -0.47, 0.32), (0.40, -0.08, -0.43, 0.32), (0.76, -0.08, -0.31, 0.24), (1.06, -0.08, -0.20, 0.14), (1.20, -0.085, -0.115, 0.05)], PD); lo += slab([(0.14, -0.02, -0.14, 0.26), (0.60, -0.05, -0.12, 0.22), (1.0, -0.065, -0.11, 0.10)], DK)
    lo += plate([(0.46, -0.34), (0.20, -0.22), (-0.10, -0.32), (-0.40, -0.50), (-0.28, -0.60), (-0.44, -0.98), (0.14, -0.42)], 0.32, 0.05, PL)
    for sg in (-1, 1):
        lo += strip([[(0.90, -0.235, 0.187), (0.90, -0.205, 0.202)], [(0.52, -0.35, 0.268), (0.52, -0.31, 0.294)], [(0.14, -0.40, 0.303), (0.14, -0.355, 0.330)]][::-1], GA, 0.012).at(SC(1, 1, sg))
        for k in range(4): u = 0.46 + 0.17 * k; lo += cone_tooth(0.038, 0.135 - 0.014 * k, 0.0, 4, TO).at(T(u, -0.085, sg * (0.215 - 0.042 * k)), RX(-90))
    JM = HM @ T(*jv) @ RZ(-17) @ T(-jv[0], -jv[1], 0); parts.append(Part('A_Jaw', lo.at(JM), tuple((HM @ T(*jv)).to_translation()), 'A_Head', 'turn', (0, 1, 0), (-15, 28), '下颚；松口时张大'))
    # ---- 圈心：弱点和「break;」
    body = Geo(); C = np.array((0, 0, Z0))
    for k in range(3):
        a = 90 + 120 * k + 14; body += arc(0.86, bev(0.13, 0.20, 0.035), a, a + 80, 9, DK).at(T(*C), RX(90)); body += arc(0.86, rec(0.045, 0.012), a + 4, a + 76, 9, GB).at(T(0, -0.106, 0), T(*C), RX(90)); body += arc(0.86, rec(0.045, 0.012), a + 4, a + 76, 9, GB).at(T(0, 0.106, 0), T(*C), RX(90))
        M = T(*C) @ RY(-(a + 80)) @ T(0.86, 0, 0) @ FRONT; body += plate([(-0.17, -0.02), (0.17, -0.02), (0.0, 0.28)], 0.20, 0.035, ED).at(M); body += plate([(-0.085, 0.03), (0.085, 0.03), (0.0, 0.18)], 0.225, 0, GB).at(M)
        for t in (18, 40, 62): body += box(0.10, 0.24, 0.05, 0.010, PD).at(T(*C), RY(-(a + t)), T(0.945, 0, 0))
    parts.insert(0, Part('Body', body, note='圈心的转轮，弱点的框'))
    parts.append(Part('A_Break', plate(rrect(0.84, 0.2625, 0.03, 2), 0.07, 0.014, PR, side=DK, back=PR, rect=A.rect('break'), brect=A.rect('break')).at(T(0, -0.20, Z0 - 0.93), RY(-4), FRONT), (0, -0.20, Z0 - 0.93), 'Body', 'turn', (0, 1, 0), (-20, 20), '「break;」按钮，悬在核心底下，提示往这儿打')); weak(parts, tuple(C + np.array((0, -0.06, 0))), 1.0)
    g = Geo()
    for k in range(18):
        if k % 6: g += arc(1.108, rec(0.040, 0.030), 20 * k + 3, 20 * k + 15, 2, GB).at(T(*C), RX(90))
        else: g += plate([(-0.062, -0.10), (0.0, -0.06), (0.062, -0.10), (0.0, 0.14)], 0.07, 0.0, GA).at(T(*C), RY(-(20 * k + 9)), T(1.108, 0, 0), RY(180), FRONT)
    parts.append(Part('A_Track', g, tuple(C), 'Body', 'turn', (0, 1, 0), (0, 360), '蛇腹里侧的虚线轨道，和蛇身反着转'))
    for k, (r, a, y, t) in enumerate(((2.72, 40, -0.25, 'c6'), (2.80, 193, -0.30, 'c0'), (2.74, 320, -0.20, 'c7'))):
        p = np.array((r * math.cos(math.radians(a)), y, Z0 + r * math.sin(math.radians(a)))); parts.append(Part(f'A_Tag{k + 1}', plate(rrect(1.06, 1.06 * 104 / 480, 0.03, 1), 0.05, 0.0, PR, side=GB, back=PR, rect=A.rect(t), brect=A.rect(t)).at(T(*p), RY((-9, 7, -6)[k]), RZ((-10, 12, -8)[k]), FRONT), tuple(p), 'Body', 'free', (0, 1, 0), (-180, 180), '飘着的报错信息'))
    # ---- 攻击姿势：松口、解开圈，整条蛇从圈心窜出来扑向正前方
    ctl = np.array([(1.55, -2.35, 1.15), (0.78, -1.85, 1.80), (-0.20, -1.15, 2.12), (-1.10, -0.50, 1.75), (-1.68, -0.08, 0.80), (-1.66, 0.0, -0.45), (-0.85, 0.0, -1.50), (0.42, 0.0, -1.69), (1.42, 0.0, -0.99), (1.74, 0.0, 0.10), (1.35, 0.05, 1.08), (0.50, 0.10, 1.66)]) + C
    dense = curve3([tuple(p) for p in ctl], 400); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]); at = lambda q: np.array([np.interp(q, s, dense[:, k]) for k in range(3)])
    world = {}; dist = 0.0; ref = np.array((0, -1.0, 0)); fr_ = []
    for i in range(N + 1):
        t = nrm(at(max(0, dist - 0.05)) - at(dist + 0.05)); fr_.append((at(dist), t)); dist += math.radians((edge[i + 1] - edge[i]) if i < N else 5) * R
    zz = None
    for i in range(N - 1, -1, -1):  # 从尾巴往头推标架，扭得最少
        t = fr_[i][1]; zz = nrm(ref - t * np.dot(ref, t)) if zz is None else nrm(zz - t * np.dot(zz, t)); y = np.cross(zz, t); world[i] = frame(t, y, zz, fr_[i][0])
    atk = {}; by = {p.name: p for p in parts}
    def local(par_w, par_piv, piv, tgt, rest):  # 求相对父部件的旋转和平移
        W = tgt @ rest.inverted(); L = (par_w @ T(*(np.array(piv) - np.array(par_piv)))).inverted() @ (W @ T(*piv)); e = L.to_euler(); q = L.to_translation(); return (math.degrees(e.x), math.degrees(e.y), math.degrees(e.z), q.x, q.y, q.z), W @ T(*piv)
    pw, pp = T(*by['Body'].pivot), by['Body'].pivot
    for i in range(N): nme = f'A_Seg{i + 1:02d}'; atk[nme], pw = local(pw, pp, by[nme].pivot, world[i], F(edge[i])); pp = by[nme].pivot
    atk.update({'A_Head': (0, -10, 0), 'A_Jaw': (0, 26, 0), 'A_Track': (0, 30, 0, 0, 0, 0, 1.06), 'A_CoreRing': (0, 45, 0), 'A_Break': (0, -8, 0, 0, -0.15, -0.05), 'A_Tag1': (0, -14, 0, 0.2, 0, 0.15), 'A_Tag2': (0, 10, 0, -0.1, 0.1, -0.1), 'A_Tag3': (0, 12, 0, 0.2, 0, -0.1)})
    far = loop_far(A, m, F, pt, wid, PH, SPAN, HM, C); return Creature('elite_loop', '死循环', parts, {'attack': atk}, ('#C6FF3D', '#A27BFF'), (12000, 25000), far=far, hover=0.45, ink=0.011, ao=0.35, hero=dict(eye=(-4.0, -10.6, 1.4), look=(-0.1, -0.6, 2.25), lens=46), icon=dict(view=(-1.8, -10.0, 0.6), pose=None, only=('Body', 'A_Seg', 'A_Head', 'A_Jaw', 'A_Eye', 'A_core', 'A_CoreRing', 'A_Break', 'A_Track')), floats=('Body', 'A_core', 'A_CoreRing', 'A_Break', 'A_Tag', 'A_Track', 'A_Eye'), lamps=[dict(pos=(0, -0.6, Z0), color='#C6FF3D', range=7)], notes='整件悬空：圈心、轨道、标签都不接触蛇身')


def loop_far(A, m, F, pt, wid, PH, SPAN, HM, C):
    PL, GA = m('Plate'), m('GlowA'); g = Geo(); n = 14; rows = []
    for k in range(n + 1): q = k / n; w = wid(q); a = PH + SPAN * q; rows.append([pt(a, w, 0), pt(a, 0, -0.74 * w), pt(a, -w, 0), pt(a, 0, 0.74 * w)])
    g += loft(rows, PL, False, True, lim=40)
    for k in range(8):
        q = (k + 0.5) / 9; a = PH + SPAN * q; w = wid(q)
        for sg in (-1, 1): z = sg * (0.74 * w + 0.02); v = [pt(a - 6, 0, z), pt(a + 5, w, z * 0.35), pt(a + 1, 0, z)], [pt(a - 6, 0, z), pt(a + 1, 0, z), pt(a + 5, -w, z * 0.35)]; g += Geo().add(v[0] + v[1], [(0, 1, 2), (3, 4, 5)] if sg < 0 else [(2, 1, 0), (5, 4, 3)], GA, lim=0)
    g += plate([(1.36, 0.10), (0.24, 0.52), (-0.46, 1.02), (-0.20, 0.30), (-0.20, -0.02), (0.6, 0.06)], 0.62, 0, PL).at(HM); g += plate([(1.05, -0.36), (0.1, -0.04), (-0.2, -0.2), (-0.60, -0.86), (0.2, -0.50)], 0.56, 0, m('PlateDark')).at(HM)
    for sg in (0, 180): g += lathe([(0.13, 0.33), (0, 0.36)], 6, GA, cap0=False, orient=False).at(HM, T(0.395, 0.225, 0), RX(sg))
    g += gem(0.34, 0.52, 5, 0.22, ('M_CoreA', 'M_CoreB', 'M_CoreC')).at(T(*C)); g += arc(0.80, rec(0.20, 0.16), 0, 360, 10, m('Dark')).at(T(*C), RX(90)); g += quad(0.84, 0.26, m('Print'), A.rect('break')).at(T(0, -0.2, C[2] - 0.93), FRONT); g += quad(0.84, 0.26, m('Print'), A.rect('break')).at(T(0, -0.18, C[2] - 0.93), BACK)
    return g
