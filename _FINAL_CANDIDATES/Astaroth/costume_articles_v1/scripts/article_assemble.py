"""Assemble the fitted articles into the rebind scene (replacing the fused Rodin costume), skin them from the body,
soften the coat-skirt weights so it does not split between the legs, and give every texture a unique name.
Writes astaroth_costume_rebind_v001.blend (the old fused scene is kept as *_fused_r3.blend).
Usage: blender -b -P article_assemble.py -- pants:cull boots vest:cull belt ascot coat
"""
import bpy, sys, os, shutil, numpy as np
from mathutils import Matrix
RB = 'Z:/characters/production/character_pipeline/wardrobe_core4/rebind'
OUT = RB + '/astaroth'
A = OUT + '/articles'
specs = sys.argv[sys.argv.index('--') + 1:]
dst_blend = OUT + '/astaroth_costume_rebind_v001.blend'
bak = OUT + '/astaroth_costume_rebind_v001_fused_r3.blend'
if not os.path.exists(bak) and os.path.exists(dst_blend): shutil.copy2(dst_blend, bak)
bpy.ops.wm.open_mainfile(filepath=OUT + '/astaroth_costume_rebind_v001_pre_bandfit.blend', load_ui=False)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type == 'MESH' and o.get('rebind'): bpy.data.objects.remove(o, do_unlink=True)
arm = bpy.data.objects['root']
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
body = bpy.data.objects['SKM_Astaroth_BodyMesh_LOD0']
AWi = np.array(arm.matrix_world.inverted())
os.makedirs(A + '/tex', exist_ok=True)
bones = set(b.name for b in arm.data.bones)
parts = []
for spec in specs:
    k, _, var = spec.partition(':')
    fn = f'{A}/fit/{k}_cull.blend' if var == 'cull' else f'{A}/fit/{k}_fit.blend'
    with bpy.data.libraries.load(fn) as (src, dst): dst.objects = [n for n in src.objects if n.startswith('AS_ART_')]
    o = dst.objects[0]; sc.collection.objects.link(o)
    o.name = f'AS_{k.capitalize()}'; o.data.name = o.name
    me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
    L = W @ AWi[:3, :3].T + AWi[:3, 3]
    me.vertices.foreach_set('co', L.ravel()); me.update()
    o.parent = arm; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4)
    o['rebind'] = 'article fit v001'
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    m = o.modifiers.new('Armature', 'ARMATURE'); m.object = arm
    # unique texture names (every Rodin article ships texture_diffuse.png etc.)
    mat = me.materials[0]; mat.name = f'MI_AS_{k.capitalize()}'
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            ch = os.path.basename(n.image.filepath).replace('texture_', '').replace('.png', '')
            newp = f'{A}/tex/T_AS_{k.capitalize()}_{ch}.png'
            shutil.copy2(bpy.path.abspath(n.image.filepath), newp)
            n.image.filepath = newp; n.image.name = os.path.basename(newp); n.image.reload()
    parts.append(o)
bpy.context.view_layer.update()
# ---- skin from the body
for o in parts:
    for x in sc.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    md = o.modifiers.new('WT', 'DATA_TRANSFER'); md.object = body
    md.use_vert_data = True; md.data_types_verts = {'VGROUP_WEIGHTS'}; md.vert_mapping = 'POLYINTERP_NEAREST'
    md.layers_vgroup_select_src = 'ALL'; md.layers_vgroup_select_dst = 'NAME'; md.mix_mode = 'REPLACE'; md.mix_factor = 1.0
    bpy.ops.object.datalayout_transfer(modifier='WT')
    bpy.ops.object.modifier_move_to_index(modifier='WT', index=0)
    bpy.ops.object.modifier_apply(modifier='WT')
    for g in list(o.vertex_groups):
        if g.name not in bones or 'costume' in g.name.lower(): o.vertex_groups.remove(g)
    # fingers -> hand, toes -> ball: clothing never follows individual digits (stops cuffs and boot soles tearing)
    import re
    def target(n):
        m = re.match(r'^(thumb|index|middle|ring|pinky)_.*_(l|r)$', n)
        if m: return 'hand_' + m.group(2)
        m = re.match(r'^(bigtoe|indextoe|middletoe|ringtoe|littletoe)_.*_(l|r)$', n)
        if m: return 'foot_' + m.group(2)
        m = re.match(r'^ball_(l|r)$', n)
        if m: return 'foot_' + m.group(1)
        return None
    me_ = o.data
    for g in list(o.vertex_groups):
        tg = target(g.name)
        if not tg: continue
        dst = o.vertex_groups.get(tg) or o.vertex_groups.new(name=tg)
        gi = g.index
        for v in me_.vertices:
            for e in v.groups:
                if e.group == gi and e.weight > 0: dst.add([v.index], e.weight, 'ADD')
        o.vertex_groups.remove(g)
    # rigid props follow one bone
    RIGID = {'AS_Book': 'pelvis'}
    if o.name in RIGID:
        for g in list(o.vertex_groups): o.vertex_groups.remove(g)
        o.vertex_groups.new(name=RIGID[o.name]).add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
    # coat skirt: blur weights over the mesh below the hips so the panels move as cloth, not split by leg
    if o.name == 'AS_Coat':
        me = o.data; nv = len(me.vertices)
        names = [g.name for g in o.vertex_groups]; Wt = np.zeros((nv, len(names)))
        for v in me.vertices:
            for e in v.groups: Wt[v.index, e.group] = e.weight
        co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        Mw = np.array(o.matrix_world); Wz = (co @ Mw[:3, :3].T + Mw[:3, 3])[:, 2]
        ev = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
        deg = np.bincount(ev.ravel(), minlength=nv).astype(float)
        f = np.clip((0.98 - Wz) / 0.15, 0, 1)[:, None]
        for _ in range(60):
            S = np.zeros_like(Wt); np.add.at(S, ev[:, 0], Wt[ev[:, 1]]); np.add.at(S, ev[:, 1], Wt[ev[:, 0]])
            Wt = Wt + f * 0.5 * (S / np.maximum(deg, 1)[:, None] - Wt)
        # pull the deepest skirt toward the pelvis so it trails the hips
        if 'pelvis' in names:
            pi = names.index('pelvis'); g2 = np.clip((0.75 - Wz) / 0.4, 0, 1) * 0.35
            Wt = Wt * (1 - g2)[:, None]; Wt[:, pi] += g2
        Wt /= np.maximum(Wt.sum(1, keepdims=True), 1e-9)
        for j, nme in enumerate(names):
            g = o.vertex_groups[nme]; idx = np.where(Wt[:, j] > 1e-3)[0]
            g.remove(list(range(nv)))
            for val in np.unique(np.round(Wt[idx, j], 3)):
                g.add(idx[np.round(Wt[idx, j], 3) == val].tolist(), float(val), 'REPLACE')
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=8)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    print('ASSEMBLE', o.name, 'verts', len(o.data.vertices), 'groups', len(o.vertex_groups), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=dst_blend)
print('ASSEMBLE DONE', dst_blend, flush=True)
