"""男女主角周末穿的：卡其工装夹克敞着穿，里面白色长 T 恤，脖子上挂白色大耳机，一根线垂到腰；都是白色厚底运动鞋。
女款下面是黑色工装短裤（两侧立体袋、垂带）配不透的黑色连裤袜，男款是黑色长裤，裤脚堆在鞋面上。

    w = closet.outfit(jackets=dict(st=JACKET["male"]), tops=dict(st=TEE["male"]), trousers=dict(st=LEGS["male"]), footwear=SHOES["male"], ...)
    w.parts = dressed(w.parts, "male")
    gear.wear(w, small("male", w.parts))                      # 耳机、线、下摆的织带：贴着穿好的衣服量，挪过腰线以后再做

设定图里女款的短裤只到大腿根，这里做长到膝盖上面一掌。
"""
from dataclasses import dataclass, replace

import numpy as np

import cast
import dress
import footwear
import gear as G
import jackets
import parts as PT
import stage
import tops
import trousers
from gear import smooth, step, unit, way

for _k in ("player_female", "player_male"):                                  # 硬物的变形按主角自己的体型除
    cast.SHAPE.setdefault(_k, stage.WHO[_k].shape)

KHAKI = jackets.Style(
    main="#BCA795", deep="#86746A", inside="#93816F", stitch="#8C7A6C", metal="#C8BCA8", button="#8E7D6C", shade="#CFC8D6", ink="#3A2E34",
    bottom=80.5, hem=4.6, hem_kind="band", wide=3.2, bulk=1.3, flare=.3, blouse=1.2, drop=1.0, spread=24, arm=1.7, puff=2.0, end=44.4, cuff=5.2, cuff_kind="band", crush=1.8, fold=1.1, slouch=1.0,
    front="button", placket=2.8, edge=((76, 11.8), (90, 11.0), (104, 10.0), (115, 9.2), (124, 8.6), (131.4, 8.1)), buttons=(82.8, 91.5, 100.0, 108.5, 117.0),
    collar="fold", collar_h=3.1, fall=1.35, wing=((5.1, -1.9, 2.0), (4.9, -1.6, .8)), snap=True, calm=(2,), cord=False, pockets=(("flap", .8, 25.0, 8.8, 12.2, 0),), welts=(("cut", (8.6, 4.0), (5.8, 13.0)),), yoke=124.5)
JACKET = dict(female=KHAKI, male=replace(KHAKI, bottom=76.0, buttons=(78.3, 90.0, 101.0, 109.5, 117.5), welts=(("cut", (7.6, 8.5), (6.0, 23.0)),), pockets=(("flap", .8, 29.4, 8.8, 10.2, 0),), princess=11.5))    # 下摆那几截挪腰线时会压扁，先拉长

WHITE = replace(tops.TEE, main="#FBFAFD", vary=2, hem_z=84.2, boxy=.8, loose=.15, ease=.95, fold=1.7, vee=133.0, tail=.8, thick=.2, bare=0, end=24.5, slack=.9)
TEE = dict(female=WHITE, male=replace(WHITE, vee=132.6, hem_z=80.8, boxy=.55, loose=0.))

LEGS = dict(female=trousers.wear("#34333A", cut="shorts", press=0, hem=.565, tilt=.004, slack=.4, cloth="twill", band="button", pockets="slant", cargo=True, trim=.02, fine=True, stitch="#55535E", sock=None),
            male=trousers.wear("#36353B", cut="uniform", press=.35, hem=.080, tilt=.012, loose=1.0, slack=.8, fold=1.6, band="button", pockets="slant", fine=True, stitch=None, sock="#2B2A30"))
PALE = dict(base="#F8F7FB", cap="#F3F2F8", lace="#FDFCFE", solec="#F5F4F9", tread="#CFCBDD", shade="#CBC8E1")
TIGHTS = footwear.tights("#393438", .05)
SHOES = dict(female=dict(st=replace(footwear.SNEAKER, wide=1.12, **PALE), build=dict(socks=TIGHTS), mats=dict(socks=TIGHTS)),
             male=dict(st=replace(footwear.court("#F8F7FB", "#EFEDF6"), wide=1.10, cap="#F3F2F8", lace="#FDFCFE", solec="#F5F4F9", tread="#CFCBDD", lining="#D5D2E2", trim="#ECEAF4", thread="#D8D5E6", outsole=.6)))


def moved(p, v):
    """改了形，法线只把形变带来的那点差加上去：原来的法线是抹匀过的，重算会露出一格格的面。"""
    n = p.normals if p.normals is None else np.asarray(p.normals) + PT.normals(v, p.f) - PT.normals(p.v, p.f)
    return replace(p, v=v, normals=n if n is None else unit(n))


def tailed(parts, pull, low, arch):
    """T 恤后片往下垂一截，从夹克后摆底下露出一道白边，前片下沿两头往上收一点。夹克后摆中间往上提 arch 厘米：
    设定图就是中间高，白边也就不用垂得比前摆低，正面从两腿中间看不到它。"""
    out = []
    for p in parts:
        if p.name in ("tops", "jacket"):
            v = np.array(p.v, float)
            x, y, z = v.T * 100
            mid = .01 * np.clip(1 - (x / 16) ** 2, 0, 1) * (np.abs(x) < 20)
            if p.name == "jacket":
                v[:, 2] += arch * mid * step((y - 3) / 6) * step((106 - z) / 18)
            else:
                k = mid * step((y - 1) / 7) * step((97 - z) / 15)
                v[:, 1:] -= np.stack([pull * k, low * k], -1)                 # 往下的同时往腿上收一点，不然侧面看从夹克后面撅出来
                v[:, 2] += .012 * np.clip(x / 13, -1, 1) ** 2 * step((3 - y) / 6) * step((97 - z) / 12)
            p = moved(p, v)
        out.append(p)
    return out


def hollow(parts):
    """夹克盖着看不见的几块去掉：T 恤的腰侧和后腰、夹克腰背的里子。举手、跑步时夹克往里折，它们会从外面顶出来。门襟边上的里子留着，敞开看得到。"""
    out = []
    for p in parts:
        if p.name in ("tops", "jacket"):
            c = np.array([p.v[f].mean(0) for f in map(list, p.f)]) * 100
            n = np.array([np.cross(p.v[f[1]] - p.v[f[0]], p.v[f[2]] - p.v[f[0]]) for f in p.f])
            flank = (c[:, 2] > 90) & (c[:, 2] < 116) & (np.abs(c[:, 0]) < 22)
            if p.name == "tops":
                gone = flank & ((np.abs(c[:, 0]) > 12.6) | (c[:, 1] > 4))
            else:
                r = c[:, :2] - [0, 1]
                gone = flank & ((np.abs(c[:, 0]) > 13) | (c[:, 1] > 2)) & ((n[:, :2] * r).sum(1) < -.4 * np.linalg.norm(n, axis=1) * np.linalg.norm(r, axis=1))
            p = dress.kept(p, [f for f, g in zip(p.f, gone) if not g])
        out.append(p)
    return out


def deeper(p, low):
    """裆往下放一点：裤子照女生母版的裆做，两腿的缝一直开到衣摆底下，正面会从缝里看见 T 恤后片。只动两腿中间，外侧和臀后不动。"""
    v = np.array(p.v, float)
    x, z = np.abs(v[:, 0]) * 100, v[:, 2] * 100
    v[:, 2] -= .01 * low * step((9 - x) / 7) * step((z - 66) / 15) * step((99 - z) / 15) * step((9 - v[:, 1] * 100) / 6)
    return moved(p, v)


def rounded(p, old, most=.022):
    """挪腰线会把夹克上的按扣压扁：小到一颗扣子的整块，按挪之前的形状摆回去，只跟着中心走。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in p.f for i in range(len(f))])
    k, at = connected_components(coo_matrix((np.ones(len(e)), e.T), (len(p.v),) * 2), directed=False)
    v, u = np.array(p.v, float), np.asarray(old.v, float)
    for i in range(k):
        q = np.nonzero(at == i)[0]
        if len(q) > 12 and np.ptp(u[q], axis=0).max() < most:
            v[q] = u[q] - u[q].mean(0) + v[q].mean(0)
    return replace(p, v=v)


def lapel(parts, outer=8.2, wide=3.0, low=2.4):
    """门襟顶上那截方角斜着削下去，像翻开的驳头；不然脖子底下支着两块方片，还会咬进耳罩。"""
    out = []
    for p in parts:
        if p.name == "jacket":
            v = np.array(p.v, float)
            x, y, z = v.T * 100
            v[:, 2] -= .01 * low * np.clip((outer - np.abs(x)) / wide, 0, 1) * step((z - 124.5) / 6) * (y < -2) * (z < 134.5)
            p = moved(p, v)
        out.append(p)
    return out


def splay(parts, deg):
    """脚尖往外撇，绕脚踝转，到裤脚里面转没了；鞋和袜子一起转。"""
    out = []
    for p in parts:
        if p.name.startswith(("footwear_", "leg_", "trousers_sock")):
            v = np.array(p.v, float)
            s = np.sign(v[:, 0])
            c = np.stack([s * .085, np.full(len(v), .01)], -1)
            a = np.radians(deg) * step((.13 - v[:, 2]) / .04) * s
            d = v[:, :2] - c
            v[:, 0], v[:, 1] = c[:, 0] + d[:, 0] * np.cos(a) - d[:, 1] * np.sin(a), c[:, 1] + d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a)
            p = moved(p, v)
        out.append(p)
    return out


def dressed(parts, sex):
    """做好的各件照这身的穿法改形：T 恤的袖子剪到胳膊根（整只藏在夹克里，留着会顶出来）、后片垂下来，鞋底加厚，脚尖外撇。"""
    f = sex == "female"
    parts = [dress.armless(p, 14) if p.name == "tops" else p for p in map(lambda p: deeper(p, 3.0 if f else 3.8) if p.name == "trousers" else p, lapel(hollow(tailed(parts, *((3.0, 3.8, 2.2) if f else (4.0, 3.4, 2.6))))))]
    return splay(chunky(parts, *((.9, .4) if f else (.8, .3, -1.6))), 8 if f else 10)


def chunky(parts, high=1.5, out=.55, under=.7):
    """运动鞋的大底加高、往外放一圈：鞋楦是照平底鞋做的，厚底靠把台面往上挪，鞋面从下往上压扁一点，脚在里面看不见。under 是最底下那圈放几成，负的往里收，直上直下的板鞋底才不像一块砖。"""
    done = []
    for p in parts:
        if p.name.startswith("footwear_"):
            v = np.asarray(p.v, float) * 100
            s, z = np.sign(v[:, 0]), v[:, 2].copy()
            up = np.interp(z, [0, .3, 2.6, 5.5, 9.0], [0, .05, high, high * .62, 0])
            k = np.interp(z, [0, .6, 2.8, 4.2], [under, 1, .8, 0]) * out
            d = v[:, :2] - np.stack([s * 8.5 * 1.0, np.clip(v[:, 1], -11, 3)], -1)
            v[:, :2] += d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6) * k[:, None]
            v[:, 2] = z + up
            p = moved(p, v / 100)
        done.append(p)
    return done


# ---- 小件 --------------------------------------------------------------------------------------------
def line_paint(main, dark):
    def f(b):
        b.fill(main)
        b.lay(b.soft(.10 - np.abs(b.X - b.w * .72)), dark, .8)
    return f


@dataclass(frozen=True)
class Wire:
    """耳机线：贴着白 T 恤往下走。at 是 (离中线, 高度) 一串，从耳罩底下开始；free 是从多高开始自己摆。"""
    name: str
    at: tuple
    top: tuple                        # 耳罩底下那一点 (x, y, z)
    free: float = 0.
    plug: bool = False
    off: float = .003                 # 离 T 恤多远
    r: float = .16
    main: str = "#F6F5FA"
    dark: str = "#B9B6CC"

    def make(c, k):
        k.item = "wire_" + c.name
        sh = G.Shell(k.b, k.worn, k.st.loose, ("jacket",))                   # 夹克底下、T 恤外面
        q = [np.array(c.top)] + [sh.patch((x, .012, z), way(0), .006)[0] + [0, -.003, 0] for x, z in c.at]
        n = 34
        P, N = sh.taut(np.array(q), n, c.off, .30, 60)
        S = k.scale({"Spine2": 1})
        sway = None
        if c.free:
            z1 = P[-1, 2]
            pts = [P[np.argmin(np.abs(P[:, 2] - z))] for z in np.linspace(c.free, z1, 3)]
            ch = k.chain("gear_wire_" + c.name, "Spine2", pts, limit=24, stiff=.55, gravity=.45, radius=.004)
            on, two = G.fall(P, c.free, c.free - .04), G.fall(P, pts[1][2] + .02, pts[1][2] - .02)
            get = lambda w: np.concatenate([np.repeat(w, 6), w[[0, -1]]])
            sway = {(ch, 0): get(on * (1 - two)), (ch, 1): get(on * two)}
        t = G.tube(P, c.r * .01 / np.mean(S), 6)
        k.put(t, "wire", line_paint(c.main, c.dark), sway=sway, ink=.0005)
        if c.plug:
            F = k.frame(P[-1], unit(N[-1] * [1, 1, 0]), bone="Spine2")
            k.put(G.lathe([(.30, 0), (.34, .3), (.34, 1.7), (.22, 2.0), (.14, 2.0), (.14, 3.0), (.06, 3.2)], 8, (True, True)), "wire.plug", lambda b: (b.fill(c.main), b.lay(b.soft(b.Y - 2.2), "#C9A45C")),
                  F.move((0, .2, .1), tilt=90), hard=True, ink=.0005, sway={(ch, 1): 1.})


@dataclass(frozen=True)
class Web:
    """垂着的一条织带。th 是朝哪个方向（0 正前、90 左），z 从多高垂到多高；leg 挂在大腿外侧，不然挂在夹克下摆里面。"""
    name: str
    th: float
    face: float                       # 带面朝哪边：全朝外的话，正面看只剩一条线
    z: tuple
    w: float = 1.6
    leg: bool = False
    over: float = .0                  # 裤脚多高：再往下没有布可贴
    into: float = .004                # 上头塞进布里多深
    out: float = .0                   # 下头往外翘多少
    main: str = "#B09B85"
    deep: str = "#82706A"
    end: str = "#93806F"

    def make(c, k):
        for s, side in ((1, "Left"), (-1, "Right")):
            k.item = "web_" + c.name
            d, look = way(c.th * s), way(c.face * s)
            bone = side + "UpLeg" if c.leg else "Hips"
            o = (s * .085, .01, 0) if c.leg else (0, .012, 0)
            z0, z1 = c.z
            n = 12
            z = np.linspace(z0, z1, n)
            root = k.shell.patch((o[0], o[1], z0 + (0 if c.leg else .012)), d, .008)[0]
            far = root @ d
            t = np.linspace(0, 1, n)
            P = root + np.outer(z - root[2], [0, 0, 1.]) + d * (-c.into * (1 - step(t / .35)) + .002 + c.out * t ** 2)[:, None]
            if c.leg:                                                        # 搭在立体袋外面，过了裤脚直着垂
                r = np.array([k.shell.patch((o[0], o[1], max(a, c.over)), d, .004)[0] @ d for a in z])
                for _ in range(3):
                    r = np.maximum(r, smooth(r))
                P = P + d * (r - far - .001)[:, None]
            S = k.scale({bone: 1.})
            nm = "web_" + c.name + ("_l" if s > 0 else "_r")
            ch = k.chain("gear_" + nm, bone, [P[2], P[7], P[-1]], limit=34, stiff=.5, gravity=.5, radius=.012)
            a, b = step((t - .12) / .2), step((t - .5) / .2)
            get = lambda w: np.concatenate([np.repeat(w, 4), w[[0, -1]]])
            long = (z0 - z1) * 100

            def paint(b_):
                G.strap_paint(c.main, c.deep, None, None, .16)(b_)
                y = b_.h - b_.Y
                b_.lay(b_.soft(1.5 - y), c.end), b_.lay(b_.soft(.09 - np.abs(y - 1.5)), c.deep), b_.lay(b_.soft(.09 - np.abs(y - 2.1)), c.deep, .8)
            k.ribbon(P, np.tile(look, (n, 1)), c.w, .22, "web." + c.name, paint, S=S, cols=3, W={bone: 1.}, L=long, ink=.0007,
                     sway={(ch, 0): get(a * (1 - b)), (ch, 1): get(a * b)})


# 头梁：贴着脖子两侧往后升，后颈那段搁在夹克领子上沿，设定图背面看得见一道白
BAND = ((.056, -.030, 1.374), (.056, .022, 1.392), (.043, .062, 1.400), (.022, .079, 1.402), (0, .084, 1.402))
SILVER = dict(main="#F1F0F6", dark="#C2BED2", light="#FFFFFF", pad="#DCD9E6")


def small(sex, parts):
    """gear 的 Style：耳机、两根线、下摆两侧的织带，女款短裤上还有两条。"""
    f = sex == "female"
    hem = float(next(p for p in parts if p.name == "jacket").v[:, 2].min())
    it = (G.Phones(r=3.7, thick=2.6, x=.049, y=-.097, z=1.312, face=54., path=BAND, skip=("jacket",), **SILVER),
          Wire("long", ((-.044, 1.23), (-.036, 1.12), (-.034, 1.02), (-.034, .95), (-.044, .895), (-.080, .868), (-.120, .866)), (-.046, -.103, 1.283), off=.003 if f else .009),
          Wire("short", ((.046, 1.23), (.038, 1.17), (.038, 1.11)), (.046, -.103, 1.283), free=1.23, plug=True),
          Web("hem", 72. if f else 62., 40., (hem + .006, hem - .080)))
    if f:
        it += (Web("leg", 74., 62., (.690, .505), w=2.3, leg=True, over=.585, into=.0, out=.004, main="#3A3940", deep="#1F1E26", end="#2A2930"),)
    return G.Style("player_" + sex, it, loose=.02)
