"""云端回廊的拓扑：格子、层高、门闸、开关、路网，以及「能按顺序解开、怎么走都不卡死」的求解器。

纯 Python，不依赖 Blender。坐标一律 Unity：x 东、y 上、z 北，原点在入口。
格子 (列 c, 行 r, 层 L)：20×20 格，每格 6.6 米，x = -66 + 6.6(c+0.5)，z = 6.6(r+0.5)，y = 3.84 L。
"""
import heapq, itertools, math
from collections import defaultdict

P = 6.6            # 格距
H = 3.84           # 一层高 = 23 级 × 0.167
X0 = -66.0
N = 20
RUN = 4.6          # 跑步速度 米/秒
BOSS_C = (0.0, 117.5)
BOSS_R = 14.5


def cx(c): return X0 + P * (c + 0.5)
def cz(r): return P * (r + 0.5)
def ly(L): return H * L


class Maze:
    def __init__(self):
        self.cells = {}                 # (c,r,L) -> dict(zone, room, kind)
        self.links = {}                 # frozenset({a,b}) -> gate 名或 None
        self.stairs = {}                # (c,r) -> dict(low, dir)
        self.extra = {}                 # 特殊路网节点 名 -> (x,y,z)
        self.extra_links = []           # (a, b, 宽, gate)
        self.gates = {}                 # gate 名 -> dict
        self.switches = []              # dict(id, kind, node, opens)
        self.shift = {}                 # 节点不在格子正中的，写实际位置
        self.beds = set()               # 被花坛占住的格子，路网不走
        self.taken = set()              # 被座椅、填单台占住的格子边，路网不走

    # ---- 画格子 ----
    def cell(self, c, r, L, zone, room=None, kind='floor'):
        k = (c, r, L)
        if k not in self.cells:
            self.cells[k] = dict(zone=zone, room=room, kind=kind)
        elif room and not self.cells[k]['room']:
            self.cells[k]['room'] = room
        return k

    def link(self, a, b, gate=None):
        self.links[frozenset((a, b))] = gate

    def path(self, zone, L, *pts, room=None):
        prev = None
        for c, r in pts:
            if prev is None:
                self.cell(c, r, L, zone, room)
            else:
                pc, pr = prev
                assert pc == c or pr == r, (prev, (c, r))
                dc = (c > pc) - (c < pc); dr = (r > pr) - (r < pr)
                x, y = pc, pr
                while (x, y) != (c, r):
                    a = self.cell(x, y, L, zone, room)
                    x += dc; y += dr
                    self.link(a, self.cell(x, y, L, zone, room))
            prev = (c, r)

    def room(self, zone, L, c0, r0, c1, r1, name):
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                self.cell(c, r, L, zone, name)
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                if c < c1: self.link((c, r, L), (c + 1, r, L))
                if r < r1: self.link((c, r, L), (c, r + 1, L))

    def stair(self, zone, c, r, L, up):
        """占一格的直跑楼梯：从 L 上到 L+1，up 是上行方向 'N' 或 'S'。节点层号写 L+0.5。"""
        k = (c, r, L + 0.5)
        self.cells[k] = dict(zone=zone, room=None, kind='stair')
        self.stairs[(c, r)] = dict(low=L, up=up)
        d = 1 if up == 'N' else -1
        self.link(k, (c, r - d, L)); self.link(k, (c, r + d, L + 1))


def build():
    m = Maze()
    # ================= 一区 取号大厅 =================
    m.room(1, 0, 8, 0, 11, 1, 'plaza')
    # --- 西翼：排队区 ---
    m.path(1, 0, (7, 1), (0, 1), (0, 2), (8, 2), (8, 3), (1, 3))
    m.room(1, 0, 0, 3, 1, 6, 'lounge')
    m.path(1, 0, (0, 1), (0, 0), (3, 0))                       # 死路：宝箱
    m.path(1, 0, (5, 1), (5, 0), (7, 0))                       # 死路：字条
    m.path(1, 0, (7, 3), (7, 5))                               # 死路：宝箱
    m.path(1, 0, (8, 3), (8, 4))                               # 死路：观钟台
    m.room(1, 0, 3, 4, 6, 5, 'forms')
    m.link((5, 3, 0), (5, 4, 0)); m.link((4, 5, 0), (4, 6, 0))
    m.path(1, 0, (1, 4), (2, 4), (2, 5))                       # 死路：宝箱
    m.path(1, 0, (1, 6), (8, 6), (8, 5))
    # --- 东翼：叫号区 ---
    m.path(1, 0, (12, 1), (12, 0), (19, 0), (19, 6), (17, 6), (17, 4))
    m.room(1, 0, 13, 2, 16, 5, 'calling')
    m.link((17, 4, 0), (16, 4, 0))
    m.room(1, 0, 11, 2, 12, 5, 'vip')                          # 取号机 C 在最里面
    m.link((13, 3, 0), (12, 3, 0))
    m.link((14, 5, 0), (14, 6, 0)); m.path(1, 0, (14, 6), (11, 6))
    m.path(1, 0, (12, 1), (14, 1))                             # 死路
    m.path(1, 0, (19, 1), (15, 1))                             # 死路：贵宾候号室
    m.path(1, 0, (19, 3), (18, 3), (18, 6))                    # 回环
    m.link((16, 2, 0), (17, 2, 0)); m.path(1, 0, (17, 2), (17, 3))  # 死路
    # ================= 二区 窗口长廊 =================
    m.room(2, 0, 9, 7, 10, 12, 'nave')
    m.path(2, 0, (11, 7), (10, 7))
    # --- 西下层：文件分拣室（方形回旋） ---
    m.path(2, 0, (8, 8), (5, 8), (5, 11), (8, 11), (8, 9), (6, 9), (6, 10), (7, 10))
    m.link((9, 8, 0), (8, 8, 0))
    # --- 东 ---
    m.path(2, 0, (11, 12), (11, 13), (19, 13))
    m.stair(2, 19, 12, 0, 'S'); m.cell(19, 11, 1, 2)
    m.stair(2, 19, 10, 1, 'S'); m.cell(19, 9, 2, 2)
    m.path(2, 2, (19, 9), (19, 7), (13, 7))
    m.path(2, 2, (17, 7), (17, 10))
    m.path(2, 1, (19, 11), (17, 11))                           # 死路：峡谷看台
    m.path(2, 2, (14, 10), (11, 10))
    m.path(2, 0, (11, 12), (11, 8), (14, 8), (14, 11), (11, 11))     # 后台回环
    m.room(2, 0, 12, 9, 13, 10, 'archive')
    m.path(2, 0, (13, 11), (13, 12), (12, 12))                 # 死路
    m.cell(13, 9, 2, 2)                                        # 旋转楼梯顶
    m.link((13, 9, 2), (13, 10, 2))
    m.link((13, 9, 0), (13, 9, 2))                             # 旋转楼梯
    # --- 西上层 ---
    m.path(2, 2, (8, 10), (8, 7), (0, 7))
    m.cell(2, 9, 2, 2, 'island'); m.cell(0, 9, 2, 2)
    m.stair(2, 0, 10, 1, 'S'); m.cell(0, 11, 1, 2)
    m.path(2, 1, (0, 11), (0, 13), (8, 13))
    m.path(2, 1, (0, 12), (4, 12), (4, 13))                    # 回环：瀑布背后
    m.path(2, 1, (5, 13), (5, 12), (6, 12))                    # 死路
    m.path(2, 1, (8, 13), (8, 12), (7, 12))                    # 死路
    # ================= 三区 满意度中庭（全在一层，y=3.84） =================
    m.room(3, 1, 7, 14, 12, 14, 'court_c')
    for side in (0, 1):
        f = (lambda c: c) if side == 0 else (lambda c: 19 - c)
        tag = 'garden_w' if side == 0 else 'garden_e'
        m.path(3, 1, (f(6), 14), (f(0), 14), (f(0), 19), (f(6), 19), (f(6), 15), (f(5), 15))
        m.link((f(6), 14, 1), (f(7), 14, 1))
        a, b = sorted((f(1), f(3)))
        m.room(3, 1, a, 16, b, 18, tag)
        m.link((f(2), 16, 1), (m.cell(f(2), 15, 1, 3)))
    # 西：完整的样子
    m.path(3, 1, (5, 15), (4, 15), (4, 17), (3, 17))
    m.path(3, 1, (6, 17), (5, 17), (5, 18), (4, 18)); m.path(3, 1, (5, 17), (5, 16))   # 死路：碑林
    # 东：镜像路线塌了一段，要从裂缝里穿过去
    m.path(3, 1, (16, 17), (15, 17), (15, 15))                 # 死路（镜像的那条路，另一头塌了）
    m.path(3, 1, (14, 15), (14, 18), (16, 18))
    for k in ((14, 17, 1), (14, 18, 1), (15, 18, 1), (14, 16, 1)):
        m.cells[k]['room'] = 'crack'

    # ================= 门闸与开关 =================
    def gate(name, a, b, kind, label=''):
        m.link(a, b, name); m.gates[name] = dict(a=a, b=b, kind=kind, label=label)

    gate('A_Gate_A', (8, 1, 0), (7, 1, 0), 'ticket', 'A')
    gate('A_Gate_B', (11, 1, 0), (12, 1, 0), 'ticket', 'B')
    gate('A_Gate_C', (11, 6, 0), (11, 7, 0), 'ticket', 'C')
    gate('A_Gate_D', (10, 12, 0), (11, 12, 0), 'ticket', 'D')
    gate('A_Pass_1', (8, 5, 0), 'B5', 'pass')
    gate('A_Pass_2', 'B6', 'N7', 'pass')
    gate('A_Pass_3', 'N13', 'C14', 'pass')
    gate('A_Pass_4', (8, 10, 0), 'N10', 'pass')
    gate('A_Pass_5', (12, 9, 0), (12, 8, 0), 'pass')
    gate('A_Pass_6', (2, 15, 1), (2, 14, 1), 'pass')
    gate('A_Pass_7', (17, 15, 1), (17, 14, 1), 'pass')
    gate('A_Mirror_Door', (6, 13, 1), (6, 14, 1), 'mirror')
    gate('A_Cloud_Bridge_1', (17, 10, 2), (14, 10, 2), 'bridge')
    gate('A_Cloud_Bridge_2', (2, 7, 2), (2, 9, 2), 'bridge')
    gate('A_Cloud_Bridge_3', (2, 9, 2), (0, 9, 2), 'bridge')
    gate('A_Gate_West', 'C14', 'D1', 'final', '西')
    gate('A_Gate_East', 'D1', 'D2', 'final', '东')
    for g in list(m.links):                                    # 名字节点不进格子连接表
        if any(isinstance(k, str) for k in g): del m.links[g]

    S = m.switches.append
    S(dict(id='ticket_a', kind='terminal', node=(8, 0, 0), opens=['A_Gate_A']))
    S(dict(id='ticket_b', kind='terminal', node=(0, 5, 0), opens=['A_Gate_B']))
    S(dict(id='ticket_c', kind='terminal', node=(11, 5, 0), opens=['A_Gate_C']))
    S(dict(id='ticket_d', kind='terminal', node=(7, 10, 0), opens=['A_Gate_D']))
    S(dict(id='lever_1', kind='lever', node=(8, 5, 0), opens=['A_Pass_1']))
    S(dict(id='lever_2', kind='lever', node='N7', opens=['A_Pass_2']))
    S(dict(id='lever_3', kind='lever', node='C14', opens=['A_Pass_3']))
    S(dict(id='lever_4', kind='lever', node=(8, 10, 0), opens=['A_Pass_4']))
    S(dict(id='lever_5', kind='lever', node=(12, 9, 0), opens=['A_Pass_5']))
    S(dict(id='lever_6', kind='lever', node=(2, 15, 1), opens=['A_Pass_6']))
    S(dict(id='lever_7', kind='lever', node=(17, 15, 1), opens=['A_Pass_7']))
    S(dict(id='bridge_1', kind='lever', node=(13, 7, 2), opens=['A_Cloud_Bridge_1']))
    S(dict(id='bridge_2', kind='lever', node=(0, 7, 2), opens=['A_Cloud_Bridge_2']))
    S(dict(id='bridge_3', kind='plate', node=(2, 9, 2), opens=['A_Cloud_Bridge_3']))
    S(dict(id='rate_west', kind='terminal', node=(2, 17, 1), opens=['A_Gate_West']))
    S(dict(id='rate_east', kind='terminal', node=(17, 17, 1), opens=['A_Gate_East']))

    # ================= 路网 =================
    E = m.extra
    E['START'] = (0, 0, 2.0)
    E['P0'] = (0, 0, cz(0)); E['P1'] = (0, 0, cz(1))
    for r in range(2, 7): E['B%d' % r] = (0, 0, cz(r))
    for r in range(7, 13): E['N%d' % r] = (0, 0, cz(r))
    E['N13'] = (0, H / 2, cz(13))
    E['S10'] = (0, 2 * H, cz(10))
    E['C14'] = (0, H, cz(14))
    E['D1'] = (0, H, 101.0); E['D2'] = (0, H, 104.4)
    for i in range(12):
        a = math.radians(-90 + 30 * i)
        E['R%d' % i] = (BOSS_C[0] + 9.2 * math.cos(a), H, BOSS_C[1] + 9.2 * math.sin(a))
    X = lambda a, b, w=6.0, g=None: m.extra_links.append((a, b, w, g))
    X('START', 'P0', 6); X('P0', 'P1', 6)
    X('P0', (8, 0, 0)); X('P0', (11, 0, 0)); X('P1', (8, 1, 0)); X('P1', (11, 1, 0))
    X('P1', 'B2', 6)
    for r in range(2, 6): X('B%d' % r, 'B%d' % (r + 1), 6)
    X('B5', (8, 5, 0), 5.0, 'A_Pass_1'); X('B6', 'N7', 5.0, 'A_Pass_2')
    for r in range(7, 13): X('N%d' % r, 'N%d' % (r + 1), 6.0)
    X('N13', 'C14', 5.0, 'A_Pass_3')
    X('N7', (11, 7, 0), 5.4); X('N8', (8, 8, 0), 5.4); X('N10', (8, 10, 0), 5.0, 'A_Pass_4')
    X('N12', (11, 12, 0), 5.0, 'A_Gate_D')
    X('S10', (11, 10, 2), 5.4); X('S10', (8, 10, 2), 5.4)
    X('C14', (8, 14, 1)); X('C14', (11, 14, 1))
    X('C14', 'D1', 5.0, 'A_Gate_West'); X('D1', 'D2', 5.0, 'A_Gate_East')
    X('D2', 'R0', 5.5)
    for i in range(12): X('R%d' % i, 'R%d' % ((i + 1) % 12), 6)
    # 花园：四角是花坛，中间机器背后立着大手臂，从两边绕过去
    for t, f in (('W', lambda c: c), ('E', lambda c: 19 - c)):
        x = cx(f(2)); m.beds |= {(f(c), r, 1) for c in (1, 3) for r in (16, 18)} - {(16, 18, 1)}      # 东边这一角被裂缝吞了，正好是路
        E['G%s1' % t] = (x - 3.5, H, 120.4); E['G%s2' % t] = (x + 3.5, H, 120.4)
        m.shift[(f(2), 17, 1)] = (x, H, cz(17) - 1.6); m.shift[(f(2), 18, 1)] = (x, H, 123.9)
        for i in '12': X((f(2), 17, 1), 'G%s%s' % (t, i), 3.0); X('G%s%s' % (t, i), (f(2), 18, 1), 2.4)
    m.taken = {frozenset(q) for q in (((0, 4, 0), (1, 4, 0)), ((5, 4, 0), (5, 5, 0)), ((6, 4, 0), (6, 5, 0)), ((2, 17, 1), (2, 18, 1)), ((17, 17, 1), (17, 18, 1)))}
    m.shift.update({(7, 10, 0): (-15.2, 0, 68.7), (0, 5, 0): (-62.6, 0, 36.3), (8, 5, 0): (-9.9, 0, 36.6), (13, 9, 0): (cx(13) - 1.9, 0, cz(9) + 3.0), (13, 9, 2): (cx(13) - 1.1, 2 * H, cz(9) + 2.55), (15, 15, 1): (37.4, H, cz(15)), (3, 5, 0): (cx(3), 0, 36.6), (4, 5, 0): (cx(4), 0, 36.6), (5, 5, 0): (cx(5), 0, 36.6), (6, 5, 0): (cx(6), 0, 36.6), (0, 3, 0): (-62.7, 0, cz(3)), (0, 4, 0): (-62.7, 0, cz(4)), (1, 4, 0): (-56.1, 0, cz(4))})
    # 格子里被特殊节点代替的中间格
    m.skip = {(9, r, 0) for r in range(0, 13)} | {(10, r, 0) for r in range(0, 13)} | {(9, 14, 1), (10, 14, 1)}
    return m


def node_pos(m, k):
    if isinstance(k, str): return m.extra[k]
    if k in m.shift: return m.shift[k]
    c, r, L = k
    return (cx(c), ly(L), cz(r))


def graph(m):
    """路网：节点表与带门闸条件的边。"""
    nodes = [k for k in m.cells if k not in m.skip and k not in m.beds] + list(m.extra)
    adj = defaultdict(list); edges = []
    def add(a, b, w, g):
        pa, pb = node_pos(m, a), node_pos(m, b)
        d = math.hypot(pa[0] - pb[0], pa[2] - pb[2])
        d = math.hypot(d, pa[1] - pb[1]) if d > 0.1 else 22.0          # 旋转楼梯实际走的弧长
        edges.append((a, b, w, g, d)); adj[a].append((b, d, g)); adj[b].append((a, d, g))
    for l, g in m.links.items():
        a, b = tuple(l)
        if a in m.skip or b in m.skip or a in m.beds or b in m.beds or l in m.taken: continue
        if g and g.startswith('A_Pass') or g and g.startswith('A_Gate'): w = 5.0
        elif g: w = 5.4
        else: w = 5.6
        if m.cells[a]['kind'] == 'stair' or m.cells[b]['kind'] == 'stair': w = 5.4
        if abs(a[2] - b[2]) >= 1.5: w = 2.4                            # 旋转楼梯（支路）
        add(a, b, w, g)
    for a, b, w, g in m.extra_links: add(a, b, w, g)
    return nodes, edges, adj


NEAR = {'A_Mirror_Door'}          # 靠近自动开，不算锁


def shortest(adj, src, opened):
    dist = {src: 0.0}; prev = {}; h = [(0.0, 0, src)]; n = itertools.count(1)
    while h:
        d, _, u = heapq.heappop(h)
        if d > dist[u]: continue
        for v, w, g in adj[u]:
            if g and g not in opened and g not in NEAR: continue
            nd = d + w
            if nd < dist.get(v, 1e18) - 1e-9:
                dist[v] = nd; prev[v] = u; heapq.heappush(h, (nd, next(n), v))
    return dist, prev


def solve(m, adj, src='START', goal='R0'):
    """在（位置, 已开门闸集合）上求最短通关路线。开关一按就开、不再关。"""
    sw = m.switches
    start = (src, frozenset()); best = {start: 0.0}; prev = {}
    h = [(0.0, 0, start)]; n = itertools.count(1); cache = {}
    while h:
        d, _, s = heapq.heappop(h)
        if d > best[s] + 1e-9: continue
        pos, op = s
        if pos == goal:
            order = []; cur = s
            while cur in prev: cur, leg, via = prev[cur]; order.append((via, leg))
            return d, order[::-1]
        key = (pos, op)
        if key not in cache: cache[key] = shortest(adj, pos, op)
        dist, pv = cache[key]
        cand = [(goal, None)] + [(x['node'], x) for x in sw if not set(x['opens']) <= op]
        for node, x in cand:
            if node not in dist: continue
            leg = [node]
            while leg[-1] != pos: leg.append(pv[leg[-1]])
            t = (node, op | set(x['opens']) if x else op)
            nd = d + dist[node]
            if nd < best.get(t, 1e18) - 1e-9:
                best[t] = nd; prev[t] = (s, leg[::-1], x['id'] if x else 'boss'); heapq.heappush(h, (nd, next(n), t))
    return None


def prove(m, edges, goal='R0'):
    """两种实现方式都证明不卡死：
    latch  开关只开不关；toggle 开关再按一次会关上。
    先把没有门闸的边缩成「区域」，再穷举（门闸状态, 主角所在连通块），看每个可达状态是否都还能到头目厅。"""
    par = {}
    def find(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, w, g, d in edges:
        if not g or g in NEAR: par[find(a)] = find(b)
        else: find(a); find(b)
    regs = {}
    rid = lambda k: regs.setdefault(find(k), len(regs))
    names = sorted(g for g in m.gates if g not in NEAR); bit = {g: 1 << i for i, g in enumerate(names)}
    ge = [(rid(a), rid(b), bit[g]) for a, b, w, g, d in edges if g and g not in NEAR]
    sw = [(rid(x['node']), sum(bit[g] for g in x['opens'] if g in bit)) for x in m.switches]
    start, end = rid('START'), rid(goal); n = len(regs); memo = {}
    def comps(mask):                                   # 每个区域所在连通块，写成区域位掩码
        if mask in memo: return memo[mask]
        lab = [1 << i for i in range(n)]
        for a, b, q in ge:
            if mask & q and lab[a] != lab[b]:
                u = lab[a] | lab[b]
                for i in range(n):
                    if u >> i & 1: lab[i] = u
        memo[mask] = lab
        return lab
    out = dict(regions=n, gates=len(names), switches=len(sw))
    for mode in ('latch', 'toggle'):
        s0 = (0, comps(0)[start]); seen = {s0}; todo = [s0]; rev = defaultdict(list)
        while todo:
            st = todo.pop(); mask, reg = st
            for r, q in sw:
                if not reg >> r & 1: continue
                nm = mask | q if mode == 'latch' or mask & q != q else mask & ~q
                if nm == mask: continue
                t = (nm, comps(nm)[r]); rev[t].append(st)
                if t not in seen: seen.add(t); todo.append(t)
        good = {s for s in seen if s[1] >> end & 1}; stack = list(good)
        while stack:
            for k in rev[stack.pop()]:
                if k not in good: good.add(k); stack.append(k)
        out[mode] = dict(states=len(seen), can_finish=len(good), stuck=len(seen) - len(good))
    return out


def topology(m, nodes, edges):
    """回环数（独立环）、死路数。"""
    deg = defaultdict(int); par = {}
    def find(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    loops = 0
    plain = [e for e in edges]
    for a, b, w, g, d in plain:
        deg[a] += 1; deg[b] += 1
        ra, rb = find(a), find(b)
        if ra == rb: loops += 1
        else: par[ra] = rb
    ends = [k for k in nodes if deg[k] == 1 and k != 'START']
    return loops, ends, len({find(k) for k in nodes})


def ascii(m, L):
    rows = []
    for r in range(N - 1, -1, -1):
        top = ''; mid = ''
        for c in range(N):
            k = (c, r, L); has = k in m.cells
            up = (c, r + 1, L)
            conn = frozenset((k, up)) in m.links
            top += '+' + ('  ' if conn or not (has or up in m.cells) else '--')
            lf = (c - 1, r, L); conn = frozenset((k, lf)) in m.links
            mid += (' ' if conn or not (has or lf in m.cells) else '|') + ('  ' if has else '##')
        rows += [top, mid + '  r%d' % r]
    return '\n'.join(rows)


if __name__ == '__main__':
    m = build(); nodes, edges, adj = graph(m)
    import sys
    if '--map' in sys.argv:
        for L in (0, 1, 2): print('L%d' % L); print(ascii(m, L))
    d, order = solve(m, adj)
    print('最短通关 %.0f 米 = %.2f 分' % (d, d / RUN / 60))
    acc = 0
    for via, leg in order:
        ln = sum(math.dist(node_pos(m, a), node_pos(m, b)) for a, b in zip(leg, leg[1:])); acc += ln
        print('  %-10s %5.0f 米  累计 %5.0f' % (via, ln, acc))
    allg = frozenset(m.gates)
    dd, _ = shortest(adj, 'START', allg)
    print('全开近路 %.0f 米 = %.1f 秒' % (dd['R0'], dd['R0'] / RUN))
    print('证明', prove(m, edges))
    loops, ends, comps = topology(m, nodes, edges)
    print('独立回环', loops, '死路', len(ends), ends, '连通块', comps, '节点', len(nodes))
