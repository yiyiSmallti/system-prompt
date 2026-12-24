"""预览镜头：单件三视角、樱花夹道和各场景、远近简模对比。
  python preview.py sheet  --tex 贴图目录 --out 输出目录 --ids sakura_a,pine
  python preview.py scenes --tex 贴图目录 --out 输出目录 --shots 01_avenue,03_yard
  python preview.py far    --tex 贴图目录 --out 输出目录
默认直接用生成器的网格；给 --fbx 目录就改用导出的 FBX（终稿用这个，等于顺带验证导出）。
"""
import argparse, sys, time
from pathlib import Path
import bpy
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import raster
from raster import Scene, mips, hex3
from look import MATERIALS, SUN

SMALL = ('bush_round', 'hedge', 'flowers_a', 'flowers_b', 'grass', 'wisteria', 'ivy', 'lotus', 'potted_a', 'potted_b', 'potted_c')
_mesh, _tex = {}, {}


def asset_ids():
    from grow import ASSETS
    return list(ASSETS)


def asset(i, a, far=False):
    key = i + ('_far' if far else '')
    if key not in _mesh:
        if a.fbx:
            _mesh[key] = from_fbx(Path(a.fbx) / f'{key}.fbx')
        else:
            from grow import ASSETS
            m, f = ASSETS[i][0]()
            _mesh[i] = m.arrays()
            if f:
                _mesh[i + '_far'] = f.arrays()
    return _mesh[key]


def from_fbx(path):
    """重新导入 FBX，取回位置、法线、UV、顶点色、材质名。"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    new = [o for o in bpy.data.objects if o not in before]
    o = next(o for o in new if o.type == 'MESH')
    me = o.data
    n = len(me.loops)
    vi, co, no, uv, col = np.empty(n, np.int32), np.empty(len(me.vertices) * 3, np.float32), np.empty(n * 3, np.float32), np.empty(n * 2, np.float32), np.empty(n * 4, np.float32)
    me.loops.foreach_get('vertex_index', vi); me.vertices.foreach_get('co', co); me.corner_normals.foreach_get('vector', no)
    me.uv_layers[0].uv.foreach_get('vector', uv)
    ca = me.color_attributes['Col']
    ca.data.foreach_get('color_srgb', col)
    M = np.array(o.matrix_world)
    P = (co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])[vi]
    N = no.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
    names = [s.material.name.split('.')[0] for s in o.material_slots]
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    out = dict(P=P, N=N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9), UV=uv.reshape(-1, 2), C=col.reshape(-1, 4)[:, :3], T=np.arange(n).reshape(-1, 3), M=[names[k] for k in mi])
    for x in new:
        bpy.data.objects.remove(x)
    return out


def scene(a, sun=SUN, night=False, haze=('#E4F2FC', 18., 120., .60), leaf=0., sky_yaw=0., sky_seed=5, tint=(.40, .42, .74)):
    if a.sun:
        sun = [float(v) for v in a.sun.split(',')]
    s = Scene(sun, raster.sky_texture(night, seed=sky_seed), sky_yaw, haze if not night else ('#2B3370', 14., 90., .62), tint if night else None)
    for n, m in MATERIALS.items():
        if m['tex'] not in _tex:
            _tex[m['tex']] = mips(Path(a.tex) / m['tex'], m['kind'] == 'cutout')
        s.material(n, m['color'], m['shade'], _tex[m['tex']], cut=m['kind'] == 'cutout', recv=leaf if m['kind'] == 'cutout' else 1.)
    return s


# ------------------------------------------------------------------ 预览用地面
def tile(name, fn, n=1024):
    if name not in _tex:
        _tex[name] = mips(fn(n), False)
    return _tex[name]


def pave(n, rows=10, seed=1, cols=5, pal=('#F1E8DE', '#EADFD5', '#F6EEE5', '#E3D8D3', '#EDE3DB'), joint='#C6B8BE', lite='#FBF6EF'):
    """错缝石板：几种暖灰，缝略深，砖边一道亮线。"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    r = np.floor(yy * rows).astype(int)
    x = xx * cols + (r % 2) * .5
    c = np.floor(x).astype(int) % cols
    a = np.array([hex3(k) for k in pal], np.float32)[(rng.random((rows, cols))[r, c] * len(pal)).astype(int)]
    fx, fy = (x % 1) / cols * n, (yy * rows % 1) / rows * n
    e = np.minimum(np.minimum(fx, n / cols - fx), np.minimum(fy, n / rows - fy))
    a = np.where((e < 5.5)[..., None], np.array(hex3(lite), np.float32), a)
    return np.where((e < 2.6)[..., None], np.array(hex3(joint), np.float32), a).astype(np.float32)


def lawn(n, seed=2):
    from paint import fnoise
    rng = np.random.default_rng(seed)
    f, g = fnoise((n, n), 34, 34, rng), fnoise((n, n), 9, 9, rng)
    a = np.broadcast_to(np.array(hex3('#A6D671'), np.float32), (n, n, 3)).copy()
    a[f > .45] = hex3('#B6E17D'); a[f < -.55] = hex3('#95CB68')
    a[g > 1.35] = hex3('#C6EA8E'); a[g < -1.5] = hex3('#86C064')
    return a


def ground_mats(s):
    s.material('pave', shade='#B3A7D3', tex=tile('pave', pave), wuv=.30, size=1024)
    s.material('lawn', shade='#83A9C8', tex=tile('lawn', lawn), wuv=.22, size=1024)
    s.material('stone', '#F2EDE7', '#B7AED2'); s.material('white', '#FBF6EE', '#C4BCDE'); s.material('blue', '#6F97CE', '#5469A8'); s.material('glass', '#A9D2F2', '#86ABDE')
    s.material('wood', '#C99B6E', '#8E6F9A'); s.material('red', '#E5604F', '#A84A76'); s.material('dark', '#5A6488', '#454C78'); s.material('water', '#8FD0EA', '#74AEDC')
    s.material('man', '#90A8CC', '#6F7FAE'); s.material('lamp', '#FFE7BC', '#FFE7BC', glow=1., cast=False)
    for k, (c, d) in enumerate((('#FDE4EC', '#DDB2DC'), ('#F8C9D8', '#CE9DD0'), ('#FFF3F6', '#E2C2E4'))):
        s.material(f'petal{k}', c, d, cast=False)


def backdrop(s, a, rng, y0=70, half=170, trees=26, hills=True, side=None):
    """远处：一排远树、几重淡淡的山，不让地面直通天边。side=(x 近, x 远, y0, y1) 时两侧也补远树。"""
    s.material('hill1', '#9FCB9A', '#7FAAB8'); s.material('hill2', '#A9CDC4', '#93B5D2')
    if hills:
        for k in range(9):
            x = -half * 1.5 + k * half * .375 + rng.uniform(-9, 9)
            s.ball((x, y0 + 150 + rng.uniform(-12, 12), -8), (rng.uniform(42, 60), 26, rng.uniform(26, 44)), 'hill2', 26, 13)
            s.ball((x + 22, y0 + 92, -8), (rng.uniform(34, 50), 20, rng.uniform(15, 24)), 'hill1', 26, 13)
    for k in range(trees):
        i = ('tree_green_a', 'tree_green_b', 'sakura_b', 'tree_green_a')[k % 4]
        x = -half * .5 + half * (k + .5) / trees
        s.add(asset(i, a, True), (x + rng.uniform(-1.5, 1.5), y0 + rng.uniform(-2, 9), 0), rng.uniform(0, 360), rng.uniform(1., 1.5))
    if side:
        x0, x1, ya, yb = side
        for sd in (-1, 1):
            for k in range(int((yb - ya) / 4.2)):
                i = ('tree_green_a', 'tree_green_b', 'tree_green_a', 'sakura_a')[(k + (sd > 0)) % 4]
                s.add(asset(i, a, True), (sd * rng.uniform(x0, x1), ya + k * 4.2 + rng.uniform(-1.4, 1.4), 0), rng.uniform(0, 360), rng.uniform(1., 1.4))


def petals(s, rng, n, place, size, ground=True):
    """花瓣：带缺口的小片，地上的平躺，空中的随便翻。"""
    shp = np.array([(0, -.5), (.34, -.12), (.30, .34), (.10, .5), (0, .40), (-.10, .5), (-.30, .34), (-.34, -.12)])
    for m in range(3):
        k = n // 3
        c = np.array([place(rng) for _ in range(k)], float)
        th, sz = rng.uniform(0, 2 * np.pi, k), rng.uniform(*size, k)
        P = np.zeros((k, 8, 3))
        P[..., 0] = (shp[:, 0] * np.cos(th)[:, None] - shp[:, 1] * np.sin(th)[:, None]) * sz[:, None]
        P[..., 1] = (shp[:, 0] * np.sin(th)[:, None] + shp[:, 1] * np.cos(th)[:, None]) * sz[:, None]
        if not ground:
            for ax in (1, 0):
                t = rng.uniform(-1.3, 1.3, k)[:, None]
                u, z = P[..., ax].copy(), P[..., 2].copy()
                P[..., ax], P[..., 2] = u * np.cos(t) - z * np.sin(t), u * np.sin(t) + z * np.cos(t)
        P += c[:, None]
        T = (np.arange(k)[:, None, None] * 8 + np.array([(0, i, i + 1) for i in range(1, 7)])[None]).reshape(-1, 3)
        s.prim(P.reshape(-1, 3), np.tile([0, 0, 1.], (k * 8, 1)), T, f'petal{m}')


# ------------------------------------------------------------------ 单件三视角
def sheet(a):
    out = Path(a.out)
    for i in a.ids.split(','):
        t0 = time.time()
        g = asset(i, a, a.far and i not in SMALL)
        s = scene(a)
        ground_mats(s)
        s.material('floor', '#DCE8C8', '#ABB8D2')
        s.plane(-60, 60, -60, 60, 0, 'floor')
        lo, hi = g['P'].min(0), g['P'].max(0)
        H, W = hi[2], max(hi[0] - lo[0], hi[1] - lo[1])
        z0 = 2.4 if i == 'wisteria' else 0.
        s.add(g, (0, 0, z0))
        if i == 'ivy':
            s.box((5, .2, 3.4), (0, .10, 0), 'white')
        if i == 'wisteria':
            s.box((3, .12, .12), (0, 0, 2.4), 'white')
        if i == 'lotus':
            s.plane(-3, 3, -3, 3, .004, 'water')
        if i not in SMALL:
            s.person((W * .40, -W * .30, 0), 'man')
            d = max(H, W * .95) * 1.36
            leaf = g['P'][(g['P'][:, 2] > H * .34) & (g['P'][:, 2] < H * .62)]
            p = leaf[np.argmin(leaf[:, 1] + .25 * np.abs(leaf[:, 0]))]
            V = [((0, -d, 1.6), (0, 0, H * .49), 35), ((W * .12, -W * .30 - .5, 1.6), (-W * .02, W * .08, H * .66), 22),
                 ((p[0] + .4, p[1] - 2.1, p[2] - .35), (p[0] - .15, p[1] + .5, p[2] + .05), 32)]
        else:
            z = z0 + (hi[2] + lo[2]) / 2; e = max(W, hi[2] - lo[2])
            s.person((e * .5 + .45, .25, 0), 'man')
            low = i in ('ivy', 'wisteria')
            V = [((0, -max(2.0, e * 1.5), 1.6 if e > 1.4 or low else 1.0), (0, 0, z), 34 if e > 1.4 else 40),
                 ((e * .55, -e * .95, z + e * (-.45 if low else .95)), (0, 0, z), 38), ((-e * .25, -e * .85, z + e * .30), (-e * .06, 0, z + e * .04), 48)]
        s.bake(); s.shadow_map((0, 0, H * .4), max(W, H) * .95 + 1)
        im = Image.new('RGB', (a.w * 3 + 16, a.h), '#FFFFFF')
        for k, (p, t, l) in enumerate(V):
            im.paste(s.shot(None, p, t, l, a.w, a.h, 3), (k * (a.w + 8), 0))
        out.mkdir(parents=True, exist_ok=True)
        im.save(out / f'plant_{i}{"_far" if a.far else ""}.jpg', quality=90)
        print('SHOT', i, round(time.time() - t0, 1), flush=True)


# ------------------------------------------------------------------ 樱花夹道
def avenue(a, night=False):
    """十二棵樱花夹道：左右各六棵，枝条在路上方交拢。"""
    rng = np.random.default_rng(7)
    s = scene(a, (.55, -.16, .80), night=night, sky_yaw=62)
    ground_mats(s)
    L0, L1, hw = -14, 58, 2.7
    s.plane(-hw, hw, L0, L1, 0, 'pave')
    for k in (-1, 1):
        s.plane(min(k * hw, k * 60), max(k * hw, k * 60), L0, 110, .03, 'lawn')
        for y in np.arange(L0, L1, 1.):
            s.box((.18, .985, .12), (k * (hw + .09), y + .5, 0), 'stone', bevel=.02)
    s.plane(-hw, hw, L1, 110, .02, 'lawn')
    il = ('sakura_a', 'sakura_c', 'sakura_b', 'sakura_a', 'sakura_b', 'sakura_c')
    ir = ('sakura_b', 'sakura_a', 'sakura_c', 'sakura_b', 'sakura_c', 'sakura_a')
    yl, yr = (10, 200, 95, 300, 150, 40), (170, 260, 20, 80, 215, 320)
    for k in range(6):
        for sd, ids, yw in ((-1, il, yl), (1, ir, yr)):
            s.add(asset(ids[k], a), (sd * (3.92 + rng.normal(0, .10)), 2.2 + 6.6 * k + (0 if sd < 0 else 1.6), .03), yw[k], rng.uniform(.98, 1.05))
    for k in range(9):        # 外侧和尽头的远树，压住天际
        for sd in (-1, 1):
            i = ('sakura_b', 'tree_green_a', 'sakura_c', 'tree_green_b')[(k * 3 + (sd > 0)) % 4]
            s.add(asset(i, a, k > 1), (sd * (13.5 + rng.uniform(-1.5, 2.5)), 4 + k * 6.2 + rng.uniform(-1, 1), 0), rng.uniform(0, 360), rng.uniform(.95, 1.15))
    backdrop(s, a, rng, 100, side=(22, 34, 6, 96))
    def many(i, pts, sc):
        for p in pts:
            s.add(asset(i, a), (p[0], p[1], .02), rng.uniform(0, 360), rng.uniform(*sc))
    for sd in (-1, 1):
        for k in range(24):
            s.add(asset('hedge', a), (sd * 7.7, -11 + k * 2., .02), 90 + (180 if k % 2 else 0))
        many('grass', [(sd * rng.uniform(hw + .4, 7.1), rng.uniform(-3, 26)) for _ in range(95)], (.6, 1.1))
        many('grass', [(sd * (hw + .42 + rng.uniform(0, .22)), rng.uniform(-3, 40)) for _ in range(80)], (.55, .95))
        for k in range(11):
            y = -1.2 + k * 3.3 + rng.uniform(-.4, .4)
            many(('flowers_b', 'flowers_a')[(k + (sd > 0)) % 2], [(sd * (hw + .85 + rng.uniform(0, .5)), y), (sd * (hw + 1.35), y + .85)], (.8, 1.05))
        many('bush_round', [(sd * 6.6, y) for y in (1.0, 8.6, 14.5, 22, 30)], (.9, 1.25))
    def on_path(r):
        x = r.uniform(-hw, hw) if r.random() < .45 else r.choice([-1, 1]) * (hw - abs(r.normal(0, .42)))
        return np.clip(x, -hw + .02, hw - .02), r.uniform(-6, 44) if r.random() < .5 else r.uniform(-4, 14), .006 + r.uniform(0, .004)
    petals(s, rng, 5200, on_path, (.045, .075))
    petals(s, rng, 3600, lambda r: (r.choice([-1, 1]) * r.uniform(hw + .2, 7), r.uniform(-4, 32), .045), (.045, .075))
    petals(s, rng, 150, lambda r: (r.uniform(-4, 4), r.uniform(-1.5, 24), r.uniform(.4, 5)), (.035, .06), False)
    TX = 1.1
    for x, w, h in ((TX, 7, 17), (TX - 13, 19, 9), (TX + 13, 19, 9)):       # 尽头的钟楼：给视线一个落点
        s.box((w, 7, h), (x, 88, 0), 'white'); s.box((w + .8, 7.8, .5), (x, 88, h), 'white')
        for r in range(int(h // 3.2)):
            for c in range(int(w // 2.4)):
                s.box((1.4, .2, 1.7), (x - w / 2 + 1.5 + c * 2.4, 84.45, 1.2 + r * 3.2), 'glass' if not night else 'lamp')
    for p in (((-4, 84), (4, 84)), ((4, 84), (4, 92)), ((4, 92), (-4, 92)), ((-4, 92), (-4, 84))):
        s.quad([(p[0][0] + TX, p[0][1], 17.5), (p[1][0] + TX, p[1][1], 17.5), (TX, 88, 23.5)], 'blue')
    s.cyl((TX, 84.5, 14.4), (TX, 84.3, 14.4), 1.5, 1.5, 'white', 24); s.cyl((TX, 84.35, 14.4), (TX, 84.25, 14.4), 1.3, 1.3, 'glass', 24)
    if night:
        for k in range(5):
            for sd in (-1, 1):
                x, y = sd * (hw + .55), 5.4 + k * 6.6 + (0 if sd < 0 else 1.6)
                s.cyl((x, y, 0), (x, y, 3.3), .05, .04, 'dark', 8); s.box((.30, .30, .40), (x, y, 3.3), 'lamp'); s.box((.38, .38, .07), (x, y, 3.7), 'dark')
                s.lamps.append(((x - sd * .2, y, 3.5), 8.5, (1.25, .92, .66)))
    s.bake(); s.shadow_map((0, 14, 2), 27)
    return s


# ------------------------------------------------------------------ 其余场景用的布景
class Local:
    """局部坐标里摆盒子：绕 z 转 yaw 再平移到 c。x 沿立面，-y 朝外。"""

    def __init__(o, s, c, yaw=0.):
        o.s, o.c, o.yaw = s, np.array(c, float), yaw
        r = np.radians(yaw); o.R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])

    def at(o, x, y, z=0.):
        return (*(o.R @ [x, y] + o.c[:2]), o.c[2] + z)

    def box(o, size, loc, mat, bevel=0.):
        o.s.box(size, o.at(*loc), mat, o.yaw, bevel)

    def quad(o, pts, mat):
        o.s.quad([o.at(*p) for p in pts], mat)


def sets(s):
    for n, c, d in (('cream', '#F7EEDF', '#C5B8DA'), ('navy', '#55699C', '#3F4A7C'), ('brick', '#D98469', '#94587C'), ('woodd', '#96705A', '#6C5180'), ('stone2', '#DAD5DA', '#A69FC8'), ('pink', '#F6C6D6', '#D29CC8'),
                    ('sky', '#9CC8EE', '#7D9BD8'), ('mint', '#7FD3A8', '#589FA6'), ('asph', '#A9AFC4', '#7E84AC'), ('line', '#F4F4F6', '#BFC0DC'), ('sand', '#EADFCB', '#B9AACF'), ('moss', '#8DB87A', '#6B8FA6')):
        s.material(n, c, d)
    s.material('water', '#FFFFFF', '#A9B9E4', tex=tile('water', water), wuv=.16, size=1024)
    s.material('flag', shade='#B3A7D3', tex=tile('flag', lambda n: pave(n, 6, 4, 4, ('#E3DEE0', '#D8D3DA', '#ECE7E6', '#CFCAD6'), '#ABA3BC', '#F3F0EF')), wuv=.24, size=1024)


def water(n, seed=3):
    """水面：浅青底，一层亮一点的网状波纹。"""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    a = np.broadcast_to(np.array(hex3('#7CC6E6'), np.float32), (n, n, 3)).copy()
    for k, col, w in ((26, '#92D4EE', .030), (60, '#D8F3FB', .0075)):
        p = rng.random((k, 2)); p = np.vstack([p + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
        q = np.c_[xx.ravel() + .012 * np.sin(yy.ravel() * 6 * np.pi), (yy.ravel() + .010 * np.sin(xx.ravel() * 8 * np.pi)) * 1.0]
        d = cKDTree(p).query(q, 2)[0]
        a[((d[:, 1] - d[:, 0]) < w).reshape(n, n)] = hex3(col)
    return a


def facade(s, c, w, floors, cols, yaw=0., wall='cream', roof='navy', fh=3.4, night=False, depth=8., door=None, seed=0):
    """带窗框、窗台、线脚、女儿墙和雨水管的立面。c 是立面底边中点，朝 -y。"""
    L, rng = Local(s, c, yaw), np.random.default_rng(seed)
    h = floors * fh + .5
    L.box((w, depth, h), (0, depth / 2, 0), wall); L.box((w + .16, .3, .55), (0, -.05, 0), 'stone2')
    for f in range(1, floors + 1):
        L.box((w + .12, .22, .18), (0, -.02, f * fh + .32), 'white')
    L.box((w + .5, depth + .5, .22), (0, depth / 2, h), 'white'); L.box((w + .3, depth + .3, .55), (0, depth / 2, h + .22), wall); L.box((w + .5, depth + .5, .14), (0, depth / 2, h + .77), roof)
    pw = w / cols
    for x in (-w / 2 + .25, w / 2 - .25):
        L.box((.11, .11, h), (x, -.09, 0), 'stone2')
    for f in range(floors):
        for k in range(cols):
            x, z = -w / 2 + pw * (k + .5), f * fh + 1.15
            if door is not None and f == 0 and k in door:
                L.box((1.9, .16, 2.5), (x, -.02, 0), 'woodd'); L.box((.78, .06, 2.1), (x - .43, -.11, .12), 'glass'); L.box((.78, .06, 2.1), (x + .43, -.11, .12), 'glass'); L.box((2.8, 1.3, .16), (x, -.62, 2.75), roof)
                continue
            ww, wh = min(1.75, pw * .72), 1.62
            L.box((ww, .06, wh), (x, -.02, z), 'lamp' if night and rng.random() < .55 else 'glass')
            for dx in (-ww / 2, 0, ww / 2):
                L.box((.075, .14, wh), (x + dx, -.03, z), 'white')
            for dz in (0, wh):
                L.box((ww + .10, .15, .08), (x, -.03, z + dz - .04), 'white')
            L.box((ww + .3, .30, .08), (x, -.10, z - .12), 'white')


def bench(s, x, y, yaw=0., z=0.):
    L = Local(s, (x, y, z), yaw)
    L.box((1.8, .46, .09), (0, 0, .36), 'wood', .02)
    for k in (-.62, .62):
        L.box((.16, .40, .36), (k, 0, 0), 'stone2')


def stone_lantern(s, x, y, k=1., lit=False):
    for sz, z in (((.62, .62, .16), 0), ((.26, .26, .86), .16), ((.52, .52, .12), 1.02), ((.40, .40, .36), 1.14), ((.78, .78, .12), 1.50), ((.46, .46, .14), 1.62), ((.16, .16, .18), 1.76)):
        s.box(tuple(v * k for v in sz), (x, y, z * k), 'stone2', bevel=.02)
    for dx, dy in ((0, -.205), (.205, 0), (-.205, 0)):
        s.box((.20 * k if dy else .02, .20 * k if dx else .02, .22 * k), (x + dx * k, y + dy * k, 1.21 * k), 'lamp' if lit else 'dark')


def rock(s, x, y, r, rng, z=0., mat='stone2'):
    s.ball((x, y, z + r * .22), (r * rng.uniform(.9, 1.3), r * rng.uniform(.8, 1.1), r * rng.uniform(.55, .8)), mat, 7, 5)


def put(s, a, i, x, y, yaw=None, k=1., z=0., rng=None, far=False):
    s.add(asset(i, a, far), (x, y, z), rng.uniform(0, 360) if yaw is None else yaw, k)


def begin(a, seed, sun, night=False, yaw=0., haze=None, water_=False):
    rng = np.random.default_rng(seed)
    s = scene(a, sun, night=night, sky_yaw=yaw, **({'haze': haze} if haze else {}))
    ground_mats(s); sets(s)
    return s, rng


def yard(a, night=False):
    """中庭：石圈里的大樱花，后面是教学楼。"""
    s, rng = begin(a, 11, (.50, -.42, .76), night, 60)
    s.plane(-70, 70, -30, 34, 0, 'pave')
    C = np.array([0., 14.])
    th = np.linspace(0, 2 * np.pi, 49)
    for r0, r1, z, m in ((0, 5.0, .40, 'lawn'), (5.0, 5.45, .46, 'stone')):
        for i in range(48):
            q = [(C[0] + r * np.cos(t), C[1] + r * np.sin(t), z) for r, t in ((r0, th[i]), (r1, th[i]), (r1, th[i + 1]), (r0, th[i + 1]))]
            s.quad(q if r0 else [q[0], q[1], q[2]], m)
            if r0:
                s.quad([(C[0] + r1 * np.cos(t), C[1] + r1 * np.sin(t), h) for t, h in ((th[i], 0), (th[i + 1], 0), (th[i + 1], z), (th[i], z))], 'stone2')
    put(s, a, 'sakura_big', *C, 205, 1., .38, rng)
    for k in range(46):
        t, r = rng.uniform(0, 6.283), rng.uniform(1.4, 4.7)
        put(s, a, 'grass', C[0] + r * np.cos(t), C[1] + r * np.sin(t), None, rng.uniform(.6, 1.), .39, rng)
    for k in range(17):
        t = k / 17 * 6.283 + .1
        put(s, a, ('flowers_b', 'flowers_a', 'flowers_b')[k % 3], C[0] + 4.35 * np.cos(t), C[1] + 4.35 * np.sin(t), None, 1., .38, rng)
    for t in (-2.35, -.80):
        bench(s, C[0] + 6.6 * np.cos(t), C[1] + 6.6 * np.sin(t), np.degrees(t) + 90)
    facade(s, (0, 33, 0), 46, 3, 14, night=night, door=(6, 7), seed=2)
    facade(s, (-25, 18, 0), 26, 3, 8, 90, night=night, seed=3); facade(s, (25, 18, 0), 26, 3, 8, -90, night=night, seed=4)
    for sd in (-1, 1):
        for y in (8, 16.5, 25):
            put(s, a, ('tree_green_b', 'ginkgo', 'tree_green_a')[int(y) % 3], sd * 19.5, y, None, 1., 0, rng); s.box((2.2, 2.2, .16), (sd * 19.5, y, 0), 'stone')
        put(s, a, 'potted_b', sd * 2.9, 31.6, None, 1.15, 0, rng)
        for k in range(5):
            s.add(asset('hedge', a), (sd * (8 + k * 2.), 31.0, 0), 0)
    put(s, a, 'potted_a', -7.6, 1.6, 20, 1.2, 0, rng); put(s, a, 'potted_c', -8.5, 1.1, 0, 1.2, 0, rng)
    petals(s, rng, 4200, lambda r: (*(C + (lambda t, d: np.array([np.cos(t), np.sin(t)]) * d)(r.uniform(0, 6.283), 5.6 + abs(r.normal(0, 3.4)))), .006 + r.uniform(0, .004)), (.05, .085))
    petals(s, rng, 1800, lambda r: (*(C + (lambda t, d: np.array([np.cos(t), np.sin(t)]) * d)(r.uniform(0, 6.283), 4.9 * r.random() ** .5)), .415), (.05, .08))
    petals(s, rng, 210, lambda r: (r.uniform(-9, 9), r.uniform(-1, 22), r.uniform(.3, 7)), (.045, .07), False)
    if night:
        for t in (-2.75, -1.95, -1.2, -.4, .6, 2.5):
            x, y = C[0] + 5.9 * np.cos(t), C[1] + 5.9 * np.sin(t)
            stone_lantern(s, x, y, .62, True); s.lamps.append(((x * .92, C[1] + (y - C[1]) * .92, .95), 8.4, (.74, .50, .33)))
        s.lamps += [((-6, 31, 3.), 12, (.6, .5, .36)), ((6, 31, 3.), 12, (.6, .5, .36))]
    s.bake(); s.shadow_map((0, 14, 3), 27)
    return s


def home(a):
    """住宅街角：院墙上爬着常春藤，绿篱、花坛、小樱花和门口的盆栽。"""
    s, rng = begin(a, 5, (.42, -.55, .72), yaw=150)
    s.plane(-40, 40, -14, 0, 0, 'asph'); s.plane(-40, 40, 0, 40, .12, 'pave')
    s.box((80, .22, .14), (0, -.05, 0), 'stone')
    for k in range(-8, 9):
        s.box((1.6, .16, .012), (k * 3.4, -5.2, 0), 'line')
    s.plane(-40, -1.05, 2.4, 40, .135, 'lawn'); s.plane(1.05, 40, 2.4, 40, .135, 'lawn')
    def wall(x0, x1, y, h=2.1):
        s.box((x1 - x0, .24, h), ((x0 + x1) / 2, y, .12), 'cream'); s.box((x1 - x0 + .1, .36, .10), ((x0 + x1) / 2, y, .12 + h), 'navy', bevel=.02); s.box((x1 - x0 + .04, .30, .30), ((x0 + x1) / 2, y, .12), 'stone2')
        for x in np.arange(x0 + .2, x1, 2.4):
            s.box((.34, .34, h + .18), (x, y, .12), 'cream'); s.box((.44, .44, .10), (x, y, .30 + h), 'navy', bevel=.02)
    wall(-15, -5.4, 4.6, 2.55); wall(5.4, 17, 4.6)
    facade(s, (-9.6, 10.5, .12), 11, 2, 4, seed=5, roof='brick', fh=3.); facade(s, (8.2, 11, .12), 12, 2, 4, seed=8, wall='white', fh=3., door=(0,))
    facade(s, (-2, 24, .12), 10, 3, 4, seed=9, wall='sky', fh=3.); facade(s, (-27, 13, .12), 13, 2, 4, 6, seed=12, wall='white', fh=3., door=(1,)); facade(s, (-46, 17, .12), 14, 3, 4, 4, seed=13, wall='cream', roof='brick', fh=3.)
    wall(-33, -16.4, 4.6, 1.5)
    for k, (x, y, i) in enumerate(((-19.4, 8.0, 'tree_green_a'), (-24.6, 6.6, 'sakura_a'), (-34.5, 9.5, 'ginkgo'), (-38.5, 6.5, 'sakura_b'), (-21.8, 3.3, 'sakura_young'))):
        put(s, a, i, x, y, None, 1., .13, rng)
    for k in range(8):
        s.add(asset('hedge', a), (-31.5 + k * 2.0, 3.7, .13), 0 if k % 2 else 180)
    for x, k in ((-13.7, .94), (-11.95, 1.03), (-10.2, .97), (-6.9, 1.0)):
        s.add(asset('ivy', a), (x, 4.47, .12), 0, k)
    s.add(asset('ivy', a), (15.2, 4.47, .12), 0, .8)
    for k in range(5):
        s.add(asset('hedge', a), (6.4 + k * 2., 3.7, .13), 0 if k % 2 else 180)
    for k in range(3):
        s.add(asset('hedge', a), (-2.0, 5.6 + k * 2., .13), 90); s.add(asset('hedge', a), (2.0, 5.6 + k * 2., .13), 90)
    put(s, a, 'sakura_young', -4.0, 3.5, 40, 1., .13, rng); put(s, a, 'sakura_young', 4.2, 4.0, 200, .95, .13, rng)
    put(s, a, 'sakura_b', -3.4, 14.5, 80, 1., .13, rng); put(s, a, 'tree_green_a', 3.8, 16.5, 10, .95, .13, rng); put(s, a, 'maple', 15.5, 7.4, 60, .8, .13, rng); put(s, a, 'sakura_c', -16.8, 8.2, 20, 1., .13, rng)
    for x in np.arange(-14, -4.6, 1.02):
        put(s, a, ('flowers_a', 'flowers_b')[int(x * 7) % 2], x, 3.55 + rng.uniform(-.05, .05), None, .95, .13, rng)
        put(s, a, 'grass', x + .45, 2.8 + rng.uniform(-.1, .1), None, .7, .13, rng)
    for x in np.arange(5.6, 15, 1.05):
        put(s, a, ('flowers_b', 'flowers_a', 'grass')[int(x * 5) % 3], x, 2.95, None, .92, .13, rng)
    for x, y, i, k in ((-1.55, 3.0, 'potted_b', 1.), (1.55, 3.0, 'potted_b', 1.05), (-1.65, 2.2, 'potted_c', 1.), (1.72, 2.1, 'potted_a', .95), (2.5, 2.35, 'potted_c', .9), (-2.55, 2.45, 'potted_a', .85)):
        put(s, a, i, x, y, None, k, .12, rng)
    put(s, a, 'bush_round', -5.0, 2.95, None, 1., .13, rng); put(s, a, 'bush_round', 5.0, 3.1, None, 1.1, .13, rng); put(s, a, 'bush_round', 3.0, 5.0, None, .9, .13, rng)
    petals(s, rng, 900, lambda r: (r.normal(-3, 4), r.uniform(-2, 3.4), .135 if r.random() < .8 else .14), (.045, .07)); petals(s, rng, 60, lambda r: (r.uniform(-6, 5), r.uniform(-3, 8), r.uniform(.4, 4)), (.04, .06), False)
    backdrop(s, a, rng, 60, trees=18)
    s.bake(); s.shadow_map((0, 6, 2), 22)
    return s


def shrine(a):
    """神社参道：鸟居、石灯笼，两边是松、竹、枫。"""
    s, rng = begin(a, 21, (-.58, -.30, .76), yaw=205)
    s.plane(-60, 60, -20, 90, 0, 'sand'); s.plane(-1.9, 1.9, -20, 30, .03, 'flag')
    for k in (-1, 1):
        s.plane(min(k * 3.3, k * 60), max(k * 3.3, k * 60), -20, 90, .05, 'lawn')
        for y in np.arange(-6, 30, 1.2):
            s.box((.22, 1.17, .14), (k * 3.3, y, 0), 'stone2', bevel=.03); 
            s.box((.16, 1.17, .07), (k * 1.98, y, 0), 'stone2', bevel=.02)
    for k in range(9):          # 台阶和高台
        s.box((7.2, 26 - k * .3, .16), (0, 30 + 13 + k * .15 + k * .15, k * .16), 'stone2', bevel=.02)
    def torii(y, k, z=0.):
        for x in (-2.25, 2.25):
            s.cyl((x * k, y, z), (x * .93 * k, y, z + 4.3 * k), .20 * k, .17 * k, 'red', 16); s.cyl((x * k, y, z), (x * k, y, z + .45 * k), .27 * k, .27 * k, 'dark', 16)
        s.box((5.2 * k, .26 * k, .30 * k), (0, y, z + 3.25 * k), 'red'); s.box((6.3 * k, .40 * k, .30 * k), (0, y, z + 4.25 * k), 'red', bevel=.03); s.box((6.8 * k, .50 * k, .20 * k), (0, y, z + 4.55 * k), 'dark', bevel=.04); s.box((.60 * k, .12 * k, .72 * k), (0, y - .1, z + 3.52 * k), 'cream')
    torii(9.0, 1.12); torii(27, 1.05)
    s.box((9, 6, 3.4), (0, 52, 1.44), 'woodd'); s.box((7.4, .2, 2.3), (0, 48.9, 1.44), 'cream'); s.box((2.4, .1, 2.2), (0, 48.75, 1.44), 'woodd')
    for r, z in ((0, 4.8), (1, 5.5), (2, 6.2)):
        s.box((12.4 - r * 2.8, 9.6 - r * 2.8, .72), (0, 52, z), 'navy', bevel=.22)
    for sd in (-1, 1):
        for y in (4.2, 13.4, 20.4):
            stone_lantern(s, sd * 2.75, y, 1.12)
    put(s, a, 'pine', -5.4, 6.4, 200, 1.05, .05, rng); put(s, a, 'pine', 6.2, 17.5, 30, 1.1, .05, rng); put(s, a, 'pine', -9.8, 19.5, 100, 1.2, .05, rng)
    put(s, a, 'maple', 5.5, 7.6, 40, 1.05, .05, rng); put(s, a, 'maple', -5.6, 14.6, 160, 1., .05, rng); put(s, a, 'maple', 7.6, 26.5, 20, 1.1, .05, rng)
    for k in range(17):
        x, y = 9.6 + (k % 4) * 2.1 + rng.uniform(-.5, .5), 3.5 + (k // 4) * 4.2 + rng.uniform(-.8, .8)
        put(s, a, 'bamboo', x, y, None, rng.uniform(.95, 1.25), .05, rng, far=k > 11)
    for k in range(12):
        put(s, a, 'bamboo', -12.5 - (k % 3) * 2.2, 4 + (k // 3) * 5 + rng.uniform(-.8, .8), None, rng.uniform(1., 1.3), .05, rng, far=k > 5)
    put(s, a, 'sakura_a', -8.5, 28.5, 50, 1., .05, rng); put(s, a, 'sakura_b', 12.5, 32, 70, 1.1, .05, rng)
    for k in range(60):
        sd = rng.choice([-1, 1]); put(s, a, 'grass', sd * rng.uniform(3.6, 7.5), rng.uniform(-2.5, 24), None, rng.uniform(.6, 1.1), .05, rng)
    for x, y, r in ((-4.3, 3.4, .55), (-4.9, 3.9, .34), (4.3, 11.0, .48), (4.9, 3.0, .62), (-4.5, 11.2, .5)):
        rock(s, x, y, r, rng, .05)
    for x, y in ((4.15, 5.0), (-4.2, 8.8), (4.3, 14.6), (-4.3, 17.6), (4.2, 1.6)):
        put(s, a, 'bush_round', x, y, None, rng.uniform(.8, 1.1), .05, rng)
    backdrop(s, a, rng, 78, trees=30, side=(18, 30, 26, 70))
    petals(s, rng, 700, lambda r: (r.uniform(-3, 3), r.uniform(-3, 26), .04), (.045, .07)); petals(s, rng, 70, lambda r: (r.uniform(-5, 5), r.uniform(-1, 20), r.uniform(.4, 5)), (.04, .06), False)
    s.bake(); s.shadow_map((0, 12, 3), 25)
    return s


def river(a):
    """河堤荷塘：垂柳拂水，浮着荷，对岸一排樱花，红桥横在中间。"""
    s, rng = begin(a, 31, (-.50, -.36, .79), yaw=305)
    s.plane(-120, 120, 1.2, 23, -.55, 'water'); s.plane(-120, 120, -20, 1.2, 0, 'lawn'); s.plane(-120, 120, 23, 120, .1, 'lawn')
    for x in np.arange(-24, 24, .9):          # 石岸
        rock(s, x + rng.uniform(-.2, .2), 1.25 + rng.uniform(-.15, .2), rng.uniform(.34, .60), rng, -.45, 'stone2' if rng.random() < .7 else 'stone')
        rock(s, x * 1.3, 23 + rng.uniform(-.2, .2), rng.uniform(.5, .8), rng, -.45)
    s.plane(-120, 120, -3.8, -1.7, .015, 'sand')
    put(s, a, 'willow', -4.3, .2, 60, 1., 0, rng); put(s, a, 'willow', 13.5, 24.5, 200, 1.05, .1, rng); put(s, a, 'willow', -19, 24.6, 100, 1., .1, rng)
    for x, y, k, w in ((-1.6, 4.3, 1.1, 30), (1.3, 5.6, 1.15, 200), (3.9, 4.0, 1.05, 120), (-3.6, 6.4, 1., 80), (6.6, 6.6, 1.15, 300), (.2, 8.6, 1.1, 10), (4.4, 9.4, 1., 160), (9.6, 4.8, 1.05, 60), (-6.4, 9.4, 1.1, 220), (8.6, 10.6, 1., 0)):
        put(s, a, 'lotus', x, y, w, k, -.54, rng)
    for k in range(11):
        put(s, a, ('sakura_a', 'sakura_c', 'sakura_b')[k % 3], -31 + k * 6.3 + rng.uniform(-.6, .6), 26.5 + rng.uniform(-.6, .8), None, rng.uniform(.98, 1.12), .1, rng)
    X = np.linspace(-7, 7, 15)          # 拱桥
    Z = lambda x: 1.75 * (1 - (x / 7) ** 2) + .1
    for x0, x1 in zip(X[:-1], X[1:]):
        A, B = (4.5 + x0, Z(x0)), (4.5 + x1, Z(x1))
        s.quad([(A[0], 15.8, A[1]), (B[0], 15.8, B[1]), (B[0], 18.2, B[1]), (A[0], 18.2, A[1])], 'wood')
        s.quad([(A[0], 15.8, A[1] - .34), (B[0], 15.8, B[1] - .34), (B[0], 15.8, B[1]), (A[0], 15.8, A[1])], 'red')
        for y in (15.8, 18.2):
            s.cyl((A[0], y, A[1] + .92), (B[0], y, B[1] + .92), .065, .065, 'red', 8, False); s.cyl((A[0], y, A[1] + .5), (B[0], y, B[1] + .5), .045, .045, 'red', 6, False)
            s.box((.14, .14, 1.12), (A[0], y, A[1] - .1), 'red')
    for cx, i, k in ((-4.9, 'maple', .82), (13.9, 'pine', .92)):
        for q in range(26):
            t = q / 26 * 6.283
            rock(s, cx + 2.5 * np.cos(t) + rng.uniform(-.1, .1), 17 + 2.3 * np.sin(t), rng.uniform(.42, .66), rng, -.42)
        s.ball((cx, 17, -.62), (2.7, 2.5, .78), 'lawn', 26, 11)
        put(s, a, i, cx + (-.5 if cx < 0 else .6), 17.5, None, k, .06, rng)
        for q in range(9):
            put(s, a, 'grass', cx + rng.uniform(-1.7, 1.7), 17 + rng.uniform(-1.6, 1.6), None, 1., .02, rng)
        put(s, a, 'bush_round', cx + (.9 if cx < 0 else -.9), 15.4, None, .9, -.02, rng)
    for x in (-3.2, 3.2):
        s.cyl((4.5 + x, 17, -.6), (4.5 + x, 17, Z(x) - .1), .16, .16, 'red', 10)
    for k in range(90):
        x = rng.uniform(-13, 13); y = rng.uniform(-1.4, .75) if k % 3 else rng.uniform(-6, -4.1)
        put(s, a, 'grass', x, y, None, rng.uniform(.7, 1.35), 0, rng)
    for x, y, i in ((-2.6, -.3, 'flowers_b'), (-1.7, -.55, 'flowers_b'), (2.1, -.2, 'flowers_a'), (4.9, -.35, 'flowers_b'), (7.3, -.2, 'flowers_a'), (-8.2, -.4, 'flowers_a'), (5.8, -.6, 'flowers_a'), (3.1, -.45, 'flowers_b')):
        put(s, a, i, x, y, None, 1., 0, rng)
    put(s, a, 'bush_round', 8.8, -.3, None, 1.1, 0, rng); put(s, a, 'bush_round', -9.6, -.3, None, 1.1, 0, rng)
    petals(s, rng, 1500, lambda r: (r.uniform(-16, 18), 2 + 20 * r.random() ** 1.3, -.535), (.06, .10)); petals(s, rng, 120, lambda r: (r.uniform(-7, 9), r.uniform(-1, 18), r.uniform(-.2, 4.5)), (.045, .07), False)
    backdrop(s, a, rng, 52, trees=34)
    s.bake(); s.shadow_map((2, 11, 1), 26)
    return s


def street(a):
    """银杏街：人行道一排银杏和榉树，店门口摆着盆栽。"""
    s, rng = begin(a, 41, (.34, -.66, .67), yaw=20)
    s.plane(-3.4, 6.5, -20, 90, .12, 'pave'); s.plane(6.5, 30, -20, 90, 0, 'asph'); s.box((.24, 110, .15), (6.5, 35, 0), 'stone')
    for y in np.arange(-10, 80, 4.):
        s.box((.16, 2., .012), (12.4, y, 0), 'line')
    cols = (('cream', 'pink', 'navy'), ('white', 'mint', 'brick'), ('sky', 'sky', 'navy'), ('cream', 'brick', 'brick'), ('white', 'pink', 'navy'), ('cream', 'mint', 'navy'), ('sky', 'brick', 'navy'), ('white', 'sky', 'brick'))
    for k, (w, aw, rf) in enumerate(cols):
        y0 = -4 + k * 9.
        facade(s, (-3.4, y0 + 4.5, .12), 8.7, 2 + (k * 7 % 3 == 0), 3, 90, w, rf, seed=k + 20, door=(1,), fh=3.5)
        L = Local(s, (-3.4, y0 + 4.5, .12), 90)
        for j in range(8):        # 条纹雨篷
            x0, x1 = -3.8 + j * .95, -3.8 + (j + 1) * .95
            L.quad([(x0, -1.45, 2.55), (x1, -1.45, 2.55), (x1, -.1, 3.15), (x0, -.1, 3.15)], aw if j % 2 else 'white'); L.quad([(x0, -1.45, 2.20), (x1, -1.45, 2.20), (x1, -1.45, 2.55), (x0, -1.45, 2.55)], aw if j % 2 else 'white')
        L.box((3.2, .12, .62), (0, -.10, 3.35), 'white', .02); L.box((2.6, .06, .30), (0, -.18, 3.50), aw)
        for i, x, d, q in (('potted_b', -3.6, .55, 1.), ('potted_a', 1.75, .5, .95), ('potted_c', 3.5, .5, 1.05), ('potted_c', -2.3, .45, .9))[k % 2:]:
            put(s, a, i, *L.at(x, -d)[:2], None, q, .12, rng)
    for k in range(13):
        y = 1.6 + k * 6.
        s.box((1.5, 1.5, .10), (5.1, y, .12), 'stone', bevel=.02); s.plane(4.42, 5.78, y - .68, y + .68, .225, 'lawn')
        put(s, a, ('ginkgo', 'ginkgo', 'tree_green_b')[k % 3], 5.1, y, None, rng.uniform(.98, 1.08), .2, rng, far=k > 8)
        for q in range(5):
            put(s, a, 'grass', 5.1 + rng.uniform(-.45, .45), y + rng.uniform(-.45, .45), None, .55, .22, rng)
        if k % 2 == 0:
            s.add(asset('hedge', a), (5.35, y + 3., .12), 90); 
        else:
            bench(s, 5.2, y + 3., 90, .12)
        put(s, a, 'flowers_b' if k % 2 else 'flowers_a', 5.1, y - .1, None, .8, .22, rng)
    for k in range(12):
        put(s, a, ('sakura_b', 'tree_green_a', 'ginkgo')[k % 3], 20.5, -2 + k * 7., None, 1.05, 0, rng, far=k > 3)
    for k in range(6):
        facade(s, (24, 4 + k * 13., 0), 12, 3 + k % 2, 4, -90, ('white', 'cream', 'sky')[k % 3], ('navy', 'brick')[k % 2], seed=k + 50)
    facade(s, (6, 92, 0), 40, 5, 10, 0, 'white', 'navy', seed=70)
    s.bake(); s.shadow_map((3, 14, 3), 25)
    return s


def pergola(a):
    """紫藤架：花穗从格子梁上垂成一条廊，尽头是爬满藤的墙。"""
    s, rng = begin(a, 51, (.52, -.30, .80), yaw=100)
    s.plane(-60, 60, -20, 80, 0, 'lawn'); s.plane(-1.75, 1.75, -20, 24, .03, 'flag')
    H = 2.75
    for y in np.arange(-3, 21.1, 3.):
        for sd in (-1, 1):
            s.box((.20, .20, H), (sd * 2.05, y, .03), 'woodd', bevel=.02); s.box((.36, .36, .22), (sd * 2.05, y, 0), 'stone2', bevel=.03)
        s.box((5.0, .14, .18), (0, y, H + .18), 'woodd')
    for sd in (-1, 1):
        s.box((.16, 25.4, .20), (sd * 2.05, 9, H), 'woodd')
    for x in np.arange(-2.2, 2.3, .73):
        s.box((.08, 25.4, .09), (x, 9, H + .36), 'woodd')
    for y in np.arange(-2.4, 21, 1.08):
        for x in (-1.72, -.62, .62, 1.72):
            e = abs(x) > 1
            s.add(asset('wisteria', a), (x + rng.uniform(-.12, .12), y + rng.uniform(-.2, .2), H + .16), rng.uniform(0, 360), rng.uniform(.92, 1.12) if e else rng.uniform(.58, .80))
    for y in np.arange(-3, 21, 1.5):
        for sd in (-1, 1):
            put(s, a, 'grass', sd * rng.uniform(1.95, 2.5), y + rng.uniform(-.4, .4), None, rng.uniform(.7, 1.1), 0, rng); put(s, a, ('flowers_b', 'flowers_a')[int(y * 2) % 2], sd * 2.75, y + .7, None, 1., 0, rng)
    for y in (4.5, 10.5, 16.5):
        bench(s, 1.45, y, 90, .03); bench(s, -1.45, y, 90, .03)
    s.box((14, .3, 3.1), (0, 25.4, 0), 'cream'); s.box((14.2, .44, .12), (0, 25.4, 3.1), 'navy')
    for x in (-3.9, -1.9, 0., 2.0, 3.9):
        s.add(asset('ivy', a), (x, 25.24, 0), 0, 1.12)
    for x in (-1.0, 1.0):
        put(s, a, 'potted_b', x, 23.6, None, 1.1, 0, rng)
    put(s, a, 'potted_a', 0, 23.9, None, 1.2, 0, rng)
    for k in range(9):
        for sd in (-1, 1):
            put(s, a, 'bush_round', sd * (4.4 + rng.uniform(-.2, .5)), -1 + k * 2.9, None, rng.uniform(.95, 1.3), 0, rng)
            put(s, a, ('tree_green_a', 'sakura_a', 'tree_green_b', 'sakura_c')[(k + (sd > 0)) % 4], sd * (9.4 + rng.uniform(-1, 1)), 1 + k * 5.6, None, 1., 0, rng, far=k > 4)
    backdrop(s, a, rng, 60, trees=22)
    s.bake(); s.shadow_map((0, 11, 1), 22)
    return s


# 名字: (场景, 参数, 机位, 看向, 镜头)。前八张是人眼高度的白天，之后两张夜景、一张俯视、一张白模
SHOTS = {
    '01_avenue': (avenue, {}, (-.55, -3.6, 1.6), (.10, 12, 3.05), 25), '02_avenue_walk': (avenue, {}, (1.5, 6.4, 1.6), (-1.6, 16, 3.6), 24),
    '03_yard': (yard, {}, (-3.4, -1.2, 1.6), (.2, 14, 5.1), 23), '04_home': (home, {}, (2.6, -3.9, 1.6), (-4.6, 5.2, 2.0), 23),
    '05_shrine': (shrine, {}, (-.7, -3.2, 1.6), (.3, 12, 3.2), 25), '06_river': (river, {}, (.6, -3.6, 1.6), (.9, 12, 1.75), 24),
    '07_street': (street, {}, (1.4, -3.4, 1.62), (2.2, 14, 2.9), 25), '08_pergola': (pergola, {}, (-.35, -4.4, 1.6), (.15, 12, 1.75), 26),
    '09_avenue_night': (avenue, dict(night=True), (-.55, -3.6, 1.6), (.10, 12, 3.05), 25), '10_yard_night': (yard, dict(night=True), (-3.4, -1.2, 1.6), (.2, 14, 5.1), 23),
    '11_avenue_top': (avenue, {}, (-12, -9, 19), (1.5, 14, 0), 30), '12_avenue_clay': (avenue, {}, (-.55, -3.6, 1.6), (.10, 12, 3.05), 25),
    '13_avenue_up': (avenue, {}, (-.4, 4.6, 1.6), (.3, 10.2, 6.4), 20),
}


def far(a):
    """上排近景模型、下排 _far 简模，同样站在 40 米外看。"""
    ids = [i for i in asset_ids() if i not in SMALL]
    s = scene(a, (.55, -.16, .80)); ground_mats(s); s.plane(-300, 300, -200, 300, 0, 'lawn')
    x, X = 0., []
    for i in ids:
        w = 14 if i == 'sakura_big' else 8.5
        s.add(asset(i, a), (x + w / 2, 0, 0)); s.add(asset(i, a, True), (x + w / 2, -90, 0)); x += w
    s.bake()
    im = Image.new('RGB', (1800, 940), '#FFFFFF')
    for h in range(2):
        c = x * (.25 + .5 * h)
        for r, y in enumerate((0, -90)):
            s.shadow_map((c, y, 3), 34)
            im.paste(s.shot(None, (c, y - 40, 1.6), (c, y, 4.6), 18 / (x / 4 / 40) * .99, 1800, 232, 3), (0, (h * 2 + r) * 236))
    im.save(Path(a.out) / '14_near_far.jpg', quality=90)
    print('SHOT near_far', flush=True)


def scenes(a):
    cur, s = None, None
    for n in a.shots.split(','):
        fn, kw, pos, tgt, lens = SHOTS[n]
        t0 = time.time()
        if cur != (fn, str(kw)):
            s = fn(a, **kw); cur = (fn, str(kw))
        t1 = time.time()
        s.shot(Path(a.out) / f'{n}.jpg', pos, tgt, lens, a.w, a.h, a.ss, clay='clay' in n)
        print('SHOT', n, 'build', round(t1 - t0, 1), 'render', round(time.time() - t1, 1), 'tris', sum(b[2] for b in s.batch.values()), flush=True)


def args(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('mode'); p.add_argument('--tex'); p.add_argument('--out'); p.add_argument('--ids'); p.add_argument('--shots'); p.add_argument('--fbx')
    p.add_argument('--w', type=int, default=1280); p.add_argument('--h', type=int, default=720); p.add_argument('--ss', type=int, default=3); p.add_argument('--far', action='store_true'); p.add_argument('--sun')
    return p.parse_args(argv)


if __name__ == '__main__':
    a = args()
    dict(sheet=sheet, scenes=scenes, far=far)[a.mode](a)
