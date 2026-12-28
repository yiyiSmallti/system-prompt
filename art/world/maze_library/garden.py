"""静默书库：三区「夜读温室」的书树厅和前庭，头目厅「未寄出室」。

角度 a 一律是世界方位（东 0、逆时针）；从圆心往外看，右手边是角度变小的方向。
"""
import math
import numpy as np
import level as L
import kit as K
from kit import facing, Frame, UPV
import world as W
from world import wq, vw, flat, ground, runner, medallion, drift, page_ring, portal, leaves, lever, term, upper, wall_side, star, NAVY, R, H, MOON, COOL, WARM, yaw_of

COUNT = ('big_tree', 'tree_hall', 'court', 'facade', 'boss_wall', 'boss_dome', 'boss_desk', 'boss_shell', 'grove', 'glass_dome', 'envelope_gate')
U = L.UP; MAIL_W, MAIL_H = .32, .25

def PT(c, a, r, z): t = math.radians(a); return np.array([c[0] + r * math.cos(t), c[1] + r * math.sin(t), z])
def panel(c, a0, a1, apo, z=0.0, inward=True):
    """正多边形圆筒的一段平板：(Frame, 弦长)。"""
    t = math.radians((a0 + a1) / 2); s = -1 if inward else 1; return facing(c[0] + apo * math.cos(t), c[1] + apo * math.sin(t), z, math.degrees(math.atan2(s * math.cos(t), s * math.sin(t)))), 2 * apo * math.tan(math.radians((a1 - a0) / 2))
def arc_box(g, c, a0, a1, r0, r1, z0, z1, n, strip, top, rng, ao=(.7, 1), ends=True):
    """弧形长盒：环凳、花坛边、圆台。"""
    A = np.linspace(a0, a1, n + 1); ar = math.radians((a1 - a0) / n)
    for p, q in zip(A, A[1:]):
        wq(g, [PT(c, p, r0, z1), PT(c, p, r1, z1), PT(c, q, r1, z1), PT(c, q, r0, z1)], g.suv(top, r1 - r0, ar * r1, rng), 'M_Trim', ao[1])
        wq(g, [PT(c, p, r1, z0), PT(c, q, r1, z0), PT(c, q, r1, z1), PT(c, p, r1, z1)], g.suv(strip, ar * r1, z1 - z0, rng), 'M_Trim', (ao[0], ao[0], ao[1], ao[1])); wq(g, [PT(c, q, r0, z0), PT(c, p, r0, z0), PT(c, p, r0, z1), PT(c, q, r0, z1)], g.suv(strip, ar * r0, z1 - z0, rng), 'M_Trim', (ao[0], ao[0], ao[1], ao[1]))
    if ends: wq(g, [PT(c, a0, r0, z0), PT(c, a0, r1, z0), PT(c, a0, r1, z1), PT(c, a0, r0, z1)], g.suv(strip, r1 - r0, z1 - z0, rng), 'M_Trim', ao[1]); wq(g, [PT(c, a1, r1, z0), PT(c, a1, r0, z0), PT(c, a1, r0, z1), PT(c, a1, r1, z1)], g.suv(strip, r1 - r0, z1 - z0, rng), 'M_Trim', ao[1])
def lamp_post(w, x, y, z, rng, h=3.5, s=1.5):
    g = w.g; F = facing(x, y, z, 0); g.lathe(F, [(.26, 0), (.22, .16), (.09, .34), (.055, .6), (.05, h - .3), (.13, h)], 7, 'iron', ao=(.7, 1)); g.lathe(F, [(.075, h * .55), (.10, h * .55 + .06), (.075, h * .55 + .12)], 7, 'brass'); K.lantern_body(g, F.at(0, h + .06, 0), s); w.lamp((x, y, z + h + .4), 9, WARM, 'lantern'); w.ccyl(x, y, .24, z, z + 2.4, 6, False)
def beam_len(x, y, z0):
    """月光柱从地面往上，走到玻璃顶或四壁前就收住。"""
    C = L.TREE; d = (-.42 / .76, -.50 / .76); h = 6.0
    while h < 24:
        px, py, z = abs(x + d[0] * h - C[0]) + 1.5, abs(y + d[1] * h - C[1]) + 1.5, z0 + h - (U + 13.5)
        if max(px, py) > 17.0 or z > 0 and math.hypot(px, py) ** 2 / 17.2 ** 2 + (z / 8.6) ** 2 > .97: break
        h += .25
    return h
def beam(g, x, y, z0, h, r):
    """月光柱：两层斜着的淡光筒套在一起，从哪边看都一样宽，中间亮、边上淡。"""
    d = np.array([-.42, -.50, .76]) / .76 * h; n = 12; c = np.array([x, y, z0]); T = [np.array([math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0]) for i in range(n + 1)]
    for f in (1.0, .60):
        for p, q in zip(T, T[1:]): wq(g, [c + p * r * f, c + q * r * f, c + q * r * f * .66 + d, c + p * r * f * .66 + d], (0, 0, 1, 1), 'M_Beam')
def letter(g, F, w, key=None, rng=None, two=False, b=0.0, ao=1.0):
    """一封信：平放或插着的信封，中心在原点，面朝 +z。"""
    h = w * .64; r = g.uvr('glow', key or rng.choice(('letter', 'letter', 'letter2'))); g.quad(F, (-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0), r, 'M_Glow', ao, 0, b)
    if two: g.quad(F, (w / 2, -h / 2, -.008), (-w / 2, -h / 2, -.008), (-w / 2, h / 2, -.008), (w / 2, h / 2, -.008), r, 'M_Glow', ao * .97, 0, b)
def heap(g, F, r, h, n, rng):
    """信堆：矮丘上压着一封封信。"""
    g.lathe(F, [(r, 0), (r * .74, h * .42), (r * .36, h * .84), (0, h)], 9, 'pages', ao=(.70, .95, 1), vert=False); sl = math.degrees(math.atan2(h, r))
    for _ in range(n):
        a = rng.uniform(0, 360); q = math.sqrt(rng.random()); y = float(np.interp(q, (0, .36, .74, 1.0, 1.3), (h, h * .84, h * .42, 0, 0))); G = F.at(yaw=a).at(0, y + rng.uniform(.012, .05), r * q * 1.06, pitch=90 - sl * .9 * (q < .98)).at(roll=rng.uniform(0, 360)); letter(g, G.at(pitch=rng.uniform(-9, 9), yaw=rng.uniform(-9, 9)), rng.uniform(.26, .36) * (1 if r < .5 else 1.22), None, rng, b=rng.random())

# ==================================================================== 书树厅
def big_tree(w):
    """地标：一棵由书架拧成的大树。八条根一直长成八根枝，根与根之间是十七层弧形书架。"""
    g = w.g; rng = R('bigtree'); C = L.TREE; hs, rs = (0, .5, 1.4, 3.5, 6.0, 8.2, 9.8), (3.2, 2.9, 2.6, 2.35, 2.3, 2.5, 3.0); rd = lambda h: float(np.interp(h, hs, rs)); tw = lambda h: 5.6 * h; P = lambda a, r, h: PT(C, a + tw(h), r, U + h); rows = np.linspace(.62, 9.3, 18); th = .055; pool = []
    for i, (h0, h1) in enumerate(zip(rows, rows[1:])):
        hh = h1 - h0 - th; kk = 1 / (hh / K.RPX * K.TEX); d = .80 + .20 * min(1, i / 3); r0, r1 = rd(h0) - .03, rd(h1) - .03
        for k in range(8):
            row = rng.choice(K.ROWSET[rng.choice(('pale', 'warm', 'pale', 'warm', 'cool'))]); u = rng.random(); v0, v1 = 1 - (row + 1) * K.RPX / K.TEX + 1.5 / K.TEX, 1 - row * K.RPX / K.TEX - 1 / K.TEX; ln = math.radians(18) * r0
            for s in (0, 1):
                a0, a1 = 45 * k + 4.5 + 18 * s, 45 * k + 4.5 + 18 * (s + 1); wq(g, [P(a0, r0, h0 + th), P(a1, r0, h0 + th), P(a1, r1, h1), P(a0, r1, h1)], (u + ln * s * kk, v0, u + ln * (s + 1) * kk, v1), 'M_Books', (d, d, d * .82, d * .82)); wq(g, [P(a0, r0 + .11, h0), P(a1, r0 + .11, h0), P(a1, r0 + .11, h0 + th), P(a0, r0 + .11, h0 + th)], g.suv('edge', ln, th, rng), 'M_Trim', d)
                if h0 < 2.2: wq(g, [P(a0, r0 + .11, h0 + th), P(a1, r0 + .11, h0 + th), P(a1, r0, h0 + th), P(a0, r0, h0 + th)], g.suv('wood_l', ln, .11, rng), 'M_Trim', (d, d, d * .7, d * .7))
                else: wq(g, [P(a0, r0, h0), P(a1, r0, h0), P(a1, r0 + .11, h0), P(a0, r0 + .11, h0)], g.suv('wood_d', ln, .11, rng), 'M_Trim', (d * .6, d * .6, d * .8, d * .8))
            if i < 14:
                for _ in range(2): a = 45 * k + rng.uniform(8, 37); r = r0 + .05; p, q = P(a, r, h0 + th + hh * rng.uniform(.62, .8)), P(a + .9, r, h0 + th + hh * .72); q[2] = p[2]; up = np.array([0, 0, rng.uniform(.08, .13)]); wq(g, [p, q, q + up, p + up], g.uvr('glow', 'slip' if rng.random() < .7 else 'slip2'), 'M_Glow', 1, None, 0, rng.random())
    ends = []
    for k in range(8):                                                                       # 根 → 干 → 枝，一根管子长到头
        a = 45 * k; j, e = rng.uniform(-6, 6), rng.uniform(-1, 1); t = a + tw(8.2); pts = [PT(C, a - 18, 4.75, U - .06), PT(C, a - 11, 3.85, U + .20), PT(C, a - 4, 3.15, U + .68)] + [P(a, rd(h) + .05, h) for h in (1.6, 3.2, 4.9, 6.6, 8.2)] + [PT(C, t + 6, 3.6, U + 9.9), PT(C, t + 12 + j, 5.7, U + 11.5 + .4 * e), PT(C, t + 15 + j, 8.3, U + 12.9 + .8 * e), PT(C, t + 12 + 2 * j, 11.0, U + 14.3 + 1.3 * e)]
        g.tube(pts, [.09, .27, .42, .41, .37, .35, .35, .40, .48, .38, .26, .09], 7, 'bark', ao=(.68, .9, 1, .95, 1, 1), ulen=5); ends.append((pts, k)); g.tube([PT(C, a + 14, 4.45, U - .05), PT(C, a + 8, 3.6, U + .16), PT(C, a + 2, 3.0, U + .75)], [.07, .20, .22], 5, 'bark', ao=(.66, .85), rot=18)
    F = facing(*C, U, 180); g.lathe(F, [(2.9, 9.2), (2.3, 10.4), (1.2, 11.8), (.5, 13.4)], 10, 'bark', ao=(.8, 1), vert=True); balls = []
    for pts, k in ends:
        a = 45 * k + tw(8.2) + 15; balls += [(pts[-1] + [0, 0, .3], 2.7), (pts[-2] + [0, 0, 1.4], 2.5)]
        for sg in (-1, 1): e = PT(C, a + sg * rng.uniform(17, 24), rng.uniform(8.6, 10.8), U + rng.uniform(14.6, 17.4)); m = (pts[-3] + e) / 2 + [0, 0, .5]; g.tube([pts[-3], m, e], [.26, .17, .06], 5, 'bark'); balls.append((e, rng.uniform(2.2, 2.7)))
        balls.append((PT(C, a - 8, 6.0, U + 15.6 + rng.uniform(-.6, .9)), 2.6))
    for k in range(5): a = 72 * k + 20; e = PT(C, a, 3.0, U + 18.2 + rng.uniform(-.5, .8)); g.tube([PT(C, a, .3, U + 11.6), PT(C, a, 1.6, U + 15), e], [.34, .22, .08], 5, 'bark'); balls.append((e, 2.8))
    balls.append((PT(C, 0, 0, U + 20.0), 2.9))
    for i, (p, r) in enumerate(balls): K.leafball(g, p, r, rng, 8, ('leafA', 'leafB') if i % 3 else ('leafA', 'leafB', 'leafC'), down=i % 2 == 1)
    for pts, k in ends:                                                                      # 枝上挂灯
        p = pts[-2] if k % 2 else pts[-3]; dr = rng.uniform(4.8, 6.2); K.hang_lantern(g, facing(*p, 0), dr, 1.25, rng); w.lamp(p - [0, 0, dr - .3], 10, WARM, 'lantern')
        for t in (rng.uniform(.12, .38), rng.uniform(.55, .85)): q = pts[-2] + (pts[-1] - pts[-2]) * t; d2 = rng.uniform(2.0, 4.6); g.tube([q, q - [0, 0, d2]], .008, 3, 'brass'); g.page(facing(*(q - [0, 0, d2 + .2]), rng.uniform(0, 360)), .34, .44, f'note{rng.randrange(8)}', .1, b=rng.random())
    w.ccyl(*C, 3.55, U, U + 12, 14, False)

def glass_dome(g, C, z, r, h, rng, n=16):
    """玻璃穹顶：铁肋、横圈、淡蓝玻璃，方厅四角是木平顶。"""
    T = np.linspace(0, math.pi / 2, 7); prof = [(max(1.1, r * math.cos(t)), z + h * math.sin(t)) for t in T]
    for i in range(n):
        a, b = 360 / n * i, 360 / n * (i + 1); g.tube([PT(C, a, q, y) for q, y in prof], [.20, .18, .16, .15, .14, .13, .12], 5, 'iron', ao=(.9, 1))
        for (q0, y0), (q1, y1) in zip(prof, prof[1:]): wq(g, [PT(C, a, q0, y0), PT(C, b, q0, y0), PT(C, b, q1, y1), PT(C, a, q1, y1)], (0, 0, 1, 1), 'M_Glass')
    F = facing(*C, 0, 180); [g.band(F.at(0, y, 0), q + .02, .10, .10, 32, strip='iron') for q, y in (prof[2], prof[4])]; g.band(F.at(0, z + .1, 0), r + .25, .55, .5, 32, strip='brass'); g.lathe(F, [(0, z + h - .1), (1.25, z + h - .1), (1.25, z + h + .1), (.7, z + h + .5), (.25, z + h + 1.2), (.3, z + h + 1.6), (0, z + h + 2.2)], 10, 'brass')
    for k in range(4): E = facing(*C, 0, 90 * k); g.quad(E, (-17.9, z, 17.9), (17.9, z, 17.9), (17.9, z + .35, 17.9), (-17.9, z + .35, 17.9), g.suv('edge', 35.8, .35, rng))
    for k in range(4):
        for i in range(8):
            q = lambda t: (C[0] + 17.9 * math.cos(t) / max(abs(math.cos(t)), abs(math.sin(t))), C[1] + 17.9 * math.sin(t) / max(abs(math.cos(t)), abs(math.sin(t)))); p = lambda t: (C[0] + (r - .2) * math.cos(t), C[1] + (r - .2) * math.sin(t)); t0, t1 = math.radians(90 * k + 11.25 * i), math.radians(90 * k + 11.25 * (i + 1)); a, b, c, d = p(t0), q(t0), q(t1), p(t1); wq(g, [(*d, z), (*c, z), (*b, z), (*a, z)], g.suv('wood_d', 1.7, 2.5, rng), 'M_Trim', .62); wq(g, [(*a, z + .35), (*b, z + .35), (*c, z + .35), (*d, z + .35)], g.suv('wood', 1.7, 2.5, rng), 'M_Trim', .9)

def tree_hall(w):
    g = w.g; rng = R('treehall'); cx, cy = C = L.TREE; ao = lambda x, y: min(.46 + .54 * min(1, min(17.5 - abs(x - cx), 17.5 - abs(y - cy)) / 2.0), .55 + .45 * min(1, max(0, math.hypot(x - cx, y - cy) - 3.6) / 2.4)); ground(g, cx - 17.5, cx + 17.5, cy - 17.5, cy + 17.5, U, 'M_FloorNight', ao, 14, 14)
    for (c, d), k in {((1, 13), 'W'): 'window', ((5, 15), 'E'): 'window', ((2, 16), 'N'): 'banner', ((4, 12), 'S'): 'clock', ((4, 16), 'N'): 'window', ((2, 12), 'S'): 'board'}.items(): w.niche[(c, d)] = k
    for (c, r) in sorted(L.TREEC):
        for d in 'NESW':
            if w.nb((c, r), d) in L.TREEC or not w.wall((c, r), d): continue
            wall_side(w, (c, r), d, 'night', U, 'tree'); F = w.frame((c, r), d); q = R('te', c, r, d)
            if ((c, r), d) not in w.niche:
                if q.random() < .45: K.rail(g, F, -2.75, 2.75, rng=q); x = q.uniform(-1.5, 1.5); K.ladder(g, F.at(x, 0, 0), q); w.fbox(F, x - .3, x + .3, 0, 2.2, .6, 1.33, 'flrt')
                for x in (-2.0, .3, 1.9):
                    if q.random() < .6: K.bush(g, F.at(x + q.uniform(-.4, .4), 0, .82), q.uniform(.9, 1.5), q.uniform(.5, .9), q, n=2)
                if q.random() < .6: K.ivy(g, F.at(q.uniform(-2, 2), H - .1, .74), q.uniform(.8, 1.1), q.uniform(2.0, 4.2), q)
    for i in range(1, 5):                                                                    # 四壁的树形立柱
        for x, y, s in ((cx - 17.5 + 7 * i, cy - 17.5, 'b'), (cx - 17.5 + 7 * i, cy + 17.5, 'f'), (cx - 17.5, cy - 17.5 + 7 * i, 'r'), (cx + 17.5, cy - 17.5 + 7 * i, 'l')): K.bark_post(g, facing(x, y, U, 180), 13.2, rng, s)
    for c in (4, 5): upper(w, facing(L.cx(c), 84.0, U, 180), H, 13.5, 'moon', R('hallS', c))          # 南面实心格上方，从外面也看得到
    big_tree(w); glass_dome(g, C, U + 13.5, 17.2, 8.6, rng)
    # 树根花坛、环凳、检索终端
    arc_box(g, C, 0, 360, 4.95, 5.2, U, U + .24, 32, 'stone', 'stone', rng, ends=False); w.ccyl(cx, cy, 5.2, U, U + .24, 20)
    for i in range(30): a = rng.uniform(0, 360); r = rng.uniform(4.0, 4.75); K.bush(g, facing(*PT(C, a, r, U)[:2], U, rng.uniform(0, 360)), rng.uniform(.8, 1.25), rng.uniform(.5, .85), rng, n=2)
    for i in range(26): a = rng.uniform(0, 360); r = rng.uniform(3.9, 4.85); K.flower(g, facing(*PT(C, a, r, U)[:2], U + rng.uniform(.45, .8), 0).at(pitch=rng.uniform(-30, 30), roll=rng.uniform(-30, 30)), rng.uniform(.14, .24), rng, rng.choice(('mum0', 'mum0', 'mum1')))
    for a0, a1 in ((-38, 8), (28, 74), (106, 152), (172, 218)):
        arc_box(g, C, a0, a1, 6.55, 7.05, U + .40, U + .47, 5, 'edge', 'wood_l', rng, (.9, 1)); [arc_box(g, C, a - 1.2, a + 1.2, 6.62, 6.98, U, U + .40, 1, 'wood', 'wood', rng, (.55, .8)) for a in (a0 + 4, (a0 + a1) / 2, a1 - 4)]
        for a, b in zip(np.linspace(a0, a1, 4), np.linspace(a0, a1, 4)[1:]): q = [PT(C, a, 6.5, U + .47), PT(C, a, 7.1, U + .47), PT(C, b, 7.1, U + .47), PT(C, b, 6.5, U + .47)]; w.cq(q); w.cq([q[1] - [0, 0, .47], q[2] - [0, 0, .47], q[2], q[1]]); w.cq([q[3] - [0, 0, .47], q[0] - [0, 0, .47], q[0], q[3]])
        for q, s in ((a0, 1), (a1, -1)): v = [PT(C, q, 6.5, U), PT(C, q, 7.1, U), PT(C, q, 7.1, U + .47), PT(C, q, 6.5, U + .47)]; w.cq(v if s > 0 else v[::-1])
        m = (a0 + a1) / 2; K.book_stack(g, facing(*PT(C, m + 14, 6.8, 0)[:2], U + .47, 0), rng.randint(2, 5), rng); K.open_book(g, facing(*PT(C, m - 12, 6.8, 0)[:2], U + .47, m), .46, .32, rng)
    for i, a in enumerate((-15, 51, 129, 195)): w.spot(f'sit_tree_{i + 1}', 'sit', '书树环凳', PT(C, a, 6.85, U + .47), 90 - a)
    term(w, 'term3', facing(cx, 95.75, U, 180))
    for x, y, yw, cl in ((cx - 13.6, cy + 13.6, 135, 'wine'), (cx + 13.6, cy - 13.6, 315, 'blue'), (cx - 13.6, cy - 13.6, 45, 'blue')): F = facing(x, y, U, yw); medallion(g, x + F.z[0] * .7, y + F.z[1] * .7, U + .014, 2.1, 12); K.armchair(g, F, rng, cl); K.floor_lamp(g, F.at(.85, 0, -.05), rng); K.side_table(g, F.at(-.85, 0, .1), rng); K.book_stack(g, F.at(-.85, .62, .1), 3, rng); w.fbox(F, -1.15, 1.1, 0, 1.0, -.45, .5); w.lamp(F.p(.85, 1.8, .2), 6.5); w.spot(f'sit_tree_n{int(yw)}', 'sit', '树下扶手椅', F.p(0, .52, .1), yw)
    K.globe(g, facing(cx + 13.4, cy + 13.4, U, 225), .8, rng); w.ccyl(cx + 13.4, cy + 13.4, 1.0, U, U + 2, 8); K.spill(g, facing(cx + 10.2, cy + 15.2, U, 0), .9, 11, rng); w.ccyl(cx + 10.2, cy + 15.2, .6, U, U + .7, 6)
    for x, y in ((cx - 9.6, cy + 1.5), (cx + 8.8, cy - 6.4), (cx + 4.8, cy + 10.4), (cx - 6.0, cy - 10.6)): r = rng.uniform(1.2, 1.7); beam(g, x, y, U + .02, beam_len(x, y, U), r); flat_glow(g, x, y, U + .02, r * 1.08)
    page_ring(w, 'A_Pages_Tree', C, 6.5, 13.5, U + 3.2, U + 13.0, 40, 120, 1); drift(g, rng, C, 14, U + 2.6, U + 9, 14); w.spot('look_tree', 'look', '巨大的书树', (cx, 88.2, U), 0); w.lamp((cx, cy - 6.5, U + 3.0), 11, MOON); w.lamp((cx, cy + 6.5, U + 3.0), 11, MOON)
    for x, y in ((cx - 4.2, 85.2), (cx + 4.2, 85.2), (cx - 4.2, 117.8), (cx + 4.2, 117.8)): K.pot_mums(g, facing(x, y, U, 0), rng, 1.25, .75); w.ccyl(x, y, .34, U, U + 1.4, 6)

def flat_glow(g, x, y, z, r):
    """光柱落在地上的一小片亮。"""
    for k, f in enumerate((1.0, .72, .46)):
        Q = [(x + r * f * math.cos(t), y + r * f * math.sin(t), z + .003 * k) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]; [wq(g, [(x, y, z + .003 * k), Q[i], Q[i + 1], Q[(i + 2) % 16]], (0, 0, 1, 1), 'M_Beam') for i in range(0, 16, 2)]

def grove(w):
    """三区的实心格：书架顶上长出一片小树林。"""
    g = w.g
    for cell in sorted(w.solid):
        if cell[1] < 10: continue
        rng = R('grove', cell); x, y = L.cx(cell[0]) + rng.uniform(-.8, .8), L.cy(cell[1]) + rng.uniform(-.8, .8); a = rng.uniform(0, 72); K.tree_pier(g, facing(x, y, U + H, 0), 2.4, rng, [a + 72 * i for i in range(5)], rng.uniform(1.15, 1.4), rng.uniform(5.2, 6.4), 3)

# ==================================================================== 前庭
def court(w):
    g = w.g; rng = R('court'); X0, X1, Y0, Y1 = 6.2, 12.2, 77.2, 91.0
    def ao(x, y):
        d = min(17.5 - abs(x), 98.0 - y); a = .5 + .5 * min(1, max(0, d) / 1.8); q = max(X0 - abs(x), abs(x) - X1, Y0 - y, y - Y1); return min(a, .62 + .38 * min(1, max(0, q) / 1.2))
    ground(g, -17.5, 17.5, 70, 98, U, 'M_FloorNight', ao, 16, 12); runner(g, (0, 71.0), (0, 81.0), U + .014); runner(g, (0, 87.0), (0, 97.2), U + .014); medallion(g, 0, 84.0, U + .02, 3.5, 18)
    for sg in (-1, 1):
        for r in (11, 12, 13): c = 7 if sg < 0 else 11; wall_side(w, (c, r), 'W' if sg < 0 else 'E', 'night', U, 'court')
        # 南缘石栏杆：俯瞰一区
        xs = np.linspace(3.75, 17.0, 5)
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            p, q = ((sg * a, 70.12, U), (sg * b, 70.12, U)); K.balustrade(g, p, q, rng, gap=.46, style='stone', ends=(True, i == 3), post=.17)
            if i in (1, 3): K.post_lantern(g, facing(sg * b, 70.12, U + 1.2, 0), rng, 1.35); w.lamp((sg * b, 70.6, U + 1.8), 7, kind='lantern')
        # 花坛：石缘、菊丛、一棵书页树
        x0, x1 = sorted((sg * X0, sg * X1)); m = ((x0 + x1) / 2, (Y0 + Y1) / 2)
        for a, b, c, d in ((x0, x1, Y0, Y0 + .4), (x0, x1, Y1 - .4, Y1), (x0, x0 + .4, Y0 + .4, Y1 - .4), (x1 - .4, x1, Y0 + .4, Y1 - .4)): F = facing((a + b) / 2, (c + d) / 2, U, 180); g.cbox(F, -(b - a) / 2, (b - a) / 2, 0, .50, -(d - c) / 2, (d - c) / 2, .04, 'stone', ao=(.62, 1), rng=rng)
        g.quad(facing(*m, U + .40, 180), (-(x1 - x0) / 2, 0, (Y1 - Y0) / 2), ((x1 - x0) / 2, 0, (Y1 - Y0) / 2), ((x1 - x0) / 2, 0, -(Y1 - Y0) / 2), (-(x1 - x0) / 2, 0, -(Y1 - Y0) / 2), g.suv('bark', 6, 13.8, rng), ao=.6); w.cbox(x0, x1, Y0, Y1, U, U + .5)
        for i in range(34): x, y = rng.uniform(x0 + .7, x1 - .7), rng.uniform(Y0 + .7, Y1 - .7); K.bush(g, facing(x, y, U + .38, rng.uniform(0, 360)), rng.uniform(.9, 1.5), rng.uniform(.5, .95), rng, n=2)
        for i in range(26): x, y = rng.uniform(x0 + .6, x1 - .6), rng.uniform(Y0 + .6, Y1 - .6); K.flower(g, facing(x, y, U + rng.uniform(.9, 1.3), 0).at(pitch=rng.uniform(-28, 28), roll=rng.uniform(-28, 28)), rng.uniform(.14, .26), rng, rng.choice(('mum0', 'mum0', 'mum1')))
        K.tree_pier(g, facing(m[0], m[1], U + .3, 0), 3.4, rng, [20 + 72 * i for i in range(5)], 1.35, 6.4, 4); w.ccyl(*m, .8, U, U + 4, 8, False)
        for y in (Y0 + .2, Y1 - .2): lamp_post(w, sg * (X0 - .75), y, U, rng)
        w.spot(f'sit_court_{"w" if sg < 0 else "e"}', 'sit', '花坛石沿', (sg * (X0 + .18), 84.6, U + .50), 270 if sg > 0 else 90)
        # 前庭靠墙的长椅和掉落的书
        F = facing(sg * 16.4, 84.0, U, 270 if sg > 0 else 90); g.cbox(F, -1.3, 1.3, .38, .46, -.24, .24, .02, 'wood_l', bottom=True, rng=rng, edge='edge'); [g.cbox(F, x - .07, x + .07, 0, .38, -.2, .2, .015, 'stone', ao=(.6, .9), rng=rng) for x in (-1.0, 1.0)]; w.fbox(F, -1.3, 1.3, 0, .46, -.24, .24); K.book_stack(g, F.at(.9, .46, 0), 4, rng)
    page_ring(w, 'A_Pages_Court', (0, 84), 3.0, 11.0, U + 3.4, U + 11.0, 30, 100, -1); w.spot('photo_overlook', 'photo', '俯瞰开架阅览', (-10.6, 71.1, U), 180); w.lamp((0, 84, U + 4), 10, MOON)
    F = facing(0, 70.0, U, 180); portal(w, F, 'stone', sign='short', back='short', lights=False, key='short3'); leaves(w, 'short3', F); lever(w, 'open3', facing(4.75, 70.42, U, 0))
    for sg in (-1, 1): g.cbox(facing(sg * 3.35, 70.0, U, 180), -.42, .42, 0, 8.4, -.56, .56, .05, 'stone', ao=(.62, 1), rng=rng); w.cbox(*sorted((sg * 3.4, sg * 3.8)), 69.38, 70.62, U, U + 8.4); G = facing(sg * 3.35, 70.0, U, 180); g.cbox(G, -.54, .54, 0, .62, -.68, .68, .05, 'stone', ao=(.6, .95), rng=rng); g.cbox(G, -.47, .47, 6.9, 7.45, -.61, .61, .03, 'frieze', bottom=True, rng=rng, edge='brass'); g.cbox(G, -.56, .56, 8.4, 8.74, -.70, .70, .05, 'stone', bottom=True, ao=(.85, 1), rng=rng); K.post_lantern(g, G.at(0, 8.74, 0), rng, 1.5); w.lamp((sg * 3.35, 70, U + 9.4), 8, kind='lantern')

def facade(w):
    """未寄出室的门面：两侧书架开间，中间四根信纸白的柱子托着蜡封山花。"""
    g = w.g; rng = R('facade'); y = 98.0; TOP = 12.6
    for c in (7, 8, 10, 11):
        F = facing(L.cx(c), y, U, 180); ni = c in (8, 10); K.wall_face(g, F, 5.9, H, 'night', R('fac', c), void=(-1.5, 1.5, 5.38) if ni else None, top=False); upper(w, F, H, TOP, 'moon', R('facu', c), cap=False)
        if ni: K.NICHES['window'](g, F, R('facn', c)); w.fbox(F, -1.5, 1.5, 0, 2.2, .6, .9, 'flrt'); w.lamp(F.p(0, 2.6, 1.0), 6, MOON)
        else: K.pot_mums(g, F.at(-1.2, 0, 1.0), rng, 1.2, .72); K.pot_mums(g, F.at(1.2, 0, 1.0), rng, 1.2, .72); w.fbox(F, -1.6, 1.6, 0, 1.3, .6, 1.35, 'flrt')
    F = facing(0, y, U, 180)
    for sg in (-1, 1):
        for x in (3.62, 10.5, 17.02): g.cbox(F, sg * x - .46, sg * x + .46, 0, 1.1, .0, .92, .04, 'wood', ao=(.6, .95), rng=rng, back=False, edge='edge'); g.cbox(F, sg * x - .37, sg * x + .37, 1.1, TOP - .5, .0, .80, .05, 'pilaster', ao=(.95, 1), rng=rng, back=False); g.cbox(F, sg * x - .46, sg * x + .46, TOP - .5, TOP, .0, .92, .04, 'frieze', ao=(.9, 1), rng=rng, back=False, edge='brass')
        a, b = sorted((sg * 7.1, sg * 17.5)); K.cornice(g, F, a, b, TOP + .8, rng, z=.72); O = lambda *v: v if sg > 0 else v[::-1]; [g.quad(F, *O((sg * 17.5, y0, z1), (sg * 17.5, y0, 0), (sg * 17.5, y1, 0), (sg * 17.5, y1, z2)), g.suv('wood', .8, .4, rng), ao=.85) for y0, y1, z1, z2 in ((TOP + .18, TOP + .54, .75, .75), (TOP + .54, TOP + .8, .75, .92))]; xs = [7.1, 9.2, 11.3, 13.4, 17.5]; yb = [min(y + 7.5, L.BOSS[1] - math.sqrt(16.95 ** 2 - x * x)) if x < 16.9 else y + 7.5 for x in xs]
        for (p, u), (q, v) in zip(zip(xs, yb), zip(xs[1:], yb[1:])): V = [(sg * p, y, U + TOP + .8), (sg * q, y, U + TOP + .8), (sg * q, v, U + TOP + .8), (sg * p, u, U + TOP + .8)]; wq(g, V if sg > 0 else V[::-1], g.suv('wood_d', q - p, 6.5, rng), 'M_Trim', .8)
        for x in (9.0, 13.0, 17.0): K.post_lantern(g, F.at(sg * x, TOP + .8, .3), rng, 1.5)
        # 侧翼：从走廊看过来也是书墙
        G = facing(sg * 17.5, y + 3.75, U, 90 if sg > 0 else 270); K.tall_rows(g, G, 7.5, H - .4, TOP + .3, rng, ('pale', 'cool'), (.9, .7), posts=3); G2 = facing(sg * 15.6, y + 7.5, U, 0); K.tall_rows(g, G2, 3.9, H, TOP + .3, rng, ('pale', 'cool'), (.9, .7), posts=3)
    # 柱廊
    for sg in (-1, 1):
        for x in (4.45, 6.15): G = F.at(sg * x, 0, 1.95); g.cbox(G, -.62, .62, 0, .40, -.62, .62, .04, 'stone', ao=(.6, 1), rng=rng); g.lathe(G, [(.56, .40), (.58, .52), (.46, .70), (.42, 1.0), (.37, 7.7)], 12, 'cream', ao=(.8, 1, 1), vert=True); g.lathe(G, [(.40, 7.7), (.46, 7.78), (.40, 7.86)], 12, 'brass'); g.lathe(G, [(.37, 7.86), (.44, 8.1), (.64, 8.5)], 12, 'cream', ao=(1, .85)); g.cbox(G, -.66, .66, 8.5, 8.72, -.66, .66, .03, 'stone', bottom=True, rng=rng); w.ccyl(*G.p(0, 0, 0)[:2], .56, U, U + 5, 8, False)
        w.lamp(F.p(sg * 5.3, 3.4, 2.8), 7)
    X = 7.0; g.cbox(F, -X, X, 8.72, 9.25, .1, 2.62, .03, 'wood', bottom=True, ao=(.85, 1), rng=rng, back=False, over={'d': 'wood_d'}); g.cbox(F, -X + .1, X - .1, 9.25, 10.15, .1, 2.50, .03, 'frieze', ao=(.95, 1), rng=rng, back=False); g.cbox(F, -X - .25, X + .25, 10.15, 10.5, .1, 2.86, .06, 'crown', bottom=True, rng=rng, back=False, edge='brass'); ap = 13.5; g.tri(F, (-X, 10.5, 2.42), (X, 10.5, 2.42), (0, ap - .1, 2.42), ((0, g.st['wine'][0]), (3.5, g.st['wine'][0]), (1.75, g.st['wine'][1])), ao=(.8, .8, 1))
    for sg in (-1, 1):                                                                       # 山花斜檐和屋面
        a, b = (sg * (X + .35), 10.5), (0, ap + .15); q = lambda p, z, dy=0: (p[0], p[1] + dy, z); O = lambda *v: v if sg < 0 else v[::-1]
        g.quad(F, *O(q(a, 2.86, 0), q(b, 2.86, -.38), q(b, 2.86, .08), q(a, 2.86, .42)), g.suv('crown', 7.8, .42, rng)); g.quad(F, *O(q(a, 2.86, .42), q(b, 2.86, .08), q(b, -1.6, .08), q(a, -1.6, .42)), g.suv('blue', 7.8, 4.4, rng), ao=.95); g.quad(F, *O(q(b, 2.86, -.38), q(a, 2.86, 0), q(a, 2.40, 0), q(b, 2.40, -.38)), g.suv('wood_d', 7.8, .4, rng), ao=.6)
        g.quad(F, *((sg * (X + .35), 10.5, 2.86), (sg * (X + .35), 10.5, -1.6), (sg * (X + .35), 10.92, -1.6), (sg * (X + .35), 10.92, 2.86))[::1 if sg > 0 else -1], g.suv('edge', 4.4, .4, rng)); K.post_lantern(g, F.at(sg * 6.7, 10.9, 2.5), rng, 1.3)
    D = Frame(F.p(0, 11.72, 2.44), F.x, F.z, F.y * -1); g.lathe(D, [(1.02, 0), (1.06, .10), (.92, .17), (.86, .10), (0, .12)][:4], 18, 'wine', ao=(.8, 1)); g.disc(D, .88, .11, 18, strip='wine', ao=(.95, .9)); u = g.uvr('foliage', 'mum0'); r = .80; g.quad(F, (-r, 11.72 - r, 2.62), (r, 11.72 - r, 2.62), (r, 11.72 + r, 2.62), (-r, 11.72 + r, 2.62), u, 'M_Foliage'); g.sign(F.at(0, 9.62, 2.62), 4.2, 1.31, 'boss', t=.12); g.lathe(F.at(0, ap + .2, 2.4), [(.28, 0), (.12, .12), (.24, .5), (.10, .9), (0, 1.3)], 8, 'brass')
    portal(w, F, 'warm', lights=False, key='gate3', col=False); envelope_gate(w, F)
    for sg in (-1, 1): w.fbox(F, *sorted((sg * 2.55, sg * 17.5)), 0, 9, -.62, .62, 'fblr')
    # 门后的短过道
    for sg in (-1, 1): a, b = (sg * 2.98, y + 3.2), (sg * 2.98, y + .45); a, b = (a, b) if sg > 0 else (b, a); vw(g, a, b, U, U + 7.7, 'panel', rng, (.6, .6, .8, .8)); vw(g, (a[0] - sg * .02, a[1]), (b[0] - sg * .02, b[1]), U, U + .5, 'wood_d', rng, .6); w.cbox(*sorted((sg * 2.62, sg * 4.6)), y + .4, y + 3.35, U, U + 9, 'we')
    wq(g, [(-2.98, y + 3.2, U + 7.7), (2.98, y + 3.2, U + 7.7), (2.98, y + .45, U + 7.7), (-2.98, y + .45, U + 7.7)], g.suv('wood_d', 5.96, 2.75, rng), 'M_Trim', .55); ground(g, -2.98, 2.98, y, y + 3.4, U - .006, 'M_FloorWood', lambda x, y: .62 if abs(x) > 2.9 else .9, 3, 2); runner(g, (0, y - .3), (0, y + 5.6), U + .02)

def envelope_gate(w, F):
    """三号闸门：两扇门合起来是一只巨大的信封，蜡封就在门缝上。"""
    g = w.g; rng = R('envelope'); cw = 5.1; r = cw / 2 - .03; ys = 7.2 - cw / 2; n = 6
    for name, sg in zip(W.OBJ['gate3'], (-1, 1)):
        o = F.p(sg * cw / 2, 0, 0); X = lambda a, b: sorted((sg * a, sg * b)); O = lambda v: v if sg > 0 else v[::-1]
        with g.on(name, o):
            g.cbox(F, *X(.012, r), .04, ys, -.07, .07, .02, 'cream', bottom=True, ao=(.86, 1), rng=rng, edge='edge', over={'b': 'wood', 'l': 'wood', 'r': 'wood'})
            A = [(math.sin(math.pi / 2 * i / n) * r, ys + math.cos(math.pi / 2 * i / n) * r) for i in range(n + 1)]; A[0] = (.012, A[0][1])
            for z, f in ((.07, 1), (-.07, -1)):                                              # 拱形上段：酒红底、黄铜放射条
                for i in range(n): v = [(sg * .012, ys, z), (sg * A[i + 1][0], A[i + 1][1], z), (sg * A[i][0], A[i][1], z)]; v = v if (sg > 0) == (f > 0) else [v[0], v[2], v[1]]; g.tri(F, *v, ((.1, g.st['wine'][0]), (.5, g.st['wine'][1]), (.3, g.st['wine'][1])), ao=.95)
                if f > 0: [g.tube([F.p(sg * .02, ys + .05, .09), F.p(sg * A[i][0] * .97, ys + (A[i][1] - ys) * .97, .09)], .03, 4, 'brass') for i in range(0, n + 1, 2)]
            for i in range(n): a, b = A[i], A[i + 1]; v = [(sg * b[0], b[1], .07), (sg * b[0], b[1], -.07), (sg * a[0], a[1], -.07), (sg * a[0], a[1], .07)]; g.quad(F, *(v if sg > 0 else [v[1], v[0], v[3], v[2]]), g.suv('edge', .14, .7, rng))
            g.box(F, *X(.0, r), ys - .10, ys + .10, -.10, .11, 'brass', 'fbtd', 1, rng); g.box(F, *X(r - .16, r), .04, ys, .07, .11, 'wine', 'fblrt', 1, rng); g.box(F, *X(.012, r - .16), .04, .24, .07, .11, 'wine', 'ft', 1, rng)
            m = ys * .52; T = [(sg * .012, m - .55, .125), (sg * (r - .16), ys - .1, .10), (sg * .012, ys - .1, .10)]; g.tri(F, *(T if sg > 0 else [T[0], T[2], T[1]]), ((.1, g.st['cream'][0]), (.8, g.st['cream'][1]), (.1, g.st['cream'][1])), ao=(1, .9, .9))   # 信封舌
            g.tube([F.p(sg * .012, m - .55, .12), F.p(sg * (r - .16), ys - .1, .10)], .028, 4, 'edge'); g.tube([F.p(sg * (r - .16), .24, .075), F.p(sg * .56, m - .73, .075)], .020, 4, 'edge')
            for y0, y1 in ((.35, 1.95), (2.2, ys - .3)): g.cbox(F.at(yaw=180), *sorted((-sg * .22, -sg * (r - .22))), y0, y1, .07, .10, .02, 'panel', bottom=True, rng=rng, back=False, edge='edge')
            q = .74; c = m - .30; S = [(sg * q * math.sin(t), c + q * math.cos(t)) for t in np.linspace(0, math.pi, 8)]        # 半枚蜡封
            for (x0, y0), (x1, y1) in zip(S, S[1:]): v = [(x0, y0, .13), (x1, y1, .13), (x1 * .86, c + (y1 - c) * .86, .22), (x0 * .86, c + (y0 - c) * .86, .22)]; g.quad(F, *(v[::-1] if sg > 0 else v), g.suv('wine', .3, .15, rng), ao=.95); v = [(0, c, .20), (x1 * .86, c + (y1 - c) * .86, .22), (x0 * .86, c + (y0 - c) * .86, .22)]; g.tri(F, *(v if sg > 0 else [v[0], v[2], v[1]]), g.suv('wine', .3, .3, rng), ao=1)
            u = g.uvr('foliage', 'mum0'); mx = (u[0] + u[2]) / 2; q = .60; g.quad(F, (min(0, sg * q), c - q, .24), (max(0, sg * q), c - q, .24), (max(0, sg * q), c + q, .24), (min(0, sg * q), c + q, .24), (mx, u[1], u[2], u[3]) if sg > 0 else (u[0], u[1], mx, u[3]), 'M_Foliage')
            g.lathe(Frame(F.p(sg * .30, 1.05, .07), F.x, F.z, F.y * -1), [(.07, 0), (.05, .05), (.09, .10), (0, .14)], 8, 'brass')
        cn = 'C_' + name[2:]; w.corigin[cn] = tuple(o); w.fbox(F, *X(0, cw / 2), 0, 6.6, -.10, .10, 'fblrt', cn); w.mover(name, 'turn', [0, 1, 0], 88 * sg, 2.6, 'switch', collider=cn)

# ==================================================================== 头目厅
NB = 32; DA = 360 / NB; TIERS = ((.50, 14), (4.45, 14), (8.40, 14))
def mail(g, F, x0, x1, y0, rows, rng, z=.42, ao=(1, 1)):
    """一片邮格，返回格数。"""
    n = round((x1 - x0) / MAIL_W); u, v = rng.randrange(8) / 8, rng.randrange(8) / 8; g.quad(F, (x0, y0, z), (x1, y0, z), (x1, y0 + rows * MAIL_H, z), (x0, y0 + rows * MAIL_H, z), (u, v, u + n / 8, v + rows / 8), 'M_Mail', (ao[0], ao[0], ao[1], ao[1])); return n * rows

def boss_wall(w):
    g = w.g; C = L.BOSS; cells = 0; ap = 15.0 * math.cos(math.radians(DA / 2)) + .42
    for i in range(NB):
        k = (i + NB // 2) % NB - NB // 2; a = 270 + DA * i; rng = R('mail', i); south = abs(k) <= 1; north = abs(abs(k) - 16) <= 1
        if south: continue
        F, LN = panel(C, a - DA / 2, a + DA / 2, ap, U); hw = LN / 2; rows = [(y, n) for y, n in TIERS if not (north and y > 1)]
        g.quad(F, (-hw, 0, .50), (hw, 0, .50), (hw, .40, .50), (-hw, .40, .50), g.suv('panel', LN, .4, rng), ao=(.55, .55, .9, .9)); g.quad(F, (-hw, .40, .50), (hw, .40, .50), (hw, .50, .42), (-hw, .50, .42), g.suv('edge', LN, .12, rng))
        for t, (y, n) in enumerate(rows):
            cells += mail(g, F, -hw, hw, y, n, rng, ao=((.9, 1), (.92, .92), (.86, .74))[t]); y1 = y + n * MAIL_H; d = (1, .95, .8)[t]
            for _ in range((9, 6, 3)[t]):                                                     # 插出一半的信
                q = -hw + .16 + rng.randrange(9) * LN / 9; p = y + rng.randrange(1, n - 1) * MAIL_H; G = F.at(q, p + .10, .42 + rng.uniform(.03, .07), pitch=rng.uniform(4, 16), yaw=rng.uniform(-8, 8)); ww = .25; r = g.uvr('glow', rng.choice(('letter', 'letter', 'letter2'))); g.quad(G, (-ww / 2, -.07, .05), (ww / 2, -.07, .05), (ww / 2, .09, 0), (-ww / 2, .09, 0), r, 'M_Glow', d, 0, rng.random())
        # 两圈装饰挑廊
        for y in (3.98, 7.93):
            if north and y > 5: continue
            g.quad(F, (-hw, y, .42), (hw, y, .42), (hw * .953, y, 1.12), (-hw * .953, y, 1.12), g.suv('wood_d', LN, .7, rng), ao=(.55, .55, .75, .75)); w0 = hw * .953; g.quad(F, (-w0, y, 1.12), (w0, y, 1.12), (w0, y + .20, 1.16), (-w0, y + .20, 1.16), g.suv('frieze', LN, .22, rng)); g.quad(F, (-w0, y + .20, 1.16), (w0, y + .20, 1.16), (hw, y + .20, .42), (-hw, y + .20, .42), g.suv('wood_l', LN, .7, rng), ao=(1, 1, .7, .7))
            if not north: g.quad(F, (-hw, y + .20, .42), (hw, y + .20, .42), (hw, y + .47, .42), (-hw, y + .47, .42), g.suv('panel', LN, .27, rng), ao=(.6, .6, .9, .9))          # 挑廊和上一层邮格之间的墙裙
            for h0, h1, s in ((.88, .98, 'edge'), (.30, .36, 'brass')): g.box(F, -w0, w0, y + h0, y + h1, 1.04, 1.12, s, 'fbtd', 1, rng)
            for q in np.linspace(-w0 + .16, w0 - .16, 5): g.box(F, q - .018, q + .018, y + .2, y + .90, 1.06, 1.10, 'brass', 'flr', 1, rng)
            G, _ = panel(C, a - DA / 2 - .01, a - DA / 2 + .01, 15.0 + .02, U); g.box(G, -.07, .07, y - .55, y + 1.06, .42, 1.18, 'wood', 'flrtd', (.85, 1), rng)
        G, _ = panel(C, a - DA / 2 - .01, a - DA / 2 + .01, 15.0 + .05, U); top = 12.0 if not (north and k != -15) else 4.0; K.pilaster(g, G, 0, .30, 0, top, 'pilaster', .30, .64, (.8, .95), .04, rng); w.fbox(G, -.17, .17, 0, top, .2, .66, 'flr')
        g.quad(F, (-hw, 11.9, .42), (hw, 11.9, .42), (hw, 11.9, .62), (-hw, 11.9, .62), g.suv('wood_d', LN, .2, rng), ao=.6); g.quad(F, (-hw, 11.9, .62), (hw, 11.9, .62), (hw, 12.5, .62), (-hw, 12.5, .62), g.suv('frieze', LN, .6, rng), ao=.9); g.quad(F, (-hw, 12.5, .62), (hw, 12.5, .62), (hw, 12.95, .95), (-hw, 12.95, .95), g.suv('crown', LN, .5, rng), ao=(.75, .75, .95, .95)); g.quad(F, (-hw, 12.95, .95), (hw, 12.95, .95), (hw, 12.95, -.4), (-hw, 12.95, -.4), g.suv('edge', LN, .5, rng))
        if k % 4 == 2: K.sconce(g, panel(C, a - DA / 2 - .01, a - DA / 2 + .01, 15.05, U)[0], 3.1, .66); w.lamp(PT(C, a - DA / 2, 13.7, U + 3.3), 7)
        w.fbox(F, -hw - .1, hw + .1, 0, 3.5, -.3, .66, 'f'); w.fbox(F, -hw - .1, hw + .1, 3.5, 13, -.3, 1.16, 'fd')
    # 南侧拱门：和邮格墙同高的一面平墙
    rng = R('mails'); y = C[1] - 15.0 * math.cos(math.radians(DA * 1.5)); F = facing(0, y, U, 0); W2 = 2 * 15.0 * math.sin(math.radians(DA * 1.5)) + .1; K.arch_frame(g, F, 5.9, 7.35, -.45, .60, 'edge', 12, rng, t=.28); K.spandrel(g, F, 5.9, 7.35, W2, 7.95, .46, 'wood', rng, 12, .28); cells += mail(g, F, -W2 / 2, W2 / 2, 8.40, 14, rng, ao=(.86, .74)); g.quad(F, (-W2 / 2, 7.95, .46), (W2 / 2, 7.95, .46), (W2 / 2, 8.40, .62), (-W2 / 2, 8.40, .62), g.suv('frieze', W2, .45, rng)); g.quad(F, (-W2 / 2, 8.40, .62), (W2 / 2, 8.40, .62), (W2 / 2, 8.40, .42), (-W2 / 2, 8.40, .42), g.suv('edge', W2, .2, rng))
    g.quad(F, (-W2 / 2, 11.9, .42), (W2 / 2, 11.9, .42), (W2 / 2, 11.9, .62), (-W2 / 2, 11.9, .62), g.suv('wood_d', W2, .2, rng), ao=.6); g.quad(F, (-W2 / 2, 11.9, .62), (W2 / 2, 11.9, .62), (W2 / 2, 12.5, .62), (-W2 / 2, 12.5, .62), g.suv('frieze', W2, .6, rng), ao=.9); g.quad(F, (-W2 / 2, 12.5, .62), (W2 / 2, 12.5, .62), (W2 / 2, 12.95, .95), (-W2 / 2, 12.95, .95), g.suv('crown', W2, .5, rng), ao=(.75, .75, .95, .95)); g.quad(F, (-W2 / 2, 12.95, .95), (W2 / 2, 12.95, .95), (W2 / 2, 12.95, -.4), (-W2 / 2, 12.95, -.4), g.suv('edge', W2, .5, rng))
    for sg in (-1, 1): g.cbox(F, *sorted((sg * 3.3, sg * 4.2)), 0, 7.9, .3, .84, .04, 'pilaster', ao=(.7, 1), rng=rng, back=False); K.sconce(g, F.at(sg * 3.75, 0, .1), 3.2, .76); w.lamp(F.p(sg * 3.7, 3.4, 1.2), 7); w.fbox(F, *sorted((sg * 2.95, sg * 4.6)), 0, 9, -.5, .62, 'flr')
    w.fbox(F, -3.0, 3.0, 7.4, 10, -.5, .62, 'fd')
    # 北面：菊花大花窗
    y = C[1] + 15.0 * math.cos(math.radians(DA * 1.5)); F = facing(0, y, U, 180); g.quad(F, (-W2 / 2, 4.2, .30), (W2 / 2, 4.2, .30), (W2 / 2, 11.9, .30), (-W2 / 2, 11.9, .30), g.suv('wine', W2, 7.7, rng), ao=(.62, .62, .72, .72)); q = 3.25; D = F.at(0, 8.05, .36); u = g.uvr('glow', 'rose'); mx, my, hx, hy = (u[0] + u[2]) / 2, (u[1] + u[3]) / 2, (u[2] - u[0]) / 2, (u[3] - u[1]) / 2; n = 24
    for i in range(0, n, 2): T = [2 * math.pi * (i + j) / n for j in range(3)]; g.quad(D, (0, 0, 0), *[(q * math.cos(t), q * math.sin(t), 0) for t in T], ((mx, my), *[(mx + hx * math.cos(t), my + hy * math.sin(t)) for t in T]), 'M_Glow', 1, 0, .4)
    E = Frame(D.o, D.x, D.z, D.y * -1); g.lathe(E, [(q + .42, 0), (q + .38, .24), (q + .18, .32), (q - .02, .22), (q - .05, 0)], 28, 'brass', ao=(.8, 1)); g.lathe(E, [(.60, 0), (.60, .12), (.46, .12)], 14, 'brass')
    for i in range(12): a = math.pi * i / 6; g.tube([D.p(.55 * math.cos(a), .55 * math.sin(a), .05), D.p(q * math.cos(a), q * math.sin(a), .05)], .04, 4, 'brass')
    for sg in (-1, 1): g.cbox(F, *sorted((sg * 3.75, sg * 4.45)), 4.2, 11.9, .2, .72, .04, 'pilaster', ao=(.8, .95), rng=rng, back=False)
    w.lamp((0, y - 2.0, U + 8), 14, '#FFD0A0'); w.mail_cells = cells

def boss_dome(w):
    g = w.g; rng = R('bossdome'); C = L.BOSS; F = facing(*C, U, 180); r, z, h = 14.62, 12.94, 8.0; prof = [(r * math.cos(t), z + h * math.sin(t)) for t in np.linspace(0, 1.36, 8)]; rt, zt = prof[-1]
    for i in range(16): a0, a1 = 22.5 * i, 22.5 * (i + 1); g.lathe(F, prof[::-1], 2, a0=a0, a1=a1, ao=(1, .95, .88, .80, .72), uv=NAVY(g)); m = math.radians(a0); g.tube([F.p(q * .985 * math.cos(m), y - .04, q * .985 * math.sin(m)) for q, y in prof], .13, 5, 'brass')
    for j in (2, 4): g.band(F.at(0, prof[j][1] - .06, 0), prof[j][0] + .02, .14, .14, 32)
    g.disc(F, rt, zt, 20, 'M_Glow', uvfn=(lambda u: lambda x, y: ((u[0] + u[2]) / 2 + x / rt * (u[2] - u[0]) * .48, (u[1] + u[3]) / 2 + y / rt * (u[3] - u[1]) * .48))(g.uvr('glow', 'moon')), up=False); g.band(F.at(0, zt - .06, 0), rt + .10, .3, .28, 20)
    for i in range(6): a = math.pi * i / 6; g.tube([F.p(rt * math.cos(a), zt - .08, rt * math.sin(a)), F.p(-rt * math.cos(a), zt - .08, -rt * math.sin(a))], .05, 4, 'brass')
    c = np.array([C[0], C[1], U + 9.0])
    for i in range(90): t = rng.uniform(.06, 1.30); q, y = r * math.cos(t), z + h * math.sin(t); a = rng.uniform(0, 6.283); p = np.array(F.p(q * .985 * math.cos(a), y - .05, q * .985 * math.sin(a))); n_ = c - p; star(g, p, n_ / np.linalg.norm(n_), rng.choice((.08, .11, .11, .18, .28)), rng)

def boss_desk(w):
    """正中的圆台：一张亮着灯的写字台，揉皱的纸，写了一半的信。"""
    g = w.g; rng = R('desk'); C = L.BOSS; F = facing(*C, U, 180); f = lambda x, z: ((C[0] + x) / 2.8, (C[1] - z) / 2.8)
    for r0, r1, ao in ((0, 9, (1, 1)), (9, 13, (1, .92)), (13, 14.5, (.92, .56)), (14.5, 15.9, (.56, .45))): g.disc(F, r1, 0, 32, 'M_FloorWood', uvfn=f, r0=r0, ao=ao)
    medallion(g, *C, U + .014, 7.2, 24, 3); g.lathe(F, [(9.6, .002), (9.6, .010), (9.42, .010)], 32, 'brass')
    arc_box(g, C, 0, 360, 2.9, 3.45, U, U + .15, 28, 'edge', 'wood', rng, ends=False); arc_box(g, C, 0, 360, 2.55, 2.95, U + .15, U + .30, 28, 'edge', 'wood', rng, ends=False); medallion(g, *C, U + .312, 2.62, 18); n = 14; Q = [PT(C, 360 * i / n, 1, 0) - [*C, 0] for i in range(n)]
    for a, b in zip(Q, Q[1:] + Q[:1]): c = np.array([*C, 0]); w.cq([c + a * 3.75 + [0, 0, U], c + b * 3.75 + [0, 0, U], c + b * 2.95 + [0, 0, U + .3], c + a * 2.95 + [0, 0, U + .3]]); w.cq([c + a * 2.95 + [0, 0, U + .3], c + b * 2.95 + [0, 0, U + .3], c + [0, 0, U + .3]])
    D = facing(C[0], C[1] + 1.35, U + .30, 180); y = .80                                       # 写字台：两座抽屉柜、皮面、书立
    for sg in (-1, 1): g.cbox(D, *sorted((sg * .55, sg * 1.15)), 0, .70, -.38, .38, .02, 'panel', ao=(.6, .95), rng=rng, over={'l': 'wood', 'r': 'wood'}, edge='edge')
    g.cbox(D, -1.28, 1.28, .70, y, -.48, .48, .025, 'wood_l', bottom=True, ao=(.9, 1), rng=rng, edge='edge'); g.quad(D, (-1.1, y + .004, .36), (1.1, y + .004, .36), (1.1, y + .004, -.36), (-1.1, y + .004, -.36), g.suv('wine', 2.2, .72, rng)); g.cbox(D, -1.20, 1.20, y, y + .34, -.46, -.28, .015, 'wood', ao=(.85, 1), rng=rng, edge='edge')
    B = D.at(yaw=180)                                                                         # 朝椅子的一面是正面：信格、灯、摊开的信
    for i in range(8): letter(g, B.at(-1.0 + i * .285, y + .30, .40, pitch=rng.uniform(4, 14), roll=rng.uniform(-6, 6)), .24, None, rng, True, rng.random())
    K.banker(g, D.at(.72, y, .10), rng, 1.7); K.banker(g, D.at(-.86, y + .34, -.37), rng, .9); K.sheet(g, D.at(-.02, y + .01, .06, yaw=176), .30, .38, rng, 'note3'); K.sheet(g, D.at(-.36, y + .012, .12, yaw=196), .30, .38, rng, 'note1'); K.sheet(g, D.at(.28, y + .014, .18, yaw=160), .28, .36, rng, 'note6'); K.book_stack(g, D.at(-.92, y, .16), 4, rng, w=(.24, .30)); g.lathe(D.at(.36, y, -.12), [(.055, 0), (.06, .06), (.03, .08), (.035, .10), (0, .10)], 8, 'blue'); g.tube([D.p(.36, y + .09, -.12), D.p(.42, y + .34, -.18)], [.006, .016], 4, 'cream')
    heap(g, D.at(-.55, y, .12), .24, .13, 9, rng); K.chair(g, D.at(.25, 0, -1.02, yaw=24), rng); w.fbox(D, -1.3, 1.3, 0, 1.15, -.5, .5); w.ccyl(*D.p(.25, 0, -1.02)[:2], .32, U + .3, U + 1.3, 6)
    for i in range(22): a, q = rng.uniform(0, 360), rng.uniform(1.7, 5.4); p = PT(C, a, q, 0); zz = U + (.30 if q < 2.6 else .15 if q < 3.4 else 0); s = rng.uniform(.055, .085); g.lathe(facing(p[0], p[1], zz + s * .8, rng.uniform(0, 360)).at(pitch=rng.uniform(-40, 40)), [(0, -s), (s * .92, -s * .3), (s * .74, s * .5), (0, s * .94)], 6, mat='M_Glow', uv=g.uvr('glow', f'note{rng.randrange(8)}'), crease=5, ao=(.86, 1), b=rng.random())
    for i in range(70): a, q = rng.uniform(0, 360), 3.7 + 9.6 * rng.random() ** .8; p = PT(C, a, q, U + .018 + .004 * (i % 4)); letter(g, facing(*p, rng.uniform(0, 360)).at(pitch=90), rng.uniform(.26, .36), None, rng, b=rng.random()) if i % 3 else K.sheet(g, facing(*p, rng.uniform(0, 360)), .24, .31, rng)
    for a, r, hh in ((235, 1.5, .85), (302, 1.25, .7), (330, 1.6, .95), (12, 1.2, .6), (58, 1.5, .9), (128, 1.45, .8), (170, 1.25, .65), (205, 1.55, .9)): p = PT(C, a, 13.55, U); heap(g, facing(*p, 270 - a), r, hh, 78, rng); w.ccyl(p[0], p[1], r * .72, U, U + hh * .8, 8)
    for a in (258.75 + 11.25 * 4, 45, 146.25, 191.25): G, _ = panel(C, a - DA / 2, a + DA / 2, 15.13, U); K.rail(g, G, -1.3, 1.3, y=3.78, z=.60, rng=rng); K.ladder(g, G.at(.35, 0, 0), rng, 3.78); w.fbox(G, .0, .7, 0, 2.2, .5, 1.36, 'flrt')
    w.lamp((C[0] - .72, C[1] + 1.2, U + 1.5), 13, '#FFE2A8', 'lantern'); w.lamp((C[0], C[1], U + 6), 14, '#FFE9C8'); page_ring(w, 'A_Letters_1', C, 3.4, 7.6, U + 2.6, U + 15.5, 56, 48, 1, 'letter', (.26, .36)); page_ring(w, 'A_Letters_2', C, 7.0, 11.0, U + 4.2, U + 14.5, 60, 75, -1, 'letter', (.26, .36)); w.spot('look_desk', 'look', '亮着灯的写字台', PT(C, 90, 2.35, U + .3) - [1.35, 0, 0], 126)

def boss_shell(w):
    """头目厅外壳：书墙圆筒、酒红圆顶、黄铜肋。"""
    g = w.g; rng = R('shell'); C = L.BOSS; F = facing(*C, U, 180); ap = 17.0 * math.cos(math.radians(DA / 2))
    for i in range(NB):
        a = 270 + DA * i; G, LN = panel(C, a - DA / 2, a + DA / 2, ap - .3, U, False); q = R('sh', i); s = math.sin(math.radians(a)); y0 = 11.5 if s < -.72 else 5.4
        if i % 2: K.tall_rows(g, G, LN, y0, 14.0, q, ('pale', 'cool', 'warm'), (.85, .95), posts=2, tier=9)
        else: u = g.uvr('glow', 'moon'); g.quad(G, (-LN / 2, y0, .40), (LN / 2, y0, .40), (LN / 2, 14.0, .40), (-LN / 2, 14.0, .40), g.suv('wine', LN, 14 - y0, q), ao=(.8, .8, .95, .95)); zz = max(y0 + .2, 7.6); g.quad(G, (-.72, zz, .44), (.72, zz, .44), (.72, 13.0, .44), (-.72, 13.0, .44), u, 'M_Glow', 1, 0, q.random()); [g.box(G, x - .07, x + .07, zz, 13.0, .40, .56, 'brass', 'flr', 1, q) for x in (-.72, 0, .72)]; g.box(G, -.86, .86, 13.0, 13.2, .40, .62, 'brass', 'flrtd', 1, q)
        for (h0, h1, z0, z1, st) in ((14.0, 14.5, .62, .62, 'frieze'), (14.5, 14.95, .62, .95, 'crown')): g.quad(G, (-LN / 2, h0, z0), (LN / 2, h0, z0), (LN / 2, h1, z1), (-LN / 2, h1, z1), g.suv(st, LN, .5, q), ao=.95)
    prof = [(17.3, 14.95), (17.95, 14.95), (17.75, 15.2), (16.6, 15.35)] + [(16.6 * math.cos(t), 15.35 + 9.4 * math.sin(t)) for t in np.linspace(.12, 1.42, 7)]; g.lathe(F, prof, NB, 'wine', ao=(.85, 1, 1), turns=8)
    for i in range(16): m = math.radians(22.5 * i); g.tube([F.p(q * 1.008 * math.cos(m), y + .03, q * 1.008 * math.sin(m)) for q, y in prof[3:]], .14, 4, 'brass')
    q, y = prof[-1]; T = F.at(0, y - .1, 0); g.lathe(T, [(q + .2, 0), (q, .4), (2.0, .55), (2.0, 3.2), (2.5, 3.4), (2.3, 3.7), (1.1, 5.0), (.22, 5.8), (.32, 6.3), (0, 6.9)], 14, 'brass'); g.lathe(T, [(2.05, .8), (2.05, 3.0)], 14, mat='M_Glow', uv=g.uvr('glow', 'lantern'), b=.6); [g.box(T.at(yaw=360 / 7 * i), -.09, .09, .7, 3.1, 2.0, 2.14, 'brass', 'flr', 1, rng) for i in range(7)]
    for k in range(4):                                                                       # 圆筒与方格之间的角
        for i in range(8):
            t0, t1 = math.radians(90 * k + 11.25 * i), math.radians(90 * k + 11.25 * (i + 1)); s = lambda t: 17.5 / max(abs(math.cos(t)), abs(math.sin(t))); a, b, c, d = [(C[0] + r * math.cos(t), C[1] + r * math.sin(t)) for r, t in ((16.8, t0), (s(t0), t0), (s(t1), t1), (16.8, t1))]
            if min(p[1] for p in (a, b, c, d)) < 104: continue
            wq(g, [(*a, U + H), (*b, U + H), (*c, U + H), (*d, U + H)], g.suv('bark', 3, 3, rng), 'M_Trim', .75)
        if k in (0, 1): t = math.radians(45 + 90 * k); K.tree_pier(g, facing(C[0] + 21.2 * math.cos(t), C[1] + 21.2 * math.sin(t), U + H, 0), 2.4, rng, [72 * i for i in range(5)], 1.1, 5.4, 3)

def build(w):
    tree_hall(w); grove(w); court(w); facade(w); boss_wall(w); boss_dome(w); boss_desk(w); boss_shell(w)
