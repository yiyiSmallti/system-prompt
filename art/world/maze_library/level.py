"""静默书库：关卡数据和求解器（不依赖 bpy）。

坐标：建模一律用 Blender 轴向（x 东、y 北、z 上），写进 layout.json 时换成 Unity 的 [x, z, y]。
格子 7×7 米，列 c=0..18（西→东），行 r=0..18（南→北）；入口在 (0,0)，中心列 c=9 就是中轴线。
"""
import heapq, itertools, math

P = 7.0                      # 格距
T = 1.0                      # 书架墙厚（两面书架背靠背）
UP = 8.0                     # 三区和头目厅的地面高度
DEEP = -8.0                  # 竖井井底和环沟的地面高度
WELL = (42.0, 45.5)          # 竖井圆心
R_VOID, R_IN, R_OUT = 12.0, 17.5, 18.9   # 井口、回廊外缘（卡片柜墙面）、塔外墙
DOME = (-42.0, 38.5)         # 一区穹顶阅览厅
TREE = (-42.0, 101.5)        # 三区书树
BOSS = (0.0, 115.5)          # 头目厅
R_BOSS = 15.0                # 头目厅内半径（直径 30 米）
SPEED = 4.6

def cx(c): return (c - 9) * P
def cy(r): return 3.5 + r * P

# ---------------------------------------------------------------- 格子和通路
def rect(c0, c1, r0, r1): return {(c, r) for c in range(c0, c1 + 1) for r in range(r0, r1 + 1)}

LOBBY = rect(8, 10, 0, 1)
DOMEC = rect(2, 4, 4, 6)
TOWER = rect(12, 18, 3, 9)       # 竖井占的 7×7 格，几何单独做
TREEC = rect(1, 5, 12, 16)
BOSSC = rect(7, 11, 14, 18)
COURT = rect(7, 11, 10, 13)       # 露台和头目厅前庭，连成一片空地
ROOMS = {'lobby': LOBBY, 'dome': DOMEC, 'tree': TREEC, 'court': COURT, 'boss': BOSSC}
BEDS = {(8, 11), (8, 12), (10, 11), (10, 12)}                                             # 前庭的两座花坛
HOLES = BEDS | (BOSSC - rect(8, 10, 15, 17) - {(9, 14), (9, 18), (7, 16), (11, 16)})        # 房间里走不进去的格：花坛、圆厅墙外的角

def path(s):
    """'8,0 7,0 6,0' → 相邻格子依次打通；'8,0>3,0' 表示直线。"""
    out = []
    for tok in s.split():
        if '>' in tok:
            a, b = [tuple(map(int, t.split(','))) for t in tok.split('>')]
            dc = (b[0] > a[0]) - (b[0] < a[0]); dr = (b[1] > a[1]) - (b[1] < a[1])
            cur = a
            if not out or out[-1] != cur: out.append(cur)
            while cur != b:
                cur = (cur[0] + dc, cur[1] + dr); out.append(cur)
        else:
            cur = tuple(map(int, tok.split(',')))
            if not out or out[-1] != cur: out.append(cur)
    for a, b in zip(out, out[1:]): assert abs(a[0]-b[0]) + abs(a[1]-b[1]) == 1, (s, a, b)
    return out

CORRIDORS = [
    # —— 一区：开架阅览（穹顶厅以前） ——
    '8,0>2,0', '2,0>2,2 2,2>7,2 7,3 7,3>0,3 0,3>0,7 1,7 1,7>1,4',      # 主路：长走廊、折返、绕到西墙、拉杆壁龛
    '5,0>5,2',                                                         # 回环 A
    '2,0>0,0 0,0>0,2 1,2 1,1',                                         # 西南角套间（线索字条 1）
    '4,2 4,1 3,1',                                                     # 死路：小阅览间（宝箱）
    '7,2 7,1 6,1',                                                     # 死路：还书车停放处（宝箱）
    # —— 一区：穹顶厅以后 ——
    '3,6 3,7 3,8', '3,8>0,8 0,9 0,9>2,9',                              # 北侧长廊（线索字条 2）
    '3,8 4,8 4,9 4,9>8,9 8,9>8,7 7,7',                                 # 北侧大回环
    '6,9 6,8 5,8', '6,8 7,8',                                          # 夹层小间（线索字条 3、宝箱）
    '3,7>5,7 5,7>5,5', '5,7>7,7 7,7>7,5 7,5>5,5', '4,5 5,5',           # 回环 B、C
    '3,7 2,7', '6,5 6,6', '7,5 8,5 8,6',                               # 三处死路
    '5,5 5,4 5,4>8,4 8,3 9,3>11,3 11,2 12,2',                          # 去一号闸门
    # —— 中轴线 ——
    '9,1>9,9', '9,9 9,10',
    '9,5>12,5',                                                        # 近路二
    '10,5>10,9 11,9 11,9>11,6',                                        # 中轴东侧死路（宝箱）
    '9,4 10,4',                                                        # 灯塔龛一
    # —— 二区：目录深井外圈 ——
    '12,2 13,2 13,1 12,1 12,0 12,0>18,0 18,0>18,2 18,2>15,2 15,3',
    '14,0>14,2 15,2', '15,2 15,1',                                     # 回环 E；灯塔龛二
    '18,1>16,1', '12,0 11,0 11,1',
    # —— 三区：夜读温室 ——
    '15,9 15,10', '15,10>18,10 18,10>18,13 18,13>14,13 14,13>14,15 14,15>18,15 18,15>18,18 18,18>12,18 12,18>12,10 12,10>7,10',
    '14,15>14,18',                                                     # 回环 F
    '18,16>16,16 16,17 17,17',                                         # 线索字条 7
    '15,10 14,10 14,11 14,11>17,11 17,12 17,12>13,12 13,11',           # 长死路（宝箱）
    '12,14 13,14 13,13', '14,17 15,17 15,16',                          # 两处死路（宝箱）
    '7,10>0,10 0,10>0,17', '0,14 1,14',                                   # 露台往西，绕到书树西门和北侧
    '3,10 3,11 3,11>1,11', '3,11 3,12',
    '3,16 3,17', '3,17>0,17', '0,17 0,18 0,18>2,18',                   # 线索字条 8
    '3,17>5,17 5,18 5,18>3,18',                                        # 线索字条 9
    '5,14 6,14', '6,14>6,18', '6,14>6,10', '9,13 9,14',                # 书树东门，回到露台
]

# 闸门：(格 a, 格 b)。kind: shelf 滑动书架 / gate 目录闸门 / short 里侧打开的近路
GATES = {
    'shelf1': dict(edge=((1, 5), (2, 5)), kind='shelf', name='滑动书架·穹顶厅'),
    'gate1':  dict(edge=((11, 2), (12, 2)), kind='gate', name='一号目录闸门'),
    'shelf2': dict(edge=('moat_nw', 'stair_bot'), kind='shelf', name='滑动书架·井底石阶'),
    'gate2':  dict(edge=('land_s', 'up_300'), kind='gate', name='二号目录闸门'),
    'shelf3': dict(edge=((11, 10), (12, 10)), kind='shelf', name='滑动书架·露台'),
    'gate3':  dict(edge=((9, 13), (9, 14)), kind='gate', name='三号目录闸门·未寄出室'),
    'short1': dict(edge=((9, 1), (9, 2)), kind='short', name='近路一·前厅'),
    'short2': dict(edge=((11, 5), (12, 5)), kind='short', name='近路二·西环廊'),
    'short3': dict(edge=((9, 9), (9, 10)), kind='short', name='近路三·大台阶'),
}

def ring(deg, r, z):
    a = math.radians(deg); return (WELL[0] + r * math.cos(a), WELL[1] + r * math.sin(a), z)

def helix_z(deg):
    """回廊在角度 deg（东=0，逆时针）处的地面高度；下行坡 255→105，上行坡 285→435。"""
    if deg <= 105: return DEEP
    if deg < 255: return DEEP * (255 - deg) / 150.0
    if deg <= 285: return 0.0
    if deg < 435: return UP * (deg - 285) / 150.0
    return UP

# 竖井里的路点
SPECIAL = {'land_s': (WELL[0], WELL[1] - 15.0, 0.0), 'vest': (WELL[0], 24.0, 0.0),
           'bot_n': ring(90, 14.5, DEEP), 'bot_c': (WELL[0], WELL[1], DEEP), 'bot_e': ring(0, 15.0, DEEP),
           'moat_e': (63.7, 45.5, DEEP), 'moat_se': (63.0, 26.0, DEEP), 'moat_ne': (61.0, 64.0, DEEP),
           'moat_n': (42.0, 67.0, DEEP), 'moat_nw': (20.6, 66.6, DEEP), 'stair_bot': (20.6, 61.2, DEEP),
           'stair_top': (20.6, 43.8, 0.0), 'top_n': ring(90, 15.0, UP), 'bridge_n': (42.0, 67.2, UP),
           'spiral_bot': (42.6, 36.9, DEEP), 'spiral_top': (45.9, 39.45, -2.37), 'bridge_w': (33.2, 39.45, -2.37),
           'balcony': (55.6, 24.4, 0.0)}
for d in (240, 210, 180, 150, 120): SPECIAL[f'dn_{d}'] = ring(d, 15.0, helix_z(d))
for d in (300, 330, 360, 390, 420): SPECIAL[f'up_{d}'] = ring(d, 15.0, helix_z(d))
SPIRAL = (47.5, 38.2)                                                                     # 旋梯中心：从 -90° 转 540° 上到木桥
for k in range(7): SPECIAL[f'sp{k}'] = (SPIRAL[0] + 1.4 * math.cos(math.radians(90 * k - 90)), SPIRAL[1] + 1.4 * math.sin(math.radians(90 * k - 90)), DEEP + k / 6 * (DEEP * -1 - 2.37))

SPECIAL_EDGES = [  # (a, b, 净宽)
    ((15, 3), 'land_s', 5.0), ('land_s', 'dn_240', 5.2), ('dn_240', 'dn_210', 5.2), ('dn_210', 'dn_180', 5.2), ('dn_180', 'dn_150', 5.2),
    ('dn_150', 'dn_120', 5.2), ('dn_120', 'bot_n', 5.2), ('bot_n', 'bot_c', 6), ('bot_c', 'bot_e', 5), ('bot_e', 'moat_e', 5),
    ('moat_e', 'moat_se', 5.2), ('moat_e', 'moat_ne', 5.2), ('moat_ne', 'moat_n', 5.2), ('moat_n', 'moat_nw', 5.2), ('moat_nw', 'stair_bot', 5),
    ('stair_bot', 'stair_top', 4.8), ('stair_top', (12, 5), 5), ((12, 5), (12, 4), 5), ((12, 4), (12, 3), 5), ((12, 3), (13, 3), 5), ((13, 3), (14, 3), 5),
    ((14, 3), (15, 3), 5), ('land_s', 'up_300', 5.2), ('up_300', 'up_330', 5.2), ('up_330', 'up_360', 5.2), ('up_360', 'up_390', 5.2),
    ('up_390', 'up_420', 5.2), ('up_420', 'top_n', 5.2), ('top_n', 'bridge_n', 5), ('bridge_n', (15, 10), 5),
    ('bot_c', 'spiral_bot', 3), ('spiral_bot', 'sp0', 1.8), *[(f'sp{k}', f'sp{k + 1}', 1.8) for k in range(6)], ('sp6', 'spiral_top', 1.8), ('spiral_top', 'bridge_w', 2.2), ('bridge_w', 'dn_210', 2.6),
    ((15, 3), (16, 3), 3), ((16, 3), 'balcony', 3),
]
# 竖井外圈的格子坐标不在格心上，单独给
CELL_POS = {(15, 3): (42.0, 24.2, 0.0), (14, 3): (34.0, 24.2, 0.0), (13, 3): (27.0, 24.4, 0.0), (12, 3): (21.0, 25.0, 0.0),
            (12, 4): (20.8, 32.0, 0.0), (12, 5): (20.7, 38.5, 0.0), (16, 3): (48.5, 24.2, 0.0),
            (3, 5): (-46.0, 38.5, 0.0), (2, 4): (-48.0, 32.5, 0.0), (4, 4): (-36.0, 32.5, 0.0), (2, 5): (-48.0, 38.5, 0.0), (4, 5): (-36.0, 38.5, 0.0), (2, 6): (-48.0, 44.5, 0.0), (4, 6): (-36.0, 44.5, 0.0),   # 穹顶厅：离柱子远一点
            (3, 14): (-42.0, 94.6, UP), (3, 13): (-42.0, 90.8, UP), (9, 16): (0.0, 110.6, UP), (9, 10): (0.0, 74.6, UP),
            (9, 14): (0.0, 102.4, UP), (9, 18): (0.0, 127.6, UP), (7, 16): (-12.0, 115.5, UP), (11, 16): (12.0, 115.5, UP), (9, 15): (0.0, 106.6, UP), (9, 17): (0.0, 122.4, UP),
            (10, 0): (7.2, 2.0, 0.0), (15, 1): (42.0, 13.0, 0.0), (10, 4): (5.5, 31.5, 0.0),                       # 绕开柜台和两座信标
            (1, 12): (-53.0, 90.5, UP), (5, 12): (-31.0, 90.5, UP), (1, 16): (-53.0, 112.5, UP), (5, 16): (-31.0, 112.5, UP), (2, 14): (-51.6, 101.5, UP), (4, 14): (-32.4, 101.5, UP), (3, 15): (-42.0, 111.2, UP),   # 书树厅：绕开环凳和四角的扶手椅
            (7, 11): (-14.9, 80.5, UP), (7, 12): (-14.9, 87.5, UP), (11, 11): (14.9, 80.5, UP), (11, 12): (14.9, 87.5, UP)}

def stair_z(y):
    """中轴大台阶：y 从 51.0 到 70，分两跑，中间一段平台。"""
    pts = [(51.0, 0.0), (58.5, 4.0), (61.5, 4.0), (69.0, 8.0)]
    if y <= pts[0][0]: return 0.0
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        if y <= y1: return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return UP

def floor_z(cell):
    c, r = cell
    if c == 9 and 7 <= r <= 9: return stair_z(cy(r))
    return UP if r >= 10 else 0.0

def pos(n):
    if isinstance(n, str): return SPECIAL[n]
    if n in CELL_POS: return CELL_POS[n]
    return (cx(n[0]), cy(n[1]), floor_z(n))

# ---------------------------------------------------------------- 图
def build_graph():
    open_edges = set()
    def link(a, b): open_edges.add((a, b) if str(a) < str(b) else (b, a))
    for s in CORRIDORS:
        p = path(s)
        for a, b in zip(p, p[1:]):
            if a in TOWER and b in TOWER: continue
            if (a in TOWER) != (b in TOWER) and {a, b} not in ({(15, 2), (15, 3)}, {(11, 5), (12, 5)}): continue
            link(a, b)
    for cells in ROOMS.values():
        for (c, r) in cells:
            for d in ((1, 0), (0, 1)):
                b = (c + d[0], r + d[1])
                if b in cells and (c, r) not in HOLES and b not in HOLES: link((c, r), b)
    width = {}
    for a, b, w in SPECIAL_EDGES: link(a, b); width[frozenset((a, b))] = w
    for g in GATES.values(): link(*g['edge'])
    adj = {}
    for a, b in open_edges:
        L = math.dist(pos(a), pos(b))
        w = width.get(frozenset((a, b)), 5.6)
        adj.setdefault(a, {})[b] = (L, w); adj.setdefault(b, {})[a] = (L, w)
    return open_edges, adj

GATE_OF = {frozenset(g['edge']): k for k, g in GATES.items()}

# ---------------------------------------------------------------- 机关、字条、宝箱、信标
SWITCHES = [
    dict(id='lever1', kind='lever', at=(1, 4), opens=['shelf1']),
    dict(id='term1', kind='terminal', at=(3, 5), opens=['gate1'], clues=['note1', 'note2', 'note3']),
    dict(id='open1', kind='lever', at=(9, 2), opens=['short1']),
    dict(id='lever2', kind='lever', at='moat_se', opens=['shelf2']),
    dict(id='term2', kind='terminal', at='land_s', opens=['gate2'], clues=['note4', 'note5', 'note6']),
    dict(id='open2', kind='lever', at=(12, 5), opens=['short2']),
    dict(id='lever3', kind='lever', at=(18, 18), opens=['shelf3']),
    dict(id='open3', kind='lever', at=(9, 10), opens=['short3']),
    dict(id='term3', kind='terminal', at=(3, 14), opens=['gate3'], clues=['note7', 'note8', 'note9']),
]
NOTES = {   # id: (格, 正文)
    'note0':  ((8, 1), '请保持安静。（背面，铅笔）其实有人说话的时候，我会高兴一点。'),
    'note1':  ((1, 1), '第一次跟你说话，是在靠窗第三张桌。你在敲桌子，一共十一下。我数了，没敢告诉你。'),
    'note2':  ((2, 9), '四月七号。我写：今天很好。划掉，改成：今天平常。又划掉。其实是很好。'),
    'note3':  ((7, 8), '书脊的折痕在第四十二页。你问起，我说本来就有。不是的，是那天我自己捏的。'),
    'note4':  ((16, 1), '「谢谢」放一号柜，「对不起」放六号柜。六号柜早就满了，我还在往里塞。'),
    'note5':  ('moat_se', '真话都收在最底下那一层。那里没有灯，我想，这样就不算说出口。'),
    'note6':  ((11, 6), '第二十九屉拉不开。不是锁坏了，是我在里面用手抵着。'),
    'note7':  ((17, 17), '三月十四号，没有人知道是什么日子。我给自己买了一枝菊花，橘色的。'),
    'note8':  ((2, 18), '凌晨三点，全城都断了线。我醒着，把「我害怕」写得很小很小。'),
    'note9':  ((3, 18), '信封上只写了一个字：你。名字我练了一整页，落笔还是会抖。'),
    'note10': ((8, 6), '你说没事。我把「我不信」写了三遍，最后只留下一句：早点睡。'),
    'note11': ((9, 17), '一万封都没有寄。不是忘了地址，是每一封都写到「其实我」就停了。'),
}
# 目录卡谜题：每张线索只定一栏；六个选项里只有一个同时满足三栏
TERMINALS = {
    'term1': dict(prompt='你要还的那一页在哪儿？索书号按「第几张桌—几号—第几页」填。', fields=['桌', '日', '页'],
                  options=['3-07-42', '3-11-42', '8-07-42', '3-07-24', '8-11-24', '3-42-07'], answer='3-07-42',
                  clues={'note1': {'桌': '3'}, 'note2': {'日': '07'}, 'note3': {'页': '42'}}),
    'term2': dict(prompt='检索「对不起」的真话。目录卡按「层—柜—屉」填。', fields=['层', '柜', '屉'],
                  options=['下-1-29', '下-6-29', '上-6-29', '下-6-26', '中-1-26', '上-1-29'], answer='下-6-29',
                  clues={'note4': {'柜': '6'}, 'note5': {'层': '下'}, 'note6': {'屉': '29'}}),
    'term3': dict(prompt='有一封信还没寄。按「日期—时刻—收件人」找到它。', fields=['日期', '时刻', '收件人'],
                  options=['4月7日-3:00-你', '3月14日-15:00-你', '3月14日-3:00-我', '3月14日-3:00-你', '4月14日-3:00-你', '4月7日-15:00-我'], answer='3月14日-3:00-你',
                  clues={'note7': {'日期': '3月14日'}, 'note8': {'时刻': '3:00'}, 'note9': {'收件人': '你'}}),
}
CHESTS = [('chest01', (3, 1), 1), ('chest02', (6, 1), 1), ('chest03', (2, 7), 2), ('chest04', (5, 8), 1), ('chest05', (6, 6), 1),
          ('chest06', (11, 1), 1), ('chest07', (11, 7), 2), ('chest08', 'balcony', 2), ('chest09', 'moat_ne', 2),
          ('chest10', (13, 11), 2), ('chest11', (13, 13), 1), ('chest12', (15, 16), 2), ('chest13', (1, 11), 1), ('chest14', (6, 18), 3)]
BEACONS = [('beacon_1a', (7, 3)), ('beacon_1b', (10, 4)), ('beacon_2a', (15, 1)), ('beacon_2b', (12, 4)), ('beacon_3a', (14, 15)), ('beacon_3b', (9, 12))]

ENEMIES = [   # (区, 巡逻的几个拐点)；中间的路点由最短路补齐
    (1, [(5, 0), (2, 0)]), (1, [(2, 2), (6, 2)]), (1, [(6, 3), (1, 3)]), (1, [(0, 4), (0, 7), (1, 7)]), (1, [(3, 8), (0, 8)]), (1, [(4, 9), (8, 9), (8, 7)]),
    (2, [(13, 0), (17, 0)]), (2, [(18, 2), (16, 2)]), (2, ['dn_240', 'dn_150']), (2, ['bot_n', 'bot_c', 'bot_e']), (2, ['moat_e', 'moat_ne', 'moat_n']), (2, ['up_330', 'up_420']),
    (3, [(16, 10), (18, 10), (18, 12)]), (3, [(17, 13), (14, 13), (14, 14)]), (3, [(15, 15), (18, 15)]), (3, [(17, 18), (13, 18)]), (3, [(12, 17), (12, 12)]), (3, [(5, 10), (0, 10), (0, 11)]), (3, [(6, 12), (6, 17)])]

# ---------------------------------------------------------------- 求解器
def dijkstra(adj, src, opened):
    dist = {src: 0.0}; prev = {}; h = [(0.0, 0, src)]; k = 0
    while h:
        d, _, a = heapq.heappop(h)
        if d > dist[a] + 1e-9: continue
        for b, (L, _w) in adj[a].items():
            g = GATE_OF.get(frozenset((a, b)))
            if g and g not in opened: continue
            nd = d + L
            if nd < dist.get(b, 1e18) - 1e-9: dist[b] = nd; prev[b] = a; k += 1; heapq.heappush(h, (nd, k, b))
    return dist, prev

def track(prev, src, dst):
    out = [dst]
    while out[-1] != src: out.append(prev[out[-1]])
    return out[::-1]

START = (9, 0); GOAL = (9, 16)

def main_route(adj):
    """必经：每个目录终端之前先看齐它的三张线索；近路和窄旋梯不算主路线。返回 (总长, 节点序列, 分段说明)。"""
    adj = {a: {b: v for b, v in nb.items() if v[1] >= 4.0} for a, nb in adj.items()}
    opened = set(); cur = START; total = 0.0; nodes = [START]; log = []
    def go(dst, why):
        nonlocal cur, total
        d, pv = dijkstra(adj, cur, opened); assert dst in d, (why, cur, dst, opened)
        seg = track(pv, cur, dst); nodes.extend(seg[1:]); total += d[dst]; log.append((why, round(d[dst], 1), round(total, 1))); cur = dst
    where = {s['id']: s['at'] for s in SWITCHES}
    def tour(stops, end, tag):
        """在当前已开闸门下，以最短次序走完 stops 再到 end。stops 里的拉杆到了就开。"""
        best = None
        for perm in itertools.permutations(stops):
            op = set(opened); c = cur; L = 0; ok = True
            for s in perm + (end,):
                at = NOTES[s][0] if s in NOTES else where[s]
                d, _ = dijkstra(adj, c, op)
                if at not in d: ok = False; break
                L += d[at]; c = at
                for sw in SWITCHES:
                    if sw['id'] == s: op |= set(sw['opens'])
            if ok and (best is None or L < best[0] - 1e-9): best = (L, perm + (end,))
        assert best, tag
        for s in best[1]:
            go(NOTES[s][0] if s in NOTES else where[s], s)
            for sw in SWITCHES:
                if sw['id'] == s: opened.update(sw['opens'])
    tour(['note1', 'lever1', 'note2', 'note3'], 'term1', '一区')
    tour(['note4', 'note5', 'note6', 'lever2'], 'term2', '二区')
    tour(['note7', 'lever3', 'note8', 'note9'], 'term3', '三区')
    go(GOAL, '头目厅')
    return total, nodes, log

def deadlock_check(adj):
    """枚举所有「已开闸门」组合的可达状态：任何顺序走到哪一步，剩下的机关都还能碰到，终点总能到。"""
    seen = set(); stack = [frozenset()]; worst = 0; bad = []
    while stack:
        op = stack.pop()
        if op in seen: continue
        seen.add(op)
        d, _ = dijkstra(adj, START, op)
        nxt = []
        for sw in SWITCHES:
            if set(sw['opens']) <= op or sw['at'] not in d: continue
            if any(NOTES[n][0] not in d for n in sw.get('clues', [])): continue     # 线索没看齐，不算能解
            nxt.append(op | frozenset(sw['opens']))
        if not nxt and (GOAL not in d or len(op) < len(GATES)): bad.append(sorted(op))
        for a in d:                                   # 走到哪里都能原路回起点（没有单向落差）
            if START not in dijkstra(adj, a, op)[0]: bad.append(('单向', a, sorted(op)))
        stack.extend(nxt)
    return len(seen), bad

def puzzle_check():
    """每道目录卡谜题：三张线索合起来只剩一个选项，少任何一张都定不下来。"""
    out = {}
    for tid, t in TERMINALS.items():
        rows = [dict(zip(t['fields'], o.split('-'))) for o in t['options']]; fit = lambda cl: [o for o, r in zip(t['options'], rows) if all(r[f] == v for c in cl for f, v in c.items())]; full = fit(t['clues'].values())
        less = {n: len(fit([c for k, c in t['clues'].items() if k != n])) for n in t['clues']}; out[tid] = dict(solutions=full, answer=t['answer'], candidates_without_clue=less, ok=full == [t['answer']] and min(less.values()) >= 2 and len(set(t['options'])) == len(t['options']))
    return out

def stats(blocked=()):
    """blocked：碰撞体实测走不通的边，先从图里剔掉再算。"""
    edges, adj = build_graph(); cut = {frozenset(e) for e in blocked}
    if cut: edges = {e for e in edges if frozenset(e) not in cut}; adj = {a: {b: v for b, v in nb.items() if frozenset((a, b)) not in cut} for a, nb in adj.items()}; adj = {a: nb for a, nb in adj.items() if nb}
    total, nodes, log = main_route(adj)
    allopen = set(GATES)
    d, pv = dijkstra(adj, START, allopen)
    quick = d[GOAL]
    V = set(adj); E = len(edges)
    seen = set(); comp = 0
    for v in V:
        if v in seen: continue
        comp += 1; st = [v]
        while st:
            a = st.pop()
            if a in seen: continue
            seen.add(a); st.extend(adj[a])
    corridor_cells = [v for v in V if not any(v in s for s in ROOMS.values())]; rooms = {k: s - HOLES for k, s in ROOMS.items()}
    dead = sorted([v for v in corridor_cells if len(adj[v]) == 1], key=str)
    room_e = sum(1 for a, b in edges if any(a in s and b in s for s in rooms.values())); room_v = sum(len(s) for s in rooms.values())
    loops = (E - room_e) - (len(V) - room_v + len(ROOMS)) + comp     # 房间收缩成一个点后的独立回环数
    n_states, bad = deadlock_check(adj)
    return dict(cells=len(V), comps=comp, main_m=round(total, 1), main_min=round(total / SPEED / 60, 2), quick_m=round(quick, 1), quick_s=round(quick / SPEED, 1),
                loops=loops, dead_ends=dead, states=n_states, deadlocks=bad, log=log, nodes=nodes, quick_nodes=track(pv, START, GOAL))

def ascii_map():
    edges, adj = build_graph(); E = {frozenset(e) for e in edges}
    mark = {}
    for s in SWITCHES: mark.setdefault(s['at'], s['id'][0].upper())
    for k, (at, _t) in NOTES.items(): mark.setdefault(at, 'n')
    for _i, at, _t in CHESTS: mark.setdefault(at, '$')
    out = []
    for r in range(18, -1, -1):
        top = '+'; mid = '|'
        for c in range(19):
            a = (c, r); up = (c, r + 1); rt = (c + 1, r)
            gu = GATE_OF.get(frozenset((a, up))); gr = GATE_OF.get(frozenset((a, rt)))
            both = lambda x, y: x in TOWER and y in TOWER
            top += ('==' if gu else '  ' if frozenset((a, up)) in E or both(a, up) else '--') + '+'
            mid += ('%2s' % (mark.get(a, '. ' if a in adj else '##'))) + ('=' if gr else ' ' if frozenset((a, rt)) in E or both(a, rt) else '|')
        out += [top, mid + ' %d' % r]
    return '\n'.join(out + ['+' + '--+' * 19, ' ' + ''.join('%2d ' % c for c in range(19))])

if __name__ == '__main__':
    print(ascii_map()); s = stats()
    for k in ('cells', 'comps', 'main_m', 'main_min', 'quick_m', 'quick_s', 'loops', 'dead_ends', 'states', 'deadlocks'): print(k, s[k])
    for l in s['log']: print('  ', l)
    for k, (at, t) in NOTES.items(): print(k, len(t), t)
