param([string]$tag = 'art6', [switch]$skipfit)
$R = 'Z:\characters\production\character_pipeline\wardrobe_core4\rebind'
$A = "$R\astaroth\articles"
$log = "$A\full_chain.log"
"FULL START $(Get-Date)" | Out-File $log
if (-not $skipfit) {
  & "$R\fit_chain2.ps1"
  Get-Content "$A\fit_chain.log" | Select-String 'FINAL|CULL|BELT|Error|Trace|File' | Out-File $log -Append
}
& "$R\export_chain.ps1"
Get-Content "$A\export_chain.log" | Select-String 'ASSEMBLE|MASK covered|EXPORTED|Error|rror|Trace' | Out-File $log -Append
python "$R\tex_grade.py" Coat 0.55 1.1 | Out-File $log -Append
python "$R\tex_grade.py" Ascot 0.7 1.0 | Out-File $log -Append
& "$R\reinstall.ps1" astaroth Astaroth /Game/MetaHumans/Astaroth/BP_Astaroth /Game/MetaHumans/Astaroth/Body/SKM_Astaroth_BodyMesh
Get-Content "$R\astaroth\reinstall.log" | Select-String -Pattern 'INSTALLED|rror|Traceback' | Out-File $log -Append
Set-Location 'Z:\characters\production\tools\ue_mcp'
python run_py.py "$R\ue_article_mats.py" "DEST='/Game/_1A1_/Astaroth/Costume'" "TEXDIR='Z:/characters/production/character_pipeline/wardrobe_core4/rebind/astaroth/articles/tex'" "KEYS=['Ascot','Belt','Book','Boots','Coat','Pants','Vest']" "SHINY_W=0.0" "SPEC=0.08" 2>&1 | Select-String 'SLOTS|rror' | Out-File $log -Append
python run_py.py "$R\ue_staff_install.py" "ACTOR='Astaroth'" "BP='/Game/MetaHumans/Astaroth/BP_Astaroth'" "BODY='/Game/MetaHumans/Astaroth/Body/SKM_Astaroth_BodyMesh'" "FBX='Z:/characters/production/character_pipeline/wardrobe_core4/rebind/astaroth/Astaroth_Staff_v001.fbx'" "TEXDIR='Z:/characters/production/character_pipeline/wardrobe_core4/rebind/astaroth/articles/tex'" "VISIBLE=True" 2>&1 | Select-String 'STAFF|rror' | Out-File $log -Append
& "$R\study.ps1" astaroth /Game/MetaHumans/Astaroth/BP_Astaroth $tag
"FULL DONE $(Get-Date)" | Out-File $log -Append
