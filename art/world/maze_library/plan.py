"""静默书库：平面图 preview/plan.png。地面形状来自交付的碰撞体（能走到哪就画到哪），路线、机关、宝箱来自 layout.json。"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
KEY = 'maze_library'; OUT = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World' / KEY
import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import nav
import verify as V

S = 18; X0, X1, Y0, Y1 = -70, 70, -4, 136; SIDE = 1010; TOPM = 210                      # 每米 18 像素（两倍抗锯齿后 9）
PAPER, INK, WALNUT, ORANGE, GOLD, WINE, NAVY, CREAM = '#F6EBD6', '#4A3428', '#7A5640', '#C4622D', '#C9A24A', '#7E2A3C', '#2B4A78', '#FFF9EC'
FLOOR = {1: '#EAD0A6', 2: '#A9C0DC', 3: '#CBC4B4'}
FONT = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
def font(n): return ImageFont.truetype(FONT, n, index=next(i for i in range(9) if ImageFont.truetype(FONT, 20, index=i).getname()[0].endswith('SC')))
def px(p, ox=0, oy=0, s=S): return (ox + (p[0] - X0) * s, oy + (Y1 - p[1]) * s)

def main():
    lay = json.loads((OUT / 'layout.json').read_text(encoding='utf-8')); rep = json.loads((HERE / 'report.json').read_text(encoding='utf-8')); col, _ = V.load_fbx(OUT / f'{KEY}_col.fbx'); st = col['C_static']; G = nav.Grid(st['v'][st['t']]); lab = G.labels(); reach = lab == lab[G.near(V.B(lay['spawns'][0]['pos']))[0]]; P = [V.B(p) for p in lay['walk']['nodes']]; path = [P[i] for i in rep['numbers']['main_nodes']]
    W, H = (X1 - X0) * S + SIDE, (Y1 - Y0) * S + TOPM; im = Image.new('RGB', (W, H), PAPER); d = ImageDraw.Draw(im); f = {n: font(n) for n in (26, 30, 34, 40, 48, 60, 104)}
    xy, z = G.xy[reach], G.z[reach]; low = z < -4.2
    def tint(x, y, h): k = 1 if x < 17.6 and y < 70 else 3 if y >= 70 else 2; t = 0 if k != 2 else max(-1, min(1, h / 8)); return tuple(max(0, min(255, int(int(FLOOR[k][i:i + 2], 16) + t * 34))) for i in (1, 3, 5))
    def rooms(sel, ox, oy, s):
        """能站人的格子往外长 0.4 米，就是地面的样子；外面再描一圈胡桃木的墙。"""
        w_, h_ = int((X1 - X0) * s), int((Y1 - Y0) * s); m, wall = Image.new('L', (w_, h_), 0), Image.new('L', (w_, h_), 0); q, o = ImageDraw.Draw(m), ImageDraw.Draw(wall); c = Image.new('RGB', (w_, h_), PAPER); e = ImageDraw.Draw(c); r = .57 * s; R = r + .45 * s
        o_ = np.argsort(z[sel], kind='stable')
        for p, h in zip(xy[sel][o_].tolist(), z[sel][o_].tolist()):
            x, y = px(p, 0, 0, s); q.rectangle((x - r, y - r, x + r, y + r), fill=255); o.rectangle((x - R, y - R, x + R, y + R), fill=255); e.rectangle((x - r, y - r, x + r, y + r), fill=tint(*p, h))
        im.paste(Image.new('RGB', m.size, WALNUT), (int(ox), int(oy)), wall); im.paste(c, (int(ox), int(oy)), m)
    rooms(~low, 0, TOPM, S); at = lambda p: px(p, 0, TOPM)
    # 井底小图
    bx, by = (X1 - X0) * S + 40, 1530; wx = lambda p: (bx + 40 + (p[0] - 17) * 17.6, by + 96 + (69.5 - p[1]) * 17.6); d.rounded_rectangle((bx - 6, by - 6, bx + 930, by + 990), 24, fill=CREAM, outline=WALNUT, width=5); d.text((bx + 34, by + 22), '井底与环沟（-8 米，在二区正下方）', font=f[40], fill=NAVY); k = 17.6 * .57
    [d.rectangle((wx(p)[0] - r, wx(p)[1] - r, wx(p)[0] + r, wx(p)[1] + r), fill=c) for r, c in ((k + 8, WALNUT), (k, '#7F9CC6')) for p in xy[low]]
    # 主路线
    def route(pts, f_, w=13):
        q = [f_(p) for p in pts]; d.line(q, fill=CREAM, width=w + 10, joint='curve'); d.line(q, fill=ORANGE, width=w, joint='curve'); left = 60.0
        for a, b in zip(q, q[1:]):
            l = math.dist(a, b); t = left
            while t < l: x, y = a[0] + (b[0] - a[0]) * t / l, a[1] + (b[1] - a[1]) * t / l; u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l); d.polygon([(x + u[0] * 20, y + u[1] * 20), (x - u[0] * 12 - u[1] * 17, y - u[1] * 12 + u[0] * 17), (x - u[0] * 12 + u[1] * 17, y - u[1] * 12 - u[0] * 17)], fill=ORANGE, outline=CREAM); t += 250
            left = t - l
    runs = []; cur = [path[0]]; lo = path[0][2] < -4.2
    for p in path[1:]:
        if (p[2] < -4.2) != lo: cur.append(p); runs.append((lo, cur)); cur = [cur[-2], p]; lo = p[2] < -4.2
        else: cur.append(p)
    runs.append((lo, cur)); [route(c, wx if l else at) for l, c in runs]
    # 图标
    def tag(q, t, c, r=25, fn=30, fg=CREAM): d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c, outline=CREAM, width=4); d.text(q, t, font=f[fn], fill=fg, anchor='mm')
    spot = lambda p: (wx if p[1] < -4.2 else at)(V.B(p)); num = lambda s: ''.join(ch for ch in s if ch.isdigit())
    for g in lay['gates']: a, b = (P[i] for i in g['edge']); fn = wx if min(a[2], b[2]) < -4.2 else at; a, b = fn(a), fn(b); c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); u = (b[1] - a[1], a[0] - b[0]); l = math.hypot(*u) or 1; u = (u[0] / l * 46, u[1] / l * 46); d.line((c[0] - u[0], c[1] - u[1], c[0] + u[0], c[1] + u[1]), fill=CREAM, width=26); d.line((c[0] - u[0], c[1] - u[1], c[0] + u[0], c[1] + u[1]), fill={'shelf': INK, 'gate': GOLD, 'short': '#3E8E63'}[g['kind']], width=16)
    for c in lay['chests']: x, y = spot(c['pos']); r = 19; d.rounded_rectangle((x - r, y - r * .8, x + r, y + r * .8), 6, fill=GOLD, outline=INK, width=4); d.text((x, y), str(c['tier']), font=f[26], fill=INK, anchor='mm')
    for n in lay['notes']: x, y = spot(n['pos']); r = 20; d.rectangle((x - r * .8, y - r, x + r * .8, y + r), fill=CREAM, outline=ORANGE, width=4); d.text((x, y), num(n['id']), font=f[26], fill=ORANGE, anchor='mm')
    for b in lay['beacons']: x, y = spot(b['model']); r = 27; d.polygon([(x + (r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 4), y - (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 4)) for i in range(8)], fill=ORANGE, outline=INK)
    for s in lay['switches']: t = s['kind'] == 'terminal'; short = s['id'].startswith('open'); tag(spot(s['pos']), num(s['id']) if num(s['id']) else '·', NAVY if t else '#3E8E63' if short else WINE)
    b = at(V.B(lay['boss']['pos'])); d.ellipse((b[0] - 216, b[1] - 216, b[0] + 216, b[1] + 216), outline=WINE, width=6); tag(b, '终', WINE, 40, 48); e = at((0, 0)); d.polygon([(e[0], e[1] + 4), (e[0] - 34, e[1] + 56), (e[0] + 34, e[1] + 56)], fill=ORANGE)
    def label(p, t, c=INK, n=40): x, y = at(p); w = d.textlength(t, font=f[n]) / 2 + 18; d.rounded_rectangle((x - w, y - n * .78, x + w, y + n * .78), 14, fill=CREAM, outline=c, width=4); d.text((x, y), t, font=f[n], fill=c, anchor='mm')
    label((-42, 45), '倒悬阅览厅'); label((42, 51), '目录深井 · 天球仪', NAVY); label((-42, 108), '夜读温室 · 大书树', '#4B5A3C'); label((0, 124), '未寄出室', WINE); label((0, 4.4), '前厅'); label((0, 88.5), '前庭')
    # 标题和图例
    d.text((70, 44), '静默书库  平面图', font=f[104], fill=INK); n = rep['numbers']; x = 1130; d.text((x, 62), f'主路线 {n["main_m"]:.0f} 米，跑步约 {n["main_m"] / 4.6 / 60:.1f} 分钟；近路全开后 {n["quick_m"] / 4.6:.0f} 秒到头目厅', font=f[40], fill=INK); d.text((x, 122), '书架一直排到看不见的地方，每本书里都夹着一张没说出口的便签。', font=f[34], fill=WALNUT)
    x, y = (X1 - X0) * S + 70, 250; d.text((x, y), '图例', font=f[60], fill=INK); y += 104; row = 74
    for t, c in (('一区  开架阅览（0 米）', FLOOR[1]), ('二区  目录深井（-8 到 +8 米）', FLOOR[2]), ('三区  夜读温室与头目厅（+8 米）', FLOOR[3])): d.rounded_rectangle((x, y, x + 70, y + 46), 8, fill=c, outline=WALNUT, width=5); d.text((x + 100, y + 23), t, font=f[34], fill=INK, anchor='lm'); y += row
    d.line((x, y + 23, x + 70, y + 23), fill=ORANGE, width=13); d.polygon([(x + 50, y + 5), (x + 82, y + 23), (x + 50, y + 41)], fill=ORANGE); d.text((x + 100, y + 23), '主路线（看齐线索的最短走法）', font=f[34], fill=INK, anchor='lm'); y += row
    for c, t in ((WINE, '拉杆：拉动对的书，整面书架滑开'), (NAVY, '目录卡终端：按线索选编号'), ('#3E8E63', '近路开关：只能从里侧拉开')): tag((x + 35, y + 23), '1', c); d.text((x + 100, y + 23), t, font=f[34], fill=INK, anchor='lm'); y += row
    for c, t in ((INK, '滑动书架'), (GOLD, '目录闸门'), ('#3E8E63', '近路闸门')): d.line((x, y + 23, x + 70, y + 23), fill=c, width=16); d.text((x + 100, y + 23), t, font=f[34], fill=INK, anchor='lm'); y += row
    d.rounded_rectangle((x + 16, y + 8, x + 54, y + 38), 6, fill=GOLD, outline=INK, width=4); d.text((x + 35, y + 23), '3', font=f[26], fill=INK, anchor='mm'); d.text((x + 100, y + 23), '宝箱（数字是档位）', font=f[34], fill=INK, anchor='lm'); y += row
    d.rectangle((x + 19, y + 3, x + 51, y + 43), fill=CREAM, outline=ORANGE, width=4); d.text((x + 35, y + 23), '7', font=f[26], fill=ORANGE, anchor='mm'); d.text((x + 100, y + 23), '便签（数字是编号）', font=f[34], fill=INK, anchor='lm'); y += row
    r = 27; d.polygon([(x + 35 + (r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 4), y + 23 - (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 4)) for i in range(8)], fill=ORANGE, outline=INK); d.text((x + 100, y + 23), '灯塔信标', font=f[34], fill=INK, anchor='lm'); y += row
    cx, cy = W - 150, 330; d.polygon([(cx, cy - 86), (cx - 32, cy + 30), (cx, cy + 8)], fill=INK); d.polygon([(cx, cy - 86), (cx + 32, cy + 30), (cx, cy + 8)], fill=WALNUT); d.text((cx, cy + 62), '北', font=f[48], fill=INK, anchor='mm')
    x, y = 90, H - 46; d.line((x, y, x + 20 * S, y), fill=INK, width=8); [d.line((x + k * S, y - 14, x + k * S, y + 14), fill=INK, width=6) for k in (0, 10, 20)]; d.text((x + 20 * S + 24, y), '20 米', font=f[34], fill=INK, anchor='lm')
    (HERE / 'preview').mkdir(exist_ok=True); im.resize((W // 2, H // 2), Image.LANCZOS).save(HERE / 'preview/plan.png', optimize=True); print('plan.png', (W // 2, H // 2))

if __name__ == '__main__': main()
