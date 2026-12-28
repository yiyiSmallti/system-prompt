"""二十九户人家：每户的户型、朝向、墙面屋面、院墙、停车和院子里的东西。"""
from houses import *
from terrain import Z0, Z1, Z2, Z3

T = dict(A=wafu, B=showa, C=cube, D=shedh, E=nanou, F=narrow, G=lshape, H=hiraya, I=nisetai)


def door_x(t, s):
    """玄关中心在宅地里的 x（镜像前）。"""
    d = dict(A=(1.5, 10.6, -1.6), B=(1.7, 9.6, -2.43), C=(1., 0, 4.75), D=(1.6, 0, 1.82), E=(1.9, 0, 5.89), F=(1.5, 0, 4.27), G=(1.4, 0, 5.92), H=(1.3, 11.8, -2.05), I=(1.3, 9.4, -1.23))[t]
    if t == 'G':
        return s.get('dx', 1.4) + s.get('bw', 11.4) - s.get('ww', 4.6) - 1.35 + .47
    return s.get('dx', d[0]) + (s.get('bw', d[1]) if d[1] else 0.) + d[2]


def home(k, n, t, lot, front, z, **s):
    k.mark('住宅 %02d%s' % (n, t))
    h = T[t](k, lot=lot, front=front, z=z, np=n, id='h%02d' % n, **s)[0]
    h.t = t
    return h


# ---- 院子里的东西，坐标都是宅地架
def shelf(h, x, y, yaw=0., w=1.1, seed=0, tex='ww'):
    h.k.shelf(h.at(x, y, 0, yaw).at(-w / 2, 0, 0), w, seed=seed, tex=tex)
    h.k.cbox(h.at(x, y, 0, yaw), -w / 2, 0, -.1, w / 2, .72, .8)


def dry(h, x, y, yaw=0., L=2.2, kinds='sbt', seed=0):
    G = h.at(x, y, 0, yaw).at(-L / 2, 0, 0)
    h.k.dryer(G, L, kinds, seed)
    for u in (0, L):
        h.k.cbox(G, u - .16, -.16, -.1, u + .16, .16, 1.7)


def dog(h, x, y, yaw=0., tex='red'):
    G = h.at(x, y, 0, yaw).at(-.4, -.5, 0)
    h.k.doghouse(G, tex=tex)
    h.k.cbox(G, 0, 0, -.1, .8, .95, 1.)


def trike(h, x, y, yaw=0., tex='red'):
    h.k.trike(h.at(x, y, 0, yaw), tex)


def pots(h, pts, cols=('pink', 'white', 'yellow', 'red', 'blue', 'lilac'), r=.13, tex=('terra', 'white', 'terra', 'skyl')):
    for i, p in enumerate(pts):
        q = h01(h.np, i, p)
        rr_ = r * (.8 + .5 * q)
        x, y, z = (*p, 0.)[:3]
        h.k.pot(h.P(x, y, z), rr_, rr_ * 1.55, tex[(i + h.np) % len(tex)], 'l_tuft' if q > .78 else 'l_f' + cols[(i + h.np) % len(cols)], rr_ * 3.2, 60 * q)


def bed(h, x0, y0, x1, y1, cols=('pink', 'white', 'yellow'), hgt=.24, tex='s_brick', veg=False):
    """砌了边的小花坛（或菜畦）。"""
    k, F = h.k, h.F
    a, c = sorted((h.X(x0), h.X(x1)))
    k.box(F, a, y0, -.05, c, y1, hgt, tex, skip='zZ')
    k.box(F, a - .03, y0 - .03, hgt, c + .03, y1 + .03, hgt + .05, 'conc', .012, skip='z', top='soil')
    nx, ny = max(1, round((c - a) / .42)), max(1, round((y1 - y0) / .42))
    for i in range(nx):
        for j in range(ny):
            q = h01(h.np, x0, y0, i, j)
            p = F.p(a + (c - a) * (i + .5) / nx + (q - .5) * .1, y0 + (y1 - y0) * (j + .5) / ny, hgt + .04)
            t = 'l_veg' if veg and (j % 2 or q > .6) else 'l_f' + cols[int(q * 97) % len(cols)]
            G = Fr(p).at(0, 0, 0, 180 * q)
            s = .4 + .12 * q
            k.card(G, s * 1.15, s, t, g=(0, 0, .3, .3))
            k.card(G.at(0, 0, 0, 85), s * 1.15, s, t, g=(0, 0, .3, .3))
    k.cbox(F, a, y0, -.1, c, y1, .6)


def tuft(h, pts, tex='l_tuft', s=.45):
    h.k.tufts([h.P(x, y, 0.) for x, y in pts], tex, s, h.np)


def bike(h, x, y, dx=0., dy=-1., id='bike_a'):
    h.prop(id, x, y, dx, dy)


def go(h, y1, w=1.05, tex='g_flag', x=None, y0=-.02):
    """院门到玄关的小路。"""
    x = door_x(h.t, h.s) if x is None else x
    h.path(x, y0, y1, w, tex)


def homes(k):
    H = {}

    def new(n, t, lot, front, z, **s):
        H[n] = h = home(k, n, t, lot, front, z, **s)
        return h
    # ================================================ 坡下，主街南侧
    h = new(0, 'E', (17.4, -20.4, 31.6, -4.), 'N', Z0, w1='w_pink', roof='r_terra', shut='louver_mint', dx=2.3, dy=5.2, door='d_mint', dry='tts', futon=((.4, 'f_lemon'),))
    h.yard('brick', 1.1, 7.35, 1.6, 'bars', 'black', 's_brick', sides='lb', lamp=True)
    go(h, 3.3, 1.2, 'g_terra')
    bed(h, .5, .55, 6.4, 1.15, ('red', 'white', 'pink'))
    shelf(h, 12.6, 4.4, 0, 1.2, 1)
    trike(h, 9.6, 2.3, 40, 'red')
    dry(h, 5., 14.6, 0, 2.4, 'sbt', 1)
    pots(h, ((6.75, 3.3), (6.95, 3.65), (9.2, 3.5)))
    h.prop('sakura_young', 11.9, 2.4)
    h.prop('bush_round', 1.2, 2.2, scale=.9)
    h.prop('bush_round', 13.2, 9.5)
    bike(h, 13.1, 6.7, 0, -1)
    tuft(h, ((.4, 6), (.5, 9), (13.9, 12.), (2., 16.), (9., 16.1)))

    h = new(1, 'G', (3.6, -34.7, 17.4, -16.2), 'W', Z0, w1='w_sid_mint', roof='r_slate', dy=7.35, door='d_blue', dx=1.3, dry='bst', rail='panel')
    h.yard('wood', 1.2, 5.55, 1.5, 'wood', 'white', 's_rubble', sides='lrb', opens=((13.9, 18.1),))
    go(h, 6.2, 1.1, 'g_brick')
    h.pad('g_conc', 13.8, -.05, 18.2, 6.2)
    h.carport(13.9, 17.8, .7, 5.9)
    h.prop('car_kei', 15.85, 3.1)
    bed(h, 7.95, .7, 12.6, 1.35, ('yellow', 'white', 'blue'))
    dog(h, 2.3, 2.6, 35, 'red')
    shelf(h, 1.4, 5.9, 90, 1.1, 4)
    h.prop('tree_green_b', 16.4, 10.2)
    h.prop('bush_round', 3.9, 1.1, scale=.85)
    dry(h, 14.9, 7.8, 0, 2.2, 'tsb', 2)
    pots(h, ((5.05, 5.75), (4.7, 5.95), (4.75, 5.6), (14.2, 6.6), (17.4, 6.5)))
    tuft(h, ((13.4, 7.), (17.9, 8.2), (18., 12.), (.5, 12.6)))

    h = new(2, 'F', (17.4, -34.7, 28.6, -20.4), 'S', Z0, dx=1., dy=2.5, w1='w_tile_gray', w2='w_sid_blue', w3='w_white')
    h.yard('mesh', 1.1, None, sides='r', opens=((.0, 7.),))
    h.pad('g_conc', .2, -.05, 7., 2.55)
    h.bars(.05, 1., 3.2)
    h.k.gwall(h.F, 7.05, 0.1, 7.05, 6.4, 'mesh', 1.1, far=False)
    h.prop('bike_b', 7.9, 3., 0, -1)
    h.prop('scooter', 8.9, 2.4, .2, -1)
    shelf(h, 9.9, 6.2, 0, 1.2, 7, 'wm')
    pots(h, ((3.95, 2.2), (6.65, 1.5), (6.62, 1.95), (3.7, 2.3)))
    h.prop('tree_green_a', 9.2, 10.2)
    dry(h, 9., 7.9, 0, 2., 'tb', 3)
    tuft(h, ((8., 5.), (10.8, 8.), (10.7, 12.5), (7.6, 13.7)))
    trike(h, 8.4, 5.4, -30, 'sky')

    # ================================================ 坡下，弯道南侧
    h = new(3, 'B', (3.6, -55.4, 18.2, -39.6), 'W', Z0, w1='w_sid_yellow', roof='r_navy', dx=3.9, bw=9.8, door='d_red', futon=((.3, 'f_whale'),))
    h.yard('cb', 1.3, 10.35, 1.9, 'bars', 'white', 's_rubble', sides='lb', lamp=False)
    go(h, 2.7, 1.2, 'g_flag')
    h.prop('ginkgo', 2., 2.6)
    bed(h, 4.2, .6, 9.6, 1.2, ('lilac', 'white', 'pink'), tex='s_rubble')
    dry(h, 2.1, 7.4, 90, 2.2, 'btt', 5)
    shelf(h, 13.6, 2.2, -90, 1.1, 9)
    h.k.can(h.at(12.6, 3.2, 0, 60), 'mint')
    pots(h, ((14.8, 5.), (14.9, 5.5), (14.75, 6.), (10.2, 2.9)))
    bike(h, 15., 3.2, 0, -1, 'bike_b')
    tuft(h, ((.6, 5.), (.5, 9.6), (15.3, 9.), (6., 14.2), (11., 14.1)))

    h = new(4, 'I', (3.6, -72.4, 18.2, -55.4), 'W', Z0, w1='w_tile_brick', w2='w_white', roof='r_slate', door='d_oak', door2='d_mint')
    h.yard('stone', 1.05, 8.5, 1.9, 'panel', 'bronze', 's_rubble', sides='lrb', opens=((12.7, 16.6),), side='cb')
    go(h, 3.6, 1.3, 'g_conc')
    h.pad('g_conc', 12.6, -.05, 16.7, 6.4)
    h.prop('car_van', 14.7, 3.2)
    h.prop('sakura_young', 3., 2.2)
    trike(h, 5.6, 2.9, 200, 'yellow')
    pots(h, ((1., 4.4), (1.5, 4.45), (2., 4.4), (12.3, 3.9)))
    dry(h, 14.6, 8.8, 90, 2.4, 'stb', 6)
    h.prop('bush_round', 6.6, 1.2)
    h.prop('bush_round', 1.1, 1.3, scale=.85)
    tuft(h, ((.5, 9.), (5., 14.1), (10., 14.2), (16.6, 8.), (16.5, 12.)))

    h = new(5, 'D', (18.2, -55.2, 33., -39.6), 'N', Z0, dy=4.5)
    h.yard('slat', 1.15, 2.45, 1.9, 'panel', 'bronze', 'w_conc', sides='lb', opens=((11.1, 14.6),))
    go(h, 4.6, 1.2, 'g_step')
    h.pad('g_gravel', 4.6, .1, 10.6, 2.9)
    h.pad('g_conc', 11., -.05, 14.7, 6.2)
    h.prop('car_sedan', 12.9, 3.2)
    h.prop('tree_green_a', 7.6, 1.7)
    bed(h, 5., .5, 6.6, 1., ('white', 'lilac'), tex='conc', hgt=.3)
    trike(h, 9.8, 2., 30, 'sky')
    pots(h, ((1.2, 5.5), (1.2, 5.), (4.5, 5.55)), tex=('white', 'dgray', 'white', 'skyl'))
    dry(h, 6., 14., 0, 2.4, 'tst', 8)
    tuft(h, ((.4, 8.), (.5, 12.), (13.6, 9.), (12.6, 14.6)))

    k = h.k
    F0 = Fr()
    h = new(6, 'A', (35.4, -58.2, 49.8, -39.6), 'W', Z0, dx=6.6, dy=4.3, roof='r_navy', w1='w_wood_d')
    wafu_yard(h, 14.4, sides='')
    k.gwall(F0, 41.62, -39.62, 35.5, -39.62, 'plaster', 1.4)
    k.gwall(F0, 49.72, -46.42, 41.62, -39.62, 'plaster', 1.4)
    k.gwall(F0, 35.5, -58.15, 49.7, -58.15, 'wood', 1.2)
    h.pad('g_flag', 14.6, -.05, 16.1, 3.)
    h.stones(((13.8, 2.6), (12.9, 2.9), (12., 2.6), (11.1, 2.3), (10.2, 2.4)))
    h.pad('g_gravel', (6.9, .5), (12.6, .5), (12.6, 1.7), (6., 3.), (5.6, 6.8), (2., 6.4), (1., 2.4))
    k.lantern(h.at(4.6, 4.6))
    k.cbox(h.at(4.6, 4.6), -.25, -.25, -.1, .25, .25, 1.3)
    h.prop('pine', 2.9, 3.4)
    h.prop('bush_round', 4.3, 1.4)
    h.prop('bush_round', 1.3, 5.9, scale=.9)
    h.prop('bush_round', 8.8, .95, scale=.8)
    h.prop('bush_round', 5.4, 7.6)
    dry(h, 11., 13.2, 0, 2.6, 'bb', 9)
    pots(h, ((17.9, 3.3), (18., 3.8), (17.95, 4.3)))
    tuft(h, ((.7, 3.6), (18.2, 7.), (18.1, 10.), (9., 13.7)))

    h = new(7, 'C', (49.8, -61.4, 63.4, -46.6), 'N', Z0)
    h.yard('slat', 1.1, 6.1, 1.6, 'bars', 'bronze', 'w_conc', sides='lr', opens=((.2, 5.6),))
    h.pad('g_conc', .2, -.05, 5.5, 4.2)
    h.pad('g_step', 5.5, 2., 7.6, 4.)
    h.prop('car_sedan', 2.8, 5.2)
    h.prop('tree_green_a', 10.4, 1.9)
    bed(h, 8.2, .45, 12.8, .95, ('white', 'blue'), tex='conc', hgt=.3)
    h.prop('bush_round', 12.6, 2.9, scale=.9)
    bike(h, 5.1, 2.8, 0, -1)
    pots(h, ((7.4, 3.9), (7.7, 4.2)), tex=('dgray', 'white', 'white', 'dgray'))
    tuft(h, ((13.1, 8.), (13., 12.), (.5, 13.)))

    h = new(8, 'F', (63.4, -61.4, 72.6, -46.6), 'N', Z0, dx=1.3, w1='w_tile_brick', w2='w_white', w3='w_wood_l', top='shed', roof='r_mgreen', door='d_oak', shutter='shut_gray', rails='bars', railt='white', dry='tbs', futon=((3.7, 'f_check'),), mir=1)
    h.yard('low', .5, None, sides='l', opens=((.2, 7.1),), side='mesh')
    h.pad('g_conc', .2, -.05, 7.1, 2.65)
    h.bars(.05, 1.3, 3.4)
    h.sidegate(6.9, 9.1, 3.6, 'white', 1.4)
    shelf(h, 7.9, 2.2, 0, 1., 12)
    pots(h, ((4.2, 2.3), (6.7, 1.9), (6.75, 1.5)))
    tuft(h, ((8.7, 1.), (7.4, .9), (8.8, 6.), (.6, 6.)))

    # ================================================ 坡下，北侧小巷
    h = new(10, 'G', (3.6, 50., 19., 72.6), 'S', Z0, mir=1, w1='w_cream', w2='w_wood_l', roof='r_red', dx=1.5, dy=9.4, door='d_oak', pane='pw_plant', flw=('red', 'pink'), dry='stb', futon=((2.9, 'f_rose'),))
    h.yard('stone', 1.05, 5.6, 1.6, 'bars', 'white', 's_rubble', sides='lrb', side='cb')
    go(h, 8.2, 1.1, 'g_flag')
    h.prop('sakura_c', 11.2, 2.6)
    bed(h, 7.8, .6, 14.6, 1.2, ('pink', 'white', 'lilac'), tex='s_rubble')
    dog(h, 2.1, 4., 60, 'red')
    dry(h, 3.6, 16.6, 0, 2.6, 'bts', 13)
    bed(h, 7., 17.4, 13.6, 20., veg=True, tex='conc', hgt=.18)
    pots(h, ((4.8, 7.8), (4.4, 8.), (.8, 9.2), (.8, 9.7)))
    h.prop('tree_green_b', 2.4, 20.4)
    tuft(h, ((.5, 12.), (14.9, 12.), (5.4, 21.8), (10., 22.)))

    h = new(11, 'B', (19., 50., 33.6, 72.6), 'S', Z0, w1='w_white', w2='w_sid_blue', roof='r_slate', dy=6.4, door='d_navy', pane='room', pane2='cat', flw=('blue', 'white', 'lilac'), futon=((.3, 'f_dot'),), dry='bts', rail='panel')
    h.yard('rail', 1.2, 7.9, 1.9, 'bars', 'white', 's_brick', sides='rb', lamp=True)
    go(h, 4.8, 1.2, 'g_brick')
    h.prop('tree_green_a', 3.2, 3.)
    shelf(h, 12.7, 5.2, 0, 1.3, 14)
    trike(h, 6., 3.6, 15, 'mint')
    bed(h, 11.2, .6, 13.8, 1.1, ('yellow', 'red'))
    dry(h, 5., 17.4, 0, 2.6, 'tbs', 15)
    h.prop('bush_round', 12.6, 19.)
    h.prop('sakura_young', 9.6, 19.6)
    bike(h, 13.4, 3.2, 0, -1)
    pots(h, ((10.4, 4.7), (10.8, 4.9), (1., 7.), (1., 7.5)))
    tuft(h, ((.4, 10.), (.6, 15.), (14.1, 12.), (4., 22.), (8., 21.9)))

    h = new(12, 'A', (33.6, 50., 50., 72.6), 'S', Z0, w1='w_wood_l', roof='r_green', dx=2.6, dy=6.2, bw=11., pane='lace', pane2='lace', mir=1)
    wafu_yard(h, 11.1, sides='rb')
    h.pad('g_flag', 11.3, -.05, 12.8, 4.8)
    h.pad('g_gravel', (3.4, 1.), (9.8, .8), (10.4, 4.2), (3.2, 4.6))
    h.stones(((10.6, 3.5), (9.6, 3.8), (8.6, 3.6), (7.6, 3.9)))
    k.lantern(h.at(2.2, 4.))
    h.prop('sakura_b', 5.2, 2.7)
    h.prop('bush_round', 2.6, 1.6)
    h.prop('bush_round', 14.6, 1.4)
    h.prop('pine', 14.4, 18.4)
    dry(h, 6.8, 17., 0, 2.8, 'bbt', 17)
    pots(h, ((15., 5.2), (15.1, 5.7), (15., 6.2)))
    tuft(h, ((.6, 9.), (.6, 14.), (15.8, 11.), (4., 22.), (9., 21.8)))

    h = new(13, 'F', (50., 50., 61.2, 72.6), 'S', Z0, dx=1.2, dy=3.4, w1='w_conc', w2='w_sid_mint', w3='w_white', door='d_red', shutter='shut_beige', rails='bars', railt='bronze', dry='tst', futon=((3.4, 'f_sky'),), pane='pw_plant')
    h.yard('wood', 1.2, None, sides='rb', opens=((.1, 7.2),), side='mesh')
    h.pad('g_conc', .2, -.05, 7.2, 3.45)
    h.bars(.05, 1.2, 4.2)
    h.sidegate(6.8, 11.1, 4.4, 'bronze', 1.4)
    h.prop('sakura_young', 9.2, 2.2)
    shelf(h, 8., 3.4, 0, 1.1, 18)
    dry(h, 9., 9., 90, 2.4, 'btb', 19)
    bed(h, 2., 16., 9., 18.6, veg=True, tex='conc', hgt=.18)
    pots(h, ((4.1, 3.1), (6.8, 2.6), (6.85, 2.2), (6.8, 1.8)))
    tuft(h, ((10.8, 7.), (10.8, 14.), (.6, 14.), (3., 21.8)))

    h = new(14, 'D', (61.2, 50., 72.6, 72.6), 'S', Z0, dx=1.1, bw=8.2, dy=5.4, w1='w_panel', w2='w_wood_d', roof='r_mgreen', low='l', p=.18, ze=5.4, fr='white', door='d_navy', dry='st', futon=((.3, 'f_lemon'),))
    h.yard('brick', 1.05, 1.95, 1.9, 'panel', 'white', 's_brick', sides='rb', side='cb')
    go(h, 5.6, 1.2, 'g_flag')
    h.pad('g_deck', 4.6, 1.4, 8.2, 3.4)
    h.prop('tree_green_b', 9.6, 2.2)
    h.prop('parasol_set', 6.4, 2.4)
    bed(h, 4.6, .5, 8.4, 1., ('red', 'yellow'))
    dry(h, 5., 16., 0, 2.4, 'sbt', 21)
    h.prop('bush_round', 9.6, 18.)
    pots(h, ((.6, 6.4), (.6, 6.9), (4.2, 6.6)))
    tuft(h, ((.5, 11.), (11., 9.), (3., 21.9), (7., 21.8)))

    # ================================================ 一层台地北
    X0, X1 = -21.3, -4.3
    h = new(15, 'A', (X0, 4.7, X1, 18.9), 'W', Z1, dx=1.7, dy=5., w1='w_wood_d', w2='w_shikkui', roof='r_slate', pane='shoji')
    wafu_yard(h, 9.8, sides='')
    h.k.gwall(h.F, 14.2, .1, 14.2, 16.8, 'plaster', 1.3)
    h.k.gwall(h.F, 0, 16.8, 0, .1, 'wood', 1.25)
    h.pad('g_flag', 10., -.05, 11.5, 3.6)
    h.stones(((9.4, 3.), (8.5, 3.3), (7.6, 3.), (6.6, 3.3)))
    h.prop('sakura_young', 4.6, 2.)
    h.prop('bush_round', 2., 1.4)
    h.prop('bush_round', 7., 1.1, scale=.85)
    h.prop('bush_round', 13., 2.4, scale=.9)
    k.lantern(h.at(1.6, 3.6))
    h.prop('hedge', 3., 15.9, 0, 1)
    h.prop('hedge', 5.2, 15.9, 0, 1)
    dry(h, 9.4, 14.4, 0, 2.6, 'tbs', 23)
    pots(h, ((13.2, 5.), (13.3, 5.5), (13.2, 6.)))
    tuft(h, ((.6, 9.), (13.7, 10.), (1., 14.), (12.6, 15.6)))

    h = new(16, 'D', (X0, 18.9, X1, 33.6), 'W', Z1, mir=1, w1='w_sid_blue', w2='w_wood_l', roof='r_flat', fr='white', dx=1.5, dy=4.6, door='d_white', dry='tb', futon=((.3, 'f_flower'),), pane='pd_plant')
    h.yard('rail', 1.15, 2.4, 1.9, 'bars', 'white', 's_brick', sides='l', lamp=True, side='cb')
    go(h, 4.8, 1.2, 'g_terra')
    h.pad('g_gravel', 11., -.05, 14., 5.8)
    h.k.can(h.at(9.6, 2.9, 0, 10), 'sky')
    bed(h, 5., .55, 9.8, 1.15, ('blue', 'white', 'yellow'))
    trike(h, 7.6, 2.5, 160, 'red')
    bike(h, 11.8, 3.6, 0, -1)
    bike(h, 12.6, 3.8, .1, -1, 'bike_b')
    h.prop('tree_green_a', 2.4, 14.4)
    dry(h, 8., 14.4, 0, 2.6, 'bst', 25)
    pots(h, ((4.3, 5.6), (4.35, 5.1), (1., 5.6)))
    tuft(h, ((.6, 9.), (13.9, 9.), (5., 16.4), (11., 16.3)))

    h = new(17, 'E', (X0, 33.6, X1, 48.4), 'W', Z1, w1='w_white', roof='r_navy', shut='louver_d', door='d_navy', dx=2.4, dy=5.3, flw=('blue', 'white', 'lilac'), pane='pw_room', dry='bt', futon=((.4, 'f_dot'),))
    h.yard('stone', 1.0, 7.5, 1.6, 'bars', 'black', 's_rubble', sides='l', lamp=True, side='wood')
    go(h, 3.4, 1.2, 'g_brick')
    h.prop('sakura_c', 12.4, 2.6)
    bed(h, 1., .6, 6., 1.2, ('white', 'blue', 'lilac'), tex='s_rubble')
    h.prop('flowers_a', 11., 1.2)
    dog(h, 1.7, 3.2, 40, 'mint')
    dry(h, 5.4, 14.4, 0, 2.4, 'sts', 27)
    h.prop('hedge', 10., 15.9, 0, 1)
    pots(h, ((6.6, 3.4), (9.3, 3.3), (9.6, 3.5)))
    tuft(h, ((.6, 8.), (14.2, 8.), (2., 16.4), (13.4, 14.)))

    h = new(18, 'B', (X0, 48.4, X1, 63.4), 'W', Z1, w1='w_sid_mint', w2='w_white', roof='r_green', mir=1, dx=2.4, dy=4.9, door='d_oak', pane='plant', flw=('red', 'white', 'red'), dry='tsb', futon=((.3, 'f_check'),))
    h.yard('cb', 1.3, 8.8, 1.9, 'bars', 'white', 's_rubble', sides='l', mailbox='mint')
    go(h, 3.4, 1.2, 'g_flag')
    h.prop('tree_green_b', 3., 2.4)
    shelf(h, 13.5, 4.8, 0, 1.2, 28)
    trike(h, 6.4, 2.6, -60, 'yellow')
    dry(h, 6., 14.8, 0, 2.6, 'bbs', 29)
    pots(h, ((11.6, 3.5), (12., 3.6), (1.4, 5.), (1.3, 5.5)))
    h.prop('bush_round', 13.8, 1.3)
    tuft(h, ((.6, 9.), (14.4, 9.), (3., 16.4), (10., 16.3)))

    # ================================================ 一层台地南
    h = new(19, 'H', (X0, -19.7, X1, -4.5), 'W', Z1, w1='w_cream', w2='w_wood_l', roof='r_slate', dx=1.5, dy=5.6, bw=11.6, trim='wm')
    h.yard('wood', 1.2, 10.15, 1.8, 'wood', 'white', 's_rubble', sides='lr', plate='l')
    go(h, 4.4, 1.2, 'g_step')
    h.pad('g_soil', 2.4, 1., 8.4, 3.2)
    for i in range(5):
        for j in range(3):
            q = h01('bed19', i, j)
            G = h.at(3. + i * 1.15, 1.45 + j * .65, 0, 90 * q)
            k.card(G, .5, .42, 'l_veg', g=(0, 0, .25, .25))
            k.card(G.at(0, 0, 0, 90), .5, .42, 'l_veg', g=(0, 0, .25, .25))
    h.prop('ginkgo', 13.4, 2.4)
    dry(h, 9.4, 14.9, 0, 2.8, 'bst', 31)
    h.prop('bush_round', 1.2, 1.6, scale=.9)
    k.bucket(h.P(9., 2.4), .15, .26, 'alu')
    h.prop('hedge', 4., 15.9, 0, 1)
    tuft(h, ((.6, 5.), (.6, 9.), (14.6, 7.), (14.5, 12.)))

    h = new(20, 'C', (X0, -34.6, X1, -19.7), 'W', Z1, w1='w_cream', w2='w_wood_d', trim2='offwhite', cap='white', door='d_oak', dx=1.6, dy=4.2, pane='pw_room', dry='tst', mir=1)
    h.yard('low', .5, 6.7, 1.6, 'bars', 'white', 's_brick', sides='r', opens=((.4, 6.2),), side='slat')
    h.pad('g_conc', .4, -.05, 6.2, 4.8)
    h.pad('g_step', 6.2, 2.4, 8.4, 4.8)
    h.prop('car_kei', 3.4, 5.4)
    h.k.hedge(h.F, .3, 0., 6., 0., .34)
    h.prop('tree_green_a', 11.4, 2.3)
    bed(h, 9., .7, 10.4, 2.4, ('pink', 'lilac'), tex='conc', hgt=.3)
    trike(h, 8.4, 3.2, 100, 'red')
    dry(h, 6., 14.6, 0, 2.4, 'bs', 33)
    pots(h, ((8.1, 4.6), (8.4, 4.9)))
    tuft(h, ((14.3, 9.), (14.2, 13.), (.6, 14.), (9., 16.2)))

    h = new(21, 'I', (X0, -50., X1, -34.6), 'W', Z1, w1='w_tile_gray', w2='w_sid_yellow', roof='r_navy', solar=0, dx=1.6, dy=5., door='d_navy', door2='d_red', rail='panel', dry='tsts', futon=((2.4, 'f_white'), (3.6, 'f_flower')))
    h.yard('mesh', 1.2, 8.8, 1.9, 'bars', 'white', 's_brick', sides='r', mailbox='sky')
    go(h, 3.8, 1.3, 'g_brick')
    bike(h, 2., 3., 0, -1)
    bike(h, 2.7, 3.2, -.1, -1, 'bike_b')
    h.prop('scooter', 13.8, 3.2, .1, -1)
    h.prop('sakura_young', 5.6, 2.2)
    shelf(h, 12.6, 4.6, 0, 1.2, 34, 'wm')
    h.prop('bush_round', 7.4, 1.1, scale=.9)
    dry(h, 6., 14.6, 0, 2.6, 'btb', 35)
    pots(h, ((11.6, 3.9), (7.8, 4.6), (1., 4.6)))
    tuft(h, ((.6, 9.), (14.8, 10.), (3., 16.3), (12., 16.2)))

    h = new(22, 'G', (X0, -66., X1, -50.), 'W', Z1, w1='w_sid_blue', w2='w_white', roof='r_slate', dx=1.7, dy=9.2, door='d_white', pane='pw_shop', flw=('white', 'pink'), mir=1, dry='tbs', futon=((2.9, 'f_navy'),))
    h.yard('rail', 1.15, 5.8, 1.6, 'bars', 'white', 's_rubble', sides='r', side='cb', lamp=True)
    go(h, 8., 1.1, 'g_flag')
    h.prop('sakura_b', 11.2, 2.4)
    h.prop('cafe_set', 3.2, 3.4)
    bed(h, 7.9, .6, 10., 1.1, ('pink', 'white'))
    shelf(h, 14.7, 7.2, 90, 1.1, 36)
    dog(h, 1.7, 6.6, 70, 'red')
    pots(h, ((5., 7.6), (4.6, 7.8)))
    tuft(h, ((.6, 11.), (15.4, 11.), (4., 16.2), (11., 16.)))

    # ================================================ 二层台地
    X0, X1 = -47.6, -30.7
    h = new(23, 'B', (X0, 7.2, X1, 21.8), 'E', Z2, w1='w_cream', roof='r_red', dx=2.2, dy=4.7, door='d_mint', pane='shop', flw=('red', 'white', 'yellow'), dry='sbt', futon=((.3, 'f_flower'),), rail='panel')
    h.yard('stone', 1.05, 8.4, 1.9, 'bars', 'white', 's_rubble', sides='lr', side='cb', lamp=True)
    go(h, 3.2, 1.2, 'g_terra')
    h.prop('sakura_young', 2.4, 2.2)
    bed(h, 3.8, .6, 7.6, 1.2, ('red', 'yellow', 'white'), tex='s_rubble')
    shelf(h, 13., 4.6, 0, 1.2, 38)
    trike(h, 11.4, 2.6, 30, 'red')
    dry(h, 6.4, 14.4, 0, 2.6, 'bts', 39)
    pots(h, ((11.2, 3.3), (11.6, 3.5), (1., 5.), (1.1, 5.5)))
    tuft(h, ((.6, 9.), (14., 9.), (4., 16.2), (11., 16.)))

    h = new(24, 'I', (X0, 21.8, X1, 37.), 'E', Z2, w1='w_ledge', w2='w_white', roof='r_slate', mir=1, dx=1.6, dy=4.9, door='d_red', door2='d_blue', railt='sky', dry='stts', futon=((.5, 'f_whale'), (1.8, 'f_lemon')), stair='mgray')
    h.yard('brick', 1.05, 8.9, 1.9, 'panel', 'white', 's_brick', sides='r')
    go(h, 3.7, 1.3, 'g_brick')
    h.prop('tree_green_b', 13.6, 2.6)
    trike(h, 3.6, 2.8, -20, 'sky')
    h.k.box(h.at(5.6, 2.2, 0, 20), -.5, -.4, 0, .5, .4, .22, 'wl', .02, skip='z', top='g_sand')
    k.bucket(h.P(6.4, 2.6), .1, .15, 'yellow')
    dry(h, 6., 14.4, 0, 2.6, 'tbt', 41)
    pots(h, ((12., 3.8), (7.9, 4.5), (1., 4.4), (1.4, 4.5)))
    h.prop('bush_round', 1.3, 1.4)
    tuft(h, ((.6, 9.), (14.6, 9.), (3., 16.2), (12., 16.1)))

    h = new(25, 'E', (X0, 37., X1, 51.4), 'E', Z2, w1='w_blue', roof='r_slate', shut='louver', mir=1, dx=2.1, dy=5.2, door='d_white', flw=('pink', 'white', 'yellow'), pane='pw_lace', dry='sb', futon=((.4, 'f_rose'),))
    h.yard('rail', 1.15, 7.2, 1.6, 'bars', 'white', 's_rubble', sides='r', side='wood')
    go(h, 3.3, 1.2, 'g_flag')
    h.prop('sakura_young', 12.6, 2.4)
    bed(h, .9, .6, 5.8, 1.2, ('pink', 'white', 'yellow'))
    shelf(h, 12.6, 5., 0, 1.1, 42)
    dry(h, 5.6, 14.6, 0, 2.6, 'btb', 43)
    pots(h, ((6.4, 3.2), (9.2, 3.3), (9.5, 3.5)))
    tuft(h, ((.6, 8.), (13.9, 8.), (3., 16.2), (10., 16.1)))

    h = new(26, 'H', (X0, -40.4, -34., -25.), 'E', Z2, w1='w_shikkui', w2='w_wood_d', roof='r_red', dx=1.6, dy=4.2, bw=11.8, hip=1)
    h.yard('stone', 1., 10.35, 1.8, 'wood', 'white', 's_rubble', sides='l', side='wood')
    go(h, 3.1, 1.2, 'g_step')
    h.prop('pine', 14.2, 2.2)
    h.prop('bush_round', 2., 1.5)
    h.prop('bush_round', 7.4, 1.4, scale=.9)
    h.stones(((9.6, 2.4), (8.6, 2.2), (7.6, 2.5)))
    dog(h, 14.3, 5.4, -60, 'mint')
    dry(h, 6., 12.4, 0, 2.6, 'tst', 45)
    pots(h, ((14.8, 7.), (14.8, 7.5)))
    tuft(h, ((.6, 6.), (.6, 10.), (14.9, 11.), (10., 13.2)))

    # ================================================ 三层台地
    X0, X1 = -71.2, -52.2
    h = new(27, 'E', (X0, 26.2, X1, 41.), 'E', Z3, w1='w_cream', roof='r_terra', shut='louver_sky', dx=2.5, dy=5.6, door='d_blue', flw=('yellow', 'white', 'red'), dry='tbs', futon=((.4, 'f_sky'),))
    h.yard('plaster', 1.2, 7.6, 1.6, 'bars', 'white', 's_rubble', sides='lr', side='cb', lamp=True)
    go(h, 3.7, 1.2, 'g_terra')
    h.prop('sakura_c', 2.8, 2.9)
    bed(h, 9.8, .7, 13.4, 1.3, ('yellow', 'red', 'white'))
    trike(h, 5.6, 3., 10, 'yellow')
    shelf(h, 13.4, 5.6, 0, 1.1, 46)
    dry(h, 6., 15.6, 0, 2.6, 'bst', 47)
    pots(h, ((6.6, 3.6), (9.4, 3.6)))
    tuft(h, ((.6, 9.), (14.2, 9.), (3., 18.), (11., 18.)))

    h = new(28, 'C', (X0, 41., X1, 55.6), 'E', Z3, w1='w_white', w2='w_tile_brick', trim2='offwhite', cap='white', mir=1, dx=1.4, dy=4.4, door='d_navy', dry='bs', futon=((3., 'f_dot'),))
    h.yard('mesh', 1.15, 6.5, 1.6, 'bars', 'white', 's_brick', sides='r', opens=((.3, 6.),))
    h.pad('g_conc', .3, -.05, 6., 5.)
    h.pad('g_step', 6., 2.6, 8.2, 5.)
    h.prop('car_kei', 3.2, 5.6)
    h.prop('tree_green_a', 11.4, 2.4)
    h.prop('bush_round', 9.4, 1.3)
    dry(h, 6., 16., 0, 2.6, 'btt', 49)
    pots(h, ((8., 4.9), (8.3, 5.2)))
    tuft(h, ((14., 9.), (.6, 15.), (8., 18.)))

    h = new(30, 'G', (X0, -41., X1, -26.), 'E', Z3, w1='w_white', w2='w_wood_l', roof='r_green', dx=1.6, dy=9.4, door='d_mint', pane='pw_plant', flw=('yellow', 'red'), dry='sbt', futon=((2.9, 'f_lemon'),), rail='panel')
    h.yard('low', .5, 5.8, 1.6, 'wood', 'white', 's_brick', sides='lr', side='wood')
    h.k.hedge(h.F, .3, 0., 5.2, 0., .34)
    h.k.hedge(h.F, 8.2, 0., 14.7, 0., .34)
    go(h, 8.2, 1.1, 'g_brick')
    h.prop('sakura_a', 3., 3.4)
    h.prop('cafe_set', 2.8, 6.4)
    shelf(h, 13.9, 8.6, 0, 1.1, 52)
    dry(h, 7., 17., 0, 2.6, 'bbt', 53)
    pots(h, ((5., 7.9), (4.6, 8.1)))
    tuft(h, ((.6, 11.), (14.4, 12.), (4., 18.2), (11., 18.)))
    return H
