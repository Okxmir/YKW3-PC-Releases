param($variant,$hd=0,$vsync=1,$scale=5,$interp=1,$lang='fr',$name='trial',$scriptName='bench.txt',[switch]$reload,[switch]$Post,[switch]$NoWarning,[switch]$WithWarning)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot;$root=Split-Path $PSScriptRoot
. ../Dungeons/InfiniteInferno/profiles.ps1
$ed=Get-LimbesEdition $lang
$case="$PWD\$name";$dir="$case\Profil";$from="$root\BankTest\Guichet-$lang\Profil"
if($Post){$source=@{fr="PosteFR2";en="PostEN";de="PostDE";es="PosteES";it="PosteIT"}[$lang];$from="$root\BankTest\$source\Profil"}elseif($lang -eq "fr"){$from="$root\BankTest\DirectFR\Profil"};if(!$reload){
New-Item $dir -ItemType Directory |Out-Null
foreach($f in 'games','extdata','cec','console_id','modules'){Copy-Item "$from\$f" $dir -Recurse}
(Get-Content "$from/settings.ini") -replace '^vsync=.*',"vsync=$vsync" -replace '^hd_textures=.*',"hd_textures=$hd" -replace '^window_height=.*','window_height=1080' -replace '^frame_interpolation=.*',"frame_interpolation=$interp" -replace '^volume=.*','volume=0' -replace '^resolution=.*',"resolution=$scale"|Set-Content "$dir/settings.ini" -Encoding ascii
if($Post){$d=Get-ChildItem "$from/mods" -Directory |Select-Object -First 1;$new="$dir/mods/$($d.Name)/romfs";New-Item $new -ItemType Directory|Out-Null;Copy-Item "$($d.FullName)/romfs/data" $new -Recurse}elseif($lang -eq 'fr'){
$romfs="$dir\mods\00040000001d6900\romfs"
New-Item $romfs -ItemType Junction -Target "D:\YoKaiWatch3-1080p\Test-HUD-HD\Data\mods\00040000001d6900\romfs"|Out-Null

}
}
$env:YKW3_TEST_DATA=$dir
$env:YW2_CONTROL=$case;$env:YW2_FPS="1";$env:YKW3_TEST_PACING="1"
$env:YKW3_PACKS=if($lang -eq 'fr'){'D:/YoKaiWatch3-1080p/Test-HUD-HD/Assets'}else{"$root\BankTest\Guichet-$lang\Assets"}
$env:Path="$PWD\..\Release133\Fresh;$env:Path"
$cmd=(Get-Content ../essais/menuKitFr/cmd -First 9)+@('wait 405','shot pre')
if(($lang -ne 'fr' -and !$NoWarning -and !$reload) -or $WithWarning){$cmd+=@('wait 46','hold a 12')}
$cmd+=@('until exploration 1050','shot start')+(Get-Content $scriptName)
$cmd|Set-Content "$case/cmd" -Encoding ascii
$bin=if($variant -eq "base"){"$root\Release133\Fresh\Engine.exe"}else{"$PWD\$variant.exe"};Copy-Item $bin "$case\BenchGame.exe";$p=Start-Process -FilePath "$case/BenchGame.exe" -WorkingDirectory $case -ArgumentList ('--play "'+$ed.Cartridge+'"') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$case/out.log" -RedirectStandardError "$case/jeu.log"
"Test $lang $($p.Id)"





