$ErrorActionPreference='Stop'
$n=$PSScriptRoot
$w=Split-Path $n
$d="$w\Pad110"
$b="$w\Combat109"
$f="$w\SingleROM\Host\runtime\src\frontend"
$a=Get-Content "$d/preview.cmd"
$cc=Get-Content "$b/build.cmd"|Where-Object {$_ -like '* -c *sdl.cpp'}|Select-Object -first 1
$cc=$cc.Replace("$b\sdl.cpp.obj","$n\sdl.cpp.obj").Replace("$b\Engine.pdb","$n\Online.pdb").Replace("$f\sdl.cpp","$n\sdl.cpp")
$link=($a|Where-Object {$_ -like '*link.exe *'}).Replace("$b\sdl.cpp.obj","$n\sdl.cpp.obj").Replace("$d\Preview.exe","$n\Kit\OnlineEngine.exe").Replace("$d\Preview.pdb","$n\OnlineEngine.pdb")
if(!$cc.Contains("-c $n\sdl.cpp") -or !$link.Contains("/out:$n\Kit\OnlineEngine.exe") -or !$link.Contains("$n\sdl.cpp.obj")){throw 'Wrong compile command'}
$fc=Get-Content "$d/build.cmd"|Where-Object {$_ -like '* -c *fusion.cpp'}|Select-Object -first 1
$fc=$fc.Replace("$d\fusion.cpp","$n\fusion.cpp").Replace("$d\Engine.pdb","$n\Online.pdb")
$link=$link.Replace("$d\fusion.cpp.obj","$n\fusion.cpp.obj")
if(!$fc.Contains("-c $n\fusion.cpp") -or !$link.Contains("$n\fusion.cpp.obj")){throw 'Wrong layout command'}
$before='    // A choice list has an LCD-wide black backing'
$layout=[IO.File]::ReadAllText("$d/fusion.cpp")
$layout=$layout.Replace('#include "fusion.h"','#include "fusion.h"'+[Environment]::NewLine+'#include "NetworkAtlas.h"')
$questAnchor='    bool dimmed=std::any_of(b.begin(),b.end(),fullTint);'
if(!$layout.Contains($questAnchor)){throw 'Missing quest layout anchor'}
$layout=$layout.Replace($questAnchor,'#include "quest_layout.inc"'+[Environment]::NewLine+$questAnchor)
if(!$layout.Contains($before)){throw 'Missing layout anchor'}
$extra=[IO.File]::ReadAllText("$n/network_layout.inc")
[IO.File]::WriteAllText("$n/fusion.cpp",$layout.Replace($before,$extra+[Environment]::NewLine+$before),[Text.UTF8Encoding]::new($false))
(@($a[0..2])+@($cc,'if errorlevel 1 exit /b 1',$fc,'if errorlevel 1 exit /b 1',$link,'exit /b %errorlevel%'))|Set-Content "$n/online.cmd" -Encoding ASCII
$orig=[IO.File]::ReadAllText("$f/sdl.cpp").Replace("`r`n","`n")
$orig=$orig.Replace('Input input() {',('#include "online_input.h"'+"`nInput input() {")).Replace("    return in;`n}`n`nvoid play_audio","    netChoice.apply(in,top_frames.load(std::memory_order_relaxed));`n    return in;`n}`n`nvoid play_audio").Replace("if(test && control)control.layers(scene,fusion.mode);","netChoice.observe(scene);`n            if(test && control)control.layers(scene,fusion.mode);")
if(($orig.Split(@("netChoice."),[StringSplitOptions]::None)).Length -ne 3){throw 'Missing hook'}
[IO.File]::WriteAllText("$n/sdl.cpp",$orig,[Text.UTF8Encoding]::new($false))
Push-Location "$w\SingleROM\obj"
try { & "$n/online.cmd";if($LASTEXITCODE){throw 'Build failed'} }finally{Pop-Location}

