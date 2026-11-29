"""Wrap the open belt strap around the body at a given height (over the lower layers' stack), buckle centred at the front.
Usage: blender -b -P article_belt.py -- belt
"""
import bpy, sys, os, json, math, numpy as np
sys.path.append(r'C:\Users\olear\AppData\Roaming\Python\Python313\site-packages')
from scipy.ndimage import gaussian_filter1d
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
H = np.load(A + '/stack_H.npy') if os.path.exists(A + '/stack_H.npy') else np.zeros(len(bw))
H = H[:len(bw)]
zb = P_['z_body']; GAP = P_.get('gap', 0.005)
band = (np.abs(bw[:, 2] - zb) < P_.get('band', 0.025)) & (np.abs(bw[:, 0]) < 0.26)
yc = 0.5 * (bw[band, 1].min() + bw[band, 1].max())
NB = 144
phi_b = np.arctan2(bw[band, 1] - yc, bw[band, 0]); rr = np.hypot(bw[band, 0], bw[band, 1] - yc) + H[band]
ib = ((phi_b + np.pi) / (2 * np.pi) * NB).astype(int) % NB
R = np.zeros(NB); np.maximum.at(R, ib, rr)
for k in range(NB):
    if R[k] == 0: R[k] = R[(k - 1) % NB]
R = np.maximum(R, gaussian_filter1d(R, 2, mode='wrap')); R = gaussian_filter1d(R, 1.5, mode='wrap') + GAP
phis = (np.arange(NB) + 0.5) / NB * 2 * np.pi - np.pi
C = np.stack([R * np.cos(phis), R * np.sin(phis) + yc], 1)
# arc length along the contour, measured from the front (phi = -pi/2), positive towards +x (the body's left)
order = np.argsort(phis); seg = np.linalg.norm(np.diff(np.vstack([C, C[:1]]), axis=0), axis=1)
cum = np.concatenate([[0], np.cumsum(seg)]); Lt = cum[-1]
kf = int(np.argmin(np.abs(phis + np.pi / 2)))
def st_of(k): return (cum[k] - cum[kf] + Lt / 2) % Lt - Lt / 2
ST = np.array([st_of(k) for k in range(NB)])
# ---- garment
with bpy.data.libraries.load(f'{A}/{P_.get("src", key)}.blend') as (src, dst): dst.objects = [n for n in src.objects if n.startswith('ART_')]
g = dst.objects[0]; sc.collection.objects.link(g); bpy.context.view_layer.update(); g.name = 'AS_ART_' + key
G = world(g)
cx, cy = 0.5 * (G[:, 0].min() + G[:, 0].max()), 0.5 * (G[:, 1].min() + G[:, 1].max())
th = np.arctan2(G[:, 1] - cy, G[:, 0] - cx); rg = np.hypot(G[:, 0] - cx, G[:, 1] - cy)
NG = 360; it = ((th + np.pi) / (2 * np.pi) * NG).astype(int) % NG
occ = np.bincount(it, minlength=NG) > 0
# gap = longest run of empty angular bins
best, bs, run, rs_ = 0, 0, 0, 0
for k in range(2 * NG):
    if not occ[k % NG]:
        if run == 0: rs_ = k
        run += 1
        if run > best: best, bs = run, rs_
    else: run = 0
gap_c = ((bs + best / 2) % NG + 0.5) / NG * 2 * np.pi - np.pi
front = gap_c + np.pi
rin = np.full(NG, np.inf); rout = np.zeros(NG); np.minimum.at(rin, it, rg); np.maximum.at(rout, it, rg)
rc = np.where(occ, 0.5 * (rin + rout), np.nan)
idxs = np.arange(NG); rc = np.interp(idxs, idxs[occ], rc[occ], period=NG)
angs = (idxs + 0.5) / NG * 2 * np.pi - np.pi
# signed arc length along the garment centreline from its front, in the garment's own winding
rel = (angs - front + np.pi) % (2 * np.pi) - np.pi
o2 = np.argsort(rel); pts = np.stack([rc[o2] * np.cos(angs[o2]), rc[o2] * np.sin(angs[o2])], 1)
sl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
s_at = np.interp(0.0, rel[o2], sl); SG = np.empty(NG); SG[o2] = sl - s_at
used = occ
Lg = SG[used].max() - SG[used].min()
s = Lt / Lg * P_.get('length_factor', 0.98)
thick_in = np.nanmedian((rc - np.where(np.isfinite(rin), rin, np.nan))[occ])
sv = SG[it] * s
# the body contour winds +x as phi increases from -pi/2; make the garment's winding match (left side = +x)
if np.mean(G[(rel[it] > 0.3) & (rel[it] < 1.2), 0] - cx) < 0: sv = -sv
oS = np.argsort(ST)
phi_t = np.interp(sv, ST[oS], phis[oS])
Rt = np.interp(phi_t, phis, R, period=2 * np.pi)
dr = (rg - rc[it] + thick_in) * s
zmid = 0.5 * (G[:, 2].min() + G[:, 2].max())
X = np.stack([(Rt + dr) * np.cos(phi_t), (Rt + dr) * np.sin(phi_t) + yc, zb + (G[:, 2] - zmid) * s], 1)
print('BELT body perimeter', round(Lt, 3), 'garment length', round(Lg, 3), 'scale', round(s, 4), 'strap width', round((G[:, 2].max() - G[:, 2].min()) * s, 3), flush=True)
g.matrix_world = Matrix.Identity(4)
g.data.vertices.foreach_set('co', X.ravel()); g.data.update()
os.makedirs(A + '/fit', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=f'{A}/fit/{key}_fit.blend')
print('FIT DONE', flush=True)
