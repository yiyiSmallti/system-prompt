"""总平面：各处的位置都从这里取。x 东、y 北（Unity 的 z），单位米。"""
import math
from kit import *

E_ = 73.0                                   # 街区半边长
AV, ST, SW = 4.5, 6.4, 10.4                 # 大道半宽、种植带外沿、西人行道外沿
PLAZA = 11.0
TX = 5.3                                    # 大道樱花离中线
CROSS = 3.5                                 # 横街半宽
YB = 70.2                                   # 暗渠口（再往外是盖板，连着大道和东岸小路）
WATER, BED = -1.08, -1.50                   # 水面、渠底
COP = G + .14                               # 压顶石顶面
HILL = (46., -47., 21., 2.0)                # 草坡：中心、半径、高
EASEL = (31.1, 5.6, 1.3, .6, 180)           # 照相馆右窗东边留给展架的空地：中心、宽、深、朝向（yaw），什么都别往里放


def xc(y):
    """水渠中心线：广场旁向东鼓一个弯"""
    return 9.3 + 4.4 * (.5 + .5 * math.cos(math.pi * min(abs(y), 18.) / 18.))


def cn(y):
    """中心线的朝东单位法线"""
    a = min(abs(y), 18.)
    d = -4.4 * .5 * math.pi / 18 * math.sin(math.pi * a / 18.) * (1 if y >= 0 else -1) if a < 18 else 0.
    return unit((1., -d))


def cp(y, off):
    """中心线 y 处、向东偏 off 的平面点"""
    n = cn(y)
    return (xc(y) + n[0] * off, y + n[1] * off)


def hill(x, y):
    d = math.hypot(x - HILL[0], y - HILL[1]) / HILL[2]
    if d >= 1:
        return 0.
    t = 1 - d
    return HILL[3] * t * t * (3 - 2 * t)


def ground_z(x, y): return G + hill(x, y)


def ground_n(x, y):
    e = .05
    return unit((-(hill(x + e, y) - hill(x - e, y)) / (2 * e), -(hill(x, y + e) - hill(x, y - e)) / (2 * e), 1.))


# ---- 大道两侧：樱花（道具）、花坛、长椅
TREES_W = [s * (18.75 + 7.5 * k) for s in (-1, 1) for k in range(7)]
TREES_E = [s * (15. + 7.5 * k) for s in (-1, 1) for k in range(8)]
BEDS_W = [-60., -37.5, -22.5, 22.5, 37.5, 60.]
BENCH_W = [-52.5, -30., 30., 52.5]
BEDS_E = [-63.75, -48.75, -26.25, 26.25, 48.75, 63.75]
BENCH_E = [-56.25, -33.75, -18.75, 18.75, 56.25]
TREES_B = [-64., -56.5, -49., -35.5, -20.5, 20.5, 28., 36., 49., 56.5, 64.]    # 东岸（偏移 3.4）

# ---- 桥：名字、y、半宽、西端 x、东端 x、拱高
BRIDGES = dict(south=(-41.25, 1.6, 4.75, 13.85, .78), center=(0., 3.5, 9.75, 17.65, .46), north=(41.25, 1.6, 4.75, 13.85, .78))
STEPS_W = (32.35, 35.15)                    # 西岸亲水台阶
STEPS_E = (-31., -25.)                      # 东岸亲水平台
GAP_W = [(-42.95, -39.55), (-3.72, 3.72), (39.55, 42.95), STEPS_W]
GAP_E = [(-42.95, -39.55), STEPS_E, (-3.72, 3.72), (39.55, 42.95)]


def deck_z(name, x):
    y, hw, x0, x1, rise = BRIDGES[name]
    t = min(1., max(0., (x - x0) / (x1 - x0)))
    return G + rise * math.sin(math.pi * t) ** 2


def canal_ys():
    """水渠扫掠的站点"""
    ys = {-YB, YB, 0., -73 / 3, 73 / 3, *STEPS_W, *STEPS_E}
    for a, b in GAP_W + GAP_E:
        ys |= {a, b}
    y = 1.5
    while y <= 18.01:
        ys |= {y, -y}
        y += 1.5
    for s in (-1, 1):
        ys |= {s * v for v in (21., 27.5, 30., 37., 45., 48., 51., 54., 57., 60., 63., 66.5)}
    q = sorted(ys)
    out = [q[0]]
    for v in q[1:]:
        if v - out[-1] > .3 or v in (YB,):
            out.append(v)
        elif any(abs(v - w) < 1e-9 for g in GAP_W + GAP_E for w in g):
            out[-1] = v
    return out


def rrect(x0, x1, y0, y1, r, n=3):
    """圆角矩形，逆时针"""
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            out.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return out


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def sector(cx, cy, r0, r1, a0, a1, n):
    """扇环，逆时针"""
    return arc(cx, cy, r1, a0, a1, n) + arc(cx, cy, r0, a1, a0, n)


class Line:
    """折线路径：左右偏移成多边形，任意点投影得到（横向 0..宽，纵向弧长）"""
    def __init__(s, pts, half):
        s.p, s.h = [tuple(map(float, q)) for q in pts], half
        s.L = [0.]
        for a, b in zip(s.p[:-1], s.p[1:]):
            s.L.append(s.L[-1] + math.dist(a, b))

    def side(s, d):
        """向右偏 d"""
        out = []
        n = len(s.p)
        for i in range(n):
            e0 = unit((s.p[i][0] - s.p[i - 1][0], s.p[i][1] - s.p[i - 1][1])) if i else None
            e1 = unit((s.p[i + 1][0] - s.p[i][0], s.p[i + 1][1] - s.p[i][1])) if i < n - 1 else None
            e0, e1 = e0 or e1, e1 or e0
            a, b = (e0[1], -e0[0]), (e1[1], -e1[0])
            k = d / max(.3, 1 + a[0] * b[0] + a[1] * b[1])
            out.append((s.p[i][0] + (a[0] + b[0]) * k, s.p[i][1] + (a[1] + b[1]) * k))
        return out

    def poly(s): return s.side(s.h) + s.side(-s.h)[::-1]

    def st(s, x, y):
        best = None
        for i, (a, b) in enumerate(zip(s.p[:-1], s.p[1:])):
            L = s.L[i + 1] - s.L[i]
            e = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            t = (x - a[0]) * e[0] + (y - a[1]) * e[1]
            tt = min(L, max(0., t))
            d = math.hypot(x - a[0] - e[0] * tt, y - a[1] - e[1] * tt)
            if best is None or d < best[0] - 1e-9:
                best = (d, s.L[i] + tt)
        return best[0], best[1]


def smooth(pts, k=3):
    """Catmull-Rom 把折线圆滑"""
    out = []
    n = len(pts)
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]
        for j in range(k):
            t = j / k
            out.append(tuple(.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    return out + [tuple(pts[-1])]
