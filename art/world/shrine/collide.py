"""看不见的碰撞体 C_static。

做法：0.1 米栅格上先圈出能走的地方（平台、山路、铺石、桥、跳石），扣掉挡人的大件，
再抹掉比人还窄的缝和走不到的死角，沿剩下的边界竖一圈朝里的矮墙——这样天然封得住，也没有能卡进去的缝。
地面用平台面和山路斜面，台阶一律是斜坡；楼体另给真实高度的棱柱。"""
import math
import numpy as np
from scipy import ndimage as ndi
import ground as G
import kit
import scene as SC
from kit import inset, resample, unit

S, R = .1, 76.                 # 栅格边长、范围（口子外多留一圈）
RAD = .46                      # 比这个半径还窄的缝抹掉
STEP, HEAD = .32, 1.5          # 迈得上的高差、挡人墙高
REAL = ('haiden', 'honden', 'office', 'teahouse', 'basin', 'hut', 'kiosk', 'whale', 'booth', 'box', 'barrels', 'stele', 'hokora', 'tree', 'gate', 'tower', 'torii', 'rack')


# ---------- 朱桥 ----------
def _uv(g, x, y):
    a, b, f = g.bridge
    d = b - a
    L = np.linalg.norm(d)
    t = d / L
    r = np.stack([np.asarray(x, float) - a[0], np.asarray(y, float) - a[1]], -1)
    return r @ t, r @ np.array([-t[1], t[0]]), L


def on_bridge(g, x, y):
    u, v, L = _uv(g, x, y)
    return bool(-.05 < u < L + .05 and abs(v) < 1.0)


def bridge_z(g, x, y):
    u, v, L = _uv(g, x, y)
    return G.ZP + float(g.bridge[2](np.clip(u, 0, L)))


# ---------- 栅格 ----------
class Grid:
    def __init__(s):
        s.n = int(round(2 * R / S))
        s.c = -R + (np.arange(s.n) + .5) * S
        s.z = np.full((s.n, s.n), np.nan)

    def box(s, p):
        lo, hi = np.min(p, 0), np.max(p, 0)
        i0, i1 = np.searchsorted(s.c, lo[0] - S), np.searchsorted(s.c, hi[0] + S)
        j0, j1 = np.searchsorted(s.c, lo[1] - S), np.searchsorted(s.c, hi[1] + S)
        X, Y = np.meshgrid(s.c[i0:i1], s.c[j0:j1])
        return (slice(j0, j1), slice(i0, i1)), X, Y

    def put(s, poly, z, how='new'):
        """how: new 只填空格；max 取高；set 覆盖。"""
        k, X, Y = s.box(poly)
        m = G.inside(poly, np.stack([X, Y], -1))
        zz = np.broadcast_to(z(X, Y) if callable(z) else z, X.shape)
        o = s.z[k]
        e = np.isnan(o)
        if how == 'new':
            m &= e
        elif how == 'max':
            m &= e | ((zz > o) & (zz < o + 1.2))
        o[m] = zz[m]

    def at(s, x, y):
        i, j = int((x + R) / S), int((y + R) / S)
        return s.z[j, i]


def rect(x0, x1, y0, y1):
    return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)


def band(P, w):
    """折线加宽成多边形。"""
    P = np.asarray(P, float)
    t = unit(np.gradient(P, axis=0))
    n = np.stack([-t[:, 1], t[:, 0]], 1) * w
    return np.concatenate([P + n, (P - n)[::-1]])


def stone_line():
    """跳石连成一条能走的线，两头接岸。"""
    import place
    s = np.array(place.STONES, float)
    return np.concatenate([[s[0] + (s[0] - s[1]) * 1.6], s, [s[-1] + (s[-1] - s[-2]) * 1.8]])


def walkable(g):
    a = Grid()
    for n in G.WALK_PLAT:
        if n != 'I':
            a.put(G.PLAT[n][0], G.PLAT[n][1])
    k, X, Y = a.box(G.POND)                                   # 池子挖掉
    a.z[k][G.inside(G.POND, np.stack([X, Y], -1))] = np.nan
    a.put(inset(kit.ccw(G.ISLE), .12), G.PLAT['I'][1], 'set')
    for n in ('SW', 'SE', 'ES', 'EN'):
        a.put(G.PLAT[n][0], G.Z0)
    for p in G.PATH.values():
        a.put(p.poly(p.walk, .3, -.7, p.L + .7), lambda X, Y, p=p: p.z(p.near(np.stack([X, Y], -1))[0]))
    a.put(band(stone_line(), .58), G.ZP + .02)
    u, v, L = _uv(g, 0, 0)
    b0, b1, arch = g.bridge
    t = (b1 - b0) / L
    a.put(band([b0 - t * .5, b1 + t * .5], .90), lambda X, Y: G.ZP + arch(np.clip(_uv(g, X, Y)[0], 0, L)), 'set')
    for poly, z in g.floors:
        a.put(kit.ccw(poly), z, 'max')
    for p0, p1, w, prof in g.ramps:
        t = unit(p1 - p0)
        a.put(band([p0, p1], w), lambda X, Y, p0=p0, t=t, prof=prof: np.interp((X - p0[0]) * t[0] + (Y - p0[1]) * t[1], *zip(*prof)), 'max')
    e = ndi.distance_transform_edt(~np.isnan(a.z)) * S         # 边上地皮比路面还高的地方，不算能走
    j, i = np.where((e > 0) & (e < 1.3))
    k = (np.abs(a.c[i]) < 72.9) & (np.abs(a.c[j]) < 72.9)
    j, i = j[k], i[k]
    j, i = (v[G.land(a.c[i], a.c[j], -99) > a.z[j, i] + .28] for v in (j, i))
    a.z[j, i] = np.nan
    a.put(rect(-73, 73, -R, -73), G.Z0)                       # 南、东两条街
    a.put(rect(73, R, -R, 73), G.Z0)
    return a


def disk_open(free, r=RAD):
    """形态学开运算：半径 r 的人站不下的角落全抹掉。返回 (人心能到的格, 人身能碰到的格)。"""
    core = ndi.distance_transform_edt(free) * S > r
    lab, n = ndi.label(core)
    i, j = int((0 + R) / S), int((-73.6 + R) / S)
    core = lab == lab[j, i]                                   # 只留和南口街面连通的
    return core, (ndi.distance_transform_edt(~core) * S <= r) & free


def blocked(g, a):
    b = np.zeros(a.z.shape, bool)
    for p, z0, z1, tag in g.solids:
        k, X, Y = a.box(p)
        w = a.z[k]
        with np.errstate(invalid='ignore'):
            b[k] |= G.inside(p, np.stack([X, Y], -1)) & (z0 < w + 1.6) & (z1 > w + STEP)
    return b


# ---------- 边界 → 墙 ----------
def loops(F):
    """布尔栅格的边界环，走的时候可走的一侧在左手。返回角点下标 (ix, iy) 列表。"""
    P = np.pad(F, 1)
    nxt = {}

    def add(A, B):
        for p, q in zip(map(tuple, A), map(tuple, B)):
            nxt.setdefault(p, []).append(q)
    j, i = np.where(P[1:-1, 1:-1] & ~P[:-2, 1:-1])            # 下边：向 +x
    add(np.stack([i, j], 1), np.stack([i + 1, j], 1))
    j, i = np.where(P[1:-1, 1:-1] & ~P[2:, 1:-1])             # 上边：向 -x
    add(np.stack([i + 1, j + 1], 1), np.stack([i, j + 1], 1))
    j, i = np.where(P[1:-1, 1:-1] & ~P[1:-1, 2:])             # 右边：向 +y
    add(np.stack([i + 1, j], 1), np.stack([i + 1, j + 1], 1))
    j, i = np.where(P[1:-1, 1:-1] & ~P[1:-1, :-2])            # 左边：向 -y
    add(np.stack([i, j + 1], 1), np.stack([i, j], 1))
    out = []
    while nxt:
        s = min(nxt)
        p, q = s, nxt[s].pop()
        if not nxt[s]:
            del nxt[s]
        L = [p]
        while q != s:
            L.append(q)
            c = nxt[q]
            if len(c) > 1:                                    # 对角相接：往左拐，别串到隔壁
                d = (q[0] - p[0], q[1] - p[1])
                c.sort(key=lambda e: d[0] * (e[1] - q[1]) - d[1] * (e[0] - q[0]))
            p, q = q, c.pop()
            if not c:
                del nxt[p]
        out.append(np.array(L))
    return out


def simplify(P, tol):
    """闭合折线抽稀（道格拉斯–普克，三维）。"""
    n = len(P)
    i0 = 0
    i1 = int(np.argmax(((P - P[0]) ** 2).sum(1)))
    keep = {i0, i1}
    Q = np.concatenate([P, P[:1]])
    st = [(i0, i1), (i1, n)]
    while st:
        a, b = st.pop()
        if b - a < 2:
            continue
        d = Q[b] - Q[a]
        r = Q[a + 1:b] - Q[a]
        t = np.clip((r @ d) / max(d @ d, 1e-12), 0, 1)
        e = np.linalg.norm(r - t[:, None] * d, axis=1)
        k = int(np.argmax(e))
        if e[k] > tol:
            keep.add(a + 1 + k)
            st += [(a, a + 1 + k), (a + 1 + k, b)]
    return P[sorted(keep)]


def walls(a, F):
    """沿可走区边界的单面墙：法线朝可走一侧，脚下埋半米。"""
    zf = np.where(F, a.z, np.nan)
    j, i = ndi.distance_transform_edt(~F, return_distances=False, return_indices=True)
    zn = zf[j, i]
    Q = []
    for L in loops(F):
        c = np.clip(np.stack([L[:, 0], L[:, 1]], 1), 1, a.n - 1)
        near = np.stack([zn[c[:, 1] - u, c[:, 0] - v] for u in (0, 1) for v in (0, 1)], 1)
        ok = np.stack([F[c[:, 1] - u, c[:, 0] - v] for u in (0, 1) for v in (0, 1)], 1)
        z = np.where(ok, near, np.nan)
        z = np.nanmean(np.where(ok.any(1)[:, None], z, near), 1)
        P = np.column_stack([-R + L * S, z * .45])
        if len(P) > 8:                                        # 栅格锯齿先磨平再抽稀
            for _ in range(2):
                P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        P = simplify(P, .055)
        P[:, 2] /= .45
        for p, q in zip(P, np.roll(P, -1, 0)):
            m = (p + q) / 2
            if abs(m[0]) > 73.06 or abs(m[1]) > 73.06:
                continue
            for v in (p, q):                                  # 街区外沿上收齐
                v[:2] = np.clip(v[:2], -73, 73)
            Q.append([(q[0], q[1], q[2] - .5), (p[0], p[1], p[2] - .5), (p[0], p[1], p[2] + HEAD), (q[0], q[1], q[2] + HEAD)])
    return np.array(Q)


# ---------- 地面 ----------
def flat(poly, z):
    p = kit.ccw(poly)
    t = kit.tris_of(p)
    T = np.column_stack([p, np.full(len(p), z)])[t]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2]
    T[n < 0] = T[n < 0][:, ::-1]
    return T


def quads(Q):
    Q = np.asarray(Q, float)
    return np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])


def ribbon(L, Rr):
    """左右两条边线之间铺面，朝上。"""
    L, Rr = np.asarray(L, float), np.asarray(Rr, float)
    return quads(np.stack([Rr[:-1], Rr[1:], L[1:], L[:-1]], 1))


def path_surface(p):
    """山路：平段和台阶都化成坡面，两端各伸进平台一截。"""
    e = .9
    uz = [(-e, p.z0)]
    for a, d, h, n, z in p.fl:
        uz += [(a - d / 2, z), (a + (n - .5) * d, z + n * h)]
    uz.append((p.L + e, p.z1))
    uz = [v for i, v in enumerate(uz) if i in (0, len(uz) - 1) or (-e + .02 < v[0] < p.L + e - .02)]
    u0, z0 = map(np.array, zip(*uz))
    ks = np.unique(np.round(np.concatenate([np.linspace(a, b, max(2, int(math.ceil((b - a) / 1.3)) + 1)) for a, b in zip(u0[:-1], u0[1:])]), 4)) if p.rough or p.name == 'F2' else u0
    w = p.walk + .22
    z = np.interp(ks, u0, z0)
    return ribbon([(*p.at(u, w), v) for u, v in zip(ks, z)], [(*p.at(u, -w), v) for u, v in zip(ks, z)])


def ground(g):
    T = []
    for n in G.WALK_PLAT + ('SW', 'SE', 'ES', 'EN'):          # 池面上也盖着平台 P，反正四周封死
        T.append(flat(simplify(np.column_stack([kit.ccw(G.PLAT[n][0]), np.zeros(len(G.PLAT[n][0]))]), .03)[:, :2], G.PLAT[n][1]))
    for p in G.PATH.values():
        T.append(path_surface(p))
    for poly, z in g.floors:                                  # 铺石、石台：带一圈小斜边，不绊脚
        p = kit.ccw(poly)
        T.append(flat(p, z))
        c = p.mean(0)
        b = [place_z(q + unit(q - c) * .2) for q in p]
        h = z - min([v for v in b if v == v] or [z - .1])
        if h > .012 and h < .6:
            o = inset(p, -min(.30, h * 1.4 + .02))
            A, B = np.column_stack([p, np.full(len(p), z)]), np.column_stack([o, np.full(len(p), z - h - .01)])
            T.append(quads(np.stack([B, np.roll(B, -1, 0), np.roll(A, -1, 0), A], 1)))
    for p0, p1, w, prof in g.ramps:                           # 坡面加两侧立面，人不会钻到坡底下
        t = unit(p1 - p0)
        n = np.array([-t[1], t[0]])
        A, B = ([(*(p0 + t * u + n * s * w), v) for u, v in prof] for s in (1, -1))
        T.append(ribbon(A, B))
        for E, s in ((np.array(A), 1), (np.array(B), -1)):
            F = E.copy()
            F[:, 2] = prof[0][1] - .05
            Q = np.stack([F[:-1], F[1:], E[1:], E[:-1]], 1)
            T.append(quads(Q[:, ::-1] if s > 0 else Q))
    b0, b1, arch = g.bridge
    L = np.linalg.norm(b1 - b0)
    t = (b1 - b0) / L
    n = np.array([-t[1], t[0]])
    us = np.concatenate([[-.5], np.linspace(0, L, 13), [L + .5]])
    zz = G.ZP + arch(np.clip(us, 0, L)) - np.where((us < 0) | (us > L), .05, 0)
    T.append(ribbon([(*(b0 + t * u + n * 1.1), z) for u, z in zip(us, zz)], [(*(b0 + t * u - n * 1.1), z) for u, z in zip(us, zz)]))
    s = band(stone_line(), .78)
    m = len(s) // 2
    T.append(ribbon(np.column_stack([s[:m], np.full(m, G.ZP + .02)]), np.column_stack([s[:m - 1:-1], np.full(m, G.ZP + .02)])))
    return np.concatenate(T)


def place_z(q):
    return G.walk_z(*q)


def prisms(g):
    """楼体与大件的真实高度棱柱。"""
    T = []
    for p, z0, z1, tag in g.solids:
        if tag not in REAL:
            continue
        p = kit.ccw(p)
        if len(p) > 8:
            p = p[::2]
        T.append(flat(p, z1))
        A, B = np.column_stack([p, np.full(len(p), z0)]), np.column_stack([p, np.full(len(p), z1)])
        T.append(quads(np.stack([A, np.roll(A, -1, 0), np.roll(B, -1, 0), B], 1)))
    return np.concatenate(T)


def solve(g):
    """返回 (栅格, 人心可达, 可走掩膜)。"""
    a = walkable(g)
    free = ~np.isnan(a.z) & ~blocked(g, a)
    core, F = disk_open(free)
    return a, core, F


def build(g, col, log=print):
    a, core, F = solve(g)
    W, T, Pz = walls(a, F), ground(g), prisms(g)
    tri = np.concatenate([T, quads(W), Pz])
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    k = np.linalg.norm(n, axis=1) > 1e-6
    tri, n = tri[k], unit(n[k])
    log('碰撞 %d 面（地 %d，墙 %d，楼体 %d）；可走 %.0f 平方米' % (len(tri), len(T), len(W) * 2, len(Pz), F.sum() * S * S))
    N = np.repeat(n[:, None], 3, 1)
    ob = SC.to_mesh('C_static', {'stone': (np.round(tri, 4), N, tri[..., :2] / 2, np.ones_like(tri) * (1, 0, 0))}, col)
    return [ob]
