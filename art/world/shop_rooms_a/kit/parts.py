"""几间店共用的房壳、家具结构和商品形体。商品都朝 -Y，原点在底面中心。"""
import math

from mathutils import Vector


def poly_y(b, yfront, th, pts, side, top=None, bottom=None, **k):
    """把 (x, z) 多边形做成朝 -Y 的板，前表面在 yfront，往后厚 th。"""
    with b.at(0, yfront + th, 0, rx=90):
        b.prism(pts, 0, th, side, top, bottom, **k)


def poly_x(b, x0, th, pts, side, top=None, bottom=None, **k):
    """把 (y, z) 多边形沿 +X 拉伸 th。"""
    with b.at(x0, 0, 0, rz=90, rx=90):
        b.prism(pts, 0, th, side, top, bottom, **k)


# ================================================================ 房壳
def shell(R, x0, x1, D, H, door=(1.9, 2.3), windows=(), wall='white', south=None, floor='#floor', skirt='grey', skirt_h=.1,
          cornice='white', cornice_h=.09, step=.45, porch=2.3, pave='#pave', out='offwhite', sky='%sky', sky_h=5.2, sky_r=4.4, gaps=None, sill='steel'):
    """四面墙、地面、门廊、室外地面和背景板。门在原点，南墙厚 0.24（y -0.12..0.12）。"""
    b = R.b
    R.box = (x0, x1, -1.4, D, H)              # 相机能到的范围，给「看不到的面」用
    dw, dh = door
    south = south or wall
    sx, sy, sz = b.steps(x0, x1, step), b.steps(.12, D, step), b.steps(0, H, step * 1.3)
    holes = [(-dw / 2, dw / 2, 0, dh)] + [tuple(w) for w in windows]
    gaps = gaps or {}
    with b.tag('房壳'):
        b.plane((0, 0, 0), (1, 0, 0), (0, 1, 0), sx, sy, floor)
        W = lambda s: wall if not isinstance(wall, dict) else wall[s]
        b.plane((x0, 0, 0), (0, 1, 0), (0, 0, 1), sy, sz, W('w') if isinstance(wall, dict) else wall, holes=gaps.get('w', ()))
        b.plane((x1, 0, 0), (0, -1, 0), (0, 0, 1), [-v for v in sy], sz, W('e') if isinstance(wall, dict) else wall, holes=[(-h[1], -h[0], h[2], h[3]) for h in gaps.get('e', ())])
        b.plane((0, D, 0), (1, 0, 0), (0, 0, 1), sx, sz, W('n') if isinstance(wall, dict) else wall, holes=gaps.get('n', ()))
        b.plane((0, .12, 0), (-1, 0, 0), (0, 0, 1), [-v for v in sx], sz, W('s') if isinstance(wall, dict) else south, holes=[(-h[1], -h[0], h[2], h[3]) for h in holes])
        b.plane((0, -.12, 0), (1, 0, 0), (0, 0, 1), [x0 - .2] + b.steps(x0, x1, 1.5) + [x1 + .2], b.steps(-.12, H, 1.5), out, holes=holes)
        # 洞口内侧四个面
        for h in holes:
            a, c, z0, z1 = h
            b.face(((a, -.12, z0), (a, .12, z0), (a, .12, z1), (a, -.12, z1)), out, t=(.2, .2, .9, .9))
            b.face(((c, .12, z0), (c, -.12, z0), (c, -.12, z1), (c, .12, z1)), out, t=(.2, .2, .9, .9))
            b.face(((a, -.12, z1), (c, -.12, z1), (c, .12, z1), (a, .12, z1))[::-1], out, t=(.2,) * 4)
            if z0 > 0:
                b.face(((a, -.12, z0), (c, -.12, z0), (c, .12, z0), (a, .12, z0)), out, t=(1,) * 4)
        # 外墙皮和墙顶
        t = .2
        b.face(((x0 - t, D + t, -.12), (x0 - t, -.12, -.12), (x0 - t, -.12, H), (x0 - t, D + t, H)), out, t=(0, 0, 1, 1))
        b.face(((x1 + t, -.12, -.12), (x1 + t, D + t, -.12), (x1 + t, D + t, H), (x1 + t, -.12, H)), out, t=(0, 0, 1, 1))
        b.face(((x1 + t, D + t, -.12), (x0 - t, D + t, -.12), (x0 - t, D + t, H), (x1 + t, D + t, H)), out, t=(0, 0, 1, 1))
        for q in (((x0 - t, -.12), (x0, .12), (x0, D), (x0 - t, D + t)), ((x1, .12), (x1 + t, -.12), (x1 + t, D + t), (x1, D)),
                  ((x0, D), (x1, D), (x1 + t, D + t), (x0 - t, D + t)), ((x0 - t, -.12), (x1 + t, -.12), (x1, .12), (x0, .12))):
            b.face([(*p, H) for p in q], out, t=(.8,) * 4)
        # 踢脚和顶角线
        if skirt:
            for a, c in ((x0, -dw / 2 - .06), (dw / 2 + .06, x1)):
                b.box(a, .12, 0, c, .135, skirt_h, skirt, .006, skip='sb')
            for s, g in (('w', x0), ('e', x1)):
                for a, c in _runs(.12, D, gaps.get(s, ())):
                    b.box(g, a, 0, g + (.015 if s == 'w' else -.015), c, skirt_h, skirt, .006, skip=s + 'b')
            for a, c in _runs(x0, x1, gaps.get('n', ())):
                b.box(a, D - .015, 0, c, D, skirt_h, skirt, .006, skip='nb')
        if cornice:
            c = cornice_h
            b.box(x0, .12, H - c, x1, .12 + c * .7, H, cornice, c * .3, skip='stwe')
            b.box(x0, D - c * .7, H - c, x1, D, H, cornice, c * .3, skip='ntwe')
            b.box(x0, .12, H - c, x0 + c * .7, D, H, cornice, c * .3, skip='wtns')
            b.box(x1 - c * .7, .12, H - c, x1, D, H, cornice, c * .3, skip='etns')
        # 门槛、门廊、室外地面
        if sill:
            b.box(-dw / 2, -.12, 0, dw / 2, .12, .012, sill, .005, skip='bwe')
        b.box(-porch, -1.5, -.12, porch, -.12, 0, pave, .02, skip='nb')
        b.plane((0, 0, -.12), (1, 0, 0), (0, 1, 0), [x0 - 2, x0, -porch, 0, porch, x1, x1 + 2], [-sky_r - .2, -3, -1.5, -.12], pave)
        # 背景板：椭圆弧，朝屋里
        cx, rx = (x0 + x1) / 2, (x1 - x0) / 2 + 2
        n = 14
        arc = [(cx + rx * math.cos(math.radians(180 + 180 * i / n)), -.12 + sky_r * math.sin(math.radians(180 + 180 * i / n))) for i in range(n + 1)]
        for i in range(n):
            p, q = arc[i], arc[i + 1]
            b.face(((*q, -.12), (*p, -.12), (*p, sky_h), (*q, sky_h)), sky, uv=((1 - (i + 1) / n, 0), (1 - i / n, 0), (1 - i / n, 1), (1 - (i + 1) / n, 1)))
    # 碰撞：地面、四墙、门廊围挡
    R.col(x0 - .3, -.12, -.3, x1 + .3, D + .3, 0)
    R.col(-porch, -1.5, -.3, porch, -.12, 0)
    R.col(x0 - .5, -.12, 0, x0, D + .3, H + .3)
    R.col(x1, -.12, 0, x1 + .5, D + .3, H + .3)
    R.col(x0, D, 0, x1, D + .5, H + .3)
    R.col(x0, -.12, 0, -dw / 2, .12, H + .3)
    R.col(dw / 2, -.12, 0, x1, .12, H + .3)
    R.col(-dw / 2, -.12, dh, dw / 2, .12, H + .3)
    R.col(-porch - .3, -1.8, 0, porch + .3, -1.5, 3)
    R.col(-porch - .3, -1.5, 0, -porch, -.12, 3)
    R.col(porch, -1.5, 0, porch + .3, -.12, 3)


def _runs(a, c, holes):
    out, p = [], a
    for h in sorted(holes):
        if h[2] < .2:
            if h[0] > p: out.append((p, h[0]))
            p = h[1]
    if c > p: out.append((p, c))
    return out


def window(b, x0, x1, z0, z1, n=2, fr='white', d=.07, w=.05, glass='~glass', sill=None, y=0., rows=(), glare=True, bev=.008):
    """南墙上的窗：窗框、竖梃、玻璃和两道斜的反光。"""
    f = lambda *a, **k: b.box(*a, fr, bev, **k)
    f(x0, y - d / 2, z0, x1, y + d / 2, z0 + w); f(x0, y - d / 2, z1 - w, x1, y + d / 2, z1)
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    for i, x in enumerate(xs):
        a = x if i == 0 else (x - w if i == n else x - w / 2)
        f(a, y - d / 2, z0 + w, a + w, y + d / 2, z1 - w, skip='tb')
    for r in rows:
        f(x0 + w, y - d * .4, r - w * .35, x1 - w, y + d * .4, r + w * .35, skip='we')
    pane(b, x0 + w * .5, z0 + w * .5, x1 - w * .5, z1 - w * .5, y, glass)
    if glare:
        for i in range(n):
            a, c = xs[i] + w, xs[i + 1] - w
            glare_on(b, a, z0 + w, c, z1 - w, y, glass, (i % 2) * .12)
    if sill:
        b.box(x0 - .05, .1, z0 - .041, x1 + .05, .24, z0 + .004, sill, .01, skip='')


def pane(b, x0, z0, x1, z1, y, glass='~glass', th=.006):
    """朝 ±Y 的玻璃：前后两面。"""
    b.face(((x0, y - th, z0), (x1, y - th, z0), (x1, y - th, z1), (x0, y - th, z1)), glass)
    b.face(((x1, y + th, z0), (x0, y + th, z0), (x0, y + th, z1), (x1, y + th, z1)), glass)


def glare_on(b, a, z0, c, z1, y, glass='~glass', sh=0., th=.012):
    """玻璃上的斜向反光：同一种玻璃再叠一小条，比周围亮一点。"""
    w, h = c - a, z1 - z0
    k = min(w, h * .6)
    for u, q in ((.18 + sh, .16), (.42 + sh, .06)):
        p0, p1 = a + w * u, a + w * u + k * q
        top = k * .45
        if p1 + top > c: continue
        f = ((p0, y + th, z0 + h * .1), (p1, y + th, z0 + h * .1), (p1 + top, y + th, z1 - h * .1), (p0 + top, y + th, z1 - h * .1))
        b.face(f[::-1], glass)


# ================================================================ 天花板上的东西（都放进 Ceiling）
def ceiling(b, x0, x1, D, H, skin='#ceil', step=.9, y0=.12):
    b.plane((0, 0, H), (1, 0, 0), (0, -1, 0), b.steps(x0, x1, step), [-v for v in b.steps(y0, D, step)], skin)


def troffer(b, x, y, H, w=1.2, d=.2, rz=0, skin='!led', rim='white'):
    with b.at(x, y, H, rz=rz):
        b.box(-w / 2 - .03, -d / 2 - .03, -.035, w / 2 + .03, d / 2 + .03, 0, rim, .012, skip='tb')
        X, Y, c = w / 2 + .03, d / 2 + .03, .012
        b.face([(p, q, -.035) for p, q in ((c - X, -Y), (-X, c - Y), (-X, Y - c), (c - X, Y), (X - c, Y), (X, Y - c), (X, c - Y), (X - c, -Y))], rim, t=(.6,) * 8)
        b.face(((-w / 2, d / 2, -.038), (w / 2, d / 2, -.038), (w / 2, -d / 2, -.038), (-w / 2, -d / 2, -.038)), skin)


def ac_cassette(b, x, y, H, s=.84, body='white'):
    with b.at(x, y, H):
        b.prism(b.rrect(-s / 2, -s / 2, s / 2, s / 2, .05, 2)[::-1][::-1], -.05, 0, body, top=False, smooth=50)
        q = b.rrect(-s / 2, -s / 2, s / 2, s / 2, .05, 2)
        b.face([(*p, -.05) for p in q[::-1]], body, t=(.6,) * len(q))
        i = s * .28
        b.box(-i, -i, -.062, i, i, -.05, 'lgrey', .008, skip='t', bottom='pearl')
        for k in range(-3, 4):
            b.box(-i * .85, k * i * .26 - .008, -.066, i * .85, k * i * .26 + .008, -.062, 'grey', skip='t')
        for r in range(4):
            with b.at(rz=90 * r):
                b.box(-i * .95, i + .035, -.058, i * .95, i + .095, -.05, 'dgrey', skip='t')
                b.box(-i * .955, i + .085, -.075, i * .955, i + .1, -.05, body, .004, skip='t')


def ceil_bits(b, H, vents=(), speakers=(), sprinklers=(), cams=(), smoke=()):
    for x, y in speakers:
        b.cyl(x, y, H - .012, H, .11, 'white', False, 16)
        with b.at(x, y, H - .012, rx=180):
            b.cyl(0, 0, 0, .004, .095, 'lgrey', 'grey', 16)
    for x, y in sprinklers:
        with b.at(x, y, H, rx=180):
            b.cyl(0, 0, 0, .012, .035, 'chrome', n=8); b.cyl(0, 0, .012, .05, .008, 'brass', n=6); b.cyl(0, 0, .05, .056, .022, 'chrome', n=8)
    for x, y in smoke:
        with b.at(x, y, H, rx=180):
            b.cyl(0, 0, 0, .035, .06, 'white', n=12, r1=.045, bev=.008); b.cyl(0, 0, .035, .04, .006, 'ledred', n=6)
    for x, y in cams:
        with b.at(x, y, H, rx=180):
            b.cyl(0, 0, 0, .04, .07, 'white', n=12, bev=.006); b.ball(0, 0, .04, .05, 'ink', 10, 4, a0=0, a1=90)
    for x, y in vents:
        with b.at(x, y, H):
            b.box(-.2, -.2, -.012, .2, .2, 0, 'white', .005, skip='t')
            for k in range(-3, 4):
                b.box(-.16, k * .045 - .009, -.018, .16, k * .045 + .009, -.012, 'mgrey', skip='t')


def track_spots(b, x0, x1, y, H, n, aim=30, rz=0, body='white', lamp='!bulb', cx=0, cy=0, drop=.16):
    """轨道射灯。沿 X 方向一根轨道，n 个灯头朝 -Y 偏 aim 度。"""
    with b.at(cx, cy, 0, rz=rz):
        b.box(x0, y - .018, H - .03, x1, y + .018, H, body, .004, skip='t')
        for i in range(n):
            x = x0 + (x1 - x0) * (i + .5) / n
            b.cyl(x, y, H - drop, H - .03, .008, body, False, 6)
            with b.at(x, y, H - drop, rx=180 - aim):
                b.lathe([(.022, -.07), (.04, -.05), (.045, .06)], body, 10)
                b.lathe([(.045, .06), (.036, .05), (0, .05)], None, 10, skins=[body, lamp])


def hang_sign(b, x, y, z, w, h, front, back=None, H=3.3, rz=0, frame='white', th=.045, bev=.012, rope='steel'):
    """从天花板垂下来的双面牌，z 是牌子中心高。"""
    with b.at(x, y, 0, rz=rz):
        b.box(-w / 2, -th / 2, z - h / 2, w / 2, th / 2, z + h / 2, frame, bev)
        b.sheet(-w / 2 + bev, z - h / 2 + bev, w / 2 - bev, z + h / 2 - bev, -th / 2 - .002, front)
        with b.at(rz=180):
            b.sheet(-w / 2 + bev, z - h / 2 + bev, w / 2 - bev, z + h / 2 - bev, -th / 2 - .002, back or front)
        for s in (-1, 1):
            b.cyl(s * w * .38, 0, z + h / 2, H, .006, rope, False, 5)


def exit_sign(b, x, y, z, region, rz=0):
    with b.at(x, y, z, rz=rz):
        b.box(-.19, -.03, -.07, .19, .03, .07, 'white', .008)
        b.sheet(-.18, -.06, .18, .06, -.032, region)


# ================================================================ 家具
def price_rail(b, x0, x1, y, z, tag='@tags', per=1.0, h=.032, body='white'):
    """层板前沿的价签条，朝 -Y。"""
    b.box(x0, y - .008, z - h, x1, y, z + .004, body, skip='nb' if z < 1.25 else 'n')          # 高过视线的要封底
    n = max(1, round((x1 - x0) / per))
    for i in range(n):
        b.sheet(x0 + (x1 - x0) * i / n, z - h + .002, x0 + (x1 - x0) * (i + 1) / n, z, y - .0105, tag)


def gondola(b, L, levels, depth=.43, H=1.42, body='white', trim='green', tag='@tags', base='dgrey', sign=None, side=None, sides=(-1, 1)):
    """中岛货架，长边沿 X，中心在原点；levels 是层板上表面高度。"""
    front = depth if 1 in sides else .03
    b.box(-L / 2 + .03, -depth + .03, 0, L / 2 - .03, front - .03, .09, base, skip='bt')
    b.box(-L / 2, -.018, .09, L / 2, .018, H, body, skip='b')
    for s in (-1, 1):
        pts = b.rrect(-depth - .01, 0, (depth if 1 in sides else .02) + .01, H, .05, 3)
        poly_x(b, s * L / 2 - (.03 if s < 0 else 0), .03, pts, body, side or body, side or body, bev=0, smooth=40)
        b.box(s * L / 2 + (0 if s > 0 else -.004) + (-.03 if s < 0 else .03), -depth - .01, .09, s * L / 2 + (.004 if s > 0 else 0) + (-.03 if s < 0 else .03), (depth if 1 in sides else .02) + .01, .13, trim)
    for s in sides:
        with b.at(rz=0 if s < 0 else 180):
            for i, z in enumerate(levels):
                d = depth - (0 if i == 0 else .05 + .02 * i)
                b.box(-L / 2, -d, z - .022, L / 2, -.018, z, body, skip='nwe' + ('b' if i == 0 else ''))
                price_rail(b, -L / 2, L / 2, -d, z, tag)
    if sign:
        b.box(-L / 2, -.03, H - .002, L / 2, .03, H + .14, trim, .008, skip='b')
        b.sheet(-L / 2 + .02, H + .01, L / 2 - .02, H + .13, -.0325, sign)
        with b.at(rz=180):
            b.sheet(-L / 2 + .02, H + .01, L / 2 - .02, H + .13, -.0325, sign)


def register(b, screen='@pos', cust='@pos_c', body='white', dark='ink', rz=0, x=0, y=0, z=0):
    """收银机：顾客在 -Y，店员在 +Y。"""
    with b.at(x, y, z, rz=rz):
        b.rbox(-.19, -.15, 0, .19, .19, .085, .02, body, bev=.008, seg=2)
        b.box(-.15, .186, .02, .15, .194, .068, 'lgrey', .003, skip='s'); b.cyl(0, .2, .035, .05, .01, 'steel', n=6)
        b.box(-.035, -.02, .085, .035, .03, .2, dark, .006, skip='b')
        with b.at(0, .02, .3, rx=-18):
            b.box(-.18, -.015, -.12, .18, .018, .12, dark, .01)
            with b.at(rz=180):
                b.sheet(-.168, -.108, .168, .108, -.0195, screen)
            b.box(-.06, -.021, -.05, .06, -.015, .05, 'slate', .003, skip='n', south='@logo' if 'logo' in b.regions else 'slate')
        with b.at(.06, -.09, .15, rx=-22):
            b.box(-.09, -.012, -.05, .09, .012, .06, dark, .008); b.sheet(-.08, -.04, .08, .05, -.0135, cust)
        b.cyl(.06, -.08, .085, .12, .012, dark, False, 6)
        b.rbox(.22, -.1, 0, .36, .12, .13, .015, 'lgrey', bev=.01, seg=2); b.box(.25, -.03, .128, .33, -.02, .134, 'ink')
        b.box(.255, -.06, .131, .325, -.026, .2, 'paper', south='@receipt' if 'receipt' in b.regions else 'paper')
        b.cyl(-.27, .02, 0, .02, .045, dark, n=8); b.cyl(-.27, .02, .02, .12, .012, dark, False, 6)
        with b.at(-.27, .02, .14, rx=30):
            b.box(-.025, -.06, -.02, .025, .07, .025, dark, .01); b.box(-.02, -.063, -.012, .02, -.06, .017, 'ledred')


def card_reader(b, x, y, z, rz=0, scr='sky'):
    with b.at(x, y, z, rz=rz):
        with b.at(rx=-25):
            b.box(-.04, -.07, .01, .04, .07, .035, 'ink', .008); b.box(-.032, 0, .035, .032, .06, .037, scr)
            for i in range(3):
                for j in range(3):
                    b.box(-.028 + i * .021, -.058 + j * .018, .035, -.014 + i * .021, -.046 + j * .018, .038, 'lgrey', skip='b')


def stool(b, x, y, h=.68, r=.17, seat='green', leg='chrome', foot=True, z=0, back=False, n=14):
    with b.at(x, y, z):
        b.lathe([(.2, 0), (.2, .012), (.05, .035), (.028, .06), (.028, h - .07)], leg, n)
        b.lathe([(.024, h - .082), (r * .55, h - .08), (r * .95, h - .055), (r, h - .03), (r * .97, h - .008), (r * .8, h), (0, h + .004)], seat, n, hard=70)
        if foot:
            with b.at(z=h * .36):
                b.torus(.13, .009, leg, 14, 5)
                for a in (0, 120, 240):
                    b.tube([(0, 0, 0), (.13 * math.cos(math.radians(a)), .13 * math.sin(math.radians(a)), 0)], .006, leg, 4, caps=False)


def leaf(b, L, w, bend, skin, g0=.2, g1=1., n=3):
    """一片叶子：从原点向 +Y 长出，先抬后垂 bend，中脉下凹。双面。"""
    P = []
    for i in range(n + 1):
        t = i / n
        ww = 0 if i == n else w * max(.10, math.sin(math.pi * t ** .80) ** .75)
        y, z = L * t * (1 - .15 * bend * t), L * (.75 * t * (1 - t) - bend * t * t * .55)
        q = ww * (.22 - .10 * t)
        P.append([(-ww / 2, y, z + q), (0, y, z), (ww / 2, y, z + q)])
    b.grid(P, skin, double=.002, g=lambda p: min(1, g0 + (g1 - g0) * math.hypot(p.x, p.y) / L), t=lambda i, j: .3 + .7 * i if j != .5 else .15 + .5 * i)


def plant(b, x, y, z=0, h=.9, pot='white', ph=.3, pr=.16, leaves=12, skins=('leaf', 'leafd', 'leafl'), kind='broad', soil='choco', stems=True):
    rng = b.rng
    with b.at(x, y, z):
        b.lathe([(pr * .72, 0), (pr, ph * .9), (pr * 1.06, ph * .92), (pr * 1.06, ph), (pr * .92, ph), (pr * .9, ph * .88), (0, ph * .88)], None, 14, skins=[pot] * 5 + [soil])
        n, big = leaves, h > .8
        if kind == 'broad' and stems: b.tube([(0, 0, ph * .85), (pr * .08, pr * .05, (ph + h) / 2), (0, 0, ph + (h - ph) * .86)], .014 if big else .006, 'walnutl' if big else 'leafd', 6, caps=False, r1=.007 if big else .004)
        for i in range(n):
            a = i * 137.5 + rng.uniform(-12, 12)
            t = i / n
            if kind == 'broad':
                zz = ph + (h - ph) * (.06 + .80 * t)
                L = (h - ph) * (.54 - .26 * t) * rng.uniform(.88, 1.12)
                with b.at(0, 0, zz, rz=a, rx=14 + 62 * t ** 1.2): leaf(b, L, L * (.54 - .12 * t), .80 - .62 * t, skins[2] if t > .78 else skins[i % 2], n=5 if big else 3)
            else:  # 剑叶
                L = (h - ph) * rng.uniform(.75, 1.05)
                with b.at(rng.uniform(-.3, .3) * pr, rng.uniform(-.3, .3) * pr, ph * .86, rz=a, rx=62 + 18 * rng.random()):
                    leaf(b, L, L * .13, .35, skins[i % len(skins)], n=4)


def clock(b, x, y, z, r, face, rim='white', rz=0, hands=None, dark='ink'):
    """挂钟，朝 -Y；hands=(前缀) 时把指针做成可转的 A_ 对象。返回轴心。"""
    with b.at(x, y, z, rz=rz, rx=90):
        b.lathe([(r, 0), (r, .03), (r * .97, .042), (r * .9, .042), (r * .89, .03)], rim, 24)
        b.face([(p[0], p[1], .03) for p in b.ngon(0, 0, r * .9, 24)], face, uv=[(.5 + p[0] / 2, .5 + p[1] / 2) for p in b.ngon(0, 0, 1, 24)])


def hand(b, L, w, skin='ink', tail=.2):
    """指针，朝上（+Z），朝 -Y 的面可见。"""
    b.box(-w / 2, -.004, -L * tail, w / 2, 0, L, skin, skip='n')


def frame(b, x, z, w, h, y, region, fr='white', th=.025, m=.03, rz=0, X=0, Y=0, mat=None):
    """贴墙的画框，画面朝 -Y，墙面在 y。"""
    b.box(x - w / 2, y - th, z - h / 2, x + w / 2, y, z + h / 2, fr, min(.008, th * .3), skip='n')
    if mat:
        b.sheet(x - w / 2 + m * .6, z - h / 2 + m * .6, x + w / 2 - m * .6, z + h / 2 - m * .6, y - th - .0015, mat)
        m *= 2.2
    b.sheet(x - w / 2 + m, z - h / 2 + m, x + w / 2 - m, z + h / 2 - m, y - th - .003, region)


def stanchion(b, x, y, h=.92, body='brass', base=None):
    with b.at(x, y):
        b.lathe([(.14, 0), (.14, .018), (.03, .04), (.018, .06), (.018, h - .05), (.03, h - .045), (.03, h - .02), (.018, h - .015)], base or body, 9)
        b.ball(0, 0, h + .01, .032, body, 8, 4)


def rope(b, p, q, sag=.16, r=.014, skin='wine', n=8):
    P = []
    for i in range(n + 1):
        t = i / n
        P.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t - sag * 4 * t * (1 - t)))
    b.tube(P, r, skin, 5, caps=False)


def basket(b, x, y, z, n=1, w=.44, d=.3, h=.24, skin='green', rz=0, grip='ink'):
    """购物篮，可摞；只做外壳、口沿、内壁和提手。"""
    with b.at(x, y, z, rz=rz):
        for i in range(n):
            zz = i * .055
            t = .82
            o = [(-w / 2 * t, -d / 2 * t), (w / 2 * t, -d / 2 * t), (w / 2 * t, d / 2 * t), (-w / 2 * t, d / 2 * t)]
            u = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
            if i == 0:
                b.face([(*p, 0) for p in o[::-1]], skin, t=(0,) * 4)
            lo = h - .06 if i else 0
            f = lambda p, q, k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
            for j in range(4):
                p, q, r, s = o[j], o[(j + 1) % 4], u[(j + 1) % 4], u[j]
                k = lo / h
                b.face(((*f(p, s, k), zz + lo), (*f(q, r, k), zz + lo), (*r, zz + h), (*s, zz + h)), skin, t=(.1, .1, .9, .9))
            b.box(-w / 2 - .012, -d / 2 - .012, zz + h - .02, w / 2 + .012, d / 2 + .012, zz + h, skin, .006, skip='tb')
            e = [(p[0] + math.copysign(.012, p[0]), p[1] + math.copysign(.012, p[1])) for p in u]
            v = u if i == n - 1 else [f(p, q, (h - .058) / h) for p, q in zip(o, u)]          # 摞着的口沿接到上一只的外壁
            for j in range(4): b.face(((*e[j], zz + h), (*e[(j + 1) % 4], zz + h), (*v[(j + 1) % 4], zz + h), (*v[j], zz + h)), skin, hl=True)
            if i == n - 1:
                iw = [(p[0] * .96, p[1] * .94) for p in u]
                io = [(p[0] * .96, p[1] * .94) for p in o]
                for j in range(4):
                    b.face(((*iw[j], zz + h), (*iw[(j + 1) % 4], zz + h), (*io[(j + 1) % 4], zz + .02), (*io[j], zz + .02)), skin, t=(.7, .7, .05, .05))
                    b.face(((*u[j], zz + h), (*u[(j + 1) % 4], zz + h), (*iw[(j + 1) % 4], zz + h), (*iw[j], zz + h)), skin, hl=True)
                b.face([(*p, zz + .02) for p in io], skin, t=(.1,) * 4)
                for s in (-1, 1):
                    b.tube([(-w * .36, s * d * .47, zz + h - .01), (-w * .34, s * d * .5, zz + h + .06), (w * .34, s * d * .5, zz + h + .06), (w * .36, s * d * .47, zz + h - .01)], .008, grip, 5, caps=False)


# ================================================================ 商品
def can(b, label, r=.033, h=.122, n=7, lid='steel', a=0, arc=360):
    a0 = 270 - arc / 2
    b.lathe([(r, 0), (r, h - .012), (r * .82, h), (0, h)], None, n, a0, a0 + arc, skins=[label, 'steel', lid])


def bottle(b, label, liq, cap='white', r=.034, h=.212, n=7, arc=360, low=.24, hi=.6):
    a0 = 270 - arc / 2
    b.lathe([(r * .94, 0), (r, h * low), (r, h * hi), (r * .42, h * .86), (r * .45, h * .87), (r * .45, h), (0, h)], None, n, a0, a0 + arc, skins=[liq, label, liq, None, cap, cap])


def carton(b, front, side, w=.07, d=.07, h=.2, gable=True, top=None):
    hh = h * .78 if gable else h
    b.box(-w / 2, -d / 2, 0, w / 2, d / 2, hh, side, skip='nb' + ('t' if gable else ''), south=b.sub(front, 0, 0, 1, .78) if gable else front, top=top)
    if gable:
        t = top or side
        b.face(((-w / 2, -d / 2, hh), (w / 2, -d / 2, hh), (w / 2, 0, h * .95), (-w / 2, 0, h * .95)), b.sub(front, 0, .78, 1, 1))
        b.face(((w / 2, -d / 2, hh), (w / 2, d / 2, hh), (w / 2, 0, h * .95)), side, t=(.2, .2, .9)); b.face(((-w / 2, d / 2, hh), (-w / 2, -d / 2, hh), (-w / 2, 0, h * .95)), side, t=(.2, .2, .9))
        b.box(-w / 2, -.004, h * .94, w / 2, .004, h, t, skip='b')


def boxp(b, front, side, w, d, h, top=None, east=None):
    b.box(-w / 2, -d / 2, 0, w / 2, d / 2, h, side, skip='nb', south=front, top=top, east=east)


def bag(b, front, back, w=.17, h=.24, d=.07, nx=3, nz=4):
    """鼓鼓的包装袋，上下是压平的封口。"""
    P = []
    for i in range(nz + 1):
        t = i / nz
        q = math.sin(math.pi * t) ** .55
        ww = w * (1 - .07 * q)
        P.append([(-ww / 2 + ww * j / nx, -d / 2 * q * math.sin(math.pi * j / nx) ** .6 if 0 < j < nx else 0, h * t) for j in range(nx + 1)])
    b.grid(P, front)
    c = (0, d * .42, h * .5)
    q = [P[0][0], P[0][-1], P[nz // 2][-1], P[-1][-1], P[-1][0], P[nz // 2][0]]
    for i in range(6):
        b.face((q[(i + 1) % 6], q[i], c), back, t=(.5, .5, .3))


def cup(b, wrap, lid, r0=.038, r1=.048, h=.105, n=9):
    b.lathe([(r0, 0), (r1, h), (r1 * .95, h + .006), (0, h + .006)], None, n, skins=[wrap, 'white', lid], wrap='half')
    # 盖面贴图用俯视投影


def cup_lid(b, wrap, lid, r0=.038, r1=.048, h=.105, n=9):
    b.lathe([(r0, 0), (r1, h)], None, n, skins=[wrap])
    b.face([(p[0], p[1], h) for p in b.ngon(0, 0, r1, n)], lid, uv=[(.5 + p[0] / 2, .5 + p[1] / 2) for p in b.ngon(0, 0, 1, n)])


def onigiri(b, front, side='nori', w=.105, h=.095, d=.042):
    pts = [(-w / 2 + .012, 0), (w / 2 - .012, 0), (w / 2, .016), (.013, h), (-.013, h), (-w / 2, .016)]
    b.face([(x, -d / 2, z) for x, z in pts], front, uv=[(.5 + x / w, z / h) for x, z in pts])
    for i in range(1, 6):
        p, q = pts[i], pts[(i + 1) % 6]
        b.face(((p[0], -d / 2, p[1]), (p[0], d / 2, p[1]), (q[0], d / 2, q[1]), (q[0], -d / 2, q[1])), side if i in (0,) else 'rice', t=(.4, .4, .9, .9))


def sandwich(b, front, w=.15, d=.08, h=.078, top='rice'):
    f = [(-w / 2, -d / 2), (w / 2, -d / 2), (.012, d / 2), (-.012, d / 2)]
    b.face(((*f[0], 0), (*f[1], 0), (*f[1], h), (*f[0], h)), front)
    b.face(((*f[1], 0), (*f[2], 0), (*f[2], h), (*f[1], h)), 'tofu', t=(0, 0, 1, 1)); b.face(((*f[3], 0), (*f[0], 0), (*f[0], h), (*f[3], h)), 'tofu', t=(0, 0, 1, 1))
    b.face([(*p, h) for p in f], top, t=(1,) * 4)


def bento(b, top, tray='ink', w=.2, d=.15, h=.045, lift=0):
    w2, d2 = w * .9, d * .88
    lo = [(-w2 / 2, -d2 / 2), (w2 / 2, -d2 / 2), (w2 / 2, d2 / 2), (-w2 / 2, d2 / 2)]
    hi = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    for i in (0, 1, 3):
        j = (i + 1) % 4
        b.face(((*lo[i], 0), (*lo[j], 0), (*hi[j], h), (*hi[i], h)), tray, t=(0, 0, .8, .8))
    b.face([(*p, h) for p in hi], top)


def magazine(b, cover, w=.19, h=.25, th=.008, side='paper'):
    b.box(-w / 2, -th / 2, 0, w / 2, th / 2, h, side, skip='nb', south=cover)


def jar(b, body, lid, r=.04, h=.11, n=10, label=None):
    if label:
        b.lathe([(r, 0), (r, h * .2), (r, h * .68), (r * .9, h * .8), (r * .92, h * .8), (r * .92, h), (0, h)], None, n, skins=[body, label, body, None, lid, lid])
    else:
        b.lathe([(r, 0), (r, h * .7), (r * .9, h * .8), (r * .94, h * .8), (r * .94, h), (0, h)], None, n, skins=[body, body, None, lid, lid])


def fill(b, x0, x1, y, z, items, gap=.006, jit=.004, reps=(2, 4), rot=2., start=None, dz=0.):
    """把商品沿层板排开：items = [(宽, 函数)]，每种连排几个，像真的货架。"""
    rng = b.rng
    x = x0
    i = rng.randrange(len(items)) if start is None else start
    miss = 0
    while miss < len(items):
        w, fn = items[i % len(items)]
        put = 0
        for _ in range(rng.randint(*reps)):
            if x + w > x1 + 1e-6:
                break
            with b.at(x + w / 2, y + rng.uniform(-jit, jit), z, rz=rng.uniform(-rot, rot)):
                fn(b)
            x += w + gap
            put += 1
        miss = 0 if put else miss + 1
        i += 1


def spread(n, a, c):
    return [a + (c - a) * (i + .5) / n for i in range(n)]


# ================================================================ 软装、灯具、第二批家具
def curtain(b, x0, x1, z0, z1, y, skin, n=6, amp=.05, sway=.8, tie=None, rod=None):
    """带褶的垂布，朝 -Y。tie=(束口中心 x, 束口高, 束口宽) 时在那里收拢。顶端不动，越往下 G 越大。"""
    ts = [0, .5, 1]
    if tie:
        q = (tie[1] - z0) / (z1 - z0)
        ts = [0, q * .5, q, q + (1 - q) * .22, q + (1 - q) * .55, 1]
    P = []
    for t in ts:
        a, c, k = x0, x1, amp * (1.2 - .5 * t)
        if tie:
            if t <= q:
                w = tie[2] * (1 + .9 * (1 - t / q))
                a, c = tie[0] - w / 2, tie[0] + w / 2
            else:
                s = ((t - q) / (1 - q)) ** .8
                a, c = tie[0] - tie[2] / 2 + (x0 - tie[0] + tie[2] / 2) * s, tie[0] + tie[2] / 2 + (x1 - tie[0] - tie[2] / 2) * s
        P.append([(a + (c - a) * j / (4 * n), y - k * (1 + math.sin(math.pi / 2 * j)) * .5, z0 + (z1 - z0) * t) for j in range(4 * n + 1)])
    b.grid(P, skin, double=.002, g=lambda p: sway * max(0., z1 - p.z) / (z1 - z0))
    if tie:
        with b.at(tie[0], y - amp * .5, tie[1], s=(1, (amp * .7 + .03) / (tie[2] * .55), 1)):
            b.lathe([(tie[2] * .52, -.025), (tie[2] * .55, 0), (tie[2] * .52, .025)], tie[3] if len(tie) > 3 else skin, 10)
    if rod:
        b.tube([(x0 - .06, y - amp * .4, z1 + .02), (x1 + .06, y - amp * .4, z1 + .02)], .014, rod, 6)


def bunting(b, p, q, n, skins, size=.17, sag=.25, cord='white', regions=None):
    """拉旗：一根下垂的绳子挂三角旗，旗尖随风。"""
    d = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized()
    o = Vector((-d.y, d.x, 0)) * .001
    pt = lambda t: Vector((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t - sag * 4 * t * (1 - t)))
    b.tube([pt(i / (2 * n)) for i in range(2 * n + 1)], .006, cord, 3, caps=False, g=.25)
    for i in range(n):
        a, c = pt((i + .12) / n), pt((i + .88) / n)
        m = (a + c) / 2 - Vector((0, 0, size))
        s = skins[i % len(skins)]
        b.face((m - o, c - o, a - o), s, t=(.2, .9, .9), g=[1., .25, .25]); b.face((m + o, a + o, c + o), s, t=(.2, .9, .9), g=[1., .25, .25])


def pendant(b, x, y, z, H, r, kind='dome', shade='white', cord='ink', cap='brass', lamp='!warmglow', n=16):
    """吊灯，z 是灯口高度（globe 是球心）。"""
    with b.at(x, y, 0):
        if kind == 'globe':
            b.ball(0, 0, z, r, lamp, n, 7, a1=72)
            with b.at(z=z + r * .9):
                b.lathe([(r * .36, 0), (r * .36, .03), (r * .16, .07), (.012, .09)], cap, 9)
            top = z + r * .9 + .08
        elif kind == 'dome':
            with b.at(z=z):
                b.lathe([(0, r * .72), (r * .4, r * .68), (r * .8, r * .42), (r * .95, 0), (r, 0), (r * .985, r * .06), (r * .84, r * .48), (r * .44, r * .78), (.022, r * .84), (.022, r * .84 + .05), (0, r * .84 + .05)], None, n, skins=['warmglow'] * 3 + [shade] * 5 + [cap] * 2, hard=60)
            b.ball(0, 0, z + r * .22, r * .26, lamp, 8, 5); b.cyl(0, 0, z + r * .44, z + r * .72, r * .11, cap, False, 5)
            top = z + r * .84 + .05
        elif kind == 'cone':
            with b.at(z=z):
                b.lathe([(r * .16, r * 1.0), (r * .94, .01), (r, 0), (r * .2, r * 1.06), (.02, r * 1.1), (0, r * 1.1)], None, n, skins=['warmglow', shade, shade, cap, cap])
            b.ball(0, 0, z + r * .3, r * .24, lamp, 10, 6); b.cyl(0, 0, z + r * .5, z + r * 1.05, r * .1, cap, False, 6)
            top = z + r * 1.1
        elif kind == 'drum':
            with b.at(z=z):
                b.lathe([(r * .94, r * .9), (r * .97, 0), (r, 0), (r, r * .9), (r * .94, r * .9)], None, n, skins=[lamp, shade, shade, shade])
                b.face([(p[0], p[1], r * .12) for p in b.ngon(0, 0, r * .95, n)][::-1], lamp)
            for a in (0, 120, 240):
                b.tube([(r * .95 * math.cos(math.radians(a)), r * .95 * math.sin(math.radians(a)), z + r * .88), (0, 0, z + r * 1.5)], .004, cord, 3, caps=False)
            top = z + r * 1.5
        b.cyl(0, 0, top, H, .006, cord, False, 5)
        with b.at(z=H, rx=180):
            b.cyl(0, 0, 0, .03, .05, cap, n=10, bev=.006)


def rtable(b, x, y, r, h, top='oak', leg='white', th=.035, n=20, base=.55):
    with b.at(x, y):
        b.cyl(0, 0, h - th, h, r, top, top, n, bev=.008, bottom=True); b.cyl(0, 0, .03, h - th, .032, leg, False, 10)
        b.lathe([(r * base, 0), (r * base, .014), (.05, .036), (.032, .05)], leg, n)


def tapered_legs(b, x0, y0, x1, y1, z, skin, r=.022, splay=.05):
    for sx, sy, x, y in ((-1, -1, x0, y0), (1, -1, x1, y0), (1, 1, x1, y1), (-1, 1, x0, y1)):
        b.tube([(x + sx * splay, y + sy * splay, 0), (x, y, z)], r * .7, skin, 7, r1=r * 1.15)


def armchair(b, x, y, rz, fab, leg='walnut', pillow=None, w=.80, d=.80, sh=.42, bh=.95, z=0, piping=None):
    """单人沙发，坐着朝 -Y。"""
    with b.at(x, y, z, rz=rz):
        tapered_legs(b, -w / 2 + .12, -d / 2 + .12, w / 2 - .12, d / 2 - .12, .15, leg)
        b.rbox(-w / 2 + .02, -d / 2 + .03, .14, w / 2 - .02, d / 2 - .02, .29, .1, fab, bev=.012)
        b.rbox(-w / 2 + .135, -d / 2 - .01, .29, w / 2 - .135, d / 2 - .2, sh + .015, .06, fab, bev=.035)
        with b.at(0, d / 2 - .1, .28, rx=-9):
            poly_y(b, -.1, .17, b.rrect(-w / 2 + .03, 0, w / 2 - .03, bh - .28, .15, 4), fab, fab, fab, bev=.03, smooth=50)
        for s in (-1, 1):
            with b.at(s * (w / 2 - .07), 0, 0):
                poly_y(b, -d / 2 + .02, d - .16, b.rrect(-.075, .2, .075, .62, .07, 4), fab, piping or fab, fab, bev=.012, smooth=60)
        if pillow:
            with b.at(.02, d / 2 - .27, sh + .02, rx=-20, rz=6):
                cushion(b, .4, .34, .13, pillow)


def cushion(b, w, h, d, skin, back=None, n=4):
    """立着的抱枕：中间鼓、四角收，朝 -Y，底边在 z=0。"""
    for s, sk in ((-1, skin), (1, back or skin)):
        P = []
        for i in range(n + 1):
            v = -1 + 2 * i / n
            P.append([((-1 + 2 * j / n) * w / 2 * (1 - .08 * (1 - abs(v)) * abs(-1 + 2 * j / n)), s * d / 2 * ((1 - v * v) * (1 - (-1 + 2 * j / n) ** 2)) ** .5, h / 2 + v * h / 2 * (1 - .08 * (1 - abs(-1 + 2 * j / n)) * abs(v))) for j in range(n + 1)])
        b.grid(P, sk, flip=s > 0, pinch=True)


def arc_solid(b, prof, skin, n, a0, a1, skins=None, cap=None, hard=40):
    """把 (r, z) 闭合截面沿圆弧扫一段并封口；截面从外侧下方开始往上、再往里绕一圈。"""
    b.lathe(prof + [prof[0]], skin, n, a0, a1, skins=skins, closed=True, hard=hard)
    zs = [p[1] for p in prof]
    zr = max(max(zs) - min(zs), 1e-6)
    for a, rev in ((a0, 1), (a1, -1)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        b.face([(r * c, r * s, z) for r, z in prof][::rev], cap or skin, t=[(z - min(zs)) / zr for _, z in prof][::rev], convex=False)


def rug(b, cx, cy, w, d, region, h=.012, edge='cream', r=.02, n=28):
    """方地毯；w 只给一个直径且 d=None 时是圆的。"""
    with b.at(cx, cy):
        if d is None:
            pts = b.ngon(0, 0, w / 2, n)
            b.prism(pts, .001, h, edge, region, smooth=50)
        else:
            b.box(-w / 2, -d / 2, .001, w / 2, d / 2, h, edge, .005, skip='b', top=region)


def rose(b, x, y, z, r, skin='snow', core='pinkl', leaf_='leafd', stem=0.):
    with b.at(x, y, z):
        if stem:
            b.tube([(0, 0, -stem), (0, 0, 0)], .0045, leaf_, 4, caps=False)
        for i, (k, h, tw) in enumerate(((1., .46, 0), (.70, .74, 30))):
            b.lathe([(r * .16, -r * .1), (r * k * .92, r * h * .55), (r * k, r * h), (r * k * .60, r * h * .72)], skin, 6, rot=tw, hard=60)
        b.ball(0, 0, r * .56, r * .32, core, 5, 3)


def vase(b, x, y, z, prof, skin, n=14):
    with b.at(x, y, z):
        b.lathe(prof, skin, n, hard=50)


def tent(b, x, y, z, w, h, region, rz=0, tilt=16, back='white', under=False):
    """桌面立牌：稍微后仰的薄卡片，带底座；摆在玻璃层板上的要 under，从下面看得到。"""
    with b.at(x, y, z, rz=rz):
        b.box(-w * .3, -.012, 0, w * .3, .03, .008, back, skip='' if under else 'b')
        with b.at(0, 0, .006, rx=-tilt):
            b.box(-w / 2, 0, 0, w / 2, .006, h, back, skip='' if under else 'b', south=region, north=region)


def rim(b, o, q, z0, z1, skin):
    """两圈点数相同的轮廓之间的一圈边框，里外上下都封好；o 外圈、q 内圈，都逆时针。"""
    n = len(o)

    def nor(p):
        E = [(p[(i + 1) % n][1] - p[i][1], p[i][0] - p[(i + 1) % n][0]) for i in range(n)]; L = [math.hypot(*e) for e in E]; out = []
        for i in range(n):                                       # 长直边的端点就用直边的法线，转角才平均
            a, c = Vector((*E[i - 1], 0)).normalized(), Vector((*E[i], 0)).normalized()
            out.append(a if L[i - 1] > 3 * L[i] else c if L[i] > 3 * L[i - 1] else (a + c).normalized())
        return out
    A, B = nor(o), nor(q)
    for i in range(n):
        j = (i + 1) % n
        b.face(((*o[j], z0), (*o[i], z0), (*q[i], z0), (*q[j], z0)), skin, t=(.35,) * 4); b.face(((*o[i], z1), (*o[j], z1), (*q[j], z1), (*q[i], z1)), skin, t=(1,) * 4)
        b.face(((*o[i], z0), (*o[j], z0), (*o[j], z1), (*o[i], z1)), skin, t=(.5, .5, .9, .9), n=(A[i], A[j], A[j], A[i])); b.face(((*q[j], z0), (*q[i], z0), (*q[i], z1), (*q[j], z1)), skin, t=(.4, .4, .8, .8), n=(-B[j], -B[i], -B[i], -B[j]))


def arch_ring(b, r, w, d, skin, n=24, a0=0, a1=360, back=False):
    """圆环形边框，朝 -Y，中心在原点；w 环宽，d 厚；back 连背面也封上（两面都看得到时用）。"""
    with b.at(rx=90):
        b.lathe([(r + w, 0), (r + w, d * .7), (r + w * .8, d), (r + w * .2, d), (r, d * .7), (r, 0)] + [(r + w, 0)] * back, skin, n, a0, a1, hard=35)


def disc(b, x, z, r, y, skin, n=24, uv=True, k=1.):
    """朝 -Y 的圆片。"""
    p = b.ngon(0, 0, r, n)
    b.face([(x + a, y, z + c) for a, c in p], skin, uv=[(.5 + a / r / 2, .5 + c / r / 2) for a, c in p], k=k)


def smooth_rows(rows, zs):
    """截面表 [(z, a, b, …)] 用保形三次插值在 zs 处取值，曲面顺滑又不鼓包。"""
    n = len(rows); x = [r[0] for r in rows]; c = range(1, len(rows[0]))
    d = [[(rows[i + 1][k] - rows[i][k]) / (x[i + 1] - x[i]) for k in c] for i in range(n - 1)]
    m = [d[0]] + [[2 * p * q / (p + q) if p * q > 0 else 0. for p, q in zip(d[i - 1], d[i])] for i in range(1, n - 1)] + [d[-1]]
    out = []
    for z in zs:
        i = min(n - 2, max(0, sum(1 for v in x[1:] if z > v)))
        h = x[i + 1] - x[i]; t = min(1., max(0., (z - x[i]) / h)); u = 1 - t
        out.append((z,) + tuple(rows[i][k] * u * u * (1 + 2 * t) + rows[i + 1][k] * t * t * (3 - 2 * t) + h * t * u * (m[i][k - 1] * u - m[i + 1][k - 1] * t) for k in c))
    return out


def disc_up(b, x, y, z, r, skin, n=24, k=1.):
    """朝上的圆片。"""
    p = b.ngon(0, 0, r, n)
    b.face([(x + a, y + c, z) for a, c in p], skin, uv=[(.5 + a / r / 2, .5 + c / r / 2) for a, c in p], k=k)
