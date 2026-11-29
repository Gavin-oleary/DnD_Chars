import bpy, sys, numpy as np
A = 'Z:/characters/production/character_pipeline/wardrobe_core4/rebind/astaroth/articles'
key = sys.argv[sys.argv.index('--') + 1]
if key == 'body':
    bpy.ops.wm.open_mainfile(filepath=A + '/../astaroth_costume_rebind_v001_pre_bandfit.blend', load_ui=False); o = bpy.data.objects['SKM_Astaroth_BodyMesh_LOD0']
else:
    bpy.ops.wm.open_mainfile(filepath=f'{A}/{key}.blend', load_ui=False); o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
me = o.data
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
# dense sample of surface: triangle centroids + verts
me.calc_loop_triangles()
t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
P = np.vstack([co, co[t].mean(1)]); M = np.array(o.matrix_world); P = P @ M[:3,:3].T + M[:3,3]
print('BBOX', P.min(0).round(3).tolist(), P.max(0).round(3).tolist())
dz = float(sys.argv[sys.argv.index("--") + 2]) if len(sys.argv) > sys.argv.index("--") + 2 else 0.03
for z in np.arange(P[:, 2].max(), P[:, 2].min(), -dz):
    s = P[(P[:, 2] <= z) & (P[:, 2] > z - dz)]
    if len(s) == 0: continue
    xb = np.round(s[:, 0] / 0.01).astype(int)
    occ = np.unique(xb)
    runs = []; st = occ[0]; pv = occ[0]
    for v in occ[1:]:
        if v > pv + 2: runs.append((st, pv)); st = v
        pv = v
    runs.append((st, pv))
    out = []
    for a, b in runs:
        m = (xb >= a) & (xb <= b)
        out.append(f'x[{a/100:+.2f},{b/100:+.2f}] y[{s[m,1].min():+.2f},{s[m,1].max():+.2f}]')
    print(f'Z {z:.2f}', ' | '.join(out))

