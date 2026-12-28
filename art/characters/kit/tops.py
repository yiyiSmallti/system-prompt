"""衬衫变体、T 恤、POLO、多口袋背心、针织开扣背心，还有卷起袖子以后露出来的手臂。

    w = closet.outfit(hands={}, tops=dict(st=tops.WEAR["teacher_homeroom"]))
    tops.arms(start=34, tone=hands.Tone(...))        # 只要手臂：从离中线 34 厘米处接到手腕

部件名：tops（衣身、袖子、卷边、门襟、口袋）、tops_collar；外面再套一件（Style.over）时是 tops_over、tops_over_collar；手臂 arm_l、arm_r。
衣身照 shirt.py 的路子：先铺在离身体一定松量的面上，展平成纸样，再按纸样上的折痕表同时推形体、画影子；折痕表、画布、领子的手法都是它的。
内部用厘米，只做母版身体。
"""
import os
from dataclasses import dataclass, replace

import numpy as np
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator

import body as B
import hands as HD
import legs
import lint
import mesh
import parts as PT
import shirt as S
from shirt import BASE, DEEP, FOLD, HI, LINE, SOFT, Fold, along, arclen, drop, offset, step, table, unit

NF = NB = 12                          # 前、后半圈各几列
NK = 5                                # 前领口占几列，其余是肩缝
NR = 9                                # 腋下到肩几行
SIZE = 1024


@dataclass(frozen=True)
class Style:
    main: str = "#FFFFFF"
    accent: str = None                # 拼色
    accent_on: tuple = ()             # 哪里用拼色：collar 领子、sleeve 插肩袖、cuff 袖口、hem 下摆、edge 前襟和领口的镶边
    button: str = "#F7F7FB"
    shade: str = None                 # 背光颜色对本色的倍率；不给就按深浅自动取
    ink: str = None
    cloth: str = "plain"              # plain 平纹、jersey 汗布、linen 亚麻、canvas 帆布、knit 针织
    # 领口
    neck: str = "shirt"               # shirt 开门襟的领窝、crew 圆领
    vee: float = 133.4                # 领口最低点；圆领是前面正中的高度
    scoop: float = 0.                 # 领窝再开大几厘米；套在翻领外面的背心要给，领子才露得出来
    collar: str = "point"             # point 尖领、round 小圆领、polo 罗纹翻领、camp 古巴领、band 立领、rib 圆领罗纹、trim 细镶边、None
    spread: float = .35               # 翻领敞开多少：0 扣到顶，1 和母版衬衫一样敞着
    # 前襟
    front: str = "placket"            # placket 通身门襟、half 半襟、plain 没有
    gap: tuple = ()                   # 敞开的前襟：((高度, 离中线), …)，离中线 0 的那段是扣上的
    buttons: tuple = (129.4, 124.6, 119.8, 115.0, 110.2)
    # 袖子
    sleeve: str = "long"              # long 带袖口、roll 卷起来、short 短袖、None 背心
    end: float = 56.6                 # 袖子到哪，离中线的距离（肘在 31.8，腕在 52）
    roll: float = 4.6                 # 卷边多宽
    mess: float = 0.                  # 卷边乱多少，0 是叠得很齐
    slack: float = 1.0                # 袖子松量倍数
    rib: bool = False                 # 袖口是罗纹
    garter: str = None                # 袖箍颜色
    drop: float = 0.                  # 落肩几厘米
    # 衣身
    ease: float = 1.0
    sleeve_ease: tuple = ()           # 袖子的松量自己给，同 shirt.Style；不写用 shirt.Ease.SLEEVE
    loose: float = 0.                 # 整件再往外加几厘米；套在别的衣服外面时用
    boxy: float = 0.                  # 0 顺着腰收，1 从胸口直直垂到下摆
    shoulder: float = 1.2
    lift: float = 0.                  # 领面抬高几厘米：外面还要套背心时给一点，领子才搭在背心上面
    pouch: float = .9                 # 塞进腰里时鼓出多少
    hem: str = "tuck"                 # tuck 塞进腰里、out 放在外面、half 前面塞着后面跑出来
    hem_z: float = 94.
    tail: float = 0.                  # 下摆前后比两侧长多少
    notch: float = 0.                 # 前襟下角往上收多少
    thick: float = .22
    fold: float = 1.0
    vary: int = 0                      # 折痕换一副：1 左右对调，2 挪开一点，3 又对调又挪开；同款两个人站一起时用
    yoke: bool = True
    pleat: str = "box"                # 后背的褶：box 正中一道、side 两侧各一道、None
    pockets: tuple = ()               # (样式, 边 1 左 -1 右, 离中线, 高度, 宽, 高)；样式 dress 尖底、square 方、cargo 带盖立体、tab 后腰襻
    zips: tuple = ()                  # 口袋上方的拉链口：(离中线, 高度, 宽)
    # 其他
    over: "Style" = None              # 外面再套一件
    bare: float = None                # 手臂从哪里开始做；不给就按袖子自动定，长袖不做
    tone: HD.Tone = None              # 手臂肤色，和 hands 用同一个
    brawn: float = 0.                 # 手臂结实多少
    hand: HD.Hand = None              # 手做过改动（大小、厚薄）的，把同一个 Hand 传进来，手腕才接得上


class Form(S.Form):
    def put(self, p, off, n=8, free=(1, 1, 1)):
        """离身体三四厘米的宽袖子上，距离场的梯度不准，一步到位会来回跳：迈小一点，留下最准的那一步。"""
        p = np.asarray(p, float).copy()
        best, err = p.copy(), np.full(p.shape[:-1], np.inf)
        for i in range(int(n * 1.6) + 1):
            d, g = self.at(p)
            g = g * np.array(free, float)
            e = (off(p) if callable(off) else off) - d
            ok = np.abs(e) < err
            best[ok], err[ok] = p[ok], np.abs(e)[ok]
            p += (.75 * e.clip(-1.5, 1.5) / np.maximum((g * g).sum(-1), .25))[..., None] * g
        return best


# ---- 松量和铺面 ---------------------------------------------------------------------------------------
class Ease(S.Ease):
    def __init__(self, b, st):
        super().__init__(b, st)
        F_, S_, K_ = S.Ease.FRONT, S.Ease.SIDE, S.Ease.BACK
        o = st.loose
        self.FRONT, self.SIDE, self.BACK = (lambda z: F_(z) + o), (lambda z: S_(z) + o), (lambda z: K_(z) + o)
        k, e = st.slack, st.end
        if st.sleeve == "roll":
            t = e - st.roll
            pts = [(12, .75), (15, .9), (18.5, 1.05 * k), (t - 7, 1.1 * k), (t - 3, 1.4 * k), (t - .9, 1.25 * k), (t + .4, SNUG + .1), (t + 2, SNUG - .1)]
        elif st.sleeve == "short":
            pts = [(12, .75), (15, .95), (18.5, 1.25 * k), (e - 1, 1.7 * k), (e, 1.72 * k), (e + 3, 1.72 * k)]
        else:
            pts = [(x, v * (k if 18 < x < 49 else 1)) for x, v in zip((12, 15, 20, 26, 31, 34, 38, 42, 45, 47.5, 49, 50.2, 51, 52),
                                                                         (.75, .85, 1.0, 1.15, 1.0, 1.1, 1.5, 1.95, 2.1, 1.85, 1.45, .95, .45, .30))]
            if st.garter:                                                  # 袖箍勒进去，上面鼓一圈
                pts = [p for p in pts if not 20 < p[0] < 31] + [(21, 1.25), (23.4, 1.4), (25.0, .72), (26.6, .72), (28.4, 1.3)]
        pts = sorted(pts)
        out = [pts[0]]
        for p in pts[1:]:
            if p[0] > out[-1][0] + .3:
                out.append(p)
            elif p[1] != out[-1][1] and p[0] > e - st.roll - 1:
                out[-1] = p
        f = table(*zip(*out))
        self.SLEEVE = lambda x: f(x) + o
        self.snug = 0 if st.sleeve else .5 * o                             # 背心的袖窿往里收，贴着里面那件的肩

    def __call__(self, p):
        out = super().__call__(p)
        if self.snug:
            x, z = np.abs(p[..., 0]), p[..., 2]
            out = out - self.snug * step(9.5, 13.5, x) * step(114, 121, z)
            out = out - 1.3 * self.snug * step(10.5, 7.5, x) * step(126, 131, z)   # 领口那一圈也贴着，里面那件的领子才搭得上来
        return out


SNUG = .80                            # 卷边离手臂多远


def gap_at(st, z):
    if not st.gap:
        return np.zeros_like(np.asarray(z, float))
    q = np.array(sorted(st.gap), float)
    return np.interp(z, q[:, 0], q[:, 1])


def tail_of(st, deg):
    """每个方位有几成放在外面。"""
    if st.hem == "half":
        return step(62, 108, deg)
    return np.full(np.shape(deg), 1. if st.hem == "out" else 0.)


def hem_line(st, deg):
    """放在外面的下摆高度。"""
    c = np.cos(np.radians(deg))
    return st.hem_z - st.tail * np.abs(c) ** 1.4 + .35 * st.tail + st.notch * step(20, 0, deg)


def _half(b, F, st, side, off):
    """半边（x>=0）的壳。side 只决定左右两边不一样的起伏；布线两边相同。"""
    P, n = [], 0

    def add(q):
        nonlocal n
        q = np.asarray(q, float).reshape(-1, 3)
        P.append(q)
        n += len(q)
        return np.arange(n - len(q), n)
    ring = lambda th, z, o: b.torso_at(th, np.asarray(z) * .01, np.asarray(o) * .01) * 100
    fine = np.linspace(0, np.pi, 400)
    L = arclen(ring(fine, 117., 1.1))
    mid = np.interp(np.pi / 2, fine, L)
    th = np.interp(np.concatenate([np.linspace(0, mid, NF + 1), np.linspace(mid, L[-1], NB + 1)[1:]]), L, fine)
    deg = np.degrees(th)

    def cols(z, o):
        """前襟敞开时把前面几列往旁边挤。"""
        q = ring(fine[:200], z, o)
        t0 = np.interp(gap_at(st, z), q[:, 0], fine[:200])
        return np.where(th < np.pi / 2, t0 + th * (np.pi / 2 - t0) / (np.pi / 2), th)
    # 塞进腰里的那几行：和母版衬衫一样，在裙腰上面鼓一圈再收进去
    puff = np.array(S.PUFF[side], float)
    zc, oc = [PchipInterpolator(puff[:, 0], puff[:, k])(deg) for k in (1, 2)]
    oc = .2 + (oc - .2) * st.pouch
    zt = np.minimum(105.45, zc - .95)
    o1 = np.full_like
    Zt = np.stack([o1(zc, 103.3), o1(zc, 104.4), zt - .15, zt + .10 * (zc - zt), zt + .50 * (zc - zt), zc, zc + .45 * (110. - zc)])
    Ot = np.stack([o1(zc, -1.8), o1(zc, -.95), o1(zc, .10), .2 + .62 * (oc - .2), .2 + .92 * (oc - .2), oc, oc * .985])
    out = tail_of(st, deg)
    zh = hem_line(st, deg)
    t = np.array([0, .045, .22, .42, .62, .82, 1.])[:, None]
    Zo = zh + (108.8 - zh) * t
    c2 = np.cos(th) ** 2
    Oo = np.where(th < np.pi / 2, off.FRONT(108.6), off.BACK(108.6)) * c2 + (off.SIDE(108.6) + .35) * (1 - c2)
    r = np.radians(deg)
    wave = (.42 * np.sin(5 * r + 1.1 * side) + .26 * np.sin(9 * r + 2.3 * side)) * step(0, 14, deg) * step(180, 166, deg) * st.fold
    Oo = Oo * st.ease + wave * (1 - t) ** .8
    Z, O = Zt + (Zo - Zt) * out, Ot + (Oo - Ot) * out
    # 腋下那一圈，两侧抬到腋窝；没有袖子的背心袖窿低一些
    under = 120.9 if st.sleeve else 119.9
    q = ring(cols(under, 1.2), under + .7 * np.sin(th) ** 6, 1.2)
    q[NF, 0] = 14.6
    arm = F.put(q, off, 12, (1, 1, 0))
    arm[0, 0] = gap_at(st, under)
    foot = ring(cols(Z[0, 0], O[0, 0]), Z[0], O[0])
    if out.min() < 1:                                                       # 塞着的部分从腰上鼓包的脊线量起
        foot = foot * out[:, None] + ring(th, Z[5], O[5]) * (1 - out[:, None])

    def hang(p):
        """直身的衣服从胸口直直垂到下摆，不跟着腰收。"""
        k = ((p[:, 2] - foot[:, 2]) / (arm[:, 2] - foot[:, 2])).clip(0, 1)[:, None]
        q = foot + (arm - foot) * k
        q[:, 2] = p[:, 2]
        w = (st.boxy * np.where(p[:, 2] > foot[:, 2] - .01, 1, 0))[:, None]
        p = p + (q - p) * w
        p[0, 0] = gap_at(st, p[0, 2])
        return p
    low = [add(hang(ring(cols(z[0], o[0]), z, o))) for z, o in zip(Z, O)]
    for z in (110.6, 112.4, 114.4, 116.4, 118.6):
        low.append(add(hang(F.put(ring(cols(z, 1.), z, 1.), off, 8, (1, 1, 0)))))
    low = np.array(low + [add(arm)])
    Q = np.concatenate(P)
    J = len(low) - 1
    on = lambda *pts: F.put(pts, off)
    curve = lambda pts, t: along(F.put(mesh.catmull(np.asarray(pts, float), 200), off), t)
    lin = lambda k: np.linspace(0, 1, k + 1)
    d = st.drop
    if st.sleeve:
        s0 = (13.4 + d, 2.0, 133.6 - .75 * d)
        mf = ((12.9 + .7 * d, -2.4, 123.2), (12.15 + d, -3.6, 127.0), (12.5 + d, -2.0, 131.3 - .4 * d))
        mb = ((13.1 + .7 * d, 6.0, 123.2), (12.5 + d, 7.4, 127.0), (12.9 + d, 6.0, 131.3 - .4 * d))
    else:
        s0 = (12.3 + d, 2.1, 134.1)
        mf = ((12.9, -2.9, 122.0), (11.5 + .6 * d, -4.0, 126.6), (11.5 + d, -2.2, 131.3))
        mb = ((13.2, 6.4, 122.0), (12.1 + .6 * d, 7.8, 126.6), (12.0 + d, 6.2, 131.3))
    U, S_ = Q[low[J][NF]], on(s0)[0]
    gx = float(gap_at(st, st.vee))
    if st.neck == "crew":
        N = on((6.0 + st.scoop, 3.3, 136.5 - .4 * st.scoop))[0]
        V, C = on((gx, -5.8, st.vee))[0], on((0, 8.8, 136.3))[0]
        h = 136.5 - st.vee
        nf = [V, *on((2.3, -5.0, st.vee + .07 * h), (4.25, -3.0, st.vee + .33 * h), (5.5, -.2, st.vee + .70 * h)), N]
        nb = [N, *on((5.0, 6.2, 136.8), (2.7, 8.3, 136.5)), C]
    else:
        c = st.scoop
        N = on((5.6 + c, 3.3, 136.7 - .35 * c))[0]
        V, C = on((gx, -5.8, st.vee))[0], on((0, 8.8 + .3 * c, 136.7 - .75 * c))[0]
        k = (136.7 - st.vee) / 4.95
        nf = [V, *on(*((gx + x * (5.6 + c - gx) / 5.6, y, st.vee + (z - 131.75) * k) for x, y, z in ((1.25, -4.6, 133.4), (2.55, -3.0, 135.25), (4.2, -.6, 136.6)))), N]
        nb = [N, *on((4.8 + .8 * c, 6.2 + .2 * c, 137.0 - .5 * c), (2.6 + .4 * c, 8.3 + .3 * c, 136.8 - .7 * c)), C]
    V[0] = gx
    hf, hb = curve([U, *on(*mf), S_], lin(NR)), curve([U, *on(*mb), S_], lin(NR))
    if d or not st.sleeve:                                                  # 松量大的地方，躯干和手臂两块面交界处会把袖窿线拱出一个角
        for h in (hf, hb):
            for _ in range(5):
                h[1:-1] = (h[:-2] + 2 * h[1:-1] + h[2:]) / 4
    sh = curve([S_, *on((11.4 + .7 * d, 2.2, 134.4 - .3 * d), (9.0 + .3 * d, 2.6, 135.4), (7.2, 3.0, 136.2)), N], lin(NF - NK))
    nf, nb = curve(nf, lin(NK)), curve(nb, lin(NB - NF + NK))
    zf = np.linspace(under, st.vee, 5)[1:-1]
    cf = curve([Q[low[J][0]], *on(*((float(gap_at(st, z)), -9.5, z) for z in zf)), V], lin(NR))
    cb = curve([Q[low[J][-1]], *on((0, 10.6, 125), (0, 10.4, 130)), C], lin(NR))
    cf[:, 0], cb[:, 0] = gap_at(st, cf[:, 2]), 0

    def coons(bot, tp, lf, rt):
        t, u = lin(len(lf) - 1)[:, None, None], lin(len(bot) - 1)[None, :, None]
        return (1 - t) * bot[None] + t * tp[None] + (1 - u) * lf[:, None] + u * rt[:, None] - (
            (1 - t) * ((1 - u) * bot[0] + u * bot[-1]) + t * ((1 - u) * tp[0] + u * tp[-1]))
    gf = coons(Q[low[J][:NF + 1]], np.concatenate([nf, sh[::-1][1:]]), cf, hf)
    gb = coons(Q[low[J][NF:]], np.concatenate([sh, nb[1:]]), hb, cb)
    FU, BU = np.zeros((NR + 1, NF + 1), int), np.zeros((NR + 1, NB + 1), int)
    FU[0], BU[0] = low[J][:NF + 1], low[J][NF:]
    for j in range(1, NR + 1):
        FU[j] = add(gf[j])
    for j in range(1, NR):
        BU[j] = add(gb[j])
    m = NF - NK
    BU[NR][:m + 1] = FU[NR][NK:][::-1]
    BU[NR][m + 1:] = add(gb[NR][m + 1:])
    loop = np.concatenate([[low[J][NF]], FU[1:NR, NF], [FU[NR, NF]], BU[1:NR, 0][::-1]])
    M, rings = 2 * NR, [loop]
    if st.sleeve:
        A = np.concatenate(P)[loop]
        a0 = np.unwrap(np.arctan2(-(A[:, 1] - 1.95), -(A[:, 2] - 127.6)))
        a1 = np.arange(M) * 2 * np.pi / M
        first = 19. + .5 * d
        last = {"long": 52., "roll": st.end - st.roll + 1.2, "short": st.end}[st.sleeve]
        X = np.linspace(first, last, max(int(round((last - first) / (2.35 if st.sleeve == "long" else 1.9))) + 1, 3))
        pre, lim = 4, b.arm[:, 0]
        for k in range(1, pre + len(X)):
            t = min(k / pre, 1.)
            x = A[:, 0] + (X[0] - A[:, 0]) * t if k < pre else np.full(M, X[k - pre])
            a = a0 + (a1 - a0) * step(0, 1.2, t)
            rz, ry, z0, y0 = np.moveaxis(b._a(np.clip(x, lim.min(), lim.max())), -1, 0)
            r = np.hypot(ry * np.sin(a), rz * np.cos(a)) + 1.
            q = F.put(np.stack([x, y0 - r * np.sin(a), z0 - r * np.cos(a)], -1), off, 10, (0, 1, 1) if k >= pre else (.3, 1, 1))
            if k >= pre and st.sleeve == "short":                          # 离开腋下以后就是绕着手臂的一圈，宽松的短袖不靠距离场
                o = off(q)
                e_ = np.stack([x, y0 - (ry + o) * np.sin(a), z0 - (rz + o) * np.cos(a)], -1)
                q = q + (e_ - q) * step(19.5, 23.0, x)[:, None]
            c = step(-1.0, -.02, x[0] - st.end + CUFF) if st.sleeve == "long" else 0
            if k >= pre and c > 0:
                cy_, cz_, ry, rz = S.cuff_ring(0)
                q[:, 1:] += (np.stack([cy_ - (ry - .3) * np.sin(a), cz_ - (rz - .3) * np.cos(a)], -1) - q[:, 1:]) * c
            rings.append(add(q))
    rings = np.array(rings)
    Q = np.concatenate(P)
    # 布线匀开，再贴回松量面
    fc = S._faces(low, FU, BU, rings)
    e = np.array([(f[i], f[(i + 1) % 4]) for f in fc for i in range(4)])
    e = np.concatenate([e, e[:, ::-1]])
    cnt = np.bincount(e[:, 0], minlength=len(Q))[:, None]
    fix = np.zeros(len(Q), bool)
    for g in (low[:12 if st.boxy * out.max() else 7], loop, FU[NR], BU[NR], FU[:, 0], low[:, 0], rings[6:]):
        fix[np.ravel(g)] = True
    back = np.concatenate([low[:, -1], BU[:, -1]])
    for it in range(48):
        g = np.zeros_like(Q)
        np.add.at(g, e[:, 0], Q[e[:, 1]])
        g /= cnt
        g[back, 0] = 0
        Q = np.where(fix[:, None], Q, (Q + g) / 2)
        if it % 6 == 5:
            Q[~fix] = F.put(Q[~fix], off, 3)
            Q[back, 0] = 0
    if st.sleeve == "short":                                                # 短袖从肩头到袖口是一条顺的线
        for _ in range(4):
            Q[rings[1:-1], 1:] = (Q[rings[:-2], 1:] + 2 * Q[rings[1:-1], 1:] + Q[rings[2:], 1:]) / 4
    return Q, dict(low=low, FU=FU, BU=BU, rings=rings)


# 插肩线离中线多远，按高度：前片、后片
RAGLAN = [PchipInterpolator([117.5, 119.6, 121.4, 126.5, 131.5, 135.0, 137.5], [40., 17., 13.6, 10.4, 8.0, 6.1, 5.0]),
          PchipInterpolator([117.5, 119.6, 121.4, 126.5, 131.5, 135.6, 138.], [40., 17., 13.6, 10.6, 8.2, 5.6, 4.6])]
CUFF = 5.4                            # 长袖袖口多宽


# ---- 折痕 -------------------------------------------------------------------------------------------
_F = lambda at, p0, p1, w, bend=.2, tone=.55, to=.16, line=2.4, h=.2, soft=.14, **k: Fold(at, tuple(map(tuple, drop(p0, p1, w, bend))), tone, to, line, h, soft, **k)
# 放在外面的衣服：腋下斜着扯下来的几道，腰侧的横褶，下摆往上的长褶
LOOSE = [
    _F("f", (-12.9, 122.6), (-5.6, 113.2), (.55, .85), .3, .72, .16, 4.4, .24),
    _F("f", (12.9, 122.8), (6.6, 111.4), (-.6, .7), .3, .66, .14, -4.0, .24),
    _F("f", (-13.4, 119.6), (-9.2, 107.6), (.8, .4), .2, .50, .12, 2.6, .18),
    _F("f", (13.4, 118.4), (10.2, 104.8), (-.85, .3), .2, .48, .12, -2.6, .18),
    _F("f", (-8.6, 94.8), (-6.4, 108.6), (.95, 0), .3, .42, .10, 0, .22),
    _F("f", (5.2, 94.6), (4.0, 105.8), (.8, 0), -.3, .40, .10, 0, .20),
    _F("f", (10.6, 94.8), (9.2, 103.6), (.8, 0), -.3, .36, .10, 0, .16),
    _F("f", (-11.8, 128.4), (-8.0, 123.0), (.5, .45), .2, .32, .10, 0, .10),
    _F("f", (11.8, 128.0), (8.4, 122.4), (-.5, .45), .2, .30, .10, 0, .10),
    _F("b", (-12.6, 122.4), (-5.8, 109.4), (.75, .6), .3, .66, .14, 4.4, .24),
    _F("b", (12.6, 122.8), (7.0, 107.6), (-.75, .5), .3, .70, .14, -4.4, .24),
    _F("b", (-9.8, 94.8), (-7.6, 109.4), (.95, 0), .3, .42, .10, 0, .22),
    _F("b", (-3.0, 94.8), (-3.8, 105.6), (.8, 0), .2, .30, .10, 0, .16),
    _F("b", (6.6, 94.8), (5.0, 107.8), (.95, 0), -.3, .42, .10, 0, .22),
    _F("b", (12.0, 128.6), (8.2, 122.6), (-.5, .45), .2, .30, .10, 0, .10),
    _F("b", (-12.0, 128.4), (-8.4, 121.8), (.5, .45), .2, .30, .10, 0, .10),
]
# 背心：布硬，只有腋下和腰侧几道
STIFF = [LOOSE[i] for i in (2, 3, 4, 6, 9, 10, 11, 13)]


def sleeve_folds(st):
    if not st.sleeve:
        return []
    old = [f for f in S.FOLDS if f.at == "s"]
    top = st.end - st.roll if st.sleeve == "roll" else st.end
    if st.sleeve == "long":
        return [f for f in old if not (st.garter and 18 < f.pts[0][0] < 27.6 and max(p[0] for p in f.pts) > 23)] + (
            [_F("s", (25., a), (21. - .4 * (a % 3), a + 6), (0, 11), .2, .8, .2, 2.2, .28) for a in (30, 88, 142, 200, 262, 318)]
            + [_F("s", (26.7, a), (30.2, a - 5), (0, 11), .2, .7, .2, 2., .24) for a in (56, 118, 176, 232, 290, 344)] if st.garter else [])
    if st.sleeve == "short":
        q = lambda p0, p1, w, *a, **k: _F("s", p0, p1, w, *a, **k)
        e = st.end
        return [q((15.4, 42), (e - 2.2, 74), (.3, 11), .2, .74, .2, 4.6, .24), q((15.6, 318), (e - 2.6, 292), (.3, -10), .2, .70, .2, -4.4, .22),
                q((17., 118), (e - 1.2, 108), (.2, 9), .2, .42, .12, 0, .14, open=True), q((e, 206), (18.6, 214), (0, 10), .2, .40, .10, 0, .2),
                q((e, 28), (18.0, 20), (0, 9), .2, .5, .14, 0, .16)]
    keep = [f for f in old[:6] if max(p[0] for p in f.pts) < top - .6]
    if top > 30.5:
        keep += [f for f in old[6:12] if max(p[0] for p in f.pts) < top - .5]
    # 卷边上面挤出来的褶，长短错开
    r = min(1., (top - 16.5) / 8)
    long = (5.2, 3.0, 6.4, 3.4, 5.6, 2.8, 4.6)
    for k, a in enumerate((18, 66, 122, 170, 226, 276, 326)):
        keep.append(_F("s", (top + .5, a), (top - long[k] * r, a + (9 if k % 2 else -7)), (0, 14 if k % 2 == 0 else 11), .2 if k % 2 else -.2,
                       .92 if k % 2 == 0 else .8, .24, 3.0 if k % 2 == 0 else -2.2, .34 if k % 2 == 0 else .26))
    if top < 26:
        keep += [_F("s", (15.4, 46), (top - .8, 70), (.3, 10), .2, .7, .2, 3.4, .2), _F("s", (15.6, 314), (top - .8, 296), (.3, -9), .2, .66, .2, -3.2, .2)]
    return keep


def _vary(f, n):
    """同一副折痕变个样：对调左右；挪动只动离腰和中线远的地方，根还扎在原来的缝上。"""
    if not n or f.at == "s":
        return f
    p = np.array(f.pts, float)
    if n & 2 and f.at in "fb":
        x, z = p.T
        k = np.clip((np.abs(x) - 1.6) / 3, 0, 1) * np.clip((12.6 - np.abs(x)) / 3, 0, 1) * np.clip((z - 109) / 5, 0, 1)
        p = p + np.stack([1.5 * np.sin(.30 * (z - 109) + .5 * np.sign(x)), 2.1 * np.sin(.42 * x + 1.)], -1) * k[:, None]
    if n & 1:
        p[:, 0] *= -1
    return replace(f, pts=tuple(map(tuple, p)))


def body_folds(st):
    k = st.fold
    out = []
    if st.hem != "out":
        out += [f for f in S.FOLDS if f.at in "fbp"]
        if st.hem == "half":
            out = [f for f in out if f.at == "f" and np.mean([abs(p[0]) for p in f.pts]) < 11.3 or f.at == "p" and abs(np.mean([p[0] for p in f.pts])) < 80]
            out += [f for f in LOOSE if f.at == "b"]
    else:
        out += LOOSE if st.sleeve else STIFF
    if st.gap:                                                               # 敞开以后，跨过前襟的折影不要
        out = [f for f in out if f.at != "f" or min(abs(x) - gap_at(st, z) for x, z in f.pts) > .8]
    if st.sleeve is None and st.hem != "out":
        out = [f for f in out if f.at != "s"]
    out = [_vary(f, st.vary) for f in out]
    return [replace(f, tone=f.tone * min(1, .35 + .65 * k), to=None if f.to is None else f.to * min(1, .35 + .65 * k)) for f in out]


# ---- 衣壳 --------------------------------------------------------------------------------------------
class Shell(S.Shell):
    """三维网、纸样、权重。左右两半在后中（前襟扣着时也在前中）共用顶点；纸样从前中、肩缝剪开。"""

    def __init__(self, b, st):
        self.b, self.st, self.F = b, st, Form(b)
        self.off = Ease(b, st)
        Q, g = _half(b, self.F, st, 1, self.off)
        Q2, _ = _half(b, self.F, st, -1, self.off)
        cen = np.concatenate([g["low"][:, 0], g["FU"][:, 0], g["low"][:, -1], g["BU"][:, -1]])
        mid = np.unique(cen[np.abs(Q[cen, 0]) < 1e-6])
        other = np.setdiff1d(np.arange(len(Q)), mid)
        to = np.arange(len(Q))
        to[other] = len(Q) + np.arange(len(other))
        Q[mid] = (Q[mid] + Q2[mid]) / 2
        Q[mid, 0] = 0
        self.base = np.concatenate([Q, Q2[other] * [-1, 1, 1]])
        self.mid = mid
        self.g = {1: g, -1: {k: to[a] for k, a in g.items()}}
        self._list = {False: body_folds(st), True: sleeve_folds(st)}
        self._fold = {}
        self._cut()
        self.v = self.base + self._folds()
        self.v[mid, 0] = 0
        self.w, self.names = self._weights()

    def folds(self, sleeve=False):
        if sleeve not in self._fold:
            self._fold[sleeve] = [(d, self.poly(d.at, d.pts)) for d in self._list[sleeve]]
        return self._fold[sleeve]

    def _cut(self):
        src, f, q0, key, tags = [], [], [], {}, []

        def piece(G, U, V, tag, flip):
            I = []
            for r in zip(G, tag, U, V):
                I.append([])
                for w, t, u, v in zip(*r):
                    w, t = int(w), int(t)
                    if (w, t) not in key:
                        key[w, t] = len(src)
                        src.append(w), q0.append((u, v)), tags.append(t)
                    I[-1].append(key[w, t])
            f.extend(k[::-1] if flip else k for k in S._quads(I))
        weld, P, m = [], self.base, NF - NK
        cum = lambda G, ax: np.concatenate([np.zeros_like(np.take(G, [0], ax), float), np.cumsum(np.linalg.norm(np.diff(P[G], axis=ax), axis=-1), ax)], ax)
        front = set(self.mid.tolist())
        for sd in (1, -1):
            g = self.g[sd]
            low, FU, BU = g["low"], g["FU"], g["BU"]
            s = cum(low, 1)
            A = s[-1, -1]
            put = lambda u: (u - A) * sd                                    # 后中在 0，人物左半边在负侧（从外面看不镜像）
            v0 = cum(low, 0).mean(1)
            t = np.zeros_like(low)
            if sd < 0:
                t[:, 0] = [2 * (int(i) in front) for i in low[:, 0]]
            piece(low, put(A - (s[:, -1:] - s)), np.repeat(v0[:, None], low.shape[1], 1), t, sd < 0)
            side = A - (s[-1, -1] - s[-1, NF])
            sf = cum(FU, 1)
            t = np.zeros_like(FU)
            if sd < 0:
                t[:, 0] = [2 * (int(i) in front) for i in FU[:, 0]]
            piece(FU, put(side - (sf[:, -1:] - sf)), v0[-1] + cum(FU, 0), t, sd < 0)
            sf = cum(BU, 1)
            t = np.zeros_like(BU)
            t[NR, :m + 1] = 1
            piece(BU, put(A - (sf[:, -1:] - sf)), v0[-1] + cum(BU, 0), t, sd < 0)
            r = S._faces(low, FU, BU, g["rings"])
            weld += r if sd > 0 else [k[::-1] for k in r]
        self.weld_faces = weld
        self.src, self.f, self.at = np.array(src), f, key
        q = S.flatten(P[self.src], f, np.array(q0))
        c = self.pat(np.concatenate([self.g[1]["low"][:, -1], self.g[1]["BU"][1:NR, -1]]), at=q)
        d = c[-1] - c[0]
        a = np.arctan2(d[0], d[1])
        self.q = (q - c[0]) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])     # 后中转竖直
        self.map = {}
        X = P[self.src]
        xz, th = X[:, [0, 2]], np.degrees(self.off.angle(X))
        cen, tags = np.isin(self.src, self.mid) & (th < 90), np.array(tags)     # 前中的点左右各有一个纸样位置，不能混着插值
        for sd in (1, -1):
            on = np.where(cen, tags == (2 if sd < 0 else 0), X[:, 0] * sd > -.01)
            i = on & (th < 97)
            self.map["f", sd] = S._lookup(xz[i], self.q[i])
            if self.st.hem != "out":
                low = self.g[sd]["low"][:9]
                a = np.degrees(self.off.angle(P[low[5]]))
                self.map["p", sd] = S._lookup(np.stack(np.meshgrid(a, np.arange(9.)), -1).reshape(-1, 2), self.pat(low.ravel(), 2 if sd < 0 else 0))
        self.map["b", 1] = self.map["b", -1] = S._lookup(xz[th > 83], self.q[th > 83])
        if not self.st.sleeve:
            self.sq = self.sG = None
            return
        # 袖子
        G = np.concatenate([self.g[1]["rings"], self.g[1]["rings"][:, :1]], 1)
        k, n = G.shape
        X = P[G]
        rr = np.linalg.norm(np.diff(X, axis=1), axis=-1).sum(1).mean()
        q0 = np.stack([X[..., 0], np.repeat(np.linspace(0, rr, n)[None], k, 0)], -1)
        I = np.arange(k * n).reshape(k, n)
        self.sf = [q[::-1] for q in S._quads(I)]
        q = S.flatten(X.reshape(-1, 3), self.sf, q0.reshape(-1, 2))
        d = q[I[-1]].mean(0) - q[I[min(5, k - 2)]].mean(0)
        t = np.arctan2(d[1], d[0])
        self.sq = (q - q[0]) @ np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        self.sG = {1: G, -1: np.concatenate([self.g[-1]["rings"], self.g[-1]["rings"][:, :1]], 1)}
        al = np.arange(n) * 360 / (n - 1)
        self.map["s", 1] = self.map["s", -1] = S._lookup(np.stack([X[..., 0], np.repeat(al[None], k, 0)], -1).reshape(-1, 2), self.sq)

    def pat(self, ids, tag=0, at=None):
        """网格点 -> 纸样上的位置；tag 1 是肩缝的后片那边，2 是前中的右半边。"""
        at = self.q if at is None else at
        return at[[self.at.get((int(i), tag), self.at.get((int(i), 0), self.at.get((int(i), 1)))) for i in ids]]

    def _folds(self):
        n = S.normals(self.base, self.weld_faces)
        h, c = np.zeros(len(self.base)), np.zeros(len(self.base))
        job = [(self.src, self._bump(self.q, False))]
        if self.sG:
            job += [(self.sG[k].ravel(), self._bump(self.sq, True)) for k in (1, -1)]
        for idx, a in job:
            np.add.at(h, idx, a), np.add.at(c, idx, 1)
        x = np.abs(self.base[:, 0])
        st = self.st
        if st.sleeve == "long":
            flat = step(st.end - CUFF - .5, st.end - CUFF - 1.7, x)
            if st.garter:
                flat = flat * (1 - step(24.4, 25.2, x) * step(27.2, 26.4, x))
        elif st.sleeve == "roll":
            flat = step(st.end - st.roll + .3, st.end - st.roll - .6, x)
        else:
            flat = 1.
        if not st.sleeve:
            for g in self.g.values():
                flat = flat * np.where(np.isin(np.arange(len(x)), g["rings"][0]), 0, 1)
        for g in self.g.values():                                          # 领口、袖窿的边不起伏，领子和镶边才贴得住
            flat = flat * np.where(np.isin(np.arange(len(x)), g["FU"][NR][:NK + 1]) | np.isin(np.arange(len(x)), g["BU"][NR]), 0, 1)
        return n * (h / np.maximum(c, 1) * flat)[:, None]

    def _weights(self):
        w, names = S.skin_weights(self)
        if self.st.hem == "tuck":
            return w, names
        h = legs.hip_weights(self.base * .01)                                # 放在外面的下摆跟着大腿让开
        k = w[:, :1]
        w = np.concatenate([w, k * h["LeftUpLeg"][:, None], k * h["RightUpLeg"][:, None]], 1)
        w[:, :1] = k * h["Hips"][:, None]
        return w, names + ["LeftUpLeg", "RightUpLeg"]


# ---- 小零件 -------------------------------------------------------------------------------------------
class Bag:
    """攒零件：点、面、在哪一格、纸样坐标、权重。贴图坐标等格子排好了再换算。"""

    def __init__(self):
        self.items = []

    def add(self, v, f, cell, q, w, flip=False, thin=1.):
        v = np.asarray(v, float)
        w = np.broadcast_to(w, (len(v), np.shape(w)[-1]))
        self.items.append((v, [list(k)[::-1] if flip else list(k) for k in f], cell, np.asarray(q, float), w, np.full(len(v), thin)))

    def part(self, name, mat, names, cells, ink):
        v, f = mesh.join([(i[0], i[1]) for i in self.items])
        uv = np.concatenate([cells[i[2]].uv(i[3]) for i in self.items])
        w, t = np.concatenate([i[4] for i in self.items]), np.concatenate([i[5] for i in self.items])
        v, f, used = mesh.prune(v, f)
        uv, w, t = uv[used], w[used], t[used]
        return PT.Part(name, v * .01, f, mat, uv, .0011, ink, bones={n: w[:, k] for k, n in enumerate(names) if w[:, k].max() > .004},
                       thin=t if (t < 1).any() else None)


def limb(sh, x, sd):
    """袖子上某处的权重：上臂、小臂，袖口再加一点手。"""
    x = np.abs(np.asarray(x, float))
    w = np.zeros((len(x), len(sh.names)))
    k, e = "Left" if sd > 0 else "Right", sh.b.joints["ForeArm"][0] * 100
    h, fo = S._wrist(sh.b, x), step(e - 5, e + 5, x)
    w[:, sh.names.index(k + "Arm")] = 1 - fo
    w[:, sh.names.index(k + "ForeArm")], w[:, sh.names.index(k + "Hand")] = fo - h, h
    return w


def rims(sh):
    """没有接着别的布的边：返回 (有向边, 每个边上的点往布里去的方向, 法线)。"""
    v, E = sh.v, lint.edges(sh.weld_faces)
    rim = [k for k in E if (k[1], k[0]) not in E]
    N = S.normals(v, sh.weld_faces)
    D = np.zeros_like(v)
    for (a, b), fs in ((k, E[k]) for k in rim):
        c, t = v[sh.weld_faces[fs[0]]].mean(0), unit(v[b] - v[a])
        for i in (a, b):
            d = c - v[i]
            D[i] += d - t * (d @ t)
    return rim, unit(D - N * (D * N).sum(1, keepdims=True)), N


def lips(sh, bag):
    """所有的布边往里翻一道，看得到厚度和一截里子。"""
    st, v = sh.st, sh.v
    rim, D, N = rims(sh)
    end = {int(i) for g in sh.g.values() for i in g["rings"][-1]} if st.sleeve else set()
    tuck = {int(i) for g in sh.g.values() for i, k in zip(g["low"][0], tail_of(st, np.degrees(sh.off.angle(sh.base[g["low"][0]])))) if k < .55}
    hole = {int(i) for g in sh.g.values() for i in g["rings"][0]} if not st.sleeve else set()
    if st.sleeve in ("long", "roll"):
        rim = [k for k in rim if not (k[0] in end and k[1] in end)]
    rim = [k for k in rim if not (k[0] in tuck and k[1] in tuck)]
    ids = np.unique(np.array(rim))
    to = {int(i): k for k, i in enumerate(ids)}
    p, d, n = v[ids], D[ids], N[ids]
    t = st.thick
    deep = np.array([4.0 if int(i) in end else 1.6 if int(i) in hole else 3.4 if st.gap and v[i, 1] < 0 else 1.3 if v[i, 2] > 128 else 2.2 for i in ids])[:, None]
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree, last = BVHTree.FromPolygons(v.tolist(), sh.weld_faces), p + d * deep
    for k, q in enumerate(last):                                          # 顺着布的里侧走，布一弯，直着伸进去会从外面戳出来
        c, m_, *_ = tree.find_nearest(Vector(q))
        last[k] = np.array(c) - np.array(m_) * (t + .15)
    inn = np.array([int(i) in end for i in ids])
    if inn.any():
        last[inn] = sh.F.put(last[inn], .10, 6, (0, 1, 1))                   # 短袖里子一直收到手臂上，从袖口望进去不是空的
    rows = [p, p - d * .06 - n * t * .5, p - n * t, last]
    m = len(ids)
    f = [[to[b] + k * m, to[a] + k * m, to[a] + (k + 1) * m, to[b] + (k + 1) * m] for a, b in rim for k in range(3)]
    q = np.concatenate([np.stack([np.zeros(m), np.full(m, y)], -1) for y in (0, -.12, -.24, -3.)])
    bag.add(np.concatenate(rows), f, "lip", q, np.tile(sh.w[ids], (4, 1)))


def sheet_on(P, N, H, wrap=False):
    """贴在布上的一片：网格 (行, 列) 按 H 抬起来，面朝 N 那边。"""
    v, f = P + N * H.reshape(-1, 1), S._quads(np.arange(H.size).reshape(H.shape), wrap)
    q = np.array(f)
    n = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
    return v, f if (n * N[q[:, 0]]).sum() > 0 else [k[::-1] for k in f]


def _front(sh):
    """前身的 (x, z) -> 位置、权重。"""
    ids = np.unique(np.concatenate([np.concatenate([g["low"][:, :5].ravel(), g["FU"][:, :5].ravel()]) for g in sh.g.values()]))
    full = np.concatenate([sh.v, sh.w], 1)[ids]
    lin, near = S._lookup(full[:, [0, 2]], full), None
    return lin


def placket(sh, bag, half=None):
    """门襟：压在前中的一条布，比衣身高 2 毫米。half 是半襟的长度。"""
    st = sh.st
    g = sh.g[1]
    zs = np.concatenate([sh.v[g["low"][:, 0], 2], sh.v[g["FU"][1:, 0], 2]])
    xs = np.concatenate([sh.base[g["low"][:, 0], 0], sh.base[g["FU"][1:, 0], 0]])
    zs = zs[np.abs(xs) < 1e-6]
    if half:
        zs = np.concatenate([[zs[-1] - half, zs[-1] - half + .12], zs[zs > zs[-1] - half + .8]])
    w = 1.35 if st.cloth != "knit" else 1.7
    X, H = np.array([-w, -w + .14, 0, w - .14, w]), np.array([-.05, .17, .20, .17, -.05])
    get, rim = _front(sh), sh.v[np.concatenate([g["low"][:, 0], g["FU"][1:, 0], g["FU"][NR][1:NK + 1]])]
    i = int(np.flatnonzero(np.abs(rim[:, 0]) < 1e-6)[-1])                    # 扣着的那段到哪为止，再往上左右分开
    zs = np.append(zs[zs < rim[i, 2] - .4], rim[i, 2])
    rim = rim[i:]
    top = np.interp(np.abs(X), rim[:, 0], rim[:, 2])
    Z = np.repeat(zs[:, None], 5, 1)
    k = np.clip((zs - zs[-1] + 3.0) / 3.0, 0, 1)[:, None]                     # 顶边跟着领口剪
    Z = Z + (top - zs[-1]) * k
    G = get(np.stack([np.repeat(X[None], len(zs), 0), Z], -1).reshape(-1, 2)).reshape(len(zs), 5, -1)
    P, W = G[..., :3].copy(), G[..., 3:]
    P[..., 0] = X
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    y = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 2], axis=0), axis=-1))])
    H = np.repeat(H[None], len(zs), 0)
    if half:
        H[0] = -.05
    # 上下两头各折一道进去
    lo, hi = P[0] - N[0] * (.2 if not half else .06), P[-1] - N[-1] * .05
    P, N, W = np.concatenate([lo[None], P, hi[None]]), np.concatenate([N[:1], N, N[-1:]]), np.concatenate([W[:1], W, W[-1:]])
    H, y = np.concatenate([H[:1] * 0, H, H[:1] * 0]), np.concatenate([[-.2], y, [y[-1] + .2]])
    v, f = sheet_on(P.reshape(-1, 3), N.reshape(-1, 3), H)
    q = np.stack([np.repeat(X[None], len(y), 0), np.repeat(y[:, None], 5, 1)], -1)
    bag.add(v, f, "placket", q.reshape(-1, 2), W.reshape(-1, W.shape[-1]), thin=.55)
    ys = []
    for z in st.buttons:
        c, nn, w_ = [np.stack([np.interp(z, P[1:-1, 2, 2], a) for a in A[1:-1, 2].T]) for A in (P, N, W)]
        stud(bag, c + unit(nn) * .19, unit(nn * [0, 1, 1]), w_)
        ys.append(float(np.interp(z, P[1:-1, 2, 2], y[1:-1])))
    sh.info["buttons"], sh.info["placket"] = ys, (P[1:-1, 2, 2], y[1:-1], w)


def stud(bag, p, n, w, r=1., up=(0, 0, 1.)):
    """一颗扣子。"""
    v, f, u = S._button(8, .47)
    up = np.asarray(up, float)
    up = unit(up - n * (up @ n))
    bag.add(S._frame(p, n, up)(v * [r, r, 1]), f, "button", u, w, thin=.55)


def cuff(sh, bag, sd):
    """长袖的袖口：硬挺的一圈，外侧叠一道、钉一颗扣；罗纹袖口没有扣子。"""
    st = sh.st
    e, L = st.end, CUFF
    prof = ((-L + .05, -.30), (-L, -.12), (-L + .35, 0), (-.4, 0), (0, -.13), (-.10, -.28), (-3.2, -1.9))
    n = 14
    a = np.radians(np.linspace(236, 596, n + 1))
    G = np.zeros((len(prof), n + 1, 3))
    for i, (x, h) in enumerate(prof):
        t = x / L + 1
        cy, cz, ry, rz = S.cuff_ring(t if not st.rib else t * .55)
        rr = h + (.32 * max(t, 0) * np.exp(-((np.degrees(a) % 360 - 62) / 27) ** 2) if not st.rib else -.1)
        G[i] = np.stack([(e + x - .42 * np.sin(a) * max(t, 0)) * sd, cy - (ry + rr) * np.sin(a), cz - (rz + rr) * np.cos(a)], -1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[3], axis=0), axis=-1))])
    t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))])
    I = np.arange(G[..., 0].size).reshape(G.shape[:2])
    v = G.reshape(-1, 3)
    bag.add(v, [q[::-1] for q in S._quads(I)], "cuff", np.stack(np.meshgrid(t, s, indexing="ij"), -1).reshape(-1, 2), limb(sh, v[:, 0], sd), flip=sd < 0)
    if not st.rib:
        m = 1.35
        p = np.array([np.interp(m, np.arange(n + 1), (G[2, :, c] + G[3, :, c]) / 2) for c in range(3)])
        nn = unit(p - np.array([p[0], *S.cuff_ring(.5)[:2]]))
        stud(bag, p - nn * .02, nn, limb(sh, p[:1], sd)[0], .85, (1., 0, 0))


ROLL = ((.6, -.45), (.0, .02), (.05, .30), (.42, .36), (.46, .58), (.90, .60), (1.0, .28), (.97, -.12), (.55, -.45), (-.1, -SNUG - .12))
# 卷边的剖面：(占宽度的几成, 高出多少)。上沿是翻上去的袖口，压着一层台阶，下沿是折口


def rolled(sh, bag, sd):
    """卷起来的袖子：一圈有厚度的卷边，两层布的台阶做在形体里，内侧一直收到手臂上。"""
    st, b = sh.st, sh.b
    n, w, k = 16, st.roll, st.mess
    a = np.linspace(0, 2 * np.pi, n + 1)
    wob = lambda j, p: np.sin(j * a + p + (sd < 0) * 1.7)
    G = np.zeros((len(ROLL), n + 1, 3))
    for i, (t, h) in enumerate(ROLL):
        x = st.end - w + t * w + .22 * np.cos(a) + k * (.28 * wob(2, .6 + .5 * i) * (0 < i < 8) + .20 * wob(3, 1.9) * (1 < i < 6))
        ry, rz, cz, cy = [np.interp(x, b.arm[:, 0], b._a(b.arm[:, 0])[:, j]) for j in (1, 0, 2, 3)]
        r = SNUG * (.85 + .15 * st.slack) + h * (1 + (.22 * wob(2, 2.1) + .16 * wob(5, .4)) * k * (h > .1)) + .10 * k * wob(3, .9) * (t > 0)
        r = r + .16 * np.cos(a - np.pi).clip(0) * (h > .1)                                        # 朝外那一侧坠一点
        G[i] = np.stack([x * sd, cy - (ry + r) * np.sin(a), cz - (rz + r) * np.cos(a)], -1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[3], axis=0), axis=-1))])
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=-1).mean(1))])
    sh.info["roll"] = t
    I = np.arange(G[..., 0].size).reshape(G.shape[:2])
    v = G.reshape(-1, 3)
    bag.add(v, [q[::-1] for q in S._quads(I)], "roll", np.stack(np.meshgrid(t, s, indexing="ij"), -1).reshape(-1, 2), limb(sh, v[:, 0], sd), flip=sd < 0)


def garter(sh, bag, sd):
    """袖箍：勒在上臂的一圈皮带，外侧一枚金扣。"""
    n, x0, w = 14, 25.8, .75
    prof = ((-w, -.25), (-w, .12), (0, .20), (w, .12), (w, -.25))
    a = np.linspace(0, 2 * np.pi, n + 1)
    rz, ry, cz, cy = sh.b._a(x0)
    G = np.array([np.stack([np.full(n + 1, (x0 + x) * sd), cy - (ry + 1.08 + h) * np.sin(a), cz - (rz + 1.08 + h) * np.cos(a)], -1) for x, h in prof])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[2], axis=0), axis=-1))])
    I = np.arange(G[..., 0].size).reshape(G.shape[:2])
    v = G.reshape(-1, 3)
    q = np.stack(np.meshgrid([-1.0, -.75, 0, .75, 1.0], s, indexing="ij"), -1).reshape(-1, 2)
    bag.add(v, [k[::-1] for k in S._quads(I)], "garter", q, limb(sh, v[:, 0], sd), flip=sd < 0, thin=.7)


def pocket(sh, bag, surf, kind, sd, x, z, w, h):
    """口袋：在纸样上端正地裁，贴回布面。cargo 是鼓起来的立体袋，上面盖一片袋盖。"""
    at = "b" if kind == "tab" else "f"
    m = sh.map[at, sd]
    c = m([[x * sd, z]])[0]
    up = unit(m([[x * sd, z + 3]])[0] - m([[x * sd, z - 3]])[0])
    rt = np.array([up[1], -up[0]])

    def patch(cell, y0, y1, w, lift, tip=0., edge=.10, nx=5, ny=4):
        xs = np.concatenate([[-.5], np.linspace(-.5 + edge / w, .5 - edge / w, nx), [.5]]) * w
        t = np.linspace(0, 1, ny)
        ys = np.concatenate([[y1], y1 - edge - t * (y1 - y0 - 2 * edge), [y0]])
        k = step(.45, 1, (y1 - ys) / (y1 - y0))[:, None]
        q = np.stack([np.repeat(xs[None], len(ys), 0), ys[:, None] - k * tip * (1 - np.abs(xs) / (w / 2)).clip(0)], -1)
        H = np.zeros(q.shape[:2])
        mid = 1 - (2 * xs / w) ** 2 * .35
        H[:] = lift * mid
        H[0], H[-1], H[:, 0], H[:, -1] = -.06, -.06, -.06, -.06
        P, N, W = surf.at((c + q[..., :1] * rt + q[..., 1:] * up).reshape(-1, 2))
        v, f = sheet_on(P, N, H)
        # 右边的口袋沿自己的中线对称，袋形在贴图上左右共用
        bag.add(v, f, cell, (q * [sd if at == "f" else -sd, 1]).reshape(-1, 2), W, thin=.6)
    key = f"{kind}_{w}_{h}"
    if kind == "cargo":
        patch(key, -h / 2, h / 2, w, .62)
        fh = min(3.4, h * .42)
        patch(f"flap_{w}", h / 2 - fh + .5, h / 2 + .5, w + .5, .95, .5, .10, 5, 3)
        sh.info["patch"][f"flap_{w}"] = ("flap", w + .5, h / 2 - fh + .5, h / 2 + .5, .5)
        P, N, W = surf.at([c + up * (h / 2 - fh + 1.0)])
        stud(bag, P[0] + N[0] * .92, N[0], W[0], 1.05)
    elif kind == "tab":
        patch(key, -h / 2, h / 2, w, .26, nx=4, ny=2)
        P, N, W = surf.at([c + rt * (w / 2 - 1.1) * (1 if sd > 0 else -1)])
        stud(bag, P[0] + N[0] * .25, N[0], W[0], 1.05)
    else:
        patch(key, -h / 2, h / 2, w, .17, 1.5 if kind == "dress" else 0.)
    sh.info["patch"][key] = (kind, w, -h / 2, h / 2, 1.5 if kind == "dress" else 0.)
    sh.info["pockets"].append((kind, c, rt, up, w, h))


# ---- 领子 -------------------------------------------------------------------------------------------
# 扣到顶的翻领：后中 -> 前，领脚缝、翻折线、领面外沿；和 shirt.py 里敞开的那套按 spread 混合
SHUT = (((0, 8.3, 136.1), (3.0, 7.5, 136.5), (4.85, 4.7, 136.7), (5.0, 2.0, 136.3), (4.3, -.6, 135.5), (2.7, -2.3, 134.8), (.55, -3.0, 134.5)),
        ((0, 7.2, 139.7), (2.5, 6.4, 139.6), (4.05, 4.1, 139.2), (4.25, 1.6, 138.4), (3.6, -.6, 137.5), (2.1, -1.95, 136.9), (.42, -2.45, 136.5)),
        ((0, 10.0, 135.6), (3.5, 9.2, 135.8), (6.0, 6.6, 136.1), (6.8, 3.2, 136.0), (6.5, .0, 134.9), (5.6, -3.2, 133.2), (4.1, -6.0, 131.0)))
ROUND = ((0, 10.0, 135.6), (3.5, 9.2, 135.8), (6.0, 6.6, 136.1), (6.9, 3.0, 135.9), (6.75, -.4, 134.6), (5.9, -3.4, 132.9), (4.3, -5.2, 131.9), (2.5, -5.4, 132.1), (1.2, -4.5, 133.6), (.62, -3.2, 135.2))
CT = np.array([0, .10, .20, .30, .40, .50, .60, .70, .79, .87, .94, 1.0])


def collar(sh, bag):
    st, F = sh.st, sh.F
    k = st.spread
    mix = lambda a, c: tuple(np.asarray(a, float) * (1 - k) + np.asarray(c, float) * k)
    A, R, E = [S.spline(mix(a, c), CT) for a, c in zip(SHUT, (S.SEAM, S.ROLL, S.EDGE))]
    if st.collar == "round":
        E = S.spline(ROUND, CT)
        E[:, 0] += k * 2.0 * step(.5, 1, CT)
    if st.collar == "camp":                                                # 古巴领：没有领脚，矮矮地趴在肩上
        R = R + np.array([[.45, 0, -1.25]]) + np.outer(step(.5, 1, CT), [.5, -.7, -.9]) + np.outer(1 - .4 * step(.6, 1, CT), [0, 0, .15])
        wide = unit(np.c_[R[:, 0], R[:, 1] - sh.b._n(137.)[2], np.zeros(len(R))]) * .55       # 绕开里面 T 恤的罗纹领
        R, A = R + wide, A + .6 * wide
        E = E + wide + np.outer(step(.3, 1, CT), [1.1, -.2, -.4])
    if st.collar == "polo":
        R = R - [0, 0, .45]
        E = E + (R - E) * .24
    off = .30 + st.loose
    A = F.put(A, off, 4)
    E = F.put(E, 1.05 + st.loose + st.lift + .16 * step(.8, 1, CT), 4)
    nk = np.array([0, sh.b._n(137.)[2]])
    out = unit(np.c_[R[:, :2] - nk, np.zeros(len(R))])
    up, r = np.array([0, 0, 1.]), .27
    c = (1 - .88 * step(.74, 1, CT))[:, None]
    J = [R + (A - up * .5 - R) * c, R - (up * .32 + out * r) * (.35 + .65 * c), R, R - up * .30 + out * r]
    p4 = J[-1]
    t = unit(np.gradient(R, axis=0) + np.gradient(E, axis=0))
    nl = unit(np.cross(E - p4, t))
    nl *= np.sign((nl * (out + up)).sum(1, keepdims=True))
    m = (p4 + E) / 2 + nl * (.62 + .5 * st.lift - .22 * step(.5, 1, CT))[:, None]
    for f in (.45, .85, 1.0):
        J.append((1 - f) ** 2 * p4 + 2 * f * (1 - f) * m + f * f * E)
    H = np.stack(J, 1)
    G = np.concatenate([H[:0:-1] * [-1, 1, 1], H])
    y = -np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=1), axis=-1).mean(0))])
    x = CT * (arclen(R)[-1] * .4 + arclen(E)[-1] * .6)
    x = np.concatenate([x[:0:-1], x])
    uv = np.stack(np.broadcast_arrays(x[:, None], y[None]), -1)
    j = np.arange(H.shape[1])
    th = np.where(j < 2, .28 * (1 - .56 * step(.74, 1, CT))[:, None], .28)
    v, f, u, back = S.sheet(G, np.concatenate([th[:0:-1], th]), uv, borders=(1, 1, 0, 1))
    seam = np.concatenate([A[:0:-1] * [-1, 1, 1], A])
    ws, wn = S._nearest_weights(sh, seam), S._nearest_weights(sh, v)
    i = np.argmin(((v[:, None] - G[None, :, 2]) ** 2).sum(-1), 1)
    k = step(.35, 1.0, (-u[:, 1] + y[3]) / (y[3] - y[-1]))[:, None]
    w = ws[i] * (1 - k) + wn * k
    q = np.array(f, dtype=object)
    inn = np.array([back[list(a)].mean() > .5 for a in f])
    bag.add(v, [a for a, b in zip(f, inn) if not b], "collar", u, w)
    bag.add(v, [a for a, b in zip(f, inn) if b], "collar_in", u, w)
    sh.info["cloth_collar"] = u, v, [a for a, b in zip(f, inn) if not b]
    sh.info["roll_y"] = y[2]


def lapel(sh, bag):
    """敞着穿的古巴领，领子下面的前襟顺势翻出来一条，越往下越窄。"""
    st = sh.st
    z = np.linspace(133.0, 121.0, 6)
    w = np.array([2.6, 3.4, 3.3, 2.5, 1.4, .25])
    get = _front(sh)
    for sd in (1, -1):
        g = gap_at(st, z)
        T = np.array([0, .06, .5, .94, 1.])
        X = (g[:, None] - .10 + w[:, None] * T) * sd
        P = get(np.stack([X, np.repeat(z[:, None], 5, 1)], -1).reshape(-1, 2))
        P, W = P[:, :3].reshape(6, 5, 3), P[:, 3:]
        N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))) * -sd
        N *= np.sign(-N[..., 1:2])
        H = np.repeat(np.array([[-.22, .26, .52, .46, .04]]), 6, 0) * np.array([.6, 1, 1, 1, .8, .3])[:, None]
        v, f = sheet_on(P.reshape(-1, 3), N.reshape(-1, 3), H)
        u = np.stack([np.repeat(T[None], 6, 0) * 3, np.repeat(z[:, None] - 121, 5, 1)], -1)
        bag.add(v, f, "lapel", u.reshape(-1, 2), W)


def strip(sh, bag, high, lean=0., th=.26):
    """领口上接的一圈：T 恤的罗纹、立领、背心的镶边。顺着领口的边立起来。"""
    st = sh.st
    L = [sh.g[1]["FU"][NR][:NK + 1], sh.g[1]["BU"][NR][NF - NK:][1:], sh.g[-1]["BU"][NR][NF - NK:][::-1][1:], sh.g[-1]["FU"][NR][:NK + 1][::-1][1:]]
    ids = np.concatenate(L)
    shut = ids[0] == ids[-1]
    ids = ids[:-1] if shut else ids
    p, w = sh.v[ids], sh.w[ids]
    n = len(ids)
    _, D, N = rims(sh)
    up, N, a = -D[ids], N[ids], np.linspace(0, 1, 4)[1:]
    for _ in range(2):                                                    # 肩颈点前后两片方向不一样，抹匀才没有折角
        up = unit(np.roll(up, 1, 0) + 2 * up + np.roll(up, -1, 0)) if shut else up
    nk = np.array([0, sh.b._n(137.)[2], 0])
    rows = [p - up * .55 - N * .04, p - up * .50 + N * .17]
    for s in a:                                                           # 立起来的部分离脖子保持一点距离
        q = p + unit(up * (1 - lean) + np.array([0, 0, 1.]) * lean) * high * s
        q = sh.F.put(q, .42 + .55 * (1 - s) * min(1, high / 3), 5, (1, 1, 0))
        rows.append(q)
    out = unit((rows[-1] - nk) * [1, 1, 0])
    top = rows[-1]
    rows += [top - out * th, rows[-2] - out * (th + .05) if high > 1 else top - out * th - [0, 0, 1.]]
    G = np.stack(rows)
    if shut:
        G, w = np.concatenate([G, G[:, :1]], 1), np.concatenate([w, w[:1]])
    m = G.shape[1]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[2], axis=0), axis=-1))])
    c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=-1).mean(1))])
    I = np.arange(len(rows) * m).reshape(len(rows), m)
    v = G.reshape(-1, 3)
    f = S._quads(I)
    if (np.cross(v[f[2 * (m - 1)][1]] - v[f[2 * (m - 1)][0]], v[f[2 * (m - 1)][2]] - v[f[2 * (m - 1)][0]]) @ [0, -1, 0]) < 0:
        f = [q[::-1] for q in f]
    bag.add(v, f, "strip", np.stack([np.repeat(s[None], len(rows), 0), np.repeat(c[:, None], m, 1)], -1).reshape(-1, 2), np.tile(w, (len(rows), 1)))
    sh.info["strip"] = c


# ---- 一件衣服 -----------------------------------------------------------------------------------------
class Pack:
    """贴图排版：每格先报自己的大小和精细程度，再从高到矮一排排放；放不下就一起缩一点。"""

    def __init__(self, want):
        k = 1.
        while True:
            self.cells = self._try(want, k)
            if self.cells:
                return
            k *= .96

    @staticmethod
    def _try(want, k):
        out, pad = {}, 5
        size = {n: S.Cell(0, 0, s * k, q, SIZE) for n, (q, s) in want.items()}
        for c in size.values():
            c.h += c.h % 2
        rows = []                                                          # [y, 高, 已用到的 x, 剩余的小格子]
        y = pad
        for n in sorted(size, key=lambda n: -size[n].h):
            c = size[n]
            if c.w > SIZE - 2 * pad:
                return None
            for r in rows:
                spot = next((s for s in r[3] if s[2] >= c.w and s[3] >= c.h), None)
                if spot:
                    r[3].remove(spot)
                    c.x, c.y = spot[0], spot[1]
                    r[3] += [(spot[0] + c.w + pad, spot[1], spot[2] - c.w - pad, c.h), (spot[0], spot[1] + c.h + pad, spot[2], spot[3] - c.h - pad)]
                    break
                if r[2] + c.w <= SIZE - pad and c.h <= r[1]:
                    c.x, c.y = r[2], r[0]
                    r[2] += c.w + pad
                    if r[1] - c.h - pad > 12:
                        r[3].append((c.x, c.y + c.h + pad, c.w, r[1] - c.h - pad))
                    break
            else:
                if y + c.h > SIZE - pad:
                    return None
                c.x, c.y = pad, y
                rows.append([y, c.h, pad + c.w + pad, []])
                y += c.h + pad
            out[n] = c
        return out


FINE = dict(lip=8, button=30, collar=17, collar_in=8, placket=13, cuff=12, roll=12, strip=13, garter=16, lapel=12)      # 每厘米几个像素；衣身、袖子占剩下的


class Garment:
    def __init__(self, b, st, name):
        self.st, self.name = st, name
        sh = self.sh = Shell(b, st)
        sh.info = dict(patch={}, pockets=[], buttons=[])
        g, k = Bag(), Bag()
        g.add(sh.v[sh.src], sh.f, "body", sh.q, sh.w[sh.src])
        if st.sleeve:
            for sd in (1, -1):
                i = sh.sG[sd].ravel()
                g.add(sh.v[i], sh.sf, "sleeve", sh.sq, sh.w[i], flip=sd < 0)
                if st.sleeve == "long":
                    cuff(sh, g, sd)
                elif st.sleeve == "roll":
                    rolled(sh, g, sd)
                if st.garter:
                    garter(sh, g, sd)
        lips(sh, g)
        if st.front in ("placket", "half"):
            placket(sh, g, 9.5 if st.front == "half" else None)
        surf = S.Surf(sh.q, sh.f, sh.v[sh.src], sh.w[sh.src])
        if st.gap and st.front == "open":                                  # 敞着穿的：扣子钉在她的右襟上
            for z in st.buttons:
                q = sh.map["f", -1]([[-float(gap_at(st, z)) - 1.2, z]])
                p, n, w = surf.at(q)
                stud(g, p[0] - n[0] * .02, n[0], w[0])
        for p in st.pockets:
            pocket(sh, g, surf, *p)
        if st.collar in ("point", "round", "polo", "camp"):
            collar(sh, k)
            if st.collar == "camp":
                lapel(sh, g)                                               # 归到衣身里：单独成件会被当成让衣身盖住了，装配时剪掉
        elif st.collar:
            strip(sh, g if st.collar == "trim" else k, *{"rib": (1.5, 0.), "band": (3.3, .55), "trim": (.9, .2)}[st.collar])
        want = {}
        for it in g.items + k.items:
            q = np.unique(np.concatenate(it[1]))
            want.setdefault(it[2], []).append(it[3][q])
        want = {n: (np.concatenate(q), FINE.get(n, 13 if n in sh.info["patch"] else 11.)) for n, q in want.items()}
        self.cells = Pack(want).cells
        self.ink = st.ink or ink_of(st.main)
        self.parts = [g.part(name, name, sh.names, self.cells, self.ink)]
        if k.items:
            self.parts.append(k.part(name + "_collar", name, sh.names, self.cells, self.ink))


# ---- 颜色 -------------------------------------------------------------------------------------------
_hex = lambda c: "#%02X%02X%02X" % tuple(int(round(float(np.clip(x, 0, 1)) * 255)) for x in c)
_lum = lambda h: float(S.rgb(h) @ [.3, .59, .11])


def shade_of(main):
    """背光颜色对本色的倍率，偏冷偏紫；深色的布要压得更重才看得出两层。"""
    k = _lum(main)
    return "#D0D1E6" if k > .86 else "#C6C0DA" if k > .55 else "#B8B0CC" if k > .28 else "#A9A2C4"


def ink_of(main):
    c = S.rgb(main)
    return _hex(S.rgb("#57536F") * .25 + c * .33) if _lum(main) < .8 else "#57536F"


# ---- 贴图 -------------------------------------------------------------------------------------------
class Canvas(S.Canvas):
    """1024 的贴图一厘米只有十来个像素：线和针脚要比母版画得粗、画得疏，缩小以后才留得住。"""

    def sew(self, p, a=.9, w=.095):
        self.line([p], SOFT, .24, .7, .04)
        self.line(S.dashes(p, .42, .24), "#A9ADC8", w, a)

    def fold(self, p, tone, to=None, line=0., soft=.10, color=DEEP, ink=LINE, open=False):
        p = p if len(p) > 30 else S.rounded(p)
        if line:                                                           # 描线太短时折线只剩一两个点，量不出距离
            q = p if line > 0 else np.concatenate([p[:1], p[:0:-1]])
            line = np.sign(line) * max(abs(line), arclen(q[:9])[-1])
        super().fold(p, tone, to, line, soft, color, ink, open)

    def seam(self, p, a=.8, w=.10, lit=.14):
        if lit:
            self.line([offset(p, lit)], HI, .10, .8)
        self.line([p], LINE, w, a)


def grain(c, st, along_v=True):
    """布纹：平涂里只露一点点纹理，不能成噪点。"""
    if st.cloth == "knit":
        c.a *= (1 - .045 * (np.cos(2 * np.pi * c.U / .62) > .55))[..., None]
    elif st.cloth == "canvas":
        c.weave(.012, .26)
    elif st.cloth == "linen":                                              # 亚麻：疏疏的几根粗纱
        r = np.random.default_rng(5)
        for _ in range(int(np.ptp(c.U) * np.ptp(c.V) / 26)):
            x, y, l = r.uniform(c.U.min(), c.U.max()), r.uniform(c.V.min(), c.V.max()), r.uniform(1.2, 3.2)
            d = np.array([[0, 0], [l, 0]] if r.random() < .5 else [[0, 0], [0, l]])
            c.line([np.array([x, y]) + d], SOFT, .07, .8)
        c.weave(.010, .22)
    else:
        c.weave(.006, .2)


def ribs(c, axis, m, step_=.42, a=.55):
    """罗纹：沿 axis 方向一条条的凹线，m 是遮罩。"""
    k = np.cos(2 * np.pi * (c.U if axis == 0 else c.V) / step_)
    c.lay(FOLD, a * m * (k < -.25))


def tint(c, color, m=None):
    k = S.rgb(color)
    c.a *= 1 + (k - 1) * (np.ones(c.U.shape) if m is None else m)[..., None]


def _paint_body(gm):
    sh, st = gm.sh, gm.st
    c = Canvas(gm.cells["body"], BASE)
    v = sh.base[sh.src]
    # 前后中缝两边的点分开取，才不会串
    deg, x, z = c.field(sh.q, np.stack([np.degrees(sh.off.angle(v)), np.abs(v[:, 0]), v[:, 2]], -1))
    F = lambda at, pts, *a, **k: c.fold(sh.poly(at, pts), *a, **k)
    low = 104 if st.hem == "tuck" else st.hem_z
    c.lay(SOFT, .55 * (1 - step(low, low + 18, z)) + .35 * np.exp(-((deg - 92) / 22) ** 2) * (1 - step(118, 130, z)))
    tree = [p for p in gm.parts if p.name.endswith("_collar")]
    if tree and st.collar not in ("rib", "trim"):
        cast, ao = c.cast((sh.q, v, sh.f), S._tree(tree), lambda p: (p[..., 2] > 122) & (p[..., 1] < 9), g=.32)
        c.lay(FOLD, .85 * step(.30, .70, cast) + .35 * ao)
        c.lay(DEEP, .45 * ao)
    left = c.U < 0
    out = tail_of(st, deg)
    if st.hem != "out":                                                   # 鼓包底下往里收的斜面，贴着裤腰的一线最深
        zc = np.where(left, *[PchipInterpolator(*np.array(S.PUFF[k], float).T[:2])(deg) for k in (1, -1)])
        c.lay(FOLD, .55 * (1 - step(-1.5, -.2, z - zc)) * (1 - out))
    c.folds(sh.folds())
    if st.hem != "out":
        c.lay(DEEP, .9 * (1 - step(105.25, 105.75, z)) * (1 - out))
    m = NF - NK
    B_ = lambda pts: sh.line("b", pts, 40)
    for sd in (1, -1):
        G, sg = sh.g[sd], sd
        J = len(G["low"]) - 1
        hf = sh.pat([G["low"][J][NF], *G["FU"][1:NR + 1, NF]])
        hb = np.concatenate([sh.pat([G["low"][J][NF], *G["BU"][1:NR, 0]]), sh.pat([G["BU"][NR][0]], 1)])
        for p, w in ((hf, sg), (hb, -sg)):
            p = along(p, np.linspace(0, 1, 60))
            if st.sleeve is None:                                          # 背心袖窿：包一道边
                if st.cloth == "knit":
                    c.line([offset(p, w * .9)], SOFT, 1.7, .9, .05)
                    c.line([offset(p, w * 1.75)], LINE, .12, .55)
                else:
                    c.sew(offset(p, w * .45), .7)
                    c.line([offset(p, w * .95)], FOLD, .22, .5, .08)
                continue
            if "sleeve" in st.accent_on:
                continue
            c.line([p], FOLD, .34, .45, .10)
            c.line([p], LINE, .11, .8)
            c.sew(offset(p, w * .48), .5)
        if "sleeve" not in st.accent_on:                                   # 肩缝；有过肩时缝在前面一点
            for p, w in ((sh.pat(G["FU"][NR][NK:]), -sg), (sh.pat(G["BU"][NR][:m + 1], 1), -sg)):
                c.line([p], LINE, .11, .7)
                c.sew(offset(p, w * .42), .5)
        c.seam(along(sh.pat(G["low"][0 if st.hem == "out" else 4:, NF]), np.linspace(0, 1, 40)), .5, .10, 0)
        tag = 2 if sd < 0 else 0
        neck = sh.pat(G["FU"][NR][:NK + 1], tag)
        c.line([sh.pat(G["BU"][NR][m:], 1)], FOLD, 1.5, .8, .25)           # 后领口一道深影，领子压在上面
        edge = neck
        if st.gap:
            col = np.concatenate([G["low"][:, 0], G["FU"][1:, 0]])
            col = col[np.abs(sh.base[col, 0]) > 1e-6]
            edge = np.concatenate([sh.pat(col, tag)[:-1], neck])
        edge = along(edge, np.linspace(0, 1, 90))
        if st.cloth == "knit":                                            # 前襟、领口的罗纹边
            c.line([offset(edge, -sg * 1.1)], SOFT, 2.2, .9, .05)
            c.line([offset(edge, -sg * 2.25)], LINE, .13, .6)
        elif st.gap:
            c.line([offset(edge, -sg * 2.9)], FOLD, .30, .55, .08)
            c.sew(offset(edge, -sg * 2.7), .8)
            c.sew(offset(edge, -sg * .42), .8)
        elif st.neck == "shirt":
            c.sew(offset(edge, -sg * .42), .7)
            c.line([offset(edge, -sg * 1.9)], SOFT, 1.3, .8, .22)
        elif st.collar == "rib":
            c.line([edge], FOLD, .7, .6, .10)
            c.sew(offset(edge, -sg * .95), .6)
        if "edge" in st.accent_on:
            q = np.array([offset(edge, 0), offset(edge, -sg * .55)])
            b, k = c.mask([np.concatenate([q[0], q[1][::-1]])], .02)
            c.a[b] *= 1 + (S.rgb(st.accent) - 1) * k[..., None]
        # 腋窝
        hole = np.concatenate([hb[1:4][::-1], hf[:4]])
        d = np.full(c.U.shape, 9., np.float32)
        b = c.box(hole, 2.4)
        d[b] = S.near(np.stack([c.U[b].ravel(), c.V[b].ravel()], -1), hole).reshape(d[b].shape)
        c.lay(DEEP, .55 * step(1.3, .1, d))
        if st.sleeve:
            c.line([along(hb[1:6], np.linspace(0, 1, 40))], DEEP, 1.1, .7, .14)
        if st.hem != "tuck":                                              # 下摆的明线
            for i in (0,):
                p = sh.pat(G["low"][0], tag)
                k = tail_of(st, np.degrees(sh.off.angle(sh.base[G["low"][0]]))) > .5
                p = along(p[k], np.linspace(0, 1, 80))
                w = 4.2 if st.cloth == "knit" else 1.5 if st.cloth != "jersey" else 1.9
                if st.cloth == "knit":
                    b, e = c.mask([np.concatenate([offset(p, -sg * .4), offset(p, sg * w)[::-1]])], .02)
                    k = np.cos(2 * np.pi * c.U[b] / .62)
                    c.lay(FOLD, .55 * e * (k < -.1), b)
                    c.line([offset(p, sg * w)], LINE, .13, .6)
                else:
                    c.line([offset(p, sg * w)], FOLD, .26, .55, .07)
                    c.sew(offset(p, sg * (w - .14)), .85)
    if st.yoke and st.sleeve or st.cloth == "canvas":                     # 过肩的横缝，后中一道长褶
        zy = 128.8 if st.cloth != "canvas" else 128.0
        X = 12.4 + st.drop
        yoke = np.concatenate([B_(((X, zy + .1), (6.4, zy + .05), (.02, zy - .1)))[:-1], B_(((-.02, zy - .1), (-6.4, zy + .05), (-X, zy + .1)))])
        c.line([offset(yoke, -.30)], FOLD, .55, .5, .10)
        c.seam(yoke, .9, .11)
        c.sew(offset(yoke, .46), .6)
        bot = 103 if st.hem == "tuck" else st.hem_z - st.tail
        if st.pleat == "box":
            for s in (1, -1):
                a = B_(((.95 * s, zy - .2), (.9 * s, 118), (.8 * s, bot)))
                c.shape([np.concatenate([a, (a + np.linspace(.5, .1, 40)[:, None] * [s, 0])[::-1]])], DEEP, .45, .06)
                c.line([a], LINE, np.linspace(.12, .03, 40), .85)
        elif st.pleat == "side":
            for s in (1, -1):
                a = B_(((7.2 * s, zy - .2), (7.0 * s, 121), (6.5 * s, 111)))
                c.shape([np.concatenate([a, (a + np.linspace(.6, 0, 40)[:, None] * [s, 0])[::-1]])], DEEP, .45, .06)
                c.line([a], LINE, np.linspace(.12, .01, 40), .85)
        elif st.pleat == "panel":                                          # 背心后片：两条竖缝分成三块
            for s in (1, -1):
                a = B_(((8.6 * s, zy - .2), (7.4 * s, 116), (7.0 * s, bot)))
                c.seam(a, .75, .10)
                c.sew(offset(a, .4), .5)
    if st.cloth == "canvas":                                              # 前片肩上的一道横缝
        for s in (1, -1):
            a = sh.line("f", ((11.2 * s, 129.6), (8.5 * s, 129.5), ((gap_at(st, 129.4) + .3) * s, 129.3)), 30)
            c.seam(a, .7, .10)
            c.sew(offset(a, .4 * s), .5)
    if st.front in ("placket", "half"):                                   # 门襟在衣身上压出来的影
        w0 = sh.info["placket"][2]
        zl = sh.info["placket"][0][0] - .2
        for sd, w, k in ((1, .46, .75), (-1, .30, .45)):
            zt = sh.info["placket"][0][-1] + (1.0 if not st.gap else .6)
            p = sh.line("f", ((w0 * sd, zt), (w0 * sd, (zt + zl) / 2), (w0 * sd, zl)), 50)
            c.line([p], FOLD, w, k, .06)
            c.line([p], LINE, .13, .75 * k)
        if st.front == "placket" and st.cloth not in ("knit", "canvas"):
            for x0, y, w in ((-1.4, 116.3, -2.9), (1.4, 107.6 if st.hem == "tuck" else 109, 2.6), (1.4, 121.1, 2.4)):
                F("f", drop((x0, y), (x0 + w, y - .35), (0, .26)), .55, .10, 1.6)
    if st.collar == "camp":                                               # 翻出来的前襟压在衣身上的边
        for s in (1, -1):
            zz = np.linspace(133., 121., 7)
            a = sh.line("f", np.stack([(gap_at(st, zz) + np.array([2.6, 3.3, 3.4, 3.1, 2.4, 1.5, .2]) - .08) * s, zz], -1), 30)
            c.line([a], DEEP, .45, .8, .06)
            c.line([a], LINE, .14, .8)
    for kind, p, rt, up, w, h in sh.info["pockets"]:                      # 口袋落在衣身上的影
        t = 1.5 if kind == "dress" else 0
        q = np.array([(-w / 2, h / 2), (-w / 2, -h / 2), (0, -h / 2 - t), (w / 2, -h / 2), (w / 2, h / 2)])
        d = .34 if kind == "cargo" else .16
        c.shape([p + (q + [-d * .4, -d])[:, :1] * rt + (q + [-d * .4, -d])[:, 1:] * up], DEEP, .65, .07)
    for x0, zz, w in st.zips:                                             # 拉链口：一条深缝、两排牙、一个拉头
        for s in (1, -1):
            a = sh.line("f", (((x0 - w / 2) * s, zz), ((x0 + w / 2) * s, zz)), 20)
            c.line([a], FOLD, .9, .7, .03)
            c.line([a], "#4A4658", .30, .95)
            c.line(S.dashes(a, .12, .14), "#D8D6E4", .16, .9)
            c.shape([a[1] + np.array([(-.2, .1), (.2, .1), (.16, -.9), (-.16, -.9)])], "#5A5668", .95)
    grain(c, st)
    if "sleeve" in st.accent_on:                                          # 插肩：领口斜着到腋下，靠袖子那边是拼色
        front = RAGLAN[0](z.clip(117.5, 137.5))
        back_ = RAGLAN[1](z.clip(117.5, 138))
        d = x - np.where(deg < 90, front, back_)
        gy, gx = np.gradient(d)
        w = np.maximum(np.hypot(gx, gy), 1e-4)
        k = np.clip(d / w + .5, 0, 1)
        c.lay(FOLD, .55 * np.exp(-(d / .22) ** 2))
        tint(c, st.accent, k)
        c.lay(S.mix(st.accent, "#3A3A66", .45), .8 * np.exp(-(d / .07) ** 2))
    return c


def _paint_sleeve(gm):
    sh, st = gm.sh, gm.st
    c = Canvas(gm.cells["sleeve"], BASE)
    P, n = sh.base[sh.sG[1]], 2 * NR
    ang = np.repeat(np.arange(n + 1)[None] * 360 / n, len(P), 0)
    x, a = c.field(sh.sq, np.stack([P[..., 0].ravel(), ang.ravel()], -1))
    end = P[-1, :, 0].mean()
    c.lay(SOFT, .45 * step(end - 14, end, x) + .75 * np.cos(np.radians(a)).clip(0) ** 1.5 * step(14, 20, x))
    c.folds(sh.folds(True))
    if st.sleeve != "short":
        c.lay(DEEP, .75 * step(end - 1.7, end - .9, x))                     # 收进袖口的地方
    c.lay(DEEP, .60 * step(17.2, 14.8, x) * step(70, 30, np.minimum(a, 360 - a)))
    I = np.arange(P[..., 0].size).reshape(P.shape[:2])
    cap = along(sh.sq[I[0]], np.linspace(0, 1, 100))
    if "sleeve" not in st.accent_on:
        c.line([cap], FOLD, .55, .5, .12)
        c.line([cap], LINE, .11, .8)
    c.line([along(sh.sq[I[0, 11:]], np.linspace(0, 1, 40))], DEEP, .8, .65, .14)
    for j, w in ((0, 1), (-1, -1)):
        c.line([sh.sq[I[:, j]]], LINE, .13, .7)
    s = sh.map["s", 1]
    if st.sleeve == "short":                                              # 袖口的明线，或罗纹边
        p = along(sh.sq[I[-1]], np.linspace(0, 1, 80))
        d = np.sign((sh.sq[I[-2]].mean(0) - sh.sq[I[-1]].mean(0)) @ (offset(p, 1.) - p).mean(0))
        w = 1.9 if st.rib else 1.7
        c.line([offset(p, d * w)], FOLD, .26, .6, .07)
        if st.rib:
            b, e = c.mask([np.concatenate([offset(p, -d * .4), offset(p, d * w)[::-1]])], .02)
            k = np.cos(2 * np.pi * c.V[b] / .42)
            c.lay(FOLD, .5 * e * (k < -.25), b)
            c.line([offset(p, d * w)], LINE, .11, .7)
            if "cuff" in st.accent_on:
                c.a[b] *= 1 + (S.rgb(st.accent) - 1) * e[..., None]
        else:
            c.sew(offset(p, d * (w - .15)), .85)
    elif st.sleeve == "long" and not st.rib:                               # 袖衩
        for da, w in ((0, .11), (11, .08)):
            c.seam(along(s([(51.0, 246 + da), (47, 246 + da), (43.6, 246 + da)]), np.linspace(0, 1, 30)), .75, w)
        c.seam(s([(43.6, 246), (43.1, 251.5), (43.6, 257)]), .75, .08, 0)
    if st.garter:
        c.lay(DEEP, .8 * np.maximum(step(23.6, 24.8, x) * step(26.0, 25.2, x), step(28.2, 27.0, x) * step(25.6, 26.4, x)))
    grain(c, st)
    if "sleeve" in st.accent_on:
        tint(c, st.accent)
    return c


def _paint_cuff(gm):
    st = gm.st
    c = Canvas(gm.cells["cuff"], BASE)
    U, V, L, t0 = c.U, c.V, CUFF, .20
    c.lay(SOFT, .6 * step(t0 + 1.5, t0, U) + .35 * step(t0 + L - 2.2, t0 + L, U))
    y = np.linspace(V.min(), V.max(), 90)
    if st.rib:
        ribs(c, 1, U < t0 + L, .52)
    else:
        for x in (t0 + .5, t0 + L - .5):
            c.sew(np.stack([np.full(90, x), y], -1), .85)
        w = V.max() * .985
        c.line([np.array([(t0, 1.1), (t0 + L, 1.1)])], FOLD, .5, .6, .08)     # 叠过来的一道边
        c.seam(np.array([(t0, .95), (t0 + L, .95)]), .85, .10, -.12)
    c.lay(DEEP, .85 * step(t0 + L + .15, t0 + L + .4, U))
    c.lay(LINE, .55 * step(t0 + L + 1.2, t0 + L + 2.4, U))
    c.weave(.006, .2)
    if {"cuff", "sleeve"} & set(st.accent_on):
        tint(c, st.accent)
    return c


def _paint_roll(gm):
    c = Canvas(gm.cells["roll"], BASE)
    t = gm.sh.info["roll"]
    U, V = c.U, c.V
    c.lay(HI, .9 * step(t[4] - .1, t[4] + .4, U) * step(t[5], t[5] - .8, U))
    c.lay(FOLD, .75 * step(t[3] - .9, t[3] - .1, U) * (U < t[3] + .1))         # 上面那层台阶压出来的影
    y = np.linspace(V.min(), V.max(), 100)
    c.line([np.stack([np.full(100, t[4]), y], -1)], LINE, .11, .75)
    c.sew(np.stack([np.full(100, t[2] + .45), y], -1), .75)
    c.line([np.stack([np.full(100, t[5] - .05), y], -1)], SOFT, .5, .8, .10)
    k = gm.st.mess
    r = np.random.default_rng(7)
    for j in range(9):                                                    # 卷的时候拧出来的斜纹
        y0, w = (j + .5) / 9 * V.max(), r.uniform(.8, 1.6)
        d = r.uniform(.6, 1.8) * (1 if j % 3 else -1)
        c.fold(drop((t[5 if j % 2 else 4], y0), (t[4 if j % 2 else 5] + (.5 if not j % 2 else -.2), y0 + d), (0, .20 + .16 * k)), .30 + .30 * k, .10, 1.2, soft=.08)
        if k > .3:
            c.fold(drop((t[3], y0 + 1.4), (t[2] + .3, y0 + 1.4 - d * .6), (0, .22)), .45, .12, .8, soft=.08)
    c.lay(FOLD, .8 * step(t[6] - .1, t[6] + .2, U))
    c.lay(DEEP, .9 * step(t[6] + .2, t[7], U))
    c.lay(LINE, .6 * step(t[8], t[9], U))
    c.weave(.006, .2)
    if "cuff" in gm.st.accent_on:
        tint(c, gm.st.accent)
    return c


def _paint_placket(gm):
    st, sh = gm.st, gm.sh
    c = Canvas(gm.cells["placket"], "#FAFAFD")
    zs, ys, w = sh.info["placket"]
    top = ys[-1]
    c.lay(SOFT, .7 * step(top * .45, 0, c.V) + .5 * step(.35, 1.2, c.U))
    y = np.linspace(.1, top, 160)
    if st.cloth == "knit":
        ribs(c, 1, 1., .62, .45)
    else:
        for x in (-w + .40, w - .40):
            c.sew(np.stack([np.full(160, x), y], -1), .75)
        if st.hem == "tuck":
            Y = lambda z: np.interp(z, zs, ys)
            for z0, z1, k, t in ((118.4, 120.3, 1.1, .20), (113.0, 116.0, .7, .22), (108.6, 110.2, .7, .42), (105.4, 106.9, .2, .85)):
                c.fold(np.array([(-1.0, Y(z0)), (1.0, Y(z0 + k)), (1.0, Y(z1 + k * .6)), (0, Y(z1 + k * .1)), (-1.0, Y(z1))]), t, soft=.10)
    if st.front == "half":
        c.sew(np.stack([np.linspace(-w + .4, w - .4, 20), np.full(20, .55)], -1), .8)
    c.lay(FOLD, .8 * step(w - .22, w - .08, abs(c.U)))
    c.lay(FOLD, .55 * step(top - 1.4, top - .2, c.V) * (st.spread < .6))
    a = np.linspace(0, 2 * np.pi, 25)
    for b in sh.info["buttons"]:
        c.line([np.array([(0, b - .72), (0, b + .72)])], LINE, .10, .5)
        c.shape([np.stack([.54 * np.cos(a) - .07, b + .54 * np.sin(a) - .16], -1)], DEEP, .75, .04)
    grain(c, st)
    return c


def _paint_patch(gm, key):
    kind, w, y0, y1, tip = gm.sh.info["patch"][key]
    st = gm.st
    c = Canvas(gm.cells[key], "#FAFAFD")
    c.lay(SOFT, .6 * step(y0 + (y1 - y0) * .5, y0, c.V))
    line = lambda a, b, k=24: np.linspace(a, b, k)
    e = .30
    pts = [(-w / 2 + e, y1), (-w / 2 + e, y0 + e), (0, y0 + e - tip * .96), (w / 2 - e, y0 + e), (w / 2 - e, y1)]
    rim = [(-w / 2, y1), (-w / 2, y0), (0, y0 - tip), (w / 2, y0), (w / 2, y1)]
    c.line([line(rim[k], rim[k + 1]) for k in range(4)], FOLD, .26, .9, .04)
    for k in range(4):
        c.sew(line(pts[k], pts[k + 1]), .85)
    if kind in ("dress", "square"):                                       # 袋口的宽边
        c.line([line((-w / 2, y1 - 1.9), (w / 2, y1 - 1.9))], FOLD, .34, .6, .08)
        c.seam(line((-w / 2, y1 - 1.8), (w / 2, y1 - 1.8)), .7)
        c.sew(line((-w / 2 + .2, y1 - 1.5), (w / 2 - .2, y1 - 1.5)), .7)
        c.lay(DEEP, .55 * step(y1 - .16, y1 - .02, c.V))
        if st.cloth == "knit":
            ribs(c, 0, c.V > y1 - 1.8, .5, .5)
    elif kind == "cargo":
        c.fold(drop((-w * .10, y0 + .5), (-w * .16, y0 + (y1 - y0) * .6), (w * .07, 0), .2), .42, .1, 1.6, soft=.10)
        c.fold(drop((w * .28, y0 + .5), (w * .22, y0 + (y1 - y0) * .45), (w * .06, 0), -.2), .40, .1, 1.4, soft=.10)
        t = y1 - min(3.4, (y1 - y0) * .42) + .3
        c.lay(DEEP, .80 * step(t - .95, t - .35, c.V))                       # 袋盖投下来的影
    elif kind == "flap":
        c.sew(line((-w / 2 + .2, y1 - .35), (w / 2 - .2, y1 - .35)), .85)
        c.lay(HI, .6 * step(y1 - 1.2, y1 - .5, c.V))
        a = np.linspace(0, 2 * np.pi, 25)
        c.shape([np.stack([.58 * np.cos(a) - .07, y0 + .5 + .58 * np.sin(a) - .16], -1)], DEEP, .75, .05)
    grain(c, st)
    return c


def _paint_collar(gm):
    st, info = gm.st, gm.sh.info
    c = Canvas(gm.cells["collar"], BASE)
    q, v, f = info["cloth_collar"]
    q = q[np.unique(np.concatenate(f))]
    x1, y0, y1, roll = q[:, 0].max(), q[:, 1].max(), q[:, 1].min() + .1, info["roll_y"]
    U, V = c.U, c.V
    c.lay(HI, .9 * np.exp(-((V - roll + .5) / .7) ** 2))
    c.lay(SOFT, .9 * step(roll - 1.4, y1, V) * step(1, x1, U) + .5 * step(6, 0, U) * step(roll, y1, V))
    c.lay(FOLD, .85 * step(roll - .15, roll + .5, V))
    c.lay(DEEP, .55 * step(roll + .6, y0, V))
    if st.collar == "polo":
        ribs(c, 0, V < roll, .40, .45)
        c.line([np.array([(0, y1 + .75), (x1, y1 + .75)])], FOLD, .16, .7, .03)
    else:
        for x, w, t in ((.72, 1.2, .24), (.45, 1.1, .18), (.18, .9, .16)):
            c.fold(np.array([(x * x1, y1 + .3), (x * x1 + w, y1 + .3), (x * x1 + w * 1.3, y1 + 2.2), (x * x1 + .4, y1 + 2.8)]), t, t * .4, soft=.14)
        k = .45
        c.sew(np.stack([np.linspace(0, x1 - k, 120), np.full(120, y1 + k)], -1), .9)
        if st.collar != "round":
            c.sew(np.stack([np.full(40, x1 - k), np.linspace(y1 + k, roll - .2, 40)], -1), .9)
    c.lay(FOLD, .8 * np.maximum(step(y1 + .05, y1 - .05, V), step(x1 - .06, x1 + .05, U)))
    grain(c, st)
    if "collar" in st.accent_on:
        tint(c, st.accent)
    return c


def _paint_strip(gm):
    st = gm.st
    c = Canvas(gm.cells["strip"], BASE)
    t = gm.sh.info["strip"]
    if st.collar == "rib":
        ribs(c, 0, 1., .46, .5)
        c.lay(FOLD, .5 * step(t[1] + .5, t[1], c.V))
    elif st.collar == "band":                                             # 立领：上下各一道明线，正中叠门襟、钉一颗扣
        s1 = c.U.max()
        for y in (t[1] + .75, t[4] - .4):
            c.sew(np.stack([np.linspace(0, s1, 160), np.full(160, y)], -1), .8)
        for x in (.9, s1 - 1.1):
            c.seam(np.array([(x, t[1]), (x, t[4])]), .8 if x < 2 else .3, .11)
        c.lay(SOFT, .6 * step(t[1] + 1.4, t[1], c.V))
    c.lay(DEEP, .75 * step(t[4] + .1, t[5], c.V))
    c.weave(.006, .2)
    if {"collar", "edge"} & set(st.accent_on):
        tint(c, st.accent)
    return c


def _paint_flat(gm, key):
    """里子、扣子、袖箍、翻出来的前襟这些小格。"""
    st = gm.st
    if key == "lip":
        c = Canvas(gm.cells[key], BASE)
        c.lay(FOLD, step(-.12, -.30, c.V))
        c.lay(DEEP, .9 * step(-.3, -2.2, c.V))
        return c
    if key == "collar_in":
        c = Canvas(gm.cells[key], "#C4C6E0")
        r = gm.sh.info["roll_y"]
        c.lay("#9A9FC6", .8 * step(r - .2, r - 2.5, c.V))
        if "collar" in st.accent_on:
            tint(c, st.accent)
        return c
    if key == "lapel":
        c = Canvas(gm.cells[key], BASE)
        c.lay(HI, .9 * step(.9, .1, c.U))
        c.sew(np.stack([np.full(60, 2.55), np.linspace(.2, 12, 60)], -1), .85)
        grain(c, st)
        return c
    if key == "garter":
        c = Canvas(gm.cells[key], "#FFFFFF")
        c.lay(DEEP, .5 * step(.35, .75, np.abs(c.U)))
        tint(c, st.garter)
        s1 = c.V.max()
        y = np.linspace(c.V.min(), s1, 90)
        c.line([np.stack([np.full(90, x), y], -1) for x in (-.5, .5)], S.mix(st.garter, "#FFFFFF", .35), .08, .7)
        k = s1 * .5
        box = lambda a, b: np.array([(-a, k - b), (a, k - b), (a, k + b), (-a, k + b)])
        c.shape([box(.78, 1.05)], "#6E4A1E", 1.)
        c.shape([box(.70, .95)], "#D9AF55", 1.)
        c.shape([box(.38, .58)], st.garter, 1.)
        c.line([np.array([(0, k - .8), (0, k + .5)])], "#F3D98F", .16, 1.)
        return c
    c = S._paint_button(type("", (), dict(cells=gm.cells)))
    tint(c, st.button)
    return c


def paint(gm, path):
    """画整张。返回 (材质底色, 背光色)：单色的布贴图只画明暗，换色只要改底色；拼色里有比底色亮的，就把底色也画进去。"""
    from PIL import Image
    st = gm.st
    main = S.rgb(st.main)
    own = {"button": st.button, "garter": "#FFFFFF"}
    burn = max(_lum(st.button) if "button" in gm.cells else 0, _lum(st.accent) if st.accent and st.accent_on else 0) > _lum(st.main) + .05 or "garter" in gm.cells
    img = np.broadcast_to(S.rgb("#E4E4F0"), (SIZE, SIZE, 3)).copy()
    if burn:
        img = img * main
    for k in gm.cells:
        if k in ("button", "garter", "lip", "collar_in", "lapel"):
            c = _paint_flat(gm, k)
        elif k in gm.sh.info["patch"]:
            c = _paint_patch(gm, k)
        else:
            c = dict(body=_paint_body, sleeve=_paint_sleeve, cuff=_paint_cuff, roll=_paint_roll, placket=_paint_placket, collar=_paint_collar, strip=_paint_strip)[k](gm)
        whole = {"cuff": ("cuff", "sleeve"), "roll": ("cuff",), "collar": ("collar",), "collar_in": ("collar",), "strip": ("collar", "edge")}.get(k, ())
        mine = k in own or bool(set(whole) & set(st.accent_on))              # 这一格已经是自己的颜色
        part = k in ("body", "sleeve") and bool(st.accent_on)                # 一格里两种颜色：拼色是按倍率乘上去的，先除掉底色
        if mine and not burn:
            c.a /= np.maximum(main, .02)
        elif burn and not mine and not part:
            c.a *= main
        elif part:
            k_ = _share(gm, k, c)
            c.a *= (1 - k_[..., None]) * (main if burn else 1) + k_[..., None] * (1 if burn else 1 / np.maximum(main, .02))
        c.put(img)
    Image.fromarray((img.clip(0, 1) * 255 + .5).astype(np.uint8)).save(path)
    r = S.rgb(st.shade or shade_of(st.main))
    base = np.ones(3) if burn else main
    return _hex(base), _hex(base * r)


def _share(gm, key, c):
    """衣身、袖子这两格里，每个像素有几成是拼色。"""
    st, sh = gm.st, gm.sh
    if key == "sleeve":
        if "sleeve" in st.accent_on:
            return np.ones(c.U.shape)
        k = np.zeros(c.U.shape)
        if st.sleeve == "short" and st.rib and "cuff" in st.accent_on:
            n = 2 * NR + 1
            p = along(sh.sq[-n:], np.linspace(0, 1, 80))
            d = np.sign((sh.sq[-2 * n:-n].mean(0) - sh.sq[-n:].mean(0)) @ (offset(p, 1.) - p).mean(0))
            b, e = c.mask([np.concatenate([offset(p, -d * .4), offset(p, d * 1.9)[::-1]])], .02)
            k[b] = e
        return k
    k = np.zeros(c.U.shape)
    if "sleeve" in st.accent_on:
        v = sh.base[sh.src]
        deg, x, z = c.field(sh.q, np.stack([np.degrees(sh.off.angle(v)), np.abs(v[:, 0]), v[:, 2]], -1))
        f = RAGLAN[0](z.clip(117.5, 137.5))
        g = RAGLAN[1](z.clip(117.5, 138))
        d = x - np.where(deg < 90, f, g)
        gy, gx = np.gradient(d)
        k = np.clip(d / np.maximum(np.hypot(gx, gy), 1e-4) + .5, 0, 1)
    if "edge" in st.accent_on:
        for sd in (1, -1):
            G, tag = sh.g[sd], 2 if sd < 0 else 0
            edge = sh.pat(G["FU"][NR][:NK + 1], tag)
            if st.gap:
                col = np.concatenate([G["low"][:, 0], G["FU"][1:, 0]])
                col = col[np.abs(sh.base[col, 0]) > 1e-6]
                edge = np.concatenate([sh.pat(col, tag)[:-1], edge])
            edge = along(edge, np.linspace(0, 1, 90))
            b, e = c.mask([np.concatenate([edge, offset(edge, -sd * .55)[::-1]])], .02)
            k[b] = np.maximum(k[b], e)
    return k


# ---- 手臂 -------------------------------------------------------------------------------------------
RIM = 26                              # 手腕那一圈的点数和位置跟 hands.py 的手完全重合，接缝看不见


def _arm(b, start, brawn, WRIST):
    """左臂的一圈圈：小臂肌肉、肘尖、手腕收细。角度 0 朝前（肘窝），90 朝上，180 朝后（肘尖）。"""
    n = max(int(round((WRIST - start) / 2.3)), 3)
    X = np.linspace(start, WRIST, n + 1)
    a = np.arange(RIM + 1) * 2 * np.pi / RIM
    d = np.degrees(a)
    bell = lambda c, w: np.exp(-(((d - c + 180) % 360 - 180) / w) ** 2)
    G = []
    for x in X:
        g = lambda c, w: np.exp(-((x - c) / w) ** 2)
        o = .22 * g(31.6, 1.6) * bell(180, 46) - .16 * g(31.8, 1.5) * bell(0, 50)                    # 肘尖、肘窝
        o = o + .20 * g(36.0, 3.6) * bell(50, 60) + .14 * g(35.6, 3.2) * bell(250, 60)                # 小臂两侧的肌肉
        o = o + brawn * (.45 * g(24.5, 3.6) * bell(10, 65) + .35 * g(23., 4.5) * bell(185, 60) + .35 * g(36., 3.8) * bell(60, 70) + .25 * g(35.5, 3.4) * bell(240, 60))
        k = step(WRIST - .1, WRIST - 3.5, x)
        G.append(b.arm_at(a, x * .01, o * k * .01) * 100)
    return X, a, np.array(G)


def arms(b=None, start=30., brawn=0., hand=None, ink=.0007, ink_color=None):
    """露出来的手臂，从离中线 start 厘米处（藏在袖子里）接到手腕；手换过 Hand 参数就把它一起传进来。返回 [arm_l, arm_r]，材质 tops_arm，见 arm_mats。"""
    b = b or B.Body()
    WRIST = b.joints["Hand"][0] * 100 - 6 * HD.Shape(hand or HD.Hand(), b).k      # 手的模型从这里开始，手做大了接口也跟着往里挪
    X, a, G = _arm(b, start, brawn, WRIST)
    m = G.shape[1]
    v = G.reshape(-1, 3)
    f = [q[::-1] for q in S._quads(np.arange(len(v)).reshape(len(X), m))]
    f = f if _out(v, f, b) else [q[::-1] for q in f]
    uv = np.stack([np.repeat(((X - 16.) / 31.)[:, None], m, 1), np.repeat((a / (2 * np.pi))[None], len(X), 0)], -1).reshape(-1, 2) * .98 + .01
    e, x = b.joints["ForeArm"][0] * 100, v[:, 0]
    fo = step(e - 5, e + 5, x)
    out = []
    n = unit(np.concatenate([np.zeros((len(v), 1)), v[:, 1:] - np.stack([b._a(x)[:, 3], b._a(x)[:, 2]], -1)], 1))
    k = step(WRIST - 4, WRIST - .2, x)[:, None]                                # 手腕上的法线和手一样是正圆的
    nm = unit(PT.normals(v * .01, f) * (1 - k) + n * k)
    for s, sd in (("Left", 1), ("Right", -1)):
        c = np.array([sd, 1., 1.])
        out.append(PT.Part("arm_" + s[0].lower(), v * c * .01, f if sd > 0 else [q[::-1] for q in f], "tops_arm", uv, ink, ink_color or HD._face().ink,
                           bones={s + "Arm": 1 - fo, s + "ForeArm": fo}, normals=nm * c))
    return out


def _out(v, f, b):
    q = v[f[0]]
    c = q.mean(0)
    k = b._a(c[0])
    return np.cross(q[1] - q[0], q[2] - q[0]) @ (c - [c[0], k[3], k[2]]) > 0


def arm_mats(tex, tone=None, brawn=0., n=512):
    """手臂的皮肤：肤色和 hands 用同一个 Tone；肘窝两道弯、肘尖一点血色，手腕那头是干净的本色，接到手上看不出缝。"""
    from PIL import Image
    t = tone or HD.Tone()
    os.makedirs(tex, exist_ok=True)
    x, y = np.meshgrid((np.arange(n) + .5) / n, 1 - (np.arange(n) + .5) / n)
    x, d = (x - .01) / .98 * 31 + 16, (y - .01) / .98 * 360
    ang = lambda c: (d - c + 180) % 360 - 180
    img = np.ones((n, n, 3))

    def lay(color, m):
        nonlocal img
        img = img * (1 + (S.rgb(color) - 1) * np.clip(m, 0, 1)[..., None])
    lay(t.flush, .20 * t.rosy * np.exp(-((x - 31.8) / 1.5) ** 2 - (ang(180) / 34) ** 2))
    lay(t.flush, .10 * t.rosy * np.exp(-((x - 31.6) / 1.2) ** 2 - (ang(0) / 34) ** 2))
    for x0, w, a in ((31.2, .10, .60), (32.1, .08, .42)):
        c = x0 + .35 * (ang(2) / 40) ** 2
        lay(t.line, a * np.exp(-((x - c) / w) ** 2) * step(40, 18, np.abs(ang(2))))
    dusk = _hex(S.rgb(t.shade) / np.maximum(S.rgb(t.skin), .01))
    if brawn:                                                             # 结实的手臂：小臂肌肉边上淡淡一道影
        c = 95 + (x - 34) * 5
        lay(dusk, .5 * brawn * np.exp(-((d - c) / 9) ** 2) * step(33, 35, x) * step(43, 38, x))
        c = 62 + (x - 24) * 2
        lay(dusk, .5 * brawn * np.exp(-((d - c) / 9) ** 2) * step(20, 23, x) * step(30.5, 27, x))
    path = os.path.join(tex, "tops_arm.png")
    Image.fromarray((img.clip(0, 1) * 255 + .5).astype(np.uint8)).save(path)
    return {"tops_arm": PT.Mat(t.skin, t.shade, path, kind="skin")}


# ---- 接口 -------------------------------------------------------------------------------------------
def bare_of(st):
    """手臂从哪里开始做；None 是不用做。"""
    if st.bare is not None:
        return st.bare or None
    k = st if st.sleeve else None
    if k is None or k.sleeve == "long":
        return None
    return max(st.end - (st.roll if st.sleeve == "roll" else 0) - 2.2, 17.5)


_cache = {}


def _make(b, st):
    b, st = b or B.Body(), st or Style()
    key = (b.torso.tobytes(), b.arm.tobytes(), repr(st))
    if key not in _cache:
        _cache.clear()
        _cache[key] = [Garment(b, s, n) for s, n in ((st, "tops"), (st.over, "tops_over")) if s is not None and s.main]
    return _cache[key]


def build(b=None, st=None):
    st = st or Style()
    out = [p for g in _make(b, st) for p in g.parts]
    a = bare_of(st)
    return out + (arms(b, a, st.brawn, st.hand) if a else [])


def mats(tex, st=None, b=None):
    st = st or Style()
    os.makedirs(tex, exist_ok=True)
    out = {}
    for g in _make(b, st):
        path = f"{tex}/{g.name}.png"
        base, shade = paint(g, path)
        out[g.name] = PT.Mat(base, shade, path)
    if bare_of(st):
        out.update(arm_mats(tex, st.tone, st.brawn))
    return out


# ---- 款式 -------------------------------------------------------------------------------------------
LONG = Style(boxy=.55)                                                                  # 长袖衬衫，塞在腰里
ROLLED = Style(sleeve="roll", end=38.6, boxy=.55)                                          # 卷到肘下
TEE = Style(neck="crew", vee=133.5, collar="rib", front="plain", sleeve="short", end=26.5, slack=1.15, hem="out", hem_z=95.5, boxy=.75, loose=.15, cloth="jersey",
            yoke=False, pleat=None, buttons=(), shoulder=1.0, thick=.18)
POLO = Style(vee=132.4, collar="polo", spread=.45, front="half", buttons=(130.6, 126.6), sleeve="short", end=26.2, slack=1.0, rib=True, hem="out", hem_z=95.5, boxy=.55,
             loose=.1, cloth="jersey", yoke=False, pleat=None, shoulder=1.0)
CARGO = Style(main="#A8926A", button="#5B4A36", cloth="canvas", sleeve=None, scoop=1.9, loose=.85, boxy=.75, hem="out", hem_z=94.5, collar=None, thick=.34, fold=.7, pleat="panel",
              shoulder=1.2)
KNIT = Style(cloth="knit", sleeve=None, scoop=2.0, loose=.9, boxy=.85, hem="out", collar=None, front="placket", yoke=False, pleat=None, thick=.42, fold=.45, shoulder=1.2)
UNDER = replace(TEE, end=24.5, slack=.9, boxy=.35, loose=0., ease=.85, pouch=.35, bare=0)       # 穿在外套里面的薄 T 恤
_DRESS = ("dress", 1, 8.0, 121.4, 7.2, 8.0)

WEAR = {
    "teacher_homeroom": replace(ROLLED, main="#C9DAF6", button="#EEF3FC", end=40.2, roll=4.6, slack=.92, spread=0., vee=134.6, pleat="side", pockets=(_DRESS,), fold=.8),
    "guard": replace(LONG, main="#F4F5FA", spread=0., vee=134.6, pockets=()),
    "station_staff": replace(LONG, main="#F4F5FA", spread=0., vee=134.6, pockets=()),
    "crowd_office_m": replace(LONG, main="#F4F5FA", spread=0., vee=134.6, pockets=()),
    "clerk_day": replace(UNDER, main="#F1F0F4", hem="tuck"),
    "librarian": replace(LONG, vary=2, neck="crew", scoop=-.5, collar="band", vee=134.5, buttons=(131.6, 127.4, 123.2, 119.0, 114.8, 110.6), pockets=()),
    "band_guitar": replace(ROLLED, vary=2, end=39.4, roll=5.0, mess=.9, spread=1.35, vee=127.6, boxy=.8, hem="half", hem_z=86., tail=2.8, pockets=(_DRESS,), buttons=(125.4, 120.4, 115.4, 110.4),
                           ease=1.1),
    "club_ai_head": replace(LONG, hem="out", hem_z=82.6, tail=3.2, boxy=.55, spread=.8, vee=132.0, pockets=(), buttons=(127.4, 122.4, 117.4, 112.4, 107.4, 102.0)),
    "gardener": replace(ROLLED, vary=3, end=27.6, roll=5.2, mess=.35, slack=.8, spread=.5, vee=133.0, pockets=(_DRESS,), brawn=1.,
                        tone=HD.Tone(skin="#D9A077", shade="#B87A62", flush="#E08A66", line="#8F5238", nail="#E9BFA0")),
    "cafe_owner": replace(ROLLED, vary=1, end=38.6, roll=4.6, mess=.35, spread=.75, vee=131.9, ease=.95, boxy=.2),
    "photographer": Style(main="#7E879F", lift=.35, button="#E3E5EE", spread=.55, vee=132.8, buttons=(128.6, 123.8, 119.0, 114.2, 109.4),
                          boxy=.55, over=replace(CARGO, gap=((94, 5.4), (118, 4.9), (128, 5.0), (132, 5.8), (137, 7.4)), vee=133.2, front="open", buttons=(), collar="trim", accent="#5A4736",
                                       accent_on=("edge",), hem_z=93.5,
                                       pockets=(("cargo", 1, 9.4, 121.2, 7.0, 8.4), ("cargo", -1, 9.4, 121.2, 7.0, 8.4), ("cargo", 1, 10.6, 101.4, 8.8, 9.6), ("cargo", -1, 10.6, 101.4, 8.8, 9.6),
                                                ("tab", 1, 11.0, 102.0, 5.4, 1.9), ("tab", -1, 11.0, 102.0, 5.4, 1.9)),
                                       zips=((10.2, 112.2, 7.0),))),
    "reporter": replace(CARGO, main="#BBA982", vary=1, gap=((94, 0), (119.6, 0), (122, .95), (130, 5.0), (137, 7.4)), vee=131.0, front="placket", buttons=(117.0, 111.4, 105.8, 100.6), hem_z=94.0, notch=2.8,
                        pockets=(("cargo", 1, 8.4, 120.2, 7.0, 7.8), ("cargo", -1, 8.4, 120.2, 7.0, 7.8), ("cargo", 1, 9.2, 103.2, 8.4, 8.8), ("cargo", -1, 9.2, 103.2, 8.4, 8.8),
                                 ("tab", 1, 11.0, 104.0, 5.2, 1.9), ("tab", -1, 11.0, 104.0, 5.2, 1.9))),
    # 里面的 T 恤不做袖子：反正看不见，抬手时还会从腋下露出来
    "boutique_staff": replace(TEE, vary=1, sleeve=None, hem_z=93.4, scoop=-.1, boxy=.55, loose=-.35, ease=.8, fold=.5, bare=22.,
                              over=Style(main="#A9CFB4", button="#F4F7F2", collar="camp", spread=1.05, vee=133.0, gap=((93, 5.6), (112, 5.2), (124, 4.6), (133, 4.0), (137, 4.6)), front="open",
                                         buttons=(119.4, 113.6, 107.8, 102.0), sleeve="short", end=28.6, slack=1.45, drop=.9, scoop=.3, loose=.75, boxy=1., hem="out", hem_z=95.2,
                                         pockets=(("square", 1, 9.4, 120.6, 7.4, 8.4),), shoulder=1.2)),
    "clocksmith": replace(LONG, vary=3, garter="#5A4030", spread=.45, vee=132.9, slack=1.12, pockets=()),
    "scrap_seller": replace(UNDER, vary=1, main="#8B8C97", vee=132.6, hem="tuck", loose=.1),
    "cap_kid": replace(TEE, accent="#4A689F", accent_on=("sleeve", "collar"), sleeve="long", end=56.6, rib=True, hem_z=94.0, slack=1.05),
    "crowd_casual_m": replace(UNDER, vary=1, main="#E9E4DA", hem="out", hem_z=95.5, shoulder=.6),       # 薄一点，宽 T 恤会从帽衫腰侧顶出来
    "crowd_staff_f": replace(POLO, vary=1, main="#3F6FA8", accent="#F2F4F8", accent_on=("collar", "cuff"), button="#F2F4F8", end=25.2),
    "crowd_staff_m": replace(ROLLED, vary=2, main="#EDF0F6", end=38.8, mess=.3, pockets=(_DRESS,), vee=133.0, spread=.5),
    "crowd_kid_m": replace(TEE, main="#F0C24F", accent="#FFF7E2", accent_on=("collar",), end=27.0, slack=1.3, boxy=.9),
    "book_owner": replace(LONG, vary=2, main="#EFE6D6", cloth="linen", spread=.7, vee=132.2, button="#CDBFA6", slack=1.1, pockets=()),
    "cat_granny": Style(main="#EDE5D6", lift=.35, collar="round", spread=.12, vee=134.4, button="#D8CBB4", slack=1.2, boxy=.55, buttons=(131.0, 126.6, 122.2, 117.8, 113.4),
                        over=replace(KNIT, main="#7C5E66", button="#4A3238", gap=((92, 0), (121.5, 0), (124, 1.2), (132, 5.4), (137, 7.5)), vee=132.0, hem_z=91.0,
                                     buttons=(117.0, 109.4, 101.8), pockets=(("square", 1, 7.6, 104.2, 7.0, 7.6), ("square", -1, 7.6, 104.2, 7.0, 7.6)))),
    "crowd_granny": replace(LONG, vary=1, main="#E8DFF0", collar="round", spread=.15, vee=134.2, pockets=()),
    "crowd_grandpa": replace(POLO, vary=1, main="#7D8F78", accent="#E9E6D8", accent_on=("collar",), button="#E9E6D8", hem="tuck", boxy=0., bare=0),
    "phone_master": replace(POLO, main="#3A3A44", button="#4C4C58", hem="tuck", boxy=0., loose=0., ease=.85, pouch=.35, end=24.5, bare=33.),
    "arcade_staff": replace(UNDER, main="#34333D", hem="tuck"),
    "crowd_mother": replace(UNDER, vary=2, hem="tuck", vee=133.0),
    "lost_child": replace(TEE, vary=3, hem="tuck", boxy=0., pouch=.4, end=26.2, slack=1.35, loose=0., thick=.22),
}
