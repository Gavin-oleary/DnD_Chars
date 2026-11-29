# prepends: DEST, TEXDIR, KEYS (list of article names, e.g. ['Coat', 'Vest'])
# One material instance per article (same parent as the old Rodin costume material), textures never stream.
import unreal
EAL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
old = unreal.load_asset(DEST + '/AS_Rodin_Costume_PBR')
parent = old.get_editor_property('parent') if old else unreal.load_asset('/Engine/EngineMaterials/FBXLegacyPhongSurfaceMaterial')
print('PARENT', parent.get_path_name())
adest = DEST + '/Articles'
def imp(path, name):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = adest; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    AT.import_asset_tasks([t]); return unreal.load_asset(f'{adest}/{name}')
sk = unreal.load_asset(DEST + '/SK_Astaroth_Costume')
mats = list(sk.materials)
for K in KEYS:
    d = imp(f'{TEXDIR}/T_AS_{K}_diffuse.png', f'T_AS_{K}_D')
    nrm = imp(f'{TEXDIR}/T_AS_{K}_normal.png', f'T_AS_{K}_N')
    d.set_editor_property('never_stream', True)
    nrm.set_editor_property('never_stream', True); nrm.set_editor_property('srgb', False)
    nrm.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
    EAL.save_loaded_asset(d); EAL.save_loaded_asset(nrm)
    mn = f'MI_AS_{K}'
    if EAL.does_asset_exist(f'{adest}/{mn}'): EAL.delete_asset(f'{adest}/{mn}')
    mi = EAL.duplicate_asset(DEST + '/AS_Rodin_Costume_PBR', f'{adest}/{mn}')
    rg = imp(f'{TEXDIR}/T_AS_{K}_roughness.png', f'T_AS_{K}_R'); rg.set_editor_property('never_stream', True); rg.set_editor_property('srgb', False); EAL.save_loaded_asset(rg)
    MEL.set_material_instance_texture_parameter_value(mi, 'ShininessMap', rg)
    MEL.set_material_instance_texture_parameter_value(mi, 'DiffuseColorMap', d)
    MEL.set_material_instance_texture_parameter_value(mi, 'NormalMap', nrm)
    MEL.set_material_instance_scalar_parameter_value(mi, 'ShininessMapWeight', SHINY_W)
    MEL.set_material_instance_vector_parameter_value(mi, 'SpecularColor', unreal.LinearColor(SPEC, SPEC, SPEC, 1))
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi)
    for i, m in enumerate(mats):
        if str(m.material_slot_name) == mn:
            m.set_editor_property('material_interface', mi); mats[i] = m
    print('MAT', mn, flush=True)
sk.set_editor_property('materials', mats)
EAL.save_loaded_asset(sk)
print('SLOTS', [(str(m.material_slot_name), m.material_interface.get_name()) for m in sk.materials])
