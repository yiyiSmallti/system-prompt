"""外装：挂在衣架上的衣服（普通内衬是叠好的）。原点在底面中心、贴地，正面朝 -Y。

衣身是前片、后片两张参数曲面，侧缝、肩线共用顶点，袖子从袖窿那圈点直接长出来，下摆、领口、袖口往里翻一截再封底，
整件焊成一个封闭的壳。口袋、拉链、贴标是压在表面上的浮雕片，边缘扎进布里。
"""
from scipy.interpolate import PchipInterpolator
from .mesh import *
from .paint import *

TEX = 'wear.png'
SIZE = (2048, 2048)
CF, RC, MT, GL = 'M_Wear_Cloth', 'M_Wear_Rain', 'M_Wear_Metal', 'M_Wear_Glow'
MATS = {
    CF: dict(kind='opaque', color='#FFFFFF', shade='#ABA3D4', tex=TEX, night=0),
    RC: dict(kind='opaque', color='#FFFFFF', shade='#D3A3B0', tex=TEX, night=0),
    MT: dict(kind='opaque', color='#FFFFFF', shade='#B8A2CC', tex=TEX, night=0),
    GL: dict(kind='lamp', color='#FFFFFF', shade='#FFD0A0', tex=TEX, night=1.8),
}
LOOK = {CF: dict(gloss=0.0, rim=0.22), RC: dict(gloss=0.85, sharp=0.95, rim=0.5), MT: dict(gloss=0.85, sharp=0.955), GL: dict(line=0.0)}

# L 衣长（下摆到颈肩点），Wm 贴图取景半宽，f/b 前后片每米像素；body 见 Body
SP = {
    'sport': dict(L=0.66, Wm=0.262, f=780, b=500, body=dict(sh=0.205, prof=[(0, .200, .052, .046), (.050, .203, .054, .048), (.078, .234, .072, .060), (.20, .238, .078, .064), (.403, .234, .074, .060), (.52, .215, .056, .048), (.66, .20, .040, .036)], low=(0, .124, .160, .195, .32, .46, .60, .74, .88, 1), amp=.007, nf=.118, vn=1.25)),
    'runner': dict(L=0.60, Wm=0.255, f=780, b=480, body=dict(sh=.195, prof=[(0, .234, .064, .054), (.2, .224, .062, .052), (.37, .217, .060, .050), (.48, .202, .048, .042), (.60, .19, .036, .032)], amp=.012, nf=.082, arm=.180, waves=((2.1, .5, 1.0), (3.7, 2.4, .7)))),
    'hoodie': dict(L=0.66, Wm=0.278, f=760, b=480, body=dict(sh=.222, prof=[(0, .206, .060, .052), (.060, .209, .062, .054), (.092, .250, .086, .070), (.22, .256, .092, .074), (.395, .250, .086, .068), (.52, .230, .066, .054), (.66, .215, .046, .040)], low=(0, .148, .186, .224, .34, .47, .61, .75, .88, 1), amp=.008, nf=.098, vn=1.45, arm=.215, waves=((1.7, .3, 1.0), (3.0, 1.9, .8)))),
    'flame': dict(L=0.70, Wm=0.270, f=760, b=480, body=dict(sh=.212, prof=[(0, .248, .066, .056), (.15, .245, .070, .058), (.30, .243, .074, .060), (.44, .238, .072, .058), (.56, .218, .056, .048), (.70, .2, .04, .036)], amp=.008, nf=.070, arm=.210)),
    'rain': dict(L=0.92, Wm=0.315, f=620, b=400, body=dict(sh=.212, prof=[(0, .294, .100, .088), (.25, .270, .088, .076), (.50, .250, .078, .066), (.66, .240, .074, .062), (.78, .220, .058, .050), (.92, .2, .042, .038)], amp=.018, nf=.092, vn=1.5, arm=.215, waves=((2.3, .4, 1.0), (4.1, 2.0, .6)))),
    'wind': dict(L=0.67, Wm=0.268, f=770, b=490, body=dict(sh=.210, prof=[(0, .212, .058, .050), (.026, .224, .064, .056), (.060, .248, .076, .064), (.22, .249, .080, .066), (.41, .240, .076, .062), (.53, .220, .058, .050), (.67, .2, .042, .038)], low=(0, .062, .105, .150, .29, .44, .59, .74, .88, 1), amp=.008, nf=.074, arm=.208)),
    'blue': dict(L=1.02, Wm=0.322, f=600, b=390, body=dict(sh=.212, prof=[(0, .302, .104, .092), (.25, .270, .090, .078), (.50, .230, .074, .062), (.60, .215, .066, .056), (.68, .221, .068, .058), (.78, .234, .070, .058), (.90, .214, .054, .048), (1.02, .2, .042, .038)], amp=.022, nf=.105, vn=1.3, arm=.205, waves=((2.6, .2, 1.0), (4.3, 1.7, .6)))),
}
HOOK_UP = {'hoodie': 0.058, 'rain': 0.054, 'wind': 0.040, 'blue': 0.022}       # 立领、帽子高的，钩子也要长出来，不然挂杆会穿过领口
LAYOUT = {'top': (320, 380), 'topside': (240, 50), 'paper': (330, 90)}
for _k, _s in SP.items():
    LAYOUT[_k + '_f'] = (int(2 * _s['Wm'] * _s['f']), int(_s['L'] * _s['f']))
    LAYOUT[_k + '_b'] = (int(2 * _s['Wm'] * _s['b']), int(_s['L'] * _s['b']))
    LAYOUT[_k + '_s'] = (230, 380) if _k != 'runner' else (230, 170)
    LAYOUT[_k + '_c'] = (300, 90) if _k not in ('hoodie', 'rain') else (320, 170)
LAYOUT.update(shorts=(240, 210), bib=(230, 160), zip=(40, 48), zipg=(40, 48), label=(80, 56), pock_h=(250, 150), pock_f=(140, 150), flap=(140, 60), patch=(120, 120), tagr=(120, 120), hexa=(100, 100), belt=(300, 50), cape=(220, 200), buckle=(80, 80), wfl=(210, 200), wfr=(210, 200))

UN = 0.36
UH = [0.0, 0.09, 0.18, 0.27, UN, 0.50, 0.66, 0.84, 1.0]
US = np.array([-u for u in UH[:0:-1]] + UH)              # 17 列
NC = len(US)
MID = len(UH) - 1
NK = 4                                                   # 领口占中间左右各 4 列


class Body:
    """衣身。前片 sg=-1（朝 -Y），后片 sg=+1。u 横向 -1..1，v 从下摆 0 到肩线 1。"""

    def __init__(s, L, Wm, sh, prof, drop=0.052, nw=0.078, nf=0.085, nb=0.014, arm=0.205, amp=0.010, waves=((1.6, 0.6, 1.0), (3.1, 2.2, 0.7)), bwaves=((1.9, 1.3, 1.0), (3.3, 0.4, 0.7)), vn=2.0,
                 low=(0, .06, .16, .28, .41, .55, .69, .82, .92, 1), up=(.16, .36, .56, .74, .88, .96, 1), ea=0.85):
        s.L, s.Wm, s.sh, s.drop, s.nw, s.nf, s.nb, s.arm, s.amp, s.waves, s.bwaves, s.vn, s.ea = L, Wm, sh, drop, nw, nf, nb, arm, amp, waves, bwaves, vn, ea
        z = [p[0] for p in prof]
        s.W, s.DF, s.DB = [PchipInterpolator(z, [p[i] for p in prof]) for i in (1, 2, 3)]
        s.za = L - drop - arm
        s.ra = len(low) - 1
        s.V = [q * 0.5 for q in low] + [0.5 + 0.5 * q for q in up]      # v<=0.5 是腋下以下，行都水平
        s.R = len(s.V)
        s.F = np.array([[s.pt(u, v, -1) for u in US] for v in s.V])
        s.B = np.array([[s.pt(u, v, 1) for u in US] for v in s.V])
        s.T = {-1: s._tri(s.F), 1: s._tri(s.B)}

    def xtop(s, a):
        return s.nw * a / UN if a <= UN else s.nw + (s.sh - s.nw) * (a - UN) / (1 - UN)

    def ztop(s, u, sg):
        a = abs(u)
        if a >= UN - 1e-9:
            return s.L - s.drop * ((s.xtop(a) - s.nw) / (s.sh - s.nw)) ** 1.12
        q = a / UN
        if sg < 0:
            return s.L - s.nf * (1 - q ** s.vn) ** (1 / s.vn)
        return s.L - s.nb * math.sqrt(1 - q * q)

    def fold(s, u, v, sg):
        w = s.waves if sg < 0 else s.bwaves
        return s.amp * max(0.0, 1 - v) ** 1.25 * sum(a * math.cos(k * math.pi * u + p) for k, p, a in w) * (1 - abs(u) ** 5)

    def pt(s, u, v, sg):
        a = abs(u)
        if v <= 0.5:
            z = s.za * v * 2
            x = u * float(s.W(z))
            q = 0.0
        else:
            q = (v - 0.5) * 2
            z = s.za + (s.ztop(u, sg) - s.za) * q
            xt, xa = math.copysign(s.xtop(a), u) if u else 0.0, u * float(s.W(s.za))
            x = xt + (xa - xt) * (1 - q) ** 1.7 - math.copysign(0.009 * math.sin(math.pi * q) * a ** 6, u)
        D = float((s.DF if sg < 0 else s.DB)(z))
        g = (1 - a ** 3) ** 0.5
        e = s.ea * math.sin(math.pi * q) ** 0.75 if 0 < q < 1 else 0.0
        c = 1.0 if q < 0.62 else math.sqrt(max(0.0, 1 - ((q - 0.62) / 0.38) ** 2))
        n = math.sqrt(max(0.0, 1 - (a / UN) ** 2)) if a < UN else 0.0
        y = D * (e + (1 - e) * g) * (c + (1 - c) * n) + s.fold(u, v, sg)
        return np.array([x, sg * y, z])

    def _tri(s, G):
        q = []
        for i in range(G.shape[0] - 1):
            for j in range(G.shape[1] - 1):
                a, b, c, d = G[i, j], G[i, j + 1], G[i + 1, j + 1], G[i + 1, j]
                q += [(a, b, c), (a, c, d)]
        return np.array(q)

    def y(s, x, z, sg=-1):
        """表面在 (x, z) 处的 y，按三角面插值，贴花才不会扎进布里。"""
        T = s.T[sg]
        A, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        d = e1[:, 0] * e2[:, 2] - e2[:, 0] * e1[:, 2]
        d = np.where(np.abs(d) < 1e-12, 1e9, d)
        px, pz = x - A[:, 0], z - A[:, 2]
        l1 = (px * e2[:, 2] - e2[:, 0] * pz) / d
        l2 = (e1[:, 0] * pz - px * e1[:, 2]) / d
        m = np.minimum(np.minimum(l1, l2), 1 - l1 - l2)
        i = int(np.argmax(m))
        return float(A[i, 1] + max(-0.2, min(1.2, l1[i])) * e1[i, 1] + max(-0.2, min(1.2, l2[i])) * e2[i, 1])

    # ---- 成壳 ----
    def armhole(s, side):
        c = NC - 1 if side > 0 else 0
        r = range(s.ra + 1, s.R - 1)
        return np.array([s.F[s.ra, c]] + [s.F[i, c] for i in r] + [s.F[s.R - 1, c]] + [s.B[i, c] for i in reversed(r)])

    def neck(s):
        a, b = MID - NK, MID + NK
        return np.array(list(s.F[-1, a:b + 1]) + list(s.B[-1, b - 1:a:-1]))

    def shell(s, fr, bk, lin, sleeves=(), mat=CF, ang=75):
        fuv = [[(0.5 + p[0] / (2 * s.Wm), p[2] / s.L) for p in r] for r in s.F]
        buv = [[(0.5 - p[0] / (2 * s.Wm), p[2] / s.L) for p in r] for r in s.B]
        P = [grid(s.F, mat, fr, uvs=fuv, normal=(0, -1, 0)), grid(s.B, mat, bk, uvs=buv, normal=(0, 1, 0))]
        H = np.array(list(s.F[0]) + list(s.B[0, -2:0:-1]))
        P.append(well([H, H * [0.986, 0.90, 1] + [0, 0, 0.002], H * [0.97, 0.80, 1] + [0, 0, 0.035]], mat, lin))
        K = s.neck()
        zf = s.L - s.nf - 0.070
        rings = [K]
        for t in (0.4, 1.0):
            r = []
            for i, p in enumerate(K):
                z = p[2] + (zf - p[2]) * t
                x = p[0] * (1 - 0.03 * t)
                if i in (0, 2 * NK):
                    y = 0.0
                else:
                    sg = -1 if i < 2 * NK else 1
                    y = s.y(x, min(z, p[2] - 0.004), sg) - sg * 0.005
                    y = sg * max(0.012, abs(y) * (1 - 0.12 * t))
                r.append((x, y, z))
            rings.append(np.array(r))
        P.append(well(rings, mat, lin))
        P += list(sleeves)
        return weld(P, 'garment', ang)

    # ---- 浮雕片 ----
    def emb(s, fn, nu, nv, off, mat, rect, side, sg=-1, name='patch', bul=0.0, dive=0.004, ang=50):
        """贴在表面的一片：fn(a, b)->(x, z)。四边折进布里。"""
        G = np.zeros((nv + 1, nu + 1, 3))
        for i in range(nv + 1):
            for j in range(nu + 1):
                a, b = j / nu, i / nv
                x, z = fn(a, b)
                G[i, j] = x, s.y(x, z, sg) + sg * (off + bul * 16 * a * (1 - a) * b * (1 - b)), z
        p = grid(G, mat, rect, normal=(0, sg, 0), ang=ang, name=name)
        C = nu + 1
        lp = [j for j in range(C)] + [i * C + nu for i in range(1, nv + 1)] + [nv * C + j for j in range(nu - 1, -1, -1)] + [i * C for i in range(nv - 1, 0, -1)]
        base, cen = len(p.v), p.v.mean(0)
        vb = p.v[lp].copy()
        vb[:, 1] = [s.y(q[0], q[2], sg) - sg * dive for q in vb]
        p.v = np.concatenate([p.v, vb])
        n = len(lp)
        for k in range(n):
            kk = (k + 1) % n
            q = (lp[k], lp[kk], base + kk, base + k)
            u = [side(0.3, 0.7), side(0.7, 0.7), side(0.7, 0.3), side(0.3, 0.3)]
            nn = np.cross(p.v[q[1]] - p.v[q[0]], p.v[q[2]] - p.v[q[0]])
            if np.dot(nn, (p.v[q[0]] + p.v[q[1]]) / 2 - cen) < 0:
                q, u = q[::-1], u[::-1]
            p.f.append(q)
            p.uv.append(u)
            p.mat.append(mat)
        p.closed, p.occ = False, False                    # 贴片不参与挡光，不然会把旁边稀疏的布面顶点压出黑斑
        return p

    def box(s, x0, z0, x1, z1, nu, nv, off, mat, rect, side, **kw):
        return s.emb(lambda a, b: (x0 + (x1 - x0) * a, z0 + (z1 - z0) * b), nu, nv, off, mat, rect, side, **kw)

    def strip(s, path, w, off, mat, rect, side=None, sg=-1, name='strip', w1=None):
        """沿一条 (x, z) 折线贴一条带子。"""
        P = np.array(path, float)
        n = len(P)
        T = np.array([unit(P[min(n - 1, i + 1)] - P[max(0, i - 1)]) for i in range(n)])
        Nn = np.stack([T[:, 1], -T[:, 0]], 1)

        def fn(a, b):
            k = min(n - 1, int(round(b * (n - 1))))
            ww = w if w1 is None else w + (w1 - w) * b
            return P[k] + Nn[k] * (a - 0.5) * ww
        return s.emb(fn, 1, n - 1, off, mat, rect, side or rect, sg=sg, name=name)

    def panel(s, sd, u0, u1, low, nu, nv, off, mat, rect, side, top=0.965, name='flap', bul=0.0):
        """胸前的压片：上沿贴着领口和肩线，下沿高度由 low(a) 给，a 从前中 0 到袖窿 1。返回 (片, 下沿折线)。"""
        def at(a, b):
            u = u0 + (u1 - u0) * a
            lo, hi = 0.0, 1.0
            for _ in range(26):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if s.pt(u, m, -1)[2] < low(a) else (lo, m)
            q = s.pt(u, lo + (top - lo) * b, -1)
            return sd * q[0], q[2]
        rc = rect if sd > 0 else (lambda a, b: rect(1 - a, b))
        return s.emb(at, nu, nv, off, mat, rc, side, name=name, bul=bul), [at(i / nu, 0) for i in range(nu + 1)]

    def zipper(s, z0, z1, rect, side, x=0.0, w=0.0085):
        zs = [z0] + [float(q) for q in s.F[:, MID, 2] if z0 + 0.012 < q < z1 - 0.012] + [z1]
        cols = [(-w, 0.003), (-w * .86, -0.0014), (-w * .32, -0.0034), (w * .32, -0.0034), (w * .86, -0.0014), (w, 0.003)]
        G = np.array([[(x + cx, s.y(x + cx, z) + oy, z) for cx, oy in cols] for z in zs])
        uv = [[(j / 5, i % 2) for j in range(6)] for i in range(len(zs))]
        return grid(G, MT, rect, uvs=uv, normal=(0, -1, 0), ang=40, name='zipper')

    def snap(s, x, z, r, rect, sg=-1, off=0.0, mat=MT):
        q = lathe([(mat, rect), (r, -0.002), (r, 0.0014), (r * 0.72, 0.0028), (0, 0.0022)], 8, axis='-y', ang=42, name='snap').tag(closed=False)
        if sg > 0:
            q.rot('z', 180)
        return q.move(x, s.y(x, z, sg) + sg * off, z)

    def band(s, z0, z1, off, rows, mat=CF, inn=0.003, step=1):
        """绕身一圈的带子（腰带、反光条）。rows: 外面那一面的 (材质, rect) 和其余面的 (材质, rect)。"""
        def loop(z, d):
            v = z / s.za * 0.5
            idx = range(0, NC, step)
            f = [s.pt(US[i], v, -1) for i in idx]
            b = [s.pt(US[i], v, 1) for i in list(idx)[::-1][1:-1]]
            f = [np.array([p[0], s.y(p[0], z, -1), z]) if 0 < i < len(f) - 1 else p for i, p in enumerate(f)]
            b = [np.array([p[0], s.y(p[0], z, 1), z]) for p in b]
            q = np.array(f + b)
            o = inset(ccw(q[:, :2]), -d)
            if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) < 0:
                o = o[::-1]
            return np.stack([o[:, 0], o[:, 1], np.full(len(o), z)], 1)
        R_ = [loop(z0, off), loop(z1, off), loop(z1, -inn), loop(z0, -inn)]
        (m0, r0), (m1, r1) = rows
        p = loft(R_, mat, r0, loop=True, rows=[(m0, r0, 0, 1), (m1, r1, .3, .7), (m1, r1, .3, .7), (m1, r1, .3, .7)], ang=50, name='band').tag(closed=False)
        n = len(R_[0])                                    # 贴身那一圈看不见，去掉
        p.f, p.uv, p.mat = [q[:2 * n] + q[3 * n:] for q in (p.f, p.uv, p.mat)]
        return p

    # ---- 袖子 ----
    def sleeve(s, side, O, I, dep, rc, lin, ts, rad=None, mat=CF, fwd=0.020, zig=0.0026, cap=0.030):
        """O / I：外侧、内侧轮廓，从肩头、腋下起的偏移（按 +X 那只写）。ts：各环位置 0..1。"""
        lp = s.armhole(side)
        m = len(lp) // 2
        pit, tip = lp[0][[0, 2]], lp[m][[0, 2]]

        def curve(org, pts):
            c = smooth_poly([org + np.array([side * x, z]) for x, z in pts], 8, False)
            d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
            d /= d[-1]
            return lambda t: np.array([np.interp(t, d, c[:, 0]), np.interp(t, d, c[:, 1])])
        fo, fi = curve(tip, O), curve(pit, I)
        fd = PchipInterpolator([a for a, _ in dep], [b for _, b in dep])
        fr = PchipInterpolator([a for a, _ in rad], [b for _, b in rad]) if rad else (lambda t: 1.0)
        ax = tip - pit
        l2 = float(ax @ ax)
        pp = np.array([-ax[1], ax[0]])
        frac = [(float((q[[0, 2]] - pit) @ ax) / l2, float((q[[0, 2]] - pit) @ pp) / l2, q[1]) for q in lp]
        rings = [lp]
        for k, t in enumerate(ts):
            o, i = fo(t), fi(t)
            o = o + np.array([side * zig * (-1) ** k, 0]) * (1 if 0.2 < t < 0.86 else 0)
            mid, half = (o + i) / 2, (o - i) / 2 * float(fr(t))
            d = float(fd(t)) * float(fr(t))
            y0 = -fwd * smooth(t)
            w = max(0.0, 1 - t / 0.20) ** 1.5
            r = []
            for j in range(2 * m):
                th = math.pi * j / m
                c_, s_ = math.cos(th), math.sin(th)
                q = mid - half * c_
                e = np.array([q[0], y0 - d * s_, q[1]])
                f_, g_, y_ = frac[j]
                a = i + (o - i) * f_ + np.array([-(o - i)[1], (o - i)[0]]) * g_
                r.append(e * (1 - w) + np.array([a[0], y_, a[1]]) * w)
            rings.append(np.array(r))
        P = [loft(rings, mat, lambda a, b: rc(a, 1 - b), bs=[0] + list(ts), ang=75, name='sleeve')]
        e = rings[-1]
        c = e.mean(0)
        back = unit(rings[-2].mean(0) - c)
        P.append(well([e, c + (e - c) * 0.90 + back * 0.001, c + (e - c) * 0.84 + back * cap], mat, lin))
        return P

    # ---- 领子 ----
    def around(s, sec, mat, rect, ang=60, name='collar', q0=0.0, sub=1):
        """沿领口一圈放截面。sec(q, P, n, side)->点列；q: 0 前中 → 1 后中。q0>0 时前面断开。"""
        K = np.roll(s.neck(), -NK, axis=0)
        n = len(K)
        if sub > 1:
            K = smooth_poly(K, sub, True)
            n = len(K)
        dn = max(abs(K[0][1]), 0.02)
        db = max(abs(K[n // 2][1]), 0.02)
        rings = []
        for i in range(n):
            q = 1 - abs(1 - 2 * i / n)
            if q < q0 - 1e-9:
                continue
            p = K[i]
            nn = np.array([p[0] / s.nw ** 2, p[1] / (dn if p[1] < 0 else db) ** 2, 0])
            rings.append(np.array(sec(q, p, unit(nn), 1 if i <= n / 2 else -1)))
        rc = lambda a, b: rect(b, a)
        cp = (mat, lambda a, b: rect(0.5, 0.3 + 0.1 * a))
        return loft(rings, mat, rc, loop=q0 <= 0, cap0=cp if q0 > 0 else None, cap1=cp if q0 > 0 else None, ang=ang, name=name).tag(closed=True)

    def collar(s, h, lean, th, mat, rect, base=0.008, sub=1, name='collar'):
        def sec(q, P, n, sd):
            H, l = h(q) if callable(h) else h, lean(q) if callable(lean) else lean
            z = np.array([0, 0, 1.0])
            o = P + n * 0.0045
            return [o - z * base, o + n * l * 0.4 + z * H * 0.5, o + n * l + z * H, o + n * (l - th) + z * (H - 0.0012), o + n * (l * 0.4 - th) + z * H * 0.5, P - n * 0.005 - z * 0.016]
        return s.around(sec, mat, rect, sub=sub, name=name)

    def hood(s, mat, rect, h=1.0, th=0.012, sub=1, fall=0.150, wide=1.0):
        """放下来的帽子：前中窄、两侧往外敞、后面堆高再垂到背上。返回 (帽子, 帽沿中线)。"""
        z = np.array([0, 0, 1.0])
        rim = []

        def sec(q, P, n, sd):
            e = float(smooth((q - 0.58) / 0.38))
            w = wide * (0.008 + 0.040 * math.sin(math.pi * min(1, q * 0.92)) ** 1.1 + 0.012 * q)
            r = P + n * w + z * h * (0.014 + 0.092 * q ** 1.05)
            rim.append(r + n * th * 0.45 + z * 0.003)
            pts = [None, None, P + n * (w * 0.80 + 0.012 + 0.030 * e) + z * (0.030 * q - 0.080 * e), r + n * (th * 1.05) - z * 0.010, rim[-1],
                   r - z * 0.008 - n * 0.001, P + n * w * 0.35 + z * h * (0.004 + 0.040 * q), P - n * 0.005 - z * 0.016]
            b_ = P + n * (0.018 + 0.010 * e) + z * (-0.016 - fall * e)
            a_ = P + n * 0.012 + z * (-0.022 - fall * 0.90 * e)
            for i, p, o in ((1, b_, 0.012 + 0.030 * e), (0, a_, -0.002)):
                if q > 0.56 or q < 0.44:
                    sg = 1 if q > 0.5 else -1
                    p = np.array([p[0] * (1 - 0.10 * e), s.y(p[0], p[2], sg) + sg * o, p[2]])
                pts[i] = p
            if q > 0.56:
                pts[2][1] = max(pts[2][1], s.y(pts[2][0], pts[2][2], 1) + 0.020 + 0.028 * e)
            return pts
        return s.around(sec, mat, rect, name='hood', sub=sub, ang=70), rim


def well(rings, mat, rect):
    """往里翻的口子：四壁朝着空腔，底朝着开口。"""
    R_ = [np.asarray(r, float) for r in rings]
    p = loft(R_, mat, rect, cap1=(mat, rect), flip=False, name='well', ang=60)
    n, m = len(R_[0]), len(R_)
    nw = n * (m - 1)

    def turn(i):
        p.f[i] = tuple(reversed(p.f[i]))
        p.uv[i] = list(reversed(p.uv[i]))
    c = (R_[-1].mean(0) + R_[-2].mean(0)) / 2
    if sum(float(np.dot(p.fnormal(p.f[i]), c - p.v[list(p.f[i])].mean(0))) for i in range(nw - n, nw)) < 0:
        for i in range(nw):
            turn(i)
    o = R_[-2].mean(0) - R_[-1].mean(0)
    for i in range(nw, len(p.f)):
        if float(np.dot(p.fnormal(p.f[i]), o)) < 0:
            turn(i)
    return p


def weld(parts, name, ang, tol=1e-6):
    v, key, f, uv, mat = [], {}, [], [], []
    for p in parts:
        ix = []
        for q in p.v:
            k = tuple(int(round(c / tol)) for c in q)
            if k not in key:
                key[k] = len(v)
                v.append(q)
            ix.append(key[k])
        for a, u, m in zip(p.f, p.uv, p.mat):
            b = [ix[i] for i in a]
            keep = [i for i in range(len(b)) if b[i] != b[i - 1]]
            if len(keep) >= 3:
                f.append([b[i] for i in keep])
                uv.append([u[i] for i in keep])
                mat.append(m)
    return Part(np.array(v), f, uv, mat, ang, name)


_B = {}


def BODY(k):
    if k not in _B:
        _B[k] = Body(SP[k]['L'], SP[k]['Wm'], **SP[k]['body'])
        _B[k].up = HOOK_UP.get(k, 0.0)
    return _B[k]


# ------------------------------------------------------------------ 画布料

class Pn:
    """按米画的一片布。x 右为正（从看的人这边），z 从下摆往上。"""

    def __init__(s, key, side, base, lt, dk, seed=1):
        sp = SP[key]
        s.key, s.side, s.b, s.sg = key, side, BODY(key), -1 if side == 'f' else 1
        s.Wm, s.L, s.m = sp['Wm'], sp['L'], sp[side]
        s.w, s.h = LAYOUT[f'{key}_{side}']
        s.lt, s.dk = lt, dk
        s.c = c = Cv(s.w, s.h, base)
        c.noise(dk, 0.22, 90, seed)
        c.noise(lt, 0.22, 70, seed + 1)
        c.grad(lt, 0.30, 0.0, 'v')
        c.grad(dk, 0.0, 0.28, 'v', power=1.8)

    def q(s, pts):
        return [((x + s.Wm) / (2 * s.Wm) * s.w, (1 - z / s.L) * s.h) for x, z in pts]

    def poly(s, pts, col, sub=0):
        s.c.poly(s.q(smooth_poly(pts, sub) if sub else pts), col)
        return s

    def line(s, pts, col, w, sub=0):
        s.c.line(s.q(smooth_poly(pts, sub, False) if sub else pts), col, w * s.m)
        return s

    def stitch(s, pts, col, w=0.0017, sub=0):
        s.c.stitches(s.q(smooth_poly(pts, sub, False) if sub else pts), col, w * s.m, 0.0075 * s.m, 0.005 * s.m)
        return s

    def wash(s, col, fn, blur, alpha):
        s.c.wash(col, fn, blur * s.m, alpha)
        return s

    def text(s, x, z, t, size, col, f='bold', **kw):
        (px, py), = s.q([(x, z)])
        s.c.text(px, py, t, size * s.m, col, f, **kw)
        return s

    def circle(s, x, z, r, col):
        (px, py), = s.q([(x, z)])
        s.c.circle(px, py, r * s.m, col)
        return s

    def arm(s, side, d=0.0):
        """袖窿线，往里收 d。"""
        G = s.b.F if s.sg < 0 else s.b.B
        p = G[s.b.ra:, -1][:, [0, 2]] * np.array([side, 1])
        return [(x - side * d, z) for x, z in p]

    def shoulder(s, side, d=0.0):
        G = s.b.F
        return [(side * p[0], p[2] - d) for p in G[-1, MID + NK:]]

    def drape(s, k=1.0):
        """明暗褶：下摆的谷和脊跟几何同一组波，再加腋下、肩头的牵扯。"""
        b, m = s.b, s.m
        us = np.linspace(-0.93, 0.93, 94)
        fv = [b.fold(u, 0.0, s.sg) for u in us]
        for i in range(1, 93):
            lo, hi = fv[i] < fv[i - 1] and fv[i] <= fv[i + 1], fv[i] > fv[i - 1] and fv[i] >= fv[i + 1]
            if lo or hi:
                path = [(us[i] * s.sg * -1 * float(b.W(z)), z) for z in np.linspace(0, b.za * (0.86 if lo else 0.66), 12)]
                w = (0.026 if lo else 0.013) * m
                s.wash(s.dk if lo else s.lt, lambda c: c.taper(s.q(path), w, w * 0.12), 0.006, (0.50 if lo else 0.42) * k)
        ch = float(b.W(b.za))
        for sd in (-1, 1):
            for (x0, z0, x1, z1, w, col, al) in ((.95, .010, .52, -.060, .016, s.dk, .55), (.93, -.028, .60, -.120, .012, s.dk, .42), (.96, .040, .58, .020, .012, s.dk, .38), (.90, -.008, .50, -.080, .007, s.lt, .45), (.90, -.050, .66, -.150, .006, s.lt, .35)):
                p = smooth_poly([(sd * x0 * ch, b.za + z0), (sd * (x0 + x1) / 2 * ch, b.za + (z0 + z1) / 2 - 0.012), (sd * x1 * ch, b.za + z1)], 5, False)
                s.wash(col, lambda c: c.taper(s.q(p), w * m, w * 0.15 * m), 0.0035, al * k)
        return s

    def seams(s, col, st, arm=True, hem=0.020):
        for sd in (-1, 1):
            if arm:
                s.wash(s.dk, lambda c: c.line(s.q(s.arm(sd, 0.002)), 0.006 * s.m), 0.0025, 0.7)
                s.stitch(s.arm(sd, 0.0085), st)
            s.wash(s.dk, lambda c: c.line(s.q(s.shoulder(sd, 0.002)), 0.006 * s.m), 0.003, 0.5)
            s.wash(s.dk, lambda c: c.line(s.q([(sd * float(s.b.W(z)), z) for z in np.linspace(0, s.b.za, 12)]), 0.022 * s.m), 0.007, 0.55)
        if hem:
            s.line([(-1, hem), (1, hem)], col, 0.0016)
            s.stitch([(-1, hem + 0.004), (1, hem + 0.004)], st)
        return s

    def ribs(s, z0, z1, base, dk, lt, stripes=()):
        c = s.c
        (_, y1), = s.q([(0, z0)])
        (_, y0), = s.q([(0, z1)])
        c.rect(0, y0, s.w, y1 + 2, base)
        for (a, b, col) in stripes:
            c.rect(0, y1 + (y0 - y1) * b, s.w, y1 + (y0 - y1) * a, col)
        st = 0.0085 * s.m
        for i in range(int(s.w / st) + 1):
            c.wash(dk, lambda m: m.line([(i * st, y0), (i * st, y1)], st * 0.30), 0.5, 0.55)
            c.wash(lt, lambda m: m.line([(i * st + st * 0.45, y0), (i * st + st * 0.45, y1)], st * 0.22), 0.5, 0.45)
        c.wash(dk, lambda m: m.line([(0, y0), (s.w, y0)], 0.006 * s.m), 0.0025 * s.m, 0.8)
        return s

    def put(s, A):
        A.put(f'{s.key}_{s.side}', s.c)


def sleeve_base(key, base, lt, dk, seed, elbow=0.50):
    """袖子：横向是 腋下→前→外侧→后→腋下，纵向从肩到袖口。"""
    w, h = LAYOUT[key + '_s']
    c = Cv(w, h, base)
    c.noise(dk, 0.22, 60, seed)
    c.noise(lt, 0.22, 50, seed + 1)
    c.grad(lt, 0.32, 0.0, 'v')
    c.grad(dk, 0.0, 0.22, 'v')
    c.wash(dk, lambda m: (m.rect(-4, 0, 14, h), m.rect(w - 14, 0, w + 4, h)), 9, 0.7)
    r = np.random.RandomState(seed)
    if h > 250:
        for i in range(7):                             # 肘弯的横褶
            y = h * (elbow - 0.13 + 0.045 * i)
            for x0, x1 in ((0.03, 0.30 + r.uniform(-.08, .10)), (0.70 + r.uniform(-.1, .08), 0.97)):
                sg = 1 if x0 < 0.5 else -1
                p = smooth_poly([(x0 * w, y), ((x0 + x1) / 2 * w, y + 7), (x1 * w, y + (2 if i % 2 else 14))], 5, False)
                p = p if sg > 0 else p[::-1]
                c.wash(dk, lambda m: m.taper(p, 7, 1), 2.0, 0.5)
                c.wash(lt, lambda m: m.taper([(a, b - 6) for a, b in p], 3.5, 0.6), 1.2, 0.4)
        for x in (0.18, 0.80):
            c.wash(dk, lambda m: m.taper([(x * w, h * 0.62), ((x + 0.03) * w, h * 0.90)], 3, 9), 4, 0.35)
    c.wash(dk, lambda m: m.line([(0, 2), (w, 2)], 6), 2.5, 0.6)
    return c


def cuff_rib(c, y0, base, dk, lt, stripes=()):
    w, h = c.w, c.h
    c.rect(0, y0, w, h, base)
    for a, b, col in stripes:
        c.rect(0, y0 + (h - y0) * a, w, y0 + (h - y0) * b, col)
    for i in range(0, w, 7):
        c.line([(i, y0), (i, h)], dk, 1.6)
        c.line([(i + 3, y0), (i + 3, h)], lt, 1.0)
    c.wash(dk, lambda m: m.line([(0, y0), (w, y0)], 5), 2, 0.8)


def tape(c, y0, y1, a='#E9F56A', b='#F4F8FF', e='#B9C832'):
    """反光条：荧光黄夹银。"""
    w, h = c.w, y1 - y0
    c.rect(0, y0, w, y1, a)
    c.rect(0, y0 + h * 0.28, w, y1 - h * 0.28, b)
    for x in range(-20, w + 20, 7):
        c.line([(x, y0 + h * 0.30), (x + h * 0.4, y1 - h * 0.30)], '#D3DCEC', 1.2)
    c.line([(0, y0), (w, y0)], e, 1.6)
    c.line([(0, y1), (w, y1)], e, 1.6)


def snow(m, x, y, r, w):
    for i in range(6):
        a = math.pi / 3 * i + math.pi / 6
        u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        m.line([(x, y), (x + r * u[0], y + r * u[1])], w)
        for q, l in ((0.50, 0.30), (0.76, 0.20)):
            for sg in (-1, 1):
                m.line([(x + r * q * u[0], y + r * q * u[1]), (x + r * ((q + l * 0.7) * u[0] + sg * l * 0.75 * v[0]), y + r * ((q + l * 0.7) * u[1] + sg * l * 0.75 * v[1]))], w * 0.8)


FL = [(0, 1), (0.34, 0.90), (0.52, 0.60), (0.44, 0.30), (0.26, 0.10), (0.24, -0.14), (0.06, -0.55), (-0.02, -0.98), (-0.12, -0.60), (-0.30, -0.42), (-0.28, -0.12), (-0.50, 0.24), (-0.48, 0.66), (-0.28, 0.92)]


def flame_icon(c, x, y, s, cols=('#E8402E', '#FF8A3C', '#FFE58A')):
    for k, dy, col in ((1.0, 0, cols[0]), (0.66, 0.30, cols[1]), (0.36, 0.58, cols[2])):
        c.poly([(x + px * s * k, y + s * dy + py * s * k) for px, py in smooth_poly(FL, 3)], col)


def bolt_icon(x, y, s):
    return [(x + a * s, y + b * s) for a, b in ((0.16, -1.0), (-0.52, 0.14), (-0.06, 0.14), (-0.20, 1.0), (0.54, -0.24), (0.06, -0.24), (0.42, -1.0))]


def gust(m, x, y, s, w):
    """三道卷起来的风。"""
    for dy, ln, r in ((-0.42, 0.95, 0.26), (0.0, 1.25, 0.30), (0.42, 0.75, 0.22)):
        p = [(x - s, y + dy * s), (x + (ln - 0.55) * s, y + dy * s)]
        cx, cy = p[1][0], p[1][1] - r * s * (1 if dy < 0.2 else -1)
        for i in range(1, 11):
            a = (math.pi / 2 - i * 0.44) * (1 if dy < 0.2 else -1)
            p.append((cx + r * s * math.cos(a), cy + r * s * math.sin(a)))
        m.line(p, w)


def hexp(x, y, r, a0=0.0):
    return [(x + r * math.cos(a0 + math.pi / 3 * i), y + r * math.sin(a0 + math.pi / 3 * i)) for i in range(6)]


def paint_atlas(A):
    paint_small(A)
    paint_sport(A)
    paint_runner(A)
    paint_hoodie(A)
    paint_flame(A)
    paint_rain(A)
    paint_wind(A)
    paint_blue(A)


def paint_small(A):
    # 叠好的内衬
    w, h = 320, 380
    c = Cv(w, h, '#F6EFE2')
    c.noise('#DCCFC4', 0.35, 90, 3)
    c.grad('#FFFFFF', 0.5, 0.0, 'v')
    for x0, y0, x1, y1, ww in ((20, 200, 130, 150, 12), (300, 210, 200, 160, 11), (40, 330, 120, 250, 14), (290, 340, 215, 262, 12), (150, 370, 170, 230, 9)):
        c.wash('#CDBFC8', lambda m: m.taper([(x0, y0), ((x0 + x1) / 2 + 8, (y0 + y1) / 2 + 6), (x1, y1)], ww, 1.5), 4, 0.6)
        c.wash('#FFFFFF', lambda m: m.taper([(x0 + 9, y0 - 9), ((x0 + x1) / 2 + 14, (y0 + y1) / 2 - 4), (x1, y1 - 6)], ww * 0.5, 1), 2, 0.8)
    cx, cy, rx, ry = 160, 380 * (0.5 - 0.104 / 0.30), 320 * 0.066 / 0.25, 380 * 0.036 / 0.30
    c.wash('#CFC0C6', lambda m: m.circle(cx, cy, rx + 4, 255, ry + 6), 5, 0.6)
    c.circle(cx, cy, rx, '#D9CBC6', ry=ry)
    c.wash('#B7A6B8', lambda m: m.circle(cx, cy + 14, rx - 8, 255, ry - 14), 12, 0.7)
    for sd in (-1, 1):                                 # 肩线
        p = [(cx + sd * rx * 1.02, cy - 6), (cx + sd * 120, cy + 6), (cx + sd * 160, cy + 14)]
        c.line(p, '#CBBCC0', 1.8)
        c.stitches([(a, b + 6) for a, b in p], '#BFAFB8', 1.4, 6, 4)
    c.stitches([(8, 372), (312, 372)], '#BFAFB8', 1.4, 6, 4)
    c.text(236, 150, '>_', 54, '#3FBF7F', 'monob', sx=0.86)
    for sd in (-1, 1):                                 # 折到背后的袖子在肩下压出的一道棱
        c.wash('#C9BAC6', lambda m: m.taper([(160 + sd * 150, 60), (160 + sd * 128, 190), (160 + sd * 140, 372)], 7, 2), 2.5, 0.6)
        c.wash('#FFFFFF', lambda m: m.taper([(160 + sd * 143, 60), (160 + sd * 121, 190), (160 + sd * 133, 372)], 4, 1), 1.2, 0.9)
    A.put('top', c)
    c = Cv(240, 50, '#F1E8DA')
    c.grad('#FFFFFF', 0.6, 0.0, 'v')
    c.grad('#C9B9C8', 0.0, 0.6, 'v')
    A.put('topside', c)
    c = Cv(330, 90, '#E9F5EC')
    c.rect(0, 0, 330, 7, '#3FBF7F')
    c.rect(0, 83, 330, 90, '#3FBF7F')
    c.rect(18, 20, 88, 70, '#3FBF7F', 8)
    c.text(53, 45, '初始', 27, '#FFFFFF', 'bold')
    c.text(196, 34, '普通内衬', 32, '#2A6E50', 'bold')
    c.text(196, 63, '100% 棉 · 贴身穿', 16, '#5C8F78', 'bold')
    A.put('paper', c)
    # 拉链：一格上下能对接
    for name, tp, th, hi in (('zip', '#4A5478', '#C9D0E6', '#FFFFFF'), ('zipg', '#1F2342', '#F0B64A', '#FFF1B0')):
        c = Cv(40, 48, tp)
        c.rect(0, 0, 4, 48, dark(tp, 0.25))
        c.rect(36, 0, 40, 48, dark(tp, 0.25))
        for i in range(7):
            y = i * 8
            c.rect(12, y - 2, 21, y + 2, th, 1)
            c.rect(19, y + 2, 28, y + 6, th, 1)
            c.line([(12, y - 1.4), (20, y - 1.4)], hi, 1)
            c.line([(20, y + 2.6), (28, y + 2.6)], hi, 1)
        A.put(name, c)
    c = Cv(80, 56, '#FBFBFF')
    c.rect(0, 0, 80, 5, '#3FBF7F')
    c.text(40, 21, '潜川学园', 16, '#3A4670', 'bold')
    c.text(40, 42, '洗护 30°  L', 11, '#7A83A8', 'bold')
    A.put('label', c)


def paint_sport(A):
    nv, nk, lk = '#3055A6', '#1D3272', '#6C94DE'
    for side in 'fb':
        p = Pn('sport', side, nv, lk, nk, 11)
        z = p.b.za
        yk = [(-0.3, z + .100), (0, z + (.030 if side == 'f' else .066)), (0.3, z + .100)]
        p.poly(yk + [(0.3, 0.7), (-0.3, 0.7)], '#F3F7FF')
        for d, col, w in ((0.0, '#F3F7FF', .004), (-.015, '#8CC4F2', .018), (-.030, '#F3F7FF', .005)):
            p.line([(x, q + d) for x, q in yk], col, w)
        for sd in (-1, 1):                             # 侧片
            e = [(.268, .06), (.206, .075), (.214, .18), (.206, .30), (.232, z - .004), (.268, z)]
            p.poly([(sd * x, q) for x, q in e], '#8CC4F2')
            p.line([(sd * x, q) for x, q in e[1:5]], '#F3F7FF', .005, 4)
        if side == 'f':
            for sd in (-1, 1):                         # 斜插袋
                a, b = (sd * .118, .235), (sd * .166, .122)
                p.line([a, b], nk, .013)
                p.line([a, b], '#F3F7FF', .0055)
                p.stitch([(a[0] - sd * .010, a[1]), (b[0] - sd * .010, b[1])], '#9DB8EC')
            x, q = .112, .398
            p.circle(x, q, .0265, '#F3F7FF').circle(x, q, .0235, '#2A4A94').circle(x, q, .0205, '#8CC4F2')
            p.text(x, q, '川', .029, '#FFFFFF', 'serifb')
            p.text(-.118, .398, '潜川学园', .023, '#F3F7FF')
            p.text(-.118, .376, 'QIANCHUAN', .0125, '#A9D4F6')
        else:
            p.text(0, z - .012, '潜川学园', .066, '#F3F7FF')
            p.text(0, z - .066, '田 径 部', .034, '#8CC4F2')
            p.line([(-.115, z - .092), (.115, z - .092)], '#F3F7FF', .003)
            p.text(0, z - .110, 'TRACK & FIELD', .021, '#F3F7FF')
        p.drape().seams(nk, '#9DB8EC', hem=0)
        p.ribs(0, .052, nv, nk, lk, ((.30, .44, '#F3F7FF'), (.54, .68, '#8CC4F2')))
        p.put(A)
    c = sleeve_base('sport', nv, lk, nk, 14)
    w, h = c.w, c.h
    for a, b, col in ((.385, .425, '#F3F7FF'), (.440, .560, '#8CC4F2'), (.575, .615, '#F3F7FF')):
        c.rect(a * w, 0, b * w, h, col)
    for y in (0.40, 0.47, 0.54, 0.61):
        c.wash('#3E5FA8', lambda m: m.taper([(w * .37, h * y + 8), (w * .50, h * y), (w * .62, h * y + 9)], 6, 1), 2.5, 0.45)
    cuff_rib(c, h * .895, nv, nk, lk, ((.32, .46, '#F3F7FF'), (.56, .70, '#8CC4F2')))
    A.put('sport_s', c)
    c = Cv(300, 90, '#F3F7FF')
    c.rect(0, 44, 300, 90, nv)
    c.rect(0, 62, 300, 68, '#F3F7FF')
    c.rect(0, 52, 300, 58, '#8CC4F2')
    c.grad('#C3CBE8', 0.6, 0.0, 'v', (0, 0, 300, 40))
    for i in range(0, 300, 6):
        c.line([(i, 44), (i, 90)], nk, 1)
    A.put('sport_c', c)


def paint_runner(A):
    bs, lt, dk = '#F4FAFF', '#FFFFFF', '#A9BEE4'
    for side in 'fb':
        p = Pn('runner', side, bs, lt, dk, 21)
        z = p.b.za
        p.poly([(-.3, .7), (.3, .7), (.3, z + .02), (-.3, z - .10)], '#5CC3F0')
        p.c.wash('#2F8FE0', lambda m: m.poly(p.q([(-.3, .7), (.3, .7), (.3, z + .13), (-.3, z + .05)])), 0.02 * p.m, 0.75)
        for d, col, wd in ((-.010, '#C9F25C', .014), (-.034, '#26407E', .020), (-.056, '#C9F25C', .006)):
            p.line([(-.3, z - .10 + d), (.3, z + .02 + d)], col, wd)
        for sd in (-1, 1):                             # 网眼侧片
            e = [(.27, 0), (.196, 0), (.190, .12), (.198, .26), (.222, z), (.27, z)]
            p.poly([(sd * x, q) for x, q in e], '#26407E')
            for q in np.arange(.008, z, .011):
                for i in range(6):
                    p.circle(sd * (.200 + .011 * i + (.0055 if int(q / .011) % 2 else 0)), q, .0024, '#5CC3F0')
            p.line([(sd * x, q) for x, q in e[1:5]], '#C9F25C', .004, 4)
        if side == 'f':
            p.text(-.098, .438, '轻跑', .036, '#FFFFFF', 'bold')
            p.wash('#FFFFFF', lambda m: gust(m, *p.q([(.108, .436)])[0], .030 * p.m, .0052 * p.m), 0.0003, 1)
        else:
            p.text(0, z + .040, '轻跑', .070, '#FFFFFF')
            p.line([(-.10, .30), (.10, .30)], '#DCE5F4', .012)
            p.text(0, .25, 'LIGHT RUN', .034, '#26407E')
        p.drape(.9).seams('#7F9CCB', '#9FB6DC', hem=.016)
        p.put(A)
    w, h = LAYOUT['runner_s']
    c = Cv(w, h, '#3FA6EA')
    c.grad('#8FDBFA', 0.7, 0.0, 'v')
    c.wash('#26407E', lambda m: (m.rect(-4, 0, 12, h), m.rect(w - 12, 0, w + 4, h)), 9, 0.5)
    c.poly([(0, h * .78), (w, h * .78), (w, h), (0, h)], '#26407E')
    c.rect(0, h * .74, w, h * .79, '#C9F25C')
    c.stitches([(0, h * .92), (w, h * .92)], '#8FDBFA', 1.4, 6, 4)
    for x in (.16, .34, .66, .84):
        c.wash('#2A79C4', lambda m: m.taper([(x * w, 4), ((x + .04) * w, h * .68)], 9, 2), 4, 0.5)
    A.put('runner_s', c)
    c = Cv(300, 90, '#26407E')
    c.rect(0, 40, 300, 46, '#C9F25C')
    c.grad('#4A66A8', 0.6, 0.0, 'v', (0, 46, 300, 90))
    A.put('runner_c', c)
    # 短裤（一条裤腿一圈）：腋下→前→外侧→后
    w, h = LAYOUT['shorts']
    c = Cv(w, h, '#2B4688')
    c.noise('#1B2E62', 0.4, 50, 25)
    c.grad('#4F72C0', 0.5, 0.0, 'v')
    c.rect(w * .44, 0, w * .56, h, '#5CC3F0')
    c.rect(w * .415, 0, w * .435, h, '#C9F25C')
    c.rect(w * .565, 0, w * .585, h, '#C9F25C')
    for x in (.10, .20, .31, .72, .84):
        c.wash('#16264F', lambda m: m.taper([(x * w, h), ((x + .02) * w, h * .2)], 11, 2), 4, 0.6)
        c.wash('#6F92DC', lambda m: m.taper([((x + .045) * w, h), ((x + .05) * w, h * .35)], 5, 1), 2, 0.5)
    c.rect(0, h - 16, w, h - 11, '#F1F6FF')
    for i in range(3):                                 # 左右裤腿镜像共用，只画对称的斜杠
        c.line([(w * (.17 + .05 * i), h * .80), (w * (.20 + .05 * i), h * .66)], '#F1F6FF', 4)
    A.put('shorts', c)
    # 号码布
    c = Cv(230, 160, '#FFFFFF')
    c.rect(0, 0, 230, 36, '#F07FA8')
    c.text(115, 18, '镜原樱花马拉松', 23, '#FFFFFF', 'bold')
    c.text(115, 86, '0333', 74, '#26407E', 'bold')
    c.rect(0, 132, 230, 160, '#F6C6D6')
    c.text(115, 146, '第 3 组   潜川学园', 17, '#A83A6A', 'bold')
    for x in (12, 218):
        for y in (46, 122):
            c.circle(x, y, 4, '#D5DBEA')
    A.put('bib', c)


def paint_hoodie(A):
    bs, lt, dk = '#A8D3F3', '#E4F5FF', '#6B94D0'
    for side in 'fb':
        p = Pn('hoodie', side, bs, lt, dk, 31)
        z = p.b.za
        if side == 'f':
            p.poly([(-.3, .7), (.3, .7), (.3, z + .036), (-.3, z + .036)], '#F8FBFF')
            for x in np.arange(-.29, .30, .029):       # 雪线：一排小三角
                p.poly([(x, z + .037), (x + .0145, z + .018), (x + .029, z + .037)], '#F8FBFF')
            p.line([(-.3, z + .062), (.3, z + .062)], '#6FA8E6', .005)
            for x in np.arange(-.285, .30, .038):
                p.poly([(x - .008, z + .080), (x, z + .092), (x + .008, z + .080), (x, z + .068)], '#6FA8E6')
            p.wash('#FFFFFF', lambda m: snow(m, *p.q([(0, z - .070)])[0], .062 * p.m, .0078 * p.m), 0.0003, 1)
        else:
            p.wash('#FFFFFF', lambda m: snow(m, *p.q([(0, z - .100)])[0], .088 * p.m, .011 * p.m), 0.0003, 1)
            p.text(0, .110, '加绒 · 零下也不关机', .026, '#3E6CB4')
        p.drape(.9).seams(dk, '#F4FBFF', hem=0)
        p.ribs(0, .064, '#F8FBFF', '#B4C6E8', '#FFFFFF', ((.40, .58, '#6FA8E6'),))
        p.put(A)
    c = sleeve_base('hoodie', bs, lt, dk, 34)
    w, h = c.w, c.h
    c.rect(0, 0, w, h * .10, '#F8FBFF')
    for i in range(12):
        c.poly([(i * w / 12, h * .099), ((i + .5) * w / 12, h * .135), ((i + 1) * w / 12, h * .099)], '#F8FBFF')
    for y in (.70, .73):
        c.rect(0, h * y, w, h * (y + .014), '#F8FBFF')
    cuff_rib(c, h * .88, '#F8FBFF', '#B4C6E8', '#FFFFFF', ((.40, .58, '#6FA8E6'),))
    A.put('hoodie_s', c)
    # 帽子：下半外布，上半绒里
    c = Cv(320, 170, bs)
    c.grad(dk, 0.0, 0.5, 'v', (0, 95, 320, 170))
    c.grad(lt, 0.8, 0.0, 'v', (0, 90, 320, 130))
    c.stitches([(0, 100), (320, 100)], '#F4FBFF', 1.6, 7, 5)
    c.rect(0, 0, 320, 86, '#FFF8EC')
    r = np.random.RandomState(3)
    for i in range(190):
        x, y = r.uniform(0, 320), r.uniform(2, 82)
        c.circle(x, y, r.uniform(4, 8), ('#FBF1E2', '#FFFDF8', '#F1E4D6')[i % 3])
    c.im = c.im.filter(ImageFilter.GaussianBlur(1.5))
    c.d = ImageDraw.Draw(c.im)
    c.grad('#CDB9C4', 0.55, 0.0, 'v', (0, 0, 320, 60))
    A.put('hoodie_c', c)
    c = Cv(250, 150, '#B4DBF6')
    c.grad(lt, 0.6, 0.0, 'v')
    c.grad(dk, 0.0, 0.35, 'v')
    for x in (60, 105, 150, 190):
        c.wash(dk, lambda m: m.taper([(x, 150), (x + (125 - x) * .12, 70)], 13, 2), 5, 0.45)
    e = [(6, 144), (244, 144), (244, 66), (172, 6), (78, 6), (6, 66), (6, 144)]
    c.stitches(e, '#FFFFFF', 2, 7, 5)
    c.line([(3, 66), (75, 3)], '#F8FBFF', 8)
    c.line([(247, 66), (175, 3)], '#F8FBFF', 8)
    c.text(125, 92, '−18℃', 34, '#FFFFFF', 'bold')
    A.put('pock_h', c)


def paint_flame(A):
    bs, lt, dk, nv = '#F27B2E', '#FFB56A', '#B8442E', '#2E3E74'
    for side in 'fb':
        p = Pn('flame', side, bs, lt, dk, 41)
        z = p.b.za
        yk = [(-.3, z + .085), (-.10, z + .050), (.10, z + .050), (.3, z + .085)]
        p.poly(yk + [(.3, .75), (-.3, .75)], nv)
        p.c.grad('#5A70B4', 0.6, 0.0, 'v', (0, 0, p.w, p.h * .22))
        p.line(yk, '#E9F56A', .006)
        p.stitch([(x, q + .008) for x, q in yk], '#9FB0E4')
        for sd in (-1, 1):
            p.poly([(sd * .28, 0), (sd * .225, 0), (sd * .219, .16), (sd * .222, z), (sd * .28, z)], nv)
        p.drape(.8)
        for q0, q1 in ((.262, .300), (.030, .062)):
            y1, y0 = p.q([(0, q0)])[0][1], p.q([(0, q1)])[0][1]
            tape(p.c, y0, y1)
        if side == 'f':
            for sd in (-1, 1):
                y = p.q([(0, .300)])[0][1]
                x = p.q([(sd * .172, 0)])[0][0]
                p.c.rect(x - .015 * p.m, 0, x + .015 * p.m, y, '#E9F56A')
                p.c.rect(x - .008 * p.m, 0, x + .008 * p.m, y, '#F4F8FF')
                p.c.line([(x - .015 * p.m, 0), (x - .015 * p.m, y)], '#B9C832', 1.4)
                p.c.line([(x + .015 * p.m, 0), (x + .015 * p.m, y)], '#B9C832', 1.4)
        else:
            (x, y), = p.q([(0, z + .098)])
            p.text(0, z - .030, '阻燃作业', .070, '#FFF4E0')
            flame_icon(p.c, x, y, .036 * p.m)
            p.text(0, z - .085, 'FLAME RETARDANT', .022, '#FFF4E0')
            p.text(0, .165, '着火也不慌', .042, nv)
        p.seams(dk, '#FFD9A8', hem=.016)
        p.put(A)
    c = sleeve_base('flame', bs, lt, dk, 44)
    w, h = c.w, c.h
    c.rect(0, 0, w, h * .13, nv)
    c.rect(0, h * .13, w, h * .14, '#E9F56A')
    tape(c, h * .60, h * .675)
    c.rect(0, h * .90, w, h, nv)
    c.stitches([(0, h * .915), (w, h * .915)], '#9FB0E4', 1.6, 7, 5)
    c.rect(w * .30, h * .92, w * .46, h * .98, '#E9F56A', 3)
    A.put('flame_s', c)
    c = Cv(300, 90, nv)
    c.grad('#5A70B4', 0.7, 0.0, 'v', (0, 44, 300, 90))
    c.rect(0, 0, 300, 40, '#F27B2E')
    c.grad('#B8442E', 0.7, 0.0, 'v', (0, 0, 300, 40))
    c.stitches([(0, 80), (300, 80)], '#9FB0E4', 1.8, 7, 5)
    A.put('flame_c', c)
    c = Cv(140, 150, '#F58A3E')
    c.grad(lt, 0.6, 0.0, 'v')
    c.grad(dk, 0.0, 0.45, 'v')
    c.stitches([(8, 0), (8, 142), (132, 142), (132, 0)], '#FFE3BC', 2, 7, 5)
    c.wash(dk, lambda m: m.taper([(50, 150), (58, 60)], 12, 2), 5, 0.5)
    c.wash(dk, lambda m: m.taper([(98, 150), (92, 70)], 10, 2), 5, 0.45)
    A.put('pock_f', c)
    c = Cv(140, 60, nv)
    c.grad('#5A70B4', 0.8, 0.0, 'v')
    c.stitches([(6, 0), (6, 53), (134, 53), (134, 0)], '#9FB0E4', 2, 7, 5)
    A.put('flap', c)
    c = Cv(120, 120, '#FFF4E0')
    c.rect(5, 5, 115, 115, None, 12, '#E8402E', 4)
    flame_icon(c, 60, 44, 30)
    c.text(60, 97, '阻燃', 27, '#C2331F', 'bold')
    A.put('patch', c)


def paint_rain(A):
    bs, lt, dk, bk = '#FFC933', '#FFF1A6', '#E08A1E', '#3A4366'
    for side in 'fb':
        p = Pn('rain', side, bs, lt, dk, 51)
        z = p.b.za
        p.drape(1.0)
        if side == 'f':
            p.line([(-.4, z + .022), (.4, z + .022)], dk, .003)
            p.wash('#FFFDEB', lambda m: m.line(p.q([(-.4, z + .018), (.4, z + .018)]), .003 * p.m), .0006, .8)
        for x0, z0, x1, z1, w in ((-.165, z + .060, -.200, .46, .015), (-.215, .40, -.236, .10, .013), (.120, z + .075, .140, z - .02, .010), (.196, .36, .214, .12, .011), (-.120, .30, -.128, .10, .007)):
            p.wash('#FFFFFF', lambda m: m.taper(p.q([(x0, z0), ((x0 + x1) / 2 - .006, (z0 + z1) / 2), (x1, z1)]), w * p.m, w * .3 * p.m), .0012, .85)
        y1, y0 = p.q([(0, .052)])[0][1], p.q([(0, .092)])[0][1]
        p.c.rect(0, y0, p.w, y1, '#E6EDF8')
        for x in range(-20, p.w + 20, 8):
            p.c.line([(x, y0), (x + 14, y1)], '#C6D2E8', 1.6)
        p.c.line([(0, y0), (p.w, y0)], '#A8B6D4', 1.6)
        p.c.line([(0, y1), (p.w, y1)], '#A8B6D4', 1.6)
        p.c.rect(0, p.q([(0, .018)])[0][1], p.w, p.h, bk)
        if side == 'b':
            x, y = p.q([(0, z + .015)])[0]
            r = .100 * p.m
            tri = [(x, y - r), (x + r * .92, y + r * .62), (x - r * .92, y + r * .62)]
            p.c.poly(tri, bk)
            p.c.line(tri + [tri[0]], bk, 14)
            p.c.poly([(x + (a - x) * .86, y + (b - y) * .86) for a, b in tri], '#FFE36A')
            p.c.poly(bolt_icon(x, y + r * .10, r * .46), bk)
            p.text(0, z - .105, '绝缘雨衣', .062, bk)
            p.text(0, z - .155, '雷雨天也能上课', .028, bk)
        p.seams(dk, '#FFF1A6', hem=0)
        p.put(A)
    c = sleeve_base('rain', bs, lt, dk, 54)
    w, h = c.w, c.h
    for x, a, b, ww in ((.16, .10, .52, 11), (.36, .22, .80, 9), (.66, .08, .60, 10), (.88, .30, .85, 8)):
        c.wash('#FFFFFF', lambda m: m.taper([(x * w, a * h), ((x + .02) * w, (a + b) / 2 * h), (x * w, b * h)], ww, 2), 1.4, 0.8)
    c.rect(0, h * .72, w, h * .765, '#E6EDF8')
    c.line([(0, h * .72), (w, h * .72)], '#A8B6D4', 1.6)
    c.line([(0, h * .765), (w, h * .765)], '#A8B6D4', 1.6)
    c.rect(0, h * .93, w, h, bk)
    A.put('rain_s', c)
    c = Cv(320, 170, bs)
    c.grad(dk, 0.0, 0.6, 'v', (0, 95, 320, 170))
    c.wash('#FFFFFF', lambda m: (m.line([(30, 108), (120, 108)], 6), m.line([(200, 110), (292, 110)], 6)), 1.6, 0.9)
    c.rect(0, 78, 320, 92, bk)
    c.rect(0, 0, 320, 80, '#F0A92A')
    c.grad('#B4642A', 0.75, 0.0, 'v', (0, 0, 320, 70))
    A.put('rain_c', c)
    c = Cv(120, 120, '#FFE36A')
    c.rect(4, 4, 116, 116, None, 14, bk, 6)
    c.poly(bolt_icon(60, 48, 34), bk)
    c.text(60, 98, '绝缘', 25, bk, 'bold')
    A.put('tagr', c)


def paint_wind(A):
    wh, mt, md, sl, sk = '#F4F8FF', '#74DCC0', '#2FA98C', '#5F7CB4', '#33477E'
    for side in 'fb':
        p = Pn('wind', side, wh, '#FFFFFF', '#A5B4DA', 61)
        z = p.b.za
        up_ = [(-.3, z - .010), (-.06, z - .085), (.06, z - .085), (.3, z - .010)]
        p.poly(up_ + [(.3, .72), (-.3, .72)], mt)
        p.c.grad('#C4FBE8', 0.75, 0.0, 'v', (0, 0, p.w, p.h * .30))
        lo_ = [(-.3, .235), (0, .120), (.3, .235)]
        p.poly(lo_ + [(.3, 0), (-.3, 0)], sl)
        p.line(up_, wh, .010).line([(x, q - .013) for x, q in up_], md, .005)
        p.line(lo_, md, .005).line([(x, q - .012) for x, q in lo_], wh, .006)
        p.drape(.9)
        if side == 'f':
            for sd in (-1, 1):
                a, b = (sd * .106, .285), (sd * .168, .150)
                p.line([a, b], sk, .012).line([a, b], '#DDE5F6', .004)
        else:
            p.wash('#FFFFFF', lambda m: gust(m, *p.q([(0, z + .040)])[0], .090 * p.m, .015 * p.m), .0003, 1)
            p.text(0, z - .140, '逆风局专用', .044, sk)
        p.seams(md, '#E9FFF8', hem=.022)
        p.c.rect(0, p.q([(0, .020)])[0][1], p.w, p.h, sk)
        p.put(A)
    c = sleeve_base('wind', mt, '#C4FBE8', md, 64)
    w, h = c.w, c.h
    c.poly([(0, h * .46), (w * .5, h * .60), (w, h * .46), (w, h), (0, h)], wh)
    c.poly([(0, h * .72), (w * .5, h * .82), (w, h * .72), (w, h), (0, h)], sl)
    for y0, y1, col in ((.46, .60, md), (.72, .82, md)):
        c.line([(0, h * y0), (w * .5, h * y1), (w, h * y0)], col, 4)
    for y in (.52, .58, .64):
        c.wash('#A5B4DA', lambda m: (m.taper([(4, h * y), (w * .3, h * (y + .05))], 7, 1), m.taper([(w - 4, h * y), (w * .7, h * (y + .05))], 7, 1)), 2.5, 0.6)
    c.rect(0, h * .93, w, h, sk)
    c.rect(w * .28, h * .895, w * .52, h * .935, '#F4F8FF', 3)
    A.put('wind_s', c)
    for nm in ('wfl', 'wfr'):
        c = Cv(210, 200, mt)
        c.noise(md, 0.25, 60, 66)
        c.grad('#D2FFF0', 0.8, 0.0, 'v')
        c.grad(md, 0.0, 0.40, 'v')
        for x0, x1, ww, col in ((40, 60, 9, md), (150, 130, 10, md), (56, 74, 5, '#D2FFF0'), (138, 120, 5, '#D2FFF0')):
            c.wash(col, lambda m: m.taper([(x0, 6), (x1, 120)], ww, 2), 3, 0.45)
        c.stitches([(8, 0), (8, 192), (202, 192), (202, 0)], '#F1FFFB', 1.9, 7, 5)
        if nm == 'wfl':
            c.text(96, 118, '防风', 46, '#FFFFFF', 'bold', stroke=1.2, sfill='#238A74')
            c.text(96, 156, 'WIND STOP', 18, '#17695A', 'bold')
        else:
            c.wash('#238A74', lambda m: gust(m, 107, 130, 42, 11), 0.6, 0.9)
            c.wash('#FFFFFF', lambda m: gust(m, 107, 130, 42, 7.5), 0.3, 1)
        A.put(nm, c)
    c = Cv(300, 90, mt)
    c.rect(0, 44, 300, 58, wh)
    c.rect(0, 58, 300, 61, md)
    c.grad(md, 0.0, 0.5, 'v', (0, 61, 300, 90))
    c.rect(0, 0, 300, 42, sl)
    c.grad(sk, 0.7, 0.0, 'v', (0, 0, 300, 40))
    A.put('wind_c', c)


AMB, AML, AMD = '#FFB23C', '#FFE79A', '#C46A1E'


def paint_blue(A):
    bs, lt, dk = '#39427E', '#7684D0', '#1B1E48'
    for side in 'fb':
        p = Pn('blue', side, bs, lt, dk, 71)
        z = p.b.za
        p.drape(1.15)
        r = .0235                                      # 下摆往上散开的六角滤光片
        for i in range(-9, 10):
            for j in range(0, 14):
                x, q = i * r * 1.5, .040 + j * r * math.sqrt(3) + (r * math.sqrt(3) / 2 if i % 2 else 0)
                k = max(0.0, 1 - q / .42)
                if k <= 0:
                    continue
                (px, py), = p.q([(x, q)])
                hx = hexp(px, py, r * p.m * .93)
                v = ((i * 7 + j * 13) % 5) / 4
                p.c.wash(AMB if v > .7 else '#6A78CC', lambda m: m.poly(hexp(px, py, r * p.m * .84)), 1.0, k * (.75 if v > .7 else .22 + .30 * v))
                p.c.wash(AML, lambda m: m.line(hx + [hx[0]], 1.7), .4, .25 + .75 * k)
        p.wash(AMB, lambda m: m.line(p.q([(-.4, .014), (.4, .014)]), .010 * p.m), .003, .9)
        p.line([(-.4, .014), (.4, .014)], AML, .005)
        if side == 'f':
            for sd in (-1, 1):
                p.wash(AMB, lambda m: m.line(p.q([(sd * .046, 0), (sd * .046, z + .06)]), .008 * p.m), .003, .8)
                p.line([(sd * .046, 0), (sd * .046, z + .06)], AML, .0034)
                a, b = (sd * .122, .490), (sd * .176, .360)
                p.line([a, b], dk, .018).line([a, b], '#EDB24A', .0045)
        else:
            p.line([(0, 0), (0, .50)], dk, .006)
            (x, y), = p.q([(0, z + .030)])
            for q, col in ((.108, '#EDB24A'), (.101, dk), (.094, AMB), (.066, '#2A2F66')):
                p.c.poly(hexp(x, y, q * p.m), col)
            p.c.wash('#FFF3C4', lambda m: m.poly(hexp(x, y, .080 * p.m)), .010 * p.m, .55)
            p.c.poly(hexp(x, y, .058 * p.m), '#2A2F66')
            for a in (-.5, 0, .5):                     # 三束蓝光被挡住
                p.c.line([(x - .050 * p.m, y + a * .040 * p.m), (x - .006 * p.m, y + a * .040 * p.m)], '#7FB6FF', 5)
            p.c.line([(x + .006 * p.m, y - .040 * p.m), (x + .006 * p.m, y + .040 * p.m)], AML, 7)
            p.text(0, z - .105, '防蓝光', .056, AML)
            p.text(0, z - .148, 'BLUE LIGHT CUT', .021, '#EDB24A')
        p.seams(dk, '#8E9AE0', hem=0)
        p.put(A)
    c = sleeve_base('blue', bs, lt, dk, 74)
    w, h = c.w, c.h
    c.wash(AMB, lambda m: m.line([(w * .5, 0), (w * .5, h)], 9), 4, .8)
    c.line([(w * .5, 0), (w * .5, h)], AML, 4)
    c.rect(0, h * .84, w, h, '#2A2F66')
    c.rect(0, h * .84, w, h * .85, '#EDB24A')
    for i in range(12):
        x, y = (i + .5) * w / 12, h * (.895 if i % 2 else .935)
        c.poly(hexp(x, y, 10), AMB if i % 3 == 0 else '#5966B4')
        hx = hexp(x, y, 11)
        c.line(hx + [hx[0]], AML, 1.6)
    c.rect(0, h * .985, w, h, AML)
    A.put('blue_s', c)
    c = Cv(300, 90, bs)
    c.grad(lt, 0.7, 0.0, 'v', (0, 46, 300, 70))
    c.rect(0, 43, 300, 50, '#EDB24A')
    c.rect(0, 0, 300, 43, '#FFB23C')
    c.grad('#A8501E', 0.85, 0.0, 'v', (0, 0, 300, 43))
    for i in range(0, 300, 22):
        for j in (12, 31):
            c.line(hexp(i + (11 if j > 20 else 0), j, 11) + [hexp(i + (11 if j > 20 else 0), j, 11)[0]], '#FFE79A', 1.4)
    A.put('blue_c', c)
    c = Cv(100, 100, AMB)
    for i in range(14):
        t = i / 13
        c.poly(hexp(50, 50, 58 * (1 - .8 * t)), mix('#F08A1E', '#FFF6D0', t))
    c.wash('#FFFFFF', lambda m: m.poly([(18, 40), (52, 12), (64, 20), (26, 52)]), 1.5, .7)
    A.put('hexa', c)
    c = Cv(300, 50, '#2A2F66')
    c.grad('#5A66B0', 0.6, 0.0, 'v')
    c.rect(0, 0, 300, 5, '#EDB24A')
    c.rect(0, 45, 300, 50, '#EDB24A')
    for i in range(0, 300, 20):
        c.circle(i + 10, 25, 3, '#EDB24A')
    A.put('belt', c)
    c = Cv(220, 200, '#454F92')
    c.grad(lt, 0.6, 0.0, 'v')
    c.grad(dk, 0.0, 0.4, 'v')
    c.wash(dk, lambda m: m.taper([(150, 0), (170, 190)], 8, 16), 7, .45)
    c.wash(lt, lambda m: m.taper([(120, 0), (128, 170)], 5, 9), 4, .45)
    c.stitches([(9, 0), (9, 190), (211, 190), (211, 0)], '#A9B4F0', 1.8, 7, 5)
    A.put('cape', c)
    c = Cv(80, 80, '#EDB24A')
    c.grad('#FFF1B0', 0.8, 0.0, 'v')
    c.grad('#B4692A', 0.0, 0.6, 'v')
    A.put('buckle', c)


# ------------------------------------------------------------------ 衣架和成衣

WOOD = metal_stops('#E8B878', '#FFE2B0', '#B07A4C', '#8A5638')


def hanger(A, b, ramp, hook, mat=MT, glow=None):
    """衣架：弯钩 + 肩梁。肩梁两头藏在肩膀里，只做领口看得见的一段。"""
    L = b.L
    P = []
    pts = [(x, 0, L - 0.030 - 0.020 * (abs(x) / 0.13) ** 1.5) for x in (-0.128, -0.085, -0.045, 0, 0.045, 0.085, 0.128)]
    P.append(tube(pts, [(0.0050, 0.0075), (0.0058, 0.0090), (0.0062, 0.0100), (0.0066, 0.0125), (0.0062, 0.0100), (0.0058, 0.0090), (0.0050, 0.0075)], 8, mat, ramp, up=(0, 1, 0), name='hanger'))
    r, zc = 0.0215, L + 0.050 + b.up
    path = [(0, 0, L - 0.022), (0, 0, L + 0.008 + b.up * 0.5), (0.0015, 0, L + 0.020 + b.up)]
    path += [(r * math.sin(math.radians(a)) + 0.0, 0, zc - r * math.cos(math.radians(a))) for a in (25, 55, 85, 115, 145, 175, 205, 235, 262)]
    P.append(tube(path, 0.0025, 5, MT, hook, up=(0, 1, 0), name='hook'))
    P.append(lathe([(MT, hook), (0, 0.0060), (0.0064, 0.0036), (0.0064, -0.0044), (0, -0.0060)], 8, ang=50, name='ferrule').move(0, 0, L - 0.015))
    return P


def label(A, b, dz=0.050):
    z = b.L - b.nb - dz
    top = b.neck()[3 * NK][2]                            # 后领正中；和 shell() 里衬的算法一致
    t = (top - z) / (top - (b.L - b.nf - 0.070))
    y = max(0.012, (b.y(0, z, 1) - 0.005) * (1 - 0.12 * t))
    return cbox(0.034, 0.0016, 0.024, 0.0004, CF, A['label'], name='label').move(0, y - 0.0004, z)


LONG_O = [(0, 0), (.040, -.020), (.090, -.095), (.120, -.215), (.144, -.380), (.160, -.552)]
LONG_I = [(0, 0), (.012, -.035), (.020, -.120), (.030, -.232), (.036, -.340)]
LONG_T = [.03, .075, .13, .20, .29, .39, .49, .59, .70, .84, 1.0]
LONG_D = [(0, .046), (.12, .052), (.35, .052), (.6, .046), (1, .040)]


def sleeves(b, A, key, lin, O=LONG_O, I=LONG_I, T=LONG_T, D=LONG_D, rad=None, mat=CF, k=1.0, **kw):
    P = []
    for sd in (-1, 1):
        o = [(x * k + (.006 * i / 5 if sd > 0 else 0), z) for i, (x, z) in enumerate(O)]
        P += b.sleeve(sd, o, I, D, A[key + '_s'], lin, T, rad, mat=mat, fwd=.020 if sd < 0 else .030, **kw)
    return P


def finish(P, b, hard=()):
    """下摆随风：越往下摆得越多，最多 0.3；衣架和挂件不动。"""
    L = b.L
    w = lambda p: 0.28 * max(0.0, 1 - max(0.0, p[2]) / L) ** 1.5
    for p in P:
        if p.name not in ('hanger', 'hook', 'ferrule'):
            p.wind = w
    z = min(p.v[:, 2].min() for p in P)
    return move(P, 0, 0, -z)


def puller(A, b, x, z, rect, ln=0.020, mat=MT, off=0.004):
    y = b.y(x, z) - off
    return [cbox(0.0084, 0.0046, 0.0104, 0.0012, mat, rect, name='slider').move(x, y, z),
            plate(rrect(0.0070, ln, 0.0026, 1), -0.0011, 0.0011, 0.0004, mat, rect, name='pull', bevel_back=0, holes=[ngon(0.0019, 4, math.pi / 4) + np.array([0, -ln * .28])]).rot('x', -6).move(x, y - 0.0028, z - 0.0040 - ln * 0.5)]


def wear_inner(A):
    P = []
    W, D = 0.250, 0.300
    top, side = A['top'], A['topside']
    r_ = np.random.RandomState(4)

    def slab(w, d, z0, z1, x, y, puff, tx, seed):
        h = z1 - z0
        ph = r_.uniform(0, 6, 4)
        rings = []
        for t, k, e in ((0, .30, .010), (.010, .72, .0035), (.030, 1, 0), (.14, 1, 0), (.28, 1, 0), (.42, 1, 0), (.56, 1, 0), (.70, 1, 0), (.84, 1, 0), (.970, 1, 0), (.990, .72, .0035), (1, .30, .010)):
            yy = -d / 2 + d * t
            hw = w / 2 - e + 0.0014 * math.sin(yy * 40 + ph[0])
            q, zm, hh = [], (z0 + z1) / 2, h / 2 * k
            for a in (-90, -50, -10, 30, 68):
                q.append((hw - hh + hh * math.cos(math.radians(a)), zm + hh * math.sin(math.radians(a))))
            for u in (.66, .33, 0, -.33, -.66):
                q.append((u * hw, zm + hh + puff * k * (math.sin(u * 5 + ph[1] + yy * 14) + .6 * math.sin(yy * 33 + ph[2] + u * 3))))
            for a in (112, 150, 190, 230, 270):
                q.append((-(hw - hh) + hh * math.cos(math.radians(a)), zm + hh * math.sin(math.radians(a))))
            rings.append([(px + x, yy + y, pz) for px, pz in q])
        p = loft(rings, CF, side, cap0=(CF, side), cap1=(CF, side), ang=70, name='fold')

        def uvf(p_, n):
            if n[2] > 0.55 and tx is not None:
                return tx((p_[0] - x) / w + .5, (p_[1] - y) / d + .5)
            return side(min(1, max(0, (p_[0] - x) / w + .5 if abs(n[1]) > .5 else (p_[1] - y) / d + .5)), min(1, max(0, (p_[2] - z0) / h)))
        return p.map_uv(uvf)
    P.append(slab(W * .985, D * .975, 0, .0150, .001, .002, .0006, None, 1))
    P.append(slab(W * .965, D * .960, .0148, .0275, -.002, .005, .0006, None, 2))
    P.append(slab(W, D, .0272, .0430, 0, 0, .0010, top, 3))
    # 罗纹领口：前低后高的一圈
    ring = []
    for i in range(28):
        a = TAU * i / 28
        ring.append((0.066 * math.cos(a), 0.104 + 0.036 * math.sin(a), 0.0440 + 0.0022 * math.sin(a)))
    e = [(0.0042 * math.sin(TAU * i / 8), 0.0082 * math.cos(TAU * i / 8)) for i in range(8)]
    P.append(tube(ring, 1.0, 8, CF, A.vgrad('#E6DAD2', '#FFFDF6'), closed=True, up=(0, 0, 1), sect=e, ang=80, name='rib'))
    P.append(cbox(0.036, 0.020, 0.0016, 0.0004, CF, A['label'], rects=dict(top=A['label']), name='label').move(0, 0.122, 0.0448))
    # 纸腰封
    y0, y1, t = -.108, -.040, .0011
    o = rrect(W + .0046, .0474, .0150, 4) + np.array([0, .0226])
    i_ = inset(ccw(o), t)
    pp = A['paper']
    R_ = [[(x, y, z) for x, z in q] for q, y in ((o, y0), (o, y1), (i_, y1), (i_, y0))]
    q = loft(R_, CF, A.sw('#D3E8DA'), loop=True, ang=50, name='wrap')

    def wr(p, n):
        if n[2] > .5:
            return pp(min(1, max(0, p[0] / (W * .92) + .5)), (p[1] - y0) / (y1 - y0))
        return A.sw('#D9EEDF')(.5, .5) if abs(n[1]) > .5 else pp(.03, (p[1] - y0) / (y1 - y0))
    q.map_uv(wr)
    P.append(q.tag(closed=False))
    z = min(p.v[:, 2].min() for p in P)
    return move(P, 0, 0, -z)


def wear_sport(A):
    b = BODY('sport')
    lin, sv = A.sw('#DCE6FA'), A.ramp('silver', SILVER)
    rad = [(0, 1), (.70, 1.02), (.855, 1.08), (.895, .84), (1, .80)]
    T = [.03, .075, .13, .20, .29, .39, .50, .61, .73, .855, .895, 1.0]
    P = [b.shell(A['sport_f'], A['sport_b'], lin, sleeves(b, A, 'sport', lin, T=T, rad=rad))]
    P.append(b.collar(lambda q: .026 + .026 * q, lambda q: .009 - .006 * q, .0045, CF, A['sport_c'], sub=2))
    P.append(b.zipper(.002, b.L - b.nf - .002, A['zip'], sv))
    P += puller(A, b, 0, b.L - b.nf - .016, sv, .024)
    P += hanger(A, b, A.ramp('wood', WOOD), sv) + [label(A, b)]
    # 校徽压一层，立体一点
    P.append(b.emb(lambda u, v: (.112 + (u - .5) * .040, .398 + (v - .5) * .040), 2, 2, .0014, CF, A['sport_f'].sub(.5 + .092 / (2 * b.Wm), .378 / b.L, .5 + .132 / (2 * b.Wm), .418 / b.L), A.sw('#1D3272'), name='crest'))
    return finish(P, b)


def wear_runner(A):
    b = BODY('runner')
    lin, sv = A.sw('#DCE9FA'), A.ramp('silver', SILVER)
    O = [(0, 0), (.036, -.018), (.074, -.075), (.098, -.158)]
    I = [(0, 0), (.020, -.004), (.040, -.012)]
    P = [b.shell(A['runner_f'], A['runner_b'], lin, sleeves(b, A, 'runner', lin, O=O, I=I, T=[.10, .28, .50, .75, 1.0], D=[(0, .040), (.3, .048), (1, .046)], cap=.022, zig=0))]
    P.append(b.collar(.0120, -.0010, .0040, CF, A['runner_c'], base=.006, sub=2))
    # 号码布 + 四枚别针
    x0, z0, x1, z1 = -.098, .118, .098, .254
    P.append(b.box(x0, z0, x1, z1, 5, 4, .0042, CF, A['bib'], A.sw('#D5DBEA'), name='bib'))
    for x in (x0 + .009, x1 - .009):
        for z in (z0 + .029, z1 - .035):
            P.append(tube([(x - .006, b.y(x, z) - .0058, z), (x, b.y(x, z) - .0066, z + .001), (x + .006, b.y(x, z) - .0058, z)], .0011, 4, MT, sv, name='pin').tag(closed=False))
    P += hanger(A, b, A.ramp('white', WHITE), sv) + [label(A, b)]
    # 短裤：腰藏在上衣里，露出两条裤腿
    up = 0.165
    move(P, 0, 0, up)
    sh = A['shorts']
    for sd in (-1, 1):
        rings = []
        for z, xi, xo, d in ((0, .010, .212, .052), (.030, .008, .206, .050), (.080, .002, .199, .044), (.130, -.004, .188, .036), (.215, -.004, .170, .026)):
            ring = []
            for j in range(16):
                th = TAU * j / 16
                cx, hw = (xi + xo) / 2, (xo - xi) / 2
                w_ = .0060 * (1 - z / .215) * math.cos(3 * th + (1 if sd > 0 else 0))
                c_, s_ = math.cos(th), math.sin(th)
                ring.append((sd * (cx - (hw + w_ * .4) * math.copysign(abs(c_) ** .8, c_)), -(d + w_) * math.copysign(abs(s_) ** .8, s_), z + .010 * (1 - z / .215) * (.5 + .5 * c_)))
            rings.append(ring)
        q = [loft(rings, CF, sh, ang=70, name='leg')]
        e = np.array(rings[0])
        c = e.mean(0)
        q.append(well([e, c + (e - c) * [.95, .90, 1] + [0, 0, .001], c + (e - c) * [.92, .84, 1] + [0, 0, .030]], CF, A.sw('#1B2E62')))
        e = np.array(rings[-1])
        q.append(loft([e, e.mean(0) + (e - e.mean(0)) * .6 + [0, 0, .004]], CF, A.sw('#2B4688'), cap1=(CF, A.sw('#2B4688')), flip=False, name='waist'))
        if q[-1].volume() < 0:
            q[-1].flip()
        P.append(weld(q, 'shorts', 70))
    P = finish(P, b)
    return P


def wear_hoodie(A):
    b = BODY('hoodie')
    lin, sv = A.sw('#FFF4E4'), A.ramp('silver', SILVER)
    rad = [(0, 1), (.60, 1.04), (.840, 1.13), (.885, .84), (1, .80)]
    T = [.03, .075, .13, .20, .29, .39, .50, .61, .73, .840, .885, 1.0]
    P = [b.shell(A['hoodie_f'], A['hoodie_b'], lin, sleeves(b, A, 'hoodie', lin, T=T, rad=rad, D=[(0, .050), (.12, .058), (.35, .060), (.6, .054), (1, .046)]))]
    q, rim = b.hood(CF, A['hoodie_c'], h=1.0, th=.016, sub=2)
    P.append(q)
    # 帽沿一圈毛边
    P.append(tube(rim, [(.0076 if i % 2 else .0112) for i in range(len(rim))], 6, CF, A.vgrad('#E6D6CC', '#FFFDF6'), closed=True, up=(0, 0, 1), ang=80, name='fur'))
    # 袋鼠兜

    def pk(u, v):
        hw = .132 if v < .52 else .132 - .046 * (v - .52) / .48
        return (2 * u - 1) * hw, .088 + .150 * v
    q = b.emb(pk, 6, 5, .0048, CF, A['pock_h'], A.sw('#6B94D0'), name='kpocket', bul=.004)
    q.uv = [[A['pock_h'](.5 + q.v[i][0] / .264, (q.v[i][2] - .088) / .150) for i in f] if q.fnormal(f)[1] < -.55 else u for f, u in zip(q.f, q.uv)]
    P.append(q)
    # 抽绳：从帽口两侧的气眼垂下来，挂毛球
    for sd, ln in ((-1, .135), (1, .118)):
        x, z = sd * .036, b.L - b.nf - .012
        yy = b.y(x, z)
        P.append(b.snap(x, z + .002, .0062, sv, off=.010))
        path = [(x, yy - .012, z)] + [(x + sd * .006 * math.sin(k * 1.1), b.y(x, z - ln * k / 5) - .0068, z - ln * k / 5) for k in range(1, 6)]
        P.append(tube(path, .0028, 6, CF, A.sw('#FFFFFF'), name='string'))
        P.append(ellipsoid(.0125, .0125, .0125, 10, 6, CF, A.vgrad('#C4D4F0', '#FFFFFF'), name='pompom').move(path[-1][0], path[-1][1] - .004, path[-1][2] - .009))
    P += hanger(A, b, A.ramp('wood', WOOD), sv)
    return finish(P, b)


def wear_flame(A):
    b = BODY('flame')
    lin, sv, nv = A.sw('#FFD9B0'), A.ramp('silver', SILVER), A.sw('#2E3E74')
    P = [b.shell(A['flame_f'], A['flame_b'], lin, sleeves(b, A, 'flame', lin, rad=[(0, 1), (.8, 1.05), (1, 1.0)]))]

    # 翻领：立起来再往外翻
    def sec(q, p, n, sd):
        z = np.array([0, 0, 1.0])
        fl = .030 + .030 * math.exp(-((q - .14) / .13) ** 2)
        o = p + n * .005
        dn = p + n * (.019 + .006 * (1 - q)) + z * (.012 - fl)
        sg = 1 if q > .56 else -1
        if q > .56 or q < .44:
            dn[1] = sg * max(abs(dn[1]), abs(b.y(dn[0], dn[2], sg)) + .0045)
        else:
            dn[2] = max(dn[2], p[2] - .006)
        return [dn, p + n * .016 + z * .022, o + n * .006 + z * .036, o + n * .001 + z * .037, p + n * .0 + z * .016, p - n * .005 - z * .016, p + n * .004 - z * .004, p + n * .012 + z * .012]
    P.append(b.around(sec, CF, A['flame_c'], q0=.05, sub=2, ang=60))
    # 门襟 + 按扣
    zt = b.L - b.nf - .004
    zs = [.004] + [float(q) for q in b.F[1:, MID, 2] if q < zt - .01] + [zt]
    P.append(b.emb(lambda u, v: ((u - .5) * .050, zs[int(round(v * (len(zs) - 1)))]), 1, len(zs) - 1, .0034, CF, A.vgrad('#DB6428', '#F58A3E', '#FF9E50'), A.sw('#B8442E'), name='placket'))
    for z in (.075, .165, .255, .345, .435, .525, zt - .024):
        P.append(b.snap(0, z, .0080, sv, off=.0030))
    # 胸袋、下袋、袋盖
    for sd in (-1, 1):
        cx = sd * .108
        P.append(b.box(cx - .046, .335, cx + .046, .435, 3, 3, .0042, CF, A['pock_f'], A.sw('#B8442E'), name='pocket', bul=.003))
        P.append(b.box(cx - .050, .408, cx + .050, .448, 3, 1, .0085, CF, A['flap'], nv, name='flap'))
        P.append(b.snap(cx, .419, .0060, sv, off=.0080))
        cx = sd * .124
        P.append(b.box(cx - .062, .088, cx + .062, .222, 3, 3, .0044, CF, A['pock_f'], A.sw('#B8442E'), name='pocket', bul=.004))
        P.append(b.box(cx - .066, .196, cx + .066, .240, 3, 1, .0092, CF, A['flap'], nv, name='flap'))
        P.append(b.snap(cx, .208, .0066, sv, off=.0086))
    P.append(b.box(.078, .468, .132, .522, 2, 2, .0032, CF, A['patch'], A.sw('#C2331F'), name='badge'))
    # 肩上的登山扣
    P.append(tube([(-.108 + .010 * math.cos(TAU * i / 14), b.y(-.108, .470) - .0088, .478 + .019 * math.sin(TAU * i / 14)) for i in range(14)], .0021, 5, MT, sv, closed=True, up=(0, 1, 0), name='carabiner').tag(closed=False))
    P.append(b.box(-.114, .486, -.102, .518, 1, 1, .0052, CF, nv, nv, name='loop'))
    P += hanger(A, b, A.ramp('steel', STEEL), sv) + [label(A, b, .044)]
    return finish(P, b)


def wear_raincoat(A):
    b = BODY('rain')
    lin, bk = A.sw('#E8A028'), A.ramp('black', BLACK)
    P = [b.shell(A['rain_f'], A['rain_b'], lin, sleeves(b, A, 'rain', lin, mat=RC, rad=[(0, 1), (.8, 1.06), (1, 1.06)]), mat=RC)]
    P.append(b.hood(RC, A['rain_c'], h=1.05, th=.007, sub=2, fall=.130)[0])
    zt = b.L - b.nf - .006
    zs = [.024] + [float(q) for q in b.F[1:, MID, 2] if .04 < q < zt - .01] + [zt]
    fr = A['rain_f']
    P.append(b.emb(lambda u, v: ((u - .5) * .058, zs[int(round(v * (len(zs) - 1)))]), 1, len(zs) - 1, .0040, RC, A.vgrad('#F2A92C', '#FFE173'), A.sw('#D98A1E'), name='placket'))
    for z in (.110, .235, .360, .485, .610, .735):
        P.append(b.snap(0, z, .0105, bk, off=.0036))
    for sd in (-1, 1):                                 # 大贴袋 + 袋盖
        cx = sd * .142
        P.append(b.box(cx - .066, .205, cx + .066, .345, 4, 3, .0046, RC, A.vgrad('#EFA52A', '#FFDB62'), A.sw('#D98A1E'), name='pocket', bul=.005))
        P.append(b.box(cx - .071, .318, cx + .071, .368, 4, 1, .0100, RC, A.vgrad('#FFD24A', '#FFEFA0'), A.sw('#D98A1E'), name='flap'))
        P.append(b.snap(cx, .331, .0085, bk, off=.0096))
    P.append(b.box(.074, .640, .144, .710, 2, 2, .0036, RC, A['tagr'], A.sw('#3A4366'), name='badge'))
    # 帽口收紧绳 + 绝缘胶扣
    for sd in (-1, 1):
        x, z = sd * .034, b.L - b.nf - .012
        path = [(x, b.y(x, z) - .010, z)] + [(x + sd * .004 * k, b.y(x, z - .018 * k) - .0085, z - .018 * k) for k in (1, 2, 3)]
        P.append(tube(path, .0020, 5, MT, bk, name='string'))
        P.append(cbox(.010, .010, .016, .0026, MT, bk, name='toggle').move(path[-1][0], path[-1][1], path[-1][2] - .002))
    P += hanger(A, b, A.ramp('black', BLACK), bk)
    return finish(P, b)


def wear_windbreaker(A):
    b = BODY('wind')
    lin, sv, sk = A.sw('#C9D6F2'), A.ramp('silver', SILVER), A.sw('#33477E')
    P = [b.shell(A['wind_f'], A['wind_b'], lin, sleeves(b, A, 'wind', lin, rad=[(0, 1), (.70, 1.05), (.86, 1.08), (.93, .90), (1, .90)], T=[.03, .075, .13, .20, .29, .39, .50, .61, .73, .85, .93, 1.0]))]
    P.append(b.collar(lambda q: .062 + .010 * q, lambda q: .004 + .006 * (1 - q), .0060, CF, A['wind_c'], sub=2))
    zt = b.L - b.nf - .002
    P.append(b.zipper(.002, zt, A['zip'], sv))
    # 领子上接着拉到顶的一段拉链
    y0 = b.F[-1, MID][1]
    G = np.array([[(x, y0 - .0045 - .0026 * k - oy, zt - .004 + .064 * k) for x, oy in ((-.0085, -.004), (-.0073, .0016), (-.0027, .0034), (.0027, .0034), (.0073, .0016), (.0085, -.004))] for k in (0, .34, .67, 1.0)])
    P.append(grid(G, MT, A['zip'], uvs=[[(j / 5, i % 2) for j in range(6)] for i in range(4)], normal=(0, -1, 0), ang=40, name='zipper'))
    P += [q.move(0, -.0060, .050) for q in puller(A, b, 0, zt - .012, sv, .024)]
    # 斜拉链袋的拉片
    for sd in (-1, 1):
        P += [q.rot('y', -sd * 24, at=(sd * .109, 0, .278)) for q in puller(A, b, sd * .109, .278, sv, .020, off=.003)]
    # 胸前防风压片：从肩线、领口盖到胸口，下沿斜着往外抬
    for sd in (-1, 1):
        q, low = b.panel(sd, .10, .965, lambda t: b.za - .030 + .066 * t, 6, 5, .0044, CF, A['wfl' if sd < 0 else 'wfr'], A.sw('#2FA98C'), bul=.002)
        P.append(q)
        P.append(b.strip([(x, z + .003) for x, z in low], .0056, .0066, CF, A.sw('#F4F8FF'), name='piping'))
    # 下摆抽绳和塑料扣
    for sd in (-1, 1):
        x = sd * .150
        y = b.y(x, .020) - .006
        P.append(tube([(x, b.y(x, .026) + .002, .026), (x, y - .003, .018), (x + sd * .004, y - .004, .000), (x + sd * .002, y - .003, -.020)], .0020, 5, CF, A.sw('#74DCC0'), name='cord'))
        P.append(cbox(.0110, .0110, .0170, .0030, MT, A.ramp('gun', GUN), name='toggle').move(x + sd * .003, y - .0036, -.006))
    P += hanger(A, b, A.ramp('white', WHITE), sv) + [label(A, b, .046)]
    return finish(P, b)


def wear_bluelight(A):
    b = BODY('blue')
    lin, go = A.sw('#F2A63A'), A.ramp('gold', GOLD)
    am = A.vgrad('#FFC24A', '#FFF3C4')
    P = [b.shell(A['blue_f'], A['blue_b'], lin, sleeves(b, A, 'blue', lin, k=1.02, rad=[(0, 1), (.70, 1.0), (.83, .98), (.85, 1.14), (1, 1.18)], T=[.03, .09, .17, .28, .42, .56, .70, .83, .85, 1.0]))]
    P.append(b.collar(lambda q: .052 + .026 * q, lambda q: .016 - .006 * q, .0060, CF, A['blue_c'], sub=2))
    # 领口上沿那一圈面改成发光边
    q = P[-1]
    for i in range(2, len(q.f), 6):
        q.mat[i], q.uv[i] = GL, [am(.5, .80), am(.6, .80), am(.6, .95), am(.5, .95)]
    # 门襟：拉链 + 两道发光滚边
    zt = b.L - b.nf - .002
    P.append(b.zipper(.004, zt, A['zipg'], go))
    P += puller(A, b, 0, zt - .014, go, .030)
    # 披肩：左右两片从肩线盖下来，下沿亮边，嵌一小丛六角滤光片
    for sd in (-1, 1):
        q, low = b.panel(sd, .245, .965, lambda t: b.za - .070 + .058 * t, 5, 5, .0056, CF, A['cape'], A.sw('#1B1E48'), name='cape', bul=.002)
        P.append(q)
        P.append(b.strip([(x, z + .002) for x, z in low], .0066, .0078, GL, am, am, name='capeglow').tag(occ=False))
        r = .0178
        for i, j, k in ((0, 0, 1), (1, .5, 1), (1, -.5, 1), (2, 0, .62)):
            x, z = sd * (.084 + i * 1.5 * r * 1.12), b.za + .040 + j * 1.732 * r * 1.12 + .012 * i
            q = plate(np.array(hexp(0, 0, r * k)), -.0046, .0050, .0026, GL, A['hexa'], go, name='hexlens', mat_side=MT, bevel_back=0)
            q.f, q.uv, q.mat = q.f[:-4], q.uv[:-4], q.mat[:-4]        # 背面埋在布里
            P.append(q.move(x, b.y(x, z) - .0068, z).tag(occ=False, closed=False))
    # 腰带 + 金扣
    zb = .600
    P.append(b.band(zb - .021, zb + .021, .0046, ((CF, lambda u, v: A['belt'](u, v)), (CF, A.sw('#1B1E48')))))
    y = b.y(0, zb) - .0062
    bk = [plate(rrect(.068, .058, .010, 2), -.0050, .0030, .0020, MT, A['buckle'], go, holes=[rrect(.044, .034, .006, 1)], name='buckle', bevel_back=0),
          plate(np.array(hexp(0, 0, .0165)), -.0058, .0010, .0024, GL, A['hexa'], go, name='buckleglow', mat_side=MT, bevel_back=0).tag(occ=False), cbox(.060, .0040, .0060, .0014, MT, go, name='prong').move(0, -.0012, 0)]
    P += move(bk, 0, y, zb)
    # 腰带尾巴
    P.append(ribbon([(.052, b.y(.052, zb) - .0072, zb - .004), (.066, b.y(.066, zb - .03) - .0086, zb - .040), (.070, b.y(.070, zb - .10) - .0090, zb - .105), (.078, b.y(.078, zb - .17) - .0100, zb - .170)], .030, .0030, CF, A['belt'].turn(), up=(0, -1, 0), name='beltend'))
    # 袋盖
    for sd in (-1, 1):
        P.append(b.emb(lambda u, v, sd=sd: (sd * (.108 + .076 * u), .470 - .010 * u + .046 * v), 3, 1, .0060, CF, A['cape'].sub(.1, .1, .9, .5), A.sw('#EDB24A'), name='flap'))
        P.append(b.snap(sd * .146, .482, .0075, go, off=.0056))
    P += hanger(A, b, go, go) + [label(A, b, .062)]
    return finish(P, b)


ITEMS = dict(wear_inner=wear_inner, wear_sport=wear_sport, wear_runner=wear_runner, wear_hoodie=wear_hoodie, wear_flame=wear_flame, wear_raincoat=wear_raincoat, wear_windbreaker=wear_windbreaker, wear_bluelight=wear_bluelight)
AO = {k: dict(reach=0.075, ao=0.72, floor=0.58) for k in ITEMS}


def hang(iid):
    """挂点（Blender 坐标，相对原点）：弯钩里侧最高处。"""
    k = dict(wear_sport='sport', wear_runner='runner', wear_hoodie='hoodie', wear_flame='flame', wear_raincoat='rain', wear_windbreaker='wind', wear_bluelight='blue').get(iid)
    if not k:
        return None
    return (0.0, 0.0, SP[k]['L'] + 0.050 + HOOK_UP.get(k, 0.0) + 0.0215 - 0.0024 + (0.165 if k == 'runner' else 0.0))
