"""预览图：目录图（重新导入的 FBX + 图集 + 规格里的两段式材质）、白模、图标总表、摆满食物的木桌合影。"""
import json
import math
import multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import sg_mesh as M
import sg_paint as P
import sg_render as R
import sg_base as B
import sg_all  # noqa: F401
from sg_street import *

CATS = [('回复', '#F29DBA'), ('投掷', '#F2A24E'), ('潜空间', '#8E7BE8'), ('礼物', '#5FB0F2'), ('小吃', '#3FBF7F')]
CTX = {}


def u8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- 目录图

class Raw:
    """把导入回来的网格数据塞进渲染器：法线、UV、顶点色都用 FBX 里的，不走源代码。"""

    def __init__(s, d, mat, tex, sel, fx):
        s.d, s.sel, s.mat, s.tex, s.fx, s.v, s.f = d, sel, mat, tex, fx, d['v'], d['f'][sel]
        s.uv, s.tris = d['uv'][sel], int(sel.sum())

    def normals(s):
        return s.d['n'][s.sel]


def imported(id):
    z, mats = CTX['npz'], CTX['mats']
    out = []
    for n in sorted({k.split('|')[0] for k in z}):
        if n not in (id + '_mesh', id + '_steam') and not n.startswith(f'A_{id}_'):
            continue
        d = {k: z[f'{n}|{k}'] for k in ('v', 'f', 'n', 'uv', 'ao', 'mi', 'sl')}
        for i, m in enumerate(d['sl']):
            out.append((Raw(d, str(m), mats[str(m)]['tex'], d['mi'] == i, {}), d['ao'][d['mi'] == i]))
    return out


def rmats(mats, clay=False):
    out = {}
    for n, e in mats.items():
        c, s = ('#FFFFFF', '#B9B3DC') if clay else (e['color'], e['shade'])
        out[n] = dict(kind=e['kind'], rgb=P.hexc(c), srgb=P.hexc(s), alpha=e.get('alpha', 1.0), em=0 if clay else (1.0 if e['kind'] == 'lamp' else 0.5 if e['night'] else 0.0))
    return out


def cell(args):
    id, size, clay = args
    parts = imported(id)
    geo = R.Geo(rmats(CTX['mats'], clay))
    it = B.ITEMS[id]
    m = np.eye(3)
    for ax, deg in it['tilt'] or []:
        m = M.rotm(ax, deg) @ m
    geo.add([p for p, _ in parts], [a for _, a in parts], m)
    geo.done()
    ims = {k: np.ones((4, 4, 3), np.float32) for k in CTX['tex']} if clay else CTX['tex']
    v = R.fit_view(geo.V.reshape(-1, 3), np.zeros(len(geo.V) * 3, bool), size, R.camera(it['yaw'], it['pitch'], it['roll']), fill=0.80, most=0.86, ss=3)
    return id, u8(R.render(geo, v, ims, 'flat', ss=3, shadow_res=1024, lines=False, glow=False))


def plan(cols):
    """分类排版：返回 (行号, 列号, id)、每类的标题位置和总行数。上一类剩下的格子正好装得下就接在同一行。"""
    out, heads, r, c = [], [], 0, 0
    for cat, col in CATS:
        ids = [i for i, it in B.ITEMS.items() if it['cat'] == cat]
        if c and len(ids) > cols - c:
            r, c = r + 1, 0
        heads.append((r, c, cat, col, len(ids)))
        out += [(r + (c + k) // cols, (c + k) % cols, i) for k, i in enumerate(ids)]
        r, c = r + (c + len(ids)) // cols, (c + len(ids)) % cols
        if len(ids) > cols and c:
            r, c = r + 1, 0
    return out, heads, r + (c > 0)


def sheet(pics, size, title, note, foot, extra=None):
    cols = 8
    cells, heads, rows = plan(cols)
    pad, lab, head, top = 14, 44 + 17 * (len(foot(cells[0][2])) - 1), 46, 104
    W = pad + cols * (size + pad)
    ys, y = {}, top
    hs = {h[0] for h in heads}
    for r in range(rows):
        if r in hs:
            y += head
        ys[r] = y
        y += size + lab + pad
    im = Image.new('RGB', (W, y + 10), '#FFF9F1')
    d = ImageDraw.Draw(im)
    d.text((pad + 6, 22), title, '#4A3A52', P.font('black', 44))
    d.text((W - pad - 6, 62), note, '#8B7A94', P.font('med', 22), anchor='rm')
    for r, k, c, col, n in heads:
        x, yy = pad + k * (size + pad), ys[r] - head + 6
        d.rounded_rectangle((x, yy, x + 9, yy + 30), 4, col)
        d.text((x + 20, yy + 15), f'{c}  {n} 件', '#4A3A52', P.font('black', 25), anchor='lm')
    for r, c, id in cells:
        x, yy = pad + c * (size + pad), ys[r]
        col = P.hexc(dict(CATS)[B.ITEMS[id]['cat']])
        bgc = tuple(u8(1 - (1 - col) * 0.20))
        d.rounded_rectangle((x, yy, x + size, yy + size), 18, tuple(int(q) for q in bgc))
        a = Image.fromarray(pics[id], 'RGBA')
        if a.width != size:
            a = a.resize((size, size), Image.LANCZOS)
        im.paste(a, (x, yy), a)
        if extra:
            extra(im, d, x, yy, size, id)
        d.text((x + size / 2, yy + size + 14), B.ITEMS[id]['name'], '#4A3A52', P.font('black', 19), anchor='mm')
        for k, t in enumerate(foot(id)):
            d.text((x + size / 2, yy + size + 33 + k * 17), t, '#8B7A94', P.font('med', 14), anchor='mm')
    return im


# ---------------------------------------------------------------- 木桌合影

@tile('plank', 1024, 128, k=2)
def _(c):
    c.grad([(0, '#E9BE86'), (0.5, '#DDAE74'), (1, '#CE9A5F')])
    n = c.noise(3, 26, 2)
    X, Y = c.xy()
    v = Y + 16 * n
    for i in range(12):
        y0 = 4 + i * 11.5
        c.tone(np.exp(-((v - y0 - 8 * np.sin(X / 150 + i)) / 1.5) ** 2), '#B98349', 0.55)
    for i in range(7):
        c.line([(i * 160 - 30, 20 + i * 13 % 90), (i * 160 + 60, 24 + i * 13 % 90), (i * 160 + 150, 19 + i * 13 % 90)], '#F6D7A6', 2.4, 0.7, taper=(0.4, 0.4))
    for x, y in ((230, 84), (742, 38)):
        for r, col in ((15, '#C28E55'), (10, '#A9743F'), (5, '#8A5A30')):
            c.oval(x, y, r * 1.7, r, col, 0.8)
    c.rect(0, 0, 1024, 3, '#F9E0B4', 0, 0.9)
    c.rect(0, 124, 1024, 128, '#A97745', 0, 0.9)


@tile('plank_end', 512, 64)
def _(c):
    c.grad([(0, '#DDAE74'), (1, '#B98349')])
    for i in range(6):
        c.line([(0, 8 + i * 10), (180, 11 + i * 10), (360, 7 + i * 10), (512, 10 + i * 10)], '#A97745', 1.6, 0.6)


@tile('runner', 512, 256)
def _(c):
    c.fill('#FFFDF6')
    c.rect(0, 12, 512, 26, '#9CC8EE')
    c.rect(0, 32, 512, 36, '#9CC8EE')
    c.rect(0, 230, 512, 244, '#9CC8EE')
    c.rect(0, 220, 512, 224, '#9CC8EE')
    for i in range(16):
        for j in range(5):
            tail2d(c, 16 + i * 32 + (j % 2) * 16, 58 + j * 35, 7, '#C9E2F7')


flat('petal', '#FFE3EC', '#F6B5CB')

ROWS = [
    (41, [('energy_drink', 4), ('sweet_potato', 8), ('oden', 0), ('ice_soda', 4), ('sugar_whale', 4), ('milk_tea', 6), ('crepe', -4), ('parfait', 0), ('bento_deluxe', -8)]),
    (15.5, [('curry_rice', 8), ('candy_apple', 4), ('ramen_bowl', 0), ('set_meal', 0), ('canned_coffee', 4), ('takoyaki', 24)]),
    (-10, [('bread_croissant', 18), ('latte', 14), ('omurice', 6), ('white_rice', 10), ('cake_slice', -8), ('tofu_pudding', 10), ('bread_melon', -12)]),
    (-32.5, [('onigiri', 14), ('yakitori', 6), ('bread_curry', 12), ('taiyaki', 4), ('popsicle', 32), ('bento', -8), ('espresso', 12)]),
]


def table_scene(q=1.6):
    parts = []
    span = 154.0
    placed = {}
    for y0, row in ROWS:
        items = []
        for id, yaw in row:
            ps = [p for p in B.build(id, q) if not p.dress]
            for p in ps:
                p.rot('z', yaw)
            xy = np.vstack([p.v[:, :2] for p in ps if p.mat != 'Steam'])
            items.append((id, ps, xy.min(0), xy.max(0)))
        w = sum(b[0] - a[0] for _, _, a, b in items)
        wide = span - 8 + (y0 - 5) * 0.22          # 远处一排看得更宽，摆开一点
        gap = (wide - w) / (len(items) - 1)
        x = -wide / 2
        for n, (id, ps, a, b) in enumerate(items):
            dy = 1.6 if n % 2 else -1.2
            c = (a + b) / 2
            t = (x - a[0], y0 + dy - c[1])
            for p in ps:
                p.move(t[0], t[1], 0)
            placed[id] = (x, b[0] - a[0], y0 + dy, b[1] - a[1])
            x += b[0] - a[0] + gap
            parts.append((id, ps))
    return parts, placed, span


def backdrop(w, h):
    """桌子后面虚掉的背景：亮堂的老街，摊位的条纹篷、樱花、一串灯笼、浮着的光斑。"""
    t = np.linspace(0, 1, h)[:, None, None]
    sky = P.hexc('#AFD6F6') * (1 - t) + P.hexc('#FFEFE0') * t
    im = Image.fromarray(u8(np.broadcast_to(sky, (h, w, 3))))
    g = np.random.default_rng(11)
    u = h / 100

    def layer(draw, blur):
        l = Image.new('RGBA', (w, h), (255, 236, 224, 0))
        draw(ImageDraw.Draw(l))
        l = l.filter(ImageFilter.GaussianBlur(blur * u))
        im.paste(l, (0, 0), l)

    def houses(d):
        for i in range(13):
            x, hh = (i - 0.2) * w / 12, g.uniform(52, 82) * u
            d.rectangle((x - w * 0.046, h - hh, x + w * 0.040, h), ['#D9CDEB', '#F6DCCB', '#C9D9F2', '#F2CBD8'][i % 4])
            d.polygon([(x - w * 0.052, h - hh), (x + w * 0.046, h - hh), (x + w * 0.034, h - hh - 9 * u), (x - w * 0.040, h - hh - 9 * u)], ['#9A8CC0', '#C58F86', '#8AA3CE', '#C28AA2'][i % 4])
            for k in range(3):
                for j in range(2):
                    q = x - w * 0.034 + k * w * 0.024, h - hh + (8 + j * 18) * u
                    d.rectangle((q[0], q[1], q[0] + w * 0.015, q[1] + 11 * u), '#FFF3C8')

    def stalls(d):
        for i, x in enumerate(np.linspace(0.10, 0.90, 5)):
            a, b, y, col = (x - 0.075) * w, (x + 0.075) * w, h - 40 * u, ['#F2574F', '#3FBF7F', '#F2A24E', '#5FB0F2', '#F2799E'][i]
            d.rectangle((a + 0.006 * w, y, b - 0.006 * w, h), '#FFE3B8')
            n = 8
            for k in range(n):
                p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
                c = col if k % 2 == 0 else '#FFFDF6'
                d.polygon([(p + (x * w - p) * 0.12, y - 13 * u), (q + (x * w - q) * 0.12, y - 13 * u), (q, y + 6 * u), (p, y + 6 * u)], c)
                d.ellipse((p, y + 1 * u, q, y + 11 * u), c)

    def trees(d):
        for i in range(260):
            x, y, r = g.choice([g.uniform(-0.05, 0.24), g.uniform(0.76, 1.05)]) * w, g.uniform(-0.12, 0.46) * h, g.uniform(3, 10) * u
            d.ellipse((x - r, y - r * 0.8, x + r, y + r * 0.8), ['#F9C6D8', '#FFDDE8', '#F2A9C3', '#FFEAF1'][i % 4])

    def lamps(d):
        xs = np.linspace(-0.02, 1.02, 80)
        sag = lambda x: (17 - 30 * (x - 0.5) ** 2) * u
        d.line([(x * w, sag(x)) for x in xs], '#8A6A78', max(3, int(0.7 * u)))
        for i, x in enumerate(np.linspace(0.04, 0.96, 10)):
            r, cx = 10.5 * u, x * w
            y = sag(x) + 14 * u
            a, b = [('#F2574F', '#FF9A7E'), ('#FFB23E', '#FFDF8E'), ('#F2799E', '#FFC0D2')][i % 3]
            d.ellipse((cx - r, y - r * 1.12, cx + r, y + r * 1.12), a)
            d.ellipse((cx - r * 0.66, y - r * 0.92, cx + r * 0.66, y + r * 0.92), b)
            d.ellipse((cx - r * 0.34, y - r * 0.60, cx + r * 0.34, y + r * 0.60), '#FFF6D2')
            for k in (-1, 1):
                d.rounded_rectangle((cx - r * 0.42, y + k * r * 1.13 - 1.3 * u, cx + r * 0.42, y + k * r * 1.13 + 1.3 * u), 3, '#5A4152')

    def dots(d):
        for i in range(60):
            x, y, r = g.uniform(0, 1) * w, g.uniform(0.1, 0.95) * h, g.uniform(1.2, 5) * u
            d.ellipse((x - r, y - r, x + r, y + r), (255, 248, 222, int(g.uniform(40, 110))))
    layer(houses, 2.4)
    layer(stalls, 1.7)
    layer(trees, 1.5)
    layer(lamps, 0.75)
    layer(dots, 0.35)
    return np.asarray(im, np.float32) / 255


def table(path, W=2400, H=1350, ss=2, q=1.6):
    parts, placed, span = table_scene(q)
    x0, x1, y0, y1 = -span / 2 - 12, span / 2 + 12, -47.5, 61.0
    top = []
    n = 5
    for i in range(n):
        w = (y1 - y0) / n
        b = rbox(x1 - x0, w - 0.35, 5.0, 0.35, 'plank_end', 'Wood', 1, 40, gloss=0.25, grp='pl%d' % i)
        top.append(b.move(0, y0 + w * (i + 0.5), -2.5))
        # 板面单独一片，带木纹
        u = np.linspace(0, 1, 13)
        P0 = np.stack([np.stack([x0 + 0.4 + (x1 - x0 - 0.8) * u, np.full_like(u, y0 + w * i + 0.5 + (w - 1.0) * v), np.full_like(u, 0.004)], 1) for v in (0, 1)])
        UV = np.stack([np.stack([np.clip((u * 0.98 + 0.01), 0, 1) if i % 2 else 1 - np.clip(u * 0.98 + 0.01, 0, 1), np.full_like(u, 0.02 + 0.96 * v)], 1) for v in (0, 1)])
        top.append(surf(P0, UV, 'plank', 'Wood', 40, gloss=0.18, gp=30, grp='pl%d' % i))
    # 铺在中间的长桌布，花纹一段一段接
    ry0, ry1 = 1.5, 29.5
    for k in range(6):
        uu = np.linspace(k / 6, (k + 1) / 6, 8)
        P1 = np.stack([np.stack([x0 - 0.2 + (x1 - x0 + 0.4) * uu, np.full_like(uu, ry0 + (ry1 - ry0) * v), np.full_like(uu, 0.12)], 1) for v in np.linspace(0, 1, 3)])
        U1 = np.stack([np.stack([np.linspace(0, 1, 8), np.full_like(uu, v)], 1) for v in np.linspace(0, 1, 3)])
        top.append(surf(P1, U1, 'runner', 'Ware', 40, gloss=0, grp='run', lw=0.8))
    g = rng(21)
    for i in range(26):
        x, y = g.uniform(x0 + 6, x1 - 6), g.uniform(y0 + 3, y1 - 4)
        if any(abs(x - a - w / 2) < w / 2 + 1.4 and abs(y - c) < d / 2 + 1.4 for a, w, c, d in placed.values()):
            continue
        s = g.uniform(0.8, 1.15)
        ol = catmull(np.array([(0, -1), (0.62, -0.3), (0.70, 0.45), (0.22, 0.98), (0, 0.72), (-0.22, 0.98), (-0.70, 0.45), (-0.62, -0.3)]) * s, True, 2)
        top.append(puff(ol, 0, lambda d, p: 0.08 + 0.10 * p[:, 0] ** 2, None, 'petal', 'Pale', 80, lw=0.7, gloss=0, noao=1).rot('z', g.uniform(0, 360)).move(x, y, 0.14))
    geo = R.Geo(B.MATS)
    names = set()
    for id, ps in parts:
        ao = M.bake_ao(ps, rays=28)
        on = ry0 - 2 < placed[id][2] < ry1 + 2
        geo.add(ps, ao, None, (0, 0, 0.12 if on else 0), scope=id)
        for p in ps:
            names |= {p.tex} if isinstance(p.tex, str) else {str(t) for t in np.unique(np.asarray(p.tex, str))}
    names |= {p.tex for p in top}
    geo.add(top, [np.ones((p.tris, 3)) for p in top], scope='table').done()
    ims = {n: P.paint(n, True) for n in names}
    cam = R.camera(0, 33)
    fov = 24
    c = np.array([0, -2.0, 4.0])
    S = W * ss / (span + 4.0)
    D = W / 2 / (W / (span + 4.0)) / math.tan(math.radians(fov / 2))
    v = R.View(W * ss, H * ss, cam, c, D, S)
    # 桌沿正好压在画面底边上一点点
    _, yy, _ = v.project(np.array([[[0, y0, -5.0]]]))
    v.off = (0, H * ss * 1.004 - float(yy[0, 0]))
    a = R.render(geo, v, ims, 'icon', wo=2.7, wi=1.45, ss=ss, shadow_res=5000, glow=False, size=26)
    al = np.clip(a[..., 3:], 0, 1)
    hb = int(np.nonzero((al[..., 0] > 0.9).mean(1) > 0.6)[0].min()) + 40
    sky = np.zeros((H, W, 3), np.float32)
    sky[:hb] = backdrop(W, hb)
    sky[hb:] = sky[hb - 1]
    im = sky * (1 - al) + a[..., :3] * al
    # 远处略微提亮发暖，近处压一点，拉开前后
    yy = np.linspace(0, 1, H)[:, None, None]
    im = im + (np.array([1.0, 0.96, 0.92]) - im) * (0.10 * np.clip(1 - yy / 0.45, 0, 1))
    Image.fromarray(u8(im), 'RGB').save(path, quality=90)


def job(a):
    kind = a[0]
    if kind == 'table':
        return table(a[1])
    return kind, cell(a[1])


def run(o):
    z = np.load(o.tmp / 'meshes.npz')
    CTX['npz'] = {k: z[k] for k in z.files}
    CTX['mats'] = json.loads((o.game / 'materials.json').read_text('utf-8'))
    CTX['tex'] = {p.name: np.asarray(Image.open(p).convert('RGB'), np.float32) / 255 for p in (o.game / 'tex').glob('*.png')}
    rep = json.loads((o.art / 'report.json').read_text('utf-8'))
    size = 300
    out = o.art / 'preview'
    jobs = [('table', str(out / 'table.jpg'))] + [('tex', (i, size, False)) for i in B.ITEMS] + [('clay', (i, size, True)) for i in B.ITEMS]
    pics = dict(tex={}, clay={})
    with mp.get_context('fork').Pool(4) as pool:
        for r in pool.imap_unordered(job, jobs):
            if r:
                pics[r[0]][r[1][0]] = r[1][1]
    it = rep['items']
    cm = lambda id: ' × '.join(f'{q * 100:.1f}'.rstrip('0').rstrip('.') for q in it[id]['size'])
    sheet(pics['tex'], size, '商品目录 shop_goods', '重新导入的 FBX、图集贴图、游戏里的两段式材质，角度和图标一致；尺寸是 宽 × 高 × 深（厘米）', lambda id: [id, f"{cm(id)} · {it[id]['tris']} 面"]).save(out / 'catalog.jpg', quality=90)
    sheet(pics['clay'], size, '白模 shop_goods', '同一批 FBX 去掉贴图，只留形体和顶点色里的遮蔽', lambda id: [id]).save(out / 'clay.jpg', quality=88)
    ic = {i: np.asarray(Image.open(o.game / 'icons' / f'{i}.png')) for i in B.ITEMS}

    def mini(im, d, x, y, s, id):
        # 右下角放一枚深底小图：背包里实际大小也要认得出
        k = 62
        d.rounded_rectangle((x + s - k - 6, y + s - k - 6, x + s - 6, y + s - 6), 12, '#3A4468')
        a = Image.fromarray(ic[id], 'RGBA').resize((k - 6, k - 6), Image.LANCZOS)
        im.paste(a, (x + s - k - 3, y + s - k - 3), a)
    sheet(ic, 340, '图标总表 shop_goods', '512×512 透明底；右下角是 56 像素的深底小图', lambda id: [id], extra=mini).save(out / 'icons.jpg', quality=91)
    print('预览 4 张')
