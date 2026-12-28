"""leaf.png：花瓣堆、藤花、常春藤、郁金香、麦子、铁艺等镂空图。每格单独超采样画，再把透明处填成最近的颜色，防止缩小时出黑边。"""
from paint import *

GREENS = ['#7DBE68', '#8FCB74', '#A6DA84', '#6BAE64']
DEEP = ['#4F9A62', '#5AA566', '#468C5C']


class Cell:
    def __init__(s, name, k=4):
        s.name, s.k = name, k
        s.w, s.h = LEAF[name][2:]
        s.im = Image.new('RGBA', (s.w * k, s.h * k), (0, 0, 0, 0))
        s.dr = ImageDraw.Draw(s.im)

    def P(s, pts):
        return [(x * s.k, y * s.k) for x, y in pts]

    def poly(s, pts, col):
        s.dr.polygon(s.P(pts), fill=tuple(int(v) for v in col[:3]) + (255,))

    def dot(s, x, y, r, col, ry=None):
        ry = r if ry is None else ry
        k = s.k
        s.dr.ellipse([(x - r) * k, (y - ry) * k, (x + r) * k, (y + ry) * k], fill=tuple(col[:3]) + (255,))

    def line(s, pts, col, w):
        s.dr.line(s.P(pts), fill=tuple(col[:3]) + (255,), width=max(1, int(w * s.k)), joint='curve')

    def leaf(s, x, y, L, W, rot, col, fold=.86, tip=.62):
        """一片叶：从 (x,y) 往 rot 方向长（0 朝上），左右两半一亮一暗"""
        c, si = math.cos(rot), math.sin(rot)
        f = lambda a, b: (x + b * c + a * si, y + b * si - a * c)
        prof = [(0, 0), (.16, .62), (.38, 1), (tip, .86), (.84, .42), (1, 0)]
        s.poly([f(a * L, b * W / 2) for a, b in prof], col)
        s.poly([f(a * L, -b * W / 2) for a, b in prof], [v * fold for v in col])

    def petal(s, x, y, r, rot, col, sq=1.0):
        draw_petal(s.dr, x * s.k, y * s.k, r * s.k, rot, tuple(col[:3]) + (255,), sq)

    def flower(s, x, y, r, rot, col, core='#D9718F'):
        draw_blossom(s.dr, x * s.k, y * s.k, r * s.k, rot, tuple(col[:3]) + (255,), core)

    def done(s):
        a = np.asarray(s.im, np.float32) / 255
        k = s.k
        h, w = s.h, s.w
        al = a[..., 3:]
        pm = (a[..., :3] * al).reshape(h, k, w, k, 3).mean((1, 3))
        am = al.reshape(h, k, w, k, 1).mean((1, 3))
        c = pm / np.maximum(am, 1e-4)
        bad = am[..., 0] < .02
        if bad.any() and not bad.all():
            ii = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
            c = c[ii[0], ii[1]]
        return np.concatenate([np.clip(c, 0, 1), am], -1)


def _drift(c, rnd, rng, mask, dense, ppm=256, loose=1.0):
    """花瓣堆：mask 里面铺满，边上散开"""
    k = c.k
    m = Image.fromarray((np.clip(ss(.50, .56, mask), 0, 1) * 255).astype(np.uint8)).resize((c.w * k, c.h * k), Image.BICUBIC)
    base = Image.new('RGBA', m.size, hx('#F1BACC') + (255,))
    c.im.paste(base, (0, 0), m.point(lambda v: 255 if v > 127 else 0))
    c.dr = ImageDraw.Draw(c.im)
    n = int(c.w * c.h / ppm ** 2 * dense)
    x, y = rng.uniform(5, c.w - 5, n), rng.uniform(5, c.h - 5, n)
    p = mask[y.astype(int), x.astype(int)]
    keep = (p > .47) | (rng.random(n) < np.clip((p - .12) * 1.1, 0, 1) ** 2.2 * loose)
    for i in np.nonzero(keep)[0]:
        inner = p[i] > .56
        col = hx(rnd.choice(PINKS if inner else PINKS[:5]))
        if rnd.random() < .035:
            c.flower(x[i], y[i], rnd.uniform(5.2, 6.8), rnd.uniform(0, 6.28), col)
        else:
            c.petal(x[i], y[i], rnd.uniform(3.6, 5.0), rnd.uniform(0, 6.28), col, rnd.uniform(.62, 1.05))


def leafpng():
    S = LEAF_SIZE
    out = np.zeros((S, S, 4), np.float32)
    out[..., :3] = hf('#E9B6C8')

    def put(c):
        x, y, w, h = LEAF[c.name]
        out[y:y + h, x:x + w] = c.done()

    # ---- 花瓣堆
    for n, name in enumerate(['drift_a', 'drift_b', 'scat', 'strip_a', 'strip_b', 'float']):
        rnd, rng = random.Random(1000 + n), np.random.default_rng(1000 + n)
        c = Cell(name)
        X, Y = np.meshgrid((np.arange(c.w) + .5) / c.w * 2 - 1, (np.arange(c.h) + .5) / c.h * 2 - 1)
        nz = noise(c.h, c.w, 46 if n < 3 else 34, 1100 + n) * .65 + noise(c.h, c.w, 15, 1200 + n) * .35
        if name.startswith('drift'):
            r = np.hypot(X, Y * (1.0 if n == 0 else 1.25))
            mask = np.clip(1.18 - r, 0, 1) * .80 + (nz - .5) * .66 * np.clip(1.3 - r, 0, 1) + .16 * (r < .95)
            _drift(c, rnd, rng, np.where(r < .97, mask, 0), 1300)
        elif name == 'scat':
            _drift(c, rnd, rng, np.where(np.hypot(X, Y) < .98, .20 + .30 * nz * np.clip(1.3 - np.hypot(X, Y), 0, 1), 0), 620, loose=6)
        elif name.startswith('strip'):                       # 沿路缘的长条：下边（靠路缘）齐，上边散
            v = (1 - Y) / 2
            e = np.clip((1 - np.abs(X)) * 6, 0, 1)
            mask = np.clip(1.12 - v * 1.45, 0, 1) * .92 + (nz - .5) * .62
            _drift(c, rnd, rng, np.where(e > 0, mask * (.35 + .65 * e), 0), 1200)
        else:                                                 # 水面上的花筏
            e = np.clip((1 - np.abs(X)) * 2.2, 0, 1)
            mask = (np.clip(1.15 - np.abs(Y + .25 * np.sin(X * 4)) * 1.25, 0, 1) * .85 + (nz - .5) * .7) * e
            _drift(c, rnd, rng, mask, 1200)
        put(c)

    # ---- 铁艺
    iron, iron_l = pc('#4B5A6B'), pc('#66788B')
    c = Cell('grate', 3)
    n, m = 512, 256
    c.dr.rounded_rectangle([0, 0, n * 3 - 1, n * 3 - 1], 26 * 3, fill=iron + (255,))
    hole = lambda pts: c.dr.polygon(c.P(pts), fill=(0, 0, 0, 0))
    for r0, r1, cnt in ((92, 116, 12), (126, 152, 18), (162, 188, 24), (198, 226, 30)):
        for i in range(cnt):
            a0, a1 = (i + .10) / cnt * math.tau, (i + .90) / cnt * math.tau
            hole([(m + r1 * math.cos(a), m + r1 * math.sin(a)) for a in np.linspace(a0, a1, 6)] + [(m + r0 * math.cos(a), m + r0 * math.sin(a)) for a in np.linspace(a1, a0, 6)])
    c.dr.ellipse([(m - 78) * 3, (m - 78) * 3, (m + 78) * 3, (m + 78) * 3], fill=(0, 0, 0, 0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = m + sx * 208, m + sy * 208
            for i in range(5):
                a = i * math.tau / 5
                x, y = cx - math.sin(a) * 15, cy + math.cos(a) * 15
                c.dr.ellipse([(x - 9) * 3, (y - 9) * 3, (x + 9) * 3, (y + 9) * 3], fill=(0, 0, 0, 0))
    for r in (84, 120, 157, 193, 230):
        c.dr.ellipse([(m - r) * 3, (m - r) * 3, (m + r) * 3, (m + r) * 3], outline=iron_l + (255,), width=4)
    c.dr.rounded_rectangle([5 * 3, 5 * 3, (n - 5) * 3, (n - 5) * 3], 22 * 3, outline=iron_l + (255,), width=7)
    put(c)

    c = Cell('fence', 3)                                      # 2 m × 1 m，左右可接
    for x in range(0, 513, 32):
        c.line([(x, 34 if (x // 32) % 2 else 14), (x, 256)], iron, 7)
        c.dot(x, 30 if (x // 32) % 2 else 10, 6.5, iron_l)
    for y in (62, 104, 236):
        c.line([(0, y), (512, y)], iron, 9)
        c.line([(0, y - 2.4), (512, y - 2.4)], iron_l, 2.2)
    for x in range(16, 512, 32):
        c.dr.ellipse([(x - 13) * 3, (83 - 14) * 3, (x + 13) * 3, (83 + 14) * 3], outline=iron + (255,), width=15)
    put(c)
    c = Cell('lattice', 3)
    for i in range(-5, 14):
        x = i * 51.2
        c.line([(x, 256), (x + 256, 0)], pc('#F3EEE6'), 9)
        c.line([(x, 0), (x + 256, 256)], pc('#E3DBD8'), 9)
    put(c)
    c = Cell('rail', 3)                                       # 阳台铁花栏板
    for y in (6, 122):
        c.line([(0, y), (512, y)], iron, 9)
    for x in range(0, 513, 64):
        c.line([(x, 0), (x, 128)], iron, 6)
    for x in range(32, 512, 64):
        for s in (-1, 1):
            p = [(x + s * (4 + 20 * math.sin(t * math.pi)) * (1 - .15 * t), 118 - t * 104) for t in np.linspace(0, 1, 22)]
            c.line(p, iron, 5)
        for j in range(5):
            a = j * math.tau / 5
            c.dot(x + 8 * math.sin(a), 64 - 8 * math.cos(a), 5.4, iron_l)
    put(c)

    # ---- 叶丛
    def bush(name, seed, cols, dark, n=230, R=1.0, flowers=None):
        rnd = random.Random(seed)
        c = Cell(name)
        w, h = c.w, c.h
        L = []
        for i in range(n):
            a, r = rnd.uniform(0, 6.283), math.sqrt(rnd.random()) * .40 * R
            x, y = w * (.5 + r * math.cos(a) * 1.08), h * (.5 + r * math.sin(a))
            L.append((r + rnd.uniform(-.1, .1), x, y, a))
        for r, x, y, a in sorted(L, reverse=True):
            up_ = (y / h - .5) * -2
            col = pc(rnd.choice(cols if rnd.random() < .62 + .4 * up_ else dark), 1 + .06 * up_)
            s = rnd.uniform(26, 38) * w / 256
            c.leaf(x, y, s, s * .52, a + math.pi / 2 + rnd.uniform(-.8, .8), col)
        if flowers:
            for i in range(flowers[0]):
                a, r = rnd.uniform(0, 6.283), math.sqrt(rnd.random()) * .36
                flowers[1](c, rnd, w * (.5 + r * math.cos(a)), h * (.5 + r * math.sin(a)))
        put(c)

    def f_rose(c, rnd, x, y):
        col = rnd.choice(['#F6B6C6', '#F9CBD6', '#EF9DB4', '#FCE2E8'])
        r = rnd.uniform(11, 16)
        for i in range(6):
            a = i * 1.047 + rnd.random()
            c.dot(x + r * .45 * math.cos(a), y + r * .45 * math.sin(a), r * .62, pc(col, .95 if i % 2 else 1))
        c.dot(x, y, r * .55, pc(col, .90))
        c.dot(x + 1, y - 1, r * .30, pc(col, .80))

    def f_hyd(c, rnd, x, y):
        col = rnd.choice([['#9DB9F0', '#B7CDF6', '#86A5E6'], ['#C6A8EA', '#D7C1F2', '#B391DE']])
        for i in range(30):
            a, r = rnd.uniform(0, 6.283), math.sqrt(rnd.random()) * 21
            q = pc(rnd.choice(col))
            for j in range(4):
                b = j * math.pi / 2 + a
                c.dot(x + r * math.cos(a) + 3 * math.cos(b), y + r * math.sin(a) + 3 * math.sin(b), 2.9, q)
    bush('bush_a', 1, GREENS, DEEP)
    bush('bush_b', 2, DEEP + GREENS[:1], ['#3E8156', '#468C5C'])
    bush('rose', 3, GREENS, DEEP, 210, flowers=(17, f_rose))
    bush('hydr', 4, GREENS, DEEP, 190, flowers=(8, f_hyd))

    # ---- 常春藤：从上沿垂下来
    for name, seed in (('ivy_a', 11), ('ivy_b', 12)):
        rnd = random.Random(seed)
        c = Cell(name)
        items = []
        for i in range(12):
            x, L = 14 + i * 20.6 + rnd.uniform(-5, 5), rnd.uniform(.45, .98) * 250
            y, ph = 0, rnd.uniform(0, 6)
            path = []
            while y < L:
                path.append((x + 7 * math.sin(y / 32 + ph), y))
                y += 7
            c.line(path, pc('#5C8F5A'), 2)
            for j, (px, py) in enumerate(path):
                if j % 2 == 0:
                    items.append((py, px, py, 1 - py / 260))
        rnd.shuffle(items)
        for _, x, y, t in items:
            s = rnd.uniform(17, 25) * (.68 + .4 * t)
            a = math.pi + rnd.uniform(-.9, .9)
            col = pc(rnd.choice(GREENS + DEEP[:2]))
            c.leaf(x + rnd.uniform(-7, 7), y, s, s * .92, a, col, .84, .5)
        put(c)
    rnd = random.Random(14)
    c = Cell('hang')                                          # 吊篮
    for i in range(150):
        a = rnd.uniform(-1.4, 1.4)
        t = rnd.random()
        x = 128 + math.sin(a) * 100 * (.35 + .65 * t)
        y = 36 + (1 - math.cos(a)) * 60 + t * t * 150 * (.5 + .5 * abs(math.sin(a * 2 + 1)))
        s = rnd.uniform(20, 30)
        c.leaf(x, y, s, s * .5, math.pi + a * .5 + rnd.uniform(-.7, .7), pc(rnd.choice(GREENS + DEEP)))
    for i in range(16):
        a = rnd.uniform(-1.2, 1.2)
        f_rose(c, rnd, 128 + math.sin(a) * 84, 44 + (1 - math.cos(a)) * 60 + rnd.uniform(-10, 50))
    put(c)

    # ---- 紫藤
    for name, seed, w0 in (('wist_a', 21, 46), ('wist_b', 22, 38)):
        rnd = random.Random(seed)
        c = Cell(name)
        c.line([(64, 0), (64, 236)], pc('#8FAE7A'), 2.5)
        items = []
        for i in range(150):
            t = (i + rnd.random()) / 150
            r = w0 * (1 - t) ** .62 * (.55 + .45 * math.sin(min(1, t * 5) * 1.57)) + 3
            items.append((t, 64 + rnd.uniform(-1, 1) * r, 6 + t * 240))
        rnd.shuffle(items)
        for t, x, y in items:
            q = mixc('#D9C6F5', '#9C7ADB', min(1, t * 1.05 + rnd.uniform(-.2, .15)) if t > .1 else .1)
            s = 9.5 * (1 - .45 * t)
            c.dot(x, y, s * .82, q, s * .66)
            c.dot(x - s * .2, y - s * .26, s * .46, pc('#F1E8FC' if t < .75 else '#C3A9EE'), s * .34)
        put(c)
    rnd = random.Random(23)
    c = Cell('wist_l')
    for i in range(46):                                        # 羽状复叶
        a, r = rnd.uniform(0, 6.283), math.sqrt(rnd.random()) * 72
        x, y, d = 128 + r * math.cos(a), 128 + r * math.sin(a), a + math.pi / 2 + rnd.uniform(-.6, .6)
        col = pc(rnd.choice(['#A9D97F', '#93CB72', '#BCE495', '#7FBE69']))
        for j in range(5):
            px, py = x + math.sin(d) * j * 11, y - math.cos(d) * j * 11
            for s in (-1, 1):
                c.leaf(px, py, 20 - j * 1.6, 8.5, d + s * .95, col)
        c.leaf(x + math.sin(d) * 50, y - math.cos(d) * 50, 18, 8, d, col)
    put(c)

    # ---- 郁金香 / 麦子 / 草
    for name, seed, cols in (('tu_pink', 31, ['#F29BB3', '#F7B9C9']), ('tu_yel', 32, ['#FAD257', '#FCE07E']), ('tu_wht', 33, ['#FFF9EE', '#FBEDE6']), ('tu_red', 34, ['#E9695F', '#F0857A'])):
        rnd = random.Random(seed)
        c = Cell(name)
        for i in range(13):
            c.leaf(10 + i * 19.6 + rnd.uniform(-6, 6), 256, rnd.uniform(105, 165), rnd.uniform(17, 24), rnd.uniform(-.38, .38), pc(rnd.choice(['#77B96C', '#8AC77A', '#66AB66'])))
        for i in range(8):
            x, h = 18 + i * 31 + rnd.uniform(-7, 7), rnd.uniform(165, 224)
            tx = x + rnd.uniform(-9, 9)
            c.line([(x, 256), (x + (tx - x) * .3, 256 - h * .5), (tx, 256 - h)], pc('#7DB56B'), 4.2)
            y, r = 256 - h, rnd.uniform(14, 17)
            a = pc(cols[i % 2])
            c.poly([(tx - r, y - r * .5), (tx - r * .95, y - r * 1.75), (tx - r * .3, y - r * 1.2), (tx, y + r * .75), (tx - r * .62, y + r * .55)], pc(cols[i % 2], .90))
            c.poly([(tx + r, y - r * .5), (tx + r * .95, y - r * 1.75), (tx + r * .3, y - r * 1.2), (tx, y + r * .75), (tx + r * .62, y + r * .55)], pc(cols[i % 2], .94))
            c.poly([(tx - r * .72, y - r * .2), (tx - r * .5, y - r * 1.2), (tx, y - r * 1.95), (tx + r * .5, y - r * 1.2), (tx + r * .72, y - r * .2), (tx + r * .4, y + r * .65), (tx - r * .4, y + r * .65)], a)
        put(c)
    rnd = random.Random(41)
    c = Cell('wheat')
    for i in range(34):
        x, h, a = rnd.uniform(6, 250), rnd.uniform(150, 226), rnd.uniform(-.14, .14)
        tx, ty = x + math.sin(a) * h, 256 - h
        c.line([(x, 256), (x + math.sin(a) * h * .4, 256 - h * .5), (tx, ty)], pc(rnd.choice(['#D8BE68', '#C9CB74', '#E4C871'])), 2.6)
        if i % 3 == 0:
            c.leaf(x, 230, rnd.uniform(70, 110), 8, rnd.uniform(-.7, .7), pc('#B9C870'))
        g = pc(rnd.choice(['#F0C865', '#F6D680', '#E6B955']))
        for j in range(7):
            for s in (-1, 1):
                c.leaf(tx + math.sin(a) * j * 6, ty - j * 6, 13, 6.4, a + s * .5, g)
        for s in (-.32, 0, .32):
            c.line([(tx + math.sin(a) * 40, ty - 38), (tx + math.sin(a + s) * 66, ty - 64)], pc('#F3D98C'), 1.3)
    put(c)
    for name, seed, cols, sc in (('grass_a', 51, GREENS, 1), ('grass_b', 52, ['#8FCB74', '#B4E08C', '#7DBE68'], .72), ('reed', 53, ['#7FBE74', '#97CC80', '#68AB6A'], 1.9)):
        rnd = random.Random(seed)
        c = Cell(name)
        n = 74 if name != 'reed' else 42
        for i in range(n):
            t = rnd.gauss(0, .30)
            x = c.w * (.5 + max(-.48, min(.48, t)))
            L = c.h * rnd.uniform(.5, .98) * (1 - .5 * abs(t)) * (sc if sc < 1 else 1)
            c.leaf(x, c.h, L, rnd.uniform(5, 9) * (1 if name != 'reed' else 1.2), t * 1.1 + rnd.uniform(-.22, .22), pc(rnd.choice(cols), rnd.uniform(.94, 1.04)), .9, .4)
        if name == 'reed':                                    # 鸢尾
            for i in range(6):
                x, y = 40 + i * 36 + rnd.uniform(-8, 8), rnd.uniform(26, 80)
                c.line([(128 + (x - 128) * .4, 256), (x, y)], pc('#6FAE68'), 3)
                for j in range(5):
                    c.petal(x + 11 * math.sin(j * 1.257), y - 11 * math.cos(j * 1.257), 12, j * 1.257 + math.pi, pc(rnd.choice(['#8F7BDC', '#A894EA', '#7D68CC'])))
                c.dot(x, y, 4, pc('#FBE16A'))
        put(c)
    for name, seed, col, core in (('daisy', 61, '#FFFDF6', '#F7CB52'), ('clover', 62, '#F3C3D6', '#E79CB9'), ('dandy', 63, '#FBD84E', '#F2B93C'), ('violet', 64, '#A98FE0', '#FBE58A')):
        rnd = random.Random(seed)
        c = Cell(name)
        for i in range(22):
            c.leaf(64 + rnd.gauss(0, 20), 128, rnd.uniform(30, 62), 8, rnd.uniform(-1, 1), pc(rnd.choice(GREENS + DEEP[:1])), .88)
        for i in range(6):
            x, y = 18 + i * 18.5 + rnd.uniform(-6, 6), rnd.uniform(20, 70)
            c.line([(64 + (x - 64) * .35, 128), (x, y)], pc('#7DB56B'), 2.4)
            for j in range(9):
                a = j * math.tau / 9
                c.dot(x + 7.4 * math.cos(a), y + 5.8 * math.sin(a), 4.1, pc(col, .95 if j > 5 else 1))
            c.dot(x, y, 4.4, pc(core))
        put(c)
    rnd = random.Random(71)
    c = Cell('fern')
    for i in range(9):
        a = -1.25 + i * .31
        for j in range(12):
            t = j / 12
            x, y = 128 + math.sin(a) * 118 * t, 128 - math.cos(a) * 100 * t + 34 * t * t
            for s in (-1, 1):
                c.leaf(x, y, 21 * (1 - .75 * t), 6.4, a + s * 1.1 + .3 * t * (1 if a > 0 else -1), pc(rnd.choice(GREENS)))
    put(c)
    c = Cell('lettuce')
    for i in range(5):
        x = 26 + i * 51
        for j in range(26):
            a = rnd.uniform(-1.5, 1.5)
            c.leaf(x + rnd.uniform(-8, 8), 126, rnd.uniform(38, 70), 28, a, pc(rnd.choice(['#A9DC7E', '#C3EA98', '#8FCB74']) if i % 2 else rnd.choice(['#8FCB74', '#79BC6E', '#B0DC7E'])), .9)
    put(c)

    # ---- 花坛条、花束
    def bed(name, seed, cols):
        rnd = random.Random(seed)
        c = Cell(name)
        for i in range(210):
            x = rnd.uniform(4, 508)
            c.leaf(x, 192 - rnd.uniform(0, 34), rnd.uniform(46, 96), rnd.uniform(11, 17), rnd.uniform(-.75, .75), pc(rnd.choice(GREENS + DEEP)))
        F = sorted([(rnd.uniform(24, 122), rnd.uniform(12, 500)) for _ in range(62)])
        for y, x in F:
            col = rnd.choice(cols)
            r = rnd.uniform(10, 15)
            kind = rnd.random()
            if kind < .6:
                for j in range(6):
                    a = j * math.tau / 6 + r
                    c.dot(x + r * .62 * math.cos(a), y + r * .55 * math.sin(a), r * .46, pc(col, .94 if j % 2 else 1))
                c.dot(x, y, r * .34, pc('#F9D766' if col != '#FBD84E' else '#E79A3F'))
            else:
                for j in range(5):
                    c.dot(x + rnd.uniform(-7, 7), y + rnd.uniform(-7, 7), r * .5, pc(col, rnd.uniform(.9, 1)))
        put(c)
    bed('fl_mix', 81, ['#F7B5C8', '#FFFDF6', '#FBD84E', '#B79CEB', '#F29582'])
    bed('fl_pink', 82, ['#F7B5C8', '#FADCE5', '#EF93AE', '#FFFDF6'])
    bed('fl_blue', 83, ['#9DB9F0', '#C6D8FA', '#B79CEB', '#FFFDF6'])
    bed('fl_warm', 84, ['#FBD84E', '#F9B463', '#F29582', '#FFF1C2'])
    for name, seed, cols in (('boq_a', 91, ['#F7B5C8', '#FADCE5', '#EF93AE']), ('boq_b', 92, ['#FBD84E', '#FFF1C2', '#F9B463']), ('boq_c', 93, ['#B79CEB', '#D7C6F7', '#9DB9F0']), ('boq_d', 94, ['#FFFDF6', '#F6EFE4', '#E9695F'])):
        rnd = random.Random(seed)
        c = Cell(name)
        for i in range(70):
            a = rnd.uniform(-.95, .95)
            c.leaf(128 + a * 26, 250, rnd.uniform(130, 215), 21, a, pc(rnd.choice(GREENS + DEEP)))
        F = []
        for i in range(34):
            a, r = rnd.uniform(-1.02, 1.02), rnd.uniform(118, 214)
            F.append((r, 128 + math.sin(a) * r * .60, 250 - math.cos(a) * r))
        for r, x, y in sorted(F, key=lambda t: t[2]):
            col, q = rnd.choice(cols), rnd.uniform(15, 21)
            for j in range(7):
                b = j * math.tau / 7 + r
                c.dot(x + q * .58 * math.cos(b), y + q * .52 * math.sin(b), q * .46, pc(col, .93 if j % 2 else 1))
            c.dot(x, y, q * .40, pc(col, .86))
            c.dot(x, y - 1, q * .2, pc('#FBE7A0'))
        put(c)
    c = Cell('pad')
    c.dr.pieslice([8 * 4, 14 * 4, 120 * 4, 114 * 4], 20, 342, fill=pc('#7FBF7B') + (255,))
    for i in range(9):
        a = math.radians(30 + i * 37)
        c.line([(64, 64), (64 + 46 * math.cos(a), 64 + 41 * math.sin(a))], pc('#99D08F'), 1.6)
    put(c)

    # ---- 樱花簇、花枝：先铺一层深的，再往上叠亮的，下沿深上沿浅
    def blooms(c, rnd, spots, r0=13.5):
        """spots = [(x, y, 层次 0..1)]，层次高的后画、颜色浅"""
        deep, mid, top = ['#E9A3BC', '#EDB0C5', '#F0B9CC'], ['#F5C8D7', '#F7D0DD', '#F4C2D3'], ['#FCE6ED', '#FEF1F5', '#FADDE6']
        for x, y, t in sorted(spots, key=lambda q: q[2]):
            q = t + rnd.gauss(0, .12)
            col = pc(rnd.choice(deep if q < .34 else mid if q < .68 else top))
            c.flower(x, y, r0 * rnd.uniform(.82, 1.16), rnd.uniform(0, 6.28), col, '#D8708F' if q > .4 else '#C9607F')
    for name, seed, sq in (('clus_a', 101, 1.), ('clus_b', 102, .80), ('clus_c', 103, .92)):
        rnd = random.Random(seed)
        c = Cell(name)
        spots = []
        for i in range(190):
            a, r = rnd.uniform(0, math.tau), math.sqrt(rnd.random())
            r *= .40 * (1 + .13 * math.sin(a * 3 + seed) + .09 * math.sin(a * 7 + seed * 2))
            x, y = 256 * (.5 + r * math.cos(a)), 256 * (.5 + r * math.sin(a) * sq)
            spots.append((x, y, .52 - (y / 256 - .5) * .95 + (.42 - r) * .4 - .12))
        blooms(c, rnd, spots)
        for i in range(7):                                    # 边上探出来的单朵和花苞
            a = rnd.uniform(0, math.tau)
            c.dot(256 * (.5 + .46 * math.cos(a)), 256 * (.5 + .455 * math.sin(a) * sq), 4.4, pc('#E88FAE'))
        put(c)
    rnd = random.Random(111)
    c = Cell('bough')                                         # 一枝：从左边长出来，往右垂
    main = [(0, 70), (90, 78), (190, 92), (300, 112), (400, 146), (478, 186)]
    c.line(main, pc('#7A5862'), 7)
    twigs = []
    for x0, y0, dx, dy in ((70, 77, 70, -52), (150, 86, 70, 66), (232, 99, 76, -50), (300, 112, 62, 78), (372, 136, 74, -26), (420, 156, 26, 66)):
        c.line([(x0, y0), (x0 + dx * .5, y0 + dy * .62), (x0 + dx, y0 + dy)], pc('#7A5862'), 4)
        twigs.append((x0 + dx, y0 + dy))
        twigs.append((x0 + dx * .5, y0 + dy * .6))
    spots = []
    for x, y in twigs + main[1:] + [(128, 82), (250, 102), (345, 126), (445, 168)]:
        R = rnd.uniform(25, 38)
        for _ in range(13):
            a, q = rnd.uniform(0, math.tau), math.sqrt(rnd.random()) * R
            px, py = x + q * math.cos(a) * 1.15, y + q * math.sin(a)
            if 14 < px < 498 and 14 < py < 242:
                spots.append((px, py, .56 - (py - y) / R * .34))
    for i in range(16):                                       # 嫩叶
        x, y = rnd.choice(twigs + main[1:])
        c.leaf(x + rnd.uniform(-20, 20), y + rnd.uniform(-16, 16), rnd.uniform(17, 24), 9, rnd.uniform(0, 6.28), pc(rnd.choice(['#C7B07A', '#B9C77E', '#CFA489'])))
    blooms(c, rnd, spots, 12.5)
    put(c)

    # ---- 草地上的花斑（俯视）、杜鹃、草边
    for name, seed, cols in (('mead_a', 121, ['#FFFDF6', '#FBD84E', '#FFFDF6']), ('mead_b', 122, ['#F6C3D4', '#B79CEB', '#FFFDF6', '#9DB9F0'])):
        rnd = random.Random(seed)
        c = Cell(name)
        for i in range(330):
            a, r = rnd.uniform(0, math.tau), rnd.random() ** .62 * 112
            x, y = 128 + r * math.cos(a), 128 + r * math.sin(a)
            for j in range(3):
                b = j * 2.094 + a
                c.dot(x + 4.2 * math.cos(b), y + 4.2 * math.sin(b), 4.1, pc(rnd.choice(['#9CCF7C', '#8AC474', '#ABD98A', '#7DBB6C'])))
        for i in range(58):
            a, r = rnd.uniform(0, math.tau), rnd.random() ** .7 * 108
            x, y, col = 128 + r * math.cos(a), 128 + r * math.sin(a), rnd.choice(cols)
            q = rnd.uniform(4.4, 6.2)
            for j in range(6):
                b = j * math.tau / 6 + a
                c.dot(x + q * .75 * math.cos(b), y + q * .75 * math.sin(b), q * .52, pc(col, .95 if j % 2 else 1))
            c.dot(x, y, q * .42, pc('#F4C24E' if col != '#FBD84E' else '#E79A3F'))
        put(c)

    def f_azal(c, rnd, x, y):
        col = rnd.choice(['#F08FB2', '#F5A9C4', '#E9789F', '#FAC6D8'])
        for j in range(5):
            c.petal(x, y, 13, j * 1.2566 + x, pc(col, .94 if j % 2 else 1.), .95)
        c.dot(x, y, 2.6, pc('#C2426F'))
    bush('azal', 5, GREENS, DEEP, 300, flowers=(74, f_azal))
    for name, seed in (('fringe', 131), ('fringe_fl', 132)):
        rnd = random.Random(seed)
        c = Cell(name)
        for i in range(520):
            x = rnd.uniform(3, 1021)
            L = rnd.uniform(20, 46) * (.75 + .35 * math.sin(x / 41.) * math.sin(x / 17.))
            c.leaf(x, 66, L, rnd.uniform(4, 7), rnd.uniform(-.6, .6), pc(rnd.choice(GREENS + ['#8FCB74', '#A6DA84'] + DEEP[1:2])), .9, .4)
        if name == 'fringe_fl':
            for i in range(54):
                x, y, col = rnd.uniform(8, 1016), rnd.uniform(12, 36), rnd.choice(['#FFFDF6', '#FFFDF6', '#FBD84E', '#F6B8CC', '#B79CEB'])
                c.line([(x + rnd.uniform(-3, 3), 64), (x, y)], pc('#7DB56B'), 1.6)
                for j in range(6):
                    c.dot(x + 4.2 * math.cos(j * 1.047), y + 3.6 * math.sin(j * 1.047), 2.6, pc(col))
                c.dot(x, y, 2.2, pc('#F4C24E'))
        put(c)
    return out
