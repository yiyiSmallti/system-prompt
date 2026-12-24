"""有名字的地方：汐见公寓、小公园、洗衣房、诊所、花店、观测所、猫的空地、菜园、停车场。"""
from houses import *
from terrain import *

F0 = Fr()


def post4(k, x, y, z0, z1, s=.1, tex='white', b=.01, col=False, F=F0):
    k.box(F, x - s / 2, y - s / 2, z0, x + s / 2, y + s / 2, z1, tex, b, skip='zZ')
    if col:
        k.cbox(F, x - s / 2, y - s / 2, z0 - .05, x + s / 2, y + s / 2, z1)


def sign(k, W, u, v, tex, d=.05, frame='white', B=.99, scale=1., back=False):
    """挂在墙面架上的招牌：带边框的薄盒子，(u,v) 是左下角。"""
    r = k.R[tex]
    w, h = r['w'] * scale, r['h'] * scale
    k.box(W, u - .04, v - .04, 0, u + w + .04, v + h + .04, d, frame, .01, skip='' if back else 'z')
    k.quad(W.p(u, v, d + .004), W.p(u + w, v, d + .004), W.p(u + w, v + h, d + .004), W.p(u, v + h, d + .004), tex, B=B)
    return w, h


def eye(k, B, p, r):
    """黑眼珠带一点高光。"""
    k.ball(Fr(B.p(*p)), r, 10, 6, 'dark')
    s = 1 if p[0] > 0 else -1
    k.ball(Fr(B.p(p[0] + s * r * .45, p[1] - r * .55, p[2] + r * .5)), r * .42, 6, 4, 'white')


def polesign(k, x, y, z, front, tex, top=2.3, tex2=None, pole='lgray'):
    """立杆小牌。front 是牌面朝向（同 yaw_fr）。"""
    F = yaw_fr(x, y, z, front)
    k.tube([F.p(0, 0, -.05), F.p(0, 0, top + .06)], .03, 7, pole)
    W = Fr(F.p(0, -.035, 0), F.x, F.z, tuple(-c for c in F.y))
    v = top
    for t in (tex, tex2):
        if t:
            w, h = k.R[t]['w'], k.R[t]['h']
            v -= h
            sign(k, W.at(-w / 2, 0, 0), 0, v, t, .02, pole, back=True)
            v -= .12
    k.cbox(F, -.05, -.05, 0, .05, .05, 2.)


# ================================================================ 汐见公寓
AX0, AX1, AY0, AY1 = 13., 21.6, 13.5, 43.5
AZ = [.27 + 2.9 * i for i in range(5)]


def flight(k, x0, x1, y0, y1, z0, z1, tex='conc', top='g_conc'):
    """公寓外楼梯的一跑：九级，y0→y1 上行。"""
    n = 9
    r = (z1 - z0) / n
    s = 1. if y1 > y0 else -1.
    L, w = abs(y1 - y0), x1 - x0
    t = L / (n - 1)
    G = Fr((x0 if s > 0 else x1, y0, z0), (0., s, 0.), UP, (s, 0., 0.))              # x 上行、y 向上、z 横着
    for i in range(n):
        k.rect(G.p(i * t, i * r, 0), G.z, G.y, w, r, tex, a=.92)
        if i < n - 1:
            k.rect(G.p(i * t, (i + 1) * r, 0), G.z, G.x, w, t, top, 0, i * .33)
            k.box(G, i * t - .012, (i + 1) * r - .03, 0, i * t + .035, (i + 1) * r + .004, w, 'steel', skip='zZyX')
    k.quad(G.p(.12, -.02, 0), G.p(L, z1 - z0 - .2, 0), G.p(L, z1 - z0 - .2, w), G.p(.12, -.02, w), 'offwhite', ao=.75)
    for q in (.03, w - .03):                                  # 两侧梯梁
        k.beam(G.p(0, r * .4, q), G.p(L, z1 - z0 - r * .35, q), .07, .34, 'offwhite')
    a, b, c, d = (x0, y0 - s * t, z0), (x0, y1, z1), (x1, y1, z1), (x1, y0 - s * t, z0)
    k.cquad(*((d, c, b, a) if s > 0 else (a, b, c, d)))


def apartment(k):
    k.mark('公寓主体')
    F = F0
    x0, x1, y0, y1 = AX0, AX1, AY0, AY1
    H = 12.5
    cor = 23.8
    k.solid.append(rc(x0, 19.5, x1, y1))
    k.lots.append(dict(rect=(3.6, 3.85, 38., 45.4), z=Z0, ground='g_grass', id='apt'))
    pt = k.paint
    pt.append(('g_terra', rc(x0, y0, x1, 19.5), Z0))
    pt.append(('g_conc', rc(19.0, 7.5, 24.1, 13.5), Z0))
    pt.append(('g_conc', rc(x1, 13.5, 24.0, y1 + .4), Z0))
    pt.append(('g_brick', [(24., 5.2), (27.4, 3.85), (33.6, 3.85), (33.6, 6.5), (30.2, 9.5), (30.2, 26.), (24., 26.)], Z0))
    pt.append(('g_brick', rc(12.6, 4.6, 24.0, 8.0), Z0))
    pt.append(('g_brick', rc(19.2, 3.85, 24.6, 5.2), Z0))
    pt.append(('g_brick', rc(13.2, 8.0, 19.0, 13.5), Z0))
    pt.append(('g_conc', rc(33.8, 12.6, 38., 25.4), Z0))
    pt.append(('g_brick', rc(30.2, 28.6, 38., 30.6), Z0))
    pt.append(('g_brick', rc(26.6, 26., 30.2, 45.4), Z0))
    WE = [F.wall(x1, y0, x1, y1, z)[0] for z in AZ]
    WW = [F.wall(x0, y1, x0, y0, z)[0] for z in AZ]
    LL = y1 - y0
    PN = ('lace', 'lemon', 'navy', 'rose', 'blind', 'orange', 'plant', 'room', 'lace', 'lace', 'shoji')

    # ---- 东面：外廊
    for f in range(4):
        W = WE[f]
        holes = []
        for i in range(5):
            if f == 0 and i == 0:
                holes.append((.4, .0, 5.2, 2.45, .3))
                continue
            U = i * 6.
            me = f == 2 and i == 2
            r = h01('apt', f, i)
            du = U + .98
            holes.append((du - .05, 0., 1.05, 2.17))
            k.door(W, du, .95, 2.12, 'd_apt2' if me else ('d_apt1', 'd_apt3', 'd_apt2')[int(r * 3)], 'lgray', handle='lever', far=f > 0 or i > 1)
            no = 'no_%d0%d' % (f + 1, i + 1)
            k.quad(W.p(du + 1.12, 1.62, .012), W.p(du + 1.36, 1.62, .012), W.p(du + 1.36, 1.752, .012), W.p(du + 1.12, 1.752, .012), no)
            k.box(W, du + 1.19, 1.2, 0, du + 1.29, 1.38, .03, 'lgray', .006, skip='z', front=('Z', 'intercom'))
            # 管井：热水器、煤气表、电表
            k.quad(W.p(U + .1, .06, .004), W.p(U + .78, .06, .004), W.p(U + .78, 2.12, .004), W.p(U + .1, 2.12, .004), 'mgray', ao=.8)
            k.ring(W, U + .06, .02, .76, 2.14, .05, 0., .05, 'lgray', nw=0.)
            k.box(W, U + .22, 1.12, .004, U + .62, 1.76, .16, 'offwhite', skip='z', front=('Z', 'heater'))
            k.box(W, U + .28, .34, .004, U + .56, .62, .14, 'lgray', skip='z', front=('Z', 'meter_g'))
            k.box(W, U + .34, 1.84, .004, U + .52, 2.08, .1, 'lgray', skip='z', front=('Z', 'meter_e'))
            for j, c in enumerate(('copper', 'alu', 'yellow')):
                k.box(W, U + .3 + j * .1, .62 if j == 2 else .06, .03, U + .325 + j * .1, 1.12, .055, c, skip='zyY')
            # 厨房窗
            p = ('pw_blind', 'pw_lace', 'pw_plant', 'ps_frost')[int(h01('k', f, i) * 4)]
            holes.append((U + 2.75, 1.05, 1.55, .95))
            k.win(W, U + 2.75, 1.05, 1.55, .95, p, 'alu', grill=True, far=True)
            k.fan(W, U + 4.75, 2.2, 'alu')
            if (f * 5 + i) % 3 == 0:
                k.ac(W, U + 5.2, 0., 2.3, -1)
            # 门灯
            if (i + f) % 2 == 0 or me:
                G = Fr(W.p(U + 1.5, 2.66, 1.1), (1, 0, 0), (0, -1, 0), (0, 0, -1))
                k.lathe(G, [(.13, 0), (.13, .03), (.1, .06)], 10, 'white')
                k.disc(G, .1, 10, 'M_lamp', .061)
                if f and ((i + f) % 2 == 0) and i in (1, 2, 3, 4):
                    k.lamp(W.p(U + 1.5, 2.3, 1.1), rng=7, kind='indoor')
        k.wallgrid(W, LL, 2.9, 'w_cream', holes, 0., AZ[f])
        k.quad(W.p(0, 0, 0), W.p(LL, 0, 0), W.p(LL, 2.9, 0), W.p(0, 2.9, 0), 'w_cream', sink=k.far)
    # 走廊里各家的东西
    def cor_at(f, i, u, d):
        return WE[f].p(i * 6. + u, 0, d)
    k.umbrella(WE[2].p(12 + 2.25, .02, .1), 'sky')
    k.umbrella(WE[2].p(12 + 2.38, .02, .12), 'tgreen', (.05, .04, 1.))
    k.lathe(Fr(cor_at(2, 2, 2.32, .13)), [(.12, 0), (.13, .32), (.115, .32), (.1, .04), (0, .04)], 10, 'white')
    k.quad(*(WE[2].p(12 + a, .012, b) for a, b in ((.98, .55), (1.93, .55), (1.93, .08), (.98, .08))), 'f_awng')
    k.pot(cor_at(2, 2, .5, .28), .12, .2, 'white', 'l_fyellow', .4)
    k.pot(cor_at(2, 2, .78, .22), .09, .15, 'terra', 'l_tuft', .36, 30)
    for f, i, u, c, t in ((1, 1, .4, 'pink', 'terra'), (1, 3, .5, 'white', 'white'), (3, 0, 2.3, 'red', 'terra'), (3, 3, .4, 'blue', 'white'), (2, 0, .45, 'lilac', 'terra'), (2, 4, 2.3, 'yellow', 'mint'), (1, 4, .4, 'red', 'white'), (0, 2, 2.4, 'yellow', 'terra')):
        k.pot(cor_at(f, i, u, .25), .12, .2, t, 'l_f' + c, .42)
        k.pot(cor_at(f, i, u + .3, .2), .085, .14, 'terra', 'l_tuft', .3, 40)
    k.trike(Fr(cor_at(1, 2, 2.5, .5)).at(0, 0, 0, 70), 'red')
    k.shelf(Fr(cor_at(3, 1, 3.0, .8), WE[0].x, tuple(-c for c in WE[0].z), UP), 1.1, seed=5)
    k.umbrella(cor_at(1, 4, 2.3, .08), 'red')
    k.box(Fr(cor_at(3, 4, 2.45, .3)).at(0, 0, 0, 90), -.25, -.18, 0, .25, .18, .34, 'card', .01, skip='z')
    # 外廊楼板、梁、柱、天蓝栏杆
    for f in range(1, 5):
        z = AZ[f]
        k.rect((x1, y0, z), (1, 0, 0), (0, 1, 0), cor - x1, LL, 'g_conc') if f < 4 else None
        k.rect((x1, y1, z - .2), (1, 0, 0), (0, -1, 0), cor - x1, LL, 'w_white', a=.8)
        k.box(F, cor - .22, y0, z - .42, cor + (.0 if f < 4 else .2), y1, z + (.05 if f < 4 else .22), 'offwhite', .015, skip='')
        k.box(F, x1, y1 - .001, z - .2, cor - .2, y1 + .12, z + (.05 if f < 4 else .22), 'offwhite', skip='yX')
        if f < 4:
            k.box(F, x1, y0 - .02, z - .206, cor, y0 + .02, z - .02, 'offwhite', skip='Z')
            k.cbox(F, x1, y0, z - .2, cor, y1 + .12, z)
        else:
            k.rect((x1, y0 - 5.8, z + .2), (1, 0, 0), (0, 1, 0), cor + .2 - x1, LL + 5.9, 'g_conc')
        k.box(F, x1, y0, z - .3, cor + .05, y1 + .12, z + .05, 'offwhite', skip='x', sink=k.far)
    ys = [y0 + 6. * i for i in range(6)]
    for y in ys:
        k.box(F, cor - .26, y - .15, Z0 - .05, cor + .02, y + .15, AZ[4] - .2, 'w_cream', skip='zZ')
        k.box(F, cor - .3, y - .19, Z0 - .05, cor + .06, y + .19, .62, 'w_tile_gray', skip='z', top='conc')
        k.box(F, cor - .26, y - .15, Z0, cor + .02, y + .15, AZ[4], 'cream', skip='zZxY', sink=k.far)
        k.cbox(F, cor - .28, y - .17, 0, cor + .04, y + .17, AZ[4])
    for f in range(1, 4):
        z = AZ[f] + .05
        for i in range(5):
            k.rail([(cor - .1, ys[i] + .15, z), (cor - .1, ys[i + 1] - .15, z)], 1.1, 'sky', 'bars', .126, 1.9, .07)
        k.rail([(cor - .1, y1 + .05, z), (x1 + .02, y1 + .05, z)], 1.1, 'sky', 'bars', .126, 9, .07)
        k.crail((cor - .1, y0 - .1, z), (cor - .1, y1 + .1, z), 1.2, .16)
        k.crail((x1, y1 + .05, z), (cor, y1 + .05, z), 1.2, .14)
    # 一层走道
    z = AZ[0]
    k.rect((x1, 12.2, z), (1, 0, 0), (0, 1, 0), 24. - x1, y1 + .3 - 12.2, 'g_conc')
    k.box(F, 23.9, 12.2, -.05, 24.08, y1 + .4, z + .012, 'conc', .02, skip='zx')
    k.box(F, x1, y1 + .28, -.05, 23.92, y1 + .4, z + .012, 'conc', .02, skip='zyX')
    k.cbox(F, 19.4, 12.2, -.1, 24.08, 13.5, z)
    k.cbox(F, x1, 13.5, -.1, 24.08, y1 + .4, z)
    k.cquad((24.08, 12.2, z), (24.42, 12.2, Z0), (24.42, y1 + .4, Z0), (24.08, y1 + .4, z))
    k.cquad((x1, y1 + .4, z), (24.08, y1 + .4, z), (24.08, y1 + .74, Z0), (x1, y1 + .74, Z0))

    # ---- 西面：阳台
    k.mark('公寓阳台')
    bx = 11.7
    for f in range(4):
        W = WW[f]
        holes = []
        for i in range(5):
            U = 24. - 6. * i
            me = f == 2 and i == 2
            if f == 0 and i == 0:
                holes += [(U + 1.2, .85, 3.4, 1.3)]
                k.win(W, U + 1.2, .85, 3.4, 1.3, 'pw_big', 'alu', 'case', mull=(3, 1))
                continue
            r = h01('w', f, i)
            for j, du in enumerate((.45, 3.75)):
                p = 'green' if me else PN[int(h01('pd', f, i, j) * len(PN))]
                holes.append((U + du, .06, 1.8, 2.05))
                k.win(W, U + du, .06, 1.8, 2.05, 'pd_' + p, 'alu', sill=False, B=(.9 if j else .8) if me else None)
            k.prop('ac_unit', W.p(U + 3., -.06 if f else -.1, .3), W.z)
            k.box(W, U + 3.32, .2, 0, U + 3.39, 2.35, .05, 'offwhite', skip='z')
        k.wallgrid(W, LL, 2.9, 'w_cream', holes, 0., AZ[f])
        k.quad(W.p(0, 0, 0), W.p(LL, 0, 0), W.p(LL, 2.9, 0), W.p(0, 2.9, 0), 'w_cream', sink=k.far)
        for i in range(6):                                   # 分户隔板
            y = min(y1 - .03, max(y0 + .03, y0 + 6. * i))
            if f:
                k.box(F, bx + .16, y - .03, AZ[f] + .08, x0, y + .03, AZ[f] + 2.0, 'offwhite', skip='X')
                k.box(F, bx + .1, y - .045, AZ[f] - .05, bx + .17, y + .045, AZ[f] + 2.1, 'white', skip='')
        if f:
            z = AZ[f] - .06
            k.rect((bx, y0, z), (1, 0, 0), (0, 1, 0), x0 - bx, LL, 'g_conc')
            k.rect((bx, y1, z - .2), (1, 0, 0), (0, -1, 0), x0 - bx, LL, 'w_white', a=.8)
            k.box(F, bx - .04, y0 - .02, z - .24, bx + .14, y1 + .02, z + .1, 'offwhite', .015)
            for y in (y0, y1):
                k.box(F, bx + .1, y - .06 if y == y1 else y - .02, z - .208, x0, y + .02 if y == y1 else y + .06, z + .1, 'offwhite', skip='xX')
            for i in range(5):
                k.rail([(bx + .05, y0 + 6 * i + .06, z + .1), (bx + .05, y0 + 6 * i + 5.94, z + .1)], 1.0, 'sky', 'bars', .126, 1.96, .07)
            for y in (y0 + .02, y1 - .02):
                k.rail([(bx + .05, y, z + .1), (x0, y, z + .1)], 1.0, 'sky', 'bars', .126, 9, .07)
            k.box(F, bx, y0, z - .2, x0, y1, z + .1, 'offwhite', skip='X', sink=k.far)
        else:
            k.box(F, bx + .1, y0 + 6., -.05, x0, y1, .2, 'conc', .02, skip='zX', top='g_conc')
    # 顶上的雨棚板
    z = AZ[4] - .1
    k.box(F, bx - .1, y0 - .1, z, x0, y1 + .1, z + .16, 'offwhite', .015, skip='X')
    # 晾晒：每家不一样，三楼中间那户只晾两件
    LN = {(1, 0): 'sbt', (1, 2): 'ttsst', (1, 3): 'bb', (2, 0): 'stst', (2, 2): 'st', (2, 3): 'bts', (2, 4): 'tt', (3, 1): 'ssst', (3, 2): 'tbt', (3, 4): 'sbs', (1, 4): 'st'}
    for (f, i), s in LN.items():
        ya = y0 + 6. * i
        zz = AZ[f] + 1.86
        for y in (ya + .5, ya + 5.5):
            k.box(F, bx + .5, y - .02, zz - .03, x0, y + .02, zz + .01, 'alu', skip='X')
        k.clothes((bx + .62, ya + 5.7, zz), (bx + .62, ya + .3, zz), s, seed=f * 7 + i)
    FU = {(1, 1): ('f_flower', 1.), (1, 4): ('f_sky', 3.4), (2, 1): ('f_white', 1.6), (2, 3): ('f_rose', .6), (3, 0): ('f_check', 2.6), (3, 3): ('f_whale', 1.2), (3, 4): ('f_lemon', 3.2), (2, 4): ('f_dot', 4.)}
    for (f, i), (tx, du) in FU.items():
        W = F.wall(bx + .05, y1, bx + .05, y0, AZ[f])[0]
        k.futon(W, 24. - 6. * i + du, 1.05, 1.15, tx, .8, .5)
        if h01(f, i, 'two') > .4:
            k.futon(W, 24. - 6. * i + du + 1.3, 1.05, .8, 'f_white', .6, .4)
    for i in (1, 2, 3, 4):                                   # 雨水立管
        y = y0 + 6. * i + .14
        k.tube([(x0 - .07, y, AZ[4] - .1), (x0 - .07, y, .2)], .042, 6, 'offwhite', caps=False)

    # ---- 南北山墙
    k.mark('公寓山墙屋顶')
    for ax, ay, bx_, by, tag in ((x0, y0, x1, y0, 's'), (x1, y1, x0, y1, 'n')):
        L = x1 - x0
        for f in range(4):
            W = F.wall(ax, ay, bx_, by, AZ[f])[0]
            holes = []
            if tag == 's':
                if f:
                    holes += [(1.3, 1., 1.7, 1.15), (4.3, 1.2, .7, .9)]
                    k.win(W, 1.3, 1., 1.7, 1.15, PN[(f * 3 + 1) % 11], 'alu', hood=.35, hoodtex='offwhite', far=True)
                    k.win(W, 4.3, 1.2, .7, .9, 'frost', 'alu')
                    if f != 2:
                        k.ac(W, 3.65, .12, 1.9, -1, wallhung=True)
            else:
                holes += [(2.2, 1., 1.6, 1.15), (5.6, 1.2, .7, .9)]
                k.win(W, 2.2, 1., 1.6, 1.15, PN[(f * 5 + 2) % 11], 'alu', hood=.35, hoodtex='offwhite')
                k.win(W, 5.6, 1.2, .7, .9, 'frost', 'alu')
            k.wallgrid(W, L, 2.9, 'w_cream', holes, 3., AZ[f])
            k.quad(W.p(0, 0, 0), W.p(L, 0, 0), W.p(L, 2.9, 0), W.p(0, 2.9, 0), 'w_cream', sink=k.far)
            if f:
                k.box(W, -.03, -.24, 0, L + (.03 if tag == 'n' else -2.2), -.08, .045, 'offwhite', .012, skip='z')
        W = F.wall(ax, ay, bx_, by, 0)[0]
        k.tube([W.p(.3, AZ[4], .07), W.p(.3, .15, .07)], .045, 6, 'offwhite', caps=False)
        for v in (1.6, 4.6, 7.6, 10.4):
            k.box(W, .23, v, 0, .37, v + .03, .13, 'offwhite', skip='z')
    # 勒脚
    for a, b in (((x0, y1), (x0, y0)), ((x0, y0), (19.4, y0)), ((x1, y1), (x0, y1))):
        W, L = F.wall(*a, *b, 0)
        k.box(W, 0, 0, 0, L, .5, .05, 'w_tile_gray', skip='z', top='conc')
    # 屋顶
    k.flatroof(F, rc(x0, y0, x1, y1), H, .55, 'w_cream', 'offwhite')
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        W, L = F.wall(*a, *b, AZ[4])
        k.wallgrid(W, L, H - AZ[4], 'w_cream', (), 0, 1., lines=False)
        k.quad(W.p(0, 0, 0), W.p(L, 0, 0), W.p(L, H - AZ[4], 0), W.p(0, H - AZ[4], 0), 'w_cream', sink=k.far)
    zr = H - .55
    G = F.at(15., 35.5, zr)                                  # 水箱
    for x in (.1, 1.9):
        for y in (.1, 1.4, 2.7):
            k.box(G, x - .06, y - .06, 0, x + .06, y + .06, .9, 'steel', skip='zZ')
        k.beam(G.p(x, 0, .95), G.p(x, 2.8, .95), .12, .14, 'steel')
    k.box(G, 0, 0, 1.02, 2., 2.8, 2.75, 'w_panel', .0, skip='z')
    k.box(G, -.05, -.05, 2.75, 2.05, 2.85, 2.83, 'skyl', .02, skip='z')
    k.cyl(G.at(.6, .7, 0), .28, 2.83, 2.95, 10, 'skyl')
    k.tube([G.p(1.4, 0, 1.2), G.p(1.4, -.4, 1.2), G.p(1.4, -.4, .1), G.p(1.4, -1.6, .1)], .05, 7, 'skyl')
    for x in (.35, .75):
        k.tube([G.p(x, 2.9, 0), G.p(x, 2.9, 2.9)], .016, 5, 'steel')
    for i in range(8):
        k.beam(G.p(.35, 2.9, .3 + i * .33), G.p(.75, 2.9, .3 + i * .33), .022, .022, 'steel', skip='xX')
    k.box(G, 0, 0, 1., 2., 2.8, 2.8, 'offwhite', skip='z', sink=k.far)
    G = F.at(17.2, 22., zr)                                  # 楼梯间小屋
    k.box(G, 0, 0, 0, 2.6, 3., 2.3, 'w_cream', skip='zZ')
    k.box(G, -.12, -.12, 2.3, 2.72, 3.12, 2.44, 'offwhite', .02)
    k.box(G, 0, 0, 0, 2.6, 3., 2.44, 'cream', skip='z', sink=k.far)
    W = Fr(G.p(2.6, 0, 0), G.y, G.z, G.x)
    k.door(W, 1., .85, 1.95, 'd_grey', handle='lever', far=False)
    k.antenna((18.4, 23.4, zr + 2.4), 20)
    for y in (17., 28.5, 41.):
        k.cyl(F.at(16., y, 0), .14, zr, zr + .55, 10, 'alu')
        k.lathe(F.at(16., y, zr + .55), [(.22, 0), (.22, .06), (0, .14)], 10, 'alu')
    k.dish(F.wall(x0, 38., x0, 37., AZ[3])[0].at(0, 0, -1.3), .5, 1.8)

    # ---- 楼梯塔
    k.mark('公寓楼梯')
    tx0, tx1, ty0, ty1 = 19.4, 23.8, 7.9, 13.5
    k.box(F, tx0, 12.2, -.05, x1, ty1, AZ[0], 'conc', 0, skip='zY', top='g_conc')
    for f in range(3):
        z, zm, z2 = AZ[f], AZ[f] + 1.45, AZ[f + 1]
        flight(k, 19.55, 21.5, 12.2, 9.6, z, zm)
        flight(k, 21.7, 23.6, 9.6, 12.2, zm, z2)
        k.box(F, tx0 + .008, ty0 + .008, zm - .2, tx1 - .008, 9.594, zm, 'offwhite', .012, top='g_conc')
        k.box(F, tx0 + .008, 12.206, z2 - .212, tx1 - .008, ty1, z2, 'offwhite', .012, skip='Y', top='g_conc')
        k.cbox(F, tx0, ty0, zm - .2, tx1, 9.6, zm)
        k.cbox(F, tx0, 12.2, z2 - .2, tx1, ty1, z2)
        # 栏杆
        a, b = z + .16, zm
        for x in (19.5, 21.46):
            k.rail([(x, 12.15, z + .1), (x, 9.6, zm + .1)], 1., 'sky', 'bars', .13, 9, .07, far=False, ends=False)
        for x in (21.74, 23.66):
            k.rail([(x, 9.6, zm + .1), (x, 12.2, z2 + .1)], 1., 'sky', 'bars', .13, 9, .07, far=False, ends=False)
        k.rail([(19.5, 9.55, zm), (19.5, 8.1, zm)], 1.08, 'sky', 'bars', .13, 9, .07)
        k.rail([(21., 8., zm), (23.6, 8., zm)], 1.08, 'sky', 'bars', .13, 9, .07)
        k.rail([(23.7, 8.1, zm), (23.7, 9.55, zm)], 1.08, 'sky', 'bars', .13, 9, .07)
        k.rail([(19.5, 13.4, z2), (19.5, 12.25, z2)], 1.08, 'sky', 'bars', .13, 9, .07)
        k.rail([(23.7, 12.25, z2), (23.7, 13.35, z2)], 1.08, 'sky', 'bars', .13, 9, .07)
        k.crail((19.5, 12.2, z), (19.5, 9.6, zm), 1.2)
        k.crail((21.6, 12.2, z), (21.6, 9.6, zm), 1.2, .2)
        k.crail((21.6, 9.6, zm), (21.6, 12.2, z2), 1.2, .2)
        k.crail((23.7, 9.6, zm), (23.7, 12.2, z2), 1.2)
        for P in (((19.5, 9.6), (19.5, 7.9)), ((19.5, 8.), (23.7, 8.)), ((23.7, 7.9), (23.7, 9.6))):
            k.crail((*P[0], zm), (*P[1], zm), 1.2)
        for P in (((19.5, 13.5), (19.5, 12.2)), ((23.7, 12.2), (23.7, 13.5))):
            k.crail((*P[0], z2), (*P[1], z2), 1.2)
    k.rail([(19.5, 12.28, AZ[3]), (21.5, 12.28, AZ[3])], 1.08, 'sky', 'bars', .13, 9, .07)
    k.crail((19.4, 12.25, AZ[3]), (21.6, 12.25, AZ[3]), 1.2)
    zt = AZ[4]
    for x, y in ((tx0, ty0), (tx1 - .24, ty0), (tx1 - .24, 9.6), (tx0, 9.6), (tx0, 12.96), ):
        k.box(F, x, y, Z0 - .05, x + .24, y + .24, zt, 'w_cream', skip='zZ')
        k.cbox(F, x, y, 0, x + .24, y + .24, zt)
    k.box(F, tx0, ty0, Z0, tx1, ty0 + .1, zt, 'cream', skip='zZ', sink=k.far)
    k.box(F, tx1 - .1, ty0, Z0, tx1, ty1, zt, 'cream', skip='zZ', sink=k.far)
    k.box(F, tx0 - .2, ty0 - .2, zt - .1, tx1 + .2, ty1, zt + .22, 'offwhite', .02, skip='Y')
    k.box(F, tx0 + .24, ty0 + .02, Z0 - .05, 20.96, ty0 + .2, zt, 'w_cream', skip='zZ')           # 挂招牌的一片墙
    k.cbox(F, tx0, ty0, 0, 20.96, ty0 + .2, zt)
    W = F.wall(tx0, ty0 + .02, tx1, ty0 + .02, 0)[0]
    # 竖招牌：从南墙挑出，两面都有
    for zz in (5.35, 8.25):
        k.box(F, 20.1, ty0 - .32, zz, 20.16, ty0 + .02, zz + .06, 'steel')
    k.box(F, 20.0, ty0 - 1.14, 5.15, 20.26, ty0 - .3, 8.27, 'white', .02)
    for s in (1, -1):
        G = Fr((20.26 + .004, ty0 - 1.12, 5.2), (0, 1, 0), (0, 0, 1), (1, 0, 0)) if s > 0 else Fr((20. - .004, ty0 - .32, 5.2), (0, -1, 0), (0, 0, 1), (-1, 0, 0))
        k.quad(G.p(0, 0, 0), G.p(.8, 0, 0), G.p(.8, 3.02, 0), G.p(0, 3.02, 0), 'sg_apt', B=.97)
    k.lamp((20.1, ty0 - .8, 6.5), '#FFF1D0', 7, 'neon')
    W = F.wall(tx0, ty0 + .02, tx1, ty0 + .02, 0)[0]          # 每层一条竖窗，底下消火栓和门灯
    for f in range(3):
        k.win(W, 1.0, AZ[f] + 1.45 + .42, .36, 1.62, 'ps_frost', 'white', 'fix', hood=.16, hoodtex='offwhite')
    k.box(W, .46, .62, 0, 1.12, 1.3, .14, 'red', .02, skip='z')
    k.ring(W.at(0, 0, .14), .5, .66, .58, .6, .03, 0., .008, 'white', nw=0.)
    k.disc(W.at(.79, .96, .142), .13, 12, 'white', .004)
    k.disc(W.at(.79, .96, .142), .075, 10, 'red', .008)
    k.wlamp(W, .79, 1.62)
    k.box(W, -.02, .0, 0, 1.6, .5, .05, 'w_tile_gray', skip='z', top='conc')
    # 梯下封起来的储物间
    G = F.wall(tx1 - .1, ty0 + .2, tx1 - .1, 11.4, 0)[0]
    k.poly(G, [(0, Z0), (3.3, Z0), (3.3, 2.4), (1.5, 1.52), (0, 1.52)], 'w_cream', 0, 0)
    k.box(G, .45, Z0 + .02, 0, 1.25, 1.42, .03, 'lgray', .01, skip='z')
    G2 = F.wall(tx1 - .1, 11.4, 21.62, 11.4, 0)[0]
    k.quad(G2.p(0, Z0, 0), G2.p(2.08, Z0, 0), G2.p(2.08, 2.45, 0), G2.p(0, 2.45, 0), 'cream')
    G3 = F.wall(20.96, ty0 + .05, tx1, ty0 + .05, 0)[0]
    k.quad(G3.p(0, Z0, 0), G3.p(tx1 - 20.96, Z0, 0), G3.p(tx1 - 20.96, 1.54, 0), G3.p(0, 1.54, 0), 'cream')
    k.box(G3, 0, 0, 0, tx1 - 20.96, .5, .045, 'w_tile_gray', skip='z', top='conc')
    for u in (.42, 1.62):
        k.box(G3, u, .78, 0, u + .66, 1.22, .03, 'offwhite', .008, skip='z', front=('Z', 'louver'))
    for i, (u, c, t) in enumerate(((.3, 'fpink', 'terra'), (.72, 'fyellow', 'white'), (1.26, 'tuft', 'terra'), (1.9, 'fwhite', 'mint'), (2.34, 'fpink', 'terra'))):
        k.pot(G3.p(u, Z0, .24 + .05 * (i % 2)), .15 - .02 * (i % 2), .24, t, 'l_' + c, .46, 40 * i)
    G4 = F.wall(19.45, 11.5, 19.45, ty0 + .2, 0)[0]
    k.poly(G4, [(0, Z0), (3.4, Z0), (3.4, 1.52), (1.9, 1.52), (0, .45)], 'w_cream', 0, 0)
    k.cbox(F, tx0, ty0, -.1, tx1, 9.6, 1.6)
    k.cbox(F, 21.6, 9.6, -.1, tx1, 11.45, 1.9)

    # ---- 一层门厅
    k.mark('公寓门厅')
    zf, zc = AZ[0], AZ[1] - .32
    k.rect((x0 + .2, y0 + .2, zf), (1, 0, 0), (0, 1, 0), x1 - x0 - .2, 5.8, 'g_terra')
    k.box(F, x0 + .2, y0 + .2, -.05, x1 + .01, 19.5, zf, 'conc', skip='zxyYZ')
    k.rect((x0 + .2, 19.5, zc), (1, 0, 0), (0, -1, 0), x1 - x0 - .2, 5.8, 'w_white', a=.86)
    for a, b, t in (((x0 + .2, 19.5), (x1, 19.5), 'w_white'), ((x1, y0 + .2), (x0 + .2, y0 + .2), 'w_white'), ((x0 + .2, y0 + .2), (x0 + .2, 19.5), 'w_tile_brick')):
        W, L = F.wall(*a, *b, zf)
        hs = [(1.2, .85, 3.4, 1.3, .11)] if t == 'w_tile_brick' else ()
        if hs:
            k.wallgrid(W, L, zc - zf, t, hs, 0, 0)
        else:                                                 # 两面长墙：下半截红砖墙裙，木压条
            k.wallgrid(W, L, .92, 'w_tile_brick')
            k.wallgrid(W.at(0, .92, 0), L, zc - zf - .92, t)
            k.box(W, 0, .89, 0, L, .95, .022, 'wm', .006, skip='z')
        if hs:
            Q = W.at(1.2, .85, -.11)
            k.quad(Q.p(0, 0, 0), Q.p(3.4, 0, 0), Q.p(3.4, 1.3, 0), Q.p(0, 1.3, 0), 'pw_big', B=.5)
            k.ring(Q, -.02, -.02, 3.44, 1.34, .06, 0., .04, 'alu', out=False)
            for a in (3.4 / 3, 6.8 / 3):
                k.box(Q, a - .025, .03, 0, a + .025, 1.27, .035, 'alu', skip='zyY')
            k.box(W, 1.12, .81, -.1, 4.68, .852, .1, 'wl', .01)
        k.box(W, 0, 0, 0, L, .12, .02, 'dgray', skip='z')
    W = F.wall(x1 - .3, 19.5, x1 - .3, y0 + .2, zf)[0]           # 门洞里侧
    for u, v, w, hh in ((0, 0, .4, zc - zf), (5.6, 0, .2, zc - zf), (.4, 2.45, 5.2, zc - zf - 2.45)):
        k.rect(W.p(u, v, 0), W.x, W.y, w, hh, 'w_white')
    W, L = F.wall(x1, y0 + .2, x0 + .2, y0 + .2, zf)          # 南墙：镶框的全景图、琴课和读书会海报、挂钟、伞架
    w, h = k.R['pr_pano']['w'] * 1.5, k.R['pr_pano']['h'] * 1.5
    k.box(W, 1.0, 1.22, 0, 1.0 + w + .12, 1.22 + h + .12, .04, 'wm', .01, skip='z')
    k.quad(W.p(1.06, 1.28, .043), W.p(1.06 + w, 1.28, .043), W.p(1.06 + w, 1.28 + h, .043), W.p(1.06, 1.28 + h, .043), 'pr_pano')
    for u, n in ((4.15, 'nt_piano'), (4.62, 'nt_kid')):
        k.box(W, u - .02, 1.26, 0, u + .37, 1.75, .015, 'offwhite', skip='z')
        k.quad(W.p(u + .01, 1.28, .018), W.p(u + .34, 1.28, .018), W.p(u + .34, 1.724, .018), W.p(u + .01, 1.724, .018), n)
    C = W.at(5.75, 1.92, 0)
    k.lathe(C, [(.17, 0), (.17, .04), (.15, .045), (0, .045)], 18, 'white', texs=['wm', 'wm', 'white'])
    k.beam(C.p(0, 0, .05), C.p(.06, .07, .05), .012, .006, 'dark')
    k.beam(C.p(0, 0, .05), C.p(-.02, .115, .05), .009, .006, 'dark')
    k.box(W, 5.35, 0, .04, 6.15, .06, .3, 'dgray', .01, skip='z')
    for z in (.05, .29):
        k.tube([W.p(5.37, .04, z), W.p(5.37, .56, z), W.p(6.13, .56, z), W.p(6.13, .04, z)], .012, 5, 'steel', caps=False)
    for u, c in ((5.5, 'sky'), (5.72, 'red'), (6.0, 'tgreen')):
        k.umbrella(W.p(u, .06, .17), c, (.04, .03, 1.))
    k.cbox(F, x0, y0, -.1, x1, y0 + .2, zc)
    k.cbox(F, x0, y0, -.1, x0 + .2, 19.5, zc)
    k.cbox(F, x0, 19.5, -.1, x1, y1, H)
    k.cbox(F, x0, y0, zc, x1, 19.5, H)
    k.cbox(F, x1 - .3, y0, 0, x1, y0 + .4, zc)
    k.cbox(F, x1 - .3, 19.1, 0, x1, 19.5, zc)
    k.cbox(F, x0 + .2, y0 + .2, -.1, x1, 19.5, zf)
    for f in range(1, 4):
        k.cbox(F, bx, y0, AZ[f] - .3, x0, y1, AZ[f] + 1.1)
    W, L = F.wall(x0 + .2, 19.5, x1, 19.5, zf)               # 信箱墙
    u0 = 4.1
    k.box(W, u0 - .08, .5, 0, u0 + 5 * .44 + .08, .5 + 4 * .33 + .1, .3, 'alu', .012, skip='z')
    for f in range(4):
        for i in range(5):
            a, b = u0 + i * .44 + .02, .56 + (3 - f) * .33
            t = 'mbox_y' if (f, i) == (2, 2) else 'mbox'
            k.quad(W.p(a, b, .305), W.p(a + .4, b, .305), W.p(a + .4, b + .25, .305), W.p(a, b + .25, .305), t)
            if not (f == 0 and i == 0):
                no = 'no_%d0%d' % (f + 1, i + 1)
                k.quad(W.p(a + .14, b + .255, .306), W.p(a + .26, b + .255, .306), W.p(a + .26, b + .315, .306), W.p(a + .14, b + .315, .306), no)
    k.box(W, u0 + 5 * .44 + .3, .9, 0, u0 + 5 * .44 + 1.1, 1.75, .04, 'wm', .01, skip='z')
    for i, n in enumerate(('nt_maint', 'nt_fire')):
        a = u0 + 5 * .44 + .36 + i * .36
        k.quad(W.p(a, 1.1, .045), W.p(a + .31, 1.1, .045), W.p(a + .31, 1.52, .045), W.p(a, 1.52, .045), n)
    k.box(W, .7, .92, 0, 3.3, 2.0, .04, 'wm', .01, skip='z')  # 住户公告板
    k.quad(W.p(.76, .98, .042), W.p(3.24, .98, .042), W.p(3.24, 1.94, .042), W.p(.76, 1.94, .042), 'tgreen')
    for i, (n, w, h) in enumerate((('nt_clean', .33, .444), ('nt_ai', .33, .444), ('nt_fes', .33, .444), ('nt_cat', .33, .444), ('nt_kid', .33, .444))):
        a, b = .86 + i * .47, 1.3 + .12 * ((i * 2) % 3 - 1)
        k.quad(W.p(a, b, .046), W.p(a + w, b, .046), W.p(a + w, b + h, .046), W.p(a, b + h, .046), n)
    k.box(W, 1.2, 0, 0, 2.8, .42, .34, 'wm', .015, skip='z')
    k.box(W, 1.16, .42, 0, 2.84, .46, .38, 'wl', .01, skip='z')
    k.pot(W.p(3.55, 0, .3), .15, .28, 'white', 'l_bush', .85)
    W, L = F.wall(x0 + .2, y0 + .2, x0 + .2, 19.5, zf)
    k.box(W, .1, .0, 0, .5, .8, .3, 'red', .02, skip='z')
    for y in (15.2, 17.9):
        G = Fr((17.6, y, zc), (1, 0, 0), (0, -1, 0), (0, 0, -1))
        k.box(G, -.6, -.1, 0, .6, .1, .05, 'white', .01, skip='z')
        k.quad(G.p(-.56, -.07, .052), G.p(.56, -.07, .052), G.p(.56, .07, .052), G.p(-.56, .07, .052), 'M_lamp')
    k.lamp((17.6, 16.5, zc - .3), '#FFF1D0', 8, 'indoor')
    k.prop('bins', (15.2, 13.7 + .3, zf), (0, 1))
    k.prop('bench_wood', (14.0, 17.6, zf), (1, 0))
    k.prop('planter', (20.6, 14.05, zf), (0, 1))

    # ---- 院子
    k.mark('公寓院子')
    # 自动售货机：贴南墙，朝主街
    k.prop('vending_a', (14.5, y0 - .45, Z0), (0, -1))
    k.prop('vending_b', (15.75, y0 - .45, Z0), (0, -1))
    k.prop('bins', (17.1, y0 - .35, Z0), (0, -1))
    W = F.wall(x0, y0, 19.4, y0, 0)[0]
    k.box(W, .75, 2.32, 0, 4.9, 2.4, .85, 'offwhite', .015, skip='z')
    sign(k, W, 2.4, 2.46, 'sg_vend', .06, 'sky')
    k.lamp((15.2, 12.6, 1.6), '#DDF0FF', 5, 'neon')
    # 自行车棚：弧顶
    bx0, bx1, by0, by1 = 35.2, 37.7, 13., 25.
    for y in (13.2, 16.1, 19., 21.9, 24.8):
        k.tube([(bx1 - .1, y, Z0), (bx1 - .1, y, 1.9), (bx1 - .25, y, 2.2), (bx1 - .9, y, 2.4), (bx0 + .2, y, 2.28)], .045, 7, 'white')
        k.box(F.at(bx1 - .1, y, Z0), -.1, -.1, 0, .1, .1, .05, 'conc', skip='z')
        k.cbox(F, bx1 - .16, y - .06, 0, bx1 - .04, y + .06, 2.)
    arc = [(bx1 + .02, 2.02), (bx1 - .2, 2.28), (bx1 - .9, 2.46), (bx1 - 1.7, 2.43), (bx0, 2.28)]
    for i in range(4):
        (xa, za), (xb, zb) = arc[i], arc[i + 1]
        k.quad((xa, by0, za), (xa, by1, za), (xb, by1, zb), (xb, by0, zb), 'glass')
        k.quad((xb, by0, zb - .012), (xb, by1, zb - .012), (xa, by1, za - .012), (xa, by0, za - .012), 'glass')
        k.beam((xa, by0, za - .03), (xa, by1, za - .03), .04, .05, 'white')
    k.beam((bx0, by0, 2.27), (bx0, by1, 2.27), .06, .09, 'white')
    k.box(F, bx0, by0, 2.2, bx1, by1, 2.45, 'skyl', skip='z', sink=k.far)
    for i in range(4):
        k.prop('bike_rack', (36.75, 14.6 + i * 2.95, Z0), (-1, 0))
    for i, y in enumerate((13.7, 14.5, 15.4, 17., 18.2, 20., 20.8, 22.9, 24.)):
        k.prop('bike_a' if i % 3 else 'bike_b', (36.45, y, Z0), (-1, .06 * (i % 3 - 1)))
    # 临街矮墙、院名石、绿篱
    for a, b in ((3.7, 5.3), (8.7, 12.4), (24.6, 27.2), (36.55, 37.95)):
        k.gwall(F, a, 3.95, b, 3.95, 'low', .5)
        k.hedge(F, a + .1, 4.05, b - .1, 4.05, .34)
    k.gwall(F, 12.4, 3.95, 19.2, 3.95, 'low', .5)
    k.hedge(F, 12.5, 4.05, 19.1, 4.05, .34)
    G = F.at(27.5, 4.4, Z0)
    k.box(G, -.05, -.18, -.05, 1.75, .18, 1.02, 's_rubble', skip='z', top='conc')
    k.box(G, -.12, -.24, 1.02, 1.82, .24, 1.12, 'conc', .02)
    W = F.wall(27.5, 4.22, 29.2, 4.22, Z0)[0]
    k.quad(W.p(.2, .42, .012), W.p(1.5, .42, .012), W.p(1.5, .77, .012), W.p(.2, .77, .012), 'pr_aptstone')
    k.cbox(F, 27.4, 4.2, 0, 29.3, 4.6, 1.2)
    # 西边花园：底层各家的小院
    k.gwall(F, 3.7, 45.3, 3.7, 4.05, 'low', .5)
    k.hedge(F, 3.8, 45.2, 3.8, 4.2, .34)
    for i in range(1, 5):
        ya, yb = y0 + 6 * i, y0 + 6 * i + 6
        k.gwall(F, 8.6, yb - .05, 8.6, ya + .05, ('wood', 'rail', 'wood', 'slat')[i - 1], 1.15, col=False)
        k.gwall(F, 11.7, ya, 8.7, ya, 'wood', 1.15, col=False)
        pt.insert(0, (('g_grass', 'g_gravel', 'g_soil', 'g_deck')[i - 1], rc(8.6, ya, 11.8, yb), Z0))
    k.gwall(F, 8.7, y1, 11.7, y1, 'wood', 1.15, col=False)
    k.shelf(F.at(9.2, 24.6, Z0).at(0, 0, 0, 90), 1.1, seed=2)
    k.dryer(F.at(9.4, 26.2, Z0).at(0, 0, 0, 90), 2.2, 'tb', 4)
    for i in range(3):
        for j in range(5):
            G = F.at(9.3 + i * .75, 32. + j * 1.0, Z0)
            k.card(G.at(0, 0, 0, 30 * j), .5, .4, 'l_veg', g=(0, 0, .2, .2))
            k.card(G.at(0, 0, 0, 30 * j + 90), .5, .4, 'l_veg', g=(0, 0, .2, .2))
    k.cbox(F, 8.5, 19.4, -.1, x0, y1 + .1, 1.3)
    for id, x, y in (('sakura_a', 6.2, 9.4), ('tree_green_a', 6.1, 24.5), ('sakura_young', 6., 33.), ('tree_green_b', 6.1, 41.2), ('sakura_b', 33.4, 33.6), ('sakura_a', 27.2, 38.2) , ('sakura_c', 34.8, 8.1)):
        k.prop(id, (x, y, Z0), (h01(x) - .5, h01(y) - .5))
    for x, y in ((5.2, 15.), (7.4, 17.8), (5., 29.5), (7.5, 36.5), (10.2, 11.4), (36.6, 27.2), (36.8, 33.4), (25.4, 42.6), (31.6, 40.6), (25.3, 34.4)):
        k.prop('bush_round', (x, y, Z0), (0, -1), .9 + .3 * h01(x, y))
    for x, y, d in ((26.8, 30.8, (1, 0)), (26.8, 34.8, (1, 0)), (32.0, 16.4, (-1, 0)), (32.0, 21.4, (-1, 0))):
        k.prop('bench_wood', (x, y, Z0), d)
    k.decal(F, 28.4, 14.8, 1.1, 2.6, 'l_chalk', Z0 + .012, -8)
    k.decal(F, 28.9, 18.3, 2.2, 1.43, 'l_chalk2', Z0 + .012, 10)
    for x, y in ((29.2, 7.4), (27.3, 22.7), (31.4, 32.2), (28.6, 36.9), (6.8, 8.2), (33.6, 9.6)):
        k.decal(F, x, y, 2., 2., 'l_petals', Z0 + .014, 70 * h01(x))
    k.gwall(F, 38., 45.3, 38., 31., 'rail', 1.1)
    k.gwall(F, 38., 28.2, 38., 25.6, 'rail', 1.1)
    k.gwall(F, 38., 25.6, 38., 12.4, 'rail', 1.1)
    k.gwall(F, 38., 12.4, 38., 4.05, 'rail', 1.1)
    k.gwall(F, 30.6, 45.35, 38., 45.35, 'rail', 1.1)
    k.gwall(F, 3.8, 45.35, 26.4, 45.35, 'rail', 1.1)
    for x in (26.5, 30.5):
        k.post(F, x, 45.35, 1.3, .3, 's_brick')
        k.cbox(F, x - .15, 45.2, -.1, x + .15, 45.5, 1.4)
    for y in (28.25, 30.95):
        k.post(F, 38., y, 1.3, .3, 's_brick')
        k.cbox(F, 37.85, y - .15, -.1, 38.15, y + .15, 1.4)
    k.prop('planter', (24.55, 28.3, Z0), (1, 0))
    k.prop('planter', (24.55, 40.2, Z0), (1, 0))
    k.prop('pots', (24.6, 19.6, Z0), (1, 0))


# ================================================================ 小公园
def park(k):
    k.mark('公园')
    F = F0
    X0, X1, Y0, Y1 = 40.4, 72.5, 3.95, 45.3
    pt = k.paint
    k.lots.append(dict(rect=(X0, Y0, X1, Y1), z=Z0, ground='g_grass', id='park'))
    pit = [(44.2 + 2.6 * math.cos(t) * 1.15 + 2.2, 20. + 2.2 * math.sin(t)) for t in (TAU * i / 14 for i in range(14))]
    pt.insert(0, ('g_sand', pit, Z0))
    pt.append(('g_dirt', [(43., 8.2), (62.5, 8.2), (66.5, 11.5), (66.8, 21.), (63., 25.6), (45., 25.6), (41.6, 22.5), (41.6, 10.)], Z0))
    pt.append(('g_flag', [(52.6, 3.15), (57.4, 3.15), (56.6, 8.2), (53.4, 8.2)], Z0))
    pt.append(('g_flag', [(53.6, 25.6), (55.6, 25.6), (56., 33.), (56.4, 45.6), (54.2, 45.6), (54., 33.)], Z0))
    pt.append(('g_flag', [(39.6, 28.4), (54., 29.6), (54., 31.4), (39.6, 30.4)], Z0))
    pt.append(('g_flag', rc(43.4, 32.2, 51., 37.2), Z0))
    k.gwall(F, X0 + .05, Y0, 52.4, Y0, 'low', .5)
    k.gwall(F, 57.6, Y0, X1 - .05, Y0, 'low', .5)
    k.hedge(F, 40.6, Y0 + .1, 52., Y0 + .1, .34)
    k.hedge(F, 58., Y0 + .1, 72.3, Y0 + .1, .34)
    k.gwall(F, X1, Y0, X1, Y1, 'mesh', 1.25)
    k.gwall(F, X0, 28.3, X0, Y0 + .1, 'low', .5)
    k.gwall(F, X0, Y1, X0, 30.6, 'low', .5)
    k.hedge(F, X0 + .1, 28., X0 + .1, 4.4, .34)
    k.hedge(F, X0 + .1, 45., X0 + .1, 31., .34)
    k.gwall(F, X0, Y1, 54., Y1, 'mesh', 1.2)
    k.gwall(F, 56.6, Y1, X1, Y1, 'mesh', 1.2)
    # 门口：石柱、公园名、车挡
    for x in (52.4, 57.6):
        k.post(F, x, Y0, 1.5, .5, 's_rubble', lamp=True)
        k.cbox(F, x - .25, Y0 - .25, -.1, x + .25, Y0 + .25, 1.6)
    G = F.at(49.4, 5.2, Z0)
    for x in (.15, 1.55):
        k.box(G, x - .06, -.05, -.05, x + .06, .05, 1.75, 'wm', .012, skip='z')
    W = Fr(G.p(.1, -.055, 0), G.x, G.z, tuple(-c for c in G.y))
    sign(k, W, 0, .85, 'pr_park', .04, 'wd', back=True)
    k.box(G, -.05, -.14, 1.72, 1.75, .14, 1.8, 'wd', .015)
    k.cbox(F, 49.4, 5.1, 0, 51.1, 5.3, 1.8)
    for x in (53.7, 55.3):
        k.tube([(x - .35, 5.4, Z0), (x - .35, 5.4, .8), (x - .22, 5.4, .95), (x + .22, 5.4, .95), (x + .35, 5.4, .8), (x + .35, 5.4, Z0)], .035, 7, 'yellow', caps=False)
        k.cbox(F, x - .38, 5.36, 0, x + .38, 5.44, 1.)
    # 沙坑：木桩围边、小铲和桶、沙堡
    n = len(pit)
    for i in range(n):
        a, b = pit[i], pit[(i + 1) % n]
        for t in (.0, .5):
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            k.cyl(F.at(x, y, 0), .15, 0, .3 + .05 * ((i * 2 + int(t * 2)) % 3), 8, 'wl', b=.02)
    k.lathe(F.at(46.9, 20.4, Z0), [(.5, 0), (.34, .16), (.3, .3), (.2, .3), (.17, .46), (0, .47)], 12, 'fg_sand')
    for a in range(4):
        k.cyl(F.at(46.9 + .36 * math.cos(a * 1.57 + .5), 20.4 + .36 * math.sin(a * 1.57 + .5), Z0), .09, .1, .34, 8, 'fg_sand')
    k.bucket((45.5, 19.3, Z0), .12, .17, 'red', 'fg_sand')
    k.beam((45.9, 18.9, Z0 + .02), (46.25, 19.1, Z0 + .05), .03, .02, 'yellow')
    k.box(F.at(45.8, 18.84, Z0, 30), -.08, -.05, .0, .06, .05, .02, 'yellow')
    # 滑梯：台子、四根立柱、梯子、弧形滑板、小屋顶
    G = F.at(51.2, 21.4, Z0, 180)                             # 滑面朝南：架的 y 往外是滑行方向的反面
    ph = 1.75
    for x in (-.55, .55):
        for y in (-.55, .55):
            post4(k, x, y, -.05, 2.95, .09, 'yellow', .01, F=G)
    k.box(G, -.62, -.62, ph - .1, .62, .62, ph, 'sky', .02, top='g_rubber')
    k.lathe(G.at(0, 0, 0, 45), [(1.02, 2.9), (0, 3.55)], 4, 'red', False)
    k.lathe(G.at(0, 0, 0, 45), [(0, 2.88), (1.02, 2.86), (1.02, 2.9)], 4, 'red', False)
    for x in (-.55, .55):
        for z in (ph + .45, ph + .85):
            k.tube([G.p(x, -.55, z), G.p(x, .55, z)], .022, 6, 'white')
        k.quad(G.p(x, -.5, ph + .08), G.p(x, .5, ph + .08), G.p(x, .5, ph + .42), G.p(x, -.5, ph + .42), 'mint')
        k.quad(G.p(x, .5, ph + .08), G.p(x, -.5, ph + .08), G.p(x, -.5, ph + .42), G.p(x, .5, ph + .42), 'mint')
    prof = [(0, 0), (.25, -.05), (1.2, -.78), (2.1, -1.36), (2.55, -1.5), (2.95, -1.52)]          # 滑板
    for (a, za), (b, zb) in zip(prof, prof[1:]):
        ya, yb = .6 + a, .6 + b
        for (s0, z0), (s1, z1) in (((-.34, .2), (-.3, 0)), ((-.3, 0), (.3, 0)), ((.3, 0), (.34, .2))):
            P = [G.p(s0, ya, ph + za + z0), G.p(s1, ya, ph + za + z1), G.p(s1, yb, ph + zb + z1), G.p(s0, yb, ph + zb + z0)]
            k.quad(*P[::-1] if dot(cross(sub(P[1], P[0]), sub(P[2], P[0])), UP) < 0 else P, 'steel' if s0 == -.3 else 'orange', smooth=True)
            Q = [add(p, UP, -.03) for p in P]
            k.quad(*Q if dot(cross(sub(Q[1], Q[0]), sub(Q[2], Q[0])), UP) < 0 else Q[::-1], 'orange')
    for s in (-.34, .34):
        k.tube([G.p(s, .6 + a, ph + z + .2) for a, z in prof], .03, 6, 'orange')
    for x in (-.25, .25):
        k.tube([G.p(x, 3.35, .0), G.p(x, 3.35, .2)], .03, 6, 'orange', caps=False)
    for x in (-.3, .3):
        k.tube([G.p(x, -1.35, 0), G.p(x, -.62, ph + .02), G.p(x, -.6, ph + .8)], .028, 6, 'yellow')
    for i in range(7):
        t = (i + .6) / 7.4
        k.box(G, -.29, -1.35 + .73 * t - .06, ph * t - .02, .29, -1.35 + .73 * t + .07, ph * t + .02, 'sky', .008)
    k.cbox(G, -.65, -1.4, -.1, .65, 3.6, 1.6)
    # 秋千：A 字架，两块活动座板
    G = F.at(60.6, 16.4, Z0, 90)
    for x in (-1.7, 1.7):
        k.tube([G.p(x, -.75, -.03), G.p(x, 0, 2.35), G.p(x, .75, -.03)], .045, 8, 'mint')
        k.beam(G.p(x, -.42, 1.02), G.p(x, .42, 1.02), .04, .04, 'mint')
        k.cbox(G, x - .06, -.75, 0, x + .06, .75, 2.)
    k.tube([G.p(-1.85, 0, 2.35), G.p(1.85, 0, 2.35)], .05, 8, 'mint')
    for i, x in enumerate((-.75, .75)):
        nm = 'A_swing_%d' % (i + 1)
        o = G.p(x, 0, 2.3)
        k.begin(nm, o)
        for s in (-.22, .22):
            k.tube([G.p(x + s, 0, 2.3), G.p(x + s, 0, .49)], .011, 5, 'steel')
            k.box(G, x + s - .025, -.025, 2.27, x + s + .025, .025, 2.36, 'steel')
        k.box(G, x - .27, -.11, .47, x + .27, .11, .51, 'red' if i else 'sky', .012)
        k.end()
        k.movers.append(dict(object=nm, kind='turn', axis=G.x, amount=14 if i else 9, seconds=2.6 + .5 * i, on='loop'))
    for y in (-1.75, 1.75):                                  # 秋千前后的矮护栏
        for a, b in ((-1.9, -.5), (.5, 1.9)):
            k.tube([G.p(a, y, 0), G.p(a, y, .62), G.p(b, y, .62), G.p(b, y, 0)], .028, 6, 'yellow', caps=False)
            k.cbox(G, a, y - .05, 0, b, y + .05, .9)
    # 单杠：高低三副
    G = F.at(64.6, 21.6, Z0, 60)
    hs = (1.45, 1.2, .95)
    for i in range(4):
        h = hs[min(i, 2)] if i == 0 else hs[i - 1] if i == 3 else max(hs[i - 1], hs[i])
        k.tube([G.p(i * 1.35, 0, -.03), G.p(i * 1.35, 0, h + .08)], .045, 8, 'sky')
        k.ball(Fr(G.p(i * 1.35, 0, h + .09)), .055, 8, 4, 'sky')
    for i, h in enumerate(hs):
        k.tube([G.p(i * 1.35, 0, h), G.p(i * 1.35 + 1.35, 0, h)], .018, 7, 'steel', caps=False)
    k.cbox(G, -.06, -.06, 0, 4.1, .06, 1.6)
    # 弹簧摇摇：鲸鱼和猫
    for nm, x, y, yaw, body in (('w', 56.8, 12.2, 20, 'sky'), ('c', 58.9, 11., -25, 'lemon')):
        G = F.at(x, y, Z0, yaw)
        k.cyl(G, .2, 0, .05, 10, 'steel')
        k.tube([G.p(.09 * math.cos(t * 1.5), .09 * math.sin(t * 1.5), .05 + t * .0202) for t in range(17)], .018, 4, 'steel')
        B = G.at(0, 0, .56)
        if nm == 'w':
            k.ball(Fr(B.o, B.x, B.d(0, 1.75, 0), B.z), .26, 12, 8, body, .9)
            k.tube([B.p(0, .38, .04), B.p(0, .6, .22), B.p(0, .66, .36)], [.1, .06, .03], 7, body)
            for s in (-1, 1):
                k.tube([B.p(0, .64, .33), B.p(s * .12, .72, .42), B.p(s * .2, .7, .45)], [.04, .045, .01], 6, body)
                eye(k, B, (s * .195, -.29, .07), .042)
        else:
            k.ball(Fr(B.o, B.x, B.d(0, 1.6, 0), B.z), .23, 12, 8, body, .9)
            k.ball(Fr(B.p(0, -.36, .2)), .19, 12, 8, body)
            for s in (-1, 1):
                k.lathe(Fr(B.p(s * .1, -.36, .35)), [(.06, 0), (0, .12)], 4, body, False)
                eye(k, B, (s * .075, -.525, .235), .034)
            k.tube([B.p(0, .34, .1), B.p(.08, .5, .3), B.p(.02, .52, .46)], [.04, .035, .025], 6, body)
        k.tube([B.p(-.24, -.1, .32), B.p(.24, -.1, .32)], .018, 6, 'red')
        k.tube([B.p(0, -.1, .16), B.p(0, -.1, .32)], .022, 5, 'red', caps=False)
        k.box(B, -.13, .02, .2, .13, .26, .25, 'red', .015)
        k.cbox(G, -.25, -.5, 0, .25, .55, 1.)
    # 藤架：紫藤垂下来，下面两条长椅
    G = F.at(43.9, 32.6, Z0)
    for x in (.2, 3.3, 6.4):
        for y in (.4, 3.7):
            post4(k, x, y, -.05, 2.5, .15, 'ww', .015, True, G)
            k.box(G, x - .13, y - .13, -.05, x + .13, y + .13, .14, 'conc', .02, skip='z')
    for y in (.4, 3.7):
        k.beam(G.p(-.25, y, 2.57), G.p(6.85, y, 2.57), .12, .16, 'ww', .01)
    for i in range(12):
        x = -.1 + i * .61
        k.beam(G.p(x, -.1, 2.7), G.p(x, 4.2, 2.7), .07, .1, 'ww')
    for i in range(17):
        for j in range(5):
            q = h01('fuji', i, j)
            if q > .34:
                x, y = .1 + i * .4 + q * .2, .1 + j * .95 + h01(i, j, 2) * .4
                H = G.at(x, y, 0, q * 180)
                L = .55 + .5 * h01(i, j, 3)
                P = [H.p(-.24, 0, 2.68 - L), H.p(.24, 0, 2.68 - L), H.p(.24, 0, 2.7), H.p(-.24, 0, 2.7)]
                k.quad(*P, 'l_fuji', g=(.5, .5, 0, 0))
    for i in range(7):
        for j in range(4):
            q = h01('fl', i, j)
            H = G.at(.5 + i * .95, .5 + j * 1.05, 2.78 + q * .06, q * 360).pitch(8 * (q - .5))
            k.quad(H.p(-.72, -.72, 0), H.p(.72, -.72, 0), H.p(.72, .72, 0), H.p(-.72, .72, 0), 'l_ivy', g=(.1,) * 4)
    for x, d in ((45.6, 1), (48.6, 1)):
        k.prop('bench_wood', (x, 35.4, Z0), (0, -1))
    k.prop('bench_wood', (44.6, 34.2, Z0), (1, 0))
    # 饮水台、长椅、树、花
    k.prop('fountain_drink', (51.6, 9.4, Z0), (0, -1))
    k.prop('bins', (58.6, 6.2, Z0), (0, 1))
    for x, y, d in ((47.6, 9., (0, 1)), (62.6, 9.4, (-.3, 1)), (56.9, 27.4, (0, -1)), (66.6, 30.6, (-1, 0)), (61.2, 36.5, (0, -1))):
        k.prop('bench_wood', (x, y, Z0), d)
    for id, x, y in (('sakura_b', 43.6, 6.8), ('sakura_a', 66.8, 7.4), ('sakura_c', 61.8, 31.2), ('tree_green_a', 70., 15.), ('sakura_a', 70., 24.4), ('tree_green_b', 69.6, 35.6), ('sakura_b', 64.2, 41.4), ('tree_green_a', 47.2, 41.6), ('sakura_young', 58.8, 41.6), ('ginkgo', 42.6, 40.6), ('sakura_c', 51.2, 27.6)):
        k.prop(id, (x, y, Z0), (h01(x) - .5, h01(y) - .5))
    for x, y in ((41.6, 25.8), (59.4, 5.4), (69.8, 5.6), (71., 10.6), (71., 20.), (70.8, 30.2), (66.4, 44.), (50.9, 44.), (41.8, 37.8), (52.4, 38.8), (58.2, 33.8)):
        k.prop('bush_round', (x, y, Z0), (0, -1), .85 + .35 * h01(x))
    for i, (x, y) in enumerate(((46.4, 5.4), (47.6, 5.3), (60.8, 5.4), (62., 5.3), (63.2, 5.45), (52.7, 32.6), (52.6, 34.), (57.6, 30.6), (57.8, 32.))):
        k.prop('flowers_a' if i % 2 else 'flowers_b', (x, y, Z0), (0, -1))
    for x, y in ((44.8, 8.6), (52.4, 25.2), (62.6, 29.), (60.2, 32.8), (65.4, 9.6), (68., 26.), (55.2, 12.4)):
        k.decal(F, x, y, 2., 2., 'l_petals', Z0 + .014, 80 * h01(y))
    P = [(41. + 1.4 * i, 43.6 + .8 * h01(i), Z0) for i in range(8)] + [(71.4, 12. + 3.1 * i, Z0) for i in range(10)] + [(58. + 1.7 * i, 44.4, Z0) for i in range(8)]
    k.tufts(P, 'l_tuft', .5, 3)
    k.ball(F.at(45.1, 14.3, Z0 + .13), .13, 10, 7, 'ball')
    G = F.at(48.6, 12.6, Z0, 24)                              # 跷跷板
    for y in (-.2, .2):
        k.tube([G.p(-.3, y, -.03), G.p(0, y, .5), G.p(.3, y, -.03)], .035, 6, 'mint', caps=False)
    k.tube([G.p(0, -.26, .5), G.p(0, .26, .5)], .04, 8, 'steel')
    B = G.at(0, 0, .56).roll(-10)
    k.box(B, -1.55, -.13, -.03, 1.55, .13, .03, 'orange', .012)
    for s in (-1, 1):
        k.box(B, s * 1.32 - .16, -.17, .03, s * 1.32 + .16, .17, .065, 'red' if s > 0 else 'sky', .012, skip='z')
        k.tube([B.p(s * 1.02, -.1, .02), B.p(s * 1.02, -.1, .3), B.p(s * 1.02, .1, .3), B.p(s * 1.02, .1, .02)], .018, 6, 'steel', caps=False)
        k.tube([G.p(s * 1.38, .16 * math.cos(t * .785), .16 * math.sin(t * .785)) for t in range(5)], .06, 6, 'dgray')
    k.cbox(G, -1.6, -.2, 0, 1.6, .2, .9)
    ring = [(56. + 3. * math.cos(TAU * i / 30), 20.7 + 3. * math.sin(TAU * i / 30), Z0) for i in range(31)]   # 石灰粉画的躲避球圈和跳房子
    for i, (a, b) in enumerate(zip(ring, ring[1:])):
        if i % 11 != 7:
            strip(k, a, b, .07, 'g_white', .013)
    k.decal(F, 54.3, 12.9, 1.1, 2.6, 'l_chalk', Z0 + .013, 62)
    for i, (x, y, c) in enumerate(((61.6, 10.5, 'sky'), (62.9, 11.0, 'yellow'), (64.1, 11.8, 'red'))):      # 半埋的彩色轮胎
        G = F.at(x, y, Z0, 24 + 8 * i)
        k.tube([G.p(0, .36 * math.cos(TAU * t / 16), .06 + .36 * math.sin(TAU * t / 16)) for t in range(-1, 10)], .125, 8, c, caps=False)
        k.cbox(G, -.13, -.48, 0, .13, .48, .55)
    Q = [(43., 8.2), (62.5, 8.2), (66.5, 11.5), (66.8, 21.), (63., 25.6), (45., 25.6), (41.6, 22.5), (41.6, 10.)]          # 土地边上的草
    P = []
    for i in range(8):
        a, b = Q[i], Q[(i + 1) % 8]
        n = round(math.dist(a, b) / 1.05)
        for j in range(n):
            q = h01('rim', i, j)
            x, y = a[0] + (b[0] - a[0]) * (j + q * .8) / n, a[1] + (b[1] - a[1]) * (j + q * .8) / n
            if q > .16 and not (52.9 < x < 57.1 and y < 8.5) and not (53.2 < x < 56. and y > 25.3):
                P.append((x + .5 * (q - .4), y + .5 * (h01(i, j, 'r') - .5), Z0))
    k.tufts(P, 'l_tuft', .42, 17)
    for x, y in ((46.2, 7.4), (50.4, 24.2), (67.6, 12.6), (64.6, 24.4), (42.6, 12.4), (58.2, 9.2), (55.4, 5.6), (54.8, 35.2), (45.6, 30.2)):
        k.decal(F, x, y, 2., 2., 'l_petals', Z0 + .015, 65 * h01(x, y))


# ================================================================ 泡泡自助洗衣
def laundry(k):
    k.mark('洗衣房')
    h = House(k, lot=(34.6, -20.4, 45.2, -4.0), front='N', z=Z0, np=0, id='laundry', ground='g_conc', trim='white')
    F = h.F
    x0, x1, y0, y1, zt = .35, 10.25, .45, 7.9, 3.55
    # 三面墙的壳子，里面能走
    for a, b, holes in (((x1, y0), (x1, y1), [(2.6, 1.3, 1.6, 1.1)]), ((x1, y1), (x0, y1), [(1., 2., 1.2, .6), (6.6, 2., 1.2, .6)]), ((x0, y1), (x0, y0), [(3.6, 1.3, 1.6, 1.1)])):
        W, L = F.wall(*a, *b, 0)
        k.wallgrid(W, L, zt, 'w_white', holes, 0, 0)
        for q in holes:
            k.win(W, *q[:4], 'pw_blind' if q[3] > 1 else 'ps_frost', 'white', 'fix')
        k.box(W, 0, 0, 0, L, .35, .04, 'sky', skip='z')
        k.quad(W.p(0, 0, 0), W.p(L, 0, 0), W.p(L, zt, 0), W.p(0, zt, 0), 'w_white', sink=k.far)
    k.cbox(F, x1 - .12, y0, -.1, x1, y1, zt)
    k.cbox(F, x0, y0, -.1, x0 + .12, y1, zt)
    k.cbox(F, x0, y1 - .12, -.1, x1, y1, zt)
    ix0, ix1, iy1 = x0 + .12, x1 - .12, y1 - .12
    zc = 2.85
    k.rect(F.p(ix0, y0, .03), F.x, F.y, ix1 - ix0, iy1 - y0, 'g_rubber')
    k.rect(F.p(ix0, iy1, zc), F.x, tuple(-c for c in F.y), ix1 - ix0, iy1 - y0, 'w_white', a=.9)
    for a, b, t in (((ix0, iy1), (ix1, iy1), 'w_white'), ((ix1, iy1), (ix1, y0), 'w_white'), ((ix0, y0), (ix0, iy1), 'w_blue')):
        W, L = F.wall(*a, *b, 0)
        k.wallgrid(W, L, zc, t)
    k.flatroof(F, rc(x0, y0, x1, y1), zt, .3, 'w_white', 'white')
    # 正面：大玻璃、门洞、横招牌、条纹雨篷
    W, L = F.wall(x0, y0, x1, y0, 0)
    dg = (3.9, 1.8)                                          # 门洞
    k.wallgrid(W, L, zt, 'w_white', [(.25, .45, 3.4, 2.1, .1), (dg[0], 0., dg[1], 2.4, .1), (5.95, .45, 3.7, 2.1, .1)], 0, 0)
    Wi, Li = F.wall(ix1, y0 + .1, ix0, y0 + .1, 0)
    o = x0 + L - ix1
    k.wallgrid(Wi, Li, zc, 'w_white', [(L - o - u - w, v, w, hh) for u, v, w, hh in ((.25, .45, 3.4, 2.1), (dg[0], 0., dg[1], 2.4), (5.95, .45, 3.7, 2.1))], 0, 0)
    k.quad(W.p(0, 0, 0), W.p(L, 0, 0), W.p(L, zt, 0), W.p(0, zt, 0), 'w_white', sink=k.far)
    k.quad(W.p(.3, .45, .02), W.p(9.6, .45, .02), W.p(9.6, 2.5, .02), W.p(.3, 2.5, .02), 'pw_big', B=.95, sink=k.far)
    for u, w, n in ((.25, 3.4, 3), (5.95, 3.7, 3)):
        k.ring(W, u, .45, w, 2.1, .06, -.1, .03, 'white')
        for i in range(1, n):
            k.box(W, u + w * i / n - .025, .5, -.08, u + w * i / n + .025, 2.5, 0, 'white', skip='yYz')
        k.quad(W.p(u + .05, .5, -.05), W.p(u + w - .05, .5, -.05), W.p(u + w - .05, 2.5, -.05), W.p(u + .05, 2.5, -.05), 'glass')
        k.quad(W.p(u + w - .05, .5, -.06), W.p(u + .05, .5, -.06), W.p(u + .05, 2.5, -.06), W.p(u + w - .05, 2.5, -.06), 'glass')
        k.box(W, u - .05, .37, 0, u + w + .05, .45, .16, 'white', .01, skip='z')
        k.cbox(W, u - .3, 0, -.12, u + w + .25, 2.6, 0)
        # 玻璃上的泡泡贴
        for i in range(5):
            q = h01('bub', u, i)
            k.disc(W.at(u + .4 + i * (w - .8) / 4, .75 + q * .5, -.045), .1 + .07 * q, 12, ('skyl', 'white', 'sky')[i % 3])
    k.ring(W, dg[0] - .04, -.02, dg[1] + .08, 2.46, .07, -.1, .04, 'sky')
    k.box(W, dg[0] - .6, 2.392, -.12, dg[0] + dg[1] + .6, 2.52, .02, 'alu', skip='')
    # 两扇感应门，各带一个碰撞体
    for i, sg in enumerate((-1, 1)):
        nm = 'A_laundry_door_%d' % (i + 1)
        a = dg[0] + (0 if i == 0 else dg[1] / 2) + .02
        w = dg[1] / 2 - .03
        o = W.p(a + w / 2, .03, -.16)
        k.begin(nm, o)
        k.ring(W.at(0, 0, -.16), a, .03, w, 2.33, .05, -.02, .02, 'alu', nw=-.02)
        R_ = Fr(W.p(2 * a + w, 0, -.16), tuple(-c for c in W.x), W.y, tuple(-c for c in W.z))
        k.ring(R_, a, .03, w, 2.33, .05, -.02, .02, 'alu', out=False, inner=False)
        k.quad(*(W.p(u, v, -.158) for u, v in ((a + .04, .07), (a + w - .04, .07), (a + w - .04, 2.32), (a + .04, 2.32))), 'glass')
        k.quad(*(W.p(u, v, -.162) for u, v in ((a + w - .04, .07), (a + .04, .07), (a + .04, 2.32), (a + w - .04, 2.32))), 'glass')
        k.disc(W.at(a + w / 2, 1.35, -.15), .09, 12, 'sky')
        k.end()
        s = Sink()
        k.colobjs[nm.replace('A_', 'C_')] = (s, o)
        k.box(W, a, 0, -.2, a + w, 2.4, -.1, 'conc', sink=s)
        ax = W.d(sg, 0, 0)
        k.movers.append(dict(object=nm, kind='slide', axis=ax, amount=.84, seconds=.8, on='near'))
    k.box(F, x0 + dg[0] - .1, y0 - .5, -.03, x0 + dg[0] + dg[1] + .1, y0 - .02, .012, 'steel', skip='z')
    w, hh = sign(k, W, L / 2 - 2.6, 2.98, 'sg_laundry', .14, 'white')
    k.box(W, .05, 2.62, 0, L - .05, 2.72, .1, 'sky', .012, skip='z')
    n = 12                                                   # 雨篷，波浪边
    for i in range(n):
        a, b = .15 + (L - .3) * i / n, .15 + (L - .3) * (i + 1) / n
        for sd in (1, -1):
            P = [W.p(a, 2.38, .95), W.p(b, 2.38, .95), W.p(b, 2.66, .1), W.p(a, 2.66, .1)]
            Q = [W.p(a, 2.18 + .05 * (i % 2), .955), W.p(b, 2.18 + .05 * (1 - i % 2), .955), P[1], P[0]]
            for q, g in ((P, (.1, .1, 0, 0)), (Q, (.5, .5, .1, .1))):
                q = q if sd > 0 else [add(c, UP, -.004) for c in (q[1], q[0], q[3], q[2])]
                k.quad(*q, 'f_awnb', g=g if sd > 0 else (g[1], g[0], g[3], g[2]))
    # 挑出的圆招牌
    G = W.at(L - .35, 3.1, 0)
    k.box(G, -.03, 0, 0, .03, .06, .45, 'steel', skip='z')
    C = Fr(G.p(0, -.1, .95), W.z, W.y, tuple(-c for c in W.x))
    k.lathe(Fr(C.p(0, 0, -.07), C.x, C.y, C.z), [(.0, 0), (.6, 0), (.62, .02), (.62, .12), (.6, .14), (0, .14)], 20, 'white')
    for s in (1, -1):
        D = Fr(C.p(0, 0, .075), C.x, C.y, C.z) if s > 0 else Fr(C.p(0, 0, -.075), tuple(-c for c in C.x), C.y, tuple(-c for c in C.z))
        R = k.R['sg_bubble']
        pts = [(math.cos(TAU * i / 20) * .57, math.sin(TAU * i / 20) * .57) for i in range(20)]
        k.hi.face(R['mat'], tuple(D.p(a, b, 0) for a, b in pts), tuple((R['u0'] + (R['u1'] - R['u0']) * (.5 + a / 1.16), R['v0'] + (R['v1'] - R['v0']) * (.5 + b / 1.16)) for a, b in pts), False, .98)
    # 里面：一排洗衣机，叠放的烘干机，滚筒在转
    mw = .82
    for i in range(5):
        x = ix0 + .5 + i * (mw + .06)
        G = F.at(x, iy1 - .78, .03)
        Q = Fr(G.p(0, 0, 0), G.x, G.z, tuple(-c for c in G.y))
        k.box(Q, 0, 0, -.74, mw, 1.02, 0, 'white', .02, skip='yz', front=('Z', 'washer'))
        drum(k, Q.at(mw / 2, .47, 0), i, 'w')
    for i in range(4):
        x = ix1 - .5 - (i + 1) * (mw + .06)
        G = F.at(x, iy1 - .78, .03)
        Q = Fr(G.p(0, 0, 0), G.x, G.z, tuple(-c for c in G.y))
        for j in range(2):
            k.box(Q, 0, j * 1.06, -.74, mw, j * 1.06 + 1.02, 0, 'offwhite', .02, skip='yz' if j == 0 else 'z', front=('Z', 'dryer'))
            drum(k, Q.at(mw / 2, j * 1.06 + .47, 0), i * 2 + j, 'd')
    k.cbox(F, ix0 + .4, iy1 - .8, 0, ix1 - .4, iy1, 2.2)
    W2, L2 = F.wall(ix0, iy1, ix1, iy1, 0)
    sign(k, W2, .9, 1.55, 'pr_price', .03, 'sky')
    for x, c in ((1.55, 'skyl'), (3.3, 'pink')):              # 洗衣机顶上的篮子
        G = F.at(ix0 + x, iy1 - .42, 1.05)
        k.lathe(G, [(.17, 0), (.23, .2), (.21, .2), (.16, .03), (0, .03)], 10, c)
        for i, t in enumerate(('f_white', 'f_lemon')):
            k.ball(G.at(-.05 + .1 * i, .04 * (-1) ** i, .17), .12, 7, 4, t, .6, 0.)
    k.box(W2, L2 - 4.1, 2.3, 0, L2 - .4, 2.36, .3, 'wl', .01, skip='z')
    for i in range(6):
        k.box(W2, L2 - 3.9 + i * .58, 2.36, .04, L2 - 3.9 + i * .58 + .42, 2.36 + .1 + .05 * (i % 3), .27, ('f_white', 'f_sky', 'f_rose', 'f_lemon', 'f_white', 'f_sky')[i], .012, skip='y')
    W3, L3 = F.wall(ix0, y0, ix0, iy1, 0)
    k.box(W3, 4.9, .4, 0, 5.5, 1.5, .2, 'white', .012, skip='z', front=('Z', 'soap'))
    k.box(W3, 0, 0, 0, L3, 1.04, .015, 'mint', skip='zyxX')
    k.box(W3, 0, 1.02, 0, L3, 1.08, .03, 'white', skip='zxX')
    C = W3.at(3.1, 2.2, 0)                                    # 挂钟
    k.lathe(C, [(.21, 0), (.21, .04), (.18, .045)], 18, 'navy')
    k.disc(C, .18, 18, 'white', .042)
    for a, l in ((60, .1), (-20, .15)):
        q = C.at(0, 0, .046, a)
        k.quad(q.p(-.008, -.02, 0), q.p(.008, -.02, 0), q.p(.008, l, 0), q.p(-.008, l, 0), 'dark')
    k.box(W3, 2.3, 1.36, 0, 3.9, 1.41, .26, 'wl', .01, skip='z')
    for i, (e, t) in enumerate(((.24, 'sky'), (.2, 'pink'), (.24, 'white'), (.16, 'mint'), (.22, 'lemon'), (.2, 'sky'))):
        k.lathe(Fr(W3.p(2.45 + i * .26, 1.41, .13)), [(.05, 0), (.055, e * .7), (.022, e * .85), (.026, e), (0, e)], 8, t)
    W4, L4 = F.wall(ix1, iy1, ix1, y0, 0)
    k.box(W4, 0, 0, 0, L4, 1.04, .015, 'mint', skip='zyxX')
    k.box(W4, 0, 1.02, 0, L4, 1.08, .03, 'white', skip='zxX')
    k.box(W4, 3.9, 1.3, 0, 5.9, 2.2, .025, 'wm', .008, skip='z')
    k.quad(W4.p(3.96, 1.36, .027), W4.p(5.84, 1.36, .027), W4.p(5.84, 2.14, .027), W4.p(3.96, 2.14, .027), 'tgreen')
    for i, n in enumerate(('nt_ai', 'nt_cat', 'nt_fes', 'nt_piano')):
        k.quad(*(W4.p(4.06 + i * .45 + a, 1.5 + .06 * (i % 2) + b, .03) for a, b in ((0, 0), (.36, 0), (.36, .5), (0, .5))), n)
    k.pot(F.p(ix1 - .3, 4.6, .03), .15, .26, 'white', 'l_bush', .8)
    G = F.at(7.3, 4.9, .03, 20)                               # 带轮子的收衣篮
    for x in (-.26, .26):
        for y in (-.2, .2):
            k.tube([G.p(x, y, .04), G.p(x * 1.1, y * 1.1, .8)], .014, 5, 'steel')
            k.ball(G.at(x, y, .04), .035, 6, 4, 'dgray')
    k.prism(G, [(-.3, -.23), (.3, -.23), (.3, .23), (-.3, .23)], .3, .78, 'sky', 'z')
    k.quad(G.p(-.3, -.23, .7), G.p(.3, -.23, .7), G.p(.3, .23, .7), G.p(-.3, .23, .7), 'f_white')
    k.ball(G.at(.05, 0, .68), .2, 9, 5, 'f_rose', .55, 0.)
    k.cbox(G, -.32, -.25, 0, .32, .25, .85)
    for i, n in enumerate(('nt_clean', 'nt_maint')):
        k.quad(W3.p(1. + i * .5, 1.4, .008), W3.p(1.36 + i * .5, 1.4, .008), W3.p(1.36 + i * .5, 1.88, .008), W3.p(1. + i * .5, 1.88, .008), n)
    G = F.at(4.1, 3.3, .03)                                   # 叠衣桌
    k.box(G, 0, 0, .82, 2.2, .95, .87, 'wl', .015)
    for x in (.1, 2.1):
        for y in (.1, .85):
            post4(k, x, y, 0, .82, .06, 'alu', F=G)
    k.cbox(G, 0, 0, -.1, 2.2, .95, .9)
    for i, t in enumerate(('f_white', 'f_rose', 'f_sky')):
        k.box(G, .2 + .02 * i, .25, .87 + i * .06, .62 - .02 * i, .65, .93 + i * .06, t, .015, skip='z')
    k.lathe(G.at(1.5, .5, .87), [(.2, 0), (.26, .26), (.24, .26), (.18, .03), (0, .03)], 12, 'mint')
    k.prop('bench_wood', F.p(8.9, 2.2, .03), F.d(-1, 0, 0)[:2])
    for x in (2.6, 5.3, 8.):
        G = Fr(F.p(x, 3.8, zc), F.x, tuple(-c for c in F.y), tuple(-c for c in F.z))
        k.box(G, -.12, -1.1, 0, .12, 1.1, .05, 'white', skip='z')
        k.quad(G.p(-.09, -1.06, .052), G.p(.09, -1.06, .052), G.p(.09, 1.06, .052), G.p(-.09, 1.06, .052), 'M_lamp')
    k.lamp(F.p(3., 3.4, 2.4), '#EAF6FF', 8, 'indoor')
    k.lamp(F.p(7.6, 3.4, 2.4), '#EAF6FF', 8, 'indoor')
    k.lamp(F.p(5.3, -.4, 2.9), '#CFE9FF', 7, 'neon')
    k.paint.insert(0, ('g_conc', [F.p(*p, 0)[:2] for p in rc(0, 0, 10.6, 8.2)], Z0))
    for sd, (q0, q1) in enumerate((((x1, y0), (x1, y1)), ((x0, y1), (x0, y0)))):       # 侧墙的泡泡画
        W, L = F.wall(*q0, *q1, 0)
        for i, (u, v, r, c) in enumerate(((.9, 2.5, .42, 'skyl'), (1.7, 1.5, .26, 'sky'), (1.55, 3.0, .18, 'pink'), (5.2, 2.2, .5, 'skyl'), (6.2, 1.5, .24, 'mint'), (6.1, 2.95, .3, 'sky'), (6.9, 2.35, .16, 'pink'))):
            G = W.at(u if sd == 0 else L - u, v, 0)
            k.disc(G, r, 18, c, .006 + .001 * (i % 2))
            k.disc(G.at(-r * .35, r * .35, 0), r * .2, 10, 'white', .009)
    # 屋顶和后院：排气管、水箱、烘干机出风、晾布
    for i in range(4):
        q = F.at(ix1 - .9 - i * .88, iy1 - .4, zt - .3)
        k.cyl(q, .1, 0, .7, 8, 'alu', caps='')
        k.lathe(q.at(0, 0, .7), [(.17, 0), (.17, .05), (0, .13)], 8, 'alu')
    G = F.at(1., 4.6, zt - .3)
    k.box(G, 0, 0, .25, 1.6, 1.2, 1.45, 'skyl', .03)
    for x in (.1, 1.5):
        k.box(G, x - .05, .05, 0, x + .05, 1.15, .25, 'conc', skip='z')
    W, L = F.wall(x1, y1, x0, y1, 0)
    k.ac(W, 3.4, 0, 2.6, 1)
    k.ac(W, 5., 0, 2.6, 1)
    k.gas(W, 8.6)
    k.meter(W, 8., 1.5, 3.2)
    for y in (9.6,):
        k.dryer(F.at(2.2, 10.2, 0), 2.6, 'bb', 9)
        k.dryer(F.at(6.4, 11.2, 0), 2.6, 'tbt', 11)
    h.yard('cb', 1.25, None, sides='lrb', opens=((0, 10.6),))
    h.bars(0, x0, y0 + .3)
    h.bars(x1, 10.6, y0 + .3)
    for a, b in ((.02, x0), (x1, 10.58)):                    # 两侧的木板小门
        k.box(F, a, y0 + .2, .05, b, y0 + .25, 1.62, 'wm', skip='xX')
        n = 3
        for i in range(n):
            u0, u1 = a + (b - a) * i / n + .008, a + (b - a) * (i + 1) / n - .008
            k.box(F, u0, y0 + .17, .05, u1, y0 + .2, 1.6, 'wl', skip='Yz')
        k.box(F, a, y0 + .15, 1.56, b, y0 + .27, 1.64, 'wd', skip='xX')
    k.prop('planter', F.p(1.6, -.05, 0), F.d(0, -1, 0)[:2])
    k.prop('a_board', F.p(6.3, -.15, 0), F.d(.2, -1, 0)[:2])
    k.prop('bike_b', F.p(8.6, -.05, 0), F.d(1, .15, 0)[:2])
    k.service.append((k.bracket(F.p(x1 - .3, y0, 3.3), F.wall(x0, y0, x1, y0)[0]), F.d(0, -1, 0)))
    h.B = []


def drum(k, W, i, kind):
    """滚筒：门圈是静的，里面的桶和衣服单独成活动件绕轴转。"""
    r = .27
    k.lathe(W, [(r + .05, 0), (r + .05, .03), (r, .045), (r - .03, .01)], 16, 'alu' if kind == 'w' else 'steel')
    nm = 'A_drum_%s%d' % (kind, i + 1)
    k.begin(nm, W.p(0, 0, .004))
    D = W.at(0, 0, .006, 30 * i)
    R = k.R['drum']
    n = 14
    pts = [(math.cos(TAU * j / n) * (r - .02), math.sin(TAU * j / n) * (r - .02)) for j in range(n)]
    k.hi.face(R['mat'], tuple(D.p(a, b, 0) for a, b in pts), tuple((R['u0'] + (R['u1'] - R['u0']) * (.5 + a / .56), R['v0'] + (R['v1'] - R['v0']) * (.5 + b / .56)) for a, b in pts), False, 0.)
    for j, c in enumerate(('f_rose', 'f_navy', 'f_lemon', 'f_white')):
        a = j * 1.7 + i
        q = D.at(math.cos(a) * .13, math.sin(a) * .13, .004 + j * .002, j * 50)
        k.quad(q.p(-.07, -.05, 0), q.p(.07, -.06, 0), q.p(.06, .06, 0), q.p(-.06, .05, 0), c)
    k.end()
    D = W.at(0, 0, .03)
    k.disc(D, r, 14, 'glass')
    k.movers.append(dict(object=nm, kind='turn', axis=W.z, amount=360 if i % 2 else -360, seconds=1.6 + .3 * (i % 4), on='loop'))


# ================================================================ 潮见诊所
def clinic(k):
    k.mark('诊所')
    h = House(k, lot=(46.2, -20.6, 72.5, -4.0), front='N', z=Z0, np=1, id='clinic', ground='g_conc', trim='white', fr='white')
    F = h.F
    # 主楼两层加一层候诊厅
    a = h.body(3.6, 3.4, 13.2, 12.6, 0, 6.5, {'*': 'w_white', 'f': 'w_white'}, base=.35, bt='w_tile_gray')
    b = h.body(13.2, 2.6, 20.4, 11.2, 0, 3.4, 'w_blue', open='l', base=.35, bt='w_tile_gray')
    k.flatroof(F, rc(*a.r), 6.5, .45, 'w_white', 'white')
    k.flatroof(F, rc(*b.r), 3.4, .35, 'w_white', 'white')
    h.band(a, 3.3, .145, .05, 'mint', .012)
    # 门厅：雨棚、坡道、自动门样式的双扇玻璃门
    W, L = h.wf(b, 'f')
    k.canopy(W, 1.6, 5.8, 2.75, 1.7, 'white', .22, 'offwhite')
    for u in (1.8, 5.6):
        k.cyl(Fr(W.p(u, 0, 1.45)), .07, 0, 2.75, 10, 'white', caps='')
        k.cbox(Fr(W.p(u, 0, 1.45)), -.08, -.08, 0, .08, .08, 2.7)
    b.holes['f'] += [(2.6, .1, 2.2, 2.3), (.4, .9, 1.4, 1.5), (5.4, .9, 1.4, 1.5)]
    k.ring(W, 2.57, .07, 2.26, 2.36, .07, -.1, .05, 'mint')
    for i in range(2):
        k.win(W, 2.66 + i * 1.05, .13, 1.03, 2.2, 'pd_plant' if i else 'pd_room', 'white', 'fix', sill=False, far=False)
        k.box(W, 3.55 + i * .22, .9, 0, 3.59 + i * .22, 1.5, .05, 'steel', skip='z')
    k.win(W, .4, .9, 1.4, 1.5, 'pw_plant', 'white', 'case')
    k.win(W, 5.4, .9, 1.4, 1.5, 'pw_lace', 'white', 'case')
    q = h.R(15., 1., 19.8, 2.6)
    k.box(F, q[0], q[1], -.05, q[2], q[3] + .02, .1, 'conc', .02, skip='zY', top='g_brick')
    k.cbox(F, q[0], q[1] - 0, -.1, q[2], q[3], .1)
    k.box(W, L / 2 - 2.2, 2.97, 1.6, L / 2 + 2.2, 3.9, 1.7, 'white', .012)
    k.quad(W.p(L / 2 - 2.1, 3.01, 1.704), W.p(L / 2 + 2.1, 3.01, 1.704), W.p(L / 2 + 2.1, 3.85, 1.704), W.p(L / 2 - 2.1, 3.85, 1.704), 'sg_clinic', B=.96)
    W, L = h.wf(a, 'f')
    G = W.at(L - 1.2, 4.35, 0)                                # 绿十字挑牌
    k.box(G, -.03, .4, 0, .03, .46, .3, 'steel', skip='z')
    C = Fr(G.p(-.06, 0, .3), W.z, W.y, tuple(-c for c in W.x))
    k.box(C, 0, 0, -.12, .9, .9, .0, 'white', .015)
    for s in (1, -1):
        D = Fr(C.p(.1, .1, .004), C.x, C.y, C.z) if s > 0 else Fr(C.p(.8, .1, -.124), tuple(-c for c in C.x), C.y, tuple(-c for c in C.z))
        k.quad(D.p(0, 0, 0), D.p(.7, 0, 0), D.p(.7, .7, 0), D.p(0, .7, 0), 'sg_cross', B=.96)
    for i in range(3):
        h.win(a, 'f', .9 + i * 2.6, 1.05, 1.6, 1.35, ('pw_blind', 'pw_blind', 'pw_plant')[i], 'white', 'case')
        h.win(a, 'f', .9 + i * 2.6, 4.2, 1.6, 1.35, ('pw_lace', 'pw_cat', 'pw_lace')[i], 'white', 'case')
    W, L = h.wf(a, 'f')
    k.box(W, .6, 3.95, 0, 8.4, 4.05, .3, 'mint', .012, skip='z')
    k.fbox(W, 3.4, .72, 1.8, ('pink', 'white'))
    for f in 'lr':
        h.win(a, f, 1.4, 4.2, 1.5, 1.3, 'lace', 'white', 'case')
        h.win(a, f, 5., 4.2, 1.5, 1.3, 'rose' if f == 'l' else 'lace', 'white', 'case')
        if f == 'l':
            h.win(a, f, 1.4, 1.2, 1.5, 1.2, 'blind', 'white', 'case')
            h.win(a, f, 5., 1.2, 1.5, 1.2, 'frost', 'white', 'case')
    h.win(b, 'r', 1.4, 1., 1.6, 1.4, 'plant', 'white', 'case')
    h.win(b, 'r', 5.2, 1.5, .8, .9, 'frost', 'white')
    for i in range(3):
        h.win(a, 'b', 1. + i * 2.8, 1.3, 1.5, 1.1, 'frost', 'white')
        h.win(a, 'b', 1. + i * 2.8, 4.2, 1.5, 1.2, 'lace', 'white')
    h.eq('ac', a, 'b', 3.1, 0, 2.6)
    h.eq('ac', a, 'b', 8.9, 0, 2.6)
    h.eq('meter', a, 'l', 4., 1.5, w=.2, top=3.2)
    W, L = h.wf(b, 'b')
    k.ac(W, 2., 0, 2.4)
    for f, u in (('l', .3), ('r', 8.9)):
        W, L = h.wf(a, f)
        k.tube([W.p(u, 6.1, .07), W.p(u, .1, .07)], .045, 6, 'white', caps=False)
    G = F.at(h.X(9.), 7., 6.05)                                # 屋顶设备
    k.box(G, 0, 0, .15, 1.6, 1.1, 1.35, 'offwhite', .03)
    k.box(G, 2.2, 0, .15, 3.4, .9, 1.15, 'offwhite', .03)
    for x, d in ((.12, 1.1), (1.36, 1.1), (2.3, .9), (3.18, .9)):             # 设备底下的垫梁
        k.box(G, x, .05, 0, x + .12, d - .05, .15, 'conc', skip='zZ')
    k.tube([G.p(.4, 1.1, .5), G.p(.4, 1.8, .5), G.p(.4, 1.8, .02), G.p(2.6, 1.8, .06), G.p(2.6, .9, .06)], .05, 6, 'alu')
    k.antenna(G.p(3.2, 3., 0), 10)
    k.service.append((k.bracket(h.wf(a, 'f')[0].p(.4, 6.0, 0), h.wf(a, 'f')[0]), F.d(0, -1, 0)))
    h.finish()
    W, L = F.wall(13.2, 3.42, 13.2, 2.6, 0)                    # 候诊厅比主楼往前凸出的那一段侧墙
    k.wallgrid(W, L, 3.4, 'w_blue')
    # 门诊时间牌、花坛、停车位
    polesign(k, *F.p(13.9, 1.5, 0), 'N', 'pr_hours', 1.75)
    pt = k.paint
    pt.insert(0, ('g_grass', [F.p(*p, 0)[:2] for p in rc(3.7, .7, 12.8, 2.5)], Z0))
    pt.insert(0, ('g_asphalt', [F.p(*p, 0)[:2] for p in rc(20.8, .1, 26.2, 11.5)], Z0))
    for i in range(3):                                       # 车位线
        x = 20.95 + i * 2.55
        k.rect(F.p(x, .5, .012), F.x, F.y, .12, 5., 'g_white')
    for i in range(2):
        k.box(F, 21.5 + i * 2.55, 5.3, 0, 23.1 + i * 2.55, 5.5, .12, 'conc', .02, skip='z')
    k.prop('car_kei', F.p(22.25, 3.3, 0), F.d(0, -1, 0)[:2])
    for i in range(4):
        k.prop('flowers_a' if i % 2 else 'flowers_b', F.p(4.6 + i * 1.2, 1.2, 0), F.d(0, -1, 0)[:2])
    k.prop('tree_green_a', F.p(11.4, 1.7, 0), (1, 0))
    k.prop('bush_round', F.p(9.6, 1.5, 0), (0, 1))
    k.prop('bush_round', F.p(4.2, 1.9, 0), (0, 1), .85)
    k.prop('bench_wood', F.p(19.3, 2.1, .1), F.d(0, -1, 0)[:2])
    k.gwall(F, 26.2, .3, 26.2, 16.6, 'cb', 1.25)
    k.gwall(F, 0, 16.6, 0, 0, 'mesh', 1.25)
    k.gwall(F, 26.2, 16.6, 0, 16.6, 'cb', 1.25)
    k.gwall(F, .1, .1, 13., .1, 'low', .5)
    k.hedge(F, .2, .12, 12.8, .12, .34)
    k.dryer(F.at(6., 14.2, 0), 2.6, 'bbt', 21)
    k.lamp(h.wf(b, 'f')[0].p(3.6, 2.6, 1.), rng=6)
    G = Fr(h.wf(b, 'f')[0].p(3.6, 2.749, .8), F.x, tuple(-c for c in F.y), tuple(-c for c in F.z))
    k.disc(G, .12, 12, 'M_lamp', .02)
    k.lathe(G, [(.15, 0), (.15, .02), (.12, .025)], 12, 'white')


# ================================================================ 转角花店
def flower(k):
    k.mark('花店')
    h = House(k, lot=(3.6, -16.2, 17.4, -4.0), front='N', z=Z0, np=2, id='flower', ground='g_brick', trim='white', fr='white')
    F = h.F                                                  # x 往西，y 往南；街角在 x 大的一侧
    x0, x1, y0, y1 = 3.2, 12.6, 2., 9.8
    a = h.body(x0, y0, x1, y1, 0, 3.25, 'w_ledge', base=.3, bt='s_brick')
    u = h.body(x0, y0 + 1.2, x1, y1, 3.25, 6., 'w_sid_yellow', corner='white')
    k.gable(F, x0, y0 + 1.2, x1, y1, 6., .62, 'r_green', .5, .4, wall='w_sid_yellow', trim='white', gut='white', downs=(2, 3))
    W, L = h.wf(u, 'f')
    k.lean(W, 0, L, 3.62, 1.65, .3, 'r_green', 'white', side=.12, gut='white')
    h.band(a, 2.98, .14, .04, 'white')
    # 正面橱窗、门、花店招牌
    h.win(a, 'f', .5, .55, 3.2, 1.9, 'pw_big', 'white', 'case', mull=(4, 2), sill=True)
    h.door(a, 'f', 4.3, .12, 1.1, 2.2, 'd_mint', 'white')
    h.win(a, 'f', 6.1, .55, 2.6, 1.9, 'pw_shop', 'white', 'case', mull=(3, 2))
    h.win(a, 'r', .9, .55, 2.6, 1.9, 'pw_shop', 'white', 'case', mull=(3, 2))
    h.win(a, 'r', 4.6, 1.2, 1.4, 1.2, 'lace', 'white', 'case', shut='louver_mint')
    h.win(a, 'l', 1.6, 1.2, 1.4, 1.2, 'lace', 'white', 'case')
    h.win(a, 'b', 1.4, 1.2, 1.6, 1.1, 'lace', 'white')
    h.door(a, 'b', 4.4, .3, .82, 2.05, 'd_white', handle='lever')
    h.eq('heater', a, 'b', 5.8, .9, w=.4)
    h.win(a, 'b', 6.8, 1.4, 1.2, .8, 'frost', 'white')
    for i in range(3):
        h.win(u, 'f', 1.1 + i * 2.7, 4.35, 1.5, 1.2, ('lace', 'rose', 'cat')[i], 'white', 'case', shut='louver_mint', flowers=('pink', 'white', 'yellow') if i != 1 else ('red', 'blue'))
    for f in 'lr':
        h.win(u, f, 1.2, 4.2, 1.3, 1.2, 'lace', 'white', 'case', shut='louver_mint')
        h.win(u, f, 4.2, 4.2, 1.3, 1.2, 'lemon', 'white', 'case', shut='louver_mint')
    h.win(u, 'b', 1.2, 4.2, 1.5, 1.2, 'lace', 'white', 'case')
    h.win(u, 'b', 6., 4.2, 1.5, 1.2, 'plant', 'white', 'case')
    h.eq('ac', a, 'l', 4.6, 0, 2.7)
    h.eq('meter', a, 'l', 6.4, 1.5, w=.2, top=2.9)
    h.eq('gas', a, 'l', 7., .3, w=.3)
    W, L = h.wf(a, 'f')
    k.box(W, L / 2 - 1.76, 2.52, 1.42, L / 2 + 1.76, 3.24, 1.5, 'green', .012)
    k.quad(W.p(L / 2 - 1.7, 2.55, 1.504), W.p(L / 2 + 1.7, 2.55, 1.504), W.p(L / 2 + 1.7, 3.21, 1.504), W.p(L / 2 - 1.7, 3.21, 1.504), 'sg_flower', B=.97)
    # 粉白条纹雨篷（正面和西面）
    for Q, a0, b0, d in ((W, .2, L - .2, 1.35), (h.wf(a, 'r')[0], .4, 4.1, 1.1)):
        n = max(4, round((b0 - a0) / .72))
        for i in range(n):
            s, e = a0 + (b0 - a0) * i / n, a0 + (b0 - a0) * (i + 1) / n
            for sd in (1, -1):
                P = [Q.p(s, 2.32, d), Q.p(e, 2.32, d), Q.p(e, 2.75, .04), Q.p(s, 2.75, .04)]
                V = [Q.p(s, 2.12 + .05 * (i % 2), d + .005), Q.p(e, 2.12 + .05 * (1 - i % 2), d + .005), P[1], P[0]]
                for q, g in ((P, (.1, .1, 0, 0)), (V, (.5, .5, .1, .1))):
                    q = q if sd > 0 else [add(c, UP, -.004) for c in (q[1], q[0], q[3], q[2])]
                    k.quad(*q, 'f_awn', g=g if sd > 0 else (g[1], g[0], g[3], g[2]))
        for t in (a0 + .05, b0 - .05):
            k.beam(Q.p(t, 2.2, .02), Q.p(t, 2.33, d), .025, .025, 'white')
    # 门前的花：木阶梯架、铁皮桶、木箱、吊篮
    C = ('pink', 'yellow', 'white', 'red', 'blue', 'lilac')
    for i, (x, y) in enumerate(((3.5, 1.05), (4.9, 1.), (9.4, 1.05), (10.8, 1.))):
        k.shelf(F.at(x, y - .1, 0), 1.2, C[i % 3:] + C[:i % 3], seed=30 + i)
    for i in range(9):
        x, y = 3.4 + i * 1.02, .42 + .16 * (i % 2)
        if 7.3 < x < 9.2:
            continue
        p = F.p(x, y, 0)
        k.bucket(p, .15, .32, ('alu', 'mint', 'alu')[i % 3], 'dgreen')
        k.bouquet(add(p, UP, .26), C[i % 6], 3, .58, .52, 20 * i)
    G = Fr(F.p(13.3, 3.2, 0), F.d(0, 1, 0), F.d(-1, 0, 0), F.z)
    for i in range(3):
        k.box(G, i * .72, -.3, 0, i * .72 + .62, .12, .3, 'wl', .01, skip='z', top='soil')
        for j in range(2):
            k.bouquet(G.p(i * .72 + .17 + j * .3, -.09, .28), C[(i * 2 + j) % 6], 2, .42, .4, 30 * j)
    for i in range(4):
        x = 1. + i * 2.1
        p = W.p(x, 2.28 + .1, .7)
        k.tube([add(p, UP, .22), p], .006, 4, 'steel', caps=False)
        k.lathe(Fr(add(p, UP, -.2)), [(.04, 0), (.13, .12), (.14, .16), (0, .16)], 8, 'terra')
        k.bouquet(add(p, UP, -.12), C[(i + 2) % 6], 3, .5, .3, 25 * i)
        for q in range(3):
            H = Fr(add(p, UP, -.45)).at(0, 0, 0, 60 * q)
            k.quad(H.p(-.22, 0, 0), H.p(.22, 0, 0), H.p(.22, 0, .4), H.p(-.22, 0, .4), 'l_hang', g=(.4, .4, 0, 0))
    k.can(F.at(6.3, .7, 0, 30), 'mint')
    k.prop('a_board', F.p(8.9, .5, 0), F.d(.3, -1, 0)[:2])
    k.prop('bike_a', F.p(1.6, 2.4, 0), F.d(.05, -1, 0)[:2])
    k.prop('mailbox', F.p(13.35, .55, 0), F.d(.4, -1, 0)[:2])
    k.prop('sakura_young', F.p(1.6, 6., 0), (1, 0))
    k.lamp(W.p(L / 2, 2.4, 1.), rng=7)
    h.service(u, 'f', .4, 5.6)
    h.finish()
    k.gwall(F, 0, 12.2, 0, .1, 'cb', 1.2)
    h.sidegate(.08, x0, 4.2, 'white', 1.4)
    h.sidegate(x1, 13.72, 8.4, 'white', 1.4)
    k.dryer(F.at(3.4, 11., 0), 2.2, 'tt', 31)
    k.prop('boxes', F.p(8.8, 10.9, 0), (0, -1))
    k.cbox(F, 3.3, .1, -.1, 7.1, 1.6, .9)
    k.cbox(F, 9.3, .1, -.1, 12.2, 1.6, .9)
    k.cbox(F, 12.9, 3.1, -.1, 13.6, 5.4, .8)
    k.gwall(F, 13.75, 8.4, 13.75, 12.2, 'cb', 1.2)


# ================================================================ 旧汐见气象观测所
def observatory(k):
    k.mark('观测所')
    h = House(k, lot=(-66.3, -8.2, -52.6, 8.2), front='E', z=Z3, np=3, id='obs', ground='g_grass', trim='white', fr='white')
    F = h.F                                                  # x 往北 0..16.4，y 往西
    cx = 8.2
    w = 'w_sid_mint'
    x0, x1, y0, y1 = 2.4, 14., 3.2, 10.8
    z2, ze = 3.45, 6.7
    a = h.body(x0, y0, x1, y1, 0, z2, w, base=.55, bt='s_brick', corner='white')
    b = h.body(x0, y0, x1, y1, z2, ze, w, corner='white', col=False, solid=False)
    k.cprism(F, rc(x0, y0, x1, y1), z2, ze + 2.)
    tw = 2.1
    t = h.body(cx - tw, y0 - 2.2, cx + tw, y0 + 2., 0, 9.6, w, base=.55, bt='s_brick', corner='white')
    for q, z, o in ((a, 3.35, .07), (t, 3.355, .075), (b, 6.45, .1), (t, 6.455, .105), (t, 9.3, .12)):
        h.band(q, z, .18, o, 'white', .02)
    for q, z in ((b, 6.63), (t, 9.48)):                      # 檐下齿饰
        for f in 'frbl':
            W, L = h.wf(q, f)
            n = round(L / .56)
            for i in range(n):
                k.box(W, L * (i + .5) / n - .07, z - .16, .1, L * (i + .5) / n + .07, z + .02, .24, 'white', skip='zY')
    k.hip(F, x0, y0, x1, y1, ze, .98, 'r_mgreen', .42, 'white', 'offwhite', 'white', 0., (0, 1, 2, 3))
    zt = 9.6
    k.hip(F, cx - tw, y0 - 2.2, cx + tw, y0 + 2., zt, 1.75, 'r_mgreen', .38, 'white', 'offwhite', None)
    top = zt + 2.1 * 1.75 + .1
    c = F.p(cx, y0 - .1, 0)
    # 风向标
    k.lathe(Fr((c[0], c[1], Z3 + top)), [(.16, 0), (.1, .25), (.13, .32), (.05, .45), (.03, 1.5)], 10, 'brass')
    k.ball(Fr((c[0], c[1], Z3 + top + .62)), .1, 10, 6, 'brass')
    for a_, s in ((0, 'E'), (90, 'N')):
        d = (math.cos(math.radians(a_)), math.sin(math.radians(a_)), 0)
        p = (c[0], c[1], Z3 + top + .9)
        k.beam(add(p, d, -.42), add(p, d, .42), .03, .03, 'brass')
        for sg in (-1, 1):
            k.ball(Fr(add(p, d, .44 * sg)), .045, 6, 4, 'brass')
    o = (c[0], c[1], Z3 + top + 1.42)
    k.begin('A_vane', o)
    G = Fr(o).at(0, 0, 0, 35)
    k.lathe(G, [(.05, -.06), (.05, .06), (0, .1)], 8, 'brass')
    k.beam(G.p(-.7, 0, .05), G.p(.75, 0, .05), .03, .035, 'brass')
    for sg in (1, -1):                                        # 箭头和鲸鱼尾
        Q = Fr(G.p(0, -.012 * sg, .06), G.d(sg, 0, 0), G.z, G.d(0, -sg, 0))
        for q in ([(.72, -.12), (1.05, 0), (.72, .12)], [(-1.05, .22), (-.98, .02), (-.6, -.12), (-.35, -.02), (-.4, .14), (-.72, .1)]):
            k.flat(Q, [(x * sg, z) for x, z in q], 'brass')
    k.end()
    k.movers.append(dict(object='A_vane', kind='turn', axis=(0., 0., 1.), amount=38, seconds=7., on='loop'))
    # 正门：台阶、门廊、柱、小山花
    W, L = h.wf(t, 'f')
    dw = 1.5
    t.holes['f'].append((L / 2 - dw / 2 - .05, .55, dw + .1, 2.35))
    Wd = W.at(0, .55, 0)
    k.ring(Wd, L / 2 - dw / 2 - .06, -.02, dw + .12, 2.38, .07, -.14, .05, 'white')
    for i in range(2):
        u0 = L / 2 - dw / 2 + i * dw / 2
        k.quad(Wd.p(u0, .0, -.12), Wd.p(u0 + dw / 2, .0, -.12), Wd.p(u0 + dw / 2, 2.3, -.12), Wd.p(u0, 2.3, -.12), 'd_dark')
        k.box(Wd, L / 2 - .1 + i * .15, .95, -.12, L / 2 - .06 + i * .15, 1.2, -.06, 'brass', skip='z')
    py = y0 - 2.2
    for i in range(3):
        k.box(F, cx - 1.7 + i * .1, py - 1.7 + i * .3, -.05, cx + 1.7 - i * .1, py + .02, .178 * (i + 1), 'conc', .02, skip='zY', top='g_step')
    k.cquad(F.p(cx - 1.7, py - 2., 0), F.p(cx + 1.7, py - 2., 0), F.p(cx + 1.7, py - 1.1, .55), F.p(cx - 1.7, py - 1.1, .55))
    k.cbox(F, cx - 1.7, py - 1.1, -.1, cx + 1.7, py, .55)
    for s in (-1, 1):
        k.crail(F.p(cx + s * 1.62, py - 1.9, .1), F.p(cx + s * 1.62, py, .55), .9)
        k.box(F, cx + s * 1.6 - .14, py - 1.72, 0, cx + s * 1.6 + .14, py, .82, 's_brick', skip='zY', top='conc')
        q = F.at(cx + s * 1.25, py - .85, .54)
        k.box(q, -.16, -.16, 0, .16, .16, .3, 'white', .02, skip='z')
        k.lathe(q, [(.12, .3), (.1, .36), (.085, 2.1), (.12, 2.18)], 12, 'white')
        k.box(q, -.16, -.16, 2.18, .16, .16, 2.28, 'white', .015)
    k.box(F, cx - 1.6, py - 1.1, 2.82, cx + 1.6, py + .01, 3.02, 'white', .02, skip='Y')
    k.gable(F, cx - 1.6, py - 1.1, cx + 1.6, py + .2, 3.02, .55, 'r_mgreen', .16, .14, wall='offwhite', trim='white', gut=None, axis='y', vent=False, orn=False)
    k.lamp(F.p(cx, py - .8, 2.5), rng=6)
    G = Fr(F.p(cx, py - .55, 2.82), F.x, tuple(-e for e in F.y), tuple(-e for e in F.z))
    k.lathe(G, [(.03, 0), (.03, .12), (.12, .16), (.13, .34), (.05, .42), (0, .42)], 10, 'M_lamp')
    # 塔上的圆窗和高窗
    for f in 'flr':
        W, L = h.wf(t, f)
        L2 = L / 2 if f == 'f' else (L - 1.0) / 2 if f == 'l' else (L + 0.) / 2 - .5
        if f == 'f':
            h.win(t, f, L / 2 - .55, 4., 1.1, 1.95, 'pd_lace', 'white', 'case', mull=(2, 3))
        G = W.at(L / 2, 8., 0)
        k.lathe(G, [(.62, 0), (.62, .08), (.5, .08), (.5, .02)], 18, 'white')
        R = k.R['ps_frost']
        k.disc(G, .5, 18, 'ps_room', .02, B=.7)
        for i in range(2):
            q = G.at(0, 0, .03, 90 * i)
            k.box(q, -.5, -.02, 0, .5, .02, .03, 'white', skip='zxX')
    W, L = h.wf(t, 'b')
    # 主楼的竖长窗（带窗楣）
    for q, v, hh in ((a, 1.15, 1.85), (b, 4.35, 1.6)):
        for f, us in (('f', (.55, 2.0, 8.5, 9.95)), ('b', (.8, 2.8, 5.2, 7.6, 9.8)), ('l', (.9, 3.2, 5.5)), ('r', (.9, 3.2, 5.5))):
            for j, u in enumerate(us):
                h.win(q, f, u, v, 1.05, hh, ('pd_lace', 'pd_lemon', 'pd_room', 'pd_lace', 'pd_plant')[(j + (q is b)) % 5], 'white', 'case', mull=(2, 3))
                W, L = h.wf(q, f)
                k.box(W, u - .16, v + hh + .06, 0, u + 1.21, v + hh + .15, .12, 'white', .01, skip='z')
    # 屋顶：烟囱、老虎窗、风速计
    for x in (4.4, 12.):
        k.box(F, x - .35, 8.4, 8., x + .35, 9.1, 10.9, 's_brick', skip='zZ')
        k.box(F, x - .44, 8.31, 10.9, x + .44, 9.19, 11.02, 'white', .02)
        for i in (-.16, .16):
            k.lathe(F.at(x + i, 8.75, 11.02), [(.11, 0), (.09, .3), (.12, .33), (.12, .4), (.07, .4), (.06, .2)], 8, 'terra')
    zr = ze + (y1 - y0) / 2 * .98
    q = F.p(x1 - 4.2, (y0 + y1) / 2, zr)
    k.tube([q, add(q, UP, 1.5)], .03, 6, 'steel')
    o = add(q, UP, 1.55)
    k.begin('A_anemo', o)
    G = Fr(o)
    k.lathe(G, [(.04, -.05), (.04, .05), (0, .08)], 8, 'steel')
    for i in range(3):
        d = G.at(0, 0, 0, 120 * i)
        k.beam(d.p(0, 0, 0), d.p(.36, 0, 0), .018, .018, 'steel')
        C = Fr(d.p(.4, .0, 0), d.z, d.x, d.y)
        k.lathe(C, [(.1, .02), (.08, -.05), (0, -.09)], 8, 'red')
        k.lathe(Fr(C.o, C.x, tuple(-e for e in C.y), tuple(-e for e in C.z)), [(.1, -.02), (.07, -.0), (0, .02)], 8, 'red')
    k.end()
    k.movers.append(dict(object='A_anemo', kind='turn', axis=(0., 0., 1.), amount=360, seconds=1.4, on='loop'))
    h.service(b, 'r', .5, 6.1)
    h.eq('meter', a, 'r', 7.0, 1.5, w=.2, top=3.2)
    h.finish()
    # 前院：白栅栏、百叶箱、雨量筒、名牌、绣球
    pt = k.paint
    for a_, b_ in ((.1, cx - 1.7), (cx + 1.7, 16.3)):
        k.rail([F.p(a_, .15, 0), F.p(b_, .15, 0)], .85, 'white', 'bars', .16, 1.9, .1)
        k.cbox(F, a_, .08, -.1, b_, .22, 1.2)
    for s in (-1.7, 1.7):
        k.box(F, cx + s - .13, .02, -.05, cx + s + .13, .28, 1.05, 'white', .02, skip='z')
        k.ball(F.at(cx + s, .15, 1.13), .12, 10, 6, 'white')
        k.cbox(F, cx + s - .13, .02, -.1, cx + s + .13, .28, 1.2)
    W = Fr(F.p(cx + 1.7 + .35, -.0 + .06, 0), F.x, F.z, tuple(-e for e in F.y))
    sign(k, W, 0.1, .42, 'pr_obs', .03, 'wd')
    G = F.at(14.4, 1.7, 0)                                    # 百叶箱
    for x in (-.32, .32):
        for y in (-.26, .26):
            post4(k, x, y, -.05, 1.1, .07, 'white', F=G)
    k.box(G, -.42, -.36, 1.1, .42, .36, 1.75, 'louver', .012)
    k.box(G, -.52, -.46, 1.75, .52, .46, 1.81, 'white', .015)
    k.box(G, -.36, -.3, 1.81, .36, .3, 1.88, 'white', .015)
    k.cbox(G, -.45, -.4, 0, .45, .4, 1.8)
    k.lathe(F.at(12.6, 1.4, 0), [(.12, 0), (.12, .55), (.14, .57), (.14, .62), (.1, .62), (.08, .4), (0, .4)], 12, 'copper')
    for i in range(5):
        k.prop('flowers_a' if i % 2 else 'flowers_b', F.p(.9 + i * 1.05, .8, 0), F.d(0, -1, 0)[:2])
    for x, y in ((1.3, 2.6), (5.2, 2.5), (11., 2.6), (15.4, 4.4)):
        k.prop('bush_round', F.p(x, y, 0), (1, 0), 1.05)
    k.prop('sakura_c', F.p(1.4, 5.4, 0), (1, 0))
    k.prop('pine', F.p(15.2, 9.6, 0), (1, 0))
    k.gwall(F, 16.4, .3, 16.4, 13.6, 'wood', 1.2)
    k.gwall(F, 0, 13.6, 0, .3, 'wood', 1.2)


# ================================================================ 猫的集会
def catlot(k):
    k.mark('猫的空地')
    F = F0
    x0, x1, y0, y1 = 28.6, 44.6, -34.7, -20.4
    pt = k.paint
    pt.append(('g_dirt', [(29.4, -34.6), (43.6, -34.6), (43.9, -29.), (42.2, -24.2), (37.6, -21.4), (33.8, -20.4), (32., -20.4), (30.4, -24.), (29.4, -28.)], Z0))
    k.lots.append(dict(rect=(x0, y0, x1, y1), z=Z0, ground='g_grass', id='cat'))
    # 三根水泥管
    def pipe(x, y, z, yaw):
        G = F.at(x, y, z, yaw)
        Q = Fr(G.p(-1.15, 0, .66), G.y, G.z, G.x)
        for s, r in ((1, .66), (-1, .54)):
            n = 26
            for j in range(n):
                t0, t1 = TAU * j / n, TAU * (j + 1) / n
                p = [Q.p(math.cos(t0) * r, math.sin(t0) * r, 0), Q.p(math.cos(t1) * r, math.sin(t1) * r, 0), Q.p(math.cos(t1) * r, math.sin(t1) * r, 2.3), Q.p(math.cos(t0) * r, math.sin(t0) * r, 2.3)]
                k.quad(*(p if s > 0 else p[::-1]), 'conc' if s > 0 else 'concd', smooth=True, ao=1. if s > 0 else .72)
        for z_, s in ((0, -1), (2.3, 1)):
            n = 26
            for j in range(n):
                t0, t1 = TAU * j / n, TAU * (j + 1) / n
                p = [Q.p(math.cos(t0) * .54, math.sin(t0) * .54, z_), Q.p(math.cos(t0) * .66, math.sin(t0) * .66, z_), Q.p(math.cos(t1) * .66, math.sin(t1) * .66, z_), Q.p(math.cos(t1) * .54, math.sin(t1) * .54, z_)]
                k.quad(*(p if s > 0 else p[::-1]), 'offwhite')
        k.cbox(G, -1.15, -.6, 0, 1.15, .6, 1.25)
    pipe(37.2, -23.9, Z0, 14)
    pipe(36.85, -25.28, Z0, 14)
    pipe(37.02, -24.6, Z0 + 1.13, 14)
    k.box(F.at(36.4, -26.05, Z0, 14), -.1, -.1, 0, .1, .1, .12, 'wd', skip='z')
    # 猫屋：两层木屋，圆门洞，软垫
    G = F.at(41.6, -26.6, Z0, -62)
    for i, (z, w) in enumerate(((.18, 1.3), (.78, .8))):
        W = Fr(G.p(-w / 2, -.35, z), G.x, G.z, tuple(-c for c in G.y))
        k.box(G, -w / 2, -.35, z, w / 2, .35, z + .56, 'wl', skip='y')
        n = 10
        hx = [w * .3] if i == 0 else [w * .5]
        c = hx[0]
        ar = [(c - .17, .06)] + [(c - .17 * math.cos(math.pi * j / n), .3 + .17 * math.sin(math.pi * j / n)) for j in range(n + 1)] + [(c + .17, .06)]
        k.flat(W, [(0, 0), (c - .17, 0)] + ar + [(c + .17, 0), (w, 0), (w, .56), (0, .56)], 'wl')
        k.quad(W.p(c - .2, 0, -.04), W.p(c + .2, 0, -.04), W.p(c + .2, .5, -.04), W.p(c - .2, .5, -.04), 'dark')
    k.box(G, -.72, -.45, .74, -.42, .42, .79, 'mint', .012)
    k.box(G, .42, -.45, .74, .72, .42, .79, 'mint', .012)
    k.box(G, -.5, -.46, 1.34, .5, .42, 1.4, 'red', .015)
    for x in (-.6, .6):
        k.box(G, x - .05, -.3, -.02, x + .05, .3, .18, 'wd', skip='zZ')
    k.cbox(G, -.7, -.4, 0, .7, .4, 1.35)
    k.ball(Fr(G.p(.38, -.2, .79)), .2, 10, 4, 'rose', .35, 0.)
    # 食盆、水盆、纸箱、旧轮胎、铁桶、小告示
    for x, y, c in ((40.2, -27.9, 'sky'), (40.6, -28.3, 'rose'), (39.8, -28.4, 'mint')):
        k.lathe(F.at(x, y, Z0), [(.13, 0), (.11, .06), (.09, .06), (.07, .025), (0, .025)], 10, c)
    G = F.at(31.1, -31.9, Z0, 25)
    for s in (0, 1):
        k.lathe(G.at(0, 0, .2 * s), [(.2, .02), (.33, 0), (.36, .05), (.36, .15), (.33, .2), (.2, .18), (.17, .1), (.2, .02)], 14, 'rubber')
    G = F.at(43.2, -31.9, Z0)
    for x, y, z, c in ((0, 0, 0, 'sky'), (.62, -.1, 0, 'mint'), (.3, .5, 0, 'orange')):
        k.lathe(G.at(x - .4, y, z), [(.28, 0), (.285, .28), (.3, .3), (.285, .32), (.285, .58), (.3, .6), (.285, .62), (.28, .88), (.25, .88), (0, .86)], 12, c)
    k.cbox(G, -.8, -.4, 0, .5, .8, 1.)
    k.prop('crates', (31.2, -23.4, Z0), (.4, -1))
    k.prop('boxes', (30.3, -30.4, Z0), (1, -.2))
    k.prop('bench_wood', (31.8, -28.7, Z0), (1, .1))
    k.prop('tree_green_b', (42.4, -22.6, Z0), (1, 0))
    k.prop('sakura_c', (30.6, -26.6, Z0), (0, 1))
    k.prop('bush_round', (43.4, -28.8, Z0), (1, 0))
    k.prop('bush_round', (29.8, -33.4, Z0), (1, 0), .8)
    polesign(k, 35.2, -34.0, Z0, 'S', 'pr_catsign', 1.9)
    k.tufts([(29.2 + .1 * h01(i), -33. + i * 1.15, Z0) for i in range(11)] + [(44.1, -33.8 + i * 1.05, Z0) for i in range(12)] + [(34.8 + i * .9, -20.9 - .2 * (i % 2), Z0) for i in range(8)] + [(38.4, -25.4, Z0), (35.6, -24.4, Z0), (37.6, -23., Z0), (42.3, -31.6, Z0)], 'l_tuft', .55, 7)
    k.tufts([(39.6, -22.2, Z0), (41., -24.6, Z0), (31.6, -32.2, Z0), (43.2, -25.6, Z0)], 'l_fwhite', .5, 8)
    k.tufts([(30.2, -24.6, Z0), (36.4, -22.2, Z0), (43.6, -30.2, Z0)], 'l_fyellow', .5, 9)
    for x, y in ((32.4, -25.6), (31.2, -29.2)):
        k.decal(F, x, y, 2., 2., 'l_petals', Z0 + .014, 40)
    k.gwall(F, x1, y1, x1, -34.6, 'cb', 1.2)
    k.gwall(F, 28.7, y0, 30.4, y0, 'mesh', 1.2)
    k.gwall(F, 36.4, y0, x1, y0, 'mesh', 1.2)
    for x in (31.1, 32.35, 34.15, 35.7):
        k.prop('bollard', (x, -34.75, Z0), (0, -1))


# ================================================================ 月租停车场
def parking(k):
    k.mark('停车场')
    F = F0
    x0, x1, y0, y1 = 44.6, 72.5, -41.4, -20.6
    k.lots.append(dict(rect=(44.6, -34.7, x1, y1), z=Z0, ground='g_asphalt', id='lot'))
    k.paint.append(('g_asphalt', rc(54.2, -41.6, 72.5, -34.7), Z0))
    # 两排车位
    for i in range(8):
        x = 54.6 + i * 2.5
        k.rect((x - .06, -26.4, Z0 + .012), (1, 0, 0), (0, 1, 0), .12, 5., 'g_white')
        if i < 7:
            k.box(F, x + .5, -21.9, Z0, x + 2., -21.7, Z0 + .13, 'conc', .02, skip='z')
    for i in range(4):
        y = -34. + i * 2.6
        k.rect((45.3, y - .06, Z0 + .012), (1, 0, 0), (0, 1, 0), 5., .12, 'g_white')
        if i < 3:
            k.box(F, 45.7, y + .55, Z0, 45.9, y + 2.05, Z0 + .13, 'conc', .02, skip='z')
    for id, x, y, d in (('car_sedan', 55.85, -24.1, (0, 1)), ('car_van', 60.85, -24.1, (0, -1)), ('car_kei', 63.35, -23.7, (0, 1)), ('truck_small', 70.85, -24.1, (0, -1)), ('car_kei', 47.7, -32.7, (1, 0)), ('car_sedan', 48.0, -27.5, (-1, 0))):
        k.prop(id, (x, y, Z0), d)
    k.prop('scooter', (66.4, -22.6, Z0), (0, -1))
    k.prop('cone', (68.2, -25.9, Z0), (0, -1))
    k.gwall(F, 72.5, -41.6, 72.5, y1 - .1, 'mesh', 1.3)
    G = F.at(56.2, -41.3, Z0)
    for x in (.05, 1.0):
        post4(k, x, 0, -.05, 2.35, .07, 'lgray', F=G)
    W = Fr(G.p(.05, -.04, 0), G.x, G.z, tuple(-c for c in G.y))
    sign(k, W, 0., 1.15, 'pr_lot', .03, 'sky')
    k.cbox(G, 0, -.05, 0, 1.05, .05, 2.3)
    k.gwall(F, 57.8, -41.5, 66.2, -41.5, 'low', .5)
    k.hedge(F, 58., -41.4, 66., -41.4, .34)
    k.prop('sakura_b', (69.4, -39.2, Z0), (1, 0))
    k.prop('vending_a', (45.3, -23.4, Z0), (1, 0))
    k.prop('bins', (45.2, -24.7, Z0), (1, 0))
    k.paint.insert(0, ('g_grass', [(66.4, -41.6), (72.5, -41.6), (72.5, -35.6), (69.6, -36.2), (66.4, -39.)], Z0))
    k.decal(F, 68.4, -37.8, 2., 2., 'l_petals', Z0 + .014, 25)


# ================================================================ 菜园
def garden(k):
    k.mark('菜园')
    F = F0
    pt = k.paint
    k.lots.append(dict(rect=(18.6, -72.4, 49.8, -58.4), z=Z0, ground='g_dirt', id='garden'))
    k.lots.append(dict(rect=(18.6, -58.4, 35.2, -55.2), z=Z0, ground='g_grass', id='garden2'))
    beds = [(21., -70.6, 25.4, -69.), (21., -67.8, 25.4, -66.2), (21., -65., 25.4, -63.4), (27.2, -70.6, 32., -69.), (27.2, -67.8, 32., -66.2), (27.2, -65., 32., -63.4), (37.4, -70.6, 43., -69.), (37.4, -67.8, 43., -66.2)]
    for i, r in enumerate(beds):
        x0, y0, x1, y1 = r
        k.box(F, x0, y0, -.05, x1, y1, Z0 + .2, 'wl', .02, skip='z')
        k.box(F, x0 + .07, y0 + .07, Z0 + .19, x1 - .07, y1 - .07, Z0 + .225, 'soil', skip='z', top='g_soil')
        n = int((x1 - x0 - .4) / .52)
        for a in range(n):
            for b in range(3):
                q = h01('bed', i, a, b)
                p = F.at(x0 + .4 + a * .52, y0 + .36 + b * .44, Z0 + .18, 90 * q)
                t = 'l_veg' if i % 3 != 1 else ('l_fyellow' if i % 2 else 'l_tuft')
                s = .42 + .14 * q
                k.card(p, s, s * .8, t, g=(0, 0, .25, .25))
                k.card(p.at(0, 0, 0, 90), s, s * .8, t, g=(0, 0, .25, .25))
        k.cbox(F, x0, y0, -.1, x1, y1, .9)
    # 竹架上的豆苗
    for i in range(6):
        y = -61.6
        x = 21.2 + i * .9
        k.tube([(x, y - .4, Z0), (x + .12, y, 1.95)], .014, 5, 'straw')
        k.tube([(x, y + .4, Z0), (x + .12, y, 1.95)], .014, 5, 'straw')
        k.quad((x - .35, y - .36, Z0 + .1), (x + .5, y - .36, Z0 + .1), (x + .5, y - .04, 1.7), (x - .35, y - .04, 1.7), 'l_ivy', g=(0, 0, .25, .25))
    k.tube([(21., y, 1.93), (26., y, 1.93)], .016, 5, 'straw')
    k.cbox(F, 20.8, -62.1, 0, 26.2, -61.1, 1.8)
    # 工具棚、水缸、稻草人
    G = F.at(44.6, -62.4, Z0)
    k.box(G, 0, 0, 0, 3.2, 2.2, 2.1, 'w_wood_l', skip='zZ')
    k.shed(G, 0, 0, 3.2, 2.2, 2.1, .2, 'r_msilver', .3, .25, .2, 'wm', 'w_wood_l', gut=None)
    W, L = G.wall(0, 0, 3.2, 0, 0)
    k.box(W, .5, .04, 0, 1.4, 1.9, .04, 'wm', .01, skip='z')
    k.box(W, 1.25, .95, .04, 1.3, 1.1, .08, 'steel', skip='z')
    k.win(W, 2., 1.1, .8, .6, 'ps_room', 'wm', 'case')
    for i, x in enumerate((.12, .28)):
        k.tube([W.p(x, 0, .16), W.p(x, 1.4, .05)], .016, 5, 'wl')
        k.box(W, x - .07, .0, .12, x + .07, .22, .16, 'steel', skip='')
    k.cprism(G, rc(0, 0, 3.2, 2.2), -.1, 2.6)
    k.solid.append(rc(44.6, -62.4, 47.8, -60.2))
    k.lathe(F.at(43.6, -61.8, Z0), [(.32, 0), (.42, .4), (.36, .72), (.4, .76), (.34, .76), (0, .7)], 14, 'terra')
    k.cbox(F, 43.2, -62.2, 0, 44., -61.4, 1.)
    k.can(F.at(43.2, -63.1, Z0, 200), 'sky')
    k.bucket((26.3, -68.2, Z0), .14, .24, 'alu')
    G = F.at(34.7, -68.4, Z0, 160)
    k.tube([G.p(0, 0, 0), G.p(0, 0, 1.75)], .025, 6, 'wl')
    k.tube([G.p(-.6, 0, 1.25), G.p(.6, 0, 1.25)], .02, 6, 'wl')
    k.shirt(G.p(0, -.03, 1.42), G.x, 'f_check', 1.35)
    k.ball(G.at(0, 0, 1.68), .15, 10, 7, 'rope')
    k.lathe(G.at(0, 0, 1.76), [(.34, 0), (.17, .04), (.15, .2), (0, .22)], 12, 'straw')
    k.cbox(G, -.3, -.2, 0, .3, .2, 1.6)
    # 小温室
    G = F.at(37.6, -64.8, Z0)
    ar = [(0, 0), (0, 1.1), (.5, 1.85), (1.5, 2.2), (2.5, 1.85), (3., 1.1), (3., 0)]
    for i in range(4):
        k.tube([G.p(i * 1.6, y, z) for y, z in ar], .028, 6, 'white', caps=False)
    for i in range(3):
        for (ya, za), (yb, zb) in zip(ar, ar[1:]):
            P = [G.p(i * 1.6, ya, za), G.p(i * 1.6 + 1.6, ya, za), G.p(i * 1.6 + 1.6, yb, zb), G.p(i * 1.6, yb, zb)]
            k.quad(*P, 'glass')
    k.tube([G.p(0, 1.5, 2.2), G.p(4.8, 1.5, 2.2)], .02, 5, 'white')
    for i in range(6):
        k.pot(G.p(.5 + i * .75, .5, 0), .14, .22, 'terra', 'l_f' + ('red', 'yellow', 'white')[i % 3], .5)
        k.pot(G.p(.5 + i * .75, 2.4, 0), .14, .22, 'terra', 'l_veg', .45)
    k.cbox(G, 0, 0, 0, 4.8, 3., 2.)
    k.prop('bench_wood', (30.4, -57.3, Z0), (0, -1))
    k.prop('tree_green_a', (22.4, -57.2, Z0), (1, 0))
    k.prop('sakura_a', (46.6, -68.8, Z0), (1, 0))
    k.prop('crates', (33.4, -64.4, Z0), (-1, 0))
    k.gwall(F, 18.7, -72.4, 49.7, -72.4, 'wood', 1.2)
    k.hedge(F, 35.6, -59.1, 43.4, -59.1, Z0)
