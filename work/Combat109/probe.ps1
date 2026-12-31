param([string]$name,[string]$exe,[string]$steps,[string]$sample="Guard8FR4",[int]$scale=5)
$ErrorActionPreference='Stop'
$w=Split-Path $PSScriptRoot
$ld="$w\Dungeons\InfiniteInferno"
$from="$ld\Trials\$sample"
$inputDir="$from\profil"
$loc="D:\YoKaiWatch3-1080p\Verifications\Dungeons\Limbes-lab\Release107\Player106"
$test="$PSScriptRoot\$name"
if(Test-Path $test){throw 'Use a fresh profile'}
$profile=(New-Item -ItemType Directory "$test\profile").FullName
foreach($part in 'games','extdata','console_id','cec'){
 Copy-Item "$ld\Trials\Guard08Final2\profil\$part" -Destination $profile -Recurse
}
Copy-Item "$loc\Data\modules" -Destination $profile -Recurse
New-Item -ItemType Junction -Path "$profile\mods" -Target "$inputDir\mods"|Out-Null
(Get-Content "$inputDir\settings.ini") -replace '^fullscreen=.*','fullscreen=0' -replace '^resolution=.*',("resolution="+$scale) -replace '^hd_textures=.*','hd_textures=1' -replace '^volume=.*','volume=0'|Set-Content "$profile\settings.ini" -Encoding ASCII
$env:YW2_CONTROL=$test
$env:YKW3_TEST_DATA=$profile
$env:YKW3_PACKS="$loc\Assets"
$env:YKW3_TRACE_BATTLE_PAD="1"
$env:Path="$w\SingleROM\obj;$env:Path"
$rom=Get-Content "$loc\Data\LastGame.txt" -First 1
$intro=Get-Content "$from\cmd" -First 95|Where-Object {$_ -notlike 'shot text*'}
$intro=$intro[0..10]+$intro[13..($intro.Count-1)]
($intro+$steps.Split(';'))|Set-Content "$test\cmd" -Encoding ASCII
$p=Start-Process -FilePath $exe -WorkingDirectory $test -ArgumentList ('--play "'+$rom+'"') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$test\out.log" -RedirectStandardError "$test\jeu.log"
"Test PID $($p.Id)"

