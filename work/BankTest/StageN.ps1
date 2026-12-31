param($dest='GuichetNatif')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if(Test-Path $dest){throw 'Use a fresh destination'}
$data="$dest\Profil"
New-Item -ItemType Directory "$data\modules" |Out-Null
$src='../essais/menuKitFr/profil'
foreach($n in 'games','extdata','console_id','cec'){Copy-Item "$src/$n" $data -Recurse}
Copy-Item NatifData "$data/mods" -Recurse
Copy-Item '../BlastersOnline/Host4/profile/modules/yw3_eur_fr.dll' "$data/modules"
(Get-Content "$src/settings.ini") -replace '^volume=.*','volume=40' -replace '^window_height=.*','window_height=900' -replace '^online=.*','online=0' -replace '^hd_movies=.*','hd_movies=0'|Set-Content "$data/settings.ini" -Encoding ascii
"hd_movies=0","hd_textures=1"|Add-Content "$data/settings.ini" -Encoding ascii
Copy-Item Natif.exe,gifts.dat,../Release132/Fresh/*.dll $dest
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 /r:System.Windows.Forms.dll /win32icon:../SingleROM/Builder.ico "/out:$dest\Launcher.exe" LauncherN.cs
if($LASTEXITCODE){throw 'launcher'}
Resolve-Path "$dest\..\..\..\Yo-Kai Watch 3 (France).3ds"
Get-FileHash "$dest/Natif.exe","$dest/Launcher.exe"

