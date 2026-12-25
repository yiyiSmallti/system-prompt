"""ChatGPT 的小饰品：左耳上方的银白绳结玫瑰，两只耳坠（银链、淡紫水滴），左手腕的银链和坠子。

    closet.outfit(charms_chatgpt={}, ...)
玫瑰、耳坠跟头走，手链跟左手走。所有小件共用一张色板贴图。
"""
import os
from dataclasses import dataclass

import numpy as np

import dragon as D
import head as H
import mesh
from dragon import bezier, outward, ramp, rgb, tube, unit
from parts import Mat, Part

CHIN = 1.409
# 贴图分区 (u0, v0, u1, v1)：绳、光面银、金、水滴、玫瑰底下的暗面
ROPE, SILVER, GOLD, DROP, UNDER = (.02, .52, .48, .98), (.52, .77, .98, .98), (.52, .52, .72, .73), (.02, .02, .48, .48), (.77, .52, .98, .73)


@dataclass(frozen=True)
class Style:
    rose: bool = True
    earrings: bool = True
    bracelet: bool = True
    at: tuple = (12.0, -3.4, 13.1)       # 玫瑰的中心 (x, d, z)，厘米，头的坐标；要露在头发外面
    face: tuple = (.70, .70, -.06)        # 玫瑰朝哪边
    radius: float = 3.15
    pierce: float = 8.3                  # 耳洞在耳朵下沿离耳甲腔多远
    wrist: float = 55.3                  # 手链离身体中线多少厘米：袖口（54.0）外面一点，套在手腕最细的地方
    silver: str = "#F2F0F7"
    silver_dark: str = "#9B93B3"
    cord: str = "#F6F4FA"
    line: str = "#9A92B0"
    gold: str = "#E7C878"
    gem: str = "#D9CCF6"
    gem_deep: str = "#9F8CDB"
    under: str = "#A49BBF"
    shade: str = "#B9B1D2"
    ink: str = "#575070"


def link(c, along, flat, a, b, r, box=SILVER, seg=8, m=4):
    """一节椭圆链环：中心 c，长轴 along，环面法向 flat，半长 a、半宽 b、丝粗 r。"""
    x = unit(along)
    z = unit(np.asarray(flat, float) - x * (np.asarray(flat, float) @ x))
    y = np.cross(z, x)
    t, p = np.linspace(0, 2 * np.pi, seg + 1), np.linspace(0, 2 * np.pi, m + 1)
    o = np.stack([x * a * np.cos(q) + y * b * np.sin(q) for q in t])
    n = unit(np.stack([x * b * np.cos(q) + y * a * np.sin(q) for q in t]))
    R = np.asarray(c, float) + o[:, None] + (n[:, None] * np.cos(p)[None, :, None] + z * np.sin(p)[None, :, None]) * r
    R[-1], R[:, -1] = R[0], R[:, 0]
    v, f = D.skin_rings(R)
    uv = np.stack(np.broadcast_arrays(box[0] + (box[2] - box[0]) * p / (2 * np.pi), box[1] + (box[3] - box[1]) * (t / (2 * np.pi))[:, None]), -1).reshape(-1, 2)
    v, f = outward(v, f)
    return v, f, uv


def turned(c, axis, rows, seg, box, first=(0, 1, 0)):
    """绕轴的小件：rows 每行（沿轴多远, 半径）。"""
    ax = unit(axis)
    n = unit(np.asarray(first, float) - ax * (np.asarray(first, float) @ ax))
    b = np.cross(ax, n)
    a = np.linspace(0, 2 * np.pi, seg + 1)
    R = np.stack([np.asarray(c, float) + ax * h + (n * np.cos(a)[:, None] + b * np.sin(a)[:, None]) * r for h, r in rows])
    R[:, -1] = R[:, 0]
    v, f = D.skin_rings(R)
    h = np.array([q[0] for q in rows], float)
    h = (h - h[0]) / (h[-1] - h[0])
    uv = np.stack(np.broadcast_arrays(box[0] + (box[2] - box[0]) * a / (2 * np.pi), box[3] - (box[3] - box[1]) * h[:, None]), -1).reshape(-1, 2)
    for e in (0, -1):
        v, f, uv = D.close(v, f, uv, len(rows), seg, e)
    v, f = outward(v, f)
    return v, f, uv


def gather(items):
    n = np.cumsum([0] + [len(i[0]) for i in items])
    return np.concatenate([i[0] for i in items]), [[k + o for k in q] for i, o in zip(items, n) for q in i[1]], np.concatenate([i[2] for i in items])


# ---- 绳结玫瑰 ----------------------------------------------------------------------------------------
def rose(st):
    """外圈五瓣、中圈四瓣，每瓣是两股并排的绳：从前一瓣底下钻出来，绕半圈，再压进下一瓣底下。花心一条绳盘进去。"""
    k = st.radius / 2.75
    n = unit(st.face)
    e2 = unit(np.array([0, 0, 1.0]) - n * n[2])
    e1 = np.cross(e2, n)
    M, items = np.stack([e1, e2, n]), []

    def cord(ang, rad, high, r, rows, seg=5):
        p = np.stack([rad * np.cos(ang), rad * np.sin(ang), high], -1)
        (v, f), uv, _, _ = tube(np.column_stack([p, np.broadcast_to(r, len(p))]), rows, seg, (0, 0, 1), ROPE, cap=(True, True))
        items.append((v, f, uv))
    t = np.linspace(0, 1, 9)
    for K, span, r0, r1, h0, off, w, rows in ((5, 2.05, 1.25, 2.36, .10, 0, .31, 8), (4, 2.25, .62, 1.40, .66, .5, .27, 8)):
        for i in range(K):
            a = off + 2 * np.pi * i / K + span * t
            bow = np.sin(np.pi * np.clip(t * .92 + .10, 0, 1)) ** .75
            rad = r0 + (r1 - r0) * bow
            high = h0 + .30 + .34 * np.sin(np.pi * (t * .9 + .02)) - .50 * ramp(t, .35, 0) - .16 * ramp(t, .75, 1)
            cord(a, rad, high, w, rows)
            cord(a + .05, rad - w * 1.62, high + w * .45, w * .95, rows)
    q = np.linspace(0, 1, 26)
    cord(.4 + q * 2 * np.pi * 1.75, .74 - .62 * q ** .9, 1.10 + .30 * q, .22 - .04 * q, 20)
    # 底托：花瓣缝里看进去是暗的
    items.append(turned(np.zeros(3), (0, 0, 1.0), [(-.10, 2.0), (.10, 1.95), (.55, 1.35), (.80, .5)], 14, UNDER, (1.0, 0, 0)))
    # 背面从脑后看得见：一片银托，绕一圈绳
    items.append(turned(np.zeros(3), (0, 0, -1.0), [(.02, 2.02), (.30, 1.75), (.52, 1.0), (.60, .3)], 14, SILVER, (1.0, 0, 0)))
    q = np.linspace(0, 2 * np.pi, 17)
    cord(q, np.full(17, 1.30), np.full(17, -.42), .24, 14, seg=5)
    v, f, uv = gather(items)
    v = np.array(st.at) + v * k @ M
    # 从花底下垂两根细绳到耳朵后面，末端各一个小结
    tail = []
    for dx, l, w in ((-.55, 2.9, .13), (.45, 3.5, .13)):
        a = np.array(st.at) + (e1 * dx + e2 * -1.9 - n * .35) * k
        b = a + np.array([.10 * np.sign(dx), -.25, -l])
        (tv, tf), tu, _, _ = tube(np.column_stack([bezier(a, (a + b) / 2 + n * .25, b, 6), np.full(6, w)]), 6, 6, (0, 1, 0), ROPE, cap=(True, True))
        tail += [(tv, tf, tu), turned(b, (0, 0, -1.0), [(-.22, .08), (-.08, .21), (.12, .23), (.36, .15), (1.15, .19), (1.25, .10)], 7, SILVER)]
    tv, tf, tu = gather(tail)
    return (v, f, uv), (tv, tf, tu)


# ---- 坠子 --------------------------------------------------------------------------------------------
def drop(c, down, size=1.0, out=(0, 1, 0)):
    """金托、银管、淡紫水滴，从 c 往 down 挂。水滴六面、上细下鼓。返回 (部件列表, 全长)。"""
    down, s = unit(down), size
    at = lambda h: np.asarray(c, float) + down * h * s
    R = lambda rows: [(h * s, r * s) for h, r in rows]
    return [turned(at(0), down, R([(0, .07), (.05, .26), (.17, .28), (.24, .15)]), 8, GOLD, out),
            turned(at(.22), down, R([(0, .13), (.10, .17), (.95, .15), (1.02, .20), (1.12, .20), (1.18, .10)]), 8, SILVER, out),
            turned(at(1.34), down, R([(0, .06), (.30, .17), (1.15, .30), (1.75, .40), (2.20, .33), (2.62, .04)]), 6, DROP, out)], 3.96 * s


def chain(c, down, n, pitch, a, b, r, out=(0, 1, 0)):
    """n 节链环往 down 挂，一节正一节侧。"""
    down = unit(down)
    side = np.cross(down, unit(out))
    return [link(np.asarray(c, float) + down * pitch * (i + .5), down, out if i % 2 else side, a, b, r) for i in range(n)]


def earring(st):
    """左耳的那只，局部厘米 (x, d, z)：小环穿过耳朵下沿，两节链，再是坠子。"""
    p = D.ear_point(st.pierce, np.interp(st.pierce, (3.5, 5.7, 8.1, 10.4), (-1.02, -.16, .98, 2.16)) + .20)
    p = (p - [0, 0, CHIN]) * [100, -100, 100]
    q = p + np.array([0, 0, -.20])
    items = [link(q, (0, 0, 1.0), (1.0, -.9, 0), .42, .34, .07, seg=10)]
    c = q + np.array([0, 0, -.36])
    items += chain(c, (0, 0, -1.0), 3, .40, .27, .16, .055, (.7, .7, 0))
    c = c + np.array([0, 0, -1.22])
    body, l = drop(c, (0, 0, -1.0), 1.0, (.7, .7, 0))
    return items + body, p, c, l


# ---- 手链 --------------------------------------------------------------------------------------------
def bracelet(st):
    """世界坐标厘米。T 姿里手臂水平，坠子朝手心下方斜着；手一垂下来它正好竖直。"""
    x0, cy, cz, ry, rz = st.wrist, 1.30, 128.05, 3.85, 2.15
    n = 22
    a = np.linspace(0, 2 * np.pi, 721)
    q = np.stack([-ry * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .85, rz * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .85], -1)
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    a = np.interp((np.arange(n) - n * .25 + round(n * .75)) % n / n * l[-1], l, a)
    P = np.stack([x0 - .30 * np.sin(a) + .16 * np.cos(2 * a), cy + np.interp(a, np.linspace(0, 2 * np.pi, 721), q[:, 0]), cz + np.interp(a, np.linspace(0, 2 * np.pi, 721), q[:, 1])], -1)
    T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    O = unit((P - [x0, cy, cz]) * [0, ry ** -2, rz ** -2])
    items = [link(P[i], T[i], O[i] if i % 2 else np.cross(T[i], O[i]), .57, .25, .075, seg=6, m=3) for i in range(n)]
    i = int(np.argmax(P[:, 1] - .3 * P[:, 2]))                                  # 手垂下来时在手掌后缘，侧面背面都看得见
    down = unit([np.sin(np.radians(68)), .13, -np.cos(np.radians(68))])         # 往后让开一点，不贴着小指
    c = P[i] + np.array([.12, .16, -.10])
    hang = chain(c, down, 3, .42, .28, .16, .055)
    c2 = c + down * 1.30
    body, l = drop(c2, down, .92)
    return items, hang + body, c, c2, c2 + down * l


def build(b=None, st=None):
    st = st or Style()
    out = []

    def head(name, item, springs=()):
        v, f, uv = item
        out.append(Part(name, H.world(v, CHIN), mesh.flip(f), "charm_cg", uv, .0008, st.ink, bones={"Head": np.ones(len(v)) if not springs else np.zeros(len(v))}, springs=list(springs)))
    feel = lambda r, lim: dict(kind="ribbon", stiff=.30, drag=.28, gravity=.55, radius=r, limit=lim)
    w3 = lambda q: H.world(np.asarray(q, float), CHIN)
    if st.rose:
        a, t = rose(st)
        head("charm_rose", a)
        z = t[0][:, 2]
        top, low = np.array(st.at) + [0, 0, -1.9], np.array([*t[0][z < z.min() + .3][:, :2].mean(0), z.min()])
        k = ramp(z, top[2] - .1, top[2] - 1.2)
        head("charm_rose_cord", t, [dict(name="charm_rose", parent="Head", points=[tuple(map(float, w3(x))) for x in (top, low)], w={0: k}, feel=feel(.006, 30))])
        out[-1].bones = {"Head": 1 - k}
    if st.earrings:
        items, p, c, l = earring(st)
        v, f, uv = gather(items)
        ends = [p, c, c + np.array([0, 0, -l])]
        s = v[:, 2]
        k0, k1 = ramp(s, p[2] + .1, p[2] - .5), ramp(s, c[2] + .35, c[2] - .15)
        for sg, tag in ((1, "l"), (-1, "r")):
            V, F = (v, f) if sg > 0 else mesh.mirror_x(v, f)
            head("charm_ear_" + tag, (V, F, uv.copy()), [dict(name="earring_" + tag, parent="Head", points=[tuple(map(float, w3(np.array(x) * [sg, 1, 1]))) for x in ends],
                                                              w={0: k0 * (1 - k1), 1: k1}, feel=feel(.006, 40))])
            out[-1].bones = {"Head": (1 - k0) * (1 - k1)}
    if st.bracelet:
        ring, hang, a, m, z = bracelet(st)
        v, f, uv = gather(ring)
        out.append(Part("charm_bracelet", v * .01, f, "charm_cg", uv, .0006, st.ink, bones={"LeftHand": np.ones(len(v))}))
        v, f, uv = gather(hang)
        t = (v - a) @ unit(z - a)
        l = np.linalg.norm(m - a)
        k = ramp(t, l - .3, l + .2)
        out.append(Part("charm_wrist", v * .01, f, "charm_cg", uv, .0006, st.ink, bones={"LeftHand": np.zeros(len(v))},
                        springs=[dict(name="charm_wrist", parent="LeftHand", points=[tuple(map(float, x * .01)) for x in (a, m, z)], w={0: 1 - k, 1: k}, feel=feel(.006, 55))]))
    return out


def paint(st, path, n=512):
    from PIL import Image
    img = np.ones((n, n, 3), np.float32) * rgb(st.silver)

    def area(box):
        x0, x1, y0, y1 = int(box[0] * n) - 5, int(box[2] * n) + 5, int((1 - box[3]) * n) - 5, int((1 - box[1]) * n) + 5
        Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        return (slice(y0, y1), slice(x0, x1)), ((X + .5) / n - box[0]) / (box[2] - box[0]), np.clip((1 - (Y + .5) / n - box[1]) / (box[3] - box[1]), 0, 1)

    def fill(at, base, *layers):
        col = np.ones((*layers[0][0].shape, 3), np.float32) * rgb(base)
        for m, c in layers:
            col = col + (rgb(c) - col) * np.clip(m, 0, 1)[..., None]
        img[at] = col
    at, u, v = area(ROPE)                                                       # 绳：u 从朝外那面起绕一圈，往两边翻下去就暗，股与股之间才分得开
    c = np.cos((u - .03) * 2 * np.pi)
    fill(at, st.cord, (ramp(c, .42, .34), st.silver_dark), (ramp(c, -.05, -.14), st.under), (.8 * ramp(np.minimum(v, 1 - v), .13, .05), st.silver_dark), (.8 * ramp(c, .93, .96), "#FFFFFF"))
    at, u, v = area(SILVER)
    c = np.cos(u * 2 * np.pi - .6)
    fill(at, st.silver, (.85 * ramp(c, -.30, -.42), st.silver_dark), (.9 * ramp(c, .72, .80), "#FFFFFF"), (.6 * ramp(np.abs(v - .14), .035, .015), st.line))
    at, u, v = area(GOLD)
    c = np.cos(u * 2 * np.pi - .6)
    fill(at, st.gold, (.8 * ramp(c, -.2, -.3), "#B98A4C"), (.9 * ramp(c, .75, .82), "#FFF3CC"))
    at, u, v = area(DROP)                                                       # 水滴：每面一个深浅，下半截深，左上一块高光
    q = np.floor(u * 6 + 1e-4) % 6
    face = np.array([.10, .45, .75, .55, .20, .0], np.float32)[q.astype(int)]
    fill(at, st.gem, (.6 * ramp(v, 1.0, .82), "#FFFFFF"), (.75 * face, st.gem_deep), (.55 * ramp(v, .40, .10), st.gem_deep), (.7 * ramp(np.abs(v - .28 - .1 * (u * 6 % 1)), .05, .035), "#EFE8FF"),
         (.95 * ((q == 0) | (q == 5)) * ramp(np.abs(v - .62), .16, .14) * ramp(np.abs(u * 6 % 1 - .5), .30, .22), "#FFFFFF"), (.6 * ramp(np.abs((u * 6) % 1 - .5), .455, .485), "#FBF8FF"))
    at, u, v = area(UNDER)
    fill(at, st.under, (.4 * ramp(v, .3, 1), "#857CA2"))
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"charm_cg": Mat("#FFFFFF", st.shade, paint(st, texdir + "/charm_cg.png"), kind="metal", edge=.42)}
