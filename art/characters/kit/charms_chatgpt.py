"""ChatGPT 的小饰品：左耳上方的绳结花，花底下垂着珠链、紫晶和流苏；右耳一只珠链紫晶的耳坠；左手腕的银链和坠子。

    closet.outfit(charms_chatgpt={}, ...)
绳结花是画里那一朵（art/chatgpt/rose.jpg）按外形剪下来铺在鼓起的面上，绳子亮的地方高、缝里低。花、耳坠跟头走，手链跟左手走。所有小件共用一张贴图。
"""
import functools
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, distance_transform_edt, gaussian_filter, label

import art_chatgpt as ART
import dragon as D
import head as H
import mesh
from dragon import outward, ramp, rgb, unit
from parts import Mat, Part

CHIN = 1.409
# 贴图分区 (u0, v0, u1, v1)：流苏、光面银、金、水晶、花底下的暗面、花
TASSEL, SILVER, GOLD, DROP, UNDER, ROSE = (.02, .52, .48, .98), (.52, .77, .98, .98), (.52, .52, .72, .73), (.02, .02, .48, .48), (.77, .52, .98, .73), (.515, .015, .985, .485)
BOX, BIG = (880, 484, 1100, 704), 31.2                                         # 花在 rose.jpg 里的方框，一厘米几个像素


@dataclass(frozen=True)
class Style:
    rose: bool = True
    earrings: bool = True
    bracelet: bool = True
    at: tuple = (11.1, -.2, 13.3)         # 花的中心 (x, d, z)，厘米，头的坐标；要露在头发外面
    face: tuple = (.70, .71, .03)         # 花朝哪边
    pierce: float = 8.3                  # 耳洞在耳朵下沿离耳甲腔多远
    wrist: float = 55.3                  # 手链离身体中线多少厘米：袖口（54.0）外面一点，套在手腕最细的地方
    silver: str = "#F2F0F7"
    silver_dark: str = "#A79FC2"
    line: str = "#9A92B0"
    gold: str = "#E7C878"
    gem: str = "#C9A9FA"
    gem_deep: str = "#7A48DC"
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


# ---- 绳结花 ------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def flower():
    """(图, 花占的地方)，像素都是 rose.jpg 的；底下垂的珠链不算。"""
    a = np.asarray(Image.open(ART.HERE + "/rose.jpg").convert("RGB"), np.float32) / 255
    on = a[..., 1] - np.maximum(a[..., 0], a[..., 2]) < .08
    on[693:] = False
    lab, _ = label(on)
    on = lab == np.bincount(lab.ravel())[1:].argmax() + 1
    return a, distance_transform_edt(gaussian_filter(on.astype(np.float32), 1.5) > .5) > 0


def rose(st):
    """照外形剪的一片，中间鼓起来，绳子高、缝里低；背后一块托。返回 (点, 面, uv, 法线)。"""
    from scipy.spatial import Delaunay
    from skimage.measure import approximate_polygon, find_contours
    a, on = flower()
    c = np.array([(BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2])
    rim = approximate_polygon(max(find_contours(gaussian_filter(on.astype(float), 2), .5), key=len), 1.6)[:-1, ::-1]
    rim = rim if np.sum(rim[:, 0] * np.roll(rim[:, 1], -1) - np.roll(rim[:, 0], -1) * rim[:, 1]) < 0 else rim[::-1]      # 绕的方向和正面那些三角一致
    gx, gy = np.meshgrid(np.arange(BOX[0], BOX[2], 15.0), np.arange(BOX[1], BOX[3], 13.0))
    gx[1::2] += 7.5
    far = distance_transform_edt(on)
    q = np.stack([gx.ravel(), gy.ravel()], -1)
    P = np.concatenate([rim, q[far[tuple(np.minimum(np.round(q[:, ::-1]).astype(int), 1253).T)] > 7]])
    F = Delaunay(P).simplices
    m = np.round(P[F].mean(1)[:, ::-1]).astype(int)
    F = F[on[m[:, 0], m[:, 1]]]
    xy, nb = (P - c) / BIG * [-1, -1], len(rim)                                       # 正对着花看：横着往她右手边是正
    high = gaussian_filter(a @ ART.LUM, 3.5)[tuple(np.round(P[:, ::-1]).astype(int).T)]
    h = 1.05 * np.sqrt(np.clip(1 - (np.linalg.norm(xy, axis=1) / 3.4) ** 2, .02, 1)) + .75 * (np.clip(high, .55, .95) - .80)
    h[:nb] = 0
    rows = [np.column_stack([xy, h]), np.column_stack([xy[:nb] * .97, np.full(nb, -.30)]), np.column_stack([xy[:nb] * .55, np.full(nb, -.62)]), [[0, 0, -.68]]]
    o = [0, len(P), len(P) + nb, len(P) + 2 * nb]
    f = [list(map(int, k)) for k in F]
    way = np.cross(np.column_stack([xy[F[:, 1]] - xy[F[:, 0]], np.zeros(len(F))]), np.column_stack([xy[F[:, 2]] - xy[F[:, 0]], np.zeros(len(F))]))[:, 2]
    f = [k if w > 0 else k[::-1] for k, w in zip(f, way)]
    for i, j in ((0, 1), (1, 2)):
        f += [[o[i] + k, o[i] + (k + 1) % nb, o[j] + (k + 1) % nb, o[j] + k] for k in range(nb)]
    f += [[o[2] + k, o[2] + (k + 1) % nb, o[3]] for k in range(nb)]
    n = unit(st.face)
    e2 = unit(np.array([0, 0, 1.0]) - n * n[2])
    M = np.stack([np.cross(e2, n), e2, n])
    v = np.concatenate(rows)
    p = np.concatenate([c + (rim - c) * .97, P[nb:], c + (rim - c) * .88, c + (rim - c) * .55, c[None]])      # 侧壁和背面取绳子上的颜色，别取到画里的描边
    uv = np.stack([ROSE[0] + (p[:, 0] - BOX[0]) / (BOX[2] - BOX[0]) * (ROSE[2] - ROSE[0]), ROSE[3] - (p[:, 1] - BOX[1]) / (BOX[3] - BOX[1]) * (ROSE[3] - ROSE[1])], -1)
    v = np.array(st.at) + v @ M
    ring = np.where(np.arange(len(P)) < nb, .30, .09)[:, None]                         # 最外一圈多往外张，描边才包得住
    out = np.concatenate([np.tile(n, (len(P), 1)) * .8 + np.column_stack([xy, np.zeros(len(P))]) @ M * ring, np.tile(-n, (len(p) - len(P), 1))])      # 明暗照整朵花的朝向，不一格一格地碎
    return (*outward(v, f), uv, unit(out))


def beads(c, down, n, pitch, r, out=(0, 1, 0), seg=6):
    """一串珠子：一个个小鼓肚连着。返回 (部件, 全长)。"""
    return turned(c, down, [(i * pitch + h * pitch, r * k) for i in range(n) for h, k in ((0, .38), (.26, .95), (.74, .95))] + [(n * pitch, r * .3)], seg, SILVER, out), n * pitch


def gem(c, down, tall, r, out=(0, 1, 0)):
    return turned(c, down, [(0, .02), (tall * .44, r), (tall, .02)], 6, DROP, out)


def ball(c, down, r, out=(0, 1, 0)):
    return turned(c, down, [(0, r * .3), (r * .5, r * .87), (r * 1.5, r * .87), (r * 2, r * .3)], 7, SILVER, out)


def pendant(st):
    """花底下垂的一串：珠链、一颗大珠、紫晶、小珠、流苏。返回 (部件列表, 上中下三个点)。"""
    n = unit(st.face)
    a, down = np.array(st.at) + [0, 0, -3.05] + n * .25, (0, 0, -1.0)
    go = lambda h: a + np.array([0, 0, -h])
    string, l = beads(a, down, 13, .37, .24, n)
    items = [string, ball(go(l - .04), down, .27, n), gem(go(l + .46), down, 2.5, .80, n), ball(go(l + 2.9), down, .26, n)]
    h = l + 3.3
    items.append(turned(go(h), down, [(0, .16), (.08, .30), (.42, .34), (1.3, .50), (2.75, .66), (2.95, .60), (2.95, .05)], 12, TASSEL, n))
    return items, (a, go(l + .3), go(h + 2.95))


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
    """右耳的那只（照左边做，再镜过去）：小环穿过耳朵下沿，一串珠子，一颗紫晶。返回 (部件列表, 上中下三个点)。"""
    p = D.ear_point(st.pierce, np.interp(st.pierce, (3.5, 5.7, 8.1, 10.4), (-1.02, -.16, .98, 2.16)) + .20)
    p = (p - [0, 0, CHIN]) * [100, -100, 100]
    q, down, out = p + np.array([0, 0, -.20]), (0, 0, -1.0), (.7, .7, 0)
    string, l = beads(q + [0, 0, -.30], down, 6, .33, .17, out)
    c = q + np.array([0, 0, -.30 - l])
    return [link(q, down, (1.0, -.9, 0), .42, .34, .07, seg=10), string, ball(c, down, .20, out), gem(c + [0, 0, -.36], down, 2.7, .76, out)], (p, c, c + np.array([0, 0, -2.8]))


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
    feel = lambda r, lim: dict(kind="ribbon", stiff=.30, drag=.28, gravity=.55, radius=r, limit=lim)

    def hung(name, items, ends, chain, side=1):
        """挂着的一串：上中下三个点两节链，最上头一点点跟着头。"""
        v, f, uv = gather(items)
        k0, k1 = ramp(v[:, 2], ends[0][2] + .1, ends[0][2] - .5), ramp(v[:, 2], ends[1][2] + .4, ends[1][2] - .2)
        if side < 0:
            v, f = mesh.mirror_x(v, f)
        pts = [tuple(map(float, H.world(np.array(x, float) * [side, 1, 1], CHIN))) for x in ends]
        out.append(Part(name, H.world(v, CHIN), mesh.flip(f), "charm_cg", uv, .0007, st.ink, bones={"Head": 1 - k0}, springs=[dict(name=chain, parent="Head", points=pts, w={0: k0 * (1 - k1), 1: k0 * k1}, feel=feel(.006, 40))]))
    if st.rose:
        v, f, uv, n = rose(st)
        out.append(Part("charm_rose", H.world(v, CHIN), mesh.flip(f), "charm_cg", uv, .0009, st.ink, bones={"Head": np.ones(len(v))}))
        out[-1].normals = np.stack([n[:, 0], -n[:, 1], n[:, 2]], -1)
        hung("charm_rose_cord", *pendant(st), "charm_rose")
    if st.earrings:
        hung("charm_ear_r", *earring(st), "earring_r", -1)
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


def paint(st, path, n=1024):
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
    at, u, v = area(TASSEL)                                                     # 流苏：一根根竖着的线，两边、上头扎紧的地方和底下一圈暗
    k = np.cos(u * 2 * np.pi * 12 + .6 * np.sin(v * 5))
    fill(at, st.silver, (.55 * ramp(k, -.2, -.75), st.silver_dark), (.8 * ramp(k, .55, .85), "#FFFFFF"), (.45 * ramp(np.cos(u * 2 * np.pi), .1, -.7), st.silver_dark), (.7 * ramp(np.abs(v - .86), .02, .008), st.under), (.5 * ramp(v, .10, .02), st.silver_dark))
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
    a, on = flower()                                                            # 花：画里那一朵，外形以外接着用边上的颜色
    i = distance_transform_edt(~binary_erosion(on, iterations=2), return_distances=False, return_indices=True)
    c = ART.Layer.clean(a[tuple(i)])
    hole = np.clip((gaussian_filter(a[..., 1] - a[..., 0], 1.0) + .004) / .02, 0, 1)[tuple(i)][..., None]      # 绳子之间透出来的绿底：补成后面头发的淡紫
    c = (c * (1 - hole) + rgb("#B6AADD") * hole)[BOX[1]:BOX[3], BOX[0]:BOX[2]]
    x0, y0, w = round(ROSE[0] * n), round((1 - ROSE[3]) * n), round((ROSE[2] - ROSE[0]) * n)
    img[y0:y0 + w, x0:x0 + w] = np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype("uint8")).resize((w, w), Image.LANCZOS), np.float32) / 255
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"charm_cg": Mat("#FFFFFF", st.shade, paint(st, texdir + "/charm_cg.png"), kind="metal", edge=.42)}
