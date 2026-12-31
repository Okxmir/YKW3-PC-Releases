param($dest,$lang,$zone='',[float]$xx=0,[float]$zz=0)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
. ../Dungeons/InfiniteInferno/profiles.ps1
if(Test-Path $dest){throw 'Use a fresh destination'}
$ed=Get-LimbesEdition $lang
$data="$dest/Profil"
New-Item -ItemType Directory "$data/modules"|Out-Null
$src='../essais/menuKitFr/profil'
if($zone){$src='../essais/BingoFinalFR/profil'}
Copy-LimbesProgress $src $data $ed
if(Test-Path "$src/cec"){Copy-Item "$src/cec" $data -Recurse}
$mods="$data/mods/$($ed.GameId)/romfs"
New-Item -ItemType Directory "$data/mods/$($ed.GameId)"|Out-Null
Copy-Item "Editions/$lang/romfs" $mods -Recurse
Copy-Item "$PrivateModules/$($ed.Module)" "$data/modules"
$config=(Get-Content ../essais/menuKitFr/profil/settings.ini) -replace '^volume=.*','volume=40' -replace '^window_height=.*','window_height=900' -replace '^online=.*','online=0' -replace '^hd_movies=.*','hd_movies=0' -replace '^language=.*',("language="+$ed.Index)
if($zone){
 if($xx){python -B approach.py $zone $mods $xx $zz}else{python -B approach.py $zone $mods}
 if($LASTEXITCODE){throw 'arrival'}
 $config=$config -replace '^volume=.*','volume=0' -replace '^vsync=.*','vsync=0' -replace '^resolution=.*','resolution=2' -replace '^window_height=.*','window_height=720' -replace '^frame_interpolation=.*','frame_interpolation=0'
}
$config|Set-Content "$data/settings.ini" -Encoding ascii
"hd_movies=0","hd_textures=1"|Add-Content "$data/settings.ini" -Encoding ascii
Copy-Item Desk.exe,sprites.rgba,"Editions/$lang/gifts.dat",../Release132/Fresh/*.dll $dest
$here=(Resolve-Path $dest).Path
$gamefile=Split-Path $ed.Cartridge -Leaf
$code=(Get-Content LauncherN.cs -Raw).Replace('BanqueLocale','DeskLaunch').Replace('YKW3GuichetLocalFR1',"YKW3Desk5$lang").Replace('Natif.exe','Desk.exe').Replace('00040000001d6900',$ed.GameId).Replace('Yo-Kai Watch 3 (France).3ds',$gamefile).Replace('Le jeu français','Le jeu').Replace('["YKW3_BANQUE_FR"]="1"','["YKW3_GIFT_TITLE"]="'+$ed.GameId+'"')
if($lang -ne 'fr'){
 New-Item -ItemType Directory "$dest/Assets/Languages"|Out-Null
 New-Item -ItemType Junction -Path "$dest/Assets/Common" -Target 'D:/YoKaiWatch3-1080p/Test-HUD-HD/Assets/Common' |Out-Null
 New-Item -ItemType Junction -Path "$dest/Assets/Languages/$lang" -Target $ed.AssetFolder |Out-Null
 $code=$code.Replace('@"D:\YoKaiWatch3-1080p\Test-HUD-HD\Assets"','Path.Combine(here,"Assets")')
}
$code|Set-Content "$dest.cs" -Encoding utf8
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 /r:System.Windows.Forms.dll /win32icon:../SingleROM/Builder.ico "/out:$dest/Launcher.exe" "$dest.cs"
if($LASTEXITCODE){throw 'launcher'}

