"""天台：绿铁丝网、水箱和它的阴影、楼梯间、梯子、管线、排水沟、屋顶花园、空调机组、太阳能板。"""
import math
import numpy as np
from kit import *
from parts import *
from trees import bush, tufts, petals, scatter
from ground import mesh_panel
from yard import telescope
from block import X, Y0, Y1, R, rect_, window, EX0, EX1

IN = .55                 # 围栏中心线离楼边的距离
TX, TY = 14.0, 45.3      # 水箱中心
HX0, HX1, HY0, HY1, HH = -14.0, -8.0, 50.2, 57.05, 3.2     # 楼梯间
STEP = .75               # 楼梯间门槛比屋面高


def fence(g, col, L, rng):
    """矮女儿墙、方墩、立柱上端往里斜的铁丝网；西北角逃生梯口留一个 2 米的缺口。"""
    gn = L.c('green'); a = X-IN; C = [(-a, Y0+IN), (a, Y0+IN), (a, Y1-IN), (-a, Y1-IN)]; tr = L.t('plain', 3); gap = (EX0+.05, EX1-.05)
    # 女儿墙沿楼边内侧一圈
    for p, q in (((-X, Y0), (X, Y0)), ((X, Y0), (X, Y1)), ((X, Y1), (HX1, Y1)), ((HX0, Y1), (gap[1], Y1)), ((gap[0], Y1), (-X, Y1)), ((-X, Y1), (-X, Y0))): g.sweep([(*p, R), (*q, R)], (0, 0, 1), [(-.02, .20), (.0, .46), (-.04, .50), (-.34, .50), (-.38, .46), (-.38, 0)], L.conc, caps=True)
    # 中央体凸出来的那一块屋顶
    for i in range(4):
        p, q = np.array(C[i]), np.array(C[(i+1) % 4]); d = q-p; l = np.linalg.norm(d); d /= l; inn = np.array([-d[1], d[0]]); n = round(l/2.6); T = [l*k/n for k in range(n+1)]
        if i == 2: T = [0, *np.linspace(0, a-HX1-.0, 21)[1:], *np.linspace(a-HX0, a-gap[1], 11), a-gap[0]+0.0, l]
        P = [p+d*t for t in T]
        for k, c in enumerate(P):
            if i < 4 and k == len(P)-1: continue
            if i == 2 and (abs(c[0]-HX1) < .01 or abs(c[0]-HX0) < .01): c = c+d*(-.10 if abs(c[0]-HX1) < .01 else .10)
            o = c+inn*.0; g.box((o[0]-.26, o[1]-.26, R), (o[0]+.26, o[1]+.26, R+.56), L.c('conc'), bevel=.03, skip='z'); g.tube([(*o, R+.54), (*o, R+2.12), (*(o+inn*.46), R+2.60)], .032, 6, gn); g.box((o[0]-.09, o[1]-.09, R+.56), (o[0]+.09, o[1]+.09, R+.585), L.c('green_d'), skip='z')
        for k in range(len(P)-1):
            u, v = P[k], P[k+1]; mx = (u[0]+v[0])/2
            if i == 2 and (HX0-.2 < mx < HX1+.2 or gap[0] < mx < gap[1]): continue
            mesh_panel(g, L, (*u, R+.62), (*v, R+.62), 1.5); le = inn*.46; m = L.k('mesh'); nx = max(1, round(np.linalg.norm(v-u)))
            sub = m.sub(0, 0, 1, .62)
            for w in range(nx): f0, f1 = w/nx, (w+1)/nx; e = lambda f, z, s: (*(u+(v-u)*f+le*s), z); g.quads([[e(f0, R+2.12, 0), e(f1, R+2.12, 0), e(f1, R+2.60, 1), e(f0, R+2.60, 1)]], sub)
            for z, s in ((R+.62, 0), (R+2.12, 0), (R+2.60, 1)): g.bar((*(u+le*s), z), (*(v+le*s), z), .036, gn)
            col.wall(u, v, 3.2, z=R, t=.3)
        if i == 2: col.wall((HX1, p[1]), (HX1+.5, p[1]), 3.2, z=R); col.wall((HX0, p[1]), (HX0-.5, p[1]), 3.2, z=R)
    # 缺口处的小平台踏板
    g.box((gap[0], Y1-1.1, R-.01), (gap[1], Y1+.14, R+.03), L.c('steel_d'), bevel=.01, skip='z')
    for x in gap: col.wall((x, Y1-IN), (x, Y1+.2), 3.2, z=R, t=.12)


def floor(g, L):
    H = rect_(HX0+.1, HY0+.1, HX1-.1, Y1-.45); ex = []
    for x in np.arange(-X+1.0, X-.4, 1.9): ex += [(x, y) for y in (42.8, 44.2, 46, 47.9, 49.8, 51.7, 53.4, 55.0) if not (HX0-.4 < x < HX1+.4 and y > HY0-.4)]
    ex += [(TX+dx, TY+dy) for dx in (-3.0, -2.6, 2.6, 3.0) for dy in (-2, -.7, .7, 2)]+[(TX+dx, TY+dy) for dy in (2.5, 2.9) for dx in (-2, -.7, .7, 2)]+[(HX1+d, y) for d in (.4, 1.1) for y in np.arange(50.6, 55.5, .9)]+[(HX0-d, y) for d in (.4, 1.1) for y in np.arange(50.6, 55.5, .9)]+[(x, HY0-d) for d in (.4, 1.1) for x in np.arange(-13.6, -8, .9)]
    g.poly(rect_(-X+.36, Y0+.36, X-.36, Y1-.36), R, L.deck, [H], extra=ex); tr = L.t('louver', 1.4)
    for x0, x1, y in ((-44.2, 25.6, 49.1),):                                      # 排水沟
        g.box((x0, y-.19, R), (x1, y-.15, R+.014), L.c('steel_d'), skip='z'); g.box((x0, y+.15, R), (x1, y+.19, R+.014), L.c('steel_d'), skip='z'); n = 40; e = np.linspace(x0, x1, n+1)
        for a, b in zip(e, e[1:]): g.quads([[(a, y-.15, R+.006), (b, y-.15, R+.006), (b, y+.15, R+.006), (a, y+.15, R+.006)]], tr, U=[[(a/1.4, tr.v0), (b/1.4, tr.v0), (b/1.4, tr.v1), (a/1.4, tr.v1)]])
    for x, y in ((-30, 43.0), (3.0, 43.0), (24, 43.0), (-30, 55.0), (5, 55.0)): g.lathe([(.17, 0), (.17, .02), (.10, .09), (0, .11)], (x, y, R), 10, L.c('iron_l'))


def tank(g, col, L, rng, lay):
    """水箱：混凝土座、钢腿交叉撑、圆筒箱体、护笼爬梯、两根立管。"""
    st, sd, tr = L.c('steel'), L.c('steel_d'), L.t('plain', 3); z = R; b = 1.15; x0, x1, y0, y1 = TX-2.3, TX+2.3, TY-2.3, TY+2.2
    g.box((x0, y0, z), (x1, y1, z+b), L.conc, bevel=.04, skip='z'); g.box((x0-.14, y0-.14, z), (x1+.14, y1+.14, z+.16), L.c('conc'), bevel=.03, skip='z'); col.box((x0-.14, y0-.14, R), (x1+.14, y1+.14, R+7))
    zb, r, h = z+b+1.12, 1.62, 3.15
    q = 1.18
    for sx in (-1, 1):
        for sy in (-1, 1): X_, Y_ = TX+sx*q, TY+sy*q; g.box((X_-.24, Y_-.24, z+b), (X_+.24, Y_+.24, z+b+.18), L.c('conc'), bevel=.02, skip='z'); g.box((X_-.09, Y_-.03, z+b+.18), (X_+.09, Y_+.03, zb-.12), sd, skip='zZ'); g.box((X_-.03, Y_-.09, z+b+.18), (X_+.03, Y_+.09, zb-.12), sd, skip='zZ'); g.box((X_-.16, Y_-.16, z+b+.18), (X_+.16, Y_+.16, z+b+.21), sd, skip='z')
    for (ax, ay), (bx, by) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))): p, s = (TX+ax*q, TY+ay*q), (TX+bx*q, TY+by*q); g.bar((*p, z+b+.25), (*s, zb-.22), .05, sd); g.bar((*s, z+b+.25), (*p, zb-.22), .05, sd); g.bar((*p, zb-.18), (*s, zb-.18), .10, sd, h=.14, caps=True)
    c = (TX, TY, 0); g.lathe([(0, zb-.10), (r+.12, zb-.10), (r+.12, zb), (r, zb+.02), (r, zb+1.02), (r+.035, zb+1.04), (r+.035, zb+1.10), (r, zb+1.12), (r, zb+2.10), (r+.035, zb+2.12), (r+.035, zb+2.18), (r, zb+2.20), (r, zb+h-.10), (r+.07, zb+h-.08), (r+.07, zb+h), (r-.05, zb+h+.05), (.5, zb+h+.34), (.42, zb+h+.40), (.42, zb+h+.50), (0, zb+h+.52)], c, 30, L.c('alu'))
    w = Geo(up=1); w.poly(circle(0, 0, .52, 20), .0, L.p('emblem'), pic=(-.53, -.53, .53, .53)); a0 = math.radians(137); n = (math.cos(a0), math.sin(a0)); g.add(w, wall((TX+n[0]*(r+.055), TY+n[1]*(r+.055), zb+1.62), n)); w = Geo(up=1); w.lathe([(.56, 0), (.56, .05), (0, .05)], (0, 0, 0), 20, L.c('white'), axis=2); g.add(w, wall((TX+n[0]*(r-.0), TY+n[1]*(r-.0), zb+1.62), n))
    # 爬梯和护笼：在东南侧
    a = math.radians(-20); n = np.array([math.cos(a), math.sin(a)]); s = np.array([-n[1], n[0]]); o = np.array([TX, TY])+n*(r+.20); P = lambda u, v, zz: (*(o+s*u+n*v), zz)
    for u in (-.22, .22): g.tube([P(u, 0, z+b+.02), P(u, 0, zb+h+.75), P(u, -.35, zb+h+.95), P(u, -.62, zb+h+.75), P(u, -.62, zb+h+.10)], .024, 6, st)
    for zz in np.arange(z+b+.32, zb+h+.6, .31): g.bar(P(-.22, 0, zz), P(.22, 0, zz), .024, st)
    for zz in np.arange(zb+.9, zb+h+.6, .62): g.tube([P(-.22, 0, zz), P(-.36, .22, zz), P(-.24, .52, zz), P(0, .62, zz), P(.24, .52, zz), P(.36, .22, zz), P(.22, 0, zz)], .013, 4, st)
    for u, v in ((-.36, .22), (0, .62), (.36, .22)): g.bar(P(u, v, zb+.9), P(u, v, zb+h+.55), .02, st)
    for zz in (zb+.5, zb+1.7, zb+2.8): [g.bar(P(u, 0, zz), P(u, -.2, zz), .025, st) for u in (-.22, .22)]
    g.tube([(TX+(r-.18)*math.cos(t), TY+(r-.18)*math.sin(t), zb+h+.52) for t in np.linspace(a+.35, a+TAU-.35, 22)], .02, 5, st)
    for t in np.linspace(a+.35, a+TAU-.35, 7): g.bar((TX+(r-.18)*math.cos(t), TY+(r-.18)*math.sin(t), zb+h), (TX+(r-.18)*math.cos(t), TY+(r-.18)*math.sin(t), zb+h+.52), .025, st)
    # 立管、阀门、沿屋面跑的管子
    for k, (dx, rr) in enumerate(((-.55, .07), (-.25, .055))):
        px, py = x0-.22-.18*k, TY+dx+.9; g.tube([(TX-r*.72, py, zb-.02), (TX-r*.72, py, zb-.55), (px, py, zb-.55), (px, py, z+.18), (px, y0-.55 if k == 0 else y0-.32, z+.18), (px-9-3*k, y0-.55 if k == 0 else y0-.32, z+.18)], rr, 8, st)
        g.lathe([(rr*1.7, 0), (rr*1.7, .05), (rr, .05)], (px, py, z+.70), 9, sd); g.lathe([(rr*1.7, 0), (rr*1.7, .05), (rr, .05)], (px, py, z+1.2), 9, sd)
        for q_ in range(4+k): g.box((px-1.6-2.1*q_-.06, (y0-.55 if k == 0 else y0-.32)-.10, z), (px-1.6-2.1*q_+.06, (y0-.55 if k == 0 else y0-.32)+.10, z+.13), L.c('conc_d'), bevel=.015, skip='z')
    px, py = x0-.22, TY+.35; g.tube([(px-.16+.10*math.cos(t), py+.10*math.sin(t), z+.95) for t in np.linspace(0, TAU, 11)[:-1]], .014, 5, L.c('red'), closed=True); g.bar((px-.16-.1, py, z+.95), (px-.16+.1, py, z+.95), .02, L.c('red')); g.bar((px, py, z+.95), (px-.16, py, z+.95), .03, sd)


def old_place(g, col, L, rng, lay):
    """水箱影子里：管沟盖上的蓝坐垫是 DeepSeek 的老位置，对面一只旧木箱。"""
    z = R; x, y = 13.95, 48.35; g.box((x-.85, y-.36, z), (x+.62, y+.36, z+.38), L.c('conc'), bevel=.03, skip='z'); g.box((x-.88, y-.39, z+.36), (x+.65, y+.39, z+.42), L.c('conc_d'), bevel=.015); cu = L.c('cushion'); g.box((x-.80, y-.27, z+.42), (x-.26, y+.27, z+.50), cu, bevel=.035, skip='z')
    # 折好的毯子、鲸鱼玩偶、一盒牛奶
    for i in range(3): g.box((x+.18, y-.22+.01*i, z+.42+i*.045), (x+.56, y+.16-.01*i, z+.46+i*.045), L.c('sky' if i % 2 == 0 else 'white'), bevel=.016)
    wx, wy = x+.02, y+.22; g.push(rotz(2.6, (wx, wy, z+.42))); b = L.c('sky_d'); g.lathe([(0, -.15), (.06, -.12), (.085, -.04), (.08, .05), (.045, .13), (.018, .19)], (0, 0, .075), 9, b, axis=0); g.lathe([(0, -.151), (.045, -.13), (.066, -.04), (.055, .05), (0, .1)], (0, 0, .055), 8, L.c('white'), axis=0); [g.tris([[(.17, 0, .075), (.25, s*.075, .115), (.235, s*.015, .085)][::s], [(.17, 0, .07), (.235, s*.015, .08), (.25, s*.075, .11)][::s]], b) for s in (-1, 1)]; [g.ball((-.10, s*.064, .085), .011, L.c('dark'), 5, 3) for s in (-1, 1)]; [g.quads([[(-.02, s*.075, .05), (.05, s*.075, .05), (.06, s*.14, .012), (.01, s*.13, .012)][::-s]], b) for s in (-1, 1)]; g.pop()
    col.box((x-.88, y-.39, R), (x+.65, y+.39, R+.42)); lay.spot('deepseek_seat', 'sit', 'DeepSeek 的老位置', (x-.53, y, z+.50), 270)
    cx, cy = 11.55, 48.35; w, d = L.c('wood'), L.c('wood_d')
    for s in (-1, 1): [g.box((cx+s*.27-(.02), cy-.30, z+.05+.13*k), (cx+s*.27+.02, cy+.30, z+.15+.13*k), w, bevel=.006) for k in range(3)]; [g.box((cx-.27, cy+s*.29-.02, z+.05+.13*k), (cx+.27, cy+s*.29+.02, z+.15+.13*k), w, bevel=.006) for k in range(3)]; [g.box((cx+s*.25-.025, cy+t*.27-.025, z), (cx+s*.25+.025, cy+t*.27+.025, z+.42), d, skip='z') for t in (-1, 1)]
    for k in range(5): g.box((cx-.30, cy-.30+.122*k, z+.42), (cx+.30, cy-.30+.122*k+.108, z+.45), w if k % 2 else L.c('oak'), bevel=.006)
    col.box((cx-.31, cy-.32, R), (cx+.31, cy+.32, R+.45)); lay.spot('deepseek_opposite', 'sit', '老位置对面', (cx, cy, z+.45), 90)


def house(g, col, L, rng, A, lay):
    """楼梯间：挑檐平顶、东面铁门、五级台阶两边扶手、配电箱、壁灯、屋顶爬梯和避雷针。"""
    tr = L.t('plain', 3); z = R; hx, hy = (HX1-HX0)/2, (HY1-HY0)/2; cx, cy = (HX0+HX1)/2, (HY0+HY1)/2; H = HH+STEP*0; dy = 52.6
    for n, hw, c in (((0, -1), hx, (cx, HY0)), ((1, 0), hy, (HX1, cy)), ((-1, 0), hy, (HX0, cy))):
        w = Geo(up=1)
        if n[0] > 0:
            u = dy-cy; o = (u, .56, STEP, STEP+2.15); cell(w, -hw, hw, 0, H+.35, L.conc, o); r = [(u-.56, STEP), (u+.56, STEP), (u+.56, STEP+2.15), (u-.56, STEP+2.15)]; w.rim(r, -.16, 0, tr, inward=True); al = L.c('steel'); w.sweep([(p[0], p[1], 0) for p in r], (0, 0, 1), [(.07, 0), (.07, .03), (-.03, .03), (-.03, -.14)], L.c('alu'), closed=True)
            w.box((u-.53, STEP+.03, -.16), (u+.53, STEP+2.12, -.09), L.c('steel'), bevel=.012, skip='z'); w.box((u+.06, STEP+1.10, -.09), (u+.34, STEP+1.86, -.078), L.c('alu'), skip='z'); w.quad((u+.09, STEP+1.13, -.074), (u+.31, STEP+1.13, -.074), (u+.31, STEP+1.83, -.074), (u+.09, STEP+1.83, -.074), L.w('frost'), b=.96); w.cbox((u-.40, STEP+1.02, -.06), (.05, .17, .05), L.c('alu'), bevel=.01); w.bar((u-.40, STEP+1.03, -.03), (u-.27, STEP+1.03, -.03), .026, L.c('alu')); [w.box((u+.49, STEP+q, -.10), (u+.55, STEP+q+.12, -.07), L.c('steel_d')) for q in (.25, 1.75)]; w.box((u-.60, STEP-.03, -.16), (u+.60, STEP+.034, .10), L.c('steel_d'), bevel=.01, skip='zy')
            w.box((u-.36, STEP+2.34, 0), (u+.36, STEP+2.62, .06), L.c('white'), bevel=.012, skip='z'); picture(w, L.g('roof'), u, STEP+2.48, .064, .60, .245, b=.97); w.box((u+1.02, STEP+.95, 0), (u+1.52, STEP+1.75, .16), L.c('alu'), bevel=.015, skip='z'); w.box((u+1.06, STEP+.99, .16), (u+1.48, STEP+1.71, .17), L.c('alu_d'), skip='z'); w.cbox((u+1.14, STEP+1.35, .18), (.03, .12, .03), L.c('steel_d')); w.tube([(u+1.27, STEP+1.75, .06), (u+1.27, H+.2, .06)], .025, 5, L.c('steel')); picture(w, L.p('plate_roof'), u-.98, STEP+1.45, .014, .46, .17, L.c('oak'), .016, .008); w.box((u-1.15, STEP+2.05, 0), (u-.79, STEP+2.17, .12), L.lamp, bevel=.02, skip='z'); w.box((u-1.19, STEP+2.17, 0), (u-.75, STEP+2.2, .15), L.c('steel_d'))
        elif n[1]: cell(w, -hw, hw, 0, H+.35, L.conc, (.9, .75, 1.6, 2.4)); w.add(window(L, 'frost', 1.5, .8, 2, 0, .14, False), shift(.9, 1.6), b=.9); w.add(ac_unit(L), shift(-1.5, .25, .02)); picture(w, L.p('poster2'), -.35, 1.65, .012, .46, .64)
        else:
            cell(w, -hw, hw, 0, H+.35, L.conc); [w.bar((q, .1, .16), (q, H+1.15, .16), .035, L.c('steel')) for q in (-.6, -.16)]; [w.bar((-.6, k, .16), (-.16, k, .16), .026, L.c('steel')) for k in np.arange(.35, H+.6, .31)]; [w.bar((q, k, 0), (q, k, .16), .03, L.c('steel')) for q in (-.6, -.16) for k in (.6, 1.9, 3.1)]; [w.lathe([(.055, 0), (.055, H+.2)], (q, .0, .08), 8, L.c('alu_d'), axis=1) for q in (1.5, 1.75)]
        g.add(w, wall((*c, R), n))
    e = .55; zt = R+H+.35; o = [(HX0-e, HY0-e), (HX1+e, HY0-e), (HX1+e, HY1+.25), (HX0-e, HY1+.25)]; P = [(*p, zt) for p in o]; g.quads([[P[3], P[2], P[1], P[0]]], tr); g.sweep(P, (0, 0, 1), [(0, 0), (.02, .02), (.02, .34), (0, .36), (-.22, .36), (-.24, .34), (-.24, .22)], L.conc, closed=True); g.quad(*[(p[0]+(.2 if p[0] < cx else -.2), p[1]+(.2 if p[1] < cy else -.2), zt+.22) for p in o], L.deck)
    g.lathe([(.07, 0), (.05, .5), (.03, 2.2), (.012, 3.6), (0, 3.7)], (HX0+.7, HY1-.9, zt+.22), 7, L.c('alu')); g.box((cx-.7, cy-.6, zt+.22), (cx+.9, cy+.6, zt+1.0), L.c('alu_d'), bevel=.03, skip='z')
    # 风向标：一条铁皮小鲸
    vx, vy = HX1-.6, HY0+.5; g.tube([(vx, vy, zt+.2), (vx, vy, zt+1.75)], .024, 6, L.c('iron')); [g.bar((vx-.32*c, vy-.32*s, zt+1.28), (vx+.32*c, vy+.32*s, zt+1.28), .018, L.c('iron')) for c, s in ((1, 0), (0, 1))]; w = Geo(up=1); o2 = [(-.50, .02), (-.36, -.10), (-.08, -.14), (.16, -.08), (.34, .02), (.50, .20), (.36, .14), (.30, .26), (.24, .10), (.06, .12), (-.22, .16), (-.42, .12)]; w.slab(o2, -.008, .008, L.c('sky_d'), back=True); w.lathe([(.03, -.10), (.03, .0), (0, .02)], (0, -.12, 0), 6, L.c('iron'), axis=1); v = Geo(); v.add(w, basis((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))); A['A_Vane'] = (v, np.array([vx, vy, zt+1.98])); lay.mover('A_Vane', 'turn', (0, 1, 0), 50, 7.5, 'loop')
    # 门口平台、五级台阶、两侧扶手
    y0, y1, d = dy-1.05, dy+1.05, 1.35; ne = 5; r = STEP/ne; t = .30; g.box((HX1, y0, R), (HX1+d, y1, R+STEP), L.conc, bevel=.025, skip='zx')
    for i in range(ne-1): g.box((HX1+d+t*i, y0, R), (HX1+d+t*(i+1), y1, R+STEP-r*(i+1)), L.conc, bevel=.02, skip='zx')
    for y in (y0+.07, y1-.07): railing(g, L, [(HX1+.12, y, R+STEP), (HX1+d, y, R+STEP), (HX1+d+t*(ne-1)+.05, y, R+r*.6)], .95, 1.3, 'alu', .28, .02, .05); xe = HX1+d+t*(ne-1); col.wall((HX1, y), (HX1+d, y), 1.2+STEP, z=R, t=.1); q = [(HX1+d, y, R), (xe, y, R), (xe, y, R+1.1), (HX1+d, y, R+STEP+1.1)]; col.quad(*q); col.quad(*q[::-1])
    col.box((HX0-.02, HY0-.02, R), (HX1, 57.1, R+5)); col.box((HX1-.02, y0, R), (HX1+d, y1, R+STEP)); xe = HX1+d+t*(ne-1)+.12; col.tris([[(HX1+d, y0, R+STEP), (xe, y0, R), (xe, y1, R)], [(HX1+d, y0, R+STEP), (xe, y1, R), (HX1+d, y1, R+STEP)], [(HX1+d, y0, R), (xe, y0, R), (HX1+d, y0, R+STEP)], [(HX1+d, y1, R), (HX1+d, y1, R+STEP), (xe, y1, R)]])
    lay.door('rooftop', '天台楼梯间', (HX1+.04, dy, R+STEP), 90, 1.1); lay.spawn('rooftop', (HX1+d+t*ne+1.2, dy-.3, R), 150); lay.lamp((HX1+.5, dy-.97, R+STEP+2.0), '#FFF1D6', 7, 'indoor')


def garden(g, col, L, rng, lay):
    """西段：园艺部的屋顶花箱、天文部的小平台。"""
    z = R
    for i, (x, y, w_, d) in enumerate(((-31.5, 44.2, 4.2, .9), (-26.2, 44.2, 4.2, .9), (-31.5, 47.0, 4.2, .9), (-26.2, 47.0, 4.2, .9))):
        g.box((x-w_/2, y-d/2, z+.05), (x+w_/2, y+d/2, z+.50), L.b('plank', 6), skip='zZ'); [g.box((x+sx*w_/2-.05, y+sy*d/2-.05, z), (x+sx*w_/2+.05, y+sy*d/2+.05, z+.55), L.c('oak_d'), bevel=.01, skip='z') for sx in (-1, 1) for sy in (-1, 1)]; g.quad((x-w_/2, y-d/2, z+.43), (x+w_/2, y-d/2, z+.43), (x+w_/2, y+d/2, z+.43), (x-w_/2, y+d/2, z+.43), L.c('soil')); g.sweep([(x-w_/2, y-d/2, z), (x+w_/2, y-d/2, z), (x+w_/2, y+d/2, z), (x-w_/2, y+d/2, z)], (0, 0, 1), [(.012, .45), (.012, .515), (-.07, .515), (-.07, .40)], L.c('oak'), closed=True)
        gx = np.linspace(x-w_/2+.25, x+w_/2-.25, 9); tufts(g, L, rng, [(q, y+rng.uniform(-.2, .2)) for q in gx], 'flora' if i % 2 == 0 else 'tuft', .55, .5, z+.44); [bush(g, L, rng, x+q, y, z+.44, .30, .9, 8, (('bush',), ('leaf0', 'leaf1'))[i % 2]) for q in (-1.4, .1, 1.5)]; col.box((x-w_/2-.05, y-d/2-.05, R), (x+w_/2+.05, y+d/2+.05, R+1.1))
    x, y = -36.8, 46.4; g.box((x-1.9, y-1.7, z), (x+1.9, y+1.7, z+.16), L.c('oak_d'), skip='z'); n = 13; [g.box((x-1.95, y-1.75+3.5*k/n+.006, z+.14), (x+1.95, y-1.75+3.5*(k+1)/n-.006, z+.18), L.c('wood' if k % 3 else 'oak'), bevel=.008, skip='z') for k in range(n)]; telescope(g, L, x+.3, y+.2, z+.18, 1.45, .75, -1.5); g.box((x-1.5, y+.9, z+.18), (x-.7, y+1.4, z+.62), L.c('navy'), bevel=.03, skip='z'); w = Geo(up=1); picture(w, L.p('poster2'), 0, .22, .004, .28, .38); g.add(w, wall((x-1.1, y+.9, z+.18), (0, -1)))
    col.box((x-1.95, y-1.75, R), (x+1.95, y+1.75, R+.18)); col.prism(circle(x+.3, y+.2, .55, 8), R, R+1.8); col.box((x-1.5, y+.9, R), (x-.7, y+1.4, R+.9)); lay.spot('telescope', 'look', '天文部的望远镜', (x+.3, y-1.0, z+.18), 0); lay.stand((x+1.25, y-.3, z+.18), 290, 'work', 'student'); lay.spot('roof_garden', 'look', '屋顶花园', (-28.9, 45.6, z), 180); lay.stand((-24.0, 45.6, z), 270, 'work', 'student')


def compass(g, L, x, y, r=1.95):
    """看台前的地面画：天文部漆在屋面上的方位盘，尖头指北。"""
    z = R+.006; ring = lambda a, b, s, z=z, n=48: g.quads([[(x+a*math.cos(t), y+a*math.sin(t), z), (x+b*math.cos(t), y+b*math.sin(t), z), (x+b*math.cos(u), y+b*math.sin(u), z), (x+a*math.cos(u), y+a*math.sin(u), z)] for t, u in ((k*TAU/n, (k+1)*TAU/n) for k in range(n))], s)
    ring(r-.10, r, L.c('green')); ring(r-.52, r-.47, L.c('white')); ring(.34, .40, L.c('pink'))
    for k in range(24):
        if k % 6: t = k*TAU/24; d, n = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])*.022; c = np.array([x, y]); g.quads([[(*(c+d*(r-.44)-n), z), (*(c+d*(r-.16)-n), z), (*(c+d*(r-.16)+n), z), (*(c+d*(r-.44)+n), z)]], L.c('white'))
    for q, (l, w) in enumerate(((.98, .20), (1.52, .26))):                       # 先画斜向短尖，再画正向长尖
        for k in range(4):
            t = k*TAU/4+(TAU/8 if q == 0 else 0); d, n = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)]); c = np.array([x, y]); tip = c+d*l; e = c+d*w*1.05; zz = z+.004*(q+1); ca, cb = (('sky', 'sky_d') if q == 0 else ('pink', 'red') if k == 1 else ('white', 'green'))
            g.tris([[(*c, zz), (*(e-n*w), zz), (*tip, zz)]], L.c(ca)); g.tris([[(*c, zz), (*tip, zz), (*(e+n*w), zz)]], L.c(cb))
    for k, t in enumerate((0, 90, 180, 270)):
        a = math.radians(t); u = Geo(); u.quad((-.17, -.17, 0), (.17, -.17, 0), (.17, .17, 0), (-.17, .17, 0), L.p('nesw'+str(k))); g.add(u, rotz(math.pi, (x+(r-.285)*math.cos(a), y+(r-.285)*math.sin(a), z+.004)))


def machines(g, col, L, rng, A, lay):
    """东段设备区：四台空调主机、风管、太阳能板，用铁丝网隔开。"""
    z = R; sd, al = L.c('steel_d'), L.c('alu'); gx = 27.0
    for y0, y1 in ((Y0+IN, 47.4), (47.4, 48.6), (48.6, 53.0), (53.0, Y1-IN)):
        [g.box((gx-.035, y-.035, z), (gx+.035, y+.035, z+2.05), L.c('green'), skip='z') for y in (y0, y1)]; mesh_panel(g, L, (gx, y0, z+.08), (gx, y1, z+.08), 1.9); [g.bar((gx, y0, q), (gx, y1, q), .035, L.c('green')) for q in (z+.08, z+1.98)]
    g.bar((gx, 47.4, z+1.45), (gx, 48.6, z+1.45), .035, L.c('green')); w = Geo(up=1); w.box((-.48, -.135, 0), (.48, .135, .018), L.c('alu'), bevel=.004, skip=''); picture(w, L.p('plate_no'), 0, 0, .02, .9, .21, L.c('alu'), .02, .01); g.add(w, wall((gx-.017, 48.0, z+1.45), (-1, 0))); col.wall((gx, Y0+IN), (gx, Y1-IN), 3.0, z=R, t=.2)
    for i in range(4):
        x, y = 29.6+2.55*i, 53.0; g.box((x-1.05, y-.75, z), (x+1.05, y+.75, z+.14), L.c('conc_d'), bevel=.02, skip='z'); g.box((x-.98, y-.68, z+.215), (x+.98, y+.68, z+1.62), L.c('white'), bevel=.04, skip=''); [g.box((x-.86+.0, y-.70, z+.42+.13*k), (x+.86, y-.675, z+.49+.13*k), al, skip='Y') for k in range(8)]; [g.box((x+s*.8-.06, y-.6, z+.14), (x+s*.8+.06, y+.6, z+.22), sd, skip='zZ') for s in (-1, 1)]
        g.lathe([(.56, z+1.60), (.56, z+1.78), (.52, z+1.78), (.50, z+1.66), (0, z+1.66)], (x, y, 0), 20, L.c('dim')); [g.tube([(x+q*math.cos(t), y+q*math.sin(t), z+1.785) for t in np.linspace(0, TAU, 17)[:-1]], .009, 4, al, closed=True) for q in (.2, .36, .5)]; [g.bar((x-.54*math.cos(t), y-.54*math.sin(t), z+1.79), (x+.54*math.cos(t), y+.54*math.sin(t), z+1.79), .014, al) for t in (0, math.pi/2)]
        f = Geo(); f.lathe([(.09, -.03), (.09, .03), (0, .05)], (0, 0, 0), 8, sd)
        for k in range(4): a = k*TAU/4; d = np.array([math.cos(a), math.sin(a), 0]); q = np.array([-d[1], d[0], 0]); u = np.array([0, 0, 1.0]); P = [d*.08-q*.05-u*.015, d*.46-q*.13-u*.03, d*.46+q*.13+u*.03, d*.08+q*.05+u*.015]; f.quads([P, P[::-1]], L.c('alu_d'))
        n = f'A_Fan_{i+1}'; A[n] = (f, np.array([x, y, z+1.71])); lay.mover(n, 'turn', (0, 1, 0), 360, 1.1+.2*i, 'loop')
    g.box((28.4, 54.1, z+.35), (38.6, 54.6, z+.80), al, bevel=.02); [g.box((x-.06, 54.15, z), (x+.06, 54.55, z+.35), sd, skip='zZ') for x in np.arange(29, 38.6, 2.4)]
    for j, y in enumerate((44.3, 47.3)):
        for i in range(6):
            x = 29.4+2.35*i; zz = lambda q: z+.42+(q-(y-.85))*.44; P = [(x-1.1, y-.85, zz(y-.85)), (x+1.1, y-.85, zz(y-.85)), (x+1.1, y+.75, zz(y+.75)), (x-1.1, y+.75, zz(y+.75))]; up = np.array([0, -.40, .916]); Q = [tuple(np.array(p)+up*.045) for p in P]; g.quads([Q], L.c('navy')); g.quads([P[::-1]], al); [g.quads([[P[k], P[(k+1) % 4], Q[(k+1) % 4], Q[k]]], al) for k in range(4)]
            for f in (.25, .5, .75): a, b = np.array(Q[0])*(1-f)+np.array(Q[1])*f, np.array(Q[3])*(1-f)+np.array(Q[2])*f; g.bar(a+up*.004, b+up*.004, .018, al, h=.008)
            for f in (.33, .67): a, b = np.array(Q[0])*(1-f)+np.array(Q[3])*f, np.array(Q[1])*(1-f)+np.array(Q[2])*f; g.bar(a+up*.004, b+up*.004, .018, al, h=.008)
            for sx in (-.9, .9): g.bar((x+sx, y+.6, z), (x+sx, y+.6, zz(y+.6)), .05, sd); g.bar((x+sx, y-.7, z), (x+sx, y-.7, zz(y-.7)), .05, sd)
    for x, y in ((42.2, 53.6), (24.2, 53.8), (20.6, 54.2), (-20.5, 54.4), (-17.0, 54.6)):                     # 蘑菇通风帽
        g.lathe([(.22, 0), (.22, .16), (.15, .20), (.15, .62), (.33, .66), (.34, .74), (.22, .92), (0, .98)], (x, y, z), 12, al); col.prism(circle(x, y, .34, 6), R, R+1.1)
    # 从水箱往东的一段管线和检修跨桥
    for k, y in enumerate((43.55, 43.85)): g.tube([(TX+2.5, y, z+.2), (gx+.6, y, z+.2)], .065-.012*k, 7, L.c('steel')); [g.box((x-.07, y-.11, z), (x+.07, y+.11, z+.14), L.c('conc_d'), bevel=.015, skip='z') for x in np.arange(17.6, 27, 2.2)]
    col.box((TX+2.4, 43.3, R), (gx, 44.1, R+.8)); col.box((TX-12.0, 42.0, R), (TX-2.4, 43.1, R+.8))


def build(g, col, L, rng, A, lay):
    floor(g, L); fence(g, col, L, rng); tank(g, col, L, rng, lay); old_place(g, col, L, rng, lay); house(g, col, L, rng, A, lay); garden(g, col, L, rng, lay); machines(g, col, L, rng, A, lay)
    P = scatter(rng, 26, lambda: (rng.uniform(-42, 25), rng.uniform(43.4, 55)) , 3.0); P = np.array([p for p in P if not (HX0-1.5 < p[0] < HX1+3.6 and p[1] > HY0-1.5) and not (TX-4 < p[0] < TX+3.4 and p[1] < 49.6) and not (p[0] < -23 and p[1] < 49) and abs(p[1]-49.1) > 1.2]); petals(g, L, rng, P, R, (1.1, 1.9), ('petals1',))
    for x, y, a in ((-3.2, 43.9, 0), (3.6, 55.0, 180), (19.4, 55.0, 180), (-18.6, 52.6, 90)): lay.prop('bench_wood', x, y, a, R)
    compass(g, L, .6, 46.55); lay.spot('roof_view', 'photo', '看城市和海', (0.6, 43.9, R), 180); lay.spot('roof_bench', 'sit', '天台长椅', (3.6, 55.0, R+.45), 180); lay.stand((-3.2, 43.9, R+.45), 0, 'sit', 'student'); lay.stand((6.2, 43.8, R), 180, 'lean', 'student'); lay.stand((-16.6, 47.2, R), 100, 'chat', 'student'); lay.stand((-15.4, 46.9, R), 285, 'chat', 'student'); lay.stand((21.6, 47.6, R), 200, 'phone', 'student')
    lay.prop('planter', -5.4, 54.95, 180, R); lay.prop('planter', 7.8, 54.95, 180, R); lay.prop('planter', 9.4, 54.95, 180, R)
