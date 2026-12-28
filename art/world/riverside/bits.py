"""到处都用的小件：牌子、路牌、壁灯、花坛、救生圈、旗子、风车、拱窗。"""
import math
import numpy as np

import paint as tx
from kit import A, PI, TAU, Part, arc, arch, norm, rad, rx, ry, rz, rrect


def loop_frame(P, ring, fr, t, mat, y=0., c=.012):
    """把正面看逆时针的轮廓（X,Z）做成一圈边框：向外宽 fr，厚 t，正面朝 -Y，背面在 y。"""
    r = A(ring, float); pts = np.c_[r[:, 0], np.full(len(r), y), r[:, 1]]
    return P.sweep(pts, [(0, 0), (fr, 0), (fr, t - c), (fr - c, t), (c, t), (0, t - c)], mat, closed=True, up=(0, -1, 0), ang=20)


def decal(P, mat, ring, y=0., box=None, back=False):
    """把图集里的一张图按外接框贴到任意轮廓上（X,Z 平面，正面朝 -Y）。"""
    from mathutils import geometry
    r = A(ring, float); lo, hi = (r.min(0), r.max(0)) if box is None else (A(box[:2]), A(box[2:]))
    f = A(geometry.tessellate_polygon([[(p[0], p[1], 0) for p in r]])); q = r[f]; ar = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
    f[ar < 0] = f[ar < 0][:, ::-1]; q = r[f]; u0, v0, u1, v1 = tx.atlas(mat, (0, 0, 1, 1)); t = (q - lo) / (hi - lo)
    UV = np.stack([u0 + (u1 - u0) * t[..., 0], v0 + (v1 - v0) * t[..., 1]], -1); X = np.stack([q[..., 0], np.full(q.shape[:2], y), q[..., 1]], -1)
    if back: X = X[:, ::-1]; UV = UV[:, ::-1]
    return P.emit(mat, X, np.broadcast_to(A([0, 1. if back else -1., 0]), X.shape), UV)


def panel(w, h, key, frame='paint.navy', fr=.035, t=.05, back='paint.lgray', two=False):
    """带边框的牌子，中心在原点，正面朝 -Y。two=True 时背面也有图。"""
    P = Part(); ring = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    loop_frame(P, ring, fr, t, frame, y=t / 2, c=min(.01, t * .3)); y = -max(t / 2 - .012, t * .3)
    P.rect(key, [(-w / 2, y, -h / 2), (w / 2, y, -h / 2), (w / 2, y, h / 2), (-w / 2, y, h / 2)])
    q = [(w / 2, -y, -h / 2), (-w / 2, -y, -h / 2), (-w / 2, -y, h / 2), (w / 2, -y, h / 2)]
    return P.rect(key, q) if two else P.quads(back, [q])


def globe(P, c, r=.13, base='paint.navy', lamp='lamp.lwarm'):
    """柱头圆灯。"""
    x, y, z = c; P.lathe([(r * .75, z), (r * .75, z + .04), (r * .45, z + .07)], base, 10, (x, y, 0), bot=True); P.ball((x, y, z + .06 + r * .92), r, lamp, 12, 8); return P.lathe([(r * .5, z + .06 + r * 1.78), (.012, z + .06 + r * 2.25)], base, 8, (x, y, 0))


def sconce(k=1.):
    """壁灯：背板、弯臂、小灯笼，挂在 y=0 的墙上。"""
    P = Part(); P.box((0, -.012, -.1), (.1, .024, .2), 'paint.navy', .006); P.tube([(0, -.02, .02), (0, -.10, .07), (0, -.18, .05), (0, -.19, -.01)], .012, 'paint.navy', 6)
    P.lathe([(.05, -.05), (.075, -.05), (.085, -.035), (.012, .0)], 'paint.navy', 8, (0, -.19, 0)); P.lathe([(.042, -.21), (.062, -.05)], 'lamp.lwarm', 8, (0, -.19, 0), bot=True); P.cyl((0, -.19, -.235), .05, .025, 'paint.navy', 8); return P if k == 1 else P.tf(k=k)


def ringbuoy(r=.3, t=.055):
    """救生圈，贴在 y=0 的墙上，正面朝 -Y。"""
    P = Part(); M = rx(PI / 2)
    for i in range(8):
        a = np.linspace(i * TAU / 8, (i + 1) * TAU / 8, 5); b = np.arange(8) / 8 * TAU
        G = np.stack([[(math.cos(p) * (r + t * math.cos(q)), t * .8 * math.sin(q), math.sin(p) * (r + t * math.cos(q))) for q in b] for p in a])
        P.grid(G, 'paint.white' if i % 2 else 'paint.coral', cv=True, ang=70, flip=True)
    return P.tf(None, (0, -t * .8, 0))


def window(w, h, mull=(1, 1), frame='stone.cope', bar='paint.white', pane='window', fr=.09, t=.16, sill=True, top=True):
    """拱窗或方窗：窗框、内缩的玻璃、窗棂、窗台。底边中点在原点，墙面在 y=0。"""
    P = Part(); ring = arch(w, h, 10) if top else A([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]); loop_frame(P, ring, fr, t, frame, y=.06, c=.018); y = -.02
    from mathutils import geometry
    f = A(geometry.tessellate_polygon([[(p[0], p[1], 0) for p in ring]])); q = ring[f]; ar = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]); f[ar < 0] = f[ar < 0][:, ::-1]; q = ring[f]
    X = np.stack([q[..., 0], np.full(q.shape[:2], y), q[..., 1]], -1); P.emit(pane, X, np.broadcast_to(A([0, -1., 0]), X.shape), np.stack([q[..., 0] / w + .5, q[..., 1] / h], -1))
    s = lambda x: h - w / 2 + math.sqrt(max((w / 2) ** 2 - x * x, 0)) if top else h
    for i in range(mull[0]): x = w * ((i + 1) / (mull[0] + 1) - .5); P.box((x, y - .015, 0), (.032, .05, s(x) + .02), bar, .006, skip='kb')
    for i in range(mull[1]): z = (h - (w / 2 if top else 0)) * (i + 1) / (mull[1] + (0 if top else 1)); P.box((0, y - .013, z - .016), (w + .02, .044, .032), bar, .006, skip='k')
    if sill: P.box((0, -.09, -.12), (w + 2 * fr + .12, .3, .09), frame, .015)
    return P.rnd()


def pot(P, c, r=.2, h=.3, mat='paint.brick', fl=('daisy', 'bloom'), g=None, leaf=True):
    x, y, z = c; P.lathe([(r * .68, z), (r * .95, z + h * .8), (r * 1.06, z + h * .8), (r * 1.06, z + h), (r * .9, z + h), (r * .88, z + h * .88)], mat, 12, (x, y, 0)); P.fan(arc(r * .9, 0, TAU, 10, (x, y), z + h * .9)[:-1], 'paint.soil')
    if leaf: P.card('leaf.' + fl[int(x * 13 + y * 7) % len(fl)], (x, y, z + h * .86), r * 3.0, r * 1.9, yaw=x + y, cross=3, sway=.25)
    return P


def bed(P, ring, z, h=.42, t=.2, soil='grass', wall='stone.plain', cope='stone.cope', fl=(), n=0, seed=1, k=(.8, 1.1)):
    """花坛：逆时针轮廓（内沿），外面一圈矮墙，里面土面。fl 是撒的花草键名。"""
    from mathutils import geometry
    g = np.random.default_rng(seed); r = A(ring, float); pts = np.c_[r, np.full(len(r), z)]
    P.sweep(pts, [(0, 0), (t, 0), (t, h - .07), (0, h - .07)], wall, closed=True, mats=[None, wall, None, None], ang=30)
    P.sweep(pts, [(-.02, h - .12), (t + .025, h - .07), (t + .025, h - .015), (t + .01, h), (-.005, h), (-.02, h - .015)], cope, closed=True, mats=[cope, cope, 'stone.edge' if cope.startswith('stone') else cope, cope, cope, cope], ang=30)
    f = A(geometry.tessellate_polygon([[(p[0], p[1], 0) for p in r]])); q = r[f]; ar = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]); f[ar < 0] = f[ar < 0][:, ::-1]; q = r[f]
    X = np.concatenate([q, np.full(q.shape[:2] + (1,), z + h - .09)], -1); P.emit(soil, X, np.broadcast_to(A([0, 0, 1.]), X.shape), X[..., :2] / 4. if soil == 'grass' else None, r=-.9)
    if n: scatter_in(P, r, z + h - .1, fl, n, seed, k)
    return P


def scatter_in(P, ring, z, keys, n, seed=1, k=(.8, 1.15), size=(.62, .42), sway=.35, gap=.0):
    """在多边形里撒叶片（拒绝采样）。"""
    g = np.random.default_rng(seed); r = A(ring, float); lo, hi = r.min(0), r.max(0); out = []; tries = 0
    while len(out) < n and tries < n * 60:
        tries += 1; p = lo + (hi - lo) * g.random(2); a, b = r, np.roll(r, -1, 0); c = (a[:, 1] > p[1]) != (b[:, 1] > p[1]); x = a[:, 0] + (p[1] - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
        if (c & (p[0] < x)).sum() % 2 and all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > gap * gap for q in out): out.append(p)
    for i, p in enumerate(out):
        key = keys[i % len(keys)]; s = g.uniform(*k); P.card('leaf.' + key, (p[0], p[1], z), size[0] * s, size[1] * s, yaw=g.uniform(0, PI), cross=2, sway=sway, r=(.78, 1.))
    return P


def signpost(arms, h=2.5):
    """指路牌：木柱 + 几块箭头板。arms: [(key, 朝向 yaw（箭头指向）, 高度)]，自身不转。"""
    P = Part(); P.cyl((0, 0, 0), .11, .1, 'stone.plain', 10); P.cyl((0, 0, .1), .05, h - .1, 'wood.dark', 10); P.lathe([(.045, h), (.065, h), (.065, h + .03), (.0, h + .10)], 'paint.blue', 10)
    for key, yaw, z in arms:
        w, t, hh = .92, .034, .19; B = Part(); s = [(-.12, -hh / 2), (w - .1, -hh / 2), (w, 0), (w - .1, hh / 2), (-.12, hh / 2), (-.06, 0)]
        B.prism(s, t, 'wood.edge', .006, side='wood.honey', M=rx(PI / 2), t=(0, t / 2, 0)); e = .008
        B.rect('print.' + key, [(-.02, -t / 2 - e, -.084), (w - .11, -t / 2 - e, -.084), (w - .11, -t / 2 - e, .084), (-.02, -t / 2 - e, .084)])
        B.rect('print.' + key, [(w - .11, t / 2 + e, -.084), (-.02, t / 2 + e, -.084), (-.02, t / 2 + e, .084), (w - .11, t / 2 + e, .084)])
        P.add(B.tf(rz(PI / 2 - rad(yaw)), (0, -.0, z)))
    return P


def pinwheel(r=.2, cols=('paint.rose', 'paint.white', 'paint.sky', 'paint.lemon')):
    """风车的转轮：四片折叶，转轴沿 Y。"""
    P = Part()
    for i in range(4):
        a = i * PI / 2; q = lambda x, z, y: (x * math.cos(a) - z * math.sin(a), y, x * math.sin(a) + z * math.cos(a)); c, p1, p2, p3 = q(0, 0, 0), q(r, .0, .0), q(r * .82, r * .72, -.012), q(.0, .012, -.05)
        for T in ([c, p1, p2], [c, p2, p3]):
            t = A(T); n = norm(np.cross(t[1] - t[0], t[2] - t[0])); s = 1 if n[1] < 0 else -1; t = t if s > 0 else t[::-1]
            P.emit(cols[i], [t], [n * s]); P.emit(cols[i] + '!', [t[::-1]], [-n * s])
    P.ball((0, -.05, 0), .02, 'paint.yellow', 8, 4); return P


def hang(P, key, p, w, h, yaw=0., out=(0, 0, 1), sway=.5, rows=2, bend=0., cross=1, r=(.78, 1.), b=0., narrow=1.):
    """垂下来的藤蔓：p 是挂点（上边中点），叶片往下长；法线偏向 out。"""
    u0, v0, u1, v1 = tx.atlas('leaf.' + key, (0, 0, 1, 1)); p = A(p, float); n = norm(A(out, float) + A([0, 0, .35]))
    for c in range(cross):
        a = yaw + c * PI / cross; x = A([math.cos(a), math.sin(a), 0.]); f = A([-math.sin(a), math.cos(a), 0.]); t = np.linspace(0, 1, rows + 1)
        C = p - np.outer(t * h, [0, 0, 1.]) + np.outer(bend * t * t * h, f); ww = w / 2 * (1 + (narrow - 1) * t)[:, None]
        L, R = C - x * ww, C + x * ww; Q = np.stack([L[1:], R[1:], R[:-1], L[:-1]], 1); V = v1 - (v1 - v0) * t
        U = np.stack([np.stack([np.full(rows, u0), V[1:]], 1), np.stack([np.full(rows, u1), V[1:]], 1), np.stack([np.full(rows, u1), V[:-1]], 1), np.stack([np.full(rows, u0), V[:-1]], 1)], 1)
        T = np.stack([t[1:], t[1:], t[:-1], t[:-1]], 1); i = [0, 1, 2, 0, 2, 3]
        P.emit('leaf.' + key, Q[:, i].reshape(-1, 3, 3), np.broadcast_to(n, (rows * 2, 3, 3)), U[:, i].reshape(-1, 3, 2), g=(sway * T ** 1.4)[:, i].reshape(-1, 3), r=(r[0] + (r[1] - r[0]) * T)[:, i].reshape(-1, 3), b=b)
    return P


def windsock(L, r, top='paint.blue', belly='paint.white', fin='paint.navy', whale=True):
    """挂在旗杆上的鲸鱼风向袋：嘴在原点，顺风往 +X 飘。"""
    P = Part(); n = 9; t = np.linspace(0, 1, n); rr = r * np.interp(t, [0, .12, .38, .75, 1], [.80, .98, 1., .52, .20]); z = -.10 * L * t ** 1.6 + .035 * L * np.sin(t * 5.2) * t; y = .05 * L * np.sin(t * 4.) * t
    for a0, a1, m in ((-.25, PI + .25, top), (PI + .25, TAU - .25, belly)):
        a = np.linspace(a0, a1, 8 if m == top else 5); G = np.stack([np.stack([np.full(len(a), t[i] * L), y[i] + rr[i] * np.cos(a), z[i] + rr[i] * np.sin(a) * .92], 1) for i in range(n)]); P.grid(G, m, ang=80, flip=True, g=np.repeat((t * .9)[:, None], len(a), 1))
    P.fan(np.stack([np.full(12, .010), rr[0] * .99 * np.cos(np.arange(12) / 12 * TAU), rr[0] * .915 * np.sin(np.arange(12) / 12 * TAU)], 1), 'paint.dark', flip=True); P.tube(np.stack([np.zeros(16), rr[0] * np.cos(np.arange(16) / 16 * TAU), rr[0] * .92 * np.sin(np.arange(16) / 16 * TAU)], 1), .014, 'paint.white', 4, closed=True)
    for s in (-1, 1):
        P.ball((.2 * L, s * r * .94, .12 * r), r * .13, 'paint.white', 8, 4, (1, .5, 1)); P.ball((.195 * L, s * r * 1.0, .13 * r), r * .075, 'paint.ink', 8, 4, (1, .5, 1))
        q = A([(.34 * L, s * r * .92, -.25 * r), (.52 * L, s * r * .88, -.25 * r), (.60 * L, s * r * 1.75, -.75 * r)]); q = q if s < 0 else q[::-1]; nn = norm(np.cross(q[1] - q[0], q[2] - q[0])); P.emit(fin, [q], [nn], g=.5); P.emit(fin, [q[::-1]], [-nn], g=.5)
        e = A([(L * .97, y[-1], z[-1] + .02), (L * 1.10, y[-1] + s * .16 * L, z[-1] + .10 * L), (L * 1.24, y[-1] + s * .22 * L, z[-1] + .05 * L), (L * 1.10, y[-1], z[-1] - .0)]); e = e if s < 0 else e[::-1]; P.quads(fin, [e], g=.95); P.quads(fin, [e[[2, 1, 0, 3]]], g=.95)
    a = np.arange(12) / 12 * TAU; P.fan(np.stack([np.full(12, L), y[-1] + rr[-1] * np.cos(a), z[-1] + rr[-1] * .92 * np.sin(a)], 1), fin, g=.9)       # 收住尾巴
    for s in (-1, 1): P.tube([(0, s * rr[0], 0), (-.32 * L * .5, 0, .10)], .006, 'paint.white', 3)
    return P


def boardstand(key, w, h, z=.85, frame='wood.dark', roof=True, tilt=0., mat='print'):
    """双柱告示牌，可带小屋檐。正面朝 -Y。"""
    P = Part(); x = w / 2 + .09
    for s in (-1, 1): P.box((s * x, 0, 0), (.09, .09, z + h + (.20 if roof else .10)), 'wood.dark', .012); P.box((s * x, 0, 0), (.17, .17, .07), 'stone.plain', .012)
    P.add(panel(w, h, mat + '.' + key, 'wood.honey', .04, .06, 'wood.dark').tf(rx(-tilt), (0, -.01, z + h / 2)))
    if roof:
        for s in (-1, 1):
            q = [(-x - .16, s * .20, z + h + .10), (x + .16, s * .20, z + h + .10), (x + .16, 0, z + h + .24), (-x - .16, 0, z + h + .24)]; q = q if s < 0 else q[::-1]; e = norm(np.cross(A(q[1], float) - q[0], A(q[3], float) - q[0])) * .03
            P.quads('paint.blue', [A(q) + e]); P.quads('wood.dark', [A(q)[::-1]])
            a, b = (A(q[0]), A(q[1])) if s < 0 else (A(q[3]), A(q[2])); lo = [a, b, b + e, a + e] if s < 0 else [b, a, a + e, b + e]; P.quads('paint.blue!', [lo])
            for u in (-1, 1):            # 屋檐板两端封口
                h0, l0 = A([u * (x + .16), 0, z + h + .24]), A([u * (x + .16), s * .20, z + h + .10]); c = [h0, l0, l0 + e, h0 + e]; P.quads('paint.blue!', [c if u * s > 0 else c[::-1]])
        for s in (-1, 1): g = [(s * (x + .16), -.20, z + h + .10), (s * (x + .16), .20, z + h + .10), (s * (x + .16), 0, z + h + .24)]; g = g if s > 0 else g[::-1]; P.emit('wood.honey', [g], [(s, 0, 0)]); P.emit('wood.dark', [g[::-1]], [(-s, 0, 0)])
        P.box((0, 0, z + h + .235), (2 * x + .36, .07, .045), 'paint.navy', .01)
    return P
