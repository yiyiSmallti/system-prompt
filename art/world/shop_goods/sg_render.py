"""纯 numpy 的三渲二渲染器：软光栅 + 阴影图 + 描边，结果逐字节可复现，不需要显卡。

mode='icon'：图标用，两段平涂之外加手绘式高光、边缘光、透光和玻璃反光。
mode='flat'：预览用，照规格的游戏材质——亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R。
"""
import math
import numpy as np
from scipy import ndimage
from sg_mesh import uv01

KEY = np.array([-0.48, 0.62, 0.62])
KEY = KEY / np.linalg.norm(KEY)
BACK = np.array([0.72, 0.42, -0.35])
BACK = BACK / np.linalg.norm(BACK)
INK = np.array([0.20, 0.12, 0.20])


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    n = np.sqrt((v * v).sum(-1, keepdims=True))
    return v / np.where(n < 1e-12, 1, n)


def camera(yaw, pitch, roll=0.0):
    """行向量：右、上、朝向观众。yaw>0 时相机走到物体的 +X 一侧。"""
    y, p = math.radians(yaw), math.radians(pitch)
    b = np.array([math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)])
    r = np.array([math.cos(y), math.sin(y), 0.0])
    u = np.cross(b, r)
    if roll:
        a = math.radians(roll)
        r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)
    return np.stack([r, u, b])


class Geo:
    """把许多 Part 收成一个三角形大表。"""

    def __init__(s, mats):
        s.mats = mats
        s.V, s.N, s.UV, s.AO, s.tex, s.mat, s.part = [], [], [], [], [], [], []
        s.names, s.matn, s.fx, s.groups = {}, {}, [], {}

    def tex_id(s, n):
        return s.names.setdefault(n, len(s.names))

    def add(s, parts, aos, m=None, t=(0, 0, 0), scope=''):
        m = np.eye(3) if m is None else np.asarray(m, float)
        for i, (p, ao) in enumerate(zip(parts, aos)):
            if not p.tris:
                continue
            s.V.append(p.v[p.f] @ m.T + np.asarray(t, float))
            nm = np.linalg.inv(m).T
            s.N.append(unit(p.normals() @ nm.T))
            s.UV.append(uv01(p.uv))
            s.AO.append(ao)
            tx = p.tex
            if isinstance(tx, str):
                s.tex.append(np.full(p.tris, s.tex_id(tx)))
            else:
                s.tex.append(np.array([s.tex_id(str(q)) for q in tx]))
            s.mat.append(np.full(p.tris, s.matn.setdefault(p.mat, len(s.matn))))
            key = (scope, p.fx['grp']) if 'grp' in p.fx else (scope, i, len(s.fx))
            g = s.groups.setdefault(key, len(s.groups))
            s.part.append(np.full(p.tris, len(s.fx)))
            s.fx.append(dict(p.fx, group=g, matname=p.mat))
        return s

    def done(s):
        s.V, s.N, s.UV, s.AO = np.concatenate(s.V), np.concatenate(s.N), np.concatenate(s.UV), np.concatenate(s.AO)
        s.tex, s.mat, s.part = np.concatenate(s.tex), np.concatenate(s.mat), np.concatenate(s.part)
        k = [s.mats[f['matname']]['kind'] for f in s.fx]
        s.clear = np.array([q == 'glass' for q in k])
        return s

    def prop(s, name, default):
        return np.array([f.get(name, s.mats[f['matname']].get(name, default)) for f in s.fx], np.float32)


class View:
    def __init__(s, W, H, R, center, dist, scale, off=(0, 0)):
        s.W, s.H, s.R, s.c, s.D, s.S, s.off = W, H, R, np.asarray(center, float), dist, scale, off

    def project(s, V):
        q = (V - s.c) @ s.R.T
        k = s.D / (s.D - q[..., 2])
        x = s.W / 2 + s.S * q[..., 0] * k + s.off[0]
        y = s.H / 2 - s.S * q[..., 1] * k + s.off[1]
        return x, y, 1.0 / (s.D - q[..., 2])

    def zc(s, q):
        return s.D - 1.0 / q


def fit_view(V, soft, size, R, fov=20.0, fill=0.80, most=0.93, ss=4):
    """按主体（不含热气光粒）占画面 fill 定缩放，再把全部内容摆正、不出界。"""
    lo, hi = V.min(0), V.max(0)
    c = (lo + hi) / 2
    rad = np.linalg.norm(hi - lo) / 2
    D = rad / math.tan(math.radians(fov / 2)) * 1.15
    v = View(1, 1, R, c, D, 1.0)
    x, y, _ = v.project(V)
    hard = ~soft
    bx = lambda a, m: (a[m].min(), a[m].max())
    hx, hy = bx(x, hard), bx(y, hard)
    ax, ay = bx(x, hard | soft), bx(y, hard | soft)
    s = fill * size / max(hx[1] - hx[0], hy[1] - hy[0])
    s = min(s, most * size / max(ax[1] - ax[0], ay[1] - ay[0]))
    ox = -((ax[0] + ax[1]) / 2 - 0.5) * s
    oy = -((ay[0] + ay[1]) / 2 - 0.5) * s
    return View(size * ss, size * ss, R, c, D, s * ss, (ox * ss, oy * ss))


def raster(x, y, q, W, H, back='cull', near=None, far=None):
    """x,y,q: (M,3)，q 越大越近。返回三角形号图、深度图、插值系数。near：只收比它远的；far：只收比它近的。"""
    x, y, q = (np.asarray(a, np.float64) for a in (x, y, q))
    den = (y[:, 1] - y[:, 2]) * (x[:, 0] - x[:, 2]) + (x[:, 2] - x[:, 1]) * (y[:, 0] - y[:, 2])
    ok = np.abs(den) > 1e-9
    if back == 'cull':
        ok &= den < 0
    d = np.where(ok, den, 1)
    A0, B0 = (y[:, 1] - y[:, 2]) / d, (x[:, 2] - x[:, 1]) / d
    A1, B1 = (y[:, 2] - y[:, 0]) / d, (x[:, 0] - x[:, 2]) / d
    C0 = -(A0 * x[:, 2] + B0 * y[:, 2])
    C1 = -(A1 * x[:, 2] + B1 * y[:, 2])
    Az = A0 * (q[:, 0] - q[:, 2]) + A1 * (q[:, 1] - q[:, 2])
    Bz = B0 * (q[:, 0] - q[:, 2]) + B1 * (q[:, 1] - q[:, 2])
    Cz = C0 * (q[:, 0] - q[:, 2]) + C1 * (q[:, 1] - q[:, 2]) + q[:, 2]
    X0 = np.clip(np.ceil(x.min(1) - 0.5), 0, W).astype(int)
    X1 = np.clip(np.floor(x.max(1) - 0.5) + 1, 0, W).astype(int)
    Y0 = np.clip(np.ceil(y.min(1) - 0.5), 0, H).astype(int)
    Y1 = np.clip(np.floor(y.max(1) - 0.5) + 1, 0, H).astype(int)
    ok &= (X1 > X0) & (Y1 > Y0)
    zb = np.zeros((H, W), np.float64) if far is None else far.astype(np.float64).copy()
    tid = np.full((H, W), -1, np.int32)
    gx, gy = np.arange(W) + 0.5, np.arange(H) + 0.5
    e = -1e-7
    a0, b0, c0, a1, b1, c1, az, bz, cz = (v.tolist() for v in (A0, B0, C0, A1, B1, C1, Az, Bz, Cz))
    xa, xb, ya, yb = X0.tolist(), X1.tolist(), Y0.tolist(), Y1.tolist()
    for t in np.nonzero(ok)[0].tolist():
        xs, ys = gx[xa[t]:xb[t]], gy[ya[t]:yb[t], None]
        w0 = a0[t] * xs + (b0[t] * ys + c0[t])
        w1 = a1[t] * xs + (b1[t] * ys + c1[t])
        m = (w0 >= e) & (w1 >= e) & (w0 + w1 <= 1 - e)
        z = az[t] * xs + (bz[t] * ys + cz[t])
        zz = zb[ya[t]:yb[t], xa[t]:xb[t]]
        m &= z > zz
        if near is not None:
            m &= z < near[ya[t]:yb[t], xa[t]:xb[t]]
        zz[m] = z[m]
        tid[ya[t]:yb[t], xa[t]:xb[t]][m] = t
    return tid, zb, (A0, B0, C0, A1, B1, C1)


class Hits:
    """一层可见像素的属性表。"""

    def __init__(s, geo, sel, tid, zb, co, q, view):
        s.iy, s.ix = np.nonzero(tid >= 0)
        t = tid[s.iy, s.ix]
        X, Y = s.ix + 0.5, s.iy + 0.5
        w0 = co[0][t] * X + co[1][t] * Y + co[2][t]
        w1 = co[3][t] * X + co[4][t] * Y + co[5][t]
        w = np.stack([w0, w1, 1 - w0 - w1], 1) * q[t]
        w = (w / w.sum(1, keepdims=True)).astype(np.float32)
        g = sel[t]
        s.tri, s.w = g, w
        s.part, s.mat, s.tex = geo.part[g], geo.mat[g], geo.tex[g]
        s.q = zb[s.iy, s.ix]
        s.z = view.zc(s.q).astype(np.float32)
        s.uv = np.einsum('ij,ijk->ik', w, geo.UV[g].astype(np.float32))
        s.ao = np.einsum('ij,ij->i', w, geo.AO[g].astype(np.float32))
        n = np.einsum('ij,ijk->ik', w, geo.N[g].astype(np.float32))
        s.n = unit(n)
        s.pos = np.einsum('ij,ijk->ik', w, geo.V[g].astype(np.float32))

    def __len__(s):
        return len(s.iy)


def sample_tex(h, geo, images):
    out = np.ones((len(h), 4), np.float32)
    inv = {i: n for n, i in geo.names.items()}
    for i in np.unique(h.tex):
        im = images[inv[int(i)]]
        m = np.nonzero(h.tex == i)[0]
        H, W = im.shape[:2]
        u = np.clip(h.uv[m, 0], 0, 1) * W - 0.5
        v = (1 - np.clip(h.uv[m, 1], 0, 1)) * H - 0.5
        x0, y0 = np.floor(u).astype(int), np.floor(v).astype(int)
        fx, fy = (u - x0)[:, None].astype(np.float32), (v - y0)[:, None].astype(np.float32)
        xa, xb = np.clip(x0, 0, W - 1), np.clip(x0 + 1, 0, W - 1)
        ya, yb = np.clip(y0, 0, H - 1), np.clip(y0 + 1, 0, H - 1)
        c = (im[ya, xa] * (1 - fx) + im[ya, xb] * fx) * (1 - fy) + (im[yb, xa] * (1 - fx) + im[yb, xb] * fx) * fy
        out[m, :c.shape[1]] = c
    return out


def shadow_map(geo, L, res):
    keep = np.nonzero(~geo.clear[geo.part] & (geo.prop('cast', 1)[geo.part] > 0))[0]
    V = geo.V[keep]
    h = np.array([0, 0, 1.0]) if abs(L[2]) < 0.9 else np.array([0, 1.0, 0])
    a = np.cross(h, L)
    a /= np.linalg.norm(a)
    b = np.cross(L, a)
    P = np.stack([V @ a, V @ b, V @ L], -1)
    lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
    s = (res - 8) / max(hi[0] - lo[0], hi[1] - lo[1])
    x, y, z = (P[..., 0] - lo[0]) * s + 4, res - ((P[..., 1] - lo[1]) * s + 4), P[..., 2] - lo[2] + 1
    _, zb, _ = raster(x, y, z, res, res, back='both')

    def test(pos, bias):
        px, py, pz = (pos @ a - lo[0]) * s + 4, res - ((pos @ b - lo[1]) * s + 4), pos @ L - lo[2] + 1
        tot = 0
        for dx, dy in ((-0.7, -0.7), (0.7, -0.7), (0, 0), (-0.7, 0.7), (0.7, 0.7)):
            i = np.clip((py + dy).astype(int), 0, res - 1)
            j = np.clip((px + dx).astype(int), 0, res - 1)
            tot = tot + (zb[i, j] <= pz + bias)
        return (tot / 5).astype(np.float32)
    return test


def ink_lines(group, zc, tilt, lw, px, size, wo, wi, only=None):
    """描边：在近处物体的边沿往外（远处一侧）描。返回 线宽内的不透明度、来源像素行列、是否外轮廓。"""
    H, W = group.shape
    E = np.zeros((H, W), bool)
    thr = size * 0.014
    vote = np.zeros((H, W), np.float32)
    side = []
    for ax in (0, 1):
        a = (slice(None, -1), slice(None)) if ax == 0 else (slice(None), slice(None, -1))
        b = (slice(1, None), slice(None)) if ax == 0 else (slice(None), slice(1, None))
        dz = zc[a] - zc[b]
        slope = np.minimum(tilt[a], tilt[b]) * px * 2.5
        brk = (group[a] != group[b]) | (np.abs(dz) > thr + slope)
        brk &= (group[a] >= 0) | (group[b] >= 0)
        # 两件东西挨着时深度差接近 0，逐像素比远近会左右横跳成虚线：附近一片一起投票，线始终落在同一侧
        s = np.sign(group[a] - group[b]) * (brk & (group[a] >= 0) & (group[b] >= 0))
        vote[a] += np.clip(dz / thr, -1, 1) * s
        side.append((a, b, dz, brk, s))
    vote = ndimage.uniform_filter(vote, int(max(9, wi * 6)) | 1)
    for a, b, dz, brk, s in side:
        near = np.where((s != 0) & (np.abs(dz) < thr * 0.6), vote[a] * s > 0, dz > 0)
        E[a] |= brk & near
        E[b] |= brk & ~near
    E &= group >= 0
    if only is not None:
        E &= only
    if not E.any():
        return np.zeros((H, W), np.float32), None, None, None
    ys, xs = np.nonzero(E)
    wm = int(max(wo, wi) * 1.6 * max(1.0, float(lw.max()))) + 3
    y0, y1, x0, x1 = max(0, ys.min() - wm), min(H, ys.max() + wm + 1), max(0, xs.min() - wm), min(W, xs.max() + wm + 1)
    dist, (iy, ix) = ndimage.distance_transform_edt(~E[y0:y1, x0:x1], return_indices=True)
    out = np.zeros((H, W), np.float32)
    py, pxx = np.nonzero(dist <= wm)
    d = dist[py, pxx].astype(np.float32)
    ey, ex = iy[py, pxx] + y0, ix[py, pxx] + x0
    py, pxx = py + y0, pxx + x0
    gp, ge = group[py, pxx], group[ey, ex]
    zp, ze = zc[py, pxx], zc[ey, ex]
    outer = gp < 0
    ok = outer | ((gp != ge) & (zp <= ze + thr * 0.7)) | ((gp == ge) & (zp < ze - thr))
    v = np.stack([pxx - ex, -(py - ey)], 1).astype(np.float32)
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
    heavy = 1 + 0.28 * (v @ np.array([0.55, -0.83], np.float32))
    w = np.where(outer, wo * np.maximum(0.72, lw[ge]), wi * lw[ge]) * heavy
    # 背景侧的线从物体边沿外起算；d=0 是边沿像素自己，不涂
    al = np.clip(w - d + 0.5, 0, 1) * ok * (d > 0)
    out[py, pxx] = al
    sy, sx = np.zeros((H, W), np.int32), np.zeros((H, W), np.int32)
    sy[py, pxx], sx[py, pxx] = ey, ex
    ou = np.zeros((H, W), bool)
    ou[py, pxx] = outer
    return out, sy, sx, ou


def wobble(p, k):
    """物体空间里的低频起伏，让明暗交界像手画的。"""
    p = p * k
    return (np.sin(p @ np.array([1.7, 0.6, 1.1], np.float32) + 0.7) + np.sin(p @ np.array([-0.8, 1.9, 0.9], np.float32) + 2.1)
            + np.sin(p @ np.array([1.2, -1.1, 2.0], np.float32) + 4.0)) / 3


def sat(c, k):
    g = (c @ np.array([0.30, 0.55, 0.15], np.float32))[:, None]
    return g + (c - g) * k


def render(geo, view, images, mode='icon', wo=3.6, wi=1.9, light=None, shadow_res=1536, bg=None, ss=4, lines=True, glow=True, size=None):
    """返回缩小后的 RGBA（直通 alpha）。wo/wi 是成品像素里的外轮廓/内线宽度。"""
    W, H, R = view.W, view.H, view.R
    mats = geo.mats
    if size is None:
        size = float(np.linalg.norm(geo.V.reshape(-1, 3).max(0) - geo.V.reshape(-1, 3).min(0)))
        size = min(size, view.W / view.S * 0.9)
    px = 1.0 / view.S
    Lw = KEY @ R if light is None else np.asarray(light, float) / np.linalg.norm(light)
    Lc = (R @ Lw).astype(np.float32)
    x, y, q = view.project(geo.V)
    solid = np.nonzero(~geo.clear[geo.part])[0]
    clear = np.nonzero(geo.clear[geo.part])[0]
    inv = {i: n for n, i in geo.matn.items()}
    M = [mats[inv[i]] for i in range(len(inv))]
    col = np.array([m['rgb'] for m in M], np.float32)
    shd = np.array([m['srgb'] for m in M], np.float32)
    pr = {k: geo.prop(k, d) for k, d in dict(gloss=0.0, gp=40.0, rim=0.35, sss=0.0, lw=1.0, em=0.0, alpha=1.0, steam=0, holo=0, dim=0.0).items()}
    ink = np.array([f.get('ink', (-1, -1, -1)) for f in geo.fx], np.float32)
    group = np.array([f['group'] for f in geo.fx])
    lwg = np.ones(len(geo.groups), np.float32)
    for f, l in zip(geo.fx, pr['lw']):
        lwg[f['group']] = l
    out = np.zeros((H, W, 4), np.float32)
    glowmap = np.zeros((H, W, 3), np.float32)
    if bg is not None:
        out[..., :3], out[..., 3] = bg, 1
    G = np.full((H, W), -1, np.int32)
    Z = np.full((H, W), -1e9, np.float32)
    T = np.zeros((H, W), np.float32)
    LC = np.zeros((H, W, 3), np.float32)
    zfar = np.zeros((H, W))
    test = shadow_map(geo, Lw, shadow_res) if len(solid) else (lambda p, b: np.ones(len(p), np.float32))

    def lit_of(h, nc):
        ndl = nc @ Lc
        sh = test(h.pos, size * (0.006 + 0.012 * (1 - np.clip(ndl, 0, 1))))
        return ndl, sh

    def paint_solid(h):
        nc = h.n @ R.T.astype(np.float32)
        tx = sample_tex(h, geo, images)[:, :3]
        cl, cs = tx * col[h.mat], tx * shd[h.mat]
        ndl, sh = lit_of(h, nc)
        em = pr['em'][h.part][:, None]
        if mode == 'flat':
            lit = (sstep(-0.01, 0.05, ndl) * sstep(0.3, 0.7, sh))[:, None]
            c = (cs + (cl - cs) * lit) * h.ao[:, None]
            c = c + (cl * 1.06 - c) * np.clip(em, 0, 1)
            return np.clip(c, 0, 1), cs
        wb = wobble(h.pos, 9.0 / size) * 0.05
        t0 = 0.10
        lit = sstep(t0 - 0.045, t0 + 0.045, ndl + wb) * sstep(0.25, 0.75, sh)
        L1 = lit[:, None]
        # 透光感：交界处更艳、暗部带反光
        s = pr['sss'][h.part][:, None]
        cs2 = cs + (sat(cl, 1.25) * np.array([0.93, 0.80, 0.78], np.float32) - cs) * s * 0.55
        c = cs2 + (cl - cs2) * L1
        band = (np.exp(-((ndl - t0 - 0.05) / 0.16) ** 2) * sstep(0.2, 0.9, sh))[:, None]
        c = c + (sat(cl, 1.35) * np.array([1.0, 0.90, 0.86], np.float32) - c) * band * (0.28 + 0.4 * s)
        c = c * (1 + 0.10 * (sstep(0.55, 1.0, ndl) * lit)[:, None])
        # 地面反上来的暖光
        up = nc @ (R @ np.array([0, 0, -1.0])).astype(np.float32)
        c = c + (1 - L1) * (sstep(0.1, 0.9, up) * 0.10)[:, None] * np.array([1.0, 0.86, 0.72], np.float32) * cl
        # 遮蔽染成暖紫，不发灰
        a = h.ao[:, None]
        c = c * np.power(np.clip(a, 0.4, 1), np.array([0.75, 1.15, 0.95], np.float32))
        g = pr['gloss'][h.part]
        p = pr['gp'][h.part]
        Hv = unit(Lc + np.array([0, 0, 1.0], np.float32))
        nh = np.clip(nc @ Hv, 0, 1)
        sp = np.power(nh, p)
        hl = sstep(0.42, 0.58, sp) * (0.35 + 0.65 * sh)
        soft = np.power(nh, np.maximum(p / 7, 3)) * 0.22 * (0.4 + 0.6 * lit)
        k = (np.clip(hl * 0.95 + soft, 0, 1) * g)[:, None]
        c = c + (np.array([1.0, 0.985, 0.95], np.float32) - c) * k
        fr = 1 - np.clip(nc[:, 2], 0, 1)
        rm = sstep(0.60, 0.80, fr) * sstep(-0.05, 0.45, nc @ BACK.astype(np.float32)) * pr['rim'][h.part]
        c = c + (np.clip(cl * 0.55 + 0.50, 0, 1) - c) * rm[:, None] * 0.75
        c = c + (np.clip(cl * 1.12 + 0.03, 0, 1) - c) * np.clip(em, 0, 1)
        return np.clip(c, 0, 1), cs2

    if len(solid):
        tid, zb, co = raster(x[solid], y[solid], q[solid], W, H)
        h = Hits(geo, solid, tid, zb, co, q[solid], view)
        c, cs = paint_solid(h)
        out[h.iy, h.ix, :3] = c
        out[h.iy, h.ix, 3] = 1
        G[h.iy, h.ix] = group[h.part]
        Z[h.iy, h.ix] = h.z
        nz = np.clip(np.abs((h.n @ R[2].astype(np.float32))), 0.08, 1)
        T[h.iy, h.ix] = np.sqrt(1 - nz * nz) / nz
        zfar = zb
        ln = np.power(np.clip(cs, 0, 1), 1.7) * 0.50 + INK * 0.10
        ik = ink[h.part]
        ln = np.where(ik[:, :1] >= 0, ik, ln)
        LC[h.iy, h.ix] = ln
        e = pr['em'][h.part]
        m = e > 0
        if m.any():
            glowmap[h.iy[m], h.ix[m]] = c[m] * e[m, None]
        del h
        if lines:
            al, sy, sx, ou = ink_lines(G, Z, T, lwg, px, size, wo * ss, wi * ss)
            if sy is not None:
                yy, xx = np.nonzero(al > 0)
                a = al[yy, xx][:, None]
                lc = LC[sy[yy, xx], sx[yy, xx]]
                o = ou[yy, xx][:, None]
                lc = np.where(o, lc * 0.62 + INK * 0.22, lc)
                b = out[yy, xx]
                aa = a + b[:, 3:] * (1 - a)
                out[yy, xx, :3] = (lc * a + b[:, :3] * b[:, 3:] * (1 - a)) / np.maximum(aa, 1e-6)
                out[yy, xx, 3:] = aa

    if len(clear):
        layers, near = [], None
        for _ in range(5):
            tid, zb, co = raster(x[clear], y[clear], q[clear], W, H, back='both', near=near, far=zfar)
            if not (tid >= 0).any():
                break
            layers.append(Hits(geo, clear, tid, zb, co, q[clear], view))
            near = np.where(tid >= 0, zb * (1 - 1e-7), 0)
        for li in range(len(layers) - 1, -1, -1):
            h = layers[li]
            nc = h.n @ R.T.astype(np.float32)
            front = nc[:, 2] >= 0
            nc = np.where(front[:, None], nc, -nc)
            tx = sample_tex(h, geo, images)
            cl, cs = tx[:, :3] * col[h.mat], tx[:, :3] * shd[h.mat]
            ndl, sh = lit_of(h, nc)
            lit = (sstep(0.0, 0.10, ndl) * sstep(0.3, 0.7, sh))[:, None]
            c = cs + (cl - cs) * lit
            a = pr['alpha'][h.part] * tx[:, 3]
            st, ho = pr['steam'][h.part] > 0, pr['holo'][h.part] > 0
            fr = 1 - np.clip(nc[:, 2], 0, 1)
            if mode == 'flat':
                c = c + (cl - c) * np.clip(pr['em'][h.part], 0, 1)[:, None]
                a = np.where(front, a, 0)
            else:
                ga = a + (1 - a) * 0.55 * fr ** 2.2
                g = pr['gloss'][h.part]
                s1 = sstep(-0.80, -0.70, nc[:, 0]) * (1 - sstep(-0.56, -0.46, nc[:, 0])) * (np.abs(nc[:, 1]) < 0.75)
                s2 = sstep(0.60, 0.66, nc[:, 0]) * (1 - sstep(0.74, 0.80, nc[:, 0])) * (np.abs(nc[:, 1]) < 0.75)
                Hv = unit(Lc + np.array([0, 0, 1.0], np.float32))
                hl = sstep(0.42, 0.6, np.power(np.clip(nc @ Hv, 0, 1), pr['gp'][h.part]))
                w = np.clip(s1 * 0.62 + s2 * 0.34 + hl, 0, 1) * g * np.where(front, 1, 0.25)
                c = c + (1 - c) * w[:, None]
                ga = ga + (1 - ga) * w * 0.85
                ga = np.where(front, ga, ga * 0.6)
                v = np.clip(h.uv[:, 1], 0, 1)
                sa = pr['alpha'][h.part] * np.sin(np.pi * np.clip(v, 0, 1)) ** 0.6 * sstep(0.05, 0.55, nc[:, 2]) * front
                # 热气：中间白、边上淡蓝紫，浅底深底都看得见
                edge = sstep(0.15, 0.75, fr)[:, None] * np.array([1, 1, 1], np.float32)
                sc = np.array([1.0, 1.0, 1.0], np.float32) + (np.array([0.66, 0.72, 0.93], np.float32) - 1.0) * edge
                sa = np.clip(pr['alpha'][h.part] * 1.55 * np.sin(np.pi * v) ** 0.55 * front * (0.80 + 0.35 * fr), 0, 0.95)
                c = np.where(st[:, None], sc, c)
                a = np.where(st, sa, ga)
                hc = cl * (0.92 + 0.35 * fr[:, None])
                c = np.where(ho[:, None], hc, c)
                a = np.where(ho, np.clip(pr['alpha'][h.part] * tx[:, 3] * (0.75 + 1.2 * fr ** 2) + 0, 0, 0.96) * np.where(front, 1, 0.5), a)
                e = pr['em'][h.part]
                m = e > 0
                if m.any():
                    glowmap[h.iy[m], h.ix[m]] = np.maximum(glowmap[h.iy[m], h.ix[m]], c[m] * (e * a)[m, None])
            a = a[:, None].astype(np.float32)
            b = out[h.iy, h.ix]
            aa = a + b[:, 3:] * (1 - a)
            out[h.iy, h.ix, :3] = (np.clip(c, 0, 1) * a + b[:, :3] * b[:, 3:] * (1 - a)) / np.maximum(aa, 1e-6)
            out[h.iy, h.ix, 3:] = aa
            if li == 0 and lines:
                hard = ~st
                G2, Z2, T2 = G.copy(), Z.copy(), T.copy()
                i, j = h.iy[hard], h.ix[hard]
                G2[i, j], Z2[i, j] = group[h.part[hard]], h.z[hard]
                nz = np.clip(np.abs(nc[hard, 2]), 0.08, 1)
                T2[i, j] = np.sqrt(1 - nz * nz) / nz
                mk = np.zeros((H, W), bool)
                mk[i, j] = True
                ln = np.power(np.clip(cs, 0, 1), 1.3) * 0.62
                ik = ink[h.part]
                ln = np.where(ik[:, :1] >= 0, ik, ln)
                LC[i, j] = ln[hard]
                al, sy, sx, ou = ink_lines(G2, Z2, T2, lwg, px, size, wo * ss, wi * ss, only=mk)
                if sy is not None:
                    yy, xx = np.nonzero(al > 0)
                    lc = LC[sy[yy, xx], sx[yy, xx]]
                    o = ou[yy, xx][:, None]
                    a = al[yy, xx][:, None] * np.where(o, 1.0, 0.75)
                    lc = np.where(o, lc * 0.72 + INK * 0.12, lc)
                    b = out[yy, xx]
                    aa = a + b[:, 3:] * (1 - a)
                    out[yy, xx, :3] = (lc * a + b[:, :3] * b[:, 3:] * (1 - a)) / np.maximum(aa, 1e-6)
                    out[yy, xx, 3:] = aa
    pm = np.concatenate([out[..., :3] * out[..., 3:], out[..., 3:]], 2)
    small = pm.reshape(H // ss, ss, W // ss, ss, 4).mean((1, 3))
    if glow and glowmap.any():
        g = glowmap.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
        k = H // ss / 512
        halo = sum(ndimage.gaussian_filter(g, (s * k, s * k, 0)) * w for s, w in ((3, 0.30), (9, 0.34), (22, 0.30)))
        ga = np.clip(halo.max(2), 0, 1) * 0.85
        a = small[..., 3]
        small[..., :3] = 1 - (1 - np.clip(small[..., :3], 0, 1)) * (1 - np.clip(halo * 0.55, 0, 1)) if bg is not None else \
            np.where(a[..., None] > 0.999, 1 - (1 - np.clip(small[..., :3], 0, 1)) * (1 - np.clip(halo * 0.30, 0, 1)),
                     small[..., :3] + (1 - a[..., None]) * halo * 0.85)
        small[..., 3] = a + (1 - a) * ga
    a = np.clip(small[..., 3:], 0, 1)
    rgb = np.clip(small[..., :3] / np.maximum(a, 1e-4), 0, 1)
    return np.concatenate([rgb, a], 2)
