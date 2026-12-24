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

def scene():
    """搭出整座迷宫，返回 Scene（还没变成 Blender 网格）。"""
    sc = LM.Scene(); LM.core(sc); say('墙芯', sum(p.tris for p in sc.st)); marks = [('墙芯', 0)]
    path = PL.explore()['path']
    for nm, fn in (('楼梯', LM.stairs), ('墙面', lambda s: LM.dress_all(s, G.Region(G.patches(0)))), ('运河', LM.canal), ('入口', LM.entry), ('广场', LM.plaza), ('分拣场', LM.yard), ('山谷', LM.valley), ('闸门', LM.gates), ('桥', LM.bridges), ('管线', LM.sewer), ('旧机', LM.graves), ('树', LM.tree), ('压缩仓', LM.boss), ('交互件', lambda s: LM.devices(s, LY.NOTES)), ('地标线', lambda s: LM.route_marks(s, path))):
        a, b = sum(p.tris for p in sc.st), sum(m['part'].tris for m in sc.mv.values()); fn(sc); say(nm, sum(p.tris for p in sc.st)-a, '+', sum(m['part'].tris for m in sc.mv.values())-b)
    return sc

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
def bake_ao(p, samples=48, dist=3.2):
    """整座迷宫一次烘完。返回 (每个三角角点的 R 通道, 哪些面看得见)。
    采样点从角点往面心缩一点再离面 4 毫米：角点常常埋在别的零件里，直接在角点采会整面发黑。
    三个采样点一条光线都出不去的小面，是被包死的面，直接剔掉。"""
    P = p.v[p.f]; d = P.mean(1, keepdims=True)-P; L = np.linalg.norm(d, axis=2, keepdims=True); nn = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None]; Q = P+d*np.minimum(.4/L, .3)+nn[:, None]*.004
    s = bpy.context.scene; old = s.world; w = bpy.data.worlds.new('AO'); s.world = w; w.light_settings.distance = dist; pm = bpy.data.materials.new('Bake'); pm.use_nodes = True; mats = {m: pm for m in G.MATS}
    s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.seed = 0; c.use_denoising = False; c.use_adaptive_sampling = False
    A = V.mesh('BakeA', compact(p, ~np.isin(p.m, [G.MI[k] for k in THIN])), mats); n = len(p.f); B = V.mesh('BakeB', G.Part(Q.reshape(-1, 3), np.arange(n*3).reshape(-1, 3), p.uv, p.m, False), mats); assert len(B.data.polygons) == n, ('有重复面', len(B.data.polygons), n)
    for a in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_camera'): setattr(B, a, False)
    bpy.ops.object.select_all(action='DESELECT'); B.select_set(True); bpy.context.view_layer.objects.active = B; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); a = np.empty(n*12, np.float32); B.data.color_attributes['Col'].data.foreach_get('color', a); ao = np.clip(a.reshape(-1, 4)[:, 0], 0, 1).astype(float)
    for o in (A, B): me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    s.world = old; bpy.data.worlds.remove(w); bpy.data.materials.remove(pm); m = np.repeat(p.m, 3)
    edge = np.linalg.norm(P-np.roll(P, 1, 1), axis=2).max(1); seen = (ao.reshape(-1, 3).max(1) > 1.5/samples) | (edge > 2.6) | np.isin(p.m, [G.MI[k] for k in THIN])
    # 同一顶点（平滑面按顶点号，平面按位置+法线+材质）取平均，相邻三角之间不出接缝
    I = np.concatenate([np.round(P.reshape(-1, 3)*500), np.round(np.repeat(nn, 3, 0)*40), m[:, None]], 1).astype(np.int64); h = (I*np.array([73856093, 19349663, 83492791, 2654435761, 1640531527, 97531, 1000003])).sum(1); sm = np.repeat(p.s, 3); h[sm] = -1-p.f.ravel()[sm]
    ok = np.repeat(seen, 3); _, inv = np.unique(h, return_inverse=True); ao = (np.bincount(inv, ao*ok)/np.maximum(1, np.bincount(inv, ok.astype(float))))[inv]
    v = .55+.45*np.clip(ao*1.12, 0, 1)**.9; v = np.where(np.isin(m, [G.MI[k] for k in ('M_Lamp', 'M_Glass', 'M_Bubble')]), 1.0, np.where(m == G.MI['M_Screen'], np.maximum(v, .86), v)); return np.round(v*255)/255, seen

def objects(sc, mats):
    parts = chunks(sc); names = list(parts); ps = list(parts.values())
    for n, m in sc.mv.items():
        M = pose_matrix(m, m['ao'])@Matrix.Translation(tuple(-m['o'])); names.append(n); ps.append(m['part'].xf(np.array(M)))
    ao, seen = bake_ao(G.join(ps), int(sys.argv[sys.argv.index('--ao')+1]) if '--ao' in sys.argv else 48); k = 0; st, mv = {}, {}; say('剔掉看不见的面', int((~seen).sum()))
    vol = []                                                 # 开关件扫过的空间：里头的静态面现在被挡着，以后会露出来，不能剔
    for m in sc.mv.values():
        if m['on'] != 'switch': continue
        V_ = np.concatenate([m['part'].xf(np.array(pose_matrix(m, t)@Matrix.Translation(tuple(-m['o'])))).v for t in (0, .5, 1)]); vol.append((V_.min(0)-.15, V_.max(0)+.15))
    for n, p in zip(names, ps):
        a, q = ao[k*3:(k+len(p.f))*3], seen[k:k+len(p.f)]; k += len(p.f); c = p.v[p.f].mean(1)
        if n in parts: q = q | np.any([((c > lo) & (c < hi)).all(1) for lo, hi in vol], 0)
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
    if '--no-preview' not in sys.argv: subprocess.run([sys.executable, str(HERE/'preview.py'), 'final'], check=True)
    say('完成')

if __name__ == '__main__': main()
