"""「会说谎的售货机」用的几件：三台机器上的字条和屏幕、那台会说谎的机器、它在公园里一格一格灭灯的样子、地上的四方印子、
瓶盖摊在地上的笔记本和瓶盖、掉出来的那瓶汽水。约定同 props_a。"""

import math

from kit import C, G, P, S, SW, circle, rrect
from props_a import prop, vending

SIN, COS = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))


class Dim:
    """照样做一台蓝白的，只是有几格灯不亮：rows 从下往上三排货架，head 是顶上的灯箱，ad 是中间的广告板。"""

    def __init__(self, k, rows=(1, 1, 1), head=1, ad=1):
        self.k, self.rows, self.head, self.ad, self.row = k, rows, head, ad, 0

    def __getattr__(self, name):
        return getattr(self.k, name)

    def lit(self, v):
        return self.k.lit(v if self.rows[self.row] else 0.30)

    def decal(self, face, x, y, z, w, h, sk, *a, **q):
        name = getattr(sk, "name", None)
        if name == "v_glow":
            self.row = round((z - 0.147 - 0.930) / 0.2405)
            sk = sk if self.rows[self.row] else C("slate")
        elif name == "va_b" and not self.ad:
            sk = P("va_b")
        elif name == "v_lcd":
            sk = S("gh_back")
        elif face == "b" and abs(z - 1.652) < 1e-6 and not self.head:
            sk = C("grey_d")
        self.k.decal(face, x, y, z, w, h, sk, *a, **q)

    def box(self, *a, on=None, **q):
        if on and not self.head:
            on = {f: P("vh_b") if getattr(s, "name", None) == "vh_b" else s for f, s in on.items()}
        self.k.box(*a, on=on, **q)


def lamp_free(k):
    """自己不带灯光：盖在前一台外面的那几层用。"""
    k.lamps[:] = []


@prop("vending_liar", "会说谎的售货机", (1.15, 0.75, 1.83), "big", far=False)
def _(k):
    vending(Dim(k), "b")


@prop("vending_dim3", "会说谎的售货机：一格亮一格不亮", (1.15, 0.75, 1.83), "big", far=False)
def _(k):
    vending(Dim(k, (0, 1, 0)), "b")


@prop("vending_dim2", "会说谎的售货机：又灭了一格", (1.15, 0.75, 1.83), "big", "none", far=False)
def _(k):
    vending(Dim(k, (0, 1, 0), ad=0), "b")
    lamp_free(k)


@prop("vending_dim1", "会说谎的售货机：只剩最后一格", (1.15, 0.75, 1.83), "big", "none", far=False)
def _(k):
    vending(Dim(k, (0, 1, 0), head=0, ad=0), "b")
    lamp_free(k)


@prop("vending_signs", "三台售货机上的字条", (None, None, None), "small", "none", far=False, keep="xyz")
def _(k):
    """原点在中间那台红的底下：左边（-X）是会说谎的，右边是坏了的，两台都隔 1.4 米。"""
    k.box(-1.4 - 0.158, -0.3525, 0.655, 0.600, 0.008, 0.196, "offwhite", 0.003, on={"f": P("gh_honest")})
    for s in (-1, 1):
        k.bolt("f", -1.558 + s * 0.284, -0.3570, 0.753, 0.006, "steel_d", 0.003)
    with k.at(0.20, -0.3680, 1.330, ry=-3):
        k.grid(lambda u, v: ((u - 0.5) * 0.300, -0.004 * math.sin(v * 3.1) - 0.010 * (1 - v) ** 3, (v - 0.5) * 0.222), 4, 5, P("gh_free"), 0.0006, dims=(0.3, 0.22))
    with k.at(0.5765, -0.16, 1.32, rz=90):
        k.box(0, -0.0008, -0.058, 0.170, 0.0010, 0.116, "paper", 0, on={"f": P("gh_council")})
    k.decal("f", 1.4 + 0.345, -0.3768, 0.845, 0.196, 0.052, S("gh_broken"))
    for x, y, a in ((-1.79, -0.302, 24), (-1.30, -0.330, -50)):  # 底座下面压着的花瓣
        k.decal("t", x, y, 0.0025, 0.028, 0.038, "pink", a, poly=[(0.5 * w * COS(t), 0.5 * SIN(t)) for t, w in ((-90, 1), (-30, 1), (30, 1.05), (68, 0.9), (90, 0.8), (112, 0.9), (150, 1.05), (210, 1))])


FEET = [(sx * 0.44, y) for sx in (-1, 1) for y in (-0.22, 0.26)]


@prop("prints_dust", "四个方方的脚印", (None, None, None), "small", "none", far=False, keep="xyz")
def _(k):
    """铺装地面上的：从沙坑里带出来的沙，一步四个。"""
    for x, y in FEET:
        k.decal("t", x, y, 0.004, 0.130, 0.130, "straw", poly=rrect(1, 1, 0.14, 2))
        k.decal("t", x, y, 0.005, 0.092, 0.092, "kraft_l", poly=rrect(1, 1, 0.14, 2))


@prop("prints_dent", "四个方方的印子", (None, None, None), "small", "none", far=False, keep="xyz")
def _(k):
    """沙地上压出来的：中间低一点、深一点，朝太阳的两边翻起一道亮沿。"""
    for x, y in FEET:
        k.decal("t", x, y, 0.004, 0.210, 0.210, P("gh_dent"), poly=rrect(1, 1, 0.24, 3))


def cap(k, x, y, z, up, face, rz=0, tip=0, n=12):
    """汽水瓶盖。up：1 是正着扣在地上，-1 是翻过来看得见里面的字。"""
    r, h = 0.0158, 0.0062
    with k.at(x, y, z, rx=tip, rz=rz):
        if up > 0:
            k.lathe(0, 0, 0, [(r, 0), (r * 0.985, h * 0.45), (r * 0.86, h)], "blue", n, cap=(False, False))
            k.decal("t", 0, 0, h, 2 * r * 0.86, 2 * r * 0.86, P(face), poly=circle(0.5, n))
        else:
            k.lathe(0, 0, 0, [(r * 0.86, 0), (r * 0.985, h * 0.55), (r, h)], "blue", n, cap=(True, False))
            k.lathe(0, 0, 0, [(r * 0.95, h), (r * 0.82, h * 0.30)], "offwhite", n, cap=(False, False))
            k.decal("t", 0, 0, h * 0.30, 2 * r * 0.83, 2 * r * 0.83, P(face), poly=circle(0.5, n))


@prop("bottle_cap", "汽水瓶盖（谢谢惠顾）", (None, None, None), "small", "none", far=False)
def _(k):
    cap(k, 0, 0, 0, -1, "gh_cap_thanks", n=21)


@prop("cap_evidence", "摊开的笔记本和三十七个瓶盖", (None, None, None), "small", "none", far=False)
def _(k):
    """正面朝看本子的人：本子在中间偏左，前面一排排摆着数过的，右边一只布袋。"""
    r = k.rng
    w, d = 0.148, 0.196
    k.box(-0.10 - w / 2 - 0.003, 0.02, 0, w + 0.008, d + 0.010, 0.0030, "coral", 0.001)
    k.box(-0.10 + w / 2 + 0.003, 0.02, 0, w + 0.008, d + 0.010, 0.0030, "coral", 0.001)
    for s, t, sk in ((-1, 0.007, "gh_note_l"), (1, 0.011, "gh_note_r")):
        f = lambda u, v, s=s, t=t: (-0.10 + (s * w * (1 - u) if s < 0 else w * u), 0.02 - d / 2 + d * v, 0.003 + t * min(1, 0.25 + 2.6 * (1 - u if s < 0 else u) ** 0.7))
        k.grid(f, 6, 1, P(sk), 0.0006, dims=(w, d))
    for i in range(10):  # 装订线圈
        k.tube([(-0.10 + 0.007 * COS(a), 0.02 - 0.085 + i * 0.019, 0.006 + 0.007 * SIN(a)) for a in range(0, 181, 45)], 0.0011, "steel", 3, caps=False)
    n = 0
    for row in range(3):  # 数过的 24 个
        for i in range(8):
            up = 1 if (row * 8 + i) % 5 == 2 else -1
            cap(k, -0.235 + i * 0.040 + r.uniform(-0.002, 0.002), -0.135 - row * 0.041 + r.uniform(-0.002, 0.002), 0, up, "gh_cap_out" if up > 0 else "gh_cap_again", r.uniform(-16, 16), n=9)
            n += 1
    bx, by = 0.175, 0.045
    prof = [(0.056, 0.0), (0.074, 0.012), (0.076, 0.036), (0.062, 0.066), (0.049, 0.088), (0.060, 0.108)]

    def cloth(u, v):  # 布袋：底下摊开，束口处起褶，往一边歪
        i = min(int(v * 5), 4)
        q = v * 5 - i
        rad, z = (prof[i][j] + (prof[i + 1][j] - prof[i][j]) * q for j in (0, 1))
        a = 360 * u
        rad *= 1 + (0.035 + 0.11 * v * v) * SIN(9 * a + 40 * v) + 0.05 * SIN(2 * a + 30)
        return bx + rad * COS(a) + 0.012 * v, by + rad * SIN(a) + 0.006 * v, z * (1 + 0.05 * SIN(3 * a))

    k.grid(cloth, 27, 5, "brick", 0.0018, back="rust", rim="t", dims=(0.4, 0.12))
    k.lathe(bx + 0.010, by + 0.005, 0.0835, [(0.0535, 0), (0.0548, 0.003), (0.0535, 0.006)], "white", 14, cap=(False, False))
    k.tube([(bx + 0.050, by - 0.018, 0.092), (bx + 0.066, by - 0.034, 0.060), (bx + 0.072, by - 0.050, 0.018), (bx + 0.080, by - 0.066, 0.004), (bx + 0.060, by - 0.092, 0.003)], 0.0022, "white", 4)
    k.decal("t", bx + 0.010, by + 0.005, 0.083, 0.094, 0.094, "rust", poly=circle(0.5, 12))
    for i, (x, y, z, a, t) in enumerate(((0.008, 0.004, 0.087, 10, 8), (0.030, 0.018, 0.089, 60, -14), (-0.012, 0.022, 0.088, 120, 12), (0.012, -0.020, 0.088, 200, -10), (0.036, -0.006, 0.090, 250, 16), (-0.018, -0.008, 0.089, 300, -8))):
        cap(k, bx + x, by + y, z, -1 if i % 2 else 1, "gh_cap_again" if i % 2 else "gh_cap_out", a, t, n=9)
    for x, y, a, up in ((0.092, -0.050, 30, -1), (0.118, -0.082, 80, 1), (0.105, -0.120, 150, -1), (0.150, -0.105, 210, -1), (0.128, -0.150, 260, 1), (0.176, -0.140, 20, -1), (0.090, -0.168, 100, -1), (0.160, -0.178, 310, 1), (0.200, -0.180, 45, -1)):
        cap(k, x, y, 0, up, "gh_cap_out" if up > 0 else "gh_cap_again", a, n=9)
    k.tube([(-0.300, -0.075, 0.004), (-0.262, 0.030, 0.004)], 0.0038, "yellow", 6)  # 彩笔
    k.tube([(-0.2625, 0.029, 0.004), (-0.2580, 0.0415, 0.004)], 0.0024, "red", 5)


@prop("soda_rolled", "掉出来的一瓶汽水", (None, None, None), "small", "none", far=False)
def _(k):
    """躺在地上，瓶口朝右。"""
    with k.at(0, 0, 0.0335, ry=90, rz=14):
        body = [(0.026, -0.098), (0.0325, -0.092), (0.0325, -0.012), (0.0300, 0.010), (0.0190, 0.044), (0.0135, 0.066), (0.0135, 0.088), (0.0150, 0.090), (0.0150, 0.095), (0.0130, 0.097)]
        k.lathe(0, 0, 0, body, "sky", 16)
        k.lathe(0, 0, -0.084, [(0.0332, 0), (0.0332, 0.066)], P("gh_soda"), 16, cap=(False, False))
        k.lathe(0, 0, 0.0905, [(0.0165, 0), (0.0163, 0.003), (0.0143, 0.0066), (0, 0.0066)], "blue", 14, cap=(True, False))
