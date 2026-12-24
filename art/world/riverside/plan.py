"""潜川河堤公园的场地数据：高程函数、道路与水面的距离场、各部件的位置。

坐标一律用 Blender 约定：X 东、Y 北、Z 上，写进 layout.json 时换成 Unity 的 (x, z, y)。
原点是街区中心（世界 (160, 0)）。距离场小于 0 表示在图形里面。
"""
import functools
import math
import numpy as np
from scipy.spatial import cKDTree

# ---------------------------------------------------------------- 主要标高和界线
G0, CREST, PLAT, WATER = 0.12, 4.0, -2.4, -3.0
YB = 73.0                       # 街区边界
X_W = -73.0
X_TOE, X_CW, X_CE, X_PL = 14.0, 33.0, 47.0, 66.0   # 西坡脚、堤顶西缘、堤顶东缘、东坡脚
X_EDGE, X_END = 85.4, 88.0      # 亲水平台外沿、河岸终点
Y_RAMP, Y_TERR = 45.0, 61.5     # 堤顶开始放坡的位置、南北端平台的挡墙线
PATH_X = (37.4, 39.6, 42.6)     # 自行车道西缘、分道线、步道东缘

LIGHT = (28.6, 0.0)             # 灯塔
BAST_C, BAST_R = (29.0, 0.0), 8.6     # 圆台
PLAZA_Y = 14.0                  # 堤顶广场半宽
STAIR_W = dict(x0=17.0, x1=29.0, y0=9.7, y1=13.6)            # 西侧双跑台阶（另一侧镜像）
STEPS_E = dict(x1=64.7, half=3.2, outer=9.2, rise=6.4 / 42, tread=.32, land=2.0)   # 东侧临河大台阶：42 级，两个歇脚平台
WIFI = (34.6, -8.4)
THEATRE = dict(c=(11.0, -37.0), r0=5.4, dr=1.0, rows=6, rise=0.45, half=math.radians(80))
BASIN = dict(x0=72.0, x1=83.6, y0=18.5, y1=35.0)             # 小船湾
MOUTH = (23.2, 30.2)                                         # 船湾出口
ISLET = (78.4, -36.6)                                        # 芦苇塘里的小滩
STONES_Y = -36.5                                            # 石墩跳桥的轴线
BRIDGE_Y, BRIDGE_X1 = 41.0, 150.0
PERGOLA = dict(x0=-58.0, x1=-34.0, y=13.2)
PERG_LAMP = (-53.7, -46.0, -37.6)       # 长廊里的三盏吊灯，都挂在椽子上
PAVILION = (-31.6, 34.6)
TRUCK = (-10.4, -13.4, 270.0)
TOILET = (-14.6, -55.0, 90.0)
PLAYBOX = dict(c=(-39.0, -26.5), h=(16.0, 11.2), r=6.0)
FITBOX = dict(c=(-52.0, -55.5), h=(8.2, 5.2), r=3.0)

BOARDWALK = [(-41.0, 20.4), (-41.0, 28.6), (-34.8, 32.6), (-34.8, 37.2), (-39.4, 41.6), (-39.4, 51.4)]
PATH_N = [(-1.6, 26.5), (5.0, 29.0), (13.0, 32.8), (22.0, 37.6), (30.0, 42.6), (38.4, 46.6)]
RAMP_S = [(44.3, -12.0), (46.3, -18.0), (50.0, -25.6), (55.0, -36.4), (60.0, -46.4), (64.2, -52.2), (69.4, -54.6)]


def step_x(j):
    """临河大台阶第 j 级（从下往上，1 起）的踢面位置。"""
    S = STEPS_E; j = np.asarray(j); g = np.clip((j - 1) // 15, 0, 2)
    return S['x1'] - (g * (14 * S['tread'] + S['land']) + (j - 1 - 15 * g) * S['tread'])


# ---------------------------------------------------------------- 小函数
def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def roundlin(t, r=.18):
    """0→1 的直坡，两头各用 r 长的圆弧收口。"""
    t = np.clip(np.asarray(t, float), 0, 1)
    k = 1 / (2 * r * (1 - r))
    return np.where(t < r, t * t * k, np.where(t > 1 - r, 1 - (1 - t) ** 2 * k, (t - r / 2) / (1 - r)))


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return lerp(b, a, h) - k * h * (1 - h)


def spline(pts, step=1.0):
    """Catmull-Rom 过点曲线，按弧长均匀取样。"""
    P = np.asarray(pts, float)
    if len(P) == 2:
        n = max(2, int(np.linalg.norm(P[1] - P[0]) / step) + 1)
        return np.linspace(P[0], P[1], n)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [P[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]
    n = max(2, int(round(s[-1] / step)) + 1)
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, out[:, k]) for k in range(out.shape[1])], 1)


_trees = {}


def polyline(x, y, P):
    """点到折线的距离和最近处的弧长（折线按 4 厘米加密后用 KD 树查）。"""
    P = np.asarray(P, float)[:, :2]
    k = P.tobytes()
    if k not in _trees:
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        u = np.linspace(0, L[-1], max(2, int(L[-1] / .04)))
        Q = np.stack([np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1])], 1)
        _trees[k] = cKDTree(Q), u
    t, u = _trees[k]
    x = np.asarray(x, float); y = np.asarray(y, float)
    d, i = t.query(np.stack([x.ravel(), y.ravel()], 1), workers=-1 if x.size > 4000 else 1, distance_upper_bound=9.)
    d = np.minimum(d, 9.); i = np.minimum(i, len(u) - 1)      # 9 米以外只要知道「很远」
    return d.reshape(x.shape), u[i].reshape(x.shape)


def box(x, y, c, h, r=0.):
    qx = np.abs(x - c[0]) - h[0] + r; qy = np.abs(y - c[1]) - h[1] + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def circle(x, y, c, r):
    return np.hypot(x - c[0], y - c[1]) - r


def ellipse(x, y, c, a, b):
    """近似距离，够画岸线用。"""
    u, v = (x - c[0]) / a, (y - c[1]) / b
    k = np.hypot(u, v); g = np.hypot(u / a, v / b)
    return k * (k - 1) / np.maximum(g, 1e-6)


# ---------------------------------------------------------------- 道路
NS = spline([(0, -76), (0, -66), (-1.6, -53), (.8, -37), (.4, -20), (0, 0), (-.6, 16), (-2.2, 33), (-1.2, 50), (0, 64), (0, 76)], 1.0)
LOOP_N = spline([(-62, 0), (-64.5, 14), (-64, 32), (-61, 48), (-52, 58.5), (-36, 61.5), (-18, 59), (-1.2, 52)], 1.0)
LOOP_S = spline([(-62, 0), (-64.5, -14), (-64.5, -30), (-62, -46), (-52, -48.6), (-38, -49.5), (-24, -47), (-10, -45), (0, -42)], 1.0)
PATHN = spline(PATH_N, 1.0)
RAMPS = spline(RAMP_S, 1.0)
PERG_E = spline([(-34, 13.2), (-28.6, 13.0), (-22.6, 11.2)], 1.0)
LINKS = [
    (spline([(-24, 0), (-23.4, 9), (-19.5, 19)], 1.0), 1.25),      # 林荫道 → 荷花池环路
    (spline([(-13.4, 33.6), (-7, 32), (-2, 33)], 1.0), 1.25),      # 荷花池 → 南北路
    (spline([(-41, 0), (-41, 12)], 1.0), 1.5),                     # 林荫道 → 藤架
    (spline([(-41, 12), (-41, 21)], 1.0), 1.2),                    # 藤架 → 木栈桥
    (spline([(-39, 0), (-39, -17)], 1.0), 1.6),                    # 林荫道 → 游乐场
    (spline([(-10, -9), (-17, -17), (-25, -22)], 1.0), 1.5),       # 广场 → 游乐场
    (spline([(-40, -36), (-39, -49.4)], 1.0), 1.3),                # 游乐场 → 南环路
    (spline([(-1, -55), (-10, -55)], 1.0), 2.0),                   # 南北路 → 公厕
    (spline([(0, -37), (9, -37)], 1.0), 1.8),                      # 南北路 → 小剧场
    (spline([(22, -37), (38, -37)], 1.0), 1.1),                    # 小剧场 → 堤顶
    (spline([(38, 41), (47.4, 41)], 1.0), 1.9),                    # 堤顶 → 人行桥头
]


def pond(x, y):
    a = ellipse(x, y, (-44, 33.8), 13.2, 10.2)
    b = ellipse(x, y, (-29, 31.6), 12.2, 8.8)
    c = ellipse(x, y, (-36, 40.5), 10.5, 8.0)
    return smin(smin(a, b, 5), c, 4) + .35 * np.sin(x * .55 + y * .3) * np.cos(y * .47 - x * .2)


def lagoon(x, y):
    """芦苇塘：东边是 2 米宽的石堤，和河面隔开。"""
    a = ellipse(x, y, (77.2, -29.5), 6.0, 7.6)
    b = ellipse(x, y, (77.0, -42.5), 6.4, 8.6)
    f = smin(a, b, 4) + .3 * np.sin(y * .8 + x * .3)
    return np.maximum(f, x - 82.7)


def islet(x, y):
    return ellipse(x, y, ISLET, 3.3, 2.5) + .18 * np.sin(x * 2.1 + y * 1.3)


def lower(x, y):
    """河边低处（平台）的铺装。"""
    k = 1.6
    f = box(x, y, (75.2, 0), (10.3, 12.6), .3)                     # 正中的小广场，顶到大台阶脚下
    f = smin(f, box(x, y, (82.6, 0), (2.9, 80), .1), k)            # 沿河步道
    f = smin(f, box(x, y, (77.4, 26.8), (8.2, 11.6), .8), k)       # 船湾四周
    f = smin(f, polyline(x, y, [(68.6, 0), (68.6, 62)])[0] - 1.35, k)
    f = smin(f, polyline(x, y, [(68.0, 0), (68.0, -62)])[0] - 1.35, k)
    f = smin(f, polyline(x, y, [(82, 53), (68.6, 53)])[0] - 1.2, k)
    f = smin(f, polyline(x, y, [(68.0, STONES_Y), (71.4, STONES_Y)])[0] - .85, .8)             # 去跳桥的小路
    f = smin(f, polyline(x, y, [(82, -55), (68, -55)])[0] - 1.2, k)
    return f


def terrace(x, y):
    """南北端和人行道同高的小平台。"""
    a = np.abs(y)
    f = box(x, a, (76.4, 68), (9.2, 7.2), .4)
    f = smin(f, polyline(x, a, [(47, 71), (68, 71)])[0] - 1.6, 1.2)
    return f


def main_net(x, y):
    """主路：林荫道、南北路、中央广场、灯塔前庭。石板面，砖收边。"""
    k = 2.4
    f = polyline(x, y, NS)[0] - (2.1 + 1.3 * smooth((np.abs(y) - 62) / 8))
    f = smin(f, polyline(x, y, [(-76, 0), (0, 0)])[0] - (3.1 + 1.6 * smooth((-x - 66) / 5)), k)
    f = smin(f, circle(x, y, (0, 0), 11.0), k)
    f = smin(f, box(x, y, (12.2, 0), (7.6, 13.65), .3), k)
    return smin(f, polyline(x, y, [(0, -37), (9, -37)])[0] - 1.8, 1.8)


def minor_net(x, y, f):
    """小路：环路、连接路、上堤小路。整条铺砖。"""
    k = 2.4
    f = smin(f, circle(x, y, (-14.6, -12.2), 6.6), 3.0)
    f = smin(f, polyline(x, y, LOOP_N)[0] - 1.2, k)
    f = smin(f, polyline(x, y, LOOP_S)[0] - 1.2, k)
    f = smin(f, np.abs(pond(x, y) - 3.0) - 1.05, 1.6)
    f = smin(f, box(x, y, (-46, 13.2), (13.6, 2.6), .5), 1.2)
    f = smin(f, polyline(x, y, [(-64.4, 13.2), (-58, 13.2)])[0] - 1.3, 1.6); f = smin(f, polyline(x, y, PERG_E)[0] - 1.2, 1.6)      # 长廊两头接上小路
    f = smin(f, polyline(x, y, PATHN)[0] - 1.2, k)
    for P, w in LINKS[:-2]:
        f = smin(f, polyline(x, y, P)[0] - w, 1.8)
    f = smin(f, circle(x, y, THEATRE['c'], 5.5), 1.2)
    f = smin(f, circle(x, y, (8.2, -37), 5.2), 1.0)                # 舞台四周留一圈走道
    f = smin(f, box(x, y, (-59.4, 4.9), (2.4, 1.5), .4), 1.0)      # 停自行车的小港湾
    return smin(f, box(x, y, (-9.0, -55), (3.2, 5.2), .5), 1.2)


def levee(x, y):
    f = box(x, y, (40.0, 0), (2.6, 80), 0)
    f = np.minimum(f, box(x, y, (38.0, 0), (9.0, PLAZA_Y), 0)); f = np.minimum(f, circle(x, y, BAST_C, BAST_R))
    f = smin(f, polyline(x, y, LINKS[-2][0])[0] - LINKS[-2][1], 1.2)
    return smin(f, polyline(x, y, LINKS[-1][0])[0] - LINKS[-1][1], 1.2)


def paths(x, y, parts=False):
    """全部硬质铺装的距离场。parts=True 时同时返回主路的距离场。"""
    m = main_net(x, y); f = minor_net(x, y, m)
    lev = levee(x, y)
    f = np.minimum(f, smin(np.where(x > 36, 9., f), lev, 1.2))
    f = np.minimum(f, np.where((x > 45) & (np.abs(y) < Y_TERR), polyline(x, y, RAMPS)[0] - 1.25, 9.))
    t = np.where((x > 50) & (np.abs(y) > Y_TERR), terrace(x, y), 9.)
    lo = np.where((x > 60) & (np.abs(y) < Y_TERR), np.maximum(lower(x, y), .5 - lagoon(x, y)), 9.)      # 步道离水边留半米
    f = np.minimum(np.minimum(f, t), lo)
    return (f, np.minimum(np.minimum(m, t), lo), lev) if parts else f


def play(x, y):
    return box(x, y, PLAYBOX['c'], PLAYBOX['h'], PLAYBOX['r'])


def fitness(x, y):
    return box(x, y, FITBOX['c'], FITBOX['h'], FITBOX['r'])


# ---------------------------------------------------------------- 高程
def crest(y):
    return G0 + (CREST - G0) * roundlin((YB - .4 - np.abs(y)) / (YB - .4 - Y_RAMP), .14)


MOUNDS = [(-54, 44, 6, .45), (-13, 45, 6.5, .5), (-55, 22, 5, .28), (-12, 20, 5, .35), (-28, 60, 6, .0),
          (-52, -36, 5, .0), (-18, -34, 6.5, .5), (-28, -60, 7, .55), (-58, -34, 5, .3), (-9, -26, 5, .4),
          (9, 56, 6, .5), (9, -58, 6, .5), (-46, 66, 8, .35), (-46, -67, 8, .3), (7, 40, 5, .3)]


def theatre_polar(x, y):
    dx, dy = x - THEATRE['c'][0], y - THEATRE['c'][1]
    return np.hypot(dx, dy), np.arctan2(dy, dx)


THE_TOP = G0 + THEATRE['rows'] * THEATRE['rise']
THE_OUT = THEATRE['r0'] + THEATRE['rows'] * THEATRE['dr']


def corridor(x, y, z, P, z0, z1, a0, a1, half, k=.56):
    """沿曲线开一条平路：路面取自己的纵坡，两侧按固定坡度挖填，接回原来的坡面 z。"""
    d, s = polyline(x, y, P)
    L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    zc = z0 + (z1 - z0) * roundlin((s / L - a0) / (a1 - a0), .12)
    o = np.maximum(d - half, 0); r = np.minimum(.3, o * .5) + 1e-4
    return np.where(d < 8.5, -smin(-smin(z, zc + k * o, r), -(zc - k * o), r), z)


def in_court(x, y):
    """圆台前和两侧台阶之间：不是坡，要么 0.12 要么 4.0。"""
    return (np.abs(y) < PLAZA_Y - .17) & (x > 4) & (x < X_CE)


def on_top(x, y):
    return (x > X_CE - 18.12) | (np.hypot(x - BAST_C[0], y - BAST_C[1]) < BAST_R)


def height(x, y, fp=None):
    """地面标高。fp 可传入已经算好的 paths 距离场，省得重算。"""
    x = np.asarray(x, float); y = np.asarray(y, float)
    if fp is None:
        fp = paths(x, y)
    c = crest(y); ay = np.abs(y)
    # 公园平地：路边和边界是平的，草地里有小土包
    m = np.zeros(x.shape)
    for mx, my, r, h in MOUNDS:
        if h:
            m = m + h * np.exp(-((x - mx) ** 2 + (y - my) ** 2) / (r * r))
    calm = smooth((np.minimum(fp, np.minimum(play(x, y), fitness(x, y))) - .25) / 3.0)
    calm = calm * smooth((x + YB - .8) / 3) * smooth((YB - .8 - ay) / 3)
    base = G0 + m * calm
    rw = roundlin((x - X_TOE) / (X_CW - X_TOE), .2)
    z = base * (1 - rw) + c * rw
    # 小剧场外圈的土坎
    r, a = theatre_polar(x, y)
    inside = np.abs(a) < THEATRE['half'] + .02
    berm = THE_TOP - np.maximum(r - THE_OUT - 1.4, 0) * math.tan(math.radians(27))
    z = np.where(inside & (r > THE_OUT - .6), np.maximum(z, berm), z)
    # 小剧场顶圈去堤顶的那条路：先平着走到堤坡，不绕下去再爬上来
    d = polyline(x, y, [(22.4, -37.0), (27.2, -37.0)])[0]; z = np.where((x > 20) & (d < 6), np.maximum(z, THE_TOP - .56 * np.maximum(d - 1.45, 0)), z)
    # 荷花池
    fpo = pond(x, y)
    z = np.where(fpo < 0, z - 1.15 * smooth(-fpo / 1.7), z)
    # 北坡上堤的小路
    w = (x > 8) * smooth((36.6 - x) / 1.5)
    z = np.where(x < 38, z * (1 - w) + corridor(x, y, z, PATHN, G0, float(crest(46.6)), .22, 1.0, 1.35) * w, z)
    # 东坡
    re = roundlin((x - X_CE) / (X_PL - X_CE), .14)
    e = c * (1 - re) + PLAT * re
    e = np.where(x > 45, corridor(x, y, e, RAMPS, CREST, PLAT, .215, .97, 1.35), e)
    t = G0 + (c - G0) * (1 - roundlin((x - X_CE) / 9, .25))
    fl = lagoon(x, y)
    e = np.where((fl < 0) & (ay < Y_TERR), PLAT - 1.5 * smooth(-fl / 2.0), e)
    fi = islet(x, y)
    e = np.where(fi < .8, np.maximum(e, WATER - .75 + 1.32 * smooth((.8 - fi) / 1.9)), e)
    e = np.where(ay > Y_TERR, t, e)
    z = np.where(x > X_CE, np.where((x < 47.75) & (ay < 9.6), CREST, e), z)          # 大台阶顶端接平
    court = in_court(x, y)
    return np.where(court, np.where(on_top(x, y), CREST, np.where(x < 14, z, G0)), z)


# ---------------------------------------------------------------- 公共道具（只写 id）和树
@functools.lru_cache(None)
def trees():
    """[(id, x, y, yaw, scale)]，看河和看灯塔的视线上不种。"""
    T = []
    rng = np.random.default_rng(160)

    def put(i, x, y, s=1.):
        T.append((i, float(x), float(y), float(rng.integers(0, 24) * 15), round(float(s * rng.uniform(.93, 1.08)), 2)))
    sak = ['sakura_a', 'sakura_b', 'sakura_c']; grn = ['tree_green_a', 'tree_green_b']
    # 林荫道两侧的樱花，正对灯塔
    for k, (a, b) in enumerate([(-68.4, -68.4), (-56.8, -56.6), (-48.8, -48.2), (-33, -32.2), (-17.6, -24.2)]):
        put(sak[k % 3], a, 6.7 + .3 * (k % 2)); put(sak[(k + 1) % 3], b, -6.8 - .3 * (k % 2))
    # 外圈
    for k, y in enumerate([20, 29, 38.5, 57, 66]):
        put(grn[k % 2], -69.4 + (k % 2) * 1.4, y)
    for k, y in enumerate([-15, -24, -36, -50, -60, -68]):
        put(grn[(k + 1) % 2], -69.2 + (k % 2) * 1.2, y)
    for k, x in enumerate([-58, -47, -37.5, -26, -14, 8.5, 20]):
        put((grn + sak)[k % 5], x, 68.2 - (k % 2) * 1.8)
    for k, x in enumerate([-60, -50, -39.5, -30, -20, 9, 20]):
        put((grn + sak)[(k + 1) % 5], x, -68.0 + (k % 2) * 1.8)
    # 荷花池四周
    for i, x, y in [('willow', -60.6, 24.0), ('willow', -19.0, 43.6), ('willow', -31.0, 17.6), ('tree_green_a', -56.8, 49.5), ('sakura_b', -47.8, 53.6),
                    ('tree_green_b', -28.0, 55.0), ('sakura_a', -9.6, 40.0), ('tree_green_a', -11, 50.4), ('sakura_c', -9.0, 21.5), ('tree_green_b', -15.4, 14.6)]:
        put(i, x, y)
    # 游乐场、公厕、健身区
    for i, x, y in [('tree_green_b', -59.5, -13.5), ('tree_green_a', -59, -31), ('sakura_a', -19.6, -30.5), ('tree_green_b', -52, -42.8), ('tree_green_a', -28, -41.8),
                    ('sakura_c', -9.6, -32), ('tree_green_a', -22.6, -58), ('tree_green_b', -22.4, -51.6), ('sakura_b', -31, -56.5), ('tree_green_a', -40, -58.8),
                    ('tree_green_b', -9, -66.5), ('sakura_a', 6.5, -50.5), ('tree_green_a', 7.5, -22), ('sakura_b', 7.6, 18.6)]:
        put(i, x, y)
    # 西坡：留出看灯塔和看河的窗口
    for i, x, y in [('tree_green_a', 9.5, 45.5), ('sakura_c', 17.5, 50.5), ('tree_green_b', 27, 57), ('sakura_a', 25.5, 24.5), ('sakura_b', 29.5, 31.2),
                    ('tree_green_a', 28, -23.6), ('sakura_c', 28.4, -49.6), ('tree_green_b', 19.5, -57), ('sakura_a', 27.5, -60.5)]:
        put(i, x, y)
    # 堤顶西侧的樱花：灯塔两边 22 米内不种
    for k, y in enumerate([27.5, 53.5, 62.5, -29, -45.5, -55, -64.5]):
        put(sak[(k * 2) % 3], 34.9, y, .95)
    # 亲水平台的垂柳
    for x, y in [(74.6, 14.2 + 32.2), (75.6, 57.4), (73.6, -16.4), (73.2, -51.6), (74.4, -58.4)]:
        put('willow', x, y)
    # 两端平台
    for i, x, y in [('sakura_young', 60.5, 66.4), ('sakura_a', 53, 66.2), ('sakura_young', 58.5, -66.6), ('tree_green_a', 52.4, -66.4)]:
        put(i, x, y)
    # 树干离路边至少 0.7 米：压到路的往外推
    out = []
    for i, x, y, a, sc in T:
        for _ in range(60):
            X = np.array([x, x + .05, x]); Y = np.array([y, y, y + .05])
            f = np.minimum(np.minimum(paths(X, Y), play(X, Y)), fitness(X, Y))
            if f[0] > .75:
                break
            g = np.array([f[1] - f[0], f[2] - f[0]]); g /= np.linalg.norm(g) + 1e-9
            x += .12 * g[0]; y += .12 * g[1]
        out.append((i, round(x, 2), round(y, 2), a, sc))
    return out


def picture(w=560, h=520, view=(-73, 88, -73, 73)):
    """导览图底图。"""
    from PIL import Image
    x0, x1, y0, y1 = view; k = 1
    X, Y = np.meshgrid(np.linspace(x0, x1, w * k), np.linspace(y1, y0, h * k)); fp = paths(X, Y)
    c = np.where((fp < 0)[..., None], (244, 232, 208), (174, 215, 132)).astype(float)
    sl = ((X > X_TOE) & (X < X_CW)) | ((X > X_CE) & (X < X_PL)); c = np.where((sl & (fp > 0))[..., None], (150, 198, 112), c)
    c = np.where((pond(X, Y) < -.5)[..., None], (134, 203, 216), c); c = np.where((lagoon(X, Y) < -.5)[..., None], (134, 203, 216), c); c = np.where((islet(X, Y) < 0)[..., None], (237, 223, 188), c)
    c = np.where((play(X, Y) < 0)[..., None], (246, 198, 214), c); c = np.where((fitness(X, Y) < 0)[..., None], (156, 200, 238), c)
    r, a = theatre_polar(X, Y); c = np.where(((r < THE_OUT) & (np.abs(a) < THEATRE['half']) & (r > 5.4))[..., None], (216, 212, 206), c)
    c = np.where(((np.abs(X - 40) < 1.6) & (np.abs(Y) < 73) & (X < 39.6))[..., None], (229, 164, 142), c)
    b = BASIN; c = np.where((((X > b['x0']) & (X < b['x1']) & (Y > b['y0']) & (Y < b['y1'])) | (X > X_EDGE))[..., None], (116, 178, 220), c)
    c = np.where(((np.abs(Y - BRIDGE_Y) < 1.7) & (X > 47))[..., None], (147, 165, 198), c)
    c = np.where(((X > 48.2) & (X < 64.7) & (np.abs(Y) < 9.2))[..., None], (222, 216, 206), c)
    c = np.where((np.hypot(X - LIGHT[0], Y - LIGHT[1]) < 3)[..., None], (76, 136, 202), c)
    c = np.where((((X > PERGOLA['x0']) & (X < PERGOLA['x1']) & (np.abs(Y - PERGOLA['y']) < 1.8)))[..., None], (150, 128, 212), c)
    im = c.astype('uint8')
    for i, x, y, _, s_ in trees():
        rr = np.hypot(X - x, Y - y); col = dict(s=(246, 180, 201), t=(120, 178, 92), w=(140, 190, 120))[i[0]]
        im = np.where((rr < 2.7)[..., None], np.array(col, 'uint8'), im); im = np.where(((rr < 2.1) & (X < x + .5) & (Y > y - .5))[..., None], np.minimum(np.array(col) + 16, 255).astype('uint8'), im)
    return Image.fromarray(im)


if __name__ == '__main__':
    # 平面草图，核对布局用
    import sys
    from PIL import Image, ImageDraw, ImageFont
    S = 5; X0, X1 = -76, 92
    xs = np.arange(X0, X1, 1 / S); ys = np.arange(76, -76, -1 / S)
    X, Y = np.meshgrid(xs, ys)
    fp = paths(X, Y); Z = height(X, Y, fp)
    gy, gx = np.gradient(Z, -1 / S, 1 / S)
    lit = np.clip(.78 + (-gx * -.6 + gy * .35) * 1.2, .35, 1.25)
    col = np.where(fp[..., None] < 0, (239, 227, 207), (160, 206, 118)).astype(float)
    col = np.where((pond(X, Y) < -.5)[..., None], (110, 184, 201), col)
    col = np.where((lagoon(X, Y) < -.5)[..., None], (110, 184, 201), col); col = np.where((islet(X, Y) < 0)[..., None], (214, 200, 150), col)
    col = np.where((play(X, Y) < 0)[..., None], (246, 198, 214), col)
    col = np.where((fitness(X, Y) < 0)[..., None], (156, 200, 238), col)
    col = np.where((X > X_EDGE)[..., None], (96, 160, 200), col)
    for b in (BASIN,):
        col = np.where(((X > b['x0']) & (X < b['x1']) & (Y > b['y0']) & (Y < b['y1']))[..., None], (96, 160, 200), col)
    im = Image.fromarray(np.clip(col * lit[..., None], 0, 255).astype('uint8'))
    d = ImageDraw.Draw(im); q = lambda x, y: ((x - X0) * S, (76 - y) * S)
    for i, x, y, w, s in trees():
        r = 3.1 * s; a, b = q(x, y)
        d.ellipse([a - r * S, b - r * S, a + r * S, b + r * S], outline={'s': (225, 90, 140), 't': (40, 120, 50), 'w': (20, 90, 110)}[i[0]], width=3)
    for (cx, cy), r in [((LIGHT), 3.3), (BAST_C, BAST_R), (WIFI, 1), (PAVILION, 2.4)]:
        a, b = q(cx, cy); d.ellipse([a - r * S, b - r * S, a + r * S, b + r * S], outline=(200, 30, 30), width=3)
    d.line([q(*p) for p in BOARDWALK], fill=(130, 80, 40), width=14)
    d.rectangle([*q(PERGOLA['x0'], PERGOLA['y'] + 1.8), *q(PERGOLA['x1'], PERGOLA['y'] - 1.8)], outline=(120, 60, 180), width=4)
    d.rectangle([*q(47, BRIDGE_Y + 1.7), *q(92, BRIDGE_Y - 1.7)], outline=(60, 60, 60), width=4)
    for sg in (1, -1):
        y0, y1 = sorted([sg * STAIR_W['y0'], sg * STAIR_W['y1']])
        d.rectangle([*q(STAIR_W['x0'], y1), *q(STAIR_W['x1'], y0)], outline=(90, 90, 90), width=3)
    d.rectangle([*q(48.2, 9.2), *q(STEPS_E['x1'], -9.2)], outline=(90, 90, 90), width=3)
    for g in range(-70, 91, 10):
        d.line([q(g, 74), q(g, 76)], fill=0, width=2); d.text(q(g + .2, 76), str(g), fill=(0, 0, 0))
    for g in range(-70, 71, 10):
        d.line([q(X0, g), q(X0 + 2, g)], fill=0, width=2); d.text(q(X0, g + 2), str(g), fill=(0, 0, 0))
    im.save(sys.argv[1])
    print('坡度最大（度）', round(math.degrees(math.atan(np.hypot(gx, gy)[(np.abs(np.abs(Y) - Y_TERR) > .5) & (np.abs(Y) < 73) & (X < 80) & (fp < 0)].max())), 1))
