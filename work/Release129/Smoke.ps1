param($Name,$Kit,$Route,[int]$VSync=1,[int]$HD=1)
$ErrorActionPreference='Stop'
$case=Join-Path $PSScriptRoot $Name
$profile="$case/profile"
if(Test-Path $case){throw 'Use new case'}
New-Item -ItemType Directory $profile|Out-Null
$stock="$PSScriptRoot/../essais/menuKitFr/profil"
$rom=Get-Content 'D:/YoKaiWatch3-1080p/Test-HUD-HD/Data/LastGame.txt' -First 1
foreach($part in 'games','extdata','console_id','cec','modules','settings.ini'){Copy-Item "$stock/$part" -Destination $profile -Recurse}
Add-Content -LiteralPath "$profile/settings.ini" -Value "`nresolution=3`nwindow_height=720`nhd_movies=0`nhd_textures=$HD`nvsync=$VSync" -Encoding ascii
$env:YKW3_TEST_DATA=$profile
$env:YW2_CONTROL=$case
$env:YW2_FPS='1'
$env:YKW3_PACKS="D:/YoKaiWatch3-1080p/Test-HUD-HD/Assets"
$env:YKW3_TEST_PACING="1";$env:Path="$Kit;$PSScriptRoot\..\Release128\Kit;$env:Path"
$cmd=Get-Content "$PSScriptRoot/$Route"
$cmd|Set-Content "$case/cmd" -Encoding ascii
Copy-Item "$Kit/Engine.exe" "$case/PadTest.exe"
$p=Start-Process -FilePath "$case/PadTest.exe" -WorkingDirectory $case -ArgumentList ('--play "'+$rom+'"') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$case/out.log" -RedirectStandardError "$case/jeu.log"
if(!$p.WaitForExit(300000)){throw 'Test timeout'}
"Exit $($p.ExitCode)"
Get-Content "$case/jeu.log"|Select-String 'controle:|^interface:|fatal'|Select-Object -Last 12




