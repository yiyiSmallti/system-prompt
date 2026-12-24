"""平面图 preview/plan.png：三层叠在一起画，二区下层另开一张小图；主路线、机关、近路、宝箱、字条、巡逻都标上。"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter
import maze as mz
from maze import P, X0, cx, cz as cy
from paint import SANS, SANS_B, SERIF_B, font
vx = lambda c: X0 + P * c; vy = lambda r: P * r
Q = 2                                                                    # 超采样
FILL = {0: '#DCEBF9', 1: '#DDD6F5', 2: '#FAECCB'}; WALL = '#6A5CAE'; INK = '#3E3570'
KIND = dict(ticket='#8E7FC8', pass_='#3FAE84', final='#D0923A', bridge='#3D9BD6', mirror='#D66FA2')


class Map:
    def __init__(s, im, m, ox, oy, k, y1): s.d = ImageDraw.Draw(im, 'RGBA'); s.im = im; s.m = m; s.ox, s.oy, s.k, s.y1 = ox * Q, oy * Q, k * Q, y1
    def p(s, x, y): return s.ox + (x + 68) * s.k, s.oy + (s.y1 - y) * s.k
    def rect(s, x0, y0, x1, y1, **k): a, b = s.p(x0, y1), s.p(x1, y0); s.d.rectangle((*a, *b), **k)
    def line(s, a, b, w, c): s.d.line([s.p(*a), s.p(*b)], fill=c, width=max(1, round(w * Q)))

    def cells(s, L, rows=range(20), shadow=False):
        """一层的格子和墙。"""
        m = s.m; ks = [k for k in m.cells if k[2] == L and k[1] in rows and not (k[0] in (9, 10) and 2 <= k[1] <= 6 and L == 0)]
        if shadow:
            sh = Image.new('L', s.im.size, 0); d = ImageDraw.Draw(sh)
            for c, r, _ in ks: a, b = s.p(vx(c), vy(r + 1)), s.p(vx(c + 1), vy(r)); d.rectangle((a[0] + 5 * Q, a[1] + 6 * Q, b[0] + 5 * Q, b[1] + 6 * Q), fill=120)
            s.im.paste(Image.new('RGB', s.im.size, '#7F78B8'), (0, 0), sh.filter(ImageFilter.GaussianBlur(5 * Q))); s.d = ImageDraw.Draw(s.im, 'RGBA')
        for c, r, _ in ks: s.rect(vx(c), vy(r), vx(c + 1), vy(r + 1), fill=FILL[L])
        for (c, r), q in m.stairs.items():
            if q['low'] + 1 == L or (q['low'] == 0 == L): self_ = r in rows; [s.line((vx(c) + .4, vy(r) + P * i / 8), (vx(c + 1) - .4, vy(r) + P * i / 8), 1, '#A79BD6') for i in range(1, 8)] if self_ else None
        ex = {(a, b) for a, b, _, _ in m.extra_links} | {(b, a) for a, b, _, _ in m.extra_links}; mid = lambda k: k[0] in (9, 10)
        for c, r, _ in ks:
            for dc, dr, a, b in ((-1, 0, (0, 0), (0, 1)), (1, 0, (1, 0), (1, 1)), (0, -1, (0, 0), (1, 0)), (0, 1, (0, 1), (1, 1))):
                k, n = (c, r, L), (c + dc, r + dr, L); op = frozenset((k, n)) in m.links
                if n in m.cells:
                    if k in m.skip and n in m.skip: op = True
                    elif (k in m.skip) != (n in m.skip): o = n if k in m.skip else k; op = any(isinstance(x, str) and y == o for x, y in ex)
                for i, q in m.stairs.items():                              # 楼梯格和上一层的平台相连
                    if (c, r) == i and (c + dc, r + dr) != i and dr == (1 if q['up'] == 'N' else -1): op = True
                    if (c + dc, r + dr) == i and dr == (-1 if q['up'] == 'N' else 1) and L == q['low'] + 1: op = True
                if L == 0 and r == 0 and dr == -1 and c in (9, 10): op = True
                if L == 0 and r == 12 and dr == 1 and mid(k) or L == 1 and r == 14 and mid(k) and dr != 0: op = True
                if not op: s.line((vx(c + a[0]), vy(r + a[1])), (vx(c + b[0]), vy(r + b[1])), 2.6 if s.k > 6 * Q else 1.6, WALL)


def draw(w, path):
    m, L = w.m, w.lay; W, H_ = 2060, 1580; im = Image.new('RGB', (W * Q, H_ * Q), '#CFE3F6'); d = ImageDraw.Draw(im, 'RGBA'); rs = random.Random(4); f = lambda p, z: font(p, z * Q)
    for i in range(260):                                                  # 云海底子
        x, y, r = rs.uniform(0, W * Q), rs.uniform(0, H_ * Q), rs.uniform(30, 120) * Q
        for k in range(3): d.ellipse((x + (k - 1) * r * .8 - r * .62, y - r * .4 + abs(k - 1) * r * .14, x + (k - 1) * r * .8 + r * .62, y + r * .4), fill=(255, 255, 255, 34))
    A = Map(im, m, 30, 64, 10.45, 138.); d = A.d
    def base(M, rows=range(20), low=False):
        M.cells(0, rows)
        if not low:
            M.rect(-3.3, vy(2), 3.3, vy(7), fill='#FFFFFF'); M.rect(-6.6, cy(5) - 2.7, -3.3, cy(5) + 2.7, fill='#FFFFFF'); [M.line((x, vy(2)), (x, vy(7)), 1.8, '#C9A24F') for x in (-3.3, 3.3)]; [M.line((x, vy(2)), (x, vy(7)), 2.6, WALL) for x in (-6.6, 6.6)]
        M.cells(1, rows if not low else range(0)); M.rect(-6.6, vy(13), 6.6, vy(14), fill='#E9E3FA'); [M.line((-6.6, vy(13) + P * i / 10), (6.6, vy(13) + P * i / 10), 1, '#A79BD6') for i in range(1, 10)]; [M.line((x, vy(13)), (x, vy(14)), 2.6, WALL) for x in (-6.6, 6.6)]
    base(A); A.cells(2, shadow=True); d = A.d; A.rect(-6.6, cy(10) - 2.7, 6.6, cy(10) + 2.7, fill=FILL[2]); [A.line((-6.6, cy(10) + q), (6.6, cy(10) + q), 1.8, '#C9A24F') for q in (-2.7, 2.7)]
    A.rect(-3.3, vy(15), 3.3, 104.4, fill=FILL[1]); [A.line((x, vy(15)), (x, 104.4), 2.6, WALL) for x in (-3.3, 3.3)]; c = A.p(0, 117.5)
    for r, q in ((18.6, '#B9AEE3'), (13.6, '#EFEBFB'), (9.4, '#DDD6F5'), (4.4, '#8E7FC8')): d.ellipse((c[0] - r * A.k, c[1] - r * A.k, c[0] + r * A.k, c[1] + r * A.k), fill=q, outline=WALL, width=2 * Q)
    A.rect(-3.0, 102.5, 3.0, 105.4, fill='#EFEBFB'); x, y = cx(13), cy(9); pts = [A.p(x + (.4 + 2.4 * i / 60) * math.cos(i * .28), y + (.4 + 2.4 * i / 60) * math.sin(i * .28)) for i in range(61)]; d.line(pts, fill='#A79BD6', width=2 * Q)
    # 主路线
    nodes, edges, adj = mz.graph(m); dist, order = mz.solve(m, adj); route = []
    for via, leg in order: route += [mz.node_pos(m, k) for k in (leg if not route else leg[1:])]
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); ld.line([A.p(q[0], q[2]) for q in route], fill=(232, 140, 60, 255), width=9 * Q, joint='curve'); lay.putalpha(lay.getchannel('A').point(lambda v: v * 88 // 255)); im.paste(lay, (0, 0), lay); A.d = d = ImageDraw.Draw(im, 'RGBA')
    # 巡逻
    N = L['walk']['nodes']
    for e in L['enemies']:
        q = [A.p(N[i][0], N[i][2]) for i in e['route']]
        for a, b in zip(q, q[1:]):
            n = max(1, int(math.dist(a, b) / (7 * Q))); [d.ellipse((a[0] + (b[0] - a[0]) * i / n - 1.6 * Q, a[1] + (b[1] - a[1]) * i / n - 1.6 * Q, a[0] + (b[0] - a[0]) * i / n + 1.6 * Q, a[1] + (b[1] - a[1]) * i / n + 1.6 * Q), fill='#D2466B') for i in range(n + 1)]
    # 闸门、云桥
    def gates(M, names=None, lab=True):
        for n, g in m.gates.items():
            if names and n not in names: continue
            a, o = w.moving[n] if hasattr(w, 'moving') else (w.mv[n][0].arrays(), w.mv[n][1]); lo, hi = a[0].min(0), a[0].max(0); wd, dp = hi[0] - lo[0], hi[1] - lo[1]; c = KIND[g['kind'] if g['kind'] != 'pass' else 'pass_']; x, y = o[0], o[1]
            if g['kind'] == 'bridge': q = dict(A_Cloud_Bridge_1=(vx(15), cy(10) - 2.7, vx(17), cy(10) + 2.7), A_Cloud_Bridge_2=(cx(2) - 2.7, vy(8), cx(2) + 2.7, vy(9)), A_Cloud_Bridge_3=(vx(1), cy(9) - 2.7, vx(2), cy(9) + 2.7))[n]; M.rect(*q, fill=(120, 196, 240, 225), outline=c, width=2 * Q); x, y = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; t = '桥' + n[-1]
            else: M.rect(x - 2.6 if wd > dp else x - .55, y - .55 if wd > dp else y - 2.6, x + 2.6 if wd > dp else x + .55, y + .55 if wd > dp else y + 2.6, fill=c); t = g['label'] if g['kind'] in ('ticket', 'final') else n.split('_')[-1] if g['kind'] == 'pass' else '镜'
            if lab: p_ = M.p(x, y); r = 9 * Q; M.d.ellipse((p_[0] - r, p_[1] - r, p_[0] + r, p_[1] + r), fill='white', outline=c, width=2 * Q); M.d.text(p_, t, font=f(SANS_B, 11 if len(t) < 2 else 8), fill=c, anchor='mm')
    gates(A, [n for n in m.gates if n not in ('A_Pass_4', 'A_Pass_5', 'A_Gate_D')])
    # 宝箱、字条、灯塔
    def things(M, ok):
        d = M.d
        for c in L['chests']:
            if ok(c['pos']): x, y = M.p(c['pos'][0], c['pos'][2]); r = 8 * Q; d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill='#E8B33C', outline='#8A6414'); d.text((x, y), str(c['tier']), font=f(SANS_B, 9), fill='#5A3F08', anchor='mm')
        for c in L['notes']:
            if ok(c['pos']): x, y = M.p(c['pos'][0], c['pos'][2]); d.rectangle((x - 8 * Q, y - 9 * Q, x + 8 * Q, y + 9 * Q), fill='#FFFDF6', outline='#8E7FC8', width=Q); d.text((x, y), c['id'][1:], font=f(SANS_B, 10), fill=INK, anchor='mm')
        for c in L['beacons']:
            if ok(c['pos']): x, y = M.p(c['pos'][0], c['pos'][2]); q = [(x + (13 if i % 2 == 0 else 6) * Q * math.sin(i * math.pi / 5), y - (13 if i % 2 == 0 else 6) * Q * math.cos(i * math.pi / 5)) for i in range(10)]; d.polygon(q, fill='#FFE07A', outline='#B07B12')
    under = lambda p: p[1] < 1 and 46.2 < p[2] < 92.4 and abs(p[0]) > 6.6
    things(A, lambda p: not under(p))
    # 开关：按最短通关顺序编号
    seq = {v: i + 1 for i, (v, _) in enumerate(order)}
    def sw(M, ok):
        for c in L['switches']:
            if not ok(c['pos']): continue
            x, y = M.p(c['pos'][0], c['pos'][2]); r = 10 * Q; col = KIND['ticket'] if 'ticket' in c['id'] else KIND['bridge'] if 'bridge' in c['id'] else KIND['final'] if 'rate' in c['id'] else KIND['pass_']; M.d.ellipse((x - r, y - r, x + r, y + r), fill=col, outline='white', width=2 * Q); M.d.text((x, y), str(seq.get(c['id'], '·')), font=f(SANS_B, 11), fill='white', anchor='mm')
    sw(A, lambda p: not under(p)); x, y = A.p(0, 2.4); d.polygon([(x, y - 14 * Q), (x + 11 * Q, y + 9 * Q), (x - 11 * Q, y + 9 * Q)], fill='#D2466B'); d.text((x, y + 20 * Q), '入口', font=f(SANS_B, 14), fill='#B0304F', anchor='mm')
    halo = lambda D, p, s_, ft, c=INK: (D.text(p, s_, font=ft, fill=c, anchor='mm', stroke_width=3 * Q, stroke_fill=(255, 255, 255, 215)))
    for t, a, b, z in (('一区  取号大厅', -46, 17.6, 25), ('二区  窗口长廊', -22, 89.4, 25), ('三区  满意度中庭', -46, 95.7, 25), ('总服务台', 0, 117.5, 21), ('候号厅', -59.4, 33, 14), ('填单处', -29.7, 33, 14), ('巨钟', 0, 26.4, 15), ('贵宾室', 13.2, 22, 14), ('叫号厅', 33, 26.4, 14), ('回复单瀑布', -46.2, 73.6, 14), ('满意度花园', -49.5, 121.5, 14), ('五星碑林', -28, 126, 14), ('裂缝', 31, 112, 14), ('枯花园', 49.5, 121.5, 14)): halo(d, A.p(a, b), t, f(SERIF_B, z))
    # 右栏
    X = 1476; F = lambda y, s_, p, z, c=INK: d.text((X * Q, y * Q), s_, font=f(p, z), fill=c, anchor='lm'); d.rounded_rectangle(((X - 22) * Q, 40 * Q, (W - 24) * Q, (H_ - 40) * Q), 18 * Q, fill=(255, 255, 255, 214)); F(82, '云端回廊', SERIF_B, 42); F(126, 'maze_cloud　北在上　1 格 6.6 米　占地 132 × 137 米', SANS, 16)
    allg, _ = mz.shortest(adj, 'START', frozenset(m.gates)); loops, ends, _ = mz.topology(m, nodes, edges)
    for i, s_ in enumerate(('主路线 %.0f 米，按 4.6 米/秒跑 %.1f 分钟' % (dist, dist / mz.RUN / 60), '近路全开后入口到头目厅 %.0f 秒' % (allg['R0'] / mz.RUN), '独立回环 %d，死路 %d，近路 7，开关 16' % (loops, len(ends)), '宝箱 %d，字条 %d，巡逻 %d，灯塔 %d' % (len(L['chests']), len(L['notes']), len(L['enemies']), len(L['beacons'])))): F(168 + i * 28, s_, SANS, 18)
    F(306, '二区下层（0 米），主图里被 7.68 米的回廊盖住', SANS_B, 16); B = Map(im, m, X - 14, 322, 4.18, 94.); base(B, range(7, 13), True); gates(B, ['A_Pass_4', 'A_Pass_5', 'A_Gate_D']); ld = Image.new('RGBA', im.size, (0, 0, 0, 0)); q = ImageDraw.Draw(ld)
    for a, b in zip(route, route[1:]):
        if max(a[1], b[1]) < 4 and 46 < a[2] < 93 and 46 < b[2] < 93 and abs(a[0]) < 40: q.line([B.p(a[0], a[2]), B.p(b[0], b[2])], fill=(232, 140, 60, 255), width=5 * Q)
    ld.putalpha(ld.getchannel('A').point(lambda v: v * 88 // 255)); im.paste(ld, (0, 0), ld); d = ImageDraw.Draw(im, 'RGBA'); B.d = d; things(B, under); sw(B, under); [halo(d, B.p(a, b), t, f(SERIF_B, 12)) for t, a, b in (('文件分拣', -27, 60), ('档案室', 21, 66), ('后台', 21, 56))]
    y = 552; F(y, '图例', SANS_B, 18); y += 32
    for c, s_ in ((FILL[0], '0 米'), (FILL[1], '3.84 米'), (FILL[2], '7.68 米')): d.rectangle((X * Q, (y - 10) * Q, (X + 26) * Q, (y + 10) * Q), fill=c, outline=WALL, width=Q); d.text(((X + 38) * Q, y * Q), s_, font=f(SANS, 16), fill=INK, anchor='lm'); y += 28
    d.line([(X * Q, y * Q), ((X + 26) * Q, y * Q)], fill='#EFA869', width=8 * Q); d.text(((X + 38) * Q, y * Q), '最短通关路线（圆圈里的数字是按开关的次序）', font=f(SANS, 16), fill=INK, anchor='lm'); y += 28
    for c, s_ in ((KIND['ticket'], '叫号门 A–D：取号机吐号，闸门沉下去'), (KIND['pass_'], '近路 1–7：从里侧拉杆打开'), (KIND['final'], '满意度闸 西、东：两座花园各评一次五星'), (KIND['bridge'], '移动云桥 1–3：滑到位才能过'), (KIND['mirror'], '镜面门：七扇大窗里唯一不笑的那扇')): d.rectangle((X * Q, (y - 7) * Q, (X + 26) * Q, (y + 7) * Q), fill=c); d.text(((X + 38) * Q, y * Q), s_, font=f(SANS, 16), fill=INK, anchor='lm'); y += 28
    for k, s_ in (('c', '宝箱（数字是档次）'), ('n', '字条（数字是编号）'), ('b', '灯塔信标'), ('e', '巡逻路线')):
        x_, y_ = (X + 13) * Q, y * Q
        if k == 'c': r = 9 * Q; d.polygon([(x_, y_ - r), (x_ + r, y_), (x_, y_ + r), (x_ - r, y_)], fill='#E8B33C', outline='#8A6414')
        elif k == 'n': d.rectangle((x_ - 8 * Q, y_ - 9 * Q, x_ + 8 * Q, y_ + 9 * Q), fill='#FFFDF6', outline='#8E7FC8', width=Q)
        elif k == 'b': d.polygon([(x_ + (12 if i % 2 == 0 else 5.5) * Q * math.sin(i * math.pi / 5), y_ - (12 if i % 2 == 0 else 5.5) * Q * math.cos(i * math.pi / 5)) for i in range(10)], fill='#FFE07A', outline='#B07B12')
        else: [d.ellipse((x_ + (i - 1.5) * 8 * Q - 2 * Q, y_ - 2 * Q, x_ + (i - 1.5) * 8 * Q + 2 * Q, y_ + 2 * Q), fill='#D2466B') for i in range(4)]
        d.text(((X + 38) * Q, y_), s_, font=f(SANS, 16), fill=INK, anchor='lm'); y += 28
    y += 14; F(y, '通关次序', SANS_B, 18); y += 30; name = dict(ticket_a='取 A 号', ticket_b='取 B 号', ticket_c='取 C 号', ticket_d='取 D 号', bridge_1='调来云桥 1', bridge_2='调来云桥 2', bridge_3='踩板，云桥 3 过来', rate_west='西花园评五星', rate_east='东花园评五星', boss='总服务台'); acc = 0
    for i, (v, leg) in enumerate(order): acc += sum(math.dist(mz.node_pos(m, a), mz.node_pos(m, b)) for a, b in zip(leg, leg[1:])); F(y, '%2d　%s' % (i + 1, name.get(v, '拉杆 ' + v[-1] + '，开近路')), SANS, 16); d.text(((W - 60) * Q, y * Q), '%d 米' % round(acc), font=f(SANS, 16), fill='#8478B4', anchor='rm'); y += 26
    d.text((30 * Q, 34 * Q), '《System Prompt》潜空间迷宫 · 平面图', font=f(SERIF_B, 24), fill=INK, anchor='lm'); path.parent.mkdir(parents=True, exist_ok=True); im.resize((W, H_), Image.LANCZOS).save(path, optimize=True)
