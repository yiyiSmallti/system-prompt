"""静默书库：建模工具库（纯 numpy，不依赖 bpy）。

所有图元都写进 Geo 的四边形缓冲；局部坐标约定统一：x 向右、y 向上、z 朝观看者，右手系。
墙面模块和家具都用这套约定，Frame 负责变换到 Blender 世界坐标（x 东、y 北、z 上）。
"""
import math, random
import numpy as np
from contextlib import contextmanager

UPV = np.array([0.0, 0.0, 1.0])

class Frame:
    __slots__ = ('o', 'x', 'y', 'z')
    def __init__(s, o, x, y, z): s.o = np.asarray(o, float); s.x = np.asarray(x, float); s.y = np.asarray(y, float); s.z = np.asarray(z, float)
    def p(s, a, b, c): return s.o + s.x * a + s.y * b + s.z * c
    def d(s, a, b, c): return s.x * a + s.y * b + s.z * c
    def pts(s, A): A = np.asarray(A, float); return s.o + A[..., 0:1] * s.x + A[..., 1:2] * s.y + A[..., 2:3] * s.z
    def dirs(s, A): A = np.asarray(A, float); return A[..., 0:1] * s.x + A[..., 1:2] * s.y + A[..., 2:3] * s.z
    def at(s, a=0, b=0, c=0, yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
        """yaw 绕 y（正值把正面转向右手边），pitch 绕 x（正值顶部后仰），roll 绕 z。"""
        o = s.p(a, b, c); x, y, z = s.x, s.y, s.z
        if yaw: t = math.radians(yaw); x, z = x * math.cos(t) - z * math.sin(t), x * math.sin(t) + z * math.cos(t)
        if pitch: t = math.radians(pitch); y, z = y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)
        if roll: t = math.radians(roll); x, y = x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t)
        return Frame(o, x * scale, y * scale, z * scale)

def facing(x, y, z, yaw):
    """世界点 (x 东, y 北, z 上)，正面朝 Unity 航向 yaw（0 北、90 东）。"""
    a = math.radians(yaw); n = np.array([math.sin(a), math.cos(a), 0.0]); return Frame((x, y, z), np.cross(UPV, n), UPV, n)

FULL = {'edge', 'crown', 'frieze', 'panel', 'pilaster', 'brass', 'iron', 'felt', 'blue', 'wine', 'stone'}
MATS = ['M_Books', 'M_Trim', 'M_Cards', 'M_Mail', 'M_FloorWood', 'M_FloorDeep', 'M_FloorNight', 'M_Carpet', 'M_Foliage', 'M_Glow', 'M_Sign', 'M_Glass', 'M_Beam']
MI = {m: i for i, m in enumerate(MATS)}

class Buf:
    def __init__(s, cap=512):
        s.n = 0; s.P = np.zeros((cap, 4, 3)); s.N = np.zeros((cap, 4, 3), np.float32); s.UV = np.zeros((cap, 4, 2), np.float32); s.C = np.ones((cap, 4, 3), np.float32); s.M = np.zeros(cap, np.int32); s.S = np.zeros(cap, bool)
    def need(s, k):
        cap = len(s.M)
        if s.n + k <= cap: return
        new = max(cap * 2, s.n + k)
        for a in ('P', 'N', 'UV', 'C', 'M', 'S'):
            old = getattr(s, a); arr = np.zeros((new,) + old.shape[1:], old.dtype); arr[:s.n] = old[:s.n]; setattr(s, a, arr)
    def keep(s, m):
        """只留 m 为真的四边形，次序不变。"""
        k = int(m.sum())
        for a in ('P', 'N', 'UV', 'C', 'M', 'S'): v = getattr(s, a); v[:k] = v[:s.n][m]
        s.n = k

class Geo:
    def __init__(s, atlas):
        s.a = atlas; s.bufs = {}; s.cur = 'V'; s.origin = {}; s.rng = random.Random(20260417)                            # 没指定随机源的小件用它，保证重跑一致
        s.st = {k: (1 - b + 1.6 / 2048, 1 - a - 1.6 / 2048, (b - a) * 2048 / 512.0) for k, (a, b) in atlas['trim'].items()}
    @contextmanager
    def on(s, name, origin):
        old = s.cur; s.cur = name; s.origin[name] = tuple(float(v) for v in origin)
        try: yield
        finally: s.cur = old
    # ------------------------------------------------------------ 底层
    def quads(s, P, UV, mat, ao=1.0, N=None, g=0.0, b=0.0):
        P = np.asarray(P, float).reshape(-1, 4, 3); k = len(P); B = s.bufs.setdefault(s.cur, Buf()); B.need(k); n = B.n
        B.P[n:n + k] = P; B.UV[n:n + k] = np.asarray(UV, np.float32).reshape(-1, 4, 2)
        B.C[n:n + k, :, 0] = np.clip(ao, 0, 1); B.C[n:n + k, :, 1] = g; B.C[n:n + k, :, 2] = b; B.M[n:n + k] = MI[mat]
        if N is not None: B.N[n:n + k] = np.asarray(N, np.float32).reshape(-1, 4, 3); B.S[n:n + k] = True
        B.n += k
    def quad(s, F, a, b, c, d, uv, mat='M_Trim', ao=1.0, g=0.0, bb=0.0, N=None):
        """四个局部点（从正面看逆时针）；uv 是四角或 (u0,v0,u1,v1)。"""
        P = np.array([F.p(*a), F.p(*b), F.p(*c), F.p(*d)])
        if len(uv) == 4 and not hasattr(uv[0], '__len__'): u0, v0, u1, v1 = uv; uv = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
        s.quads(P, uv, mat, ao, None if N is None else np.array([F.d(*n) for n in N]), g, bb)
    def tri(s, F, a, b, c, uv, mat='M_Trim', ao=1.0, N=None, g=0.0): s.quad(F, a, b, c, c, (uv[0], uv[1], uv[2], uv[2]), mat, ao if not hasattr(ao, '__len__') else (ao[0], ao[1], ao[2], ao[2]), g, 0.0, None if N is None else (N[0], N[1], N[2], N[2]))
    def suv(s, strip, W, H, rng=None, u0=None, scale=1.0, fit=None):
        """装饰条 UV：U 沿较长边。W 是第一条边长，H 是第二条边长，返回四角 uv。fit=整数时铺满整数个图案。"""
        v0, v1, sh = s.st[strip]; r = rng or s.rng; long, short = (W, H) if W >= H else (H, W)
        if strip in FULL: k = max(0.35, short / sh) if fit is None else 1.0
        else:
            k = scale
            if short < sh * k: d = (v1 - v0) * short / (sh * k); o = r.random() * ((v1 - v0) - d); v0, v1 = v0 + o, v0 + o + d
            else: k = max(k, min(2.4, short / sh))
        a = r.random() if u0 is None else u0; b = a + (long / (4.0 * k) if fit is None else fit)
        return ((a, v0), (b, v0), (b, v1), (a, v1)) if W >= H else ((a, v1), (a, v0), (b, v0), (b, v1))
    # ------------------------------------------------------------ 盒子
    def face(s, F, a, b, c, d, strip, ao=1.0, rng=None, mat='M_Trim', **kw):
        W = math.dist(a, b); H = math.dist(b, c); s.quad(F, a, b, c, d, s.suv(strip, W, H, rng, **kw), mat, ao)
    def box(s, F, x0, x1, y0, y1, z0, z1, strip='wood', faces='flrt', ao=(0.8, 1.0), rng=None, over=None, mat='M_Trim'):
        """直角盒。faces 取 f 前 b 后 l 左 r 右 t 顶 d 底；over 给个别面换装饰条。"""
        lo, hi = ao if hasattr(ao, '__len__') else (ao, ao); v = (lo, lo, hi, hi); ov = over or {}
        S = lambda k: ov.get(k, strip)
        if 'f' in faces: s.face(F, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), S('f'), v, rng, mat)
        if 'b' in faces: s.face(F, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), S('b'), v, rng, mat)
        if 'r' in faces: s.face(F, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), S('r'), v, rng, mat)
        if 'l' in faces: s.face(F, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), S('l'), v, rng, mat)
        if 't' in faces: s.face(F, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), S('t'), hi, rng, mat)
        if 'd' in faces: s.face(F, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), S('d'), lo * 0.8, rng, mat)
    def cbox(s, F, x0, x1, y0, y1, z0, z1, c=0.02, strip='wood', bottom=False, ao=(0.8, 1.0), rng=None, over=None, mat='M_Trim', edge=None, back=True):
        """倒角盒：立棱和顶棱都切一刀；bottom=True 时底面也封上。"""
        lo, hi = ao if hasattr(ao, '__len__') else (ao, ao); ov = over or {}; S = lambda k: ov.get(k, strip); e = edge or strip; f = s.face; y2 = y1 - c
        v = (lo, lo, hi, hi)
        f(F, (x0 + c, y0, z1), (x1 - c, y0, z1), (x1 - c, y2, z1), (x0 + c, y2, z1), S('f'), v, rng, mat)
        f(F, (x1, y0, z1 - c), (x1, y0, z0 + c), (x1, y2, z0 + c), (x1, y2, z1 - c), S('r'), v, rng, mat)
        f(F, (x0, y0, z0 + c), (x0, y0, z1 - c), (x0, y2, z1 - c), (x0, y2, z0 + c), S('l'), v, rng, mat)
        if back: f(F, (x1 - c, y0, z0), (x0 + c, y0, z0), (x0 + c, y2, z0), (x1 - c, y2, z0), S('b'), v, rng, mat)
        f(F, (x0 + c, y1, z1 - c), (x1 - c, y1, z1 - c), (x1 - c, y1, z0 + c), (x0 + c, y1, z0 + c), S('t'), hi, rng, mat)
        f(F, (x1 - c, y0, z1), (x1, y0, z1 - c), (x1, y2, z1 - c), (x1 - c, y2, z1), e, v, rng, mat); f(F, (x0, y0, z1 - c), (x0 + c, y0, z1), (x0 + c, y2, z1), (x0, y2, z1 - c), e, v, rng, mat)
        f(F, (x0 + c, y2, z1), (x1 - c, y2, z1), (x1 - c, y1, z1 - c), (x0 + c, y1, z1 - c), e, hi, rng, mat); f(F, (x1, y2, z1 - c), (x1, y2, z0 + c), (x1 - c, y1, z0 + c), (x1 - c, y1, z1 - c), e, hi, rng, mat); f(F, (x0, y2, z0 + c), (x0, y2, z1 - c), (x0 + c, y1, z1 - c), (x0 + c, y1, z0 + c), e, hi, rng, mat)
        u = s.suv(e, c, c, rng); s.tri(F, (x1 - c, y2, z1), (x1, y2, z1 - c), (x1 - c, y1, z1 - c), u, mat, hi); s.tri(F, (x0, y2, z1 - c), (x0 + c, y2, z1), (x0 + c, y1, z1 - c), u, mat, hi)
        if back:
            f(F, (x1, y0, z0 + c), (x1 - c, y0, z0), (x1 - c, y2, z0), (x1, y2, z0 + c), e, v, rng, mat); f(F, (x0 + c, y0, z0), (x0, y0, z0 + c), (x0, y2, z0 + c), (x0 + c, y2, z0), e, v, rng, mat)
            f(F, (x1 - c, y2, z0), (x0 + c, y2, z0), (x0 + c, y1, z0 + c), (x1 - c, y1, z0 + c), e, hi, rng, mat); s.tri(F, (x1, y2, z0 + c), (x1 - c, y2, z0), (x1 - c, y1, z0 + c), u, mat, hi); s.tri(F, (x0 + c, y2, z0), (x0, y2, z0 + c), (x0 + c, y1, z0 + c), u, mat, hi)
        if bottom: f(F, (x0 + c, y0, z0 + c), (x1 - c, y0, z0 + c), (x1 - c, y0, z1 - c), (x0 + c, y0, z1 - c), S('d'), lo * 0.8, rng, mat)
    # ------------------------------------------------------------ 旋转体、管、环
    def lathe(s, F, prof, seg=10, strip='wood', mat='M_Trim', ao=None, a0=0.0, a1=360.0, uv=None, crease=38, turns=1.0, cx=0.0, cz=0.0, g=0.0, b=0.0, vert=False):
        """prof 是 [(半径, 高度), ...]，自下而上则朝外。折角小于 crease 度的相邻段平滑。"""
        prof = np.asarray(prof, float); m = len(prof) - 1; d = np.diff(prof, axis=0); ln = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9); nr, ny = d[:, 1] / ln, -d[:, 0] / ln
        lo, hi = (0, 1) if uv is None else (uv[1], uv[3])
        if uv is None: v0, v1, sh = s.st[strip]; u0, u1 = 0.0, turns * 2 * math.pi * max(prof[:, 0].max(), 0.05) / 4.0 / (max(1.0, ln.sum() / sh) if strip in ('frieze', 'crown', 'wine', 'blue') else 1.0)
        else: u0, v0, u1, v1 = uv
        L = np.concatenate([[0], np.cumsum(ln)]); L /= L[-1]; aos = np.ones(m + 1) if ao is None else np.interp(np.linspace(0, 1, m + 1), np.linspace(0, 1, len(ao)), ao)
        th = np.radians(np.linspace(a0, a1, seg + 1)); ct, sn = np.cos(th), np.sin(th); full = abs(a1 - a0 - 360) < 1e-6
        if full: ct[-1], sn[-1] = ct[0], sn[0]
        P = np.zeros((m, seg, 4, 3)); N = np.zeros_like(P); UV = np.zeros((m, seg, 4, 2)); A = np.zeros((m, seg, 4)); cr = math.cos(math.radians(crease))
        for k in range(m):
            nn = []
            for e, q in ((k, k - 1), (k + 1, k + 1)):
                vr, vy = nr[k], ny[k]
                if 0 <= q < m and nr[k] * nr[q] + ny[k] * ny[q] > cr: vr, vy = nr[k] + nr[q], ny[k] + ny[q]; l = math.hypot(vr, vy); vr, vy = vr / l, vy / l
                nn.append((vr, vy))
            for j, (ti, e) in enumerate(((1, 0), (0, 0), (0, 1), (1, 1))):
                c, si = (ct[1:], sn[1:]) if ti else (ct[:-1], sn[:-1]); r, y = prof[k + e]
                P[k, :, j] = np.stack([cx + r * c, np.full(seg, y), cz + r * si], -1); N[k, :, j] = np.stack([nn[e][0] * c, np.full(seg, nn[e][1]), nn[e][0] * si], -1)
                t = (np.arange(seg) + ti) / seg; A[k, :, j] = aos[k + e]
                if vert: UV[k, :, j, 0] = L[k + e] * ln.sum() / 4.0; UV[k, :, j, 1] = v0 + (v1 - v0) * (np.full(seg, float(ti)) if strip == 'pilaster' else 1 - np.abs(2 * t - 1))
                else: UV[k, :, j, 0] = u1 + (u0 - u1) * t; UV[k, :, j, 1] = v0 + (v1 - v0) * L[k + e]
        s.quads(F.pts(P).reshape(-1, 4, 3), UV.reshape(-1, 4, 2), mat, A.reshape(-1, 4), F.dirs(N).reshape(-1, 4, 3), g, b)
    def tube(s, pts, r, seg=6, strip='bark', mat='M_Trim', ao=(1, 1), uv=None, flat=False, ulen=4.0, g=0.0, caps=False, mirror=True, rot=0.0):
        """沿世界坐标折线扫一根管。r 可为数或逐点半径。U 沿长度，V 绕一圈来回，避免接缝。"""
        P0 = np.asarray(pts, float); n = len(P0); R = np.full(n, r, float) if not hasattr(r, '__len__') else np.asarray(r, float)
        T = np.gradient(P0, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        a = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0]); U = np.zeros_like(P0); u = np.cross(a, T[0]); u /= np.linalg.norm(u)
        for i in range(n): u = u - T[i] * np.dot(u, T[i]); u /= max(np.linalg.norm(u), 1e-9); U[i] = u
        V = np.cross(T, U); th = np.linspace(0, 2 * math.pi, seg + 1) + math.radians(rot); c, si = np.cos(th), np.sin(th); c[-1], si[-1] = c[0], si[0]
        D = U[:, None, :] * c[None, :, None] + V[:, None, :] * si[None, :, None]; X = P0[:, None, :] + D * R[:, None, None]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))]); tot = max(L[-1], 1e-6)
        if uv is None: v0, v1, _ = s.st[strip]; u0, u1 = 0.13, 0.13 + tot / ulen
        else: u0, v0, u1, v1 = uv
        ju = np.arange(seg + 1); vv = v0 + (v1 - v0) * (np.where(ju <= seg // 2, ju / (seg // 2), (seg - ju) / (seg - seg // 2)) if mirror else ju / seg); uu = u0 + (u1 - u0) * L / tot; aa = np.interp(L / tot, np.linspace(0, 1, len(ao)), ao)
        i, j = np.meshgrid(np.arange(n - 1), np.arange(seg), indexing='ij'); i, j = i.ravel(), j.ravel()
        idx = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        if flat:
            mid = (D[i, j] + D[i, j + 1]); mid /= np.linalg.norm(mid, axis=1, keepdims=True); N = np.stack([mid] * 4, 1)
        else: N = np.stack([D[q] for q in idx], 1)
        s.quads(np.stack([X[q] for q in idx], 1), np.stack([np.stack([uu[q[0]], vv[q[1]]], -1) for q in idx], 1), mat, np.stack([aa[q[0]] for q in idx], 1), N, g)
        if caps:
            for e, sg in ((0, -1), (n - 1, 1)):
                for k in range(1, seg - 1, 2):
                    q = [0, k, k + 1, min(k + 2, seg)] if sg > 0 else [0, min(k + 2, seg), k + 1, k]; s.quads(X[e][q][None], np.array([[[u0, v0], [u0 + .02, v0], [u0 + .02, v1], [u0, v1]]]), mat, aa[e], np.repeat((T[e] * sg)[None], 4, 0)[None])
    def band(s, F, R, w, t, seg=40, tilt=(0, 0), strip='brass', mat='M_Trim', arc=(0, 360), ao=1.0, inner=True, sides=True):
        """平环：半径 R、宽 w、厚 t（矩形截面），绕局部 y 轴；tilt 是先绕 x 后绕 z 的倾角。"""
        G = F.at(pitch=tilt[0], roll=tilt[1]); h = w / 2; full = (arc == (0, 360)); a0, a1 = arc
        s.lathe(G, [(R, -h), (R, h)], seg, strip, mat, (ao, ao), a0, a1, turns=(a1 - a0) / 360)
        if inner: s.lathe(G, [(R - t, h), (R - t, -h)], seg, strip, mat, (ao * .82, ao * .82), a0, a1, turns=(a1 - a0) / 360)
        if sides: s.lathe(G, [(R, h), (R - t, h)], seg, strip, mat, (ao, ao), a0, a1); s.lathe(G, [(R - t, -h), (R, -h)], seg, strip, mat, (ao * .8, ao * .8), a0, a1)
    def disc(s, F, r, y=0.0, seg=24, mat='M_Trim', strip='wood', uvfn=None, r0=0.0, ao=(1, 1), up=True, a0=0.0, a1=360.0):
        """水平圆盘或圆环。uvfn(x,z)->(u,v) 给平面投影；否则 U 绕圈、V 沿半径。"""
        th = np.radians(np.linspace(a0, a1, seg + 1)); c, si = np.cos(th), np.sin(th)
        for i in range(seg):
            i0, i1 = (i + 1, i) if up else (i, i + 1); q = [(r * c[i0], y, r * si[i0]), (r * c[i1], y, r * si[i1]), (r0 * c[i1], y, r0 * si[i1]), (r0 * c[i0], y, r0 * si[i0])]
            if uvfn: uv = [uvfn(p[0], p[2]) for p in q]
            else: v0, v1, sh = s.st[strip]; kk = r / (max(1.0, (r - r0) / sh) if strip in ('frieze', 'crown', 'wine', 'blue') else 1.0) * (a1 - a0) / 360 * 1.57; uv = [(i0 / seg * kk, v0), (i1 / seg * kk, v0), (i1 / seg * kk, v1), (i0 / seg * kk, v1)]
            s.quad(F, *q, uv, mat, (ao[1], ao[1], ao[0], ao[0]))
    # ------------------------------------------------------------ 图集小图
    def glow(s, F, a, b, c, d, key, ao=1.0, bb=0.0): s.quad(F, a, b, c, d, s.a['glow'][key][0:1] + (1 - s.a['glow'][key][3],) + (s.a['glow'][key][2], 1 - s.a['glow'][key][1]), 'M_Glow', ao, 0.0, bb)
    def uvr(s, table, key): r = s.a[table][key]; return (r[0], 1 - r[3], r[2], 1 - r[1])
    def art(s, key): a, b = s.a['art'][key]; v0, v1, _ = s.st['art']; return (a + .001, v0, b - .001, v1)
    def cover(s, i): v0, v1, _ = s.st['cover']; i %= 16; return ((i * 128 + 1.5) / 2048, v0, ((i + 1) * 128 - 1.5) / 2048, v1)
    def sign(s, F, w, h, key, z=0.0, t=0.05, ao=1.0, b=None, back=False, y=0.0, frame=True):
        """招牌：木框 + 字面。中心在原点。"""
        if frame: s.box(F, -w / 2 - .05, w / 2 + .05, y - h / 2 - .05, y + h / 2 + .05, z - t, z, 'wood_d', 'flrtd' + ('b' if back else ''), 0.95)
        s.quad(F, (-w / 2, y - h / 2, z + .012), (w / 2, y - h / 2, z + .012), (w / 2, y + h / 2, z + .012), (-w / 2, y + h / 2, z + .012), s.uvr('sign', key), 'M_Sign', ao, 0, random.Random(key).random() if b is None else b)
        if back: s.quad(F, (w / 2, y - h / 2, z - t - .012), (-w / 2, y - h / 2, z - t - .012), (-w / 2, y + h / 2, z - t - .012), (w / 2, y + h / 2, z - t - .012), s.uvr('sign', key), 'M_Sign', ao, 0, 0.5)
    def page(s, F, w, h, key, bend=0.12, two=True, b=0.0, mat='M_Glow', uv=None):
        """一张微卷的纸，中心在原点，面朝 +z；两面都有面。"""
        u0, v0, u1, v1 = uv or s.uvr('glow', key); xs = (-w / 2, 0.0, w / 2); zz = (bend * w, 0.0, bend * w)
        for i in range(2):
            a, c = (xs[i], zz[i]), (xs[i + 1], zz[i + 1]); ua, uc = u0 + (u1 - u0) * i / 2, u0 + (u1 - u0) * (i + 1) / 2
            s.quad(F, (a[0], -h / 2, a[1]), (c[0], -h / 2, c[1]), (c[0], h / 2, c[1]), (a[0], h / 2, a[1]), (ua, v0, uc, v1), mat, 1.0, 0, b)
            if two: s.quad(F, (c[0], -h / 2, c[1] - .008), (a[0], -h / 2, a[1] - .008), (a[0], h / 2, a[1] - .008), (c[0], h / 2, c[1] - .008), (u0 + u1 - uc, v0, u0 + u1 - ua, v1), mat, 0.96, 0, b)       # 背面也要读得正

# ==================================================================== 书架模块
Z_FACE, Z_BOARD, Z_BOOK, Z_BASE = 0.50, 0.462, 0.385, 0.62
ROWSET = {'warm': (0, 1, 2, 3), 'cool': (4, 5, 6, 7), 'pale': (8, 9, 10, 11)}
RPX, TEX = 170.0, 2048.0

def book_rows(g, F, x0, x1, y0, y1, sets, rng, n3d=4, slips=4, zk=Z_BOOK, zb=Z_BOARD, cam=1, pitch=0.48, board='edge', dim=1.0):
    """[x0,x1]×[y0,y1] 排满书：每层一条书脊贴图、一块隔板，再随机把几本书真的抽出来一截、插上发光便签。"""
    n = max(1, round((y1 - y0) / pitch)); ph = (y1 - y0) / n; th = 0.045; W = x1 - x0; pool = []
    for i in range(n):
        yb = y0 + i * ph; h = ph - th; row = rng.choice(ROWSET[rng.choice(sets)]); u0 = rng.random(); k = 1.0 / (h / RPX * TEX); v1 = 1 - row * RPX / TEX - 1 / TEX; v0 = 1 - (row + 1) * RPX / TEX + 1.5 / TEX; e = th if i else 0
        d = dim * (0.86 if i == 0 else 0.80 if i == n - 1 else 1.0)
        g.quad(F, (x0, yb + th - e, zk), (x1, yb + th - e, zk), (x1, yb + ph, zk), (x0, yb + ph, zk), (u0, v0 - e / h * RPX / TEX, u0 + W * k, v1), 'M_Books', (d, d, d * .84, d * .84))
        g.quad(F, (x0, yb, zb), (x1, yb, zb), (x1, yb + th, zb), (x0, yb + th, zb), g.suv(board, W, th, rng), ao=d)
        if yb < 2.6 * cam: g.quad(F, (x0, yb + th, zb), (x1, yb + th, zb), (x1, yb + th, zk), (x0, yb + th, zk), g.suv('wood_l', W, .08, rng), ao=(d, d, d * .7, d * .7))
        elif yb < 3.9 * cam: g.quad(F, (x0, yb, zk), (x1, yb, zk), (x1, yb, zb), (x0, yb, zb), g.suv('wood_d', W, .08, rng), ao=(d * .62, d * .62, d * .8, d * .8))
        for (a, b, _r, hf, _c) in g.a['books'][row]:
            bx = x0 + ((a - u0) % 1.0) / k; bw = (b - a) / k
            if bx > x0 + .06 and bx + bw < x1 - .06: pool.append((bx, bw, yb + th, hf * h, a, b, row, v0, d, yb))
    if not pool: return
    low = [q for q in pool if q[9] < 3.1] or pool
    for bx, bw, by, bh, a, b, row, v0, d, yw in rng.sample(low, min(n3d, len(low))):
        z = zk + rng.uniform(0.045, zb - zk + 0.045); vt = v0 + bh / (ph - th) * (RPX - 2.5) / TEX; um = a + (b - a) * 0.40; sg = rng.choice((0, 1))
        g.quad(F, (bx, by, z), (bx + bw, by, z), (bx + bw, by + bh, z), (bx, by + bh, z), (a, v0, b, vt), 'M_Books', d)
        g.quad(F, (bx + bw, by, z), (bx + bw, by, zk), (bx + bw, by + bh, zk), (bx + bw, by + bh, z), (um, v0, um + .0004, vt), 'M_Books', (d, d * .7, d * .7, d)); g.quad(F, (bx, by, zk), (bx, by, z), (bx, by + bh, z), (bx, by + bh, zk), (um, v0, um + .0004, vt), 'M_Books', (d * .7, d, d, d * .7))
        if yw < 1.7: g.quad(F, (bx, by + bh, z), (bx + bw, by + bh, z), (bx + bw, by + bh, zk), (bx, by + bh, zk), g.suv('pages', bw, z - zk, rng), ao=(d, d, d * .75, d * .75))
    for q in rng.sample(low, min(slips, len(low))):                       # 夹在书里的便签：夜里会亮
        bx, bw, by, bh, a, b, row, v0, d, yw = q; w = min(.034, bw * .6); x = bx + bw * rng.uniform(.2, .8) - w / 2; hh = rng.uniform(.05, .085); z = zk + rng.uniform(.012, .05); t = rng.uniform(-.012, .012)
        if by + bh + hh * .4 > by + ph - th: hh *= .6
        g.quad(F, (x, by + bh - .02, z), (x + w, by + bh - .02, z), (x + w + t, by + bh + hh, z + .014), (x + t, by + bh + hh, z + .014), g.uvr('glow', 'slip' if rng.random() < .68 else 'slip2'), 'M_Glow', 1, 0, rng.random())
def pilaster(g, F, x, w, y0, y1, strip='pilaster', z0=Z_BOOK, z1=Z_FACE, ao=(0.8, 0.9), c=0.0, rng=None, sides='lr'):
    a, b = x - w / 2, x + w / 2
    if c: g.face(F, (a + c, y0, z1), (b - c, y0, z1), (b - c, y1, z1), (a + c, y1, z1), strip, (ao[0], ao[0], ao[1], ao[1]), rng); g.face(F, (b - c, y0, z1), (b, y0, z1 - c), (b, y1, z1 - c), (b - c, y1, z1), 'edge', ao[1], rng); g.face(F, (a, y0, z1 - c), (a + c, y0, z1), (a + c, y1, z1), (a, y1, z1 - c), 'edge', ao[1], rng)
    else: g.face(F, (a, y0, z1), (b, y0, z1), (b, y1, z1), (a, y1, z1), strip, (ao[0], ao[0], ao[1], ao[1]), rng)
    if 'r' in sides: g.face(F, (b, y0, z1 - c), (b, y0, z0), (b, y1, z0), (b, y1, z1 - c), 'wood_d', (ao[0], .62, .62, ao[1]), rng)
    if 'l' in sides: g.face(F, (a, y0, z0), (a, y0, z1 - c), (a, y1, z1 - c), (a, y1, z0), 'wood_d', (.62, ao[0], ao[1], .62), rng)
def base_cabinet(g, F, x0, x1, rng, h=0.92, z=Z_BASE):
    W = x1 - x0; n = max(1, round(W / 1.05))
    g.quad(F, (x0, 0, z - .05), (x1, 0, z - .05), (x1, .11, z - .05), (x0, .11, z - .05), g.suv('wood_d', W, .11, rng), ao=.62)
    g.quad(F, (x0, .11, z - .05), (x1, .11, z - .05), (x1, .11, z), (x0, .11, z), g.suv('wood_d', W, .05, rng), ao=.55)
    v0, v1, _ = g.st['panel']; u = rng.randrange(4) * .25; g.quad(F, (x0, .11, z), (x1, .11, z), (x1, h - .07, z), (x0, h - .07, z), (u, v0, u + n * .25, v1), ao=(.76, .76, .96, .96))
    g.quad(F, (x0, h - .07, z), (x1, h - .07, z), (x1, h - .05, z + .045), (x0, h - .05, z + .045), g.suv('wood_d', W, .05, rng), ao=.7)
    g.quad(F, (x0, h - .05, z + .045), (x1, h - .05, z + .045), (x1, h, z + .045), (x0, h, z + .045), g.suv('edge', W, .05, rng))
    g.quad(F, (x0, h, z + .045), (x1, h, z + .045), (x1, h, Z_BOOK), (x0, h, Z_BOOK), g.suv('wood_l', W, .28, rng), ao=(1, 1, .72, .72))

def cornice(g, F, x0, x1, H, rng, frieze='frieze', crown='crown', top=True, z=Z_FACE, zback=0.0):
    W = x1 - x0; a, b, c = H - .62, H - .26, H - .08
    g.quad(F, (x0, a, Z_BOOK), (x1, a, Z_BOOK), (x1, a, z + .03), (x0, a, z + .03), g.suv('wood_d', W, .14, rng), ao=(.55, .55, .75, .75))
    g.quad(F, (x0, a, z + .03), (x1, a, z + .03), (x1, b, z + .03), (x0, b, z + .03), g.suv(frieze, W, b - a, rng), ao=(.95, .95, .86, .86))
    g.quad(F, (x0, b, z + .03), (x1, b, z + .03), (x1, c, z + .20), (x0, c, z + .20), g.suv(crown, W, .25, rng), ao=(.8, .8, 1, 1))
    g.quad(F, (x0, c, z + .20), (x1, c, z + .20), (x1, H, z + .20), (x0, H, z + .20), g.suv('edge', W, .08, rng))
    if top: g.quad(F, (x0, H, z + .20), (x1, H, z + .20), (x1, H, zback), (x0, H, zback), g.suv('wood_d', W, .7, rng), ao=(1, 1, .8, .8))

def drawers(g, F, x0, x1, y0, y1, z, rng, ao=(.85, 1.0), cell=(.36, .34), pulls=0, low=0):
    """卡片屉墙：一格 0.36×0.34 米；pulls 个抽屉真的拉开（不低于第 low 行，不重复）。"""
    nx, ny = max(1, round((x1 - x0) / cell[0])), max(1, round((y1 - y0) / cell[1])); u, v = rng.randrange(8) / 8, rng.randrange(8) / 8
    g.quad(F, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (u, v, u + nx / 8, v + ny / 8), 'M_Cards', (ao[0], ao[0], ao[1], ao[1]))
    cw, ch = (x1 - x0) / nx, (y1 - y0) / ny; used = set()
    for _ in range(pulls):
        i, j = rng.randrange(nx), max(low, rng.randrange(ny))
        if (i, j) in used: continue
        used.add((i, j)); a, b = x0 + i * cw + .012, y0 + j * ch + .012; c, d = a + cw - .024, b + ch - .05; q = z + rng.uniform(.12, .34); uu, vv = u + i / 8, v + j / 8
        g.quad(F, (a, b, q), (c, b, q), (c, d, q), (a, d, q), (uu + .004, vv + .004, uu + .121, vv + .121), 'M_Cards', 1.0)
        g.face(F, (c, b, q), (c, b, z), (c, d, z), (c, d, q), 'wood', (1, .7, .7, 1), rng); g.face(F, (a, b, z), (a, b, q), (a, d, q), (a, d, z), 'wood', (.7, 1, 1, .7), rng); g.face(F, (a, b, z), (c, b, z), (c, b, q), (a, b, q), 'wood_d', .6, rng)
        g.quad(F, (a, d - .03, q - .02), (c, d - .03, q - .02), (c, d - .03, z), (a, d - .03, z), g.suv('pages', cw, .3, rng), ao=(1, 1, .7, .7))
        if rng.random() < .7: x = rng.uniform(a + .04, c - .09); g.quad(F, (x, d - .04, q - .06), (x + .05, d - .04, q - .06), (x + .05, d + .05, q - .07), (x, d + .05, q - .07), g.uvr('glow', 'slip'), 'M_Glow', 1, 0, rng.random())

def wall_face(g, F, L, H, style, rng, void=None, rich=1.0, top=True, zback=0.0):
    """一面书架（两根柱子之间，长 L，高 H）。void=(x0,x1,h) 中间留洞给壁龛。"""
    x0, x1 = -L / 2, L / 2
    if style == 'cards': return cards_face(g, F, L, H, rng, void, rich, top, zback)
    sets = {'warm': ('warm', 'warm', 'warm', 'pale'), 'night': ('pale', 'pale', 'warm')}[style]; ptop = H - .62; ybase = .92; mids = []
    if void: secs = [(x0, void[0]), (void[1], x1)]; edges = [void[0], void[1]]
    elif rng.random() < .30: cut = rng.choice((-.8, 0, .8)); secs = [(x0, cut), (cut, x1)]; edges = [cut]                # 两段各排各的
    else: secs = [(x0, x1)]; k = rng.random(); edges = [0] if k < .4 else [-1.0, 1.0] if k < .75 else [rng.choice((-1.0, 1.0))]; mids = [m for m in (-2.0, -1.0, 0, 1.0, 2.0) if min(abs(m - e) for e in edges) > .8][:2]
    for (a, b) in secs:
        if style == 'warm': base_cabinet(g, F, a, b, rng); yb = ybase
        else:
            yb = .16; g.quad(F, (a, 0, Z_FACE), (b, 0, Z_FACE), (b, .16, Z_FACE), (a, .16, Z_FACE), g.suv('wood_d', b - a, .16, rng), ao=(.55, .55, .75, .75)); g.quad(F, (a, .16, Z_FACE), (b, .16, Z_FACE), (b, .16, Z_BOOK), (a, .16, Z_BOOK), g.suv('wood', b - a, .12, rng), ao=.8)
        f = (b - a) / L; book_rows(g, F, a, b, yb, ptop, sets, rng, round(5 * rich * max(.5, f)), round(5 * rich * max(.5, f)), pitch=rng.uniform(.45, .54))
        if len(secs) > 1 and b - a > 2.4: mids.append((a + b) / 2)
    for x in mids: pilaster(g, F, x, .055, ybase if style == 'warm' else .16, ptop, 'wood_l', z1=Z_BOARD + .012, rng=rng)
    if void:                                                               # 洞口上方继续是书
        vh = void[2]
        if ptop - vh > .5: book_rows(g, F, void[0], void[1], vh, ptop, sets, rng, 2, 2)
        zl = Z_BOARD if ptop - vh > .5 else Z_BOOK; g.quad(F, (void[0], vh, .10), (void[1], vh, .10), (void[1], vh, zl), (void[0], vh, zl), g.suv('wood_d', void[1] - void[0], .3, rng), ao=.6)
    st, y0 = ('pilaster', ybase) if style == 'warm' else ('bark', 0)
    for x in edges: pilaster(g, F, x, .19, 0 if void else y0, ptop, st, z0=.10 if void else Z_BOOK, z1=Z_FACE + .015, rng=rng)
    both = style == 'night'; pilaster(g, F, x0 + .06, .19, y0, ptop, st, z1=Z_FACE + .015, rng=rng, sides='lr' if both else 'r'); pilaster(g, F, x1 - .06, .19, y0, ptop, st, z1=Z_FACE + .015, rng=rng, sides='lr' if both else 'l')
    if style == 'warm': cornice(g, F, x0, x1, H, rng, top=top, zback=zback)
    else: cornice(g, F, x0, x1, H, rng, frieze='wood', crown='bark', top=top, zback=zback)
def cards_face(g, F, L, H, rng, void=None, rich=1.0, top=True, zback=0.0):
    """二区的墙：下半墙是卡片屉和写字台沿，上半墙是蓝调书架。"""
    x0, x1 = -L / 2, L / 2; ptop = H - .62; spans = [(x0, void[0]), (void[1], x1)] if void else [(x0, -L / 6), (-L / 6, L / 6), (L / 6, x1)]
    for (a, b) in spans:
        g.quad(F, (a, 0, .56), (b, 0, .56), (b, .16, .56), (a, .16, .56), g.suv('wood_d', b - a, .16, rng), ao=(.55, .55, .8, .8)); g.quad(F, (a, .16, .56), (b, .16, .56), (b, .16, .455), (a, .16, .455), g.suv('wood', b - a, .1, rng), ao=.85)
        drawers(g, F, a, b, .16, 1.18, .455, rng, (.74, .95), pulls=1 if rng.random() < .55 * rich else 0); drawers(g, F, a, b, 1.24, 2.94, .455, rng, (.95, 1.0), pulls=(1 if rng.random() < .8 * rich else 0) + (1 if rng.random() < .4 * rich else 0))
        g.quad(F, (a, 1.18, .455), (b, 1.18, .455), (b, 1.18, .66), (a, 1.18, .66), g.suv('wood_d', b - a, .2, rng), ao=.6); g.quad(F, (a, 1.18, .66), (b, 1.18, .66), (b, 1.24, .66), (a, 1.24, .66), g.suv('edge', b - a, .06, rng)); g.quad(F, (a, 1.24, .66), (b, 1.24, .66), (b, 1.24, .455), (a, 1.24, .455), g.suv('wood_l', b - a, .2, rng), ao=(1, 1, .75, .75))
        g.quad(F, (a, 2.94, .455), (b, 2.94, .455), (b, 2.94, .56), (a, 2.94, .56), g.suv('wood_d', b - a, .1, rng), ao=.6); g.quad(F, (a, 2.94, .56), (b, 2.94, .56), (b, 3.22, .56), (a, 3.22, .56), g.suv('blue', b - a, .28, rng)); g.quad(F, (a, 3.22, .56), (b, 3.22, .56), (b, 3.22, Z_BOOK), (a, 3.22, Z_BOOK), g.suv('wood_l', b - a, .2, rng), ao=(1, 1, .8, .8))
        book_rows(g, F, a, b, 3.22, ptop, ('cool', 'cool', 'cool', 'warm'), rng, round(2 * rich), round(3 * rich), pitch=.44)
    if void:
        vh = void[2]
        if ptop - vh > .5: book_rows(g, F, void[0], void[1], vh, ptop, ('cool',), rng, 1, 2)
        zl = Z_BOARD if ptop - vh > .5 else Z_BOOK; g.quad(F, (void[0], vh, .10), (void[1], vh, .10), (void[1], vh, zl), (void[0], vh, zl), g.suv('wood_d', void[1] - void[0], .3, rng), ao=.6)
    for x in sorted({x0 + .06, x1 - .06} | {a for a, _ in spans[1:]} | {b for _, b in spans[:-1]}): pilaster(g, F, x, .16, 0, ptop, 'blue', z0=.10 if void and x in void[:2] else Z_BOOK, z1=.585, rng=rng)
    cornice(g, F, x0, x1, H, rng, frieze='blue', top=top, zback=zback)

def tall_rows(g, F, L, y0, y1, rng, sets=('warm',), fade=(0.95, 0.42), pitch=0.5, posts=3, strip='pilaster', tier=4.4, crown=True, ext=0.0, below=0.0):
    """高处的无尽书架：只有书条、隔板前沿和立柱，越往上越暗。below 以下的隔板会被镜头俯视，要补上沿。"""
    x0, x1 = -L / 2, L / 2; n = max(1, round((y1 - y0) / tier)); th = (y1 - y0) / n; A = lambda y: fade[0] + (fade[1] - fade[0]) * (y - y0) / max(.01, y1 - y0)
    for t in range(n):
        a, b = y0 + t * th, y0 + (t + 1) * th; m = max(1, round((th - .34) / pitch)); ph = (th - .34) / m
        for i in range(m):
            y = a + i * ph; h = ph - .05; row = rng.choice(ROWSET[rng.choice(sets)]); u = rng.random(); k = 1 / (h / RPX * TEX); d = A(y)
            g.quad(F, (x0, y + .05, Z_BOOK), (x1, y + .05, Z_BOOK), (x1, y + ph, Z_BOOK), (x0, y + ph, Z_BOOK), (u, 1 - (row + 1) * RPX / TEX + 1.5 / TEX, u + L * k, 1 - row * RPX / TEX - 1 / TEX), 'M_Books', d)
            g.quad(F, (x0, y, Z_BOARD), (x1, y, Z_BOARD), (x1, y + .05, Z_BOARD), (x0, y + .05, Z_BOARD), g.suv('edge', L, .05, rng), ao=d); g.quad(F, (x0, y, Z_BOOK), (x1, y, Z_BOOK), (x1, y, Z_BOARD), (x0, y, Z_BOARD), g.suv('wood_d', L, .08, rng), ao=d * .65)
            if y < below: g.quad(F, (x0, y + .05, Z_BOARD), (x1, y + .05, Z_BOARD), (x1, y + .05, Z_BOOK), (x0, y + .05, Z_BOOK), g.suv('edge', L, .08, rng), ao=(d, d, d * .55, d * .55))
        d = A(b); c = b - .34
        e0, e1 = x0 - ext, x1 + ext; g.quad(F, (e0, c, Z_BOOK), (e1, c, Z_BOOK), (e1, c, .60), (e0, c, .60), g.suv('wood_d', L, .2, rng), ao=d * .6); g.quad(F, (e0, c, .60), (e1, c, .60), (e1, b, .66), (e0, b, .66), g.suv('crown' if crown else 'blue', L, .34, rng), ao=d); g.quad(F, (e0, b, .66), (e1, b, .66), (e1, b, .30), (e0, b, .30), g.suv('wood_d', L, .3, rng), ao=d * .9)
        for q in range(posts): x = x0 + .1 + (L - .2) * q / (posts - 1); pilaster(g, F, x, .2, a, c, strip, z1=.56, ao=(A(a), A(b)), rng=rng)

def tall_cards(g, F, L, y0, y1, rng, fade=(1.0, 0.5), tier=2.99, posts=2, z=.455, over=0.0, pulls=0.5, strip='blue'):
    """高处的卡片柜墙：2.72 米一段抽屉加一道线脚。"""
    x0, x1 = -L / 2, L / 2; n = max(1, round((y1 - y0) / tier)); th = (y1 - y0) / n; A = lambda y: fade[0] + (fade[1] - fade[0]) * min(1, max(0, (y - y0) / max(.01, y1 - y0)))
    for t in range(n):
        a, b = y0 + t * th, y0 + (t + 1) * th; c = b - .27
        drawers(g, F, x0, x1, a, c, z, rng, (A(a), A(c)), pulls=1 if rng.random() < pulls else 0)
        g.quad(F, (x0, c, z), (x1, c, z), (x1, c, .60), (x0, c, .60), g.suv('wood_d', L, .15, rng), ao=A(c) * .6); g.quad(F, (x0, c, .60), (x1, c, .60), (x1, b - .06, .60), (x0, b - .06, .60), g.suv('blue', L, .21, rng), ao=A(b)); g.quad(F, (x0, b - .06, .60), (x1, b - .06, .60), (x1, b, .655), (x0, b, .655), g.suv('brass', L, .08, rng), ao=A(b)); g.quad(F, (x0, b, .655), (x1, b, .655), (x1, b, z), (x0, b, z), g.suv('wood_l', L, .2, rng), ao=A(b) * .85)
    for q in range(posts): x = x0 + over + (L - 2 * over) * q / (posts - 1); pilaster(g, F, x, .22, y0, y1 - .27, strip, z0=z, z1=.625, ao=(A(y0), A(y1)), c=.02, rng=rng)

def inset(g, F, x0, x1, y0, y1, z, d=.024, b=.055):
    """木座上的一块凸起嵌板：亮的上沿、暗的下沿，免得成了光板。"""
    q = random.Random(round((F.o[0] * 7.1 + F.o[1] * 3.3 + F.z[0] * 1.7 + F.z[1]) * 100)); a = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; c = [(x0 + b, y0 + b, z + d), (x1 - b, y0 + b, z + d), (x1 - b, y1 - b, z + d), (x0 + b, y1 - b, z + d)]
    g.quad(F, *c, g.suv('wood_l', x1 - x0, y1 - y0, q), ao=(.78, .78, .95, .95))
    for i, (st, ao) in enumerate((('wood_d', .8), ('wood', .86), ('edge', 1.0), ('wood', .86))): j = (i + 1) % 4; g.quad(F, a[i], a[j], c[j], c[i], g.suv(st, x1 - x0 if i % 2 == 0 else y1 - y0, b, q), ao=ao)

def pier(g, F, H, style, rng, sides='fblr', plate=None, lantern=False):
    """墙的节点柱：基座、束身、柱头三段，盖住四面墙的接缝。局部原点在柱心地面。"""
    shaft, cap = {'warm': ('pilaster', 'frieze'), 'cards': ('blue', 'blue')}[style]; a, b, c = .70, .56, .706; y1, y2, y3, y4 = .86, 1.0, H - .78, H - .48; e = .10
    for k, q in enumerate('frbl'):
        if q not in sides: continue
        G = F.at(yaw=k * 90)
        g.quad(G, (-a, 0, a), (a, 0, a), (a, y1, a), (-a, y1, a), g.suv('wood', 2 * a, y1, rng), ao=(.62, .62, .95, .95)); inset(g, G, -a + .13, a - .13, .15, y1 - .10, a); g.quad(G, (-a, y1, a), (a, y1, a), (b, y2, b), (-b, y2, b), g.suv('edge', 2 * a, .16, rng))
        g.quad(G, (-b + e, y2, b), (b - e, y2, b), (b - e, y3, b), (-b + e, y3, b), g.suv(shaft, 2 * b - 2 * e, y3 - y2, rng), ao=(.88, .88, .95, .95)); g.quad(G, (b - e, y2, b), (b, y2, b - e), (b, y3, b - e), (b - e, y3, b), g.suv('wood_l', .14, y3 - y2, rng), ao=(.85, .85, .95, .95))
        g.quad(G, (-b, y3, b), (b, y3, b), (c, y4, c), (-c, y4, c), g.suv('crown', 2 * c, .36, rng), ao=(.7, .7, .92, .92)); g.quad(G, (-c, y4, c), (c, y4, c), (c, H + .06, c), (-c, H + .06, c), g.suv(cap, 2 * c, .54, rng), ao=.97)
        for sg in (-1, 1):                                                 # 旁边那面被书架挡住时，补上伸出书架的一小截侧面，免得漏缝
            if 'frbl'[(k + sg) % 4] in sides: continue
            r = .36; O = lambda *v: v if sg > 0 else (v[1], v[0], v[3], v[2])
            g.quad(G, *O((sg * a, 0, a), (sg * a, 0, r), (sg * a, y1 + .06, r), (sg * a, y1, a)), g.suv('wood', a - r, y1, rng), ao=(.62, .55, .8, .95))
            if sg < 0: g.quad(G, (-b, y2 - .1, b - e), (-b + e, y2 - .1, b), (-b + e, y3, b), (-b, y3, b - e), g.suv('wood_l', .14, y3 - y2, rng), ao=(.85, .85, .95, .95))
            g.quad(G, *O((sg * b, y3, b), (sg * b, y3, r), (sg * c, y4, r), (sg * c, y4, c)), g.suv('crown', c - r, .36, rng), ao=(.7, .6, .75, .92)); g.quad(G, *O((sg * c, y4, c), (sg * c, y4, r), (sg * c, H + .06, r), (sg * c, H + .06, c)), g.suv(cap, c - r, .54, rng), ao=.95)
    g.quad(F, (-c, H + .06, c), (c, H + .06, c), (c, H + .06, -c), (-c, H + .06, -c), g.suv('wood_d', 2 * c, 2 * c, rng), ao=.95)
    if plate is not None:
        for k in plate[0]: G = F.at(yaw=k * 90); g.box(G, -.29, .29, 2.28, 2.52, b, b + .03, 'brass', 'flrtd', 1.0, rng); g.quad(G, (-.26, 2.305, b + .034), (.26, 2.305, b + .034), (.26, 2.5, b + .034), (-.26, 2.5, b + .034), g.uvr('sign', f'code{plate[1] % (g.a["sign"]["ncode"] + 1)}'), 'M_Sign', 1, 0, rng.random())
    if lantern: post_lantern(g, F.at(0, H + .06, 0), rng)

# ==================================================================== 灯
def post_lantern(g, F, rng, s=1.0):
    g.lathe(F, [(.24 * s, 0), (.09 * s, .10 * s), (.07 * s, .30 * s), (.20 * s, .38 * s)], 6, 'brass'); lantern_body(g, F.at(0, .38 * s, 0), s)
def lantern_body(g, F, s=1.0, b=.5):
    r = .20 * s; h = .46 * s; g.lathe(F, [(r, 0), (r * 1.12, h)], 6, mat='M_Glow', uv=_turn(g, 'lantern', 2), crease=1, b=b); g.lathe(F, [(r * 1.08, h - .005), (r * 1.36, h + .012 * s), (r * .42, h + .22 * s), (0, h + .36 * s)], 6, 'brass', crease=1); g.lathe(F, [(0, -.06 * s), (r * 1.12, .0)], 6, 'brass', crease=1)
def _turn(g, key, n): u0, v0, u1, v1 = g.uvr('glow', key); return (u0, v0, u1, v1)
def hang_lantern(g, F, drop, s=1.0, rng=None):
    """吊灯：原点在挂点，灯体在下方 drop 处。"""
    g.tube([F.p(0, 0, 0), F.p(0, -drop + .8 * s, 0)], .018, 4, 'brass'); lantern_body(g, F.at(0, -drop, 0), s)
def banker(g, F, rng=None, s=1.0, lit=True):
    """绿罩台灯，原点在桌面。"""
    g.lathe(F, [(.13 * s, 0), (.13 * s, .02 * s), (.05 * s, .045 * s), (.02 * s, .06 * s), (.018 * s, .34 * s)], 8, 'brass'); w, r = .23 * s, .105 * s; Y = .36 * s
    n = 5; uv = g.uvr('glow', 'green')
    for i in range(n):
        a, b = math.pi * (0.10 + .80 * i / n), math.pi * (0.10 + .80 * (i + 1) / n); p = lambda t, q: (q, Y + r * math.sin(t) - .02 * s, r * math.cos(t)); v = lambda t: uv[1] + (uv[3] - uv[1]) * (1 - math.sin(t)) * .0 + (uv[3] - uv[1]) * math.sin(t)
        va, vb = uv[1] + (uv[3] - uv[1]) * math.sin(a), uv[1] + (uv[3] - uv[1]) * math.sin(b)
        g.quad(F, p(a, -w), p(a, w), p(b, w), p(b, -w), ((uv[0], va), (uv[2], va), (uv[2], vb), (uv[0], vb)), 'M_Glow', 1.0)
        g.tri(F, p(a, w), (w, Y, 0), p(b, w), ((uv[0], va), (uv[0], uv[1]), (uv[0], vb)), 'M_Glow', .9); g.tri(F, p(b, -w), (-w, Y, 0), p(a, -w), ((uv[0], vb), (uv[0], uv[1]), (uv[0], va)), 'M_Glow', .9)
    y = Y + .012 * s; q = r * .94; g.glow(F, (-w, y, -q), (w, y, -q), (w, y, q), (-w, y, q), 'bulb'); g.box(F, -.012 * s, .012 * s, Y + r - .025 * s, Y + r + .02 * s, -.012 * s, .012 * s, 'brass', 'fblrt', 1)
def floor_lamp(g, F, rng=None, h=1.75):
    g.lathe(F, [(.17, 0), (.17, .03), (.05, .07), (.016, .10), (.016, h - .22)], 8, 'brass'); g.lathe(F, [(.25, h - .30), (.13, h)], 10, mat='M_Glow', uv=g.uvr('glow', 'warm')); g.lathe(F, [(.13, h), (0, h + .01)], 10, mat='M_Glow', uv=g.uvr('glow', 'bulb')); g.lathe(F, [(0, h - .285), (.245, h - .295)], 10, mat='M_Glow', uv=g.uvr('glow', 'bulb'))
def sconce(g, F, y=2.7, z=.56):
    """壁灯：黄铜弯臂托一只玻璃花。"""
    g.box(F, -.06, .06, y - .16, y + .10, z, z + .02, 'brass', 'flr', 1); g.tube([F.p(0, y - .10, z), F.p(0, y - .12, z + .16), F.p(0, y, z + .22)], .017, 3, 'brass'); g.lathe(F.at(0, y, z + .22), [(.035, 0), (.125, .20)], 6, mat='M_Glow', uv=g.uvr('glow', 'warm')); g.lathe(F.at(0, y, z + .22), [(.125, .20), (0, .13)], 6, mat='M_Glow', uv=g.uvr('glow', 'bulb'))
def candle_ring(g, F, R, n, rng):
    """枝形吊灯：一圈黄铜环加烛火，原点在挂点，环在下方。"""
    g.band(F, R, .10, .03, 20)
    for i in range(n):
        a = 2 * math.pi * i / n; G = F.at(R * math.cos(a), .05, R * math.sin(a)); g.lathe(G, [(.075, 0), (.038, .04), (.038, .20)], 5, 'cream'); g.lathe(G, [(.0, .20), (.05, .27), (0, .42)], 4, mat='M_Glow', uv=g.uvr('glow', 'bulb'))
        if i % 2 == 0: g.tube([F.p(R * math.cos(a), .05, R * math.sin(a)), F.p(0, 1.5, 0)], .014, 3, 'brass')

# ==================================================================== 书、纸
def flat_book(g, F, w, d, h, ci, rng, full=True):
    """平放的书：封面板 + 书页块。原点在底面中心，书脊在 -x 侧。"""
    u0, v0, u1, v1 = g.cover(ci); uc = u0 + (u1 - u0) * .05; sp = (uc, v0 + .02, uc + .001, v0 + .021); t = .012 if full else 0
    g.quad(F, (-w / 2, h, d / 2), (w / 2, h, d / 2), (w / 2, h, -d / 2), (-w / 2, h, -d / 2), (u0, v0, u1, v1), ao=1)
    if full:
        for (a, b) in (((-w / 2, d / 2), (w / 2, d / 2)), ((w / 2, d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (-w / 2, -d / 2))): g.quad(F, (a[0], h - t, a[1]), (b[0], h - t, b[1]), (b[0], h, b[1]), (a[0], h, a[1]), sp, ao=.98)
        q = .016; g.face(F, (-w / 2, t * .6, d / 2 - q), (w / 2 - q, t * .6, d / 2 - q), (w / 2 - q, h - t, d / 2 - q), (-w / 2, h - t, d / 2 - q), 'pages', (.75, .75, .85, .85), rng); g.face(F, (w / 2 - q, t * .6, d / 2 - q), (w / 2 - q, t * .6, -d / 2 + q), (w / 2 - q, h - t, -d / 2 + q), (w / 2 - q, h - t, d / 2 - q), 'pages', (.75, .75, .85, .85), rng); g.face(F, (w / 2 - q, t * .6, -d / 2 + q), (-w / 2, t * .6, -d / 2 + q), (-w / 2, h - t, -d / 2 + q), (w / 2 - q, h - t, -d / 2 + q), 'pages', (.75, .75, .85, .85), rng)
    else:
        g.face(F, (-w / 2, 0, d / 2), (w / 2, 0, d / 2), (w / 2, h, d / 2), (-w / 2, h, d / 2), 'pages', (.8, .8, .95, .95), rng); g.face(F, (w / 2, 0, d / 2), (w / 2, 0, -d / 2), (w / 2, h, -d / 2), (w / 2, h, d / 2), 'pages', (.8, .8, .95, .95), rng); g.face(F, (w / 2, 0, -d / 2), (-w / 2, 0, -d / 2), (-w / 2, h, -d / 2), (w / 2, h, -d / 2), 'pages', (.8, .8, .95, .95), rng)
    g.quad(F, (-w / 2, 0, -d / 2), (-w / 2, 0, d / 2), (-w / 2, h, d / 2), (-w / 2, h, -d / 2), (uc, v0 + .02, uc + .001, v1 - .02), ao=(.8, .8, 1, 1))

def book_stack(g, F, n, rng, full=True, w=(.26, .36), slip=.5, twist=22):
    """一摞书，返回高度。"""
    y = 0
    for i in range(n):
        ww = rng.uniform(*w) * (1 - .02 * i); dd = ww * rng.uniform(1.25, 1.45); h = rng.uniform(.045, .085); G = F.at(rng.uniform(-.03, .03), y, rng.uniform(-.03, .03), yaw=rng.uniform(-twist, twist) + (180 if rng.random() < .5 else 0)); flat_book(g, G, ww, dd, h, rng.randrange(16), rng, full); y += h
        if rng.random() < slip * .5: x = rng.uniform(-.06, .06); g.quad(G, (x, .02, dd / 2 - .02), (x + .04, .02, dd / 2 - .02), (x + .04, .025, dd / 2 + .07), (x, .025, dd / 2 + .07), g.uvr('glow', 'slip2' if rng.random() < .4 else 'slip'), 'M_Glow', 1, 0, rng.random())
    return y

def open_book(g, F, w=.52, d=.36, rng=None, glow=True, k=None):
    """摊开的书，书页会微微发光。"""
    c = g.cover(rng.randrange(16)); uc = c[0] + .003; g.box(F, -w / 2 - .012, w / 2 + .012, 0, .014, -d / 2 - .012, d / 2 + .012, 'wood_d', 'fblrt', (.8, .9), rng); H = [(-w / 2, .022), (-w * .30, .052), (-w * .08, .058), (0, .026), (w * .08, .058), (w * .30, .052), (w / 2, .022)]; kk = rng.randrange(8) if k is None else k
    for i in range(6):
        (a, ya), (b, yb) = H[i], H[i + 1]; side = 0 if i < 3 else 1; r = g.uvr('glow', f'note{(kk + side) % 8}'); t = lambda x: (x + w / 2) / (w / 2) if side == 0 else x / (w / 2); u = lambda x: r[0] + (r[2] - r[0]) * min(1, max(0, t(x)))
        g.quad(F, (a, ya, d / 2), (b, yb, d / 2), (b, yb, -d / 2), (a, ya, -d / 2), ((u(a), r[1]), (u(b), r[1]), (u(b), r[3]), (u(a), r[3])), 'M_Glow' if glow else 'M_Glow', 1.0)
        g.face(F, (a, .014, d / 2), (b, .014, d / 2), (b, yb, d / 2), (a, ya, d / 2), 'pages', .85, rng)

def spill(g, F, r, n, rng, sheets=4):
    """掉落的书堆：几摞歪书、摊开的一本、散落的纸。占地半径约 r。"""
    book_stack(g, F.at(0, 0, 0), n, rng);
    for i in range(3):
        a = rng.uniform(0, 6.28); d = r * rng.uniform(.55, .9); G = F.at(math.cos(a) * d, 0, math.sin(a) * d, yaw=rng.uniform(0, 360))
        if i == 0: open_book(g, G, .56, .40, rng)
        elif i == 1: book_stack(g, G, rng.randint(1, 3), rng)
        else: flat_book(g, G.at(0, .10, 0, pitch=rng.uniform(-24, -14)), .30, .42, .06, rng.randrange(16), rng)
    for _ in range(sheets): a = rng.uniform(0, 6.28); d = r * rng.uniform(.6, 1.35); sheet(g, F.at(math.cos(a) * d, .012, math.sin(a) * d, yaw=rng.uniform(0, 360)), .21, .27, rng)

def sheet(g, F, w, h, rng, key=None):
    """贴在地上的一张纸：略微翘角，单面。"""
    r = g.uvr('glow', key or f'note{rng.randrange(8)}'); q = rng.uniform(.0, .03); g.quad(F, (-w / 2, 0, h / 2), (w / 2, q, h / 2), (w / 2, 0, -h / 2), (-w / 2, q * .5, -h / 2), r, 'M_Glow', 1, 0, rng.random())

# ==================================================================== 家具
def table(g, F, w, d, h=.78, rng=None, felt=True, legs=4, top='wood_l'):
    g.cbox(F, -w / 2, w / 2, h - .06, h, -d / 2, d / 2, .018, top, bottom=True, ao=(.9, 1), rng=rng, edge='edge')
    if felt: q = .10; g.quad(F, (-w / 2 + q, h + .004, d / 2 - q), (w / 2 - q, h + .004, d / 2 - q), (w / 2 - q, h + .004, -d / 2 + q), (-w / 2 + q, h + .004, -d / 2 + q), g.suv('felt', w - 2 * q, d - 2 * q, rng))
    g.box(F, -w / 2 + .10, w / 2 - .10, h - .20, h - .06, -d / 2 + .08, d / 2 - .08, 'wood', 'fblr', (.75, .8), rng); xs = [-w / 2 + .13, w / 2 - .13] if legs == 4 else [-w / 2 + .13, 0, w / 2 - .13]
    for x in xs:
        for z in (-d / 2 + .11, d / 2 - .11): g.lathe(F.at(x, 0, z), [(.040, 0), (.030, .12), (.052, h * .58), (.036, h * .64), (.055, h - .20)], 6, 'wood', ao=(.6, .85), vert=True)
def chair(g, F, rng=None, seat='wine'):
    """阅览椅：正面朝 +z。"""
    w, d, h = .44, .43, .46
    g.cbox(F, -w / 2, w / 2, h - .05, h + .02, -d / 2, d / 2, .02, seat, bottom=True, ao=(.85, 1), rng=rng, edge='wood')
    for x in (-w / 2 + .03, w / 2 - .03): g.box(F, x - .02, x + .02, 0, h - .05, d / 2 - .05, d / 2 - .01, 'wood', 'fblr', (.6, .85), rng); G = F.at(x, 0, -d / 2 + .02); g.quad; g.box(G.at(0, 0, 0, pitch=7), -.02, .02, 0, 1.02, -.02, .02, 'wood', 'fblrt', (.6, 1), rng)
    B = F.at(0, 0, -d / 2 + .02, pitch=7); g.box(B, -w / 2 + .05, w / 2 - .05, .90, 1.01, -.015, .015, 'edge', 'fbtd', 1, rng); g.box(B, -w / 2 + .05, w / 2 - .05, .60, .65, -.012, .012, 'wood', 'fbtd', .95, rng)
    for i in range(3): x = -.10 + i * .10; g.box(B, x - .02, x + .02, .65, .90, -.008, .008, 'wood_l', 'fblr', .95, rng)
def armchair(g, F, rng=None, cloth='wine'):
    g.cbox(F, -.42, .42, .10, .42, -.36, .40, .05, cloth, ao=(.7, .95), rng=rng); g.cbox(F.at(0, .30, -.30, pitch=10), -.42, .42, 0, .78, -.12, .10, .06, cloth, ao=(.85, 1), rng=rng)
    for x in (-.42, .42): g.cbox(F.at(x, .10, 0), -.09, .09, 0, .56, -.36, .40, .04, cloth, ao=(.7, 1), rng=rng)
    g.cbox(F, -.32, .32, .42, .52, -.24, .38, .04, 'felt' if cloth == 'blue' else 'cream', ao=(.85, 1), rng=rng, back=False)
    for x in (-.40, .40):
        for z in (-.30, .34): g.box(F, x - .03, x + .03, 0, .10, z - .03, z + .03, 'wood_d', 'fblr', (.5, .6), rng)
def side_table(g, F, rng=None, h=.62):
    g.lathe(F, [(.20, 0), (.04, .06), (.035, h - .10), (.10, h - .04)], 6, 'wood', ao=(.65, .95)); g.lathe(F, [(.10, h - .04), (.27, h - .03), (.28, h), (0, h)], 10, 'wood_l', ao=(.8, 1))
def stool(g, F, rng=None):
    g.lathe(F, [(.17, .40), (.19, .43), (.18, .47), (0, .475)], 8, 'wine', ao=(.8, 1))
    for i in range(3): a = i * 2.094 + .5; g.tube([F.p(math.cos(a) * .20, 0, math.sin(a) * .20), F.p(math.cos(a) * .10, .42, math.sin(a) * .10)], .02, 4, 'wood', ao=(.6, .85))
def ladder(g, F, rng=None, h=4.45, lean=.62):
    """滑轨书梯：顶端挂在黄铜轨上（z=0.60 处），脚下有轮。局部原点在墙心地面。"""
    z0, z1 = .66 + lean, .64; ang = math.degrees(math.atan2(z0 - z1, h)); G = F.at(0, 0, z0, pitch=ang); L = math.hypot(h, z0 - z1)
    for x in (-.24, .24): g.box(G, x - .03, x + .03, .10, L + .12, -.045, .045, 'wood_l', 'flrt', (.75, 1), rng); g.lathe(Frame(F.p(x, .07, z0 - .01), F.y, F.x, F.z * -1), [(0, -.02), (.07, -.02), (.07, .02), (0, .02)], 6, 'brass'); g.box(F, x - .02, x + .02, h - .06, h + .10, .58, .70, 'brass', 'flrtd', 1, rng)
    n = 11
    for i in range(n): y = .36 + i * (L - .5) / (n - 1); g.box(G, -.21, .21, y - .018, y + .018, -.05, .05, 'edge', 'ft' if y < 1.7 else 'fd', 1, rng)
def rail(g, F, x0, x1, y=4.45, z=.60, rng=None):
    g.tube([F.p(x0, y, z), F.p(x1, y, z)], .022, 5, 'brass'); n = max(2, round((x1 - x0) / 1.6))
    for i in range(n): x = x0 + .12 + (x1 - x0 - .24) * i / (n - 1); g.box(F, x - .015, x + .015, y - .03, y + .03, .40, z, 'brass', 'lrtd', .9, rng)
def cart(g, F, rng):
    """还书车。"""
    for y in (.22, .62, 1.0): g.box(F, -.50, .50, y - .03, y, -.24, .24, 'wood_l', 'fblrtd', (.8, 1), rng)
    for x in (-.52, .50): g.box(F, x, x + .025, .12, 1.12, -.25, .25, 'wood', 'fblrt', (.7, 1), rng)
    for y in (.22, .62):
        for sg in (1, -1): G = F if sg > 0 else F.at(yaw=180); row = rng.choice(ROWSET['warm']); u = rng.random(); g.quad(G, (-.50, y, .19), (.50, y, .19), (.50, y + .34, .19), (-.50, y + .34, .19), (u, 1 - (row + 1) * RPX / TEX + 1.5 / TEX, u + 1 / (.34 / RPX * TEX), 1 - row * RPX / TEX - 1 / TEX), 'M_Books', .92)
    book_stack(g, F.at(-.2, 1.0, 0, yaw=20), 4, rng); open_book(g, F.at(.24, 1.0, 0, yaw=-14), .42, .30, rng)
    for x in (-.42, .42):
        for z in (-.19, .19): g.lathe(Frame(F.p(x, .06, z), F.y, F.x, F.z * -1), [(0, -.02), (.06, -.02), (.06, .02), (0, .02)], 7, 'iron')
def globe(g, F, R=.55, rng=None):
    c = F.at(0, .62 + R * 1.05, 0, roll=23); n = 7; prof = [(R * math.cos(t), R * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, n)]; g.lathe(c, prof, 14, uv=g.art('globe'), crease=80); g.band(c.at(pitch=90), R * 1.12, .05, .03, 16, inner=False); g.band(F.at(0, .62 + R * 1.05, 0), R * 1.20, .14, .05, 16, strip='wood_l', inner=False)
    for i in range(4): a = i * math.pi / 2 + .78; x, z = math.cos(a) * R * 1.12, math.sin(a) * R * 1.12; g.lathe(F.at(x, 0, z), [(.035, 0), (.055, .5), (.035, .60 + R * 1.0)], 5, 'wood', ao=(.6, .95), vert=True)
    g.lathe(F, [(.34, .18), (.34, .22), (0, .22)], 8, 'wood', ao=(.7, .8))
def clock(g, F, rng=None):
    """座钟，永远停在三点整。原点在底面中心背后贴墙。"""
    g.cbox(F, -.42, .42, 0, .62, 0, .46, .025, 'wood', ao=(.6, .95), rng=rng, back=False, edge='edge'); g.cbox(F, -.32, .32, .62, 2.05, 0, .38, .02, 'wood', ao=(.9, 1), rng=rng, back=False, edge='edge'); g.quad(F, (-.20, .76, .385), (.20, .76, .385), (.20, 1.92, .385), (-.20, 1.92, .385), g.suv('wood_d', .4, 1.16, rng), ao=.7)
    g.lathe(Frame(F.p(0, .98, .41), F.x, F.z, F.y * -1), [(.0, -.01), (.10, -.01), (.10, .01), (0, .02)], 12, 'brass'); g.box(F, -.008, .008, 1.0, 1.9, .40, .405, 'brass', 'f', 1, rng)
    for x in (-.21, .21): g.box(F, x - .02, x + .02, .74, 1.94, .38, .42, 'brass', 'flr', 1, rng)
    g.cbox(F, -.40, .40, 2.05, 2.86, 0, .44, .025, 'wood', ao=(.95, 1), rng=rng, back=False, edge='edge'); u = g.art('clock'); g.quad(F, (-.33, 2.12, .448), (.33, 2.12, .448), (.33, 2.78, .448), (-.33, 2.78, .448), u)
    g.quad(F, (-.44, 2.86, .47), (.44, 2.86, .47), (0, 3.14, .47), (0, 3.14, .47), g.suv('crown', .88, .3, rng)); g.quad(F, (.44, 2.86, .47), (.44, 2.86, 0), (0, 3.14, 0), (0, 3.14, .47), g.suv('wood', .5, .5, rng)); g.quad(F, (-.44, 2.86, 0), (-.44, 2.86, .47), (0, 3.14, .47), (0, 3.14, 0), g.suv('wood', .5, .5, rng)); g.lathe(F.at(0, 3.14, .24), [(.05, 0), (.09, .08), (.04, .15), (0, .22)], 7, 'brass')
def pot_mums(g, F, rng, s=1.0, stand=0.0):
    if stand: g.lathe(F, [(.22, 0), (.20, .06), (.11, .12), (.11, stand - .10), (.21, stand - .02), (.21, stand)], 7, 'stone', ao=(.65, 1))
    G = F.at(0, stand, 0); g.lathe(G, [(.13 * s, 0), (.21 * s, .29 * s), (.235 * s, .30 * s), (.235 * s, .35 * s), (.19 * s, .35 * s), (0, .30 * s)], 8, 'wine', ao=(.7, 1)); bush(g, G.at(0, .28 * s, 0), .95 * s, .72 * s, rng)
def bush(g, F, w, h, rng, key=None, n=3, sway=.35):
    """菊丛：几片相交的镂空面，法线朝上，明暗干净。"""
    for i in range(n):
        G = F.at(yaw=i * 180 / n + rng.uniform(-12, 12)); r = g.uvr('foliage', key or rng.choice(('bushA', 'bushB'))); ww = w * rng.uniform(.9, 1.08) / 2; N = [(0, .75, .66)] * 4; P = np.array([G.p(-ww, 0, 0), G.p(ww, 0, 0), G.p(ww, h, 0), G.p(-ww, h, 0)]); g.quads(P, ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])), 'M_Foliage', (.68, .68, 1, 1), np.array([F.d(*q) for q in N]), np.array([0, 0, sway, sway]))
def flower(g, F, r, rng, key='mum0', cup=.25):
    """一朵菊花：浅盘形的镂空扇面，花心略凹。"""
    u = g.uvr('foliage', key); m = ((u[0] + u[2]) / 2, (u[1] + u[3]) / 2); n = 6; a0 = rng.uniform(0, 1)
    for i in range(0, n, 2):
        q = [a0 + 2 * math.pi * (i + k) / n for k in (0, 1, 2)]; P = [(math.cos(a) * r, cup * r, math.sin(a) * r) for a in q]; UV = [(m[0] + math.cos(a) * (u[2] - m[0]), m[1] + math.sin(a) * (u[3] - m[1])) for a in q]
        g.quad(F, (0, 0, 0), P[2], P[1], P[0], (m, UV[2], UV[1], UV[0]), 'M_Foliage', (.85, 1, 1, 1), .3, 0, [(0, 1, 0)] * 4)
def ivy(g, F, w, h, rng):
    r = g.uvr('foliage', 'ivy'); t = rng.uniform(.8, 1.0); g.quad(F, (-w / 2, -h, .05), (w / 2, -h, .05), (w / 2, 0, 0), (-w / 2, 0, 0), (r[0], r[3] - (r[3] - r[1]) * t, r[2], r[3]), 'M_Foliage', (.9, .9, .8, .8), (.4, .4, 0, 0), 0, [(0, .5, .86)] * 4)
def leafball(g, c, R, rng, n=7, keys=('leafA', 'leafB'), sway=.3, flat=.74, down=False):
    """书页树冠的一团：大叶簇卡片绕球心相叠，法线从球心向外，两段明暗下是一团干净的体积。"""
    c = np.asarray(c, float); t0 = rng.uniform(0, 6.283)
    for i in range(n):
        z = (1 - 1.55 * (i + .5) / n) if not down else -(1 - 1.4 * (i + .5) / n); t = t0 + i * 2.39996 + rng.uniform(-.3, .3); q = math.sqrt(max(0, 1 - z * z)); d = np.array([q * math.cos(t), q * math.sin(t), z]); p = c + d * R * np.array([.50, .50, .50 * flat]); up = np.array([0, 0, 1.0]) if abs(d[2]) < .85 else np.array([1.0, 0, 0]); x = np.cross(up, d); x /= np.linalg.norm(x); y = np.cross(d, x); a = rng.uniform(0, 6.283); X = x * math.cos(a) + y * math.sin(a); Y = -x * math.sin(a) + y * math.cos(a); s = R * rng.uniform(.74, .94)
        r = g.uvr('foliage', rng.choice(keys)); P = np.array([p - X * s - Y * s, p + X * s - Y * s, p + X * s + Y * s, p - X * s + Y * s]); N = P - (c - np.array([0, 0, R * .35])); N /= np.linalg.norm(N, axis=1, keepdims=True); A = .74 + .26 * np.clip((P[:, 2] - c[2]) / R + .5, 0, 1); g.quads(P, ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])), 'M_Foliage', A, N, sway)
def tree_pier(g, F, H, rng, dirs=(0, 90, 180), crown=1.0, arch=8.6, roots=3, collar=False):
    """三区的节点：书架长成的树。树干盖住墙缝，枝条拱过走廊，枝头是书页叶。"""
    o = F.p(0, 0, 0); lean = np.array([rng.uniform(-.10, .10), rng.uniform(-.10, .10), 0]); hs = [0, .4, 1.4, 4.2, H + .3]; rs = [.98, .70, .58, .55, .50]
    g.tube([o + lean * (h / H) + np.array([0, 0, h]) for h in hs], [r * rng.uniform(.95, 1.05) for r in rs], 7, 'bark', ao=(.62, .85, 1, .9), ulen=5); a0 = rng.uniform(0, 6.283)
    for k in range(roots): a = a0 + k * 6.283 / roots + rng.uniform(-.4, .4); L = rng.uniform(1.45, 1.85); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]) * rng.uniform(-.22, .22); g.tube([o + d * .22 + [0, 0, 1.30], o + d * .60 + [0, 0, .52], o + d * 1.00 + s * .5 + [0, 0, .14], o + d * L + s * 2.0 + [0, 0, -.04]], [.20, .21, .135, .03], 5, 'bark', ao=(.9, .8, .7), ulen=5, rot=18)
    if roots and collar: g.box(F, -.73, .73, H - .64, H + .05, -.73, .73, 'wood', 'fblrtd', (.86, .97), rng, over={'d': 'wood_d'})
    top = o + lean + np.array([0, 0, H - .1])
    for yaw in dirs:
        a = math.radians(yaw + rng.uniform(-14, 14)); d = np.array([math.sin(a), math.cos(a), 0]); L = rng.uniform(2.2, 3.0) * crown; hh = arch - H + rng.uniform(-.1, .6); P = [top, top + d * L * .30 + [0, 0, hh * .58], top + d * L * .68 + [0, 0, hh * .94], top + d * L + [0, 0, hh]]; g.tube(P, [.36, .23, .14, .05], 5, 'bark', ao=(.9, 1))
        leafball(g, P[3] + [0, 0, .25], rng.uniform(1.25, 1.65) * crown, rng, 6)
        if rng.random() < .75: s = np.cross(UPV, d) * rng.choice((-1, 1)); e = P[1] + s * rng.uniform(.9, 1.4) + [0, 0, rng.uniform(.5, .9)]; g.tube([P[1], e], [.15, .04], 4, 'bark'); leafball(g, e, rng.uniform(1.0, 1.35) * crown, rng, 5, ('leafA', 'leafB', 'leafC'))
    leafball(g, top + [0, 0, 1.5], 1.6 * crown, rng, 7, ('leafA', 'leafB', 'leafC'))

def bark_post(g, F, H, rng, sides='fb'):
    """直墙中段的接缝：一条树皮棱，不再立整棵树。"""
    for k, q in enumerate('frbl'):
        if q not in sides: continue
        G = F.at(yaw=k * 90); a, b = .60, .30; z0, z1 = .46, .74; g.quad(G, (-b, 0, z1 + .06), (b, 0, z1 + .06), (b, H + .1, z1), (-b, H + .1, z1), g.suv('bark', 2 * b, H, rng), ao=(.65, .65, 1, 1)); g.quad(G, (b, 0, z1 + .06), (a, 0, z0), (a, H + .1, z0), (b, H + .1, z1), g.suv('bark', .4, H, rng), ao=(.65, .55, .8, 1)); g.quad(G, (-a, 0, z0), (-b, 0, z1 + .06), (-b, H + .1, z1), (-a, H + .1, z0), g.suv('bark', .4, H, rng), ao=(.55, .65, 1, .8)); g.quad(G, (-b, H + .1, z1), (b, H + .1, z1), (a, H + .1, 0), (-a, H + .1, 0), g.suv('bark', 1, .7, rng), ao=.9)
# ==================================================================== 壁龛（在 wall_face 的 void 里）
def arch_frame(g, F, w, h, z0, z1, strip='edge', n=8, rng=None, spring=None, t=.16):
    """拱形门窗套：立边 + 半圆拱，带外缘厚度。w 是净宽，h 是净高。"""
    r = w / 2; ys = h - r if spring is None else spring; pts = [(-r, 0), (-r, ys)] + [(-math.cos(math.pi * i / n) * r, ys + math.sin(math.pi * i / n) * (h - ys)) for i in range(1, n)] + [(r, ys), (r, 0)]; out = []
    for i, (x, y) in enumerate(pts):
        if i in (0, 1): out.append((x - t, y))
        elif i >= len(pts) - 2: out.append((x + t, y))
        else: d = math.hypot(x, y - ys) or 1; out.append((x * (1 + t / d), ys + (y - ys) * (1 + t / d)))
    for i in range(len(pts) - 1):
        a, b, c, d = pts[i], pts[i + 1], out[i + 1], out[i]; g.face(F, (d[0], d[1], z1), (a[0], a[1], z1), (b[0], b[1], z1), (c[0], c[1], z1), strip, 1.0, rng); g.face(F, (a[0], a[1], z1), (a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), 'wood', (.95, .7, .7, .95), rng); g.face(F, (d[0], d[1], z0), (d[0], d[1], z1), (c[0], c[1], z1), (c[0], c[1], z0), 'wood_d', .85, rng)
    return pts, ys

def spandrel(g, F, w, h, W, H, z, strip, rng, n=8, t=.16):
    """拱与方洞之间的三角填板。"""
    r = w / 2; ys = h - r; pts = [(-math.cos(math.pi * i / n) * (r + t * .5), ys + math.sin(math.pi * i / n) * (r + t * .5)) for i in range(n + 1)]
    for i in range(n):
        a, b = pts[i], pts[i + 1]; g.quad(F, (a[0], a[1], z), (b[0], b[1], z), (b[0], H, z), (a[0], H, z), g.suv(strip, abs(b[0] - a[0]) + .01, H - min(a[1], b[1]), rng), ao=.9)
    for sg in (-1, 1): x0, x1 = sorted((sg * W / 2, sg * (r + t * .5))); g.face(F, (x0, 0, z), (x1, 0, z), (x1, H, z), (x0, H, z), 'wood', (.7, .7, .95, .95), rng)

def curtain(g, F, w, h, side, rng, z=.0, strip='wine'):
    """束起来的窗帘：上宽下收，几道褶。"""
    n = 6; tie = h * .42
    for (ya, yb, fa, fb) in ((0, tie, .72, .42), (tie, h, .42, 1.0)):
        for i in range(n):
            f = lambda k, s: side * (w * s * k / n); zz = lambda k: z + (.07 if k % 2 else 0.0); x = [(f(i, fa), ya, zz(i)), (f(i + 1, fa), ya, zz(i + 1)), (f(i + 1, fb), yb, zz(i + 1)), (f(i, fb), yb, zz(i))]
            if side < 0: x = [x[1], x[0], x[3], x[2]]
            g.quad(F, *x, g.suv(strip, w / n, yb - ya, rng, u0=.1 + i * .02), ao=(.85, 1, 1, .85) if i % 2 else (1, .85, .85, 1), g=(.15, .15, 0, 0) if ya == 0 else 0)
    g.box(F, *sorted((side * -.01, side * w * .46)), tie - .04, tie + .04, z - .01, z + .10, 'brass', 'flrtd', 1, rng)

def niche_window(g, F, rng, w=2.3, h=4.5, W=3.0, H=5.38, seat=True):
    """月光窗座：拱窗、窗帘、软垫、花和书。"""
    z = .13; arch_frame(g, F, w, h, z, .47, 'edge', 8, rng); spandrel(g, F, w, h, W, H, .44, 'wood', rng); r = w / 2; ys = h - r; u = g.uvr('glow', 'window'); f = lambda x, y: (u[0] + (u[2] - u[0]) * (x + r) / w, u[1] + (u[3] - u[1]) * y / h)
    pts = [(-r, .5), (r, .5), (r, ys)] + [(math.cos(math.pi * i / 8) * r, ys + math.sin(math.pi * i / 8) * r) for i in range(1, 8)] + [(-r, ys)]
    for i in range(1, len(pts) - 1, 2): q = [pts[0], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]]; g.quad(F, *[(x, y, z) for x, y in q], [f(x, y) for x, y in q], 'M_Glow', 1, 0, .3)
    if seat:
        g.cbox(F, -r, r, 0, .46, .10, .86, .03, 'panel', ao=(.65, .95), rng=rng, back=False, over={'t': 'wood_l', 'l': 'wood', 'r': 'wood'}, edge='edge'); g.cbox(F, -r + .06, r - .06, .46, .58, .14, .82, .04, 'wine', ao=(.85, 1), rng=rng, back=False)
        for sg in (-1, 1): g.cbox(F.at(sg * (r - .30), .58, .30, yaw=sg * -24, pitch=16), -.21, .21, 0, .36, -.06, .06, .05, 'frieze' if sg > 0 else 'blue', ao=(.9, 1), rng=rng)
        book_stack(g, F.at(.12, .58, .5), 3, rng); open_book(g, F.at(-.30, .58, .55, yaw=20), .44, .30, rng)
    for sg in (-1, 1): curtain(g, F.at(sg * r, .5, .50), .62, h - .55, -sg, rng)
    g.tube([F.p(-r - .1, h - .02, .54), F.p(r + .1, h - .02, .54)], .025, 5, 'brass')

def niche_fire(g, F, rng):
    """壁炉：石座、火光、炉台摆件、上方一幅画。"""
    for (x0, x1, y0, y1, z1) in ((-1.33, -.72, 0, 1.06, .74), (.72, 1.33, 0, 1.06, .74), (-1.35, 1.35, 1.02, 1.36, .77)): g.cbox(F, x0, x1, y0, y1, .05, z1, .03, 'stone', bottom=y0 > 0, ao=(.72, 1), rng=rng, back=False)
    g.cbox(F, -1.52, 1.52, 1.36, 1.46, .05, .86, .025, 'wood_l', bottom=True, ao=(.9, 1), rng=rng, back=False, edge='edge'); g.quad(F, (-.72, 0, .12), (.72, 0, .12), (.72, 1.02, .12), (-.72, 1.02, .12), g.suv('iron', 1.44, 1.02, rng), ao=.5); g.glow(F, (-.60, .06, .30), (.60, .06, .30), (.60, .72, .22), (-.60, .72, .22), 'fire')
    for i in range(3): G = F.at(-.35 + i * .33, .10, .40, yaw=rng.uniform(-20, 20)); g.tube([G.p(-.28, .02, 0), G.p(.28, .02 + .05 * (i % 2), .03)], .06, 6, 'bark', ao=(.6, .6))
    g.box(F, -1.25, 1.25, 0, .06, .74, 1.18, 'stone', 'flrt', (.7, .95), rng); q = g.art('pic1'); g.box(F, -1.02, 1.02, 2.06, 3.52, .16, .22, 'wood_d', 'flrtd', .9, rng); g.quad(F, (-1.0, 2.08, .23), (1.0, 2.08, .23), (1.0, 3.5, .23), (-1.0, 3.5, .23), q); g.quad(F, (-1.5, 1.46, .12), (1.5, 1.46, .12), (1.5, 5.38, .12), (-1.5, 5.38, .12), g.suv('wine', 3.0, 3.9, rng), ao=(.7, .7, .85, .85))
    book_stack(g, F.at(-1.1, 1.46, .5), 4, rng); banker(g, F.at(1.05, 1.46, .5, yaw=0)); pot_mums(g, F.at(.45, 1.46, .5), rng, .6)

def niche_clock(g, F, rng):
    g.quad(F, (-1.5, 0, .12), (1.5, 0, .12), (1.5, 5.38, .12), (-1.5, 5.38, .12), g.suv('wine', 3.0, 5.38, rng), ao=(.6, .6, .85, .85)); clock(g, F.at(0, 0, .13), rng);
    for sg in (-1, 1): pot_mums(g, F.at(sg * 1.0, 0, .55), rng, .85, .62); G = F.at(sg * .98, 3.1, 0); q = g.art('pic2' if sg < 0 else 'stars'); g.quad(G, (-.40, -.40, .16), (.40, -.40, .16), (.40, .40, .16), (-.40, .40, .16), q)
def niche_board(g, F, rng):
    """留言板：真便签翘着角，底下一张长椅。"""
    g.quad(F, (-1.5, 0, .12), (1.5, 0, .12), (1.5, 5.38, .12), (-1.5, 5.38, .12), g.suv('wood', 3.0, 5.38, rng), ao=(.6, .6, .85, .85)); g.box(F, -1.42, 1.42, 1.15, 2.86, .12, .24, 'wood_d', 'flrtd', (.9, 1), rng); g.quad(F, (-1.38, 1.18, .25), (1.38, 1.18, .25), (1.38, 2.83, .25), (-1.38, 2.83, .25), g.art('board'))
    for i in range(16): x, y = rng.uniform(-1.2, 1.2), rng.uniform(1.35, 2.7); w = .17; q = rng.uniform(.04, .09); r = g.uvr('glow', f'note{rng.randrange(8)}'); a = rng.uniform(-.03, .03); g.quad(F, (x - w / 2, y - w * .6, .26 + q), (x + w / 2, y - w * .6 + a, .26 + q), (x + w / 2 + a, y + w * .6 + a, .262), (x - w / 2 + a, y + w * .6, .262), r, 'M_Glow', 1, 0, rng.random())
    g.sign(F.at(0, 3.25, .20), 1.7, .53, 'quiet'); g.cbox(F, -1.15, 1.15, .38, .46, .50, .95, .02, 'wood_l', bottom=True, rng=rng, edge='edge')
    for x in (-1.0, 1.0): g.box(F, x - .04, x + .04, 0, .38, .54, .91, 'wood', 'fblr', (.6, .8), rng)
    for x in (-.9, .9): sconce(g, F.at(x, 0, -.32), 3.9)
def niche_globe(g, F, rng):
    g.quad(F, (-1.5, 0, .12), (1.5, 0, .12), (1.5, 5.38, .12), (-1.5, 5.38, .12), g.suv('blue', 3.0, 5.38, rng), ao=(.6, .6, .85, .85)); globe(g, F.at(0, 0, .98), .62, rng); G = F.at(0, 3.35, 0); r = .95
    g.box(G, -r - .06, r + .06, -r - .06, r + .06, .12, .19, 'brass', 'flrtd', 1, rng); g.quad(G, (-r, -r, .20), (r, -r, .20), (r, r, .20), (-r, r, .20), g.art('stars'))
def niche_banner(g, F, rng):
    """菊花帷幔，前面一张扶手椅和落地灯。"""
    g.quad(F, (-1.5, 0, .12), (1.5, 0, .12), (1.5, 5.38, .12), (-1.5, 5.38, .12), g.suv('wood', 3.0, 5.38, rng), ao=(.6, .6, .85, .85)); u = g.art('banner'); n = 6
    for i in range(n): x = [-.95 + 1.9 * k / n for k in (i, i + 1)]; z = [.22 + (.05 if k % 2 else 0) for k in (i, i + 1)]; ua, ub = [u[0] + (u[2] - u[0]) * k / n for k in (i, i + 1)]; g.quad(F, (x[0], 2.2, z[0]), (x[1], 2.2, z[1]), (x[1], 4.9, z[1]), (x[0], 4.9, z[0]), (ua, u[1], ub, u[3]), ao=(.95, .95, .85, .85), g=(.12, .12, 0, 0)); g.tri(F, (x[0], 2.2, z[0]), ((x[0] + x[1]) / 2, 1.98, z[0]), (x[1], 2.2, z[1]), (g.suv('brass', .1, .1, rng)))
    g.tube([F.p(-1.08, 4.93, .26), F.p(1.08, 4.93, .26)], .035, 6, 'brass'); armchair(g, F.at(-.35, 0, .85, yaw=8), rng); floor_lamp(g, F.at(.75, 0, .55), rng); side_table(g, F.at(.55, 0, 1.0), rng); book_stack(g, F.at(.55, .62, 1.0), 2, rng)
NICHES = {'window': niche_window, 'fire': niche_fire, 'clock': niche_clock, 'board': niche_board, 'globe': niche_globe, 'banner': niche_banner}

# ==================================================================== 机关、信标
def lever_case(g, F, rng, name, sign='pull'):
    """拉杆书柜：黄铜框小柜，一排深色书里只有一本橘色的亮着。原点在底面中心背后；书单独成 A_ 对象。"""
    g.cbox(F, -.62, .62, 0, .95, 0, .52, .025, 'wood', ao=(.62, .96), rng=rng, back=True, over={'t': 'wood_l'}, edge='edge'); inset(g, F, -.52, .52, .07, .41, .52)
    for x in (-.60, .52): g.box(F, x, x + .08, .95, 2.18, 0, .44, 'brass', 'fblr', (.9, 1), rng)
    g.box(F, -.52, .52, .95, 2.18, 0, .06, 'wood_d', 'fb', .7, rng); g.cbox(F, -.68, .68, 2.18, 2.40, -.02, .50, .03, 'frieze', bottom=True, ao=(.9, 1), rng=rng, edge='edge')
    for (y, row) in ((.95, 1), (1.56, 2)): u = rng.random(); g.quad(F, (-.52, y + .04, .26), (.52, y + .04, .26), (.52, y + .57, .26), (-.52, y + .57, .26), (u, 1 - (row + 1) * RPX / TEX + 1.5 / TEX, u + 1.04 / (.53 / RPX * TEX), 1 - row * RPX / TEX - 1 / TEX), 'M_Books', .62); g.box(F, -.52, .52, y, y + .04, .06, .42, 'edge', 'ftd', 1, rng)
    g.sign(F.at(0, 0, .53), 1.05, .236, sign, y=.62); G = F.at(0, 2.40, .22); g.lathe(G, [(.10, 0), (.03, .04), (.03, .14)], 6, 'brass'); lantern_body(g, G.at(0, .16, 0), .72)
    o = F.p(0, .99, .30); u0, v0, u1, v1 = g.cover(3)
    with g.on(name, o):                                                     # 对的那本书：橘色封面朝外、菊花徽、夹着发光便签
        w, d, h = .235, .22, .50; u0, u1 = u0 + .0085, u1 - .001; g.quad(F, (-w / 2, .99, .42), (w / 2, .99, .42), (w / 2, .99 + h, .42), (-w / 2, .99 + h, .42), g.suv('brass', w, h, rng, u0=.2)); k = .012; g.quad(F, (-w / 2 + k, .99 + k, .424), (w / 2 - k, .99 + k, .424), (w / 2 - k, .99 + h - k, .424), (-w / 2 + k, .99 + h - k, .424), (u0, v0, u1, v1)); q = .074; g.quad(F, (-q, 1.275 - q, .43), (q, 1.275 - q, .43), (q, 1.275 + q, .43), (-q, 1.275 + q, .43), g.uvr('glow', 'mumglow'), 'M_Glow', 1, 0, .5)
        for sg in (-1, 1): a = [(sg * w / 2, .99, .42), (sg * w / 2, .99, .28), (sg * w / 2, .99 + h, .28), (sg * w / 2, .99 + h, .42)]; g.quad(F, *(a if sg > 0 else [a[1], a[0], a[3], a[2]]), (u0 + .001, v0 + .015, u0 + .003, v1 - .015))
        g.quad(F, (-w / 2, .99 + h, .42), (w / 2, .99 + h, .42), (w / 2, .99 + h, .28), (-w / 2, .99 + h, .28), g.suv('pages', w, .14, rng)); g.quad(F, (-.035, .99 + h - .02, .40), (.035, .99 + h - .02, .40), (.045, .99 + h + .13, .43), (-.025, .99 + h + .13, .43), g.uvr('glow', 'slip'), 'M_Glow', 1, 0, .5)

def terminal(g, F, rng):
    """目录卡终端：卡片柜 + 斜面检索屏 + 绿罩灯。原点在底面中心，正面 +z。"""
    g.cbox(F, -.95, .95, 0, .16, -.42, .42, .02, 'wood_d', ao=(.55, .75), rng=rng); g.box(F, -.88, .88, .16, 1.18, -.36, .36, 'blue', 'blr', (.75, .95), rng); drawers(g, F, -.88, .88, .16, 1.18, .36, rng, (.8, 1), pulls=3, low=2); g.cbox(F, -.98, .98, 1.18, 1.27, -.44, .46, .02, 'wood_l', bottom=True, rng=rng, edge='edge')
    G = F.at(-.12, 1.27, .02, pitch=0); a = .46; g.quad(G, (-a, 0, .34), (a, 0, .34), (a, .46, -.10), (-a, .46, -.10), g.suv('brass', 2 * a, .6, rng)); q = .035; f = lambda t: (.46 * t, .34 - .44 * t); (y0, z0), (y1, z1) = f(.07), f(.93); e = .012
    g.glow(G, (-a + q, y0 + e, z0 + e), (a - q, y0 + e, z0 + e), (a - q, y1 + e, z1 + e), (-a + q, y1 + e, z1 + e), 'screen'); g.face(G, (a, 0, -.10), (-a, 0, -.10), (-a, .46, -.10), (a, .46, -.10), 'wood', .9, rng)
    for sg in (-1, 1): t = [(sg * a, 0, .34), (sg * a, 0, -.10), (sg * a, .46, -.10)]; g.tri(G, *(t if sg > 0 else [t[1], t[0], t[2]]), g.suv('wood', .4, .4, rng))
    banker(g, F.at(.68, 1.27, -.06), rng, 1.25); book_stack(g, F.at(.66, 1.27, .28, yaw=90), 2, rng, w=(.2, .24)); g.sign(F.at(0, 0, .37), .86, .24, 'index', y=.34)

def beacon(g, F, rng):
    """灯塔信标：一摞大书叠成的小灯塔，顶上一盏灯。高约 3.3 米。"""
    y = 0
    for i, (w, h) in enumerate(((1.50, .22), (1.30, .20), (1.10, .24), (.92, .20), (.84, .26), (.74, .20), (.68, .24), (.60, .20), (.56, .22))): flat_book(g, F.at(0, y, 0, yaw=rng.uniform(-26, 26) + 90 * (i % 4)), w * .86, w, h, (3, 1, 4, 2, 9, 15, 5, 11, 3)[i], rng); y += h
    g.lathe(F.at(0, y, 0), [(.42, 0), (.42, .07), (.34, .10)], 10, 'brass', ao=(.8, 1)); G = F.at(0, y + .10, 0); g.lathe(G, [(.24, 0), (.24, .50)], 10, mat='M_Glow', uv=g.uvr('glow', 'bulb'), b=.9)
    for i in range(6): a = i * math.pi / 3; g.tube([G.p(math.cos(a) * .31, 0, math.sin(a) * .31), G.p(math.cos(a) * .31, .52, math.sin(a) * .31)], .016, 4, 'brass')
    g.band(G.at(0, .22, 0), .325, .03, .02, 12); g.lathe(G, [(0, .50), (.40, .50), (.40, .55), (.16, .82), (.05, .86), (.07, .93), (0, 1.02)], 10, 'wine', ao=(.8, 1)); return y + .35

def grille_leaf(g, F, w, h, rng, mirror=1, t=.05):
    """闸门的一扇：黄铜立杆、横档、花格和半朵菊花。原点在门轴底部，门扇向 +x*mirror 伸出。"""
    X = lambda a, b: sorted((mirror * a, mirror * b)); bx = lambda a, b, y0, y1, z=t, s='brass', f='fblrtd': g.box(F, *X(a, b), y0, y1, -z, z, s, f, 1.0, rng)
    bx(0, .12, .04, h, .06); bx(w - .10, w - .01, .04, h - .1, .06); bx(.12, w - .10, .04, .18); bx(.12, w - .10, 1.12, 1.22); bx(.12, w - .10, h - .34, h - .24); n = max(4, round((w - .3) / .26))
    for i in range(n): x = .12 + (w - .22) * (i + 1) / (n + 1); bx(x - .016, x + .016, 1.22, h - .34, .016, 'brass', 'fblr'); g.lathe(F.at(mirror * x, h - .24, 0), [(.035, 0), (.05, .07), (0, .30)], 5, 'brass')
    r = g.uvr('foliage', 'lattice'); m = max(1, round((w - .22) / .94)); x0, x1 = X(.12, w - .10); g.quad(F, (x0, .18, 0), (x1, .18, 0), (x1, 1.12, 0), (x0, 1.12, 0), (r[0], r[1], r[0] + (r[2] - r[0]) * (.5 if m == 1 else 1), r[3]), 'M_Foliage', 1); u = g.uvr('foliage', 'mum0'); R = min(1.15, w * .42); cy = h * .56; mx = (u[0] + u[2]) / 2
    for zz, back in ((t + .02, 0), (-t - .02, 1)):                            # 两扇合起来是一整朵
        a, b = (w - R, w - .005) if mirror > 0 else (-w + .005, -w + R); uv = (u[0], u[1], mx, u[3]) if mirror > 0 else (mx, u[1], u[2], u[3]); q = [(a, cy - R, zz), (b, cy - R, zz), (b, cy + R, zz), (a, cy + R, zz)]
        if back: q = [q[1], q[0], q[3], q[2]]; uv = (uv[2], uv[1], uv[0], uv[3])
        g.quad(F, *q, uv, 'M_Foliage', 1, 0, 0)

def guide_lamp(g, F, static=True, R=.36):
    """地上的引路灯：黄铜圈（静态）和点亮后的光花（放在 A_Guide_ 对象里）。"""
    def face(u, r, y, mat, kx, ky, ao): m = ((u[0] + u[2]) / 2, (u[1] + u[3]) / 2); g.disc(F, r, y, 16, mat, uvfn=lambda x, z: (m[0] + x / r * (u[2] - u[0]) * kx, m[1] - z / r * (u[3] - u[1]) * ky), ao=(ao, ao))
    if static: g.lathe(F, [(R + .055, .002), (R + .040, .040), (R + .008, .048), (R, .036)], 16, 'brass', ao=(.8, 1, 1, .8)); face(g.art('banner'), R, .036, 'M_Trim', .43, .30, .86)      # 没亮时是一片珐琅菊花
    else: face(g.uvr('glow', 'guide'), R * .97, .054, 'M_Glow', .48, .48, 1.0)

def cross_arch(g, A, B, h0, h1, rng, strip='wood', lamp=True, n=9, w=.34, t=.34, brass=True):
    """跨过走廊的木拱：A、B 是两侧柱顶的世界坐标（同高），拱心抬到 h1（相对 A 的高度）。"""
    A, B = np.asarray(A, float), np.asarray(B, float); L = np.linalg.norm(B - A); x = (B - A) / L; F = Frame((A + B) / 2, x, UPV, np.cross(x, UPV)); pts = []
    for i in range(n + 1): s = -1 + 2 * i / n; pts.append((s * L / 2, h0 + (h1 - h0) * (1 - abs(s) ** 2.2)))
    ao = 1.0
    for i in range(n):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]; g.face(F, (xa, ya, w / 2), (xb, yb, w / 2), (xb, yb + t, w / 2), (xa, ya + t, w / 2), strip, ao, rng); g.face(F, (xb, yb, -w / 2), (xa, ya, -w / 2), (xa, ya + t, -w / 2), (xb, yb + t, -w / 2), strip, ao, rng); g.face(F, (xa, ya, -w / 2), (xb, yb, -w / 2), (xb, yb, w / 2), (xa, ya, w / 2), 'wood_d', .72, rng); g.face(F, (xa, ya + t, w / 2), (xb, yb + t, w / 2), (xb, yb + t, -w / 2), (xa, ya + t, -w / 2), 'edge', 1, rng)
    if brass:
        for sg in (1, -1): D = F.at(0, h1 + t * .5, sg * (w / 2 + .004), yaw=0 if sg > 0 else 180).at(pitch=90); g.lathe(D, [(.23, 0), (.16, .05), (0, .07)], 8, 'brass')
    return F.at(0, h1, 0)

def balustrade(g, A, B, rng, h=1.08, gap=.42, style='wood', ends=(True, True), post=.12):
    """栏杆：扶手、地梁、方栏杆带菱形节，端头立柱。A、B 是地面上的世界坐标，可以有高差。"""
    A, B = np.asarray(A, float), np.asarray(B, float); d = B - A; L = math.hypot(d[0], d[1]); x = np.array([d[0], d[1], 0]) / L; F = Frame(A, x, UPV, np.cross(x, UPV)); sl = d[2] / L; Y = lambda q: sl * q; hr, body, foot = {'wood': ('edge', 'wood_l', 'wood'), 'brass': ('brass', 'brass', 'iron'), 'stone': ('stone', 'stone', 'stone')}[style]
    for (y0, y1, w, s) in ((h - .09, h, .085, hr), (.04, .14, .06, foot)):
        P = lambda q, y, z: (q + (.015 if q else -.015), y + Y(q), z)                      # 两头各多伸一点，弯道上相邻两段不露豁口
        g.face(F, P(0, y0, w), P(L, y0, w), P(L, y1, w), P(0, y1, w), s, 1, rng); g.face(F, P(L, y0, -w), P(0, y0, -w), P(0, y1, -w), P(L, y1, -w), s, 1, rng); g.face(F, P(0, y1, w), P(L, y1, w), P(L, y1, -w), P(0, y1, -w), 'wood_l' if style == 'wood' else s, 1, rng); g.face(F, P(0, y0, -w), P(L, y0, -w), P(L, y0, w), P(0, y0, w), s, .65, rng)
    n = max(1, round(L / gap)); w = .022
    for i in range(n):
        q = L * (i + .5) / n; y = Y(q); g.box(F.at(q, y, 0), -w, w, .14, h - .09, -w, w, body, 'fblr', (.85, .95), rng)
        if i % 4 == 1 or n < 3: g.lathe(F.at(q, y + h * .5, 0), [(w, -.10), (.055, 0), (w, .10)], 4, 'brass', crease=1)
    for k, e in enumerate(ends):
        if e: q = 0 if k == 0 else L; G = F.at(q, Y(q), 0); g.cbox(G, -post, post, 0, h + .10, -post, post, .02, 'wood' if style == 'wood' else 'stone' if style == 'stone' else 'iron', ao=(.7, 1), rng=rng, edge='edge'); g.lathe(G.at(0, h + .10, 0), [(.08, 0), (.12, .08), (0, .20)], 6, 'brass')
