param($name,$save="train",$engine="Release115",[int]$height=900)
$en=$true
$ErrorActionPreference='Stop'
$u=$PSScriptRoot;$w=Split-Path $u;$n="$w/BlastersOnline";$k="$w/Release114"
$lab=(New-Item -ItemType Directory -Path "$u/$name").FullName
$source="$w/essais/$save/profil"
$dir=(New-Item -ItemType Directory -Path "$lab/Profile").FullName
Get-ChildItem $source|Where-Object {$_.Name -in 'settings.ini','games','cec','extdata','console_id' -and !$_.LinkType}|Copy-Item -Destination $dir -Recurse
Copy-Item "$w/essais/btFinal/profil/settings.ini" "$dir/" -Force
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
$cmd=$cmd[0..8]+@("wait 640","shot start","expand","wait 17","shot full","expand","wait 10","shot live")
$cmd|Set-Content "$lab/cmd" -Encoding ASCII
Copy-Item "$w/$engine/Kit/Engine.exe" "$lab/Engine.exe"
Start-Process -FilePath "$lab/Engine.exe" -ArgumentList ('--play "'+(Join-Path (Split-Path $w) $game)+'"') -WorkingDirectory "$k/Kit" -RedirectStandardError "$lab/jeu.log" -RedirectStandardOutput "$lab/out.log" -WindowStyle Hidden -PassThru

