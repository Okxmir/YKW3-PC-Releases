$ErrorActionPreference='Stop'
$h=$PSScriptRoot;$w=Split-Path $h;$n="$w\BlastersOnline";$dest="$h\Compiled"
$from="$n\Integrated"
$cmd=Get-Content "$from\Compile.cmd"
if(!$cmd[9].Contains("-c $from\sdl.cpp") -or !$cmd[11].Contains("$from\sdl.cpp.obj")){throw 'Wrong compile recipe'}
$head=[IO.File]::ReadAllText("$n\online_input.h")
$head=$head.Substring(0,$head.IndexOf('    enum Phase')).Replace('std::getenv("YKW3_SUPABASE") != nullptr','pcnet::memory()!=nullptr')
[IO.File]::WriteAllText("$dest\Choices.h",$head+[IO.File]::ReadAllText("$n\InGame.h"))
Copy-Item "$from\sdl.cpp" -Destination "$dest\sdl.cpp" -Force
$compile=$cmd[9].Replace("$from\sdl.cpp","$dest\sdl.cpp").Replace("$from\Online.pdb","$dest\Online.pdb")
$link=$cmd[11].Replace("$from\sdl.cpp.obj","$dest\sdl.cpp.obj").Replace("$from\Runtime.","$dest\Runtime.")
if(!$cmd[3].Contains("-c $n\fusion.cpp") -or !$link.Contains("$n\fusion.cpp.obj")){throw 'Wrong layout command'}
$fusion=$cmd[3].Replace("$n\fusion.cpp.obj","$dest\fusion.cpp.obj").Replace("$n\Online.pdb","$dest\Online.pdb")
$link=$link.Replace("$n\fusion.cpp.obj","$dest\fusion.cpp.obj")
($cmd[0..2]+@($fusion,$cmd[4],$compile,$cmd[10],$link,$cmd[12]))|Set-Content "$dest\Build.cmd" -Encoding ASCII
Push-Location "$w\SingleROM\obj"
try{
 & "$dest\Build.cmd"
 if($LASTEXITCODE){throw 'Engine build failed'}
 Copy-Item "$dest\Runtime.exe" "$h\Kit\Engine.exe" -Force
}finally{Pop-Location}
