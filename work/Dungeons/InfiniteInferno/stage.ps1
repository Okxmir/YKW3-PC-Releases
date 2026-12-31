param(
 [Parameter(Mandatory=$true)][string]$Destination,
 [Parameter(Mandatory=$true)][string]$Build,
 [Parameter(Mandatory=$true)][ValidateSet("en","fr","it","de","es")][string]$Lang,
 [string]$Progress="$PSScriptRoot\Trials\GateSaveA\profil",
 [switch]$Original
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot\profiles.ps1"
$edition=Get-LimbesEdition $Lang
$base="$VerifyRoot\YKW3-1.0.6-Advanced"
$py="$GameRoot\work\outils\ia\Scripts\python.exe"
if(Test-Path -LiteralPath $Destination){throw 'Choose a new test directory'}
$verified=(Resolve-Path "$VerifyRoot\Dungeons").Path.TrimEnd('\')+'\'
if(![IO.Path]::GetFullPath($Destination).StartsWith($verified,[StringComparison]::OrdinalIgnoreCase)){throw 'Keep test builds under Verifications\Dungeons'}
$dir=(New-Item -ItemType Directory -Path $Destination).FullName
$d=(New-Item -ItemType Directory "$dir\Data").FullName
$files=Get-Content -LiteralPath "$GameRoot\work\SingleROM\Updates\Files.txt"
foreach($file in $files){
 $path=if($file -in @('Launcher.exe','Builder.exe')){Join-Path $Build $file}else{Join-Path $base $file}
 $target=Join-Path $dir $file
 [void][IO.Directory]::CreateDirectory((Split-Path $target))
 Copy-Item -LiteralPath $path -Destination $target
 if((Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath $path).Hash){throw "Different copy of $file"}
}
Copy-LimbesProgress $Progress $d $edition
[void][IO.Directory]::CreateDirectory("$d\modules")
$mod=$edition.Module
foreach($filename in @($mod,"$mod.sha256")){Copy-Item -LiteralPath "$PrivateModules\$filename" -Destination "$d\modules"}
if((Get-FileHash -LiteralPath "$d\modules\$mod").Hash -ne [IO.File]::ReadAllText("$d\modules\$mod.sha256")){throw 'Wrong native module'}
$cfg=Get-Content -LiteralPath "$base\Data\settings.ini" |Where-Object {$_ -notmatch '^(language|hd_textures|hd_movies)='}
$mode=if($Original){2}else{1}
$cfg+=@(("language="+$edition.Index),('hd_textures='+(2-$mode)),'hd_movies=0')
$cfg | Set-Content -LiteralPath "$d\settings.ini" -Encoding ascii
@($edition.Cartridge,"$mode")|Set-Content -LiteralPath "$d\LastGame.txt" -Encoding utf8NoBOM
# Do not connect this private copy to GitHub or Discord.
'Local test'|Set-Content -LiteralPath "$d\Offline.txt" -Encoding ascii
'0'|Set-Content -LiteralPath "$d\DiscordPresence.txt" -Encoding ascii
if($Lang -eq 'fr'){
 Copy-Item -LiteralPath "$base\Data\Artwork" -Destination "$d\Artwork" -Recurse
 Copy-Item -LiteralPath "$base\Data\Cartridge.txt" -Destination "$d\Cartridge.txt"
}
if(!$Original) {
 if($Lang -eq 'fr'){
  New-LimbesPackLinks "$dir\Assets" @($Lang)
 }else{
  # Older experiments in SingleROM/Other predate the final Pad replacements.
  # Use independent copies of the validated current language pack.
  $langAssets="$dir\Assets\Languages\$Lang"
  [void][IO.Directory]::CreateDirectory($langAssets)
  New-Item -ItemType Junction -Path "$dir\Assets\Common" -Target "$PrimaryInstall\Assets\Common"|Out-Null
  $packs=Join-Path (Split-Path $VerifyRoot) "Packs\$Lang"
  Copy-Item -LiteralPath "$packs\Enseignes.yhp" -Destination "$langAssets\Graphics.yhp"
  Copy-Item -LiteralPath "$packs\Traduction.yhd" -Destination "$langAssets\Translation.yhd"
 }
 New-Item -ItemType Junction -Path "$dir\Runtime" -Target "$PrimaryInstall\Runtime" |Out-Null
 & $py -B -X utf8 "$PSScriptRoot\edition_receipt.py" $base $dir $Lang
 if($LASTEXITCODE){throw 'HD validation failed. No launch.'}
 if($Lang -ne 'fr'){& "$PSScriptRoot\stage-art.ps1" -Destination $dir -Lang $Lang}
}
Write-Output "Staged $Lang at $dir"
