"""玩法数据：字条、宝箱、出生点、声音、道具、区域，以及碰撞体。坐标在这里换成 Unity（x 东、y 上、z 北）。"""
import math
import numpy as np
import plan as PL
from geo import patches, Region, runs, height

NOTES = [
 dict(id='nt_welcome', at=(6.6, 2.2), y=0, yaw=300, text='【系统通知】您已成功进入回收站。本站项目将在 30 天后永久删除。如非本人操作，请忽略本通知；如为本人操作，也请忽略，反正来都来了。'),
 dict(id='nt_sortlog', at=(-46.2, 33.2), y=4, yaw=315, text='分拣日志。03:02 收到「最终版.doc」。03:02 收到「最终版2.doc」。03:03 收到「最终版_真的最终.doc」。03:04 收到「最终版_打死不改.doc」。03:05 打死了。'),
 dict(id='nt_sticker', at=(-55.9, 29.3), y=0, yaw=250, text='表情包下架说明：该表情因「发的人都三十岁了」停止使用。最后一次使用是在家族群，收到 0 个回复。它说自己尽力了。'),
 dict(id='nt_howto', at=(-12.9, 50.2), y=-4, yaw=315, text='还原终端使用说明：能还原桥，能还原梯子，能还原昨天的作业。不能还原昨天。'),
 dict(id='nt_forget', at=(-54.7, 82.4), y=-4, yaw=315, text='您收藏的网页《怎样忘记一个人（共 3 步）》已失效。第 1 步还没加载出来。'),
 dict(id='nt_photo', at=(63.2, 85.6), y=4, yaw=135, text='IMG_2047.jpg 已损坏，无法显示。可恢复的部分：右下角 4%。画面内容：一只挥手的手。拍摄日期：毕业典礼。'),
 dict(id='nt_hostlog', at=(23.0, 128.2), y=0, yaw=60, text='主机运行日志，第 9131 天。今日访问量 0，昨日访问量 0。已为可能到来的访客保持开机。备注：电费不是我交的。'),
 dict(id='nt_mom', at=(-46.0, 131.0), y=0, yaw=0, text='收件人：妈。「这周不回去了，有点忙。」（已删除）「这周不回去了，票没抢到。」（已删除）「妈，我想吃你做的饭。」草稿保存于 23:58，没有发送。'),
 dict(id='nt_inbox', at=(-57.4, 111.2), y=0, yaw=225, text='收件箱已满（200/200），请删除部分短信。机主删掉了所有验证码，留下 199 条「到家了吗」。'),
 dict(id='nt_floppy', at=(-62.9, 97.4), y=0, yaw=250, text='软盘标签：重要！！！里面只有一个文件：《重要的东西放哪了.txt》。文件大小 0 KB。'),
 dict(id='nt_group', at=(-36.6, 124.6), y=0, yaw=215, text='「高三(2)班永不散场」群聊已解散。解散前最后一条消息：「有人在吗？」三年前。倒数第二条消息：「下次一定聚。」'),
 dict(id='nt_rules', at=(-4.4, 96.0), y=0, yaw=150, text='压缩仓操作规程。一、压缩前请再看一眼。二、看过了就不要再看第二眼。三、第二条没有人做到过，所以压板一直停在半空。'),
]
SPOTS = [('sp_back', 'look', '返回门', (0, 1.6, 0), 180), ('sp_window', 'photo', '回收站窗口', (0, 7.4, 0), 0), ('sp_bin', 'look', '回收站桶', (0, 20.6, 0), 0), ('sp_yard', 'photo', '分拣场瞭望台', (-50.6, 34.0, 4), 135),
 ('sp_valley', 'look', '没整理完的山谷', (57, 36.6, 0), 270), ('sp_404', 'photo', '卡住的 404', (0, 52.4, 0), 0), ('sp_canal', 'look', '数据泥运河', (-40, 53.6, -4), 0), ('sp_overlook', 'photo', '高桥边', (45, 66.4, 4), 225),
 ('sp_crt', 'look', '显像管塔', (28.75, 104.4, 0), 0), ('sp_phones', 'phone', '没发出去的短信墙', (-40, 134.4, 0), 0), ('sp_tree', 'photo', '数据线树', (-41.5, 104.6, 0), 0), ('sp_plate', 'look', '停在半空的压板', (0, 112.6, 0), 0),
 ('sp_wifi_plaza', 'wifi', '桶边灯塔', (9.0, 23.4, 0), 48), ('sp_wifi_ante', 'wifi', '前厅灯塔', (-6.6, 93.8, 0), 300)]
AREAS = [('返回门', 0, 4, 19, 9), ('删除滑道 分拣场', -41, 20, 56, 38), ('回收站桶', 0, 27.75, 25, 24.5), ('删除滑道 文件夹山谷', 41, 24, 54, 32), ('断链管线 南岸', 0, 48.5, 136, 12.6), ('断链管线 运河', 0, 60, 136, 10.4), ('断链管线 北岸', 0, 76, 136, 21.6),
 ('旧机坟场 机柜巷', 53, 116, 32, 40), ('旧机坟场 显像管塔', 28.75, 109.5, 14, 24.4), ('旧机坟场 数据线树', -41.5, 115.5, 24, 24), ('旧机坟场 手机墙', -45, 133, 46, 6), ('压缩仓前厅', 0, 94, 20, 9), ('压缩仓', 0, 117, 31, 31)]
SOUNDS = [('indoor', 0, 4, 2, 18), ('station', 0, 28, 6, 26), ('indoor', -32, 20, 2, 26), ('park', 41, 24, 2, 34), ('river', -44, 60, -4, 30), ('river', 0, 60, -2, 26), ('river', 44, 60, 0, 30), ('indoor', 49, 116, 2, 30), ('station', 28.75, 109.5, 3, 18), ('school', -45, 133, 2, 24), ('shrine', -41.5, 115.5, 4, 20), ('station', 0, 117, 8, 24)]
# 公共道具（别人做模型，这里只写位置）：id, x, y(北), 高度, yaw
PROPS = [('cone', -4.9, 9.2, 0, 10), ('cone', 4.9, 9.3, 0, 200), ('crates', -8.7, 1.2, 0, 90), ('boxes', 8.7, 1.1, 0, 250), ('vending_a', -8.75, 5.4, 0, 90), ('bench_wood', 8.8, 5.0, 0, 270), ('bins', 23.6, 1.7, 0, 0), ('boxes', 30.4, 6.0, 0, 170), ('crates', -28.4, 2.0, 0, 20),
 ('cone', -27.6, 17.0, 0, 0), ('cone', -36.6, 23.4, 0, 0), ('crates', -65.9, 1.9, 0, 45), ('boxes', -67.0, 17.6, 0, 95), ('crates', -67.0, 37.6, 0, 100), ('boxes', -42.0, 37.8, 0, 160), ('cone', -29.6, 38.0, 0, 0), ('bins', -21.4, 21.9, 0, 180), ('gacha', -10.9, 31.8, 0, 90), ('claw_machine', -11.0, 33.9, 0, 110), ('vending_b', 11.4, 31.0, 0, 270), ('bench_stone', -10.9, 24.4, 0, 90), ('a_board', 3.0, 34.6, 0, 170),
 ('boxes', 66.8, 34.0, 0, 270), ('crates', 66.7, 14.4, 0, 260), ('boxes', 27.2, 11.4, 0, 20), ('cone', 14.6, 17.6, 0, 0), ('notice_board', -8.9, 49.6, 0, 90), ('cone', -1.9, 53.4, 0, 0), ('cone', 2.0, 53.5, 0, 0), ('crates', 8.9, 46.0, 0, 270), ('boxes', -66.9, 46.8, -4, 90), ('cone', -58.8, 53.2, -4, 0), ('crates', -66.8, 86.0, -4, 120), ('bins', -50.7, 82.0, 0, 90), ('boxes', -27.0, 86.0, 0, 185), ('phone_booth', -8.0, 67.0, 0, 90), ('bench_wood', 7.8, 75.6, 0, 270), ('mailbox', -4.6, 79.4, 0, 200),
 ('boxes', 50.6, 85.8, 4, 200), ('crates', 14.2, 66.4, 4, 45), ('ac_unit', 38.0, 86.2, 4, 180), ('boxes', 66.6, 44.2, 4, 280), ('bench_wood', 60.6, 54.0, 4, 0), ('vending_a', 58.2, 42.7, 4, 0), ('bins', 60.0, 42.6, 4, 0), ('cone', 39.2, 53.4, 4, 0), ('crates', 59.0, 66.2, 4, 0), ('bins', 63.1, 72.2, 4, 90), ('boxes', 66.7, 134.4, 0, 225), ('crates', 50.6, 98.4, 0, 200), ('vending_a', 22.4, 118.6, 0, 90), ('gacha', 22.3, 101.4, 0, 90), ('bench_stone', 33.8, 118.4, 0, 215), ('boxes', 34.9, 128.4, 0, 0),
 ('ac_unit', 26.4, 89.7, 0, 0), ('cone', -8.9, 90.6, 0, 0), ('cone', 8.8, 90.6, 0, 0), ('crates', -22.0, 94.0, 0, 270), ('phone_booth', -65.9, 134.4, 0, 135), ('boxes', -66.9, 126.4, 0, 90), ('mailbox', -27.6, 131.0, 0, 0), ('bench_wood', -51.6, 109.6, 0, 60), ('crates', -31.4, 122.8, 0, 230), ('boxes', -43.6, 90.0, 0, 0), ('cone', -26.0, 104.0, 0, 0), ('cone', -22.0, 111.8, 0, 0)]
WALLS = 6.6

# ───────────────────────── 摆放 ─────────────────────────
_T = {}
def settle(x, y, z, w, d, yaw, gap=.08, reach=1.6):
    """挪到最近的合适位置：脚印加一圈余量整个落在同一层走道里，也不压着地标底座。"""
    if not _T:
        R = Region(patches(0), tops=False); q = [(R.V[list(f)], R.ps[R.C[t]]['y']) for t, f in enumerate(R.F) if R.kind(t) == 'flat']; _T['p'] = np.array([a for a, _ in q], float); _T['h'] = np.array([h for _, h in q], float)
    P = _T['p'][np.abs(_T['h']-z) < .05]; near = (np.abs(P-(x, y)).min(1) < 4+0*P[:, 0]).all(1) | ((P.min(1) < (x+3, y+3)) & (P.max(1) > (x-3, y-3))).all(1); P = P[near]; a, b, c = P[:, 0], P[:, 1], P[:, 2]; D = (b[:, 1]-c[:, 1])*(a[:, 0]-c[:, 0])+(c[:, 0]-b[:, 0])*(a[:, 1]-c[:, 1]); ok = np.abs(D) > 1e-12; a, b, c, D = a[ok], b[ok], c[ok], D[ok]
    t = math.radians(yaw); r, f = np.array([math.cos(t), -math.sin(t)]), np.array([math.sin(t), math.cos(t)]); g = np.linspace(-.5, .5, 7); foot = np.array([r*u*(w+2*gap)+f*v*(d+2*gap) for u in g for v in g]); blk = [(q[0], q[1], q[2]) for q in PL.BLOCK.values()]+[(*p, 1.2) for _, _, p in PL.BEACONS]
    def fits(o):
        q = foot+o; l0 = ((b[:, 1]-c[:, 1])*(q[:, None, 0]-c[:, 0])+(c[:, 0]-b[:, 0])*(q[:, None, 1]-c[:, 1]))/D; l1 = ((c[:, 1]-a[:, 1])*(q[:, None, 0]-c[:, 0])+(a[:, 0]-c[:, 0])*(q[:, None, 1]-c[:, 1]))/D
        return ((l0 > -1e-7) & (l1 > -1e-7) & (l0+l1 < 1+1e-7)).any(1).all() and all(((q-(u, v))**2).sum(1).min() > rr**2 for u, v, rr in blk)
    for k in range(int(reach/.05)):
        for i in range(max(1, 6*k)):
            s = 2*math.pi*i/max(1, 6*k); o = np.array([x+.05*k*math.cos(s), y+.05*k*math.sin(s)])
            if fits(o): return round(float(o[0]), 3), round(float(o[1]), 3)
    raise ValueError(('放不下', x, y, z, w, d))
for _n in NOTES: _n['at'] = settle(*_n['at'], _n['y'], .7, .7, _n['yaw'])
from preview import PROP
PROPS = [(i, *settle(x, y, z, PROP[i][0], PROP[i][1], a), z, a) for i, x, y, z, a in PROPS]

def U(x, y, z): return [round(float(x), 3), round(float(z), 3), round(float(y), 3)]     # Blender → Unity

# ───────────────────────── 碰撞体 ─────────────────────────
def static_collider(blocks):
    """地面、坡道、四周的墙、运河边的护栏、地标底座。返回 (顶点, 三角)，单面朝人。"""
    R = Region(patches(0), tops=False); V, F = [], []
    def poly(ps):
        o = len(V); V.extend(ps); F.extend((o, o+i, o+i+1) for i in range(1, len(ps)-1))
    hz = lambda t, pts: [height(R.ps[R.C[t]], *p) for p in pts]
    for t, f in enumerate(R.F):
        if R.kind(t) in ('flat', 'ramp'): q = R.V[list(f)]; poly([(*p, h) for p, h in zip(q, hz(t, q))])
    walk = ('flat', 'ramp')
    for (i, j), ts in R.edge.items():                        # 人在 i→j 左侧
        o = R.edge.get((j, i))
        if not o: continue
        a, b = ts[0], o[0]
        if R.kind(a) not in walk: continue
        p, q = R.V[j], R.V[i]; ha = hz(a, (p, q)); kb = R.kind(b)
        if kb in walk:
            hb = hz(b, (p, q))
            if max(hb[0]-ha[0], hb[1]-ha[1]) < .02: continue                          # 只在低的一侧立挡墙
            poly([(*p, ha[0]), (*q, ha[1]), (*q, hb[1]), (*p, hb[0])]); continue
        if kb == 'bridge': continue                          # 桥口：固定桥直接走，断桥由 C_A_Bar* 挡
        poly([(*p, ha[0]), (*q, ha[1]), (*q, ha[1]+WALLS), (*p, ha[0]+WALLS)])
    for e in PL.E:                                           # 固定桥
        if e['kind'] == 'bridge':
            x, z = PL.N[e['a']][0], PL.N[e['a']][2]; w = e['w']/2; y0, y1 = PL.CANAL['z0'], PL.CANAL['z1']; poly([(x-w, y0, z), (x+w, y0, z), (x+w, y1, z), (x-w, y1, z)]); poly([(x-w, y1, z), (x-w, y0, z), (x-w, y0, z+WALLS), (x-w, y1, z+WALLS)][::-1]); poly([(x+w, y0, z), (x+w, y1, z), (x+w, y1, z+WALLS), (x+w, y0, z+WALLS)][::-1])
    for x, y, r, z, h in blocks:
        n = 16 if r > 2 else 10; c = [(x+r/math.cos(math.pi/n)*math.cos(2*math.pi*k/n), y+r/math.cos(math.pi/n)*math.sin(2*math.pi*k/n)) for k in range(n)]
        for k in range(n): a, b = c[k], c[(k+1) % n]; poly([(*a, z-.05), (*b, z-.05), (*b, z+h), (*a, z+h)])
        poly([(*p, z+h) for p in c])
    return np.array(V, float), np.array(F, int), R

def box_col(cx, cy, z0, sx, sy, sz, rz):
    a = math.radians(rz); u = np.array([math.cos(a), math.sin(a)]); v = np.array([-u[1], u[0]]); c = np.array([cx, cy]); P = [c-u*sx/2-v*sy/2, c+u*sx/2-v*sy/2, c+u*sx/2+v*sy/2, c-u*sx/2+v*sy/2]
    V = [(*p, z0) for p in P]+[(*p, z0+sz) for p in P]; F = []
    for a_, b, c_, d in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): F += [(a_, b, c_), (a_, c_, d)]
    return V, F
def ramp_col(x0, cy, z0, run, w, rise):
    """东梯：楔形体，坡面加两侧护栏。"""
    V = [(x0, cy-w/2, z0), (x0+run, cy-w/2, z0), (x0+run, cy-w/2, z0+rise), (x0, cy+w/2, z0), (x0+run, cy+w/2, z0), (x0+run, cy+w/2, z0+rise)]; F = [(0, 1, 2), (3, 5, 4), (0, 2, 5), (0, 5, 3), (1, 4, 5), (1, 5, 2), (0, 3, 4), (0, 4, 1)]; return V, F
def mover_collider(cols):
    V, F = [], []
    for c in cols:
        v, f = ramp_col(*c[1:]) if c[0] == 'ramp' else box_col(*c); o = len(V); V += v; F += [tuple(i+o for i in t) for t in f]
    return np.array(V, float), np.array(F, int)

# ───────────────────────── layout.json ─────────────────────────
ARM = .95       # 扳开关时站在机器正面多远
def stand(s):
    """开关的站位：机器正面（yaw 朝向）一臂远。"""
    a = math.radians(s['yaw']); x, y = s['at']; return round(x+ARM*math.sin(a), 2), round(y+ARM*math.cos(a), 2)
def layout(sc):
    P, W = PL.walk(); names = list(P); ix = {n: i for i, n in enumerate(names)}; edges = [[ix[a], ix[b], w] for a, b, w, _, _ in W]; gated = [dict(edge=[ix[a], ix[b]], needs=g, state=1 if v is None else v) for a, b, _, g, v in W if g]
    mv = []
    for n, m in sc.mv.items():
        ax = m['axis']/np.linalg.norm(m['axis']); amt = m['amount']; u = [ax[0], ax[2], ax[1]]
        if m['kind'] == 'turn': amt = -amt                   # 左右手系互换，转角反号
        if amt < 0: amt = -amt; u = [-q for q in u]
        d = dict(object=n, kind=m['kind'], axis=[round(float(q), 5)+0.0 for q in u], amount=round(float(amt), 3), seconds=m['sec'], on=m['on'])
        if n in sc.col: d['collider'] = 'C_'+n
        d.update({k: v for k, v in m['ex'].items()}); mv.append(d)
    # pos 是玩家站的地方，model 是机器在的地方
    sw = [dict(id=s['id'], kind=s['kind'], name=s['name'], pos=U(*stand(s), PL.N[s['node']][2]), model=U(*s['at'], PL.N[s['node']][2]), yaw=s['yaw'], opens=s['opens']+([s['arm']] if s.get('arm') else []), mode=s['mode'], **(dict(keepOpen=s['sticky']) if s.get('sticky') else {})) for s in PL.SWITCH]
    return {'key': PL.KEY, 'version': 1,
     'spawns': [dict(id='entry', pos=[0, 0, 2], yaw=0)]+[dict(id='sp_'+b[0], pos=U(PL.N[b[1]][0], PL.N[b[1]][1], PL.N[b[1]][2]), yaw=0) for b in PL.BEACONS],
     'doors': [dict(id='exit_station_zero', name='返回第零基站', pos=[0, 0, 0.6], yaw=180, width=4.4)],
     'spots': [dict(id=i, kind=k, name=n, pos=U(*p), yaw=y) for i, k, n, p, y in SPOTS], 'stands': [],
     'walk': dict(nodes=[U(*P[n]) for n in names], edges=edges, gated=gated),
     'props': [dict(id=i, pos=U(x, y, z), yaw=a, scale=1) for i, x, y, z, a in PROPS],
     'lamps': [dict(pos=U(x, y, z), color=c, range=r, kind=k) for x, y, z, c, r, k in sc.lamps],
     'sounds': [dict(kind=k, pos=U(x, y, z), radius=r) for k, x, y, z, r in SOUNDS],
     'movers': mv, 'areas': [dict(name=n, center=[x, z], size=[w, d]) for n, x, z, w, d in AREAS],
     'beacons': [dict(id=i, pos=U(*p, PL.N[n][2])) for i, n, p in PL.BEACONS],
     'chests': [dict(id=i, pos=U(*p, PL.N[n][2]), yaw=y, tier=t) for i, n, p, y, t in PL.CHESTS],
     'enemies': [dict(id=i, zone=z, route=[ix[q] for q in r.split()]) for i, z, r in PL.ENEMIES],
     'switches': sw, 'notes': [dict(id=n['id'], pos=U(*n['at'], n['y']), yaw=n['yaw'], text=n['text']) for n in NOTES],
     'boss': dict(pos=U(*PL.BOSS_C, 0), yaw=180, radius=PL.BOSS_R)}, names
