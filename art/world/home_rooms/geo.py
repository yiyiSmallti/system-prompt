"""几何小库：所有东西都用这里的零件拼。

坐标用 Blender 的写法（x 东、y 北、z 上），等于 Unity 的 (x, z, y)。
零件 Part 是 numpy 数组：顶点、面（三角形第 4 位是 -1）、每角 UV。
没给贴图的零件用调色板颜色名 col 上色：贴图里每个颜色有一条「下深上浅」的渐变和一条更亮的棱边色，
倒角面自动取棱边色，看上去像手绘的描边高光，不靠光照。
"""
import math
import zlib
import numpy as np

SIDES = 'wesnbt'  # 西 东 南 北 下 上


def seed_of(*a):
    return zlib.crc32(repr(a).encode())


class Part:
    __slots__ = ('v', 'f', 'uv', 'e', 'm', 'ang', 'g', 'b', 'nv', 'col', 'span', 'occ', 'sh')

    def __init__(s, v, f, m=None, ang=50.0, col=None):
        s.v = np.asarray(v, float).reshape(-1, 3).copy()
        if isinstance(f, list):
            f = [tuple(q) if len(q) == 4 else tuple(q) + (-1,) for q in f]
        s.f = np.asarray(f, np.int64).reshape(-1, 4).copy()
        s.uv = None
        s.e = np.zeros(len(s.f), bool)
        s.m, s.ang, s.col = m, ang, col
        s.g = np.zeros(len(s.v))
        s.b = np.zeros(len(s.f))
        s.nv = None
        s.span = None
        s.occ = True          # 挡不挡 AO 的光；贴纸一类不挡
        s.sh = None           # 每个顶点再压暗一点（褶皱的谷底），乘进顶点色 R

    def copy(s):
        p = Part(s.v, s.f, s.m, s.ang, s.col)
        p.uv = None if s.uv is None else s.uv.copy()
        p.e, p.g, p.b = s.e.copy(), s.g.copy(), s.b.copy()
        p.nv = None if s.nv is None else s.nv.copy()
        p.span, p.occ = s.span, s.occ
        p.sh = None if s.sh is None else s.sh.copy()
        return p

    # ---- 变换，都返回自己，方便连着写
    def lin(s, M):
        M = np.asarray(M, float)
        s.v = s.v @ M.T
        if s.nv is not None:
            s.nv = s.nv @ np.linalg.inv(M)
            s.nv /= np.linalg.norm(s.nv, axis=1, keepdims=True) + 1e-12
        if np.linalg.det(M) < 0:
            s.flip()
        return s

    def move(s, x=0, y=0, z=0):
        s.v = s.v + (x, y, z)
        return s

    def rz(s, d): return s.lin(rot('z', d))
    def rx(s, d): return s.lin(rot('x', d))
    def ry(s, d): return s.lin(rot('y', d))

    def scale(s, x, y=None, z=None):
        return s.lin(np.diag((x, x if y is None else y, x if z is None else z)))

    def flip(s):
        q = s.f.copy()
        t = q[:, 3] < 0
        s.f = q[:, ::-1].copy()
        s.f[t] = np.c_[q[t, 2], q[t, 1], q[t, 0], np.full(t.sum(), -1)]
        if s.uv is not None:
            u = s.uv.copy()
            s.uv = u[:, ::-1].copy()
            s.uv[t, 0], s.uv[t, 1], s.uv[t, 2], s.uv[t, 3] = u[t, 2], u[t, 1], u[t, 0], u[t, 3]
        return s

    def mat(s, m): s.m = m; return s
    def paint(s, c): s.col = c; return s
    def smooth(s, a): s.ang = a; return s

    def sway(s, fn):
        """fn(v)->0..1，随风摆动量（写进顶点色 G）"""
        s.g = np.clip(np.broadcast_to(fn(s.v) if callable(fn) else fn, len(s.v)).astype(float), 0, 1).copy()
        return s

    def rand(s, r): s.b[:] = r; return s
    def ghost(s): s.occ = False; return s

    def both(s, off=0.0):
        """加一层反面（薄布、叶子从背后也看得到）"""
        q = s.copy().flip()
        if off:
            q.v = q.v - vnormals(s) * off
        if q.nv is not None:
            q.nv = -q.nv
        return join([s, q])

    def face(s, yaw): return s.rz(180 - yaw)
    def put(s, x, y, z=0, yaw=180): return s.face(yaw).move(x, y, z)

    def center(s):
        return (s.v.min(0) + s.v.max(0)) / 2


class Grp(list):
    """一组零件，一起变换"""

    def add(s, *ps):
        for p in ps:
            if p is None:
                continue
            if isinstance(p, Part):
                s.append(p)
            else:
                s.add(*p)
        return s

    def _all(s, name, *a):
        for p in s:
            getattr(p, name)(*a)
        return s

    def move(s, x=0, y=0, z=0): return s._all('move', x, y, z)
    def rz(s, d): return s._all('rz', d)
    def rx(s, d): return s._all('rx', d)
    def ry(s, d): return s._all('ry', d)
    def scale(s, x, y=None, z=None): return s._all('scale', x, y, z)
    def lin(s, M): return s._all('lin', M)
    def sway(s, fn): return s._all('sway', fn)
    def rand(s, r): return s._all('rand', r)
    def ghost(s): return s._all('ghost')
    def copy(s): return Grp([p.copy() for p in s])

    def face(s, yaw):
        """模型正面朝 -Y（南）；转到朝向 yaw（Unity 的约定：0 北、90 东）"""
        return s.rz(180 - yaw)

    def put(s, x, y, z=0, yaw=180):
        return s.face(yaw).move(x, y, z)


def rot(ax, d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]],
                     'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]],
                     'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def join(ps):
    ps = [p for p in ps if p is not None]
    a = ps[0]
    out = Part(np.concatenate([p.v for p in ps]), np.zeros((0, 4), np.int64), a.m, a.ang, a.col)
    off, fs = 0, []
    for p in ps:
        q = p.f.copy()
        q[q >= 0] += off
        fs.append(q)
        off += len(p.v)
    out.f = np.concatenate(fs)
    out.e = np.concatenate([p.e for p in ps])
    out.g = np.concatenate([p.g for p in ps])
    out.b = np.concatenate([p.b for p in ps])
    if all(p.uv is not None for p in ps):
        out.uv = np.concatenate([p.uv for p in ps])
    out.occ = a.occ
    if any(p.sh is not None for p in ps):
        out.sh = np.concatenate([np.ones(len(p.v)) if p.sh is None else p.sh for p in ps])
    if all(p.nv is not None for p in ps):
        out.nv = np.concatenate([p.nv for p in ps])
    return out


# ------------------------------------------------------------ 基本形体

def box(x0, y0, z0, x1, y1, z1, r=0.008, skip='', cell=None, col=None):
    """倒角盒。skip 写不要的面（贴墙、贴地的），那一侧不倒角；cell 给大面细分的格子边长。"""
    lo, hi = (min(x0, x1), min(y0, y1), min(z0, z1)), (max(x0, x1), max(y0, y1), max(z0, z1))
    neg, pos = 'wsb', 'ent'
    has = {c: c not in skip for c in SIDES}
    d = [hi[a] - lo[a] for a in range(3)]
    r = min(r, 0.45 * min(d))
    if r < 1e-5 or (r <= .0035 and max(d) < .30):    # 小件上不到 4 毫米的倒角看不出来，省面
        r = 0
    L = []
    for a in range(3):
        a0 = lo[a] + (r if has[neg[a]] else 0)
        a1 = hi[a] - (r if has[pos[a]] else 0)
        n = 1 if not cell else max(1, int(math.ceil((a1 - a0) / cell - 1e-6)))
        L.append(np.linspace(a0, a1, n + 1))
    V, F, E, base = [], [], [], {}
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for side, name in ((0, neg[a]), (1, pos[a])):
            if not has[name]:
                continue
            o, nb, nc = len(V), len(L[b]), len(L[c])
            base[name] = (o, nc)
            for u in L[b]:
                for w in L[c]:
                    p = [0, 0, 0]
                    p[a], p[b], p[c] = (hi if side else lo)[a], u, w
                    V.append(p)
            for i in range(nb - 1):
                for j in range(nc - 1):
                    q = (o + i * nc + j, o + (i + 1) * nc + j, o + (i + 1) * nc + j + 1, o + i * nc + j + 1)
                    F.append(q if side else q[::-1])
                    E.append(False)

    def vid(ax, name, ix):
        o, nc = base[name]
        return o + ix[(ax + 1) % 3] * nc + ix[(ax + 2) % 3]

    def push(q, out):
        n = np.cross(np.subtract(V[q[1]], V[q[0]]), np.subtract(V[q[2]], V[q[0]]))
        F.append(tuple(q) if n @ np.array(out) > 0 else tuple(q[::-1]))
        E.append(True)

    if r:
        for p, q in ((0, 1), (1, 2), (0, 2)):
            k = 3 - p - q
            for sp in (0, 1):
                for sq in (0, 1):
                    A, B = (pos if sp else neg)[p], (pos if sq else neg)[q]
                    if not (has[A] and has[B]):
                        continue
                    out = [0, 0, 0]
                    out[p], out[q] = 1 if sp else -1, 1 if sq else -1
                    for i in range(len(L[k]) - 1):
                        ids = []
                        for t in (i, i + 1):
                            ix = {k: t, p: (len(L[p]) - 1) * sp, q: (len(L[q]) - 1) * sq}
                            ids.append((vid(p, A, ix), vid(q, B, ix)))
                        push([ids[0][0], ids[0][1], ids[1][1], ids[1][0]], out)
        for sx in (0, 1):
            for sy in (0, 1):
                for sz in (0, 1):
                    nm = [(pos if t else neg)[a] for a, t in enumerate((sx, sy, sz))]
                    if not all(has[n] for n in nm):
                        continue
                    ix = {a: (len(L[a]) - 1) * t for a, t in enumerate((sx, sy, sz))}
                    push([vid(a, nm[a], ix) for a in range(3)], [1 if t else -1 for t in (sx, sy, sz)])
    pt = Part(V, F, col=col)
    pt.e = np.array(E, bool)
    return pt


def cbox(cx, cy, z0, w, d, h, r=0.008, skip='', cell=None, col=None):
    """按中心和宽深高给的倒角盒"""
    return box(cx - w / 2, cy - d / 2, z0, cx + w / 2, cy + d / 2, z0 + h, r, skip, cell, col)


def lathe(prof, seg=16, a0=0.0, a1=360.0, col=None, ang=40, edge=()):
    """绕 z 轴的旋转体。prof=[(半径, 高度)...]，从下往上写时面朝外；edge 里的段算棱边"""
    full = abs(a1 - a0 - 360) < 1e-6
    big = max(q[0] for q in prof)
    if full:                                          # 小东西不用那么圆
        seg = min(seg, 7 if big < .008 else 8 if big < .014 else 10 if big < .028 else 12 if big < .055 else 14 if big < .09 else 18 if big < .2 else 40)
    n = seg if full else seg + 1
    th = np.radians(np.linspace(a0, a1, seg + 1))[:n]
    V, F, E, rows = [], [], [], []
    for r, z in prof:
        if r < 1e-6:
            rows.append([len(V)] * (seg + 1))
            V.append((0, 0, z))
        else:
            o = len(V)
            V += [(r * math.cos(t), r * math.sin(t), z) for t in th]
            rows.append([o + (i % n) for i in range(seg + 1)])
    for k in range(len(prof) - 1):
        A, B = rows[k], rows[k + 1]
        pa, pb = prof[k][0] < 1e-6, prof[k + 1][0] < 1e-6
        if pa and pb:
            continue
        for i in range(seg):
            if pa:
                F.append((A[i], B[i + 1], B[i]))
            elif pb:
                F.append((A[i], A[i + 1], B[i]))
            else:
                F.append((A[i], A[i + 1], B[i + 1], B[i]))
            E.append(k in edge)
    p = Part(V, F, ang=ang, col=col)
    p.e = np.array(E, bool)
    return p


def cyl(r, h, seg=16, bev=0.0, r2=None, col=None, bottom=False, top=True, ang=40):
    """竖着的圆柱（或圆台），底在 z=0"""
    r2 = r if r2 is None else r2
    pf, ed = [], []
    if bottom:
        pf.append((0, 0))
        if bev:
            pf.append((r - bev, 0)); ed.append(len(pf) - 1)
            pf.append((r, bev))
        else:
            pf.append((r, 0))
    else:
        pf.append((r, 0))
    if top:
        if bev:
            pf.append((r2, h - bev)); ed.append(len(pf) - 1)
            pf.append((r2 - bev, h))
        else:
            pf.append((r2, h))
        pf.append((0, h))
    else:
        pf.append((r2, h))
    return lathe(pf, seg, col=col, ang=ang, edge=ed)


def ball(rx, ry=None, rz=None, seg=12, rows=7, col=None, cut=0.0):
    """椭球，底可以切平（cut 0..1）"""
    ry, rz = rx if ry is None else ry, rx if rz is None else rz
    q = max(rx, ry)
    if q < .1:
        seg = min(seg, 6 if q < .008 else 8 if q < .02 else 10 if q < .045 else 12)
        rows = min(rows, 4 if q < .012 else 5 if q < .03 else 6 if q < .06 else 7)
    t0 = -math.pi / 2 + cut * math.pi
    pf = [(math.cos(t), math.sin(t)) for t in np.linspace(t0, math.pi / 2, rows + 1)]
    pf[-1] = (0, 1)
    if cut == 0:
        pf[0] = (0, -1)
    return lathe(pf, seg, col=col, ang=80).scale(rx, ry, rz)


def tube(pts, r, seg=6, closed=False, cap=True, col=None, flat=None):
    """沿折线的圆管；r 可以逐点给；flat=(宽,厚) 时是扁带（带子、领带）"""
    P = np.asarray(pts, float)
    n = len(P)
    R = np.broadcast_to(np.asarray(r, float), n)
    if not flat:                                      # 细线用三、四边形就够
        seg = min(seg, 3 if R.max() < .0032 else 4 if R.max() < .0056 else 5 if R.max() < .0085 else 6 if R.max() < .015 else 40)
    T = np.zeros_like(P)
    T[1:-1] = P[2:] - P[:-2]
    T[0], T[-1] = (P[1] - P[-1], P[0] - P[-2]) if closed else (P[1] - P[0], P[-1] - P[-2])
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    up = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    N = np.cross(up, T[0]); N /= np.linalg.norm(N)
    V = []
    th = np.linspace(0, math.tau, seg, endpoint=False)
    for i in range(n):
        if i:
            N = N - T[i] * (N @ T[i])
            N /= np.linalg.norm(N) + 1e-12
        B = np.cross(T[i], N)
        for t in th:
            if flat:
                c, s = math.cos(t), math.sin(t)
                V.append(P[i] + N * c * flat[0] / 2 * R[i] + B * s * flat[1] / 2 * R[i])
            else:
                V.append(P[i] + (N * math.cos(t) + B * math.sin(t)) * R[i])
    F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(seg):
            l = (k + 1) % seg
            F.append((i * seg + k, i * seg + l, j * seg + l, j * seg + k))
    if cap and not closed:
        for i, rev in ((0, True), (n - 1, False)):
            o = i * seg
            for k in range(1, seg - 1):
                q = (o, o + k, o + k + 1)
                F.append(q[::-1] if rev else q)
    return Part(V, F, ang=60, col=col)


def curve(pts, n=16, closed=False):
    """过这些点的光滑曲线（Catmull-Rom）"""
    P = np.asarray(pts, float)
    if closed:
        Q = np.vstack([P[-1], P, P[0], P[1]])
        segs = len(P)
    else:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
        segs = len(P) - 1
    out = []
    for t in np.linspace(0, segs, n, endpoint=not closed):
        i = min(int(t), segs - 1)
        u = t - i
        a, b, c, d = Q[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def sheet(P, col=None, ang=70, uv=None, flip=False):
    """位置网格 P[i,j,3] 连成的曲面；uv=(u0,v0,u1,v1) 时按网格铺满这个矩形"""
    P = np.asarray(P, float)
    a, b = P.shape[:2]
    I = np.arange(a * b).reshape(a, b)
    F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    p = Part(P.reshape(-1, 3), F, ang=ang, col=col)
    if uv is not None:
        u = np.linspace(uv[0], uv[2], a)[:, None] * np.ones(b)
        w = np.ones(a)[:, None] * np.linspace(uv[1], uv[3], b)
        T = np.stack([u, w], -1).reshape(-1, 2)
        p.uv = T[F]
    return p.flip() if flip else p


def shell(P, th, col=None, ang=70, uv=None):
    """有厚度的布：正面、反面和一圈边"""
    P = np.asarray(P, float)
    top = sheet(P, col, ang, uv)
    n = vnormals(top).reshape(P.shape)
    Q = P - n * th
    bot = sheet(Q, col, ang, uv, flip=True)
    a, b = P.shape[:2]
    ring = [(i, 0) for i in range(a)] + [(a - 1, j) for j in range(1, b)] + \
           [(i, b - 1) for i in range(a - 2, -1, -1)] + [(0, j) for j in range(b - 2, 0, -1)]
    R = np.array([[P[i, j], Q[i, j]] for i, j in ring + ring[:1]])
    rim = sheet(R, col, ang)
    c = P.reshape(-1, 3).mean(0)
    m = R[:, 0].mean(0)
    k = np.cross(R[1, 0] - R[0, 0], R[0, 1] - R[0, 0])
    if k @ (R[0, 0] - m) < 0:
        rim.flip()
    if uv is not None:
        T = np.array([[uv[0] + (uv[2] - uv[0]) * i / (a - 1), uv[1] + (uv[3] - uv[1]) * j / (b - 1)] for i, j in ring + ring[:1]])
        T = np.repeat(T, 2, 0)
        rim.uv = T[np.where(rim.f < 0, 0, rim.f)]
    return join([top, bot, rim])


def poly_area(p):
    p = np.asarray(p)
    return 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])


def ears(poly):
    """简单多边形剖成三角形（逆时针）"""
    P = [tuple(p) for p in poly]
    idx, out = list(range(len(P))), []

    def cr(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    guard = 0
    while len(idx) > 3 and guard < 5000:
        guard += 1
        best = None
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = P[i], P[j], P[l]
            ar = cr(a, b, c)
            if ar <= 1e-12:
                continue
            if any(cr(a, b, P[q]) >= -1e-12 and cr(b, c, P[q]) >= -1e-12 and cr(c, a, P[q]) >= -1e-12
                   for q in idx if q not in (i, j, l)):
                continue
            e = [math.dist(a, b), math.dist(b, c), math.dist(c, a)]
            score = ar / max(e) ** 2
            if best is None or score > best[0]:
                best = (score, k, (i, j, l))
        if best is None:
            k = guard % len(idx)
            idx.pop(k)
            continue
        out.append(best[2])
        idx.pop(best[1])
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


def inset(poly, d):
    """多边形往里缩 d（斜接）"""
    P = np.asarray(poly, float)
    a, b, c = np.roll(P, 1, 0), P, np.roll(P, -1, 0)
    e1, e2 = b - a, c - b
    e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-12
    e2 /= np.linalg.norm(e2, axis=1, keepdims=True) + 1e-12
    n1, n2 = np.c_[-e1[:, 1], e1[:, 0]], np.c_[-e2[:, 1], e2[:, 0]]
    m = n1 + n2
    k = 1 + np.sum(n1 * n2, 1)
    return b + m * (d / np.maximum(k, 0.25))[:, None]


def prism(poly, z0, z1, bev=0.0, col=None, bottom=False, top=True, ang=50, topuv=None):
    """平面多边形（逆时针）竖着拉起来，上下棱可倒角"""
    P = np.asarray(poly, float)
    if poly_area(P) < 0:
        P = P[::-1]
    n = len(P)
    rings = []
    if bottom and bev:
        rings.append((inset(P, bev), z0))
        rings.append((P, z0 + bev))
    else:
        rings.append((P, z0))
    if top and bev:
        rings.append((P, z1 - bev))
        rings.append((inset(P, bev), z1))
    else:
        rings.append((P, z1))
    V = np.concatenate([np.c_[p, np.full(n, z)] for p, z in rings])
    F, E = [], []
    for k in range(len(rings) - 1):
        chamf = abs(rings[k + 1][1] - rings[k][1] - bev) < 1e-9 and bev > 0
        for i in range(n):
            j = (i + 1) % n
            F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
            E.append(chamf)
    T = ears(rings[-1][0])
    if top:
        o = (len(rings) - 1) * n
        for t in T:
            F.append(tuple(o + i for i in t)); E.append(False)
    if bottom:
        for t in ears(rings[0][0]):
            F.append(tuple(i for i in t[::-1])); E.append(False)
    p = Part(V, F, ang=ang, col=col)
    p.e = np.array(E, bool)
    return p


def rrect(w, h, r, seg=4, cx=0, cy=0):
    """圆角矩形轮廓（逆时针）"""
    out = []
    for qx, qy, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for t in np.linspace(a, a + 90, seg + 1):
            t = math.radians(t)
            out.append((cx + qx * (w / 2 - r) + r * math.cos(t), cy + qy * (h / 2 - r) + r * math.sin(t)))
    return out


def cushion(w, d, h, r=0.06, col=None, seg=4, crown=0.012):
    """圆角软垫：侧面鼓、上面微微拱起，底在 z=0"""
    P = np.array(rrect(w, d, r, seg))
    e = min(h * .45, .03)
    rings = [(e * .7, 0), (0, e), (0, h - e), (e * .35, h - e * .3), (e * 1.3, h), (None, h + crown)]
    n = len(P)
    V = np.concatenate([np.c_[P * .55 if i is None else inset(P, i) if i else P, np.full(n, z)] for i, z in rings])
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]
    o = (len(rings) - 1) * n
    F += [tuple(o + i for i in t) for t in ears(V[o:, :2])]
    return Part(V, F, ang=80, col=col)


def disc(r, uv, seg=20, ry=None):
    """圆片：朝 +Z，贴图取方图的内切圆"""
    ry = ry or r
    t = np.linspace(0, math.tau, seg, endpoint=False)
    V = [(0, 0, 0)] + [(r * math.cos(a), ry * math.sin(a), 0) for a in t]
    F = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    p = Part(V, F)
    T = np.array([(.5, .5)] + [(.5 + .495 * math.cos(a), .5 + .495 * math.sin(a)) for a in t])
    T = np.array(uv[:2]) + T * (np.array(uv[2:]) - np.array(uv[:2]))
    p.uv = T[np.where(p.f < 0, 0, p.f)]
    return p


def quad(w, h, uv=None, m=None, col=None):
    """立着的一张纸：正面朝 -Y，中心在原点；uv=(u0,v0,u1,v1)"""
    p = Part([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 1, 2, 3)], m, col=col)
    if uv is not None:
        p.uv = np.array([[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]], float)
    return p


def flatq(w, d, uv=None, m=None, col=None):
    """平放的一张纸：朝上，图的下边在 -Y 一侧"""
    p = quad(w, d, uv, m, col)
    return p.rx(-90)


def card(w, h, uv, th=0.004, edge='paper', r=0.0):
    """有厚度的卡片：正面贴图，侧面纯色；正面朝 -Y，背面不做"""
    g = Grp()
    g.add(quad(w, h, uv).move(0, -th, 0))
    x, z = w / 2, h / 2
    V = [(-x, -th, -z), (x, -th, -z), (x, -th, z), (-x, -th, z), (-x, 0, -z), (x, 0, -z), (x, 0, z), (-x, 0, z)]
    g.add(Part(V, [(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)], ang=10, col=edge))
    return g


def pillow(w, d, h, nu=12, nv=10, col=None, seed=0, wr=0.006, pinch=0.10):
    """枕头、靠垫：四角收尖、中间鼓"""
    u, v = np.linspace(-1, 1, nu + 1), np.linspace(-1, 1, nv + 1)
    U, W = np.meshgrid(u, v, indexing='ij')
    x, y = U * w / 2, W * d / 2
    x = x * (1 - pinch * (1 - W ** 2) * np.abs(U) ** 3)
    y = y * (1 - pinch * (1 - U ** 2) * np.abs(W) ** 3)
    t = np.clip((1 - np.abs(U) ** 3.2) * (1 - np.abs(W) ** 3.2), 0, 1) ** 0.55
    nz = (noise2(U * 2.2 + 7, W * 2.2 + 3, seed) - 0.5) * 2
    rad = np.abs(np.sin(np.arctan2(W, U) * 6 + seed)) * (np.hypot(U, W) ** 2)
    top = t * h / 2 + nz * wr * t - rad * wr * 1.4 * (t > 0.02) * t ** 0.5
    bot = -t * h / 2 * 0.8
    T, B = np.stack([x, y, top], -1), np.stack([x, y, bot], -1)
    p = join([sheet(T, col, 80), sheet(B, col, 80, flip=True)])
    return p.move(0, 0, h * 0.4)


def cavity(H, k=9.0, lo=.70, r=1.6):
    """高度网格 -> 谷底压暗的系数：比周围低的地方暗，褶皱才读得出来"""
    from scipy.ndimage import gaussian_filter
    H = np.asarray(H, float)
    return np.clip(1 + k * (H - gaussian_filter(H, r, mode='nearest')) - .02, lo, 1).reshape(-1)


# ------------------------------------------------------------ 噪声

def _lat(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def noise2(x, y, seed=0, px=0, py=0):
    """光滑的值噪声 0..1；px、py 给周期（整数），用来做无缝贴图"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)

    def L(i, j):
        if px: i = i % px
        if py: j = j % py
        return _lat(i, j, seed)
    a, b = L(ix, iy), L(ix + 1, iy)
    c, d = L(ix, iy + 1), L(ix + 1, iy + 1)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(x, y, seed=0, oct=4, px=0, py=0):
    s, a, t = 0, 1.0, 0
    for o in range(oct):
        s = s + a * noise2(x * 2 ** o, y * 2 ** o, seed + o * 17, px * 2 ** o, py * 2 ** o)
        t += a
        a *= 0.5
    return s / t


# ------------------------------------------------------------ 法线

def face_normals(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    d = v[np.where(f[:, 3] < 0, f[:, 0], f[:, 3])]
    n = np.cross(c - a, d - b)
    t = f[:, 3] < 0
    n[t] = np.cross(b[t] - a[t], c[t] - a[t])
    ar = np.linalg.norm(n, axis=1)
    return n / (ar[:, None] + 1e-20), ar / 2


def vnormals(p):
    fn, ar = face_normals(p.v, p.f)
    N = np.zeros_like(p.v)
    for k in range(4):
        ok = p.f[:, k] >= 0
        np.add.at(N, p.f[ok, k], fn[ok] * ar[ok, None])
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-20)


def corner_normals(v, f, ang):
    """每个角的法线：共用顶点、夹角小于 ang 的面按面积加权。大面不受倒角影响，倒角自然过渡成圆角"""
    fn, ar = face_normals(v, f)
    M = len(f)
    fi = np.repeat(np.arange(M), 4)
    vi = f.reshape(-1)
    ok = np.nonzero(vi >= 0)[0]
    order = ok[np.argsort(vi[ok], kind='stable')]
    sv = vi[order]
    start = np.r_[0, np.nonzero(np.diff(sv))[0] + 1]
    cnt = np.diff(np.r_[start, len(sv)])
    # 同一顶点的角两两配对
    rep = np.repeat(cnt, cnt)
    A = np.repeat(np.arange(len(sv)), rep)
    s0 = np.repeat(np.repeat(start, cnt), rep)
    B = s0 + (np.arange(len(A)) - np.repeat(np.cumsum(rep) - rep, rep))
    ca, cb = order[A], order[B]
    fa, fb = fi[ca], fi[cb]
    keep = np.sum(fn[fa] * fn[fb], 1) >= np.cos(np.radians(np.asarray(ang)[fa])) - 1e-9
    out = np.zeros((M * 4, 3))
    w = fn[fb] * ar[fb, None]
    for k in range(3):
        out[:, k] = np.bincount(ca[keep], weights=w[keep, k], minlength=M * 4)
    ln = np.linalg.norm(out, axis=1, keepdims=True)
    out = np.where(ln > 1e-12, out / (ln + 1e-20), np.repeat(fn, 4, 0))
    return out.reshape(M, 4, 3)


def pocket(p, uvrect, axis='-y'):
    """给一个零件的某个朝向的大面贴图（其余面照旧用调色板）。返回 [带图的面, 其余]"""
    n, _ = face_normals(p.v, p.f)
    ax = {'-y': (0, -1, 0), '+y': (0, 1, 0), '+z': (0, 0, 1), '-z': (0, 0, -1), '+x': (1, 0, 0), '-x': (-1, 0, 0)}[axis]
    sel = (n @ np.array(ax) > 0.99) & ~p.e
    if not sel.any():
        return Grp([p])
    U, W = {'-y': ((1, 0, 0), (0, 0, 1)), '+y': ((-1, 0, 0), (0, 0, 1)), '+z': ((1, 0, 0), (0, 1, 0)),
            '-z': ((1, 0, 0), (0, -1, 0)), '+x': ((0, 1, 0), (0, 0, 1)), '-x': ((0, -1, 0), (0, 0, 1))}[axis]
    a, b = p.copy(), p.copy()
    a.f, a.e, a.b = p.f[sel], p.e[sel], p.b[sel]
    b.f, b.e, b.b = p.f[~sel], p.e[~sel], p.b[~sel]
    if p.uv is not None:
        a.uv, b.uv = p.uv[sel], p.uv[~sel]
    ids = np.unique(a.f[a.f >= 0])
    u, w = p.v @ np.array(U, float), p.v @ np.array(W, float)
    u0, u1, w0, w1 = u[ids].min(), u[ids].max(), w[ids].min(), w[ids].max()
    q = np.where(a.f < 0, 0, a.f)
    tu = uvrect[0] + (u[q] - u0) / (u1 - u0) * (uvrect[2] - uvrect[0])
    tw = uvrect[1] + (w[q] - w0) / (w1 - w0) * (uvrect[3] - uvrect[1])
    a.uv = np.stack([tu, tw], -1)
    a.col = None
    return Grp([a, b])


def compact(p):
    """去掉没用到的顶点"""
    used = np.unique(p.f[p.f >= 0])
    if len(used) == len(p.v):
        return p
    mp = np.full(len(p.v), -1)
    mp[used] = np.arange(len(used))
    p.v, p.g = p.v[used], p.g[used]
    if p.nv is not None:
        p.nv = p.nv[used]
    if p.sh is not None:
        p.sh = p.sh[used]
    p.f = np.where(p.f >= 0, mp[np.where(p.f >= 0, p.f, 0)], -1)
    return p
