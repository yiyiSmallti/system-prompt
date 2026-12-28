"""city_edge 的部件：树、房子、公寓、高楼、桥、铁路、船、灯塔、摩天轮……

除特别说明外，每个部件原点在底面中心，正面朝 -Y（南），用 G.place(x, y, z, yaw) 摆放，yaw 为罗盘角。
h 是空气透视档（见 lib.HAZE_F），lod 0 近处、1 中距离、2 远处。
"""
import math
import numpy as np
from lib import *
import lib as L
import paint as T

rng = np.random.default_rng


def register():
    for h in range(6):
        material('M_paint%d' % h, 'opaque', '#FFFFFF', shade_for(h), 'palette.png')
    material('M_wall', 'opaque', '#FFFFFF', shade_for(0), 'strips.png')
    material('M_wall_far', 'opaque', '#FFFFFF', shade_for(2), 'strips_far.png')
    material('M_detail', 'opaque', '#FFFFFF', shade_for(0), 'detail.png')
    material('M_plate', 'opaque', '#FFFFFF', shade_for(0), 'signs.png')
    material('M_ground', 'ground', '#FFFFFF', '#B6B2D4', 'ground.png')
    material('M_track', 'ground', '#FFFFFF', '#B7ACC9', 'track.png')
    material('M_paddy', 'ground', '#FFFFFF', '#BFC8E4', 'paddy.png')
    material('M_window', 'window', '#FFFFFF', '#ABAFDA', 'windows.png', night=1.2)
    material('M_window_far', 'window', '#FFFFFF', '#B0C0E6', 'windows_far.png', night=.9)
    material('M_tower', 'window', '#E0EBF8', '#A5C0EA', 'skyline.png', night=.8)
    material('M_sakura', 'opaque', '#FFFFFF', '#DDBDE4', 'crown.png')
    material('M_green', 'opaque', '#FFFFFF', '#8FB6C8', 'crown.png')
    material('M_sakura_leaf', 'cutout', '#FFFFFF', '#DDBDE4', 'leaf.png')
    material('M_green_leaf', 'cutout', '#FFFFFF', '#8FB6C8', 'leaf.png')
    material('M_forest', 'opaque', '#FFFFFF', '#98BAD6', 'mount.png')
    material('M_ridge', 'opaque', '#FFFFFF', '#D2E0F6', 'mount.png')
    material('M_sign', 'sign', '#FFFFFF', '#C2BCDE', 'signs.png', night=1.4)
    material('M_lamp_warm', 'lamp', '#FFE9BC', '#FFE9BC', night=2.2)
    material('M_lamp_red', 'lamp', '#FF6A5C', '#FF6A5C', night=2.4)
    material('M_lamp_green', 'lamp', '#3FBF7F', '#3FBF7F', night=3)
    material('M_sea', 'water', '#FFFFFF', '#C6D8F0', 'sea.png')
    material('M_river', 'water', '#FFFFFF', '#C2D2EC', 'river.png')


# ---------------------------------------------------------------- 取贴图
def S(name, far=False):
    y, h = T.STRIPS[name]
    return Look('M_wall_far' if far else 'M_wall', T.strip_uv('strips', y, h, 1.5), per=8.0)


def Gd(name, per=16.0):
    y, h = T.GROUND[name]
    return Look('M_ground', T.strip_uv('ground', y, h, 1.5), per=per)


def Wn(group, i, far=False):
    q = T.WIN[group]
    return Look('M_window_far' if far else 'M_window', T.rect_uv('windows', *q[int(i) % len(q)], 1.5))


def D(name, i=None):
    q = T.DET[name]
    return Look('M_detail', T.rect_uv('detail', *(q if i is None else q[int(i) % len(q)]), 1.5))


def Sg(name, lit=True):
    return Look('M_sign' if lit else 'M_plate', T.rect_uv('signs', *T.SIGN[name], 1.0))


def Cr(name, k=1.0):
    y, h = T.CROWN[name]
    u = T.strip_uv('crown', y, h, 3)
    return Look('M_sakura' if name.startswith('sak') else 'M_green', u)


def Lf(name):
    return Look('M_sakura_leaf' if name.startswith('sak') else 'M_green_leaf', T.rect_uv('leaf', *T.LEAF_SPR[name], 1))


def LfS(name, per=16.0):
    y, h = T.LEAF_STRIP[name]
    return Look('M_green_leaf', T.strip_uv('leaf', y, h, 1), per=per)


def Sk(i):
    i = int(i) % 16
    return Look('M_tower', T.rect_uv('skyline', (i % 8) * 256, (i // 8) * 512, 256, 512, 1.5))


def Mt(name, per, mat='M_forest'):
    y, h = T.MOUNT[name]
    return Look(mat, T.strip_uv('mount', y, h, 2), per=per)


def Pd(i):
    return Look('M_paddy', T.strip_uv('paddy', i * 128, 128, 1.5), per=64.0)


LAMP_W, LAMP_R, LAMP_G = (Look(m, (.5, .5, .5, .5)) for m in ('M_lamp_warm', 'M_lamp_red', 'M_lamp_green'))
P = paint


def put(g, side, lx, z, w, d, out=0.0):
    """把画在 y=0、朝 -Y 的件贴到宽 w 深 d 的盒子某一面上。lx 从外面看向右为正。"""
    D_ = d / 2 if side in 'sn' else w / 2
    return g.move(lx, -D_ - out, z).rotz({'s': 0, 'n': 180, 'w': -90, 'e': 90}[side])


def pane(w, h, look, y=-.04, ao=(1, .9), B=0.0):
    return quads([[(-w / 2, y, 0), (w / 2, y, 0), (w / 2, y, h), (-w / 2, y, h)]], look, ao, B=B)


def ring(x0, x1, z0, z1, t, y0, y1, look, ao=1.0):
    """窗框圈：正面在 y1（更靠外），宽 t，伸进到 y0。"""
    o = np.array(((x0 - t, z0 - t), (x1 + t, z0 - t), (x1 + t, z1 + t), (x0 - t, z1 + t)))
    i = np.array(((x0, z0), (x1, z0), (x1, z1), (x0, z1)))
    A = []
    for k in range(4):
        a, b, c, d = o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k]
        A.append(((a[0], y1, a[1]), (b[0], y1, b[1]), (c[0], y1, c[1]), (d[0], y1, d[1])))
        A.append(((b[0], y1, b[1]), (a[0], y1, a[1]), (a[0], 0, a[1]), (b[0], 0, b[1])))
        A.append(((d[0], y1, d[1]), (c[0], y1, c[1]), (c[0], y0, c[1]), (d[0], y0, d[1])))
    return quads(A, look, ao)


def window(w, h, look, lod=1, frame=None, sill=True, B=0.0):
    fr = frame or P('white_m')
    if lod == 0:
        g = [pane(w, h, look, -.015, (.95, .74), B), ring(-w / 2, w / 2, 0, h, .06, -.015, -.085, fr)]
        if sill:
            g.append(box(-w / 2 - .12, w / 2 + .12, -.16, 0, -.13, -.06, fr, 'swetb'))
        return join(g)
    g = [pane(w, h, look, -.022, (1, .84), B)]
    if sill:
        g.append(box(-w / 2 - .08, w / 2 + .08, -.13, 0, -.09, 0, fr, 'st' if lod == 1 else 's'))
    return join(g)


def walls(w, d, z0, z1, look, faces='snwe', eave=.45, foot=0.0, ao=1.0):
    """四面墙，檐下和墙脚各分出一条压暗的带。"""
    zs = [z0]
    R = [.80 if foot else ao]
    if foot:
        zs.append(z0 + foot)
        R.append(ao)
    if eave:
        zs.append(z1 - eave)
        R.append(ao)
    zs.append(z1)
    R.append(ao * (.68 if eave else 1))
    v0, v1 = look.r[1], look.r[3]
    out = []
    for a, b, p, q in zip(zs[:-1], zs[1:], R[:-1], R[1:]):
        lk = Look(look.mat, (look.r[0], v0 + (v1 - v0) * (a - z0) / (z1 - z0), look.r[2], v0 + (v1 - v0) * (b - z0) / (z1 - z0)), look.per)
        out.append(box(-w / 2, w / 2, -d / 2, d / 2, a, b, lk, faces, (p, q)))
    return join(out)


# ================================================================ 屋顶
def roof_gable(w, d, z, pitch, over, look, trim, axis='x', soffit=None, lod=1, verge=.35):
    """双坡顶：axis='x' 时屋脊沿 X。盖在 w×d 的墙上，檐口外挑 over。返回屋顶（含山墙三角由 gable 另给）。"""
    if axis == 'y':
        return roof_gable(d, w, z, pitch, over, look, trim, 'x', soffit, lod, verge).rotz(90)
    t = .13
    hx, hy = w / 2 + verge, d / 2 + over
    s = math.tan(math.radians(pitch))
    zr = z + d / 2 * s + t                                   # 屋脊上皮
    ze = zr - hy * s
    g = [quads([((-hx, -hy, ze), (hx, -hy, ze), (hx, 0, zr), (-hx, 0, zr)), ((hx, hy, ze), (-hx, hy, ze), (-hx, 0, zr), (hx, 0, zr))], look),
         quads([((-hx, -hy, ze - t), (hx, -hy, ze - t), (hx, -hy, ze), (-hx, -hy, ze)), ((hx, hy, ze - t), (-hx, hy, ze - t), (-hx, hy, ze), (hx, hy, ze))], trim, .92)]
    A = []
    for sx in (-1, 1):                                       # 山面封檐板
        for sy in (-1, 1):
            a, b = (sx * hx, sy * hy, ze), (sx * hx, 0, zr)
            q = ((a[0], a[1], a[2] - t), (b[0], b[1], b[2] - t), b, a)
            A.append(q if sx * sy < 0 else (q[1], q[0], q[3], q[2]))
    g.append(quads(A, trim, .95))
    so = soffit or trim
    g.append(quads([((hx, -hy, ze - t), (-hx, -hy, ze - t), (-hx, 0, zr - t), (hx, 0, zr - t)), ((-hx, hy, ze - t), (hx, hy, ze - t), (hx, 0, zr - t), (-hx, 0, zr - t))], so, .62))
    if lod < 2:
        g.append(box(-hx - .02, hx + .02, -.14, .14, zr - .05, zr + .09, trim, 'snwet'))
    return join(g)


def gable_wall(w, d, z, pitch, look, axis='x'):
    """山墙上的三角形。"""
    if axis == 'y':
        return gable_wall(d, w, z, pitch, look, 'x').rotz(90)
    h = d / 2 * math.tan(math.radians(pitch))
    return join([tri((w / 2, -d / 2, z), (w / 2, d / 2, z), (w / 2, 0, z + h), look, .9), tri((-w / 2, d / 2, z), (-w / 2, -d / 2, z), (-w / 2, 0, z + h), look, .9)])


def roof_hip(w, d, z, pitch, over, look, trim, soffit=None, lod=1):
    if d > w:
        return roof_hip(d, w, z, pitch, over, look, trim, soffit, lod).rotz(90)
    t = .13
    hx, hy = w / 2 + over, d / 2 + over
    s = math.tan(math.radians(pitch))
    ze = z - over * s + t
    zr = ze + hy * s
    rx_ = hx - hy
    p = [(-hx, -hy, ze), (hx, -hy, ze), (hx, hy, ze), (-hx, hy, ze)]
    a, b = (-rx_, 0, zr), (rx_, 0, zr)
    k = hy / (2 * hx)
    g = [quads([(p[0], p[1], b, a), (p[2], p[3], a, b)], look, st=((0, 0), (1, 0), (1 - k, 1), (k, 1)))]
    for q0, q1, c in ((p[1], p[2], b), (p[3], p[0], a)):
        g.append(tri(q0, q1, c, look))
    lo = [(x, y, zz - t) for x, y, zz in p]
    g.append(quads([(lo[i], lo[(i + 1) % 4], p[(i + 1) % 4], p[i]) for i in range(4)], trim, .92))
    iw, id_ = w / 2 - .02, d / 2 - .02
    inn = [(-iw, -id_, z - .02), (iw, -id_, z - .02), (iw, id_, z - .02), (-iw, id_, z - .02)]
    g.append(quads([(lo[(i + 1) % 4], lo[i], inn[i], inn[(i + 1) % 4]) for i in range(4)], soffit or trim, .62))
    if lod < 2:
        if rx_ > .2:
            g.append(box(-rx_, rx_, -.13, .13, zr - .06, zr + .08, trim, 'snwet'))
        if lod == 0:
            for q, c in ((p[0], a), (p[1], b), (p[2], b), (p[3], a)):
                g.append(beam((q[0], q[1], q[2] + .03), (c[0], c[1], c[2] + .02), .2, .12, trim))
    return join(g)


def flat_roof(w, d, z, wall, h=0, par=.7, t=.18, floor=None, faces='snwe'):
    """女儿墙平顶：外墙接着往上 par 米，压顶外挑，里面是防水层。"""
    ix, iy = w / 2 - t, d / 2 - t
    c = .06
    zt = z + par + .1
    fl = floor or P('conc', h)
    cap = P('conc_l', h)
    g = [box(-w / 2, w / 2, -d / 2, d / 2, z, z + par, wall, faces),
         quads([((ix, -iy, z + .02), (-ix, -iy, z + .02), (-ix, -iy, zt), (ix, -iy, zt)), ((-ix, iy, z + .02), (ix, iy, z + .02), (ix, iy, zt), (-ix, iy, zt)),
                ((-ix, -iy, z + .02), (-ix, iy, z + .02), (-ix, iy, zt), (-ix, -iy, zt)), ((ix, iy, z + .02), (ix, -iy, z + .02), (ix, -iy, zt), (ix, iy, zt))], wall, (.62, .95)),
         quads([((-ix, -iy, z + .02), (ix, -iy, z + .02), (ix, iy, z + .02), (-ix, iy, z + .02))], fl, .9)]
    o = ((-w / 2 - c, -d / 2 - c), (w / 2 + c, -d / 2 - c), (w / 2 + c, d / 2 + c), (-w / 2 - c, d / 2 + c))
    i = ((-ix, -iy), (ix, -iy), (ix, iy), (-ix, iy))
    A = [((*o[k], zt), (*o[(k + 1) % 4], zt), (*i[(k + 1) % 4], zt), (*i[k], zt)) for k in range(4)]
    A += [((*o[k], z + par - .02), (*o[(k + 1) % 4], z + par - .02), (*o[(k + 1) % 4], zt), (*o[k], zt)) for k in range(4)]
    b = ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))
    A += [((*o[(k + 1) % 4], z + par - .02), (*o[k], z + par - .02), (*b[k], z + par - .02), (*b[(k + 1) % 4], z + par - .02)) for k in range(4)]
    g.append(quads(A, cap))
    return join(g)


# ================================================================ 小件
def ac_unit(h=0, sprite=True):
    g = box(-.4, .4, -.17, .17, 0, .6, P('conc_l', h), 'wet')
    return join([g, quads([[(-.4, -.17, 0), (.4, -.17, 0), (.4, -.17, .6), (-.4, -.17, .6)]], D('ac') if sprite and h == 0 else P('steel', h)),
                 box(-.42, .42, -.2, .2, -.1, 0, P('steel_d', h), 'snwetb')])


def antenna(h=0):
    g = [bar((0, 0, -.6), (0, 0, 1.9), .025, 3, P('steel_d', h))]
    for k, z in enumerate((1.75, 1.45)):
        g.append(beam((0, -.7, z), (0, .7, z), .03, .03, P('steel_d', h)))
        for i in range(4):
            y = -.55 + i * .36
            w = .34 - .04 * i
            g.append(quads([((-w, y, z), (w, y, z), (w, y, z + .035), (-w, y, z + .035))], P('steel_d', h)).two(.03))
    return join(g)


def water_tank(h=0, s=1.0):
    g = [cbox(0, 0, .55, 2.0 * s, 1.6 * s, 1.5 * s, .08, P('cream', h), (.86, 1))]
    for x in (-.8, .8):
        for y in (-.6, .6):
            g.append(beam((x * s, y * s, 0), (x * s, y * s, .55), .12, .12, P('steel_d', h), .8))
    g.append(box(-1.05 * s, 1.05 * s, -.85 * s, .85 * s, .47, .56, P('steel_d', h), 'snwetb'))
    return join(g)


def lamp_post(kind=0, h=0, H=6.5, arm=1.6, lite=False):
    """路灯：0 弯臂路灯（臂朝 -Y），1 复古双头灯。"""
    c = P('steel' if kind == 0 else 'dark_m', h)
    if kind == 0:
        p = [(0, 0, 0), (0, 0, H * .78), (0, -arm * .18, H * .93), (0, -arm * .55, H), (0, -arm, H + .02)]
        g = [tube(p, [.085, .06, .055, .05, .045], 5, c), cbox(0, 0, 0, .3, .3, .28, .03, c, .85),
             box(-.13, .13, -arm - .5, -arm + .06, H - .03, H + .08, c, 'snwet'), box(-.1, .1, -arm - .46, -arm + .02, H - .06, H - .03, LAMP_W, 'bsnwe')]
        return join(g)
    if h or lite:                                            # 隔着河看的：只留剪影
        g = [box(-.2, .2, -.2, .2, -.3, .4, c, 'snwet'), bar((0, 0, .35), (0, 0, H - .22), .07, 4, c), box(-.55, .55, -.04, .04, H - .59, H - .49, c, 'snwetb')]
        for sx in (-1, 0, 1):
            z = H - .5 if sx else H - .25
            g.append(box(sx * .52 - .17, sx * .52 + .17, -.17, .17, z, z + .46, LAMP_W, 'snweb'))
            g.append(box(sx * .52 - .21, sx * .52 + .21, -.21, .21, z + .44, z + .54, c, 'snwetb'))
        return join(g)
    g = [lathe([(.2, 0), (.2, .25), (.09, .45), (.06, H * .5), (.05, H - .24)], 6, c, sharp=(1,)),
         beam((-.55, 0, H - .55), (.55, 0, H - .55), .06, .07, c, ends=True)]
    for sx in (-1, 0, 1):
        z = H - .53 if sx else H - .25
        g.append(lathe([(.05, z), (.16, z + .12), (.2, z + .42)], 6, LAMP_W, cx=sx * .52))
        g.append(lathe([(.2, z + .42), (.25, z + .43), (.03, z + .62)], 6, c, cx=sx * .52, sharp=(1,)))
    return join(g)


def railing(path, h=0, H=1.1, post=2.0, look='white_m', bars=True, rails=(1.0,), r=.03, sides=1, foot=0.0):
    """沿折线的栏杆：立柱、横杆、中间竖杆用镂空贴图。朝行进方向右侧为正面；sides=2 双面。"""
    p = np.asarray(path, float)
    c = P(look, h)
    L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(1, int(round(L_[-1] / post)))
    q = np.stack([np.interp(np.linspace(0, L_[-1], n + 1), L_, p[:, k]) for k in range(3)], 1)
    g = []
    for a in q:
        g.append(box(a[0] - .035, a[0] + .035, a[1] - .035, a[1] + .035, a[2] + foot, a[2] + H, c, 'snwet', (.85, 1)))
    for z in rails:
        g.append(tube(p + (0, 0, H * z), r, 4, c, a0=45, flat=True))
    if bars:
        t0, t1 = .1, H - .04
        g.append(tube(p + (0, 0, t0), r * .7, 4, c, a0=45, flat=True))
        A = np.stack([p + (0, 0, t0), p + (0, 0, t1)], 1)
        s = grid(A, LfS('bars'), smooth=False)
        g.append(s if sides == 1 else s.two(.01))
    return join(g)


def guard_rail(path, h=0, look='white_m'):
    p = np.asarray(path, float)
    c = P(look, h)
    L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(1, int(round(L_[-1] / 2.0)))
    q = np.stack([np.interp(np.linspace(0, L_[-1], n + 1), L_, p[:, k]) for k in range(3)], 1)
    g = [box(a[0] - .05, a[0] + .05, a[1] - .05, a[1] + .05, a[2], a[2] + .74, P('steel', h), 'snwet', (.8, 1)) for a in q]
    S_ = [(-.03, .34), (.05, .39), (.02, .46), (.02, .53), (.05, .60), (-.03, .66)]
    t = np.gradient(p[:, :2], axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    rr = np.stack([t[:, 1], -t[:, 0]], 1)
    Q = np.empty((len(p), len(S_), 3))
    for k, (o, z) in enumerate(S_):
        Q[:, k, :2] = p[:, :2] + rr * (o + .07)
        Q[:, k, 2] = p[:, 2] + z
    g.append(grid(Q, c, smooth=False))
    return join(g)


def util_pole(h=0, H=9.0, xf=True, lod=0):
    g = [lathe([(.17, 0), (.11, H)], 6 if lod == 0 else 4, P('conc', h), (.85, 1)), disc(0, 0, H, .11, 6, P('conc', h))]
    for z, w in ((H - .5, .95), (H - 1.35, .8)):
        g.append(beam((-w, -.14, z), (w, -.14, z), .09, .09, P('steel_d', h), ends=True))
        for x in (-w * .9, -w * .3, w * .3, w * .9) if lod < 1 else ():
            g.append(box(x - .04, x + .04, -.18, -.1, z + .045, z + .2, P('white', h), 'snwet'))
    if xf:
        g.append(lathe([(.24, H - 3.0), (.27, H - 2.9), (.27, H - 2.2), (.1, H - 2.05), (0, H - 2.03)], 7, P('steel', h), cx=.42, cy=-.05, sharp=(1,)))
        g.append(box(.1, .42, -.09, -.01, H - 2.8, H - 2.7, P('steel_d', h), 'sntb'))
    if lod == 0:
        g.append(box(-.16, .16, -.2, -.1, 2.0, 2.9, P('yellow', h), 'swet'))
    return join(g)


def wires(a, b, sag=.5, r=.018, h=0, n=6, look='black'):
    t = np.linspace(0, 1, n + 1)[:, None]
    p = np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
    p[:, 2] -= sag * 4 * (t[:, 0] * (1 - t[:, 0]))
    return tube(p, r, 3, P(look, h))


def pole_wires(p0, p1, yaw, H=9.0, h=0, sag=.55, r=.018, n=5):
    """两根电线杆之间的五条线。yaw 是横担朝向。"""
    a = rz(180 - yaw)
    g = []
    for z, w in ((H - .5, .95), (H - 1.35, .8)):
        for x in ((-w * .9, w * .3, w * .9) if z > H - 1 else (-w * .9, w * .9)):
            o = a @ np.array((x, -.14, z + .2))
            g.append(wires(np.add(p0, o), np.add(p1, o), sag, r, h, n))
    return join(g)


def sign_post(name, w, hgt, H, h=0, lit=False, back=True, post='steel', r=.045):
    """立杆标牌：正面朝 -Y。"""
    g = [bar((0, .05, 0), (0, .05, H), r, 5, P(post, h))]
    g.append(box(-w / 2, w / 2, -.025, .025, H - hgt, H, P('steel', h), 'nwetb'))
    g.append(quads([((-w / 2, -.025, H - hgt), (w / 2, -.025, H - hgt), (w / 2, -.025, H), (-w / 2, -.025, H))], Sg(name, lit)))
    return join(g)


def car(col='sky', h=0, r=None, van=False):
    """小车，车头朝 -Y，长 3.5–4.2 米。"""
    Lh, W, H = (1.95, .78, 1.72) if van else (1.8, .78, 1.5)
    c = P(col, h)
    zb, zm = .24, .82 if not van else .92
    prof = [(-Lh, zb + .06), (-Lh + .06, zb), (Lh - .06, zb), (Lh, zb + .06), (Lh - .02, zm), (-Lh + (.12 if van else .55), zm + .04), (-Lh + .02, zm - .14)]
    A = []
    n = len(prof)
    for i in range(n):
        (y0, z0), (y1, z1) = prof[i], prof[(i + 1) % n]
        A.append(((W, y0, z0), (W, y1, z1), (-W, y1, z1), (-W, y0, z0)))
    g = [quads([q[::-1] if np.cross(np.subtract(q[2], q[0]), np.subtract(q[3], q[1])) @ (np.mean(q, 0) - (0, 0, .5)) < 0 else q for q in A], c)]
    for sx in (-1, 1):
        cap = polycap([(y, z, 0) for y, z in prof], c)
        PP = cap.P
        Q = np.stack([np.full(PP.shape[:2], sx * W), PP[..., 0], PP[..., 1]], -1)
        cap = G(Q, cap.UV, np.broadcast_to(np.array((sx, 0, 0.)), Q.shape).copy(), cap.C, cap.M)
        nn = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
        if nn[0] @ (sx, 0, 0) < 0:
            cap = G(Q[:, ::-1], cap.UV[:, ::-1], cap.N, cap.C, cap.M)
        g.append(cap)
    # 座舱：四面玻璃 + 顶
    y0, y1 = (-Lh + .2, Lh - .1) if van else (-Lh + .62, Lh - .16)
    t0, t1 = (y0 + .42, y1 - .1) if van else (y0 + .62, y1 - .42)
    wi = W - .12
    a = [(-W + .03, y0, zm), (W - .03, y0, zm), (W - .03, y1, zm), (-W + .03, y1, zm)]
    b = [(-wi, t0, H - .05), (wi, t0, H - .05), (wi, t1, H - .05), (-wi, t1, H - .05)]
    gl = P('glass_d', h)
    g.append(quads([(a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]) for i in range(4)], gl, (.9, 1)))
    g.append(quads([(b[0], b[1], b[2], b[3])], c))
    for sx in (-1, 1):                                       # 立柱
        for yy, yt in ((y0, t0), ((y0 + y1) / 2, (t0 + t1) / 2), (y1, t1)):
            g.append(beam((sx * (W - .02), yy, zm), (sx * (wi + .01), yt, H - .04), .07, .07, c))
    for sx in (-1, 1):
        for y in (-Lh + .66, Lh - .62):
            w = lathe([(.3, -.09), (.3, .09)], 8, P('rubber', h)).xf(ry(90)).move(sx * (W - .08), y, .3)
            f = disc(0, 0, 0, .3, 8, D('wheel') if h == 0 else P('steel_d', h)).xf(ry(90 * sx)).move(sx * (W + .012), y, .3)
            g += [w, f]
    g.append(box(-W + .06, -W + .32, -Lh - .02, -Lh + .05, zb + .32, zb + .46, P('white', h), 'st'))
    g.append(box(W - .32, W - .06, -Lh - .02, -Lh + .05, zb + .32, zb + .46, P('white', h), 'st'))
    g.append(box(-W + .06, -W + .26, Lh - .06, Lh + .02, zb + .34, zb + .5, P('red', h), 'nt'))
    g.append(box(W - .26, W - .06, Lh - .06, Lh + .02, zb + .34, zb + .5, P('red', h), 'nt'))
    return join(g)


# ================================================================ 树
def blob(c, r, seed, look, seg=8, ring_=5, center=None, lo=.60, bump=.13, uoff=None, vmin=-1.0, view=None, soft=0):
    """带起伏的树冠团。法线偏向整棵树的球面，明暗成片。"""
    q = rng(seed)
    n = Noise(seed % 997)
    r = np.array((r, r, r * .82) if np.isscalar(r) else r, float)
    az = np.linspace(0, 2 * math.pi, seg + 1) + q.random() * 6
    el = np.linspace(math.asin(vmin) if vmin > -1 else -math.pi / 2, math.pi / 2, ring_ + 1)
    A, E = np.meshgrid(az, el, indexing='ij')
    d = np.stack([np.cos(A) * np.cos(E), np.sin(A) * np.cos(E), np.sin(E)], -1)
    k = 1 + bump * n(d[..., 0] * 1.9 + d[..., 2] * 1.3 + 5, d[..., 1] * 1.9 - d[..., 2]) * 1.6
    k[-1] = k[0]
    Pp = np.asarray(c, float) + d * r * k[..., None]
    t = np.linspace(0, 1, ring_ + 1)
    ao = np.broadcast_to(np.interp(t, (0, .45, .8, 1), (lo, .86, 1, 1)), A.shape)
    u0 = q.random() if uoff is None else uoff
    q_ = Pp - np.asarray(c, float)
    if view is None or view == 'wrap':
        st = np.stack([u0 + (A - az[0]) / (2 * math.pi) * .55, np.broadcast_to(.02 + t * .96, A.shape)], -1)
    else:                                                    # 从观众方向正投影，正面不拉丝；侧面用深度错开
        vx, vy = np.array(view[:2], float) / math.hypot(view[0], view[1])
        side, dep = q_[..., 0] * -vy + q_[..., 1] * vx, q_[..., 0] * vx + q_[..., 1] * vy
        k_ = 128 / 1024 / (2 * r[2] * 1.06)
        st = np.stack([u0 + (side + .55 * np.where(side > 0, 1, -1) * (r[0] - dep) * .5) * k_, np.clip(.5 + (q_[..., 2] + dep * .22) / (2.3 * r[2]), .03, .97)], -1)
    g = grid(Pp, look, ao, closeu=True, st=st)
    if view == 'wrap':
        _lobes(g, np.asarray(c, float), r, u0, look)
    if center is not None:
        o = g.P - np.asarray(center, float)
        o /= np.maximum(np.linalg.norm(o, axis=-1, keepdims=True), 1e-6)
        N = g.N * .26 + o * .95 if soft else g.N * .5 + o * .75
        g.N = N / np.linalg.norm(N, axis=-1, keepdims=True)
    return g


def _lobes(g, c, r, u0, look, m=3):
    """贴图按几瓣正弦投影裹在树冠团上，绕着走哪边都不拉丝。"""
    q = (g.P - c) / r
    q /= np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9)
    f = q.mean(1)
    lobe = np.floor((np.arctan2(f[:, 1], f[:, 0]) / (2 * math.pi) % 1) * m)
    a = np.arctan2(q[..., 1], q[..., 0]) - ((lobe + .5) / m * 2 * math.pi)[:, None]
    a = (a + math.pi) % (2 * math.pi) - math.pi
    k = 128 / 1024 / (math.pi * r[2])
    g.UV[..., 0] = u0 + lobe[:, None] * .37 + a * np.hypot(q[..., 0], q[..., 1]) * r[0] * k
    g.UV[..., 1] = look.r[1] + (look.r[3] - look.r[1]) * (.5 + np.arcsin(np.clip(q[..., 2], -1, 1)) / math.pi * .94)


def fan_cards(center, R, seed, look_names, n, view, size=(1.6, 2.3), front=.3, spread=30, fan=50, hug=None, zlo=-.62):
    """近处的树：枝叶片分两组，各往旁边偏一个角度，顺着街边走也有轮廓。"""
    v = np.array((view[0], view[1], 0.))
    return join([cards(center, R, seed + 31 * i, look_names, n // 2 + 1, rz(a) @ v, size, front, spread, hug=hug, zlo=zlo) for i, a in enumerate((-fan, fan))])


def cards(center, R, seed, look_names, n, view, size=(1.6, 2.3), front=.3, spread=30, hug=None, zlo=-.62):
    """朝观众的枝叶片：一圈在轮廓上，一部分在正面，法线取球面方向。view 是指向观众的水平单位向量。
    hug 是 [(团心, 三轴半径)]：片心离最近的叶团太远时拉回叶团表面，免得悬空。"""
    q = rng(seed)
    v = np.array((view[0], view[1], 0.))
    v /= np.linalg.norm(v)
    s = np.array((-v[1], v[0], 0.))
    up = np.array((0, 0, 1.))
    R = np.array((R, R, R * .8) if np.isscalar(R) else R, float)
    g = []
    for i in range(n):
        if q.random() < front:
            a, m = q.random() * 6.28, q.random() ** .5 * .8
        else:
            a, m = (i + q.random() * .7) / n * 6.28, q.uniform(.86, 1.0)
        x, z = math.cos(a) * m, math.sin(a) * m
        if z < zlo:
            z = zlo * q.random()
        f = math.sqrt(max(0, 1 - min(1, x * x + z * z)))
        p = np.asarray(center) + s * x * R[0] + up * z * R[2] + v * f * R[1] * .92
        if hug:
            d = [np.linalg.norm((p - a_) / b_) for a_, b_ in hug]
            j = int(np.argmin(d))
            if d[j] > .87:
                p = hug[j][0] + (p - hug[j][0]) / d[j] * .87
        o = s * x + up * (z + .15) + v * (f + .25)
        o /= np.linalg.norm(o)
        w = q.uniform(*size)
        yaw = math.radians(q.uniform(-spread, spread))
        f2 = v * math.cos(yaw) + s * math.sin(yaw)
        rt = np.cross(up, f2)                               # 从正面看的右手方向
        ro = q.uniform(-.6, .6)
        e1 = rt * math.cos(ro) + up * math.sin(ro)
        e2 = -rt * math.sin(ro) + up * math.cos(ro)
        c = [p - e1 * w / 2 - e2 * w / 2, p + e1 * w / 2 - e2 * w / 2, p + e1 * w / 2 + e2 * w / 2, p - e1 * w / 2 + e2 * w / 2]
        k = quads([c], Lf(look_names[int(q.integers(len(look_names)))]), .80 + .2 * np.clip(z + .5, 0, 1), N=np.broadcast_to(o, (1, 4, 3)))
        g.append(k)
    return join(g)


def skirt(C, rr, seed, names, view, sz=1.0):
    """近树各团叶子的下沿和两侧挂枝叶片，把平底和折角遮住。view 指向观众。"""
    q = rng(seed)
    v = np.array((view[0], view[1], 0.))
    v /= np.linalg.norm(v)
    s, up = np.array((-v[1], v[0], 0.)), np.array((0, 0, 1.))
    A, N = [], []
    for c, a in zip(C, rr):
        for x, z, f in ((-.74, -.46, .34), (.74, -.46, .34), (q.uniform(-.25, .25), -.60, .52)):
            p = np.asarray(c) + (s * (x + q.uniform(-.08, .08)) + up * z * sz + v * f) * a
            w, ro = a * q.uniform(1.0, 1.25) * (.5 + .5 * sz), q.uniform(-.5, .5)
            yaw = math.radians(q.uniform(-24, 24))
            rt = np.cross(up, v * math.cos(yaw) + s * math.sin(yaw))
            e1, e2 = rt * math.cos(ro) + up * math.sin(ro), -rt * math.sin(ro) + up * math.cos(ro)
            A.append([p - (e1 + e2) * w / 2, p + (e1 - e2) * w / 2, p + (e1 + e2) * w / 2, p - (e1 - e2) * w / 2])
            o = s * x * .8 + up * -.10 + v * .75
            N.append([o / np.linalg.norm(o)] * 4)
    return quads(np.array(A), Lf(names[seed % len(names)]), .84, N=np.array(N))


def crown_card(p, w, h, name, view=(0, -1), lean=12, ao=(.74, 1)):
    """整棵树冠一张镂空片，p 是下沿中点；四角法线往外张，明暗界线是弧形。"""
    v = np.array((view[0], view[1], 0.))
    v /= np.linalg.norm(v)
    up = np.array((0, 0, 1.))
    s = np.cross(up, v)
    a = math.radians(lean)
    u = up * math.cos(a) - v * math.sin(a)
    p = np.asarray(p, float)
    A = [p - s * w / 2, p + s * w / 2, p + s * w / 2 + u * h, p - s * w / 2 + u * h]
    n = np.stack([v * .42 - s * .9, v * .42 + s * .9, v * .42 + s * .9 + up * .85, v * .42 - s * .9 + up * .85])
    return quads([A], Lf(name), ao, N=(n / np.linalg.norm(n, axis=1, keepdims=True))[None])


def mesh_panel(p0, p1, z0, z1, per=10.0):
    """菱形铁丝网，双面；按网格的真实比例分成几条横带。"""
    k = max(1, int(round((z1 - z0) / (per / 32))))
    A = [((*p0[:2], z0 + (z1 - z0) * i / k), (*p1[:2], z0 + (z1 - z0) * i / k), (*p1[:2], z0 + (z1 - z0) * (i + 1) / k), (*p0[:2], z0 + (z1 - z0) * (i + 1) / k)) for i in range(k)]
    return quads(A, LfS('mesh', per)).two(.01)


def _trunk(H, seed, tips, h=0, r=.2, n=6, look=None):
    q = rng(seed)
    lk = look or (D('bark') if h == 0 else P('trunk', h))
    zf = H * .30
    b = (q.uniform(-.12, .12), q.uniform(-.12, .12), zf)
    g = [tube([(0, 0, -.12), (0, 0, .18), (b[0] * .5, b[1] * .5, zf * .55), b], [r * 1.5, r * 1.05, r * .86, r * .74], n, lk, .9)]
    for t in tips:
        m = np.array(b) * .45 + np.array(t) * .55 + (0, 0, .12)
        g.append(tube([b, m, t], [r * .55, r * .36, r * .14], max(3, n - 2), lk, .8))
    return join(g)


def sakura(seed, R=3.4, H=6.4, lod=1, h=0, view=(-1, 0), deep=False, sway=True, lite=False, low=True):
    """樱花树。lod0 约 670 面、lod1 约 350 面、lite 约 170 面、lod2 约 70 面。"""
    q = rng(seed)
    st = Cr(('sakura_m' if h else 'sakura_d' if deep else 'sakura'))
    nm = ['sakuraf0', 'sakuraf1'] if h else ['sakura3', 'sakura2'] if deep else ['sakura0', 'sakura1', 'sakura2']
    c = np.array((0, 0, H - R * .62))
    if lod == 2:
        g = [blob(c + (0, 0, -.1), (R, R, R * .66), seed, st, 8, 4, c, .6, .2, view=view), cards(c, (R, R, R * .7), seed + 5, nm, 7, view, (R * .7, R * .95), .15, hug=[(c - (0, 0, .1), np.array((R, R, R * .66)))])]
        g.append(bar((0, 0, 0), (0, 0, H - R), .2, 3, P('trunk', h)))
        return join(g)
    k = 6 if lod == 0 else 4 if lite else 5
    C = [c + (0, 0, R * .22)]
    rr = [R * .56]
    for i in range(k):
        a = i / k * 6.283 + q.random() * .5
        m = R * q.uniform(.50, .60)
        C.append(c + (math.cos(a) * m, math.sin(a) * m, R * q.uniform(-.22, .06)))
        rr.append(R * q.uniform(.42, .52) * (1.1 if lite else 1))
    seg, ri = (9, 5) if lod == 0 else (6, 3) if lite else (7, 4)
    g = [blob(p, (a, a, a * .78), seed + i, st, seg, ri, c - (0, 0, R * .3), .62, view=view if h else 'wrap', soft=0 if h else 1) for i, (p, a) in enumerate(zip(C, rr))]
    if low and lod and not h and not lite:                   # 人会从底下走过的不挂，抬头看像碎布条
        g.append(skirt(C[1:], rr[1:], seed + 91, nm, view, .80))
    g.append((cards if h else fan_cards)(c - (0, 0, R * .04), (R * .98, R * .98, R * .72), seed + 77, nm, 34 if lod == 0 else 16 if lite else 20, view, (R * .42, R * .64) if lod == 0 else (R * .5, R * .74), .34, 35, **({} if low else dict(zlo=-.36)), hug=[(p, np.array((a, a, a * .78))) for p, a in zip(C, rr)]))
    leaf = join(g).sway(H * .3, H, .5)
    if lite:
        return join([leaf, bar((0, 0, 0), (0, 0, H - R * .9), .2, 4, P('trunk', h))] + [bar((0, 0, H * .32), tuple(p - (0, 0, .4)), .1, 3, P('trunk', h)) for p in C[1:3]])
    return join([leaf, _trunk(H, seed + 3, [p - (0, 0, .4) for p in C[1:4 if lod else 5]], h, .19 * R / 3.4, 6 if lod == 0 else 4)])


def broadleaf(seed, R=3.0, H=7.0, lod=1, h=0, view=(-1, 0), dark=False):
    """圆冠阔叶树。"""
    q = rng(seed)
    st = Cr('green_m' if h else 'green_d' if dark else 'green')
    nm = ['greenf0', 'greenf1'] if h else ['green2', 'green3'] if dark else ['green0', 'green1']
    c = np.array((0, 0, H - R * .92))
    if lod == 2:
        g = [blob(c, (R, R, R * .95), seed, st, 8, 4, c, .55, .2, view=view), cards(c, (R, R, R * .95), seed + 5, nm, 7, view, (R * .7, R * .95), .15, hug=[(c, np.array((R, R, R * .95)))])]
        g.append(bar((0, 0, 0), (0, 0, H - R * 1.4), .2, 3, P('trunk', h)))
        return join(g)
    k = 5 if lod == 0 else 4
    C, rr = [c + (0, 0, R * .42)], [R * .60]
    for i in range(k):
        a = i / k * 6.283 + q.random() * .6
        C.append(c + (math.cos(a) * R * .46, math.sin(a) * R * .46, R * q.uniform(-.34, .06)))
        rr.append(R * q.uniform(.50, .60))
    seg, ri = (9, 5) if lod == 0 else (7, 4)
    g = [blob(p, (a, a, a * .9), seed + i, st, seg, ri, c - (0, 0, R * .2), .56, view=view if h else 'wrap', soft=0 if h else 1) for i, (p, a) in enumerate(zip(C, rr))]
    if not h:
        g.append(skirt(C[1:], rr[1:], seed + 91, nm, view))
    g.append((cards if h else fan_cards)(c, (R * .98, R * .98, R * .92), seed + 77, nm, 26 if lod == 0 else 16, view, (R * .5, R * .72), .3, 35, hug=[(p, np.array((a, a, a * .9))) for p, a in zip(C, rr)]))
    leaf = join(g).sway(H * .3, H, .4)
    return join([leaf, _trunk(H, seed + 3, [p - (0, 0, .5) for p in C[1:3]], h, .2, 6 if lod == 0 else 4)])


def pine(seed, H=7.5, lod=1, h=0, view=(0, 1)):
    """海边的黑松：弯干、一层层平展的枝盘。"""
    q = rng(seed)
    a = q.random() * 6.28
    b = H * .14
    pth = np.array([(0, 0, -.1), (math.cos(a) * b * .6, math.sin(a) * b * .6, H * .3), (math.cos(a) * b * .2, math.sin(a) * b * .2, H * .62), (-math.cos(a) * b * .4, -math.sin(a) * b * .4, H * .94)])
    g = [tube(pth, [.24, .17, .12, .05], 5 if lod == 0 else 4, D('bark') if h == 0 else P('trunk', h), .85)]
    n = 6 if lod < 2 else 3
    lv = []
    for i in range(n):
        t = .42 + .56 * i / (n - 1)
        p = np.array([np.interp(t, (0, .33, .66, 1), pth[:, k]) for k in range(3)])
        e = q.random() * 6.28 + i * 2.4
        off = H * .19 * (1.15 - t) + .1
        c = p + (math.cos(e) * off, math.sin(e) * off, 0)
        R = H * (.25 * (1.22 - t) + .05)
        lv.append(blob(c, (R, R, R * .36), seed + i, Cr('pine_m' if h else 'pine'), 7, 3 if lod else 4, c - (0, 0, R), .55, .2, view=view if h else 'wrap'))
        lv.append((cards if h else fan_cards)(c, (R, R, R * .38), seed + 40 + i, ['pinet0', 'pinet1'], 5 if lod < 2 else 2, view, (R * 1.1, R * 1.5), .2, 25))
        if lod < 2:
            g.append(tube([p, c - (0, 0, .1)], [.07, .03], 3, P('trunk_d', h), .8))
    return join(g + [join(lv).sway(H * .4, H, .3)])


def cedar(seed, H=9.0, h=0, view=(0, -1), cross=True):
    """杉树：两片交叉的整株镂空，面向观众那片为主。"""
    q = rng(seed)
    w = H * .52
    v = np.array((view[0], view[1], 0.))
    v /= np.linalg.norm(v)
    g = []
    for da in ((0, 48) if cross else (0,)):                  # 夹角别接近 90 度：正面看过去会剩一条侧着的黑线
        f = rz(da + q.uniform(-14, 14)) @ v
        s = np.cross((0, 0, 1.), f)
        A = [(-s * w / 2), (s * w / 2), (s * w / 2 + (0, 0, H)), (-s * w / 2 + (0, 0, H))]
        n = np.stack([f * .6 - s * .7 + (0, 0, .25), f * .6 + s * .7 + (0, 0, .25), f * .5 + s * .4 + (0, 0, .7), f * .5 - s * .4 + (0, 0, .7)])
        k = quads([A], Lf('cedar%d' % q.integers(2)), (.7, 1), N=(n / np.linalg.norm(n, axis=1, keepdims=True))[None])
        g.append(k if da == 0 else k.two(.01))
    return join(g).sway(1, H, .25)


def dome(x, y, z, r, hgt, look, q, seg=6, lo=.52, rows=2):
    """山林里的一团树冠：半球，底部压暗。18–40 面。"""
    az = np.linspace(0, 2 * math.pi, seg + 1) + q.random() * 6
    el = np.linspace(0, 1, rows + 2)
    pr = np.array([(1.0, 0), (.86, .55), (0, 1.0)]) if rows == 1 else np.array([(1.0, 0), (.98, .42), (.62, .84), (0, 1.02)]) if rows == 2 else np.array([(.96, -.05), (1.04, .3), (.88, .66), (.5, .92), (0, 1.03)])
    j = 1 + (q.random((seg + 1, len(pr))) - .5) * .20
    j[-1] = j[0]
    j[:, -1] = 1
    R = r * pr[:, 0] * j
    Pp = np.stack([x + np.cos(az)[:, None] * R, y + np.sin(az)[:, None] * R, z + hgt * pr[:, 1] * np.ones_like(R)], -1)
    ao = np.broadcast_to(np.interp(pr[:, 1], (0, .5, .9), (lo, .88, 1)), R.shape)
    u = q.random()
    st = np.stack([u + (az - az[0])[:, None] / 6.283 * .32 * np.ones_like(R), .05 + .9 * np.broadcast_to(np.clip(pr[:, 1], 0, 1), R.shape)], -1)
    return grid(Pp, look, ao, closeu=True, st=st)


def bush(seed, r=.6, h=0, look=None, seg=7):
    return blob((0, 0, r * .47), (r, r, r * .75), seed, look or Cr('green_m' if h else 'green'), seg, 3, None, .6, .2, vmin=-.6)


# ================================================================ 房子
WALLS = [('lap_cream', 'cream'), ('lap_blue', 'white'), (None, 'cream'), (None, 'ivory'), (None, 'white'), (None, 'bluegrey'), ('tile_brick', 'cream'), ('lap_wood', 'ivory'), (None, 'peach'), (None, 'mint'), ('lap_cream', 'sandwall'), (None, 'lightblue')]
ROOFS = [('roof_navy', 'navy'), ('roof_red', 'brickred'), ('roof_green', 'greygreen'), ('roof_slate', 'charcoal'), ('roof_navy', 'navy'), ('roof_brown', 'brownroof')]


def balcony(w, dep, lod, h, wall, r, laundry=True):
    """二层阳台，原点在墙面、楼板下皮；向 -Y 挑出。"""
    c = P('conc_l', h)
    g = [box(-w / 2, w / 2, -dep, 0, 0, .14, c, 'swetb')]
    if lod == 0:
        g.append(box(-w / 2, w / 2, -dep, -dep + .09, .14, 1.12, wall, 'snwet', (.85, 1)))
        for sx in (-1, 1):
            g.append(box(min(sx * w / 2, sx * (w / 2 - .09)), max(sx * w / 2, sx * (w / 2 - .09)), -dep + .09, 0, .14, 1.12, wall, 'wet', (.85, 1)))
        g.append(box(-w / 2 - .03, w / 2 + .03, -dep - .03, -dep + .12, 1.12, 1.2, P('white_m', h), 'snwetb'))
        if laundry:
            g.append(bar((-w / 2 + .1, -dep * .62, 1.95), (w / 2 - .1, -dep * .62, 1.95), .02, 3, P('steel', h)))
            for sx in (-1, 1):
                g.append(bar((sx * (w / 2 - .12), -dep * .62, 1.1), (sx * (w / 2 - .12), -dep * .62, 1.98), .018, 3, P('steel', h)))
            a = r.uniform(-.25, .1) * w
            cl = quads([[(a, -dep * .62, 1.05), (a + w * .5, -dep * .62, 1.05), (a + w * .5, -dep * .62, 1.94), (a, -dep * .62, 1.94)]], D('laundry')).two(.02)
            cl.C[..., 1] = np.clip((1.94 - cl.P[..., 2]) / .9, 0, 1) * .5
            g.append(cl)
    else:
        k = '' if h else 'nwe'                               # 近处的要看得见栏板里侧和端头
        g.append(box(-w / 2, w / 2, -dep, -dep + .1, .14, 1.15, wall, 'st' + k, (.85, 1)))
        g.append(box(-w / 2, -w / 2 + .1, -dep + .1, 0, .14, 1.15, wall, 'wt' + ('e' if k else ''), (.85, 1)))
        g.append(box(w / 2 - .1, w / 2, -dep + .1, 0, .14, 1.15, wall, 'et' + ('w' if k else ''), (.85, 1)))
    return join(g)


def house(seed, w=9.0, d=8.0, lod=1, h=0, kind=None, roof=None, wallc=None, back=True):
    """两层住宅：基座、一层、腰线、收进的二层、挑檐屋顶、门廊、阳台、空调外机、雨水管、电表、天线。"""
    r = rng(seed)
    far = h >= 2
    wa = WALLS[int(r.integers(len(WALLS))) if wallc is None else wallc]
    rf = ROOFS[int(r.integers(len(ROOFS))) if roof is None else roof]
    w1 = S(wa[0], far) if wa[0] else P(wa[1], h)
    w2 = P(wa[1], h)
    rl, trim = S(rf[0], far), P(rf[1], h)
    if kind is None:
        kind = ('gx', 'gy', 'hip', 'gx', 'hip', 'mono')[int(r.integers(6))]
    h1, h2, pl = 2.85, 2.65, .35
    z1, z2 = pl + h1, pl + h1 + .16 + h2
    dx, dy = (0, 0) if kind == 'mono' else (r.choice((0, .5, 1.0)), r.choice((0, .6, 1.1)))
    uw, ud = w - dx, d - dy
    ox, oy = (dx / 2 * r.choice((-1, 1)), dy / 2)
    g = [box(-w / 2 - .05, w / 2 + .05, -d / 2 - .05, d / 2 + .05, -.3, pl, P('conc', h), 'snwet', (.7, .95))]
    g.append(walls(w, d, pl, z1, w1, eave=.4 if lod == 0 else 0, foot=.5 if lod == 0 else 0))
    g.append(box(-w / 2 - .06, w / 2 + .06, -d / 2 - .06, d / 2 + .06, z1, z1 + .16, P('white_m', h), 'snwetb'))
    up = [walls(uw, ud, z1 + .16, z2, w2, eave=.5 if lod < 2 else 0)]
    pt = r.uniform(24, 31)
    ov = .55
    if kind == 'gx':
        up += [roof_gable(uw, ud, z2, pt, ov, rl, trim, 'x', P('cream', h), lod), gable_wall(uw, ud, z2, pt, w2, 'x')]
    elif kind == 'gy':
        up += [roof_gable(uw, ud, z2, pt, ov, rl, trim, 'y', P('cream', h), lod), gable_wall(uw, ud, z2, pt, w2, 'y')]
    elif kind == 'hip':
        up.append(roof_hip(uw, ud, z2, pt, ov, rl, trim, P('cream', h), lod))
    else:
        up.append(flat_roof(uw, ud, z2, w2, h, .55))
    ridge = z2 + (ud if kind == 'gx' else uw if kind == 'gy' else min(uw, ud)) / 2 * math.tan(math.radians(pt)) if kind != 'mono' else z2 + .6
    sl = math.tan(math.radians(pt))
    Bn = lambda: float(r.random())
    fr = P(('white_m', 'dark_m', 'white_m', 'darkwood')[int(r.integers(4))], h)
    wn = lambda grp: Wn(grp, r.integers(16), far)
    # 正面
    door_x = r.choice((-1, 1)) * w * .30
    g.append(put(window(1.75, 1.95, wn('tall'), lod, fr, False, Bn()), 's', -door_x * .72, pl + .12, w, d))
    if w > 8:
        g.append(put(window(.6, .9, wn('small'), lod, fr, True, Bn()), 's', door_x * .12, pl + 1.25, w, d))
    # 门廊
    dl = D('door', r.integers(6)) if h == 0 else P('brownroof', h)
    g.append(put(quads([[(-.5, -.05, 0), (.5, -.05, 0), (.5, -.05, 2.15), (-.5, -.05, 2.15)]], dl, (.95, .8)), 's', door_x, pl, w, d))
    if lod == 0:
        g.append(put(ring(-.5, .5, 0, 2.15, .07, -.05, -.12, P('white_m', h)), 's', door_x, pl, w, d))
        g.append(put(join([box(-.95, .95, -1.25, 0, 2.42, 2.56, trim, 'swetb'), box(-.9, .9, -1.2, 0, 2.38, 2.42, P('cream', h), 'b', .7), beam((.8, -1.1, -.35), (.8, -1.1, 2.4), .1, .1, P('white_m', h)),
                           box(-.95, .95, -1.35, -.02, -.35, -.17, P('stone', h), 'swet', (.8, 1)), box(-.95, .95, -1.0, -.02, -.17, -.02, P('stone', h), 'swet', (.85, 1)),
                           box(-.74, -.6, -.11, 0, 1.55, 1.78, LAMP_W, 'swetb'), box(.62, .94, -.05, 0, 1.35, 1.52, P('wood', h), 'swetb')]), 's', door_x, pl, w, d))
    else:
        g.append(put(box(-.85, .85, -1.0, 0, 2.4, 2.55, trim, 'swetb'), 's', door_x, pl, w, d))
        g.append(put(box(-.85, .85, -1.0, -.02, -.4, -.02, P('stone', h), 'swet', (.8, 1)), 's', door_x, pl, w, d))
    # 二层：阳台 + 窗
    zz = z1 + .16
    bw = uw * r.uniform(.42, .56)
    bx = -door_x * .55
    if dy > 0 or kind == 'mono':
        bal = balcony(bw, max(1.15, dy + .55), lod, h, w1 if r.random() < .5 else w2, r)
        up.append(put(bal, 's', bx, zz - .14, uw, ud))
        up.append(put(window(1.75, 2.0, wn('tall'), lod, fr, False, Bn()), 's', bx, zz + .05, uw, ud))
        up.append(put(window(1.1, 1.1, wn('sq'), lod, fr, True, Bn()), 's', -bx * 1.15, zz + .85, uw, ud))
    else:
        for x in (-uw * .27, uw * .27):
            up.append(put(window(1.65, 1.2, wn('sq'), lod, fr, True, Bn()), 's', x, zz + .85, uw, ud))
    # 侧面和背面
    for s_, Ln in (('w', d), ('e', d), ('n', w)):
        if s_ == 'n' and not back:
            continue
        for lv in (0, 1):
            LL = Ln if lv == 0 else (ud if s_ in 'we' else uw)
            for k in ((-.24, .22) if lod < 2 else (0,)):
                if r.random() < .16:
                    continue
                grp, a, b, zo = (('sq', 1.5, 1.1, .95), ('sq', 1.2, 1.0, 1.0), ('small', .6, .9, 1.2))[int(r.integers(3))]
                tgt = (g, w, d, pl) if lv == 0 else (up, uw, ud, zz)
                tgt[0].append(put(window(a, b, wn(grp), lod, fr, True, Bn()), s_, k * LL, tgt[3] + zo, tgt[1], tgt[2]))
    if lod < 2:                                              # 空调、雨水管、电表
        s_ = 'we'[int(r.integers(2))]
        g.append(put(ac_unit(h).move(0, -.25, 0), s_, .02 * d, .1, w, d))
        if lod == 0:
            g.append(put(beam((.5, -.05, .5), (.5, -.05, z1 - .1), .09, .07, P('duct', h)), s_, 0, 0, w, d))
            g.append(put(join([box(-.16, .16, -.13, 0, 0, .42, P('conc_l', h), 'wetb'), quads([[(-.16, -.13, 0), (.16, -.13, 0), (.16, -.13, .42), (-.16, -.13, .42)]], D('meter'))]), s_, -d * .36, 1.4, w, d))
        for sx in (-1, 1):
            g.append(beam((sx * (w / 2 - .1), -d / 2 - .06, 0), (sx * (w / 2 - .1), -d / 2 - .06, z1), .09, .09, P('steel', h)))
        if kind != 'mono' and r.random() < .55:
            a = (0, ud * .25, ridge - ud * .25 * sl + .05) if kind == 'gx' else (0, 0, ridge)
            up.append(antenna(h).move(*a) if lod == 0 else join([bar((0, 0, 0), (0, 0, 1.6), .03, 3, P('steel_d', h)), beam((0, -.6, 1.4), (0, .6, 1.4), .05, .05, P('steel_d', h))]).move(*a))
        if kind == 'gx' and r.random() < .5:                 # 太阳能板贴在南坡
            zc = z2 + ud / 2 * sl + .13
            y0, y1 = -ud * .43, -ud * .14
            A = [(-1.7, y0, zc + y0 * sl + .10), (1.7, y0, zc + y0 * sl + .10), (1.7, y1, zc + y1 * sl + .10), (-1.7, y1, zc + y1 * sl + .10)]
            up.append(quads([A], D('solar') if h == 0 else P('deepblue', h)))
            up.append(quads([((A[0][0], y0, A[0][2] - .1), (A[1][0], y0, A[1][2] - .1), A[1], A[0]), (A[1], (1.7, y0, A[1][2] - .1), (1.7, y1, A[2][2] - .1), A[2]), ((-1.7, y0, A[0][2] - .1), A[0], A[3], (-1.7, y1, A[3][2] - .1))], P('steel', h), .9))
    if kind == 'mono':
        up.append(water_tank(h, .55).move(uw * .2, ud * .2, z2 + .02))
    if dx or dy:                                             # 一层收出来的小屋面
        g.append(box(-w / 2 - .1, w / 2 + .1, -d / 2 - .1, d / 2 + .1, z1 + .16, z1 + .24, trim, 'snwetb'))
    return join(g + [join(up).move(ox, oy, 0)])


def house_far(seed, w=8.5, d=7.5, h=2, floors=2):
    """远处的小房子：36–50 面，窗用贴图片。"""
    r = rng(seed)
    wa = WALLS[int(r.integers(len(WALLS)))][1]
    rf = ROOFS[int(r.integers(len(ROOFS)))]
    H = 2.8 * floors + .3
    pt = r.uniform(25, 33)
    w2 = P(wa, h)
    g = [box(-w / 2, w / 2, -d / 2, d / 2, -.3, H, w2, 'snwe', (.82, .92))]
    if r.random() < .5:
        ax = 'x' if r.random() < .6 else 'y'
        g += [roof_gable(w, d, H, pt, .5, S(rf[0], True), P(rf[1], h), ax, None, 2), gable_wall(w, d, H, pt, w2, ax)]
    else:
        g.append(roof_hip(w, d, H, pt, .5, S(rf[0], True), P(rf[1], h), None, 2))
    for s_, LL in (('s', w), ('w', d), ('e', d)):
        for z in ((.9, 3.6) if floors == 2 else (.9,)):
            for k in ((-.24, .24) if s_ == 's' else (0,)):
                g.append(put(pane(1.7, 1.25, Wn('sq', r.integers(12), True), -.035, (1, .9), float(r.random())), s_, k * LL, z, w, d))
    return join(g)


def garden(seed, w, d, lod=0, h=0, gate=0.0, side='s', wall=None):
    """院墙一圈（三面 + 正面留门）、绿篱、一棵小树、花盆。w×d 是地块。"""
    r = rng(seed)
    far = h >= 2
    kind = wall or ('cb', 'hedge', 'boards', 'cb')[int(r.integers(4))]
    t = .16 if kind != 'hedge' else .55
    H = (1.25, 1.15, 1.45, 1.25)[('cb', 'hedge', 'boards').index(kind)]
    lk = S(kind, far)
    top = P('conc_l', h) if kind == 'cb' else P('grass', h) if kind == 'hedge' else P('wood', h)
    g = []
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    ga, gb = gate - 1.5, gate + 1.5
    seg = [(x0, ga, y0, y0 + t), (gb, x1, y0, y0 + t), (x0, x0 + t, y0 + t, y1), (x1 - t, x1, y0 + t, y1)]
    for a, b, c, e in seg:
        if b - a > .1 and e - c > .1:
            g.append(box(a, b, c, e, -.2, H, lk, 'snwet', (.78, 1), top=top))
    for x in (ga - .18, gb + .18):
        c = P('cream' if kind == 'cb' else 'tan', h)
        g.append(box(x - .19, x + .19, y0 - .07, y0 + .31, -.2, H + .22, c, 'snwet', (.8, 1)) if h else cbox(x, y0 + .12, -.2, .38, .38, H + .42, .03, c, (.8, 1)))
    g.append(quads([((ga, y0 - .02, .012), (gb, y0 - .02, .012), (gb, y0 + 2.6, .012), (ga, y0 + 2.6, .012))], P('conc', h), .95))
    return join(g)


# ================================================================ 公寓、办公楼
def _cells(p0, p1, z0, z1, nx, nz, sprite, r, ao=1.0, out=0.0):
    """立面分格：p0→p1 从外看由左到右；sprite(i,k)->Look（整格一张）。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    g = []
    for k in range(nz):
        for i in range(nx):
            a, b = p0 + (p1 - p0) * i / nx, p0 + (p1 - p0) * (i + 1) / nx
            u, v = z0 + (z1 - z0) * k / nz, z0 + (z1 - z0) * (k + 1) / nz
            g.append(quads([((*a, u), (*b, u), (*b, v), (*a, v))], sprite(i, k), ao, B=float(r.random())))
    return join(g)


def apartment(seed, bays=6, floors=6, d=9.0, lod=1, h=1, bay=3.6, fl=3.0, col=None, tank=True, sides=True):
    """板式公寓：南面一层层阳台，侧面楼梯窗，屋顶女儿墙、机房、水箱、天线。"""
    r = rng(seed)
    far = h >= 2
    w = bays * bay
    c = col or ('cream', 'ivory', 'bluegrey', 'peach', 'white', 'sandwall', 'mint')[int(r.integers(7))]
    wl = P(c, h)
    acc = P(('brick', 'navy2', 'tan', 'greygreen', 'slate')[int(r.integers(5))], h)
    H = floors * fl + .6
    base = int(r.integers(16))
    g = [box(-w / 2, w / 2, -d / 2, d / 2, -.3, .6, P('conc_d', h), 'snwe', (.8, 1)),
         box(-w / 2, w / 2, -d / 2, d / 2, .6, H, wl, 'nwe', (.88, 1))]
    pick = [int(base % 4 + 4 * r.integers(4)) for _ in range(64)]
    g.append(_cells((-w / 2, -d / 2), (w / 2, -d / 2), .6, H, bays, floors, lambda i, k: Wn('apt', pick[(i * 7 + k * 5) % 64], far), r, .96))
    dep = 1.25
    for k in range(1, floors):                               # 阳台板 + 栏板
        z = .6 + k * fl
        solid = P(c, h) if (k + base) % 3 else acc
        g.append(box(-w / 2 + .1, w / 2 - .1, -d / 2 - dep, -d / 2, z - .14, z, P('conc_l', h), 'sb' if lod else 'swetb', .9))
        g.append(box(-w / 2 + .1, w / 2 - .1, -d / 2 - dep, -d / 2 - dep + .1, z, z + 1.05, solid, 'snt' if lod == 0 else 'st', (.9, 1)))
        for x in ((-w / 2 + .1, 1), (w / 2 - .2, 1)):
            g.append(box(x[0], x[0] + .1, -d / 2 - dep + .1, -d / 2, z, z + 1.05, solid, 'wet', (.9, 1)))
    for i in range(1, bays, 2 if lod else 1):                # 分户墙
        x = -w / 2 + i * bay
        g.append(box(x - .06, x + .06, -d / 2 - dep + .12, -d / 2, .6, H, wl, 'swe', .9))
    for s_, LL in (('w', d), ('e', d)):
        if not sides:
            break
        x = {'w': -w / 2, 'e': w / 2}[s_]
        for k in range(floors):
            g.append(put(pane(1.0, 2.0, Wn('stair', r.integers(8), far), -.05, 1, float(r.random())), s_, 0, .6 + k * fl + .6, w, d))
        g.append(put(box(-1.1, -.75, -.12, 0, .6, H, acc, 'swe'), s_, 0, 0, w, d))
        g.append(put(box(.75, 1.1, -.12, 0, .6, H, acc, 'swe'), s_, 0, 0, w, d))
    g.append(flat_roof(w, d, H, wl, h, .8, .2, P('conc', h)))
    px = r.uniform(-.25, .25) * w
    g.append(cbox(px, d * .12, H, 3.4, 3.6, 2.5, .08, wl, (.8, 1)))
    if tank:
        g.append(water_tank(h).move(px + (4.2 if px < 0 else -4.2), d * .14, H))
    g.append(bar((px, 0, H + 2.4), (px, 0, H + 5.4), .05, 3, P('steel_d', h)))
    if floors >= 5 and r.random() < .6:
        nm = 'v%d' % r.integers(6)
        g.append(put(join([box(-.55, .55, -.25, 0, 0, 4.4, P('white_m', h), 'wetb'), pane(1.1, 4.4, Sg(nm), -.25, 1, float(r.random()))]), 's', w / 2 - .7, H - 6.2, w, d, dep) if h <= 1 else empty())
    return join(g)


def office(seed, w=14, d=12, floors=6, h=1, fl=3.4, sprite=None, sign=None, lod=1, col=None):
    """办公/商住小楼：三面带窗、底商、女儿墙、屋顶设备。"""
    r = rng(seed)
    far = h >= 2
    c = ('bluegrey', 'warmgrey', 'white', 'sandwall', 'lightblue', 'ivory')[int(r.integers(6))]
    wl = P(col or c, h)
    H = .4 + floors * fl
    grp = sprite or ('off', 'band')[int(r.integers(2))]
    b = int(r.integers(16))
    unit = 4.2 if grp == 'off' else 9.0
    g = [box(-w / 2 - .08, w / 2 + .08, -d / 2 - .08, d / 2 + .08, -.3, .4, P('conc_d', h), 'snwet', (.8, 1))]
    for (p0, p1), LL in ((((-w / 2, -d / 2), (w / 2, -d / 2)), w), (((w / 2, -d / 2), (w / 2, d / 2)), d), (((-w / 2, d / 2), (-w / 2, -d / 2)), d), (((w / 2, d / 2), (-w / 2, d / 2)), w)):
        n = max(1, int(round(LL / unit)))
        g.append(_cells(p0, p1, .4 + fl, H, n, floors - 1, lambda i, k: Wn(grp, b % 4 + 4 * ((i + k) % 2) if grp == 'band' else b % 4 + 4 * ((i * 3 + k) % 4), far), r))
        g.append(_cells(p0, p1, .4, .4 + fl, max(1, int(round(LL / 4.6))), 1, lambda i, k: Wn('shop', b + i, far), r, (.85, .95)))
    g.append(box(-w / 2 - .14, w / 2 + .14, -d / 2 - .14, d / 2 + .14, .4 + fl - .35, .4 + fl + .1, P('white_m', h), 'snwetb'))
    if lod == 0:
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.append(cbox(sx * (w / 2 - .12), sy * (d / 2 - .12), .4, .5, .5, H - .4, .05, wl))
    g.append(flat_roof(w, d, H, wl, h, .9, .2))
    g.append(cbox(w * .16, d * .1, H, w * .34, d * .36, 2.3, .08, wl, (.8, 1)))
    for i in range(3):
        g.append(cbox(-w * .28 + i * 1.7, -d * .16, H + .02, 1.2, 1.0, 1.15, .05, P('steel', h), (.8, 1)))
    if sign:
        g.append(put(join([box(-2.6, 2.6, -.25, 0, 0, 1.55, P('white_m', h), 'wetb'), pane(5.2, 1.55, Sg(sign), -.25, 1, float(r.random()))]), 's', 0, .4 + fl - .6, w, d))
    return join(g)


# ================================================================ 天际线高楼
def _facade(poly, z0, z1, sk, r, cw=18.0, ch=6.0, vh=None, sm=False, base=0.0):
    """多边形平面的玻璃幕墙，切成格子（每格一个随机数），贴图沿全高铺开。poly 逆时针。"""
    poly = np.asarray(poly, float)
    K = len(poly)
    g = []
    u0, v0, u1, v1 = sk.r
    vh = vh or z1
    nz = max(1, int(round((z1 - z0) / ch)))
    per = np.linalg.norm(np.roll(poly, -1, 0) - poly, axis=1)
    acc = 0.0
    for i in range(K):
        a, b = poly[i], poly[(i + 1) % K]
        nx = max(1, int(round(per[i] / cw)))
        for q in range(nx):
            p, s = a + (b - a) * q / nx, a + (b - a) * (q + 1) / nx
            w = per[i] / nx
            # U：每 36 米铺一张，格子不跨越贴图边
            f0 = (acc / 36.0) % 1.0
            f1 = f0 + w / 36.0
            if f1 > 1:
                f0, f1 = 1 - w / 36.0, 1.0
            acc += w
            A, st, B = [], [], []
            for k in range(nz):
                za, zb = z0 + (z1 - z0) * k / nz, z0 + (z1 - z0) * (k + 1) / nz
                A.append(((*p, za), (*s, za), (*s, zb), (*p, zb)))
                st.append(((f0, (za - base) / vh), (f1, (za - base) / vh), (f1, (zb - base) / vh), (f0, (zb - base) / vh)))
                B.append(r.random() ** 1.6)                 # 偏低：夜里亮着的占三成多，成一条条灯带
            e = quads(A, sk, 1.0, st=np.clip(np.array(st), 0, 1), B=np.array(B))
            g.append(e)
    g = join(g)
    if sm:
        c = poly.mean(0)
        N = g.P - np.array((*c, 0))
        N[..., 2] = 0
        g.N = N / np.linalg.norm(N, axis=-1, keepdims=True)
    return g


def rect(w, d, cx=0, cy=0, c=0.0):
    if c <= 0:
        return np.array(((cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)))
    x, y = w / 2, d / 2
    return np.array(((-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c))) + (cx, cy)


def oval(w, d, n=14, cx=0, cy=0, p=2.0):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False) + math.pi / n
    c, s = np.cos(t), np.sin(t)
    return np.stack([cx + w / 2 * np.sign(c) * np.abs(c) ** (2 / p), cy + d / 2 * np.sign(s) * np.abs(s) ** (2 / p)], 1)


def skyscraper(seed, w, d, H, kind, sk, h=4, sign=None, red=True):
    """玻璃高楼。kind：slab、step、cham、round、taper、wedge、twin、crown、fin、notch。"""
    r = rng(seed)
    st, sd, wh = P('steel', h), P('steel_d', h), P('white_m', h)
    s = Sk(sk)
    g = []

    def cap(poly, z, par=1.6, mech=True):
        poly = np.asarray(poly, float)
        c = poly.mean(0)
        g.append(polycap([(*(c + (q - c) * .94), z + .1) for q in poly], P('conc', h), .9))
        o = c + (poly - c) * (1 + max(.012, .40 / (np.ptp(poly, 0).min() / 2)))   # 外挑够远，隔几百米不闪
        K = len(poly)
        A = [((*o[i], z - .3), (*o[(i + 1) % K], z - .3), (*o[(i + 1) % K], z + par), (*o[i], z + par)) for i in range(K)]
        i_ = c + (poly - c) * .94
        A += [((*o[i], z + par), (*o[(i + 1) % K], z + par), (*i_[(i + 1) % K], z + par), (*i_[i], z + par)) for i in range(K)]
        A += [((*i_[(i + 1) % K], z), (*i_[i], z), (*i_[i], z + par), (*i_[(i + 1) % K], z + par)) for i in range(K)]
        g.append(quads(A, wh))
        if mech:
            lo, hi = poly.min(0), poly.max(0)
            m, q = (lo + hi) / 2, (hi - lo)
            g.append(box(m[0] - q[0] * .24, m[0] + q[0] * .24, m[1] - q[1] * .24, m[1] + q[1] * .24, z, z + 4.2, st, 'snwet', (.85, 1)))
            g.append(box(m[0] + q[0] * .02, m[0] + q[0] * .2, m[1] - q[1] * .38, m[1] - q[1] * .27, z, z + 2.4, sd, 'snwet'))

    def mast(x, y, z, L_, r0=.5):
        g.append(tube([(x, y, z), (x, y, z + L_ * .55), (x, y, z + L_)], [r0, r0 * .55, r0 * .2], 4, wh))
        if red:
            g.append(box(x - .7, x + .7, y - .7, y + .7, z + L_, z + L_ + 1.4, LAMP_R, 'snwetb'))
    if kind == 'slab':
        p = rect(w, d, c=1.2)
        g.append(_facade(p, 0, H, s, r))
        for sx in (-1, 1):                                   # 两侧实体墙筋
            g.append(box(sx * w / 2 - .5, sx * w / 2 + .5, -d * .18, d * .18, 0, H + 1.5, wh, 'snwet'))
        cap(p, H)
        mast(-w * .2, 0, H + 4, H * .09 + 5)
    elif kind == 'step':
        z = 0
        for k, (f, t) in enumerate(((1, .52), (.80, .82), (.58, 1.0))):
            p = rect(w * f, d * f, cx=(1 - f) * w * .22, c=.8)
            g.append(_facade(p, z, H * t, s, r, vh=H))
            cap(p, H * t, 1.3, k == 2)
            z = H * t
        mast(w * .1, 0, H + 4, H * .12 + 6)
    elif kind == 'cham':
        p = rect(w, d, c=min(w, d) * .24)
        g.append(_facade(p, 0, H * .86, s, r, vh=H))
        q = rect(w * .84, d * .84, c=min(w, d) * .2)
        cap(p, H * .86, 1.2, False)
        g.append(_facade(q, H * .86, H, s, r, vh=H))
        cap(q, H, 2.2)
    elif kind == 'round':
        p = oval(w, d, 14, p=2.4)
        g.append(_facade(p, 0, H, s, r, cw=12, sm=True))
        cap(p, H, 2.6)
    elif kind == 'taper':
        p = rect(w, d, c=1.0)
        g.append(_facade(p, 0, H * .72, s, r, vh=H))
        c = p.mean(0)
        t = _facade(p, H * .72, H, s, r, vh=H)
        k = 1 - np.clip((t.P[..., 2] - H * .72) / (H * .28), 0, 1) * .42
        t.P[..., :2] *= k[..., None]
        n = np.cross(t.P[:, 1] - t.P[:, 0], t.P[:, 2] - t.P[:, 0])
        t.N = np.repeat((n / np.linalg.norm(n, axis=1, keepdims=True))[:, None], 3, 1)
        g.append(t)
        cap(p * .58, H, 1.2, False)
        mast(0, 0, H, H * .16 + 6, .7)
    elif kind == 'wedge':
        p = rect(w, d, c=0)
        g.append(_facade(p, 0, H * .82, s, r, vh=H))
        a, b = H * .82, H
        x, y = w / 2, d / 2
        g.append(quads([((-x, -y, a), (x, -y, a), (x, -y, b), (-x, -y, a + .1))], s, st=((0, .82), (.8, .82), (.8, 1), (0, .83)), B=.3))
        g.append(quads([((x, y, a), (-x, y, a), (-x, y, a + .1), (x, y, b))], s, st=((0, .82), (.8, .82), (.8, .83), (0, 1)), B=.3))
        g.append(quads([((x, -y, a), (x, y, a), (x, y, b), (x, -y, b))], s, st=((0, .82), (.6, .82), (.6, 1), (0, 1)), B=.7))
        g.append(quads([((-x, -y, a + .1), (x, -y, b), (x, y, b), (-x, y, a + .1))], P('skyroof', h)))
        for k in range(1, 5):
            t = k / 5
            g.append(beam((-x + w * t, -y - .1, a + (b - a) * t + .4), (-x + w * t, y + .1, a + (b - a) * t + .4), .5, .5, wh))
    elif kind == 'twin':
        gap = w * .16
        ww = (w - gap) / 2
        for sx, k in ((-1, 1.0), (1, .84)):
            p = rect(ww, d, cx=sx * (gap + ww) / 2, c=1.0)
            g.append(_facade(p, 0, H * k, s, r, vh=H))
            cap(p, H * k, 1.8)
        g.append(box(-gap / 2 - .4, gap / 2 + .4, -d * .22, d * .22, H * .56, H * .56 + 6, Look(s.mat, s.r), 'sntb'))
        g.append(box(-gap / 2 - .4, gap / 2 + .4, -d * .24, d * .24, H * .56 + 6, H * .56 + 6.8, wh, 'snt'))
        mast(-(gap + ww) / 2, 0, H + 4, H * .10 + 4)
    elif kind == 'crown':
        p = rect(w, d, c=2.0)
        g.append(_facade(p, 0, H * .93, s, r, vh=H))
        cap(p, H * .93, 1.0, False)
        for a, b, n in (((-w / 2, -d / 2), (w / 2, -d / 2), 7), ((w / 2, -d / 2), (w / 2, d / 2), 5), ((-w / 2, d / 2), (-w / 2, -d / 2), 5)):
            for i in range(n):                               # 顶部一圈竖鳍
                q = np.array(a) + (np.array(b) - a) * (i + .5) / n
                g.append(box(q[0] - .5, q[0] + .5, q[1] - .5, q[1] + .5, H * .93, H * 1.0 + 2.5 * math.sin((i + .5) / n * math.pi), wh, 'snwet'))
        g.append(box(-w * .3, w * .3, -d * .3, d * .3, H * .93, H * .98, st, 'snwet'))
    elif kind == 'fin':
        p = rect(w, d, c=.6)
        g.append(_facade(p, 0, H, s, r))
        cap(p, H, 1.4)
        for sx in (-1, 1):
            g.append(box(sx * w * .5 - .45, sx * w * .5 + .45, -d / 2 - 1.6, d / 2 + 1.6, 0, H + 7, wh, 'snwet'))
        g.append(box(-.45, .45, -d / 2 - 1.2, -d / 2 + .2, 0, H + 3.5, wh, 'swet'))
    elif kind == 'notch':
        p = rect(w, d, c=1.0)
        g.append(_facade(p, 0, H * .60, s, r, vh=H))
        q = rect(w * .80, d * .80, c=.8)
        g.append(polycap([(*k, H * .60) for k in p], P('conc_l', h), .75))
        g.append(_facade(q, H * .60, H * .64, Look(s.mat, s.r), r, vh=H).ao(lambda X: np.full(X.shape[:2], .7)))
        g.append(polycap([(*k, H * .64) for k in p], P('conc_d', h), .55, up=False))
        g.append(_facade(p, H * .64, H, s, r, vh=H))
        cap(p, H, 1.8)
        mast(w * .2, 0, H + 4, H * .08 + 4)
    if sign:                                                 # 楼顶招牌：挂在招牌那个高度真有的墙面上
        f, ox, top = {'step': (.58, .42 * w * .22, H - 1.0), 'wedge': (1, 0, H * .82 - 1.0), 'cham': (.84, 0, H - 1.0)}.get(kind, (1, 0, H * .97))
        dp = 2.0 if kind == 'fin' else .8                    # 竖鳍的楼，招牌架在鳍外面
        for s_, L_ in (('s', w * f), ('w', d * f)):
            a = min(L_ * (.5 if kind == 'round' else .8), 20)
            g.append(put(join([box(-a / 2, a / 2, -dp, 0, 0, a * .36, wh, 'nwetb'), pane(a, a * .36, Sg(sign), -dp, 1, .95)]), s_, 0, top - a * .36, w * f, d * f).move(ox, 0, 0))
    return join(g)


def mirror_tower(h=4):
    """镜原塔，210 米：两片镜像的弧形玻璃翼夹着白色塔芯，118 米和 150 米处各一圈观景环，顶端是终端光标似的绿灯。"""
    r = rng(2100)
    g = []
    wh, st, sd, gl = P('white_m', h), P('steel', h), P('steel_d', h), P('glass_l', h)
    # 裙房三层退台
    for k, (R_, z0, z1) in enumerate(((44, 0, 7), (37, 7, 12.5), (29, 12.5, 18))):
        p = oval(R_ * 2, R_ * 1.7, 20, p=2.5)
        g.append(_facade(p, z0, z1, Sk(6 + k), r, cw=14, ch=8, vh=60, sm=True))
        g.append(extrude(p * 1.02, z1 - .8, z1 + .6, wh, P('greygreen' if k < 2 else 'conc', h)))
    zs = np.array((18, 34, 52, 72, 92, 112, 130, 146, 158, 166.))
    half = np.interp(zs, (18, 40, 70, 110, 146, 166), (17.0, 12.6, 9.6, 7.9, 7.0, 6.4))        # 外缘离中线：往上一路收细
    dep = np.interp(zs, (18, 40, 100, 166), (14.0, 10.6, 7.6, 5.4))                         # 前后半深
    gap = 1.9
    sk = Sk(4)
    u0, v0, u1, v1 = sk.r
    n = 7
    for sx in (-1, 1):
        t = np.linspace(-1, 1, n)                            # 翼的平面：外弧
        Pg = np.empty((n, len(zs), 3))
        for j, z in enumerate(zs):
            Pg[:, j, 0] = sx * (gap + (half[j] - gap) * np.sqrt(np.clip(1 - t ** 2 * .96, 0, 1)))
            Pg[:, j, 1] = t * dep[j]
            Pg[:, j, 2] = z
        if sx < 0:
            Pg = Pg[::-1]
        A, st_, B = [], [], []
        N = grid(Pg, sk)                                     # 平滑法线的参考
        for i in range(n - 1):
            for j in range(len(zs) - 1):
                A.append((Pg[i, j], Pg[i + 1, j], Pg[i + 1, j + 1], Pg[i, j + 1]))
                va, vb = zs[j] / 170, zs[j + 1] / 170
                a, b = i / (n - 1), (i + 1) / (n - 1)
                st_.append(((a, va), (b, va), (b, vb), (a, vb)))
                B.append(r.random())
        w = quads(A, sk, st=np.array(st_), B=np.array(B))
        nn = w.P - np.stack([np.full(w.P.shape[:2], sx * gap * .2), np.zeros(w.P.shape[:2]), w.P[..., 2] + 2.0], -1)
        nn[..., 0] /= 1.0
        nn[..., 1] *= .8
        w.N = nn / np.linalg.norm(nn, axis=-1, keepdims=True)
        g.append(w)
        # 内侧平面（夹缝）和收边
        In = np.empty((2, len(zs), 3))
        for j, z in enumerate(zs):
            e = gap + (half[j] - gap) * .2
            In[0, j] = (sx * e, -dep[j], z)
            In[1, j] = (sx * e, dep[j], z)
        q = grid(In if sx < 0 else In[::-1], P('glass', h), .8, smooth=False)
        g.append(q)
        for y in (-1, 1):                                    # 翼缘白边
            pth = [(sx * (gap + (half[j] - gap) * .2), y * dep[j], z) for j, z in enumerate(zs)]
            g.append(tube(pth, .8, 4, wh, a0=45, flat=True))
        top = [(Pg[i, -1, 0], Pg[i, -1, 1], zs[-1]) for i in range(n)]
        tp = polycap(top, P('conc_l', h))
        g.append(tp)
        pth = [(Pg[i, -1, 0] * 1.01, Pg[i, -1, 1] * 1.01, zs[-1] + .5) for i in range(n)]
        g.append(tube(pth, .9, 4, wh, a0=45, flat=True))
        for z in (52, 92, 130):                              # 横向腰箍
            j = list(zs).index(z)
            pth = [(Pg[i, j, 0] * 1.012, Pg[i, j, 1] * 1.012, z) for i in range(n)]
            g.append(tube(pth, .62, 4, wh, a0=45, flat=True))
    g.append(box(-gap - .8, gap + .8, -5, 5, 10, 176, st, 'sn', (.85, 1)))       # 塔芯
    for z in np.arange(26, 166, 14.0):
        g.append(box(-gap - 1.0, gap + 1.0, -5.5, 5.5, z, z + 1.6, wh, 'sntb'))
    for zc, R_, hh in ((104, 11.6, 4.2), (142, 14.8, 6.2)):   # 观景环：下小上大
        a = [(R_ * .50, zc - 5.0), (R_ * .93, zc - 1.1), (R_, zc)]
        g.append(lathe(a, 20, wh, (.72, 1)))
        p = oval(2 * R_ * .985, 2 * R_ * .985, 20)
        g.append(_facade(p, zc, zc + hh, Look('M_window_far', T.rect_uv('windows', *T.WIN['band'][1], 2)), r, cw=30, ch=20, vh=1, sm=True))
        e = g[-1]
        e.UV[..., 1] = np.interp(e.P[..., 2], (zc, zc + hh), (Wn('band', 1, True).r[1], Wn('band', 1, True).r[3]))
        g.append(lathe([(R_, zc + hh), (R_ * 1.04, zc + hh + .6), (R_ * .78, zc + hh + 2.0), (R_ * .42, zc + hh + 2.6)], 20, wh))
        g.append(lathe([(R_ * 1.012, zc - .5), (R_ * 1.05, zc + .1), (R_ * 1.012, zc + .7)], 20, LAMP_G))
    # 天线桅杆
    g.append(lathe([(5.4, 166), (4.6, 171), (3.0, 173), (2.4, 182), (1.9, 184), (1.5, 194), (1.2, 195), (1.0, 198)], 8, wh, sharp=(1, 2, 3, 4, 5, 6)))
    for z in (176, 180, 187, 191):
        g.append(lathe([(3.2 - (z - 176) * .07, z), (3.2 - (z - 176) * .07, z + 1.1)], 8, sd))
        g.append(disc(0, 0, z + 1.1, 3.2 - (z - 176) * .07, 8, sd))
    g.append(box(-1.15, 1.15, -1.15, 1.15, 198, 210, LAMP_G, 'snwet'))           # 绿色光标
    return join(g)


# ================================================================ 近处桥、铁路
def tied_arch(L_=65.0, half=5.0, rise=11.5, h=0, look='white_m', nseg=20, light=True):
    """下承式系杆拱（两片拱肋 + 吊杆 + 横撑），沿 X 从 0 到 L_，桥面 z=0。"""
    c = P(look, h)
    g = []
    t = np.linspace(0, 1, nseg + 1)
    z = rise * 4 * t * (1 - t)
    for sy in (-1, 1):
        y = sy * half
        a = np.stack([t * L_, np.full_like(t, y), z + .4], 1)
        tn = np.gradient(a, axis=0)
        tn /= np.linalg.norm(tn, axis=1, keepdims=True)
        nn = np.stack([-tn[:, 2], np.zeros(len(t)), tn[:, 0]], 1)
        hh = .62 + .25 * (1 - np.sin(t * math.pi))
        sec = []
        for oy, on in ((-.42, -1), (.42, -1), (.42, 1), (-.42, 1), (-.42, -1)):
            q = a + nn * (hh * on)[:, None]
            q[:, 1] += oy
            sec.append(q)
        for k in range(4):
            Pg = np.stack([sec[k], sec[k + 1]], 1)
            e = grid(Pg, c, 1.0 if k != 0 else .72, smooth=False)
            m = e.P.mean(1) - np.stack([e.P[..., 0].mean(1), np.full(len(e), y), np.interp(e.P[..., 0].mean(1), t * L_, z + .4)], 1)
            if (np.einsum('ij,ij->i', m, e.N[:, 0]) < 0).mean() > .5:
                e = e.flip()
            g.append(e)
        if light:                                            # 拱肋外侧一条灯带，夜里勾出拱形
            q = (a + nn * (-hh * .42)[:, None])[::2]
            q[:, 1] += sy * .45
            q = q if sy < 0 else q[::-1]
            w = (0, 0, .15)
            g.append(quads(np.stack([q[:-1], q[1:], q[1:] + w, q[:-1] + w], 1), LAMP_W))
        for i in range(1, 12):                               # 吊杆
            x = L_ * i / 12
            zt = rise * 4 * (i / 12) * (1 - i / 12) + .4 - .5
            if zt > 1.2:
                g.append(tube([(x, y, .3), (x, y, zt)], .065, 4, P('steel', h)))
                g.append(cbox(x, y, .02, .4, .34, .42, .04, c, .9))
        for x in (0, L_):                                    # 拱脚
            g.append(cbox(x + (.2 if x == 0 else -.2), y, -1.3, 2.6, 1.15, 2.15, .1, c, (.8, 1)))
    for i in range(3, 8):                                    # K 撑
        x = L_ * i / 10
        zz = rise * 4 * (i / 10) * (1 - i / 10) + .4
        g.append(beam((x, -half + .4, zz + .1), (x, half - .4, zz + .1), .5, .55, c))
        if i < 7:
            x2 = L_ * (i + 1) / 10
            z2 = rise * 4 * ((i + 1) / 10) * (1 - (i + 1) / 10) + .4
            g.append(beam((x, -half + .4, zz + .05), ((x + x2) / 2, 0, (zz + z2) / 2 + .1), .3, .34, c))
            g.append(beam((x, half - .4, zz + .05), ((x + x2) / 2, 0, (zz + z2) / 2 + .1), .3, .34, c))
            g.append(beam(((x + x2) / 2, 0, (zz + z2) / 2 + .1), (x2, -half + .4, z2 + .05), .3, .34, c))
            g.append(beam(((x + x2) / 2, 0, (zz + z2) / 2 + .1), (x2, half - .4, z2 + .05), .3, .34, c))
    return join(g)


def deck(x0, x1, yc, h=0, lane=4.0, side=3.0, walk=.14, thick=.5, seg=1, fascia='conc_l', gap=None):
    """路桥桥面：车道、路缘、人行道、檐口。gap=(哪一侧, 起, 止)：这一段檐口不起坎，给人行桥接口。"""
    g = []
    xs = np.linspace(x0, x1, seg + 1)
    if gap:
        xs = np.unique(np.concatenate([xs, gap[1:]]))
    for a, b in zip(xs[:-1], xs[1:]):
        g.append(quads([((a, yc - lane, 0), (b, yc - lane, 0), (b, yc + lane, 0), (a, yc + lane, 0))], Gd('road'), off=a / 16))
        for sy in (-1, 1):
            ya, yb = yc + sy * lane, yc + sy * (lane + side)
            lo, hi = min(ya, yb), max(ya, yb)
            up = 0 if gap and sy == gap[0] and a > gap[1] - .01 and b < gap[2] + .01 else .16
            g.append(quads([((a, lo, walk), (b, lo, walk), (b, hi, walk), (a, hi, walk))], Gd('walk'), off=a / 16, st=((0, 0), (1, 0), (1, 1), (0, 1)) if sy > 0 else ((0, 1), (1, 1), (1, 0), (0, 0))))
            g.append(quads([((a, ya, 0), (b, ya, 0), (b, ya, walk), (a, ya, walk)) if sy > 0 else ((b, ya, 0), (a, ya, 0), (a, ya, walk), (b, ya, walk))], P('conc_l', h), .85))
            g.append(quads([((b, yb, -thick), (a, yb, -thick), (a, yb, walk + up), (b, yb, walk + up)) if sy > 0 else ((a, yb, -thick), (b, yb, -thick), (b, yb, walk + up), (a, yb, walk + up))], P(fascia, h), (.8, 1)))
            if not up:
                continue
            e = yb - sy * .28
            g.append(quads([((a, min(e, yb), walk + .16), (b, min(e, yb), walk + .16), (b, max(e, yb), walk + .16), (a, max(e, yb), walk + .16))], P(fascia, h)))
            g.append(quads([((a, e, walk), (b, e, walk), (b, e, walk + .16), (a, e, walk + .16)) if sy > 0 else ((b, e, walk), (a, e, walk), (a, e, walk + .16), (b, e, walk + .16))], P(fascia, h), .85))
    if gap:                                                  # 口子两边的坎头
        yb = yc + gap[0] * (lane + side)
        u, v = sorted((yb, yb - gap[0] * .28))
        g += [box(gap[1] - .02, gap[1], u, v, walk, walk + .16, P(fascia, h), 'e'), box(gap[2], gap[2] + .02, u, v, walk, walk + .16, P(fascia, h), 'w')]
    return join(g)


def truss(L_=65.0, W_=8.8, H=7.2, n=10, h=0, look='skyroof'):
    """铁路下承桁架桥，沿 X 从 0 到 L_，中心线 y=0，轨面基准 z=0。"""
    c = P(look, h)
    g = []
    p = L_ / n
    for sy in (-1, 1):
        y = sy * W_ / 2
        g.append(beam((0, y, -.55), (L_, y, -.55), .5, 1.0, c, .95, ends=True))
        g.append(beam((p, y, H), ((n - 1) * p, y, H), .48, .5, c))
        for i in range(n):
            a, b = ((i * p, y, -.1), ((i + 1) * p, y, H)) if i % 2 == 0 else ((i * p, y, H), ((i + 1) * p, y, -.1))
            g.append(beam(a, b, .36, .42, c))
        for i in range(2, n, 2):
            g.append(beam((i * p, y, -.1), (i * p, y, H), .26, .3, c))
    for i in range(1, n):
        g.append(beam((i * p, -W_ / 2, H + .05), (i * p, W_ / 2, H + .05), .28, .34, c))
        if i < n - 1:
            g.append(beam((i * p, -W_ / 2, H), ((i + 1) * p, W_ / 2, H), .18, .2, c))
    for i in range(n + 1):
        g.append(beam((i * p, -W_ / 2, -.62), (i * p, W_ / 2, -.62), .3, .7, c, .8))
    return join(g)


def rail_line(x0, x1, y, z=.30, h=0, near=True, step=30):
    """一根钢轨（沿 X），轨顶 z。"""
    top, web = P('rail', h), P('railside', h)
    n = max(1, int(math.ceil((x1 - x0) / step)))
    xs = np.linspace(x0, x1, n + 1)
    g = []
    prof = [(.075, -.165), (.075, -.145), (.012, -.12), (.012, -.05), (.036, -.036), (.036, 0)] if near else [(.036, -.165), (.036, 0)]
    for a, b in zip(xs[:-1], xs[1:]):
        g.append(quads([((a, y - .036, z), (b, y - .036, z), (b, y + .036, z), (a, y + .036, z))], top))
        A = []
        for (o0, z0), (o1, z1) in zip(prof[:-1], prof[1:]):
            A.append(((b, y + o0, z + z0), (a, y + o0, z + z0), (a, y + o1, z + z1), (b, y + o1, z + z1)))
            A.append(((a, y - o0, z + z0), (b, y - o0, z + z0), (b, y - o1, z + z1), (a, y - o1, z + z1)))
        g.append(quads(A, web, .92))
    return join(g)


def catenary_mast(h=0, H=8.3, span=7.7, lod=0):
    """单柱双线腕臂：柱脚在原点，横梁向 +Y（北）伸出 span 米跨过两条线。"""
    c, d = P('steel', h), P('steel_d', h)
    g = [beam((0, 0, -.4), (0, 0, H), .28, .28, c), box(-.14, .14, -.14, .14, H, H + .02, c, 't'), cbox(0, 0, -.35, .75, .75, .5, .06, P('conc', h), (.8, 1))]
    z0, z1 = 6.55, 7.25
    g.append(beam((0, 0, z1), (0, span, z1 - .1), .1, .12, c))
    g.append(beam((0, 0, z0), (0, span, z1 - .22), .1, .12, c))
    n = 6 if lod == 0 else 4
    for i in range(n):
        a, b = i / n, (i + 1) / n
        za, zb = z0 + (z1 - .22 - z0) * a, z1 - .1 * b
        g.append(beam((0, span * a, za), (0, span * b, zb), .05, .05, c))
    g.append(beam((0, 0, H - .1), (0, 1.3, z1 + .02), .07, .07, c))
    for y in (2.0, 6.0):                                   # 每条线的吊柱、绝缘子、定位管（相对柱子的 Y）
        g.append(beam((0, y + .55, z0 + .1), (0, y + .55, 5.35), .08, .08, d))
        g.append(lathe([(.03, 0), (.085, .05), (.05, .1), (.085, .15), (.05, .2), (.085, .25), (.03, .3)], 5, P('brownroof', h), cx=0, cy=y, ).move(0, 0, 6.05) if lod == 0 else box(-.06, .06, y - .06, y + .06, 6.05, 6.35, P('brownroof', h), 'snwetb'))
        g.append(beam((0, y, 6.35), (0, y, 6.62), .05, .05, d))
        g.append(beam((0, y + .55, 5.42), (0, y - .1, 5.24), .045, .045, d))
        g.append(beam((0, y + .55, 5.95), (0, y, 6.05), .045, .045, d))
    g.append(beam((0, -.5, H - .25), (0, .5, H - .25), .08, .08, d, ends=True))
    for y in (-.42, .42):
        g.append(box(-.05, .05, y - .05, y + .05, H - .21, H - .03, P('white', h), 'snwet'))
    return join(g)


def catenary_wires(x0, x1, y, h=0, r=.02, n=8, drops=6):
    """一跨接触网：承力索下垂、接触线拉直、吊弦。y 是线路中心。"""
    t = np.linspace(0, 1, n + 1)
    c = P('dark_m', h)
    ms = np.stack([x0 + (x1 - x0) * t, np.full(n + 1, y), 6.05 - .62 * 4 * t * (1 - t)], 1)
    g = [tube(ms, r, 3, c), tube([(x0, y - .1, 5.22), ((x0 + x1) / 2, y + .1, 5.18), (x1, y - .1, 5.22)], r, 3, c)]
    for i in range(1, drops):
        u = i / drops
        k = 1 - abs(2 * u - 1)
        g.append(tube([(x0 + (x1 - x0) * u, y - .1 + .2 * k, 5.215 - .04 * k), (x0 + (x1 - x0) * u, y, 6.05 - .62 * 4 * u * (1 - u))], r * .6, 3, c))
    return join(g)


def rail_signal(h=0, green=True):
    """三显示信号机，灯面朝 -Y。"""
    g = [bar((0, .12, -.3), (0, .12, 4.6), .07, 5, P('steel', h)), cbox(0, 0, 3.1, .5, .26, 1.5, .08, P('dark_m', h)), box(-.36, .36, .07, .11, 2.95, 4.75, P('dark_m', h), 'snwetb')]
    for k, (lk, on) in enumerate(((LAMP_R, not green), (P('amber', h), False), (LAMP_G, green))):
        z = 4.28 - k * .44
        a = np.linspace(0, 2 * math.pi, 9)[:-1]
        f = polycap(np.stack([.125 * np.cos(a), .125 * np.sin(a), np.zeros(8)], 1), lk if on or k == 1 else P('red' if k == 0 else 'teal', h)).xf(rx(90)).move(0, -.145, z)
        g.append(f)
        hood = lathe([(.15, 0), (.15, .2)], 8, P('dark_m', h), a0=0, a1=180).xf(rx(90)).move(0, -.13, z)
        g.append(hood.two(.01))
    for k in range(8):
        g.append(box(-.16, .16, .2, .24, .5 + k * .33, .53 + k * .33, P('steel', h), 'snt'))
    return join(g)


def xing_post(h=0, arrow='arrow_l', sign='xing'):
    """道口警报机：黄黑杆、交叉牌、两只红灯、方向指示、喇叭。正面朝 -Y。"""
    fc = D('facet')
    lk = Look(fc.mat, (fc.r[0], fc.r[1], fc.r[0] + (fc.r[2] - fc.r[0]) * .5, fc.r[3]))
    g = [cbox(0, 0, -.35, .5, .5, .57, .04, P('conc', h), .85)]
    # 杆：斜纹沿高度铺
    a = np.linspace(0, 2 * math.pi, 7)
    Pg = np.stack([np.stack([.075 * np.cos(a), .075 * np.sin(a), np.full(7, z)], 1) for z in (.2, 3.95)], 1)
    st = np.stack([np.stack([np.full(7, v), a / 6.283], 1) for v in (0, 1)], 1)
    g.append(grid(Pg, D('facet'), st=st, closeu=True))
    for s_ in (-1, 1):                                       # 交叉牌
        q = box(-.72, .72, -.03, .03, -.1, .1, P('steel', h), 'nwetb')
        f = quads([((-.72, -.03, -.1), (.72, -.03, -.1), (.72, -.03, .1), (-.72, -.03, .1))], D('facet'))
        g.append(join([q, f]).xf(ry(38 * s_)).move(0, -.12 - .035 * (s_ > 0), 3.55))
    g.append(beam((-.5, -.06, 2.62), (.5, -.06, 2.62), .08, .08, P('dark_m', h), ends=True))
    b = np.linspace(0, 2 * math.pi, 11)[:-1]
    for sx in (-1, 1):
        x = sx * .4
        g.append(polycap(np.stack([.27 * np.cos(b), .27 * np.sin(b), np.zeros(10)], 1), P('black', h)).xf(rx(90)).move(x, -.13, 2.62))
        g.append(polycap(np.stack([.135 * np.cos(b), .135 * np.sin(b), np.zeros(10)], 1), LAMP_R).xf(rx(90)).move(x, -.165, 2.62))
        g.append(lathe([(.17, 0), (.17, .24)], 8, P('black', h), a0=-10, a1=190).xf(rx(90)).move(x, -.13, 2.62).two(.01))
        g.append(polycap(np.stack([.27 * np.cos(b), .27 * np.sin(b), np.zeros(10)], 1), P('black', h), up=False).xf(rx(90)).move(x, -.10, 2.62))
    g.append(join([box(-.48, .48, -.1, .06, 2.92, 3.24, P('black', h), 'nwetb'), quads([((-.48, -.1, 2.92), (.48, -.1, 2.92), (.48, -.1, 3.24), (-.48, -.1, 3.24))], Sg(arrow))]))
    g.append(join([box(-.5, .5, -.1, -.07, 1.62, 2.12, P('steel', h), 'nwetb'), quads([((-.5, -.1, 1.62), (.5, -.1, 1.62), (.5, -.1, 2.12), (-.5, -.1, 2.12))], Sg(sign, False))]))
    g.append(lathe([(.05, 0), (.17, .3)], 7, P('steel', h)).xf(rx(80)).move(0, -.04, 3.9))
    return join(g)


def gate_machine(h=0):
    """栏木机箱，栏木轴在 (0,-.28,.98)。"""
    return join([cbox(0, 0, 0, .52, .46, 1.18, .05, P('steel', h), (.8, 1), top=P('yellow', h)), box(-.2, .2, -.245, -.23, .5, .85, P('yellow', h), 'swetb'),
                 cbox(0, 0, -.8, .7, .64, .84, .04, P('conc', h), .8)])


def gate_arm(L_=6.8, h=0):
    """栏木：原点在转轴，向 +X 伸出，黄黑相间，带红灯、垂帘和配重。"""
    f = D('facet')
    g = []
    for z0, z1, r_ in ((-.05, .05, 1), ):
        for y, sgn in ((-.045, 1), (.045, -1)):
            a = ((.1, y, z0), (L_, y, z0), (L_, y, z1), (.1, y, z1))
            g.append(quads([a if sgn > 0 else (a[1], a[0], a[3], a[2])], f))
        g.append(quads([((.1, -.045, z1), (L_, -.045, z1), (L_, .045, z1), (.1, .045, z1))], f))
        g.append(quads([((.1, .045, z0), (L_, .045, z0), (L_, -.045, z0), (.1, -.045, z0))], f, .75))
        g.append(quads([((L_, -.045, z0), (L_, .045, z0), (L_, .045, z1), (L_, -.045, z1))], P('yellow', h)))
    g.append(cbox(-.32, 0, -.12, .5, .16, .24, .03, P('dark_m', h), bottom=True))
    g.append(box(-.1, .14, -.07, .07, -.09, .09, P('steel', h), 'snwetb'))
    for x in (L_ * .42, L_ * .78):
        g.append(box(x - .07, x + .07, -.09, .09, .05, .2, LAMP_R, 'snwet'))
    sk = LfS('bars', 12.0)
    A = [((.6, 0, -.52), (L_ - .1, 0, -.52), (L_ - .1, 0, -.05), (.6, 0, -.05))]
    g.append(quads(A, sk).two(.012))
    g.append(beam((.6, 0, -.52), (L_ - .1, 0, -.52), .03, .03, P('white_m', h)))
    return join(g)


def footbridge(p0, p1, p2, W_=3.2, h=0, n=24, z0=.14, zc=1.25, z2=None, ycut=1e9):
    """弯弯的步行斜拉桥：二次贝塞尔平面线，单根斜塔，细索。返回 (桥体, 塔基位置)。"""
    t = np.linspace(0, 1, n + 1)[:, None]
    p0, p1, p2 = (np.asarray(p, float) for p in (p0, p1, p2))
    c = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t ** 2 * p2
    z = z0 + ((z0 if z2 is None else z2) - z0) * t[:, 0] + (zc - z0) * np.sin(t[:, 0] * math.pi) ** .9
    ctr = np.column_stack([c, z])
    tn = np.gradient(ctr[:, :2], axis=0)
    tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    rt = np.stack([tn[:, 1], -tn[:, 0]], 1)
    sec = [(-W_ / 2, 0), (W_ / 2, 0), (W_ / 2 + .12, -.12), (W_ / 2 - .5, -.55), (-W_ / 2 + .5, -.55), (-W_ / 2 - .12, -.12), (-W_ / 2, 0)]
    g = []
    look = [Gd('prom', 16), P('white_m', h), P('white_m', h), P('conc_d', h), P('white_m', h), P('white_m', h)]
    for k in range(6):
        a, b = sec[k], sec[k + 1]
        Pg = np.empty((n + 1, 2, 3))
        for q, (o, dz) in enumerate((a, b)):
            Pg[:, q, :2] = ctr[:, :2] + rt * o
            Pg[:, q, 2] = z + dz
        e = grid(Pg[:, ::-1] if k == 0 else Pg[:, ::-1], look[k], .7 if k == 3 else 1.0, smooth=False)
        want = np.array((0, 0, 1.)) if k == 0 else None
        m = e.P.mean(1)
        j = np.argmin(((m[:, None, :2] - ctr[None, :, :2]) ** 2).sum(-1), 1)
        out = m - np.column_stack([ctr[j, :2], z[j] - .25])
        s = np.einsum('ij,ij->i', out, e.N[:, 0])
        if (s < 0).mean() > .5:
            e = e.flip()
        g.append(e)
    for sg in (-1, 1):                                       # 朝河边公园一侧的桥面边沿，一条灯带
        if (rt[n // 2] * sg)[1] < 0:
            q = np.column_stack([ctr[:, :2] + rt * sg * (W_ / 2 + .15), z - .17])[2:-2]
            q = q if sg > 0 else q[::-1]
            e = quads(np.stack([q[:-1], q[1:], q[1:] + (0, 0, .09), q[:-1] + (0, 0, .09)], 1), LAMP_W)
            g.append(e if e.N[len(e) // 2, 0, 1] < 0 else e.flip())
    for sg in (-1, 1):
        pth = np.column_stack([ctr[:, :2] + rt * sg * (W_ / 2 - .08), z])
        k = int(np.argmax(pth[:, 1] < ycut))               # 桥头伸进路桥底下的一截不要栏杆
        if k:
            f = (ycut - pth[k - 1, 1]) / (pth[k, 1] - pth[k - 1, 1])
            pth = np.concatenate([[pth[k - 1] + (pth[k] - pth[k - 1]) * f], pth[k:]])
        g.append(railing(np.concatenate([pth[:-1:2], pth[-1:]]), h, 1.12, 2.6, 'white_m', True, (1.0,), .035, 2))
    # 斜塔：立在外弯一侧
    i = n // 2 + 1
    side = -1 if np.dot(rt[i], p1 - (p0 + p2) / 2) < 0 else 1
    base = ctr[i, :2] + rt[i] * side * 5.4
    lean = rt[i] * side
    top = np.array((*(base + lean * 5.2), 23.0))
    b0 = np.array((*base, -3.6))
    g.append(tube([b0, b0 + (top - b0) * .5, top], [.75, .58, .26], 8, P('white_m', h)))
    g.append(lathe([(1.9, -4.2), (1.9, -2.5), (1.5, -2.2), (0, -2.15)], 10, P('conc', h), (.8, 1), cx=base[0], cy=base[1], sharp=(1, 2)))
    for k in range(2, n - 1, 2):
        a = np.array((*(ctr[k, :2] + rt[k] * side * (W_ / 2 + .02)), z[k] - .02))
        q = top + (b0 - top) * (.02 + .16 * abs(k - i) / n)
        g.append(tube([a, q], .032, 3, P('white_m', h)))
    for sgn in (-1, 1):                                      # 背索
        e = base + lean * 11.5 + tn[i] * sgn * 7.5
        g.append(tube([(e[0], e[1], -2.6), top - (0, 0, .5)], .06, 4, P('white_m', h)))
        g.append(cbox(e[0], e[1], -3.8, 1.6, 1.6, 1.4, .12, P('conc', h), (.8, 1)))
    g.append(box(top[0] - .16, top[0] + .16, top[1] - .16, top[1] + .16, 22.96, 23.35, LAMP_R, 'snwetb'))
    return join(g)


# ================================================================ 海上
def cable_bridge(h=3):
    """跨海斜拉桥：沿 X，两座 A 形塔在 x=0 和 x=340，边跨 150，桥面 y=0、z=32。返回主桥。"""
    wh, st, sd = P('white_m', h), P('steel', h), P('steel_d', h)
    g = []
    zd = 32.0
    x0, x1 = -150.0, 490.0
    n = 32
    xs = np.linspace(x0, x1, n + 1)
    sec = [(-13, 0), (-13.6, -1.4), (-7, -3.6), (7, -3.6), (13.6, -1.4), (13, 0)]
    for k in range(5):
        Pg = np.empty((2, 2, 3))
        A = []
        for a, b in zip(xs[:-1:4], xs[4::4]):
            p, q = sec[k], sec[k + 1]
            A.append(((a, p[0], zd + p[1]), (b, p[0], zd + p[1]), (b, q[0], zd + q[1]), (a, q[0], zd + q[1])))
        e = quads(A, wh if k in (0, 4) else st, .78 if k in (1, 2, 3) else 1.0)
        m = e.P.mean(1) - (0, 0, zd - 1.5)
        m[:, 0] = 0
        g.append(e if (np.einsum('ij,ij->i', m, e.N[:, 0]) > 0).mean() > .5 else e.flip())
    g.append(quads([((x0, -13, zd), (x1, -13, zd), (x1, 13, zd), (x0, 13, zd))], P('asphalt', h)))
    for sy in (-1, 1):
        g.append(box(x0, x1, sy * 12.8 - .2, sy * 12.8 + .2, zd, zd + 1.3, wh, 'sn'))
    Ht = 122.0
    for px in (0.0, 340.0):
        for sy in (-1, 1):                                   # 塔腿：下段外张，桥面以上内收成 A 形
            g.append(tube([(px, sy * 13.5, -4), (px, sy * 18.0, zd - 2), (px, sy * 2.6, 96), (px, sy * 2.0, Ht)], [4.2, 3.4, 2.3, 1.9], 4, wh, a0=45, flat=True))
        g.append(box(px - 2.4, px + 2.4, -16.5, 16.5, zd - 7.4, zd - 4, wh, 'snwetb'))
        g.append(box(px - 2.3, px + 2.3, -4.5, 4.5, 93, Ht + .4, wh, 'snwetb'))
        g.append(extrude(oval(20, 44, 12, px, 0, 3.0), -4, 3.0, P('conc', h), ao=(.8, 1)))
        g.append(box(px - .5, px + .5, -.5, .5, Ht, Ht + 5, wh, 'snwet'))
        g.append(box(px - 1.0, px + 1.0, -1.0, 1.0, Ht + 5, Ht + 7, LAMP_R, 'snwet'))
        for sy in (-1, 1):
            for sx in (-1, 1):
                for i in range(1, 13):
                    dx = 12.6 * i
                    a = np.array((px + sx * dx, sy * 12.6, zd + .8))
                    b = np.array((px, sy * 1.2, 92 + 2.2 * i))
                    if x0 <= a[0] <= x1:
                        g.append(tube([a, b], .30, 3, wh))
    return join(g)


def viaduct(path, w=26, z=32.0, h=3, step=60, pier=True, slope=None):
    """引桥：沿平面折线的箱梁 + 桥墩。path [(x,y,z)...]。"""
    p = np.asarray(path, float)
    wh, st = P('white_m', h), P('steel', h)
    t = np.gradient(p[:, :2], axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    r_ = np.stack([t[:, 1], -t[:, 0]], 1)
    sec = [(-w / 2, 1.1), (-w / 2, -1.2), (-w * .28, -3.2), (w * .28, -3.2), (w / 2, -1.2), (w / 2, 1.1)]
    g = []
    for k in range(5):
        Pg = np.empty((len(p), 2, 3))
        for q, (o, dz) in enumerate((sec[k], sec[k + 1])):
            Pg[:, q, :2] = p[:, :2] + r_ * o
            Pg[:, q, 2] = p[:, 2] + dz
        e = grid(Pg, wh if k in (0, 4) else st, .76 if k in (1, 2, 3) else 1, smooth=False)
        m = e.P.mean(1)
        j = np.argmin(((m[:, None, :2] - p[None, :, :2]) ** 2).sum(-1), 1)
        o = m - np.column_stack([p[j, :2], p[j, 2] - 1.0])
        g.append(e if (np.einsum('ij,ij->i', o, e.N[:, 0]) > 0).mean() > .5 else e.flip())
    Pg = np.stack([np.column_stack([p[:, :2] + r_ * w / 2, p[:, 2]]), np.column_stack([p[:, :2] - r_ * w / 2, p[:, 2]])], 1)
    g.append(grid(Pg, P('asphalt', h), smooth=False))
    if pier:
        L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        for s_ in np.arange(step * .5, L_[-1], step):
            c = [np.interp(s_, L_, p[:, k]) for k in range(3)]
            j = min(int(np.searchsorted(L_, s_)), len(p) - 1)
            a = math.degrees(math.atan2(t[j, 1], t[j, 0]))
            q = join([box(-1.6, 1.6, -5, 5, -4 - c[2], -5.0, P('conc', h), 'snwe', (.85, 1)), box(-1.8, 1.8, -8, 8, -5.0, -3.2, P('conc_l', h), 'snwetb')]).rotz(a)
            g.append(q.move(*c))
    return join(g)


def ship_container(seed, L_=140.0, h=3, color='ship_navy'):
    """集装箱船，船头朝 +X，水线 z=0。"""
    r = rng(seed)
    W_ = 22.0
    g = []
    x = np.array((-.5, -.47, -.2, .2, .36, .45, .5)) * L_
    hw = np.array((.72, .92, 1, 1, .82, .42, .03)) * W_ / 2
    top = np.array((9.2, 9.2, 8.2, 8.2, 9.0, 11.2, 12.6))
    hull, red, dk = P(color, h), P('ship_red', h), P('steel_d', h)
    for sy in (-1, 1):
        for z0, z1, lk, k0, k1 in ((-1.0, 1.6, red, .86, .93), (1.6, None, hull, .93, 1.0)):
            Pg = np.empty((len(x), 2, 3))
            Pg[:, 0] = np.column_stack([x - (x > .4 * L_) * 3.0 * (1 - k0) * 8, sy * hw * k0, np.full(len(x), z0)])
            Pg[:, 1] = np.column_stack([x, sy * hw * k1, top if z1 is None else np.full(len(x), z1)])
            e = grid(Pg, lk, smooth=False)
            g.append(e if sy < 0 else e.flip())
        Pg = np.stack([np.column_stack([x, sy * (hw + .32), top - .8]), np.column_stack([x, sy * (hw + .32), top + 1.0])], 1)   # 舷墙
        e = grid(Pg, P('white_m', h), smooth=False)
        g.append((e if sy < 0 else e.flip()).two(.5))
    st_ = [(-.5 * L_, -hw[0], -1), (-.5 * L_, hw[0], -1), (-.5 * L_, hw[0], top[0]), (-.5 * L_, -hw[0], top[0])]
    g.append(quads([(st_[1], st_[0], st_[3], st_[2])], hull))
    pts = [(a, -b, t) for a, b, t in zip(x, hw, top)] + [(a, b, t) for a, b, t in zip(x[::-1], hw[::-1], top[::-1])]
    k = len(x)
    g.append(join([quads([(pts[i], pts[i + 1], pts[2 * k - 2 - i], pts[2 * k - 1 - i])], P('terracotta', h), .8) for i in range(k - 1)]))
    # 货箱堆
    bx = -.30 * L_
    while bx < .33 * L_:
        n = int(r.integers(2, 6))
        for y0 in (-9.6, -3.2, 3.2):
            m = max(1, n - int(r.integers(0, 2)))
            for q in range(m):
                lk = D('cont', r.integers(6))
                g.append(box(bx, bx + 12.0, y0, y0 + 6.2, 8.4 + q * 2.7, 8.4 + q * 2.7 + 2.6, lk, 'snwe' + ('t' if q == m - 1 else ''), top=P(('cont_a', 'cont_b', 'cont_c', 'cont_d')[int(r.integers(4))], h)))
        bx += 12.8
    # 上层建筑
    a = -.405 * L_
    wh = P('white_m', h)
    g.append(box(a - 5, a + 5, -9.5, 9.5, 8.5, 20, wh, 'snwet', (.85, 1)))
    g.append(box(a - 4, a + 5.4, -11, 11, 20, 23.6, wh, 'snwetb'))
    g.append(quads([((a + 5.75, -10.6, 21.2), (a + 5.75, 10.6, 21.2), (a + 5.75, 10.6, 22.9), (a + 5.75, -10.6, 22.9))], Wn('band', 1, True), B=.9))
    for sy, f in ((-1, 0), (1, 1)):
        q = ((a - 3.6, sy * 11.35, 21.2), (a + 5, sy * 11.35, 21.2), (a + 5, sy * 11.35, 22.9), (a - 3.6, sy * 11.35, 22.9))
        g.append(quads([q if sy < 0 else (q[1], q[0], q[3], q[2])], Wn('band', 1, True), B=.8))
        for z in (10, 13, 16):
            q = ((a - 4.4, sy * 9.85, z), (a + 4.4, sy * 9.85, z), (a + 4.4, sy * 9.85, z + 1.6), (a - 4.4, sy * 9.85, z + 1.6))
            g.append(quads([q if sy < 0 else (q[1], q[0], q[3], q[2])], Wn('band', 1, True), B=float(r.random())))
    g.append(box(a - 9.5, a - 6.2, -2.4, 2.4, 9, 26, P('ship_navy', h), 'snwet'))
    g.append(box(a - 9.9, a - 5.8, -2.8, 2.8, 21, 23.4, P('yellow', h), 'snwetb'))
    g.append(tube([(a, 0, 23.6), (a, 0, 32)], .3, 4, wh))
    g.append(box(a - .5, a + .5, -.5, .5, 32, 33, LAMP_W, 'snwet'))
    g.append(tube([(.44 * L_, 0, 11), (.44 * L_, 0, 21)], .35, 4, wh))
    return join(g)


def ferry(h=2):
    """白色渡轮，船头朝 +X，长 46 米。"""
    g = []
    L_ = 46.0
    x = np.array((-.5, -.44, .1, .32, .44, .5)) * L_
    hw = np.array((.86, 1, 1, .74, .34, .03)) * 5.2
    top = np.array((3.4, 3.4, 3.4, 4.0, 4.8, 5.2))
    wh, bl = P('white_m', h), P('blue', h)
    for sy in (-1, 1):
        for a, b, lk in ((-.8, .9, bl), (.9, None, wh)):
            Pg = np.stack([np.column_stack([x, sy * hw * (.9 if a < 0 else .95), np.full(6, a)]), np.column_stack([x, sy * hw * (.95 if a < 0 else 1), top if b is None else np.full(6, b)])], 1)
            e = grid(Pg, lk, smooth=False)
            g.append(e if sy < 0 else e.flip())
    g.append(quads([((-.5 * L_, hw[0], -.8), (-.5 * L_, -hw[0], -.8), (-.5 * L_, -hw[0], 3.4), (-.5 * L_, hw[0], 3.4))], wh))
    pts = [(a, -b, t) for a, b, t in zip(x, hw, top)] + [(a, b, t) for a, b, t in zip(x[::-1], hw[::-1], top[::-1])]
    g.append(join([quads([(pts[i], pts[i + 1], pts[10 - i], pts[11 - i])], P('tan', h), .85) for i in range(5)]))
    r = rng(5)
    for x0, x1, w, z0, z1 in ((-19, 12, 4.6, 3.4, 6.4), (-16, 8, 4.0, 6.7, 9.3), (1, 7, 3.2, 9.6, 11.9)):
        g.append(box(x0, x1, -w, w, z0, z1, wh, 'snwet'))
        g.append(box(x0 - 1.4, x1 + .6, -w - .5, w + .5, z1, z1 + .3, wh, 'snwetb'))
        for sy in (-1, 1):
            m = max(1, int((x1 - x0) / 6))
            for i in range(m):
                a, b = x0 + .5 + (x1 - x0 - 1) * i / m, x0 + .5 + (x1 - x0 - 1) * (i + 1) / m
                q = ((a, sy * (w + .04), z0 + .9), (b, sy * (w + .04), z0 + .9), (b, sy * (w + .04), z1 - .5), (a, sy * (w + .04), z1 - .5))
                g.append(quads([q if sy < 0 else (q[1], q[0], q[3], q[2])], Wn('band', 3, h >= 2), B=float(r.random())))
        g.append(quads([((x1 + .04, -w + .3, z0 + .9), (x1 + .04, w - .3, z0 + .9), (x1 + .04, w - .3, z1 - .5), (x1 + .04, -w + .3, z1 - .5))], Wn('band', 3, h >= 2), B=.9))
    g.append(box(-11, -7.6, -1.5, 1.5, 9.6, 14.5, bl, 'snwet'))
    g.append(box(-11.05, -7.55, -1.55, 1.55, 12.6, 13.6, wh, 'snwe'))
    g.append(tube([(4, 0, 11.9), (4, 0, 17)], .14, 4, wh))
    g.append(box(3.8, 4.2, -.2, .2, 17, 17.4, LAMP_W, 'snwet'))
    return join(g)


def fishing_boat(seed, h=1, L_=9.0):
    """小渔船，船头朝 +X。"""
    r = rng(seed)
    c = P(('blue', 'white_m', 'teal', 'red')[int(r.integers(4))], h)
    wh = P('white_m', h)
    x = np.array((-.5, -.1, .3, .5)) * L_
    hw = np.array((1.2, 1.4, 1.0, .05))
    top = np.array((.9, .85, 1.15, 1.7))
    g = []
    for sy in (-1, 1):
        for a, b, lk, k0, k1 in ((-.4, .35, c, .8, .92), (.35, None, wh, .92, 1.0)):
            Pg = np.stack([np.column_stack([x, sy * hw * k0, np.full(4, a)]), np.column_stack([x, sy * hw * k1, top if b is None else np.full(4, b)])], 1)
            e = grid(Pg, lk, smooth=False)
            e = e if sy < 0 else e.flip()
            g.append(e if b is not None else e.two(.02))
    g.append(quads([((x[0], 1.2, -.4), (x[0], -1.2, -.4), (x[0], -1.2, .9), (x[0], 1.2, .9))], wh))
    pts = [(a, -b, t - .16) for a, b, t in zip(x, hw, top)] + [(a, b, t - .16) for a, b, t in zip(x[::-1], hw[::-1], top[::-1])]
    g.append(join([quads([(pts[i], pts[i + 1], pts[6 - i], pts[7 - i])], P('tan', h), .85) for i in range(3)]))
    g.append(box(-1.9, .1, -.85, .85, .75, 2.55, wh, 'snwet', (.85, 1)))
    g.append(box(-2.1, .35, -1.0, 1.0, 2.55, 2.68, c, 'snwetb'))
    for q in (((-1.7, -.87, 1.5), (-.1, -.87, 1.5), (-.1, -.87, 2.3), (-1.7, -.87, 2.3)), ((-.1, .87, 1.5), (-1.7, .87, 1.5), (-1.7, .87, 2.3), (-.1, .87, 2.3)), ((.12, -.7, 1.5), (.12, .7, 1.5), (.12, .7, 2.3), (.12, -.7, 2.3))):
        g.append(quads([q], P('glass_d', h)))
    g.append(tube([(-.9, 0, 2.6), (-.9, 0, 5.6)], .06, 3, wh))
    g.append(tube([(2.4, 0, .9), (2.6, 0, 4.2)], .05, 3, wh))
    g.append(tube([(-.9, 0, 5.4), (2.6, 0, 4.1), (4.3, 0, 1.6)], .02, 3, P('steel_d', h)))
    g.append(tube([(-.9, 0, 4.4), (-3.9, 0, 3.2)], .05, 3, wh))
    for k in range(3):
        z = np.interp(2.175 + k * .7, (-.9, 2.6, 4.3), (5.4, 4.1, 1.6))
        g.append(box(2.0 + k * .7, 2.35 + k * .7, -.03, .03, z - .38, z + .02, P('lampwarm', h), 'snwetb'))
    return join(g)


def sailboat(seed, h=2):
    r = rng(seed)
    c = P(('sakura', 'white', 'sky', 'orange')[int(r.integers(4))], h)
    wh = P('white', h)
    x = np.array((-3.6, -1, 2.2, 3.9))
    hw = np.array((.9, 1.2, .8, .04))
    g = []
    for sy in (-1, 1):
        Pg = np.stack([np.column_stack([x, sy * hw * .7, np.full(4, -.3)]), np.column_stack([x, sy * hw, np.array((.8, .75, .9, 1.1))])], 1)
        e = grid(Pg, wh, smooth=False)
        g.append(e if sy < 0 else e.flip())
    g.append(quads([((-3.6, .9, -.3), (-3.6, -.9, -.3), (-3.6, -.9, .8), (-3.6, .9, .8))], wh))
    g.append(tube([(.3, 0, .7), (.3, 0, 11)], .07, 3, P('steel', h)))
    for a, b, d_, lk in (((.27, 0, 1.6), (-3.4, .5, 1.7), (.27, 0, 10.6), wh), ((3.6, 0, 1.05), (.5, .3, 1.5), (.33, 0, 9.6), c)):
        t = tri(a, b, d_, lk)
        g.append(t.two(.02))
    return join(g)


def lighthouse(h=2):
    """海上灯塔：礁石、圆形基座、白塔、红色回廊和灯室。灯心单独给。总高约 31 米（自水面）。返回 (塔身, 灯心, 灯心高度)。"""
    n = 14
    wh, rd, cc = P('white', h), P('red', h), P('conc', h)
    g = []
    q = rng(77)
    N_ = Noise(5)
    a = np.linspace(0, 2 * math.pi, 23)
    rings = [(20, -4.0), (17.5, -.2), (15, 1.6), (11.5, 3.0), (8.2, 3.8), (0, 4.0)]
    Pg = np.empty((23, 6, 3))
    for j, (R_, z) in enumerate(rings):
        k = 1 + .26 * N_(np.cos(a) * 1.6 + j * .45, np.sin(a) * 1.6 + 3) + .12 * N_(np.cos(a) * 5, np.sin(a) * 5 + j)
        k[-1] = k[0]
        zz = z + (.9 * N_(np.cos(a) * 3 + 9, np.sin(a) * 3 + j) if 0 < j < 5 else 0)
        Pg[:, j] = np.stack([R_ * k * 1.25 * np.cos(a), R_ * k * np.sin(a), np.broadcast_to(zz, a.shape)], 1)
        Pg[-1, j] = Pg[0, j]
    rk = grid(Pg, P('rock', h), smooth=False)
    g.append(rk.ao_z(-3, 2, .62, 1))
    for k in range(9):
        t = q.random() * 6.28
        R_ = q.uniform(17, 24)
        s_ = q.uniform(1.2, 2.8)
        g.append(blob((R_ * 1.2 * math.cos(t), R_ * math.sin(t), -3 + s_ * .3), (s_ * 1.4, s_, s_), 300 + k, P('rock_d', h), 6, 3, bump=.3, lo=.7))
    g.append(lathe([(7.2, 2.5), (7.2, 5.6), (6.8, 5.9), (0, 5.9)], n, cc, (.75, 1), sharp=(1, 2)))
    g.append(lathe([(3.9, 5.9), (3.9, 7.2), (3.45, 7.6), (2.75, 16), (2.35, 23.2)], n, wh, (.8, 1), sharp=(1, 2)))
    g.append(lathe([(3.24, 9.56), (3.37, 9.6), (3.12, 12.6), (2.98, 12.64)], n, rd, sharp=(1, 2)))   # 一道红带
    g.append(lathe([(2.35, 23.2), (3.5, 24.1), (3.6, 24.5), (1.9, 24.5)], n, rd, (.72, 1), sharp=(1, 2)))
    for k in range(n):                                       # 回廊栏杆
        t = k / n * 6.283
        g.append(beam((3.4 * math.cos(t), 3.4 * math.sin(t), 24.5), (3.4 * math.cos(t), 3.4 * math.sin(t), 25.7), .09, .09, rd))
    t = np.linspace(0, 6.283, n + 1)
    g.append(tube(np.stack([3.4 * np.cos(t), 3.4 * np.sin(t), np.full(n + 1, 25.7)], 1), .08, 3, rd))
    g.append(lathe([(1.95, 24.5), (1.95, 25.3)], n, wh))
    for k in range(7):                                       # 灯室立柱（玻璃省去，露出灯心）
        t = k / 7 * 6.283
        g.append(beam((1.8 * math.cos(t), 1.8 * math.sin(t), 25.3), (1.8 * math.cos(t), 1.8 * math.sin(t), 28.0), .16, .16, rd))
    g.append(disc(0, 0, 25.3, 1.95, n, cc))
    g.append(lathe([(.6, 25.3), (.42, 25.7)], 8, cc))       # 灯座
    g.append(lathe([(2.3, 27.9), (2.25, 28.3), (1.5, 29.5), (.35, 30.2), (.2, 30.9), (0, 31.3)], n, rd, (.85, 1), sharp=(1,)))
    g.append(disc(0, 0, 27.9, 2.3, n, rd, up=False, ao=.6))
    for z, ang in ((9, 200), (14, 170), (19, 215)):          # 小窗
        R_ = np.interp(z, (7.6, 16, 23.2), (3.45, 2.75, 2.35))
        g.append(pane(.8, 1.3, Wn('small', 1, h >= 2), -R_ - .05, 1, .9).rotz(ang - 180).move(0, 0, z))
        g.append(pane(.8, 1.3, Wn('small', 2, h >= 2), -R_ - .05, 1, .7).rotz(ang).move(0, 0, z + 1))
    g.append(box(-8.6, -5.2, -2.6, 2.2, 3.4, 7.4, wh, 'snwet', (.8, 1)))   # 看守小屋
    g.append(roof_gable(3.4, 4.8, 7.4, 28, .3, P('red', h), rd, 'y', None, 2).move(-6.9, -.2, 0))
    lamp = join([lathe([(.55, -.95), (.95, -.4), (.95, .4), (.55, .95), (0, 1.05)], 8, LAMP_W), box(-1.35, 1.35, -.42, .42, -.42, .42, LAMP_W, 'snwetb')])
    return join(g), lamp, 26.6


def tetrapod(h=0, s=1.0):
    """消波块：四只短脚。"""
    d = np.array(((0, 0, 1), (.943, 0, -.333), (-.471, .816, -.333), (-.471, -.816, -.333)))
    g = [tube([(0, 0, 0), v * .55, v * 1.0], [.46, .40, .29], 5, P('seawall', h), cap=False, up=(.3, .5, .81)) for v in d]
    for v in d:
        u = np.cross(v, (.3, .5, .81))
        u /= np.linalg.norm(u)
        w = np.cross(v, u)
        a = np.linspace(0, 6.283, 6)[:-1]
        ring_ = [v * 1.0 + .29 * (math.cos(t) * u + math.sin(t) * w) for t in a]
        c = v * 1.03
        for i in range(5):
            p, q = ring_[i], ring_[(i + 1) % 5]
            n = np.cross(p - c, q - c)
            g.append(tri(c, p, q, P('seawall', h)) if n @ v > 0 else tri(c, q, p, P('seawall', h)))
    return join(g).scale(s)


def harbor_light(col='red', h=1):
    c = P(col, h)
    return join([lathe([(1.5, 0), (1.5, .7), (.95, .9), (.7, 5.2)], 8, c, (.8, 1), sharp=(1,)), lathe([(.7, 5.2), (1.05, 5.4), (1.05, 5.6), (.45, 5.65)], 8, P('white', h)),
                 lathe([(.42, 5.65), (.42, 6.5)], 6, LAMP_R if col == 'red' else LAMP_G), lathe([(.42, 6.48), (.6, 6.5), (0, 7.1)], 6, c, sharp=(1,))])


def islet(seed, R_=60.0, H=22.0, h=3, trees=1.0, n=26):
    """小岛：礁石裙边、草坡、树冠团。"""
    q = rng(seed)
    N_ = Noise(seed)
    a = np.linspace(0, 2 * math.pi, n + 1)
    f = np.array(((1.12, -4), (1.0, .4), (.92, 3.2), (.74, H * .42), (.48, H * .78), (.2, H * .97), (0, H)))
    Pg = np.empty((n + 1, 7, 3))
    ax = q.uniform(1.25, 1.7)
    sh = q.uniform(-.25, .25)
    for j, (r_, z) in enumerate(f):
        k = 1 + .24 * N_(np.cos(a) * 1.4 + 3, np.sin(a) * 1.4 + j * .16) + .07 * N_(np.cos(a) * 5 + j, np.sin(a) * 5)
        k[-1] = k[0]
        Pg[:, j] = np.stack([R_ * ax * r_ * k * np.cos(a) + sh * R_ * (1 - r_), R_ * r_ * k * np.sin(a), z + (H * .1 if 2 < j < 6 else 0) * N_(np.cos(a) * 2, np.sin(a) * 2 + j)], 1)
        Pg[-1, j] = Pg[0, j]
    g = [grid(Pg[:, :3], P('rock', h), smooth=False).ao_z(-3, 2, .7, 1), grid(Pg[:, 2:], P('islet', h))]
    if trees:
        m = int(R_ * .9 * trees)
        for _ in range(m):
            t, r_ = q.random() * 6.28, math.sqrt(q.random()) * .78
            z = np.interp(r_, (0, .2, .48, .74, .92), (H, H * .97, H * .78, H * .42, 3.2))
            s_ = min(R_ * q.uniform(.085, .13), q.uniform(8, 13))
            g.append(dome(R_ * ax * r_ * math.cos(t) + sh * R_ * (1 - r_), R_ * r_ * math.sin(t), z - s_ * .4, s_, s_ * 1.35, P('sakura_d' if q.random() < .10 else 'islet_d' if q.random() < .55 else 'canopy', h), q, 6, .72))
    return join(g)


# ================================================================ 山上和远郊的地标
def view_tower(h=2):
    """半山的观览电塔，56 米：三足收腰的白塔身、两层观景舱、红白天线桁架。"""
    wh, rd, sd = P('white', h), P('red', h), P('steel_d', h)
    g = []
    r = rng(9)
    for k in range(3):                                       # 三条外张的腿
        a = math.radians(90 + k * 120)
        c, s = math.cos(a), math.sin(a)
        g.append(tube([(9 * c, 9 * s, -4), (5.4 * c, 5.4 * s, 9), (2.7 * c, 2.7 * s, 20), (2.2 * c, 2.2 * s, 30)], [1.1, .95, .8, .7], 5, wh))
        g.append(cbox(9 * c, 9 * s, -3, 3.4, 3.4, 3.6, .2, P('conc', h), (.8, 1)))
    g.append(lathe([(1.9, -3), (1.9, 31)], 8, P('bluegrey', h), (.8, 1)))
    for z, R_ in ((9, 5.6), (17, 3.6), (24, 2.9)):
        a = np.linspace(0, 6.283, 13)
        g.append(tube(np.stack([R_ * np.cos(a), R_ * np.sin(a), np.full(13, z)], 1), .28, 4, rd))
    g.append(lathe([(2.6, 28), (6.4, 31.2), (7.0, 31.8)], 16, wh, (.72, .95)))
    p = oval(13.8, 13.8, 16)
    lk = Wn('band', 1, True)
    for z0, R_, hh in ((31.8, 7.0, 2.8), (35.4, 6.0, 2.6)):
        e = _facade(oval(R_ * 1.97, R_ * 1.97, 16), z0, z0 + hh, lk, r, cw=30, ch=20, vh=1, sm=True)
        e.UV[..., 1] = np.interp(e.P[..., 2], (z0, z0 + hh), (lk.r[1], lk.r[3]))
        g.append(e)
        g.append(lathe([(R_, z0 + hh), (R_ + .35, z0 + hh + .25), (R_ + .3, z0 + hh + .75), (R_ - 1.4, z0 + hh + .8)], 16, wh if z0 < 33 else rd, sharp=(2,)))
    g.append(lathe([(5.0, 38.8), (2.0, 41.0), (1.5, 41.2)], 12, rd))
    z = 41.0                                                 # 天线桁架：红白相间
    w0 = 1.5
    for k in range(5):
        w1 = w0 * .74
        lk = rd if k % 2 == 0 else wh
        z1 = z + 3.0
        q0 = [(sx * w0, sy * w0, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        q1 = [(sx * w1, sy * w1, z1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4):
            g.append(beam(q0[i], q1[i], .26, .26, lk))
            if i in (0, 3, 1):
                g.append(beam(q0[i], q1[(i + 1) % 4], .15, .15, lk))
            g.append(beam(q1[i], q1[(i + 1) % 4], .18, .18, lk))
        z, w0 = z1, w1
    g.append(tube([(0, 0, 55.4), (0, 0, 61)], [.22, .1], 4, wh))
    g.append(box(-.35, .35, -.35, .35, 61, 61.8, LAMP_R, 'snwetb'))
    for k in range(6):
        a = k / 6 * 6.283
        zz = 42 + (k % 3) * 2.2
        q = np.interp(zz, (41, 44, 47), (1.5, 1.11, .82)) / max(abs(math.cos(a)), abs(math.sin(a))) + .08
        g.append(box(-.5, .5, -.12, .12, 0, 1.2, wh, 'snwetb').rotz(math.degrees(a) + 90).move(q * math.cos(a), q * math.sin(a), zz))
    return join(g)


def pagoda(h=1, n=5):
    """五重塔，27 米左右。"""
    g = [box(-5.4, 5.4, -5.4, 5.4, -3, 1.0, P('stone', h), 'snwet', (.75, 1))]
    z = 1.0
    w = 7.4
    rd, ww, rf = P('vermilion', h), P('ivory', h), P('greygreen', h)
    for k in range(n):
        hh = 2.9 - k * .16
        g.append(box(-w / 2, w / 2, -w / 2, w / 2, z, z + hh, ww, 'snwe', (.9, .66)))
        for s_ in 'swe':
            for x in (-.17, .17):
                g.append(put(box(-.16, .16, -.1, 0, 0, hh, rd, 'swe', (1, .7)), s_, x * w, z, w, w))
            g.append(put(box(-w / 2, w / 2, -.16, 0, hh * .1, hh * .1 + .3, rd, 'stb'), s_, 0, z, w, w))
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            g.append(box(sx * w / 2 - .2, sx * w / 2 + .2, sy * w / 2 - .2, sy * w / 2 + .2, z, z + hh, rd, 'snwe', (1, .7)))
        o = w / 2 + 2.3
        t, zt = (w / 2 * .80, 1.5) if k < n - 1 else (.55, 2.3)   # 最上一层收成攒尖
        zz = z + hh
        p = [(-o, -o), (o, -o), (o, o), (-o, o)]
        q = [(-t, -t), (t, -t), (t, t), (-t, t)]
        for i in range(4):                                   # 起翘的檐：角部抬高
            a, b = np.array(p[i]), np.array(p[(i + 1) % 4])
            c, d_ = np.array(q[i]), np.array(q[(i + 1) % 4])
            u = np.linspace(0, 1, 5)
            lift = .55 * (2 * np.abs(u - .5)) ** 2.4
            Pg = np.stack([np.column_stack([a + (b - a) * u[:, None], zz + lift]), np.column_stack([(a + c) / 2 + ((b + d_) / 2 - (a + c) / 2) * u[:, None], zz + zt * .41 + lift * .3]), np.column_stack([c + (d_ - c) * u[:, None], np.full(5, zz + zt)])], 1)
            g.append(grid(Pg, S('roof_green', h >= 2) if h < 3 else rf, 1, st=np.stack([np.broadcast_to(u[:, None], (5, 3)), np.broadcast_to(np.array((0, .5, 1.)), (5, 3))], -1)))
            Pu = np.stack([np.column_stack([c + (d_ - c) * u[:, None], np.full(5, zz - .05)]), np.column_stack([a + (b - a) * u[:, None], zz + lift - .16])], 1)
            g.append(grid(Pu, rd, .6))
            Pe = np.stack([np.column_stack([a + (b - a) * u[:, None], zz + lift - .16]), np.column_stack([a + (b - a) * u[:, None], zz + lift])], 1)
            g.append(grid(Pe, P('charcoal', h), smooth=False))
        z = zz + zt
        w *= .86
    g.append(lathe([(.6, z - .1), (.7, z + .4), (.2, z + .7), (.14, z + 5.6), (0, z + 6.2)], 6, P('gold', h)))
    for k in range(5):
        g.append(lathe([(.2, z + 1.4 + k * .62), (.52 - k * .05, z + 1.55 + k * .62), (.2, z + 1.7 + k * .62)], 6, P('gold', h)))
    return join(g)


def torii(w=2.6, H=3.2, h=0, plaque=False, lod=0):
    """朱红鸟居，正面朝 -Y。"""
    rd, bk = P('vermilion', h), P('black', h)
    n = 7 if lod == 0 else 5
    g = []
    for sx in (-1, 1):
        g.append(tube([(sx * (w / 2 + .1), 0, -.2), (sx * w / 2 * .94, 0, H + .04)], [.15, .125], n, rd))
        g.append(lathe([(.21, -.05), (.21, .32), (.16, .38)], n, bk, .85, cx=sx * (w / 2 + .09)))
    g.append(beam((-w / 2 - .38, 0, H - .72), (w / 2 + .38, 0, H - .72), .13, .2, rd, ends=True))
    u = np.linspace(-1, 1, 7)
    for z0, hh, ww, dep, lk in ((H - .12, .16, w / 2 + .62, .24, rd), (H + .04, .14, w / 2 + .74, .32, bk)):
        z = z0 + .16 * np.abs(u) ** 2.2
        lo = np.column_stack([u * ww, z])
        for sy in (-1, 1):
            Pg = np.stack([np.column_stack([lo[:, 0], np.full(7, sy * dep / 2), lo[:, 1]]), np.column_stack([lo[:, 0], np.full(7, sy * dep / 2), lo[:, 1] + hh])], 1)
            e = grid(Pg, lk, smooth=False)
            g.append(e if sy < 0 else e.flip())
        Pt = np.stack([np.column_stack([lo[:, 0], np.full(7, -dep / 2), lo[:, 1] + hh]), np.column_stack([lo[:, 0], np.full(7, dep / 2), lo[:, 1] + hh])], 1)
        g.append(grid(Pt, lk, smooth=False))
        Pb = Pt.copy()
        Pb[..., 2] -= hh
        g.append(grid(Pb, lk, .65, smooth=False).flip())
        for e in (0, -1):
            a = (lo[e, 0], lo[e, 1])
            q = ((a[0], -dep / 2, a[1]), (a[0], dep / 2, a[1]), (a[0], dep / 2, a[1] + hh), (a[0], -dep / 2, a[1] + hh))
            g.append(quads([q if e == -1 else (q[1], q[0], q[3], q[2])], lk))
    if plaque:
        g.append(join([box(-.24, .24, -.14, -.02, H - .68, H - .08, P('black', h), 'nwetb'), quads([((-.24, -.14, H - .68), (.24, -.14, H - .68), (.24, -.14, H - .08), (-.24, -.14, H - .08))], Sg('torii', False))]))
    return join(g)


def stone_lantern(h=0):
    c = P('stone', h)
    return join([lathe([(.36, 0), (.36, .2), (.16, .32), (.14, 1.0), (.32, 1.18)], 6, c, (.8, 1), sharp=(1,)), box(-.2, .2, -.2, .2, 1.18, 1.52, LAMP_W, 'snwe'),
                 *[box(sx * .2 - .05, sx * .2 + .05, sy * .2 - .05, sy * .2 + .05, 1.18, 1.52, c, 'snwe') for sx in (-1, 1) for sy in (-1, 1)],
                 lathe([(.2, 1.52), (.46, 1.56), (.3, 1.78), (.08, 1.92), (.1, 2.02), (0, 2.14)], 6, c, sharp=(1,))])


def ropeway_station(h=1):
    """缆车下站，正面朝 -Y，10×8 米。"""
    g = [box(-5.2, 5.2, -4.2, 4.2, -2.5, .5, P('conc_d', h), 'snwet', (.75, 1))]
    w1 = P('cream', h)
    g.append(walls(10, 8, .5, 4.6, S('lap_wood'), eave=.5))
    g.append(box(-5.1, 5.1, -4.1, 4.1, 4.6, 4.85, P('white_m', h), 'snwetb'))
    g.append(walls(10, 6.4, 4.85, 7.2, w1, eave=.4).move(0, .8, 0))
    g.append(roof_gable(10, 6.4, 7.2, 24, .9, S('roof_green'), P('greygreen', h), 'x', P('cream', h), 0, .7).move(0, .8, 0))
    g.append(gable_wall(10, 6.4, 7.2, 24, w1).move(0, .8, 0))
    for k, x in enumerate((-3.5, 0, 3.5)):
        g.append(put(window(2.6, 2.4, Wn('shop', k + 1), 0, P('darkwood', h), False, .6 + .1 * k), 's', x, .95, 10, 8))
    for x in (-3.2, 0, 3.2):
        g.append(put(window(1.9, 1.3, Wn('sq', x + 5), 0, P('white_m', h), True, .7), 's', x, 5.3, 10, 6.4).move(0, .8, 0))
    g.append(join([box(-2.35, 2.35, -.16, 0, 0, 1.05, P('white_m', h), 'swetbn'), pane(4.55, .98, Sg('cable'), -.17, 1, .97).move(0, 0, .035), *[beam((x, .06, -.05), (x, .62, .7), .07, .07, P('steel_d', h)) for x in (-1.9, 1.9)]]).move(0, -5.2, 4.6))   # 招牌立在雨棚顶上
    g.append(box(-5.4, 5.4, -5.6, -4.2, .3, .5, P('stone', h), 'swet', (.8, 1)))
    for x in (-4.9, 4.9):
        g.append(beam((x, -5.3, .5), (x, -5.3, 4.5), .18, .18, P('darkwood', h)))
    g.append(box(-5.3, 5.3, -5.6, -4.0, 4.45, 4.6, P('greygreen', h), 'swetb'))
    return join(g)


def gondola(h=1, col=0):
    """缆车吊厢，吊点在原点。"""
    g = [beam((0, 0, 0), (0, 0, -2.2), .1, .1, P('steel_d', h)), box(-.5, .5, -.12, .12, -.15, .12, P('steel_d', h), 'snwetb')]
    lk = Wn('cab', col)
    x, y, z0, z1 = 1.5, 1.05, -4.5, -2.2
    g.append(quads([[np.where(np.array(c) == 1, (x, y, z1), (-x, -y, z0)) for c in FACES[f]] for f in 'snwe'], lk, (.9, 1), B=.9))
    g.append(box(-x + .1, x - .1, -y + .1, y - .1, z1, z1 + .22, P('white_m', h), 'snwet'))
    g.append(box(-x, x, -y, y, z0 - .05, z0, P('steel_d', h), 'b', .7))
    return join(g)


def ferris_wheel(R_=25.0, h=2, n=16):
    """摩天轮：返回 (转盘，原点在轮轴、绕 Y 轴转), (支架与底座), 轮轴高度。轮面朝 ±Y。"""
    wh, pk, bl = P('white', h), P('sakura_d', h), P('sky', h)
    W_ = 2.2
    g = []
    for sy in (-1, 1):
        for R0, r_ in ((R_, .34), (R_ * .82, .2)):
            a = np.linspace(0, 2 * math.pi, 33 if R0 == R_ else 25)
            g.append(tube(np.stack([R0 * np.cos(a), np.full(len(a), sy * W_), R0 * np.sin(a)], 1), r_, 3, wh if R0 == R_ else pk, up=(0, 1, 0), a0=45))
        for k in range(n):
            t = k / n * 2 * math.pi
            g.append(beam((0, sy * W_ * .6, 0), (R_ * math.cos(t), sy * W_, R_ * math.sin(t)), .22, .22, wh, up=(0, 1, 0)))
    for k in range(n):
        t = k / n * 2 * math.pi
        p = (R_ * math.cos(t), R_ * math.sin(t))
        g.append(beam((p[0], -W_, p[1]), (p[0], W_, p[1]), .24, .24, wh))
        t2 = t + math.pi / n
        g.append(beam((R_ * .82 * math.cos(t2), -W_, R_ * .82 * math.sin(t2)), (R_ * .82 * math.cos(t2), W_, R_ * .82 * math.sin(t2)), .16, .16, pk))
        # 圆形吊舱：转到哪儿都一样，不需要单独摆正
        q = (1.06 * p[0], 1.06 * p[1])
        col = P(('sakura', 'sky', 'yellow', 'green', 'orange', 'purple')[k % 6], h)
        s_ = blob((0, 0, 0), (1.75, 1.45, 1.75), 60, col, 7, 3, None, .9, 0.0)
        s_.UV[:] = s_.UV * 0 + np.array([(col.r[0] + col.r[2]) / 2, (col.r[1] + col.r[3]) / 2])
        g.append(s_.move(q[0], 0, q[1]))
        for sy in (-1, 1):
            e = np.linspace(0, 6.283, 7)[:-1]
            c = polycap(np.stack([.98 * np.cos(e), .98 * np.sin(e), np.zeros(6)], 1), P('glass_l', h)).xf(rx(90 if sy < 0 else -90)).move(q[0], sy * 1.36, q[1])
            g.append(c)
    g.append(lathe([(0, -W_ - .4), (2.0, -W_ - .3), (2.0, W_ + .3), (0, W_ + .4)], 10, pk, sharp=(1, 2)).xf(rx(90)))
    wheel = join(g)
    zc = R_ + 7.0
    s = []
    for sy in (-1, 1):
        for sx in (-1, 1):
            s.append(beam((sx * 11.5, sy * 7.5, -1), (sx * .5, sy * (W_ + 1.0), zc), .95, .95, wh))
        s.append(beam((-7.4, sy * 5.9, zc * .36), (7.4, sy * 5.9, zc * .36), .6, .6, wh))
    s.append(box(-15, 15, -9.5, 9.5, -2, 1.6, P('conc_l', h), 'snwet', (.8, 1)))
    s.append(box(-8, 8, -9.2, -3.6, 1.6, 5.0, P('sakura', h), 'snwet', (.85, 1)))
    s.append(box(-8.6, 8.6, -9.8, -3.0, 5.0, 5.5, wh, 'snwetb'))
    for i in range(4):
        s.append(quads([((-7 + i * 3.6, -9.25, 2.0), (-4 + i * 3.6, -9.25, 2.0), (-4 + i * 3.6, -9.25, 4.4), (-7 + i * 3.6, -9.25, 4.4))], Wn('shop', i, h >= 2), B=.9))
    return wheel, join(s), zc


def coaster(h=2):
    """过山车的起伏轨道，沿 X 约 90 米。"""
    x = np.linspace(-46, 46, 34)
    z = 4 + 13 * np.exp(-((x + 28) / 9.5) ** 2) + 9.5 * np.exp(-((x + 3) / 7.5) ** 2) + 6.5 * np.exp(-((x - 20) / 6.5) ** 2) + 3.5 * np.exp(-((x - 38) / 5) ** 2)
    y = 3 * np.sin(x / 15)
    c, sp = P('vermilion', h), P('white', h)
    pth = np.stack([x, y, z], 1)
    g = [tube(pth + (0, -.8, 0), .26, 4, c), tube(pth + (0, .8, 0), .26, 4, c)]
    for i in range(1, 33, 2):
        g.append(beam((x[i], y[i] - .8, 0), (x[i], y[i] - .2, z[i] - .1), .24, .24, sp))
        if z[i] > 8:
            g.append(beam((x[i], y[i] - 1.6, 0), (x[i] + 2.4, y[i], z[i] * .62), .18, .18, sp))
    return join(g)


def water_tower(h=1):
    """蘑菇形高架水塔，29 米。"""
    wh = P('white', h)
    n = 16
    g = [lathe([(3.2, -1), (2.5, 1.0), (1.7, 5), (1.55, 15), (2.0, 18)], n, wh, (.8, 1)), lathe([(2.0, 18), (6.6, 21.4)], n, P('bluegrey', h), (.7, .9))]
    t = D('tank')
    a = np.linspace(0, 2 * math.pi, n + 1)
    Pg = np.stack([np.stack([6.6 * np.cos(a), 6.6 * np.sin(a), np.full(n + 1, z)], 1) for z in (21.4, 26.2)], 1)
    st = np.stack([np.stack([(a / math.pi) % 1.0001, np.full(n + 1, v)], 1) for v in (0, 1)], 1)
    for i in range(n):                                       # 每半圈一张字
        f0 = (i % (n // 2)) / (n // 2)
        s_ = np.array([[(f0, 0), (f0, 1)], [(f0 + 2 / n, 0), (f0 + 2 / n, 1)]])
        g.append(grid(Pg[i:i + 2], t, st=s_, smooth=False))
        nn = Pg[i:i + 2, 0] * (1, 1, 0)
    cyl = join(g[-n:])
    N = cyl.P * (1, 1, 0)
    cyl.N = N / np.linalg.norm(N, axis=-1, keepdims=True)
    g = g[:-n] + [cyl]
    g.append(lathe([(6.6, 26.2), (6.8, 26.4), (4.6, 27.9), (1.2, 28.7), (0, 28.8)], n, P('sky', h), sharp=(1,)))
    e = np.linspace(0, 6.283, n + 1)
    g.append(tube(np.stack([7.3 * np.cos(e), 7.3 * np.sin(e), np.full(n + 1, 22.4)], 1), .06, 3, wh))
    g.append(lathe([(6.6, 21.4), (7.4, 21.4), (7.4, 21.55), (6.6, 21.55)], n, wh, sharp=(1, 2)))
    g += [bar((7.3 * math.cos(q), 7.3 * math.sin(q), 21.5), (7.3 * math.cos(q), 7.3 * math.sin(q), 22.4), .06, 3, wh) for q in e[:-1:2]]
    g.append(tube([(0, 0, 28.7), (0, 0, 32)], .08, 3, P('steel', h)))
    g.append(box(-.3, .3, -.3, .3, 32, 32.6, LAMP_R, 'snwetb'))
    return join(g)


def chimney(H=22.0, r0=1.3, h=1, kind='bath'):
    n = 10
    a = np.linspace(0, 2 * math.pi, n + 1)
    if kind == 'bath':
        q = D('logo')
        body = lathe([(r0 * 1.15, -1), (r0 * .92, H * .55)], n, P('ivory', h), (.8, 1))
        z0, z1 = H * .55, H * .55 + 3.6
        g = [body]
        for i in range(n):
            f0, f1 = (i % 5) / 5 * .5, (i % 5 + 1) / 5 * .5
            R_ = r0 * .92
            Pg = np.array([[(R_ * math.cos(a[k]), R_ * math.sin(a[k]), z) for z in (z0, z1)] for k in (i, i + 1)])
            g.append(grid(Pg, q, st=np.array([[(f0, 0), (f0, 1)], [(f1, 0), (f1, 1)]]), smooth=False))
        g.append(lathe([(r0 * .92, z1), (r0 * .8, H - .6), (r0 * .95, H - .4), (r0 * .95, H), (r0 * .6, H)], n, P('ivory', h), sharp=(1, 2, 3)))
        g.append(disc(0, 0, H - .02, r0 * .61, n, P('black', h), ao=.6))
    else:
        t = D('stack')
        Pg = np.stack([np.stack([R_ * np.cos(a), R_ * np.sin(a), np.full(n + 1, z)], 1) for R_, z in ((r0, -2), (r0 * .72, H * .5), (r0 * .58, H))], 1)
        st = np.stack([np.stack([np.linspace(0, 1, n + 1), np.full(n + 1, v)], 1) for v in (0, .5, 1)], 1)
        g = [grid(Pg, t, st=st, closeu=True), disc(0, 0, H - .1, r0 * .56, n, P('charcoal', h), ao=.7)]
        for z in (H * .5, H * .93):
            R_ = np.interp(z, (0, H * .5, H), (r0, r0 * .72, r0 * .58)) + .5
            g.append(lathe([(R_ - .5, z - .2), (R_, z), (R_, z + .2), (R_ - .5, z + .2)], n, P('steel', h), sharp=(1, 2)))
        g.append(box(-.4, .4, -.4, .4, H, H + .8, LAMP_R, 'snwet'))
    return join(g)


def wind_turbine(H=46.0, h=4):
    """风机：返回 (塔筒, 桨叶)，桨叶原点在轮毂、绕 Y 轴转，朝 +Y（北，面向城里）。"""
    wh = P('white', h)
    g = [tube([(0, 0, -6), (0, 0, H)], [1.5, .8], 6, wh), box(-1.1, 1.1, -3.6, 1.6, H - .3, H + 2.0, wh, 'snwetb')]
    b = []
    for k in range(3):
        a = math.radians(90 + 120 * k)
        d_, s_ = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
        L_ = 21.0
        q = [d_ * .8 - s_ * .5, d_ * .8 + s_ * .5, d_ * L_ * .3 + s_ * 1.3, d_ * L_ + s_ * .1, d_ * L_ * .3 - s_ * .5]
        p = np.array(q)
        f = np.array(((0, 1, 2), (0, 2, 4), (4, 2, 3)))
        for t in f:
            u = tri(*p[t], wh)
            b.append(u.two(.12))
    b.append(lathe([(1.0, -.8), (1.0, .4), (0, 1.5)], 6, wh, sharp=(1,)).xf(rx(-90)))
    return join(g), join(b), H + .9


def gantry_crane(h=4, col='vermilion', H=42.0):
    """岸边集装箱起重机，大臂伸向 -X（水面）。"""
    c = P(col, h)
    g = []
    for sx in (0, 16):
        for sy in (-9, 9):
            g.append(beam((sx, sy, 0), (sx, sy, H * .72), 1.5, 1.5, c))
        g.append(beam((sx, -9, H * .26), (sx, 9, H * .26), 1.3, 1.6, c))
        g.append(beam((sx, -9, H * .72), (sx, 9, H * .72), 1.3, 1.6, c))
    for sy in (-9, 9):
        g.append(beam((0, sy, H * .72), (16, sy, H * .72), 1.2, 1.5, c))
        g.append(beam((0, sy, H * .26), (16, sy, H * .72), .8, .9, c))
    for sy in (-3, 3):
        g.append(beam((-46, sy, H * .76), (28, sy, H * .76), 1.4, 2.0, c, ends=True))
    g.append(beam((0, -4, H * .76), (4, 0, H * 1.16), .9, .9, c))
    g.append(beam((0, 4, H * .76), (4, 0, H * 1.16), .9, .9, c))
    g.append(beam((16, 0, H * .76), (4, 0, H * 1.16), .8, .8, c))
    for x in (-44, -22):
        g.append(beam((x, 0, H * .78), (4, 0, H * 1.15), .45, .45, P('steel', h)))
    g.append(beam((27, 0, H * .78), (4, 0, H * 1.15), .45, .45, P('steel', h)))
    g.append(box(18, 27, -3.6, 3.6, H * .8, H * .92, P('white', h), 'snwet'))
    g.append(box(-20, -16, -2.5, 2.5, H * .66, H * .74, P('white', h), 'snwetb'))
    return join(g)


# ================================================================ 地面带、街头小件
def flipv(lk):
    return Look(lk.mat, (lk.r[0], lk.r[3], lk.r[2], lk.r[1]), lk.per)


def strip(p0, p1, s0, s1, z, look, seg=1, ao=1.0, z1=None):
    """沿 p0→p1 的带子：横向从 s0 到 s1（行进方向左侧为正，s0 < s1 时朝上），z/z1 是两边高度。U 顺着走向。"""
    p0, p1 = np.asarray(p0[:2], float), np.asarray(p1[:2], float)
    L_ = np.linalg.norm(p1 - p0)
    d = (p1 - p0) / L_
    l_ = np.array((-d[1], d[0]))
    z1 = z if z1 is None else z1
    t = np.linspace(0, 1, seg + 1)
    A = []
    for a, b in zip(t[:-1], t[1:]):
        q0, q1 = p0 + (p1 - p0) * a, p0 + (p1 - p0) * b
        A.append(((*(q0 + l_ * s0), z), (*(q1 + l_ * s0), z), (*(q1 + l_ * s1), z1), (*(q0 + l_ * s1), z1)))
    k = float(p0 @ d) / (look.per or 1.0)
    return quads(A, look, ao, off=(k + t[:-1] * L_ / (look.per or 1.0))[:, None])


def paving(x0, x1, y0, y1, z, look, w=5.2):
    """大块铺装：按 w 米一幅横着铺，花纹不拉长。"""
    n = max(1, round((y1 - y0) / w))
    k = (y1 - y0) / n
    return join([strip((x0 + i * 3.7, y0 + i * k), (x1 + i * 3.7, y0 + i * k), 0, k, z, look).move(-i * 3.7, 0, 0) for i in range(n)])


def section(path, sec, smooth=False):
    """把截面沿平面折线扫出来。path (n,2 或 3)；sec = [(左为正的横向, 高, look 或 None, ao)...]，相邻两点成一条带，从右到左给就朝上。"""
    p = np.asarray(path, float)
    if p.shape[1] == 2:
        p = np.column_stack([p, np.zeros(len(p))])
    t = np.gradient(p[:, :2], axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    l_ = np.stack([-t[:, 1], t[:, 0]], 1)
    g = []
    for a, b in zip(sec[:-1], sec[1:]):
        if a[2] is None:
            continue
        Q = np.empty((len(p), 2, 3))
        for q, e in enumerate((a, b)):
            o = e[0](p) if callable(e[0]) else e[0]
            Q[:, q, :2] = p[:, :2] + l_ * np.asarray(o).reshape(-1, 1)
            Q[:, q, 2] = p[:, 2] + e[1]
        ao = np.broadcast_to(np.array((a[3] if len(a) > 3 else 1.0, b[3] if len(b) > 3 else 1.0)), (len(p), 2))
        g.append(grid(Q, a[2], ao, smooth=smooth))
    return join(g)


def bench(h=0):
    """木条长椅，正面朝 -Y，宽 1.6。"""
    w, m = P('wood', h), P('dark_m', h)
    if h:                                                    # 对岸的：座板、靠背、两条腿
        return join([box(-.8, .8, -.3, .17, .42, .46, w, 'snwet'), box(-.8, .8, .16, .22, .46, .88, w, 'snwet')] + [box(x - .03, x + .03, -.26, .2, 0, .42, m, 'swe') for x in (-.62, .62)])
    g = [box(-.8, .8, y, y + .13, .42, .46, w, 'snwetb') for y in (-.3, -.13, .04)]
    g += [box(-.8, .8, .22, .26, z, z + .12, w, 'snwetb') for z in (.58, .76)]
    for x in (-.62, .62):
        g += [box(x - .03, x + .03, -.26, .2, 0, .42, m, 'snwe', (.8, 1)), box(x - .03, x + .03, .19, .23, .42, .86, m, 'snwet')]
    return join(g)


def vending(i=0, h=0):
    b = P(('white_m', 'red', 'blue')[i % 3], h)
    return join([box(-.56, .56, -.36, .36, 0, 1.83, b, 'nwet', (.85, 1)), quads([((-.56, -.36, 0), (.56, -.36, 0), (.56, -.36, 1.83), (-.56, -.36, 1.83))], D('vend', i), B=.95),
                 box(-.6, .6, -.4, .4, -.1, 0, P('conc_d', h), 'snwet')])


def traffic_mirror(h=0):
    g = [bar((0, .06, 0), (0, .06, 2.9), .045, 5, P('orange', h))]
    a = np.linspace(0, 6.283, 13)[:-1]
    for r_, z, y, lk in ((.44, 2.42, -.02, P('orange', h)), (.38, 2.42, -.05, P('glass_l', h))):
        g.append(polycap(np.stack([r_ * np.cos(a), r_ * np.sin(a), np.zeros(12)], 1), lk).xf(rx(90)).move(0, y, z))
    g.append(polycap(np.stack([.44 * np.cos(a), .44 * np.sin(a), np.zeros(12)], 1), P('orange', h), up=False).xf(rx(90)).move(0, .02, 2.42))
    g.append(lathe([(.44, -.02), (.44, .02)], 12, P('orange', h)).xf(rx(90)).move(0, 0, 2.42))
    g.append(quads([((-.2, -.02, 1.5), (.2, -.02, 1.5), (.2, -.02, 1.85), (-.2, -.02, 1.85))], Sg('curve', False)).two(.02))
    return join(g)


def name_pillar(sign, h=0, look='stone'):
    """桥头名牌石：基座、碑身、压顶，名牌嵌在正面（朝 -Y），两端各一盏方灯。宽约 4 米。"""
    c, d = P(look, h), P('stone_d', h)
    r = T.SIGN[sign]
    ph = 1.0
    pw = ph * r[2] / r[3]
    W = pw + .7
    g = [cbox(0, 0, -.1, W + .34, .92, .42, .05, d, (.75, 1)), cbox(0, 0, .3, W, .56, 1.38, .05, c, (.82, 1)), cbox(0, 0, 1.66, W + .22, .78, .16, .04, c, .95, bottom=True),
         box(-pw / 2 - .06, pw / 2 + .06, -.33, -.28, .44, 1.52, P('dark_m', h), 'swetb'), quads([((-pw / 2, -.336, .48), (pw / 2, -.336, .48), (pw / 2, -.336, .48 + ph), (-pw / 2, -.336, .48 + ph))], Sg(sign, False))]
    for sx in (-1, 1):
        x = sx * (W / 2 - .28)
        g += [box(x - .13, x + .13, -.13, .13, 1.82, 2.12, LAMP_W, 'snwe'), box(x - .17, x + .17, -.17, .17, 1.78, 1.84, P('dark_m', h), 'snwet')]
        g += [lathe([(.27, 2.12), (.05, 2.28)], 4, P('dark_m', h), cx=x, sharp=(0,)), box(x - .19, x + .19, -.19, .19, 2.08, 2.13, P('dark_m', h), 'snweb')]
    return join(g)


def end_post(h=0, col='dark_m'):
    """桥栏杆的端柱，高 1.5 米，顶上一盏小灯。"""
    c = P(col, h)
    return join([cbox(0, 0, -.1, .34, .34, 1.36, .04, c, (.8, 1)), box(-.1, .1, -.1, .1, 1.26, 1.46, LAMP_W, 'snwe'), box(-.15, .15, -.15, .15, 1.46, 1.52, c, 'snwetb')])


def roadblock(h=0, w=6.0):
    """前方施工的围挡一段：黄黑栏板、告示牌、警示灯。正面朝 -Y。"""
    g = []
    n = int(round(w / 2.0))
    for i in range(n):
        x = -w / 2 + 1 + i * 2.0
        for sx in (-.78, .78):
            g.append(beam((x + sx, -.24, 0), (x + sx, 0, 1.02), .05, .05, P('steel', h)))
            g.append(beam((x + sx, .24, 0), (x + sx, 0, 1.02), .05, .05, P('steel', h)))
        for z in (.38, .74):                                 # 横板钉在前腿外侧
            y = -.24 * (1 - (z + .11) / 1.02) - .06
            g.append(box(x - .92, x + .92, y - .025, y + .025, z, z + .22, D('facet'), 'snwetb'))
        g.append(box(x - .86, x - .7, -.07, .07, 1.0, 1.18, LAMP_R, 'snwetb'))
    g.append(sign_post('closed', 1.5, 1.0, 1.95, h, False).move(0, -.32, 0))
    return join(g)


def portal(w=8.0, H=5.4, h=0, sign='tunnel', depth=9.0, look='masonry', wing=5.0, thick=0):
    """隧道洞口，正面朝 -Y：石砌门脸、拱圈、名牌、翼墙、洞内暗面；thick 是门脸往山里的厚度，两侧露得出来时给。"""
    st = S(look, h >= 2)
    r = w / 2
    zc = H - r if H > r else 0
    a = np.linspace(0, math.pi, 13)
    arc = np.stack([-r * np.cos(a), zc + r * np.sin(a)], 1)
    top = H + 2.2
    W_ = r + wing
    g = []
    xs = [-W_, *arc[:, 0], W_]
    for i in range(12):                                      # 拱上墙面
        (x0, z0), (x1, z1) = arc[i], arc[i + 1]
        lk = Look(st.mat, (0, st.r[1], 1, st.r[3]), st.per)
        q = quads([((x0, 0, z0), (x1, 0, z1), (x1, 0, top), (x0, 0, top))], lk, (.8, 1))
        q.UV[..., 0] = q.P[..., 0] / st.per
        q.UV[..., 1] = st.r[1] + (st.r[3] - st.r[1]) * np.clip(q.P[..., 2] / top, 0, 1)
        g.append(q)
    for sx in (-1, 1):
        x0, x1 = (-W_, -r) if sx < 0 else (r, W_)
        q = quads([((x0, 0, -1), (x1, 0, -1), (x1, 0, top), (x0, 0, top))], st, (.8, 1))
        q.UV[..., 0] = q.P[..., 0] / st.per
        q.UV[..., 1] = st.r[1] + (st.r[3] - st.r[1]) * np.clip(q.P[..., 2] / top, 0, 1)
        g.append(q)
    c = P('conc_l', h)
    for i in range(12):                                      # 拱圈石
        p, q = arc[i], arc[i + 1]
        o0, o1 = (p - (0, zc)) * 1.12 + (0, zc), (q - (0, zc)) * 1.12 + (0, zc)
        g.append(quads([((p[0], -.16, p[1]), (q[0], -.16, q[1]), (o1[0], -.16, o1[1]), (o0[0], -.16, o0[1])),
                        ((o0[0], -.16, o0[1]), (o1[0], -.16, o1[1]), (o1[0], 0, o1[1]), (o0[0], 0, o0[1]))], c))
        g.append(quads([((q[0], -.16, q[1]), (p[0], -.16, p[1]), (p[0], depth, p[1]), (q[0], depth, q[1]))], P('conc_d', h), ((.62, .62, .2, .2),)))
    for sx in (-1, 1):
        g.append(box(min(sx * r, sx * r * 1.12), max(sx * r, sx * r * 1.12), -.16, 0, -.5, zc, c, 'swe', (.8, 1)))
        q = ((sx * r, 0, -.3), (sx * r, depth, -.3), (sx * r, depth, zc), (sx * r, 0, zc))
        g.append(quads([q if sx < 0 else (q[1], q[0], q[3], q[2])], P('conc_d', h), ((.6, .2, .2, .6),) if sx < 0 else ((.2, .6, .6, .2),)))
    g.append(quads([((-r, depth, -.3), (r, depth, -.3), (r, depth, zc), (-r, depth, zc))], P('void', h), .3))
    pc = polycap([(x, z, 0) for x, z in arc], P('void', h), .3)
    Q = np.stack([pc.P[..., 0], np.full(pc.P.shape[:2], depth), pc.P[..., 1]], -1)
    e = G(Q, pc.UV, np.broadcast_to(np.array((0, -1., 0)), Q.shape).copy(), pc.C, pc.M)
    n_ = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    g.append(e if n_[0, 1] < 0 else G(Q[:, ::-1], pc.UV[:, ::-1], e.N, pc.C, pc.M))
    g.append(box(-W_ - .1, W_ + .1, -.3, .5, top, top + .4, c, 'snwetb'))
    if thick:
        q = box(-W_, W_, 0, thick, -1, top, st, 'we', (.75, 1))
        q.UV[..., 1] = st.r[1] + (st.r[3] - st.r[1]) * np.clip(q.P[..., 2] / top, 0, 1)
        g += [q, quads([((-W_, .5, top), (W_, .5, top), (W_, thick, top), (-W_, thick, top))], P('grass_d', h))]
    k = 1.1
    rr = T.SIGN[sign]
    sw = k * rr[2] / rr[3]
    g.append(join([box(-sw / 2 - .1, sw / 2 + .1, -.22, 0, H + .55, H + .75 + k, P('conc_l', h), 'swetb'), quads([((-sw / 2, -.24, H + .65), (sw / 2, -.24, H + .65), (sw / 2, -.24, H + .65 + k), (-sw / 2, -.24, H + .65 + k))], Sg(sign, False))]))
    for sx in (-1, 1):
        g.append(box(sx * r * .55 - .12, sx * r * .55 + .12, .9, 1.5, zc + r * .83 - .15, zc + r * .83, LAMP_W, 'swbe'))
    return join(g)


def hedge_row(p0, p1, w=.8, hgt=.9, h=0, look='hedge'):
    """修剪过的绿篱，沿 p0→p1。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = (p1 - p0)[:2]
    L_ = np.linalg.norm(d)
    g = join([box(0, L_, -w / 2, w / 2, -.1, hgt - .08, S(look, h >= 2), 'snwe', (.62, 1)),
              quads([((0, -w / 2, hgt - .08), (L_, -w / 2, hgt - .08), (L_, -w / 2 + .1, hgt), (0, -w / 2 + .1, hgt)), ((L_, w / 2, hgt - .08), (0, w / 2, hgt - .08), (0, w / 2 - .1, hgt), (L_, w / 2 - .1, hgt)),
                     ((0, -w / 2 + .1, hgt), (L_, -w / 2 + .1, hgt), (L_, w / 2 - .1, hgt), (0, w / 2 - .1, hgt))], P('grass', h))])
    return g.xf(rz(math.degrees(math.atan2(d[1], d[0]))), (p0[0], p0[1], p0[2] if len(p0) > 2 else 0))


def flower_row(p0, p1, hgt=1.0, name='rape', rows=2, gap=.35, lean=0.0, per=16.0):
    """一溜花或草的镂空片，双面，沿 p0→p1，rows 排错开。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L_ = np.linalg.norm(d[:2])
    l_ = np.array((-d[1], d[0], 0)) / L_
    g = []
    n = max(1, int(L_ / 32))
    for r_ in range(rows):
        o = l_ * (r_ - (rows - 1) / 2) * gap
        for i in range(n):
            a, b = p0 + d * i / n + o, p0 + d * (i + 1) / n + o
            q = quads([(a, b, b + (0, 0, hgt), a + (0, 0, hgt))], LfS(name, per), (.72, 1), N=np.broadcast_to(np.array((0, 0, 1.)) * .8 - l_ * .6, (1, 4, 3)), off=r_ * .37 + i * .13)
            q.C[..., 1] = np.where(q.P[..., 2] > a[2] + hgt * .5, .6, 0)
            g.append(q.two(.012))
    j = join(g)
    j.N = np.broadcast_to(np.array((0, 0, 1.)), j.N.shape).copy()
    return j


def scatter(items, r):
    """items: [(G 列表, x, y, z, yaw, k)]"""
    return join([v[int(r.integers(len(v)))].place(x, y, z, yaw, k) for v, x, y, z, yaw, k in items])


def tetra_lo(h=0, s=1.6):
    """省面的消波块：四只三棱脚，28 面。"""
    d = np.array(((0, 0, 1), (.943, 0, -.333), (-.471, .816, -.333), (-.471, -.816, -.333)))
    g = []
    for v in d:
        g.append(tube([(0, 0, 0), v], [.50, .34], 3, P('seawall', h), up=(.3, .5, .81), flat=True))
        u = np.cross(v, (.3, .5, .81))
        u /= np.linalg.norm(u)
        w = np.cross(v, u)
        a = [v + .34 * (math.cos(t) * -u + math.sin(t) * -np.cross(u, v) * -1) for t in np.radians((0, 120, 240))]
        n = np.cross(a[1] - a[0], a[2] - a[0])
        g.append(tri(*(a if n @ v > 0 else a[::-1]), P('seawall', h)))
    return join(g).scale(s)


def tower_lo(seed, w, d, H, sk, h=4):
    """填空的小高楼：盒身 + 屋顶机房，约 40 面。"""
    r = rng(seed)
    g = [_facade(rect(w, d), 0, H, Sk(sk), r, cw=20, ch=7, vh=max(H, 60))]
    g.append(box(-w / 2 - .4, w / 2 + .4, -d / 2 - .4, d / 2 + .4, H - .2, H + 1.2, P('white_m', h), 'snwetb'))
    g.append(box(-w * .26, w * .2, -d * .25, d * .25, H + 1.2, H + 4.4, P('steel', h), 'snwet'))
    return join(g)


def ridge(az, h, R0, wid, seed, look, z0=-6.0, rows=(0, .38, .72, 1.0), step=1.2, amp=.30, back=False, cx=0.0, cy=0.0, fr=12.0):
    """一圈远山：az/h 是方位角和峰高的控制点，R0 峰线半径，wid 山脚往里伸多少米。"""
    n_ = Noise(seed)
    a0, a1 = az[0], az[-1]
    n = max(2, int(round((a1 - a0) / step)))
    a = np.linspace(a0, a1, n + 1)
    env = np.interp(a, az, h)
    prof = n_.ridged(a / fr, a * 0 + .3, 3, .42)            # 山形
    prof = np.convolve(np.pad(prof, 1, 'edge'), (.22, .56, .22), 'valid')
    prof = (prof - .30) / .55
    H = env * (1 - amp * 1.0 + amp * 1.35 * np.clip(prof, 0, 1.2))
    Pg = np.empty((n + 1, len(rows), 3))
    for j, t in enumerate(rows):
        rr = R0 - wid * (1 - t) + (1 - abs(2 * t - 1)) * wid * .30 * n_(a / 3.1 + 7, t * 2.2 + 1.7)
        z = z0 + (H - z0) * (t ** 1.18) * (1 + (.22 * n_(a / 2.4, t * 3.0 + 4.0) if 0 < t < 1 else 0))
        Pg[:, j] = np.column_stack([cx + rr * np.sin(np.radians(a)), cy + rr * np.cos(np.radians(a)), z])
    st = np.stack([np.broadcast_to(np.linspace(0, 1, n + 1)[:, None], (n + 1, len(rows))), np.broadcast_to(np.array(rows), (n + 1, len(rows)))], -1)
    return grid(Pg, look, np.broadcast_to(np.interp(rows, (0, 1), (.96, 1)), (n + 1, len(rows))), st=st, smooth=True), Pg[:, -1]
