"""看图用：组装（或读 .cache 里烘好的数组）→ 人眼高度渲染。

    python render.py --views spawn,nave --size 960x540 --out DIR [--night] [--clay] [--samples 8]
    python render.py --list
"""
import os
import sys
import time
import build                                                              # 先导入它：PYTHONHASHSEED、路径都在里面
import bpy
import numpy as np
import toon
H = 3.84; H2 = 2 * H
# 名字: (站位 x, y, 脚下 z), (看向 x, y, z)；眼高 1.6 米
VIEWS = dict(
    spawn=((0, 1.9, 0), (0, 40, 7.5)), ticket_a=((-4.6, 9.4, 0), (-11.6, 2.2, 1.7)), belts=((-26.4, 9.9, 0), (-60, 9.4, 2.4)), belts2=((-59.4, 15.6, 0), (-30, 16.8, 2.2)), lounge=((-55.6, 21.4, 0), (-61.5, 40, 2.4)), forms=((-20.4, 28.8, 0), (-42, 35.4, 2.0)), clock_side=((-8.2, 29.6, 0), (2, 26, 12)), bridge=((-1.6, 15.2, 0), (1.5, 40, 6.5)),
    east_arc=((62.2, 8.2, 0), (63.2, 40, 4.2)), calling=((22.2, 15.2, 0), (37, 31, 3.2)), vip=((15.4, 15.6, 0), (10.4, 38, 1.8)), gate_c=((14.6, 41.4, 0), (8.2, 47, 3.4)),
    nave=((0.8, 48.2, 0), (-0.6, 90, 9.5)), nave_back=((-2.6, 84.0, 0), (1.5, 48, 7)), nave_side=((3.6, 62, 0), (-6.6, 57.5, 4.2)), sort=((-21.4, 55.6, 0), (-31.6, 68, 2.2)), ticket_d=((-20.2, 70.4, 0), (-14.6, 69.3, 1.6)), archive=((15.4, 70.8, 0), (22.0, 61.5, 3.4)), stair_e=((60.6, 90.0, 0), (63.4, 76, 6)), canyon=((47.0, 56.6, H2), (36.5, 70.0, 3.0)),
    bridge1=((51.4, 69.3, H2), (24, 69.3, 6.4)), upper_w=((-14.0, 50.6, H2), (-60, 48.2, 9.2)), fall=((-20.7, 52.2, H2), (-44, 79, 11.2)), island=((-48.4, 60.6, H2), (-46.0, 79, 12.5)), fall_back=((-37.0, 84.2, H), (-47.5, 78, 6.0)), mirror=((-62.0, 87.4, H), (-14, 91.6, 5.8)), mirror6=((-25.4, 86.4, H), (-23.6, 92.4, H + 2.1)), skywalk=((-4.6, 69.3, H2), (24, 69.4, 8.6)), overlook=((-27.6, 47.6, H2), (-36, 28, 1.0)),
    court=((1.2, 86.2, .3), (0, 112, 13.0)), lane_w=((-25.0, 96.6, H), (-62, 95, 6)), pergola=((-61.6, 128.4, H), (-22, 129.4, 8.2)), garden_w=((-49.0, 106.2, H), (-49.6, 120, 9.2)), stele=((-28.4, 116.2, H), (-35.0, 121.8, 6.2)), garden_e=((49.0, 107.4, H), (49.8, 120, 9.4)), crack=((30.4, 103.6, H), (32.6, 122, 6.2)), lane_e=((60.8, 98.0, H), (63.4, 126, 6.2)), boss=((0.6, 104.8, H), (-0.4, 118, 15.5)), boss2=((9.8, 107.6, H), (-3.4, 124, 11.5)))


def look(name, eye=1.6): p, t = VIEWS[name]; return (p[0], p[1], p[2] + eye), t


FINAL = ('spawn', 'lounge', 'calling', 'nave', 'fall', 'mirror6', 'garden_w', 'boss')
NIGHT = ('nave', 'boss')
TOP = ((-17., -33., 86.), (0., 60., -3.))                                  # 俯瞰全图
CLAY = 'calling'


def main(a):
    """终稿预览：白天 8 张、夜景 2 张、俯视 1 张、白模 1 张，1280×720，每像素 9 个采样，四个进程一起画。"""
    import multiprocessing as mp
    import look as lk
    out = build.ART / 'preview'; out.mkdir(parents=True, exist_ok=True); t = time.time(); lk._t = lk.tracer(); q = (1280, 720, 3)
    jobs = [('top', (TOP, *q, False, False)), ('clay', (CLAY, *q, False, True))] + [('day_%d_%s' % (i + 1, v), (v, *q, False, False)) for i, v in enumerate(FINAL)] + [('night_%d_%s' % (i + 1, v), (v, *q, True, False)) for i, v in enumerate(NIGHT)]
    with mp.get_context('fork').Pool(4) as p: r = p.map(lk._shot, [j for _, j in jobs], chunksize=1)
    [p.unlink() for p in out.glob('*.jpg')]
    for (n, _), (_, im, _) in zip(jobs, r): im.save(out / (n + '.jpg'), quality=90)
    print('预览 %d 张 %.1f 秒' % (len(r), time.time() - t))


if __name__ == '__main__': main(sys.argv[1:])
