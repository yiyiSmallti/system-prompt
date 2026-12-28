"""长裤：腰头、皮带、裤身、裤脚翻边、贴袋，短裤和卷边裤连露出来的小腿一起。左右两条腿各占一块贴图。

    w = closet.outfit(trousers=dict(st=trousers.WEAR["player_male"]))

裤腿的横向位置用 c：0 外侧缝，-.5 前中线（烫迹线），+.5 后中线，±1 内侧缝；躯干那段只到 ±CF，正好是前中、后中，
往下从裆弯接出内侧那几列。竖向用高度 Z（厘米），裆底那几列的 Z 只是个编号。
褶子写成一张表，网格按它起伏，贴图按同一张表的坡度分出明暗两块，形体和画永远对得上。
"""
import os
from dataclasses import dataclass, field, replace

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator

import body as B
import legs
import mesh
import parts as PT
from parts import Mat, Part

CF = .711                                  # 前中、后中在 c 上的位置
Z0, Z1 = 90.5, 76.5                        # 裆弯从哪里开始、到哪里成为一圈完整的裤腿
TEX = 2048

# 裤腿截面：高度、中心 x、半宽、前沿 y、后沿 y（厘米）。中心跟着 legs.SHAPE 的腿走，男主角那条的宽窄是从设定图四面量的
CUTS = {
    # 男主角的校服裤：直、修长，侧面膝盖以下顺着往后走；照设定图逐行量。侧面图上两条腿前后错开，前沿量的是近处这条
    "uniform": [
        [80, 8.5, 8.05, -9.8, 9.2], [76, 8.6, 7.35, -9.5, 7.8], [72, 8.65, 6.85, -9.1, 7.2], [67, 8.6, 6.3, -8.3, 7.0],
        [61, 8.67, 5.75, -7.3, 7.0], [56, 8.63, 5.3, -6.3, 7.1], [53, 8.8, 5.35, -5.8, 7.8], [50, 9.0, 5.25, -5.1, 8.1],
        [47, 9.25, 5.35, -4.2, 9.0], [43, 9.45, 5.6, -3.2, 10.1], [39, 9.3, 5.7, -2.5, 10.5], [34, 9.05, 5.52, -1.8, 10.45],
        [28, 8.75, 5.15, -1.3, 10.15], [23, 8.25, 5.2, -1.5, 9.85], [19.2, 8.2, 4.95, -1.9, 9.6], [15.2, 8.25, 5.6, -3.4, 10.0],
        [12.2, 8.2, 5.2, -4.0, 9.3], [10, 8.2, 5.15, -4.5, 9.1], [6, 8.3, 5.2, -4.9, 9.4]],
    "slacks": [
        [80, 8.05, 8.00, -9.3, 9.7], [76, 8.10, 7.30, -8.6, 9.0], [72, 8.15, 6.75, -8.0, 8.4], [67, 8.20, 6.25, -7.3, 7.7],
        [61, 8.25, 5.75, -6.6, 7.0], [56, 8.30, 5.30, -6.1, 6.8], [53, 8.40, 5.35, -6.0, 7.2], [50, 8.50, 5.25, -5.4, 7.4],
        [47, 8.60, 5.35, -4.9, 8.1], [43, 8.80, 5.65, -4.2, 9.0], [39, 8.90, 5.75, -3.9, 9.4], [34, 8.90, 5.60, -3.6, 9.4],
        [28, 8.85, 5.35, -3.5, 9.2], [23, 8.75, 5.20, -3.6, 9.0], [19.2, 8.70, 5.05, -4.4, 8.9], [15.2, 8.70, 5.85, -5.9, 9.6],
        [12.2, 8.70, 5.20, -6.2, 9.0], [10, 8.70, 5.15, -6.5, 9.1], [6, 8.70, 5.20, -6.9, 9.4]],
    "slim": [
        [80, 8.05, 7.90, -9.1, 9.5], [76, 8.10, 7.10, -8.3, 8.8], [72, 8.15, 6.50, -7.7, 8.1], [67, 8.20, 6.00, -7.0, 7.4],
        [61, 8.25, 5.50, -6.3, 6.6], [56, 8.30, 5.10, -5.8, 6.3], [53, 8.40, 5.20, -5.8, 6.7], [50, 8.50, 5.05, -5.2, 6.9],
        [47, 8.60, 5.15, -4.7, 7.6], [43, 8.80, 5.45, -4.0, 8.6], [39, 8.90, 5.50, -3.7, 9.0], [34, 8.90, 5.25, -3.4, 8.9],
        [28, 8.80, 4.85, -3.1, 8.5], [23, 8.70, 4.65, -3.1, 8.3], [19.5, 8.65, 4.60, -3.5, 8.3], [15.6, 8.65, 5.15, -4.7, 8.9],
        [12.4, 8.65, 4.75, -5.4, 8.8], [10, 8.65, 4.90, -6.4, 9.0], [6, 8.65, 5.00, -7.0, 9.3]],
    "cargo": [
        [80, 8.10, 8.05, -9.6, 10.1], [76, 8.20, 7.60, -9.1, 9.5], [72, 8.30, 7.25, -8.7, 9.1], [67, 8.35, 6.95, -8.2, 8.6],
        [61, 8.40, 6.60, -7.6, 8.2], [56, 8.45, 6.30, -7.2, 8.0], [53, 8.55, 6.40, -7.2, 8.4], [50, 8.65, 6.20, -6.6, 8.6],
        [47, 8.75, 6.35, -6.1, 9.3], [43, 8.90, 6.60, -5.4, 9.9], [39, 9.00, 6.60, -5.0, 10.2], [34, 9.00, 6.35, -4.7, 10.0],
        [28, 8.90, 6.05, -4.6, 9.8], [23, 8.80, 6.10, -4.9, 9.8], [19.5, 8.75, 5.75, -5.0, 9.4], [15.4, 8.75, 6.40, -6.2, 10.2],
        [12.2, 8.70, 5.55, -6.3, 9.3], [10, 8.70, 5.45, -6.8, 9.3], [6, 8.70, 5.45, -7.3, 9.6]],
    "wide": [
        [80, 8.35, 8.25, -10.2, 10.8], [76, 8.45, 7.95, -9.9, 10.4], [72, 8.55, 7.80, -9.6, 10.1], [67, 8.60, 7.65, -9.2, 9.8],
        [61, 8.65, 7.45, -8.7, 9.5], [56, 8.70, 7.25, -8.3, 9.3], [53, 8.75, 7.25, -8.2, 9.5], [50, 8.85, 7.10, -7.8, 9.7],
        [47, 8.90, 7.15, -7.4, 10.0], [43, 9.00, 7.20, -7.0, 10.4], [39, 9.05, 7.15, -6.7, 10.6], [34, 9.05, 7.05, -6.5, 10.6],
        [28, 9.00, 6.95, -6.4, 10.5], [23, 8.95, 6.90, -6.5, 10.4], [19, 8.90, 6.75, -6.7, 10.2], [15, 8.90, 7.35, -7.8, 10.7],
        [11.6, 8.85, 6.75, -7.6, 10.1], [9.4, 8.85, 6.80, -8.2, 10.2], [5, 8.85, 6.90, -8.6, 10.4]],
    "jogger": [
        [80, 8.10, 8.00, -9.5, 10.0], [76, 8.15, 7.50, -9.0, 9.4], [72, 8.20, 7.10, -8.5, 8.9], [67, 8.25, 6.70, -7.9, 8.3],
        [61, 8.30, 6.25, -7.2, 7.7], [56, 8.35, 5.85, -6.8, 7.5], [53, 8.45, 5.90, -6.7, 7.9], [50, 8.55, 5.75, -6.1, 8.1],
        [47, 8.65, 5.85, -5.6, 8.7], [43, 8.80, 6.05, -4.9, 9.5], [39, 8.90, 6.00, -4.5, 9.8], [34, 8.90, 5.75, -4.1, 9.6],
        [28, 8.80, 5.45, -3.8, 9.2], [23, 8.70, 5.45, -3.8, 9.1], [19.4, 8.65, 5.55, -4.2, 9.2], [16.6, 8.60, 5.15, -4.0, 8.9],
        [14.6, 8.55, 4.10, -3.3, 8.0], [10, 8.55, 4.10, -3.6, 7.9], [6, 8.55, 4.10, -3.8, 7.9]],
    "tucked": [                                                             # 塞进靴筒：靴口上面鼓一圈，再收进去
        [80, 8.05, 8.00, -9.3, 9.7], [76, 8.10, 7.40, -8.7, 9.1], [72, 8.15, 6.90, -8.2, 8.6], [67, 8.20, 6.45, -7.6, 8.0],
        [61, 8.25, 6.05, -7.0, 7.4], [56, 8.30, 5.70, -6.6, 7.2], [53, 8.40, 5.75, -6.5, 7.6], [50, 8.50, 5.65, -6.0, 7.8],
        [47, 8.60, 5.75, -5.5, 8.5], [43, 8.80, 6.05, -4.9, 9.4], [39.5, 8.90, 6.55, -5.0, 10.0], [36.5, 8.90, 6.20, -4.5, 9.7],
        [34, 8.90, 5.30, -3.4, 8.9], [31, 8.85, 4.75, -2.7, 8.4], [27, 8.80, 4.20, -2.1, 7.4], [20, 8.70, 3.60, -1.6, 6.8]],
}
CUTS["shorts"] = [[80, 8.35, 8.25, -10.0, 10.6], [76, 8.50, 8.05, -9.7, 10.1], [72, 8.60, 7.95, -9.4, 9.8], [66, 8.70, 7.95, -9.1, 9.6],
                  [60, 8.75, 8.00, -8.9, 9.5], [54, 8.80, 8.05, -8.7, 9.5], [48, 8.85, 8.10, -8.5, 9.6]]

ROWS = (102.4, 100.6, 98.4, 96.4, 94.4, 92.4, 90.5, 88.6, 86.8, 85.0, 83.2, 81.4, 79.6, 77.8, 76.0, 74.0, 72.0, 69.8, 67.6, 65.4, 63.2, 61.2, 59.4,
        57.7, 56.1, 54.7, 53.4, 52.2, 51.0, 49.8, 48.6, 47.3, 45.8, 44.0, 42.0, 39.6, 37.0, 34.2, 31.4, 28.6, 26.0, 23.7, 21.7, 20.0, 18.5,
        17.2, 16.1, 15.1, 14.1, 13.1, 12.1, 11.1, 10.1, 9.2)
LITE = (102.4, 99.5, 96.4, 93.4, 90.5, 88.0, 85.4, 82.8, 80.0, 77.4, 74.4, 71.0, 67.6, 64.2, 61.0, 58.4, 56.2, 54.4, 52.8, 51.2, 49.6, 47.8,
        45.6, 42.8, 39.6, 35.8, 31.8, 28.0, 24.6, 21.8, 19.6, 17.8, 16.3, 15.0, 13.6, 12.2, 10.8, 9.5)


@dataclass
class Style:
    cut: str = "slacks"                 # CUTS 里的版型
    hem: float = .0800                  # 裤脚平均高度
    tilt: float = .0150                 # 裤脚前高后低各多少，盖住鞋跟、搭在鞋面上
    loose: float = 1.0                  # 整条裤腿再放宽几成
    hip: float = .0058                  # 胯上离身体多远
    trim: float = .090                  # 胯两侧收掉几成：男生的胯窄而直；女性角色给 .02
    waist: tuple = (1.0200, 1.0540)     # 腰头下沿、上沿，和裙子同高
    ease: float = .0056                 # 腰口离身体多远，衬衫塞在里面
    fine: bool = False                  # 主要角色用密网格和 2048 贴图
    press: float = 1.0                  # 烫迹线多明显，0 没有
    iron: float = .045                  # 烫迹线画多宽，厘米的一半
    fold: float = 1.2                   # 褶子深浅
    slack: float = 0.0                  # 额外的散褶，宽松的裤子给 .5–1
    seed: int = 3
    cloth: str = "twill"                # twill 斜纹 / denim 牛仔 / cord 灯芯绒 / linen 棉麻 / knit 运动布
    band: str = "belt"                  # belt 皮带 / button 扣子 / elastic 松紧带
    pockets: str = "slant"              # slant 斜插袋加后袋 / jeans / none
    cargo: bool = False                 # 大腿外侧贴袋
    knee_seam: bool = False             # 膝盖上下两道拼缝（工装裤）
    pleat: int = 0                      # 腰头下每边几道活褶
    cuff: str = "hem"                   # hem 折边 / turn 卷边 / rib 束脚
    turn: float = .040                  # 卷边多高
    fade: float = 0.0                   # 磨白
    stripe: tuple = ()                  # 侧面条纹：((离外侧缝几厘米, 半宽, 颜色), …)
    main: str = "#3A3E57"               # 和 skirt.Style.main 同色
    light: str = "#474B66"
    dark: str = "#2C2F45"
    deep: str = "#1E1F32"
    edge: str = "#5F6385"
    stitch: str = None                  # 明线颜色，不给就同色压线
    inside: str = "#26273B"
    shade: str = "#B7B2CA"
    ink: str = "#1E1E30"
    belt: str = "#463936"
    belt_deep: str = "#271D20"
    belt_light: str = "#67554F"
    metal: str = "#B9B6BE"
    # 裤脚以下
    sock: str = "#30344A"               # 袜子颜色，None 光脚
    sock_top: float = .240              # 袜口高度
    skin: str = None                    # 露出来的小腿，不给就跟脸走
    skin_shade: str = None

    def bare(self):
        """裤脚到袜口之间露不露皮肤。"""
        return self.sock is None or self.hem > self.sock_top + .015


def tones(main, k=1.0):
    """从一个底色推出同色系的亮、暗、褶底、亮边，暗部往冷紫偏。"""
    c = rgb(main).astype(float)
    cool = np.array([.93, .92, 1.06])
    L = c.mean()
    f = lambda s, q: "#%02X%02X%02X" % tuple(np.round(np.clip(c * s * (1 + (cool - 1) * q), 0, 1) * 255).astype(int))
    up = c + (1 - c) * (.07 + .04 * L)
    ed = c + (1 - c) * (.20 + .14 * L)
    h = lambda q: "#%02X%02X%02X" % tuple(np.round(np.clip(q, 0, 1) * 255).astype(int))
    # 浅色布的暗部不能压太重，不然一片脏
    d, p = .77 + .12 * L ** 1.5, .53 + .22 * L ** 1.5
    return dict(main=main, light=h(up), dark=f(d, .8 * k), deep=f(p, 1.3 * k), edge=h(ed), inside=f(d - .12, k), ink=f(.40, 1.4 * k))


def wear(main, **kw):
    return Style(**{**tones(main), **kw})


# ---- 小工具 ------------------------------------------------------------------------------------------
ramp, mix, bell = legs.ramp, legs.mix, legs.bell


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def lay(col, k, m):
    return col + (k - col) * np.clip(m, 0, 1)[..., None]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def track(X, Z, P):
    """离折线 P（(X, Z) 厘米）多远（左正右负）、在线上走了几成。只算线附近的一块，其余给很大的数。"""
    d, t = np.full(X.shape, 99., np.float32), np.zeros(X.shape, np.float32)
    lo, hi = P.min(0) - 5, P.max(0) + 5
    box = (X > lo[0]) & (X < hi[0]) & (Z > lo[1]) & (Z < hi[1])
    if not box.any():
        return d, t
    x, z = X[box], Z[box]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    best, sd, at = np.full(x.shape, 1e9), np.zeros(x.shape), np.zeros(x.shape)
    for i in range(len(P) - 1):
        a, e = P[i], P[i + 1] - P[i]
        k = np.clip(((x - a[0]) * e[0] + (z - a[1]) * e[1]) / max(e @ e, 1e-9), 0, 1)
        dx, dz = x - a[0] - k * e[0], z - a[1] - k * e[1]
        q = np.hypot(dx, dz)
        m = q < best
        best[m] = q[m]
        sd[m] = np.where(e[0] * dz - e[1] * dx >= 0, q, -q)[m]
        at[m] = ((L[i] + k * (L[i + 1] - L[i])) / L[-1])[m]
    d[box], t[box] = sd, at
    return d, t


# ---- 曲面 --------------------------------------------------------------------------------------------
class Form:
    """左腿的光滑曲面（不带褶）。at(c, Z) 返回厘米坐标；span 给出 c 对应的横向弧长。"""

    def __init__(self, b, st):
        self.b, self.st = b, st
        t = np.array(CUTS[st.cut], float)
        t = t[np.argsort(t[:, 0])]
        self.tab = PchipInterpolator(t[:, 0], t[:, 1:])
        self.lim = t[0, 0], t[-1, 0]
        # 腰上 c -> 绕腰的角度：烫迹线正对裤襻，前中到烫迹线这一段比较宽
        self.turn = PchipInterpolator([-CF, -.5, -.25, 0, .25, .5, CF], np.radians([0, 40, 66, 92, 118, 146, 180]))
        f, k = self.torso(np.array([-CF, CF]), Z0)
        seam = np.array([k, [0, 10.6, 86.6], [0, 7.8, 84.0], [0, 3.0, 82.5], [0, -2.0, 82.4], [0, -6.2, 83.7], [0, -8.4, 86.6], f])
        self.seam = mesh.catmull(seam, 160)
        self._span = {}

    def hem_z(self, a, z):
        """裤脚前高后低，往上 12 厘米里慢慢变平。"""
        st = self.st
        return z + st.tilt * 100 * np.cos(a) * ramp(z, st.hem * 100 + 12, st.hem * 100 + 1)

    def torso(self, c, z):
        st, th = self.st, self.turn(np.clip(c, -CF, CF))
        off = mix(st.hip, st.ease, float(ramp(z, 92, 102)))
        p = self.b.torso_at(th, np.full(len(th), z / 100), off) * 100
        p[:, 0] *= 1 - st.trim * float(ramp(z, 101, 93))
        p[np.abs(c) >= CF - 1e-9, 0] = 0
        return p

    def leg(self, c, z):
        st = self.st
        a = np.pi / 2 + np.asarray(c) * np.pi
        cx, w, yf, yb = self.tab(np.clip(z, *self.lim))
        g = 1 + (st.loose - 1) * float(ramp(z, 84, 66))
        w, yc, h = w * g, (yf + yb) / 2, (yb - yf) / 2 * g
        # 烫迹线：前后中线捏出一道棱
        s, k = np.sin(a), np.cos(a)
        ridge = st.press * .34 * (bell(np.cos(a), 1, .035) + bell(np.cos(a), -1, .035)) * float(ramp(z, 88, 74))
        x = cx + w * s
        y = yc - h * k - ridge * np.sign(k)
        q = .5 * (x + .25 + np.sqrt((x - .25) ** 2 + .09))               # 大腿内侧不越过身体中线
        return np.stack([q, y, self.hem_z(a, np.full(len(a), float(z)))], -1)

    def gusset(self, c):
        """内侧那几列的起点：沿裆弯从后中（c=CF）走到前中（c=2-CF）。"""
        q = np.where(c > 0, c - CF, c + 2 - CF) / (2 - 2 * CF)
        L = np.linspace(0, 1, len(self.seam))
        return np.stack([np.interp(q, L, self.seam[:, i]) for i in range(3)], -1)

    def at(self, c, z):
        c = np.asarray(c, float)
        if z >= Z0:
            P = self.torso(c, z)
            if (np.abs(c) > CF).any():
                P = np.where((np.abs(c) > CF)[:, None], self.gusset(c), P)
            return P
        if z <= Z1:
            return self.leg(c, z)
        t, d = (Z0 - z) / (Z0 - Z1), .5
        P0, D0 = self.torso(c, Z0), (self.torso(c, Z0) - self.torso(c, Z0 + d)) / d * (Z0 - Z1)
        inn = np.abs(c) > CF
        q = np.where(c > 0, c - CF, c + 2 - CF) / (2 - 2 * CF)            # 裆弯上：0 后中，1 前中
        S = self.gusset(c)
        k = np.sin(np.pi * np.clip(q, 0, 1))[:, None] ** .8
        De = np.stack([np.interp(q, [0, 1], v) for v in ((self.torso(np.array([CF, -CF]), Z0) - self.torso(np.array([CF, -CF]), Z0 + d)) / d * (Z0 - Z1)).T], -1)
        P0 = np.where(inn[:, None], S, P0)
        D0 = np.where(inn[:, None], mix(De, np.array([2.2, 0, -4.5]), k), D0)
        P1, D1 = self.leg(c, Z1), (self.leg(c, Z1 - d) - self.leg(c, Z1)) / d * (Z0 - Z1)
        h = lambda a, b_, e, f: a * P0 + b_ * D0 + e * P1 + f * D1
        return h(2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2)

    def span(self, z):
        """(c 的表, 横向弧长的表)：外侧缝是 0，往后为正。"""
        z = round(float(z), 3)
        if z not in self._span:
            c = np.linspace(-1, 1, 161)
            P = self.at(c, z)
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))])
            if z >= Z0:                                                    # 前中、后中以外没有布，按边上的疏密往外推
                r = 14.0
                i, j = np.searchsorted(c, -CF), np.searchsorted(c, CF) - 1
                s = np.where(np.arange(161) < i, s[i] + (c - c[i]) * r, np.where(np.arange(161) > j, s[j] + (c - c[j]) * r, s))
            self._span[z] = c, s - s[80]
        return self._span[z]

    def width(self, c, z):
        """c（可以超出 ±1，绕过内侧缝接着数）在高度 z 的横向位置。"""
        t, s = self.span(z)
        c = np.asarray(c, float)
        n = np.round(c / 2)
        return np.interp(c - 2 * n, t, s) + n * (s[-1] - s[0])

    def plane(self, pts):
        """(c, Z) 折线 -> (X, Z) 厘米。"""
        return np.array([[float(self.width(c, z)), z] for c, z in pts])

    def warp(self, c, Z):
        """网格或像素：每个 (c, Z) 的横向位置和这一圈的周长。Z 是一维的行，c 是一维的列。"""
        zs = np.linspace(min(Z.min(), 4), 103, 200)
        T = np.array([self.width(c, z) for z in zs])
        C = np.array([self.span(z)[1][-1] - self.span(z)[1][0] for z in zs])
        i = np.clip(np.interp(Z, zs, np.arange(200)), 0, 198.999)
        k = i.astype(int)
        f = (i - k)[:, None]
        return T[k] * (1 - f) + T[k + 1] * f, np.interp(Z, zs, C)


# ---- 褶子 --------------------------------------------------------------------------------------------
def creases(st, side):
    """褶子表：((c, Z), …)、半宽、高（厘米，负数是沟）、压在下面的线多重。side 换一条腿，位置各错开一点。"""
    g = np.random.default_rng(st.seed * 7 + side)
    h = st.hem * 100
    out = []

    def f(pts, w, up, line=0.0, near=0.0):
        """near 是离中缝近的褶，左右要对得上，不错开。"""
        j = g.uniform(-1, 1, 3)
        k = 0 if near else 1
        out.append((np.array([[c + .022 * j[0] * k, z + .55 * j[1] * k] for c, z in pts]), w, up * (1 + .16 * j[2] * k) * st.fold, line))
    # 胯前：从裆底往外上方散开的几道；后面：臀下兜着的一道
    f([(-.78, 85.6), (-.68, 82.6), (-.56, 80.4), (-.44, 79.6)], .75, .26, .9, 1)
    f([(-.86, 82.6), (-.76, 77.6), (-.66, 73.6), (-.60, 71.6)], .80, .18, .45, 1)
    f([(-.06, 90.0), (-.20, 86.5), (-.40, 82.5)], 1.3, .15, .0)
    f([(.75, 84.6), (.64, 81.8), (.50, 80.6), (.30, 80.8)], .85, .20, .6, 1)
    f([(.84, 81.0), (.72, 76.4), (.60, 73.6), (.50, 72.4)], .85, .20, .5, 1)
    if st.cut == "uniform":
        # 膝窝：直筒裤只在两侧各有一道短斜褶，不横着连过去，中间留给烫迹线
        f([(.10, 55.6), (.20, 53.4), (.33, 52.0)], .80, .18, .45)
        f([(.92, 53.6), (.80, 51.4), (.67, 50.2)], .80, .18, .45)
    elif st.cut != "shorts":
        # 膝窝：一只眼睛形的褶，两头往外侧、内侧拉出去
        f([(.16, 50.2), (.30, 51.9), (.46, 53.1), (.62, 52.4), (.80, 50.4)], .80, .34, .9)
        f([(.24, 50.4), (.38, 49.2), (.52, 48.5), (.68, 49.3), (.80, 50.2)], .75, .30, .7)
        f([(.50, 50.6), (.66, 51.0), (.84, 53.4), (.96, 56.0)], .70, .20, .5)
        f([(.02, 55.4), (.14, 53.2), (.30, 52.4)], .80, .20, .4)
    if st.cut != "shorts":
        # 膝盖前面：两侧往下拉的长褶
        f([(.04, 52.2), (-.14, 49.6), (-.34, 48.4)], .80, .22, .6)
        f([(-1.02, 53.0), (-.86, 49.8), (-.68, 48.3)], .80, .22, .6)
        f([(-.03, 48.0), (-.17, 42.5), (-.27, 35.0)], 1.25, .22, .35)
        f([(-1.02, 48.5), (-.84, 43.0), (-.74, 36.0)], 1.2, .18, .3)
        f([(.72, 47.5), (.60, 42.0), (.56, 35.0)], 1.3, .16, .3)
    if st.cut in ("slacks", "slim", "cargo", "wide", "jogger", "uniform"):
        # 裤脚堆在鞋面上：外侧、内侧各有一个折角，褶从折角往中间斜
        a = 1.0 if st.cut != "jogger" else .7
        o = 0 if st.cut != "jogger" else 1.8 - (h - 8)
        z = lambda q: h + q + o
        f([(.20, z(6.6)), (.04, z(7.2)), (-.14, z(8.6)), (-.34, z(10.4))], .85, .42 * a, 1.0)
        f([(.10, z(6.5)), (-.08, z(5.6)), (-.24, z(4.0)), (-.36, z(2.6))], .70, .30 * a, .8)
        f([(-1.14, z(6.8)), (-.98, z(7.4)), (-.82, z(8.8)), (-.64, z(10.2))], .80, .38 * a, 1.0)
        f([(-1.06, z(6.4)), (-.92, z(5.5)), (-.78, z(3.9)), (-.66, z(2.6))], .70, .28 * a, .8)
        f([(.18, z(6.6)), (.34, z(8.4)), (.50, z(9.2)), (.66, z(8.5)), (.84, z(6.8))], .80, .36 * a, .9)
        f([(.24, z(6.4)), (.40, z(4.9)), (.54, z(4.5)), (.68, z(5.0)), (.80, z(6.4))], .70, .28 * a, .7)
        f([(-.62, z(13.6)), (-.44, z(12.0)), (-.26, z(12.4)), (-.10, z(14.5))], .80, .18 * a, .5)
    if st.cut == "tucked":
        for c0 in np.linspace(-1, 1, 9)[:-1]:
            f([(c0, 33.0), (c0 + .03, 36.5), (c0 + .09, 40.5)], .75, .30, .7)
    if st.cut == "slim":                                                    # 牛仔裤脚多堆两道
        f([(-.04, h + 13.5), (-.24, h + 12.0), (-.44, h + 12.6)], .70, .26, .7)
        f([(.96, h + 14.0), (.76, h + 12.4), (.56, h + 12.9)], .70, .24, .6)
        f([(.06, h + 17.5), (-.12, h + 16.0), (-.30, h + 16.4)], .75, .16, .4)
    # 活褶：从腰头往下散
    for i in range(st.pleat):
        c = -.50 + .11 * i
        f([(c, 101.6), (c - .005, 96.0), (c + .01, 88.0), (c + .02, 78.0)], 1.0, .34 - .08 * i, .9, 1)
    # 宽松布料的散褶：斜着往下走，前后错开
    n = int(round(12 * st.slack))
    lo = max(h + 5, 16)
    for i in range(n):
        c, z = -1 + 2 * ((i * .618 + g.uniform(-.06, .06)) % 1), lo + (78 - lo) * ((i + .5) / max(n, 1)) + g.uniform(-2, 2)
        w = 1 if i % 2 else -1
        L = g.uniform(9, 15) if z > 30 else g.uniform(4, 6)
        f([(c - .16 * w, z + L * .5), (c - .03 * w, z + L * .05), (c + .15 * w, z - L * .25), (c + .24 * w, z - L * .5)],
          g.uniform(.55, .85), g.uniform(.20, .30), g.uniform(.35, .75))
    return out


def down(Q):
    """折线哪一侧是背光的下坡：横着的褶是下面，竖着的褶是右边。track 的左侧是正，返回要乘的符号。"""
    e = Q[-1] - Q[0]
    return -1 if e[0] - .45 * abs(e[1]) * np.sign(e[1]) >= 0 else 1


def relief(F, folds, X, Z, C=None):
    """褶子把布推出多少厘米。C 是周长，绕过内侧缝也接得上。"""
    D = np.zeros(X.shape, np.float32)
    for P, w, up, _ in folds:
        Q = mesh.catmull(F.plane(P), 22)
        for s in (0,) if C is None else (-1, 0, 1):
            d, t = track(X + (0 if C is None else s * C), Z, Q)
            taper = np.clip(np.minimum(t / .22, (1 - t) / .30), 0, 1)
            taper = taper * taper * (3 - 2 * taper)
            wide = w * (.55 + .45 * taper)
            D += up * taper * np.exp(-(d * down(Q) / np.where(d * down(Q) > 0, wide * .75, wide * 1.5)) ** 2)      # 上坡缓、下坡陡，像布搭下来
    return D


# ---- 展开 --------------------------------------------------------------------------------------------
# 图集（2048 的像素）：两条腿并排，下面依次是腰头、裤脚里子和卷边、贴袋
PANEL, PX0, PY0, PY1 = 1012, (6, 1030), 4, 1640
PTOP = 103.0
BAND_Y, BAND_H = 1650, 96
CUFF_Y, CUFF_H = 1752, 132
IN_Y, IN_H = 1890, 40
BAG_Y, BAG_W, BAG_H = 1936, 300, 106


def px(x, y):
    return np.stack([np.asarray(x, float) / TEX, 1 - np.asarray(y, float) / TEX], -1)


def row_y(st, z):
    """高度（厘米）-> 裤腿那块图里的行。"""
    return PY0 + (PTOP - np.asarray(z, float)) / (PTOP - st.hem * 100) * (PY1 - PY0 - 6)


def columns(st):
    n = (3, 4, 7, 7, 4, 3) if st.fine else (2, 3, 5, 5, 3, 2)
    e = (-1, -CF, -.5, 0, .5, CF, 1)
    return np.concatenate([np.linspace(e[i], e[i + 1], n[i] + 1)[:-1] for i in range(6)] + [[1.0]])


class Cut:
    """一条腿的网格：行 × 列的光滑面、带褶的面、法线、权重。"""

    def __init__(self, F, st, side):
        self.F, self.st, self.side = F, st, side
        self.folds = creases(st, side)
        self.c = columns(st)
        h = st.hem * 100
        rows = [z for z in (ROWS if st.fine else LITE) if z > h + 1.9]
        self.z = np.array(rows + [h + 1.1, h + .12])
        base = np.array([F.at(self.c, z) for z in self.z])
        self.base = base
        X, C = F.warp(self.c, self.z)
        Z = np.repeat(self.z[:, None], len(self.c), 1)
        D = relief(F, self.folds, X, Z, C[:, None])
        # 离身体中线近的地方两半要对上；腰头底下、裤脚边收住
        D = D * ramp(base[..., 0], .0, 1.6) * ramp(Z, 102, 97) * mix(1, ramp(Z, h - .5, h + 2.5), .55)
        if st.cuff == "turn":
            D = D * ramp(Z, h + st.turn * 100, h + st.turn * 100 + 3)
        self.D = D
        self.N = self.normal(base)
        self.P = base + self.N * D[..., None]
        self.P[..., 0] = np.maximum(self.P[..., 0], np.where(base[..., 0] < 1e-9, 0, .06))

    @staticmethod
    def normal(P):
        """格子面的法线（朝外）。内侧缝首尾两列是同一条线，取平均。"""
        gu = np.gradient(P, axis=1)
        gv = np.gradient(P, axis=0)
        gu[:, 0] = gu[:, -1] = (P[:, 1] - P[:, -2]) / 2
        n = np.cross(gv, gu)
        n[:, 0] = n[:, -1] = (n[:, 0] + n[:, -1]) / 2
        return unit(n)

    def skin(self, c, z, off):
        """带褶的面上任意一点再往外 off 厘米：贴袋、裤襻用。c、z 同形数组。"""
        from scipy.ndimage import map_coordinates
        i = np.interp(-np.asarray(z), -self.z, np.arange(len(self.z)))
        j = np.interp(c, self.c, np.arange(len(self.c)))
        g = lambda A: np.stack([map_coordinates(A[..., k], [i, j], order=1) for k in range(3)], -1)
        return g(self.P) + unit(g(self.N)) * np.asarray(off)[..., None]


def weights(v, side, short=False):
    """一条裤腿的权重（v 米）。胯和膝盖跟 legs 一致；裤脚只在前面分一点给脚，勾脚时鞋面不会顶穿。
    短裤的裤口挨着膝盖，整条跟大腿走，不然坐下时后沿会被小腿拽下去。"""
    v = np.asarray(v, float)
    W = legs.leg_weights(np.column_stack([v[:, :2], np.maximum(v[:, 2], .62 if short else .30)]), side)
    y, z = v[:, 1], v[:, 2]
    k = .55 * ramp(-y, -.010, .055) * (1 - ramp(z, .085, .175))
    low = W[side + "Leg"]
    # 裆中间留给胯的那一半，往下到大腿中段收完；宽松的裤腿内侧一直挨着中线，不收的话坐下时会垂下来一块
    give = W["Hips"] * ramp(z, .830, .720)
    return {"Hips": W["Hips"] - give, side + "UpLeg": W[side + "UpLeg"] + give, side + "Leg": low * (1 - k), side + "Foot": low * k}


class Pile:
    """往一个部件里堆网格。"""

    def __init__(self):
        self.V, self.F, self.U, self.N, self.K, self.B, self.n = [], [], [], [], [], {}, 0

    def add(self, v, f, uv, bones, ink=1.0, nm=None):
        """v 米；nm 不给就按形体算。"""
        v = np.asarray(v, float)
        nm = PT.normals(v, f) if nm is None else nm
        used = np.zeros(len(v), bool)
        used[[i for q in f for i in q]] = True
        if not used.all():
            new = np.cumsum(used) - 1
            v, uv, nm, f = v[used], uv[used], nm[used], [[new[i] for i in q] for q in f]
            bones, ink = {k: np.broadcast_to(w, len(used))[used] for k, w in bones.items()}, np.broadcast_to(ink, len(used))[used]
        m = len(v)
        self.V.append(v), self.U.append(uv), self.K.append(np.broadcast_to(ink, m))
        self.F += [[int(i) + self.n for i in q] for q in f]
        self.N.append(nm)
        for k, w in bones.items():
            self.B.setdefault(k, []).append((self.n, np.broadcast_to(w, m)))
        self.n += m
        return self.n - m

    def part(self, name, mat, ink, color):
        B_ = {}
        for k, q in self.B.items():
            B_[k] = np.zeros(self.n)
            for o, w in q:
                B_[k][o:o + len(w)] += w
        return Part(name, np.concatenate(self.V), self.F, mat, np.concatenate(self.U), ink, color, bones=B_, normals=np.concatenate(self.N), thin=np.concatenate(self.K))


def flipped(v, f, side):
    """side 1 是右腿：镜像。"""
    return (v, f) if not side else mesh.mirror_x(v, f)


# ---- 裤身 --------------------------------------------------------------------------------------------
def soft_normals(cuts):
    """裤身的法线：形体的和不带褶的各占一半，明暗交界大体顺着腿走，只在大褶子上折一下。两条腿一起算，中缝才接得上。"""
    out = []
    for q in ("base", "P"):
        V, F, ofs = [], [], [0]
        for s, c in enumerate(cuts):
            v, f = flipped(getattr(c, q).reshape(-1, 3) * .01, faces(c), s)
            F += [[i + ofs[-1] for i in k] for k in f]
            V.append(v), ofs.append(ofs[-1] + len(v))
        out.append(PT.normals(np.concatenate(V), F))
    n = unit(out[0] * .55 + out[1] * .45)
    return [n[ofs[i]:ofs[i + 1]] for i in range(2)]


def faces(cut):
    m, n = len(cut.z), len(cut.c)
    out = []
    for i in range(m - 1):
        for j in range(n - 1):
            if cut.z[i + 1] >= Z0 - 1e-6 and (cut.c[j] < -CF - 1e-6 or cut.c[j + 1] > CF + 1e-6):
                continue
            out.append([i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1])
    return out


def legs_mesh(pile, cuts, st):
    nm = soft_normals(cuts)
    for s, cut in enumerate(cuts):
        side = ("Left", "Right")[s]
        m, n = len(cut.z), len(cut.c)
        P = cut.P.reshape(-1, 3) * .01
        v, f = flipped(P, faces(cut), s)
        W = flipped(cut.base.reshape(-1, 3) * .01, [], s)[0]
        U = px(PX0[s] + np.tile((cut.c + 1) / 2 * PANEL, m), np.repeat(row_y(st, cut.z), n))
        pile.add(v, f, U, weights(W, side, st.cut == "shorts"), nm=nm[s])
        hem_mesh(pile, cut, st, s, side)


def ring(cut, off, dz, i=-1):
    """沿裤腿第 i 行再往外 off、往上 dz 厘米的一圈。"""
    return cut.P[i] + cut.N[i] * [1, 1, 0] * np.asarray(off)[..., None] + [0, 0, 1] * np.asarray(dz)[..., None]


def hem_mesh(pile, cut, st, s, side):
    """裤脚：外面的边圆过来，往里翻 3 厘米；卷边是外面再套一圈，束脚是罗纹。"""
    n = len(cut.c)
    o = lambda a: np.full(n, float(a))
    x = PX0[s] + (cut.c + 1) / 2 * PANEL
    W0 = weights(flipped(cut.base[-1] * .01, [], s)[0], side, st.cut == "shorts")

    def strip(R, ys, ink, W=W0):
        v, f = flipped(np.array(R).reshape(-1, 3) * .01, legs.grid_faces(len(R), n), s)
        pile.add(v, f, px(np.tile(x, len(R)), np.repeat(ys, n)), {k: np.tile(w, len(R)) for k, w in W.items()}, ink)
    if st.cuff == "turn":
        t = st.turn * 100
        # 高出裤身的那一圈要跟着上面的腿形，所以按高度重新取截面
        at = lambda z, off: cut.skin(cut.c, o(st.hem * 100 + z), o(off))
        R = [at(t + .15, .02), at(t + .20, .42), at(t - .10, .62), at(t * .5, .66), at(.25, .60), at(.12, .42) - [0, 0, .32], at(.12, -.05) - [0, 0, .28], at(.5, -.16), at(4.0, -.30)]
        ys = np.array([0, 5, 12, 50, 96, 104, 112, 118, 131]) + CUFF_Y
        strip(R, ys, np.repeat([.2, 1, 1, 1, 1, .8, 0, 0, 0], n))
        return
    up = lambda z: cut.skin(cut.c, o(st.hem * 100 + z), o(-.26))             # 贴着裤腿里侧往上，裤腿往里收它也跟着收
    if st.cuff == "rib":
        R = [ring(cut, o(0), o(0)), ring(cut, o(-.04), o(-.10)), ring(cut, o(-.16), o(-.12)), up(1.6), up(3.2)]
    else:
        R = [ring(cut, o(0), o(0)), ring(cut, o(-.04), o(-.12)), ring(cut, o(-.20), o(-.10)), up(1.4), up(3.0)]
    strip(R, IN_Y + np.array([1, 5, 9, 24, 38]), np.repeat([1, .8, 0, 0, 0], n))


# ---- 腰 ----------------------------------------------------------------------------------------------
def waist_ring(F, st, th, z, off):
    return F.b.torso_at(th, np.full(len(th), z), st.ease + off)


def band_mesh(pile, F, st):
    """腰头：前中搭门，上下圆边，里面收进去。"""
    n = 44 if st.fine else 30
    th = np.linspace(0, 2 * np.pi, n + 1)
    z0, z1 = st.waist
    prof = [(.0001, z0 + .0016), (.0013, z0 - .0004), (.0021, z0 + .0010), (.0021, z1 - .0016), (.0013, z1 - .0001), (-.0024, z1 - .0002), (-.0044, z1 - .0050)]
    P, L = np.array([waist_ring(F, st, th, z, o) for o, z in prof])[::-1], np.array([0, .10, .17, .24, .92, .97, 1.0])
    U = px(np.tile(np.linspace(6, TEX - 6, n + 1), len(prof)), np.repeat(BAND_Y + 3 + L * (BAND_H - 6), n + 1))
    v = P.reshape(-1, 3)
    v[np.abs(v[:, 0]) < 1e-9, 0] = 0
    f = legs.grid_faces(len(prof), n + 1)
    nm = PT.normals(v, f)
    k = np.arange(len(v)) // (n + 1)
    m = (k == 3) | (k == 4)
    nm[m] = unit(nm[m] * [1, 1, 0])                                        # 明暗交界是一条竖线
    pile.add(v, f, U, {"Hips": 1.0}, np.isin(k, (1, 2, 3, 4, 5)) * 1.0, nm)


LOOPS = (38, -38, 88, -88, 142, -142, 180)


def loops_mesh(pile, F, st):
    """裤襻：一条窄布从皮带上面绕过去，上下两头压在腰头上。"""
    z0, z1 = st.waist
    up = .0066 if st.band == "belt" else .0046
    prof = [(.0018, z1 - .0012), (up, z1 - .0030), (up, z0 + .0010), (up * .9, z0 - .0030), (.0004, z0 - .0052)]
    if st.band == "belt":
        prof.insert(2, (up + .0006, (z0 + z1) / 2))
    for d in LOOPS:
        t = np.radians(d) + np.array([-1, -1, 1, 1]) * (.0046 / .10)
        R = []
        for i, (o, z) in enumerate(prof):
            q = np.array([-.0012, 0, 0, -.0012]) if 0 < i < len(prof) - 1 else np.zeros(4)
            R.append(waist_ring(F, st, t, z, o + q * 3))
        V = np.array(R)
        f = legs.grid_faces(len(prof), 4)
        k = np.linspace(0, 1, len(prof))
        uv = px(np.tile([1900, 1904, 1924, 1928], len(prof)), np.repeat(BAG_Y + 4 + k * (BAG_H - 10), 4))
        pile.add(V.reshape(-1, 3), f, uv, {"Hips": 1.0}, .8)


def button_mesh(pile, F, st):
    """腰头正中的扣子（不系皮带时）。"""
    z = sum(st.waist) / 2
    c = waist_ring(F, st, np.array([.085]), z, .0024)[0]
    a = np.linspace(0, 2 * np.pi, 11)[:-1]
    r = np.stack([np.cos(a), 0 * a, np.sin(a)], -1)
    V = np.array([c + r * .0070 + [0, 0, 0], c + r * .0070 - [0, .0014, 0], c + r * .0056 - [0, .0022, 0]])
    v, f = mesh.loft(V, closed=True, caps=(False, True))
    if PT.normals(v, f)[-1][1] > 0:
        f = mesh.flip(f)
    U = np.concatenate([px(1965 + 26 * k * np.cos(a), BAG_Y + 32 - 26 * k * np.sin(a)) for k in (1, .95, .8)] + [px([1965], [BAG_Y + 32])])
    pile.add(v, f, U, {"Hips": 1.0}, .6)


def cord_mesh(pile, F, st):
    """松紧腰的抽绳：两根扁绳从前中穿出来垂着。"""
    z = st.waist[0] + .014
    for s, (x1, l) in enumerate(((.022, .088), (-.018, .074))):
        k = np.linspace(0, 1, 6)
        x = mix(.007 * np.sign(x1), x1, k ** .7)
        zz = z - l * k ** 1.15
        t = np.arcsin(np.clip(x / .13, -1, 1))
        P = np.array([F.b.torso_at(np.array([a]), q, (st.hip if q < .98 else st.ease) + .0046)[0] for a, q in zip(t, zz)])
        P[0, 1] += .003
        a = np.linspace(0, 2 * np.pi, 6)[:-1]
        R = np.array([p + np.stack([np.cos(a) * .0027, np.sin(a) * .0018, 0 * a], -1) for p in P])
        v, f = mesh.loft(R, closed=True, caps=(False, True))
        f = B.outward(v, f)
        u = np.concatenate([np.tile(1900 + 28 * np.arange(5) / 4, 6), [1914]])
        y = np.concatenate([np.repeat(BAG_Y + 8 + 90 * k, 5), [BAG_Y + 100]])
        pile.add(v, f, px(u, y), {"Hips": 1.0}, .7)


# ---- 皮带 --------------------------------------------------------------------------------------------
# 和裤子是同一个部件：分开的话，组装时剪暗面会拿塞在里面的衬衫下摆当成盖住皮带的衣服，把整条剪掉
BW, BH, BX = 1024, 128, 660                                                 # 皮带那块图的大小、放在图集的哪里


def bpx(x, y):
    return px(BX + np.asarray(x, float), BAG_Y + np.asarray(y, float) * BAG_H / BH)


def belt_mesh(q, F, st):
    z0, z1 = st.waist
    lo, hi = z0 + .0035, z1 - .0030
    n = 44 if st.fine else 30
    th = np.linspace(0, 2 * np.pi, n + 1) + .0
    prof = [(.0018, hi - .0008), (.0040, hi), (.0049, hi - .0016), (.0049, lo + .0016), (.0040, lo), (.0018, lo + .0008)]
    V = np.array([waist_ring(F, st, th, z, o) for o, z in prof])
    y = np.array([2, 8, 12, 68, 72, 78])
    f = legs.grid_faces(len(prof), n + 1)
    v = V.reshape(-1, 3)
    nm = PT.normals(v, f)
    k = np.arange(len(v)) // (n + 1)
    m = (k == 2) | (k == 3)
    nm[m] = unit(nm[m] * [1, 1, 0])
    q.add(v, f, bpx(np.tile(np.linspace(4, BW - 4, n + 1), len(prof)), np.repeat(y, n + 1)), {"Hips": 1.0}, np.isin(k, (1, 2, 3, 4)) * 1.0, nm)
    # 穿过扣子的那一头：叠在外面，绕向人物左侧，过一个皮圈
    t = np.linspace(.02, .74, 8)
    w = np.where(np.arange(8) < 7, 1.0, .45)
    mid, h = (lo + hi) / 2, (hi - lo) / 2 - .0008
    R = [waist_ring(F, st, t, 0, 0) * 0 for _ in range(4)]
    for i, (o, s) in enumerate(((.0050, 1), (.0074, .94), (.0074, -.94), (.0050, -1))):
        for j in range(8):
            R[i][j] = waist_ring(F, st, t[j:j + 1], mid + h * s * w[j], o if j < 7 else o - .0006 * (o > .006))[0]
    v = np.array(R).reshape(-1, 3)
    f = legs.grid_faces(4, 8) + [[7, 15, 23, 31]]
    q.add(v, f, bpx(np.tile(8 + 250 * (t - t[0]) / (t[-1] - t[0]), 4), np.repeat([88, 91, 121, 124], 8)), {"Hips": 1.0}, 1.0)
    keeper = np.array([.40, .40, .47, .47])
    R = [waist_ring(F, st, keeper, z, o + np.array([-.0012, 0, 0, -.0012])) for o, z in ((.0052, hi + .0012), (.0086, hi + .0006), (.0086, lo - .0006), (.0052, lo - .0012))]
    q.add(np.array(R).reshape(-1, 3), legs.grid_faces(4, 4), bpx(np.tile([270, 274, 292, 296], 4), np.repeat([88, 91, 121, 124], 4)), {"Hips": 1.0}, .8)
    # 扣子：圆角方框、横梁、针
    c = waist_ring(F, st, np.array([.0]), mid, .0082)[0]
    r_ = np.radians([8, 45, 82])
    co = np.concatenate([[.78 + .22 * np.cos(r_), .74 + .26 * np.sin(r_)], [-.78 - .22 * np.cos(r_[::-1]), .74 + .26 * np.sin(r_[::-1])],
                         [-.78 - .22 * np.cos(r_), -.74 - .26 * np.sin(r_)], [.78 + .22 * np.cos(r_[::-1]), -.74 - .26 * np.sin(r_[::-1])]], 1)
    a = co[0]
    W2, H2 = .0205, .0172
    R = []
    for s, y in ((1.0, .0016), (.985, -.0012), (.93, -.0020), (.82, -.0020), (.76, -.0010), (.745, .0016)):
        e = (1 - s) * .0195
        x = co[0] * (W2 - e)
        R.append(np.stack([c[0] + x, c[1] + y + 4.2 * x * x, c[2] + co[1] * (H2 - e)], -1))
    v, m, f = np.array(R).reshape(-1, 3), len(a), []
    for i in range(5):
        for j in range(m):
            f.append([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j])
    nn = np.cross(v[f[2 * m][1]] - v[f[2 * m][0]], v[f[2 * m][2]] - v[f[2 * m][0]])
    if nn[1] > 0:
        f = mesh.flip(f)
    uv = np.concatenate([bpx(400 + 60 * (co[0] * (1 - k * .05)), 104 - 18 * co[1] * (1 - k * .05)) for k in range(6)])
    q.add(v, f, uv, {"Hips": 1.0}, .7)
    # 针：从左边框横到右边框，微微拱起
    x = np.linspace(.0165, -.0190, 5)
    r = np.array([[.0011, .0004], [.0008, -.0011], [-.0008, -.0011], [-.0011, .0004]])
    R = np.array([[c + [xx, 4.2 * xx * xx - .0016 - .0010 * np.sin(np.pi * i / 4) + p[1], p[0]] for p in r] for i, xx in enumerate(x)])
    f = legs.grid_faces(5, 4)
    v = R.reshape(-1, 3)
    if PT.normals(v, f)[:, 1].mean() > 0:
        f = mesh.flip(f)
    q.add(v, f, bpx(np.repeat(np.linspace(480, 540, 5), 4), np.tile([96, 100, 108, 112], 5)), {"Hips": 1.0}, .5)


# ---- 贴袋 --------------------------------------------------------------------------------------------
def pillow(cut, c0, c1, z0, z1, off, thick, nu, nv, sag=0.0):
    """贴在布上的一块：四周立边，中间鼓起。返回格子点（厘米）和 (u, v) 0–1。"""
    e = .30                                                                 # 边上那一圈往里收多少厘米
    u = np.concatenate([[0, 0], np.linspace(0, 1, nu), [1, 1]])
    v = np.concatenate([[0, 0], np.linspace(0, 1, nv), [1, 1]])
    P = np.zeros((len(v), len(u), 3))
    lift = lambda k, n: np.where((k == 0) | (k == n - 1), -.10, np.where((k == 1) | (k == n - 2), off + thick * .55, off + thick))
    ku, kv = np.arange(len(u)), np.arange(len(v))
    o = np.minimum(lift(ku, len(u))[None], lift(kv, len(v))[:, None])
    bulge = np.sin(np.pi * u)[None] * np.sin(np.pi * v ** .8)[:, None] * sag
    w = 6.5 * abs(c1 - c0) * 3
    iu, iv = np.clip(u, e / w, 1 - e / w), np.clip(v, e / abs(z0 - z1), 1 - e / abs(z0 - z1))
    U = np.where((ku >= 2) & (ku <= len(u) - 3), iu, u)
    V = np.where((kv >= 2) & (kv <= len(v) - 3), iv, v)
    c, z = np.meshgrid(mix(c0, c1, U), mix(z0, z1, V))
    P = cut.skin(c, z, o + np.where(o > off, bulge, 0))
    return P, np.stack(np.meshgrid(U, V), -1), c, z


def bags(pile, cuts, st):
    """大腿外侧的风琴袋和袋盖。"""
    for s, cut in enumerate(cuts):
        side = ("Left", "Right")[s]
        for (c0, c1, z0, z1, off, th, nu, nv, sag), x0 in (((-.36, .24, 72.5, 58.5, 0, .75, 5, 5, .55), 8), ((-.385, .265, 74.2, 68.6, .95, .35, 5, 3, .10), 8 + BAG_W + 12)):
            if not st.fine:
                nu, nv = 4, max(3, nv - 1)
            P, uv, c, z = pillow(cut, c0, c1, z0, z1, off, th, nu, nv, sag)
            m, n = P.shape[:2]
            corner = {0, n - 2, (m - 2) * (n - 1), (m - 1) * (n - 1) - 1}   # 四个角上的格子缩成了一条线，不要
            v, f = flipped(P.reshape(-1, 3) * .01, [q for i, q in enumerate(legs.grid_faces(m, n)) if i not in corner], s)
            W = weights(flipped(cut.skin(c.ravel(), z.ravel(), np.zeros(c.size)) * .01, [], s)[0], side)
            pile.add(v, f, px(x0 + uv[..., 0].ravel() * BAG_W, BAG_Y + 3 + uv[..., 1].ravel() * (BAG_H - 6)), W, .9)


# ---- 露出来的小腿、袜子 ----------------------------------------------------------------------------------
def calf_rows(st):
    """皮肤从裤脚里面 11 厘米到袜口里面；光脚就到脚背。坐下时从正面能望进裤管，短了会看见一个空洞。"""
    top = min(st.hem + .110, .700)
    end = st.sock_top - .004 if st.sock else .137
    z = [top] + [q for q in (.668, .640, .610, .584, .560, *legs.ROWS[8:]) if end + .008 < q < top - .008] + ([st.sock_top + .006] if st.sock else []) + [end]
    return sorted(set(z), reverse=True)


def calf(b, st):
    """露出来的小腿，光脚时连脚一起。返回 Part。"""
    L, th = legs.Leg(b, legs.Style()), legs.angles()
    zs = calf_rows(st)
    R = [L.at(th, np.full(len(th), z), -.0012 if st.sock and z < st.sock_top else 0.0) for z in zs]
    v_ = [(zs[0] - z) / (zs[0] - .02) for z in zs]
    ls = legs.Style()
    if not st.sock:
        for i, r in enumerate(ls.foot):
            R.append(legs.foot_ring(r, ls, th))
            v_.append(v_[-1] + (1 - v_[-1]) / (len(ls.foot) - i + 1))
    R, n = np.array(R), len(th)
    V, F = R.reshape(-1, 3), legs.grid_faces(len(R), n)
    uv = np.stack([np.tile(np.linspace(0, 1, n), len(R)), 1 - np.repeat(v_, n)], -1)
    if not st.sock:
        o = len(V) - n
        V = np.concatenate([V, np.tile([[.085, ls.tip[0] * .01, ls.tip[1] * .01]], (n - 1, 1))])
        F += [[o + j, o + n + j, o + j + 1] for j in range(n - 1)]
        uv = np.concatenate([uv, np.stack([(np.arange(n - 1) + .5) / (n - 1), np.zeros(n - 1)], -1)])
    return legs.pair(V, F, uv * .992 + .004, "trousers_leg", "trousers_leg", ink=.0009, ink_color="#8A5A56")


def sock_style(st):
    c = rgb(st.sock).astype(float)
    h = lambda k, q=0: "#%02X%02X%02X" % tuple(np.round(np.clip(c * k + q, 0, 1) * 255).astype(int))
    return legs.Style(sock=st.sock_top, main=st.sock, dark=h(.86), deep=h(.64), sheer=h(1.0, .03), glint=h(1.0, .10), sock_shade="#C6C0D8", hem_shadow=0)


def sock(b, st):
    s = sock_style(st)
    v, f, uv, _ = legs.build_sock(legs.Leg(b, s), s)
    return legs.pair(v, f, uv, "trousers_sock", "trousers_sock", ink=.0010, ink_color=s.deep)


# ---- 组装 --------------------------------------------------------------------------------------------
def build(b=None, st=None, **kw):
    """返回 [裤子(, 小腿)(, 袜子)]，皮带、裤襻、贴袋都在裤子里。穿这件就不用再配 legs。"""
    b, st = b or B.Body(), st or Style(**kw)
    F = Form(b, st)
    cuts = [Cut(F, st, s) for s in (0, 1)]
    p = Pile()
    legs_mesh(p, cuts, st)
    band_mesh(p, F, st)
    if st.band != "elastic":
        loops_mesh(p, F, st)
    if st.band == "belt":
        belt_mesh(p, F, st)
    if st.band == "button":
        button_mesh(p, F, st)
    if st.band == "elastic":
        cord_mesh(p, F, st)
    if st.cargo:
        bags(p, cuts, st)
    out = [p.part("trousers", "trousers", .0011, st.ink)]
    if st.bare():
        out.append(calf(b, st))
    if st.sock:
        out.append(sock(b, st))
    return out


# ---- 贴图 --------------------------------------------------------------------------------------------
class Panel:
    """一条腿那块图的每个像素在裤腿上的哪里。"""

    def __init__(self, F, st, side, ss):
        self.F, self.st, self.side, self.ss = F, st, side, ss
        W, H = PANEL + 12, PY1 + 6
        x, y = np.arange(W * ss, dtype=float) + .5, np.arange(H * ss, dtype=float) + .5
        self.c = np.clip((x / ss - PX0[0]) / PANEL * 2 - 1, -1, 1)
        self.Zr = np.clip(PTOP - (y / ss - PY0) / (PY1 - PY0 - 6) * (PTOP - st.hem * 100), 0, 103)
        X, C = F.warp(self.c, self.Zr)
        self.X, self.C = X.astype(np.float32), C
        self.Z = np.repeat(self.Zr[:, None], len(self.c), 1).astype(np.float32)
        folds = creases(st, side)
        self.lines = [(self.trace(P), line, w * min(abs(up) / .30, 1.25)) for P, w, up, line in folds if line]

    def trace(self, P):
        return mesh.catmull(self.F.plane(P), 40)

    def at(self, c):
        """竖线 c 在每一行的横向位置，(行, 1)。c 可以是随 Z 变的数组。"""
        c = np.broadcast_to(np.asarray(c, float), self.Zr.shape)
        zs = np.linspace(self.Zr.min(), 103, 260)
        T = np.array([self.F.width(np.array([q]), z)[0] for q, z in zip(np.interp(zs, self.Zr[::-1], c[::-1]), zs)])
        return np.interp(self.Zr, zs, T)[:, None].astype(np.float32)

    def path(self, pts, n=30, smooth=True):
        P = self.F.plane(pts)
        return track(self.X, self.Z, mesh.catmull(P, n) if smooth else P)


def dash(s, on=.24, gap=.12, soft=.03):
    m = s % (on + gap)
    return ramp(m, 0, soft) * ramp(m, on, on - soft)


def paint_leg(F, st, side, ss, c):
    p = Panel(F, st, side, ss)
    X, Z, h = p.X, p.Z, st.hem * 100
    col = np.empty((*X.shape, 3), np.float32)
    col[:] = c["main"]
    edge = .5 / ss
    # 大面：内侧和裆下略暗，正前烫迹线旁边略亮；边界都收得利落
    a = np.abs(p.c)[None]
    col = lay(col, c["dark"], .42 * ramp(a - .10 * bell(Z, 84, 6), .90, .915) * ramp(Z, 90, 84))
    if st.fade:
        mid = (p.at(-.46))
        wash = bell(X - mid, 0, 4.2) * (.8 * bell(Z, 71, 9) + .62 * bell(Z, 52, 4.5)) + .5 * bell(X - p.at(.50), 0, 4.5) * bell(Z, 89, 5)
        col = lay(col, c["edge"], st.fade * wash)
    # 褶子：棱线底下一片叶子形的影子，靠棱那边是齐的，根部再压一片更深的；棱上一线亮
    C_ = p.C[:, None].astype(np.float32)
    leaf = lambda t, m, e: np.where(t < m, np.clip(t / m, 0, 1) ** .75, np.clip((1 - t) / (1 - m), 0, 1) ** e)
    dark, core, ridge = (np.zeros(X.shape, np.float32) for _ in range(3))
    for P, k, w in p.lines:
        for s in (-1, 0, 1):
            d, t = track(X + s * C_, Z, P)
            d = d * down(P) - .10 * w
            on = (t > .002) * (t < .998)
            f = leaf(t, .36, 1.25) * w
            dark = np.maximum(dark, on * ramp(d, -edge, edge) * ramp(d, f * 1.75 + edge, f * 1.75 - edge) * (.55 + .45 * min(k, 1)))
            f = leaf(t, .28, 2.2) * w
            core = np.maximum(core, on * ramp(d, -edge, edge) * ramp(d, f * .62 + edge, f * .62 - edge) * ramp(k, .35, .8))
            wd = .050 * leaf(t, .30, .9)
            core = np.maximum(core, on * ramp(np.abs(d), wd + .03, wd * .6) * (wd > .012) * k)
            f = leaf(t, .45, 1.6) * w
            ridge = np.maximum(ridge, on * ramp(d, -f * .62 - .04, -f * .62 + .04) * ramp(d, -.10, -.18) * k)
    col = lay(col, c["light"], ridge * .55)
    col = lay(col, c["dark"], dark * .95)
    col = lay(col, mix(c["dark"], c["deep"], .75), core * .95)
    q = dark
    y, x = np.mgrid[0:X.shape[0], 0:X.shape[1]].astype(np.float32) / ss
    # 布纹
    if st.cloth in ("twill", "denim"):
        k = .030 if st.cloth == "denim" else .015
        col *= (1 + k * (np.sin((x + y) * 2 * np.pi / 4.0) + .4 * np.sin((y - x * .5) * 2 * np.pi / 2.7)))[..., None]
    elif st.cloth == "cord":
        w = np.sin(p.c[None] * 2 * np.pi * 62) * .5 + .5
        col = lay(col, c["dark"], ramp(w, .42, .12) * .55)
        col = lay(col, c["light"], ramp(w, .78, .95) * .35)
    elif st.cloth == "linen":
        g = np.random.default_rng(st.seed)
        for n, ax in ((X.shape[1], 0), (X.shape[0], 1)):
            r = g.normal(0, 1, n // 3 + 2)
            r = np.interp(np.arange(n), np.arange(len(r)) * 3, r).astype(np.float32) * .006
            col *= 1 + (r[None, :, None] if ax == 0 else r[:, None, None])
    thread = rgb(st.stitch) if st.stitch else None
    seam_w = .055

    def line(d, k, w=seam_w, m=1.0, color="deep"):
        nonlocal col
        col = lay(col, c[color], ramp(np.abs(d), w + .03, w * .5) * k * m)

    def sew(d, s, k=.85, m=1.0, w=.05):
        """明线：有线色用线色，没有就压一道同色暗线。"""
        nonlocal col
        on = dash(s) * ramp(np.abs(d), w + .025, w * .6) * m
        col = lay(col, thread if thread is not None else c["deep"] * .5 + c["dark"] * .5, on * (k if thread is not None else k * .62))
    # 外侧缝、内侧缝
    out, low = X - 0, ramp(Z, 101.8, 101.4)
    line(out, .85, m=low)
    line(out - .13, .35, .035, low, "edge")
    line(X - p.at(-1), .8, m=ramp(Z, 85, 83)), line(X - p.at(1), .8, m=ramp(Z, 85, 83))
    if st.cloth == "denim":
        sew(out + .28, Z), sew(out + .62, Z)
    # 烫迹线
    if st.press:
        for cc, z1 in ((-.5, 101.6), (.5, 95.0)):
            d = X - p.at(cc)
            m = ramp(Z, z1, z1 - 1.5) * ramp(Z, h + 2.0, h + 3.4)
            line(d, .80 * min(st.press, 1), st.iron, m)
            col = lay(col, c["edge"], ramp(np.abs(d + .16), .09, .03) * .32 * m)
    # 前中、门襟
    f0 = X - p.at(-CF)
    m = ramp(Z, 87.0, 89.0)                                                # 往下布已经离开中线，线淡出去
    line(f0, 1.0, .035, m)
    # 裆弯在图上是横的一行：中缝沿着它一直接到裆底
    line(Z - Z0, 1.0, .12, ramp(np.abs(p.c)[None], CF + .03, CF + .05))
    if not side and st.band != "elastic":
        d, t = p.path([(-.605, 102.4), (-.605, 97.0), (-.612, 94.2), (-.640, 91.9), (-CF, 90.6)], 60)
        sew(d, t * 16, .9)
        if thread is not None:
            sew(d - .32, t * 16, .9)
        col = lay(col, c["dark"], ramp(f0, .20, .14) * (f0 > 0) * ramp(Z, 90.4, 90.8) * .35)
    line(X - p.at(CF), 1.0, .045, m)                        # 后中
    if st.cloth == "denim":
        sew(X - p.at(CF) + (.28 if side else -.28), Z, m=m if side else 0 * Z)
    # 袋
    if st.pockets == "slant":
        d, t = p.path([(-.30, 102.6), (-.225, 98), (-.115, 91), (-.035, 87.2)], 30)
        line(d, .95, .065, (t > 0) * (t < 1))
        shadow = ramp(d, -.42, -.36) * (d < 0) * (t > .001) * (t < .999)
        col = lay(col, c["dark"], shadow * .8)
        sew(d - .34, t * 16, .8, (t > .02) * (t < .98))
        d, t = p.path([(-.035, 87.2), (0.0, 86.9)], 6)
        line(d, .9, .06, (t > 0) * (t < 1))
        # 后袋：一条开线，正中一颗小扣
        d, t = p.path([(.235, 95.8), (.36, 95.4), (.505, 95.6)], 24)
        line(d, 1.0, .07, (t > 0) * (t < 1))
        line(d - .55, .75, .04, (t > 0) * (t < 1))
        col = lay(col, c["dark"], ramp(d, -.75, -.65) * (d < 0) * (t > 0.001) * (t < .999) * .8)
        r = np.hypot(X - float(F.width(.365, 94.2)), Z - 94.2)
        col = lay(col, c["deep"], ramp(r, .50, .46))
        col = lay(col, c["edge"], ramp(r, .36, .32) * .8)
    elif st.pockets == "jeans":
        d, t = p.path([(-.33, 102.6), (-.325, 99.5), (-.25, 96.2), (-.12, 94.8), (0, 94.6)], 40)
        line(d, 1.0, .07, (t > 0) * (t < 1))
        col = lay(col, c["dark"], ramp(d, .45, .38) * (d > 0) * (t > .001) * (t < .999) * .75)
        sew(d + .28, t * 16, m=(t > .02) * (t < .98)), sew(d + .62, t * 16, m=(t > .02) * (t < .98))
        for rc, rz in ((-.315, 100.6), (-.028, 95.4)):                     # 铆钉
            r = np.hypot(X - float(F.width(rc, rz)), Z - rz)
            col = lay(col, np.array([.36, .22, .18], np.float32), ramp(r, .40, .35))
            col = lay(col, np.array([.86, .60, .42], np.float32), ramp(r, .28, .23))
        # 后贴袋：五边形
        pts = [(.17, 96.4), (.185, 88.0), (.36, 84.4), (.545, 87.8), (.565, 96.0), (.17, 96.4)]
        d, t = p.path(pts, smooth=False)
        line(d, 1.0, .08)
        sew(d - .30, t * 48), sew(d - .64, t * 48)
        d, t = p.path([(.20, 91.4), (.28, 92.0), (.365, 90.4), (.45, 91.8), (.545, 91.0)], 40)
        sew(d, t * 13, .8, (t > .01) * (t < .99))
        # 育克
        d, t = p.path([(0, 98.8), (.35, 97.9), (CF, 95.4)], 24)
        line(d, .9, .06), sew(d - .28, t * 24), sew(d - .60, t * 24)
    elif st.pockets == "side":
        d, t = p.path([(-.03, 100.5), (-.035, 94), (-.02, 87.5)], 20)
        line(d, .9, .06, (t > 0) * (t < 1))
    if st.knee_seam:
        for zz, bend in ((60.0, 1.2), (43.5, -1.0)):
            d, t = p.path([(0, zz), (-.25, zz - bend * .5), (-.5, zz - bend), (-.75, zz - bend * .5), (-1, zz)], 40)
            line(d, .85, .06), sew(d - .30, t * 26)
    for x0, w, k in st.stripe:
        col = lay(col, rgb(k), ramp(np.abs(X - x0), w + .03, w - .03) * low * (1 - .35 * q))
    for i in range(st.pleat):
        d = X - p.at(-.50 + .11 * i)
        line(d, .95, .06, ramp(Z, 88, 100))
        col = lay(col, c["dark"], ramp(d, .9 * 1.0, .8) * (d > 0) * ramp(Z, 90, 101) * .7)
    # 腰头压出来的影子
    col = lay(col, c["deep"], ramp(Z, 101.25, 101.45) * .75)
    if st.band == "elastic":
        g = np.sin(p.c[None] * 2 * np.pi * 17 + np.sin(p.c[None] * 23) * 1.4)
        col = lay(col, c["dark"], ramp(g, .62, .72) * ramp(Z, 97 + 2.0 * np.sin(p.c[None] * 41), 100) * .85)
    # 裤脚折边
    if st.cuff == "hem":
        d = Z - h - (2.4 if st.cloth != "denim" else 1.3)
        sew(d, X, .75)
        line(d + .22, .22, .05, 1.0, "edge")
        if st.fade:
            col = lay(col, c["edge"], ramp(Z - h, .30, .12) * .6)
    if st.cuff == "rib":
        t = 5.6
        on = ramp(Z - h, t, t - .08)
        g = np.sin(p.c[None] * 2 * np.pi * 34) * .5 + .5
        rib = c["main"] + (c["light"] - c["main"]) * ramp(g, .6, .8)[..., None] * .7 + (c["deep"] - c["main"]) * ramp(g, .30, .12)[..., None] * .75
        col = col * (1 - on[..., None]) + rib * on[..., None]
        line(Z - h - t, 1.0, .10)
        g = np.sin(p.c[None] * 2 * np.pi * 13 + 1.3)
        col = lay(col, c["deep"], ramp(g, .70, .80) * ramp(Z - h, t + 2.6 + .8 * np.sin(p.c[None] * 19), t) * (Z - h > t) * .7)
    if st.cuff == "turn":
        col = lay(col, c["deep"], ramp(Z - h, st.turn * 100 + 1.1, st.turn * 100 + .9) * .7)      # 卷边投下的影子
    if st.cut == "tucked":
        col = lay(col, c["deep"], ramp(Z, 35.2, 34.0) * .8)
    return np.clip(col, 0, 1)


def paint(b, st, path):
    c = {k: rgb(getattr(st, k)) for k in ("main", "light", "dark", "deep", "edge", "inside")}
    ss = 2 if st.fine else 1
    F = Form(b, st)
    img = np.empty((TEX * ss, TEX * ss, 3), np.float32)
    img[:] = c["main"]
    for s in (0, 1):
        q = paint_leg(F, st, s, ss, c)
        w = min(q.shape[1], (TEX - s * 1024) * ss)
        img[:q.shape[0], s * 1024 * ss:s * 1024 * ss + w] = q[:, :w]
    thread = rgb(st.stitch) if st.stitch else c["dark"] * .6 + c["deep"] * .4

    def block(x, y, w, h):
        yy, xx = np.mgrid[0:h * ss, 0:w * ss].astype(np.float32)
        return (slice(y * ss, (y + h) * ss), slice(x * ss, (x + w) * ss)), (xx + .5) / ss, (yy + .5) / ss
    # 腰头：图里从上到下是里侧、上沿、正面、下沿
    at, x, y = block(0, BAND_Y, TEX, BAND_H)
    e = (y - 3) / (BAND_H - 6)
    e = (e - .24) / (.92 - .24)
    um = x / TEX * 66.0
    col = np.empty((*x.shape, 3), np.float32)
    col[:] = c["main"]
    col = lay(col, c["light"], ramp(e, .16, .10) * .8)
    col = lay(col, c["dark"], ramp(e, .80, .86) * .9)
    if st.band == "elastic":
        g = np.sin(um * 2 * np.pi / 1.15 + np.sin(um * 1.7) * .9)
        col = lay(col, c["dark"], ramp(g, .30, .45))
        col = lay(col, c["deep"], ramp(g, .80, .90) * .8)
        for k in (.33, .66):
            col = lay(col, c["deep"], ramp(np.abs(e - k), .035, .015) * .6)
    for k in (.09, .91):
        col = lay(col, thread, ramp(np.abs(e - k), .032, .014) * dash(um) * .9)
    col = lay(col, c["deep"], ramp(np.abs(um - 1.9), .07, .03) * (st.band != "elastic"))      # 搭门
    col = lay(col, c["inside"], ramp(e, -.08, -.12))
    img[at] = col
    # 卷边：里子翻出来，颜色浅一点
    at, x, y = block(0, CUFF_Y, TEX, CUFF_H)
    out = c["main"] + (c["edge"] - c["main"]) * (.55 if st.cuff == "turn" else 0)
    col = np.empty((*x.shape, 3), np.float32)
    col[:] = out
    if st.cuff == "turn":
        g = np.sin(x * .021 + 2 * np.sin(x * .0071)) * .5 + .5
        col = lay(col, out * .86, ramp(y + 26 * g, 92, 95) * .9)
        for cx in (518, 1542):                                              # 外侧缝在卷边上露出来的缝份
            col = lay(col, out * .70, ramp(np.abs(x - cx), 3.2, 1.6))
            col = lay(col, out * .84, ramp(np.abs(x - cx), 15, 14) * .7)
        col = lay(col, out * .72, ramp(np.abs(y - 19), 1.8, .8) * dash(x / 18) * .8)
        if st.cloth == "linen":
            col *= (1 + .02 * np.sin(x * 1.7) * np.sin(y * 1.9))[..., None]
    col = lay(col, c["inside"], ramp(y, 107, 110))
    img[at] = col
    at, x, y = block(0, IN_Y, TEX, IN_H)
    img[at] = lay(np.broadcast_to(c["dark"], (*x.shape, 3)).copy(), c["inside"] * .92, ramp(y, 4, 8))
    # 贴袋、袋盖、裤襻、扣子
    at, x, y = block(0, BAG_Y, TEX, BAG_H)
    col = np.empty((*x.shape, 3), np.float32)
    col[:] = c["main"]
    X = x - 8
    u, v = X / BAG_W, (y - 3) / (BAG_H - 6)
    body = (x < BAG_W + 14)
    cm = u * 13.0
    col = lay(col, c["dark"], body * ramp(np.abs(u - .5), .085, .080) * .85)      # 风琴褶
    col = lay(col, c["deep"], body * ramp(np.abs(np.abs(u - .5) - .085), .010, .004))
    col = lay(col, c["deep"], body * ramp(v, .50, .44) * .75)                     # 袋盖的影子
    r = np.minimum(np.minimum(cm, 13 - cm), (1 - v) * 14)
    col = lay(col, c["light"], body * ramp(r, .34, .28) * .6)
    col = lay(col, thread, body * ramp(np.abs(r - .55), .075, .035) * dash(np.where((1 - v) * 14 < np.minimum(cm, 13 - cm), cm, v * 14)))
    u2 = (x - 8 - BAG_W - 12) / BAG_W
    flap = (u2 > -.02) & (u2 < 1.02)
    cm = u2 * 14
    r = np.minimum(np.minimum(cm, 14 - cm), (1 - v) * 5.6)
    col = lay(col, c["light"], flap * ramp(v, .30, .22) * .7)
    col = lay(col, c["dark"], flap * ramp(v, .72, .80) * .7)
    col = lay(col, thread, flap * ramp(np.abs(r - .50), .075, .035) * dash(np.where((1 - v) * 5.6 < np.minimum(cm, 14 - cm), cm, v * 5.6)))
    for k in (.2, .8):
        rr = np.hypot((u2 - k) * 14, (v - .62) * 5.6)
        col = lay(col, c["deep"], flap * ramp(rr, .55, .48))
        col = lay(col, c["edge"], flap * ramp(rr, .38, .32))
    loop = (x > 1890) & (x < 1934)
    col = lay(col, c["light"], loop * ramp(np.abs(x - 1914), 6, 5) * .6)
    col = lay(col, thread, loop * ramp(np.abs(np.abs(x - 1914) - 7), 1.2, .5) * dash(y / 16) * .8)
    col = lay(col, c["dark"], loop * ramp(v, .80, .86))
    rr = np.hypot(x - 1965, y - 32)
    but = np.array([.62, .50, .40], np.float32) if st.cloth == "denim" else c["deep"] * .4 + c["edge"] * .6
    col = lay(col, but * .55, ramp(rr, 29, 28))
    col = lay(col, but, ramp(rr, 23, 22))
    for dx, dy in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
        col = lay(col, but * .35, ramp(np.hypot(x - 1965 - dx, y - 32 - dy), 3.2, 2.2))
    img[at] = col
    if st.band == "belt":
        img[BAG_Y * ss:(BAG_Y + BAG_H) * ss, BX * ss:(BX + BW) * ss] = paint_belt(st, ss)
    im = Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB")
    n = 2048 if st.fine else 1024
    im.resize((n, n), Image.LANCZOS).save(path)
    return path


def paint_belt(st, size, ss=3):
    """皮带、扣子那块图，放大 size 倍。"""
    y, x = np.mgrid[0:BH * ss, 0:BW * ss].astype(np.float32)
    x, y = (x + .5) / ss, (y + .5) / ss
    m, d, l = rgb(st.belt), rgb(st.belt_deep), rgb(st.belt_light)
    col = np.empty((*x.shape, 3), np.float32)
    col[:] = m

    def strap(y0, y1, on, cm):
        nonlocal col
        e = (y - y0) / (y1 - y0)
        col = lay(col, l, on * (ramp(e, .10, .14) * ramp(e, .34, .30) * .55))                # 上沿一道光
        col = lay(col, d, on * ramp(e, .74, .78) * .55)
        for k in (.13, .87):
            col = lay(col, d, on * ramp(np.abs(e - k), .045, .02) * dash(cm, .26, .13) * .85)
    strap(12, 68, y < 82, x / BW * 68)
    end = (y > 86) & (x < 262)
    strap(91, 121, end, x / 14)
    for cx in (120, 146, 172, 198):                                                       # 针眼
        col = lay(col, d * .7, end * ramp(np.hypot(x - cx, (y - 106) * 1.25), 3.2, 2.2))
    keep = (y > 86) & (x > 264) & (x < 302)
    strap(91, 121, keep, y / 14)
    g = rgb(st.metal)
    met = (y > 84) & (x > 320)
    col = np.where(met[..., None], g, col)
    s = (x - 400) * .5 + (y - 104)
    col = lay(col, g * [.52, .50, .58], met * (x < 470) * ramp(s, 6, 9))
    col = lay(col, np.ones(3, np.float32), met * (x < 470) * ramp(np.abs(s + 17), 6, 4.5) * .9)
    col = lay(col, g * [.52, .50, .58], met * (x >= 470) * ramp(y, 104, 106))
    im = Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8"))
    return np.asarray(im.resize((BW * size, BAG_H * size), Image.LANCZOS), np.float32) / 255


def paint_calf(st, skin, shade, path, w=512, h=1024, ss=2):
    """乘在肤色上：裤脚的影子、膝盖的血色、膝窝和脚踝的折痕。"""
    W, H = w * ss, h * ss
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, t = ((x + .5) / W - .004) / .992, ((y + .5) / H - .004) / .992
    zs = np.array(calf_rows(st))
    Z = (zs[0] - t * (zs[0] - .02)) * 100
    A = (legs.TH0 + u * 2 * np.pi + np.pi) % (2 * np.pi) - np.pi
    warm = np.clip(rgb(shade) / rgb(skin), 0, 1)
    rose = warm * np.array([1.0, .95, .96], np.float32)
    col = np.ones((H, W, 3), np.float32)
    col = lay(col, rose, .46 * bell(A, .02, .62) * bell(Z, 51.6, 3.0) + .26 * bell(np.abs(A), 3.14, .7) * bell(Z, 50, 2.6))
    col = lay(col, rose * np.array([.95, .84, .86], np.float32), legs.creases(A, Z) * .75)
    col = lay(col, np.ones(3, np.float32), .5 * bell(A, .10, .17) * bell(Z, 53.4, .7))
    e = st.hem * 100 - 1.6 + .5 * np.sin(A * 2 + .6) + .25 * np.sin(A * 5 + 1)
    col = lay(col, warm, ramp(Z, e - .05, e + .05) * .62)
    if st.sock:
        col = lay(col, warm * np.array([.98, .93, .92], np.float32), ramp(Z - st.sock_top * 100, .55, .28) * .85)
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).resize((w, h), Image.LANCZOS).save(path)
    return path


def mats(texdir, st=None, b=None, **kw):
    b, st = b or B.Body(), st or Style(**kw)
    os.makedirs(texdir, exist_ok=True)
    j = lambda n: os.path.join(texdir, n + ".png")
    out = {"trousers": Mat("#FFFFFF", st.shade, paint(b, st, j("trousers")), kind="cloth")}
    if st.bare():
        skin, shade = st.skin, st.skin_shade
        if not skin or not shade:
            import face
            d = face.Style()
            skin, shade = skin or d.skin, shade or d.skin_shade
        out["trousers_leg"] = Mat(skin, shade, paint_calf(st, skin, shade, j("trousers_leg")), kind="skin")
    if st.sock:
        s = sock_style(st)
        out["trousers_sock"] = Mat("#FFFFFF", s.sock_shade, legs.paint_sock(b, s, j("trousers_sock"), 256, 512, 2), kind="cloth")
    return out


# ---- 谁穿哪条 ----------------------------------------------------------------------------------------
BLACK_BELT = dict(belt="#38353C", belt_deep="#1C1A22", belt_light="#5C5964")
INDIGO = dict(cut="slim", cloth="denim", press=0, pockets="jeans", stitch="#C08A54", hem=.078, tilt=.012, belt="#5A4436", belt_deep="#33231D", belt_light="#7F6552")
WORK = dict(cut="cargo", press=0, cargo=True, knee_seam=True, slack=.5, sock="#4A4A52")
SHORTS = dict(cut="shorts", press=.5, tilt=.004, slack=.25)
TUCKED = dict(cut="tucked", hem=.240, tilt=0, sock="#2E2E36", sock_top=.250)
SCHOOL = Style()                                                            # 校服裤的省面版，配角用；换小处的用 replace(SCHOOL, …)

WEAR = {
    "player_male": wear("#34394C", fine=True, cut="uniform", trim=.105, iron=.105, hem=.0920, sock="#2B2F40", waist=(1.000, 1.026),
                        belt="#38312F", belt_deep="#211E22", belt_light="#544A46"),
    # 校园
    "teacher_homeroom": wear("#4B4C55", hem=.080, sock="#2B2B31", **BLACK_BELT),
    "librarian": wear("#50382F", cut="slacks", loose=1.05, press=.4, cloth="cord", band="button", sock="#D9D2C6", hem=.074),
    "band_bass": replace(SCHOOL, seed=11),
    "band_guitar": replace(SCHOOL, seed=5, press=.7, hem=.074, sock="#E4E0DA"),
    "club_ai_head": replace(SCHOOL, seed=8, press=.5, slack=.25, hem=.072, sock="#5A5D66"),
    "gardener": replace(SCHOOL, press=0, slack=.4, seed=21, **TUCKED),
    "canteen_aunt": wear("#343B5A", cut="slacks", loose=1.06, press=0, trim=.02, band="elastic", pockets="side", slack=.35, sock="#F1EFEE", hem=.076),
    # 城里
    "arcade_staff": wear("#34333D", hem=.690, band="button", pockets="jeans", stitch="#6A6876", sock=None, **{**SHORTS, "press": 0}),
    "clerk_day": wear("#37363D", cut="slim", press=.4, trim=.02, sock="#EFEDEE", **BLACK_BELT),
    "clerk_night": wear("#35343A", cut="slacks", press=.4, trim=.02, slack=.2, sock="#2B2A30", **BLACK_BELT),
    "book_owner": wear("#5E4137", cut="wide", press=.5, pleat=2, cloth="linen", band="button", slack=.45, sock="#7D6A5E", hem=.066),
    "phone_master": wear("#6B6B73", **{**WORK, **BLACK_BELT}),
    "homeware_boss": wear("#54555E", cut="slacks", loose=1.08, press=.5, trim=.02, band="elastic", pockets="side", sock="#8C6A6A", hem=.078),
    "boutique_staff": wear("#ECE6DA", hem=.548, pleat=1, band="button", sock=None, **SHORTS),
    "record_owner": wear("#2F3C5C", fade=.40, sock="#3A3438", **INDIGO),
    "cafe_owner": wear("#36343A", cut="slim", press=.3, trim=.02, hem=.100, tilt=.008, sock="#2B2A30", **BLACK_BELT),
    "photographer": wear("#323D5B", fade=.75, seed=9, sock="#6A5A4C", **INDIGO),
    "ramen_uncle": wear("#4D4B51", press=0, loose=1.06, slack=.8, band="elastic", pockets="side", **TUCKED),
    "clocksmith": wear("#4A494F", sock="#2B2B31", seed=14, **BLACK_BELT),
    "scrap_seller": wear("#4B474D", **{**WORK, "slack": .8, "seed": 17, "belt": "#5B5236", "belt_deep": "#352F1E", "belt_light": "#837850"}),
    "courier": wear("#34343B", cut="jogger", press=0, cuff="rib", cloth="knit", band="elastic", pockets="side", hem=.095, tilt=.004, slack=.35,
                    stripe=((-.42, .17, "#C9CBD3"), (.42, .17, "#C9CBD3")), sock="#4A4648", sock_top=.170),
    "river_grandpa": wear("#A98D62", cut="wide", loose=.94, press=.4, cuff="turn", turn=.045, hem=.292, tilt=.004, cloth="linen", band="button", slack=.7, sock=None),
    # 夜里
    "station_staff": wear("#343C5E", sock="#26262E", seed=6, **BLACK_BELT),
    "guard": wear("#333B5C", loose=1.04, slack=.3, sock="#26262E", seed=19, **BLACK_BELT),
    "landlord": wear("#6F6A70", cut="slim", press=.6, trim=.02, band="elastic", pockets="side", hem=.092, tilt=.006, sock=None),
    "cap_kid": wear("#BE9A6C", hem=.560, band="button", pockets="jeans", stitch="#8E6E48", sock="#F3F1F2", sock_top=.150, **{**SHORTS, "press": 0}),
    # 路人
    "crowd_boy_a": SCHOOL,
    "crowd_boy_b": replace(SCHOOL, seed=12),
    "crowd_office_m": wear("#44485A", sock="#2B2B31", seed=4, **BLACK_BELT),
    "crowd_casual_m": wear("#3E5077", fade=.8, seed=13, sock="#D8D6D8", **INDIGO),
    "crowd_mother": wear("#8C8078", cut="slacks", loose=1.04, press=.8, trim=.02, band="button", sock="#D9CFC6"),
    "crowd_granny": wear("#6A5F72", cut="slacks", loose=1.05, press=.4, trim=.02, band="elastic", pockets="side", sock="#CFC6CC"),
    "crowd_grandpa": wear("#7D7568", cut="slacks", loose=1.06, press=.6, slack=.3, sock="#E3E0DC", belt="#5A4436", belt_deep="#33231D", belt_light="#7F6552"),
    "crowd_kid_m": wear("#4B5A7E", hem=.565, band="elastic", pockets="side", sock="#F3F1F2", sock_top=.200, **{**SHORTS, "press": 0}),
    "crowd_staff_f": wear("#3B3A42", cut="slim", press=.3, trim=.02, sock="#2B2A30", **BLACK_BELT),
    "crowd_staff_m": wear("#3B3A42", press=.8, sock="#2B2A30", seed=16, **BLACK_BELT),
}
# 同一条裤子的换色：路人的 variants 用，texture 重画，网格不变
DYES = {
    "crowd_office_m": ("#3E3B42", "#5A5F6E", "#4C4238"),
    "crowd_casual_m": ("#2C3550", "#6E86AE", "#4B4A50"),
    "crowd_mother": ("#4A5068", "#B9AFA2", "#5D4B45"),
    "crowd_granny": ("#4E5663", "#7A5E5E", "#5B6B62"),
    "crowd_grandpa": ("#55606E", "#5D5148", "#8E8674"),
    "crowd_kid_m": ("#B79A70", "#6B4B4B", "#4E5A4E"),
}


def dyed(who):
    """[Style]：WEAR[who] 的几个换色。"""
    return [replace(WEAR[who], **tones(c)) for c in DYES.get(who, ())]
