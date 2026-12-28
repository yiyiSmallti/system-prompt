"""numpy 软光栅：图标和预览都用它画，不依赖显卡，重跑逐字节一致。

shade(mode='game') 就是规格里的两段平涂：N·L 硬边分亮暗，亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R。
shade(mode='icon') 在这之上加投影、高光、边缘光、金属反射带、彩色描边和辉光，给背包图标用。
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

F32 = np.float32


def rgbf(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F32)


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Tex:
    """贴图带 mip 的双线性采样。"""

    def __init__(s, path, fx=None):
        A = np.asarray(Image.open(path)).astype(F32) / 255
        s.alpha = A.shape[2] == 4
        s.mips = [A]
        while min(s.mips[-1].shape[:2]) > 4 and len(s.mips) < 7:
            m = s.mips[-1]
            s.mips.append((m[::2, ::2] + m[1::2, ::2] + m[::2, 1::2] + m[1::2, 1::2]) / 4)
        s.fx = fx

    def sample(s, uv, lod):
        out = np.empty((len(uv), s.mips[0].shape[2]), F32)
        L = np.clip(np.round(lod).astype(int), 0, len(s.mips) - 1)
        for k in np.unique(L):
            i = np.flatnonzero(L == k)
            A = s.mips[k]
            H, W = A.shape[:2]
            x = uv[i, 0] * W - .5
            y = (1 - uv[i, 1]) * H - .5
            x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
            fx, fy = (x - x0)[:, None].astype(F32), (y - y0)[:, None].astype(F32)
            X0, X1 = np.clip(x0, 0, W - 1), np.clip(x0 + 1, 0, W - 1)
            Y0, Y1 = np.clip(y0, 0, H - 1), np.clip(y0 + 1, 0, H - 1)
            out[i] = (A[Y0, X0] * (1 - fx) + A[Y0, X1] * fx) * (1 - fy) + (A[Y1, X0] * (1 - fx) + A[Y1, X1] * fx) * fy
        return out

    def fxs(s, uv):
        if s.fx is None:
            return np.zeros((len(uv), 2), F32)
        H, W = s.fx.shape[:2]
        x = np.clip((uv[:, 0] * W).astype(int), 0, W - 1)
        y = np.clip(((1 - uv[:, 1]) * H).astype(int), 0, H - 1)
        return s.fx[y, x].astype(F32) / 255


class Lib:
    """材质表和贴图。"""

    def __init__(s, mats, texdir, fx=None):
        s.names = sorted(mats)
        s.id = {n: i for i, n in enumerate(s.names)}
        s.m = [mats[n] for n in s.names]
        s.color = np.array([rgbf(m['color']) for m in s.m])
        s.shade = np.array([rgbf(m['shade']) for m in s.m])
        s.kind = [m['kind'] for m in s.m]
        s.alpha = np.array([m.get('alpha', 1) for m in s.m], F32)
        s.night = np.array([m.get('night', 0) for m in s.m], F32)
        s.tex = {}
        for m in s.m:
            t = m.get('tex')
            if t and t not in s.tex:
                s.tex[t] = Tex(Path(texdir) / t, None if fx is None else fx.get(t[3:-4]))
        s.texof = [m.get('tex') for m in s.m]


class Tris:
    """一批三角面的世界坐标数组。"""

    def __init__(s, meshes, lib, mats4=None):
        P, N, UV, R, M, L, cr = [], [], [], [], [], [], []
        base = 0
        for k, m in enumerate(meshes):
            p, n = m.P[m.I], m.N
            if mats4 is not None and mats4[k] is not None:
                A, t = mats4[k]
                p = p @ A.T + t
                n = unit(n @ np.linalg.inv(A))
            P.append(p)
            N.append(n)
            UV.append(m.UV)
            R.append(m.Col[..., 0])
            M.append([lib.id[x] for x in m.M])
            L.append(m.lg + base)
            base += int(m.lg.max()) + 1 if len(m.lg) else 0
        s.P, s.N, s.UV, s.R = np.concatenate(P), np.concatenate(N), np.concatenate(UV), np.concatenate(R)
        s.M, s.L = np.concatenate(M).astype(int), np.concatenate(L).astype(int)

    def sub(s, i):
        o = Tris.__new__(Tris)
        o.P, o.N, o.UV, o.R, o.M, o.L = s.P[i], s.N[i], s.UV[i], s.R[i], s.M[i], s.L[i]
        return o


class Cam:
    """透视相机。yaw 是相机绕到物体右侧的角度（0 = 正对 -Y 面），pitch 是俯角。"""

    def __init__(s, target, dist, yaw=30, pitch=25, fov=20, roll=0):
        y, p = math.radians(yaw), math.radians(pitch)
        d = np.array([math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)])
        s.z = d
        s.x = np.array([math.cos(y), math.sin(y), 0])
        s.y = np.cross(s.z, s.x)
        if roll:
            c, q = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            s.x, s.y = s.x * c + s.y * q, s.y * c - s.x * q
        s.R = np.stack([s.x, s.y, s.z])
        s.eye = np.asarray(target, float) + d * dist
        s.f = 1 / math.tan(math.radians(fov) / 2)
        s.cx = s.cy = 0.

    def view(s, P):
        return (P - s.eye) @ s.R.T

    def project(s, P, W, H):
        v = s.view(P)
        z = -v[..., 2]
        k = s.f * H / 2
        return np.stack([W / 2 + (v[..., 0] / z - s.cx) * k, H / 2 - (v[..., 1] / z - s.cy) * k], -1), z

    def fit(s, P, frac, W, H):
        """调焦距和主点，让包围盒最长边占画面 frac。"""
        v = s.view(P)
        q = v[:, :2] / -v[:, 2:]
        a, b = q.min(0), q.max(0)
        s.cx, s.cy = (a + b) / 2
        w, h = b - a
        s.f = min(frac * W / (w * H / 2), frac * H / (h * H / 2))
        return s


def raster(S, IZ, W, H, floor=None, cull=1):
    """S (T,3,2) 屏幕坐标，IZ (T,3) 越大越近。返回三角号和两个重心坐标。cull=1 只画正面，-1 只画背面，0 都画。
    floor 给定时只收比它更远的片元（深度剥离）。"""
    tri = np.full((H, W), -1, np.int32)
    zb = np.full((H, W), -1e30, F32)
    B1 = np.zeros((H, W), F32)
    B2 = np.zeros((H, W), F32)
    xs, ys = np.arange(W, dtype=F32) + .5, np.arange(H, dtype=F32) + .5
    a, b, c = S[:, 0], S[:, 1], S[:, 2]
    ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    lo = np.floor(S.min(1) - .5).astype(int)
    hi = np.ceil(S.max(1) + .5).astype(int)
    lo = np.maximum(lo, 0)
    hi = np.minimum(hi, [W, H])
    ok = (np.abs(ar) > 1e-9) & (hi > lo).all(1)
    if cull == 1:
        ok &= ar < 0            # 屏幕 y 朝下，正面是负
    elif cull == -1:
        ok &= ar > 0
    for t in np.flatnonzero(ok):
        x0, y0 = lo[t]
        x1, y1 = hi[t]
        X, Y = xs[x0:x1] - F32(a[t, 0]), (ys[y0:y1] - F32(a[t, 1]))[:, None]
        k = 1 / ar[t]
        w1 = X * F32((c[t, 1] - a[t, 1]) * k) - Y * F32((c[t, 0] - a[t, 0]) * k)
        w2 = Y * F32((b[t, 0] - a[t, 0]) * k) - X * F32((b[t, 1] - a[t, 1]) * k)
        m = (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1)
        if not m.any():
            continue
        i0, i1, i2 = IZ[t]
        z = F32(i0) + w1 * F32(i1 - i0) + w2 * F32(i2 - i0)
        sl = (slice(y0, y1), slice(x0, x1))
        m &= z > zb[sl]
        if floor is not None:
            m &= z < floor[sl]
        np.copyto(zb[sl], z, where=m)
        np.copyto(tri[sl], np.int32(t), where=m)
        np.copyto(B1[sl], w1, where=m)
        np.copyto(B2[sl], w2, where=m)
    return tri, zb, B1, B2


class Frag:
    """一层片元的插值属性，只存有覆盖的像素。"""

    def __init__(s, T, cam, buf, zs, W, H, lib):
        tri, zb, B1, B2 = buf
        s.mask = tri >= 0
        s.ij = np.flatnonzero(s.mask)
        t = tri.ravel()[s.ij]
        s.t = t
        b1, b2 = B1.ravel()[s.ij], B2.ravel()[s.ij]
        w = np.stack([1 - b1 - b2, b1, b2], 1) / zs[t].astype(F32)
        w /= w.sum(1, keepdims=True)
        s.w = w
        s.z = (w * zs[t]).sum(1)
        s.P = np.einsum('ij,ijk->ik', w, T.P[t].astype(F32))
        n = unit(np.einsum('ij,ijk->ik', w, T.N[t].astype(F32)))
        s.n = n
        s.nv = (n @ cam.R.T.astype(F32))
        s.view = unit((cam.eye - s.P).astype(F32)) @ cam.R.T.astype(F32)
        s.R = (w * T.R[t]).sum(1)
        s.M = T.M[t]
        s.L = T.L[t]
        uv = np.einsum('ij,ijk->ik', w, T.UV[t].astype(F32))
        # 每个三角的 mip 级别
        S, _ = cam.project(T.P, W, H)
        e1, e2 = S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]
        ap = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
        u1, u2 = T.UV[:, 1] - T.UV[:, 0], T.UV[:, 2] - T.UV[:, 0]
        au = np.abs(u1[:, 0] * u2[:, 1] - u1[:, 1] * u2[:, 0])
        s.tex = np.ones((len(t), 3), F32)
        s.a = np.ones(len(t), F32)
        s.fx = np.zeros((len(t), 2), F32)
        for name, tx in lib.tex.items():
            i = np.flatnonzero(np.isin(s.M, [k for k, q in enumerate(lib.texof) if q == name]))
            if len(i) == 0:
                continue
            hh, ww = tx.mips[0].shape[:2]
            lod = .5 * np.log2(np.maximum(au[t[i]] * hh * ww, 1e-9) / np.maximum(ap[t[i]], 1e-9)) - .35
            q = tx.sample(uv[i], lod)
            s.tex[i] = q[:, :3]
            if tx.alpha:
                s.a[i] = q[:, 3]
            s.fx[i] = tx.fxs(uv[i])


def shadow_map(T, idx, L, n=1400, pad=.02):
    """平行光阴影图。返回查询函数 world -> 0..1（1 = 被照到）。"""
    ref = np.array([0, 0, 1.]) if abs(L[2]) < .95 else np.array([0, 1., 0])
    x = unit(np.cross(ref, L))
    y = np.cross(L, x)
    B = np.stack([x, y, L])
    q = T.P[idx] @ B.T
    a, b = q[..., :2].reshape(-1, 2).min(0), q[..., :2].reshape(-1, 2).max(0)
    sz = (b - a).max() * (1 + pad)
    c = (a + b) / 2
    S = (q[..., :2] - c) / sz * n + n / 2
    tri, zb, _, _ = raster(S, q[..., 2], n, n, cull=0)
    bias = sz * .0035

    def look(P, N):
        p = (P + N * bias * 1.2) @ B.T
        u = (p[:, 0] - c[0]) / sz * n + n / 2 - .5
        v = (p[:, 1] - c[1]) / sz * n + n / 2 - .5
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - i, v - j
        s = 0
        for di, dj, w in ((0, 0, (1 - fu) * (1 - fv)), (1, 0, fu * (1 - fv)), (0, 1, (1 - fu) * fv), (1, 1, fu * fv)):
            a, b = i + di, j + dj
            ok = (a >= 0) & (b >= 0) & (a < n) & (b < n)
            z = np.full(len(P), -1e30, F32)
            z[ok] = zb[b[ok], a[ok]]
            s = s + w * (z < p[:, 2] + bias * .6)
        return s
    return look


def grow(m, r):
    """圆形膨胀 r 像素。"""
    if r < 1:
        return m
    out = m.copy()
    R = int(math.ceil(r))
    for dy in range(-R, R + 1):
        w = r * r - dy * dy
        if w < 0:
            continue
        w = int(math.sqrt(w))
        q = m.copy()
        # 横向膨胀 w
        k = 1
        left = w
        while left > 0:
            s = min(k, left)
            q[:, s:] |= q[:, :-s].copy()
            q[:, :-s] |= q[:, s:].copy()
            left -= s
            k *= 2
        if dy >= 0:
            out[dy:] |= q[:q.shape[0] - dy] if dy else q
        else:
            out[:dy] |= q[-dy:]
    return out


def prune(E, n):
    """去掉不足 n 个像素的零碎短线。"""
    L, k = ndimage.label(E, np.ones((3, 3)))
    keep = np.bincount(L.ravel(), minlength=k + 1) >= n
    keep[0] = False
    return keep[L]


def edges(shape, fr, cam, px, creases=True, alb=None):
    """内部线：部件交界、自遮挡、硬折边。返回布尔图。"""
    H, W = shape
    C = np.zeros(H * W, bool)
    C[fr.ij] = True
    C = C.reshape(H, W)

    def full(v, fill=0):
        A = np.full((H * W, *v.shape[1:]), fill, v.dtype)
        A[fr.ij] = v
        return A.reshape(H, W, *v.shape[1:])
    L, Z, N = full(fr.L, -1), full(fr.z.astype(F32)), full(fr.nv.astype(F32))
    A = full(fr.tex.astype(F32))
    sl = np.sqrt(np.maximum(1 - N[..., 2] ** 2, 0)) / np.maximum(np.abs(N[..., 2]), .12)
    E = np.zeros((H, W), bool)
    for ax in (0, 1):
        a = [slice(None)] * 2
        b = [slice(None)] * 2
        a[ax], b[ax] = slice(0, -1), slice(1, None)
        a, b = tuple(a), tuple(b)
        both = C[a] & C[b]
        dz = np.abs(Z[a] - Z[b])
        pw = Z[a] * px
        tol = pw * (2.5 + 2.2 * np.minimum(np.maximum(sl[a], sl[b]), 8))
        nd = (N[a] * N[b]).sum(-1)
        dl = L[a] != L[b]
        da = np.abs(A[a] - A[b]).sum(-1)
        e = both & ((dl & ((dz > tol * .5) | (nd < .97) | (da > .22))) | (dz > tol))
        if creases:
            e |= both & (nd < .80)
        E[a] |= e
    return E, C


ICON_L = unit(np.array([-.50, .66, .60]))       # 图标主光，相机坐标：左上前
RIM_L = unit(np.array([.80, .30, -.25]))


def render(T, lib, cam, W, H, ss=3, mode='icon', sun=None, line=1.7, inner=1.1, bg=None, night=False, shadow=True, glow=1.0, clay=False, lines=True, amb=None):
    """返回 (H,W,4) 直通道 alpha 的 0..1 浮点图。"""
    w, h = W * ss, H * ss
    S, zs = cam.project(T.P, w, h)
    kinds = np.array([dict(glass=1).get(k, 0) for k in lib.kind])
    lamp = np.array([k in ('lamp', 'sign') for k in lib.kind])
    isg = kinds[T.M] == 1
    op, gl = np.flatnonzero(~isg), np.flatnonzero(isg)
    icon = mode == 'icon'
    L = ICON_L.astype(F32) if sun is None else (cam.R @ unit(np.asarray(sun, float))).astype(F32)
    Lw = cam.R.T @ L
    px = 2 / (cam.f * h)
    RGB = np.zeros((h * w, 3), F32)
    A = np.zeros(h * w, F32)
    EM = np.zeros((h * w, 3), F32)
    nm = np.array(lib.names)
    gnd = nm[T.M] == '_ground'
    cast = np.flatnonzero(~isg & ~gnd & (nm[T.M] != 'M_Qi_Glow'))       # 地面和灯条不当投影物
    look = shadow_map(T, cast, Lw) if shadow and len(cast) else None
    lookg = shadow_map(T, np.flatnonzero(~gnd), Lw) if shadow and gnd.any() else None       # 地上的影子把玻璃也算上
    depth = np.full((h, w), -1e30, F32)
    E = np.zeros((h, w), bool)
    Cov = np.zeros((h, w), bool)
    alb = np.zeros((h * w, 3), F32)
    lamb = np.zeros(h * w, bool)
    nd = np.array([.30, .34, .62], F32) if night else None

    def light(fr, idx=None):
        n, v = fr.nv, fr.view
        ndl = n @ L
        lit = sstep(-.03, .03, ndl - .02)
        if look is not None:
            lit = lit * sstep(.25, .75, look(fr.P, fr.n))
        if lookg is not None:
            g = nm[fr.M] == '_ground'
            if g.any():
                lit[g] = sstep(.25, .75, lookg(fr.P[g], fr.n[g]))
        return n, v, ndl, lit

    def paint(fr):
        col, sh = lib.color[fr.M], lib.shade[fr.M]
        base = fr.tex if not clay else np.full_like(fr.tex, .93)
        n, v, ndl, lit = light(fr)
        k = lit[:, None]
        c = base * (sh * (1 - k) + col * k)
        lm = lamp[fr.M]
        if icon and not clay:
            gloss, metal = fr.fx[:, 0:1], fr.fx[:, 1:2]
            up = n[:, 1:2]
            c = c * (1 + .05 * up * k + .07 * sstep(.55, .62, ndl)[:, None])
            c = c + (1 - k) * .055 * np.maximum(-up, 0) * np.array([1.2, .7, .9], F32) * base   # 反光
            r = 2 * (n * v).sum(1, keepdims=True) * n - v
            ry = r[:, 1] + .22 * r[:, 0]
            band = np.interp(ry, [-1, -.35, -.30, -.12, -.07, .30, .35, .62, .66, 1], [.86, .82, .70, .66, .94, 1.0, 1.10, 1.12, 1.24, 1.26]).astype(F32)[:, None]
            c = c * (1 - metal) + metal * c * (.42 + .58 * band)
            hv = unit(L + v)
            nh = (n * hv).sum(1)
            sp = sstep(.955, .968, nh) * lit
            sp2 = sstep(.990, .994, nh) * lit
            c = c + (1 - c) * (np.maximum(gloss, metal) * (.46 * sp + .40 * sp2)[:, None])
            fres = 1 - np.clip((n * v).sum(1), 0, 1)
            rim = sstep(.60, .70, fres) * sstep(.05, .35, n @ RIM_L.astype(F32))
            c = c + (1 - c) * (rim * .30)[:, None] * np.array([.86, .94, 1.0], F32)
        ao = fr.R[:, None]
        tint = np.array([.50, .40, .66], F32) if icon else np.zeros(3, F32)
        q = ao if not icon else 1 - (1 - ao) * (1 - tint) * 1.0
        c = np.where(lm[:, None], base * col, c * q)
        if night:
            c = np.where(lm[:, None], c, c * nd)
        return c, lit, lm

    if len(op):
        sub = T.sub(op)
        buf = raster(S[op], 1 / zs[op], w, h)
        fr = Frag(sub, cam, buf, zs[op], w, h, lib)
        cut = np.array([lib.kind[m] == 'cutout' for m in range(len(lib.kind))])
        if cut[fr.M].any():         # 镂空：透明处剥掉再画一层
            bad = fr.ij[cut[fr.M] & (fr.a < .5)]
            if len(bad):
                fl = np.full(h * w, 1e30, F32)
                fl[bad] = buf[1].ravel()[bad] * (1 - 2e-6)
                b2 = raster(S[op], 1 / zs[op], w, h, floor=fl.reshape(h, w))
                keep = np.zeros(h * w, bool)
                keep[bad] = True
                keep = keep.reshape(h, w)
                for x, y in zip(buf, b2):
                    np.copyto(x, y, where=keep)
                fr = Frag(sub, cam, buf, zs[op], w, h, lib)
                g = ~(cut[fr.M] & (fr.a < .5))
                buf[0].ravel()[fr.ij[~g]] = -1
                buf[1].ravel()[fr.ij[~g]] = -1e30
                fr = Frag(sub, cam, buf, zs[op], w, h, lib)
        c, lit, lm = paint(fr)
        RGB[fr.ij] = c
        A[fr.ij] = 1
        alb[fr.ij] = fr.tex * lib.color[fr.M]
        lamb[fr.ij] = lm
        scr = np.array([.22 if n == 'M_Qi_Screen' else 1. for n in lib.names], F32)
        EM[fr.ij] = np.where(lm[:, None], c * scr[fr.M][:, None], 0)
        depth = buf[1]
        e, C = edges((h, w), fr, cam, px)
        E |= prune(e, 7 * ss)
        Cov |= C
        if icon and not clay:       # 倒角处的亮边
            Nf = np.zeros((h * w, 3), F32)
            Nf[fr.ij] = fr.nv
            Nf = Nf.reshape(h, w, 3)
            Lf = np.full(h * w, -1)
            Lf[fr.ij] = fr.L
            Lf = Lf.reshape(h, w)
            d = max(1, int(round(ss * .9)))
            cv = np.zeros((h, w), F32)
            ok = np.zeros((h, w), bool)
            ok[d:-d, d:-d] = (Lf[d:-d, d:-d] >= 0) & (Lf[d:-d, 2 * d:] == Lf[d:-d, d:-d]) & (Lf[d:-d, :-2 * d] == Lf[d:-d, d:-d]) & (Lf[2 * d:, d:-d] == Lf[d:-d, d:-d]) & (Lf[:-2 * d, d:-d] == Lf[d:-d, d:-d])
            cv[d:-d, d:-d] = (Nf[d:-d, 2 * d:, 0] - Nf[d:-d, :-2 * d, 0]) + (Nf[:-2 * d, d:-d, 1] - Nf[2 * d:, d:-d, 1])
            cv *= ok
            hi = sstep(.22, .55, cv).ravel()[fr.ij] * (.25 + .75 * lit) * (~lm)
            RGB[fr.ij] += (1 - RGB[fr.ij]) * hi[:, None] * .34
    Eg = np.zeros((h, w), bool)
    if len(gl):
        layers = []
        sub = T.sub(gl)
        fl = np.full((h, w), 1e30, F32)
        for cull in ((1, -1) if icon else (1,)):
            fl[:] = 1e30
            for _ in range(3 if cull == 1 else 1):
                buf = raster(S[gl], 1 / zs[gl], w, h, floor=fl, cull=cull)
                hid = buf[1] <= depth
                buf[0][hid] = -1
                if not (buf[0] >= 0).any():
                    break
                fl = np.where(buf[0] >= 0, buf[1] * (1 - 3e-6), -1e30).astype(F32)
                if cull == -1:
                    sb = sub.sub(np.arange(len(gl)))
                    sb.N = -sb.N
                    layers.append((Frag(sb, cam, buf, zs[gl], w, h, lib), True, buf[1].copy()))
                else:
                    layers.append((Frag(sub, cam, buf, zs[gl], w, h, lib), False, buf[1].copy()))
        # 从远到近合成
        order = [x for x in layers if x[1]] + [x for x in layers if not x[1]][::-1]
        for fr, back, _ in order:
            col, sh = lib.color[fr.M], lib.shade[fr.M]
            n, v, ndl, lit = light(fr)
            a = lib.alpha[fr.M]
            fres = 1 - np.clip(np.abs((n * v).sum(1)), 0, 1)
            k = lit[:, None]
            c = sh * (1 - k) + col * k
            if night:
                nn = lib.night[fr.M][:, None]
                c = c * np.where(nn > 0, .85, nd)
            if icon:
                c = c * (1 + .12 * n[:, 1:2])
                a = a + (1 - a) * (.62 * sstep(.45, .95, fres))
                hv = unit(L + v)
                nh = (n * hv).sum(1)
                sp = sstep(.95, .962, nh) * .75 + sstep(.80, .815, nh) * .10
                r = 2 * (n * v).sum(1, keepdims=True) * n - v
                win = sstep(.30, .36, r[:, 1] - .3 * r[:, 0]) * sstep(.70, .64, r[:, 1] - .3 * r[:, 0]) * .20
                q = np.clip(sp + win, 0, 1) * (.35 if back else 1)
                c = c + (1 - c) * q[:, None]
                a = a + (1 - a) * q
                if back:
                    a = a * .55
            a = a[:, None]
            i = fr.ij
            na = a[:, 0] + A[i] * (1 - a[:, 0])
            RGB[i] = (c * a + RGB[i] * A[i][:, None] * (1 - a)) / np.maximum(na, 1e-6)[:, None]
            A[i] = na
            alb[i] = np.where(alb[i].sum(1, keepdims=True) > 0, alb[i], col)
            nn = lib.night[fr.M][:, None]
            EM[i] = EM[i] * (1 - a * .4) + (c * a * .22 * (nn > 0))
            if lines and not back:
                e, C = edges((h, w), fr, cam, px)
                Eg |= prune(e, 16 * ss)
                Cov |= C
    Eg &= ~E
    img = np.concatenate([RGB, A[:, None]], 1).reshape(h, w, 4)
    alb = alb.reshape(h, w, 3)
    if lines:
        lum = np.array([.17, .13, .27], F32)
        if inner > 0:
            for e, op_ in ((Eg, .55), (E, 1.)):
                if e.any():
                    m = grow(e, inner * ss / 2) & Cov
                    lc = alb * .34 + lum * .52
                    if op_ == 1:
                        lc = np.where(lamb.reshape(h, w)[..., None], alb * .62 + lum * .2, lc)
                    img[..., :3] = np.where(m[..., None], img[..., :3] * (1 - op_) + lc * op_, img[..., :3])
                    img[..., 3] = np.where(m, np.maximum(img[..., 3], op_), img[..., 3])
        if line > 0 and Cov.any():
            r = line * ss
            ys, xs = np.nonzero(Cov)
            m = int(r * 1.6) + 3
            y0, y1, x0, x1 = max(0, ys.min() - m), min(h, ys.max() + m), max(0, xs.min() - m), min(w, xs.max() + m)
            c = Cov[y0:y1, x0:x1]
            d, ix = ndimage.distance_transform_edt(~c, return_indices=True)
            # 右下的线粗一点，左上的细一点
            dy, dx = np.indices(c.shape) - ix
            dirv = (dx * .6 + dy * .8) / np.maximum(d, 1e-6)
            rr = r * (1 + (.32 * dirv if icon else 0))
            oa = np.clip(rr - d + .5, 0, 1) * (~c)
            lc = alb[y0:y1, x0:x1][tuple(ix)] * .20 + lum * .80
            q = img[y0:y1, x0:x1]
            # 描边垫在半透明部分下面
            a = q[..., 3:]
            o = np.where(c, 0, oa)[..., None]
            na = a + o * (1 - a)
            q[..., :3] = np.where(na > 0, (q[..., :3] * a + lc * o * (1 - a)) / np.maximum(na, 1e-6), 0)
            q[..., 3:] = na
    # 降采样（预乘）
    p = img.copy()
    p[..., :3] *= p[..., 3:]
    p = p.reshape(H, ss, W, ss, 4).mean((1, 3))
    em = EM.reshape(H, ss, W, ss, 3).mean((1, 3))
    if icon:       # 整体明暗：左上暖亮，右下偏紫
        ys, xs = np.mgrid[0:H, 0:W]
        g = (xs / W + ys / H) / 2
        p[..., :3] *= 1 + ((.5 - g)[..., None] * np.array([.10, .14, .04], F32)) * 1.0
    if glow > 0 and em.max() > .01:
        k = H / 512 * glow
        b = sum(ndimage.gaussian_filter(em, (sg * k, sg * k, 0)) * wt for sg, wt in ((4, .55), (13, .50), (34, .46)))
        b = b * (1.25 if night else 1)
        al = np.clip(b.max(-1, keepdims=True), 0, 1)
        a = p[..., 3:]
        rgb = p[..., :3] + b * (1 - a) + b * a * .30 * (1 - np.clip(p[..., :3], 0, 1))
        p = np.concatenate([rgb, a + al * (1 - a)], -1)
    if bg is not None:
        B = np.broadcast_to(bg, (H, W, 3))
        return np.clip(p[..., :3] + B * (1 - p[..., 3:]), 0, 1)
    a = p[..., 3:]
    out = np.concatenate([p[..., :3] / np.maximum(a, 1e-4), a], -1)
    return np.clip(out, 0, 1)


def to_img(a):
    a = np.asarray(a)
    if a.shape[2] == 4:         # 全透明处清零，压得更小
        a = np.where(a[..., 3:] < 1 / 255, 0, a)
    return Image.fromarray(np.uint8(np.round(a * 255)), 'RGBA' if a.shape[2] == 4 else 'RGB')
