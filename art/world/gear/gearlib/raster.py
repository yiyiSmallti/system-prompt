"""纯 numpy 光栅器：按规格的两段平涂公式给回导的 FBX 上色，再从深度、法线、壳编号里描线。

亮 = color×贴图，暗 = shade×贴图，N·L 硬边分界，乘顶点色 R，全程在 sRGB 数值里算（游戏是 Gamma 空间）。
背面剔除照游戏来：反面、破口会直接露馅，检查脚本也靠它找问题。
"""
import math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

F = np.float32


def hexf(c):
    c = c.lstrip('#')
    return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ 光栅化

def raster(sx, sy, iz, tri, W, H, cull=1, zb=None, behind=None, chunk=2_400_000):
    """返回 face(-1 空), b0, b1, zbuf（1/z，越大越近）。behind: 只收比这张深度图更远的（深度剥离）。"""
    fb = np.full(W * H, -1, np.int32)
    zbuf = np.zeros(W * H, F) if zb is None else zb.copy()
    B0 = np.zeros(W * H, F)
    B1 = np.zeros(W * H, F)
    X, Y, Q = sx[tri], sy[tri], iz[tri]
    ar = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])
    ok = (np.abs(ar) > 1e-10) & (Q.min(1) > 0)
    if cull == 1:
        ok &= ar < 0
    elif cull == -1:
        ok &= ar > 0
    x0 = np.maximum(np.ceil(X.min(1) - 0.5), 0).astype(np.int64)
    x1 = np.minimum(np.floor(X.max(1) - 0.5), W - 1).astype(np.int64)
    y0 = np.maximum(np.ceil(Y.min(1) - 0.5), 0).astype(np.int64)
    y1 = np.minimum(np.floor(Y.max(1) - 0.5), H - 1).astype(np.int64)
    ok &= (x1 >= x0) & (y1 >= y0)
    ids = np.flatnonzero(ok)
    if len(ids) == 0:
        return fb.reshape(H, W), B0.reshape(H, W), B1.reshape(H, W), zbuf.reshape(H, W)
    # 特大的面按行切开
    w_ = x1[ids] - x0[ids] + 1
    h_ = y1[ids] - y0[ids] + 1
    big = w_ * h_ > chunk
    ent = [np.stack([ids[~big], x0[ids[~big]], x1[ids[~big]], y0[ids[~big]], y1[ids[~big]]], 1)]
    for t in ids[big]:
        step = max(1, int(chunk // (x1[t] - x0[t] + 1)))
        for a in range(int(y0[t]), int(y1[t]) + 1, step):
            ent.append(np.array([[t, x0[t], x1[t], a, min(a + step - 1, y1[t])]]))
    ent = np.concatenate(ent)
    cnt = (ent[:, 2] - ent[:, 1] + 1) * (ent[:, 4] - ent[:, 3] + 1)
    cum = np.cumsum(cnt)
    start = 0
    bh = None if behind is None else behind.reshape(-1)
    while start < len(ent):
        base = cum[start - 1] if start else 0
        end = int(np.searchsorted(cum, base + chunk, 'right'))
        end = max(end, start + 1)
        e, c = ent[start:end], cnt[start:end]
        n = int(c.sum())
        k = np.repeat(np.arange(len(e)), c)
        off = np.arange(n) - np.repeat(np.concatenate([[0], np.cumsum(c)[:-1]]), c)
        ww = (e[:, 2] - e[:, 1] + 1)[k]
        px = e[k, 1] + off % ww
        py = e[k, 3] + off // ww
        t = e[k, 0]
        fx, fy = px + 0.5, py + 0.5
        xa, ya, xb, yb, xc, yc = X[t, 0], Y[t, 0], X[t, 1], Y[t, 1], X[t, 2], Y[t, 2]
        A = ar[t]
        l0 = ((xb - fx) * (yc - fy) - (xc - fx) * (yb - fy)) / A
        l1 = ((xc - fx) * (ya - fy) - (xa - fx) * (yc - fy)) / A
        l2 = 1 - l0 - l1
        m = (l0 >= -1e-7) & (l1 >= -1e-7) & (l2 >= -1e-7)
        t, l0, l1, l2 = t[m], l0[m], l1[m], l2[m]
        pix = (py[m] * W + px[m])
        z = l0 * Q[t, 0] + l1 * Q[t, 1] + l2 * Q[t, 2]
        m = z > zbuf[pix]
        if bh is not None:
            m &= z < bh[pix] * (1 - 1e-6)
        t, l0, l1, z, pix = t[m], l0[m], l1[m], z[m], pix[m]
        o = np.argsort(z, kind='stable')
        t, l0, l1, z, pix = t[o], l0[o], l1[o], z[o], pix[o]
        zbuf[pix] = z
        fb[pix] = t
        B0[pix] = l0 * Q[t, 0] / z
        B1[pix] = l1 * Q[t, 1] / z
        start = end
    return fb.reshape(H, W), B0.reshape(H, W), B1.reshape(H, W), zbuf.reshape(H, W)


# ------------------------------------------------------------------ 相机

class Cam:
    def __init__(s, eye, target, fov=20.0, up=(0, 0, 1), roll=0.0):
        s.eye = np.asarray(eye, float)
        f = np.asarray(target, float) - s.eye
        s.f = f / np.linalg.norm(f)
        up = np.asarray(up, float)
        if abs(np.dot(up, s.f)) > 0.999:
            up = np.array([0, 1.0, 0])
        r = np.cross(s.f, up)
        r /= np.linalg.norm(r)
        u = np.cross(r, s.f)
        a = math.radians(roll)
        s.r = r * math.cos(a) + u * math.sin(a)
        s.u = -r * math.sin(a) + u * math.cos(a)
        s.k = 1 / math.tan(math.radians(fov) / 2)
        s.cx = s.cy = None

    def setup(s, W, H):
        """fov 是竖直视角。"""
        s.F = s.k * H / 2
        s.cx, s.cy = W / 2, H / 2
        return s

    def norm_xy(s, P):
        d = P - s.eye
        z = d @ s.f
        return d @ s.r / z, d @ s.u / z, z

    def fit(s, P, W, H, fill=0.82, wfill=None):
        x, y, z = s.norm_xy(P)
        bw, bh = x.max() - x.min(), y.max() - y.min()
        s.F = min((wfill or fill) * W / bw, fill * H / bh)
        s.cx = W / 2 - s.F * (x.max() + x.min()) / 2
        s.cy = H / 2 + s.F * (y.max() + y.min()) / 2
        return s

    def project(s, P):
        x, y, z = s.norm_xy(P)
        z = np.where(z > 1e-6, z, 1e-6)
        return s.cx + s.F * x, s.cy - s.F * y, np.where(z > 1e-5, 1 / z, 0)

    def view_dir(s, v):
        """视图坐标 (右, 上, 朝人) → 世界方向。"""
        d = s.r * v[0] + s.u * v[1] - s.f * v[2]
        return d / np.linalg.norm(d)


# ------------------------------------------------------------------ 场景

class Scene:
    """把若干件（回导数组）拼成一堆三角面。look: {材质名: dict}，见 looks()。"""

    def __init__(s, looks):
        s.V, s.T, s.N, s.UV, s.C, s.M, s.O, s.P = [], [], [], [], [], [], [], []
        s.nv = 0
        s.np = 0
        s.no = 0
        s.looks = looks
        s.ghost = []                                      # 不投影子的件（投影出来的光）
        s.names = list(looks)
        s.idx = {n: i for i, n in enumerate(s.names)}

    def add(s, arr, M=None, t=(0, 0, 0), cast=True):
        """arr: {对象: dict(V,T,N,UV,COL,MAT,PID)}；M: 3×3 旋转（可带等比缩放）；cast: 要不要投影子。"""
        if not cast:
            s.ghost.append(s.no)
        M = np.eye(3) if M is None else np.asarray(M, float)
        R = M / np.cbrt(np.linalg.det(M))
        for a in arr.values():
            s.V.append(a['V'] @ M.T + np.asarray(t, float))
            s.T.append(a['T'] + s.nv)
            s.N.append(a['N'] @ R.T)
            s.UV.append(a['UV'])
            s.C.append(a['COL'])
            s.M.append(np.array([s.idx[m] for m in a['MAT']]))
            s.O.append(np.full(len(a['T']), s.no))
            s.P.append(a['PID'] + s.np)
            s.nv += len(a['V'])
        s.np += 1 + max(int(a['PID'].max()) for a in arr.values())
        s.no += 1
        return s

    def done(s):
        if isinstance(s.V, list):
            for k in ('V', 'T', 'N', 'UV', 'C', 'M', 'O', 'P'):
                setattr(s, k, np.concatenate(getattr(s, k)))
        return s


class Tex:
    def __init__(s, path):
        a = np.asarray(Image.open(path).convert('RGB'), F) / 255
        s.mips = [a]
        while min(a.shape[:2]) > 8 and len(s.mips) < 7:
            a = (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4
            s.mips.append(a)
        s.H, s.W = s.mips[0].shape[:2]

    def sample(s, uv, lod):
        out = np.empty((len(uv), 3), F)
        lod = np.clip(np.round(lod), 0, len(s.mips) - 1).astype(int)
        for l in np.unique(lod):
            m = lod == l
            t = s.mips[l]
            h, w = t.shape[:2]
            x = uv[m, 0] * w - 0.5
            y = (1 - uv[m, 1]) * h - 0.5
            x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
            fx, fy = (x - x0)[:, None].astype(F), (y - y0)[:, None].astype(F)
            xa, xb = np.clip(x0, 0, w - 1), np.clip(x0 + 1, 0, w - 1)
            ya, yb = np.clip(y0, 0, h - 1), np.clip(y0 + 1, 0, h - 1)
            out[m] = (t[ya, xa] * (1 - fx) + t[ya, xb] * fx) * (1 - fy) + (t[yb, xa] * (1 - fx) + t[yb, xb] * fx) * fy
        return out


def looks(materials, texdir, extra=None):
    """materials.json + 预览专用的高光参数。"""
    tex = {}
    out = {}
    for n, m in materials.items():
        t = m.get('tex')
        if t and t not in tex:
            tex[t] = Tex(f'{texdir}/{t}')
        out[n] = dict(kind=m['kind'], color=hexf(m['color']), shade=hexf(m['shade']), tex=tex.get(t), alpha=m.get('alpha', 1.0), night=m.get('night', 0), gloss=0.0, rim=0.35, line=1.0)
        if extra and n in extra:
            out[n].update(extra[n])
    return out


# ------------------------------------------------------------------ 阴影

class Shadow:
    def __init__(s, sc, L, size=1536, ground=None, pad=1.02, pts=None):
        L = L / np.linalg.norm(L)
        a = np.array([0, 0, 1.0]) if abs(L[2]) < 0.95 else np.array([0, 1.0, 0])
        r = np.cross(a, L)
        r /= np.linalg.norm(r)
        u = np.cross(L, r)
        s.B = np.stack([r, u, L])
        P = sc.V @ s.B.T
        lo, hi = P.min(0), P.max(0)
        c = (lo + hi) / 2
        half = max(hi[0] - lo[0], hi[1] - lo[1]) / 2 * pad
        s.size, s.half, s.c = size, half, c
        s.z0 = lo[2] - (hi[2] - lo[2]) * 0.05 - 1e-6
        s.px = 2 * half / size
        x = (P[:, 0] - c[0] + half) / s.px
        y = (P[:, 1] - c[1] + half) / s.px
        solid = np.array([sc.looks[n]['kind'] not in ('glass', 'lamp') or sc.looks[n].get('cast', False) for n in sc.names])
        T = sc.T[solid[sc.M] & ~np.isin(sc.O, sc.ghost)]
        _, _, _, s.z = raster(x, y, P[:, 2] - s.z0, T, size, size, cull=0)
        s.L = L

    def lit(s, P, bias, r=1.5):
        """0..1：照到的比例（小范围取平均）。"""
        q = P @ s.B.T
        x = (q[:, 0] - s.c[0] + s.half) / s.px
        y = (q[:, 1] - s.c[1] + s.half) / s.px
        z = q[:, 2] - s.z0 + bias
        out = np.zeros(len(P), F)
        offs = [(0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (r * .7, r * .7), (-r * .7, r * .7), (r * .7, -r * .7), (-r * .7, -r * .7)]
        for dx, dy in offs:
            xi = np.clip((x + dx).astype(int), 0, s.size - 1)
            yi = np.clip((y + dy).astype(int), 0, s.size - 1)
            zz = s.z[yi, xi]
            out += (z >= zz) | (zz <= 0)                  # 贴图上空着的地方没有遮挡，地面再远也是亮的
        return out / len(offs)


# ------------------------------------------------------------------ 着色

INK = np.array([0.13, 0.10, 0.22], F)


def darkline(c):
    """描线用本色压暗，和游戏 Toon.shader 的 _OutlineTint 同一思路。"""
    return 0.45 * INK + 0.55 * (c * c * 0.42 + c * 0.05)


def render(sc, cam, W, H, ss=3, light=(-0.55, 0.72, 0.62), light_world=None, bg=None, ground=None, line=2.0, inner=1.1,
           mode='day', gloss=True, shadow=True, glow=1.0, edge=0.02, term=0.06, unit=None, crease=52, ink=1.0, ambient=None, white=None, sm=1536, rimk=1.0, wire=False, lamps=()):
    """返回 RGBA float (H,W,4)，直通 alpha。line/inner: 最终像素里的外描边、内线宽。
    ground: dict(z, color, shade)；mode='night' 时亮部压成夜色、自发光材质按 night 提亮。white: 白模颜色。"""
    sc.done()
    w, h = W * ss, H * ss
    V, T = sc.V, sc.T
    sx, sy, iz = cam.project(V)
    sx, sy = sx * ss, sy * ss
    L = np.asarray(light_world, float) / np.linalg.norm(light_world) if light_world is not None else cam.view_dir(light)
    size = unit or float((V.max(0) - V.min(0)).max())
    kinds = np.array([sc.looks[n]['kind'] == 'glass' for n in sc.names])
    tr = kinds[sc.M]
    To = np.flatnonzero(~tr)
    Tg = np.flatnonzero(tr)
    fb, b0, b1, zb = raster(sx, sy, iz, T[To], w, h)
    sh = Shadow(sc, L, sm) if shadow else None

    # 每面的 LOD
    uvp = sc.UV
    Tarea = np.abs((sx[T[:, 1]] - sx[T[:, 0]]) * (sy[T[:, 2]] - sy[T[:, 0]]) - (sx[T[:, 2]] - sx[T[:, 0]]) * (sy[T[:, 1]] - sy[T[:, 0]]))
    Uarea = np.abs((uvp[:, 1, 0] - uvp[:, 0, 0]) * (uvp[:, 2, 1] - uvp[:, 0, 1]) - (uvp[:, 2, 0] - uvp[:, 0, 0]) * (uvp[:, 1, 1] - uvp[:, 0, 1]))

    def shade(pix, f, a0, a1, z):
        """pix: 平铺像素号；f: 全局面号。返回 rgb, alpha, emis, n, linew"""
        a2 = 1 - a0 - a1
        bc = np.stack([a0, a1, a2], 1)[:, :, None]
        uv = (sc.UV[f] * bc).sum(1)
        n = norm((sc.N[f] * bc).sum(1))
        P = (V[T[f]] * bc).sum(1)
        ao = (sc.C[f][:, :, :1] * bc).sum(1).astype(F)
        view = norm(cam.eye - P)
        ndl = n @ L
        k = sstep(edge - term, edge + term, ndl).astype(F)
        if sh is not None:
            b = size * 0.0022
            s_ = sh.lit(P + n * size * 0.0035, b, 1.6)
            k = k * sstep(0.3, 0.7, s_)
        rgb = np.empty((len(pix), 3), F)
        alpha = np.ones(len(pix), F)
        emis = np.zeros((len(pix), 3), F)
        lw = np.ones(len(pix), F)
        m = sc.M[f]
        ndv = np.sum(n * view, 1)
        hv = norm(L + view)
        ndh = np.sum(n * hv, 1)
        rdir = cam.view_dir((0.75, 0.25, -0.35))
        rl = np.clip(n @ rdir, 0, 1)
        for i in np.unique(m):
            q = m == i
            lk = sc.looks[sc.names[i]]
            if white is not None:
                t = np.ones((int(q.sum()), 3), F) * hexf(white)
                col, shc = np.ones(3, F), hexf('#A9A6C4')
            else:
                col, shc = lk['color'], lk['shade']
                if lk['tex'] is not None:
                    ff = f[q]
                    lod = 0.5 * np.log2(np.maximum(Uarea[ff] * lk['tex'].W * lk['tex'].H / np.maximum(Tarea[ff], 1e-6), 1e-6))
                    t = lk['tex'].sample(uv[q], lod)
                else:
                    t = np.ones((int(q.sum()), 3), F)
            kk = k[q][:, None]
            lampish = lk['kind'] == 'lamp' and white is None
            if lampish:
                c = t * col
                if mode == 'night':
                    c = np.clip(c * (0.9 + 0.25 * min(lk['night'], 2)), 0, 1)
                c = np.clip(c + 0.10, 0, 1) if gloss else c
                emis[q] = t * col * lk['night']
            else:
                c = t * (col * kk + shc * (1 - kk)) * ao[q]
                if mode == 'night' and white is None:
                    c = c * np.array([0.40, 0.45, 0.72], F)
                    for lp, lc, lr in lamps:
                        dv = np.asarray(lp) - P[q]
                        dd = np.linalg.norm(dv, axis=1)
                        w_ = np.clip(1 - dd / lr, 0, 1) ** 1.5 * np.clip(0.35 + 0.65 * np.sum(n[q] * dv, 1) / np.maximum(dd, 1e-6), 0, 1)
                        c = c + (t * ao[q]) * (hexf(lc) * w_[:, None]).astype(F) * 0.95
                if gloss and white is None:
                    g = lk['gloss']
                    if g > 0:
                        p = lk.get('sharp', 0.965)
                        s1 = sstep(p, p + 0.012, ndh[q]) * (0.35 + 0.65 * k[q])
                        c = c + (1 - c) * (s1 * g)[:, None].astype(F)
                    r_ = lk['rim'] * rimk * (0.45 if mode == 'night' else 1)
                    if r_ > 0:
                        fr = sstep(0.60, 0.74, 1 - ndv[q]) * sstep(0.12, 0.4, rl[q])
                        c = c + (np.array([0.92, 0.95, 1.0], F) - c) * (fr * r_ * 0.55)[:, None].astype(F)
            if lk['kind'] == 'glass' and white is None:
                fres = np.clip(1 - np.abs(ndv[q]), 0, 1) ** 2
                a = lk['alpha'] + (1 - lk['alpha']) * 0.55 * fres
                if lk['gloss'] > 0:
                    a = np.maximum(a, sstep(0.965, 0.977, ndh[q]) * lk['gloss'])
                alpha[q] = a
                if lk['night']:
                    emis[q] = t * col * lk['night'] * lk['alpha'] * 0.6
            lw[q] = lk['line']
            rgb[q] = c
        return np.clip(rgb, 0, 1), alpha, emis, n, lw

    img = np.zeros((h * w, 3), F)
    cov = np.zeros(h * w, F)
    em = np.zeros((h * w, 3), F)
    nm = np.zeros((h * w, 3), F)
    lw = np.zeros(h * w, F)
    pid = np.full(h * w, -1, np.int32)
    zf = zb.reshape(-1)
    if len(To):
        ff = fb.reshape(-1)
        pix = np.flatnonzero(ff >= 0)
        for a in range(0, len(pix), 1_500_000):
            p = pix[a:a + 1_500_000]
            f = To[ff[p]]
            c, _, e, n, l_ = shade(p, f, b0.reshape(-1)[p], b1.reshape(-1)[p], zf[p])
            img[p], em[p], nm[p], lw[p] = c, e, n, l_
            cov[p] = 1
            pid[p] = sc.P[f]
        if wire:
            p = pix
            b_ = np.stack([b0.reshape(-1)[p], b1.reshape(-1)[p]], 1)
            b_ = np.concatenate([b_, 1 - b_.sum(1, keepdims=True)], 1)
            f = To[ff[p]]
            # 重心坐标换成像素距离
            e = np.stack([np.hypot(sx[T[f, (i + 1) % 3]] - sx[T[f, (i + 2) % 3]], sy[T[f, (i + 1) % 3]] - sy[T[f, (i + 2) % 3]]) for i in range(3)], 1)
            hgt = Tarea[f][:, None] / np.maximum(e, 1e-6)
            d = (b_ * hgt).min(1)
            k = np.clip(1.15 - d / (0.62 * ss), 0, 1)[:, None] * 0.55
            img[p] = img[p] * (1 - k) + np.array([0.25, 0.28, 0.55], F) * k

    # ---- 描线 ----
    def lines(Z, N3, PID, mask, LW, base):
        """内线：1/z 的二阶差（平面上恒为 0，不会误描）、法线折角、壳交界。"""
        k = max(1, int(round(inner * ss / 2)))
        Z = Z.reshape(h, w)
        N3 = N3.reshape(h, w, 3)
        PID = PID.reshape(h, w)
        LW2 = LW.reshape(h, w)
        acc = np.zeros((h, w), F)
        thr = size * 0.0065
        c = math.cos(math.radians(crease))
        for dx, dy in ((k, 0), (0, k), (k, k), (k, -k)):
            a = (slice(max(0, dy), h + min(0, dy)), slice(dx, w))
            b = (slice(max(0, -dy), h + min(0, -dy)), slice(0, w - dx))
            # a = 点 + d；b = 点；差写回两侧
            za, zb_ = Z[a], Z[b]
            both = (za > 0) & (zb_ > 0)
            # 二阶差：用更外一点的点外推
            zz = np.zeros_like(acc)
            A2 = np.roll(Z, (-dy, -dx), (0, 1))
            B2 = np.roll(Z, (dy, dx), (0, 1))
            lap = np.abs(A2 + B2 - 2 * Z)
            good = (Z > 0) & (A2 > 0) & (B2 > 0)
            zz[good] = lap[good] / (Z[good] ** 2)
            acc = np.maximum(acc, np.where(zz > thr, 1.0, np.where(zz > thr * 0.35, (zz / thr - 0.35) / 0.65 * 0.75, 0)))
            del zz, lap, both
            nA, nB = np.roll(N3, (-dy, -dx), (0, 1)), np.roll(N3, (dy, dx), (0, 1))
            dn = np.sum(nA * nB, 2)
            acc = np.maximum(acc, np.where(good & (dn < c), 0.55, 0))
            pA = np.roll(PID, (-dy, -dx), (0, 1))
            acc = np.maximum(acc, np.where(good & (pA != PID) & (pA >= 0) & (np.roll(LW2, (-dy, -dx), (0, 1)) > 0.04), 0.42, 0))
            # 物体内侧贴着空处的边
            edge_ = (Z > 0) & ((A2 <= 0) | (B2 <= 0))
            acc = np.maximum(acc, np.where(edge_, 1.0, 0))
        return (acc.reshape(-1) * LW * ink)

    # 细件（绳、金线、小铆钉）按投影粗细减淡描线，不然缩到图标上只剩一条黑
    lo_ = np.ones(h * w, F)
    if (pid >= 0).any():
        g2 = pid.reshape(h, w)
        q = g2 >= 0
        n_ = int(pid.max()) + 1
        e_ = q & ((g2 != np.roll(g2, 1, 0)) | (g2 != np.roll(g2, -1, 0)) | (g2 != np.roll(g2, 1, 1)) | (g2 != np.roll(g2, -1, 1)))
        tk = 2 * np.bincount(g2[q], minlength=n_) / np.maximum(np.bincount(g2[e_], minlength=n_), 1) / ss
        s_ = sstep(1.5, 9.0, tk).astype(F)
        m_ = pid >= 0
        lw[m_] *= (0.18 + 0.82 * s_)[pid[m_]]
        lo_[m_] = (0.55 + 0.45 * s_)[pid[m_]] / (0.18 + 0.82 * s_)[pid[m_]]

    if inner > 0 and len(To):
        ln = lines(zf, nm, pid, None, lw, img)
        k = np.clip(ln, 0, 1)[:, None]
        img = img * (1 - k) + darkline(img) * k

    # ---- 玻璃：从远到近剥离再叠 ----
    if len(Tg):
        layers = []
        front = np.full((h, w), np.inf, F)
        for _ in range(5):
            f2, g0, g1, z2 = raster(sx, sy, iz, T[Tg], w, h, cull=1, zb=zb.reshape(-1), behind=front)
            if (f2 >= 0).sum() == 0:
                break
            layers.append((f2, g0, g1, z2))
            front = np.where(f2 >= 0, z2, 0).astype(F)
        for f2, g0, g1, z2 in reversed(layers):
            ff = f2.reshape(-1)
            p = np.flatnonzero(ff >= 0)
            f = Tg[ff[p]]
            c, a, e, n, l_ = shade(p, f, g0.reshape(-1)[p], g1.reshape(-1)[p], z2.reshape(-1)[p])
            if inner > 0:
                Nf = np.zeros((h * w, 3), F)
                Nf[p] = n
                Pf = np.full(h * w, -1, np.int32)
                Pf[p] = sc.P[f]
                Lf = np.zeros(h * w, F)
                Lf[p] = l_
                Zf = np.where(ff >= 0, z2.reshape(-1), 0)
                ln = np.clip(lines(Zf, Nf, Pf, None, Lf, c), 0, 1)[p][:, None]
                c = c * (1 - ln) + darkline(c) * ln
                a = a + (1 - a) * ln[:, 0] * 0.85
            A = a[:, None]
            ca = cov[p][:, None]
            oa = A + ca * (1 - A)
            img[p] = (c * A + img[p] * ca * (1 - A)) / np.maximum(oa, 1e-6)
            cov[p] = oa[:, 0]
            em[p] += e
            lw[p] = np.maximum(lw[p], l_)

    img = img.reshape(h, w, 3)
    cov = cov.reshape(h, w)
    em = em.reshape(h, w, 3)
    # ---- 外描边 ----
    if line > 0:
        solid = cov * (lw.reshape(h, w) > 0.05) > 0.25
        if solid.any():
            d, (iy, ix) = ndi.distance_transform_edt(~solid, return_indices=True)
            wo = line * ss * (lw * lo_).reshape(h, w)[iy, ix]
            a = np.clip(wo + 0.5 - d, 0, 1) * (d > 0)
            c = darkline(img[iy, ix])
            A = a[..., None].astype(F)
            ca = cov[..., None]
            oa = A * (1 - ca) + ca
            img = np.where(oa > 1e-4, (img * ca + c * A * (1 - ca)) / np.maximum(oa, 1e-6), c)
            cov = oa[..., 0]

    # ---- 底 ----
    if bg is not None or ground is not None:
        B = np.asarray(bg, F) if bg is not None else np.ones((H, W, 3), F)
        if B.shape[:2] != (h, w):
            B = np.asarray(Image.fromarray((np.clip(B, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), F) / 255
        B = B.copy()
        if ground is not None:
            ys, xs = np.mgrid[0:h, 0:w]
            dx = ((xs + 0.5) / ss - cam.cx) / cam.F
            dy = -((ys + 0.5) / ss - cam.cy) / cam.F
            D = cam.f[None, None] + dx[..., None] * cam.r + dy[..., None] * cam.u
            t = (ground['z'] - cam.eye[2]) / np.where(np.abs(D[..., 2]) < 1e-9, -1e-9, D[..., 2])
            hit = (t > 0) & (D[..., 2] < 0)
            G = cam.eye + D[hit] * t[hit][:, None]
            fade = np.exp(-np.linalg.norm(G - np.asarray(ground.get('c', (0, 0, 0)))[None], axis=1) / ground.get('fade', 3.0)).astype(F)
            gc = hexf(ground['color'])
            col = B[hit] + (gc - B[hit]) * np.clip(fade * 1.6, 0, 1)[:, None]
            if sh is not None:
                s_ = np.concatenate([sh.lit(G[i:i + 2_000_000], size * 0.0005, 2.2) for i in range(0, len(G), 2_000_000)])
                inside = np.all(np.abs((G @ sh.B.T)[:, :2] - sh.c[:2]) <= sh.half, 1)
                s_ = np.where(inside, s_, 1)
                k = (1 - sstep(0.2, 0.8, s_))[:, None] * ground.get('dark', 0.55)
                col = col * (1 - k) + col * hexf(ground['shade']) * k
            if mode == 'night':
                for lp, lc, lr in lamps:
                    dd = np.linalg.norm(np.asarray(lp) - G, axis=1)
                    w_ = np.clip(1 - dd / lr, 0, 1) ** 2
                    col = col + hexf(lc) * (w_ * 0.55)[:, None].astype(F)
            B[hit] = col
        img = img * cov[..., None] + B * (1 - cov[..., None])
        cov = np.ones_like(cov)

    # ---- 缩到成品尺寸（预乘） ----
    def down(a):
        return a.reshape(H, ss, W, ss, -1).mean((1, 3))
    pre = down(img * cov[..., None])
    A = down(cov[..., None])[..., 0]
    E = down(em * 1.0)
    if glow > 0 and E.max() > 0:
        g = np.zeros_like(E)
        for s_, k in ((W / 170, 0.55), (W / 60, 0.45), (W / 26, 0.30)):
            g += np.stack([ndi.gaussian_filter(E[..., i], s_) for i in range(3)], 2) * k
        g = np.clip(g * glow * (1.25 if mode == 'night' else 0.75), 0, 1)
        ga = g.max(2)
        # 屏幕叠加；透明底时光晕自己带 alpha
        pre = pre + g * (1 - pre)
        A = np.clip(A + (1 - A) * ga, 0, 1)
    rgb = np.clip(pre / np.maximum(A, 1e-4)[..., None], 0, 1)
    return np.concatenate([rgb, A[..., None]], 2)


def to_image(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA' if a.shape[2] == 4 else 'RGB')
