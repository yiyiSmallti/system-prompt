"""合影用的街角布景：镜原环线旁的一个路口。只进预览，不进游戏，也不算在道具产物里。

坐标是 Blender 的：x 向右、y 向里、z 向上。人行道面 z=0，车行道 z=-0.12。
小零件用 kit 搭（跟道具同一套颜色），大墙面、铺地、樱花用这里自己画的贴图。
"""

import math, random
import bpy
from mathutils import Vector
import kit
from paint import Canvas, lite, dark, mix

CURB = -2.6
EAST = 7.6
R = 1.7
ROAD = -0.12
SOUTH = -8.9  # 北侧路缘、东侧路缘、转角半径、路面、南侧路缘


# ---------------------------------------------------------------- 贴图
def _pave(c):
    """人行道砖 2.4 米一块：三种长短的浅色砖错缝。"""
    c.rect(0, 0, 1024, 1024, "#CFC6D8")
    rnd = random.Random(3)
    tint = ["#F0E9EC", "#E9E2EA", "#F4EEEF", "#E5DDE8", "#EDE6EE", "#F3DDE2"]
    for r in range(8):
        x = -64 * (r % 2) * 2
        while x < 1024:
            w = rnd.choice((128, 192, 256))
            w = min(w, 1024 + 0 - x) if x + w > 1024 - 100 else w
            c.rr(x + 2, r * 128 + 2, x + w - 2, r * 128 + 126, 5, tint[rnd.choices(range(6), (5, 5, 4, 4, 5, 1))[0]])
            x += w


def _tact(c):
    c.rect(0, 0, 256, 256, "#D9A73C")
    c.rr(3, 3, 253, 253, 6, "#F3CC58")
    for i in range(4):
        x = 32 + 64 * i
        c.rr(18, x - 11, 238, x + 15, 13, "#DDB045")
        c.rr(18, x - 14, 238, x + 11, 12, "#FBE291")


def _road(c):
    c.rect(0, 0, 1024, 1024, "#8D95B4")
    c.wash(0.035, 6)


def _curb(c):
    c.rect(0, 0, 256, 64, "#E9E7F0")
    c.rect(0, 0, 4, 64, "#B9B4CC")


def _tiles(base, grout, seed):
    def f(c):
        c.rect(0, 0, 512, 384, grout)
        rnd = random.Random(seed)
        for r in range(6):
            for i in range(-1, 5):
                x = i * 128 + (64 if r % 2 else 0)
                c.rr(x + 3, r * 64 + 3, x + 125, r * 64 + 61, 4, mix(base, rnd.choice(("#FFFFFF", "#5A4F8C")), rnd.uniform(0, 0.10)))

    return f


def _wall(base, line):
    """2.4 米见方的抹灰墙，几道浅缝。"""

    def f(c):
        c.rect(0, 0, 512, 512, base)
        c.wash(0.018, 4)
        for z in (0, 256):
            c.rect(0, z, 512, z + 3, line)
        c.rect(0, 0, 3, 256, line)
        c.rect(256, 256, 259, 512, line)

    return f


def _wins(night):
    def pane(c, x, y, kind):
        q = 512
        c.grad(x, y, x + q, y + q, *(("#7DB9E8", "#CFEAF8") if not night else (("#FFD98A", "#FFB765") if kind != 3 else ("#2C3566", "#46508A"))))
        room = ("#5E86B8", "#6B90C2") if not night else ("#E58F4C", "#F0A45C")
        if kind == 0:  # 两侧收起的窗帘
            for s in (0, 1):
                e = x + s * q
                g = -1 if s else 1
                c.poly(
                    [(e, y), (e + g * 190, y), (e + g * 150, y + 190), (e + g * 78, y + 330), (e + g * 96, y + q), (e, y + q)],
                    "#F6D3DE" if not night else "#FFE3B8",
                )
                for j in (40, 84, 126):
                    c.line(
                        [(e + g * j, y), (e + g * j * 0.8, y + 220), (e + g * j * 0.5, y + 330), (e + g * j * 0.62, y + q)],
                        "#E3AFC4" if not night else "#F5B878",
                        5,
                    )
                c.line([(e, y + 324), (e + g * 84, y + 336)], "#FFFFFF" if not night else "#FFF3D6", 12)
        elif kind == 1:  # 百叶帘放一半
            for j in range(13):
                c.rect(x, y + j * 22, x + q, y + j * 22 + 17, "#F2F5FA" if not night else "#FFE9C2")
                c.rect(x, y + j * 22 + 17, x + q, y + j * 22 + 22, "#B9C6DC" if not night else "#E8A968")
            c.rect(x + 60, y, x + 64, y + 300, "#C9D3E4")
        elif kind == 2:  # 窗台上的盆栽和书
            c.rect(x, y + 440, x + q, y + q, room[0])
            for bx, bw, bh, col in ((40, 26, 96, "#E06A5E"), (68, 20, 110, "#F2C24E"), (90, 30, 88, "#5FA8D8"), (122, 18, 102, "#7FBF8F")):
                c.rect(x + bx, y + 440 - bh, x + bx + bw, y + 440, col)
            c.poly([(x + 300, y + 370), (x + 400, y + 370), (x + 386, y + 446), (x + 314, y + 446)], "#D88A66")
            for a in range(-60, 61, 24):
                t = math.radians(a)
                c.blob(
                    [
                        (x + 350, y + 372),
                        (x + 350 + 60 * math.sin(t) - 16, y + 372 - 80 * math.cos(t)),
                        (x + 350 + 130 * math.sin(t), y + 372 - 150 * math.cos(t)),
                        (x + 350 + 60 * math.sin(t) + 16, y + 372 - 70 * math.cos(t)),
                    ],
                    "#5FAE72" if a % 48 else "#7CC387",
                )
        else:  # 纱帘
            c.rect(x, y, x + q, y + q, "#DDEAF5" if not night else "#3B4478")
            for j in range(0, q, 46):
                c.rect(x + j, y, x + j + 14, y + q, "#C6D8EA" if not night else "#333B6C")
        if not night:
            for a, w in ((90, 70), (210, 26)):
                c.poly(
                    [(x + a + w, y), (x + a + w + 70, y), (x + a - 170 + w, y + q), (x + a - 240 + w, y + q)]
                    if w > 30
                    else [(x + a + 90, y), (x + a + 116, y), (x + a - 124, y + q), (x + a - 150, y + q)],
                    "#FFFFFF",
                    0.34,
                )

    def f(c):
        [pane(c, (i % 2) * 512, (i // 2) * 512, i) for i in range(4)]

    return f


def _shop(night):
    """店门：两扇玻璃移门，里面是货架。"""

    def f(c):
        c.grad(0, 0, 1024, 1024, *(("#FFF0CF", "#F7DDB2") if not night else ("#FFE9B0", "#FFC878")))
        rnd = random.Random(8)
        goods = ["#E8686A", "#F2B84B", "#6FB7E0", "#7CC38C", "#F6C6D6", "#FFFFFF", "#A78BD0", "#F08A5C"]
        c.rect(0, 860, 1024, 1024, "#E3BD93" if not night else "#E9A763")
        for sx in (40, 400, 760):
            c.rect(sx - 14, 240, sx + 250, 900, "#C79A6E" if not night else "#C98A52")
            for r in range(4):
                y = 270 + r * 156
                c.rect(sx, y, sx + 236, y + 130, "#8F6A55" if not night else "#A86B40")
                x = sx + 8
                while x < sx + 220:
                    w = rnd.randint(24, 46)
                    hh = rnd.randint(60, 112)
                    w = min(w, sx + 230 - x)
                    col = rnd.choice(goods)
                    c.rr(x, y + 128 - hh, x + w - 4, y + 128, 5, col)
                    c.rect(x, y + 128 - hh * 0.6, x + w - 4, y + 128 - hh * 0.35, lite(col, 0.5))
                    x += w
        for x in (200, 512, 824):
            c.line([(x, 0), (x, 90)], "#6B5A78", 5)
            c.poly([(x - 58, 150), (x - 26, 88), (x + 26, 88), (x + 58, 150)], "#F6C6D6")
            c.el(x, 152, 24, 14, "#FFFBE4")
        for x0, x1 in ((0, 500), (524, 1024)):
            c.poly([(x0 + 330, 0), (x0 + 450, 0), (x0 + 130, 1024), (x0 + 10, 1024)], "#FFFFFF", 0.20)
            c.rect(x0 + 24, 560, x1 - 24, 586, "#FFFFFF", 0.85)
            [c.sakura(x, 573, 15, "#F48FB1", None, rot=x) for x in range(x0 + 60, x1 - 30, 76)]
        c.rr(560, 420, 760, 520, 14, "#3FBF7F")
        c.text(660, 470, "营业中", 52, "#FFFFFF", "smiley")
        c.rr(300, 640, 468, 852, 8, "#FFFFFF")
        c.text(384, 676, "营业时间", 30, "#2B3150", "black")
        c.text(384, 736, "07:00", 40, "#C93A36", "black")
        c.text(384, 776, "至", 24, "#2B3150", "bold")
        c.text(384, 818, "23:00", 40, "#C93A36", "black")

    return f


def _sign(c):
    c.rr(0, 0, 1600, 192, 0, "#FFF6EA")
    c.rect(0, 0, 1600, 14, "#F2A7BE")
    c.rect(0, 178, 1600, 192, "#F2A7BE")
    c.rr(20, 28, 236, 164, 22, "#F2A7BE")
    c.cat(128, 104, 52, "#FFFFFF", "#4B5578", "#F6A7B8", "#D9688C")
    c.text(560, 98, "镜原杂货铺", 108, "#5A3F56", "smiley")
    c.line([(884, 44), (884, 148)], "#E3C9B4", 5)
    for i, (t, col) in enumerate((("零食", "#E8686A"), ("冷饮", "#4F9BD9"), ("文具", "#4FB07A"), ("雨具", "#E79A3C"))):
        x = 978 + i * 152
        c.rr(x - 66, 58, x + 66, 134, 38, col)
        c.text(x, 96, t, 46, "#FFFFFF", "smiley")


def _far(night, wall, seed):
    """远处楼的整面墙：4 层 × 5 窗，约 12×12 米。"""

    def f(c):
        rnd = random.Random(seed)
        c.rect(0, 0, 640, 640, wall if not night else dark(wall, 0.62))
        for r in range(4):
            y = 20 + r * 160
            c.rect(0, y + 132, 640, y + 142, lite(wall, 0.5) if not night else dark(wall, 0.5))
            for i in range(5):
                x = 20 + i * 126
                on = night and rnd.random() < 0.55
                g = ("#8FC4EA", "#D5ECF8") if not night else (("#FFE09A", "#FFBE6C") if on else ("#39427A", "#4A548E"))
                c.rect(x - 5, y + 13, x + 101, y + 119, "#FFFFFF" if not night else dark("#FFFFFF", 0.55))
                c.grad(x, y + 18, x + 96, y + 114, *g)
                c.rect(x + 46, y + 18, x + 50, y + 114, "#FFFFFF" if not night else dark("#FFFFFF", 0.55))
                if not night:
                    c.poly([(x + 40, y + 18), (x + 60, y + 18), (x + 26, y + 114), (x + 6, y + 114)], "#FFFFFF", 0.4)

    return f


def _blossom(c):
    """一簇樱花贴片，镂空。"""
    rnd = random.Random(5)
    for r, n, s, cols in ((190, 30, 50, ("#EFA3BC", "#F3AEC4")), (165, 34, 44, ("#F7BFD0", "#F9CAD8")), (120, 26, 38, ("#FBD7E2", "#FDE6ED"))):
        for i in range(n):
            a = rnd.uniform(0, 6.283)
            q = r * math.sqrt(rnd.random())
            c.sakura(256 + q * math.cos(a), 256 + q * math.sin(a), s * rnd.uniform(0.8, 1.15), rnd.choice(cols), "#E07A9C", rnd.uniform(0, 72))
    for _ in range(8):
        a = rnd.uniform(0, 6.283)
        c.petal(256 + 222 * math.cos(a), 256 + 222 * math.sin(a), 17, "#F7BFD0", rnd.uniform(0, 360))


TEX = {  # 名字: (宽, 高, 画法, 一块多少米宽、高)。None = 整张铺满一个面
    "pave": (1024, 1024, _pave, (2.4, 2.4)),
    "tact": (256, 256, _tact, (0.3, 0.3)),
    "road": (1024, 1024, _road, (7, 7)),
    "curb": (256, 64, _curb, (1.0, 0.25)),
    "tile_sage": (512, 384, _tiles("#A9CBC6", "#D9EAE6", 1), (0.8, 0.6)),
    "tile_rose": (512, 384, _tiles("#E2B7AE", "#F6E3DC", 2), (0.8, 0.6)),
    "tile_blue": (512, 384, _tiles("#B5CDE6", "#E2EDF7", 4), (0.8, 0.6)),
    "wall_cream": (512, 512, _wall("#FCF4E8", "#E9DACB"), (2.4, 2.4)),
    "wall_mint": (512, 512, _wall("#DDEFEE", "#BFD9DC"), (2.4, 2.4)),
    "wall_peach": (512, 512, _wall("#FBE3D8", "#EBC6BC"), (2.4, 2.4)),
    "wall_sky": (512, 512, _wall("#DCE9F6", "#BFD2E8"), (2.4, 2.4)),
    "sign": (1600, 192, _sign, None),
    "blossom": (512, 512, _blossom, None),
    "win": (1024, 1024, _wins(False), None),
    "win_n": (1024, 1024, _wins(True), None),
    "shop": (1024, 1024, _shop(False), None),
    "shop_n": (1024, 1024, _shop(True), None),
    "far_a": (640, 640, _far(False, "#F3E4DA", 1), (12, 12)),
    "far_a_n": (640, 640, _far(True, "#F3E4DA", 1), (12, 12)),
    "far_b": (640, 640, _far(False, "#D3E2F1", 2), (12, 12)),
    "far_b_n": (640, 640, _far(True, "#D3E2F1", 2), (12, 12)),
    "far_c": (640, 640, _far(False, "#F6D9DA", 3), (12, 12)),
    "far_c_n": (640, 640, _far(True, "#F6D9DA", 3), (12, 12)),
}
FLAT = {"paintw": "#FFFFFF", "lineye": "#F6CF5E", "petal": "#F9BED0", "soil": "#8A6E72", "grass": "#8CC79A", "core": "#F2A3BF", "shade": "#F2A3BF"}
GLOW = {"win": 1.2, "shop": 1.7, "sign": 1.2, "far_a": 0.9, "far_b": 0.9, "far_c": 0.9}


def paint(dst):
    for n, (w, h, f, _) in TEX.items():
        c = Canvas(w, h, name="street_" + n)
        f(c)
        c.done().save(dst / f"{n}.png")


# ---------------------------------------------------------------- 面
class Set:
    """大面按材质攒起来，一次建成网格。跟着 kit 的坐标栈走。"""

    def __init__(self, k):
        self.k, self.d = k, {}

    def quad(self, m, pts, uv=None, nrm=None):
        V, F, U, N_ = self.d.setdefault(m, ([], [], [], []))
        M = self.k.M[-1]
        i = len(V)
        V += [M @ Vector(p) for p in pts]
        F.append(tuple(range(i, i + len(pts))))
        U += uv or [(0, 0), (1, 0), (1, 1), (0, 1)]
        n = nrm or (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
        N_ += [(M.to_3x3() @ Vector(n)).normalized()] * len(pts)

    def wall(self, m, x0, x1, z0, z1, y=0, cell=None):
        s = TEX[m][3] if m in TEX else None
        uv = [(x / s[0], z / s[1]) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))] if s else None
        if cell is not None:
            a, b = (cell % 2) / 2, 0.5 - (cell // 2) / 2
            uv = [(a, b), (a + 0.5, b), (a + 0.5, b + 0.5), (a, b + 0.5)]
        self.quad(m, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], uv)

    def floor(self, m, pts, z=0):
        s = TEX[m][3] if m in TEX else (1, 1)
        self.quad(m, [(x, y, z) for x, y in pts], [(x / s[0], y / s[1]) for x, y in pts])

    def cards(self, m, c, r, n, size, rnd):
        """一团花叶：贴片朝外，法线用球心方向，明暗分界就是一整块。"""
        c = Vector(c)
        r = Vector(r)
        for i in range(n):
            t = (i + 0.5) / n
            ph = math.acos(1 - 1.9 * t)
            th = i * 2.39996 + rnd.uniform(-0.3, 0.3)
            d = Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
            p = c + Vector((d.x * r.x, d.y * r.y, d.z * r.z)) * rnd.uniform(0.72, 0.95)
            o = (d + Vector([rnd.uniform(-0.35, 0.35) for _ in range(3)])).normalized()
            u = o.cross(Vector((0, 0, 1)))
            u = (u if u.length > 0.1 else Vector((1, 0, 0))).normalized()
            v = u.cross(o)
            a = rnd.uniform(0, 6.283)
            u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
            s = size * rnd.uniform(0.8, 1.2) / 2
            q = [p - u * s - v * s, p + u * s - v * s, p + u * s + v * s, p - u * s + v * s]
            nn = (d + Vector((0, 0, 0.25))).normalized()
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(o) < 0:
                q = [q[1], q[0], q[3], q[2]]
            self.quad(m, q, nrm=nn)
            self.quad(m, [x - o * 0.004 for x in (q[1], q[0], q[3], q[2])], nrm=nn)

    def blob(self, m, c, r, a=18, b=9):
        """花团的实心体。core 露在花片缝里；shade 只投影、相机看不见，树荫才不会漏碎光。"""
        P = lambda i, j: (
            c[0] + r[0] * math.sin(math.pi * j / b) * math.cos(2 * math.pi * i / a),
            c[1] + r[1] * math.sin(math.pi * j / b) * math.sin(2 * math.pi * i / a),
            c[2] - r[2] * math.cos(math.pi * j / b),
        )
        for i in range(a):
            for j in range(b):
                q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
                self.quad(m, q[1:] if j == 0 else q[:3] if j == b - 1 else q, [(0, 0)] * (3 if j in (0, b - 1) else 4))

    def build(self, mats):
        out = []
        for m, (V, F, U, N_) in self.d.items():
            me = bpy.data.meshes.new("set_" + m)
            me.from_pydata(V, [], F)
            me.materials.append(mats[m])
            uv = me.uv_layers.new(name="UV0")
            uv.data.foreach_set("uv", [q for p in U for q in p])
            me.normals_split_custom_set([tuple(n) for n in N_])
            a = me.attributes.new("thru", "FLOAT", "FACE")
            a.data.foreach_set("value", [1.0 if m == "blossom" else 0.0] * len(F))
            o = bpy.data.objects.new("set_" + m, me)
            bpy.context.scene.collection.objects.link(o)
            out.append(o)
        return out


# ---------------------------------------------------------------- 楼
def facade(k, S, w, h, wall, tile, trim="white", roof="slate", eave="pink", belts=(3.72,), wins=(), base=0.95, gaps=()):
    """一面墙。本地坐标：左下角是原点，正面朝 -Y。gaps 是门洞（墙裙断开的地方）。"""
    S.wall(wall, 0, w, 0, h)
    xs = [0] + [q for g in sorted(gaps) for q in g] + [w]
    for a, b in zip(xs[::2], xs[1::2]):
        if b - a < 0.02:
            continue
        S.wall(tile, a, b, 0.10, base, -0.03)
        k.box((a + b) / 2, -0.025, base, b - a, 0.075, 0.045, trim, 0.010)
        k.box((a + b) / 2, -0.030, 0, b - a, 0.085, 0.12, "stone_d", 0.010)
    for z in belts:
        k.box(w / 2, -0.055, z, w + 0.11, 0.13, 0.15, trim, 0.014)
        k.box(w / 2, -0.030, z - 0.055, w + 0.06, 0.08, 0.055, "grey_l", 0.008)
    k.box(w / 2, -0.055, h - 0.16, w + 0.11, 0.13, 0.16, trim, 0.014)
    k.box(w / 2, -0.060, h, w + 0.30, 0.34, 0.30, roof, 0.018)
    k.box(w / 2, -0.060, h + 0.30, w + 0.36, 0.40, 0.07, trim, 0.014)
    for x, z, ww, hh, cell in wins:
        S.wall("win", x - ww / 2, x + ww / 2, z, z + hh, -0.012, cell)
        k.frame(x - ww / 2 - 0.055, x + ww / 2 + 0.055, z - 0.055, z + hh + 0.055, -0.075, 0, 0.060, trim, 0.010)
        k.box(x, -0.030, z, 0.045, 0.050, hh, trim, 0.008)
        k.box(x, -0.030, z + hh * 0.62, ww, 0.046, 0.035, trim, 0.008)
        k.box(x, -0.085, z - 0.125, ww + 0.30, 0.20, 0.060, "stone", 0.014)
        k.box(x, -0.175, z + hh + 0.11, ww + 0.42, 0.37, 0.055, eave, 0.014)
        [k.box(x + s * (ww / 2 + 0.12), -0.10, z + hh + 0.045, 0.035, 0.20, 0.066, trim, 0.006) for s in (-1, 1)]


def pipe(k, x, h, sk="white"):
    k.tube([(x, -0.085, h), (x, -0.085, 0.16), (x, -0.17, 0.07)], 0.042, sk, 10)
    [k.ring(x, -0.085, z, 0.044, 0.012, "grey", 10, 4) for z in (0.5, 1.9, 3.3, 4.9) if z < h]
    [k.box(x, -0.040, z - 0.02, 0.05, 0.08, 0.04, "grey", 0.006) for z in (0.5, 1.9, 3.3, 4.9) if z < h]


def tree(k, S, x, y, s=1.0, seed=0, tilt=0):
    """樱花树：歪一点的树干 + 七八团花。"""
    rnd = random.Random(seed)
    with k.at(x, y, 0, rz=rnd.uniform(0, 360), s=s):
        top = Vector((rnd.uniform(-0.25, 0.25) + tilt, rnd.uniform(-0.2, 0.2), 2.5))
        k.tube([(0, 0, -0.2), (0.03, 0, 0.25), (-0.07, 0.05, 1.2), tuple(top * 0.72 + Vector((0, 0, 0.1))), tuple(top)], 0.145, "cocoa", 10)
        k.lathe(0, 0, -0.1, [(0.30, 0), (0.215, 0.14), (0.165, 0.36)], "cocoa", 10, cap=(False, False))
        puffs = [((0, 0, 4.15), (1.25, 1.25, 0.85))]
        for i in range(6):
            a = i * 1.047 + rnd.uniform(-0.25, 0.25)
            d = rnd.uniform(1.15, 1.5)
            p = (top.x + d * math.cos(a), top.y + d * math.sin(a), rnd.uniform(3.0, 3.65))
            puffs.append((p, (rnd.uniform(0.95, 1.15), rnd.uniform(0.95, 1.15), rnd.uniform(0.66, 0.80))))
            k.tube([tuple(top * (0.62 + 0.05 * i)), ((p[0] + top.x) / 2, (p[1] + top.y) / 2, 2.55), (p[0], p[1], p[2])], 0.055, "cocoa", 7)
        for p, r in puffs:
            S.cards("blossom", p, r, 50, 0.92, rnd)
            S.cards("blossom", p, tuple(q * 0.84 for q in r), 26, 0.95, rnd)
            S.blob("core", p, [q * 0.74 for q in r])
            S.blob("shade", p, [q * 1.02 for q in r])
    with k.at(x, y, 0):
        [
            k.box(q[0] * 0.60, q[1] * 0.60, 0, 1.28 if q[1] else 0.08, 1.28 if q[0] else 0.08, 0.045, "stone", 0.010)
            for q in ((1, 0), (-1, 0), (0, 1), (0, -1))
        ]
        S.floor("grass", [(-0.56, -0.56), (0.56, -0.56), (0.56, 0.56), (-0.56, 0.56)], 0.012)


def build(k, S):
    """整条街。k 是 kit.Kit('street')，S 是 Set(k)。"""
    # 地面
    arc = [(EAST - R + R * math.sin(a), CURB + R - R * math.cos(a)) for a in [i * math.pi / 2 / 10 for i in range(11)]]
    edge = [(-44, CURB)] + arc + [(EAST, 74)]
    w = 0.16
    inn = (
        [(-44, CURB + w)]
        + [(EAST - R + (R - w) * math.sin(a), CURB + R - (R - w) * math.cos(a)) for a in [i * math.pi / 2 / 10 for i in range(11)]]
        + [(EAST - w, 74)]
    )
    S.floor("pave", inn + [(-44, 74)])
    S.floor("road", [(-46, -30), (60, -30), (60, 78), (-46, 78)], ROAD)
    d = 0
    for a, b, a2, b2 in zip(edge, edge[1:], inn, inn[1:]):
        l = math.dist(a, b)
        S.quad("curb", [(*a, 0), (*b, 0), (*b2, 0), (*a2, 0)], [(d, 0), (d + l, 0), (d + l, 1), (d, 1)])
        S.quad("curb", [(*a, ROAD), (*b, ROAD), (*b, 0), (*a, 0)], [(d, 0), (d + l, 0), (d + l, 0.9), (d, 0.9)])
        d += l
    S.floor("pave", [(-44, -30), (60, -30), (60, SOUTH - w), (-44, SOUTH - w)])
    S.quad("curb", [(60, SOUTH, ROAD), (-44, SOUTH, ROAD), (-44, SOUTH, 0), (60, SOUTH, 0)], [(0, 0), (104, 0), (104, 0.9), (0, 0.9)])
    S.quad("curb", [(-44, SOUTH - w, 0), (60, SOUTH - w, 0), (60, SOUTH, 0), (-44, SOUTH, 0)], [(0, 0), (104, 0), (104, 1), (0, 1)])
    XE = EAST + 5.6
    S.floor("pave", [(XE + w, CURB + w), (60, CURB + w), (60, 74), (XE + w, 74)])
    S.quad("curb", [(XE, 74, ROAD), (XE, CURB, ROAD), (XE, CURB, 0), (XE, 74, 0)], [(0, 0), (76, 0), (76, 0.9), (0, 0.9)])
    S.quad("curb", [(XE, 74, 0), (XE, CURB, 0), (XE + w, CURB + w, 0), (XE + w, 74, 0)], [(0, 0), (76, 0), (76, 1), (0, 1)])
    S.quad("curb", [(XE, CURB, ROAD), (60, CURB, ROAD), (60, CURB, 0), (XE, CURB, 0)], [(0, 0), (47, 0), (47, 0.9), (0, 0.9)])
    S.quad("curb", [(XE, CURB, 0), (60, CURB, 0), (60, CURB + w, 0), (XE + w, CURB + w, 0)], [(0, 0), (47, 0), (47, 1), (0, 1)])
    # 盲道、斑马线、车道线
    S.floor("tact", [(-44, 0), (EAST - 0.6, 0), (EAST - 0.6, 0.3), (-44, 0.3)], 0.004)
    S.floor("tact", [(0.8, CURB + 0.3), (1.4, CURB + 0.3), (1.4, 0), (0.8, 0)], 0.004)
    z = ROAD + 0.006
    for i in range(7):
        y = CURB - 0.42 - i * 0.86
        S.floor("paintw", [(-0.9, y - 0.45), (3.1, y - 0.45), (3.1, y), (-0.9, y)], z)
    S.floor("paintw", [(-2.6, -5.6), (-2.3, -5.6), (-2.3, CURB - 0.3), (-2.6, CURB - 0.3)], z)
    my = (CURB + SOUTH) / 2
    for x in range(-40, -4, 4):
        S.floor("paintw", [(x, my - 0.06), (x + 2.2, my - 0.06), (x + 2.2, my + 0.06), (x, my + 0.06)], z)
    for y in range(4, 70, 4):
        x = EAST + 2.8
        S.floor("paintw", [(x - 0.06, y), (x + 0.06, y), (x + 0.06, y + 2.2), (x - 0.06, y + 2.2)], z)
    for i in range(6):
        x = EAST + 0.45 + i * 0.86
        S.floor("paintw", [(x, 0.2), (x + 0.45, 0.2), (x + 0.45, 3.4), (x, 3.4)], z)
    # 杂货铺（A 楼）
    X0, X1, Y = -13.0, 1.5, 3.2
    W_ = X1 - X0
    H = 6.25
    with k.at(X0, Y, 0):
        dx = 0.30 - X0
        facade(
            k,
            S,
            W_,
            H,
            "wall_cream",
            "tile_sage",
            eave="pink",
            wins=[(x - X0, 4.35, 1.55, 1.30, i % 4) for i, x in enumerate((-11.6, -9.2, -6.9, -4.5, -2.1, 0.2))],
            gaps=[(dx - 1.06, dx + 1.06)],
        )
        S.wall("shop", dx - 0.96, dx + 0.96, 0.06, 2.24, -0.02)
        k.frame(dx - 1.06, dx + 1.06, 0.0, 2.34, -0.09, 0.0, 0.10, "wood_l", 0.012)
        k.box(dx, -0.045, 0.06, 0.075, 0.05, 2.18, "wood_l", 0.008)
        [
            k.tube(
                [(dx + s * 0.16, -0.075, 0.92), (dx + s * 0.16, -0.13, 0.95), (dx + s * 0.16, -0.13, 1.35), (dx + s * 0.16, -0.075, 1.38)],
                0.012,
                "brass",
                8,
            )
            for s in (-1, 1)
        ]
        k.box(dx, -0.22, 0, 2.3, 0.36, 0.045, "stone", 0.012)
        for i in range(12):
            x = dx - 1.38 + i * 0.23
            c = "white" if i % 2 else "pink"
            k.ext([(-1.05, 2.46), (-1.05, 2.42), (0, 2.86), (0, 2.90)], x, x + 0.23, c, 0, "x")
            k.plate(
                [(x, 2.425)]
                + [(x + 0.115 - 0.115 * math.cos(t), 2.30 - 0.055 * math.sin(t)) for t in (0, 0.785, 1.571, 2.356, 3.142)]
                + [(x + 0.23, 2.425)],
                -1.052,
                -1.034,
                c,
                0,
            )
        [k.rod((dx + s * 1.32, -1.03, 2.42), (dx + s * 1.32, -0.02, 2.42), 0.012, "white", 6) for s in (-1, 1)]
        S.wall("sign", dx - 3.62, dx + 1.10, 2.98, 3.546, -0.135)
        k.box(dx - 1.26, -0.065, 2.975, 4.74, 0.13, 0.576, "wood_l", 0, "f")
        k.frame(dx - 3.66, dx + 1.14, 2.94, 3.586, -0.155, 0, 0.040, "wood", 0.008)
        [
            (
                k.tube([(dx + x, -0.02, 3.63), (dx + x, -0.15, 3.72), (dx + x, -0.25, 3.69)], 0.012, "iron", 6),  # 贴着招牌上沿，影子不压字
                k.lathe(dx + x, -0.25, 3.605, [(0.070, 0), (0.050, 0.05), (0.020, 0.085)], "iron", 12),
                k.ball(dx + x, -0.25, 3.61, 0.030, kit.L("l_warm"), 8, 5),
            )
            for x in (-3.0, -1.84, -0.68, 0.48)
        ]
        pipe(k, -8.75 - X0, H - 0.1)
        [
            (
                k.rod((x - X0, 0, 2.78), (x - X0, -0.42, 2.78), 0.010, "iron", 6),
                k.tube([(x - X0, 0, 2.62), (x - X0, -0.12, 2.76), (x - X0, -0.36, 2.78)], 0.007, "iron", 5),
            )
            for x in (-6.10, -5.00, -3.86, -2.72)
        ]
        for x in (-12.4, -10.25):
            k.box(x - X0, -0.06, 1.35, 0.30, 0.13, 0.42, "grey_l", 0.012)
            k.box(x - X0, -0.128, 1.58, 0.15, 0.010, 0.11, "navy", 0.003)
            k.rod((x - X0, -0.05, 1.77), (x - X0, -0.05, 3.66), 0.014, "grey", 6)
        k.box(-3.2 - X0, 1.6, H + 0.3, 2.2, 1.8, 1.5, "cream", 0.03)
        k.lathe(-9.0 - X0, 1.6, H + 0.3, [(0.75, 0), (0.75, 1.35), (0.10, 1.62)], "sky_l", 20)
    with k.at(X1, Y, 0, rz=90):
        facade(
            k,
            S,
            6.4,
            H,
            "wall_cream",
            "tile_sage",
            eave="pink",
            wins=[(1.55, 4.35, 1.4, 1.3, 2), (4.6, 4.35, 1.4, 1.3, 1), (4.75, 1.45, 1.15, 1.05, 3)],
        )
        pipe(k, 6.05, H - 0.1)
    # 广场后面的 B 楼
    Y = 9.6
    with k.at(1.5, Y, 0):
        facade(
            k,
            S,
            5.9,
            5.4,
            "wall_mint",
            "tile_blue",
            eave="mint",
            roof="navy",
            belts=(3.3,),
            wins=[(x, 3.78, 1.35, 1.15, c) for x, c in ((1.0, 1), (2.95, 0), (4.9, 2))],
        )
        [k.box(x, -0.42, 3.45, 1.70, 0.80, 0.10, "white", 0.014) for x in (1.0, 4.9)]
        for x in (1.0, 4.9):
            [k.rod((x + t * 0.80, -0.78, 3.55), (x + t * 0.80, -0.78, 4.42), 0.014, "white", 6) for t in [i / 6 - 1 for i in range(13)]]
            k.box(x, -0.78, 4.40, 1.70, 0.05, 0.045, "white", 0.010)
            [k.box(x + s * 0.83, -0.40, 4.40, 0.04, 0.74, 0.045, "white", 0.008) for s in (-1, 1)]
        pipe(k, 5.72, 5.3)
    with k.at(7.4, Y, 0, rz=90):
        facade(
            k,
            S,
            9,
            5.4,
            "wall_mint",
            "tile_blue",
            eave="mint",
            roof="navy",
            belts=(3.3,),
            wins=[(1.4 + i * 2.1, 3.78, 1.3, 1.15, (i + 3) % 4) for i in range(4)],
        )
    # 街对面和远处
    with k.at(XE + 2.6, 74, 0, rz=-90):
        facade(
            k,
            S,
            76,
            7.6,
            "wall_peach",
            "tile_rose",
            eave="sky",
            roof="brick",
            belts=(3.5,),
            wins=[(74.6 - i * 2.6, 4.2, 1.5, 1.4, i % 4) for i in range(16)] + [(74.6 - i * 2.6, 1.3, 1.5, 1.5, (i + 2) % 4) for i in range(16)],
        )
    with k.at(XE + 2.6, CURB + 2.2, 0):
        facade(
            k,
            S,
            30,
            7.6,
            "wall_peach",
            "tile_rose",
            eave="sky",
            roof="brick",
            belts=(3.5,),
            wins=[(1.8 + i * 2.6, 4.2, 1.5, 1.4, (i + 1) % 4) for i in range(6)],
        )
    with k.at(-34, 3.6, 0):
        facade(
            k,
            S,
            21,
            7.4,
            "wall_sky",
            "tile_rose",
            eave="sky_l",
            roof="brick",
            belts=(3.5,),
            wins=[(19.4 - i * 2.4, z, 1.5, 1.35, (i + int(z)) % 4) for i in range(8) for z in (1.35, 4.15)],
        )
    with k.at(22, SOUTH - 3.0, 0, rz=180):
        facade(
            k,
            S,
            50,
            6.4,
            "wall_peach",
            "tile_blue",
            eave="mint",
            roof="slate",
            wins=[(6 + i * 2.7, z, 1.6, 1.35, (i + int(z)) % 4) for i in range(16) for z in (1.35, 4.35)],
        )
    for m, x0, x1, y, h in (("far_b", -30, -2, 22, 13), ("far_a", -20, -9, 30, 21), ("far_c", -2.5, 7.2, 40, 8.6), ("far_b", 24, 48, 44, 15)):
        S.wall(m, x0, x1, 0, h, y)
    for m, x, y0, y1, h in (("far_c", 7.2, 40, 74, 8.6), ("far_a", 7.2, 21, 33, 7.5)):
        S.quad(m, [(x, y0, 0), (x, y1, 0), (x, y1, h), (x, y0, h)], [(y0 / 12, 0), (y1 / 12, 0), (y1 / 12, h / 12), (y0 / 12, h / 12)])
    # 樱花
    for i, (x, y, s) in enumerate(
        (
            (3.15, 6.55, 1.0),
            (EAST + 6.8, 3.6, 1.1),
            (EAST + 6.8, 10.5, 1.0),
            (EAST + 6.8, 17.5, 1.1),
            (EAST + 6.8, 25, 1.0),
            (6.5, 20, 1.1),
            (6.5, 28, 1.1),
            (-15.2, -1.5, 1.1),
            (-22, -1.5, 1.0),
            (-29, -1.5, 1.1),
            (-9.5, SOUTH - 1.2, 1.0),
            (9.5, SOUTH - 1.2, 1.1),
        )
    ):
        tree(k, S, x, y, s, 11 + i)
    rnd = random.Random(4)
    for _ in range(620):
        x, y = rnd.uniform(-12, 13), rnd.uniform(-8.5, 9)
        on = y > CURB and (x < EAST - 0.4) or y < SOUTH
        z = 0.007 if on else ROAD + 0.010
        a = rnd.uniform(0, 6.283)
        s = rnd.uniform(0.014, 0.024)
        u, v = (s * math.cos(a), s * math.sin(a)), (-s * 0.7 * math.sin(a), s * 0.7 * math.cos(a))
        if on and y > 3.1 and x < 1.5:
            continue
        S.floor("petal", [(x - u[0], y - u[1]), (x + v[0], y + v[1]), (x + u[0], y + u[1]), (x - v[0], y - v[1])], z)


# ---------------------------------------------------------------- 道具怎么摆：(id, x, y, 转角) 或再加 z
WALL = (1.5, 3.1, 4.05)
MAST = (4.75, 0.7683)


def _span(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) - 180


PLACE = [
    ("bus_stop", -9.9, -1.35, 0),
    ("newspaper_rack", -11.0, 2.86, 0),
    ("letterbox_row", -9.5, 2.93, 0),
    ("notice_board", -7.62, 2.80, 0),  # 店墙前，从左到右
    ("vending_a", -5.62, 2.74, 0),
    ("vending_b", -4.42, 2.74, 0),
    ("gacha", -3.08, 2.89, 0),
    ("claw_machine", -1.86, 2.60, 0),
    ("umbrella_stand", -1.02, 2.78, 0),
    ("a_board", -0.62, 1.35, -14),
    ("flag", 1.66, 2.35, -10),
    ("stool_small", 1.10, 2.05, 12),
    ("stool_small", -10.12, 2.30, -20),
    ("lantern_red", -6.10, 2.82, 0, 2.77),
    ("lantern_red", -5.00, 2.82, 0, 2.77),
    ("lantern_red", -3.86, 2.82, 0, 2.77),
    ("lantern_red", -2.72, 2.82, 0, 2.77),
    ("ac_unit", -8.05, 2.98, 0, 4.02),
    ("ac_unit", 1.72, 6.35, 90, 2.86),
    ("planter", -7.4, -2.0, 0),
    ("guard_rail", -7.65, -2.38, 0),
    ("bike_rack", -5.2, -1.88, 180),
    ("bike_a", -5.7, -1.35, 0),
    ("bike_b", -4.7, -1.35, 0),
    ("guard_rail", -2.8, -2.38, 0),
    ("utility_pole", -7.0, -1.0, 90),  # 路缘
    ("fire_hydrant", -1.75, -1.75, 0),
    ("bollard", -0.9, -2.25, 0),
    ("manhole_sprout", 0.1, -1.15, 20),
    ("mailbox", 3.45, -1.85, 0),
    ("bollard", 4.35, -2.25, 0),
    ("road_mirror", 6.7, -1.75, 40),
    ("fountain_drink", 5.35, -1.6, 0),
    ("wifi_beacon", 2.75, 0.70, 0),
    ("lamp_street", *MAST, 0),
    ("string_lights", WALL[0], WALL[1], _span(WALL, MAST), WALL[2]),
    ("bench_wood", 6.5, 0.35, -48),
    ("bins", 7.0, 2.35, -68),
    ("planter", 7.2, -0.75, -78),  # 广场
    ("phone_booth", 4.7, 3.55, -12),
    ("parasol_set", 5.6, 6.3, 12),
    ("cafe_set", 3.7, 5.0, 25),
    ("lamp_retro", 6.95, 4.35, 0),
    ("bench_stone", 3.0, 8.0, 0),
    ("recycle_station", 5.75, 8.85, 0),
    ("parcel_locker", 2.75, 9.2, 0),
    ("pots", 1.85, 3.75, 90),
    ("cat_bowl", 2.05, 4.45, 60),
    ("crates", 1.90, 5.35, 90),
    ("folding_chair", 2.30, 6.40, 70),
    ("boxes", 1.98, 7.30, 90),
    ("old_tv_stack", 1.88, 8.45, 90),
    ("laundry_rack", -12.3, 1.9, 0),  # 侧巷
    ("roadwork_set", -5.6, -4.35, 8, ROAD),
    ("cone", -4.15, -4.6, 0, ROAD),
    ("cone", -7.1, -3.6, 0, ROAD),
    ("lamp_retro", -13.2, -1.9, 0),
]
