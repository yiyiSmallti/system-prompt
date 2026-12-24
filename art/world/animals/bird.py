# -*- coding: utf-8 -*-
"""鸽子、乌鸦、麻雀、红嘴鸥、绿头鸭：同一套造法，五份尺寸。
收着的翅膀(fold)和展开的翅膀(wing)是两套网格：平时把展开的缩进肩膀里，起飞落地时两三帧内换过来。"""
import numpy as np, math
from kit import *
from quadruped import fix_wind, unit3, swing
S2 = ('_L', '_R')

# ------------------------------------------------------------------ 尺寸
class Bird:
    """基准是鸽子；别的鸟改数字。单位米，脸朝 -Y，脚底 z=0。"""
    id = 'pigeon'; sc = .62; faces = 430; vox = .0040; web = False; floats = 0.; open = True; kinds = ('grey', 'white')
    body = [((0, .012, .134), (.0560, .0840, .0600), -26), ((0, -.034, .146), (.0525, .0460, .0560), -10)]; rump = ((0, .050, .118), (0, .118, .088), .0440, .0175); kb = .030
    neck = [(0, -.034, .162), (0, -.054, .194), (0, -.056, .226)]; nr = [.0440, .0345, .0300]
    H = V3(0, -.062, .2400); hr = (.0340, .0370, .0335); cheek = ((.0145, -.012, -.007), (.0195, .0225, .0185))
    eye = dict(yaw=57, pitch=9, R=.0150, cap=37); beak = dict(at=(0, -.031, -.0055), L=.0225, W=.0068, H=.0062, h=.0036, hook=.25, droop=-9, bump=.0032)
    tail = dict(at=(0, .098, .0985), d=(0, .955, -.29), L=.108, w0=.017, w1=.036, n=5, shape=.10, arch=.30)
    hip, ank, foot = V3(.0255, .012, .098), V3(.0275, .029, .050), V3(.0285, .006, .0085); pants = (.0215, .0085); lr = (.0042, .0034); toe = dict(L=.033, back=.017, spread=27, r=.0034)
    fold = dict(a=(-.052, .164), b=(.150, .094), w=.0400, sag=.010, tipx=.012, cov=.60, th=.0050)
    wing = dict(at=(.034, -.026, .166), arm=[(0, 0), (.075, .020), (.150, -.022), (.212, .004)], ln=[.105, .108, .118, .128], ang=[92, 84, 62, 14], nf=9, cam=.012, th=.0060)
    spine = [(0, .050, .120), (0, .008, .134), (0, -.034, .162), (0, -.054, .194), (0, -.056, .2210)]; tuft = dict(spacing=.0085, length=.0215, width=.0135)
    # 动作参数
    walk = dict(kind='walk', T=16, stroke=.066, duty=.62, lift=.026, bob=.020); fly = dict(T=9, up=58, dn=40, bob=.010, pitch=8, glide=0.); peck = dict(n=3, frames=72)
    def __init__(s):
        s.E = s.H + V3(0, 0, 0); f = V3(math.sin(math.radians(s.eye['yaw'])) * math.cos(math.radians(s.eye['pitch'])), -math.cos(math.radians(s.eye['yaw'])) * math.cos(math.radians(s.eye['pitch'])), math.sin(math.radians(s.eye['pitch'])))
        t = np.linspace(0, .12, 600); d = s.head(s.H + f * t[:, None]); p = s.H + f * t[np.argmax(d > 0)]; s.en = unit(f); s.ec = p - s.en * s.eye['R'] * math.cos(math.radians(s.eye['cap'])); s.lo = np.min([np.array(c) - np.max(r) * 1.1 for c, r, _ in s.body] + [s.H - .07], 0); q = np.array([s.rump[1], s.H + .07, s.H - .07, s.foot, mirror(s.foot)] + [np.array(c) + np.max(r) * 1.1 for c, r, _ in s.body]); s.hi = q.max(0) + .02; s.lo = np.minimum(q.min(0), s.lo) - .02; s.lo[0] = -s.hi[0]
        s.C, s.cr, s.ct = path(s.spine, [.05] * len(s.spine), 120)
    def head(s, P):
        q = np.c_[np.abs(P[:, 0]), P[:, 1:]]; d = ell(P, s.H, s.hr); c, r = s.cheek; return smin(d, ell(q, s.H + V3(*c), r), .012)
    def __call__(s, P):
        k = s.kb * getattr(s, 'soft', 1.); q = np.c_[np.abs(P[:, 0]), P[:, 1:]]; d = 1e9
        for c, r, a in s.body: e = ell(P, c, r, rot('x', a)); d = e if np.isscalar(d) else smin(d, e, k)
        d = smin(d, cone(P, *s.rump), k); d = smin(d, tube(P, s.neck, s.nr, 9), k); d = smin(d, s.head(P), k * .8)
        return smin(d, cone(q, s.hip, s.ank + V3(0, -.002, .004), *s.pants), k * .55)
    def t(s, P): _, j = cKDTree(s.C).query(P); return s.ct[j], j
    def flow(s, P):
        _, j = s.t(P); T = -np.gradient(s.C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; return T[j] * .8 + np.where((P[:, 1] > s.H[1] - .01)[:, None], V3(0, .6, -.25), V3(0, .2, -.6)) * .6

# ------------------------------------------------------------------ 零件
def beak_parts(A):
    B = A.beak; b0 = A.H + V3(*B['at']); a = math.radians(B['droop']); f = V3(0, -math.cos(a), math.sin(a)); u = V3(0, -math.sin(a), -math.cos(a)) * -1; u = unit(V3(0, 0, 1) - f * f[2]); x = V3(1, 0, 0); L = B['L']; out = []
    wk = B.get('wk', [(0, 1.), (.35, .86), (.7, .55), (1, .16)]); hk = B.get('hk', [(0, 1.), (.4, .80), (.75, .46), (1, .10)]); g = lambda k, t: float(PchipInterpolator(*zip(*k))(t)); n = B.get('n', 5)
    for part, sec, sg in (('beak', [(-1, 0), (-.80, .66), (0, 1.), (.80, .66), (1, 0)], 1), ('beak2', [(-1, 0), (-.62, .8), (.62, .8), (1, 0)], -1)):
        V, UV = [], []; ln = L if sg > 0 else L * B.get('lower', .90)
        for i in range(n):
            t = i / (n - 1); c = b0 + f * (ln * t) - u * (B['hook'] * B['H'] * t ** 3 * (1 if sg > 0 else .8)) + (u * .0002 * sg); w = B['W'] * g(wk, t) * (1 if sg > 0 else .90); h = (B['H'] if sg > 0 else B['h']) * g(hk, t) + (B.get('bump', 0) * math.exp(-((t - .10) / .17) ** 2) if sg > 0 else 0)
            for a_, z in sec: V.append(c + x * w * a_ + u * h * z * sg); UV.append((t, a_ if abs(z) < .01 else z * 2 * (1 if a_ >= 0 else -1)))
        m = len(sec); F = grid_faces(n, m, True) + [tuple(range((n - 1) * m, n * m))]; V = np.array(V); C = np.repeat(np.array([V[i * m:(i + 1) * m].mean(0) for i in range(n)]), m, 0); N = vnormals(V, F); F = F if (N * (V - C)).sum() > 0 else [q[::-1] for q in F]
        p = Part(V, F, part, uvp=UV, W={'head' if sg > 0 else 'beak': np.ones(len(V))}, dens=1.5, line=.6, ao=1.); p.island = np.array([int(min(q) % m == 0 and max(q) % m == m - 1) for q in F]); out.append(p)
    return out
def eye_parts(A):
    R, cap = A.eye['R'], A.eye['cap']; n = A.en; w = unit(np.cross(V3(0, 0, 1), n)); w = w if w[1] > 0 else -w; w = -w; u = unit(np.cross(n, w)); u = u if u[2] > 0 else -u; A.ew, A.eu = w, u; q = math.sin(math.radians(cap + 1)); V, UV = [A.ec + n * R], [(0, 0)]; seg = 14; rings = (cap * .5, cap * .86, cap + 13)
    for a in rings:
        for j in range(seg): t = 2 * math.pi * j / seg; d = n * math.cos(math.radians(a)) + (w * math.cos(t) + u * math.sin(t)) * math.sin(math.radians(a)); V.append(A.ec + d * R); UV.append(((d @ w) / q, (d @ u) / q))
    V = np.array(V); N = (V - A.ec) / R; F = fix_wind(V, [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)] + grid_faces(3, seg, True, 1), N); N = unit3(N * .35 + n * .65); e = Part(V, F, 'eye_L', N, uvp=UV, mat=1, W={'head': np.ones(len(V))}, dens=2.8, ao=1., line=0); r = e.mirrored('eye_R')
    A.lsw = 2 * cap + 6; V, TP, UV = [], [], []; Rl = R * 1.035
    for i in range(5):
        ph = math.radians(cap + 1 + (2 * cap + 26) * i / 4)
        for j in range(7):
            la = math.radians(-(cap + 14) + 2 * (cap + 14) * j / 6)
            for q_, l in ((ph, V), (ph - math.radians(A.lsw), TP)): l.append(A.ec + Rl * (math.cos(la) * (math.cos(q_) * n + math.sin(q_) * u) + math.sin(la) * w))
            UV.append((la / math.radians(cap), i / 4))
    V = np.array(V); N = (V - A.ec) / Rl; l = Part(V, fix_wind(V, grid_faces(5, 7), N), 'lid_L', N, tp=TP, uvp=UV, W={'lid_L': np.ones(len(V))}, dens=1.6, ao=1., line=0); return [e, r, l, l.mirrored('lid_R')]
def tail_part(A):
    T = A.tail; b = V3(*T['at']); d = unit(V3(*T['d'])); u = unit(V3(0, 0, 1) - d * d[2]); n = 2 * T['n'] + 1; V, UV = [], []; rows = (0, .5, 1.)
    for sg in (1, -1):
        for r in rows:
            for j in range(n):
                a = -1 + 2 * j / (n - 1); tip = 1 - T['shape'] * (a * a if T['shape'] > 0 else (1 - abs(a))* -1 * -1) - (.075 if j % 2 == 0 else 0); rr = r * (tip if r == 1 else 1); w = lerp(T['w0'], T['w1'], rr ** .8); V.append(b + d * T['L'] * rr + V3(1, 0, 0) * a * w + u * (-T['arch'] * w * a * a * .6 + sg * (.0016 + .0016 * (1 - r)) * (0 if r == 1 or abs(a) == 1 else 1))); UV.append((a, r if sg > 0 else r + 2))
    V = np.array(V); m = 3 * n; F = grid_faces(3, n) + grid_faces(3, n, off=m); N = np.array([u if i < m else -u for i in range(2 * m)]); F = fix_wind(V, F, N); x = np.array([q[0] for q in UV]); N = unit3(N + np.outer(x * .5, V3(1, 0, 0)) * np.sign(N @ u)[:, None]); return Part(V, F, 'tail', N, uvp=UV, W={'tail': np.ones(len(V))}, island=[int(f[0] >= m) for f in F], dens=1.15, ao=None)
def leg_parts(A):
    t = A.toe; k = t['r'] / .0034; out = []; p, tt = tube_part([A.ank + V3(0, 0, .006 * k), A.ank, lerp(A.ank, A.foot, .55), A.foot], [A.lr[0] * 1.05, A.lr[0] * 1.08, A.lr[1], A.lr[1] * 1.15], 'leg', 5, 4, dens=1.0, line=.7, ao=1.); p.W = {'shin_L': np.ones(len(p.V))}; out.append(p); gz = t['r'] * .86
    F0 = np.array([A.foot[0], A.foot[1], gz]); tips = []
    for a in (-t['spread'], 0, t['spread'], 180):
        L = t['back'] if a == 180 else t['L'] * (1 if a == 0 else .88); d = rot('z', a) @ V3(0, -1, 0); q, tt = tube_part([A.foot + d * .001, F0 + d * L * .42 + V3(0, 0, t['r'] * .18), F0 + d * L * .80, F0 + d * L + V3(0, 0, -gz * .55)], [t['r'] * .95, t['r'], t['r'] * .82, t['r'] * .30], 'toe', 4, 4, dens=.8, line=.6, ao=1.); q.W = {'foot_L': np.ones(len(q.V))}; out.append(q); tips.append(F0 + d * L * .92)
    if A.web:
        for a, b in ((0, 1), (1, 2)):
            m = (tips[a] + tips[b]) / 2 * .90 + F0 * .10; tri = np.array([F0, tips[a], m, tips[b]]); z = V3(0, 0, .0010); V = np.concatenate([tri + z, tri - z]); F = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)]; N = np.array([V3(0, 0, 1)] * 4 + [V3(0, 0, -1)] * 4); q = Part(V, fix_wind(V, F, N), 'web', N, uvp=np.tile([[0, 0], [1, 0], [1, .5], [1, 1]], (2, 1)), W={'foot_L': np.ones(8)}, island=[0, 0, 1, 1], ao=1., line=.4); out.append(q)
    return out + [q.mirrored() for q in out]
def fold_parts(A):
    """收拢的翅膀：长的一层是飞羽，短的一层盖在上面是覆羽，贴着身体。"""
    f = A.fold; a, b = np.array(f['a']), np.array(f['b']); ax = np.linspace(.001, .16, 160); out = []; dirc = unit(b - a); nrm = np.array([dirc[1], -dirc[0]]) * -1
    def surf(Y, Z):
        q = np.stack([np.tile(ax, len(Y)), np.repeat(Y, len(ax)), np.repeat(Z, len(ax))], 1); d = (A(q) < 0).reshape(len(Y), -1); return np.where(d.any(1), ax[d.shape[1] - 1 - np.argmax(d[:, ::-1], 1)], np.nan)
    for name, s1, ns, nt, lift in (('fold', 1., 9, 5, 0.), ('cover', f['cov'], 6, 5, f['th'] * .55)):
        ss = np.linspace(0, 1, ns); tt = np.linspace(-1, 1, nt); S, T = np.meshgrid(ss, tt, indexing='ij'); r = S * s1; wd = f['w'] * np.interp(r, np.linspace(0, 1, 60), ndimage.gaussian_filter1d(np.interp(np.linspace(0, 1, 60), [0, .10, .30, .55, .80, .93, 1], [.30, .74, 1., .92, .58, .34, .10]), 2)); 
        if s1 < 1: wd = wd * np.where(S > .5, np.sqrt(np.clip(1 - ((S - .5) / .5) ** 2 * .97, 0, 1)), 1.) * .985
        c = a + r[..., None] * (b - a); mid = c + nrm * (-f['sag'] * np.sin(np.pi * r) * 1.)[..., None]; Q = mid + nrm * (T * wd)[..., None]; X = surf(Q[..., 0].ravel(), Q[..., 1].ravel()).reshape(S.shape)
        # 身体以外的地方：从身体边缘向翼尖收
        for j in range(nt):
            x = X[:, j]; ok = ~np.isnan(x); xs = np.r_[r[ok, j], 1.001] if ok.any() else np.array([0, 1.001]); ys = np.r_[x[ok], f['tipx']] if ok.any() else np.array([f['tipx']] * 2); X[:, j] = np.interp(r[:, j], xs, ys)
        X = ndimage.gaussian_filter(X, (.7, .5), mode='nearest'); full = np.clip(1 - np.abs(T) ** 2.4, 0, 1) * np.clip(np.sin(np.pi * np.clip(S * .5 / .32, 0, .5)) + 0, 0, 1) * np.clip((1.04 - S) / .3, 0, 1) ** .5; Xo = X + lift * np.clip(full * 2.5, .15, 1) + f['th'] * full - .0012 * (1 - np.clip(full * 4, 0, 1)) * (r < .6)
        V = np.stack([Xo, Q[..., 0], Q[..., 1]], -1).reshape(-1, 3); UV = np.stack([r, T], -1).reshape(-1, 2); F = grid_faces(ns, nt); N = vnormals(V, F); g = N[:, 0].mean() > 0; F = F if g else [q[::-1] for q in F]; N = N if g else -N; isl = [0] * len(F)
        N = unit3(N * .55 + unit3(grad(A, V, .012) + V3(.0, 0, 0)) * .45)
        if s1 == 1.:   # 里侧只做露在身体外的后半截
            k = 4; Vi = V.copy(); Vi[:, 0] = np.maximum(Vi[:, 0] - .0030 - .0025 * full.ravel(), .0008); base = len(V); m = np.array([(i in (ns - 1,)) or j in (0, nt - 1) for i in range(ns) for j in range(nt)]); Vi[m] = V[m]; F2 = [tuple(x + base for x in q[::-1]) for q in F if min(q) // nt >= k]; V = np.r_[V, Vi]; N = np.r_[N, -N]; UV = np.r_[UV, UV + [2, 0]]; F = F + F2; isl += [1] * len(F2); us = np.unique(np.concatenate([list(q) for q in F])); re = np.full(len(V), -1); re[us] = np.arange(len(us)); V, N, UV = V[us], N[us], UV[us]; F = [tuple(re[i] for i in q) for q in F]
        p = Part(V, F, name, N, uvp=UV, W={'fold_L': np.ones(len(V))}, island=isl, dens=1.2, ao=1., line=.8); p.occl = False; out += [p, p.mirrored()]
    return out
def wing_parts(A):
    """展开的翅膀：每根飞羽一列尖、一列缺口。"""
    W = A.wing; at = V3(*W['at']); n = W['nf']; nc = 2 * n + 1; arm = np.array(W['arm'], float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(arm, axis=0), axis=1))]; L /= L[-1]; u = np.linspace(0, 1, nc); Le = np.stack([PchipInterpolator(L, arm[:, i])(u) for i in (0, 1)], 1); ang = np.radians(PchipInterpolator(L, W['ang'])(u)); ln = PchipInterpolator(L, W['ln'])(u); rows = (0, .28, .66, 1.); A.wj = L; V, UV, vv = [], [], []
    for sd in (1, 0):
        for v in (rows if sd else (0, 1.)):
            for i in range(nc):
                notch = i % 2 == 0 and 0 < i < nc - 1; l = ln[i] * (v if v < 1 else (.88 if notch else 1.)); z = W['cam'] * math.sin(math.pi * min(1, u[i] * .9 + .05)) * .6 + W['cam'] * (math.sin(math.pi * v ** .75) if v < 1 else 0) * 1. + (W['th'] * (1 - u[i] * .6) if sd and 0 < v < 1 else 0) * (1 - v * .5)
                V.append(at + V3(Le[i, 0] + math.cos(ang[i]) * l, Le[i, 1] + math.sin(ang[i]) * l, z)); UV.append((u[i] * n, v if sd else v + 2)); vv.append(u[i])
    V = np.array(V); m = 4 * nc; F = grid_faces(4, nc) + grid_faces(2, nc, off=m); N = np.array([V3(0, 0, 1.)] * m + [V3(0, 0, -1.)] * (2 * nc)); F = fix_wind(V, F, N); vv = np.array(vv); a = sstep(L[1] - .10, L[1] + .10, vv); b = sstep(L[2] - .09, L[2] + .09, vv)
    p = Part(V, F, 'wing', N, uvp=UV, W={'wing1_L': 1 - a, 'wing2_L': a * (1 - b), 'wing3_L': a * b}, island=[int(f[0] >= m) for f in F], dens=.95, ao=1., line=.8); p.occl = False; A.wp = [at] + [at + V3(*np.array([np.interp(q, u, Le[:, 0]), np.interp(q, u, Le[:, 1])]), W['cam'] * .6) for q in L[1:]]; return [p, p.mirrored()]

def joints(A):
    s = [V3(*p) for p in A.spine]; hp = V3(0, A.hip[1], A.hip[2]); B = [('root', None, (0, 0, 0), (0, -.05 * A.sc, 0)), ('body', 'root', hp, s[2]), ('breath', 'body', s[1], s[1] + V3(0, -.03, 0) * A.sc), ('neck1', 'body', s[2], s[3]), ('neck2', 'neck1', s[3], s[4]), ('head', 'neck2', s[4], A.H + V3(0, 0, A.hr[2]))]
    b0 = A.H + V3(*A.beak['at']); B.append(('beak', 'head', b0 + V3(0, .006 * A.sc, 0), b0 + V3(0, -A.beak['L'], -.002))); T = V3(*A.tail['at']); B.append(('tail', 'body', T, T + unit(V3(*A.tail['d'])) * A.tail['L'] * .6)); f = A.fold; pv = V3(A.body[0][1][0] * .35, lerp(f['a'][0], f['b'][0], .25), lerp(f['a'][1], f['b'][1], .25))
    for sd, m in (('_L', lambda v: V3(*v)), ('_R', lambda v: mirror(V3(*v)))):
        if A.open: B += [('wing1' + sd, 'body', m(A.wp[0]), m(A.wp[1])), ('wing2' + sd, 'wing1' + sd, m(A.wp[1]), m(A.wp[2])), ('wing3' + sd, 'wing2' + sd, m(A.wp[2]), m(A.wp[3]))]
        B += [('fold' + sd, 'body', m(pv), m(pv + V3(0, .05 * A.sc, 0))), ('thigh' + sd, 'body', m(A.hip), m(A.ank)), ('shin' + sd, 'thigh' + sd, m(A.ank), m(A.foot)), ('foot' + sd, 'shin' + sd, m(A.foot), m(A.foot + V3(0, -A.toe['L'], -A.foot[2] * .5))), ('lid' + sd, 'head', m(A.ec), m(A.ec + A.en * A.eye['R']))]
    return B
def body_weights(A, V, F):
    t, _ = A.t(V); k = [np.interp(i, range(len(A.ct)), A.ct) for i in [cKDTree(A.C).query(V3(*p))[1] for p in A.spine]]; g = lambda c, w: sstep(c - w, c + w, t); a, b, c = g(k[2], .10), g(k[3], .09), g(k[4] - .02, .07); W = {'body': 1 - a, 'neck1': a - b, 'neck2': b - c, 'head': c}; hd = sstep(.006 * A.sc, -.004 * A.sc, A.head(V)) * (np.linalg.norm(V - A.H, axis=1) < max(A.hr) * 1.25); W = {q: w * (1 - hd) + (hd if q == 'head' else 0) for q, w in W.items()}
    q = np.c_[np.abs(V[:, 0]), V[:, 1:]]; d = cone(q, A.hip, A.ank + V3(0, -.002, .004), *A.pants); h = sstep(A.hip[2], A.ank[2], V[:, 2]) * sstep(.012 * A.sc, .001, d)
    for sd, sg in (('_L', 1), ('_R', -1)): e = h * (V[:, 0] * sg > 0) * .95; W = {b_: w * (1 - e) for b_, w in W.items()}; W['thigh' + sd] = e
    T = V3(*A.tail['at']); e = sstep(-.030, .010, (V[:, 1] - T[1]) / A.sc * .62) * .8; W = {b_: w * (1 - e) for b_, w in W.items()}; W['tail'] = e
    e = .55 * np.exp(-((V[:, 1] - A.spine[1][1] + .012 * A.sc) / (.050 * A.sc / .62)) ** 2) * W['body']; W['body'] = W['body'] - e; W['breath'] = e; return limit4(smooth_w(W, F, 3, .5))

def assemble(A, seed=3):
    lo, hi = A.lo, A.hi; V, F = polygonize(A, lo, hi, A.vox); V = project(A, V, 2); n = A.faces; W = [(A.H + V3(0, -.010 * A.sc, 0), max(A.hr) * 1.3, .55)]
    for _ in range(5):
        Q, G = retopo(A, V, F, int(n), W, seed); t = sum(len(q) - 2 for q in G)
        if abs(t / (2 * A.faces) - 1) < .10: break
        n *= (2 * A.faces / t) ** .9
    A.soft = 2.; N = unit3(grad(A, Q, .010 * A.sc)); A.soft = 1.; c = np.array([Q[list(q)].mean(0) for q in G]); hd = A.head(c) < .004 * A.sc; lab = smooth_labels(G, np.where(hd, 2 + (c[:, 1] > A.H[1] + .012 * A.sc), (c[:, 0] > 0).astype(int))); body = Part(Q, G, 'body', N, island=lab, dens=np.where(lab >= 2, 1.5, 1.)); parts = [body] + eye_parts(A) + beak_parts(A) + [tail_part(A)] + leg_parts(A) + fold_parts(A) + (wing_parts(A) if A.open else []) + A.extras(); return parts
Bird.extras = lambda A: []

# ------------------------------------------------------------------ 画法
def scallop(x, y, R=.74):
    """羽片：一行压一行的圆弧。x 顺着羽毛（前压后），y 横向；返回 (离羽缘 0–1, 随机数)。"""
    out = np.full(len(x), 1.); rid = np.zeros(len(x)); done = np.zeros(len(x), bool)
    for dr in (-1, 0, 1):
        r = np.floor(x) + dr; yy = y + .5 * (r % 2); k = np.floor(yy); d = np.hypot((x - r) * .80, yy - k - .5) / R; m = (d < 1) & ~done; out[m] = d[m]; rid[m] = ((np.sin(r[m] * 12.9 + k[m] * 78.2) * 43758.5) % 1); done |= m
    return out, rid
def vane(f, v, line=.055):
    """飞羽：f 是第几根（小数部分横过一根），v 顺着羽毛。返回 (缝线, 羽轴, 一侧明暗)。"""
    g = f % 1; e = np.minimum(g, 1 - g); return sstep(line, line * .35, e), sstep(.045, .02, np.abs(g - .5)) * sstep(.95, .6, v), g - .5
def paint(A, M, kind, path, ss=2):
    if not hasattr(M, 'tx') or M.tx[1] != ss: M.texels(ss)
    S = M.sample(); P, N, uvp, part = S['P'], S['N'], S['uvp'], S['part']; nm = [p.name for p in M.parts]; C = np.zeros((len(P), 3), np.float32); sel = lambda n: np.isin(part, [i for i, x in enumerate(nm) if x == n]); p = A.pal[kind]; b = sel('body')
    bt = M.T[M.PI[M.T[:, 0]] == 0]; hs = np.max(A.hr); tf = Tufts(M.V, bt, A.flow, seed=5, size=lambda q: np.where(np.linalg.norm(q - A.H, axis=1) < hs * 1.25, .62, 1.), **A.tuft); C[b] = tf(P[b], N[b], A.plume(tf.C, kind), under=A.plume(P[b], kind), shade=p.get('sh', .07)); C[b] = A.marks(P[b], N[b], C[b], kind)
    # 眼圈
    for n in ('eye_L', 'eye_R'): m = sel(n); r = np.hypot(*uvp[m].T); C[m] = mix(eye_paint(uvp[m], p['iris'], p['deep'], p['glow'], pw=p.get('pw', .56), ph=p.get('ph', .66)), hexc(p['ring']), sstep(1.00, 1.06, r))
    m = sel('lid_L') | sel('lid_R'); c = A.plume(P[m], kind); la, v = uvp[m].T; th = .20 * (1 - .4 * la ** 2); C[m] = mix(c, hexc(p['ring']), sstep(th + .03, th, v))
    for n in ('beak', 'beak2'): m = sel(n); C[m] = A.beakc(uvp[m], kind, n == 'beak2')
    m = sel('leg'); u = uvp[m][:, 1]; L = hexc(p['leg']); C[m] = mix(np.broadcast_to(L, (m.sum(), 3)), L * .86, sstep(.10, .03, np.abs((u * 6) % 1 - .5)) * .8)
    m = sel('toe'); u = uvp[m][:, 1]; C[m] = mix(mix(np.broadcast_to(L, (m.sum(), 3)), L * .86, sstep(.12, .04, np.abs((u * 5) % 1 - .5)) * .8), hexc(p.get('claw', '#5A4650')), sstep(.86, .92, u)); m = sel('web'); C[m] = L * .93
    m = sel('tail'); C[m] = A.tailc(uvp[m], kind); m = sel('fold') | sel('cover'); cov = sel('cover')[m]; C[m] = A.foldc(uvp[m], cov, kind); m = sel('wing'); C[m] = A.wingc(uvp[m], kind) if m.any() else 0
    for i, q in enumerate(M.parts):
        if q.name.startswith('x_'): m = part == i; C[m] = A.extrac(q.name, uvp[m], kind)
    M.image(C, path); return C

# ------------------------------------------------------------------ 摆姿势
class Pose:
    """一只鸟的姿势用一组参数说清，动作就是参数随时间变。"""
    D = dict(x=0., y=0., z=0., pitch=0., yaw=0., roll=0., hy=0., hz=0., hx=0., hp=0., hyaw=0., hroll=0., beak=0., lid=0., br=0., tp=0., ty=0., ts=1., open=0., w1=(0., 0., 0.), w2=(0., 0., 0.), w3=(0., 0., 0.), wd=None, tuck=0., fL=(0., 0., 0.), fR=(0., 0., 0.), stab=1., tuckp=0., tk=(0., .030, .045), fp=(0., 0.))
    def __init__(s, A, rig, M): s.A, s.rig, s.h, s.k = A, rig, rig.head, A.sc / .62; s.miss = 0; s.neck = 0; s.sole(M)
    def sole(s, M):
        q = np.concatenate([p.V for p in M.parts if p.name in ('toe', 'web') and p.V[:, 0].mean() > 0]) - s.A.foot; a = np.radians(np.linspace(-70, 110, 361)); h = np.array([-(q[:, 1] * math.sin(x) + q[:, 2] * math.cos(x)).min() for x in a]); c = np.r_[0, np.cumsum((h[1:] + h[:-1]) / 2 * np.diff(a))]; s.roll = (np.degrees(a), h, -(c - np.interp(0, a, c)))
    def contact(s, p): a, h, y = s.roll; return float(np.interp(p, a, h)), float(np.interp(p, a, y))
    def solve(s, **kw):
        q = {**s.D, **kw}; A, h, k = s.A, s.h, s.k; P = {}; Rb = eul(q['pitch'], q['roll'], q['yaw']); tb = V3(q['x'], q['y'], q['z']) * k; P['body'] = dict(r=Rb, t=tb); at = lambda p: Rb @ (np.asarray(p, float) - h['body']) + h['body'] + tb
        # 脖子：头的位置和朝向都按世界坐标给，身体怎么动头都稳
        N0, N1, Hj = h['neck1'], h['neck2'], h['head']; tg = lerp(at(Hj), Hj + tb * V3(1, 1, 1), q['stab']) + V3(q['hx'], q['hy'], q['hz']) * k; Rh = eul(q['hp'], q['hroll'], q['hyaw']); a, b = N1 - N0, Hj - N1; root = at(N0); da, db, m = ik2(root, tg, a, b, Rb @ V3(0, -1, .25)); s.neck = max(s.neck, m); u0 = unit(Hj - N0); pe = lambda p, u: p - u * (p @ u); sx = V3(1, 0, 0); hs = Rh[:, 0] * .5 + Rb[:, 0] * .5; R1 = aim(a, sx, da, hs); R2 = aim(b, sx, db, hs); P['neck1'] = dict(r=Rb.T @ R1); P['neck2'] = dict(r=R1.T @ R2); P['head'] = dict(r=R2.T @ Rh); P['beak'] = dict(r=eul(q['beak'])); P['breath'] = dict(s=(1 + .035 * q['br'],) * 3); P['tail'] = dict(r=eul(q['tp'], 0, q['ty']), s=(q['ts'], 1, 1))
        for sd, sg in (('_L', 1), ('_R', -1)):
            c = V3(sg, 1, 1); mr = lambda e: eul(e[0], e[1] * sg, e[2] * sg); th = math.radians(A.lsw) * q['lid']; ax = np.cross(A.eu, A.en); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); R = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K; MX = np.diag([-1., 1, 1]); P['lid' + sd] = dict(r=R if sg > 0 else MX @ R @ MX)
            if A.open: o = min(max(q['open'], 0), 1); P['wing1' + sd] = dict(r=mr(q['w1']), s=max(o, .012)); P['wing2' + sd] = dict(r=mr(q['w2'])); P['wing3' + sd] = dict(r=mr(q['w3'])); P['fold' + sd] = dict(s=max(1 - sstep(.25, .75, o), .012))
            else: P['fold' + sd] = dict(r=mr(q['w1']))
            f = q['f' + sd[1]]; tk = min(max(q['tuck'], 0), 1); pt = f[2]; hh, yy = s.contact(pt); F0 = A.foot * c; g = F0 * V3(1, 1, 0) + V3(0, f[0] * k + yy, f[1] * k + hh); y = V3(*q['tk']) * k; bd = at(F0 + V3(y[0] * sg, y[1], y[2])); T = lerp(g, bd, tk); pb = lerp(pt, q['pitch'] + 62 + q['tuckp'], tk)
            H0, K0 = h['thigh' + sd], h['shin' + sd]; a, b = K0 - H0, F0 - K0; Hp = at(H0); da, db, m = ik2(Hp, T, a, b, unit(V3(0, 1, .15))); s.miss = max(s.miss, m if tk < .02 and f[1] < 1e-5 else 0); u = unit(T - Hp); sx = Rb[:, 0]; R1 = aim(a, sx * 0 + V3(1, 0, 0), da, sx); R2 = aim(b, V3(1, 0, 0), db, sx); Rf = lerp(0, 1, 1) * eul(pb, 0, q['yaw'] * 0); P['thigh' + sd] = dict(r=Rb.T @ R1); P['shin' + sd] = dict(r=R1.T @ R2); P['foot' + sd] = dict(r=R2.T @ Rf)
        return P
def saccade(t, keys, w=.022):
    """鸟转头是一顿一顿的：在每个时刻快速换到新角度。keys=[(时刻, 值)…]，循环。"""
    v = keys[-1][1]
    for a, b in keys: v = lerp(v, b, float(sstep(a, a + w, t)))
    return v
def mixp(a, b, t):
    out = {}
    for k in set(a) | set(b):
        x, y = a.get(k, Pose.D[k]), b.get(k, Pose.D[k]); out[k] = tuple(lerp(np.array(x, float), np.array(y, float), t)) if isinstance(Pose.D[k], tuple) else lerp(x, y, t)
    return out
class Moves:
    def __init__(s, A, ps): s.A, s.p = A, ps; s.pace = {}; s.info = {}
    # ---- 站着
    def idle(s, t):
        look = saccade(t, [(.08, 22), (.22, 34), (.36, -6), (.50, -30), (.66, -14), (.82, 0)]); tl = saccade(t, [(.22, 9), (.36, 0), (.66, -10), (.82, 0)]); nod = saccade(t, [(.08, -5), (.22, 4), (.50, -4), (.66, 6), (.82, 0)]); lid = max(bump(t, .24, .020), bump(t, .52, .020), bump(t, .84, .020), bump(t, .88, .018)); fl = bump(t, .40, .02) + bump(t, .44, .02)
        return dict(z=-.0016 + .0012 * wave(t, 3), roll=1.6 * wave(t, 1), x=.0020 * wave(t, 1), hyaw=look, hroll=tl, hp=nod, hz=.0015 * wave(t, 3, -.1), br=wave(t, 3), lid=lid, tp=-5 * fl, stab=.7)
    def peck(s, t):
        """点头啄食：身子前倾，喙尖碰到地面。"""
        A = s.A; n = A.peck['n']; T0, T1 = .12, .88; on = float(sstep(0, T0, t) * sstep(1, T1, t)); q = np.clip((t - T0) / (T1 - T0), 0, 1) * n; f = q % 1; d = float(sstep(.10, .34, f) * sstep(.62, .40, f)) if 0 < q < n else 0.; d = on * (.62 + .38 * d); r = s.reach(d); r.update(beak=16 * on * float(sstep(.16, .28, f) * sstep(.46, .36, f)), br=wave(t, 3), lid=bump(t, .06, .03) + bump(t, .94, .03), hyaw=on * (1 - d) * 14 * (1 if int(q) % 2 else -1), tp=-6 * on * d); return r
    def reach(s, d):
        """d=0 站着，d=1 喙尖着地；身体前倾多少由脖子够不够得着决定。"""
        if d < 1e-4: return dict(z=-.0016, stab=.7)
        A = s.A; k = s.p.k; h = s.p.h; hp = 62 * d; tip0 = A.H + V3(*A.beak['at']) + V3(0, -A.beak['L'] * math.cos(math.radians(A.beak['droop'])), A.beak['L'] * math.sin(math.radians(A.beak['droop']))); Rh = eul(hp); goal = V3(0, A.foot[1] - A.toe['L'] - A.pk_y, .0012); j1 = goal - Rh @ (tip0 - h['head']); j0 = h['head'] + V3(0, 0, -.0016 * k); w = sstep(0, 1, d); J = j0 * (1 - w) + j1 * w; J[1] -= .020 * k * math.sin(math.pi * d) ; a, b = h['neck2'] - h['neck1'], h['head'] - h['neck2']; Lm = (np.linalg.norm(a) + np.linalg.norm(b)) * .955
        for p in np.arange(0, 76, .5):
            Rb = eul(p); tb = V3(0, .010 * p / 50, -.016 * p / 50 - .0016) * k
            if np.linalg.norm(J - (Rb @ (h['neck1'] - h['body']) + h['body'] + tb)) <= Lm: break
        e = J - (h['head'] + tb); return dict(y=tb[1] / k, z=tb[2] / k, pitch=p, hp=hp, hy=e[1] / k, hz=e[2] / k, stab=1.)
    # ---- 走、跳
    def step(s, t):
        w = s.A.walk; return s.walkc(t) if w['kind'] == 'walk' else s.hopc(t)
    def walkc(s, t):
        w = s.A.walk; T = w['T'] / FPS; s.pace['walk'] = w['stroke'] * s.p.k / (w['duty'] * T); f = {}
        for i, sd in enumerate('LR'): y, z, p, gd = swing((t - .5 * i) % 1, w['duty'], w['stroke'], w['lift'], roll=.40, toe=46, fold=70, land=-10, over=.7); f['f' + sd] = (y, z, p)
        # 头：停在原地等身体跟上，再猛地往前一伸
        hold = .60; v = w['stroke'] / w['duty'] * .5; q = (2 * t + .10) % 1; b = (q / hold - .5) * v * hold if q < hold else (.5 - float(sstep(0, 1, (q - hold) / (1 - hold)))) * v * hold; amp = min(1., w['bob'] / max(v * hold / 2, 1e-6)); c = math.cos(4 * math.pi * (t - .05)); sd = math.cos(2 * math.pi * (t - .30))
        return dict(z=-.0065 + .0022 * c, x=.0042 * sd, roll=3.2 * sd, yaw=2.5 * math.cos(2 * math.pi * t), hy=b * amp - .004, hz=-.0016, stab=1., br=0, tp=2.5 * c, **f)
    def hopc(s, t):
        """双脚并跳：蹲、蹬、腾空、落地。"""
        w = s.A.walk; T = w['T'] / FPS; du = w['duty']; s.pace['hop'] = w['stroke'] * s.p.k / (du * T); u = (t + du * .5) % 1; f = {}
        for i, sd in enumerate('LR'): y, z, p, gd = swing((u - .035 * i) % 1, du, w['stroke'], w['lift'] * .35, roll=.42, toe=52, fold=64, land=-6, over=.55); f['f' + sd] = (y, z, p)
        a = np.clip((u - du) / (1 - du), 0, 1); air = 4 * a * (1 - a) if u > du else 0.; g = math.sin(math.pi * np.clip(u / du, 0, 1)) if u < du else 0.; z = w['lift'] * air - w['crouch'] * g; c = math.cos(2 * math.pi * (u - du * .5)); f['fL'] = (f['fL'][0], f['fL'][1] + w['lift'] * air * .75, f['fL'][2]); f['fR'] = (f['fR'][0], f['fR'][1] + w['lift'] * air * .75, f['fR'][2])
        return dict(z=z - .002, pitch=9 * c - 3, hy=-.004 + .003 * c, hz=.10 * (-z), stab=.75, tp=-10 * c + 4, **f)
    # ---- 飞
    def flyc(s, t):
        """第 0 帧翅膀在最高处。下拍展开发力，上拍收腕。"""
        F = s.A.fly; g = F['glide']; c = math.cos(2 * math.pi * t); v = -math.sin(2 * math.pi * t); up = float(sstep(-.1, 1, -v)) * 0 + max(0., -(-math.sin(2 * math.pi * t)) * -1) if False else max(0., -math.sin(2 * math.pi * t)); dn = max(0., math.sin(2 * math.pi * t)); a = (F['up'] - F['dn']) / 2 + (F['up'] + F['dn']) / 2 * c; lag = math.cos(2 * math.pi * (t - .10)); lag2 = math.cos(2 * math.pi * (t - .19))
        return dict(z=F['bob'] * math.cos(2 * math.pi * (t - .62)), pitch=F['pitch'] + 2.5 * math.cos(2 * math.pi * (t - .5)), open=1., w1=(9 * dn - 12 * up, -a, -8 * dn + 14 * up), w2=(4 * dn - 6 * up, -(lag - c) * 16 - 7 * up, 22 * up - 3), w3=(6 * dn - 14 * up, -(lag2 - lag) * 26 + 16 * up, 34 * up - 5), tuck=1., hy=-.010, hz=-.012 + F.get('hz', 0), hp=2, stab=.35, tp=-F['pitch'] * .5 + 3 * v, ts=F.get('ts', 1.25), br=0)
    FOLD = dict(open=.0, w1=(-10., 34., 74.), w2=(0., 6., -58.), w3=(0., 0., 66.))
    def takeoff(s, t):
        """蹲、展翅、蹬地，两下大拍，收腿，接 fly 第 0 帧。"""
        A = s.A; n = A.to; f = t * n; s.info['takeoff'] = {'leave': round(9 / FPS, 3), 'next': 'fly'}; ia = lambda a, b: float(sstep(a, b, f)); cr = ia(0, 5) - ia(5.5, 8.5); st = s.idle(0); base = mixp(st, dict(z=-.026, pitch=-6, hz=-.012, hy=-.010, hp=-4, stab=.8, tp=8), cr); air = ia(7.5, 11); ph = max(0., (f - 7.) / (n - 7.)) * A.beats; F = s.flyc(ph % 1 if f > 7 else 0.); F['w1'] = (F['w1'][0], F['w1'][1] * 1.12, F['w1'][2]); F.update(tuck=0.); q = mixp(base, F, ia(6, n - 3)); op = ia(3.5, 7.); W0 = s.FOLD; raise_ = dict(w1=(-14., -F0(A), 18.), w2=(0., -6., 14.), w3=(0., -8., 18.)); w = mixp({**W0}, raise_, ia(3.5, 7.)); w = mixp(w, {k_: F[k_] for k_ in ('w1', 'w2', 'w3')}, ia(6.5, 8.5)); q.update({k_: w[k_] for k_ in ('w1', 'w2', 'w3')}); q['open'] = op
        q['z'] = q['z'] + .020 * (ia(6, 9) - ia(11, n)); q['pitch'] = q['pitch'] - 26 * (ia(5, 9) - ia(10, n - 1)); q['hz'] = q.get('hz', 0) + .006 * (ia(6, 9) - ia(11, n)); q['tuck'] = ia(9, n - 5); lf = ia(8.6, 11) * (1 - q['tuck']); q['fL'] = q['fR'] = (.006 * lf, .016 * lf + .0, 48 * (ia(6.5, 9.5))); q['ts'] = lerp(q.get('ts', 1.), 1.7, ia(6, 10) - ia(13, n)); return q
    def land(s, t):
        """接 fly 第 0 帧：抬身刹车，伸腿，扑两下，触地下蹲，收翅站稳。"""
        A = s.A; n = A.ld; f = t * n; td = 11.; s.info['land'] = {'touch': round(td / FPS, 3), 'next': 'idle'}; ia = lambda a, b: float(sstep(a, b, f)); ph = min(f / td, 1.) * A.beats; F = s.flyc(ph % 1 if ph < A.beats else 0.); st = s.idle(0); q = mixp(F, dict(st, open=1.), ia(4, td + 3)); fl = ia(0, 6) - ia(td, td + 7); q['pitch'] = q.get('pitch', 0) - 34 * fl; q['z'] = q.get('z', 0) + .014 * (ia(1, 6) - ia(8, td)) - .020 * (ia(td - 1, td + 2.5) - ia(td + 3, td + 9)); q['hz'] = q.get('hz', 0) - .004 * fl; q['tuck'] = 1 - ia(3, td - 2); q['tuckp'] = -40 * ia(1, 7); lf = 1 - ia(td - 3, td); q['fL'] = q['fR'] = (-.010 * lf, .014 * lf, -16 * lf); q['ts'] = lerp(q.get('ts', 1.), 1.9, fl); q['tp'] = q.get('tp', 0) + 16 * fl
        cl = ia(td + 1, td + 6); w = mixp({k_: F[k_] for k_ in ('w1', 'w2', 'w3')}, dict(w1=(-12., -46., 22.), w2=(0., -4., 18.), w3=(0., -4., 24.)), ia(td - 2, td + 1)); w = mixp(w, s.FOLD, cl); q.update({k_: w[k_] for k_ in ('w1', 'w2', 'w3')}); q['open'] = 1 - ia(td + 3, td + 6.5); q['lid'] = bump(t, (td + 1) / n, .05); q['roll'] = q.get('roll', 0) * 1.; return q
    def table(s):
        A = s.A; w = A.walk; k = 'walk' if w['kind'] == 'walk' else 'hop'; return dict(idle=(120, 1, s.idle), peck=(A.peck['frames'], 1, s.peck), **{k: (w['T'], 1, s.step)}, takeoff=(A.to, 0, s.takeoff), fly=(A.fly['T'], 1, s.flyc), land=(A.ld, 0, s.land))
F0 = lambda A: A.fly['up'] * 1.05
Bird.pk_y = .012; Bird.to = 24; Bird.ld = 24; Bird.beats = 2

# ------------------------------------------------------------------ 各种鸟的颜色
class Pigeon(Bird):
    pal = dict(grey=dict(iris='#F2913F', deep='#B84E22', glow='#FFD27A', ring='#4A4458', leg='#EA8078'), white=dict(iris='#C9853F', deep='#7A4526', glow='#FFD9A0', ring='#8A6A6A', leg='#F0908A'))
    def plume(s, P, kind):
        x, y, z = P.T; n = fbm(P, 40, 3) - .5; hz = z + .020 * n; hd = sstep(.196, .214, hz); nk = sstep(.158, .180, hz) * (1 - sstep(.206, .222, hz)) * (y < .02); bel = sstep(.112, .080, z + .02 * n)
        if kind == 'grey':
            c = np.broadcast_to(hexc('#A3B0C6'), P.shape); c = mix(c, hexc('#B9A8C4'), sstep(-.030, -.062, y + .02 * n) * (z < .19) * .8); c = mix(c, hexc('#C6CEDD'), bel * .8); c = mix(c, hexc('#E9EDF4'), sstep(.060, .080, y) * sstep(.135, .118, z) * 0 + sstep(.070, .092, y) * .85)
            g = sstep(.158, .180, hz); c = mix(c, hexc('#A878BE'), nk * .95 * sstep(.194, .176, hz + .02 * n)); c = mix(c, hexc('#4FB49A'), nk * sstep(.180, .196, hz + .03 * n) * .95); return mix(c, hexc('#7886A6'), hd)
        W = hexc('#FDFAF5'); c = mix(np.broadcast_to(W, P.shape), hexc('#EFE6E6'), bel * .6); m = sstep(-.06, .06, 1 - np.linalg.norm((P - V3(.0, -.028, .176)) / V3(.050, .036, .030), axis=1) + 1.1 * n); c = mix(c, hexc('#C08E70'), m * .95); return mix(c, hexc('#CBA48C'), sstep(-.05, .05, 1 - np.linalg.norm((P - V3(.012, -.050, .272)) / V3(.024, .030, .018), axis=1) + 1.1 * n) * .9)
    def marks(s, P, N, c, kind): return c
    def beakc(s, uv, kind, low):
        t = uv[:, 0]; c = np.broadcast_to(hexc('#6A6474' if kind == 'grey' else '#E9B7A6'), (len(t), 3)); c = mix(c, hexc('#4B4656' if kind == 'grey' else '#C98F84'), sstep(.45, .95, t)); return c if low else mix(c, hexc('#FBF8F6'), sstep(.36, .28, t))
    def tailc(s, uv, kind):
        a, r = uv[:, 0], uv[:, 1] % 2; e, sh, g = vane((a + 1) * 2.5 + .0, r); c = np.broadcast_to(hexc('#9AA7BE' if kind == 'grey' else '#FAF6F1'), (len(a), 3)); c = mix(c, hexc('#4C5268' if kind == 'grey' else '#D9B49C'), sstep(.70, .76, r) * (.95 if kind == 'grey' else .8)); return mix(c, c * .72, e * sstep(.15, .4, r) * .8)
    def foldc(s, uv, cov, kind):
        r, t = uv[:, 0] % 2, uv[:, 1]; b = hexc('#BCC7D9' if kind == 'grey' else '#FBF7F2'); d = hexc('#474C62' if kind == 'grey' else '#B98468'); c = np.broadcast_to(b, (len(r), 3)); q, rid = scallop(r * 15, t * 3.2); c = mix(c, b * .86, sstep(.80, 1., q) * .75 * (r < .66)); c = mix(c, b * 1.05, (rid > .6) * (r < .6) * .4)
        e, sh, g = vane((t + 1) * 2.6 + r * .9, r); fl = sstep(.60, .66, r); c = mix(c, hexc('#8D99B2' if kind == 'grey' else '#F3EBE5'), fl * .9); c = mix(c, c * .68, e * fl * .85); c = mix(c, d, sstep(.84, .90, r) * .85 * (1 if kind == 'grey' else .6))
        for x0, w in ((.455, .034), (.600, .040)): c = mix(c, d, sstep(w, w * .7, np.abs(r - x0 - .055 * t * t + .03 * t)) * (t > -.86) * .97)
        return c
    def wingc(s, uv, kind):
        f, v = uv[:, 0], uv[:, 1]; un = v >= 1.5; v = v % 2; n = s.wing['nf']; u = f / n; b = hexc('#BCC7D9' if kind == 'grey' else '#FBF7F2'); d = hexc('#474C62' if kind == 'grey' else '#B98468'); c = np.broadcast_to(b, (len(f), 3)); e, sh, g = vane(f, v); fl = sstep(.44, .48, v); q, rid = scallop(v * 9, f * 1.3); c = mix(c, b * .87, sstep(.8, 1, q) * (1 - fl) * .7)
        c = mix(c, hexc('#94A0B8' if kind == 'grey' else '#F1E8E2'), fl * sstep(.35, .7, u) * .9); c = mix(c, d, sstep(.80, .88, v) * sstep(.25, .5, u) * .8); arm = sstep(.62, .52, u)
        for x0, w in ((.40, .045), (.66, .055)): c = mix(c, d, sstep(w, w * .7, np.abs(v - x0)) * arm * .95)
        c = mix(c, c * .70, e * fl * .85); c = mix(c, c * 1.06, sh * fl * .5); return mix(c, hexc('#F3F5F9' if kind == 'grey' else '#FDFAF6'), un * .72)

REG = dict(pigeon=Pigeon)
def make(id, ss, OUT, mat, anim=False, cache=None):
    import pickle; A = REG[id]() ; pk = cache; EYE = '#E3DCF0'; k0 = A.kinds[0]; tag = lambda k: f'_{k}' if len(A.kinds) > 1 else ''; mt = [f'M_{id}{tag(k0)}', f'M_{id}_eye{tag(k0)}']; mats = {}
    if anim: A, M = pickle.load(open(pk, 'rb'))
    else: parts = assemble(A); parts[0].W = body_weights(A, parts[0].V, parts[0].F); M = Model(id.capitalize(), parts, mt, A.tex if hasattr(A, 'tex') else 512, 5)
    rig = Rig(id, joints(A)); arm = rig.make()
    for k in A.kinds: t = f'{id}{tag(k)}.png'; anim or paint(A, M, k, str(OUT / 'tex' / t), ss); mats[f'M_{id}{tag(k)}'] = mat(t); mats[f'M_{id}_eye{tag(k)}'] = mat(t, shade=EYE)
    if not anim and pk: x = M.__dict__.pop('tx', None); pickle.dump((A, M), open(pk, 'wb')); M.tx = x
    o = M.build(); attach(o, arm); ps = Pose(A, rig, M); mo = A.moves(ps) if hasattr(A, 'moves') else Moves(A, ps); clips = {n: (f, l, lambda t, fn=fn: ps.solve(**fn(t))) for n, (f, l, fn) in mo.table().items()}; tab = mo.table(); [fn(0) for _, _, fn in tab.values()]; extra = {'clip_info': mo.info}
    if len(A.kinds) > 1: extra['variants'] = {k: [f'M_{id}{tag(k)}', f'M_{id}_eye{tag(k)}'] for k in A.kinds}
    return dict(rig=rig, meshes=[(o, M)], clips=clips, mats=mats, pace=mo.pace, collider='none', extra=extra, far=None, pose0='idle', sc=A.sc, ps=ps)
