"""天台和学校的道具。"""
from parts import *


@item('bento_double', '双层便当', yaw=24, pose=(('x', 21),))
def _():
    g = Grp()

    def cloth(u, v):
        x, y = (u - .5) * .272, (v - .5) * .272
        r = np.maximum(np.abs(x), np.abs(y)) / .136
        return x * (1 + .03 * np.sin(y * 60)), y * (1 + .03 * np.sin(x * 55)), .0010 + .008 * np.clip(r - .6, 0, 1) * (1 + np.sin(np.arctan2(y, x) * 4 + 1)) * 1.6
    g += sheet(cloth, 6, 6, .0014).rz(45).col(X('check'), edge=C('sky'))
    W, D, H = .172, .106, .050

    def box():
        return tray(W, D, H, .020, .0045, .004, .003, 3).col(C('navy!'), rim=C('gold', .55, .9, by='k'), bot=C('ink'), floor=C('vermil'), **{'in': C('vermil!', .3, .85)})
    # 前排：白米饭
    a = Grp()
    a += box()
    a += prism(whale2d(.030, 1, True), .0010).col(C('white!', .8, .9)).rx(90).mv(0, -D / 2 + .0002, H * .52)
    a += rbox(W - .0106, D - .0106, H - .005, .0155, .009, 3, 2, z=.0045, b0=0).col(C('white', .5, .9), top=X('rice', (0, .15, 1, .85)))
    a += ell(.0125, .012, .0085, 11, 6).mv(.040, .002, H + .0032).col(C('crimson!', .2, .95))
    a += prism(whale2d(.058, 1), .0016, .0006, 1, b0=0).mv(-.030, .002, H - .0010).col(C('ink', .3, .5), bev=C('ink', .6, .9))
    q = np.random.default_rng(2)
    for x, y in ((.014, .030), (.060, -.024), (.062, .026), (.014, -.028), (-.066, .032)):
        a += ell(.0023, .0014, .0010, 4, 3).rz(q.uniform(0, 180)).mv(x, y, H - .0002).col(C('ink'))
    g += a.rz(9).mv(-.028, -.058, .0045)
    # 后排：配菜，垫在盒盖上
    b = Grp()
    b += rbox(W + .004, D + .004, .012, .021, .003, 3, 1).col(C('navy!'), bev=C('navy!', .6, .95))
    b2 = Grp()
    b2 += box()
    b2 += rbox(W - .0106, D - .0106, .026, .0155, 0, 2, 1, z=.0045).col(C('leaf', .1, .5))

    def lettuce(x0, seed):
        def f(u, v):
            y = (u - .5) * (D - .014)
            r = np.sin(u * 26 + seed) * (.0015 + .0045 * v ** 2)
            return x0 + r + .004 * v, y, .024 + v * .033 + .0022 * np.sin(u * 40 + seed) * v
        return sheet(f, 11, 1, .0010).col(C('leaf', .35, 1.0), back=C('lime', .3, .9), edge=C('lime', .8, 1, by='k'))
    b2 += lettuce(-.031, 0) + lettuce(.026, 2)
    for i, y in enumerate((-.029, 0, .029)):       # 玉子烧
        b2 += rbox(.036, .0245, .024, .005, .003, 1, 1, b0=0).col(C('yellow', .3, .8), top=X('egg'), bev=C('yellow', .6, .95)).ry(-8 + i * 5).rz(4 * (i - 1)).mv(-.056, y, .032)
    for x, y, s in ((.046, .030, 1.12), (.066, .006, 1.02), (.042, -.002, 1.0)):      # 炸鸡
        b2 += lump(ell(.0165 * s, .0145 * s, .0125 * s, 9, 6), .16, int(x * 1e4)).col(C('crust!', .1, 1)).mv(x, y, .043)

    def octo(x, y, rz):            # 章鱼香肠
        o = Grp()
        o += lathe([(0, .009), (.0092, .010), (.0098, .017), (.0070, .0265), (0, .0295)], 9, 80).col(C('coral!', .25, .95))
        for k in range(6):
            P = [(.0045, 0, .011), (.0092, 0, .0042), (.0155, 0, .0040)]
            o += tube(P, .0033, 4, scale=[1.1, 1.05, .5]).col(C('vermil!', .3, .9)).rz(k * 60 + 15)
        for s in (-1, 1):
            o += ell(.0014, .0009, .0019, 4, 3).mv(s * .0036, -.0091, .0190).col(C('ink'))
        return o.rx(14).rz(rz).mv(x, y, .031)
    b2 += octo(-.009, -.026, 10) + octo(.001, .012, -20)
    for i in range(5):          # 西兰花
        t = i * 90
        rr = .0092 if i < 4 else 0
        b2 += lump(ell(.0092, .0092, .0085, 7, 4), .14, i + 3, 5).col(C('green', .15, 1)).mv(.060 + rr * math.cos(rad(t)), -.030 + rr * math.sin(rad(t)), .0425 + (.0055 if i == 4 else 0))
    for x, y in ((.012, .036), (.035, -.030)):       # 小番茄
        b2 += ell(.0112, .0112, .0105, 9, 6).mv(x, y, .043).col(C('red!', .1, 1))
        b2 += prism(star(5, .0075, .0022), .0012).mv(x, y, .0530).col(C('leaf', .4, .9))
    b += b2.mv(0, 0, .0115)
    g += b.rz(9).mv(.026, .060, .0045)
    return center(g)


@item('chopsticks_pair', '一双筷子', yaw=0, pose=(('x', 38), ('z', 0)), roll=-33)
def _():
    g = Grp()
    for k, (y, rz) in enumerate(((-.0068, 1.6), (.0068, -1.6))):
        s = Grp()
        sec = rrect(1, 1, .32, 2)
        L = .225
        t = np.array([0, .004, .06, .125])
        w = np.interp(t, [0, .004, L], [.0030, .0040, .0094])
        s += sweep(sec, np.stack([t - L / 2, 0 * t, 0 * t], 1), up=(0, 0, 1), scale=w).col(C('navy!', .2, .95))
        t2 = np.array([.129, .150, .185, .221, .225])
        w2 = np.interp(t2, [0, .004, L], [.0030, .0040, .0094]) * np.array([1, 1, 1, 1, .72])
        s += sweep(sec, np.stack([t2 - L / 2, 0 * t2, 0 * t2], 1), up=(0, 0, 1), scale=w2).col(C('crimson!', .2, .95))
        for a, b in ((.1245, .1295), (.196, .1985)):
            q = np.array([a, a + .0006, b - .0006, b])
            s += sweep(sec, np.stack([q - L / 2, 0 * q, 0 * q], 1), up=(0, 0, 1), scale=np.interp(q, [0, L], [.0036, .0094]) * np.array([1.0, 1.16, 1.16, 1.0])).col(M('gold'))
        for i in range(3):
            s += prism(star(5, .0033, .0019), .0007).mv(.150 + i * .017 - L / 2, 0, .0036 + i * .0004).col(C('blush', .7, .95))
        g += s.ry(-3.6).rz(rz).mv(.010, y, .0208)
    # 小鲸筷架
    w = whale3d(.056, 1100, 'restw', .026, tail=.86)
    w.warp(lambda V: np.c_[V[:, 0] * 1.12, V[:, 1], np.where(V[:, 2] > .0135, np.where(V[:, 1] < .012, .0135 + (V[:, 2] - .0135) * .35, V[:, 2]), V[:, 2])])
    g += w.mv(-.050, 0, 0)
    return center(g)


@item('student_id', '学生证', yaw=-10, pose=FLAT + (('y', -9),), collider='box')
def _():
    g = Grp()
    W, D = .0935, .0635
    g += prism(rrect(W, D, .006, 4), .0030, .0008, 2, holes=[rrect(W - .0085, D - .0085, .0028, 3)]).col(C('sky!'), hole=C('sky', .4, .6))
    g += rbox(W - .0082, D - .0082, .0016, .0028, .0002, 3, 1, z=.0006).col(C('white'), top=X('stu_front'), bot=X('stu_back'))
    # 顶上的挂耳和金属扣
    g += prism(rrect(.026, .012, .004, 3), .0024, .0006, 2, holes=[rrect(.014, .0042, .002, 2)]).mv(0, D / 2 + .0040, .0003).col(C('sky!'))
    y0 = D / 2 + .0045
    g += tube(catmull([(-.0052, y0 - .001, .0042), (-.0062, y0 + .006, .0030), (-.0038, y0 + .013, .0028), (.0038, y0 + .013, .0028), (.0062, y0 + .006, .0030), (.0052, y0 - .001, .0042)], 3), .0011, 6, closed=True).col(M('gold'))
    g += rbox(.0125, .0085, .0046, .0018, .0010, 2, 1).mv(0, y0 + .0165, .0006).col(M('gold'))
    # 挂绳：两股从扣子出去，绕一圈
    yy = y0 + .020
    P = [(-.0022, yy, .0034), (-.012, yy + .014, .0022), (-.036, yy + .021, .0012), (-.053, yy + .008, .0012), (-.0585, yy - .020, .0012), (-.0600, yy - .046, .0012), (-.0625, yy - .066, .0012)]
    Q = [(.0022, yy, .0034), (.014, yy + .010, .0022), (.036, yy + .017, .0014), (.0545, yy + .004, .0012), (.0590, yy - .022, .0012), (.0605, yy - .048, .0012), (.0560, yy - .078, .0012), (.030, yy - .0905, .0012), (.000, yy - .0925, .0012),
         (-.034, yy - .0905, .0012), (-.0575, yy - .080, .0012), (-.0625, yy - .066, .0012)]
    g += ribbon(resample(catmull(np.vstack([P, np.array(Q)[::-1][1:]]), 10, False), 76), .0092, .0012).col(C('navy', .4, .8), front=C('navy', .55, .8, by='k'), edge=C('sky', .8, .9, by='k'))
    return center(g)


@item('usb_drive', '优盘', yaw=-18, pose=(('z', 38), ('x', 34)))
def _():
    g = Grp()
    b = rbox(.047, .0205, .0098, .0072, .0024, 5, 3).col(C('azure!', .25, .9), bev=C('azure!', .6, .98))
    g += b
    g += rbox(.0265, .0128, .0008, .0016, .0003, 2, 1).mv(-.0015, 0, .0096).col(C('white'), top=X('usb_label'))
    g += rbox(.0035, .0150, .0078, .0012, .0006, 2, 1).mv(-.0245, 0, .0010).col(C('white!'))
    # 金属插头：外壳、塑料舌片和两个方孔
    c = prism(rrect(.0122, .0047, .0006, 1), .0150, .0003, 1, holes=[rrect(.0108, .0033, .0003, 1)]).col(M('steel'), hole=C('grey3', .2, .6))
    g += c.ry(-90).rz(0).rx(90).mv(-.0255, 0, .0049)
    g += rbox(.0140, .0104, .0016).mv(-.0330, 0, .0035).col(C('cobalt', .5, .8))
    for y in (-.0029, .0029):
        g += rbox(.0024, .0022, .0004, 0, 0).mv(-.0345, y, .00718).col(C('ink', .0, .1))
    # 尾部挂环、挂绳和小鲸吊坠
    g += tube(arc((.0235, 0, .0049), .0042, -80, 80, 6, 'xy'), .0013, 6).col(C('white!'))
    P = catmull([(.0278, .0008, .0049), (.034, .005, .0030), (.043, .009, .0016), (.0505, .005, .0014), (.0520, -.003, .0014), (.046, -.0085, .0014), (.036, -.006, .0022), (.0278, -.0008, .0049)], 5, False)
    g += tube(P, .0009, 6).col(C('sakura', .3, .9))
    w = prism(whale2d(.020, 3, True), .0040, .0007, 2).col(C('pink!', .3, .8), bev=C('sakura!', .6, .9))
    w = (w + cyl(.0009, .0003, n=8).mv(-.0052, .0006, .0040).col(C('ink'))).rz(-40).mv(.0575, -.0125, 0)
    g += w
    return center(g)


@item('recorder_pen', '录音笔', yaw=-14, pose=(('z', -24), ('x', 52)))
def _():
    g = Grp()
    W, L, H = .0290, .108, .0135
    g += rbox(W, L, H * .5, .0072, .0030, 4, 3, b1=.0001).col(C('white!', .3, .8))
    g += rbox(W + .0009, L + .0009, .0014, .0075, .0005, 4, 1, z=H * .5 - .0004).col(M('steel'))
    g += rbox(W, L, H * .5 - .0008, .0072, .0024, 4, 3, z=H * .5 + .0008, b0=.0001).col(C('navy2!', .3, .9), top=X('rec_face'), bev=C('navy2!', .55, .95))
    z = H
    g += rbox(.0226, .0134, .0008, .0015, .0004, 2, 1).mv(0, .0265, z - .0002).col(C('ink!'), bev=C('steel', .6, .9, by='k'))
    g += rbox(.0202, .0108, .0004, .0006, 0, 1, 1).mv(0, .0265, z + .0006).col(C('g_green'), top=X('scr_rec', mat='M_Qi_Screen'))
    # 录音键
    g += lathe(fillet([(.0068, z - .0004, 0, 'bot'), (.0068, z + .0010, .0004), (.0050, z + .0010, .0003), (.0050, z - .0004)], 1), 20).mv(0, .0060, 0).col(M('steel'))
    g += lathe([(0, z - .0002, 'bot'), (.0047, z - .0002), (.0047, z + .0008), (.0036, z + .0017), (.0018, z + .0021), (0, z + .0022)], 16, 60).mv(0, .0060, 0).col(C('red!', .3, 1))
    for x, f in ((-.0074, -1), (.0074, 1)):
        g += rbox(.0085, .0062, .0012, .0022, .0004, 2, 1).mv(x, -.0080, z - .0002).col(C('pearl!'))
        for k in (-.0013, .0011):
            g += prism(np.array([(-.0010, -.0013), (.0010, 0), (-.0010, .0013)]) * [f, 1], .0003).mv(x + k, -.0080, z + .0010).col(C('navy'))
    g += rbox(.0100, .0062, .0012, .0022, .0004, 2, 1).mv(0, -.0172, z - .0002).col(C('green!'))
    for s in (-1, 1):
        g += lathe([(0, 0, 'bot'), (.0036, 0), (.0040, .0022), (.0034, .0040), (0, .0046)], 10, 70).rx(-90).mv(s * .0068, L / 2 - .0006, H * .5).col(M('steel'), bot=C('ink'))
        g += rbox(.0012, .012, .0030, .0005, .0004, 1, 1).mv(s * (W / 2 + .0002), .016 if s > 0 else .006, H * .30).col(C('grey1'))
    # 腕绳
    y0 = -L / 2
    g += tube(arc((0, y0 + .0008, H * .5), .0030, 180, 360, 6, 'xy'), .0010, 6).col(M('steel'))
    P = catmull([(.0004, y0 - .0022, H * .5), (.006, y0 - .012, .0035), (.017, y0 - .016, .0014), (.0225, y0 - .004, .0014), (.0225, y0 + .020, .0014), (.0215, y0 + .040, .0014), (.0190, y0 + .046, .0014), (.0175, y0 + .036, .0014),
                 (.0185, y0 + .014, .0014), (.0145, y0 - .006, .0014), (.004, y0 - .011, .0030), (-.0004, y0 - .0022, H * .5)], 4, False)
    g += tube(P, .0011, 5).col(C('azure', .3, .9))
    return center(g)


@item('glasses_case', '眼镜盒', yaw=20, pose=(('x', 14),))
def _():
    g = Grp()
    W, D, H = .166, .066, .026

    def shell(h, t):
        return tray(W, D, h, .030, .0035, .0035, .008, 5, e=.001).col(C('navy2!', .2, .9), rim=M('gold'), floor=C('sakura', .5, .75), **{'in': C('sakura', .3, .8)})
    base = shell(H, 0)
    g += base
    lid = shell(.020, 1).rx(180).mv(0, 0, .020)
    lid += prism(whale2d(.030, 1), .0012).col(M('gold')).mv(0, -.002, .0197)
    lid += rbox(.018, .0035, .008, .0015, .001, 2, 1).mv(0, -D / 2 - .0008, -.0035).col(M('gold'))
    g += lid.mv(0, 0, H + .0002).rot('x', -108, (0, D / 2 - .001, H))
    for s in (-1, 1):
        g += capsule((s * .032 - .010, D / 2 + .0008, H + .0002), (s * .032 + .010, D / 2 + .0008, H + .0002), .0022, 8).col(M('gold'))
    # 里面的眼镜
    q = Grp()
    for s in (-1, 1):
        q += torus(.0205, .0014, 20, 5).rx(90).mv(s * .0262, 0, .0215).col(M('gold'))
        q += lathe([(0, -.0004, 'bot'), (.0200, -.0004), (.0200, .0004, 'top'), (0, .0006)], 16, 30).rx(90).mv(s * .0262, 0, .0215).col('M_Qi_Glass')
        q += capsule((s * .0462, .000, .0235), (s * .0515, .0010, .0240), .0014, 6).col(M('gold'))
        q += tube(catmull([(s * .0515, .0015, .0240), (s * .0520, .0060, .0236), (s * .044, .0078 + .0022 * (s > 0), .0230), (0, .0088 + .0022 * (s > 0), .0215), (-s * .034, .0094 + .0022 * (s > 0), .0190), (-s * .046, .0098 + .0022 * (s > 0), .0120)], 3, False), .0013, 5).col(C('brown!'))
    q += tube(arc((0, 0, .0205), .0070, 25, 155, 6), .0013, 6).col(M('gold'))
    g += q.rx(-62).mv(0, .0015, .0100)
    # 擦镜布
    f = page(.060, .040, 6, 5, .0009, lambda x, y: .0035 * np.sin(x * 130) * np.sin(y * 90 + 1) + .003).col(C('mint', .3, .8))
    g += f.rz(24).mv(.030, -.004, .0075)
    return center(g)


@item('umbrella_lost', '遗失的雨伞', yaw=0, pose=(('x', 30),), roll=-38, frac=.86)
def _():
    g = Grp()
    # 沿 +Z 建好再放倒：伞尖在下
    n = 24
    zs = [0, .05, .12, .22, .34, .45, .53, .580, .590]
    rs = [.0095, .0185, .0245, .0285, .0320, .0345, .0360, .0375, .0345]
    R = []
    for i, (z, r) in enumerate(zip(zs, rs)):
        t = np.arange(n) / n
        s = (t * 8) % 1
        rr = r * (.80 + .24 * s ** 1.5)
        a = TAU * t + z * 1.6
        R.append(np.stack([rr * np.cos(a), rr * np.sin(a), np.full(n, z + (0 if i < 7 else .004 * np.sin(TAU * t * 8)))], 1))
    g += skin(R, ['a'] * 6 + ['hem'] * 2, 'bot', 'top', ang=40).col(C('yellow', .15, .85, by='k'), a=C('yellow', .2, .9), hem=C('white', .5, .8), top=C('amber', .1, .3), bot=C('amber'))
    for k in range(8):      # 伞骨尖
        a = TAU * (k + .97) / 8 + .585 * 1.6
        g += capsule((.035 * math.cos(a), .035 * math.sin(a), .580), (.0365 * math.cos(a), .0365 * math.sin(a), .598), .0022, 5).col(M('steel'))
    g += lathe([(0, -.060, 'bot'), (.0032, -.060), (.0046, -.045), (.0052, -.010), (.0105, -.004), (.0110, .012), (0, .013)], 10, 50).col(M('steel'))
    # 束带和按扣
    zb = .335
    a = np.linspace(0, TAU, 21)
    g += sheet(lambda u, v: (.0338 * np.cos(u * TAU * .985), .0338 * np.sin(u * TAU * .985), zb + (v - .5) * .024), 24, 1, .0016).col(C('amber', .5, .7, by='k'), edge=C('amber', .8, .9, by='k'))
    g += stud(.0070, .0030, 'gold', 12).rx(90).mv(0, -.0343, zb)
    # 伞杆和木弯柄
    g += tube([(0, 0, .55), (0, 0, .690)], .0042, 8).col(M('steel'))
    g += lathe(fillet([(0, .672, 0, 'bot'), (.0074, .672, .001), (.0074, .686, .001), (0, .686)], 1), 12).col(M('gold'))
    P = np.vstack([[(0, 0, .684), (0, 0, .715), (0, 0, .745)], arc((.0370, 0, .765), .0370, 180, -28, 12)])
    p = tube(P, .0088, 10, up=(0, 1, 0), round_ends=False, scale=np.r_[.9, 1, 1, np.linspace(1, 1.06, 13)])
    p.col(X('woodd', rot=1), cap0=C('chestnut'), cap1=C('chestnut', .6, .9))
    g += p
    # 失物招领的吊牌
    t = prism(roundpoly([(-.021, -.032), (.021, -.032), (.021, .020), (.010, .032), (-.010, .032), (-.021, .020)], .003, 2), .0016, .0004, 1).col(C('cream'), top=X('umb_tag'), bot=X('umb_tag'))
    o = np.array([-.030, 0, .690])
    g += t.rx(90).mv(-.030, -.0110, .640).rot('y', 10, o)
    h = rotm('y', 10) @ (np.array([-.030, -.0118, .664]) - o) + o          # 棉线从吊牌孔绕过伞柄
    a = np.radians([-130, -75, -20, 35, 90, 140])
    Q = np.vstack([h, (-.0180, -.0120, .6880), np.stack([.0094 * np.cos(a), .0094 * np.sin(a), 0 * a + .7005], 1), (-.0170, -.0010, .6870)])
    g += tube(catmull(Q, 3), .0009, 5, closed=True).col(C('red'))
    g = g.mv(0, 0, -.36).ry(90)
    return ground(center(g))


@item('armband_council', '学生会袖章', yaw=10, pitch=24)
def _():
    g = Grp()
    H, A, B = .082, .083, .044        # 布圈立着，压成椭圆，字正对前面

    def f(u, v):
        a = -PI / 2 + (u - .5) * TAU * 1.03
        k = (u - .5) * 2
        r = 1 + .052 * k + .016 * np.sin(a * 3 + 1) * (v - .3) + .010 * np.sin(a * 5 + v * 3)
        flare = 1 + .030 * (v - .5) ** 2 * 4
        c, s = np.cos(a), np.sin(a)
        return A * r * flare * np.sign(c) * np.abs(c) ** .82, B * r * flare * np.sign(s) * np.abs(s) ** .82, .0024 + v * H + .0014 * np.sin(a * 4) * (v - .5) * 2
    n = 40
    p = sheet(f, n, 4, .0024)
    for i, t in enumerate(p.T):       # 正面 24 格铺字，背后只留条纹
        if t == 'front':
            j = min(int(p.UV[i][0][0] * n + .5), int(p.UV[i][1][0] * n + .5))
            if 8 <= j < 32:
                p.UV[i] = [(.12 + .76 * (u * n - 8) / 24, v) for u, v in p.UV[i]]
            else:
                p.UV[i] = [(.02 + .05 * (u * n - j), v) for u, v in p.UV[i]]
    g += p.col(X('armband'), back=C('navy2', .3, .7), edge=C('sky', .5, .7, by='k'))
    for v in (0, 1):                  # 包边
        u = np.linspace(.004, .996, 41)
        x, y, z = f(u, np.full_like(u, v))
        g += tube(np.stack([x, y, z], 1), .0021, 5, up=(0, 0, 1)).col(C('sky', .3, .9))
    pin = Grp()                       # 别针
    P = catmull([(-.016, 0, 0), (-.018, 0, .0032), (-.0145, 0, .0055), (.010, 0, .0055)], 4, False)
    pin += tube(P, .0009, 6).col(M('steel')) + tube([(-.016, 0, 0), (.012, 0, .0012)], .0009, 6).col(M('steel'))
    pin += rbox(.0070, .0032, .0090, .0014, .0008, 2, 1).mv(.0135, 0, -.0014).col(C('white!'))
    g += settle(pin.rz(4).mv(.034, -.0600, .0745), g, (0, 1, 0), .0005)
    return center(g)


@item('lunch_ticket', '食券', yaw=-12, pose=(('x', 58), ('y', -10)))
def _():
    g = Grp()
    W, H = .078, .0366
    top = page(W, H, 14, 8, .0007, lambda x, y: .0030 + .0052 * (np.clip((x + .012) / .051, 0, 1)) ** 2 + .0016 * np.clip((-x - .020) / .02, 0, 1) ** 2, notch=.0042, u1=1 / 14)
    sec = page(W, H, 10, 8, .0007, lambda x, y: .0010 + .0010 * np.sin(x * 60), notch=.0042, u1=.1)
    g += sec.col(X('lunch'), back=C('butter', .4, .7), edge=C('red', .6, .8, by='k')).rz(15).mv(.004, .0085, 0)
    g += settle(top.col(X('lunch'), back=C('butter', .4, .7), edge=C('red', .6, .8, by='k')).rz(-3).mv(0, 0, .01), g)
    return ground(center(g))


@item('drumsticks', '鼓棒', yaw=0, pose=(('x', 48),), roll=8, frac=.84)
def _():
    def stick():
        s = Grp()
        prof = [(0, 0, 'cap'), (.0056, 0), (.0072, .0022), (.0073, .118), (.0073, .1185, 'logo'), (.0073, .172, 'side'), (.0073, .300), (.0066, .330), (.0050, .358), (.0036, .378), (.0033, .383), (.0046, .387), (.0056, .393), (.0053, .400), (.0032, .4055), (0, .4065)]
        p = lathe(prof, 14, 50, planar_tags=('cap',))
        m = 14
        rows = [i for i, t in enumerate(p.T) if t == 'logo']
        for i in rows:
            j = i - rows[0]
            if j < 5:
                p.UV[i] = [(j / 5, 0), ((j + 1) / 5, 0), ((j + 1) / 5, 1), (j / 5, 1)]
            else:
                p.T[i] = 'side'
                p.UV[i] = [(u, .3 + .14 * v) for u, v in p.UV[i]]
        p.col(X('wood', rot=1), logo=X('stick_logo', rot=1), cap=X('woodo'))
        s += p.rz(-90 - 64 + 0)
        z = np.linspace(.004, .112, 22)
        r = np.where(np.arange(22) % 2 == 0, .0080, .0088)
        s += lathe([(.0070, .0035, 'side')] + list(zip(r, z)) + [(.0070, .1125)], 12, 30).col(C('azure', .25, .85))
        return s.rx(-90)      # 沿 +Y
    r = .0088
    a = stick().mv(0, -.20, r).rz(-13)
    b = stick().mv(0, -.20, r).rot('x', 4.6, (0, -.20, 0)).rz(13)
    a.mv(-.012, 0, 0)
    b.mv(.012, 0, 0)
    return ground(center(grp(a, b)))


@item('guitar_pick', '吉他拨片', yaw=-20, pose=(('x', 50), ('y', 14)), frac=.76)
def _():
    H = [(0, .0138), (.0062, .0136), (.0118, .0118), (.0141, .0078), (.0133, .0022), (.0104, -.0048), (.0066, -.0112), (.0030, -.0158)]
    P = catmull(np.array(H + [(0, -.0174)] + [(-x, y) for x, y in H[:0:-1]]), 3)
    P = resample(P, 46, True)
    R = [(.0022, 0, 'bev'), (.0009, .0004, 'bev'), (0, .0014, 'bev'), (.0004, .0024, 'bev'), (.0016, .0031, 'top'), (.0052, .0036, 'top')]
    P, o = ccw(P), np.array([0, .0012])
    q = [np.c_[o + (P - o) * (1 - d / .0148), np.full(len(P), z)] for d, z, _ in R]      # 按比例缩，尖角处不会自交
    p = skin(q, [t for *_, t in R[:-1]], 'bot', 'top', ang=50)      # 正面微微鼓起
    planar(p, ['top'], ((1, 0, 0), (0, 1, 0)), rect=(-.0158, -.0176, .0158, .0140))
    return center(grp(p.col(C('lilac!'), top=X('pick'), bot=C('sky!'), bev=C('blush!', .5, .95))))


@item('sheet_music', '乐谱', yaw=-14, pose=(('x', 56), ('y', -4)))
def _():
    g = Grp()

    def curl(cx, cy, k, r):
        return lambda x, y: k * np.clip(1 - np.hypot(x - cx, y - cy) / r, 0, 1) ** 1.8
    a = page(.210, .297, 8, 10, .0008, lambda x, y: .0046 + curl(.105, -.148, .036, .13)(x, y) + .0014 * np.sin(y * 18)).col(X('sheet1'), back=C('paper', .5, .7), edge=C('grey1', by='k'))
    b = page(.210, .297, 6, 8, .0008, lambda x, y: .0026 + .0010 * np.sin(x * 22 + 1)).col(X('sheet2'), back=C('paper', .5, .7), edge=C('grey1', by='k')).rz(-8).mv(.022, .006, 0)
    c = page(.210, .297, 4, 6, .0008, lambda x, y: .0010 + .0006 * np.sin(y * 20)).col(C('sakura', .55, .7, by='k'), back=C('sakura', .4), edge=C('pink', by='k')).rz(6).mv(-.012, -.004, 0)
    g += a + b + c
    # 长尾夹
    k = Grp()
    k += prism([(-.010, 0), (.010, 0), (.0035, .016), (-.0035, .016)], .040, .0006, 1).rx(90).rz(90).mv(-.02, 0, 0).col(C('azure!', .3, .9))
    for s in (-1, 1):
        k += tube(catmull([(-.007, s * .0040, .0150), (-.0095, s * .012, .0165), (-.006, s * .0265, .0155), (.006, s * .0265, .0155), (.0095, s * .012, .0165), (.007, s * .0040, .0150)], 3, False), .0011, 6).col(M('steel'))
    g += k.rz(-90).mv(-.0985, .118, .0002)
    return ground(center(g))


@item('telescope_lens', '望远镜镜头', yaw=22, pose=(('x', 44), ('y', -8)), collider='box')
def _():
    g = Grp()
    n = 28
    g += lathe(fillet([(0, 0, 0, 'bot'), (.0300, 0, .0012), (.0300, .012, 0), (.0288, .012, 0), (.0288, .015, 0), (.0330, .017, 0), (0, .017)], 1), n).col(M('steel'), bot=C('ink'))
    g += lathe(fillet([(.0320, .0165, 0), (.0365, .0165, .001), (.0365, .0500, .001), (.0330, .0500)], 1), n).col(C('white!', .25, .85))
    g += lathe([(.0360, .0225), (.0380, .0225, 'side'), (.0386, .0231, 'g'), (.0386, .0339, 'side'), (.0380, .0345), (.0360, .0345)], n).col(C('ink'), g=X('knurl', (0, .1, 1, .9)))
    g += lathe([(.0360, .0395), (.0376, .0397), (.0380, .0405), (.0380, .0425), (.0376, .0433), (.0360, .0435)], n).col(M('gold'))
    # 镜圈，里面收进去露出玻璃
    g += lathe(fillet([(.0330, .0495, 0), (.0420, .0495, .0014), (.0420, .0660, .0016), (.0360, .0660, .0010, 'ring'), (.0325, .0605, 0, 'in'), (.0315, .0560, 0)], 1), n, 40, planar_tags=()).col(C('black!', .25, .95), ring=X('lens_ring'), **{'in': C('ink', .1, .3)})
    g += lathe([(0, .0540, 'bot'), (.0322, .0560, 'top'), (.0250, .0590, 'top'), (.0140, .0610, 'top'), (0, .0617)], n, 80).col(C('ink'), top=X('lens'))
    for k in range(3):
        g += screw(.0016, .0007).rx(90).rz(180 + k * 120).mv(-.0422 * math.sin(rad(180 + k * 120)) * -1, -.0422 * math.cos(rad(180 + k * 120)), .0575)
    # 镜头盖靠在镜筒上，正面朝前
    c = lathe(fillet([(0, 0, 0, 'bot'), (.0425, 0, .0012), (.0425, .0070, .0016, 'top'), (.0320, .0070, .0004, 'top'), (.0312, .0060, 0, 'top'), (0, .0060)], 1), 26).col(C('navy!', .3, .9), top=C('navy!', .5, .7))
    c += prism(whale2d(.036, 1, True), .0010).mv(0, 0, .0056).col(C('sky!', .7, .9))
    g += ground(c.rx(62)).rz(38).mv(.0660, .0140, 0)
    return ground(center(g))


@item('seed_bag', '花种', yaw=20, pose=(('x', 6), ('y', -6)))
def _():
    g = Grp()
    W, H = .092, .130
    n = 11
    R = []
    vs = [0, .02, .10, .28, .5, .72, .88, .905, .97, 1.0]
    for v in vs:
        puff = .0008 + .0125 * max(0, math.sin(PI * min(v / .89, 1))) ** .55
        w = W * (1 - .035 * math.sin(PI * min(v / .89, 1)))
        x = np.linspace(-.5, .5, n)
        th = puff * (1 - np.abs(2 * x) ** 2.6)
        z = np.full(n, v * H)
        if v == 1.0:
            z = z + np.where(np.arange(n) % 2 == 0, .0022, -.0006)
        a = np.stack([x * w, -th - .0004, z], 1)
        b = np.stack([x[::-1] * w, th[::-1] + .0004, z[::-1]], 1)
        R.append(np.vstack([a, b]))
    p = skin(R, None, 'bot', 'top', ang=55, vs=np.array(vs))
    p.retag(lambda c, nn, t: t if t in ('top', 'bot') else ('front' if nn[1] < 0 else 'back'))
    planar(p, ['front'], ((1, 0, 0), (0, 0, 1)), rect=(-W / 2, 0, W / 2, H))
    planar(p, ['back'], ((-1, 0, 0), (0, 0, 1)), rect=(-W / 2, 0, W / 2, H))
    p.col(C('white'), front=X('seed_front'), back=X('seed_back'))
    g += p.rx(-9).mv(0, .010, .0006)
    # 撒出来的葵花籽：黑壳白纹
    for x, y, t in ((-.032, -.028, 30), (-.012, -.036, -55), (.012, -.029, 80), (.033, -.033, 12), (.024, -.017, -30), (-.046, -.014, 110)):
        sd = Grp()
        k = [(-.0082, .05), (-.0066, .50), (-.0030, .94), (.0010, 1.0), (.0050, .66), (.0082, .10)]
        sd += skin([np.c_[np.full(8, xx), .0045 * w * np.cos(np.arange(8) / 8 * TAU), .0028 * w * np.sin(np.arange(8) / 8 * TAU)] for xx, w in k], None, ang=80).col(C('ink', .3, .8))
        for yy in (-.0016, .0016):
            q = np.array([(xx, yy * (w * 1.05), .0028 * w * .93 + .0002) for xx, w in k[1:-1]])
            sd += tube(q, .00055, 4).col(C('cream', .7, 1))
        g += sd.rz(t).mv(x, y, .0028)
    return ground(center(g))


@item('watering_can', '浇水壶', yaw=22, collider='box')
def _():
    g = Grp()
    n = 28
    prof = fillet([(0, 0, 0, 'bot'), (.0800, 0, .003), (.0800, .006, .002, 'side'), (.0770, .009, 0, 'wall'), (.0700, .1430, 0, 'side'), (.0725, .1450, .001), (.0725, .1510, .0015), (.0675, .1510, .001, 'in'), (.0665, .1420, 0, 'in'), (.0725, .0200, .004, 'in'), (0, .0200)], 1)
    p = lathe(prof, n, planar_tags=('bot',))
    p.rz(-90 - 45)
    p.col(C('white!', .3, .9), wall=X('can_decal'), **{'in': C('sky', .05, .6), 'bot': C('grey2'), 'bev': C('white!', .5, .95)})
    g += p
    # 前半盖
    P = [(.0680 * math.cos(rad(a)), .0680 * math.sin(rad(a))) for a in np.linspace(98, 262, 15)]
    g += prism(P, .0040, .0012, 1).mv(0, 0, .1455).col(C('sky!', .4, .8), bev=C('white!', .6, .9))
    # 壶嘴
    S = catmull([(-.058, 0, .036), (-.092, 0, .062), (-.128, 0, .118), (-.158, 0, .176)], 4, False)
    g += tube(S, .013, 12, up=(0, 1, 0), scale=np.linspace(1.5, .68, len(S))).col(C('sky!', .2, .9))
    d = unit(S[-1] - S[-2])
    rose = lathe(fillet([(0, 0, 0, 'bot'), (.0092, 0, 0), (.0110, .010, .002), (.0290, .026, .003), (.0290, .0305, .0015, 'top'), (0, .0335)], 2), 20, 40).col(C('white!', .3, .9), top=X('fishmesh', (.1, 0, .6, 1)))
    a = math.degrees(math.atan2(-d[0], d[2]))
    g += rose.ry(-a - 18).mv(*(S[-1] - d * .003))
    # 支撑杆
    g += tube([(-.064, 0, .128), (-.120, 0, .116)], .0042, 8).col(C('white!'))
    # 提手：从前上绕到后下
    H = catmull([(-.030, 0, .148), (-.020, 0, .206), (.030, 0, .240), (.088, 0, .226), (.120, 0, .172), (.112, 0, .104), (.076, 0, .070)], 5, False)
    k = np.linspace(0, 1, len(H))
    g += sweep(rrect(1, .62, .3, 3), H, up=(0, 1, 0), scale=.0165 * (1 + .22 * np.sin(k * PI))).col(C('white!', .3, .85))
    g += sweep(rrect(1, .8, .36, 3), H[11:20], up=(0, 1, 0), scale=.0205).col(C('amber', .3, .8))
    return center(g)


@item('shuttlecock', '羽毛球', yaw=-26, pose=(('y', 34), ('x', 18)), frac=.80)
def _():
    g = Grp()
    g += lathe([(0, 0), (.0052, .0008), (.0096, .0036), (.0124, .0082), (.0133, .0140, 'band'), (.0133, .0182, 'side'), (.0133, .0245, 'top'), (.0118, .0262, 'top'), (0, .0264)], 20, 60).col(C('white!', .3, .9), band=C('green!'), top=C('cream', .3, .6))
    N = 14
    for i in range(N):
        def f(u, v):
            w = np.interp(v, [0, .2, .4, .6, .8, 1.0], [.0024, .0030, .0120, .0215, .0210, .0085])
            r = .0108 + (.0335 - .0108) * np.maximum(v, 0) ** .96
            z = .0225 + .0635 * v
            s = (u - .5)
            a = s * w / np.maximum(r, .008)
            rr = r + s * .0050 * np.clip(v * 2 - .5, 0, 1) - .0010 * (2 * s) ** 2
            return rr * np.sin(a), -rr * np.cos(a), z
        g += sheet(f, 2, 5, .0006, ang=60).col(X('feather', (.06, .02, .94, .98)), edge=C('grey1', .6, .9, by='k')).rz(360 / N * i).opt(ao=.55)
    for z, r in ((.0365, .0172), (.0450, .0200)):
        g += torus(r, .00085, 32, 5).mv(0, 0, z).col(C('coral', .3, .8))
    g = g.rx(-90 + 17.6)
    return ground(center(g)).rz(0)


@item('trophy_small', '小奖杯', yaw=22, collider='cylinder')
def _():
    g = Grp()
    g += lathe(fillet([(0, 0, 0, 'bot'), (.0420, 0, .002), (.0420, .010, .002), (.0375, .013, .001), (.0350, .036, .002, 'top'), (0, .036)], 1), 8, 30, a0=22.5).col(X('woodd'), bot=C('chestnut'), top=C('brown'), bev=C('caramel', .6, .9))
    # 铭牌贴在朝 -Y 的斜面上
    pl = rbox(.0235, .0165, .0014, .0015, .0004, 2, 1).col(M('gold'), top=X('plate'))
    a = math.degrees(math.atan2(.0025 * .92, .023))
    g += settle(pl.rx(90 - a).mv(0, -.0420, .0245), g, (0, 1, 0), .0003)
    g += lathe(fillet([(0, .0355, 0, 'bot'), (.0245, .0355, .001), (.0235, .0400, .001), (.0110, .0470, .004), (.0062, .0620, .003), (.0100, .0660, .0015), (.0100, .0700, .0015), (.0058, .0740, .003), (.0080, .0840, .003), (.0235, .0960, .008),
                       (.0345, .1250, .010), (.0365, .1560, 0), (.0390, .1580, .0008), (.0390, .1620, .0008), (.0350, .1620, .0006, 'in'), (.0325, .1260, .010, 'in'), (.0180, .1000, .004, 'in'), (0, .0960)], 1), 26, 60).col(M('gold'), **{'in': C('gold', .0, .55)})
    for s in (-1, 1):
        P = catmull([(s * .0352, 0, .1512), (s * .0485, 0, .1548), (s * .0585, 0, .1420), (s * .0530, 0, .1200), (s * .0390, 0, .1060), (s * .0245, 0, .0990)], 3, False)
        k = np.linspace(0, 1, len(P))
        g += tube(P, .0036, 7, up=(0, 1, 0), scale=1 + .35 * np.sin(k * PI)).col(M('gold'))
    st = prism(roundpoly(star(5, .0155, .0072), .0008, 1), .0034, .0012, 1).col(C('white!', .5, .9), bev=C('white!', .7, 1))
    g += st.rx(90 + 9).mv(0, -.0338, .1305)
    # 蓝白缎带
    b = bow(.026, .017, .0032, .034, .0085, 4).col(C('azure', .2, .9), edge=C('white', .6, .9, by='k'))
    g += b.mv(0, -.0095, .0715)
    return center(g)
