"""把各个模块拼成整个教学区：返回静态网格、活动件、碰撞体、布局。"""
import numpy as np
import block
import dress
import gate
import ground
import hall
import roof
import yard
from data import Col, Lay
from kit import Geo

KEY = 'campus_main'
SEED = 20260407
PARTS = ('ground', 'gate', 'hall', 'yard', 'block', 'roof', 'dress')


def feet():
    """楼脚线：地面沿着这些线加密，环境光遮蔽才有顶点可落。"""
    r = ground.rect; return [r(-33, -12.4, 33, 14), block.OUT, r(-79.6, -73, 87, 73)[::-1], r(8.6, -68.2, 12.2, -65.0), r(-26.6, 24.3, -23.5, 32.9), r(-60.4, 20.4, -55, 29.4), r(73.2, 61.2, 78.8, 64.8), [(ground.FX+4.36*np.cos(a), ground.FY+4.36*np.sin(a)) for a in np.linspace(0, np.pi*2, 25)[:-1]], [(ground.SAK[0]+3.4*np.cos(a), ground.SAK[1]+3.4*np.sin(a)) for a in np.linspace(0, np.pi*2, 21)[:-1]]]


def assemble(L, only=None):
    """每个模块自己一份随机流，改一处不会牵动别处。"""
    g, col, lay, A, count = Geo(), Col(), Lay(KEY), {}, {}; R = {k: np.random.default_rng([SEED, i]) for i, k in enumerate(PARTS)}
    def run(k, f):
        if only and k not in only: return None
        n = g.tri_count(); r = f(R[k]); count[k] = g.tri_count()-n; return r
    sl = [lambda x, y: 3.3]

    def do_ground(r):
        ground.ground(g, L, r, feet()); ground.ground_details(g, L, r); sl[0] = ground.slope(g, col, L, r); ground.boundary(g, col, L, r); ground.verge(g, L, r, lambda x, y: x < -79 or (-61 < x < -54.5 and 20 < y < 30) or (abs(x-76) < 4 and abs(y-63) < 3) or (8 < x < 13 and -69 < y < -64) or np.hypot(x-52, y+4.55) < 1.45 or (x < -53.6 and y > 58.4 and y < 71) or (15 < x < 32 and -28 < y < -23.6) or abs(np.hypot(x-ground.FX, y-ground.FY)-14) < 1.6, dress.CHERRY+dress.GREEN+dress.GINKGO)
        col.quad((-87, -73, .12), (87, -73, .12), (87, 73, .12), (-87, 73, .12))
    run('ground', do_ground); run('gate', lambda r: gate.build(g, col, L, r, A, lay)); lamps = []; run('hall', lambda r: hall.build(g, col, L, r, A, lamps)); [lay.lamp(l['pos'], l['color'], l['range'], l['kind']) for l in lamps]
    lay.door('library', '图书馆', (-15.5, -5.74, hall.T), 180, 2.1)
    for d, ax in (('S', (0, 0, -1)), ('N', (0, 0, 1)), ('E', (1, 0, 0)), ('W', (-1, 0, 0))): lay.mover(f'A_ClockHour_{d}', 'turn', ax, 360, 43200, 'loop'); lay.mover(f'A_ClockMinute_{d}', 'turn', ax, 360, 3600, 'loop')
    run('yard', lambda r: yard.build(g, col, L, r, A, lay)); run('block', lambda r: block.build(g, col, L, r, A, lay)); run('roof', lambda r: roof.build(g, col, L, r, A, lay)); run('dress', lambda r: dress.build(g, col, L, r, lay, sl[0]))
    od = ['gate', 'courtyard', 'rooftop', 'east', 'library', 'corridor_2f', 'infirmary']; lay.d['spawns'].sort(key=lambda q: od.index(q['id']))          # 校门排第一，当默认出生点
    return g, A, col, lay, count
