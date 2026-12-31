$ErrorActionPreference='Stop'
$here=$PSScriptRoot;$w=Split-Path $here
python -X utf8 probe.py
if($LASTEXITCODE){throw 'source'}
$cc=Get-Content Build-gpu.cmd
$cmd=@($cc[0..2])
foreach($key in 'Reference','Optimized'){
$cmd+=$cc[3].Replace('gpu.cpp',"$key.cpp")
$cmd+=$cc[4]
$cmd+=$cc[5].Replace('gpu.cpp.obj',"$key.cpp.obj").Replace('Engine.exe',"$key.exe")
$cmd+=$cc[6]
}
$cmd|Set-Content Tests.cmd -Encoding ascii
Push-Location "$w\SingleROM\obj"
try{
 & "$here\Tests.cmd" *> "$here\tests.log"
 if($LASTEXITCODE){Get-Content "$here\tests.log"|Select-String 'error|erreur|fatal' |Select-Object -First 10;throw 'Build failed'}
}finally{Pop-Location}

