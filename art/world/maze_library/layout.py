"""静默书库：收尾。补地面碰撞体，在碰撞体上实量路网，摆引路灯，写出 layout.json 的内容。"""
import math
import numpy as np
import level as L
import kit as K
import world as W
import nav
from kit import facing
from world import R, uni, yaw_of, note_stand

GUIDES = {'term1': ('A_Guide_1', (11, 2), 'gate1'), 'term2': ('A_Guide_2', None, 'gate2'), 'term3': ('A_Guide_3', (9, 13), 'gate3')}
SINK = .10                                                                                # 引路灯的光花平时沉在地板下面这么深
NODE_KEY = lambda n: (isinstance(n, str), str(n)) if isinstance(n, str) else (False, f'{n[1]:02d}{n[0]:02d}')

def grounds(w):
    """三大片地面的碰撞面（竖井、环沟、坡道自带）。"""
    for x0, x1, y0, y1, z in ((-67.2, 17.7, -.7, 70.2, 0), (17.5, 67.2, -.7, 21.0, 0), (-67.2, 67.2, 69.8, 133.7, 8)): w.cq([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])

def measure(w):
    """沿每条路段从头走到尾：走不通的剔掉，走得通的量出最窄处净宽。"""
    s = w.nav = nav.Nav(w.col['C_static']); w.cut, w.wide = [], {}
    for e in sorted(w.E, key=lambda e: sorted(map(NODE_KEY, e))):
        a, b = sorted(e, key=NODE_KEY); ok, pts = s.walk(L.pos(a), L.pos(b))
        if ok: w.wide[e] = round(min(s.width(pts), 7.0), 2)
        else: w.cut.append((a, b))
    w.stats = L.stats(w.cut); cut = {frozenset(e) for e in w.cut}; w.adj = {a: {b: v for b, v in nb.items() if frozenset((a, b)) not in cut} for a, nb in w.adj.items()}; w.nodes = sorted((n for n in w.adj if w.adj[n]), key=NODE_KEY)

def guides(w):
    """引路灯：铜圈嵌在地上，光花沉在地板下，谜题解开后升起来。"""
    g = w.g; w.guide = {}
    for tid, (name, goal, gate) in GUIDES.items():
        P = []
        if goal is None: P = [(L.WELL[0] + 14.9 * math.cos(math.radians(a)), L.WELL[1] + 14.9 * math.sin(math.radians(a)), 0.0) for a in (272.6, 276.6, 280.6)]
        else:
            at = next(s['at'] for s in L.SWITCHES if s['id'] == tid); _, pv = L.dijkstra(w.adj, at, {'short1', 'short2', 'shelf1', 'gate1'} & set() | ({'shelf3', 'short3'} if tid == 'term3' else set())); N = [np.array(L.pos(n)) for n in L.track(pv, at, goal)]
            for a, b in zip(N, N[1:]):
                d = b - a; l = np.linalg.norm(d); r = np.array([d[1], -d[0], 0]) / l
                for t in (.25, .75) if l > 5 else (.5,): P.append(tuple(a + d * t + r * 1.62))
        keep = []
        for p in P:
            z = w.nav.floor(p[0], p[1], p[2])
            if z is not None and w.nav.t.find_nearest((p[0], p[1], z + .5), .45)[0] is None and all(math.dist(p[:2], q[:2]) > (2.2 if goal else .9) for q in keep): keep.append((p[0], p[1], z))
        for p in keep: K.guide_lamp(g, facing(*p, 0), True)
        c = keep[len(keep) // 2]
        with g.on(name, (c[0], c[1], c[2] - SINK)):
            for p in keep: K.guide_lamp(g, facing(p[0], p[1], p[2] - SINK, 0), False)
        w.mover(name, 'slide', [0, 1, 0], SINK, .8, 'switch'); w.guide[tid] = keep

def last(w):
    """头目厅里的最后一张字条。"""
    note_stand(w, 'note11', facing(2.6, 124.2, L.UP, 205))

def merge_lamps(w, d=2.8):
    """挨得很近的灯合成一盏，省得游戏里灯池装不下。"""
    out = []
    for l in w.lamps:
        for o in out:
            if o[5] == l[5] and abs(o[2] - l[2]) < 1.4 and math.dist(o[:2], l[:2]) < d: n = o[6]; o[:3] = [(o[i] * n + l[i]) / (n + 1) for i in range(3)]; o[3] = min(16.0, max(o[3], l[3]) + .4); o[6] = n + 1; break
        else: out.append([*l, 1])
    w.lamps = [tuple(o[:6]) for o in out]

def stand_by(w, p, want=1.45):
    """物件旁边能站人的点：优先朝最近的路点。"""
    n = min((L.pos(n) for n in w.nodes), key=lambda q: math.dist(q, p)); a0 = math.atan2(n[1] - p[1], n[0] - p[0])
    for r in (want, want + .3, want + .6):
        for k in range(12):
            a = a0 + (k + 1) // 2 * (1 if k % 2 else -1) * math.radians(30); x, y = p[0] + r * math.cos(a), p[1] + r * math.sin(a); z = w.nav.floor(x, y, p[2])
            if z is not None and w.nav.clear(x, y, z, .45): return (x, y, z)
    raise AssertionError(('没有站的地方', p))

def finish(w):
    grounds(w); last(w); measure(w); guides(w); merge_lamps(w); return w

def layout(w):
    """拼出 layout.json。规格之外多给的字段都写在 README 里。"""
    ix = {n: i for i, n in enumerate(w.nodes)}; edges = []
    for a in w.nodes:
        for b in w.adj[a]:
            if ix[a] < ix[b]: edges.append([ix[a], ix[b], w.wide[frozenset((a, b))]])
    objs = lambda sid: [o for k in next(s['opens'] for s in L.SWITCHES if s['id'] == sid) for o in W.OBJ[k]]
    sw = []
    for s in L.SWITCHES:
        p, yaw, book = w.dev[s['id']]; e = dict(id=s['id'], kind=s['kind'], pos=uni(p), yaw=yaw, opens=objs(s['id']) + ([GUIDES[s['id']][0]] if s['id'] in GUIDES else []) + ([book] if book else []))
        if s['kind'] == 'terminal': t = L.TERMINALS[s['id']]; e.update(prompt=t['prompt'], fields=t['fields'], options=t['options'], answer=t['answer'], clues=s['clues'])
        sw.append(e)
    foes = []
    for i, (zn, pts) in enumerate(L.ENEMIES):
        r = [pts[0]]
        for a, b in zip(pts, pts[1:]): _, pv = L.dijkstra(w.adj, a, set()); r += L.track(pv, a, b)[1:]
        foes.append(dict(id=f'enemy{i + 1:02d}', zone=zn, route=[ix[n] for n in r]))
    gates = [dict(id=k, kind=g['kind'], name=g['name'], objects=W.OBJ[k], switch=next(s['id'] for s in L.SWITCHES if k in s['opens']), edge=[ix[g['edge'][0]], ix[g['edge'][1]]]) for k, g in L.GATES.items()]
    A = lambda name, x0, x1, y0, y1, z: dict(name=name, center=[round((x0 + x1) / 2, 2), round((y0 + y1) / 2, 2)], size=[round(x1 - x0, 2), round(y1 - y0, 2)], zone=z)
    snd = [('前厅', 0, 7, 3, 16), ('倒悬阅览厅', *L.DOME, 3, 22), ('目录深井', *L.WELL, 0, 30), ('夜读温室', *L.TREE, 11, 30), ('前庭', 0, 84, 11, 22), ('未寄出室', *L.BOSS, 11, 22)]
    return dict(key='maze_library', version=1, spawns=[dict(id='entrance', pos=[0, 0, 2.2], yaw=0)], doors=[dict(id='exit', name='离开静默书库', pos=[0, 0, 1.3], yaw=180, width=3.0)], spots=w.spots, stands=[],
                walk=dict(nodes=[uni(L.pos(n)) for n in w.nodes], edges=edges), props=[], lamps=[dict(pos=uni(l), color=l[4], range=round(l[3], 1), kind=l[5]) for l in w.lamps], sounds=[dict(kind='indoor', pos=[x, z, y], radius=r) for _, x, y, z, r in snd], movers=w.movers,
                areas=[A('未寄出室', -17.5, 17.5, 98, 133, 3), A('前厅', -10.5, 10.5, 0, 14, 1), A('开架阅览', -66.5, 17.5, 0, 70, 1), A('目录深井', 17.5, 66.5, 0, 70, 2), A('夜读温室', -66.5, 66.5, 70, 133, 3)],
                beacons=[dict(id=b, pos=uni(stand_by(w, w.dev[b][0])), model=uni(w.dev[b][0])) for b, _ in L.BEACONS], chests=[dict(id=c, pos=uni(w.chest[c][0]), yaw=w.chest[c][1], tier=t) for c, _, t in L.CHESTS], enemies=foes, switches=sw,
                notes=[dict(id=n, pos=uni(w.dev[n][0]), yaw=w.dev[n][1], text=t) for n, (_, t) in L.NOTES.items()], boss=dict(pos=[0, 8.3, 114.3], yaw=180, radius=12.0), gates=gates)
