param([string]$name,[switch]$Original)
$ErrorActionPreference='Stop'
$out=$PSScriptRoot
$loc='D:\YoKaiWatch3-1080p\Verifications\Dungeons\Infinite-Inferno-106'
$stock=(Resolve-Path "$out/../essais/BingoFinalFR/profil").Path
$exe=if($Original){"$out\Before\Engine.exe"}else{"$out\Engine.exe"}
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
Copy-Item "$out/ReadCache.tsv" -Destination $profile
if(Test-Path "$out/WarmUI.txt"){Copy-Item "$out/WarmUI.txt" -Destination $profile}
(Get-Content "$loc/Data/settings.ini") -replace '^fullscreen=.*','fullscreen=0' -replace '^volume=.*','volume=0'|Set-Content "$profile/settings.ini" -Encoding Ascii
$env:YKW3_TEST_DATA=$profile
$env:YW2_CONTROL=$case
$env:YKW3_PACKS="$loc\Assets"
$env:YW2_FPS='1'
$env:Path="$(Split-Path $out)\SingleROM\obj;$env:Path"
$steps='wait 735;hold a 12;wait 350;until titre 6200;wait 120;hold a 12;until journal 2100;wait 117;hold a 12;wait 410;wait 46;hold a 12;until exploration 2100;wait 260;shot world;hold x 12;wait 146;shot menu;tap 119 74 9;wait 170;shot bag;hold b 10;wait 105;hold b 10;wait 160;hold x 12;wait 146;tap 119 74 9;wait 170;shot bag2;hold b 10;wait 105;hold b 10;wait 130;quit'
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
