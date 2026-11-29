"""Fit one Rodin article (garment) onto Astaroth's MetaHuman body, layer-aware.
1) global similarity (uniform scale + anchor height + front/back centre), optional per-side offsets (boots)
2) sleeve retarget: two-segment garment arm (shoulder->elbow->wrist) posed onto the body's arm bones
2b) optional coarse torso inflation (smooth radial field around a vertical axis)
3) push-out on a skin field: clearance = max(margin, stack height of lower layers + gap)
4) spatial relax of the whole displacement, then re-guarantee clearance
5) optional trim, write stack height for the next layer, render
Usage: blender -b -P article_fit.py -- <key>
"""
import bpy, bmesh, sys, os, json, math, numpy as np
sys.path.append(r'C:\Users\olear\AppData\Roaming\Python\Python313\site-packages')
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
RB = 'Z:/characters/production/character_pipeline/wardrobe_core4/rebind'
A = RB + '/astaroth/articles'
key = sys.argv[sys.argv.index('--') + 1]
P_ = json.load(open(A + '/fit_params.json'))[key]
src_key = P_.get('src', key)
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
bme = body.data; bme.calc_loop_triangles()
bt = np.empty(len(bme.loop_triangles) * 3, dtype=np.int64); bme.loop_triangles.foreach_get('vertices', bt); bt = bt.reshape(-1, 3)
if P_.get('with_neck'):
    sys.path.insert(0, RB)
    import face_common as fc
    F_ = fc.import_face(RB + '/astaroth/face_lod0.fbx', arm)
    nk = F_['neck']; idxn = np.where(nk)[0]; remap = -np.ones(len(nk), dtype=np.int64); remap[idxn] = np.arange(len(idxn)) + len(bw)
    ftr = F_['tri'][nk[F_['tri']].all(1)]
    bw = np.vstack([bw, F_['w'][idxn]]); bt = np.vstack([bt, remap[ftr]])
    for o in F_['new']: bpy.data.objects.remove(o, do_unlink=True)
    print('NECK added verts', len(idxn), flush=True)
bvh = BVHTree.FromPolygons(bw.tolist(), bt.tolist(), all_triangles=True)
bev = np.unique(np.sort(np.vstack([bt[:, [0, 1]], bt[:, [1, 2]], bt[:, [2, 0]]]), 1), axis=0)
bdeg = np.bincount(bev.ravel(), minlength=len(bw)).astype(float)
def bavg(F):
    S = np.zeros_like(F); np.add.at(S, bev[:, 0], F[bev[:, 1]]); np.add.at(S, bev[:, 1], F[bev[:, 0]])
    return S / (np.maximum(bdeg, 1)[:, None] if F.ndim == 2 else np.maximum(bdeg, 1))
fn = np.cross(bw[bt[:, 1]] - bw[bt[:, 0]], bw[bt[:, 2]] - bw[bt[:, 0]])
BN = np.zeros_like(bw)
for k in range(3): np.add.at(BN, bt[:, k], fn)
BN /= np.maximum(np.linalg.norm(BN, axis=1, keepdims=True), 1e-12)
for _ in range(6):
    BN = BN + bavg(BN); BN /= np.maximum(np.linalg.norm(BN, axis=1, keepdims=True), 1e-12)
kd = cKDTree(bw)
STACK = A + '/stack_H.npy'
H = np.zeros(len(bw)) if (P_.get('stack_reset') or P_.get('stack_ignore') or not os.path.exists(STACK)) else np.load(STACK)
if len(H) < len(bw): H = np.concatenate([H, np.zeros(len(bw) - len(H))])
margin = P_['margin']; GAP = P_.get('gap', 0.004)
Mw = arm.matrix_world
def bone(n): return np.array(Mw @ arm.pose.bones[n].head)
def sdist(Pts):
    out = np.empty(len(Pts))
    for i, p in enumerate(Pts):
        h = bvh.find_nearest(Vector(p), 0.5)
        out[i] = 1.0 if h[0] is None else float(np.dot(p - np.array(h[0]), np.array(h[1])))
    return out
def clearance(nj): return np.maximum(margin, np.where(H[nj] > 0, H[nj] + GAP, 0))
# ---- article
with bpy.data.libraries.load(f'{A}/{src_key}.blend') as (src, dst): dst.objects = [n for n in src.objects if n.startswith('ART_')]
g = dst.objects[0]; sc.collection.objects.link(g); bpy.context.view_layer.update()
g.name = 'AS_ART_' + key
G = world(g)
me = g.data
ev = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
# ---- 1) global similarity
s = P_['scale']; zg0, zb0 = P_['neck_z_garment'], P_['neck_z_body']
X = np.stack([s * G[:, 0], s * G[:, 1], zb0 + P_.get('scale_z', s) * (G[:, 2] - zg0)], 1)
if 'ty_fixed' in P_:
    ty = P_['ty_fixed']
else:
    zlo, zhi = P_['torso_band_body']
    def ycentre(Pts, xmax):
        m = (Pts[:, 2] > zlo) & (Pts[:, 2] < zhi) & (np.abs(Pts[:, 0]) < xmax)
        return 0.5 * (Pts[m, 1].min() + Pts[m, 1].max())
    ty = ycentre(bw, 0.2) - ycentre(X, 0.22)
X[:, 1] += ty
if 'side_offset' in P_:
    sx = np.sign(X[:, 0]); X[:, 0] += sx * P_['side_offset'][0]; X[:, 1] += P_['side_offset'][1]
print('GLOBAL scale', s, 'ty', round(ty, 4), flush=True)
ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
# ---- 2) sleeves
WS = np.zeros(len(X))
if P_.get('sleeves'):
    zarm_g = zb0 + s * (P_['armpit_z_garment'] - zg0)
    zend_g = zb0 + s * (P_['sleeve_end_z_garment'] - zg0)
    for side in (1, -1):
        sfx = '_l' if side == 1 else '_r'
        U, L, Hd = bone('upperarm' + sfx), bone('lowerarm' + sfx), bone('hand' + sfx)
        sidem = X[:, 0] * side > 0
        below = sidem & (X[:, 2] < zarm_g) & (X[:, 2] > zend_g)
        cls = np.zeros(len(X), bool)
        for z in np.arange(X[below, 2].min(), zarm_g, 0.01):
            m = below & (X[:, 2] >= z) & (X[:, 2] < z + 0.01)
            if m.sum() < 5: continue
            xs = np.sort(X[m, 0] * side)
            gaps = np.diff(xs); k = np.argmax(np.where((xs[:-1] > 0.08) & (xs[:-1] < 0.34), gaps, 0))
            if gaps[k] > 0.010: cls[m] = X[m, 0] * side > xs[k] + gaps[k] * 0.5
        sl = np.where(cls)[0]
        zs = X[sl, 2]; ztop = zs.max(); zcuff = zs.min()
        cen = []
        for z in np.arange(zcuff, ztop, 0.01):
            m = sl[(zs >= z) & (zs < z + 0.01)]
            if len(m) > 10: cen.append([0.5 * (X[m, 0].min() + X[m, 0].max()), 0.5 * (X[m, 1].min() + X[m, 1].max()), z + 0.005])
        cen = np.array(cen)
        up = cen[cen[:, 2] > zcuff + P_['cuff_len'] * s]
        c0 = up.mean(0); _, _, vt = np.linalg.svd(up - c0); d = vt[0]; d = d if d[2] < 0 else -d
        J = U.copy()
        W = c0 + d * ((zcuff - c0[2]) / d[2])
        dg = (W - J); lg = np.linalg.norm(dg); dg /= lg
        lb1 = np.linalg.norm(L - U); Hn = Hd + (Hd - L) / np.linalg.norm(Hd - L) * P_.get('cuff_extend', 0.0)
        lb2 = np.linalg.norm(Hn - L); f = lb1 / (lb1 + lb2)
        E = J + dg * lg * f
        def rot(a, b):
            v = np.cross(a, b); c = float(np.dot(a, b)); sv = np.linalg.norm(v)
            if sv < 1e-9: return np.eye(3)
            K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
            return np.eye(3) + K + K @ K * ((1 - c) / sv ** 2)
        def seg(P, Gs, Bs, Bd, lg_, lb_):
            Bd = Bd / np.linalg.norm(Bd); R = rot(dg, Bd)
            Q = P - Gs; a = Q @ dg
            Q = Q + np.outer(a * (lb_ / lg_ - 1.0), dg)
            return Bs + Q @ R.T
        t = (X - J) @ dg
        r = np.linalg.norm((X - J) - np.outer(t, dg), axis=1)
        rs = P_['sleeve_radius']
        ws = ramp(t, -0.02, 0.08) * ramp(-r, -rs * 1.35, -rs)
        ws[sidem & (X[:, 2] < zarm_g) & (X[:, 2] > zend_g) & ~cls] = 0
        ws[cls] = ramp(t[cls], -0.02, 0.08)
        ws[~sidem] = 0
        w2 = ramp(t, lg * f - 0.04, lg * f + 0.04)
        Xs = (1 - w2)[:, None] * seg(X, J, U, L - U, lg * f, lb1) + w2[:, None] * seg(X, E, L, Hn - L, lg * (1 - f), lb2)
        X = X + ws[:, None] * (Xs - X); WS = np.maximum(WS, ws)
        print('SLEEVE', sfx, 'verts', int((ws > 0.5).sum()), 'garment len', round(lg, 3), 'body len', round(lb1 + lb2, 3), flush=True)
Xb = X.copy()
# ---- 2b) coarse torso inflation
for it in range(P_.get('inflate_iters', 0)):
    sd = sdist(X); _, nj = kd.query(X)
    need = np.clip(clearance(nj) * P_.get('inflate_frac', 0.8) - sd, 0, None); need[sd > 0.15] = 0
    yc = 0.5 * (bw[:, 1].min() + bw[:, 1].max())
    th = np.arctan2(X[:, 1] - yc, X[:, 0])
    u0 = X[:, 2].min(); iu = ((X[:, 2] - u0) / 0.02).astype(int); ith = ((th + np.pi) / (2 * np.pi) * 24).astype(int) % 24
    Gd = np.zeros((iu.max() + 1, 24)); np.maximum.at(Gd, (iu, ith), np.where(WS < 0.5, need, 0))
    Gd = gaussian_filter(Gd, sigma=(1.5, 1.2), mode=('nearest', 'wrap'))
    ih = int((P_.get('hip_z_body', 0.9) - u0) / 0.02)
    if 0 < ih < len(Gd): Gd[:ih] = np.maximum(Gd[:ih], Gd[ih][None, :])
    zt = np.clip((P_.get('collar_z1', 1.58) - X[:, 2]) / (P_.get('collar_z1', 1.58) - P_.get('collar_z0', 1.50)), 0, 1)
    rad = np.stack([np.cos(th), np.sin(th), np.zeros_like(th)], 1)
    X = X + ((1 - WS) * Gd[iu, ith] * zt)[:, None] * rad
    print('INFLATE', it, 'need max', round(float(need.max()), 4), flush=True)
# ---- 3) push-out on a skin field
def push_once(X, spread=P_.get('field_spread', 12), blur=6):
    sd = sdist(X); dist, nj = kd.query(X)
    need = np.clip(clearance(nj) - sd, 0, None); need[sd > 0.25] = 0
    if 'push_min_z' in P_: need[X[:, 2] < P_['push_min_z']] = 0
    F = np.zeros(len(bw)); np.maximum.at(F, nj, need)
    if 'push_min_z' in P_: F[bw[:, 2] < P_['push_min_z']] = 0
    for _ in range(spread): F = np.maximum(F, 0.92 * bavg(F))
    for _ in range(blur): F = 0.5 * F + 0.5 * bavg(F)
    wfar = np.clip((0.16 - dist) / 0.08, 0, 1)
    X = X + BN[nj] * np.maximum(F[nj] * wfar, need)[:, None]
    if 'max_gap' in P_:
        exc = sd - clearance(nj) - P_['max_gap']; okp = dist < 0.12
        Fp = np.full(len(bw), np.inf); np.minimum.at(Fp, nj[okp], exc[okp]); Fp[~np.isfinite(Fp)] = 0; Fp = np.clip(Fp, 0, None)
        for _ in range(blur): Fp = 0.5 * Fp + 0.5 * bavg(Fp)
        X = X - BN[nj] * (P_.get('pull_rate', 0.7) * Fp[nj] * wfar)[:, None]
    return X, sd, need
for it in range(P_.get('push_iters', 4)):
    X, sd, need = push_once(X)
    print('PUSH', it, 'inside', int((sd < 0).sum()), 'max', round(float(need.max()), 4), flush=True)
# ---- 4) spatial relax
VOX = P_.get('relax_vox', 0.012); SIG = P_.get('relax_sigma', 2.0)
def vblur(Pts, D):
    lo = Pts.min(0) - 4 * VOX; idx = np.floor((Pts - lo) / VOX).astype(int); shp = idx.max(0) + 2
    acc = np.zeros((3,) + tuple(shp)); cnt = np.zeros(tuple(shp))
    np.add.at(cnt, tuple(idx.T), 1)
    for k in range(3): np.add.at(acc[k], tuple(idx.T), D[:, k])
    f = ((Pts - lo) / VOX).T; c = map_coordinates(gaussian_filter(cnt, SIG), f, order=1)
    out = np.zeros_like(D)
    for k in range(3): out[:, k] = map_coordinates(gaussian_filter(acc[k], SIG), f, order=1) / np.maximum(c, 1e-9)
    return out
for cyc in range(P_.get('relax_cycles', 2)):
    X = Xb + vblur(Xb, X - Xb)
    X, sd, need = push_once(X, 6, 4)
    print('RELAX', cyc, 'max need', round(float(need.max()), 4), flush=True)
# ---- 4b) optional: flatten the top of a layer onto the layer below (boot tops onto the trousers)
if 'compress_above_z' in P_:
    gdeg = np.bincount(ev.ravel(), minlength=len(X)).astype(float)
    for _ in range(3):
        z0 = P_['compress_above_z']; fz = np.clip((X[:, 2] - z0) / 0.05, 0, 1)
        sd = sdist(X); dist, nj = kd.query(X); cl = clearance(nj)
        Dm = (np.minimum(sd, cl + P_['compress_max']) - sd) * fz; Dm[dist > 0.15] = 0
        Dv = BN[nj] * Dm[:, None]
        for _ in range(P_.get('compress_blur', 4)):
            S = np.zeros_like(Dv); np.add.at(S, ev[:, 0], Dv[ev[:, 1]]); np.add.at(S, ev[:, 1], Dv[ev[:, 0]])
            Dv = 0.5 * Dv + 0.5 * S / np.maximum(gdeg, 1)[:, None]
        X = X + Dv
    # Taubin smoothing of the compressed zone: removes the crumple the squeeze leaves, keeps volume
    m_ = np.clip((X[:, 2] - P_['compress_above_z']) / 0.05, 0, 1)[:, None]
    for it_ in range(2 * P_.get('compress_smooth', 0)):
        S = np.zeros_like(X); np.add.at(S, ev[:, 0], X[ev[:, 1]]); np.add.at(S, ev[:, 1], X[ev[:, 0]])
        lap = S / np.maximum(gdeg, 1)[:, None] - X
        X = X + m_ * (0.5 if it_ % 2 == 0 else -0.53) * lap
    print('TAUBIN', P_.get('compress_smooth', 8), flush=True)
    print('COMPRESS top above', P_['compress_above_z'], flush=True)
# ---- 4c) optional: strict per-vertex clearance (nothing of the body may show through, e.g. feet in boots)
for _ in range(P_.get('final_strict', 0)):
    sd = sdist(X); dist, nj = kd.query(X)
    need = np.clip(clearance(nj) - sd, 0, None); need[sd > 0.25] = 0
    X = X + BN[nj] * need[:, None]
sd = sdist(X)
print('FINAL inside', int((sd < 0).sum()), flush=True)
# ---- 5) write back, trim, stack
g.matrix_world = Matrix.Identity(4)
me.vertices.foreach_set('co', X.ravel()); me.update()
if 'trim_boxes' in P_:
    bm = bmesh.new(); bm.from_mesh(me)
    AX = {'x': 0, 'y': 1, 'z': 2}
    def hit(v, box): return all((v.co[AX[a]] < val) if op == '<' else (v.co[AX[a]] > val) for a, op, val in box)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if any(hit(v, b) for b in P_['trim_boxes'])], context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()
    X = world(g)
if 'trim_below_z' in P_:
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < P_['trim_below_z']], context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()
    X = world(g)
if P_.get('stack_write', True) and not P_.get('stack_ignore'):
    sd = sdist(X); dist, nj = kd.query(X)
    Hn = np.zeros(len(bw)); ok = (sd > 0) & (sd < P_.get('stack_cap', 0.03))
    np.maximum.at(Hn, nj[ok], sd[ok])
    for _ in range(3): Hn = np.maximum(Hn, 0.9 * bavg(Hn))
    np.save(STACK, np.maximum(H, Hn))
    print('STACK covered skin verts', int((Hn > 0).sum()), 'max', round(float(Hn.max()), 4), flush=True)
os.makedirs(A + '/fit', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=f'{A}/fit/{key}_fit.blend')
# ---- renders (this article + all previously fitted layers)
for k in P_.get('show_with', []):
    fnk = f'{A}/fit/{k}_cull.blend' if os.path.exists(f'{A}/fit/{k}_cull.blend') and P_.get('use_culled') else f'{A}/fit/{k}_fit.blend'
    with bpy.data.libraries.load(fnk) as (src, dst): dst.objects = [n for n in src.objects if n.startswith('AS_ART_')]
    for o in dst.objects: sc.collection.objects.link(o)
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 700; sc.render.resolution_y = 1000; sc.render.image_settings.file_format = 'JPEG'
for o in sc.objects:
    if o.type == 'MESH' and o is not body and not o.name.startswith('AS_ART_'): o.hide_render = True
cd = bpy.data.cameras.new('rc'); cd.type = 'ORTHO'; cd.ortho_scale = P_.get('cam_scale', 2.0)
cam = bpy.data.objects.new('rc', cd); sc.collection.objects.link(cam); sc.camera = cam
cz = P_.get('cam_z', 0.95)
for tag, ang in (('front', 0), ('front34', 40), ('side', 90), ('back34', 140), ('back', 180)):
    a = math.radians(ang)
    cam.location = (math.sin(a) * 4, -math.cos(a) * 4, cz); cam.rotation_euler = (math.pi / 2, 0, a)
    sc.render.filepath = f'{A}/fit/{key}_{tag}.jpg'; bpy.ops.render.render(write_still=True)
print('FIT DONE', flush=True)
