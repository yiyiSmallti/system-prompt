# -*- coding: utf-8 -*-
"""地面分区、布局清单、公共小件。"""
from kit import *

G0, GL = .12, .17                                  # 铺装面、草坪面
TR = dict(cx=40., h=26., r0=16., r1=23.2, lanes=6, lw=1.2)   # 跑道
PROP_SIZE = dict(vending_a=(1.15, .75, 1.83), vending_b=(1.15, .75, 1.83), bench_wood=(1.6, .6, .8), bench_stone=(1.8, .5, .45), bins=(1.2, .5, 1.),
                 mailbox=(.5, .5, 1.35), bike_a=(.55, 1.7, 1.05), bike_b=(.55, 1.7, 1.05), bike_rack=(2.5, .8, .9), lamp_street=(.4, .4, 6.5), lamp_retro=(.4, .4, 3.8),
                 planter=(1.2, .45, .6), pots=(.9, .5, .6), a_board=(.6, .6, .9), flag=(.5, .5, 2.4), cone=(.35, .35, .7), ac_unit=(.8, .35, .6), notice_board=(1.8, .2, 2.),
                 crates=(.9, .6, .9), boxes=(1., .8, .8), string_lights=(4., .05, .3), cafe_set=(1.6, 1.6, .75), parasol_set=(2.2, 2.2, 2.4), wifi_beacon=(.8, .8, 3.2),
                 sakura_a=(6.6, 6.6, 7.2), sakura_b=(6.4, 6.4, 6.6), sakura_c=(6.8, 6.8, 7.4), sakura_young=(2.8, 2.8, 4.), tree_green_a=(5.6, 5.6, 7.), tree_green_b=(5.4, 5.4, 7.),
                 pine=(4., 4., 8.), ginkgo=(4.6, 4.6, 7.), bush_round=(1., 1., .8), hedge=(2., .7, .9), flowers_a=(1., 1., .3), flowers_b=(1., 1., .3), grass=(.6, .6, .3),
                 truck_small=(1.9, 4.6, 2.2), lantern_red=(.35, .35, .5), fountain_drink=(.4, .4, .95), scooter=(.7, 1.8, 1.1), bollard=(.25, .25, .8))
TREES = ('sakura_a', 'sakura_b', 'sakura_c', 'sakura_young', 'tree_green_a', 'tree_green_b', 'pine', 'ginkgo')
NOSOLID = ('string_lights', 'flowers_a', 'flowers_b', 'grass', 'lantern_red')


class Layout:
    """收 layout.json 的条目。输入 Blender 坐标 (x, y, z)，存 Unity 坐标 [x, z, y]。"""

    def __init__(s):
        s.d = {k: [] for k in ('spawns', 'doors', 'spots', 'stands', 'props', 'lamps', 'sounds', 'movers', 'areas')}
        s.nodes, s.edges, s.nid = [], [], {}
        s.auto = []                                 # 需要落地求高的条目

    @staticmethod
    def u(x, y, z): return [round(x, 3), round(z, 3), round(y, 3)]

    def _put(s, k, e, x, y, z, hint):
        e['pos'] = s.u(x, y, 0 if z is None else z)
        if z is None: s.auto.append((e, x, y, hint))
        s.d[k].append(e)

    def spawn(s, id, x, y, yaw, z=None): s._put('spawns', dict(id=id, pos=None, yaw=yaw), x, y, z, 1.5)
    def door(s, id, name, x, y, z, yaw, width): s._put('doors', dict(id=id, name=name, pos=None, yaw=yaw, width=width), x, y, z, 0)
    def spot(s, id, kind, name, x, y, yaw, z=None, hint=1.5): s._put('spots', dict(id=id, kind=kind, name=name, pos=None, yaw=yaw), x, y, z, hint)
    def stand(s, x, y, yaw, pose='stand', who='student', z=None, hint=1.5): s._put('stands', dict(pos=None, yaw=yaw, pose=pose, who=who), x, y, z, hint)
    def prop(s, id, x, y, yaw=0, z=None, scale=1, hint=1.5): s._put('props', dict(id=id, pos=None, yaw=round(yaw, 1), scale=scale), x, y, z, hint)
    def lamp(s, x, y, z, color='#FFD9A0', range=7, kind='street'): s.d['lamps'].append(dict(pos=s.u(x, y, z), color=color, range=range, kind=kind))
    def sound(s, kind, x, y, r, z=1.5): s.d['sounds'].append(dict(kind=kind, pos=s.u(x, y, z), radius=r))
    def area(s, name, x0, y0, x1, y1): s.d['areas'].append(dict(name=name, center=[round((x0 + x1) / 2, 2), round((y0 + y1) / 2, 2)], size=[round(x1 - x0, 2), round(y1 - y0, 2)]))
    def mover(s, obj, kind, axis, amount, sec, on): s.d['movers'].append(dict(object=obj, kind=kind, axis=axis, amount=amount, seconds=sec, on=on))

    def node(s, n, x, y, z=None, hint=1.5):
        s.nid[n] = len(s.nodes); s.nodes.append(s.u(x, y, 0 if z is None else z))
        if z is None: s.auto.append((s.nodes[-1], x, y, hint))

    def edge(s, w, *ns):
        for a, b in zip(ns, ns[1:]): s.edges.append([s.nid[a], s.nid[b], w])


# ===================== 地面：画家算法叠层，一次三角化，不留重叠面 =====================
TAG = dict(lawn=('M_grass', GL), turf=('M_grass', G0), turf2=('M_grass', G0), pave=('M_pave', G0), track=('M_track', G0),
           line=('g:white', G0), apron=('M_pave', G0), sand=('c:court/sand', G0 - .05), soil=('c:court/soil', G0 + .03), dirt=('c:court/dirt', G0), none=None)
for _n in ('tblue', 'tgreen', 'bbase', 'bkey', 'bring', 'rubber', 'conc', 'band', 'navy', 'pink', 'cream', 'gravel', 'yellow', 'brick', 'sky', 'trackd', 'pooldeck', 'poolline'):
    TAG[_n] = ('g:' + _n, G0)
HARD = set(TAG) - {'lawn', 'apron', 'none'}                          # 草坪挨着这些才砌路缘石、长草丛


class Ground:
    def __init__(s): s.L, s.E = [], []

    def add(s, tag, *loops): s.L.append((tag, [list(l) for l in loops]))
    def edge(s, P): s.E.append(list(P))
    def ring(s, L): s.E.append(list(L) + [L[0]])

    def solve(s):
        loops = [l for _, ls in s.L for l in ls]
        P, T = cdt(loops, s.E, 2e-4)
        c = P[T].mean(1)
        tag = np.full(len(T), -1)
        for i, (_, ls) in enumerate(s.L):
            x0 = min(p[0] for l in ls for p in l); x1 = max(p[0] for l in ls for p in l); y0 = min(p[1] for l in ls for p in l); y1 = max(p[1] for l in ls for p in l)
            m = np.nonzero((c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1))[0]
            tag[m[inside(c[m, 0], c[m, 1], ls)]] = i
        keep = tag >= 0
        s.P, s.T, s.tag = P, T[keep], tag[keep]
        s.name = [s.L[i][0] for i in s.tag]
        return s

    def emit(s, K, z=None):
        for t, i in zip(s.T, s.tag):
            n = s.L[i][0]
            if TAG[n] is None: continue
            skin, z0 = TAG[n]; h = z0 if z is None else z
            pts = [(s.P[k][0], s.P[k][1], h) for k in t]
            K.mul = .86 if n == 'turf2' else 1.
            if skin[0] == 'c':
                l = s.L[i][1][0]; x0, x1 = min(p[0] for p in l), max(p[0] for p in l); y0, y1 = min(p[1] for p in l), max(p[1] for p in l)
                K.poly(pts, skin, uvm=[((p[0] - x0) / (x1 - x0), (p[1] - y0) / (y1 - y0)) for p in pts])
            else: K.poly(pts, skin)
        K.mul = 1.

    def border(s, a, b):
        """a 类和 b 类三角形之间的边界折线（a 在左手边）。a、b 为名字集合，b=None 表示除 a 和 none 之外。"""
        own = {}
        for t, n in zip(s.T, s.name):
            for i in range(3): own[(t[i], t[(i + 1) % 3])] = n
        nxt = {}
        for (i, j), n in own.items():
            if n not in a: continue
            o = own.get((j, i))
            if (o in b) if b else (o is not None and o not in a and o != 'none'): nxt.setdefault(i, []).append(j)
        ends = {j for v in nxt.values() for j in v}
        out = []
        while nxt:
            st = next((i for i in sorted(nxt) if i not in ends), None)
            i = st if st is not None else min(nxt)
            L, first, prev = [i], i, None
            while i in nxt:
                c = nxt[i]
                if len(c) > 1 and prev is not None:
                    d = s.P[i] - s.P[prev]
                    c.sort(key=lambda q: -math.atan2(d[0] * (s.P[q] - s.P[i])[1] - d[1] * (s.P[q] - s.P[i])[0], float(np.dot(d, s.P[q] - s.P[i]))))
                j = c.pop(0)
                if not c: del nxt[i]
                prev, i = i, j; L.append(i)
                if i == first: break
            ends = {j for v in nxt.values() for j in v}
            closed = L[0] == L[-1]
            Q = [tuple(s.P[k]) for k in (L[:-1] if closed else L)]
            R = []
            for k in range(len(Q)):
                if not closed and k in (0, len(Q) - 1): R.append(Q[k]); continue
                a0, b0, c0 = Q[k - 1], Q[k], Q[(k + 1) % len(Q)]
                if abs((b0[0] - a0[0]) * (c0[1] - b0[1]) - (b0[1] - a0[1]) * (c0[0] - b0[0])) > 1e-4: R.append(b0)
            if len(R) > 1: out.append((R, closed))
        return out


# ===================== 公共小件 =====================
CURB = [(.075, -.07), (.075, .065), (.05, .09), (-.05, .09), (-.075, .065), (-.075, .0)]


def lampwall(K, L, x, z, y=0., glow=True):
    """墙上的小壁灯（局部坐标）。"""
    K.box(x - .07, y - .05, z - .09, x + .07, y, z + .14, 'p:iron', 0, 'n')
    K.cyl((x, y - .16, z - .12), (x, y - .16, z + .06), .075, .095, 6, 'M_lamp', '0'); K.cyl((x, y - .16, z + .06), (x, y - .16, z + .13), .13, .03, 6, 'p:iron', '01')
    K.beam((x, y - .02, z + .1), (x, y - .16, z + .1), .03, .03, 'p:iron', caps=False)
    if L:
        p = K.w((x, y - .3, z)); L.lamp(*p, range=5, kind='street')


def downpipe(K, x, z0, z1, y=0., skin='p:grey1', r=.05, top=.0):
    """雨水管：从檐沟拐到墙面再落地。"""
    P = [(x, y - .12 - top, z1), (x, y - .12, z1 - top * .8 - .1), (x, y - .12, z0 + .25), (x, y - .26, z0 + .08)] if top else [(x, y - .12, z1), (x, y - .12, z0 + .25), (x, y - .26, z0 + .08)]
    K.tube(P, r, 6, skin, caps=False)
    n = max(2, int((z1 - z0) / 2.2))
    for i in range(n): K.box(x - .075, y - .19, z0 + .6 + (z1 - z0 - 1.4) * i / max(1, n - 1), x + .075, y, z0 + .66 + (z1 - z0 - 1.4) * i / max(1, n - 1), skin, 0, 'n')


def acunit(K, x, z, y=0., w=.82, d=.34, h=.6, pipe=None, bracket=True, cover='p:offwhite'):
    """空调外机：壳、风扇圈、铜管、支架。局部坐标，贴墙 y。"""
    y1 = y - .06
    K.box(x - w / 2, y1 - d, z, x + w / 2, y1, z + h, cover, .02, 'n')
    c = (x - .12, z + h / 2)
    with K.at(c[0], y1 - d - .004, c[1], 0, 90):
        K.cyl((0, 0, -.004), (0, 0, .018), .235, .22, 12, 'p:grey3', '1'); K.cyl((0, 0, .018), (0, 0, .036), .06, .05, 6, 'p:grey1', '1')
        for i in range(4):
            a = pi / 4 * i; K.beam((-.22 * cos(a), -.22 * sin(a), .024), (.22 * cos(a), .22 * sin(a), .024), .012, .008, 'p:grey1', caps=False, skip='b')
    K.box(x + w / 2 - .2, y1 - d - .01, z + .12, x + w / 2 - .06, y1 - d, z + h - .12, 'p:grey2', 0, 'n')
    if bracket:
        for s_ in (-1, 1): K.slab([(y1 - d, z - .02), (y, z - .02), (y, z - .3)], x + s_ * .28 - .02, x + s_ * .28 + .02, 'p:grey3')
    if pipe: K.tube([(x + w / 2 - .02, y1 - .1, z + .2), (x + w / 2 + .1, y1 - .06, z + .2), (x + w / 2 + .1, y - .06, pipe)], .032, 5, 'p:cream', caps=False)


def meterbox(K, x, z, y=0.):
    """电表箱：灰箱子、玻璃圆窗、线管。"""
    K.box(x - .2, y - .16, z, x + .2, y, z + .52, 'p:grey1', .015, 'n')
    with K.at(x, y - .16, z + .33, 0, 90): K.cyl((0, 0, 0), (0, 0, .05), .1, .09, 10, 'p:sky', '1')
    K.box(x - .13, y - .172, z + .07, x + .13, y - .16, z + .16, 'p:yellow', 0, 'n')
    K.tube([(x, y - .06, z + .5), (x, y - .06, z + 1.7)], .022, 5, 'p:grey2', caps=False)


def lantern(K, L, x, y, z, k=1.):
    """门柱顶上的铁灯笼。"""
    with K.at(x, y, z, k=k):
        K.lathe([(.2, 0), (.2, .05), (.09, .1), (.09, .16), (.2, .2), (.2, .24)], 8, 'p:iron', smooth=False)
        K.cyl((0, 0, .24), (0, 0, .62), .15, .2, 6, 'M_lamp', '')
        for i in range(6):
            a = pi / 3 * i; K.beam((.16 * cos(a), .16 * sin(a), .24), (.215 * cos(a), .215 * sin(a), .62), .025, .025, 'p:iron', caps=False)
        K.lathe([(0, .6), (.27, .6), (.27, .65), (.12, .82), (.05, .86), (.05, .9), (.0, 1.02)], 6, 'p:iron', smooth=False); K.ball(0, 0, 1.02, .04, 'p:gold', 6, 4)
    if L: L.lamp(x, y, z + .45 * k, range=8, kind='lantern')


def gable_pts(y0, y1, z0, h):
    """山墙三角 (y,z)。"""
    return [(y0, z0), (y1, z0), ((y0 + y1) / 2, z0 + h)]


def plant_pot(K, x, y, z, r=.16, h=.24, cell='leaf1', s=.5, skin='p:terra'):
    K.lathe([(r * .7, 0), (r, h * .85), (r * 1.12, h * .85), (r * 1.12, h), (r * .9, h), (r * .85, h * .86), (0, h * .86)], 8, skin, x, y, z, smooth=False)
    K.bush(x, y, z + h * .8, s, s, cell, 2, .25)


def ball3(K, x, y, z, r, kind):
    """球：足球、篮球、网球、排球。"""
    c = dict(soccer='p:white', basket='p:orange', tennis='p:lime', volley='p:cream')[kind]
    n = 6 if r < .08 else 10
    K.ball(x, y, z + r, r, c, n, 4 if r < .08 else 6)
    if kind == 'basket':
        for t in (0, 90): 
            with K.at(x, y, z + r, 35 + t, 90): K.lathe([(r * 1.0, -.005), (r * 1.03, 0), (r * 1.0, .005)], 12, 'p:ink', smooth=False)
    if kind == 'soccer':
        for a, b in ((0, 25), (72, 25), (144, 25), (216, 25), (288, 25), (0, 90), (36, -25), (108, -25), (180, -25), (252, -25)):
            d = (cos(radians(a)) * cos(radians(b)), sin(radians(a)) * cos(radians(b)), sin(radians(b))); u = unit(cross(d, (0, .3, 1))); v = cross(d, u)
            K.poly([add((x, y, z + r), add(mulv(d, r * .985), mulv(add(mulv(u, cos(t * 2 * pi / 5)), mulv(v, sin(t * 2 * pi / 5))), r * .3))) for t in range(5)], 'p:ink')


# ===================== 简化地面（碰撞和远景用） =====================
def thin(L, tol):
    """闭合折线抽稀。"""
    n = len(L)
    if n < 6: return L
    far = max(range(n), key=lambda i: hypot(L[i][0] - L[0][0], L[i][1] - L[0][1]))

    def rdp(P):
        if len(P) < 3: return P
        (ax, ay), (bx, by) = P[0], P[-1]; l = hypot(bx - ax, by - ay) or 1e-9
        d = [abs((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)) / l for p in P[1:-1]]; k = max(range(len(d)), key=d.__getitem__)
        return [P[0], P[-1]] if d[k] < tol else rdp(P[:k + 2])[:-1] + rdp(P[k + 1:])
    return rdp(L[:far + 1])[:-1] + rdp(L[far:] + [L[0]])[:-1]


def simple(G, tags, tol, other=None):
    """只留大块分区的地面副本。other 给出时，不在 tags 里的分区统一改成它。"""
    H = Ground()
    for t, ls in G.L:
        if t in tags: H.add(t, *[thin(l, tol) for l in ls])
        elif other and t in ('pave', 'conc', 'track', 'turf', 'tgreen', 'bbase', 'gravel', 'none', 'sand', 'apron'): H.add(other, *[thin(l, tol) for l in ls])
    return H.solve()
