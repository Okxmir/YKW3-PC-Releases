param($Name,$Script='smoke.txt',$From='../essais/menuKitFr/profil',[switch]$NoMod)
$ErrorActionPreference='Stop'
$case="$PWD\$Name"
if(Test-Path $case){throw 'Use new case'}
$profile="$case\profile"
New-Item -ItemType Directory $profile|Out-Null
$rom=(Get-ChildItem ../../*.3ds|Where-Object Name -like '*France*'|Select-Object -First 1).FullName
foreach($part in 'games','extdata','console_id','cec'){Copy-Item "$From/$part" -Destination $profile -Recurse}
if(!$NoMod){Copy-Item ./NatifData "$profile/mods" -Recurse}
if($Script -eq "bridge2.txt"){Copy-Item ./TestXQ2/seq/menu "$profile/mods/00040000001d6900/romfs/seq/" -Recurse}
if($Script -eq "bridge.txt"){Copy-Item ./TestXQ/seq/*.xq "$profile/mods/00040000001d6900/romfs/seq/"}
New-Item -ItemType Directory "$profile/modules" |Out-Null
Copy-Item "../BlastersOnline/Host4/profile/modules/yw3_eur_fr.dll" "$profile/modules"
(Get-Content "$From/settings.ini") -replace '^vsync=.*',"vsync=0" -replace '^window_height=.*','window_height=720' -replace '^single_screen=.*',"single_screen=1" -replace '^fullscreen=.*','fullscreen=0' -replace '^online=.*','online=0' -replace '^resolution=.*','resolution=3'|Set-Content "$profile/settings.ini" -Encoding ascii
"hd_movies=0","hd_textures=1"|Add-Content "$profile/settings.ini" -Encoding ascii
$env:YKW3_BANQUE_FR="1";$env:YKW3_TEST_DATA=$profile
$env:YW2_CONTROL=$case
$env:YKW3_PACKS="D:/YoKaiWatch3-1080p/Test-HUD-HD/Assets"
$env:Path="$PWD\..\Release132\Fresh;$env:Path"
$cmd=(Get-Content ../essais/menuKitFr/cmd -First 13)+(Get-Content $Script)
$cmd|Set-Content "$case/cmd" -Encoding ascii
Copy-Item Natif.exe,gifts.dat -Destination $case
$p=Start-Process -FilePath "$case/Natif.exe" -WorkingDirectory $case -ArgumentList ('--play "'+$rom+'"') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$case/out.log" -RedirectStandardError "$case/jeu.log"
"banque $($p.Id)"
if(!$p.WaitForExit(130000)){Add-Content "$case/cmd" 'quit';throw 'timeout'}
"Exit $($p.ExitCode)"
Get-Content "$case/jeu.log"|Select-String 'F8|banque:|answer|fatal|^interface:|mods:'|Select-Object -Last 14




