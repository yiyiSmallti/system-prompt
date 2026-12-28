"""静默书库：总装。按顺序调用各区的搭建函数，返回 World（网格缓冲、碰撞体、灯、机关、布局点）。"""
import math
import numpy as np
import level as L
import kit as K
from kit import facing
import world as W
from world import World, R, portal, leaves, sliding_shelf, lever, term, note_stand, beacon, yaw_of, MOON, WARM

# 字条和宝箱贴着死路尽头的墙：id → (格, 墙的方向)
NOTE_AT = {'note1': ((1, 1), 'S'), 'note2': ((2, 9), 'E'), 'note3': ((7, 8), 'E'), 'note4': ((16, 1), 'W'), 'note6': ((11, 6), 'S'), 'note7': ((17, 17), 'E'), 'note8': ((2, 18), 'E'), 'note9': ((3, 18), 'W'), 'note10': ((8, 6), 'N')}
CHEST_AT = {'chest01': ((3, 1), 'W'), 'chest02': ((6, 1), 'W'), 'chest03': ((2, 7), 'W'), 'chest04': ((5, 8), 'W'), 'chest05': ((6, 6), 'N'), 'chest06': ((11, 1), 'N'), 'chest07': ((11, 7), 'E'), 'chest10': ((13, 11), 'S'), 'chest11': ((13, 13), 'S'), 'chest12': ((15, 16), 'S'), 'chest13': ((1, 11), 'W'), 'chest14': ((6, 18), 'N')}
ENDS = {'note1': 'window', 'note2': 'clock', 'note3': 'board', 'note4': 'window', 'note6': 'window', 'note7': 'window', 'note8': 'window', 'note9': 'clock', 'note10': 'window',
        'chest01': 'board', 'chest02': 'clock', 'chest03': 'window', 'chest04': 'window', 'chest05': 'clock', 'chest06': 'window', 'chest10': 'window', 'chest11': 'board', 'chest12': 'window', 'chest13': 'window', 'chest14': 'window'}

def edge_frame(a, b):
    """两格交界处，z 朝 a。"""
    ax, ay, bx, by = L.cx(a[0]), L.cy(a[1]), L.cx(b[0]), L.cy(b[1]); return facing((ax + bx) / 2, (ay + by) / 2, L.floor_z(a), math.degrees(math.atan2(ax - bx, ay - by)))

def prepare(w):
    w.plain |= {((1, 6), 'E'), ((1, 4), 'S'), ((12, 11), 'W'), ((9, 2), 'W'), ((18, 18), 'N'), ((7, 3), 'N'), ((7, 3), 'E'), ((14, 15), 'W')}
    w.busy |= {(1, 4), (1, 6), (1, 5), (12, 10), (12, 11), (9, 2), (18, 18), (7, 3), (10, 4), (15, 1), (14, 15)}
    for k, (cell, d) in list(NOTE_AT.items()) + list(CHEST_AT.items()):
        w.busy.add(cell)
        if k in ENDS: w.niche[(cell, d)] = ENDS[k]
        else: w.plain.add((cell, d))
    W.pick_niches(w)

def openings(w):
    P = lambda a, b, **k: portal(w, edge_frame(a, b), key=(a, b), **k)
    P((8, 0), (7, 0), sign='z1'); P((5, 5), (4, 5), top=10.0); P((3, 7), (3, 6), top=10.0); P((1, 5), (2, 5), top=10.0); P((9, 4), (10, 4), top=9.0); P((15, 2), (15, 1), style='cards', top=9.0)
    P((9, 1), (9, 2), sign='short', back='short'); P((11, 2), (12, 2), style='cards', sign='z2'); P((11, 5), (12, 5), style='cards', sign='short', back='short'); P((15, 2), (15, 3), style='cards')
    P((12, 10), (11, 10), style='night'); P((7, 10), (6, 10), style='night')
    for a, b in (((6, 14), (5, 14)), ((3, 11), (3, 12)), ((3, 17), (3, 16)), ((0, 14), (1, 14))): P(a, b, style='night', top=13.5)
    leaves(w, 'gate1', edge_frame((11, 2), (12, 2))); leaves(w, 'short1', edge_frame((9, 1), (9, 2))); leaves(w, 'short2', edge_frame((11, 5), (12, 5)))
    F = edge_frame((1, 5), (2, 5)); sliding_shelf(w, 'shelf1', F, 1 if F.x[1] > 0 else -1)
    F = edge_frame((12, 10), (11, 10)); sliding_shelf(w, 'shelf3', F, 1 if F.x[1] > 0 else -1, style='night')

def devices(w):
    lever(w, 'lever1', w.frame((1, 4), 'S').at(0, 0, .68)); lever(w, 'lever3', w.frame((18, 18), 'N').at(0, 0, .68)); lever(w, 'open1', w.frame((9, 2), 'W').at(0, 0, .68)); lever(w, 'open2', facing(18.18, 31.5, 0, 90))
    beacon(w, 'beacon_1a', L.cx(7) + 1.8, L.cy(3) + 1.8, 0); beacon(w, 'beacon_1b', 7.6, 31.5, 0); beacon(w, 'beacon_2a', 42.0, 10.0, 0); beacon(w, 'beacon_2b', 25.6, 29.2, 0); beacon(w, 'beacon_3a', L.cx(14) - 1.9, L.cy(15), 8); beacon(w, 'beacon_3b', 5.4, 88.5, 8)
    for nid, (cell, d) in NOTE_AT.items(): note_stand(w, nid, w.frame(cell, d).at(0, 0, 1.75))
    note_stand(w, 'note0', facing(-9.0, 10.6, 0, 110))
    w.chest = {}
    for cid, (cell, d) in CHEST_AT.items(): F = w.frame(cell, d); w.chest[cid] = (F.p(0, 0, 1.75), yaw_of(F.d(0, 0, 1)))

def build(atlas, parts=('one', 'two', 'three')):
    w = World(atlas); prepare(w); W.lobby(w); W.dome_hall(w); W.corridors(w); W.piers(w); W.arches(w); W.carpets(w); W.grand_stairs(w); openings(w); devices(w); W.dress(w)
    if 'two' in parts: import tower; tower.build(w)
    if 'three' in parts: import garden; garden.build(w)
    W.wall_colliders(w)
    if len(parts) == 3: import layout; layout.finish(w)
    return w

def world_lamps(w): return [(x, y, z, r, tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))) for x, y, z, r, c, _k in w.lamps]
