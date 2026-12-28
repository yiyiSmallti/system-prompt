"""礼物：新米、超大饭盒、鲸鱼钥匙扣、便签本、黄铜书签、皮面日程本、白玫瑰、枕头。"""
from sg_gear import *


def ear2d(c, x, y, l, rot, col='#E9A93A', dark='#C07E22', n=9, leaf='#8DB04C'):
    """稻穗：弯下去的一串谷粒。"""
    a = math.radians(rot)
    pts = []
    for i in range(24):
        t = i / 23
        q = a + t * t * 1.35
        if i:
            px, py = pts[-1]
            pts.append((px + l / 23 * math.sin(q), py - l / 23 * math.cos(q)))
        else:
            pts.append((x, y))
    c.line(pts, leaf, l * 0.018 + 0.8)
    for i in range(n):
        k = 9 + int(i * 14 / (n - 1))
        px, py = pts[min(k, 23)]
        t = k / 23
        q = a + t * t * 1.35
        for s in (-1, 1):
            w = q + s * 0.62
            cx, cy = px + l * 0.052 * math.sin(w), py - l * 0.052 * math.cos(w)
            c.oval(cx, cy, l * 0.050, l * 0.026, dark, 1, math.degrees(w) - 90)
            c.oval(cx - l * 0.003, cy - l * 0.004, l * 0.043, l * 0.020, col, 1, math.degrees(w) - 90)
            c.oval(cx - l * 0.006, cy - l * 0.009, l * 0.022, l * 0.006, '#FFE6A0', 1, math.degrees(w) - 90)
    q = a + 1.35
    c.oval(pts[-1][0] + l * 0.04 * math.sin(q), pts[-1][1] - l * 0.04 * math.cos(q), l * 0.050, l * 0.024, col, 1, math.degrees(q) - 90)


# ---------------------------------------------------------------- 新米

@tile('rice_bag', 300, 420, 'pack')
def _(c):
    W, H = 300, 420
    c.grad([(0, '#FFFDF6'), (0.6, '#FFF7E4'), (1, '#F6E6C6')])
    n = c.noise(9, 7, 3)
    c.tone(smooth(0.60, 0.68, n), '#F4E7CB', 0.7)
    # 顶上红带、底下稻田
    c.rect(0, 0, W, 34, '#D93A3A')
    c.rect(0, 38, W, 42, '#E9B44A')
    c.text(150, 17, '镜 原 米 业', 17, '#FFF3D0', 'black')
    c.oval(150, 330, 150, 62, '#F7D77C', 0.55)
    c.oval(150, 300, 44, 44, '#EF6A4C')
    p = [(-4, 424)] + [(x, 338 + 9 * math.sin(x * 0.021 + 0.6)) for x in range(-4, 308, 8)] + [(304, 424)]
    c.poly(p, '#F0BF52')
    p = [(-4, 424)] + [(x, 358 + 8 * math.sin(x * 0.027 + 2.2)) for x in range(-4, 308, 8)] + [(304, 424)]
    c.poly(p, '#DDA038')
    g = np.random.default_rng(3)
    for i in range(90):
        x, y = g.uniform(0, W), g.uniform(346, 418)
        c.line([(x, y), (x + 3, y - 9)], '#FFE08A', 1.6, 0.8, False)
    for x, y, l, r in ((38, 392, 150, -26), (70, 402, 128, -10), (264, 396, 150, 4), (232, 404, 118, -8)):
        ear2d(c, x, y, l, r, n=9)
    # 大字
    c.text(150, 126, '新', 108, '#2A2226', 'brush')
    c.text(150, 230, '米', 114, '#2A2226', 'brush')
    c.rect(222, 62, 258, 158, '#D93A3A', 5)
    c.vtext(240, 78, '当季新收', 21, '#FFF6E0', 'black', step=21.5)
    c.rect(42, 150, 74, 250, None, 3, line='#2A2226', lw=1.6)
    c.vtext(58, 164, '粒粒饱满', 18, '#2A2226', 'black', step=24)
    c.rect(40, 374, 168, 408, '#FFFDF6', 6)
    c.rect(40, 374, 168, 408, None, 6, line='#D93A3A', lw=2)
    c.text(104, 391, '净含量 5kg', 20, '#D93A3A', 'black')


@tile('rice_back', 64, 96, 'pack')
def _(c):
    c.grad([(0, '#FFFDF6'), (1, '#F6E6C6')])
    c.rect(0, 0, 64, 8, '#D93A3A')


@tile('masu', 96, 64, 'pack')
def _(c):
    c.grad([(0, '#F9DFAE'), (1, '#E2B87C')])
    for i in range(7):
        c.line([(0, 5 + i * 9), (30, 6 + i * 9), (66, 3 + i * 9), (96, 5 + i * 9)], '#CC9A5C', 1.3, 0.6)
    c.text(48, 34, '米', 32, '#B0632C', 'brush')


@tile('cord', 32, 32, 'pack')
def _(c):
    c.fill('#D93A3A')
    for i in range(-2, 6):
        c.line([(i * 9, 32), (i * 9 + 16, 0)], '#FFF3E0', 3.6, smooth=False)


@item('rice_sack', '新米 5kg', '礼物', yaw=18, pitch=22, page='pack')
def rice_sack():
    W, H, D = 26, 39, 11.5
    out = pouch(W, H, D, 'rice_bag', 'rice_back', nu=13, nv=13, seed=4, crimp=0.8, foot=0.62, wr=0.03, gloss=0.15)
    # 封口卷两道，红白绳扎住
    out.append(rbox(W * 0.95, 1.5, 2.6, 0.55, 'rice_back', 'Ware', 1, 60, gloss=0.1).move(0, -0.1, H - 0.7))
    p = np.array([(-W * 0.49, 0, H - 3.0), (-W * 0.25, -1.5, H - 2.9), (0, -1.9, H - 2.85), (W * 0.25, -1.5, H - 2.9), (W * 0.49, 0, H - 3.0), (W * 0.25, 1.5, H - 2.9), (0, 1.9, H - 2.9), (-W * 0.25, 1.5, H - 2.9), (-W * 0.49, 0, H - 3.0)])
    out.append(sweep(spline(p, 24), 0.34, 5, 'cord', 'Ware', 180, None, uvrep=14, lw=0.8))
    for s in (-1, 1):
        q = spline([(0, -2.05, H - 2.85), (s * 2.0, -2.7, H - 1.5), (s * 3.8, -2.7, H - 2.4), (s * 2.2, -2.9, H - 3.8), (0, -2.2, H - 3.0)], 11)
        out.append(sweep(q, 0.32, 5, 'cord', 'Ware', 180, 'round', caps=1, uvrep=5, lw=0.8))
        q = spline([(0, -2.2, H - 3.0), (s * 1.2, -2.9, H - 5.2), (s * 1.9, -3.5, H - 7.2)], 6)
        out.append(sweep(q, 0.32, 5, 'cord', 'Ware', 180, 'round', caps=1, uvrep=3, lw=0.8))
    out.append(ball(0.75, 0.6, 0.6, 8, 5, 'cord', 'Ware').move(0, -2.35, H - 2.95))
    # 木升，盛满米
    S, h = 9.6, 6.6
    m = []
    t = 0.9
    for a in range(4):
        w = rbox(S, t, h, 0.16, 'masu', 'Wood', 1, 40)
        m.append(w.move(0, -S / 2 + t / 2, h / 2).rot('z', a * 90))
    m.append(rbox(S - 0.5, S - 0.5, 0.5, 0.05, 'wood_l', 'Wood', 1).move(0, 0, 0.35))
    with quality(1):
        base = puff(rrect(S - 2 * t + 0.1, S - 2 * t + 0.1, 0.4, 1), 1.9, lambda d, p: 2.3 * np.clip(d / 4.0, 0, 1) ** 0.75, False, 'rice', 'Pale', 180, uvbox=(-6, -6, 6, 6))
    rc = puff(rrect(S - 2 * t + 0.1, S - 2 * t + 0.1, 0.4, 1), 1.9, lambda d, p: 2.3 * np.clip(d / 4.0, 0, 1) ** 0.75, False, 'rice', 'Pale', 180, uvbox=(-6, -6, 6, 6), grp='rice')
    m += [rc.move(0, 0, h - 0.7), grains(base.move(0, 0, h - 0.7), 40, 3, l=0.52, w=0.24)]
    for q in m:
        out.append(q.rot('z', 24).move(12.4, -9.6, 0))
    with quality(1):
        b2, _ = mound(6.0, 1.7, 0, 18, 5, pw=1.7, seed=5, sy=0.72)
    pl, _ = mound(6.0, 1.7, 0, 18, 5, pw=1.7, seed=5, sy=0.72, grp='pile')
    pl.v[:, 2] = np.maximum(pl.v[:, 2], 0.0)
    for q in (pl, grains(b2, 34, 6, l=0.52, w=0.24)):
        out.append(q.move(-3.2, -11.0, 0))
    g = rng(5)
    for i in range(9):
        a = g.uniform(math.pi * 0.95, math.pi * 2.0)
        r = g.uniform(1.05, 1.45)
        out.append(grain(0.52, 0.24).rot('z', g.uniform(0, 180)).move(-3.2 + 6.2 * r * math.cos(a), -11.0 + 4.4 * r * math.sin(a), 0.2).set(lw=0.5, ink=(0.70, 0.62, 0.78)))
    return out


# ---------------------------------------------------------------- 超大饭盒

@tile('box_navy', 320, 72, 'pack')
def _(c):
    c.grad([(0, '#78A6F5'), (0.5, '#588AE4'), (1, '#4169C6')])
    for i in range(12):
        x = i * 27 - 6
        c.line([(x - 14, 60), (x - 4, 52), (x + 6, 60), (x + 14, 53)], '#7FAAF0', 2.4, 0.75)


@tile('box_front', 320, 72, 'pack')
def _(c):
    c.grad([(0, '#78A6F5'), (0.5, '#588AE4'), (1, '#4169C6')])
    for i in range(12):
        x = i * 27 - 6
        c.line([(x - 14, 64), (x - 4, 57), (x + 6, 64), (x + 14, 58)], '#7FAAF0', 2.4, 0.75)
    whale2d(c, 62, 34, 26, '#FFFFFF', '#DCEBFB', '#22305C', lines='#A9C8EC', blush='#F9B4C6', spout='#DCEBFB')
    c.text(162, 26, '再来一碗', 26, '#FFFFFF', 'cute')
    c.text(162, 47, 'XL  2.8 L', 11, '#BFDDF5', 'black', gap=0.6)


@tile('box_lid', 320, 200, 'pack')
def _(c):
    c.grad([(0, '#7FA9F2'), (1, '#4A78D4')], 'd')
    for y, k in ((40, 0), (100, 1), (160, 0)):
        for i in range(8):
            x = i * 46 + k * 23 - 8
            for r in (18, 12, 6):
                c.ring(x, y + 14, r, '#A9CBFA', 2.0, 0.8, 180, 360)


flat('chop_blue', '#6E9BEA', '#3D66C0', 'pack')
flat('band_w', '#FFFFFF', '#E3E9F7', 'pack')
flat('band_r', '#FF8FA8', '#E0607E', 'pack')


BOX = 26, 16.5       # 饭盒的长和宽


def box_tier(z, h, front, grp):
    """饭盒的一层：外壁、底、顶。"""
    W, D = BOX
    o = rrect(W, D, 3.6, 4)
    rows = [(offset(o, 0.55), 0), (offset(o, 0.10), 0.35), (o, h * 0.55), (o, h - 0.15), (offset(o, 0.18), h)]
    P = np.array([np.vstack([np.c_[r, np.full(len(r), zz)], np.r_[r[0], zz][None]]) for r, zz in rows])
    U = arclen(P[2])
    UV = np.stack(np.broadcast_arrays(U[None], np.array([0, 0.05, 0.5, 0.96, 1.0])[:, None]), -1)
    a = surf(P, UV, 'box_navy', 'Ware', 50, grp=grp, gloss=0.8, gp=60)
    # 正面那一段换成有字的贴图
    f = (np.abs(a.v[a.f][:, :, 1] + D / 2) < 0.62).all(1)
    uv = a.uv.copy()
    q = a.v[a.f]
    uv[f, :, 0] = 0.5 + q[f][:, :, 0] / (W * 0.92)
    uv[f, :, 1] = q[f][:, :, 2] / h
    a.uv = uv
    if front:
        t = np.array(['box_navy'] * a.tris, object)
        t[f] = front
        a.tex = t
    a.move(0, 0, z)
    return [a, fan(np.c_[offset(o, 0.55), np.full(len(o), z)][::-1], 'box_navy', 'Ware', grp=grp), fan(np.c_[offset(o, 0.18), np.full(len(o), z + h)], 'box_navy', 'Ware', grp=grp)]


@item('lunchbox_xl', '超大饭盒', '礼物', yaw=20, pitch=27, page='pack')
def lunchbox_xl():
    W, D = BOX
    out = box_tier(0, 6.2, 'box_navy', 't1')
    out += box_tier(6.35, 6.2, 'box_front', 't2')
    seam = loaf(rrect(W - 0.7, D - 0.7, 3.4, 4), [(1.0, -0.12), (1.0, 0.12)], 'band_w', 'Ware', 40, uv='cyl')
    out.append(seam.move(0, 0, 6.27))
    # 盖子
    o = rrect(W + 0.5, D + 0.5, 3.8, 4)
    lid = slab(o, 1.9, 0.75, 'box_lid', 'Ware', nb=2, ang=60, sidetex='band_w', uvbox=(-W / 2, -D / 2, W / 2, D / 2), grp='lid', gloss=0.9)
    out.append(lid.move(0, 0, 12.6))
    # 松紧带：绕一圈，把一双筷子勒在盖子上（抱着走也不会掉）
    out.append(band_loop(8.9, 1.9, D, 14.62, 'band_r', (-6.5, -4.3, 15.45)))
    # 鲸尾提钮
    tl = catmull([(0.55, 0), (0.62, 1.3), (1.6, 2.35), (3.5, 3.5), (1.75, 3.55), (0, 2.75), (-1.75, 3.55), (-3.5, 3.5), (-1.6, 2.35), (-0.62, 1.3), (-0.55, 0)], False, seg(4))
    k = slab(tl, 1.15, 0.30, 'band_w', 'Ware', nb=2, ang=60, grp='tail')
    out.append(k.move(0, 0, -0.57).rot('x', 90).rot('z', 18).move(-2.6, 0.4, 14.2))
    out.append(lathe([(0, 0), (1.9, 0), (1.75, 0.35), (0.9, 0.6), (0, 0.62)], 16, 'band_w', 'Ware', 60).move(-2.6, 0.4, 14.35))
    for p in chopsticks((1.2, -5.4, 14.92), 181, 21, 0, 1.1, 'chop_blue', None, 0.42):
        out.append(p)
    return out


def band_loop(x, w, D, H, tex, over=None):
    """绕饭盒一圈的松紧带。over 是盖子上被它勒住的东西：从哪到哪，带子拱到多高。"""
    top = [(over[1], over[2]), (over[0], over[2])] if over else []
    o = fillet([(-D / 2 - 0.42, 0.0), (D / 2 + 0.42, 0.0), (D / 2 + 0.42, H), *top, (-D / 2 - 0.42, H)], [0.6, 0.6, 1.3, *[0.4] * len(top), 1.0 if over else 1.3], 3, True)
    i = offset(o, 0.28)
    lp = lambda q, xx: np.vstack([np.c_[np.full(len(q), xx), q], np.r_[xx, q[0]][None]])
    P = np.array([lp(i, x - w / 2), lp(o, x - w / 2), lp(o, x + w / 2), lp(i, x + w / 2)])
    u = arclen(P[1])
    UV = np.stack(np.broadcast_arrays(np.array([0, 0.05, 0.95, 1])[:, None], u[None]), -1)
    p = surf(P, UV, tex, 'Ware', 50, gloss=0.4)
    if (p.normals()[np.abs(p.v[p.f][:, :, 2] - H).max(1) < 1e-6][:, :, 2] < 0).mean() > 0.5:
        p.flip()
    return p


# ---------------------------------------------------------------- 敞开的饭盒：满的和空的，同一只盒子，能原地互换

def open_box(h=6.2):
    """敞开的一层：外壁和盒底就是 lunchbox_xl 的下层那一份，顶面换成口沿，再加内壁和盒底里面。"""
    o = rrect(*BOX, 3.6, 4)
    ring = lambda d, z: (lambda r: np.c_[np.vstack([r, r[:1]]), np.full(len(r) + 1, z)])(offset(o, d))
    # 从外壁顶边翻过口沿往里走，法线就一直朝盒子里面
    prof = [(0.18, h, 1.0), (0.60, h, 0.97), (0.74, h - 0.16, 0.92), (0.90, 1.45, 0.30), (1.20, 0.80, 0.16), (1.95, 0.50, 0.10)]
    P = np.array([ring(d, z) for d, z, _ in prof])
    U = arclen(P[0])
    uv = lambda q: np.stack(np.broadcast_arrays(U[None], np.array([v for _, _, v in q])[:, None]), -1)
    # 口沿和里面都不算遮蔽：满的、空的两只要能原地互换，口沿不能跟着饭堆变暗；
    # 里面越深越暗靠贴图上的渐变，平的壁和圆角的遮蔽算法不同，接缝上会有一道竖线
    rim = surf(P[:3], uv(prof[:3]), 'box_navy', 'Ware', 50, grp='t1', gloss=0.8, gp=60, noao=1)
    wall = surf(P[2:], uv(prof[2:]), 'hdd_body', 'Ware', 60, grp='in', gloss=0.5, noao=1)
    b = P[-1][:-1]
    floor = fan(b, 'hdd_body', 'Ware', uvs=np.c_[np.full(len(b), 0.5), np.full(len(b), 0.10)], grp='in', noao=1)
    return box_tier(0, h, 'box_navy', 't1')[:2] + [rim, wall, floor]


def fold(p):
    """UV 铺出 0–1 时，沿每条整数线把三角形切开，再来回对折：图集里的一小块就能接着往外铺，没有接缝。"""
    V, F, UV = list(map(tuple, p.v)), [], []
    todo = [(tuple(f), uv) for f, uv in zip(p.f.tolist(), p.uv.copy())]
    for ax in (0, 1):
        for c in range(math.floor(p.uv[..., ax].min()) + 1, math.ceil(p.uv[..., ax].max())):
            out = []
            for f, uv in todo:
                d = uv[:, ax] - c
                if (d > -1e-6).all() or (d < 1e-6).all():
                    out.append((f, uv))
                    continue
                k = next(i for i in range(3) if d[i] * d[(i + 1) % 3] < 1e-12 and d[i] * d[(i + 2) % 3] < 1e-12 and abs(d[i]) > 1e-6)
                i, j, l = k, (k + 1) % 3, (k + 2) % 3           # i 自己在线的一边
                mid = []
                for q in (j, l):
                    lo, hi = sorted((i, q), key=lambda n: f[n])       # 两边的三角形按同一个次序算，切点才完全重合
                    t = d[lo] / (d[lo] - d[hi])
                    V.append(tuple(np.array(V[f[lo]]) * (1 - t) + np.array(V[f[hi]]) * t))
                    mid.append((len(V) - 1, uv[lo] * (1 - t) + uv[hi] * t))
                (a, ua), (b, ub) = mid
                out += [((f[i], a, b), np.array([uv[i], ua, ub])), ((a, f[j], f[l]), np.array([ua, uv[j], uv[l]])), ((a, f[l], b), np.array([ua, uv[l], ub]))]
            todo = out
    uv = np.array([u for _, u in todo])
    return Part(V, [f for f, _ in todo], np.abs((uv + 1) % 2 - 1), p.tex, p.mat, p.ang, **p.fx)


def rice_hill(z, h, n=7, m=7, pw=2.1, seed=4, tile=9.0):
    """堆出盒口的饭山：最外一圈顺着盒壁，往上收成圆顶，表面一团一团的。
    贴图按坡面的长度铺，一块 tile 厘米，画的米粒和撒的米粒才一样大。返回网格和山顶的高度。"""
    g = rng(seed)
    wave = [(g.uniform(0.75, 1.55), g.uniform(0, math.pi), g.uniform(0, 2 * math.pi), a) for a in (0.17, 0.15, 0.12, 0.10, 0.08)]
    o = offset(rrect(*BOX, 3.6, 4), 0.62)
    a, b = o.max(0)
    c = o[(o > 0).all(1)]
    q1 = resample(np.vstack([[(a, 0)], c, [(0, b)]]), seg(n))[:-1]
    q2 = resample(np.vstack([[(0, b)], (c * [-1, 1])[::-1], [(-a, 0)]]), seg(n))[:-1]
    edge = np.vstack([q1, q2, -q1, -q2])
    far = np.hypot(*edge.T)
    way = edge / far[:, None]
    oval = 1 / np.hypot(way[:, 0] / a, way[:, 1] / b)
    t = np.linspace(1, 0, seg(m) + 1)[:, None]
    r = t * (oval + (far - oval) * t ** 5)
    X, Y = r * way[:, 0], r * way[:, 1]
    lump = sum(k * np.sin(w * (X * math.cos(d) + Y * math.sin(d)) + ph) for w, d, ph, k in wave)
    near = np.exp(-(X * X + Y * Y) / 9)                     # 山顶不起伏，只按出一个放梅干的窝
    Z = z + h * (1 - t ** pw) + lump * (1 - near) * np.clip(1.25 - t ** 4, 0, 1) - 0.42 * near ** 3.5
    P = np.stack([X, Y, Z], -1)
    P[-1] = P[-1].mean(0)
    s = np.r_[np.zeros((1, len(edge))), np.cumsum(np.linalg.norm(np.diff(P[::-1], axis=0), axis=2), 0)][::-1]
    UV = way[None] * s[..., None]
    # 对折的地方左右对称，正着摆一眼就看得出来：整张斜过来，再弯一弯，折线从山顶挪开半块
    UV = UV @ rotm('z', 33)[:2, :2]
    UV = UV + np.stack([0.75 * np.sin(0.42 * UV[..., 1] + 0.8) - 0.75 * math.sin(0.8), 0.75 * np.sin(0.39 * UV[..., 0] + 2.1) - 0.75 * math.sin(2.1)], -1)
    UV = UV / tile + 0.5
    P, UV = np.concatenate([P, P[:, :1]], 1), np.concatenate([UV, UV[:, :1]], 1)
    return fold(surf(P, UV, 'rice', 'Pale', 180, grp='rice', aomin=0.80)), float(P[-1, 0, 2])


def grain_top(l=0.43, w=0.205, h=0.14):
    """一粒米露在饭面外的上半截：两头圆的长粒，边上压一圈浅紫，和贴图上画的一样。"""
    v = [(-l, 0, 0), (-l * 0.55, -w, 0), (l * 0.55, -w, 0), (l, 0, 0), (l * 0.55, w, 0), (-l * 0.55, w, 0), (-l * 0.45, 0, h), (l * 0.45, 0, h)]
    f = np.array([(0, 1, 6), (1, 2, 7), (1, 7, 6), (2, 3, 7), (3, 4, 7), (4, 5, 6), (4, 6, 7), (5, 0, 6)])
    uv = np.array([(0.5, 0.14)] * 6 + [(0.5, 0.50)] * 2)
    return Part(v, f, uv[f], 'rose', 'Pale', 180)


@item('lunchbox_rice', '满满一盒白米饭', '礼物', yaw=20, pitch=34, page='pack', named=True)
def lunchbox_rice():
    """DeepSeek 的午饭：一座米饭山，别的什么都没有。"""
    with quality(1):
        base, z = rice_hill(5.35, 6.0)
    # 贴图对折的线上左右对称，交叉点四面对称像朵小花：立体的米粒多半撒在这些地方，盖住
    on, at = np.isclose(base.uv % 1, 0), base.v[base.f]
    near = lambda q, d: lambda p, n: math.hypot(p[0], p[1]) > 1.6 and p[2] > 5.7 and np.linalg.norm(q - p, axis=1).min() < d
    g = dict(model=grain_top(), tilt=9, sink=0.05)
    loose = join([grains(base, 26, 8, keep=near(at[on.all(-1)], 0.9), spread=0.40, **g), grains(base, 54, 12, keep=near(at[on.any(-1)], 0.55), spread=0.85, **g),
                  grains(base, 20, 21, keep=near(at.reshape(-1, 3), 9), spread=1.8, **g)])
    loose.fx['noao'] = 1                                    # 米粒不往饭面上压黑影：饭面顶点稀，会插值成一块块黑斑
    return open_box() + [rice_hill(5.35, 6.0)[0], loose]


@item('lunchbox_raw', '满满一盒生米', '礼物', yaw=20, pitch=44, page='pack', named=True)
def lunchbox_raw():
    """洗过、泡过、没有熟的米：平平的一盒，一粒一粒都看得清。"""
    flat, _ = rice_hill(5.25, 0.18, seed=9, tile=6.5)
    # 平的饭面上米粒撒匀：一格一粒，挨得近的不要
    g = dict(model=grain_top(0.40, 0.17, 0.13), tilt=12, sink=0.05)
    loose = join([grains(flat, 110, 31, spread=0.95, **g), grains(flat, 60, 57, spread=0.8, **g)])
    loose.fx['noao'] = 1
    return open_box() + [flat, loose]


@item('lunchbox_empty', '吃空的超大饭盒', '礼物', yaw=20, pitch=40, page='pack', named=True)
def lunchbox_empty():
    """同一只盒子，饭吃完了，一粒不剩。"""
    return open_box()


# ---------------------------------------------------------------- 鲸鱼钥匙扣

@tile('kc_whale', 300, 200, 'pack')
def _(c):
    # 轮廓包围盒：x -0.98..1.30，y -0.74..0.50
    s = 300 / 2.28
    ox, oy = 0.98 * s, 0.74 * s
    c.grad([(0, '#8CC6FF'), (0.45, '#4E97EE'), (1, '#3A74D8')])
    B2 = [(-1.30, 0.20), (-1.12, 0.17), (-0.95, 0.165), (-0.70, 0.17), (-0.30, 0.20), (0.10, 0.20), (0.46, 0.14), (0.80, 0.08), (0.90, 0.40), (0.42, 0.70), (-0.48, 0.70), (-1.2, 0.60)]
    c.blob([(ox + x * s, oy + y * s) for x, y in B2], '#FFFFFF')
    for q in (0.30, 0.38):
        c.line([(ox + a * s, oy + b * s) for a, b in ((-0.84 + (q - 0.3), q - 0.02), (-0.4, q + 0.04), (0.1, q + 0.03), (0.44, q - 0.04))], '#BBD9F5', 3.4)
    e = (ox - 0.62 * s, oy - 0.02 * s)
    c.oval(e[0], e[1], 11.5, 14, '#22305C')
    c.oval(e[0] - 3.4, e[1] - 5, 4.4, 5, '#FFFFFF')
    c.oval(e[0] + 3, e[1] + 5, 2.0, 2.2, '#FFFFFF', 0.8)
    c.oval(e[0] + 17, e[1] + 17, 13, 7.5, '#FF9FBA', 0.85)
    c.line([(ox - 0.93 * s, oy + 0.10 * s), (ox - 0.82 * s, oy + 0.155 * s), (ox - 0.70 * s, oy + 0.14 * s)], '#22305C', 3.4)
    c.blob([(ox + a * s, oy + b * s) for a, b in ((-0.20, 0.10), (0.02, 0.14), (0.16, 0.38), (0.06, 0.54), (-0.14, 0.36))], '#3A74D8')
    c.shine([(ox - 0.72 * s, oy - 0.36 * s), (ox - 0.46 * s, oy - 0.46 * s), (ox - 0.10 * s, oy - 0.45 * s)], 8, 0.7)


@tile('kc_back', 64, 48, 'pack')
def _(c):
    c.grad([(0, '#6FB0F6'), (1, '#3A74D8')])


@item('whale_keychain', '鲸鱼钥匙扣', '礼物', yaw=0, pitch=25, page='pack', tilt=[('x', 52), ('y', 0)], fill=0.86)
def whale_keychain():
    """平放在桌上；图标里把它立起来看。"""
    out = []
    s = 3.1
    ol = catmull(np.array(WHALE) * [1, -1], True, seg(2)) * s
    box = (-0.98 * s, -0.50 * s, 1.30 * s, 0.74 * s)
    th = 0.92
    b = puff(ol, 0.62, dome(1.25, th), dome(1.25, th * 0.75), 'kc_whale', 'Ware', 180, uvbox=box, rings=(0.10, 0.30, 0.60, 0.95), gloss=0.0, rim=0.6, grp='whale')
    out.append(b.move(0, 0, th * 0.75))
    # 小胸鳍
    fn = catmull(np.array([(-0.20, -0.10), (0.02, -0.14), (0.20, -0.40), (0.10, -0.60), (-0.12, -0.38)]) * s, True, seg(2))
    out.append(puff(fn, 0, lambda d, p: 0.16 + 0.35 * np.clip(-(p[:, 1] / s) - 0.1, 0, 1), lambda d, p: 0.05 + 0 * d, 'kc_back', 'Ware', 60, extra=[(0.03 * s, -0.33 * s)], gloss=0.8).move(0, 0, th * 1.62))
    # 吊环、链子、钥匙圈
    top = (-0.30 * s, 0.55 * s)

    def link(x, y, z, a, flatx, R=0.62, w=0.42, r=0.13):
        """一节链环，隔一节立起来。"""
        l = tube_ring(R, r, 12, 5, 'steel', 'Metal', lw=0.8).scale(1, w / R, 1)
        if flatx:
            l.rot('x', 90)
        return l.rot('z', a).move(x, y, z)
    x, y = top
    zc = 0.72
    pts = [(x - 0.02, y + 0.30), (x - 0.10, y + 1.12), (x - 0.02, y + 1.95), (x + 0.26, y + 2.72), (x + 0.75, y + 3.38)]
    angs = [92, 95, 82, 66, 50]
    for i, ((px, py), a) in enumerate(zip(pts, angs)):
        out.append(link(px, py, zc if i % 2 == 0 else zc * 0.98, a, i % 2 == 1))
    ring = tube_ring(2.35, 0.19, 34, 6, 'steel', 'Metal', gloss=1.0)
    ring2 = tube_ring(2.35, 0.19, 34, 6, 'steel_d', 'Metal')
    cx, cy = x + 2.55, y + 5.15
    out += [ring.rot('x', 3).move(cx, cy, 0.62), ring2.rot('x', 3).move(cx, cy, 0.32)]
    # 小牌子
    ol = rrect(1.9, 2.9, 0.55, 3)
    tag = slab(ol, 0.26, 0.07, 'kc_tag', 'Ware', ang=50, holes=[circle(0.27, 10, 0, 1.02)], uvbox=(-0.95, -1.45, 0.95, 1.45), back='kc_tag')
    out.append(tag.rot('z', 28).move(cx + 2.62, cy - 2.30, 0.30))
    return out


@tile('kc_tag', 96, 144, 'pack')
def _(c):
    c.grad([(0, '#FFE98A'), (1, '#FFC93E')])
    c.rect(6, 6, 90, 138, None, 20, line='#FFFFFF', lw=4)
    tail2d(c, 48, 70, 27, '#3A74D8')
    c.text(48, 112, '深度', 26, '#3A5AA8', 'cute')


# ---------------------------------------------------------------- 便签本

@tile('note_top', 192, 192, 'pack')
def _(c):
    c.grad([(0, '#FFE9A8'), (0.12, '#FFF0BE'), (1, '#FFE08C')])
    c.rect(0, 0, 192, 20, '#FFD873', 0, 0.55)
    ink = '#4A3A5E'
    c.text(14, 52, '想说的话，', 35, ink, 'hand', 'lm', stroke=0.55, scol=ink)
    c.text(14, 94, '先贴在这里。', 32, ink, 'hand', 'lm', stroke=0.55, scol=ink)
    c.line([(16, 118), (60, 122), (118, 117)], '#E0654A', 2.6, 0.9, taper=(0.1, 0.4))
    # 一枝小花
    c.line([(28, 186), (25, 172), (30, 160)], '#5FA85A', 2.4)
    c.blob([(27, 176), (38, 168), (44, 172), (36, 180)], '#8CCB6A')
    for i in range(5):
        a = math.radians(i * 72 - 90)
        c.oval(30 + 7 * math.cos(a), 153 + 7 * math.sin(a), 5.6, 4.8, '#F08A6E', 1, i * 72)
    c.oval(30, 153, 3.8, 3.8, '#FFE9A8')


@tile('note_edge', 96, 48, 'pack')
def _(c):
    cols = ['#FFE08C', '#FFB59E', '#BFE6D0', '#B9DCF7', '#E3CFF5']
    for i, q in enumerate(cols):
        c.rect(0, i * 9.6, 96, (i + 1) * 9.6 + 0.5, q)
        for k in range(4):
            c.line([(0, i * 9.6 + 1.4 + k * 2.3), (96, i * 9.6 + 1.4 + k * 2.3 + (k % 2) * 0.6)], mix(q, '#8A6A8A', 0.35), 0.6, 0.7, False)


for _i, (_a, _b) in enumerate((('#FF9C84', '#F0715A'), ('#8FDDB4', '#56BE8A'), ('#8CC8F5', '#5AA2E6'), ('#C9A6F0', '#A27BDB'))):
    flat('tab%d' % _i, _a, _b, 'pack')
flat('note_under', '#FFC9B5', '#FFB59E', 'pack')


@tile('pen_body', 32, 128, 'pack')
def _(c):
    c.grad([(0, '#D9664A'), (0.35, '#F08A6E'), (0.6, '#F08A6E'), (1, '#C2523A')], 'x')
    c.rect(0, 60, 32, 66, '#FFE39A')
    c.vtext(16, 80, '克制', 10, '#FFF3E0', 'black', step=11)


@item('note_pad', '便签本', '礼物', yaw=-16, pitch=42, page='pack', fill=0.84)
def note_pad():
    S, h = 7.6, 2.5
    out = [rbox(S, S, h, 0.05, 'note_edge', 'Pale', 1, 30, faces=dict(top='note_under'), gloss=0.05, grp='pad').move(0, 0, h / 2)]

    def sheet_(rot, dx, dy, z, tex, curl, seed):
        def fn(u, v):
            x, y = (u - 0.5) * S, (v - 0.5) * S
            q = np.clip((u + (1 - v)) - 1.15, 0, 1) / 0.85
            zz = z + curl * q ** 1.7 + 0.10 * curl * np.clip(1 - v, 0, 1) ** 2
            return np.stack([x - 0.55 * curl * q ** 2, y + 0.55 * curl * q ** 2, zz], -1)
        return gridsheet(6, 6, fn, 0.05, tex, 'Pale', 180, gloss=0.05).rot('z', rot).move(dx, dy, 0)
    out.append(sheet_(2.6, 0.06, -0.06, h + 0.06, 'note_under', 0.55, 1))
    out.append(readable(sheet_(-1.6, -0.03, 0.05, h + 0.16, 'note_top', 1.35, 2), 'note_under'))
    # 侧面探出来的索引贴
    for i, (y, l) in enumerate(((2.5, 1.25), (1.1, 1.0), (-0.3, 1.3), (-1.7, 0.9))):
        out.append(rbox(l + 1.0, 1.05, 0.06, 0.02, 'tab%d' % i, 'Pale', 1, 30, gloss=0.2).move(S / 2 + l / 2 - 0.5, y, h - 0.42 - i * 0.46))
    # 前面一小沓长条
    for i in range(3):
        b = rbox(1.55, 4.6, 0.75, 0.03, 'tab%d' % (i + 1), 'Pale', 1, 30, gloss=0.1)
        out.append(b.rot('z', 90 + (i - 1) * 2).move(-1.35 + 0.05 * i, -5.0 - 1.72 * i, 0.375))
    # 笔
    prof = [(0, 0), (0.10, 0.06), (0.16, 0.45), (0.42, 1.5), (0.47, 1.7), (0.47, 9.6), (0.42, 9.8), (0.38, 10.2), (0, 10.25)]
    pen = lathe(prof, 12, 'pen_body', 'Ware', 50, vs=[0, 0, 0.02, 0.1, 0.12, 0.9, 0.95, 1, 1], gloss=0.9, grp='pen')
    tip = lathe([(0, -0.02), (0.11, 0.05), (0.17, 0.46), (0.435, 1.52)], 12, 'gold', 'Gold', 60, grp='pen')
    clip = rbox(0.22, 0.12, 2.9, 0.05, 'gold', 'Gold', 1).move(0, -0.56, 8.2)
    for p in (pen, tip, clip):
        out.append(p.rot('x', 90).rot('z', 135).move(1.9, -10.6, 0.48))
    return out


# ---------------------------------------------------------------- 黄铜书签

@tile('brass', 128, 440, 'pack')
def _(c):
    c.grad([(0, '#FFE7A0'), (0.45, '#F3C35A'), (1, '#D9973A')], 'd')
    n = c.noise(18, 3, 1)
    c.tone(smooth(0.58, 0.66, n), '#FFF0BE', 0.45)
    d = '#8A5520'
    c.rect(7, 7, 121, 433, None, 22, line=d, lw=2.0)
    c.rect(12, 12, 116, 428, None, 18, line='#FFF3CC', lw=1.0)
    # 灯塔的光
    c.poly([(64, 126), (-6, 88), (-6, 140)], '#FFF6D2', 0.65)
    c.poly([(64, 126), (134, 88), (134, 140)], '#FFF6D2', 0.65)
    c.poly([(50, 146), (78, 146), (86, 262), (42, 262)], d)
    c.poly([(53, 149), (75, 149), (82, 259), (46, 259)], '#FFE7A0')
    for i in range(3):
        y = 166 + i * 32
        w = 11.5 + (y - 149) * 0.064
        c.poly([(64 - w, y), (64 + w, y), (64 + w + 1, y + 15), (64 - w - 1, y + 15)], d)
    c.rect(47, 137, 81, 148, d, 2)
    c.rect(54, 116, 74, 138, '#FFFBE6', 2, line=d, lw=2)
    c.poly([(49, 116), (79, 116), (64, 100)], d)
    # 海浪
    for k, y in enumerate((266, 284, 302)):
        for i in range(-1, 5):
            c.ring(i * 32 + (16 if k % 2 else 0), y + 14, 15, d, 2.4, 1, 180, 360)
    c.vtext(64, 338, '读到这里', 23, d, 'elegant', step=25)


@tile('silk', 32, 96, 'pack')
def _(c):
    c.grad([(0, '#2FA6A0'), (1, '#1C7C86')])
    for i in range(8):
        c.line([(2 + i * 4, 0), (2 + i * 4 + (i % 3 - 1), 96)], '#7FDCD0' if i % 2 else '#125E6A', 1.3, 0.75, False)


flat('cord_t', '#57C4B8', '#23858C', 'pack')


@item('brass_bookmark', '黄铜书签', '礼物', yaw=0, pitch=24, page='pack', tilt=[('z', -24), ('x', 56)], fill=0.88)
def brass_bookmark():
    W, H, T = 3.4, 11.7, 0.16
    ol = fillet([(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)], [0.45, 0.45, 1.55, 1.55], 5, True)

    def star(x, y, r):
        t = np.radians(90) + np.arange(10) * math.pi / 5
        q = np.where(np.arange(10) % 2 == 0, r, r * 0.46)
        return np.stack([x + q * np.cos(t), y + q * np.sin(t)], 1)
    holes = [circle(0.28, 14, 0, 5.12), star(-1.02, 3.55, 0.30), star(1.05, 3.85, 0.24), star(0.98, 1.95, 0.20), star(-1.10, 1.75, 0.18)]
    p = slab(ol, T, 0.04, 'brass', 'Gold', ang=40, holes=holes, uvbox=(-W / 2, -H / 2, W / 2, H / 2), back='brass', grp='plate')
    out = [p]
    # 流苏：穿孔的绳、结、穗
    r = 0.10
    lp = spline([(0.0, 5.10, T + 0.02), (0.10, 5.55, T + 0.16), (0.55, 6.45, 0.14), (1.5, 7.15, 0.13), (2.7, 6.9, 0.14), (3.3, 5.9, 0.22)], 16)
    out.append(sweep(lp, r, 5, 'cord_t', 'Pale', 180, 'round', caps=1, lw=0.7))
    lp = spline([(0.0, 5.10, 0.02), (-0.02, 5.60, 0.10), (0.45, 6.70, 0.13), (1.6, 7.45, 0.13), (2.95, 7.10, 0.14), (3.4, 5.9, 0.22)], 16)
    out.append(sweep(lp, r, 5, 'cord_t', 'Pale', 180, 'round', caps=1, lw=0.7))
    kn = [ball(0.36, 0.36, 0.34, 10, 6, 'gold', 'Gold', gloss=1).move(0, 0, 0),
          lathe([(0, -0.95), (0.44, -0.95), (0.48, -0.7), (0.40, -0.45), (0.28, -0.25), (0, -0.2)], 12, 'silk', 'Pale', 60),
          lathe([(0.46, -1.12), (0.52, -1.02), (0.46, -0.92)], 12, 'gold', 'Gold', 60)]
    sk = lathe([(0, -4.6), (0.66, -4.55), (0.74, -4.3), (0.60, -2.6), (0.42, -1.05), (0, -1.0)], 18, 'silk', 'Pale', 60, rmul=lambda th, z: 1 + 0.07 * np.cos(th * 9), vs=[1, 1, 0.95, 0.5, 0.05, 0])
    sk.v[:, 2] += np.where(sk.v[:, 2] < -4.2, 0.18 * np.sin(np.arctan2(sk.v[:, 1], sk.v[:, 0]) * 5), 0)
    for q in kn + [sk]:
        q.rot('x', -90).rot('z', 180 + 10)
        q.scale(1, 1, 0.80)
        out.append(q.move(3.42, 5.75, 0.60))
    return out


# ---------------------------------------------------------------- 皮面日程本

@tile('leather', 240, 330, 'pack')
def _(c):
    c.grad([(0, '#C98150'), (0.5, '#B0673F'), (1, '#935033')], 'd')
    n = c.noise(26, 20, 1)
    c.tone(smooth(0.55, 0.62, n), '#BF7648', 0.7)
    d1, d2, _k = c.cells(40, 30, 4)
    c.tone(1 - smooth(0.02, 0.10, d2 - d1), '#8A4A2E', 0.30)
    # 缝线
    for i in range(38):
        y = 10 + i * 8.3
        for x in (9, 231):
            c.line([(x, y), (x, y + 4.6)], '#F3CFA0', 1.8, 1, False)
    for i in range(27):
        x = 13 + i * 8.2
        for y in (9, 321):
            c.line([(x, y), (x + 4.6, y)], '#F3CFA0', 1.8, 1, False)
    # 烫金
    g = '#FFE7A6'
    X = 104
    c.rect(38, 62, 170, 262, None, 8, line=g, lw=2.4)
    c.rect(43, 67, 165, 257, None, 5, line=g, lw=1.0)
    clock(c, X, 118, 30, '#9E5A37', g, g, 10, 10)
    c.text(X, 183, '日程本', 35, g, 'serif')
    c.text(X, 210, 'DAILY PLANNER', 10.5, g, 'black', gap=0.4)
    c.line([(60, 226), (148, 226)], g, 1.4, 1, False)
    c.text(X, 241, '今日事 今日毕', 11.5, g, 'black')


@tile('leather_s', 64, 64, 'pack')
def _(c):
    c.grad([(0, '#BC7346'), (1, '#935033')])
    c.tone(smooth(0.55, 0.62, c.noise(6, 6, 1)), '#CB8455', 0.6)


@tile('pages', 64, 48, 'pack')
def _(c):
    c.grad([(0, '#FFFAEC'), (1, '#EFDFC4')])
    for i in range(12):
        c.line([(0, 2 + i * 4), (64, 2 + i * 4 + (i % 2) * 0.7)], '#D9C3A2', 0.9, 0.8, False)


flat('ribbon_r', '#EF5A52', '#C2333C', 'pack')


@item('leather_planner', '皮面日程本', '礼物', yaw=-14, pitch=28, page='pack', tilt=[('x', 34)], fill=0.84)
def leather_planner():
    W, H, T = 14.6, 20.6, 2.9
    out = []
    cv = rrect(W, H, 0.8, 3)
    for z, tex in ((0, 'leather_s'), (T - 0.32, 'leather')):
        out.append(slab(cv, 0.32, 0.09, tex, 'Food', ang=50, uvbox=(-W / 2, -H / 2, W / 2, H / 2), sidetex='leather_s', back='leather_s', gloss=0.45, gp=24, sss=0, grp='cover'))
        out[-1].move(0, 0, z)
    out.append(rbox(W - 0.9, H - 0.7, T - 0.55, 0.1, 'pages', 'Pale', 1, 30, gloss=0).move(-0.05, 0, T / 2))
    # 书脊
    t = np.linspace(-math.pi / 2, math.pi / 2, seg(6) + 1)
    P = np.stack([np.stack([-W / 2 + 0.25 - 0.55 * np.cos(t), np.full_like(t, y), T / 2 + T / 2 * np.sin(t)], 1) for y in (-H / 2, H / 2)], 1)
    UV = np.stack([np.stack([np.full_like(t, u), (t + math.pi / 2) / math.pi], 1) for u in (0, 1)], 1)
    sp = sheet(P, UV, 0.28, 'leather_s', 'Food', 60, gloss=0.45, gp=24, sss=0, grp='cover')
    if volume(sp) < 0:
        sp.flip()
    out.append(sp)
    # 包角
    for sx, sy in ((1, 1), (1, -1)):
        k = 2.0
        o = fillet([(W / 2 - k, H / 2 * 1.0 + 0.05), (W / 2 + 0.05, H / 2 + 0.05), (W / 2 + 0.05, H / 2 - k)], [0, 0.7, 0], 3)
        for z, th in ((T - 0.06, 0.14), (-0.02, 0.10)):
            g = slab(o * [1, sy] if sy > 0 else (o * [1, sy])[::-1], th, 0.04, 'gold', 'Gold', ang=40)
            out.append(g.move(0, 0, z))
    # 索引贴
    for i in range(4):
        out.append(rbox(1.7, 1.7, 0.08, 0.02, 'tab%d' % i, 'Pale', 1, 30).move(W / 2 + 0.05, 5.8 - i * 2.2, T * 0.66 - i * 0.22))
    # 扣带
    sx = 4.75
    o = [(-H / 2 - 0.02, 0.0), (-H / 2 - 0.02, T + 0.06)]
    st = rbox(1.9, H + 0.10, 0.20, 0.06, 'leather_s', 'Food', 1, 40, gloss=0.6, gp=24, sss=0)
    out.append(st.move(sx, 0, T + 0.12))
    for s in (-1, 1):
        out.append(rbox(1.9, 0.18, T + 0.2, 0.06, 'leather_s', 'Food', 1, 40, gloss=0.6, sss=0).move(sx, s * (H / 2 + 0.07), T / 2 + 0.1))
    out.append(lathe([(0.72, 0), (0.70, 0.18), (0.50, 0.30), (0.30, 0.26), (0, 0.28)], 14, 'gold', 'Gold', 50).move(sx, 0.4, T + 0.22))
    out.append(tube_ring(0.98, 0.12, 14, 5, 'gold', 'Gold').move(sx, 0.4, T + 0.24))
    # 书签带
    rb = ribbon(spline([(-2.2, -H / 2 + 0.6, T - 0.45), (-2.3, -H / 2 - 0.6, T - 0.75), (-2.7, -H / 2 - 1.8, 0.7), (-2.4, -H / 2 - 3.2, 0.10)], 8), 0.85, 0.06, 'ribbon_r', 'Pale', up=(0, 0, 1))
    out.append(rb)
    # 笔插
    for p in (lathe([(0, 0), (0.38, 0.02), (0.44, 0.3), (0.44, 11.6), (0.34, 12.0), (0, 12.05)], 11, 'ink', 'Ware', 50, gloss=1), lathe([(0.455, 7.9), (0.47, 8.0), (0.47, 8.4), (0.455, 8.5)], 11, 'gold', 'Gold', 40),
              rbox(0.2, 0.14, 3.0, 0.05, 'gold', 'Gold', 1).move(0.0, 0.52, 10.0)):
        out.append(p.rot('x', 90).move(W / 2 + 0.55, 6.6, T + 0.10))
    out.append(rbox(1.35, 1.5, 0.16, 0.05, 'leather_s', 'Food', 1, 40, sss=0).move(W / 2 + 0.15, -1.6, T + 0.62))
    out.append(rbox(0.16, 1.5, 0.9, 0.05, 'leather_s', 'Food', 1, 40, sss=0).move(W / 2 + 1.05, -1.6, T + 0.18))
    out.append(rbox(1.35, 1.5, 0.16, 0.05, 'leather_s', 'Food', 1, 40, sss=0).move(W / 2 + 0.15, -1.6, T - 0.36))
    return out


# ---------------------------------------------------------------- 白玫瑰

@tile('rose', 64, 128)
def _(c):
    # v：0 花瓣外侧的根，0.5 瓣边，1 花瓣里侧的根
    c.grad([(0, '#D5D6BC'), (0.10, '#E4DFD2'), (0.24, '#F6F1EC'), (0.40, '#FFFFFF'), (0.60, '#FFFFFF'), (0.74, '#F3EAF1'), (0.86, '#D9CCDC'), (1, '#B9B2BE')])
    for i in range(6):
        c.line([(7 + i * 10, 12), (7 + i * 10 + (i - 2.5) * 0.8, 56)], '#E6DDE4', 1.1, 0.6, taper=(0.1, 0.8))


@tile('rose_core', 48, 48)
def _(c):
    c.grad([(0, '#FFFFFF'), (0.5, '#FBF3E4'), (1, '#E6DAC4')])


def rose(r, seed, n=(2, 3, 4, 5), m=4):
    """一朵玫瑰：花心一卷，外面几层花瓣，每一瓣一头压在前一瓣外面、另一头藏进后一瓣里。"""
    g = rng(seed)
    fx = dict(gloss=0.08, sss=0.3, noao=1, cast=0, ink=(0.50, 0.40, 0.58))
    out = [lathe([(0.19 * r, 0.30 * r), (0.22 * r, 0.62 * r), (0.15 * r, 0.80 * r), (0.09 * r, 0.72 * r), (0, 0.60 * r)], 8, 'rose_core', 'Pale', 90,
                 rmul=lambda th, z: 1 + 0.16 * np.sin(th * 2 + z * 2.2 / r), vs=[0.8, 0.3, 0, 0.5, 1], **fx)]
    # 每层：半径、瓣边高、瓣边外翻
    spec = [(0.35, 0.76, 0.05), (0.55, 0.64, 0.12), (0.78, 0.42, 0.22), (1.0, 0.10, 0.27)]
    prev = (0.20, 0.72)
    a0 = g.uniform(0, 6.28)
    for k, (rad, top, flare) in enumerate(spec):
        a0 += 0.9 + g.uniform(-0.2, 0.2)
        for i in range(n[k]):
            span = 2 * math.pi / n[k] * 1.34
            u = np.linspace(0, 1, seg(m) + 1)
            th = a0 + i * 2 * math.pi / n[k] + (u - 0.5) * span
            w = np.sin(math.pi * (0.03 + 0.94 * u)) ** 0.55
            tip = np.exp(-((u - 0.52) / 0.13) ** 2)
            rr = rad * (0.95 + 0.13 * u)
            one = np.ones_like(u)
            rim_r = r * (rr + flare * w + 0.05 * tip)
            rim_z = r * (top - (0.15 + 0.05 * k) * (1 - w) + (0.05 - 0.035 * k) * tip) + g.uniform(-0.03, 0.03) * r
            pr = [(r * 0.40 * one, r * -0.52 * one, 0.0)] if k == 3 else []
            pr += [(r * rr * 0.97, r * (top - 0.40) * one, 0.18), (rim_r, rim_z, 0.46), (rim_r - 0.05 * r - 0.05 * r * w, rim_z - 0.02 * r + 0.03 * r * w, 0.60),
                   (r * prev[0] * 0.90 * one, np.minimum(r * (prev[1] - 0.42), rim_z - 0.08 * r), 1.0)]
            P = np.array([np.stack([q * np.cos(th), q * np.sin(th), z], 1) for q, z, _ in pr])
            UV = np.stack([np.stack([u, np.full_like(u, v)], 1) for _, _, v in pr])
            out.append(surf(P, UV, 'rose', 'Pale', 100, grp='p%d_%d_%d' % (seed, k, i), lw=0.85, **fx))
        prev = (rad, top)
    return out


@tile('wrap_out', 256, 192, 'pack')
def _(c):
    c.grad([(0, '#E4FAF1'), (0.5, '#BDEBD8'), (1, '#8FD6BB')])
    for j in range(8):
        for i in range(12):
            x, y = i * 22 + (j % 2) * 11 + 4, 12 + j * 23
            c.oval(x, y, 2.6, 2.6, '#FFFFFF', 0.9)
    c.rect(0, 0, 256, 5, '#FFFFFF')


@tile('wrap_in', 128, 64, 'pack')
def _(c):
    c.grad([(0, '#FFFFFF'), (1, '#E6F2EE')])
    c.rect(0, 0, 128, 3, '#BDEBD8')


@tile('rose_leaf', 96, 48)
def _(c):
    c.grad([(0, '#7CC47A'), (0.48, '#5CAE66'), (0.52, '#3F8F58'), (1, '#357B50')])
    c.line([(0, 24), (96, 24)], '#C4E8A8', 1.8, smooth=False)
    for i in range(6):
        x = 10 + i * 13
        c.line([(x, 24), (x + 12, 7)], '#A9DA95', 1.1, 0.9, False)
        c.line([(x, 24), (x + 12, 41)], '#79BE84', 1.1, 0.9, False)


flat('satin', '#5FD9A0', '#2FA06C', 'pack')


def roseleaf(l, w, bend=0.25, n=5):
    ol = leafshape(l, w, n, 1.4)
    f = lambda p: bend * l * (0.35 * np.sin(np.clip(p[:, 0] / l, 0, 1) * math.pi) - 0.55 * (p[:, 0] / l) ** 2) + 0.12 * np.abs(p[:, 1])
    ex = [(l * t, 0) for t in (0.0001, 0.3, 0.6, 0.9999)][1:3]
    return puff(ol, 0, lambda d, p: f(p) + 0.03, lambda d, p: -f(p) + 0.03, 'rose_leaf', 'Leaf', 60, extra=ex, gloss=0.4)


def bow(tex, s=1.0, mat='Pale', w=1.3, tails=((-1, 5.2), (1, 4.6))):
    """蝴蝶结：两只环、两条尾、中间一个结；中心在原点，朝 -Y。"""
    out = []
    for q in (-1, 1):
        p = spline([(0, 0, 0), (q * 1.5, -0.55, 1.0), (q * 3.2, -0.45, 1.25), (q * 3.5, 0.0, 0.15), (q * 2.2, 0.20, -0.45), (0, 0.05, -0.05)], 8)
        out.append(ribbon(p * s, w * s * np.interp(np.linspace(0, 1, len(p)), [0, 0.3, 0.7, 1], [0.5, 1.1, 1.1, 0.5]), 0.07 * s, tex, mat, up=(0, 0.35, 1), ang=60, gloss=0.6))
    for q, l in tails:
        p = spline([(0, 0.02, 0), (q * 0.9, -0.55, -1.4), (q * 1.5, -0.25, -3.0), (q * 2.1, -0.75, -l)], 4)
        out.append(ribbon(p * s, w * s * 0.85, 0.07 * s, tex, mat, up=(0, -1, 0.05), ang=60, gloss=0.6))
    out.append(ball(0.62 * s, 0.45 * s, 0.66 * s, 7, 4, tex, mat, 180, gloss=0.6))
    return out


@item('white_roses', '白玫瑰', '礼物', yaw=-10, pitch=30, tilt=[('y', 20)], fill=0.86)
def white_roses():
    out = []
    zt = 8.2
    # 外层包装纸：上口散成尖角
    n = 24

    def cone(off, k0):
        def fn(u, v):
            a = u * 2 * math.pi
            r = np.interp(v, [0, 0.30, 0.36, 0.62, 1.0], [3.4, 2.05, 2.05, 5.6, 8.75]) + off
            pl = 1 + (0.035 + 0.03 * v) * np.sin(a * 12)
            z = np.interp(v, [0, 0.30, 0.36, 1.0], [0, zt - 0.7, zt + 0.5, 19.3])
            z = z + np.where(v > 0.99, 1.6 * np.abs(np.sin(a * 2 + 0.6)) ** 1.5 + 0.5 * np.sin(a * 3 + 1), 0) + np.where((v > 0.36) & (v < 0.99), 0.2 * np.sin(a * 3), 0)
            r = r * pl + np.where(v > 0.99, 0.55 * np.abs(np.sin(a * 2 + 0.6)), 0)
            return np.stack([r * np.cos(a), r * np.sin(a), z], -1)
        return fn
    vv = np.array([0, 0.30, 0.36, 0.62, 1.0])
    vv = np.unique(np.concatenate([vv, np.linspace(0.36, 1, seg(2) + 1)])) if seg(2) > 2 else vv
    u = np.linspace(0, 1, seg(n) + 1)
    U, V = np.meshgrid(u, vv)
    out.append(surf(cone(0, 0)(U, V), np.stack([U, V], -1), 'wrap_out', 'Pale', 50, grp='wrap', gloss=0.1, cast=0))
    vi = vv[vv >= 0.6]
    U2, V2 = np.meshgrid(u, vi)
    out.append(surf(cone(-0.10, 0)(U2, V2), np.stack([U2, V2], -1), 'wrap_in', 'Pale', 50, flip=True, grp='wrap', gloss=0, cast=0))
    ed = cone(0, 0)(u, np.ones_like(u)), cone(-0.10, 0)(u, np.ones_like(u))
    out.append(surf(np.stack(ed), np.stack([np.stack([u, np.full_like(u, 0.98)], 1)] * 2), 'wrap_in', 'Pale', 30, grp='wrap'))
    b = cone(0, 0)(u[:-1], np.zeros(len(u) - 1))
    out.append(fan(b[::-1], 'leaf_d', 'Leaf'))
    # 花
    spots = [(0, 0, 22.7, 4, -90)] + [(4.6 * math.cos(a), 4.6 * math.sin(a), 20.9 + (0.45 if i % 2 else 0), 25, math.degrees(a)) for i, a in enumerate(np.radians([-92, -32, 28, 90, 150, 210]))]
    for i, (x, y, z, t, d) in enumerate(spots):
        for p in rose(3.15 if i == 0 else 2.95, 11 + i, (2, 3, 3, 4), 3):
            out.append(p.rot('y', t).rot('z', d).move(x, y, z))
    # 花下面托着的叶子
    for d, l, z in ((-62, 5.4, 18.4), (-4, 5.2, 18.6), (58, 5.0, 18.4), (120, 5.0, 18.4), (182, 5.2, 18.6), (240, 5.4, 18.4)):
        out.append(roseleaf(l, 2.7, 0.22, 3).rot('x', 10).rot('y', -50).move(4.1, 0, 0).rot('z', d).move(0, 0, z))
    # 缎带
    out.append(lathe([(2.28, zt - 0.75), (2.42, zt - 0.65), (2.42, zt + 0.45), (2.30, zt + 0.55)], 18, 'satin', 'Pale', 60, gloss=0.6))
    for p in bow('satin', 1.35):
        out.append(p.rot('z', -10).move(0.45, -2.65, zt))
    return out


# ---------------------------------------------------------------- 枕头

@tile('pillow_top', 360, 240, 'pack')
def _(c):
    c.grad([(0, '#D7ECFF'), (1, '#A9D2F7')], 'd')
    for i in range(-2, 16):
        x = i * 30
        c.poly([(x, 240), (x + 13, 240), (x + 73, 0), (x + 60, 0)], '#FFFFFF', 0.30)
    c.oval(180, 128, 118, 78, '#FFFFFF', 0.75)
    whale2d(c, 166, 138, 80, '#5E9BEA', '#FFFFFF', None, lines='#BBD9F5', fin='#4A84D6', blush='#FFB3C6')
    c.ring(116, 135, 9, '#22305C', 3.6, 1, 10, 170)
    c.text(74, 106, 'Z', 30, '#4A78D4', 'black', rot=10)
    c.text(52, 80, 'z', 25, '#6E9BE6', 'black', rot=6)
    c.text(40, 58, 'z', 18, '#8FB6F0', 'black')
    c.text(180, 207, '五点叫我', 22, '#3A5AA8', 'cute')
    # 四角往里收的褶子
    for sx in (0, 1):
        for sy in (0, 1):
            for a0, l in ((14, 62), (30, 88), (47, 74), (64, 52)):
                q = math.radians(a0)
                X = lambda k, w: ((sx * 360) + (1 - 2 * sx) * (6 + l * k * math.cos(q) + w), (sy * 240) + (1 - 2 * sy) * (6 + l * k * math.sin(q) - w))
                c.line([X(0.12, 0), X(0.55, 2.5), X(1.0, -1)], '#7FB2E6', 3.6, 0.75, taper=(0.15, 0.8))
                c.line([X(0.16, 3), X(0.55, 5.5), X(0.9, 3)], '#FFFFFF', 2.4, 0.7, taper=(0.15, 0.8))
    for x, y, r in ((40, 48, 7), (322, 196, 8), (60, 196, 6), (318, 96, 5), (110, 36, 5)):
        c.star(x, y, r, r * 0.45, 5, '#FFE08A')


@tile('pillow_back', 64, 48, 'pack')
def _(c):
    c.grad([(0, '#CDE6FD'), (1, '#8FBFEF')])


@item('pillow', '枕头', '礼物', yaw=-14, pitch=28, page='pack', tilt=[('x', 16)], fill=0.88)
def pillow():
    W, H = 46, 31
    t = np.linspace(-1, 1, seg(11) + 1)[:-1]
    cx, cy = 0.105, 0.085
    side = lambda q, k: 1 - k * (1 - np.abs(q) ** 2.2)
    ol = np.vstack([np.stack([t, -side(t, cy)], 1), np.stack([side(t, cx), t], 1), np.stack([-t, side(t, cy)], 1), np.stack([-side(t, cx), -t], 1)]) * [W / 2, H / 2]
    ol = fillet(ol, [1.6 if abs(abs(x) - W / 2) < 0.01 and abs(abs(y) - H / 2) < 0.01 else 0 for x, y in ol], 3, True)

    def h(d, p, top):
        u, v = np.abs(p[:, 0]) / (W / 2), np.abs(p[:, 1]) / (H / 2)
        b = np.clip(1 - u ** 2.2, 0, 1) ** 0.66 * np.clip(1 - v ** 2.2, 0, 1) ** 0.66 * np.clip(d / 1.2, 0, 1) ** 0.4
        ang = np.arctan2(p[:, 1], p[:, 0])
        cr = np.clip(u * v * 1.35, 0, 1) ** 1.2
        fold = 1.0 * np.sin(ang * 30) * cr * np.clip(d / 1.6, 0, 1) * (1 - np.clip(d / 11, 0, 1))
        dent = -1.1 * np.exp(-((p[:, 0] - 3) / 11) ** 2 - ((p[:, 1] - 1) / 7) ** 2) if top else 0
        return (11.0 if top else 4.0) * b + fold + dent * (1 if top else 0)
    body = puff(ol, 2.35, lambda d, p: h(d, p, True), lambda d, p: h(d, p, False), 'pillow_top', 'Pale', 180, uvbox=(-W / 2, -H / 2, W / 2, H / 2), backtex='pillow_back', gloss=0.08, grp='pil')
    out = [body]
    P = np.c_[np.vstack([ol, ol[:1]]), np.zeros(len(ol) + 1)]
    out.append(sweep(P, 0.55, 6, 'band_w', 'Pale', 180, None, up=(0, 0, 1), gloss=0.1))
    # 小标签
    out.append(rbox(3.0, 2.2, 0.14, 0.03, 'pil_tag', 'Pale', 1, 30, faces=dict(top='pil_tag')).move(22.75, -7.5, 0))
    return out


@tile('pil_tag', 72, 52, 'pack')
def _(c):
    c.fill('#FFFFFF')
    c.rect(0, 0, 72, 52, None, 0, line='#4A78D4', lw=2)
    c.text(38, 26, '深睡', 24, '#3A5AA8', 'cute')
