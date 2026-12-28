"""路面：沥青、平石、路缘石、人行道、路口转角、标线，以及对应的碰撞面。"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from kit import Fr, petal
from textures import PAVE_PERIOD, TRIM_PERIOD, font

ROADS = {'xy': Fr(0, 80, 0), 'jm': Fr(0, -80, 0), 'jg': Fr(-80, 0, 90), 'qc': Fr(80, 0, 90)}
ROAD_NAME = {'xy': '学园路', 'jm': '镜面路', 'jg': '旧港路', 'qc': '潜川路'}
SIDE = {('xy', 'N'): 1, ('xy', 'S'): -1, ('jm', 'N'): 1, ('jm', 'S'): -1, ('jg', 'W'): 1, ('jg', 'E'): -1, ('qc', 'W'): 1, ('qc', 'E'): -1}
JUNC = {'J_sw': (-80, -80), 'J_se': (80, -80), 'J_nw': (-80, 80), 'J_ne': (80, 80)}
T_JUNC = ('J_nw', 'J_ne')
END = 233.0
CURB, WALK, YS = 4.0, 7.0, 0.12
GUT = 3.7
W = [4.0, 4.025, 4.18, 4.42, 4.82, 5.18, 5.58, 7.0]
LOW_Z = 0.015
ZM = 0.008   # 标线离路面的高度
CHUNKS = [-240 + 48 * i for i in range(11)]


def low_h(w):
    """缓坡段在进深 w 处的高度。"""
    return YS - (YS - LOW_Z) * min(1.0, max(0.0, (5.58 - w) / 1.58))


class Side:
    """一段人行道：u 从 a 到 b；zones 是缓坡段 (u0,u1,左收坡,右收坡,盲道支线 u 或 None)。"""

    def __init__(self, road, side, a, b, zones, style, tact):
        self.road, self.side, self.s = road, side, SIDE[(road, side)]
        self.fr, self.a, self.b, self.zones, self.style, self.tact = ROADS[road], a, b, zones, style, tact

    def low(self, u):
        """缓坡程度 0–1。"""
        for u0, u1, f0, f1, _ in self.zones:
            if u0 - 1e-6 <= u <= u1 + 1e-6:
                return 1.0
            if f0 and u0 - f0 < u < u0:
                return (u - u0 + f0) / f0
            if f1 and u1 < u < u1 + f1:
                return (u1 + f1 - u) / f1
        return 0.0

    def h(self, u, w):
        return YS - self.low(u) * (YS - low_h(w))


def junction_zones(road, side, a, b, junc_ends):
    """路口转角一端：转角整段放低 1.8 米，再用 1 米收回路缘石高度。"""
    z = []
    if 'a' in junc_ends:
        z.append((a, a + 1.8, 0.0, 1.0, a + 1.0))
    if 'b' in junc_ends:
        z.append((b - 1.8, b, 1.0, 0.0, b - 1.0))
    return z


def make_sides():
    mid = lambda c, half=2.0: (c - half, c + half, 1.0, 1.0, float(c))
    S = []
    xy_style = lambda u: 'school' if abs(u) < 30 else ('river' if u > 87 else 'herring')
    jm_style = lambda u: 'wave' if u < -87 else 'mirror'
    all_ = lambda u: True
    # 学园路北侧是贯通的（校园围墙一侧），只在路口斑马线处放低
    zn = [mid(-160), mid(-86.8), mid(-73.2), (-4.2, 4.2, 1.0, 1.0, 0.0), mid(73.2), mid(86.8), mid(160)]
    S.append(Side('xy', 'N', -END, END, zn, xy_style, all_))
    for a, b, je, cr in ((-END, -87, 'b', -160), (-73, 73, 'ab', 0), (87, END, 'a', 160)):
        zs = junction_zones('xy', 'S', a, b, je) + [mid(cr) if cr else (-4.2, 4.2, 1.0, 1.0, 0.0)]
        S.append(Side('xy', 'S', a, b, sorted(zs), xy_style, all_))
        for sd in 'NS':
            zs = junction_zones('jm', sd, a, b, je) + [mid(cr)]
            S.append(Side('jm', sd, a, b, sorted(zs), jm_style, all_))
    near = lambda u: any(abs(u - c) < 13 for c in (0, -160)) or any(abs(abs(u) - 80) < 24 for _ in (0,))
    for road, st in (('jg', 'wave'), ('qc', 'river')):
        for a, b, je, cr in ((-END, -87, 'b', -160), (-73, 73, 'ab', 0)):
            for sd in 'WE':
                zs = junction_zones(road, sd, a, b, je) + [mid(cr)]
                S.append(Side(road, sd, a, b, sorted(zs), (lambda u, st=st: st), near))
    return S


def uniq(xs, lo, hi):
    out = []
    for x in sorted([lo, hi] + [x for x in xs if lo < x < hi]):
        if not out or x - out[-1] > 1e-4:
            out.append(x)
    return out


class Ground:
    def __init__(self, k, c):
        self.k, self.c = k, c
        self.sides = make_sides()

    # ---- 贴图取值
    def tr(self, name, t):
        u0, v0, u1, v1 = self.k.atlas['trim'][name]
        return v1 - (v1 - v0) * t

    def pv(self, name, t):
        u0, v0, u1, v1 = self.k.atlas['pave'][name]
        return v1 - (v1 - v0) * t

    def cell(self, fr, s, us, ws, zs, mat, uvf, R=None):
        """一格地面。us=(u0,u1) ws=(w0,w1)，zs 是四角高度 [(u0,w0),(u1,w0),(u1,w1),(u0,w1)]。"""
        q = [(us[0], ws[0]), (us[1], ws[0]), (us[1], ws[1]), (us[0], ws[1])]
        P = [fr.p(u, s * w, z) for (u, w), z in zip(q, zs)]
        uv = [uvf(u, w) for u, w in q]
        r = R if R is not None else [1, 1, 1, 1]
        if s < 0:
            P, uv, r = P[::-1], uv[::-1], r[::-1]
        self.k.quads(P, [[0, 1, 2, 3]], [uv], mat, R=[r], ao=False, th=1.0)

    # 旧港路、潜川路的盲道只铺在口子和路口附近，这里是各段的起止点
    TACT_END = (-173, -147, -104, -56, -13, 13, 56)

    # ---- 人行道
    def sidewalk(self, sd):
        fr, s = sd.fr, sd.s
        br = list(CHUNKS)
        for u0, u1, f0, f1, bu in sd.zones:
            br += [u0 - f0, u0, u1, u1 + f1]
            if bu is not None:
                br += [bu - .2, bu + .2]
        br += [-30, 30] if sd.road == 'xy' else []
        if sd.road in ('jg', 'qc'):
            br += [e + d for e in self.TACT_END for d in (-.6, 0, .6)]
        us = uniq(br, sd.a, sd.b)
        TP, PP = TRIM_PERIOD, PAVE_PERIOD
        for u0, u1 in zip(us[:-1], us[1:]):
            um = (u0 + u1) / 2
            low = sd.low(um) > .999
            br_ = [z[4] for z in sd.zones if z[4] is not None and abs(um - z[4]) < .2]
            tact = sd.tact(um)
            inb = bool(br_) and tact
            stop = tact and sd.road in ('jg', 'qc') and any(abs(um - e) < .6 for e in self.TACT_END)     # 起止提示砖
            H = lambda u, w: sd.h(u, w)
            hz = lambda w0, w1: [H(u0, w0), H(u1, w0), H(u1, w1), H(u0, w1)]
            # 路缘石：立面、倒角、顶面
            c0, c1 = (min(.025, H(u, CURB) * .6) for u in (u0, u1))
            z0, z1 = H(u0, CURB) - c0, H(u1, CURB) - c1
            dark = [.97 if sd.low(u) > .9 else .68 for u in (u0, u1)]
            q = [fr.p(u0, s * CURB, 0), fr.p(u1, s * CURB, 0), fr.p(u1, s * CURB, z1), fr.p(u0, s * CURB, z0)]
            f = lambda t: self.tr('curb', t)
            uv = [(u0 / TP, f(0)), (u1 / TP, f(0)), (u1 / TP, f(.36)), (u0 / TP, f(.36))]
            rr = [dark[0], dark[1], 1, 1]
            if s < 0:
                q, uv, rr = q[::-1], uv[::-1], rr[::-1]
            self.k.quads(q, [[0, 1, 2, 3]], [uv], 'M_trim', R=[rr], ao=False, th=1.0)
            self.cell(fr, s, (u0, u1), (W[0], W[1]), [z0, z1, H(u1, W[1]), H(u0, W[1])], 'M_trim', lambda u, w: (u / TP, f(.36 + .11 * (w - W[0]) / .025)))
            self.cell(fr, s, (u0, u1), (W[1], W[2]), hz(W[1], W[2]), 'M_trim', lambda u, w: (u / TP, f(.47 + .53 * (w - W[1]) / .155)))
            # 设施带
            for j in (2, 3, 4):
                w0, w1 = W[j], W[j + 1]
                if not low:
                    self.cell(fr, s, (u0, u1), (w0, w1), hz(w0, w1), 'M_pave', lambda u, w: (u / PP, self.pv('setts', (w - 4.18) / 1.0)))
                elif j == 3 and tact:
                    self.cell(fr, s, (u0, u1), (w0, w1), hz(w0, w1), 'M_trim', lambda u, w: (u / TP, self.tr('tact_dot', (w - W[3]) / .4)))
                elif j == 4 and inb:
                    self.cell(fr, s, (u0, u1), (w0, w1), hz(w0, w1), 'M_trim', lambda u, w: (w / TP, self.tr('tact_line', (u - u0) / .4)))
                else:
                    self.cell(fr, s, (u0, u1), (w0, w1), hz(w0, w1), 'M_trim', lambda u, w: (u / TP, self.tr('ramp', (w - w0) / .49)))
            # 盲道带
            nm = 'tact_dot' if inb or stop else ('tact_line' if tact else 'slab')
            if sd.zones and tact and not inb:   # 转角一端盲道到支线为止
                for z in sd.zones:
                    if (z[2] == 0 and um < z[4]) or (z[3] == 0 and um > z[4]):
                        nm = 'slab'
            self.cell(fr, s, (u0, u1), (W[5], W[6]), hz(W[5], W[6]), 'M_trim', lambda u, w: (u / TP, self.tr(nm, (w - W[5]) / .4)))
            # 花砖
            st = sd.style(um)
            self.cell(fr, s, (u0, u1), (W[6], W[7]), hz(W[6], W[7]), 'M_pave', lambda u, w: (u / PP, self.pv(st, (w - W[6]) / 1.42)))
            # 与街区地面相接处向外伸 6 厘米的下沉边，盖住接缝
            self.cell(fr, s, (u0, u1), (WALK, WALK + .06), [YS, YS, YS - .03, YS - .03], 'M_pave', lambda u, w: (u / PP, self.pv(st, 1.0)), R=[.95, .95, .7, .7])

    # ---- 路口转角：以街区角点为圆心的四分之一圆
    def corner(self, jx, jy, sx, sy, deco):
        a0 = {(1, 1): 180, (-1, 1): 270, (-1, -1): 0, (1, -1): 90}[(sx, sy)]
        cx, cy = jx + WALK * sx, jy + WALK * sy
        n = 12
        ang = [math.radians(a0 + 90 * i / n) for i in range(n + 1)]
        P = lambda r, i, z: (cx + r * math.cos(ang[i]), cy + r * math.sin(ang[i]), z)
        TP = TRIM_PERIOD
        hw = lambda r: low_h(WALK - r)
        # 圆心拼花
        rc = self.k.atlas['detail'][deco]
        R1 = WALK - W[6]
        uvp = lambda r, i: (rc[0] + (rc[2] - rc[0]) * r / R1 * math.cos(math.radians(90 * i / n)), rc[1] + (rc[3] - rc[1]) * r / R1 * math.sin(math.radians(90 * i / n)))
        V = [P(0, 0, YS)] + [P(R1, i, YS) for i in range(n + 1)]
        self.k.add(V, [(0, i + 1, i + 2) for i in range(n)], [[uvp(0, 0), uvp(R1, i), uvp(R1, i + 1)] for i in range(n)], 'M_detail', ao=False, th=1.0)

        def ring(r0, r1, z0, z1, band, ulen, t0, t1, R=1.0, mat='M_trim', rin=None):
            Q, UV, V = [], [], []
            for i in range(n):
                q = len(V)
                V += [P(r0, i, z0), P(r1, i, z1), P(r1, i + 1, z1), P(r0, i + 1, z0)]
                Q.append([q, q + 1, q + 2, q + 3])
                a, b = ulen * i / n, ulen * (i + 1) / n
                UV.append([(a, self.tr(band, t0)), (a, self.tr(band, t1)), (b, self.tr(band, t1)), (b, self.tr(band, t0))])
            self.k.quads(V, Q, UV, mat, R=np.full((n, 4), R), ao=False, th=1.0)
        r = [WALK - w for w in W]   # 3.0 2.975 2.82 2.58 2.18 1.82 1.42 0
        ring(r[6], r[5], hw(r[6]), hw(r[5]), 'slab', .25, 1, 0)
        ring(r[5], r[4], hw(r[5]), hw(r[4]), 'ramp', .31, .73, 0)
        ring(r[4], r[3], hw(r[4]), hw(r[3]), 'tact_dot', .36, 1, 0)
        ring(r[3], r[2], hw(r[3]), hw(r[2]), 'ramp', .44, .49, 0)
        ring(r[2], r[1], hw(r[2]), hw(r[1]), 'curb', .5, 1, .47)
        zc = LOW_Z * .4
        ring(r[1], r[0], hw(r[1]), zc, 'curb', .5, .47, .36)
        V, Q, UV = [], [], []
        for i in range(n):
            q = len(V)
            V += [P(3.0, i, zc), P(3.0, i, 0), P(3.0, i + 1, 0), P(3.0, i + 1, zc)]
            Q.append([q, q + 1, q + 2, q + 3])
            UV.append([(.5 * i / n, self.tr('curb', .36)), (.5 * i / n, self.tr('curb', .2)), (.5 * (i + 1) / n, self.tr('curb', .2)), (.5 * (i + 1) / n, self.tr('curb', .36))])
        self.k.quads(V, Q, UV, 'M_trim', ao=False, th=40)
        ring(2.97, 3.3, 0, 0, 'gutter', .5, 1, 0)
        # 平石到路心方块之间的沥青
        p0 = (jx + GUT * sx, jy + GUT * sy, 0)
        V = [p0] + [P(3.3, i, 0) for i in range(n + 1)]
        self.k.add(V, [(0, i + 2, i + 1) for i in range(n)], [[self.auv(*V[j][:2]) for j in (0, i + 2, i + 1)] for i in range(n)], 'M_asphalt', ao=False, th=1.0)

    @staticmethod
    def auv(x, y):
        return (x / 6.4, y / 6.4)

    # ---- 车行道
    # 横向的轮迹轮廓：两条轮迹最深，车道当中和路边浅
    LANE_V = [(-3.7, .12), (-2.8, 1.0), (-2.0, .22), (-1.2, 1.0), (0, 0.0), (1.2, 1.0), (2.0, .22), (2.8, 1.0), (3.7, .12)]

    def wear(self, road, u, s):
        """轮迹深浅：沿路缓慢起伏，进停止线前的刹车段更深。s=-1 是朝 +u 开的一侧。"""
        ph = {'xy': .4, 'jm': 2.1, 'jg': 3.3, 'qc': 5.2}[road] + s
        n = .5 + .30 * math.sin(u * .083 + ph) + .20 * math.sin(u * .217 + 2.1 * ph)
        d = -s
        stops = [m - d * 3.2 for m in ((-160, 0, 160) if road in ('xy', 'jm') else (-160, 0))] + [j - d * 9.6 for j in (-80, 80)]
        brake = max([1 - (q - u) * d / 26 for q in stops if 0 <= (q - u) * d <= 26] or [0])
        return .060 + .055 * n + .070 * brake

    def carriage(self, road, us):
        fr = ROADS[road]
        for u0, u1 in zip(us[:-1], us[1:]):
            for (v0, r0), (v1, r1) in zip(self.LANE_V[:-1], self.LANE_V[1:]):
                q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                P = [fr.p(u, v, 0) for u, v in q]
                a, b = (self.wear(road, u, 1 if v0 >= 0 else -1) for u in (u0, u1))
                self.k.quads(P, [[0, 1, 2, 3]], [[self.auv(p[0], p[1]) for p in P]], 'M_asphalt', R=[[1 - a * r0, 1 - b * r0, 1 - b * r1, 1 - a * r1]], ao=False, th=1.0)

    def gutter(self, fr, s, a, b):
        us = uniq(CHUNKS, a, b)
        for u0, u1 in zip(us[:-1], us[1:]):
            self.cell(fr, s, (u0, u1), (GUT, CURB + .03), [0] * 4, 'M_trim', lambda u, w: (u / TRIM_PERIOD, self.tr('gutter', (w - GUT) / .33)), R=[1, 1, .74, .74])

    def roads(self):
        inner = [v for v, _ in self.LANE_V]
        fine = [12.0 * i for i in range(-19, 20)]          # 十二米一段，轮迹才有深浅变化
        for r in ('xy', 'jm'):
            br = list(CHUNKS) + [u for u in fine if min(abs(u + 80), abs(u - 80)) > 9]
            for x0 in (-80, 80):
                br += [x0 + v for v in inner] + [x0 - 7, x0 + 7]
            self.carriage(r, uniq(br, -END, END))
        self.gutter(ROADS['xy'], 1, -END, END)
        for r, s in (('xy', -1), ('jm', 1), ('jm', -1)):
            for a, b in ((-END, -87), (-73, 73), (87, END)):
                self.gutter(ROADS[r], s, a, b)
        for r in ('jg', 'qc'):
            for a, b in ((-END, -80 - GUT), (-80 + GUT, 80 - GUT)):
                self.carriage(r, uniq(CHUNKS + [u for u in fine if min(abs(u + 80), abs(u - 80)) > 9] + [-87, -73, 73], a, b))
            for a, b in ((-END, -87), (-73, 73)):
                for s in (1, -1):
                    self.gutter(ROADS[r], s, a, b)
        for sd in self.sides:
            self.sidewalk(sd)
        for j, (jx, jy) in JUNC.items():
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                if j in T_JUNC and sy > 0:
                    continue
                self.corner(jx, jy, sx, sy, 'cn_sakura' if j in T_JUNC else 'cn_mirror')
        # 整城外缘的收边
        for fr, ends in ((ROADS['xy'], (-1, 1)), (ROADS['jm'], (-1, 1)), (ROADS['jg'], (-1,)), (ROADS['qc'], (-1,))):
            for e in ends:
                for v0, v1, z, m in ((-7, -4, YS, 'M_pave'), (-4, 4, 0, 'M_asphalt'), (4, 7, YS, 'M_pave')):
                    P = [fr.p(e * END, v0, z), fr.p(e * END, v1, z), fr.p(e * (END + .06), v1, z - .03), fr.p(e * (END + .06), v0, z - .03)]
                    if e > 0:
                        P = P[::-1]
                    uv = [(0, self.pv('setts', .5))] * 4 if m == 'M_pave' else [self.auv(*p[:2]) for p in P]
                    self.k.quads(P, [[0, 1, 2, 3]], [uv], m, ao=False, th=1.0, R=[[.85] * 4])

    # ============================================================ 标线
    def paint(self, fr, u0, u1, v0, v1, band='white', z=ZM):
        """标线矩形，刷痕顺着长边。"""
        if u1 < u0:
            u0, u1 = u1, u0
        if v1 < v0:
            v0, v1 = v1, v0
        P = [fr.p(u0, v0, z), fr.p(u1, v0, z), fr.p(u1, v1, z), fr.p(u0, v1, z)]
        wide = {'white': .60, 'yellow': .28, 'pink': .95}[band]
        lu, lv = u1 - u0, v1 - v0
        if lu >= lv:
            f = lambda u, v: (u / TRIM_PERIOD, self.tr(band, min(1, lv / wide) * (v - v0) / lv))
        else:
            f = lambda u, v: (v / TRIM_PERIOD + u0 * .037, self.tr(band, min(1, lu / wide) * (u - u0) / lu))
        self.k.quads(P, [[0, 1, 2, 3]], [[f(u0, v0), f(u1, v0), f(u1, v1), f(u0, v1)]], 'M_trim', ao=False, th=1.0)

    def paint_poly(self, fr, loops, band='white', z=ZM, union=False):
        """loops 是道路坐标 (u,v) 的轮廓。"""
        pts = [p for lp in loops for p in lp]
        u0, u1 = min(p[0] for p in pts), max(p[0] for p in pts)
        v0, v1 = min(p[1] for p in pts), max(p[1] for p in pts)

        def uvf(x, y):
            dx, dy = x - fr.ox, y - fr.oy
            u, v = dx * fr.c + dy * fr.s, -dx * fr.s + dy * fr.c
            return (u / TRIM_PERIOD, self.tr(band, .02 + .96 * (v - v0) / max(v1 - v0, 1e-6)))
        self.k.poly_flat([[fr.p(u, v)[:2] for u, v in lp] for lp in loops], z, uvf, 'M_trim', union=union)

    def dashes(self, fr, a, b, v, w, on, off, band):
        n = max(1, int(round((b - a + off) / (on + off))))
        gap = off
        ln = (b - a - gap * (n - 1)) / n
        for i in range(n):
            u = a + i * (ln + gap)
            self.paint(fr, u, u + ln, v - w / 2, v + w / 2, band)

    def solid(self, fr, a, b, v, w, band):
        us = uniq(CHUNKS, a, b)
        for u0, u1 in zip(us[:-1], us[1:]):
            self.paint(fr, u0, u1, v - w / 2, v + w / 2, band)

    def zebra(self, fr, uc, length=4.0, n=8, w=.45, reach=3.55, z=ZM):
        pitch = (2 * reach - w) / (n - 1)
        for i in range(n):
            v = -reach + i * pitch
            self.paint(fr, uc - length / 2, uc + length / 2, v, v + w, 'white', z)

    def arrow(self, fr, u, dirn, kind, band='white'):
        """车道箭头，u 是箭尾位置，dirn=±1 行进方向。"""
        S = [(-.09, 0), (.09, 0)]
        RB = [(.09, 1.35), (.52, 2.0), (.52, 1.62), (1.02, 2.28), (.52, 2.94), (.52, 2.5), (.09, 1.95)]
        LB = [(-x, y) for x, y in RB[::-1]]
        HD = [(.09, 3.6), (.34, 3.6), (0, 5.4), (-.34, 3.6), (-.09, 3.6)]
        if kind == 's':
            p = S + HD
        elif kind == 'sr':
            p = S + RB + HD
        elif kind == 'sl':
            p = S + HD + LB
        elif kind == 'slr':
            p = S + RB + HD + LB
        elif kind == 'lr':
            p = S + RB[:-1] + [(0, 1.85)] + LB[1:]
        elif kind == 'u':
            arc = lambda r, a0, a1: [(r * math.cos(math.radians(a)), 2.4 + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 9)]
            p = [(.37, 0), (.55, 0)] + arc(.55, 0, 180) + [(-.55, 1.7), (-.83, 1.7), (-.46, .6), (-.09, 1.7), (-.37, 1.7)] + arc(.37, 180, 0)
        self.paint_poly(fr, [self.lane_map(u, dirn, p)], band)

    @staticmethod
    def lane_map(u, dirn, pts, vc=2.0):
        """车道局部坐标（x 右、y 前）→ 道路坐标。"""
        return [(u + dirn * y, -dirn * (vc + x)) for x, y in pts]

    def ground_text(self, fr, u_near, dirn, s, cw, ch, gap, band='white', vc=2.0, z=ZM):
        """地面大字：离得最远的是第一个字，走近时从上往下读。返回占用的长度。"""
        n = len(s)
        for i, c in enumerate(s):
            y0 = (n - 1 - i) * (ch + gap)
            loops = [[(cw * (x - .5), y0 + ch * y) for x, y in lp] for lp in glyph(c)]
            self.paint_poly(fr, [self.lane_map(u_near, dirn, lp, vc) for lp in loops], band, z)
        return n * ch + (n - 1) * gap

    def diamond(self, fr, uc, dirn, a=1.5, b=.55, t=.16):
        o = [(0, -a), (b, 0), (0, a), (-b, 0)]
        k_ = 1 - t * math.hypot(a, b) / (a * b)
        self.paint_poly(fr, [self.lane_map(uc, dirn, o), self.lane_map(uc, dirn, [(x * k_, y * k_) for x, y in o][::-1])])

    def blossom(self, fr, u, v, r, z, rot, band='white'):
        self.paint_poly(fr, [[(u + x, v + y) for x, y in petal(i, r, rot)] for i in range(5)], band, z, union=True)

    def arc_dashes(self, cx, cy, r, a0, a1, w=.12, on=.55, off=.55):
        """路口内的左转导向虚线。"""
        L = math.radians(a1 - a0) * r
        n = int(L / (on + off))
        fr = Fr(0, 0, 0)
        for i in range(n):
            s0 = a0 + (a1 - a0) * (i * (on + off) + off / 2) / L
            s1 = s0 + (a1 - a0) * on / L
            pts = [(cx + (r + w / 2) * math.cos(math.radians(a)), cy + (r + w / 2) * math.sin(math.radians(a))) for a in (s0, (s0 + s1) / 2, s1)]
            pts += [(cx + (r - w / 2) * math.cos(math.radians(a)), cy + (r - w / 2) * math.sin(math.radians(a))) for a in (s1, (s0 + s1) / 2, s0)]
            self.paint_poly(fr, [pts])

    def markings(self):
        H = [('xy', (-160, 0, 160)), ('jm', (-160, 0, 160))]
        V = [('jg', (-160, 0)), ('qc', (-160, 0))]
        CW = 6.8                       # 路口斑马线中心到路口中心
        self.crossings = []
        for road, mids in H + V:
            fr = ROADS[road]
            js = [-80, 80]
            hmax = END if road in ('xy', 'jm') else 80 - 5.0
            # 路口斑马线、停止线、箭头
            for j0 in js:
                jid = {('xy', -80): 'J_nw', ('xy', 80): 'J_ne', ('jm', -80): 'J_sw', ('jm', 80): 'J_se', ('jg', -80): 'J_sw', ('jg', 80): 'J_nw', ('qc', -80): 'J_se', ('qc', 80): 'J_ne'}[(road, j0)]
                for d in (-1, 1):
                    if road in ('jg', 'qc') and j0 == 80 and d == 1:
                        continue
                    self.zebra(fr, j0 + d * CW)
                    self.crossings.append((road, j0 + d * CW, 4.0, jid))
                    dirn = -d                      # 驶向路口的方向
                    u = j0 + d * 10.0
                    self.paint(fr, u, u + d * .35, -dirn * .12, -dirn * 3.40)
                    T = jid in T_JUNC
                    if road in ('jg', 'qc'):
                        kind = 'lr' if T else 'slr'
                    elif T:
                        kind = 'sr' if dirn > 0 else 'sl'
                    else:
                        kind = 'slr'
                    self.arrow(fr, j0 + d * 18.2, dirn, kind)
            # 街区口子前的斑马线
            for m in mids:
                if road == 'xy' and m == 0:
                    continue
                self.zebra(fr, m)
                self.crossings.append((road, float(m), 4.0, ''))
                for dirn in (1, -1):
                    u = m - dirn * 3.2
                    self.paint(fr, u, u - dirn * .35, -dirn * .12, -dirn * 3.40)
                    for q in (13.5, 23.5):
                        self.diamond(fr, m - dirn * q, dirn)
            # 中心线：路口和斑马线附近实线，其余虚线
            ends = [(-END, -80), (-80, 80)] + ([(80, END)] if road in ('xy', 'jm') else [])
            for a, b in ends:
                a2 = a + 10.4 if a in js else a + 9.6
                b2 = b - 10.4 if b in js else b - 9.6
                ms = [m for m in mids if a < m < b][0]
                half = 9.2 if (road == 'xy' and ms == 0) else 3.6
                for lo, hi, solid_lo, solid_hi in ((a2, ms - half, a in js, True), (ms + half, b2, True, b in js)):
                    s0 = lo + (14 if solid_lo else 0)
                    s1 = hi - (14 if solid_hi else 0)
                    if solid_lo:
                        self.solid(fr, lo, s0 - 1.2, 0, .15, 'yellow')
                    if solid_hi:
                        self.solid(fr, s1 + 1.2, hi, 0, .15, 'yellow')
                    if s1 - s0 > 3:
                        self.dashes(fr, s0, s1, 0, .15, 2.6, 2.6, 'yellow')
            # 路缘内侧白实线（东西向两条主路）
            if road in ('xy', 'jm'):
                for sgn in (1, -1):
                    cuts = [(m - (9.4 if road == 'xy' and m == 0 else 2.6), m + (9.4 if road == 'xy' and m == 0 else 2.6)) for m in mids]
                    if road == 'xy' and sgn > 0:
                        cuts += [(x + d * CW - 2.4, x + d * CW + 2.4) for x in js for d in (-1, 1)]
                    else:
                        cuts += [(x - 9.4, x + 9.4) for x in js]
                    bus = -31 if sgn > 0 else 31
                    cuts += [(bus - 7.6, bus + 7.6)]
                    x = -END + 10
                    for c0, c1 in sorted(cuts) + [(END - 10, None)]:
                        if c0 > x + .5:
                            self.solid(fr, x, c0, sgn * 3.5, .12, 'white')
                        x = c1 if c1 is not None else x
        # 公交停靠站
        for road in ('xy', 'jm'):
            fr = ROADS[road]
            for uc, sgn in ((-31, 1), (31, -1)):
                dirn = -sgn
                for v in (.62, 3.52):
                    self.dashes(fr, uc - 7.4, uc + 7.4, sgn * v, .14, 1.0, .7, 'yellow')
                for u in (uc - 7.47, uc + 7.47):
                    self.paint(fr, u - .07, u + .07, sgn * .55, sgn * 3.59, 'yellow')
                self.ground_text(fr, uc - dirn * 3.95, dirn, '公交站', 1.75, 2.15, .55, 'yellow', vc=2.07)
        # 南北向两条路的路缘白线
        for road in ('jg', 'qc'):
            for sgn in (1, -1):
                for a, b in ((-222.0, -90.6), (-69.4, 69.4)):
                    x = a
                    for c0, c1 in [(m - 2.6, m + 2.6) for m in (-160, 0) if a < m < b] + [(b, None)]:
                        self.solid(ROADS[road], x, c0, sgn * 3.5, .12, 'white')
                        x = c1
        self.school()
        self.junction_marks()
        self.dead_ends()
        self.patches()

    def school(self):
        fr = ROADS['xy']
        us = uniq(CHUNKS, -9, 9)
        for a, b in zip(us[:-1], us[1:]):
            for i in range(8):
                v0 = -3.7 + 7.4 * i / 8
                self.paint(fr, a, b, v0, v0 + 7.4 / 8, 'pink', .005)
        self.zebra(fr, 0, 8.0, 8, .52, 3.62, z=.012)
        self.crossings.append(('xy', 0.0, 8.0, ''))
        for d in (1, -1):
            for u in (4.55, 8.7):
                self.paint(fr, d * u, d * (u + .16), -3.7, 3.7, 'white', .012)
            for i, v in enumerate((-2.75, -.95, .95, 2.75)):
                self.blossom(fr, d * 6.7, v, .74 if i % 2 else .60, .012, 20 * i + (0 if d > 0 else 36))
            dirn = -d
            sg = -dirn
            self.paint(fr, d * 9.4, d * 9.75, sg * .12, sg * 3.40)
            # 大字：学校前慢行
            self.ground_text(fr, d * 28.6, dirn, '学校前慢行', 2.15, 2.75, .75)
            # 两侧三角齿
            for i in range(10):
                u = d * (11.2 + 1.9 * i)
                for s2 in (1, -1):
                    if (d == 1 and s2 == -1 and i >= 6) or (d == -1 and s2 == 1 and i >= 6):
                        continue          # 公交站位那一侧不画
                    t = [(u - .42, s2 * 3.40), (u + .42, s2 * 3.40), (u, s2 * 2.98)]
                    if s2 > 0:
                        t = t[::-1]
                    self.paint_poly(fr, [t], 'white')
            # 减速横带：越靠近越密
            u = 30.0
            for i, g in enumerate((.95, 1.15, 1.4, 1.7, 2.05, 2.45)):
                self.paint(fr, d * u, d * (u + .5), sg * .2, sg * 3.38, 'pink')
                u += g
            self.digits(fr, d * 44.6, dirn, '30')

    # ---- 断头前的提示：掉头箭头、道口叉形标
    def dead_ends(self):
        for road, d, u in (('xy', -1, -203.5), ('xy', 1, 206.5), ('jm', -1, -203.5), ('jm', 1, 206.5), ('jg', -1, -198.0), ('qc', -1, -198.0)):
            self.arrow(ROADS[road], u, d, 'u')
        for road in ('jg', 'qc'):
            fr, d = ROADS[road], -1
            # 叉形标：两条斜杠，左「铁」右「路」
            u0, L, hw, b = -208.0, 6.0, 1.08, .20
            q = b * math.hypot(L, 2 * hw) / L
            for sg in (1, -1):
                pts = [(-sg * hw - q, 0), (-sg * hw + q, 0), (sg * hw + q, L), (sg * hw - q, L)]
                if sg > 0:
                    self.paint_poly(fr, [self.lane_map(u0, d, pts)])
                else:          # 另一条在交叉处断开
                    f = lambda y: hw - 2 * hw * y / L
                    gap = q * L / (2 * hw) + .04
                    for y0, y1 in ((0, L / 2 - gap), (L / 2 + gap, L)):
                        self.paint_poly(fr, [self.lane_map(u0, d, [(f(y0) - q, y0), (f(y0) + q, y0), (f(y1) + q, y1), (f(y1) - q, y1)])])
            self.ground_text(fr, u0 - (L - 1.35) / 2, d, '铁', .72, 1.35, 0, vc=2.0 - .92)
            self.ground_text(fr, u0 - (L - 1.35) / 2, d, '路', .72, 1.35, 0, vc=2.0 + .92)
            # 停止线：一粗一细
            self.paint(fr, -224.3, -224.75, .12, 3.40)
            self.paint(fr, -223.8, -223.95, .12, 3.40)
            # 三组减速横线，每组两排短白块
            for u in (-206.0, -216.6, -220.4):
                for du in (0, .55):
                    for i in range(5):
                        self.paint(fr, u - du, u - du - .28, .32 + .64 * i, .32 + .64 * i + .40)

    # ---- 路面补丁：管线开挖后回填的规整方块，四周灌缝
    def patches(self):
        rng = np.random.default_rng(23)
        spots = [('xy', -122, -1.9, 5.2, 2.2), ('xy', 106, 2.0, 3.4, 2.4), ('xy', 178, -1.7, 6.4, 1.6), ('xy', -190, 1.8, 4.2, 2.6), ('jm', -140, 1.9, 5.8, 2.0), ('jm', -176, -2.0, 3.2, 2.8),
                 ('jm', 52, 1.9, 4.6, 2.2), ('jm', 118, -1.8, 6.0, 1.8), ('jm', 188, 2.0, 3.8, 2.4), ('jg', -126, -1.9, 4.4, 2.4), ('jg', -36, 1.9, 6.2, 1.9), ('jg', 40, -2.0, 3.6, 2.6),
                 ('qc', -112, 1.9, 5.0, 2.2), ('qc', -30, -1.9, 4.2, 2.6), ('qc', 26, 1.9, 6.0, 1.8), ('jg', -184, 1.9, 5.0, 2.2), ('qc', -182, -1.9, 4.6, 2.2)]
        for road, u, v, lu, lv in spots:
            fr = ROADS[road]
            o, dk = rng.random(2), float(rng.uniform(.88, .93))
            a, b, c, d = u - lu / 2, u + lu / 2, v - lv / 2, v + lv / 2
            s = .045

            def q(u0, u1, v0, v1, z, R, k_=1.0):
                P = [fr.p(u0, v0, z), fr.p(u1, v0, z), fr.p(u1, v1, z), fr.p(u0, v1, z)]
                self.k.quads(P, [[0, 1, 2, 3]], [[(self.auv(*p[:2])[0] * k_ + o[0], self.auv(*p[:2])[1] * k_ + o[1]) for p in P]], 'M_asphalt', R=[[R] * 4], ao=False, th=1.0)
            q(a, b, c, d, .004, dk, 1.0)
            for e in ((a - s, b + s, c - s, c), (a - s, b + s, d, d + s), (a - s, a, c, d), (b, b + s, c, d)):
                q(*e, .005, .66)

    def digits(self, fr, u_near, dirn, s, w=.78, h=2.9, gap=.22):
        tot = len(s) * w + (len(s) - 1) * gap
        for i, c in enumerate(s):
            x0 = -tot / 2 + i * (w + gap)
            lp = glyph(c)
            xs = [p[0] for l_ in lp for p in l_]
            lo, hi = min(xs), max(xs)
            ys = [p[1] for l_ in lp for p in l_]
            y0, y1 = min(ys), max(ys)
            self.paint_poly(fr, [self.lane_map(u_near, dirn, [(x0 + w * (x - lo) / (hi - lo), h * (y - y0) / (y1 - y0)) for x, y in l_]) for l_ in lp])

    def junction_marks(self):
        w = Fr(0, 0, 0)
        for j, (jx, jy) in JUNC.items():
            if j == 'J_se':       # 黄色网状线
                fr = Fr(jx, jy, 0)
                a = 3.55
                for v in (-a, a):
                    self.paint(fr, -a, a, v - .1, v + .1, 'yellow')
                    self.paint(fr, v - .1, v + .1, -a + .1, a - .1, 'yellow', ZM)
                t = .10
                A = a - .1
                for c in np.arange(-5.4, 5.5, 1.35):
                    for sg in (1, -1):
                        # 直线 y = sg*x + c 的窄条，裁在方框内
                        pts = clip_strip(sg, c, t, A)
                        if pts:
                            if sg > 0:
                                self.paint_poly(fr, [pts], 'yellow', ZM)
                            else:
                                # 与前一组相交处断开，避免叠在一起
                                for seg in split_cross(c, t, A, np.arange(-5.4, 5.5, 1.35)):
                                    self.paint_poly(fr, [seg], 'yellow', ZM)
                continue
            # 左转导向线：贴着左转弧的内侧，四条不相交
            quad = [(-7, -7, 0, 90), (7, -7, 90, 180), (7, 7, 180, 270), (-7, 7, 270, 360)]
            for i, (cx, cy, a0, a1) in enumerate(quad):
                # 从 (cx,cy) 所在象限的入口左转：丁字路口没有北口
                if j in T_JUNC and i in (2, 3):
                    continue
                self.arc_dashes(jx + cx, jy + cy, 7.45, a0 + 25, a1 - 25)
            if j not in T_JUNC:
                ring = lambda r, n=24: [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
                self.paint_poly(Fr(jx, jy, 0), [ring(.62), ring(.44)[::-1]])

    # ============================================================ 碰撞地面
    def collision(self):
        c = self.c

        def quad(P):
            c.quads(P, [[0, 1, 2, 3]], [[(0, 0)] * 4], 'col', ao=False)

        def strip(fr, u0, u1, v0, v1, z):
            quad([fr.p(u0, v0, z[0]), fr.p(u1, v0, z[1]), fr.p(u1, v1, z[2]), fr.p(u0, v1, z[3])])
        # 车行道：整条平面，路口处拼上转角
        for r in ('xy', 'jm'):
            strip(ROADS[r], -END, END, -CURB, CURB, [0] * 4)
        for r in ('jg', 'qc'):
            strip(ROADS[r], -END, -84, -CURB, CURB, [0] * 4)
            strip(ROADS[r], -76, 76, -CURB, CURB, [0] * 4)
        for sd in self.sides:
            fr, s = sd.fr, sd.s
            br = []
            for u0, u1, f0, f1, _ in sd.zones:
                br += [u0 - f0, u0, u1, u1 + f1]
            us = uniq(br, sd.a, sd.b)
            for u0, u1 in zip(us[:-1], us[1:]):
                z = lambda u, w: sd.h(u, w)
                flat = sd.low((u0 + u1) / 2) == 0
                rows = [(CURB, WALK)] if flat else [(CURB, 5.58), (5.58, WALK)]
                for w0, w1 in rows:
                    P = [fr.p(u0, s * w0, z(u0, w0)), fr.p(u1, s * w0, z(u1, w0)), fr.p(u1, s * w1, z(u1, w1)), fr.p(u0, s * w1, z(u0, w1))]
                    quad(P if s > 0 else P[::-1])
                P = [fr.p(u0, s * CURB, 0), fr.p(u1, s * CURB, 0), fr.p(u1, s * CURB, z(u1, CURB)), fr.p(u0, s * CURB, z(u0, CURB))]
                quad(P if s > 0 else P[::-1])
        n = 6
        for j, (jx, jy) in JUNC.items():
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                if j in T_JUNC and sy > 0:
                    continue
                a0 = {(1, 1): 180, (-1, 1): 270, (-1, -1): 0, (1, -1): 90}[(sx, sy)]
                cx, cy = jx + WALK * sx, jy + WALK * sy
                P = lambda r, i, z: (cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n)), z)
                q = (jx + CURB * sx, jy + CURB * sy, 0)
                for i in range(n):
                    c.add([P(0, 0, YS), P(1.42, i, YS), P(1.42, i + 1, YS)], [(0, 1, 2)], [[(0, 0)] * 3], 'col', ao=False)
                    quad([P(1.42, i, YS), P(3.0, i, LOW_Z), P(3.0, i + 1, LOW_Z), P(1.42, i + 1, YS)])
                    quad([P(3.0, i, LOW_Z), P(3.0, i, 0), P(3.0, i + 1, 0), P(3.0, i + 1, LOW_Z)])
                    c.add([q, P(3.0, i + 1, 0), P(3.0, i, 0)], [(0, 1, 2)], [[(0, 0)] * 3], 'col', ao=False)


def clip_strip(sg, c, t, A):
    """方框 |x|,|y|<=A 内、以直线 y=sg*x+c 为中心、半宽 t 的条带（凸多边形）。"""
    poly = [(-A, -A), (A, -A), (A, A), (-A, A)]
    k = math.sqrt(2) * t

    def cut(P, f):
        out = []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            fa, fb = f(a), f(b)
            if fa >= 0:
                out.append(a)
            if fa * fb < 0:
                s = fa / (fa - fb)
                out.append((a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1])))
        return out
    P = cut(poly, lambda p: p[1] - (sg * p[0] + c - k))
    P = cut(P, lambda p: (sg * p[0] + c + k) - p[1]) if P else []
    ar = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2 if len(P) > 2 else 0
    return P if ar > .02 else None


def split_cross(c, t, A, cs):
    """反向斜线 y=-x+c 与正向斜线 y=x+c2 相交处挖掉，返回剩余小段。"""
    base = clip_strip(-1, c, t, A)
    if not base:
        return []
    segs = [base]
    k = math.sqrt(2) * t
    for c2 in cs:
        new = []
        for P in segs:
            for f in (lambda p: p[1] - (p[0] + c2 + k), lambda p: (p[0] + c2 - k) - p[1]):
                out = []
                for i in range(len(P)):
                    a, b = P[i], P[(i + 1) % len(P)]
                    fa, fb = f(a), f(b)
                    if fa >= 0:
                        out.append(a)
                    if fa * fb < 0:
                        s = fa / (fa - fb)
                        out.append((a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1])))
                if len(out) > 2:
                    ar = sum(out[i][0] * out[(i + 1) % len(out)][1] - out[(i + 1) % len(out)][0] * out[i][1] for i in range(len(out))) / 2
                    if ar > .004:
                        new.append(out)
        segs = new
    return segs


# ================================================================ 字形轮廓
_glyph = {}


def glyph(ch, size=420, tol=1.5):
    """描出一个字的轮廓：[[(x,y)...]...]，坐标 0–1，y 向上；外圈逆时针，内圈顺时针。"""
    if ch in _glyph:
        return _glyph[ch]
    im = Image.new('L', (size, size), 0)
    ImageDraw.Draw(im).text((size / 2, size / 2), ch, font=font(size * .94), fill=255, anchor='mm', stroke_width=2)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.3))).astype(float) / 255
    a[0, :] = a[-1, :] = a[:, 0] = a[:, -1] = 0
    loops = [rdp_closed(lp, tol) for lp in contours(a, .5)]
    loops = [lp for lp in loops if len(lp) >= 3 and abs(area(lp)) > size * size * 2e-4]
    out = [[(x / size, 1 - y / size) for x, y in lp] for lp in loops]
    pts = [p for lp in out for p in lp]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    out = [[((x - (x0 + x1) / 2) + .5, (y - (y0 + y1) / 2) + .5) for x, y in lp] for lp in out]
    _glyph[ch] = out
    return out


def area(P):
    return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2


def contours(a, lv):
    """移动方格法，亚像素等值线。"""
    b = a >= lv
    code = b[:-1, :-1] * 1 + b[:-1, 1:] * 2 + b[1:, 1:] * 4 + b[1:, :-1] * 8
    ys, xs = np.nonzero((code > 0) & (code < 15))
    seg = {}

    def ed(x, y, e):
        if e == 0:
            t = (lv - a[y, x]) / (a[y, x + 1] - a[y, x])
            return (0, y, x), (x + t, y)
        if e == 1:
            t = (lv - a[y, x + 1]) / (a[y + 1, x + 1] - a[y, x + 1])
            return (1, y, x + 1), (x + 1, y + t)
        if e == 2:
            t = (lv - a[y + 1, x]) / (a[y + 1, x + 1] - a[y + 1, x])
            return (0, y + 1, x), (x + t, y + 1)
        t = (lv - a[y, x]) / (a[y + 1, x] - a[y, x])
        return (1, y, x), (x, y + t)
    table = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 5: [(3, 0), (1, 2)], 6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)], 9: [(2, 0)],
             10: [(0, 1), (2, 3)], 11: [(2, 1)], 12: [(1, 3)], 13: [(1, 0)], 14: [(0, 3)]}
    pos = {}
    for y, x in zip(ys, xs):
        for e0, e1 in table[int(code[y, x])]:
            k0, p0 = ed(x, y, e0)
            k1, p1 = ed(x, y, e1)
            seg[k0] = k1
            pos[k0], pos[k1] = p0, p1
    loops = []
    while seg:
        k0 = next(iter(seg))
        lp, k = [], k0
        while k in seg:
            lp.append(pos[k])
            k = seg.pop(k)
        loops.append(lp)
    return loops


def rdp_closed(P, tol):
    P = np.array(P)
    if len(P) < 4:
        return [tuple(p) for p in P]
    i0 = int(np.argmin(P[:, 0] + P[:, 1]))
    P = np.roll(P, -i0, 0)
    i1 = int(np.argmax(((P - P[0]) ** 2).sum(1)))

    def rdp(Q):
        a, b = Q[0], Q[-1]
        d = b - a
        L = np.hypot(*d)
        dist = np.abs(d[0] * (Q[:, 1] - a[1]) - d[1] * (Q[:, 0] - a[0])) / L if L > 1e-9 else np.hypot(*(Q - a).T)
        i = int(np.argmax(dist))
        if dist[i] > tol:
            return rdp(Q[:i + 1])[:-1] + rdp(Q[i:])
        return [tuple(a), tuple(b)]
    A = rdp(P[:i1 + 1])
    B = rdp(np.concatenate([P[i1:], P[:1]]))
    return A[:-1] + B[:-1]
