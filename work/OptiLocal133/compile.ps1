param($parts='fusion,gpu,sdl,kernel,fs,dump,mods,link')
$ErrorActionPreference='Stop'
$here=$PSScriptRoot;$w=Split-Path $here;$source="$w\Release132";$rt="$w\SingleROM\Host\runtime\src"
$base=Get-Content "$source\Build.cmd"
$cc=$base[3].Replace($source,$here).Replace(" -c "," -I$rt\kernel -I$here -c ")
$link=$base[9].Replace($source,$here).Replace("$w\Performance108\dump.cpp.obj","$here\dump.cpp.obj")
foreach($file in 'kernel\kernel.cpp','hle\fs.cpp','mods.cpp'){
$link=$link.Replace("CMakeFiles\runtime.dir\runtime\src\$file.obj","$here\"+(Split-Path $file -Leaf)+'.obj')}
$jobs=@($base[0..2])
foreach($name in ($parts -split ',')){
$jobs+=switch ($name){
'fusion' {$base[5].Replace($source,$here)}
'gpu' {$base[7].Replace($source,$here)}
'link' {$link}
default {$cc.Replace('sdl.cpp',"$name.cpp")}
}
$jobs+=$base[4]}
$label=$parts.Split(',')[0]
$jobs|Set-Content "$here\Build-$label.cmd" -Encoding ascii
Push-Location "$w\SingleROM\obj"
try{
 & "$here\Build-$label.cmd" *> "$here\build-$label.log"
 if($LASTEXITCODE){Get-Content "$here\build-$label.log"|Select-String 'error|erreur|fatal' |Select-Object -First 10;throw 'Build failed'}
}finally{Pop-Location}

