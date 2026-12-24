"""回收站迷宫的平面数据和解谜证明。坐标一律 Unity：x 东、z 北、y 上，原点在入口。"""
import math, heapq
from collections import defaultdict

KEY = 'maze_recycle'
RUN = 4.6                      # 跑步速度 米/秒
FOOT = (-70.0, -2.5, 70.0, 137.5)   # 占地 x0,z0,x1,z1
W = 5.6                        # 主通路净宽

# ───────────────────────── 节点 (x, z, y) ─────────────────────────
N = {
 # 入口厅
 'spawn': (0, 2, 0), 'ent': (0, 4, 0), 's1a': (0, 10, 0), 's1b': (0, 14.6, 0),
 'h1': (16, 4, 0), 'h2': (25, 4, 0), 'h3': (33.5, 4, 0),
 # 一区西：分拣场
 'a1': (-16, 4, 0), 'a2': (-16, 12, 0), 'a3': (-24, 12, 0), 'a4': (-32, 12, 0), 'X1': (-32, 20, 0),
 'd1': (-24.5, 4, 0), 'd2': (-32.6, 4, 0),
 'b1': (-40, 20, 0), 'b2': (-40, 12, 0), 'b3': (-40, 4, 0), 'b3b': (-52, 4, 0), 'b4': (-65, 4, 0),
 'b4b': (-65, 12, 0), 'b4c': (-65, 20, 0), 'b4d': (-65, 28, 0), 'b5': (-65, 36, 0), 'b6': (-48.5, 36, 4), 'b7': (-48.5, 20, 0),
 'e1': (-56.5, 12, 0), 'e1b': (-49, 12, 0), 'e2': (-57, 28, 0),
 'c1': (-32, 28, 0), 'c2': (-40, 28, 0), 'c3': (-40, 36, 0), 'c4': (-32, 36, 0), 'c5': (-24, 36, 0),
 'c6': (-24, 28, 0), 'c7': (-16.5, 28, 0), 'c8': (-17.8, 36, 0), 'f1': (-24, 20, 0), 'f2': (-17.8, 20, 0),
 # 巨桶广场
 'pw': (-9, 28, 0), 'pnw': (-7.6, 35.4, 0), 'pn': (0, 37.4, 0), 'pne': (7.6, 35.4, 0), 'pe': (9, 28, 0),
 'pse': (7.6, 20.4, 0), 'ps': (0, 18.4, 0), 'psw': (-7.6, 20.4, 0),
 # 一区东：文件夹山谷（四行同相位起伏）
 'v1': (17, 36, 0), 'v2': (25, 37.2, 0), 'v3': (33, 36, 0), 'v4': (41, 34.8, 0), 'v5': (49, 36, 0), 'v6': (57, 37.2, 0), 'v7': (65, 36, 0),
 'w7': (65, 28, 0), 'w6': (57, 29.2, 0), 'w5': (49, 28, 0), 'w4': (41, 26.8, 0), 'w3': (33, 28, 0), 'w2': (25.6, 29.2, 0), 'w1': (17.4, 28.4, 0),
 'u2': (25.6, 21.2, 0), 'u3': (33, 20, 0), 'u4': (41, 18.8, 0), 'u5': (49, 20, 0), 'u6': (57, 21.2, 0), 'u7': (65, 20, 0),
 't7': (65, 12, 0), 't6': (57, 13.2, 0), 't5': (49, 12, 0), 't4': (41, 10.8, 0), 't3': (33, 12, 0), 't2': (25, 13.2, 0), 't1': (17.6, 12, 0), 'q1': (17.6, 19.6, 0),
 # 二区南岸
 'k0': (0, 41.4, 0), 'k1': (0, 47, 0), 'k2': (-8, 45, 0), 'k3': (0, 53, 0), 'k4': (7.5, 50, 0),
 'm1': (-24, 45, 0), 'm2': (-38.5, 45, -4), 'm2b': (-52, 45, -4), 'm3': (-65, 45, -4), 'm4': (-65, 52, -4), 'm5': (-57, 52, -4),
 'n1': (-48, 52, -4), 'n2': (-40, 52, -4), 'n3': (-32, 52, -4), 'n4': (-24, 52, -4), 'n5': (-14.8, 52, -4),
 # 二区北岸西
 'o1': (-57, 68, -4), 'o2': (-65, 68, -4), 'o3': (-65, 76, -4), 'o4': (-57, 76, -4), 'o5': (-65, 84, -4), 'o6': (-56.5, 84, -4),
 'o7': (-48, 68, -4), 'o8': (-40, 68, -4), 'o9': (-32, 68, -4), 'o10': (-24, 68, -4), 'o11': (-16, 68, -4), 'o12': (-16, 76, -4),
 'o13': (-31.5, 76, 0), 'o14': (-40, 76, 0), 'o15': (-48.6, 76, 0), 'o16': (-48.6, 84, 0), 'o17': (-40, 84, 0), 'o18': (-32, 84, 0),
 'o19': (-24, 84, 0), 'o20': (-14, 84, 0), 'o22': (0, 84, 0),
 'i0': (0, 67.2, 0), 'i1': (0, 72, 0), 'i2': (0, 77.5, 0), 'i3': (6, 71, 0),
 # 二区北岸东（+4）
 'j1': (9, 84, 0), 'j2': (22, 84, 4), 'j3': (31, 84, 4), 'j4': (40, 84, 4), 'j5': (48.6, 84, 4), 'j6': (48.6, 76, 4), 'j7': (40, 76, 4),
 'j8': (32, 76, 4), 'j9': (24, 76, 4), 'j10': (16, 76, 4), 'j11': (16, 68, 4), 'j12': (24, 68, 4), 'j13': (32.6, 68, 4),
 'l1': (32.6, 52, 4), 'l1b': (24, 52, 4), 'l2': (16, 52, 4), 'l3': (16, 45, 4), 'l4': (25, 45, 4), 'l5': (35, 45, 4), 'l6': (45, 45, 4), 'l7': (55, 45, 4),
 'l9': (65, 45, 4), 'l10': (65, 52, 4), 'l11': (57, 52, 4), 'l12': (49, 52, 4), 'l13': (41, 52, 4),
 'y1': (41, 68, 4), 'y2': (49, 68, 4), 'y3': (57, 68, 4), 'y4': (57, 76, 4), 'y5': (57, 84, 4), 'y6': (57, 92, 4), 'y7': (65, 76, 4), 'y8': (65, 84, 4), 'y9': (65, 68, 4),
 # 三区东
 'z1': (65, 92, 4), 'z2': (65, 106, 0), 'z2b': (65, 116, 0), 'z2c': (65, 125, 0), 'z3': (65, 133, 0), 'z4': (57, 133, 0), 'z4b': (57, 122, 0), 'z4c': (57, 111, 0), 'z5': (57, 100, 0),
 'z6': (49, 100, 0), 'z6b': (49, 111, 0), 'z6c': (49, 122, 0), 'z7': (49, 133, 0), 'z8': (41, 133, 0), 'z9': (33, 132, 0), 'z10': (25, 130.8, 0),
 'z8b': (41, 122, 0), 'z8c': (41, 111, 0), 'z11': (41, 100, 0),
 'tE': (33.6, 101.5, 0), 'tNE': (33.8, 109.5, 0), 'tN': (28.8, 118, 0), 'tNW': (23.8, 109.5, 0), 'tS': (25, 100, 0), 'z12': (25, 92, 0), 'z13': (15, 92, 0),
 # 压缩仓前厅、头目厅
 'g0': (0, 88.2, 0), 'g1': (0, 92, 0), 'g2': (7.6, 92, 0), 'g3': (-7.6, 92, 0), 'g4': (0, 96.6, 0), 'bd': (0, 101, 0), 'boss': (0, 117, 0),
 'r1': (0, 106, 0), 'r2': (10.5, 117, 0), 'r3': (0, 128, 0), 'r4': (-10.5, 117, 0),
 # 三区西
 'x1': (-24, 92, 0), 'x1b': (-24, 101, 0), 'xg': (-24, 115.5, 0), 'x1c': (-24, 124, 0), 'x2': (-24, 133, 0), 'x2b': (-37, 133, 0), 'x2c': (-51, 133, 0), 'x3': (-65, 133, 0),
 'x3b': (-65, 121, 0), 'x3c': (-65, 109, 0), 'x4': (-65, 92, 0), 'x4b': (-53, 92, 0), 'x5': (-41.5, 92, 0),
 'aS': (-41.5, 105.5, 0), 'aSE': (-34, 109, 0), 'aE': (-31.8, 115.5, 0), 'aN': (-41.5, 125.2, 0), 'aW': (-51.2, 115.5, 0),
 'e5': (-58.6, 109, 0),
}

# ───────────────────────── 边 ─────────────────────────
E = []
def edge(a, b, w=W, kind='flat', gate=None, when=None, s=None, zone=None):
    E.append(dict(a=a, b=b, w=w, kind=kind, gate=gate, when=when, s=s, zone=zone))
def chain(names, **k):
    n = names.split()
    for a, b in zip(n, n[1:]): edge(a, b, **k)

# 一区
chain('spawn ent', kind='room'); edge('ent', 's1a', kind='room'); edge('s1a', 's1b', gate='A_GateS1'); edge('s1b', 'ps', kind='room')
edge('ent', 'a1'); edge('ent', 'h1'); chain('h1 h2 h3', w=5.0)
chain('a1 a2 a3 a4 X1'); chain('a1 d1 d2', w=4.8)
E[-1]['kind'] = 'flat'
# X1 转向闸：0 接 南-西 / 北-东，1 接 南-东 / 北-西
DIV = [('a4', 'b1', 0), ('c1', 'f1', 0), ('a4', 'f1', 1), ('c1', 'b1', 1)]
E = [e for e in E if not (e['a'] == 'a4' and e['b'] == 'X1')]
for n in ('a4', 'b1', 'c1', 'f1'): edge(n, 'X1', kind='div')
chain('b1 b2 b3 b3b b4 b4b b4c b4d b5'); edge('b5', 'b6', kind='stair', s=(4.0, 11.6)); edge('b6', 'b7', kind='stair', s=(3.7, 11.3), gate='A_GateYard')
edge('b7', 'b1'); chain('b4b e1 e1b', w=5.0); edge('b4d', 'e2', w=5.0)
chain('c1 c2 c3 c4 c5 c6 c7'); edge('c7', 'pw'); edge('c5', 'c8', w=4.6); edge('f1', 'f2', w=5.0)
chain('pw pnw pn pne pe pse ps psw pw', kind='room')
edge('pne', 'v1'); chain('v1 v2 v3 v4 v5 v6 v7 w7 w6 w5 w4 w3 w2 u2 u3 u4 u5 u6 u7 t7 t6 t5 t4 t3 t2 t1'); edge('w2', 'w1', w=5.0)
edge('t1', 'q1'); edge('q1', 'pse', gate='A_GateValley')
# 二区
edge('pn', 'k0', w=6.4, gate='A_GateZone2'); edge('k0', 'k1', kind='room'); chain('k1 k2', kind='room'); chain('k1 k3', kind='room'); edge('k1', 'k4', kind='room')
edge('k2', 'm1'); edge('m1', 'm2', kind='stair', s=(2.9, 10.5)); chain('m2 m2b m3 m4 m5 n1 n2 n3 n4 n5')
edge('m5', 'o1', w=5.0, kind='gap', gate='A_Bridge1'); chain('o1 o2 o3 o4 o1', w=5.2); chain('o3 o5 o6', w=5.2)
chain('o1 o7 o8 o9 o10 o11 o12'); edge('o12', 'o13', kind='stair', s=(3.6, 11.2)); chain('o13 o14 o15 o16 o17 o18 o19 o20 o22')
edge('o22', 'i2'); chain('i2 i1 i0', kind='room'); edge('i1', 'i3', kind='room')
edge('k3', 'i0', w=5.0, kind='gap', gate='A_BridgeAxis')
edge('o22', 'j1'); edge('j1', 'j2', kind='stair', s=(2.4, 10.0), gate='A_StairEast'); chain('j2 j3 j4 j5 j6 j7 j8 j9 j10 j11 j12 j13')
edge('j13', 'l1', w=5.0, kind='bridge'); chain('l1 l1b l2 l3 l4 l5 l6 l7 l9 l10 l11 l12 l13'); edge('l7', 'l11', kind='room')
edge('l13', 'y1', w=5.0, kind='gap', gate='A_Bridge2'); chain('y1 y2 y3 y4 y5 y6'); edge('y4', 'y7', w=5.0); chain('y7 y8', w=5.0); edge('y7', 'y9', w=5.0)
# 三区东
edge('y6', 'z1'); edge('z1', 'z2', kind='stair', s=(3.4, 11.0)); chain('z2 z2b z2c z3 z4 z4b z4c z5 z6 z6b z6c z7 z8'); chain('z8 z9'); edge('z9', 'z10', kind='room')
chain('z8 z8b z8c z11'); edge('z11', 'tE'); chain('tE tNE tN tNW tS tE', kind='room'); edge('tS', 'z12'); chain('z12 z13'); edge('z13', 'g2')
# 前厅与头目厅
edge('o22', 'g0', gate='A_GateS3'); edge('g0', 'g1', kind='room'); chain('g2 g1 g3', kind='room'); edge('g1', 'g4', kind='room')
edge('g4', 'bd', w=6.4, gate='A_JawUp'); edge('bd', 'r1', kind='room', gate='A_JawDown')
chain('r1 r2 r3 r4 r1', kind='room'); edge('r1', 'boss', kind='room')
# 三区西
edge('g3', 'x1'); chain('x1 x1b xg x1c x2 x2b x2c x3 x3b x3c x4 x4b x5'); edge('x3c', 'e5', w=5.0); edge('x5', 'aS')
chain('aS aSE aE aN aW aS', kind='room'); edge('aE', 'xg', gate='A_GateTree')

# ───────────────────────── 房间 ─────────────────────────
def octo(cx, cz, hx, hz, c):
    return [(cx-hx+c, cz-hz), (cx+hx-c, cz-hz), (cx+hx, cz-hz+c), (cx+hx, cz+hz-c), (cx+hx-c, cz+hz), (cx-hx+c, cz+hz), (cx-hx, cz+hz-c), (cx-hx, cz-hz+c)]
def ring(cx, cz, r, n, a0=0.0):
    return [(cx+r*math.cos(a0+2*math.pi*i/n), cz+r*math.sin(a0+2*math.pi*i/n)) for i in range(n)]
BOSS_C, BOSS_R = (0.0, 117.0), 15.5
ROOMS = [
 dict(id='entry', zone=1, y=0, poly=[(-9.5, 0), (9.5, 0), (9.5, 6.6), (7.3, 8.8), (-7.3, 8.8), (-9.5, 6.6)]),
 dict(id='s1', zone=1, y=0, poly=[(-6, 8), (6, 8), (6, 16.5), (-6, 16.5)]),
 dict(id='plaza', zone=1, y=0, poly=octo(0, 27.75, 12.5, 12.25, 3.4)),
 dict(id='yard', zone=1, y=0, poly=ring(-32, 20, 4.75/math.cos(math.pi/16), 16, math.pi/16)),
 dict(id='tower', zone=1, y=4, poly=[(-53, 32.3), (-44.7, 32.3), (-44.7, 39.0), (-53, 39.0)]),
 dict(id='pocket', zone=1, y=0, poly=octo(-50.4, 12, 3.4, 2.6, 1.0)),
 dict(id='southhead', zone=2, y=0, poly=[(-8, 42.4), (8, 42.4), (10, 44.4), (10, 54.8), (-10, 54.8), (-10, 44.4)]),
 dict(id='eastbank', zone=2, y=4, poly=[(54.6, 42.2), (66.2, 42.2), (67.8, 43.8), (67.8, 53.2), (66.2, 54.8), (54.6, 54.8)]),
 dict(id='northhead', zone=2, y=0, poly=[(-9, 65.2), (9, 65.2), (9, 78.4), (6.8, 80.6), (-6.8, 80.6), (-9, 78.4)]),
 dict(id='crt', zone=3, y=0, poly=octo(28.75, 109.5, 7.0, 12.2, 2.4)),
 dict(id='l3', zone=3, y=0, poly=octo(29.0, 131.0, 7.4, 4.8, 1.6)),
 dict(id='ante', zone=3, y=0, poly=[(-10, 89.4), (10, 89.4), (10, 95.2), (6.7, 98.5), (-6.7, 98.5), (-10, 95.2)]),
 dict(id='door', zone=3, y=0, poly=[(-3.4, 98), (3.4, 98), (3.4, 103), (-3.4, 103)]),
 dict(id='boss', zone=4, y=0, poly=ring(*BOSS_C, BOSS_R/math.cos(math.pi/36), 36, math.pi/36)),
 dict(id='tree', zone=3, y=0, poly=octo(-41.5, 115.5, 12, 12, 5.0)),
]
CANAL = dict(x0=-68.2, x1=68.2, z0=54.8, z1=65.2, water=-5.5)

# 障碍（地标底座），走路不能穿过：圆 (cx,cz,r)
BLOCK = {'bin': (0, 28, 5.3), 'crt': (28.75, 109.5, 3.3), 'tree': (-41.5, 115.5, 3.6)}

# ───────────────────────── 机关 ─────────────────────────
# mode: toggle 可来回扳；once 用一次
SWITCH = [
 dict(id='sw_yard_lever', name='分拣道岔', kind='lever', node='b6', at=(-46.6, 36.6), yaw=270, opens=['A_Diverter1', 'A_GateYard'], mode='toggle', sticky=['A_GateYard']),
 dict(id='sw_valley_lever', name='出谷道闸', kind='lever', node='t1', at=(15.4, 11.2), yaw=60, opens=['A_GateZone2', 'A_GateValley'], mode='once'),
 dict(id='sw_short_plaza', name='近路一：桶前栅门', kind='lever', node='ps', at=(4.4, 16.9), yaw=0, opens=['A_GateS1'], mode='once', shortcut=1),
 dict(id='sw_term_bridge1', name='还原终端：低桥', kind='terminal', node='n5', at=(-13.0, 52.6), yaw=270, opens=['A_Bridge1', 'A_Bar1S', 'A_Bar1N'], mode='once'),
 dict(id='sw_term_axis', name='还原终端：中桥和东梯', kind='terminal', node='i3', at=(7.4, 71.2), yaw=270, opens=['A_BridgeAxis', 'A_BarAxisS', 'A_BarAxisN', 'A_StairEast', 'A_BarStair'], mode='once', shortcut=2),
 dict(id='sw_term_bridge2', name='还原终端：高桥', kind='terminal', node='l9', at=(66.4, 45.8), yaw=270, opens=['A_Bridge2', 'A_Bar2S', 'A_Bar2N'], mode='once'),
 dict(id='sw_main_power', name='主机总闸：上颚', kind='lever', node='z10', at=(23.2, 131.0), yaw=90, opens=['A_JawUp'], mode='once'),
 dict(id='sw_term_tree', name='还原终端：下颚和树门', kind='terminal', node='aS', at=(-41.5, 107.6), yaw=180, opens=['A_JawDown', 'A_GateTree'], mode='once'),
 dict(id='sw_short_ante', name='近路三：前厅卷帘', kind='lever', node='g1', at=(4.6, 90.6), yaw=0, opens=['A_GateS3'], mode='once', shortcut=3),
]
CHESTS = [
 ('ch_hall_east', 'h3', (34.4, 4.6), 270, 1), ('ch_belt_end', 'd2', (-33.6, 4.4), 90, 1), ('ch_yard_east', 'f2', (-16.9, 20.4), 270, 2),
 ('ch_press_pocket', 'e1b', (-48.4, 12.0), 270, 1), ('ch_plaza_back', 'c8', (-16.9, 36.2), 270, 1), ('ch_valley_nook', 'w1', (16.4, 28.4), 90, 2),
 ('ch_sewer_end', 'o6', (-55.6, 84.2), 270, 2), ('ch_pump', 'y8', (65.0, 85.2), 180, 1), ('ch_canal_view', 'y9', (65.2, 67.4), 0, 2),
 ('ch_overlook', 'l2', (14.6, 53.0), 135, 1), ('ch_mainframe', 'z10', (25.4, 134.2), 180, 2), ('ch_phone_nook', 'e5', (-57.6, 109.2), 270, 3), ('ch_tree', 'aN', (-41.5, 126.0), 180, 3),
]
BEACONS = [('bc_plaza', 'pse', (11.2, 25.4)), ('bc_northhead', 'i2', (-6.9, 76.4)), ('bc_eastbank', 'l9', (61.6, 48.6)), ('bc_crt', 'tN', (33.6, 119.0)), ('bc_ante', 'g3', (-8.2, 94.6))]
ENEMIES = [
 ('en_z1_belt', 1, 'a2 a3 a4 a3'), ('en_z1_long', 1, 'b3 b3b b4 b4b b4 b3b'), ('en_z1_west', 1, 'b4c b4d b5 b4d'), ('en_z1_north', 1, 'c2 c3 c4 c5 c4 c3'),
 ('en_z1_bin', 1, 'pw pnw pn pne pe pse ps psw'), ('en_z1_valley_a', 1, 'v2 v3 v4 v5 v6 v5 v4 v3'), ('en_z1_valley_b', 1, 'u6 u5 u4 u3 u4 u5'),
 ('en_z2_tow', 2, 'm5 n1 n2 n3 n2 n1'), ('en_z2_sewer', 2, 'o7 o8 o9 o10 o9 o8'), ('en_z2_upper', 2, 'o14 o15 o16 o17 o16 o15'), ('en_z2_pipe', 2, 'j3 j4 j5 j6 j7 j6 j5 j4'),
 ('en_z2_south', 2, 'l4 l5 l6 l7 l6 l5'), ('en_z2_exit', 2, 'y2 y3 y4 y5 y4 y3'),
 ('en_z3_aisle_a', 3, 'z2 z2b z2c z3 z2c z2b'), ('en_z3_aisle_b', 3, 'z6 z6b z6c z7 z6c z6b'), ('en_z3_crt', 3, 'tE tNE tN tNW tS'),
 ('en_z3_phone', 3, 'x2b x2c x3 x2c'), ('en_z3_tape', 3, 'x3b x3c x4 x4b x4 x3c'), ('en_z3_tree', 3, 'aSE aE aN aW aS'),
]

# ───────────────────────── 解谜搜索 ─────────────────────────
def dist(a, b):
    p, q = N[a], N[b]
    return math.dist(p, q)

def gates():
    g = []
    for s in SWITCH:
        for o in s['opens']:
            if o not in g: g.append(o)
    return g
G = gates(); GI = {g: i for i, g in enumerate(G)}

def graph():
    adj = defaultdict(list)
    for e in E:
        if e['kind'] == 'div': continue
        adj[e['a']].append((e['b'], dist(e['a'], e['b']), e['gate'], 1)); adj[e['b']].append((e['a'], dist(e['a'], e['b']), e['gate'], 1))
    for a, b, v in DIV:
        d = dist(a, 'X1') + dist('X1', b)
        adj[a].append((b, d, 'A_Diverter1', v)); adj[b].append((a, d, 'A_Diverter1', v))
    return adj

def flip(state, sw, mode):
    m = sw['mode'] if mode == 'design' else mode
    bit = 1 << (len(G) + SWITCH.index(sw))
    if m == 'once' and state & bit: return None
    for o in sw['opens']:
        b = 1 << GI[o]
        if o in sw.get('sticky', ()): state |= b
        elif m == 'toggle': state ^= b
        else: state |= b
    return state | bit if m == 'once' else state

def explore(start='spawn', goal='boss', mode='design', init=0):
    """全状态搜索：返回最短解、可达状态数、会卡死的状态数。"""
    adj = graph(); at = defaultdict(list)
    for s in SWITCH: at[s['node']].append(s)
    D = {(start, init): 0.0}; P = {}; Q = [(0.0, start, init)]; rev = defaultdict(list); done = set()
    while Q:
        d, n, st = heapq.heappop(Q)
        if (n, st) in done: continue
        done.add((n, st))
        nxt = [(b, st, L, None) for b, L, g, v in adj[n] if g is None or (st >> GI[g] & 1) == v]
        for s in at[n]:
            f = flip(st, s, mode)
            if f is not None and f != st: nxt.append((n, f, 0.0, s['id']))
        for b, f, L, act in nxt:
            rev[(b, f)].append((n, st))
            if d + L < D.get((b, f), 1e18): D[(b, f)] = d + L; P[(b, f)] = ((n, st), act); heapq.heappush(Q, (d + L, b, f))
    def back(target):
        seen = {k for k in done if k[0] == target}; stack = list(seen)
        while stack:
            for p in rev[stack.pop()]:
                if p not in seen: seen.add(p); stack.append(p)
        return len(done - seen)
    goals = sorted((D[k], k) for k in done if k[0] == goal)
    path, acts = [], []
    if goals:
        k = goals[0][1]
        while k in P:
            p, act = P[k]
            if act: acts.append(act)
            else: path.append(k[0])
            k = p
        path.append(k[0])
    return dict(length=goals[0][0] if goals else None, path=path[::-1], acts=acts[::-1], states=len(done), stuck_goal=back(goal), stuck_exit=back(start), nodes=len({k[0] for k in done}))

def full_open():
    return (1 << len(G)) - 1

def shortcut_time():
    adj = graph(); st = full_open(); D = {'spawn': 0.0}; Q = [(0.0, 'spawn')]
    while Q:
        d, n = heapq.heappop(Q)
        if d > D[n]: continue
        for b, L, g, v in adj[n]:
            if g and (st >> GI[g] & 1) != v: continue
            if d + L < D.get(b, 1e18): D[b] = d + L; heapq.heappush(Q, (d + L, b))
    return D['boss']

def cycles(static=True):
    """回环数（圈秩）。static=True 只算不靠机关的边。"""
    V = set(); F = 0; par = {}
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    es = [(e['a'], e['b']) for e in E if e['kind'] != 'div' and not (static and e['gate'])] + ([] if static else [(a, b) for a, b, _ in DIV]) + ([('a4', 'b1'), ('c1', 'f1')] if static else [])
    c = 0
    for a, b in es:
        for q in (a, b): par.setdefault(q, q)
        ra, rb = find(a), find(b)
        if ra == rb: c += 1
        else: par[ra] = rb
    return c

def walk():
    """给 layout 的路网。道岔中心被转闸占着，不放节点：换成四个口子上的点，两两之间写明转闸要在哪个状态。返回 (节点, [(a, b, 宽, 机关, 状态)])。"""
    cx, cz, y = N['X1']; P = {n: p for n, p in N.items() if n != 'X1'}; P.update({'X_'+a: (cx+4.2*u, cz+4.2*v, y) for a, (u, v) in dict(a4=(0, -1), b1=(-1, 0), c1=(0, 1), f1=(1, 0)).items()}); out, seen = [], set()
    for e in E:
        a, b = e['a'], e['b'] if e['kind'] != 'div' else 'X_'+e['a']; k = frozenset((a, b))
        if k not in seen: seen.add(k); out.append((a, b, e['w'], e['gate'], None))
    return P, out+[('X_'+a, 'X_'+b, 3.6, 'A_Diverter1', v) for a, b, v in DIV]

def dead_ends():
    """真正的死胡同：只连一条路、又不是房间里的站位。"""
    deg = defaultdict(set)
    for e in E:
        if e['kind'] == 'room': deg[e['a']].add(None); deg[e['b']].add(None)
        deg[e['a']].add(e['b']); deg[e['b']].add(e['a'])
    return sorted(n for n, s in deg.items() if len(s) == 1 and n not in ('spawn', 'boss'))

def report():
    r = {}
    for m in ('design', 'once', 'toggle'):
        q = explore(mode=m)
        r[m] = dict(length_m=round(q['length'], 1), minutes=round(q['length']/RUN/60, 2), order=q['acts'], states=q['states'], stuck_goal=q['stuck_goal'], stuck_exit=q['stuck_exit'], nodes=q['nodes'], of=len([n for n in N if n != 'X1']))
        if m == 'design': r['path'] = q['path']
    L = shortcut_time()
    r.update(shortcut_m=round(L, 1), shortcut_s=round(L/RUN, 1), loops_static=cycles(True), loops_open=cycles(False), dead_ends=dead_ends())
    return r

if __name__ == '__main__':
    import json
    r = report(); p = r.pop('path'); print(json.dumps(r, ensure_ascii=False, indent=1)); print(' '.join(p))
