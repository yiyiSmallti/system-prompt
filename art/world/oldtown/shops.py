"""沿街店铺：每家的样式、门口摆设；拉面店、澡堂、钟表铺、茶屋、土地庙旁的长屋各有专门的写法。"""
from houses import *
from art2d import WHALE, CAT as CATS, smooth


def shape(pts, w, h=None, flip=False, step=1):
    """图标轮廓（y 向下的单位框）转成 (x,z) 立面多边形，左下角为原点。"""
    p = np.array(pts, float)[::step]; h = h or w; p = np.column_stack([(1 - p[:, 0] if flip else p[:, 0]) * w, (1 - p[:, 1]) * h]); return p if area2(p) > 0 else p[::-1]


def whale3d(g, x, z, w, y=-.12, th=.10, body='offwhite', neon='cyan', flip=False):
    """立体鲸：剪影板、肚皮、鳍、水花，外圈一道霓虹。"""
    h = w * .62; p = shape(WHALE, w, h, flip, 6) + [x - w / 2, z]; g.plate(p, y, y + th, P(body)); c = p.mean(0); o = c + (p - c) * 1.0
    pts = [(a, y - .03, b) for a, b in o]; g.tube(pts + pts[:1], .022, 5, L(neon), rnd=.95); s = -1 if flip else 1; X = lambda u: x + s * (u - .5) * w; Zz = lambda v: z + (1 - v) * h
    for k in range(4): t = k * .052; g.tube([(X(.075 + t * .7), y - .012, Zz(.63 + t * .62)), (X(.20 + t), y - .012, Zz(.735 + t * .55)), (X(.38 + t * .8), y - .012, Zz(.745 + t * .5)), (X(.52 + t * .5), y - .012, Zz(.70 + t * .55))], .010, 4, P('sky'))
    fin = np.array([(X(.36), Zz(.64)), (X(.52), Zz(.61)), (X(.48), Zz(.88)), (X(.41), Zz(1.02)), (X(.36), Zz(.88))]); g.plate(fin, y - .05, y, P('sky')); g.bx(X(.155) - w * .016, y - .03, Zz(.50) - w * .016, X(.155) + w * .016, y, Zz(.50) + w * .016, P('black'), bev=.01, skip='Y')
    for k in (-1, 1): g.tube([(X(.25), y + th / 2, Zz(.16)), (X(.25) + k * w * .03, y + th / 2, Zz(-.02)), (X(.25) + k * w * .10, y + th / 2, Zz(-.04))], .018, 5, L(neon), rnd=.95)


# ---------------------------------------------------------------- 门口摆设：ext(g, L, w, d, ab, H, zr)
def x_grocer(g, L_, w, d, ab, H, zr):
    a, b = ab[0]; cs = [(['orange', 'amber'], .062), (['red', 'crimson'], .062), (['green', 'leaf'], .07), ('yellow', .06), (['plum', 'violet'], .056), (['tan', 'straw'], .064)]; W_ = (b - a) / 3
    for i in range(3):
        X = a + W_ * (i + .5); crate(g, X, -.38, .46, W_ * .92, .38, .20, fill=cs[i]); crate(g, X, -.80, .20, W_ * .92, .38, .20, fill=cs[i + 3]); tag(g, X + .1, -.60, .67, ['tag8', 'tag12', 'tag6'][i], .15); tag(g, X - .1, -1.02, .41, ['tag5', 'tag10', 'tag4'][i], .15)
    g.boxes([[a, -.58, 0, a + .05, -.18, .46], [b - .05, -.58, 0, b, -.18, .46], [a, -1.0, 0, a + .05, -.62, .20], [b - .05, -1.0, 0, b, -.62, .20]], D('beam_l'), 'xXyY')
    basket(g, b + .45, -.42, 0, .27, .2, fill='dkgreen', br=.12); L_.stand(g, (0, -1.7, 0), math.pi, 'stand', 'elder'); L_.stand(g, ((a + b) / 2, .75, .05), 0, 'work', 'staff')


def x_bun(g, L_, w, d, ab, H, zr):
    a, b = ab[0]; steamer(g, a + .45, .30, .88, .23, 4); steamer(g, a + 1.02, .30, .88, .23, 3); tag(g, a + 1.45, .16, .88, 'tag2', .16); g.bx(a + .1, -.62, 0, a + .72, -.12, .62, P('steel'), bev=.02, skip='z'); steamer(g, a + .41, -.37, .62, .27, 5); g.quad((a + .16, -.625, .06), (a + .3, -.625, .06), (a + .3, -.625, .2), (a + .16, -.625, .2), L('ember'), rnd=.9)
    stool(g, b - .2, -.55); L_.stand(g, (a + 1.2, .8, .05), 0, 'work', 'staff'); L_.stand(g, (a + 1.0, -1.45, 0), math.pi, 'queue', 'student')


def x_hard(g, L_, w, d, ab, H, zr):
    a, b = ab[0]; bucket(g, a + .2, -.35, 0, .17, .34, 'steel'); r = g.rng
    for k in range(6): u, v = r.uniform(-.09, .09), r.uniform(-.09, .09); g.tube([(a + .2 + u, -.35 + v, .1), (a + .2 + u * 2.4, -.35 + v * 1.4, 1.25 + r.uniform(0, .4))], .016, 5, P(['steel', 'copper', 'offwhite', 'steel2'][k % 4]), cap=True)
    for k, c in enumerate(['red', 'sky', 'yellow', 'green', 'offwhite']): g.cyl(a + .62 + .23 * (k % 3), -.34, .22 * (k // 3), .10, .20, 9, P(c)); g.cyl(a + .62 + .23 * (k % 3), -.34, .22 * (k // 3) + .2, .10, .012, 9, P('steel'))
    for s in (-.17, .17): g.tube([(b - .25 + s, -.75, 0), (b - .25 + s, -.08, 2.3)], .02, 5, P('mustard'))
    for k in range(1, 8): t = k / 8; g.tube([(b - .42, -.75 + .67 * t, 2.3 * t), (b - .08, -.75 + .67 * t, 2.3 * t)], .014, 4, P('mustard'))
    for k in range(3): g.lathe([(.10, .02), (.17, 0), (.18, .05), (.17, .10), (.10, .08)], 10, P(['orange', 'green', 'sky'][k]), True, b + .30, -.32, .11 * k)
    L_.stand(g, (0, -1.5, 0), math.pi * .8, 'stand', 'adult')


def dressform(g, x, y, z, c='sakura', h=1.0): g.tube([(x, y, z), (x, y, z + h * .7)], .018, 5, P('wood2')); g.cyl(x, y, z, .16, .03, 9, P('wood2')); g.lathe([(.30, h * .42), (.20, h * .75), (.125, h * .95), (.165, h * 1.18), (.17, h * 1.30), (.05, h * 1.42), (.045, h * 1.50)], 10, P(c), True, x, y, z); g.lathe([(.13, h * .93), (.135, h * .97)], 10, P('gold'), True, x, y, z)


def x_tailor(g, L_, w, d, ab, H, zr):
    b = ab[0][1]; dressform(g, b + .12, -.45, 0, 'coral', 1.05); cs = ['cl_flower', 'cl_wave', 'cl_check', 'cl_dot', 'cl_star']
    for k in range(5): g.tube([(ab[0][0] + .1 + .2 * k, -.22, .05), (ab[0][0] + .1 + .2 * k, -.10, .95 + .1 * (k % 2))], .062, 8, I(cs[k]), cap=True)


def x_photo(g, L_, w, d, ab, H, zr):
    b = ab[0][1]; x = b + .05; [g.tube([(x + .28 * math.cos(t), -.55 + .28 * math.sin(t), 0), (x, -.55, 1.12)], .015, 4, P('wood2')) for t in (.5, 2.6, 4.7)]; g.bx(x - .13, -.68, 1.12, x + .13, -.42, 1.36, P('wood2'), bev=.02)
    with g.at(x, -.68, 1.24, rx=math.pi / 2): g.cyl(0, 0, 0, .065, .10, 9, P('brass')); g.disc(0, 0, .101, .05, 9, P('black'))
    L_.spot(g, 'photo_studio', 'photo', '镜原照相馆的老相机', (x, -1.7, 0), math.pi)


def g_photo(g, a, b, y0, y1, z):
    for k, (n, w_) in enumerate([('po_cat', .42), ('po_3am', .34), ('mk_girl', .40), ('po_story', .34), ('mk_cat', .36)]):
        x = a + (b - a) * (k + .5) / 5; h = w_ / aspect(n, 'print'); zz = z + .12 + .5 * (k % 2); g.boxes([[x - w_ / 2 - .04, y1 - .10, zz - .04, x + w_ / 2 + .04, y1 - .06, zz + h + .04]], P('gold' if k % 2 else 'dkwood'), 'xXzZy'); g.quad((x - w_ / 2, y1 - .106, zz), (x + w_ / 2, y1 - .106, zz), (x + w_ / 2, y1 - .106, zz + h), (x - w_ / 2, y1 - .106, zz + h), I(n))


def teaset(g, x, y, z): g.lathe([(.05, 0), (.10, .05), (.09, .12), (.03, .15), (.018, .19)], 9, P('terra'), True, x, y, z); g.tube([(x + .08, y, z + .05), (x + .15, y, z + .12)], .012, 4, P('terra')); [cup(g, x + .2 * math.cos(t), y + .17 * math.sin(t), z, .03, .05, 'white', 'broth') for t in (2.4, 3.6, 5.0)]


def x_tea(g, L_, w, d, ab, H, zr):
    x = -w / 2 + .75; table(g, x, -.72, 0, .62, .55, .50); teaset(g, x, -.72, .50); stool(g, x - .52, -.78, 0, .36, .15, 'tan', 'dkwood'); stool(g, x + .55, -.70, 0, .36, .15, 'tan', 'dkwood'); L_.stand(g, (x - .52, -.78, .36), -math.pi / 2, 'sit', 'elder'); L_.stand(g, (x + .55, -.70, .36), math.pi / 2, 'sit', 'elder')
    X = w / 2 - .5; g.lathe([(.20, 0), (.23, .35), (.19, .42)], 10, P('terra'), True, X, -.42, 0, capt=True); g.lathe([(.16, .42), (.21, .52), (.19, .68), (.09, .78), (.03, .80), (.03, .84)], 10, P('copper'), True, X, -.42, 0); g.tube([(X - .19, -.42, .56), (X - .34, -.42, .74)], .02, 5, P('copper')); g.tube([(X - .15, -.42, .72), (X - .12, -.42, .92), (X + .12, -.42, .92), (X + .15, -.42, .72)], .012, 4, P('dkwood')); g.lathe([(.17, .36), (.17, .40)], 8, L('ember'), True, X, -.42, .0, rnd=.9)


def x_barber(g, L_, w, d, ab, H, zr):
    x = ab[0][0] - .02; z = 1.35
    g.bx(x - .10, -.20, z - .06, x + .10, 0, z, P('steel'), bev=.015, skip='Y'); g.bx(x - .10, -.20, z + .72, x + .10, 0, z + .78, P('steel'), bev=.015, skip='Y'); g.lathe([(.085, .78), (.06, .85), (.001, .87)], 9, P('steel'), True, x, -.12, z)
    with g.anim('A_barber_pole', (x, -.12, z)):
        n = 12
        for k in range(6):                                  # 螺旋三色条
            for i in range(n):
                a0, a1 = i * TAU / n, (i + 1) * TAU / n; z0 = z + .72 * k / 6; h = .12; c = ['red', 'white', 'blue'][(k * 2 + i // 2) % 3]; g.quad((x + .07 * math.cos(a0), -.12 + .07 * math.sin(a0), z0), (x + .07 * math.cos(a1), -.12 + .07 * math.sin(a1), z0), (x + .07 * math.cos(a1), -.12 + .07 * math.sin(a1), z0 + h), (x + .07 * math.cos(a0), -.12 + .07 * math.sin(a0), z0 + h), P(c), smooth=True)
    L_.mover('A_barber_pole', 'turn', [0, 1, 0], 360, 4.0, 'loop'); L_.lamp(g, (x, -.5, z + .4), '#CFE2FF', 3.0, 'neon')


def x_shoe(g, L_, w, d, ab, H, zr):
    a, b = ab[0]; table(g, a + .5, -.45, 0, .8, .4, .42, S=D('beam_l'))
    for k, c in enumerate(['wood2', 'black', 'red2', 'sky', 'offwhite']):
        x = a + .18 + .16 * k; g.lathe([(.001, 0), (.045, .01), (.05, .06), (.03, .10)], 7, P(c), True, x, -.52, .42); g.boxes([[x - .035, -.50, .42, x + .035, -.34, .48], [x - .035, -.38, .48, x + .035, -.33, .54]], P(c), 'xXyYZ')
    X = b + .16; g.bx(X - .02, -.10, 1.3, X + .30, -.04, 1.9, D('beam_l'), bev=.01); [g.boxes([[X + .02 + .06 * i, -.125, 1.78 - .14 * j, X + .035 + .06 * i, -.10, 1.86 - .14 * j]], P('brass' if (i + j) % 2 else 'steel'), 'xXyzZ') for i in range(4) for j in range(4)]


def x_izaka(g, L_, w, d, ab, H, zr):
    lantern(g, -w / 2 + .5, -.62, 2.35, .30, .78, 'ln_wine', 14, tassel=True); X = w / 2 - .5
    for k in range(3): crate(g, X, -.42, .31 * k, .46, .36, .30, col=['yellow', 'red', 'sky'][k], label='lb0'); [bottle(g, X - .15 + .15 * i, -.42 + .1 * j, .93 - .3 + .05, .27, 'dkgreen') for i in range(3) for j in (-1, 1)] if k == 2 else None
    stool(g, .1, -.72, 0, .42, .17, 'red'); L_.lamp(g, (-w / 2 + .5, -1.0, 1.9), '#FFC080', 5.5, 'lantern'); L_.stand(g, (.1, -.72, .42), 0, 'sit', 'adult')


def g_tofu(g, a, b, y0, y1, z):
    for k in range(3): x = a + .25 + k * .62; g.bx(x - .22, y0, z, x + .22, y1, z + .03, P('tan'), skip='z'); g.boxes([[x - .20 + .14 * i, y0 + .02 + .15 * j, z + .03, x - .08 + .14 * i, y0 + .14 + .15 * j, z + .12] for i in range(3) for j in range(2)], P('tofu'), 'xXyYZ')


def x_tofu(g, L_, w, d, ab, H, zr):
    a = ab[0][0]; tub(g, a + .42, -.62, 0, .40, .34, water()); [g.boxes([[a + .22 + .22 * i, -.74 + .2 * j, .26, a + .36 + .22 * i, -.62 + .2 * j, .31]], P('tofu'), 'xXyYZ') for i in range(2) for j in range(2)]; tub(g, a + 1.36, -.56, 0, .34, .30, P('yolk')); bucket(g, a + 2.0, -.45, 0, .15, .30, 'sky', water()); L_.stand(g, (a + 1.0, .75, .05), 0, 'work', 'staff')


def x_wine(g, L_, w, d, ab, H, zr):
    a = ab[-1][1] - .1; r = .24
    for k, (x, z) in enumerate([(-.5, 0), (0, 0), (.5, 0), (-.25, .44), (.25, .44)]): jar(g, a - .55 + x, -.44, z, r, ['clay', 'terra', 'clay'][k % 3])
    jar(g, -w / 2 + .42, -.42, 0, .30, 'terra')


def g_cake(g, a, b, y0, y1, z):
    c = ['sakura', 'cream', 'matcha', 'mango', 'wood2', 'berry']; n = 6
    for k in range(n):
        x = a + (b - a) * (k + .5) / n; h = .10 + .08 * (k % 2); g.cyl(x, (y0 + y1) / 2, z, .16, .015, 9, P('white')); g.cyl(x, (y0 + y1) / 2, z + .015, .055, h, 6, P('white')); g.cyl(x, (y0 + y1) / 2, z + h + .01, .16, .012, 9, P('white')); g.cyl(x, (y0 + y1) / 2, z + h + .02, .125, .10, 10, P(c[k]), bev=.02); [ball(g, x + .08 * math.cos(t), (y0 + y1) / 2 + .08 * math.sin(t), z + h + .12, .022, P('red'), 5) for t in np.arange(4) * TAU / 4]


def x_cake(g, L_, w, d, ab, H, zr):
    with g.at(0, -.62, H + .85, rx=math.pi / 2): g.lathe([(.78, 0), (.84, .06), (.80, .15), (.6, .21), (.3, .23), (.001, .235)], 18, P('tan'), True)
    r = g.rng
    for k in range(9): t = k * 2.4; q = .18 + .055 * k; g.boxes([[q * math.cos(t) - .07, -.88, H + .85 + q * math.sin(t) - .012, q * math.cos(t) + .07, -.84, H + .85 + q * math.sin(t) + .012]], P('wood2'), 'xXyzZ')
    g.tube([(-.3, -.62, H + .3), (-.3, .2, H + .4)], .02, 4, P('iron')); g.tube([(.3, -.62, H + .3), (.3, .2, H + .4)], .02, 4, P('iron')); x = ab[1][0] - .05; L_.stand(g, (ab[0][0] + 1.4, -1.35, 0), math.pi, 'chat', 'student'); L_.stand(g, (ab[0][0] + 2.1, -1.45, 0), math.pi * 1.2, 'chat', 'student')


def x_video(g, L_, w, d, ab, H, zr):
    xs = [ab[0][1] + .02, ab[1][1] + .06]; ns = ['po_lamp', 'po_cat', 'po_soda', 'po_chip', 'po_noodle']
    for k, (x, z) in enumerate([(-w / 2 + .32, 1.55), (w / 2 - .34, 1.62), (w / 2 - .34, .85)]): poster(g, x, z, ns[k], .40, y=-.034)
    for k in range(7): x = -w * .33 + w * .66 * k / 6; bulb(g, x, -.46, 2.62, .045, ['bulb', 'pink', 'cyan'][k % 3])
    g.bx(-w * .36, -.50, 2.70, w * .36, 0, 2.80, P('purple'), bev=.02, skip='Y'); L_.lamp(g, (0, -1.1, 2.3), '#C9A0FF', 5.5, 'neon')


def x_inn(g, L_, w, d, ab, H, zr):
    x = w / 2 - .45; g.bx(x - .30, -.62, 0, x + .22, -.34, .42, P('terra'), bev=.03, skip='z'); g.bx(x - .24, -.58, .42, x + .12, -.36, .72, P('teal'), bev=.03, skip='z'); g.boxes([[x - .20, -.63, .02, x - .16, -.33, .43], [x + .08, -.63, .02, x + .12, -.33, .43]], P('dkwood'), 'xXyYZ'); g.tube([(x - .10, -.47, .72), (x - .10, -.47, .78), (x - .02, -.47, .78), (x - .02, -.47, .72)], .012, 4, P('dkwood')); sign_board(g, -w / 2 + .55, 2.15, .62, 'm_rent', y=-.30, S=P('iron'))
    L_.stand(g, (0, -1.3, 0), 0, 'phone', 'adult')


def x_record(g, L_, w, d, ab, H, zr):
    a = ab[0][0]
    for k in range(2):
        x = a + .5 + .95 * k; crate(g, x, -.50, .36, .80, .42, .26, col='wood2'); g.boxes([[x - .38, -.68, 0, x - .34, -.32, .36], [x + .34, -.68, 0, x + .38, -.32, .36]], D('beam_l'), 'xXyY')
        for i in range(7): y = -.66 + .05 * i; n = f'mk_{["whale","moon","cat","girl","fox","robot","panda"][(i + 3 * k) % 7]}'; h = .33; g.quad((x - .15, y, .40), (x + .15, y, .40), (x + .15, y + .07, .40 + h), (x - .15, y + .07, .40 + h), I(n)); g.quad((x + .15, y + .006, .40), (x - .15, y + .006, .40), (x - .15, y + .076, .40 + h), (x + .15, y + .076, .40 + h), P('dark'))
    x = ab[1][1] + .20; g.bx(x - .20, -.46, 0, x + .20, -.10, .95, P('dkwood'), bev=.02, skip='z')
    for z, r_ in ((.28, .15), (.66, .10)):
        with g.at(x, -.46, z, rx=math.pi / 2): g.lathe([(r_, 0), (r_ * .95, .02), (r_ * .5, .005), (.001, .02)], 10, P('dark'), True)
    L_.stand(g, (a + 1.0, -1.35, 0), math.pi, 'stand', 'student')


FLW = ['bush', 'azalea', 'flowers']
def x_flower(g, L_, w, d, ab, H, zr):
    a, b = ab[0]; bs_ = [(0, -.95, 0), (1, -.95, 0), (2, -.95, 0), (3, -.95, 0), (0, -.55, .30), (1, -.55, .30), (2, -.55, .30), (3, -.55, .30), (0, -.18, .58), (1, -.18, .58), (2, -.18, .58), (3, -.18, .58)]; W_ = (b - a + .5) / 4
    g.boxes([[a - .1, -.75, .24, b + .4, -.36, .30], [a - .1, -.36, .52, b + .4, 0, .58], [a - .094, -.74, 0, a - .05, 0, .52], [b + .35, -.74, 0, b + .394, 0, .52]], D('beam_l'), 'xXyZ')
    for k, (i, y, z) in enumerate(bs_): x = a + .12 + W_ * i; bucket(g, x, y, z, .13, .24, ['steel', 'sky', 'offwhite', 'mint'][(k * 3) % 4]); cards(g, x, y, z + .20, .46, .40, ['flowers', 'azalea', 'flowers', 'bush2'][(k + i) % 4], 2)
    for x in (-w / 2 + .5, 0, w / 2 - .5): g.tube([(x, -.78, 2.75), (x, -.78, 2.42)], .007, 3, P('dkwood')); g.lathe([(.05, 0), (.13, .09), (.14, .13)], 8, P('straw'), True, x, -.78, 2.30); cards(g, x, -.78, 2.34, .52, .36, 'azalea', 2); cards(g, x, -.78, 1.98, .34, .42, 'ivy', 2)
    L_.stand(g, (b + .5, -1.3, 0), math.pi * 1.1, 'work', 'staff')


def x_drug(g, L_, w, d, ab, H, zr):
    a, b = ab[-1]; x = w / 2 - .75
    g.boxes([[x - .5, -.85, 0, x - .45, -.80, 1.3], [x + .45, -.85, 0, x + .5, -.80, 1.3], [x - .5, -.25, 0, x - .45, -.20, 1.3], [x + .45, -.25, 0, x + .5, -.20, 1.3]], D('beam_l'), 'xXyY')
    for k, c in enumerate(['mustard', 'moss', 'terra', 'straw']): z = .30 + .30 * k; g.lathe([(.44, 0), (.47, .05), (.42, .03)], 12, P('tan'), True, x, -.52, z); g.disc(x, -.52, z + .025, .43, 12, P(c)); g.boxes([[x - .5, -.55, z - .03, x + .5, -.49, z]], D('beam_l'), 'yYz')
    g.lathe([(.10, 0), (.16, .05), (.17, .24), (.13, .24), (.11, .1)], 9, P('stone2'), True, -w / 2 + .45, -.45, 0); g.tube([(-w / 2 + .45, -.45, .1), (-w / 2 + .55, -.40, .46)], .025, 5, P('stone3'), cap=True)


def x_coffee(g, L_, w, d, ab, H, zr):
    x = ab[0][0] + .75; g.cyl(x, -1.0, 0, .20, .03, 10, P('iron')); g.tube([(x, -1.0, .03), (x, -1.0, .70)], .022, 6, P('iron')); g.cyl(x, -1.0, .70, .32, .03, 14, P('offwhite')); cup(g, x - .1, -1.05, .73, .038, .07, 'white', 'broth2'); cup(g, x + .12, -.92, .73, .038, .07, 'sky', 'broth2')
    for s in (-1, 1): X = x + s * .62; stool(g, X, -.95, 0, .44, .17, 'dkgreen', 'iron'); g.tube([(X + s * .14, -1.06, .42), (X + s * .19, -1.06, .82), (X + s * .19, -.84, .82), (X + s * .14, -.84, .42)], .013, 4, P('iron'))
    L_.spot(g, 'sit_coffee', 'sit', '半日闲的铁椅', (x + .62, -.95, .44), math.pi / 2 * -1); L_.stand(g, (x - .62, -.95, .44), math.pi / 2, 'sit', 'student'); L_.prop(g, 'a_board', (w / 2 - .45, -1.0, 0))


def x_umb(g, L_, w, d, ab, H, zr):
    cs = [('coral', 'cream'), ('sky', 'offwhite'), ('yellow', 'orange'), ('jade', 'mint'), ('sakura', 'white'), ('violet', 'lav')]; r = g.rng
    for k in range(4): x = -w / 2 + .7 + (w - 1.4) * k / 3; umbrella(g, x, -1.55 - .35 * (k % 2), 3.55 + .18 * (k % 2), .52, cs[k][0], 10, rx=r.uniform(-.3, .3), ry=r.uniform(-.3, .3), pole=False, col2=cs[k][1])
    a, b = ab[0]; umbrella(g, a + .55, -.55, .62, .55, cs[4][0], 10, rx=1.15, ry=.2, col2=cs[4][1]); umbrella(g, b - .1, -.62, .58, .50, cs[5][0], 10, rx=1.2, ry=-.3, col2=cs[5][1]); g.lathe([(.16, 0), (.19, .5), (.17, .5), (.15, .1)], 9, P('blue'), True, b + .5, -.35, 0)
    for k in range(6): t = k * TAU / 6; g.tube([(b + .5 + .07 * math.cos(t), -.35 + .07 * math.sin(t), .1), (b + .5 + .14 * math.cos(t), -.35 + .14 * math.sin(t), .86)], .022, 5, P(cs[k][0]), cap=True)


def maneki(g, x, y, z, s=1., paw='A_maneki_paw', L_=None):
    """招财猫：一只前爪会动。"""
    W_ = P('white')
    with g.at(x, y, z, s=s):
        g.lathe([(.30, 0), (.36, .10), (.36, .30), (.27, .52), (.20, .60)], 14, W_, True); g.lathe([(.18, .56), (.30, .68), (.33, .84), (.27, 1.0), (.10, 1.08), (.001, 1.09)], 14, W_, True); g.lathe([(.245, .555), (.255, .59), (.235, .62)], 14, P('red'), True); g.lathe([(.001, .0), (.05, .01), (.055, .05), (.03, .09), (.001, .10)], 8, P('gold'), True, 0, -.27, .47)
        for sx in (-1, 1): g.add([(sx * .10, -.06, 1.02), (sx * .27, -.04, .95), (sx * .22, -.02, 1.20), (sx * .19, .08, 1.0)], [[0, 1, 2], [1, 3, 2], [3, 0, 2]] if sx > 0 else [[1, 0, 2], [3, 1, 2], [0, 3, 2]], np.full((4, 2), 0.) + [P('mustard' if sx > 0 else 'dark').u, P('mustard').v0 + .02 if sx > 0 else P('dark').v0 + .02], 'M_OT_Paint'); g.boxes([[sx * .12 - .035, -.335, .83, sx * .12 + .035, -.30, .86]], P('black'), 'yzZxX'); g.lathe([(.001, 0), (.09, .02), (.11, .09), (.06, .14)], 8, W_, True, sx * .20, -.24, 0)
        g.boxes([[-.02, -.35, .76, .02, -.30, .785]], P('coral'), 'yzZxX'); g.lathe([(.001, -.09), (.12, -.06), (.13, .0), (.10, .07), (.001, .09)], 8, P('gold'), True, -.10, -.36, .26)
        with g.anim(paw, (.27, -.05, .62)): g.lathe([(.075, 0), (.085, .16), (.095, .30), (.07, .38), (.001, .41)], 9, W_, True, .30, -.08, .60)


def x_cat(g, L_, w, d, ab, H, zr):
    x = w / 2 - .62; g.bx(x - .40, -.85, 0, x + .40, -.15, .42, P('red'), bev=.03, skip='z'); g.quad((x - .3, -.855, .08), (x + .3, -.855, .08), (x + .3, -.855, .36), (x - .3, -.855, .36), I('lb0')); maneki(g, x, -.48, .42, .95, L_=L_); L_.turn(g, 'A_maneki_paw', (1, 0, 0), 50, .8); L_.prop(g, 'gacha', (-w / 2 + .72, -.42, 0)); L_.spot(g, 'maneki', 'look', '猫主任的招财猫', (x - .1, -1.75, 0), math.pi); L_.spot(g, 'shop_cat', 'shop', '猫主任小卖部', ((ab[0][0] + ab[0][1]) / 2, -1.2, 0), math.pi); L_.stand(g, ((ab[0][0] + ab[0][1]) / 2, .75, .05), 0, 'work', 'staff')


def x_lant(g, L_, w, d, ab, H, zr):
    ns = ['ln_fu', 'ln_white', 'ln_pink', 'ln_market', 'ln_yel', 'ln_navy', 'ln_plain', 'ln_green', 'ln_god']; r = g.rng
    for j, (y, z) in enumerate([(-.62, 2.74), (-1.22, 3.02)]):
        n = 5 - j; g.tube([(-w / 2 + .3, y, z + .05), (w / 2 - .3, y, z + .05)], .02, 5, D('beam_w'), cap=True)
        for k in range(n): x = -w / 2 + .6 + (w - 1.2) * k / (n - 1); s = r.uniform(.8, 1.35); lantern(g, x, y, z, .15 * s, .34 * s * r.uniform(.8, 1.2), ns[(k * 2 + j * 3) % 9], tassel=k % 2 == 0)
    for x in (-w / 2 + .35, w / 2 - .35): g.tube([(x, -1.22, 3.07), (x, 0, 3.3)], .02, 4, D('beam_w'))
    a = ab[0][0]; [lantern(g, a + .25 + .5 * k, -.42, .62 + .1 * (k % 2), .19, .42, ns[(k * 4 + 1) % 9]) for k in range(3)]; L_.lamp(g, (-1.2, -1.2, 2.3), '#FFB26B', 6.5, 'lantern'); L_.lamp(g, (1.4, -1.2, 2.3), '#FFC98A', 6.0, 'lantern'); L_.spot(g, 'shop_lantern', 'shop', '千盏灯笼铺', (0, -1.7, 0), math.pi); L_.stand(g, (.6, .8, .05), 0, 'work', 'staff')


def x_rice(g, L_, w, d, ab, H, zr):
    a, b = ab[0]; [sack(g, a + .32 + .58 * k, -.45, 0, .25, .46, ['card', 'straw', 'paper', 'card'][k], ['white', 'mustard', 'mango', 'crimson'][k]) for k in range(4)]; [tag(g, a + .32 + .58 * k, -.72, .46, ['tag6', 'tag8', 'tag5', 'tag10'][k], .15) for k in range(4)]
    X = ab[1][0] + .45
    for k in range(4): g.bx(X - .36, -.62 + .02 * (k % 2), .19 * k, X + .36, -.14, .19 * k + .18, P(['paper', 'offwhite', 'cream', 'paper'][k]), bev=.06, skip='')


def x_bing(g, L_, w, d, ab, H, zr):
    x = w / 2 - .52; g.lathe([(.05, 0), (.24, .85), (.26, .88)], 12, P('tan'), True, x, -.52, .12); g.cyl(x, -.52, 0, .20, .12, 10, P('offwhite')); g.lathe([(.27, .86), (.33, 1.0), (.30, 1.16), (.20, 1.26), (.24, 1.34), (.18, 1.46), (.06, 1.56), (.001, 1.62)], 12, P('sakura'), True, x, -.52, .12); ball(g, x + .04, -.52, 1.70, .06, P('red'), 8)
    a = ab[0][0]; g.bx(a, -.72, 0, a + 1.3, -.16, .82, P('sky'), bev=.04, skip='z'); g.quad((a + .06, -.68, .825), (a + 1.24, -.68, .825), (a + 1.24, -.20, .825), (a + .06, -.20, .825), glass()); g.quad((a + .2, -.725, .22), (a + 1.1, -.725, .22), (a + 1.1, -.725, .22 + .9 / 2.7), (a + .2, -.725, .22 + .9 / 2.7), SG('m_cold'), rnd=.9); L_.lamp(g, (0, -1.2, 2.2), '#CFEFFF', 5, 'neon')


def g_laun(g, a, b, y0, y1, z):
    n = 4; W_ = (b - a) / n
    for k in range(n):
        x = a + W_ * (k + .5); g.bx(x - W_ * .46, y0 + .05, z - .5, x + W_ * .46, y1, z + .42, P('white'), bev=.02, skip='zY')
        with g.at(x, y0 + .05, z + .02, rx=math.pi / 2): g.lathe([(W_ * .33, 0), (W_ * .34, .03), (W_ * .27, .04), (W_ * .25, .01)], 12, P('steel2'), True); g.disc(0, 0, .012, W_ * .26, 12, P(['ice', 'sky', 'ice', 'lav'][k]))


def x_laun(g, L_, w, d, ab, H, zr):
    x = w / 2 - .5; g.lathe([(.22, 0), (.27, .38), (.25, .38)], 9, P('mint'), True, x, -.5, 0); [ball(g, x + .1 * math.cos(t), -.5 + .1 * math.sin(t), .28, .10, P(c), 6, .8) for t, c in ((0, 'white'), (2.1, 'sky'), (4.2, 'sakura'))]; bench(g, ab[0][0] + .8, -.55, 0, 1.4); L_.spot(g, 'sit_laundry', 'sit', '泡泡洗衣的长凳', (ab[0][0] + .8, -.55, .43), 0)
    y = d * .55
    for k in range(3): z = H + .02; x0, x1 = -w / 2 + .5, w / 2 - .5; yy = d * (.2 + .28 * k); [g.tube([(X, yy, z), (X, yy, z + 1.95)], .02, 5, P('steel2')) for X in (x0, x1)]; laundry(g, x0, x1, yy, z + 1.9, dens=.92)


def x_chess(g, L_, w, d, ab, H, zr):
    x = -.6; table(g, x, -1.05, 0, .62, .62, .52, S=D('beam_d')); g.quad((x - .26, -1.31, .525), (x + .26, -1.31, .525), (x + .26, -.79, .525), (x - .26, -.79, .525), P('straw')); g.boxes([[x - .24 + .06 * i, -1.29, .527, x - .235 + .06 * i, -.81, .529] for i in range(9)] + [[x - .24, -1.29 + .06 * i, .527, x + .24, -1.285 + .06 * i, .529] for i in range(9)], P('dkwood'), 'Z')
    for k in range(14): i, j = int(g.rng.integers(9)), int(g.rng.integers(9)); g.cyl(x - .24 + .06 * i, -1.29 + .06 * j, .529, .024, .014, 6, P('red2' if k % 2 else 'dark'))
    stool(g, x - .56, -1.05, 0, .38, .16, 'tan', 'dkwood'); stool(g, x + .56, -1.05, 0, .38, .16, 'tan', 'dkwood'); L_.stand(g, (x - .56, -1.05, .38), math.pi / 2, 'sit', 'elder'); L_.stand(g, (x + .56, -1.05, .38), -math.pi / 2, 'sit', 'elder'); L_.stand(g, (x + .1, -1.85, 0), math.pi, 'stand', 'elder')


def x_net(g, L_, w, d, ab, H, zr):
    z = 4.9; g.tube([(-w * .3, -.10, z + .5), (-w * .3, -.10, z - .3), (-w * .1, -.10, z - .3)], .022, 5, L('green'), rnd=.95); sign_board(g, w * .22, 5.35, 1.55, 'arrow', y=-.16, S=P('dark'))
    for k in range(3): g.tube([(-w * .42, -.13, 3.62 + .07 * k), (w * .42, -.13, 3.62 + .07 * k)], .016, 5, L(['cyan', 'magenta', 'green'][k]), rnd=.95)
    L_.lamp(g, (0, -1.1, 3.2), '#8FD8FF', 6, 'neon'); L_.lamp(g, (w * .25, -1.0, 4.9), '#FF9CD0', 5, 'neon'); L_.stand(g, (ab[1][0] - .3, -.9, 0), 0, 'phone', 'student')


def g_clock(g, a, b, y0, y1, z):
    for k in range(5):
        x = a + (b - a) * (k + .5) / 5; s = .20 + .05 * (k % 2); zz = z + (.0 if k % 2 else .55); g.bx(x - s, y1 - .16, zz, x + s, y1 - .02, zz + s * 2.3, D('beam_w' if k % 2 else 'beam_r'), bev=.03, skip='z'); g.quad((x - s * .78, y1 - .166, zz + s * .55), (x + s * .78, y1 - .166, zz + s * .55), (x + s * .78, y1 - .166, zz + s * 2.11), (x - s * .78, y1 - .166, zz + s * 2.11), I(f'ck{k}'))
    for k in range(3): x = a + .3 + (b - a - .6) * k / 2; g.cyl(x, y0 + .12, z, .09, .16, 9, P('brass')); g.quad((x - .075, y0 + .025, z + .02), (x + .075, y0 + .025, z + .02), (x + .075, y0 + .025, z + .17), (x - .075, y0 + .025, z + .17), I(f'ck{(k + 2) % 5}'))


def x_clock(g, L_, w, d, ab, H, zr):
    """山花上的大钟，指针会走；二楼挑出一只怀表招牌和一对慢慢转的齿轮。"""
    z = H + .62; R_ = .92; y = -.60
    with g.at(0, y, z, rx=math.pi / 2): g.lathe([(R_ * 1.16, -.30), (R_ * 1.18, .02), (R_ * 1.12, .10), (R_ * 1.0, .11), (R_ * .97, .05)], 28, D('beam_g'), True); g.lathe([(R_ * 1.02, .10), (R_ * 1.04, .13), (R_ * .97, .13), (R_ * .96, .06)], 28, P('gold'), True)
    n = 28; an = np.arange(n) * TAU / n; S = SG('clockface'); u0, v0, u1, v1 = S.r; g.add(np.stack([R_ * np.cos(an), np.full(n, y - .06), z + R_ * np.sin(an)], 1), [[0, i, i + 1] for i in range(1, n - 1)], np.stack([(u0 + u1) / 2 + (u1 - u0) / 2 * np.cos(an), (v0 + v1) / 2 + (v1 - v0) / 2 * np.sin(an)], 1), S.mat, rnd=.95)
    for nm, l, wd, yy, a in (('A_clock_hour', .48, .070, -.10, 3.05), ('A_clock_minute', .74, .046, -.13, .9)):
        with g.anim(nm, (0, y + yy, z)):
            c, s = math.cos(a), math.sin(a); q = lambda u, v: (u * c - v * s, z + u * s + v * c); g.plate([q(-.16, -wd * .6), q(l * .75, -wd * .5), q(l, 0), q(l * .75, wd * .5), q(-.16, wd * .6)], y + yy, y + yy + .025, P('indigo'), back=True)
    with g.at(0, y - .12, z, rx=math.pi / 2): g.cyl(0, 0, 0, .06, .06, 8, P('gold'))
    L_.turn(g, 'A_clock_hour', (0, -1, 0), 360, 720); L_.turn(g, 'A_clock_minute', (0, -1, 0), 360, 60); L_.lamp(g, (0, y - .9, z), '#FFF0C8', 6, 'neon')
    for nm, x, zz, r_, nt, c, sg in (('A_gear_big', -w / 2 + .75, 4.05, .42, 12, 'brass', 1), ('A_gear_small', -w / 2 + 1.32, 4.42, .25, 8, 'copper', -1)):
        with g.anim(nm, (x, -.16, zz)):
            pts = []
            for k in range(nt): t = k * TAU / nt; pts += [(x + r_ * math.cos(t + e) * f, zz + r_ * math.sin(t + e) * f) for e, f in ((-.32 * TAU / nt, .84), (-.18 * TAU / nt, 1.04), (.18 * TAU / nt, 1.04), (.32 * TAU / nt, .84))]
            g.plate(pts, -.19, -.13, P(c)); g.add([(x + r_ * .30 * math.cos(t), -.195, zz + r_ * .30 * math.sin(t)) for t in np.arange(8) * TAU / 8], [[0, i, i + 1] for i in range(1, 7)], np.full((8, 2), 0.) + [P('dkwood').u, P('dkwood').v0 + .02], 'M_OT_Paint')
        L_.turn(g, nm, (0, -1, 0), 360 * sg, 12 if nt == 12 else 8)
    L_.spot(g, 'clock_shop', 'look', '滴答钟表修理铺', (0, -1.9, 0), math.pi); L_.stand(g, (ab[1][0] - .1, -1.0, 0), 0, 'stand', 'elder')


SHOPS = {
    # 主街南侧
    'c1': ST(wall='cream', wood='beam_g', bays=[('open', 3.4, dict(back='sh_snack', cs='warm')), ('door', 1.05, dict(k='green'))], awn='pent', rc='green', up=[[('grid', 1.1), ('balc', 2.4), ('none', .2)]], sign='grocer_h', blade=('m_h24', 1, 3.9), lan=('ln_fu', 4), ext=x_grocer, H=.1),
    'c2': ST(wall='white', gw='tile', base='tile', wood='beam_w', trim='flat', bays=[('open', 2.5, dict(back='sh_jar')), ('door', .95, dict(k='wood'))], awn='st_yel', roof='gfront', pitch=32, up=[[('shut', 1.0), ('shut', 1.0)]], sign='bun_h', blade=('bun_v', -1, 3.7), ext=x_bun),
    'm3': ST(wall='peach', gw='brick', wood='beam_n', trim='flat', bays=[('shut', 2.5, dict(open=.80)), ('door', .95, dict(k='steel'))], awn='tin_r', rc='brick', up=[[('cage', 1.3), ('plain', .9)]], sign='hard_h', blade=('hard_v', 1, 3.6), ext=x_hard, rtop=('ant',)),
    'm4': ST(wall='peach', wood='beam_r', bays=[('glass', 2.6, dict(shelf='sh_cloth', base='ashlar', goods=lambda g, a, b, y0, y1, z: (dressform(g, a + .45, y0 + .22, z, 'sakura', .95), dressform(g, b - .4, y0 + .22, z, 'jade', .95)))), ('door', 1.0, dict(k='red', fu=1))], awn='st_pink', up=[[('step', 1.1), ('step', 1.1)]], sign='tailor_h', ext=x_tailor, rc='grey', roof='gfront', pitch=30),
    # 主街北侧
    'r1': ST(f=3, wall='brick', trim='flat', wood='beam_n', base='ashlar', bays=[('glass', 3.4, dict(shelf='sh_drawer', base='brick', goods=g_photo)), ('door', 1.15, dict(k='glass'))], awn='st_navy', roof='flat', rtop=('tank', 'line', 'ant'), up=[[('plain', 1.1), ('plain', 1.1), ('cage', 1.1)], [('balci', 2.4), ('shut', 1.1)]], sign='photo_h', blade=('photo_v', -1, 4.0), ext=x_photo, lan=None),
    'r2': ST(wall='cream', wood='beam_d', bays=[('lat', 3.6, dict(open=2))], noren=('noren_tea', 0), rc='grey', up=[[('lat', 1.3), ('lat', 1.3)]], sign='tea_h', blade=('tea_v', 1, 3.8), lan=('ln_plain', 3), ext=x_tea, H=-.1),
    'r3': ST(wall='blue', gw='tile', base='tile', trim='flat', wood='beam_n', bays=[('glass', 2.2, dict(shelf='sh_bottle', base='tile', lamp='white')), ('door', 1., dict(k='glass'))], awn='st_blue', roof='gfront', rc='navy', pitch=33, up=[[('plain', 1.), ('shut', .9)]], sign='barber_h', blade=('barber_v', 1, 3.7), ext=x_barber, H=.15),
    'r4': ST(wall='sage', gw='plank', wood='beam_l', bays=[('open', 1.8, dict(back='sh_drawer', depth=1.1)), ('door', .9, dict(k='plank'))], awn='tin_g', roof='shed', tin='tin_g', up=[[('grid', 1.1), ('plain', .8)]], sign='shoe_h', ext=x_shoe, H=-.3),
    'r5': ST(wall='cream', gw='dark', wood='beam_d', bays=[('lat', 2.5, dict(open=0)), ('lat', 2.5)], noren=('noren_izaka', 0), rc='brick', up=[[('step', 1.1), ('lat', 1.8), ('step', 1.1)]], sign='izaka_h', blade=('izaka_v', -1, 3.6), lan=('ln_plain', 4), ext=x_izaka),
    'r6': ST(wall='white', wood='beam_w', bays=[('open', 2.7, dict(back='sh_jar', goods=g_tofu)), ('door', .95, dict(k='blue'))], awn='st_blue', rc='grey', up=[[('grid', 1.1), ('balc', 1.9)]], sign='tofu_h', ext=x_tofu, roof='gfront', pitch=30),
    'r7': ST(wall='cream', wood='beam_d', base='rubble', bays=[('plank', 2.2), ('open', 2.1, dict(back='sh_bottle'))], rc='grey', up=[[('lat', 1.1), ('lat', 1.1), ('lat', 1.1)]], sign='wine_h', blade=('wine_v', -1, 3.8), lan=('ln_wine', 3), ext=x_wine, H=-.2),
    # 广场
    'p1': ST(wall='peach', gw='white', trim='flat', wood='beam_w', bays=[('glass', 3.5, dict(shelf='sh_snack', base='tile', goods=g_cake)), ('door', 1.1, dict(k='red'))], awn='st_pink', roof='gfront', rc='brick', pitch=30, up=[[('shut', 1.1, dict(box='azalea')), ('plain', 1.0, dict(box='flowers')), ('shut', 1.1, dict(box='azalea'))]], sign='cake_h', blade=('cake_v', 1, 3.7), ext=x_cake),
    'p3': ST(wall='gbrick', trim='flat', wood='beam_n', bays=[('shut', 1.7, dict(art='shut1')), ('door', 1.15, dict(k='red')), ('win', .8, dict(st='plain'))], awn=None, roof='flat', rtop=('none',), up=[[('plain', 1.0), ('none', .3), ('plain', 1.0)]], sign='video_h', blade=('video_v', -1, 3.5), ext=x_video, H=.2),
    'p4': ST(f=3, wall='cream', wood='beam_r', bays=[('lat', 2.3), ('door', 1.15, dict(k='glass'))], rc='navy', awn='pent', up=[[('balc', 2.6), ('grid', 1.0)], [('grid', 1.0), ('balc', 2.6)]], sign='inn_h', blade=('inn_v', 1, 4.0), lan=('ln_white', 3), ext=x_inn, rtop=('ant',)),
    # 北段东
    'n1': ST(f=3, wall='brick', trim='flat', wood='beam_g', bays=[('glass', 2.5, dict(shelf='sh_drawer', base='brick', goods=g_clock)), ('door', 1.0, dict(k='green'))], awn='st_green', roof='gfront', rc='green', pitch=40, up=[[('none', 1.2), ('plain', 1.1)], [('shut', 1.0), ('shut', 1.0)]], sign='clock_h', blade=('clock_v', 1, 3.7), ext=x_clock),
    'n2': ST(wall='sage', trim='flat', wood='beam_n', bays=[('glass', 2.7, dict(shelf='sh_record', base='gbrick')), ('door', 1., dict(k='blue'))], awn='st_navy', roof='gable', rc='navy', up=[[('plain', 1.1), ('cage', 1.3)]], sign='record_h', blade=('record_v', 1, 3.6), ext=x_record, H=-.2),
    'n3': ST(wall='cream', wood='beam_g', trim='flat', bays=[('open', 2.3, dict(back='sh_jar', ctr=False)), ('door', .95, dict(k='green'))], awn='st_green', roof='gfront', rc='green', pitch=32, up=[[('shut', 1.0, dict(box='azalea')), ('shut', 1.0, dict(box='flowers'))]], sign='flower_h', blade=('flower_v', -1, 3.8), ext=x_flower),
    'n4': ST(wall='white', gw='dark', wood='beam_d', base='rubble', bays=[('open', 3.0, dict(back='sh_drawer')), ('plank', 1.3)], rc='grey', up=[[('step', 1.1), ('step', 1.1), ('step', 1.1)]], sign='drug_h', blade=('drug_v', 1, 3.7), lan=('ln_white', 3), ext=x_drug, H=.1),
    'n5': ST(wall='gbrick', trim='flat', wood='beam_d', bays=[('glass', 2.3, dict(shelf='sh_bottle', base='gbrick')), ('door', 1., dict(k='glass'))], awn='st_org', roof='gable', rc='brick', up=[[('shut', 1.0, dict(box='bush2')), ('shut', 1.0, dict(box='azalea'))]], sign='coffee_h', ext=x_coffee, H=-.1, rtop=('chim',)),
    'n6': ST(wall='blue', wood='beam_n', bays=[('open', 2.6, dict(back='sh_cloth')), ('door', .95, dict(k='wood'))], rc='navy', roof='gable', up=[[('lat', 1.2), ('balc', 1.8)]], sign='umb_h', blade=('umb_v', -1, 3.7), ext=x_umb),
    'n7': ST(wall='white', gw='tile', base='tile', trim='flat', wood='beam_n', bays=[('open', 3.0, dict(back='sh_snack')), ('door', 1.05, dict(k='blue'))], awn='st_yel', roof='flat', rtop=('tank', 'line', 'ant'), up=[[('cage', 1.2), ('plain', 1.1), ('plain', 1.1)]], sign='cat_h', blade=('m_smoke', 1, 3.6), ext=x_cat, H=.2),
    # 北段西
    'w2': ST(wall='cream', wood='beam_r', bays=[('open', 3.6, dict(back='sh_cloth', cs='warm')), ('door', 1.0, dict(k='red', fu=1))], rc='brick', up=[[('step', 1.2), ('step', 1.2), ('step', 1.2)]], sign='lant_h', ext=x_lant, awn=None),
    'w3': ST(wall='cream', wood='beam_w', bays=[('open', 2.9, dict(back='sh_drawer')), ('plank', 1.5)], rc='green', up=[[('balc', 2.7), ('lat', 1.1)]], sign='rice_h', blade=('rice_v', 1, 3.8), lan=('ln_plain', 3), ext=x_rice),
    'w4': ST(wall='blue', gw='tile', base='tile', trim='flat', wood='beam_n', bays=[('glass', 2.7, dict(shelf='sh_bottle', base='tile', lamp='white')), ('door', 1., dict(k='glass'))], awn='st_blue', roof='gfront', rc='navy', pitch=30, up=[[('plain', 1.1), ('cage', 1.3)]], sign='bing_h', blade=('ice_v', -1, 3.7), ext=x_bing),
    'w5': ST(wall='white', gw='tile', base='tile', trim='flat', wood='beam_n', bays=[('glass', 3.6, dict(shelf='sh_cloth', base='tile', goods=g_laun, lamp='white')), ('door', 1.05, dict(k='glass'))], awn='tin_b', roof='flat', rtop=('tank',), up=[[('plain', 1.2), ('plain', 1.2), ('plain', 1.2)]], sign='laun_h', blade=('m_open', 1, 3.6), ext=x_laun, H=-.3),
    'w6': ST(wall='cream', gw='warm', wood='beam_w', bays=[('lat', 3.6, dict(open=1))], rc='grey', up=[[('lat', 1.4), ('lat', 1.4)]], sign='chess_h', lan=('ln_white', 2), ext=x_chess),
    'w7': ST(f=3, wall='gbrick', trim='flat', wood='beam_n', bays=[('glass', 2.6, dict(shelf='sh_record', base='gbrick', lamp='cyan')), ('door', 1.2, dict(k='steel')), ('shut', 1.5, dict(art='shut0'))], awn='tin_g', roof='flat', rtop=('tank', 'ant', 'vent'), up=[[('plain', 1.2), ('none', 2.0), ('plain', 1.2)], [('plain', 1.2), ('plain', 1.2), ('cage', 1.2)]], sign='net_h', blade=('net_v', -1, 3.9), ext=x_net),
}
