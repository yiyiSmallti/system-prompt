# -*- coding: utf-8 -*-
"""锦鲤 koi（三种花色）和彩蛋小鲸 whale_sky（半透明身体 + 发光边）。小鲸按 0.5 米设计，成品乘 6。"""
import copy, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import *
from quadruped import fix_wind, unit3
from bird import scallop, eye_parts

def set_eye(A, C, yaw, pitch, inside, tmax=.3):
    """从头心往 (yaw, pitch) 方向找到表面，把眼球嵌在那里。"""
    y, p = math.radians(yaw), math.radians(pitch); f = V3(math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)); t = np.linspace(0, tmax, 1500); q = C + f * t[len(t) - 1 - np.argmax(inside(C + f * t[:, None])[::-1])]; A.en = f; A.ec = q - f * A.eye['R'] * math.cos(math.radians(A.eye['cap']))
    w = unit(np.cross(V3(0, 0, 1), f)); A.ew = -w if w[1] > 0 else w; u = unit(np.cross(f, A.ew)); A.eu = u if u[2] > 0 else -u; A.lsw = 90
def sheet(B, T, nv, name, th, bow=0., W=None, dens=1., line=.7, ease=1.):
    """薄鳍：B 根线、T 鳍缘线（同样多的点），两面都有，根部厚、边缘收薄。"""
    B, T = np.array(B, float), np.array(T, float); n = len(B); o = T - B; N0 = unit3(np.cross(np.gradient(B * .5 + T * .5, axis=0), o)); V, UV, NN = [], [], []; e = np.ones(n); e[[0, -1]] = .15
    for sg in (1, -1):
        for v in np.linspace(0, 1, nv) ** ease: V.append(B + o * v + N0 * (bow * math.sin(math.pi * v) + sg * th * (1 - v) ** .7 * e)[:, None] if not np.isscalar(bow * v) else B + o * v + N0 * bow * math.sin(math.pi * v) + N0 * (sg * th * (1 - v) ** .7 * e)[:, None]); UV.append(np.stack([np.arange(n) / (n - 1), np.full(n, v)], 1)); NN.append(N0 * sg)
    V, UV, NN = map(np.concatenate, (V, UV, NN)); m = nv * n; F = fix_wind(V, grid_faces(nv, n) + grid_faces(nv, n, off=m), NN); return Part(V, F, name, NN, uvp=UV, W=W or {}, island=[int(f[0] >= m) for f in F], dens=dens, ao=1., line=line)
def chain(y, J, w):
    """沿身体一串关节的平滑权重。J=[(骨, 关节 y)…] 从前往后；第一根管前面。"""
    k = [sstep(j - w, j + w, y) for _, j in J[1:]]; out = {}; rest = np.ones(len(y))
    for (n, _), a in zip(J, k + [np.zeros(len(y))]): out[n] = rest * (1 - a); rest = rest * a
    return out

# ================================================================== 锦鲤
class Koi:
    id = 'koi'; S = 1.1; kinds = ('kohaku', 'sanke', 'ogon'); eye = dict(R=.0128, cap=44); pose0 = 'swim'; tex = 512
    st = np.array([(-.2000, .0020, -.0130, .0085), (-.1940, .0100, -.0200, .0165), (-.1820, .0200, -.0290, .0270), (-.1640, .0300, -.0380, .0365), (-.1400, .0390, -.0450, .0430), (-.1100, .0460, -.0500, .0465), (-.0700, .0510, -.0520, .0470), (-.0200, .0500, -.0500, .0435), (.0300, .0420, -.0420, .0355), (.0750, .0310, -.0310, .0250), (.1150, .0225, -.0225, .0155), (.1500, .0190, -.0190, .0085)])
    JY = [('head', -.2), ('body', -.098), ('b1', .000), ('b2', .044), ('b3', .086), ('b4', .126), ('f1', .168), ('f2', .206)]
    def __init__(s): s.z0 = .0870; set_eye(s, V3(0, -.150, .004), 66, 13, s.inside, .12)
    def dims(s, y): return [PchipInterpolator(s.st[:, 0], s.st[:, i])(np.clip(y, s.st[0, 0], s.st[-1, 0])) for i in (1, 2, 3)]
    def inside(s, P): a, b, w = s.dims(P[:, 1]); return (np.abs(P[:, 0]) / w) ** 2.2 + (np.abs(P[:, 2] - (a + b) / 2) / ((a - b) / 2)) ** 2.2 < 1
    def at(s, y, a):
        """截面 y、角度 a（0=左侧，90=背）处的表面点。"""
        t, b, w = s.dims(np.asarray(y, float)); c, q = np.cos(np.radians(a)), np.sin(np.radians(a)); e = 2 / 2.2; return np.stack(np.broadcast_arrays(w * np.sign(c) * np.abs(c) ** e, y, (t + b) / 2 + (t - b) / 2 * np.sign(q) * np.abs(q) ** e), -1)
    def parts(s):
        ys = np.array([-.2, -.196, -.189, -.178, -.164, -.148, -.130, -.111, -.091, -.070, -.048, -.026, -.004, .017, .037, .056, .074, .091, .107, .122, .137, .150]); seg = 16; an = -90 + 360 * np.arange(seg) / seg; V = np.concatenate([s.at(y, an) for y in ys]); n = len(ys); F = grid_faces(n, seg, True) + [tuple(range(seg))] + [tuple(range((n - 1) * seg, n * seg))]; V = np.r_[V, [[0, -.2012, -.0055], [0, .152, 0]]]; b0 = n * seg
        F = grid_faces(n, seg, True) + [(b0, j, (j + 1) % seg) for j in range(seg)] + [(b0 + 1, b0 - seg + (j + 1) % seg, b0 - seg + j) for j in range(seg)]; C = V.copy(); C[:, 0] = 0; t, b, _ = s.dims(V[:, 1]); C[:, 2] = (t + b) / 2; N = unit3(V - C); F = fix_wind(V, F, N); N = vnormals(V, F); UV = np.stack([V[:, 1], np.r_[np.tile(an, n), [0, 0]]], 1); c = np.array([V[list(f)].mean(0) for f in F])
        body = Part(V, F, 'body', N, uvp=UV, island=(c[:, 0] > 0).astype(int), dens=np.where(c[:, 1] < -.105, 1.35, 1.)); out = [body] + eye_parts(s)[:2]
        # 嘴唇是一圈肉环，中间是口腔
        c = V3(0, -.2010, -.0068); f = unit(V3(0, -1, -.35)); u = unit(V3(0, 0, 1) - f * f[2]); x = V3(1, 0, 0); m, k = 10, 5; V = []; N = []; UV = []
        for i in range(m):
            a = 2 * math.pi * i / m; d = x * math.cos(a) * .0082 + u * math.sin(a) * .0058; o = unit(d)
            for j in range(k): b = 2 * math.pi * j / k; q = o * math.cos(b) + f * math.sin(b); V.append(c + d + q * .0032); N.append(q); UV.append((i / m, j / k))
        F = fix_wind(np.array(V), [(i * k + j, (i + 1) % m * k + j, (i + 1) % m * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(m) for j in range(k)], np.array(N)); out.append(Part(V, F, 'lip', N, uvp=UV, W={'mouth': np.ones(len(V))}, dens=1.2, ao=1., line=.5, island=[int(min(q) >= m * k // 2) for q in F]))
        D = [c - f * .0010] + [c + x * math.cos(a) * .0082 + u * math.sin(a) * .0058 for a in np.arange(m) * 2 * math.pi / m]; out.append(Part(D, fix_wind(np.array(D), [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)], np.tile(f, (m + 1, 1))), 'gape', np.tile(f, (m + 1, 1)), W={'mouth': np.ones(m + 1)}, ao=1., line=0))
        for p0, p1, p2 in (((.0085, -.1960, -.0120), (.0165, -.1960, -.0190), (.0215, -.1900, -.0260)), ((.0100, -.1920, -.0100), (.0190, -.1890, -.0130), (.0250, -.1810, -.0165))): q, _ = tube_part([p0, p1, p2], [.0015, .0012, .0004], 'barbel', 4, 4, dens=.6, ao=1., line=.3); q.W = {'head': np.ones(len(q.V))}; out += [q, q.mirrored()]
        # 鳍
        L = lambda a, b, n: np.linspace(a, b, n)
        y = L(-.052, .066, 11); B = np.stack([0 * y, y, s.dims(y)[0] - .004], 1); h = np.interp(y, [-.052, -.040, -.020, .066], [.024, .044, .052, .026]); out.append(sheet(B, B + np.stack([0 * y, .020 + .16 * h + .014 * sstep(-.052, .0, y), h], 1), 3, 'dorsal', .0018))
        z = L(.0165, -.0165, 13); a = np.radians(L(44, -44, 13)); k = np.abs(L(-1, 1, 13)); ln = .062 + .052 * k ** 1.3 - .020 * sstep(.88, 1.0, k); out.append(sheet(np.stack([0 * z, 0 * z + .1440, z], 1), np.stack([0 * z, .1440 + np.cos(a) * ln, z + np.sin(a) * ln * 1.05], 1), 5, 'caudal', .0020))
        y = L(.078, .104, 5); B = np.stack([0 * y, y, s.dims(y)[1] + .003], 1); out.append(sheet(B, B + np.stack([0 * y, L(.030, .018, 5), -L(.036, .020, 5)], 1), 3, 'anal', .0014))
        def fan(o, d0, d1, base, ln, nm, bone, bow):
            """扇形的偶鳍。o 根部中心，d0→d1 是最前、最后一根鳍条的方向。"""
            n = 8; d0, d1 = unit(V3(*d0)), unit(V3(*d1)); D = np.array([unit(lerp(d0, d1, t)) for t in L(0, 1, n)]); e = L(-1, 1, n); B = np.array(o) + np.outer(e, unit(d1 - d0)) * base / 2; T = B + D * (ln * (1 - .34 * np.abs(e - .1) ** 2.2))[:, None]; q = sheet(B, T, 4, nm, .0013, bow=bow); v = q.uvp[:, 1]; g = sstep(.30, .75, v); q.W = {bone + '_L': 1 - g, bone + '2_L': g} if nm == 'pec' else {bone + '_L': np.ones(len(v))}; return [q, q.mirrored()]
        out += fan((.0385, -.106, -.0270), (.95, -.05, -.42), (.34, 1.0, -.30), .015, .074, 'pec', 'pec', .006); out += fan((.0200, .004, -.0440), (.78, .30, -.62), (.18, 1.0, -.34), .011, .044, 'pel', 'pel', .003)
        for p in out:
            if not p.W: p.W = chain(p.V[:, 1] if p.name in ('body', 'caudal') else p.V[:, 1] * .6 + .4 * np.interp(p.V[:, 1], [-.06, .12], [-.06, .10]), s.JY, .022)
        out[0].W['body'] = out[0].W['body']; return out
    def joints(s):
        B = [('root', None, (0, 0, 0), (0, -.04, 0)), ('body', 'root', (0, -.030, 0), (0, -.098, 0)), ('head', 'body', (0, -.098, 0), (0, -.19, 0)), ('mouth', 'head', (0, -.199, -.0066), (0, -.21, -.0100))]; Y = dict(s.JY); pr = 'body'
        for a, b in (('b1', 'b2'), ('b2', 'b3'), ('b3', 'b4'), ('b4', 'f1'), ('f1', 'f2'), ('f2', None)): B.append((a, pr, (0, Y[a], 0), (0, Y[b] if b else .245, 0))); pr = a
        for sd, sg in (('_L', 1), ('_R', -1)): B += [('pec' + sd, 'body', (.0375 * sg, -.106, -.0262), (.066 * sg, -.088, -.036)), ('pec2' + sd, 'pec' + sd, (.066 * sg, -.088, -.036), (.095 * sg, -.070, -.046)), ('pel' + sd, 'body', (.0195 * sg, .004, -.0430), (.032 * sg, .030, -.056))]
        return [(n, p, V3(*h) + (V3(0, 0, s.z0) if n != 'root' else 0), V3(*t) + (V3(0, 0, s.z0) if n != 'root' else 0)) for n, p, h, t in B]
    # ---- 上色：鳞片一片一片地定颜色，花斑的边就是鳞片的边
    def scale(s, y, a):
        g = np.linspace(-.104, .150, 300); t, b, _ = s.dims(g); u = np.cumsum(np.r_[0, np.diff(g) / (.215 * (t - b)[1:] / 2 + .0016)]); sx = np.interp(y, g, u); sy = np.abs((a - 90 + 180) % 360 - 180) / 180 * 13.5; d, rid, _ = scallop(sx, sy, .70); r = np.floor(sx); return d, rid, np.interp(r + .5, u, g), sx, sy
    def spots(s, P, L, n): return np.max([1 - np.linalg.norm((P - V3(*c)) / V3(*r), axis=1) for c, r in L], 0) + n
    def body_col(s, P, uv, kind):
        y, a = uv.T; x, _, z = P.T; hd = sstep(-.100, -.108, y - .010 * np.cos(np.radians(a))); d, rid, y0, sx, sy = s.scale(y, a); n = .62 * (fbm(P, 38, 5) - .5) + .16 * (np.sin(rid * 12.9898) * 43758.5453 % 1 - .5) * (1 - hd); Q = P.copy(); Q[:, 1] = np.where(hd > .5, y, lerp(y, y0, .42)); bel = sstep(-.010, -.036, z)
        if kind == 'ogon':
            c = mix(np.broadcast_to(hexc('#F6BE3E'), P.shape), hexc('#FFE9A8'), bel * .85); c = mix(c, hexc('#E79A2C'), sstep(.022, .046, z) * .45); c = mix(c, hexc('#FFF0B4'), sstep(.60, .92, d) * (1 - hd) * (1 - .6 * bel) * .95); c = mix(c, hexc('#DB8B26'), sstep(.34, .06, d) * (1 - hd) * (1 - bel) * .55); c = mix(c, hexc('#FFDF86'), hd * .55 * sstep(.0, .03, z))
        else:
            W = hexc('#FFFCF6'); c = mix(np.broadcast_to(W, P.shape), hexc('#F6EDEE'), bel * .6); c = mix(c, hexc('#DCD6E4'), sstep(.80, .97, d) * (1 - hd) * (1 - bel) * .75)
            RED = [((0, -.140, .050), (.027, .034, .060)), ((.010, -.066, .038), (.050, .040, .058)), ((-.012, .018, .034), (.040, .034, .058)), ((.006, .098, .020), (.026, .026, .046))] if kind == 'kohaku' else [((0, -.138, .050), (.026, .026, .060)), ((-.010, -.050, .040), (.044, .052, .056)), ((.012, .062, .026), (.032, .036, .050))]
            m = sstep(-.03, .03, s.spots(Q, RED, n)); r = mix(np.broadcast_to(hexc('#F0502F'), P.shape), hexc('#D9391F'), sstep(.55, .95, d) * (1 - hd) * .8); r = mix(r, hexc('#FF7A4E'), sstep(.35, .05, d) * (1 - hd) * .45); c = mix(c, r, m)
            if kind == 'sanke': K = [((.024, -.086, .038), (.018, .023, .030)), ((-.022, -.004, .036), (.018, .027, .028)), ((.020, .034, .034), (.013, .019, .022)), ((-.010, .098, .020), (.014, .022, .022)), ((-.034, -.070, .010), (.011, .014, .015))]; m = sstep(-.03, .03, s.spots(Q, K, n * .8)); c = mix(c, mix(np.broadcast_to(hexc('#3B3648'), P.shape), hexc('#5A5470'), sstep(.6, .95, d) * .7), m)
        g = np.abs(y + .1085 - .012 * np.cos(np.radians(a))) ; c = mix(c, c * V3(.80, .74, .80), sstep(.0022, .0007, g) * sstep(.044, .034, z) * .9); q = np.c_[np.abs(x), y, z]; c = mix(c, hexc('#FFB9A8'), sstep(1., .2, np.linalg.norm((q - s.at(-.172, -14)) / V3(.012, .012, .010), axis=1)) * .55)   # 鳃盖线、腮红
        nz = np.linalg.norm((q - s.at(-.1905, 42)) / .0022, axis=1); return mix(c, c * .45, sstep(1., .7, nz) * .8)
    def paint(s, M, kind, path, ss):
        if not hasattr(M, 'tx') or M.tx[1] != ss: M.texels(ss)
        S = M.sample(); P, uvp, part = S['P'], S['uvp'], S['part']; nm = np.array([p.name for p in M.parts]); C = np.ones((len(P), 3), np.float32); sel = lambda *n: np.isin(part, np.where(np.isin(nm, n))[0]); m = sel('body'); C[m] = s.body_col(P[m], uvp[m], kind); G = kind == 'ogon'
        for n in ('eye_L', 'eye_R'): m = sel(n); r = np.hypot(*uvp[m].T); C[m] = mix(eye_paint(uvp[m], *(('#8A5A2A', '#3E2418', '#F2C46A') if G else ('#5A6C8C', '#28324C', '#B9D4EA')), pw=.62, ph=.70), hexc('#5A3A2C' if G else '#4A4458'), sstep(1., 1.07, r))
        m = sel('lip'); C[m] = hexc('#FFD98C' if G else '#FFE3DA'); m = sel('gape'); C[m] = hexc('#9A4650'); m = sel('barbel'); C[m] = hexc('#F0B048' if G else '#FBE9DF'); m = sel('dorsal', 'caudal', 'anal', 'pec', 'pel'); u, v = uvp[m].T; k = np.array([dict(dorsal=16, caudal=24, anal=8, pec=13, pel=9).get(x, 1) for x in nm])[part[m]]; e = np.abs((u * k) % 1 - .5); a, b, c = ('#F7C24A', '#FFE7A0', '#D98F2A') if G else ('#FFFBF6', '#F1F4FF', '#D5D3E6'); f = mix(np.broadcast_to(hexc(a), (len(u), 3)), hexc(b), sstep(.2, 1., v)); f = mix(f, hexc(c), sstep(.16, .05, e) * sstep(0, .3, v) * .65)
        if kind == 'kohaku': f = mix(f, hexc('#F0603C'), sstep(.42, .12, v + .25 * (fbm(P[m], 60, 2) - .5)) * np.isin(nm[part[m]], ('caudal', 'dorsal')) * .85)
        if kind == 'sanke': f = mix(f, hexc('#45405A'), (e < .30) * sstep(.60, .30, v) * np.isin(nm[part[m]], ('pec', 'caudal')) * (np.sin(np.floor(u * k + .5) * 2.4) > .1) * .85)
        C[m] = f; M.image(C, path)
    def swim(s, t):
        """两次摆尾一循环；身体的波从头传到尾，越往后摆得越大。"""
        w = 4 * math.pi * t; a = 1 + .10 * math.cos(2 * math.pi * t); z = lambda A, ph: eul(0, 0, A * a * math.sin(w - 2 * math.pi * ph)); br = math.sin(2 * math.pi * t); P = dict(body=dict(r=eul(1.0 * br, 2.6 * math.sin(w - .9), 2.6 * a * math.sin(w + 2.6)), t=V3(.0036 * a * math.sin(w + .6), 0, .0035 * math.sin(2 * math.pi * (t - .2)))), head=dict(r=z(2.6, .46)))
        for n, A, ph in (('b1', 4.2, .02), ('b2', 7., .10), ('b3', 9.5, .18), ('b4', 12., .26), ('f1', 15., .37), ('f2', 17., .49)): P[n] = dict(r=z(A, ph))
        g = bump(t, .30, .10) + bump(t, .72, .10); P['mouth'] = dict(r=eul(4 * g), s=(1 + .10 * g, 1, 1) if False else (1., 1., 1.)); P['mouth']['t'] = V3(0, -.0016 * g, 0); P['mouth']['s'] = (1 + .05 * g, 1 + .10 * g, .55 + .75 * g)
        for sd, sg in (('_L', 1), ('_R', -1)): o = 0 if sg > 0 else .5; r = math.sin(2 * math.pi * (t + .10) + .5 * o); f = math.sin(w + 1.2 + math.pi * o); P['pec' + sd] = dict(r=eul(-6 + 6 * f, (14 * r + 5 * f) * sg, (10 + 14 * r) * sg)); P['pec2' + sd] = dict(r=eul(0, (12 * math.sin(2 * math.pi * (t - .02) + .5 * o) + 8 * math.sin(w + .2 + math.pi * o)) * sg, 0)); P['pel' + sd] = dict(r=eul(0, 7 * math.sin(w + .4) * sg, 5 * math.sin(w - .4)))
        return P
    def table(s): return dict(swim=(64, 1, s.swim))

# ================================================================== 空中小鲸
class Whale:
    id = 'whale_sky'; S = 6.; kinds = ('',); eye = dict(R=.0234, cap=35, seg=22, skirt=3); pose0 = 'swim'; tex = 1024; GLOW = '#7FD8FF'
    fp = [V3(.066, -.078, -.036), V3(.108, -.062, -.050), V3(.150, -.024, -.058), V3(.176, .024, -.058)]; fr = [.022, .0285, .0230, .0085]; fa = (V3(.34, .06, .94), .30)
    fk = [V3(.004, .208, .022), V3(.044, .222, .024), V3(.084, .250, .028), V3(.112, .284, .034)]; kr = [.0180, .0290, .0230, .0070]; ka = (V3(0, -.10, 1), .27)
    JY = [('head', -.2), ('body', -.075), ('s1', .040), ('s2', .090), ('s3', .138), ('s4', .184)]; lo = V3(-.205, -.245, -.125); hi = V3(.205, .315, .115)
    def __init__(s): s.z0 = .1060; s.soft = 1.; set_eye(s, V3(0, -.110, .002), 56, 2, lambda P: s.core(P) < 0, .2)
    def core(s, P):
        k = s.soft; d = ell(P, (0, -.082, .002), (.0930, .1320, .0860)); d = smin(d, ell(P, (0, .028, .002), (.0800, .1280, .0720)), .05 * k); d = smin(d, ell(P, (0, -.100, -.022), (.0840, .1060, .0700)), .035 * k); q = P * V3(1.25, 1, 1); d = smin(d, cone(q, (0, .090, .008), (0, .212, .022), .0480, .0140) * .85, .05 * k)
        return smin(d, tube(P, [(0, .052, .058), (0, .078, .078), (0, .100, .084)], [.020, .0125, .0050], 7, flat=(V3(1, 0, 0), .55)), .022 * k)   # 小背鳍
    def __call__(s, P): q = np.c_[np.abs(P[:, 0]), P[:, 1:]]; k = s.soft; d = s.core(P); d = smin(d, cull(q, (.03, -.12, -.10), (.20, .06, -.0), lambda p: tube(p, s.fp, s.fr, 14, flat=s.fa)), .022 * k); return smin(d, cull(q, (0, .17, -.01), (.14, .31, .07), lambda p: tube(p, s.fk, s.kr, 14, flat=s.ka)), .022 * k)
    def w(s, P):
        """权重只由位置决定，身体、发光线、体内星点都用它，动起来一致。"""
        q = np.c_[np.abs(P[:, 0]), P[:, 1:]]; W = chain(P[:, 1], s.JY, .030); df, tf = tube(q, s.fp, s.fr, 14, flat=s.fa, want_t=True); dk, tk = tube(q, s.fk, s.kr, 14, flat=s.ka, want_t=True); a = sstep(.016, .002, df) * sstep(.08, .34, tf); b = sstep(.016, .002, dk) * sstep(.10, .42, tk) * (P[:, 1] > .16); g = sstep(.42, .74, tf); W = {n: v * (1 - a) * (1 - b) for n, v in W.items()}
        for sd, sg in (('_L', 1), ('_R', -1)): h = P[:, 0] * sg > 0; W['fp1' + sd] = a * (1 - g) * h; W['fp2' + sd] = a * g * h; W['fk' + sd] = b * h
        return W
    def line(s, pts, r, n=24, name='line', on=True, closed=False, taper=True):
        """贴着表面的发光细线。"""
        C = path(pts, [1] * len(pts), n)[0] if not closed else np.array(pts, float)
        if on: C = project(s, C, 10, .02); h = [s.bvh.find_nearest(Vector(c)) for c in C]; C = np.array([np.array(x[0]) for x in h]); C = ndimage.gaussian_filter1d(C, 1.1, axis=0, mode='nearest') if name == 'rim' else C; h = [s.bvh.find_nearest(Vector(c)) for c in C]; C = np.array([(c + np.array(x[0])) / 2 + np.array(x[1]) * r * .35 for c, x in zip(C, h)])
        rr = np.full(len(C), r) * (np.clip(np.minimum(np.arange(len(C)), np.arange(len(C))[::-1]) / 4, .30, 1) if taper else 1); p, _ = tube_part(C, rr, name, 4, len(C), dens=.05, ao=1., line=0, mat=2); p.W = s.w(p.V); p.occl = False; return p
    def ray(s, C, d, tmax=.3): t = np.linspace(0, tmax, 900); q = C + d * t[:, None]; return q[np.argmax(s.core(q) > 0)]
    def parts(s):
        V, F = polygonize(s, s.lo, s.hi, .0036); V = project(s, V, 2); W = [(V3(0, -.150, 0), .10, .25)] + both(s.fp[2], .055, .55) + both(s.fk[2], .055, .60) + [(V3(0, .215, .022), .035, .4)]; n = 1250
        for _ in range(5):
            Q, G = retopo(s, V, F, int(n), W, 5); k = len(G)
            if abs(k / 1500 - 1) < .10: break
            n *= (1500 / k) ** .9
        s.soft = 1.5; N = unit3(grad(s, Q, .006)); s.soft = 1.; c = np.array([N[list(f)].mean(0) for f in G]); s.bvh = BVHTree.FromPolygons([tuple(v) for v in Q], G); body = Part(Q, G, 'body', N, island=smooth_labels(G, (c[:, 2] < -.05).astype(int)), W=smooth_w(s.w(Q), G, 3, .5)); out = [body]
        e = eye_parts(s)[:2]
        for q, sd in zip(e, S2): q.W = {'eye' + sd: np.ones(len(q.V))}
        out += e; r = .0011; Lr = lambda p: [p, p.mirrored()]
        # 嘴：一条笑着的弧，嘴角在眼睛下面往上翘
        C = V3(0, -.100, .0); a = np.linspace(-92, 92, 41); pt = [s.ray(C, V3(math.sin(math.radians(x)) * math.cos(math.radians(p)), -math.cos(math.radians(x)) * math.cos(math.radians(p)), math.sin(math.radians(p)))) for x, p in zip(a, np.interp(np.abs(a), [0, 30, 62, 78, 86, 92], [-13, -14, -17, -15, -9, 0]))]; out.append(s.line(pt, r * 1.15, 41, 'mouth'))
        for x0 in (0, .024, .048):   # 喉褶
            y = np.linspace(-.176 + abs(x0) * .55, -.006 - abs(x0) * .5, 14); p = s.line([(x0 * (1 + .25 * math.sin(math.pi * k / 13)), v, -.110) for k, v in enumerate(y)], r * .75, 20, 'pleat'); out += [p] if x0 == 0 else Lr(p)
        def rim(pts, rad, flat, t0, n=15):
            """鳍的外缘：沿中线左右各偏一个半径，绕过鳍尖。"""
            C, R, t = path(pts, rad, 60); T = unit3(np.gradient(C, axis=0)); X = unit3(np.cross(np.tile(unit(flat[0]), (60, 1)), T)); i = np.linspace(int(60 * t0), 59, n).astype(int); tip = C[-1] + T[-1] * R[-1] * .98; return np.concatenate([C[i] + X[i] * R[i][:, None], [tip], (C[i] - X[i] * R[i][:, None])[::-1]])
        out += Lr(s.line(rim(s.fp, s.fr, s.fa, .36), r, name='rim', closed=True)); out += Lr(s.line(rim(s.fk, s.kr, s.ka, .22), r, name='rim', closed=True)); y = np.linspace(.100, .196, 12); out.append(s.line([(0, v, .09) for v in y], r * .9, 18, 'ridge')); y = np.linspace(-.150, .050, 14); out.append(s.line([(0, v, .115) for v in y], r * .7, 24, 'ridge'))
        # 体内的星座：潜空间里的点和连线
        rg = np.random.default_rng(11); D = []
        while len(D) < 17:
            p = V3(rg.uniform(-.060, .060), rg.uniform(-.160, .175), rg.uniform(-.045, .055))
            if s.core(p[None])[0] < -.016 and all(np.linalg.norm(p - q) > .034 for q in D): D.append(p)
        D = np.array(D); O = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); of = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
        for i, p in enumerate(D): k = (.0042, .0030, .0024)[i % 3]; q = Part(p + O * k * V3(.72, .72, 1.25), of, 'dot', O, mat=2, dens=.05, ao=1., line=0); w = s.w(p[None]); q.W = {n: np.full(6, v[0]) for n, v in w.items()}; q.occl = False; out.append(q)
        done = {0}; ed = []   # 最小生成树
        while len(done) < len(D): a, b = min(((i, j) for i in done for j in range(len(D)) if j not in done), key=lambda e: np.linalg.norm(D[e[0]] - D[e[1]])); ed.append((a, b)); done.add(b)
        for a, b in ed: q, _ = tube_part([D[a], (D[a] + D[b]) / 2, D[b]], [.00045] * 3, 'link', 3, 3, cap=False, dens=.05, ao=1., line=0, mat=2, island=[0] * 6); q.W = s.w(q.V); q.occl = False; out.append(q)
        for p in out: p.W = limit4(p.W)
        del s.bvh; return out
    def joints(s):
        Y = dict(s.JY); Z = lambda y: float(np.interp(y, [0, .09, .212], [0, .008, .022])); B = [('root', None, (0, 0, 0), (0, -.10, 0)), ('body', 'root', (0, -.020, 0), (0, -.075, 0)), ('head', 'body', (0, -.075, 0), (0, -.19, 0))]; pr = 'body'
        for a, b in (('s1', 's2'), ('s2', 's3'), ('s3', 's4'), ('s4', None)): y0, y1 = Y[a], Y[b] if b else .225; B.append((a, pr, (0, y0, Z(y0)), (0, y1, Z(y1)))); pr = a
        for sd, sg in (('_L', 1), ('_R', -1)): m = V3(sg, 1, 1); B += [('fk' + sd, 's4', V3(.022, .213, .023) * m, s.fk[3] * m), ('fp1' + sd, 'body', V3(.074, -.074, -.038) * m, V3(.128, -.045, -.055) * m), ('fp2' + sd, 'fp1' + sd, V3(.128, -.045, -.055) * m, s.fp[3] * m), ('eye' + sd, 'head', s.ec * m, (s.ec + s.en * .02) * m)]
        return [(n, p, V3(*h) + (V3(0, 0, s.z0) if n != 'root' else 0), V3(*t) + (V3(0, 0, s.z0) if n != 'root' else 0)) for n, p, h, t in B]
    def paint(s, M, kind, path, ss):
        M.texels(ss); S = M.sample(); P, N, uvp, part = S['P'], S['N'], S['uvp'], S['part']; nm = np.array([p.name for p in M.parts]); C = np.ones((len(P), 3), np.float32); sel = lambda *n: np.isin(part, np.where(np.isin(nm, n))[0]); m = sel('body'); p, n = P[m], N[m]; q = np.c_[np.abs(p[:, 0]), p[:, 1:]]; f = fbm(p, 12, 3, 4) - .5; g = fbm(p, 26, 8, 3) - .5; up = sstep(-.45, .55, n[:, 2] + .7 * f + p[:, 2] * 4)
        c = mix(np.broadcast_to(hexc('#DDF6FF'), p.shape), hexc('#5FB4F0'), up); c = mix(c, hexc('#4A84E0'), sstep(.55, 1., up) * sstep(-.10, .25, f + .5 * g) * .75); c = mix(c, hexc('#B79CF2'), sstep(.10, .34, g + .4 * f) * .55); c = mix(c, hexc('#9FE6FF'), sstep(.02, .0, tube(q, s.fp, s.fr, 14, flat=s.fa)) * .35); rg = np.random.default_rng(4)
        v = M.V[M.PI == 0]; K = v[rg.choice(len(v), 150, replace=False)] + rg.normal(0, .004, (150, 3)); R = rg.uniform(.0008, .0022, 150); d, j = cKDTree(K).query(p); c = mix(c, hexc('#FFFFFF'), sstep(1.1, .7, d / R[j]) * .95); c = mix(c, hexc('#E9FAFF'), sstep(4., 1., d / R[j]) * .35)
        ck = np.linalg.norm((q - (s.ec + V3(-.002, -.010, -.024))) / V3(.020, .016, .0105), axis=1); c = mix(c, hexc('#FFA9C8'), sstep(1.15, .35, ck) * .8); C[m] = c
        for n_ in ('eye_L', 'eye_R'): m = sel(n_); r = np.hypot(*uvp[m].T); C[m] = mix(eye_paint(uvp[m], '#3E7BD8', '#1D2F78', '#9FF0FF', pw=.62, ph=.72), hexc('#27407E'), sstep(1., 1.07, r))
        m = np.isin(part, [i for i, x in enumerate(M.parts) if x.mat == 2]); C[m] = 1.; M.image(C, path)
    def tail(s, P, t, k, A=1., bias=0.):
        for n, a, ph in (('s1', 3.5, .02), ('s2', 6., .09), ('s3', 9., .17), ('s4', 15., .27)): P[n] = dict(r=eul(A * a * math.sin(2 * math.pi * (k * t - ph)) + bias * a / 8))
        for sd, sg in (('_L', 1), ('_R', -1)): P['fk' + sd] = dict(r=eul(0, A * 13 * math.sin(2 * math.pi * (k * t - .40)) * sg, 0))
    def swim(s, t):
        """尾巴上下慢慢打水，身子跟着起伏，两只前鳍像翅膀一样托着。"""
        S = math.sin; w = 2 * math.pi * t; P = dict(body=dict(r=eul(-3.2 * S(w + .55), 2.5 * S(w + 1.), 1.6 * S(w)), t=V3(0, 0, .0115 * S(w - .5))), head=dict(r=eul(2.4 * S(w + 1.1), 0, 1.5 * S(w + 2.)))); s.tail(P, t, 1); bl = bump(t, .52, .030) + bump(t, .60, .026)
        for sd, sg in (('_L', 1), ('_R', -1)): P['fp1' + sd] = dict(r=eul(5 * S(w - .3), (4 + 15 * S(w - .9)) * sg, 7 * S(w + .4) * sg)); P['fp2' + sd] = dict(r=eul(0, 14 * S(w - 1.9) * sg, 0)); P['eye' + sd] = dict(s=(1, 1, 1 - .90 * bl))
        return P
    def breach(s, t):
        """从 z=0 下面斜冲上来，转着身翻过最高点，肚皮朝天落回去；首尾都整条沉在 z=0 以下。"""
        n = 120; f = t * n; ia = lambda a, b: float(sstep(a, b, f)); u = np.clip(t, 0, 1); z0, zp = -.52, .40; z = z0 + (zp - z0) * 4 * u * (1 - u); y = .27 - .54 * u; pt = -math.degrees(math.atan2((zp - z0) * 4 * (1 - 2 * u), .54)) * .94; roll = 205 * float(sstep(.24, .90, u)); kick = (1 - ia(38, 66)) + .45 * ia(100, 118); arch = math.sin(math.pi * np.clip((u - .22) / .62, 0, 1)); sp = math.sin(math.pi * np.clip((u - .26) / .58, 0, 1)) ** .8; S = math.sin
        R = rot('x', pt) @ rot('y', roll); P = dict(body=dict(r=R, t=V3(0, y, z)), head=dict(r=eul(-9 * arch + 2 * S(12 * t), 0, 4 * S(9 * t) * arch))); s.tail(P, t, 3.2, 1.25 * kick, -34 * arch); bl = bump(t, .56, .030)
        for sd, sg in (('_L', 1), ('_R', -1)): o = S(2 * math.pi * (2.2 * t) + (0 if sg > 0 else 1.1)); P['fp1' + sd] = dict(r=eul(6 * o * sp, (34 * (1 - sp) - 40 * sp + 9 * o * sp) * sg, (26 * (1 - sp) - 12 * sp) * sg)); P['fp2' + sd] = dict(r=eul(0, (10 * (1 - sp) - 18 * sp + 12 * S(2 * math.pi * 2.2 * t - 1.) * sp) * sg, 0)); P['eye' + sd] = dict(s=(1, 1, 1 - .90 * bl))
        return P
    def table(s): return dict(swim=(90, 1, s.swim), breach=(120, 0, s.breach))
S2 = ('_L', '_R')

REG = dict(koi=Koi, whale_sky=Whale)
def make(id, ss, OUT, mat, anim=False, cache=None):
    import pickle; A = REG[id](); wh = id == 'whale_sky'; tag = lambda k: f'_{k}' if k else ''; k0 = A.kinds[0]; mt = [f'M_{id}{tag(k0)}', f'M_{id}_eye{tag(k0)}'] + ([f'M_{id}_glow'] if wh else []); mats = {}
    if anim: A, M = pickle.load(open(cache, 'rb'))
    else: M = Model(id.capitalize() if not wh else 'Whale', A.parts(), mt, A.tex, 5)
    for k in A.kinds: t = f'{id}{tag(k)}.png'; anim or A.paint(M, k, str(OUT / 'tex' / t), ss); mats[f'M_{id}{tag(k)}'] = mat(t, kind='glass', shade='#A9B4E8', alpha=.50, rim=A.GLOW, night=.5) if wh else mat(t); mats[f'M_{id}_eye{tag(k)}'] = mat(t, shade='#E3DCF0', night=.6 if wh else 0)
    if wh: mats[f'M_{id}_glow'] = mat(None, color=A.GLOW, shade=A.GLOW, kind='lamp', night=3)
    if not anim and cache: x = M.__dict__.pop('tx', None); pickle.dump((A, M), open(cache, 'wb')); M.tx = x
    rig = Rig(id, [(n, p, V3(*h) * A.S, V3(*t) * A.S) for n, p, h, t in A.joints()]); arm = rig.make(); G = copy.copy(M); G.V = (M.V + V3(0, 0, A.z0)) * A.S; o = G.build(); attach(o, arm); tab = A.table()
    def sc(P): return {b: {**q, 't': np.asarray(q['t']) * A.S} if 't' in q else q for b, q in P.items()}
    clips = {n: (f, l, lambda t, fn=fn: sc(fn(t))) for n, (f, l, fn) in tab.items()}; [fn(.3) for _, _, fn in tab.values()]
    # 巡游速度：斯特劳哈尔数取 0.3，由摆尾幅度和频率推出来
    f, _, fn = tab['swim']; b, off = ('f2', V3(0, .05, 0)) if not wh else ('s4', V3(0, .05, 0)); q = []
    for i in range(f): m = rig.fk(sc(fn(i / f))); q.append((m[b] @ np.r_[off * A.S, 1])[:3])
    amp = np.ptp(np.array(q)[:, 2 if wh else 0]); hz = (1 if wh else 2) * FPS / f; pace = {'swim': amp * hz / .30}; extra = {'clip_info': getattr(A, 'info', {})}
    if len(A.kinds) > 1: extra['variants'] = {k: [f'M_{id}{tag(k)}', f'M_{id}_eye{tag(k)}'] for k in A.kinds}
    if wh:   # 出水、最高点、落水的时刻：从骨架上量
        n, _, fn = tab['breach']; Z = np.array([[(m[b] @ np.r_[V3(*o) * A.S, 1])[2] for b, o in (('body', (0, 0, 0)), ('head', (0, -.139, 0)), ('s4', (0, .090, .010)), ('fk_L', (.070, .070, .010)), ('fk_R', (-.070, .070, .010)))] for m in (rig.fk(sc(fn(i / n))) for i in range(n + 1))])
        top = int(Z[:, 0].argmax()); extra['clip_info'] = {'breach': {'leave': round(int(np.argmax(Z.max(1) > 0)) / FPS, 3), 'apex': round(top / FPS, 3), 'splash': round((top + int(np.argmax(Z[top:].min(1) < 0))) / FPS, 3)}}; print('跃水', extra['clip_info'])
    if wh: extra['lamps'] = [{'pos': [0, round(A.z0 * A.S, 2), 0], 'color': A.GLOW, 'range': 4.5}]
    return dict(rig=rig, meshes=[(o, G)], clips=clips, mats=mats, pace=pace, collider='none', extra=extra, far=(290, ('dot', 'link', 'pleat', 'ridge', 'mouth', 'rim')) if wh else None, pose0='swim', sc=1.1 if not wh else 6.)
