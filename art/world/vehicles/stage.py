# -*- coding: utf-8 -*-
"""预览用的布景：一条商店街、一座海边站台。只衬托车，不进游戏目录。

街沿 X 方向走，店面在 +Y 一侧，镜头基本从 -Y 一侧看过去；右侧通行，所以靠店面的半幅往 -X 开，靠公园的半幅往 +X 开。
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw

import atlas
import forge
from geo import Soup, arr, cyl, lathe, rbox, rrect, slab, strut, tube
from preview import flat, toon

X, Y, Z = arr([1, 0, 0]), arr([0, 1, 0]), arr([0, 0, 1])
KERB = .12          # 人行道比路面高
FRONT = 13.2        # 店面所在的 y

SIGNS = dict(bread=('镜原面包房', '#F79C4B', '#FFFFFF'), book=('小灯塔书店', '#3E77CE', '#FFFFFF'), flower=('花未眠花店', '#F09DB9', '#FFFFFF'),
             cafe=('潮汐咖啡', '#3B4B80', '#FFF3D6'), pen=('蓝鲸文具', '#6CA8E0', '#FFFFFF'), noodle=('三笠拉面', '#E6584F', '#FFFFFF'),
             toy=('星糖杂货', '#CDBEF1', '#5A4B8C'), rice=('饭团快送', '#3FBF7F', '#FFFFFF'), stop=('商店街口', '#FFFFFF', '#3B4B80'),
             name=('镜 原', '#FFFFFF', '#3B4B80'), way=('1 号站台　学园前方向', '#3B4B80', '#FFFFFF'), park=('P', '#3E77CE', '#FFFFFF'))


def ball(c, r, mat, n=10, sq=.88):
    a = np.linspace(-90, 90, max(4, n // 2 + 1)) * math.pi / 180
    p = [(max(0., math.cos(t)) if abs(abs(t) - math.pi / 2) > 1e-6 else 0., math.sin(t) * sq) for t in a]
    return lathe([(q[0] * r, q[1] * r) for q in p], n, mat, crease=180).move(*c)


class Set:
    def __init__(self, st, tmp):
        self.st, self.s, self.boards, self.rng = st, Soup(), [], np.random.default_rng(11)
        self.big = Soup()          # 墙、轨道这些长大件：三角面太大，不烘遮蔽
        W, H = 1024, 1024
        im = Image.new('RGB', (W, H), '#FFFFFF')
        d = ImageDraw.Draw(im)
        self.uv = {}
        for i, (n, (t, bg, fg)) in enumerate(SIGNS.items()):
            x, y, w, h = (i % 2) * 512, i // 2 * 128, 512, 128
            if n == 'park':
                w = 128
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=bg)
            size = 84
            while d.textlength(t, font=atlas.font(size)) > w - 40:
                size -= 2
            d.text((x + w / 2, y + h / 2 - 2), t, font=atlas.font(size), fill=fg, anchor='mm')
            self.uv[n] = ((x + 1) / W, 1 - (y + h - 1) / H, (x + w - 1) / W, 1 - (y + 1) / H)
        self.png = tmp / 'pv_signs.png'
        im.save(self.png)

    # ---- 平地
    def plate(self, pts, z, color, shade=None, kind='opaque', glow=0):
        me = bpy.data.meshes.new('plate')
        q = pts if len(pts) > 2 else [(pts[0][0], pts[0][1]), (pts[1][0], pts[0][1]), (pts[1][0], pts[1][1]), (pts[0][0], pts[1][1])]
        me.from_pydata([(*p, z) for p in q], [], [tuple(range(len(q)))])
        self.lay(me, color, shade, glow)

    def lay(self, me, color, shade=None, glow=0):
        k = 'PV_flat' + color
        if k not in self.st.mats:
            self.st.mats[k] = flat(k, color, shade, night=self.st.night, clay=self.st.clay, glow=glow)
        self.st.raw(me, self.st.mats[k])

    def quads(self, polys, z, color):
        """一批同色的平面四边形（车道线、斑马线、砖缝）。"""
        me = bpy.data.meshes.new('marks')
        me.from_pydata([(*p, z) for q in polys for p in q], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(polys))])
        self.lay(me, color)

    def board(self, name, c, w, h, a=X, b=Z):
        c, a, b = arr(c), arr(a) * w / 2, arr(b) * h / 2
        u0, v0, u1, v1 = self.uv[name]
        self.boards.append(([c - a - b, c + a - b, c + a + b, c - a + b], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]))

    def lamp(self, p, power, color='#FFE6B8', kind='POINT', shadow=False, size=.25, aim=None, cone=70):
        if not self.st.night:
            return
        l = bpy.data.lights.new('pv', kind)
        l.energy = power
        l.color = [(int(color[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
        l.shadow_soft_size = size
        l.use_shadow = shadow
        o = bpy.data.objects.new('pv', l)
        o.location = p
        if kind == 'SPOT':
            l.spot_size, l.spot_blend = math.radians(cone), .8
            o.rotation_euler = Vector(aim).to_track_quat('-Z', 'Y').to_euler()
        self.st.sc.collection.objects.link(o)

    # ---- 零件
    def tree(self, x, y, z=KERB, h=6.2, r=2.5, cols=('@pink', '@pink', '@pinkd'), n=17):
        g, s = self.rng, self.s
        a = g.random() * 6
        s += tube([(x, y, z), (x + .06, y, z + h * .20), (x - .08, y + .05, z + h * .40)], [.20, .145, .11], 9, '@brown')
        for i in range(4):
            t = a + i * math.tau / 4 + g.random() * .5
            s += strut((x - .03, y + .02, z + h * (.30 + .03 * i)), (x + r * .55 * math.cos(t), y + r * .55 * math.sin(t), z + h * (.56 + .05 * (i % 2))), .060, 6, '@brown')
        for i in range(n):
            t, u = a + i * 2.39996, (i + .5) / n
            q = r * .80 * math.sqrt(1 - (2 * u - 1) ** 2 * .82)
            c = (x + q * math.cos(t) * .92, y + q * math.sin(t) * .92, z + h * (.52 + .40 * u))
            s += ball(c, r * (.36 + .13 * g.random()), cols[2] if u < .16 else cols[i % 2], 18)

    def bush(self, x, y, z=KERB, r=.42, col='@green'):
        for i in range(4):
            t = i * 1.7 + x
            self.s += ball((x + r * .55 * math.cos(t), y + r * .4 * math.sin(t), z + r * .62), r * (.62 + .1 * (i % 3)), col, 9)

    def post(self, x, y, side=1, z=KERB, h=5.4):
        """路灯：弯头朝 side*Y。"""
        s = self.s
        s += lathe([(.13, 0), (.13, .10), (.075, .32), (.055, 2.4), (.045, h - .35)], 10, '@navy', crease=50).move(x, y, z)
        s += tube([(x, y, z + h - .40), (x, y + side * .10, z + h - .05), (x, y + side * .55, z + h + .08), (x, y + side * 1.05, z + h + .02)], .040, 8, '@navy')
        s += lathe([(0, -.02), (.20, .0), (.25, .05), (.17, .15), (0, .20)], 12, '@navy', mats=['M_light', '@navy', '@navy', '@navy'], crease=50).move(x, y + side * 1.15, z + h - .13)
        s += rbox(.50, .02, .78, 0, '@pink', 0).move(x + .33, y, z + 3.0) + rbox(.60, .03, .03, 0, '@navy', 0).move(x + .30, y, z + 3.42)
        self.lamp((x, y + side * 1.15, z + h - .30), 420, '#FFDFA8', 'SPOT', True, .3, (0, 0, -1), 150)

    def shop(self, x0, w, h, wall, acc, sign, seed, y=FRONT):
        """一栋店面：从 x0 起宽 w 高 h，正面朝 -Y。"""
        g, s = np.random.default_rng(seed), self.s
        xc, zf = x0 + w / 2, KERB

        def on(p, z, dep=.0):
            return (p, y - dep, z), X, Z
        self.big += rbox(w, 7, h, .04, wall, 1, skip='-z').move(xc, y + 3.5, h / 2)
        s += rbox(w + .06, .12, .46, .02, '@grey', 1, skip='-z +y').move(xc, y - .05, zf + .23)
        # 橱窗和门
        dr = 1 if seed % 2 else -1
        dw, ww = 1.05, w - 2.65
        xd, xw = xc + dr * (w / 2 - .85), xc - dr * .62
        self.big += slab(rrect(0, 0, ww, 1.96, .02), .02, 0, '%cream').at(*on(xw, zf + 1.46))
        q = xw - ww / 2 + .30
        while q < xw + ww / 2 - .25:
            a, b = .16 + .22 * g.random(), .18 + .75 * g.random() ** 1.6
            s += rbox(a, .07, b, .02, ['%pink', '%sky', '%lemon', '%green', '%orange', '%lav', '%red', '%white'][g.integers(8)], 1, skip='+y').move(q, y - .055, zf + .56 + b / 2)
            q += a + .10 + .16 * g.random()
        s += slab(rrect(0, 0, ww - .10, .05, 0), .09, 0, '%wood').at(*on(xw, zf + .53)) + slab(rrect(0, 0, ww - .10, .04, 0), .09, 0, '%wood').at(*on(xw, zf + 1.72))
        n = max(2, round(ww / 1.5))
        for i in range(n + 1):
            s += rbox(.07, .14, 2.04, .012, '@white', 1, skip='+y').move(xw - ww / 2 + ww * i / n, y - .07, zf + 1.46)
        for z in (.48, 2.46):
            s += rbox(ww + .12, .16, .08, .015, '@white', 1, skip='+y').move(xw, y - .08, zf + z)
        s += slab(rrect(0, 0, dw + .16, 2.30, .02), .10, .012, '@white', holes=[rrect(0, -.03, dw, 2.16, .02)]).at(*on(xd, zf + 1.15))
        s += slab(rrect(0, 0, dw, 2.16, .01), .035, .0, acc, holes=[rrect(0, .28, dw - .30, 1.25, .05)]).at(*on(xd, zf + 1.12))
        self.big += slab(rrect(0, 0, dw - .26, 1.30, .05), .015, 0, '%cream').at(*on(xd, zf + 1.40))
        s += rbox(.035, .06, .42, .010, '@steel', 1).move(xd - dr * .40, y - .075, zf + 1.05) + rbox(dw + .5, .42, .08, .02, '@steel2', 1, skip='+y').move(xd, y - .21, zf + .04)
        # 招牌、雨棚
        s += rbox(w - .70, .16, .74, .03, acc, 1, skip='+y').move(xc, y - .08, zf + 3.12)
        self.board(sign, (xc, y - .163, zf + 3.12), min(w - .90, 2.60), .62)
        m = int(round((w - .8) / .42))
        for i in range(m):
            a, c = (w - .8) / m, xc - (w - .8) / 2 + (w - .8) * (i + .5) / m
            col = '@white' if i % 2 else acc
            s += slab([(-a / 2, 0), (a / 2, 0), (a / 2, 1.02), (-a / 2, 1.02)], .025, 0, col, back=True).at((c, y - 1.02, zf + 2.40), X, (0, .955, .296))
            s += slab([(-a / 2, 0), (0, -.05), (a / 2, 0), (a / 2, .20), (-a / 2, .20)], .02, 0, col, back=True).at((c, y - 1.02, zf + 2.21), X, Z)
        # 楼上的窗、花箱、空调、雨水管
        k = int((h - 3.75) // 2.6)
        for f in range(max(1, k)):
            z = zf + 5.05 + f * 2.75
            nw = max(2, int(w // 2.3))
            for i in range(nw):
                p = xc + (i - (nw - 1) / 2) * w / (nw + .15)
                lit = g.random() < .55
                s += slab(rrect(0, 0, 1.44, 1.56, .03), .09, .014, '@white', holes=[rrect(-.335, 0, .58, 1.34, .02), rrect(.335, 0, .58, 1.34, .02)]).at(*on(p, z))
                self.big += slab(rrect(0, 0, 1.30, 1.40, .02), .02, 0, '%lemon' if lit else '%sky').at(*on(p, z))
                for d in (-1, 1):          # 窗帘
                    s += slab([(0, 0), (-d * .22, 0), (-d * .12, .62), (-d * .20, 1.30), (0, 1.30)], .035, 0, '%white' if lit else '@white').at((p + d * .62, y, z - .65), X, Z)
                s += rbox(1.62, .20, .07, .015, '@white', 1, skip='+y').move(p, y - .10, z - .82)
                if g.random() < .45:
                    s += rbox(1.20, .20, .20, .02, '@wood', 1, skip='+y').move(p, y - .12, z - .69)
                    for j in range(6):
                        s += ball((p - .48 + j * .19, y - .14, z - .54), .13, ['@green', '@pinkd', '@green', '@lemon'][(j + i) % 4], 7)
            s += rbox(w + .08, .10, .12, .02, '@white', 1, skip='+y').move(xc, y - .04, z - 1.36)
        s += rbox(.82, .36, .60, .03, '@white', 1, skip='+y').move(xc + dr * (w / 2 - .75), y - .20, h - .75) + cyl(.21, .02, 14, '@steel2', caps='t').rot('x', 90).move(xc + dr * (w / 2 - .85), y - .38, h - .75)
        s += tube([(x0 + .16, y - .09, zf), (x0 + .16, y - .09, h - .30)], .050, 8, '@steel2')
        s += rbox(w + .20, .34, .24, .04, '@white', 1, skip='+y').move(xc, y - .10, h - .06) + rbox(w + .06, 7.06, .16, .03, '@white', 1).move(xc, y + 3.5, h + .10)
        if g.random() < .6:
            s += cyl(.62, 1.10, 14, '@sky', .06, caps='t').move(x0 + 1.4, y + 2.4, h + .15)
        self.lamp((xw, y - 1.5, zf + 2.2), 95, '#FFD9A0')

    def done(self):
        """把攒下的零件变成网格：烘遮蔽、换预览材质。"""
        g = forge.gather(self.s.small() + self.big.small(False), (0, 1, 12.))
        none = BVHTree.FromPolygons([(0, 0, -99), (1, 0, -99), (0, 1, -99)], [(0, 1, 2)])
        forge.occlusion(g, forge.bvh([g]), none, rays=12, dist=.45)
        me = forge.to_mesh('PV_set', g)
        for i, m in enumerate(me.materials):
            me.materials[i] = self.st.material(m.name.split('.')[0])
        o = bpy.data.objects.new('PV_set', me)
        self.st.sc.collection.objects.link(o)
        made = [o]
        if self.boards:
            me = bpy.data.meshes.new('PV_board')
            me.from_pydata([p for b in self.boards for p in b[0]], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(self.boards))])
            me.uv_layers.new(name='UVMap').data.foreach_set('uv', arr([u for b in self.boards for u in b[1]]).astype(np.float32).ravel())
            made.append(self.st.raw(me, toon('PV_board', dict(kind='sign', color='#FFFFFF', shade='#B9B6DE', night=1.3), self.png, self.st.night, self.st.clay)))
        self.s, self.big, self.boards = Soup(), Soup(), []
        return made


def street(st, tmp):
    q = Set(st, tmp)
    L = 52
    # 路、停车湾、人行道、草地
    q.plate([(-L, -4), (L, 4)], 0, '#A8AFC6', '#7F84AC')
    q.plate([(-L, 4), (L, 9.7)], 0, '#B5BBD0', '#878CB4')
    q.plate([(-L, 9.7), (L, FRONT + .2)], KERB, '#F0E8DE', '#B3A8C4')
    q.plate([(-L, -7.6), (L, -4)], KERB, '#F0E8DE', '#B3A8C4')
    q.plate([(-L, -60), (L, -7.6)], KERB, '#B3DD98', '#7FA8A4')
    q.plate([(-L, -13.4), (L, -11.2)], KERB + .004, '#F3E6CF', '#B9A8BC')
    for y, g in ((9.7, -1), (-4, 1)):
        q.big += rbox(2 * L, .20, .15, .02, '@steel', 1, skip='-z').move(0, y - g * .08, .062)
    # 砖缝
    lines = [[(x, a), (x + .02, a), (x + .02, b), (x, b)] for x in np.arange(-L, L, .9) for a, b in ((9.85, FRONT), (-7.5, -4.2))]
    lines += [[(-L, y), (L, y), (L, y + .02), (-L, y + .02)] for y in (10.7, 11.6, 12.5, -5.2, -6.1, -7.0)]
    q.quads(lines, KERB + .003, '#D9CFCB')
    # 车道线：中间双黄线，两边白线，停车湾斜线，斑马线
    zb = (-22.5, -18.5)
    seg = [(-L, zb[0] - 1.2), (zb[1] + 1.2, L)]
    q.quads([[(a, y), (b, y), (b, y + .12), (a, y + .12)] for a, b in seg for y in (-.18, .06)], .004, '#FFD76A')
    white = [[(a, y), (b, y), (b, y + .12), (a, y + .12)] for a, b in seg for y in (-3.72, 3.86)]
    white += [[(zb[0], y), (zb[1], y), (zb[1], y + .48), (zb[0], y + .48)] for y in np.arange(-3.7, 3.6, .95)]
    white += [[(zb[1] + .7, .12), (zb[1] + 1.0, .12), (zb[1] + 1.0, 3.72), (zb[1] + .7, 3.72)], [(zb[0] - 1.0, -3.60), (zb[0] - .7, -3.60), (zb[0] - .7, -.18), (zb[0] - 1.0, -.18)]]
    t = math.tan(math.radians(28))
    for i in range(-9, 13):
        x = -14.6 + i * 3.05
        white.append([(x, 4.0), (x + .11, 4.0), (x + .11 + 5.6 * t, 9.6), (x + 5.6 * t, 9.6)])
    q.quads(white, .005, '#FBFCFF')
    # 店面
    row = [('@cream', '@orange', 'bread', 8.0, 7.4), ('@lav', '@navy', 'cafe', 6.6, 9.9), ('@white', '@blue', 'book', 7.6, 7.1), ('@ivory', '@pinkd', 'flower', 6.2, 9.6), ('@sky', '@skyd', 'pen', 7.4, 7.6),
           ('@cream', '@red', 'noodle', 6.4, 7.2), ('@pink', '@lav', 'toy', 7.0, 9.9), ('@white', '@green', 'rice', 6.6, 7.4)]
    x = -L
    for i in range(16):
        wall, acc, sign, w, h = row[(i + 5) % 8]
        if x > L - 4:
            break
        q.shop(x, w, h, wall, acc, sign, 20 + i)
        x += w + .02
    for x in (-33, -16.2, .4, 17.5, 34):
        q.post(x, 10.35, -1)
    for x in (-24.5, -8.6, 9.6, 26):
        q.tree(x, 11.0, h=5.4, r=1.9, n=15)
        q.s += rbox(1.3, 1.3, .10, .02, '@steel2', 1, skip='-z').move(x, 11.0, KERB + .03) + rbox(1.12, 1.12, .12, 0, '@wood2', 0, skip='-z').move(x, 11.0, KERB + .04)
    for x in (-14, -5, 4, 13):          # 对面路灯的光，灯杆在画面外
        q.lamp((x, -6.0, 6.0), 520, '#FFE2B4', 'SPOT', False, .3, (0, .75, -.66), 120)
    # 公园一侧：矮篱、樱花、长椅
    for x in np.arange(-38, 38, .95):
        if not (-20 < x < 4.6 or 12 < x < 17):
            q.bush(x, -8.05, r=.46)
    for x, y in ((-26, -10.0), (-17.4, -10.2), (5.6, -9.9), (18.5, -10.0), (30, -10.2), (-6.5, -17), (13, -18), (24, -17), (-20, -18), (2, -20)):
        q.tree(x, y, h=6.6, r=2.7)
    for x in (-24.5, 22.6):
        q.s += rbox(1.6, .44, .07, .02, '@wood', 1).move(x, -7.05, KERB + .45) + rbox(1.6, .06, .36, .02, '@wood', 1).move(x, -7.29, KERB + .72)
        for d in (-.62, .62):
            q.s += rbox(.08, .46, .42, .015, '@navy', 1, skip='-z').move(x + d, -7.07, KERB + .21)
    # 公交站牌单独成组，只在拍公交的那张里出现
    q.done()
    x, y = -1.9, -4.8
    q.s += cyl(.16, .06, 14, '@navy', .015).move(x, y, KERB + .03) + tube([(x, y, KERB), (x, y, 2.75)], .035, 8, '@navy') + cyl(.30, .05, 20, '@sky', .012).rot('x', 90).move(x, y, 2.62)
    q.s += rbox(.92, .05, .30, .02, '@white', 1).move(x, y, 2.10) + rbox(.62, .05, .80, .02, '@white', 1).move(x, y, 1.45)
    q.board('stop', (x, y - .0265, 2.10), .88, .24)
    for i in range(5):
        q.s += rbox(.46, .004, .035, 0, ['@sky', '@green', '@grey', '@grey', '@grey'][i], 0, skip='+y').move(x - .02, y - .027, 1.72 - i * .11)
    q.extra = q.done()
    return q


def platform(st, tmp):
    """海边站台：轨面 z=0，站台面 1.1 米，站台边离轨道中心 1.6 米，在车的左侧（+X）。"""
    q = Set(st, tmp)
    A, B, H, E = -34, 74, 1.1, 1.6
    q.plate([(-400, -500), (-9.5, 900)], -2.2, '#86C5EA', '#6E9FD6')
    q.quads([[(-9.7 - d, a), (-9.5 - d, a), (-9.5 - d, a + n), (-9.7 - d, a + n)] for d, a, n in [(6 + 3.1 * i ** 1.35, -30 + (i * 37) % 95, 14 + (i * 13) % 18) for i in range(22)]], -2.19, '#C9E8F8')
    q.plate([(-9.5, A - 60), (E, B + 260)], -.20, '#C9C3D2', '#968FB4')
    q.big += rbox(.5, B - A + 120, 2.3, .06, '@steel2', 1, skip='-z').move(-9.5, (A + B) / 2 + 20, -1.0)
    q.plate([(E, A - 60), (40, B + 260)], H - .004, '#EFE8E0', '#B4AAC6')
    # 轨道
    for xc in (0, -4):
        for g in (1, -1):
            q.big += rbox(.07, B - A + 90, .05, .012, '@steel', 1, skip='-z').move(xc + g * .7525, (A + B) / 2 + 30, -.025) + rbox(.030, B - A + 90, .12, 0, '@grey', 0, skip='-z +z').move(xc + g * .7525, (A + B) / 2 + 30, -.11)
        for y in np.arange(A, B, .62):
            q.s += rbox(2.30, .24, .10, .02, '@ivory', 1, skip='-z').move(xc, y, -.165)
    # 站台：侧墙、边石、盲道、砖缝
    q.big += rbox(.24, B - A + 90, 1.30, 0, '@steel2', 0, skip='-z +x +z').move(E + .22, (A + B) / 2 + 30, H - .80)
    q.big += rbox(.62, B - A + 90, .15, .025, '@white', 1).move(E + .31, (A + B) / 2 + 30, H - .060)
    q.quads([[(E + .64, A - 9), (E + .94, A - 9), (E + .94, B + 60), (E + .64, B + 60)]], H + .004, '#FFD35A')
    q.quads([[(E + .66, y), (E + .92, y), (E + .92, y + .02), (E + .66, y + .02)] for y in np.arange(A, B, .30)], H + .007, '#E8B23C')
    q.quads([[(E + .96, y), (9.6, y), (9.6, y + .02), (E + .96, y + .02)] for y in np.arange(A, B, 1.2)] + [[(x, A), (x + .02, A), (x + .02, B), (x, B)] for x in np.arange(3.7, 9.6, 1.2)], H + .003, '#D8CEC9')
    # 雨棚
    y0 = 3.0
    for y in np.arange(y0 + 1.0, B, 6.0):
        q.s += rbox(.20, .20, 3.7, .03, '@white', 1, skip='-z').move(5.9, y, H + 1.85) + rbox(.34, .34, .50, .03, '@skyd', 1, skip='-z').move(5.9, y, H + .25)
        for a, b in (((5.9, y, H + 3.0), (4.5, y, H + 3.95)), ((5.9, y, H + 3.0), (7.3, y, H + 3.95))):
            q.s += strut(a, b, .055, 8, '@white')
        q.s += rbox(6.4, .14, .22, .02, '@white', 1).move(5.9, y, H + 3.98)
        q.s += rbox(.13, 2.6, .07, 0, 'M_light', 0).move(4.4, y + 3.0, H + 3.72)
        q.lamp((4.4, y + 3.0, H + 3.4), 230, '#FFF0D0')
    q.big += rbox(6.9, B - y0, .14, .03, '@skyd', 1).move(5.9, (B + y0) / 2, H + 4.18) + rbox(7.1, .12, .34, .03, '@white', 1).move(5.9, y0 - .02, H + 4.16) + rbox(.12, B - y0, .34, .03, '@white', 1).move(2.42, (B + y0) / 2, H + 4.16)
    q.s += rbox(3.5, .16, .50, .03, '@navy', 1).move(5.2, y0 + 1.6, H + 3.18)
    q.board('way', (5.2, y0 + 1.517, H + 3.18), 3.3, .42)
    for x in (3.9, 6.5):
        q.s += rbox(.04, .04, .60, 0, '@navy', 0).move(x, y0 + 1.6, H + 3.65)
    # 站名牌、长椅、花箱、背后的墙
    x, y = 6.0, .4
    for d in (-1.05, 1.05):
        q.s += rbox(.09, .09, 2.25, .02, '@navy', 1, skip='-z').move(x + d, y, H + 1.12)
    q.s += rbox(2.30, .09, 1.02, .03, '@white', 1).move(x, y, H + 1.72) + rbox(2.24, .096, .17, 0, '@green', 0).move(x, y, H + 1.34)
    q.board('name', (x, y - .0465, H + 1.80), 2.10, .62)
    for y in (-1.4, 9.0, 21.0):
        q.s += rbox(.46, 1.7, .07, .02, '@skyd', 1).move(7.6, y, H + .45) + rbox(.07, 1.7, .40, .02, '@skyd', 1).move(7.86, y, H + .76)
        for d in (-.66, .66):
            q.s += rbox(.44, .08, .42, .015, '@white', 1, skip='-z').move(7.6, y + d, H + .21)
    q.big += rbox(.25, B - A, 1.05, .03, '@cream', 1, skip='-z').move(9.7, (A + B) / 2, H + .52) + rbox(.36, B - A, .10, .03, '@white', 1).move(9.7, (A + B) / 2, H + 1.10)
    for y in np.arange(A + 1, B, 2.4):
        q.s += rbox(.30, .22, 1.16, .02, '@white', 1, skip='-z').move(9.68, y, H + .58)
    for i, y in enumerate((-22, -13, -4.5, 5, 15, 26, 38, 50, 62)):
        q.tree(12.6 + (i % 3) * 1.2, y, z=H - .1, h=7.0, r=3.0)
    # 接触网
    for y in np.arange(-9.5, B + 30, 14.0):
        q.s += rbox(.20, .20, 7.2, .03, '@steel2', 1, skip='-z').move(-6.9, y, 3.4) + rbox(8.3, .13, .16, .02, '@steel2', 1).move(-2.8, y, 6.35)
        for xc in (0, -4):
            q.s += strut((xc + .9, y, 6.30), (xc, y, 5.02), .022, 6, '@grey') + cyl(.06, .22, 8, '@greend').move(xc + .9, y, 6.16)
    for xc in (0, -4):
        q.s += tube([(xc, y, 4.96) for y in (A, B + 60)], .010, 5, '@dgrey') + tube([(xc, y, 5.75 + .35 * (math.cos((y + 9.5) / 14 * math.tau) * .5 + .5)) for y in np.arange(A, B + 60, 2.0)], .009, 5, '@dgrey')
        for y in np.arange(A, B, 3.5):
            q.s += tube([(xc, y, 4.96), (xc, y, 5.75 + .35 * (math.cos((y + 9.5) / 14 * math.tau) * .5 + .5))], .004, 4, '@dgrey', caps=False)
    # 护栏、远处的岬角和小灯塔
    for y in np.arange(A - 20, B + 40, 2.0):
        q.s += rbox(.06, .06, .95, 0, '@white', 0, skip='-z').move(-9.45, y, .62)
    for z in (.62, 1.06):
        q.s += tube([(-9.45, A - 20, z), (-9.45, B + 40, z)], .030, 6, '@white')
    for x, y, r, h in ((-112, 190, 34, 9), (-150, 200, 44, 15), (-84, 215, 30, 6)):
        q.s += ball((x, y, -3), r, '@greend', 22, h / r)
    q.s += lathe([(3.0, 0), (2.1, 15), (2.7, 15.2), (2.7, 16.0), (1.5, 16.0), (1.5, 18.6), (2.0, 18.7), (0, 20.6)], 14, '@white', mats=['@white', '@red', '@red', '@red', 'M_light', '@red', '@red'], crease=40).move(-121, 178, 5.0)
    q.done()
    return q
