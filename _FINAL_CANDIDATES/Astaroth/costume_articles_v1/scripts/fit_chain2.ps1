$d = 'Z:\characters\production\character_pipeline\wardrobe_core4\rebind'
$A = "$d\astaroth\articles"
$B = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$log = "$A\fit_chain.log"
"CHAIN START $(Get-Date)" | Out-File $log
$pat = '^(GLOBAL|SLEEVE|INFLATE|PUSH|RELAX|COMPRESS|FINAL|STACK|FIT|CULL|BELT|PROP|NECK|Error|Trace|  File|\w+Error)'
function Run($script, $k) { & $B -b --factory-startup -P "$d\$script" -- $k 2>&1 | Select-String $pat | ForEach-Object { "$k :: $($_.Line)" } | Out-File $log -Append }
foreach ($k in @('pants','boots','vest')) { Run 'article_fit.py' $k }
Run 'article_belt.py' 'belt'
Run 'article_prop.py' 'book'
Run 'article_fit.py' 'coat_solo'
Remove-Item "$A\fit\*_cull.blend" -ErrorAction SilentlyContinue
& $B -b --factory-startup -P "$d\article_cull.py" -- 'vest:pants+belt+book+coat_solo' 'pants:vest+boots+belt+book+coat_solo' --stack 'pants,boots,vest,belt,book' 2>&1 | Select-String $pat | ForEach-Object { "cull :: $($_.Line)" } | Out-File $log -Append
Run 'article_fit.py' 'ascot'
Run 'article_fit.py' 'coat'
& $B -b --factory-startup -P "$d\article_staff.py" -- staff 2>&1 | Select-String 'STAFF|Error|Trace' | ForEach-Object { "staff :: $($_.Line)" } | Out-File $log -Append
"CHAIN DONE $(Get-Date)" | Out-File $log -Append
