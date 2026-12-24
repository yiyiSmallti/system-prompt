"""只给预览用的替身：公共道具、行人、车和周围街区的大概样子。不导出。"""
import math

import bpy
import numpy as np
from PIL import Image, ImageDraw

from ends import water_barrier  # noqa: F401  保持依赖一致，方便单独运行
from kit import Kit, corner_normals, ngon, rrect
from plan import SIZE
from textures import mix


class Ref(Kit):
    """颜色直接当材质名用，最后写进顶点色 RefCol。"""

    def __init__(self):
        super().__init__({'props': {}})
        self.base = 0.0

    def sw(self, name):
        return (0, 0, 1, 1)

    def bx(self, x, y, z, w, d, h, c, bev=.02, **kw):
        self.box(x, y, z, w, d, h, (0, 0, 1, 1), bev, mat=c, **kw)

    def c(self, x, y, z0, z1, r0, c, r1=None, n=10, **kw):
        self.cyl(x, y, z0, z1, r0, r1, n, (0, 0, 1, 1), mat=c, **kw)

    def r(self, p0, p1, r, c, n=6):
        self.rod(p0, p1, r, n, (0, 0, 1, 1), c)

    def ball(self, x, y, z, r, c, sub=2, sq=1.0, jit=0.0, seed=0, dark=.80):
        V, F = ico(sub)
        rng = np.random.default_rng(seed)
        P = V * (1 + jit * (rng.random(len(V)) - .5))[:, None] * r
        P[:, 2] *= sq
        R = dark + (1 - dark) * np.clip((V[:, 2] + .75) / 1.2, 0, 1)
        self.add(P + [x, y, z], F, np.zeros((len(F), 3, 2)), c, R=R, th=50 if not jit else 20, ao=False)


_ico = {}


def ico(sub):
    if sub in _ico:
        return _ico[sub]
    t = (1 + 5 ** .5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    V = [np.array(v) / np.linalg.norm(v) for v in V]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(sub):
        mid, G = {}, []

        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                v = V[a] + V[b]
                V.append(v / np.linalg.norm(v))
                mid[k] = len(V) - 1
            return mid[k]
        for a, b, c in F:
            x, y, z = m(a, b), m(b, c), m(c, a)
            G += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = G
    _ico[sub] = (np.array(V), np.array(F))
    return _ico[sub]


def rgbf(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def to_mesh(k, name, mats):
    """mats: {'R_ref': 材质, 'R_facade': 材质}；颜色名以 # 开头走 R_ref，以 @ 开头走外墙贴图。"""
    P = k.parts
    off, V, F, C, RC, N, U, M = 0, [], [], [], [], [], [], []
    for p in P:
        V.append(p['V'])
        F.append(p['F'] + off)
        off += len(p['V'])
        C.append(p['C'])
        fac = p['mat'].startswith('@')
        RC.append(np.broadcast_to(rgbf(p['mat'][1:] if fac else p['mat']), (len(p['F']), 3, 3)))
        U.append(p['UV'])
        N.append(corner_normals(p['V'], p['F'], np.full(len(p['F']), p['th'])))
        M.append(np.full(len(p['F']), int(fac)))
    V, F = np.concatenate(V), np.concatenate(F)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(3 * len(F))
    me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(0, 3 * len(F), 3, dtype=np.int32))
    me.materials.append(mats['R_ref'])
    me.materials.append(mats['R_facade'])
    me.polygons.foreach_set('material_index', np.concatenate(M).astype(np.int32))
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name='UVMap')
    uv.uv.foreach_set('vector', np.concatenate(U).astype(np.float32).ravel())
    for nm, arr in (('Col', np.concatenate(C)), ('RefCol', np.concatenate(RC))):
        c = np.ones((3 * len(F), 4), np.float32)
        c[:, :3] = arr.reshape(-1, 3)
        a = me.color_attributes.new(nm, 'BYTE_COLOR', 'CORNER')
        a.data.foreach_set('color_srgb', c.ravel())
    me.shade_smooth()
    me.normals_split_custom_set(np.concatenate(N).reshape(-1, 3).astype(np.float32))
    return me


# ================================================================ 道具
def tree(k, h, r, trunk, cols, seed, z0=2.2, tall=1.0, n=15):
    rng = np.random.default_rng(seed)
    k.c(0, 0, 0, h * .42, .17, trunk, .11, 8, caps=(False, False))
    top = np.array([0, 0, h * .40])
    cz = (z0 + h) / 2 + .15
    for i in range(5):
        a = 2 * math.pi * (i + rng.random() * .5) / 5
        e = np.array([math.cos(a) * r * .5, math.sin(a) * r * .5, cz + rng.uniform(-.4, .5)])
        k.tube([top, top + (e - top) * .55 + [0, 0, .10], e], .085, 5, (0, 0, 1, 1), trunk, r1=.03)
    for i in range(n):
        a = i * 2.399
        t = (i + .5) / n
        q = r * .66 * math.sqrt(t) * rng.uniform(.85, 1.08)
        zz = cz + (h - z0) * .5 * tall * rng.uniform(-.34, .52) * (1 - .45 * t)
        k.ball(q * math.cos(a), q * math.sin(a), zz, r * rng.uniform(.36, .46), cols[int(rng.integers(len(cols)))], 2, .80 * tall, .16, seed * 50 + i, .74)


def build_props(k_of):
    """返回 {id: Ref}。"""
    out = {}

    def new(i):
        out[i] = Ref()
        return out[i]
    pk = ['#FBD9E4', '#F6C6D6', '#F9CFDD', '#FCE3EA']
    for i, (n, h, r, sd) in enumerate((('sakura_a', 7.0, 3.3, 3), ('sakura_b', 7.4, 3.4, 8), ('sakura_c', 6.3, 3.1, 21), ('sakura_young', 4.0, 1.6, 5))):
        tree(new(n), h, r, '#6E4F4B', pk, sd, 2.3 if i < 3 else 1.6)
    for n, r, sd in (('tree_green_a', 2.7, 4), ('tree_green_b', 2.5, 13)):
        tree(new(n), 7.0, r, '#7A5B47', ['#8CC98A', '#79BE82', '#A3D58F', '#6FB37E'], sd, 2.4)
    tree(new('ginkgo'), 7.0, 2.1, '#7C6655', ['#C5DE86', '#B4D47C', '#D3E596', '#A6CB78'], 6, 2.5, 1.35)
    k = new('lamp_street')
    k.c(0, 0, 0, .35, .13, '#3C4668', .11)
    k.c(0, 0, .35, 6.3, .075, '#4A5578', .05)
    k.tube([(0, 0, 6.1), (0, -.35, 6.42), (0, -1.5, 6.5)], .04, 6, (0, 0, 1, 1), '#4A5578')
    k.bx(0, -1.75, 6.44, .28, .85, .09, '#4A5578')
    k.bx(0, -1.75, 6.42, .20, .70, .03, '#FFF3D2', 0)
    k = new('lamp_retro')
    k.c(0, 0, 0, .30, .14, '#2F3956', .10)
    k.c(0, 0, .30, 3.1, .055, '#39456A', .045)
    k.c(0, 0, 3.1, 3.16, .15, '#2F3956')
    k.c(0, 0, 3.16, 3.52, .12, '#FFF3D2', .17, 8)
    k.c(0, 0, 3.52, 3.72, .24, '#2F3956', .05, 8)
    k.c(0, 0, 3.72, 3.80, .03, '#2F3956')
    k = new('utility_pole')
    k.c(0, 0, 0, 9.0, .17, '#B9B5BC', .12, 12)
    for z, L in ((8.5, 1.7), (7.62, 1.2)):
        k.bx(0, -.13, z, L, .09, .10, '#8E8D9C', .01)
        for x in np.linspace(-L / 2 + .19, L / 2 - .19, 3 if L > 1.5 else 2):
            k.c(x, 0 if L < 0 else -.13, z + .10, z + .22, .045, '#F2EFEA', .03, 8)
    k.c(.32, 0, 6.95, 7.75, .22, '#A9B2C6', n=12)
    k.bx(0, 0, 6.5, .30, .30, .05, '#8E8D9C', 0)
    for i in range(5):
        k.bx(0, -.172, 1.1 + .16 * i, .22, .012, .08, ['#F5CB3E', '#33384A'][i % 2], 0)
    k = new('guard_rail')
    for x in (-.96, .96):
        k.c(x, 0, 0, .8, .035, '#F4F2EE', n=8)
    for z in (.74, .42):
        k.r((-.98, 0, z), (.98, 0, z), .024, '#F4F2EE')
    for x in np.linspace(-.7, .7, 5):
        k.r((x, 0, .42), (x, 0, .74), .014, '#F4F2EE', 5)
    k.bx(0, 0, .52, .24, .02, .12, '#F2A9C2', 0)
    k = new('bollard')
    k.c(0, 0, 0, .74, .075, '#465276', n=10)
    k.c(0, 0, .74, .80, .06, '#465276', .02)
    k.c(0, 0, .56, .64, .079, '#F6F4EF')
    k = new('bench_wood')
    for x in (-.62, .62):
        k.bx(x, .02, 0, .06, .46, .42, '#3C4668')
        k.bx(x, .25, .42, .05, .05, .38, '#3C4668')
    for y in (-.20, -.06, .08, .20):
        k.bx(0, y, .42, 1.6, .115, .035, '#C58E5F', .01)
    for z in (.56, .70):
        k.bx(0, .25, z, 1.6, .03, .09, '#C58E5F', .01)
    k = new('bench_stone')
    k.bx(0, 0, .36, 1.8, .5, .09, '#DAD5D4', .03)
    for x in (-.6, .6):
        k.bx(x, 0, 0, .26, .40, .36, '#C5C0C5', .02)
    for n, c in (('vending_a', '#E9574F'), ('vending_b', '#4D86D6')):
        k = new(n)
        k.bx(0, 0, 0, 1.15, .75, 1.83, c, .03)
        k.bx(-.1, -.375, .78, .86, .02, .92, '#F8F6F0', .008)
        for i in range(3):
            for j in range(6):
                k.c(-.44 + .135 * j, -.40, .84 + .29 * i, 1.04 + .29 * i, .042, ['#F2C14E', '#7FC4E8', '#F29AAE', '#6CC08B', '#F7F3EA'][(i * 2 + j) % 5], n=8)
        k.bx(.46, -.38, .95, .13, .02, .5, '#2E3348', .005)
        k.bx(0, -.38, .20, .8, .02, .30, '#2E3348', .008)
    k = new('bins')
    for x, c in ((-.40, '#4D86D6'), (0, '#3FBF7F'), (.40, '#8E93A8')):
        k.bx(x, 0, .06, .37, .46, .82, c, .03)
        k.bx(x, 0, .88, .39, .48, .07, '#3A4260', .02)
        k.bx(x, -.235, .66, .22, .012, .09, '#20263A', 0)
    k = new('mailbox')
    k.c(0, 0, 0, .14, .23, '#2F7A54', n=16)
    k.c(0, 0, .14, 1.12, .20, '#36A06B', n=16)
    k.c(0, 0, 1.12, 1.35, .245, '#36A06B', .10, 16)
    k.bx(0, -.20, .92, .26, .05, .05, '#1F2B34', 0)
    k = new('phone_booth')
    for x in (-.44, .44):
        for y in (-.44, .44):
            k.bx(x, y, 0, .07, .07, 2.12, '#E9574F', .01)
    k.bx(0, 0, 0, .95, .95, .08, '#C44A48', .02)
    k.bx(0, 0, 2.10, .98, .98, .20, '#E9574F', .04)
    k.bx(0, .42, .1, .82, .03, 2.0, '#BFDDEE', 0)
    k.bx(0, .32, 1.0, .34, .16, .5, '#3A4260', .02)
    k = new('bus_stop')
    for x in (-1.7, 1.7):
        for y in (-.35, .60):
            k.bx(x, y, 0, .08, .08, 2.42, '#39456A', .01)
    k.bx(0, 0, 2.42, 3.6, 1.4, .10, '#39456A', .03)
    k.bx(0, 0, 2.50, 3.4, 1.2, .08, '#F4F2EE', .02)
    k.bx(0, .62, .35, 3.3, .03, 1.95, '#CFE6F2', 0)
    for x in (-1.1, 0, 1.1):
        k.bx(x, .60, .3, .05, .05, 2.1, '#39456A', 0)
    k.bx(0, .36, .42, 2.4, .36, .06, '#C58E5F', .015)
    for x in (-1, 1):
        k.bx(x, .36, 0, .08, .30, .42, '#39456A', .01)
    k.bx(-1.66, .1, .5, .05, .8, 1.6, '#F9CFDD', .01)
    k = new('bike_rack')
    k.bx(0, 0, 0, 2.5, .08, .05, '#8E97AE', .01)
    for i in range(5):
        x = -1.0 + .5 * i
        k.tube([(x, -.32, .04), (x, -.32, .62), (x, -.18, .82), (x, .18, .82), (x, .32, .62), (x, .32, .04)], .024, 6, (0, 0, 1, 1), '#C9D2E0')
    for n, c in (('bike_a', '#6EB6E4'), ('bike_b', '#F2A33E')):
        k = new(n)
        for y in (-.53, .53):
            pts = [(0, y + .31 * math.cos(2 * math.pi * i / 16), .33 + .31 * math.sin(2 * math.pi * i / 16)) for i in range(16)]
            k.tube(pts, .022, 5, (0, 0, 1, 1), '#2E3348', closed=True)
            for i in range(4):
                a = math.pi * i / 4
                k.r((0, y + .3 * math.cos(a), .33 + .3 * math.sin(a)), (0, y - .3 * math.cos(a), .33 - .3 * math.sin(a)), .005, '#C9D2E0', 3)
        for a, q in (((0, .53, .33), (0, .20, .80)), ((0, .20, .80), (0, -.38, .82)), ((0, .08, .34), (0, -.38, .78)), ((0, .08, .34), (0, .22, .86)), ((0, .08, .34), (0, .53, .33)), ((0, -.53, .33), (0, -.36, .98))):
            k.r(a, q, .020, c)
        k.r((-.24, -.34, .99), (.24, -.34, .99), .014, '#2E3348')
        k.bx(0, .24, .88, .16, .27, .06, '#6B4A3C', .02)
        k.bx(0, -.62, .70, .34, .26, .22, '#D9C7A8', .02)
    k = new('scooter')
    for y in (-.62, .62):
        with k.at(-.05, y, .22, ry=90):
            k.lathe([(.22, 0), (.22, .10)], 14, (0, 0, 1, 1), '#2E3348')
    k.bx(0, .35, .25, .30, .95, .45, '#F6C6D6', .08)
    k.bx(0, .40, .70, .28, .75, .10, '#5A4A48', .03)
    k.bx(0, -.15, .22, .30, .5, .06, '#F6C6D6', .02)
    k.bx(0, -.52, .30, .36, .12, .70, '#F6C6D6', .05)
    k.r((-.30, -.50, 1.02), (.30, -.50, 1.02), .018, '#2E3348')
    k = new('planter')
    k.bx(0, 0, 0, 1.2, .45, .40, '#E8E0D6', .03)
    for i in range(6):
        k.ball(-.46 + .185 * i, .05 * (-1) ** i, .46, .15, ['#8CC98A', '#F29AAE', '#79BE82', '#F7D774', '#8CC98A', '#F6C6D6'][i], 1, .9, .2, i)
    k = new('pots')
    for x, y, r, c in ((-.25, 0, .17, '#C9794E'), (.12, .08, .14, '#8E93A8'), (.32, -.08, .11, '#D98B5E')):
        k.c(x, y, 0, r * 1.5, r * .75, c, r)
        k.ball(x, y, r * 1.5 + r * .7, r * 1.15, '#7BBE80', 1, 1, .2, int(r * 100))
    k = new('hedge')
    for i in range(5):
        k.ball(-.8 + .4 * i, 0, .46, .44, ['#7FBF80', '#8CC98A'][i % 2], 2, 1.0, .14, i)
    k = new('bush_round')
    k.ball(0, 0, .40, .50, '#84C485', 2, .85, .16, 2)
    for n, c in (('flowers_a', '#F29AAE'), ('flowers_b', '#F7D774')):
        k = new(n)
        rng = np.random.default_rng(5)
        for i in range(14):
            x, y = rng.uniform(-.4, .4, 2)
            k.ball(x, y, .10, .14, '#7FBF80', 1, .7, .2, i)
            k.ball(x, y, .22, .065, c if i % 3 else '#FFFFFF', 1, .8)
    k = new('grass')
    k.ball(0, 0, .1, .25, '#8CC98A', 1, .6, .3)
    k = new('road_mirror')
    k.c(0, 0, 0, 2.7, .04, '#F2A33E', n=8)
    k.plate(ngon(.40, 24, 0, 2.38), -.14, -.05, sw='', mat='#F2A33E')
    k.plate(ngon(.34, 24, 0, 2.38), -.155, -.13, sw='', mat='#CFE3F0')
    k = new('cone')
    k.bx(0, 0, 0, .36, .36, .04, '#E4603A', .01)
    k.c(0, 0, .04, .70, .135, '#F07A45', .03, 14)
    k.c(0, 0, .30, .46, .098, '#FAF7F0', .070, 14, caps=(False, False))
    k = new('notice_board')
    for x in (-.82, .82):
        k.bx(x, 0, 0, .08, .08, 1.9, '#7B5A45', .01)
    k.bx(0, 0, .8, 1.6, .07, 1.0, '#CDB08A', .01)
    k.bx(0, 0, 1.88, 1.9, .30, .10, '#39456A', .03)
    for i, c in enumerate(('#FFFFFF', '#CBE3F5', '#FBE3A8', '#F9CFDD')):
        k.bx(-.58 + .39 * i, -.045, 1.02 + .08 * (i % 2), .30, .012, .44, c, 0)
    k = new('fountain_drink')
    k.c(0, 0, 0, .85, .13, '#B9C3D3', .16)
    k.c(0, 0, .85, .95, .20, '#DDE4EC', .20)
    k = new('boxes')
    for x, y, z, w, h, c in ((-.25, 0, 0, .5, .42, '#C79A6B'), (.27, .05, 0, .44, .36, '#D3A878'), (-.18, 0, .42, .42, .34, '#D3A878')):
        k.bx(x, y, z, w, .5, h, c, .008)
    k = new('crates')
    for i in range(3):
        k.bx(0, 0, .30 * i, .86, .56, .27, ['#4D86D6', '#F2C14E', '#4D86D6'][i], .02)
    for n in SIZE:
        assert n in out or n in ('a_board', 'flag'), n
    return out


def figure(hair, top, bottom, h=1.62):
    k = Ref()
    s = h / 1.62
    for x in (-.075, .075):
        k.c(x, 0, .06, .80 * s, .062, '#F2D3C2', .075, 8)
        k.bx(x, -.03, 0, .10, .24, .08, '#5A4A48', .03)
    k.c(0, 0, .56 * s, .92 * s, .20, bottom, .135, 12, caps=(True, True))
    k.c(0, 0, .88 * s, 1.27 * s, .135, top, .165, 12, caps=(True, True))
    for x in (-1, 1):
        k.tube([(x * .16, 0, 1.24 * s), (x * .22, -.02, 1.02 * s), (x * .20, -.09, .84 * s)], .045, 6, (0, 0, 1, 1), top)
        k.ball(x * .20, -.10, .80 * s, .045, '#F6DACA', 1)
    k.c(0, 0, 1.25 * s, 1.36 * s, .045, '#F6DACA', n=8)
    k.ball(0, -.01, 1.47 * s, .135, '#F8DFD0', 2, 1.08)
    k.ball(0, .025, 1.50 * s, .155, hair, 2, 1.06, 0, 0, .8)
    return k


def car(body, van=False):
    k = Ref()
    L, W, H = 3.5, 1.52, 1.62
    side = [(-L / 2, .30), (-L / 2 + .06, .22), (L / 2 - .06, .22), (L / 2, .32), (L / 2 - .02, .92), (L / 2 - .10, 1.0), (-L / 2 + .72, .98), (-L / 2 + .06, .80)]
    k.prism(side, -W / 2, W / 2, 's', body, .05)
    cab = [(-L / 2 + .62, .96), (L / 2 - .09, .96), (L / 2 - .24, H - .06), (L / 2 - .40, H), (-L / 2 + 1.25, H), (-L / 2 + 1.08, H - .05)]
    k.prism(cab, -W / 2 + .07, W / 2 - .07, 's', '#4F6076', .05)
    k.bx(0, .32, H - .03, W - .16, 1.95, .06, body, .03)
    for y in (-.62, .42, 1.42):
        for x in (-1, 1):
            k.bx(x * (W / 2 - .09), y, .95, .06, .07, H - 1.0, body, .01)
    for y in (-L / 2 + .62, L / 2 - .60):
        for x in (-1, 1):
            with k.at(x * (W / 2 - .06), y, .29, ry=90 * x):
                k.lathe([(.29, -.10), (.29, .07)], 18, (0, 0, 1, 1), '#2E3348')
                k.lathe([(.18, .072), (.15, .085)], 12, (0, 0, 1, 1), '#D9DEE8', caps=(False, True))
    for x in (-.52, .52):
        k.bx(x, -L / 2 + .01, .58, .28, .06, .16, '#FFF6DC', .02)
        k.bx(x, L / 2 - .02, .62, .20, .06, .20, '#D9484A', .02)
    k.bx(0, -L / 2 - .01, .30, .44, .03, .14, '#F4F2EE', .005)
    return k


# ================================================================ 周围街区
def facade_image(path):
    """5 列外墙：每格 256×256 对应 3.2×3.2 米一个开间；最下面一行是底商。"""
    im = Image.new('RGB', (1280, 512), (255, 255, 255))
    d = ImageDraw.Draw(im)
    for i in range(5):
        x = i * 256
        d.rectangle([x, 0, x + 255, 511], fill=(255, 255, 255))
        d.rectangle([x, 236, x + 255, 255], fill=(222, 218, 226))
        fr, gl, hi = (236, 233, 238), (120, 150, 186), (176, 204, 228)
        bx = {0: [(48, 60, 208, 200)], 1: [(28, 60, 112, 200), (144, 60, 228, 200)], 2: [(20, 78, 236, 190)], 3: [(64, 40, 192, 232)], 4: [(36, 70, 220, 176)]}[i]
        for a, b, c, e in bx:
            d.rectangle([x + a - 9, b - 9, x + c + 9, e + 9], fill=fr)
            d.rectangle([x + a, b, x + c, e], fill=gl)
            d.polygon([(x + a, b), (x + a + (c - a) * .55, b), (x + a, b + (e - b) * .8)], fill=hi)
            d.rectangle([x + (a + c) // 2 - 3, b, x + (a + c) // 2 + 3, e], fill=fr)
            d.rectangle([x + a - 14, e + 9, x + c + 14, e + 19], fill=(206, 200, 214))
        if i == 3:
            d.rectangle([x + 30, 176, x + 226, 236], outline=(150, 160, 186), width=6)
            for q in range(48, 226, 18):
                d.line([(x + q, 178), (x + q, 234)], fill=(150, 160, 186), width=4)
        # 底商
        aw = [(233, 120, 120), (110, 168, 216), (118, 190, 150), (246, 190, 110), (240, 170, 190)][i]
        d.rectangle([x, 256, x + 255, 511], fill=(240, 236, 238))
        d.rectangle([x + 14, 340, x + 160, 500], fill=(140, 172, 200))
        d.polygon([(x + 14, 340), (x + 100, 340), (x + 14, 460)], fill=(190, 214, 232))
        d.rectangle([x + 176, 340, x + 240, 511], fill=(122, 104, 104))
        d.rectangle([x + 184, 350, x + 232, 440], fill=(170, 196, 214))
        d.rectangle([x + 6, 272, x + 249, 312], fill=(250, 248, 244))
        d.rectangle([x + 30, 284, x + 200, 300], fill=aw)
        for q in range(8):
            d.rectangle([x + 6 + q * 30.5, 314, x + 6 + q * 30.5 + 30, 344], fill=aw if q % 2 == 0 else (252, 250, 246))
    im = im.transpose(Image.FLIP_TOP_BOTTOM)     # v 向上
    im = im.transpose(Image.FLIP_TOP_BOTTOM)
    im.save(path)


def building(k, x, y, rot, w, d, floors, tint, style, roof, shop):
    """正面朝局部 -y，贴着 y=0 往后退。"""
    fh = 3.2
    n = max(1, int(round(w / 3.2)))
    H = fh * floors
    with k.at(x, y, .12, rot):
        su = style / 5
        for f in range(floors):
            row = (0.0, .5) if (f == 0 and shop) else (.5, 1.0)
            for i in range(n):
                st = (style + (i if f == 0 and shop else 0)) % 5
                a = st / 5
                xs = (-w / 2 + w * i / n, -w / 2 + w * (i + 1) / n)
                off = 0 if f == 0 else .0
                k.b = ((i * 37 + f * 91 + int(abs(x * 7 + y * 13))) % 97) / 97
                k.quad([(xs[0], off, f * fh), (xs[1], off, f * fh), (xs[1], off, (f + 1) * fh), (xs[0], off, (f + 1) * fh)], (a + .001, row[0] + .004, a + .199, row[1] - .004), '@' + tint, ao=True)
            m = max(1, int(round(d / 3.2)))
            for i in range(m):
                for sx in (-1, 1):
                    y0, y1 = d * i / m, d * (i + 1) / m
                    p = [(sx * w / 2, y0, f * fh), (sx * w / 2, y1, f * fh), (sx * w / 2, y1, (f + 1) * fh), (sx * w / 2, y0, (f + 1) * fh)]
                    if sx < 0:
                        p = [p[1], p[0], p[3], p[2]]
                    k.b = ((i * 53 + f * 29 + int(abs(x * 5 + y * 3)) + sx) % 89) / 89
                    k.quad(p, (su + .001, .504, su + .199, .996), '@' + tint, ao=True)
        k.quad([(w / 2, d, 0), (-w / 2, d, 0), (-w / 2, d, H), (w / 2, d, H)], (.001, .97, .01, .98), '@' + tint)
        k.bx(0, d / 2, H, w + .5, d + .5, .28, roof, .04)
        k.bx(0, d / 2, H + .28, w - .4, d - .4, .5, tint, .03)
        for f in range(1, floors):
            k.bx(0, -.06, f * fh - .12, w + .1, .22, .14, '#F6F2EE', .02)
        if shop:
            k.bx(0, -.55, 2.75, w - .6, 1.1, .10, roof, .03)


def surroundings(k):
    rng = np.random.default_rng(77)
    tints = ['#FBF3E7', '#F6E3CF', '#E6ECF4', '#F9E1E2', '#EAF1E6', '#F2E9F5']
    roofs = ['#3D4E78', '#B8584C', '#5E7F78', '#6B6F8C']
    D = {'residential': ((-160, 0), 2, 3, False), 'oldtown': ((-160, -160), 2, 3, True), 'shopping': ((0, -160), 3, 5, True), 'sakura': ((0, 0), 2, 3, True), 'station': ((160, -160), 2, 3, True)}
    for name, ((cx, cy), lo, hi, shop) in D.items():
        for rot, (ex, ey), (tx, ty) in ((0, (0, -73), (1, 0)), (90, (73, 0), (0, 1)), (180, (0, 73), (-1, 0)), (270, (-73, 0), (0, -1))):
            wx, wy = cx + ex, cy + ey
            if abs(wx) > 230 or abs(wy) > 230:
                continue
            t = -71.0
            while t < 70:
                w = float(rng.uniform(7, 13))
                if t < 0 and t + w > -5.5:
                    w = -5.5 - t
                    if w < 4:
                        t = 5.5
                        continue
                if t + w > 71.5:
                    w = 71.5 - t
                    if w < 4:
                        break
                back = float(rng.uniform(1.0, 3.2))
                c = t + w / 2
                x, y = wx + tx * c - ex / 73 * back, wy + ty * c - ey / 73 * back
                building(k, x, y, rot, w - .3, float(rng.uniform(7, 10)), int(rng.integers(lo, hi + 1)), tints[int(rng.integers(6))], int(rng.integers(5)), roofs[int(rng.integers(4))], shop or rng.random() < .15)
                t += w
                if t > -6 and t < 5.5:
                    t = 5.5
        k.bx(cx, cy, -.02, 146, 146, .14, '#D9CFC9' if name != 'sakura' else '#E3D5CC', 0, skip=('-z', '-x', '+x', '-y', '+y'))
    # 校园：围墙、大门、教学楼
    k.bx(0, 160, -.02, 174, 146, .14, '#DCD3CC', 0, skip=('-z', '-x', '+x', '-y', '+y'))
    for a, b in ((-87, -5.2), (5.2, 87)):
        k.bx((a + b) / 2, 87.35, .12, b - a, .32, .75, '#F1E6DA', .03)
        k.bx((a + b) / 2, 87.35, .87, b - a, .42, .09, '#3D4E78', .02)
        n = int((b - a) / 2.9)
        for i in range(n + 1):
            x = a + (b - a) * i / n
            k.bx(x, 87.35, .12, .42, .42, 1.95, '#F6EEE4', .03)
            k.bx(x, 87.35, 2.07, .54, .54, .10, '#3D4E78', .02)
        for z in (1.15, 1.75):
            k.bx((a + b) / 2, 87.35, z, b - a, .04, .04, '#465276', 0)
        for x in np.arange(a + .2, b, .24):
            k.bx(float(x), 87.35, .95, .022, .022, .95, '#465276', 0)
    for x in (-4.6, 4.6):
        k.bx(x, 87.6, .12, 1.1, 1.1, 3.1, '#F6EEE4', .05)
        k.bx(x, 87.6, 3.22, 1.4, 1.4, .22, '#3D4E78', .05)
        k.bx(x, 87.6, 3.44, .5, .5, .4, '#FFF3D2', .04)
    for x, w, f in ((0, 26, 5), (-34, 42, 4), (34, 42, 4)):
        building(k, x, 128 - (4 if x == 0 else 0), 0, w, 13, f, '#FBF3E7', 1 if x else 2, '#3D4E78', False)
    k.bx(0, 123.8, 16.2, 5.0, .5, 3.8, '#FBF3E7', .1)
    k.c(0, 123.4, 16.4, 16.5, .01, '#FBF3E7')
    with k.at(0, 123.5, 18.2, rx=90):
        k.lathe([(1.35, 0), (1.35, .12)], 28, (0, 0, 1, 1), '#F6F4EF')
    # 神社后山、运动区、河堤公园
    k.bx(-160, 160, -.02, 146, 146, .14, '#C9D3B4', 0, skip=('-z', '-x', '+x', '-y', '+y'))
    k.bx(160, 160, -.02, 146, 146, .14, '#D3DDBE', 0, skip=('-z', '-x', '+x', '-y', '+y'))
    k.bx(160, 0, -.02, 146, 146, .14, '#C4DDB0', 0, skip=('-z', '-x', '+x', '-y', '+y'))
    for a, b in ((-233, -165), (-155, -87)):
        k.bx((a + b) / 2, 87.5, .12, b - a, .5, 1.1, '#CFC9CC', .04)
        k.bx((a + b) / 2, 87.5, 1.22, b - a, .64, .14, '#B8B2BA', .03)
    for x in (-163, -157):
        k.c(x, 90, .12, 5.2, .26, '#D9564E', .22, 14)
    k.bx(-160, 90, 4.3, 7.0, .3, .35, '#D9564E', .03)
    k.bx(-160, 90, 5.2, 8.6, .5, .42, '#D9564E', .05)
    for a, b in ((87, 154), (166, 233)):
        n = int((b - a) / 3)
        for i in range(n + 1):
            k.c(a + (b - a) * i / n, 87.5, .12, 4.2, .045, '#5E9C7E', n=6)
        for z in (.3, 2.2, 4.1):
            k.bx((a + b) / 2, 87.5, z, b - a, .05, .05, '#5E9C7E', 0)
    for i in range(46):
        k.ball(float(rng.uniform(-228, -95)), float(rng.uniform(94, 150)), float(rng.uniform(3, 6)), float(rng.uniform(3, 5)), ['#7FB98A', '#6FAE80', '#92C791'][i % 3], 2, .95, .16, i, .7)
    for i in range(30):
        x, y = float(rng.uniform(94, 226)), float(rng.uniform(-66, 66))
        k.ball(x, y, 3.6, float(rng.uniform(2.4, 3.4)), ['#8CC98A', '#A3D58F', '#F6C6D6'][i % 3], 2, .9, .16, 100 + i, .74)
        k.c(x, y, .1, 2.6, .18, '#7A5B47', n=6)
    # 远景：河、桥面、海、铁路、山
    k.bx(277.5, 0, -3.1, 65, 900, .1, '#8FCBEA', 0)
    for y0 in (80, -80):
        k.bx(275, y0, -.42, 84, 8, .4, '#8A90A4', 0)
        for s in (-1, 1):
            k.bx(275, y0 + s * 5.5, -.42, 84, 3, .54, '#D9D3D6', .02)
            k.bx(275, y0 + s * 6.7, .12, 84, .25, .5, '#E9E3DD', .03)
            k.bx(275, y0 + s * 6.7, 1.05, 84, .10, .06, '#465276', .01)
            for x in np.arange(234, 316, 2.6):
                k.bx(float(x), y0 + s * 6.7, .6, .10, .10, .5, '#465276', 0)
            for x in np.arange(246, 314, 22):
                k.c(float(x), y0 + s * 6.2, .12, 5.6, .06, '#4A5578', .04, 8)
        for x in (262, 292):
            k.bx(x, y0, -3.2, 2.4, 11, 2.8, '#C9C3CC', .1)
        k.bx(-262, y0, -.10, 58, 8, .1, '#8A90A4', 0)
    for y in np.arange(-300, 300, 26):
        k.ball(330 + float(rng.uniform(0, 30)), float(y), 4, float(rng.uniform(14, 22)), ['#9CCB9A', '#8ABF92'][int(rng.integers(2))], 2, .7, .08, int(y) + 400, .8)
        k.ball(-300 - float(rng.uniform(0, 40)), float(y), 2, float(rng.uniform(18, 34)), ['#A9CFA6', '#95C29B'][int(rng.integers(2))], 2, .6, .08, int(y) + 900, .8)
    k.bx(0, -262, -2.2, 900, 40, .2, '#7FC0E6', 0)
    k.bx(0, -700, -2.21, 1800, 860, .2, '#8CCBEC', 0)
    k.bx(0, -237, -.25, 520, 9, .3, '#B8A79E', .05)
    for z in (-235, -239):
        for s in (-.72, .72):
            k.bx(0, z + s, .1, 520, .07, .2, '#8E97AE', 0)
        for x in np.concatenate([np.arange(-100, -60, .7), np.arange(60, 100, .7)]):
            k.bx(float(x), z, .02, .22, 2.4, .1, '#9C8F98', 0)
    for x0 in (-80, 80):
        k.bx(x0, -237, .02, 8, 7.6, .27, '#7B8096', .02)
        k.bx(x0, -243.5, -.3, 8, 5, .3, '#8A90A4', 0)
    k.bx(0, -243.2, -.1, 520, .4, 1.0, '#E9E3DD', .04)
    for i, x in enumerate(np.arange(-420, 421, 70)):
        k.ball(float(x), 420, -20, float(rng.uniform(80, 130)), ['#9BB9D6', '#A9C6D9', '#8FB3C9'][i % 3], 3, .8, .05, i + 60, .85)
    k.bx(0, 60, -.6, 1500, 520, .3, '#BFD3A9', 0)
