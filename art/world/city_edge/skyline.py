"""东北、东南两片新城天际线，镜原塔，码头，以及四周的远山。"""
from kit import *

KIND = ('slab', 'step', 'cham', 'round', 'taper', 'wedge', 'twin', 'crown', 'fin', 'notch')
SIGNS = {3: 'sky0', 7: 'sky1', 15: 'sky2', 22: 'sky3'}

# 东南：中心 (620,-760)。s = 从城里看过去往左（东北）为正的横向，t = 纵深。前几栋是主角，其余错落填。
SE = [  # s, t, 宽, 深, 高, 形, 立面
    (92, 34, 34, 28, 166, 'taper', 0), (150, -18, 32, 30, 142, 'step', 9), (-74, 30, 30, 28, 134, 'crown', 5), (208, 40, 36, 28, 152, 'fin', 2),
    (52, -58, 30, 24, 96, 'round', 3), (-128, -12, 34, 26, 112, 'twin', 10), (268, -8, 30, 28, 121, 'cham', 12), (120, -86, 28, 24, 78, 'slab', 6),
    (-178, 40, 28, 28, 92, 'notch', 1), (312, 52, 34, 28, 104, 'wedge', 14), (-52, -72, 28, 22, 66, 'cham', 11), (196, -76, 34, 24, 88, 'notch', 8),
    (30, 96, 32, 30, 124, 'slab', 7), (-22, 118, 30, 28, 108, 'round', 13), (142, 92, 30, 30, 118, 'cham', 4), (256, 104, 34, 28, 98, 'slab', 15),
    (358, -20, 30, 26, 82, 'step', 0), (404, 40, 32, 28, 70, 'round', 5), (-226, -30, 30, 24, 72, 'slab', 2), (-268, 34, 26, 26, 58, 'fin', 9),
    (240, -110, 28, 22, 58, 'round', 12), (330, -90, 30, 24, 62, 'crown', 10), (78, 158, 30, 28, 96, 'step', 3), (188, 160, 30, 28, 90, 'twin', 6),
    (-110, 104, 30, 28, 84, 'wedge', 14), (300, 150, 30, 26, 76, 'cham', 1), (446, -40, 28, 24, 52, 'notch', 11), (-172, -84, 28, 22, 48, 'wedge', 7),
]
# 东北：中心 (750,520)，矮一档
NE = [
    (0, 0, 34, 30, 138, 'crown', 4), (52, 26, 30, 28, 112, 'taper', 9), (-56, 14, 32, 26, 118, 'twin', 0), (104, -14, 32, 28, 88, 'round', 12),
    (-112, -8, 30, 28, 96, 'step', 6), (-22, -62, 30, 24, 74, 'cham', 2), (40, -52, 28, 24, 66, 'slab', 10), (152, 32, 32, 26, 78, 'notch', 14),
    (-166, 24, 30, 28, 82, 'wedge', 3), (-84, -70, 28, 22, 56, 'round', 8), (86, 80, 32, 28, 92, 'slab', 5), (-30, 78, 30, 30, 102, 'fin', 13),
    (204, -6, 28, 26, 58, 'cham', 11), (-218, -10, 28, 26, 62, 'slab', 1), (128, -74, 28, 22, 50, 'fin', 7), (-150, -84, 30, 22, 48, 'crown', 15),
    (-264, 40, 28, 26, 52, 'round', 2), (250, 40, 30, 26, 50, 'step', 9),
]
TOWER = (600.0, -760.0)


def cluster(c, tab, r, seed, axis):
    """axis：从城里指向这片的单位向量。返回各楼的 (G, 位置, 朝向)。"""
    ax = np.array(axis, float)
    ax /= np.linalg.norm(ax)
    lf = np.array((-ax[1], ax[0]))
    yaw = math.degrees(math.atan2(-ax[0], -ax[1]))
    g = []
    for i, (s, t, w, d, H, k, sk) in enumerate(tab):
        H = H * .87 if H > 70 else H                         # 给镜原塔让出高度
        x, y = np.array(c) + lf * s + ax * t
        sg = SIGNS.get(i + seed % 7) if H > 60 else None
        g.append(skyscraper(seed + i, w, d, H, k, sk, 4, sg).place(x, y, 0, yaw + r.uniform(-16, 16)))
    return g


def se_land():
    """东南新城的地块和码头。"""
    r = rng(1300)
    poly = [(311.2, -262), (316, -306), (448, -328), (494, -346), (520, -380), (505, -470), (466, -560), (428, -650), (392, -740), (376, -850), (372, -960), (440, -1060), (640, -1110), (900, -1160), (1700, -1250), (1900, -262)]
    g = [polycap([(x, y, 1.2) for x, y in poly], P('conc', 3))]
    p = np.array(poly[:-2], float)
    A = [((*p[i], -4), (*p[i + 1], -4), (*p[i + 1], 1.2), (*p[i], 1.2)) for i in range(len(p) - 1)]
    g.append(quads(A, P('seawall_d', 3), (.8, 1)))           # 地块逆时针走一圈，岸壁朝外
    g.append(quads([((1900, -262, -1), (311.2, -262, -1), (311.2, -262, 1.2), (1900, -262, 1.2))], P('seawall_d', 3), (.8, 1)))   # 地块比对岸高 1.2 米，朝城里这面是防汛墙
    # 码头：三台岸桥、箱堆、仓库
    for i, (x, y) in enumerate(((512, -384), (509, -432), (494, -482))):
        g.append(gantry_crane(3, ('vermilion', 'vermilion', 'blue')[i], 44).rotz((8, 14, 24)[i] * -1).move(x + 6, y, 1.2))
    for i in range(26):
        x, y = r.uniform(545, 620), r.uniform(-500, -330)
        k = int(r.integers(1, 4))
        g.append(box(x, x + 12, y, y + 5, 1.2, 1.2 + 2.6 * k, P(('cont_a', 'cont_b', 'cont_c', 'cont_d', 'cont_e')[int(r.integers(5))], 3), 'nwt'))
    for x, y, w, d, hh in ((345, -290, 26, 16, 9), (385, -296, 30, 16, 8), (430, -312, 24, 18, 10), (560, -545, 40, 26, 14), (500, -600, 34, 24, 12)):
        g += [box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, 1.2, hh, P('bluegrey', 3), 'snwe'), roof_gable(w, d, hh, 14, .6, S('corr', True), P('steel', 3), 'x', None, 2).move(x, y, 0), gable_wall(w, d, hh, 14, P('bluegrey', 3)).move(x, y, 0)]
        for k in range(int(w // 8)):
            g.append(quads([((x - w / 2 + 4 + k * 8 + 2.4, y + d / 2 + .08, 1.6), (x - w / 2 + 4 + k * 8 - 2.4, y + d / 2 + .08, 1.6), (x - w / 2 + 4 + k * 8 - 2.4, y + d / 2 + .08, 6.4), (x - w / 2 + 4 + k * 8 + 2.4, y + d / 2 + .08, 6.4))], P('steel_d', 3)))
    # 会展中心：三道波浪屋顶
    cx, cy = 520.0, -690.0
    t = np.linspace(0, 1, 15)
    for i in range(3):
        y0 = cy + 34 - i * 30
        z = 10 + 9 * np.sin(t * math.pi * 1.0 + .25) + 3 * np.sin(t * 9)
        x = cx - 46 + 92 * t
        a = np.column_stack([x, np.full(15, y0), z])
        b = np.column_stack([x, np.full(15, y0 - 28.0), z - 2.5])
        e = grid(np.stack([b, a], 1), P('white_m', 3))
        g.append(e if e.N[0, 0, 2] > 0 else e.flip())
        f = grid(np.stack([a - (0, 0, 1.2), a], 1), P('steel', 3), smooth=False)
        g.append(f if f.N[0, 0, 1] > 0 else f.flip())
        w_ = np.column_stack([x, np.full(15, y0 - 2.0), np.full(15, 1.2)])
        e = grid(np.stack([w_, np.column_stack([x, np.full(15, y0 - 2.0), z - 1.0])], 1), Wn('band', 0, True), smooth=False)
        g.append(e if e.N[0, 0, 1] > 0 else e.flip())
    e = quads([((cx - 47, cy + 34, 1.2), (cx - 47, cy - 54, 1.2), (cx - 47, cy - 54, 13), (cx - 47, cy + 34, 13))], P('glass', 3))
    g.append(e if e.N[0, 0, 0] < 0 else e.flip())
    return join(g)


def infill(r):
    """新城周边的中层楼、江边绿带。"""
    g = []
    for i in range(46):
        if i < 26:
            x, y = r.uniform(395, 1000), r.uniform(-1010, -330)
            if x < 540 + max(0, (-560 - y)) * -.1 or math.hypot(x - 600, y + 760) < 62:
                x = r.uniform(640, 1000)
        else:
            x, y = r.uniform(620, 1040), r.uniform(300, 700)
        w, d, H = r.uniform(18, 34), r.uniform(16, 26), r.uniform(22, 48)
        g.append(tower_lo(1500 + i, w, d, H, int(r.integers(16)), 3 if math.hypot(x, y) < 800 else 4).place(x, y, 0, r.uniform(0, 360)))
    return join(g)


def mountains():
    """远山三圈：林山后面第一圈还看得出山褶，外两圈只剩淡蓝剪影。海的方向（175–212 度）留空；北和西更高，压得住近山。"""
    out = []
    F1, F2, F3 = Mt('far1', 900, 'M_ridge'), Mt('far2', 1200, 'M_ridge'), Mt('far3', 1600, 'M_ridge')
    e, _ = ridge((62, 74, 86, 98, 112, 126), (60, 92, 120, 104, 88, 40), 1330, 260, 41, F1, step=.9)
    w, _ = ridge((-128, -112, -96, -76, -52, -28, -8, 12, 34, 52, 66), (60, 130, 186, 226, 262, 268, 276, 236, 172, 120, 50), 1300, 300, 42, F1, step=.9)
    out += [e, w]
    e, _ = ridge((56, 70, 84, 98, 112, 126, 138, 150, 160, 168), (180, 226, 250, 214, 236, 262, 214, 176, 112, 30), 1780, 320, 43, F2, step=1.0)
    w, _ = ridge((-140, -124, -104, -84, -62, -40, -18, 4, 24, 44, 60), (50, 160, 268, 330, 372, 398, 410, 380, 316, 240, 180), 1750, 340, 44, F2, step=1.0)
    out += [e, w]
    # 第三圈最淡；西北有一座独峰
    a, _ = ridge((-152, -140, -120, -96, -72, -56, -48, -40, -26, 0, 30, 60, 90, 120, 140, 156), (30, 130, 250, 400, 470, 560, 700, 590, 500, 540, 440, 340, 320, 340, 270, 90), 2250, 360, 45, F3, step=1.25, amp=.30, fr=14)
    out.append(a)
    return join(out)


def build():
    r = rng(1200)
    O = {}
    se = cluster((620, -760), [q for q in SE], r, 1210, (600, -970))
    ne = cluster((750, 520), NE, r, 1250, (750, 310))
    O['Skyline_SE'] = join(se + [mirror_tower(3).place(*TOWER, 0, 320)])
    O['Skyline_NE'] = join(ne)
    O['Skyline_ground'] = join([se_land(), infill(r)])
    O['Mountains'] = mountains()
    return O, {}
