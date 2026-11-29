import sys; sys.path.append(r'C:\Users\olear\AppData\Roaming\Python\Python313\site-packages')
import bpy, numpy as np, os, json, time
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
R = 'Z:/Rodin_Character_Models/Astaroth/references/equipment_bang'
OUT = os.path.join(R, '_review'); os.makedirs(OUT, exist_ok=True)
names = ['Coat','vest','shirt','pants','Boots','Belt','ascot','chain','spell book','Staff']

def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    for i in list(bpy.data.images): bpy.data.images.remove(i)

res = {}
clear()
bpy.ops.import_scene.fbx(filepath='Z:/characters/production/character_pipeline/wardrobe_core4/rebind/astaroth/body_lod0_ue.fbx')
for o in bpy.data.objects:
    if o.type == 'MESH':
        M = np.array(o.matrix_world)
        co = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1,3)
        w = co @ M[:3,:3].T + M[:3,3]
        res['_body'] = {'name': o.name, 'min': w.min(0).round(4).tolist(), 'max': w.max(0).round(4).tolist()}
print('BODY', json.dumps(res['_body']), flush=True)

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 600; sc.render.resolution_y = 800
sc.render.image_settings.file_format = 'JPEG'

for n in names:
    t0 = time.time(); clear()
    bpy.ops.wm.obj_import(filepath=os.path.join(R, n, 'base.obj'))
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    o = obs[0]; me = o.data
    nv = len(me.vertices); nf = len(me.polygons)
    co = np.empty(nv*3); me.vertices.foreach_get('co', co); co = co.reshape(-1,3)
    M = np.array(o.matrix_world); w = co @ M[:3,:3].T + M[:3,3]
    ne = len(me.edges); ev = np.empty(ne*2, dtype=np.int64); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1,2)
    g = coo_matrix((np.ones(ne), (ev[:,0], ev[:,1])), shape=(nv, nv))
    nc, lab = connected_components(g, directed=False)
    cnt = np.sort(np.bincount(lab))[::-1]
    nl = len(me.loops); le = np.empty(nl, dtype=np.int64); me.loops.foreach_get('edge_index', le)
    ecount = np.bincount(le, minlength=ne)
    d = {'objects': len(obs), 'verts': nv, 'faces': nf,
         'min': w.min(0).round(4).tolist(), 'max': w.max(0).round(4).tolist(),
         'dims': (w.max(0)-w.min(0)).round(4).tolist(),
         'components': int(nc), 'top_comp': cnt[:6].tolist(),
         'boundary_edges': int((ecount == 1).sum()), 'nonmanifold_edges': int((ecount > 2).sum()), 'edges': ne,
         'uv': len(me.uv_layers), 'mats': len(me.materials)}
    # texture material
    img = bpy.data.images.load(os.path.join(R, n, 'texture_diffuse.png'))
    mat = bpy.data.materials.new('m'); mat.use_nodes = True
    nt = mat.node_tree; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
    nt.links.new(tx.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    me.materials.clear(); me.materials.append(mat)
    arr = np.array(img.pixels[:]).reshape(-1,4)[::97,:3]
    d['diffuse_mean'] = arr.mean(0).round(3).tolist(); d['diffuse_sat'] = float((arr.max(1)-arr.min(1)).mean().round(3))
    # cameras: front and side, ortho
    c = (w.min(0)+w.max(0))/2; ext = float((w.max(0)-w.min(0)).max())
    for tag, ang in (('front', 0.0), ('side', 1.5708)):
        cam_d = bpy.data.cameras.new('c'); cam_d.type = 'ORTHO'; cam_d.ortho_scale = ext*1.15
        cam = bpy.data.objects.new('c', cam_d); sc.collection.objects.link(cam); sc.camera = cam
        import math
        cam.location = (c[0] + math.sin(ang)*ext*3, c[1] - math.cos(ang)*ext*3, c[2])
        cam.rotation_euler = (math.pi/2, 0, ang)
        sc.render.filepath = os.path.join(OUT, n.replace(' ', '_') + '_' + tag + '.jpg')
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
    d['sec'] = round(time.time()-t0, 1)
    res[n] = d
    print('ART', n, json.dumps(d), flush=True)
    json.dump(res, open(os.path.join(OUT, 'probe.json'), 'w'), indent=1)
print('PROBE DONE', flush=True)
