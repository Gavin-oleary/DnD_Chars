"""Place a rigid prop on the body surface: front cover facing out at a given angle around the hips, resting on the
lower layers (stack) with a small gap. Usage: blender -b -P article_prop.py -- book
fit_params: src, scale, angle_deg (0 = front, +90 = character's left, -90 = right), z_center, gap
"""
import bpy, sys, os, json, math, numpy as np
from mathutils import Matrix
RB = 'Z:/characters/production/character_pipeline/wardrobe_core4/rebind'
A = RB + '/astaroth/articles'
key = sys.argv[sys.argv.index('--') + 1]
P_ = json.load(open(A + '/fit_params.json'))[key]
bpy.ops.wm.open_mainfile(filepath=RB + '/astaroth/astaroth_costume_rebind_v001_pre_bandfit.blend', load_ui=False)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type == 'MESH' and (o.get('rebind') or (o.name.startswith('SKM_Astaroth_BodyMesh_LOD') and not o.name.endswith('LOD0'))):
        bpy.data.objects.remove(o, do_unlink=True)
arm = bpy.data.objects['root']
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
body = bpy.data.objects['SKM_Astaroth_BodyMesh_LOD0']
def world(o):
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); return co @ M[:3, :3].T + M[:3, 3]
bw = world(body)
H = np.load(A + '/stack_H.npy')[:len(bw)] if os.path.exists(A + '/stack_H.npy') else np.zeros(len(bw))
with bpy.data.libraries.load(f'{A}/{P_["src"]}.blend') as (src, dst): dst.objects = [n for n in src.objects if n.startswith('ART_')]
g = dst.objects[0]; sc.collection.objects.link(g); bpy.context.view_layer.update(); g.name = 'AS_ART_' + key
G = world(g)
s = P_['scale']; zc = P_['z_center']
cg = 0.5 * (G.min(0) + G.max(0)); half_t = 0.5 * (G[:, 1].max() - G[:, 1].min()) * s
# outward direction: front is -y; angle measured toward the character's left (+x)
a = math.radians(P_['angle_deg'])
n = np.array([math.sin(a), -math.cos(a), 0.0])
band = (np.abs(bw[:, 2] - zc) < 0.5 * (G[:, 2].max() - G[:, 2].min()) * s) & (np.abs(bw[:, 0]) < 0.3)
yc = 0.5 * (bw[band, 1].min() + bw[band, 1].max())
rel = bw[band] - np.array([0, yc, 0]); rel[:, 2] = 0
ang = np.arctan2(rel[:, 0], -rel[:, 1])
near = np.abs((ang - a + np.pi) % (2 * np.pi) - np.pi) < math.radians(P_.get('spread_deg', 14))
reach = (rel[near] @ n) + H[band][near]
r0 = float(reach.max()) + P_.get('gap', 0.006) + half_t
# rotate the garment's front (-y) onto n, i.e. about z by a
R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
tilt = math.radians(P_.get('tilt_deg', 0.0))  # lean the top in toward the body
T = np.array([[1, 0, 0], [0, math.cos(tilt), -math.sin(tilt)], [0, math.sin(tilt), math.cos(tilt)]])
X = ((G - cg) * s) @ T.T @ R.T + np.array([0, yc, 0]) + n * r0 + np.array([0, 0, zc])
g.matrix_world = Matrix.Identity(4)
g.data.vertices.foreach_set('co', X.ravel()); g.data.update()
print('PROP', key, 'size', ((G.max(0) - G.min(0)) * s).round(3).tolist(), 'centre', (np.array([0, yc, zc]) + n * r0).round(3).tolist(), flush=True)
os.makedirs(A + '/fit', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=f'{A}/fit/{key}_fit.blend')
print('FIT DONE', flush=True)
