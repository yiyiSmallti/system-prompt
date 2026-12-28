"""几何小工具：把三角面攒成数组，最后一次写进 Blender。

坐标用 Blender 的（x 东、y 北、z 上）。构件自己的局部坐标：墙沿 x，正面朝 -y，z=0 是地面。
每个面记：材质、UV、是否平滑、随风摆动量（逐点）、一个小编号 b（摆放时换成随机数，给每扇窗、每块招牌）。
"""
import math
import numpy as np
import bpy                               # noqa  要先导入 bpy 才有 mathutils
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

U = 6.6                                  # 饰条图横向一幅 = 6.6 米
MATS = ['M_Arch', 'M_Floor', 'M_Window', 'M_Sky', 'M_Sign', 'M_Prop', 'M_Cloth', 'M_Glass', 'M_Plaster', 'M_Paper',
        'M_Leaf', 'M_Stele', 'M_Crack', 'M_Clock', 'M_Cloud', 'M_Lamp']
MID = {m: i for i, m in enumerate(MATS)}
RECT = {}; TRIM = {}                     # 由 build.py 填：图集位置、饰条位置


def strip(name): return TRIM[name]
def rect(atlas, name): return RECT[atlas][name]


class Geo:
    def __init__(s):
        s.V = []; s.F = []; s.T = []; s.M = []; s.S = []; s.G = []; s.B = []; s.nv = 0; s.nf = 0; s._d = None

    def add(s, v, f, uv, mat='M_Arch', smooth=False, sway=None, b=0):
        v = np.asarray(v, np.float64).reshape(-1, 3); f = np.asarray(f, np.int64).reshape(-1, 3); uv = np.asarray(uv, np.float64).reshape(-1, 3, 2)
        assert len(f) == len(uv), (len(f), len(uv))
        s.V.append(v); s.F.append(f + s.nv); s.T.append(uv); s.M.append(np.full(len(f), MID[mat], np.int32)); s.S.append(np.full(len(f), smooth, bool))
        s.G.append(np.zeros(len(v)) if sway is None else np.broadcast_to(np.asarray(sway, float), (len(v),)).copy()); s.B.append(np.full(len(f), b, float)); s.nv += len(v); s.nf += len(f); s._d = None

    def arrays(s):
        if s._d is None:
            if not s.V: return None
            s._d = [np.concatenate(x) for x in (s.V, s.F, s.T, s.M, s.S, s.G, s.B)]
            s.V, s.F, s.T, s.M, s.S, s.G, s.B = [[x] for x in s._d]
        return s._d

    def put(s, part, x=0, y=0, z=0, rot=0, sc=1, mirror=False, tilt=0, b=None):
        """把另一个构件摆进来。rot 绕 z 的角度（度），tilt 先绕 x，mirror 先沿 x 镜像。b 是把小编号换成随机数的函数。"""
        d = part.arrays()
        if d is None: return s
        V, F, T, M, S, G, B = d; V = V * np.asarray(sc, float); F = F.copy(); T = T.copy()
        if mirror: V = V * (-1, 1, 1); F = F[:, ::-1]; T = T[:, ::-1]
        if tilt: c, q = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); V = V @ np.array([[1, 0, 0], [0, c, q], [0, -q, c]])
        if rot: c, q = math.cos(math.radians(rot)), math.sin(math.radians(rot)); V = V @ np.array([[c, q, 0], [-q, c, 0], [0, 0, 1]])
        V = V + (x, y, z)
        if b is not None: ids, inv = np.unique(B, return_inverse=True); B = np.array([b() for _ in ids])[inv]
        s.V.append(V); s.F.append(F + s.nv); s.T.append(T); s.M.append(M); s.S.append(S); s.G.append(G); s.B.append(B); s.nv += len(V); s.nf += len(F); s._d = None
        return s

    def warp(s, fn):
        """逐点变形。"""
        s.arrays(); V = fn(s._d[0]); s._d[0] = V; s.V = [V]; return s


# ---------------------------------------------------------------- 基本面
def quad(g, p0, p1, p2, p3, st='white', mat='M_Arch', uv=None, u0=0., vr=(0, 1), **k):
    """逆时针四点；a→b 是横向，a→d 是竖向。st 给饰条名（横向按米、竖向撑满），或 uv 直接给四角。"""
    P_ = np.array([p0, p1, p2, p3], float)
    if uv is None:
        v0, v1 = TRIM[st]; h = v1 - v0; lo, hi = v0 + h * vr[0], v0 + h * vr[1]; w = np.linalg.norm(P_[1] - P_[0]) / U; w2 = np.linalg.norm(P_[2] - P_[3]) / U
        uv = [(u0, lo), (u0 + w, lo), (u0 + w2, hi), (u0, hi)]
    uv = np.array(uv, float); g.add(P_, [(0, 1, 2), (0, 2, 3)], [uv[[0, 1, 2]], uv[[0, 2, 3]]], mat, **k)


def rquad(g, p0, p1, p2, p3, atlas, name, mat, flip=False, sub=None, **k):
    """贴图集里的一块。sub=(u0,v0,u1,v1) 只取其中一部分。"""
    u0, v0, u1, v1 = RECT[atlas][name]
    if sub: w, h = u1 - u0, v1 - v0; u0, v0, u1, v1 = u0 + w * sub[0], v0 + h * sub[1], u0 + w * sub[2], v0 + h * sub[3]
    if flip: u0, u1 = u1, u0
    quad(g, p0, p1, p2, p3, mat=mat, uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], **k)


def box(g, x0, x1, y0, y1, z0, z1, st='white', mat='M_Arch', bev=.02, skip='b', top=None, u0=0., uvr=None, b=0, smooth=False):
    """倒角长方体。skip：b 底 t 顶 f 前(-y) k 后(+y) l 左(-x) r 右(+x)。st 可给字典按面换饰条；uvr=(图集,名) 则每面都用同一小块。"""
    lo = (x0, y0, z0); hi = (x1, y1, z1); names = {(0, -1): 'l', (0, 1): 'r', (1, -1): 'f', (1, 1): 'k', (2, -1): 'b', (2, 1): 't'}
    here = {q: n not in skip for q, n in names.items()}; bev = min(bev, .45 * min(x1 - x0, y1 - y0, z1 - z0))
    V = []; F = []; T = []; idx = {}
    def sname(q):
        if q == (2, 1) and top: return top
        return st if isinstance(st, str) else st.get(names[q], st['*'])
    def vert(q, c):
        k = (q, c)
        if k not in idx:
            p = [0, 0, 0]
            for a in range(3):
                e = hi[a] if c[a] > 0 else lo[a]
                p[a] = e if a == q[0] else e - c[a] * (bev if here[(a, c[a])] else 0)
            idx[k] = len(V); V.append(p)
        return idx[k]
    def uvof(p, q, t=None):
        if uvr:
            r = RECT[uvr[0]][uvr[1]]; a, bb = [(1, 2), (0, 2), (0, 1)][q[0]]
            fx = (p[a] - lo[a]) / max(1e-6, hi[a] - lo[a]); fz = (p[bb] - lo[bb]) / max(1e-6, hi[bb] - lo[bb]); return (r[0] + (r[2] - r[0]) * fx, r[1] + (r[3] - r[1]) * fz)
        v0, v1 = TRIM[sname(q)]
        if t is not None: return (u0 + (p[0] + p[1]) / U, v0 + (v1 - v0) * t)
        if q[0] == 2: return (u0 + p[0] / U, v0 + (v1 - v0) * (.55 + .4 * (p[1] - y0) / max(1e-6, y1 - y0)))
        return (u0 + (p[1] if q[0] == 0 else p[0]) / U, v0 + (v1 - v0) * (p[2] - z0) / max(1e-6, z1 - z0))
    def tri(ids, n, q, t=None):
        a, bb, c = (np.array(V[i], float) for i in ids)
        if np.dot(np.cross(bb - a, c - a), n) < 0: ids = ids[::-1]
        F.append(ids); T.append([uvof(V[i], q, t) for i in ids])
    S = (-1, 1)
    for q, on in here.items():
        if not on: continue
        a = q[0]; o = [i for i in range(3) if i != a]; n = np.zeros(3); n[a] = q[1]
        cs = []
        for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)): c = [0, 0, 0]; c[a] = q[1]; c[o[0]] = s1; c[o[1]] = s2; cs.append(vert(q, tuple(c)))
        tri([cs[0], cs[1], cs[2]], n, q); tri([cs[0], cs[2], cs[3]], n, q)
    if bev > 0:
        for a in range(3):
            o = [i for i in range(3) if i != a]
            for s1 in S:
                for s2 in S:
                    q1, q2 = (o[0], s1), (o[1], s2)
                    if not (here[q1] and here[q2]): continue
                    c1 = [0, 0, 0]; c1[o[0]] = s1; c1[o[1]] = s2; c1[a] = -1; c2 = list(c1); c2[a] = 1; c1, c2 = tuple(c1), tuple(c2); n = np.zeros(3); n[o[0]] = s1; n[o[1]] = s2
                    A, B_, C, D = vert(q1, c1), vert(q1, c2), vert(q2, c2), vert(q2, c1); qq = q1 if q1[0] != 2 else q2
                    tri([A, B_, C], n, qq, .97); tri([A, C, D], n, qq, .97)
        for c in ((i, j, k) for i in S for j in S for k in S):
            qs = [(a, c[a]) for a in range(3)]
            if all(here[q] for q in qs): tri([vert(q, c) for q in qs], np.array(c, float), qs[1], .97)
    g.add(V, F, T, mat, smooth=smooth, b=b)


def extrude(g, prof, x0, x1, sts, mat='M_Arch', u0=0., caps=False, cap_st='white', b=0):
    """竖剖面 [(y,z)...] 沿 x 挤出。走向：正面自下而上 → 顶 → 背面自上而下，法线就朝外。sts 每段一个饰条名（None 跳过）。"""
    if isinstance(sts, str): sts = [sts] * (len(prof) - 1)
    for (p, q, st) in zip(prof, prof[1:], sts):
        if st is None: continue
        m = mat
        if isinstance(st, tuple): m, st = st
        v0, v1 = TRIM[st]; dy, dz = q[0] - p[0], q[1] - p[1]
        if abs(dz) >= abs(dy) * .6: a, c = (v0, v1) if dz > 0 else (v1, v0)
        else: a, c = v0 + (v1 - v0) * .7, v0 + (v1 - v0) * .98
        uv = [(u0 + x0 / U, a), (u0 + x1 / U, a), (u0 + x1 / U, c), (u0 + x0 / U, c)]
        quad(g, (x0, *p), (x1, *p), (x1, *q), (x0, *q), mat=m, uv=uv, b=b)
    if caps:
        loop = list(prof); 
        if math.dist(loop[0], loop[-1]) < 1e-6: loop = loop[:-1]
        tris = tessellate_polygon([[Vector((y, z, 0)) for y, z in loop]]); v0, v1 = TRIM[cap_st]; zs = [z for _, z in loop]; z0, z1 = min(zs), max(zs)
        for x, s in ((x0, -1), (x1, 1)):
            V = [(x, y, z) for y, z in loop]; F = []; T = []
            for t in tris:
                a, bb, c = (np.array(V[i]) for i in t); n = np.cross(bb - a, c - a)
                if n[0] * s < 0: t = t[::-1]
                F.append(t); T.append([(u0 + V[i][1] / U, v0 + (v1 - v0) * (V[i][2] - z0) / max(1e-6, z1 - z0)) for i in t])
            g.add(V, F, T, mat, b=b)


# ---------------------------------------------------------------- 平面图形
def arch_path(w, sill, spring, rise, n=10, cx=0.):
    """拱形洞口的边：左下 → 上 → 过拱顶 → 右下（开口的折线，(x,z)）。"""
    p = [(cx - w / 2, sill)]
    for i in range(n + 1): a = math.pi * (1 - i / n); p.append((cx + math.cos(a) * w / 2, spring + math.sin(a) * rise))
    p.append((cx + w / 2, sill)); return p


def rrect(x0, x1, z0, z1, r, n=3):
    """圆角矩形，逆时针。"""
    out = []
    for cx, cz, a0 in ((x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)):
        for i in range(n + 1): a = math.radians(a0 + 90 * i / n); out.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return out


def circle(cx, cz, r, n=24, a0=0.): return [(cx + r * math.cos(a0 + i / n * math.tau), cz + r * math.sin(a0 + i / n * math.tau)) for i in range(n)]


def area2(l): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(l, l[1:] + l[:1])) / 2


def inset(loop, d):
    """逆时针多边形向里缩 d。"""
    n = len(loop); out = []
    for i in range(n):
        p0, p1, p2 = (np.array(loop[(i + k) % n], float) for k in (-1, 0, 1)); e1 = p1 - p0; e2 = p2 - p1; e1 /= np.linalg.norm(e1) + 1e-12; e2 /= np.linalg.norm(e2) + 1e-12
        n1 = np.array([-e1[1], e1[0]]); n2 = np.array([-e2[1], e2[0]]); m = n1 + n2; L = np.dot(m, m)
        out.append(tuple(p1 + m * (2 * d / L if L > .3 else d)))
    return out


def uv_trim(st, z0, z1, u0=0.):
    v0, v1 = TRIM[st]; return lambda x, z: (u0 + x / U, v0 + (v1 - v0) * (z - z0) / max(1e-6, z1 - z0))


def uv_rect(atlas, name, box_, flip=False, sub=None):
    u0, v0, u1, v1 = RECT[atlas][name]; x0, x1, z0, z1 = box_
    if sub: w, h = u1 - u0, v1 - v0; u0, v0, u1, v1 = u0 + w * sub[0], v0 + h * sub[1], u0 + w * sub[2], v0 + h * sub[3]
    if flip: u0, u1 = u1, u0
    return lambda x, z: (u0 + (u1 - u0) * (x - x0) / (x1 - x0), v0 + (v1 - v0) * (z - z0) / (z1 - z0))


def face(g, outer, y, uvf, mat='M_Arch', holes=(), back=False, b=0):
    """(x,z) 平面上的多边形，正面朝 -y（back 则朝 +y），可带洞。"""
    loops = [list(outer)] + [list(h) for h in holes]; pts = [p for l in loops for p in l]
    tris = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in l] for l in loops]); F = []; T = []
    for t in tris:
        a, bb, c = (pts[i] for i in t); s = (bb[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (bb[1] - a[1])
        if abs(s) < 1e-9: continue
        if (s < 0) != back: t = t[::-1]
        F.append(tuple(t)); T.append([uvf(*pts[i]) for i in t])
    g.add([(p[0], y, p[1]) for p in pts], F, T, mat, b=b)


def reveal(g, path, y0, y1, st='pearl', mat='M_Arch', closed=False, inward=True, b=0, smooth=False):
    """沿折线从 y0 到 y1 的侧壁。inward：朝洞里（洞壁）；否则朝外（板的侧边）。path 走向 = 左下→上→右下。"""
    p = list(path) + ([path[0]] if closed else []); v0, v1 = TRIM[st]; s = 0
    for a, bb in zip(p, p[1:]):
        L = math.dist(a, bb)
        if L < 1e-6: continue
        q = [(a[0], y0, a[1]), (a[0], y1, a[1]), (bb[0], y1, bb[1]), (bb[0], y0, bb[1])]; uv = [(s / U, v0), (s / U, v1), ((s + L) / U, v1), ((s + L) / U, v0)]; s += L
        if not inward: q = q[::-1]; uv = uv[::-1]
        quad(g, *q, mat=mat, uv=uv, b=b, smooth=smooth)


def plate(g, loop, y0, y1, uvf, mat='M_Arch', side='white', side_mat='M_Arch', bev=.02, back=None, b=0):
    """一块板：正面在 y0（朝 -y），带倒角和侧边；back 给背面 (uvf, mat) 或 None。"""
    if area2(loop) < 0: loop = loop[::-1]
    inn = inset(loop, bev) if bev else loop; face(g, inn, y0, uvf, mat, b=b); v0, v1 = TRIM[side]; n = len(loop); s = 0
    for i in range(n):
        a, bb, c, d = loop[i], loop[(i + 1) % n], inn[(i + 1) % n], inn[i]; L = math.dist(a, bb)
        if bev: quad(g, (a[0], y0 + bev, a[1]), (bb[0], y0 + bev, bb[1]), (c[0], y0, c[1]), (d[0], y0, d[1]), mat=side_mat, uv=[(s, v0 + (v1 - v0) * .9)] * 2 + [(s, v1)] * 2, b=b)
        quad(g, (a[0], y1, a[1]), (bb[0], y1, bb[1]), (bb[0], y0 + bev, bb[1]), (a[0], y0 + bev, a[1]), mat=side_mat, uv=[(s, v0), (s + L / U, v0), (s + L / U, v0 + (v1 - v0) * .9), (s, v0 + (v1 - v0) * .9)], b=b); s += L / U
    if back: face(g, loop, y1, back[0], back[1], back=True, b=b)


# ---------------------------------------------------------------- 放样、车削、管
def sweep(g, prof, O, Y, Z, sts, mat='M_Arch', closed=False, smooth=False, b=0, u0=0.):
    """剖面 [(y, ρ)...] 沿一串坐标架走。O 原点，Y、Z 是剖面两轴；行进方向须等于 Y×Z。"""
    O, Y, Z = (np.asarray(a, float) for a in (O, Y, Z)); n = len(O); m = len(prof)
    if isinstance(sts, str): sts = [sts] * (m - 1)
    R = np.stack([O + p[0] * Y + p[1] * Z for p in prof], 1); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))]); L = n if closed else n - 1
    if closed: s = np.append(s, s[-1] + np.linalg.norm(O[0] - O[-1]))
    for j, st in enumerate(sts):
        if st is None: continue
        mm = mat
        if isinstance(st, tuple): mm, st = st
        v0, v1 = TRIM[st]; V = np.concatenate([R[:, j], R[:, j + 1]]); F = []; T = []
        for i in range(L):
            k = (i + 1) % n; a, bb, c, d = i, k, n + k, n + i; ua, ub = u0 + s[i] / U, u0 + s[i + 1] / U
            F += [(a, bb, c), (a, c, d)]; T += [[(ua, v0), (ub, v0), (ub, v1)], [(ua, v0), (ub, v1), (ua, v1)]]
        g.add(V, F, T, mm, smooth=smooth, b=b)


def path_frames(path, y=0.):
    """(x,z) 折线的坐标架：Y=+y，Z=折线左侧（洞口外侧）。用角平分，直角处不变细。"""
    P_ = np.array(path, float); n = len(P_); O = np.zeros((n, 3)); Z = np.zeros((n, 3))
    for i in range(n):
        d1 = P_[i] - P_[i - 1] if i else P_[1] - P_[0]; d2 = P_[i + 1] - P_[i] if i < n - 1 else d1
        if np.linalg.norm(d1) < 1e-9: d1 = d2
        if np.linalg.norm(d2) < 1e-9: d2 = d1
        d1 = d1 / np.linalg.norm(d1); d2 = d2 / np.linalg.norm(d2); a = np.array([-d1[1], d1[0]]); c = np.array([-d2[1], d2[0]]); m = a + c; L = np.dot(m, m); m = m * (2 / L) if L > .3 else a
        O[i] = (P_[i][0], y, P_[i][1]); Z[i] = (m[0], 0, m[1])
    return O, np.tile((0., 1., 0.), (n, 1)), Z


def moulding(g, path, prof, sts, y=0., b=0, smooth=False, mat='M_Arch'):
    O, Y, Z = path_frames(path, y); sweep(g, prof, O, Y, Z, sts, b=b, smooth=smooth, mat=mat)


def lathe(g, prof, n=12, sts='white', mat='M_Arch', smooth=True, whole=False, a0=0., a1=math.tau, x=0., y=0., b=0, fitu=None, cap=False):
    """绕 z 转一圈。prof 外侧自下而上 [(r,z)]。whole：剖面方向也平滑（球、圆顶）。"""
    full = abs(a1 - a0 - math.tau) < 1e-6; an = np.linspace(a0, a1, n + 1); c, s = np.cos(an), np.sin(an); m = len(prof)
    if isinstance(sts, str): sts = [sts] * (m - 1)
    if whole:
        V = np.array([(x + r * c[i], y + r * s[i], z) for r, z in prof for i in range(n if full else n + 1)]); w = n if full else n + 1
    L = np.concatenate([[0], np.cumsum([math.dist(prof[i], prof[i + 1]) for i in range(m - 1)])])
    F = []; T = []; VV = []; mm0 = None
    for j in range(m - 1):
        st = sts[j]
        if st is None: continue
        mm = mat
        if isinstance(st, tuple): mm, st = st
        v0, v1 = TRIM[st]; (r0, z0), (r1, z1) = prof[j], prof[j + 1]
        if whole: k0 = .34 if st == 'gold' else 0; va, vb = [v0 + (v1 - v0) * (k0 + (1 - k0) * q / L[-1]) for q in (L[j], L[j + 1])]          # 金球从亮一点的地方铺起
        elif abs(z1 - z0) >= abs(r1 - r0) * .5: va, vb = (v0, v1) if z1 > z0 else (v1, v0)
        else: va, vb = v0 + (v1 - v0) * .6, v0 + (v1 - v0) * .97
        per = (max(r0, r1) * math.tau) if fitu is None else fitu
        V = whole and None; FF = []; TT = []; base = 0
        if not whole: Vv = np.array([(x + r * c[i], y + r * s[i], z) for r, z in ((r0, z0), (r1, z1)) for i in range(n + 1)])
        for i in range(n):
            ua, ub = (i / n) * per / U, ((i + 1) / n) * per / U
            if whole: k = (i + 1) % w; q = (j * w + i, j * w + k, (j + 1) * w + k, (j + 1) * w + i)
            else: q = (i, i + 1, n + 1 + i + 1, n + 1 + i)
            if r0 > 1e-6: FF.append((q[0], q[1], q[2])); TT.append([(ua, va), (ub, va), (ub, vb)])
            if r1 > 1e-6: FF.append((q[0], q[2], q[3])); TT.append([(ua, va), (ub, vb), (ua, vb)])
        if whole: F += FF; T += TT; mm0 = mm
        else: g.add(Vv, FF, TT, mm, smooth=smooth, b=b)
    if whole:
        V = np.array([(x + r * c[i], y + r * s[i], z) for r, z in prof for i in range(w)]); g.add(V, F, T, mm0 or mat, smooth=smooth, b=b)


def ball(g, x, y, z, r, st='gold', n=10, m=6, mat='M_Arch', b=0, half=False):
    a = [math.pi * (i / m - .5) for i in range(m + 1)] if not half else [math.pi / 2 * i / m for i in range(m + 1)]
    lathe(g, [(max(0, r * math.cos(t)) if abs(math.cos(t)) > 1e-6 else 0, z + r * math.sin(t)) for t in a], n, st, mat, whole=True, x=x, y=y, b=b)


def tube(g, pts, r, n=8, st='silver', mat='M_Arch', closed=False, b=0, smooth=True, rs=None, caps=False, vr=(0, 1), sway=None, urep=None):
    """沿折线的圆管。"""
    P_ = np.array(pts, float); m = len(P_); D = np.zeros_like(P_)
    for i in range(m):
        a = P_[i] - P_[i - 1] if (i or closed) else P_[1] - P_[0]; c = P_[(i + 1) % m] - P_[i] if (i < m - 1 or closed) else a; a = a / (np.linalg.norm(a) + 1e-12); c = c / (np.linalg.norm(c) + 1e-12); d = a + c; D[i] = d / (np.linalg.norm(d) + 1e-12) if np.linalg.norm(d) > 1e-6 else a
    up = np.array([0, 0, 1.]) if abs(D[0][2]) < .9 else np.array([1., 0, 0]); X = np.cross(D[0], up); X /= np.linalg.norm(X); an = np.arange(n) / n * math.tau; V = []; 
    for i in range(m):
        X = X - D[i] * np.dot(X, D[i]); X /= np.linalg.norm(X); Y = np.cross(D[i], X); rr = r if rs is None else rs[i]
        V += [P_[i] + rr * (math.cos(t) * X + math.sin(t) * Y) for t in an]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]); v0, v1 = TRIM[st]; v0, v1 = v0 + (v1 - v0) * vr[0], v0 + (v1 - v0) * vr[1]; F = []; T = []; L = m if closed else m - 1; s = np.append(s, s[-1] + np.linalg.norm(P_[0] - P_[-1]))
    q = urep or U
    for i in range(L):
        for j in range(n):
            a, bb, c, d = i * n + j, i * n + (j + 1) % n, ((i + 1) % m) * n + (j + 1) % n, ((i + 1) % m) * n + j; f = lambda t: v0 + (v1 - v0) * (1 - abs(2 * (t % 1) - 1)); va, vb = f(j / n), f((j + 1) / n if j + 1 < n else 0)
            F += [(a, bb, c), (a, c, d)]; T += [[(s[i] / q, va), (s[i] / q, vb), (s[i + 1] / q, vb)], [(s[i] / q, va), (s[i + 1] / q, vb), (s[i + 1] / q, va)]]
    if caps and not closed:
        for i0, sg in ((0, -1), ((m - 1) * n, 1)):
            for j in range(1, n - 1): t = (i0, i0 + j, i0 + j + 1); F.append(t if sg > 0 else t[::-1]); T.append([(0, v1)] * 3)
    g.add(V, F, T, mat, smooth=smooth, b=b, sway=sway)


def sheet(g, V, uv, mat, smooth=True, two=False, b=0, sway=None):
    """(行, 列) 网格曲面；行自下而上、列自左而右时法线朝 -y。two 则再贴一层背面（错开 6 毫米）。"""
    V = np.asarray(V, float); R, C = V.shape[:2]; uv = np.asarray(uv, float); F = []; T = []
    for i in range(R - 1):
        for j in range(C - 1):
            a, bb, c, d = i * C + j, i * C + j + 1, (i + 1) * C + j + 1, (i + 1) * C + j; F += [(a, bb, c), (a, c, d)]; T += [[uv[i, j], uv[i, j + 1], uv[i + 1, j + 1]], [uv[i, j], uv[i + 1, j + 1], uv[i + 1, j]]]
    sw = None if sway is None else np.asarray(sway).reshape(-1); g.add(V.reshape(-1, 3), F, T, mat, smooth=smooth, b=b, sway=sw)
    if two:
        N = np.zeros_like(V.reshape(-1, 3)); W = V.reshape(-1, 3)
        for f in F: n = np.cross(W[f[1]] - W[f[0]], W[f[2]] - W[f[0]]); N[list(f)] += n
        N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; g.add(W - N * .006, [f[::-1] for f in F], [t[::-1] for t in T], mat, smooth=smooth, b=b, sway=sw)


def card(g, c, w, h, rot, atlas, name, mat='M_Leaf', tilt=0., sway=(0, 0), two=True, flip=False):
    """一张片（叶丛、花、纸）。c 是底边中点；rot 度；sway=(底, 顶)。"""
    a = math.radians(rot); X = np.array([math.cos(a), math.sin(a), 0.]); Yd = np.array([-math.sin(a), math.cos(a), 0.]); t = math.radians(tilt); Zd = np.array([0, 0, math.cos(t)]) + Yd * math.sin(t); c = np.array(c, float)
    p = [c - X * w / 2, c + X * w / 2, c + X * w / 2 + Zd * h, c - X * w / 2 + Zd * h]; r = RECT[atlas][name]; u0, v0, u1, v1 = r
    if flip: u0, u1 = u1, u0
    uv = np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]); sw = [sway[0], sway[0], sway[1], sway[1]]
    g.add(p, [(0, 1, 2), (0, 2, 3)], [uv[[0, 1, 2]], uv[[0, 2, 3]]], mat, sway=sw)
    if two: n = np.cross(X, Zd); q = [x - n * .008 for x in p]; g.add(q, [(2, 1, 0), (3, 2, 0)], [uv[[2, 1, 0]], uv[[3, 2, 0]]], mat, sway=sw)


# ---------------------------------------------------------------- SDF 雕塑（石膏手臂、人像、云团）
def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)


def sd_cap(P_, a, b, r0, r1):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; t = np.clip(((P_ - a) @ d) / max(1e-12, d @ d), 0, 1); return np.linalg.norm(P_ - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)


def sd_ell(P_, c, r, R=None):
    q = P_ - np.asarray(c, float)
    if R is not None: q = q @ np.asarray(R).T
    r = np.asarray(r, float); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return np.where(k1 > 1e-9, k0 * (k0 - 1) / np.maximum(k1, 1e-9), -r.min())


def surface(fn, lo, hi, h):
    """surface nets：把有向距离场变成平滑网格。"""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1; ax = [lo[i] + np.arange(n[i]) * h for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); f = fn(G); s = f < 0
    m = n - 1; acc = np.zeros((*m, 3)); cnt = np.zeros(m); off = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    sl = lambda o: tuple(slice(o[i], o[i] + m[i]) for i in range(3))
    for a in off:
        for d in range(3):
            if a[d]: continue
            c = list(a); c[d] = 1; fa, fb = f[sl(a)], f[sl(c)]; x = (fa < 0) != (fb < 0); t = np.where(x, fa / np.where(x, fa - fb, 1), 0); p = np.zeros((*m, 3)); p[...] = a; p[..., d] += t; acc += p * x[..., None]; cnt += x
    on = cnt > 0; idx = np.full(m, -1); idx[on] = np.arange(on.sum()); cell = np.argwhere(on); V = (acc[on] / cnt[on][:, None] + cell) * h + lo; Q = []
    for d in range(3):
        e, w = [i for i in range(3) if i != d]; A = [slice(None)] * 3; B = [slice(None)] * 3; A[d] = slice(0, m[d]); B[d] = slice(1, m[d] + 1); x = s[tuple(A)] != s[tuple(B)]; I = np.argwhere(x); I = I[(I[:, e] > 0) & (I[:, w] > 0) & (I[:, e] < m[e]) & (I[:, w] < m[w])]
        if not len(I): continue
        def at(de, dw): J = I.copy(); J[:, e] -= de; J[:, w] -= dw; return idx[tuple(J.T)]
        q = np.stack([at(1, 1), at(0, 1), at(0, 0), at(1, 0)], 1); flip = s[tuple(I.T)]; q[flip if d != 1 else ~flip] = q[flip if d != 1 else ~flip][:, ::-1]; Q.append(q)
    Q = np.concatenate(Q); Q = Q[(Q >= 0).all(1)]; F = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    if (np.einsum('ij,ij->i', a, np.cross(b, c)).sum()) < 0: F = F[:, ::-1]
    return V, F


def decimate(V, F, target):
    import bpy
    if len(F) <= target: return V, F
    me = bpy.data.meshes.new('t'); me.from_pydata(V.tolist(), [], F.tolist()); ob = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(ob); m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = target / len(F); m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); r = e.to_mesh(); r.calc_loop_triangles(); W = np.empty(len(r.vertices) * 3); r.vertices.foreach_get('co', W); T = np.empty(len(r.loop_triangles) * 3, np.int32); r.loop_triangles.foreach_get('vertices', T); e.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return W.reshape(-1, 3).astype(float), T.reshape(-1, 3).astype(np.int64)


def sculpt(g, fn, lo, hi, h, target, mat='M_Plaster', uv='plaster', smooth=True, b=0):
    V, F = decimate(*surface(fn, lo, hi, h), target)
    if mat == 'M_Cloud': T = np.stack([V[:, 0] * .06 + V[:, 1] * .02, V[:, 2] * .06 + V[:, 1] * .05], 1)
    else:
        u0, v0, u1, v1 = RECT['props'][uv]; a, c = V.min(0), V.max(0); q = (V - a) / np.maximum(c - a, 1e-6); T = np.stack([u0 + (u1 - u0) * (.1 + .8 * q[:, 0]), v0 + (v1 - v0) * (.1 + .8 * q[:, 2])], 1)
    g.add(V, F, T[F], mat, smooth=smooth, b=b); return V, F
