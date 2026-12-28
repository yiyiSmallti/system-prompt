"""预览图：白天人眼高度 8 张、夜景 2 张、俯视 1 张、白模 1 张。公共道具用同尺寸简模顶替。"""
import os, pickle
import numpy as np
import plan as PL

bs, H2 = PL.bs, PL.H2
CAM = {  # 名字: (模式, 机位, 看向, 视角)
    'day_1_gate': ('day', (84.8, 1.0, 1.72), (64, -2.9, 4.0), 76), 'day_2_plaza': ('day', (17.6, -3.0, 1.6), (4.4, 6.6, 3.1), 66), 'day_3_ramen': ('day', (1.2, 12.2, 1.6), (-7.6, 19.0, 3.4), 64), 'day_4_bridge': ('day', (.9, -15.6, 1.65), (-3.7, -3.5, 1.15), 62),
    'day_5_overlook': ('day', (*bs(6.2, 8.4), H2 + 1.95), (3.0, 8.6, 1.7), 66), 'day_6_clockshop': ('day', (-6.0, 32.9, 1.65), (1.6, 28.2, 3.8), 70), 'day_7_stairs': ('day', (*bs(21.8, .4), H2 + 1.75), (-3.0, 2.5, 1.4), 62), 'day_8_catdeck': ('day', (14.26, 19.8, 8.0), (6.6, 6.2, 2.8), 70),
    'night_1_plaza': ('night', (17.6, -3.0, 1.6), (4.4, 6.6, 3.1), 66), 'night_2_overlook': ('night', (*bs(6.2, 8.4), H2 + 1.95), (3.0, 8.6, 1.7), 66),
    'top': ('day', (0, 0, 120), (0, .001, 0), 'ortho'), 'clay': ('clay', (62, -58, 46), (2, 2, 0), 52)}


def batches(names=None):
    names = names or list(CAM); d = [n for n in names if CAM[n][0] == 'day']; o = [[n for n in names if CAM[n][0] == 'night'], [n for n in names if CAM[n][0] == 'clay']]; h = (len(d) + 1) // 2; return [b for b in (d[:h], d[h:], *o) if b]


def run(work, tex, out, names):
    import bl, cyc, proxy, mat; from PIL import Image
    mat.load(f'{work}/uv.json'); D = pickle.load(open(f'{work}/model.pkl', 'rb')); mode = CAM[names[0]][0]; N = D['near']; bl.reset(); cyc.setup(mode, (1280, 720)); m = cyc.materials(tex, mode); k = np.ones(len(N['F']), bool); V, F, _ = bl.compact(N['V'], N['F']); bl.mesh('Town', V, F, N['UV'], N['MI'], N['SM'], N['COL'], m, bl.normals_of(V, F, N['SM'], N['MI'], mat.NAMES.index('M_OT_Leaf'))); pg, pl = proxy.build(D['L_']); bl.from_geo(pg, m, 'Props')
    if mode == 'night': [cyc.lamp(tuple(l['p']), l['color'], l['range']) for l in D['L_'].lamps]; [cyc.lamp(tuple(p), c, r, w) for p, c, r, w in pl]
    else: cyc.sun(205, 46)
    for n in names:
        _, p, q, f = CAM[n]; cam = bl.ortho(p, q, 150 * 16 / 9, n) if f == 'ortho' else bl.camera(p, q, f, n); png = f'{work}/{n}.png'; cyc.shoot(cam, png); Image.open(png).convert('RGB').save(f'{out}/{n}.jpg', quality=90, optimize=True); os.remove(png); print('出图', n, flush=True)
