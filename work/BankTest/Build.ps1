param([switch]$UI)
$ErrorActionPreference='Stop'
$here=$PSScriptRoot;$w=Split-Path $here;$source="$w\Release132";$rt="$w\SingleROM\Host\runtime\src"
$base=Get-Content "$source\Build.cmd"
if(!$UI){python -B prepare.py;if($LASTEXITCODE){throw 'prepare'}}
$cc=$base[3].Replace($source,$here).Replace(' /c ',' /c ').Replace(" -c "," -I$rt\kernel -c ")
$link=$base[9].Replace("$source\sdl.cpp.obj","$here\sdl.cpp.obj").Replace('CMakeFiles\runtime.dir\runtime\src\kernel\kernel.cpp.obj',"$here\kernel.cpp.obj $here\shop.cpp.obj gdiplus.lib").Replace("/out:$source\Engine.exe","/out:$here\Banque.exe")
if(!$link.Contains("/out:$here\Banque.exe") -or !$link.Contains("$here\kernel.cpp.obj")){throw 'Wrong target'}
@($base[0..2];if(!$UI){$cc.Replace('sdl.cpp','kernel.cpp');$base[4];$cc;$base[4]};$cc.Replace('sdl.cpp','shop.cpp');$base[4];$link;$base[4]) | Set-Content Build.cmd -Encoding ascii
Push-Location "$w\SingleROM\obj"
try{
 & "$here\Build.cmd" *> "$here\build.log"
 if($LASTEXITCODE){Get-Content "$here\build.log"|Select-String 'error|erreur|fatal' |Select-Object -First 10;throw 'Build failed'}
}finally{Pop-Location}

