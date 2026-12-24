"""平面图 preview/plan.png：按高度上色的走道、主路线、机关顺序、近路、宝箱字条灯塔、巡逻线。python drawplan.py [输出]"""
import math, json, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw
import plan as PL
from geo import patches, Region
from tex import font

S = 2; PX = 11*S; X0, Z1 = -71.5, 139.5; MW, MH = int(143*PX), int(144*PX); PAN = 470*S
C = dict(bg='#14262D', wall='#24434E', wall2='#1B343D', lo='#3E8791', mid='#C9DDD0', hi='#F1C680', canal='#2FA36B', boss='#E48B6E', ink='#14262D', route='#F2622E', text='#F4F1E6', dim='#9DB9B8', chest='#FFD34D', note='#FFFFFF', bc='#39D98A', foe='#D8425A', gate='#E2475F', short='#8E6BFF', sw='#F2622E')
def P(x, z): return ((x-X0)*PX, (Z1-z)*PX)
def lerp(a, b, t): a, b = ([int(c[i:i+2], 16) for i in (1, 3, 5)] for c in (a, b)); return tuple(round(u+(v-u)*t) for u, v in zip(a, b))
def level(y): return lerp(C['lo'], C['mid'], (y+4)/4) if y < 0 else lerp(C['mid'], C['hi'], y/4)

def main(out):
    im = Image.new('RGB', (MW+PAN, MH), C['bg']); d = ImageDraw.Draw(im); R = Region(patches(0)); r = PL.report(); path, acts = r['path'], r['design']['order']
    d.rounded_rectangle([*P(-70, 137.5), *P(70, -2.5)], 14*S, C['wall'])
    for k in range(-70, 140, 4): d.line([P(-70, k-2 if k > 0 else -2.5), P(-70, k-2 if k > 0 else -2.5)], fill=C['wall2'])
    for t, f in enumerate(R.F):
        k = R.kind(t)
        if k not in ('flat', 'ramp', 'void', 'bridge'): continue
        q = [P(*R.V[i]) for i in f]; p = R.ps[R.C[t]]
        if k == 'ramp': c = level((p['y']+p['y1'])/2)
        elif k in ('void', 'bridge'): c = lerp(C['canal'], C['canal'], 0)
        else: c = lerp(C['boss'], C['boss'], 0) if p['zone'] == 4 else level(p['y'])
        d.polygon(q, fill=c, outline=c)
    for e in PL.E:                                           # 楼梯横线、桥
        a, b = np.array(PL.N[e['a']][:2], float), np.array(PL.N[e['b']][:2], float); u = (b-a)/np.linalg.norm(b-a); n = np.array([-u[1], u[0]])
        if e['kind'] == 'stair':
            s0, s1 = e['s']; m = 13
            for i in range(m+1): c = a+u*(s0+(s1-s0)*i/m); d.line([P(*(c-n*e['w']/2)), P(*(c+n*e['w']/2))], fill=lerp(C['ink'], C['mid'], .35), width=2*S)
        if e['kind'] in ('bridge', 'gap'):
            y0, y1 = PL.CANAL['z0'], PL.CANAL['z1']; w = e['w']/2; q = [P(a[0]-w, y0), P(a[0]+w, y0), P(a[0]+w, y1), P(a[0]-w, y1)]
            if e['kind'] == 'bridge': d.polygon(q, fill=level(PL.N[e['a']][2]))
            else:
                for i in range(0, 11, 2): d.polygon([P(a[0]-w, y0+i*.95), P(a[0]+w, y0+i*.95), P(a[0]+w, y0+(i+1)*.95), P(a[0]-w, y0+(i+1)*.95)], fill=lerp('#2FA36B', '#F4F1E6', .72))
    for i, j, a, b in R.boundary(('flat', 'ramp'), ('solid', 'void')): d.line([P(*R.V[i]), P(*R.V[j])], fill=C['ink'], width=3*S)
    for cx, cz, rr, nm in ((0, 28, 5.3, '回收站桶'), (28.75, 109.5, 3.3, '显像管塔'), (-41.5, 115.5, 3.6, '数据线树')): x, y = P(cx, cz); k = rr*PX; d.ellipse([x-k, y-k, x+k, y+k], fill=C['wall'], outline=C['ink'], width=3*S); d.text((x, y), nm, font=font(15*S), fill=C['text'], anchor='mm')
    for x0, x1 in ((-14, -4.2), (4.2, 14)): a, b = P(x0, 62.4), P(x1, 57.6); d.rounded_rectangle([*a, *b], 8*S, '#B5562B', C['ink'], 2*S)
    x, y = P(0, 60); d.ellipse([x-46*S, y-46*S, x+46*S, y+46*S], fill='#D9D2FF', outline=C['ink'], width=3*S); d.text((x, y), '404', font=font(26*S), fill='#D8425A', anchor='mm')
    # 巡逻线
    for i, z, rt in PL.ENEMIES:
        q = [P(*PL.N[n][:2]) for n in rt.split()]
        for a, b in zip(q, q[1:]):
            L = math.dist(a, b); m = max(1, int(L/(9*S)))
            for k in range(m): t = (k+.5)/m; x, y = a[0]+(b[0]-a[0])*t+7*S, a[1]+(b[1]-a[1])*t+7*S; d.ellipse([x-1.6*S, y-1.6*S, x+1.6*S, y+1.6*S], fill=C['foe'])
    # 主路线：先走的浅、后走的深，重复走的路段错开画
    XY, _ = PL.walk(); div = {frozenset(q[:2]) for q in PL.DIV}; full = [path[0]]
    for a, b in zip(path, path[1:]): full += ['X_'+a, 'X_'+b, b] if frozenset((a, b)) in div else [b]
    path = full; seg = {}; n = len(path); dash = 0
    for k, (a, b) in enumerate(zip(path, path[1:])):
        A, B = np.array(XY[a][:2], float), np.array(XY[b][:2], float); L = np.linalg.norm(B-A); u = (B-A)/L; o = seg.get(frozenset((a, b)), 0); seg[frozenset((a, b))] = o+1; nn = np.array([-u[1], u[0]])*(.55*o); c = lerp('#FF9A3D', '#C9261E', k/n); s = 0
        while s < L:
            e = min(L, s+(1.5-dash if dash < 1.5 else 0)); 
            if dash < 1.5: d.line([P(*(A+u*s+nn)), P(*(A+u*e+nn))], fill=c, width=5*S)
            t = min(L-s, (1.5-dash) if dash < 1.5 else (2.3-dash)); s += t; dash = (dash+t) % 2.3 if dash+t < 2.299 else 0
        if L > 9:
            m = A+u*L*.56+nn; q = [m+u*1.0, m-u*.5+np.array([-u[1], u[0]])*.75, m-u*.5-np.array([-u[1], u[0]])*.75]; d.polygon([P(*v) for v in q], fill=c, outline=C['text'])
    # 闸门
    G = [('A_GateS1', 0, 11.85, 0, 12), ('A_GateYard', -48.5, 24.15, 0, 5.6), ('A_GateValley', 13.2, 20, 90, 5.6), ('A_GateZone2', 0, 41.3, 0, 6.4), ('A_GateS3', 0, 88, 0, 5.6), ('A_GateTree', -28, 115.5, 90, 5.6), ('A_StairEast', 11.2, 84, 90, 5.6), ('A_Jaw', 0, 98.7, 0, 6.8)]
    for nm, x, z, a, w in G: h = .55; q = [(x-w/2, z-h), (x+w/2, z-h), (x+w/2, z+h), (x-w/2, z+h)] if not a else [(x-h, z-w/2), (x+h, z-w/2), (x+h, z+w/2), (x-h, z+w/2)]; c = C['short'] if nm in ('A_GateS1', 'A_StairEast', 'A_GateS3') else C['gate']; d.polygon([P(*v) for v in q], fill=c, outline=C['text'])
    for v, c in ((0, C['gate']), (1, '#F4A3AE')): a = math.radians(-45+90*v); x, z = -32, 20; u = np.array([math.cos(a), math.sin(a)])*4.5; d.line([P(x-u[0], z-u[1]), P(x+u[0], z+u[1])], fill=c, width=(9 if not v else 4)*S)
    def dot(x, z, r_, c, t=None, sq=False, tc=C['ink'], sz=13):
        a, b = P(x, z); k = r_*S; (d.rounded_rectangle([a-k, b-k, a+k, b+k], 3*S, c, C['ink'], 2*S) if sq else d.ellipse([a-k, b-k, a+k, b+k], fill=c, outline=C['ink'], width=2*S))
        if t: d.text((a, b), t, font=font(sz*S), fill=tc, anchor='mm')
    from layout import NOTES
    for i, _, (x, z), _, t in PL.CHESTS: dot(x, z, 10, C['chest'], str(t), True)
    for q in NOTES: dot(*q['at'], 6.5, C['note'], None, True)
    for i, _, (x, z) in PL.BEACONS: dot(x, z, 11, C['bc'], '灯', sz=12)
    for s in PL.SWITCH: k = acts.index(s['id'])+1 if s['id'] in acts else None; dot(*s['at'], 14 if k else 12, C['sw'] if k else C['short'], str(k) if k else '近', tc='#FFFFFF', sz=17 if k else 12)
    dot(0, 1.2, 15, '#FFFFFF', '入', sz=16)
    for x, z, t, s in ((-46, 16.2, '一区西 分拣场', 20), (41, 23.6, '一区东 文件夹山谷', 20), (-40, 60, '二区 断链管线', 22), (53, 116, '', 1), (0, 117, '压缩仓', 34), (0, 121.4, '头目厅 直径 31 米', 14), (-60.6, 100.5, '磁带路', 15), (-45, 135.9, '翻盖手机墙', 15), (53.2, 127.6, '机柜巷', 18), (-46.6, 72.1, '下层 -4', 13), (32, 80, '上层 +4', 13), (-49.6, 41.2, '瞭望台 +4', 13)):
        if t: x, y = P(x, z); d.text((x, y), t, font=font(s*S), fill=C['text'], stroke_width=3*S, stroke_fill=C['ink'], anchor='mm')
    # 右侧说明
    x, y = MW+6*S, 34*S; d.text((x, y), '回收站', font=font(52*S), fill=C['text']); y += 68*S; d.text((x, y), '30 天后永久删除', font=font(19*S), fill=C['route']); y += 46*S
    def row(ic, t, h=30):
        nonlocal y
        ic(x+14*S, y+13*S); d.text((x+38*S, y+1*S), t, font=font(17*S, False), fill=C['text']); y += h*S
    def head(t):
        nonlocal y
        y += 14*S; d.text((x, y), t, font=font(20*S), fill=C['dim']); y += 34*S
    box = lambda c: lambda a, b: d.rounded_rectangle([a-13*S, b-9*S, a+13*S, b+9*S], 4*S, c); cir = lambda c, t='', tc='#FFFFFF': lambda a, b: (d.ellipse([a-12*S, b-12*S, a+12*S, b+12*S], fill=c), d.text((a, b), t, font=font(14*S), fill=tc, anchor='mm'))
    head('高度'); row(box(level(-4)), '下层 -4 米'); row(box(level(0)), '地面 0 米'); row(box(level(4)), '上层 +4 米'); row(box(C['canal']), '数据泥运河，水面 -5.5 米')
    head('解开顺序'); nm = {s['id']: s for s in PL.SWITCH}
    for i, a in enumerate(acts): row(cir(C['sw'], str(i+1)), nm[a]['name'])
    head('近路（都从里侧打开）')
    for s in PL.SWITCH:
        if s.get('shortcut'): row(cir(C['short'], '近'), s['name'].split('：')[-1]+('（和 5 同一台）' if s['id'] in acts else ''))
    head('图例'); row(lambda a, b: d.line([a-14*S, b, a+14*S, b], fill=C['route'], width=5*S), f"主路线 {r['design']['length_m']:.0f} 米，跑步 {r['design']['minutes']} 分钟"); row(box(C['gate']), '闸门'); row(box(C['short']), '近路闸门和东梯'); row(lambda a, b: d.rounded_rectangle([a-10*S, b-10*S, a+10*S, b+10*S], 3*S, C['chest']), f'宝箱 {len(PL.CHESTS)} 个，数字是档次'); row(lambda a, b: d.rounded_rectangle([a-7*S, b-7*S, a+7*S, b+7*S], 3*S, C['note']), f'字条 {len(NOTES)} 张'); row(cir(C['bc'], '灯', C['ink']), f'灯塔信标 {len(PL.BEACONS)} 座'); row(lambda a, b: [d.ellipse([a+k*8*S-2*S, b-2*S, a+k*8*S+2*S, b+2*S], fill=C['foe']) for k in (-1.5, -.5, .5, 1.5)], f'巡逻路线 {len(PL.ENEMIES)} 条')
    head('脚本证明'); row(lambda a, b: None, f"近路全开：{r['shortcut_m']:.0f} 米，{r['shortcut_s']:.0f} 秒到头目厅"); row(lambda a, b: None, f"搜索 {r['design']['states']} 个状态，卡死 {r['design']['stuck_goal']+r['design']['stuck_exit']} 个"); row(lambda a, b: None, f"回环 {r['loops_static']} 个（不靠机关），死路 {len(r['dead_ends'])} 条")
    a, b = MW+PAN-150*S, MH-60*S; d.line([a, b, a+10*PX, b], fill=C['text'], width=4*S); d.text((a+5*PX, b-18*S), '10 米', font=font(16*S), fill=C['text'], anchor='mm'); d.polygon([(a-30*S, b-34*S), (a-40*S, b), (a-30*S, b-8*S), (a-20*S, b)], fill=C['text']); d.text((a-30*S, b-50*S), '北', font=font(16*S), fill=C['text'], anchor='mm')
    im = im.resize((im.width//S, im.height//S), Image.LANCZOS); im.quantize(200, dither=Image.Dither.NONE).save(out, optimize=True); return im.size

if __name__ == '__main__':
    p = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent/'preview/plan.png'; print(main(p), p.stat().st_size//1024, 'KB')
