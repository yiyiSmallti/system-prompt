"""材质表、商品登记表，以及碗、盘、罐、勺、筷、热气、米饭这些到处要用的零件。"""
import math
import numpy as np
from sg_mesh import (Part, seg, rng, unit, rotm, fillet, spline, resample, circle, rrect, join, surf, grid, lathe, disc, ball, fan,
                     puff, dome, offset, slab, sweep, ribbon, sheet, gridsheet, rbox, tube_ring, sample, put, quality, tri2d, edge_dist,
                     basis, volume, inside, arclen, area2, height, rest, readable)
from sg_paint import tile, flat, hexc, mix, smooth, catmull
import sg_mesh

# shade 是背光面颜色：吃的偏暖紫红（不会灰），白的偏淡紫，绿的偏青，器皿包装偏蓝紫
MATS = {
    'Food': dict(kind='opaque', color='#FFFFFF', shade='#CF9096', gloss=0.35, gp=42, sss=0.55),
    'Pale': dict(kind='opaque', color='#FFFFFF', shade='#DACBE3', gloss=0.25, gp=34, sss=0.45),
    'Leaf': dict(kind='opaque', color='#FFFFFF', shade='#86A9B4', gloss=0.25, gp=24, sss=0.35),
    'Ware': dict(kind='opaque', color='#FFFFFF', shade='#B3A9DA', gloss=0.55, gp=60),
    'Metal': dict(kind='opaque', color='#FFFFFF', shade='#969DCC', gloss=0.8, gp=46, rim=0.5),
    'Gold': dict(kind='opaque', color='#FFFFFF', shade='#C98D7C', gloss=0.85, gp=40, rim=0.5),
    'Wood': dict(kind='opaque', color='#FFFFFF', shade='#BC8D9E', gloss=0.12, gp=20),
    'Glass': dict(kind='glass', color='#EFF8FF', shade='#C4D4F2', alpha=0.24, gloss=1.0, gp=70),
    'Ice': dict(kind='glass', color='#FFFFFF', shade='#A9C6EE', alpha=0.62, gloss=1.0, gp=40),
    'Syrup': dict(kind='glass', color='#FFFFFF', shade='#D8925E', alpha=0.88, gloss=1.0, gp=40),
    'Steam': dict(kind='glass', color='#FFFFFF', shade='#DDE3F8', alpha=0.50, steam=1, lw=0.0),
    'Holo': dict(kind='glass', color='#FFFFFF', shade='#C8D2FF', alpha=0.55, night=1.6, holo=1, em=0.5),
    'Glow': dict(kind='lamp', color='#FFFFFF', shade='#DCE0FF', night=2.6, em=1.0, lw=0.5),
}
for _m in MATS.values():
    _m['rgb'], _m['srgb'] = hexc(_m['color']), hexc(_m['shade'])

ITEMS = {}


def item(id, name, cat, yaw=-28, pitch=25, fill=0.80, tilt=None, page='food', collider='box', lamps=None, roll=0, named=False):
    """登记一件商品。函数返回 Part 列表（厘米，正面朝 -Y）。yaw 是图标相机方位，tilt 是图标里额外摆的姿势 [(轴, 度)…]。
    named：名字也写进 catalog.json（剧情里才有、不进商店的东西，名字没有别处登记）。"""
    def deco(fn):
        assert id not in ITEMS, id
        ITEMS[id] = dict(id=id, name=name, cat=cat, yaw=yaw, pitch=pitch, fill=fill, tilt=tilt, page=page, collider=collider,
                         lamps=lamps or [], roll=roll, named=named, fn=fn)
        return fn
    return deco


def dress(*parts):
    """只在图标里出现的陪衬（不进模型）。"""
    for p in parts:
        p.dress = True
    return list(parts)


_DROP = {}


def settle(id):
    """摆的时候差几毫米没挨上的零件：成串找出来，垂直落到碰着东西为止。按 Q1 网格算一次，图标和模型共用。"""
    if id in _DROP:
        return _DROP[id]
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    with quality(1):
        parts = [p for p in ITEMS[id]['fn']() if p.tris]
    out = [0.0] * len(parts)
    idx = [i for i, p in enumerate(parts) if not p.dress and p.mat != 'Steam']
    tri = {i: parts[i].v[parts[i].f] for i in idx}
    ground = min(t[..., 2].min() for t in tri.values())
    bvh = lambda t: BVHTree.FromPolygons([tuple(p) for p in t.reshape(-1, 3).tolist()], [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(len(t))], epsilon=0.0)
    tree = {i: bvh(tri[i]) for i in idx}
    pts = {i: np.unique(np.round(np.vstack([tri[i].reshape(-1, 3), tri[i].mean(1), (tri[i][:, 0] + tri[i][:, 1]) / 2, (tri[i][:, 1] + tri[i][:, 2]) / 2]), 3), axis=0) for i in idx}
    box = {i: (tri[i].reshape(-1, 3).min(0) - 0.13, tri[i].reshape(-1, 3).max(0) + 0.13) for i in idx}

    def touch(i, j):
        if (box[i][0] > box[j][1]).any() or (box[j][0] > box[i][1]).any():
            return False
        if tree[i].overlap(tree[j]):
            return True
        for a, b in ((i, j), (j, i)):
            p = pts[a]
            for c in p[((p > box[b][0]) & (p < box[b][1])).all(1)]:
                if tree[b].find_nearest(Vector(c), 0.12)[0] is not None:
                    return True
        return False
    left = set(idx)
    done = {i for i in idx if tri[i][..., 2].min() < ground + 0.06}

    def spread(todo):
        todo = list(todo)
        while todo:
            i = todo.pop()
            for j in sorted(left - done):
                if touch(i, j):
                    done.add(j)
                    todo.append(j)
    spread(done)
    down = Vector((0, 0, -1))
    while left - done:
        i = min(left - done, key=lambda k: (tri[k][..., 2].min(), k))
        grp, todo = {i}, [i]
        while todo:
            k = todo.pop()
            for j in sorted(left - done - grp):
                if touch(k, j):
                    grp.add(j)
                    todo.append(j)
        gap = min(tri[k][..., 2].min() for k in grp) - ground
        for a, b, d in ((grp, done, down), (done, grp, -down)):
            for k in a:
                for c in pts[k]:
                    for j in b:
                        if (c[:2] > box[j][0][:2]).all() and (c[:2] < box[j][1][:2]).all():
                            h = tree[j].ray_cast(Vector(c), d, gap)
                            if h[0] is not None:
                                gap = min(gap, h[3])
        gap += 0.02
        for k in sorted(grp):
            out[k] = round(out[k] + gap, 4)
            tri[k] = tri[k] - [0, 0, gap]
            pts[k] = pts[k] - [0, 0, gap]
            box[k] = (box[k][0] - [0, 0, gap], box[k][1] - [0, 0, gap])
            tree[k] = bvh(tri[k])
        done |= grp
        spread(grp)
    _DROP[id] = out
    return out


def build(id, q=1.0):
    with quality(q):
        parts = [p for p in ITEMS[id]['fn']() if p.tris]
    for p, d in zip(parts, settle(id)):
        if d:
            p.move(0, 0, -d)
    lo = min(p.v[p.f][..., 2].min() for p in parts if not p.dress)
    xy = np.vstack([p.v[p.f].reshape(-1, 3)[:, :2] for p in parts if not p.dress and p.mat != 'Steam'])
    c = (xy.min(0) + xy.max(0)) / 2
    for p in parts:
        p.move(-c[0], -c[1], -lo)
    return parts


# ---------------------------------------------------------------- 通用色块
flat('white', '#FFFFFF')
flat('ink', '#3A3344', '#2A2433')
flat('steel', '#F2F5FA', '#C3CBDC')
flat('steel_d', '#AAB3C8', '#7E88A2')
flat('gold', '#FFE39A', '#E3A53A')
flat('gold_d', '#D79A3C', '#B0702A')
flat('leaf', '#8FD068', '#4E9E45')
flat('leaf_d', '#5CA84F', '#2F7A3E')
flat('red', '#F2574F', '#CF2F38')
flat('wood_l', '#F3D9AC', '#DDB57E')
flat('wood_d', '#B97B4A', '#8C5434')


@tile('chopwood', 32, 128)
def _(c):
    c.grad([(0, '#C98A54'), (0.5, '#B06E3E'), (1, '#8E4F30')])
    for x, a in ((5, 0.35), (14, 0.25), (24, 0.3)):
        c.line([(x, 0), (x + 2, 60), (x - 1, 128)], '#7A4128', 1.4, a)
    c.line([(10, 0), (11, 128)], '#E8B27C', 2.2, 0.5)


@tile('bamboo', 32, 128)
def _(c):
    c.grad([(0, '#F4DFA8'), (0.6, '#E8C987'), (1, '#D9AF68')])
    c.line([(8, 0), (9, 128)], '#FFF3CE', 3, 0.7)
    c.line([(24, 0), (23, 128)], '#C89A54', 2.4, 0.5)


# ---------------------------------------------------------------- 零件

def steam(x, y, z, h=6.0, w=0.42, sway=0.9, ph=0.0, n=4):
    """一缕热气：两头尖的软带子。"""
    t = np.linspace(0, 1, seg(8) + 1)
    s = 0.35 + 0.65 * t
    p = np.stack([x + sway * s * np.sin(t * 5.4 + ph), y + 0.25 * sway * np.sin(t * 3.1 + ph * 1.7), z + h * t], 1)
    r = w * np.sin(np.pi * np.clip(t * 0.98 + 0.01, 0, 1)) ** 0.75
    r = np.maximum(r, 0.02)
    return sweep(p, np.stack([r * 0.55, r], 1), n, 'white', 'Steam', 180, 'round', caps=1, cast=0, noao=1)


def bowl_profile(r, h, foot=0.45, th=0.35, foot_h=0.55, belly=0.62, lip=0.0, m=6):
    """碗的截面：从底足外侧往上，翻过口沿，再到内底。"""
    f = r * foot
    out = spline([(f, foot_h), (r * (belly + 0.12), h * 0.30), (r * 0.94, h * 0.66), (r + lip, h)], m)
    inn = spline([(r + lip - th, h - 0.02), (r * 0.94 - th, h * 0.66), (r * (belly + 0.06) - th * 0.6, h * 0.30 + th), (0, foot_h + th)], m)
    foot_p = np.array([(0, foot_h * 0.55), (f - 0.32, foot_h * 0.5), (f - 0.25, 0), (f, 0)])
    lipm = np.array([(r + lip - th * 0.25, h + th * 0.28), (r + lip - th * 0.75, h + th * 0.26)])
    return foot_p, out, lipm, inn


def bowl(r, h, n, tex_out, tex_in, mat='Ware', lip=None, grp='bowl', m=5, **kw):
    foot, out, lipm, inn = bowl_profile(r, h, m=m, **kw)
    a = lathe(np.vstack([foot[2:], out]), n, tex_out, mat, 40, vs=np.r_[0, 0.02, 0.05 + 0.95 * arclen(out)], grp=grp)
    parts = [a, lathe(np.vstack([out[-1:], lipm, inn[:1]]), n, lip or tex_in, mat, 180, grp=grp), lathe(inn, n, tex_in, mat, 180, grp=grp)]
    if foot[1][0] > 0:
        parts.append(lathe(foot[:3], n, lip or tex_in, mat, 30, grp=grp))
    return parts


def plate(r, h, n, tex, mat='Ware', rim=0.72, foot=0.55, th=0.35, ang=60, sy=1.0, under=None, grp='plate', **fx):
    """盘子：俯视投影贴图，花纹画在贴图上。"""
    f, B, C = r * foot, (r * (rim + 0.06), h * 0.52 + th * 0.4), (r * rim * 0.92, h * 0.36 + th * 0.3)
    top = np.array([(r, h), (r - th * 0.4, h + th * 0.35), B, C, (0, h * 0.30 + th * 0.3)])
    # 底面跟着正面走，始终比正面低一个厚度，不会从盘心里顶出来
    bot = np.array([(0, 0), (f, 0), (f + 0.12, max(C[1] - th, 0.15)), (B[0] + 0.15, B[1] - th * 0.9), (r, h)])
    fx = dict(dict(aomin=0.84), **fx)
    a = lathe(bot, n, under or tex, mat, ang, uv='top', box=r, grp=grp, **fx)
    b = lathe(top, n, tex, mat, ang, uv='top', box=r, grp=grp, **fx)
    for p in (a, b):
        p.scale(1, sy, 1)
    return [a, b]


def rod(a, b, r0, r1, n, tex, mat='Wood', cap='round', k=1, **fx):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, k + 1)[:, None]
    return sweep(a + (b - a) * t, np.linspace(r0, r1, k + 1), n, tex, mat, 60, cap, caps=1, **fx)


def chopsticks(at, yaw, length=21, lift=0.0, gap=0.9, tex='chopwood', tip=None, r=0.38):
    """一双筷子，头朝 +X 方向，绕 at 转 yaw，尾端抬高 lift。"""
    out = []
    for i, dy in enumerate((-gap / 2, gap / 2)):
        p = rod((-length / 2, dy * 1.15, lift), (length / 2, dy * 0.72, 0), r, r * 0.52, 6, tex, 'Wood')
        out.append(p.rot('z', yaw + (i * 1.6)).move(*at))
        if tip:
            q = rod((-length / 2 + length * 0.02, dy * 1.15, lift * 0.98), (-length / 2 + length * 0.12, dy * 1.12, lift * 0.88), r * 1.06, r * 1.03, 6, tip, 'Ware', 'flat')
            out.append(q.rot('z', yaw + (i * 1.6)).move(*at))
    return out


def spoon(length=17, bowl_r=2.0, tex='steel', mat='Metal', ratio=1.45, deep=0.6, neck=0.28, end=0.55, n=7, th=0.14):
    """勺子：平放，勺头在 -X 端，凹面朝上。"""
    L = bowl_r * ratio
    ol = np.array([(-L * math.cos(a) - (length / 2 - L), bowl_r * math.sin(a) * (1 - 0.14 * math.cos(a))) for a in np.linspace(0, 2 * math.pi, seg(16), endpoint=False)])
    cx = -(length / 2 - L)

    def h(d, p):
        q = np.hypot((p[:, 0] - cx) / L, p[:, 1] / bowl_r)
        return deep * np.clip(q, 0, 1) ** 2.2
    f = puff(ol, 0.9, h, False, tex, mat, 180, grp='spoon')
    g = puff(ol, 0.9, lambda d, p: h(d, p) - th, False, tex, mat, 180, grp='spoon').flip()
    s = np.linspace(0, 1, seg(8) + 1)
    x = cx + L * 0.93 + (length / 2 - (cx + L * 0.93)) * s
    z = deep * 0.92 + 0.55 * np.sin(s * math.pi * 0.62) * 1.1 - 0.05
    w = neck + (end - neck) * smooth(0.25, 0.95, s)
    hd = sweep(np.stack([x, np.zeros_like(x), z], 1), np.stack([np.full_like(w, th * 0.95), w], 1), n, tex, mat, 60, 'round', up=(0, 0, 1), caps=1, grp='spoon')
    return [f, g, hd]


def lay(parts, hard, yaw, x, y, soft=(), sink=0.02, dip=0.5):
    """把勺子这类长东西搁到 hard 上（soft 可以陷进去 dip）：所有不穿过去的倾角里，挑重心最低的那个。"""
    w = np.array([(a, b, 6 - a - b) for a in range(7) for b in range(7 - a)]) / 6
    q = np.concatenate([np.einsum('kc,tcx->tkx', w, p.v[p.f]).reshape(-1, 3) for p in parts])
    q = q[np.unique(np.round(q / 0.25).astype(int), axis=0, return_index=True)[1]]

    def lift(a):
        v = q @ (rotm('z', yaw) @ rotm('y', a)).T + (x, y, 0)
        h = height(hard, v[:, :2])
        if soft:
            h = np.maximum(h, height(soft, v[:, :2]) - dip)
        return (h - v[:, 2]).max() - sink
    a = min(range(-32, 33, 4), key=lift)
    a = min(np.arange(a - 4, a + 4.1, 0.5), key=lift)
    z = lift(a)
    return [p.rot('y', a).rot('z', yaw).move(x, y, z) for p in parts]


# ---- 米饭

@tile('rice', 192, 192)
def _(c):
    c.fill('#E4DAE4')
    g = np.random.default_rng(5)
    cols = ['#FFFFFF', '#FFFDF4', '#FFF9EC', '#F9F2EE']
    for i in range(1150):
        x, y, a = g.uniform(-4, 196), g.uniform(-4, 196), g.uniform(0, 180)
        c.oval(x, y + 0.9, 7.6, 4.0, '#D3C5D6', 1, a)
        c.oval(x, y, 6.9, 3.3, cols[int(g.integers(4))], 1, a)
        c.oval(x, y - 0.9, 4.0, 0.9, '#FFFFFF', 1, a)


@tile('grain', 24, 24)
def _(c):
    c.grad([(0, '#FFFFFF'), (0.6, '#FFFDF6'), (1, '#F2ECF2')])


def grain(l=0.45, w=0.21):
    """一粒米。"""
    p = ball(l, w, w * 0.92, 5, 2, 'grain', 'Pale', 180, uv='front')
    return p


def grains(base, n, seed, keep=None, l=0.45, w=0.21, sink=0.03, spread=0.0, tex=None, model=None, tilt=24):
    """在曲面上撒米粒，躺着、方向随机。base 用低档网格取样，保证两档精度摆放一致。model 换一种米粒，tilt 是两头翘起来的最大角度。"""
    g = rng(seed + 1000)
    pts = sample(base, n, seed, keep, spread)
    k = model or grain(l, w)
    if tex:
        k.set(tex=tex)
    out = []
    for q, nn in pts:
        s = g.uniform(0.88, 1.15)
        out.append(put(k.copy().scale(s).rot('y', g.uniform(-tilt, tilt)), q, nn, g.uniform(0, 360), sink))
    o = join(out)
    o.fx.update(lw=0.45, ink=(0.70, 0.62, 0.78))
    return o


def mound(r, h, z, n, m, tex='rice', mat='Pale', pw=2.0, bump=0.06, seed=1, sy=1.0, k=7.0, **fx):
    """饭团状的小丘：俯视投影贴图，表面有起伏。"""
    g = rng(seed)
    ph = g.uniform(0, 6.28, 6)

    def fn(x, y):
        q = np.clip(np.hypot(x, y / sy) / r, 0, 1)
        b = np.sin(x * k / r + ph[0]) * np.sin(y * k / r + ph[1]) + 0.6 * np.sin(x * k * 1.7 / r + ph[2] + y * 2 / r) * np.sin(y * k * 1.6 / r + ph[3])
        return h * (1 - q ** pw) + bump * b * h * (1 - q ** 6)
    d = disc(r, z, n, tex, mat, m, None, 180, **fx)
    qq = np.linspace(0, 1, 65)
    ln = np.r_[0, np.cumsum(np.hypot(np.diff(qq * r), np.diff(h * (1 - qq ** pw))))]
    q = np.hypot(d.v[:, 0], d.v[:, 1]) / r
    k2 = np.where(q > 1e-6, np.interp(q, qq, ln / ln[-1]) / np.maximum(q, 1e-6), 0)
    d.uv = (0.5 + d.v[:, :2] / (2 * r) * k2[:, None])[d.f]
    d.v[:, 1] *= sy
    d.v[:, 2] = z + fn(d.v[:, 0], d.v[:, 1])
    return d, fn


# ---- 罐

def can(r, h, tex, n=32, neck=0.42, tab=True, metal='steel', grp='can', **fx):
    """易拉罐：罐身贴标签，上下收口是金属。"""
    a = lathe([(r * 0.99, 0.62), (r, 0.8), (r, h - neck - 0.55), (r * 0.985, h - neck - 0.25)], n, tex, 'Ware', 40, vs=[0, 0.02, 0.985, 1], grp=grp, **fx)
    foot = lathe([(0, 0.35), (r * 0.62, 0.30), (r * 0.80, 0), (r * 0.86, 0), (r * 0.99, 0.62)], n, metal, 'Metal', 50, grp=grp)
    e = r * 0.985
    top = lathe([(e, h - neck - 0.25), (r * 0.90, h - 0.22), (r * 0.915, h - 0.05), (r * 0.89, h), (r * 0.85, h - 0.02), (r * 0.83, h - 0.42), (0, h - 0.40)],
                n, metal, 'Metal', 40, grp=grp)
    out = [foot, a, top]
    if tab:
        ol = fillet([(-0.62, -0.95), (0.62, -0.95), (0.72, 0.6), (0.35, 1.05), (-0.35, 1.05), (-0.72, 0.6)], 0.3, 2, True) * (r / 3.0)
        hole = circle(0.30 * r / 3.0, 8, 0, -0.42 * r / 3.0)
        t = slab(ol, 0.12, 0.03, 'steel', 'Metal', holes=[hole], sidetex='steel')
        out.append(t.move(0, -0.1 * r, h - 0.36))
        mouth = puff(circle(0.62 * r / 3.0, 12, 0, 0, 0.5 * r / 3.0), 0, lambda d, p: 0.02 + d * 0, False, 'steel_d', 'Metal', 30, lw=0.5)
        out.append(mouth.move(0, -0.52 * r, h - 0.40))
    return out


# ---- 小点缀

def droplets(base, n, seed, r=(0.12, 0.34), keep=None, mat='Ice', tex='white', stretch=1.25):
    """罐壁上的水珠。"""
    g = rng(seed + 7)
    out = []
    for q, nn in sample(base, n, seed, keep, r[1] * 1.7):
        s = g.uniform(0, 1) ** 1.8 * (r[1] - r[0]) + r[0]
        b = ball(s, s * stretch, s * 0.62, 7, 4, tex, mat, 180, z0=-8, uv='top')
        x = unit(np.cross([0, 0, 1.0], nn)) if abs(nn[2]) < 0.95 else np.array([1.0, 0, 0])
        y = np.cross(nn, x)
        b.v = b.v @ np.stack([x, y, nn], 1).T + q
        out.append(b)
    o = join(out)
    o.fx.update(lw=0.55)
    return o


def flecks(base, n, seed, tex, mat, size=0.2, keep=None, aspect=1.6, th=0.04, sides=4, spread=0.0, **fx):
    """撒在表面的小片：芝麻、葱花、辣椒碎、海苔粉。"""
    g = rng(seed + 3)
    out = []
    for q, nn in sample(base, n, seed, keep, spread):
        s = size * g.uniform(0.75, 1.3)
        a = np.arange(sides) / sides * 2 * math.pi
        top = np.stack([s * np.cos(a), s / aspect * np.sin(a), np.full(sides, th)], 1)
        P = np.vstack([top * [1, 1, 0] + [0, 0, -0.03], [[0, 0, th * 2.0]]])
        f = [(i, (i + 1) % sides, sides) for i in range(sides)]
        uv = np.full((len(f), 3, 2), 0.5)
        uv[..., 1] = g.uniform(0.1, 0.9)
        out.append(put(Part(P, f, uv, tex, mat, 60), q, nn, g.uniform(0, 360)))
    o = join(out)
    o.fx.update(dict(lw=0.4), **fx)
    return o


# ---- 盘盒类的壳

def tray(outline, h, th, tex, mat='Ware', taper=0.9, floor=0.3, bev=0.15, intex=None, grp='tray', riml=None, lift=None, ang=45, **fx):
    """敞口浅盒：outline 是口沿外轮廓（逆时针），底按 taper 收小。贴图：外壁 u 绕圈 v 高度，内底俯视投影。"""
    o = np.asarray(outline, float)
    if area2(o) < 0:
        o = o[::-1]
    c = (o.min(0) + o.max(0)) / 2
    k = lambda s: c + (o - c) * s
    lo, hi = o.min(0), o.max(0)
    w = float((hi - lo).max())
    inn = offset(o, th)
    c2 = lambda s: c + (inn - c) * s
    zl = (lambda p: np.zeros(len(p))) if lift is None else lift

    def ring(p, z, f=1.0):
        return np.c_[p, z + zl(p) * f]

    def band(rows, vs, t, flip=False):
        P = np.array([np.vstack([r, r[:1]]) for r in rows])
        U = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[0][:, :2], axis=0), axis=1))]
        UV = np.stack(np.broadcast_arrays(U[None] / U[-1], np.asarray(vs, float)[:, None]), -1)
        return surf(P, UV, t, mat, ang, flip, grp=grp, **fx)
    bot = k(taper)
    out = [band([ring(offset(bot, bev), 0, 0), ring(bot, bev, 0), ring(o, h - th * 0.3), ring(offset(o, th * 0.3), h), ring(offset(o, th * 0.7), h), ring(inn, h - th * 0.3)],
                [0, 0.03, 0.93, 0.95, 0.98, 1], riml or tex)]
    if riml:
        a = band([ring(offset(bot, bev), 0, 0), ring(bot, bev, 0), ring(o, h - th * 0.3)], [0, 0.03, 1], tex)
        b = band([ring(o, h - th * 0.3), ring(offset(o, th * 0.3), h), ring(offset(o, th * 0.7), h), ring(inn, h - th * 0.3)], [0, 0.3, 0.7, 1], riml)
        out = [a, b]
    ib = c2(taper + (1 - taper) * (floor / h))
    uvp = lambda p: 0.5 + (p[..., :2] - c) / w
    P = np.array([np.vstack([r, r[:1]]) for r in (ring(inn, h - th * 0.3), ring(ib, floor + bev, 0), ring(offset(ib, bev), floor, 0))])
    out.append(surf(P, uvp(P), intex or tex, mat, ang, grp=grp, **fx))
    fl = offset(ib, bev)
    p, f = tri2d(fl)
    out.append(Part(np.c_[p, np.full(len(p), floor)], f, uvp(p)[f], intex or tex, mat, ang, grp=grp, **fx))
    fb = offset(bot, bev)
    p, f = tri2d(fb)
    out.append(Part(np.c_[p, np.zeros(len(p))], f[:, ::-1], uvp(p)[f[:, ::-1]], tex if not intex else intex, mat, ang, grp=grp, **fx))
    return out


def loaf(outline, rows, tex, mat, ang=180, uv='polar', **fx):
    """一圈轮廓按 (缩放, z) 逐层叠成的实心块，首尾缩到 0 就封口；从 -Z 面到 +Z 面。"""
    o = np.asarray(outline, float)
    if area2(o) < 0:
        o = o[::-1]
    c = (o.min(0) + o.max(0)) / 2
    lp = np.vstack([o, o[:1]]) - c
    rows = np.asarray(rows, float)
    P = np.stack([np.c_[c + lp * s, np.full(len(lp), z)] for s, z in rows])
    if uv == 'polar':
        R = np.linalg.norm(lp, axis=1).mean()
        d = np.r_[0, np.cumsum(np.hypot(np.diff(rows[:, 0] * R), np.diff(rows[:, 1])))]
        i = int(np.argmin(np.abs(d - d[-1] / 2)))
        t = np.where(np.arange(len(d)) <= i, d / d[i], (d[-1] - d) / (d[-1] - d[i]))
        ext = np.abs(lp).max()
        UV = 0.5 + lp[None] / ext * 0.5 * t[:, None, None]
    elif uv == 'cyl':
        d = np.r_[0, np.cumsum(np.hypot(np.diff(rows[:, 0]), np.diff(rows[:, 1])))]
        u = arclen(lp)
        UV = np.stack(np.broadcast_arrays(u[None], (d / d[-1])[:, None]), -1)
    else:
        ext = np.abs(lp).max(0)
        UV = 0.5 + (P[..., :2] - c) / (2 * ext)
    return surf(P, UV, tex, mat, ang, **fx)


def leafshape(l, w, n=9, tip=1.6, base=1.0):
    """叶片轮廓：根在 (0,0)，尖在 (l,0)。"""
    t = np.linspace(0, 1, seg(n) + 1)
    y = w / 2 * np.sin(np.pi * t ** (1 / base)) ** 0.9 * (1 - t ** (3 * tip) * 0.35)
    up = np.stack([l * t, y], 1)
    dn = np.stack([l * t, -y], 1)
    return np.vstack([dn, up[-2:0:-1]])
