param($id,$cmd,$mod='',$profile='BingoFinalFR',[switch]$raw,[int]$scale=2)
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot)
$base="D:/YoKaiWatch3-1080p/Verifications/YKW3-1.0.4"
$src="$root/work/essais/$profile/profil"
$dest="$PSScriptRoot/$id"
if(Test-Path $dest){throw 'Duplicate'}
$profileDir=(New-Item -ItemType Directory "$dest/Data").FullName
foreach($file in 'console_id','extdata','games'){Copy-Item -LiteralPath "$src/$file" $profileDir -Recurse}
New-Item -ItemType Junction -Path "$profileDir/modules" -Target "$base/Data/modules"|Out-Null
if($mod){
 New-Item -ItemType Directory "$profileDir/mods/00040000001d6900"|Out-Null
 New-Item -ItemType Junction -Path "$profileDir/mods/00040000001d6900/romfs" -Target "$PSScriptRoot/$mod/romfs"|Out-Null
}
(Get-Content "$src/settings.ini") -replace '^resolution=.*',("resolution="+$scale) -replace '^frame_interpolation=1','frame_interpolation=0' -replace '^single_screen=1',("single_screen="+[int](!$raw))|Set-Content "$profileDir/settings.ini" -Encoding ascii
Add-Content "$profileDir/settings.ini" "hd_movies=0" -Encoding ascii;$env:YKW3_TEST_DATA=$profileDir;$env:YW2_CONTROL=$dest;$env:YKW3_PACKS=(Resolve-Path "$base/Assets").Path
$intro=Get-Content "$root/work/essais/BingoFinalFR/cmd" -First 14
($intro+$cmd.Split(';'))|Set-Content "$dest/cmd" -Encoding ascii
$obj="$root/work/SingleROM/obj";$rom="$root/Yo-Kai Watch 3 (France).3ds"
Copy-Item "$obj/clockwork.exe" "$dest/Control.exe"
Get-ChildItem "$obj/*.dll"|Copy-Item -Destination $dest
$p=Start-Process "$dest/Control.exe" -ArgumentList "--play `"$rom`"" -WorkingDirectory $dest -WindowStyle Hidden -RedirectStandardError "$dest/jeu.log" -RedirectStandardOutput "$dest/stdout.log" -PassThru
if(!$p.WaitForExit(200000)){New-Item -ItemType File -Path "$profileDir/fin";throw "Time limit"}
$p.ExitCode;Get-Content "$dest/jeu.log" -Tail 3
