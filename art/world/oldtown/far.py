"""远看用的简模：楼体、屋顶、真实位置的窗和招牌归并成片，地面分区一色，地标和摊位单独概括。"""
import math
import numpy as np
from PIL import Image
import plan as PL, mat, market
from geo import Geo, Strip, Pal
from terrain import frame
from tex_trim import PALETTE, PNAMES
from mat import W, D, R, G, P, L, WN
from houses import surf

H0, H1, H2 = PL.H0, PL.H1, PL.H2


class Img:
    def __init__(s, d): s.d, s.c = d, {}
    def __call__(s, n):
        if n not in s.c: s.c[n] = np.asarray(Image.open(f'{s.d}/{n}.png').convert('RGB'), float)
        return s.c[n]


def palette_of(rgb):
    c = np.array([[int(PALETTE[n][i:i + 2], 16) for i in (1, 3, 5)] for n in PNAMES], float); return Pal('M_OT_Paint', int(((c - rgb) ** 2).sum(1).argmin()))


def avg(im, S): h = im.shape[0]; return im[int((1 - S.v1) * h):max(int((1 - S.v0) * h), int((1 - S.v1) * h) + 1)].reshape(-1, 3).mean(0)


def course(im, S):
    """屋瓦条带里亮度最接近平均的一行，拉成整面坡。"""
    h = im.shape[0]; a, b = int((1 - S.v1) * h) + 2, int((1 - S.v0) * h) - 2; r = im[a:b].mean(1); k = a + int(np.abs(r - r.mean(0)).sum(1).argmin()); v = 1 - (k + .5) / h; return Strip(S.mat, v, v, S.h, S.ulen, False)


def groups(a, mi, tags, amin):
    """把某材质的四边形按 (楼, 朝向, 高度) 归并成大块：[(四角, uv, rnd)]"""
    V, F = a['V'], a['F']; k = np.nonzero((a['MI'] == mi) & (a['OB'] == 0))[0]; o = []; i = 0
    while i < len(k) - 1:
        A, B = k[i], k[i + 1]
        if B == A + 1 and F[A, 0] == F[B, 0] and F[A, 2] == F[B, 1]: p = V[[F[A, 0], F[A, 1], F[A, 2], F[B, 2]]]; o.append((p, np.array([a['UV'][A][0], a['UV'][A][1], a['UV'][A][2], a['UV'][B][2]]), float(a['RN'][A]), int(a['TG'][A]))); i += 2
        else: i += 1
    return [q for q in o if np.linalg.norm(np.cross(q[0][1] - q[0][0], q[0][3] - q[0][0])) > amin]


def merge(Q, gap=.42):
    """同一栋、同一面、同一层里挨着的窗合成一块。"""
    B = {}
    for p, uv, r, t in Q:
        n = np.cross(p[1] - p[0], p[3] - p[0]); n /= np.linalg.norm(n); u = np.array([-n[1], n[0], 0]); u /= max(np.linalg.norm(u), 1e-9); s = p @ u; B.setdefault((t, *np.round(n * 10).astype(int), round(float(p[0] @ n) / .5), round(float(p[:, 2].min()) / .5), round(float(p[:, 2].max()) / .5)), []).append([s.min(), s.max(), p[:, 2].min(), p[:, 2].max(), float((p @ n).max()), n, u, uv, r])
    o = []
    for L_ in B.values():
        L_.sort(key=lambda q: q[0]); c = None
        for q in L_:
            if c is not None and q[0] - c[1] < gap: c[1] = max(c[1], q[1]); c[2] = min(c[2], q[2]); c[3] = max(c[3], q[3]); c[4] = max(c[4], q[4]); c[8] = max(c[8], q[8])
            else: c = list(q); o.append(c)
    return o


def ribbon(path, step, off): n = max(2, int(math.ceil(path.len / step))); X = [path.at(s) for s in np.linspace(0, path.len, n + 1)]; c = np.array([x[0] for x in X]); t = np.array([x[1] for x in X]); return c + np.stack([-t[:, 1], t[:, 0]], 1) * off


def ground(g, im):
    from terrain import Net
    C = {k: palette_of(avg(im('ground'), G(k))) for k in ('street', 'plaza', 'slab', 'soil', 'step')}; can = np.vstack([ribbon(PL.CANAL, 9, 1.5), ribbon(PL.CANAL, 9, -1.5)[::-1]]); mn = np.vstack([ribbon(PL.MAIN, 8, 2.8), ribbon(PL.MAIN, 8, -2.8)[::-1]]); N = Net(); N.line([(-73, -73), (73, -73), (73, 73), (-73, 73)], True); N.line(PL.HILL, True); N.line(PL.TOP, True); N.line(can, True); N.line(mn, True); N.line(PL.PLAZA[::3], True); v, f = N.mesh(); c = v[f].mean(1); hill, top, wat, pz, st = (PL.inside(q, c) for q in (PL.HILL, PL.TOP, can, PL.PLAZA[::3], mn))
    for m, h, S in ((top, H2, C['soil']), (hill & ~top, H1, C['slab']), (~hill & wat, None, None), (~hill & ~wat & pz, H0, C['plaza']), (~hill & ~wat & ~pz & st, H0, C['street']), (~hill & ~wat & ~pz & ~st, H0, C['slab'])):
        if m.any(): q = f[m]; Z = PL.WATER if h is None else h; S = S or C['slab']; g.add(np.column_stack([v, np.full(len(v), Z)]), q, np.full((len(q), 3, 2), .5) if h is None else S.uv(np.zeros((len(q), 3)), np.full((len(q), 3), .5), 1., 1., g.rng), 'M_OT_Water' if h is None else S.mat, ao=.95)
    for sd in (1, -1):
        e = ribbon(PL.CANAL, 9, 1.5 * sd)[::sd]
        for a, b in zip(e[:-1], e[1:]):
            m = (a + b) / 2
            if not PL.inside(PL.HILL, m[None])[0]: g.quad((*a, PL.WATER), (*b, PL.WATER), (*b, H0), (*a, H0), W('rubble'), ao=(.7, .7, 1, 1))
    for poly, z0, z1 in ((PL.HILL, H0, H1), (PL.TOP, H1, H2)):
        q = np.asarray(poly, float); q = q if (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() > 0 else q[::-1]; q = q[[np.linalg.norm(q[i] - q[i - 1]) > .6 for i in range(len(q))]]
        for a, b in zip(q, np.roll(q, -1, 0)):
            n = np.array([(b - a)[1], -(b - a)[0]]); n = n / max(np.linalg.norm(n), 1e-9); o = (a + b) / 2 + n * .4; lo = H1 if z0 > 1 and PL.inside(PL.HILL, o[None])[0] else H0
            g.quad((*a, lo), (*b, lo), (*b, z1 + .85), (*a, z1 + .85), W('rubble'), ao=(.78, .78, 1, 1)); g.quad((*b, z1 - .1), (*a, z1 - .1), (*a, z1 + .85), (*b, z1 + .85), W('ashlar'), ao=.9)
    for a, b, w, z0, z1 in PL.STAIRS.values():
        with g.at(m=frame(a, np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a), 0)): ln = float(np.linalg.norm(b - a)); h = w / 2 + .2; g.quad((-h, 0, z0 + .1), (h, 0, z0 + .1), (h, ln, z1 + .1), (-h, ln, z1 + .1), C['step']); [g.quad(*(q if s > 0 else q[::-1]), W('ashlar'), ao=.85) for s in (-1, 1) for q in [[(s * h, 0, z0 - .1), (s * h, ln, z0 - .1), (s * h, ln, z1 + .3), (s * h, 0, z0 + .3)]]]


def houses(g, I, im):
    for i in I['info']:
        st = i['st']; w, d, H, zr, ro = i['w'], i['d'], i['H'], i['zr'], st['roof']; Sw = surf(st['wall']); Sg = surf(st.get('gw') or st['wall']); f1 = st.get('f1', 3.0); fr = i['free']; h = w / 2; S1 = lambda S: Strip(S.mat, S.v0, S.v1, S.h, S.ulen, False); col = st['rc']
        with g.yaw(*i['c'], i['h'], i['yaw']):
            zt = H + (.58 if ro == 'flat' else 0); g.quad((-h, 0, 0), (h, 0, 0), (h, 0, f1), (-h, 0, f1), S1(Sg), ao=(.72, .72, .84, .84)); zt - f1 > .5 and g.quad((-h, 0, f1), (h, 0, f1), (h, 0, zt), (-h, 0, zt), S1(Sw), ao=(.95, .95, .82, .82))
            for on, a, b in ((fr[0], (-h, d), (-h, 0)), (fr[1], (h, 0), (h, d)), (fr[2], (h, d), (-h, d))):
                if on: g.quad((*a, 0), (*b, 0), (*b, zt), (*a, zt), S1(Sw), ao=(.76, .76, .9, .9))
            if ro in ('gable', 'gfront'):
                S = course(im('roof'), R(col + '_sheet')); m = None
                if ro == 'gfront': m = g.at(0, d / 2, 0, rz=math.pi / 2); m.__enter__(); X, Y0, Y1 = d / 2, -h, h
                else: X, Y0, Y1 = h, 0., d
                ym = (Y0 + Y1) / 2; tp = (zr - H) / (ym - Y0); ov = .5; e0, e1 = (.28 if fr[0] else 0), (.28 if fr[1] else 0)
                if ro == 'gfront': e0 = e1 = .3
                for sg in (-1, 1):
                    ye, ze = ym + sg * (ym - Y0 + ov), H - ov * tp; q = [(-X - e0, ye, ze), (X + e1, ye, ze), (X + e1, ym, zr + .06), (-X - e0, ym, zr + .06)]; q = q if sg < 0 else [q[1], q[0], q[3], q[2]]; A = np.array([[0, 0, 1, 1]]) * math.hypot(ym - Y0 + ov, zr - ze) / S.ulen; g.add(q, [[0, 1, 2, 3]], np.stack([A, np.full((1, 4), S.v0)], -1), S.mat, ao=(.9, .9, 1, 1))
                for on, x, s in ((fr[0] or ro == 'gfront', -X, -1), (fr[1] or ro == 'gfront', X, 1)):
                    if on: p = [(x, Y0, H), (x, Y1, H), (x, ym, zr)]; g.add(p if s > 0 else [p[1], p[0], p[2]], [[0, 1, 2]], [[(.1, Sw.v0 + .3 * (Sw.v1 - Sw.v0)), (.4, Sw.v0 + .3 * (Sw.v1 - Sw.v0)), (.25, Sw.v0 + .9 * (Sw.v1 - Sw.v0))]], Sw.mat, ao=.85)
                if m: m.__exit__(None, None, None)
            elif ro == 'shed': S = course(im('wood'), D(st.get('tin', 'tin_b'))); g.quad((-h - .2, -.5, H + .1), (h + .2, -.5, H + .1), (h + .2, d + .2, H + .12 + d * .16), (-h - .2, d + .2, H + .12 + d * .16), S)
            else:
                g.quad((-h, 0, H + .3), (h, 0, H + .3), (h, d, H + .3), (-h, d, H + .3), P('stone1'), ao=.85)
                if 'tank' in (st.get('rtop') or ()): g.boxes([[-.8, d * .5, H + .5, .8, d * .5 + 1.3, H + 1.9]], P('steel'), 'xXyYZ')
            aw = st.get('awn')
            if aw: S = course(im('roof'), R(col + '_sheet')) if aw == 'pent' else P(dict(tin_g='green', tin_b='steel2', tin_r='rust').get(aw, 'coral')); g.quad((-h, -1.0, f1 - .22), (h, -1.0, f1 - .22), (h, 0, f1 + .22), (-h, 0, f1 + .22), S)


def landmarks(g, a, tags, I, im):
    V, F, TG = a['V'], a['F'], a['TG']; T = {n: k for k, n in enumerate(tags)}; Sr = course(im('roof'), R('navy_sheet'))
    def roof(x0, x1, y, ze, zr, S=Sr): g.quad((x0, -y, ze), (x1, -y, ze), (x1, 0, zr), (x0, 0, zr), S); g.quad((x1, y, ze), (x0, y, ze), (x0, 0, zr), (x1, 0, zr), S); [g.add(p, [[0, 1, 2]], [[(P('coral').u, P('coral').v0)] * 3], 'M_OT_Paint') for p in ([(x1, -y, ze), (x1, y, ze), (x1, 0, zr)], [(x0, y, ze), (x0, -y, ze), (x0, 0, zr)])]
    for c, yw in (((72.38, 0), 90), ((0, 72.38), 0)):
        with g.yaw(*c, H0, yw): g.boxes([[x - .16, -.16, 0, x + .16, .16, h] for x, h in ((-5., 3.9), (-3.42, 5.6), (3.42, 5.6), (5., 3.9))], P('lacquer'), 'xXyY'); g.boxes([[-3.42, -.12, 4.15, 3.42, .12, 4.45], [-3.42, -.12, 5.36, 3.42, .12, 5.62], [-5., -.09, 3.05, -3.42, .09, 3.86], [3.42, -.09, 3.05, 5., .09, 3.86]], D('beam_g'), 'yYzZ'); roof(-4., 4., .95, 5.6, 6.4); roof(-5.3, -3.2, .7, 3.86, 4.4); roof(3.2, 5.3, .7, 3.86, 4.4)
    c = np.array([44.5, -33.6]); p = V[np.unique(F)]; p = p[np.linalg.norm(p[:, :2] - c, axis=1) < 1.7]; z0, z1 = p[:, 2].min(), p[:, 2].max(); r = lambda lo, hi: float(np.percentile(np.linalg.norm(p[(p[:, 2] >= lo) & (p[:, 2] <= hi)][:, :2] - c, axis=1), 80)); hh = z1 - z0; g.lathe([(r(z0, z0 + 2), 0), (r(z1 - hh * .4, z1 - 1), hh * .9), (r(z1 - 1.2, z1), hh * .92), (r(z1 - 1.2, z1), hh)], 8, W('brick'), True, *c, z0)
    p = V[np.unique(F[TG == T['tower']])]; c = np.array([6.6, 6.2]); zt = float(p[:, 2].max())
    with g.at(*c, H0): g.boxes([[sx * 1.2 - .1, sy * 1.2 - .1, 0, sx * 1.2 + .1, sy * 1.2 + .1, 5.] for sx in (-1, 1) for sy in (-1, 1)], P('lacquer'), 'xXyY'); g.boxes([[-1.35, -1.35, 3.0, 1.35, 1.35, 4.1]], L('lred'), 'xXyY', rnd=.95); g.lathe([(2.5, 5.0), (.12, 6.6), (.01, zt - H0)], 4, Sr if False else P('navy' if 'navy' in PNAMES else 'dark'), False, a0=math.pi / 4)
    for k in market.POS:                                    # 摊位：顶篷加台面，颜色取自近景
        t = T.get('stall_' + k)
        if t is None: continue
        i = np.nonzero(TG == t)[0]; q = V[F[i]]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); A = np.linalg.norm(n, axis=1); cz = q[:, :, 2].mean(1); ft = np.asarray(market.foot(k)); m = ft.mean(0); zc = float(np.percentile(q[:, :, 2], 97)); up = i[(cz > 1.9) & (n[:, 2] > .3 * A)]; lo = i[(cz < 1.) & (np.abs(n[:, 2]) < .3 * A)]
        def flat(j): b = j[int(np.linalg.norm(np.cross(V[F[j, 1]] - V[F[j, 0]], V[F[j, 2]] - V[F[j, 0]]), axis=1).argmax())]; return a['UV'][b].mean(0), mat.NAMES[int(a['MI'][b])]
        for j, z0, z1, s in ((lo, H0, 1.0, .8), (up, 2.25, min(zc, 3.4), 1.04)):
            if not len(j): continue
            uv, mt = flat(j); e = m + (ft - m) * s; f = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]]; g.add([(*x, z0) for x in e] + [(*(m + (x - m) * (.5 if z0 > 2 else 1)), z1) for x in e], f, np.broadcast_to(uv, (5, 4, 2)), mt, ao=.92)


def build(D_, I, L_, tags, texdir):
    im = Img(texdir); g = Geo(mat.NAMES, 11); rep = {}; n = 0
    def tick(k): nonlocal n; rep[k] = g.tris() - n; n = g.tris()
    ground(g, im); tick('ground'); houses(g, I, im); tick('houses'); landmarks(g, D_, tags, I, im); tick('landmarks')
    sg = [q for q in groups(D_, mat.NAMES.index('M_OT_Sign'), tags, .45)]
    for p, uv, r, t in sg: g.add(p, [[0, 1, 2, 3]], uv, 'M_OT_Sign', rnd=r)
    tick('signs'); lp = [l for l in L_.lamps if l['kind'] in ('lantern', 'street') and l['range'] >= 4.5][:110]
    for l in lp: x, y, z = l['p']; S = P('white'); S = L('warm'); a = [(x + .17 * math.cos(t), y + .17 * math.sin(t)) for t in (.5, 2.6, 4.7)]; [g.quad((*a[i], z - .05), (*a[(i + 1) % 3], z - .05), (*a[(i + 1) % 3], z + .38), (*a[i], z + .38), S, rnd=.95) for i in range(3)]
    tick('lamps'); wn = sorted(merge(groups(D_, mat.NAMES.index('M_OT_Window'), tags, .30)), key=lambda q: -(q[1] - q[0]) * (q[3] - q[2])); wn = wn[:max(0, (5960 - g.tris()) // 2)]
    for s0, s1, z0, z1, off, nn, u, uv, r in wn: b = nn * (off + .17); q = [b + u * s for s in (s0, s1, s1, s0)]; g.add([(x[0], x[1], z) for x, z in zip(q, (z0, z0, z1, z1))], [[0, 1, 2, 3]], uv, 'M_OT_Window', rnd=r)
    tick('windows'); return g, rep
