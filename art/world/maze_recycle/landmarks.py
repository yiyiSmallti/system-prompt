"""地标和各区布景。每个函数往 Scene 里加零件；会动的登记成 A_ 活动件。"""
from sets import *

# ═════════════════════════ 入口：一扇巨大的窗口 ═════════════════════════
def entry(sc):
    r = rg('entry')
    # 返回门：身后那扇还亮着的窗
    q = [box(6.9, 1.5, .16, T('hazard'), P('amber'), b=.03, skip='dk').at(0, .12)]
    for s in (-1, 1): q.append(box(.9, 1.6, 6.3, P('slate3'), P('white'), b=.09, skip='dk').at(s*3.0, .05))
    q += [box(7.3, 1.7, 1.1, P('blue'), P('blueL'), b=.1, skip='k').at(0, -.02, 6.1), sign('s_back', 3.6, .2, light=False).at(0, -.12, 6.18), quad([(-2.6, .75, .1), (2.6, .75, .1), (2.6, .75, 6.1), (-2.6, .75, 6.1)], G('glowG'))]
    q += [quad([(-2.4, .70, z), (2.4, .70, z), (2.4, .70, z+1.2), (-2.4, .70, z+1.2)], D('scan')) for z in (.5, 2.3, 4.3)]
    arc = lambda R_, a0, a1: [(.55+R_*math.cos(math.radians(a)), 3.0+R_*math.sin(math.radians(a))) for a in np.linspace(a0, a1, 9)]
    ar = [(-1.95, 4.02), (-.72, 2.98), (-.72, 3.66)]+arc(.66, 90, -90)+[(-1.15, 2.34), (-1.15, 1.62)]+arc(1.38, -90, 90)+[(-.72, 4.38), (-.72, 5.06)]    # 往回拐的箭头
    q.append(plate(ar, .22, P('white'), P('grn2')).at(0, .765)); sc.add(at(join(q), 0, 0, 0, 0)); sc.lamp(0, 1.2, 3.2, '#8CFFC0', 9)
    # 大窗口：标题栏、两侧边框、滚动条、文件树
    q = []
    for s in (-1, 1):
        q += [box(1.5, 1.5, 7.02, P('slate3'), P('white'), b=.1, skip='d').at(s*6.80, 0), box(1.7, 1.72, .5, P('blue'), P('blueL'), b=.08, skip='d').at(s*6.80, -.11)]
    q += [box(15.3, 1.5, 1.95, P('blue'), P('blueL'), b=.12, skip='').at(0, 0, 7.02), quad([(-7.35, -.015, 7.18), (7.35, -.015, 7.18), (7.35, -.015, 8.82), (-7.35, -.015, 8.82)], S('title')), box(15.5, 1.7, .22, P('white'), P('blueL'), b=.05, skip='').at(0, -.1, 8.95)]
    q += [quad([(7.35, 1.515, 7.18), (-7.35, 1.515, 7.18), (-7.35, 1.515, 8.82), (7.35, 1.515, 8.82)], S('title'))]
    q += [box(.62, .12, 5.7, P('slate1'), P('slate2'), b=.03, skip='k').at(6.80, -.10, .75), box(.46, .14, 1.7, P('sky'), P('skyL'), b=.05, skip='k').at(6.80, -.2, 4.1)]
    for z, a in ((.95, 180), (6.0, 0)): q.append(plate([(-.18, -.1), (.18, -.1), (0, .16)], .06, P('white'), P('white')).at(0, 0, 0, 0, 0, a).at(6.80, -.1, z+.12))
    for i, (nm, c) in enumerate((('folder', 0), ('heart', 0), ('photo', 0), ('chat', 0), ('trash', 0))): q.append(icon3(nm, .95, .18).at(-6.80, .02, 1.25+1.18*i))
    q.append(tube([(-6.80, -.02, .8), (-6.80, -.02, 6.4)], .04, 4, P('slate1')))
    sc.add(join(q).at(0, 11.1)); sc.lamp(-6.2, 10.6, 5.5, '#9CC8EE', 8); sc.lamp(6.2, 10.6, 5.5, '#9CC8EE', 8)
    g = [gate_bars(11.96, 5.9, 'slate2', 'slate4', 17), quad([(-5.8, -.142, .16), (5.8, -.142, .16), (5.8, -.142, .92), (-5.8, -.142, .92)], S('status')), box(11.7, .26, .86, P('slate3'), P('white'), b=.04, skip='').at(0, -.13, .11), sign('s_other', 3.6, .3, light=False).at(0, -.26, 2.55), sign('s_short', 2.6, .3, light=False).at(0, -.26, 2.55).at(rz=180)]
    gate(sc, 'A_GateS1', 0, 11.85, 0, 180, 11.96, 5.9, join(g), 2.2)
    ground(sc, 'day30', 0, 6.2, 0, 5.6, 3.5); ground(sc, 'cursor', -6.4, 4.2, 0, 1.5, 1.5, 300)
    overhead(sc, -11.2, 4, 0, 90, 5.6, 'zone1', 4.6); overhead(sc, 11.2, 4, 0, 270, 5.0, 'sort1', 3.0)
    for x in (-8.6, 8.6): sc.add(cursor3d(1.5).at(x, 7.9, 5.9, 20 if x < 0 else -20)); sc.add(box(.16, .16, 5.9, P('teal2'), P('teal5'), b=.02, skip='du').at(x, 7.98, 0))

# ═════════════════════════ 一区地标：三层楼高的回收站桶 ═════════════════════════
BIN = (0.0, 28.0)
def bin_landmark(sc):
    r = rg('bin'); q = []; R0, R1, z0, z1 = 3.9, 4.75, .95, 9.2; rad = lambda z: R0+(z-z0)/(z1-z0)*(R1-R0)
    q += [lathe([(5.25, 0), (5.25, .34)], 28, T('hazard'), smooth=False), lathe([(5.25, .34), (5.12, .44)], 28, P('amber'), smooth=False), disc(5.12, .44, 28, P('teal3'), r0=3.6), lathe([(4.35, .44), (4.35, .8), (4.15, .95), (3.9, .95)], 28, [P('rust2'), P('rust3'), P('rust1')])]
    q.append(lathe([(rad(z), z) for z in (z0, 2.5, 5.0, 7.3, z1)], 36, P('cream3')))
    for i in range(30):                                      # 竖棱，正面留出脸
        a = i*12
        d = (a-270+180) % 360-180
        if abs(d) < 40: continue
        q.append(prism([(-.17, -.02), (.17, -.02), (.11, -.17), (-.11, -.17)][::-1], 0, 1, P('cream4')).xf(np.array([[1, 0, 0, 0], [0, 1, -(rad(8.0)-rad(1.7)), -rad(1.7)], [0, 0, 6.3, 1.7], [0, 0, 0, 1.]])).at(rz=a+90))
    for z, h, c, e in ((1.45, .34, 'grn1', 'grn3'), (7.95, .36, 'grn1', 'grn3')): q.append(lathe([(rad(z), z), (rad(z)+.16, z+.05), (rad(z+h)+.16, z+h-.05), (rad(z+h), z+h)], 36, [P(e), P(c), P(e)]))
    q.append(lathe([(4.70, 9.1), (5.10, 9.2), (5.22, 9.42), (5.22, 9.72), (5.02, 9.86), (4.62, 9.86), (4.5, 9.0)], 36, [P('rust1'), P('rust2'), P('rust2'), P('rust3'), P('rust3'), P('teal1')])); q.append(disc(4.55, 9.05, 24, P('teal1')))
    def wrap(nm, a0, a1, za, zb, n=8, off=.03, sk=None):     # 贴在桶身上的弧面
        t = np.radians(np.linspace(a0, a1, n+1)); s = sk or D(nm)
        for i in range(n):
            pa = lambda t_, z: ((rad(z)+off)*math.cos(t_), (rad(z)+off)*math.sin(t_), z)
            q.append(quad([pa(t[i], za), pa(t[i+1], za), pa(t[i+1], zb), pa(t[i], zb)], crop(s, i/n, 0, (i+1)/n, 1), True))
    wrap('cycle', 270-21, 270+21, 2.15, 5.15)
    q.append(join([box(5.4, .22, 1.62, P('blue'), P('blueL'), b=.06, skip='').at(0, 0), quad([(-2.6, -.012, .06), (2.6, -.012, .06), (2.6, -.012, 1.56), (-2.6, -.012, 1.56)], S('label'))]).at(0, -rad(6)-.36, 5.35)); q += [box(.3, .5, .3, P('rust1'), b=0, skip='').at(s*1.9, -4.5, 6.0) for s in (-1, 1)]
    for s in (-1, 1):                                        # 眼睛：两盏困了的圆灯
        a = 270+s*15.5; M = lambda p: p.at(0, -rad(7.55)-.02, 7.48).at(rz=s*15.5); q += [M(tube([(0, .25, 0), (0, -.16, 0)], [.62, .60], 14, P('teal1'), cap=True, smooth=False, capskin=P('teal1'))), M(tube([(0, -.10, 0), (0, -.22, 0)], [.50, .46], 14, G('glowW'), cap=True, capskin=G('glowW'))), M(tube([(-s*.08, -.22, -.08), (-s*.08, -.25, -.08)], [.2, .19], 10, P('ink'), cap=True, capskin=P('ink')))]
        q.append(M(plate([(-.64, .02), (.64, .10), (.60, .34), (.38, .58), (0, .67), (-.38, .58), (-.60, .34)][::1] if s > 0 else [(-.64, .10), (.64, .02), (.60, .34), (.38, .58), (0, .67), (-.38, .58), (-.60, .34)], .14, P('rust2'), P('rust3')).at(0, -.18)))
    for a in (200, 340): q.append(join([ladder(8.4, .55), *[tube([(x, .1, z), (x, .55, z)], .03, 4, P('rust1')) for x in (-.27, .27) for z in (1.2, 4.2, 7.6)]]).at(0, -5.05, .44, 0, 0).at(rz=a+90) if a == 200 else pipe(elbow([(0, -5.05, .5), (0, -5.05, 8.7), (0, -4.6, 9.0)], .4, 3), .16, 'pipeR', 8, 2.4).at(rz=a+90))
    pile = [lathe([(4.5, 9.0), (0, 10.0)], 14, P('teal1'), smooth=False)]
    for i in range(44):                                      # 冒尖的旧图标：落在桶里的土包上，一个压一个
        a = r.uniform(0, 360); rr = 4.1*math.sqrt(r.random()); s = r.uniform(.8, 1.5); pile.append(drop(icon3(r.choice(list(tex.ICON)), s, .24).at(0, 0, 0, r.uniform(0, 360), r.uniform(-75, -15), r.uniform(-30, 30)).at(rr*math.cos(a), rr*math.sin(a), 0), pile, 9.0, .10))
    q += pile
    for s in (-1, 1): q.append(box(.5, .9, 1.5, P('rust1'), P('rust3'), b=.06, skip='').at(s*1.5, 4.95, 8.9))
    sc.add(join(q).at(*BIN)); sc.solid(*BIN, 5.3, 12)
    lid = [lathe([(5.28, .0), (5.34, .10), (5.34, .42), (5.15, .58), (4.2, 1.15), (2.8, 1.62), (1.3, 1.86), (0, 1.92)], 36, [P('rust1'), P('rust2'), P('rust4'), P('rust2'), P('rust2'), P('rust2'), P('rust2')]), disc(5.28, .0, 36, P('teal2'), up=False), lathe([(3.4, -.12), (3.4, 0)], 24, P('teal4')), disc(3.4, -.12, 24, P('teal3'), up=False)]
    lid += [tube([(-1.1, 0, 1.75), (-.95, 0, 2.5), (.95, 0, 2.5), (1.1, 0, 1.75)], .2, 8, P('cream4'), cap=True), lathe([(.55, 1.80), (.55, 2.0), (.3, 2.08)], 10, P('cream3'))]
    lid += [tube([(-2.1, 4.95, .12), (2.1, 4.95, .12)], .2, 8, P('steel'), cap=True)]
    lid += [box(3.2, .16, .30, T('hazard'), P('amber'), b=.03, skip='k').at(0, -5.46, .08)]
    sc.mover('A_BinLid', join(lid).at(BIN[0], BIN[1], 9.90), (BIN[0], BIN[1]+4.95, 10.02), 'turn', (1, 0, 0), -46, 3.4, 'loop', loop='pingpong', hold=1.2)
    orb = []
    for i in range(11):
        a = i*360/11+r.uniform(-9, 9); s = r.uniform(.8, 1.25); orb.append(icon3(['heart', 'mail', 'photo', 'chat', 'star', 'doc', 'music', 'cry', 'bag', 'cam', 'folder'][i], s, .24, fine=True).at(0, 0, 0, r.uniform(-25, 25), r.uniform(-20, 20), r.uniform(-30, 30)).at(0, -r.uniform(6.9, 8.2), 5.9+1.5*math.sin(i*1.9)).at(rz=a))
    sc.mover('A_BinOrbit', join(orb).at(*BIN), (*BIN, 0), 'turn', (0, 0, 1), 360, 48, 'loop', loop='repeat')
    for a in range(0, 360, 90): sc.lamp(BIN[0]+6.4*math.cos(math.radians(a+22)), BIN[1]+6.4*math.sin(math.radians(a+22)), 1.4, '#FFB868', 7)
    for a in range(16): sc.add(box(.34, .10, .16, G('glowO'), b=.03, skip='k').at(0, -5.34, .10).at(rz=a*22.5).at(*BIN))

def belt_line(sc, name, p0, p1, hue, period=6.0, w=1.55):
    p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1-p0); u = (p1-p0)/L; r = rg(name); sc.add(conveyor(p0, p1, w), truss(p0-np.array([0, 0, .36]), p1-np.array([0, 0, .36]), 1.3, 1.0))
    last = -9; hz = np.array([u[0], u[1], 0]); hz /= np.linalg.norm(hz); s = np.array([-hz[1], hz[0], 0])
    for d in np.arange(1.0, L-1, .5):
        c = p0+u*d; t = solid_top(c[0], c[1], .75)
        if t is None or d-last < 7.5: continue
        last = d; q = []
        for e in (-1, 1):
            for f in (-.5, .5): a = c+s*e*.62+hz*f; q.append(box(.16, .16, a[2]-1.4-t+.4, P('teal2'), P('teal5'), b=.02, skip='du').at(a[0], a[1]-.08, t-.4))
        for k in range(int((c[2]-1.4-t)/1.5)):
            z = t+k*1.5; q += [tube([c*[1, 1, 0]+s*.62*g+hz*f+(0, 0, z), c*[1, 1, 0]-s*.62*g+hz*f+(0, 0, z+1.5)], .04, 4, P('teal4'), smooth=False) for f in (-.5, .5) for g in ((1, -1)[k % 2],)]
        q.append(box(1.9, 1.5, .2, P('teal2'), P('teal5'), b=.04, skip='').at(0, -.75).at(rz=math.degrees(math.atan2(s[1], s[0]))).at(c[0], c[1], c[2]-1.52)); sc.add(join(q))
    M = np.eye(4); M[:3, 0] = u; M[:3, 1] = s; M[:3, 2] = np.cross(u, s); q = []
    unit = [bale(r, 1.15, 1.05, .95, hue[0], back=True, prot=0, strap=.8).at(0, -.52), icon3(r.choice(['heart', 'photo', 'chat']), 1.15, .3).at(0, .15, .60, 24), join([folder(r, 1.3, 1.0, .34, r.randrange(24)).at(0, -.5, .36*j, r.uniform(-9, 9)) for j in range(2)])]
    for i in range(int((L-1.2)/period)):                      # 每 period 米重复同一组货，循环一格正好接上
        for k, p in enumerate(unit): MM = M.copy(); MM[:3, 3] = p0+u*(.6+(i+k/3)*period); q.append(p.at(rz=180 if u[0] < 0 else 0).xf(MM))
    sc.mover(name, join(q), p0, 'slide', u, period, 5.2, 'loop', loop='repeat')
    # 尽头的罩子
    e = p1-u*.6; a = math.degrees(math.atan2(hz[1], hz[0])); sc.add(join([box(1.9, .12, 1.84, P('rust2'), P('rust3'), b=.03, skip='').at(0, y, -.34) for y in (-.98, .86)]+[box(.26, 1.9, .16, P('teal2'), P('teal5'), b=.03, skip='').at(xx, -.95, -.30) for xx in (-.6, .6)]+[box(1.95, 2.0, .14, P('rust2'), P('rust3'), b=.04, skip='').at(0, -1.0, 1.48), box(.14, 1.9, 1.5, P('rust1'), P('rust3'), b=.03, skip='').at(.95, -.95), box(.2, 1.7, .5, T('hazard'), P('amber'), b=.03, skip='').at(-1.0, -.85, 1.3)]).at(rz=a).at(*(e-(0, 0, .1))))

def feeder(sc, x, y, z0, z1, yaw, sg):
    """传送带起点的投料塔。"""
    h = z1-z0; q = [box(3.4, 3.2, h, T('corr', .1), P('teal5'), b=.08, skip='d!').at(0, -1.6), box(3.8, 3.6, .3, P('rust2'), P('rust3'), b=.07, skip='').at(0, -1.8, h), box(3.7, 3.5, .5, T('hazard'), P('amber'), b=.05, skip='', bottom=P('teal0')).at(0, -1.75), sign(sg, 2.6, .3).at(0, -1.76, h*.30)]
    q += [box(2.0, .3, 1.6, P('rust1'), P('rust3'), b=.06, skip='k').at(0, -1.78, h-1.75), quad([(-.8, -1.80, h-1.6), (.8, -1.80, h-1.6), (.8, -1.80, h-.35), (-.8, -1.80, h-.35)], P('black')), lathe([(.5, 0), (.62, .5), (.62, .65), (0, 1.0)], 10, P('teal3')).at(.7, .6, h+.3), pipe([(-.8, .5, h+.2), (-.8, .5, h+1.7)], .2, 'pipeR', 8), lathe([(0, 0), (.34, 0), (.34, .1), (0, .35)], 8, P('rust1')).at(-.8, .5, h+1.66)]
    sc.add(at(join(q), x, y, z0, yaw))

def plaza(sc):
    r = rg('plaza'); bin_landmark(sc)
    feeder(sc, -56.8, 19.0, 4.9, 10.9, 90, 's_care'); belt_line(sc, 'A_BeltCargoW', (-55.0, 19.2, 9.35), (-6.1, 27.0, 11.9), [0, 3, 6, 2])
    feeder(sc, 68.0, 24.4, 6.5, 11.2, 270, 'prog1'); belt_line(sc, 'A_BeltCargoE', (66.2, 24.4, 9.6), (6.1, 28.5, 11.9), [1, 5, 2, 0])
    for x, y, yaw, nm, ex in ((-10.6, 22.6, 90, 'arrowO', 'sort2'),): way_sign(sc, x, y, 0, yaw, nm, 2.5, ex)
    sc.add(at(sign('s_feed', 2.6, .3, legs=1.1), 3.9, 21.6, 0, 180)); sc.add(cursor3d(2.6, .4).at(9.0, 38.8, 6.9, -25, 0, 14)); sc.add(box(.24, .24, 6.9, P('teal2'), P('teal5'), b=.03, skip='du').at(8.78, 38.33-.12, 0))
    drop_window(sc, 'A_Drop1', 10.2, 11.3, 5.0, ('heart', 'mail', 'photo'), 4, yaw=20)
    for a in (60, 120, 240, 300): sc.add(join([ring_mark(8.7, 9.0, a-22, a+22)]).at(*BIN, .02))

def drop_window(sc, name, x, y, top, items, n=4, period=3.9, yaw=0, w=4.2, d=3.0, sec=3.0):
    """半空里一扇朝下开的窗口：城里删掉的东西从这儿一件件掉下来。"""
    r = rg(name); z = top+.4+n*period; o = [(-w/2-.3, -d/2-.3), (w/2+.3, -d/2-.3), (w/2+.3, d/2+.95), (-w/2-.3, d/2+.95)]; h = [(-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2)]
    q = [prism(o, 0, .42, P('slate3'), P('blueL'), P('slate4'), holes=[h]), quad([(-w/2, d/2, .40), (w/2, d/2, .40), (w/2, -d/2, .40), (-w/2, -d/2, .40)], P('navy')), box(w+.44, .72, .5, P('blue'), P('blueL'), b=.05, skip='').at(0, d/2+.12, -.06)]
    q += [quad([(a+.16, b, -.075), (a, b, -.075), (a, b+.3, -.075), (a+.16, b+.3, -.075)][::1], P(c)) for a, b, c in ((w/2-.35, d/2+.34, 'coral'), (w/2-.75, d/2+.34, 'white'), (w/2-1.15, d/2+.34, 'white'))]
    q += [box(w, .06, .12, G('glowB'), b=0, skip='').at(0, s*(d/2-.04)-.03, .04) for s in (-1, 1)]+[box(.06, d, .12, G('glowB'), b=0, skip='').at(s*(w/2-.04), -d/2, .04) for s in (-1, 1)]; sc.add(join(q).at(rz=yaw).at(x, y, z))
    col = []
    for c, (nm, px, py) in enumerate(zip(items, (-1.25, .1, 1.3), (.35, -.55, .4))):
        p = (icon3(nm, 1.15, .3, fine=True) if isinstance(nm, str) else nm(r)).at(0, .15, 0, r.uniform(-40, 40), r.uniform(-30, 30), r.uniform(-30, 30)); col += [p.at(px*w/4.2, py, period*(k+c/3+.05)) for k in range(n) if k+c/3 < n-.25]
    M = join(col).at(rz=yaw).at(x, y, top+.4); sc.mover(name, M, (x, y, top+.4), 'slide', (0, 0, -1), period, sec, 'loop', loop='repeat')
    sc.add(heap(r, 9, 2.9, 1.5, .9, (.8, 1.25), [n_ for n_ in items if isinstance(n_, str)]*3+['doc', 'mail', 'folder']).at(0, -.8, -.1).at(rz=yaw).at(x, y, top), bale(r, 1.5, 1.4, 1.2, 0, back=True, prot=1, bot=True).at(0, -.7).at(x+1.2, y+.5, top, 24)); sc.lamp(x, y, z-1.5, '#8FD4FF', 9, 'neon')

def ring_mark(r0, r1, a0, a1, sk=None, n=None):
    n = n or max(2, int(abs(a1-a0)/8)); t = np.radians(np.linspace(a0, a1, n+1)); q = []; sk = sk or P('amber')
    for i in range(n): c0, s0, c1, s1 = math.cos(t[i]), math.sin(t[i]), math.cos(t[i+1]), math.sin(t[i+1]); q.append(quad([(r1*c0, r1*s0, 0), (r1*c1, r1*s1, 0), (r0*c1, r0*s1, 0), (r0*c0, r0*s0, 0)], sk, s0=r1*t[i]))
    return join(q)

# ═════════════════════════ 一区西：分拣转盘、吊车 ═════════════════════════
def yard(sc):
    r = rg('yard'); q = [disc(4.62, .02, 32, P('teal3'), r0=4.3), ring_mark(3.9, 4.25, 0, 360, T('hazard'), 32).at(0, 0, .022), ring_mark(1.2, 1.35, 0, 360, P('amber'), 20).at(0, 0, .022)]
    q += [disc(1.05, .03, 16, P('teal2'))]+[ring_mark(4.36, 4.5, a, a+7, P('steelL'), 1).at(0, 0, .024) for a in range(0, 360, 15)]; sc.add(join(q).at(-32, 20))
    L = 9.1; d = [box(L, .56, .5, T('hazard'), P('amber'), b=.05, skip='').at(0, -.28, .12), box(L-.2, .34, 1.1, T('metal', .3), P('teal5'), b=.04, skip='').at(0, -.17, .62), box(L-.2, .34, .95, T('corr', .1), P('teal5'), b=.04, skip='').at(0, -.17, 3.05), box(L, .52, .26, P('rust2'), P('rust3'), b=.06, skip='').at(0, -.26, 4.0)]
    d += [box(L-.3, .3, 1.3, P('teal1'), b=0, skip='fk').at(0, -.15, 1.74)]+[quad([(-L/2+.15, -.155, 1.76), (L/2-.15, -.155, 1.76), (L/2-.15, -.155, 3.02), (-L/2+.15, -.155, 3.02)], T('belt')).at(rz=k) for k in (0, 180)]
    d += [box(.3, .62, 4.1, P('teal2'), P('teal5'), b=.05, skip='').at(x, -.31, .12) for x in (-L/2+.12, -L/4, L/4, L/2-.12)]+[lathe([(.95, .04), (.95, .4), (.62, .6), (.55, 4.3), (.7, 4.45), (.7, 4.62), (.2, 4.75)], 14, [P('rust1'), P('rust3'), P('rust2'), P('rust3'), P('rust2'), P('rust3')]), lathe([(.24, 4.75), (.24, 5.1), (.05, 5.3)], 8, G('glowO'))]
    d += [tube([(x, -.12, .16), (x, .12, .16)], .16, 8, P('steel'), cap=True) for x in (-L/2+.6, L/2-.6)]
    sc.mover('A_Diverter1', join(d).at(-32, 20, 0, -45), (-32, 20, 0), 'turn', (0, 0, 1), 90, 2.4, 'switch', col=[(-32, 20, -.05, L, .62, 4.25, -45), (-32, 20, -.05, 1.5, 1.5, 4.5, 0)])
    overhead(sc, -37.6, 20, 0, 90, 5.6, 'sort0', 3.4); overhead(sc, -32, 25.4, 0, 180, 5.6, 'sort1', 3.4); overhead(sc, -26.4, 20, 0, 270, 5.6, 'sort2', 3.4)
    # 吊车：爪子里永远夹着一颗心
    x, y, z = -30.0, 40.5, 5.3; q = [box(2.6, 2.2, 1.0, P('teal2'), P('teal5'), b=.08, skip='d').at(0, -1.1), box(2.8, 2.4, .3, T('hazard'), P('amber'), b=.05, skip='').at(0, -1.2, 1.0)]
    q += [box(.2, .2, 9.4, P('rust2'), P('rust4'), b=.03, skip='du').at(a*.72, b*.72-.1, 1.2) for a in (-1, 1) for b in (-1, 1)]
    for k in range(6):
        a, b = 1.3+k*1.55, 2.85+k*1.55; s = 1 if k % 2 else -1; q += [tube([(s*.72, .72*e, a), (-s*.72, .72*e, b)], .05, 4, P('rust3'), smooth=False) for e in (-1, 1)]+[tube([(.72*e, s*.72, a), (.72*e, -s*.72, b)], .05, 4, P('rust3'), smooth=False) for e in (-1, 1)]
    q.append(box(2.0, 2.0, .24, P('teal2'), P('teal5'), b=.04, skip='').at(0, -1.0, 10.53)); sc.add(join(q).at(x, y, z))
    j = [box(2.0, 2.0, .3, P('teal1'), P('teal4'), b=.05, skip='').at(0, -1.0, 0), box(1.9, 1.8, 1.9, P('cream2'), P('cream4'), b=.1, skip='', front=P('skyL')).at(0, -1.2, .3), box(2.1, 2.0, .2, P('rust2'), P('rust3'), b=.05, skip='').at(0, -1.3, 2.2), box(.36, .36, 3.6, P('rust2'), P('rust4'), b=.04, skip='d').at(0, .5, .3)]
    j += [truss((0, -.6, 3.0), (0, -13.6, 3.0), .9, .9, 'rust2', 'rust4', 1.45), truss((0, .6, 3.0), (0, 4.6, 3.0), .9, .9, 'rust2', 'rust4', 1.3), box(1.4, 1.2, 1.5, P('teal2'), P('teal5'), b=.08, skip='').at(0, 3.9, 1.9)]
    j += [tube([(0, .68, 3.9), (0, -13.0, 3.05)], .035, 4, P('cable0')), tube([(0, .68, 3.9), (0, 4.4, 3.05)], .035, 4, P('cable0')), box(.8, .8, .4, P('teal1'), P('teal4'), b=.05, skip='').at(0, -12.9, 1.9)]+[tube([(e*.12, -12.5, 2.0), (e*.12, -12.5, -4.4)], .03, 4, P('cable0')) for e in (-1, 1)]
    j += [lathe([(0, 0), (.42, 0), (.5, .2), (.5, .5), (.2, .6), (0, .6)], 10, P('rust2')).at(0, -12.5, -4.9)]+[tube([(0, -.3, -.02), (0, -1.05, -.45), (0, -1.0, -1.2), (0, -.45, -1.7)], [.12, .13, .11, .05], 6, P('steelL'), cap=True).at(rz=a).at(0, -12.5, -4.7) for a in (20, 140, 260)]+[icon3('heart', 1.5, .5, fine=True).at(0, .25, 0, 15, 0, 8).at(0, -12.5, -5.75)]
    sc.mover('A_Crane', join(j).at(x, y, z+10.75, -12), (x, y, z+10.75), 'turn', (0, 0, 1), 24, 9, 'loop', loop='pingpong')
    # 院子上方实心块的高垛
    for bx, by, lv, hu in ((-59.6, 22.6, 2, 6), (-54.2, 26.8, 1, 5), (-10.6, 11.4, 2, 1), (10.8, 11.6, 2, 4), (-8.9, 13.2, 1, 5), (9.2, 13.4, 1, 0)):
        t = solid_top(bx, by) or 5.0; z = t
        for i in range(lv): h = r.uniform(1.8, 2.2); sc.add(bale(r, r.uniform(2.1, 2.6), r.uniform(1.9, 2.3), h, (hu+i*2) % 8, back=True, prot=1.5).at(0, -1.0).at(bx, by, z, r.uniform(-20, 20))); z += h
        sc.add(heap(r, 4, 1.4, .8, .4, (.6, .95)).at(bx, by-.4, z))

# ═════════════════════════ 一区东：文件夹山谷 ═════════════════════════
def valley(sc):
    r = rg('valley'); q = []
    for i in range(150):                                     # 散落的纸
        e = r.choice([e for e in PL.E if e['zone'] is None and e['kind'] == 'flat' and PL.N[e['a']][0] > 16 and PL.N[e['a']][1] < 38 and PL.N[e['a']][1] > 8]); a, b = PL.N[e['a']], PL.N[e['b']]; t = r.random(); s = r.choice([-1, 1])*r.uniform(1.5, 2.7) if r.random() < .75 else r.uniform(-2, 2); L = math.dist(a, b); n = (-(b[1]-a[1])/L, (b[0]-a[0])/L)
        x, y = a[0]+(b[0]-a[0])*t+n[0]*s, a[1]+(b[1]-a[1])*t+n[1]*s; w = r.uniform(.42, .62); q.append(quad([(-w/2, -w*.65, 0), (w/2, -w*.65, 0), (w/2, w*.65, r.uniform(0, .05)), (-w/2, w*.65, r.uniform(0, .05))], B(f'page{r.randrange(6)}')).at(x, y, .008+(i % 14)*.0016, r.uniform(0, 360)))
    sc.add(join(q))
    # 东南角的大山：三只巨型文件夹斜靠着
    for x, y, w, i, a, tl, z in ((43, 4.4, 8.6, 0, 176, -12, 4.7), (53, 3.4, 9.4, 3, 184, -9, 4.8), (62.4, 4.6, 8.2, 1, 172, -13, 4.7), (48.4, 2.0, 7.6, 2, 180, -6, 6.4)): sc.add(big_folder(i, w, .8).at(0, 0, 0, 0, tl).at(x, y, z, a))
    for k in range(9): sc.add(folder(r, r.uniform(3.4, 4.6), 2.6, r.uniform(.6, 1.0), r.randrange(24)).at(0, -1.3).at(39.5+k*3.3, 5.6+r.uniform(-.3, .3), 4.9+.016*(k % 3), 180+r.uniform(-14, 14)))
    overhead(sc, 21.0, 36.6, 0, 278, 5.6, 'dlg_del', 3.2)
    drop_window(sc, 'A_Drop2', 32.0, 1.3, 5.0, ('doc', 'folder', 'book'), 4, yaw=180, w=3.6, d=2.4)
    for x, y, yaw, nm in ((62.6, 33.4, 270, 'arrow'), (29.4, 24.8, 90, 'arrowO'), (62.6, 17.0, 270, 'arrow')): way_sign(sc, x, y, 0, yaw, nm)

# ═════════════════════════ 闸门 ═════════════════════════
def gates(sc):
    def g(name, x, y, z, yaw, w, h, shut, mine, front, back, sec=1.6, sw=None):
        """yaw 朝关着时看见它的那一侧。"""
        gate(sc, name, x, y, z, yaw, w, h, gate_solid(w, h, shut, .2, mine), sec); portal(sc, x, y, z, yaw, w, front, back, sw=sw)
    g('A_GateYard', -48.5, 24.15, 0, 180, 5.6, 4.4, 's_other', 's_care', 's_short', 'sort1')
    g('A_GateValley', 13.2, 20.0, 0, 270, 5.6, 4.4, 's_other', 's_open', 's_short', 's_next')
    g('A_GateZone2', 0, 41.3, 0, 180, 6.4, 5.2, 's_next', 's_back', 'zone2', 'zone1', 2.0, 5.8)
    g('A_GateS3', 0, 88.0, 0, 180, 5.6, 4.6, 's_other', 's_open', 'zone3', 'zone2')
    g('A_GateTree', -28.0, 115.5, 0, 90, 5.6, 4.4, 's_other', 's_open', 's_short', 'dlg_undo')
    overhead(sc, 65, 94.6, 4, 180, 5.6, 'zone3', 4.8, z0=3.6); overhead(sc, 17.4, 92, 0, 270, 5.6, 'zone3', 4.4); overhead(sc, -17.0, 92, 0, 90, 5.6, 'zone3', 4.4)

# ═════════════════════════ 桥 ═════════════════════════
GAP0, GAP1 = 55.14, 64.86
def bridge_part(x, z, style, w=5.0):
    r = rg('bridge', x); L = GAP1-GAP0; q = [deck(L, w, style, r)]; c, e = ('teal2', 'teal5') if style == 'fixed' else ('grn1', 'grn3'); dz = z-BED+.4
    for y in (L*.28, L*.72):
        for s in (-1, 1): q.append(box(.34, .34, dz-.6, P(c), P(e), b=.05, skip='du').at(s*(w/2-.4), y-.17, -dz))
        if dz > 4: q += [tube([(-w/2+.4, y, a), (w/2-.4, y, b)], .06, 4, P(e), smooth=False) for a, b in ((-dz+1.6, -.9), (-.9, -dz+1.6))]
    return join(q).at(x, GAP0, z)
def bridges(sc):
    sc.add(bridge_part(32.6, 4, 'fixed'))
    for nm, x, z, bars, dl in (('A_Bridge1', -57, -4, ('A_Bar1S', 'A_Bar1N'), 'dlg_404'), ('A_BridgeAxis', 0, 0, ('A_BarAxisS', 'A_BarAxisN'), 'dlg_404'), ('A_Bridge2', 41, 4, ('A_Bar2S', 'A_Bar2N'), 'dlg_link')):
        t = z-WATER+1.45                                      # 连栏杆一起没进数据泥里
        L = GAP1-GAP0; cy = (GAP0+GAP1)/2; sc.mover(nm, bridge_part(x, z, 'restored').at(0, 0, -t), (x, cy, z-t), 'slide', (0, 0, 1), t, 2.8, 'switch', ao=1,
            col=[(x, cy, z-t-.5, 5.0, 10.9, .5, 0), (x-2.6, cy, z-t-.5, .2, 10.7, 4.5, 0), (x+2.6, cy, z-t-.5, .2, 10.7, 4.5, 0)])
        for b, y in zip(bars, (54.55, 65.45)): sc.mover(b, popup(5.0, dl).at(x, y, z), (x, y, z), 'slide', (0, 0, -1), 4.2, 1.0, 'switch', col=[(x, y, z-.05, 5.2, .4, 4.2, 0)])
        for s in (-1, 1):                                     # 导索：挂着一串虚线框
            a, b = (x+s*2.95, 54.5, z-.22), (x+s*2.95, 65.5, z-.22); p = sag(a, b, .35, 9); sc.add(tube(p, .035, 5, P('steelL'))); sc.add(join([box(.10, .55, .16, P('grn3'), P('grn4'), b=.02, skip='').at(p[k][0], p[k][1]-.28, p[k][2]-.1) for k in range(1, 8)]))
        for y, yaw in ((52.6, 0), (67.4, 180)): ground(sc, 'dash', x, y, z, 4.6, 3.0, yaw)
    # 东梯：从地面升起
    q = [steps(5.4, 7.6, 4.0, 'grn4', 'grn2', 'grn1')]
    for s in (-1, 1): q += [slab_yz([(0, -.3), (7.6, 3.7), (7.6, 4.3), (0, .3)], *sorted((s*2.70, s*2.94)), [P('grn1'), P('grn1'), P('grn3'), P('grn1')], P('grn1')), slope_rail(7.6, 4.0, s*2.82, 'grn2', 'grn4', 'grn3', .3)]
    F = frame((11.4, 84, 0), (0, -1, 0), (1, 0, 0)); sc.mover('A_StairEast', join(q).xf(F).at(0, 0, -5.2), (11.4, 84, -5.2), 'slide', (0, 0, 1), 5.2, 2.6, 'switch', ao=1, col=[('ramp', 11.4, 84, -5.2, 7.62, 5.6, 4.0)])
    sc.mover('A_BarStair', popup(5.6, 'dlg_undo').at(rz=90).at(10.9, 84, 0), (10.9, 84, 0), 'slide', (0, 0, -1), 4.2, 1.0, 'switch', col=[(10.9, 84, -.05, .4, 5.7, 4.2, 0)])
    ground(sc, 'dash', 15.2, 84, 0, 5.0, 6.8, 90); sc.add(join([box(5.9, .3, .34, T('hazard'), P('amber'), b=.04, skip='k').at(0, -.16, 3.60), *[box(.3, .3, 3.9, P('teal2'), P('teal5'), b=.05, skip='dk').at(s*3.10, -.16) for s in (-1, 1)]]).at(rz=-90).at(18.98, 84)); sc.add(at(sign('s_redir', 3.4, .4, light=False), 18.9, 84, 1.6, 270))

# ═════════════════════════ 二区：404、管线、断链 ═════════════════════════
def big_chain(sc, a, b, drop, broken=True, L=1.9, W=1.15, r=.16, col='steel'): sc.add(chain(a, b, drop, L, W, r, P(col), 6, broken, 4))
def pylon(sc, x, y, z0, h, sg=None, yaw=0):
    q = [box(1.1, 1.1, .5, P('teal1'), P('teal4'), b=.06, skip='d').at(0, -.55)]+[box(.2, .2, h, P('teal2'), P('teal5'), b=.03, skip='d').at(a*.4, b*.4-.1) for a in (-1, 1) for b in (-1, 1)]
    for k in range(int((h-.6)/1.5)): s = 1 if k % 2 else -1; q += [tube([(s*.4, .4*e, .5+k*1.5), (-s*.4, .4*e, 2.0+k*1.5)], .035, 4, P('teal4'), smooth=False) for e in (-1, 1)]
    q += [box(1.3, 1.3, .3, P('rust2'), P('rust3'), b=.06, skip='').at(0, -.65, h), tube([(0, -.5, h+.55), (0, .5, h+.55)], .4, 10, P('steel'), cap=True, capskin=P('steelL')), box(.2, .14, 1.0, P('teal1'), b=0, skip='').at(-.0, -.62, h+.1), box(.2, .14, 1.0, P('teal1'), b=0, skip='').at(0, .48, h+.1)]
    if sg: q.append(sign(sg, 2.6, .4, light=False).at(0, -.62, h-2.6))
    sc.add(at(join(q), x, y, z0, yaw))
def sewer(sc):
    r = rg('sewer'); Y, Z, R_ = 60.0, 11.4, 2.4
    for s in (-1, 1):                                        # 主管：两截断口夹着一只 404 气泡
        sc.add(pipe(elbow([(s*3.45, Y, Z), (s*14.0, Y, Z), (s*14.0, Y, -5.9)], 3.4, 6), R_, 'pipeR', 16, 4.6, False, 'rust1'))
        sc.add(join([tube([(0, 0, 0), (0, 0, .5)], [2.72, 2.72], 16, P('rust2'), smooth=False), tube([(0, 0, .5), (0, 0, .5001)], [2.72, 2.2], 16, P('rust4'), smooth=False), tube([(0, 0, .5), (0, 0, -2.4)], [2.2, 2.2], 16, P('teal1')), disc(2.2, -2.3, 16, P('black'))]).at(0, 0, 0, 0, 0, -90 if s > 0 else 90).at(s*3.45, Y, Z))
        for k in range(5): a = 40+k*72; sc.add(plate([(-.5, -.1), (.5, -.1), (.2, .9), (-.05, .5), (-.25, 1.0)], .10, P('rust1'), P('rust4'), P('rust1')).at(0, 0, 0, 0, 0, 0).at(0, 0, 2.3).at(ry=a).at(rz=90).at(s*3.2, Y, Z))
        for y0 in (55.6, 64.4): sc.add(box(.5, .5, 11.4+5.9-2.3, P('teal2'), P('teal5'), b=.06, skip='du').at(s*8.6, y0-.25, BED)); 
        sc.add(box(.7, 9.4, .6, P('teal2'), P('teal5'), b=.07, skip='').at(s*8.6, 55.3, 8.45)); sc.add(box(1.0, 2.2, .5, P('rust2'), P('rust3'), b=.07, skip='').at(s*8.6, 58.9, 8.9))
    n = 18; sph = lathe([(4.2*math.sin(math.pi*k/11), 4.2-4.2*math.cos(math.pi*k/11)) for k in range(12)], n, BUB()).at(0, 0, -4.2)
    bub = [sph, plate([(-2.75, -2.75), (2.75, -2.75), (2.75, 1.75), (1.75, 2.75), (-2.75, 2.75)], .34, P('cream4'), P('skyL'), P('cream4')).at(0, .17), plate([(1.75, 2.75), (1.75, 1.75), (2.75, 1.75)][::-1], .42, P('slate3'), P('slate2'), P('slate3')).at(0, .21)]
    num = text3d('404', 6.4, .34, P('coral'), P('wine'), 3); t = text3d('页面不存在', 1.35, .12, P('slate0'), P('slate0'), 1)   # 一整张丢了的网页，正反两面都写着字
    for a in (0, 180): bub += [p.at(rz=a) for p in (num.at(0, -.17, -1.15), t.at(0, -.17, -2.35), box(4.6, .05, .16, P('slate3'), b=0, skip='k').at(0, -.21, 1.62), *[box(.30, .05, .30, P(c), b=0, skip='k').at(-2.3+.45*k, -.21, 2.05) for k, c in enumerate(('coral', 'yellow', 'grn2'))])]
    for a, l in ((118, 34), (160, 12)):                        # 高光
        t_ = np.radians(np.linspace(a-l/2, a+l/2, 6)); c = np.stack([4.23*np.cos(t_)*.94, np.full(6, -4.23*.34), 4.23*np.sin(t_)*.94], 1); bub.append(tube(c, .10, 5, G('glowW'), cap=True))
    sc.mover('A_Bubble404', join(bub).at(0, Y, Z), (0, Y, Z), 'slide', (0, 0, 1), .35, 3.2, 'loop', loop='pingpong'); sc.lamp(0, Y, Z-3.4, '#C9B4FF', 14, 'neon')
    # 断掉的大锁链：两岸塔架上各剩半截
    for x, top, sg in ((-20.2, 8.6, 'dlg_link'), (-51.0, 8.2, 'url2')):
        for y, e in ((48.45, 1), (72.0, -1)): pylon(sc, x, y, .9, top-.9, sg, 180 if e > 0 else 0)
        big_chain(sc, (x, 48.6, top+.6), (x+.3, 57.2, -2.2), .8); big_chain(sc, (x, 71.85, top+.6), (x-.3, 63.4, -1.0), .8)
    big_chain(sc, (46.5, 48.6, 13.2), (46.2, 57.6, 5.4), .7); big_chain(sc, (46.5, 71.8, 13.2), (46.8, 63.2, 6.2), .7)
    for y, yw in ((48.6, 180), (71.6, 0)): pylon(sc, 46.5, y, 8.9, 3.8, None, yw)
    # 跨河的架空管
    def over(x, z, R1, kind, ys, y0, y1):
        a, b = solid_top(x, y0), solid_top(x, y1); assert a and b, (x, y0, a, y1, b)
        sc.add(pipe(elbow([(x, y0, a-.2), (x, y0, z), (x, y1, z), (x, y1, b-.2)], 1.2, 4), R1, kind, 12, 6.5, False)); sc.add(*[tube([(x, y, t-.05), (x, y, t+.25)], R1*1.3, 12, P('rust1'), cap=True, smooth=False, capskin=P('rust3')) for y, t in ((y0, a), (y1, b))])
        for y in ys:
            t = solid_top(x, y)
            if t and z-R1-t > .3: sc.add(join([box(.24, .24, z-R1-t+.3, P('teal2'), P('teal5'), b=.03, skip='du').at(e*(R1+.12), -.12) for e in (-1, 1)]+[box(2*R1+.7, .36, .22, P('teal2'), P('teal5'), b=.04, skip='').at(0, -.18, z-R1-t-.2)]).at(x, y, t-.1))
    over(-34.5, 9.8, .72, 'pipeT', (48.5, 72.0, 80.0), 40.6, 90.2); over(22.4, 13.6, .85, 'pipeR', (48.5, 72.0, 80.0), 41.3, 87.65); over(52.8, 13.0, .6, 'pipeC', (48.5, 72.6), 41.2, 86.0)
    # 墙顶的管子
    for a, b, R1, k in (((-61.5, 72.0, 1.5), (-10.4, 72.0, 1.5), .5, 'pipeR'), ((-61, 48.5, 1.32), (-12, 48.5, 1.32), .34, 'pipeT'), ((-44.5, 79.9, 5.4), (-14.5, 79.9, 5.4), .4, 'pipeC'), ((16, 79.9, 9.4), (44.5, 79.9, 9.4), .42, 'pipeR'), ((20.5, 72.0, 9.5), (51.5, 72.0, 9.5), .5, 'pipeT'), ((20.5, 48.5, 9.3), (53.9, 48.5, 9.3), .32, 'pipeC'), ((-66, 40.4, 5.9), (-36, 40.4, 5.9), .46, 'pipeT')): sc.add(pipe([a, b], R1, k, 10, 5.0, True)); L = b[0]-a[0]; sc.add(join([box(.5, R1*2.3, .3+R1*.4, P('teal2'), P('teal5'), b=.05, skip='d').at(a[0]+L*(i+.5)/6, a[1]-R1*1.15, a[2]-R1-.1) for i in range(6)]))
    for x, y, z, h in ((-11.2, 51.6, 1.0, 5.2), (11.6, 50.4, 5.0, 5.4), (11.2, 70.4, 5.0, 5.0), (-11.0, 73.6, 1.0, 5.6)):    # 桥头两侧的泵塔
        t = solid_top(x, y) or z; sc.add(join([lathe([(1.15, 0), (1.15, .3), (.95, .4), (.95, h-.6), (.6, h-.1), (0, h)], 14, [T('hazard'), P('amber'), T('corr'), P('teal4'), P('teal5')]), *[lathe([(.95, zz), (1.03, zz+.05), (1.03, zz+.2), (.95, zz+.25)], 14, P('rust2')) for zz in (1.3, h-1.4)], wheel(.5).at(0, -1.15, 2.0), box(.6, .2, .8, P('cream2'), P('cream4'), b=.04, skip='').at(0, -1.12, 2.9)]).at(x, y, t-.1, r.uniform(-30, 30)))
    cross_pipes(sc)
    for i in range(16): x = r.uniform(-64, 64); y = r.choice([43.4, 53.4, 66.4, 69.6, 82.6, 85.6]); t = solid_top(x, y); ground(sc, 'stain', x, y, plan_y(x, y), r.uniform(1.6, 2.8), r.uniform(1.4, 2.2), r.uniform(0, 360)) if t is None and plan_y(x, y) is not None else None

def cross_pipes(sc):
    """横跨二区走道的架空支管：两头插进墙顶，净高 7.2 米以上。"""
    r = rg('cross'); k = 0
    for e in PL.E:
        a, b = np.array(PL.N[e['a']], float), np.array(PL.N[e['b']], float); L = math.dist(a[:2], b[:2])
        if e['kind'] != 'flat' or e['gate'] or L < 7.4 or not 43 < (a[1]+b[1])/2 < 87: continue
        u = (b-a)[:2]/L; n = np.array([-u[1], u[0]]); k += 1; R1 = r.choice([.2, .28, .36]); c = a[:2]+(b-a)[:2]*r.uniform(.35, .65); D_ = e['w']/2+.32+.6; ends = [(c+n*s*D_, solid_top(*(c+n*s*D_), .3)) for s in (-1, 1)]
        if k % 3 == 1 or any(t is None or t < a[2]+4 for _, t in ends) or min(abs(c[0]+34.5), abs(c[0]-22.4), abs(c[0]-52.8)) < 2.2: continue
        z = a[2]+7.25+R1; (p, t0), (q, t1) = ends; kind = ['pipeR', 'pipeC', 'pipeT'][k % 3]; sc.add(pipe(elbow([(*p, t0-.1), (*p, z), (*q, z), (*q, t1-.1)], .7, 3), R1, kind, 9, 3.1, False))
        for w_, t in ends: sc.add(tube([(*w_, t-.04), (*w_, t+.2)], R1*1.5, 9, P('rust1'), cap=True, smooth=False, capskin=P('rust3')))
        if r.random() < .6: m = p+(q-p)*r.choice([.12, .88]); sc.add(short_chain(r, 4, .62).at(m[0], m[1], z-R1, r.uniform(0, 90)))

_P0 = None
def plan_y(x, y):
    """走道高度（平地才返回）。"""
    global _P0
    if _P0 is None: _P0 = patches(0)
    c = [p for p in _P0 if inside(p['poly'], x, y)]
    if not c: return None
    p = min(c, key=lambda p: (p['pr'], p['y'])); return p['y'] if p['kind'] == 'flat' else None

# ═════════════════════════ 三区：显像管塔、软盘路、手机墙、主机总闸 ═════════════════════════
def crt_tower(sc):
    r = rg('tower'); cx, cy = 28.75, 109.5; q = [lathe([(3.25, 0), (3.25, .22), (3.05, .3)], 16, [T('hazard'), P('amber')], smooth=False), disc(3.05, .3, 16, P('teal3')), lathe([(1.5, .3), (1.3, 9.6)], 10, P('teal0'))]; z = .3
    for i, (w, R_) in enumerate(((2.05, 2.95), (1.95, 2.78), (1.8, 2.58), (1.7, 2.40), (1.55, 2.20), (1.45, 2.05))):
        n = int(2*math.pi*(R_-.15)/w); off = r.uniform(0, 40)
        for k in range(n): q.append(crt(w*r.uniform(.95, 1.0), r.choice(CRTS), r.randrange(8), r.random(), deep=True, side=r.random() < .5, on=r.random() > .08).at(0, -R_, z, r.uniform(-5, 5)).at(rz=off+k*360/n))
        z += .82*w*.955
    for a in (0, 122, 238): q.append(crt(3.1, {0: 'crt_smile', 122: 'crt_nosig', 238: 'crt_test'}[a], {0: 0, 122: 3, 238: 2}[a], .1, ant=False).at(0, -2.0, z-.05).at(rz=a))
    z += 2.5; q += [lathe([(1.5, 0), (1.1, .5), (.3, .7), (0, .7)], 10, P('teal2')).at(0, 0, z-.05), pipe([(0, 0, z+.5), (0, 0, z+4.4)], .10, 'pipeC', 6)]
    for h, w in ((1.5, 2.6), (2.3, 2.0), (3.1, 1.4), (3.8, .9)): q.append(tube([(-w/2, 0, z+h), (w/2, 0, z+h)], .045, 5, P('steelL'), cap=True).at(rz=25))
    q.append(lathe([(0, 0), (.16, 0), (.16, .22), (.02, .4)], 7, G('glowR')).at(0, 0, z+4.36))
    for k in range(9): a = k*40+10; q.append(cable([(1.2*math.cos(math.radians(a)), 1.2*math.sin(math.radians(a)), 9), (3.1*math.cos(math.radians(a)), 3.1*math.sin(math.radians(a)), 7.2), (3.2*math.cos(math.radians(a+14)), 3.2*math.sin(math.radians(a+14)), 3), (3.3*math.cos(math.radians(a+8)), 3.3*math.sin(math.radians(a+8)), .35)], .06, r.choice(['cable0', 'cable1', 'grn1', 'rust1']), 5, 9))
    sc.add(join(q).at(cx, cy)); sc.solid(cx, cy, 3.3, 9); sc.lamp(cx, cy-4.2, 2.6, '#9CC8EE', 9, 'neon'); sc.lamp(cx+4.0, cy+1, 2.6, '#8CFFC0', 9, 'neon'); sc.lamp(cx-3.6, cy+2.4, 2.6, '#FFB868', 8, 'neon')
    for i in range(10): a = r.uniform(0, 6.28); d = r.uniform(3.8, 4.4); sc.add(crt(r.uniform(.8, 1.1), r.choice(CRTS), r.randrange(8), r.random()).at(0, -.4, 0, r.uniform(0, 360)).at(cx+d*math.cos(a), cy+d*math.sin(a), 0)) if abs(math.sin(a)) > .75 else None

def tape_road(sc):
    """磁带和软盘铺的路。"""
    r = rg('road'); q = []
    def lay(x0, y0, x1, y1, z=0.0):
        nx, ny = max(1, int((x1-x0)/1.42)), max(1, int((y1-y0)/1.42)); sx, sy = (x1-x0)/nx, (y1-y0)/ny; used = set()
        for i in range(nx):
            for j in range(ny):
                if (i, j) in used: continue
                hor = i+1 < nx and (i+1, j) not in used and r.random() < .38
                if hor: used.add((i+1, j)); w, h, cx, cy, nm = 2*sx-.09, sy-.09, x0+(i+1)*sx, y0+(j+.5)*sy, f'tape{r.randrange(5)}'
                else: w, h, cx, cy, nm = sx-.09, sy-.09, x0+(i+.5)*sx, y0+(j+.5)*sy, f'flop{r.randrange(6)}'
                a = 0 if hor else r.choice([0, 90, 180, 270]); w2, h2 = (h, w) if a in (90, 270) else (w, h); q.append(slab(w2, h2, .05+r.uniform(0, .012), J(nm), P('slate1'), .035).at(cx, cy, z, a+r.uniform(-1.2, 1.2)+(180 if hor and r.random() < .5 else 0)))
    lay(-67.7, 95.0, -62.2, 130.0); lay(-62.0, 89.3, -44.5, 94.6); lay(-44.2, 95.2, -38.8, 101.6)
    sc.add(join(q))

def phones(sc):
    r = rg('phones'); L = 39.2; sc.add(phone_wall(r, L, 7.4).xf(frame((-63.6, 135.8, 0), (1, 0, 0), (0, 1, 0))))
    for x in np.arange(-60, -26, 6.8): sc.lamp(x, 134.6, 2.4, '#FF9ECF', 8, 'neon')
    overhead(sc, -44.5, 133, 0, 90, 5.6, 'dlg_hang', 3.0)

def press(sc, name, x, y, yaw, w=5.6):
    """压板节奏门：板停在头顶上方，不会夹人。"""
    q = []
    for s in (-1, 1): q += [box(.9, 1.6, 10.6, T('metal', .2+.3*s), P('teal5'), b=.08, skip='d').at(s*(w/2+.5), -.8), box(1.05, 1.8, .8, T('hazard'), P('amber'), b=.05, skip='d').at(s*(w/2+.5), -.9), box(.16, .3, 9.7, P('steelL'), P('white'), b=0, skip='d').at(s*(w/2+.02), -.15, .8), *[lamp_cage('glowR' if zz > 5 else 'glowO').at(s*(w/2+.5), e*.96, zz, 0 if e < 0 else 180) for e in (-1, 1) for zz in (2.6, 6.4)]]
    q += [box(w+2.2, 2.0, 1.2, T('metal', .4), P('teal5'), b=.1, skip='').at(0, -1.0, 10.5), box(w+2.4, 2.2, .24, P('rust2'), P('rust3'), b=.05, skip='').at(0, -1.1, 11.7), sign('s_press', 3.2, .3).at(0, -1.06, 10.55), sign('s_press', 3.2, .5).at(0, -1.06, 10.55).at(rz=180), lathe([(.62, 0), (.62, 1.5), (.4, 1.7)], 12, P('steel')).at(0, 0, 11.9)]
    sc.add(at(join(q), x, y, 0, yaw)); z = 7.1
    p = [box(w-.1, 2.3, .9, T('metal', .1), P('teal5'), b=.06, skip='').at(0, -1.15, z), box(w-.06, 2.34, .5, T('hazard'), P('amber'), b=.04, skip='').at(0, -1.17, z-.35), box(w*.7, 1.5, .5, P('teal1'), P('teal4'), b=.08, skip='').at(0, -.75, z+.85)]+[tube([(e*1.5, 0, z+1.2), (e*1.5, 0, z+6.9)], .2, 8, P('steelL'), cap=True) for e in (-1, 1)]
    p += [join([box(3.5, .1, .78, P('cream3'), P('white'), b=.03, skip='k').at(0, -1.23, z+.16), quad([(-1.0, -1.245, z+.18), (1.0, -1.245, z+.18), (1.0, -1.245, z+.92), (-1.0, -1.245, z+.92)], D('stamp'))]).at(rz=k) for k in (0, 180)]
    sc.mover(name, at(join(p), x, y, 0, yaw), (x, y, z), 'slide', (0, 0, -1), 4.2, 1.5, 'loop', loop='pingpong', hold=.8)

def cables_z3(sc):
    r = rg('cables'); tops = [(61.2, 112), (61.2, 126), (53.0, 106), (53.0, 119), (45.0, 104.5), (45.0, 120), (37.2, 108), (37.2, 122.5), (29.5, 124.0), (-28.0, 104.0), (-28.0, 124.5), (-58.0, 118.5), (-58.0, 103.0), (-47.5, 98.5), (-33, 98.0), (-50, 129.6), (-19.6, 100), (19.6, 100)]; pt = {}
    for i, (x, y) in enumerate(tops):
        t = solid_top(x, y) or 5.2; t = min(t, 5.4) if t < 9 else t; h = r.uniform(9.4, 10.6)
        if t > 8: h = t+3.2
        a = r.choice([0, 90]) if x > 30 else 45; q = [box(.24, .24, h-t+.3, P('rust1'), P('rust3'), b=.03, skip='d').at(0, -.12, -.3), box(2.5, .14, .16, P('rust2'), P('rust3'), b=.03, skip='').at(0, -.07, h-t-.6), box(1.7, .14, .16, P('rust2'), P('rust3'), b=.03, skip='').at(0, -.07, h-t-1.4)]+[lathe([(.05, 0), (.09, .04), (.05, .1), (.09, .15), (.03, .22)], 6, P('cream4')).at(e, 0, h-t-.44) for e in (-1.1, -.55, .55, 1.1)]+[box(.5, .4, .7, P('teal2'), P('teal5'), b=.05, skip='').at(0, -.5, h-t-2.6), lamp_cage('glowG').at(0, -.12, h-t-3.6)]
        sc.add(join(q).at(x, y, t, a)); pt[i] = (x, y, h-.3, a)
    def wire(i, j, n=3):
        a, b = pt[i], pt[j]
        for k in range(n):
            e = (-1.1, 0, 1.1)[k]; ea = np.array([math.cos(math.radians(a[3])), math.sin(math.radians(a[3]))])*e; eb = np.array([math.cos(math.radians(b[3])), math.sin(math.radians(b[3]))])*e; p, q_ = (a[0]+ea[0], a[1]+ea[1], a[2]-.12), (b[0]+eb[0], b[1]+eb[1], b[2]-.12); d = math.dist(p, q_); lim = max(.25, min(p[2], q_[2])-7.3); sc.add(tube(sag(p, q_, min(d*.045, lim), 7), .03+.012*k, 4, P(['cable0', 'cable1', 'rust1'][k])))
    for i, j in ((0, 1), (0, 2), (2, 3), (2, 4), (1, 3), (4, 5), (3, 5), (4, 6), (5, 7), (6, 7), (7, 8), (9, 10), (9, 14), (13, 14), (12, 13), (11, 12), (11, 15), (10, 15)): wire(i, j)
    for x, y in ((57, 105), (49, 128), (41, 116), (65, 121)): sc.lamp(x, y, 4.2, '#FFB868', 10)

def main_power(sc):
    """主机总闸：一整面还亮着的大型机。"""
    q = [box(7.0, .9, 6.2, P('cream2'), P('cream4'), b=.12, skip='dk').at(0, .1), box(7.4, 1.2, .5, P('rust2'), P('rust3'), b=.08, skip='dk'), box(7.4, 1.2, .4, P('rust2'), P('rust3'), b=.08, skip='k').at(0, 0, 6.2), sign('s_power', 2.8, .1).at(0, .06, 6.56)]
    for s in (-1, 1): q += [tube([(s*2.2, .16, 4.3), (s*2.2, .02, 4.3)], [1.28, 1.24], 18, P('teal2'), cap=True, smooth=False, capskin=P('teal1')), tube([(s*.72, .02, 3.05), (s*.72, -.05, 3.05)], .16, 8, P('steelL'), cap=True)]
    q += [quad([(-3.2, .085, .75), (-.1, .085, .75), (-.1, .085, 2.55), (-3.2, .085, 2.55)], T('rack')), quad([(.1, .085, .75), (3.2, .085, .75), (3.2, .085, 2.55), (.1, .085, 2.55)], S('crt_wave')), box(1.7, .1, 2.0, P('teal1'), P('teal4'), b=.04, skip='k').at(0, .04, 3.4), quad([(-.72, .03, 3.55), (.72, .03, 3.55), (.72, .03, 5.2), (-.72, .03, 5.2)], S('crt_term'))]+[box(.32, .06, .16, G(c), b=.02, skip='k').at(-1.2+.48*i, .06, 2.75) for i, c in enumerate(('glowG', 'glowG', 'glowO', 'glowG', 'glowR', 'glowG'))]
    M = frame((21.6, 131, 0), (0, 1, 0), (-1, 0, 0)); sc.add(join(q).xf(M))
    for i, s in enumerate((-1, 1)):
        o = (np.append(M[:3, :3]@np.array([s*2.2, .0, 4.3]), 1)[:3]+M[:3, 3]); sc.mover(f'A_Reel{i+1}', reel(1.1, .10).at(s*2.2, .02, 4.3).xf(M), o, 'turn', (1, 0, 0), 360, 3.6, 'loop', loop='repeat')
    sc.lamp(23.4, 131, 3.4, '#8CFFC0', 9, 'neon')

def graves(sc):
    crt_tower(sc); tape_road(sc); phones(sc); cables_z3(sc); main_power(sc); press(sc, 'A_Press1', -24, 106.2, 0); press(sc, 'A_Press2', -24, 109.8, 0); press(sc, 'A_Press3', 57, 116.5, 0)
    drop_window(sc, 'A_Drop3', -57.4, 121.4, 5.2, ('cam', 'music', 'pad'), 4, yaw=90); r = rg('graves')
    for x, y, lv in ((-57.2, 100.4, 3), (-50.0, 101.0, 2), (-54.0, 98.6, 2), (-34.0, 98.4, 2), (44, 92.2, 2), (36, 92.6, 3), (50.6, 92.0, 2), (-58.8, 125.6, 2), (-55.6, 127.6, 3), (28.6, 124.0, 1)):   # 实心块上的机柜塔
        t = solid_top(x, y) or 5.2; z = t-.05; a = r.uniform(-12, 12)
        for k in range(lv): w = r.uniform(2.0, 2.6)-.2*k; h = r.uniform(1.9, 2.4); sc.add(join([box(w, w*.9, h, P(r.choice(['teal2', 'cream2', 'rust2', 'slate2'])), P('teal5'), b=.06, skip='' if k else 'd', front=J(f"mf{r.choice('rpd')}_{r.choice('tco')}")).at(0, -w*.45), box(w*.8, .05, h*.8, P('teal1'), b=0, skip='f').at(0, w*.45, h*.1)]).at(x, y, z, a+r.uniform(-10, 10)+r.choice([0, 180, 90]))); z += h
        sc.add(crt(1.5, r.choice(CRTS), r.randrange(8), r.random(), ant=True).at(0, -.6).at(x, y, z, r.uniform(0, 360)))

def tree(sc):
    """数据线缠成的树：一片都不通电的叶子，和一张还在笑的脸。"""
    r = rg('tree'); X, Y = -41.5, 115.5; q = []; pal = ['cable0', 'cable1', 'teal2', 'cable0', 'grn1', 'rust1', 'cable1', 'teal3', 'coral', 'cable0', 'grn2', 'sky', 'cable1', 'rust2', 'teal2', 'violet', 'cable0', 'amber']; ends = []; limbs = []
    pol = lambda R_, a, z: (R_*math.cos(math.radians(a)), R_*math.sin(math.radians(a)), z)
    q.append(lathe([(2.3, 0), (1.75, 1.2), (1.35, 3.6), (1.05, 6.4), (1.2, 8.6), (.5, 10.4)], 12, P('cable0')))
    for i in range(20):
        a = i*18+r.uniform(-5, 5); tw = 95 if i % 2 else -80; rr = r.uniform(.26, .42); R3 = r.uniform(5.2, 7.4); zt = r.uniform(9.4, 11.8); k = 1.0 if i % 2 else 1.12
        pts = [pol(r.uniform(4.4, 5.6), a-14, .06), pol(3.5, a-5, .22), pol(2.5*k, a, 1.0), pol(1.9*k, a+tw*.25, 2.9), pol(1.5*k, a+tw*.6, 5.4), pol(1.45*k, a+tw*.95, 7.6), pol(2.6, a+tw*1.1, 9.5), pol(R3*.68, a+tw*1.16, zt), pol(R3, a+tw*1.2, zt-.5), pol(R3+.9, a+tw*1.22, zt-2.4)]
        p = spline(pts, 24); s = np.linspace(0, 1, 24); rad = rr*np.interp(s, [0, .08, .2, .55, .75, 1], [.35, .6, 1, .95, .62, .22]); q.append(tube(p, rad, 7, P(pal[i % len(pal)]), cap=True)); ends.append((p[-1], p[19], p[16], a+tw*1.2)); limbs.append(p)
    for i in range(7):                                       # 腰上扎的束带
        z = 1.7+i*1.15; R_ = np.interp(z, [1.0, 2.9, 5.4, 7.6, 9.5], [2.95, 2.3, 1.95, 1.9, 2.9]); q.append(tube([pol(R_, b, z+.25*math.sin(math.radians(b*2+i*50))) for b in range(0, 360, 24)], .085, 5, P(['cream4', 'grn3', 'rust3'][i % 3]), closed=True))
    N = 74                                                   # 树冠：一盘盘扎好的线，顺着冠面摊开
    for i in range(N):
        t = (i+.5)/N; up = -.42+1.38*t; az = math.radians(i*137.508+r.uniform(-9, 9)); cu = math.sqrt(max(0, 1-min(1, up)**2)); k = r.uniform(.86, 1.05); c = np.array([6.6*cu*math.cos(az), 6.6*cu*math.sin(az), 3.4*up])*k; nn = c/np.array([6.6**2, 6.6**2, 3.4**2]); nn /= np.linalg.norm(nn)
        nn = nn+np.array([r.uniform(-.35, .35) for _ in range(3)]); nn /= np.linalg.norm(nn); x = np.cross((0, 0, 1.), nn) if abs(nn[2]) < .95 else np.cross((1., 0, 0), nn); x /= np.linalg.norm(x); M = np.eye(4); M[:3, 0] = x; M[:3, 1] = np.cross(nn, x); M[:3, 2] = nn; M[:3, 3] = c+[0, 0, 10.7]
        col = r.choice(['grn2', 'grn3', 'grn2', 'mint', 'grn3', 'lime', 'grn4', 'mintL', 'grn1', 'coral' if i % 3 == 0 else 'grn2', 'amber' if i % 4 == 0 else 'mint']); q.append(coil(r.uniform(.95, 1.4), r.uniform(.19, .26), col, r.choice(['cream4', 'rust3', 'teal1']), 9).at(rz=r.uniform(0, 360)).xf(M))
    for i, (e, m, n, a) in enumerate(ends):                   # 枝头挂着的插头
        for k in range(2):
            b = np.array(e if k == 0 else m); l = r.uniform(1.2, 3.2); l = min(l, b[2]-4.2); j = r.uniform(-.6, .6); q.append(cable([b, b+[j*.6, j, -l*.5], b+[j, -j*.5, -l]], .035, r.choice(['cable0', 'cable1', 'rust1', 'grn1']), 4, 6, sway=.55)); q.append(plug(r.choice(PLUGS), 1.7).at(*(b+[j, -j*.5, -l]), r.uniform(0, 360)).sway(.6))
        if i % 2 == 0: q.append(lathe([(.02, 0), (.15, .1), (.15, .24), (.02, .34)], 6, G(['glowG', 'glowO', 'glowB', 'glowP'][i//2 % 4])).at(*(np.array(m)+[0, 0, -.52])))
    for i in range(16):                                      # 垂下来的磁带条，会随风飘
        a = i*22.5+r.uniform(-8, 8); o = np.array(limbs[(i*7) % 20][r.randrange(16, 22)]); l = min(r.uniform(2.0, 4.2), o[2]-4.4); w = .16; n = 6; pts = [o+[.12*math.sin(k*1.3)*min(1, k), .12*(math.cos(k*1.1)-1), -l*k/n] for k in range(n+1)]; t = np.array(pol(1, a+90, 0))*w/2; g = np.linspace(0, .9, n+1)
        v = np.array([p+s*t for p in pts for s in (-1, 1)]); f = [(2*k, 2*k+2, 2*k+3) for k in range(n)]+[(2*k, 2*k+3, 2*k+1) for k in range(n)]; sk = P(r.choice(['rust1', 'slate0', 'rust0'])); U = np.tile(sk.uv(np.array([.3, .6, .5]), np.array([.3, .3, .7]), .1, .1), (len(f), 1, 1)); gg = np.repeat(g, 2); q += [Part(v, f, U, sk.m, False, g=gg), Part(v, [x[::-1] for x in f], U, sk.m, False, g=gg)]
    q.append(crt(2.3, 'crt_smile', 0, .05, ant=True).at(0, -2.75, 2.5, 0, 6)); q += [cable([(s*1.0, -2.4, 4.3), (s*1.75, -2.6, 3.4), (s*1.4, -2.2, 2.4), (s*.6, -2.3, 2.2)], .12, c, 6, 9) for s, c in ((-1, 'grn1'), (1, 'coral'))]
    q += [crt(1.2, 'crt_fish', 2, .3).at(0, -2.3, 5.4, 0, 5).at(rz=130), crt(1.35, 'crt_mail', 5, .4).at(0, -2.2, 4.4, 0, 6).at(rz=235)]
    sc.add(join(q).at(X, Y)); sc.solid(X, Y, 3.6, 8)
    for a in (20, 110, 200, 290): sc.lamp(X+6*math.cos(math.radians(a)), Y+6*math.sin(math.radians(a)), 6.5, '#8CFFC0', 10, 'neon')

# ═════════════════════════ 头目厅：压缩仓 ═════════════════════════
def boss(sc):
    r = rg('boss'); X, Y = PL.BOSS_C; R_ = PL.BOSS_R; H = 10.6; k = INSET[4]; q = []
    seg = 36; door = math.degrees(math.asin(4.3/R_)); jd = 0
    for i in range(seg):
        a = 270+door+(360-2*door)*(i+.5)/seg; w = 2*R_*math.sin(math.radians((360-2*door)/seg/2))+.06
        # 局部：人站厅里朝外看，x 向右，y 进墙
        t = math.radians(a); o = (X+R_*math.cos(t), Y+R_*math.sin(t), 0); fwd = (math.cos(t), math.sin(t), 0); rt = (math.sin(t), -math.cos(t), 0); F = frame(o, rt, fwd); p = []
        if i % 6 == 0: p += [box(1.5, .95, H-.1, P('teal2'), P('teal5'), b=.1, skip='dk').at(0, -.35), box(1.7, 1.15, .9, T('hazard'), P('amber'), b=.06, skip='dk').at(0, -.45), pipe([(0, -.62, .9), (0, -.62, 8.4)], .30, 'pipeC', 10, 2.5), pipe([(0, -.62, 8.4), (0, -.62, 10.6)], .19, 'pipeT', 8), box(1.0, .5, .5, P('rust2'), P('rust3'), b=.06, skip='').at(0, -.86, 8.2), lamp_cage('glowR').at(0, -.40, 5.3)]
        else:
            z = 0
            for h in (1.75, 1.6): p.append(bale(r, w-.04, .6, h-.03, r.choice([4, 7, 7, 5, 0, 6]), prot=.5, strap=1, lo=False).at(0, .06, z)); z += h
            p += [box(w, .7, .3, T('hazard'), P('amber'), b=.05, skip='kd').at(0, -.05, z), box(w, .3, 2.45, T('metal', i*.17), P('teal5'), b=.04, skip='dk').at(0, .38, z+.3), box(w, .8, .34, P('rust2'), P('rust3'), b=.06, skip='k').at(0, -.12, z+2.72), box(w, .3, H-z-3.3, T('corr', i*.17), P('teal5'), b=.04, skip='dk').at(0, .38, z+3.05), box(w, .9, .34, P('teal2'), P('teal5'), b=.06, skip='k').at(0, -.2, H-.34)]
            if jd < 30: jd += 1; p.append(join([box(1.72, .22, 1.72, P('teal1'), P('teal4'), b=.05, skip='k'), quad([(-.76, -.012, .10), (.76, -.012, .10), (.76, -.012, 1.62), (-.76, -.012, 1.62)], S(f'd{31-jd:02d}'), b=.1)]).at(0, .12, z+.78, 0, -4))
        q.append(join(p).xf(F))
    q += [ring_mark(13.3, 13.9, 0, 360, T('hazard'), 48).at(X, Y, .02), ring_mark(9.0, 9.18, 0, 360, P('amber'), 40).at(X, Y, .02), ring_mark(4.6, 4.75, 0, 360, P('amber'), 28).at(X, Y, .02)]+[ring_mark(9.4, 13.0, a, a+1.0, P('teal5'), 1).at(X, Y, .02) for a in range(0, 360, 15)]
    q.append(disc(4.5, .016, 28, P('teal3')).at(X, Y)); ground(sc, 'day0', X, Y, 0, 6.4, 4.0, lift=.03); sc.add(join(q))
    for i in range(12):                                      # 墙脚没压完的
        a = 270+38+i*(284/11); t = math.radians(a+r.uniform(-4, 4)); d = R_-.95; sc.add(rest(icon3(r.choice(list(tex.ICON)), r.uniform(.6, 1.0), .2).at(0, 0, .3, r.uniform(0, 360), r.uniform(-75, -35))).at(X+d*math.cos(t), Y+d*math.sin(t)))
    # 门架和天车
    g = []
    for sx in (-1, 1):
        for sy in (-1, 1): g += [box(1.3, 1.3, 11.6, P('teal2'), P('teal5'), b=.1, skip='d').at(sx*17.9, sy*17.0-.65, 10.5), box(1.7, 1.7, .7, T('hazard'), P('amber'), b=.06, skip='d').at(sx*17.9, sy*17.0-.85, 10.5)]
        g += [box(1.1, 35.6, 1.5, T('metal', .2), P('teal5'), b=.1, skip='').at(sx*17.9, -17.8, 21.0)]
        g += [tube([(sx*17.9, sy*17.0, 14.0), (sx*17.9, sy*11.5, 21.0)], .22, 6, P('rust2'), smooth=False) for sy in (-1, 1)]
    for y in (-3.0, 3.0): g += [box(37.4, 1.0, 1.7, T('metal', .6), P('teal5'), b=.1, skip='').at(0, y-.5, 22.3), box(37.0, .3, .3, P('rust2'), P('rust3'), b=.05, skip='').at(0, y-.15, 24.04)]
    g += [lathe([(.42, 0), (.62, .12), (.62, 2.2)], 10, [P('rust3'), P('rust2')]).at(sx*7.4, sy*3.0, 20.3) for sx in (-1, 1) for sy in (-1, 1)]
    g += [box(8.6, 8.4, 2.6, P('rust2'), P('rust3'), b=.2, skip='').at(0, -4.2, 21.7), box(9.0, 8.8, .5, T('hazard'), P('amber'), b=.08, skip='').at(0, -4.4, 24.2), lathe([(2.6, 0), (2.6, 1.6), (1.9, 2.2), (.6, 2.5), (0, 2.5)], 18, [P('cream2'), P('cream4'), P('cream3'), P('cream3')]).at(0, 0, 24.7), box(7.2, .2, 2.2, P('red'), P('coralL'), b=.08, skip='').at(0, -4.4, 21.9), quad([(-3.4, -4.415, 21.95), (3.4, -4.415, 21.95), (3.4, -4.415, 24.05), (-3.4, -4.415, 24.05)], S('zone4')), lathe([(.35, 0), (.35, .3), (.05, .6)], 8, G('glowR')).at(0, 0, 27.2)]
    sc.add(join(g).at(X, Y))
    z = 11.7; p = [lathe([(12.6, 0), (12.9, .12), (12.9, .75), (12.6, .95)], 40, [P('amber'), T('hazard'), P('amber')], smooth=False), disc(12.6, 0, 40, P('teal2'), r0=9.6, up=False), lathe([(9.6, .18), (9.6, 0)], 40, P('teal1')), disc(9.6, .18, 40, P('teal3'), up=False), disc(12.6, .95, 40, P('teal3')), lathe([(9.0, .95), (8.2, 1.9), (3.4, 2.5), (2.6, 3.2)], 28, [P('teal2'), P('teal3'), P('teal2')]), pipe([(0, 0, 3.0), (0, 0, 11.9)], 1.9, 'pipeC', 18, 3.1)]
    p += [tube([(sx*7.4, sy*3.0, 1.8), (sx*7.4, sy*3.0, 12.0)], .34, 8, P('steelL')) for sx in (-1, 1) for sy in (-1, 1)]
    p += [quad([(-4.75, 2.82, .10), (4.75, 2.82, .10), (4.75, -2.82, .10), (-4.75, -2.82, .10)], S('dlg_del'))]
    p += [prism([(-4.95, -3.02), (4.95, -3.02), (4.95, 3.02), (-4.95, 3.02)], .11, .2, P('slate1'), None, P('slate1'))]+[lathe([(.02, -.42), (.55, 0)], 6, P('steel'), smooth=False).at(11.1*math.cos(b), 11.1*math.sin(b), .0) for b in np.arange(24)*math.pi/12]
    sc.mover('A_BossPlate', join(p).at(X, Y, z), (X, Y, z), 'slide', (0, 0, -1), 1.1, 4.2, 'loop', loop='pingpong')
    for a in (30, 90, 150, 210, 330): sc.lamp(X+11*math.cos(math.radians(a)), Y+11*math.sin(math.radians(a)), 5.6, '#FF8A6A' if a != 90 else '#FFD9A0', 12)
    # 门脸：上下两排牙
    w = 6.8; f = []
    for s in (-1, 1): f += [box(1.9, 2.6, 13.6, P('teal2'), P('teal5'), b=.12, skip='d').at(s*(w/2+1.0), 0), box(2.1, 2.9, 1.0, T('hazard'), P('amber'), b=.07, skip='d').at(s*(w/2+1.0), -.15), box(.3, .3, 12.0, P('steelL'), P('white'), b=.03, skip='').at(s*(w/2+.02), .9, .6), pipe([(s*(w/2+1.0), -.28, 1.0), (s*(w/2+1.0), -.28, 12.4)], .34, 'pipeR', 10, 3.2), *[box(.5, .1, .5, G('glowR'), b=.04, skip='k').at(s*(w/2+1.0), -.72, zz) for zz in (3.4, 6.6, 9.8)]]
    f += [box(w+.7, .5, .22, P('teal1'), P('teal4'), b=.03, skip='').at(0, -.22, zz) for zz in (8.85, 10.0)]          # 招牌的横档，两头插进门柱
    f += [box(w+4.4, 3.0, 1.5, T('metal', .5), P('teal5'), b=.12, skip='').at(0, -.2, 13.5), box(w+4.8, 3.3, .3, P('rust2'), P('rust3'), b=.06, skip='').at(0, -.35, 15.0), sign('zone4', 6.6, .1).at(0, -.34, 8.4), box(w+.2, .5, 1.0, P('rust2'), P('rust3'), b=.08, skip='').at(0, -.1, 7.25)]
    sc.add(join(f).at(0, 98.7)); sc.lamp(0, 97.6, 7.0, '#FF8A6A', 12)
    def teeth(n, up, z0, h, bd): return join([prism_xz([(-w/2+w*(i+.04)/n, z0), (-w/2+w*(i+.96)/n, z0), (-w/2+w*(i+.5)/n, z0+(h if up else -h))], .62, P(bd), P('steelL')) for i in range(n)])
    J1 = join([box(w-.06, .62, 5.2, T('metal', .3), P('teal5'), b=.06, skip='').at(0, -.31, 2.35), box(w-.02, .7, .4, T('hazard'), P('amber'), b=.05, skip='').at(0, -.35, 2.15), teeth(5, False, 2.2, 1.75, 'steel').at(0, .31), sign('s_press', 4.0, .4, light=False).at(0, -.44, 4.3)])
    J2 = join([box(w-.06, .62, .95, T('metal', .7), P('teal5'), b=.06, skip='d').at(0, -.31), box(w-.02, .7, .3, T('hazard'), P('amber'), b=.05, skip='').at(0, -.35, .8), teeth(4, True, 1.05, 1.5, 'steel').at(0, .31)])
    sc.mover('A_JawUp', J1.at(0, 99.9), (0, 99.9, 0), 'slide', (0, 0, 1), 6.9, 2.4, 'switch', col=[(0, 99.9, .45, w, .66, 7.1, 0)]); sc.mover('A_JawDown', J2.at(0, 100.8), (0, 100.8, 0), 'slide', (0, 0, -1), 2.75, 1.8, 'switch', col=[(0, 100.8, -.05, w, .66, 2.55, 0)])
    ground(sc, 'stripe', 0, 97.9, 0, 6.4, 1.0); ground(sc, 'day0', 0, 93.2, 0, 4.6, 2.9)

def prism_xz(poly, t, skin, edge):
    a = sum(poly[i][0]*poly[(i+1) % len(poly)][1]-poly[(i+1) % len(poly)][0]*poly[i][1] for i in range(len(poly))); return plate(poly if a > 0 else poly[::-1], t, skin, edge, skin)

# ═════════════════════════ 交互件、信标、字条、路标 ═════════════════════════
SIGN_OF = {'sw_yard_lever': 's_divert', 'sw_valley_lever': 's_open', 'sw_short_plaza': 's_short', 'sw_main_power': 's_power', 'sw_short_ante': 's_short'}
TERM_OF = {'sw_term_bridge1': 'term0', 'sw_term_axis': 'term1', 'sw_term_bridge2': 'term0', 'sw_term_tree': 'term2'}
def devices(sc, notes):
    for s in PL.SWITCH:
        x, y = s['at']; z = PL.N[s['node']][2]; ya = s['yaw']
        if s['kind'] == 'lever':
            sc.add(at(lever_base(SIGN_OF[s['id']], .3), x, y, z, ya)); a = math.radians(rz(ya)); f = np.array([math.sin(a), -math.cos(a)]); o = np.array([x, y])-f*.25; nm = 'A_Lever_'+s['id'][3:]; ax = (math.cos(a), math.sin(a), 0)
            sc.mover(nm, lever_arm().at(0, 0, 0, 0, -32).at(rz=rz(ya)).at(o[0], o[1], z+.98), (o[0], o[1], z+.98), 'turn', ax, 64, .5, 'switch'); s.setdefault('arm', nm)
        else: sc.add(at(terminal(TERM_OF[s['id']], .1), x, y, z, ya)); ground(sc, 'dash', x+1.7*math.sin(math.radians(ya)), y+1.7*math.cos(math.radians(ya)), z, 1.8, 1.4, ya+180)
        sc.lamp(x, y, z+2.4, '#FFB868' if s['kind'] == 'lever' else '#8CFFC0', 6)
    for i, n, (x, y) in PL.BEACONS: z = PL.N[n][2]; sc.add(beacon().at(x, y, z)); sc.lamp(x, y, z+3.6, '#8CFFC0', 11, 'lantern'); sc.block.append((x, y, 1.15, z, 5))
    for i, n in enumerate(notes): sc.add(at(note_stand(i), n['at'][0], n['at'][1], n['y'], n['yaw']))

def route_marks(sc, path):
    """沿主路线每隔一段贴一个地箭头。"""
    acc = 30.0; last = None
    for a, b in zip(path, path[1:]):
        p, q = PL.N[a], PL.N[b]; L = math.dist(p, q); acc += L
        if L < 6 or p[2] != q[2] or acc < 34: continue
        x, y = p[0]+(q[0]-p[0])*.55, p[1]+(q[1]-p[1])*.55; t = plan_y(x, y)
        if t is None or (last and math.dist(last, (x, y)) < 14) or (abs(x+32) < 6 and abs(y-20) < 6): continue
        ground(sc, 'arrow', x, y, t, 1.5, 1.5, math.degrees(math.atan2(q[0]-p[0], q[1]-p[1]))); acc = 0; last = (x, y)
    for nm, x, y, z, w, h, yaw in (('day20', 0, 45.6, 0, 5.0, 3.1, 0), ('day10', 65, 91.0, 4, 4.4, 2.75, 0), ('day10', 13.8, 92.0, 0, 4.4, 2.75, 270), ('day20', -38.6, 45, -4, 4.2, 2.6, 270), ('day30', -20.2, 4, 0, 4.0, 2.5, 270), ('stripe', -48.5, 22.6, 0, 5.2, .9, 0), ('stripe', 11.6, 20, 0, 5.2, .9, 90), ('stripe', 0, 39.4, 0, 6.0, 1.1, 0), ('stripe', 0, 86.4, 0, 5.2, .9, 0), ('stripe', -25.9, 115.5, 0, 5.2, .9, 90), ('stripe', 0, 9.9, 0, 11.0, 1.4, 0), ('stripe', 0, 14.3, 0, 11.0, 1.4, 0)): ground(sc, nm, x, y, z, w, h, yaw)
