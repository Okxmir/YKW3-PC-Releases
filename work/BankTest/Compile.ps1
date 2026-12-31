$ErrorActionPreference='Stop'
$here=$PSScriptRoot;$w=Split-Path $here;$source="$w\Release132";$rt="$w\SingleROM\Host\runtime\src"
$base=Get-Content "$source\Build.cmd"
python -B prepn.py
if($LASTEXITCODE){throw 'prepare'}
$cc=$base[3].Replace($source,$here).Replace(" -c "," -I$rt\kernel -c ")
$link=$base[9].Replace("$source\sdl.cpp.obj","$here\sn.cpp.obj").Replace('CMakeFiles\runtime.dir\runtime\src\kernel\kernel.cpp.obj',"$here\kn.cpp.obj").Replace("/out:$source\Engine.exe","/out:$here\Natif.exe").Replace("$source\Runtime.","$here\Natif.")
if(!$link.Contains("/out:$here\Natif.exe") -or !$link.Contains("$here\kn.cpp.obj")){throw 'Wrong target'}
$fc=$base[5].Replace($source,$here).Replace(" -c "," -I$source -c ").Replace('fusion.cpp','fn.cpp')
$link=$link.Replace("$source\Stage.obj","$here\Stage.obj")
@($base[0..2];$fc;$base[4];$cc.Replace('sdl.cpp','kn.cpp');$base[4];$cc.Replace('sdl.cpp','sn.cpp');$base[4];$link;$base[4]) | Set-Content BuildN.cmd -Encoding ascii
Push-Location "$w\SingleROM\obj"
try{
 & "$here\BuildN.cmd" *> "$here\buildN.log"
 if($LASTEXITCODE){Get-Content "$here\buildN.log"|Select-String 'error|erreur|fatal' |Select-Object -First 10;throw 'Build failed'}
}finally{Pop-Location}
