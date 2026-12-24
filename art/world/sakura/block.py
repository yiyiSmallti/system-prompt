"""把整个街区拼起来：地面分区、街面、楼、公园、道具、灯。"""
import green, street, town
from street import *
from park import *


def bank_zone(a, b, ys):
    """沿东岸的一条：偏移 a→b"""
    return [cp(y, b) for y in ys] + [cp(y, a) for y in ys[::-1]]


def zones(K):
    Z, H, L = [], [], []
    ys = canal_ys()
    pv = lambda f: Ground('M_Pave', f)

    def off(x, y):
        """到水渠中心线的东向偏移和弧长"""
        yy = y
        for _ in range(4):
            n = cn(yy)
            yy = y - n[1] * ((x - xc(yy)) * n[0] + (y - yy) * n[1])
        n = cn(yy)
        return (x - xc(yy)) * n[0] + (y - yy) * n[1], arc_s(yy)
    Z.append((rect(-AV, AV, -E_, E_), 'avenue'))
    Z.append((rect(-ST, -AV, -E_, E_), 'strip'))
    Z.append((rect(AV, ST, -E_, E_), 'strip'))
    L += [((s * 6., -E_), (s * 6., E_)) for s in (-1, 1)]
    Z.append((rect(-SW, -ST, -E_, E_), 'side'))
    Z.append(([(ST, -YB)] + [cp(y, -2.5) for y in ys] + [(ST, YB)], 'flag'))
    L += [((ST + 1.5 * k, -20.), (ST + 1.5 * k, 20.)) for k in (1, 2, 3)]
    for s in (-1, 1):                                          # 暗渠盖板
        q = [(ST, s * YB), (17.6, s * YB), (17.6, s * E_), (ST, s * E_)]
        Z.append((q if s > 0 else q[::-1], 'flag'))
    L += [((ST + 1.5 * k, s * YB), (ST + 1.5 * k, s * E_)) for k in range(1, 8) for s in (-1, 1)]
    Z.append((bank_zone(2.5, 4.3, ys), pv(lambda x, y: pave_uv('lane', tri_wave(off(x, y)[0] - 2.5, 1.5), off(x, y)[1]))))
    Z.append((bank_zone(4.3, 7.3, ys), pv(lambda x, y: pave_uv('bank', off(x, y)[0] - 4.3, off(x, y)[1]))))
    o4 = [cp(y, 4.0) for y in ys]
    L += list(zip(o4[:-1], o4[1:]))
    Z.append((rect(-E_, -SW, -CROSS, CROSS), 'street'))
    Z.append((rect(-SW, -8., -CROSS, CROSS), 'street'))
    Z.append((rect(17.65, E_, -CROSS, CROSS), 'street'))
    L += [((-E_, 0.), (-8., 0.)), ((17.65, 0.), (E_, 0.))]
    q = [cp(y, 4.3) for y in ys if -CROSS <= y <= CROSS]
    for x, yy in [(-TX, y) for y in TREES_W] + [(TX, y) for y in TREES_E]:
        Z.append((rect(x - .75, x + .75, yy - .75, yy + .75), 'soil'))
    for y in TREES_B:
        c = cp(y, 3.4)
        Z.append((circle(*c, .62, 12), 'soil'))
    H.append(circle(0, 0, PLAZA, 72))
    H.append([cp(y, 2.5) for y in ys] + [cp(y, -2.5) for y in ys[::-1]])
    H.append(rect(5.2, 6.9, *STEPS_W))
    H.append([(9.3 + 2.4, STEPS_E[0]), (9.3 + 4.1, STEPS_E[0]), (9.3 + 4.1, STEPS_E[1]), (9.3 + 2.4, STEPS_E[1])])
    park_zones(Z, H, L)
    for q in ([(-23.4, -69.6), (-13.6, -69.6), (-10.6, -66.6), (-10.6, -57.2), (-23.4, -57.2)], rect(-20.2, -10.6, 56.4, 68.8), rect(-23.5, -13.2, 6.6, 16.2), rect(21.6, 31., 6.6, 16.), rect(21.6, 31., -16., -6.6),
              rect(-20.6, -12., -42.4, -32.8), rect(-20.4, -11.8, -30.2, -20.6), rect(-20.4, -11.9, 20.4, 30.), rect(-20.6, -12.1, 32.6, 42.2), rect(-38.6, -28.6, 7., 15.6), rect(-59., -48.6, 7.5, 16.),
              rect(-37., -27.2, -15.6, -7.), rect(-58., -47.6, -16., -7.5), rect(35.6, 45.4, 7., 15.8), rect(36.2, 46.2, -16., -7.2)):
        H.append(offset_poly(q, .30))
    H.append(rect(-22.9, -11.0, -56.5, -47.7))
    return Z, H, L


def avenue_props(K):
    r = rnd('树')
    ids = ['sakura_a', 'sakura_c', 'sakura_b']
    for sd, ys in ((-1, TREES_W), (1, TREES_E)):
        for i, y in enumerate(ys):
            K.prop(ids[(i * 2 + (sd > 0)) % 3], sd * TX, y, r.uniform(0, 360), G - .02, round(r.uniform(1.32, 1.44), 2))
    for i, y in enumerate(TREES_B):
        K.prop(ids[(i + 1) % 3], *cp(y, 3.4), r.uniform(0, 360), G - .02, round(r.uniform(1.02, 1.16), 2))
    for y in BENCH_W:
        K.prop('bench_wood', -5.55, y, 90)
    for y in BENCH_E:
        K.prop('bench_wood', 5.55, y, 270)
    for y in (-64.6, -49.1, -34.1, -19.1, 19.1, 34.1, 49.1, 64.6):
        K.prop('lamp_retro', -4.85, y, 90)
    for y in (-53.4, -36.9, -22.0, 22.0, 36.9, 53.4):
        K.prop('lamp_retro', 4.85, y, 90)


def street_only(K):
    Z, H, L = zones(K)
    ground(K, Z, H, L)
    plaza(K)
    canal(K)
    for n in BRIDGES:
        bridge(K, n)
    beds(K)
    pits(K)
    petals(K)
    avenue_props(K)


def everything(K):
    Z, H, L = zones(K)
    green.survey(Z, H)
    K.section('地面')
    ground(K, Z, H, L)
    K.section('广场')
    plaza(K)
    K.section('水渠')
    canal(K)
    K.section('桥')
    for n in BRIDGES:
        bridge(K, n)
    K.section('花坛树池')
    beds(K)
    pits(K)
    K.section('落花')
    petals(K)
    K.section('花拱')
    boughs(K)
    K.section('店')
    for f in (town.cafe, town.cafe_terrace, town.bakery, town.bakery_garden, town.florist, town.photo, town.stationery):
        f(K)
    K.section('住宅')
    town.houses(K)
    K.section('公园')
    park(K)
    K.section('草坡')
    lawn(K)
    K.section('田')
    fields(K)
    K.section('前院')
    pocket(K)
    yards(K)
    K.section('围边')
    perimeter(K)
    avenue_props(K)
    green.dress(K, H, PARK_PATHS + LAWN_PATHS + FIELD_PATHS)
