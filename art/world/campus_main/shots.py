"""预览图。公共道具和校外的城市、海、岛是替身，只出现在预览里，不进交付网格。"""
from pathlib import Path
import numpy as np
import preview as V
import stage
import textures as T
from kit import flatten, shift, Geo

HERE = Path(__file__).resolve().parent
# 名字: (机位, 看向, 视角, 模式)；坐标是 Blender 坐标，人眼高 1.6 到 1.7 米
FINAL = {
    'day_01_gate': ((1.6, -83.2, 1.6), (-.4, -60, 4.9), 52, 'day'),
    'day_02_avenue': ((-2.6, -66.5, 1.6), (.9, -30, 5.6), 58, 'day'),
    'day_03_fountain': ((-13.0, -40.0, 1.7), (4, -12, 6.0), 60, 'day'),
    'day_04_passage': ((0, -10.6, 2.2), (0, 6, 3.4), 66, 'day'),
    'day_05_courtyard': ((12.6, 17.4, 1.7), (-3.4, 36, 4.9), 62, 'day'),
    'day_06_teaching': ((52, 34, 1.7), (14, 48, 6), 60, 'day'),
    'day_07_rooftop': ((2.4, 50.4, 17.0), (-3, 20, 14.9), 52, 'day'),
    'day_08_watertank': ((6, 51.5, 17.0), (15, 45.5, 17.8), 62, 'day'),
    'night_01_hall': ((3.0, -47.4, 1.7), (-.6, 0, 9.4), 54, 'night'),
    'night_02_teaching': ((30, 30, 1.7), (10, 44, 6), 60, 'night'),
    'top': ((0, 0, 150), (0, 0, 0), 50, 'day', {'top': (134, 75.4)}),
    'white': ((60, -78, 52), (-3, 0, 2), 50, 'white'),
}


def viewer(L, F, anim, lay, tex, props=True, city=True):
    """anim: {名字: (三角面字典, 转轴)}。返回能拍照的 Viewer。"""
    ms = [F]
    for f, p in anim.values(): q = dict(f); q['P'] = f['P']+np.asarray(p, f['P'].dtype); ms.append(q)
    mats = dict(T.MATERIALS)
    if props: ms.append(V.with_ao(flatten(stage.props(L, lay['props']))))
    if city:
        c, sea = stage.city(L); f = V.with_ao(flatten(c)); f['shadow'] = False; ms.append(f); f = V.with_ao(flatten(sea)); f['shadow'] = False; f['M'] = np.array(['P_Sea']*len(f['M']), dtype=object); ms.append(f); mats['P_Sea'] = dict(kind='sea', color='#FFFFFF', shade='#C0C8E8')
    lamps = [dict(pos=(l['pos'][0], l['pos'][2], l['pos'][1]), color=l['color'], range=l['range'], kind=l['kind']) for l in lay['lamps']]; return V.Viewer(ms, mats, tex, lamps)


def final(b, out=HERE/'preview'):
    out.mkdir(exist_ok=True); v = viewer(b['L'], b['F'], b['anim'], b['lay'].d, b['tex'])
    for n, (e, t, f, m, *k) in FINAL.items(): v.shot(e, t, f, mode=m, **(k[0] if k else {})).convert('RGB').save(out/f'{n}.jpg', quality=90)
