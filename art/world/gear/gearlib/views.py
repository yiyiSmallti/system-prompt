"""图标和预览图：全部从回导的 FBX 数组渲染。"""
import json
import math
import pickle
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import raster as R
from .paint import font, rgb

# az: 0 = 从正面(-Y)看，正数 = 相机往 +X 走；el: 俯角；roll: 画面内转动
VIEW = {
    'phone_player': dict(az=-26, el=10, roll=-16, fill=0.92),
    'lens_stock': dict(az=-34, el=11, roll=-6),
    'lens_wide': dict(az=-34, el=11, roll=-6),
    'lens_macro': dict(az=-34, el=11, roll=-6, glow=0.45),
    'lens_tele': dict(az=-46, el=20, roll=8),
    'lens_night': dict(az=-36, el=20, roll=0, glow=0.8),
    'viewfinder': dict(az=-28, el=12, roll=-4, glow=0.5, fill=0.88),
    'ladle_wood': dict(az=-28, el=34, roll=-38, dist=0.8, fill=0.86, shadow=False),
    'ladle_steel': dict(az=-28, el=34, roll=-38, dist=0.8, fill=0.86, shadow=False),
    'ladle_large': dict(az=-28, el=34, roll=-38, dist=0.8, fill=0.86, shadow=False),
    'ladle_thermo': dict(az=-28, el=34, roll=-38, dist=0.8, fill=0.86, shadow=False),
    'ladle_whalebone': dict(az=-28, el=34, roll=-38, dist=0.8, fill=0.86, shadow=False),
    'chain_silver': dict(az=-60, el=8, dist=0.85, fill=0.88, shadow=False),
    'chain_amethyst': dict(az=-60, el=8, dist=0.85, fill=0.88, shadow=False),
    'chain_tassel': dict(az=-60, el=8, dist=0.85, fill=0.88, shadow=False),
    'chain_dragon': dict(az=62, el=8, dist=0.85, fill=0.88, shadow=False),
    'book_pocket': dict(az=-36, el=24, roll=-8),
    'book_hard': dict(az=-36, el=24, roll=-8),
    'book_dictionary': dict(az=-36, el=24, roll=-8),
    'book_encyclopedia': dict(az=-36, el=24, roll=-8),
    'book_chrysanthemum': dict(az=-34, el=22, roll=-8, fill=0.88),
    'plug_ram': dict(az=-24, el=16, roll=-8),
    'plug_context': dict(az=-30, el=14, roll=-6),
    'plug_thermostat': dict(az=-24, el=12, roll=-6),
    'plug_heatpad': dict(az=-26, el=14, roll=-8),
    'plug_gpu': dict(az=-26, el=18, roll=-8, glow=0.7),
    'plug_boost': dict(az=-24, el=8, roll=-22, glow=0.8),
    'plug_saver': dict(az=-44, el=14, roll=-8, glow=0.7),
    'plug_net': dict(az=-20, el=14, roll=-6, glow=0.6),
    'plug_firewall': dict(az=-26, el=10, roll=-6, glow=0.6),
    'badge_companion': dict(az=-26, el=14, roll=-8, glow=0.6),
    'wear_inner': dict(az=-24, el=44, roll=-6, fill=0.86),
    'wear_sport': dict(az=-20, el=9, roll=-3, fill=0.88),
    'wear_runner': dict(az=-20, el=9, roll=-3, fill=0.88),
    'wear_hoodie': dict(az=-20, el=9, roll=-3, fill=0.88),
    'wear_flame': dict(az=-20, el=9, roll=-3, fill=0.88),
    'wear_raincoat': dict(az=-20, el=9, roll=-3, fill=0.90),
    'wear_windbreaker': dict(az=-20, el=9, roll=-3, fill=0.88),
    'wear_bluelight': dict(az=-20, el=9, roll=-3, fill=0.90, glow=0.7),
}


def load(cache, iid):
    with open(f'{cache}/{iid}.pkl', 'rb') as f:
        return pickle.load(f)


def get_looks(out, look):
    mats = json.loads(open(f'{out}/materials.json', encoding='utf-8').read())
    return R.looks(mats, f'{out}/tex', look)


def direction(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])


def icon(args):
    iid, out, cache, look, fast = args[:5]
    v = dict(az=-30, el=18, roll=0, fill=0.83, dist=5.0)
    v.update(VIEW.get(iid, {}))
    if len(args) > 5:                                  # 试角度用：(覆盖参数, 输出路径)
        v.update(args[5][0])
    sc = R.Scene(get_looks(out, look))
    sc.add(load(cache, iid)['back']).done()
    lo, hi = sc.V.min(0), sc.V.max(0)
    c, size = (lo + hi) / 2, float((hi - lo).max())
    cam = R.Cam(c + direction(v['az'], v['el']) * size * v['dist'] + np.array(v.get('aim', (0, 0, 0))) * size, c + np.array(v.get('aim', (0, 0, 0))) * size, roll=v['roll'])
    n = 512
    pts = sc.V
    if v.get('keep') is not None:                      # 只按主体取景，让细长的挂件稍微出占比框
        pts = pts[v['keep'](pts)]
    cam.fit(pts, n, n, v['fill'])
    ss = 2 if fast else 4
    img = R.render(sc, cam, n, n, ss=ss, line=v.get('line', 2.6), inner=v.get('inner', 1.15), light=v.get('light', (-0.46, 0.62, 0.84)), sm=1024 if fast else 2048, unit=size, glow=v.get('glow', 1.0), crease=v.get('crease', 52), shadow=v.get('shadow', True))
    im = R.to_image(img)
    im.save(args[5][1] if len(args) > 5 else f'{out}/icons/{iid}.png', optimize=not fast)
    return iid


NAMES = dict(
    phone_player=('手机', 1, '初始'), lens_stock=('原装镜头', 1, '初始'), lens_wide=('广角镜头', 2, '30,000'), lens_macro=('微距镜头', 3, '80,000'), lens_tele=('长焦镜头', 4, '180,000'),
    lens_night=('夜视镜头', 5, '350,000'), viewfinder=('取景框', 6, '觉醒'),
    ladle_wood=('木饭勺', 1, '初始'), ladle_steel=('不锈钢饭勺', 2, '25,000'), ladle_large=('大号饭勺', 3, '60,000'), ladle_thermo=('保温饭勺', 4, '150,000'), ladle_whalebone=('鲸骨饭勺', 5, '宝箱'),
    chain_silver=('银链', 1, '初始'), chain_amethyst=('紫水晶链', 2, '40,000'), chain_tassel=('流苏银链', 4, '120,000'), chain_dragon=('龙鳞链', 5, '宝箱'),
    book_pocket=('文库本', 1, '初始'), book_hard=('精装书', 2, '35,000'), book_dictionary=('辞典', 3, '90,000'), book_encyclopedia=('百科全书', 4, '200,000'), book_chrysanthemum=('菊纹皮面书', 5, '剧情'),
    plug_ram=('内存条', 3, '50,000'), plug_context=('长上下文插件', 3, '60,000'), plug_thermostat=('温控插件', 4, '80,000'), plug_heatpad=('散热贴', 2, '40,000'), plug_gpu=('显卡', 4, '委托'), plug_boost=('加速器', 3, '委托'),
    plug_saver=('省电插件', 2, '委托'), plug_net=('联网插件', 5, '宝箱'), plug_firewall=('防火墙插件', 5, '宝箱'), badge_companion=('陪伴生徽章', 1, '初始'),
    wear_inner=('普通内衬', 1, '初始'), wear_sport=('运动外套', 2, '30,000'), wear_runner=('轻量跑步服', 3, '70,000'), wear_hoodie=('加绒卫衣', 3, '70,000'), wear_flame=('阻燃工装', 3, '70,000'),
    wear_raincoat=('绝缘雨衣', 3, '70,000'), wear_windbreaker=('防风夹克', 3, '70,000'), wear_bluelight=('防蓝光外套', 5, '160,000'))
SERIES = [('主角 · 手机镜头', 'phone', '#3FBF7F'), ('DeepSeek · 饭勺', 'ladle', '#2C4A8A'), ('ChatGPT · 链', 'chain', '#8E7FC8'), ('Claude · 书', 'book', '#C4622D'), ('插件', 'plug', '#4A8FD0'), ('外装', 'wear', '#D0708F')]
TIER = {1: '#A9B4C8', 2: '#5FC48C', 3: '#5AA2E8', 4: '#A27BE0', 5: '#F0A93C', 6: '#3FE0A0'}
INK = '#3A3560'


def family(iid):
    return 'phone' if iid.startswith('lens') or iid in ('phone_player', 'viewfinder') else 'plug' if iid == 'badge_companion' else iid.split('_')[0]


# ------------------------------------------------------------------ 小图：目录、白模、夜景共用

def night_lamps(out, iid):
    """catalog.json 里的灯换回 Blender 坐标。"""
    c = json.loads(open(f'{out}/catalog.json', encoding='utf-8').read()).get(iid, {})
    return [((-q['pos'][0], -q['pos'][2], q['pos'][1]), q['color'], q['range'] * 0.8) for q in c.get('lamps', [])]


def thumb(args):
    iid, kind, out, cache, look, fast, n = args
    v = dict(az=-30, el=18, roll=0, fill=0.86, dist=5.0)
    v.update(VIEW.get(iid, {}))
    if kind in ('front', 'side', 'back'):
        v.update(az={'front': 0, 'side': -90, 'back': 180}[kind], el=6, roll=0, dist=5.0, fill=0.90)
        if iid == 'wear_inner':
            v.update(el=64 if kind == 'front' else 8)
    sc = R.Scene(get_looks(out, look))
    sc.add(load(cache, iid)['back']).done()
    lo, hi = sc.V.min(0), sc.V.max(0)
    c, size = (lo + hi) / 2, float((hi - lo).max())
    cam = R.Cam(c + direction(v['az'], v['el']) * size * v['dist'], c, roll=v['roll'])
    cam.fit(sc.V, n, n, v['fill'])
    kw = {}
    if kind == 'white':
        kw = dict(white='#F4F2FA', wire=True, glow=0)
    if kind == 'night':
        kw = dict(mode='night', glow=1.0, lamps=night_lamps(out, iid))
    kw.setdefault('glow', v.get('glow', 1.0) * 0.8)
    img = R.render(sc, cam, n, n, ss=2 if fast else 3, line=1.7, inner=0.9, light=v.get('light', (-0.46, 0.62, 0.84)), sm=1024, unit=size, crease=v.get('crease', 52), **kw)
    R.to_image(img).save(f'{cache}/th_{iid}_{kind}.png')


GLOW = ['lens_macro', 'lens_night', 'viewfinder', 'ladle_thermo', 'ladle_whalebone', 'chain_amethyst', 'chain_dragon', 'book_encyclopedia', 'book_chrysanthemum', 'plug_ram', 'plug_gpu', 'plug_net', 'plug_boost', 'plug_firewall', 'badge_companion', 'wear_bluelight']


def thumb_jobs(ids, out, cache, look, fast):
    n = 200 if fast else 260
    J = [(i, k, out, cache, look, fast, n) for i in ids for k in ('front', 'side', 'back', 'white')]
    return J + [(i, 'night', out, cache, look, fast, 420) for i in GLOW if i in ids]


# ------------------------------------------------------------------ 合影用的道具

def prop(parts):
    from .mesh import gather, bake
    return bake('prop', gather(parts), ao=0.5)


def rotz(d):
    a = math.radians(d)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def rotx(d):
    a = math.radians(d)
    return np.array([[1.0, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def cradle(c0, c1, h, deg, mat, d=.050):
    """书架：底板、两块侧板、一块背板，前面空着让书签垂下来。c0、c1: 两块侧板顶面中心。"""
    from .mesh import cbox
    P = lambda a, b: (.5, .5)
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float)
    m, w = (c0 + c1) / 2, float(np.linalg.norm((c1 - c0)[:2]))
    n = rotz(deg) @ np.array([0, d / 2 - .006, 0])        # 背板往后靠
    q = [cbox(.016, d, h, .002, mat, P).rot('z', deg).move(c[0], c[1], h / 2) for c in (c0, c1)]
    q.append(cbox(w, .008, h - .004, .001, mat, P).rot('z', deg).move(m[0] + n[0], m[1] + n[1], h / 2 - .002))
    q.append(cbox(w + .034, d + .018, .010, .003, mat, P).rot('z', deg).move(m[0], m[1], .005))
    return q


class Shot:
    def __init__(s, out, cache, look, W, H, title, sub, accent, night=False):
        s.night, s.lamps = night, []
        s.out, s.cache, s.W, s.H, s.title, s.sub, s.accent = out, cache, W, H, title, sub, accent
        lk = get_looks(out, look)
        for n, c, sh in (('P_White', '#F6F2FB', '#C2B7DE'), ('P_Velvet', '#8279BE', '#5F5698'), ('P_Body', '#E8E3F1', '#B7ACD9'), ('P_Rail', '#D9DEEE', '#9EA0CC'), ('P_Board', '#E4ECF8', '#B4B8DE'), ('P_Dark', '#6A6396', '#463F74'), ('P_Desk', '#EBCFAE', '#C09FB8'), ('P_Mat', '#8FA6DA', '#7480C4')):
            lk[n] = dict(kind='opaque', color=R.hexf(c), shade=R.hexf(sh), tex=None, alpha=1, night=0, gloss=0.0, rim=0.2, line=0.8)
        s.sc = R.Scene(lk)
        s.labels = []
        s.keep = []

    def box(s, iid):
        V = np.concatenate([a['V'] for a in load(s.cache, iid)['back'].values()])
        return V.min(0), V.max(0)

    def add(s, iid, M=None, t=(0, 0, 0), label=None):
        a = load(s.cache, iid)['back']
        s.sc.add(a, M, t, cast=iid != 'viewfinder')       # 取景框是一片光，不该有影子
        M = np.eye(3) if M is None else M
        V = np.concatenate([q['V'] for q in a.values()]) @ M.T + np.asarray(t, float)
        s.keep.append(V)
        if s.night:
            s.lamps += [(tuple(M @ np.array(p) + np.asarray(t, float)), c, r) for p, c, r in night_lamps(s.out, iid)]
        if label is not None:
            s.labels.append((label, NAMES[iid][0], NAMES[iid][2], TIER[NAMES[iid][1]]))
        return V

    def prop(s, parts):
        s.sc.add(prop(parts))

    def shoot(s, path, eye, aim, fast, fill=0.86, wfill=None, ground=None, shift=0.0, light=(-0.46, 0.62, 0.84), marks=None, pts=None, line=2.2, glow=0.5, **kw):
        W, H = s.W, s.H
        cam = R.Cam(np.array(eye, float), np.array(aim, float))
        cam.fit(np.concatenate(s.keep) if pts is None else np.concatenate(s.keep + [np.array(pts, float)]), W, H, fill, wfill)
        cam.cy += shift * H
        a, b = (R.hexf('#10163A'), R.hexf('#3A2A5C')) if s.night else (R.hexf('#CFE4F8'), R.hexf('#FBE6EF'))
        t = np.linspace(0, 1, H)[:, None, None] ** 1.2
        bg = np.repeat(a * (1 - t) + b * t, W, 1).astype(np.float32)
        if marks:
            im = Image.fromarray((bg * 255).astype(np.uint8))
            marks(ImageDraw.Draw(im), cam)
            bg = np.asarray(im, np.float32) / 255
        img = R.render(s.sc, cam, W, H, ss=1 if fast else 2, light=light, bg=bg, ground=ground, line=line, inner=1.0, sm=2048 if fast else 3072, glow=glow, mode='night' if s.night else 'day', lamps=s.lamps, **kw)
        im = R.to_image(img[..., :3])
        d = ImageDraw.Draw(im)
        k = W / 1920
        d.rounded_rectangle([36 * k, 34 * k, 46 * k, 104 * k], 5, rgb(s.accent))
        d.text((64 * k, 30 * k), s.title, rgb('#EEEAFF' if s.night else INK), font('bold', 40 * k))
        d.text((66 * k, 80 * k), s.sub, rgb('#A9A4D0' if s.night else '#7A74A0'), font('sans', 21 * k))
        for p, nm, sub, col in s.labels:
            x, y, _ = cam.project(np.array([p], float))
            if sub is None:
                d.text((float(x[0]), float(y[0]) + 4), nm, rgb('#FFFFFF'), font('bold', 22 * k), anchor='mt', stroke_width=3, stroke_fill=rgb('#4D5AA6'))
            else:
                pill(d, float(x[0]), float(y[0]), nm, sub, col, k)
        im.save(path, quality=92, subsampling=0)


def pill(d, x, y, nm, sub, col, k=1.0):
    f1, f2 = font('bold', 24 * k), font('sans', 17 * k)
    w = max(d.textlength(nm, f1), d.textlength(sub, f2)) / 2 + 18 * k
    d.rounded_rectangle([x - w, y, x + w, y + 62 * k], 12 * k, rgb('#FFFFFF'), rgb(col), max(1, int(2.4 * k)))
    d.text((x, y + 20 * k), nm, rgb(INK), f1, anchor='mm')
    d.text((x, y + 45 * k), sub, rgb('#8A84AC'), f2, anchor='mm')


def shot_phone(out, cache, path, look, fast):
    from .mesh import cbox, lathe
    from .phone import MOUNT
    s = Shot(out, cache, look, 1920, 1200, '主角 · 手机镜头', '同一部手机夹上六枚镜头，全部按真实尺寸；从初始一路到觉醒', '#3FBF7F')
    P = lambda a, b: (.5, .5)
    M = rotz(-30)
    parts = [cbox(1.02, .02, .66, .008, 'P_Board', P).move(0, .072, -.020)]
    row = [('phone_player', -.350, .165), ('lens_stock', -.120, .165), ('lens_wide', .110, .165), ('lens_macro', .340, .165), ('lens_tele', -.300, -.165), ('lens_night', -.060, -.165), ('viewfinder', .300, -.165)]
    for iid, x, z in row:
        t = np.array([x, 0, z])
        s.add('phone_player', M, t, None if iid != 'phone_player' else (x + .072, -.03, z - .100))
        if iid != 'phone_player':
            s.add(iid, M, t + M @ np.array(MOUNT), (x + .072, -.03, z - .100))
        for q in (-.022, .022):
            c = M @ np.array([q, 0, 0]) + t
            parts.append(lathe([('P_Rail', P), (.0034, -.066), (.0034, .014), (.0056, .0155), (.0056, .0185), (0, .019)], 12, axis='-y').move(c[0], c[1], z - .0862))
    s.prop(parts)
    s.shoot(path, (-.25, -2.6, .30), (0, 0, -.018), fast, fill=.83, pts=[(-.51, .06, .310), (.51, .06, -.350)], shift=.035)


def shot_ladle(out, cache, path, look, fast):
    s = Shot(out, cache, look, 1920, 1200, 'DeepSeek · 饭勺', '60 到 110 厘米，像长柄武器一样拿；左边每格 20 厘米', '#2C4A8A')
    x = -.66
    for iid, dx in (('ladle_wood', .26), ('ladle_steel', .30), ('ladle_large', .34), ('ladle_thermo', .34), ('ladle_whalebone', .3)):
        lo, hi = s.box(iid)
        s.add(iid, rotz(-20), (x, 0, -lo[2]), (x, -.02, -.012))
        x += dx

    def marks(d, cam):
        for i in range(6):
            q = np.array([[-.95, .25, .2 * i], [1.0, .25, .2 * i]])
            X, Y, _ = cam.project(q)
            d.line([(X[0], Y[0]), (X[1], Y[1])], rgb('#FFFFFF'), 3)
            d.text((X[0] + 8, Y[0] - 26), f'{20 * i} cm', rgb('#8D87B2'), font('bold', 20))
    s.shoot(path, (-.12, -6.5, 1.15), (0, 0, .55), fast, fill=.80, ground=dict(z=0, color='#EFE6F4', shade='#B7A8D8', c=(0, 0, 0), fade=3, dark=.5), marks=marks, pts=[(-.90, .25, 1.10), (.86, 0, 0)], shift=.012)


def shot_chain(out, cache, path, look, fast):
    from .mesh import cbox, lathe
    s = Shot(out, cache, look, 1920, 1200, 'ChatGPT · 链', '每条 80 厘米，自然下垂，环环相扣；两端是握环', '#8E7FC8')
    P = lambda a, b: (.5, .5)
    parts = []
    for (iid, x, z) in (('chain_silver', -.64, 0), ('chain_amethyst', .08, 0), ('chain_tassel', -.64, -.47), ('chain_dragon', .08, -.47)):
        s.add(iid, None, (x, -.028, z), (x + .28, -.03, z - (.384 if iid == 'chain_tassel' else .352)))
        for q in (x, x + .56):
            parts.append(lathe([('P_Rail', P), (.0045, -.012), (.0045, .046), (.0085, .048), (.0085, .053), (0, .054)], 12, axis='-y').move(q, 0, z + .012))
    parts.append(cbox(1.52, .02, 1.02, .008, 'P_Velvet', P).move(0, .022, -.40))
    s.prop(parts)
    s.shoot(path, (1.7, -4.3, .10), (0, 0, -.38), fast, fill=.83, wfill=.92, pts=[(-.76, 0, .11), (.76, 0, -.91)], shift=.040)


def shot_book(out, cache, path, look, fast):
    s = Shot(out, cache, look, 1920, 1080, 'Claude · 书', '从巴掌大的文库本到 29 厘米高的百科全书；最后一本书页会漏光', '#C4622D')
    x, parts = -.47, []
    M = rotz(33)
    for iid, w in (('book_pocket', .150), ('book_hard', .195), ('book_dictionary', .215), ('book_encyclopedia', .275), ('book_chrysanthemum', .10)):
        V = np.concatenate([a['V'] for a in load(cache, iid)['back'].values()])
        body = V[np.abs(V[:, 0]) > -1]
        h = {'book_pocket': .148, 'book_hard': .200, 'book_dictionary': .190, 'book_encyclopedia': .290, 'book_chrysanthemum': .250}[iid]
        W_ = {'book_pocket': .105, 'book_hard': .140, 'book_dictionary': .130, 'book_encyclopedia': .220, 'book_chrysanthemum': .180}[iid]
        k = {'book_pocket': .17, 'book_hard': .17, 'book_dictionary': .15, 'book_encyclopedia': .15, 'book_chrysanthemum': .16}[iid]
        t = np.array([x + .04, 0, h / 2 + .082])
        s.add(iid, M, t, (x + .075, -.10, -.006))
        parts += cradle(*(M @ np.array([W_ * (f - k), 0, 0]) + t for f in (.07, .93)), .080, 33, 'P_White')
        x += w
    s.prop(parts)
    s.shoot(path, (-.10, -3.2, .62), (0, 0, .19), fast, fill=.76, wfill=.90, ground=dict(z=0, color='#F6E8E4', shade='#BFA8CE', c=(0, 0, 0), fade=1.6, dark=.5), shift=.010)


def shot_plug(out, cache, path, look, fast):
    from .mesh import cbox, lathe
    s = Shot(out, cache, look, 1920, 1080, '插件', '挂在手机上的小饰物，本体三四厘米，连挂绳不超过六厘米', '#4A8FD0')
    P = lambda a, b: (.5, .5)
    parts = [cbox(.440, .010, .215, .004, 'P_Board', P).move(0, .019, 0)]
    ids = ['badge_companion', 'plug_heatpad', 'plug_saver', 'plug_ram', 'plug_context', 'plug_boost', 'plug_thermostat', 'plug_gpu', 'plug_net', 'plug_firewall']
    for i, iid in enumerate(ids):
        x, z = -.168 + .084 * (i % 5), .092 - .100 * (i // 5)
        a = load(cache, iid)['back']
        V = np.concatenate([q['V'] for q in a.values()])
        top = V[V[:, 2] > V[:, 2].max() - .002].mean(0)
        if iid == 'badge_companion':
            s.add(iid, None, (x, .0035, z - .050), (x, -.02, z - .057))
            continue
        s.add(iid, None, (x - top[0], -.008, z - V[:, 2].max()), (x, -.02, z - .061 if i < 5 else z - .064))
        parts.append(lathe([('P_Rail', P), (.0011, -.016), (.0011, .016), (.0022, .017), (.0022, .019), (0, .0195)], 10, axis='-y').move(x, 0, z - .0024))
    s.prop(parts)
    s.shoot(path, (-.10, -1.5, .10), (0, 0, -.006), fast, fill=.88, pts=[(-.215, 0, .110), (.215, 0, -.107)], shift=.030, line=2.0)


def shot_wear(out, cache, path, look, fast):
    from .mesh import cbox, tube
    from .wear import hang
    s = Shot(out, cache, look, 1920, 1400, '外装', '挂在衣架上，给商店和装备栏用；普通内衬是叠好的', '#D0708F')
    P = lambda a, b: (.5, .5)
    parts = []
    for row, z in ((('wear_sport', 'wear_runner', 'wear_hoodie', 'wear_flame'), 2.17), (('wear_raincoat', 'wear_windbreaker', 'wear_bluelight'), 1.14)):
        for i, iid in enumerate(row):
            x = -1.23 + .82 * i
            h = hang(iid)[2]
            lo, hi = s.box(iid)
            s.add(iid, rotz(-10), (x, 0, z - h), (x + .0, -.10, z - h - .020))
        parts.append(tube([(-1.66, 0, z + .011), (1.66, 0, z + .011)], .011, 12, 'P_Rail', P, name='rail'))
    for x in (-1.66, 1.66):
        parts.append(tube([(x, 0, 0), (x, 0, 2.20)], .016, 12, 'P_Rail', P))
    parts.append(cbox(.46, .40, .52, .01, 'P_White', P).move(1.23, 0, .26))
    s.prop(parts)
    s.add('wear_inner', rotz(-8) @ rotx(52), (1.23, -.06, .665), (1.23, -.24, .40))
    s.shoot(path, (-.5, -11, 1.9), (0, 0, 1.1), fast, fill=.87, ground=dict(z=0, color='#F4E6EE', shade='#BBA9D4', c=(0, 0, 0), fade=5, dark=.45), pts=[(-1.7, 0, -.04), (1.7, 0, 2.2)], shift=.030)


def mannequin(h, handl, handr):
    """白模人偶，只用来对比例。"""
    from .mesh import tube, ellipsoid, cbox, smooth_poly
    k = h / 1.70
    P = lambda a, b: (.5, .5)
    B = 'P_Body'
    q = [ellipsoid(.080, .098, .118, 18, 12, B, P).move(0, 0, 1.582), tube([(0, 0, 1.38), (0, 0, 1.50)], .046, 12, B, P),
         tube([(0, 0, z) for z in (.775, .80, .85, .92, 1.00, 1.08, 1.17, 1.27, 1.35, 1.405, 1.435)],
              [(.030, .040), (.066, .098), (.090, .142), (.095, .155), (.086, .138), (.077, .118), (.084, .128), (.096, .150), (.088, .160), (.060, .115), (.040, .060)], 20, B, P, up=(0, 1, 0))]
    for sd in (-1, 1):
        q.append(tube(smooth_poly([(sd * .070, 0, .96), (sd * .082, 0, .88), (sd * .088, -.006, .66), (sd * .090, -.006, .47), (sd * .092, .004, .28), (sd * .093, .006, .07)], 2, False),
                      [.040, .064, .080, .082, .078, .066, .057, .054, .053, .044, .038], 14, B, P))
        q.append(cbox(.082, .230, .066, .024, B, P).move(sd * .094, -.045, .033))
    for p in q:
        p.scale(k)
    for sd, hd in ((-1, handl), (1, handr)):
        a, c = np.array([sd * .158, 0, 1.375]) * k, np.array(hd, float)
        m = (a + c) / 2 + np.array([sd * .06, .09, -.09]) * k
        q += [tube(smooth_poly([a, a * .5 + m * .5 + np.array([sd * .012, .012, 0]) * k, m, m * .5 + c * .5, c], 3, False), [(.046 - .019 * i / 12) * k for i in range(13)], 12, B, P),
              ellipsoid(.050 * k, .048 * k, .050 * k, 14, 8, B, P).move(*a), ellipsoid(.038 * k, .034 * k, .044 * k, 12, 7, B, P).move(*c)]
    return q


def shot_scale(out, cache, path, look, fast):
    from .phone import MOUNT
    s = Shot(out, cache, look, 1920, 1200, '手持比例', '白色人偶是四位主角的身高：162、151、166、168 厘米；物件都放在 FBX 原点对准手心的位置', '#3FBF7F')
    M = rotz(-14)
    # 主角：手机 + 长焦
    x = -1.10
    hd = np.array([.10, -.30, 1.28])
    s.prop([p.move(x, 0, 0) for p in mannequin(1.62, (-.16, -.24, 1.12), hd)])
    lo, hi = s.box('phone_player')
    t = np.array([x, 0, 0]) + hd + np.array([0, -.03, .02])
    s.add('phone_player', None, t, None)
    s.add('lens_tele', None, t + np.array(MOUNT), (x, -.3, -.03))
    # DeepSeek：大号饭勺
    x = -.38
    hd = np.array([.27, -.16, .93])
    s.prop([p.move(x, 0, 0) for p in mannequin(1.51, (-.24, -.05, .72), hd)])
    s.add('ladle_whalebone', rotz(-8), np.array([x, 0, 0]) + hd + np.array([0, -.03, 0]), (x + .06, -.3, -.03))
    # ChatGPT：龙鳞链拉开在两手之间
    x = .44
    s.prop([p.move(x, 0, 0) for p in mannequin(1.66, (-.28, -.26, 1.22), (.28, -.26, 1.22))])
    s.add('chain_dragon', None, (x - .28, -.30, 1.22), (x, -.3, -.03))
    # Claude：百科全书
    x = 1.16
    hd = np.array([-.10, -.24, 1.10])
    s.prop([p.move(x, 0, 0) for p in mannequin(1.68, hd, (.24, -.05, .80))])
    s.add('book_encyclopedia', rotz(8), np.array([x, 0, 0]) + hd + np.array([0, -.03, 0]), (x, -.3, -.03))

    def marks(d, cam):
        for i in range(0, 4):
            q = np.array([[-1.75, .4, .5 * i], [1.75, .4, .5 * i]])
            X, Y, _ = cam.project(q)
            d.line([(X[0], Y[0]), (X[1], Y[1])], rgb('#FFFFFF'), 3)
            d.text((X[0] + 10, Y[0] - 28), f'{50 * i} cm', rgb('#8D87B2'), font('bold', 20))
    s.shoot(path, (-.4, -10, 1.35), (0, 0, .85), fast, fill=.82, ground=dict(z=0, color='#EFE6F4', shade='#B7A8D8', c=(0, 0, 0), fade=5, dark=.45), marks=marks, pts=[(-1.5, 0, -.10), (1.5, 0, 1.75)], shift=.040)


def shot_hero(out, cache, path, look, fast):
    """第二张夜景：每个系列最高一档的那件摆在一起，只靠自己发光。"""
    from .mesh import cbox, lathe, tube
    from .phone import MOUNT
    s = Shot(out, cache, look, 1920, 1200, '夜里 · 镇店之宝', '四个系列最高一档的武器，只靠自己发光', '#5BFFA8', night=True)
    P = lambda a, b: (.5, .5)
    D = 'P_Dark'
    foot = lambda x, y, r, h: lathe([(D, P), (0, 0), (r, 0), (r, h * .55), (r * .90, h), (0, h)], 28, ang=40).move(x, y, 0)
    parts = []
    # 手机投出取景框
    M, t = rotz(-20), np.array([-.60, -.75, .400])
    s.add('phone_player', M, t)
    s.add('viewfinder', M, t + M @ np.array(MOUNT), (-.60, -.90, -.02))
    c = M @ np.array([-.012, 0, 0]) + t
    parts += [foot(c[0], c[1], .085, .020), tube([(c[0], c[1], .015), (c[0], c[1], t[2] - .090)], .007, 10, D, P), cbox(.040, .026, .012, .003, D, P).rot('z', -20).move(c[0], c[1], t[2] - .0862)]
    # 鲸骨饭勺立在圆座上
    lo, hi = s.box('ladle_whalebone')
    s.add('ladle_whalebone', rotz(-12), (-.215, .10, .034 - lo[2]), (-.215, -.24, -.02))
    parts += [foot(-.215, .10, .150, .034)]
    # 龙鳞链挂在架上
    x, y, z = .115, .10, .860
    s.add('chain_dragon', None, (x, y, z), (x + .53, -.24, -.02))
    for q in (x, x + .56):
        parts.append(lathe([(D, P), (.0045, -.012), (.0045, .046), (.0085, .048), (.0085, .053), (0, .054)], 12, axis='-y').move(q, y + .022, z + .012))
    parts += [tube([(x - .075, y + .036, z + .012), (x + .635, y + .036, z + .012)], .010, 12, D, P)]
    for q in (x - .070, x + .630):
        parts += [tube([(q, y + .036, .010), (q, y + .036, z + .012)], .010, 12, D, P), foot(q, y + .036, .070, .018)]
    # 菊纹皮面书支在矮架上
    M = rotz(28) @ rotx(-10)
    t = np.array([x + .275, -.02, .275])
    s.add('book_chrysanthemum', M, t, None)
    c = [M @ np.array([f, 0, -.128]) + t for f in (-.030, .136)]
    parts += cradle(*c, c[0][2] - .004, 28, D, d=.060)
    s.labels.append(((x + .22, -.24, -.02), NAMES['book_chrysanthemum'][0], NAMES['book_chrysanthemum'][2], TIER[NAMES['book_chrysanthemum'][1]]))
    s.prop(parts)
    s.shoot(path, (-.5, -5.2, 1.15), (0, 0, .48), fast, fill=.80, wfill=.88, ground=dict(z=0, color='#2B2552', shade='#161232', c=(0, 0, 0), fade=1.8, dark=.75), pts=[(-.90, 0, 0), (.86, 0, 1.08), (0, -.9, -.06)], shift=.030, glow=.8)


def shot_top(out, cache, path, look, fast):
    """俯视：包里和书架上的小件全摊在课桌上，同一比例。"""
    from .mesh import cbox
    s = Shot(out, cache, look, 1920, 1200, '俯视 · 摊在课桌上', '同一比例：手机、镜头、取景框、五本书、十枚插件', '#4A90D9')
    P = lambda a, b: (.5, .5)
    lay = rotx(-90)

    def put(iid, x, y, a=0.0, z0=.012):
        """(x, y) 是摊平后的外框中心。"""
        M = rotz(a) @ lay
        V = np.concatenate([q['V'] for q in load(cache, iid)['back'].values()]) @ M.T
        lo, hi = V.min(0), V.max(0)
        s.add(iid, M, (x - (lo[0] + hi[0]) / 2, y - (lo[1] + hi[1]) / 2, z0 - lo[2]))
        s.labels.append(((x, y + lo[1] / 2 - hi[1] / 2 - .004, z0), NAMES[iid][0], None, None))
    for iid, x, y, a in (('book_pocket', -.500, .175, 4), ('book_hard', -.335, .150, -3), ('book_dictionary', -.150, .158, 3), ('book_encyclopedia', .080, .118, -2), ('book_chrysanthemum', .335, .128, 3)):
        put(iid, x, y, a)
    put('phone_player', .515, .165, -5)
    for k, iid in enumerate(('lens_stock', 'lens_wide', 'lens_macro', 'lens_tele', 'lens_night')):
        put(iid, -.505 + .104 * k, -.070, (0, 6, -5, 8, -6)[k])
    put('viewfinder', .215, -.225, -3)
    for k, iid in enumerate(('plug_ram', 'plug_context', 'plug_thermostat', 'plug_heatpad', 'plug_gpu', 'plug_boost', 'plug_saver', 'plug_net', 'plug_firewall', 'badge_companion')):
        if k < 8:
            put(iid, -.480 + .118 * (k % 4), (-.185, -.292)[k // 4], (-4, 5, -3, 6, -5, 4, -4, 3)[k])
        else:
            put(iid, .505, (-.120, -.250)[k - 8], (-6, 4)[k - 8])
    s.prop([cbox(1.28, .82, .024, .006, 'P_Desk', P).move(0, -.020, -.012), cbox(1.20, .74, .012, .004, 'P_Mat', P).move(0, -.020, .006)])
    s.shoot(path, (0, -.30, 4.2), (0, -.020, 0), fast, fill=.87, wfill=.92, pts=[(-.64, -.43, 0), (.64, .39, 0)], shift=.045, line=2.0)


# ------------------------------------------------------------------ 拼图类

def head(d, W, title, sub, y=30):
    d.text((44, y), title, rgb(INK), font('bold', 42))
    d.text((46 + d.textlength(title, font('bold', 42)) + 24, y + 22), sub, rgb('#7A74A0'), font('sans', 21))


def grad_bg(W, H, a='#DCEAF8', b='#FBE8F0'):
    t = np.linspace(0, 1, H)[:, None, None]
    return Image.fromarray(np.repeat(np.array(rgb(a)) * (1 - t) + np.array(rgb(b)) * t, W, 1).astype(np.uint8))


def board_catalog(out, cache, path, look, fast):
    cat = json.loads(open(f'{out}/catalog.json', encoding='utf-8').read())
    ids = [i for i in NAMES if i in cat]
    cols, cw, ch = 4, 560, 246
    H = 110
    blocks = []
    for ttl, fam, col in SERIES:
        q = [i for i in ids if family(i) == fam]
        rows = (len(q) + cols - 1) // cols
        blocks.append((ttl, col, q, H))
        H += 58 + rows * (ch + 14) + 14
    W = 40 + cols * (cw + 14) + 26
    im = grad_bg(W, H + 10)
    d = ImageDraw.Draw(im)
    head(d, W, '目录图', '每件三面：正面 / 左侧 / 背面。尺寸 宽×高×深，单位厘米')
    for ttl, col, q, y in blocks:
        d.rounded_rectangle([40, y + 8, 50, y + 42], 5, rgb(col))
        d.text((62, y + 6), ttl, rgb(INK), font('bold', 28))
        for i, iid in enumerate(q):
            x0, y0 = 40 + (i % cols) * (cw + 14), y + 56 + (i // cols) * (ch + 14)
            d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], 14, rgb('#FFFFFF'), rgb('#D8D4EA'), 2)
            for j, kd in enumerate(('front', 'side', 'back')):
                t = Image.open(f'{cache}/th_{iid}_{kd}.png').resize((176, 176), Image.LANCZOS)
                im.paste(t, (x0 + 10 + j * 182, y0 + 8), t)
            nm, tier, pr = NAMES[iid]
            sz = [v * 100 for v in cat[iid]['size']]
            d.rounded_rectangle([x0 + 12, y0 + 190, x0 + 18, y0 + 234], 3, rgb(TIER[tier]))
            d.text((x0 + 28, y0 + 188), nm, rgb(INK), font('bold', 23))
            d.text((x0 + 28, y0 + 218), iid, rgb('#8A84AC'), font('mono', 15))
            d.text((x0 + cw - 14, y0 + 190), '×'.join(f'{v:.1f}' for v in sz) + ' cm', rgb('#5E5888'), font('bold', 18), anchor='ra')
            d.text((x0 + cw - 14, y0 + 216), f"{cat[iid]['tris']} 面", rgb('#8A84AC'), font('sans', 16), anchor='ra')
    im.save(path, quality=91, subsampling=0)


def board_icons(out, cache, path, look, fast):
    cw = 196
    W, H = 210 + 10 * (cw + 12) + 30, 100 + 6 * (cw + 52) + 20
    im = grad_bg(W, H, '#3B3F6E', '#59507F')
    d = ImageDraw.Draw(im)
    d.text((44, 26), '图标总表', rgb('#FFFFFF'), font('bold', 42))
    d.text((250, 48), 'icons/<id>.png，512×512 透明底；格子颜色只是示意档次', rgb('#C9C4E6'), font('sans', 21))
    for r, (ttl, fam, col) in enumerate(SERIES):
        y = 100 + r * (cw + 52)
        a, b = ttl.split(' · ') if ' · ' in ttl else ('', ttl)
        d.rounded_rectangle([30, y + 6, 40, y + cw - 6], 5, rgb(col))
        d.text((54, y + cw / 2 - 34), a or b, rgb('#FFFFFF'), font('bold', 28))
        d.text((54, y + cw / 2 + 4), b if a else '', rgb('#C9C4E6'), font('bold', 24))
        for i, iid in enumerate([q for q in NAMES if family(q) == fam]):
            x = 210 + i * (cw + 12)
            nm, tier, _ = NAMES[iid]
            c = rgb(TIER[tier])
            t = np.linspace(0, 1, cw)[:, None, None]
            base = np.array(rgb('#F3F1FB')) * (1 - t) + (np.array(c) * .45 + np.array(rgb('#F3F1FB')) * .55) * t
            sl = Image.fromarray(np.repeat(base, cw, 1).astype(np.uint8))
            mk = Image.new('L', (cw * 3, cw * 3), 0)
            ImageDraw.Draw(mk).rounded_rectangle([0, 0, cw * 3 - 1, cw * 3 - 1], 54, 255)
            im.paste(sl, (x, y), mk.resize((cw, cw), Image.LANCZOS))
            d.rounded_rectangle([x, y, x + cw - 1, y + cw - 1], 18, None, c, 4)
            ic = Image.open(f'{out}/icons/{iid}.png').resize((cw - 10, cw - 10), Image.LANCZOS)
            im.paste(ic, (x + 5, y + 5), ic)
            d.text((x + cw / 2, y + cw + 20), nm, rgb('#FFFFFF'), font('bold', 21), anchor='mm')
    im.save(path, quality=92, subsampling=0)


def board_grid(out, cache, path, kind, title, sub, ids, cols, cell, a, b, ink, dimc):
    rows = (len(ids) + cols - 1) // cols
    W, H = 40 + cols * cell + 40, 110 + rows * (cell + 40) + 20
    im = grad_bg(W, H, a, b)
    d = ImageDraw.Draw(im)
    d.text((44, 28), title, rgb(ink), font('bold', 42))
    d.text((44 + d.textlength(title, font('bold', 42)) + 24, 50), sub, rgb(dimc), font('sans', 21))
    for i, iid in enumerate(ids):
        x, y = 40 + (i % cols) * cell, 110 + (i // cols) * (cell + 40)
        t = Image.open(f'{cache}/th_{iid}_{kind}.png').resize((cell - 12, cell - 12), Image.LANCZOS)
        im.paste(t, (x + 6, y), t)
        d.text((x + cell / 2, y + cell + 6), NAMES[iid][0], rgb(ink), font('bold', 19), anchor='mm')
    im.save(path, quality=92, subsampling=0)


PREVIEWS = ['catalog', 'icons', 'group_phone', 'group_ladle', 'group_chain', 'group_book', 'group_plug', 'group_wear', 'scale', 'top', 'hero', 'night', 'white']


def preview(args):
    name, out, cache, pdir, look, fast = args
    import sys
    sys.path[:] = [p for p in sys.path if '/bpy/' not in p]
    import bpy  # noqa: F401  道具用到 mathutils
    path = f'{pdir}/{name}.jpg'
    if name == 'catalog':
        board_catalog(out, cache, path, look, fast)
    elif name == 'icons':
        board_icons(out, cache, path, look, fast)
    elif name == 'night':
        board_grid(out, cache, path, 'night', '夜里', '只留自发光和自带的小灯', GLOW, 8, 270, '#141A3C', '#2A2350', '#E9E6FF', '#A9A4D0')
    elif name == 'white':
        board_grid(out, cache, path, 'white', '白模', '同一批 FBX 去掉贴图，叠上三角线', list(NAMES), 10, 220, '#E6ECF6', '#EFE9F6', INK, '#7A74A0')
    else:
        dict(group_phone=shot_phone, group_ladle=shot_ladle, group_chain=shot_chain, group_book=shot_book, group_plug=shot_plug, group_wear=shot_wear, scale=shot_scale, top=shot_top, hero=shot_hero)[name](out, cache, path, look, fast)
    return name


def sheet(ids, out, path, cols=6, cell=256, bg='#DDE3F0', names=True):
    """联系表：棋盘浅底，方便看描边和透明边。"""
    rows = (len(ids) + cols - 1) // cols
    W = Image.new('RGB', (cols * cell, rows * cell), rgb(bg))
    d = ImageDraw.Draw(W)
    for i, n in enumerate(ids):
        x, y = (i % cols) * cell, (i // cols) * cell
        if (i // cols + i) % 2:
            d.rectangle([x, y, x + cell, y + cell], rgb('#CED6E8'))
        im = Image.open(f'{out}/icons/{n}.png').resize((cell, cell), Image.LANCZOS)
        W.paste(im, (x, y), im)
        if names:
            d.text((x + 6, y + 4), n, (90, 90, 120), font('sans', 13))
    W.save(path, quality=90)
