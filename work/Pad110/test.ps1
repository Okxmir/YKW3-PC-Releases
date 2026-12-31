param([string]$name,[string]$exe,[string]$steps,[string]$lang='fr')
$ErrorActionPreference='Stop'
$w=Split-Path $PSScriptRoot
$ld="$w\Dungeons\InfiniteInferno"
. "$ld/profiles.ps1"
$ed=Get-LimbesEdition $lang
$loc="$VerifyRoot\Dungeons\Combat109"
$test="$PSScriptRoot\$name"
if(Test-Path $test){throw 'Use a fresh profile'}
$profile=(New-Item -ItemType Directory "$test\profile").FullName
Copy-LimbesProgress "$w\essais\BingoFinalFR\profil" $profile $ed
New-Item -ItemType Junction -Path "$profile\modules" -Target $PrivateModules|Out-Null
New-LimbesPackLinks "$test\Packs" @($lang)
(Get-Content "$loc\Data\settings.ini") -replace '^fullscreen=.*','fullscreen=0' -replace '^language=.*',("language="+$ed.Index) -replace '^frame_interpolation=.*','frame_interpolation=0' -replace '^volume=.*','volume=0'|Set-Content "$profile\settings.ini" -Encoding ASCII
$env:YW2_CONTROL=$test
$env:YKW3_TEST_DATA=$profile
$env:YKW3_PACKS="$test\Packs"
$env:Path="$w\SingleROM\obj;$env:Path"
$intro=Get-Content "$w\Performance108\Live108\cmd" -First 10
if($lang -ne 'fr'){$intro+=@('shot notice','hold a 12','wait 148','hold a 12')}
($intro+@("until exploration 2100","wait 120")+$steps.Split(';'))|Set-Content "$test\cmd" -Encoding ASCII
$p=Start-Process -FilePath $exe -WorkingDirectory $test -ArgumentList ('--play "'+$ed.Cartridge+'"') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$test\out.log" -RedirectStandardError "$test\jeu.log"
"Test PID $($p.Id)"
