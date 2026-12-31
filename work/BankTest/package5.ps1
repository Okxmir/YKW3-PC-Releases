$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$tests=@{fr="DirectFR";en="BankEN2";de="BankDE";it="DirectIT";es="DirectES"}
foreach($l in 'fr','en','de','it','es'){
 $folder="Guichet-$($l.ToUpper())"
 $src=$tests[$l]
 ./final5.ps1 $folder $l
 if((Get-FileHash "$src.cs").Hash -ne (Get-FileHash "$folder.cs").Hash){throw 'Different launcher source'}
 Move-Item -LiteralPath "$folder/Launcher.exe" -Destination "Build-$folder.exe"
 Copy-Item -LiteralPath "$src/Launcher.exe" -Destination "$folder/Launcher.exe"
 $files=@(Get-ChildItem "$folder/Profil/mods" -File -Recurse)
 if($files.Count -ne 4){throw 'Unexpected mods'}
 foreach($f in $files+(Get-Item "$folder/Desk.exe","$folder/Launcher.exe","$folder/gifts.dat","$folder/sprites.rgba","$folder/Profil/modules/yw3_eur_$l.dll")){
  if((Get-FileHash $f.FullName).Hash -ne (Get-FileHash $f.FullName.Replace($folder,$src)).Hash){throw $f.Name}
 }
 $save=Get-Item "$folder/Profil/games/*/save/game1.yw"
 if((Get-FileHash $save).Hash -ne (Get-FileHash 'PretBanque/Profil/games/00040000001d6900/save/game1.yw').Hash){throw 'incorrect save'}
 if(Test-Path "$folder/Profil/guichet-slot1.dat"){throw 'used stock'}
 Write-Output "$folder OK"
}
