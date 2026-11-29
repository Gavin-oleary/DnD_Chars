import bpy, os, sys, time, numpy as np
R = 'Z:/Rodin_Character_Models/Astaroth/references/equipment_bang'
OUT = 'Z:/characters/production/character_pipeline/wardrobe_core4/rebind/astaroth/articles'
os.makedirs(OUT, exist_ok=True)
TARGET = {'Coat': 140000, 'vest': 80000, 'shirt': 80000, 'pants': 60000, 'Boots': 60000, 'Belt': 30000,
          'ascot': 40000, 'chain': 50000, 'spell book': 40000, 'Staff': 40000}
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(TARGET)
for n in argv:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=os.path.join(R, n, 'base.obj'))
    o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
    key = n.replace(' ', '_').lower()
    o.name = 'ART_' + key; o.data.name = o.name
    nf = len(o.data.polygons)
    m = o.modifiers.new('dec', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = min(1.0, TARGET[n] / nf)
    m.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='dec')
    mat = bpy.data.materials.new('MAT_' + key)
    nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
    for ch, inp, cs in (('diffuse', 'Base Color', 'sRGB'), ('roughness', 'Roughness', 'Non-Color'), ('metallic', 'Metallic', 'Non-Color')):
        img = bpy.data.images.load(os.path.join(R, n, f'texture_{ch}.png')); img.colorspace_settings.name = cs
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
        nt.links.new(tx.outputs['Color'], bs.inputs[inp])
    img = bpy.data.images.load(os.path.join(R, n, 'texture_normal.png')); img.colorspace_settings.name = 'Non-Color'
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tx.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    o.data.materials.clear(); o.data.materials.append(mat)
    o['src_dir'] = os.path.join(R, n)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, key + '.blend'))
    print('DEC', n, nf, '->', len(o.data.polygons), round(time.time() - t0, 1), flush=True)
print('DEC DONE', flush=True)
