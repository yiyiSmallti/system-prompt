"""把院子封起来：相邻房子之间的围墙，以及走得到/走不到的栅格检查。"""
import math
import numpy as np
import plan as PL

LV0 = ['west', 'south', 'cross', 'inner', 'lamp', 'bath', 'nw', 'bankN', 'bankE']           # 街面高度的巷子
LV = {PL.H0: LV0, PL.H1: ['half'], PL.H2: ['hillW', 'hillS', 'stairE']}


def nearest(poly, p):
    """多边形边上离 p 最近的点。"""
    a = np.asarray(poly, float); b = np.roll(a, -1, 0); d = b - a; t = np.clip(((p - a) * d).sum(1) / (d ** 2).sum(1), 0, 1); q = a + d * t[:, None]; L = np.linalg.norm(q - p, axis=1); k = int(L.argmin()); return q[k], float(L[k])


def blocked(p, q, h, pad=-.05):
    """线段是否横在路上。"""
    s = p + (q - p) * np.linspace(.04, .96, 13)[:, None]
    for n in LV[h] if h in LV else []:
        L = PL.LANES[n]
        if (np.abs(L.project(s)[1]) < L.w / 2 + pad).any(): return True
    if h == PL.H0: return bool((np.abs(PL.MAIN.project(s)[1]) < 2.8 + pad).any() or PL.inside(PL.PLAZA, s).any() or (np.abs(PL.CANAL.project(s)[1]) < 1.9).any())
    return False


# 自动找不到的几处，手工补：(起点, 终点, 高度层)，外侧（街面）在行进方向右手边
_a, _b, _c = PL.H0, PL.H1, PL.H2
CHAINS = [  # (高度层, 样式, 折线)
    (_a, 'plaster', [(8.6, 47.5), (15.0, 47.1)]),                                              # 内巷北口
    (_a, 'bamboo', [(14.0, 42.5), (4.7, 42.9)]),                                               # 内巷南侧，猫院北墙
    (_a, 'brick', [(-61.0, 47.0), (-60.6, 53.4), (-56.8, 58.0), (-51.2, 60.0)]), (_a, 'bamboo', [(-51.2, 60.0), (-46.0, 59.2), (-41.6, 56.9), (-38.2, 55.7)]),   # 西北弯道外侧
    (_a, 'plaster', [(-72.55, 3.6), (-64.0, 6.9)]),                                            # 西口北侧
    (_a, 'plaster', [(-51.5, 49.4), (-53.0, 50.4), (-55.6, 47.6), (-55.9, 41.7)]),             # 水道源头
    (_a, 'plaster', [(-25.0, 12.1), (-20.3, 13.5)]),                                           # 西巷尽头
    (_a, 'bamboo', [(-18.4, 26.9), (-14.2, 23.0)]),                                            # 拉面馆后院
    (_a, 'brick', [(-7.5, 33.1), (-9.2, 34.7), (-13.2, 36.2), (-18.4, 37.7), (-22.6, 39.2)]),  # 西北巷南侧
    (_a, 'plaster', [(43.0, 3.6), (40.8, 13.0)]),                                              # 内巷西侧
    (_a, 'bamboo', [(29.2, -19.7), (29.0, -22.6)]),                                            # 澡堂后院
    (_a, 'brick', [(48.2, -43.7), (52.2, -40.6), (54.7, -36.2)]),
    (_a, 'plaster', [(38.5, -58.8), (36.8, -61.6), (34.1, -62.2)]),                            # 水道尽头
    (_a, 'brick', [(16.4, -39.2), (11.8, -41.7)]),
    (_c, 'bamboo', [(-31.4, -34.4), (-26.3, -36.0)]),
    (_c, 'plaster', [(-62.7, -29.9), (-67.6, -29.9), (-67.6, -25.4), (-65.4, -25.4)]), (_c, 'brick', [(-52.7, -25.4), (-47.2, -23.2)]),
    (_c, 'plaster', [(-24.4, -72.3), (-24.4, -61.0)]),
]
EXTRA = [(p, q, h, k) for h, k, P_ in CHAINS for p, q in zip(P_[:-1], P_[1:])]
YARD = (14.5, 33.5)                                              # 猫院：从灯巷进，猫道从这里上房


def walls(U, reach=4.6):
    """返回 [(p, q, h, n)]：p、q 端点，n 朝街的方向。"""
    R_ = [PL.rect(*c, w, d, y) for _, c, w, d, y, _ in U]; out = []; seen = []
    for i, (id, c, w, d, y, h) in enumerate(U):
        a = math.radians(y); n = np.array([math.sin(a), math.cos(a)]); r = R_[i]
        for k, kk in ((0, 3), (1, 2)):
            p = r[k] - n * .40; best = (9e9, None, -1)
            for j in range(len(U)):
                if j == i or U[j][5] != h: continue
                q, L = nearest(R_[j], p)
                if L < best[0]: best = (L, q, j)
            L, q, j = best
            if j < 0 or L > reach or L < .03 or blocked(p, q, h): continue
            m = (p + q) / 2; key = (min(i, j), max(i, j))
            if any(s[0] == key and np.linalg.norm(s[1] - m) < 2.2 for s in seen): continue
            seen.append((key, m)); out.append((p, q, h, n))
    out = [(p, q, h, n, None) for p, q, h, n in out if not (h == _a and np.linalg.norm((p + q) / 2 - np.array([22.0, 23.3])) < 1.6)]          # 猫院的入口留着
    for p, q, h, k in EXTRA: p, q = np.array(p, float), np.array(q, float); d = q - p; out.append((p, q, h, np.array([d[1], -d[0]]) / np.linalg.norm(d), k))
    return out


def raster(U, W_, cell=.25, extra=()):
    """街面层的栅格：0 可走 1 房子 2 墙 3 水 4 山。"""
    n = int(146 / cell); ax = -73 + (np.arange(n) + .5) * cell; X, Y = np.meshgrid(ax, ax); Q = np.column_stack([X.ravel(), Y.ravel()]); m = np.zeros(len(Q), np.uint8)
    m[PL.inside(PL.HILL, Q)] = 4
    wet = PL.inside(PL.CANAL.poly(2.0, 2.0), Q); b = Q - PL.B0; bs = np.abs(b @ PL.BB) < 1.6; a, e = PL.SLAB; t = (e - a) / np.linalg.norm(e - a); v = Q - a; sl = np.abs(v[:, 0] * t[1] - v[:, 1] * t[0]) < 1.25
    m[wet & ~(bs & (np.abs(b @ PL.AA) < 4.5)) & ~(sl & ((v @ t) > -1) & ((v @ t) < 10.6))] = 3
    for u in U:
        if u[5] == PL.H0: m[PL.inside(PL.rect(*u[1], u[2], u[3], u[4]), Q)] = 1
    for p, q, h, *_ in list(W_) + list(extra):
        if h != PL.H0: continue
        d = q - p; L = max(np.linalg.norm(d), 1e-6); d = d / L; v = Q - p; m[(np.abs(v[:, 0] * d[1] - v[:, 1] * d[0]) < .2) & ((v @ d) > -.12) & ((v @ d) < L + .12) & (m == 0)] = 2
    return m.reshape(n, n), ax


def flood(m, seeds, ax, r=.4, cell=.25):
    """半径 r 的圆能走到的格子。"""
    from scipy import ndimage as nd
    k = int(math.ceil(r / cell)); y, x = np.mgrid[-k:k + 1, -k:k + 1]; free = ~nd.binary_dilation(m > 0, structure=(x ** 2 + y ** 2) * cell ** 2 <= r * r + 1e-6); lab, _ = nd.label(free); keep = set()
    for sx, sy in seeds: v = lab[int((sy + 73) / cell), int((sx + 73) / cell)]; v and keep.add(int(v))
    return np.isin(lab, list(keep)), free


if __name__ == '__main__':
    import sys, town
    from PIL import Image, ImageDraw
    U = town.units(); W_ = walls(U); m, ax = raster(U, W_); f, free = flood(m, [(40, -8.8)], ax); print(len(W_), 'walls', 'reach m2', f.sum() / 16)
    col = np.array([[225, 222, 215], [214, 150, 130], [90, 60, 60], [120, 170, 220], [170, 200, 150]], np.uint8)[m]; col[f] = (col[f] * .45 + np.array([255, 214, 90]) * .55).astype(np.uint8); im = Image.fromarray(col[::-1]).resize((1752, 1752), 0); D = ImageDraw.Draw(im)
    for v in range(-70, 71, 10): p = (v + 73) * 12; D.line([(p, 0), (p, 1752)], fill=(150, 150, 150)); D.line([(0, 1752 - p), (1752, 1752 - p)], fill=(150, 150, 150)); D.text((p + 2, 2), str(v), fill=(0, 0, 0)); D.text((2, 1752 - p + 2), str(v), fill=(0, 0, 0))
    for u in U: c = PL.rect(*u[1], u[2], u[3], u[4]).mean(0); u[5] == PL.H0 and D.text(((c[0] + 73) * 12 - 8, 1752 - (c[1] + 73) * 12 - 6), u[0], fill=(0, 0, 0))
    im.resize((1000, 1000), 1).save(sys.argv[1])
