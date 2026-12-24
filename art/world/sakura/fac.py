"""建筑构件：一面墙（Fac）上开窗、开门、挂阳台和雨篷；屋面按瓦一层层铺；还有檐沟、水管、电表、空调架这些零碎。
Fac 的坐标：u 沿墙从左到右（站在外面看），v 离街区地面的高，n 朝外。"""
import random
from kit import *


def yaw_of(nx, ny):
    """平面方向 → Unity yaw（0 北 90 东）"""
    return math.degrees(math.atan2(nx, ny)) % 360


class Fac:
    def __init__(s, K, a, b, z=G, s0=0.):
        s.K, s.a, s.b, s.s0 = K, a, b, s0
        dx, dy = b[0] - a[0], b[1] - a[1]
        s.L = math.hypot(dx, dy)
        dx, dy = dx / s.L, dy / s.L
        s.nx, s.ny = dy, -dx
        s.f = Frame((a[0], a[1], z), (dx, dy, 0.), (0., 0., 1.), (dy, -dx, 0.))
        s.z, s.holes, s.occ = z, [], []
        s.yaw = yaw_of(s.nx, s.ny)

    def p(s, u, v, n=0.): return s.f.p(u, v, n)
    def box(s, u0, u1, v0, v1, n0, n1, m, bev=0., skip='c-', **k): s.K.box(s.f, u0, u1, v0, v1, n0, n1, m, bev, skip, **k)

    def prop(s, id, u, v, n, turn=0., scale=1.):
        q = s.p(u, v, n)
        s.K.prop(id, q[0], q[1], s.yaw + turn, q[2], scale)

    def lamp(s, u, v, n, **k): s.K.lamp(s.p(u, v, n), **k)

    # ---------------------------------------------------------------- 墙
    def wall(s, v0, v1, m, u0=0., u1=None, poly=None, n=0., lines=None, depth=.16, rm=None, back=None, fill=True):
        """有洞的墙面。holes 里落在本段高度内的洞都挖掉，并补上洞口侧壁。back=(厚, 材质) 时再做一层朝里的内墙面。"""
        u1 = s.L if u1 is None else u1
        out = poly or rect(u0, u1, v0, v1)
        top = max(q[1] for q in out)
        us = [q[0] for q in out]
        hs = [h for h in s.holes if min(q[1] for q in h) > v0 - 1e-6 and max(q[1] for q in h) < top + 1e-6 and min(us) - 1e-6 < min(q[0] for q in h) and max(q[0] for q in h) < max(us) + 1e-6]
        if lines is None:
            lines = [v0 + .45, v1 - .35] if v1 - v0 > 1.4 else []
        segs = [((min(us) - .5, v), (max(us) + .5, v)) for v in lines]
        V, F = cdt([out] + hs, segs, s._inner(out, hs, min(us), max(us), v0, top) if fill else ())
        c = V[F].mean(1)
        keep = inside(out, c)
        for h in hs:
            keep &= ~inside(h, c)
        k = min(1., m.hm / (top - v0)) if isinstance(m, Strip) else 1.
        zr = (s.z + v0, s.z + top)
        for t in F[keep]:
            q = [V[i] for i in t]
            uv = [m.st(a + s.s0, (b - v0) * k) for a, b in q] if isinstance(m, Strip) else None
            s.K.face([s.p(a, b, n) for a, b in q], m, uv=uv, zr=zr)
            if back:
                s.K.face([s.p(a, b, n - back[0]) for a, b in q][::-1], back[1], zr=zr)
        d = back[0] if back else depth
        for h in hs:
            for i in range(len(h)):
                a, b = h[i], h[(i + 1) % len(h)]
                s.K.face([s.p(*a, n), s.p(*b, n), s.p(*b, n - d), s.p(*a, n - d)], rm or P('white'), zr=zr)

    @staticmethod
    def _inner(out, hs, u0, u1, v0, v1):
        """墙面内部加点：离边 0.35 米一圈，中间约 1.3 米一格，让墙角的暗部只留在边上"""
        L, H = u1 - u0, v1 - v0
        if L < .9 or H < .9:
            return ()
        g = lambda a, b: list(np.linspace(a + .35, b - .35, max(2, int(round((b - a - .7) / 1.3)) + 1)))
        q = np.array([(a, b) for a in g(u0, u1) for b in g(v0, v1)])
        ok = inside(out, q)
        for i in range(len(out)):                              # 斜边（山墙）留 0.2 米
            a, b = np.array(out[i]), np.array(out[(i + 1) % len(out)])
            e = (b - a) / (np.linalg.norm(b - a) + 1e-9)
            ok &= np.abs((q - a) @ np.array([e[1], -e[0]])) > .2
        for h in hs:
            hx, hy = [p[0] for p in h], [p[1] for p in h]
            ok &= ~((q[:, 0] > min(hx) - .16) & (q[:, 0] < max(hx) + .16) & (q[:, 1] > min(hy) - .16) & (q[:, 1] < max(hy) + .16))
        return [tuple(v) for v in q[ok]]

    def hole(s, u0, u1, v0, v1, arch=0., seg=6):
        """登记一个洞；arch>0 时上沿做弓形，拱高 arch"""
        if not arch:
            h = rect(u0, u1, v0, v1)
        else:
            c, w = (u0 + u1) / 2, (u1 - u0) / 2
            h = [(u0, v0), (u1, v0)] + [(c + w * math.cos(t), v1 - arch + arch * math.sin(t)) for t in np.linspace(0, math.pi, seg + 1)]
        s.holes.append(h)
        return h

    def rim(s, h, w, n0, n1, m, sides=True, inner=True):
        """沿洞口轮廓做一圈框（贴脸或窗框）。w>0 向外扩，w<0 向里收"""
        o = offset_poly(h, w)
        A, B = (h, o) if w > 0 else (o, h)                    # A 内圈 B 外圈
        zr = (s.z + min(q[1] for q in B), s.z + max(q[1] for q in B))
        for i in range(len(h)):
            j = (i + 1) % len(h)
            s.K.face([s.p(*B[i], n1), s.p(*B[j], n1), s.p(*A[j], n1), s.p(*A[i], n1)], m, zr=zr)
            if sides and w > 0:
                s.K.face([s.p(*B[i], n0), s.p(*B[j], n0), s.p(*B[j], n1), s.p(*B[i], n1)], m, zr=zr)
            if inner:
                s.K.face([s.p(*A[j], n0), s.p(*A[i], n0), s.p(*A[i], n1), s.p(*A[j], n1)], m, zr=zr)
        return o

    # ---------------------------------------------------------------- 窗
    def win(s, u, v, w, h, i=0, trim='white', nx=2, ny=1, depth=.14, case=.07, sill=True, hood='', shut=None, box=None, arch=0., fw=.05, bar=.032, glass=False, bev=0., upper=None):
        """u,v 是洞口左下角。glass=True 时用透明玻璃（橱窗），否则是画好窗帘的窗。upper=气窗横档的高度。"""
        K, m = s.K, P(trim)
        e = .72 if shut else .12
        s.occ.append((u - e, u + w + e, v - (.55 if box else .12), v + h + (.5 if hood == 'gable' else .22)))
        hp = s.hole(u, u + w, v, v + h, arch)
        n = -depth
        keep = K.b
        K.b = round(random.Random(int(u * 971 + v * 577 + s.a[0] * 131 + s.a[1] * 313) & 0xffffff).random(), 3)
        if glass:
            K.face([s.p(*q, n + .02) for q in hp], One('M_Glass'))
            s.shine(u + fw, u + w - fw, v + fw, v + h - fw, n + .026)
        elif not arch:
            K.quad_pic(s.p(u, v, n + .012), s.p(u + w, v, n + .012), s.p(u + w, v + h, n + .012), s.p(u, v + h, n + .012), window(i))
        else:
            pic = window(i)
            K.face([s.p(*q, n + .012) for q in hp], pic, uv=[pic.uv((q[0] - u) / w, (q[1] - v) / h) for q in hp])
        if w * h > .8:
            K.farq.append(([s.p(u, v, .035), s.p(u + w, v, .035), s.p(u + w, v + h, .035), s.p(u, v + h, .035)], window(i), K.b))
        K.b = keep
        s.rim(hp, -fw, n, n + .06, m, sides=False)
        for k in range(1, nx):
            x = u + w * k / nx
            s.box(x - bar / 2, x + bar / 2, v + fw, v + (h if upper is None else upper - v) - (fw if upper is None else 0), n, n + .05, m, skip='c- b- b+')
        for k in range(1, ny):
            y = v + (h if upper is None else upper - v) * k / ny
            s.box(u + fw, u + w - fw, y - bar / 2, y + bar / 2, n, n + .045, m, skip='c- a- a+')
        if upper is not None:
            s.box(u + fw, u + w - fw, upper - .04, upper + .04, n, n + .075, m, skip='c- a- a+')
            for k in range(1, nx * 2):
                x = u + w * k / (nx * 2)
                s.box(x - bar / 2, x + bar / 2, upper + .04, v + h - fw - (arch * (abs(k / nx - 1)) ** 2 if arch else 0), n, n + .045, m, skip='c- b- b+')
        if case:
            s.rim(hp, case, 0., .035, m, inner=False)
        if sill:
            s.box(u - .10, u + w + .10, v - .075, v + .0, -depth + .06, .10, P('stone_l') if trim == 'white' else m, bev, skip='c-')
        if hood == 'flat':
            s.box(u - .13, u + w + .13, v + h + .07, v + h + .15, 0, .12, m, bev, skip='c-')
            s.box(u - .16, u + w + .16, v + h + .15, v + h + .19, 0, .16, m, 0, skip='c-')
        elif hood == 'gable':
            f, c, y = s.f, u + w / 2, v + h + .09
            hw = w / 2 + .2
            for sg in (-1, 1):
                a, b, t = (c + sg * hw, y), (c, y + hw * .5), .055
                q = [(a[0], a[1]), (b[0], b[1]), (b[0], b[1] + t), (a[0], a[1] + t)]
                q = q if sg < 0 else q[::-1]
                K.face([s.p(*k_, .20) for k_ in q], m)
                K.face([s.p(q[2][0], q[2][1], .20), s.p(q[2][0], q[2][1], 0), s.p(q[3][0], q[3][1], 0), s.p(q[3][0], q[3][1], .20)][::-1] if sg > 0 else [s.p(b[0], b[1] + t, .20), s.p(b[0], b[1] + t, 0), s.p(a[0], a[1] + t, 0), s.p(a[0], a[1] + t, .20)], m)
                K.face([s.p(a[0], a[1], .20), s.p(a[0], a[1], 0), s.p(b[0], b[1], 0), s.p(b[0], b[1], .20)] if sg < 0 else [s.p(b[0], b[1], .20), s.p(b[0], b[1], 0), s.p(a[0], a[1], 0), s.p(a[0], a[1], .20)], m)
            K.face([s.p(c - hw, y, .05), s.p(c + hw, y, .05), s.p(c, y + hw * .5, .05)], P('cream'))
        if shut:
            sw = w / nx * .92 if nx > 1 else w * .5
            sw = min(sw, .62)
            for a in (u - case - .02 - sw, u + w + case + .02):
                s.box(a, a + sw, v - .02, v + h - arch * .3, 0, .035, P(shut), 0, skip='c-')
                for k in range(6):
                    y = v + .10 + (h - arch * .3 - .16) * k / 6
                    s.box(a + .05, a + sw - .05, y, y + (h - .2) / 6 * .62, .035, .055, P(shut), 0, skip='c- a- a+')
        if box:
            s.flowerbox(u - .02, u + w + .02, v - .10, box)
        return hp

    def shine(s, u0, u1, v0, v1, n):
        """大玻璃上两道斜斜的反光：再叠一层玻璃"""
        k = (v1 - v0) * .45
        for a, wd in ((.06, .34), (.06 + .46 / max(u1 - u0, .1), .10), (.60, .22)):
            x = u0 + (u1 - u0) * a
            if u1 - u0 > 1.4 and x + wd + k < u1:
                s.K.face([s.p(x, v0, n), s.p(x + wd, v0, n), s.p(x + wd + k, v1, n), s.p(x + k, v1, n)], One('M_Glass'))

    def flowerbox(s, u0, u1, v, kind='fl_pink', col='wood', n0=.05, d=.24, h=.2):
        s.box(u0, u1, v - h, v, n0, n0 + d, P(col), .012, skip='')
        s.box(u0 + .02, u1 - .02, v - .0, v + .012, n0 + .02, n0 + d - .02, P('soil'), 0, skip='b- a- a+ c- c+')
        L = u1 - u0
        ax = mul(s.f.A, L / 2 + .04)
        for j, (nn, hh) in enumerate(((n0 + .07, .36), (n0 + d - .05, .30))):
            b = s.p((u0 + u1) / 2, v - .03, nn)
            k = min(1., L / 1.25)
            a0 = (.0 if j else 1 - k)
            s.K.card(b, ax, hh, leaf(kind), lean=(s.nx * .05 * (j + .4), s.ny * .05 * (j + .4)), g=(0., .25), n=unit((s.nx * .5, s.ny * .5, .8)), sub_=(a0, 0, a0 + k, 1))

    # ---------------------------------------------------------------- 门
    def door(s, u, v, w, h, leafc='wood', trim='white', glass=.5, step=True, hood=True, lamp=True, win_i=5, knob='brass', number=True):
        """住家的门：门框、门扇（带小窗和镶板）、把手、门槛、台阶、门头"""
        K, m, lc = s.K, P(trim), P(leafc)
        s.occ.append((u - .5, u + w + .55, 0, v + h + .5))
        hp = s.hole(u, u + w, v, v + h)
        K.farq.append(([s.p(u, v, .035), s.p(u + w, v, .035), s.p(u + w, v + h, .035), s.p(u, v + h, .035)], lc, 0.))
        n = -.13
        s.rim(hp, -.06, n - .02, n + .07, m, sides=False)
        s.rim(hp, .09, 0., .04, m, inner=False)
        a0, a1, y0, y1 = u + .06, u + w - .06, v + .02, v + h - .06
        s.box(a0, a1, y0, y1, n - .02, n + .03, lc, 0, skip='c- a- a+ b- b+')
        gy = y0 + (y1 - y0) * (1 - glass)
        for q0, q1, z0, z1 in ((a0 + .12, a1 - .12, y0 + .14, gy - .10),):
            s.box(q0, q1, z0, z1, n + .03, n + .048, lc, .012, skip='c-')
        if glass:
            K.quad_pic(s.p(a0 + .14, gy, n + .034), s.p(a1 - .14, gy, n + .034), s.p(a1 - .14, y1 - .14, n + .034), s.p(a0 + .14, y1 - .14, n + .034), window(win_i))
            s.rim(rect(a0 + .14, a1 - .14, gy, y1 - .14), .035, n + .03, n + .055, m, inner=True)
        s.box(a0 + .02, a1 - .02, y0, y0 + .12, n + .03, n + .042, P(knob), 0, skip='c-')
        K.tube([s.p(a1 - .08, v + .92, n + .03), s.p(a1 - .08, v + .92, n + .085), s.p(a1 - .08, v + 1.16, n + .085), s.p(a1 - .08, v + 1.16, n + .03)], .014, 5, P(knob), caps=False)
        s.box(u - .04, u + w + .04, v - .03, v + .022, n - .02, .06, P('stone_d'), .008, skip='c-')
        if step:
            s.box(u - .25, u + w + .25, 0., v - .02, 0., .62, W('trim'), .025, skip='c- b-')
        if number:
            K.quad_pic(s.p(u + w + .2, v + 1.5, .03), s.p(u + w + .42, v + 1.5, .03), s.p(u + w + .42, v + 1.65, .03), s.p(u + w + .2, v + 1.65, .03), sign('number'))
            s.box(u + w + .19, u + w + .43, v + 1.49, v + 1.66, 0, .026, P('iron'), 0)
            s.box(u + w + .23, u + w + .35, v + 1.16, v + 1.34, 0, .03, P('dgray'), .006)
        if hood:
            y = v + h + .20
            s.box(u - .34, u + w + .34, y, y + .09, 0, .86, m, .018, skip='c-')
            s.box(u - .30, u + w + .30, y + .09, y + .13, 0, .80, P('slate'), .01, skip='c- b-')
            for x in (u - .22, u + w + .16):
                s.K.bar(s.p(x + .03, y - .36, .03), s.p(x + .03, y + .01, .52), .045, .045, m)
                s.box(x, x + .06, y - .42, y, 0, .045, m, 0)
        if lamp:
            s.walllamp(u - .30, v + 1.95)
        return hp

    def walllamp(s, u, v, rng=4.5, col='#FFD9A0', body='iron'):
        K = s.K
        s.occ.append((u - .15, u + .15, v - .25, v + .25))
        s.box(u - .05, u + .05, v - .09, v + .09, 0, .03, P(body), .006)
        K.tube([s.p(u, v + .02, .03), s.p(u, v + .10, .11), s.p(u, v + .06, .17)], .012, 5, P(body), caps=False)
        f = Frame(s.p(u, v - .12, .17))
        K.lathe(f, [(.045, 0), (.065, .02), (.07, .14), (.055, .20)], 6, lampic('glass'), uvw=(lampic('glass'), 1))
        K.lathe(f, [(.09, .155), (.03, .23), (0, .24)], 6, P(body))
        K.lathe(f, [(0, -.02), (.05, -.012), (.05, .004)], 6, P(body))
        s.lamp(u, v - .05, .3, color=col, rng=rng, kind='lantern')

    def gooseneck(s, u, v, out=.55, col='iron', rng=0.):
        """招牌上方的鹅颈灯"""
        K = s.K
        s.box(u - .045, u + .045, v - .045, v + .045, 0, .025, P(col), 0)
        K.tube([s.p(u, v, .02), s.p(u, v + .16, out * .35), s.p(u, v + .15, out * .75), s.p(u, v + .02, out)], .014, 5, P(col), caps=False)
        f = Frame(s.p(u, v - .12, out + .02), s.f.A, s.f.d(0, .30, .954), s.f.d(0, .954, -.30))
        K.lathe(f, [(.125, 0), (.05, .10), (.026, .15), (0, .155)], 8, P(col))
        K.lathe(f, [(0, .012), (.108, .012)], 8, lampic('bulb'), uvw=None)
        if rng:
            s.lamp(u, v - .3, out, rng=rng, kind='lantern')

    # ---------------------------------------------------------------- 阳台
    def balcony(s, u0, u1, v, d=1.05, rail='bars', col='white', slab='stone_l', laundry=None, pots=2, h=1.02, brk=True):
        K, m = s.K, P(col)
        s.occ.append((u0 - .1, u1 + .1, v - .7, v + 2.5))
        s.box(u0, u1, v - .17, v, 0, d, P(slab), .022, skip='c-', top=W('trim'))
        s.box(u0 + .06, u1 - .06, v - .23, v - .17, 0, d - .07, P(slab), 0, skip='c- b+')
        if brk:
            k = max(2, int(round((u1 - u0) / 1.5)) + 1)
            for i in range(k):
                x = u0 + .16 + (u1 - u0 - .32) * i / (k - 1)
                q = [(0, v - .23), (0, v - .62), (.10, v - .56), (d * .62, v - .23)]
                for sg in (-1, 1):
                    pts = [s.p(x + sg * .045, b, a) for a, b in q]
                    K.face(pts if sg > 0 else pts[::-1], P(slab))
                for (a, b), (c, e) in zip(q[1:-1], q[2:]):
                    K.face([s.p(x - .045, b, a), s.p(x + .045, b, a), s.p(x + .045, e, c), s.p(x - .045, e, c)], P(slab))
        n1 = d - .05
        path = [(u0 + .05, 0.), (u0 + .05, n1), (u1 - .05, n1), (u1 - .05, 0.)]
        pt = lambda q, y: s.p(q[0], y, q[1])
        for a, b in zip(path[:-1], path[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            K.bar(pt(a, v + h), pt(b, v + h), .075, .045, m, skip='a- a+')
            if rail == 'panel':
                w = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, max(2, int(L / .26) + 1))]
                for q, r in zip(w[:-1], w[1:]):
                    e = .10
                    c, g = lerp(q, r, e), lerp(q, r, 1 - e)
                    K.dface([pt(c, v + .09), pt(g, v + .09), pt(g, v + h - .07), pt(c, v + h - .07)], m, .025)
                K.bar(pt(a, v + .12), pt(b, v + .12), .04, .035, m, skip='a- a+')
                K.bar(pt(a, v + h - .15), pt(b, v + h - .15), .04, .035, m, skip='a- a+')
            elif rail == 'iron':
                pic = leaf('rail')
                k = max(1, round(L / 2.0 * 2) / 2)
                K.face([pt(a, v + .05), pt(b, v + .05), pt(b, v + h - .02), pt(a, v + h - .02)], pic, uv=[pic.uv(0, 0), pic.uv(min(1, k), 0), pic.uv(min(1, k), 1), pic.uv(0, 1)])
                K.bar(pt(a, v + .06), pt(b, v + .06), .035, .03, m, skip='a- a+')
            else:
                K.bar(pt(a, v + .10), pt(b, v + .10), .04, .035, m, skip='a- a+')
                k = max(2, int(round(L / .15)))
                for i in range(1, k):
                    q = lerp(a, b, i / k)
                    f = Frame(pt(q, v + .10))
                    K.box(f, -.012, .012, -.012, .012, 0, h - .11, m, 0, skip='c- c+')
        for q in path[1:3]:
            f = Frame(pt(q, v))
            K.box(f, -.035, .035, -.035, .035, 0, h + .05, m, .008, skip='c-')
        if laundry is not None:
            s.laundry(u0 + .3, u1 - .3, v + 1.92, d * .60, laundry)
        r = random.Random(int(u0 * 100 + v * 31 + s.a[0] * 17))
        for i in range(pots):
            x = u0 + .3 + (u1 - u0 - .6) * ((i + .5) / pots if pots > 1 else .85) + r.uniform(-.15, .15)
            s.pot(x, v, d - .26, r)

    def pot(s, u, v, n, r, k=1.):
        """一盆花"""
        K, f = s.K, Frame(s.p(u, v, n))
        c = r.choice(['coral', 'cream', 'sky', 'wheat', 'brick', 'mint'])
        a, h = .125 * k, .20 * k
        K.lathe(f, [(a * .68, 0), (a, h), (a * 1.12, h), (a * 1.12, h + .03), (a * .9, h + .03)], 7, P(c), smooth=False)
        pic = leaf(r.choice(['daisy', 'violet', 'dandy', 'fern', 'clover', 'grass_b']))
        K.tuft(*f.o[:2], f.o[2] + h - .01, .46 * k, .36 * k, pic, r.uniform(0, 180), 2, g=(0., .22))

    def laundry(s, u0, u1, v, n, seed, z_ends=True):
        """晾衣竿和衣服"""
        K, r = s.K, random.Random(seed)
        K.tube([s.p(u0 - .12, v, n), s.p(u1 + .12, v, n)], .016, 5, P('steel'))
        if z_ends:
            for x in (u0, u1):
                K.tube([s.p(x, v + .55, .02), s.p(x, v + .02, n)], .013, 4, P('steel'), caps=False)
        x = u0 + .12
        cols = ['white', 'sky_l', 'sakura', 'wheat_l', 'mint', 'sky', 'cream', 'coral', 'lilac']
        while x < u1 - .35:
            k = r.random()
            c = P(r.choice(cols))
            if k < .5 and x + .62 < u1:                       # 上衣
                w, h = .50, r.uniform(.56, .68)
                g = lambda a, b: s.p(x + a * w, v - .06 - b * h, n)
                K.dface([g(.18, 1), g(.82, 1), g(.80, .02), g(.20, .02)], c, .02, g=[.35, .35, .02, .02])
                K.dface([g(.0, .40), g(.17, .46), g(.21, .22), g(.20, .02)], c, .02, g=[.2, .2, .1, .02])
                K.dface([g(.80, .02), g(.79, .22), g(.83, .46), g(1.0, .40)], c, .02, g=[.02, .1, .2, .2])
                K.tube([g(.22, .0), g(.5, -.085), g(.78, .0)], .006, 3, P('mgray'), caps=False)
                x += w + r.uniform(.05, .12)
            elif k < .8:                                      # 毛巾、床单
                w, h = r.choice([(.36, .62), (.42, .55), (.9, .95)])
                if x + w > u1:
                    w, h = .34, .6
                m2 = max(1, int(w / .3))
                for i in range(m2):
                    a, b = x + w * i / m2, x + w * (i + 1) / m2
                    wv = .035 * (1 if i % 2 else -1)
                    K.dface([s.p(a, v - h, n - wv), s.p(b, v - h, n + wv), s.p(b, v, n + .02), s.p(a, v, n + .02)], c, .02, g=[.4, .4, .02, .02])
                x += w + r.uniform(.06, .12)
            else:                                             # 裤子
                w, h = .36, .78
                for a in (0, .52):
                    K.dface([s.p(x + a * w, v - h, n), s.p(x + (a + .46) * w, v - h, n), s.p(x + (.5 if a == 0 else 1) * w, v, n), s.p(x + (0 if a == 0 else .5) * w, v, n)], P(r.choice(['denim', 'navy', 'linen'])), .02, g=[.35, .35, .02, .02])
                x += w + r.uniform(.06, .14)

    # ---------------------------------------------------------------- 雨篷
    def awning(s, u0, u1, v, drop=.5, out=1.1, cols=('cafe', 'cream'), sw=.26, val=.2, n0=.02, arms=True):
        """条纹雨篷：每条一片，前沿有圆齿垂边，能随风摆"""
        K = s.K
        s.occ.append((u0, u1, v - drop - .45, v + .05))
        q = [s.p(u0, v - drop, out), s.p(u1, v - drop, out), s.p(u1, v, n0), s.p(u0, v, n0)]
        K.farq.append((q, P(cols[0]), 0.))
        k = max(3, int(round((u1 - u0) / sw)))
        k += 1 - k % 2
        for i in range(k):
            a, b = u0 + (u1 - u0) * i / k, u0 + (u1 - u0) * (i + 1) / k
            m = P(cols[i % len(cols)])
            K.dface([s.p(a, v - drop, out), s.p(b, v - drop, out), s.p(b, v, n0), s.p(a, v, n0)], m, .018)
            c, w = (a + b) / 2, (b - a) / 2
            y = v - drop
            q = [(a, y), (a, y - val * .55)] + [(c - w * math.cos(t), y - val * .55 - val * .45 * math.sin(t)) for t in (.7, 1.571, 2.44)] + [(b, y - val * .55), (b, y)]
            pts = [s.p(x, yy, out + .004) for x, yy in q]
            K.dface(pts, m, .014, g=[0., .12, .18, .2, .18, .12, 0.])
        for u in (u0, u1):
            q = [s.p(u, v, n0), s.p(u, v - drop, n0), s.p(u, v - drop, out)]
            K.dface(q if u == u0 else q[::-1], P(cols[0]), .012)
        if arms:
            for u in (u0 + .12, u1 - .12):
                K.tube([s.p(u, v - drop - .42, .02), s.p(u, v - drop - .04, out - .06)], .014, 5, P('steel'), caps=False)

    def dome(s, u, v, r, h, cols=('cafe', 'cream'), n=9, val=.2):
        """门头上的半圆拱篷"""
        K = s.K
        rows = [(1.0, 0.), (.80, .60), (.45, .88), (0., 1.)]
        for i in range(n):
            t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
            m = P(cols[i % 2])
            pt = lambda t, k: s.p(u - r * rows[k][0] * math.cos(t), v + h * rows[k][1], max(.0, r * rows[k][0] * math.sin(t)) + .01)
            for k in range(3):
                q = [pt(t0, k), pt(t1, k), pt(t1, k + 1), pt(t0, k + 1)]
                K.dface(q[:3] if k == 2 else q, m, .018)
            a, b = pt(t0, 0), pt(t1, 0)
            c = lerp(a, b, .5)
            K.dface([a, sub(a, (0, 0, val * .5)), sub(c, (0, 0, val)), sub(b, (0, 0, val * .5)), b], m, .014, g=[0, .12, .2, .12, 0])

    # ---------------------------------------------------------------- 零碎
    def pipe(s, u, v0, v1, n=.075, col='white', elbow=.45):
        """雨水管：上端弯到檐沟，下端有弯头"""
        K, m = s.K, P(col)
        s.occ.append((u - .14, u + .14, v0, v1 + .3))
        top = [s.p(u, v1 + .22, elbow), s.p(u, v1 + .02, elbow * .72), s.p(u, v1 - .12, n)] if elbow else [s.p(u, v1, n)]
        K.tube(top + [s.p(u, v0 + .16, n), s.p(u, v0 + .06, n + .12)], .042, 6, m, caps=True)
        k = max(2, int((v1 - v0) / 1.6))
        for i in range(k):
            y = v0 + .5 + (v1 - v0 - .9) * i / (k - 1)
            s.box(u - .062, u + .062, y - .022, y + .022, 0, n + .05, m, 0, skip='c-')

    def ac(s, u, v, hose=True):
        """空调外机：机器是公共道具，这里做支架和铜管"""
        K = s.K
        s.occ.append((u - .55, u + .75, v - .4, v + 1.12))
        s.prop('ac_unit', u, v, .27)
        for x in (u - .26, u + .26):
            s.box(x - .02, x + .02, v - .045, v - .005, 0, .47, P('steel'), 0, skip='c-')
            K.bar(s.p(x, v - .36, .015), s.p(x, v - .04, .40), .028, .028, P('steel'), skip='a- a+')
        if hose:
            K.tube([s.p(u + .36, v + .2, .2), s.p(u + .52, v + .2, .10), s.p(u + .56, v + .34, .045), s.p(u + .56, v + 1.0, .045)], .03, 6, P('ivory'))
            s.box(u + .50, u + .62, v + .98, v + 1.09, 0, .07, P('ivory'), .01)

    def meter(s, u, v):
        """电表箱、燃气表和进线管"""
        K = s.K
        s.occ.append((u - .1, u + .76, v - .5, v + 1.4))
        s.box(u, u + .30, v, v + .40, 0, .13, P('steel'), .012)
        s.box(u + .05, u + .25, v + .17, v + .35, .13, .15, P('sky_l'), .006)
        s.box(u + .10, u + .20, v + .05, v + .10, .13, .145, P('red'), 0)
        K.tube([s.p(u + .15, v + .40, .05), s.p(u + .15, v + 1.35, .05)], .018, 5, P('mgray'), caps=False)
        s.box(u + .42, u + .66, v + .02, v + .30, 0, .16, P('ivory'), .015)
        K.tube([s.p(u + .48, v + .02, .08), s.p(u + .48, v - .5, .08)], .016, 5, P('mgray'), caps=False)
        K.tube([s.p(u + .60, v + .30, .08), s.p(u + .60, v + .55, .08), s.p(u + .60, v + .58, .0)], .016, 5, P('mgray'), caps=False)

    def vent(s, u, v, w=.24):
        s.occ.append((u - .1, u + w + .1, v - .1, v + w + .1))
        s.box(u, u + w, v, v + w, 0, .05, P('steel'), .008)
        for i in range(3):
            y = v + .035 + i * (w - .05) / 3
            s.box(u + .025, u + w - .025, y, y + .03, .05, .085, P('mgray'), 0, skip='c- a- a+')

    def board(s, u0, u1, v0, v1, n, pic, frame='wood_d', t=.06, bev=.012, fw=.045, back=False):
        """带边框的牌子"""
        s.occ.append((u0 - .12, u1 + .12, v0 - .12, v1 + .12))
        if (u1 - u0) * (v1 - v0) > .5:
            s.K.farq.append(([s.p(u0, v0, n + t), s.p(u1, v0, n + t), s.p(u1, v1, n + t), s.p(u0, v1, n + t)], pic, s.K.b))
        s.box(u0 - fw, u1 + fw, v0 - fw, v1 + fw, n, n + t, P(frame), bev, skip='' if back else 'c-')
        s.K.quad_pic(s.p(u0, v0, n + t + .004), s.p(u1, v0, n + t + .004), s.p(u1, v1, n + t + .004), s.p(u0, v1, n + t + .004), pic)

    def blade(s, u, v, w, h, pic, out=.18, col='iron', round_=False, bracket='top'):
        """挑出来的竖招牌，两面都有字，带支架"""
        K = s.K
        t = .05
        f = Frame(s.p(u, v, out), s.f.C, s.f.B, mul(s.f.A, -1))       # A 朝外，B 朝上
        if round_:
            c = (w / 2, h / 2)
            g = f.at(c[0], c[1], 0)
            K.lathe(g, [(w / 2 - .02, -t), (w / 2 + .02, -t), (w / 2 + .02, t), (w / 2 - .02, t)], 20, P(col), sharp=30)
            K.disc(g.at(0, 0, t - .008), w / 2 - .02, 20, pic)
            g2 = Frame(g.o, mul(g.A, -1), g.B, mul(g.C, -1))
            K.disc(g2.at(0, 0, t - .008), w / 2 - .02, 20, pic)
        else:
            K.box(f, 0, w, 0, h, -t, t, P(col), .012)
            i = .035
            K.quad_pic(f.p(i, i, t + .004), f.p(w - i, i, t + .004), f.p(w - i, h - i, t + .004), f.p(i, h - i, t + .004), pic)
            K.quad_pic(f.p(w - i, i, -t - .004), f.p(i, i, -t - .004), f.p(i, h - i, -t - .004), f.p(w - i, h - i, -t - .004), pic)
        ys = [h + .10] if bracket == 'top' else [h * .86, h * .14]
        for y in ys:
            e = w + .06 if bracket == 'top' else 0.02
            K.bar(s.p(u, v + y, 0), s.p(u, v + y, out + e), .035, .035, P(col))
            if bracket == 'top':
                K.tube([s.p(u, v + y + .34, .0), s.p(u, v + y + .24, (out + e) * .55), s.p(u, v + y, out + e - .05)], .012, 5, P(col), caps=False)
                for x in (.16, .84):
                    e = h - .01 if not round_ else h / 2 + math.sqrt((w / 2) ** 2 - ((x - .5) * w) ** 2) - .01
                    K.bar(s.p(u, v + e, out + w * x), s.p(u, v + y, out + w * x), .016, .016, P(col))
        s.box(u - .06, u + .06, v + ys[0] - .1, v + ys[0] + .42 if bracket == 'top' else v + ys[0] + .1, 0, .025, P(col), 0)


# ------------------------------------------------------------------ 屋面
ROOF_EDGE = {'navy': 'navy_d', 'red': 'brick_d', 'green': 'moss', 'teal': 'iron'}
ROOF_CAP = {'navy': 'navy', 'red': 'brick', 'green': 'sage', 'teal': 'iron_l'}


def R_(name):
    k = ('roof', name)
    if k not in _rc:
        _rc[k] = Strip(name, 'M_Roof')
    return _rc[k]


_rc = {}


def tiles(K, reg, a, nin, ze, slope, col, t=.036, first=.05):
    """一块屋面：reg 平面凸多边形，a 檐口线上一点，nin 指向屋脊的单位平面方向，ze 檐口标高"""
    m, em = R_(col), P(ROOF_EDGE[col])
    c = COURSE * math.cos(math.atan(slope))
    D = lambda q: (q[0] - a[0]) * nin[0] + (q[1] - a[1]) * nin[1]
    S = lambda q: -(q[0] - a[0]) * nin[1] + (q[1] - a[1]) * nin[0]
    dm = max(D(q) for q in reg)
    k0 = max(0, int(math.floor(min(D(q) for q in reg) / c + 1e-6)))
    for k in range(k0, int(math.ceil(dm / c - 1e-6))):
        lo, hi = k * c, (k + 1) * c
        p = clip(reg, -nin[0], -nin[1], a[0] * nin[0] + a[1] * nin[1] + lo)
        if len(p) > 2:
            p = clip(p, nin[0], nin[1], -(a[0] * nin[0] + a[1] * nin[1] + hi))
        if len(p) < 3 or abs(area2(p)) < 1e-5:
            continue
        pts, uv = [], []
        for q in p:
            fr = (D(q) - lo) / c
            pts.append((q[0], q[1], ze + slope * D(q) + t * (1 - fr)))
            uv.append((S(q) / m.wm, m.v0 + (m.v1 - m.v0) * ((k % ROOF_ROWS) + min(.985, max(.015, fr))) / ROOF_ROWS))
        if newell(pts)[2] < 0:
            pts, uv = pts[::-1], uv[::-1]
        K.face(pts, m, uv=uv)
        low = [q for q in p if D(q) - lo < 1e-5]                # 瓦口的小立面
        if len(low) >= 2:
            low.sort(key=S)
            q0, q1 = low[0], low[-1]
            h0 = first if k == 0 else 0.
            zb = ze + slope * lo
            pts = [(q1[0], q1[1], zb - h0), (q0[0], q0[1], zb - h0), (q0[0], q0[1], zb + t), (q1[0], q1[1], zb + t)]
            o = newell(pts)
            K.face(pts if o[0] * nin[0] + o[1] * nin[1] < 0 else pts[::-1], em)


def offset_edges(poly, ds):
    """逆时针多边形，每条边各自外移 ds[i]"""
    n, out = len(poly), []
    L = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        e = unit((b[0] - a[0], b[1] - a[1]))
        nn = (e[1], -e[0])
        L.append((nn[0], nn[1], nn[0] * a[0] + nn[1] * a[1] + ds[i]))
    for i in range(n):
        a1, b1, c1 = L[i - 1]
        a2, b2, c2 = L[i]
        det = a1 * b2 - a2 * b1
        out.append(((c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det))
    return out


def roof(K, foot, z, slope, col, over=.55, rake=.35, gables=(), trim='white', gutter=True, cap=True, th=.10, soff='cream'):
    """坡屋顶。foot 逆时针轮廓，z 是墙顶标高（绝对），gables 里的边是山墙。返回 (檐口多边形, 各坡区域, 脊线)"""
    n = len(foot)
    ds = [rake if i in gables else over for i in range(n)]
    eav = offset_edges(foot, ds)
    ze = z - slope * over
    E = []
    for i in range(n):
        a, b = eav[i], eav[(i + 1) % n]
        e = unit((b[0] - a[0], b[1] - a[1]))
        E.append((a, (-e[1], e[0])))
    regs, S = [], [i for i in range(n) if i not in gables]
    dist = lambda i, q: (q[0] - E[i][0][0]) * E[i][1][0] + (q[1] - E[i][0][1]) * E[i][1][1]
    for i in S:
        p = list(eav)
        for j in S:
            if j == i:
                continue
            (a, u), (b, v) = E[i], E[j]                       # d_i - d_j <= 0
            p = clip(p, u[0] - v[0], u[1] - v[1], -(a[0] * u[0] + a[1] * u[1]) + (b[0] * v[0] + b[1] * v[1]))
            if len(p) < 3:
                break
        if len(p) >= 3:
            regs.append((i, p))
    lines = []
    for i, p in regs:
        a, u = E[i]
        tiles(K, p, a, u, ze, slope, col)
        rem = p                                                # 挑檐底面
        for e in range(n):
            if len(rem) < 3:
                break
            b, v = E[e]
            c0 = b[0] * v[0] + b[1] * v[1] + ds[e]
            q = clip(rem, v[0], v[1], -c0)
            rem = clip(rem, -v[0], -v[1], c0)
            if len(q) >= 3 and abs(area2(q)) > 1e-4:
                pts = [(w[0], w[1], ze + slope * dist(i, w) - th) for w in q]
                K.face(pts[::-1] if newell(pts)[2] > 0 else pts, P(soff))
        for k in range(len(p)):                                # 脊线
            q, r = p[k], p[(k + 1) % len(p)]
            if all(any(abs(dist(i, w) - dist(j, w)) < 1e-4 for j in S if j != i) for w in (q, r)) and math.hypot(q[0] - r[0], q[1] - r[1]) > .05:
                key = tuple(sorted([(round(q[0], 3), round(q[1], 3)), (round(r[0], 3), round(r[1], 3))]))
                if key not in lines:
                    lines.append(key)
    if cap:
        zz = lambda q: ze + slope * min(dist(j, q) for j in S)
        for q, r in lines:
            a, b = (q[0], q[1], zz(q) + .045), (r[0], r[1], zz(r) + .045)
            K.tube([a, b], .095, 6, P(ROOF_CAP[col]))
    for i in range(n):
        a, b = eav[i], eav[(i + 1) % n]
        e = unit((b[0] - a[0], b[1] - a[1]))
        o = (e[1], -e[0])
        if i in gables:                                        # 封檐板沿坡走
            for j, p in regs:
                on = [q for q in p if abs(dist(i, q)) < 1e-4]
                if len(on) >= 2:
                    on.sort(key=lambda q: dist(j, q))
                    q, r = on[0], on[-1]
                    za, zb = ze + slope * dist(j, q), ze + slope * dist(j, r)
                    d = .03
                    A, B = (q[0] + o[0] * d, q[1] + o[1] * d, za - .045), (r[0] + o[0] * d, r[1] + o[1] * d, zb - .045)
                    K.bar(A, B, .06, .19, P(trim))
        else:
            A, B = (a[0] - o[0] * .012, a[1] - o[1] * .012), (b[0] - o[0] * .012, b[1] - o[1] * .012)
            K.face([(A[0], A[1], ze - th - .05), (B[0], B[1], ze - th - .05), (B[0], B[1], ze + .01), (A[0], A[1], ze + .01)], P(trim))
            if gutter:
                gutters(K, a, b, o, ze - .03, trim)
    return eav, regs, ze


def gutters(K, a, b, o, z, col='white'):
    """半圆檐沟"""
    q = [(.0, 0.), (.012, -.055), (.055, -.088), (.105, -.07), (.128, 0.)]
    m = P(col)
    for (n0, z0), (n1, z1) in zip(q[:-1], q[1:]):
        K.face([(a[0] + o[0] * n0, a[1] + o[1] * n0, z + z0), (a[0] + o[0] * n1, a[1] + o[1] * n1, z + z1), (b[0] + o[0] * n1, b[1] + o[1] * n1, z + z1), (b[0] + o[0] * n0, b[1] + o[1] * n0, z + z0)], m)
    K.face([(a[0] + o[0] * .0, a[1] + o[1] * .0, z - .025), (a[0] + o[0] * .125, a[1] + o[1] * .125, z - .025), (b[0] + o[0] * .125, b[1] + o[1] * .125, z - .025), (b[0] + o[0] * .0, b[1] + o[1] * .0, z - .025)], P('dgray'))
    for p, s in ((a, 1), (b, -1)):
        pts = [(p[0] + o[0] * n0, p[1] + o[1] * n0, z + z0) for n0, z0 in q]
        K.face(pts if s < 0 else pts[::-1], m)


def frustum(K, lo, zlo, hi, zhi, col, rows=5, t=.03):
    """孟莎顶的陡坡：上下两圈多边形之间一层层铺鳞瓦"""
    m, em, n = R_(col), P(ROOF_EDGE[col]), len(lo)
    for i in range(n):
        j = (i + 1) % n
        e = unit((lo[j][0] - lo[i][0], lo[j][1] - lo[i][1]))
        o = (e[1], -e[0])
        for k in range(rows):
            f0, f1 = k / rows, (k + 1) / rows
            A, B, C, D = lerp(lo[i], hi[i], f0), lerp(lo[j], hi[j], f0), lerp(lo[j], hi[j], f1), lerp(lo[i], hi[i], f1)
            z0, z1 = zlo + (zhi - zlo) * f0, zlo + (zhi - zlo) * f1
            q = [(A[0] + o[0] * t, A[1] + o[1] * t, z0), (B[0] + o[0] * t, B[1] + o[1] * t, z0), (*C, z1), (*D, z1)]
            S = [(p[0] - lo[i][0]) * e[0] + (p[1] - lo[i][1]) * e[1] for p in q]
            v = lambda f: m.v0 + (m.v1 - m.v0) * ((k % ROOF_ROWS) + f) / ROOF_ROWS
            K.face(q, m, uv=[(S[0] / m.wm, v(.015)), (S[1] / m.wm, v(.015)), (S[2] / m.wm, v(.985)), (S[3] / m.wm, v(.985))])
            K.face([(*A, z0), (*B, z0), q[1], q[0]][::-1], em)
        a, b = (*lerp(lo[i], hi[i], -.01), zlo + .03), (*hi[i], zhi + .02)
        K.tube([a, b], .06, 5, P(ROOF_CAP[col]))


def dormer(K, F, u, v, n, w, h, back, col='teal', trim='white', i=0, round_=False, rise=.62, blank=False, wall=None):
    """老虎窗：立在屋面上的小山墙。u 中心，v 底，n 正面所在平面，back 往里伸多深"""
    a, m = w / 2, P(trim)
    wm = wall or m
    F.box(u - a, u + a, v, v + h, n - back, n, wm, 0, skip='c- b- b+')
    y, top, o = v + h, v + h + a * rise, .14
    K.face([F.p(u - a, y, n), F.p(u + a, y, n), F.p(u, top, n)], wm, uv=[wm.st(0, h), wm.st(w, h), wm.st(a, h + a * rise)] if isinstance(wm, Strip) else None)
    gw, gh, y0 = w - .36, h - .20, v + .15
    keep = K.b
    K.b = round((u * 7.13 + v * 3.7 + F.a[0] * .37) % 1, 3)
    if blank:
        pass
    elif round_:
        g = Frame(F.p(u, v + h * .58, n), F.f.A, F.f.B, F.f.C)
        K.disc(g, gw / 2, 14, window(i), c=.008)
        K.lathe(g, [(gw / 2 + .07, 0), (gw / 2 + .07, .05), (gw / 2 - .01, .05), (gw / 2 - .01, 0)], 14, m, sharp=30)
    else:
        K.quad_pic(F.p(u - gw / 2, y0, n + .008), F.p(u + gw / 2, y0, n + .008), F.p(u + gw / 2, y0 + gh, n + .008), F.p(u - gw / 2, y0 + gh, n + .008), window(i))
        F.rim(rect(u - gw / 2, u + gw / 2, y0, y0 + gh), .06, n, n + .05, m)
        F.box(u - .018, u + .018, y0, y0 + gh, n, n + .04, m, skip='c- b- b+')
        F.box(u - gw / 2, u + gw / 2, y0 + gh * .55, y0 + gh * .55 + .035, n, n + .04, m, skip='c- a- a+')
    if not blank:
        F.box(u - a - .03, u + a + .03, v - .02, v + .07, n - .02, n + .10, m, 0, skip='c-')
    K.b = keep
    rm = R_(col)
    L = math.hypot(a + o, (a + o) * rise)
    rows = max(1, int(round(L / COURSE)))
    f0, f1 = n + .15, n - back
    for sg in (-1, 1):                                         # 两坡
        e = lambda t, c, d: add(F.p(u + sg * (a + o) * (1 - t), y - o * rise + (a + o) * rise * t, c), (0, 0, d))
        for r in range(rows):
            t0, t1 = r / rows, (r + 1) / rows
            vv = lambda q: rm.v0 + (rm.v1 - rm.v0) * (r % ROOF_ROWS + q) / ROOF_ROWS
            q = [e(t0, f0, .085), e(t0, f1, .085), e(t1, f1, .055), e(t1, f0, .055)]
            uv = [(0, vv(.015)), ((f0 - f1) / rm.wm, vv(.015)), ((f0 - f1) / rm.wm, vv(.985)), (0, vv(.985))]
            if newell(q)[2] < 0:
                q, uv = q[::-1], uv[::-1]
            K.face(q, rm, uv=uv)
        q = [e(0, f0, -.03), e(0, f1, -.03), e(0, f1, .085), e(0, f0, .085)]
        out = mul(F.f.A, sg)
        K.face(q if dot(newell(q), out) > 0 else q[::-1], m)
        q = [e(0, f0, -.03), e(1, f0, -.03), e(1, n, -.03), e(0, n, -.03)]
        K.face(q if newell(q)[2] < 0 else q[::-1], P('cream'))
        q = [e(0, f0, -.07), e(1, f0, -.07), e(1, f0, .075), e(0, f0, .075)]
        K.face(q if dot(newell(q), F.f.C) > 0 else q[::-1], m)
    K.tube([add(F.p(u, top, f0 + .03), (0, 0, .075)), add(F.p(u, top, f1), (0, 0, .075))], .05, 5, P(ROOF_CAP[col]))


def chimney(K, x, y, z0, z1, w=.7, d=.55, pots=2, m=None):
    f = up(x, y, 0)
    K.box(f, -w / 2, w / 2, -d / 2, d / 2, z0, z1, m or W('brick'), 0, 'c- c+')
    K.box(f, -w / 2 - .06, w / 2 + .06, -d / 2 - .06, d / 2 + .06, z1, z1 + .12, P('stone'), .02, '')
    for i in range(pots):
        px = (i - (pots - 1) / 2) * .3
        K.lathe(f.at(px, 0, z1 + .12), [(.085, 0), (.075, .26), (.10, .28), (.10, .33), (.06, .33)], 8, P('coral'), smooth=False)


def apron(K, poly, w=.42, h=.035, m=None, skip=()):
    """散水：贴着墙脚的一圈石板，墙根的暗部全落在它上面"""
    K.ring(poly, [(w, G - .02), (w, G + h - .012), (w - .012, G + h), (0, G + h)], m or W('trim'), skip=skip)


def corner(K, poly, i, z0, z1, w=.24, t=.05, m=None, bev=0.):
    """墙角包边：顶点 i 两侧各贴一条"""
    m = m or P('white')
    n = len(poly)
    a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n]
    A, B = Fac(K, a, b), Fac(K, b, c)
    A.box(A.L - w, A.L + t, z0, z1, 0, t, m, bev, skip='c-')
    B.box(-t * .0, w, z0, z1, 0, t, m, bev, skip='c- a-')
