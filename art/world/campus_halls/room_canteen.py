"""食堂 canteen：16 米宽、24 米深。左边整面玻璃墙，右边一排打饭窗口，尽头是「一粒米也不要浪费」。"""
from props import *
from props import _face  # noqa: F401
from kit import Room, quad4, ceiling, rects, rect, backdrop

def pan(food, base):
    r = lambda w, d, z: ring3(rrect(w, d, .04, 1), z)
    return loft([r(.46, .34, 0), r(.52, .40, .07), r(.49, .37, .072), r(.46, .34, .05)], 'tr:steel', False, True, base) + (scatter(9, .18, .12, .046, .1, food, .5, .012) if food else cat([]))
def giant_bowl(r=.24, h=.2, n=22):
    return lathe([(r * .45, 0), (r * .47, h * .1), (r * .5, h * .12)], n, 'navy') + lathe([(r * .5, h * .12), (r * .84, h * .5), (r, h)], n, 'pr:wrap') + lathe([(r, h), (r * .95, h * 1.01), (r * .92, h * .9)], n, 'white') + lathe([(r * .93, h * .9), (r * .8, h * 1.45), (r * .45, h * 1.85), (0, h * 1.96)], n, 'rice', 60) + scatter(n - 6, r * .7, r * .7, h * 1.4, .035, ['rice', 'milk'], .6, h * .42)
def paddle(L=.26): return cat([box(.018, L * .6, .012, 'tr:honey', .003, True).at(0, -L * .3, 0), puff(.075, .11, .014, 'tr:honey', 2, 2.6).at(0, .045, 0)])
def tub(r=.3, h=.4):
    """木饭桶：一片片木板、两道铜箍、冒尖的米饭。"""
    o = [lathe([(r * .9, 0), (r, h), (r * .93, h), (r * .9, h * .8)], 16, 'tr:honey', 20)] + [lathe([(r * (.9 + .1 * q) + .002, h * q - .018), (r * (.9 + .1 * q) + .01, h * q), (r * (.9 + .1 * q) + .002, h * q + .018)], 16, 'brass', vm='n') for q in (.2, .72)]
    return cat(o + [lathe([(r * .92, h * .82), (r * .72, h * 1.12), (r * .35, h * 1.27), (0, h * 1.3)], 16, 'rice', 60), scatter(9, r * .7, r * .7, h * 1.012, .05, ['rice', 'milk'], .55, h * .22), paddle(.32).at(r * .3, -.02, h * 1.28, 40, 24)])
def stockpot(r=.24, h=.34, fill=None): return lathe([(r, 0), (r, h), (r * 1.05, h + .008), (r * .96, h + .008), (r * .94, h * .85)], 14, 'chrome', vm='n') + (lathe([(r * .95, h * .86), (0, h * .87)], 14, fill) if fill else lathe([(r * .99, h + .006), (r * .7, h + .05), (.04, h + .07), (.035, h + .11), (0, h + .11)], 14, 'steel')) + cat([tube([(s * r * .95, -.05, h * .75), (s * (r + .05), -.05, h * .75), (s * (r + .05), .05, h * .75), (s * r * .95, .05, h * .75)], .01, 5, 'gun') for s in (-1, 1)])
def ticket_machine():
    return cat([box(.8, .5, .1, 'slate', .01), box(.78, .48, 1.72, 'white', .025).at(z=.1), box(.8, .02, .1, 'claude', .005, True, fm={'k': None}).at(0, -.243, 1.02 + .56), card('pr:ticket', .62, th=.012, edge='silver').at(0, -.24, .62), box(.46, .03, .34, 'ink', .008, True, fm={'k': None}).at(-.12, -.25, 1.47), quad(.42, .28, 'sg:tdisp').at(-.12, -.267, 1.5).tag(rnd()), box(.4, .05, .13, 'dark', .01, True, fm={'k': None}).at(0, -.25, .4), box(.34, .06, .02, 'silver', .005, True).at(0, -.27, .392), box(.17, .02, .26, 'green', .006, True, fm={'k': None}).at(.24, -.245, 1.5), box(.82, .52, .05, 'claude', .012, True).at(z=1.82)])
def awning(w, m0='red', m1='white', n=9, y0=0., y1=-1.05, z0=.42):
    o = []; q = w / n
    for i in range(n):
        x = -w/2 + q * i; m = m0 if i % 2 == 0 else m1; o.append(quad4([(x, y1, 0), (x + q, y1, 0), (x + q, y0, z0), (x, y0, z0)], m, True, (.4, .4, .95, .95))); a = np.linspace(math.pi, math.tau, 6); P = [(x + q/2 + q/2 * math.cos(t), y1, -.1 + q * .28 * math.sin(t)) for t in a]; o.append(quad4([(x, y1, -.1), (x + q, y1, -.1), (x + q, y1, 0), (x, y1, 0)], m, True, .6))
        t3 = np.array([[P[0], P[j], P[j + 1]] for j in range(1, 5)]); nn = np.broadcast_to([0, -1., 0], t3.shape); u = uvof(m, t3[..., 0], t3[..., 2], 1, 1, .5); o.append(S(t3, nn, u, U(m).mat).two())
    return cat(o)
def fridge(w=.92, d=.6, h=1.95):
    o = [box(w, d, h, 'azure', .02), box(w - .1, .02, h - .42, 'ink', .004, True, fm={'k': None}).at(0, -d/2 - .001, .16), box(w - .04, .02, .19, 'azure', 0, True, fm={'f': 'sg:cold', 'k': None}).at(0, -d/2 - .008, h - .215).tag(rnd())]; z = .2
    for j in range(5):
        o.append(beam((-w/2 + .06, -d/2 - .02, z), (w/2 - .06, -d/2 - .02, z), .03, .012, 'silver'))
        for i in range(6): c = ['red', 'azure', 'amber', 'leafd', 'white', 'umber', 'green'][(i + j * 2) % 7]; o.append(lathe([(.037, 0), (.037, .15), (.018, .205)], 6, c).at(-w/2 + .13 + i * .132, -d/2 - .02, z + .008)); o.append(lathe([(.022, .2), (.02, .232), (0, .232)], 5, 'white').at(-w/2 + .13 + i * .132, -d/2 - .02, z + .008))
        z += .285
    return cat(o + [quad(w - .1, h - .42, 'glass:pane').at(0, -d/2 - .062, .16), beam((w/2 - .1, -d/2 - .071, .7), (w/2 - .1, -d/2 - .071, 1.2), .022, .022, 'chrome')] + [box(.03, .06, h - .4, 'silver', .006).at(s * (w/2 - .04), -d/2 - .03, .15) for s in (-1, 1)] + [box(w - .05, .056, .03, 'silver', .006, True).at(0, -d/2 - .03, z_) for z_ in (.14, h - .27)])

def build():
    R = Room('canteen', '食堂', -8, 8, .12, 24.12, 5.0, 101); x0, x1, y0, y1 = R.x0, R.x1, R.y0, R.y1; KY0, KY1 = 4.4, 18.4; CX, CY = (-4.8, -1.6, 1.6), (6.2, 9.8, 13.4, 17.0)
    # ---- 墙 ----
    ent = [(-2.4, 2.4, 0, 2.9)]; W0 = .95
    R.wall('S', x0, x1, W0, 5, 'cream', ent, (0, 5), rev='white'); R.wall('S', x0, x1, 0, W0, 'tr:wains', ent); R.strip('S', x0, x1, W0 - .02, (.035, .055), 'tr:honey', gaps=[(-2.45, 2.45)]); R.strip('S', x0, x1, 0, (.02, .1), 'tr:walnut', gaps=[(-2.45, 2.45)])
    bays = [(y0 + 4 * i + .3, y0 + 4 * i + 3.7, .38, 4.4) for i in range(6)]; R.wall('W', y0, y1, 0, 5, 'cream', bays, rev='white', fine=2.0)
    for a, b, c, d in bays: R.hang(win(b - a, d - c, 3, (.5, .87), 'slate', .06, .12, .09), 'W', (a + b) / 2, c)
    for i in range(7): y = min(max(y0 + 4 * i, y0 + .16), y1 - .16); R.hang(box(.4 if 0 < i < 6 else .3, .13, 5.02, 'tr:oak', .02, fm={'k': None}).at(0, -.065) + box(.46 if 0 < i < 6 else .34, .17, .16, 'tr:walnut', .012, fm={'k': None}).at(0, -.085), 'W', y)
    for i, d in enumerate((.9, 0, 1.3, .6, 0, 1.0)):  # 卷帘，拉下的长度各不相同
        a, b, c, e = bays[i]
        if d: R.hang(box(b - a - .02, .06, .1, 'silver', .01, True).at(0, .025, 4.305) + quad(b - a - .16, d, 'cloth:ivory', .5, 1.).at(0, .03, 4.32 - d) + box(b - a - .16, .03, .03, 'white', .005, True).at(0, .03, 4.3 - d) + tube([(.6 * (-1) ** i, .02, 4.3 - d), (.6 * (-1) ** i, .02, 4.05 - d)], .004, 4, 'white') + ball(.018, 'honey', 6, 4).at(.6 * (-1) ** i, .02, 4.04 - d), 'W', (a + b) / 2)
    R.wall('N', x0, x1, W0, 5, 'cream', (), (0, 5)); R.wall('N', x0, x1, 0, W0, 'tr:wains'); R.strip('N', -3.2, x1, W0 - .02, (.035, .055), 'tr:honey'); R.strip('N', -3.2, x1, 0, (.02, .1), 'tr:walnut')
    for a, b in ((y0, KY0), (KY1, y1)): R.wall('E', a, b, W0, 5, 'cream', (), (0, 5)); R.wall('E', a, b, 0, W0, 'tr:wains'); R.strip('E', a, b, W0 - .02, (.035, .055), 'tr:honey'); R.strip('E', a, b, 0, (.02, .1), 'tr:walnut')
    o5 = x1 - 5.0; R.wall('E', KY0, KY1, 0, 3.3, 'cream', [(4.9, 17.9, 0, 2.35)], (0, 5), off=o5, dep=.16, rev='white'); R.wall('E', KY0, KY1, 3.3, 5, 'tr:slats', off=o5, fit=True)
    for off, sd in ((y1 - KY0, 'N'), (KY1 - y0, 'S')): R.wall(sd, 5, x1, W0, 5, 'cream', (), (0, 5), off=off); R.wall(sd, 5, x1, 0, W0, 'tr:wains', off=off); R.strip(sd, 5, x1, W0 - .02, (.035, .055), 'tr:honey', off); R.strip(sd, 5, x1, 0, (.02, .1), 'tr:walnut', off)
    # 厨房内墙、顶
    R.wall('E', KY0 + .1, KY1 - .1, 0, 3, 'tr:tile', fine=2.2); R.wall('S', 5.16, x1, 0, 3, 'tr:tile', off=KY0 + .1 - y0); R.wall('N', 5.16, x1, 0, 3, 'tr:tile', off=y1 - KY1 + .1)
    for i in range(4): a, b = KY0 + .1 + i * 3.45, KY0 + .1 + (i + 1) * 3.45; R.add(quad4([(5.16, b, 2.95), (x1, b, 2.95), (x1, a, 2.95), (5.16, a, 2.95)], 'ceil:white', t=.8)); R.add(tube_light(1.3, .2).at(6.4, (a + b) / 2, 2.95, 90))
    # ---- 正门 ----
    fr = 'slate'; R.add(cat([beam((x, 0, 0), (x, 0, 2.9), .08, .14, fr, (0, 1, 0)) for x in (-2.362, -1.05, 1.05, 2.362)] + [beam((-2.4, 0, z), (2.4, 0, z), .132, .09, fr) for z in (2.3, 2.855)] + [beam((s * 1.09, 0, .05), (s * 2.32, 0, .05), .12, .1, fr) for s in (-1, 1)] + [quad(1.27, 2.2, 'glass:pane').at(s * 1.7, .012, .1, rz) for s in (-1, 1) for rz in (0, 180)] + [quad(4.6, .48, 'glass:pane').at(0, .012, 2.35, 180), box(4.8, .3, .014, 'tr:steel', .004), quad(1.27, .1, 'sky').at(-1.7, .02, 1.05, 180), quad(1.27, .1, 'sky').at(1.7, .02, 1.05, 180)]))
    for s, n in ((-1, 'L'), (1, 'R')):
        w = 1.04; d = cat([beam((x, 0, .02), (x, 0, 2.24), .07, .045, 'white', (0, 1, 0)) for x in (-w/2 + .035, w/2 - .035)] + [beam((-w/2, 0, z), (w/2, 0, z), .039, .09, 'white') for z in (.065, 2.2)] + [quad(w - .1, 2.05, 'glass:pane').at(0, y, .1, rz) for y, rz in ((-.004, 0), (.004, 180))] + [beam((-s * .4, y, .85), (-s * .4, y, 1.35), .028, .028, 'chrome') for y in (-.05, .05)] + [beam((-s * .4, y * .0, z), (-s * .4, y, z), .02, .02, 'chrome') for y in (-.05, .05) for z in (.92, 1.28)] + [quad(w - .14, .1, 'sakura').at(0, y, 1.05, rz) for y, rz in ((-.007, 0), (.007, 180))])
        R.mover('Door_' + n, d, (s * w / 2, -.115, .015), 'slide', (s, 0, 0), .98, .9, 'near'); R.col(min(0, s * 1.05), -.15, 0, max(0, s * 1.05), .1, 2.3, to='C_A_Door_' + n)
    R.hang(exit_sign(.46), 'S', 0, 2.98); R.hang(card('pr:door', .6, th=.02), 'S', -1.72, 2.21, -.052); R.add(box(4.6, .11, .08, 'white', .012, True).at(0, -.12, 2.257))
    # ---- 窗外 ----
    for i in range(3): R.add(quad4([(-12.2, -4 + 11 * i, -.03), (-8.2, -4 + 11 * i, -.03), (-8.2, 7 + 11 * i, -.03), (-12.2, 7 + 11 * i, -.03)], 'sand', t=.7)); R.add(quad4([(-17, -14 + 18 * i, -.06), (-12.2, -14 + 18 * i, -.06), (-12.2, 4 + 18 * i, -.06), (-17, 4 + 18 * i, -.06)], 'leafl', t=.8))
    backdrop(R, -17, 12, -1.4, 26, 13, 90, 2)
    for i in range(6):  # 露台花箱
        y = 1.6 + i * 4.1; R.add(box(.5, 2.8, .42, 'white', .02).at(-11.4, y, -.03)); R.add(cat([puff(.66, .98, .56, 'leaf' if j % 2 else 'leafd', 2, 2.6).at(-11.4, y - .93 + j * .93, .3) for j in range(3)] + [lump(.11, 'sakura' if j % 3 else 'white', 1, 2.2).at(-11.1 + rnd(-.04, .06), y - 1.2 + j * .56, .55 + rnd(0, .2)) for j in range(5)]).sway(.3, .9, .3))
    R.floor([(rect(-2.6, -1.62, 2.6, -.12), 'tile')], feet=[], grid=1.5); R.add(quad4([(-9, -7, -.05), (9, -7, -.05), (9, -1.62, -.05), (-9, -1.62, -.05)], 'leafl', t=.8)); backdrop(R, 0, -7, -1.4, 26, 13, 180)
    # ---- 天花板 ----
    ceiling(R, 5.0, nx=5, ny=12); C = 'Ceiling'
    for i in range(7): R.add(box(16, .2, .4, 'ceilw:honey', .015, True, fm={'t': None}).at(0, min(max(y0 + 4 * i, y0 + .1), y1 - .1), 4.6), to=C)
    for x in (-6.4, -3.2, 0, 3.2): R.add(box(.09, 23.9, .11, 'ceilw:oak', .008, True, fm={'t': None}).at(x, 12.12, 4.89), to=C)
    R.add(tube([(3.9, y, 4.28) for y in np.linspace(1, 23.2, 9)], .2, 10, 'ceil:silver', caps=True), to=C)
    for y in np.arange(3, 23, 4.): R.add(lathe([(.21, -.03), (.215, .03)], 10, 'ceil:grey').at(0, 0, 0, 0, 90).at(3.9, y + 1, 4.28), to=C); R.add(box(.5, .26, .05, 'ceil:white', .01, True).at(3.9, y, 4.04) + cat([beam((3.9 + s * .2, y + 1, 4.3), (3.9 + s * .2, y + 1, 5), .015, .015, 'ceil:grey') for s in (-1, 1)]), to=C)
    for cx in CX:
        for cy in CY: R.add(pendant(2.25, 'navy').at(cx, cy, 2.56), to=C); R.lamp(cx, cy, 2.5, '#FFE1AE', 4.5)
    for i, y in enumerate((8.0, 15.2, 21.6)):
        R.add(beam((0, y, 4.2), (0, y, 5), .035, .035, 'ceil:white') + lathe([(0, 0), (.07, .01), (.1, .06), (.06, .14), (0, .14)], 10, 'ceil:white').at(0, y, 4.1), to=C)
        R.mover(f'Fan_{i + 1}', cat([box(.15, .66, .012, 'tr:honey', .004, True).at(0, .4, 0, 0, 0, 10).at(rz=a) for a in (0, 90, 180, 270)] + [lathe([(0, -.05), (.05, -.045), (.09, -.01), (.09, .03), (0, .03)], 10, 'white')]), (0, y, 4.12), 'turn', (0, 1, 0), 360, 2.4, 'loop')
    # ---- 打饭窗口 ----
    BY = [6.2, 8.8, 11.4, 14.0, 16.6]
    R.add(box(.86, 12.96, .1, 'slate', 0).at(5.1, 11.4)); R.add(box(.84, 13, .78, 'white', .012).at(5.06, 11.4, .08)); R.add(box(.98, 13.06, .045, 'tr:steel', .012, True).at(5.05, 11.4, .86)); R.foot(4.6, 4.9, 5.5, 17.9)
    for i, y in enumerate(BY):
        c = ['sea', 'tomato', 'honey', 'amber', 'leafd'][i]; f = dict(x=4.635, y=y, rz=-90); R.add(quad(2.36, .56, 'tr:slats').at(z=.17, **f)); R.add(cat([box(2.44, .02, .045, 'tr:honey', .005, True, fm={'k': None}).at(0, -.012, z) for z in (.14, .72)] + [box(.045, .02, .535, 'tr:honey', .005, True, fm={'k': None}).at(s * 1.1975, -.012, .185) for s in (-1, 1)] + [up(cyl(.13, .02, c, 14, 0)).at(0, -.0, .45), up(cyl(.1, .024, 'white', 14, 0)).at(0, 0, .45)]).at(**f)); R.add(text3d(str(i + 1), .15, .012, c).at(4.605, y, .395, -90))
        R.add(quad(2.46, 2.46 * aspect(f'sg:menu{i + 1}'), f'sg:menu{i + 1}').at(4.585, y, 2.5, -90).tag(rnd())); R.add(cat([beam((-1.25, 0, z), (1.25, 0, z), .03, .03, 'tr:walnut') for z in (0, .68)] + [beam((s * 1.25, 0, -.015), (s * 1.25, 0, .695), .03, .036, 'tr:walnut', (0, 1, 0)) for s in (-1, 1)]).at(4.58, y, 2.49, -90)); R.lamp(4.2, y, 2.5, '#FFE9C4', 3.5)
    R.add(box(.4, 13.4, .9, 'white', .015, True).at(4.79, 11.4, 2.4)); R.add(box(.46, 13.46, .05, 'tr:honey', .012, True).at(4.79, 11.4, 2.36) + box(.46, 13.46, .05, 'tr:honey', .012, True).at(4.79, 11.4, 3.28))
    for y in np.arange(4.9, 18, 2.6): R.add(box(.1, .1, 1.45, 'white', .01).at(5.06, y, .9))
    for k, x in enumerate((4.2, 4.31, 4.42)): R.add(tube([(x, 4.95, .8), (x, 11.4, .8), (x, 17.85, .8)], .014, 6, 'chrome', caps=True))
    for y in np.arange(5.4, 18, 1.75): R.add(beam((4.66, y, .7755), (4.17, y, .7755), .03, .025, 'gun') + beam((4.66, y, .6), (4.3, y, .765), .02, .02, 'gun'))
    for i in range(1, 5): y = BY[i]; R.add(quad4([(4.7, y + 1.2, 1.2), (4.7, y - 1.2, 1.2), (5.0, y - 1.2, 1.57), (5.0, y + 1.2, 1.57)], 'glass:pane', True)); R.add(beam((4.7, y - 1.2, 1.2), (4.7, y + 1.2, 1.2), .016, .016, 'chrome') + cat([beam((5.03, y + s * 1.2, .9), (5.03, y + s * 1.2, 1.6), .025, .025, 'chrome') + beam((5.03, y + s * 1.2, 1.2), (4.7, y + s * 1.2, 1.2), .016, .016, 'chrome') for s in (-1, 1)]) + box(.32, 2.44, .028, 'tr:honey', .008, True).at(5.06, y, 1.6))
    R.add(tub().at(5.02, 5.42, .905, 20)); R.add(tub(.3, .38).at(5.02, 6.2, .905, 70)); R.add(pile(6, .075, .035, 'white', 10, .055).at(4.86, 6.86, .905) + pile(4, .075, .035, 'sky', 10, .055).at(5.08, 6.94, .905) + pile(5, .075, .035, 'white', 10, .055).at(5.26, 6.76, .905))
    for y, L in ((8.8, [(['egg', 'tomato', 'yellow'], 'tomato'), (['soy', 'bean', 'brown'], 'soy'), (['tofu', 'milk', 'chili'], 'chili'), (['veg', 'leafl', 'cabbage'], 'leafd')]), (11.4, [(['lemon', 'yellow', 'custard'], 'yellow'), (['soy', 'brown'], 'broth'), (['leafl', 'veg'], 'leaf')]), (14.0, [(['orange', 'custard', 'curry'], 'curry'), (['honey', 'tan'], 'soy')])):
        for j, (f, b) in enumerate(L): R.add(pan(f, b).at(5.12, y + (j - (len(L) - 1) / 2) * .55, .905, 90))
    R.add(stockpot(.2, .26, 'broth').at(5.1, 12.35, .905) + stockpot(.21, .28, 'curry').at(5.1, 13.05, .905) + stockpot(.2, .26, 'lemon').at(5.1, 15.85, .905) + stockpot(.2, .26, 'olive').at(5.1, 16.35, .905))
    for i in range(8): R.add((lathe([(.028, 0), (.04, .055), (.037, .055), (.034, .045)], 9, 'white') + lathe([(.035, .046), (0, .05)], 9, 'caramel')).at(4.98 + .12 * (i % 2), 16.9 + (i // 2) * .13, .905))
    for y, n in ((8.2, 4), (9.4, 5), (11.0, 4), (13.6, 3), (14.5, 4), (16.9, 3)): R.add(pile(n, .1, .016, pick(['white', 'ice'])).at(5.06, y, 1.63))
    R.add(giant_bowl(.17, .14, 14).at(5.12, 10.3, 1.63)); R.hang(card('pr:tally', .34), 'E', 4.65, 1.2, o5); R.add(card('pr:hot', .2).at(4.72, 13.72, .903, -90, -12))
    R.col(4.17, 4.9, 0, 5.5, 17.9, 1.0); R.col(4.86, KY0, 0, 5.2, KY1, 5); R.col(5.0, KY0, 0, x1, KY0 + .1, 5); R.col(5.0, KY1 - .1, 0, x1, KY1, 5)
    # 厨房里
    st = 'tr:steel'; F = dict(rz=-90)
    R.add(box(1.1, .7, 1.85, st, .015).at(7.62, 5.4, 0, -90) + cat([box(.5, .015, .82, 'steel', .01, True, fm={'k': None}).at(7.27, 5.4 + s * .27, z, -90) for s in (-1, 1) for z in (.12, .98)] + [beam((7.253, 5.4 + s * .06, z), (7.253, 5.4 + s * .06, z + .3), .02, .02, 'gun') for s in (-1, 1) for z in (.35, 1.2)]))
    for i in range(5): R.add(puff(.62, .42, .2, 'cream', 3, 4.).at(7.5, 6.5 + (i % 2) * .5, .17 * (i // 2), 90 + rnd(-8, 8))); 
    R.add(quad(.4, .26, 'pr:bx3').at(7.28, 6.5, .02, -90))
    R.add(box(4.4, .72, .84, st, .012).at(7.62, 9.7, 0, -90)); R.add(cat([box(.05, .04, .05, 'red' if i % 3 == 0 else 'ink', .01, True).at(7.24, 7.8 + i * .42, .68, -90) for i in range(10)]))
    R.add(stockpot(.27, .42).at(7.62, 8.1, .84) + stockpot(.24, .36, 'broth').at(7.62, 8.85, .84)); R.add(lathe([(.1, 0), (.22, .05), (.3, .13), (.32, .13), (.24, .045), (0, .02)], 16, 'gloss', vm='n').at(7.6, 9.75, .87) + beam((7.36, 9.64, .985), (7.02, 9.48, 1.06), .03, .03, 'umber') + scatter(8, .13, .13, .905, .07, ['veg', 'egg', 'orange'], .5).at(7.6, 9.75)); R.add(cat([lathe([(.13, 0), (.13, .03), (.06, .034)], 9, 'ink').at(7.6, y, .84) for y in (9.75, 10.7, 11.4)]) + stockpot(.2, .24).at(7.6, 10.7, .87))
    r = lambda a, b, z: np.array([(7.98 - a, 9.8 - b, z), (7.98, 9.8 - b, z), (7.98, 9.8 + b, z), (7.98 - a, 9.8 + b, z)]); R.add(loft([r(.95, 2.35, 1.9), r(.95, 2.35, 2.02), r(.4, 1.6, 2.5), r(.4, 1.6, 2.95)], st)); R.add(cat([box(.8, .3, .02, 'lamp:bulb', .004, True).at(7.45, y, 1.885).tag(rnd()) for y in (8.7, 10.9)])); q4 = lambda t, y: (7.03 + .55 * t - .0026, y, 2.02 + .48 * t + .003); R.add(cat([quad4([q4(.14, y + .5), q4(.14, y - .5), q4(.9, y - .42), q4(.9, y + .42)], 'tr:corr') for y in (8.24, 9.28, 10.32, 11.36)]))
    R.add(box(2.9, .7, .8, 'white', .012).at(7.62, 13.6, 0, -90) + box(3.0, .76, .05, st, .01, True).at(7.6, 13.6, .8, -90)); R.add(box(.5, .34, .03, 'tr:oak', .008).at(7.55, 13.1, .85, -84) + puff(.24, .24, .2, 'cabbage', 3, 2.2, .1).at(7.5, 13.0, .878) + box(.05, .24, .008, 'steel', .002).at(7.5, 13.38, .885, 30) + cat([lump(.1, m, 1).at(7.65 + rnd(-.1, .1), 13.9 + i * .13, .85) for i, m in enumerate(('tomato', 'tomato', 'orange', 'egg', 'leafl'))]))
    for y, h in ((12.5, .5),): R.add(tube([(7.9, 12.2, 1.75), (7.9, 15.1, 1.75)], .012, 5, 'chrome') + cat([beam((8, y_, 1.75), (7.9, y_, 1.75), .02, .02, 'gun') for y_ in (12.3, 15.0)])); R.add(cat([beam((7.9, 12.4 + i * .36, 1.75), (7.9, 12.4 + i * .36, 1.42), .014, .014, 'steel') + (ball(.05, 'steel', 7, 4).at(7.9, 12.4 + i * .36, 1.39) if i % 2 else box(.02, .09, .12, 'steel', 0, True).at(7.9, 12.4 + i * .36, 1.31)) for i in range(8)]))
    R.add(box(2.6, .3, .03, st, .006, True).at(7.85, 13.6, 2.05, -90) + cat([lathe([(.066, 0), (.07, .15), (.05, .19), (0, .2)], 7, m).at(7.84, 12.6 + i * .3, 2.08) for i, m in enumerate(('chili', 'soy', 'honey', 'leafd', 'white', 'amber', 'red'))])); R.add(box(1.25, .72, 1.95, 'steel', .02).at(7.62, 16.5, 0, -90) + cat([box(.58, .02, .88, 'silver', .01, True, fm={'k': None}).at(7.25, 16.5 + s * .3, z, -90) for s in (-1, 1) for z in (.1, 1.02)] + [beam((7.23, 16.5 + s * .05, z), (7.23, 16.5 + s * .05, z + .35), .025, .025, 'chrome') for s in (-1, 1) for z in (.4, 1.1)])); R.hang(framed('pr:grade', .3, fr='white', bw=.015, th=.015), 'E', 17.6, 1.6)
    # ---- 售票机、托盘、样品柜 ----
    on = y1 - KY0
    for x in (6.5, 7.42): R.put(ticket_machine(), x, KY0 - .27, 0, col=(.84, .56, 1.9))
    R.hang(card('pr:queue', .86, th=.012, edge='white'), 'N', 6.96, 2.12, on); R.add(box(1.0, .46, .84, 'tr:honey', .012).at(5.55, 4.13) + box(1.06, .5, .035, 'white', .01, True).at(5.55, 4.12, .84)); R.foot(5.05, 3.9, 6.05, 4.4); R.col(5.0, 3.85, 0, 6.08, 4.4, 1.1)
    for j, x in enumerate((5.3, 5.78)):
        for i in range(12 - 4 * j): R.add(tray(['claude', 'azure', 'leafd'][(i + j) % 3]).at(x + rnd(-.006, .006), 4.2, .876 + i * .0152, rnd(-2, 2)))
    R.add(cat([box(.11, .14, .16, 'steel', .008).at(5.2 + i * .13, 3.97, .876) + cat([beam((5.2 + i * .13 + rnd(-.03, .03), 3.97 + rnd(-.03, .03), .95), (5.2 + i * .13 + rnd(-.04, .04), 3.97 + rnd(-.04, .04), 1.12), .009, .009, m) for _ in range(4)]) for i, m in enumerate(('umber', 'umber', 'steel', 'red'))]))
    R.add(box(2.5, .56, .74, 'tr:honey', .015).at(7.71, 1.95, 0, -90) + cat([quad(1.12, .5, 'tr:whitew').at(7.427, 1.95 + s * .6, .12, -90) for s in (-1, 1)]) + box(2.54, .6, .04, 'white', .01, True).at(7.7, 1.95, .74, -90) + box(2.54, .6, .05, 'tr:honey', .012, True).at(7.7, 1.95, 1.62, -90) + cat([beam((x, y, .78), (x, y, 1.62), .025, .025, 'tr:honey') for x in (7.42, 7.97) for y in (.71, 3.19)]) + quad(2.44, .84, 'glass:pane').at(7.42, 1.95, .78, -90) + box(2.5, .28, .012, 'ice', 0, True).at(7.83, 1.95, 1.2, -90) + box(2.4, .05, .02, 'lamp:bulb', .005, True).at(7.5, 1.95, 1.6, -90).tag(rnd())); R.foot(7.42, .7, 8, 3.2); R.col(7.4, .68, 0, 8, 3.22, 1.7)
    for i, (k, m) in enumerate((('set', 0), ('curry', 0), ('noodle', 0), ('rice', 0), ('curry', 0), ('noodle', 0))): R.add(meal(k, pick(['claude', 'honey'])).at(7.62 if i % 2 == 0 else 7.6, .98 + i * .39, .785, -90))
    for i in range(6): y = .95 + i * .4; R.add((bowl(.06, .05, pick(['white', 'red', 'mint', 'azure']), pick(['broth', 'rice', 'olive', 'lemon']), .2) if i % 3 else dish(.09) + scatter(6, .05, .05, .012, .035, ['veg', 'egg', 'tomato'], .7, .01)).at(7.84, y, 1.215)); R.add(box(.09, .004, .035, 'lemon', 0, True).at(7.7, y, 1.215, -90))
    R.hang(framed('pr:p_week', .95, fr='white', bw=.02, th=.02), 'E', 1.35, 1.86); R.hang(card('pr:p_fish', .5), 'E', 2.45, 1.8); R.lamp(7.2, 2, 1.6, '#FFE9C4', 2.5)
    # ---- 南墙：洗手池、公告板 ----
    R.hang(cat([quad(3.9, .75, 'tr:tile').at(0, -.012, .8), box(3.94, .03, .03, 'white', .006, True).at(0, -.015, 1.55), box(3.8, .52, .1, 'white', .015, True).at(0, -.27, .72), loft([ring3(rrect(3.7, .44, .06, 1), .825), ring3(rrect(3.5, .36, .06, 1), .8), ring3(rrect(3.3, .28, .06, 1), .735)], 'tr:steel', False, True).at(0, -.28), box(3.82, .05, .035, 'steel', .01, True).at(0, -.52, .81), box(3.82, .05, .035, 'steel', .01, True).at(0, -.03, .81)] + [box(.05, .42, .74, 'white', .01).at(x, -.26) for x in (-1.75, 0, 1.75)] + [tube(curve([(x, 0, 1.0), (x, -.1, 1.06), (x, -.2, 1.04), (x, -.22, .97)], 2), .014, 5, 'chrome') + box(.05, .03, .02, 'chrome', .004, True).at(x, -.08, 1.062) for x in (-1.35, -.45, .45, 1.35)] + [lathe([(.03, 0), (.034, .02), (.034, .1), (.012, .125), (.012, .15), (0, .15)], 8, m).at(x, -.07, .845) for x, m in ((-.9, 'green'), (.0, 'sakura'), (.9, 'green'))]), 'S', -5.3)
    for x in (-6.35, -5.3, -4.25): R.hang(box(.86, .03, .72, 'white', .012, True, fm={'k': None}).at(0, -.015) + quad(.78, .64, 'mirror').at(0, -.033, .04), 'S', x, 1.66)
    R.hang(card('pr:p_wash', 1.25), 'S', -5.3, 2.5); R.foot(-7.2, .12, -3.4, .65); R.col(-7.25, .12, 0, -3.35, .7, 1.1); R.hang(box(.3, .12, .24, 'steel', .012, True).at(0, -.06) + quad(.16, .05, 'white').at(0, -.1, -.05), 'S', -3.05, 1.35)
    R.put(bucket(.15, .5, 'navy', fill='ink') + cat([tube([(.0, 0, .1), (.03 * c, .03 * s, .82), (.05 * c, .05 * s, .92), (.09 * c, .09 * s, .9)], [.03, .012, .009, .009], 6, m).at(.05 * c, .05 * s, .1) for c, s, m in ((1, .2, 'ice'), (-.6, .8, 'sky'), (-.3, -1, 'yellow'))]), -2.85, .42, col=(.36, .36, .6))
    bd = 5.45; R.hang(bulletin(2.9, 1.25, 'tan'), 'S', bd, 1.0)
    for x, z, n, w, q in ((-1.08, .08, 'p_welcome', .72, -1), (-.28, .12, 'p_tail', .74, 1.5), (.48, .62, 'p_lost', .62, -2), (.5, .08, 'say', .36, 2), (1.1, .1, 'p_fish', .0, 0)):
        if w: s = card('pr:' + n, w, th=.004).at(ry=q); R.hang(s, 'S', bd - x, 1.0 + z, .011); hh = w * aspect('pr:' + n); R.hang(cat([ball(.012, 'red', 5, 3).at(s_ * w * .42, -.008, hh - .04) for s_ in (-1, 1)]), 'S', bd - x, 1.0 + z, .011)
    R.hang(card('pr:p_wash', .5).at(ry=1), 'S', bd - 1.12, 1.62, .011); R.hang(card('pr:t_save', .4).at(ry=-3), 'S', bd - 1.12, 1.2, .011)
    R.put(bench(1.8, .44, 'azure'), 5.45, .5, 90, col=(.36, 1.84, .46)); R.add(box(.44, .34, .3, 'tan', .01, fm={'f': 'pr:p_lost'}).at(6.75, .42, 0, 180) + cat([beam((6.7 + i * .06, .42, .2), (6.62 + i * .1, .36, .75), .03, .03, m) for i, m in enumerate(('ice', 'navy'))])); R.foot(6.5, .2, 7, .6); R.col(6.5, .12, 0, 7, .62, .6)
    # 门口小黑板
    R.put(cat([(box(.62, .03, .95, 'tr:honey', .008, fm={'f': 'pr:today' if s < 0 else 'slate'}).at(0, 0, 0)).at(0, s * .2, 0, 0, s * -12) for s in (-1, 1)]), 1.95, 2.7, -18, col=(.66, .56, .95)); R.add(box(1.9, 1.15, .014, 'slate', .006).at(0, .95) + box(1.74, 1.0, .017, 'mid', .004).at(0, .95))
    # ---- 桌椅和饭 ----
    plan = {(0, 0): [(-1, -.8, 'curry'), (1, .3, 'set')], (0, 1): [(-1, .1, 'done')], (0, 2): [(1, -.7, 'noodle'), (-1, -.7, 'set')], (1, 0): [(1, -.75, 'set')], (1, 1): [(-1, -.2, 'noodle'), (1, -.2, 'curry'), (1, .75, 'set')], (1, 2): [(1, .5, 'done')], (1, 3): [(-1, -.8, 'curry'), (1, -.3, 'set')], (2, 0): [(-1, .4, 'done')], (2, 2): [(-1, -.8, 'noodle'), (1, 0, 'curry')], (2, 3): [(1, .6, 'done')]}
    for i, cx in enumerate(CX):
        for j, cy in enumerate(CY):
            R.add(long_table(top='tr:oak').at(cx, cy)); R.foot(cx - .36, cy - 1.2, cx + .36, cy + 1.2); R.colr(cx, cy, 1.66, 2.62, .74)
            for s in (-1, 1): m = ['azure', 'leaf', 'coral'][i] if (i + j + (s > 0)) % 2 else 'tr:oak'; q = rnd(-1.5, 1.5) if (i, j) != (0, 3) else 0; R.add(bench(2.4, .44, m).at(cx + s * .66 + rnd(0, .02) * s, cy + rnd(-.03, .03), 0, q)); R.foot(cx + s * .66 - .14, cy - 1.15, cx + s * .66 + .14, cy + 1.15)
            for s, dy, k in plan.get((i, j), []): R.add(meal(k).at(cx + s * .21, cy + dy, .72, 90 * s + rnd(-6, 6)))
            if (i, j) != (0, 3): R.add(condiments(i + j).at(cx, cy + (.02 if (i + j) % 2 else -.1), .72, rnd(-10, 10) + 90)); R.add(card('pr:t_save', .13, th=.01).at(cx + .02, cy + .27, .72, 90 if j % 2 else -90) + card('pr:t_save', .13, th=.01).at(cx - .0, cy + .27, .72, -90 if j % 2 else 90))
    R.add(bag('navy').at(1.6 - .7, 6.2 - .7, .44, 80) + bag('leafd', .36).at(-1.6 + .66, 13.4 - .5, .44, -95) + bag('claude', .34).at(-4.8 + .64, 9.8 + .7, .44, 88)); R.add(book(m='amber').at(-4.62, 9.9, .72, 20) + book(.14, .2, .02, 'purple').at(-4.62, 9.9, .742, -8) + paper().at(-4.98, 10.4, .72, 80) + beam((-4.95, 10.3, .73), (-4.88, 10.44, .73), .008, .008, 'red') + cup(.036, .09, 'white', 9, 'umber').at(-4.6, 10.3, .72) + book(m='azure').at(1.8, 9.2, .72, 100) + cup().at(1.4, 9.0, .72) + cup().at(-1.4, 17.6, .72))
    # DeepSeek 的位子：窗边最靠里的一桌
    dx, dy = CX[0], CY[3]; R.add(box(.44, .62, .006, 'sea', .002).at(dx - .18, dy + .35, .72) + box(.4, .58, .008, 'azure', .002).at(dx - .18, dy + .35, .72)); R.add(giant_bowl().at(dx - .16, dy + .35, .727, 200)); R.add(paddle(.3).at(dx - .1, dy + .28, 1.08, -60, -28)); R.add(pile(5, .085, .036, 'white', 12, .06).at(dx - .12, dy + .92, .72)); R.add(sticks(.24, 'red').at(dx - .3, dy + .02, .73, 80)); R.add(cushion(.36, 'sea', .09).at(dx - .67, dy + .35, .435, 4)); R.add(card('pr:t_deep', .21, th=.012).at(dx + .07, dy + .35, .72, 90, -8) + card('pr:t_deep', .21, th=.012).at(dx + .1, dy + .35, .72, -90, -8))
    R.add(tray('leafd').at(dx + .21, dy + .35, .72, 90) + bowl(.07, .06).at(dx + .2, dy + .24, .73) + dish(.1, 'ice').at(dx + .2, dy + .46, .73) + scatter(5, .05, .05, .742, .045, ['fish', 'white', 'fish'], .35, .01).at(dx + .2, dy + .46) + sticks().at(dx + .32, dy + .35, .73, 90) + card('pr:t_fish', .15, th=.01).at(dx + .06, dy + .72, .72, 80) + cushion(.36, 'green', .08).at(dx + .67, dy + .35, .435, -5))
    # ---- 窗边吧台 ----
    ys = (4.7, 20.0); L = ys[1] - ys[0]; ym = sum(ys) / 2; R.add(prism(rrect(.52, L, .05, 2), .05, 'tr:oak', .012, True).at(-7.6, ym, 1.0)); R.col(-8, ys[0], 0, -7.32, ys[1], 1.06)
    for y in np.arange(ys[0] + .3, ys[1], 2.12): R.add(beam((-7.45, y, 0), (-7.45, y, 1.0), .045, .045, 'slate') + beam((-7.85, y, .96), (-7.36, y, .96), .05, .05, 'slate') + box(.16, .16, .015, 'slate', .004).at(-7.45, y))
    R.add(tube([(-7.42, ys[0] + .3, .24), (-7.42, ys[1] - .3, .24)], .014, 5, 'steel'))
    for i in range(10): y = 5.4 + i * 1.53; m = ['sky', 'sakura', 'amber', 'sky', 'mint'][i % 5]; dxs = rnd(-.04, .1); R.put(stool(.17, .7, m), -6.98 + dxs, y + rnd(-.05, .05), rnd(0, 90), foot=False); R.colr(-6.98 + dxs, y, .34, .34, .7)
    R.add(plant_blade(.5, 7, .08, 'white', .14).at(-7.72, 7.5, 1.05) + plant_leafy(.42, 9, .2, .09, r=.07, pm='sakura', ph=.12).at(-7.7, 13.1, 1.05) + plant_blade(.44, 6, .075, 'sky', .13).at(-7.72, 18.6, 1.05)); R.add(cup(.036, .09, 'white', 9, 'umber').at(-7.5, 5.6, 1.05) + book(m='coral').at(-7.5, 9.6, 1.05, 85) + book(.14, .2, .018, 'mint').at(-7.5, 9.6, 1.072, 100) + meal('curry').at(-7.56, 11.0, 1.05, 90) + cup().at(-7.5, 15.3, 1.05)); R.hang(card('pr:terrace', .34), 'W', 16.12 + .0, 1.55, .131)
    # ---- 小卖部 ----
    kx = -5.85; R.add(box(3.5, .55, .92, 'white', .015).at(kx, 21.55) + box(3.62, .64, .045, 'tr:oak', .012, True).at(kx, 21.55, .92) + cat([quad(.25, .72, 'red').at(kx - 1.62 + i * .5, 21.272, .12) for i in range(7)] + [box(3.52, .57, .1, 'red', .01).at(kx, 21.55)])); R.foot(-7.6, 21.28, -4.1, 21.83)
    for x in (kx - 1.68, kx + 1.68): R.add(box(.07, .07, 1.96, 'white', .01).at(x, 21.78, .96))
    R.add(awning(3.9).at(kx, 21.76, 2.48)); R.add(box(3.9, .08, .06, 'red', .01, True).at(kx, 21.78, 2.89) + cat([beam((kx + s * 1.68, 21.76, 2.42), (kx + s * 1.68, 20.76, 2.47), .025, .025, 'white') for s in (-1, 1)])); hs = 2.7 * aspect('sg:kiosk'); R.add(box(2.8, .12, hs + .1, 'red', .015, True).at(kx, 21.78, 2.945) + quad(2.7, hs, 'sg:kiosk').at(kx, 21.716, 2.995).tag(rnd())); R.lamp(kx, 21.2, 2.4, '#FFDFA8', 4)
    for j in range(3):  # 台面上的阶梯零食架
        z, y = .965 + j * .13, 21.42 + j * .13; R.add(box(1.8, .13, .13 * (j + 1), 'tr:honey', .004).at(kx - .6, y, .965)); 
        for i in range(12): R.add(box(.12, .04, .17, pick(['white', 'cream', 'sakura', 'sky']), 0, fm={'f': f'pr:sn{(i * 3 + j) % 8 + 1}', 'k': None}, hl=False).at(kx - .6 - .8 + i * .146, y, .965 + .13 * (j + 1), rnd(-3, 3), 6))
    R.add(quad(1.8, .05, 'pr:price').at(kx - .6, 21.352, 1.03)); R.add(box(.36, .34, .16, 'fog', .015).at(kx + .85, 21.58, .965) + box(.3, .05, .2, 'dark', .01, True).at(kx + .85, 21.68, 1.115, 0, 14) + cat([box(.03, .03, .012, 'white', .003).at(kx + .74 + .05 * (i % 4), 21.46 + .05 * (i // 4), 1.125) for i in range(12)])); R.add(lathe([(.09, 0), (.1, .02), (.1, .2), (.06, .24)], 10, 'glass:ice').at(kx + 1.35, 21.5, .965) + scatter(16, .07, .07, .97, .045, ['red', 'yellow', 'green', 'azure', 'pink'], 1, .06).at(kx + 1.35, 21.5) + cyl(.07, .03, 'red', 10).at(kx + 1.35, 21.5, 1.2))
    sh, zs = shelf_unit(2.3, .36, 2.1, 5); R.add(sh.at(-6.7, 23.93))
    for j, z in enumerate(zs):
        for i in range(9 if j < 4 else 4):
            x = -6.7 - .98 + i * .245
            if j in (1, 2, 3): R.add(box(.2, .1, .27, pick(['white', 'cream', 'sakura', 'sky']), 0, fm={'f': f'pr:sn{(i * 5 + j) % 8 + 1}', 'k': None}, hl=False).at(x, 23.84, z, rnd(-3, 3)))
            elif j == 0 and i < 4: R.add(carton(f'pr:bx{i % 3 + 1}', .5, .3, .32).at(-6.7 - .84 + i * .56, 23.92, z))
            elif j == 4: R.add(carton(f'pr:bx{(i + 1) % 3 + 1}', .48, .28, .24).at(-6.7 - .84 + i * .56, 23.92, z))
    R.add(fridge().at(-4.85, 23.78)); R.foot(-7.9, 23.7, -4.3, 24.1); R.add(box(1.15, .62, .8, 'white', .03).at(-3.45, 21.62) + cat([box(1.2, .09, .07, 'azure', .02, True).at(-3.45, 21.62 + s * .285, .8) for s in (-1, 1)] + [box(.11, .49, .068, 'azure', .02, True).at(-3.45 + s * .545, 21.62, .8) for s in (-1, 1)]) + quad(.9, .4, 'pr:bx1').at(-3.45, 21.305, .22) + quad4([(-3.95, 21.38, .875), (-2.95, 21.38, .875), (-2.95, 21.86, .875), (-3.95, 21.86, .875)], 'glass:pane') + scatter(14, .4, .15, .79, .1, ['sakura', 'mint', 'yellow', 'white', 'coral'], .4).at(-3.45, 21.62)); R.foot(-4.03, 21.3, -2.87, 21.94)
    R.col(-8, 21.22, 0, -2.84, 21.98, 3); R.col(-8, 23.3, 0, -2.84, 24.12, 3); R.col(-3.3, 21.9, 0, -2.84, 23.4, 3); R.add(box(.06, 1.9, 1.5, 'tr:honey', .01).at(-3.05, 23.1) + quad(1.7, 1.2, 'tr:whitew').at(-3.018, 23.1, .15, 90)); R.hang(card('pr:p_week', .8), 'N', -3.72 + .0, 1.2)
    # ---- 北墙：标语、稻田 ----
    mx = 1.55; R.hang(framed('pr:mural', 8.2, fr='tr:honey', bw=.06, th=.05), 'N', mx, 1.5); hm = 8.2 * aspect('pr:mural'); R.hang(text3d('一粒米也不要浪费', .74, .07, 'crimson', res=1, sp=1.16).at(0, -.03), 'N', mx, 1.5 + hm * .42, .02)
    for i in range(7): R.hang(box(.1, .16, .12, 'slate', .01, True).at(0, -.08) + lathe([(.07, 0), (.055, .1), (.03, .13)], 8, 'slate').at(0, -.2, -.09, 0, -24) + lathe([(.0, .02), (.062, .02)][::-1], 8, 'lamp:bulb').at(0, -.2, -.09, 0, -24).tag(.3), 'N', mx - 3.6 + i * 1.2, 1.5 + hm + .28)
    R.hang(prism(rrect(6.6, .5, .06, 2), .08, 'leaf', .02, True).at(0, -.27, .36) + cat([box(.5, .42, .36, 'tr:honey', .01).at(x, -.25) for x in (-2.9, -1, 1, 2.9)]) + cat([puff(1.5, .14, .4, 'leafd', 3, 4.5).at(-2.4 + i * 1.6, -.1, .46, 0, -8) for i in range(4)]), 'N', 1.2); R.foot(-2.1, 23.6, 4.5, 24.1); R.col(-2.15, 23.55, 0, 4.55, 24.12, .5)
    for tx, ty in ((.0, 22.1), (3.0, 22.1)):
        R.add(prism(circ(.52, 22), .035, 'tr:oak', .01, True).at(tx, ty, .69) + lathe([(.26, 0), (.26, .015), (.05, .05), (.035, .1), (.035, .66), (.12, .69)], 12, 'slate').at(tx, ty)); R.foot(tx - .3, ty - .3, tx + .3, ty + .3); R.colr(tx, ty, .95, .95, .74)
        for a, m in ((210, 'sakura'), (330, 'sky'), (90, 'mint')): q = math.radians(a); R.put(stool(.17, .44, m), tx + .78 * math.cos(q), ty + .78 * math.sin(q), a); R.colr(tx + .78 * math.cos(q), ty + .78 * math.sin(q), .36, .36, .46)
    R.add(cup(.036, .09, 'coral', 9, 'milk').at(.15, 22.2, .725) + lathe([(.028, 0), (.04, .055), (.037, .055), (0, .06)], 9, 'custard').at(-.12, 22.0, .725) + book(m='green').at(3.1, 22.2, .725, 30) + plant_leafy(.34, 8, .16, .08, r=.06, pm='white', ph=.1).at(2.9, 21.95, .725)); R.put(tree_indoor(3.3), 5.55, 23.1, col=(.75, .75, 1.2))
    # ---- 收餐台、光盘榜 ----
    R.add(box(3.3, .74, .84, 'white', .012).at(7.63, 20.55, 0, -90) + box(3.36, .8, .045, st, .012, True).at(7.6, 20.55, .84, -90) + box(3.3, .02, .1, 'leafd', .004, True, fm={'k': None}).at(7.25, 20.55, .62, -90) + box(3.0, .42, .03, 'gun', .006).at(7.55, 20.55, .885, -90) + cat([beam((7.35, 19.12 + i * .15, .918), (7.75, 19.12 + i * .15, .918), .03, .012, 'dark') for i in range(20)])); R.foot(7.25, 18.9, 8, 22.2); R.col(7.2, 18.85, 0, 8, 22.25, 1.3)
    R.hang(box(3.3, .1, .06, st, .01, True).at(0, -.05, .66) + quad(3.2, .64, 'dark').at(0, -.004, .02) + cat([quad(.204, .6, 'slate' if i % 2 else 'gun').at(0, 0, -.6).at(-1.5 + i * .2, -.02 - .012 * (i % 2), .665, 0, rnd(-1.4, 1.4)) for i in range(16)]), 'E', 20.55, .92)
    for y, k in ((19.5, 'done'), (20.4, 'done'), (21.5, 'done')): R.add(meal(k).at(7.55, y, .925, -90 + rnd(-5, 5)))
    R.add(pile(9, .1, .016).at(7.6, 20.95, .92) + pile(6, .065, .032, 'white', 9, .05).at(7.6, 19.95, .92)); R.hang(card('pr:ret', 2.7, th=.03, edge='leafd'), 'E', 20.55, 1.78)
    for y, m, f in ((22.62, 'amber', 'tan'), (23.1, 'sky', 'ice'), (23.58, 'sakura', None)): R.put(bucket(.2, .55, m, fill=f), 7.68, y); 
    R.col(7.42, 22.38, 0, 8, 23.84, .6); R.hang(framed('pr:p_rank', 1.05, fr='tr:honey', bw=.02), 'E', 23.1, 1.42); R.hang(card('pr:scale', .3, th=.03, edge='silver'), 'E', 22.55, 1.0)
    R.hang(box(1.42, .06, .84, 'ink', .015, True, fm={'k': None}).at(0, -.05) + quad(1.34, 1.34 * aspect('sg:tv'), 'sg:tv').at(0, -.083, .045).tag(rnd()) + box(.3, .05, .3, 'slate', .01, True).at(0, -.02, .25), 'S', 6.5, 1.95, KY1 - y0); add_clock(R, 'E', 23.1, 2.75, .24, '_2')
    # ---- 墙上部 ----
    for sd, a, b in (('S', x0, -.4), ('S', .4, x1), ('N', x0, -2.75), ('N', 5.85, x1), ('E', KY1, y1), ('E', y0, KY0)): R.strip(sd, a, b, 3.06, (.03, .055), 'tr:honey')
    for a, b in ((-7.95, -2.7), (-2.7, 2.7), (2.7, 7.95)): R.add(bunting((a, y0 + .06, 4.2), (b, y0 + .06, 4.2), .34, 13, ms=('sakura', 'sky', 'white', 'lemon', 'mint')))
    for a in (-7.95, -2.7, 2.7, 7.95): R.add(box(.03, .07, .03, 'brass', 0, True).at(a, y0 + .035, 4.185))
    w = R.wall_at('E', 0, 0, o5); R.add(text3d('潜川学园食堂', .62, .06, 'white', res=1, sp=1.18).at(4.975, 9.2, 3.78, -90)); clk = clock_face(.36); R.add(clk.at(5.0, 15.6, 4.12, -90))
    for n, L, wd, yy, sec, a0 in (('ClockHour', .18, .026, -.042, 43200, 110), ('ClockMin', .28, .018, -.05, 3600, 270)): R.mover(n, clock_hand(L, wd, 'navy', yy).at(ry=a0), (5.0, 15.6, 4.12), 'turn', (-1, 0, 0), 360, sec, 'loop', rz=-90)
    for y in (5.2, 17.7): R.add(speaker_box(.24, .36, .2, 'white').at(5.0, y, 4.3, -90))
    for a, sd, off in ((4.2, 'S', 0), (-2.9, 'N', 0)): R.hang(socket(), sd, a, .3, off)
    R.hang(switch(3), 'S', 2.62, 1.2); R.hang(extinguisher(), 'N', 6.6, 0, .1); R.foot(6.5, 23.9, 6.7, 24.1); R.put(plant_leafy(1.5, 15, .52, .21, r=.2, pm='white', ph=.36), -7.35, 3.55, col=(.5, .5, 1)); R.put(plant_leafy(1.2, 12, .44, .18, r=.17, pm='azure', ph=.3), 7.55, 3.62, col=(.42, .42, .9))
    R.add(petals([(-.9, .9), (-.4, 1.6), (.7, 1.3), (-1.6, 1.1), (.3, 2.4), (-2.4, 1.6), (1.3, .7), (-.2, 3.1)])); R.add(petals([(-5.1, 17.9), (-6.2, 12.2), (-6.0, 8.7), (-6.3, 15.0)]))
    # ---- 地面 ----
    lines = rects(-6.0, 4.5, 2.76, 18.7, .07); zones = [(rect(x0, y0, x1, y1), 'tile'), (rect(-6.0, 4.5, 2.76, 18.7), 'oak')] + [(p, 'azure') for p in lines] + [(rect(3.02, 5.3, 3.09, 17.9), 'sky'), (rect(3.2, 4.72, 4.08, 5.013), 'pr:queue')]
    R.floor(zones, rot=('oak',), grid=2.4)
    # ---- 热气 ----
    for n, x, y, z, k in (('Steam_Rice1', 5.02, 5.42, 1.42, 1.), ('Steam_Rice2', 5.02, 6.2, 1.4, .9), ('Steam_Soup', 5.1, 15.85, 1.14, .6), ('Steam_Pot', 7.62, 8.85, 1.18, .8), ('Steam_Bowl', dx - .16, dy + .35, 1.12, .62)): R.mover(n, steam(k), (x, y, z), 'turn', (0, 1, 0), 360, round(5.5 + rnd(0, 2), 1), 'loop')
    # ---- 布局 ----
    R.shell(2.1, 2.3); J = R.J; J['spawns'] = [dict(id='entry', pos=[0, 0, 1.2], yaw=0), dict(id='rice', pos=[3.6, 0, 6.9], yaw=90)]; J['doors'] = [dict(id='canteen', name='食堂', pos=[0, 0, 0], yaw=180, width=2.0)]
    for i, (sid, nm) in enumerate((('win_rice', '米饭窗口'), ('win_dish', '家常菜窗口'), ('win_noodle', '面和粥窗口'), ('win_curry', '咖喱窗口'), ('win_soup', '汤和甜品窗口'))): R.spot('shop', sid, nm, 3.7, BY[i] - (.5 if i == 0 else 0), 90, text='白米饭 300 token，每人每天 3 份。' if i == 0 else '菜单灯箱上写着今天的菜和价钱。'); R.stand(6.25, BY[i], 270, 'work', 'staff') if i in (0, 2, 4) else None
    R.spot('talk', 'talk_aunt', '打饭阿姨', 3.7, 6.75, 90, text='「两勺够不够？……再来一勺吧，别说出去。」'); R.spot('shop', 'kiosk', '小卖部', kx, 20.75, 0, text='辣条、汽水、薄荷糖。课间十分钟也来得及。'); R.stand(kx + .2, 22.6, 180, 'work', 'staff')
    R.spot('sit', 'sit_deepseek', 'DeepSeek 的固定座位', dx - .67, dy + .35, 90, .52, '饭碗比脸大，碗上画着鲸鱼。立牌写着「不接受反驳」。'); R.spot('sit', 'sit_fish', '鱼片的位子', dx + .67, dy + .35, 270, .51, '她对面的坐垫是绿色的，立牌写着「（可以坐）」。'); R.spot('sit', 'sit_window', '窗边吧台', -6.98, 9.6, 270, .7, '樱花正对着窗。有人把看到一半的书留在这里占座。'); R.spot('sit', 'sit_hall', '长桌空位', 1.6 - .66, 13.4 + .6, 90, .44, '桌子擦得很亮，调料瓶按高矮排好。')
    R.spot('look', 'look_ticket', '自动售票机', 6.5, 3.25, 0, text='贴着手写的纸条：3 号键按不动，用力按 3 下。'); R.spot('look', 'look_sample', '样品柜', 6.85, 1.95, 90, text='蜡做的咖喱饭，比真的还亮。'); R.spot('look', 'look_slogan', '一粒米也不要浪费', 1.5, 20.6, 0, text='稻田里有三粒米在笑，云里藏着一头鲸鱼。'); R.spot('look', 'look_rank', '本周光盘榜', 6.85, 23.1, 90, text='第一名：2年C班 DeepSeek，21 碗。「不是比赛，慢慢吃。」'); R.spot('look', 'look_return', '收餐台', 6.7, 20.5, 90, text='秤上写着：今天的剩饭 0.4 千克。'); R.spot('look', 'look_tail', '学生会的提示', bd, 1.55, 180, text='「吃饭的时候，请不要围观同学的尾巴。」落款是会长 ChatGPT。'); R.spot('look', 'look_wash', '洗手池', -5.3, 1.25, 180, text='「搓够二十秒，约等于思考一次。」'); R.spot('look', 'look_tally', '窗口边的字条', 3.68, 4.55, 90, text='「D 同学：3 份，再加一勺。不算在份数里。别说出去。——阿姨」'); R.spot('look', 'look_tv', '电视', 6.2, 19.6, 180, text='镜原市晴，19 度。滚动字幕：每天凌晨 3:00 全城网络例行维护。'); R.spot('photo', 'photo_window', '窗外的樱花', -6.05, 12.0, 270, text='整面玻璃墙，正好把花框进去。')
    for x, y, yaw, p in ((3.7, 8.2, 90, 'queue'), (3.62, 9.6, 60, 'queue'), (6.4, 3.1, 0, 'phone'), (-3.2, 3.6, 90, 'chat'), (-2.3, 3.7, 270, 'chat'), (-.2, 19.7, 20, 'stand'), (6.5, 21.4, 90, 'stand'), (-6.3, 20.5, 40, 'chat')): R.stand(x, y, yaw, p)
    for x, y, yaw in ((-1.6 + .66, 5.45, 270), (-1.6 - .66, 6.9, 90), (-1.6 - .66, 9.6, 90), (-1.6 + .66, 9.6, 270), (1.6 - .66, 6.6, 90), (-4.8 + .66, 12.7, 270), (-4.8 - .66, 12.7, 90), (-1.6 - .66, 16.2, 90), (1.6 + .66, 13.4, 270)): R.stand(x, y, yaw, 'sit', 'student', .44)
    N = [(0, .6), (0, 3.4), (-3.2, 3.6), (-6.2, 3.8), (3.5, 3.6), (0, 8.0), (-3.2, 8.0), (-6.2, 8.0), (3.6, 8.0), (0, 11.6), (-3.2, 11.6), (-6.2, 11.6), (3.6, 11.6), (0, 15.2), (-3.2, 15.2), (-6.2, 15.2), (3.6, 15.2), (0, 19.8), (-3.2, 19.8), (-6.2, 19.8), (3.6, 19.8), (6.2, 19.8), (6.3, 2.6), (5.6, 21.6)]
    E = [(0, 1, 2), (1, 2, 1.6), (2, 3, 1.4), (1, 4, 1.6), (4, 22, 1.4)] + [(a, a + 4, 1.2) for a in (5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16)] + [(1, 5, 1.4), (2, 6, 1.2), (3, 7, 1.0), (4, 8, 1.2)] + [(a, b, .9) for r0 in (5, 9, 13) for a, b in ((r0, r0 + 1), (r0 + 1, r0 + 2), (r0, r0 + 3))] + [(17, 18, 1.6), (18, 19, 1.6), (17, 20, 1.6), (20, 21, 1.6), (21, 23, 1.2)]
    J['walk'] = dict(nodes=[K.upos(*n) for n in N], edges=[list(e) for e in E]); J['sounds'] = [dict(kind='indoor', pos=[0, 1.5, 12], radius=14)]; J['areas'] = [dict(name='打饭窗口', center=[3.4, 11.4], size=[2, 13.4]), dict(name='用餐区', center=[-1.7, 11.6], size=[8.8, 14.2]), dict(name='小卖部', center=[kx, 22.6], size=[4.2, 3]), dict(name='收餐台', center=[6.4, 21.2], size=[3.2, 5.4])]
    return R
