"""体育馆 gym：22 米宽、32 米深、净高 9 米。进门是球场，尽头的舞台挂着「共生计划 第一期」，三面是二层看台。"""
from props import *
from props import _face
import kit as K
from kit import shafts, Room, quad4, rects, rect, vista

F2, SL, SY, SH = 3.3, .28, 26.8, 1.0      # 看台面高、楼板厚、台口墙的位置、舞台高
BEAMS = 'V_0_1'                            # 高窗的光束单独一个对象，夜里可以藏掉

def ring_poly(r, n=28, c=(0, 0), a0=0, a1=360): a = np.radians(np.linspace(a0, a1, n + (a1 - a0 < 359))[:None]); a = a[:-1] if a1 - a0 >= 359.9 and len(a) == n + 1 else a; return [(c[0] + r * math.cos(q), c[1] + r * math.sin(q)) for q in (a if a1 - a0 < 359.9 else np.arange(n) * math.tau / n)]
def sphere(r, kind): return ball(r, 'pr:' + kind, 10, 6)
def hoop(arm='gun'):
    """篮板、篮圈和网。原点在篮板正面的地面投影，正面朝 -Y。"""
    rim = [(.225 * math.cos(a), -.375 + .225 * math.sin(a), 3.05) for a in np.arange(14) * math.tau / 14]; back = [beam((-.9, .065, z), (.9, .065, z), .04, .045, 'azure', caps=True) for z in (2.925, 3.45, 3.985)] + [beam((x, .064, 2.94), (x, .064, 3.97), .045, .036, 'azure', (0, 1, 0)) for x in (-.875, -.45, .45, .875)]
    r = U('pr:board').r; plain = K.Src('M_print_gym', 'pr', [r[0] + (r[2] - r[0]) * .06, r[1] + (r[3] - r[1]) * .3, r[0] + (r[2] - r[0]) * .28, r[1] + (r[3] - r[1]) * .52])  # 背面取篮板图上一块空白
    return cat(back + [box(1.8, .045, 1.108, 'white', .012, True, fm={'f': 'pr:board', 'k': plain}).at(0, .023, 2.9), box(1.84, .08, .07, 'azure', .015, True).at(0, .02, 2.86), box(.2, .16, .025, 'glossred', .006, True).at(0, -.07, 3.036), tube(rim, .012, 5, 'glossred', True), lathe([(.115, 2.62), (.14, 2.8), (.218, 3.045)], 12, 'cut:hoop').at(0, -.375, 0).two()] + [beam((s * .45, .08, z), (s * .45, .12, z), .12, .12, arm, caps=True) for s in (-1, 1) for z in (3.14, 3.84)])
def hoop_stand():
    """移动篮球架：底座、斜臂、防撞垫，原点在篮板正下方，正面朝 -Y。"""
    return hoop('navy') + cat([box(1.05, 1.5, .3, 'navy', .03, True).at(0, 2.15, .07), box(.9, .5, .3, 'slate', .02).at(0, 2.55, .37), beam((0, 1.75, .36), (0, 1.2, 2.5), .17, .2, 'navy'), beam((0, 1.24, 2.35), (0, .12, 3.42), .13, .15, 'navy', caps=True), beam((0, 2.5, .6), (0, 1.15, 2.7), .07, .07, 'gun'), box(.34, .3, 1.5, 'azure', .04, True).at(0, 1.62, .4, 0, 14), beam((-.49, .14, 3.45), (.49, .14, 3.45), .09, .09, 'navy', caps=True)] + [beam((s * .45, .112, 3.1), (s * .45, .112, 3.88), .1, .04, 'navy', (0, 1, 0), True) for s in (-1, 1)] + [card('pr:hnote', .42, th=.004).at(.18, 1.398, .1)] + [up(cyl(.07, .05, 'ink', 9, 0, True)).at(x, y, .07, 90) for x in (-.45, .45) for y in (1.55, 2.75)])
def umpire():
    """排球裁判椅：一人多高的梯椅。"""
    leg = [((s * .34, y0, 0), (s * .23, y1, 1.5)) for s in (-1, 1) for y0, y1 in ((-.5, -.17), (.44, .19))]; q = lambda z: (-.5 + .33 * z / 1.5, .34 - .11 * z / 1.5)
    return cat([beam(a, b, .045, .045, 'white', (0, 1, 0)) for a, b in leg] + [beam((-q(z)[1], q(z)[0], z), (q(z)[1], q(z)[0], z), .035, .035, 'azure') for z in (.28, .56, .84, 1.12)] + [box(.5, .24, .03, 'tr:oak', .006, True).at(0, -.3, 1.2), box(.5, .44, .05, 'azure', .014, True).at(0, .02, 1.5), box(.48, .035, .36, 'azure', .012, True).at(0, .226, 1.68, 0, -6), card('pr:unote', .2, th=.004).at(.08, .2145, 1.74, 0, -6)] + [beam((s * .24, .22, 1.5), (s * .24, .27, 2.02), .035, .035, 'white', (0, 1, 0)) for s in (-1, 1)] + [beam((s * .25, -.18, 1.78), (s * .25, .24, 1.78), .045, .035, 'tr:oak', caps=True) for s in (-1, 1)] + [beam((s * .24, -.16, 1.52), (s * .24, -.16, 1.77), .03, .03, 'white', (0, 1, 0)) for s in (-1, 1)] + [beam((s * .325, -.44, .3), (s * .325, .38, .3), .03, .03, 'white') for s in (-1, 1)])
def net_posts():
    """卷起来的排球网和两根网柱。"""
    o = [cyl(.22, .05, 'slate', 14, .01).at(x) + tube([(x, 0, .04), (x, 0, 2.35)], .032, 8, 'azure', caps=True) + box(.09, .1, .16, 'gun', .01, True).at(x, -.05, 1.05) for x in (-.3, .3)]; return cat(o + [lathe([(.1, 0), (.125, .1), (.12, .85), (.09, .95), (0, .95)], 11, 'fog').at(0, -.02, 0), lathe([(.127, .28), (.133, .3), (.133, .36), (.127, .38)], 11, 'navy').at(0, -.02), lathe([(.125, .62), (.131, .64), (.131, .7), (.125, .72)], 11, 'white').at(0, -.02)])
def chord(xs, zs, y, w, h, m):
    """一整根折线弦杆：转折处共用同一圈顶点，两段不会互相重叠。"""
    P = np.c_[xs, zs].astype(float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.c_[-d[:, 1], d[:, 0]] * h / 2; a, b = P + n, P - n; o = []; v = lambda q, s: (q[0], y + s * w / 2, q[1])
    for i in range(len(P) - 1): o += [quad4([v(a[i], -1), v(a[i+1], -1), v(a[i+1], 1), v(a[i], 1)], m, t=.95), quad4([v(b[i], 1), v(b[i+1], 1), v(b[i+1], -1), v(b[i], -1)], m, t=.3), quad4([v(b[i], -1), v(b[i+1], -1), v(a[i+1], -1), v(a[i], -1)], m, t=(.35, .35, .8, .8)), quad4([v(b[i+1], 1), v(b[i], 1), v(a[i], 1), v(a[i+1], 1)], m, t=(.35, .35, .8, .8))]
    return cat(o)
def vault():
    """跳箱六层，越往上越窄，每层贴着号码。"""
    o = []; w = lambda z: 1.12 - .16 * z; d = lambda z: .74 - .30 * z
    for i in range(6):
        z0, z1 = i * .165 + .004 * (i > 0), (i + 1) * .165; o.append(loft([ring3(rrect(w(z0), d(z0), .02, 1), z0), ring3(rrect(w(z1), d(z1), .02, 1), z1)], 'tr:oak', False, True)); o.append(quad4([(-.11, -d(z0 + .02) / 2 - .003, z0 + .02), (.11, -d(z0 + .02) / 2 - .003, z0 + .02), (.11, -d(z1 - .02) / 2 - .003, z1 - .02), (-.11, -d(z1 - .02) / 2 - .003, z1 - .02)], f'pr:d{6 - i}')); o += [box(.12, .012, .035, 'umber', 0, True).at(s * .36, -d(z0 + .08) / 2 - .002, z0 + .07) for s in (-1, 1)]
    return cat(o + [puff(w(1) + .02, d(1) + .02, .14, 'cream', 3, 6, .35).at(0, 0, .985)])
def mats(n=7):
    o = []; z = 0.
    for i in range(n): m = ['leafd', 'leafd', 'azure', 'leafd', 'azure', 'cream', 'leafd'][i % 7]; r, dx = rnd(-3.5, 3.5), rnd(-.05, .05); b = box(2.0, 1.2, .085, m, .022, True); e = cat([box(.03, .012, .03, 'white', 0, True).at(x, -.602, .03) + beam((x - .09, -.612, .03), (x + .09, -.612, .03), .012, .02, 'white') for x in (-.6, .6)] + [card('pr:mlabel', .17, th=.002, edge='white').at(0, -.6, .012)]); o.append((b + e).at(dx, rnd(-.04, .04), z, r)); z += .086
    return cat(o), z
def cage(kind, n=9):
    """球筐车：钢架、铁丝网、四个轮子、一筐球。"""
    w, d, h0, h1 = 1.2, .72, .16, .92; c = [(-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2)]; o = [beam((x, y, .1), (x, y, h1 + .022), .035, .035, 'azure', (0, 1, 0), True) for x, y in c] + [beam(np.array([*c[i], z]) * (1 - .017 / L) + np.array([*c[(i + 1) % 4], z]) * .017 / L, np.array([*c[i], z]) * .017 / L + np.array([*c[(i + 1) % 4], z]) * (1 - .017 / L), .03, .03, 'azure') for i, L in ((0, w), (1, d), (2, w), (3, d)) for z in (h0, h1)] + [box(w, d, .03, 'gun', .006, True).at(0, 0, .098)]
    for a, b, rz, L, y in ((0, 0, 0, w, -d/2), (0, 0, 180, w, d/2)): o.append(quad(L, h1 - h0, 'cut:wire').two().at(0, y, h0, rz))
    for s in (-1, 1): o.append(quad(d, h1 - h0, 'cut:wire').two().at(s * w/2, 0, h0, 90 * s))
    o += [up(cyl(.05, .03, 'ink', 8, 0, True)).at(x * .92, y * .9 + .015, .05, 0) for x, y in c]
    for x, y, z in heap(n, w - .03, d - .03, .12, .118): o.append(sphere(.12, kind if rnd() < .8 else ('volley' if kind == 'basket' else 'basket')).at(x, y, z, rnd(0, 360), rnd(0, 180)))
    return cat(o)
def shoe(m='white'): return cat([puff(.095, .26, .085, m, 2, 2.6, .5), box(.1, .265, .022, 'white', 0).at(0, 0, 0), puff(.066, .12, .03, 'dark', 1, 2.2).at(0, .055, .056)])
def shoe_rack(w=1.5, cols=5, rows=4, h=1.18, d=.36):
    o = [box(w, d, .05, 'tr:oak', .01, True).at(z=h - .05), box(w, d, .08, 'tr:walnut', .008), quad(w - .02, h - .1, 'tr:oak').at(0, d/2 - .01, .07)]; cw, rh = (w - .03) / cols, (h - .13) / rows
    o += [box(.025, d - .01, h - .13, 'tr:oak', 0, True, fm={'k': None}).at(-w/2 + .0125 + i * cw + (.0025 if i else 0), .003, .08) for i in range(cols + 1)] + [box(w - .03, d - .02, .02, 'tr:oak', 0, True, fm={'k': None, 'l': None, 'r': None}).at(0, .006, .08 + j * rh - .01) for j in range(1, rows)]
    for i in range(cols):
        for j in range(rows):
            if rnd() < .62: m = pick(['white', 'white', 'navy', 'claude', 'sakura', 'mint', 'dark']); x = -w/2 + .015 + (i + .5) * cw; o += [shoe(m).at(x + s * .062, -.03 + rnd(-.02, .02), .081 + j * rh + (.01 if j else 0), rnd(-6, 6)) for s in (-1, 1)]
    return cat(o)
def hurdle(): return cat([box(.95, .025, .075, 'white', .006, True).at(z=.72), box(.2, .029, .077, 'crimson', 0, True).at(-.22, 0, .719), box(.2, .029, .077, 'crimson', 0, True).at(.22, 0, .719)] + [beam((s * .42, 0, 0), (s * .42, 0, .73), .03, .03, 'azure', (0, 1, 0)) for s in (-1, 1)] + [beam((s * .42, -.05, .015), (s * .42, .52, .015), .04, .03, 'azure', caps=True) for s in (-1, 1)])
def wall_bars(w=1.5, h=2.6):
    """肋木：两侧立板加十四根圆杆。"""
    return cat([box(.045, .13, h, 'tr:honey', .008).at(x, -.065) for x in (-w/2, 0, w/2)] + [tube([(-w/2, -.09, z), (w/2, -.09, z)], .018, 6, 'tr:oak') for z in np.linspace(.14, h - .1, 14)])
def tactic():
    return cat([framed('pr:tact', 1.34, .86, 'silver', .03, .035).at(0, .0175, .88), quad(1.34, .86, 'silver').at(0, .011, .88, 180), box(1.0, .06, .025, 'silver', .005, True).at(0, -.05, .84), box(.12, .03, .03, 'navy', 0, True).at(-.2, -.055, .865), box(.09, .014, .014, 'red', 0, True).at(.1, -.055, .865)] + [beam((s * .55, 0, .06), (s * .55, 0, .855), .035, .028, 'silver', (0, 1, 0)) for s in (-1, 1)] + [beam((s * .55, -.26, .055), (s * .55, .26, .055), .04, .035, 'silver', caps=True) for s in (-1, 1)] + [up(cyl(.03, .025, 'ink', 7, 0, True)).at(s * .55, y, .03, 90) for s in (-1, 1) for y in (-.23, .23)])
def trophy(k=1., m='gold', n=10):
    """奖杯：木座、细颈、两只耳朵。"""
    return cat([box(.13, .13, .05, 'umber', .006), box(.1, .1, .03, 'choco', .004).at(z=.05), lathe([(.036, .08), (.014, .1), (.012, .15), (.02, .165), (.052, .19), (.066, .24), (.07, .31), (.062, .31), (.05, .22), (0, .2)], n, m)] + [tube([(s * .064, 0, .285), (s * .1, 0, .28), (s * .098, 0, .235), (s * .058, 0, .21)], .007, 5, m) for s in (-1, 1)]).at(k=k)
def pennant(txt, m='crimson', w=.5, h=.78):
    """锦旗：金边、流苏、挂杆，中间校徽。"""
    P = [(0, 0), (w / 2, .17), (w / 2, h), (-w / 2, h), (-w / 2, .17)]; o = [prism(P, .008, m, 0).at(rx=90)] + [beam((*np.array([a[0], -.0075]), a[1]), (*np.array([b[0], -.0075]), b[1]), .012, .02, 'gold', (0, 1, 0), caps=True) for a, b in ((P[0], P[1]), (P[1], P[2]), (P[3], P[4]), (P[4], P[0]))]
    o += [tube([(-w / 2 - .06, -.012, h), (w / 2 + .06, -.012, h)], .012, 6, 'brass')] + [ball(.02, 'gold', 6, 4).at(s * (w / 2 + .06), -.012, h) for s in (-1, 1)] + [tube([(-w / 2, -.012, h + .01), (0, -.012, h + .16), (w / 2, -.012, h + .01)], .004, 4, 'gold'), ball(.012, 'brass', 5, 3).at(0, -.008, h + .16)] + [tube([(x, -.012, z), (x, -.014, z - .07)], .006, 4, 'gold') for x, z in ((0, .004), (w / 2, .165), (-w / 2, .165))]
    return cat(o + [quad(.27, .27, 'pr:crest').at(0, -.0115, .36), text3d(txt, .115, .008, 'gold', res=1, sp=1.2).at(0, -.012, .2)])
def chair_cart(n=9):
    o = [box(1.5, .56, .05, 'azure', .01, True).at(z=.1), tube([(-.72, 0, .14), (-.72, 0, 1.05), (.72, 0, 1.05), (.72, 0, .14)], .018, 6, 'azure')] + [up(cyl(.05, .035, 'ink', 8, 0, True)).at(x, y, .05) for x in (-.62, .62) for y in (-.2, .22)]
    return cat(o + [fold_chair('leafd', False).at(-.6 + i * .14, -.02, .147, 90, 0, 0) for i in range(n)])
def grand():
    """三角钢琴：弧形琴身、斜撑的琴盖、谱架、踏板、琴凳。琴键一侧朝 -Y。"""
    P = [(-.74, -.62), (.74, -.62), (.74, .05), (.70, .3), (.56, .5), (.36, .62), (.22, .76), (.12, .95), (-.06, 1.1), (-.32, 1.16), (-.56, 1.12), (-.7, .98), (-.74, .8)]; Q = [(x * 1.03, y * 1.02 + .01) for x, y in P if y > -.3]; Q = [(-.765, -.2), (.765, -.2)] + Q
    o = [prism(P, .28, 'gloss', .012, True, 'gun').at(z=.68), prism(Q, .03, 'gloss', .008, True).at(.765, 0, 0).at(ry=-32).at(-.765, 0, .945), beam((.5, .2, .955), (.2, .2, 1.55), .02, .02, 'brass'), box(1.36, .2, .025, 'gloss', .006, True).at(0, -.5, .93), quad4([(-.62, -.655, .8), (.62, -.655, .8), (.62, -.655, .84), (-.62, -.655, .84)], 'white'), box(1.3, .14, .03, 'white', .004, True).at(0, -.68, .77), box(1.472, .17, .06, 'gloss', .01, True).at(0, -.69, .71), box(.62, .02, .26, 'gloss', .006, True).at(0, -.26, .958, 0, -12), card('pr:card', .17, th=.006).at(-.1, -.268, .973, 0, -12)]
    o += [box(.018, .085, .018, 'ink', 0).at(-.6 + i * .0445, -.665, .8) for i in range(28) if i % 7 not in (2, 6)]
    o += [lathe([(.035, 0), (.04, .02), (.05, .3), (.075, .62), (.075, .69)], 8, 'gloss').at(x, y) for x, y in ((-.62, -.42), (.62, -.42), (-.3, .86))] + [box(.24, .06, .1, 'gloss', .008, True).at(0, -.3, .06), beam((0, -.28, .1), (0, -.28, .7), .05, .05, 'gloss')] + [box(.03, .1, .012, 'brass', 0, True).at(x, -.37, .07) for x in (-.06, 0, .06)]
    return cat(o + [box(.62, .34, .07, 'crimson', .02, True).at(0, -1.12, .44)] + [beam((x, y, 0), (x * .95, y, .45), .035, .035, 'gloss', (0, 1, 0)) for x in (-.26, .26) for y in (-1.24, -1.0)])
def lectern(): return cat([loft([ring3(rrect(.72, .5, .03, 1), 0), ring3(rrect(.72, .5, .03, 1), .05), ring3(rrect(.62, .42, .03, 1), .08), ring3(rrect(.7, .46, .03, 1), 1.0)], 'tr:honey', False, True), box(.86, .56, .045, 'tr:walnut', .012, True).at(0, .0, 1.03, 0, -14), quad4([(-.21, -.224, .42), (.21, -.224, .42), (.21, -.231, .84), (-.21, -.231, .84)], 'pr:crest'), tube(curve([(.1, .1, 1.035), (.1, .08, 1.24), (.06, -.04, 1.33)], 3), .008, 5, 'ink'), ball(.024, 'dark', 7, 5).at(.055, -.055, 1.335), flat(.2, .28, 'pr:card').at(-.1, 0, 1.081, 0, -14), cup(.03, .1, 'ice').at(.3, .08, 1.05)])
def flowers(m=('bloom1', 'bloom2', 'bloom3')):
    o = [tube([(.24 * math.cos(a), .24 * math.sin(a), 0), (.05 * math.cos(a), .05 * math.sin(a), .8), (.13 * math.cos(a), .13 * math.sin(a), 1.02)], .012, 5, 'white') for a in (.5, 2.6, 4.7)] + [lathe([(.1, .92), (.19, 1.16), (.17, 1.16)], 10, 'tr:honey'), bouquet(.33, 38, m).at(0, 0, 1.1)]
    return cat(o + [puff(.22, .1, .12, 'claude', 2, 2.4).at(0, -.13, .98), quad4([(-.03, -.15, .62), (.05, -.15, .6), (.03, -.15, 1.04), (-.03, -.15, 1.04)], 'claude', True)])
def drape(w, h, folds, m, amp=.09, rows=4):
    """幕布，正反都看得见。"""
    s = curtain(w, h, folds, amp, m, rows=rows); s.g = s.g * .35; return s.two()
def swag(w, h, m='crimson'):
    """帘头上的一兜布，下沿压一条金穗。"""
    nu, nv = 9, 5; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); dip = np.sin(u * math.pi) ** .8; P3 = np.stack([(u - .5) * w, -.05 - .07 * np.sin(v * math.pi * 2.5) * dip - .04 * dip, -h * v * (.42 + .58 * dip)], -1); s = _face(surf(P3, m, t=.35 + .6 * (.5 + .5 * np.sin(v * math.pi * 2.5 + .6)) * dip), (0, -1, 0)); s.g = np.clip(-s.p[..., 2] / h, 0, 1) * .12; e = P3[:, -1]; g = surf(np.stack([e + [0, -.008, .02], e + [0, -.008, -.07]], 1), 'gold', t=np.array([.9, .3])[None]); g = _face(g, (0, -1, 0)); g.g = np.full(g.g.shape, .12); return (s + g).two()
def handrail(p0, p1, h=1.06, n=None, gap=.22, top='tr:honey', m='white', bars=True, skip=(0, 0)):
    """栏杆：立柱、木扶手、下横杆、细竖杆。p0、p1 是脚下两点，可以有高差。"""
    a, b = np.array(p0, float), np.array(p1, float); L = np.linalg.norm((b - a)[:2]); n = n or max(1, round(L / 1.15)); a0, b0 = a + (b - a) / L * .022 * skip[0], b - (b - a) / L * .022 * skip[1]; e = .003 * sum(skip); Z = np.array([0, 0, 1.]); q = lambda t: a + (b - a) * t; k = max(1, round(L / gap)); o = [beam(q(i / n), q(i / n) + Z * h, .042, .042, m, b - a) for i in range(skip[0], n + 1 - skip[1])] + [beam(a + Z * h, b + Z * h, .075 - e, .05 - e, top, caps=True), beam(a0 + Z * .11, b0 + Z * .11, .03, .03, m)]
    return cat(o + ([beam(q((i + .5) / k) + Z * .11, q((i + .5) / k) + Z * h, .02, .02, m, b - a) for i in range(k)] if bars else [])).hung()
def stairs(n=20, rise=.165, run=.28, w=1.5):
    """直跑楼梯：从 +Y（低）往 -Y（高）上，原点在最高一级踏面里侧的中点、楼板面高度；踏步整块、侧板封实。"""
    o = []; H = n * rise
    for i in range(1, n): z = -i * rise; y = (i - 1) * run; o += [quad4([(-w/2, y, z), (w/2, y, z), (w/2, y + run, z), (-w/2, y + run, z)], 'fog', t=.7), quad4([(w/2, y + run, z - rise), (-w/2, y + run, z - rise), (-w/2, y + run, z), (w/2, y + run, z)], 'white', t=(.3, .3, .8, .8)), box(w - .02, .045, .012, 'azure', 0).at(0, y + run - .03, z)]
    o.append(quad4([(w/2, 0, -rise), (-w/2, 0, -rise), (-w/2, 0, 0), (w/2, 0, 0)], 'white', t=(.3, .3, .8, .8))); return cat(o), H

def build():
    R = Room('gym', '体育馆', -11, 11, .12, 32.12, 9.0, 202); x0, x1, y0, y1 = R.x0, R.x1, R.y0, R.y1; oN = y1 - SY; CR = [.4 + 4.4 * i for i in range(7)]; BYC = [2.6 + 4.4 * i for i in range(6)]; U0 = F2 - SL; HK = 13.9; C = 'Ceiling'
    # ---- 侧墙：一层腰窗、二层高窗 ----
    lowH = [(y - 1.1, y + 1.1, 1.3, 2.5) for y in BYC[1:4]]; hiH = [(y - 1.6, y + 1.6, 5.2, 8.2) for y in BYC]; W0 = .95
    for sd in 'WE':
        R.wall(sd, y0, SY, W0, U0 + .02, 'cream', lowH, (0, 5), rev='white', fine=.9); R.wall(sd, y0, SY, 0, W0, 'tr:wains'); R.strip(sd, y0, SY, W0 - .02, (.035, .055), 'tr:honey'); R.strip(sd, y0, SY, 0, (.02, .1), 'tr:walnut')
        R.wall(sd, y0, SY, U0 + .02, 4.7, 'tr:slats', fit=True, fine=1.5); R.wall(sd, y0, SY, 4.7, 9, 'cream', hiH, (3, 9.5), rev='white', fine=1.6); R.strip(sd, y0, SY, 4.66, (.05, .08), 'tr:honey')
        for a, b, c, d in lowH: R.hang(win(b - a, d - c, 3, (), 'white', .05, .12, .07), sd, (a + b) / 2, c)
        for a, b, c, d in hiH: R.hang(win(b - a, d - c, 4, (.34, .67), 'white', .06, .12, .08), sd, (a + b) / 2, c)
        for y in CR[:-1]: R.hang(box(.32, .24, 9.3 - F2, 'white', .02, fm={'k': None}).at(0, -.12) + (box(.4, .3, .22, 'azure', .02, fm={'k': None}).at(0, -.15) if y < 20 else loft([ring3(rect(-.09, -.06, .09, -.004), -.5), ring3(rect(-.2, -.29, .2, -.004), -.09), ring3(rect(-.2, -.29, .2, -.004), 0)], 'white', True, True)) + loft([ring3(rect(-.13, -.22, .13, -.02), 0), ring3(rect(-.13, -.9, .13, -.02), .62)], 'white', True).at(z=9.0 - F2 - .62), sd, max(y, y0 + .2), F2)
    # ---- 南墙：正门、看台上方的馆名 ----
    dr = [(-1.25, 1.25, 0, 2.35)]; R.wall('S', x0, x1, W0, U0 + .02, 'cream', dr, (0, 5), rev='white', fine=.8); R.wall('S', x0, x1, 0, W0, 'tr:wains', dr); R.strip('S', x0, x1, W0 - .02, (.035, .055), 'tr:honey', gaps=[(-1.3, 1.3)]); R.strip('S', x0, x1, 0, (.02, .1), 'tr:walnut', gaps=[(-1.3, 1.3)])
    R.wall('S', x0, x1, U0 + .02, 4.7, 'tr:slats', fit=True, fine=1.5); R.wall('S', x0, x1, 4.7, 9, 'cream', (), (3, 9.5), fine=1.6); R.strip('S', x0, x1, 4.66, (.05, .08), 'tr:honey')
    R.hang(text3d('潜川学园体育馆', 2.0, .12, 'navy', res=1, sp=1.16).at(0, -.06), 'S', 0, 5.75)
    for s in (-1, 1): R.hang(up(prism(circ(.85, 26), .06, 'gold', .015, False, 'pr:crest')), 'S', s * 7.4, 6.45); R.hang(cat([box(4.4, .05, .07, m, .01, True, fm={'k': None}).at(0, -.025, z) for m, z in (('sakura', 0), ('sky', .16), ('green', .32))]), 'S', s * 7.2, 7.75)
    R.add(door_frame(2.4, 2.3, 'slate').at(0, 0, 0)); R.add(box(5.1, .1, .1, 'slate', .012, True).at(0, .19, 2.34)); R.hang(exit_sign(.5), 'S', 0, 2.52); R.hang(card('pr:door', .8, th=.02), 'S', 1.95, 2.45)
    for s, n in ((-1, 'L'), (1, 'R')):
        w = 1.22; d = cat([box(w, .045, 2.28, 'teal', .012, True).at(0, 0, 0)] + [box(w - .16, .012, .5, 'sea', .004, True).at(0, y, z) for y in (-.024, .024) for z in (.12, .74)] + [box(.34, .056, .5, 'silver', .008, True).at(0, 0, 1.44), quad(.27, .43, 'pane').at(0, -.0295, 1.475), quad(.27, .43, 'pane').at(0, .0295, 1.475, 180)] + [beam((-s * .46, y, .86), (-s * .46, y, 1.36), .03, .03, 'chrome') + beam((-s * .46, 0, .9), (-s * .46, y, .9), .02, .02, 'chrome') + beam((-s * .46, 0, 1.32), (-s * .46, y, 1.32), .02, .02, 'chrome') for y in (-.06, .06)] + [box(.06, .03, .1, 'gun', 0, True).at(x, 0, 2.27) for x in (-.4, .4)])
        R.mover('Door_' + n, d, (s * w / 2, .185, .012), 'slide', (s, 0, 0), 1.14, 1.1, 'near'); R.col(0, .08, 0, s * 1.22, .3, 2.3, to='C_A_Door_' + n)
    R.floor([(rect(-1.9, -1.62, 1.9, -.12), 'tile')], feet=[], grid=1.5); R.add(flat(2.4, .24, 'silver').at(0, 0, .002)); vista(R, 'S', -15, 15, 8., -1.4, 14., gz=-.05)
    for sd in 'WE': vista(R, sd, -16, 44, 5.2, -1.4, 14.5, gz=-.1, r=4.)
    # ---- 台口墙和舞台 ----
    pro = [(-6.6, 6.6, SH, 6.0)]; R.wall('N', x0, x1, W0, 9, 'cream', [(-6.65, 6.65, .9, 6.05)], (0, 9.5), off=oN, dep=.3, rev='tr:honey', fine=1.6)
    for a, b in ((x0, -6.6), (6.6, x1)): R.wall('N', a, b, 0, W0, 'tr:wains', off=oN); R.strip('N', min(a, -6.62) if a < 0 else 6.62, b if b > 0 else -6.62, W0 - .02, (.035, .055), 'tr:honey', oN); R.strip('N', a, b, 0, (.02, .1), 'tr:walnut', oN)
    R.hang(cat([box(.26, .16, 5.06, 'tr:honey', .025).at(s * 6.73, -.08, .94) for s in (-1, 1)] + [box(13.92, .2, .34, 'tr:honey', .03, True).at(0, -.1, 6.0), box(13.92, .24, .07, 'tr:walnut', .015, True, fm={'k': None}).at(0, -.12, 6.34), box(13.2, .12, .08, 'tr:honey', .02, True).at(0, -.02, SH - .075)]), 'N', 0, 0, oN)
    for i in range(8):  # 台下的储物门
        w = 13.2 / 8; x = -6.6 + w * (i + .5); R.hang(box(w - .03, .03, .82, 'tr:oak', .01, True, fm={'k': None}).at(0, -.015, .09) + box(.16, .012, .035, 'gun', 0, True).at(0, -.036, .66), 'N', x, 0, oN)
    R.hang(box(13.2, .02, .09, 'tr:walnut', 0, fm={'k': None}).at(0, -.01), 'N', 0, 0, oN); R.hang(quad(13.2, .93, 'dark'), 'N', 0, 0, oN - .002)
    wg = 8.6; R.floor([(rect(-wg, SY, wg, y1), 'music')], rot=False, z=SH, grid=1.4, feet=[(-3.05, 27.95, -2.2, 28.5), (3.6, 28.2, 5.4, 30.7), (-4.4, 30.3, 2.3, 30.9), (-4.6, 27.45, -4.0, 28.0), (2.6, 27.45, 3.2, 28.0), (6.8, 28.2, 8, 29.4)])
    for sd in 'WE': R.wall(sd, SY, y1, SH, 6.9, 'tr:slats', off=x1 - wg, fit=True)
    R.wall('N', -wg, wg, SH, 6.9, 'navy'); R.wall('S', -wg, -6.65, SH, 6.9, 'navy', off=SY - y0 + .3); R.wall('S', 6.65, wg, SH, 6.9, 'navy', off=SY - y0 + .3); R.wall('S', -6.65, 6.65, 6.05, 6.9, 'navy', off=SY - y0 + .3)
    R.add(quad4([(-wg, y1, 6.9), (wg, y1, 6.9), (wg, SY, 6.9), (-wg, SY, 6.9)], 'wall:slate', t=.7), to=C); R.hang(drape(16.9, 5.6, 17, 'wine', .07, 2).at(0, -.16), 'N', 0, SH + .02); R.hang(rail(16.9, 'gun', .025), 'N', 0, 6.62, .1)
    for s in (-1, 1):  # 两幅大幕，腰里束起来
        c = curtain(3.0, 5.55, 9, .1, 'crimson', tie=.27, side=s, rows=9); c.g = c.g * .3; tx = s * (5.25 + .99); tz = SH + .02 + 5.55 * .27; R.add(c.two().at(s * 5.25, SY + .52, SH + .02)); rp = lambda a: (tx + .553 * math.cos(a), SY + .52 + .155 * math.sin(a), tz + .03 * math.cos(2 * a)); R.add(tube([rp(a) for a in np.arange(18) * math.tau / 18], .033, 6, 'gold', True) + cat([lathe([(0, -.36), (.055, -.35), (.035, -.1), (.02, 0)], 8, 'gold').at(*rp(-math.acos(-s * q))) for q in (.55, .33)]) + beam((tx + s * .54, SY + .5, tz + .02), (s * 6.76, SY + .29, tz + .08), .03, .03, 'gold') + box(.07, .03, .12, 'brass', .006, True).at(s * 6.76, SY + .314, tz + .02))
    R.add(tube([(-wg, SY + .5, 6.55), (wg, SY + .5, 6.55)], .025, 6, 'gun'))
    R.add(drape(13.5, 1.3, 26, 'crimson', .05, 2).at(0, SY + .78, 5.6))  # 檐幕：仰看时挡住台口上方
    for i in range(7): R.add(swag(2.05, 1.0).at((i - 3) * 1.88, SY + .36 + (.03 if i % 2 else 0), 6.3))
    R.hang(card('pr:banner', 10.6, th=.03, edge='gold'), 'N', 0, 6.62, oN); R.hang(up(prism(circ(.42, 24), .05, 'gold', .012, False, 'pr:emblem')), 'N', 0, 8.42, oN)
    for s in (-1, 1): R.hang(cat([beam((s * 5.33, -.03, .1), (s * 5.55, -.03, 1.62), .02, .02, 'gold')] + [puff(.24, .1, .2, 'crimson', 2, 2.4).at(s * 5.42, -.05, 1.12)]), 'N', 0, 6.62, oN)
    # 舞台灯
    R.add(beam((-6.2, SY + 1.2, 6.62), (6.2, SY + 1.2, 6.62), .06, .06, 'wall:slate'), to=C)
    for x in (-4.8, -2.4, 0, 2.4, 4.8): R.add(beam((x, SY + 1.22, 6.5), (x, SY + 1.2, 6.9), .025, .025, 'wall:slate') + cat([lathe([(.1, 0), (.085, .2), (.04, .26), (0, .26)], 9, 'wall:slate'), lathe([(.0, .03), (.098, .03)][::-1], 9, 'lamp:bulb').tag(.2)]).at(x, SY + 1.24, 6.32, 0, 24), to=C); R.lamp(x, SY + 1.4, 5.6, '#FFE6BE', 5) if x in (-4.8, 0, 4.8) else None
    # 舞台上的东西
    R.put(lectern(), -2.6, 28.2, 0, SH, col=(.8, .54, 1.1)); R.put(grand(), 4.5, 29.3, -28, SH); R.colr(4.45, 29.55, 1.55, 1.9, 1.0, -28, SH)
    tg = U('pr:tags').r; tag1 = K.Src('M_print_gym', 'pr', [tg[0] + (tg[2] - tg[0]) * 8 / 180, tg[1] + (tg[3] - tg[1]) * 46 / 120, tg[0] + (tg[2] - tg[0]) * 86 / 180, tg[1] + (tg[3] - tg[1]) * 76 / 120])
    for i in range(8):
        x = -4.2 + i * .92; m = 'azure'; R.add(fold_chair(m).at(x, 30.6 + rnd(-.03, .03), SH, rnd(-3, 3)))
        if i in (2, 3, 4): c = ['purple', 'sea', 'claude'][i - 2]; R.add(puff(.15, .1, .14, c, 2, 2.3).at(x + .12, 30.8, SH + .76) + quad4([(x + .16, 30.775, SH + .5), (x + .08, 30.775, SH + .5), (x + .1, 30.79, SH + .82), (x + .14, 30.79, SH + .82)], c, True))
        else: R.add(quad4([(x - .13, 30.46, SH + .451), (x + .13, 30.46, SH + .451), (x + .13, 30.56, SH + .451), (x - .13, 30.56, SH + .451)], tag1, t=(0, 0, 1, 1)))
    R.colr(-1.0, 30.65, 7.0, .5, .85, 0, SH); R.add(flowers().at(-4.3, 27.72, SH) + flowers(('bloom2', 'bloom1')).at(2.9, 27.72, SH, 14)); [R.colr(x, 27.72, .5, .5, 1.5, 0, SH) for x in (-4.3, 2.9)]
    R.add(carton('pr:gbox', .62, .46, .4).at(7.4, 28.6, SH, -14) + carton('pr:gbox', .5, .4, .34).at(7.5, 28.55, SH + .4, 12) + carton('pr:gbox', .56, .44, .36).at(7.2, 29.35, SH, 74)); R.colr(7.4, 28.95, 1.0, 1.3, .8, 0, SH); R.add(cat([fold_chair('azure', False).at(-7.9 + i * .1, 28.4, SH, 88, 0, 0) for i in range(4)])); R.colr(-7.75, 28.4, .6, .6, .9, 0, SH)
    # 舞台台阶
    for s in (-1, 1):
        for i in range(6): d = 1.8 - i * .3; R.add(box(1.3, d, SH / 6, 'tr:oak', .012).at(s * 5.75, SY - d / 2, i * SH / 6) + box(1.26, .05, .008, 'tr:walnut', 0).at(s * 5.75, SY - d + .04, (i + 1) * SH / 6 - .001))
        R.ramp(s * 5.75 - .65, SY - 1.8, s * 5.75 + .65, SY, 0, SH); R.foot(s * 5.75 - .65, SY - 1.8, s * 5.75 + .65, SY); R.add(handrail((s * 6.44, SY - 1.76, .1), (s * 6.44, SY - .06, SH), .85, 2, bars=False)); R.col(s * 6.42, SY - 1.8, 0, s * 6.5, SY, 1.8)
    # ---- 台口两侧：器材室、更衣室、钟、记分牌、校训 ----
    for s, sg in ((-1, 's_store'), (1, 's_change')):
        x = s * 8.0; R.hang(cat([box(.1, .09, 2.3, 'slate', .012, fm={'k': None}).at(q * .87, -.045) for q in (-1, 1)] + [box(1.88, .1, .12, 'slate', .012, True, fm={'k': None}).at(0, -.05, 2.2)] + [box(.8, .05, 2.17, 'teal' if s < 0 else 'white', .012, fm={'k': None}).at(q * .408, -.025, .02) for q in (-1, 1)] + [quad(.26, .5, 'pane').at(q * .408, -.052, 1.42) for q in (-1, 1)] + [box(.6, .008, .5, 'sea' if s < 0 else 'fog', 0, True, fm={'k': None}).at(q * .408, -.053, .3) for q in (-1, 1)] + [beam((q * .1, -.085, .95), (q * .1, -.085, 1.3), .025, .025, 'chrome') + beam((q * .1, -.05, 1.0), (q * .1, -.085, 1.0), .018, .018, 'chrome') + beam((q * .1, -.05, 1.25), (q * .1, -.085, 1.25), .018, .018, 'chrome') for q in (-1, 1)] + [card('pr:' + sg, .8, th=.02).at(0, 0, 2.42)]), 'N', x, 0, oN)
    hs = 2.9 * aspect('sg:score'); R.hang(box(3.1, .16, hs + .2, 'ink', .03, True, fm={'k': None}).at(0, -.08) + quad(2.9, hs, 'sg:score').at(0, -.163, .1).tag(rnd()) + cat([beam((x, -.08, hs + .2), (x, -.02, hs + .75), .03, .03, 'gun') for x in (-1.2, 1.2)]), 'N', 8.85, 3.5, oN); R.hang(framed('pr:motto', 3.3, fr='gold', bw=.05, th=.05), 'N', -8.85, 3.3, oN); add_clock(R, 'N', -8.85, 4.85, .42, '', oN); R.lamp(8.85, SY - .8, 4.2, '#FF9A86', 3.2, 'neon')
    # ---- 二层看台 ----
    ux = 8.2; uy = 2.72; ye = 20.0
    R.floor([(rect(x0, y0, -ux, ye), 'tile'), ], z=F2, grid=1.6, feet=[(x0, 2.9, -9.5, 18.6)], cls=1); R.floor([(rect(ux, y0, x1, ye), 'tile')], z=F2, grid=1.6, feet=[(9.5, 2.9, x1, 18.6)], cls=1); R.floor([(rect(-ux, y0, ux, uy), 'tile')], z=F2, grid=1.6, feet=[], cls=1)
    und = lambda a, b, c, d, nx, ny: [R.add(quad4([(p, s_, U0), (q, s_, U0), (q, r, U0), (p, r, U0)], 'wall:white', t=.8).tag(10)) for p, q in zip(np.linspace(a, b, nx + 1), np.linspace(a, b, nx + 1)[1:]) for r, s_ in zip(np.linspace(c, d, ny + 1), np.linspace(c, d, ny + 1)[1:])]
    und(x0, -ux, y0, ye, 2, 9); und(ux, x1, y0, ye, 2, 9); und(-ux, ux, y0, uy, 8, 2)
    def fascia(p, q, rz): L = math.dist(p, q); c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); R.add((box(L, .06, SL + .1, 'wall:cream', .015, True).at(0, -.03, U0 - .04) + box(L - .05, .02, .08, 'azure', .004, True, fm={'k': None}).at(0, -.066, U0 + .08)).at(*c, 0, rz))
    fascia((-ux, uy), (-ux, ye), 90); fascia((ux, uy), (ux, ye), -90); fascia((-ux + .06, uy), (ux - .06, uy), 180)
    for s in (-1, 1): a, b = sorted((s * ux, s * 9.44)); R.add(quad4([(b, ye, U0), (a, ye, U0), (a, ye, F2), (b, ye, F2)], 'wall:cream'))
    for s in (-1, 1):
        for i, (h, xa) in enumerate(((.42, 9.875), (.84, 10.625))):
            for j in range(4): L = 15.7 / 4; y = 2.9 + L * (j + .5); R.add(box(.75, L, h, 'white', .015, fm={'l' if s > 0 else 'r': 'tr:slats'} if 0 else None).at(s * xa, y, F2)); R.add(box(.36, L - .12, .05, ['azure', 'sky'][(i + j) % 2], .014, True).at(s * (xa - .14), y, F2 + h - .005))
        R.col(s * 9.5, 2.9, F2, s * 10.25, 18.6, F2 + .42); R.col(s * 10.25, 2.9, F2, x1 * s, 18.6, F2 + .84)
        R.add(handrail((s * (ux + .04), uy - .04, F2), (s * (ux + .04), ye - .04, F2))); R.add(handrail((s * (ux + .04), ye - .04, F2), (s * 9.5, ye - .04, F2), n=1, skip=(1, 0))); R.col(s * ux, uy, F2, s * (ux + .08), ye, F2 + 1.15); R.col(s * ux, ye - .08, F2, s * 9.5, ye, F2 + 1.15)
        st, H = stairs(); R.add(st.at(s * 10.25, ye, F2)); poly = [(0, 0)] + [q for i in range(1, 20) for q in ((-(-i * .165), (i - 1) * .28), (-(-i * .165), i * .28))]; prof = [(ye, 0.), (ye, F2)] + [q for i in range(1, 20) for q in ((ye + (i - 1) * .28, F2 - i * .165), (ye + i * .28, F2 - i * .165))] + [(ye + 19 * .28, 0.)]; pp = np.array([(-z, y) for y, z in prof]); ar = .5 * np.sum(pp[:, 0] * np.roll(pp[:, 1], -1) - np.roll(pp[:, 0], -1) * pp[:, 1]); pp = pp if ar > 0 else pp[::-1]; R.add(prism(pp, .06, 'wall:cream', 0, True).at(ry=90).at(s * 9.5 - (.06 if s > 0 else 0), .003, 0)); R.add(handrail((s * 9.53, ye + .02, F2 - .1), (s * 9.53, ye + 5.3, .1), .98))
        P = lambda so, y, z=0., off=0.: R.add(so.at(s * (9.44 - off), y, z, -90 * s)); P(box(5.24, .02, .1, 'tr:walnut', .006, True, fm={'k': None}).at(0, -.01), ye + 2.64)  # 楼梯侧面：踢脚线、跟着坡走的三道彩条、招新海报、指路字
        for dz, wd, m in ((.2, .1, 'azure'), (.35, .06, 'sakura'), (.45, .06, 'leaf')): L = (F2 - .165 - dz - wd - .13) / .589; R.add(beam((s * 9.437, ye + .02, F2 - .165 - dz), (s * 9.437, ye + L, F2 - .165 - dz - L * .589), .018, wd, m, (0, 0, 1)))
        P(card('pr:p_bb' if s < 0 else 'pr:p_vb', .56, th=.008), ye + .95, .8); P(cat([ball(.012, 'red', 5, 3).at(x, -.012, .78) for x in (-.24, .24)]), ye + .95, .8); P(text3d('看台', .36, .024, 'navy', res=1, sp=1.1).at(0, -.012), ye + 2.15, .62)
        P(prism([(-.2, -.035), (.06, -.035), (.06, -.1), (.2, 0), (.06, .1), (.06, .035), (-.2, .035)], .024, 'azure', .003).at(rx=90).at(ry=30 if s < 0 else 150).at(0, 0, 0), ye + 2.86, .62)
        R.ramp(s * 9.5, ye, s * 11, ye + 5.6, F2, 0); xa, xb = sorted((s * 9.46, s * 9.54)); R.cols['C_static'].append(np.array([(xa, ye, 0), (xb, ye, 0), (xb, ye + 5.32, 0), (xa, ye + 5.32, 0), (xa, ye, F2 + 1.1), (xb, ye, F2 + 1.1), (xb, ye + 5.32, 1.15), (xa, ye + 5.32, 1.15)], float)); R.foot(s * 9.5, ye, s * 11, ye + 5.4); R.add(beam((s * 10.95, ye + .1, F2 + .85), (s * 10.95, ye + 5.3, .95), .05, .05, 'tr:honey', caps=True) + cat([beam((s * 11, ye + .3 + q, F2 + .72 - q * .589), (s * 10.95, ye + .3 + q, F2 + .72 - q * .589), .03, .03, 'gun') for q in (.2, 2.4, 4.6)]))
        R.add(quad4([(s * 11, ye, 0), (s * 9.5, ye, 0), (s * 9.5, ye, U0), (s * 11, ye, U0)][:: 1 if s < 0 else -1][:: 1], 'cream') if 0 else (box(1.5, .05, U0, 'wall:cream', .01).at(s * 10.25, ye + .02) + box(.8, .02, 1.95, 'teal', .008, fm={'k': None}).at(s * 10.25, ye - .015, .02) + beam((s * 10.25 + .28, ye - .04, .95), (s * 10.25 + .28, ye - .04, 1.15), .02, .03, 'chrome')))
        R.col(s * 9.5, ye - .04, 0, s * 11, ye + .1, U0); xa, xb = sorted((s * ux, s * 11)); R.col(xa, y0, U0, xb, ye, F2)
        for y in [uy + .12] + CR[1:5]: R.add(box(.2, .2, U0 - 1.7, 'white', .02).at(s * (ux + .16), y, 1.7) + box(.32, .32, 1.77, 'azure', .035).at(s * (ux + .16), y)); R.foot(s * (ux + .16) - .16, y - .16, s * (ux + .16) + .16, y + .16); R.colr(s * (ux + .16), y, .34, .34, 2.2)
        for y in (2.0, 6.8, 11.2, 15.8): R.add(tube_light(1.3, .2).at(s * 9.7, y, U0, 90)); R.lamp(s * 9.7, y, 2.8, '#FFEFD2', 4)
    R.col(-ux, y0, U0, ux, uy, F2); R.add(handrail((-ux - .04, uy - .04, F2), (ux + .04, uy - .04, F2), skip=(1, 1))); R.col(-ux, uy - .08, F2, ux, uy, F2 + 1.15)
    for x in (-3.6, 3.6): R.add(box(.2, .2, U0 - 1.7, 'white', .02).at(x, uy - .14, 1.7) + box(.32, .32, 1.77, 'azure', .035).at(x, uy - .14)); R.foot(x - .16, uy - .3, x + .16, uy); R.colr(x, uy - .14, .34, .34, 2.2)
    for s, y, n in ((-1, 7.0, 1), (-1, 15.8, 3), (1, 11.4, 2)): R.add((card(f'pr:bn{n}', 3.6, th=.012) + cat([box(.05, .05, .03, 'white', 0, True).at(x, .02, .86) for x in (-1.7, 0, 1.7)])).at(s * (ux - .01), y, F2 + .2, 90 * -s))
    for x in (-5.4, 5.4): R.add(tube_light(1.3, .2).at(x, 1.4, U0)); R.lamp(x, 1.4, 2.8, '#FFEFD2', 4)
    # ---- 屋顶：木板、钢桁架、高棚灯 ----
    zr = lambda x: 9.55 + 1.25 * (1 - (x / 11) ** 2); XN = np.linspace(-11, 11, 11); XR = np.linspace(-11, 11, 21); YR = [y0] + CR[1:]
    for a, b in zip(XR, XR[1:]):
        for c, d in zip(YR, YR[1:]): R.add(quad4([(a, d, zr(a) + .1), (b, d, zr(b) + .1), (b, c, zr(b) + .1), (a, c, zr(a) + .1)], 'ceilw:honey', t=.8), to=C)
    for sd, y in ((1, y0), (-1, SY)):
        for a, b in zip(XN, XN[1:]): q = [(a, y, 9), (b, y, 9), (b, y, zr(b) + .12), (a, y, zr(a) + .12)]; R.add(quad4(q if sd < 0 else [q[1], q[0], q[3], q[2]], 'wall:cream', t=.6), to=C)
    for s in (-1, 1):
        for c, d in zip(YR, YR[1:]): q = [(s * 11, c, 9), (s * 11, d, 9), (s * 11, d, 9.67), (s * 11, c, 9.67)]; R.add(quad4(q if s < 0 else [q[1], q[0], q[3], q[2]], 'wall:cream', t=.6), to=C)
    for y in CR[:-1]:
        y = max(y, y0 + .1); o = [beam((-11, y, 9.09), (11, y, 9.09), .14, .18, 'wall:white'), chord(XN, zr(XN), y, .13, .16, 'wall:white')] + [beam((x, y, 9.17), (x, y, zr(x) - .07), .07, .07, 'wall:silver', (0, 1, 0)) for x in XN[1:-1]] + [beam((a, y, 9.17) if i % 2 else (a, y, zr(a) - .06), (b, y, zr(b) - .06) if i % 2 else (b, y, 9.17), .06 - .01 * (i % 2), .06 - .01 * (i % 2), 'wall:silver', (0, 1, 0)) for i, (a, b) in enumerate(zip(XN, XN[1:]))]; R.add(cat(o), to=C)
    for x in XN[1:-1]: R.add(beam((x, y0, zr(x) + .05), (x, SY, zr(x) + .05), .09, .1, 'wall:honey'), to=C)
    for y in BYC:
        for x in (-4.4, 4.4): R.add(cat([lathe([(.3, 0), (.29, .05), (.13, .24), (.1, .42), (0, .43)], 12, 'wall:teal'), lathe([(0, .21), (.1, .2), (.3, 0)], 12, 'wall:cream'), ball(.11, 'lamp:bulb', 8, 5).at(0, 0, .1).tag(rnd()), beam((0, 0, .4), (0, 0, 1.92), .03, .03, 'wall:grey')]).at(x, y, 8.72), to=C); R.lamp(x, y, 8.4, '#FFF0D0', 11)
    R.add(sphere(.11, 'volley').at(2.2, 13.6, 9.29, 40, 30), to=C)  # 卡在桁架上的排球
    # ---- 高窗的光束 ----
    for y in BYC[:5]:
        for g in (0., .32): shafts(R, [(-10.86, y - 1.5 + g, 5.35 + g), (-10.86, y + 1.5 - g, 5.35 + g), (-10.86, y + 1.5 - g, 8.05 - g), (-10.86, y - 1.5 + g, 8.05 - g)], (.62, .3, -.62), to=BEAMS)
    # ---- 篮球架 ----
    R.add(hoop('silver').at(0, 4.6, 0, 180) + cat([beam((s * .45, 4.5, 3.14), (s * .45, uy + .05, 3.14), .06, .06, 'silver') + beam((s * .45, 4.5, 3.84), (s * .45, uy + .02, 3.22), .05, .05, 'silver') for s in (-1, 1)] + [beam((-.45, 3.7, 3.14), (.45, 3.7, 3.14), .05, .05, 'silver')]))
    hx_, hy_, hr = -3.3, 21.7, 20; R.add(hoop_stand().at(hx_, hy_, 0, hr)); q = math.radians(hr); bx, by = hx_ - 2.15 * math.sin(q), hy_ + 2.15 * math.cos(q); R.colr(bx, by, 1.1, 1.6, 2.2, hr); R.foot(bx - .5, by - .7, bx + .5, by + .7)
    # ---- 看台下：西侧器材 ----
    R.put(cage('basket', 14), -10.1, 3.2, 90, col=(1.2, .74, .95)); R.put(cage('volley', 11), -10.1, 4.75, 90, col=(1.2, .74, .95)); R.put(vault(), -9.75, 8.7, 78, col=(1.14, .76, 1.1)); R.put(box(1.1, .55, .14, 'tr:oak', .015) + quad4([(-.5, -.27, .142), (.5, -.27, .142), (.5, .27, .2), (-.5, .27, .2)], 'slate'), -8.95, 9.75, 200, col=(1.1, .56, .2)) if 0 else None
    ms, mz = mats(8); R.put(ms, -9.85, 12.0, 90, col=(2.0, 1.22, mz)); R.add(sphere(.12, 'volley').at(-9.7, 12.5, mz + .11, 20, 50)); ms2, mz2 = mats(4); R.put(ms2, -9.9, 14.4, 88, col=(2.0, 1.22, mz2)); R.add(cushion(.36, 'sakura', .1).at(-10.2, 13.8, mz2) + book(m='amber').at(-9.7, 14.3, mz2, 30))
    for i in range(3): R.add(hurdle().at(-10.4 + i * .575, 16.75, 0, -90))
    R.put(umpire(), -10.0, 6.75, 90, col=(.72, 1.0, 2.0))
    R.foot(-10.5, 16.2, -8.75, 17.3); R.col(-10.45, 16.2, 0, -8.72, 17.25, .82); R.put(net_posts(), -10.5, 18.75, 90, col=(1.05, .46, 2.3))
    # 东侧：休息的长凳、战术板、肋木、折叠椅
    for y in (5.6, 8.1): R.put(bench(2.2, .44, 'tr:oak'), 9.75, y, 0, col=(.36, 2.24, .46))
    R.add(box(.3, .5, .035, 'sakura', .012).at(9.75, 5.2, .44, 6) + box(.3, .46, .03, 'white', .012).at(9.74, 5.21, .475, -4) + bag('azure', .5).at(9.75, 6.3, .44, 84) + bottle(.24, .035, 'sky', 'white', 7).at(9.68, 5.72, .44) + bottle(.24, .035, 'mint', 'claude', 7).at(9.82, 5.86, .44) + bag('claude', .42).at(9.8, 8.8, .44, 96) + bottle(.26, .036, 'ice', 'navy', 7).at(9.7, 7.6, .44) + box(.34, .44, .02, 'navy', 0).at(9.76, 7.95, .44, 12)); R.put(shoe('claude').at(-.075) + shoe('claude').at(.085, .05, 0, 14), 9.25, 6.2, 80); R.put(sphere(.12, 'basket'), 9.3, 7.4, 0, .12) if 0 else R.add(sphere(.12, 'basket').at(9.22, 7.5, .113, 30, 60)); R.put(tactic(), 9.9, 10.2, -62, col=(1.42, .5, 1.8))
    R.hang(wall_bars(1.7), 'E', 13.62); R.foot(10.8, 12.7, 11, 14.5); R.col(10.84, 12.7, 0, 11, 14.55, 2.6); R.put(chair_cart(), 9.9, 16.6, 90, col=(1.52, .58, 1.1)); R.put(chair_cart(6), 9.9, 18.45, 90, col=(1.52, .58, 1.1))
    # 南墙下：鞋柜、公告、AED
    for x in (-6.9, -5.3, -3.7): R.put(shoe_rack(), x, y0 + .2, 180, col=(1.5, .38, 1.2))
    R.put(bench(1.9, .4, 'azure'), -5.3, 1.45, 90, col=(.34, 1.92, .42)); R.add(shoe('navy').at(-4.6, 1.15, 0, 170) + shoe('navy').at(-4.44, 1.2, 0, 190)); R.hang(card('pr:rule', .5), 'S', -2.35, 1.35); R.add(plant_leafy(.5, 10, .22, .1, r=.08, pm='white', ph=.13).at(-7.35, .32, 1.18) + box(.34, .24, .16, 'tan', 0, fm={'f': 'pr:gbox'}).at(-3.5, .32, 1.18, 176))
    R.hang(cat([box(2.5, .24, .035, 'tr:walnut', .008, True).at(0, -.12)] + [box(.03, .2, .16, 'tr:walnut', .006, True).at(x, -.1, -.16) for x in (-1.0, 1.0)] + [trophy(q, m).at(x, -.12, .035, rz) for x, q, m, rz in ((-1.02, .78, 'silver', 8), (-.66, 1.0, 'gold', -5), (-.2, 1.42, 'gold', 0), (.28, .92, 'honey', 12), (.62, .62, 'silver', -9), (.94, .5, 'gold', 4))] + [framed('pr:p_bb', .2, fr='honey', bw=.014, th=.02).at(1.14, -.07, .052, 0, -12)]), 'S', -5.3, 1.72)
    R.hang(pennant('冠军'), 'S', -7.35, 1.5); R.hang(pennant('友谊第一', 'pine', .54), 'S', -3.42, 1.5)
    R.hang(bulletin(3.7, 1.35, 'tan'), 'S', 4.9, 1.1)
    for x, z, n, w, q in ((-1.42, .1, 'sched', .82, 0), (-.5, .16, 'record', .8, 1), (.36, .12, 'proc', .74, -1), (1.08, .4, 'p_bb', .58, 1.5), (1.62, .1, 'p_vb', .4, -2)): h = w * aspect('pr:' + n); R.hang(card('pr:' + n, w, th=.004).at(ry=q) + cat([ball(.013, m, 5, 3).at(s_ * w * .4, -.008, h - .04) for s_, m in ((-1, 'red'), (1, 'azure'))]), 'S', 4.9 - x, 1.1 + z, .011)
    R.hang(box(.36, .16, .5, 'white', .015, True, fm={'k': None}).at(0, -.08) + quad(.3, .3 * aspect('pr:aed'), 'pr:aed').at(0, -.163, .025), 'S', 2.55, 1.2); R.hang(extinguisher(), 'S', 7.4, 0, .1); R.foot(7.3, .12, 7.5, .3); R.put(cat([box(.5, .36, .54, 'azure', .02, True), box(.46, .32, .02, 'dark', 0, True).at(z=.53)] + [beam((x, .02, .45), (x + .1 * s, .1, 1.35), .025, .025, 'tr:honey') + box(.3, .06, .14, c, .01, True).at(x + .1 * s, .1, 1.3) for x, s, c in ((-.12, -.3, 'white'), (.12, .4, 'sky'))]), 8.0, .42, 0, col=(.52, .4, .6))
    # 场上散落的球
    for x, y, k in ((-3.4, 8.8, 'basket'), (2.7, 6.4, 'basket'), (5.6, 17.6, 'volley'), (-5.8, 20.9, 'basket')): R.add(sphere(.122, k).at(x, y, .121, rnd(0, 360), rnd(0, 180)).hung())
    R.hang(switch(4), 'N', -6.98, 1.2, oN); R.hang(speaker_box(.42, .74, .34, 'slate', 'ink').at(0, 0, 0, 0, -12), 'N', -7.25, 5.0, oN - .06) if 0 else None
    for s in (-1, 1): R.hang(box(.5, .4, .9, 'slate', .03, True).at(0, -.24, 0) + quad(.42, .8, 'ink').at(0, -.443, .05) + cat([up(lathe([(.0, 0), (.06, .005), (.15, .035), (.17, .03)][::-1], 12, 'gun')).at(0, -.446, z) for z in (.25, .62)]) + beam((0, 0, .45), (0, -.1, .45), .1, .1, 'gun'), 'N', s * 7.35, 5.6, oN)
    # ---- 地面：木地板和球场线 ----
    lw = .06; hx, yb0, yb1 = 6.6, 3.4, 24.4; Z = [(rect(x0, y0, x1, SY), 'gym')]; add = lambda p, m: Z.append((p, m))
    for s, yb in ((1, yb0), (-1, yb1)):
        cy = yb + s * 1.575; ang = math.degrees(math.asin(1.2 / 5.9)) if 0 else 0
        for r, m in ((5.9, 'white'), (5.9 - lw, 'gym')):
            arc = [(r * math.cos(q), cy + s * r * math.sin(q)) for q in np.linspace(0, math.pi, 27)]; add(([(r, yb)] + arc + [(-r, yb)])[::s], m)
        fy = yb + s * 5.8
        for r, m in ((1.8, 'white'), (1.8 - lw, 'gym')): add([(r * math.cos(q), fy + s * r * math.sin(q)) for q in np.linspace(0, math.pi, 17)][::s], m)
        add(rect(-2.45, min(yb, fy), 2.45, max(yb, fy)), 'white'); a, b = sorted((yb, fy - s * lw)); add(rect(-2.45 + lw, a, 2.45 - lw, b), 'sky')
    for p in rects(-hx, yb0 - lw, hx, yb1 + lw, lw): add(p, 'white')
    add(rect(-hx, HK - lw / 2, hx, HK + lw / 2), 'white')
    add(ring_poly(1.92, 30, (0, HK)), 'white'); add(ring_poly(1.86, 30, (0, HK)), 'pr:emblem')
    for p in rects(-4.5, 4.9, 4.5, 22.9, .05): add(p, 'coral')
    for y in (HK - 3, HK + 3): add(rect(-4.45, y - .025, 4.45, y + .025), 'coral')
    R.floor(Z, rot=('gym',), grid=2.2)
    # ---- 布局 ----
    R.col(x0 - .5, y0 - .5, -.5, x1 + .5, SY + 1, 0); R.col(x0 - .5, y0 - .24, 0, x0, SY, 9.5); R.col(x1, y0 - .24, 0, x1 + .5, SY, 9.5); R.col(x0 - .5, y0 - .24, 0, -1.2, y0, 9.5); R.col(1.2, y0 - .24, 0, x1 + .5, y0, 9.5); R.col(-1.2, y0 - .24, 2.3, 1.2, y0, 9.5); R.col(-wg, SY, 0, wg, y1 + .3, SH)
    for s in (-1, 1): a, b = sorted((s * 6.6, s * 11.5)); R.col(a, SY, 0, b, SY + .3, 9.5); a, b = sorted((s * wg, s * 11.5)); R.col(a, SY, 0, b, y1 + .3, 7)
    R.col(-wg, y1, SH, wg, y1 + .5, 7); R.col(-6.6, SY, 6.0, 6.6, SY + .3, 9.5); yp = y0 - .24; R.col(-1.9, yp - 1.5, -.5, 1.9, yp, 0); R.col(-2.2, yp - 1.8, 0, 2.2, yp - 1.5, 3); R.col(-2.2, yp - 1.5, 0, -1.9, yp, 3); R.col(1.9, yp - 1.5, 0, 2.2, yp, 3)
    J = R.J; J['spawns'] = [dict(id='entry', pos=[0, 0, 1.3], yaw=0), dict(id='stage', pos=[0, SH, 28.6], yaw=180)]; J['doors'] = [dict(id='gym', name='体育馆', pos=[0, 0, 0], yaw=180, width=2.4)]
    S = R.spot; S('look', 'look_banner', '横幅', 1.6, 21.6, 0, text='「共生计划 第一期」。字是新印的，挂钩是旧的。'); S('look', 'look_lectern', '演讲台', -2.6, 27.55, 0, SH, '稿子最后一行用铅笔改过：「名单读完了。到场的只有三位，也够了。」'); S('look', 'look_tags', '空着的椅子', -.6, 29.7, 0, SH, '八把椅子，三把系着彩带。另外五把上放着名牌：「调试中」。'); S('look', 'look_piano', '三角钢琴', 3.4, 28.3, 42, SH, '谱架上夹着邀请卡。中央 C 有一点点走音。'); S('sit', 'sit_stage', '舞台边', 2.4, SY + .2, 180, SH, '坐在这里，脚刚好够不到地。')
    S('look', 'look_vault', '跳箱', -8.05, 8.35, 270, text='校纪录是八层。体操部说，八层那天垫子铺了三张。'); S('sit', 'sit_mats', '垫子堆', -9.35, 14.4, 90, mz2, '坐垫和看到一半的书。规定第 3 条：垫子不是床。'); S('look', 'look_trophy', '奖杯架', -5.3, 2.15, 180, text='最高的一座是篮球部的区冠军。最矮的写着「最佳啦啦队」，擦得比谁都亮。'); S('look', 'look_balls', '球筐', -8.9, 4.2, 270, text='篮球筐里混进了两个排球。每天都有人放错。'); S('look', 'look_tactic', '战术板', 8.95, 9.4, 60, text='「跑起来！」「传球要看人」。箭头画着画着打成了结。'); S('sit', 'sit_bench', '场边长凳', 9.72, 7.85, 270, .44, '毛巾是谁的？叠得很整齐，还是温的。'); S('look', 'look_score', '记分牌', 8.4, 23.6, 0, text='28 比 27，第四节。时间停在 00:00，没有人舍得按清零。'); S('look', 'look_record', '校纪录', 5.35, 1.35, 180, text='最下面一行空着，写着「等你来填」。DeepSeek 的 50 米：47 秒，「她说在想怎么起跑」。'); S('look', 'look_shoes', '鞋柜', -3.35, 1.2, 180, text='换室内鞋。最下面一格有双小一号的，鞋带还没系过。')
    S('look', 'look_truss', '卡住的排球', 2.2, 11.6, 0, text='桁架上卡着一个排球。传说是前年卡上去的，谁打下来谁当部长。'); S('sit', 'sit_gallery', '二层看台', -9.72, 9.0, 90, F2 + .46, '从这里看，场上的人都小小的，笑声倒是很清楚。'); S('photo', 'photo_gallery', '看台俯瞰', 0, 1.9, 0, F2, '整座球场和舞台都在画面里，光从左边的高窗斜着落下来。'); S('look', 'look_hoop', '借站的篮球架', -3.5, 24.9, 160, text='底座上贴着纸条：「篮球架暂停营业。典礼借用场地，先站这边。」'); S('look', 'look_umpire', '裁判椅', -8.75, 6.75, 270, text='「请不要在上面睡觉。」下面多了一行蓝笔字：「D：已读。」'); S('talk', 'talk_teacher', '体育老师', -7.2, 24.9, 321, text='「器材用完放回原位。跳箱六个人抬，别逞能。」')
    for x, y, yaw, p, w, z in ((-8.0, 25.9, 150, 'stand', 'adult', 0), (4.8, 9.6, 300, 'chat', 'student', 0), (4.0, 10.4, 130, 'chat', 'student', 0), (-2.0, 9.6, 0, 'stand', 'student', 0), (7.4, 14.0, 270, 'lean', 'student', 0), (-7.4, 17.0, 90, 'phone', 'student', 0), (1.6, 28.4, 180, 'stand', 'any', SH), (-3.6, 28.6, 180, 'stand', 'any', SH), (3.0, 1.9, 0, 'stand', 'student', F2), (-9.0, 14.6, 90, 'lean', 'student', F2), (9.0, 6.0, 270, 'chat', 'student', F2)): R.stand(x, y, yaw, p, w, z)
    for x, y, yaw in ((-9.72, 6.2, 90), (-9.72, 12.4, 90), (9.72, 8.4, 270), (9.72, 9.2, 270), (-10.46, 7.4, 90)): R.stand(x, y, yaw, 'sit', 'student', F2 + (.46 if abs(x) < 10 else .88))
    N = [(0, .8), (0, 3.3), (-7.4, 3.3), (7.4, 3.3), (-7.4, 9.0), (7.4, 9.0), (0, 9.0), (-7.4, 13.9), (0, 13.9), (7.4, 13.9), (-7.4, 19.0), (0, 19.0), (7.4, 19.0), (-7.4, 23.0), (7.4, 23.0), (-1.2, 23.0), (3.0, 23.0), (-5.75, 24.6), (5.75, 24.6), (-5.75, 27.1, SH), (5.75, 27.1, SH), (-1.0, 27.1, SH), (-8.6, 25.95), (-10.25, 25.75), (-10.25, 19.75, F2), (-8.85, 19.2, F2), (-8.85, 10.0, F2), (-8.85, 1.9, F2), (0, 1.9, F2), (8.85, 1.9, F2), (8.85, 10.0, F2), (8.85, 19.2, F2), (10.25, 19.75, F2), (10.25, 25.75), (8.6, 25.95)]
    E = [(0, 1, 2), (1, 2, 1.8), (1, 3, 1.8), (2, 4, 1.5), (3, 5, 1.5), (4, 6, 2), (5, 6, 2), (1, 6, 2), (4, 7, 1.5), (6, 8, 2), (5, 9, 1.5), (7, 8, 2), (8, 9, 2), (7, 10, 1.5), (8, 11, 2), (9, 12, 1.5), (10, 11, 2), (11, 12, 2), (10, 13, 1.5), (12, 14, 1.5), (14, 16, 1.4), (15, 16, 1.4), (15, 11, 1.4), (16, 11, 1.4), (13, 17, 1.2), (14, 18, 1.2), (17, 19, 1), (18, 20, 1), (19, 21, 1), (20, 21, 1), (13, 22, 1), (22, 23, 1), (23, 24, 1), (24, 25, 1), (25, 26, 1), (26, 27, 1), (27, 28, 1), (28, 29, 1), (29, 30, 1), (30, 31, 1), (31, 32, 1), (32, 33, 1), (33, 34, 1), (34, 14, 1)]
    J['walk'] = K.walk(N, E, 2); J['sounds'] = [dict(kind='indoor', pos=[0, 2, 14], radius=18)]; J['areas'] = [dict(name='球场', center=[0, 13.9], size=[13.2, 21]), dict(name='舞台', center=[0, 29.4], size=[17.2, 5.3]), dict(name='西看台', center=[-9.6, 10], size=[2.8, 19.8]), dict(name='东看台', center=[9.6, 10], size=[2.8, 19.8])]
    return R
