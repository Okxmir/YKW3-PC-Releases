$ErrorActionPreference='Stop'
$here=$PSScriptRoot;$w=Split-Path $here;$source="$w\Release132";$rt="$w\SingleROM\Host\runtime\src"
$base=Get-Content "$source\Build.cmd"
python -B multi.py
if($LASTEXITCODE){throw 'prepare'}
$cc=$base[3].Replace($source,$here).Replace(" -c "," -I$rt\kernel -c ")
$link=$base[9].Replace("$source\sdl.cpp.obj","$here\s5.cpp.obj").Replace('CMakeFiles\runtime.dir\runtime\src\kernel\kernel.cpp.obj',"$here\k5.cpp.obj").Replace("/out:$source\Engine.exe","/out:$here\Desk.exe").Replace("$source\Runtime.","$here\Desk.")
if(!$link.Contains("/out:$here\Desk.exe") -or !$link.Contains("$here\k5.cpp.obj")){throw 'Wrong target'}
$fc=$base[5].Replace($source,$here).Replace(" -c "," -I$source -c ").Replace('fusion.cpp','f5.cpp').Replace('Stage.obj','Stage5.obj')
$link=$link.Replace("$source\Stage.obj","$here\Stage5.obj")
@($base[0..2];$fc;$base[4];$cc.Replace('sdl.cpp','k5.cpp');$base[4];$cc.Replace('sdl.cpp','s5.cpp');$base[4];$link;$base[4]) | Set-Content Build5.cmd -Encoding ascii
Push-Location "$w\SingleROM\obj"
try{
 & "$here\Build5.cmd" *> "$here\build5.log"
 if($LASTEXITCODE){Get-Content "$here\build5.log"|Select-String 'error|erreur|fatal' |Select-Object -First 10;throw 'Build failed'}
}finally{Pop-Location}
