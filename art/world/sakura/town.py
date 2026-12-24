"""楼：五家店（咖啡、面包、花、照相、文具）和大道两侧、横街两侧的住宅。"""
from furnish import *
import dress
from plan import rrect, arc, sector


def sides(K, x0, x1, y0, y1, z=G):
    """矩形平面的四面：S E N W"""
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    q = [Fac(K, c[i], c[(i + 1) % 4], z) for i in range(4)]
    s = 0.
    for f in q:
        f.s0 = s
        s += f.L
    return dict(zip('SENW', q)), c


def plinth(F, h=.45, skip=(), m=None, t=.05, u0=None, u1=None):
    """墙脚石：避开门洞"""
    u, e = -t if u0 is None else u0, F.L + t if u1 is None else u1
    for a, b in sorted(skip) + [(e, None)]:
        if a - u > .05:
            F.box(u, a, 0, h, 0, t, m or W('plinth'), 0, skip='c- b-')
        u = b if b is not None else a


def band(F, v, h=.15, t=.07, m='white', u0=None, u1=None, bev=0.):
    """腰线"""
    a, b = -t if u0 is None else u0, F.L + t if u1 is None else u1
    F.box(a, b, v, v + h, 0, t, P(m), bev, skip='c-')


def house(K, name, x0, x1, y0, y1, h=(3.0, 2.8), walls=('cream', 'whitep'), roofc='navy', slope=.62, gable='S N', trim='white', over=.55, plan=None, bandc=None, chim=None, corners=True, base='plinth', apr=.42, yard=''):
    """一栋住宅。plan = {面: [(件, 参数…)…]}，v 从街区地面起算。"""
    K.hold((x0 + x1) / 2, (y0 + y1) / 2)
    K.b = rnd(name).random()
    F, foot = sides(K, x0, x1, y0, y1)
    r = rnd(name)
    lv = [0.]
    for q in h:
        lv.append(lv[-1] + q)
    top = lv[-1]
    gs = {'SENW'.index(c) for c in gable.split()}
    todo = []
    for k, items in (plan or {}).items():
        f = F[k]
        f.cuts = []
        for it in items:
            kind, a, kw = it[0], [q for q in it[1:] if not isinstance(q, dict)], next((q for q in it if isinstance(q, dict)), {})
            if kind == 'win':
                f.win(*a, **{'trim': trim, 'i': r.randrange(16), **kw})
            elif kind == 'door':
                f.door(*a, **{'trim': trim, **kw})
                f.cuts.append((a[0] - .10, a[0] + a[2] + .10))
            else:
                todo.append((f, kind, a, kw))
                f.occ.append(dress.rect_of(kind, a, kw))
    shut = next((q['shut'] for it in (plan or {}).values() for t in it for q in t if isinstance(q, dict) and q.get('shut')), 'sage')
    for i, k in enumerate('SENW'):                             # 空着的开间补窗；山墙顶上的窗已经在表里
        dress.windows(K, F[k], lv, rnd(name, 'win', k), trim, shut)
    for i, k in enumerate('SENW'):
        f = F[k]
        for j in range(len(h)):
            v0, v1 = lv[j], lv[j + 1]
            m = W(walls[min(j, len(walls) - 1)])
            if j == len(h) - 1 and i in gs:
                pk = top + slope * f.L / 2 - .03
                f.wall(v0, v1, m, poly=[(0, v0), (f.L, v0), (f.L, v1 - .02), (f.L / 2, pk), (0, v1 - .02)], rm=P(trim), lines=[])
            else:
                f.wall(v0, v1, m, rm=P(trim), lines=[])
            if j:
                band(f, v0 - .09, .16, .06, bandc or trim)
        plinth(f, .42, getattr(f, 'cuts', []), W(base))
        if i not in gs:
            f.box(-.02, f.L + .02, top - .26, top - .09, 0, .05, P(trim), 0, skip='c-')
    if corners:
        for i in range(4):
            corner(K, foot, i, .42, top - .1, .18, .045, P(trim))
    K.b = rnd(name, 'roof').random()
    roof(K, foot, G + top, slope, roofc, over=over, gables=gs, trim=trim)
    for f, kind, a, kw in todo:
        getattr(f, kind)(*a, **kw)
    dress.dress(K, F, lv, rnd(name, 'dress'), yard)
    if chim:
        chimney(K, chim[0], chim[1], G + top - .2, G + chim[2])
    apron(K, foot, apr)
    K.fard.append(dict(foot=foot, lv=lv, walls=[walls[min(j, len(walls) - 1)] for j in range(len(h))], roof=roofc, slope=slope, gables=gs, over=over))
    K.solids.append(('poly', foot, 0, G + top + 1.5))
    K.b = 0.
    K.hold()
    return F, foot


# ------------------------------------------------------------------ 店铺共用
def doorleaf(K, F, name, hinge, w, h, sg, n=-.10, col='cafe', pan='cafe_l', gy=.80, knob='brass', v=.035, bars=1):
    """一扇能开的门：A_ 对象，原点在铰链，向里开。sg=+1 时门扇向右伸"""
    K.begin(name, F.p(hinge, 0, n))
    B, B2 = P(col), P(pan)

    def bx(t0, t1, v0, v1, n0, n1, m, bev=0., skip=''):
        a, b = sorted((hinge + sg * t0, hinge + sg * t1))
        F.box(a, b, v0, v1, n + n0, n + n1, m, bev, skip=skip)
    s, t = .095, .022
    bx(.008, .008 + s, v, h, -t, t, B)
    bx(w - s, w - .006, v, h, -t, t, B)
    bx(.008 + s, w - s, v, v + .20, -t, t, B, 0, 'a- a+')
    bx(.008 + s, w - s, gy - .045, gy + .045, -t, t, B, 0, 'a- a+')
    bx(.008 + s, w - s, h - .11, h, -t, t, B, 0, 'a- a+')
    bx(.008 + s, w - s, v + .20, gy - .045, -.010, .010, B2, 0, 'a- a+ b- b+')
    bx(.008 + s + .06, w - s - .06, v + .28, gy - .12, .010, .020, B, 0, 'c-')
    g = One('M_Glass')
    u0, u1 = sorted((hinge + sg * (.008 + s), hinge + sg * (w - s)))
    y0, y1 = gy + .045, h - .11
    K.face([F.p(u0, y0, n + .004), F.p(u1, y0, n + .004), F.p(u1, y1, n + .004), F.p(u0, y1, n + .004)], g)
    K.face([F.p(u1, y0, n - .004), F.p(u0, y0, n - .004), F.p(u0, y1, n - .004), F.p(u1, y1, n - .004)], g)
    for i in range(1, bars + 1):
        y = y0 + (y1 - y0) * i / (bars + 1)
        bx(.008 + s, w - s, y - .014, y + .014, -.014, .014, B, 0, 'a- a+')
    bx(.03, w - .03, v + .01, v + .15, t, t + .008, P(knob), 0, 'c-')
    for q in (1, -1):
        a = hinge + sg * (w - .05)
        K.tube([F.p(a, .90, n + q * t), F.p(a, .90, n + q * .065), F.p(a, 1.32, n + q * .065), F.p(a, 1.32, n + q * t)], .013, 6, P(knob), caps=False)
    K.end()
    K.movers.append(dict(object=name, kind='turn', axis=[0, 1, 0], amount=-82 if sg > 0 else 82, seconds=.9, on='near'))


def floorrows(K, x0, x1, y0, y1, z, m, cuts=(), along='x', s0=0.):
    """一行一行的地板；cuts = [(a,b,c)] 保留 a*x+b*y+c<=0"""
    h = m.hm
    lo, hi = (y0, y1) if along == 'x' else (x0, x1)
    n = int(math.ceil((hi - lo) / h - 1e-6))
    for i in range(n):
        a, b = lo + h * i, min(hi, lo + h * (i + 1))
        p = rect(x0, x1, a, b) if along == 'x' else rect(a, b, y0, y1)
        for c in cuts:
            p = clip(p, *c)
        if len(p) < 3:
            continue
        S = (lambda q: q[0]) if along == 'x' else (lambda q: q[1])
        T = (lambda q: q[1] - a) if along == 'x' else (lambda q: q[0] - a)
        K.face([(*q, z) for q in p], m, uv=[m.st(S(q) + s0 + i * 3.7, T(q)) for q in p])


def dentils(F, u0, u1, v0, v1, n0, n1, m, step=.42, w=.14):
    k = max(1, int((u1 - u0) / step))
    for i in range(k + 1):
        u = u0 + (u1 - u0) * i / k
        F.box(u - w / 2, u + w / 2, v0, v1, n0, n1, m, 0, skip='c- b+')


def cornice(K, poly, prof, m, skip=()):
    K.ring(poly, [(o, G + v) for o, v in prof], m, skip=skip)


def signboard(F, u0, u1, v, h, n, pic, frame='brass', lights=3, col='iron'):
    F.K.b = .5
    F.board(u0, u1, v, v + h, n, pic, frame, .05, .010, .035)
    F.K.b = 0.
    for i in range(lights):
        F.gooseneck(u0 + (u1 - u0) * (i + .5) / lights, v + h + .13, .50, col, rng=5 if i == lights // 2 else 0)


# ------------------------------------------------------------------ 三点咖啡
def cafe(K):
    K.hold(-17, -63)
    q = [(-23.4, -69.6), (-13.6, -69.6), (-10.6, -66.6), (-10.6, -57.2), (-23.4, -57.2)]
    F = [Fac(K, q[i], q[(i + 1) % 5]) for i in range(5)]
    S, C, E, N, B = F
    gr, gd, gl, cr = P('cafe'), P('cafe_d'), P('cafe_l'), W('cream')
    g, t = 3.60, 6.35
    warm = Tint('in_warm')
    # 底层：三面深绿木门面
    for f, us in ((S, (5.75, 9.30)), (E, (.50, 4.10)), (E, (4.75, 8.35))):
        f.win(us[0], .80, us[1] - us[0], 1.94, trim='cafe', nx=4, depth=.12, case=0, sill=False, glass=True, upper=2.22, fw=.06, bar=.04)
    for u in (.36, 3.31):
        C.win(u, .80, .57, 1.94, trim='cafe', nx=1, depth=.12, case=0, sill=False, glass=True, upper=2.22, fw=.05, bar=.04)
    dh = C.hole(1.17, 3.073, 0., 2.74)
    S.win(.9, 1.05, 1.5, 1.45, i=11, trim='cafe', nx=2, sill=True)
    S.win(3.2, 1.05, 1.5, 1.45, i=2, trim='cafe', nx=2, sill=True)
    for f in (S, C, E):
        f.wall(0, g, gr, rm=lit('cafe_l'), back=(.20, warm), lines=[])
    N.win(1.3, 1.05, 1.5, 1.4, i=6, trim='cafe')
    N.win(4.0, 1.05, 1.5, 1.4, i=9, trim='cafe')
    N.door(9.6, .16, .95, 2.15, leafc='cafe', glass=.42, hood=True, number=False)
    B.win(2.0, 1.2, 1.2, 1.1, i=4)
    B.win(8.2, 1.2, 1.2, 1.1, i=13)
    for f in (N, B):
        f.wall(0, g, cr, rm=P('white'), lines=[])
    plinth(N, .42, [(9.5, 10.65)])
    plinth(B, .42)
    for f, us in ((S, [(5.60, 9.45)]), (E, [(.35, 4.25), (4.60, 8.50)])):   # 窗下镶板
        for a, b in us:
            f.box(a, b, .13, .72, 0, .035, W('panel'), 0, skip='c-', zr=(G + .13, G + .72))
            f.box(a - .02, b + .02, .72, .79, 0, .10, gr, .012, skip='c-')
    for a, b in ((.28, 1.0), (3.24, 3.96)):
        C.box(a, b, .13, .72, 0, .035, W('panel'), 0, skip='c-', zr=(G + .13, G + .72))
        C.box(a, b, .72, .79, 0, .09, gr, .012, skip='c-')
    for f, cuts in ((S, []), (C, [(1.10, 3.14)]), (E, [])):
        plinth(f, .13, cuts, gd, .06)
    for f, us in ((S, (.14, 5.42, 9.64)), (C, (.16, 1.06, 3.18, 4.08)), (E, (.16, 4.42, 8.68, 9.26))):   # 壁柱
        for u in us:
            w = .085 if f is C and u in (1.06, 3.18) else .125
            f.box(u - w, u + w, .13, 2.86, 0, .085, gr, .012, skip='c- b- b+')
            f.box(u - w - .03, u + w + .03, 0, .30, 0, .115, gd, .010, skip='c- b-')
            f.box(u - w - .025, u + w + .025, 2.70, 2.86, 0, .12, gd, 0, skip='c-')
            f.box(u - w + .035, u + w - .035, .42, 2.58, .085, .097, gl, 0, skip='c-')
    fas = [(0, 2.86), (.14, 2.86), (.14, 3.40), (.19, 3.43), (.19, 3.49), (.27, 3.55), (.27, 3.62), (0, 3.70)]
    K.ring(q, [(o, G + v) for o, v in fas[:3]], gd, skip=(3, 4))
    K.ring(q, [(o, G + v) for o, v in fas[2:]], P('cream'), skip=(3, 4))
    for f, a in ((N, 0), (B, 0)):
        band(f, 3.52, .16, .07, 'white', 0., f.L)
    signboard(E, 2.25, 6.55, 2.93, .47, .14, sign('sg_cafe'), 'brass', 3)
    signboard(S, 5.55, 9.55, 2.95, .4375, .14, sign('sg_cafe'), 'brass', 3)
    for u in (.75, 3.49):
        C.gooseneck(u, 3.20, .46)
    E.awning(.32, 4.28, 2.84, .42, 1.0, ('cafe', 'cream'))
    E.awning(4.57, 8.53, 2.84, .42, 1.0, ('cafe', 'cream'))
    S.awning(5.57, 9.48, 2.84, .42, 1.0, ('cafe', 'cream'))
    # 门
    C.rim(dh, -.055, -.16, -.06, gd, sides=False)
    C.box(1.225, 3.018, 2.32, 2.41, -.16, -.05, gd, 0, skip='a- a+')
    K.face([C.p(1.22, 2.41, -.11), C.p(3.02, 2.41, -.11), C.p(3.02, 2.69, -.11), C.p(1.22, 2.69, -.11)], One('M_Glass'))
    for i in (1, 2):
        u = 1.225 + 1.793 * i / 3
        C.box(u - .018, u + .018, 2.41, 2.69, -.14, -.08, gd, 0, skip='b- b+')
    doorleaf(K, C, 'A_cafe_door_l', 1.226, .892, 2.315, 1)
    doorleaf(K, C, 'A_cafe_door_r', 3.017, .892, 2.315, -1)
    C.box(1.10, 3.14, -.02, .028, -.22, .10, P('stone_d'), .008, skip='b-')
    C.box(1.45, 2.79, 0, .018, .25, .95, P('walnut'), .006, skip='b-')
    C.walllamp(1.06, 1.98, 5)
    C.walllamp(3.18, 1.98, 5)
    K.b = .5
    S.board(4.78, 5.22, 1.12, 1.12 + .44 * 1.333, .0, sign('mn_cafe'), 'cafe_d', .05, .006, .03)
    K.b = 0.
    # 室内
    indoor(True)
    z0, zc = G + .02, G + 3.30
    cut = [(1, -1, -55.72)]
    floorrows(K, -18., -10.8, -69.4, -58.0, z0, W('plank'), cut)
    p = clip(rect(-18., -10.8, -69.4, -58.0), *cut[0])
    K.face([(*v, zc) for v in p[::-1]], Tint('in_warm'))
    K.b = .5
    wallin(K, (-18., -69.4), (-18., -58.0), z0, zc, sign('bd_cafe'))
    K.b = 0.
    wallin(K, (-18., -58.0), (-10.8, -58.0), z0, zc, Tint('in_warm'))
    fr = Frame((-18., -58.0, G), (1., 0., 0.), (0., 0., 1.), (0., -1., 0.))
    K.box(fr, 0, 7.2, .02, 1.1, 0, .03, W('panel'), 0, 'c- a- a+')
    for i, k in enumerate(('po0', 'po2', 'ph3', 'ph7')):
        a = .9 + i * 1.6
        K.box(fr, a - .04, a + .94, 1.45, 2.85, 0, .025, P('walnut'), 0, 'c-') if i < 2 else K.box(fr, a - .04, a + .68, 1.6, 2.58, 0, .025, P('walnut'), 0, 'c-')
        w, h_ = (.90, 1.26) if i < 2 else (.64, .80)
        y = 1.52 if i < 2 else 1.69
        K.quad_pic(fr.p(a, y, .03), fr.p(a + w, y, .03), fr.p(a + w, y + h_, .03), fr.p(a, y + h_, .03), sign(k))
    counter(K, -16.35, -15.70, -66.3, -60.6, z0, 1.05, W('panel'), 'stone_l')
    espresso(K, -16.0, -64.9, z0 + 1.05, 90)
    K.box(Frame((0, 0, 0)), -16.25, -15.80, -62.9, -61.3, z0 + 1.05, z0 + 1.10, P('oak'), 0, 'c-')
    for i in range(5):
        g_ = up(-16.02, -62.7 + i * .30, z0 + 1.10)
        [croissant, lambda k, f: bun(k, f, .07, .07, 'choco', 'berry'), lambda k, f: bun(k, f, .08, .09, 'icing', 'berry'), croissant, lambda k, f: bun(k, f, .07, .06, 'bread_l', 'icing')][i](K, g_)
    for y in (-65.8, -64.5, -63.2, -61.9):
        stool(K, -15.15, y, z0)
    for i, (x, y) in enumerate(((-11.75, -64.6), (-11.75, -62.0), (-11.75, -59.4))):
        table(K, x, y, z0, .34, .73, 'oak', 'iron')
        cupset(K, x + .1, y + .08, z0 + .73, .1)
        chair(K, x, y - .62, z0, 0)
        chair(K, x, y + .62, z0, 180)
        pendant(K, x, y, zc, z0 + 2.05, 'cafe_l')
    table(K, -15.6, -68.5, z0, .34, .73, 'oak', 'iron')
    chair(K, -16.25, -68.5, z0, 90)
    chair(K, -14.95, -68.5, z0, 270)
    pendant(K, -15.6, -68.5, zc, z0 + 2.05, 'cafe_l')
    for y in (-65.6, -63.5, -61.4):
        pendant(K, -16.0, y, zc, z0 + 2.2, 'brass', .15)
    K.lamp((-14.5, -63.5, G + 2.6), '#FFD9A0', 8, 'indoor')
    indoor(False)
    # 二层
    for f, us in ((E, (.95, 4.10, 7.25)), (S, (1.2, 4.3, 7.4))):
        for j, u in enumerate(us):
            f.win(u, 4.30, 1.15, 1.45, i=(3, 8, 12, 5, 0, 7)[j + (3 if f is S else 0)], trim='white', nx=2, ny=1, hood='flat', shut='cafe_l', box=('fl_pink', 'fl_mix', 'fl_warm')[j], upper=5.36)
    C.win(1.42, 3.86, 1.40, 2.16, i=14, trim='white', nx=2, arch=.45, sill=False, case=.10)
    for u in (1.4, 5.0, 9.2):
        N.win(u, 4.3, 1.2, 1.35, i=int(u * 3) % 16, trim='white', nx=2)
    for u in (2.2, 7.6):
        B.win(u, 4.3, 1.2, 1.35, i=int(u * 5) % 16, trim='white', nx=2)
    for f in F:
        f.wall(g, t, cr, rm=P('white'), lines=[])
    for i in range(5):
        corner(K, q, i, 3.70, 6.2, .20, .04, P('stone_l'))
    C.balcony(.86, 3.38, 3.78, .66, rail='iron', col='cafe_d', slab='cream', pots=0, h=.86, brk=False)
    C.flowerbox(.98, 3.26, 4.02, 'fl_pink', 'cafe_d', n0=.64, d=.20, h=.18)
    prof = [(0, 6.14), (.05, 6.14), (.05, 6.28), (.15, 6.34), (.15, 6.44), (.32, 6.52), (.32, 6.64), (.24, 6.66)]
    cornice(K, q, prof, P('white'))
    for f in (S, C, E):
        dentils(f, .3, f.L - .3, 6.30, 6.43, .05, .25, P('white'))
    lo, hi = offset_poly(q, .24), offset_poly(q, -1.05)
    frustum(K, lo, G + 6.62, hi, G + 8.80, 'teal', rows=6)
    K.prism(Frame((0, 0, 0)), hi, 0, G + 8.79, P('slate'), side=False)
    K.ring(hi, [(.05, G + 8.74), (.09, G + 8.80), (.09, G + 8.92), (-.10, G + 8.92), (-.10, G + 8.78)], P('cafe_d'))
    for f in (S, E):                                           # 檐上铁花
        L = f.L - 2.6 if f is S else f.L - 2.6
        n = max(1, int(L / 2))
        a0 = 1.6 if f is S else 1.0
        pic = leaf('rail')
        for i in range(n):
            a, b = a0 + L * i / n, a0 + L * (i + 1) / n
            K.face([f.p(a, 8.90, -1.02), f.p(b, 8.90, -1.02), f.p(b, 9.26, -1.02), f.p(a, 9.26, -1.02)], pic)
    for f, us in ((E, (2.45, 6.95)), (S, (2.4, 6.9))):
        for j, u in enumerate(us):
            dormer(K, f, u, 6.78, .02, 1.42, 1.18, 1.25, 'teal', 'white', i=1 + j * 4)
    dormer(K, C, 2.1215, 6.24, .10, 3.50, 1.02, 2.7, 'teal', 'white', blank=True, wall=cr, rise=.76)   # 街角山墙和三点钟
    K.b = .5
    c = Frame(C.p(2.1215, 7.52, .10), C.f.A, C.f.B, C.f.C)
    K.lathe(c, [(.84, 0), (.84, .09), (.78, .12), (.74, .06)], 28, P('cafe_d'), sharp=40)
    K.disc(c, .75, 28, sign('cl_3am'), c=.055)
    K.b = 0.
    C.lamp(2.12, 7.4, .8, color='#FFE2B4', rng=7, kind='neon')
    C.gooseneck(2.1215, 8.44, .52)
    # 杂件
    N.pipe(.35, 0, 6.1, elbow=.30)
    B.pipe(.35, 0, 6.1, elbow=.30)
    B.pipe(11.9, 0, 6.1, elbow=.30)
    B.ac(5.0, 3.95)
    B.ac(10.2, 1.2)
    N.ac(7.3, 3.95)
    N.meter(11.2, 1.1)
    B.vent(6.2, 2.4)
    B.box(5.6, 6.1, 1.3, 2.0, 0, .28, P('steel'), .02)       # 厨房排烟
    K.tube([B.p(5.85, 2.0, .16), B.p(5.85, 6.0, .16), B.p(5.85, 7.1, .42), B.p(5.85, 9.0, .30)], .11, 8, P('steel'))
    lattice(K, N, 6.0, 8.8, .5, 3.1)
    tank(K, -20.4, -60.2, G + 8.79)
    roofvent(K, -19.4, -66.9, G + 8.79, 1)
    roofvent(K, -17.6, -66.0, G + 8.79, 0)
    roofvent(K, -21.2, -63.6, G + 8.79, 2)
    chimney(K, -15.2, -59.4, G + 7.0, G + 9.6, .62, .5, 2)
    dress.dress(K, dict(N=N, W=B), [0, g, t], rnd('cafe', 'dress'))
    apron(K, q, .42, skip=())
    K.solids.append(('poly', q[:2] + [C.p(1.20, 0, 0)[:2], C.p(1.20, 0, -.75)[:2], C.p(3.04, 0, -.75)[:2], C.p(3.04, 0, 0)[:2]] + q[2:], 0, G + 8.8))
    K.fard.append(dict(foot=q, lv=[0, 3.6, 6.35], walls=['@cafe', 'cream'], mansard=(lo, 6.62, hi, 8.80), roof='teal'))
    C.prop('a_board', .1, 0, 1.15, turn=12)
    for u, k in ((.62, 'rose'), (3.62, 'rose')):
        p = C.p(u, 0, .34)
        pot(K, p[0], p[1], G + .03, 1.15, 'cafe_l', k, .8, .75)
    K.hold()


def cafe_terrace(K):
    """咖啡店北边的露天座：木地面、阳伞、灯串、花箱"""
    K.hold(-17, -52)
    x0, x1, y0, y1 = -22.9, -11.0, -56.5, -47.7
    K.r = 1.
    floorrows(K, x0, x1, y0, y1, G, W('deck'), along='x')
    K.r = -1.
    for a, b, c, d in ((x0 - .12, x1 + .12, y0 - .12, y0), (x0 - .12, x1 + .12, y1, y1 + .12), (x0 - .12, x0, y0, y1), (x1, x1 + .12, y0, y1)):
        K.box(Frame((0, 0, 0)), a, b, c, d, G - .03, G + .012, P('walnut'), 0, 'c-')
    P_ = [(-22.6, -56.1), (-11.3, -56.1), (-22.6, -48.1), (-11.3, -48.1), (-17., -48.1)]
    for x, y in P_:                                            # 灯柱
        f = up(x, y)
        K.box(f, -.05, .05, -.05, .05, 0, 3.05, P('cafe'), .012, 'c-')
        K.box(f, -.17, .17, -.17, .17, 0, .34, P('cafe_d'), .02, 'c-')
        K.lathe(f, [(.05, 3.05), (.07, 3.10), (0, 3.18)], 6, P('brass'))
        for d in (0, 60, 120):
            K.card((x, y, G + .30), (math.cos(math.radians(d)) * .3, math.sin(math.radians(d)) * .3, 0), .36, leaf('ivy_a' if d else 'daisy'), g=(0, .2))
        K.solids.append(('poly', rect(x - .17, x + .17, y - .17, y + .17), 0, G + 3))
    wires = [((-22.6, -56.1), (-11.3, -48.1)), ((-22.6, -48.1), (-11.3, -56.1)), ((-22.6, -48.1), (-17., -48.1)), ((-17., -48.1), (-11.3, -48.1))]
    for a, b in wires:
        bulbline(K, (*a, G + 3.02), (*b, G + 3.02), .40 if math.dist(a, b) < 8 else .62)
        K.lamp((*lerp(a, b, .5), G + 2.5), '#FFD9A0', 6, 'lantern')
    r = rnd('terrace')
    for i, (x, y, id) in enumerate(((-20.6, -54.2, 'parasol_set'), (-16.6, -54.4, 'parasol_set'), (-12.9, -53.9, 'parasol_set'), (-20.4, -50.0, 'cafe_set'), (-15.6, -50.3, 'parasol_set'), (-12.6, -50.2, 'cafe_set'))):
        K.prop(id, x, y, r.choice([0, 20, 45, 70]))
    for x in (-21.6, -20.2, -18.8, -15.2, -13.8, -12.5):       # 临路花箱，中间留门
        K.prop('planter', x, -47.3, 0)
    for y in (-55.6, -54.2, -48.7):
        K.prop('planter', -10.75, y, 90)
    f = Fac(K, (-10.86, -50.65), (-10.86, -49.55))             # 入口旁的立牌
    f.box(.06, .11, 0, 1.55, -.03, .03, P('cafe_d'), .008, skip='b-')
    f.box(1.0, 1.05, 0, 1.55, -.03, .03, P('cafe_d'), .008, skip='b-')
    K.b = .5
    f.board(.14, .97, 1.10, 1.10 + .83 / 3, -.02, sign('terrace'), 'cafe_d', .04, .006, .03, back=True)
    K.b = 0.
    hedge_row(K, (-23.5, -56.6), (-23.5, -47.6), .7, 1.15)
    K.hold()


# ------------------------------------------------------------------ 麦田面包房
def bay(K, F, u0, u1, v0, v1, out, col, seed, roofc='red'):
    """凸出来的橱窗：下面木箱，三面玻璃，里面两层面包，顶上小瓦檐"""
    m, g = P(col), One('M_Glass')
    F.box(u0, u1, .12, v0, 0, out, m, 0, skip='c- b-')
    F.box(u0 - .03, u1 + .03, 0, .14, 0, out + .03, P('wood_d'), .008, skip='c- b-')
    n = max(2, int(round((u1 - u0) / .95)))
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n + .07, u0 + (u1 - u0) * (i + 1) / n - .07
        F.box(a, b, .24, v0 - .12, out, out + .018, P('wheat_l'), .008, skip='c-')
    F.box(u0 - .05, u1 + .05, v0 - .06, v0 + .02, -.62, out + .06, P('wood_l'), .01, skip='')
    for u in np.linspace(u0 + .035, u1 - .035, n + 1):
        F.box(u - .035, u + .035, v0 + .02, v1, out - .07, out, m, 0, skip='b- b+')
    for u in (u0 + .035, u1 - .035):
        F.box(u - .035, u + .035, v0 + .02, v1, -.02, .05, lit(col), 0, skip='b- b+ c-')
    F.box(u0, u1, v1 - .10, v1 + .12, out - .07, out, m, 0, skip='b-')
    for u, s in ((u0, -1), (u1, 1)):
        a, b = sorted((u, u - s * .07))
        F.box(a, b, v1 - .10, v1 + .12, 0, out - .07, m, 0, skip='c- c+')
    F.box(u0, u1, 2.06, 2.10, out - .055, out - .015, m, 0, skip='a- a+')
    K.face([F.p(u0, v0, out - .03), F.p(u1, v0, out - .03), F.p(u1, v1, out - .03), F.p(u0, v1, out - .03)], g)
    K.face([F.p(u0 + .01, v0, 0), F.p(u0 + .01, v0, out), F.p(u0 + .01, v1, out), F.p(u0 + .01, v1, 0)], g)
    K.face([F.p(u1 - .01, v0, out), F.p(u1 - .01, v0, 0), F.p(u1 - .01, v1, 0), F.p(u1 - .01, v1, out)], g)
    o = .16                                                    # 小瓦檐
    rm, em = R_(roofc), P(ROOF_EDGE[roofc])
    a, b, y0, y1 = u0 - o, u1 + o, v1 + .10, v1 + .50
    q = [F.p(a, y0, out + o), F.p(b, y0, out + o), F.p(b - .3, y1, 0), F.p(a + .3, y1, 0)]
    vv = lambda k: rm.v0 + (rm.v1 - rm.v0) * k
    L = (b - a) / rm.wm
    for i in range(2):
        k0, k1 = i / 2, (i + 1) / 2
        A, B_, C_, D = lerp(q[0], q[3], k0), lerp(q[1], q[2], k0), lerp(q[1], q[2], k1), lerp(q[0], q[3], k1)
        A, B_ = add(A, (0, 0, .025)), add(B_, (0, 0, .025))
        K.face([A, B_, C_, D], rm, uv=[(0, vv(.01 + .25 * i)), (L, vv(.01 + .25 * i)), (L, vv(.24 + .25 * i)), (0, vv(.24 + .25 * i))])
        K.face([sub(A, (0, 0, .03)), sub(B_, (0, 0, .03)), B_, A], em)
    for s, e, h_ in ((q[0], q[3], F.p(a + .3, y0, 0)), (q[1], q[2], F.p(b - .3, y0, 0))):
        p = [s, h_, e]
        o_ = mul(F.f.A, -1 if s is q[0] else 1)
        K.face(p if dot(newell(p), o_) > 0 else p[::-1], rm, uv=[(0, vv(.02)), (.1, vv(.02)), (.05, vv(.4))])
    K.face([F.p(a, y0, 0), F.p(b, y0, 0), F.p(b, y0, out + o), F.p(a, y0, out + o)], P('cream'))
    indoor(True)
    F.box(u0 + .05, u1 - .05, 1.42, 1.45, -.50, out - .14, P('oak'), 0, skip='')    # 上层搁板
    breads(K, F, u0 + .1, u1 - .1, v0 + .02, .10, (seed, 0))
    breads(K, F, u0 + .1, u1 - .1, 1.45, .06, (seed, 1))
    indoor(False)
    F.shine(u0 + .07, u1 - .07, v0 + .02, v1 - .10, out - .024)


def bakery(K):
    K.hold(-15, 62)
    x0, x1, y0, y1 = -20.2, -10.6, 56.4, 68.8
    F, foot = sides(K, x0, x1, y0, y1)
    E, S, N, B = F['E'], F['S'], F['N'], F['W']
    g, t, sl = 3.95, 6.40, .60
    yl, wd, br = W('yellowp'), P('wood'), W('brick')
    for a, b in ((.85, 4.55), (7.85, 11.55)):
        E.hole(a + .07, b - .07, .70, 2.50)
    dh = E.hole(5.28, 7.12, 0, 2.86, .50)
    E.wall(0, g, yl, rm=lit('wood'), back=(.2, Tint('in_butter')), lines=[])
    S.win(1.2, 1.0, 1.5, 1.35, i=6, trim='wood', nx=2, box='fl_warm')
    S.win(6.3, 1.0, 1.5, 1.35, i=8, trim='wood', nx=2, box='fl_warm')
    N.win(1.6, 1.0, 1.4, 1.3, i=10, trim='wood', nx=2)
    N.win(6.0, 1.0, 1.4, 1.3, i=12, trim='wood', nx=2)
    B.door(8.6, .16, .95, 2.1, leafc='wood', trim='wood', number=False)
    B.win(2.2, 1.0, 1.4, 1.3, i=1, trim='wood')
    for f in (S, N, B):
        f.wall(0, g, yl, rm=wd, lines=[])
    for f, c in ((E, [(.82, 4.58), (5.18, 7.22), (7.82, 11.58)]), (S, []), (N, []), (B, [(8.5, 9.65)])):
        plinth(f, .70 if f is not E else .62, c, br, .06)
        for a, b in [(0, c[0][0] if c else f.L)] + ([(c[-1][1], f.L)] if c else []):
            f.box(a, b, .70 if f is not E else .62, .76 if f is not E else .68, 0, .08, P('stone_l'), 0, skip='c-')
    bay(K, E, .85, 4.55, .70, 2.50, .48, 'wheat_d', 'a')
    bay(K, E, 7.85, 11.55, .70, 2.50, .48, 'wheat_d', 'b')
    E.rim(dh, -.06, -.16, -.05, wd, sides=False)               # 门
    E.rim(dh, .11, 0., .05, P('wood_l'), inner=False)
    sg = P('sage')
    E.box(5.34, 7.06, 2.26, 2.34, -.16, -.05, wd, 0, skip='a- a+')
    ar = lambda a, k=1.: (6.2 + .86 * k * math.cos(a), 2.34 + .46 * k * math.sin(a))
    K.face([E.p(*p, -.11) for p in [(5.34, 2.34), (7.06, 2.34)] + [ar(a) for a in np.linspace(.06, math.pi - .06, 9)]], One('M_Glass'))
    for a in (.62, 1.1, 1.571, 2.04, 2.52):
        K.bar(E.p(6.2, 2.34, -.10), E.p(*ar(a), -.10), .025, .025, wd, 0, 'a- a+')
    doorleaf(K, E, 'A_bakery_door_l', 5.344, .854, 2.255, 1, col='sage', pan='mint', gy=.70, bars=2)
    doorleaf(K, E, 'A_bakery_door_r', 7.056, .854, 2.255, -1, col='sage', pan='mint', gy=.70, bars=2)
    E.box(5.18, 7.22, -.02, .028, -.22, .12, P('stone_d'), .008, skip='b-')
    E.box(5.55, 6.85, 0, .018, .25, .95, P('brick_d'), .006, skip='b-')
    E.dome(6.2, 3.02, 1.24, .60, ('wheat', 'paper'), 11, .18)
    E.walllamp(4.90, 1.95)
    E.walllamp(7.50, 1.95)
    signboard(E, 3.55, 8.85, 3.70 - .02, .6625, .05, sign('sg_bakery'), 'wood', 0)
    for u in (4.3, 6.2, 8.1):
        E.gooseneck(u, 4.52, .55, 'wood_d', rng=5 if u == 6.2 else 0)
    K.b = .5
    E.blade(.42, 2.55, .86, .86, sign('bl_bakery'), .20, 'wood_d', round_=True)
    E.board(7.36, 7.66, 1.02, 1.02 + .30 * 1.333, 0, sign('mn_bakery'), 'wood_d', .04, .005, .025)
    K.b = 0.
    # 室内
    indoor(True)
    z0, zc = G + .02, G + 3.45
    floorrows(K, -14.3, -10.8, 56.6, 68.6, z0, W('plank'), along='y')
    K.face([(-14.3, 56.6, zc), (-14.3, 68.6, zc), (-10.8, 68.6, zc), (-10.8, 56.6, zc)], Tint('in_warm'))
    K.b = .5
    wallin(K, (-14.3, 56.6), (-14.3, 68.6), z0, zc, sign('bd_bakery'))
    K.b = 0.
    wallin(K, (-14.3, 68.6), (-10.8, 68.6), z0, zc, Tint('in_butter'))
    wallin(K, (-10.8, 56.6), (-14.3, 56.6), z0, zc, Tint('in_butter'))
    counter(K, -13.45, -12.85, 58.9, 65.7, z0, .95, W('brick'), 'oak')
    G2 = Fac(K, (-12.85, 58.9), (-12.85, 65.7), z0)
    breads(K, G2, .2, 6.6, .95, -.30, 'c')
    for y in (59.6, 61.4, 63.2, 65.0):
        pendant(K, -13.0, y, zc, z0 + 2.15, 'wheat_d')
    K.lamp((-12.4, 62.6, G + 2.7), '#FFD28A', 8, 'indoor')
    indoor(False)
    # 二层：木筋墙
    for j, u in enumerate((1.05, 3.05, 8.05, 10.10)):
        E.win(u, 4.72, 1.05, 1.18, i=(2, 9, 12, 4)[j], trim='wood_l', nx=2, box=('fl_warm', 'fl_mix')[j % 2], shut=None)
    E.win(5.35, 4.72, 1.70, 1.28, i=7, trim='wood_l', nx=3, box='fl_warm')
    S.win(3.9, 4.75, 1.7, 1.25, i=5, trim='wood_l', nx=3, box='fl_mix')
    N.win(3.9, 4.75, 1.7, 1.25, i=0, trim='wood_l', nx=3)
    for u in (1.8, 5.5, 9.0):
        B.win(u, 4.75, 1.2, 1.15, i=int(u * 7) % 16, trim='wood_l')
    pk = t + sl * 4.8 - .03
    for f in (S, N):
        f.wall(g, t, yl, poly=[(0, g), (9.6, g), (9.6, t - .02), (4.8, pk), (0, t - .02)], rm=wd, lines=[])
    for f in (E, B):
        f.wall(g, t, yl, rm=wd, lines=[])
    for f in (E, S, N, B):
        band(f, g - .10, .20, .08, 'wood')
        L = f.L
        us = (.09, 2.58, 4.62, 7.58, 9.62, 12.31) if f in (E, B) else (.09, 3.3, 6.3, 9.51)
        for u in us:
            f.box(u - .08, u + .08, g + .10, t - .12, 0, .045, wd, 0, skip='c- b- b+')
        f.box(0, L, t - .30, t - .12, 0, .05, wd, 0, skip='c-')
        if f in (S, N):                                        # 山墙木筋
            f.box(1.7, 7.9, 7.28, 7.42, 0, .045, wd, 0, skip='c-')
            f.box(4.72, 4.88, 7.42, pk - .15, 0, .045, wd, 0, skip='c-')
            for s in (-1, 1):
                K.bar(f.p(4.8 + s * .1, 7.42, .022), f.p(4.8 + s * 1.05, 8.30, .022), .045, .13, wd, 0, 'a- a+')
    roof(K, foot, G + t, sl, 'red', over=.62, rake=.42, gables={0, 2}, trim='wood')
    dormer(K, E, 6.2, 6.05, .16, 3.3, .78, 4.4, 'red', 'wood', wall=yl, rise=.64, round_=False, blank=True)
    c = Frame(E.p(6.2, 6.98, .16), E.f.A, E.f.B, E.f.C)        # 山花上的麦穗圆窗
    K.lathe(c, [(.44, 0), (.44, .06), (.37, .06), (.36, .01)], 18, P('wood_l'), sharp=30)
    K.b = .7
    K.disc(c, .37, 18, window(3), c=.012)
    K.b = 0.
    for a in (0, 90):
        k = math.radians(a)
        K.bar(c.p(-math.cos(k) * .37, -math.sin(k) * .37, .035), c.p(math.cos(k) * .37, math.sin(k) * .37, .035), .03, .03, P('wood_l'), 0, 'a- a+')
    chimney(K, -16.8, 66.6, G + 7.0, G + 9.75, 1.0, .72, 2)
    S.pipe(.3, 0, 6.1)
    N.pipe(9.3, 0, 6.1)
    B.pipe(.3, 0, 6.1)
    N.ac(4.6, 1.3)
    N.ac(2.0, 4.15)
    B.meter(6.6, 1.1)
    B.vent(4.6, 2.5)
    lattice(K, S, 3.3, 5.7, .8, 3.3, 'rose')
    dress.dress(K, dict(S=S, N=N, W=B), [0, g, t], rnd('bakery', 'dress'))
    apron(K, foot, .42, skip=())
    K.solids.append(('poly', foot[:2] + [(x1, 61.71), (x1 - .75, 61.71), (x1 - .75, 63.49), (x1, 63.49)] + foot[2:], 0, G + 8.))
    K.solids.append(('poly', rect(-10.7, -10.12, 57.2, 61.0), 0, G + 3))
    K.solids.append(('poly', rect(-10.7, -10.12, 64.2, 68.0), 0, G + 3))
    K.fard.append(dict(foot=foot, lv=[0, g, t], walls=['yellowp', 'yellowp'], roof='red', slope=sl, gables={0, 2}, over=.62))
    for y in (61.36, 63.84):
        pot(K, -10.32, y, G + .02, .92, 'wheat_d', 'wheat', .7, .85)
    K.hold()


def bakery_garden(K):
    """面包房南边的小院：砖砌面包窑、长桌、麦子花坛"""
    K.hold(-15, 52)
    f = up(-18.4, 53.6, G, 0)                                  # 面包窑，口朝东
    K.box(f, -1.15, 1.15, -1.0, 1.0, 0, .85, W('brick'), 0, 'c- c+')
    K.box(f, -1.22, 1.22, -1.07, 1.07, .85, .95, P('stone_l'), .02, '')
    K.lathe(f, [(1.0, .95), (.98, 1.25), (.82, 1.62), (.52, 1.86), (.2, 1.94), (0, 1.95)], 14, W('brick'))
    F = Frame(f.p(.62, 0, .95), (0., 1., 0.), (0., 0., 1.), (1., 0., 0.))
    n = 8
    arc_ = [(math.cos(math.pi * i / n), math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i in range(n):
        (a, b), (c, d) = arc_[i], arc_[i + 1]
        q = [F.p(a * .36, b * .42, .46), F.p(a * .52, b * .60, .46), F.p(c * .52, d * .60, .46), F.p(c * .36, d * .42, .46)]
        K.face(q if newell(q)[0] > 0 else q[::-1], P('stone' if i % 2 else 'stone_l'))
        q = [F.p(a * .52, b * .60, 0), F.p(c * .52, d * .60, 0), F.p(c * .52, d * .60, .46), F.p(a * .52, b * .60, .46)]
        o = F.d(a + c, b + d, 0)
        K.face(q if dot(newell(q), o) > 0 else q[::-1], P('stone'))
        q = [F.p(a * .36, b * .42, .05), F.p(c * .36, d * .42, .05), F.p(c * .36, d * .42, .46), F.p(a * .36, b * .42, .46)]
        K.face(q if dot(newell(q), o) < 0 else q[::-1], P('brick_d'))
    K.face([F.p(a * .36, b * .42, .10) for a, b in arc_], P('ink'))
    K.b = .5
    for i in range(3):
        K.lathe(Frame(F.p(-.14 + i * .14, -.01, .20)), [(.07, 0), (.05, .12), (0, .24)], 5, lampic('bulb'))
    K.bar(F.p(-.26, .05, .12), F.p(.24, .04, .26), .08, .08, P('wood_d'))
    K.b = 0.
    chimney(K, -18.9, 53.6, G + 1.6, G + 2.9, .42, .42, 1)
    K.solids.append(('poly', rect(-19.62, -17.18, 52.53, 54.67), 0, G + 2.4))
    for i in range(3):                                         # 柴堆
        for j in range(4 - i):
            a, z = -2.30 + j * .212 + i * .106, .105 + i * .182
            K.lathe(Frame(f.p(a, -.45, z), (1., 0., 0.), (0., 0., 1.), (0., -1., 0.)), [(.11, 0), (.11, .9), (0, .905)], 7, P('wood_d'), mats=[P('wood_d'), P('oak')], sharp=30)
    curbbed(K, rrect(-21.6, -20.4 + .0, 48.4, 55.6, .2), .22, .10)
    from street import flowers
    flowers(K, -21.4, -20.6, 48.7, 55.3, G + .17, ['wheat'], 'wh', .5, .8, .95, .4)
    for x, y, d in ((-14.2, 53.8, 20), (-13.4, 50.2, 60), (-17.2, 50.0, 0)):
        K.prop('parasol_set' if d == 20 else 'cafe_set', x, y, d)
    picket(K, [(-10.75, 55.9), (-10.75, 53.0)], c='wheat_l')
    picket(K, [(-10.75, 51.2), (-10.75, 47.9), (-21.9, 47.9), (-21.9, 55.9)], c='wheat_l')
    for y in (53.0, 51.2):
        pot(K, -10.75, y + (.35 if y > 52 else -.35), G, 1., 'wheat_d', 'fl_warm', .7, .5)
    K.hold()


def curbbed(K, poly, h=.27, w=.14, m='trim', soil=True, zs=.05, z=G):
    from street import curbbed as c
    c(K, poly, h, w, m, soil, zs, z)


# ------------------------------------------------------------------ 四月花铺
def florist(K):
    K.hold(-18, 11)
    x0, x1, y0, y1 = -23.5, -13.2, 6.6, 16.2
    F, foot = sides(K, x0, x1, y0, y1)
    S, E, N, B = F['S'], F['E'], F['N'], F['W']
    g, t = 3.55, 6.20
    pk, wh, mt = W('pinkp'), W('whitep'), P('cafe_l')
    S.win(.85, .62, 4.55, 2.06, trim='cafe_l', nx=5, depth=.12, case=.09, sill=True, glass=True, upper=2.16, fw=.06, bar=.04)
    S.win(8.0, .62, 1.75, 2.06, trim='cafe_l', nx=2, depth=.12, case=.09, sill=True, glass=True, upper=2.16, fw=.06, bar=.04)
    S.door(6.15, .02, 1.05, 2.25, leafc='cafe_l', trim='white', glass=.66, step=False, hood=False, lamp=False, win_i=9, number=False)
    E.win(.75, .62, 2.1, 2.06, trim='cafe_l', nx=2, depth=.12, case=.09, sill=True, glass=True, upper=2.16, fw=.06, bar=.04)
    E.win(4.6, 1.0, 1.4, 1.35, i=3, shut='cafe_l', box='fl_pink')
    E.win(7.4, 1.0, 1.4, 1.35, i=6, shut='cafe_l', box='fl_mix')
    N.win(2., 1., 1.4, 1.3, i=2)
    N.door(7.6, .16, .95, 2.1, leafc='cafe_l', number=False)
    B.win(2., 1., 1.4, 1.3, i=8)
    B.win(6., 1., 1.4, 1.3, i=12)
    S.wall(0, g, pk, rm=lit('cafe_l'), back=(.2, Tint('in_mint')), lines=[])
    E.wall(0, g, pk, rm=lit('cafe_l'), back=(.2, Tint('in_mint')), lines=[])
    N.wall(0, g, pk, rm=P('white'), lines=[])
    B.wall(0, g, pk, rm=P('white'), lines=[])
    plinth(S, .42, [(6.05, 7.3)])
    plinth(E, .42)
    plinth(N, .42, [(7.5, 8.65)])
    plinth(B, .42)
    S.box(6.05, 7.30, 0, .05, 0, .55, W('trim'), .015, skip='c- b-')
    S.awning(.70, 5.55, 2.92, .46, 1.15, ('mint', 'paper'))
    S.awning(7.86, 9.90, 2.92, .46, 1.0, ('mint', 'paper'))
    E.awning(.62, 3.0, 2.92, .46, 1.0, ('mint', 'paper'))
    signboard(S, 4.47, 8.87, 3.02, .55, .02, sign('sg_florist'), 'cafe_l', 3)
    K.b = .5
    E.blade(3.55, 2.35, .92, .92, sign('bl_florist'), .22, 'cafe_l', round_=True)
    S.board(7.36, 7.76, 1.15, 1.15 + .40 * 1.333, 0, sign('mn_florist'), 'cafe_l', .04, .005, .025)
    K.b = 0.
    S.walllamp(5.82, 2.05)
    indoor(True)
    z0, zc = G + .02, G + 3.25                                 # 室内
    floorrows(K, -23.3, -13.4, 6.8, 9.7, z0, W('tile'), along='x')
    K.face([(-23.3, 6.8, zc), (-23.3, 9.7, zc), (-13.4, 9.7, zc), (-13.4, 6.8, zc)], Tint('in_paper'))
    K.b = .5
    wallin(K, (-23.3, 9.7), (-13.4, 9.7), z0, zc, sign('bd_florist'))
    K.b = 0.
    wallin(K, (-23.3, 6.8), (-23.3, 9.7), z0, zc, Tint('in_mint'))
    wallin(K, (-13.4, 9.7), (-13.4, 6.8), z0, zc, Tint('in_mint'))
    tierstand(K, -20.4, 7.75, z0, 180, 3.6, 'in', 2)
    counter(K, -16.6, -15.0, 8.2, 8.8, z0, .95, W('panel'), 'stone_l')
    for i in range(3):
        bucket(K, -16.2 + i * .55, 8.45, z0 + .95, i * 3 + 1, .72)
    for i in range(3):
        pendant(K, -21.4 + i * 2.4, 7.9, zc, z0 + 2.25, 'cafe_l', .15)
    K.lamp((-18.6, 8.1, G + 2.6), '#FFE2B4', 7, 'indoor')
    indoor(False)
    # 二层
    S.win(1.35, 3.62, 1.7, 2.12, i=4, nx=2, sill=False)
    S.win(5.3, 4.35, 1.15, 1.3, i=1, shut='pink_d', box='fl_pink')
    S.win(8.2, 4.35, 1.15, 1.3, i=13, shut='pink_d', box='fl_mix')
    E.win(1.0, 4.35, 1.15, 1.3, i=10, shut='pink_d', box='fl_warm')
    E.win(4.2, 4.35, 1.15, 1.3, i=5, shut='pink_d', box='fl_pink')
    E.win(7.35, 4.35, 1.15, 1.3, i=0, shut='pink_d')
    for f in (N, B):
        f.win(1.6, 4.35, 1.2, 1.3, i=9)
        f.win(6.2, 4.35, 1.2, 1.3, i=11)
    for f in (S, E, N, B):
        f.wall(g, t, wh, rm=P('white'), lines=[])
        band(f, g - .06, .16, .07, 'white')
        f.box(-.02, f.L + .02, t - .28, t - .10, 0, .05, P('white'), 0, skip='c-')
    for i in range(4):
        corner(K, foot, i, .42, t - .1, .18, .045, P('white'))
    roof(K, foot, G + t, .58, 'green', over=.62, gables=(), trim='white')
    S.balcony(.65, 4.15, 3.66, .95, rail='iron', col='cafe_l', slab='white', laundry=11, pots=2, brk=False)
    S.pipe(10.05, 0, 5.9)
    E.pipe(9.35, 0, 5.9)
    E.ac(6.35, 3.85)
    N.ac(4.8, 3.85)
    N.meter(5.4, 1.1)
    chimney(K, -20.6, 12.6, G + 7.2, G + 9.2, .6, .5, 1)
    dress.dress(K, dict(N=N, W=B), [0, g, t], rnd('florist', 'dress'))
    apron(K, foot, .42)
    K.solids.append(('poly', foot, 0, G + 8.))
    K.fard.append(dict(foot=foot, lv=[0, g, t], walls=['pinkp', 'whitep'], roof='green', slope=.58, gables=set(), over=.62))
    # 店前的花
    tierstand(K, -21.0, 5.55, G, 180, 2.6, 'a')
    tierstand(K, -18.9, 5.45, G, 180, 1.4, 'b', 2)
    K.solids.append(('poly', rect(-22.35, -19.65, 4.9, 6.15), 0, G + 1.2))
    K.solids.append(('poly', rect(-19.65, -18.15, 4.9, 6.15), 0, G + 1.0))
    r = rnd('florist')
    for x, y in ((-15.4, 5.75), (-14.9, 5.5), (-14.4, 5.8), (-14.0, 5.35), (-12.35, 7.6), (-12.4, 8.15), (-12.2, 8.7), (-12.45, 9.2)):
        bucket(K, x, y, G + .0, r.randrange(30), r.uniform(1.0, 1.2))
    f = up(-12.0, 11.8, G, -90)                                # 小花车
    K.box(f, -.62, .62, -.36, .36, .52, .80, P('cafe_l'), .02, '')
    K.box(f, -.58, .58, -.32, .32, .74, .81, P('soil'), 0, 'c-')
    for a in (-.38, .38):
        for b in (-.40, .40):
            w_ = Frame(f.p(a, b, .30), f.A, f.C, mul(f.B, 1. if b > 0 else -1.))
            w_ = Frame(w_.o, f.A if b < 0 else mul(f.A, -1), f.C, mul(f.B, -1 if b < 0 else 1))
            K.lathe(w_, [(.30, -.02), (.30, .02), (.255, .02), (.255, -.02), (.30, -.02)], 14, P('white'), smooth=False)
            for i in range(3):
                t_ = math.pi * i / 3
                K.bar(w_.p(-math.cos(t_) * .26, -math.sin(t_) * .26, 0), w_.p(math.cos(t_) * .26, math.sin(t_) * .26, 0), .02, .02, P('white'), 0, 'a- a+')
    for a in (-.38, .38):                                      # 车轴和吊架
        K.bar(f.p(a, -.41, .30), f.p(a, .41, .30), .035, .035, P('iron'))
        for b in (-.26, .26):
            K.box(f, a - .025, a + .025, b - .02, b + .02, .29, .54, P('iron'), 0, 'c+')
    K.tube([f.p(.62, -.3, .62), f.p(1.05, -.3, .86), f.p(1.05, .3, .86), f.p(.62, .3, .62)], .02, 5, P('wood'), caps=False)
    for i in range(6):
        K.tuft(*f.p(-.45 + (i % 3) * .45, -.15 + (i // 3) * .30, .78), .62, .58, leaf(['tu_pink', 'boq_b', 'hydr', 'tu_yel', 'boq_d', 'rose'][i]), i * 31, 2, g=(0, .15))
    for s in (-1, 1):
        K.box(f, s * .52 - .02, s * .52 + .02, -.02, .02, .8, 1.856, P('wood'), 0, 'c-')
    for i in range(6):
        a, b = -.66 + i * .22, -.66 + (i + 1) * .22
        for s in (-1, 1):
            q = [f.p(a, s * .52, 1.62), f.p(b, s * .52, 1.62), f.p(b, 0, 1.86), f.p(a, 0, 1.86)]
            K.dface(q if newell(q)[2] > 0 else q[::-1], P('pink' if i % 2 else 'paper'), .015)
    K.solids.append(('poly', [f.p(a, b, 0)[:2] for a, b in ((-.66, -.45), (1.06, -.45), (1.06, .45), (-.66, .45))], 0, G + 1.7))
    K.hold()


# ------------------------------------------------------------------ 晴日照相馆
def framed(S, u, v, n, pic):
    """「镜原八景」的相框：木边、金线、衬纸、四枚相角。pic=None 就只有衬纸"""
    K, face = S.K, lambda x0, x1, y0, y1, c, m: S.K.face([S.p(x0, y0, c), S.p(x1, y0, c), S.p(x1, y1, c), S.p(x0, y1, c)], m)
    a, b = .372, .322                                          # 衬纸的半宽、半高
    op = rect(u - a, u + a, v - b, v + b)
    S.rim(op, .030, n - .024, n + .022, P('choco'))
    S.rim(op, -.008, n, n + .017, P('gold'))
    face(u + a, u - a, v - b, v + b, n - .024, P('choco'))
    K.r = 1.                                                   # 衬纸和照片不算遮蔽，免得白纸发灰
    face(u - a, u + a, v - b, v + b, n, P('paper'))
    x, y, v = .324, .272, v + .006                             # 相纸的半宽、半高；衬纸下边留宽一点
    S.rim(rect(u - x - .014, u + x + .014, v - y - .014, v + y + .014), .004, n, n + .004, P('gold'), sides=False, inner=False)
    face(u - x, u + x, v - y, v + y, n + .004, P('white' if pic else 'cream'))
    if pic:
        K.quad_pic(*[S.p(u + i * (x - .012), v + j * (y - .012), n + .008) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], pic)
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        q = [S.p(u + i * (x + .003), v + j * (y + .003), n + .012), S.p(u + i * (x - .055), v + j * (y + .003), n + .012), S.p(u + i * (x + .003), v + j * (y - .055), n + .012)]
        K.face(q if i * j > 0 else q[::-1], P('slate'))
    K.r = -1.


def bellows(S, u, v, n):
    """木头折叠皮腔相机，镜头朝外。(u, v, n) = 底板正中"""
    K = S.K
    S.box(u - .10, u + .10, v, v + .022, n - .10, n + .12, P('walnut'), .004, skip='b-')
    S.box(u - .15, u + .15, v, v + .27, n - .16, n - .08, P('wood_d'), .008, skip='b-')
    for x in (-.15, .15):                                      # 铜包角
        for y in (0, .235):
            S.box(u + x - .022 * (x > 0) - .004 * (x < 0), u + x + .022 * (x < 0) + .004 * (x > 0), v + y - .004 * (y > 0), v + y + .039, n - .155, n - .076, P('brass'), 0, skip='b-' if y == 0 else '')
    for i in range(7):                                         # 皮腔：一折大一折小，越往前越收
        t, k = i / 6, .010 * (i % 2)
        a, b = .112 - .040 * t - k, .108 - .034 * t - k
        c = v + .138
        S.box(u - a, u + a, c - b, c + b, n - .08 + .019 * i, n - .08 + .019 * (i + 1), P('maroon'), 0, skip='c-')
    S.box(u - .088, u + .088, v + .02, v + .245, n + .053, n + .075, P('wood_d'), .005, skip='')
    f = Frame(S.p(u, v + .138, n + .075), S.f.A, S.f.B, S.f.C)
    K.lathe(f, [(.050, 0), (.050, .045), (.057, .045), (.057, .060), (.040, .060), (.036, .036)], 14, P('brass'))
    K.disc(f, .037, 14, P('navy_d'), c=.037)
    K.disc(Frame(f.p(-.013, .014, .041), f.A, f.B, f.C), .008, 6, P('sky_l'))
    S.box(u - .035, u + .035, v + .27, v + .30, n - .14, n - .10, P('brass'), .004, skip='b-')


def film(S, u, v, n, c):
    """一卷胶卷"""
    f = Frame(S.p(u, v, n))
    S.K.lathe(f, [(.020, 0), (.020, .046)], 9, P(c))
    S.K.lathe(f, [(.0215, .044), (.0215, .050), (.007, .052), (.007, .060), (0, .061)], 9, P('ink'), smooth=False)


def views(K, S):
    """照相馆橱窗：黄铜杆下挂着八只相框，左窗两排三列，右窗上排两只，最后一只是空的"""
    n, back, top = -.36, -.56, 2.20
    up_, lo = 1.752, .976                                      # 两排相框的中心高
    at = [(1.35, up_), (2.55, up_), (3.75, up_), (1.35, lo), (2.55, lo), (3.75, lo), (7.3625, up_), (8.2875, up_)]
    for a0, a1, us in ((.75, 4.35, (.88, 1.95, 3.15, 4.22)), (6.9, 8.75, (6.98, 7.825, 8.67))):
        S.box(a0 - .15, a1 + .15, .42, .55, back - .06, -.16, P('white'), 0, skip='')           # 陈列台
        S.box(a0 - .12, a1 + .12, .55, 2.30, back - .04, back, P('teal'), 0, skip='b- b+')      # 衬板和压顶
        S.box(a0 - .13, a1 + .13, 2.30, 2.335, back - .055, back + .025, P('oak'), .008, skip='')
        K.tube([S.p(a0 - .02, top, n), S.p(a1 + .02, top, n)], .011, 6, P('brass'))
        for u in us:
            K.bar(S.p(u, top, back - .01), S.p(u, top, n), .016, .016, P('brass'), 0, 'a- a+')
    for i, (u, v) in enumerate(at):
        framed(S, u, v, n, sign(f'v8_{i}') if i < 7 else None)
        for s in (-.27, .27):                                  # 吊线：上排挂在杆上，下排挂在上排底下
            K.tube([S.p(u + s, v + .34, n), S.p(u + s, top if v == up_ else up_ - .34, n)], .004, 4, P('brass'), caps=False)
    u, v = 8.2875, 1.275                                       # 「第八景」标签，两头用纸胶带贴住
    K.r = 1.
    K.quad_pic(*[S.p(u + i * .171, v + j * .057, back + .004) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], sign('tag_8'))
    for s in (-1, 1):
        q = [(s * .171 - .036, -.015), (s * .171 + .036, -.021), (s * .171 + .036, .015), (s * .171 - .036, .021)]
        K.face([S.p(u + a, v + b, back + .008) for a, b in q], P('sakura'))
    K.r = -1.
    # 右窗下半截：折叠相机、相册、胶卷、一枝樱花
    S.box(7.31, 7.75, .55, .68, -.54, -.21, P('oak'), .01, skip='b-')
    bellows(S, 7.53, .68, -.36)
    for x0, x1, y0, y1, d, c in ((7.92, 8.28, .55, .600, .0, 'sky_d'), (7.94, 8.26, .600, .645, .015, 'maroon'), (7.93, 8.24, .645, .685, .005, 'wheat')):
        S.box(x0, x1, y0, y1, -.54 + d, -.27 + d, P(c), 0, skip='b-')
        K.face([S.p(x0 + .012, y0 + .008, -.266 + d), S.p(x1 - .012, y0 + .008, -.266 + d), S.p(x1 - .012, y1 - .008, -.266 + d), S.p(x0 + .012, y1 - .008, -.266 + d)], P('paper'))
    for x, y, m, c in ((8.01, .685, -.39, 'coral'), (8.07, .685, -.35, 'sky_d'), (8.16, .685, -.41, 'leaf'), (8.35, .55, -.24, 'wheat'), (8.41, .55, -.27, 'coral'),
                       (1.90, .55, -.24, 'coral'), (1.96, .55, -.27, 'wheat'), (3.12, .55, -.25, 'leaf'), (3.19, .55, -.23, 'wheat')):
        film(S, x, y, m, c)
    f = Frame(S.p(8.60, .55, -.42))
    K.lathe(f, [(.040, 0), (.052, .02), (.052, .085), (.020, .125), (.018, .165), (.024, .172)], 10, P('sky_l'))
    tw = [S.p(*q) for q in ((8.60, .70, -.42), (8.585, .84, -.41), (8.53, .97, -.39), (8.44, 1.07, -.37))]
    K.tube(tw, .006, 4, P('bark'), r1=.003)
    K.tube([tw[1], S.p(8.64, .95, -.38), S.p(8.70, 1.03, -.37)], .005, 4, P('bark'), r1=.003)
    for i, (x, y, m, h) in enumerate(((8.44, 1.06, -.35, .17), (8.53, .95, -.37, .15), (8.70, 1.02, -.35, .16), (8.63, .90, -.39, .12))):
        K.card(S.p(x, y - h * .5, m), mul(S.f.A, h * .5), h, leaf(('clus_a', 'clus_c', 'clus_b', 'clus_a')[i]), g=(0., 0.), n=S.f.C, r=1.)


def photo(K):
    K.hold(26, 11)
    x0, x1, y0, y1 = 21.6, 31.0, 6.6, 16.0
    F, foot = sides(K, x0, x1, y0, y1)
    S, E, N, B = F['S'], F['E'], F['N'], F['W']
    g, t = 3.55, 6.45
    bl, wh = W('bluep'), W('whitep')
    S.win(.75, .55, 3.6, 2.15, trim='navy', nx=3, depth=.14, case=.10, sill=True, glass=True, upper=2.26, fw=.06, bar=.04)
    S.win(6.9, .55, 1.85, 2.15, trim='navy', nx=2, depth=.14, case=.10, sill=True, glass=True, upper=2.26, fw=.06, bar=.04)
    S.door(5.15, .02, 1.05, 2.25, leafc='navy', trim='white', glass=.70, step=False, hood=False, lamp=False, win_i=11, number=False)
    B.win(6.95, .55, 1.75, 2.15, trim='navy', nx=2, depth=.14, case=.10, sill=True, glass=True, upper=2.26, fw=.06, bar=.04)
    B.win(1.0, 1.1, 1.3, 1.2, i=4, trim='white')
    N.win(1.2, 1.1, 1.3, 1.2, i=5)
    N.door(6.2, .16, .95, 2.1, leafc='denim', number=False)
    E.win(1.6, 1.1, 1.4, 1.2, i=9)
    E.win(5.8, 1.1, 1.4, 1.2, i=14)
    S.wall(0, g, bl, rm=lit('denim'), back=(.2, Tint('in_sky')), lines=[])
    B.wall(0, g, bl, rm=lit('denim'), back=(.2, Tint('in_sky')), lines=[])
    N.wall(0, g, bl, rm=P('white'), lines=[])
    E.wall(0, g, bl, rm=P('white'), lines=[])
    plinth(S, .42, [(5.05, 6.3)])
    plinth(E, .42)
    plinth(N, .42, [(6.1, 7.25)])
    plinth(B, .42)
    S.box(5.05, 6.30, 0, .05, 0, .55, W('trim'), .015, skip='c- b-')
    S.box(.3, 9.1, 2.98, 3.08, 0, 1.05, P('white'), .02, skip='c-')              # 平挑檐
    S.box(.3, 9.1, 3.08, 3.12, 0, 1.0, P('slate'), 0, skip='c- b-')
    for u in (.9, 3.2, 6.2, 8.5):
        K.tube([S.p(u, 3.5, .03), S.p(u, 3.12, .92)], .012, 5, P('steel'), caps=False)
    for i in range(5):
        c = Frame(S.p(1.2 + i * 1.75, 2.972, .55), S.f.A, S.f.C, mul(S.f.B, -1))
        K.lathe(c, [(.10, 0), (.10, .012), (0, .014)], 10, lampic('cool'), smooth=False)
    signboard(S, 2.5, 6.9, 3.20, .6286, .06, sign('sg_photo'), 'navy', 0)
    K.b = .5
    S.blade(9.12, 3.75, .58, 2.32, sign('v_photo'), .14, 'navy', bracket='side')
    S.board(4.56, 4.94, 1.12, 1.12 + .38 * 1.333, 0, sign('mn_photo'), 'navy', .04, .005, .025)
    S.board(2.09, 3.01, 2.42, 2.65, .22, sign('pl_8'), 'walnut', .035, .008, .022, back=True)       # 「镜原八景」小牌，吊在平檐下
    K.b = 0.
    for u in (2.24, 2.86):
        K.tube([S.p(u, 2.66, .2375), S.p(u, 2.985, .2375)], .007, 5, P('brass'), caps=False)
    indoor(True)
    z0, zc = G + .02, G + 3.2                                  # 室内
    floorrows(K, 21.8, 30.8, 6.8, 9.3, z0, W('plank'), along='x')
    K.face([(21.8, 6.8, zc), (21.8, 9.3, zc), (30.8, 9.3, zc), (30.8, 6.8, zc)], Tint('in_paper'))
    K.b = .5
    wallin(K, (21.8, 9.3), (30.8, 9.3), z0, zc, sign('bd_photo'))
    K.b = 0.
    wallin(K, (30.8, 9.3), (30.8, 6.8), z0, zc, Tint('in_sky'))
    views(K, S)
    f = up(29.4, 8.3, z0, 205)                                 # 老相机
    for i in range(3):
        a = math.tau * i / 3
        K.bar(f.p(math.cos(a) * .42, math.sin(a) * .42, 0), f.p(math.cos(a) * .05, math.sin(a) * .05, 1.15), .035, .035, P('wood'), 0, 'a- a+')
    K.box(f, -.2, .2, -.14, .14, 1.15, 1.52, P('walnut'), .012, '')
    K.box(f, -.15, .15, .14, .32, 1.19, 1.48, P('ink'), 0, 'b-')
    K.lathe(Frame(f.p(0, .32, 1.33), mul(f.A, -1), f.C, f.B), [(.09, 0), (.09, .1), (.07, .1), (.06, .04), (0, .04)], 12, P('brass'))
    K.lamp((26.3, 8.0, G + 2.6), '#F4F0E4', 7, 'indoor')
    indoor(False)
    # 二层：西面挑出的大镜头窗
    for j, u in enumerate((.9, 3.65)):
        S.win(u, 4.35, 1.25, 1.35, i=(8, 1)[j], trim='white', nx=2, hood='flat')
    S.win(6.4, 4.35, 1.9, 1.35, i=6, trim='white', nx=3, hood='flat')
    N.win(1.6, 4.35, 1.3, 1.3, i=2)
    N.win(5.8, 4.35, 1.3, 1.3, i=10)
    E.win(1.2, 3.66, 1.6, 2.1, i=12, sill=False)
    E.win(5.6, 4.35, 1.3, 1.3, i=3)
    for f_ in (S, E, N, B):
        f_.wall(g, t, wh, rm=P('white'), lines=[])
        band(f_, g - .06, .16, .07, 'white')
    for i in range(4):
        corner(K, foot, i, .42, 7.1, .16, .04, P('white'))
    u0, u1, v0, v1, o = 2.9, 8.7, 3.85, 6.75, .55              # 挑出的盒子
    B.box(u0, u1, v0, v1, 0, o, P('navy'), .03, skip='c-')
    B.box(u0 - .06, u1 + .06, v1, v1 + .10, -.05, o + .06, P('white'), .015, skip='c-')
    B.box(u0 - .04, u1 + .04, v0 - .10, v0, 0, o + .04, P('white'), .015, skip='c-')
    c = Frame(B.p((u0 + u1) / 2, (v0 + v1) / 2, o), B.f.A, B.f.B, B.f.C)
    K.b = .5
    K.lathe(c, [(1.34, 0), (1.34, .16), (1.24, .20), (1.14, .20), (1.10, .10), (1.02, .10), (.98, .20), (.90, .20), (.84, .04)], 36, P('steel'), sharp=25)
    K.disc(c, .87, 36, sign('lens'), c=.045)
    K.b = 0.
    for a, b in ((u0 + .45, .35), (u1 - .75, .3)):             # 机身上的小零件
        B.box(a, a + b, v1 - .50, v1 - .22, o, o + .05, P('steel'), .01, skip='c-')
    B.box(u1 - .95, u1 - .25, v1 + .10, v1 + .34, .10, .42, P('steel'), .02, skip='b-')
    B.lamp(5.8, 5.3, 1.4, color='#DCEBFF', rng=6, kind='neon')
    K.b = .5                                                   # 西墙：三张大海报，下面一排花箱
    for i, pc in enumerate(('po1', 'po4', 'po2')):
        u = 2.72 + i * 1.36
        B.board(u, u + 1.0, 1.02, 2.42, 0, sign(pc), 'navy', .05, .008, .05)
    K.b = 0.
    for u in (3.22, 4.58, 5.94):
        B.gooseneck(u, 2.66, .42, rng=4 if u == 4.58 else 0)
    B.box(2.66, 6.44, .02, .46, .06, .46, P('navy'), .02, skip='c-')
    B.box(2.70, 6.40, .42, .465, .10, .42, P('soil'), 0, skip='a- a+ b- c- c+')
    for i in range(7):
        p = B.p(2.95 + i * .55, .40, .26)
        K.tuft(*p, .82, .50, leaf(('fl_blue', 'hydr')[i % 2]), 40 + i * 17, 2, g=(0, .2))
    K.solids.append(('poly', [B.p(a, 0, b)[:2] for a, b in ((2.6, 0), (2.6, .5), (6.5, .5), (6.5, 0))][::-1], 0, G + .9))
    E.balcony(.7, 3.4, 3.62, .95, rail='bars', col='white', laundry=5, pots=1)
    # 平屋顶
    top = 7.10
    K.ring(foot, [(0, G + t - .02), (.05, G + t - .02), (.05, G + t + .12), (.0, G + t + .14), (.0, G + top - .06), (.06, G + top - .06), (.06, G + top + .04), (-.22, G + top + .04), (-.22, G + top - .02), (-.18, G + top - .02), (-.18, G + t + .12)], P('white'))
    K.prism(Frame((0, 0, 0)), offset_poly(foot, -.18), 0, G + t + .14, P('concrete'), side=False)
    zr_ = G + t + .14
    H = [Fac(K, a, b, zr_) for a, b in (((25.6, 11.4), (29.8, 11.4)), ((29.8, 11.4), (29.8, 14.6)), ((29.8, 14.6), (25.6, 14.6)), ((25.6, 14.6), (25.6, 11.4)))]
    H[0].door(.6, .02, .9, 2.0, leafc='denim', glass=.4, step=False, hood=True, lamp=True, number=False)
    H[0].win(2.3, .9, 1.2, .95, i=4)
    H[3].win(1.0, .9, 1.2, .95, i=3)
    for h_ in H:
        h_.wall(0, 2.35, wh, rm=P('white'), lines=[])
        h_.box(-.06, h_.L + .06, 2.35, 2.52, -.0, .10, P('white'), 0, skip='c-')
    K.prism(Frame((0, 0, 0)), rect(25.55, 29.85, 11.35, 14.65), 0, zr_ + 2.50, P('concrete'), side=False)
    tank(K, 23.4, 13.4, zr_, .58, 1.0)
    roofvent(K, 28.6, 12.8, zr_ + 2.5, 0)
    roofvent(K, 26.8, 9.6, zr_, 1)
    roofvent(K, 24.6, 8.2, zr_, 2)
    for i, x in enumerate((22.9, 24.4)):                       # 晾衣架
        K.box(up(x, 10.2 + .0, zr_), -.03, .03, -.03, .03, 0, 1.75, P('steel'), 0, 'c-')
        K.bar((x, 9.7, zr_ + 1.72), (x, 10.7, zr_ + 1.72), .03, .03, P('steel'))
    R = Fac(K, (22.9, 10.2), (24.4, 10.2), zr_)
    for n_ in (-.38, .38):
        R.laundry(.05, 1.45, 1.70, n_, 21 if n_ > 0 else 8, z_ends=False)
    K.tube([(30.2, 14.9, zr_), (30.2, 14.9, zr_ + 2.7)], .025, 5, P('steel'))        # 天线
    for i in range(4):
        K.bar((29.75, 14.9, zr_ + 2.2 + i * .14), (30.65, 14.9, zr_ + 2.2 + i * .14), .015, .015, P('steel'))
    N.ac(4.4, 3.9)
    N.meter(8.0, 1.1)
    N.pipe(.3, 0, 6.3, elbow=0)
    E.pipe(9.1, 0, 6.3, elbow=0)
    E.ac(4.3, 1.1)
    dress.dress(K, dict(N=N, E=E), [0, g, t], rnd('photo', 'dress'))
    apron(K, foot, .42)
    K.solids.append(('poly', foot, 0, G + 7.1))
    K.fard.append(dict(foot=foot, lv=[0, g, 7.1], walls=['bluep', 'whitep'], roof=None))
    K.farq.append(([B.p(u0, v0, o), B.p(u1, v0, o), B.p(u1, v1, o), B.p(u0, v1, o)], P('navy'), 0.))
    K.farq.append(([B.p(5.8 + 1.0 * math.cos(a), 5.3 + 1.0 * math.sin(a), o + .05) for a in np.linspace(0, math.tau, 13)[:-1]], P('steel'), 0.))
    pot(K, *S.p(4.62, 0, .55)[:2], G + .02, 1.1, 'navy', 'fern', .8, .6)
    pot(K, *S.p(6.72, 0, .55)[:2], G + .02, 1.1, 'navy', 'hydr', .8, .6)
    K.hold()


# ------------------------------------------------------------------ 蓝格子文具
def pencil(K, x, y, z0, z1, r=.24):
    """墙角的大铅笔"""
    f = up(x, y, 0)
    o = math.pi / 6
    H = z1 - z0
    K.lathe(f, [(0, z0), (r * 1.02, z0), (r * 1.06, z0 + .30), (r * 1.0, z0 + .34)], 12, P('pink_d'))
    K.lathe(f, [(r * 1.04, z0 + .34), (r * 1.10, z0 + .40), (r * 1.04, z0 + .46), (r * 1.10, z0 + .52), (r * 1.04, z0 + .60)], 12, P('steel'))
    K.lathe(f, [(r, z0 + .60), (r, z1 - .75)], 6, P('sun'), smooth=False, a0=o)
    K.lathe(f, [(r, z1 - .75), (r * .30, z1 - .16)], 6, P('cork'), smooth=False, a0=o)
    K.lathe(f, [(r * .30, z1 - .16), (0, z1)], 6, P('navy_d'), smooth=False, a0=o)
    K.lathe(f, [(r * 1.004, z0 + 1.0), (r * 1.012, z0 + 1.0), (r * 1.012, z0 + 1.3), (r * 1.004, z0 + 1.3)], 6, P('navy'), smooth=False, a0=o)


def stationery(K):
    K.hold(26, -11)
    x0, x1, y0, y1 = 21.6, 31.0, -16.0, -6.6
    F, foot = sides(K, x0, x1, y0, y1)
    S, E, N, B = F['S'], F['E'], F['N'], F['W']
    g, t, sl = 3.50, 6.05, .66
    wh, tl, nv = W('whitep'), W('tile'), P('navy')
    N.win(.75, .78, 2.85, 1.92, trim='navy', nx=3, depth=.12, case=.08, sill=True, glass=True, upper=2.26, fw=.06, bar=.04)
    N.win(5.8, .78, 2.85, 1.92, trim='navy', nx=3, depth=.12, case=.08, sill=True, glass=True, upper=2.26, fw=.06, bar=.04)
    N.door(4.17, .02, 1.06, 2.25, leafc='sky_d', trim='white', glass=.66, step=False, hood=False, lamp=False, win_i=5, number=False)
    B.win(.75, .78, 2.0, 1.92, trim='navy', nx=2, depth=.12, case=.08, sill=True, glass=True, upper=2.26, fw=.06, bar=.04)
    B.win(4.4, 1.05, 1.4, 1.3, i=2, shut='sky', box='fl_blue')
    B.win(7.1, 1.05, 1.4, 1.3, i=9, shut='sky', box='fl_blue')
    E.win(1.5, 1.05, 1.4, 1.3, i=4)
    S.win(1.5, 1.05, 1.4, 1.3, i=11)
    S.door(5.6, .16, .95, 2.1, leafc='sky_d', number=False)
    N.wall(0, g, wh, rm=lit('denim'), back=(.2, Tint('in_sky')), lines=[])
    B.wall(0, g, wh, rm=lit('denim'), back=(.2, Tint('in_sky')), lines=[])
    S.wall(0, g, wh, rm=P('white'), lines=[])
    E.wall(0, g, wh, rm=P('white'), lines=[])
    for f, cu in ((N, [(4.05, 5.35)]), (B, []), (S, [(5.5, 6.65)]), (E, [])):
        plinth(f, .70 if f in (N, B) else .42, cu, tl if f in (N, B) else W('plinth'))
        if f in (N, B):
            for a, b in ([(-.05, 4.05), (5.35, f.L + .05)] if f is N else [(-.05, f.L + .05)]):
                f.box(a, b, .70, .765, 0, .08, nv, 0, skip='c-')
    N.box(4.05, 5.35, 0, .05, 0, .55, W('trim'), .015, skip='c- b-')
    N.awning(.62, 3.75, 2.86, .44, 1.05, ('sky_d', 'paper'))
    N.awning(5.65, 8.80, 2.86, .44, 1.05, ('sky_d', 'paper'))
    B.awning(.62, 2.9, 2.86, .44, .95, ('sky_d', 'paper'))
    N.dome(4.70, 2.70, .78, .40, ('sky_d', 'paper'), 7, .15)
    signboard(N, 2.15, 7.25, 3.16, .5977, .08, sign('sg_station'), 'navy', 3)
    K.b = .5
    B.blade(3.45, 3.0, .58, 2.32, sign('v_station'), .14, 'navy', bracket='side')
    K.b = 0.
    indoor(True)
    z0, zc = G + .02, G + 3.2                                  # 室内
    floorrows(K, 21.8, 30.8, -9.6, -6.8, z0, W('tile'), along='x')
    K.face([(21.8, -9.6, zc), (21.8, -6.8, zc), (30.8, -6.8, zc), (30.8, -9.6, zc)], Tint('in_paper'))
    K.b = .5
    wallin(K, (30.8, -9.6), (21.8, -9.6), z0, zc, sign('bd_station'))
    K.b = 0.
    wallin(K, (30.8, -6.8), (30.8, -9.6), z0, zc, Tint('in_sky'))
    for a0, a1, pic in ((.85, 3.5, 'books'), (5.9, 8.55, 'goods')):   # 橱窗货架
        for v, n0 in ((.72, -.72), (1.36, -.72), (2.0, -.72)):
            N.box(a0, a1, v, v + .04, n0, -.16 if v < 1 else -.24, P('wood_l'), 0, skip='')
        for a in (a0 - .035, a1):                              # 货架侧板
            N.box(a, a + .035, .74, 2.04, -.72, -.24, P('wood_l'), 0, skip='b-')
        pc = sign(pic)
        for v, n_ in ((.76, -.55), (1.40, -.60)):
            N.box(a0 + .05, a1 - .05, v, v + .36, n_ - .12, n_, P('paper'), 0, skip='c- c+ b-')
            K.quad_pic(N.p(a0 + .05, v, n_), N.p(a1 - .05, v, n_), N.p(a1 - .05, v + .3825, n_), N.p(a0 + .05, v + .3825, n_), sign('goods' if v > 1 else pic))
    r = rnd('sta')
    for u in (1.2, 1.7, 2.4, 3.0, 6.3, 6.9, 7.6, 8.2):         # 笔筒、地球仪
        c = up(*N.p(u, 0, -.30)[:2], G + .76)
        if u in (2.4, 7.6):
            K.lathe(c, [(.08, 0), (.07, .02), (.012, .04), (.012, .09)], 8, P('brass'))
            K.lathe(c, [(0, .09), (.075, .12), (.11, .20), (.075, .28), (0, .31)], 10, P('sky'))
        else:
            K.lathe(c, [(.045, 0), (.05, .11), (.04, .11)], 8, P(r.choice(['coral', 'mint', 'wheat', 'sakura'])), smooth=False)
            for i in range(5):
                a = i * 1.26
                K.bar(c.p(math.cos(a) * .02, math.sin(a) * .02, .04), c.p(math.cos(a) * .045, math.sin(a) * .045, .20), .011, .011, P(['red', 'sky_d', 'sun', 'leaf', 'violet'][i]), 0, 'a-')
    K.lamp((26.3, -8.1, G + 2.6), '#F6F2E2', 7, 'indoor')
    indoor(False)
    # 二层
    N.win(1.0, 4.22, 1.2, 1.3, i=5, box='fl_blue')
    N.win(3.60, 4.22, 2.2, 1.3, i=1, nx=3, box='fl_mix')
    N.win(7.2, 4.22, 1.2, 1.3, i=14, box='fl_blue')
    N.win(4.05, 6.75, 1.3, 1.05, i=10, arch=.4)
    B.win(1.2, 4.22, 1.2, 1.25, i=8, shut='sky')
    B.win(5.0, 4.22, 1.2, 1.25, i=13, shut='sky')
    S.win(1.6, 4.22, 1.2, 1.25, i=0)
    S.win(6.2, 4.22, 1.2, 1.25, i=6)
    E.win(1.6, 4.22, 1.2, 1.25, i=3)
    E.win(6.0, 4.22, 1.2, 1.25, i=9)
    pk = t + sl * 4.7 - .03
    for f in (S, N):
        f.wall(g, t, W('siding'), poly=[(0, g), (9.4, g), (9.4, t - .02), (4.7, pk), (0, t - .02)], rm=P('white'), lines=[])
    for f in (E, B):
        f.wall(g, t, W('siding'), rm=P('white'), lines=[])
        f.box(-.02, f.L + .02, t - .28, t - .10, 0, .05, P('white'), 0, skip='c-')
    for f in (S, E, N, B):
        band(f, g - .06, .16, .07, 'navy')
    for i in range(4):
        corner(K, foot, i, .74 if i != 1 else .42, t - .1, .18, .045, P('white'))
    roof(K, foot, G + t, sl, 'navy', over=.58, rake=.42, gables={0, 2}, trim='white')
    pencil(K, 21.25, -6.25, G, G + 5.6)
    K.solids.append(('poly', circle(21.25, -6.25, .3, 8), 0, G + 5.))
    B.pipe(9.1, 0, 5.8)
    E.pipe(.3, 0, 5.8)
    E.ac(4.4, 3.8)
    S.ac(4.4, 3.8)
    S.meter(8.0, 1.1)
    chimney(K, 28.6, -13.2, G + 7.0, G + 9.1, .55, .5, 1)
    dress.dress(K, dict(S=S, E=E), [0, g, t], rnd('station', 'dress'))
    apron(K, foot, .42)
    K.solids.append(('poly', foot, 0, G + 8.))
    K.fard.append(dict(foot=foot, lv=[0, g, t], walls=['whitep', 'siding'], roof='navy', slope=sl, gables={0, 2}, over=.58))
    K.prop('gacha', *B.p(3.60, 0, .40)[:2], 270)
    K.prop('a_board', *N.p(3.72, 0, .74)[:2], 15)
    K.hold()


# ------------------------------------------------------------------ 住宅
def houses(K):
    D = dict
    house(K, 'W1', -20.6, -12.0, -42.4, -32.8, (3.0, 2.8), ('brick', 'cream'), 'red', .60, 'S N', yard='E', plan=D(
        E=[('door', 7.35, .34, 1.0, 2.15, D(leafc='wood', hood=True)), ('win', 1.0, 1.0, 1.9, 1.35, D(nx=3, box='fl_warm')), ('win', 4.4, 1.0, 1.5, 1.35, D(box='fl_mix', shut='wood_l')),
           ('win', 1.2, 3.12, 1.7, 2.1, D(sill=False)), ('win', 5.0, 3.95, 1.1, 1.25, D(hood='gable')), ('win', 7.6, 3.95, 1.1, 1.25, D(hood='gable')), ('balcony', .55, 3.6, 3.08, D(rail='panel', col='wood_l', laundry=2, pots=2)),
           ('pipe', 9.35, 0, 5.6), ('ac', 4.25, 3.35), ('meter', 6.25, 1.15)],
        S=[('win', 1.3, 1.0, 1.4, 1.3), ('win', 5.6, 1.0, 1.4, 1.3, D(shut='wood_l')), ('win', 3.55, 6.15, 1.5, 1.2, D(arch=.45)), ('win', 1.4, 3.95, 1.3, 1.25), ('win', 5.8, 3.95, 1.3, 1.25, D(box='fl_warm')), ('pipe', .3, 0, 5.6)],
        N=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 5.6, 1.0, 1.2, 1.1), ('win', 1.4, 3.95, 1.3, 1.25), ('win', 5.8, 3.95, 1.3, 1.25), ('ac', 4.3, 3.4), ('vent', 4.4, 2.2)],
        W=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 6., 1.0, 1.4, 1.3), ('win', 1.4, 3.95, 1.3, 1.25), ('win', 6., 3.95, 1.3, 1.25)]), chim=(-18.6, -40.4, 8.9), bandc='stone_l')
    house(K, 'W2', -20.4, -11.8, -30.2, -20.6, (3.0, 2.8), ('cream', 'whitep'), 'navy', .62, 'S N', yard='E', plan=D(
        E=[('door', 1.0, .34, 1.0, 2.15, D(leafc='teal', hood=False)), ('win', 3.4, .95, 1.6, 1.35, D(box='fl_pink')), ('win', 6.6, .95, 1.6, 1.35, D(shut='sky', box='fl_mix')),
           ('win', 1.0, 3.12, 1.6, 2.05, D(sill=False)), ('win', 4.6, 3.95, .9, 1.2, D(nx=1, hood='gable')), ('win', 6.7, 3.95, 1.5, 1.2, D(shut='sky', box='fl_warm')),
           ('balcony', .5, 3.5, 3.08, D(rail='bars', laundry=3, pots=2)), ('pipe', 9.35, 0, 5.6), ('ac', 5.45, 3.28), ('meter', 2.42, 1.15), ('awning', 3.25, 8.45, 2.84, D(cols=('sky', 'paper'), out=.9, drop=.35))],
        S=[('win', 1.2, 1.0, 1.4, 1.2), ('win', 5.4, 1.0, 1.4, 1.2, D(shut='sky')), ('win', 3.55, 6.2, 1.5, 1.2, D(arch=.4)), ('win', 1.5, 3.95, 1.3, 1.2), ('win', 5.6, 3.95, 1.3, 1.2), ('pipe', .3, 0, 5.6)],
        N=[('win', 1.2, 1.0, 1.4, 1.2), ('win', 5.4, 3.95, 1.4, 1.2), ('win', 1.4, 3.95, 1.4, 1.2), ('win', 3.55, 6.2, 1.5, 1.1), ('ac', 5.4, 1.4)],
        W=[('win', 3., 1., 1.4, 1.2), ('win', 6., 3.95, 1.4, 1.2), ('win', 2., 3.95, 1.4, 1.2)]))
    house(K, 'W3', -20.4, -11.9, 20.4, 30.0, (3.0, 2.7), ('bluep', 'siding'), 'green', .64, 'S N', yard='E', plan=D(
        E=[('door', 4.3, .34, 1.0, 2.15, D(leafc='brick', hood=True)), ('win', 1.1, .95, 1.7, 1.4, D(box='fl_blue', nx=3)), ('win', 6.7, .95, 1.7, 1.4, D(box='fl_blue', nx=3)),
           ('win', 1.2, 3.9, 1.3, 1.25, D(shut='denim')), ('win', 6.3, 3.12, 1.7, 2.0, D(sill=False)), ('balcony', 5.55, 8.75, 3.06, D(rail='bars', laundry=7, pots=2)), ('win', 4.25, 3.9, .95, 1.25, D(nx=1)),
           ('pipe', .28, 0, 5.5), ('meter', 5.75, 1.15), ('walllamp', 8.9, 2.0)],
        S=[('win', 1.2, 1.0, 1.4, 1.2), ('win', 5.6, 1.0, 1.4, 1.2, D(box='fl_mix')), ('win', 3.5, 6.0, 1.5, 1.2, D(arch=.45)), ('win', 1.4, 3.9, 1.3, 1.2, D(shut='denim')), ('win', 5.6, 3.9, 1.3, 1.2, D(shut='denim')), ('ac', 4.2, 1.2)],
        N=[('win', 1.2, 1.0, 1.4, 1.2), ('win', 5.6, 3.9, 1.3, 1.2), ('win', 1.4, 3.9, 1.3, 1.2), ('ac', 4.2, 3.4)], W=[('win', 2., 1., 1.4, 1.2), ('win', 6., 3.9, 1.4, 1.2)]), chim=(-18.4, 27.4, 8.6))
    house(K, 'W4', -20.6, -12.1, 32.6, 42.2, (3.1, 2.8), ('whitep', 'pinkp'), 'navy', .58, '', trim='white', yard='E', plan=D(
        E=[('door', 7.3, .34, 1.0, 2.15, D(leafc='navy', hood=True)), ('win', 1.0, 1.0, 1.5, 1.4, D(shut='rose', box='fl_pink')), ('win', 4.2, 1.0, 1.5, 1.4, D(shut='rose', box='fl_pink')),
           ('win', 3.2, 3.22, 2.6, 2.05, D(sill=False, nx=3)), ('win', .95, 4.05, 1.1, 1.25, D(hood='flat')), ('win', 7.5, 4.05, 1.1, 1.25, D(hood='flat')), ('balcony', 2.7, 6.3, 3.18, D(rail='iron', col='iron', laundry=None, pots=3)),
           ('pipe', 9.35, 0, 5.7), ('meter', 6.05, 1.2)],
        S=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 5.6, 1.0, 1.4, 1.3), ('win', 1.4, 4.05, 1.3, 1.2), ('win', 5.6, 4.05, 1.3, 1.2), ('ac', 4.2, 3.5), ('pipe', .3, 0, 5.7)],
        N=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 5.6, 1.0, 1.4, 1.3), ('win', 3.4, 4.05, 1.6, 1.2)], W=[('win', 2., 1., 1.4, 1.2), ('win', 6., 4.05, 1.4, 1.2)]), chim=(-18.2, 35.0, 8.7))
    house(K, 'H1', -38.6, -28.6, 7.0, 15.6, (3.0, 2.8), ('yellowp', 'whitep'), 'red', .62, 'E W', plan=D(
        S=[('door', 4.5, .34, 1.0, 2.15, D(leafc='leaf_d')), ('win', 1.2, 1.0, 1.7, 1.35, D(box='fl_warm', nx=3)), ('win', 7.0, 1.0, 1.7, 1.35, D(box='fl_warm', nx=3)), ('win', 1.3, 3.95, 1.3, 1.25, D(shut='sage')),
           ('win', 6.8, 3.12, 1.7, 2.05, D(sill=False)), ('balcony', 6.1, 9.4, 3.08, D(rail='panel', laundry=9, pots=2)), ('win', 4.3, 3.95, 1.1, 1.25), ('pipe', .3, 0, 5.6), ('meter', 5.85, 1.15), ('ac', 3.35, 3.35)],
        E=[('win', 1.2, 1.0, 1.4, 1.25), ('win', 5.6, 1.0, 1.4, 1.25), ('win', 3.6, 6.1, 1.4, 1.15, D(arch=.4)), ('win', 1.6, 3.95, 1.3, 1.2, D(shut='sage')), ('win', 5.6, 3.95, 1.3, 1.2, D(shut='sage'))],
        N=[('win', 1.4, 1.0, 1.4, 1.2), ('win', 6.4, 3.95, 1.4, 1.2)], W=[('win', 2.2, 1.0, 1.4, 1.2), ('win', 5., 3.95, 1.4, 1.2)]), chim=(-36.6, 12.6, 8.7))
    house(K, 'H2', -59.0, -48.6, 7.5, 16.0, (3.1, 2.8), ('cream', 'siding'), 'teal', .60, 'E W', plan=D(
        S=[('door', 1.2, .34, 1.0, 2.15, D(leafc='violet')), ('win', 3.6, 1.0, 1.6, 1.35, D(shut='teal', box='fl_mix')), ('win', 7.2, 1.0, 1.9, 1.35, D(nx=3, box='fl_mix')), ('win', 1.2, 4.05, 1.3, 1.25), ('win', 4.4, 4.05, 1.3, 1.25, D(hood='gable')), ('win', 7.6, 4.05, 1.3, 1.25), ('ac', 6.6, 3.5), ('pipe', 10.1, 0, 5.7), ('meter', 2.75, 1.15)],
        E=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 5.4, 1.0, 1.4, 1.3), ('win', 3.5, 4.05, 1.5, 1.3)], N=[('win', 1.4, 1.0, 1.4, 1.2), ('win', 6.4, 4.05, 1.4, 1.2)], W=[('win', 3.4, 4.05, 1.4, 1.2)]))
    house(K, 'H3', -37.0, -27.2, -15.6, -7.0, (3.0, 2.8), ('whitep', 'bluep'), 'navy', .62, 'E W', plan=D(
        N=[('door', 1.2, .34, 1.0, 2.15, D(leafc='sky_d')), ('win', 3.6, 1.0, 1.6, 1.35, D(shut='sky', box='fl_blue')), ('win', 6.9, 1.0, 1.6, 1.35, D(shut='sky', box='fl_blue')), ('win', 1.0, 3.12, 1.7, 2.05, D(sill=False)), ('balcony', .5, 3.6, 3.08, D(rail='bars', laundry=4, pots=2)), ('win', 5.0, 3.95, 1.2, 1.25), ('win', 7.4, 3.95, 1.2, 1.25), ('pipe', 9.5, 0, 5.6), ('ac', 4.4, 3.35)],
        E=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 5.4, 1.0, 1.4, 1.3), ('win', 3.6, 6.1, 1.4, 1.15, D(arch=.4)), ('win', 3.4, 3.95, 1.6, 1.25)],
        S=[('win', 1.4, 1.0, 1.4, 1.2), ('win', 6.4, 3.95, 1.4, 1.2), ('win', 6.0, 1.0, 1.4, 1.2)], W=[('win', 2.2, 1.0, 1.4, 1.2), ('win', 5., 3.95, 1.4, 1.2)]))
    house(K, 'H4', -58.0, -47.6, -16.0, -7.5, (3.0, 2.7), ('brick', 'whitep'), 'green', .62, 'E W', bandc='stone_l', plan=D(
        N=[('door', 4.7, .34, 1.0, 2.15, D(leafc='maroon')), ('win', 1.2, 1.0, 1.8, 1.35, D(nx=3, box='fl_pink')), ('win', 7.2, 1.0, 1.8, 1.35, D(nx=3, box='fl_pink')), ('win', 1.4, 3.9, 1.3, 1.25, D(shut='sage')), ('win', 4.6, 3.9, 1.3, 1.25, D(shut='sage')), ('win', 7.8, 3.9, 1.3, 1.25, D(shut='sage')), ('pipe', .3, 0, 5.5), ('meter', 6.1, 1.15)],
        E=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 5.4, 1.0, 1.4, 1.3), ('win', 3.5, 3.9, 1.5, 1.3)], S=[('win', 1.4, 1.0, 1.4, 1.2), ('win', 6.4, 3.9, 1.4, 1.2)], W=[('win', 3.4, 3.9, 1.4, 1.2)]), chim=(-55.8, -13.4, 8.6))
    house(K, 'H9', 35.6, 45.4, 7.0, 15.8, (3.0, 2.8), ('pinkp', 'whitep'), 'red', .60, 'E W', plan=D(
        S=[('door', 7.6, .34, 1.0, 2.15, D(leafc='rose_d')), ('win', 1.1, 1.0, 1.7, 1.35, D(nx=3, box='fl_pink')), ('win', 4.4, 1.0, 1.6, 1.35, D(shut='pink_d', box='fl_pink')), ('win', 1.2, 3.12, 1.7, 2.05, D(sill=False)), ('balcony', .6, 3.8, 3.08, D(rail='panel', laundry=13, pots=2)), ('win', 5.0, 3.95, 1.2, 1.25), ('win', 7.5, 3.95, 1.2, 1.25), ('pipe', 9.5, 0, 5.6), ('ac', 4.5, 3.35), ('meter', 6.7, 1.15)],
        E=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 5.6, 1.0, 1.4, 1.3), ('win', 3.7, 6.1, 1.4, 1.15, D(arch=.4)), ('win', 3.6, 3.95, 1.6, 1.25)],
        W=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 5.6, 3.95, 1.4, 1.25), ('win', 1.6, 3.95, 1.4, 1.25)], N=[('win', 1.4, 1.0, 1.4, 1.2), ('win', 6.4, 3.95, 1.4, 1.2), ('win', 6.2, 1.0, 1.4, 1.2)]), chim=(43.2, 12.8, 8.7))
    house(K, 'H11', 36.2, 46.2, -16.0, -7.2, (3.0, 2.8), ('cream', 'yellowp'), 'navy', .60, 'E W', plan=D(
        N=[('door', 4.5, .34, 1.0, 2.15, D(leafc='denim')), ('win', 1.1, 1.0, 1.7, 1.35, D(nx=3, box='fl_warm')), ('win', 6.9, 1.0, 1.7, 1.35, D(nx=3, box='fl_warm')), ('win', 1.2, 3.95, 1.3, 1.25, D(shut='denim')), ('win', 4.3, 3.95, 1.3, 1.25, D(shut='denim')), ('win', 7.4, 3.95, 1.3, 1.25, D(shut='denim')), ('pipe', 9.7, 0, 5.6), ('meter', 5.9, 1.15)],
        S=[('win', 1.2, 1.0, 1.7, 1.35), ('win', 6.0, 3.12, 1.7, 2.05, D(sill=False)), ('balcony', 5.4, 8.6, 3.08, D(rail='bars', laundry=6, pots=1)), ('win', 1.6, 3.95, 1.4, 1.25), ('win', 6.2, 1.0, 1.4, 1.2)],
        E=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 3.7, 3.95, 1.5, 1.3)], W=[('win', 1.4, 1.0, 1.4, 1.3), ('win', 5.4, 1.0, 1.4, 1.3), ('win', 3.7, 3.95, 1.5, 1.3), ('win', 3.8, 6.1, 1.3, 1.1)]))
