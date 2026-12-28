"""住家和外圈铺面的自动样式，以及拉面店、澡堂、茶屋三栋专门的房子。"""
from shops import *

WALLP = (['cream', 'white', 'blue', 'peach', 'sage'], [.34, .24, .18, .12, .12])
RC = (['grey', 'navy', 'brick', 'green'], [.46, .22, .18, .14])
pick = lambda r, t: str(r.choice(t[0], p=t[1])) if isinstance(t, tuple) else t[int(r.integers(len(t)))]


# ---------------------------------------------------------------- 住家
def x_home(g, L_, w, d, ab, H, zr):
    r = g.rng; ds = [(a + b) / 2 for (a, b) in ab if b - a < 1.12]; dx = ds[0] if ds else 0.; side = 1 if dx < 0 else -1
    u = r.random()
    if u < .45: n = int(r.integers(3)); [poster(g, dx + s * .74, .95, f'cp{n}{"l" if s < 0 else "r"}', .19, y=-.012) for s in (-1, 1)]
    mailbox(g, dx + side * .98, 1.05, pick(r, ['red2', 'dkgreen', 'steel', 'yellow'])); meter(g, float(-side * (w / 2 - .55)), 1.45, 1 + int(r.random() < .3)) if abs(dx) < w / 2 - 1.2 else None
    xs = [x for x in np.arange(-w / 2 + .35, w / 2 - .2, .42) if abs(x - dx) > .85]; k = min(len(xs), int(r.integers(3, 6)))
    for x in (r.permutation(xs)[:k] if len(xs) else []): pot(g, float(x), -.28 - .12 * r.random(), 0, .13 + .06 * r.random(), q=1)
    v = r.random(); far = -side * -1; X = float(np.clip(dx + side * 1.9, -w / 2 + .5, w / 2 - .5))
    if v < .22: stool(g, X, -.55, 0, .4, .16, pick(r, ['red', 'sky', 'mint', 'yellow']))
    elif v < .40: bucket(g, X, -.45, 0, .15, .28, pick(r, ['sky', 'red', 'mint'])); g.tube([(X + .25, -.12, .02), (X + .30, -.04, 1.35)], .014, 4, P('tan')); g.lathe([(.12, 0), (.03, .26)], 7, P('straw'), True, X + .25, -.13, 0)
    elif v < .56: crate(g, X, -.42, 0, .5, .36, .28, rz=r.uniform(-.2, .2)); r.random() < .5 and crate(g, X + .03, -.42, .28, .46, .34, .26, rz=r.uniform(-.3, .3))
    elif v < .70: tub(g, X, -.52, 0, .34, .26, water(), P('stone3'), 9); cards(g, X, -.52, .24, .5, .25, 'lotus', 1)
    elif v < .84: L_ and L_.prop(g, 'bike_a' if v < .77 else 'bike_b', (X, -.42, 0), math.pi / 2)
    if r.random() < .80: x = dx + side * .72; g.boxes([[x - .02, -.26, 2.30, x + .02, 0, 2.33]], P('iron'), 'yxXzZ'); lantern(g, x, -.24, 2.30, .10, .24, pick(r, ['ln_fu', 'ln_white', 'ln_plain', 'ln_fu']), 6); L_ and L_.lamp(g, (x, -.5, 2.0), '#FFC68A', 4.2, 'lantern')


UPH = [[('grid', 1.2), ('grid', 1.2)], [('lat', 1.3), ('plain', 1.0)], [('balc', 2.5), ('plain', .9)], [('plain', 1.1), ('cage', 1.3)], [('step', 1.2), ('lat', 1.2)], [('shut', 1.0), ('shut', 1.0)], [('grid', .9), ('balci', 2.3)], [('lat', 2.2)], [('plain', 1.0, dict(box='azalea')), ('grid', 1.1)]]


def auto_home(id, w, d, r, q=1, f=None):
    masonry = r.random() < .38; wall_ = pick(r, WALLP); gw = pick(r, [None, None, 'tile', 'brick', 'concrete'] if masonry else [None, None, 'dark', 'warm', 'plank'])
    if masonry and r.random() < .22: wall_ = pick(r, ['brick', 'gbrick'])
    dr = ('door', .95, dict(k=pick(r, ['wood', 'green', 'plank', 'red', 'blue', 'paper', 'steel'] if masonry else ['wood', 'paper', 'plank', 'red', 'green']), fu=r.random() < .3, hd='r' if r.random() < .5 else 'l')); wi = lambda: ('win', float(r.choice([1.1, 1.3, 1.6])), dict(st=pick(r, ['lat', 'grid', 'plain', 'lat']), cage=r.random() < .16, z1=2.15))
    b = [dr, wi()] if r.random() < .5 else [wi(), dr]
    if w > 6.7: b.append(wi()) if b[0][0] == 'win' else b.append(wi())
    if r.random() < .16 and not masonry: b = [('lat', min(3.4, w * .5), dict(open=int(r.integers(3)) if r.random() < .3 else None)), wi()]
    f = f or (3 if r.random() < .13 and w > 6.2 else 2); ro = pick(r, (['gable', 'gfront', 'flat', 'shed'], [.62, .24, .08, .06])) if w < 7.6 else pick(r, (['gable', 'gfront', 'flat'], [.84, .06, .10]))
    up = [list(UPH[int(r.integers(len(UPH)))]) for _ in range(f - 1)]
    if w > 7.2: [u.append((pick(r, ['grid', 'lat', 'plain']), 1.0)) for u in up if sum(x[1] for x in u) < w - 2.6]
    awn = pick(r, ['pent', 'pent', 'tin_b', 'tin_r', 'tin_g', None]); aw = [('ant',), ('sky',), (), (), ('chim',)][int(r.integers(5))]
    return ST(f=f, wall=wall_, gw=gw, base=pick(r, ['ashlar', 'ashlar', 'rubble', 'concrete']), wood=pick(r, ['beam_d', 'beam_d', 'beam_w', 'beam_n', 'beam_g', 'beam_r'] if masonry else ['beam_d', 'beam_d', 'beam_w', 'beam_l']), trim='flat' if masonry else 'post', roof=ro, rc=pick(r, RC), pitch=float(r.choice([26, 28, 31])), bays=b, up=up, awn=awn, ext=x_home, q=q, H=float(r.uniform(-.25, .25)), rtop=aw if ro in ('gable', 'gfront') else [('tank', 'line'), ('line', 'vent'), ('tank', 'ant')][int(r.integers(3))])


# ---------------------------------------------------------------- 外圈铺面（朝马路）
OUTS = ['bike_h', 'soy_h', 'pen_h', 'fram_h', 'tv_h', 'pet_h', 'glas_h', 'malt_h', 'copy_h', 'milk_h', 'rod_h', 'key_h', 'toy_h', 'long_h', 'phon_h', 'seed_h', 'ball_h', 'kite_h']


def x_row(g, L_, w, d, ab, H, zr):
    r = g.rng; k = int(r.integers(5)); x = w / 2 - .5
    if k == 0: [crate(g, x - .1, -.42, .29 * i, .5, .36, .28, rz=r.uniform(-.12, .12), col=pick(r, ['crate', 'sky', 'red', 'yellow'])) for i in range(2 + int(r.integers(2)))]
    elif k == 1: [pot(g, x - .45 * i, -.36, 0, .17, q=1) for i in range(3)]
    elif k == 2: board(g, x - .1, -.55, .12, .5, pick(r, ['po_soda', 'po_noodle', 'po_fix', 'po_rent', 'po_3am', 'po_ai']), tilt=-.18, legs=.12)
    elif k == 3: stool(g, x, -.5, 0, .42, .17, pick(r, ['red', 'sky', 'mint'])); sack(g, x - .55, -.36, 0, .2, .4)
    poster(g, -w / 2 + .42, 1.45, pick(r, ['po_lamp', 'po_story', 'po_ai', 'po_rent', 'nt1', 'po_fix']), .30, y=-.037); meter(g, w / 2 - .5, 1.6, 2)


def auto_row(n, w, r, q=1, plain=False):
    s = None if plain else (OUTS[n] if n < len(OUTS) else None); m = r.random() < .55; wall_ = pick(r, (['cream', 'white', 'blue', 'peach', 'sage', 'brick', 'gbrick'], [.24, .2, .16, .12, .08, .12, .08])) if m else pick(r, WALLP)
    o = [('glass', 2.4, dict(shelf=pick(r, ['sh_jar', 'sh_snack', 'sh_record', 'sh_cloth', 'sh_bottle']), base=pick(r, ['tile', 'brick', 'gbrick']))), ('open', 2.4, dict(back=pick(r, ['sh_jar', 'sh_snack', 'sh_drawer']), skirt=None)), ('lat', 2.7, {}), ('shut', 2.3, dict(open=float(r.choice([0, 0, .75]))))]
    a = o[int(r.integers(4))] if s else pick(r, [o[3], o[2], ('win', 1.5, dict(st='lat'))]); dr = ('door', .98, dict(k=pick(r, ['wood', 'glass', 'green', 'steel', 'blue', 'red']))); b = [a, dr] if r.random() < .6 else [dr, a]
    f = 3 if r.random() < .36 else 2; up = [list(UPH[int(r.integers(len(UPH)))]) for _ in range(f - 1)]; ro = pick(r, (['gable', 'gfront', 'flat'], [.56, .18, .26])); aw = pick(r, ['pent', 'pent', 'tin_b', 'tin_r', 'st_blue', 'st_red', 'st_green', 'st_org']) if not m else pick(r, ['st_blue', 'st_red', 'st_green', 'st_yel', 'tin_b', 'tin_g'])
    return ST(f=f, wall=wall_, gw=pick(r, [None, 'tile', None]) if m else pick(r, [None, 'dark', 'warm']), base=pick(r, ['ashlar', 'tile', 'concrete']), wood=pick(r, ['beam_d', 'beam_w', 'beam_n', 'beam_g', 'beam_r']), trim='flat' if m else 'post', roof=ro, rc=pick(r, RC), pitch=float(r.choice([26, 29, 32])), bays=b, up=up, awn=aw, sign=s, ext=x_row if s else x_home, q=q, H=float(r.uniform(-.2, .3)), lan=('ln_plain', 2) if s and aw == 'pent' and r.random() < .6 else None, light='#FFD3A0', rtop=() if ro != 'flat' else [('tank', 'line'), ('tank', 'ant'), ('line', 'vent')][int(r.integers(3))])


# ---------------------------------------------------------------- 深夜拉面 鲸
def ramenbowl(g, x, y, z, r, chop=None, L_=None):
    """大碗拉面立体招牌：碗、汤、面、蛋、叉烧、海苔；筷子夹着面上下动。"""
    g.lathe([(r * .40, 0), (r * .44, r * .10), (r * .42, r * .12), (r * .80, r * .42), (r, r * .84), (r * 1.02, r * .90), (r * .96, r * .90), (r * .90, r * .72)], 20, P('whale'), True, x, y, z); g.lathe([(r * .985, r * .74), (r * 1.022, r * .84)], 20, P('offwhite'), True, x, y, z); zz = z + r * .76; g.disc(x, y, zz, r * .92, 20, P('broth')); g.disc(x + r * .12, y - r * .1, zz + .012, r * .62, 14, I('noodles'))
    for dx, dy in ((-.45, -.35), (-.30, -.62)):
        with g.at(x + dx * r, y + dy * r, zz + .02, rx=.35): g.lathe([(r * .20, 0), (r * .20, .03)], 10, P('white'), True, capt=True); g.cyl(0, 0, .03, r * .10, .02, 8, P('yolk'))
    for k in range(3):
        with g.at(x + r * (.42 + .10 * k), y - r * (.42 - .16 * k), zz + .03 + .02 * k, rx=.25, rz=.4 * k): g.cyl(0, 0, 0, r * .24, .035, 10, P('meat')); g.cyl(0, 0, .036, r * .15, .006, 8, P('meat2'))
    with g.at(x - r * .1, y + r * .62, zz - .05, rx=.18): g.bx(-r * .34, -.012, 0, r * .16, .012, r * .62, P('nori'), bev=.006)
    [ball(g, x + r * .35 * math.cos(t), y - r * .2 + r * .3 * math.sin(t), zz + .01, r * .035, P('scallion'), 5) for t in np.arange(9) * .7]
    if chop:
        with g.anim(chop, (x, y, zz)):
            for s in (-1, 1): g.tube([(x - r * .02 + s * .035, y - r * .12, zz + r * .52), (x + r * 1.02 + s * .06, y + r * .10, zz + r * 1.10)], [.018, .030], 5, P('red2'), cap=True)
            for k in range(9): a = (k - 4) * r * .055; g.tube([(x - r * .02 + a * .35, y - r * .12, zz + r * .60), (x - r * .02 + a, y - r * .12 + .02 * math.sin(k * 2), zz + r * .25), (x - r * .02 + a * 1.25, y - r * .12 + .03 * math.sin(k * 3), zz - r * .35)], .021, 4, P('noodle'))
        L_.mover(chop, 'slide', [0, 1, 0], round(r * .32, 2), 1.6, 'loop')


def g_ramen(g, a, b, y0, y1, z):
    cookpot(g, a + .38, .34, z, .24, .34, 'steel', 'broth'); cookpot(g, a + 1.0, .34, z, .20, .26, 'steel', 'broth2', lid=True); [bowl(g, b - .22 - .24 * k, .24, z, .10, ['navy', 'white', 'red2'][k % 3], 'noodle' if k == 1 else 'broth') for k in range(3)]; [bottle(g, b - .1 - .09 * k, .46, z, .22, c) for k, c in enumerate(['sauce', 'red', 'mustard'])]


def x_ramen(g, L_, w, d, ab, H, zr):
    f1 = 3.3; (a0, b0), (a1, b1), (a2, b2) = ab; cx = (a1 + b1) / 2
    noren(g, cx - 1.16, cx + 1.16, 2.66, 2.32 / 2.4, 'noren_ramen', 4, y=-.34); [g.boxes([[x - .02, -.34, 2.64, x + .02, 0, 2.68]], D('beam_w'), 'xXzZ') for x in (cx - 1.12, cx + 1.12)]
    sw = 5.3; h = sw / aspect('ramen_h'); sign_board(g, -.55, f1 + .10 + h / 2, sw, 'ramen_h', y=-.74, th=.12, S=D('beam_d'), tilt=.10, r=.99); [g.tube([(x, -.62, f1 + .5), (x, -.02, f1 + .85)], .02, 4, P('iron')) for x in (-2.6, -.6, 1.5)]
    [cone_lamp(g, x, -1.12, f1 + .10 + h + .22, .12, 'black') or g.tube([(x, -1.12, f1 + h + .43), (x, -.95, f1 + h + .52), (x, -.05, f1 + h + .40)], .014, 4, P('iron')) for x in (-2.2, -.55, 1.1)]
    whale3d(g, .1, 5.02, 2.5, y=-.20, th=.12); blade(g, -w / 2 + .20, 3.75, 'ramen_v', .66, y0=-.20, S=P('navy'), r=.98)
    ramenbowl(g, w / 2 - .85, -.60, f1 - .06, .60, 'A_ramen_chopsticks', L_); g.bx(w / 2 - 1.25, -.95, f1 - .16, w / 2 - .45, -.1, f1 - .04, D('beam_d'), bev=.02)
    for x in (-w / 2 + .5, a1 - .35, b1 + .35, w / 2 - .5): lantern(g, x, -.80, f1 - .32, .19, .46, 'ln_ramen', 12, tassel=True)
    bench(g, (a2 + b2) / 2 + .05, -.62, 0, 2.1, .34, .44, S=D('beam_w')); board(g, a2 - .19, -.125, 1.22, .62, 'm_ramen', D('beam_d')); poster(g, b2 + .23, 1.37, 'po_noodle', .31, y=-.02);      # 价目牌挂在门柱外面，柱子不挡字
    g.bx(b0 + .06, -.42, 0, b0 + .42, -.02, 1.42, P('red'), bev=.02, skip='z'); g.quad((b0 + .10, -.424, .95), (b0 + .38, -.424, .95), (b0 + .38, -.424, 1.165), (b0 + .10, -.424, 1.165), I('crt1'), rnd=.9); g.boxes([[b0 + .10 + .075 * i, -.432, .60 + .08 * j, b0 + .16 + .075 * i, -.42, .66 + .08 * j] for i in range(4) for j in range(4)], P('cream'), 'yzZxX'); g.boxes([[b0 + .14, -.428, .20, b0 + .34, -.42, .34]], P('black'), 'y')
    with g.at(w / 2, d * .62, 0, rz=math.pi / 2):           # 侧墙的大排烟管
        g.bx(-.32, -.42, 2.2, .32, 0, 2.8, P('steel'), bev=.03, skip='Y'); g.tube([(0, -.26, 2.8), (0, -.26, H + 1.6), (0, -.55, H + 1.9)], .15, 9, P('steel2')); [g.lathe([(.165, z), (.165, z + .05)], 9, P('steel'), True, 0, -.26, 0) for z in (3.4, 4.8, 6.0)]
        for k in range(2): gas(g, -1.2 + .4 * k, -.28, 0, ['steel2', 'grey1'][k])
    for x, rg in ((cx, 7.5), (-2.9, 6.), (2.9, 6.)): L_.lamp(g, (x, -1.15, 2.45), '#FFC080', rg, 'lantern')
    L_.lamp(g, (.1, -1.1, 5.4), '#8FE6FF', 6., 'neon')
    L_.door(g, 'ramen', '深夜拉面 鲸', (cx, 0, 0), 1.6); L_.spot(g, 'ramen_whale', 'photo', '白鲸暖帘', (cx - 1.3, -3.4, 0), math.pi); L_.spot(g, 'ramen_queue', 'sit', '拉面店的排队长凳', ((a2 + b2) / 2 + .5, -.62, .44), 0); L_.stand(g, ((a0 + b0) / 2, .85, .05), 0, 'work', 'staff')
    m = (a2 + b2) / 2; L_.stand(g, (m - .55, -.62, .44), 0, 'sit', 'student'); L_.stand(g, (m - .02, -.62, .44), 0, 'sit', 'adult'); L_.stand(g, (cx + .75, -1.35, 0), math.pi, 'queue', 'student'); L_.stand(g, (cx + 1.5, -1.6, 0), math.pi * .85, 'queue', 'adult'); L_.stand(g, (cx + 2.3, -1.7, 0), math.pi * .75, 'phone', 'student')


RAMEN = ST(f1=3.3, wall='cream', gw='dark', wood='beam_d', base='rubble', rc='navy', pitch=30, bays=[('open', 2.35, dict(back='sh_bottle', goods=g_ramen, cs='warm')), ('lat', 2.0, dict(leaf=1.0)), ('win', 2.1, dict(st='lat', cell=2))], up=[[('lat', 1.25), ('none', 3.0), ('lat', 1.25)]], ext=x_ramen, lan=None, H=.15, rtop=())


# ---------------------------------------------------------------- 镜汤（澡堂）
def karahafu(g, x0, x1, y0, y1, z, rise, col='navy', wood=None):
    """唐破风：两头上翘、中间鼓起的门廊顶。y0 在前。"""
    wood = wood or D('beam_d'); w = x1 - x0; c = (x0 + x1) / 2; f = lambda x: rise * (.5 + .5 * np.cos(np.clip((x - c) / (w / 2) * 1.12, -1, 1) * math.pi)) ** .9 + .10 * np.clip(np.abs((x - c) / (w / 2)), 0, 1) ** 6
    xs = np.linspace(x0, x1, 17); prof = [(x, z + float(f(x))) for x in xs]; n = len(xs)
    for i in range(n - 1):
        (a, za), (b, zb) = prof[i], prof[i + 1]; g.quad((a, y0, za), (b, y0, zb), (b, y1, zb), (a, y1, za), R(col + '_pan')); g.quad((a, y1, za - .16), (b, y1, zb - .16), (b, y0, zb - .16), (a, y0, za - .16), D('soffit'), ao=.75); g.tube([(a, y0 - .02, za + .03), (a, y1, za + .03)], .05, 5, R(col + '_rib')); g.quad((a, y0, za - .30), (b, y0, zb - .30), (b, y0, zb), (a, y0, za), wood); g.quad((b, y0 + .06, zb - .30), (a, y0 + .06, za - .30), (a, y0 + .06, za), (b, y0 + .06, zb), wood, ao=.8); g.quad((a, y0 + .06, za - .30), (b, y0 + .06, zb - .30), (b, y0, zb - .30), (a, y0, za - .30), wood)
    for x, s in ((x0, -1), (x1, 1)): zz = z + float(f(np.array(x))); p = [(x, y1, zz - .16), (x, y0, zz - .16), (x, y0, zz), (x, y1, zz)]; g.quad(*(p if s < 0 else [p[1], p[0], p[3], p[2]]), wood)
    m = z + float(f(np.array(c))); ridge(g, (c, y0 - .10, m), (c, y1, m), col, w=.11, h=.24); return f


def bath(g, L_, w, d):
    wood = D('beam_d'); H = 4.9; r = g.rng; hw = w / 2
    # 主体立面：下板壁、上粉墙、高窗
    win = [(-6.3, -4.9, 2.75, 3.75), (-4.4, -3.0, 2.75, 3.75), (3.0, 4.4, 2.75, 3.75), (4.9, 6.3, 2.75, 3.75)]; wall(g, -hw, hw, 0, 2.3, D('dark'), [(-2.2, -.5, 0, 2.3), (.5, 2.2, 0, 2.3)], extra=(1.2,)); wall(g, -hw, hw, 2.3, H, W('white'), win, fit=(2.3, 5.0)); [window(g, *v, 'lat', wood, cell=2, lit=.9) for v in win]
    g.bx(-hw, -.115, 2.22, hw, 0, 2.42, wood, bev=.015, skip='YxX'); [g.bx(a, -.10, 0, b, 0, .5, W('rubble'), bev=.02, skip='zY') for a, b in ((-hw, -2.3), (2.3, hw))]
    for x in (-hw + .12, -4.65, -2.6, 2.6, 4.65, hw - .12): g.bx(x - .11, -.12, 0, x + .11, 0, H, wood, bev=.015, skip='zYZ')
    for x, rz, ln in ((-hw, -math.pi / 2, d), (hw, math.pi / 2, d)):
        with g.at(x, d / 2, 0, rz=rz): wall(g, -ln / 2, ln / 2, 0, 2.3, D('dark'), extra=(1.2,)); wall(g, -ln / 2, ln / 2, 2.3, H, W('white'), fit=(2.3, 5.)); g.boxes([[-ln / 2, -.08, 2.24, ln / 2, 0, 2.40]] + [[x_ - .09, -.09, 0, x_ + .09, 0, H] for x_ in (-ln / 2 + .1, -ln / 6, ln / 6, ln / 2 - .1)], wood, 'yxXzZ'); [swin(g, x_, 2.8, 1.5, .85, 'lat', wood) for x_ in (-ln / 3, 0, ln / 3)]; vent_hood(g, ln * .22, 1.4, .5); downpipe(g, ln / 2 - .35, 0, H - .2, kick=False)
    with g.at(0, d, 0, rz=math.pi): wall(g, -hw, hw, 0, H, W('white')); [swin(g, x_, 2.6, 1.2, .9, 'plain', wood) for x_ in (-5, -2, 2, 5)]
    zr = gable(g, -hw, hw, 0, d, H, 25, ov=.75, os_=.5, col='navy', wallS=W('white'), wood=wood, q=2, sp=.40, m=1)
    # 屋脊上的气楼：排蒸汽
    ym = d / 2; a, b = -3.4, 3.4; zb = zr - .75; zt = zr + .72
    for y, rz in ((ym - .95, 0), (ym + .95, math.pi)):
        with g.at(0, y, 0, rz=rz): wall(g, a, b, zb, zt, W('white'), rows=False); g.boxes([[x_ - .62, -.05, zt - .74, x_ + .62, -.01, zt - .70 + k * .11] for x_ in (-2.4, -.8, .8, 2.4) for k in range(1)] + [[x_ - .62, -.06, zt - .70 + .11 * k, x_ + .62, 0, zt - .64 + .11 * k] for x_ in (-2.4, -.8, .8, 2.4) for k in range(5)], wood, 'yzZxX')
    for x, rz in ((a, -math.pi / 2), (b, math.pi / 2)):
        with g.at(x, ym, 0, rz=rz): wall(g, -.95, .95, zb, zt, W('white'), rows=False)
    gable(g, a, b, ym - .95, ym + .95, zt, 28, ov=.35, os_=.3, col='navy', wallS=W('white'), wood=wood, q=1, sp=.40, vent=False)
    # 门廊
    pw = 2.75; py = -2.5; f = karahafu(g, -pw - .35, pw + .35, py - .45, .35, 3.15, .95, 'navy', wood)
    for x in (-pw + .1, pw - .1): g.bx(x - .13, py + .02, .24, x + .13, py + .28, 3.2, wood, bev=.02, skip='zZ'); g.bx(x - .20, py - .05, 0, x + .20, py + .35, .24, W('ashlar'), bev=.03, skip='z')
    g.bx(-pw - .15, py + .006, 2.78, pw + .15, py + .25, 3.02, D('beam_w'), bev=.02); [g.bx(x - .10, py + .2, 2.80, x + .10, 0, 3.0, D('beam_w'), skip='yY') for x in (-pw + .1, pw - .1)]; g.plate([(x, 3.02) for x in np.linspace(-pw + .1, pw - .1, 2)] + [(x, 3.15 + float(f(np.array(x))) - .30) for x in np.linspace(pw - .1, -pw + .1, 12)], py + .06, py + .16, W('white'), back=True)
    sw = 2.9; sign_board(g, 0, 3.02 + .42, sw * .82, 'bath_h', y=py - .02, th=.08, S=wood, r=.98); g.bx(-2.45, -.60, 0, 2.45, .02, .17, W('ashlar'), bev=.02, skip='zY')
    for x, n, nr in ((-1.35, 'noren_men', 0), (1.35, 'noren_women', 1)): latticed(g, x - .85, x + .85, .17, 2.3, wood, y=.10, leaf=.85); noren(g, x - .82, x + .82, 2.42, 1.64 / 1.82, n, 3, y=-.16)
    # 鞋柜与木牌
    g.bx(-.40, -.36, .17, .40, -.02, 1.55, D('beam_w'), bev=.02, skip='zY'); g.boxes([[-.36 + .185 * i, -.375, .25 + .21 * j, -.20 + .185 * i, -.36, .42 + .21 * j] for i in range(4) for j in range(6)], D('beam_l'), 'yxXzZ'); g.boxes([[-.30 + .185 * i, -.385, .32 + .21 * j, -.26 + .185 * i, -.375, .36 + .21 * j] for i in range(4) for j in range(6)], P('brass'), 'y')
    for x in (-pw + .55, pw - .55): lantern(g, x, py + .15, 2.74, .24, .60, 'ln_bath', 14, tassel=True)
    blade(g, -hw + .5, 2.75, 'bath_v', .78, y0=-.20, S=wood, r=.97); board(g, 3.7, -.13, .95, .8, 'nt2', wood); poster(g, 5.6, 1.0, 'po_soda', .5, y=-.03); poster(g, -3.5, 1.05, 'po_3am', .46, y=-.03)
    L_.lamp(g, (0, py + .3, 2.5), '#FFD09A', 8.5, 'lantern'); L_.lamp(g, (-hw + .5, -1.3, 3.4), '#CFE6FF', 5, 'neon'); L_.lamp(g, (4.6, -1.5, 3.0), '#FFD9A8', 6, 'lantern')
    # 前院：足汤、长凳、竹篱、石灯
    fx, fy = -5.05, -2.55
    g.bx(fx - 1.25, fy - .85, 0, fx + 1.25, fy - .70, .46, W('ashlar'), bev=.02, skip='z'); g.bx(fx - 1.25, fy + .70, 0, fx + 1.25, fy + .85, .46, W('ashlar'), bev=.02, skip='z'); g.bx(fx - 1.25, fy - .70, 0, fx - 1.10, fy + .70, .46, W('ashlar'), bev=.02, skip='z'); g.bx(fx + 1.10, fy - .70, 0, fx + 1.25, fy + .70, .46, W('ashlar'), bev=.02, skip='z'); g.quad((fx - 1.1, fy - .7, .30), (fx + 1.1, fy - .7, .30), (fx + 1.1, fy + .7, .30), (fx - 1.1, fy + .7, .30), water())
    for yy, rz in ((fy - 1.02, 0), (fy + 1.02, math.pi)): g.bx(fx - 1.2, yy - .2, .38, fx + 1.2, yy + .2, .44, D('beam_l'), bev=.015); g.boxes([[x - .04, yy - .15, 0, x + .04, yy + .15, .38] for x in (fx - .9, fx + .9)], D('beam_w'), 'xXyY')
    g.tube([(fx + 1.18, fy + .3, .46), (fx + 1.18, fy + .3, .95), (fx + .75, fy + .3, .85)], .045, 7, P('straw')); [g.bx(x - .05, y - .05, 0, x + .05, y + .05, 2.4, wood, bev=.01, skip='z') for x in (fx - 1.45, fx + 1.45) for y in (fy - 1.35, fy + 1.35)]
    with g.at(fx, fy, 0): gable(g, -1.6, 1.6, -1.45, 1.45, 2.4, 22, ov=.25, os_=.12, col='grey', wood=wood, q=1, sp=.42, vent=False)
    lantern(g, fx, fy, 2.45, .16, .38, 'ln_bath'); L_.lamp(g, (fx, fy, 1.9), '#FFD3A0', 5, 'lantern')
    for s, k in ((-.6, 'elder'), (.55, 'student')): L_.stand(g, (fx + s, fy - 1.02, .44), math.pi, 'sit', k)
    L_.spot(g, 'foot_bath', 'sit', '镜汤门口的足汤', (fx, fy + 1.02, .44), 0); L_.spot(g, 'bath_door', 'look', '镜汤', (0, py - 1.2, 0), math.pi); L_.stand(g, (1.2, py - .9, 0), 0, 'chat', 'adult'); L_.stand(g, (2.0, py - 1.2, 0), -math.pi / 2, 'chat', 'adult')
    stool(g, 3.4, -.6, 0, .4, .17, 'yellow'); tub(g, 4.3, -.55, 0, .3, .2, None); [g.lathe([(.10, 0), (.12, .10), (.11, .10), (.09, .02)], 9, P('yellow'), True, 4.95 + .02 * k, -.45, .085 * k) for k in range(4)]
    # 碰撞
    L_.solid.append(('box', g.M.copy(), (-hw, 0, 0, hw, d, H + 3))); [L_.solid.append(('box', g.M.copy(), (x - .2, py - .05, 0, x + .2, py + .35, 3))) for x in (-pw + .1, pw - .1)]; L_.solid.append(('box', g.M.copy(), (fx - 1.3, fy - 1.25, 0, fx + 1.3, fy + 1.25, 1.0)))
    return H, zr


def chimney(g, L_, x, y, z=0., H=19.5):
    """高烟囱：收分的圆筒、箍、镜汤大字、爬梯、避雷针。"""
    with g.at(x, y, z):
        g.bx(-1.35, -1.35, 0, 1.35, 1.35, 1.3, W('brick'), bev=.04, skip='z'); g.bx(-1.45, -1.45, 1.3, 1.45, 1.45, 1.5, W('ashlar'), bev=.04); R0, R1 = 1.02, .68; f = lambda h: R0 + (R1 - R0) * (h - 1.5) / (H - 1.5); C = P('cream')
        hs = [1.5, 4, 7, 10, 13, 15.4]; g.lathe([(f(h), h) for h in hs], 18, C, True); hh = [15.4, 16.2, 17.0, 17.8, 18.6]; [g.lathe([(f(a), a), (f(b), b)], 18, P('coral' if i % 2 == 0 else 'white'), True) for i, (a, b) in enumerate(zip(hh[:-1], hh[1:]))]; g.lathe([(f(18.6), 18.6), (R1 * 1.22, 18.9), (R1 * 1.22, 19.3), (R1 * .9, 19.5), (R1 * .8, 19.0)], 18, P('stone3'), True); g.disc(0, 0, 19.1, R1 * .84, 14, P('black'))
        for h in (4, 7, 10.0, 14.2): g.lathe([(f(h) + .01, h - .05), (f(h) + .035, h - .03), (f(h) + .035, h + .05), (f(h) + .01, h + .07)], 18, P('steel2'), True)
        S = SG('chimney'); u0, v0, u1, v1 = S.r; z0, z1 = 10.3, 13.95; n = 8                      # 弧面大字，四面里朝街两面
        for ac in (rad(95), rad(275)):
            half = (z1 - z0) * aspect('chimney') / 2 / f(12); V, F_, UV_ = [], [], []
            for k in range(n + 1):
                t = ac - half + 2 * half * k / n
                for j, h in enumerate((z0, z1)): V.append(((f(h) + .02) * math.cos(t), (f(h) + .02) * math.sin(t), h)); UV_.append((u0 + (u1 - u0) * k / n, v0 + (v1 - v0) * j))
            g.add(V, [[2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1] for k in range(n)], np.array(UV_), S.mat, True, rnd=.97)
        a = rad(10); c, s = math.cos(a), math.sin(a)
        for k in (-1, 1): g.tube([((f(h) + .16) * c - k * .2 * s, (f(h) + .16) * s + k * .2 * c, h) for h in (1.6, 10, 18.8)], .018, 3, P('iron'))
        [g.tube([((f(h) + .16) * c - .2 * s, (f(h) + .16) * s + .2 * c, h), ((f(h) + .16) * c + .2 * s, (f(h) + .16) * s - .2 * c, h)], .010, 3, P('iron')) for h in np.arange(2.0, 18.7, .75)]
        g.tube([(R1, 0, 19.3), (R1, 0, 20.9)], .015, 4, P('copper')); L_.lamp(g, (0, 1.9, 13.6), '#FFE9C8', 6, 'neon'); L_.solid.append(('box', g.M.copy(), (-1.45, -1.45, 0, 1.45, 1.45, 6)))


# ---------------------------------------------------------------- 半山茶屋：檐廊正对夜市
def x_teahouse(g, L_, w, d, ab, H, zr):
    y0 = -1.55; g.bx(-w / 2 + .1, y0, .02, w / 2 - .1, 0, .36, D('beam_l'), bev=.02, skip='zY'); [g.boxes([[x, y0 + .02, .358, x + .02, 0, .362]], P('dkwood'), 'Z') for x in np.arange(-w / 2 + .5, w / 2 - .2, .4)]
    for x in (-w / 2 + .25, -w / 6, w / 6, w / 2 - .25): g.bx(x - .06, y0 + .06, .36, x + .06, y0 + .18, 2.72, D('beam_w'), bev=.012, skip='z')
    for x in (-2.6, 0, 2.6): lantern(g, x, y0 + .12, 2.66, .14, .34, 'ln_white', tassel=True)
    for x in (-2.1, 1.3): table(g, x, -.82, .36, .75, .55, .32); teaset(g, x, -.82, .68); [g.bx(x + s * .68 - .22, -1.02, .36, x + s * .68 + .22, -.60, .43, P('crimson' if s < 0 else 'indigo'), bev=.03, skip='z') for s in (-1, 1)]
    L_.lamp(g, (-1.6, y0 - .3, 2.2), '#FFC98A', 6, 'lantern'); L_.lamp(g, (2.0, y0 - .3, 2.2), '#FFC98A', 6, 'lantern'); L_.stand(g, (-2.78, -.82, .43), math.pi / 2, 'sit', 'elder'); L_.stand(g, (-1.42, -.82, .43), -math.pi / 2, 'sit', 'elder'); L_.spot(g, 'sit_teahouse', 'sit', '半山茶屋的檐廊', (1.98, -.82, .43), -math.pi / 2); L_.solid.append(('box', g.M.copy(), (-w / 2 + .1, y0, 0, w / 2 - .1, 0, .36)))


TEA = ST(f=1, f1=3.0, wall='cream', gw='warm', wood='beam_d', bays=[('lat', 5.2, dict(open=2, leaf=.9)), ('win', 1.2, dict(st='step'))], roof='gable', rc='green', pitch=31, awn='pent', sign='tea_h', lan=None, ext=x_teahouse, H=.65, up=[[]])
