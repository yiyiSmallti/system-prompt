"""给远景简模挑摆法：近景和简模在 40 米外并排渲，糊到人眼分辨不出叶子的程度再逐像素比，差得最少的那组写进 grow.FARPICK。
有叶丛离了枝的（和 build.py 验收同一条判据）直接淘汰。
用法: python pick_far.py 贴图目录 [树名,树名|all] [种子数] ['[{参数},…]'] [对比图.jpg]
贴图目录先用 paint.py 画好。只有近景模型改了才需要重跑。"""
import sys, time
from types import SimpleNamespace
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import grow, preview, raster
from build import geometry

BG, W, PX = np.array([.62, .82, .98]) * 255, 360, 24.       # 40 米处 1 米 24 像素，和 1080p、60° 视角差不多


def setup(tex):
    sky = raster.gtex(np.dstack([np.full((8, 16), v, np.float32) for v in (*BG / 255, 1.)]))
    raster.sky_texture = lambda *a, **k: sky
    return preview.scene(SimpleNamespace(tex=tex, fbx=None, sun=None, out='.'), haze=('#FFFFFF', 1e6, 1., 0.))


def views(S, g, n=8, a0=20):
    out = []
    for k in range(n):
        for i in S.geo:
            S.geo[i] = []
        S.batch = S.smap = None
        S.add(g, (0, 0, 0), 360 / n * k + a0); S.bake(); S.shadow_map((0, 0, 4), 9, size=1024)
        x = np.asarray(S.shot(None, (0, -40, 1.6), (0, 0, 5.6), 36 / (W / PX / 40), W, W, 2), np.float32)
        m = np.abs(x - BG).max(2) > 24
        m[int(W * .78):] = False
        out.append((x, m, ndi.gaussian_filter(x, (3, 3, 0))))
    return out


def score(A, B):
    """跳变（糊过以后的平均色差）、轮廓重合率、平均色差 RGB。"""
    r = []
    for (x, ma, bx), (y, mb, by) in zip(A, B):
        u = ma | mb
        r.append([np.abs(bx - by).mean(2)[u].mean(), (ma & mb).sum() / u.sum(), *(y[mb].mean(0) - x[ma].mean(0))])
    return np.mean(r, 0)


def far_arrays(name, seed, kw):
    f, (off, k) = grow.FARFN[name](seed, **kw), grow.FITS[name]
    f.P = [(p - off) * k for p in f.P]
    f.P = [np.c_[p[:, :2], np.maximum(p[:, 2], 0)] for p in f.P]
    return f.arrays()


if __name__ == '__main__':
    tex, ids = sys.argv[1], list(grow.FARPICK) if len(sys.argv) < 3 or sys.argv[2] == 'all' else sys.argv[2].split(',')
    n, G = int(sys.argv[3]) if len(sys.argv) > 3 else 16, eval(sys.argv[4]) if len(sys.argv) > 4 else None
    S, rows = setup(tex), []
    for i in ids:
        t = time.time()
        m, f = grow.ASSETS[i][0]()
        A = views(S, m.arrays()); now = score(A, views(S, f.arrays()))
        print(f'{i:13s} 现用 {grow.FARPICK[i]} 跳变 {now[0]:5.2f} 重合 {now[1]:.2f}', flush=True)
        for kw in G or [grow.FARPICK[i][1]]:
            F = [far_arrays(i, s, kw) for s in range(n)]
            R, loose = [score(A, views(S, f)) for f in F], [geometry(i, f, ['M_Plants_Bark'])['floating'] for f in F]
            o = np.argsort([r[0] + 100 * (q > 0) for r, q in zip(R, loose)]); b = R[o[0]]
            print(f'{i:13s} {str(kw):34s} 中位 {np.median([r[0] for r in R]):5.2f} 最好 {b[0]:5.2f} 种子 {o[0]} 飘块 {loose[o[0]]}（{sum(q == 0 for q in loose)}/{n} 组没有） 重合 {b[1]:.2f} 色差 {b[2]:+.0f} {b[3]:+.0f} {b[4]:+.0f}  次好 {o[1:4].tolist()}', flush=True)
            if len(sys.argv) > 5:
                B = views(S, F[o[0]])
                rows.append(np.hstack([q for k in (0, 2, 5) for q in (A[k][0], B[k][0])]))
        print(f'{i:13s} {time.time() - t:.0f} s', flush=True)
    if rows:
        Image.fromarray(np.vstack(rows).astype(np.uint8)).save(sys.argv[5], quality=92)
