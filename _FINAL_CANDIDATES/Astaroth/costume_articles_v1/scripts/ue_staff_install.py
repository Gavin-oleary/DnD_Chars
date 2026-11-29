# prepends: ACTOR, BP, BODY, FBX, TEXDIR, VISIBLE (bool)
# Equipable staff: its own skeletal mesh on the body skeleton (skinned to the hand), a 'Staff' component under Body that
# copies the body pose. Equip / unequip = set the component visible / hidden (or swap its mesh).
import unreal
L = unreal.SubobjectDataBlueprintFunctionLibrary; EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
dest = f'/Game/_1A1_/{ACTOR}/Weapons'
body_sk = unreal.load_asset(BODY)
task = unreal.AssetImportTask(); task.filename = FBX; task.destination_path = dest; task.destination_name = f'SK_{ACTOR}_Staff'
task.automated = True; task.replace_existing = True; task.save = True
ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = True; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
ui.skeleton = body_sk.skeleton; ui.import_materials = False; ui.import_textures = False; ui.import_animations = False; ui.create_physics_asset = False
sd = ui.skeletal_mesh_import_data
for k, v in (('import_morph_targets', False), ('update_skeleton_reference_pose', False), ('use_t0_as_ref_pose', False)):
    try: sd.set_editor_property(k, v)
    except Exception: pass
task.options = ui
try: task.set_editor_property('async_', False)
except Exception: pass
AT.import_asset_tasks([task])
sk = unreal.load_asset(f'{dest}/SK_{ACTOR}_Staff')
def imp(path, name):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = dest; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True; AT.import_asset_tasks([t]); a = unreal.load_asset(f'{dest}/{name}')
    a.set_editor_property('never_stream', True); return a
d = imp(f'{TEXDIR}/T_AS_Staff_diffuse.png', 'T_AS_Staff_D')
n = imp(f'{TEXDIR}/T_AS_Staff_normal.png', 'T_AS_Staff_N'); n.set_editor_property('srgb', False)
n.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
for a in (d, n): EAL.save_loaded_asset(a)
mp = f'{dest}/MI_AS_Staff'
if EAL.does_asset_exist(mp): EAL.delete_asset(mp)
mi = EAL.duplicate_asset(f'/Game/_1A1_/{ACTOR}/Costume/AS_Rodin_Costume_PBR', mp)
MEL.set_material_instance_texture_parameter_value(mi, 'DiffuseColorMap', d)
MEL.set_material_instance_texture_parameter_value(mi, 'NormalMap', n)
MEL.set_material_instance_scalar_parameter_value(mi, 'ShininessMapWeight', 0.0)
MEL.set_material_instance_vector_parameter_value(mi, 'SpecularColor', unreal.LinearColor(0.15, 0.15, 0.15, 1))
MEL.update_material_instance(mi); EAL.save_loaded_asset(mi)
mats = list(sk.materials)
for i, m in enumerate(mats): m.set_editor_property('material_interface', mi); mats[i] = m
sk.set_editor_property('materials', mats); EAL.save_loaded_asset(sk)
bp = unreal.load_asset(BP)
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = sds.k2_gather_subobject_data_for_blueprint(bp)
def named(nm): return [h for h in handles if str(L.get_variable_name(L.get_data(h))) == nm]
body_h = next(h for h in named('Body') if isinstance(L.get_object(L.get_data(h)), unreal.SkeletalMeshComponent))
ex = named('Staff')
if ex: h = ex[0]
else:
    res = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=body_h, new_class=unreal.SkeletalMeshComponent, blueprint_context=bp))
    h = res[0] if isinstance(res, tuple) else res
    sds.rename_subobject(h, unreal.Text('Staff'))
comp = L.get_object(L.get_data(h))
comp.set_editor_property('skeletal_mesh_asset', sk)
comp.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_BLUEPRINT)
comp.set_editor_property('anim_class', unreal.load_asset('/Game/MetaHumans/Common/Animation/ABP_Clothing_PostProcess').generated_class())
comp.set_editor_property('visible', bool(VISIBLE))
unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp)
print('STAFF INSTALLED', sk.get_path_name(), 'visible', VISIBLE)
