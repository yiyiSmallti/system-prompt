"""建筑零件：窗、门、阳台、栏杆、屋顶、管线、晾晒、院墙、院门和院子里的小东西。

约定：W 是墙面架（x 右、y 上、z 朝外，原点在墙面左下角），F 是地面架（x 右、y 往里、z 上）。
"""
import math
from kit import *

UP = (0., 0., 1.)


class Parts(Kit):
    def __init__(k, reg):
        super().__init__(reg)
        k.props, k.lamps, k.spots, k.stands, k.sounds, k.movers = [], [], [], [], [], []
        k.service = []                       # 电线进户点

    # ---------------------------------------------------------------- 记录
    def prop(k, id, P, front, scale=1.):
        """公共道具：P 世界点，front 是道具正面朝向的世界方向 (dx,dy)。"""
        k.props.append(dict(id=id, pos=(P[0], P[1], P[2]), yaw=math.degrees(math.atan2(front[0], front[1])) % 360, scale=scale))

    def lamp(k, P, color='#FFD9A0', rng=6, kind='street'):
        k.lamps.append(dict(pos=P, color=color, range=rng, kind=kind))

    # ---------------------------------------------------------------- 框、窗
    def ring(k, W, u, v, w, h, t, n0, n1, tex, out=True, inner=True, nw=0., foot=True):
        O = ((u, v), (u + w, v), (u + w, v + h), (u, v + h))
        I = ((u + t, v + t), (u + w - t, v + t), (u + w - t, v + h - t), (u + t, v + h - t))
        for i in range(4):
            j = (i + 1) % 4
            k.quad(W.p(*O[i], n1), W.p(*O[j], n1), W.p(*I[j], n1), W.p(*I[i], n1), tex)
            if out and (i or foot):
                k.quad(W.p(*O[i], nw), W.p(*O[j], nw), W.p(*O[j], n1), W.p(*O[i], n1), tex, ao=.92)
            if inner:
                k.quad(W.p(*I[j], n0), W.p(*I[i], n0), W.p(*I[i], n1), W.p(*I[j], n1), tex, ao=.8)

    def glass(k, W, u, v, w, h, n, tex, B, a=0., b=1., sink=None, c=0., d=1.):
        """一块窗玻璃，取贴图横向 a..b、纵向 c..d 的一段。"""
        r = k.R[tex]
        du, dv = r['u1'] - r['u0'], r['v1'] - r['v0']
        uv = tuple((r['u0'] + du * x, r['v0'] + dv * y) for x, y in ((a, c), (b, c), (b, d), (a, d)))
        (sink or k.hi).face(r['mat'], (W.p(u, v, n), W.p(u + w, v, n), W.p(u + w, v + h, n), W.p(u, v + h, n)), uv, False, B, None, 1.)

    def win(k, W, u, v, w, h, pane='lace', fr='white', kind='slide', sill=True, hood=0., grill=False, bo=0, shut=None, rec=0., flowers=None, mull=None, B=None, far=True, sudare=False, hoodtex=None):
        """开口 (u,v,w,h) 上的一扇窗。bo=±1 右/左侧雨户箱；shut 装饰百叶板；rec 往墙里退。"""
        B = h01(W.p(u, v, 0)) if B is None else B
        tall = h > 1.5
        if pane.startswith('p') and pane[2] == '_':
            tex = pane
        else:
            tex = ('ps_' if w < .8 else ('pd_' if tall else 'pw_')) + pane
            if tex not in k.R:
                tex = 'ps_lace' if w < .8 else ('pd_lace' if tall else 'pw_lace')
        if far:
            k.glass(W, u, v, w, h, .02, tex, B, sink=k.far)
        Q = W.at(0, 0, -rec) if rec else W
        k.ring(Q, u - .03, v - .03, w + .06, h + .06, .075, -.09, .03, fr, nw=0. if not rec else -.01, foot=not sill)
        iu, iv, iw, ih = u + .045, v + .045, w - .09, h - .09
        if kind == 'slide' and w > .7:
            for n, a, b, l in ((-.05, 0., .5, 0), (-.018, .5, 1., 1)):
                x0 = iu + (iw / 2 - .02) * l
                ww = iw / 2 + .02
                if v > 3.2:                                   # 高处的窗只留中间竖梃和两块玻璃的前后错位
                    k.glass(Q, x0, iv, ww, ih, n - .005, tex, B, a, b)
                    if l:
                        k.box(Q, x0 - .012, iv, -.05, x0 + .045, iv + ih, n + .012, fr, skip='zyY')
                    continue
                k.ring(Q, x0, iv, ww, ih, .038, n - .024, n, fr, out=False, inner=False)
                k.glass(Q, x0 + .036, iv + .036, ww - .072, ih - .072, n - .005, tex, B, a, b)
                if l:
                    k.quad(Q.p(x0, iv + ih, -.05), Q.p(x0, iv, -.05), Q.p(x0, iv, n), Q.p(x0, iv + ih, n), fr, ao=.85)
        else:
            k.glass(Q, iu, iv, iw, ih, -.05, tex, B)
            nx, ny = mull or ((2, 1) if kind == 'case' else (1, 1))
            for i in range(1, nx):
                x = iu + iw * i / nx
                k.box(Q, x - .02, iv, -.05, x + .02, iv + ih, -.012, fr, skip='zyY')
            for j in range(1, ny):
                y = iv + ih * j / ny
                k.box(Q, iu, y - .014, -.05, iu + iw, y + .014, -.018, fr, skip='zxX')
            if kind == 'louver':
                for j in range(1, 6):
                    y = iv + ih * j / 6
                    k.box(Q, iu, y - .008, -.05, iu + iw, y + .008, -.005, 'skyl', skip='zxX')
        if sill:
            k.box(W, u - .07, v - .075, -rec, u + w + .07, v - .03, .085, fr, skip='z')
        if hood:
            H = W.at(u - .14, v + h + .13, 0).pitch(16)
            k.box(H, 0, -.035, -.01, w + .28, .012, hood, hoodtex or fr, .01, skip='z')
        if grill:
            n = max(3, int(w / .15))
            for i in range(n + 1):
                x = u + w * i / n
                k.box(W, x - .009, v - .02, .06, x + .009, v + h + .02, .078, fr, skip='zyY')
            for y in (v + .02, v + h - .06):
                k.box(W, u - .04, y, .035, u + w + .04, y + .04, .058, fr, skip='z')
        if bo:
            bw = w * .54
            x0 = u + w + .05 if bo > 0 else u - .05 - bw
            k.box(W, x0, v - .05, 0, x0 + bw, v + h + .06, .115, fr, .012, skip='z', front=('Z', 'shut_gray'))
            for y in (v - .066, v + h + .03):
                a, b = (u - .03, x0) if bo > 0 else (x0 + bw, u + w + .03)
                k.box(W, a, y, .03, b, y + .03, .095, fr, skip='zxX')
        if shut:
            sw = min(.46, w * .42)
            for x0 in (u - .06 - sw, u + w + .06):
                k.box(W, x0, v - .04, 0, x0 + sw, v + h + .04, .04, shut, .008, skip='z')
        if flowers:
            k.fbox(W, u - .05, v - .34, w + .1, flowers)
        if sudare:                                            # 竹帘，下端荡出去一点
            a, b = W.p(u + .06, v + h * .28, .30), W.p(u + w - .06, v + h * .28, .30)
            c, d = W.p(u + w - .06, v + h + .02, .06), W.p(u + .06, v + h + .02, .06)
            k.quad(a, b, c, d, 'sudare', g=(.35, .35, 0, 0))
            k.quad(b, a, d, c, 'sudare', g=(.35, .35, 0, 0))

    def fbox(k, W, u, v, w, cols, tex='ww'):
        """窗下花箱。"""
        k.box(W, u, v, .02, u + w, v + .2, .24, tex, .012, skip='z', top='soil')
        n = max(2, round(w / .36))
        for i in range(n):
            x = u + w * (i + .5) / n
            c = cols[i % len(cols)]
            G = Fr(W.p(x, v + .17, .13), W.x, tuple(-c2 for c2 in W.z), W.y)
            for yaw in (25, 115):
                k.card(G.at(0, 0, 0, yaw), .42, .36, 'l_f' + c, g=(0, 0, .3, .3))

    # ---------------------------------------------------------------- 门、门灯
    def door(k, W, u, w=.92, h=2.15, tex='d_oak', fr='bronze', rec=.07, side=None, handle='bar', lamp=None, plate=None, far=True, mat=None):
        k.ring(W, u - .05, -.02, w + .1, h + .07, .055, -rec - .02, .049, fr)
        k.quad(W.p(u, .02, -rec), W.p(u + w, .02, -rec), W.p(u + w, h, -rec), W.p(u, h, -rec), tex, ao=.95)
        k.box(W, u - .06, -.05, -rec, u + w + .06, .015, .1, 'steel', .008, skip='z')
        hx = u + w * (.13 if handle != 'barR' else .87)
        if handle in ('bar', 'barR'):
            k.box(W, hx - .015, .8, -rec + .04, hx + .015, 1.5, -rec + .065, 'steel', .004)
            for y in (.88, 1.4):
                k.box(W, hx - .01, y, -rec, hx + .01, y + .025, -rec + .045, 'steel', skip='zZ')
        elif handle == 'lever':
            k.box(W, hx - .025, .92, -rec, hx + .025, 1.12, -rec + .014, 'steel', skip='z')
            k.box(W, hx - .012, 1.0, -rec + .012, hx + .11, 1.022, -rec + .05, 'steel')
        elif handle == 'pull':
            for x in (u + w * .47, u + w * .53):
                k.box(W, x - .012, .95, -rec, x + .012, 1.2, -rec + .02, 'dgray', skip='z')
        if side:
            k.win(W, u + w + .12, .1, .3, h - .1, 'ps_frost', fr, 'fix', sill=False, far=False)
        if lamp:
            k.wlamp(W, u + lamp, h - .12)
        if plate:
            k.quad(W.p(u + w + .1, 1.45, .012), W.p(u + w + .31, 1.45, .012), W.p(u + w + .31, 1.54, .012), W.p(u + w + .1, 1.54, .012), plate)
        if far:
            k.quad(W.p(u, 0, .02), W.p(u + w, 0, .02), W.p(u + w, h, .02), W.p(u, h, .02), tex, sink=k.far)

    def wlamp(k, W, u, v, rng=5):
        """门边壁灯。"""
        k.box(W, u - .05, v - .08, 0, u + .05, v + .08, .03, 'dgray', skip='z')
        G = Fr(W.p(u, v - .06, .1), W.x, tuple(-c for c in W.z), W.y)
        k.lathe(G, [(.035, -.1), (.065, -.07), (.065, .05), (.03, .08)], 8, 'M_lamp', caps='z')
        k.lathe(G, [(.075, .05), (.07, .075), (0., .1)], 8, 'dgray')
        k.lamp(W.p(u, v - .1, .3), rng=rng)

    def canopy(k, W, u0, u1, v, d, tex='white', t=.12, under='wl', posts=(), pt='white'):
        """平雨棚。"""
        k.box(W, u0, v, 0, u1, v + t, d, tex, .02, skip='zy')
        k.quad(W.p(u0, v, d), W.p(u0, v, 0), W.p(u1, v, 0), W.p(u1, v, d), under, ao=.72)
        for u, z in posts:
            k.box(W, u - .05, z, d - .16, u + .05, v, d - .06, pt, .012, skip='yY')
        k.box(W, u0, v, 0, u1, v + t, d, tex, 0, skip='z', sink=k.far)

    # ---------------------------------------------------------------- 栏杆
    def rail(k, P, h=1.1, tex='white', style='bars', step=.13, post=1.8, base=.09, far=True, r=.022, ends=True, col=None):
        """P：脚下的一串世界点。bars 竖条；pipe 三道横管；panel 半透明板；mesh 铁丝网。"""
        P = [p for i, p in enumerate(P) if not i or math.dist(p, P[i - 1]) > .05]
        if len(P) < 2:
            return
        up = lambda z: [add(p, UP, z) for p in P]
        if style in ('bars', 'panel'):                         # 上下横杆整根扫出，拐角斜接
            e = lambda p, q: add(p, unit(sub(p, q)), .026)
            T = up(h)
            T = [e(T[0], T[1])] + T[1:-1] + [e(T[-1], T[-2])]
            k.sweep(T, [(-.03, -.024), (-.03, .012), (-.02, .022), (.02, .022), (.03, .012), (.03, -.024)], tex)
            k.sweep(up(base if style == 'bars' else .1), [(-.018, -.015), (-.018, .015), (.018, .015), (.018, -.015)], tex, caps=False)
        elif style == 'pipe':
            k.tube(up(h), r, 6, tex, caps=ends)
            for z in (h * .62, h * .28):
                k.tube(up(z), r * .8, 5, tex, caps=False)
        elif style == 'mesh':
            k.tube(up(h), .022, 6, tex, caps=ends)
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            sl = (b[2] - a[2]) / L
            hx = ((b[0] - a[0]) / L, (b[1] - a[1]) / L, 0.)
            G = Fr(a, hx, cross(UP, hx), UP)

            def q(t, z):
                return (a[0] + hx[0] * t, a[1] + hx[1] * t, a[2] + sl * t + z)
            if style == 'bars':
                n = max(1, round(L / step / 1.28))
                every = max(1, round(post * n / L)) if post else n
                for j in range(n + 1):
                    if j == 0 and i > 0:
                        continue
                    big = j == 0 or j == n or (j % every == 0 and n - j > every * .5)
                    x, y, z = q(L * j / n, 0)
                    if big:
                        k.box(Fr((x, y, z), G.x, G.y, UP), -.024, -.024, 0., .024, .024, h - .02, tex, skip='zZ')
                    else:
                        k.bar3(x, y, z + base, z + h - .02, hx, tex)
            elif style == 'pipe':
                n = max(1, round(L / post))
                for j in range(n + 1):
                    if j == 0 and i > 0:
                        continue
                    t = L * j / n
                    k.tube([q(t, 0), q(t, h)], r * 1.1, 6, tex, caps=False)
                    c = q(t, .012)
                    k.rect(add(add(c, G.x, -.055), G.y, -.055), G.x, G.y, .11, .11, tex)
            elif style == 'panel':
                n = max(1, round(L / 1.1))
                for j in range(n + 1):
                    if j == 0 and i > 0:
                        continue
                    k.box(Fr(q(L * j / n, 0), G.x, G.y, UP), -.02, -.02, 0, .02, .02, h - .02, tex, skip='zZ')
                for j in range(n):
                    t0, t1 = L * j / n + .035, L * (j + 1) / n - .035
                    k.quad(add(q(t0, .16), G.y, -.006), add(q(t1, .16), G.y, -.006), add(q(t1, h - .07), G.y, -.006), add(q(t0, h - .07), G.y, -.006), 'skyl' if tex == 'white' else 'offwhite')
                    k.quad(add(q(t1, .16), G.y, .006), add(q(t0, .16), G.y, .006), add(q(t0, h - .07), G.y, .006), add(q(t1, h - .07), G.y, .006), 'skyl' if tex == 'white' else 'offwhite')
            elif style == 'mesh':
                n = max(1, round(L / 2.4))
                for j in range(n + 1):
                    if j == 0 and i > 0:
                        continue
                    k.tube([q(L * j / n, 0), q(L * j / n, h + .03)], .034, 5, tex, caps=False)
                    k.ngon([add(add(q(L * j / n, h + .03), G.x, .034 * math.cos(TAU * c / 5)), G.y, .034 * math.sin(TAU * c / 5)) for c in range(5)], tex)
                d = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                LL = math.sqrt(dot(d, d))
                k.rect(q(0, .04), unit(d), UP, LL, h - .06, 'l_mesh', seg=99)
            if far:
                k.quad(q(0, h * .93), q(L, h * .93), q(L, h), q(0, h), tex, sink=k.far)
                k.quad(q(L, h * .93), q(0, h * .93), q(0, h), q(L, h), tex, sink=k.far)
            if col:
                k.crail(q(0, 0), q(L, 0), col)

    def crail(k, a, b, h=1.15, t=.12, z0=-.05):
        """沿线的细长碰撞盒，可以有坡。"""
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = -uy * t / 2, ux * t / 2

        def c(p, s, z):
            return (p[0] + nx * s, p[1] + ny * s, p[2] + z)
        A = [c(a, -1, z0), c(b, -1, z0), c(b, 1, z0), c(a, 1, z0)]
        T = [c(a, -1, h), c(b, -1, h), c(b, 1, h), c(a, 1, h)]
        for i in range(4):
            j = (i + 1) % 4
            k.cquad(A[i], A[j], T[j], T[i])
        k.cquad(*T)

    def balcony(k, W, u0, u1, d, v, style='bars', tex='white', slab='offwhite', solid=0., bars=.13, h=1.08, ends=(1, 1), brackets=True, far=True):
        """挑出的阳台：楼板、（可选）实心矮栏板、栏杆。v 是阳台地面在墙面架里的高度。"""
        k.box(W, u0, v - .17, 0, u1, v, d, slab, .018, skip='z')
        if brackets:
            for u in (u0 + .25, u1 - .25):
                k.prism(Fr(W.p(u - .05, v - .17, 0), W.z, tuple(-c for c in W.y), W.x), [(0, 0), (d * .8, 0), (0, .34)], 0, .1, slab, 'zZ')
        P = []
        e = .05
        if ends[0]:
            P.append(W.p(u0 + e, v, 0.02))
        P += [W.p(u0 + e, v, d - e), W.p(u1 - e, v, d - e)]
        if ends[1]:
            P.append(W.p(u1 - e, v, 0.02))
        if solid:
            for i in range(len(P) - 1):
                k.beam(add(P[i], UP, solid / 2), add(P[i + 1], UP, solid / 2), .09, solid, slab, .012, skip='z')
        k.rail([add(p, UP, solid) for p in P], h - solid, tex, style, bars, far=False)
        if far:
            k.box(W, u0, v - .17, 0, u1, v + h, d, slab if solid else tex, skip='z', sink=k.far)

    # ---------------------------------------------------------------- 墙
    def wallgrid(k, W, L, H, tex, holes=(), uo=0., vo=0., c0=0., c1=0., sink=None, lines=True):
        """带洞的墙面，按洞口和平铺格切成网；holes=[(u,v,w,h,往里的侧壁深),...]。"""
        us, vs = {round(c0, 4), round(L - c1, 4)}, {0., round(H, 4)}
        for u, v, w, h, *_ in holes:
            us |= {round(u, 4), round(u + w, 4)}
            vs |= {round(max(0, v), 4), round(min(H, v + h), 4)}
        cw = k.R[tex]['w'] if k.R[tex]['kind'] == 'cell' else 4.
        ch = k.R[tex]['h']
        for x in cuts(L, uo, cw)[1:-1]:
            if all(abs(x - y) > .02 for y in us):
                us.add(round(x, 4))
            else:
                us.add(round(x, 4))
        for y in cuts(H, vo, ch)[1:-1]:
            vs.add(round(y, 4))
        if lines:
            for y in (.45, H - .38):
                if .3 < y < H - .2 and all(abs(y - z) > .28 for z in vs):
                    vs.add(round(y, 4))
        us, vs = sorted(us), sorted(vs)
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1):
                x, y = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
                if any(u < x < u + w and v < y < v + h for u, v, w, h, *_ in holes):
                    continue
                k.rect(W.p(us[i], vs[j], 0), W.x, W.y, us[i + 1] - us[i], vs[j + 1] - vs[j], tex, uo + us[i], vo + vs[j], sink=sink, seg=99)
        for u, v, w, h, *r in holes:
            r = r[0] if r else 0.
            if r:                                             # 洞口侧壁
                A = ((u, v), (u + w, v), (u + w, v + h), (u, v + h))
                for i in range(4):
                    if i == 0 and v < .01:                    # 门洞落地，不要门槛面
                        continue
                    j = (i + 1) % 4
                    p, q = A[j], A[i]
                    d = W.d(q[0] - p[0], q[1] - p[1], 0)
                    k.rect(W.p(*p, -r), unit(d), W.z, math.dist(p, q), r, tex, uo, vo, a=.85, sink=sink)

    # ---------------------------------------------------------------- 屋面
    def slope(k, S, w, L, tex, sl=0., sr=0., stop=None, th=.09, lift=.032, course=.3, rs='rs_navy', eave=True, far=True, ribs=.5):
        """一面坡。S 架：x 沿檐口、y 往屋脊、z 朝外；sl/sr 每上 1 米两端收多少；stop 收到这个高度为止。"""
        R = k.R[tex]
        stop = L if stop is None else stop

        def ends(v):
            t = min(v, stop)
            return sl * t, w - sr * t
        s = k.hi
        u0, v0, dv = 0., R['v0'], R['v1'] - R['v0']
        metal = tex in ('r_mgreen', 'r_msilver', 'r_flat')
        if far:
            a, b = ends(0), ends(L)
            pts = [S.p(a[0], 0, th), S.p(a[1], 0, th), S.p(b[1], L, th), S.p(b[0], L, th)]
            uv = [(a[0] / 8, v0), (a[1] / 8, v0), (b[1] / 8, v0 + dv * .32), (b[0] / 8, v0 + dv * .32)]
            if b[1] - b[0] < .02:
                pts, uv = pts[:3], uv[:3]
            if stop < L:
                c = ends(stop)
                k.far.face(R['mat'], (pts[0], pts[1], S.p(c[1], stop, th), S.p(c[0], stop, th)), ((a[0] / 8, v0), (a[1] / 8, v0), (c[1] / 8, v0 + dv * .3), (c[0] / 8, v0 + dv * .3)))
                k.far.face(R['mat'], (S.p(c[0], stop, th), S.p(c[1], stop, th), pts[2], pts[3]), ((c[0] / 8, v0), (c[1] / 8, v0), (b[1] / 8, v0 + dv * .3), (b[0] / 8, v0 + dv * .3)))
            else:
                k.far.face(R['mat'], tuple(pts), tuple(uv))
        if metal:
            n = max(1, round(L / 1.6))
            for i in range(n):
                y0, y1 = L * i / n, L * (i + 1) / n
                a, b = ends(y0), ends(y1)
                P = [S.p(a[0], y0, th), S.p(a[1], y0, th), S.p(b[1], y1, th), S.p(b[0], y1, th)]
                U = [(a[0] / 8, v0 + dv * i / n), (a[1] / 8, v0 + dv * i / n), (b[1] / 8, v0 + dv * (i + 1) / n), (b[0] / 8, v0 + dv * (i + 1) / n)]
                if b[1] - b[0] < .02:
                    P, U = P[:3], U[:3]
                s.face(R['mat'], tuple(P), tuple(U))
            if ribs:
                x = ribs
                while x < w - .1:
                    y1 = L
                    if sl and x < sl * L:
                        y1 = min(y1, x / sl)
                    if sr and w - x < sr * L:
                        y1 = min(y1, (w - x) / sr)
                    if y1 > .3:
                        k.box(S, x - .012, 0, th, x + .012, y1 - .03, th + .035, rs, skip='zY')
                    x += ribs
            return
        n = max(1, round(L / course))
        c = L / n
        for i in range(n):
            y0, y1 = c * i, c * (i + 1)
            a, b = ends(y0), ends(y1)
            off = math.floor(h01(S.o, i) * 32) * .25
            r = i % 3
            va, vb = v0 + dv * r / 3, v0 + dv * (r + 1) / 3
            P = [S.p(a[0], y0, th + lift), S.p(a[1], y0, th + lift), S.p(b[1], y1, th), S.p(b[0], y1, th)]
            U = [((a[0] + off) / 8, va), ((a[1] + off) / 8, va), ((b[1] + off) / 8, vb), ((b[0] + off) / 8, vb)]
            if b[1] - b[0] < .02:
                P, U = P[:3], U[:3]
            s.face(R['mat'], tuple(P), tuple(U))
            lo = th if i else 0.
            s.face(R['mat'], (S.p(a[0], y0, lo), S.p(a[1], y0, lo), S.p(a[1], y0, th + lift), S.p(a[0], y0, th + lift)),
                   (((a[0] + off) / 8, va), ((a[1] + off) / 8, va), ((a[1] + off) / 8, va + dv * .05), ((a[0] + off) / 8, va + dv * .05)), False, 0., None, .86)

    def under(k, S, x0, y0, x1, y1, tex, ao=.7):
        """坡底面（朝下）。"""
        k.quad(S.p(x0, y1, 0), S.p(x1, y1, 0), S.p(x1, y0, 0), S.p(x0, y0, 0), tex, ao=ao)

    def ridge(k, a, b, rs, w=.26, h=.15, cap=True, orn=True):
        """屋脊：扁方座加圆脊瓦，两头收头瓦。"""
        x = unit(sub(b, a))
        y = unit(cross(UP, x))
        z = cross(x, y)
        L = dist(a, b)
        G = Fr(a, x, y, z)
        k.box(G, 0, -w / 2, -.06, L, w / 2, h * .6, rs, skip='z')
        if cap:
            r = w * .36
            P = [(r * math.cos(t), r * math.sin(t)) for t in (math.pi * i / 4 for i in range(5))]
            for i in range(4):
                (y0, z0), (y1, z1) = P[i], P[i + 1]
                k.quad(G.p(L, y0, h * .6 + z0), G.p(0, y0, h * .6 + z0), G.p(0, y1, h * .6 + z1), G.p(L, y1, h * .6 + z1), rs)
        if orn:
            for t, s in ((-.03, 1), (L - .03, 1)):
                Q = Fr(G.p(t, 0, -.08), G.y, G.z, G.x)
                k.prism(Q, [(-w * .62, 0), (w * .62, 0), (w * .56, h * 1.25), (0, h * 2.35), (-w * .56, h * 1.25)], 0, .06, rs, 'zZ')

    def gutter(k, a, b, downs=(), tex='white', far=False):
        """檐沟 a→b 加落水管。downs=[(0..1 位置, 墙面点(x,y), 落地 z)]"""
        k.beam(a, b, .115, .095, tex)
        for t, (wx, wy), zb in downs:
            p = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
            d = (wx - p[0], wy - p[1])
            L = math.hypot(*d) or 1.
            z1 = p[2] - .16
            z2 = z1 - max(.12, L * .7)
            k.tube([(p[0], p[1], p[2] - .03), (p[0], p[1], z1), (wx, wy, z2), (wx, wy, zb + .12), (wx - d[0] / L * .1, wy - d[1] / L * .1, zb + .03)], .036, 5, tex, caps=False)
            for z in ((z2 + zb) / 2,):
                k.box(Fr((wx, wy, z), (d[0] / L, d[1] / L, 0), (-d[1] / L, d[0] / L, 0), UP), -.045, -.05, -.015, .075, .05, .015, tex, skip='X')

    def gable(k, F, x0, y0, x1, y1, ze, p, tex='r_navy', eo=.6, vo=.42, ro=.5, ze2=None, trim='white', wall=None, sof='wl', gut='white', axis='x', wo=0., uo=0., downs=(0, 1), zg=0., vent=True, orn=True, th=.09, sides=(1, 1)):
        """人字顶，屋脊沿 x。ze 檐口处墙高；p 坡度；ro 屋脊前后位置；ze2 后檐高（前后不对称时）；wall 山墙贴图。返回屋脊高。"""
        if axis == 'y':
            return k.gable(F.at(x1, y0, 0, 90), 0, 0, y1 - y0, x1 - x0, ze, p, tex, eo, vo, ro, ze2, trim, wall, sof, gut, 'x', wo, uo, downs, zg, vent, orn, th, sides)
        rs = 'rs_' + tex[2:]
        ze2 = ze if ze2 is None else ze2
        yr = y0 + (y1 - y0) * ro
        zr = ze + (yr - y0) * p
        p2 = (zr - ze2) / (y1 - yr)
        W = x1 - x0 + 2 * vo
        for front in (1, 0):
            q, run, zz = (p, yr - y0, ze) if front else (p2, y1 - yr, ze2)
            c = 1 / math.sqrt(1 + q * q)
            sn = q * c
            if front:
                S = Fr(F.p(x0 - vo, y0 - eo, zz - eo * q), F.x, F.d(0, c, sn), F.d(0, -sn, c))
            else:
                S = Fr(F.p(x1 + vo, y1 + eo, zz - eo * q), F.d(-1, 0, 0), F.d(0, -c, sn), F.d(0, sn, c))
            L = (run + eo) / c
            k.slope(S, W, L, tex, rs=rs, th=th)
            e = eo / c
            k.under(S, 0, -.0, W, e + .03, sof)
            for a, b, on in ((0, vo, sides[0] if front else sides[1]), (W - vo, W, sides[1] if front else sides[0])):
                k.under(S, a, e + .03, b, L, sof, .78)
            k.box(S, 0, -.025, -.075, W, .0, th * .7, trim, skip='xXY')
            for a, s in ((0, -1), (W, 1)):
                on = (sides[0] if front else sides[1]) if s < 0 else (sides[1] if front else sides[0])
                if not on:
                    continue
                k.box(S, min(a, a + s * .028), -.03, -.15, max(a, a + s * .028), L + .02, th * .8, trim, skip='Y')
                k.box(S, min(a + s * .045, a - s * .13), -.01, th * .8, max(a + s * .045, a - s * .13), L, th + .06, rs, .01, skip='zY')
            if gut:
                z = zz - eo * q + .0
                yy = y0 - eo - .075 if front else y1 + eo + .075
                wy = y0 - .07 if front else y1 + .07
                D = []
                for i in downs:
                    if (i < 2) == bool(front):
                        t = (i % 2)
                        xx = (x0 + .12) if t == 0 else (x1 - .12)
                        D.append(((xx - x0 + vo) / W, F.p(xx, wy, 0)[:2], F.p(0, 0, zg)[2]))
                k.gutter(F.p(x0 - vo, yy, z + .02), F.p(x1 + vo, yy, z + .02), D, gut)
        zt = zr + th * math.sqrt(1 + p * p) + .02
        k.ridge(F.p(x0 - vo - .02, yr, zt), F.p(x1 + vo + .02, yr, zt), rs, orn=orn)
        if wall:
            H = max(ze, ze2)
            for left in (1, 0):
                if left:
                    G, L = F.wall(x0, y1, x0, y0, 0)
                    pts = [(0, ze2), (y1 - y0, ze), (y1 - yr, zr)]
                    if ze2 != ze:
                        pts = [(0, min(ze, ze2)), (y1 - y0, min(ze, ze2)), (y1 - y0, ze), (y1 - yr, zr), (0, ze2)]
                else:
                    G, L = F.wall(x1, y0, x1, y1, 0)
                    pts = [(0, ze), (y1 - y0, ze2), (yr - y0, zr)]
                    if ze2 != ze:
                        pts = [(0, min(ze, ze2)), (y1 - y0, min(ze, ze2)), (y1 - y0, ze2), (yr - y0, zr), (0, ze)]
                pts = dedupe(pts)
                if signed(pts) < 0:
                    pts = pts[::-1]
                k.poly(G, pts, wall, uo, -wo)
                k.poly(G, pts, wall, uo, -wo, sink=k.far) if k.R[wall]['kind'] != 'cell' else k.flat(Fr(G.o, G.x, G.y, G.z), pts, wall, sink=k.far)
                if vent:
                    cx = (y1 - yr) if left else (yr - y0)
                    k.box(G, cx - .2, zr - (zr - H) * .62, 0, cx + .2, zr - (zr - H) * .62 + .3, .04, trim, .01, skip='z', front=('Z', 'louver'))
        return zr

    def hip(k, F, x0, y0, x1, y1, ze, p, tex='r_navy', eo=.6, trim='white', sof='offwhite', gut='white', zg=0., downs=(0, 1), irimoya=0., wall=None, th=.09):
        """四坡顶；irimoya>0 时侧坡只上到这个水平距离，再往上是山花（歇山）。"""
        if (y1 - y0) > (x1 - x0) + 1e-6:
            return k.hip(F.at(x1, y0, 0, 90), 0, 0, y1 - y0, x1 - x0, ze, p, tex, eo, trim, sof, gut, zg, downs, irimoya, wall, th)
        rs = 'rs_' + tex[2:]
        c = 1 / math.sqrt(1 + p * p)
        sn = p * c
        D, W = y1 - y0, x1 - x0
        z0 = ze - eo * p
        L = (D / 2 + eo) / c
        X0, Y0, X1, Y1 = x0 - eo, y0 - eo, x1 + eo, y1 + eo
        stop = None if not irimoya else (irimoya + eo) / c
        k.slope(Fr(F.p(X0, Y0, z0), F.x, F.d(0, c, sn), F.d(0, -sn, c)), W + 2 * eo, L, tex, c, c, stop, th, rs=rs)
        k.slope(Fr(F.p(X1, Y1, z0), F.d(-1, 0, 0), F.d(0, -c, sn), F.d(0, sn, c)), W + 2 * eo, L, tex, c, c, stop, th, rs=rs)
        Ls = stop or L
        k.slope(Fr(F.p(X0, Y1, z0), F.d(0, -1, 0), F.d(c, 0, sn), F.d(-sn, 0, c)), D + 2 * eo, Ls, tex, c, c, None, th, rs=rs)
        k.slope(Fr(F.p(X1, Y0, z0), F.y, F.d(-c, 0, sn), F.d(sn, 0, c)), D + 2 * eo, Ls, tex, c, c, None, th, rs=rs)
        zz = z0 - .005
        for a, b, cc, d in (((X0, Y0), (X1, Y0), (x1, y0), (x0, y0)), ((X1, Y0), (X1, Y1), (x1, y1), (x1, y0)), ((X1, Y1), (X0, Y1), (x0, y1), (x1, y1)), ((X0, Y1), (X0, Y0), (x0, y0), (x0, y1))):
            k.quad(F.p(*b, zz), F.p(*a, zz), F.p(*d, zz), F.p(*cc, zz), sof, ao=.7)
        for a, b in (((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, Y1)), ((X1, Y1), (X0, Y1)), ((X0, Y1), (X0, Y0))):
            G, l = F.wall(*a, *b, 0)
            k.box(G, -.02, z0 - .05, -.02, l + .02, z0 + th * .9, .02, trim, skip='zY')
        run = irimoya + eo if irimoya else D / 2 + eo
        up = th / c + .015
        for sx, sy in ((0, 0), (1, 0), (1, 1), (0, 1)):
            cx, cy = (X1 if sx else X0), (Y1 if sy else Y0)
            ex, ey = cx + (-run if sx else run), cy + (-run if sy else run)
            k.ridge(F.p(cx + (-.05 if sx else .05), cy + (-.05 if sy else .05), z0 + up + .05 * p), F.p(ex, ey, z0 + run * p + up), rs, .2, .1, cap=True, orn=False)
        ym = (y0 + y1) / 2
        zr = ze + D / 2 * p
        rx0, rx1 = (x0 + D / 2, x1 - D / 2) if not irimoya else (x0 + irimoya, x1 - irimoya)
        if rx1 - rx0 > .15:
            k.ridge(F.p(rx0 - .08, ym, zr + up + .01), F.p(rx1 + .08, ym, zr + up + .01), rs)
        if irimoya:
            h0 = ze + irimoya * p
            yy = irimoya
            for left in (1, 0):
                x = x0 + irimoya + .22 if left else x1 - irimoya - .22
                G, l = F.wall(x, y1 - yy, x, y0 + yy, 0) if left else F.wall(x, y0 + yy, x, y1 - yy, 0)
                pts = [(0, h0 - .1), (l, h0 - .1), (l, h0), (l / 2, zr), (0, h0)]
                k.poly(G, pts, wall or 'w_shikkui')
                xe = x0 + irimoya if left else x1 - irimoya
                for s in (0, 1):                              # 博风板
                    a = F.p(xe, y0 + yy if s == 0 else y1 - yy, h0 - .02)
                    k.beam(a, F.p(xe, ym, zr - .02), .04, .2, trim)
                k.box(G, l / 2 - .22, h0 + .08, 0, l / 2 + .22, h0 + .36, .04, trim, front=('Z', 'louver_d'), skip='z')
        if gut:
            z = z0 + .02
            g = .085
            D2 = [[], [], [], []]
            C = [((X0 - 0, Y0 - g), (X1, Y0 - g)), ((X1 + g, Y0), (X1 + g, Y1)), ((X1, Y1 + g), (X0, Y1 + g)), ((X0 - g, Y1), (X0 - g, Y0))]
            for i in downs:
                a, b = C[i]
                if i == 0:
                    D2[0].append(((x0 + .12 - X0) / (X1 - X0), F.p(x0 + .12, y0 - .07, 0)[:2], F.p(0, 0, zg)[2]))
                elif i == 1:
                    D2[0].append(((x1 - .12 - X0) / (X1 - X0), F.p(x1 - .12, y0 - .07, 0)[:2], F.p(0, 0, zg)[2]))
                else:
                    xx = x1 - .12 if i == 2 else x0 + .12
                    D2[2].append(((X1 - xx) / (X1 - X0), F.p(xx, y1 + .07, 0)[:2], F.p(0, 0, zg)[2]))
            for i, (a, b) in enumerate(C):
                k.gutter(F.p(*a, z), F.p(*b, z), D2[i], gut)
        return zr

    def skirt(k, F, x0, y0, x1, y1, r, ze, p, tex='r_navy', eo=.55, sides='frbl', vo=.32, trim='white', sof='offwhite', gut='white', wall='w_white', th=.09, zg=0., downs=()):
        """一层比二层大一圈时的披檐。外框是一层墙，r 是到二层墙的水平距离，sides 里没有的边表示上下墙齐平。"""
        rs = 'rs_' + tex[2:]
        c = 1 / math.sqrt(1 + p * p)
        sn = p * c
        O = 'frbl'
        C = dict(f=((x0, y0), (x1, y0)), r=((x1, y0), (x1, y1)), b=((x1, y1), (x0, y1)), l=((x0, y1), (x0, y0)))
        z0, L = ze - eo * p, (r + eo) / c
        zt = ze + r * p
        for i, sd in enumerate(O):
            if sd not in sides:
                continue
            A, B = C[sd]
            l = math.dist(A, B)
            u = ((B[0] - A[0]) / l, (B[1] - A[1]) / l)
            n = (-u[1], u[0])
            pa, pb = O[i - 1] in sides, O[(i + 1) % 4] in sides
            ea, eb = (eo if pa else vo), (eo if pb else vo)

            def q(t, d):
                return (A[0] + u[0] * t + n[0] * d, A[1] + u[1] * t + n[1] * d)
            S = Fr(F.p(*q(-ea, -eo), z0), F.d(*u, 0), F.d(n[0] * c, n[1] * c, sn), F.d(-n[0] * sn, -n[1] * sn, c))
            w = l + ea + eb
            k.slope(S, w, L, tex, c if pa else 0., c if pb else 0., None, th, rs=rs)
            zz = z0 - .005
            P = [q(-ea, -eo), q(l + eb, -eo), q(l + (0 if pb else eb), 0), q(0 if pa else -ea, 0)]
            k.quad(F.p(*P[1], zz), F.p(*P[0], zz), F.p(*P[3], zz), F.p(*P[2], zz), sof, ao=.7)
            G, _ = F.wall(*P[0], *P[1], 0)
            k.box(G, -.02 if pa else -.0, z0 - .05, -.02, w + (.02 if pb else 0.), z0 + th * .9, .02, trim, skip='zY')
            for on, t, e in ((pa, 0., -1), (pb, l, 1)):
                if on:
                    continue
                if e < 0:
                    W, _ = F.wall(*q(0, r), *q(0, 0), 0)
                    k.poly(W, [(0, ze - .02), (r, ze - .02), (r, ze), (0, zt)], wall)
                    k.box(S, -.028, -.03, -.15, 0, L, th * .8, trim, skip='Y')
                    k.box(S, -.045, -.01, th * .8, .13, L, th + .06, rs, .01, skip='zY')
                else:
                    W, _ = F.wall(*q(l, 0), *q(l, r), 0)
                    k.poly(W, [(0, ze - .02), (r, ze - .02), (r, zt), (0, ze)], wall)
                    k.box(S, w, -.03, -.15, w + .028, L, th * .8, trim, skip='Y')
                    k.box(S, w - .13, -.01, th * .8, w + .045, L, th + .06, rs, .01, skip='zY')
                k.under(S, 0 if e < 0 else w - vo, eo / c, vo if e < 0 else w, L, sof, .78)
            G, m = F.wall(*q(r if pa else -ea, r), *q(l - r if pb else l + eb, r), 0)
            k.box(G, 0, zt + .05, 0, m, zt + .22, .035, rs, skip='z')
            if gut:
                g = .085
                a, b = q(-ea, -eo - g), q(l + eb, -eo - g)
                D = []
                for d, t in downs:
                    if d == sd:
                        D.append(((t + ea) / w, F.p(*q(t, -.07), 0)[:2], F.p(0, 0, zg)[2]))
                k.gutter(F.p(*a, z0 + .02), F.p(*b, z0 + .02), D, gut)
            if pb:                                            # 戗脊
                up = th / c + .015
                k.ridge(F.p(*q(l + eo - .05, -eo + .05), z0 + up + .05 * p), F.p(*q(l - r, r), zt + up), rs, .2, .1, orn=False)
        return zt

    def shed(k, F, x0, y0, x1, y1, ze, p, tex='r_msilver', eo=.5, vo=.35, eb=.35, trim='white', wall='w_white', sof='wl', gut='white', wo=0., uo=0., low='y', zg=0., th=.09):
        """单坡顶，低侧在前（low='y'）；'Y' 'x' 'X' 换方向。高侧墙和两侧三角墙一起补上。返回最高点。"""
        if low != 'y':
            if low == 'X':
                return k.shed(F.at(x1, y0, 0, 90), 0, 0, y1 - y0, x1 - x0, ze, p, tex, eo, vo, eb, trim, wall, sof, gut, wo, uo, 'y', zg, th)
            if low == 'Y':
                return k.shed(F.at(x1, y1, 0, 180), 0, 0, x1 - x0, y1 - y0, ze, p, tex, eo, vo, eb, trim, wall, sof, gut, wo, uo, 'y', zg, th)
            return k.shed(F.at(x0, y1, 0, 270), 0, 0, y1 - y0, x1 - x0, ze, p, tex, eo, vo, eb, trim, wall, sof, gut, wo, uo, 'y', zg, th)
        rs = 'rs_' + tex[2:]
        c = 1 / math.sqrt(1 + p * p)
        sn = p * c
        D = y1 - y0
        S = Fr(F.p(x0 - vo, y0 - eo, ze - eo * p), F.x, F.d(0, c, sn), F.d(0, -sn, c))
        W, L = x1 - x0 + 2 * vo, (D + eo + eb) / c
        k.slope(S, W, L, tex, rs=rs, th=th)
        e0, e1 = eo / c, L - eb / c
        k.under(S, 0, 0, W, e0 + .03, sof)
        k.under(S, 0, e1 - .03, W, L, sof)
        k.under(S, 0, e0, vo, e1, sof, .78)
        k.under(S, W - vo, e0, W, e1, sof, .78)
        k.box(S, 0, -.025, -.075, W, 0, th * .7, trim, skip='xXY')
        k.box(S, 0, L, -.1, W, L + .03, th + .03, trim, skip='xXy')
        for a, s in ((0, -1), (W, 1)):
            k.box(S, min(a, a + s * .03), -.03, -.12, max(a, a + s * .03), L + .03, th + .035, trim)
        zt = ze + D * p
        G, l = F.wall(x1, y1, x0, y1, ze)
        k.wallgrid(G, l, D * p, wall, (), uo, wo, lines=False)
        k.rect(G.o, G.x, G.y, l, D * p, wall if k.R[wall]['kind'] == 'sw' else 'white', sink=k.far)
        G, l = F.wall(x0, y1, x0, y0, ze)
        k.poly(G, [(0, 0), (l, 0), (0, D * p)], wall, uo, wo)
        k.flat(G, [(0, 0), (l, 0), (0, D * p)], wall, sink=k.far)
        G, l = F.wall(x1, y0, x1, y1, ze)
        k.poly(G, [(0, 0), (l, 0), (l, D * p)], wall, uo, wo)
        k.flat(G, [(0, 0), (l, 0), (l, D * p)], wall, sink=k.far)
        if gut:
            z = ze - eo * p + .02
            k.gutter(F.p(x0 - vo, y0 - eo - .075, z), F.p(x1 + vo, y0 - eo - .075, z), [((.12 + vo) / W, F.p(x0 + .12, y0 - .07, 0)[:2], F.p(0, 0, zg)[2])], gut)
        return zt + (eb + .1) * p

    def flatroof(k, F, poly, z, ph=.45, wall='w_white', cap='white', tex='r_flat', vo=0., drain=True):
        """平屋顶：女儿墙内侧、压顶、屋面。poly 逆时针，z 是压顶下沿，墙外皮由楼层画到 z。"""
        n = len(poly)
        P = inset(poly, .16)
        zf = z - ph
        k.hi_flat(F, P, tex, zf)
        k.flat(F, poly, tex, z, sink=k.far)
        for i in range(n):
            a, b = P[(i + 1) % n], P[i]
            G, L = F.wall(*a, *b, zf)
            k.rect(G.o, G.x, G.y, L, ph, wall, a=.9)
        O, I = inset(poly, -.045), inset(poly, .2)
        for i in range(n):                                    # 压顶转角自然斜接
            j = (i + 1) % n
            a, b, c, d = O[i], O[j], I[j], I[i]
            k.quad(F.p(*a, z + .06), F.p(*b, z + .06), F.p(*c, z + .06), F.p(*d, z + .06), cap)
            k.quad(F.p(*a, z - .03), F.p(*b, z - .03), F.p(*b, z + .06), F.p(*a, z + .06), cap)
            k.quad(F.p(*c, z - .03), F.p(*d, z - .03), F.p(*d, z + .06), F.p(*c, z + .06), cap)
            k.quad(F.p(*b, z - .03), F.p(*a, z - .03), F.p(*poly[i], z - .03), F.p(*poly[j], z - .03), cap, ao=.75)
        if drain:
            x, y = P[0][0] + .3, P[0][1] + .3
            k.cyl(F.at(x, y, 0), .09, zf, zf + .05, 8, 'dgray')

    def hi_flat(k, F, poly, tex, z):
        """屋面按米铺 UV。"""
        R = k.R[tex]
        W = [F.p(p[0], p[1], z) for p in poly]
        tris = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in poly]]) if not (len(poly) == 4 and convex(poly)) else [(0, 1, 2, 3)]
        x0, y0 = min(p[0] for p in poly), min(p[1] for p in poly)
        H = max(p[1] for p in poly) - y0
        for t in tris:
            if len(t) == 3:
                a, b, c = (poly[i] for i in t)
                if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
                    t = (t[0], t[2], t[1])
            k.hi.face(R['mat'], tuple(W[i] for i in t), tuple(((poly[i][0] - x0) / R['w'], R['v0'] + (R['v1'] - R['v0']) * (poly[i][1] - y0) / max(H, .1)) for i in t))

    def ceil(k, F, x0, y0, x1, y1, z, tex='wl', beam=None, bh=.18):
        """朝下的平顶，可带一圈梁。"""
        k.quad(F.p(x0, y1, z), F.p(x1, y1, z), F.p(x1, y0, z), F.p(x0, y0, z), tex, ao=.74)
        if beam:
            for a, b in (((x0, y0 + .064), (x1, y0 + .064)), ((x0 + .064, y0 + .12), (x0 + .064, y1)), ((x1 - .064, y0 + .12), (x1 - .064, y1))):
                k.beam(F.p(*a, z - bh / 2 + .005), F.p(*b, z - bh / 2 + .005), .12, bh, beam)

    def lean(k, W, u0, u1, v, d, p, tex='r_navy', trim='white', posts=(), sof='wl', gut=None, side=.0, pt='wm', cheeks=True, th=.07, zg=0., far=True):
        """贴墙单坡（披檐、门廊）。v 是和墙相交处的底面高度，d 挑出。posts=[(u, 底高)]"""
        rs = 'rs_' + tex[2:]
        c = 1 / math.sqrt(1 + p * p)
        sn = p * c
        S = Fr(W.p(u0 - side, v - d * p, d), W.x, W.d(0, sn, -c), W.d(0, c, sn))
        w, L = u1 - u0 + 2 * side, d / c
        k.slope(S, w, L, tex, rs=rs, th=th, far=far)
        k.under(S, 0, 0, w, L, sof, .66)
        k.box(S, 0, -.025, -.06, w, 0, th * .7, trim, skip='xXY')
        for a, s in ((0, -1), (w, 1)):
            k.box(S, min(a, a + s * .026), -.03, -.1, max(a, a + s * .026), L, th + .05, trim, skip='Y')
        k.box(W, u0 - side, v + .04, 0, u1 + side, v + .16, .043, rs, skip='z')
        if gut:
            k.beam(W.p(u0 - side, v - d * p + .01, d + .06), W.p(u1 + side, v - d * p + .01, d + .06), .1, .08, gut, .01)
        for u, z in posts:
            k.box(W, u - .06, z, d - .3, u + .06, v - (d - .24) * p - .02, d - .18, pt, .014, skip='yY')
            k.box(W, u - .1, z - .02, d - .34, u + .1, z + .1, d - .14, 'conc', .015, skip='y')

    # ---------------------------------------------------------------- 墙上的设备
    def meter(k, W, u, v, top=None):
        k.box(W, u, v, 0, u + .2, v + .27, .1, 'lgray', .01, skip='z', front=('Z', 'meter_e'))
        if top:
            k.box(W, u + .085, v + .27, 0, u + .115, top, .03, 'lgray', skip='zyY')
        k.box(W, u + .085, v - .4, 0, u + .115, v, .03, 'lgray', skip='zyY')

    def gas(k, W, u, v=.35):
        k.box(W, u, v, .02, u + .3, v + .3, .2, 'lgray', .012, skip='z', front=('Z', 'meter_g'))
        k.tube([W.p(u + .06, 0, .1), W.p(u + .06, v, .1)], .018, 6, 'yellow', caps=False)
        k.tube([W.p(u + .24, v + .3, .1), W.p(u + .24, v + .42, .1), W.p(u + .24, v + .42, -.02)], .018, 6, 'yellow', caps=False)

    def heater(k, W, u, v=1.0):
        k.box(W, u, v, .02, u + .4, v + .64, .22, 'offwhite', .012, skip='z', front=('Z', 'heater'))
        for i, c in enumerate(('copper', 'alu', 'yellow')):
            k.tube([W.p(u + .1 + i * .09, v, .1), W.p(u + .1 + i * .09, v - .5 - i * .06, .1), W.p(u + .1 + i * .09, v - .5 - i * .06, -.02)], .015, 4, c, caps=False)

    def ac(k, W, u, v=0., top=2.2, side=1, tex='offwhite', wallhung=False):
        """空调外机（公共道具）加管槽。u 是外机中心。"""
        P = W.p(u, v + (.0 if not wallhung else 0.), .27)
        k.prop('ac_unit', P, W.z)
        x = u + side * .48
        k.box(W, x - .035, v + .25, 0, x + .035, top, .055, tex, .008, skip='z')
        k.box(W, x - .05, top, 0, x + .05, top + .1, .075, tex, .012, skip='z')
        k.box(W, min(x, u + side * .4), v + .22, 0, max(x + .035 * side, u + side * .4), v + .29, .055, tex, skip='z')
        if wallhung:
            for s in (-.3, .3):
                k.box(W, u + s - .02, v - .04, 0, u + s + .02, v, .48, 'steel', skip='z')
                k.beam(W.p(u + s, v - .32, 0), W.p(u + s, v - .03, .42), .03, .03, 'steel')

    def vent(k, W, u, v, tex='alu'):
        G = Fr(W.p(u, v, 0), W.x, W.y, W.z)
        k.lathe(G, [(.075, 0), (.075, .05), (.03, .085), (0, .09)], 8, tex)

    def fan(k, W, u, v, tex='alu'):
        k.box(W, u - .19, v - .19, 0, u + .19, v + .19, .05, tex, .01, skip='z', front=('Z', 'vent_fan'))
        H = W.at(u - .24, v + .24, 0).pitch(35)
        k.box(H, 0, -.02, 0, .48, .0, .26, tex, skip='z')

    def bracket(k, P, W):
        """电线进户的瓷瓶支架，返回接线点。"""
        k.box(Fr(P, W.x, W.y, W.z), -.03, -.12, 0, .03, .12, .02, 'steel', skip='z')
        k.beam(P, add(P, W.z, .22), .035, .035, 'steel')
        q = add(P, W.z, .2)
        k.lathe(Fr(q), [(.03, 0), (.045, .03), (.03, .06), (.04, .09), (0, .12)], 6, 'white')
        return add(q, UP, .09)

    def antenna(k, P, yaw=0., tex='steel'):
        k.tube([P, add(P, UP, 1.7)], .018, 5, tex)
        G = Fr(add(P, UP, 1.5)).at(0, 0, 0, yaw)
        k.beam(G.p(-.55, 0, 0), G.p(.55, 0, 0), .02, .02, tex)
        for i in range(7):
            x = -.5 + i * .165
            l = .34 - abs(i - 2) * .03
            k.beam(G.p(x, -l, 0), G.p(x, l, 0), .012, .012, tex, skip='xX')

    def dish(k, W, u, v):
        G = Fr(W.p(u, v, .32), W.x, W.y, W.z)
        G = G.pitch(-38)
        k.lathe(G, [(0, 0), (.12, .015), (.22, .06)], 12, 'white')
        k.lathe(Fr(G.o, tuple(-c for c in G.x), G.y, tuple(-c for c in G.z)), [(0, -.012), (.12, -.027), (.22, -.06)], 12, 'lgray')
        k.beam(W.p(u, v, 0), W.p(u, v, .3), .04, .04, 'steel')
        k.beam(G.p(0, -.2, .04), G.p(0, -.02, .26), .015, .015, 'steel')
        k.box(G, -.03, -.05, .22, .03, .02, .28, 'dgray')

    def solar(k, S, x0, y0, nx, ny, w=1., h=1.6, z=.15):
        """屋面上的太阳能板。S 坡面架。"""
        for i in range(nx):
            for j in range(ny):
                k.box(S, x0 + i * (w + .03), y0 + j * (h + .03), z, x0 + i * (w + .03) + w, y0 + j * (h + .03) + h, z + .04, 'alu', .008, skip='z', front=('Z', 'solar'))
        for y in (y0 + .3, y0 + ny * (h + .03) - .35):
            k.box(S, x0 - .05, y, z - .06, x0 + nx * (w + .03) + .02, y + .05, z, 'alu', skip='z')

    # ---------------------------------------------------------------- 晾晒
    def shirt(k, P, ax, tex='f_navy', s=1.):
        """挂着的 T 恤。P 领口世界点，ax 衣服横向方向。"""
        N = cross(ax, UP)
        G = Fr(P, ax, N, UP)
        H = [(-.07, 0), (.07, 0), (.17, -.03), (.30, -.17), (.235, -.25), (.165, -.18), (.175, -.62), (-.175, -.62), (-.165, -.18), (-.235, -.25), (-.30, -.17), (-.17, -.03)]
        n = len(H)
        R = k.R[tex]
        u0, v0, du, dv = R['u0'], R['v0'], R['u1'] - R['u0'], R['v1'] - R['v0']
        for sd in (1, -1):
            b = len(k.hi.V)
            k.hi.V.append(G.p(0, sd * -.04 * s, -.22 * s))
            k.hi.V.extend(G.p(x * s, 0, z * s) for x, z in H)
            UVs = [(u0 + du * .5, v0 + dv * .62)] + [(u0 + du * (.5 + x), v0 + dv * (1 + z * 1.4)) for x, z in H]
            gg = [.25] + [min(1., -z * 1.2) for x, z in H]
            for i in range(n):
                j = (i + 1) % n
                f = (0, 1 + i, 1 + j) if sd > 0 else (0, 1 + j, 1 + i)
                k.hi.F.append((R['mat'], True, tuple(b + t for t in f), tuple(UVs[t] for t in f), 0., tuple(gg[t] for t in f), 1.18))
        k.beam(G.p(-.16 * s, 0, .0), G.p(0, 0, .104), .012, .012, 'blue', skip='xX')
        k.beam(G.p(.16 * s, 0, .0), G.p(0, 0, .104), .012, .012, 'blue', skip='xX')

    def towel(k, P, ax, w, h, tex, wave=.03):
        """搭在竿上的毛巾/床单，两面。"""
        N = cross(ax, UP)
        G = Fr(P, ax, N, UP)
        for sd in (1, -1):
            def fn(u, v, sd=sd):
                hh = h if sd > 0 else h * .82
                return G.p((u - .5) * w, -sd * (.018 + v * .032) + math.sin(u * 7 + v * 2) * wave * v, .02 - v * hh)
            k.surf(fn, 3, 2, tex, True, lambda u, v: v * .8, flip=sd < 0, a=1.15)

    def futon(k, W, u, v, w, tex, front=.85, back=.45, t=.06):
        """晒在栏杆上的被子。W 架里 (u..u+w) 段，v 是扶手顶高，栏杆面在 z=0。"""
        path = [(.05, -front), (.055, -front * .5), (.05, -.02), (0, .035), (-.05, -.02), (-.055, -back)]
        m = len(path)
        O = []
        for i, (z, y) in enumerate(path):
            a, b = path[max(0, i - 1)], path[min(m - 1, i + 1)]
            d = (b[0] - a[0], b[1] - a[1])
            l = math.hypot(*d) or 1.
            O.append((z + d[1] / l * t, y - d[0] / l * t))
        R = k.R[tex]
        u0, v0, du, dv = R['u0'], R['v0'], R['u1'] - R['u0'], R['v1'] - R['v0']
        ln = [0.]
        for i in range(1, m):
            ln.append(ln[-1] + math.dist(path[i - 1], path[i]))
        g = [max(0., min(.5, -p[1] * .5)) for p in path]
        X = [0., .5, 1.]
        for i in range(m - 1):
            for j in range(2):
                a, b = X[j], X[j + 1]
                puff = [.0, .02, .0]
                q = [(a, i, puff[j]), (b, i, puff[j + 1]), (b, i + 1, puff[j + 1]), (a, i + 1, puff[j])]
                P = tuple(W.p(u + x * w, v + O[n][1], O[n][0] + pf * (1 if i < 3 else -1)) for x, n, pf in q)
                k.hi.F.append((R['mat'], True, k._v(P), tuple((u0 + du * x * min(1., w), v0 + dv * (ln[n] / ln[-1])) for x, n, _ in q), 0., tuple(g[n] for _, n, _ in q), 1.))
            for x, fl in ((0., 0), (1., 1)):
                P = [W.p(u + x * w, v + path[i][1], path[i][0]), W.p(u + x * w, v + O[i][1], O[i][0]), W.p(u + x * w, v + O[i + 1][1], O[i + 1][0]), W.p(u + x * w, v + path[i + 1][1], path[i + 1][0])]
                if fl:
                    P.reverse()
                k.quad(*P, 'f_white', g=(g[i], g[i], g[i + 1], g[i + 1]) if not fl else (g[i + 1], g[i + 1], g[i], g[i]))
            P = [W.p(u, v + path[i + 1][1], path[i + 1][0]), W.p(u + w, v + path[i + 1][1], path[i + 1][0]), W.p(u + w, v + path[i][1], path[i][0]), W.p(u, v + path[i][1], path[i][0])]
            k.quad(*P, 'f_white', ao=.8)
        for i in (0, m - 1):
            P = [W.p(u, v + path[i][1], path[i][0]), W.p(u + w, v + path[i][1], path[i][0]), W.p(u + w, v + O[i][1], O[i][0]), W.p(u, v + O[i][1], O[i][0])]
            if i:
                P.reverse()
            k.quad(*P, 'f_white', g=(g[i],) * 4)

    def _v(k, P):
        i = len(k.hi.V)
        k.hi.V.extend(P)
        return tuple(range(i, i + len(P)))

    CL = ('f_sky', 'f_lemon', 'f_rose', 'f_white', 'f_dot', 'f_check', 'f_sky', 'f_white', 'f_navy')

    def clothes(k, a, b, kinds, tex='steel', seed=0):
        """a→b 一根晾衣竿和挂着的东西。kinds: s 衬衫 t 毛巾 b 床单。"""
        k.tube([a, b], .016, 6, tex)
        ax = unit(sub(b, a))
        L = dist(a, b)
        n = len(kinds)
        W = dict(s=.66, t=.42, b=1.15)
        tot = sum(W[c] for c in kinds) + .12 * (n - 1)
        x = (L - tot) / 2
        for i, c in enumerate(kinds):
            P = add(a, ax, x + W[c] / 2)
            tx = k.CL[int(h01(P, seed, i) * len(k.CL))]
            if c == 's':
                k.shirt(add(P, UP, -.1), ax, tx, .95)
            elif c == 't':
                k.towel(P, ax, .38, .62, tx)
            else:
                k.towel(P, ax, 1.1, .95, 'f_flower' if h01(P) > .5 else 'f_white', .04)
            x += W[c] + .12

    def dryer(k, F, L=2.2, kinds='sbt', seed=0):
        """院子里的晾衣架：两根柱、混凝土座、两根竿。F 架 x 沿竿。"""
        for x in (0, L):
            k.box(F, x - .16, -.16, 0, x + .16, .16, .14, 'conc', skip='z')
            k.tube([F.p(x, 0, .1), F.p(x, 0, 1.75)], .024, 5, 'alu')
            for z in (1.62, 1.35):
                k.beam(F.p(x, -.24, z), F.p(x, .24, z), .03, .03, 'alu')
        k.clothes(F.p(-.12, -.18, 1.66), F.p(L + .12, -.18, 1.66), kinds, seed=seed)
        k.tube([F.p(-.12, .18, 1.38), F.p(L + .12, .18, 1.38)], .016, 6, 'alu')

    # ---------------------------------------------------------------- 院墙
    def gwall(k, F, x0, y0, x1, y1, style='cb', h=1.3, col=True, far=True, under=False):
        """从 (x0,y0) 到 (x1,y1) 的院墙。under：立在坎上、会从下面看到的墙，压顶底面也要有。"""
        W, L = F.wall(x0, y0, x1, y1, 0)
        if L < .06:
            return
        sk = '' if under else 'y'
        t = .07
        if col and style != 'none':
            k.cbox(W, 0, -.1, -.1, L, max(h, 1.25), .1)
        if style == 'cb':
            k.box(W, 0, -.1, -t, L, h, t, 's_cb', skip='yY')
            k.box(W, -.015, h, -t - .025, L + .015, h + .05, t + .025, 'conc', .012, skip=sk)
            n = int(L / 1.6)
            for i in range(n):
                u = L * (i + .5) / n
                k.box(W, u - .195, h - .42, -t - .006, u + .195, h - .23, t + .006, 'conc', skip='xXyY', front=('Z', 'cb_deco'))
                k.quad(W.p(u + .195, h - .42, -t - .008), W.p(u - .195, h - .42, -t - .008), W.p(u - .195, h - .23, -t - .008), W.p(u + .195, h - .23, -t - .008), 'cb_deco')
        elif style == 'plaster':                              # 白灰墙，石脚，小瓦顶
            k.box(W, 0, -.1, -.12, L, .3, .12, 's_rubble', .0, skip='yY')
            k.quad(W.p(0, .3, .12), W.p(L, .3, .12), W.p(L, .3, .08), W.p(0, .3, .08), 'conc')
            k.quad(W.p(L, .3, -.12), W.p(0, .3, -.12), W.p(0, .3, -.08), W.p(L, .3, -.08), 'conc')
            k.box(W, 0, .3, -.08, L, h, .08, 'w_shikkui', skip='yY')
            k.box(W, -.03, h, -.13, L + .03, h + .046, .13, 'wd', skip='')
            for s in (1, -1):
                S = Fr(W.p(0 if s > 0 else L, h + .05, s * .27), W.d(s, 0, 0), unit(W.d(0, .5, -s * 1.)), (0, 0, 1))
                S.z = cross(S.x, S.y)
                k.slope(S, L, .3, 'r_navy', th=.01, lift=.03, course=.15, far=False)
                k.quad(S.p(L, 0, 0), S.p(0, 0, 0), S.p(0, .16, -.03), S.p(L, .16, -.03), 'wd', ao=.7)
            k.ridge(W.p(-.04, h + .19, 0), W.p(L + .04, h + .19, 0), 'rs_navy', .15, .07, orn=False)
        elif style == 'brick':
            k.box(W, 0, -.1, -.1, L, h, .1, 's_brick', skip='yY')
            k.box(W, -.02, h, -.13, L + .02, h + .06, .13, 'offwhite', .015, skip='')
        elif style == 'stone':
            k.box(W, 0, -.1, -.13, L, h, .13, 's_rubble', skip='yY')
            k.box(W, -.02, h, -.16, L + .02, h + .08, .16, 's_cap', .02, skip=sk)
        elif style in ('rail', 'slat', 'mesh'):
            b = .4
            k.box(W, -.003, -.1, -t, L + .003, b, t, 's_cb' if style != 'slat' else 'w_white', skip='yY', uo=.003)    # 端头比侧墙外皮多出 3 毫米；贴图起点跟着挪，免得多切一刀
            k.box(W, -.01, b, -t - .015, L + .01, b + .04, t + .015, 'conc', .01, skip=sk)
            if style == 'rail':
                k.rail([W.p(.04, b + .04, 0), W.p(L - .04, b + .04, 0)], h - b - .04, 'white', 'bars', .14, 1.96, .07, far=False)
            elif style == 'mesh':
                k.rail([W.p(.04, b + .04, 0), W.p(L - .04, b + .04, 0)], h - b - .04, 'dgreen', 'mesh', far=False)
            else:
                n = max(1, round(L / 1.8))
                for i in range(n + 1):
                    u = min(L - .034, max(.034, L * i / n))
                    k.box(W, u - .03, b + .04, -.03, u + .03, h, .03, 'bronze', skip='y')
                m = max(3, round((h - b) / .16))
                for j in range(m):
                    y = b + .1 + j * (h - b - .1) / m
                    k.box(W, .0, y, .03, L, y + .1, .055, 'bronze', skip='xX')
        elif style == 'wood':
            k.box(W, 0, .06, -.02, L, h, .02, 'w_wood_l', skip=sk + 'Y')
            n = max(1, round(L / 1.8))
            for i in range(n + 1):
                u = min(L - .05, max(.05, L * i / n))
                k.box(W, u - .045, 0, -.07, u + .045, h + .06, .06, 'wm', skip='y')
            k.box(W, -.02, h - .02, -.05, L + .02, h + .04, .05, 'wm')
        elif style == 'low':                                  # 种绿篱的矮台
            k.box(W, 0, -.1, -.16, L, .28, .16, 's_brick', skip='yY')
            k.box(W, -.01, .28, -.18, L + .01, .34, .18, 'offwhite', .012, skip=sk)
        if far:
            tx = dict(cb='s_cb', plaster='white', brick='s_brick', stone='s_rubble', wood='wm', low='s_brick', slat='bronze', rail='s_cb', mesh='s_cb').get(style, 'conc')
            hh = h if style in ('cb', 'plaster', 'brick', 'stone', 'wood', 'slat') else .4
            k.box(W, 0, 0, -.08, L, hh, .08, tx if k.R[tx]['kind'] == 'sw' else 'offwhite', skip='yxX', sink=k.far)

    def hedge(k, F, x0, y0, x1, y1, h=1.):
        """一排绿篱（公共道具，每段 2 米）。"""
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, round(L / 2.))
        G, _ = F.wall(x0, y0, x1, y1, h)
        for i in range(n):
            k.prop('hedge', G.p(L * (i + .5) / n, 0, 0), G.z, round(L / n / 2., 3))

    def post(k, F, x, y, h=1.35, w=.32, tex='s_rubble', cap='conc', lamp=False):
        """门柱。"""
        t = tex if tex in k.R else 'conc'
        a = w / 2
        k.box(F, x - a, y - a, -.1, x + a, y + a, h, t, .02 if k.R[t]['kind'] == 'sw' else 0., skip='zZ')
        k.box(F, x - a - .03, y - a - .03, h, x + a + .03, y + a + .03, h + .07, cap, .02)
        k.box(F, x - a, y - a, 0, x + a, y + a, h, 'offwhite', skip='z', sink=k.far)
        if lamp:
            G = F.at(x, y, h + .07)
            k.cyl(G, .05, 0, .05, 8, 'dgray')
            k.ball(G.at(0, 0, .16), .115, 8, 5, 'M_lamp')
            k.lamp(G.p(0, 0, .3), rng=5)

    def nameplate(k, W, u, v, i, mailbox=None, bell=True):
        """门柱正面：名牌、对讲、（可选）信箱。"""
        tex = 'np_%d' % i
        k.box(W, u - .115, v, 0, u + .115, v + .1, .018, 'offwhite', .004, skip='z', front=('Z', tex))
        if bell:
            k.box(W, u - .05, v - .22, 0, u + .05, v - .07, .025, 'lgray', .006, skip='z', front=('Z', 'intercom'))
        if mailbox:
            k.mbox(W, u, v - .55, mailbox)

    def mbox(k, W, u, v, tex='red', d=.2):
        """挂墙信箱：圆顶、投信口、小旗。"""
        w, h = .3, .26
        G = Fr(W.p(u, v, 0), W.x, W.y, W.z)
        pts = [(-w / 2, 0), (w / 2, 0), (w / 2, h * .62)] + [(w / 2 * math.cos(t), h * .62 + h * .38 * math.sin(t)) for t in (math.pi * i / 6 for i in range(1, 6))] + [(-w / 2, h * .62)]
        k.prism(G, pts, .01, d, tex, 'Z', .012)
        k.box(G, -w * .36, h * .58, d, w * .36, h * .66, d + .008, 'dgray', skip='z')
        k.quad(G.p(-.07, h * .2, d + .003), G.p(.07, h * .2, d + .003), G.p(.07, h * .42, d + .003), G.p(-.07, h * .42, d + .003), 'offwhite')

    def gate(k, F, x0, x1, y, h=1.2, style='bars', tex='white', col=True, far=True):
        """两扇院门，F 地面架，门在 y 线上朝 -y。"""
        W = Fr(F.p(x0, y, 0), F.x, F.z, tuple(-c for c in F.y))
        w = x1 - x0
        if col:
            k.cbox(W, 0, 0, -.06, w, 1.25, .06)
        if style == 'cross':                                  # 伸缩门
            n = max(1, round(w / 2.))
            for i in range(n):
                k.quad(W.p(w * i / n, .06, 0), W.p(w * (i + 1) / n, .06, 0), W.p(w * (i + 1) / n, h, 0), W.p(w * i / n, h, 0), 'l_cross')
            for i in range(n + 1):
                k.box(W, w * i / n - .025, 0, -.03, w * i / n + .025, h + .04, .03, 'alu', .008, skip='y')
            return
        m = 2 if w > 1.15 else 1
        for i in range(m):
            a, b = w * i / m + .02, w * (i + 1) / m - .02
            if style == 'wood':
                k.box(W, a, .07, -.02, b, h, .02, 'w_wood_l', skip='')
                k.ring(W, a, .07, b - a, h - .07, .07, .02, .04, 'wm', nw=.02)
                k.ring(Fr(W.p(a + b, 0, 0), tuple(-c for c in W.x), W.y, tuple(-c for c in W.z)), a, .07, b - a, h - .07, .07, .02, .04, 'wm', nw=.02)
            else:
                for y0, y1 in ((.08, .13), (h - .05, h)):
                    k.box(W, a, y0, -.018, b, y1, .018, tex)
                for u in (a, b - .04):
                    k.box(W, u, .08, -.02, u + .04, h, .02, tex)
                n = max(2, round((b - a) / .115))
                for j in range(1, n):
                    u = a + (b - a) * j / n
                    k.box(W, u - .009, .13, -.009, u + .009, h - .05, .009, tex, skip='yY')
                if style == 'panel':
                    k.box(W, a + .04, .13, -.012, b - .04, h * .52, .012, tex, skip='xXyY')
        k.box(W, w / m - .07, h * .72, .02, w / m + .07 * (m - 1), h * .72 + .03, .06, 'steel')
        if far:
            k.quad(W.p(0, .1, 0), W.p(w, .1, 0), W.p(w, h, 0), W.p(0, h, 0), tex if style != 'wood' else 'wl', sink=k.far)

    # ---------------------------------------------------------------- 院子里的小东西
    def pot(k, P, r=.13, h=.2, tex='terra', plant='l_fpink', s=.42, yaw=0.):
        G = Fr(P).at(0, 0, 0, yaw)
        if r > .11:
            k.lathe(G, [(r * .72, 0), (r, h * .84)], 8, tex)
            k.lathe(G, [(r * 1.12, h * .8), (r * 1.12, h)], 8, tex)
            k.lathe(G, [(r * 1.12, h), (r * .92, h - .012)], 8, tex, False)
            k.disc(G, r * .94, 8, 'soil', h - .014)
        else:
            k.lathe(G, [(r * .76, 0), (r * 1.1, h)], 6, tex)
            k.disc(G, r * 1.1, 6, 'soil', h - .008)
        if plant:
            for y in (0, 90):
                k.card(G.at(0, 0, h * .85, y), s, s * .95, plant, g=(0, 0, .35, .35))

    def shelf(k, F, w=1.1, cols=('pink', 'yellow', 'white', 'blue', 'red', 'lilac'), seed=0, tex='ww'):
        """三层花架，F 架背靠 +y。"""
        for i, (y, z) in enumerate(((.0, .22), (.24, .5), (.48, .78))):
            k.box(F, 0, y, z - .03, w, y + .22, z, tex, .006)
            for j in range(3):
                x = w * (j + .5) / 3 + (h01(seed, i, j) - .5) * .08
                c = cols[int(h01(seed, i, j, 7) * len(cols))]
                k.pot(F.p(x, y + .11, z), .085, .14, ('terra', 'white', 'skyl')[(i + j + seed) % 3], 'l_f' + c, .3, 40 * j)
        for x in (.03, w - .07):
            for y, z in ((.02, .19), (.44, .75)):
                k.box(F, x, y, 0, x + .04, y + .04, z, tex, skip='zZ')
            k.beam(F.p(x + .02, .02, .12), F.p(x + .02, .66, .74), .035, .035, tex)

    def doghouse(k, F, name=True, tex='red'):
        """狗屋，门朝 -y。"""
        w, d, h = .8, .95, .62
        G, L = F.wall(0, 0, w, 0, .06)
        arch = [(.2, 0), (.2, .28)] + [(.4 - .2 * math.cos(math.pi * i / 6), .28 + .2 * math.sin(math.pi * i / 6)) for i in range(1, 6)] + [(.6, .28), (.6, 0)]
        k.prism(G, [(0, 0), (.2, 0)] + arch[1:-1] + [(.6, 0), (w, 0), (w, h), (w / 2, h + .3), (0, h)], -.04, 0, 'wl', 'Z', side='wl')
        k.quad(G.p(.18, 0, -.05), G.p(.62, 0, -.05), G.p(.62, .5, -.05), G.p(.18, .5, -.05), 'dark')
        k.box(F, 0, .04, .06, w, d, h + .06, 'wl', skip='yZ')
        G2, L2 = F.wall(w, d, 0, d, .06)
        k.tri(G2.p(0, h, 0), G2.p(w, h, 0), G2.p(w / 2, h + .3, 0), 'wl')
        a = math.degrees(math.atan2(.3, w / 2))
        for s in (0, 1):
            p = F.p(-.1 if s == 0 else w + .1, -.12, h + .06 - .075)
            q = F.p(-.1 if s == 0 else w + .1, d + .1, h + .06 - .075)
            r1, r2 = F.p(w / 2, d + .1, h + .375), F.p(w / 2, -.12, h + .375)
            nrm = unit(cross(sub(q, p), sub(r2, p))) if s else unit(cross(sub(r2, p), sub(q, p)))
            A = [p, q, r1, r2] if s == 1 else [q, p, r2, r1]
            T = [add(x, nrm, .04) for x in A]
            k.quad(*T, tex)
            k.quad(A[1], A[0], A[3], A[2], tex, ao=.7)
            for i in range(4):
                k.quad(A[i], A[(i + 1) % 4], T[(i + 1) % 4], T[i], tex)
        k.box(F, .02, .06, 0, .1, d - .02, .06, 'wm', skip='z')
        k.box(F, w - .1, .06, 0, w - .02, d - .02, .06, 'wm', skip='z')
        k.lathe(F.at(w + .28, .1, 0), [(.14, 0), (.12, .07), (.1, .07), (.08, .03), (0, .03)], 10, 'sky')

    def trike(k, F, tex='red'):
        """儿童三轮车，车头朝 -y。"""
        def wheel(x, y, r, w):
            G = Fr(F.p(x - w / 2, y, r), tuple(-c for c in F.z), F.y, F.x)
            k.lathe(G, [(r, 0), (r, w)], 10, 'rubber', caps='zZ')
            k.disc(Fr(G.p(0, 0, w + .003), G.x, G.y, G.z), r * .6, 8, 'yellow')
            k.disc(Fr(G.p(0, 0, -.003), G.y, G.x, tuple(-c for c in G.z)), r * .6, 8, 'yellow')
        wheel(0, -.28, .15, .05)
        for x in (-.2, .2):
            wheel(x, .28, .1, .05)
        k.tube([F.p(-.2, .28, .1), F.p(.2, .28, .1)], .012, 5, 'steel')
        k.tube([F.p(0, .28, .12), F.p(0, .06, .2), F.p(0, -.16, .36)], .022, 5, tex)
        k.tube([F.p(0, -.28, .15), F.p(0, -.2, .34), F.p(0, -.14, .52)], .018, 5, tex)
        k.tube([F.p(-.18, -.1, .5), F.p(-.06, -.14, .52), F.p(.06, -.14, .52), F.p(.18, -.1, .5)], .015, 5, 'steel')
        for x in (-.19, .19):
            k.tube([F.p(x * .75, -.11, .505), F.p(x * 1.05, -.09, .495)], .021, 6, 'sky')
        k.prism(F.at(0, .12, .24), [(-.1, .1), (-.07, -.1), (.07, -.1), (.1, .1), (0, .13)][::1], 0, .04, tex, 'zZ', .01)
        k.beam(F.p(0, .12, .17), F.p(0, .12, .25), .03, .03, 'steel')
        for x in (-.07, .07):
            k.box(F, x - .035, -.31 if x < 0 else -.29, .1, x + .035, -.25 if x < 0 else -.23, .12, 'dgray')

    def can(k, F, tex='mint'):
        """洒水壶。"""
        k.lathe(F, [(.1, 0), (.105, .18), (.07, .21), (.06, .21), (0, .16)], 10, tex, texs=[tex, tex, tex, 'dgray'], caps='z')
        k.tube([F.p(.09, 0, .05), F.p(.2, 0, .16), F.p(.26, 0, .25)], [.022, .016, .013], 6, tex)
        k.lathe(Fr(F.p(.26, 0, .25), F.d(.5, 0, -.86), F.y, F.d(.86, 0, .5)), [(.013, 0), (.045, .04), (0, .05)], 8, tex)
        k.tube([F.p(-.1, 0, .07), F.p(-.19, 0, .12), F.p(-.16, 0, .24), F.p(-.05, 0, .25), F.p(.05, 0, .21)], .011, 5, tex)

    def umbrella(k, P, tex='sky', lean=(0., 0., 1.)):
        """收起来的伞。P 伞尖。"""
        x = unit(lean)
        G = Fr(P, unit(cross((0, 1, 0), x)), cross(x, unit(cross((0, 1, 0), x))), x)
        k.lathe(G, [(.008, 0), (.035, .2), (.045, .52), (.012, .6)], 6, tex)
        k.tube([G.p(0, 0, .58), G.p(0, 0, .74), G.p(.03, 0, .79), G.p(.06, 0, .75)], .011, 5, 'wm')

    def lantern(k, F):
        """石灯笼。"""
        k.cyl(F, .24, 0, .1, 6, 'conc', b=.02)
        k.cyl(F, .1, .1, .62, 8, 'conc', caps='')
        k.lathe(F, [(.1, .6), (.23, .7), (.23, .78), (.17, .8)], 6, 'conc', False)
        k.lathe(F, [(.15, .8), (.15, 1.04)], 6, 'conc', False)
        for i in range(3):
            G = F.at(0, 0, 0, i * 120 + 30)
            k.quad(G.p(-.05, -.132, .84), G.p(.05, -.132, .84), G.p(.05, -.132, 1.), G.p(-.05, -.132, 1.), 'M_lamp')
        k.lathe(F, [(.17, 1.02), (.33, 1.08), (.3, 1.13), (.09, 1.28), (.05, 1.3), (.075, 1.36), (0, 1.44)], 6, 'conc', False)

    def bucket(k, P, r=.13, h=.2, tex='alu', fill=None):
        G = Fr(P)
        k.lathe(G, [(r * .8, 0), (r, h), (r * .92, h), (r * .78, h * .3), (0, h * .3)] if not fill else [(r * .8, 0), (r, h), (r * .92, h), (0, h * .9)], 10, tex, texs=[tex, tex, tex, tex] if not fill else [tex, tex, fill])

    def bouquet(k, P, col, n=2, s=.5, h=.46, yaw=0.):
        G = Fr(P).at(0, 0, 0, yaw)
        for i in range(n):
            k.card(G.at(0, 0, 0, 180 * i / n), s, h, 'l_f' + col, g=(0, 0, .3, .3))

    def ivy(k, W, u, v, w, h, hang=False, off=.045, seed=0):
        """贴墙的常春藤：主片加两片外翘的小片。"""
        tex = 'l_hang' if hang else 'l_ivy'
        nx, ny = max(1, round(w / 1.2)), max(1, round(h / 1.2))
        for i in range(nx):
            for j in range(ny):
                a, b = u + w * i / nx, v + h * j / ny
                j1 = (h01(seed, i, j) - .5) * .12
                n = off + .03 * h01(seed, i, j, 3)
                k.quad(W.p(a - .06, b + j1 - .06, n), W.p(a + w / nx + .06, b + j1 - .04, n + .01), W.p(a + w / nx + .06, b + h / ny + .06 + j1, n + .02), W.p(a - .06, b + h / ny + .06 + j1, n + .012), tex, g=(.12, .12, 0, 0) if hang else None)
                if not hang and h01(seed, i, j, 5) > .35:
                    c, d = a + w / nx * h01(seed, i, j, 6) * .6, b + h / ny * h01(seed, i, j, 8) * .5
                    s = .55 + .3 * h01(seed, i, j, 9)
                    k.quad(W.p(c, d, n + .02), W.p(c + s, d, n + .05), W.p(c + s, d + s, n + .14), W.p(c, d + s, n + .06), tex, g=(0, .05, .1, .1))

    def tufts(k, pts, tex='l_tuft', s=.5, seed=0):
        """墙根的草和野花。"""
        for i, p in enumerate(pts):
            G = Fr(p).at(0, 0, 0, 180 * h01(seed, i, p))
            f = s * (.75 + .5 * h01(seed, i, 2))
            k.card(G, f * 1.2, f * .85, tex, g=(0, 0, .5, .5))
            k.card(G.at(0, 0, 0, 80), f * 1.1, f * .8, tex, g=(0, 0, .5, .5))

    def decal(k, F, x, y, w, h, tex, z=.012, yaw=0.):
        """贴地的一张图。"""
        G = F.at(x, y, z, yaw)
        k.quad(G.p(-w / 2, -h / 2, 0), G.p(w / 2, -h / 2, 0), G.p(w / 2, h / 2, 0), G.p(-w / 2, h / 2, 0), tex)


def dedupe(p):
    out = []
    for q in p:
        if not out or math.dist(q, out[-1]) > 1e-4:
            out.append(q)
    if len(out) > 1 and math.dist(out[0], out[-1]) < 1e-4:
        out.pop()
    return out
