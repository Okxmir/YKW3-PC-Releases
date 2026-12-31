# Selection and private profile creation for the eight-circle edition.
$GameRoot=Split-Path (Split-Path (Split-Path $PSScriptRoot))
$VerifyRoot="D:\YoKaiWatch3-1080p\Verifications"
$PrivateModules="$VerifyRoot\Dungeons\Limbes-lab\ModuleFactory\Data\modules"
$PrimaryInstall="$VerifyRoot\YKW3-1.0.4"
$EditionCodes=@('en','fr','de','it','es')
function Get-LimbesEdition([string]$Lang) {
 $idx=[array]::IndexOf($EditionCodes,$Lang)
 if($idx -lt 0){throw "Unsupported edition $Lang"}
 $product=@('ALZP','ALZF','ALZD','ALZI','ALZS')[$idx]
 $paths=Get-ChildItem -LiteralPath $GameRoot -File -Filter '*.3ds'
 $found=@(foreach($p in $paths) {
  $handle=[IO.File]::OpenRead($p.FullName)
  try {
   $header=New-Object 'byte[]' 512
   if($handle.Read($header,0,512) -ne 512){continue}
   $handle.Position=[BitConverter]::ToUInt32($header,0x120)*512L
   if($handle.Read($header,0,512) -ne 512){continue}
   $code=[Text.Encoding]::ASCII.GetString($header,0x150,10)
   $title=[BitConverter]::ToUInt64($header,0x118).ToString('x16')
   if($code -eq "CTR-P-$product" -and $title -eq ("00040000001d6{0:x}00" -f (8+$idx))){$p}
  }finally{$handle.Dispose()}
 })
 if($found.Count -ne 1){throw "Expected one cartridge for $Lang. Found $($found.Count)"}
 $assets=if($Lang -eq 'fr'){"$PrimaryInstall\Assets\Languages\fr"}else{"$VerifyRoot\SingleROM\Other\Languages\$Lang"}
 [pscustomobject]@{
  GameId=("00040000001d6{0:x}00" -f (8+$idx))
  ExtraId=("0000000000001d6{0:x}" -f (8+$idx))
  Code=$Lang
  Index=($idx+1)
  Product=$product
  AssetFolder=$assets
  Cartridge=$found[0].FullName
  Module="yw3_eur_$Lang.dll"
 }
}
function New-LimbesPackLinks([string]$AssetRoot,[string[]]$Languages) {
 if(Test-Path -LiteralPath $AssetRoot){throw "Expected a new assets directory"}
 New-Item -ItemType Directory -Path "$AssetRoot\Languages" |Out-Null
 New-Item -ItemType Junction -Path "$AssetRoot\Common" -Target "$PrimaryInstall\Assets\Common"|Out-Null
 foreach($Lang in $Languages) {
  $ed=Get-LimbesEdition $Lang
  foreach($asset in 'Graphics.yhp','Translation.yhd'){
   if(!(Test-Path -LiteralPath (Join-Path $ed.AssetFolder $asset))){throw "Missing $Lang pack $asset"}
  }
  New-Item -ItemType Junction -Path "$AssetRoot\Languages\$Lang" -Target $ed.AssetFolder|Out-Null
 }
}
function Copy-LimbesProgress([string]$Source,[string]$Target,$Edition) {
 $game="$Target\games\$($Edition.GameId)"
 $extra="$Target\extdata\$($Edition.ExtraId)"
 if((Test-Path -LiteralPath $game) -or (Test-Path -LiteralPath $extra)){throw 'Refusing to overwrite an existing profile'}
 foreach($d in @("$Target\games","$Target\extdata")){if(!(Test-Path -LiteralPath $d)){New-Item -ItemType Directory -Path $d |Out-Null}}
 if(!(Test-Path -LiteralPath "$Target\console_id")){Copy-Item -LiteralPath "$Source\console_id" -Destination $Target -Recurse}
 if(!(Test-Path -LiteralPath "$Target\extdata\shared")){Copy-Item -LiteralPath "$Source\extdata\shared" -Destination "$Target\extdata" -Recurse}
 Copy-Item -LiteralPath "$Source\games\00040000001d6900" -Destination $game -Recurse
 Copy-Item -LiteralPath "$Source\extdata\0000000000001d69" -Destination $extra -Recurse
 if((Get-FileHash -LiteralPath "$game\save\game1.yw").Hash -ne (Get-FileHash -LiteralPath "$Source\games\00040000001d6900\save\game1.yw").Hash){throw 'Profile copy failed'}
}

