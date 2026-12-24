"""静默书库：二区「目录深井」。圆筒形卡片柜墙、两条盘旋坡道、井底、木桥旋梯、升降书梯、黄铜天球仪、外圈环沟。

角度 a 用度数（东 0、逆时针），一圈展开成 255→615：255–285 南平台(0)，285–435 上行坡(0→8)，435–465 北平台(8)，465–615 下行坡的井底一头(-8)→南平台(0)。
"""
import math
import numpy as np
import level as L
import kit as K
from kit import facing, Frame, UPV
import world as W
from world import wq, vw, flat, ground, runner, medallion, drift, page_ring, portal, leaves, sliding_shelf, lever, term, note_stand, upper, R, H, MOON, COOL, WARM, yaw_of

COUNT = ('drum', 'banners', 'ramps', 'columns', 'well_floor', 'bridge', 'lift', 'orrery', 'moat', 'streets', 'cabinet', 'skirt')
CX, CY = L.WELL; RV, RI, RO = 12.0, 17.5, 18.9; ZB = -2.37; Z0, Z1 = -8.0, 14.0
def P(a, r, z): t = math.radians(a); return np.array([CX + r * math.cos(t), CY + r * math.sin(t), z])
def P2(a, r): t = math.radians(a); return (CX + r * math.cos(t), CY + r * math.sin(t))
def ramp(a):
    if a <= 285: return 0.0
    if a <= 435: return L.UP * (a - 285) / 150
    if a <= 465: return L.UP
    return L.DEEP * (615 - a) / 150 if a < 615 else 0.0
def panel(a0, a1, apo, inward=True, z=0.0):
    """筒壁的一段平板：返回 (Frame, 长)；原点在弦中点，z 朝圆心或朝外。"""
    m = (a0 + a1) / 2; t = math.radians(m); s = -1 if inward else 1; x, y = CX + apo * math.cos(t), CY + apo * math.sin(t); return facing(x, y, z, math.degrees(math.atan2(s * math.cos(t), s * math.sin(t)))), 2 * apo * math.tan(math.radians((a1 - a0) / 2))
SECT = [(260, 280, 'S')] + [(280 + 14 * i, 294 + 14 * i, 'arc') for i in range(5)] + [(350, 370, 'E')] + [(370 + 14 * i, 384 + 14 * i, 'shut') for i in range(5)] + [(440, 460, 'N'), (460, 460 + 160 / 11, 'shut')] + [(460 + 160 / 11 * i, 460 + 160 / 11 * (i + 1), 'arc') for i in range(1, 11)]
def zout(a):
    """筒外在这个方向上从多高开始看得见。"""
    a %= 360; return 5.6 if 112 <= a < 180 else 0.0 if 180 <= a < 292 else -8.0

def skirt(g, pts, rng, h=.40, t=.09, strip='wood', back=.08):
    """沿折线的踢脚：盖住坡面和墙的交线。pts 自左向右（从走道一侧看墙）。"""
    for p, q in zip(pts, pts[1:]):
        p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; n = np.array([d[1], -d[0], 0]); n /= np.linalg.norm(n); a, b = p + n * t, q + n * t; ln = float(np.hypot(d[0], d[1])); wq(g, [a - [0, 0, .06], b - [0, 0, .06], b + [0, 0, h], a + [0, 0, h]], g.suv(strip, ln, h, rng), 'M_Trim', (.62, .62, .96, .96)); wq(g, [a + [0, 0, h], b + [0, 0, h], q + [0, 0, h + .05] - n * back, p + [0, 0, h + .05] - n * back], g.suv('edge', ln, back + .04, rng), 'M_Trim', (1, 1, .85, .85))

def drum(w):
    """卡片柜圆筒：内壁八层抽屉，西、南两侧上半开拱廊，外壁是蓝调书架。"""
    g = w.g
    for i, (a0, a1, kind) in enumerate(SECT):
        rng = R('drum', i); F, LN = panel(a0, a1, 18.0); G, LO = panel(a0, a1, 18.4, False); m = (a0 + a1) / 2; zr = min(ramp(a0), ramp(a1)) if a0 >= 465 else 0.0 if kind == 'S' else -8.0; k0 = max(0, int((zr + 8.0) / 2.75)); fade = (1.0, .82)
        lo = {'S': 8.4, 'E': .4}.get(kind, -8 + 2.75 * k0); hi = {'arc': 5.75, 'N': 7.45}.get(kind, 12.75); zo = zout(m); zo = max(zo, lo) if kind in 'SE' else zo
        K.tall_cards(g, F, LN, lo, hi, rng, fade, tier=2.75, posts=0, pulls=.55)
        if hi - zo > .5: K.tall_rows(g, G, LO, zo, hi, rng, ('cool', 'cool', 'warm'), (.96, .8), pitch=.5, posts=3, strip='blue', tier=4.4 if hi - zo > 7 else 6, crown=False, ext=.09, below=zo + 5 if zo < 5 else 11)
        if kind == 'arc':                                                                  # 拱廊：从外面也望得见天球仪
            for Q, ln in ((F.at(0, 5.75, 0), LN), (G.at(0, 5.75, 0), LO)):
                K.arch_frame(g, Q.at(0, .35, 0), 3.3, 5.55, -.20, .50, 'brass', 8, rng, t=.17); K.spandrel(g, Q.at(0, .35, 0), 3.3, 5.55, ln + .08, 6.65, .46, 'blue', rng, 8, .17); g.box(Q, -ln / 2, ln / 2, 0, .35, -.20, .62, 'wood_l', 'ft', (.8, 1), rng)
            if i % 3 == 1: K.pot_mums(g, F.at(rng.uniform(-.8, .8), 6.1, .1), rng, .9)
            elif i % 3 == 2: K.hang_lantern(g, F.at(0, 11.5, .0), 1.6, 1.0, rng); w.lamp(F.p(0, 10.1, .3), 7, COOL, 'lantern')
        if kind != 'N':                                                                    # 檐部
            for Q, ln in ((F, LN), (G, LO)): s_ = ln + .16; g.quad(Q, (-s_ / 2, 12.75, .50), (s_ / 2, 12.75, .50), (s_ / 2, 13.4, .50), (-s_ / 2, 13.4, .50), g.suv('frieze', s_, .65, rng), ao=.95); g.quad(Q, (-s_ / 2, 13.4, .50), (s_ / 2, 13.4, .50), (s_ / 2, 13.85, .80), (-s_ / 2, 13.85, .80), g.suv('crown', s_, .5, rng), ao=(.8, .8, 1, 1)); g.quad(Q, (-s_ / 2, 13.85, .80), (s_ / 2, 13.85, .80), (s_ / 2, 14.0, .80), (-s_ / 2, 14.0, .80), g.suv('brass', s_, .15, rng)); g.quad(Q, (-s_ / 2, 14.0, .80), (s_ / 2, 14.0, .80), (s_ / 2, 14.0, -.20), (-s_ / 2, 14.0, -.20), g.suv('wood', s_, 1.0, rng), ao=.95)
        # 每个折角一根通高的立柱
        zz = {'S': 0.0}.get(kind, ramp(a0) if a0 >= 465 else -8.0); g.lathe(facing(*P2(a0, 17.62), 0, 0), [(.24, zz), (.20, zz + .5), (.17, zz + .7), (.17, 12.6), (.26, 12.8)], 6, 'wood_l', ao=(.7, 1, 1), vert=True); g.lathe(facing(*P2(a0, 18.86), 0, 0), [(.26, max(zo, zout(a0))), (.17, max(zo, zout(a0)) + .8), (.17, 12.6), (.28, 12.8)], 6, 'blue', ao=(.7, 1, 1), vert=True)
        if i % 2 == 0 and kind != 'N': K.post_lantern(g, facing(*P2(a0, 18.2), 14.0, 0), rng, 1.7)
        # 碰撞体
        C_, LC = panel(a0, a1, 18.17); hw = LC / 2 + .12
        if kind == 'S': [w.fbox(C_, *sorted((s * 2.55, s * hw)), 0, 14, -.75, .72) for s in (-1, 1)]; w.fbox(C_, -2.55, 2.55, 7.2, 14, -.75, .72, 'fbd')
        elif kind == 'E': [w.fbox(C_, *sorted((s * 2.55, s * hw)), -8, 14, -.75, .72) for s in (-1, 1)]; w.fbox(C_, -2.55, 2.55, -.8, 14, -.75, .72, 'fbd')
        elif kind == 'N': [w.fbox(C_, *sorted((s * 2.55, s * hw)), -8, 16, -.75, .72) for s in (-1, 1)]; w.fbox(C_, -2.55, 2.55, -8, 7.9, -.75, .72, 'fb')
        else: w.fbox(C_, -hw, hw, -8, 14, -.75, .72, 'fbt')
    rng = R('drum'); F, _ = panel(260, 280, 18.2, False); portal(w, F, 'cards', thick=1.4, col=False, lights=False, key='Sdoor', low=0); F, _ = panel(350, 370, 18.2, True, -8.0); portal(w, F, 'cards', thick=1.4, col=False, lights=False, key='Edoor', low=0); F, _ = panel(440, 460, 18.2, True, 8.0); portal(w, F, 'cards', thick=1.4, col=False, lights=False, key='Ndoor', low=0)
    for a, z, inn in ((262.2, 0, 0), (277.8, 0, 0), (352, -8, 1), (368, -8, 1), (442, 8, 1), (458, 8, 1), (352, -8, 0), (368, -8, 0)): r = 17.42 if inn else 18.98; t = math.radians(a); s = -1 if inn else 1; F = facing(*P2(a, r), z, math.degrees(math.atan2(s * math.cos(t), s * math.sin(t)))); K.sconce(g, F, 3.3, .08); w.lamp(F.p(0, 3.4, .5), 6.5, COOL)
    # 南门上方：停在三点整的大钟
    F, _ = panel(260, 280, 18.0, False); q = g.art('clock')
    for z, G in ((1.0, F), (.68, panel(260, 280, 18.0)[0])): D = G.at(0, 10.4, z); u = g.art('clock'); n = 20; mx, my, hx, hy = (u[0] + u[2]) / 2, (u[1] + u[3]) / 2, (u[2] - u[0]) / 2 * .98, (u[3] - u[1]) / 2 * .98; [g.quad(D, (0, 0, 0), *[(1.5 * math.cos(2 * math.pi * (i + k) / n), 1.5 * math.sin(2 * math.pi * (i + k) / n), 0) for k in range(3)], ((mx, my), *[(mx + hx * math.cos(2 * math.pi * (i + k) / n), my + hy * math.sin(2 * math.pi * (i + k) / n)) for k in range(3)])) for i in range(0, n, 2)]; g.lathe(Frame(D.o, D.x, D.z, D.y * -1), [(1.80, -.45), (1.80, .10), (1.62, .18), (1.46, .02)], 20, 'brass', ao=(.8, 1))

def band(g, a0, a1, r0, r1, zf, n, uvf, mat, ao=(1, 1), up=True, off=0.0):
    """环形条带：角度 a0→a1，半径 r0→r1，高度 zf(a)。"""
    A = np.linspace(a0, a1, n + 1)
    for p, q in zip(A, A[1:]):
        V = [P(p, r0, zf(p) + off), P(p, r1, zf(p) + off), P(q, r1, zf(q) + off), P(q, r0, zf(q) + off)]; U = [uvf(p, r0), uvf(p, r1), uvf(q, r1), uvf(q, r0)]; O = (ao[0], ao[1], ao[1], ao[0])
        if not up: V, U, O = V[::-1], U[::-1], O[::-1]
        wq(g, V, U, mat, O)

def banners(w):
    """井壁上垂下的菊花长幡，两边各一盏暖灯：一片蓝里隔一段有一处暖色。"""
    g = w.g; k = 160 / 11
    for a0, a1, z0, z1 in ((370, 384, 8.1, 12.4), (398, 412, 9.3, 12.4), (384, 398, -3.4, 3.4), (412, 426, -3.4, 4.4), (294, 308, -5.0, -.9), (322, 336, -4.8, .4), *((460 + k * i, 460 + k * (i + 1), b, 4.9) for i, b in ((2, -2.6), (4, -1.5), (6, -.3), (8, 1.4)))):
        rng = R('幡', a0); F, _ = panel(a0, a1, 18.0); u = g.art('banner'); n = 6; hw = .92; ym = z0 + 2.62
        for i in range(n):
            x = [-hw + 2 * hw * j / n for j in (i, i + 1)]; z = [.60 + (.05 if j % 2 else 0) for j in (i, i + 1)]; ua, ub = [u[0] + (u[2] - u[0]) * j / n for j in (i, i + 1)]; g.quad(F, (x[0], z0, z[0]), (x[1], z0, z[1]), (x[1], min(ym, z1), z[1]), (x[0], min(ym, z1), z[0]), (ua, u[1], ub, u[3])); g.tri(F, (x[0], z0, z[0]), ((x[0] + x[1]) / 2, z0 - .22, z[0]), (x[1], z0, z[1]), g.suv('brass', .1, .1, rng))
            if z1 > ym + .2: g.quad(F, (x[0], ym, z[0]), (x[1], ym, z[1]), (x[1], z1, z[1]), (x[0], z1, z[0]), g.suv('wine', z1 - ym, x[1] - x[0], rng), ao=(1, 1, .84, .84))
        if z1 > ym + .2: [g.box(F, *sorted((s * hw, s * (hw - .07))), ym, z1, .60, .67, 'brass', 'flr', .95, rng) for s in (-1, 1)]
        g.tube([F.p(-hw - .16, z1 + .03, .63), F.p(hw + .16, z1 + .03, .63)], .045, 6, 'brass')
        for s in (-1, 1): K.sconce(g, F.at(s * 1.50, 0, 0), (z0 + z1) / 2, .455)
        w.lamp(F.p(0, (z0 + z1) / 2 + .3, 1.5), 6.5, WARM)

def ramps(w):
    g = w.g; rng = R('ramps'); k = FS = 2.8; arc = lambda a: math.radians(a) * 15.0; uw = lambda a, r: (r / FS, arc(a) / FS); u0, u1 = g.a['carpet']['cool']; uc = lambda a, r: (u0 + (u1 - u0) * (.003 + .994 * (r - 13.8) / 2.4), -arc(a) / 6.4)
    for a0, a1, n in ((285, 435, 30), (465, 615, 30)):
        zf = ramp if a0 == 285 else (lambda a: L.DEEP * (615 - a) / 150)
        for r0, r1, ao in ((12.0, 12.6, (.82, .97)), (12.6, 13.8, (.97, 1)), (16.2, 16.9, (1, .9)), (16.9, 17.8, (.9, .5))): band(g, a0, a1, r0, r1, zf, n, uw, 'M_FloorWood', ao)
        band(g, a0, a1, 13.8, 16.2, zf, n, uc, 'M_Carpet', off=.012)
    for a0, a1, z, nn in ((255, 285, 0.0, 6), (435, 465, 8.0, 6)):                              # 两处平台
        ud = lambda a, r: (P2(a, r)[0] / 3.5, P2(a, r)[1] / 3.5)
        for r0, r1, ao in ((12.0, 13.0, (.82, 1)), (13.0, 16.5, (1, 1)), (16.5, 17.8, (1, .72))): band(g, a0, a1, r0, r1, lambda a: z, nn, ud, 'M_FloorDeep', ao)
    flat(g, [(39.4, 26.4), (44.6, 26.4), (44.6, 28.6), (39.4, 28.6)], .006, 'M_FloorDeep', .85)
    # 内侧封板、坡底、挑梁
    for a0, a1, n in ((255, 285, 6), (285, 435, 30), (435, 465, 6), (465, 615, 30)):
        A = np.linspace(a0, a1, n + 1); zf = (lambda a: L.DEEP * (615 - a) / 150) if a0 == 465 else ramp
        for p, q in zip(A, A[1:]):
            zp, zq = zf(p), zf(q); vb = -8.0; a, b = P2(q, 12.0), P2(p, 12.0); lp, lq = max(vb, zp - .60), max(vb, zq - .60); vw(g, a, b, lq, zq + .02, 'blue', rng, (.8, .8, 1, 1), z0b=lp, z1b=zp + .02) if zq - lq > .05 or zp - lp > .05 else None; a2, b2 = P2(q, 11.93), P2(p, 11.93)
            wq(g, [(*a2, zq - .04), (*b2, zp - .04), (*b2, zp + .05), (*a2, zq + .05)], g.suv('brass', 1.04, .09, rng), 'M_Trim'); wq(g, [(*a2, zq + .05), (*b2, zp + .05), (*P2(p, 12.25), zp + .05), (*P2(q, 12.25), zq + .05)], g.suv('brass', 1.04, .3, rng), 'M_Trim')
            if a0 in (285, 435): wq(g, [P(p, 12.0, zp - .60), P(q, 12.0, zq - .60), P(q, 17.7, zq - .60), P(p, 17.7, zp - .60)], g.suv('wood', 1.3, 5.6, rng), 'M_Trim', (.85, .85, .6, .6))
    for a in list(np.arange(292.5, 460, 15)):                                                # 坡道下的牛腿
        z = ramp(a) - .60; F = facing(*P2(a, 14.8), z, 90 - a + 0); g.box(F, -.14, .14, -.34, 0, -2.75, 2.75, 'wood_l', 'lrd', (.75, .85), rng); q = P(a, 17.4, z - 1.7); g.tube([q, P(a, 16.6, z - .85), P(a, 15.4, z - .36)], [.13, .12, .10], 5, 'wood', ao=(.75, .9))
    # 西侧坡道下面的实心挡墙：也是卡片柜
    A = np.linspace(465, 645, 37)
    for p, q in zip(A, A[1:]):
        zp, zq = [(L.DEEP * (615 - a) / 150 if a < 615 else 0.0) - .60 for a in (p, q)]
        if max(zp, zq) < -7.9: continue
        zp, zq = max(zp, -8.0), max(zq, -8.0); r = 12.06; s = math.radians(1) * r / 2.88; uu = lambda a: -a * s; vv = lambda z: (z + 8) / 2.72; wq(g, [(*P2(q, r), -8), (*P2(p, r), -8), (*P2(p, r), zp), (*P2(q, r), zq)], [(uu(q), 0), (uu(p), 0), (uu(p), vv(zp)), (uu(q), vv(zq))], 'M_Cards', (.62, .62, .92, .92))
    for a in np.arange(495, 646, 15):
        z = (L.DEEP * (615 - a) / 150 if a < 615 else 0.0) - .55
        if a % 360 in (285,): continue
        F = facing(*P2(a, 12.06), 0, -90 - a); K.pilaster(g, F, 0, .42, -8, z, 'wood', 0, .10, (.7, .95), 0, rng)
    skirt(g, [P(a, 12.06, -8.0) for a in np.linspace(645, 480, 34)], rng, .35, .12, strip='wood_d')
    F = facing(*P2(285, 14.8), -8, -285); K.tall_cards(g, F.at(0, 0, -.45), 5.8, 0, 7.4, rng, (.8, .95), tier=2.47, posts=2, pulls=1)   # 南平台东端的端墙
    # 坡道外缘踢脚
    A = [a for a in np.linspace(285, 435, 26)]; skirt(g, [P(a, 17.42, ramp(a)) for a in A[::-1]], rng, back=.28); A = np.linspace(465, 615, 26); skirt(g, [P(a, 17.42, L.DEEP * (615 - a) / 150) for a in A[::-1]], rng, back=.28)
    # 栏杆
    rail = [(255, 285, 4), (285, 435, 20), (435, 465, 4), (465, 563, 13), (578, 615, 5)]
    for a0, a1, n in rail:
        A = np.linspace(a0, a1, n + 1)
        for i, (p, q) in enumerate(zip(A, A[1:])):
            zf = (lambda a: L.DEEP * (615 - a) / 150) if a0 >= 465 else ramp; pp, qq = P(p, 12.18, zf(p) + .03), P(q, 12.18, zf(q) + .03); K.balustrade(g, pp, qq, rng, gap=.42, style='brass', ends=(i % 3 == 0, i == n - 1))
            for r_, f in ((12.30, 1), (12.02, -1)): x, y = P(p, r_, zf(p) - .1), P(q, r_, zf(q) - .1); up = np.array([0, 0, 1.25]); w.cq([y, x, x + up, y + up] if f < 0 else [x, y, y + up, x + up])
    K.balustrade(g, P(465, 12.3, 8.0), P(465, 17.4, 8.0), rng, gap=.42, style='brass'); a, b = P(464.7, 12.0, 7.9), P(464.7, 17.6, 7.9); w.cq([b, a, a + [0, 0, 1.3], b + [0, 0, 1.3]]) ; a, b = P(465.6, 12.0, 7.9), P(465.6, 17.6, 7.9); w.cq([a, b, b + [0, 0, 1.3], a + [0, 0, 1.3]])
    # 坡道碰撞面
    for a0, a1, n in ((254, 286, 4), (285, 435, 20), (434, 466, 4), (465, 615, 20)):
        A = np.linspace(a0, a1, n + 1); zf = (lambda a: L.DEEP * (615 - a) / 150) if a0 == 465 else (lambda a: 0.0) if a0 == 254 else (lambda a: 8.0) if a0 == 434 else ramp
        for p, q in zip(A, A[1:]):
            w.cq([P(p, 11.9, zf(p)), P(p, 18.3, zf(p)), P(q, 18.3, zf(q)), P(q, 11.9, zf(q))])
            if a0 in (285, 434): w.cq([P(p, 11.9, zf(p) - .6), P(q, 11.9, zf(q) - .6), P(q, 18.3, zf(q) - .6), P(p, 18.3, zf(p) - .6)])      # 坡底也要挡住镜头
    A = np.linspace(465, 645, 25)
    for p, q in zip(A, A[1:]): zp, zq = [(L.DEEP * (615 - a) / 150 if a < 615 else 0.0) for a in (p, q)]; w.cq([(*P2(q, 11.95), -8.1), (*P2(p, 11.95), -8.1), (*P2(p, 11.95), zp), (*P2(q, 11.95), zq)])
    a, b = P2(285.3, 11.9), P2(285.3, 18.0); w.cq([(*a, -8), (*b, -8), (*b, 0), (*a, 0)])

def columns(w):
    """环井八根通高柱、柱头圈和收向中央的八根肋：天球仪就吊在肋心。"""
    g = w.g; rng = R('cols')
    for k in range(8):
        a = 15 + 45 * k; aa = a if a >= 255 else a + 360; x, y = P2(a, 11.98); z0 = -8.0; F = facing(x, y, 0, 0); top = 13.3
        g.lathe(F, [(.55, -8), (.55, -7.5), (.36, -7.2), (.30, -6.9), (.27, top - .9)], 8, 'pilaster', ao=(.65, .95, 1, 1), vert=True); g.lathe(F, [(.27, top - .9), (.36, top - .8), (.32, top - .65), (.56, top)], 8, 'brass', ao=(1, .9))
        for z in (-5.2, 5.6, 9.0): g.lathe(F, [(.29, z), (.36, z + .08), (.29, z + .16)], 8, 'brass')
        w.ccyl(x, y, .42, -8, 14.1, 6, False); A_ = facing(*P2(a, 14.9), 13.45, 90 - a); g.box(A_, -.16, .16, 0, .45, -2.8, 2.8, 'wood', 'lrtd', (.85, 1), rng)
        T = [P(a, 12.0 * math.cos(t * math.pi / 2) + 1.2 * (1 - math.cos(t * math.pi / 2)), 14.0 + 5.4 * math.sin(t * math.pi / 2)) for t in np.linspace(0, 1, 8)]; g.tube(T, [.20, .18, .16, .15, .14, .13, .12, .12], 5, 'brass')
        if a not in (285, 240): K.sconce(g, facing(x, y, 0, (90 - a) % 360).at(0, 0, 0), {0: 0}.get(k, (ramp(aa) if aa < 465 else L.DEEP * (615 - aa) / 150)) + 2.9, .27); w.lamp(P(a, 13, (ramp(aa) if aa < 465 else L.DEEP * (615 - aa) / 150) + 2.9), 6.5, COOL)
    C_ = facing(CX, CY, 0, 0); g.lathe(C_, [(11.62, 14.1), (11.62, 13.3)], 32, 'frieze', ao=(1, .85)); g.lathe(C_, [(11.62, 13.3), (12.36, 13.3)], 32, 'wood_d', ao=(.7, .7)); g.lathe(C_, [(12.36, 13.3), (12.36, 14.1)], 32, 'frieze', ao=(.85, 1)); g.lathe(C_, [(12.36, 14.1), (11.62, 14.1)], 32, 'brass')
    zt = 14.0 + 5.4; g.lathe(C_, [(0, zt - .25), (1.35, zt - .15), (1.45, zt + .05), (1.2, zt + .30), (.4, zt + .5), (.3, zt + 1.2), (.0, zt + 1.7)], 12, 'brass'); g.band(C_.at(0, 17.9, 0), 7.1, .16, .16, 32); g.tube([(CX, CY, zt - .2), (CX, CY, 12.0)], .07, 6, 'brass')

def well_floor(w):
    g = w.g; rng = R('well'); n = 32; ctr = facing(CX, CY, -8, 0); f = lambda x, z: (x / 3.5, z / 3.5)
    for r0, r1, ao in ((0, 8, (1, 1)), (8, 11, (1, .95)), (11, 12.1, (.95, .72))): g.disc(ctr, r1, 0, n, 'M_FloorDeep', uvfn=f, r0=r0, ao=ao)
    band(g, 285, 465, 11.85, 16.2, lambda a: -8.004, 18, lambda a, r: tuple(v / 3.5 for v in P2(a, r)), 'M_FloorDeep'); band(g, 285, 465, 16.2, 18.2, lambda a: -8.004, 18, lambda a, r: tuple(v / 3.5 for v in P2(a, r)), 'M_FloorDeep', (1, .5)); medallion(g, CX, CY, -7.984, 5.0, 20); g.lathe(ctr, [(8.2, .012), (8.05, .012)], 32, 'brass')
    for a, r, yw in ((137, 8.6, 0), (176, 8.6, 0), (20, 8.2, 90)): F = facing(*P2(a, r), -8, 270 - a + yw); cabinet(w, F, rng)
    for a in (398, 330, 415): F = facing(*P2(a, 16.55), -8, 270 - a); k = R('wf', a); (K.cart(g, F, k), w.fbox(F, -.6, .6, 0, 1.2, -.3, .3)) if a == 330 else (K.table(g, F, 1.7, .7, rng=k), K.banker(g, F.at(.5, .784, 0), k, 1.2), K.open_book(g, F.at(-.2, .784, .05), .5, .34, k), K.chair(g, F.at(-.1, 0, .85, yaw=170), k), w.fbox(F, -.9, .9, 0, 1.0, -.4, 1.05), w.lamp(F.p(.5, 1.4, .2), 5.5, '#E9FFD8'))
    for a in (302, 318, 385, 425, 445): F = facing(*P2(a, 17.0), -8, 270 - a); K.book_stack(g, F, 8, R('bs', a)); K.book_stack(g, F.at(.45, 0, .1), 4, R('bt', a)); w.fbox(F, -.25, .68, 0, .7, -.3, .3)
    for _ in range(26): a, r = rng.uniform(0, 360), rng.uniform(5.5, 11.4); K.sheet(g, facing(*P2(a, r), -7.988, rng.uniform(0, 360)), .22, .15, rng, rng.choice(('letter', 'letter2', 'note1', 'note4', 'note6')))
    w.cq([(23.0, 27.6, -8), (67.6, 27.6, -8), (67.6, 70.6, -8), (23.0, 70.6, -8)]); w.cq([(59.0, 20.4, -8), (67.6, 20.4, -8), (67.6, 27.6, -8), (59.0, 27.6, -8)]); w.cq([(17.0, 60.0, -8), (23.0, 60.0, -8), (23.0, 70.6, -8), (17.0, 70.6, -8)])
    w.lamp((CX, CY, -4.5), 9, COOL); w.spot('look_well', 'look', '井底仰望天球仪', (42.0, 50.5, -8), 180)

def cabinet(w, F, rng):
    """独立的双面卡片柜，柜顶有灯和翻开的抽屉。"""
    g = w.g; g.cbox(F, -1.2, 1.2, 0, .14, -.48, .48, .02, 'wood_d', ao=(.55, .8), rng=rng)
    for q in (0, 180): K.drawers(g, F.at(yaw=q), -1.08, 1.08, .14, 1.16, .42, rng, (.8, 1), pulls=1)
    for sg in (-1, 1): G = F.at(sg * 1.08, 0, 0, yaw=90 * sg); g.quad(G, (-.42, .14, 0), (.42, .14, 0), (.42, 1.16, 0), (-.42, 1.16, 0), g.suv('blue', .84, 1.02, rng), ao=(.75, .75, 1, 1))
    g.cbox(F, -1.2, 1.2, 1.16, 1.24, -.50, .50, .02, 'wood_l', bottom=True, rng=rng, edge='brass'); K.banker(g, F.at(.7, 1.24, 0), rng, 1.2); K.book_stack(g, F.at(-.6, 1.24, .05), 4, rng); K.open_book(g, F.at(.05, 1.24, .08, yaw=14), .5, .34, rng); w.fbox(F, -1.2, 1.2, 0, 1.24, -.5, .5); w.lamp(F.p(.7, 1.8, .3), 6, '#E9FFD8')

def bridge(w):
    """井底的旋梯接一座木桥，回到下行坡的半腰。"""
    g = w.g; rng = R('bridge'); S = (47.5, 38.2); n = 34; dz = (ZB + 8) / n; da = 540 / n; Q = lambda a, r, z: (S[0] + r * math.cos(math.radians(a)), S[1] + r * math.sin(math.radians(a)), z); r0, r1 = .20, 2.25
    g.lathe(facing(*S, -8, 0), [(.42, 0), (.40, .10), (.17, .22), (.16, 7.0), (.24, 7.1), (0, 7.5)], 8, 'brass')
    for i in range(n):
        a, b = -90 + da * i, -90 + da * (i + 1); z = -8 + dz * (i + 1); wq(g, [Q(a, r0, z), Q(a, r1, z), Q(b, r1, z), Q(b, r0, z)], g.suv('wood_l', 2.0, .6, rng), 'M_Trim', (.85, 1, 1, .85)); wq(g, [Q(a, r0, z - dz - .05), Q(a, r1, z - dz - .05), Q(a, r1, z), Q(a, r0, z)], g.suv('wood', 2.0, .2, rng), 'M_Trim', .8)
        wq(g, [Q(a, r1, z - .34), Q(b, r1, z - .20), Q(b, r1, z + .03), Q(a, r1, z + .03)], g.suv('brass', .6, .3, rng), 'M_Trim'); wq(g, [Q(a, r0, z - .16), Q(b, r0, z + dz - .16), Q(b, r1, z + dz - .16), Q(a, r1, z - .16)], g.suv('wood', 2.0, .6, rng), 'M_Trim', .78)     # 底面首尾相接，从下面看不到缝
        g.tube([Q(a + da / 2, r1 - .05, z), Q(a + da / 2, r1 - .05, z + 1.0)], .016, 3, 'brass')
    g.tube([Q(a, r1 - .05, -8 + (a + 90) / 540 * (ZB + 8) + 1.05) for a in np.linspace(-90, 450, 38)], .04, 5, 'brass')
    for a in (-90, 450): z = -8 if a < 0 else ZB; F = facing(*Q(a, r1 - .05, z), 0); g.lathe(F, [(.10, 0), (.07, .08), (.055, 1.05), (.10, 1.14), (0, 1.26)], 7, 'brass')
    A = np.linspace(-90, 450, 37); h_ = lambda a: -8 + (a + 90) / 540 * (ZB + 8)
    for p, q in zip(A, A[1:]):
        for ra, rb in ((.18, 1.0), (1.0, r1 + .1)): w.cq([Q(p, ra, h_(p)), Q(p, rb, h_(p)), Q(q, rb, h_(q)), Q(q, ra, h_(q))])
        lo = (lambda a: -8.0) if h_(q) < -5.6 else (lambda a: h_(a) - .1)
        w.cq([Q(p, r1, lo(p)), Q(q, r1, lo(q)), Q(q, r1, h_(q) + 1.15), Q(p, r1, h_(p) + 1.15)]); w.cq([Q(q, r1 - .06, h_(q) - .05), Q(p, r1 - .06, h_(p) - .05), Q(p, r1 - .06, h_(p) + 1.15), Q(q, r1 - .06, h_(q) + 1.15)])
    w.ccyl(*S, .2, -8, -1.0, 6, False)
    # 木桥：末端一小段跟着坡面拧过去
    ya, yb = 38.22, 40.70; xe = lambda y: CX - math.sqrt(12.02 ** 2 - (y - CY) ** 2) - .06; ze = lambda y: L.DEEP * (255 - math.degrees(math.atan2(y - CY, xe(y) - CX)) % 360) / 150
    def pt(t, y): x = 47.5 + (xe(y) - 47.5) * t; f = max(0, (t - .80) / .20); f = f * f * (3 - 2 * f); return np.array([x, y, ZB + (ze(y) + .015 - ZB) * f])
    m = 26; T = np.linspace(0, 1, m + 1)
    for i in range(m):
        for y0, y1 in ((ya, (ya + yb) / 2), ((ya + yb) / 2, yb)):
            p = [pt(T[i], y0), pt(T[i + 1], y0), pt(T[i + 1], y1), pt(T[i], y1)]; wq(g, [p[3], p[2], p[1], p[0]], ([(i * .37 % 1, g.st['wood_l' if i % 3 else 'wood'][0] + .001), (i * .37 % 1, g.st['wood_l' if i % 3 else 'wood'][1] - .001), (i * .37 % 1 + .31, g.st['wood_l' if i % 3 else 'wood'][1] - .001), (i * .37 % 1 + .31, g.st['wood_l' if i % 3 else 'wood'][0] + .001)]), 'M_Trim', 1.0 if i % 2 else .94)
    for i in range(m):
        a, b = pt(T[i], (ya + yb) / 2), pt(T[i + 1], (ya + yb) / 2); wq(g, [(b[0], ya, b[2] - .12), (b[0], yb, b[2] - .12), (a[0], yb, a[2] - .12), (a[0], ya, a[2] - .12)], g.suv('wood_d', 2.4, .6, rng), 'M_Trim', .65)
    for y, sg in ((ya, -1), (yb, 1)):
        for i in range(0, m, 2): a, b = pt(T[i], y), pt(T[min(m, i + 2)], y); a, b = (a, b) if sg > 0 else (b, a); vw(g, (b[0], b[1] + sg * .04), (a[0], a[1] + sg * .04), b[2] - .42, b[2] + .03, 'wood', rng, (.8, .8, 1, 1), z0b=a[2] - .42, z1b=a[2] + .03); vw(g, (a[0], a[1]), (b[0], b[1]), a[2] - .42, a[2] - .11, 'wood_d', rng, .7, z0b=b[2] - .42, z1b=b[2] - .11)
        K_ = [0.02, .28, .54, .80, .97]
        for i, (s, t) in enumerate(zip(K_, K_[1:])): K.balustrade(g, pt(s, y - sg * .08) + [0, 0, .02], pt(t, y - sg * .08) + [0, 0, .02], rng, gap=.5, style='wood', ends=(True, i == 3))
        g.tube([pt(t, y) + [0, -sg * .35, -.35 - 1.7 * math.sin(math.pi * min(1, t / .97))] for t in np.linspace(0, .97, 11)], .11, 5, 'wood', ao=(.8, .8))
        for s, t in zip(np.linspace(0, .985, 7), np.linspace(0, .985, 7)[1:]):
            a, b = pt(s, y - sg * .06), pt(t, y - sg * .06); up = np.array([0, 0, 1.2]); q = [a, b, b + up, a + up]; w.cq(q if sg < 0 else q[::-1]) ; q = [a + [0, sg * .1, 0], b + [0, sg * .1, 0], b + up + [0, sg * .1, 0], a + up + [0, sg * .1, 0]]; w.cq(q[::-1] if sg < 0 else q)
    for i in range(0, 11):
        t0, t1 = i / 11, (i + 1) / 11; w.cq([pt(t0, yb), pt(t1, yb), pt(t1, ya), pt(t0, ya)])
    for t in (.27, .55): 
        p = pt(t, 39.46); [g.tube([(p[0], y, p[2] - 1.6), (p[0], y + (y - 39.46) * .25, -8)], .12, 5, 'wood', ao=(.85, .6)) for y in (38.6, 40.3)]; g.box(facing(p[0], 39.46, p[2] - 1.75, 90), -1.1, 1.1, 0, .22, -.11, .11, 'wood_l', 'fbtd', .9, rng); [w.ccyl(p[0], y + (y - 39.46) * .2, .2, -8, -5.5, 6, False) for y in (38.6, 40.3)]
    for t in (.1, .5): p = pt(t, ya); K.post_lantern(g, facing(p[0], p[1] + .08, p[2] + 1.18, 0), rng, .9); w.lamp((p[0], 39.4, p[2] + 1.6), 6)
    # 旋梯口到桥面补一小块
    w.cq([(47.7, 38.25, ZB), (47.7, 40.6, ZB), (46.9, 40.6, ZB), (46.9, 38.25, ZB)])

def lift(w):
    """升降书梯：满载书的黄铜笼子，沿两根导轨慢慢上下。"""
    g = w.g; rng = R('lift'); x, y = P2(47, 10.4); F = facing(x, y, 0, 270 - 47); 
    for sg in (-1, 1): g.box(F, sg * .92 - .06, sg * .92 + .06, -8, 15.2, -.08, .08, 'brass', 'fblr', 1, rng)
    g.lathe(facing(x, y, -8, 0), [(1.55, 0), (1.55, .32), (1.42, .42), (0, .42)], 14, 'stone', ao=(.65, 1)); g.band(facing(x, y, -6.95, 0), 1.46, .08, .06, 14); [g.tube([(x + 1.43 * math.cos(t), y + 1.43 * math.sin(t), -7.6), (x + 1.43 * math.cos(t), y + 1.43 * math.sin(t), -6.95)], .03, 4, 'brass') for t in np.arange(0, 6.2, .7854)]; w.ccyl(x, y, 1.55, -8, 15, 10)
    g.box(F, -1.1, 1.1, 15.1, 15.5, -.22, .22, 'wood', 'fblrtd', (.85, 1), rng); T = P(60, 11.9, 14.0); g.tube([F.p(0, 15.3, 0), P(47, 11.9, 14.05)], .13, 5, 'wood')
    with g.on('A_BookLift', (x, y, -7.5)):
        G = F.at(0, -7.5, 0); g.cbox(G, -.80, .80, 0, .14, -.70, .70, .03, 'wood_l', bottom=True, rng=rng, edge='brass'); g.cbox(G, -.86, .86, 2.30, 2.46, -.76, .76, .03, 'wood', bottom=True, rng=rng, edge='brass'); g.lathe(G, [(.62, 2.46), (.40, 2.78), (.10, 2.92), (.08, 3.1), (0, 3.2)], 8, 'brass')
        for a in (-.74, .74):
            for b in (-.64, .64): g.box(G, a - .045, a + .045, .14, 2.30, b - .045, b + .045, 'brass', 'fblr', 1, rng)
        for lv, rw in ((.14, 1), (.84, 5), (1.54, 9)):
            if lv > .2: g.box(G, -.70, .70, lv - .04, lv, -.60, .60, 'edge', 'fbtd', .9, rng)
            for q in (0, 180): Q = G.at(0, lv, 0, yaw=q); u = rng.random(); hh = .46; g.quad(Q, (-.70, 0, .34), (.70, 0, .34), (.70, hh, .34), (-.70, hh, .34), (u, 1 - (rw + 1) * K.RPX / K.TEX + 1.5 / K.TEX, u + 1.4 / (hh / K.RPX * K.TEX), 1 - rw * K.RPX / K.TEX - 1 / K.TEX), 'M_Books', .95); g.quad(Q, (-.70, hh, .34), (.70, hh, .34), (.70, hh, 0), (-.70, hh, 0), g.suv('pages', 1.4, .34, rng), ao=(1, 1, .7, .7))
        for sg in (-1, 1): Q = G.at(sg * .70, 0, 0, yaw=90 * sg); g.quad(Q, (-.34, .14, 0), (.34, .14, 0), (.34, 2.3, 0), (-.34, 2.3, 0), g.suv('wood', .68, 2.1, rng), ao=.85)
        K.lantern_body(g, G.at(0, 1.62, .55), .7)
    w.mover('A_BookLift', 'slide', [0, 1, 0], 17.0, 26, 'loop')

def orrery(w):
    """井中央的黄铜天球仪：三圈环带、六颗行星、菊花形的太阳，各转各的。"""
    g = w.g; C_ = (CX, CY, 6.5); rng = R('orrery'); B = facing(*C_, 0)
    def ring(name, r, wd, tilt, sec, sgn, strip, axis):
        with g.on(name, C_):
            G = B.at(pitch=tilt[0], roll=tilt[1]); n = 56; h = wd / 2; t = .12; k = max(1, wd / g.st['blue'][2]); T = 2 * math.pi * r / 4 / k
            v0, v1, _ = g.st['blue']; g.lathe(G, [(r, -h + .07), (r, h - .07)], n, uv=(0, v0, round(T * 4) / 4 or .5, v1)); g.lathe(G, [(r - t, h - .07), (r - t, -h + .07)], n, uv=(0, v0, round(T * 4) / 4 or .5, v1), ao=(.9, .9))
            for s in (-1, 1): g.lathe(G, [(r - t, s * h - .07), (r + .05, s * h - .07), (r + .05, s * h + .07), (r - t, s * h + .07), (r - t, s * h - .07)], n, 'brass', crease=1)
            for i in range(12): a = i * math.pi / 6; g.lathe(G.at(math.cos(a) * (r + .03), 0, math.sin(a) * (r + .03)), [(0, -.13), (.13, 0), (0, .13)], 6, 'brass')
        w.mover(name, 'turn', [round(float(axis[0]), 3), round(float(axis[2]), 3), round(float(axis[1]), 3)], 360 * sgn, sec, 'loop')
    ring('A_Orrery_Outer', 5.2, .62, (78, 8), 120, 1, 'blue', (0, 0, 1)); ring('A_Orrery_Mid', 4.45, .50, (24, 0), 80, -1, 'blue', (0, 0, 1)); ring('A_Orrery_Inner', 3.6, .42, (-52, 30), 60, 1, 'blue', (0, 0, 1))
    with g.on('A_Orrery_Planets', C_):
        for i, (r, a, s, st) in enumerate(((1.75, 20, .20, 'cream'), (2.15, 150, .28, 'edge'), (2.55, 265, .24, 'iron'), (2.95, 60, .40, 'globe'), (3.15, 205, .30, 'wine'), (1.95, 310, .17, 'brass'))):
            t = math.radians(a); z = .35 * math.sin(i * 2.1); p = B.p(r * math.cos(t), z, r * math.sin(t)); g.tube([B.p(.0, z * .5 - .4 + .16 * i, 0), B.p(r * .6 * math.cos(t), z * .5 - .4 + .16 * i, r * .6 * math.sin(t)), p], .035, 4, 'brass'); prof = [(s * math.cos(q), s * math.sin(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 7)]; g.lathe(facing(*p, a), prof, 10, st if st != 'globe' else 'wood', uv=g.art('globe') if st == 'globe' else None, crease=80)
            if st == 'edge': g.band(facing(*p, a).at(pitch=24), s * 1.7, .03, .16, 14)
    w.mover('A_Orrery_Planets', 'turn', [0, 1, 0], 360, 45, 'loop')
    with g.on('A_Orrery_Sun', C_):                                                         # 太阳是一朵层层打开的菊花
        prof = [(.62 * math.cos(q), .62 * math.sin(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 7)]; g.lathe(B, prof, 12, mat='M_Glow', uv=g.uvr('glow', 'bulb'), crease=80, b=.9); u = g.uvr('glow', 'warm')
        for lay, (nn, el, ln) in enumerate(((14, 0, 1.25), (12, 32, 1.12), (12, -32, 1.12), (8, 62, .98), (8, -62, .98))):
            for i in range(nn):
                a = 2 * math.pi * (i + lay * .5) / nn; e = math.radians(el); d = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); s = np.array([-math.sin(a), math.cos(a), 0]); o = np.array(C_) + d * .58; m = np.array(C_) + d * ln * .82; q = np.array(C_) + d * ln * 1.12 + np.array([0, 0, .06]); hw = .17
                for f in (1, -1): V = [o - s * hw * .5, m - s * hw, q, m + s * hw] if f > 0 else [m + s * hw, q, m - s * hw, o - s * hw * .5]; nr = np.cross(s, d) * f; wq(g, V, ((u[0], u[1]), (u[0], u[3]), (u[2], u[3]), (u[2], u[1])) if f > 0 else ((u[2], u[1]), (u[2], u[3]), (u[0], u[3]), (u[0], u[1])), 'M_Glow', 1, None, 0, .9)
    w.mover('A_Orrery_Sun', 'turn', [0, 1, 0], -360, 70, 'loop'); g.lathe(facing(CX, CY, 0, 0), [(.0, 11.6), (.16, 11.75), (.16, 12.1), (.05, 12.3)], 8, 'brass'); w.lamp(C_, 16, '#FFD79A', 'lantern'); page_ring(w, 'A_Pages_Well', (CX, CY), 6.4, 9.6, -5.0, 12.0, 34, 110, -1)

def streets(w):
    """塔外：南廊、西廊、转角小广场、外挑阳台（标高 0）和西侧下到环沟的石阶。"""
    g = w.g; rng = R('streets'); shell = lambda y: CX - math.sqrt(max(0, 18.0 ** 2 - (y - CY) ** 2)); yy = lambda x: CY - math.sqrt(max(0, 18.5 ** 2 - (x - CX) ** 2))
    def ao(x, y): d = min(y - 21.4, x - 17.9, abs(math.hypot(x - CX, y - CY) - 18.7)); return .55 + .45 * min(1, max(0, d) / 1.6)
    ground(g, 17.5, 59.5, 21, 27.0, 0, 'M_FloorDeep', ao, 17, 3); Y = np.linspace(27.0, 45.0, 11)
    for a, b in zip(Y, Y[1:]):
        n = 3 if a < 33 else 2
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n; X = lambda y, t: 17.5 + (shell(y) - 17.5) * t; q = [(X(a, t0), a), (X(a, t1), a), (X(b, t1), b), (X(b, t0), b)]; flat(g, q, 0, 'M_FloorDeep', [ao(*p) for p in q])
    flat(g, [(45.5, 27.0), (51.0, 27.0), (51.0, 28.9), (45.5, 27.4)], 0, 'M_FloorDeep', .8); flat(g, [(51.0, 27.0), (59.5, 27.0), (59.5, 27.6), (51.0, 27.6)], 0, 'M_FloorDeep', .95)
    for c in (12, 13, 14, 16):
        F = facing(L.cx(c), 21.0, 0, 0); ni = {12: 'globe', 16: 'board'}.get(c); K.wall_face(g, F, 5.9, H, 'cards', R('st', c), void=(-1.5, 1.5, 5.38) if ni else None)
        if ni: K.NICHES[ni](g, F, R('stn', c)); w.fbox(F, -1.5, 1.5, 0, 2.0, .6, 1.6 if ni == 'globe' else .97, 'flrt')
    K.wall_face(g, facing(L.cx(17), 21.0, 0, 0), 5.9, H, 'cards', R('st', 17)); 
    for r in (3, 4): F = facing(17.5, L.cy(r), 0, 90); K.wall_face(g, F, 5.9, H, 'cards', R('sw', r))
    upper(w, F, H, W.SOLID_TOP[(11, 4)], 'cards', R('sw4u'), fade=(.95, .55))
    w.cbox(17.4, 38.9, 20.38, 21.62, 0, 8); w.cbox(45.1, 67.6, 20.38, 21.62, -8, 8)
    w.cq([(17.0, 20.9, 0), (59.5, 20.9, 0), (59.5, 27.6, 0), (17.0, 27.6, 0)]); w.cq([(45.0, 27.5, 0), (51.0, 27.5, 0), (51.0, 29.2, 0), (45.0, 28.0, 0)]); w.cq([(39.4, 27.0, 0), (44.6, 27.0, 0), (44.6, 28.9, 0), (39.4, 28.9, 0)]); X = lambda y: CX - math.sqrt(18.3 ** 2 - (y - CY) ** 2)
    for a, b in zip(np.linspace(27.6, 45.0, 6), np.linspace(27.6, 45.0, 6)[1:]): w.cq([(17.0, a, 0), (X(a), a, 0), (X(b), b, 0), (17.0, b, 0)])
    runner(g, (42, 20.4), (42, 31.0), .016, 'cool'); runner(g, (20.6, 25.7), (20.6, 45.0), .016, 'cool', tassel=(0, 0)); runner(g, (22.0, 24.3), (40.6, 24.3), .016, 'cool', tassel=(0, 0)); [medallion(g, x, 24.3, .036, 1.72) for x in (20.6, 42.0)]; runner(g, (20.6, 60.0), (20.6, 62.1), -7.984, 'cool', tassel=(0, 1))
    # 转角小广场：阅读角
    F = facing(24.0, 34.6, 0, 215); K.armchair(g, F, rng, 'wine'); K.floor_lamp(g, F.at(.85, 0, -.1), rng); K.side_table(g, F.at(-.8, 0, 0), rng); K.book_stack(g, F.at(-.8, .62, 0), 4, rng); w.fbox(F, -1.1, 1.05, 0, 1.0, -.45, .5); w.lamp(F.p(.85, 1.8, .2), 6); w.spot('sit_plaza', 'sit', '塔下扶手椅', F.p(0, .52, .1), 215)
    for a in (238, 208, 190, 283, 300): t = math.radians(a); F = facing(*P2(a, 18.9), 0, math.degrees(math.atan2(math.cos(t), math.sin(t)))); g.tube([F.p(0, 5.2, 0), F.p(0, 5.5, .8), F.p(0, 5.35, 1.3)], .06, 5, 'brass'); K.hang_lantern(g, F.at(0, 5.38, 1.3), 1.1, 1.1, rng); w.lamp(F.p(0, 4.2, 1.4), 8, COOL, 'lantern')
    # 阳台
    pts = [(51.0, 28.75), (51.0, 27.55), (55.2, 27.55), (59.42, 27.55), (59.42, 24.4), (59.42, 21.55)]
    for i, (p, q) in enumerate(zip(pts, pts[1:])): K.balustrade(g, (*p, 0), (*q, 0), rng, gap=.42, style='wood', ends=(True, i == 4)); a, b = np.array(p), np.array(q); d = (b - a) / np.linalg.norm(b - a); s = np.array([d[1], -d[0]]); [w.cq([(*(b + s * o), -8 if o < 0 else 0), (*(a + s * o), -8 if o < 0 else 0), (*(a + s * o), 1.25), (*(b + s * o), 1.25)] if o > 0 else [(*(a + s * o), -8), (*(b + s * o), -8), (*(b + s * o), 1.25), (*(a + s * o), 1.25)]) for o in ((-.10, .10))]
    F = facing(59.5, 24.3, 0, 90).at(0, 0, -.56); K.tall_cards(g, F, 6.7, -8, -.25, rng, (.85, 1), tier=2.6, posts=2, pulls=1); F = facing(55.25, 27.6, 0, 0).at(0, 0, -.56); [K.tall_cards(g, F.at(x, 0, 0), 4.25, -8, -.25, R('bal', x), (.85, 1), tier=2.6, posts=2, pulls=1) for x in (-2.125, 2.125)]; F = facing(51.0, 28.3, 0, 90).at(0, 0, -.56); K.tall_cards(g, F, 1.5, -8, -.25, rng, (.85, 1), tier=2.6, posts=2)
    for i, (p, q) in enumerate(zip(pts, pts[1:])): a, b = np.array(p), np.array(q); d = (b - a) / np.linalg.norm(b - a); s = np.array([d[1], -d[0]]) * -1; A_, B_ = b + s * .16 + d * .1, a + s * .16 - d * .1; h = .04 + i % 2 * .005; vw(g, tuple(A_), tuple(B_), -.28, h, 'edge', rng, 1); wq(g, [(*A_, h), (*B_, h), (*(a - s * .12), h), (*(b - s * .12), h)], g.suv('wood_l', math.dist(p, q), .28, rng), 'M_Trim')
    K.table(g, facing(56.9, 22.4, 0, 0), 1.6, .7, rng=rng); K.banker(g, facing(56.4, 22.4, .784, 0), rng, 1.2); w.cbox(56.0, 57.8, 21.9, 22.85, 0, .95); w.lamp((56.4, 22.8, 1.4), 5.5, '#E9FFD8')
    # 西侧石阶：0 → -8
    W.stair_steps(w, 18.05, 23.1, 45.0, 60.0, 0, -8, 50, rng, carpet='cool'); st = lambda y: 0 if y < 45 else -8 * (y - 45) / 15 if y < 60 else -8; ground(g, 17.5, 23.3, 60.0, 62.9, -8, 'M_FloorDeep', lambda x, y: .6 if x < 18 or x > 23 else 1, 3, 1); w.cq([(17.4, 45, 0), (23.6, 45, 0), (23.6, 60, -8), (17.4, 60, -8)]); w.cq([(17.4, 60, -8), (23.6, 60, -8), (23.6, 70.5, -8), (17.4, 70.5, -8)])
    F = facing(17.5, L.cy(6), 0, 90); K.tall_cards(g, F, 7.0, -2.4, 6, R('sw6'), (1, .9), tier=2.8, posts=3); 
    for r in (7, 8): K.tall_cards(g, facing(17.5, L.cy(r), 0, 90), 7.0, -8, 6, R('swl', r), (.95, .9), tier=2.8, posts=3)
    for y0, y1 in ((45.9, 51.7), (51.7, 57.5), (57.5, 63.3)): K.tall_cards(g, facing(23.6, (y0 + y1) / 2, 0, 270), 5.8, -8, 6, R('nw', y0), (.95, .9), tier=2.8, posts=2)
    for x0, x1 in ((23.5, 29.6), (29.6, 35.7)): K.tall_cards(g, facing((x0 + x1) / 2, 62.85, 0, 0), 6.1, -8, 6, R('nn', x0), (.95, .9), tier=2.8, posts=2)
    g.cbox(facing(23.35, 63.05, -8, 0), -.42, .42, 0, 14.15, -.42, .42, .04, 'blue', ao=(.7, 1), rng=rng, edge='brass'); K.post_lantern(g, facing(23.35, 63.05, 6.15, 0), rng, 1.6); w.lamp((22.5, 64, 7), 7, COOL, 'lantern')
    pr = [(y, L.stair_z(0) + st(y)) for y in (44.6, 45.0, 60.0, 62.3)]
    for x, sg in ((17.98, 1), (23.16, -1)): q = [(x, y, z) for y, z in pr]; skirt(g, q[::-1] if sg > 0 else q, rng, .42, .07); g.tube([(x + sg * .16, y, z + 1.0) for y, z in pr[1:]], .04, 6, 'brass'); [g.tube([(x + sg * .16, y, st(y) + 1.0), (x + sg * .08, y, st(y) + .4)], .02, 3, 'brass') for y in np.arange(46, 60, 2.0)]
    w.cbox(16.88, 18.12, 27.38, 35.62, 0, 8); w.cbox(16.9, 18.12, 41.4, 63.4, -8, 8); w.cbox(16.9, 18.12, 63.3, 70.6, -8, 14); w.cbox(23.0, 35.6, 45.6, 63.32, -8, 6.0, 'wn')
    X2 = lambda y: CX - math.sqrt(max(0, 18.8 ** 2 - (y - CY) ** 2)); Y = np.linspace(45.6, 63.3, 8)                    # 实心书块的顶
    for a, b in zip(Y, Y[1:]): wq(g, [(23.0, a, 6.0), (X2(a), a, 6.0), (min(35.7, X2(b)), b, 6.0), (23.0, b, 6.0)], g.suv('wood', 3, 2.5, rng), 'M_Trim', .85)
    for _ in range(9): y = rng.uniform(53, 62); x = rng.uniform(24, min(35, X2(y)) - .8); K.book_stack(g, facing(x, y, 6.0, rng.uniform(0, 90)), rng.randint(4, 11), rng, False, (.5, .85))
    portal(w, facing(20.55, 63.0, -8, 0), 'cards', key='shelf2', lights=False); F = facing(20.55, 63.0, -8, 0); upper(w, F, 8.4, 14, 'cards', rng, cap=True); upper(w, F.at(yaw=180), 8.4, 14, 'cards', rng, cap=True); sliding_shelf(w, 'shelf2', F, -1, style='cards'); w.cbox(17.4, 18.0, 62.38, 63.62, -8, 6)

def moat(w):
    """北、东两侧的环沟（标高 -8）：头顶有木桥跨过。"""
    g = w.g; rng = R('moat'); sh = lambda x, y: math.hypot(x - CX, y - CY) - 18.8
    def ao(x, y): d = min(66.4 - x, 69.4 - y, abs(sh(x, y)), y - 21.6 if x > 59 else 9); return .52 + .48 * min(1, max(0, d) / 1.6)
    ground(g, 58.9, 67.0, 21, 26.9, -8, 'M_FloorDeep', ao, 4, 4); ground(g, 17.5, 67.0, 62.9, 70, -8, 'M_FloorDeep', ao, 22, 3); Y = np.linspace(26.9, 62.9, 19)
    for a, b in zip(Y, Y[1:]):
        X = lambda y: CX + math.sqrt(max(0, 18.1 ** 2 - (y - CY) ** 2)); n = 4 if abs((a + b) / 2 - CY) > 9 else 3
        for i in range(n): q = [(X(a) + (67 - X(a)) * i / n, a), (X(a) + (67 - X(a)) * (i + 1) / n, a), (X(b) + (67 - X(b)) * (i + 1) / n, b), (X(b) + (67 - X(b)) * i / n, b)]; flat(g, q, -8, 'M_FloorDeep', [ao(*p) for p in q])
    flat(g, [(56.8, 44), (61, 44), (61, 47), (56.8, 47)], -7.994, 'M_FloorDeep', .85); flat(g, [(35.0, 61.6), (38.2, 61.6), (38.2, 62.9), (35.0, 62.9)], -8, 'M_FloorDeep', .5)
    for y0, z1 in ((66.65, 14.0),): F = facing(17.5, y0, 0, 90); K.tall_cards(g, F, 6.7, -8, 6, R('mw'), (.95, .9), tier=2.8, posts=3); upper(w, F, 6, z1, 'cards', R('mw2'), LN=6.7, fade=(.9, .6)); upper(w, F.at(yaw=180), H, z1, 'warm', R('mw3'), LN=6.7, fade=(.95, .7), cap=False)
    for r in range(3, 10): top = 9.0 + 2.8 * R('me', r).randrange(3); upper(w, facing(67.05, L.cy(r), 0, 270), -8, top, 'cards', R('mee', r), fade=(.95, .55))
    for c in range(12, 19):
        F = facing(L.cx(c), 70.0, 0, 180); K.tall_cards(g, F, 7.0, -8, 7.85, R('mn', c), (.92, .95), tier=2.64, posts=3, pulls=.6)
        if c != 15: upper(w, F, 7.85, 14, 'warm', R('mnu', c), fade=(.95, .8))
    K.tall_cards(g, facing(63.2, 21.0, 0, 0), 7.6, -8, 6, rng, (.9, .95), tier=2.8, posts=3); g.quad(facing(63.2, 21, 6, 0), (-3.8, 0, .6), (3.8, 0, .6), (3.8, 0, 0), (-3.8, 0, 0), g.suv('wood_d', 7.6, .6, rng))
    w.cbox(66.38, 67.7, 20.4, 70.6, -8, 8); w.cbox(17.0, 39.45, 69.38, 70.62, -8, 14); w.cbox(44.55, 67.7, 69.38, 70.62, -8, 14); w.cbox(39.45, 44.55, 69.38, 70.62, -8, 7.95, 'nse')
    # 北木桥（标高 8）
    dk = facing(42, 66.6, 8, 0); 
    for i in range(16): y = 62.4 + 8.2 * i / 16; ks = 'wood_l' if i % 3 else 'wood'; wq(g, [(39.2, y, 8.01), (44.8, y, 8.01), (44.8, y + 8.2 / 16, 8.01), (39.2, y + 8.2 / 16, 8.01)], g.suv(ks, 5.6, .5, rng), 'M_Trim', (.86, .86, 1, 1))
    wq(g, [(39.2, 70.6, 7.8), (44.8, 70.6, 7.8), (44.8, 62.4, 7.8), (39.2, 62.4, 7.8)], g.suv('wood_d', 5.6, 8.2, rng), 'M_Trim', .7)
    for sg in (-1, 1):
        x = 42 + sg * 2.80; a, b = ((x, 62.4), (x, 70.6)) if sg > 0 else ((x, 70.6), (x, 62.4)); vw(g, a, b, 7.35, 8.04, 'wood', rng, (.8, .8, 1, 1)); K.balustrade(g, (x - sg * .12, 64.75, 8.0), (x - sg * .12, 69.35, 8.0), rng, gap=.42); g.tube([(x - sg * .2, y, 7.5 - 2.3 * (1 - math.sin(math.pi * (y - 64.0) / 5.8))) for y in np.linspace(64.0, 69.8, 9)], .15, 5, 'wood', ao=(.8, .8)); g.tube([(x - sg * .2, 66.9, 7.4), (x - sg * .2, 66.9, 7.2)], .1, 4, 'wood')
        for o in (.05, .25): p, q = (x - sg * o, 64.2), (x - sg * o, 69.6); v = [(*p, 7.9), (*q, 7.9), (*q, 9.25), (*p, 9.25)]; w.cq(v if (sg > 0) == (o < .1) else v[::-1])
        K.post_lantern(g, facing(x - sg * .12, 67.05, 9.05, 0), rng, 1.0)
    w.cq([(39.0, 62.4, 8), (45.0, 62.4, 8), (45.0, 70.7, 8), (39.0, 70.7, 8)]); w.lamp((42, 67, 9.6), 7, kind='lantern'); portal(w, facing(42, 70.0, 8, 180), 'night', sign='z3', key='bridgeN')
    # 沟里的陈设
    for x, y, yw, k in ((65.7, 38.5, 270, 'cart'), (65.6, 52.0, 270, 'desk'), (52.5, 68.6, 180, 'desk'), (31.5, 68.7, 180, 'stack'), (65.7, 58.8, 270, 'stack'), (61.0, 33.5, 300, 'stack')):
        F = facing(x, y, -8, yw); q = R('mp', x, y)
        if k == 'cart': K.cart(g, F, q); w.fbox(F, -.6, .6, 0, 1.2, -.3, .3)
        elif k == 'desk': K.table(g, F, 1.6, .65, rng=q); K.banker(g, F.at(.45, .784, 0), q, 1.2); K.open_book(g, F.at(-.25, .784, .05), .46, .32, q); K.stool(g, F.at(-1.15, 0, 0), q); w.fbox(F, -1.4, .85, 0, .95, -.35, .35); w.lamp(F.p(.45, 1.4, .3), 6, '#E9FFD8')
        else: [K.book_stack(g, F.at(t * .5, 0, q.uniform(-.1, .1)), q.randint(5, 13), q) for t in (-1, 0, 1)]; w.fbox(F, -.8, .8, 0, .9, -.3, .3)
    for x, y, yw in ((66.4, 45.5, 270), (66.4, 31.0, 270), (66.4, 61.0, 270), (56.0, 69.4, 180), (34.5, 69.4, 180), (24.0, 69.4, 180)): F = facing(x, y, -8, yw); g.tube([F.p(0, 5.4, 0), F.p(0, 5.75, .7), F.p(0, 5.6, 1.15)], .06, 5, 'brass'); K.hang_lantern(g, F.at(0, 5.62, 1.15), 1.2, 1.15, rng); w.lamp(F.p(0, 4.3, 1.3), 8.5, COOL, 'lantern')
    # 主路线上的蓝毯：井底出东门，拐向南端的拉杆书；北段是支路，只有拱和吊灯
    runner(g, (47.3, CY), (62.1, CY), -7.982, 'cool', tassel=(1, 0)); medallion(g, 63.4, CY, -7.974, 1.72); runner(g, (63.4, CY - 1.4), (63.4, 24.4), -7.982, 'cool', tassel=(0, 1)); q = R('march'); X = lambda d: math.sqrt(18.95 ** 2 - d * d) - .12
    for A, B in (((28.6, 63.36), (28.6, 69.5)), ((50.4, CY + X(8.4)), (50.4, 69.5)), ((CX + X(6.9), 38.6), (66.55, 38.6)), ((CX + X(6.9), 52.4), (66.55, 52.4))):
        Q = K.cross_arch(g, (*A, -1.55), (*B, -1.55), 0, 1.95, q, 'blue', n=8, w=.40, t=.38); K.hang_lantern(g, Q, 1.7, 1.35, q); w.lamp(Q.p(0, -1.4, 0), 9, WARM, 'lantern')
        for p, sg in ((A, 1), (B, -1)): d = np.subtract(B, A) * sg; F = facing(*p, -1.55, math.degrees(math.atan2(d[0], d[1]))); g.cbox(F, -.28, .28, -.10, .50, -.05, .42, .03, 'blue', bottom=True, ao=(.85, 1), rng=q, edge='brass'); g.cbox(F, -.20, .20, -.62, -.10, -.05, .26, .03, 'wood', bottom=True, ao=(.7, .9), rng=q)
    lever(w, 'lever2', facing(62.6, 21.68, -8, 0)); note_stand(w, 'note5', facing(65.2, 25.4, -8, 285)); w.chest['chest09'] = (np.array([65.0, 67.6, -8]), 225.0); w.chest['chest08'] = (np.array([57.6, 25.6, 0]), 270.0)

def signs(w):
    """南平台：检索终端、上下行的路牌和二号闸门。"""
    g = w.g; rng = R('signs'); term(w, 'term2', facing(42, CY - 12.78, 0, 180))
    for a, key, sgn in ((285, 'up', 1), (255, 'down', -1)):
        t = math.radians(a); n = np.array([math.sin(t), -math.cos(t)]) * sgn; F = facing(*P2(a, 14.86), 0, math.degrees(math.atan2(n[0], n[1]))); A, B = P(a, 12.05, 5.3), P(a, 17.5, 5.3); K.cross_arch(g, A, B, 0, 1.15, rng, 'blue', n=8)
        for r in (12.05 if a == 255 else None, 17.44):
            if r: g.cbox(facing(*P2(a, r), 0, -a), -.16, .16, 0, 5.75, -.16, .16, .03, 'blue', ao=(.7, 1), rng=rng, edge='brass')
        g.sign(F.at(0, 5.55, .02), 2.3, .76, key, t=.1, back=True); [g.tube([F.p(x, 5.9, -.02), F.p(x, 6.45, 0)], .02, 3, 'brass') for x in (-.8, .8)]
        if key == 'up': leaves(w, 'gate2', F, back=False)
    for a in (258, 282): K.post_lantern(g, facing(*P2(a, 12.18), 1.12, 0), rng, 1.1); w.lamp(P(a, 12.6, 1.8), 6, COOL)
    w.spot('look_orrery', 'look', '黄铜天球仪', P(262.5, 13.3, 0), 0.0)

def build(w):
    drum(w); banners(w); ramps(w); columns(w); well_floor(w); bridge(w); lift(w); orrery(w); streets(w); moat(w); signs(w)
