# -*- coding: utf-8 -*-
"""猫和柴犬：形体（隐式曲面）、花纹、骨架、动作。"""
import numpy as np, math
from kit import *

# ------------------------------------------------------------------ 共用的器官
class Eye:
    """眼窝：毛茸茸的眼皮包住眼球，眼裂是一个带斜度的椭圆开口。左眼在 +X。"""
    def __init__(s, c, R, yaw, pitch, ax, up, dn, tilt, m=2.0, lip=.0013, sink=.004):
        s.c = np.asarray(c, float); s.R = R; s.ax, s.up, s.dn = ax, up, dn; s.m = m; s.lip = lip; s.sink = sink
        f = V3(math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)) * math.cos(math.radians(pitch)), math.sin(math.radians(pitch)))
        E = frame(f, V3(0, 0, 1)); w = E[:, 0] if E[0, 0] > 0 else -E[:, 0]; u = np.cross(f, -w); u = u if u[2] > 0 else -u
        t = math.radians(tilt); s.w = w * math.cos(t) + u * math.sin(t); s.u = u * math.cos(t) - w * math.sin(t); s.n = f; s.w0, s.u0 = w, u
    def g(s, P):
        v = P - s.c; n = v @ s.n; r = np.linalg.norm(v, axis=1); a = np.degrees(np.arctan2(v @ s.w, n)); b = np.degrees(np.arctan2(v @ s.u, n))
        e = ((np.abs(a) / s.ax) ** s.m + (np.abs(b) / np.where(b > 0, s.up, s.dn)) ** s.m) ** (1 / s.m) - 1
        return np.minimum(e, 2.) * math.radians(min(s.ax, s.up, s.dn)) * s.R, r
    def carve(s, P, d, k=.0045):
        if getattr(s, 'off', False): return d   # 求眼周法线时当作没有眼窝
        m = np.linalg.norm(P - s.c, axis=1) < s.R * 2.2; d = d.copy()
        if m.any(): g, r = s.g(P[m]); a = smin(d[m], r - (s.R + s.lip), .008); d[m] = smax(a, -smax(g, (s.R - s.sink) - r, k * .6), k)
        return d
    def ball(s, seg=18, rings=(0, 13, 26, 38, 49, 59), mat=1, bone='head'):
        V, UV = [s.c + s.n * s.R], [(0, 0)]; q = math.sin(math.radians(s.wide + 1)) * s.R
        for a in rings[1:]:
            for j in range(seg):
                t = 2 * math.pi * j / seg; d = s.n * math.cos(math.radians(a)) + (s.w0 * math.cos(t) + s.u0 * math.sin(t)) * math.sin(math.radians(a)); V.append(s.c + d * s.R); UV.append(((d @ s.w0) * s.R / q, (d @ s.u0) * s.R / q))
        F = [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)] + grid_faces(len(rings) - 1, seg, True, 1)
        V = np.array(V); N = (V - s.c) / s.R; F = fix_wind(V, F, N); N = N * .35 + s.n * .65; N /= np.linalg.norm(N, axis=1)[:, None]
        return Part(V, F, 'eye_L', N, uvp=UV, mat=mat, W={bone: np.ones(len(V))}, dens=3.2, ao=1., line=0)
    def lid(s, A, seg=11, n=8, span=112, bone='lid_L', dens=1.6):
        """上眼皮：绕眼球横轴转动的球壳；静止时收在头里。颜色取眼睛上方的毛色，法线取闭眼时脸的朝向，闭上后和脸连成一片。"""
        R = s.R + .0009; op = s.top - 6; V, TP, UV, CL = [], [], [], []; at = lambda la, p, r: s.c + r * (math.cos(la) * (math.cos(p) * s.n + math.sin(p) * s.u) + math.sin(la) * s.w)
        for i in range(n):
            ph = math.radians(op + span * (i / (n - 1)) ** 1.1)
            for j in range(seg): la = math.radians(-80 + 160 * j / (seg - 1)); V.append(at(la, ph, R)); CL.append(at(la, ph - math.radians(s.sweep), R * 1.10)); TP.append(at(la, ph - math.radians(s.sweep), R * 1.12)); UV.append((la, i / (n - 1)))
        V, CL = np.array(V), np.array(CL); N = (V - s.c) / R; F = fix_wind(V, grid_faces(n, seg), N); g = soft_grad(A, CL); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9; g = g * .8 + unit(s.n) * .2; N = g @ s.close(1.)
        return Part(V, F, 'lid_L', N, tp=TP, uvp=UV, W={bone: np.ones(len(V))}, dens=dens, ao=1., line=0)
    def close(s, a, roll=0.):
        """眼皮闭合 a（0 睁 1 闭）时左眼皮的旋转；roll>0 让外眼角低一点，半闭时显得温和。"""
        def R(ax, th): K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
        return R(s.n, -math.radians(roll)) @ R(np.cross(s.u, s.n), math.radians(s.sweep) * a)
def unit3(v): return v / (np.linalg.norm(v, axis=1)[:, None] + 1e-12)
def fix_wind(V, F, N):
    out = []
    for f in F:
        n = np.cross(V[f[2]] - V[f[0]], V[f[-1]] - V[f[1]]); out.append(f if n @ N[list(f)].mean(0) > 0 else f[::-1])   # 四边形用两条对角线定朝向，扭曲或有重合点也算得准
    return out
class Ear:
    """锥形耳廓挖空：背面厚、边缘圆，正面是耳窝。"""
    def __init__(s, base, up, front, H, a, b, wall=.0045, p=.66, curl=.12):
        s.base = np.asarray(base, float); s.E = frame(front, up); s.E = np.stack([s.E[:, 0], unit(up), s.E[:, 2]], 1)
        s.H, s.a, s.b, s.wall, s.p, s.curl = H, a, b, wall, p, curl; s.tip = s.base + unit(up) * H; s.apex = s.base + s.E @ V3(0, H * .995, -curl * H * .99)
    def loc(s, P): return (P - s.base) @ s.E
    def outer(s, P):
        q = s.loc(P); t = q[:, 1] / s.H; n = q[:, 2] + s.curl * s.H * np.clip(t, 0, 1.2) ** 2; e = np.sqrt((q[:, 0] / s.a) ** 2 + (n / s.b) ** 2)
        return (np.where(t > 0, t, -2.2 * t) + np.maximum(e, 1e-9) ** (1 / s.p) - 1.) * s.b
    def inner(s, P):
        q = s.loc(P); t = q[:, 1] / s.H; k = np.clip(.93 - t, 0, 1.25) ** s.p; n = q[:, 2] + s.curl * s.H * np.clip(t, 0, 1.2) ** 2 - s.wall * 1.15 - s.b * .42
        w = np.sqrt((q[:, 0] / (s.a - s.wall)) ** 2 + (n / (s.b * 1.15)) ** 2) - k
        return smax(np.where(t > .93, (t - .93) * s.H + .0005, w * s.b), (.10 - t) * s.H, .006)
    def __call__(s, P): return smax(metric(s.outer, P), -metric(s.inner, P), .0022)
def paw_sdf(P, b, k=1., toes=True):
    q = P - b; d = ell(q, (0, .0045 * k, .0145 * k), (.0178 * k, .0225 * k, .0150 * k))
    if toes:
        for x, y, r in ((-.0118, -.0142, .92), (-.0041, -.0195, 1.), (.0041, -.0195, 1.), (.0118, -.0142, .92)):
            d = smin(d, ell(q, (x * k, y * k, .0098 * k), (.0060 * k * r, .0095 * k * r, .0092 * k * r)), .0032 * k)
    return d


class Quad:
    soft = 1.
    """四足动物的共用部分。头部尺寸写在「头坐标」里（相对头心、未放大），hs 是头的放大系数。"""
    def setup(s):
        k = s.hs; E = dict(s.eye_p); s.eye = Eye(s.H + E.pop('c') * k, E.pop('R') * k, **E); B = dict(s.ear_p); s.ear = Ear(s.H + B.pop('base') * k, B.pop('up'), B.pop('front'), *(v * k for v in B.pop('size')), wall=B.pop('wall') * k, **B)
        bx = lambda p, r: (np.min(np.array(p) - np.array(r)[:, None], 0), np.max(np.array(p) + np.array(r)[:, None], 0))
        s.bneck, s.bfl, s.bhl, s.btail = bx(s.neck_pts, s.neck_r), bx(s.fl_pts, s.fl_r), bx(s.hl_pts, s.hl_r), bx(s.tail_pts, s.tail_r)
        E = s.eye; th = np.linspace(-np.pi, np.pi, 73); be = np.radians(np.linspace(18, 80, 63)); rim = []
        for a in th:
            d = E.n * np.cos(be)[:, None] + (E.w * math.cos(a) + E.u * math.sin(a)) * np.sin(be)[:, None]; p = E.c + d * E.R * 1.02; i = np.argmax(s.head_sdf(p) < 0); rim.append((E.g(p[i:i + 1])[0][0], np.degrees(be[i])))
        s.rim_t, s.rim_g, s.rim_b = th, np.array(rim)[:, 0], np.array(rim)[:, 1]; s.eye.top = float(np.interp(np.pi / 2, th, s.rim_b)); s.eye.bot = float(np.interp(-np.pi / 2, th, s.rim_b)); s.eye.wide = float(np.interp(0, th, s.rim_b)); s.eye.sweep = s.eye.top - 6 + s.eye.bot + 1.0
        s.tC, s.tr, s.tt = path(s.tail_pts, s.tail_r, 80); s.tT = np.gradient(s.tC, axis=0); s.tT /= np.linalg.norm(s.tT, axis=1)[:, None]; s.tkd = cKDTree(s.tC)
    def h(s, P, fold=True):
        h = (P - s.H) / s.hs
        if fold: h[:, 0] = np.abs(h[:, 0])
        return h
    def fields(s, P):
        Q = P.copy(); Q[:, 0] = np.abs(Q[:, 0]); H, k = s.H, s.hs; e = s.ear; m = V3(.002, .02, .02)
        return dict(head=cull(P, H + s.hbox[0] * k, H + s.hbox[1] * k, lambda p: s.head_sdf(p) * k), ear=cull(Q, np.minimum(e.base, e.tip) - V3(e.a, e.b * 1.6, .015), np.maximum(e.base, e.tip) + V3(e.a, e.b * 1.6, .006), e),
                    neck=cull(Q, *s.bneck, lambda q: tube(q, s.neck_pts, s.neck_r, 9)), torso=cull(Q, *s.tbox, s.body_sdf),
                    fl=cull(Q, s.bfl[0] - m, s.bfl[1] + m, lambda q: smin(tube(q, s.fl_pts, s.fl_r, 18), paw_sdf(q, s.ballF, s.pk), .008 * s.pk)),
                    hl=cull(Q, s.bhl[0] - m, s.bhl[1] + m, lambda q: smin(smin(tube(q, s.hl_pts, s.hl_r, 24), ell(q, *s.thigh), .015 * s.pk), paw_sdf(q, s.ballH, s.pk), .008 * s.pk)),
                    tail=cull(Q, *s.btail, lambda q: tube(q, s.tail_pts, s.tail_r, 26)))
    def __call__(s, P):
        f = s.fields(P); K = {a: b * s.soft for a, b in s.k.items()}; d = smin(f['torso'], f['neck'], K['neck']); d = smin(d, f['fl'], K['fl']); d = smin(d, f['hl'], K['hl'])
        near = sstep(.030, .0, np.linalg.norm(P - np.array(s.tail_pts[0]), axis=1) - s.tail_r[0] * 1.2) if s.curled else 1.
        d = smin(d, f['tail'], K['tail']) * near + np.minimum(d, f['tail']) * (1 - near)
        d = smin(d, smin(f['head'], f['ear'], K['ear']), K['head']); return smax(d, -P[:, 2], .003)
    def flow(s, P):
        f = s.fields(P); sg = np.where(P[:, :1] < 0, V3(-1, 1, 1), 1.); _, j = s.tkd.query(P)
        D = {'head': P - (s.H + s.whorl * s.hs), 'ear': np.broadcast_to(s.ear.E[:, 1], P.shape) * sg, 'neck': np.broadcast_to(V3(0, .75, -.65), P.shape),
             'torso': np.stack([P[:, 0] * 2, np.full(len(P), 1.), np.full(len(P), -.4)], 1), 'fl': np.broadcast_to(V3(0, .15, -1), P.shape), 'hl': np.broadcast_to(V3(0, .3, -1), P.shape), 'tail': s.tT[j]}
        o = 0
        for k, d in D.items(): d = d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9); o = o + d * np.exp(-np.clip(f[k], 0, None) / .006)[:, None]
        return o
    def tail_t(s, P):
        d, j = s.tkd.query(P); return np.where(d < s.tr[j] * 1.45, s.tt[j], 0), j
    def details(s, P, N, c, kind, lid=False):
        p = s.pal[kind]; Q = P.copy(); Q[:, 0] = np.abs(Q[:, 0]); h = s.h(P); a = h[:, 0]; hk = s.hs
        if not lid:
            # 耳窝和耳毛
            e_ = s.ear; q = e_.loc(Q); t = q[:, 1] / e_.H; near = np.linalg.norm(Q - e_.base, axis=1) < e_.H * 1.3; e = np.zeros(len(P))
            if near.any(): e[near] = sstep(.0019 * hk, .0006, metric(e_.inner, Q[near]))
            e = e * sstep(.06, .12, t); c = mix(c, mix(np.broadcast_to(hexc(p['ear']), P.shape), hexc(p['ear']) * .82, sstep(.75, .1, t) * .8), e)
            c = mix(c, hexc(p['tuft']), e * sstep(.06, -.06, t - .28 - .26 * np.abs(np.sin(q[:, 0] / e_.a * 7.5 + 1.0))) * .92)
            # 眼线：上缘粗、下缘细，眼尾带一点上挑
            E = s.eye; v = Q - E.c; g, r = E.g(Q); fr = ((v @ E.n) > 0) & (r < E.R * 1.45); an = np.arctan2(v @ E.u, v @ E.w); g = g - np.interp(an, s.rim_t, s.rim_g); up = sstep(-.35, .45, np.sin(an)); wing = np.exp(-((an - .32) / .26) ** 2)
            if p['rim']: c = mix(c, hexc(p['rim']), sstep(.0062 * hk, .0022 * hk, g) * fr * (.35 + .35 * sstep(.2, -.5, np.sin(an))))
            w = (.0007 - .0010 * up + .0021 * wing) * hk; c = mix(c, hexc(p['liner']), sstep(w + .0008, w, g) * fr * sstep(1.066 + .024 * up, 1.036 + .020 * up, r / E.R))
        s.face(P, N, h, a, c_ := [c], p, kind); c = c_[0]; L = hexc(p['line'])
        # 脚趾缝、肉垫
        for b in (s.ballF, s.ballH):
            q = (Q - b) / s.pk; ln = np.minimum(np.abs(np.abs(q[:, 0]) - .0080), np.abs(q[:, 0])); c = mix(c, L, sstep(.0010, .0004, ln) * (q[:, 1] < -.013) * (q[:, 1] > -.05) * sstep(.0185, .0135, q[:, 2]) * (np.abs(q[:, 0]) < .02) * .55)
            u = (N[:, 2] < -.55) & (P[:, 2] < .0045); pd = sstep(1.1, .9, np.hypot(q[:, 0] / .0098, (q[:, 1] - .004) / .0078))
            for x, y in ((-.0118, -.0150), (-.0041, -.0205), (.0041, -.0205), (.0118, -.0150)): pd = np.maximum(pd, sstep(1.1, .9, np.hypot((q[:, 0] - x) / .0036, (q[:, 1] - y) / .0046)))
            c = mix(c, hexc(p['pad']), pd * u)
        return c

# ------------------------------------------------------------------ 猫
class Cat(Quad):
    id = 'cat'; kinds = ('calico', 'black', 'orange', 'white'); H = V3(0, -.137, .256); hs = 1.20; curled = False; pk = 1.08
    eye_p = dict(c=V3(.0292, -.0245, -.0030), R=.0240, yaw=13, pitch=4, ax=44, up=38, dn=37, tilt=11, m=1.95)
    ear_p = dict(base=V3(.0370, .0035, .0355), up=(.40, .02, .91), front=(.40, -.91, .10), size=(.057, .0280, .0168), wall=.0046, p=.80)
    lo, hi = (-.115, -.236, -.008), (.115, .364, .392); hbox = (V3(-.074, -.074, -.062), V3(.074, .064, .058)); tbox = (V3(0, -.142, .086), V3(.066, .162, .218))
    ballF, ballH = V3(.037, -.090, 0), V3(.0425, .096, 0); whorl = V3(0, -.075, -.004); k = dict(neck=.035, fl=.020, hl=.020, tail=.016, ear=.010, head=.020)
    torso = Loft([(-.118, .190, .130, .036, 2.), (-.092, .207, .107, .050, 2.1), (-.055, .214, .096, .0572, 2.2), (-.01, .209, .091, .0615, 2.2), (.037, .207, .091, .0630, 2.2),
                  (.078, .211, .100, .0615, 2.2), (.114, .207, .116, .054, 2.1), (.141, .196, .134, .042, 2.), (.157, .185, .148, .030, 2.)], .024, .022)
    neck_pts = [(0, -.082, .162), (0, -.101, .196), (0, -.112, .230)]; neck_r = [.0515, .0480, .0460]
    tail_pts = [(0, .134, .180), (0, .170, .186), (0, .208, .178), (0, .250, .168), (0, .292, .170), (0, .328, .183)]; tail_r = [.022, .0196, .0204, .0226, .0232, .0160]
    fl_pts = [(.036, -.071, .155), (.0395, -.056, .107), (.0390, -.063, .070), (.0375, -.075, .038), (.0370, -.083, .018)]; fl_r = [.035, .0278, .0215, .0184, .0180]
    hl_pts = [(.043, .091, .140), (.048, .071, .103), (.0455, .100, .073), (.043, .124, .052), (.0425, .118, .029), (.0425, .108, .016)]; hl_r = [.041, .0325, .0235, .0172, .0166, .0172]
    thigh = ((.0410, .091, .138), (.031, .045, .055), rot('x', -18))
    tuft = dict(spacing=.0062, length=.024, width=.0088); tuft_size = staticmethod(lambda P: np.where(P[:, 1] < -.135, .66, 1.))
    sc = 1.; vox = .0026; split = .016; stiff = (.040, .066); br = .052; pits = 8
    J = dict(spine=[(0, .092, .160), (0, .052, .164), (0, .010, .162), (0, -.032, .162), (0, -.078, .168), (0, -.095, .195), (0, -.104, .222)], jaw=((0, -.014, -.0250), (0, -.055, -.0330)),
             tongue=((0, -.026, -.0290), (0, -.040, -.0285), (0, -.0535, -.0290)), breath=(0, .005, .150), ntail=6,
             fl=((.022, -.056, .200), (.0370, -.073, .150), (.0397, -.052, .102), (.0380, -.074, .040), (.037, -.090, 0)), hl=((.0400, .090, .156), (.0480, .066, .102), (.0428, .125, .051), (.0425, .105, .014)))
    mcut = dict(x=.0178, yb=-.040, depth=.02, bag=.0062, yc=-.026, zc=-.0290, jy=(-.012, -.040), jx=(.0205, .0080), jz=(-.058, -.044))
    tongue = dict(pts=((0, -.028, -.0290), (0, -.042, -.0286), (0, -.0545, -.0290)), r=(.0058, .0064, .0040))
    fangs = [((.0062, -.0580, -.0262), (.0064, -.0586, -.0318), .0013)]
    whisk = [((.0130, -.0610, -.0190), (.0660, -.0450, -.0080), (.0390, -.0610, -.0120)), ((.0138, -.0605, -.0212), (.0690, -.0420, -.0220), (.0410, -.0600, -.0205)), ((.0128, -.0605, -.0232), (.0640, -.0400, -.0370), (.0380, -.0580, -.0300))]
    def warps(s): k = s.hs; H = s.H; return [(H + V3(0, -.060, -.020) * k, .030 * k, 1.0)] + both(H + V3(.031, -.045, -.002) * k, .024 * k, .55) + both((s.ear.base + s.ear.tip) / 2, .026 * k, .45) + both(s.ear.apex, .015 * k, .8) + both(s.ballF + V3(0, -.010, .010), .022, .55) + both(s.ballH + V3(0, -.010, .010), .022, .55)
    def head_sdf(s, P):
        h = s.h(P); g = s.h(P, False)
        d = ell(h, (0, .004, .004), (.0610, .055, .0490)); d = smin(d, ell(h, (0, -.020, .018), (.044, .034, .028)), .02)
        d = smin(d, ell(h, (.0350, -.012, -.0190), (.0300, .034, .0250)), .02); d = smin(d, ell(h, (0, -.036, -.0190), (.030, .025, .0185)), .016)
        d = smin(d, cone(h, (0, -.026, .010), (0, -.056, -.0085), .0150, .0080), .012)
        # 腮毛：三撮，根部宽、毛尖钝
        for a, b, r in (((.042, -.008, -.020), (.0640, .008, -.0340), .0200), ((.040, .004, -.004), (.0655, .022, -.0110), .0190), ((.034, -.008, -.032), (.0500, .005, -.0505), .0180)): d = smin(d, cone(h, a, b, r, .0026), .009)
        d = s.eye.carve(np.c_[np.abs(P[:, 0]), P[:, 1:]], d * s.hs) / s.hs
        d = smin(d, ell(h, (0, -.050, -.0320), (.0118, .0115, .0082)), .007)
        for x in (-.0092, .0092): d = smin(d, ell(g, (x, -.0555, -.0205), (.0122, .0112, .0098)), .0035)
        return smin(d, ell(h, (0, -.0640, -.0125), (.0062, .0042, .0044)), .0022)
    def body_sdf(s, Q):
        d = s.torso(Q)
        for a, b, r in (((0, -.108, .172), (0, -.131, .128), .021), ((.018, -.102, .168), (.026, -.119, .126), .018), ((0, -.114, .196), (0, -.141, .163), .021)): d = smin(d, cone(Q, a, b, r, .0025), .009)
        return d
    # ---- 花纹
    def fur(s, P, kind):
        h = s.h(P); g = s.h(P, False); x, y, z = P.T; hx, hy, hz = h.T; n1 = fbm(P, 26, 3) - .5; n2 = fbm(P, 60, 9) - .5; hd = (y < -.105) & (z > .20)
        low = sstep(.150, .104, z + .10 * n1 * .3) * (y > -.14); face = np.exp(-((hx / .030) ** 2 + ((hy + .055) / .030) ** 2 + ((hz + .022) / .020) ** 2)) * hd
        chest = sstep(-.085, -.112, y) * sstep(.228, .195, z); tt, _ = s.tail_t(P)
        def patch(A, c, r, amp=.55): return sstep(-.02, .02, 1 - np.linalg.norm((A - V3(*c)) / V3(*r), axis=1) + amp * n1 + .25 * n2)
        if kind == 'calico':
            W, O, K = hexc('#FFFAF1'), hexc('#F2A254'), hexc('#574C5E'); c = mix(np.broadcast_to(W, P.shape), hexc('#F3E9E6'), low * .7)
            for ct, r, col in (((.050, .010, .046), (.034, .062, .052), O), ((-.052, .012, .044), (.036, .066, .058), K)): c = mix(c, col, patch(g, ct, r) * hd)
            for ct, r, col in (((.030, -.025, .222), (.062, .062, .058), K), ((-.036, .046, .222), (.062, .056, .072), O), ((.046, .114, .190), (.050, .046, .060), O), ((-.004, .140, .196), (.040, .036, .044), K)): c = mix(c, col, patch(P, ct, r) * ~hd)
            c = mix(c, K, sstep(.06, .09, tt) * sstep(.62, .56, tt + .1 * n1)); return mix(c, O, sstep(.56, .62, tt + .1 * n1) * sstep(.90, .86, tt))
        if kind == 'black':
            c = mix(np.broadcast_to(hexc('#4E4759'), P.shape), hexc('#676076'), sstep(.18, .222, z) * .55 * ~hd); c = mix(c, hexc('#403A4A'), low * .6); c = mix(c, hexc('#6D647D'), np.exp(-((hz - .036) / .02) ** 2) * sstep(.0, -.04, hy) * hd * .45)
            return mix(c, hexc('#F4EEF3'), patch(P, (0, -.125, .164), (.017, .034, .024), .5))
        if kind == 'white':
            c = mix(np.broadcast_to(hexc('#FFFDF9'), P.shape), hexc('#EFE8F0'), low * .75); return mix(c, hexc('#F6EFF2'), sstep(.1, .35, n1) * .8)
        # 橘猫：鲭鱼纹、额头 M、尾环
        B, S, L = hexc('#F7B469'), hexc('#E08A45'), hexc('#FFF1DC'); ax = np.abs(x); c = mix(np.broadcast_to(B, P.shape), hexc('#F2A456'), sstep(.172, .215, z) * .8 * ~hd); belly = np.clip(sstep(.136, .106, z + .15 * n1 * .3) * (ax < .062) * (z > .05) + chest, 0, 1)
        ph = (y + .30 * ax - .05 * (z - .2) + .012 * n1) / .032; st = np.abs((ph % 1) - .5) * 2; wd = lerp(.10, .52, sstep(.125, .212, z)); body = (y > -.09) & (tt < .02)
        c = mix(c, S, sstep(wd + .10, wd - .10, st) * body * sstep(.112, .137, z)); c = mix(c, S, sstep(.013, .007, ax + .004 * n1) * (z > .178) * (y > -.08) * (tt < .05) * .9)
        c = mix(c, S, sstep(.10, -.10, np.abs(((tt * 6.2) % 1) - .5) * 2 - .52) * (tt > .10)); c = mix(c, S, sstep(.86, .92, tt))
        leg = (z < .103) & (ax > .012) & ~hd; c = mix(c, S, sstep(.10, -.10, np.abs((((z + .025 * y) / .025) % 1) - .5) * 2 - .36) * leg * sstep(.032, .046, z))
        c = mix(c, L, belly * .95 * ~hd); c = mix(c, L, sstep(.030, .018, z) * leg)
        for x0, sl, w0 in ((0., .0, .0032), (.0125, .22, .0030), (.0265, .42, .0030)): c = mix(c, S, sstep(1., .55, np.abs(hx - x0 - sl * (hz - .030)) / (w0 * (1 + 6 * np.clip(hz - .02, 0, .05) / .05))) * sstep(.0235, .031, hz + .003 * (x0 > .02)) * hd * (hz < .085))
        for z0 in (.0, -.0165): c = mix(c, S, sstep(1., .5, np.abs(hz - z0 + .28 * (hy + .02)) / .0036) * sstep(.046, .052, hx) * hd)
        c = mix(c, L, np.clip(face * 1.5, 0, 1)); return mix(c, L, sstep(.0, 1, 1 - np.linalg.norm((h - V3(.022, -.02, -.043)) / V3(.040, .055, .022), axis=1) + .6 * n1) * .95 * hd)
    pal = dict(calico=dict(ear='#F2B3AC', nose='#EE9C9A', liner='#4A3540', rim=None, tuft='#FFFAF1', iris='#A6C74A', deep='#55752A', glow='#EDF58E', pad='#EFA3A0', line='#6B4A50'),
               black=dict(ear='#9A7484', nose='#2F2833', liner='#2A2230', lid='#A297B8', rim=None, tuft='#857B92', iris='#F7C23F', deep='#B06A1E', glow='#FFF39A', pad='#7A5C6C', line='#2A2230'),
               orange=dict(ear='#F4B7A4', nose='#EA9188', liner='#6A3A2B', rim='#FFF3E0', tuft='#FFF3E0', iris='#6FC48A', deep='#2C7A5C', glow='#D9F8A6', pad='#F0A69C', line='#8A4A35'),
               white=dict(ear='#F8C3C1', nose='#F2A3A6', liner='#6E5560', rim=None, tuft='#FFFDFB', iris='#5FB6F2', deep='#2C68B4', glow='#CBF5FF', pad='#F6B2B2', line='#8A6470', iris2=('#F5BC48', '#B26E22', '#FFF3A8')))
    def mouth(s, h):
        """嘴缝（ω 形）的高度，头坐标。"""
        a = np.abs(h[:, 0]); return -.0252 - .0042 * np.sin(np.pi * np.clip(a / .0165, 0, 1)) + np.clip(a - .0165, 0, None) * .5
    def face(s, P, N, h, a, C, p, kind):
        c = C[0]; hy, hz = h[:, 1], h[:, 2]; g = s.h(P, False)[:, 0]
        c = mix(c, hexc('#F59A97'), np.exp(-((a - .041) / .0105) ** 2 - ((hz + .0225) / .0068) ** 2) * (hy < -.01) * (.34 if kind != 'black' else .12))
        d = ell(h, (0, -.0640, -.0125), (.0062, .0042, .0044)); m = sstep(.0013, .0005, d) * (hy < -.058); c = mix(c, hexc(p['nose']), m)
        L = hexc(p['line']); c = mix(c, L, m * sstep(.0015, .0009, np.hypot(a - .0030, (hz + .0147) * 1.4)) * .8); c = mix(c, V3(1, 1, 1), m * sstep(.0017, .0010, np.hypot(g + .0016, hz + .0105)) * .65); fr = hy < -.043
        c = mix(c, L, sstep(.0010, .0005, a) * fr * sstep(-.0262, -.0250, hz) * sstep(-.0150, -.0163, hz) * .9); c = mix(c, L, sstep(.0011, .0005, np.abs(hz - s.mouth(h))) * fr * sstep(.0185, .0165, a) * .95)
        for x, z in ((.0106, -.0185), (.0142, -.0178), (.0118, -.0222), (.0156, -.0214)): c = mix(c, L, sstep(.0009, .0004, np.hypot(a - x, hz - z)) * fr * .45)
        C[0] = c

# ------------------------------------------------------------------ 柴犬
class Dog(Quad):
    id = 'dog'; kinds = ('red', 'black'); H = V3(0, -.196, .418); hs = 1.17; curled = True; pk = 1.52
    eye_p = dict(c=V3(.0355, -.0430, .0020), R=.0232, yaw=15, pitch=3, ax=42, up=38, dn=37, tilt=7, m=1.95, lip=.0016)
    ear_p = dict(base=V3(.0500, .0040, .0490), up=(.32, -.05, .94), front=(.34, -.93, .06), size=(.064, .0345, .0215), wall=.0072, curl=.05, p=.78)
    lo, hi = (-.150, -.352, -.010), (.150, .302, .570); hbox = (V3(-.102, -.124, -.092), V3(.102, .090, .078)); tbox = (V3(0, -.225, .150), V3(.090, .222, .356))
    ballF, ballH = V3(.052, -.128, 0), V3(.056, .143, 0); whorl = V3(0, -.105, -.010); k = dict(neck=.055, fl=.030, hl=.030, tail=.022, ear=.014, head=.032)
    torso = Loft([(-.190, .315, .225, .052, 2.), (-.155, .338, .185, .074, 2.1), (-.10, .350, .162, .0875, 2.2), (-.03, .345, .160, .0885, 2.2), (.045, .341, .170, .0845, 2.2),
                  (.110, .343, .184, .0810, 2.2), (.155, .338, .205, .069, 2.1), (.190, .320, .235, .052, 2.), (.208, .303, .257, .038, 2.)], .036, .030)
    neck_pts = [(0, -.133, .286), (0, -.158, .338), (0, -.174, .382)]; neck_r = [.082, .076, .072]
    tail_pts = [(0, .184, .303), (0, .236, .345), (0, .252, .408), (0, .212, .456), (0, .152, .452), (0, .116, .410)]; tail_r = [.029, .0390, .0435, .0410, .0325, .0170]
    fl_pts = [(.052, -.110, .235), (.0565, -.088, .168), (.0550, -.097, .112), (.0530, -.107, .060), (.0525, -.117, .026)]; fl_r = [.054, .0405, .0310, .0262, .0258]
    hl_pts = [(.060, .130, .222), (.0665, .099, .164), (.0615, .148, .118), (.0575, .184, .084), (.0560, .172, .046), (.0560, .158, .024)]; hl_r = [.060, .0470, .0335, .0245, .0232, .0250]
    thigh = ((.0555, .132, .222), (.044, .064, .080), rot('x', -18))
    tuft = dict(spacing=.0100, length=.038, width=.0145); tuft_size = staticmethod(lambda P: np.where((P[:, 1] < -.19) & (P[:, 2] > .33), .60, 1.))
    sc = 1.55; vox = .0040; split = .022; stiff = (.062, .100); br = .080; pits = 6
    J = dict(spine=[(0, .135, .262), (0, .078, .268), (0, .018, .264), (0, -.045, .262), (0, -.125, .280), (0, -.150, .326), (0, -.162, .368)], jaw=((0, -.012, -.0400), (0, -.080, -.0500)),
             tongue=((0, -.030, -.0440), (0, -.053, -.0440), (0, -.0760, -.0450)), breath=(0, .010, .245), ntail=6,
             fl=((.034, -.080, .305), (.0535, -.112, .226), (.0570, -.084, .160), (.0540, -.106, .060), (.052, -.128, 0)), hl=((.0570, .130, .240), (.0665, .094, .162), (.0585, .185, .082), (.0560, .156, .022)))
    mcut = dict(x=.046, yb=-.044, depth=.03, bag=.0095, yc=-.034, zc=-.0440, jy=(-.030, -.062), jx=(.080, .060), jz=(-.090, -.066))
    tongue = dict(pts=((0, -.032, -.0440), (0, -.056, -.0440), (0, -.0790, -.0450)), r=(.0120, .0125, .0078))
    fangs = [((.0125, -.0880, -.0375), (.0128, -.0888, -.0465), .0020)]; whisk = []
    def warps(s): k = s.hs; H = s.H; return [(H + V3(0, -.090, -.028) * k, .040 * k, .9)] + both(H + V3(.037, -.064, .002) * k, .026 * k, .6) + both((s.ear.base + s.ear.tip) / 2, .032 * k, .4) + both(s.ear.apex, .019 * k, .8) + both(s.ballF + V3(0, -.014, .014), .034, .5) + both(s.ballH + V3(0, -.014, .014), .034, .5)
    def head_sdf(s, P):
        h = s.h(P); g = s.h(P, False)
        d = ell(h, (0, .006, .006), (.0800, .0740, .0650)); d = smin(d, ell(h, (0, -.024, .020), (.060, .046, .040)), .025); d = smin(d, ell(h, (.0500, -.013, -.0275), (.0425, .049, .0365)), .025)
        for a, b, r in (((.056, -.004, -.024), (.0940, .022, -.0450), .0270), ((.054, .010, -.002), (.0930, .040, -.0140), .0250), ((.044, -.006, -.042), (.0740, .014, -.0760), .0240)): d = smin(d, cone(h, a, b, r, .0035), .010)
        d = smin(d, cone(h, (0, -.044, -.0215), (0, -.0830, -.0285), .0390, .0250), .020); d = s.eye.carve(np.c_[np.abs(P[:, 0]), P[:, 1:]], d * s.hs, .006) / s.hs
        d = smin(d, cone(h, (0, -.036, -.0440), (0, -.0770, -.0500), .0270, .0140), .008)
        for x in (-.0118, .0118): d = smin(d, ell(g, (x, -.0845, -.0340), (.0155, .0205, .0128)), .005)
        return smin(d, ell(h, (0, -.1055, -.0150), (.0124, .0088, .0090)), .0035)
    def body_sdf(s, Q):
        d = s.torso(Q)
        for a, b, r, e in (((0, -.172, .295), (0, -.200, .232), .036, .017), ((.030, -.162, .285), (.042, -.184, .226), .030, .014), ((0, -.180, .340), (0, -.219, .290), .036, .012)): d = smin(d, cone(Q, a, b, r, e), .026)
        return d
    def fur(s, P, kind):
        h = s.h(P); hx, hy, hz = h.T; x, y, z = P.T; ax = np.abs(x); n1 = fbm(P, 16, 3) - .5; n2 = fbm(P, 40, 9) - .5; nz = .55 * n1 + .25 * n2; hd = (y < -.165) & (z > .335)
        A = np.stack([ax, y, z], 1); el = lambda Q, c, r: 1 - np.linalg.norm((Q - V3(*c)) / V3(*r), axis=1); tt, j = s.tail_t(P); tl = tt > .10
        bridge = np.maximum(el(h, (0, -.075, .012), (.0150, .070, .034)), el(h, (0, -.02, .05), (.05, .06, .05)))
        f = np.maximum.reduce([el(h, (.038, -.046, -.038), (.048, .062, .034)), el(h, (0, -.080, -.040), (.048, .062, .036))]); f = np.where(bridge > .0, np.minimum(f, -bridge * 1.0), f); f = np.where(hd, f, -9)
        b = np.maximum.reduce([el(A, (0, -.195, .355), (.062, .062, .066)), el(A, (0, -.205, .262), (.068, .066, .092)), np.where((ax < .078) & (y > -.12) & (z > .152), (.196 - z) / .035 - np.clip(ax - .045, 0, 1) / .02, -9), np.where(z < .19, (.043 - ax) / .012, -9), (.080 - z) / .026, el(A, (0, .214, .282), (.050, .040, .060))])
        rc = P - s.tC[j]; out = s.tC[j] - V3(0, .182, .398); out /= np.linalg.norm(out, axis=1)[:, None] + 1e-9; t = (rc * out).sum(1) / s.tr[j] * 1.1 - .15
        m = np.where(tl, t, np.where(hd, f, b)) + np.where((z < .215) & ~hd, .10 * n1, .8 * nz); cream = hexc('#FFF4E4')
        if kind == 'red':
            c = mix(np.broadcast_to(hexc('#EDA765'), P.shape), hexc('#DE8E4C'), np.clip(sstep(.28, .35, z) * ~hd * .8 + sstep(.03, .065, hz) * hd * .5, 0, 1)); c = mix(c, hexc('#F6C48C'), sstep(-.42, -.18, m) * .8); return mix(c, cream, sstep(-.06, .06, m))
        c = mix(np.broadcast_to(hexc('#4F4755'), P.shape), hexc('#665D70'), np.clip(sstep(.27, .345, z) * ~hd * .6 + np.exp(-((hz - .045) / .022) ** 2) * hd * .4, 0, 1)); T = hexc('#DF9A5D')
        lg = (z < .15) & ~hd; m2 = m + np.where(lg, sstep(.155, .11, z) * .9, 0) - np.where(tl | hd, 0, 1.2 * sstep(.300, .330, z) * sstep(-.172, -.150, y) + .6 * sstep(.056, .068, ax) * (y > .08) * sstep(.13, .15, z))   # 颈侧和大腿外侧不留孤立的橙斑
        c = mix(c, T, sstep(-.50, -.40, m2)); return mix(c, cream, sstep(-.02, .08, m))
    pal = dict(red=dict(ear='#F3BFA9', nose='#3A2E36', liner='#4A2F2C', rim=None, tuft='#FFF4E4', iris='#8A5230', deep='#4A2718', glow='#D99A5A', pad='#6A5058', line='#5B3A34'),
               black=dict(ear='#C99A90', nose='#2C2530', liner='#2A2028', rim=None, tuft='#F6E6D6', iris='#8A5230', deep='#43241A', glow='#D99A5A', pad='#4E4048', line='#3A2A30'))
    def mouth(s, h):
        """柴犬的嘴缝：沿吻部两侧往后，嘴角微微上翘。"""
        y = h[:, 1]; return -.0415 - .0040 * np.exp(-((np.abs(h[:, 0]) - .0125) / .0075) ** 2) * sstep(-.066, -.086, y) + .0175 * sstep(-.088, -.040, y) ** 1.25
    def face(s, P, N, h, a, C, p, kind):
        c = C[0]; hy, hz = h[:, 1], h[:, 2]; g = s.h(P, False)[:, 0]; u, v = a - .0265, hz - .0395; e = np.hypot((u * .95 + v * .30) / .0118, (v * .95 - u * .30) / .0078) + .35 * (fbm(P, 90, 4) - .5)
        c = mix(c, hexc('#F9D3A4' if kind == 'red' else '#E3A266'), sstep(1.10, .86, e) * (hy < -.02) * (.62 if kind == 'red' else 1.))
        c = mix(c, hexc('#F59A8E'), np.exp(-((a - .056) / .014) ** 2 - ((hz + .0205) / .009) ** 2) * (hy < -.01) * .30)
        d = ell(h, (0, -.1055, -.0150), (.0124, .0088, .0090)); m = sstep(.0020, .0008, d) * (hy < -.094); c = mix(c, hexc(p['nose']), m); L = hexc(p['line'])
        c = mix(c, L * .5, m * sstep(.0028, .0018, np.hypot(a - .0058, (hz + .0178) * 1.4)) * .8); c = mix(c, V3(1, 1, 1), m * sstep(.0034, .0022, np.hypot((g + .0030) * .8, (hz + .0098) * 1.6)) * .55); fr = hy < -.080
        c = mix(c, L, sstep(.0015, .0008, a) * fr * sstep(-.0425, -.0405, hz) * sstep(-.0205, -.0225, hz) * .9); c = mix(c, L, sstep(.0016, .0008, np.abs(hz - s.mouth(h))) * sstep(-.041, -.047, hy) * (a < .046) * .95)
        for x, z in ((.018, -.030), (.024, -.0285), (.019, -.0365), (.026, -.035)): c = mix(c, L, sstep(.0014, .0007, np.hypot(a - x, hz - z)) * (hy < -.062) * .35)
        C[0] = c

# ------------------------------------------------------------------ 骨架尺寸
def joints(A):
    """返回 (骨骼表, 关节字典)。名字左右用 _L/_R；根骨在原点。"""
    H, k = A.H, A.hs; J = dict(A.J); B = [('root', None, (0, 0, 0), (0, -.05 * A.sc, 0))]
    sp = J['spine']; nm = ['hips', 'spine1', 'spine2', 'chest', 'neck1', 'neck2']
    for i, n in enumerate(nm): B.append((n, 'root' if i == 0 else nm[i - 1], sp[i], sp[i + 1]))
    B.append(('head', 'neck2', sp[6], H + V3(0, -.02, .040) * k)); B.append(('jaw', 'head', H + V3(*J['jaw'][0]) * k, H + V3(*J['jaw'][1]) * k))
    tg = [H + V3(*p) * k for p in J['tongue']]; B += [('tongue1', 'jaw', tg[0], tg[1]), ('tongue2', 'tongue1', tg[1], tg[2])]
    b0 = V3(*J['breath']); B.append(('breath', 'spine2', b0, b0 + V3(0, -.04, 0) * A.sc))
    n = J['ntail']; C, _, tt = path(A.tail_pts, A.tail_r, 200); idx = [int(round(q * 199)) for q in np.linspace(0, 1, n + 1)]
    for i in range(n): B.append((f'tail{i + 1}', 'hips' if i == 0 else f'tail{i}', C[idx[i]], C[idx[i + 1]]))
    J['tail_cut'] = [tt[i] for i in idx]
    for sd, f in (('_L', lambda v: V3(*v)), ('_R', lambda v: mirror(V3(*v)))):
        S0, S, E, W, Bf = [f(v) for v in J['fl']]; toe = f((A.ballF[0], A.ballF[1] - .016 * A.pk, .008 * A.pk))
        B += [('shoulder' + sd, 'chest', S0, S), ('upperarm' + sd, 'shoulder' + sd, S, E), ('forearm' + sd, 'upperarm' + sd, E, W), ('paw' + sd, 'forearm' + sd, W, toe)]
        P, K, Hk, T = [f(v) for v in J['hl']]; toe = f((A.ballH[0], A.ballH[1] - .016 * A.pk, .008 * A.pk))
        B += [('thigh' + sd, 'hips', P, K), ('shin' + sd, 'thigh' + sd, K, Hk), ('foot' + sd, 'shin' + sd, Hk, T), ('toe' + sd, 'foot' + sd, T, toe)]
        B += [('ear' + sd, 'head', f(A.ear.base), f(A.ear.tip)), ('lid' + sd, 'head', f(A.eye.c), f(A.eye.c + A.eye.n * A.eye.R))]
    return B, J

# ------------------------------------------------------------------ 从隐式曲面到带零件的网格
def cut_mouth(A, V, F):
    """沿嘴缝把表面切开，缝里接一个口袋（口腔）。闭嘴时严丝合缝。返回 (V, F, lower, 口腔 Part 数据)。"""
    h = lambda P: (P - A.H) / A.hs; lim = A.mcut; G = lambda P: h(P)[:, 2] - A.mouth(h(P))
    reg = lambda P: (h(P)[:, 1] < lim['yb'] + .012) & (np.abs(h(P)[:, 0]) < lim['x'] + .010) & (np.abs(G(P)) < .02)
    E = edges_of(F); L = np.zeros(len(V)); c = np.zeros(len(V)); l = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); np.add.at(L, E[:, 0], l); np.add.at(L, E[:, 1], l); np.add.at(c, E.ravel(), 1); L /= c
    V = V.copy(); g = G(V) * A.hs; m = reg(V) & (np.abs(g) < .30 * L)
    for _ in range(4): V[m, 2] -= G(V[m]) * A.hs; V[m] = project(A, V[m], 1)
    V[m, 2] -= G(V[m]) * A.hs; zero = m.copy(); g = G(V) * A.hs; g[zero] = 0
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f in F: bm.faces.new([vs[i] for i in f])
    bm.verts.index_update(); z = set(vs[i] for i in np.where(zero)[0]); gv = {v: g[i] for i, v in enumerate(vs)}; rg = reg(V); bm.edges.ensure_lookup_table()
    for e in list(bm.edges):
        a, b = e.verts
        if a in z or b in z or gv[a] * gv[b] >= 0 or not (rg[a.index] or rg[b.index]): continue
        t = gv[a] / (gv[a] - gv[b]); ne, nv = bmesh.utils.edge_split(e, a, t); z.add(nv); gv[nv] = 0
    for f in list(bm.faces):
        q = [v for v in f.verts if v in z]
        if len(q) == 2 and not any(q[1] in e.verts for e in q[0].link_edges): bmesh.utils.face_split(f, q[0], q[1])
    # 嘴缝边：两端都在零线上，并且在嘴的范围里
    inside = lambda v: (h(np.array([v.co]))[0, 1] < lim['yb']) and abs(v.co.x) / A.hs < lim['x']
    me = [e for e in bm.edges if e.verts[0] in z and e.verts[1] in z and (inside(e.verts[0]) or inside(e.verts[1]))]
    nb = {}
    for e in me:
        for v in e.verts: nb.setdefault(v, []).append(e)
    # 只留从左嘴角到右嘴角的那条路，旁边的小岔枝丢掉
    ends = [v for v, l in nb.items() if len(l) == 1]; a, b = min(ends, key=lambda v: v.co.x), max(ends, key=lambda v: v.co.x); prev = {a: None}; todo = [a]
    while todo:
        v = todo.pop(0)
        for e in nb[v]:
            w = e.other_vert(v)
            if w not in prev: prev[w] = (v, e); todo.append(w)
    assert b in prev, ('嘴缝断开', len(ends), len(me)); ch = [b]; me = []
    while prev[ch[-1]]: v, e = prev[ch[-1]]; ch.append(v); me.append(e)
    ch = ch[::-1]; assert len(ch) >= 5, ('嘴缝太短', len(ch))
    pos = [np.array(v.co) for v in ch]; bmesh.ops.split_edges(bm, edges=me); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.verts.index_update(); bm.faces.index_update(); V2 = np.array([v.co for v in bm.verts]); F2 = [tuple(v.index for v in f.verts) for f in bm.faces]
    kd = cKDTree(V2); low = np.zeros(len(V2), bool); up_i, lo_i = [], []; fc = {v.index: np.mean([np.array(f.calc_center_median()) for f in v.link_faces], 0) for v in bm.verts if v.link_faces}
    for i, p in enumerate(pos):
        q = kd.query_ball_point(p, 1e-6)
        if len(q) == 1: up_i.append(q[0]); lo_i.append(q[0]); continue
        d = [G(np.array([fc[j]]))[0] for j in q]; up_i.append(q[int(np.argmax(d))]); lo_i.append(q[int(np.argmin(d))]); low[q[int(np.argmin(d))]] = True
    bm.free(); gg = G(V2); low |= (gg < -1e-5); C = np.array(pos); n = len(C)
    # 口袋：三圈往里收，上下各鼓一点
    dep = lim['depth'] * A.hs; hh = lim['bag'] * A.hs; s = np.sin(np.pi * np.arange(n) / (n - 1)) ** .6; PV, PF, uv, jw = [], [], [], []
    inn = A.H + V3(0, lim['yc'], lim['zc']) * A.hs
    for sgn in (1, -1):
        for r, (a, b) in enumerate(((0, .0), (.20, .45), (.55, 1.), (1., .0))):
            q = C + (np.stack([C[:, 0] * .45, np.full(n, inn[1]), np.full(n, inn[2])], 1) - C) * a * np.array([1, 1, .8]); q[:, 2] += sgn * hh * b * s; PV.append(q); uv.append(np.stack([np.linspace(0, 1, n), np.full(n, r / 3 + (0 if sgn > 0 else 10))], 1)); jw.append(np.full(n, 0 if sgn > 0 else (1, .95, .7, .15)[r]) * s ** .5 if sgn < 0 else np.zeros(n))
    bagV = np.concatenate(PV); q = np.tile(np.repeat([0, 1, 1, 1], n), 2) > 0
    for _ in range(4): d = A(bagV[q]); g = grad(A, bagV[q]); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9; bagV[q] -= g * np.clip(d + .0020 * A.sc, 0, .004)[:, None]
    up = grid_faces(4, n); lo = grid_faces(4, n, off=4 * n)
    # 法线朝口腔里：上半朝下、下半朝上
    def face(fs, sg):
        out = []
        for f in fs:
            nr = np.cross(bagV[f[1]] - bagV[f[0]], bagV[f[2]] - bagV[f[1]]) + np.cross(bagV[f[2]] - bagV[f[0]], bagV[f[3]] - bagV[f[2]]); out.append(f if nr[2] * sg > 0 else f[::-1])
        return out
    PF = face(up, -1) + face(lo, 1); return V2, F2, low, (bagV, PF, np.concatenate(uv), np.concatenate(jw))

def soft_grad(A, V):
    A.soft = 2.6
    try: return grad(A, V, .016 * A.sc)
    finally: A.soft = 1.
def assemble(A, faces, seed=3, verbose=True):
    """整只动物的零件：身体、眼球、眼皮、口腔、舌头、（猫）胡须。"""
    import time; t0 = time.time(); k = A.hs
    V0, F0 = polygonize(A, A.lo, A.hi, A.vox); V0 = project(A, V0, 2); n = faces
    for _ in range(5):   # QuadriFlow 的面数只是个大概，超出范围就按比例重来
        V, F = retopo(A, V0, F0, int(n), A.warps(), seed, pins=[A.ear.apex, mirror(A.ear.apex)]); t = sum(len(q) - 2 for q in F)
        if abs(t / (2 * faces) - 1) < .09: break
        n *= (2 * faces / t) ** .9
    V, F, low, bag = cut_mouth(A, V, F); f = A.fields(V); q = sstep(.0, .020 * A.sc, np.minimum(f['head'], f['ear'])) * sstep(.018 * A.sc, .040 * A.sc, V[:, 2]); un = lambda n: n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
    N = un(un(grad(A, V, .0016 * A.sc)) * (1 - q[:, None]) + un(soft_grad(A, V)) * q[:, None])
    Qv = np.c_[np.abs(V[:, 0]), V[:, 1:]]; A.eye.off = True; ns = un(grad(A, V, .010 * A.sc)); A.eye.off = False; w = sstep(1.80, 1.12, np.linalg.norm(Qv - A.eye.c, axis=1) / A.eye.R)[:, None] * .92; N = un(N * (1 - w) + ns * w)   # 眼窝边缘用平顺的头形法线，不出月牙影
    iv = np.zeros(len(V)); e = f['ear'] < .002 * k; iv[e] = sstep(.0030 * k, .0008 * k, np.abs(metric(A.ear.inner, Qv[e]))); fr = np.where(V[:, :1] < 0, V3(-1, 1, 1), 1.) * unit(A.ear.E[:, 2] + V3(0, 0, .25)); N = un(N * (1 - .8 * iv[:, None]) + fr * .8 * iv[:, None])   # 耳窝里明暗统一
    reg = np.array(['head', 'ear', 'neck', 'torso', 'fl', 'hl', 'tail']); D = np.stack([f[r] for r in reg], 1); R = reg[D.argmin(1)]
    # UV 分片
    c = np.array([V[list(q)].mean(0) for q in F]); fd = A.fields(c); lab = reg[np.stack([fd[r] for r in reg], 1).argmin(1)]; hc = A.h(c, False); code = {r: i * 4 for i, r in enumerate(reg)}; code['neck'] = code['torso']
    L = np.array([code[r] for r in lab]); xl = np.interp(c[:, 2], [p[2] for p in A.fl_pts][::-1], [p[0] for p in A.fl_pts][::-1]); xh = np.interp(c[:, 2], [p[2] for p in A.hl_pts][::-1], [p[0] for p in A.hl_pts][::-1]); Q = np.c_[np.abs(c[:, 0]), c[:, 1:]]
    inn = np.zeros(len(c), bool); e = lab == 'ear'; inn[e] = np.abs(metric(A.ear.inner, Q[e])) < .0022 * k
    sub = np.select([lab == 'head', lab == 'ear', lab == 'fl', lab == 'hl'], [hc[:, 1] > A.split, inn, Q[:, 0] < xl, Q[:, 0] < xh], c[:, 0] > 0).astype(int); side = np.where(lab == 'head', 0, c[:, 0] > 0).astype(int)
    L = smooth_labels(F, L + sub + 2 * np.where(np.isin(lab, ['fl', 'hl', 'ear']), side, 0)); dens = np.select([(L == code['head']), L == code['head'] + 1, (L >= code['ear']) & (L < code['ear'] + 4)], [1.75, 1.0, 1.25], 1.0)
    body = Part(V, F, 'body', N, island=L, dens=dens); body.R = R; body.low = low
    parts = [body]; e = A.eye.ball(); parts += [e]; r = e.mirrored('eye_R'); r.uvp[:, 0] *= -1; parts.append(r); l = A.eye.lid(A); parts += [l, l.mirrored('lid_R')]
    bv, bf, bu, bj = bag; parts.append(Part(bv, bf, 'bag', uvp=bu, W={'head': 1 - bj, 'jaw': bj}, dens=.8, ao=1., line=0))
    T = A.tongue; tp, tt = tube_part([A.H + V3(*p) * k for p in T['pts']], [x * k for x in T['r']], 'tongue', 8, 7, squash=((0, .1, 1), .38), dens=1.0, ao=1., line=.4); w2 = sstep(.35, .75, tt); tp.W = {'tongue1': 1 - w2, 'tongue2': w2}; parts.append(tp)
    for a, b, r in A.fangs:
        q, _ = tube_part([A.H + V3(*a) * k, A.H + V3(*b) * k], [r * k, r * .25 * k], 'fang', 5, 3, dens=1., ao=1., line=0, W={}); q.W = {'head': np.ones(len(q.V))}; parts += [q, q.mirrored()]
    for a, b, m in A.whisk:
        P = [A.H + V3(*p) * k for p in (a, m, b)]; q, tt = tube_part(P, [.00080 * k, .00062 * k, .00018 * k], 'whisker', 3, 6, dens=.5, ao=1., line=0, mat=2); q.W = {'head': np.ones(len(q.V))}; parts += [q, q.mirrored()]
    if verbose: print(A.id, '零件', len(V), sum(len(p.F) for p in parts), round(time.time() - t0, 1), 's', flush=True)
    return parts

def body_weights(A, body, rig, J):
    """热力权重 + 分区限制 + 平滑；嘴、耳、尾按参数另算。"""
    V, F, R = body.V, body.F, body.R; me = new_mesh('bind', V, F); o = add_obj('bind', me)
    legs = [n + s for s in ('_L', '_R') for n in ('shoulder', 'upperarm', 'forearm', 'paw', 'thigh', 'shin', 'foot', 'toe')]; core = ['hips', 'spine1', 'spine2', 'chest', 'neck1', 'neck2', 'head']
    # 先焊回嘴缝再算热力（开口网格也能算，但焊起来更稳）
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); m2 = bpy.data.meshes.new('b2'); bm.to_mesh(m2); bm.free(); o2 = add_obj('b2', m2)
    W2 = bind_heat(o2, rig, core + legs); kd = cKDTree(np.array([v.co for v in m2.vertices])); j = kd.query(V)[1]; W = {b: w[j] for b, w in W2.items()}
    for x in (o, o2): d = x.data; bpy.data.objects.remove(x); bpy.data.meshes.remove(d)
    x = V[:, 0]; f = A.fields(V); k = A.sc; near = lambda r, a: sstep(a, a * .15, f[r]); hy = A.h(V)[:, 1]
    for b in legs:
        sd = 1 if b.endswith('_L') else -1; r = 'fl' if b[:-2] in ('shoulder', 'upperarm', 'forearm', 'paw') else 'hl'
        a = {'shoulder': .034, 'upperarm': .020, 'thigh': .024}.get(b[:-2], .010); W[b] = W[b] * sstep(-.012 * k, .006 * k, x * sd) * near(r, a * k) * (R != 'head') * (R != 'ear')   # 小腿、前臂只管自己那条腿，不许牵动肚皮
    isH = np.isin(R, ['head', 'ear']); W['head'] = np.where(isH, np.maximum(W['head'], .02), W['head'] * near('head', .03 * k))
    for b in ('hips', 'spine1', 'spine2', 'chest'): W[b] = W[b] * ~isH
    for b in ('thigh', 'shin', 'foot', 'toe'):
        for s in ('_L', '_R'): W[b + s] = W[b + s] * (V[:, 1] > A.J['spine'][3][1])
    s = sum(W.values()); bad = s < 1e-3
    if bad.any(): W['chest'] = W['chest'] + bad * (V[:, 1] < 0); W['hips'] = W['hips'] + bad * (V[:, 1] >= 0)
    s = sum(W.values()); W = {b: w / s for b, w in W.items()}; W = smooth_w(W, F, 5, .5)
    # 腋下、大腿根多匀几圈：腿伸开时皮是慢慢拉开的，不会扯成薄膜
    skin = ~np.isin(R, ['head', 'ear', 'tail']); tor = sstep(.016 * k, .002 * k, f['torso']) * skin; arms = [n + q for q in ('_L', '_R') for n in ('upperarm', 'forearm', 'paw')]; ze = J['fl'][2][2]
    pit = tor * np.maximum(sstep(.060 * k, .020 * k, f['fl']), .6 * sstep(.050 * k, .020 * k, f['hl'])); S = smooth_w(W, F, A.pits, .5); W = {b: lerp(W[b], S[b], pit) for b in W}
    # 两条前腿之间的胸口正中还给胸腔（放在平滑之后，否则又被匀回来）：伸懒腰时不会被两条胳膊拉成一个兜
    mid = sstep(.030 * k, .004 * k, np.abs(x)) * sstep(ze - .026 * k, ze - .013 * k, V[:, 2]) * skin
    for b in arms: W[b] = W[b] * (1 - mid)
    W['spine2'] = W['spine2'] + 1e-4; s = sum(W.values()); W = {b: w / s for b, w in W.items()}; S = smooth_w(W, F, 2, .5); W = {b: lerp(W[b], S[b], tor) for b in W}
    # 脚掌是硬的：着地的部分全归爪／趾骨，关节转得再快也不会在地上蹭
    for s, sd in (('_L', 1), ('_R', -1)):
        T = J['hl'][3]; pk = A.pk; on = x * sd > 0; a = sstep(.036 * pk, .019 * pk, V[:, 2]) * (R == 'fl') * on; W = {b: w * (1 - a) + (a if b == 'paw' + s else 0) for b, w in W.items()}
        a = sstep(.012 * pk, -.004 * pk, V[:, 1] - T[1]) * sstep(.030 * pk, .016 * pk, V[:, 2]) * (R == 'hl') * on; W = {b: w * (1 - a) + (a if b == 'toe' + s else 0) for b, w in W.items()}
    # 头是硬的：离脖子远的部分只跟头骨
    h = A.h(V); hard = sstep(A.stiff[0], A.stiff[1], np.linalg.norm((V - rig.head['head']) @ np.diag([.6, 1, 1]), axis=1)) * isH; hard = np.maximum(hard, (R == 'ear') * 1.)
    W = {b: w * (1 - hard) + (hard if b == 'head' else 0) for b, w in W.items()}
    # 尾
    t, _ = A.tail_t(V); isT = (R == 'tail'); cut = J['tail_cut']; n = len(cut) - 1; TW = np.zeros((len(V), n)); tq = np.clip(t, 0, 1)
    for i in range(n):
        a = 1 if i == 0 else sstep(cut[i] - .06, cut[i] + .06, tq); b = 0 if i == n - 1 else sstep(cut[i + 1] - .06, cut[i + 1] + .06, tq); TW[:, i] = a - b
    amt = sstep(-.02, .10, t) * (f['tail'] < .004 * k); amt = smooth_w({'a': amt * 1.}, F, 8, .5)['a']; amt = np.where(isT & (t > .20), 1, amt); W = {b: w * (1 - amt) for b, w in W.items()}
    for i in range(n): W[f'tail{i + 1}'] = TW[:, i] * amt
    # 耳
    for s, sd in (('_L', 1), ('_R', -1)):
        Q = V.copy(); Q[:, 0] *= sd; u = A.ear.loc(Q)[:, 1] / A.ear.H; e = sstep(.02, .42, u) * (R == 'ear') * (V[:, 0] * sd > 0); W['ear' + s] = e; W = {b: (w if b == 'ear' + s else w * (1 - e)) for b, w in W.items()}
    # 下巴
    m = A.mcut; j = body.low * sstep(*m['jy'], h[:, 1]) * sstep(*m['jx'], h[:, 0]) * sstep(*m['jz'], h[:, 2]); W = {b: w * (1 - j) for b, w in W.items()}; W['jaw'] = j
    # 呼吸：只给躯干
    c = V3(*J['breath']); b = .62 * np.exp(-((V[:, 1] - c[1]) / A.br) ** 2) * sstep(.012 * k, .001 * k, f['torso']) * ~isH * (1 - sum(W[x + s] for x in ('upperarm', 'forearm', 'paw', 'shin', 'foot', 'toe', 'thigh') for s in ('_L', '_R')))
    b = np.clip(smooth_w({'a': b}, F, 3, .5)['a'], 0, 1); W = {q: w * (1 - b) for q, w in W.items()}; W['breath'] = b
    return limit4(W)

def seal_mouth(parts):
    """口腔最外圈的权重直接抄嘴唇，往里逐圈减弱，最里一圈上下重合：张嘴不裂缝。"""
    b = parts[0]; g = next(p for p in parts if p.name == 'bag'); n = len(g.V) // 8; kd = cKDTree(b.V); W = {k: np.zeros(len(g.V)) for k in b.W}
    for h in (0, 4):   # 0 上半，4 下半
        for i in range(n):
            q = kd.query_ball_point(g.V[h * n + i], 1e-5); assert q, '口腔边没对上嘴唇'; q = [k for k in q if b.low[k] == (h == 4)] or q; w = {k: v[q[0]] for k, v in b.W.items()}
            for r, m in enumerate((1., .95, .70, 0.)):
                for k, v in w.items(): W[k][(h + r) * n + i] = v * m
                W['head'][(h + r) * n + i] += 1 - m
    g.W = limit4(W)
def calm_normals(A, M):
    """把法线理顺，明暗交界线才干净：距离场的梯度在脸颊毛尖、耳根这些棱和沟里会忽左忽右，单个顶点就能画出一个小暗块。
    头和耳根理得多，身子和腿少；嘴鼻、耳尖、脚底要保留棱角，不动。"""
    b = M.parts[0]; n = len(b.V); V, R = b.V, b.R; k = A.sc; Q = np.c_[np.abs(V[:, 0]), V[:, 1:]]; u = A.ear.loc(Q)[:, 1] / A.ear.H; T = M.T[(M.T < n).all(1)]; E = edges_of(T)
    lip = A.H + V3(0, -.0650, -.0310) * A.hs; soft = np.select([R == 'head', R == 'ear'], [np.ones(n), sstep(.55, .20, u)], .45) * np.where(b.low, 1, sstep(.020, .036, np.linalg.norm(V - lip, axis=1) / A.hs)) * sstep(.006 * k, .016 * k, V[:, 2])
    N = M.N[:n].copy(); c = np.zeros(n); [np.add.at(c, E[:, a], 1) for a in (0, 1)]
    for _ in range(6):
        S = np.zeros_like(N); np.add.at(S, E[:, 0], N[E[:, 1]]); np.add.at(S, E[:, 1], N[E[:, 0]]); N = unit3(N + soft[:, None] * .6 * (S / np.maximum(c, 1)[:, None] - N))
    M.N[:n] = N
def eye_light(A, M, keep=.30):
    """眼睛附近皮肤的遮蔽只留三成，眼皮取旁边皮肤的亮度。"""
    q = np.c_[np.abs(M.V[:, 0]), M.V[:, 1:]]; d = np.linalg.norm(q - A.eye.c, axis=1) / A.eye.R; k = sstep(2.6, 1.5, d) * (M.PI == 0) * (1 - keep); M.R = M.R + (1 - M.R) * k; b = M.PI == 0; tr = cKDTree(q[b])
    for i, p in enumerate(M.parts):
        if p.name.startswith('lid'): m = M.PI == i; t = p.tp; dd, j = tr.query(np.c_[np.abs(t[:, 0]), t[:, 1:]], 6); M.R[m] = M.R[b][j].mean(1)
# ------------------------------------------------------------------ 贴图
def paint_quad(A, M, kind, path, ss=2):
    if not hasattr(M, 'tx') or M.tx[1] != ss: M.texels(ss)
    S = M.sample(); P, N, uvp, part = S['P'], S['N'], S['uvp'], S['part']; nm = [p.name for p in M.parts]; pal = A.pal[kind]; C = np.zeros((len(P), 3), np.float32); sel = lambda n: np.isin(part, [i for i, x in enumerate(nm) if x == n])
    b = sel('body'); bt = M.T[M.PI[M.T[:, 0]] == 0]; tf = Tufts(M.V, bt, A.flow, seed=5, size=A.tuft_size, **A.tuft); C[b] = tf(P[b], N[b], A.fur(tf.C, kind), under=A.fur(P[b], kind), shade=.055 if kind not in ('black',) else .10); C[b] = A.details(P[b], N[b], C[b], kind)
    for n, i2 in (('eye_L', None), ('eye_R', pal.get('iris2'))): m = sel(n); C[m] = eye_paint(uvp[m], *(i2 or (pal['iris'], pal['deep'], pal['glow'])))
    m = sel('lid_L') | sel('lid_R'); Q = P[m]; c = tf(Q, unit3(Q - V3(0, *A.eye.c[1:]) - np.sign(Q[:, :1]) * V3(A.eye.c[0], 0, 0)), A.fur(tf.C, kind), under=A.fur(Q, kind), shade=.05); la, v = uvp[m].T; th = .118 * (1 - .52 * (la / 1.2) ** 2) + .022 * la
    c = mix(c, hexc(pal.get('lid', pal['liner'])), sstep(th + .28, th + .02, v) * sstep(1.0, .45, np.abs(la)) * (.8 if 'lid' in pal else 0)); C[m] = mix(c, hexc(pal['liner']), sstep(th + .014, th, v))   # 黑猫的眼皮靠近眼线处提亮，否则闭上眼就看不见眼睛
    m = sel('bag'); d = uvp[m][:, 1] % 10; C[m] = mix(mix(np.broadcast_to(hexc(pal['line']), (m.sum(), 3)), hexc('#B4505F'), sstep(.10, .33, d)), hexc('#4A1F30'), sstep(.4, 1., d))
    m = sel('tongue'); u = uvp[m]; C[m] = mix(mix(np.broadcast_to(hexc('#F58F98'), (m.sum(), 3)), hexc('#D96A78'), sstep(.5, .0, u[:, 1])), hexc('#DE7480'), sstep(.10, .03, np.abs((u[:, 0] + .125) % .5 - .25)) * .35)
    m = sel('fang'); C[m] = hexc('#FFFDF6'); m = sel('whisker'); C[m] = hexc('#F6F2F4' if kind != 'white' else '#D9D0DC')
    M.image(C, path); return C

def collar(A, M, path, ss=2):
    """项圈：贴着脖子的一圈皮带、铃铛和小圆牌。单独网格，权重取最近的脖子皮肤，跟着脖子走。"""
    c, ax = V3(0, -.1035, .2035), unit(V3(0, -.34, .94)); u = V3(1, 0, 0); v = np.cross(ax, u); n = 30; th = np.arange(n) * 2 * np.pi / n; D = np.outer(np.sin(th), u) - np.outer(np.cos(th), v); ts = np.linspace(.02, .10, 161)
    skin = A   # 连脸颊、肩膀一起算，项圈才会压在毛外面
    def rad(o): q = c + ax * o; r = np.array([ts[np.argmax(skin(q + d * ts[:, None]) > 0)] for d in D]); return ndimage.gaussian_filter1d(np.maximum(r, ndimage.gaussian_filter1d(r, 1.5, mode='wrap')), 1.0, mode='wrap')
    H = .0048; rb, rm, rt = rad(-H), rad(0), rad(H); sec = [(-H, rb - .0012), (-H, rb + .0016), (-H * .5, (rb + rm) / 2 + .0030), (H * .5, (rt + rm) / 2 + .0030), (H, rt + .0016), (H, rt - .0012)]; k = len(sec)
    V = np.stack([c + ax * o + D * r[:, None] for o, r in sec], 1).reshape(-1, 3); F = [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(n) for j in range(k)]
    N = vnormals(V, F); out = (N * np.repeat(D, k, 0)).sum(1).mean() > 0; F = F if out else [f[::-1] for f in F]; N = N if out else -N; uv = np.stack([np.repeat(np.minimum(th, 2 * np.pi - th) / np.pi, k), np.tile(np.arange(k) / (k - 1), n)], 1)
    kd = cKDTree(M.V[M.PI == 0]); idx = np.where(M.PI == 0)[0]; names = [b for b in ('spine2', 'chest', 'neck1', 'neck2', 'head') if b in M.W]; WA = np.stack([M.W[b][idx] for b in names], 1)
    TB = M.T[M.PI[M.T[:, 0]] == 0]; bvh = BVHTree.FromPolygons([tuple(v) for v in M.V], [tuple(map(int, t)) for t in TB]); full = np.zeros((len(M.V), len(names))); full[idx] = WA
    def wt(P):
        out = []
        for p in P:
            q, _, t, _ = bvh.find_nearest(Vector(p)); t = TB[t]; A3 = np.stack([M.V[t[1]] - M.V[t[0]], M.V[t[2]] - M.V[t[0]]], 1); b = np.linalg.lstsq(A3, np.array(q) - M.V[t[0]], rcond=None)[0]; b = np.clip([1 - b.sum(), *b], 0, 1); out.append((full[t] * b[:, None]).sum(0) / b.sum())
        out = np.array(out) + 1e-9; return out / out.sum(1)[:, None]
    w = np.stack([wt(c + ax * o + D * r[:, None]) for o, r in ((-H, rb), (0, rm), (H, rt))], 1); w = ndimage.gaussian_filter1d(w, .7, axis=0, mode='wrap'); wv = np.stack([lerp(w[:, 0], w[:, 1], min(1, (o + H) / H)) if o <= 0 else lerp(w[:, 1], w[:, 2], o / H) for o, _ in sec], 1).reshape(-1, len(names)); w = w[:, 1]; band = Part(V, F, 'band', N, uvp=uv, W=limit4({b: wv[:, i] for i, b in enumerate(names)}), island=[int(f[0] // k >= n // 2) * 2 + int(f[0] % k == k - 1) for f in F], line=.6)
    parts = [band]; f0 = D[0]; P0 = c + f0 * (rm[0] + .0030)
    def ball(ct, r, name, sq=1., seg=12, rings=8):
        vs, us = [], []   # 两极用三角形
        for i in range(rings + 1):
            p = math.pi * i / rings
            for j in range(seg + 1): t = 2 * math.pi * j / seg; d = ax * math.cos(p) + (u * math.sin(t) + f0 * math.cos(t) * sq) * math.sin(p); vs.append(ct + d * r); us.append((j / seg, i / rings))
        fs = [(f[0], f[2], f[3]) if i < seg else (f[0], f[1], f[2]) if i >= seg * (rings - 1) else f for i, f in enumerate(grid_faces(rings + 1, seg + 1))]; vs = np.array(vs); nn = unit3(vs - ct); q = Part(vs, [tuple(x for x in f) for f in fix_wind(vs, fs, nn)], name, nn, uvp=us, island=[int(f[0] % (seg + 1) >= seg // 2) for f in fs], line=.6); q.W = {b: np.full(len(vs), w[0, i]) for i, b in enumerate(names)}; return q
    parts += [ball(P0 + f0 * .0078 - ax * .0082, .0090, 'bell'), ball(P0 + f0 * .0012 - ax * .0004, .0030, 'ring', seg=8, rings=5)]
    m = Model('Collar', parts, ['M_cat_collar'], 256, 6); m.texels(ss); S = m.sample(); q = S['part']; uvp = S['uvp']; C = np.zeros((len(q), 3)); b = q == 0; x, y = uvp[b].T
    r = hexc('#E5544E'); C[b] = mix(mix(np.broadcast_to(r, (b.sum(), 3)), hexc('#C93F46'), sstep(.24, .12, np.minimum(y, 1 - y))), hexc('#FFD9A8'), sstep(.10, .06, np.abs(y - .5)) * sstep(.16, .12, np.abs((x * 17) % 1 - .5)))
    b = q == 1; x, y = uvp[b].T; g = mix(np.broadcast_to(hexc('#F8CB4E'), (b.sum(), 3)), hexc('#E39A2E'), sstep(.45, .95, y)); g = mix(g, hexc('#8A5320'), np.maximum(sstep(.030, .018, np.abs(y - .56)), sstep(.016, .008, np.abs(((x + .5) % 1 - .5))) * (y > .60) * (y < .90))); g = mix(g, hexc('#8A5320'), sstep(.055, .035, np.hypot(((x + .5) % 1 - .5) * 1.6, y - .62))); C[b] = mix(g, V3(1, 1, 1), sstep(1.1, .8, np.hypot((x - .93) / .045, (y - .28) / .07)) * .9)
    C[q == 2] = hexc('#F0B43C'); m.image(C, path); return m

# ------------------------------------------------------------------ 动作
MX = np.diag([-1., 1, 1])
def perp(p, u): return p - u * (p @ u)
class Mover:
    """在轴对齐坐标里摆姿势。符号：x+ 低头／翘尾／张嘴，z+ 向自己的左边(+X)转，y+ 身体往左歪。"""
    def __init__(s, A, rig, J, M=None):
        s.A, s.rig, s.J, s.h, s.k = A, rig, J, rig.head, A.sc; s.sole(M) if M else None; s.miss = 0; s.slide = 0; s.air = 0; s.P = {}; s.log = {}
    def sole(s, M):
        """脚掌在地上滚动：俯仰 p 时，脚掌真实底面的最低点要刚好贴地（抬高 h），并且接触点不滑（前后补 Y = -∫h dp）。"""
        s.roll = {}
        for k, b, B in (('F', 'paw_L', s.A.ballF), ('H', 'toe_L', s.A.ballH)):
            q = M.V[(M.PI == 0) & (M.W[b] > .5) & (M.V[:, 2] < .034 * s.A.pk)] - V3(*B); a = np.radians(np.linspace(-60, 110, 341)); h = np.array([-(q[:, 1] * math.sin(x) + q[:, 2] * math.cos(x)).min() for x in a])
            c = np.r_[0, np.cumsum((h[1:] + h[:-1]) / 2 * np.diff(a))]; s.roll[k] = (np.degrees(a), h, -(c - np.interp(0, a, c)))
        T, A = s.h['toe_L'], s.h['foot_L']; q = (M.PI == 0) & (M.W['foot_L'] > .30) & (M.V[:, 2] < A[2] + .012 * s.k) & (M.V[:, 1] > T[1] - .002 * s.k); s.heel = (M.V[q] - T, M.W['foot_L'][q], M.W['shin_L'][q], T - A)
    def heel_z(s, Tt, Rm, Rt, Rs, sg):
        """脚背、趾、小腿三根骨头混合之后，脚跟底面最低处的高度。"""
        q, w, v, c = s.heel; m = V3(sg, 1, 1); q, c = q * m, c * m; return float((Tt[2] + (q @ Rm.T)[:, 2] * w + (q @ Rt.T)[:, 2] * np.clip(1 - w - v, 0, 1) + (((q + c) @ Rs.T)[:, 2] - (Rm @ c)[2]) * v).min())
    def contact(s, k, p): a, h, y = s.roll[k]; return float(np.interp(p, a, h)), float(np.interp(p, a, y))
    def new(s): s.P = {}; return s
    def r(s, b, x=0, y=0, z=0):
        q = s.P.setdefault(b, {}); q['r'] = eul(x, y, z) @ q.get('r', np.eye(3)); return s
    def t(s, b, x=0, y=0, z=0): q = s.P.setdefault(b, {}); q['t'] = q.get('t', 0) + V3(x, y, z) * s.k; return s
    def fk(s): s.M = s.rig.fk(s.P); return s.M
    def at(s, b, p): return s.M[b][:3, :3] @ (np.asarray(p, float) - s.h[b]) + s.M[b][:3, 3]
    def spine(s, x=(0,) * 7, y=(0,) * 7, z=(0,) * 7):
        for b, a, c, d in zip(('hips', 'spine1', 'spine2', 'chest', 'neck1', 'neck2', 'head'), x, y, z): s.r(b, a, c, d)
        return s
    def spine_abs(s, x, y, z):
        """整条脊柱按世界角度摆（团身子时好控制）。"""
        prev = np.eye(3)
        for b, a, c, d in zip(('hips', 'spine1', 'spine2', 'chest', 'neck1', 'neck2', 'head'), x, y, z): R = eul(a, c, d); s.P.setdefault(b, {})['r'] = prev.T @ R; prev = R
        return s
    def lids(s, l, r=None):
        for n, a in (('lid_L', l), ('lid_R', l if r is None else r)): R = s.A.eye.close(a, 22 * math.sin(math.pi * min(max(a, 0), 1))); s.P[n] = dict(r=R if n == 'lid_L' else MX @ R @ MX, s=1 + .078 * float(sstep(.55, 1., a)))
        return s
    def ears(s, x=0, y=0, z=0, L=0, R=0): s.r('ear_L', x + L, y, z); s.r('ear_R', x + R, -y, -z); return s
    def mouth(s, a): s.r('jaw', a); return s
    def breath(s, a, amp=.045): s.P['breath'] = dict(s=(1 + amp * a, 1 + amp * .3 * a, 1 + amp * a)); return s
    def tail(s, dirs):
        """dirs：每节尾骨的世界朝向 (偏航, 仰角)，偏航 0=正后方，90=自己的左边。"""
        n = s.J['ntail']; G = s.M['hips'][:3, :3]; prev = G
        for i in range(n):
            b = f'tail{i + 1}'; yw, p = np.radians(np.array(dirs[i], float)); d = V3(math.sin(yw) * math.cos(p), math.cos(yw) * math.cos(p), math.sin(p)); rd = unit(s.rig.tail[b] - s.rig.head[b])
            R = turn_to(prev @ rd, d) @ prev; s.P[b] = dict(r=prev.T @ R); prev = R
        return s
    def leg(s, a, b, c, S, target, Rend, pole, G, names, end=None):
        pass
    def front(s, sd, B, pitch=0, yaw=0, roll=0, sh=(0, 0, 0), sht=(0, 0, 0), pole=(.12, 1, 0), Rp=None, free=False, gd=None):
        gd = (B[2] < .0006 and not free) if gd is None else gd
        sg = 1 if sd == '_L' else -1; h = s.h; S0, S, E, W = [h[n + sd] for n in ('shoulder', 'upperarm', 'forearm', 'paw')]; B0 = V3(*s.A.ballF) * V3(sg, 1, 1); Mc = s.M['chest']; Gc = Mc[:3, :3]
        q = s.P.setdefault('shoulder' + sd, {}); q['r'] = eul(sh[0], sh[1] * sg, sh[2] * sg); q['t'] = V3(sht[0] * sg, sht[1], sht[2]) * s.k; Gs = Gc @ q['r']; Sp = s.at('chest', S0) + Gc @ q['t'] + Gs @ (S - S0)
        Rp = eul(pitch, roll * sg, yaw * sg) if Rp is None else Rp; B = np.asarray(B, float); Wt = B - Rp @ (B0 - W); a, b = E - S, W - E; pl = unit(Gc @ V3(pole[0] * sg, pole[1], pole[2]))
        d = Wt - Sp; L = np.linalg.norm(d); Ls = np.linalg.norm(a) + np.linalg.norm(b); w = .0255 * Ls; x = L - .972 * Ls
        if x > 0:   # 着地：肩胛全补上；空中：肩胛只滑一点，其余把脚收近
            sl = x - w * (1 - math.exp(-x / w)); c = .009 * s.k; sc = sl if gd else c * (1 - math.exp(-sl / c)); u = d / L; Sp = Sp + u * sc; Wt = Wt - u * (sl - sc); q['t'] = q['t'] + Gc.T @ (u * sc)
            s.slide = max(s.slide, sl if gd else 0); s.air = max(s.air, sl - sc)
        da, db, m = ik2(Sp, Wt, a, b, pl); s.miss = max(s.miss, m if gd else 0); u0 = unit(W - S); n0 = np.cross(perp(E - S, u0), u0); u = unit(Wt - Sp); n = np.cross(perp(pl, u), u); Ra = aim(a, n0, da, n); Rb = aim(b, n0, db, n)
        s.P['upperarm' + sd] = dict(r=Gs.T @ Ra); s.P['forearm' + sd] = dict(r=Ra.T @ Rb); s.P['paw' + sd] = dict(r=Rb.T @ Rp); return m
    def hind(s, sd, B, pitch=0, yaw=0, roll=0, flex=0, pole=(.05, -1, 0), foot=None, gd=None):
        gd = B[2] < .0006 if gd is None else gd
        sg = 1 if sd == '_L' else -1; h = s.h; H0, K, A, T = [h[n + sd] for n in ('thigh', 'shin', 'foot', 'toe')]; B0 = V3(*s.A.ballH) * V3(sg, 1, 1); Gh = s.M['hips'][:3, :3]; Hp = s.at('hips', H0)
        Rt = eul(pitch, roll * sg, yaw * sg); Tt = np.asarray(B, float) - Rt @ (B0 - T); a, b, c = K - H0, A - K, T - A; pl = unit(V3(pole[0] * sg, pole[1], pole[2]))
        def solve(fx, fz):
            if foot is None: Rf = rot('x', fx); a2 = a + Rf @ c; tg = Tt
            else: Rm = aim(c, V3(1, 0, 0), V3(foot[0] * sg, foot[1], fz), V3(1, 0, 0)); a2 = a; tg = Tt - Rm @ c
            da, db, m = ik2(Hp, tg, a2, b, pl); u0 = unit(a2 + b); n0 = np.cross(perp(a2, u0), u0); u = unit(tg - Hp); n = np.cross(perp(pl, u), u); R1 = aim(a2, n0, da, n); R2 = aim(b, n0, db, n); Rm = R1 @ Rf if foot is None else Rm; return R1, R2, Rm, m, s.heel_z(Tt, Rm, Rt, R2, sg)
        fx, fz = flex, foot[2] if foot is not None else 0.; q = solve(fx, fz)
        if gd and q[4] < -.0002:   # 逐步抬脚跟，直到不穿地
            for _ in range(36):
                q1 = solve(fx + 1.2, fz - .015)
                if q1[4] <= q[4]: q1 = solve(fx - 1.2, fz - .015); fx -= 1.2
                else: fx += 1.2
                fz -= .015; q = q1
                if q[4] >= -.0002: break
        R1, R2, Rm, m, _ = q; s.miss = max(s.miss, m if gd else 0)
        s.P['thigh' + sd] = dict(r=Gh.T @ R1); s.P['shin' + sd] = dict(r=R1.T @ R2); s.P['foot' + sd] = dict(r=R2.T @ Rm); s.P['toe' + sd] = dict(r=Rm.T @ Rt); return m
    def stand(s, F=(0, 0), H=(0, 0)):
        for sd, sg, i in (('_L', 1, 0), ('_R', -1, 1)): s.front(sd, V3(*s.A.ballF) * V3(sg, 1, 1) + V3(0, F[i], 0)); s.hind(sd, V3(*s.A.ballH) * V3(sg, 1, 1) + V3(0, H[i], 0))
        return s
def swing(u, duty, stroke, lift, roll=.42, toe=42, fold=62, land=-7, over=1.0):
    """一只脚在一个周期里的 (前后位移, 离地, 脚掌俯仰)。支撑相匀速后移，所以不打滑。"""
    if u < duty: q = u / duty; return stroke * (q - .5), 0., float(toe * sstep(1 - roll, 1, q) + land * sstep(.26, 0, q)), True
    q = (u - duty) / (1 - duty); v = min(stroke / duty * (1 - duty), over * stroke); y0, y1 = stroke / 2, -stroke / 2; q2, q3 = q * q, q * q * q
    y = (2 * q3 - 3 * q2 + 1) * y0 + (q3 - 2 * q2 + q) * v + (-2 * q3 + 3 * q2) * y1 + (q3 - q2) * v; z = lift * math.sin(math.pi * q ** .85) ** 1.15
    return y, z, float(PchipInterpolator([0, .28, .72, .94, 1], [toe, fold, land * 1.2, land * 1.1, land])(q)), False

RF, RH, RF2, RH2 = .010, -.004, .016, -.006
class CatMoves:
    """每个动作：(帧数, 是否循环, 姿势函数 t∈[0,1])。"""
    def __init__(s, m): s.m = m; s.A = m.A; s.pace = {}
    def feet(s, F=0, H=0): return s.m.stand((F, F), (H, H))
    def tail_up(s, base, tip, t=0, sw=0, k=1): return [(sw * math.sin(2 * math.pi * (k * t - .09 * i)) * (i / 5) ** .8, base + (tip - base) * i / 5) for i in range(6)]
    # ---- 站
    def stand0(s): return s.idle(0)
    def idle(s, t):
        m = s.m.new(); br = wave(t, 3); look = 14 * (sstep(.10, .20, t) - sstep(.42, .52, t)) - 11 * (sstep(.58, .68, t) - sstep(.88, .98, t)); nod = 3 * bump(t, .55, .10)
        m.t('hips', .0025 * wave(t, 1), 0, -.0012 + .0010 * br); m.spine(x=(0, 0, 0, 0, -1 + .6 * br, 0, 1 + nod - .4 * br), y=(1.2 * wave(t, 1), 0, 0, -1.2 * wave(t, 1), 0, 0, .22 * look), z=(0, 0, 0, 0, .25 * look, .30 * look, .45 * look))
        m.ears(L=-22 * bump(t, .30, .025) - 16 * bump(t, .345, .022), R=-20 * bump(t, .74, .025), z=2 * wave(t, 2)); m.lids(max(bump(t, .26, .022), bump(t, .80, .022), bump(t, .84, .02))); m.breath(br); m.fk()
        T = lambda i: (30 * math.sin(2 * math.pi * (2 * t - .10 * i)) * (i / 5) ** 1.1, lerp(8, 38, (i / 5)) + 6 * wave(t, 1, -.08 * i)); m.tail([T(i) for i in range(6)]); return s.feet()
    def meow(s, t):
        m = s.m.new(); o = keyed(t, [(0, 0), (.16, 0), (.30, 1), (.52, .92), (.70, .25), (.82, 0), (1, 0)]); up = keyed(t, [(0, 0), (.22, 1), (.62, 1), (.92, 0), (1, 0)]); q = .06 * wave(t, 9) * o
        b = s.idle0(m); m.t('hips', 0, -.004 * up, .002 * up); m.spine(x=(-2 * up, 0, -1 * up, -2 * up, -7 * up, -6 * up, -7 * up - 3 * q)); m.mouth(27 * (o + q)); m.r('tongue1', 5 * o); m.ears(x=-8 * up, y=8 * o); m.lids(float(sstep(.12, .55, o))); m.breath(.8 * up - 1.6 * o); m.fk()
        m.tail([(b[i][0], lerp(b[i][1], 66 - 9 * i, up)) for i in range(6)]); return s.feet()
    def idle0(s, m):
        """idle 第 0 帧的尾巴，作为不循环动作的起止姿势。"""
        t = 0; m.t('hips', 0, 0, -.0012); m.spine(x=(0, 0, 0, 0, -1, 0, 1)); m.breath(0); return [(30 * math.sin(2 * math.pi * (-.10 * i)) * (i / 5) ** 1.1, lerp(8, 38, i / 5) + 6 * wave(0, 1, -.08 * i)) for i in range(6)]
    def stretch(s, t):
        m = s.m.new(); b = s.idle0(m); d = keyed(t, [(0, 0), (.10, .05), (.30, 1), (.62, 1), (.84, .04), (1, 0)]); y = keyed(t, [(0, 0), (.30, 0), (.42, 1), (.56, 1), (.66, 0), (1, 0)]); w = wave(t, 14) * .25 * d * (t < .62)
        m.t('hips', 0, .016 * d, .004 * d); m.spine(x=(25 * d, 1 * d, -4 * d, -2 * d, -13 * d - 8 * y, -14 * d - 8 * y, -4 * d - 12 * y)); m.mouth(33 * y); m.r('tongue1', -6 * y); m.r('tongue2', -14 * y); m.ears(x=-16 * y - 5 * d, y=10 * y); m.lids(max(float(sstep(.1, .7, y)), .30 * d)); m.breath(1.2 * y); m.fk()
        m.tail([(b[i][0] * (1 - d), lerp(b[i][1], (62, 70, 74, 66, 46, 20)[i] + 2 * w, d)) for i in range(6)])
        for sd, sg, a, c in (('_R', -1, .05, .74), ('_L', 1, .13, .82)):
            f = sstep(a, a + .13, t) - sstep(c, c + .13, t); l = .016 * (math.sin(math.pi * np.clip((t - a) / .13, 0, 1)) + math.sin(math.pi * np.clip((t - c) / .13, 0, 1))); m.front(sd, V3(*s.A.ballF) * V3(sg, 1, 1) + V3(.002 * sg * f, -.068 * f, l), pitch=16 * l / .016 - 3 * w, sht=(0, -.010 * d, -.006 * d), pole=(.30 * d + .12, 1, .35 * d)); m.hind(sd, V3(*s.A.ballH) * V3(sg, 1, 1))
        return m
    def pet(s, t):
        m = s.m.new(); a = wave(t, 1); c = math.cos(2 * math.pi * t); p = .5 - .5 * math.cos(4 * math.pi * t)
        m.t('hips', .006 * a, -.004 - .003 * c, .006 + .003 * p); m.spine(x=(-7, 5, 6, 1, -12 - 5 * p, -7 - 4 * p, 10 + 3 * p), y=(3 * a, 0, 0, -2 * a, 7 * a, 7 * a, 13 * a), z=(2 * a, 2 * a, 3 * a, 4 * a, 6 * a, 6 * a, 5 * c)); m.ears(x=-14, y=10 + 6 * p, L=4 * a, R=-4 * a); m.lids(1.); m.breath(wave(t, 3) * .8); m.mouth(1.5 * p); m.fk()
        m.tail([(10 * a * (i / 5) + 16 * wave(t, 1, -.07 * i) * (i / 5), (66, 80, 86, 84, 66, 34)[i] + 5 * wave(t, 2, -.06 * i)) for i in range(6)]); return s.feet()
    # ---- 坐
    def sit_base(s, t, br):
        m = s.m; m.t('hips', 0, -.026, -.0870); m.spine(x=(-54, 8, 12, 11, 8 + .7 * br, 5, 11 - .5 * br)); return m
    def sit_legs(s, skip=None):
        m = s.m; A = s.A
        for sd, sg in (('_L', 1), ('_R', -1)):
            m.hind(sd, V3(.054 * sg, .012, 0), yaw=14, foot=(.16, -1, -.04), pole=(.42, -1, .75))
            if sd != skip: m.front(sd, V3(.0225 * sg, -.071, 0), sht=(-.004, .004, -.010), sh=(-6, 0, 0))
        return m
    def sit_tail(s, t, tip): return [(34 + 0 * t, -24), (68, -6), (104, 1), (138, 1), (166 + tip * .4, 1 + abs(tip) * .1), (186 + tip, 3 + abs(tip) * .35)]
    def sit(s, t):
        m = s.m.new(); br = wave(t, 3); look = 16 * (sstep(.14, .24, t) - sstep(.50, .60, t)); s.sit_base(t, br); m.spine(y=(0, 0, 0, 0, 0, .1 * look, .18 * look), z=(0, 0, 0, 0, .2 * look, .3 * look, .5 * look)); m.breath(br)
        m.ears(R=-22 * bump(t, .36, .03), L=-18 * bump(t, .72, .03)); m.lids(max(bump(t, .12, .03), .55 * bump(t, .80, .13), bump(t, .80, .03))); m.fk(); m.tail(s.sit_tail(t, 26 * max(0, wave(t, 2)) ** 2)); return s.sit_legs()
    def groom(s, t):
        """坐着抬右前爪舔：每个循环舔三下，舌头贴着爪背走。"""
        m = s.m.new(); L = 3; q = (t * L) % 1; lick = .5 - .5 * math.cos(2 * math.pi * q); s.sit_base(t, wave(t, 2)); m.spine(x=(1, 1, 3, 4, 9, 9 + 3 * lick, 13 - 13 * lick), y=(0, 0, 2, 2, -3, -5, -7), z=(0, 0, -2, -4, -6, -7, -5)); m.breath(wave(t, 2) * .7)
        m.ears(x=-6, L=-10 * bump(t, .5, .05)); m.lids(1.); on = sstep(.06, .24, q) * sstep(.97, .74, q); m.mouth(11 * on + 1.5); m.r('tongue1', 5 * on); m.t('tongue1', 0, -.0135 * on, -.0002 * on); m.t('tongue2', 0, -.0040 * on, 0); m.r('tongue2', 16 * on - 26 * on * lick); m.fk()
        lip = m.at('head', s.A.H + V3(0, -.0650, -.0310) * s.A.hs); Gh = m.M['head'][:3, :3]; Rp = Gh @ eul(-158 + 10 * lick, 0, 0) @ eul(0, 0, -8); B = lip + Gh @ V3(0, -.0060, -.0030) - Rp @ (V3(0, lerp(-.012, -.026, lick), lerp(.0285, .0215, lick)) * s.A.pk)   # 接触点靠近脚趾，爪子不挡鼻子
       
        m.tail(s.sit_tail(t, 14 * max(0, wave(t, 1)) ** 2)); s.sit_legs('_R'); m.front('_R', B, Rp=Rp, pole=(.55, .55, -1), sh=(-14, 0, 6), sht=(.002, -.006, 0)); return m
    def sleep(s, t):
        """团成一团：身子往左弯成 C 形，下巴枕在前爪上，尾巴从外侧绕到鼻子前。"""
        m = s.m.new(); br = wave(t, 1); m.t('hips', .012, -.022, -.0800 + .0006 * br)
        m.spine_abs(x=(-2, 0, 2, 10, 52 + .6 * br, 74 + .6 * br, 17 + .5 * br), y=(-16, -14, -10, -6, -2, 0, 12), z=(-74, -44, -12, 20, 54, 80, 101)); m.ears(x=-12, y=8, L=-15 * bump(t, .62, .035)); m.lids(1.); m.breath(br, .085); m.mouth(0); m.fk()
        C = m.M['chest']; G = m.M['hips']; yaw = lambda M: math.degrees(math.atan2(M[1, 0], M[0, 0])); hd = m.at('head', s.A.H + V3(0, -.030, -.060) * s.A.hs)
        for sd, sg in (('_L', 1), ('_R', -1)):
            y = 88 - 10 * sg; m.front(sd, V3(hd[0] - .004 - .004 * sg, hd[1] + .021 * sg, .0005), yaw=y * sg, pole=(.7, .9, .4), sht=(-.004, .004, .002))
            y = yaw(G) + 34 * sg; p = m.at('hips', V3(.054 * sg, -.006, 0)); p[2] = 0; d = rot('z', y) @ V3(0, -1, -.03); q = G[:3, :3] @ V3(.55 * sg, -1, .6); m.hind(sd, p, yaw=y * sg, foot=(d[0] * sg, d[1], d[2]), pole=(q[0] * sg, q[1], .7))
        m.tail([(72, -34), (104, -10), (138, -1), (172, 1), (205, 1), (238, 3)]); return m
    # ---- 走、跑
    def gait(s, t, T, stroke, duty, ph, lift, body):
        s.pace_now = stroke / (duty * T); m = s.m; k = s.A.sc
        for sd, sg in (('_L', 1), ('_R', -1)):
            y, z, p, gd = swing((t - ph['F' + sd]) % 1, duty, stroke, lift[0], **body.get('F', {})); h, dy = m.contact('F', p); y += dy; m.front(sd, V3(*s.A.ballF) * V3(sg, 1, 1) + V3(-.006 * k * sg, y + body.get('yF', 0), z + h), pitch=p, gd=gd, sh=(np.degrees(np.arctan2(-y, .30 * k)) * body.get('sw', 1.35), 0, 0), sht=(0, 0, body.get('scap', 0) * (1. if gd else -.3)))
            y, z, p, gd = swing((t - ph['H' + sd]) % 1, duty, stroke, lift[1], **body.get('H', {})); h, dy = m.contact('H', p); y += dy; m.hind(sd, V3(*s.A.ballH) * V3(sg, 1, 1) + V3(-.007 * k * sg, y + body.get('yH', 0), z + h), pitch=p, gd=gd)
        return m
    def walk(s, t):
        m = s.m.new(); T = 18 / FPS; c = lambda q, k=1: math.cos(2 * math.pi * (k * t - q)); yh, yc = -5.5 * c(0), -5 * c(.25)
        m.t('hips', .0035 * c(.30), 0, -.0110 + .0020 * c(.34, 2)); m.spine(x=(1.2 * c(.30, 2), 0, -.8 * c(.30, 2), -.6 * c(.55, 2), -4, 1, 3 + .8 * c(.45, 2)), y=(3.0 * c(.80), -1, -1, -1.5 * c(.05), 0, 0, 0), z=(yh, (yc - yh) * .35, (yc - yh) * .35, (yc - yh) * .3, -yc * .4, -yc * .35, -yc * .25)); m.breath(0); m.lids(bump(t, .5, .06) * 0); m.ears(z=1.5 * c(.2, 2)); m.fk()
        m.tail([(11 * math.sin(2 * math.pi * (t - .1 * i)) * (i / 5), (30, 48, 58, 58, 46, 26)[i] + 3 * c(.1 * i, 2)) for i in range(6)])
        s.gait(t, T, .136, .62, {'H_L': 0., 'F_L': .25, 'H_R': .5, 'F_R': .75}, (.026, .022), dict(scap=.004, yF=.004, yH=.002)); s.pace['walk'] = s.pace_now; return m
    def run(s, t):
        m = s.m.new(); T = 13 / FPS; f = math.cos(2 * math.pi * (t - .02)); g = math.cos(2 * math.pi * (t - .27)); z = -.007 + .013 * math.cos(4 * math.pi * (t - .385))
        m.t('hips', 0, -.014 * f - .004, z - .004 * f); m.spine(x=(-15 * f + 5 * g, 7 * f, 9 * f, 7 * f - 2 * g, -7 * f - 5 - 2 * g, -4 * f - 2, 3 * f + 6 - 1.5 * g)); m.ears(x=-20 - 4 * g); m.breath(0); m.lids(0); m.fk()
        m.tail([(4 * wave(t, 1, -.1 * i), (16, 22, 20, 14, 8, 4)[i] + 9 * math.cos(2 * math.pi * (t - .25 - .07 * i))) for i in range(6)])
        s.gait(t, T, .172, 3 / 13, {'H_L': 0., 'H_R': 1 / 13, 'F_R': 6 / 13, 'F_L': 7 / 13}, (.044, .040), dict(scap=0, yF=RF, yH=RH, F=dict(roll=.60, toe=42, fold=78, over=.8, land=0), H=dict(roll=.60, toe=42, fold=70, over=.9, land=0))); s.pace['run'] = s.pace_now; return m
    def table(s): return dict(idle=(120, 1, s.idle), sit=(120, 1, s.sit), groom=(72, 1, s.groom), sleep=(90, 1, s.sleep), walk=(18, 1, s.walk), run=(13, 1, s.run), stretch=(84, 0, s.stretch), meow=(42, 0, s.meow), pet=(60, 1, s.pet))

class DogMoves(CatMoves):
    def wagt(s, t, a, k, up=0):
        m = s.m
        for i in range(6): w = math.sin(2 * math.pi * (k * t - .045 * i)); m.r(f'tail{i + 1}', (up if i == 0 else 0), a * w * (.35 if i == 0 else .10), a * w * (1. if i == 0 else .16))
        return m
    def pant(s, t, a, k): q = .5 + .5 * wave(t, k); m = s.m; m.mouth(a + 3.5 * q); m.r('tongue1', 3 + 2 * q); m.t('tongue1', 0, -.0165 - .0015 * q, .0005); m.r('tongue2', 24 + 7 * q); m.t('tongue2', 0, -.003, 0); return m
    def idle(s, t):
        m = s.m.new(); br = wave(t, 3); look = 15 * (sstep(.12, .20, t) - sstep(.40, .49, t)) - 12 * (sstep(.60, .69, t) - sstep(.88, .97, t)); m.t('hips', .0025 * wave(t, 1), 0, -.0040 + .0010 * br)
        m.spine(x=(0, 0, 0, 0, -2 + .6 * br, 0, 1 - .4 * br), y=(1. * wave(t, 1), 0, 0, -1. * wave(t, 1), 0, 0, .15 * look), z=(0, 0, 0, 0, .25 * look, .30 * look, .45 * look)); m.breath(br); m.mouth(3); m.ears(L=-16 * bump(t, .32, .03), R=-16 * bump(t, .78, .03)); m.lids(max(bump(t, .24, .02), bump(t, .66, .02), bump(t, .70, .02))); s.wagt(t, 9, 3); m.fk(); return s.feet()
    def wag(s, t):
        m = s.m.new(); w = wave(t, 3); b = .5 - .5 * math.cos(4 * math.pi * t); m.t('hips', .005 * w, 0, -.0065 + .0015 * wave(t, 6)); m.spine(x=(0, 0, 0, -1, -6 - 2 * b, -3, 4), y=(2.5 * w, 0, 0, -2 * w, 0, 0, 6 * wave(t, 1)), z=(6 * w, -3 * w, -2.5 * w, -2 * w, 0, 1.5 * w, 3 * wave(t, 1))); m.breath(wave(t, 4)); m.ears(x=-14 - 4 * b, y=5); s.pant(t, 15, 4); m.lids(float(sstep(.22, .27, t) - sstep(.78, .83, t))); s.wagt(t, 34, 3, 4); m.fk(); return s.feet()
    def bark(s, t):
        m = s.m.new(); e = lambda c: float(keyed(t, [(0, 0), (c - .085, 0), (c, 1), (c + .06, .80), (c + .17, 0), (1, 0)])); d = lambda c: float(keyed(t, [(0, 0), (c - .16, 0), (c - .070, -.6), (c + .01, 0), (1, 0)])); o = max(e(.24), e(.60)); q = d(.24) + d(.60); al = keyed(t, [(0, 0), (.12, 1), (.80, 1), (1, 0)])
        m.t('hips', 0, .003 * al - .010 * o, -.0040 + .012 * q + .005 * o); m.spine(x=(-1.5 * o - 2 * q, 0, -1.5 * o, -3 * o - 4 * q, -5 * al - 5 * o - 8 * q, -3 * al - 4 * o, 3 * al - 3 * o + 6 * q)); m.mouth(3 + 25 * o); m.r('tongue1', 4 * o); m.ears(x=8 * al - 14 * o); m.breath(1.1 * al - 1.8 * o); m.lids(.0); s.wagt(t, 10 * (1 - al) * 0 + 6 * al * math.sin(math.pi * t), 3, 6 * al); m.fk()
        for sd, sg in (('_L', 1), ('_R', -1)): m.front(sd, V3(*s.A.ballF) * V3(sg, 1, 1) + V3(0, -.012 * o, .012 * o)); m.hind(sd, V3(*s.A.ballH) * V3(sg, 1, 1))
        return m
    def sniff(s, t):
        m = s.m.new(); z = wave(t, 1); c = math.cos(2 * math.pi * t); j = wave(t, 10) * (.5 + .5 * wave(t, 2)); m.t('hips', .004 * z, -.004, -.004); base = dict(y=(1 * z, 0, 0, 1 * z, 0, 0, 5 * c), z=(0, 0, 0, 3 * z, 6 * z, 7 * z, 7 * z)); m.ears(x=8, L=4 * z, R=-4 * z); m.breath(j * .6); m.mouth(3); m.lids(.34 + .5 * bump(t, .5, .03)); s.wagt(t, 14, 2, 5); a = 1.
        for _ in range(14):
            for b in ('hips', 'spine1', 'spine2', 'chest', 'neck1', 'neck2', 'head'): m.P.get(b, {}).pop('r', None)
            m.spine(x=(6 * a, 4 * a, 7 * a, 15 * a, 28 * a, 26 * a, -30 * a + 1.6 * j), **base); m.fk(); e = m.at('head', s.A.H + V3(0, -.108, -.024) * s.A.hs)[2] - (.022 + .006 * j + .010 * (.5 - .5 * c)); a += e / .30
        for sd, sg in (('_L', 1), ('_R', -1)): m.front(sd, V3(*s.A.ballF) * V3(sg, 1, 1) + V3(.012 * sg, .010, 0), sht=(0, .004, 0)); m.hind(sd, V3(*s.A.ballH) * V3(sg, 1, 1))
        return m
    def sit(s, t):
        m = s.m.new(); br = wave(t, 3); tilt = 15 * (sstep(.16, .22, t) - sstep(.46, .54, t)); w = wave(t, 4)
        m.t('hips', 0, -.026, -.0920); m.spine(x=(-50, 6, 10, 10, 8 + .7 * br, 4, 11 - .5 * br), y=(0, 0, 0, 0, 0, .25 * tilt, .75 * tilt), z=(0, 0, 0, 0, 0, 0, .2 * tilt)); m.breath(br); m.ears(x=6 * abs(tilt) / 15, L=-14 * bump(t, .70, .03)); m.mouth(3); s.pant(t, 9 * (1 - .8 * abs(tilt) / 15) + 2, 6) if False else None; m.lids(max(bump(t, .10, .03), bump(t, .62, .03), bump(t, .88, .03))); s.wagt(t, 20, 4, 34); m.fk()
        for sd, sg in (('_L', 1), ('_R', -1)): m.hind(sd, V3(.082 * sg, .020, 0), yaw=14, foot=(.16, -1, -.04), pole=(.42, -1, .75)); m.front(sd, V3(.040 * sg, -.098, 0), sht=(-.004, .004, -.012), sh=(-6, 0, 0))
        return m
    def walk(s, t):
        m = s.m.new(); T = 22 / FPS; c = lambda q, k=1: math.cos(2 * math.pi * (k * t - q)); yh, yc = -4.5 * c(0), -4 * c(.25); m.t('hips', .003 * c(.30), 0, -.0130 + .0020 * c(.34, 2))
        m.spine(x=(1.0 * c(.30, 2), 0, -.6 * c(.30, 2), -.6 * c(.55, 2), -3, 1, 2 + .8 * c(.45, 2)), y=(2.6 * c(.80), -1, -1, -1.2 * c(.05), 0, 0, 0), z=(yh, (yc - yh) * .35, (yc - yh) * .35, (yc - yh) * .3, -yc * .4, -yc * .35, -yc * .25)); m.breath(0); m.ears(x=-3 + 2 * c(.2, 2)); s.pant(t, 8, 2); s.wagt(t, 10, 1); m.fk()
        s.gait(t, T, .200, .62, {'H_L': 0., 'F_L': .25, 'H_R': .5, 'F_R': .75}, (.040, .034), dict(scap=.003, yF=.006, yH=.002, sw=1.2)); s.pace['walk'] = s.pace_now; return m
    def run(s, t):
        m = s.m.new(); T = 14 / FPS; f = math.cos(2 * math.pi * (t - .02)); g = math.cos(2 * math.pi * (t - .27)); z = -.013 + .016 * math.cos(4 * math.pi * (t - .385)); m.t('hips', 0, -.014 * f - .004, z - .004 * f)
        m.spine(x=(-13 * f + 5 * g, 6 * f, 8 * f, 6 * f - 2 * g, -6 * f - 4 - 2 * g, -4 * f - 2, 3 * f + 5 - 1.5 * g)); m.ears(x=-20 - 7 * g); m.breath(0); s.pant(t, 13, 1); m.lids(.12); s.wagt(t, 5, 1, 6 * g); m.fk()
        s.gait(t, T, .258, 3 / 14, {'H_L': 0., 'H_R': 1 / 14, 'F_R': 7 / 14, 'F_L': 8 / 14}, (.068, .062), dict(yF=RF2, yH=RH2, sw=1.2, F=dict(roll=.60, toe=42, fold=78, over=.8, land=0), H=dict(roll=.60, toe=42, fold=70, over=.9, land=0))); s.pace['run'] = s.pace_now; return m
    def table(s): return dict(idle=(120, 1, s.idle), sit=(120, 1, s.sit), walk=(22, 1, s.walk), run=(14, 1, s.run), wag=(40, 1, s.wag), bark=(36, 0, s.bark), sniff=(80, 1, s.sniff))
