$env:FORCE_SHOW_BELOW_Z = '0.40'
$env:FORCE_SHOW_FEET = '1'
$d = 'Z:\characters\production\character_pipeline\wardrobe_core4\rebind'
$A = "$d\astaroth\articles"
$B = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$log = "$A\export_chain.log"
"EXPORT START $(Get-Date)" | Out-File $log
$pat = 'ASSEMBLE|MASK|FOOT|EXPORTED|DONE|SAVED|Error|rror|Traceback|  File'
& $B -b --factory-startup -P "$d\article_assemble.py" -- 'pants:cull' 'boots' 'vest:cull' 'belt' 'book' 'ascot' 'coat' 2>&1 | Select-String $pat | Out-File $log -Append
& $B -b --python "$d\remask_export.py" -- astaroth 2>&1 | Select-String $pat | Out-File $log -Append
& $B -b --python "$d\face_mask.py" -- astaroth 2>&1 | Select-String $pat | Out-File $log -Append
"BLENDER EXPORT DONE $(Get-Date)" | Out-File $log -Append
