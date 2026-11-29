"""Rebuild the body hide mask from the current rebind scene and re-export the costume FBX
(after band_fit or a hand edit). Usage: blender -b --python remask_export.py -- CHARACTER
"""
import bpy, bmesh, sys, json, numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
BASE = Path(r'Z:\characters\production\character_pipeline\wardrobe_core4')
RB = BASE / 'rebind'
args = sys.argv[sys.argv.index('--') + 1:]
key = args[0].lower()
VER = 'v001'
cfg = json.loads((RB / 'config.json').read_text())[key]
out = RB / key
rb_blend = out / f'{key}_costume_rebind_{VER}.blend'
bpy.ops.wm.open_mainfile(filepath=str(rb_blend), load_ui=False)
sc = bpy.context.scene
parts = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith(cfg['prefix']) and o.get('rebind')]
arm = parts[0].parent
body = next(o for o in sc.objects if o.type == 'MESH' and o.name.endswith('_LOD0') and 'Body' in o.name)
for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()
# ---------------- body hide mask (rest) ----------------
verts, polys = [], []
voff = 0
for o in parts:
    me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    verts.append(co.reshape(-1, 3))
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', t)
    polys.append(t.reshape(-1, 3) + voff); voff += len(me.vertices)
V = np.concatenate(verts); F = np.concatenate(polys)
bvh = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
bm_ = body.data
nb = len(bm_.vertices)
bco = np.empty(nb * 3); bm_.vertices.foreach_get('co', bco); bco = bco.reshape(-1, 3)
bno = np.empty(nb * 3); bm_.vertex_normals.foreach_get('vector', bno); bno = bno.reshape(-1, 3)
U = 100.0 if np.ptp(bco[:, 2]) > 10 else 1.0
cov = np.zeros(nb, bool)
for i in range(nb):
    o_ = Vector(bco[i] + bno[i] * 0.001 * U); d_ = Vector(bno[i])
    hit = bvh.ray_cast(o_, d_, 0.25 * U)
    if hit[0] is not None:
        cov[i] = True
        continue
    hit = bvh.ray_cast(Vector(bco[i] + bno[i] * 0.002 * U), -d_, 0.012 * U)  # after the skin fit, costume sits outside; only a hair of tolerance
    if hit[0] is not None:
        cov[i] = True
ev = np.empty(len(bm_.edges) * 2, dtype=np.int64); bm_.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
# never hide bare hands unless the costume has gauntlets
hand_bones = set()
for hb in ('hand_l', 'hand_r'):
    if hb in arm.data.bones:
        hand_bones |= {hb} | {c.name for c in arm.data.bones[hb].children_recursive}
gidx = {g.index: g.name for g in body.vertex_groups}
is_hand = np.zeros(nb, bool)
for v in bm_.vertices:
    if v.groups:
        g = max(v.groups, key=lambda e: e.weight)
        is_hand[v.index] = gidx.get(g.group) in hand_bones
hide = cov & (~is_hand | (key in ('rose',)))
# feet: when a boot covers most of a foot, hide the whole foot (MetaHuman toes run past Rodin boot tips)
for fb in ('foot_l', 'foot_r'):
    if fb not in arm.data.bones: continue
    fset = {fb} | {c.name for c in arm.data.bones[fb].children_recursive}
    fv = np.array([v.index for v in bm_.vertices if v.groups and gidx.get(max(v.groups, key=lambda e: e.weight).group) in fset])
    if len(fv) and __import__('os').environ.get('FORCE_SHOW_FEET') == '1':
        hide[fv] = False; is_hand[fv] = True; print('FOOT kept visible (inside boot)', fb, flush=True); continue
    if len(fv) and cov[fv].mean() > 0.5:
        hide[fv] = True; print('FOOT hidden', fb, round(float(cov[fv].mean()), 3), flush=True)
# optional: keep everything below a height visible (legs/feet fully enclosed by boots; the hider's shrink tears thin feet)
import os as _os
if _os.environ.get('FORCE_SHOW_BELOW_Z'):
    _zc = float(_os.environ['FORCE_SHOW_BELOW_Z']) * U
    _low = bco[:, 2] < _zc; hide[_low] = False; is_hand |= _low; print('MASK kept visible below', _os.environ['FORCE_SHOW_BELOW_Z'], int(_low.sum()), flush=True)
# close small holes in the costume surface (tears in the Rodin mesh): dilate the hidden region 3 rings, erode 3
cl = hide.copy()
for _ in range(3):
    d_ = cl.copy(); np.logical_or.at(d_, ev[:, 0], cl[ev[:, 1]]); np.logical_or.at(d_, ev[:, 1], cl[ev[:, 0]]); cl = d_ & ~is_hand
for _ in range(3):
    bad = np.zeros(nb, bool); np.logical_or.at(bad, ev[:, 0], ~cl[ev[:, 1]]); np.logical_or.at(bad, ev[:, 1], ~cl[ev[:, 0]]); cl &= ~bad
print('MASK holes closed', int((cl & ~hide).sum()), flush=True)
hide |= cl
for _ in range(2):  # erode: keep a band of visible skin at every costume edge
    bad = np.zeros(nb, bool)
    np.logical_or.at(bad, ev[:, 0], ~hide[ev[:, 1]]); np.logical_or.at(bad, ev[:, 1], ~hide[ev[:, 0]])
    hide &= ~bad
for fb in ('foot_l', 'foot_r'):
    pass
vg = body.vertex_groups.get('CostumeHide') or body.vertex_groups.new(name='CostumeHide')
vg.add(np.where(hide)[0].tolist(), 1.0, 'REPLACE')
np.save(out / 'body_hide_mask.npy', hide)
print('MASK covered', int(cov.sum()), 'hidden', int(hide.sum()), 'of', nb, flush=True)

# mask texture in body UV (white = visible skin, black = hidden under costume)
uvl = bm_.uv_layers[0]
uv = np.empty(len(bm_.loops) * 2); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) % 1.0
lv = np.empty(len(bm_.loops), dtype=np.int64); bm_.loops.foreach_get('vertex_index', lv)
bm_.calc_loop_triangles()
lt = np.empty(len(bm_.loop_triangles) * 3, dtype=np.int64); bm_.loop_triangles.foreach_get('loops', lt); lt = lt.reshape(-1, 3)
RES = 2048
img = np.ones((RES, RES), np.float32)
val = (~hide).astype(np.float32)
for tri in lt:
    p = uv[tri] * RES; v = val[lv[tri]]
    if v.max() > 0.5 and v.min() > 0.5: continue
    x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
    xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, RES - 1) + 1) + 0.5, np.arange(max(y0, 0), min(y1, RES - 1) + 1) + 0.5)
    if xs.size == 0: continue
    a, b, c = p
    den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(den) < 1e-12: continue
    w0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
    w1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
    w2 = 1 - w0 - w1
    inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
    vv = w0 * v[0] + w1 * v[1] + w2 * v[2]
    yy = ys[inside].astype(int); xx = xs[inside].astype(int)
    img[yy, xx] = np.minimum(img[yy, xx], (vv[inside] > 0.5).astype(np.float32))
im = bpy.data.images.new(f'T_{key}_CostumeHide', RES, RES, alpha=False, float_buffer=False)
px = np.repeat(img[:, :, None], 4, axis=2); px[:, :, 3] = 1
im.pixels.foreach_set(px.ravel())
im.filepath_raw = str(out / f'T_{key.capitalize()}_CostumeHide_Mask.png'); im.file_format = 'PNG'; im.save()

bpy.ops.wm.save_as_mainfile(filepath=str(rb_blend))
print('SAVED', rb_blend, flush=True)
# ---------------- FBX export (costume + armature, no body) ----------------
if '--no-fbx' not in args:
    bpy.ops.wm.open_mainfile(filepath=str(rb_blend), load_ui=False)
    sc = bpy.context.scene
    arm = next(o for o in sc.objects if o.type == 'ARMATURE')
    gear = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith(cfg['prefix']) and o.get('rebind')]
    aw = arm.matrix_world.copy(); arm.parent = None; arm.matrix_world = aw
    bpy.ops.object.select_all(action='DESELECT')
    arm.hide_set(False); arm.hide_viewport = False; arm.select_set(True)
    for o in gear:
        o.hide_set(False); o.hide_viewport = False; o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    fbx = out / f'{key.capitalize()}_Costume_Rebind_{VER}.fbx'
    bpy.ops.export_scene.fbx(filepath=str(fbx), use_selection=True, object_types={'MESH', 'ARMATURE'},
                             add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=False, path_mode='COPY',
                             embed_textures=True, apply_unit_scale=True, axis_forward='-Y', axis_up='Z')
    print('EXPORTED', fbx, fbx.stat().st_size, flush=True)
print('REMASK_DONE', key, flush=True)
