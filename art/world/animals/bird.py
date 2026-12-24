# -*- coding: utf-8 -*-
"""鸽子、乌鸦、麻雀、红嘴鸥、绿头鸭：同一套造法，五份尺寸。
所有尺寸都按「鸽子大小」来设计，成品再整体乘 S。
收着的翅膀(fold)和展开的翅膀(wing)是两套网格：平时把展开的那套缩进肩膀里，起飞落地时两三帧内换过来。"""
import copy, math
import numpy as np
from kit import *
from quadruped import fix_wind, unit3, swing

# ================================================================== 尺寸
class Bird:
    """基准是鸽子；别的鸟改数字。单位米，脸朝 -Y，脚底 z=0。"""
    id = 'pigeon'; S = 1.; faces = 430; vox = .0040; web = False; water = False; open = True; kinds = ('',); tex = 512
    body = [((0, .012, .134), (.0570, .0840, .0600), -26), ((0, -.034, .146), (.0535, .0460, .0560), -10)]; rump = ((0, .050, .118), (0, .118, .088), .0440, .0175); kb = .030; kh = .017
    neck = [(0, -.034, .162), (0, -.054, .192), (0, -.056, .222)]; nr = [.0430, .0320, .0270]
    H = V3(0, -.063, .2390); hr = (.0365, .0395, .0355); cheek = ((.0150, -.013, -.008), (.0205, .0235, .0190)); bb = ((0, -.0330, -.0060), (.0115, .0150, .0100))
    eye = dict(yaw=46, pitch=7, R=.0172, cap=42); beak = dict(at=(0, -.036, -.0065), L=.0225, W=.0084, H=.0080, h=.0046, hook=.30, droop=-10, bump=.0030)
    tail = dict(at=(0, .098, .0985), d=(0, .955, -.29), L=.104, w0=.018, w1=.037, n=5, shape=.10, arch=.30)
    hip, ank, foot = V3(.0260, .014, .094), V3(.0280, .031, .046), V3(.0285, .008, .0085); pants = (.0235, .0078); lr = (.0046, .0038); toe = dict(L=.034, back=.018, spread=27, r=.0036)
    fold = dict(a=(-.054, .163), b=(.152, .094), w=.0405, sag=.010, tipx=.014, cov=.60, th=.0052)
    wing = dict(at=(.034, -.026, .166), arm=[(0, 0), (.075, .020), (.150, -.022), (.212, -.012)], ln=[.105, .108, .118, .124], ang=[92, 84, 62, 30], nf=8, cam=.012, th=.0060, finger=1.)
    spine = [(0, .050, .120), (0, .008, .134), (0, -.034, .162), (0, -.054, .192), (0, -.057, .2190)]; tuft = dict(spacing=.0085, length=.0215, width=.0135)
    walk = dict(kind='walk', T=16, stroke=.066, duty=.62, lift=.026, bob=.020); fly = dict(T=9, up=58, dn=40, bob=.010, pitch=8); peck = dict(n=3, frames=72, hp=62); to, ld, td, beats = 26, 32, 15., 2; look = 1.; low = .72; lowl = .78
    def __init__(s):
        e = s.eye; y, p = math.radians(e['yaw']), math.radians(e['pitch']); f = V3(math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)); t = np.linspace(0, .12, 600); d = s.head(s.H + f * t[:, None]); q = s.H + f * t[np.argmax(d > 0)]
        s.en = unit(f); s.ec = q - s.en * e['R'] * math.cos(math.radians(e['cap'])); w = unit(np.cross(V3(0, 0, 1), s.en)); s.ew = -w if w[1] > 0 else w; u = unit(np.cross(s.en, s.ew)); s.eu = u if u[2] > 0 else -u; s.lsw = 2 * e['cap'] + 14
        pts = [np.array(c) + sg * np.max(r) * 1.1 for c, r, _ in s.body for sg in (1, -1)] + [s.H + .075, s.H - .075, np.array(s.rump[1]) + .03, np.array(s.rump[1]) - .03, s.ank + .02, s.ank - .02, mirror(s.ank) - .02]; s.lo, s.hi = np.min(pts, 0) - .01, np.max(pts, 0) + .01; s.lo[0] = -s.hi[0]
        s.C, s.cr, s.ct = path(s.spine, [.05] * len(s.spine), 120); B = s.beak; a = math.radians(B['droop']); s.bf = V3(0, -math.cos(a), math.sin(a)); s.b0 = s.H + V3(*B['at']); s.bt = s.b0 + s.bf * B['L'] - V3(0, 0, B['hook'] * B['H'])
    def head(s, P):
        q = np.c_[np.abs(P[:, 0]), P[:, 1:]]; d = ell(P, s.H, s.hr); c, r = s.cheek; d = smin(d, ell(q, s.H + V3(*c), r), .012); c, r = s.bb; return smin(d, ell(P, s.H + V3(*c), r), .012)
    def ang(s, P): d = P - s.H; return np.degrees(np.arctan2(np.abs(d[:, 0]), -d[:, 1])), np.degrees(np.arcsin(np.clip(d[:, 2] / (np.linalg.norm(d, axis=1) + 1e-9), -1, 1)))   # 以头心为准：0°=正前，180°=脑后
    def pant(s, P): q = np.c_[np.abs(P[:, 0]), P[:, 1:]]; return cone(q, s.hip, lerp(s.hip, s.ank, .93), *s.pants)
    def __call__(s, P):
        k = s.kb * getattr(s, 'soft', 1.); d = None
        for c, r, a in s.body: e = ell(P, c, r, rot('x', a)); d = e if d is None else smin(d, e, k)
        d = smin(d, cone(P, *s.rump), k); d = smin(d, tube(P, s.neck, s.nr, 9), k); d = smin(d, s.head(P), s.kh * getattr(s, 'soft', 1.)); return smin(d, s.pant(P), k * .5)
    def t(s, P): _, j = cKDTree(s.C).query(P); return s.ct[j], j
    def flow(s, P): _, j = s.t(P); T = -np.gradient(s.C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; return T[j] * .8 + np.where((P[:, 1] > s.H[1] - .01)[:, None], V3(0, .6, -.25), V3(0, .2, -.6)) * .6
    def step(s, t): """收拢翅膀上覆羽的下缘：几片圆弧。"""; n = s.fold.get('nt', 6); return np.interp(t, np.linspace(-1, 1, n), s.fold['cov'] + .016 * np.where(np.arange(n) % 2, 1, -1))
    def extras(s): return []
    def extrac(s, name, uv, kind): return np.zeros((len(uv), 3))

# ================================================================== 零件
def beak_parts(A):
    B = A.beak; b0, f = A.b0, A.bf; u = unit(V3(0, 0, 1) - f * f[2]); x = V3(1, 0, 0); L = B['L']; out = []; n = B.get('n', 5); g = lambda k, t: float(PchipInterpolator(*zip(*k))(t))
    wk = B.get('wk', [(0, 1.), (.35, .86), (.7, .55), (1, .16)]); hk = B.get('hk', [(0, 1.), (.4, .80), (.75, .46), (1, .10)])
    for part, sec, sg in (('beak', [(-1, 0), (-.80, .66), (0, 1.), (.80, .66), (1, 0)], 1), ('beak2', [(-1, 0), (-.62, .8), (.62, .8), (1, 0)], -1)):
        V, UV = [], []; ln = L if sg > 0 else L * B.get('lower', .90); m = len(sec)
        for i in range(n):
            t = i / (n - 1); c = b0 + f * (ln * t) - u * (B['hook'] * B['H'] * t ** 3 * (1 if sg > 0 else .8)) + u * .0002 * sg; w = B['W'] * g(wk, t) * (1 if sg > 0 else .90); h = (B['H'] if sg > 0 else B['h']) * g(hk, t) + (B.get('bump', 0) * math.exp(-((t - .10) / .17) ** 2) if sg > 0 else 0)
            for a, z in sec: V.append(c + x * w * a + u * h * z * sg); UV.append((t, a if abs(z) < .01 else z * 2 * (1 if a >= 0 else -1)))
        F = grid_faces(n, m, True) + [tuple(range((n - 1) * m, n * m))]; V = np.array(V); C = np.repeat(np.array([V[i * m:(i + 1) * m].mean(0) for i in range(n)]), m, 0); N = vnormals(V, F); F = F if (N * (V - C)).sum() > 0 else [q[::-1] for q in F]
        out.append(Part(V, F, part, uvp=UV, W={'head' if sg > 0 else 'beak': np.ones(len(V))}, dens=1.5, line=.6, ao=1., island=[int(min(q) % m == 0 and max(q) % m == m - 1) for q in F]))
    return out
def eye_parts(A):
    R, cap = A.eye['R'], A.eye['cap']; n, w, u = A.en, A.ew, A.eu; q = math.sin(math.radians(cap + 1)); V, UV = [A.ec + n * R], [(0, 0)]; seg = A.eye.get('seg', 12)
    for a in (cap * .5, cap * .88, cap + A.eye.get('skirt', 13)):
        for j in range(seg): t = 2 * math.pi * j / seg; d = n * math.cos(math.radians(a)) + (w * math.cos(t) + u * math.sin(t)) * math.sin(math.radians(a)); V.append(A.ec + d * R); UV.append(((d @ w) / q, (d @ u) / q))
    V = np.array(V); N = (V - A.ec) / R; F = fix_wind(V, [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)] + grid_faces(3, seg, True, 1), N); N = unit3(N * .35 + n * .65); e = Part(V, F, 'eye_L', N, uvp=UV, mat=1, W={'head': np.ones(len(V))}, dens=2.8, ao=1., line=0); r = e.mirrored('eye_R')
    # 眼睑：睁眼时整片藏在头里
    V, TP, UV = [], [], []; Rl = R * 1.035; nr, nc = 4, 7
    for i in range(nr):
        ph = math.radians(cap + 10 + (2 * cap + 16) * i / (nr - 1))
        for j in range(nc):
            la = math.radians(-(cap + 12) + 2 * (cap + 12) * j / (nc - 1))
            for q_, l in ((ph, V), (ph - math.radians(A.lsw), TP)): l.append(A.ec + Rl * (math.cos(la) * (math.cos(q_) * n + math.sin(q_) * u) + math.sin(la) * w))
            UV.append((la / math.radians(cap), i / (nr - 1)))
    V = np.array(V); N = (V - A.ec) / Rl; l = Part(V, fix_wind(V, grid_faces(nr, nc), N), 'lid_L', N, tp=TP, uvp=UV, W={'lid_L': np.ones(len(V))}, dens=1.6, ao=1., line=0); l.occl = False; m = l.mirrored('lid_R'); m.occl = False; return [e, r, l, m]
def tail_part(A):
    T = A.tail; b = V3(*T['at']); d = unit(V3(*T['d'])); u = unit(V3(0, 0, 1) - d * d[2]); n = 2 * T['n'] + 1; V, UV = [], []
    for sg in (1, -1):
        for r in (0, .5, 1.):
            for j in range(n):
                a = -1 + 2 * j / (n - 1); sh = T['shape']; tip = 1 - (sh * a * a if sh > 0 else -sh * (1 - abs(a))) - (.075 if j % 2 == 0 else 0); rr = r * (tip if r == 1 else 1); w = lerp(T['w0'], T['w1'], rr ** .8)
                V.append(b + d * T['L'] * rr + V3(1, 0, 0) * a * w + u * (-T['arch'] * w * a * a * .6 + sg * (.0028 + .0026 * (1 - r)) * (0 if r == 1 or abs(a) == 1 else 1))); UV.append((a, r if sg > 0 else r + 2))
    V = np.array(V); m = 3 * n; F = grid_faces(3, n) + grid_faces(3, n, off=m); N = np.array([u if i < m else -u for i in range(2 * m)]); F = fix_wind(V, F, N); x = np.array([q[0] for q in UV]); N = unit3(N + np.outer(x * .5, V3(1, 0, 0)) * np.sign(N @ u)[:, None])
    return Part(V, F, 'tail', N, uvp=UV, W={'tail': np.ones(len(V))}, island=[int(f[0] >= m) for f in F], dens=1.15, ao=None)
def leg_parts(A):
    t = A.toe; k = t['r'] / .0034; p, _ = tube_part([A.ank + V3(0, -.002, .010 * k), A.ank, lerp(A.ank, A.foot, .55), A.foot], [A.lr[0] * 1.05, A.lr[0] * 1.08, A.lr[1], A.lr[1] * 1.15], 'leg', 5, 4, dens=1.0, line=.7, ao=1.); p.W = {'shin_L': np.ones(len(p.V))}; out = [p]
    gz = t['r'] * .86; F0 = A.foot * V3(1, 1, 0) + V3(0, 0, A.foot[2] - .0085 * k + gz); tips = []
    for a in (-t['spread'], 0, t['spread'], 180):
        L = t['back'] if a == 180 else t['L'] * (1 if a == 0 else .88); d = rot('z', a) @ V3(0, -1, 0); q, _ = tube_part([A.foot + d * .001, F0 + d * L * .42 + V3(0, 0, t['r'] * .18), F0 + d * L * .80, F0 + d * L + V3(0, 0, -gz * .55)], [t['r'] * .95, t['r'], t['r'] * .82, t['r'] * .30], 'toe', 4, 4, dens=.8, line=.6, ao=1.); q.W = {'foot_L': np.ones(len(q.V))}; out.append(q); tips.append(F0 + d * L * .92)
    if A.web:
        for a, b in ((0, 1), (1, 2)):
            m = (tips[a] + tips[b]) / 2 * .90 + F0 * .10; tri = np.array([F0, tips[a], m, tips[b]]); z = V3(0, 0, .0010); V = np.concatenate([tri + z, tri - z]); N = np.array([V3(0, 0, 1)] * 4 + [V3(0, 0, -1)] * 4)
            out.append(Part(V, fix_wind(V, [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)], N), 'web', N, uvp=np.tile([[0, 0], [1, 0], [1, .5], [1, 1]], (2, 1)), W={'foot_L': np.ones(8)}, island=[0, 0, 1, 1], ao=1., line=.4))
    return out + [q.mirrored() for q in out]
def fold_parts(A):
    """收拢的翅膀：一整片厚壳扣在身侧，覆羽一层压着飞羽（中间真有一级台阶），边缘向里折进身体，后半截里外都有面。"""
    f = A.fold; a, b = np.array(f['a'], float), np.array(f['b'], float); d = unit(b - a); up = np.array([-d[1], d[0]]); nt = f.get('nt', 6); T = np.linspace(-1, 1, nt); cov = f['cov']; th = f['th']; ax = np.linspace(.001, .16, 320)
    rows = [(0, 1), (.07, 1), (.19, 1), (.34, 1), (.48, 1), ('s', 1), ('s', 0), (lerp(cov, 1, .40), 0), (lerp(cov, 1, .74), 0), (1., 0)]; nr = len(rows); R = np.zeros((nr, nt)); hi = np.array([k for _, k in rows], float)[:, None]
    for i, (r, k) in enumerate(rows): R[i] = (A.step(T) - (0 if k else .012)) if r == 's' else r
    R[-1] -= .035 * (np.arange(nt) % 2 == 0) ; g = np.linspace(0, 1, 60); wp = ndimage.gaussian_filter1d(np.interp(g, f.get('wr', [0, .10, .30, .55, .80, .93, 1]), f.get('wk', [.34, .78, 1., .92, .58, .36, .12])), 2); W = f['w'] * np.interp(R, g, wp)
    c = a + R[..., None] * (b - a) - up * (f['sag'] * np.sin(np.pi * R))[..., None]; tp = np.ones(nr); u_ = np.linspace(0, 1, 60)
    for i in range(nr):   # 上缘高出背脊的地方往下收，两翅之间不留槽
        ok = A(np.c_[np.full(60, .0015), c[i, -1] + up * (u_ * W[i, -1])[:, None]]) < -.0040
        if ok[0] and not ok.all(): tp[i] = max(.30, u_[np.argmin(ok) - 1])
    tp = ndimage.gaussian_filter1d(np.minimum(tp, ndimage.minimum_filter1d(tp, 3)), .8); A.tp = tp; TT = np.tile(T, (nr, 1)); Q = c + up * (np.where(TT > 0, TT * tp[:, None], TT) * W)[..., None]
    q = np.stack([np.tile(ax, nr * nt), np.repeat(Q[..., 0].ravel(), len(ax)), np.repeat(Q[..., 1].ravel(), len(ax))], 1); ins = (A(q) < 0).reshape(nr * nt, -1); X = np.where(ins.any(1), ax[ins.shape[1] - 1 - np.argmax(ins[:, ::-1], 1)], np.nan).reshape(nr, nt); on = ~np.isnan(X)
    for j in range(nt):   # 身体以外的地方：从身体边缘向翼尖收
        ok = on[:, j]; xs = np.r_[R[ok, j], 1.001]; X[:, j] = np.interp(R[:, j], xs, np.r_[X[ok, j], f['tipx']]) if ok.any() else f['tipx']
    X = np.maximum(ndimage.gaussian_filter(X, (.6, .5), mode='nearest'), np.where(on, X, 0)); dome = np.clip(1 - np.abs(np.tile(T, (nr, 1))) ** 2.6, 0, 1) * np.clip(R / .10, .25, 1) * np.clip((1.05 - R) / .3, 0, 1) ** .5; Xo = X + .0020 + th * dome + f.get('st', .0030) * hi * np.clip(R / .3, .2, 1)
    V = np.stack([Xo, Q[..., 0], Q[..., 1]], -1).reshape(-1, 3); UV = np.stack([R, np.tile(T, (nr, 1))], -1).reshape(-1, 2); F = grid_faces(nr, nt); N = vnormals(V, F); F = F if N[:, 0].mean() > 0 else [k[::-1] for k in F]; N = N if N[:, 0].mean() > 0 else -N; N = unit3(N * .45 + unit3(grad(A, V, .012)) * .55)
    n = len(V); deep = (on & (R < .72)).ravel(); Vi = V.copy(); Vi[:, 0] = np.maximum(np.where(deep, X.ravel() - .0060, Xo.ravel() - .0034 - .4 * th * dome.ravel()), .0006); Ni = np.where(deep[:, None], N, -N); E = {}
    for k in F:
        for u, v in zip(k, k[1:] + k[:1]): E[(u, v)] = 1
    ed = [(u, v) for u, v in E if (v, u) not in E]; keep = [k for k in F if not all(deep[i] for i in k)]; F2 = [tuple(i + n for i in k[::-1]) for k in keep]; F3 = [(v, u, u + n, v + n) for u, v in ed]
    V, N, UV, F, isl = np.r_[V, Vi], np.r_[N, Ni], np.r_[UV, UV], F + F2 + F3, [0] * len(F) + [1] * len(F2) + [2] * len(F3); us = np.unique(np.concatenate([list(k) for k in F])); re = np.full(len(V), -1); re[us] = np.arange(len(us))
    p = Part(V[us], [tuple(int(re[i]) for i in k) for k in F], 'fold', N[us], uvp=UV[us], W={'fold_L': np.ones(len(us))}, island=isl, dens=1.2, ao=1., line=.8); p.occl = False; return [p, p.mirrored()]
def wing_parts(A):
    """展开的翅膀：每根飞羽三列点，尖是圆的，外侧的飞羽分得开。"""
    W = A.wing; at = V3(*W['at']); n = W['nf']; arm = np.array(W['arm'], float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(arm, axis=0), axis=1))]; L /= L[-1]; A.wj = L; nd = lambda u: lerp(.05, .20 * W['finger'], float(sstep(.40, .95, u)))
    col = [(i / n + d / n, k) for i in range(n) for d, k in ((0, 1.), (.32, .06), (.80, 0.))] + [(1., .55)]; col[0] = (0., .3); u = np.array([c[0] for c in col]); nc = len(col); tl = np.array([1 - k * nd(x) for x, k in col]); Le = np.stack([PchipInterpolator(L, arm[:, i])(u) for i in (0, 1)], 1); ang = np.radians(PchipInterpolator(L, W['ang'])(u)); ln = PchipInterpolator(L, W['ln'])(u); rows = (0, .28, .66, 1.); V, UV, vv = [], [], []
    for sd in (1, 0):
        for v in (rows if sd else (0, 1.)):
            for i in range(nc):
                l = ln[i] * (v * tl[i] if v == 1 else v * lerp(1., tl[i], float(sstep(.9, 1., u[i])))); z = W['cam'] * math.sin(math.pi * min(1, u[i] * .9 + .05)) * .6 + (W['cam'] * math.sin(math.pi * v ** .75) + W['th'] * (1 - u[i] * .6) * (1 - v * .5)) * float(sstep(1., .72, u[i])) * (sd and 0 < v < 1)   # 拱度到翼尖收成零，上下两面在末端合上
                V.append(at + V3(Le[i, 0] + math.cos(ang[i]) * l, Le[i, 1] + math.sin(ang[i]) * l, z)); UV.append((u[i] * n, v if sd else v + 2)); vv.append(u[i])
    V = np.array(V); m = 4 * nc; F = grid_faces(4, nc) + grid_faces(2, nc, off=m); N = np.array([V3(0, 0, 1.)] * m + [V3(0, 0, -1.)] * (2 * nc)); F = fix_wind(V, F, N); vv = np.array(vv); a = sstep(L[1] - .10, L[1] + .10, vv); b = sstep(L[2] - .09, L[2] + .09, vv)
    p = Part(V, F, 'wing', N, uvp=UV, W={'wing1_L': 1 - a, 'wing2_L': a * (1 - b), 'wing3_L': a * b}, island=[int(f[0] >= m) for f in F], dens=.95, ao=1., line=.8); p.occl = False; A.wp = [at] + [at + V3(np.interp(q, u, Le[:, 0]), np.interp(q, u, Le[:, 1]), W['cam'] * .6) for q in L[1:]]; return [p, p.mirrored()]

def joints(A):
    s = [V3(*p) for p in A.spine]; B = [('root', None, (0, 0, 0), (0, -.03, 0)), ('body', 'root', V3(0, A.hip[1], A.hip[2]), s[2]), ('breath', 'body', s[1], s[1] + V3(0, -.03, 0)), ('neck1', 'body', s[2], s[3]), ('neck2', 'neck1', s[3], s[4]), ('head', 'neck2', s[4], A.H + V3(0, 0, A.hr[2]))]
    B.append(('beak', 'head', A.b0 + V3(0, .006, 0), A.b0 + V3(0, -A.beak['L'], -.002))); T = V3(*A.tail['at']); B.append(('tail', 'body', T, T + unit(V3(*A.tail['d'])) * A.tail['L'] * .6)); f = A.fold; pv = V3(A.body[0][1][0] * .35, lerp(f['a'][0], f['b'][0], .25), lerp(f['a'][1], f['b'][1], .25))
    for sd, m in (('_L', lambda v: V3(*v)), ('_R', lambda v: mirror(V3(*v)))):
        if A.open: B += [('wing1' + sd, 'body', m(A.wp[0]), m(A.wp[1])), ('wing2' + sd, 'wing1' + sd, m(A.wp[1]), m(A.wp[2])), ('wing3' + sd, 'wing2' + sd, m(A.wp[2]), m(A.wp[3]))]
        B += [('fold' + sd, 'body', m(pv), m(pv + V3(0, .05, 0))), ('thigh' + sd, 'body', m(A.hip), m(A.ank)), ('shin' + sd, 'thigh' + sd, m(A.ank), m(A.foot)), ('foot' + sd, 'shin' + sd, m(A.foot), m(A.foot + V3(0, -A.toe['L'], -.004))), ('lid' + sd, 'head', m(A.ec), m(A.ec + A.en * A.eye['R']))]
    return B
def body_weights(A, V, F):
    t, _ = A.t(V); tr = cKDTree(A.C); k = [np.interp(tr.query(V3(*p))[1], range(len(A.ct)), A.ct) for p in A.spine]; g = lambda c, w: sstep(c - w, c + w, t); a, b, c = g(k[2], .11), g(k[3], .09), g(k[4] - .02, .07); W = {'body': 1 - a, 'neck1': a - a * b, 'neck2': a * b * (1 - c), 'head': a * b * c}; hd = sstep(.006, -.004, A.head(V)) * (np.linalg.norm(V - A.H, axis=1) < max(A.hr) * 1.25); W = {q: w * (1 - hd) + (hd if q == 'head' else 0) for q, w in W.items()}
    h = sstep(A.hip[2], A.ank[2] + .010, V[:, 2]) * sstep(.012, .001, A.pant(V))
    for sd, sg in (('_L', 1), ('_R', -1)): e = h * (V[:, 0] * sg > 0) * .95; W = {b_: w * (1 - e) for b_, w in W.items()}; W['thigh' + sd] = e
    T = V3(*A.tail['at']); e = sstep(-.030, .010, V[:, 1] - T[1]) * .8; W = {b_: w * (1 - e) for b_, w in W.items()}; W['tail'] = e; e = .55 * np.exp(-((V[:, 1] - A.spine[1][1] + .012) / .050) ** 2) * W['body']; W['body'] = W['body'] - e; W['breath'] = e; return limit4(smooth_w(W, F, 3, .5))
def assemble(A, seed=3):
    V, F = polygonize(A, A.lo, A.hi, A.vox); V = project(A, V, 2); n = A.faces; W = [(A.H + V3(0, -.010, 0), max(A.hr) * 1.3, .55)] + ([] if A.water else both(lerp(A.hip, A.ank, .88), .021, .95))
    for _ in range(6):
        Q, G = retopo(A, V, F, int(n), W, seed); t = sum(len(q) - 2 for q in G)
        if abs(t / (2 * A.faces) - 1) < .07: break
        n *= (2 * A.faces / t) ** .9
    A.soft = 1.8; N = unit3(grad(A, Q, .010)); A.soft = 1.; c = np.array([Q[list(q)].mean(0) for q in G]); hd = A.head(c) < .004; lab = smooth_labels(G, np.where(hd, 2 + (c[:, 1] > A.H[1] + .012), (c[:, 0] > 0).astype(int)))
    return [Part(Q, G, 'body', N, island=lab, dens=np.where(lab >= 2, 1.5, 1.))] + eye_parts(A) + beak_parts(A) + [tail_part(A)] + leg_parts(A) + fold_parts(A) + (wing_parts(A) if A.open else []) + A.extras()

# ================================================================== 画法
def scallop(x, y, R=.74):
    """羽片：一行压一行的圆弧。x 顺着羽毛（前压后），y 横向；返回 (离羽缘 0–1, 随机数, 第几行)。"""
    out = np.full(len(x), 1.); rid = np.zeros(len(x)); row = np.full(len(x), -1); done = np.zeros(len(x), bool)
    for dr in (-1, 0, 1):
        r = np.floor(x) + dr; yy = y + .5 * (r % 2); k = np.floor(yy); d = np.hypot((x - r) * .80, yy - k - .5) / R; m = (d < 1) & ~done; out[m] = d[m]; rid[m] = ((np.sin(r[m] * 12.9 + k[m] * 78.2) * 43758.5) % 1); row[m] = r[m]; done |= m
    return out, rid, row
def vane(f, v, line=.075):
    """飞羽：f 是第几根（小数部分横过一根），v 顺着羽毛。返回 (缝线, 羽轴)。"""
    g = f % 1; e = np.minimum(g, 1 - g); return sstep(line, line * .30, e), sstep(.050, .02, np.abs(g - .5)) * sstep(.95, .6, v)
def blob(P, c, r, n=0., w=.06): return sstep(-w, w, 1 - np.linalg.norm((np.c_[np.abs(P[:, 0]), P[:, 1:]] - V3(*c)) / V3(*r), axis=1) + n)
class Look:
    """上色：各种鸟只给颜色表和几处特征。"""
    def plume(s, P, kind): return np.broadcast_to(hexc('#FFFFFF'), P.shape)
    def marks(s, P, N, c, kind): return c
    def beakc(s, uv, kind, low): b = s.pal[kind]['beak']; t = uv[:, 0]; c = mix(np.broadcast_to(hexc(b[0]), (len(t), 3)), hexc(b[1]), sstep(b[2], b[3], t)); return mix(c, c * 1.10, sstep(1.4, 1.9, np.abs(uv[:, 1])) * .6)
    def tailc(s, uv, kind):
        w = s.pal[kind]['wing']; a, r = uv[:, 0], uv[:, 1] % 2; e, sh = vane((a + 1) * s.tail['n'] / 2, r); c = np.broadcast_to(hexc(w.get('tail', w['flight'])), (len(a), 3)); T = w.get('tband'); c = mix(c, hexc(T[0]), sstep(T[1], T[1] + .05, r) * T[2]) if T else c; c = mix(c, c * 1.08, sh * .5); return mix(c, c * .74, e * sstep(.15, .4, r) * w.get('seam', .8))
    def foldc(s, uv, kind):
        w = s.pal[kind]['wing']; r, t = uv[:, 0] % 2, uv[:, 1]; st = s.step(t); up = r < st; q, rid, _ = scallop(r * w.get('n', 15), t * w.get('m', 3.0)); b = hexc(w['base']); c = np.broadcast_to(b, (len(r), 3)); c = mix(c, hexc(w['core']), sstep(.62, .25, q) * .9) if 'core' in w else c; c = mix(c, hexc(w['edge']), sstep(.78, .98, q) * w.get('ek', .8)); c = mix(c, c * 1.05, (rid > .6) * .5)
        e, sh = vane((t + 1) * 2.5 + r * .8, r); f = mix(np.broadcast_to(hexc(w['flight']), (len(r), 3)), hexc(w['tip']), sstep(w.get('t0', .84), w.get('t0', .84) + .07, r) * w.get('tk', .9)); f = mix(f, f * 1.10, sh * .5); f = mix(f, hexc(w['line']) if 'line' in w else f * .70, e * w.get('lk', .85)); f = mix(f, f * .70, sstep(.045, .0, r - st)); return s.fold2(np.where(up[:, None], c, f), r, t, kind)
    def fold2(s, c, r, t, kind): return c
    def wingc(s, uv, kind):
        w = s.pal[kind]['wing']; f, v = uv[:, 0], uv[:, 1]; un = v >= 1.5; v = v % 2; u = f / s.wing['nf']; e, sh = vane(f, v); q, rid, _ = scallop(v * 9, f * 1.3); b = hexc(w['base']); c = np.broadcast_to(b, (len(f), 3)); c = mix(c, hexc(w['core']), sstep(.62, .25, q) * .9) if 'core' in w else c; c = mix(c, hexc(w['edge']), sstep(.78, .98, q) * w.get('ek', .8))
        g = mix(np.broadcast_to(hexc(w['base2'] if 'base2' in w else w['base']), (len(f), 3)), hexc(w['flight']), sstep(.30, .65, u)); g = mix(g, hexc(w['tip']), sstep(w.get('v0', .80), w.get('v0', .80) + .08, v) * sstep(.2, .5, u) * w.get('tk', .9)); g = mix(g, g * 1.08, sh * .5); g = mix(g, hexc(w['line']) if 'line' in w else g * .72, e * w.get('lk', .85)); c = mix(c, g, sstep(.44, .48, v)); c = s.wing2(c, u, v, f, kind); return mix(c, hexc(w['under']), un * w.get('uk', .75))
    def wing2(s, c, u, v, f, kind): return c
def paint(A, M, kind, path, ss=2):
    if not hasattr(M, 'tx') or M.tx[1] != ss: M.texels(ss)
    S = M.sample(); P, N, uvp, part = S['P'], S['N'], S['uvp'], S['part']; nm = np.array([p.name for p in M.parts]); C = np.zeros((len(P), 3), np.float32); sel = lambda *n: np.isin(part, np.where(np.isin(nm, n))[0]); p = A.pal[kind]; b = sel('body')
    bt = M.T[M.PI[M.T[:, 0]] == 0]; hs = np.max(A.hr); tf = Tufts(M.V, bt, A.flow, seed=5, size=lambda q: np.where(np.linalg.norm(q - A.H, axis=1) < hs * 1.55, .60, 1.), **A.tuft); C[b] = tf(P[b], N[b], A.plume(tf.C, kind), under=A.plume(P[b], kind), shade=p.get('sh', .06)); C[b] = A.marks(P[b], N[b], C[b], kind)
    for n in ('eye_L', 'eye_R'): m = sel(n); r = np.hypot(*uvp[m].T); C[m] = mix(eye_paint(uvp[m], p['iris'], p['deep'], p['glow'], pw=p.get('pw', .56), ph=p.get('ph', .66)), hexc(p['ring']), sstep(.99, 1.06, r))
    m = sel('lid_L', 'lid_R'); c = A.marks(P[m], N[m], A.plume(P[m], kind), kind); la, v = uvp[m].T; th = .13 * (1 - .4 * la ** 2); C[m] = mix(c, hexc(p['ring']), sstep(th + .04, th, v))
    for n in ('beak', 'beak2'): m = sel(n); C[m] = A.beakc(uvp[m], kind, n == 'beak2')
    L = hexc(p['leg']); m = sel('leg'); u = uvp[m][:, 1]; C[m] = mix(np.broadcast_to(L, (m.sum(), 3)), L * .86, sstep(.10, .03, np.abs((u * 6) % 1 - .5)) * .8); m = sel('toe'); u = uvp[m][:, 1]; C[m] = mix(mix(np.broadcast_to(L, (m.sum(), 3)), L * .86, sstep(.12, .04, np.abs((u * 5) % 1 - .5)) * .8), hexc(p.get('claw', '#5A4650')), sstep(.86, .92, u)); m = sel('web'); C[m] = L * .93
    m = sel('tail'); C[m] = A.tailc(uvp[m], kind); m = sel('fold'); C[m] = A.foldc(uvp[m], kind); m = sel('wing')
    if m.any(): C[m] = A.wingc(uvp[m], kind)
    for i, q in enumerate(M.parts):
        if q.name.startswith('x_'): m = part == i; C[m] = A.extrac(q.name, uvp[m], kind)
    M.image(C, path); return C

# ================================================================== 摆姿势
class Pose:
    """一只鸟的姿势用一组参数说清，动作就是参数随时间变。J：头关节要去的世界位置（jw 是权重）。"""
    D = dict(x=0., y=0., z=0., pitch=0., yaw=0., roll=0., hx=0., hy=0., hz=0., hp=0., hyaw=0., hroll=0., J=(0., 0., 0.), jw=0., beak=0., lid=0., br=0., tp=0., ty=0., ts=1., open=0., w1=(0., 0., 0.), w2=(0., 0., 0.), w3=(0., 0., 0.), tuck=0., fL=(0., 0., 0.), fR=(0., 0., 0.), stab=1., tuckp=0., tk=(-.004, .052, .064))
    def __init__(s, A, M):
        s.A = A; s.h = {n: V3(*h) for n, _, h, _ in joints(A)}; s.miss = s.neck = 0.; q = np.concatenate([p.V for p in M.parts if p.name in ('toe', 'web') and p.V[:, 0].mean() > 0]) - A.foot; a = np.radians(np.linspace(-70, 110, 361)); h = np.array([-(q[:, 1] * math.sin(x) + q[:, 2] * math.cos(x)).min() for x in a]); c = np.r_[0, np.cumsum((h[1:] + h[:-1]) / 2 * np.diff(a))]; s.roll = (np.degrees(a), h, -(c - np.interp(0, a, c)))
    def contact(s, p): a, h, y = s.roll; return float(np.interp(p, a, h)), float(np.interp(p, a, y))
    def solve(s, **kw):
        q = {**s.D, **kw}; A, h = s.A, s.h; P = {}; Rb = eul(q['pitch'], q['roll'], q['yaw']); tb = V3(q['x'], q['y'], q['z']); P['body'] = dict(r=Rb, t=tb * A.S); at = lambda p: Rb @ (np.asarray(p, float) - h['body']) + h['body'] + tb; sx = V3(1, 0, 0)
        # 脖子：头的位置和朝向按世界坐标给，身体怎么动头都稳
        N0, N1, Hj = h['neck1'], h['neck2'], h['head']; tg = lerp(at(Hj), Hj + tb, q['stab']) + V3(q['hx'], q['hy'], q['hz']); tg = lerp(tg, V3(*q['J']), q['jw']); Rh = eul(q['hp'], q['hroll'], q['hyaw']); a, b = N1 - N0, Hj - N1; da, db, m = ik2(at(N0), tg, a, b, Rb @ V3(0, -1, .25)); s.neck = max(s.neck, m); hs = Rh[:, 0] * .5 + Rb[:, 0] * .5; R1 = aim(a, sx, da, hs); R2 = aim(b, sx, db, hs)
        P['neck1'] = dict(r=Rb.T @ R1); P['neck2'] = dict(r=R1.T @ R2); P['head'] = dict(r=R2.T @ Rh); P['beak'] = dict(r=eul(q['beak'])); P['breath'] = dict(s=(1 + .035 * q['br'],) * 3); tp = q['tp']
        if not A.water:   # 仰身时尾巴碰到地就往上翘
            T0 = V3(*A.tail['at']); dt = unit(V3(*A.tail['d'])) * A.tail['L']; zt = lambda e: (at(T0) + Rb @ eul(e, 0, 0) @ dt)[2]
            while zt(tp) < .0065 and tp < q['tp'] + 62: tp += 1.
        P['tail'] = dict(r=eul(tp, 0, q['ty']), s=(q['ts'], 1, 1))
        for sd, sg in (('_L', 1), ('_R', -1)):
            c = V3(sg, 1, 1); mr = lambda e: eul(e[0], e[1] * sg, e[2] * sg); th = math.radians(A.lsw) * q['lid']; ax = np.cross(A.eu, A.en); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); R = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K; MX = np.diag([-1., 1, 1]); P['lid' + sd] = dict(r=R if sg > 0 else MX @ R @ MX)
            if A.open: o = min(max(q['open'], 0), 1); P['wing1' + sd] = dict(r=mr(q['w1']), s=max(o, .012)); P['wing2' + sd] = dict(r=mr(q['w2'])); P['wing3' + sd] = dict(r=mr(q['w3'])); P['fold' + sd] = dict(s=max(1 - sstep(.25, .75, o), .012))
            else: P['fold' + sd] = dict(r=mr(q['w1']))
            f = q['f' + sd[1]]; F0 = A.foot * c
            if A.water: T, pb = F0 + V3(0, f[0], f[1]), f[2]; T = lerp(T, at(T), q['tuck']); pb = pb + q['pitch'] * q['tuck']
            else: tk = min(max(q['tuck'], 0), 1); hh, yy = s.contact(f[2]); y = V3(*q['tk']); T = lerp(F0 * V3(1, 1, 0) + V3(0, f[0] + yy, f[1] + hh), at(F0 + V3(y[0] * sg, y[1], y[2])), tk); pb = lerp(f[2], q['pitch'] + 148 + q['tuckp'], tk)
            H0, K0 = h['thigh' + sd], h['shin' + sd]; a, b = K0 - H0, F0 - K0; Hp = at(H0); da, db, m = ik2(Hp, T, a, b, Rb @ unit(V3(0, 1, .15)) if A.water else unit(V3(0, 1, .15))); s.miss = max(s.miss, m if not A.water and q['tuck'] < .02 and f[1] < 1e-5 else 0); R1 = aim(a, sx, da, Rb[:, 0]); R2 = aim(b, sx, db, Rb[:, 0]); P['thigh' + sd] = dict(r=Rb.T @ R1); P['shin' + sd] = dict(r=R1.T @ R2); P['foot' + sd] = dict(r=R2.T @ eul(pb))
        return P
def saccade(t, keys, w=.022):
    """鸟转头是一顿一顿的：在每个时刻快速换到新角度。keys=[(时刻, 值)…]，循环。"""
    v = keys[-1][1]
    for a, b in keys: v = lerp(v, b, float(sstep(a, a + w, t)))
    return v
def mixp(a, b, t):
    out = {}
    for k in set(a) | set(b): x, y = a.get(k, Pose.D[k]), b.get(k, Pose.D[k]); out[k] = tuple(lerp(np.array(x, float), np.array(y, float), t)) if isinstance(Pose.D[k], tuple) else lerp(x, y, t)
    return out
def shallow(q, k):
    """贴近地面时把翅膀下压的那部分角度按 k 收小，翼尖不扎进地里。"""
    for n in ('w1', 'w2', 'w3'): a, b, c = q[n]; q[n] = (a, b * (1 - k) if b > 0 else b, c)
    return q
class Moves:
    FOLD = dict(w1=(-10., 34., 74.), w2=(0., 6., -58.), w3=(0., 0., 66.))
    def __init__(s, A, ps): s.A, s.p = A, ps; s.pace = {}; s.info = {}; s.pk = None if A.water else s.peck_pose()
    # ---- 站着
    def idle(s, t):
        k = s.A.look; look = saccade(t, [(.08, 22), (.22, 34), (.36, -6), (.50, -30), (.66, -14), (.82, 0)]) * k; tl = saccade(t, [(.22, 9), (.36, 0), (.66, -10), (.82, 0)]) * k; nod = saccade(t, [(.08, -5), (.22, 4), (.50, -4), (.66, 6), (.82, 0)]); lid = max(bump(t, .24, .020), bump(t, .52, .020), bump(t, .84, .020), bump(t, .88, .018)); fl = bump(t, .40, .02) + bump(t, .44, .02)
        return dict(z=-.0016 + .0012 * wave(t, 3), roll=1.6 * wave(t, 1), x=.0020 * wave(t, 1), hyaw=look, hroll=tl, hp=nod, hz=.0015 * wave(t, 3, -.1), br=wave(t, 3), lid=lid, tp=-5 * fl, stab=.7)
    def peck_pose(s):
        """喙尖着地的那个姿势：身子前倾多少、脖子伸到哪，按这只鸟的尺寸算出来。"""
        A, h = s.A, s.p.h; hp = A.peck['hp']; a, b = h['neck2'] - h['neck1'], h['head'] - h['neck2']; L = .975 * (np.linalg.norm(a) + np.linalg.norm(b)); dz = -(eul(hp) @ (A.bt - h['head']))[2] + .0010
        for p in np.arange(20, 84, 1.):
            tb = V3(0, .012, -.016) * p / 45; n = eul(p) @ (h['neck1'] - h['body']) + h['body'] + tb
            if n[2] - dz <= L * math.sin(math.radians(A.peck.get('phi', 58))): break
        v = h['head'] - h['neck1']; return dict(p=p, hp=hp, tb=tb, L=(np.linalg.norm(v), L), phi=(math.atan2(v[2], -v[1]), -math.asin(np.clip((n[2] - dz) / L, -1, 1))))
    def reach(s, d):
        """d=0 站着，d=1 喙尖着地；头绕着胸口往前往下划弧。"""
        k, h = s.pk, s.p.h; p = k['p'] * d; tb = lerp(V3(0, 0, -.0016), k['tb'], d); n = eul(p) @ (h['neck1'] - h['body']) + h['body'] + tb; L, a = lerp(*k['L'], d), lerp(*k['phi'], d); return dict(y=tb[1], z=tb[2], pitch=p, hp=k['hp'] * d, J=tuple(n + L * V3(0, -math.cos(a), math.sin(a))), jw=1.)
    def pecks(s, t):
        """点头啄食：先俯下身，再连啄几下。"""
        n = s.A.peck['n']; T0, T1 = .13, .86; on = float(sstep(0, T0, t) * sstep(1, T1, t)); q = np.clip((t - T0) / (T1 - T0), 0, 1) * n; f = q % 1; d = float(sstep(.12, .32, f) * sstep(.60, .40, f)) if 0 < q < n else 0.; r = s.reach(on * (.70 + .30 * d)); r.update(beak=15 * on * float(sstep(.14, .26, f) * sstep(.46, .37, f)), br=wave(t, 3), lid=bump(t, .06, .03) + bump(t, .94, .03), hyaw=on * (1 - d) * 12 * (1 if int(q) % 2 else -1), tp=-6 * on * d); return r
    # ---- 走、跳
    def step(s, t): return s.walkc(t) if s.A.walk['kind'] == 'walk' else s.hopc(t)
    def walkc(s, t):
        w = s.A.walk; T = w['T'] / FPS; s.pace['walk'] = w['stroke'] * s.A.S / (w['duty'] * T); f = {}
        for i, sd in enumerate('LR'): f['f' + sd] = swing((t - .5 * i) % 1, w['duty'], w['stroke'], w['lift'], roll=.40, toe=46, fold=70, land=-10, over=.7)[:3]
        # 头：停在原地等身体跟上，再猛地往前一伸
        hold = .60; v = w['stroke'] / w['duty'] * .5; q = (2 * t + .10) % 1; b = (q / hold - .5) * v * hold if q < hold else (.5 - float(sstep(0, 1, (q - hold) / (1 - hold)))) * v * hold; amp = min(1., w['bob'] / max(v * hold / 2, 1e-6)); c = math.cos(4 * math.pi * (t - .05)); sd = math.cos(2 * math.pi * (t - .30))
        return dict(z=-.0065 + .0022 * c, x=.0042 * sd, roll=3.2 * sd, yaw=2.5 * math.cos(2 * math.pi * t), hy=b * amp - .004, hz=-.0016, stab=1., tp=2.5 * c, **f)
    def hopc(s, t):
        """双脚并跳：蹲、蹬、腾空、落地。"""
        w = s.A.walk; T = w['T'] / FPS; du = w['duty']; s.pace['hop'] = w['stroke'] * s.A.S / (du * T); u = (t + du * .5) % 1; f = {}; a = np.clip((u - du) / (1 - du), 0, 1); air = 4 * a * (1 - a) if u > du else 0.; g = math.sin(math.pi * np.clip(u / du, 0, 1)) if u < du else 0.; z = w['lift'] * air - w['crouch'] * g; c = math.cos(2 * math.pi * (u - du * .5))
        for i, sd in enumerate('LR'): y, h, p, gd = swing((u - .035 * i) % 1, du, w['stroke'], w['lift'] * .35, roll=.42, toe=52, fold=64, land=-6, over=.55); f['f' + sd] = (y, h + w['lift'] * air * .75, p)
        return dict(z=z - .002, pitch=9 * c - 3, hy=-.004 + .003 * c, hz=-.10 * z, stab=.75, tp=-10 * c + 4, **f)
    # ---- 飞
    def phase(s, f, beats, keys):
        """拍翅的相位：keys=[(帧, 相对快慢)…] 平滑过渡，积分后总数正好是 beats 下。"""
        x = np.linspace(keys[0][0], keys[-1][0], 401); y = keyed(x, keys); c = np.concatenate([[0.], np.cumsum((y[1:] + y[:-1]) / 2)]); return float(np.interp(f, x, c / c[-1])) * beats
    def flyc(s, t):
        """第 0 帧翅膀在最高处。下拍展开发力，上拍收腕。"""
        F = s.A.fly; c = math.cos(2 * math.pi * t); v = math.sin(2 * math.pi * t); dn, up = float(sstep(0, 1, v)), float(sstep(0, 1, -v)); a = (F['up'] - F['dn']) / 2 + (F['up'] + F['dn']) / 2 * c; lag = math.cos(2 * math.pi * (t - .10)); lag2 = math.cos(2 * math.pi * (t - .19)); k = F.get('fold', 1.)
        return dict(z=F['bob'] * math.cos(2 * math.pi * (t - .62)), pitch=F['pitch'] + 2.5 * math.cos(2 * math.pi * (t - .5)), open=1., w1=(9 * dn - 12 * up, -a, (-8 * dn + 14 * up) * k), w2=(4 * dn - 6 * up, -(lag - c) * 16 - 7 * up * k, (22 * up - 3) * k), w3=(6 * dn - 14 * up, -(lag2 - lag) * 26 + 16 * up * k, (34 * up - 5) * k), tuck=1., hy=-.010, hz=-.012 + F.get('hz', 0), hp=2., stab=.35, tp=-F['pitch'] * .5 - 3 * v, ts=F.get('ts', 1.25))
    def takeoff(s, t):
        """蹲、展翅、蹬地，几下大拍，收腿，接 fly 第 0 帧。"""
        A = s.A; n = A.to; f = t * n; s.info['takeoff'] = {'leave': round(9 / FPS, 3), 'next': 'fly'}; ia = lambda a, b: float(sstep(a, b, f)); W = ('w1', 'w2', 'w3'); base = mixp(s.idle(0), dict(z=-.026, pitch=-6., hz=-.012, hy=-.010, hp=-4., stab=.8, tp=8.), ia(0, 5) - ia(5.5, 8.5)); r = (n - 7.) / A.beats / A.fly['T']; ph = s.phase(f, A.beats, [(6., 0.), (9.5, 1.15), (n - 7., 1.1), (n, min(r, 1.1))]); F = s.flyc(ph % 1); k = 1.12 - .12 * ia(n - 6, n); F['w1'] = (F['w1'][0], F['w1'][1] * k, F['w1'][2]); shallow(F, A.low * (1 - ia(n - 9, n - 1))); q = mixp(base, F, ia(6, n - 3)); w = mixp(s.FOLD, dict(w1=(-14., -A.fly['up'] * 1.05, 18.), w2=(0., -6., 14.), w3=(0., -8., 18.)), ia(3.5, 7.)); w = mixp(w, {k_: F[k_] for k_ in W}, ia(6., 10.)); q.update({k_: w[k_] for k_ in W}); q['open'] = ia(3.5, 7.)
        q['z'] += .020 * (ia(6, 9) - ia(11, n)); q['pitch'] -= 26 * (ia(5, 9) - ia(10, n - 1)); q['hz'] += .006 * (ia(6, 9) - ia(11, n)); q['tuck'] = ia(9, n - 5); lf = ia(8.6, 11) * (1 - q['tuck']); q['fL'] = q['fR'] = (.006 * lf, .016 * lf, 48 * ia(6.5, 9.5)); q['ts'] = lerp(q.get('ts', 1.), 1.7, ia(6, 10) - ia(13, n)); return q
    def land(s, t):
        """接 fly 第 0 帧：抬身刹车，伸腿，扑几下，触地下蹲，收翅站稳。"""
        A = s.A; n = A.ld; f = t * n; td = A.td; s.info['land'] = {'touch': round(td / FPS, 3), 'next': 'idle'}; ia = lambda a, b: float(sstep(a, b, f)); W = ('w1', 'w2', 'w3'); r = (td + 1.) / A.beats / A.fly['T']; ph = s.phase(f, A.beats, [(0., min(r, 1.)), (4., 1.2), (td - 4., 1.1), (td + 3., 0.)]); F = shallow(s.flyc(ph % 1), A.lowl * ia(0, td * .45)); q = mixp(F, dict(s.idle(0), open=1.), ia(4, td + 3)); fl = ia(0, 6) - ia(td, td + 7)
        q['pitch'] -= 34 * fl; q['z'] += .014 * (ia(1, 6) - ia(8, td)) - .020 * (ia(td - 1, td + 2.5) - ia(td + 3, td + 9)); q['hz'] -= .004 * fl; q['tuck'] = 1 - ia(3, td - 2); q['tuckp'] = -95 * ia(1, 7); lf = 1 - ia(td - 3, td); q['fL'] = q['fR'] = (-.010 * lf, .014 * lf, -16 * lf); q['ts'] = lerp(q.get('ts', 1.), 1.9, fl); q['tp'] += 16 * fl
        w = mixp({k_: F[k_] for k_ in W}, dict(w1=(-12., -46., 22.), w2=(0., -4., 18.), w3=(0., -4., 24.)), ia(td - 3, td + 2.5)); w = mixp(w, s.FOLD, ia(td + 1, td + 7)); q.update({k_: w[k_] for k_ in W}); q['open'] = 1 - ia(td + 3.5, td + 7); q['lid'] = bump(t, (td + 1) / n, .05); return q
    def table(s): A = s.A; w = A.walk; return dict(idle=(120, 1, s.idle), peck=(A.peck['frames'], 1, s.pecks), **{w['kind']: (w['T'], 1, s.step)}, takeoff=(A.to, 0, s.takeoff), fly=(A.fly['T'], 1, s.flyc), land=(A.ld, 0, s.land))
class DuckMoves(Moves):
    """绿头鸭：水面在 z=0。脚在水下轮流划。"""
    def paddle(s, p, k=1.):
        """p 0–.45 往后蹬（脚蹼张开、竖直），之后收拢脚趾往前收。"""
        a = float(sstep(0, .45, p)) - float(sstep(.45, 1, p)); up = math.sin(math.pi * np.clip((p - .45) / .55, 0, 1)); return (lerp(-.022, .030, a) * k, (.004 + .012 * up) * k, 62 + 24 * a + 46 * up)
    def swim(s, t):
        s.pace['swim'] = .34; c = math.cos(2 * math.pi * t); d = math.sin(4 * math.pi * (t - .05)); return dict(z=.0016 * math.sin(4 * math.pi * t), y=-.0020 * d, pitch=1.6 * math.cos(4 * math.pi * t), roll=2.2 * c, yaw=2.6 * math.sin(2 * math.pi * t), hy=-.0050 * d - .003, hz=.0010 * d, hp=1.5 * d, stab=.85, ty=7 * math.sin(2 * math.pi * (t - .15)), tp=-2 * d, br=wave(t, 1), fL=s.paddle(t % 1), fR=s.paddle((t + .5) % 1), lid=0.)
    def idle(s, t):
        look = saccade(t, [(.08, 24), (.26, 38), (.42, 0), (.58, -28), (.80, 0)], .035); tl = saccade(t, [(.26, 10), (.42, 0), (.58, -9), (.80, 0)], .035); w = float(sstep(.43, .46, t) * sstep(.57, .54, t)); lid = max(bump(t, .10, .022), bump(t, .43, .022), bump(t, .81, .022)); p = lambda o: s.paddle((2 * t + o) % 1, .55)
        return dict(z=.0022 * wave(t, 2), pitch=1.2 * wave(t, 2, .2), roll=1.8 * wave(t, 1), yaw=1.5 * wave(t, 1, .25), hyaw=look, hroll=tl, hp=saccade(t, [(.08, -3), (.26, 5), (.58, -5), (.80, 0)], .035), hz=.0010 * wave(t, 2, -.1), stab=.8, br=wave(t, 3), lid=lid, ty=16 * w * math.sin(2 * math.pi * 14 * t), beak=5 * bump(t, .50, .02) + 5 * bump(t, .55, .02), fL=p(0), fR=p(.5))
    def dive(s, t):
        """倒立觅食：一探头扎下去，尾巴朝天，两脚蹬水稳住，再翻回来甩甩头。"""
        n = 110; f = t * n; ia = lambda a, b: float(sstep(a, b, f)); h = s.p.h; q = s.idle(0); s.info['dive'] = {'under': round(17 / FPS, 3), 'up': round(80 / FPS, 3), 'next': 'idle'}; dn = ia(8, 26) - ia(66, 86); hd = ia(5, 19) - ia(70, 88); pre = ia(0, 6) - ia(6, 13); hold = ia(22, 28) - ia(62, 68); w = math.sin(2 * math.pi * f / 11) * hold; p = 98 * dn + 3 * w
        tb = V3(0, .010, -.012) * dn + V3(0, 0, .004 * pre); n0 = eul(p) @ (h['neck1'] - h['body']) + h['body'] + tb; v = h['head'] - h['neck1']; L = np.linalg.norm(v); L1 = .97 * (np.linalg.norm(h['neck2'] - h['neck1']) + np.linalg.norm(h['head'] - h['neck2'])); a0 = math.atan2(v[2], -v[1]); a = lerp(a0, math.radians(-88 + 5 * w), hd); J = n0 + lerp(L, L1, hd) * V3(0, -math.cos(a), math.sin(a)) + V3(0, .004, .010) * pre
        sh = (ia(86, 89) - ia(100, 106)) * math.sin(2 * math.pi * f / 5.5); q.update(y=tb[1], z=tb[2] + q['z'], pitch=p, roll=4 * w, hp=100 * hd - 6 * pre + 8 * w, J=tuple(J), jw=1., hroll=16 * sh, hyaw=7 * sh + 10 * hold * math.sin(2 * math.pi * f / 23), beak=9 * hold * max(0., math.sin(2 * math.pi * f / 5)), lid=max(hd * .85, bump(t, .84, .03)), tuck=dn, ty=14 * math.sin(2 * math.pi * f / 6) * (hold * .6 + (ia(88, 92) - ia(103, 108))), br=0.)
        k = 1 + .5 * dn; ph = f / 15.; a = s.idle(0); fl = lambda o, z: tuple(lerp(np.array(z), np.array(s.paddle((ph + o) % 1, k)), ia(4, 14) - ia(84, 104))); q['fL'], q['fR'] = fl(0, a['fL']), fl(.5, a['fR']); return q
    def table(s): return dict(swim=(32, 1, s.swim), idle=(120, 1, s.idle), dive=(110, 0, s.dive))

# ================================================================== 五种鸟
class Pigeon(Bird, Look):
    kinds = ('grey', 'white'); BAR = ('#474C62', '#474C62')
    pal = dict(grey=dict(iris='#F2913F', deep='#B84E22', glow='#FFD27A', ring='#4A4458', leg='#EA8078', beak=('#6A6474', '#4B4656', .45, .95), wing=dict(base='#BCC7D9', edge='#A3AFC6', flight='#95A1BA', tip='#474C62', tail='#9AA7BE', tband=('#4C5268', .70, .95), under='#F3F5F9')),
               white=dict(iris='#C9853F', deep='#7A4526', glow='#FFD9A0', ring='#8A6A6A', leg='#F0908A', beak=('#E9B7A6', '#C98F84', .45, .95), wing=dict(base='#FBF7F2', edge='#E9DFDA', flight='#F3EBE5', tip='#C39A80', tk=.7, tail='#FAF6F1', tband=('#D2A88E', .70, .8), under='#FDFAF6')))
    def plume(s, P, kind):
        x, y, z = P.T; n = fbm(P, 40, 3) - .5; hz = z + .014 * n; bel = sstep(.112, .080, z + .02 * n)
        if kind == 'grey':
            c = np.broadcast_to(hexc('#A6B2C8'), P.shape); c = mix(c, hexc('#B9A6C6'), sstep(-.026, -.060, y + .02 * n) * (z < .19) * .85); c = mix(c, hexc('#CBD3E1'), bel * .85); c = mix(c, hexc('#E9EDF4'), sstep(.070, .092, y) * .85); c = mix(c, hexc('#A577C0'), sstep(.156, .176, hz) * .9); c = mix(c, hexc('#58B7A4'), sstep(.176, .194, hz + .008 * n) * .95); return mix(c, hexc('#7988A9'), sstep(.200, .216, hz))
        c = mix(np.broadcast_to(hexc('#FDFAF5'), P.shape), hexc('#EFE6E6'), bel * .6); c = mix(c, hexc('#C79A7E'), blob(P, (0, -.012, .182), (.040, .034, .026), 1.0 * n) * .95); return mix(c, hexc('#CBA48C'), sstep(-.05, .05, 1 - np.linalg.norm((P - V3(.010, -.052, .275)) / V3(.026, .032, .018), axis=1) + 1.0 * n) * .9)
    def beakc(s, uv, kind, low): c = Look.beakc(s, uv, kind, low); return c if low else mix(c, hexc('#FBF8F6'), sstep(.38, .30, uv[:, 0]))
    def fold2(s, c, r, t, kind):
        d = hexc('#474C62' if kind == 'grey' else '#B98468'); k = s.fold['cov'] + .026 * np.cos(2.0 * t)
        for x0, w in ((-.165, .027), (.070, .031)): c = mix(c, d, sstep(w, w * .75, np.abs(r - k - x0)) * sstep(-.97, -.90, t) * sstep(.90, .80, t) * .97)
        return c
    def wing2(s, c, u, v, f, kind):
        d = hexc('#474C62' if kind == 'grey' else '#B98468')
        for x0, w in ((.40, .042), (.68, .050)): c = mix(c, d, sstep(w, w * .75, np.abs(v - x0)) * sstep(.62, .52, u) * .95)
        return c
class Crow(Bird, Look):
    """大嘴乌鸦：额头陡，嘴又厚又长，黑里泛蓝紫光。"""
    id = 'crow'; S = 1.50; faces = 400; low = .95; lowl = 1.
    body = [((0, .012, .136), (.0530, .0880, .0555), -27), ((0, -.036, .152), (.0500, .0470, .0525), -12)]; rump = ((0, .054, .114), (0, .124, .082), .0400, .0165)
    neck = [(0, -.036, .168), (0, -.056, .196), (0, -.060, .222)]; nr = [.0430, .0350, .0310]; H = V3(0, -.067, .2400); hr = (.0355, .0405, .0345); cheek = ((.0140, -.014, -.009), (.0205, .0240, .0190)); bb = ((0, -.0330, -.0050), (.0145, .0165, .0135))
    eye = dict(yaw=47, pitch=10, R=.0168, cap=42); beak = dict(at=(0, -.036, -.0070), L=.0470, W=.0118, H=.0150, h=.0078, hook=.40, droop=-11, bump=.0008, n=6, wk=[(0, 1.), (.4, .84), (.75, .52), (1, .12)], hk=[(0, .96), (.30, 1.0), (.70, .70), (1, .12)])
    tail = dict(at=(0, .102, .0930), d=(0, .93, -.36), L=.122, w0=.019, w1=.041, n=5, shape=.12, arch=.30); hip, ank, foot = V3(.0255, .012, .096), V3(.0275, .032, .049), V3(.0285, .008, .0092); pants = (.0245, .0084); lr = (.0050, .0042); toe = dict(L=.036, back=.022, spread=24, r=.0040)
    fold = dict(a=(-.056, .168), b=(.168, .082), w=.0385, sag=.010, tipx=.012, cov=.58, th=.0050); wing = dict(at=(.032, -.028, .170), arm=[(0, 0), (.080, .022), (.158, -.018), (.222, -.009)], ln=[.108, .114, .128, .132], ang=[92, 85, 64, 32], nf=8, cam=.013, th=.0060, finger=1.65)
    spine = [(0, .050, .118), (0, .008, .136), (0, -.036, .168), (0, -.056, .196), (0, -.061, .2200)]; walk = dict(kind='hop', T=15, stroke=.070, duty=.40, lift=.040, crouch=.016); fly = dict(T=14, up=48, dn=36, bob=.014, pitch=8); peck = dict(n=2, frames=72, hp=48); to, ld, td, beats = 32, 38, 20., 2
    pal = {'': dict(iris='#8E7BD6', deep='#2C2450', glow='#CDBEFF', ring='#6D7090', leg='#565769', claw='#343443', sh=.13, ph=.70, beak=('#686B80', '#4C4E60', .35, .95), wing=dict(base='#525569', edge='#8790B4', ek=.62, flight='#494C61', tip='#3F4155', line='#858EB6', lk=.60, tail='#4A4D62', seam=-.55, under='#666A84'))}
    def plume(s, P, kind): x, y, z = P.T; n = fbm(P, 40, 3) - .5; c = np.broadcast_to(hexc('#505264'), P.shape); c = mix(c, hexc('#555D82'), sstep(.150, .185, z + .02 * n) * .85); c = mix(c, hexc('#6B78A8'), sstep(.06, .30, n) * .65 * (z > .12)); c = mix(c, hexc('#4C4E60'), sstep(.212, .236, z + .012 * n) * .85); return mix(c, hexc('#464758'), sstep(.110, .080, z) * .8)
    def beakc(s, uv, kind, low): c = Look.beakc(s, uv, kind, low); return c if low else mix(c, hexc('#A3ABC8'), sstep(1.50, 1.92, np.abs(uv[:, 1])) * sstep(.04, .16, uv[:, 0]) * sstep(.96, .66, uv[:, 0]) * .80)
class Sparrow(Bird, Look):
    """树麻雀：圆滚滚，栗色头顶，白脸蛋上一点黑，黑下巴。"""
    id = 'sparrow'; S = .455; faces = 420
    body = [((0, .008, .116), (.0610, .0740, .0610), -20), ((0, -.026, .126), (.0590, .0510, .0600), -8)]; rump = ((0, .042, .108), (0, .096, .092), .0420, .0160); kh = .024
    neck = [(0, -.028, .146), (0, -.040, .170), (0, -.044, .192)]; nr = [.0500, .0430, .0380]; H = V3(0, -.050, .2060); hr = (.0425, .0440, .0400); cheek = ((.0190, -.014, -.012), (.0225, .0250, .0205)); bb = ((0, -.0370, -.0080), (.0130, .0140, .0110))
    eye = dict(yaw=44, pitch=6, R=.0182, cap=42); beak = dict(at=(0, -.041, -.0080), L=.0205, W=.0100, H=.0088, h=.0062, hook=.10, droop=-7, bump=.0006, wk=[(0, 1.), (.5, .66), (1, .12)], hk=[(0, 1.), (.5, .62), (1, .10)])
    tail = dict(at=(0, .078, .0980), d=(0, .98, -.12), L=.084, w0=.015, w1=.027, n=4, shape=-.08, arch=.30); hip, ank, foot = V3(.0240, .010, .080), V3(.0255, .026, .040), V3(.0260, .005, .0080); pants = (.0230, .0074); lr = (.0040, .0034); toe = dict(L=.030, back=.018, spread=22, r=.0034)
    fold = dict(a=(-.050, .142), b=(.112, .092), w=.0370, sag=.008, tipx=.013, cov=.62, th=.0050); wing = dict(at=(.036, -.022, .146), arm=[(0, 0), (.062, .018), (.118, -.016), (.160, -.009)], ln=[.088, .090, .096, .096], ang=[92, 85, 64, 34], nf=7, cam=.012, th=.0060, finger=.8)
    spine = [(0, .042, .110), (0, .006, .118), (0, -.028, .146), (0, -.040, .170), (0, -.045, .1880)]; walk = dict(kind='hop', T=10, stroke=.060, duty=.40, lift=.038, crouch=.014); fly = dict(T=6, up=56, dn=42, bob=.010, pitch=8); peck = dict(n=4, frames=64, hp=58); to, ld, td, beats = 20, 26, 11., 2; look = 1.25
    pal = {'': dict(iris='#6B4430', deep='#33201C', glow='#C68A58', ring='#3A2C30', leg='#D9A08C', claw='#7A5648', beak=('#5B4C50', '#40353C', .3, .9), wing=dict(base='#BE8557', core='#6B4636', edge='#EBCDA6', ek=.85, n=11, m=2.4, flight='#8E6448', tip='#6A4A3C', line='#E6C49A', lk=.75, tail='#8B6650', seam=.8, under='#EADFD2', base2='#A97650'))}
    def plume(s, P, kind):
        x, y, z = P.T; ax = np.abs(x); n = fbm(P, 45, 3) - .5; c = np.broadcast_to(hexc('#F4EADC'), P.shape); c = mix(c, hexc('#DCC8B2'), sstep(.012, .050, y + .02 * n) * .5); q = (z - .118) * .8 + (y + .020) * .75 + .012 * n; bk = sstep(.022, .034, q) * (z < .196); c = mix(c, hexc('#B98458'), bk); return mix(c, hexc('#C9A07A'), sstep(.075, .095, y) * .8)
    def marks(s, P, N, c, kind):
        x, y, z = P.T; ax = np.abs(x); h = P - s.H; n = fbm(P, 60, 9) - .5; R = np.linalg.norm(h, axis=1); hd = R < .058; a, b = s.ang(P)
        q = (z - .118) * .8 + (y + .020) * .75; st = sstep(.60, .78, np.sin(ax * 520 + 5 * n) * .5 + .5) * sstep(.036, .050, q) * (z < .184) * (y < .085); c = mix(c, hexc('#5E4034'), st * .85)   # 背上的深色条纹
        W, K, B = hexc('#FBF6EC'), hexc('#3A2F36'), hexc('#A55F40'); cap = np.interp(a, [0, 10, 22, 44, 90, 125, 150, 180], [-5, 0, 8, 15, 10, -4, -20, -24]) + 9 * n
        c = mix(c, W, hd * sstep(-46, -40, b + 14 * n) * (h[:, 1] < .040)); c = mix(c, B, hd * sstep(cap - 1.2, cap + 1.2, b))
        c = mix(c, K, hd * sstep(1.15, .85, np.hypot((a - 88) / 13.5, (b + 15) / 11.5) + 1.0 * n))   # 脸颊黑点
        c = mix(c, K, hd * (a < 40) * sstep(5, 10, a) * sstep(1.12, .9, np.abs(b - np.interp(a, [8, 34], [-11, 1.])) / np.interp(a, [8, 20, 34], [4.6, 3.8, 2.6]) + .6 * n))   # 眼先：从眼角斜着连到喙根，中间断开，不然像戴眼镜
        wd = np.interp(h[:, 2], [-.052, -.040, -.028, -.016, -.006], [.002, .0105, .0135, .0110, .0070]); return mix(c, K, (h[:, 1] < -.012) * sstep(1.10, .94, ax / wd + 1.0 * n) * (h[:, 2] < -.006) * (h[:, 2] > -.050))   # 黑下巴
    def fold2(s, c, r, t, kind):
        q, _, row = scallop(r * 11, t * 2.4); return mix(c, hexc('#FBF3E4'), np.isin(row, (3, 5)) * sstep(.52, .60, q) * (r < s.step(t)) * sstep(.95, .75, t) * .95)   # 两行覆羽的白尖连成翅斑
class Gull(Bird, Look):
    """红嘴鸥（冬羽）：白身子浅灰背，红嘴红脚，眼后一点黑，翼尖黑里带白点。"""
    id = 'gull'; S = 1.22; faces = 430; lowl = .98; web = True
    body = [((0, .016, .130), (.0520, .0920, .0520), -15), ((0, -.040, .140), (.0490, .0500, .0490), -6)]; rump = ((0, .056, .124), (0, .128, .108), .0390, .0165); neck = [(0, -.044, .158), (0, -.062, .184), (0, -.064, .210)]; nr = [.0400, .0320, .0280]; H = V3(0, -.071, .2260); hr = (.0365, .0395, .0352); cheek = ((.0150, -.012, -.009), (.0205, .0235, .0190)); bb = ((0, -.0330, -.0060), (.0110, .0160, .0100))
    eye = dict(yaw=46, pitch=6, R=.0172, cap=42); beak = dict(at=(0, -.037, -.0075), L=.0310, W=.0074, H=.0078, h=.0048, hook=.50, droop=-9, bump=.0006, hk=[(0, 1.), (.4, .84), (.75, .62), (1, .10)]); tail = dict(at=(0, .108, .1090), d=(0, .985, -.17), L=.082, w0=.018, w1=.034, n=5, shape=.04, arch=.30)
    hip, ank, foot = V3(.0245, .014, .092), V3(.0265, .031, .048), V3(.0275, .008, .0085); pants = (.0225, .0074); lr = (.0043, .0036); toe = dict(L=.036, back=.010, spread=29, r=.0034)
    fold = dict(a=(-.060, .160), b=(.205, .112), w=.0360, sag=.012, tipx=.010, cov=.52, th=.0050, wk=[.34, .80, 1., .84, .44, .24, .07]); wing = dict(at=(.031, -.032, .162), arm=[(0, 0), (.092, .026), (.206, -.034), (.318, .018)], ln=[.088, .092, .090, .082], ang=[92, 88, 70, 46], nf=9, cam=.012, th=.0056, finger=.45)
    spine = [(0, .052, .122), (0, .008, .132), (0, -.044, .158), (0, -.062, .184), (0, -.065, .2060)]; walk = dict(kind='walk', T=18, stroke=.066, duty=.62, lift=.022, bob=.006); fly = dict(T=20, up=40, dn=24, bob=.012, pitch=5, fold=.8, ts=1.4); peck = dict(n=2, frames=72, hp=54); to, ld, td, beats = 36, 42, 23., 2
    pal = {'': dict(iris='#7A4B34', deep='#38211E', glow='#E0A066', ring='#4A3A42', leg='#E25A48', claw='#6A2E30', beak=('#E2513F', '#6E2B32', .62, .92), wing=dict(base='#B4C1D6', edge='#A3B1C9', flight='#A9B7CE', tip='#3C3B4C', t0=.80, tail='#FDFCFA', seam=.35, v0=.72, under='#FBFBFD', base2='#B9C5D9', uk=.88))}
    def plume(s, P, kind):
        x, y, z = P.T; n = fbm(P, 40, 3) - .5; c = mix(np.broadcast_to(hexc('#FEFDFA'), P.shape), hexc('#EEEFF5'), sstep(.110, .082, z + .02 * n) * .7); m = sstep(.146, .154, z + .010 * n + .10 * np.clip(y, -.05, .09)) * sstep(-.052, -.040, y + .006 * n) * sstep(.100, .088, y) * (z < .186); return mix(c, hexc('#B4C1D6'), m)
    def marks(s, P, N, c, kind):
        a, b = s.ang(P); hd = np.linalg.norm(P - s.H, axis=1) < .056; n = fbm(P, 60, 4) - .5; c = mix(c, hexc('#BDB7CA'), sstep(1.2, .5, np.hypot((a - 95) / 17, (b - 50) / 32) + .5 * n) * hd * .55); return mix(c, hexc('#625C78'), sstep(1.06, .86, np.hypot((a - 99) / 11.5, (b + 1) / 14.) + .30 * n) * hd * .95)
    def fold2(s, c, r, t, kind):
        for x0, t0 in ((.868, -.35), (.915, .25), (.955, -.1)): c = mix(c, hexc('#FEFDFA'), sstep(1.1, .7, np.hypot((r - x0) / .011, (t - t0) / .42)))
        return mix(c, hexc('#FEFDFA'), sstep(.80, .97, -t) * sstep(.56, .62, r) * sstep(.80, .72, r) * .95)
    def wing2(s, c, u, v, f, kind): W = hexc('#FEFDFA'); K = hexc('#3C3B4C'); c = mix(c, W, sstep(.66, .80, u) * sstep(.92, .84, v) * .95); tip = sstep(.90, .82, 0 * u + 1 - v * 1.0 + .0) * sstep(.70, .78, u); c = mix(c, K, sstep(.74, .80, v) * sstep(.60, .70, u)); c = mix(c, K, sstep(.955, .975, u) * .9); return mix(c, W, sstep(.90, .93, v) * sstep(.62, .55, u) * .9)
class Duck(Bird, Look):
    """绿头鸭（公）：浮在水上，水面 z=0，脚在水下。"""
    id = 'duck'; S = 1.42; faces = 520; web = True; water = True; open = False; vox = .0042; kb = .034; kh = .015
    body = [((0, .012, .040), (.0700, .1080, .0540), 3), ((0, -.056, .046), (.0600, .0540, .0500), -6)]; rump = ((0, .084, .050), (0, .142, .070), .0400, .0165); neck = [(0, -.074, .070), (0, -.094, .104), (0, -.096, .134)]; nr = [.0370, .0270, .0265]; H = V3(0, -.105, .1560); hr = (.0365, .0430, .0355); cheek = ((.0150, -.012, -.008), (.0215, .0260, .0200)); bb = ((0, -.0340, -.0080), (.0140, .0170, .0110))
    eye = dict(yaw=49, pitch=11, R=.0172, cap=42); beak = dict(at=(0, -.038, -.0090), L=.0450, W=.0152, H=.0112, h=.0062, hook=-.20, droop=-14, bump=.0018, n=6, lower=.93, wk=[(0, .74), (.30, .74), (.72, 1.), (.92, .86), (1, .50)], hk=[(0, 1.), (.30, .72), (.70, .46), (1, .28)])
    tail = dict(at=(0, .128, .0740), d=(0, .93, .36), L=.050, w0=.020, w1=.030, n=4, shape=.16, arch=.35); hip, ank, foot = V3(.0330, .036, .014), V3(.0350, .050, -.018), V3(.0360, .038, -.050); pants = (.0200, .0100); lr = (.0048, .0042); toe = dict(L=.040, back=.012, spread=30, r=.0038)
    fold = dict(a=(-.062, .070), b=(.138, .082), w=.0385, sag=-.002, tipx=.016, cov=.56, th=.0040, st=.0020, wr=[0, .10, .30, .55, .80, .93, 1], wk=[.40, .82, 1., .92, .56, .34, .12]); spine = [(0, .070, .050), (0, .010, .048), (0, -.074, .070), (0, -.094, .104), (0, -.097, .1320)]; tuft = dict(spacing=.0085, length=.0200, width=.0130)
    pal = {'': dict(iris='#A8703A', deep='#4A2A1E', glow='#F0BE7C', ring='#1E4F47', leg='#F28C3E', claw='#8A4A28', beak=('#F6CB54', '#EDB23C', .4, .9), wing=dict(base='#C9C0BC', edge='#AFA4A2', flight='#A79B9A', tip='#8A7E82', tail='#F4F0EA', tband=('#5A5060', .92, .0), seam=.5, under='#D8D2CF'))}
    moves = DuckMoves
    def nk(s, P): d = unit(V3(0, -.020, .034)); return (P - V3(0, -.084, .087)) @ d
    def plume(s, P, kind):
        x, y, z = P.T; n = fbm(P, 40, 3) - .5; k = s.nk(P); up = (y < -.030) & (z > .060); c = np.broadcast_to(hexc('#DEDADC'), P.shape); c = mix(c, hexc('#B7ABA6'), sstep(.076, .090, z + .010 * n) * (y > -.05) * .85); c = mix(c, hexc('#94553F'), sstep(-.036, -.052, y + .014 * n)); c = mix(c, hexc('#F1EEEA'), sstep(-.004, -.012, z + .006 * n) * .5); c = mix(c, hexc('#3F3A4C'), sstep(.098, .108, y + .012 * n)); return mix(c, hexc('#2F9474'), sstep(.0030, .0045, k + .003 * n) * up)
    def marks(s, P, N, c, kind):
        x, y, z = P.T; n = fbm(P, 60, 4) - .5; k = s.nk(P); up = (y < -.030) & (z > .056); h = P - s.H; hd = (k > .004) & up; c = mix(c, hexc('#52C2A0'), hd * sstep(.004, .026, h[:, 2] + .012 * n) * .55); c = mix(c, hexc('#2B6E86'), hd * sstep(-.010, -.030, h[:, 2] + .010 * n) * .60); return mix(c, hexc('#FDFBF7'), sstep(.0052, .0040, np.abs(k + .0010 * n)) * up)
    def beakc(s, uv, kind, low): c = Look.beakc(s, uv, kind, low); return c if low else mix(c, hexc('#8A6440'), sstep(1., .7, np.hypot((uv[:, 0] - .965) / .05, (np.abs(uv[:, 1]) - 2) / .8)) * .85)
    def fold2(s, c, r, t, kind):
        d = r - s.fold['cov'] - .135 - .03 * t; lo = sstep(.34, .22, t); W, K, B = hexc('#FDFBF7'), hexc('#3A3646'), hexc('#4C76DC'); m = sstep(.088, .082, np.abs(d)) * lo; c = mix(c, W, m); m = sstep(.068, .062, np.abs(d)) * lo; c = mix(c, K, m); m = sstep(.054, .048, np.abs(d)) * lo; return mix(c, mix(np.broadcast_to(B, c.shape), hexc('#7C6AE0'), sstep(-.5, .2, t)), m)
    def extras(s):
        """雄鸭尾巴上的两绺黑卷毛。"""
        out = []; T = V3(*s.tail['at'])
        for x, k in ((.0065, 1.), (-.0065, .86)): c = T + V3(x, .006, .010); a = np.linspace(-.5, 3.9, 6); R = .0125 * k; pts = [T + V3(x * .8, -.012, .002)] + [c + V3(0, .004 + R * math.sin(q) * (1 - .10 * q), R * (1 - math.cos(q)) * (1 - .06 * q)) for q in a[1:]]; p, _ = tube_part(pts, [.0050, .0054, .0050, .0042, .0032, .0014], 'x_curl', 5, 7, dens=.7, line=.6, ao=1.); p.W = {'tail': np.ones(len(p.V))}; out.append(p)
        return out
    def extrac(s, name, uv, kind): return np.broadcast_to(hexc('#3F3A4C'), (len(uv), 3)) * (1 + .12 * sstep(.3, .9, uv[:, 1:2]))

REG = dict(pigeon=Pigeon, crow=Crow, sparrow=Sparrow, gull=Gull, duck=Duck)
def make(id, ss, OUT, mat, anim=False, cache=None):
    import pickle; A = REG[id](); tag = lambda k: f'_{k}' if k else ''; k0 = A.kinds[0]; mt = [f'M_{id}{tag(k0)}', f'M_{id}_eye{tag(k0)}']; mats = {}; EYE = '#E3DCF0'
    if anim: A, M = pickle.load(open(cache, 'rb'))
    else: parts = assemble(A); parts[0].W = body_weights(A, parts[0].V, parts[0].F); M = Model(id.capitalize(), parts, mt, A.tex, 5)
    for k in A.kinds: t = f'{id}{tag(k)}.png'; anim or paint(A, M, k, str(OUT / 'tex' / t), ss); mats[f'M_{id}{tag(k)}'] = mat(t); mats[f'M_{id}_eye{tag(k)}'] = mat(t, shade=EYE)
    if not anim and cache: x = M.__dict__.pop('tx', None); pickle.dump((A, M), open(cache, 'wb')); M.tx = x
    rig = Rig(id, [(n, p, V3(*h) * A.S, V3(*t) * A.S) for n, p, h, t in joints(A)]); arm = rig.make(); G = copy.copy(M); G.V = M.V * A.S; o = G.build(); attach(o, arm); ps = Pose(A, M); mo = getattr(A, 'moves', Moves)(A, ps); tab = mo.table(); [fn(0) for _, _, fn in tab.values()]; clips = {n: (f, l, lambda t, fn=fn: ps.solve(**fn(t))) for n, (f, l, fn) in tab.items()}; extra = {'clip_info': mo.info}
    if len(A.kinds) > 1: extra['variants'] = {k: [f'M_{id}{tag(k)}', f'M_{id}_eye{tag(k)}'] for k in A.kinds}
    if A.water: extra['waterline'] = 0
    # 动作之间能不能接上：起飞末帧=飞行首帧，落地首帧=飞行首帧，等等
    def gap(a, b): p, q = ps.solve(**a), ps.solve(**b); return max(float(np.abs(np.asarray(p[k].get(c, 0)) - np.asarray(q[k].get(c, 0))).max()) for k in p for c in p[k] if not (k.startswith('wing') and a.get('open', 0) < .01))
    j = {'takeoff→fly': (mo.takeoff(1), mo.flyc(0)), 'fly→land': (mo.flyc(0), mo.land(0)), 'land→idle': (mo.land(1), mo.idle(0)), 'idle→takeoff': (mo.idle(0), mo.takeoff(0)), 'peck→idle': (mo.pecks(0), mo.idle(0))} if A.open else {'dive→idle': (mo.dive(1), mo.idle(0)), 'idle→dive': (mo.idle(0), mo.dive(0))}
    ps.miss = ps.neck = 0; [ps.solve(**fn(i / f)) for n, (f, l, fn) in tab.items() for i in range(f)]; print('接缝', {k: round(gap(*v), 4) for k, v in j.items()}, f'脚够不着 {ps.miss * 1000 * A.S:.1f}mm 脖子够不着 {ps.neck * 1000 * A.S:.1f}mm', '啄食', None if A.water else (mo.pk['p'], round(math.degrees(mo.pk['phi'][1]))))
    return dict(rig=rig, meshes=[(o, G)], clips=clips, mats=mats, pace=mo.pace, collider='none', extra=extra, far=None, pose0='idle', sc=.62 * A.S)
