"""Delete geometry of an inner layer that can never be seen (hidden behind body + outer layers from every direction),
keeping a ring margin for animation. Then rebuild the stack height field from the culled layers.
Usage: blender -b -P article_cull.py -- target:occ1+occ2+... [target:...] [--stack k1,k2,...]
"""
import bpy, bmesh, sys, os, math, numpy as np
sys.path.append(r'C:\Users\olear\AppData\Roaming\Python\Python313\site-packages')
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
RB = 'Z:/characters/production/character_pipeline/wardrobe_core4/rebind'
A = RB + '/astaroth/articles'
args = sys.argv[sys.argv.index('--') + 1:]
stack_keys = []
if '--stack' in args:
    i = args.index('--stack'); stack_keys = args[i + 1].split(','); args = args[:i]
bpy.ops.wm.open_mainfile(filepath=RB + '/astaroth/astaroth_costume_rebind_v001_pre_bandfit.blend', load_ui=False)
sc = bpy.context.scene
arm = bpy.data.objects['root']
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
body = bpy.data.objects['SKM_Astaroth_BodyMesh_LOD0']
def mesh_arrays(o):
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
    me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', t)
    return co, t.reshape(-1, 3)
LOADED = {}
def load(k):
    if k in LOADED: return LOADED[k]
    fn = f'{A}/fit/{k}_cull.blend' if os.path.exists(f'{A}/fit/{k}_cull.blend') and k in CULLED else f'{A}/fit/{k}_fit.blend'
    with bpy.data.libraries.load(fn) as (src, dst): dst.objects = [n for n in src.objects if n.startswith('AS_ART_')]
    o = dst.objects[0]; sc.collection.objects.link(o); bpy.context.view_layer.update()
    LOADED[k] = o; return o
CULLED = set()
n = 64; gr = (1 + 5 ** 0.5) / 2
DIRS = np.array([[math.cos(2 * math.pi * i / gr) * math.sqrt(1 - (1 - 2 * (i + 0.5) / n) ** 2),
                  math.sin(2 * math.pi * i / gr) * math.sqrt(1 - (1 - 2 * (i + 0.5) / n) ** 2), 1 - 2 * (i + 0.5) / n] for i in range(n)])
for spec in args:
    tk, occ = spec.split(':'); occ = occ.split('+')
    tgt = load(tk)
    V, T = mesh_arrays(tgt)
    PV, PT = [], []; off = 0
    for o in [body] + [load(k) for k in occ]:
        v, t = mesh_arrays(o); PV.append(v); PT.append(t + off); off += len(v)
    bvh = BVHTree.FromPolygons(np.vstack(PV).tolist(), np.vstack(PT).tolist(), all_triangles=True)
    me = tgt.data
    VN = np.zeros_like(V); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    for k in range(3): np.add.at(VN, T[:, k], fn)
    VN /= np.maximum(np.linalg.norm(VN, axis=1, keepdims=True), 1e-12)
    vis = np.zeros(len(V), bool)
    for i in range(len(V)):
        p = V[i]; nrm = VN[i]; cnt_ = 0
        for dv in DIRS:
            if dv @ nrm < 0.3: continue
            h = bvh.ray_cast(Vector(p + dv * 0.003), Vector(dv), 3.0)
            if h[0] is None:
                cnt_ += 1
                if cnt_ >= 2: vis[i] = True; break
    ev = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
    keep = vis.copy()
    for _ in range(4):
        k2 = keep.copy(); k2[ev[keep[ev[:, 0]], 1]] = True; k2[ev[keep[ev[:, 1]], 0]] = True; keep = k2
    # also keep anything within 2.5 cm of a visible vertex (other wall / nearby folds)
    kdv = cKDTree(V[vis]) if vis.any() else None
    if kdv is not None:
        d, _ = kdv.query(V); keep |= d < 0.015
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(~keep)[0]], context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()
    print('CULL', tk, 'verts', len(V), 'visible', int(vis.sum()), 'kept', int(keep.sum()), flush=True)
    bpy.data.libraries.write(f'{A}/fit/{tk}_cull.blend', {tgt}, fake_user=True, path_remap='ABSOLUTE')
    CULLED.add(tk)
if stack_keys:
    bw, bt = mesh_arrays(body)
    bvhb = BVHTree.FromPolygons(bw.tolist(), bt.tolist(), all_triangles=True)
    kd = cKDTree(bw); Hs = np.zeros(len(bw))
    me = body.data; bev = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', bev); bev = bev.reshape(-1, 2)
    deg = np.bincount(bev.ravel(), minlength=len(bw)).astype(float)
    for k in stack_keys:
        V, _ = mesh_arrays(load(k))
        sd = np.empty(len(V))
        for i, p in enumerate(V):
            h = bvhb.find_nearest(Vector(p), 0.5); sd[i] = 1.0 if h[0] is None else float(np.dot(p - np.array(h[0]), np.array(h[1])))
        _, nj = kd.query(V); ok = (sd > 0) & (sd < 0.12); np.maximum.at(Hs, nj[ok], sd[ok])
    for _ in range(3):
        S = np.zeros_like(Hs); np.add.at(S, bev[:, 0], Hs[bev[:, 1]]); np.add.at(S, bev[:, 1], Hs[bev[:, 0]])
        Hs = np.maximum(Hs, 0.9 * S / np.maximum(deg, 1))
    np.save(A + '/stack_H.npy', Hs)
    print('STACK rebuilt from', stack_keys, 'covered', int((Hs > 0).sum()), flush=True)
print('CULL DONE', flush=True)
