"""成年女性的发型：低马尾、齐下巴短发、披肩和及腰的长发、半扎、低髻、单边麻花辫。

    closet.outfit(cuts_woman=dict(st=cuts_woman.WEAR["nurse"]), ...)      # 部件 hair_cap、hair、hair_wisp、hair_tie
    COLORS["crowd_mother"]                                                 # 路人的换色，每个 id 几套 Style

一个头由四块拼成，各由 Style 里一组参数管：fringe 刘海，temple 两鬓，back 后面（tail 束起来垂下，bun 盘低髻，braid 编辫，
bob 齐颈短发，long 披发），half 把头顶那层另外扎到脑后。单位、坐标、发束写法和 hair.py 一样（厘米，下巴尖 z=0，d 朝前，+x 是人物左侧）。

束起来的部分不贴头壳，改贴一根沿 axis 走的软管（Tube），髻贴一个扁球（Ball）；发束只认曲面的带符号距离，换了曲面写法不变。
飘动链不按方位猜，每束在 L.chain 里点名，权重按顶点投到链上的位置给，编进同一条的头发永远一起动。
"""
import functools
import math
import os
from dataclasses import dataclass, replace
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import hair
import head as H
import mesh
from hair import CHIN, Lock, curl, rgb, smooth, unit
from parts import Mat, Part

# ---- 外壳 ---------------------------------------------------------------------------------------------
TOP = hair.SHELL[hair.SHELL[:, 0] >= 9].copy()
_round = np.interp(TOP[:, 0], [9, 13, 15, 16.8, 18.4, 19.8, 21, 22, 22.75, 23.4], [0, .3, .65, .95, 1.15, 1.25, 1.3, 1.2, .75, 0])      # 成年人的头顶梳得服帖，比女主角那层圆，不带尖
TOP[:, 1] += _round * .75
TOP[:, 2] += _round * 1.05
TOP[:, 3] -= _round * .85
TOP[:, 0] += np.interp(TOP[:, 0], [18, 21, 23.35], [0, .45, 1.1])
TABLES = {
    # 往后颈收拢的，后面束起来的都用它
    "tied": [[-7, 3.6, 4.6, -9.0, -3.2], [-5, 4.6, 5.2, -9.8, -3.0], [-3, 5.8, 6.0, -10.6, -2.8], [-1, 7.0, 7.0, -11.3, -2.6], [1, 8.0, 8.1, -12.0, -2.3],
             [3, 8.8, 9.0, -12.75, -2.0], [5, 9.35, 9.85, -13.4, -1.7], [7, 9.75, 10.55, -13.9, -1.5]],
    # 到下巴的短发：腮边最鼓，再往里收
    "bob": [[-14, -9.0, 10.4, -15.6, -13.0], [-10, -5.0, 11.0, -15.2, -10.3], [-6, 3.0, 11.7, -14.6, -5.5], [-3, 7.6, 12.1, -14.0, -2.2], [-1, 8.4, 12.5, -13.9, -1.6],
            [1, 9.0, 12.85, -14.2, -1.6], [3, 9.4, 13.0, -14.45, -1.5], [5, 9.7, 13.0, -14.6, -1.5], [7, 9.9, 12.75, -14.6, -1.5]],
    # 披发：过了下巴整片退到肩膀后面，再顺着背往两边铺开
    "long": [[-52, -15.6, 18.5, -22.0, -17.4], [-45, -15.2, 20.8, -22.1, -17.0], [-38, -14.7, 21.8, -21.9, -16.6], [-30, -14.2, 21.2, -21.4, -16.2], [-22, -13.8, 19.4, -20.5, -15.7],
             [-15, -13.2, 16.6, -19.2, -15.0], [-10, -12.2, 14.2, -17.9, -14.0], [-6, -10.8, 12.6, -16.6, -12.7], [-3, -7.2, 11.8, -15.6, -10.4], [0, -.4, 11.4, -14.9, -7.2],
             [3, 6.4, 11.4, -14.5, -4.0], [6, 9.2, 11.6, -14.35, -2.2]],
}


@functools.lru_cache(16)
def shell_of(name, volume=1.0, spread=(1, 1)):
    t = np.concatenate([np.array(TABLES[name], float), TOP])
    if name == "tied":                                                             # 梳到后面去的，耳朵那一圈也贴一点
        t[:, 2] *= np.interp(t[:, 0], [7, 9, 13, 18], [1, .945, .965, 1])
    t[:, 2] *= np.interp(t[:, 0], [-8, 0, 16, 22], [1, *[{"tied": .90, "bob": .92, "long": .95}[name]] * 2, 1])      # 设定图里成年人的头比女主角窄
    t[:, 2] *= np.interp(t[:, 0], [-18, 0], [spread[0], 1])
    t[:, 3] = (t[:, 3] - t[:, 4]) * np.interp(t[:, 0], [-18, 0], [spread[1], 1]) + t[:, 4]
    k = np.interp(t[:, 0], [-4, 5], [1, volume])
    t[:, 1], t[:, 3], t[:, 2] = (t[:, 1] - t[:, 4]) * k + t[:, 4], (t[:, 3] - t[:, 4]) * k + t[:, 4], t[:, 2] * k
    h = t[:, 0] > 18
    t[h, 0] = 18 + (t[h, 0] - 18) * volume
    return hair.Shell(t, (2.2, 2.5) if name == "tied" else (2.2, 2.1))                 # 后侧方一点，正面看耳朵后面还有一圈鼓着的头发


class Tube(hair.Field):
    """沿 axis 走的软管：马尾、辫子的发束贴着它。out 是每个控制点上方位 0 朝哪边，girth 是 (走到几成, 半宽, 半厚)。"""

    def __init__(self, axis, out, girth, n=150):
        P = np.array(axis, float)
        self.C = mesh.catmull(P, n)
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.C, axis=0), axis=1))])
        self.T = unit(np.gradient(self.C, axis=0))
        at = [int(np.argmin(np.linalg.norm(self.C - p, axis=1))) for p in P]
        O = np.stack([np.interp(np.arange(n), at, np.array(out, float)[:, k]) for k in range(3)], -1)
        self.O = unit(O - self.T * (O * self.T).sum(1, keepdims=True))
        self.B = np.cross(self.T, self.O)
        self.u = self.s / self.s[-1]
        g = np.array(girth, float)
        self.a, self.b = PchipInterpolator(g[:, 0], g[:, 1])(self.u), PchipInterpolator(g[:, 0], g[:, 2])(self.u)
        az = np.radians(np.arange(0, 360, 9))[:, None]
        p = self.C[None] + self.B[None] * (self.a * np.sin(az))[..., None] + self.O[None] * (self.b * np.cos(az))[..., None]
        m = unit(self.B[None] * (np.sin(az) / self.a)[..., None] + self.O[None] * (np.cos(az) / self.b)[..., None])
        self.p, self.nrm = p.reshape(-1, 3), m.reshape(-1, 3)
        self.t = cKDTree(self.p)

    def at(self, az, u, off=0.0):
        f = lambda A: np.array([np.interp(u, self.u, A[:, k]) for k in range(3)])
        a, b, t = np.interp(u, self.u, self.a), np.interp(u, self.u, self.b), math.radians(az)
        n = unit(f(self.B) * math.sin(t) / a + f(self.O) * math.cos(t) / b)
        return f(self.C) + f(self.B) * a * math.sin(t) + f(self.O) * b * math.cos(t) + n * off


class Ball(hair.Field):
    """扁球：髻的发束贴着它绕。r 是半宽，h 是朝外鼓多高，out 朝外。"""

    def __init__(self, c, out, r, h):
        self.c, self.o, self.r, self.h = np.array(c, float), unit(np.array(out, float)), r, h
        self.x = unit(np.cross(self.o, [0, 0, 1.0]))
        self.y = np.cross(self.x, self.o)
        a, q = np.meshgrid(np.radians(np.arange(0, 360, 10)), np.radians(np.arange(4, 178, 6)))
        a, q = a.ravel(), q.ravel()
        self.p, self.nrm = np.stack([self.at(math.degrees(i), math.degrees(j)) for i, j in zip(a, q)]), np.stack([self.n(math.degrees(i), math.degrees(j)) for i, j in zip(a, q)])
        self.t = cKDTree(self.p)

    def n(self, az, polar):
        a, q = math.radians(az), math.radians(polar)
        return unit((self.x * math.cos(a) + self.y * math.sin(a)) * math.sin(q) / self.r + self.o * math.cos(q) / self.h)

    def at(self, az, polar, off=0.0):
        a, q = math.radians(az), math.radians(polar)
        p = self.c + (self.x * math.cos(a) + self.y * math.sin(a)) * math.sin(q) * self.r + self.o * math.cos(q) * self.h
        return p + self.n(az, polar) * off if off else p


# ---- 参数 ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Style(hair.Style):
    """颜色几项的意思和 hair.Style 一样；length、chains、cut、发夹、呆毛那几项在这里不起作用。"""
    size: int = 1024
    ink_w: float = 0.0008
    ring: tuple = (16.4, 2.3)
    table: str = "tied"                  # 用哪张外壳
    fringe: str = "soft"                 # 刘海，名字见 FRINGES
    flip: bool = False                   # 刘海左右对调
    temple: tuple = (3.0, 0.0, 0.0)      # 两鬓：宽，左边垂到多高，右边垂到多高
    temple_wave: float = 0.0             # 两鬓的波浪幅度
    front: tuple = ()                    # 搭到胸前的长发，每边一条线：((x, d, z), …)，照左边写，右边镜像
    front_width: float = 3.4
    back: str = "tail"                   # tail / bun / braid / bob / long
    knot: tuple = (0, -11.4, 2.0)        # 后面的头发收到哪一点
    gather: tuple = (1.45, 12)           # 往那一点收：越大越晚拐弯；几束
    axis: tuple = ((0, -11.4, 2.0), (0, -13.6, .9), (0, -15.6, -2.6), (0, -16.6, -8), (0, -16.8, -16))      # 束起来之后的中心线，从 knot 往下
    out: tuple = ((0, -1, .9), (0, -1, .6), (0, -1, .2), (0, -1, 0), (0, -1, 0))      # 中心线每个点上朝外的方向
    girth: tuple = ((0, .8, .8), (.12, 1.9, 1.5), (.5, 3.0, 2.0), (.85, 2.0, 1.4), (1, .9, .7))
    strands: int = 7                     # 马尾绕一圈几束；辫子是几对
    twist: float = 25                    # 马尾的束从头到尾绕多少度
    wave: tuple = (0.0, 9.0)             # 波浪：(幅度, 一个浪多长)
    fall: tuple = (-2.0, -3.0)           # 短发、披发垂到多高：(两侧, 正后)
    spread: tuple = (1.0, 1.0)           # 披发过了肩膀以后铺多宽、离背多厚；外面要罩披巾就收小
    curl: tuple = (3.0, 40)              # 发尾：(多长, 往里弯多少度，负的往外翘)
    half: bool = False                   # 上半头另外扎到脑后，盘一个小揪
    nodes: int = 4                       # 垂下的部分每条链几节
    groups: int = 5                      # 短发、披发后面分几条链
    tuck: tuple = (78, 78)               # 短发左右两侧最靠前的一束落在什么方位，过了 100 就是掖在耳后
    bun: tuple = (3.7, 2.7)              # 髻的半宽、鼓多高
    tie: str = "band"                    # band 皮筋 / paper 白纸带 / 空
    tie_color: str = "#33303C"
    wisps: int = 4
    seed: int = 1


# 刘海：每束 (名, 控制点 (x, z, 离壳), 宽, 发尖)。x 朝人物左侧为正；第一个点往上自动接回发旋
_two = lambda a, b=.72: ((2.0, 1, 1), (1.1, b, .88, a, .1))
_owt = lambda a, b=.72: ((1.1, b, .88, a, .1), (2.0, 1, 1))
FRINGES = {
    # 从偏左的分缝往两边扫：右边一大束扫到眼尾，中间一束尖的落在鼻梁上
    "sweep": [
        ("a", [(-.7, 20.4, -.2), (-2.5, 17.6, .1), (-4.2, 14.8, .15), (-5.5, 12.2, 0), (-6.3, 9.6, -.3), (-6.6, 7.0, -.9), (-6.4, 4.6, -1.7)], 5.2, _owt(-.4)),
        ("b", [(.7, 20.4, 0), (.2, 17.6, .2), (-.5, 14.8, .2), (-1.1, 12.2, 0), (-1.5, 9.8, -.4), (-1.3, 7.4, -1.0)], 3.4, _owt(-.6, .66)),
        ("d", [(1.7, 20.4, -.2), (2.3, 17.6, 0), (2.9, 14.8, 0), (3.2, 12.4, -.2), (3.1, 10.4, -.6), (2.6, 8.8, -1.1)], 2.9, _two(.5, .62)),
        ("c", [(2.6, 20.3, .1), (4.2, 17.4, .3), (5.5, 14.6, .3), (6.4, 12.0, .1), (6.9, 9.4, -.2), (6.9, 6.6, -.8), (6.4, 3.8, -1.6)], 5.0, _two(.4))],
    # 中间略分、尖尖落到眼皮的软刘海
    "soft": [
        ("e", [(-2.9, 20.2, -.3), (-4.4, 17.4, -.1), (-5.5, 14.6, -.1), (-6.2, 12.1, -.3), (-6.6, 9.4, -.6), (-6.5, 6.8, -1.2), (-6.0, 4.6, -1.9)], 5.2, _owt(-.4)),
        ("f", [(2.9, 20.2, -.2), (4.4, 17.4, .1), (5.5, 14.6, .1), (6.2, 12.1, -.1), (6.6, 9.4, -.4), (6.5, 6.8, -1.0), (6.0, 4.6, -1.7)], 5.2, _two(.4)),
        ("a", [(-.9, 20.3, 0), (-1.7, 17.6, .2), (-2.3, 14.8, .2), (-2.7, 12.4, 0), (-2.8, 10.0, -.4), (-2.4, 7.9, -.9)], 4.8, ((1.0, .70, .88, -.6, .1), (1.9, 1, 1), (1.0, .74, .92, .5, 0))),
        ("b", [(1.2, 20.3, -.1), (2.1, 17.6, 0), (2.8, 14.8, 0), (3.2, 12.4, -.15), (3.3, 10.2, -.5), (2.9, 8.4, -1.0)], 4.4, ((.9, .72, .9, -.4, 0), (1.9, 1, 1), (1.1, .68, .88, .6, .1))),
        ("m", [(.2, 20.4, -.35), (.3, 17.6, -.3), (.35, 14.8, -.35), (.3, 12.4, -.5), (.1, 10.0, -.8), (-.5, 7.3, -1.3)], 3.0, ((1.6, 1, 1), (1.2, .70, .86, .8, .1)))],
    # 又长又碎，几乎盖住眼睛
    "heavy": [
        ("e", [(-2.9, 20.2, -.3), (-4.5, 17.4, 0), (-5.6, 14.6, 0), (-6.3, 12.1, -.2), (-6.7, 9.4, -.5), (-6.6, 6.4, -1.1), (-6.0, 3.6, -1.9)], 5.2, ((1.0, .60, .80, -.8, .2), (1.0, .7, .9, -.3, 0), (1.9, 1, 1))),
        ("f", [(2.9, 20.2, -.2), (4.5, 17.4, .1), (5.6, 14.6, .1), (6.3, 12.1, -.1), (6.7, 9.4, -.4), (6.6, 6.4, -1.0), (6.0, 3.8, -1.8)], 5.2, ((1.9, 1, 1), (1.0, .7, .9, .3, 0), (1.0, .60, .80, .8, .2))),
        ("a", [(-1.0, 20.3, 0), (-1.9, 17.6, .2), (-2.5, 14.8, .25), (-2.6, 12.4, .1), (-2.0, 9.8, -.3), (-.5, 6.8, -1.0)], 4.4, ((1.2, .62, .86, -1.0, .1), (.8, .74, .93, -.5, 0), (1.9, 1, 1))),
        ("b", [(1.2, 20.3, -.1), (2.2, 17.6, 0), (2.9, 14.8, 0), (3.2, 12.4, -.2), (3.0, 9.8, -.6), (2.2, 7.4, -1.2)], 4.6, ((1.9, 1, 1), (.8, .74, .93, .5, 0), (1.2, .66, .86, .9, .1))),
        ("m", [(.4, 20.4, -.35), (.7, 17.6, -.3), (.9, 14.8, -.35), (.8, 12.4, -.55), (.6, 9.8, -.9), (.9, 7.0, -1.5)], 2.8, ((1.2, .66, .84, -.7, .1), (1.6, 1, 1)))],
    # 分缝在左，一大片斜着扫过额头
    "side": [
        ("c2", [(3.6, 20.4, -.5), (3.4, 17.6, -.5), (2.7, 14.9, -.5), (1.6, 12.6, -.6), (.4, 10.8, -.9), (-.9, 9.4, -1.2)], 3.8, _owt(-.5, .66)),
        ("a", [(2.2, 20.6, .1), (1.0, 18.0, .25), (-.8, 15.4, .3), (-2.8, 13.2, .2), (-4.6, 11.2, -.1), (-6.0, 9.2, -.5), (-6.9, 6.9, -1.1)], 6.0, ((1.0, .60, .82, -.3, .1), (1.6, 1, 1), (1.3, .68, .86, .7, .1))),
        ("a2", [(-.5, 20.6, -.3), (-2.6, 18.0, -.1), (-4.6, 15.2, -.1), (-6.0, 12.6, -.2), (-6.9, 10.0, -.4), (-7.1, 7.2, -.9), (-6.8, 4.6, -1.5)], 4.6, _owt(-.4)),
        ("c", [(3.7, 20.2, .1), (5.0, 17.4, .3), (6.1, 14.6, .3), (6.8, 12.0, .1), (7.1, 9.4, -.2), (7.0, 6.8, -.8), (6.5, 4.4, -1.5)], 4.8, _two(.4))],
    # 一绺一绺垂到眉下的齐刘海
    "even": [
        ("e", [(-3.2, 20.2, -.2), (-4.9, 17.4, 0), (-6.0, 14.6, 0), (-6.6, 12.1, -.2), (-6.8, 9.6, -.5), (-6.5, 7.2, -1.1)], 4.2, _owt(-.3)),
        ("f", [(3.2, 20.2, -.2), (4.9, 17.4, 0), (6.0, 14.6, 0), (6.6, 12.1, -.2), (6.8, 9.6, -.5), (6.5, 7.2, -1.1)], 4.2, _two(.3)),
        ("b", [(-1.9, 20.3, .1), (-2.9, 17.6, .2), (-3.6, 14.8, .2), (-4.0, 12.4, 0), (-4.0, 10.4, -.4), (-3.7, 8.7, -.9)], 3.5, _owt(-.4, .7)),
        ("d", [(1.9, 20.3, .1), (2.9, 17.6, .2), (3.6, 14.8, .2), (4.0, 12.4, 0), (4.0, 10.4, -.4), (3.8, 8.6, -.9)], 3.5, _two(.4, .7)),
        ("a", [(-.6, 20.4, -.2), (-.9, 17.6, -.1), (-1.2, 14.8, -.1), (-1.5, 12.4, -.25), (-1.5, 10.4, -.6), (-1.1, 8.4, -1.1)], 3.4, ((1, .68, .90, -.3, 0), (1.5, 1, 1))),
        ("c", [(.7, 20.4, 0), (1.1, 17.6, .1), (1.5, 14.8, .1), (1.6, 12.4, -.1), (1.4, 10.2, -.5), (.8, 8.0, -1.0)], 3.4, ((1.5, 1, 1), (1, .70, .90, .5, 0)))],
    # 和 curtain 一样分开，再落几缕碎的在额头上
    "loose": [
        ("a2", [(.2, 20.6, -.4), (-.4, 18.0, -.3), (-1.4, 15.2, -.3), (-2.4, 12.6, -.4), (-2.9, 10.2, -.7), (-2.7, 8.0, -1.1)], 2.6, _owt(-.7, .6)),
        ("b2", [(1.2, 20.6, -.5), (2.2, 18.2, -.5), (3.6, 15.6, -.5), (4.7, 13.2, -.6), (5.2, 11.0, -.8), (5.0, 8.8, -1.1)], 3.2, _two(-.5, .62)),
        ("a", [(-.7, 20.6, .1), (-2.6, 18.4, .3), (-4.6, 15.8, .4), (-6.0, 13.0, .3), (-6.8, 10.0, 0), (-6.9, 7.0, -.5), (-6.2, 4.4, -1.0)], 5.4, ((1.2, .68, .88, -.8, .5), (2.0, 1, 1), (.8, .6, .8, .7, .1))),
        ("b", [(1.8, 20.6, .1), (3.6, 18.4, .3), (5.3, 15.8, .4), (6.5, 13.0, .3), (7.1, 10.0, 0), (6.9, 7.0, -.5), (6.0, 4.6, -1.0)], 5.0, ((2.0, 1, 1), (1.2, .70, .88, .8, .5)))],
    # 中分，八字形让开额头，收在颧骨
    "curtain": [
        ("a2", [(-.4, 20.6, -.5), (-1.5, 18.2, -.5), (-3.2, 15.6, -.5), (-4.6, 13.2, -.6), (-5.5, 11.0, -.8), (-5.7, 9.2, -1.1)], 3.2, _owt(-.4, .66)),
        ("b2", [(.4, 20.6, -.5), (1.5, 18.2, -.5), (3.2, 15.6, -.5), (4.6, 13.2, -.6), (5.5, 11.0, -.8), (5.7, 9.2, -1.1)], 3.2, _two(.4, .66)),
        ("a", [(-1.2, 20.6, .1), (-3.0, 18.4, .3), (-4.9, 15.8, .4), (-6.3, 13.0, .3), (-7.0, 10.0, 0), (-6.9, 7.0, -.5), (-6.0, 4.9, -1.0)], 5.2, ((1.2, .70, .88, -.7, .5), (2.0, 1, 1))),
        ("b", [(1.2, 20.6, .1), (3.0, 18.4, .3), (4.9, 15.8, .4), (6.3, 13.0, .3), (7.0, 10.0, 0), (6.9, 7.0, -.5), (6.0, 4.9, -1.0)], 5.2, ((2.0, 1, 1), (1.2, .70, .88, .7, .5)))],
}


# ---- 一个头的全部发束 ----------------------------------------------------------------------------------
def wave(sh, pts, amp, length, phase=0.0, start=6.0, n=100):
    """沿发束加波浪：左右摆的同时前后也鼓，看着是打着卷垂下来的；只往外鼓，不往身体里去。"""
    c = mesh.catmull(np.array(pts, float), n)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    if amp <= 0:
        return list(c[::3]) + [c[-1]]
    t, m = unit(np.gradient(c, axis=0)), sh.sd(c)[1]
    b = unit(np.cross(t, m))
    g = smooth((s - start) / 9) * amp
    a = 2 * math.pi * (s - start) / (length * (1.12 - .3 * s / s[-1])) + phase
    q = c + b * (g * np.sin(a))[:, None] + m * (.38 * g * (1 + np.cos(a)))[:, None]
    return list(q[::2]) + [q[-1]]


def down(sh, a0, a1, z1, off=(.1, .1), root=.05, p=1.4, step=3.0, z0=25.0):
    """从发旋放射、贴着外壳落到高度 z1，方位从 a0 慢慢偏到 a1。"""
    z = [24.0, 23.0, 21.5, 19.4, 16.8, 14.0, 11.2, 8.4]
    z = [q for q in z + list(np.arange(8.4 - step, z1, -step)) if q > z1 + 1.1 and q <= z0] + [z1]
    t = [(24.0 - q) / (24.0 - z1) for q in z]
    top = [sh.root(a0, .22, root)] if z0 > 22 else []
    return top + [sh.at(a0 + (a1 - a0) * u ** p, q, off[0] + (off[1] - off[0]) * u + 0) for i, (q, u) in enumerate(zip(z, t))]


def swept(sh, a0, a1, G, p, off=0.0, to=(0, 0, 0)):
    """从发旋贴着外壳绕到 G：越往下拐得越快，末端穿过束发点，再顺着 to 伸出去一点，尖藏在皮筋里面。"""
    zs = [q for q in (24.0, 23.0, 21.5, 19.4, 16.8, 14.0, 11.2, 8.6, 6.2, 4.2, 2.4, .8, -.8) if q > G[2] + 1.5]
    t = [(24.0 - q) / (24.0 - G[2]) for q in zs]
    path = [sh.root(a0, .22, .05)] + [sh.at(a0 + (a1 - a0) * u ** p, q, off) for i, (q, u) in enumerate(zip(zs, t))]
    return path + [np.array(G, float), np.array(G, float) + to]


def comb(st):
    """按 Style 把整头的发束摆出来。"""
    sh = shell_of(st.table, st.volume, st.spread)
    X = lambda *p: np.array(p, float)
    g0 = np.random.default_rng(st.seed)
    out, core = [], []

    def L(name, path, width, tips=((1, 1, 1),), chain=None, field=None, **k):
        q = Lock(name, path, width, tips, **k)
        q.chain, q.field = chain, field
        out.append(q)

    def mirror(k, tips):
        t = [tuple(q) + (0,) * (5 - len(q)) for q in tips]
        return tuple(t) if k > 0 else tuple((q[0], q[1], q[2], -q[3], q[4]) for q in t[::-1])

    # ---- 刘海 ----
    w = -1 if st.flip else 1
    for n, pts, width, tips in FRINGES[st.fringe]:
        x0 = pts[0][0]
        top = [sh.root(w * (14 + 5 * min(abs(x0), 3)) * (1 if x0 > 0 else -1), .4, -1.3), sh.top(w * x0 * .42, 1.8, -.06 + pts[0][2] * .5), sh.top(w * x0 * .72, 3.6, -.08 + pts[0][2] * .7)]
        L("bang_" + n, top + [sh.front(w * x, z, o) for x, z, o in pts], width, mirror(w, tips), layer="bang", fan=8, prof=(1, 1.04, 1.12, 1.12, .95), tail=1.35, rows=(11, 6))
    for k in (-1, 1):                                                              # 刘海和鬓角之间垫一片，侧面看不穿帮
        L("fill_" + "rl"[k > 0], [sh.root(k * 34, .4, -1.6), sh.at(k * 38, 21.8, -.9), sh.at(k * 43, 19.6, -.75), sh.at(k * 47, 17, -.75), sh.at(k * 53, 14.6, -.75), sh.at(k * 64, 12.4, -.9), sh.at(k * 78, 10.9, -1.3), sh.at(k * 94, 9.9, -2.0)], 6.2,
          layer="side", fan=8, taper=.5, prof=(1, 1, 1), tail=1.25, rows=(7, 5), thick=.3)
    # ---- 两鬓：从发旋拱过来压住刘海根，垂在耳朵前面；够长就顺着锁骨落到胸前 ----
    line = np.array([(12.4, 8.2, 4.4), (10.2, 7.9, 4.2), (8.2, 7.6, 4.1), (6.0, 7.35, 4.2), (3.0, 7.2, 4.6), (0, 7.2, 5.6), (-4, 7.4, 7.9), (-8, 7.6, 10.3), (-12, 7.6, 12.3), (-16, 7.4, 13.2)])
    for k, n in ((-1, "r"), (1, "l")):
        w, z1 = st.temple[0], st.temple[1 if k > 0 else 2]
        if w <= 0:
            continue
        z = np.array([q for q in line[:, 0] if q > z1 + 1.2] + [z1])
        q = np.stack([k * np.interp(-z, -line[:, 0], line[:, 1]), np.interp(-z, -line[:, 0], line[:, 2]), z], -1)
        q[-1, 0] -= k * .5
        S = sh.side
        path = [sh.root(k * 40), sh.top(k * 1.1, 1.4, -.35), sh.top(k * 2.6, 2.7, 0), sh.front(k * 4.9, 19.9, .15), S(4.4, 17.4, .05, k), S(4.4, 14.9, -.35, k), *q]
        if st.temple_wave:
            path = wave(sh, path, st.temple_wave, st.wave[1], .8, start=12)
        far = z1 < -5
        L("temple_" + n, path, w, mirror(k, ((1.9, 1, 1), (1.1, .62, .84, .35, .2))), layer="side", prof=(1.3, 1.25, 1, 1, .8), tail=1.3, thick=.35,
          rows=(15 if far or st.temple_wave else 11, 7), chain="side_" + n if z1 < 6 else None)
        L("temple_in_" + n, [sh.at(k * 44, 17.0, -1.0), sh.at(k * 46, 14.6, -.8), X(k * 7.9, 5.0, 12.2), X(k * 7.5, 4.6, 10.0), X(k * 7.3, 4.0, 7.6), X(k * 7.0, 3.8, 5.6)], 3.0, layer="side", fan=0, thick=.2,
          prof=(1, 1, .9), taper=.35, tail=1.15, rows=(4, 5))
    # ---- 搭到胸前的长发 ----
    for k, n in ((-1, "r"), (1, "l")) if st.front else ():
        for i, dx in enumerate((0, 1, 1.7)):                                            # 里面一束贴着胸口，外面一束往手臂那边散开，压在披巾边上
            pts = [np.array([k * (x + (.9 + 2.9 * smooth(-z / 22)) * dx), d + (1.4 * smooth(-z / 9) - .5) * min(dx, 1), z]) for x, d, z in st.front]
            top = [sh.root(k * (46 + 14 * dx)), sh.top(k * 1.4, 1.0, -.3), sh.at(k * (50 + 11 * dx), 20.6, .1 - .3 * dx), sh.at(k * (54 + 11 * dx), 17.6, .15 - .3 * dx), sh.at(k * (58 + 11 * dx), 14.4, .1 - .3 * dx)]
            L(f"front_{n}{i}", wave(sh, top + pts[:len(pts) - i], st.wave[0] * .95, st.wave[1], .5 + .55 * i, start=16), st.front_width * (1 - .10 * i),
              mirror(k, ((1.8, 1, 1), (1.4, .84, .955, .35, .2))), layer="side", prof=(1.15, 1.1, 1, 1, .95), tail=1.35, thick=.45, rows=(24, 6), chain="side_" + n)
    side = 52
    # ---- 后面：束起来的 ----
    G = np.array(st.knot, float)
    D = unit(np.array(st.axis[1], float) - st.axis[0]) * 2.0 if st.axis else X(0, -1.0, 0)
    gather = lambda name, G, p, n, off: [
        L(f"{name}{i}", swept(sh, a0, a1, G + [.35 * math.cos(i * 2.4), 0, .35 * math.sin(i * 2.4)], (p + late) * (1 + .06 * (-1) ** i), off + .16 * (-1) ** i, D), wd, ((1, 1, 1),) if i % 3 else ((1.2, .66, .93, -.3, .1), (2.2, 1, 1)),
          layer="top", prof=(1, 1.04, 1.06, .95, .50), taper=.86, tail=2.2, rows=(13, 4), thick=.6)
        for i, (a0, a1, wd, late) in enumerate(n)]
    if st.back in ("tail", "bun", "braid"):
        aG = math.degrees(math.atan2(G[0], G[1] + 1.8))                            # 束在左边时右半头要整个绕过后脑勺
        if abs(G[0]) < 1:
            aG = 180.0
        n = st.gather[1]
        seg = []
        for k in (1, -1):
            to = aG + 360 if aG < 0 and k > 0 else aG - 360 if aG > 0 and k < 0 else aG
            for j, a in enumerate(np.linspace(side, 176, n // 2)):
                seg.append((k * a, to - k * (176 - a) / 124 * 16, 6.2, (.55 if k * G[0] < -1 else 0) + (.32, .45, .22, 0, 0, 0, 0)[j]))      # 要绕过后脑勺的那半边晚一点拐弯
        gather("back_", G, st.gather[0], seg, .1)
        for i, k in enumerate((1, -1)):                                            # 贴着耳朵上沿绕到耳后的一束，发际线就靠它
            b = ((aG - k * 100 + 180) % 360) - 180
            L(f"ear_{i}", [sh.at(k * 74, 13.6, -.9), sh.at(k * 88, 11.4, -.9), sh.at(k * 104, 8.5, -1.0), sh.at(k * 100 + b * .30, 6.4, -.9), sh.at(k * 100 + b * .66, (4.0 + G[2] + 1.2) / 2, -.7), G, G + D], 5.2, layer="mid", fan=0, thick=.35, taper=.8, prof=(.8, 1, 1, .6), rows=(9, 3))
        for i, a in enumerate((106, 130, 156, -156, -130, -106)):         # 里层：从耳后往束发点拉，下颌底下看过去不是空的
            b = ((aG - a + 180) % 360) - 180
            L(f"nape_{i}", [sh.at(a, 9.5, -3.2), sh.at(a + b * .2, 6.6, -2.3), sh.at(a + b * .55, 4.2 + .3 * (G[2] - 1.6), -1.4), G + [0, .4, .1]], 4.2, layer="nape", fan=0, thick=.2, taper=.8, prof=(1, 1, .6), rows=(4, 2))
    if st.back == "tail":
        tb = Tube(st.axis, st.out, st.girth)
        r = float(np.mean((tb.a + tb.b)[20:120]) / 2)
        for i in range(st.strands):
            a = 360 * i / st.strands + g0.uniform(-8, 8)
            e = 1 - .10 * (i % 3) - g0.uniform(0, .05)
            u = np.linspace(0, e, 12)
            path = [tb.at(a + st.twist * q, q, (.25 if i % 2 else -.15) * min(q * 6, 1)) for q in u]
            t = 1 if i % 2 else -1
            L(f"front_t{i}", wave(tb, path, st.wave[0], st.wave[1], .5 * (i % 3), start=3, n=80), 2 * math.pi * r / st.strands * 1.75, mirror(t, ((2.0, 1, 1), (1.2, .62, .86, .7, .3))), field=tb, chain="hair_tail",
              layer="mid", fan=5, thick=.35, ridge=.34, prof=(1, 1.05, 1.1, .95, .8), tail=1.2, rows=(14, 6), shine=(.22 + .04 * (i % 3), 2.4))      # 名字用 front 开头：paint_lock 给这类束的影子淡一档
    if st.back == "braid":
        tb = Tube(st.axis, st.out, st.girth)
        n = st.strands
        for i in range(2 * n):                                                     # 左右交替压着往中间编，一瓣压一瓣
            k, u0, du = 1 if i % 2 else -1, .015 + .86 * i / (2 * n), .86 / n
            path = [tb.at(k * a, min(u0 + du * q, .97), o) for a, q, o in ((150, -.25, -.7), (112, .0, -.05), (72, .30, .25), (34, .72, .28), (2, 1.20, -.02), (-26, 1.6, -.7))]
            w = 1.72 * float(np.interp(u0 + du * .5, tb.u, tb.a))
            L(f"front_p{i}", path, w, field=tb, chain="hair_tail", layer="mid", fan=0, thick=.5, ridge=.36, prof=(.75, 1.05, 1.05), taper=.58, tail=1.9, rows=(4, 3), shine=(.42, .9) if i % 3 == 0 else None)
        c = tb.C[int(len(tb.C) * .885)]
        for i in range(5):                                                         # 辫梢散开的一小把
            a = 360 * i / 5
            q = [tb.at(a, .86, -.5), tb.at(a, .92, .0), tb.at(a, .97, .15), tb.C[-1] + (tb.at(a, .97) - tb.C[-6]) * .8 + tb.T[-1] * (1.2 + .5 * (i % 2)), tb.C[-1] + tb.T[-1] * (3.4 + .8 * (i % 3))]
            L(f"front_e{i}", q, 1.7, field=tb, chain="hair_tail", layer="mid", fan=0, prof=(.7, 1, 1), taper=.4, thick=.2, ridge=.34, rows=(3, 4))
    if st.back == "bun" or st.half:
        c, r, h, o = (G + [0, -1.7, 0], *st.bun, (0, -1, .10)) if st.back == "bun" else (X(0, -15.0, 9.9), 2.95, 2.2, (0, -1, .22))
        ball = Ball(c, o, r, h)
        name = "half_b" if st.half else "bun_"
        core.append(ball)
        for i in range(4):                                                         # 外圈四瓣首尾相压，中间再绕两瓣
            path = [ball.at(90 * i + 165 * q - 20, 84 - 26 * q, -.55 + 1.05 * math.sin(math.pi * min(q * 1.1, 1)) ** .7 - .5 * q) for q in np.linspace(0, 1, 7)]
            L(f"{name}{i}", path, r * .98, field=ball, layer="top", fan=0, thick=.5, ridge=.34, prof=(.6, 1, 1), taper=.55, tail=2.2, rows=(6, 4), shine=(.4, 1.4))
        for i in range(2):
            path = [ball.at(180 * i + 215 * q + 40, 50 - 36 * q, .15 + .35 * q) for q in np.linspace(0, 1, 7)]
            L(f"{name}c{i}", path, r * .72, field=ball, layer="top", fan=0, thick=.5, ridge=.36, prof=(.6, 1, 1), taper=.5, tail=2.2, rows=(5, 4), shine=(.4, 1.1))
    if st.half:
        T = c + [0, 1.4, 0]
        gather("half_", T, 1.7, [(k * a, k * (180 - (180 - a) * .10), 6.2, 0) for k in (1, -1) for a in (58, 90, 122, 152)] + [(180, 180, 6.0, 0)], .15)
        for k in (1, -1):                                                          # 两侧各两条拧成绳的发束，从太阳穴绕到后面的小揪
            for j, (z0, zm, a0) in enumerate(((15.6, 13.6, 50), (12.6, 11.2, 58))):
                base = mesh.catmull(np.array([sh.at(k * a0, z0 + 1.4, -.9), sh.at(k * (a0 + 14), z0, .35), sh.at(k * 98, zm + .2, .75), sh.at(k * 128, zm - .8, .8), sh.at(k * 156, zm - 1.4 + .8 * j, .8), T + [k * 1.6, -.9, -.4 * j]]), 80)
                m, t = sh.sd(base)[1], unit(np.gradient(base, axis=0))
                b, s = np.cross(t, m), np.linspace(0, 1, 80)
                for q in range(2):
                    a = 2 * math.pi * 1.7 * s + math.pi * q + j
                    e = .72 * np.clip(np.minimum(s, 1 - s) * 8, 0, 1)
                    L(f"half_r{'lr'[k < 0]}{j}{q}", list((base + b * (e * np.cos(a))[:, None] + m * (e * np.sin(a) * .8)[:, None])[::4]), 2.15, layer="mid", fan=0, thick=.42, ridge=.42, prof=(.6, 1, 1, .9), taper=.86, tail=2,
                      rows=(13, 2), cols=2, shine=(.35, 1.2))
    # ---- 后面：放下来的 ----
    if st.back in ("bob", "long"):
        free, long = st.back == "long", st.fall[1] < -14
        n, zt = (6, 13.2) if st.half else (7, 25.0)
        a = np.concatenate([np.linspace(side + (22 if st.half else 0), 172, n), -np.linspace(side + (22 if st.half else 0), 172, n)[::-1]])
        lo = 97 if free else min(st.tuck)
        for i, a0 in enumerate(a):
            k = 1 if a0 > 0 else -1
            q = (abs(a0) - abs(a).min()) / (172 - abs(a).min())                    # 0 最靠前，1 正后
            lo1 = lo if free else st.tuck[0 if k > 0 else 1]
            a1 = k * (lo1 + (174 - lo1) * q ** .85)
            z1 = st.fall[0] + (st.fall[1] - st.fall[0]) * smooth(q * 1.3) + (3.2 * math.sin(i * 2.1 + st.seed) if long else (.45 if st.fall[1] > -5 else 1.1) * (-1) ** i)
            name = "hair_%d" % min(int((a1 % 360 - lo) / (360 - 2 * lo) * st.groups), st.groups - 1)
            path = down(sh, a0, a1, z1, (.05, .15 + .25 * (i % 2)), p=1.15 if lo1 < 98 or free else .55, z0=zt)
            if zt < 22:
                path = [sh.at(a0, 14.6, -1.5)] + path
                path[1] = sh.at(a0, 13.0, -.7)
            if st.wave[0]:
                path = wave(sh, path, st.wave[0], st.wave[1], .9 * (i % 3), start=13 if zt < 22 else 24)
            if st.curl[0]:
                o = sh.sd(path[-1])[1]
                path = curl(path, st.curl[0], abs(st.curl[1]), o * [1, 1, 0] * (-1 if st.curl[1] > 0 else 1) + [.25 * (-1) ** i, 0, 0])
            L(f"{'front_b' if long else 'back_'}{i}", path, 6.0 if not free else 5.4 if not st.half else 5.8, mirror(-k if i % 2 else k, ((1.9, 1, 1), (1.6, .84, .955, .4, .2)) if long else ((1.9, 1, 1), (1.6, .86, .97, .3, 0))),
              chain=name, layer="top" if zt > 22 else "mid", fan=12 if zt > 22 else 0, prof=(1, 1, .95, .95, .85) if long else (1, 1, 1, 1, .9), tail=1.45 if long else 1.7, thick=.6, rows=(25, 4) if long and st.wave[0] else (14, 5))
        for k in (1, -1):                                                          # 掖到耳后的那一侧，耳朵上沿到耳后这条发际线
            if not free and st.tuck[k < 0] > 98:
                L("ear_" + "rl"[k > 0], [sh.at(k * z[0], z[1], z[2]) for z in ((70, 15.0, -.6), (82, 12.6, -.6), (96, 10.2, -.8), (107, 7.4, -.8), (113, 4.0, -.6), (115, .8, -.5), (113, st.fall[0] - .6, -.6))], 4.6,
                  ((1.4, .8, .93, -.3, 0), (1.8, 1, 1)), chain="hair_%d" % (0 if k > 0 else st.groups - 1), layer="mid", fan=0, thick=.4, prof=(.8, 1, 1, 1), tail=1.4, rows=(9, 4))
        m = 5 if long else 9
        for i, a0 in enumerate(np.linspace(100, 260, m)):                          # 里层垫一圈，外层分叉之间不透光；短发还要挡住后颈
            a1 = a0 if free else a0
            z1 = st.fall[0] + (st.fall[1] - st.fall[0]) * smooth((1 - abs(a0 - 180) / 82) * (4 if long else 1.7)) + (2.2 if long else .8) + 1.2 * (i % 2)
            name = "hair_%d" % min(int((a1 - lo) / (360 - 2 * lo) * st.groups), st.groups - 1)
            path = [sh.at(a0, 11, -2.9), sh.at(a0, 8, -2.3)] + [sh.at(a0, z, -1.5 if z > 0 else -.8) for z in np.arange(4.5, z1 + 1, -3.5)] + [sh.at(a1 + 3 * (-1) ** i, z1, -1.0)]
            if st.wave[0]:
                path = wave(sh, path, st.wave[0] * .7, st.wave[1], 1.7 + i, start=10, n=80)
            L(f"nape_{i}", path, 8.0 if long else 6.0, ((1.4, 1, 1), (1, .7, .9, .5, .2)), chain=name, layer="nape", fan=0, thick=.3, prof=(1, 1, .9), tail=1.2, cols=2, rows=(15, 4) if long and st.wave[0] else (7, 4))
    # ---- 细碎的飞丝 ----
    for i in range(st.wisps):
        k, j = 1 if i % 2 else -1, i // 2
        a, z0, dz = (66, 17.5, 11.5) if j == 0 else (104, 11.5, 9.5)
        L(f"wisp_{i}", [sh.at(k * a, z0, -.3), sh.at(k * (a + 3), z0 - dz * .2, .5), sh.at(k * (a + 5), z0 - dz * .5, 1.15), sh.at(k * (a + 5), z0 - dz * .8, 1.2 + .5 * (k > 0)), sh.at(k * (a + 2), z0 - dz, .4)], .26, taper=.45, fan=0, prof=(.4, 1, 1),
          thick=.03, ridge=.5, rows=(6, 6), cols=2, layer="wisp")
    return sh, out, core


def plug(ball):
    """髻里面的芯子：和底帽一样只有深色，瓣缝里不透光。"""
    az, q = np.linspace(0, 360, 11), np.linspace(12, 168, 6)
    R = np.stack([[ball.c + (ball.at(a, b) - ball.c) * .84 for a in az] for b in q])
    R[:, -1] = R[:, 0]
    v, f = mesh.loft(R, closed=False)
    n = len(v)
    v = np.concatenate([v, [ball.c + ball.o * ball.h * .84, ball.c - ball.o * ball.h * .84]])
    f += [[j + 1, j, n] for j in range(10)] + [[n - 11 + j, n - 10 + j, n + 1] for j in range(10)]
    if hair.volume(v, f) > 0:
        f = mesh.flip(f)
    U, V = np.meshgrid(np.linspace(0, 1, 11), np.linspace(.1, .9, 6))
    uv = np.concatenate([np.stack([U.ravel(), V.ravel()], -1), [[.5, .02], [.5, .98]]])
    L = Lock("core", [], 60, layer="scalp")
    L.chain, L.field = None, ball
    return dict(v=v, f=f, uv=uv, back=np.zeros(len(v)), u=uv[:, 1], frame=None, thin=np.ones(len(v)), lock=L, grooves=[])


@functools.lru_cache(4)
def compose(st):
    """全部发束、它们在图集里的位置、飘动链。build 和 mats 都从这里取。"""
    sh, locks, core = comb(st)
    sk, ms = hair.Skull(), []
    for L in locks:
        m = hair.solid(L.field or sh, L, sk)
        near = np.where(m["back"] > 0, *((.38, .5) if L.layer == "bang" else (.22, .34)))
        if not L.fan:
            near = near - .75 * (1 - smooth(m["u"] / .16))
        for _ in range(3):
            d, n = sk.sd(m["v"])
            m["v"] = m["v"] + n * np.clip(near - d, 0, None)[:, None]
        ms.append(m)
    cap = hair.scalp(sh, sk, st.hairline)
    cap["lock"].chain = cap["lock"].field = None
    d, n = sh.sd(cap["v"])                                                         # 头顶那一圈往上垫到发束底下：贴着轮廓斜看过去，束和束的缝里不漏天光
    cap["v"] = cap["v"] + n * (np.clip(-.22 - d, 0, None) * np.interp(cap["uv"][:, 1], [.22, .42], [1, 0]))[:, None]
    ms += [cap, *map(plug, core)]
    long = lambda m: m["frame"].s[-1]                                              # 很长的束在图集里压短一截：发丝是顺着走的，竖着少一点看不出来
    box = [dict(m, frame=m["frame"] and SimpleNamespace(s=[min(long(m), 20 + (long(m) - 20) * .55)])) for m in ms]
    hair.pack(box, st.size)
    for m, q in zip(ms, box):
        m["rect"], m["tex"] = q["rect"], q["tex"]
    hair.occlude(ms)
    return sh, ms, chains(st, ms)


# ---- 飘动链 -------------------------------------------------------------------------------------------
def chains(st, ms):
    """{链名: (控制点, 稠密折线)}。束起来的沿 axis，散着的取这一组发束的平均。"""
    out, g = {}, {}
    for m in ms:
        if m["lock"].chain and m["lock"].chain != "hair_tail":
            g.setdefault(m["lock"].chain, []).append(m)
    if any(m["lock"].chain == "hair_tail" for m in ms):
        tb = next(m["lock"].field for m in ms if m["lock"].chain == "hair_tail")
        u = np.linspace(0, .96, st.nodes + 1)
        out["hair_tail"] = np.stack([np.interp(u, tb.u, tb.C[:, k]) for k in range(3)], -1)
    for name, q in sorted(g.items()):
        z0 = 9.0 if st.back != "bob" else 8.0
        rows = []
        for m in q:
            fr = m["frame"]
            low = np.nonzero(fr.C[:, 2] < z0)[0]
            if len(low) > 8:
                s0 = fr.s[low[0]]
                n = nodes(st, name)
                rows.append((m["lock"].width * (fr.s[-1] - s0), np.stack([fr.at((s0 + (fr.s[-1] - s0) * j / n) / fr.s[-1])[0] for j in range(n + 1)])))
        if rows:
            w = np.array([r[0] for r in rows])
            out[name] = sum(a * r[1] for a, r in zip(w / w.sum(), rows))
    return out


def nodes(st, name):
    if name[:4] == "side":
        return 5 if st.front else 4 if min(st.temple[1:]) < -8 else 2
    return st.nodes


def along(P, v):
    """顶点落在链上第几节（小数），链头以上是负的。"""
    c = mesh.catmull(P, 160)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    node = s[[int(np.argmin(np.linalg.norm(c - p, axis=1))) for p in P]]
    i = cKDTree(c).query(v)[1]
    q = np.interp(s[i], node, np.arange(len(P)))
    d = (v - c[0]) @ unit(c[4] - c[0]) / max(node[1], 1e-6)
    return np.where((i < 3) & (d < 0), d, q)


def spring(name, P, v, mask=None, feel=None):
    n = len(P) - 1
    q = along(P, v)
    w = np.stack([np.clip(q - j + .5, 0, 1) if j else np.clip(q + .5, 0, 1) for j in range(n)] + [np.zeros(len(v))])
    if mask is not None:
        w = w * mask
    r = dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(n)})
    return dict(r, feel=feel) if feel else r


def feel(st, name):
    if name == "hair_tail" and st.axis[-1][1] > 0:                                 # 搭过肩膀垂在胸前的，摆得小、贴得住
        return dict(kind="hair", stiff=.72, drag=.50, gravity=.22, radius=.016, limit=20)
    return None


# ---- 束发的皮筋和纸带 -----------------------------------------------------------------------------------
def tie(st):
    """皮筋：一圈带竖棱的鼓环；纸带：一截高的筒，加两片往下岔开的纸。UV 左半张是圈，右半张是片。"""
    tb = Tube(st.axis, st.out, st.girth)
    paper = st.tie == "paper"
    where = [.0] if st.back == "tail" else [.0, .885]
    P, F, U, n = [], [], [], 0

    def put(v, f, uv):
        nonlocal n
        if hair.volume(v, f) > 0:
            f = mesh.flip(f)
        P.append(v), U.append(uv), F.extend([[i + n for i in q] for q in f])
        n += len(v)
    for w in where:
        i = int(np.argmin(abs(tb.u - w - .02)))
        c, t, o, b = tb.C[i], tb.T[i], tb.O[i], tb.B[i]
        m = 33
        r0 = (1.62 if paper else 1.32) if w == 0 else 1.0
        rows = ((-1.5, -.35), (-1.45, .0), (-.9, .10), (0, .16), (.9, .10), (1.45, .0), (1.5, -.35)) if paper else ((-.62, -.45), (-.66, -.12), (-.45, .22), (0, .36), (.45, .22), (.66, -.12), (.62, -.45))
        a = np.linspace(0, 2 * math.pi, m)
        R = np.stack([c + t * h * (1 if w == 0 else .7) + (o[None] * np.cos(a)[:, None] + b[None] * np.sin(a)[:, None]) * (r0 + e + (0 if paper else .05 * np.where(np.arange(m) % 2, 1, -1) * (e > 0))[:, None] if not paper else r0 + e)
                      for h, e in rows])
        R[:, -1] = R[:, 0]
        v, f = mesh.loft(R, closed=False)
        put(v, f, np.stack([np.tile(np.linspace(.02, .48, m), len(rows)), np.repeat(np.linspace(.98, .02, len(rows)), m)], -1))
    if paper:
        for k in (-1, 1):                                                          # 贴着发束背后往外岔开，下端斜剪
            q = np.array([[k * .5, -1.75, -.6], [k * 1.4, -2.75, -2.6], [k * 2.6, -3.5, -5.4], [k * 3.6, -3.9, -8.6], [k * 4.3, -4.0, -11.6 - .8 * (k > 0)]]) + tb.C[2] + [0, -.1, 0]
            c = mesh.catmull(q, 11)
            t = unit(np.gradient(c, axis=0))
            m = unit(np.array([k * .30, -1, .12]) - t * (t @ np.array([k * .30, -1, .12]))[:, None])
            b = np.cross(t, m)
            hw = np.interp(np.linspace(0, 1, 11), [0, .15, .5, 1], [.8, 1.5, 2.3, 3.0])
            R = []
            for j in range(11):
                cut = t[j] * (.0 if j < 10 else 1.0)
                fold = .10 * math.sin(j * .9)
                R.append([c[j] + b[j] * hw[j] * x + m[j] * (h + fold * (1 - abs(x))) + cut * x * k * -.7 for x, h in ((-1, 0), (-.94, .07), (0, .16), (.94, .07), (1, 0), (.94, -.07), (0, .02), (-.94, -.07))])
            v, f = mesh.loft(np.array(R), closed=True, caps=(True, True))
            x = np.tile([.52, .54, .75, .96, .98, .96, .75, .54], 11)
            put(v, f, np.concatenate([np.stack([x, np.repeat(np.linspace(.96, .06, 11), 8)], -1), [[.75, .98], [.75, .03]]]))
    return np.concatenate(P), F, np.concatenate(U)


def paint_tie(st, path, n=256):
    from PIL import Image
    c = rgb(st.tie_color)
    y, x = np.mgrid[0:n, 0:n] / n
    cool = np.array([.72, .70, .84])
    img = np.ones((n, n, 3)) * c
    ring = x < .5
    if st.tie == "paper":
        k = .55 * (np.abs(y - .5) > .40) * ring + .8 * (np.abs((x * 2 % 1) - .5) < .012) * ring
        k = k + ~ring * (.55 * np.exp(-((x - .75) / .008) ** 2) * (y > .1) + .6 * (np.abs(x - .75) > .215) + .5 * smooth((.10 - y) / .08))      # 纸片中间一道折痕，靠近结的地方压暗
    else:
        k = .75 * (np.cos(x * 2 * math.pi * 32 / .46) < -.35) + .4 * (np.abs(y - .5) > .36)
        img = img + (1 - img) * (.20 * np.exp(-((y - .38) / .07) ** 2))[..., None]
    img = img * (1 - np.clip(k, 0, 1)[..., None] * (1 - cool))
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


# ---- 对外 ---------------------------------------------------------------------------------------------
def build(b=None, st=None):
    st = st or Style()
    sh, ms, ch = compose(st)
    out = []
    for name, layers, ink, color in (("hair_cap", ("scalp",), 0, st.ink), ("hair", ("bang", "side", "top", "mid", "nape"), st.ink_w, st.ink), ("hair_wisp", ("wisp",), st.ink_w * .35, st.dark)):
        g = [m for m in ms if m["lock"].layer in layers]
        if not g:
            continue
        v, f = mesh.join([(m["v"], m["f"]) for m in g])
        own = np.concatenate([[m["lock"].chain or ""] * len(m["v"]) for m in g])
        sp = [spring(k, P, v, (own == k).astype(float), feel(st, k)) for k, P in ch.items() if (own == k).any()]
        out.append(hair.Strands(name, H.world(v, CHIN), f, "cuts_woman_hair", np.concatenate([m["tex"] for m in g]), ink, color, bones={"Head": np.ones(len(v))}, springs=sp,
                                normals=np.concatenate([hair.shading(m["lock"].field or sh, m) for m in g]), thin=np.concatenate([m["thin"] for m in g])))
    if st.tie and st.back in ("tail", "braid"):
        v, f, uv = tie(st)
        out.append(Part("hair_tie", H.world(v, CHIN), f, "cuts_woman_tie", uv, .0007, st.ink if st.tie != "paper" else "#5A5468", bones={"Head": np.ones(len(v))}, springs=[spring("hair_tail", ch["hair_tail"], v, None, feel(st, "hair_tail"))]))
    return out


def mats(texdir, st=None):
    from PIL import Image
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    _, ms, _ = compose(st)
    S = st.size
    img = np.tile(rgb(st.dark), (S, S, 1))
    for i, m in enumerate(ms):
        x, y, w, h = m["rect"]
        img[y - 5:y + h + 5, x - 5:x + w + 5] = np.pad(hair.paint_lock(st, m, w, h, 40 + i), ((5, 5), (5, 5), (0, 0)), mode="edge")
    path = texdir + "/cuts_woman_hair.png"
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    out = {"cuts_woman_hair": Mat("#FFFFFF", st.shade, path, kind="hair", edge=.44)}
    if st.tie and st.back in ("tail", "braid"):
        out["cuts_woman_tie"] = Mat("#FFFFFF", "#BDB6D6" if st.tie == "paper" else "#B4AECB", paint_tie(st, texdir + "/cuts_woman_tie.png"), kind="cloth")
    return out


# ---- 谁用哪一款 ----------------------------------------------------------------------------------------
_c = lambda dark, mid, tip, gloss, line, ink, shade="#D6D0E4", warm="#9A6F68": dict(dark=dark, mid=mid, tip=tip, gloss=gloss, line=line, ink=ink, shade=shade, warm=warm)
_OVER = dict(knot=(5.4, -7.6, 1.6), out=((1, -.4, .2), (.8, -.3, .7), (.8, .1, .8), (.7, .8, .5), (.35, 1, .2), (.2, 1, 0), (.1, 1, 0), (.1, 1, 0), (.1, 1, 0)))
_mirror = lambda q: tuple((-p[0], *p[1:]) for p in q)
_NURSE = ((5.4, -7.6, 1.6), (7.7, -6.4, 1.6), (9.8, -2.4, 1.6), (11.0, 3.6, -.8), (11.4, 9.8, -6.5), (10.0, 14.0, -13.5), (8.6, 14.6, -19.5), (9.6, 14.6, -24.5), (10.4, 14.4, -28.0))
_DAY = ((6.2, -6.4, 1.2), (8.0, -4.9, 1.4), (9.6, -1.6, 1.0), (10.4, 3.4, -.4), (10.4, 8.2, -4.6), (9.4, 11.2, -9.4), (8.4, 12.4, -14.5))

WEAR = {
    "nurse": Style(**_c("#2B2231", "#463A4C", "#62526A", "#8E7A98", "#221A28", "#1D1622"), fringe="sweep", temple=(2.2, -1.5, -.5), **_OVER, axis=_NURSE, gather=(1.45, 12),
                   girth=((0, .9, .9), (.12, 2.3, 1.7), (.42, 3.4, 2.2), (.72, 2.9, 1.9), (.9, 1.7, 1.2), (1, .7, .6)), wave=(.35, 15), strands=6, twist=55, nodes=5, tie_color="#2F2538"),
    "clerk_day": Style(**_c("#6F554B", "#967668", "#B1917F", "#D8BBA6", "#634839", "#3C2A24", "#D3C6DE", "#B98A74"), fringe="soft", temple=(2.4, 1.0, -.5), volume=.97,
                       **{"knot": _DAY[0], "out": _OVER["out"][:7]}, axis=_DAY, gather=(1.45, 12), girth=((0, .9, .9), (.16, 2.0, 1.5), (.5, 2.5, 1.7), (.8, 1.7, 1.2), (1, .7, .5)), wave=(.3, 14), strands=5, twist=30, nodes=3,
                       tie_color="#2E2A30"),
    "clerk_night": Style(**_c("#1F1F27", "#33343E", "#4B4C59", "#717486", "#191920", "#131319"), fringe="heavy", temple=(2.4, -4.2, -3.6), knot=(0, -11.4, 2.0), gather=(1.45, 12),
                         axis=((0, -11.4, 2.0), (0, -13.6, .9), (.2, -15.6, -2.6), (.4, -16.6, -8), (0, -16.6, -14.5), (-.5, -16.0, -22)), out=((0, -1, .9), (0, -1, .6), (0, -1, .2), (0, -1, 0), (0, -1, 0), (0, -1, 0)),
                         girth=((0, .9, .9), (.14, 2.6, 1.8), (.45, 4.0, 2.4), (.78, 3.3, 1.9), (1, 1.8, 1.0)), wave=(.55, 11), strands=7, twist=35, nodes=4, tie_color="#26252C", wisps=4),
    "cafe_owner": Style(**_c("#2D201E", "#4A3733", "#67504A", "#94786B", "#241917", "#1C1312"), table="bob", back="bob", fringe="side", temple=(3.2, 1.0, 0), fall=(-.4, -1.4), curl=(3.8, 80), tuck=(126, 80), volume=.95, nodes=2, groups=5, wisps=2, tie=""),
    "miko": Style(**_c("#1C1820", "#2E2932", "#443D4A", "#73697C", "#16131A", "#110E14"), fringe="even", temple=(3.5, -14.5, -14.5), knot=(0, -12.4, -2.6), gather=(1.45, 12),
                  axis=((0, -12.4, -2.6), (0, -14.3, -5.0), (0, -15.4, -11), (0, -16.0, -20), (0, -16.9, -32), (0, -18.4, -44), (0, -19.6, -52)),
                  out=((0, -1, .6), (0, -1, .3), (0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, 0)), girth=((0, 1.0, 1.0), (.07, 1.9, 1.6), (.35, 3.6, 2.0), (.65, 3.5, 1.8), (.88, 2.2, 1.2), (1, .7, .5)),
                  strands=8, twist=10, nodes=6, tie="paper", tie_color="#F7F5FA", wisps=2),
    "accessory_owner": Style(**_c("#8B7280", "#B79DA5", "#CDB5B9", "#EFDCDA", "#7A6270", "#4B3A46", "#CFC2DE", "#CFA09A"), table="long", back="long", half=True, fringe="curtain", temple=(3.4, -13, -12), temple_wave=1.2, spread=(1.14, 1.0),
                             fall=(-30, -37), wave=(1.95, 18.5), curl=(4.2, -85), nodes=5, groups=6, wisps=0, tie=""),
    "fortune": Style(**_c("#471F2E", "#6E3445", "#89495A", "#B87684", "#3A1322", "#260D18", "#D0C0DC", "#A0544E"), table="long", back="long", fringe="loose", temple=(0, 0, 0),
                     front=((8.2, 4.6, 11.5), (8.5, 4.4, 8.5), (8.9, 5.2, 4.5), (9.5, 7.4, 0), (10.4, 10.0, -5), (11.4, 12.4, -11), (12.2, 13.6, -18), (12.8, 13.8, -26), (12.4, 13.4, -36)), front_width=5.0, spread=(.80, .66),
                     fall=(-36, -40), wave=(1.8, 19), curl=(4.0, -80), nodes=5, groups=5, wisps=2, tie=""),
    "crowd_office_f": Style(**_c("#2B2322", "#453836", "#5E4E4A", "#8A766C", "#221A19", "#1A1312"), fringe="side", flip=True, temple=(1.9, 3.5, 3.5), back="bun", knot=(0, -11.6, 3.0), gather=(1.45, 12), volume=.95, tie="", wisps=0),
    "crowd_casual_f": Style(**_c("#573A2C", "#7D5743", "#9B7359", "#CBA083", "#492F23", "#2F1E17"), table="bob", back="bob", fringe="soft", temple=(3.6, -5.5, -5.5), fall=(2.5, -6.0), curl=(5.4, -78), volume=.93, nodes=3, groups=5, wisps=2, tie=""),
    "crowd_mother": Style(**_c("#43352B", "#64513F", "#7E6952", "#AC9476", "#382B22", "#251C16"), fringe="curtain", temple=(2.0, 1.5, 1.5), back="braid", knot=(-5.6, -7.4, 1.6), out=_mirror(_OVER["out"][:7]),
                          axis=_mirror(((5.6, -7.4, 1.6), (7.9, -6.1, 1.7), (9.9, -2.2, 1.4), (10.7, 3.4, -1.4), (10.7, 9.9, -7.0), (10.0, 13.6, -13.0), (8.8, 14.4, -20.5))),
                          girth=((0, 1.0, 1.0), (.1, 2.1, 1.7), (.45, 2.3, 1.8), (.8, 1.7, 1.35), (.885, 1.0, .9), (.95, 1.3, 1.0), (1, 1.0, .8)), strands=7, nodes=4, tie_color="#8C4A44", wisps=2),
}
_hue = {                                                                           # 路人的自然发色
    "black": _c("#211E24", "#35313A", "#4C4752", "#7A7284", "#1A171D", "#141117"),
    "brown": _c("#38291F", "#574235", "#735A49", "#A58670", "#2D2019", "#211712"),
    "chestnut": _c("#4F2F26", "#754838", "#925F4B", "#C48E74", "#41251D", "#2B1813"),
    "flaxen": _c("#7C6349", "#A88B69", "#C1A583", "#E6CDA9", "#6A533B", "#41321F", "#D3C6DE", "#BC8F76"),
    "mocha": _c("#463A36", "#6A5A52", "#86766C", "#B5A294", "#392F2B", "#271F1D"),
}
COLORS = {
    "crowd_office_f": [replace(WEAR["crowd_office_f"], **_hue[k]) for k in ("black", "chestnut", "mocha")],
    "crowd_casual_f": [replace(WEAR["crowd_casual_f"], **_hue[k]) for k in ("black", "flaxen", "mocha")],
    "crowd_mother": [replace(WEAR["crowd_mother"], **_hue[k], tie_color=c) for k, c in (("black", "#4E6A86"), ("chestnut", "#5C6B4A"), ("flaxen", "#7A4B52"))],
}
