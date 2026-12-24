"""路人网：在走得到的格子里取点，连成贴着路中间的图；四个口子接到边界中点。"""
import math
import numpy as np
import plan as PL
import seal
from nav import Nav, network
from layout import SIZE, WALKTHRU, TRUNK

MOUTH = dict(east=(73., 0.), north=(0., 73.), west=(-73., 0.), south=(0., -73.)); H0, H1, H2 = PL.H0, PL.H1, PL.H2
# 坡顶平台东头：自动铺的网只到西头，night_view、hill_bench 离最近的节点十几米，跟着主角的同伴过不去，手工接一段。
# 编号从起点往后排，-1 是起点；宽度和实测净宽取小。1 和 2 之间隔着 hill_bench 的长凳，经 3 从凳子背后绕。屋顶猫道故意不铺，免得路人上房。
HILL = dict(start=(-19.625, -20.125), nodes=[(-12.0, -18.4), (-4.6, -17.6), (-7.4, -13.4), (-6.9, -15.9)], edges=[(-1, 0, 3.), (0, 1, 3.), (1, 3, 2.4), (3, 2, 2.4)])


def prop_boxes(props):
    """会挡路的公共道具按同尺寸方块算。props: [(id, 位置, yaw, scale)]"""
    o = []
    for id, p, yaw, sc in props:
        if id in WALKTHRU: continue
        w, d, h = SIZE[id]; w, d = (TRUNK[id],) * 2 if id in TRUNK else (w, d); a = math.pi - math.radians(yaw); c, s = math.cos(a), math.sin(a); q = np.array([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]) * sc @ np.array([[c, s], [-s, c]]) + np.asarray(p)[:2]
        V = np.array([(*k, z) for z in (p[2], p[2] + h * sc) for k in q]); F = [f for k in range(4) for f in ([k, (k + 1) % 4, (k + 1) % 4 + 4], [k, (k + 1) % 4 + 4, k + 4])] + [[4, 5, 6], [4, 6, 7]]; o.append((V, np.array(F)))
    return o


def points():
    C = np.array(PL.PLAZA_C); P = []; ins = lambda p: bool(PL.inside(PL.PLAZA, np.array([p]))[0])
    P += [(*PL.MAIN.at(s)[0], H0) for s in np.arange(4., PL.MAIN.len - 3, 9.) if not ins(PL.MAIN.at(s)[0])]
    P += [(*(C + r * np.array([math.cos(a), math.sin(a)])), H0) for r, n in ((12.6, 12), (4.6, 6)) for a in np.arange(n) * 2 * math.pi / n]
    for k, l in PL.LANES.items(): h = H0 if k in seal.LV0 else H1 if k == 'half' else H2; P += [(*l.at(s)[0], h) for s in np.linspace(1.2, l.len - 1.2, max(2, int(round(l.len / 8.)) + 1)) if h > .2 or not ins(l.at(s)[0])]
    for a, b, w, za, zb in PL.STAIRS.values(): u = (b - a) / np.linalg.norm(b - a); P += [(*(a - u), za), (*((a + b) / 2), (za + zb) / 2), (*(b + u), zb)]
    import catpath as K; P += [tuple((K.FR @ np.array([x, y, z, 1.]))[:3]) for x, y, z in K.WAY]; return P


def build(L_, V, F, log=print):
    """V,F 静态碰撞（不含可拆的围挡）。写进 L_.nodes/edges，返回 Nav。"""
    seed = next(s['p'] for s in L_.spawns if s['id'] == 'plaza'); nv = Nav(V, F, [seed], extra=prop_boxes([(p['id'], p['p'], p['yaw'], p['scale']) for p in L_.props])); nv.clear(); N, E = network(nv, points()); N = [np.array(p) for p in N]
    for k, m in MOUTH.items():
        q = np.array([*m, H0]); i = min(range(len(N)), key=lambda j: np.linalg.norm(N[j] - q))
        if np.linalg.norm(N[i][:2] - q[:2]) < .8: N[i] = q; continue
        e = np.array([m[0] * .9975, m[1] * .9975, H0]); c = sorted(range(len(N)), key=lambda j: np.linalg.norm(N[j] - q))[:8]; j = next((j for j in c if nv.seg(N[j], e) > .4), c[0]); N.append(q); E.append((j, len(N) - 1, round(min(5.6, 2 * max(nv.seg(N[j], e), .4)), 2)))
    for _ in range(3):                                      # 剪掉拐角处多出来的短刺
        deg = np.zeros(len(N), int); [deg.__setitem__(i, deg[i] + 1) for a, b, _ in E for i in (a, b)]; end = lambda i: deg[i] == 1 and min(np.linalg.norm(N[i][:2] - np.array(m)) for m in MOUTH.values()) > .1 and N[i][2] < 5.5
        E = [e for e in E if not ((end(e[0]) or end(e[1])) and np.linalg.norm(N[e[0]] - N[e[1]]) < 4.6)]
    used = sorted({i for a, b, _ in E for i in (a, b)}); re = {o: n for n, o in enumerate(used)}; L_.nodes = [N[i] for i in used]; L_.edges = [(re[a], re[b], w) for a, b, w in E]
    s = np.array([*HILL['start'], H2]); a = min(range(len(L_.nodes)), key=lambda i: np.linalg.norm(L_.nodes[i] - s)); b = len(L_.nodes); L_.nodes += [np.array([*p, H2]) for p in HILL['nodes']]
    for i, j, w in HILL['edges']: p, q = (b + i if i >= 0 else a), b + j; L_.edges.append((p, q, round(min(w, 2 * nv.seg(L_.nodes[p], L_.nodes[q])), 2)))
    return nv
