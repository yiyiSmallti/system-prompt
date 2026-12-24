# -*- coding: utf-8 -*-
"""六只小型噪声体。每个函数收图集，返回 Creature；坐标先按「脚底 z = 0」搭，最后整体挪到身体中心在原点。"""
import math
import numpy as np
from kit import *
from scene import Part, Creature, Rig


def mm(id): return lambda n: f"M_{id}_{n}"


# ================================================================ 水军型
def spam_ghost(A):
    m = mm('spam_ghost'); B, TR, PR, GA = m('Body'), m('Trim'), m('Print'), m('GlowA'); K = 0.93
    # 一只小黑影：默认头像的立体版——圆头、溜肩、波浪下摆；脸是一枚灰底白人像的圆章，加两点红眼
    g = ellipsoid(0.124, 0.106, 0.120, 12, 6, B).at(T(0, 0.004, 0.232))
    prof = [(0.0, 0.010), (0.129, 0.002), (0.122, 0.058), (0.098, 0.108), (0.058, 0.142)]
    h = lathe(prof, 14, B, 1, 0.86, cap1=False)
    for i in range(1, 15):  # 下摆的波浪
        x, y, z = h.v[i]; a = math.atan2(y, x); h.v[i] = (x, y, z + 0.012 * (1 + math.cos(7 * a)))
    g += h
    face = lathe([(0.100, -0.058), (0.108, -0.004), (0.094, 0.010)], 14, TR, cap0=False, cap1=False, orient=False)
    face += disc(0.094, 14, PR, A.rect('face'), 0.010, 0.004)
    for s in (-1, 1): face += plate([(0.009, 0), (0.0055, 0.017), (-0.0055, 0.017), (-0.009, 0), (-0.0055, -0.017), (0.0055, -0.017)], 0.010, 0.0, GA, open_back=True).at(T(0.017 * s, 0.018, 0.017))
    g += face.at(T(0, -0.100, 0.226), RX(-4), FRONT)
    g += tube([(0.088, -0.004, 0.110), (0.128, -0.026, 0.142), (0.150, -0.046, 0.192)], [0.024, 0.025, 0.031], 6, B, caps=(False, True))
    # 举牌的右手：连着牌子一起转
    H = np.array((-0.150, -0.052, 0.180)); d = np.array((-0.20, -0.08, 1.0)); d /= np.linalg.norm(d)
    s = tube([(-0.088, -0.004, 0.110), (-0.130, -0.030, 0.128), tuple(H)], [0.024, 0.025, 0.031], 6, B)
    s += tube([H - d * 0.045, H + d * 0.13], 0.0085, 5, TR, 'flat')

    def signed(r): return (s + plate(rrect(0.205, 0.134, 0.026, 1), 0.020, 0.0, PR, side=GA, back=PR, rect=r, brect=r).at(T(*(H + d * 0.185)), RY(-11), RX(-5), FRONT)).at(SC(K))
    sr = A.rect('sign'); ghost, sign, sign_m = g.at(SC(K)), signed(sr), signed((sr[2], sr[1], sr[0], sr[3])); step = 0.252  # sign_m 整件镜像后字还是正的
    spots = [(-0.36, -0.13, 0), (0, -0.15, 0), (0.36, -0.13, 0), (-0.36, 0.17, 0), (0.36, 0.17, 0), (-0.17, -0.03, 1), (0.17, -0.03, 1), (0, 0.02, 2)]
    yaw = (5, 0, -5, 4, -4, 3, -3, 0)
    # 底座：一条评论气泡，水军从里面冒出来
    bub = rrect(1.08, 0.62, 0.17, 4)
    body = plate(bub, 0.066, 0.012, PR, side=TR, back=TR, rect=A.rect('bubble')).at(T(0, 0.02, -0.033))
    body += plate([(q[0] * 1.012, q[1] * 1.016) for q in bub], 0.016, 0.0, GA, side=GA).at(T(0, 0.02, -0.036))
    body += plate([(-0.33, 0.02), (-0.36, -0.085), (-0.15, 0.02)], 0.15, 0.012, TR).at(T(0, -0.06, -0.066), FRONT)
    parts = [Part('Body', body, note='评论气泡底座')]; atk = {}
    for i, (x, y, l) in enumerate(spots):
        M = T(x, y, l * step) @ RZ(yaw[i]); b = 0.1 + 0.1 * i
        if i == 6: M = M @ SC(-1, 1, 1)  # 第二排右边那只换一只手举牌，不挡最上面那只
        parts.append(Part(f'A_Ghost{i + 1}', ghost.at(M).rand(b), (x, y, l * step), 'Body', 'slide', (0, 0, 1), (0, 0.25), '小黑影，原点在脚底；叠罗汉要同拍起跳，上层跳得不比下层低就不会撞；散开时各自飞'))
        parts.append(Part(f'A_Sign{i + 1}', (sign_m if i == 6 else sign).at(M).rand(b), tuple(M @ Vector((-0.088 * K, -0.004 * K, 0.110 * K))), f'A_Ghost{i + 1}', 'turn', (0, 1, 0), (-35, 35), '举牌的胳膊，绕肩膀摇'))
    jump = [(-14, -10, 24, -0.10, -0.10, 0.02), (-24, 0, 0, 0, -0.16, 0.05), (-14, 10, -24, 0.10, -0.10, 0.02), (-6, -8, 12, -0.10, 0.04, 0), (-6, 8, -12, 0.10, 0.04, 0), (-26, -14, 10, -0.13, -0.16, 0.10), (-26, 14, -10, 0.13, -0.16, 0.10), (-42, 0, 0, 0, -0.42, 0.15)]
    for i in range(8): atk[f'A_Ghost{i + 1}'] = jump[i]; atk[f'A_Sign{i + 1}'] = (22, (24, -26, -16, -30, -18, -24, 24, -10)[i] if i != 0 else -24, 0)
    return Creature('spam_ghost', '水军型', parts, {'attack': atk}, ('#FF4D6D', '#C9D2FF'), (1500, 4000), ink=0.0055, ao=0.16, hero=dict(eye=(-1.15, -3.0, 0.72), look=(0.0, -0.14, 0.52), lens=42, margin=0.065, shift=(-0.05, 0.0)), icon=dict(eye=(-0.5, -2.6, 0.62), look=(0, 0, 0.44), size=1.34, pose=None))


# ================================================================ 钓鱼型
def phish_lure(A):
    m = mm('phish_lure'); B, RB, MO, GU, TO, TN, ST, PR, GA, GB = (m(k) for k in ('Body', 'Ribbon', 'Mouth', 'Gum', 'Tooth', 'Tongue', 'Steel', 'Print', 'GlowA', 'GlowB'))
    W, D, H = 0.84, 0.70, 0.50; k = 3

    def ring(w, d, r, z, k=k): return [(x, y, z) for x, y in rrect(w, d, r, k)]

    def trim(w, h, d): return box(w, h, d, 0, GA, skip=('-z',))

    def band(rect, W, D, r):  # 每面墙从一个圆角中点到下一个圆角中点铺满一张横向可循环的包装纸
        P = np.array(rrect(W, D, r, k)); n = len(P); mid = (k + 1) // 2; q = n // 4; L = [np.linalg.norm(P[(j + 1) % n] - P[j]) for j in range(n)]
        u0, v0, u1, v1 = rect

        def f(j, e):
            j0 = (j - e) % n; s = (j0 - mid) % n // q; a = (mid + s * q) % n; tot = sum(L[(a + i) % n] for i in range(q)); cur = sum(L[(a + i) % n] for i in range((j0 - a) % n + e))
            return u0 + (u1 - u0) * cur / tot
        return f, v0, v1
    # 盒身
    f, v0, v1 = band(A.rect('wall'), W, D, 0.085)
    wall = loft([ring(W, D, 0.085, 0.03), ring(W, D, 0.085, H - 0.012)], PR, False, False, uv=lambda i, j, e: (f(j, e), v0 + (v1 - v0) * i), orient=False)
    g = wall + loft([ring(W - 0.05, D - 0.05, 0.07, 0.0), ring(W, D, 0.085, 0.022), ring(W, D, 0.085, 0.03)], RB, True, False, orient=False)
    g += loft([ring(W, D, 0.085, H - 0.012), ring(W - 0.02, D - 0.02, 0.078, H), ring(W - 0.075, D - 0.075, 0.055, H)], MO, False, False, orient=False)
    g += loft([ring(W - 0.075, D - 0.075, 0.055, H, 2), ring(W - 0.09, D - 0.09, 0.05, H - 0.012, 2), ring(W - 0.11, D - 0.11, 0.045, 0.06, 2), [(0, 0, 0.05)]], MO, False, False, orient=False)
    g += loft([ring(W - 0.004, D - 0.004, 0.085, H - 0.066), ring(W + 0.016, D + 0.016, 0.092, H - 0.055), ring(W - 0.004, D - 0.004, 0.085, H - 0.044)], GA, False, False, orient=False)
    # 丝带竖条（四面）和正面下沿的角标
    for M, off, w in ((FRONT, D / 2, 0.15), (BACK, D / 2, 0.15), (LEFT, W / 2, 0.13), (RIGHT, W / 2, 0.13)):
        g += plate(rrect(w, H - 0.09, 0.004, 1), 0.030, 0.005, RB, open_back=True).at(M, T(0, (H - 0.03) / 2, off))
        for s in (-1, 1): g += trim(0.012, H - 0.098, 0.016).at(M, T(s * (w / 2 - 0.018), (H - 0.034) / 2, off + 0.0115))
    g += plate(rrect(0.245, 0.160, 0.014, 1), 0.020, 0.0, PR, side='#E09A1E', rect=A.rect('tag'), open_back=True).at(BACK, T(-0.205, 0.17, D / 2 + 0.009), RZ(6))
    # 下牙床和一圈下牙
    g += loft([ring(W - 0.075, D - 0.075, 0.055, H - 0.006, 2), ring(W - 0.07, D - 0.07, 0.055, H + 0.014, 2), ring(W - 0.115, D - 0.115, 0.045, H + 0.014, 2), ring(W - 0.12, D - 0.12, 0.045, H - 0.02, 2)], GU, False, False, orient=False)

    def teeth(w, d, z, h, nx, ny, down=False):
        t = Geo()
        for i in range(nx):
            x = (i + 0.5) / nx * w - w / 2; hh = h * (1.15 if i in (1, nx - 2) else 0.9 if i % 2 else 1.0)
            c = cone_tooth(0.045, hh, 0.008, 4, TO, 0.80); t += (c.at(T(x, -d / 2, z)) if not down else c.at(T(x, -d / 2, z), SC(1, 1, -1)))
        for sx in (-1, 1):
            for i in range(ny):
                y = -d / 2 + (i + 1.0) / ny * d * 0.86; c = cone_tooth(0.040, h * (0.92 - 0.07 * i), 0.0, 4, TO, 0.85).at(RZ(90 * sx)); t += (c.at(T(sx * w / 2, y, z)) if not down else c.at(T(sx * w / 2, y, z), SC(1, 1, -1)))
        return t
    g += teeth(W - 0.10, D - 0.10, H + 0.004, 0.102, 8, 4)
    g += loft([ring(W - 0.085, D - 0.085, 0.05, 0.352, 2), ring(W - 0.135, D - 0.135, 0.045, 0.374, 2), ring(W - 0.085, D - 0.085, 0.05, 0.396, 2)], GB, False, False, orient=False).flip()  # 喉咙里一圈光
    body = g
    # 盖子（A_Lid，铰链在后上沿）：外壳、十字丝带、蝴蝶结、上牙床、藏在上颚里的眼睛
    LW, LD, z0, z1 = 0.905, 0.765, 0.462, 0.655; hinge = (0, LD / 2 - 0.01, z0 + 0.012); fl, w0, w1 = band(A.rect('lid'), LW, LD, 0.095)
    lid = loft([ring(LW, LD, 0.095, z0 + 0.008), ring(LW, LD, 0.095, z1 - 0.02)], PR, False, False, uv=lambda i, j, e: (fl(j, e), w0 + (w1 - w0) * i), orient=False)
    lid += loft([ring(LW, LD, 0.095, z1 - 0.02), ring(LW - 0.045, LD - 0.045, 0.08, z1)], B, False, True, orient=False)
    lid += loft([ring(LW - 0.05, LD - 0.05, 0.075, z0 + 0.012), ring(LW - 0.044, LD - 0.044, 0.078, z0), ring(LW - 0.012, LD - 0.012, 0.092, z0), ring(LW, LD, 0.095, z0 + 0.008)], RB, False, False, orient=False)
    lid += loft([ring(LW - 0.09, LD - 0.09, 0.07, 0.618), ring(LW - 0.05, LD - 0.05, 0.075, z0 + 0.012)], MO, True, False, orient=False)
    for M, off, w in ((FRONT, LD / 2, 0.16), (BACK, LD / 2, 0.16), (LEFT, LW / 2, 0.14), (RIGHT, LW / 2, 0.14)):
        lid += plate(rrect(w, z1 - z0 - 0.012, 0.004, 1), 0.030, 0.005, RB, open_back=True).at(M, T(0, (z0 + z1) / 2, off))
    lid += box(0.16, LD - 0.02, 0.026, 0.006, RB, skip=('-z',)).at(T(0, 0, z1)); lid += box(LW - 0.02, 0.14, 0.020, 0.005, RB, skip=('-z',)).at(T(0, 0, z1))
    for s in (-1, 1):
        lid += trim(0.012, LD - 0.03, 0.012).at(T(s * 0.062, 0, z1 + 0.012))
    # 蝴蝶结：两个大环、一个结、两条燕尾
    z = z1 + 0.035
    for s in (-1, 1):
        P = curve3([(0.03 * s, 0, z + 0.015), (0.13 * s, 0, z + 0.150), (0.285 * s, 0, z + 0.190), (0.365 * s, 0, z + 0.095), (0.27 * s, 0, z + 0.010), (0.13 * s, 0, z - 0.004), (0.03 * s, 0, z + 0.012)], 12)
        t = np.linspace(0, 1, 13); w = 0.10 + 0.115 * np.sin(np.pi * t) ** 0.8
        lid += ribbon(P, w, (0, 1.0 * s, 0), RB, 0.016, m=2).at(T(0, 0, z), RZ(-24 * s), RX(34), T(0, 0, -z))
        Q = curve3([(0.02 * s, -0.02, z + 0.02), (0.10 * s, -0.12, z + 0.025), (0.19 * s, -0.25, z - 0.002), (0.24 * s, -0.36, z - 0.008)], 6)
        lid += ribbon(Q, [0.05, 0.07, 0.085, 0.095, 0.10, 0.105, 0.105], (-0.86 * s, -0.5, 0), RB, 0.014)
    lid += ellipsoid(0.066, 0.062, 0.058, 8, 5, RB).at(T(0, 0, z + 0.03))
    ug = loft([ring(0.665, 0.525, 0.06, 0.512, 2), ring(0.70, 0.56, 0.07, 0.522, 2), ring(0.72, 0.58, 0.07, 0.62, 2)], GU, False, False, orient=False)
    ug += loft([ring(0.58, 0.44, 0.05, 0.62, 2), ring(0.61, 0.47, 0.05, 0.522, 2), ring(0.665, 0.525, 0.06, 0.512, 2)], GU, False, False, orient=False); lid += ug
    lid += teeth(0.655, 0.515, 0.516, 0.105, 7, 4, True)
    for r, yy in ((0.12, 0.08), (0.20, 0.08)):  # 上颚的纹路
        lid += arc(r, rec(0.018, 0.020), 20, 160, 5, GU).at(T(0, yy - 0.02, 0.616))
    eyes = {}
    for s, n in ((1, 'L'), (-1, 'R')):
        e = lathe([(0.084, 0.0), (0.074, 0.026), (0.042, 0.044), (0, 0.05)], 14, GA, lim=80, cap0=False)
        e += plate(smooth2d([(0, -0.062), (0.020, 0), (0, 0.062), (-0.020, 0)], 3), 0.020, 0.004, '#3A0F4C', open_back=True).at(T(0, 0, 0.046))
        e += disc(0.012, 6, '#FFFFFF', None, 0.050).at(T(0.036, -0.018, 0))  # 高光放在眉毛盖不到的那一半
        lidp = plate([(-0.115, 0.012 - 0.032 * s), (0.115, 0.012 + 0.032 * s), (0.115, 0.115), (-0.115, 0.115)], 0.075, 0.014, MO, open_back=True).at(T(0, 0.0, 0.028)); e += lidp  # 斜眉：开盖后朝上的一侧
        eyes[n] = Part(f'A_Eye{n}', e.at(T(0.165 * s, -0.115, 0.617), RX(180)), (0.165 * s, -0.115, 0.617), 'A_Lid', 'scale', (0, 1, 0), (0.05, 1), '上颚里的眼睛，合盖时看不见；顺着 axis 压扁就是眨眼')
    # 发光鱼饵：盖顶伸出一根钓竿，吊着「1」未读红点
    R = curve3([(0, -0.02, z + 0.05), (0, -0.05, z + 0.22), (0, -0.20, z + 0.33), (0, -0.40, z + 0.27), (0, -0.475, z + 0.15)], 10)
    lure = tube(R, np.linspace(0.018, 0.010, 11), 6, RB, 'round')
    lure += (disc(0.094, 16, PR, A.rect('badge'), 0.022, 0.006) + disc(0.094, 16, '#FF2F4F', None, 0.022, 0.006).at(RY(180)) + lathe([(0.094, -0.022), (0.112, -0.012), (0.112, 0.012), (0.094, 0.022)], 16, GA, cap0=False, cap1=False, orient=False)).at(T(0, -0.475, z + 0.05), FRONT)
    # 侧鳍、尾鳍：平时贴着盒子当丝带尾巴
    def fin(P, th=0.016, veins=()):
        q = plate(P, th, 0.004, RB, back=RB)
        for a, b2 in veins:
            for sgn in (1, -1): q += link((a[0], a[1], sgn * th / 2), (b2[0], b2[1], sgn * th / 2), 0.0045, 4, GA)
        return q
    FP = [(-0.10, 0.0), (-0.155, -0.15), (-0.20, -0.31), (-0.105, -0.235), (-0.045, -0.36), (0.02, -0.245), (0.10, -0.33), (0.115, -0.16), (0.10, 0.0)]
    veins = [((-0.05, -0.03), (-0.155, -0.245)), ((0.0, -0.03), (-0.040, -0.29)), ((0.05, -0.03), (0.088, -0.27))]
    fins = [Part('A_FinL', fin(FP, veins=veins).at(T(W / 2 + 0.030, 0.0, 0.43), LEFT), (W / 2 + 0.030, 0.0, 0.43), 'Body', 'turn', (0, 1, 0), (-115, 0), '左侧鳍（丝带），贴身是伪装，掀起来就是鱼鳍'),
            Part('A_FinR', fin([(-a, b) for a, b in FP], veins=[((-a[0], a[1]), (-b[0], b[1])) for a, b in veins]).at(T(-W / 2 - 0.030, 0.0, 0.43), RIGHT), (-W / 2 - 0.030, 0.0, 0.43), 'Body', 'turn', (0, 1, 0), (0, 115), '右侧鳍')]
    TP = [(-0.05, 0), (-0.09, -0.12), (-0.20, -0.36), (-0.03, -0.25), (0.03, -0.25), (0.20, -0.36), (0.09, -0.12), (0.05, 0)]
    tail = Part('A_Tail', fin(TP, veins=[((-0.02, -0.03), (-0.13, -0.27)), ((0.02, -0.03), (0.13, -0.27))]).at(T(0.0, D / 2 + 0.032, 0.44), BACK), (0, D / 2 + 0.032, 0.44), 'Body', 'turn', (1, 0, 0), (0, 92), '尾鳍，平时垂在盒子背后，张嘴时翘平')
    card = Part('A_Card', (plate(rrect(0.50, 0.350, 0.022, 3), 0.026, 0.006, PR, side='#FFFFFF', rect=A.rect('card'))).at(T(0, -D / 2 - 0.034, 0.232), RY(-3), FRONT), (0, -D / 2 - 0.034, 0.40), 'Body', 'turn', (1, 0, 0), (-60, 0), '「好友申请」卡片，挂在盒子正面，可以掀、可以甩出去')
    # 舌头：五节，合上时盘在盒底，张开时伸出来，尖上挂鱼钩
    Ls = 0.195; closed = [0, 4, 78, 168, 186]; hookc = 282; base = np.array((0, 0.215, 0.115)); parts = []

    def seg(i):
        r0, r1 = 0.108 - 0.011 * i, 0.108 - 0.011 * (i + 1)
        q = tube([(0, 0, 0), (0, -Ls * 0.5, 0.004), (0, -Ls, 0)], [r0, (r0 + r1) / 2 * 1.03, r1], 8, TN, 'round', up=(1, 0, 0), flat=0.34)
        q += tube([(0, -0.02, r0 * 0.335), (0, -Ls + 0.02, r1 * 0.335)], 0.011, 4, GU, None); return q

    def hook():
        q = arc(0.024, [(0.008, 0), (0, 0.008), (-0.008, 0), (0, -0.008)], 0, 360, 8, ST).at(T(0, -0.022, 0), RY(90))
        P = [(0, -0.045, 0), (0, -0.135, 0)] + [(0, -0.135 - 0.062 * math.sin(a), -0.062 + 0.062 * math.cos(a)) for a in np.linspace(0.35, math.pi * 1.02, 7)] + [(0, -0.118, -0.126)]
        q += tube(P, [0.0125] * (len(P) - 1) + [0.011], 5, ST, 'round')
        q += loft([[(0.021 * math.cos(TAU * j / 5), 0, 0.021 * math.sin(TAU * j / 5)) for j in range(5)], [(0, 0.055, 0)]], ST).at(T(0, -0.120, -0.126))
        q += loft([[(0.013 * math.cos(TAU * j / 4), 0, 0.013 * math.sin(TAU * j / 4)) for j in range(4)], [(0, -0.040, 0.026)]], ST).at(T(0, -0.110, -0.118))
        q += ellipsoid(0.026, 0.026, 0.026, 7, 4, GB).at(T(0, -0.045, 0)); return q.at(SC(1.18))
    p = base.copy(); prev = 'Body'
    for i in range(6):
        a = closed[i] if i < 5 else hookc; q = (seg(i) if i < 5 else hook()).at(T(*p), RX(-a)); n = f'A_Tongue{i + 1}' if i < 5 else 'A_Hook'
        parts.append(Part(n, q, tuple(p), prev, 'free' if i in (0, 5) else 'turn', (1, 0, 0), (-120, 120), '舌头根，还能左右甩' if i == 0 else '舌头一节，从喉咙往外依次相连' if i < 5 else '鱼钩，能绕自己的柄转'))
        prev = n
        if i < 5: r = math.radians(a); p = p + np.array((0, -Ls * math.cos(r), Ls * math.sin(r)))
    parts = [Part('Body', body, note='礼物盒身，盒口一圈下牙')] + [Part('A_Lid', lid, hinge, 'Body', 'turn', (1, 0, 0), (-82, 0), '盒盖，铰链在后沿；0 是合上的伪装，-78 是张嘴')] + list(eyes.values()) + [
        Part('A_Lure', lure, (0, -0.02, z + 0.04), 'A_Lid', 'turn', (1, 0, 0), (-20, 80), '钓竿和「1」红点；张嘴时往前转，让它吊在嘴前面')] + fins + [tail, card] + parts
    ex = {'A_Lid': (-76, 0, 0), 'A_Lure': (40, 0, 0, 0, -0.03, 0.10), 'A_FinL': (0, -96, 8), 'A_FinR': (0, 96, -8), 'A_Tail': (92, 0, 0), 'A_Card': (-24, 0, 0)}
    idle = {'A_Lid': (-17, 0, 0), 'A_Lure': (12, 0, 0)}

    def lash(pose, el, yaw, down, face):
        """舌头甩成给定的仰角、左右偏角；鱼钩垂下来，再绕柄转四分之一圈，让 J 形的钩子冲着人。"""
        def ax(e, y): e, y = math.radians(e), math.radians(y); d = np.array((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e))); return d, np.cross(d, (math.cos(y), math.sin(y), 0))
        rig = Rig(parts, pose)
        for i in range(5): rig.aim(f'A_Tongue{i + 1}', *ax(closed[i], 0), *ax(el[i], yaw))
        return rig.aim('A_Hook', ax(hookc, 0)[0], (1, 0, 0), ax(down, yaw)[0], face).pose
    opened = lash(ex, (72, 58, 30, 4, -22), 0, -84, (0, -1, 0))
    bite = lash({**ex, 'Body': (11, 0, 8, 0, -0.06, 0.05), 'A_Lid': (-84, 0, 0), 'A_Lure': (30, 0, 0, 0, -0.03, 0.10), 'A_Tail': (90, 0, 0)}, (82, 60, 30, 6, -10), 27, -80, (-0.42, -0.9, 0.1))
    bite = Rig(parts, bite).aim('A_Card', (0, -1, 0), (0, 0, 1), (-0.30, -0.94, 0.12), (0.26, 0.0, 1.0), 0.66, -0.12, 0.66).pose  # 卡片甩出去
    return Creature('phish_lure', '钓鱼型', parts, {'attack': bite, 'open': opened, 'peek': idle}, ('#FFE15A', '#FF5FC0'), (1500, 4000), notes='出招分三拍：盖子先开，卡片再甩，舌头最后；收招先收舌头', ink=0.0055, ao=0.16,
                    hero=dict(eye=(-1.45, -3.05, 0.78), look=(0.0, -0.10, 0.62), lens=43), icon=dict(eye=(-0.9, -2.7, 0.75), look=(0, -0.05, 0.62), size=1.62, pose='open'), lamps=[dict(pos=(0, -0.45, 0.8), color='#FFE15A', range=2.5)], hidden=('A_Tongue', 'A_Hook', 'A_Eye'))


# ================================================================ 幻觉型
def ambigram(front, side, glassmat, wiremat, wr, skip=()):
    """两张剪影求交的立体：正面看是 front，侧面看是 side。两张轮廓的高度范围必须一样。返回 (壳, 四条轮廓线)。"""
    def cuts(P, za, zb):  # 这一层里轮廓的左右边界：[(下端左, 上端左, 下端右, 上端右)]
        zm = (za + zb) / 2; e = []
        for i in range(len(P)):
            (x0, z0), (x1, z1) = P[i - 1], P[i]
            if (z0 - zm) * (z1 - zm) < 0:
                f = lambda z: x0 + (x1 - x0) * (z - z0) / (z1 - z0); e.append((f(zm), f(za), f(zb)))
        e.sort(); return [(e[i][1], e[i][2], e[i + 1][1], e[i + 1][2]) for i in range(0, len(e) - 1, 2)]
    zs = sorted({round(p[1], 5) for p in front} | {round(p[1], 5) for p in side}); g = Geo(); wires = {}
    lay = []
    for za, zb in zip(zs[:-1], zs[1:]):
        X, Y = cuts(front, za, zb), cuts(side, za, zb); lay.append((X, Y))
        for i, (a0, a1, b0, b1) in enumerate(X):
            for j, (c0, c1, d0, d1) in enumerate(Y):
                V = [(a0, c0, za), (b0, c0, za), (b0, d0, za), (a0, d0, za), (a1, c1, zb), (b1, c1, zb), (b1, d1, zb), (a1, d1, zb)]
                g.add(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], glassmat, lim=0)
                for q, (lo, hi) in enumerate(((0, 4), (1, 5), (2, 6), (3, 7))): wires.setdefault((i, j, q), []).append((V[lo], V[hi]))
    for n in range(len(zs)):  # 上下两层截面不一样大的地方封平
        z = zs[n]; A = [(a1, b1, c1, d1) for a0, a1, b0, b1 in lay[n - 1][0] for c0, c1, d0, d1 in lay[n - 1][1]] if n > 0 else []
        B = [(a0, b0, c0, d0) for a0, a1, b0, b1 in lay[n][0] for c0, c1, d0, d1 in lay[n][1]] if n < len(lay) else []
        xs = sorted({round(v, 5) for r in A + B for v in r[:2]}); ys = sorted({round(v, 5) for r in A + B for v in r[2:]})
        for x0, x1 in zip(xs[:-1], xs[1:]):
            run = None
            for y0, y1 in list(zip(ys[:-1], ys[1:])) + [(None, None)]:
                s = 0
                if y0 is not None and x1 - x0 > 1e-4 and y1 - y0 > 1e-4:
                    mx, my = (x0 + x1) / 2, (y0 + y1) / 2; ina = any(r[0] < mx < r[1] and r[2] < my < r[3] for r in A); inb = any(r[0] < mx < r[1] and r[2] < my < r[3] for r in B); s = 1 if ina and not inb else -1 if inb and not ina else 0
                if run and (s != run[0]):
                    q = [(x0, run[1], z), (x1, run[1], z), (x1, run[2], z), (x0, run[2], z)]; g.add(q if run[0] > 0 else q[::-1], [(0, 1, 2, 3)], glassmat, lim=0); run = None
                if s: run = (s, run[1] if run else y0, y1)
    w = Geo()
    for key, segs in wires.items():
        if key[2] in skip: continue
        chain = [list(segs[0])]
        for a, b in segs[1:]:
            if np.linalg.norm(np.subtract(chain[-1][-1], a)) < 1e-4: chain[-1].append(b)
            else: chain.append([a, b])
        for c in chain:
            P = [np.array(c[0])]
            for i in range(1, len(c) - 1):  # 去掉同一直线上的中间点
                u, v = np.array(c[i]) - P[-1], np.array(c[i + 1]) - np.array(c[i])
                if np.linalg.norm(np.cross(u, v)) > 0.004 * max(1e-6, np.linalg.norm(u) * np.linalg.norm(v)) and np.linalg.norm(u) > 0.012: P.append(np.array(c[i]))
            P.append(np.array(c[-1]))
            if len(P) >= 2 and np.linalg.norm(P[0] - P[-1]) + len(P) > 2.02: w += tube(P, wr, 3, wiremat, 'flat', up=(1, 0.2, 0.1), lim=0)
    return g, w


def mirage(A):
    m = mm('mirage'); GLA, GLB, GLC, B, TR, PR, GA, GB = (m(k) for k in ('GlassA', 'GlassB', 'GlassC', 'Body', 'Trim', 'Print', 'GlowA', 'GlowB'))

    def sym(half): return half + [(-x, z) for x, z in half[::-1] if x > 1e-6]
    cat = sym([(0.30, 0.0), (0.37, 0.07), (0.375, 0.24), (0.27, 0.45), (0.365, 0.545), (0.39, 0.67), (0.35, 0.795), (0.335, 1.0), (0.165, 0.845), (0.0, 0.835)])
    duck = [(-0.20, 0.0), (0.20, 0.0), (0.34, 0.12), (0.40, 0.27), (0.52, 0.47), (0.27, 0.395), (0.10, 0.455), (0.085, 0.60), (0.14, 0.75), (0.09, 0.90), (-0.06, 1.0), (-0.20, 0.95), (-0.275, 0.825), (-0.47, 0.765), (-0.485, 0.70), (-0.27, 0.655), (-0.19, 0.55), (-0.33, 0.40), (-0.385, 0.24), (-0.32, 0.08)]
    s = 0.99; base = 0.135
    ga, wa = ambigram([(x * s, z * s) for x, z in cat], [(y * s, z * s) for y, z in duck], GLA, GA, 0.0092)
    shell_a = (ga + wa).at(T(0, 0, base))
    berry = sym([(0.0, 0.0), (0.16, 0.13), (0.30, 0.38), (0.335, 0.58), (0.27, 0.72), (0.13, 0.76), (0.27, 0.87), (0.10, 0.84), (0.0, 1.0)])
    house = [(-0.30, 0.0), (0.30, 0.0), (0.30, 0.55), (0.42, 0.55), (0.0, 1.0), (-0.42, 0.55), (-0.30, 0.55)]; q = 0.47
    gb, wb = ambigram([(x * q * 1.08, z * q) for x, z in berry], [(y * q, z * q) for y, z in house], GLB, '#FF3D9E', 0.0062)
    pb = (0.0, -0.02, 0.36); shell_b = (gb + wb).at(T(*pb), RZ(-14), RY(8), T(0, 0, -q / 2))
    # 眼睛：不管外壳变成什么，里面都是这一只一本正经的眼
    pe = (0.0, -0.16, base + 0.665 * s); e = lathe([(0.0, -0.075), (0.075, -0.066), (0.118, -0.02), (0.118, 0.015), (0.098, 0.040)], 16, B, cap1=False, lim=60) + disc(0.098, 16, PR, A.rect('iris'), 0.040, 0.022)
    e += arc(0.121, bev(0.016, 0.022, 0.005), 0, 360, 16, GB); e += plate(rrect(0.090, 0.014, 0.006, 1), 0.014, 0, TR).at(T(0, -0.178, 0.0)); eye_g = e.at(T(*pe), FRONT)
    shell_c = Geo()
    ico = gem(0.175, 0.205, 6, 0.30, (GLC, GLC, GLC)); shell_c += ico
    for i in range(6):
        a0 = TAU * i / 6; a1 = TAU * (i + 1) / 6; zz = 0.205 * 0.30; p0 = (0.175 * math.cos(a0), 0.175 * math.sin(a0), zz); p1 = (0.175 * math.cos(a1), 0.175 * math.sin(a1), zz)
        shell_c += tube([p0, p1], 0.0045, 3, GB, None, lim=0)
    shell_c = shell_c.at(T(*pe), RX(74), RZ(15))
    # 真身：最底下一台小投影仪，光从镜头里往上打
    g = lathe([(0.0, 0.0), (0.12, 0.0), (0.185, 0.018), (0.20, 0.045), (0.185, 0.078), (0.135, 0.094), (0.118, 0.094), (0.105, 0.076), (0.0, 0.076)], 20, B, pw=2.6)
    g += lathe([(0.105, 0.080), (0.080, 0.096), (0.0, 0.104)], 16, GB, cap0=False); g += arc(0.198, bev(0.012, 0.018, 0.004), 0, 360, 20, GA).at(T(0, 0, 0.047))
    for i in range(3): g += lathe([(0.0, -0.03), (0.026, -0.022), (0.030, 0.0), (0.024, 0.02)], 8, TR, cap1=False).at(RZ(90 + 120 * i), T(0.12, 0, 0.0))
    g += plate(rrect(0.10, 0.022, 0.009, 2), 0.02, 0.003, TR).at(T(0, -0.194, 0.045), RX(4), FRONT)
    g += lathe([(0.012, 0.10), (0.007, 0.16), (0.007, 0.20)], 6, GB, cap0=False, cap1=True)
    parts = [Part('Body', g, note='投影仪底座，幻觉的真身')]
    parts.append(Part('A_Eye', eye_g, pe, 'Body', 'free', (0, 0, 1), (-25, 25), '永远看着玩家的那只眼'))
    parts.append(Part('A_ShellC', shell_c, pe, 'Body', 'turn', (0.2, -0.9, 0.3), (0, 360), '最里层：裹着眼睛的六角晶壳，慢转'))
    parts.append(Part('A_ShellB', shell_b, pb, 'Body', 'turn', (0, 0, 1), (0, 360), '中层：正面是草莓，侧面是小房子，和外层反着转'))
    parts.append(Part('A_ShellA', shell_a, (0, 0, base + 0.5), 'Body', 'turn', (0, 0, 1), (0, 360), '外层：正面是猫，侧面是鸭子；转 90 度就换一种东西，上下压扁再弹开就是变形'))
    # 六根手指的手
    hand = glove(B, TR, (30, 22, 18, 22, 30), 13, (46, 20), 5, 5, 2, None, (0.36, 0.44, 0.47, 0.44, 0.36), 8); hand.lim = [0] * len(hand.lim)
    h = hand.at(SC(0.27))
    for sg, n in ((1, 'L'), (-1, 'R')):
        M = T(0.545 * sg, -0.16, 0.42) @ RY(20 * sg) @ RX(14) @ RZ(22 * sg)
        parts.append(Part(f'A_Hand{n}', (h if sg < 0 else h.mirror()).at(M), (0.545 * sg, -0.16, 0.42), 'Body', 'free', (0, 0, 1), (-60, 60), '浮着的手，数一数：六根手指'))
    # 一本正经贴错的标签
    def tag(k, M, n, pos, note):
        t = plate(rrect(0.250, 0.0875, 0.010, 1), 0.012, 0.0, PR, side=TR, back=PR, rect=A.rect(k), brect=A.rect(k)); return Part(n, t.at(T(*pos), M), pos, 'Body', 'free', (0, 0, 1), (-15, 15), note)
    parts += [tag('t0', RY(-6) @ FRONT, 'A_Tag1', (0.36, -0.36, 1.045), '正面看是猫，标签说是鸭子'), tag('t1', RY(5) @ LEFT, 'A_Tag2', (0.47, 0.14, 0.80), '侧面看是鸭子，标签说是猫'),
              tag('t2', RY(4) @ FRONT, 'A_Tag3', (-0.30, -0.40, 0.215), '草莓里有几个 r'), tag('t3', BACK, 'A_Tag4', (0.02, 0.44, 0.93), '出处')]
    atk = {'A_ShellA': (-9, 0, 70, 0, -0.03, 0.05, (1.08, 1.08, 1.1)), 'A_ShellB': (0, 0, 84, 0.02, -0.06, 0.02, 1.10), 'A_ShellC': (0, 40, 30, 0, -0.10, 0.06, 1.12), 'A_Eye': (0, 0, 0, 0, -0.14, 0.03, 1.12),
           'A_HandL': (62, -24, 20, 0.10, -0.38, 0.34, 1.25), 'A_HandR': (52, 30, -26, -0.14, -0.30, 0.30, 1.25), 'A_Tag1': (0, 12, 0, -0.98, 0.34, 0.10), 'A_Tag2': (0, 0, -100, 0.16, -0.42, 0.17, 1.25), 'A_Tag3': (0, -8, 0, -0.14, -0.16, -0.05), 'A_Tag4': (0, 0, 0, 0, 0.1, 0.1)}
    return Creature('mirage', '幻觉型', parts, {'attack': atk}, ('#C9ABFF', '#5CF6E4'), (1500, 4000), hover=0.12, ink=0.005, ao=0.16, hero=dict(eye=(-1.0, -2.95, 0.55), look=(0.03, -0.12, 0.70), lens=41), icon=dict(eye=(-0.55, -2.7, 0.78), look=(0, -0.05, 0.66), size=1.40, pose=None), lamps=[dict(pos=(0, 0, 0.3), color='#C9ABFF', range=2.5)], floats=('A_Tag', 'A_Hand', 'A_Shell', 'A_Eye'), notes='A_Tag*、A_Hand*、A_Shell*、A_Eye 本来就是悬空的；三层壳是虚的，转起来会穿过手和标签')


# ================================================================ 弹窗型
def popup(A):
    m = mm('popup'); B, L, GV, SH, PR, GA, GB = (m(k) for k in ('Body', 'Limb', 'Glove', 'Shoe', 'Print', 'GlowA', 'GlowB'))
    W, H, TH = 0.86, 0.5375, 0.048; zc, y0, dy = 0.545, -0.17, 0.084

    def window(key, back=None):
        g = plate(rrect(W, H, 0.034, 3), TH, 0.009, B, back=B)
        g += plate(rrect(W - 0.030, H - 0.030, 0.022, 2), 0.010, 0.0, PR, side=B, rect=A.rect(key), bb=(-W / 2, -H / 2, W / 2, H / 2), open_back=True).at(T(0, 0, TH / 2 + 0.0015))
        if back: g += plate(rrect(W - 0.10, H - 0.10, 0.03, 2), 0.010, 0.002, PR, side=L, rect=A.rect(back), open_back=True).at(RY(180), T(0, 0, TH / 2 + 0.002))
        return g
    # 正面一扇：脸
    F = TH / 2 + 0.006; g = window('front')
    g += plate(rrect(0.158, 0.057, 0.006, 1), 0.006, 0, PR, side='#E0A800', rect=A.rect('note'), open_back=True).at(T(0.285, 0.216, F + 0.0025), RZ(-4))
    ex, ez, r = 0.150, 0.052, 0.082
    for s in (-1, 1):
        g += lathe([(r + 0.011, 0), (r + 0.011, 0.010), (r + 0.002, 0.014), (r - 0.007, 0.008)], 18, L, 0.90, 1.08, cap0=False, cap1=False).at(T(ex * s, ez, F))
        g += lathe([(r, 0.010), (r * 0.8, 0.026), (0, 0.034)], 18, '#FFFFFF', 0.90, 1.08, cap0=False, lim=80).at(T(ex * s, ez, F))
    mouth = [(-0.262, -0.052), (-0.232, -0.040), (0.0, -0.062), (0.232, -0.040), (0.262, -0.052), (0.232, -0.135), (0.150, -0.196), (0.0, -0.216), (-0.150, -0.196), (-0.232, -0.135)]
    g += plate(inset(ccw(mouth), -0.012), 0.012, 0.004, L, open_back=True).at(T(0, 0, F + 0.004)); g += plate(mouth, 0.004, 0, '#6A1238', open_back=True).at(T(0, 0, F + 0.0125))
    for i in range(6):
        x = -0.1875 + 0.075 * i; h = 0.058 if i in (0, 5) else 0.064; yt = -0.050 - 0.010 * (1 - abs(x) / 0.2)
        g += plate([(x - 0.034, yt), (x - 0.032, yt - h + 0.012), (x - 0.022, yt - h), (x + 0.022, yt - h), (x + 0.032, yt - h + 0.012), (x + 0.034, yt)], 0.014, 0.004, GA if i == 4 else '#FFFFFF', open_back=True).at(T(0, 0, F + 0.018))
    face = T(0, y0, zc) @ FRONT; body = g.at(face)
    body += box(0.50, 0.33, 0.30, 0.02, L).at(T(0.01, -0.012, 0.625)); body += box(0.46, 0.24, 0.10, 0.03, L).at(T(0, -0.01, 0.300))  # 中间的墨色芯子，把一摞窗口串起来
    parts = [Part('Body', body, note='最前面的弹窗，脸就在广告里')]
    wins = [('w1', 0.030, 0.075, -1.6), ('w2', -0.030, 0.150, 1.8), ('w3', 0.045, 0.225, -1.2), ('w4', -0.012, 0.300, 1.0)]
    for i, (key, dx, dz, rot) in enumerate(wins):
        y = y0 + dy * (i + 1); piv = (dx, y, zc + dz - H / 2 + 0.05)
        parts.append(Part(f'A_Win{i + 1}', window(key, 'back' if i == 3 else None).at(T(dx, y, zc + dz), RY(rot), FRONT).rand(0.2 + 0.2 * i), piv, 'Body', 'turn', (0, 1, 0), (-40, 40), '后面的弹窗，原点在底边中间，左右歪开就像一手牌'))
    for s, n in ((1, 'L'), (-1, 'R')):
        p = face @ Vector((ex * s, ez, F + 0.034)); pu = button(0.043, 0.022, 14, L, 0.004, sx=0.92).at(T(0, 0, -0.012)) + disc(0.013, 7, '#FFFFFF', None, 0.0115).at(T(0.015, 0.018, 0))
        parts.append(Part(f'A_Pupil{n}', pu.at(T(*p), FRONT, T(-0.014 * s, -0.012, 0)), tuple(p), 'Body', 'slide', (1, 0, 0), (-0.03, 0.03), '瞳孔，在眼白里滑动；压扁是眨眼'))
        q = face @ Vector((ex * s, ez + 0.094, F + 0.040)); br = plate(smooth2d([(-0.088, -0.014), (0.0, 0.006), (0.088, -0.014), (0.088, 0.012), (0.0, 0.036), (-0.088, 0.012)], 2), 0.026, 0.007, L) + box(0.030, 0.020, 0.050, 0, L).at(T(0, 0.010, -0.022))  # 背后一截短柄插在脸上，转的时候不离脸
        parts.append(Part(f'A_Brow{n}', br.at(T(*q), RY(10 * s), FRONT), tuple(q), 'Body', 'turn', (0, 1, 0), (-25, 25), '眉毛，换表情用'))
    # 舌头就是「立即领取」按钮
    pt = face @ Vector((0, -0.145, F + 0.016)); bt = plate(rrect(0.375, 0.100, 0.024, 3), 0.040, 0.010, PR, side='#A5122B', rect=A.rect('button')).at(T(0, -0.052, 0.020))
    parts.append(Part('A_Button', bt.at(T(*pt), RX(7), FRONT), tuple(pt), 'Body', 'turn', (1, 0, 0), (-50, 10), '「立即领取」按钮舌头，掀起来就是吐舌头'))
    # 橡皮管四肢、白手套、大鞋
    def limb(P, r=0.0245): return tube(P, r, 8, L, 'round')
    idx = glove(GV, GV, (8, 105, 118), 8, (18, 62), 6, 3, 3, GB, (0.52, 0.42, 0.38), 10).at(SC(0.215)).mirror(); palm = glove(GV, GV, (14, 8, 14), 17, (46, 12), 6, 3, 2, GB, (0.42, 0.48, 0.42), 10).at(SC(0.215))
    sl, el, hl = (0.425, 0.03, 0.585), (0.575, -0.05, 0.445), (0.580, -0.225, 0.530); sr, er, hr = (-0.425, 0.03, 0.600), (-0.565, -0.03, 0.500), (-0.600, -0.12, 0.650)
    parts.append(Part('A_ArmL', limb([(0.30, 0.03, 0.60), sl, (0.515, 0.0, 0.535), el]), sl, 'Body', 'turn', (0, 1, 0), (-80, 80), '左上臂，原点在肩'))
    d = Vector((-0.52, -0.06, 0.85)); parts.append(Part('A_ForearmL', limb([el, (0.605, -0.14, 0.455), hl]) + idx.at(aim(d, (0.1, 1, 0), hl), T(0, 0, 0.02)), el, 'A_ArmL', 'turn', (1, 0, 0), (-90, 60), '左前臂和手，食指指着那个小得离谱的关闭按钮'))
    parts.append(Part('A_ArmR', limb([(-0.30, 0.03, 0.61), sr, (-0.520, 0.01, 0.560), er]), sr, 'Body', 'turn', (0, 1, 0), (-80, 80), '右上臂'))
    d = Vector((-0.10, -0.10, 0.96)); parts.append(Part('A_ForearmR', limb([er, (-0.605, -0.075, 0.560), hr]) + palm.at(aim(d, (0, 1, 0), hr), T(0, 0, 0.02)), er, 'A_ArmR', 'turn', (1, 0, 0), (-90, 60), '右前臂和手，张开手掌招揽生意'))
    for s, n in ((1, 'L'), (-1, 'R')):
        hip = (0.150 * s, 0.02, 0.255); an = (0.175 * s, -0.005, 0.085)
        lg = tube([(0.150 * s, 0.02, 0.30), hip, (0.170 * s, -0.012, 0.17), an], 0.029, 8, L, None)
        sole = smooth2d([(0.062, 0.10), (0.0, 0.125), (-0.062, 0.10), (-0.058, 0.0), (-0.074, -0.11), (0.0, -0.165), (0.074, -0.11), (0.058, 0.0)], 2)
        sh = plate(sole, 0.034, 0.008, GV).at(T(0, 0, 0.017))
        rg = []
        for f, zz in ((0.965, 0.018), (0.97, 0.058), (0.80, 0.092)): rg.append([(x * f, y * f + 0.012 * (1 - f) * 4, zz - (0.022 if y > -0.02 else 0) * 0 + (0.012 if y > 0.02 else -0.010 if y < -0.08 else 0) * (zz > 0.05)) for x, y in ccw(sole)])
        rg.append([(x * 0.42, y * 0.30 + 0.052, 0.124) for x, y in ccw(sole)]); sh += loft(rg, SH, False, True, lim=70)
        sh += arc(0.040, rec(0.020, 0.026), 0, 360, 9, GV).at(T(0, 0.052, 0.126))
        lg += sh.at(T(an[0], an[1] - 0.05, 0), RZ(9 * s)); parts.append(Part(f'A_Leg{n}', lg, hip, 'Body', 'turn', (1, 0, 0), (-60, 60), '腿和大鞋，原点在胯'))
    atk = {'Body': (10, -6, 10, 0, -0.10, 0.10), 'A_Win1': (0, -16, 0, -0.05, 0, 0.03), 'A_Win2': (0, 15, 0, 0.05, 0, 0.04), 'A_Win3': (0, -32, 0, -0.09, 0, 0.05), 'A_Win4': (0, 31, 0, 0.09, 0, 0.06), 'A_Button': (-34, 0, 0, 0, -0.01, 0),
           'A_ArmL': (0, -46, 30, 0, 0, 0), 'A_ForearmL': (-30, 0, 24), 'A_ArmR': (0, 50, -40), 'A_ForearmR': (66, 10, -14), 'A_LegL': (-52, 0, 8), 'A_LegR': (38, 0, 0), 'A_BrowL': (0, 12, 0, 0, 0, -0.012), 'A_BrowR': (0, -12, 0, 0, 0, -0.012)}
    return Creature('popup', '弹窗型', parts, {'attack': atk}, ('#FFD93B', '#FF7A2F'), (1500, 4000), ink=0.0055, ao=0.16, hero=dict(eye=(-1.0, -2.85, 0.62), look=(-0.02, -0.05, 0.70), lens=39), icon=dict(eye=(-0.75, -2.7, 0.78), look=(0, -0.02, 0.60), size=1.48, pose=None))


# ================================================================ 验证型
def captcha(A):
    m = mm('captcha'); B, TR, DK, BR, PR, GA, GB, RD = (m(k) for k in ('Body', 'Trim', 'Dark', 'Brass', 'Print', 'GlowA', 'GlowB', 'Red'))
    W, H, D = 0.740, 0.950, 0.29; zc = 0.110 + H / 2; F = D / 2; gz = 0.545 - zc; hole = rrect(0.672, 0.672, 0.02, 1); hole = [(x, y + gz) for x, y in hole]
    g = plate(rrect(W, H, 0.060, 3), D, 0.010, B, holes=[hole]); g += plate(rrect(0.70, 0.70, 0.02, 1), 0.05, 0, DK).at(T(0, gz, 0.008))
    g += plate(rrect(0.690, 0.153, 0.020, 1), 0.020, 0.005, PR, side=TR, rect=A.rect('header'), open_back=True).at(T(0, 0.968 - zc, F + 0.006))
    g += plate(rrect(0.690, 0.072, 0.012, 1), 0.016, 0.004, PR, side='#C3CDE4', rect=A.rect('footer'), open_back=True).at(T(0, 0.160 - zc, F + 0.004))
    # 背面：盖板、散热缝、螺丝、「机器人 9000 号」铭牌
    bk = plate(rrect(0.62, 0.80, 0.04, 2), 0.030, 0.008, TR, open_back=True).at(T(0, 0, F + 0.004))
    bk += plate(rrect(0.40, 0.2555, 0.016, 2), 0.012, 0.003, PR, side=TR, rect=A.rect('label'), open_back=True).at(T(0, -0.225, F + 0.022))
    for i in range(4): bk += box(0.44, 0.018, 0.010, 0, DK, skip=('-z',)).at(T(0, 0.335 - 0.040 * i, F + 0.0205))
    for sx in (-1, 1):
        for sy in (-1, 1): bk += disc(0.019, 8, BR, None, 0.0, 0.010).at(T(sx * 0.272, sy * 0.360, F + 0.019))
    g += bk.at(RY(180))
    for s in (-1, 1):  # 侧面：蓝边条和耳机一样的肩关节座
        g += plate(rrect(0.10, 0.62, 0.028, 1), 0.022, 0.006, TR, open_back=True).at(RY(90 * s), T(0, 0.02, W / 2 + 0.006)); g += button(0.062, 0.030, 12, DK, 0.010).at(RY(90 * s), T(0, 0.02, W / 2 + 0.012))
        g += lathe([(0.052, 0.0), (0.036, 0.006)], 12, GA, cap0=False, cap1=False, orient=False).at(RY(90 * s), T(0, 0.02, W / 2 + 0.0415))
    body = g.at(T(0, 0, zc), FRONT)
    body += box(0.40, 0.20, 0.10, 0.022, DK).at(T(0, 0.02, 0.085)); body += box(0.30, 0.215, 0.018, 0.006, GA).at(T(0, 0.02, 0.072))
    parts = [Part('Body', body, note='白色机壳：蓝色题头、验证栏、背板')]
    S, gap, dep = 0.210, 0.0135, 0.15
    # 九只不一样的眼睛和红绿灯
    def hood(x, y, r, mat):  # 灯罩：半圈遮檐
        ps = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0.25, math.pi - 0.25, 5)]; q = Geo()
        vs = [(x + u, y + v, 0) for u, v in ps] + [(x + u * 0.96, y + v, 0.036) for u, v in ps]; q.add(vs, [(i, i + 1, 6 + i, 5 + i) for i in range(4)], mat, lim=60)
        vs = [(x + u * 0.80, y + v * 0.80, 0) for u, v in ps] + [(x + u * 0.86, y + v * 0.88, 0.036) for u, v in ps]; q.add(vs, [(i + 1, i, 5 + i, 6 + i) for i in range(4)], mat, lim=60)
        vs = [(x + u * 0.96, y + v, 0.036) for u, v in ps] + [(x + u * 0.86, y + v * 0.88, 0.036) for u, v in ps]; return q.add(vs, [(i, i + 1, 6 + i, 5 + i) for i in range(4)], mat, lim=60).add([(x + u * a, y + v * b, z) for u, v in (ps[0], ps[-1]) for a, b, z in ((1, 1, 0), (0.80, 0.80, 0), (0.86, 0.88, 0.036), (0.96, 1, 0.036))], [(3, 2, 1, 0), (4, 5, 6, 7)], mat, lim=0)

    def light(on, horiz=False):
        q = plate(rrect(0.082, 0.186, 0.022, 2), 0.034, 0.007, DK, open_back=True).at(T(0, 0, 0.014)); cols = [(RD, '#6A2B3C'), ('#FFC93C', '#6B5A2C'), (GB, '#1F5C48')]
        for i, (c, off) in enumerate(cols): q += disc(0.0245, 9, c if i == on else off, None, 0.0, 0.012).at(T(0, 0.058 - 0.058 * i, 0.0325)) + hood(0, 0.058 - 0.058 * i, 0.0295, DK).at(T(0, 0, 0.028))
        return q.at(RZ(90)) if horiz else q
    def almond(w, h, k=2): return smooth2d([(-w, 0), (-w * 0.5, h * 0.82), (0, h), (w * 0.5, h * 0.82), (w, 0), (w * 0.5, -h * 0.82), (0, -h), (-w * 0.5, -h * 0.82)], k)
    E1 = lathe([(0.088, 0), (0.084, 0.009), (0.070, 0.005)], 12, DK, cap0=False, cap1=False) + eye(0.079, 0.026, '#FFFFFF', '#2F7BFF', '#141B36', ri=0.56, rp=0.28, n=12)
    E3 = plate(almond(0.092, 0.070), 0.014, 0, DK, open_back=True).at(T(0, 0, 0.005)) + plate(almond(0.080, 0.058), 0.016, 0.005, '#D2F24A', open_back=True).at(T(0, 0, 0.012)) + plate(almond(0.016, 0.054, 1), 0.010, 0, '#141B36', open_back=True).at(T(0, 0, 0.024)) + disc(0.010, 6, '#FFFFFF', None, 0.030).at(T(0.022, 0.022, 0))
    lash = lathe([(0.089, 0.0), (0.080, 0.034), (0.0, 0.058)], 8, '#B59BE8', a0=0.0, a1=math.pi, cap0=False, lim=80); lash += plate([(-0.094, -0.010), (0.094, -0.010), (0.090, 0.006), (-0.090, 0.006)], 0.046, 0.006, DK, open_back=True).at(T(0, 0, 0.026))
    E4 = lathe([(0.088, 0), (0.084, 0.009), (0.070, 0.005)], 12, DK, cap0=False, cap1=False) + eye(0.079, 0.026, '#FFFFFF', '#8A5CFF', '#141B36', at=(0.0, -0.022), ri=0.5, rp=0.26, n=12) + lash.at(RZ(-7))
    E5 = plate(rrect(0.182, 0.182, 0.018, 2), 0.022, 0.005, GA, open_back=True).at(T(0, 0, 0.008)) + plate(rrect(0.160, 0.160, 0.006, 1), 0.006, 0, PR, side=DK, rect=A.rect('pixel'), open_back=True).at(T(0, 0, 0.0205))
    E6 = plate(rrect(0.150, 0.166, 0.020, 2), 0.036, 0.007, DK, open_back=True).at(T(0, -0.006, 0.015)) + plate(rrect(0.124, 0.124, 0.010, 1), 0.006, 0, PR, side=DK, rect=A.rect('walk'), open_back=True).at(T(0, -0.010, 0.0345)) + plate(rrect(0.166, 0.012, 0.003, 1), 0.062, 0.003, DK, open_back=True).at(T(0, 0.080, 0.031))
    E7 = plate(star(9, 0.094, 0.080), 0.014, 0, '#B3202F', open_back=True).at(T(0, 0, 0.005)) + eye(0.074, 0.028, '#FFE58A', '#FF4B3A', '#141B36', ri=0.42, rp=0.2, at=(0.0, -0.010), n=12) + plate([(-0.092, 0.060), (0.092, 0.006), (0.092, 0.044), (-0.092, 0.098)], 0.036, 0.009, DK, open_back=True).at(T(0, 0, 0.022))
    E8 = button(0.088, 0.018, 14, '#D5DDF2', 0.006) + button(0.070, 0.022, 14, DK, 0).at(T(0, 0, 0.012)) + button(0.046, 0.008, 12, '#3A63D8', 0, dome=0.008).at(T(0, 0, 0.030)) + button(0.022, 0.008, 8, '#0F1430', 0).at(T(0, 0, 0.040)) + disc(0.010, 6, '#FFFFFF', None, 0.051).at(T(0.020, 0.020, 0)) + button(0.009, 0.010, 6, RD, 0).at(T(0.070, 0.074, 0.0))
    faces = [E1, light(0), E3, E4, E5, E6, E7, E8, light(2, True)]; names = ['圆眼', '红灯', '猫眼', '瞌睡眼', '像素眼（正中，它真正的眼睛）', '行人绿灯', '怒眼', '镜头眼', '横着的绿灯']
    out = (0.018, 0.010, 0.022, 0.012, 0.034, 0.010, 0.020, 0.016, 0.012)
    for k in range(9):
        i, j = k % 3, k // 3; x, z = (i - 1) * (S + gap), gz + zc + (1 - j) * (S + gap); y = -F - out[k]
        t = plate(cham_rect(S, S, 0.014), dep, 0.010, PR, side=B, back=PR, rect=A.rect(f'bg{k + 1}'), brect=A.rect('flip'), bf=0).at(T(0, 0, -dep / 2)); t += faces[k].at(T(0, 0, 0.0))
        parts.append(Part(f'A_Tile{k + 1}', t.at(T(x, y, z), FRONT).rand(0.05 + 0.1 * k), (x, y + dep / 2, z), 'Body', 'slide', (0, -1, 0), (0, 0.16), names[k] + '；往前顶出来，或绕竖轴翻面，背面是问号'))
    # 「我不是机器人」围兜、天线、发条、轮子、夹子手
    pv = (0, -F - 0.026, 0.134); bib = plate(rrect(0.468, 0.117, 0.018, 2), 0.022, 0.005, PR, side='#C3CDE4', rect=A.rect('bib')).at(T(0, -F - 0.026, 0.056), FRONT)
    for s in (-1, 1): bib += box(0.018, 0.012, 0.050, 0.003, BR).at(T(0.17 * s, -F - 0.018, 0.112))
    parts.append(Part('A_Bib', bib, pv, 'Body', 'turn', (1, 0, 0), (-35, 0), '「我不是机器人」牌子，挂在下巴上晃；负数是往前荡'))
    an = (0.20, 0.0, 1.052); at = tube([an, (0.212, 0, 1.115)], 0.0085, 6, DK, None) + lathe([(0.030, 0), (0.026, 0.014), (0.012, 0.020)], 10, TR, cap0=False).at(T(*an)) + ellipsoid(0.029, 0.029, 0.029, 10, 6, GB).at(T(0.217, 0, 1.140))
    parts.append(Part('A_Antenna', at, an, 'Body', 'turn', (0, 1, 0), (-30, 30), '天线，说谎的时候抖'))
    kv = (0, F + 0.02, 0.86 - 0.02); kk = lathe([(0.030, 0), (0.030, 0.020), (0.016, 0.028), (0.016, 0.085)], 10, BR, cap0=False) + (arc(0.052, rec(0.024, 0.020), 0, 360, 9, BR).at(T(0.070, 0, 0)) + arc(0.052, rec(0.024, 0.020), 0, 360, 9, BR).at(T(-0.070, 0, 0)) + box(0.05, 0.030, 0.024, 0.0, BR)).at(T(0, 0, 0.098))
    parts.append(Part('A_Key', kk.at(T(*kv), BACK), kv, 'Body', 'turn', (0, 1, 0), (0, 360), '背后的发条，一直在转'))
    for s, n in ((1, 'L'), (-1, 'R')):
        w = (0.215 * s, 0.02, 0.058); wh = (lathe([(0.044, -0.028), (0.058, -0.016), (0.058, 0.016), (0.044, 0.028)], 12, DK) + button(0.026, 0.010, 8, BR, 0).at(T(0, 0, 0.024))).at(T(*w), RY(90 * s))
        parts.append(Part(f'A_Wheel{n}', wh, w, 'Body', 'turn', (1, 0, 0), (0, 360), '玩具轮子'))
        sh = (s * (W / 2 + 0.040), 0.0, zc + 0.02); el = (s * 0.500, -0.055, 0.475); wr = (s * 0.490, -0.215, 0.475)
        arm = tube([sh, (s * 0.475, -0.012, 0.555), el, (s * 0.503, -0.13, 0.452), wr], 0.021, 7, DK, None)
        for q in (0.24, 0.52, 0.80): P = curve3([sh, (s * 0.475, -0.012, 0.555), el, (s * 0.503, -0.13, 0.452), wr], 20); c = P[int(q * 20)]; d = P[int(q * 20) + 1] - c; arm += lathe([(0.021, -0.010), (0.029, 0.0), (0.021, 0.010)], 8, TR, cap0=False, cap1=False, lim=30).at(aim(d, at=c))
        cl = lathe([(0.030, -0.014), (0.040, 0.008), (0.026, 0.032)], 9, B)
        for q in (-1, 1): cl += sweep([(0.020 * q, 0, 0.018), (0.052 * q, 0, 0.050), (0.054 * q, 0, 0.088), (0.022 * q, 0, 0.122)], [(0.011, -0.020), (0.011, 0.020), (-0.011, 0.020), (-0.011, -0.020)], TR, up=(q, 0, 0), scale=[1, 1.1, 1, 0.55])
        parts.append(Part(f'A_Arm{n}', arm, sh, 'Body', 'turn', (1, 0, 0), (-90, 60), '胳膊，原点在肩')); parts.append(Part(f'A_Claw{n}', cl.at(aim((0, -1, 0.06), (0, 0, 1), wr)), wr, f'A_Arm{n}', 'turn', (0, 1, 0), (-90, 90), '夹子手，原点在手腕'))
    atk = {'Body': (12, 0, 14, 0, -0.06, 0.02), 'A_Bib': (-22, 0, 0), 'A_ArmL': (-58, 0, 22), 'A_ArmR': (-74, 0, -16), 'A_ClawL': (0, 40, 0), 'A_ClawR': (0, -40, 0), 'A_Antenna': (0, 18, 0), 'A_Key': (0, 50, 0)}
    for k, d in enumerate((0.05, 0.13, 0.03, 0.10, 0.24, 0.07, 0.04, 0.11, 0.15)): atk[f'A_Tile{k + 1}'] = (0, 0, (8, -6, 5, -10, 0, 9, 7, -5, -12)[k], 0, -d, 0)
    return Creature('captcha', '验证型', parts, {'attack': atk}, ('#4DB1FF', '#3CF08A'), (1500, 4000), ink=0.0055, ao=0.14, hero=dict(eye=(-1.3, -2.75, 0.80), look=(-0.02, -0.06, 0.61), lens=43), icon=dict(eye=(-0.75, -2.65, 0.80), look=(0, -0.02, 0.60), size=1.42, pose=None), collider='box')


# ================================================================ 缓冲型
def buffer(A):
    m = mm('buffer'); B, BL, PR, GL, GA, GB = (m(k) for k in ('Body', 'Belly', 'Print', 'Glass', 'GlowA', 'GlowB'))
    ctl = [(0.045, 0.0), (0.050, 0.25), (0.085, 0.365), (0.160, 0.440), (0.270, 0.475), (0.390, 0.468), (0.500, 0.420), (0.590, 0.360), (0.680, 0.318), (0.760, 0.262), (0.825, 0.165), (0.860, 0.07), (0.868, 0.0)]
    prof = [(max(0.0, r), z) for z, r in smooth2d([(z, r) for z, r in ctl], 2, closed=False)]; prof[0] = (0.0, 0.045); prof[-1] = (0.0, 0.868); SY = 0.90
    zz, rr = np.array([p[1] for p in prof]), np.array([p[0] for p in prof])

    def R(z): return float(np.interp(z, zz, rr))
    body = lathe([p for i, p in enumerate(prof) if i not in (1, 3, 6, 10, 14, 17, len(prof) - 2)], 20, B, 1, SY, lim=80)

    def surf(u, v):
        r = max(0.02, R(v)); t = max(-0.985, min(0.985, u / r)); y = -SY * r * math.sqrt(1 - t * t); dr = (R(v + 0.012) - R(v - 0.012)) / 0.024
        n = np.array((u / r, y / (SY * SY * r), -dr)); return (u, y, v), n / np.linalg.norm(n)

    def bsurf(u, v): p, n = surf(-u, v); return (p[0], -p[1], p[2]), (n[0], -n[1], n[2])
    body += patch([(x, z + 0.335) for x, z in circle(0.250, 22, rx=0.300)], surf, BL, None, 3, 0.013)
    body += patch([(x, z + 0.415) for x, z in rrect(0.44, 0.121, 0.030, 3)], surf, PR, A.rect('bar'), 3, 0.020)
    body += patch([(x, z + 0.42) for x, z in rrect(0.30, 0.21, 0.022, 2)], bsurf, PR, A.rect('patch'), 3, 0.010)
    for s in (-1, 1): body += patch([(x + 0.215 * s, z + 0.612) for x, z in circle(0.024, 10, rx=0.040)], surf, '#FF9C8E', None, 1, 0.005)
    body += patch([(x, z + 0.592) for x, z in smooth2d([(-0.040, 0.008), (0.0, 0.016), (0.040, 0.008), (0.026, -0.020), (0.0, -0.028), (-0.026, -0.020)], 2)], surf, '#7A2340', None, 1, 0.006)
    body += patch([(x, z + 0.582) for x, z in circle(0.009, 8, rx=0.018)], surf, '#FF8C96', None, 1, 0.009)
    for s in (-1, 1):  # 头顶两个小圆耳
        body += ellipsoid(0.074, 0.044, 0.076, 10, 5, B).at(T(0.205 * s, 0.01, 0.800), RY(28 * s)); body += ellipsoid(0.044, 0.020, 0.046, 8, 4, '#FF9C8E').at(T(0.213 * s, -0.030, 0.808), RY(28 * s))
    body += tube([(0, 0.40, 0.17), (0, 0.475, 0.165), (0, 0.505, 0.20)], [0.055, 0.050, 0.042], 8, B)  # 短尾巴
    parts = [Part('Body', body, note='胖墩身子，肚皮上是卡在 99% 的进度条')]
    for s, n in ((1, 'L'), (-1, 'R')):
        p, nn = surf(0.128 * s, 0.700); c = np.array(p) - nn * 0.030; M = T(*c) @ RZ(17 * s) @ RX(-10)
        e = ellipsoid(0.088, 0.056, 0.080, 12, 6, '#FFFFFF').at(M)
        body += e; body += (button(0.047, 0.010, 12, '#17303A', 0) + disc(0.014, 7, '#FFFFFF', None, 0.0115).at(T(0.015, -0.002, 0))).at(M, T(-0.010 * s, -0.048, -0.017), RX(10), FRONT)
        lid = lathe([(0.101, 0.0), (0.095, 0.036), (0.068, 0.072), (0.0, 0.097)], 12, B, 1, 0.90, lim=80, cap0=False) + lathe([(0.101, 0.0), (0.101, -0.015), (0.054, 0.0)], 12, '#1B4F66', 1, 0.90, cap0=False, cap1=False, orient=False).flip()
        parts.append(Part(f'A_Lid{n}', lid.at(M, RX(4), RY(7 * s)), tuple(c), 'Body', 'turn', (1, 0, 0), (-40, 36), '沉得抬不起来的眼皮；往后转是睁眼，往前转 36 度是睡着'))
        sh = (0.405 * s, -0.05, 0.505); arm = tube([(0.36 * s, -0.03, 0.525), sh, (0.490 * s, -0.115, 0.418), (0.478 * s, -0.215, 0.352)], [0.070, 0.072, 0.066, 0.058], 9, B); arm += tube([(0.460 * s, -0.175, 0.380), (0.418 * s, -0.235, 0.417)], [0.030, 0.027], 6, B)
        parts.append(Part(f'A_Arm{n}', arm, sh, 'Body', 'turn', (1, 0, 0), (-100, 40), '小短手，搭在肚子边'))
        ft = (0.205 * s, -0.10, 0.095); f = loft([[(x * k * 0.118, y * k * 0.175 - 0.055, z) for x, y in circle(1, 12)] for k, z in ((0.86, 0.0), (1.0, 0.022), (0.97, 0.060), (0.72, 0.098), (0.34, 0.116))], B, lim=80)
        for q in (-1, 0, 1): f += ellipsoid(0.031, 0.027, 0.027, 6, 3, BL).at(T(0.058 * q, -0.214 + 0.018 * abs(q), 0.036))
        parts.append(Part(f'A_Foot{n}', f.at(T(ft[0], ft[1], 0), RZ(14 * s)), ft, 'Body', 'turn', (1, 0, 0), (-40, 30), '脚丫，拖着走'))
    p, nn = surf(0.03, 0.628); bp = np.array(p) + nn * 0.004
    bub = ellipsoid(0.052, 0.052, 0.052, 10, 6, GL).at(T(0.050, -0.052, 0.0)) + disc(0.011, 6, '#FFFFFF', None, 0.0).at(T(0.030, -0.100, 0.022), RZ(-20), FRONT)
    parts.append(Part('A_Bubble', bub.at(T(*bp)), tuple(bp), 'Body', 'scale', (1, 1, 1), (0.1, 1.6), '鼻涕泡，跟着呼吸一胀一缩，原点在鼻孔'))
    # 三道加载环：最大的一圈是十段拖尾光块，中间是带箭头的进度圆弧，头顶一小圈光点
    def dashes(n, Rg, h0, h1, w0, w1, span, lead):
        q = Geo()
        for i in range(n):
            f = i / (n - 1); h, w = h0 + (h1 - h0) * f, w0 + (w1 - w0) * f; a = 360 * i / n; sp = span * (1 - 0.45 * f)
            q += arc(Rg, cham_rect(w, h, min(w, h) * 0.32), a - sp / 2, a + sp / 2, 3 if i < 4 else 2, GB if i < lead else GA).rand(1 - f)
        return q
    r1 = (0, 0.0, 0.205); parts.append(Part('A_Ring1', dashes(10, 0.605, 0.105, 0.026, 0.060, 0.018, 27, 2).at(T(*r1), RX(7), RY(-4), RZ(-70)), r1, 'Body', 'turn', (0, 0, 1), (0, 360), '最大的一圈：十段光块从大到小拖成彗尾；一格一格地跳着转'))
    r2 = (0, 0.0, 0.556); ar = arc(0.596, rec(0.022, 0.040), 40, 322, 26, GA) + plate(arrow2d(0.14, 0.056, 0.016, 0.115), 0.040, 0.006, GA).at(RZ(322), T(0.596, 0, 0))
    parts.append(Part('A_Ring2', ar.at(T(*r2), RX(4), RY(2), RZ(259)), r2, 'Body', 'turn', (0, 0, 1), (0, 360), '进度圆弧，头上是箭头，和大环反着转；停下时缺口正好对着肚子上的进度条'))
    r3 = (0, 0, 0.965); dots = Geo()
    for i in range(8): f = i / 7; dots += gem(0.030 - 0.020 * f, 0.034 - 0.022 * f, 5, 0.3, (GB, GB, GB) if i == 0 else (GA, GA, GA)).at(RZ(45 * i), T(0.170, 0, 0))
    parts.append(Part('A_Ring3', dots.at(T(*r3), RX(8)), r3, 'Body', 'turn', (0, 0, 1), (0, 360), '头顶的小圈'))
    hg = Geo()
    for s in (-1, 1): hg += lathe([(0.054, 0.0), (0.058, 0.008), (0.050, 0.016)], 9, '#FFB84D', cap0=True).at(T(0, 0, 0.074 * s), SC(1, 1, s)); hg += lathe([(0.009, 0.0), (0.024, 0.026), (0.042, 0.052), (0.042, 0.072)], 8, GL, cap0=False, cap1=False).at(SC(1, 1, s))
    hg += lathe([(0.0, -0.066), (0.038, -0.066), (0.030, -0.048), (0.0, -0.024)], 8, GB) + lathe([(0.0, 0.004), (0.022, 0.030), (0.0, 0.034)], 8, GB)
    for i in range(3): a = TAU * i / 3 + 0.5; hg += tube([(0.049 * math.cos(a), 0.049 * math.sin(a), -0.076), (0.049 * math.cos(a), 0.049 * math.sin(a), 0.076)], 0.0055, 4, '#FFB84D', None)
    ph = (0, 0, 0.950); parts.append(Part('A_Hourglass', hg.at(T(*ph), RY(9)), ph, 'Body', 'turn', (0, 1, 0), (0, 180), '头顶的沙漏，漏完翻个面'))
    atk = {'Body': (16, 0, 0, 0, -0.10, 0.09), 'A_Ring1': (0, 0, 40, 0, -0.10, 0.06, 1.25), 'A_Ring2': (6, 0, -6, 0, -0.02, 0.02, 1.12), 'A_Ring3': (0, 0, 20, 0, 0, 0.05, 1.2), 'A_LidL': (-26, 0, 0), 'A_LidR': (-26, 0, 0), 'A_ArmL': (-78, 0, 34, 0.02, 0, 0.04), 'A_ArmR': (-78, 0, -34, -0.02, 0, 0.04),
           'A_FootL': (-32, 0, 0, 0.02, -0.06, 0.02), 'A_FootR': (12, 0, 0, 0, 0.04, -0.02), 'A_Hourglass': (0, 64, 0, 0, 0, 0.06), 'A_Bubble': (0, 0, 0, 0, 0, 0, 1.5)}
    return Creature('buffer', '缓冲型', parts, {'attack': atk}, ('#66FFC9', '#FFF07A'), (1500, 4000), ink=0.0055, ao=0.18, hero=dict(eye=(-1.1, -2.95, 0.55), look=(0.02, -0.08, 0.60), lens=41), icon=dict(eye=(-0.7, -2.7, 0.72), look=(0, 0, 0.53), size=1.48, pose=None), floats=('A_Ring', 'A_Bubble', 'A_Hourglass'), notes='A_Ring* 是绕着身体的光环，A_Hourglass 坐在头顶；举手前先让光环撑开，手才不会穿过中间那道')
