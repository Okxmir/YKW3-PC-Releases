param($name,$zone,$script='approach.txt',$lang='fr',[float]$xx=0,[float]$zz=0)
$ErrorActionPreference='Stop'
./StageN.ps1 $name|Out-Null
$profile="$name/Profil"
. ../Dungeons/InfiniteInferno/profiles.ps1
$ed=Get-LimbesEdition $lang
$src='../essais/BingoFinalFR/profil'
Copy-Item "$src/games/00040000001d6900/save/*" "$profile/games/00040000001d6900/save" -Force
$mods="$profile/mods/$($ed.GameId)/romfs"
if($xx){python -B approach.py $zone $mods $xx $zz}else{python -B approach.py $zone $mods}
if($LASTEXITCODE){throw 'placement'}
(Get-Content "$profile/settings.ini") -replace '^volume=.*','volume=0' -replace '^vsync=.*','vsync=0' -replace '^resolution=.*','resolution=2' -replace '^window_height=.*','window_height=720' -replace '^frame_interpolation=.*','frame_interpolation=0'|Set-Content "$profile/settings.ini" -Encoding ascii
./visitrun.ps1 $name $script|ForEach-Object {$_.Line}

