"""远看用的简模：同样的切块名、同样的贴图，只留大面、斑马线、中心线、信号杆和断头围挡的轮廓。"""
import math

import numpy as np

from ground import CHUNKS, CURB, END, JUNC, ROADS, T_JUNC, WALK, YS, uniq
from kit import Fr
from textures import PAVE_PERIOD, TRIM_PERIOD


def build_far(k, g):
    q4 = [[0, 1, 2, 3]]

    def flat(fr, u0, u1, v0, v1, z, mat, uvf, R=1.0):
        c = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        k.quads([fr.p(u, v, z) for u, v in c], q4, [[uvf(u, v) for u, v in c]], mat, ao=False, th=1.0, R=[[R] * 4])
    au = lambda fr: (lambda u, v: g.auv(*fr.p(u, v)[:2]))
    for r in ('xy', 'jm'):
        us = uniq(CHUNKS, -END, END)
        for a, b in zip(us[:-1], us[1:]):
            flat(ROADS[r], a, b, -CURB, CURB, 0, 'M_asphalt', au(ROADS[r]))
    for r in ('jg', 'qc'):
        for a, b in ((-END, -84), (-76, 76)):
            us = uniq(CHUNKS, a, b)
            for u0, u1 in zip(us[:-1], us[1:]):
                flat(ROADS[r], u0, u1, -CURB, CURB, 0, 'M_asphalt', au(ROADS[r]))
    for sd in g.sides:
        s = sd.s
        us = uniq(CHUNKS + ([-30, 30] if sd.road == 'xy' else []), sd.a, sd.b)
        for a, b in zip(us[:-1], us[1:]):
            st = sd.style((a + b) / 2)
            v = sorted((s * CURB, s * WALK))
            f = lambda u, w: (u / PAVE_PERIOD, g.pv(st, (abs(w) - CURB) / 3.0))
            flat(sd.fr, a, b, v[0], v[1], YS, 'M_pave', f)
            P = [sd.fr.p(a, s * CURB, 0), sd.fr.p(b, s * CURB, 0), sd.fr.p(b, s * CURB, YS), sd.fr.p(a, s * CURB, YS)]
            uv = [(a / TRIM_PERIOD, g.tr('curb', 0)), (b / TRIM_PERIOD, g.tr('curb', 0)), (b / TRIM_PERIOD, g.tr('curb', .4)), (a / TRIM_PERIOD, g.tr('curb', .4))]
            if s < 0:
                P, uv = P[::-1], uv[::-1]
            k.quads(P, q4, [uv], 'M_trim', ao=False, th=1.0)
    n = 4
    for j, (jx, jy) in JUNC.items():
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            if j in T_JUNC and sy > 0:
                continue
            a0 = {(1, 1): 180, (-1, 1): 270, (-1, -1): 0, (1, -1): 90}[(sx, sy)]
            cx, cy = jx + WALK * sx, jy + WALK * sy
            A = [math.radians(a0 + 90 * i / n) for i in range(n + 1)]
            P = [(cx + 3 * math.cos(t), cy + 3 * math.sin(t)) for t in A]
            rc = k.atlas['trim']['slab']
            m = ((rc[0] + rc[2]) / 2, (rc[1] + rc[3]) / 2)
            k.add([(cx, cy, YS)] + [(x, y, .02) for x, y in P], [(0, i + 1, i + 2) for i in range(n)], [[m] * 3] * n, 'M_trim', ao=False, th=60)
            Q = (jx + CURB * sx, jy + CURB * sy, 0)
            V = [Q] + [(x, y, 0) for x, y in P]
            k.add(V, [(0, i + 2, i + 1) for i in range(n)], [[g.auv(*V[t][:2]) for t in (0, i + 2, i + 1)] for i in range(n)], 'M_asphalt', ao=False, th=1.0)
    white, yellow = k.atlas['trim']['white'], k.atlas['trim']['yellow']

    def stripe(fr, u0, u1, v0, v1, rc):
        m = ((rc[0] + rc[2]) / 2, (rc[1] + rc[3]) / 2)
        flat(fr, u0, u1, v0, v1, .02, 'M_trim', lambda u, v: m)
    for road, u, width, _ in g.crossings:
        for i in range(6):
            v = -3.5 + 1.28 * i
            stripe(ROADS[road], u - width / 2, u + width / 2, v, v + .6, white)
    for r in ROADS:
        for a, b in ((-END + 9, -91), (-69, 69)) + (((91, END - 9),) if r in ('xy', 'jm') else ()):
            for u0, u1 in zip(uniq(CHUNKS, a, b)[:-1], uniq(CHUNKS, a, b)[1:]):
                stripe(ROADS[r], u0, u1, -.09, .09, yellow)
    flat(ROADS['xy'], -9, 9, -3.7, 3.7, .012, 'M_trim', lambda u, v: ((u + 9) / TRIM_PERIOD, g.tr('pink', .5)))

    def post(x, y, w, h, sw, z=YS, d=None):
        k.box(x, y, z, w, d or w, h, sw, 0, skip=('-z',))
    for j, (jx, jy) in JUNC.items():
        T = j in T_JUNC
        for rot, cx, cy in ((0, 1, 1), (90, -1, 1), (180, -1, -1), (270, 1, -1)):
            x, y = (4.40 * cx, 4.74) if T and cy > 0 else (6.65 * cx, 6.65 * cy)
            with k.item(jx + x, jy + y, 0, rot):
                k.base = None
                post(0, 0, .15, 6.3, 'navy')
                if not (T and rot == 180):
                    reach = (2.74 if rot == 90 else 2.40 if rot == 0 else 4.65) if T else 4.65
                    k.box(-reach / 2, 0, 6.28, reach, .10, .10, 'navy', 0)
                    k.box(-reach, 0, 5.6, 1.4, .2, .62, 'black', 0)
                k.box(.8, 0, 3.32, 1.36, .04, .42, 'green' if rot in (90, 270) else 'blue', 0)
    for fr, B, kind in ((Fr(-END, 80, 180), -8.6, 'w'), (Fr(-END, -80, 180), -8.6, 'w'), (Fr(END, 80, 0), -5.4, 'e'), (Fr(END, -80, 0), -5.4, 'e'), (Fr(-80, -END, 270), -4.9, 's'), (Fr(80, -END, 270), -4.9, 's')):
        cx, cy, _ = fr.p(B, 0)
        with k.item(cx, cy, 0, fr.deg):
            k.base = None
            if kind == 'w':
                for v in (-5.5, 5.5):
                    k.box(0, v, YS, .08, 2.8, 2.1, 'white', 0, skip=('-z',))
                for v in (-6.85, 6.85):
                    k.box(-B / 2, v, YS, -B, .08, 2.1, 'white', 0, skip=('-z',))
                k.box(-1.05, 0, 0, .4, 7.7, .8, 'red', 0, skip=('-z',))
                k.box(0, 0, 0, .05, 7.8, 2.0, 'green_d', 0, skip=('-z',))
            elif kind == 'e':
                for v in (-6.46, 6.46):
                    k.box(-1.9, v, YS, .8, .8, 3.4, 'cream', 0, skip=('-z',))
                    k.box(2.0, v * 1.043, YS, 6.7, .3, 1.1, 'navy', 0, skip=('-z',))
                k.box(-.15, 0, 0, .4, 7.7, .8, 'red', 0, skip=('-z',))
            else:
                k.box(0, 0, .95, .08, 8.7, .11, 'red', 0)
                for v in (-4.62, 4.62):
                    k.box(0, v, YS, .45, .45, 1.1, 'yellow', 0, skip=('-z',))
                for v in (-5.05, 5.05):
                    k.box(-1.15, v, YS, .12, .12, 4.0, 'yellow', 0, skip=('-z',))
                k.box(2.35, 5.56, YS, 1.9, 1.9, 2.4, 'cream', 0, skip=('-z',))
                k.box(2.35, 5.56, 2.55, 2.4, 2.4, .5, 'blue_d', 0, skip=('-z',))
    # 电线杆那一侧的垂线，远看只留三根
    from street import wire
    for r, s, us in (('jg', 1, [-222, -196, -170, -146, -120, -96, -64, -38, -12, 14, 40, 66]), ('jm', -1, [-95, -123, -151, -177, -205, -222])):
        for a, b in zip(us[:-1], us[1:]):
            p, q = ROADS[r].p(a, s * 4.7), ROADS[r].p(b, s * 4.7)
            with k.item((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0):
                k.base = None
                c = np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0])
                for z in (8.62, 6.55):
                    wire(k, np.array([p[0], p[1], z]) - c, np.array([q[0], q[1], z]) - c, .45, .025, seg=4)
