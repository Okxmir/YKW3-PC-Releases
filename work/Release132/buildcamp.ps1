$ErrorActionPreference='Stop'
$w=Split-Path $PSScriptRoot; $here=$PSScriptRoot
$base=Get-Content "$w\Release130\Build.cmd"
$cmd=$base[3].Replace("$w\Release130",$here)
Copy-Item "$w\Release130\fusion.h","$w\Release130\alarm.inc","$w\Release130\Raft.h" $here
$sdl=(Get-Content "$w\Release129\Build.cmd")[3].Replace("$w\Release129",$here)
Copy-Item "$w\Release129\Pacing.h","$w\Release129\battle_drag.h","$w\Release129\Choices.h","$w\Release129\PadTransition.h" $here
$gpu=(Get-Content "$w\Release126\Build.cmd")[5].Replace("$w\Release126",$here)
$link=$base[5].Replace("$w\Release129\sdl.cpp.obj","$here\sdl.cpp.obj").Replace("$w\Release126\gpu.cpp.obj","$here\gpu.cpp.obj").Replace("$w\Release130",$here)
foreach($s in @("/out:$here\Engine.exe","CMakeFiles\runtime.dir\runtime\src\video\pica.cpp.obj","$here\Stage.obj","$here\sdl.cpp.obj","$here\gpu.cpp.obj")){if(!$link.Contains($s)){throw "Wrong target $s"}}
if(!$gpu.Contains("$here\gpu.cpp")){throw 'Wrong gpu compile'}
@($base[0..2];$sdl;$base[4];$cmd;$base[4];$gpu;$base[4];$link;$base[4])|Set-Content "$here\Build.cmd" -Encoding ASCII
Push-Location "$w\SingleROM\obj"
try{& "$here\Build.cmd" *> "$here\build.log";if($LASTEXITCODE){Select-String 'error' "$here\build.log"|Select-Object -First 4;throw 'build'}}finally{Pop-Location}

