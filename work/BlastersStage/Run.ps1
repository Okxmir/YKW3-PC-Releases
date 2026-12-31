param($name,[int]$height=1080,[switch]$vanilla,[switch]$en)
$ErrorActionPreference='Stop'
$u=$PSScriptRoot;$w=Split-Path $u;$n="$w/BlastersOnline";$k="$w/Release114"
$lab=(New-Item -ItemType Directory -Path "$u/$name").FullName
$source=if($en){"$w/essais/btFinal/profil"}else{"$n/Host4/profile"}
$dir=(New-Item -ItemType Directory -Path "$lab/Profile").FullName
Get-ChildItem $source|Where-Object {$_.Name -in 'settings.ini','games','cec','extdata','console_id' -and !$_.LinkType}|Copy-Item -Destination $dir -Recurse
$factory='D:/YoKaiWatch3-1080p/Verifications/Dungeons/Limbes-lab/ModuleFactory/Data/modules'
New-Item -ItemType Directory -Path "$dir/modules"|Out-Null
$code=if($en){'en'}else{'fr'}
Copy-Item "$factory/yw3_eur_$code.dll" "$dir/modules/"
(Get-Content "$dir/settings.ini") -replace '^window_height=.*',"window_height=$height" -replace '^frame_interpolation=.*','frame_interpolation=1' |Set-Content "$dir/settings.ini" -Encoding ASCII
$game=if($en){'Yo-Kai Watch 3 (Europe) (En,Fr,De,Es,It).3ds'}else{'Yo-Kai Watch 3 (France).3ds'}
$env:YKW3_TEST_DATA=$dir
$env:YW2_CONTROL=$lab
if($vanilla -or $en){$env:YKW3_ORIGINAL='1'}else{$env:YKW3_PACKS=(Get-Item "$n/QA/Ready3/Game/Assets").FullName}
$env:Path="$k\Kit;$env:Path"
$cmd=Get-Content "$w/essais/btFinal/cmd" -First 42
$cmd=$cmd[0..8]+@('until blasters_camp 1950','wait 135')+$cmd[10..41]+@('shot feuille_hud','expand','wait 28','shot full','expand','wait 24','shot live')
$cmd|Set-Content "$lab/cmd" -Encoding ASCII
Copy-Item "$u/Kit/Engine.exe" "$lab/Engine.exe"
Start-Process -FilePath "$lab/Engine.exe" -ArgumentList ('--play "'+(Join-Path (Split-Path $w) $game)+'"') -WorkingDirectory "$k/Kit" -RedirectStandardError "$lab/jeu.log" -RedirectStandardOutput "$lab/out.log" -WindowStyle Hidden -PassThru
