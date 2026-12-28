"""神社长桌饭挂灯串的竹竿。约定同 props_a；竹节的印刷面用图集 G 里的 gd_bamboo。"""

import math
from mathutils import Vector
from kit import C, P, S, T, rrect
from props_a import prop

SIN, COS = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))


@prop("pole_bamboo", "挂灯串的竹竿", (None, None, 2.52), "mid", "cylinder", keep="xy")
def _(k):
    """一根毛竹插在压满石子的铁皮桶里。竿头的铁圈正好在桶的中心上面，离地 2.5 米，灯串两头挂在这里。"""
    r = k.rng
    k.solid(0, 0, 0, 0.34, 0.34, 0.31)
    k.solid(0, 0, 0.31, 0.06, 0.06, 2.15)
    # 铁皮桶
    k.lathe(
        0, 0, 0,
        [(0.128, 0), (0.128, 0.010), (0.132, 0.012), (0.166, 0.286), (0.172, 0.290), (0.172, 0.300), (0.163, 0.304), (0.159, 0.294), (0.150, 0.230)],
        T("t_zinc"), 18, cap=(True, False), f=1, fn=9,
        on=[C("steel_d"), None, None, C("steel"), C("steel"), C("steel"), C("steel"), C("steel_d")],
    )
    for z in (0.080, 0.200):
        q = 0.132 + 0.034 * (z - 0.012) / 0.274
        k.lathe(0, 0, z, [(q - 0.001, 0), (q + 0.005, 0.005), (q + 0.005, 0.009), (q, 0.014)], "steel", 18, cap=(False, False))
    # 提手搭在桶沿上，两头各一个耳朵
    for s in (-1, 1):
        k.box(s * 0.166, 0, 0.238, 0.020, 0.050, 0.044, "steel_d", 0.003)
    k.tube([(0.176 * COS(a), -0.030 - 0.150 * SIN(a), 0.262 - 0.120 * SIN(a)) for a in range(0, 181, 15)], 0.0042, "steel", 5)
    # 石子
    k.lathe(0, 0, 0.236, [(0.152, 0), (0.090, 0.016), (0, 0.022)], "grey_d", 14, cap=(False, False), f=1, fn=7)
    for i in range(26):
        a, d = 137.5 * i, 0.030 + 0.108 * math.sqrt((i + 0.5) / 26)
        s = r.uniform(0.016, 0.027)
        with k.at(d * COS(a), d * SIN(a), 0.254 - 0.10 * max(0, d - 0.08) + r.uniform(0, 0.006), rz=r.uniform(0, 360), rx=r.uniform(-20, 20)):
            k.ball(0, 0, 0, s, r.choice(("grey", "grey_l", "stone", "offwhite", "steel")), 6, 4, sz=r.uniform(0.55, 0.8))
    # 竹竿：微微有点弓，节越往上越密一点，竿越往上越细
    top = 2.478
    at = lambda z: Vector((0.030 * math.sin(math.pi * z / top), 0.012 * math.sin(2 * math.pi * z / top), z))
    rad = lambda z: 0.0215 - 0.0065 * z / top
    zs, z, step = [0.225], 0.225, 0.205
    while z < top - 0.16:
        z += step
        step += 0.022 if z < 1.2 else -0.018
        zs.append(z)
    zs[-1] = top
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        m, u = (a + b) / 2, r.uniform(0, 0.78)
        k.tube([at(a), at(m), at(b)], [rad(a) * 1.02, rad(m) * 0.97, rad(b) * 1.02], P("gd_bamboo", (u, 0.27, u + 0.22, 0.76)), 10, caps=False, f=1, fn=5, roll=r.uniform(0, 360))
    for q in zs[1:-1]:
        k.tube([at(q - 0.007), at(q - 0.002), at(q + 0.002), at(q + 0.006)], [rad(q) * 1.03, rad(q) * 1.17, rad(q) * 1.17, rad(q) * 1.03], "straw", 10, caps=False)
    # 竿头：锯平的口，里面是空的
    e = at(top)
    k.lathe(e.x, e.y, top - 0.002, [(rad(top) * 1.02, 0), (rad(top) * 0.98, 0.003), (rad(top) * 0.66, 0.003), (rad(top) * 0.60, -0.030), (0, -0.031)], "cream", 10, cap=(False, False))
    # 红白两色的绳子在竿头下面缠几圈，把铁圈绑牢
    n = 48
    for c, ph in (("red", 0), ("white", 180)):
        pts = []
        for i in range(n + 1):
            t = i / n
            q = top - 0.205 + 0.105 * t
            p, w = at(q), rad(q) + 0.0034
            a = 360 * 5.5 * t + ph
            pts.append((p.x + w * COS(a), p.y + w * SIN(a), q))
        k.tube(pts, 0.0042, c, 4)
    p = at(top - 0.100)
    for s, l in ((1, 0.105), (-1, 0.080)):  # 垂下来的两个绳头
        k.tube([(p.x + s * 0.006, p.y - rad(top) - 0.004, p.z), (p.x + s * 0.024, p.y - 0.034, p.z - l * 0.45), (p.x + s * 0.019, p.y - 0.036, p.z - l)], 0.0040, "red" if s > 0 else "white", 5)
        k.lathe(p.x + s * 0.019, p.y - 0.036, p.z - l - 0.026, [(0.0085, 0), (0.0075, 0.016), (0.0042, 0.028)], "red" if s > 0 else "white", 7, cap=(True, False))
    # 铁圈：一根粗铁丝从竿头里伸出来弯成的
    k.tube([(e.x, e.y, top - 0.034), (e.x, e.y, top + 0.002), (0, 0, top + 0.010)], 0.0030, "steel_d", 5)
    k.ring(0, 0, 2.500, 0.0165, 0.0034, "steel_d", 14, 6, axis="y", f=1)
    k.hook(0, 0, 2.500)


@prop("crate_low", "倒扣的矮木箱", (None, None, 0.25), "small", far=False)
def _(k):
    """箱底朝上当小桌子：五条木板的面，两圈侧板，四个角柱。"""
    r = k.rng
    w, d, h, t = 0.500, 0.360, 0.250, 0.016
    n, gap = 5, 0.008
    b = (d - gap * (n - 1)) / n
    for i in range(n):
        k.box(r.uniform(-0.003, 0.003), -d / 2 + b / 2 + i * (b + gap), h - t, w, b, t, r.choice((T("t_wood"), T("t_wood_l"))) if i % 2 else T("t_wood_l"), 0.003)
    for z, q in ((0.016, 0.088), (0.126, 0.092)):
        for s in (-1, 1):
            k.box(0, s * (d / 2 - t / 2 - 0.004), z, w - 0.010, t, q, T("t_wood") if z < 0.1 else T("t_wood_l"), 0.003)
            k.box(s * (w / 2 - t / 2 - 0.004), 0, z, t, d - 0.044, q, T("t_wood") if z < 0.1 else T("t_wood_l"), 0.003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(sx * (w / 2 - 0.040), sy * (d / 2 - 0.040), 0, 0.034, 0.034, h - t, "wood_d", 0.003)
            # 面板上的钉头
            for i in (0, n - 1):
                k.box(sx * (w / 2 - 0.040), sy * (d / 2 - b / 2), h - 0.0005, 0.007, 0.007, 0.0018, "steel_d", 0)


@prop("phone_flat", "搁着的手机", (None, None, 0.0092), "small", "none", far=False)
def _(k):
    """平躺着，屏幕朝上，亮着。上沿朝后。"""
    PW, PH = 0.0704, 0.1415
    with k.at(0, -PH / 2, 0.0043, rx=-90):
        k.plate(rrect(PW, PH, 0.0100, 4, 0, PH / 2), -0.0043, 0.0043, "white", 0.0016)
        k.decal("f", 0, -0.0046, PH / 2, 0.0640, 0.1340, "black", poly=rrect(1, 1, 0.10, 3))
        with k.lit(0.90):
            k.decal("f", 0, -0.0049, PH / 2, 0.0612, 0.1300, S("ph_screen"))
        k.box(PW / 2 + 0.0004, 0, 0.1010, 0.0016, 0.0034, 0.0110, "steel", 0, "l")
        [k.box(-PW / 2 - 0.0004, 0, z, 0.0016, 0.0034, 0.0088, "steel", 0, "r") for z in (0.0960, 0.1080)]
    k.lamp(0, 0, 0.05, "#CFE6FF", 0.6)


@prop("beacon_cap", "熄着的塔灯", (None, None, 0.19), "small", "none", far=False)
def _(k):
    """第零基站塔尖的灯没亮的样子：扣在灯泡外面的暗红玻璃罩。"""
    k.lathe(0, 0, 0, [(0.0920, 0), (0.0940, 0.0500), (0.0920, 0.1050), (0.0770, 0.1500), (0.0450, 0.1800), (0.0100, 0.1900)], "red_d", 14, cap=(True, True))
