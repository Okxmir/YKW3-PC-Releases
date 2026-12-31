param($Name,$Kit,$Route='Route.txt',$Lang='en',[int]$Dual=0,[int]$HD=0)
$ErrorActionPreference='Stop'
$case=Join-Path $PSScriptRoot $Name
$profile="$case/profile"
if(Test-Path $case){throw 'Use new case'}
New-Item -ItemType Directory $profile|Out-Null
$w=Split-Path $PSScriptRoot
$stock="$w/essais/chambre79/profil"
$rom=(Get-Item "$w/../Yo-Kai Watch 3 (Europe)*.3ds").FullName
foreach($part in 'games','extdata','console_id','cec'){Copy-Item "$stock/$part" -Destination $profile -Recurse}
$modules="$w/Release114/QA/Camp1/Join/Game/Data/modules"
if($Lang -eq 'fr'){
    $rom=(Get-Item "$w/../Yo-Kai Watch 3 (France).3ds").FullName
    $modules="$w/essais/menuKitFr/profil/modules"
    Rename-Item "$profile/games/00040000001d6800" '00040000001d6900'
}
Copy-Item $modules -Destination $profile -Recurse
Get-Content "$stock/settings.ini"|ForEach-Object {$_.Replace('single_screen=1',"single_screen=$(1-$Dual)").Replace('frame_interpolation=0','frame_interpolation=1')}|Set-Content "$profile/settings.ini" -Encoding ascii
"hd_movies=0","hd_textures=$HD"|Add-Content "$profile/settings.ini" -Encoding ascii
$env:YKW3_TEST_DATA=$profile
$env:YW2_CONTROL=$case
$env:YKW3_PACKS="D:/YoKaiWatch3-1080p/Test-HUD-HD/Assets"
$env:Path="$Kit;$w\Release129\Kit;$env:Path"
Get-Content "$PSScriptRoot/$Route"|Set-Content "$case/cmd" -Encoding ascii
Copy-Item "$Kit/Engine.exe" "$case/PadTest.exe"
$p=Start-Process -FilePath "$case/PadTest.exe" -WorkingDirectory $case -ArgumentList ('--play "'+$rom+'"') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$case/out.log" -RedirectStandardError "$case/jeu.log"
if(!$p.WaitForExit(600000)){Add-Content "$case/cmd" 'quit';throw 'Test timeout'}
"Exit $($p.ExitCode)"
Get-Content "$case/jeu.log"|Select-String 'controle:|^interface:|fatal'|Select-Object -Last 12
