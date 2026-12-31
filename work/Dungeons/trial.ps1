param([string]$Name,[string]$Package='', [string]$Actions='wait 70;shot entry;hold up 50;wait 22;shot north;quit',[string]$Source='BingoFinalFR',[switch]$Stock)
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot)
$trial="$PSScriptRoot/$Name"
if($Name -notmatch '^[\w-]+$' -or (Test-Path $trial)){throw 'Use new test name'}
$d=New-Item -ItemType Directory "$trial/profil"
$src="$root/work/essais/$Source/profil"
$install='D:/YoKaiWatch3-1080p/Verifications/YKW3-1.0.4'
foreach($p in 'console_id','games','extdata'){Copy-Item -LiteralPath "$src/$p" -Destination $d -Recurse}
Copy-Item -LiteralPath "$install/Data/modules" -Destination $d -Recurse
if($Package){
 New-Item -ItemType Directory "$d/mods/00040000001d6900" |Out-Null;New-Item -ItemType Junction -Path "$d/mods/00040000001d6900/romfs" -Target $Package|Out-Null
 
}
(Get-Content "$src/settings.ini") -replace '^frame_interpolation=1','frame_interpolation=0' -replace '^resolution=5','resolution=3'|Set-Content "$d/settings.ini" -Encoding ascii
Add-Content "$d/settings.ini" 'hd_movies=0' -Encoding ascii
$env:YKW3_TEST_DATA=$d.FullName;$env:YW2_CONTROL=$trial;$env:CIRCLE_READS="$trial/reads.log";$env:YKW3_PACKS=(Resolve-Path "$install/Assets").Path
$intro=(Get-Content "$root/work/essais/BingoFinalFR/cmd" -First 14)
($intro+($Actions.Split(';')))|Set-Content "$trial/cmd" -Encoding ascii
$obj="$root/work/SingleROM/obj";$exe=if($Stock){'clockwork.exe'}else{'CircleLab.exe'}
$p=Start-Process "$obj/$exe" -ArgumentList "--play `"$root/Yo-Kai Watch 3 (France).3ds`"" -WorkingDirectory $obj -WindowStyle Hidden -RedirectStandardError "$trial/jeu.log" -RedirectStandardOutput "$trial/stdout.log" -PassThru
if(!$p.WaitForExit(300000)){New-Item -ItemType File -Path "$d/fin";throw "Time limit"}
$p.ExitCode;Get-Content "$trial/jeu.log" -Tail 4

