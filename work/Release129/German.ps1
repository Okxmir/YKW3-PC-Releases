param($Name,$Kit,[int]$Dual=1,[switch]$Recovery)
$ErrorActionPreference='Stop'
$case=Join-Path $PSScriptRoot $Name
$w=Split-Path $PSScriptRoot
$assets="$w\Release128\Assets"
if(!(Test-Path $assets)){
 New-Item -ItemType Directory "$assets\Common","$assets\Languages\de"|Out-Null
 $sources=Get-ChildItem "$w\..\YoKaiWatch3\HD\Commun","$w\langues\separes\Langues\de" -File
 $db=Get-Content "$w\Release128\Kit\Builder\catalog.json" -Raw|ConvertFrom-Json
 foreach($k in $db.psobject.Properties|Where-Object {$_.Name -match '^(Common/|Languages/de/)'}){
  $file=@($sources|Where-Object {$_.Length -eq $k.Value[0]})
  if($file.Count -ne 1){throw $k.Name}
  New-Item -ItemType HardLink -Path "$assets\$($k.Name)" -Target $file[0].FullName|Out-Null
 }
}
$profile="$case\profile"
if(Test-Path $case){throw 'Use new case'}
New-Item -ItemType Directory $profile|Out-Null
$stock="$w\essais\hudde1\profil"
$rom=(Get-Item "$w\..\Yo-Kai Watch 3 (Germany).3ds").FullName
foreach($part in 'games','extdata','console_id','cec'){Copy-Item "$stock\$part" -Destination $profile -Recurse}
$base="$w\Release114\QA\Duel\Host\Game\Data"
Copy-Item "$base\modules" $profile -Recurse
Copy-Item 'D:\YoKaiWatch3-1080p\Test-HUD-HD\Data\WarmUI.txt' $profile
"fullscreen=0
gpu_renderer=1
resolution=5
vsync=1
single_screen=$(1-$Dual)
smart_layout=1
widescreen=1
fusion=1
frame_interpolation=1
hd_focus=1
smooth_edges=0
hd_movies=1
hd_textures=1
show_launcher=0
online=0"|Set-Content "$profile\settings.ini" -Encoding ASCII
$initial=(Get-FileHash "$profile\settings.ini").Hash
$env:YKW3_TEST_DATA=$profile
$env:YW2_CONTROL=$case
$env:YKW3_TEST_PACING="1";$env:YW2_FPS='1'
$env:YKW3_PACKS=$assets
if($Recovery){$env:YKW3_SAFE_START='1';$env:YKW3_SERIAL_TEXTURES='1'}
$env:Path="$Kit;$w\Release128\Kit;$env:Path"
"wait 735
hold a 12
wait 650
shot game
wait 20
quit"|Set-Content "$case\cmd" -Encoding ascii
Copy-Item "$Kit\Engine.exe" "$case\PadTest.exe"
$p=Start-Process -FilePath "$case\PadTest.exe" -WorkingDirectory $case -ArgumentList ('--play "'+$rom+'"') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$case\out.log" -RedirectStandardError "$case\jeu.log"
if(!$p.WaitForExit(135000)){throw 'timeout'}
Get-Content "$case\jeu.log"|Select-String 'cache: UI|^interface:|fatal|YKW3 native|startup:|^remaster: fichiers|packs:|remaster: texturesHD='|Select-Object -First 17
if($p.ExitCode -ne 0 -or !(Test-Path "$case\game.png")){throw "Failed $($p.ExitCode)"}
if((Get-FileHash "$profile\settings.ini").Hash -ne $initial){throw 'Settings changed'}

