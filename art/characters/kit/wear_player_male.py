"""男主角校服的收尾：别的模块做好的几件，照设定图把形正一正。全在母版的 T 姿上改，表里用厘米。

    parts = wear_player_male.fit(w.parts)

开衫   cardigan.py 归女主角那边，这里不碰它：做完以后逐行量它现在多宽多深，收放到设定图量来的数；那边怎么改，这里量出来的比例跟着变
衬衫   裤腰比女生的裙腰低两厘米多，把下摆往下接进皮带里
领子   往上立一厘米多；两片领尖往中间收两厘米半，压在领带上，设定图里领口只敞一条缝
徽章   缩到画里的大小
鞋     脚尖往外撇，和设定图正面一样；裤脚不动，正好盖住鞋口
"""
from dataclasses import replace

import numpy as np
from scipy.interpolate import PchipInterpolator

import parts as PT

HEM = 75.7                               # 开衫下摆到哪；膝上一掌，盖住手腕，不盖大腿根
FIX = 105.0                              # 这个高度以上长短不动
# 高度，半宽，背后多深，胸前多深。设定图正面和背面的宽对不上（20.5 和 18），取中间；99 以上的宽是袖子，不收
BOX = np.array([[75.0, 18.2, 14.8, 12.6], [80.1, 18.6, 15.1, 12.6], [83.8, 19.2, 16.0, 13.9], [87.5, 19.3, 16.4, 13.9], [91.2, 19.3, 16.0, 13.9], [95.0, 19.1, 15.7, 13.6],
                [98.7, 18.4, 15.1, 12.9], [102.4, 0, 14.2, 12.0], [106.1, 0, 13.6, 11.4], [109.9, 0, 13.0, 11.0], [113.6, 0, 12.7, 10.6], [119.2, 0, 12.1, 10.4]])
TOE = 15.0                               # 脚尖外撇几度
BADGE = .70
LEAF = (2.5, .80)                        # 领尖往中间收多少、往前让出领带多少
TAIL = (112.0, 100.7)                    # 衬衫从哪往下接，接到哪


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rows(v, z, half=1.6):
    """每个高度上的半宽、背深、胸前深。"""
    body = np.abs(v[:, 0]) < 30
    out = []
    for q in z:
        p = v[body & (np.abs(v[:, 2] - q) < half)]
        out.append((np.abs(p[:, 0]).max(), p[:, 1].max(), -p[:, 1].min()))
    return np.array(out)


def hem(v):
    """只动长短：FIX 以下按比例收到 HEM。"""
    lo = v[:, 2].min()
    v = v.copy()
    v[:, 2] = np.where(v[:, 2] < FIX, FIX - (FIX - v[:, 2]) * (FIX - HEM) / (FIX - lo), v[:, 2])
    return v


def box(v):
    """直筒：腰上不收，下摆不撇。"""
    v = hem(v)
    k = BOX[:, 1:] / rows(v, BOX[:, 0])
    k[BOX[:, 0] > 99, 0] = k[BOX[:, 0] < 99, 0][-1]
    k[0] = k[1] * BOX[0, 1:] / BOX[1, 1:]                                        # 最底下一行只有背后那圈点，量不出胸前，照上一行的比例
    kx, kb, kf = (PchipInterpolator(BOX[:, 0], k[:, i])(np.clip(v[:, 2], BOX[0, 0], BOX[-1, 0])) for i in range(3))
    a, z = np.abs(v[:, 0]), v[:, 2]
    on = ramp(a, 22, 17) * ramp(z, 127, 120)                                     # 肩和袖子不动
    low = np.where(z < 108, 1.0, on)
    v[:, 0] *= 1 + (kx - 1) * ramp(z, 107, 99)
    v[:, 1] *= 1 + (np.where(v[:, 1] > 0, kb, kf) - 1) * low
    return v


def toe(v):
    """鞋和袜子绕脚踝往外转，到裤脚里面转没了。"""
    s = np.sign(v[:, 0])
    c = np.stack([s * 8.3, np.full(len(v), 1.0)], -1)
    a = np.radians(TOE) * ramp(v[:, 2], 13, 9) * s
    d = v[:, :2] - c
    v = v.copy()
    v[:, 0], v[:, 1] = c[:, 0] + d[:, 0] * np.cos(a) - d[:, 1] * np.sin(a), c[:, 1] + d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a)
    return v


def tail(v):
    z, lo = v[:, 2], v[:, 2].min()
    v = v.copy()
    v[:, 2] = np.where(z < TAIL[0], TAIL[0] - (TAIL[0] - z) * (TAIL[0] - TAIL[1]) / (TAIL[0] - lo), z)
    return v


def collar(v):
    v = v.copy()
    k = np.clip((138.0 - v[:, 2]) / 6.0, 0, 1) * ramp(v[:, 1], 1.0, -2.5)          # 领尖是 1，翻折线和脖子后面是 0
    v[:, 0] -= np.sign(v[:, 0]) * LEAF[0] * k
    v[:, 1] -= LEAF[1] * k
    v[:, 2] += 1.3 * ramp(v[:, 2], 133.5, 138.5)
    return v


def small(v):
    c = (v.max(0) + v.min(0)) / 2
    return c + (v - c) * BADGE


EDIT = {"cardigan": box, "shirt": tail, "collar": collar, "badge": small, "shoe_loafer": toe, "trousers_sock": toe}


def one(p):
    v = EDIT[p.name](np.asarray(p.v, float) * 100) / 100
    n = p.normals
    if n is not None:                                                            # 原来的法线是抹匀过的，只把形变带来的那点差加上去
        n = np.asarray(n) + PT.normals(v, p.f) - PT.normals(p.v, p.f)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return replace(p, v=v, normals=n)


def neck(parts):
    """脖子的 drawn 改成一个数。person.trim 剪掉领子里那截脖子时漏剪了这一列，长短对不上，组装会报错。"""
    return [replace(p, drawn=np.ones(1)) if p.name == "neck" and p.drawn is not None else p for p in parts]


def fit(parts):
    return neck([one(p) if p.name in EDIT else p for p in parts])
