"""建模总装：装配、碰撞、路网、剔除、遮蔽、远景，结果存成一个中间文件给导出和出图用。"""
import pickle, sys, time
import numpy as np
import bpy
import mat, scene, solid, walk, cull, ao, far

LIMIT, FILL = 299600, 2700                                   # 面数上限；其中留给补背面的
OPQ = ('Ground', 'Wall', 'Wood', 'Roof', 'Paint', 'Print', 'Sign', 'Window', 'Lamp')


def pack(g, a, keep, col=None):
    F = a['F'][keep]; R = a['AO'][a['F']][keep] if col is None else col[keep]; C = np.stack([np.clip(R, .55, 1), a['WD'][F], np.repeat(a['RN'][keep][:, None], 3, 1), np.ones(F.shape)], -1); return dict(V=a['V'], F=F, UV=a['UV'][keep], MI=a['MI'][keep], SM=a['SM'][keep], OB=a['OB'][keep], COL=C.astype(np.float32), objs=g.objs, objo=g.objo)


def run(cache, texdir, out, fast=False):
    t = time.time(); log = lambda *x: print(f'[{time.time() - t:5.1f}s]', *x, flush=True)
    g, L_, I = scene.make(cache); log('装配', g.tris(), {k: v[0] for k, v in I['rep'].items()})
    C = solid.build(g, L_, I); log('碰撞', {k: len(f) for k, (_, f) in C.items()}); nv = walk.build(L_, *C['C_static']); log('路网', len(L_.nodes), len(L_.edges), '可达格', int(nv.ok.sum()))
    a = g.arrays(); op = [mat.NAMES.index('M_OT_' + n) for n in OPQ]; F, V = a['F'], a['V']; m = len(F)
    if fast: s = np.zeros(m)
    else: s = cull.sight(a, cull.eyes(I), op); s1 = cull.close(a, s, op); log('剧情机位找回', int(((s < 0) & (s1 >= 0)).sum())); s = s1
    p = V[F]; e = np.stack([np.linalg.norm(p[:, i] - p[:, j], axis=1) for i, j in ((0, 1), (1, 2), (2, 0))], 1); hgt = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / np.maximum(e.max(1), 1e-9); dist = np.maximum(s, .1); thin = np.where((s > 0) & ~a['SM'], hgt / dist, 9.); air = (s > 38) & (hgt / dist < .003); keep = (s >= 0) & ~air; a0 = a; clear = [mat.NAMES.index('M_OT_Water'), mat.NAMES.index('M_OT_Glass')]
    if not fast:                                            # air：只在高空、外路才看得到的细碎面
        back = cull.regain(a, keep, s < 0, cull.eyes(I), clear) > 0; keep |= back; log('剔除 看不见', int((s < 0).sum()), '误剔找回', int(back.sum()), '远处细碎', int(air.sum()), '剩', int(keep.sum())); lim = .0008
        for _ in range(9):                                  # 细边捏合成直角，捏不成的才去掉；面数不够就把阈值抬一点
            kill = keep & (thin < lim); V2, k2 = cull.fuse(a, keep, kill, dist); k2 &= ~kill
            if k2.sum() <= LIMIT - FILL: break
            lim *= 1.15
        log('捏合细边', int((keep & ~k2).sum()), '阈值', round(lim * 1000, 2), '毫弧度'); a = dict(a, V=V2); keep = k2
        cull._G['leaf'] = mat.NAMES.index('M_OT_Leaf'); bk, nh, c = cull.leaks(a, keep, cull.eyes(I), clear); b0 = cull.leaks(a, keep, np.vstack([e for _, e in cull.story().values()]), clear, None, 16000)[0]; o = ~np.isin(bk, b0); bk, c = bk[o], c[o]; room = LIMIT - int(keep.sum()) - len(b0)      # b0：剧情机位看得到的背面，优先补
        if len(bk) > room: bk = bk[np.argsort(-c, kind='stable')[:room]]
        bk = np.sort(np.concatenate([b0, bk]))
        a = cull.twin(a, bk); keep = np.concatenate([keep, np.ones(len(bk), bool)]); log('补背面', len(bk), '命中', nh, '共', int(keep.sum()))
    F, V = a['F'], a['V']; m = len(F)
    occ = np.isin(a['MI'], op) & (a['OB'] == 0) & keep; do = keep & np.isin(a['MI'], op) & ~np.isin(a['MI'], [mat.NAMES.index('M_OT_Lamp')]); O = np.zeros((m, 3)) if fast else ao.bake(V, F, a['SM'], occ, do); R = a['AO'][F] ** .75 * (1 - .38 * np.clip(O, 0, 1) ** .9); log('遮蔽')
    far_g, rep = far.build(a0, I, L_, g.tags, texdir); fa = far_g.arrays(); log('远景', far_g.tris(), rep)
    D = dict(near=pack(g, a, keep, R), far=pack(far_g, fa, np.ones(len(fa['F']), bool)), col=C, layout=L_.json(), rep=I['rep'], tris=dict(near=int(keep.sum()), far=far_g.tris(), col=sum(len(f) for _, f in C.values())), L_=L_); pickle.dump(D, open(out, 'wb'), 4); log('写好', D['tris']); return D
