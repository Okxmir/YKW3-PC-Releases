param($Name,$Kit="Lean",$Route='camp.txt',[switch]$Dual,[switch]$EN)
$ErrorActionPreference='Stop'
$case="$PWD/$Name"
$profile="$case/profile"
if(Test-Path $case){throw 'Use new case'}
New-Item -ItemType Directory $profile|Out-Null
$stock=if($EN){"$PWD/../essais/btFinal/profil"}else{"$PWD/../BlastersOnline/Host4/profile"}
$rom=if($EN){(Get-ChildItem ../../*.3ds|Where-Object Name -like '*Europe*'|Select-Object -First 1).FullName}else{(Get-ChildItem ../../*.3ds|Where-Object Name -like '*France*'|Select-Object -First 1).FullName}
foreach($part in 'games','extdata','console_id','cec'){Copy-Item "$stock/$part" -Destination $profile -Recurse}
New-Item -ItemType Directory "$profile/modules" |Out-Null
$iso=if($EN){'en'}else{'fr'}
Copy-Item "../BlastersOnline/Host4/profile/modules/yw3_eur_$iso.dll" "$profile/modules"
(Get-Content "$stock/settings.ini") -replace '^vsync=.*',"vsync=0" -replace '^window_height=.*','window_height=900' -replace '^single_screen=.*',"single_screen=$([int](!$Dual))" |Set-Content "$profile/settings.ini" -Encoding ascii
"hd_movies=0","hd_textures=1"|Add-Content "$profile/settings.ini" -Encoding ascii
$env:YKW3_TEST_DATA=$profile
$env:YW2_CONTROL=$case
$env:YKW3_PACKS="D:/YoKaiWatch3-1080p/Test-HUD-HD/Assets"
$env:Path="$PWD\..\Release131\Kit;$env:Path"
$cmd=(Get-Content ../BlastersStage/Demo/cmd -First 9)+@('until blasters_camp 1950','wait 135')+(Get-Content $Route)
$cmd|Set-Content "$case/cmd" -Encoding ascii
Copy-Item "$Kit/Engine.exe" "$case/CampTest.exe"
$p=Start-Process -FilePath "$case/CampTest.exe" -WorkingDirectory $case -ArgumentList ('--play "'+$rom+'"') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$case/out.log" -RedirectStandardError "$case/jeu.log"
"camp $($p.Id)"
if(!$p.WaitForExit(115000)){Add-Content "$case/cmd" 'quit';throw 'timeout'}
"Exit $($p.ExitCode)"
Get-Content "$case/jeu.log"|Select-String 'controle:|^interface:|fatal'|Select-Object -Last 10

