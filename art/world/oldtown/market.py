"""摊位排布：灯亭外一圈朝外，水边一排朝东北，其余散在街口、澡堂前和桥南小广场。"""
from stalls import *

C0 = np.array([6.6, 6.2])                                   # 灯亭
# 占地 (左, 右, 前, 后)，局部坐标，含门前凳子
FOOT = dict(skewer=(-2.0, 1.75, -.35, 2.15), tako=(-1.7, 1.95, -.35, 2.0), iron=(-2.2, 2.3, -.30, 1.9), chick=(-1.75, 1.45, -.40, 2.15), syrup=(-1.85, 1.85, -.45, 2.0), ice=(-1.3, 1.8, -.10, 1.05), tofu=(-1.7, 1.7, -1.35, 1.9), fish=(-1.8, 1.8, -.65, 2.0),
            sugar=(-1.4, 1.6, -.05, 1.3), mask=(-1.75, 1.75, .0, 1.5), potato=(-1.25, 1.15, -.25, 2.9), wheel=(-1.65, 1.65, .35, 1.1), haw=(-.95, 1.4, .0, .75), ring=(-2.3, 2.3, .10, 3.7), chip=(-2.35, 2.35, -.10, 2.7), oracle=(-1.75, 1.75, -.35, 3.15), oden=(-1.6, 1.65, -.80, 1.65), lamp=(-1.85, 1.85, .20, 1.35), book=(-1.9, 2.35, -1.1, 1.25))


def ring(a, r=8.0): a = math.radians(a); d = np.array([math.cos(a), math.sin(a)]); p = C0 + d * r; return p[0], p[1], math.degrees(math.atan2(d[0], d[1])) % 360


def bank(s, d=2.35):
    """水道东北岸，背靠栏杆。d 为摊位背面到水道中线的距离。"""
    c, t = PL.CANAL.at(s); n = np.array([-t[1], t[0]]); return c, n, math.degrees(math.atan2(n[0], n[1])) % 360


def spots_():
    A = {}
    for k, a in dict(lamp=-8, chick=27, tako=62, skewer=136, syrup=176, mask=256, ice=290).items(): A[k] = (*ring(a), H0)
    sb = PL.CANAL.near(PL.B0)
    for k, ds, back in (('fish', 6.2, 2.0), ('chip', 11.4, 2.7), ('sugar', -5.2, 1.3), ('oracle', -9.6, 3.15)): c, n, y = bank(sb + ds); p = c + n * (2.4 + back); A[k] = (p[0], p[1], y, H0)
    A.update(book=(21.4, -11.4, 318., H0), iron=(25.5, -13.7, 312.6, H0), oden=(13.8, -9.0, 348., H0), wheel=(37.0, -13.2, 6., H0), haw=(-3.7, 24.5, 78., H0), potato=(3.5, 24.0, 247., H0), ring=(10.2, -29.6, 326., H0), tofu=(3.0, -27.4, 62., H0))
    return A


POS = spots_()


def foot(k, pad=0.):
    x, y, yaw, _ = POS[k]; l, r, f, b = FOOT[k]; a = math.radians(yaw); n = np.array([math.sin(a), math.cos(a)]); u = np.array([-n[1], n[0]])       # n 为正面朝向，u 为局部 +x
    return np.array([np.array([x, y]) + u * p - n * q for p, q in ((l - pad, f - pad), (r + pad, f - pad), (r + pad, b + pad), (l - pad, b + pad))])


def check():
    import town; U = town.units(); H = [PL.rect(*u[1], u[2], u[3], u[4]) for u in U if u[5] == H0]; out = []; ks = list(POS); can = PL.CANAL.poly(1.95, 1.95)
    for i, k in enumerate(ks):
        p = foot(k); e = np.vstack([p + (np.roll(p, -1, 0) - p) * t for t in np.linspace(0, 1, 9)[:-1]])
        for q in ks[:i]:
            o = PL.convex_overlap(p, foot(q)); o > -.5 and out.append(f'{k}-{q} 间距 {-o:.2f}')
        for j, h in enumerate(H): o = PL.convex_overlap(p, h); o > -.25 and out.append(f'{k}-{U[j][0]} 离房子 {-o:.2f}')
        if PL.inside(can, e).any(): out.append(f'{k} 压水道')
        if PL.inside(PL.HILL, e).any(): out.append(f'{k} 压山')
        s, d = PL.MAIN.project(e); m = np.abs(d).min(); out.append(f'{k}: 离主街中线 {m:.2f}') if m < 1.9 and np.linalg.norm(p.mean(0) - C0) > 11 else None
        o = PL.convex_overlap(p, np.array([C0 + 2.4 * np.array([math.cos(t), math.sin(t)]) for t in np.arange(8) * TAU / 8])); o > -.8 and out.append(f'{k}-灯亭 {-o:.2f}')
    return out


def draw(path, box=(-24, -44, 62, 48), k=18):
    from PIL import Image, ImageDraw; import town
    x0, y0, x1, y1 = box; im = Image.new('RGB', (int((x1 - x0) * k), int((y1 - y0) * k)), '#DDE4EC'); d = ImageDraw.Draw(im); q = lambda P_: [((p[0] - x0) * k, (y1 - p[1]) * k) for p in P_]
    d.polygon(q(PL.HILL), '#C9DDB8'); [d.polygon(q(l.poly()), '#EFE7D8') for l in PL.LANES.values()]; d.polygon(q(PL.MAIN.poly()), '#F6E9C8'); d.polygon(q(PL.PLAZA), '#FBEFD0'); d.line(q(PL.MAIN.p), '#D0B070', 2); d.polygon(q(PL.CANAL.poly(1.5, 1.5)), '#7FC4E8')
    for u in town.units(): c = PL.rect(*u[1], u[2], u[3], u[4]); d.polygon(q(c), '#B8A8C0', '#554466'); d.line(q(c[:2]), '#D04040', 4); d.text(q([c.mean(0)])[0], u[0], '#222')
    [d.polygon(q(PL.rect(*(a), 1, 1, 0)), '#888') for a in ()]; d.polygon(q([C0 + 2.35 * np.array([math.cos(t), math.sin(t)]) for t in np.arange(8) * TAU / 8]), '#E06050')
    for n, (a, b) in dict(bridge=(PL.B0 - PL.AA * 4.2, PL.B0 + PL.AA * 4.2), slab=PL.SLAB).items(): d.line(q([a, b]), '#907050', int(3.2 * k if n == 'bridge' else 2.5 * k))
    for n in PL.STAIRS: d.polygon(q(stair_rect(n)), '#A0A0B0')
    for s in POS: f = foot(s); d.polygon(q(f), '#F4A070', '#803010'); d.line(q(f[:2]), '#2050D0', 5); d.text(q([f.mean(0)])[0], s, '#000', anchor='mm')
    for x in range(int(x0), int(x1), 10): d.line(q([(x, y0), (x, y1)]), '#B0B8C8'); d.text(q([(x, y1)])[0], str(x), '#444')
    for y in range(int(y0) + 4, int(y1), 10): d.line(q([(x0, y), (x1, y)]), '#B0B8C8'); d.text(q([(x0, y)])[0], str(y), '#444')
    im.save(path)


def build(g, L_):
    rep = {}
    for k, (x, y, yaw, z) in POS.items(): rep[k] = place(g, L_, k, x, y, yaw, z)
    return rep


def foots(): return [foot(k) for k in POS] + [np.array([C0 + 2.4 * np.array([math.cos(t), math.sin(t)]) for t in np.arange(8) * TAU / 8])]


if __name__ == '__main__':
    import sys; print('\n'.join(check())); draw(sys.argv[1])
