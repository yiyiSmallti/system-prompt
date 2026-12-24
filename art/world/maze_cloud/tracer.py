"""自己写的小渲染器：和预览材质同一套公式（两段平涂、硬影、顶点 AO、灯色、镂空、玻璃），用 Embree 发射线。

EEVEE 在没有显卡的机器上一张要几分钟，看图改图用这个，一张一两秒；终稿预览仍由 render.py 在 Blender 里出。
颜色一律在 Gamma 空间直接相乘，和游戏里一致。
"""
import math
import numpy as np
from PIL import Image
from geo import MATS
import toon
from bake import Rays

hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
S = np.array(toon.SUN) / np.linalg.norm(toon.SUN)
DAY = [(-1, '#EDE7F8'), (.0, '#EDE7F8'), (.02, '#F4EFFB'), (.16, '#C5E0F8'), (.55, '#7FB4EA'), (1, '#7FB4EA')]
NIGHT = [(-1, '#4C4688'), (0, '#4C4688'), (.03, '#4A4488'), (.2, '#2E2C66'), (.6, '#191A45'), (1, '#191A45')]


class Tracer:
    def __init__(s, objs, texdir):
        """objs: [(数组, 原点, 每角 AO 或 None)]"""
        T = []; UV = []; M = []; N = []; AO = []; B = []; C = []
        for a, o, ao in objs:
            V, F, uv, m, sm, G, b = a; t = V[F] + np.asarray(o); fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); fl = np.linalg.norm(fn, axis=1); fn = fn / np.maximum(fl, 1e-12)[:, None]; n = np.repeat(fn[:, None], 3, 1)
            if sm.any(): w = np.zeros((len(V), 3)); np.add.at(w, F[sm].ravel(), np.repeat(fn[sm] * fl[sm][:, None], 3, 0)); w /= np.maximum(np.linalg.norm(w, axis=1), 1e-12)[:, None]; n[sm] = w[F[sm]]
            T.append(t); UV.append(uv); M.append(m); N.append(n); AO.append(np.ones((len(F), 3)) if ao is None else ao.reshape(-1, 3)); B.append(b % 1.0)
        s.T = np.concatenate(T).astype(np.float32); s.UV = np.concatenate(UV).astype(np.float32); s.M = np.concatenate(M); s.N = np.concatenate(N).astype(np.float32); s.AO = np.concatenate(AO).astype(np.float32); s.B = np.concatenate(B).astype(np.float32); s.rays = Rays(s.T); e1 = s.T[:, 1] - s.T[:, 0]; e2 = s.T[:, 2] - s.T[:, 0]; s.fn = np.cross(e1, e2); s.fn /= np.maximum(np.linalg.norm(s.fn, axis=1), 1e-12)[:, None]; s.tex = {}; s.spec = [toon.MATERIALS[m] for m in MATS]
        for sp in s.spec:
            if sp['tex'] in s.tex: continue
            im = Image.open('%s/%s' % (texdir, sp['tex'])).convert('RGBA'); a = np.asarray(im, np.float32) / 255; mips = [a]; k = im
            while min(mips[-1].shape[:2]) > 16 and len(mips) < 6: k = k.resize((max(1, k.width // 2), max(1, k.height // 2)), Image.BOX); mips.append(np.asarray(k, np.float32) / 255)
            s.tex[sp['tex']] = mips
        s.kind = np.array([dict(cutout=1, glass=2).get(sp['kind'], 0) for sp in s.spec]); s.colr = np.array([hexc(sp['color']) for sp in s.spec]); s.shd = np.array([hexc(sp['shade']) for sp in s.spec])

    def sample(s, m, uv, lod):
        """按材质取贴图（双线性，带 mip）。"""
        out = np.zeros((len(m), 4), np.float32)
        for k in np.unique(m):
            i = np.nonzero(m == k)[0]; mips = s.tex[s.spec[k]['tex']]; l = np.clip(np.round(lod[i] + math.log2(mips[0].shape[0])), 0, len(mips) - 1).astype(int)
            for q in np.unique(l):
                j = i[l == q]; a = mips[q]; h, w = a.shape[:2]; x = uv[j, 0] * w - .5; y = (1 - uv[j, 1]) * h - .5; x0 = np.floor(x); y0 = np.floor(y); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]; x0 = x0.astype(int); y0 = y0.astype(int); g = lambda X, Y: a[Y % h, X % w]; out[j] = (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy
        return out

    def trace(s, o, d, px, back=True):
        """第一层看得见的面：穿过背面和镂空，记下玻璃。返回 (面号, 重心, 距离, 玻璃层数)。"""
        n = len(o); f = np.full(n, -1); bc = np.zeros((n, 2), np.float32); L = np.zeros(n, np.float32); gl = np.zeros(n, np.int32); act = np.arange(n); org = o.astype(np.float32).copy(); base = np.zeros(n, np.float32)
        for it in range(14):
            if not len(act): break
            r = s.rays.sc.run(org[act], d[act], output=True); hit = r['primID']; ok = hit >= 0; act = act[ok]; h = hit[ok]; t = r['tfar'][ok]; u, v = r['u'][ok], r['v'][ok]; dist = base[act] + t; face = (s.fn[h] * d[act]).sum(1) < 0; kd = s.kind[s.M[h]]; solid = face & (kd == 0); c = face & (kd == 1)
            if c.any(): i = np.nonzero(c)[0]; q = h[i]; uv = s.UV[q, 0] * (1 - u[i] - v[i])[:, None] + s.UV[q, 1] * u[i][:, None] + s.UV[q, 2] * v[i][:, None]; a = s.sample(s.M[q], uv, np.log2(np.maximum(dist[i] * px * .12, 1e-9)))[:, 3]; solid[i[a > .5]] = True
            g = face & (kd == 2); gl[act[g]] += 1; k = act[solid]; f[k] = h[solid]; bc[k] = np.stack([u[solid], v[solid]], 1); L[k] = dist[solid]; go = ~solid; act = act[go]; step = t[go] + 1e-3 + dist[go] * 1e-6; base[act] += step; org[act] = org[act] + d[act] * step[:, None]
        return f, bc, L, gl

    def lit(s, p):
        """往太阳方向看有没有挡：朝太阳的面才投影（和游戏的背面剔除一致），镂空按贴图。"""
        n = len(p); on = np.ones(n, bool); act = np.arange(n); org = p.astype(np.float32).copy(); d = np.broadcast_to(S.astype(np.float32), (n, 3)).copy()
        for it in range(10):
            if not len(act): break
            r = s.rays.sc.run(org[act], d[act], output=True); hit = r['primID']; ok = hit >= 0; act = act[ok]; h = hit[ok]; t = r['tfar'][ok]; kd = s.kind[s.M[h]]; solid = kd == 0; c = kd == 1
            if c.any(): i = np.nonzero(c)[0]; q = h[i]; u, v = r['u'][ok][i], r['v'][ok][i]; uv = s.UV[q, 0] * (1 - u - v)[:, None] + s.UV[q, 1] * u[:, None] + s.UV[q, 2] * v[:, None]; solid[i[s.sample(s.M[q], uv, np.full(len(i), -8.))[:, 3] > .5]] = True
            on[act[solid]] = False; go = ~solid; act = act[go]; org[act] = org[act] + d[act] * (t[go] + 2e-3)[:, None]
        return on

    def render(s, pos, target, w=960, h=540, fov=52., ss=2, night=False, clay=False, ortho=None, bg=None):
        f = np.asarray(target, float) - pos; f /= np.linalg.norm(f); up = np.array([0, 0, 1.]) if abs(f[2]) < .999 else np.array([0, 1., 0]); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); W, H = w * ss, h * ss; k = math.tan(math.radians(fov / 2)); X, Y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2)
        if ortho: o = np.asarray(pos) + X.reshape(-1, 1) * r * ortho / 2 + Y.reshape(-1, 1) * u * ortho / 2 * h / w; d = np.broadcast_to(f, o.shape); px = 0.
        else: d = f + X.reshape(-1, 1) * r * k * w / h + Y.reshape(-1, 1) * u * k; dl = np.linalg.norm(d, axis=1, keepdims=True); d = d / dl; o = np.broadcast_to(np.asarray(pos, float), d.shape); px = 2 * k / H
        d = d.astype(np.float32); img = np.zeros((W * H, 3), np.float32); pal = NIGHT if night else DAY; zs = np.array([p[0] for p in pal]); cs = np.array([hexc(p[1]) for p in pal]); B = 400000
        for a in range(0, W * H, B):
            dd = d[a:a + B]; oo = o[a:a + B].astype(np.float32); fi, bc, L, gl = s.trace(oo, dd, px); c = np.stack([np.interp(dd[:, 2], zs, cs[:, i]) for i in range(3)], 1).astype(np.float32); i = np.nonzero(fi >= 0)[0]
            if len(i):
                t = fi[i]; b = bc[i]; w0 = (1 - b[:, 0] - b[:, 1])[:, None]; w1 = b[:, :1]; w2 = b[:, 1:]; n = s.N[t, 0] * w0 + s.N[t, 1] * w1 + s.N[t, 2] * w2; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; uv = s.UV[t, 0] * w0 + s.UV[t, 1] * w1 + s.UV[t, 2] * w2; ao = s.AO[t, 0:1] * w0 + s.AO[t, 1:2] * w1 + s.AO[t, 2:3] * w2; p = oo[i] + dd[i] * L[i][:, None]; m = s.M[t]
                e = np.linalg.norm(s.T[t, 1] - s.T[t, 0], axis=1); eu = np.linalg.norm(s.UV[t, 1] - s.UV[t, 0], axis=1); den = eu / np.maximum(e, 1e-6); foot = (L[i] * px if px else np.full(len(i), ortho / W)) / np.maximum(.25, np.abs((s.fn[t] * dd[i]).sum(1))); tx = s.sample(m, uv, np.log2(np.maximum(den * foot, 1e-9)))[:, :3]; ndl = (n * S).sum(1); on = ndl > .06; flat = np.abs(s.N[t] - s.fn[t][:, None]).max((1, 2)) < 1e-4; j = np.nonzero(on & (~flat | ((s.fn[t] * S).sum(1) > 0)))[0]; on2 = np.zeros(len(i), bool); q = p[j] + s.fn[t[j]] * .012; k = ~flat[j]
                if k.any(): z = t[j][k]; P0 = p[j][k]; W3 = np.stack([w0[j][k][:, 0], w1[j][k][:, 0], w2[j][k][:, 0]], 1); dk = np.minimum(0, ((P0[:, None] - s.T[z]) * s.N[z]).sum(2)); q[k] = P0 - ((W3 * dk)[..., None] * s.N[z]).sum(1) + n[j][k] * .012 + S.astype(np.float32) * .03
                on2[j] = s.lit(q)
                if clay: tx = np.ones_like(tx); col = np.where(on2[:, None], hexc('#F2EFEA'), hexc('#A9A3BD'))
                else: col = np.where(on2[:, None], s.colr[m], s.shd[m]) * tx
                col = col * ao
                if night: gw = np.array([sp.get('night', 0) or 0 for sp in s.spec])[m] * .62; gw = np.where((np.array([sp['kind'] == 'window' for sp in s.spec])[m]) & (s.B[t] <= .10), 0, np.minimum(gw, 1.15)); col = col * np.array([.48, .51, .71]) + tx * gw[:, None]
                c[i] = col
            q = np.minimum(gl, 3)[:, None]; ga = 1 - (1 - toon.MATERIALS['M_Glass']['alpha'] * .8) ** q; gc = hexc(toon.MATERIALS['M_Glass']['color']) * (np.array([.40, .42, .66]) if night else 1); img[a:a + B] = c * (1 - ga) + gc * ga
        img = np.clip(img, 0, 1).reshape(H, W, 3); img = img.reshape(h, ss, w, ss, 3).mean((1, 3)); return Image.fromarray((img * 255 + .5).astype(np.uint8))
