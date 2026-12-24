"""catalog.json、.blend、验收。验收从磁盘上的 FBX 重新导入量，不看建模时的内存数据。"""
import hashlib
import json
import math
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from . import raster as R
from .views import NAMES, family

BUDGET = dict(phone=(2000, 6000), ladle=(2000, 6000), chain=(2000, 6000), book=(2000, 6000), plug=(300, 1500), wear=(1500, 4000))
# 真实尺寸的合理范围（厘米）：最长边
LONG = dict(phone_player=(14, 24), lens_stock=(3, 9), lens_wide=(4, 11), lens_macro=(4, 12), lens_tele=(8, 20), lens_night=(6, 14), viewfinder=(10, 30), ladle_wood=(60, 110), ladle_steel=(60, 110), ladle_large=(60, 110),
            ladle_thermo=(60, 110), ladle_whalebone=(60, 110), chain_silver=(56, 70), chain_amethyst=(56, 70), chain_tassel=(56, 70), chain_dragon=(56, 74), book_pocket=(14, 22), book_hard=(19, 27), book_dictionary=(18, 26),
            book_encyclopedia=(28, 37), book_chrysanthemum=(24, 34))
# 会发光的件：灯的范围（米）；位置取发光面的重心，chain_amethyst 两端各一盏
LAMP = dict(lens_macro=.5, lens_night=.6, viewfinder=.9, ladle_thermo=.8, ladle_whalebone=.9, chain_amethyst=.35, chain_dragon=.5, book_encyclopedia=.25, book_chrysanthemum=.6, plug_gpu=.15, plug_net=.15, plug_boost=.15, plug_firewall=.25,
            badge_companion=.15, wear_bluelight=.8)


def load(cache, iid):
    with open(f'{cache}/{iid}.pkl', 'rb') as f:
        return pickle.load(f)


def merge(arr):
    V, T, N, UV, C, M, P = [], [], [], [], [], [], []
    n = 0
    for a in arr.values():
        V.append(a['V']); T.append(a['T'] + n); N.append(a['N']); UV.append(a['UV']); C.append(a['COL']); M.append(a['MAT']); P.append(a['PID'])
        n += len(a['V'])
    return dict(V=np.concatenate(V), T=np.concatenate(T), N=np.concatenate(N), UV=np.concatenate(UV), COL=np.concatenate(C), MAT=np.concatenate(M), PID=np.concatenate(P))


def U(p):
    """Blender → Unity。"""
    return [round(float(-p[0]) + 0.0, 4), round(float(p[2]) + 0.0, 4), round(float(-p[1]) + 0.0, 4)]


def area(V, T):
    return np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2


def catalog(out, cache, mats):
    from .phone import MOUNT
    from .wear import hang
    tex = {}
    cat = {}
    for iid, (nm, tier, _) in NAMES.items():
        if not os.path.exists(f'{cache}/{iid}.pkl'):
            continue
        a = merge(load(cache, iid)['back'])
        V, T = a['V'], a['T']
        d = V.max(0) - V.min(0)
        e = dict(name=nm, tier=tier, size=[round(float(d[0]), 4), round(float(d[2]), 4), round(float(d[1]), 4)], center=U((V.max(0) + V.min(0)) / 2), collider='none', sits=[], lamps=[], tris=len(T))
        if iid in LAMP:
            g = np.array([mats[m]['kind'] == 'lamp' for m in a['MAT']])
            ar, ce = area(V, T), V[T].mean(1)
            groups = [g & (ce[:, 0] < .28), g & (ce[:, 0] >= .28)] if iid == 'chain_amethyst' else [g & (np.abs(ce[:, 0] - (V[:, 0].max() if False else 0.56)) < .12)] if iid == 'chain_dragon' else [g]
            for q in groups:
                if not q.any():
                    continue
                w = ar[q] / ar[q].sum()
                p = (ce[q] * w[:, None]).sum(0)
                p[1] = min(p[1], ce[q][:, 1].min()) - 0.01             # 灯摆在发光面正前方一点
                t = mats[a['MAT'][np.flatnonzero(q)[0]]]['tex']
                if t not in tex:
                    tex[t] = R.Tex(f'{out}/tex/{t}')
                c = (tex[t].sample(a['UV'][q].mean(1), np.zeros(int(q.sum()))) * w[:, None]).sum(0)
                c = c / c.max()
                e['lamps'].append(dict(pos=U(p), color='#' + ''.join(f'{int(round(float(v) * 255)):02X}' for v in c), range=LAMP[iid]))
        fam = family(iid)
        if fam in ('phone', 'ladle', 'chain', 'book'):
            e['grip'] = [0.0, 0.0, 0.0]
        if fam == 'chain':
            e['grip2'] = U((0.56, 0, 0))
        if iid == 'phone_player':
            e['mount'] = U(MOUNT)
        if hang(iid):
            e['hang'] = U(hang(iid))
        cat[iid] = e
    with open(f'{out}/catalog.json', 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in cat.items()) + '\n}\n')
    return cat


def blend(path, out, cache, mats, fams):
    """陈列用的 .blend：六个系列各占一排，矮的在前、高的在后，默认相机能看全。"""
    from . import bl
    items, place, families = {}, {}, {}
    y, W = 0.0, 0.0
    for fam in ('phone', 'plug', 'book', 'chain', 'ladle', 'wear'):
        ids = [i for i in NAMES if family(i) == fam and os.path.exists(f'{cache}/{i}.pkl')]
        if not ids:
            continue
        w = {}
        for i in ids:
            items[i] = load(cache, i)['arr']
            V = np.concatenate([a['V'] for a in items[i].values()])
            w[i] = (V.min(0), V.max(0))
        gap = {'plug': 1.9, 'phone': 1.35}.get(fam, 1.18)
        tot = sum(float(w[i][1][0] - w[i][0][0]) * gap + .04 for i in ids)
        x, dep, hgt = -tot / 2, 0.0, 0.0
        for i in ids:
            lo, hi = w[i]
            s = float(hi[0] - lo[0]) * gap + .04
            place[i] = (x + s / 2 - float(lo[0] + hi[0]) / 2, y, -float(lo[2]))
            x += s
            dep, hgt = max(dep, float(hi[1] - lo[1])), max(hgt, float(hi[2] - lo[2]))
        families[fam] = ids
        W = max(W, tot)
        y += dep + hgt * 1.15 + .16                        # 后一排不被前一排挡住
    bl.save_blend(path, items, mats, f'{out}/tex', place, families, aim=(0, y * .42, .25), dist=max(W, y) * 1.42)


# ------------------------------------------------------------------ 单件检查

DIRS = [(az, 12) for az in range(0, 360, 60)] + [(20, 60), (200, 60), (-20, -50), (160, -50)]


def views_check(a, mats):
    """10 个方向：看得见的反面占多少、有没有共面打架。"""
    V, T, P = a['V'], a['T'], a['PID']
    gl = np.array([mats[m]['kind'] == 'glass' for m in a['MAT']])
    lo, hi = V.min(0), V.max(0)
    c, size = (lo + hi) / 2, float((hi - lo).max())
    n = 320
    back = seen = fight = 0
    vis = np.zeros(len(T))
    glb = np.flatnonzero(~gl)
    rs = np.random.RandomState(1)
    k = [1 + rs.uniform(-1, 1, P.max() + 1) * 1.2e-5 for _ in range(2)]
    To = T[~gl]
    Po = P[~gl]
    N = np.cross(V[To[:, 1]] - V[To[:, 0]], V[To[:, 2]] - V[To[:, 0]])
    from .views import direction
    worst = (0, None)
    vid = np.zeros(len(V), int)
    vid[To] = Po[:, None]
    fp = {}
    for az, el in DIRS:
        cam = R.Cam(c + direction(az, el) * size * 4, c)
        cam.fit(V, n, n, .94)
        sx, sy, iz = cam.project(V)
        ids = [R.raster(sx, sy, iz * kk[vid], To, n, n, cull=0)[0] for kk in k]
        f = ids[0]
        m = f >= 0
        w = V[To[f[m], 0]] - cam.eye
        bk = np.sum(N[f[m]] * w, 1) > 0
        back += int(bk.sum())
        seen += int(m.sum())
        vis += np.bincount(glb[f[m]], minlength=len(T))
        if bk.sum() > worst[0]:
            worst = (int(bk.sum()), (az, el), np.bincount(Po[f[m][bk]]).argmax().item())
        a0 = np.where(ids[0] >= 0, Po[ids[0]], -1)
        b0 = np.where(ids[1] >= 0, Po[ids[1]], -1)
        d = (a0 != b0) & (ids[0] >= 0) & (ids[1] >= 0)
        # 同向才算共面打架（反向的那面背对镜头，游戏里剔掉了）
        na, nb = N[ids[0][d]], N[ids[1][d]]
        par = np.sum(na * nb, 1) / np.maximum(np.linalg.norm(na, axis=1) * np.linalg.norm(nb, axis=1), 1e-20) > .9
        fight += int(par.sum())
        for x, y in zip(a0[d][par], b0[d][par]):
            q = (int(min(x, y)), int(max(x, y)))
            fp[q] = fp.get(q, 0) + 1
    top = sorted(fp.items(), key=lambda kv: -kv[1])[:3]
    return dict(back=round(back / seen * 100, 4), back_worst=worst, coplanar=round(fight / seen * 100, 4), coplanar_pairs=[[*k_, v_] for k_, v_ in top], vis=vis)


def sample(V, T, step, rs):
    ar = area(V, T)
    k = np.maximum(1, np.ceil(ar / (step * step) * 2.2)).astype(int)
    idx = np.repeat(np.arange(len(T)), k)
    r1, r2 = np.sqrt(rs.rand(len(idx))), rs.rand(len(idx))
    A, B, C = V[T[idx, 0]], V[T[idx, 1]], V[T[idx, 2]]
    return (1 - r1)[:, None] * A + (r1 * (1 - r2))[:, None] * B + (r1 * r2)[:, None] * C, idx


def floating(a, size):
    """壳与壳靠得够近就算连着；返回剩几团、孤立的是哪些壳。"""
    rs = np.random.RandomState(2)
    step = size / 170
    S, idx = sample(a['V'], a['T'], step, rs)
    S = np.concatenate([S, a['V'][a['T']].reshape(-1, 3)])
    p = np.concatenate([a['PID'][idx], np.repeat(a['PID'], 3)])
    t = cKDTree(S)
    # 每个壳只问“我附近有谁”，不列全部点对
    n = int(p.max()) + 1
    q = []
    for k in range(6):
        d_, j_ = t.query(S[k::6], 12, distance_upper_bound=step * 1.5, workers=1)
        a_ = np.repeat(p[k::6][:, None], 12, 1)[np.isfinite(d_)]
        q.append(np.stack([a_, p[j_[np.isfinite(d_)]]], 1))
    q = np.concatenate(q)
    q = q[q[:, 0] != q[:, 1]]
    par = list(range(n))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for x, y in np.unique(q, axis=0):
        par[find(x)] = find(y)
    g = {}
    for i in np.unique(p):
        g.setdefault(find(int(i)), []).append(int(i))
    gs = sorted(g.values(), key=len, reverse=True)
    return len(gs), [x[:4] for x in gs[1:6]]


def stretch(a, mats, sizes, vis, rows, texdir):
    """看得见的画图面里，一个方向比另一个方向拉长 4 倍以上的占多少。
    图集最下面几行是色卡和渐变条，不算；拉长的那个方向上贴图本来就没有变化的（页边的细线、水晶的渐变刻面）看不出来，也不算。"""
    V, T, U_ = a['V'], a['T'], a['UV']
    wh = np.array([sizes[mats[m]['tex']] for m in a['MAT']], float)
    pic = U_[:, :, 1].min(1) > 16 * rows / wh[:, 1]
    e1, e2 = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]
    l1 = np.maximum(np.linalg.norm(e1, axis=1), 1e-12)
    x = e1 / l1[:, None]
    k = np.sum(e2 * x, 1)
    l2 = np.maximum(np.linalg.norm(e2 - x * k[:, None], axis=1), 1e-12)
    d1, d2 = (U_[:, 1] - U_[:, 0]) * wh, (U_[:, 2] - U_[:, 0]) * wh
    jx = d1 / l1[:, None]
    u, s, _ = np.linalg.svd(np.stack([jx, (d2 - jx * k[:, None]) / l2[:, None]], 2))
    r = s[:, 0] / np.maximum(s[:, 1], 1e-9)
    bad = 0.0
    names = np.array([mats[m]['tex'] for m in a['MAT']])
    for t in set(names):
        q = np.flatnonzero(pic & (r > 4) & (names == t) & (vis > 0))
        if not len(q):
            continue
        im = np.asarray(Image.open(f'{texdir}/{t}').convert('RGB'), np.float32) / 255
        c = U_[q].mean(1) * wh[q]                          # 面心所在的像素，沿拉长方向前后各看两个像素
        px = [im[np.clip(sizes[t][1] - 1 - (c[:, 1] + h * u[q, 1, 1]), 0, sizes[t][1] - 1).astype(int), np.clip(c[:, 0] + h * u[q, 0, 1], 0, sizes[t][0] - 1).astype(int)] for h in (-2, -1, 0, 1, 2)]
        d = np.max([np.abs(px[i + 1] - px[i]).max(1) for i in range(4)], 0)
        bad += vis[q[d > 0.05]].sum()
    return round(float(bad / max(vis.sum(), 1) * 100), 2)


def item(args):
    iid, out, cache, mats, sizes = args
    sys.path[:] = [p for p in sys.path if '/bpy/' not in p]          # 父进程的 bpy 会把自己的脚本目录塞进来
    import bpy  # noqa: F401
    from . import bl
    back, f = bl.reimport(f'{out}/{iid}.fbx')
    a = merge(back)
    V, T = a['V'], a['T']
    d = V.max(0) - V.min(0)
    size = float(d.max())
    fam = family(iid)
    lo, hi = BUDGET[fam]
    src = merge(load(cache, iid)['arr'])
    r = dict(tris=len(T), size_cm=[round(float(v) * 100, 2) for v in (d[0], d[2], d[1])], min=[round(float(v), 4) for v in V.min(0)], max=[round(float(v), 4) for v in V.max(0)])
    e = []

    def need(ok, msg):
        if not ok:
            e.append(msg)
    need(f['roots'] == [(iid, 'EMPTY')], f'根节点 {f["roots"]}')
    for nm, q in f['local_raw'].items():
        moved = nm != iid and any(k.get('pivot') is not None for k in load(cache, iid)['arr'].values())
        need(max(abs(v) for v in q['r']) < 1e-4 and max(abs(v - 1) for v in q['s']) < 1e-4 and (moved or max(abs(v) for v in q['t']) < 1e-4), f'{nm} 的变换没应用 {q}')
    need(f['direct'], '网格没有直接挂在根下')
    need(f['tri'], '没有三角化')
    need(all(u == ['UV0'] for u in f['uv']), f'UV 层 {f["uv"]}')
    need(all(c == [('Col', 'BYTE_COLOR', 'CORNER')] for c in f['col']), f'顶点色 {f["col"]}')
    need(set(f['materials']) <= set(mats), f'材质不在表里 {set(f["materials"]) - set(mats)}')
    need(lo <= len(T) <= hi, f'面数 {len(T)} 不在 {lo}–{hi}')
    need(a['UV'].min() >= -1e-5 and a['UV'].max() <= 1 + 1e-5, 'UV 出界')
    need(np.abs(a['COL'][..., 3] - 1).max() < 1e-3, '顶点色 A 不是 1')
    need(a['COL'][..., 0].min() >= .54, f'AO 太黑 {a["COL"][..., 0].min():.2f}')
    r['ao'] = [round(float(a['COL'][..., 0].min()), 2), round(float(a['COL'][..., 0].mean()), 2)]
    r['sway_max'] = round(float(a['COL'][..., 1].max()), 2)
    need(len(src['V']) == len(V) and float(cKDTree(V).query(src['V'])[0].max()) < 2e-5, '回导顶点和建模数据对不上')
    if fam in ('plug', 'wear'):
        need(abs(V[:, 2].min()) < 2e-4, f'没贴地 {V[:, 2].min():.4f}')
        ft = V[V[:, 2] < d[2] * .08]                          # 着地那一圈的中心，挂绳伸出去不算
        c = min(((V.max(0) + V.min(0)) / 2, (ft.max(0) + ft.min(0)) / 2), key=lambda q: math.hypot(q[0], q[1]))
        need(math.hypot(c[0], c[1]) < size * .10, f'原点不在底面中间 {c[:2].round(3).tolist()}')
    if fam == 'plug':
        need(size <= .0602, f'超过 6 厘米：{size * 100:.1f}')
    if iid in LONG:
        need(LONG[iid][0] <= size * 100 <= LONG[iid][1], f'尺寸不对 {size * 100:.1f} 厘米')
    n = np.linalg.norm(a['N'], axis=2)
    need(np.abs(n - 1).max() < 1e-2, '法线没归一')
    need((area(V, T) < 1e-13).sum() == 0, f'退化面 {(area(V, T) < 1e-13).sum()}')
    w = views_check(a, mats)
    info = load(cache, iid)['info']
    names = shell_names(a, src, info)
    r['backface_pct'], r['coplanar_pct'] = w['back'], w['coplanar']
    if w['back'] > .05:
        e.append(f'看得见反面 {w["back"]}%，最多在 {w["back_worst"][1]} 的 {names[w["back_worst"][2]]}')
    if w['coplanar'] > .04:
        e.append(f'共面重叠 {w["coplanar"]}%：' + '，'.join(f'{names[x]}/{names[y]}×{z}' for x, y, z in w['coplanar_pairs']))
    if fam != 'chain':
        g, iso = floating(a, size)
        r['groups'] = g
        if g > 1 and iid != 'viewfinder':                  # 取景框是投影出来的光，框和碎光本来就浮着
            e.append(f'悬空 {g - 1} 处：' + '，'.join('+'.join(names[i] for i in q) for q in iso))
    import importlib
    r['stretch_pct'] = stretch(a, mats, sizes, w['vis'], getattr(importlib.import_module(f'gearlib.{fam}'), 'SW_ROWS', 4), f'{out}/tex')
    need(r['stretch_pct'] < 5, f'贴图拉伸 {r["stretch_pct"]}%')
    ic = Image.open(f'{out}/icons/{iid}.png')
    A = np.asarray(ic)[..., 3]
    ys, xs = np.nonzero(A > 128)
    bw, bh = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    r['icon'] = dict(size=list(ic.size), mode=ic.mode, fill=round(max(bw, bh) / 512, 3))
    need(ic.size == (512, 512) and ic.mode == 'RGBA', '图标规格')
    need(max(A[0].max(), A[-1].max(), A[:, 0].max(), A[:, -1].max()) <= 40, '图标碰到边')
    need(.76 <= max(bw, bh) / 512 <= .95, f'图标占比 {max(bw, bh) / 512:.2f}')
    r['errors'] = e
    return iid, r


def shell_names(a, src, info):
    """回导的连通壳 → 建模时的部件名。"""
    t = cKDTree(src['V'])
    # src 里每个顶点属于哪个部件
    owner = {}
    for tr, p in zip(src['T'], src['PID']):
        for v in tr:
            owner[int(v)] = int(p)
    nm = {i['i']: i['name'] or '?' for i in info}
    out = {}
    for p in np.unique(a['PID']):
        v = a['V'][a['T'][np.flatnonzero(a['PID'] == p)[0]]]
        j = t.query(v)[1]
        out[int(p)] = f"{nm.get(owner.get(int(j[0]), -1), '?')}#{int(p)}"
    return out


# ------------------------------------------------------------------ 链：真的环环相扣

def gauss(A, B):
    """两条闭折线的环绕数（逐段立体角之和，精确）。"""
    a0, a1 = A[:, None], np.roll(A, -1, 0)[:, None]
    b0, b1 = B[None], np.roll(B, -1, 0)[None]
    n = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-18)
    r = [b0 - a0, b1 - a0, b1 - a1, b0 - a1]
    c = [n(np.cross(r[i], r[(i + 1) % 4])) for i in range(4)]
    s = sum(np.arcsin(np.clip(np.sum(c[i] * c[(i + 1) % 4], -1), -1, 1)) for i in range(4))
    sg = np.sign(np.sum(np.cross(b1 - b0, a1 - a0) * r[0], -1))
    return float((s * sg).sum() / (4 * math.pi))


def inside(S, V, T, chunk=4000):
    """点在不在闭合壳里（立体角之和）。"""
    out = np.zeros(len(S), bool)
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    for i in range(0, len(S), chunk):
        p = S[i:i + chunk, None]
        a, b, c = A[None] - p, B[None] - p, C[None] - p
        la, lb, lc = (np.linalg.norm(v, axis=2) for v in (a, b, c))
        num = np.sum(a * np.cross(b, c), 2)
        den = la * lb * lc + np.sum(a * b, 2) * lc + np.sum(b * c, 2) * la + np.sum(c * a, 2) * lb
        out[i:i + chunk] = np.abs(np.arctan2(num, den).sum(1) / (2 * math.pi)) > 0.5
    return out


def chain_job(iid, cache):
    sys.path[:] = [p for p in sys.path if '/bpy/' not in p]
    import bpy  # noqa: F401  链的模块要用 mathutils
    from .chain import verify
    return verify(load(cache, iid))


def run(here, out, cache, mats, look, only=None):
    """only: 只查这几件，结果只打印，不写 report.json。"""
    out, cache = str(out), str(cache)
    sizes, tex, tot = {}, {}, 0
    err = {}
    for t in sorted(os.listdir(f'{out}/tex')):
        if not t.endswith('.png'):
            continue
        im = Image.open(f'{out}/tex/{t}')
        b = os.path.getsize(f'{out}/tex/{t}')
        tot += b
        sizes[t] = im.size
        tex[t] = dict(size=list(im.size), bytes=b)
        if any(v > 2048 or v & (v - 1) for v in im.size):
            err.setdefault('textures', []).append(f'{t} {im.size}')
    if tot > 12 * 2 ** 20:
        err.setdefault('textures', []).append(f'合计 {tot / 2 ** 20:.1f} MB')
    used = {m['tex'] for m in mats.values()}
    if used != set(sizes):
        err.setdefault('textures', []).append(f'贴图和材质表对不上 {used ^ set(sizes)}')
    ids = [i for i in NAMES]
    miss = [i for i in ids if not (os.path.exists(f'{out}/{i}.fbx') and os.path.exists(f'{out}/icons/{i}.png'))]
    if miss:
        err['missing'] = miss
    ids = [i for i in ids if i not in miss and (not only or i in only)]
    with ProcessPoolExecutor(4, mp_context=get_context('spawn')) as ex:
        ch = {i: ex.submit(chain_job, i, cache) for i in ids if family(i) == 'chain'}
        fit = ex.submit(lens_fit, cache)
        res = dict(ex.map(item, [(i, out, cache, mats, sizes) for i in ids]))
        chains = {i: q.result() for i, q in ch.items()}
        fit = fit.result()
    for k, v in chains.items():
        if v['errors']:
            res[k]['errors'] += v['errors']
    for k, v in fit.items():
        if k in res and v['inside_pts']:
            res[k]['errors'].append(f"夹子戳进手机 {v['inside_pts']} 点，最深 {v['depth_mm']} 毫米")
    bad = {k: v['errors'] for k, v in res.items() if v['errors']}
    bad.update(err)
    if only:
        print(f'[check] 抽查 {len(ids)} 件：' + ('全部通过' if not bad else f'{len(bad)} 件有问题'))
        for k, v in bad.items():
            print('  ', k, '；'.join(v))
        print('   ', {k: {q: v[q] for q in v if q != 'errors'} for k, v in chains.items()}, fit)
        return
    H = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
    files = {f'{i}.fbx': H(f'{out}/{i}.fbx') for i in ids}
    files.update({f'icons/{i}.png': H(f'{out}/icons/{i}.png') for i in ids})
    files.update({f'tex/{t}': H(f'{out}/tex/{t}') for t in sizes})
    files.update({n: H(f'{out}/{n}') for n in ('materials.json', 'catalog.json') if os.path.exists(f'{out}/{n}')})
    rep = dict(key='gear', ok=not bad, items=len(ids), tris_total=sum(v['tris'] for v in res.values()), textures=tex, textures_mb=round(tot / 2 ** 20, 2), materials=len(mats), problems=bad, chains=chains, lens_fit=fit, detail=res, sha256_16=files)
    p = f'{here}/report.json'
    old = json.loads(open(p, encoding='utf-8').read()) if os.path.exists(p) else {}
    if old.get('repeat'):
        rep['repeat'] = old['repeat']
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'[check] {len(ids)} 件，{rep["tris_total"]} 面，贴图 {rep["textures_mb"]} MB，' + ('全部通过' if not bad else f'{len(bad)} 件有问题'))
    for k, v in bad.items():
        print('  ', k, '；'.join(v))


def lens_fit(cache):
    """镜头挂到手机的接口点上：夹子有没有扎进机身，又是不是真的夹到了。"""
    sys.path[:] = [p for p in sys.path if '/bpy/' not in p]
    import bpy  # noqa: F401
    from .phone import MOUNT
    ph = load(cache, 'phone_player')
    a = merge(ph['arr'])
    T = a['T'][np.isin(a['PID'], [i['i'] for i in ph['info'] if i['name'] in ('case', 'glass')])]      # 壳 + 屏幕合起来才是封闭的机身
    ix = np.unique(T)
    shells = [(a['V'][ix], np.searchsorted(ix, T))]
    rs = np.random.RandomState(0)
    V0, T0 = shells[0]
    Q, qi = sample(V0, T0, .0006, rs)
    surf = cKDTree(Q)
    nq = np.cross(V0[T0[:, 1]] - V0[T0[:, 0]], V0[T0[:, 2]] - V0[T0[:, 0]])
    nq = (nq / np.maximum(np.linalg.norm(nq, axis=1, keepdims=True), 1e-15))[qi]
    allp = cKDTree(sample(a['V'], a['T'], .0008, rs)[0])
    lo, hi = np.min([V.min(0) for V, _ in shells], 0), np.max([V.max(0) for V, _ in shells], 0)
    out = {}
    for iid in ('lens_stock', 'lens_wide', 'lens_macro', 'lens_tele', 'lens_night', 'viewfinder'):
        if not os.path.exists(f'{cache}/{iid}.pkl'):
            continue
        b = merge(load(cache, iid)['arr'])
        S = sample(b['V'], b['T'], .0010, rs)[0] + np.array(MOUNT)
        gap = float(allp.query(S)[0].min()) * 1000
        S = S[np.all((S > lo) & (S < hi), 1)]
        m = np.zeros(len(S), bool)
        for V, T in shells:
            m |= inside(S, V, T)
        d = np.zeros(0)
        if m.any():                                       # 深度按最近那块面的法线量，不受采样间距影响
            j = surf.query(S[m])[1]
            d = np.abs(np.sum((S[m] - Q[j]) * nq[j], 1)) * 1000
        out[iid] = dict(inside_pts=int((d > .4).sum()), depth_mm=round(float(d.max()), 2) if len(d) else 0.0, gap_mm=round(gap, 2))
    return out
