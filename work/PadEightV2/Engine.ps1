$ErrorActionPreference='Stop'
$here=$PSScriptRoot
$w=Split-Path $here
$old="$w\Release123\Compiled"
$base="$w\Release120"
$ref="$w\Release124\Kit"
Set-Location $here
node pack.cjs
if($LASTEXITCODE){throw 'Packing error'}
if((Get-FileHash "$old\Trial.exe").Hash -ne (Get-FileHash "$ref\Engine.exe").Hash -or (Get-FileHash "$old\remaster.cpp.obj").Hash -ne (Get-FileHash "$base\Compiled\remaster.cpp.obj").Hash){throw 'Mismatched engine sources'}
$src=[IO.File]::ReadAllText("$base\remaster.cpp")
$anchor='int signs=lettering.apply(r,result);'
if(!$src.Contains($anchor)){throw 'Missing graphics hook'}
$src=$src.Replace('#include "trial.h"','#include "trial.h"'+[Environment]::NewLine+'#include "pad_eight.h"').Replace($anchor,$anchor+@"

        if(signs>=0 && hd::pad_eight::apply(r.hash,r.w,r.h,r.format,r.scale,result) && test())
            LOG("HD Pad: 8 icons, 10 slots");
"@)
[IO.File]::WriteAllText("$here\remaster.cpp",$src)
$cmd=Get-Content "$base\Compiled\Stage.cmd"
$compile=$cmd[3].Replace("$base\Compiled",$here)
$compile=$compile.Substring(0,$compile.LastIndexOf(' -c '))+" -I$base -c $here\remaster.cpp"
$link=(Get-Content "$old\BuildSDL.cmd"|Where-Object {$_ -like '*link.exe *'}).Replace("$old\remaster.cpp.obj","$here\remaster.cpp.obj").Replace("$old\Trial.exe","$here\Engine.exe").Replace("$old\Runtime.lib","$here\Runtime.lib").Replace("$old\Runtime.pdb","$here\Runtime.pdb")
if(!$link.Contains("/out:$here\Engine.exe") -or !$compile.Contains("/Fo$here\remaster.cpp.obj")){throw 'Wrong target'}
@($cmd[0..2];$compile;'if errorlevel 1 exit /b 1';$link;'exit /b %errorlevel%')|Set-Content "$here\Stage.cmd" -Encoding ASCII
Push-Location "$w\SingleROM\obj"
try { & "$here\Stage.cmd";if($LASTEXITCODE){throw 'Engine build failed'}} finally {Pop-Location}

