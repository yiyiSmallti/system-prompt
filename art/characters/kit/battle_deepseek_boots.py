"""DeepSeek 战斗装的腿：白色过膝袜（legs.py）、腿环和菱形坠子、藏青及膝皮靴。

靴子是一张从靴口一直铺到脚尖的网：小腿段贴着 legs.Leg 放松量，脚踝以下由一圈圈截面撑开；
扣带、链子、扣子都长在这张面上。权重和袜子用同一套（legs.leg_weights），弯腿踮脚时不会互相穿。
"""
import functools
import os
from dataclasses import replace

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

import legs
from battle_deepseek_tool import *
from battle_deepseek_top import paint_button, paint_gem, paint_gold, paint_pearl

# 靴筒离小腿多远（厘米）。35.5 以下的袜子裁掉了，靴筒可以收得比小腿还贴，画里的靴子就这么细
EASE = PchipInterpolator([14, 17, 21, 25, 30, 36, 41, 45.8], [.75, .55, .30, .10, .15, .60, .66, .80])
# 脚：每圈由脚背一点和脚底一点撑开。前 y、前 z、后 y、后 z、半宽、底多平
FOOT = np.array([
    [-3.1, 13.6, 6.6, 12.0, 3.70, .0],
    [-3.9, 12.1, 7.1, 9.4, 3.62, .05],
    [-5.3, 10.8, 7.2, 7.1, 3.72, .25],
    [-7.4, 9.9, 4.8, 5.8, 3.92, .5],
    [-9.4, 9.4, .8, 4.5, 4.35, .6],
    [-11.4, 9.2, -3.8, 3.3, 4.62, .6],
    [-13.6, 8.7, -8.2, 2.9, 4.72, .65],
    [-15.5, 7.3, -11.8, 2.85, 4.30, .55],
    [-16.35, 5.4, -14.4, 2.85, 2.95, .4]])
WIDE = 26.0
INFO = {}


@functools.lru_cache(1)
def shell():
    """密的靴面。列从正后方绕一圈（她的左脚：先到内侧、再到脚背、外侧）。"""
    L = legs.Leg(B_(), legs.Style())
    th = np.linspace(-np.pi, np.pi, 145)
    R = [L.at(th, np.full(145, z * .01), EASE(z) * .01) * 100 for z in (45.8, 43, 40, 37, 34, 31, 28, 25, 22.5, 20, 17.6, 15.6)]
    R += [legs.foot_ring(r, None, th) * 100 for r in FOOT]
    R = np.array(R)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R.mean(1), axis=0), axis=1).clip(.8))])
    s = np.linspace(0, d[-1], 241)
    G = PchipInterpolator(d, R, axis=0)(s)
    # 脚踝挤出来的几道横褶，前后深、两侧浅
    z, c = G[..., 2], np.cos(th)[None]
    n = grid_normals(G, close=True)
    f = np.zeros_like(z)
    for z0, a, t in ((21.6, .10, .5), (16.0, .20, .9), (14.2, .24, -.6), (12.4, .16, .7)):
        f += a * np.cos(np.clip((z - z0 - t * np.sin(th)[None]) / .9, -1.5, 1.5) * np.pi) * ramp(np.abs(c), .1, .8) * (s[:, None] < d[-7])
    G = G + n * f[..., None]
    G[:, -1] = G[:, 0]
    W = lw(G)
    S = Surf(G, W, grid_normals(G, close=True))
    S.s = s / d[-1]
    S.rows = d / d[-1]
    S.len = d[-1]
    return S


def B_():
    import body
    return body.Body()


def lw(P):
    P = np.asarray(P, float)
    q = legs.leg_weights(P.reshape(-1, 3) * .01, "Left")
    return top4(weigh(len(P.reshape(-1, 3)), **q)).reshape(*P.shape[:-1], -1)


def v_at(S, u, z):
    """靴筒上 u 处高度为 z 的那一行。"""
    u, z = np.broadcast_arrays(np.asarray(u, float), np.asarray(z, float))
    out = []
    for a, q in zip(u, z):
        c = np.minimum.accumulate(S.G[:170, int(round(np.clip(a, 0, 1) * 144)), 2])
        out.append(np.interp(-q, -c, np.arange(170) / 240))
    return np.array(out)


def shaft(p):
    S = shell()
    n = 29
    u = np.linspace(0, 1, n)
    v = np.concatenate([np.interp([45.3, 44.0, 41.8, 38.4, 35, 31.5, 28, 24.5, 21.8, 20.4, 18.8, 17.4, 16.4], np.arange(15, 46.1, .1), np.interp(np.arange(15, 46.1, .1), S.G[:170, 72, 2][::-1], np.arange(170)[::-1] / 240)),
                        np.interp(np.arange(11.3, len(S.rows) - .99, .55), np.arange(len(S.rows)), S.rows)])
    v = np.unique(np.round(np.concatenate([v, [1.0]]), 4))
    U, V = np.meshgrid(u, v)
    G = S.at(U, V)[0]
    # 靴口：往里翻一道厚边，里面再往下铺一截
    top, N = S.at(u, np.zeros(n))
    rim = np.array([top - N * .55 - [0, 0, 4.0], top - N * .50 + [0, 0, -.15], top - N * .34 + [0, 0, .16], top - N * .08 + [0, 0, .16]])
    G = np.concatenate([rim, top[None], G])
    tip = np.array([8.5, -16.4, 3.9])
    G = np.concatenate([G, np.repeat(tip[None, None], n, 1) * [1, 1, 1]])
    G[:, -1] = G[:, 0]
    b = np.concatenate([[0, .3, .5, .6, .8], .8 + v * S.len, [.8 + S.len + .8]])
    m = len(G)
    f = grid_faces(m, n)
    f = f[:-(n - 1)] + [[q[0], q[1], q[3]] for q in f[-(n - 1):]]                       # 脚尖收成一点
    P, k = G.reshape(-1, 3), m * n - 1                                                   # 最后一个点没人用
    p.add(P[:k], f, "boot", np.tile(u * WIDE, m)[:k], np.repeat(b, n)[:k], lw(P[:k]))
    INFO["z"] = S.G[:, 72, 2], .8 + S.s * S.len
    return S


def outline(kind, n=40):
    if kind == "sole":
        y = np.array([-16.7, -16.3, -15.3, -13.6, -11, -8, -5, -2, .3])
        w = np.array([0, 2.3, 3.70, 4.75, 5.05, 4.85, 4.40, 4.05, 3.95])
    else:
        y = np.array([.9, 3, 5, 6.6, 7.5, 7.85])
        w = np.array([3.7, 3.8, 3.7, 3.1, 1.9, 0])
    r = np.concatenate([np.stack([w, y], -1), np.stack([-w * .97, y], -1)[::-1][1 if w[-1] == 0 else 0:]])
    if w[0] == 0:
        r = r[:-1]
    r = along(np.concatenate([r, r[:1]]), np.linspace(0, 1, n + 1))[:-1]
    a = np.roll(r, -1, 0)
    if (r[:, 0] * a[:, 1] - a[:, 0] * r[:, 1]).sum() < 0:
        r = r[::-1]
    return r


def soles(p):
    """前掌厚底和方跟。"""
    for kind in ("sole", "heel"):
        o = outline(kind)
        n = len(o)
        t = unit(np.roll(o, -1, 0) - np.roll(o, 1, 0))
        nn = np.stack([t[:, 1], -t[:, 0]], -1)
        if kind == "sole":
            rows = [(3.65, .55, .0), (3.40, .10, .25), (3.05, .0, .6), (2.35, .02, 1.3), (1.2, .0, 2.4), (.25, .06, 3.3), (.0, .30, 3.6)]
            G = [np.column_stack([o - nn * k, np.full(n, z)]) for z, k, _ in rows]
        else:
            top = np.interp(o[:, 1], [.9, 3, 5, 7.9], [4.9, 5.5, 6.2, 7.9])
            rows = [(1.0, .25, 0), (.93, .02, .5), (.5, .22, 3.4), (.05, .34, 6.4), (.0, .55, 6.8)]
            G = [np.column_stack([o - nn * k, top * z]) for z, k, _ in rows]
        G = np.array(G) + [8.5, 0, 0]
        G = np.concatenate([G, G[:, :1]], 1)[:, ::-1]
        m = len(rows)
        a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[2], axis=0), axis=1))])
        f = [q[::-1] for q in grid_faces(m, n + 1)]
        c = "sole" if kind == "sole" else "heel"
        k = p.add(G, f, c, np.tile(a, m), np.repeat([q[2] for q in rows], n + 1), lw(G).reshape(m * (n + 1), -1), np.repeat([0] + [1] * (m - 1), n + 1))
        mid = G[-1][:-1].mean(0)
        e = p.add(mid[None], [], "tread", .5, .5, lw(mid[None]), 0)
        j = p.add(G[-1], [], "tread", .2, .2, lw(G[-1]))
        p.F += [[j + i, j + i + 1, e] for i in range(n)]


def strap(p, metal, S, u, v, w, at, k=1.0, close=True, tilt=0.0):
    """一条扣带：绕一圈，外侧前方一只方扣、一根扣针、两颗铆钉。"""
    P, N = S.at(u, v, .16)
    for _ in range(4):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    if close:
        P[-1], N[-1] = P[0], N[0]
    p.braid(P, N, S.w(u, v), w, "strap", h=.24, kx=1, close=close, bury=.45, thin=1)
    i = np.interp(at, u, v)
    o, r, up, n = S.frame(at, i, .46)
    c, s = np.cos(tilt), np.sin(tilt)
    r, up = r * c + up * s, up * c - r * s
    W = S.w(np.array([at]), np.array([i]))[0]
    metal.frame((o, r, up, n), box(3.3 * k, w + .75, .45), W, width=.52, h=.40, base=-.10)
    metal.dome((o + r * .55 * k, r, up, n), box(2.5 * k, .42, .18), W, "gold2", h=.42)
    for d in (.035, -.095):
        a = at + d
        j = np.interp(a, u, v)
        q = S.frame(a, j, .40)
        metal.dome(q, oval(.62, .62, 10), S.w(np.array([a]), np.array([j]))[0], "button", h=.30)


def boots(p, metal, st):
    S = shaft(p)
    soles(p)
    u = np.linspace(0, 1, 33)
    z = lambda c, a: v_at(S, u, c + a * np.cos(2 * np.pi * u))
    strap(p, metal, S, u, z(40.2, .0), 3.6, .685, 1.0, tilt=0)
    strap(p, metal, S, u, z(18.5, -.3), 3.2, .665, .95)
    k = np.linspace(.155, .845, 25)
    row = np.interp(13.55, np.arange(len(S.rows)), S.rows)
    strap(p, metal, S, k, np.full(25, row) + .018 * np.cos(2 * np.pi * k), 2.8, .655, .88, close=False)
    # 细金链：从膝下的扣子斜着绕过小腿正面，到脚踝内侧
    t = np.linspace(0, 1, 18)
    a, zz = mix(.70, .43, t), mix(37.4, 20.8, t) - 1.0 * np.sin(np.pi * t)
    vv = np.array([v_at(S, np.array([x]), np.array([y]))[0] for x, y in zip(a, zz)])
    metal.tube(S.at(a, vv, .12)[0], .11, S.w(a, vv), "gold2", sides=4)
    # 坠子
    for a, h, q in ((.695, 35.9, diamond(1.5, 2.5)), (.66, 15.2, diamond(1.1, 1.8))):
        i = v_at(S, np.array([a]), np.array([h]))[0]
        metal.dome(S.frame(a, i, .20), q, S.w(np.array([a]), np.array([i]))[0], "gold2", h=.30)
        o, r, up, n = S.frame(a, i, .22)
        metal.frame((o + up * (abs(q[0, 1]) + .45), r, up, n), oval(.8, .9, 8), S.w(np.array([a]), np.array([i]))[0], width=.20, h=.18)


def garter(p, metal, st):
    """腿环：袜口下面一圈藏青窄带，前后外侧各挂一只菱形金坠。"""
    L = legs.Leg(B_(), legs.Style())
    z = st.sock * 100 - 1.65
    th = np.linspace(-np.pi, np.pi, 33)
    P = L.at(th, np.full(33, z * .01), .0011) * 100
    N = L.at(th, np.full(33, z * .01), .02) * 100 - P
    P[-1], N[-1] = P[0], N[0]
    p.braid(P, N, lw(P), 1.25, "garter", h=.17, kx=1, close=True, bury=.12)
    for a in (52, 128):
        t = np.radians(a)
        o = L.at(t, z * .01, .0038) * 100
        n = unit(L.at(t, z * .01, .02) * 100 - o)
        r = unit(np.cross([0, 0, 1.], n))
        u = np.cross(n, r)
        W = lw(o[None])[0]
        metal.frame((o + u * .1, r, u, n), oval(1.0, 1.7, 10), W, width=.26, h=.24)
        metal.dome((o + u * .1, r, u, n), oval(.62, 1.2, 8), W, "pearl", h=.2)
        metal.tube(np.array([o - u * .7 + n * .1, o - u * 1.3 + n * .14, o - u * 1.9 + n * .1]), .11, W, "gold2", sides=4)
        metal.dome((o - u * 3.45 + n * .04, r, u, n), diamond(1.7, 3.4), W, "gold2", h=.32)
        metal.dome((o - u * 3.45 + n * .28, r, u, n), diamond(.75, 1.5), W, "pearl", h=.22)


# ---- 贴图 --------------------------------------------------------------------------------------------
def paint_boot(st):
    def paint(k):
        zs, bs = INFO["z"]
        b = lambda z: float(np.interp(-z, -np.minimum.accumulate(zs), bs))
        L = k.h
        D, H, M = st.boot_dark, st.boot_light, st.boot
        X = lambda deg: (deg / 360 + .5) * WIDE                                # 0 正前，90 外侧
        k.fill(M)
        k.lay(D, .8 * ramp(k.A, X(-100), X(-140)) + .8 * ramp(k.A, X(120), X(158)))
        k.lay(D, ramp(k.B, .45, .2))
        # 小腿正面一长条反光，外侧一条细的：边是硬的
        k.poly(smooth([(X(16), b(37.4)), (X(30), b(36)), (X(31), b(30)), (X(25), b(23)), (X(20), b(23.2)), (X(19), b(30)), (X(16), b(37.4))], 60), H, .85)
        k.poly(smooth([(X(38), b(36.5)), (X(43), b(35.5)), (X(42), b(28)), (X(37), b(24)), (X(38), b(30)), (X(38), b(36.5))], 60), H, .55)
        k.poly([(X(14), b(45.2)), (X(33), b(45.2)), (X(32), b(42.4)), (X(15), b(42.4))], H, .7)
        k.poly(smooth([(X(-52), b(35)), (X(-46), b(34)), (X(-46), b(26)), (X(-52), b(25)), (X(-52), b(35))], 40), H, .35)
        # 膝下交叉的亮青带子
        for s in (1, -1):
            for w, c, dy in ((.95, D, .12), (.62, st.cyan_deep, .0), (.34, st.cyan, -.06)):
                k.line([(X(s * 88), b(37.6 - dy)), (X(s * 40), b(36.4 - dy)), (X(-s * 14), b(33.8 - dy))], w, c)
        for s in (1, -1):                                                     # 皮带交叉往下的压线
            k.stroke([(X(s * 96), b(31.5)), (X(s * 40), b(33.0)), (X(-s * 30), b(37.0))], .16, D, 1, (.05, .05))
            k.stroke([(X(s * 96), b(31.2)), (X(s * 40), b(32.7)), (X(-s * 30), b(36.7))], .07, H, .7, (.05, .05))
        # 拼缝和明线
        for a in (-92, 92):
            k.stroke([(X(a), b(44.5)), (X(a * .98), b(30)), (X(a), b(18)), (X(a * .92), b(12.5))], .13, D, 1, (0, 0))
            k.stitch(smooth([(X(a) + .32, b(44.5)), (X(a * .98) + .32, b(30)), (X(a) + .32, b(18))], 60), .07, H, .8)
        for x in (.06, WIDE - .06):
            k.line([(x, 0), (x, L)], .22, D)
        # 脚踝的横褶
        for a0, a1, z, w in ((-50, 48, 21.9, .34), (-62, 30, 15.9, .46), (-34, 66, 14.3, .50), (-58, 40, 12.9, .40), (120, 176, 15.6, .36), (-176, -122, 14.4, .36)):
            m = (a0 + a1) / 2
            k.stroke([(X(a0), b(z + .5)), (X(m), b(z - .25)), (X(a1), b(z + .4))], w, D, 1, (.4, .4))
            k.stroke([(X(a0 + 14), b(z + .1)), (X(m + 4), b(z - .75)), (X(a1 - 12), b(z - .1))], w * .4, H, .75, (.4, .4))
        # 鞋头：盖头的弧线、一弯高光
        r = lambda i: .8 + float(np.interp(i, np.arange(21), shell().rows)) * shell().len
        cap = [(X(-118), r(18.9)), (X(-60), r(17.4)), (X(0), r(16.9)), (X(60), r(17.4)), (X(118), r(18.9))]
        k.stroke(cap, .17, D, 1, (0, 0))
        k.stitch(smooth([(x, y + .34) for x, y in cap], 60), .07, H, .8)
        k.poly(smooth([(X(-30), r(18.3)), (X(4), r(17.7)), (X(44), r(18.2)), (X(48), r(18.8)), (X(8), r(18.35)), (X(-28), r(18.8)), (X(-30), r(18.3))], 60), H, .95)
        k.poly(smooth([(X(-2), r(17.9)), (X(20), r(17.95)), (X(18), r(18.25)), (X(0), r(18.2)), (X(-2), r(17.9))], 30), "#C9CDF2", .95)
        k.stroke([(X(8), r(14.6)), (X(12), r(15.6)), (X(10), r(16.5))], .8, H, .7)
        k.lay(D, .7 * ramp(np.abs(k.A - X(0)), WIDE * .36, WIDE * .42) * ramp(k.B, r(12.5), r(13.5)))
    return paint


def paint_sole(st):
    def paint(k):
        k.fill(st.boot_dark)
        k.lay(st.boot, ramp(k.B, .9, .8))
        k.lay(st.boot_light, ramp(np.abs(k.B - .42), .10, .06) * .7)
        k.lay(st.cyan_deep, ramp(k.B, 1.40, 1.48) * ramp(k.B, 2.18, 2.10))
        k.lay(st.cyan, ramp(k.B, 1.50, 1.56) * ramp(k.B, 2.08, 2.02))
        k.lay("#D9F6FF", ramp(np.abs(k.B - 1.76), .11, .07) * (np.sin(k.A * .9) > -.1))
        k.lay(st.navy_deep, ramp(k.B, 3.0, 3.3))
    return paint


def paint_heel(st):
    def paint(k):
        k.fill(st.boot_dark)
        k.lay(st.boot, ramp(np.abs(np.sin(k.A / k.w * 2 * np.pi)), .35, .45) * ramp(k.B, .4, .6))
        for z in np.arange(1.2, 6, .8):
            k.lay(st.navy_deep, ramp(np.abs(k.B - z), .05, .02) * .55)
        k.lay(st.navy_deep, ramp(k.B, 6.0, 6.2) + ramp(k.B, .3, .2))
    return paint


def paint_strap(st):
    def paint(k):
        k.fill(st.boot)
        k.lay(st.boot_light, ramp(np.abs(k.B - .30), .11, .07) * (.5 + .5 * (np.sin(k.A * .55 + 1.1) > 0)))
        k.lay(st.boot_dark, ramp(k.B, .62, .67))
        k.lay(st.navy_deep, ramp(k.B, .05, .02) + ramp(k.B, .95, .98))
        for q in (.13, .87):
            k.stitch([(0, q), (k.w, q)], .022, st.boot_light, .8, .26, .16)
    return paint


def paint_garter(st):
    def paint(k):
        k.fill(st.navy)
        k.lay(st.navy_dark, ramp(k.B, .6, .66))
        k.lay(st.cyan, ramp(np.abs(k.B - .42), .16, .10) * (np.abs((k.A - 20) % 9.5 - 4.7) < .5))
        k.lay(st.navy_light, ramp(np.abs(k.B - .30), .10, .05) * .7)
    return paint


def cells(boot, st):
    S = shell()
    boot.cell("boot", WIDE, S.len + 1.6, 31, paint_boot(st))
    boot.cell("sole", 42, 3.6, 26, paint_sole(st), 40)
    boot.cell("heel", 26, 6.8, 20, paint_heel(st))
    boot.cell("tread", 1, 1, 24, lambda k: k.fill(st.navy_deep))
    boot.cell("strap", 40, 1, 26, paint_strap(st), 130)
    boot.cell("garter", 42, 1, 22, paint_garter(st), 60)
    boot.cell("gold2", 1, 1, 100, paint_gold(st, True))
    boot.cell("gold", 1, 1, 40, paint_gold(st), 100)
    boot.cell("gem", 1, 1, 60, paint_gem(st))
    boot.cell("button", 1, 1, 100, paint_button(st))
    boot.cell("pearl", 1, 1, 60, paint_pearl(st))


def sock_style(st):
    return legs.Style(sock=st.sock, main="#F6F5FB", dark="#DDDDEE", deep="#B4B5D3", sheer="#FBE9E8", glint="#FFFFFF", sock_shade=st.white_shade, sock_ink=st.white_ink,
                      skin=st.skin, skin_shade=st.skin_shade, hem_shadow=.758)


NAMES = {"leg_skin": "battle_deepseek_leg", "leg_sock": "battle_deepseek_sock"}


def build(atlas, b, st):
    p = Piece("battle_boots", atlas, "battle_deepseek_boot", .0011, st.navy_ink)
    m = Piece("battle_boot_metal", atlas, "battle_deepseek_boot", .0007, st.gold_ink)
    boots(p, m, st)
    garter(p, m, st)
    p.mirror(), m.mirror()
    skin, sock = legs.build(b, sock_style(st))
    # 靴筒里面的半截袜子不要：脚背和靴底弯起来会从靴子腰窝里露出来
    keep = [q for q in sock.f if sock.v[q][:, 2].min() > .355]
    ids = np.unique(np.concatenate(keep))
    new = np.full(len(sock.v), -1)
    new[ids] = np.arange(len(ids))
    sock = replace(sock, v=sock.v[ids], uv=sock.uv[ids], f=[[int(new[i]) for i in q] for q in keep], bones={k: w[ids] for k, w in sock.bones.items() if w[ids].max() > 0})
    return [p.part({}), m.part({})] + [replace(q, name="battle_" + q.name, mat=NAMES[q.mat]) for q in (skin, sock)]


def mats(texdir, st):
    m = legs.mats(texdir, sock_style(st))
    out = {}
    for k, q in m.items():
        f = os.path.join(texdir, NAMES[k] + ".png")
        os.replace(q.image, f)
        out[NAMES[k]] = replace(q, image=f)
    return out
