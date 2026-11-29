"""Staff as an equipable weapon: placed in the right hand's grip (shaft across the palm, head toward the thumb side),
skinned 100% to hand_r, exported as its own skeletal mesh on the body skeleton.
Usage: blender -b -P article_staff.py -- staff
"""
import bpy, sys, os, json, math, shutil, numpy as np
from mathutils import Matrix
RB = 'Z:/characters/production/character_pipeline/wardrobe_core4/rebind'
A = RB + '/astaroth/articles'
key = sys.argv[sys.argv.index('--') + 1]
P_ = json.load(open(A + '/fit_params.json'))[key]
bpy.ops.wm.open_mainfile(filepath=RB + '/astaroth/astaroth_costume_rebind_v001_pre_bandfit.blend', load_ui=False)
sc = bpy.context.scene
arm = bpy.data.objects['root']
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
Mw = arm.matrix_world
def B(n): return np.array(Mw @ arm.pose.bones[n].head)
side = P_.get('side', 'r')
hand, idx, mid, pnk, th2 = (B(f'hand_{side}'), B(f'index_01_{side}'), B(f'middle_01_{side}'), B(f'pinky_01_{side}'), B(f'thumb_02_{side}'))
f = mid - hand; f /= np.linalg.norm(f)
acr = idx - pnk; acr -= f * (acr @ f); acr /= np.linalg.norm(acr)          # across the palm, toward the thumb side
p = th2 - hand; p -= f * (p @ f) + acr * (p @ acr); p /= np.linalg.norm(p)  # palm side
grip = 0.5 * (idx + pnk) - f * P_.get('grip_back', 0.025) + p * P_.get('grip_in', 0.03)
with bpy.data.libraries.load(f'{A}/{P_["src"]}.blend') as (src, dst): dst.objects = [n for n in src.objects if n.startswith('ART_')]
g = dst.objects[0]; sc.collection.objects.link(g); bpy.context.view_layer.update()
me = g.data
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
M = np.array(g.matrix_world); G = co @ M[:3, :3].T + M[:3, 3]
s = P_['scale']
zg = G[:, 2].min() + P_['grip_frac'] * (G[:, 2].max() - G[:, 2].min())
sl = np.abs(G[:, 2] - zg) < 0.02
gc = np.array([0.5 * (G[sl, 0].min() + G[sl, 0].max()), 0.5 * (G[sl, 1].min() + G[sl, 1].max()), zg])
# local frame of the staff: z = shaft (head up), y = garment front (-y) ; map z -> acr, front -> palm side
zs = np.array([0, 0, 1.0]); fs = np.array([0, -1.0, 0]); xs = np.cross(fs, zs)
zt = acr; ft = p - zt * (p @ zt); ft /= np.linalg.norm(ft); xt = np.cross(ft, zt)
R = np.stack([xt, ft, zt], 1) @ np.stack([xs, fs, zs], 0)
X = ((G - gc) * s) @ R.T + grip
# objects: keep only the armature + staff
for o in list(sc.objects):
    if o.type == 'MESH' and o is not g: bpy.data.objects.remove(o, do_unlink=True)
AWi = np.array(arm.matrix_world.inverted())
L = X @ AWi[:3, :3].T + AWi[:3, 3]
me.vertices.foreach_set('co', L.ravel()); me.update()
g.name = 'AS_Staff'; me.name = 'AS_Staff'
g.parent = arm; g.matrix_parent_inverse = Matrix.Identity(4); g.matrix_basis = Matrix.Identity(4)
for vg in list(g.vertex_groups): g.vertex_groups.remove(vg)
vg = g.vertex_groups.new(name=f'hand_{side}'); vg.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
m = g.modifiers.new('Armature', 'ARMATURE'); m.object = arm
mat = me.materials[0]; mat.name = 'MI_AS_Staff'
os.makedirs(A + '/tex', exist_ok=True)
for nd in mat.node_tree.nodes:
    if nd.type == 'TEX_IMAGE' and nd.image:
        ch = os.path.basename(nd.image.filepath).replace('texture_', '').replace('.png', '')
        newp = f'{A}/tex/T_AS_Staff_{ch}.png'; shutil.copy2(bpy.path.abspath(nd.image.filepath), newp)
        nd.image.filepath = newp; nd.image.name = os.path.basename(newp); nd.image.reload()
print('STAFF length', round(float((G[:, 2].max() - G[:, 2].min()) * s), 3), 'grip', grip.round(3).tolist(), 'axis', acr.round(3).tolist(), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=f'{A}/fit/staff_equip.blend')
aw = arm.matrix_world.copy(); arm.parent = None; arm.matrix_world = aw
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); g.select_set(True); bpy.context.view_layer.objects.active = arm
fbx = RB + '/astaroth/Astaroth_Staff_v001.fbx'
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={'MESH', 'ARMATURE'}, add_leaf_bones=False, bake_anim=False,
                         use_mesh_modifiers=False, path_mode='COPY', embed_textures=True, apply_unit_scale=True, axis_forward='-Y', axis_up='Z')
print('STAFF EXPORTED', fbx, flush=True)
