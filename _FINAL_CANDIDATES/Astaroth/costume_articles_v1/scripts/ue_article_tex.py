# prepends: DEST
# Article textures imported with the costume FBX: never stream (no low-mip studies), correct colour space for data maps.
import unreal
EAL = unreal.EditorAssetLibrary
n = 0
for p in EAL.list_assets(DEST, recursive=False, include_folder=False):
    a = unreal.load_asset(p)
    if not isinstance(a, unreal.Texture2D): continue
    nm = a.get_name()
    if not nm.startswith('T_AS_'): continue
    a.set_editor_property('never_stream', True)
    low = nm.lower()
    if 'normal' in low:
        a.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        a.set_editor_property('srgb', False)
    elif any(k in low for k in ('roughness', 'metallic', 'pbr')):
        a.set_editor_property('srgb', False)
    EAL.save_loaded_asset(a); n += 1
sk = unreal.load_asset(DEST + '/SK_Astaroth_Costume')
mats = [(m.material_slot_name, m.material_interface.get_path_name() if m.material_interface else None) for m in sk.materials]
print('TEXFIX', n, 'textures; costume slots', mats)
