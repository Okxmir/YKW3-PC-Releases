param([string]$name,[string]$exe,[string]$loc,[switch]$Vanilla)
$ErrorActionPreference='Stop'
$out=$PSScriptRoot

$stock=(Resolve-Path "$out/../essais/BingoFinalFR/profil").Path

$rom=Get-Content "$loc/Data/LastGame.txt" -First 1
$case=Join-Path $out $name
$profile="$case\profile"
if(Get-Process Engine,clockwork -ErrorAction SilentlyContinue){throw 'Game already running'}
if(Test-Path $case){throw 'Use a fresh test directory'}
New-Item -ItemType Directory -Path $profile|Out-Null
foreach($part in 'games','extdata','console_id','cec'){
    Copy-Item "$stock/$part" -Destination $profile -Recurse
}
Copy-Item "$loc/Data/modules" -Destination $profile -Recurse
if(!$Vanilla){New-Item -ItemType Junction -Path "$profile/mods" -Target "$loc/Data/mods"|Out-Null}
if(!$Vanilla){Copy-Item "$loc/Data/WarmUI.txt" -Destination $profile}
(Get-Content "$loc/Data/settings.ini") -replace '^fullscreen=.*','fullscreen=0' -replace '^volume=.*','volume=0'|Set-Content "$profile/settings.ini" -Encoding Ascii
$env:YKW3_TEST_DATA=$profile
$env:YW2_CONTROL=$case
$env:YKW3_PACKS="$loc\Assets"
$env:YW2_FPS='1'
$env:Path="$(Split-Path $out)\SingleROM\obj;$env:Path"
$steps='wait 735;hold a 12;wait 350;until titre 6200;wait 120;hold a 12;until journal 2100;wait 117;hold a 12;wait 410;wait 46;hold a 12;until exploration 2100;wait 100;hold cright 130;hold cleft 130;hold cup 88;hold cdown 88;wait 50;hold x 12;wait 160;click 295 76 9;wait 140;hold b 10;wait 110;hold b 10;wait 130;hold cright 156;hold cleft 156;wait 85;quit'
$steps.Split(';')|Set-Content "$case/cmd" -Encoding Ascii
$timer=[Diagnostics.Stopwatch]::StartNew()
$p=Start-Process -FilePath $exe -WorkingDirectory $case -ArgumentList ('--play "'+$rom+'"') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$case/out.log" -RedirectStandardError "$case/jeu.log"
$last=''
while(!$p.WaitForExit(200)){
    if((Get-Process Engine -ErrorAction SilentlyContinue|Where-Object Id -ne $p.Id) -or $timer.Elapsed.TotalSeconds -gt 165){
        'quit'|Add-Content "$case/cmd" -Encoding Ascii
        if(!$p.WaitForExit(2000)){$p.Kill();$p.WaitForExit()}
        throw 'Benchmark cancelled'
    }
    $current=Get-Content "$case/status" -Tail 1 -ErrorAction SilentlyContinue
    if($current -and $current -ne $last){
        "$($timer.ElapsedMilliseconds) $current"|Add-Content "$case/stages.txt"
        $last=$current
    }
}
Get-Content "$case/jeu.log"|Select-String 'controle:|remaster: texturesHD|^interface:|fatal'|Select-Object -Last 25
"elapsed $($timer.Elapsed.TotalSeconds) exit $($p.ExitCode)"


