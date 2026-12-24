"""照相馆橱窗里的「镜原八景」：七张糊掉的风景照（第八只相框是空的，没有图）。

每张先画清楚，再在线性光里卷两遍：一遍对焦虚（圆斑），一遍手抖（曝光时镜头走过的一小段弯路）。
灯和高光按真实亮度留在画布外的一层里，糊开以后是光斑和拖尾，不是发灰。
"""
from paint import *

VW, VH, VK = 192, 160, 4


class View:
    """一张照片：坐标用成品像素（192×160，y 朝下）"""

    def __init__(s, seed):
        s.im = Image.new('RGB', (VW * VK, VH * VK))
        s.d = ImageDraw.Draw(s.im, 'RGBA')
        s.lamps = []
        s.r = random.Random(f'view{seed}')

    def c(s, c, a=255): return (pc(c) if isinstance(c, str) else tuple(c))[:3] + (a,)

    def sky(s, stops, y0=0, y1=VH):
        """stops = [(高度 0..1, 颜色)…]"""
        for y in range(int(y0 * VK), int(y1 * VK)):
            t = (y / VK - y0) / (y1 - y0)
            for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
                if a <= t <= b:
                    s.d.line([0, y, VW * VK, y], fill=mixc(ca, cb, (t - a) / (b - a)))
                    break

    def poly(s, p, c, a=255): s.d.polygon([(x * VK, y * VK) for x, y in p], fill=s.c(c, a))

    def rect(s, x0, y0, x1, y1, c, a=255): s.d.rectangle([x0 * VK, y0 * VK, x1 * VK, y1 * VK], fill=s.c(c, a))

    def dot(s, x, y, r, c, ry=None, a=255):
        ry = r if ry is None else ry
        s.d.ellipse([(x - r) * VK, (y - ry) * VK, (x + r) * VK, (y + ry) * VK], fill=s.c(c, a))

    def line(s, p, c, w, a=255): s.d.line([(x * VK, y * VK) for x, y in p], fill=s.c(c, a), width=max(1, int(w * VK)), joint='curve')

    def arc(s, x, y, r, a0, a1, c, w, ry=None):
        ry = r if ry is None else ry
        s.d.arc([(x - r) * VK, (y - ry) * VK, (x + r) * VK, (y + ry) * VK], a0, a1, fill=s.c(c), width=int(w * VK))

    def lamp(s, x, y, r, c, k):
        """发光点：k 是相对白纸的亮度，可以大于 1"""
        s.lamps.append((x, y, r, c, k))

    def cloud(s, x, y, w, c='#FFFFFF', sh='#D9E2F4'):
        for dx, dy, r in ((-.42, .02, .20), (-.18, -.08, .30), (.14, -.12, .34), (.42, .0, .22)):
            s.dot(x + dx * w, y + dy * w + w * .05, r * w, sh, r * w * .82)
        for dx, dy, r in ((-.42, .0, .19), (-.18, -.11, .29), (.14, -.15, .33), (.42, -.02, .21)):
            s.dot(x + dx * w, y + dy * w, r * w, c, r * w * .78)
        s.rect(x - w * .62, y + w * .10, x + w * .64, y + w * .4, c, 0)

    def crown(s, x, y, rx, ry, cols, n=60, r=.26):
        """一团树冠：下面深、上面亮"""
        for i in range(n):
            a, d = s.r.uniform(0, math.tau), math.sqrt(s.r.random())
            u, v = math.cos(a) * d, math.sin(a) * d
            k = min(len(cols) - 1, max(0, int((v * .5 + .5 + s.r.uniform(-.22, .22)) * len(cols))))
            s.dot(x + u * rx * .8, y + v * ry * .8, rx * r * s.r.uniform(.7, 1.2), cols[k], ry * r * s.r.uniform(.8, 1.2))


# ------------------------------------------------------------------ 冲印
def _kernel(focus, path):
    """失焦圆斑 ⊗ 手抖轨迹。path = [(x, y, 停留)…]，像素；停得久的地方更亮，所以会看出重影"""
    R = int((focus + max([1.] + [math.hypot(x, y) for x, y, _ in path])) * VK) + 3
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float64)
    r = np.hypot(xx, yy) / VK
    disc = np.clip((focus - r) * VK + .5, 0, 1) * (.82 + .18 * np.clip(r / focus, 0, 1) ** 4)
    disc /= disc.sum()
    if len(path) < 2:
        return disc
    tr = np.zeros_like(disc)
    P = np.array([p[:2] for p in path], float)
    q = np.array([p[2] for p in path], float)
    for i in range(len(P) - 1):
        m = max(2, int(np.hypot(*(P[i + 1] - P[i])) * VK * 2))
        for t in (np.arange(m) + .5) / m:
            x, y = (P[i] + (P[i + 1] - P[i]) * t) * VK + R
            w = (q[i] + (q[i + 1] - q[i]) * t) / m
            a, b = int(x), int(y)
            for dx, wx in ((0, 1 - x + a), (1, x - a)):
                for dy, wy in ((0, 1 - y + b), (1, y - b)):
                    tr[b + dy, a + dx] += w * wx * wy
    from scipy.signal import fftconvolve
    k = np.clip(fftconvolve(disc, tr / tr.sum(), mode='same'), 0, None)
    return k / k.sum()


def develop(v, focus, path, warm=.0, fade=.05, leak=None):
    """糊 → 压成像素 → 老照片的褪色。leak = (x, y, 半径, 颜色)：漏光"""
    from scipy.signal import fftconvolve
    a = (np.asarray(v.im, np.float64) / 255) ** 2.2
    if v.lamps:
        for x, y, r, c, k in v.lamps:
            x0, x1 = [int(min(VW * VK, max(0, (x + d) * VK))) for d in (-r - 1, r + 1)]
            y0, y1 = [int(min(VH * VK, max(0, (y + d) * VK))) for d in (-r - 1, r + 1)]
            yy, xx = np.mgrid[y0:y1, x0:x1]
            m = np.clip(r * VK - np.hypot(xx - x * VK, yy - y * VK) + .5, 0, 1)[..., None]
            a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - m) + m * (hf(c).astype(np.float64) ** 2.2) * k
    ker = _kernel(focus, path)
    R = ker.shape[0] // 2
    b = np.pad(a, ((R, R), (R, R), (0, 0)), mode='edge')
    b = np.stack([fftconvolve(b[..., i], ker, mode='valid') for i in range(3)], -1)
    b = np.clip(b, 0, None).reshape(VH, VK, VW, VK, 3).mean((1, 3))
    m = np.maximum(b.max(-1, keepdims=True), 1e-6)                              # 亮处按最亮的一路整体收住，再褪向暖白，色相不跑
    g = np.where(m > .8, .8 + .2 * (1 - np.exp(-(m - .8) / .2)), m)
    b = b * g / m
    b = (b + (g * np.array([1., .95, .86]) - b) * np.clip((m - 1.) / 2.6, 0, .8)) ** (1 / 2.2)
    y, x = np.mgrid[0:VH, 0:VW]
    d = np.hypot((x - VW / 2) / VW, (y - VH / 2) / VH)
    b = b * (1 - .30 * np.clip(d - .38, 0, 1))[..., None]                       # 四角略暗
    if leak:
        t = np.clip(1 - np.hypot(x - leak[0], y - leak[1]) / leak[2], 0, 1)[..., None] ** 1.6
        b = 1 - (1 - b) * (1 - t * hf(leak[3]) * .55)
    b = b * (1 - fade) + fade * np.array([.93, .86, .90])                       # 黑位抬起来一点，偏粉
    b = b * np.array([1 + warm * .05, 1., 1 - warm * .08])
    return np.clip(b, 0, 1).astype(np.float32)


# ------------------------------------------------------------------ 七景
PINK = ('#FFEFF4', '#FBD3E0', '#F4B6CB', '#DF8FAE')


def v_avenue():
    """樱花道：花拱、石板路，尽头是校门"""
    v = View(0)
    v.sky([(0, '#7DBBEE'), (.5, '#CFE8FA'), (1, '#F1F8FD')], 0, 100)
    X, Y = 96, 92
    v.rect(0, Y, VW, VH, '#93C474')
    v.rect(0, Y, VW, Y + 5, '#6FA866')
    v.poly([(X - 5, Y), (X + 5, Y), (X + 72, VH), (X - 72, VH)], '#F1E6E0')
    for i in range(8):                                        # 路上的树影和落花
        t = (i + 1) / 8.5
        y = Y + (VH - Y) * t ** 1.7
        w = 5 + 67 * t ** 1.7
        for sd in (-1, 1):
            v.dot(X + sd * w * .62, y, w * .40, '#C9AFD4', max(1., w * .075))
            v.dot(X + sd * w * .98, y + 1, w * .26, '#F3AFC6', max(1., w * .075))
    for x in (X - 9, X + 9):                                  # 校门
        v.rect(x - 2.4, Y - 17, x + 2.4, Y + 1, '#FFF8EC')
    v.rect(X - 8, Y - 15, X + 8, Y - 11, '#5C74B0')
    v.crown(X, 2, 112, 40, PINK, 170, .18)
    for i in range(6):                                        # 两排樱花，由远到近
        t = ((i + 1) / 6) ** 1.9
        for sd in (-1, 1):
            x, y, h = X + sd * (15 + 78 * t), Y + 60 * t, 14 + 112 * t
            v.line([(x + sd * h * .03, y + 8 * t), (x - sd * h * .02, y - h * .34), (x - sd * h * .17, y - h * .72)], '#5E3F54', 2. + 13 * t)
            v.line([(x + sd * h * .01, y + 6 * t), (x - sd * h * .04, y - h * .34), (x - sd * h * .18, y - h * .70)], '#8E6A7E', .8 + 4 * t)
            v.crown(x - sd * h * .16, y - h * .92, h * .50, h * .30, PINK, 46, .30)
    for i in range(30):
        v.dot(v.r.uniform(20, 172), v.r.uniform(60, 150), v.r.uniform(.8, 1.9), '#FFDDE7')
    return develop(v, 3.4, [(-3.5, -4.5, 1.8), (-2., -1.2, .5), (1., 1.4, .5), (3.8, 4.4, 1.6)], fade=.05, leak=(196, 6, 80, '#FFB978'))


def v_tower():
    """钟楼：学园正楼，藏青尖顶、四只小角塔、一面白钟"""
    v = View(1)
    v.sky([(0, '#4F9EE4'), (.7, '#BFE1F8'), (1, '#E9F5FC')])
    v.cloud(36, 58, 62)
    v.cloud(168, 38, 50)
    wall, dark, roof, roof_d = '#F0E7DA', '#B9AFC9', '#3C4F8E', '#2B3866'
    for sd in (-1, 1):                                        # 两翼
        x0, x1 = sorted((98 + sd * 20, 98 + sd * 104))
        v.rect(x0, 104, x1, VH, wall if sd < 0 else '#DCD0D8')
        v.poly([(x0, 104), (x1, 104), (x1 - 5, 84), (x0 + 5, 84)], roof if sd < 0 else roof_d)
        for i in range(4):
            x = 98 + sd * (32 + i * 19)
            v.rect(x - 4, 114, x + 4, 130, '#4C5C86')
            v.poly([(x - 9, 96), (x + 9, 96), (x, 80)], wall)
    v.rect(74, 44, 122, VH, wall)
    v.rect(106, 44, 122, VH, dark)
    v.rect(71, 82, 125, 87, '#FFFAF0')
    v.rect(71, 42, 125, 47, '#FFFAF0')
    v.poly([(73, 43), (123, 43), (98, -4)], roof)
    v.poly([(104, 43), (123, 43), (98, -4)], roof_d)
    for x in (73, 123):
        v.rect(x - 5, 28, x + 5, 48, wall if x < 98 else dark)
        v.poly([(x - 7, 29), (x + 7, 29), (x, 7)], roof if x < 98 else roof_d)
    v.dot(98, 65, 15.5, '#C79A45')
    v.dot(98, 65, 13, '#FFFFFF')
    v.line([(98, 65), (98, 55.5)], '#26304E', 2.2)
    v.line([(98, 65), (105, 69)], '#26304E', 2.6)
    for x in (87, 98, 109):
        v.rect(x - 3.2, 94, x + 3.2, 120, '#4C5C86')
    v.poly([(86, VH), (86, 138), (98, 126), (110, 138), (110, VH)], '#5B4A5C')
    v.crown(8, 144, 40, 26, PINK, 60, .26)
    v.crown(190, 146, 36, 24, PINK, 60, .26)
    v.crown(48, 158, 30, 12, ('#A6D77E', '#6FB368', '#4F9263'), 40, .3)
    v.crown(150, 158, 30, 12, ('#A6D77E', '#6FB368', '#4F9263'), 40, .3)
    return develop(v, 2.8, [(-3.5, -7, 2.4), (-2, -3, .5), (1.5, 1.5, .4), (3.5, 6.5, 2.0)], fade=.05)


def v_whale():
    """石鲸：神社拜殿前翘着尾巴的石像，身后是铜绿屋顶和杉林"""
    v = View(2)
    v.sky([(0, '#A9D8F2'), (1, '#EEF8F4')])
    v.crown(20, 44, 58, 50, ('#7DBB6E', '#4F9263', '#3A7358'), 90, .24)
    v.crown(178, 50, 50, 52, ('#7DBB6E', '#4F9263', '#3A7358'), 90, .24)
    v.poly([(46, 58), (170, 58), (150, 26), (66, 26)], '#5FA79A')                   # 屋顶
    v.poly([(34, 64), (182, 64), (166, 52), (50, 52)], '#4A8C84')
    v.rect(58, 64, 158, 108, '#7A3F38')
    v.rect(66, 70, 150, 104, '#4A2B30')
    for x in (62, 88, 128, 154):
        v.rect(x - 3, 62, x + 3, 110, '#C2503F')
    v.rect(0, 108, VW, VH, '#D9D2CC')
    for i in range(5):
        v.line([(0, 114 + i * 11), (VW, 114 + i * 11)], '#B9AFB8', 1.2)
    st, sh, hi = '#C9C6D2', '#8E8AA3', '#F2F0F4'
    v.rect(38, 136, 154, VH, '#A9A4B4')                        # 两层石座
    v.rect(38, 134, 154, 140, '#EFEBEC')
    v.rect(50, 118, 142, 135, '#BBB6C4')
    v.rect(48, 115, 144, 121, '#F2EEEE')
    v.rect(84, 124, 108, 134, '#6D6880')
    body = [(42, 98), (44, 84), (56, 72), (76, 67), (98, 71), (114, 78), (124, 74), (130, 60), (131, 44), (140, 44), (142, 62), (136, 84), (124, 100), (104, 113), (70, 116), (50, 111)]
    v.poly(body, st)
    v.poly([(42, 98), (60, 101), (88, 101), (112, 94), (126, 82), (134, 70), (136, 84), (124, 100), (104, 113), (70, 116), (50, 111)], sh)
    v.line([(46, 86), (58, 74), (78, 69.5), (98, 73.5)], hi, 5)
    for i in range(5):
        v.line([(50 + i * 3, 111 - i * .6), (62 + i * 8, 103)], '#E3DFE6', 1.6)
    v.poly([(134, 52), (108, 40), (98, 22), (120, 25), (135, 39)], hi)              # 尾鳍
    v.poly([(134, 52), (160, 41), (171, 23), (149, 25), (137, 39)], st)
    v.poly([(76, 104), (62, 121), (84, 117), (92, 104)], sh)                        # 胸鳍
    v.dot(57, 90, 3.0, '#3E3A52')
    v.line([(124, 68), (145, 66)], '#FFF3D2', 6)                                    # 注连绳
    for x in (128, 135, 142):
        v.poly([(x - 2.4, 69), (x + 2.4, 69), (x + 1, 84), (x - 3, 82)], '#FFFFFF')
    return develop(v, 5.4, [(-2.5, -1.5, 1.), (0, .5, 1.), (3, 1, 1.)], fade=.06)


def v_hill():
    """山丘看城：傍晚，近处山坡、木栏和望远镜，下面一城的屋顶，再过去是海"""
    v = View(3)
    v.sky([(0, '#6F8FD6'), (.35, '#C9A8DA'), (.72, '#FFC08F'), (1, '#FFE6B4')], 0, 62)
    v.cloud(150, 22, 50, '#FFDCD2', '#C79ACB')
    v.lamp(142, 49, 8, '#FFE3A0', 3.2)
    v.poly([(0, 62), (0, 48), (24, 38), (50, 50), (78, 44), (104, 54), (104, 62)], '#7E78B8')
    v.rect(0, 58, VW, 72, '#F6BE9F')                          # 海湾
    v.rect(0, 66, VW, 72, '#B98FBE')
    v.rect(120, 59, 164, 65, '#FFF3CC')
    v.rect(0, 70, VW, VH, '#8A7FAE')
    r = v.r
    for j in range(5):                                        # 屋顶，越近越大
        t = j / 4
        y, s_ = 75 + 34 * t ** 1.15, 8 + 13 * t
        x = -r.uniform(0, s_)
        while x < VW:
            w, h = s_ * r.uniform(.9, 1.6), s_ * r.uniform(.6, 1.1) * (1.7 if r.random() < .14 and j < 3 else 1)
            v.rect(x, y - h, x + w, y + s_, r.choice(['#FFE6CF', '#F6D3C6', '#E9C6D6', '#FFF3DF']))
            v.rect(x + w * .68, y - h, x + w, y + s_, '#A98CBA')
            if h < s_ * 1.3:
                v.poly([(x - 1, y - h), (x + w + 1, y - h), (x + w * .8, y - h - s_ * .55), (x + w * .2, y - h - s_ * .55)], r.choice(['#4E60A6', '#C0544E', '#C0544E', '#4F948C', '#6F5E96']))
            if r.random() < .4:
                v.lamp(x + w * .35, y - h * .35, .8 + .7 * t, '#FFD98A', 3.4)
            x += w * r.uniform(1.0, 1.25)
    v.poly([(86, 84), (94, 84), (91.6, 20), (88.4, 20)], '#4F4C8C')                  # 镜原塔
    v.dot(90, 34, 6.5, '#5C5A9C', 5)
    v.line([(90, 22), (90, 10)], '#4F4C8C', 1.8)
    v.poly([(0, VH), (0, 104), (40, 108), (96, 122), (150, 130), (VW, 128), (VW, VH)], '#2F5C4C')      # 山坡
    v.poly([(0, 110), (0, 104), (40, 108), (96, 122), (150, 130), (VW, 128), (VW, 132), (150, 135), (96, 128), (40, 114)], '#9DB765')
    top = lambda x: float(np.interp(x, (0, 40, 96, 150, VW), (104, 108, 122, 130, 128)))
    for d in (22, 11):                                        # 木栏
        v.line([(x, top(x) - d) for x in (66, 96, 124, 150, 172, 200)], '#573029', 4.4)
    for x in (78, 112, 146, 180):
        v.rect(x - 3.6, top(x) - 28, x + 3.6, top(x) + 12, '#4A2A28')
        v.rect(x - 4.6, top(x) - 30, x + 4.6, top(x) - 26, '#F0B283')
    v.poly([(28, VH), (31, 96), (43, 96), (46, VH)], '#222A50')                     # 投币望远镜
    v.rect(27, 84, 47, 98, '#2C3562')
    v.poly([(8, 78), (12, 62), (58, 54), (64, 74), (14, 88)], '#2C3562')
    v.dot(60, 64, 11, '#47548E')
    v.dot(61, 64, 7.5, '#F2B48C')
    v.line([(14, 63), (56, 55.5)], '#FFC79C', 3)
    return develop(v, 3.4, [(-3.8, 2.4, 1.5), (-1.2, -.4, .6), (2, -.8, .6), (4.2, .8, 1.4)], warm=.5, fade=.06)


def v_market():
    """夜市：一只大红灯笼，两边摊子，灯串全拖成了光带"""
    v = View(4)
    v.sky([(0, '#141A44'), (.55, '#33275E'), (1, '#5A3357')])
    v.poly([(0, VH), (0, 118), (VW, 118), (VW, VH)], '#6E4356')
    v.poly([(70, 118), (122, 118), (164, VH), (28, VH)], '#B5715A')
    v.poly([(84, 118), (108, 118), (124, VH), (66, VH)], '#E39A62')
    v.poly([(36, 34), (156, 34), (136, 12), (96, 2), (56, 12)], '#26305E')              # 亭子
    v.poly([(28, 38), (164, 38), (156, 31), (36, 31)], '#3D4A86')
    for x in (50, 142):
        v.rect(x - 4, 36, x + 4, 126, '#A33530')
    v.rect(46, 40, 146, 46, '#C2453B')
    for x0, x1, a, b, sd in ((-6, 44, '#2F8A68', '#F7EFD8', 1), (150, 198, '#D8473F', '#FFF1DA', -1)):   # 摊子
        v.rect(x0, 92, x1, 132, '#7A4236')
        v.rect(x0, 74, x1, 92, '#FFC46E')
        for i in range(6):
            w = (x1 - x0) / 6
            v.poly([(x0 + w * i, 60), (x0 + w * (i + 1), 60), (x0 + w * (i + 1) + sd * 2, 76), (x0 + w * i + sd * 2, 76)], (a, b)[i % 2])
        for i in range(4):
            v.lamp(x0 + (x1 - x0) * (i + .5) / 4, 82, 2.0, '#FFD07A', 3.6)
    v.dot(96, 76, 27, '#D9372F', 30)                          # 大灯笼
    v.dot(96, 76, 19, '#F5583E', 29)
    v.dot(96, 76, 9, '#FF8A52', 28)
    for i in range(5):
        v.arc(96, 76, 27, 0, 360, '#A92A2C', .8, 30 - i * .1)
        v.line([(71, 58 + i * 9), (121, 58 + i * 9)], '#B82F2E', 1.1)
    v.rect(82, 43, 110, 49, '#2C2540')
    v.rect(82, 103, 110, 109, '#2C2540')
    v.line([(96, 109), (96, 120)], '#E8B04C', 3)
    v.lamp(96, 78, 12, '#FFB45E', 2.4)
    for x, y, h, c in ((62, 140, 30, '#2A2348'), (128, 143, 33, '#34264E'), (116, 136, 26, '#3E2A50')):  # 逛夜市的人
        v.dot(x, y - h, h * .17, c)
        v.poly([(x - h * .2, y), (x + h * .2, y), (x + h * .15, y - h * .82), (x - h * .15, y - h * .82)], c)
    for (x0, y0), (x1, y1), n, sag, r in (((0, 20), (54, 36), 6, 7, 3.2), ((192, 16), (138, 36), 6, 7, 3.2), ((0, 48), (46, 54), 5, 4, 2.4), ((192, 46), (146, 54), 5, 4, 2.4)):
        for i in range(n):
            t = (i + .4) / n
            v.lamp(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t), r * (1 - .35 * t), ['#FF7A4A', '#FFC05E'][i % 2], 4.2)
    return develop(v, 2.6, [(-7.5, 3.5, 2.0), (-4, -1.5, .7), (0, -3., .6), (4, -1.6, .6), (7.5, 3.8, 1.5)], fade=.05)


def v_mirror():
    """站前的镜子：喷泉里立着的不锈钢圆环「镜原之镜」，环里看得见天和车站"""
    v = View(5)
    v.sky([(0, '#4FA0E6'), (.6, '#B5DCF8'), (1, '#E9F5FC')], 0, 104)
    v.cloud(22, 40, 56)
    v.cloud(178, 32, 56)
    v.cloud(104, 66, 44)
    v.rect(0, 84, VW, 112, '#C3D3E8')                         # 站房
    v.rect(0, 81, VW, 87, '#FFFFFF')
    for i in range(12):
        v.rect(3 + i * 16, 90, 14 + i * 16, 107, '#7FA6CE')
    v.rect(0, 106, VW, VH, '#F3E6DF')
    v.poly([(0, 126), (VW, 118), (VW, 124), (0, 134)], '#E3CBD3')
    v.dot(96, 137, 80, '#B9ADC4', 17)                         # 水池
    v.dot(96, 133, 80, '#FFFAF6', 16)
    v.dot(96, 133, 72, '#4FB4DC', 13)
    v.dot(96, 130, 56, '#A8E6F6', 7)
    v.rect(76, 114, 116, 131, '#8E8CA8')
    v.rect(76, 113, 116, 118, '#F2EEF2')
    X, Y = 96, 63
    for a in range(0, 360, 3):                                # 圆环：左上迎光，右下映着深色，底下映着粉花
        k = math.cos(math.radians(a - 225)) * .5 + .5
        q = mixc('#3D5E9C', '#FFFFFF', k ** 1.3) if not 70 < a < 130 else mixc('#3D5E9C', '#F3B6CB', math.sin(math.radians((a - 70) * 3)))
        v.arc(X, Y, 53, a - 2.2, a + 2.2, '#%02X%02X%02X' % q, 15)
        q = mixc('#22396E', '#DCEBFA', 1 - k)                                       # 内圈反着来
        v.arc(X, Y, 42.5, a - 2.2, a + 2.2, '#%02X%02X%02X' % q, 5)
    v.arc(X, Y, 53.6, 0, 360, '#2C4680', 1.6)
    v.arc(X, Y, 38, 0, 360, '#2C4680', 1.4)
    v.lamp(58, 34, 3.2, '#FFFFFF', 5.)
    v.lamp(132, 93, 2.2, '#EAF6FF', 3.4)
    for sd in (-1, 1):                                        # 水柱
        for k in (50, 68):
            v.arc(X + sd * k * .76, 134, k * .30, 180, 360, '#FFFFFF', 3, 34)
    v.crown(2, 84, 28, 22, PINK, 40, .3)
    v.crown(192, 86, 24, 20, PINK, 40, .3)
    for i in range(26):                                       # 郁金香
        v.dot(v.r.uniform(-4, 56), v.r.uniform(147, 160), 3., ['#EF7F9E', '#FBC3D2', '#6FB368'][i % 3], 3.6)
    return develop(v, 3.0, [(-4.5, -2.6, 2.3), (-2., -1.6, .4), (1.6, 1.4, .4), (4.5, 2.8, 2.1)], fade=.05, leak=(-6, 150, 84, '#FF9A8C'))


def v_light():
    """海边灯塔：礁石上的白塔，一道红带、红顶红回廊，天快黑了，灯刚亮"""
    v = View(6)
    v.sky([(0, '#5B73C8'), (.45, '#B79BDC'), (.8, '#F8B9BE'), (1, '#FFD9B8')], 0, 100)
    v.cloud(44, 66, 56, '#FFE3E0', '#C9A3D4')
    v.cloud(182, 74, 42, '#FFE3E0', '#C9A3D4')
    v.poly([(120, 26), (120, 34), (-10, 52), (-10, -2)], '#FFF1B8', 120)              # 光柱
    v.poly([(120, 28), (120, 32), (-10, 36), (-10, 14)], '#FFF8DA', 150)
    v.rect(0, 98, VW, VH, '#3E6FB4')
    v.rect(0, 97, VW, 101, '#9FB4E4')
    for i in range(44):                                       # 浪
        y = 103 + 55 * v.r.random() ** 1.4
        w = 4 + (y - 98) * .30
        x = v.r.uniform(-8, VW)
        v.line([(x, y), (x + w, y)], v.r.choice(['#6FA3DC', '#2F5A9E', '#F2C6D0', '#A9CDF0']), 1 + (y - 98) * .03)
    v.poly([(70, 128), (84, 110), (102, 104), (142, 103), (166, 112), (184, 128), (196, 140), (60, 140)], '#5C5478')     # 礁石
    v.poly([(84, 112), (102, 104), (142, 103), (156, 110), (130, 113), (104, 116)], '#A79BC0')
    for x in range(54, 200, 7):
        v.dot(x + v.r.uniform(-3, 3), 139 + v.r.uniform(-3, 3), v.r.uniform(4, 11), '#F4F8FF', v.r.uniform(1.6, 3.4))
    v.rect(140, 92, 166, 108, '#F6EDEA')                      # 看守小屋
    v.poly([(137, 93), (169, 93), (161, 82), (145, 82)], '#C9483F')
    v.lamp(152, 99, 2.2, '#FFDF9A', 3.)
    v.poly([(108, 106), (132, 106), (128, 40), (112, 40)], '#FFFBF6')                 # 塔身
    v.poly([(122, 106), (132, 106), (128, 40), (121, 40)], '#C5B4D6')
    v.poly([(109.4, 84), (130.6, 84), (129.7, 68), (110.3, 68)], '#DB463F')
    v.poly([(122, 84), (130.6, 84), (129.7, 68), (121.7, 68)], '#A93545')
    v.rect(106, 36, 134, 42, '#D2423D')                       # 回廊、灯室、红顶
    v.rect(112, 24, 128, 36, '#FFE9A8')
    v.poly([(108, 25), (132, 25), (126, 13), (120, 8), (114, 13)], '#D2423D')
    v.lamp(120, 30, 5.2, '#FFF3B8', 6.)
    for x, y in ((40, 34), (58, 42), (30, 50), (170, 40)):    # 海鸥
        v.line([(x - 6, y - 2), (x, y + 1.6), (x + 6, y - 2)], '#FFFFFF', 1.6)
    return develop(v, 3.4, [(-4.5, 5, 1.8), (-1.5, 1, .5), (1.5, -1.6, .5), (4.5, -4.5, 1.8)], fade=.06)


VIEWS = (v_avenue, v_tower, v_whale, v_hill, v_market, v_mirror, v_light)
