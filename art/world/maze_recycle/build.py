"""回收站迷宫（maze_recycle）一条命令重建：python build.py
步骤：画贴图 → 搭几何 → 烘 AO 到顶点色 → 导 FBX → 写 layout/materials → 存 .blend → 验收 → 预览图。
  --draft 目录   只搭几何和 AO，存成 目录/draft.blend，改图时用
  --out 目录     只把游戏产物写到别处（验收时核对重跑是否一致）
  --no-preview   不渲预览
随机数全部来自固定种子，重跑结果一致。"""
import os, sys
if os.environ.get('PYTHONHASHSEED') != '0': os.environ['PYTHONHASHSEED'] = '0'; os.execv(sys.executable, [sys.executable, *sys.argv])     # FBX 里的对象编号来自 hash，固定住
import bpy                                                       # 必须先于 mathutils
import json, math, time, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
KEY = 'maze_recycle'; ROOT = HERE.parents[2]; OUT = ROOT/'game/Assets/SystemPrompt/Resources/World'/KEY
import plan as PL, geo as G, tex, kit, preview as V, layout as LY
import landmarks as LM
from mathutils import Matrix

HALF = Matrix.Diagonal((-1, -1, 1, 1))                           # 绕 Z 转 180°，场景件导出前左乘
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
              bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
              use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
              path_mode='STRIP', use_custom_props=True)
CUT_X, CUT_Y = (-24.0, 24.0), (44.0, 90.0)                       # 分块线
T0 = time.time()
def say(*a): print(f'[{time.time()-T0:6.1f}s]', *a, flush=True)

def unstick(sc, step=.002, turns=10):
    """两块朝向相同的面落在同一个平面上，在游戏里会闪。把小的那块往外垫 2 毫米；同一零件里跟它顶点重合的面一起动，不裂缝。活动件按开局姿势算。
    一次不能垫得更多：判重叠的窗口是正负 1.1 毫米，垫 3 毫米会一步跨过贴在前面的字和标签，把它们盖住。"""
    from audit import coplanar
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    ps = [*sc.st, *[m['part'] for m in sc.mv.values()]]; p = G.join(ps); v, f = p.v.copy(), p.f; n = len(f); fi = np.tile(np.arange(n), 3); prime = np.array([73856093, 19349663, 83492791, 2654435761])
    h = (np.concatenate([np.repeat(np.arange(len(ps)), [len(q.v) for q in ps])[:, None], np.round(v/2e-4).astype(np.int64)], 1)*prime).sum(1); _, key = np.unique(h, return_inverse=True); key = key.ravel(); order = np.argsort(key, kind='stable'); start = np.searchsorted(key[order], np.arange(key.max()+2)); k = key[f]; e = np.concatenate([k[:, [0, 1]], k[:, [1, 2]], k[:, [2, 0]]]); K = int(key.max())+1; code, rev = e[:, 0]*K+e[:, 1], e[:, 1]*K+e[:, 0]; s = np.argsort(code, kind='stable'); at_ = np.searchsorted(code[s], rev).clip(0, len(s)-1); ok = code[s[at_]] == rev; i, j = fi[ok], fi[s[at_[ok]]]; near = None; left = 0.0; P0 = p.v[f]
    for t in range(turns):
        P = v[f]; N = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); l = np.linalg.norm(N, axis=1); N /= np.maximum(l, 1e-12)[:, None]; d = (P[:, 0]*N).sum(1); pl = lambda o=0: (np.concatenate([np.round(N*60), np.round(d/.02)[:, None]+o], 1).astype(np.int64)*prime).sum(1)
        g = np.nonzero((l > 1e-9) & (True if near is None else np.isin(pl(), np.concatenate([pl(o)[near] for o in (-1, 0, 1)]))))[0]; c = coplanar(P[g], N[g], g); left = sum(q[0] for q in c)
        same = ((N[i]*N[j]).sum(1) > .9995) & (np.abs(((P[j, 0]-P[i, 0])*N[i]).sum(1)) < 1e-3); lab = connected_components(coo_matrix((np.ones(int(same.sum()), np.int8), (i[same], j[same])), (n, n)), False)[1]; A = np.bincount(lab, l/2)      # 平面上连成一片的三角算一块
        x, y = (np.array([q[o] for q in c], int) for o in (2, 3)); w = lab[x] != lab[y]; x, y = x[w], y[w]; a, b = lab[x], lab[y]; fr = ((P0[x, 0]-P0[y, 0])*N[x]).sum(1); small = np.where((fr > 5e-4) | (fr > -5e-4) & ((A[a] < A[b]) | (A[a] == A[b]) & (a > b)), a, b);      # 原来谁在前面就垫谁，本来齐平的垫小的
        say('错开', t+1, '查', len(g), '面，重叠', round(left, 2), '平方米，垫', len(np.unique(small)), '块')
        if not len(a) or t == turns-1: break
        foe = {}; [foe.setdefault(int(x), set()).add(int(y)) for x, y in zip(small, a+b-small)]; vl = np.full(len(v), -1); vl[f.ravel()] = np.repeat(lab, 3); fo = np.argsort(lab, kind='stable'); fs = np.searchsorted(lab[fo], np.arange(lab.max()+2)); I, D = [], []
        for x, ys in foe.items(): F_ = fo[fs[x]:fs[x+1]]; r = np.concatenate([order[start[q]:start[q+1]] for q in np.unique(k[F_])]); r = r[~np.isin(vl[r], list(ys))]; I.append(r); D.append(np.repeat(N[F_[0]][None], len(r), 0))
        I, D = np.concatenate(I), np.concatenate(D); u = np.unique((np.concatenate([I[:, None], np.round(D*60).astype(np.int64)], 1)*prime).sum(1), return_index=True)[1]; np.add.at(v, I[u], D[u]*step); hit = np.zeros(len(v), bool); hit[I[u]] = True; near = hit[f].any(1)
    o = 0; mv = np.linalg.norm(v-p.v, axis=1); say('错开：动了', int((mv > 1e-6).sum()), '个顶点，超过 5 毫米的', int((mv > .005).sum()), '最多', round(float(mv.max())*1000, 1), '毫米')
    for q in ps: q.v = v[o:o+len(q.v)]; o += len(q.v)
    return left

def scene():
    """搭出整座迷宫，返回 Scene（还没变成 Blender 网格）。"""
    sc = LM.Scene(); LM.core(sc); say('墙芯', sum(p.tris for p in sc.st)); marks = [('墙芯', 0)]
    path = PL.explore()['path']
    for nm, fn in (('楼梯', LM.stairs), ('墙面', lambda s: LM.dress_all(s, G.Region(G.patches(0)))), ('运河', LM.canal), ('入口', LM.entry), ('广场', LM.plaza), ('分拣场', LM.yard), ('山谷', LM.valley), ('闸门', LM.gates), ('桥', LM.bridges), ('管线', LM.sewer), ('旧机', LM.graves), ('树', LM.tree), ('压缩仓', LM.boss), ('交互件', lambda s: LM.devices(s, LY.NOTES)), ('地标线', lambda s: LM.route_marks(s, path)), ('墙根', LM.clutter)):
        a, b = sum(p.tris for p in sc.st), sum(m['part'].tris for m in sc.mv.values()); fn(sc); say(nm, sum(p.tris for p in sc.st)-a, '+', sum(m['part'].tris for m in sc.mv.values())-b)
    unstick(sc); return sc

def compact(p, k):
    f = p.f[k]; u, inv = np.unique(f.ravel(), return_inverse=True); return G.Part(p.v[u], inv.reshape(-1, 3), p.uv[k], p.m[k], p.s[k], p.g[u], p.b[k])

def chunks(sc):
    """按约 48 米切块；小零件整件归一块，长零件按三角形归。"""
    ids = []
    for p in sc.st:
        lo, hi = p.v.min(0), p.v.max(0)
        c = p.v[p.f].mean(1)[:, :2] if max(hi[0]-lo[0], hi[1]-lo[1]) > 14 else np.repeat(((lo+hi)/2)[None, :2], len(p.f), 0); ids.append(np.digitize(c[:, 0], CUT_X)*10+np.digitize(c[:, 1], CUT_Y))
    big = G.join(sc.st); ids = np.concatenate(ids); return {f'V_{i//10}_{i%10}': compact(big, ids == i) for i in sorted(set(ids.tolist()))}

def pose_matrix(m, t):
    """活动件从静止姿势走到 t（0..1）时的世界矩阵。"""
    ax = m['axis']/np.linalg.norm(m['axis'])
    if m['kind'] == 'slide': return Matrix.Translation(tuple(m['o']+ax*m['amount']*t))
    return Matrix.Translation(tuple(m['o']))@Matrix.Rotation(math.radians(m['amount']*t), 4, tuple(ax))

THIN = ('M_Decal', 'M_Glass', 'M_Bubble', 'M_Sludge')              # 贴花和透明件只受遮蔽，不去遮别人
CAP = 349500                                                 # 规格上限 35 万
def eyes(step=2.4):
    """走道、坡道、桥面上每隔两米多一双眼睛，高低交替：人眼 1.6 米、跟随镜头 3 米。"""
    from dress import Locate
    loc = Locate(G.Region(G.patches(0))); out = []
    for i, x in enumerate(np.arange(-69, 69.1, step)):
        for j, y in enumerate(np.arange(-2, 137.1, step)):
            k, z = loc(np.array((x, y)))
            if k in ('flat', 'ramp', 'bridge'): out.append((float(x), float(y), float(z)+(1.6 if (i+j) % 2 else 3.0)))
    return out

def bake_ao(p, must, pad, cap, samples=40, dist=3.2):
    """整座迷宫一次烘完。返回 (每个三角角点的 R 通道, 哪些面留下)。
    采样点从角点往面心缩一点再离面 4 毫米：角点常常埋在别的零件里，直接在角点采会整面发黑。
    留哪些面：每双眼睛放一盏点光，烘出来的亮度乘面积，正好是这个面在所有眼睛里一共占多大视角。
    照不到的剔掉；还超过 cap，就从占得最小的开始剔。must 里的面和朝天的大面（俯视图要用）不动。"""
    P = p.v[p.f]; d = P.mean(1, keepdims=True)-P; L = np.linalg.norm(d, axis=2, keepdims=True); nn = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); ar = np.linalg.norm(nn, axis=1); nn /= ar[:, None]; ar = ar/2; Q = P+d*np.minimum(.4/L, .3)+nn[:, None]*.004
    s = bpy.context.scene; old = s.world; w = bpy.data.worlds.new('AO'); s.world = w; w.light_settings.distance = dist; pm = bpy.data.materials.new('Bake'); pm.use_nodes = True; mats = {m: pm for m in G.MATS}
    s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.seed = 0; c.use_denoising = False; c.use_adaptive_sampling = False
    A = V.mesh('BakeA', compact(p, ~np.isin(p.m, [G.MI[k] for k in THIN])), mats)
    def bake(Q, n, spp, **kw):
        c.samples = spp; B = V.mesh('BakeB', G.Part(Q.reshape(-1, 3), np.arange(n*3).reshape(-1, 3), np.zeros((n, 3, 2)), 0, False), mats); assert len(B.data.polygons) == n, ('有重复面', len(B.data.polygons), n)
        for a in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_camera'): setattr(B, a, False)
        bpy.ops.object.select_all(action='DESELECT'); B.select_set(True); bpy.context.view_layer.objects.active = B; bpy.ops.object.bake(target='VERTEX_COLORS', **(kw or dict(type='AO'))); a = np.empty(n*12, np.float32); B.data.color_attributes['Col'].data.foreach_get('color', a); me = B.data; bpy.data.objects.remove(B); bpy.data.meshes.remove(me); return a.reshape(-1, 4)[:, 0].astype(float)
    edge = np.linalg.norm(P-np.roll(P, 1, 1), axis=2).max(1); ao = np.clip(bake(Q, len(p.f), samples), 0, 1); say('环境光遮蔽', len(p.f)); lit = ao.reshape(-1, 3).max(1) > .12; n = len(p.f); free = ~must
    k = np.nonzero(free & (~lit | (edge > 1.5)))[0]; j = np.nonzero(free & lit)[0]; q = P[k]; g = q.mean(1, keepdims=True); mid = (q+np.roll(q, -1, 1))/2; pull = lambda x: x+(g-x)*np.minimum(.03/np.maximum(1e-6, np.linalg.norm(g-x, axis=2, keepdims=True)), .3)
    grp = [(j, Q[j])]+[(k, u+nn[k][:, None]*.004) for u in (pull(q), pull(mid), np.einsum('sk,tkc->tsc', np.array([[1/3, 1/3, 1/3], [.6, .2, .2], [.2, .55, .25]]), q))]; S = np.concatenate([u for _, u in grp])
    w.use_nodes = True; [setattr(q_.inputs['Strength'], 'default_value', 0.0) for q_ in w.node_tree.nodes if q_.type == 'BACKGROUND']; c.light_sampling_threshold = 0; ld = bpy.data.lights.new('Eye', 'POINT'); ld.energy = 4*math.pi**2; ld.shadow_soft_size = 0; lamps = []         # 标定过：正对着、隔一米，烘出来正好是 1
    for e in eyes(): o = bpy.data.objects.new('Eye', ld); o.location = e; s.collection.objects.link(o); lamps.append(o)
    E = bake(S, len(S), 6, type='DIFFUSE', pass_filter={'DIRECT'}).reshape(-1, 3); id_ = np.concatenate([i for i, _ in grp]); mean = np.bincount(id_, E.mean(1), n)/np.maximum(1, np.bincount(id_, minlength=n)); top_ = np.zeros(n); np.maximum.at(top_, id_, E.max(1))
    # 上面每面只试了几处、每处抽几盏灯，估不准：大面只露一小块，或者小面凹在框里、只有正前方几双眼睛看得到。估值偏低的再来一遍，两次按抽样数合并：大面、长条铺细格子，小面每处多抽几盏
    def dense(f, m2, spp):
        U = []; ids = []
        for m in np.unique(m2):
            h = f[m2 == m]; t = [((a, b), (a+1, b), (a, b+1)) for a in range(m) for b in range(m-a)]+[((a+1, b), (a+1, b+1), (a, b+1)) for a in range(m) for b in range(m-a-1)]
            B = np.array([[[1-(a+b)/m, a/m, b/m] for a, b in q_] for q_ in t]); B = B*.8+B.mean(1, keepdims=True)*.2; U.append(np.einsum('tsk,fkc->ftsc', B, P[h]).reshape(-1, 3, 3)+np.repeat(nn[h], len(t), 0)[:, None]*.004); ids.append(np.repeat(h, len(t)))
        U = np.concatenate(U); ids = np.concatenate(ids); E = bake(U, len(U), spp, type='DIFFUSE', pass_filter={'DIRECT'}).reshape(-1, 3); add = np.bincount(ids, E.mean(1), n)/np.maximum(1, np.bincount(ids, minlength=n)); np.maximum.at(top_, ids, E.max(1)); say('补采', len(f), '面', len(U), '处，补回', int((add[f] > 0).sum())); return add
    J1 = np.maximum(mean*ar, top_*np.minimum(ar, .01)); big = (ar > .12) | (edge > 1.2); f = np.nonzero(free & (J1 < .002) & (big | (ar > .002) & (ao.reshape(-1, 3).max(1) > .01)))[0]; w1 = np.bincount(id_, minlength=n)*6.0
    m2 = np.where(big[f], np.clip(np.ceil(np.maximum(np.sqrt(ar[f]/.07), edge[f]/.9)), 2, 20), 2).astype(int)
    for g_, spp in ((m2 > 3, 6), (m2 < 4, 14)): h = f[g_]; w2 = m2[g_]**2*float(spp); mean[h] = (mean[h]*w1[h]+dense(h, m2[g_], spp)[h]*w2)/(w1[h]+w2)
    for o in lamps: bpy.data.objects.remove(o)
    bpy.data.lights.remove(ld); I = np.maximum(mean*ar, top_*np.minimum(ar, .01))
    pair = (np.einsum('ij,ij->i', nn[:-1], nn[1:]) > .9998) & ((p.f[:-1][:, :, None] == p.f[1:][:, None, :]).any(2).sum(1) >= 2); J = I.copy(); J[:-1] = np.maximum(J[:-1], np.where(pair, I[1:], 0)); J[1:] = np.maximum(J[1:], np.where(pair, I[:-1], 0))      # 四边形的两半同进退
    up = lit & (nn[:, 2] > .8) & (ar > .03) & ~pad; keep = must | up | (ar > 1) & (nn[:, 2] > -.8) & ~pad      # 一平米以上的大面常常只露一条窄缝，采不准，除了朝下的都留
    r = np.nonzero(~keep & (J > 0))[0]; r = r[np.argsort(-J[r], kind='stable')]; e_ = np.nonzero(~keep & (J <= 0) & (ar > .15) & ~pad)[0]; e_ = e_[np.argsort(-ar[e_], kind='stable')]; nv = len(r); r = np.concatenate([r, e_]);      # 名额有富余，就把没采到光的大面也留下：大面只露一条缝时可能漏采
    m_ = max(0, cap-int(keep.sum())); keep[r[:m_]] = True
    say('眼睛', len(lamps), '看不见', int((free & (J <= 0)).sum()), '看得见但为面数剔掉', max(0, nv-m_), '剔到的视角（球面度，所有眼睛合计）', float('%.2g' % (J[r[m_]] if len(r) > m_ else 0)), '保底留下的大面', max(0, min(m_, len(r))-nv), '最小', round(float(ar[r[min(m_, len(r))-1]]), 2)); seen = keep
    me = A.data; bpy.data.objects.remove(A); bpy.data.meshes.remove(me)
    s.world = old; bpy.data.worlds.remove(w); bpy.data.materials.remove(pm); m = np.repeat(p.m, 3)
    # 同一顶点（平滑面按顶点号，平面按位置+法线+材质）取平均，相邻三角之间不出接缝
    I = np.concatenate([np.round(P.reshape(-1, 3)*500), np.round(np.repeat(nn, 3, 0)*40), m[:, None]], 1).astype(np.int64); h = (I*np.array([73856093, 19349663, 83492791, 2654435761, 1640531527, 97531, 1000003])).sum(1); sm = np.repeat(p.s, 3); h[sm] = -1-p.f.ravel()[sm]
    ok = np.repeat(seen, 3); _, inv = np.unique(h, return_inverse=True); ao = (np.bincount(inv, ao*ok)/np.maximum(1, np.bincount(inv, ok.astype(float))))[inv]
    v = .55+.45*np.clip(ao*1.12, 0, 1)**.9; v = np.where(np.isin(m, [G.MI[k] for k in ('M_Lamp', 'M_Glass', 'M_Bubble')]), 1.0, np.where(m == G.MI['M_Screen'], np.maximum(v, .86), v)); return np.round(v*255)/255, seen

def objects(sc, mats):
    parts = chunks(sc); names = list(parts); ps = list(parts.values())
    for n, m in sc.mv.items():
        M = pose_matrix(m, m['ao'])@Matrix.Translation(tuple(-m['o'])); names.append(n); ps.append(m['part'].xf(np.array(M)))
    vol = []                                                 # 开关件扫过的空间：里头的静态面现在被挡着，以后会露出来，不能剔
    for m in sc.mv.values():
        if m['on'] != 'switch': continue
        V_ = np.concatenate([m['part'].xf(np.array(pose_matrix(m, t)@Matrix.Translation(tuple(-m['o'])))).v for t in (0, .5, 1)]); vol.append((V_.min(0)-.15, V_.max(0)+.15))
    p = G.join(ps); pad = p.b >= 9; ns = sum(len(q.f) for q in parts.values()); c = p.v[p.f].mean(1); must = np.isin(p.m, [G.MI[k] for k in THIN]) | (np.arange(len(p.f)) >= ns) | np.any([((c > lo) & (c < hi)).all(1) for lo, hi in vol], 0)
    for q in ps: q.b = np.where(q.b >= 9, q.b-10, q.b)
    ao, seen = bake_ao(p, must, pad, CAP, int(sys.argv[sys.argv.index('--ao')+1]) if '--ao' in sys.argv else 40); k = 0; st, mv = {}, {}; say('剔掉的面', int((~seen).sum()))
    for n, p in zip(names, ps):
        a, q = ao[k*3:(k+len(p.f))*3], seen[k:k+len(p.f)]; k += len(p.f)
        if n in parts: st[n] = V.mesh(n, compact(p, q), mats, ao=a[np.repeat(q, 3)])
        else: mv[n] = V.mesh(n, sc.mv[n]['part'], mats, tuple(sc.mv[n]['o']), ao=np.ones_like(a) if n == 'A_Bubble404' else a)
    bpy.context.view_layer.update(); return st, mv

def plain(name, v, f, o=(0, 0, 0)):
    me = bpy.data.meshes.new(name); v = np.asarray(v, float)-np.asarray(o, float); me.from_pydata(v.tolist(), [], [tuple(t) for t in np.asarray(f).tolist()]); me.update(); ob = bpy.data.objects.new(name, me); ob.location = o; bpy.context.scene.collection.objects.link(ob); return ob

def colliders(sc):
    v, f, R = LY.static_collider(sc.block); u, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True); f = inv.ravel()[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; out = {'C_static': plain('C_static', u, f)}
    for n, c in sc.col.items(): a, b = LY.mover_collider(c); out['C_'+n] = plain('C_'+n, a, b, tuple(sc.mv[n]['o']))
    return out

def steady():
    """FBX 头里写着导出时刻，钉死它，重跑就逐字节一致。"""
    import datetime as D, types, io_scene_fbx.export_fbx_bin as X
    class Fixed(D.datetime):
        @classmethod
        def now(cls, tz=None): return cls(2026, 4, 1, 3, 0)
    X.datetime = types.SimpleNamespace(datetime=Fixed, timedelta=D.timedelta, timezone=D.timezone)

def export(path, root, objs):
    """根是原点处的 Empty；网格直接挂在下面，180° 预转写进顶点，物体自身没有旋转缩放。"""
    r = bpy.data.objects.new(root, None); bpy.context.scene.collection.objects.link(r); old = {}
    for o in objs:
        old[o] = o.matrix_world.copy(); o.data.transform(HALF); o.parent = r; o.matrix_world = Matrix.Translation(HALF@old[o].translation)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); r.select_set(True)
    for o in objs: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = r; bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    for o in objs: o.parent = None; o.data.transform(HALF); o.matrix_world = old[o]
    bpy.data.objects.remove(r); bpy.context.view_layer.update()

def main():
    draft = pathlib.Path(sys.argv[sys.argv.index('--draft')+1]) if '--draft' in sys.argv else None; alt = pathlib.Path(sys.argv[sys.argv.index('--out')+1]) if '--out' in sys.argv else None; out = draft/'out' if draft else alt or OUT; steady(); out.mkdir(parents=True, exist_ok=True)
    R, _ = tex.build(out/'tex') if not (draft and (draft/'atlas.json').exists() and '--tex' not in sys.argv) else (json.loads((draft/'atlas.json').read_text()), 0)
    if draft: (draft/'atlas.json').write_text(json.dumps(R))
    kit.init(R); say('贴图'); V.reset(); mats = V.materials(out/'tex'); sc = scene(); st, mv = objects(sc, mats); say('网格和 AO')
    tris = {o.name: len(o.data.polygons) for o in [*st.values(), *mv.values()]}; say('三角面', sum(tris.values()), {k: v for k, v in tris.items() if k[0] == 'V'}, 'A_', sum(v for k, v in tris.items() if k[0] == 'A'))
    col = colliders(sc); say('碰撞体', {k: len(o.data.polygons) for k, o in col.items() if k == 'C_static'}, sum(len(o.data.polygons) for o in col.values()))
    L, names = LY.layout(sc); (out/'layout.json').write_text(json.dumps(L, ensure_ascii=False, indent=None, separators=(',', ':')).replace('],"', '],\n"').replace('},{', '},\n{'), encoding='utf-8'); used = {s.material.name for o in [*st.values(), *mv.values()] for s in o.material_slots}; (out/'materials.json').write_text(json.dumps({k: v for k, v in V.MATERIALS.items() if k in used}, ensure_ascii=False, indent=1), encoding='utf-8')
    rig = {n: dict(kind=m['kind'], axis=m['axis'].tolist(), amount=m['amount'], o=m['o'].tolist(), on=m['on'], ao=m['ao']) for n, m in sc.mv.items()}; bpy.context.scene['rig'] = json.dumps(rig); bpy.context.scene['atlas'] = json.dumps(R)
    if not draft:
        export(out/f'{KEY}.fbx', KEY, [*st.values(), *mv.values()]); export(out/f'{KEY}_col.fbx', KEY+'_col', list(col.values())); say('FBX')
        if alt: return
    c = bpy.data.collections.new('Colliders'); bpy.context.scene.collection.children.link(c)
    for o in col.values(): bpy.context.scene.collection.objects.unlink(o); c.objects.link(o)
    c.hide_render = c.hide_viewport = True; blend = (draft/'draft.blend') if draft else HERE/f'{KEY}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=not draft, relative_remap=not draft); say('存盘', blend.stat().st_size//1024, 'KB')
    if draft: return
    import subprocess
    subprocess.run([sys.executable, str(HERE/'verify.py')], check=True)
    if '--no-preview' not in sys.argv: subprocess.run([sys.executable, str(HERE/'audit.py')], check=True); subprocess.run([sys.executable, str(HERE/'preview.py'), 'final'], check=True)
    say('完成')

if __name__ == '__main__': main()
